"""One shared download of nearby aircraft, for the sensors and every card."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import timedelta
import logging
import math
import random
import re
import time
from typing import Any

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_LATITUDE, ATTR_LONGITUDE, UnitOfLength
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    ALBUM_URL,
    CONF_BACKGROUND,
    CONF_NEAR,
    CONF_RANGE,
    CONF_SHIP_NEAR,
    CONF_SHIP_RANGE,
    CONF_SHIPS,
    CONF_WATCHED,
    CONF_ZONE,
    DEFAULT_BACKGROUND,
    DEFAULT_NEAR_MILES,
    DEFAULT_RANGE_MILES,
    DEFAULT_SHIP_NEAR_MILES,
    DEFAULT_SHIP_RANGE_MILES,
    DEFAULT_WATCHED,
    DEFAULT_ZONE,
    DOMAIN,
    PHOTO_URL,
    POSITIONS_URL,
    ROUTE_URL,
    SHIPS_BACKGROUND,
    SHIPS_URL,
    SHIPS_WATCHED,
    USER_AGENT,
)
from .flights import (
    AIRLINE_CALLSIGN,
    KM_PER_MILE,
    Aircraft,
    Summary,
    current_leg,
    read_all,
    read_stops,
    summarize,
    text,
)
from .ship_photos import (
    COMMONS,
    WIKIDATA,
    ask_file,
    ask_files,
    ask_main_image,
    ask_ship,
    pick_photo,
    read_main_image,
    read_photo,
    read_ship_category,
)
from .same_type import same_type
from .stand_ins import sister_ship, typical_aircraft
from .ships import (
    SeaSummary,
    Ship,
    for_card,
    hearing,
    read_credits,
    read_ships,
    summarize_ships,
)

_LOGGER = logging.getLogger(__name__)
TIMEOUT = aiohttp.ClientTimeout(total=15)
ROUTE_KEPT = 12 * 3600
PHOTO_KEPT = 12 * 3600
CACHE_SIZE = 500
# adsb.fi answers one request a second from each address, for all programs there.
BUSY_WAIT = 2.0
# A failed download goes unmentioned while the last one is younger than this.
GRACE_SECONDS = 90
SHIP_GRACE_SECONDS = 600
HEX = re.compile(r"^[0-9A-F]{6}$")
PHOTO_HOST = re.compile(r"^https://([a-z0-9-]+\.)*airport-data\.com/")

type NinerConfigEntry = ConfigEntry[Niner]


@dataclass
class Sky:
    """Everything known after one download."""

    planes: list[Aircraft] = field(default_factory=list)
    raw: list[dict[str, Any]] = field(default_factory=list)
    stamp: float = 0.0
    summary: Summary | None = None
    route: str | None = None


@dataclass
class Sea:
    """The same for ships."""

    ships: list[Ship] = field(default_factory=list)
    credits: list[dict[str, str]] = field(default_factory=list)
    stamp: float = 0.0
    summary: SeaSummary | None = None


@dataclass
class Niner:
    """What runs for the config entry. Ships are optional."""

    sky: NinerCoordinator
    sea: SeaCoordinator | None = None


class WatchedCoordinator[DataT: (Sky, Sea)](DataUpdateCoordinator[DataT]):
    """Downloads around a place: often while a card is watched, seldom otherwise."""

    config_entry: NinerConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: NinerConfigEntry,
        name: str,
        *,
        slow: float,
        fast: float,
    ) -> None:
        """Set the pace and the place."""
        options = {**entry.data, **entry.options}
        self.zone: str = options.get(CONF_ZONE, DEFAULT_ZONE)
        self.metric = hass.config.units.length_unit != UnitOfLength.MILES
        self._slow = timedelta(seconds=slow)
        self._fast = min(timedelta(seconds=fast), self._slow)
        self._watchers = 0
        self._stand_ins: dict[str, tuple[float, dict[str, str] | None]] = {}
        self._session = async_get_clientsession(hass)
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=name, update_interval=self._slow
        )

    # ------------------------------------------------------------- watching

    @callback
    def async_watch(self) -> Callable[[], None]:
        """Note a card on screen. Call the result when it leaves."""
        self._watchers += 1
        if self._watchers == 1:
            self.update_interval = self._fast
            self._reschedule()
        done = False

        @callback
        def leave() -> None:
            nonlocal done
            if done:
                return
            done = True
            self._watchers -= 1
            if not self._watchers:
                self.update_interval = self._slow
                self._reschedule()

        return leave

    @callback
    def _reschedule(self) -> None:
        """Apply a new pace now, downloading at once if the last is old."""
        age = time.time() - (self.data.stamp if self.data else 0)
        if self._watchers and age > self._fast.total_seconds():
            self.config_entry.async_create_task(
                self.hass, self.async_request_refresh(), eager_start=False
            )
        elif self._listeners:
            self._schedule_refresh()

    @property
    def place(self) -> tuple[float, float]:
        """The middle of the search."""
        state = self.hass.states.get(self.zone)
        lat = state.attributes.get(ATTR_LATITUDE) if state else None
        lon = state.attributes.get(ATTR_LONGITUDE) if state else None
        if lat is None or lon is None:
            return self.hass.config.latitude, self.hass.config.longitude
        return float(lat), float(lon)

    @property
    def place_name(self) -> str:
        """What to call it."""
        if self.zone == DEFAULT_ZONE:
            return "home"
        state = self.hass.states.get(self.zone)
        return state.name if state else "home"

    async def _fetch(self, url: str, params: dict[str, str] | None = None) -> Any:
        try:
            for attempt in range(2):
                async with self._session.get(
                    url,
                    params=params,
                    headers={"User-Agent": USER_AGENT},
                    timeout=TIMEOUT,
                ) as reply:
                    if reply.status != 429 or attempt:
                        reply.raise_for_status()
                        return await reply.json(content_type=None)
                # Something else here asked in the same second. Step out of its way.
                await asyncio.sleep(BUSY_WAIT + random.random())
        except (aiohttp.ClientError, TimeoutError, ValueError) as error:
            raise UpdateFailed(f"{url.split('/')[2]}: {error}") from error

    async def _stand_in(self, found: tuple[str, str] | None) -> dict[str, str] | None:
        """A picture of another one like it, with a note that says so."""
        if found is None:
            return None
        file, note = found
        kept = self._stand_ins.get(file)
        if kept and time.time() - kept[0] < PHOTO_KEPT:
            photo = kept[1]
        else:
            photo = read_photo(await self._fetch(COMMONS, ask_file(file)))
            self._keep(self._stand_ins, file, photo)
        return {**photo, "note": note} if photo else None

    @staticmethod
    def _keep(store: dict[str, tuple[float, Any]], key: str, value: Any) -> None:
        store.pop(key, None)
        while len(store) >= CACHE_SIZE:
            store.pop(next(iter(store)))
        store[key] = (time.time(), value)


class NinerCoordinator(WatchedCoordinator[Sky]):
    """Aircraft."""

    def __init__(self, hass: HomeAssistant, entry: NinerConfigEntry) -> None:
        """Set the shape of the search."""
        options = {**entry.data, **entry.options}
        super().__init__(
            hass,
            entry,
            DOMAIN,
            slow=options.get(CONF_BACKGROUND, DEFAULT_BACKGROUND),
            fast=options.get(CONF_WATCHED, DEFAULT_WATCHED),
        )
        scale = KM_PER_MILE if self.metric else 1.0
        self.reach = options.get(CONF_RANGE, DEFAULT_RANGE_MILES * scale) / scale
        self.near = min(
            options.get(CONF_NEAR, DEFAULT_NEAR_MILES * scale) / scale, self.reach
        )
        self._routes: dict[str, tuple[float, list[dict[str, Any]]]] = {}
        self._photos: dict[str, tuple[float, dict[str, str] | None]] = {}

    # ------------------------------------------------------------ positions

    async def _async_update_data(self) -> Sky:
        lat, lon = self.place
        # The middle is rounded to 0.01 degree, so the exact spot is not sent.
        # The search is widened by a mile to make up for it.
        url = POSITIONS_URL.format(
            lat=round(lat, 2),
            lon=round(lon, 2),
            dist=min(250, math.ceil((self.reach + 1) / 1.15078)),
        )
        try:
            body = await self._fetch(url)
            planes, raw = read_all(body, lat, lon, self.reach)
        except (UpdateFailed, ValueError) as error:
            if self.data and time.time() - self.data.stamp < GRACE_SECONDS:
                _LOGGER.debug("Keeping the last positions: %s", error)
                return self.data
            if isinstance(error, UpdateFailed):
                raise
            raise UpdateFailed(f"adsb.fi: {error}") from error
        stamp = body.get("now")
        if isinstance(stamp, (int, float)) and stamp > 0:
            stamp = stamp / 1000 if stamp > 1e11 else float(stamp)
        else:
            stamp = time.time()
        sky = Sky(planes, raw, stamp)
        sky.summary = summarize(
            planes, self.near, metric=self.metric, place=self.place_name
        )
        if (focus := sky.summary.focus) is not None:
            sky.route = await self._route_text(focus)
        return sky

    # --------------------------------------------------- routes and photos

    async def _route_text(self, plane: Aircraft) -> str | None:
        try:
            leg = current_leg(plane, await self.async_stops(plane.callsign))
        except UpdateFailed:
            return None  # A summary without a route is still a summary.
        return f"{leg[0]['city']} to {leg[1]['city']}" if leg else None

    async def async_stops(self, callsign: str) -> list[dict[str, Any]]:
        """The airports a flight number serves; empty if none are listed."""
        callsign = callsign.strip().upper()
        if not AIRLINE_CALLSIGN.match(callsign):
            return []
        kept = self._routes.get(callsign)
        if kept and time.time() - kept[0] < ROUTE_KEPT:
            return kept[1]
        url = ROUTE_URL.format(start=callsign[:2], callsign=callsign)
        try:
            async with self._session.get(
                url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT
            ) as reply:
                if reply.status == 404:
                    stops = []
                else:
                    reply.raise_for_status()
                    stops = read_stops(await reply.json(content_type=None))
        except (aiohttp.ClientError, TimeoutError, ValueError) as error:
            raise UpdateFailed(f"adsb.lol: {error}") from error
        self._keep(self._routes, callsign, stops)
        return stops

    async def async_photo(
        self, code: str, registration: str, model: str = ""
    ) -> dict[str, str] | None:
        """A photograph of one aircraft, or else of another of its type."""
        return await self._own_photo(code, registration, model) or await self._stand_in(
            typical_aircraft(model)
        )

    async def _own_photo(
        self, code: str, registration: str, model: str
    ) -> dict[str, str] | None:
        """A small photograph of one aircraft, with its page and photographer."""
        code = code.strip().upper()
        if not HEX.match(code):
            return None
        kept = self._photos.get(code)
        if kept and time.time() - kept[0] < PHOTO_KEPT:
            return kept[1]
        params = {"m": code, "n": "1"}
        if registration := re.sub(r"[^A-Za-z0-9-]", "", registration):
            params["r"] = registration
        body = await self._album(PHOTO_URL, params)
        listed = body.get("data") if isinstance(body, dict) else None
        first = listed[0] if isinstance(listed, list) and listed else None
        photo = None
        if isinstance(first, dict):
            image, link = text(first.get("image")), text(first.get("link"))
            if (
                PHOTO_HOST.match(image)
                and PHOTO_HOST.match(link)
                and await self._pictured(code, model)
            ):
                photo = {
                    "image": image,
                    "link": link,
                    "photographer": text(first.get("photographer")),
                }
        self._keep(self._photos, code, photo)
        return photo

    async def _pictured(self, code: str, model: str) -> bool:
        """Whether the album has this aircraft, not an earlier one with its number."""
        if not model.strip():
            return True  # It does not say what it is, so there is nothing to compare.
        raw = self.data.raw if self.data else []
        described = next(
            (text(one.get("desc")) for one in raw if text(one.get("hex")).upper() == code), ""
        )
        record = await self._album(ALBUM_URL, {"m": code})
        filed = text(record.get("model")) if isinstance(record, dict) else ""
        return same_type(model, described, filed)

    async def _album(self, url: str, params: dict[str, str]) -> Any:
        """Ask airport-data.com, which says 404 when it has nothing."""
        try:
            async with self._session.get(
                url, params=params, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT
            ) as reply:
                if reply.status == 404:
                    return None
                reply.raise_for_status()
                return await reply.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as error:
            raise UpdateFailed(f"airport-data.com: {error}") from error

    # ----------------------------------------------------------- the card

    @callback
    def card_data(self) -> dict[str, Any]:
        """What each card is sent after a download."""
        lat, lon = self.place
        sky = self.data if self.last_update_success else None
        summary = sky.summary if sky else None
        return {
            "ok": sky is not None,
            "aircraft": sky.raw if sky else [],
            "stamp": sky.stamp if sky else None,
            "center": [lat, lon],
            "range": self.reach,
            "near": self.near,
            "metric": self.metric,
            "headline": summary.headline if summary else None,
            "details": summary.details if summary else None,
            "low": summary.low if summary else False,
            "route": sky.route if sky else None,
        }


class SeaCoordinator(WatchedCoordinator[Sea]):
    """Ships, from Open Waters AIS."""

    def __init__(self, hass: HomeAssistant, entry: NinerConfigEntry) -> None:
        """Set the shape of the search."""
        super().__init__(
            hass, entry, f"{DOMAIN}_ships", slow=SHIPS_BACKGROUND, fast=SHIPS_WATCHED
        )
        options = {**entry.data, **entry.options}
        scale = KM_PER_MILE if self.metric else 1.0
        self.reach = (
            options.get(CONF_SHIP_RANGE, DEFAULT_SHIP_RANGE_MILES * scale) / scale
        )
        self.near = min(
            options.get(CONF_SHIP_NEAR, DEFAULT_SHIP_NEAR_MILES * scale) / scale,
            self.reach,
        )
        self._photos: dict[str, tuple[float, dict[str, str] | None]] = {}

    async def _async_update_data(self) -> Sea:
        lat, lon = self.place
        # As for aircraft: a rounded middle, and a mile more to make up for it.
        middle, across = round(lat, 2), round(lon, 2)
        high = (self.reach + 1) / 69
        wide = high / max(0.1, math.cos(math.radians(middle)))
        url = SHIPS_URL.format(
            south=round(max(-90, middle - high), 2),
            north=round(min(90, middle + high), 2),
            west=round(max(-180, across - wide), 2),
            east=round(min(180, across + wide), 2),
        )
        now = time.time()
        try:
            body = await self._fetch(url)
            ships = read_ships(body, lat, lon, self.reach, now)
        except (UpdateFailed, ValueError) as error:
            if self.data and now - self.data.stamp < SHIP_GRACE_SECONDS:
                _LOGGER.debug("Keeping the last ship positions: %s", error)
                return self.data
            if isinstance(error, UpdateFailed):
                raise
            raise UpdateFailed(f"Open Waters: {error}") from error
        return Sea(
            ships,
            read_credits(body),
            now,
            summarize_ships(
                ships,
                self.near,
                metric=self.metric,
                place=self.place_name,
                unheard=hearing(body, now),
            ),
        )

    async def async_photo(self, ship_id: str) -> dict[str, str] | None:
        """A photograph of a ship now listed, or else of a sister."""
        ship = next((s for s in self.data.ships if s.id == ship_id), None) if self.data else None
        if ship is None:
            return None
        return await self._own_photo(ship) or await self._stand_in(
            sister_ship(ship.name, ship.flag, ship.length)
        )

    async def _own_photo(self, ship: Ship) -> dict[str, str] | None:
        """One that Commons has and that is surely of it."""
        if ship.imo is None:
            return None
        key = f"{ship.imo} {ship.name}"
        kept = self._photos.get(key)
        if kept and time.time() - kept[0] < PHOTO_KEPT:
            return kept[1]
        photo = None
        if found := read_ship_category(
            await self._fetch(COMMONS, ask_ship(ship.imo)), ship.name
        ):
            category, item = found
            if item and (
                main := read_main_image(await self._fetch(WIKIDATA, ask_main_image(item)))
            ):
                photo = read_photo(await self._fetch(COMMONS, ask_file(main)))
            if photo is None:
                photo = pick_photo(await self._fetch(COMMONS, ask_files(category)), ship.name)
        self._keep(self._photos, key, photo)
        return photo

    @callback
    def card_data(self, resting: str) -> dict[str, Any]:
        """What each ship card is sent after a download."""
        lat, lon = self.place
        sea = self.data if self.last_update_success else None
        summary = sea.summary if sea else None
        return {
            "ok": sea is not None,
            "ships": for_card(sea.ships, resting) if sea else [],
            "at_rest": sum(not ship.under_way for ship in sea.ships) if sea else 0,
            "stamp": sea.stamp if sea else None,
            "credits": sea.credits if sea else [],
            "center": [lat, lon],
            "range": self.reach,
            "near": self.near,
            "metric": self.metric,
            "calm": summary is None or summary.focus is None,
            "silent": bool(summary and summary.near is None),
            "headline": summary.headline if summary else None,
            "details": summary.details if summary else None,
        }


def ships_wanted(entry: NinerConfigEntry) -> bool:
    """Whether ships are switched on."""
    return bool({**entry.data, **entry.options}.get(CONF_SHIPS, False))
