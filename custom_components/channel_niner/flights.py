"""Reading aircraft reports, checking routes, and describing the sky.

Nothing here depends on Home Assistant, so it can be tested on its own.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Any

from .const import LOW_FEET, LOW_SHARE_OF_NEAR, MAX_AGE_SECONDS

KM_PER_MILE = 1.609344
AIRLINE_CALLSIGN = re.compile(r"^[A-Z]{3}[0-9][A-Z0-9]{0,4}$")
COMPASS = (
    "north",
    "northeast",
    "east",
    "southeast",
    "south",
    "southwest",
    "west",
    "northwest",
)
# What the card needs; the rest of each report is not passed on.
CARD_FIELDS = (
    "hex",
    "flight",
    "r",
    "t",
    "desc",
    "ownOp",
    "category",
    "lat",
    "lon",
    "alt_baro",
    "alt_geom",
    "gs",
    "track",
    "true_heading",
    "track_rate",
    "baro_rate",
    "geom_rate",
    "seen_pos",
)


def number(value: Any) -> float | None:
    """Return a finite number, or None."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) else None


def text(value: Any) -> str:
    """Return trimmed text, or an empty string."""
    return value.strip() if isinstance(value, str) else ""


def miles_between(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in statute miles."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = (
        math.sin((p2 - p1) / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )
    return 7917.5 * math.asin(min(1.0, math.sqrt(h)))


@dataclass(frozen=True)
class Aircraft:
    """One aircraft in the air, as last reported."""

    id: str
    callsign: str
    registration: str
    type_code: str
    category: str
    lat: float
    lon: float
    altitude: float | None
    speed: float | None
    track: float | None
    climb: float
    miles: float

    @property
    def name(self) -> str:
        """The callsign, or else the registration."""
        return self.callsign or self.registration

    @property
    def is_helicopter(self) -> bool:
        """Whether it broadcasts the rotorcraft category."""
        return self.category == "A7"


def read_aircraft(
    raw: Any, lat: float, lon: float, reach: float
) -> tuple[Aircraft, dict[str, Any]] | None:
    """Return a usable report and what the card needs of it, or None."""
    if not isinstance(raw, dict):
        return None
    at_lat, at_lon = number(raw.get("lat")), number(raw.get("lon"))
    code = text(raw.get("hex"))
    if at_lat is None or at_lon is None or not code or raw.get("alt_baro") == "ground":
        return None
    age = number(raw.get("seen_pos"))
    if age is None or age > MAX_AGE_SECONDS:
        return None
    miles = miles_between(lat, lon, at_lat, at_lon)
    if miles > reach:
        return None

    def first(*names: str) -> float | None:
        return next(
            (value for name in names if (value := number(raw.get(name))) is not None),
            None,
        )

    aircraft = Aircraft(
        id=code,
        callsign=text(raw.get("flight")).upper(),
        registration=text(raw.get("r")).upper(),
        type_code=text(raw.get("t")).upper(),
        category=text(raw.get("category")).upper(),
        lat=at_lat,
        lon=at_lon,
        altitude=first("alt_baro", "alt_geom"),
        speed=first("gs"),
        track=first("track", "true_heading"),
        climb=first("baro_rate", "geom_rate") or 0.0,
        miles=miles,
    )
    return aircraft, {key: raw[key] for key in CARD_FIELDS if key in raw}


def read_all(
    body: Any, lat: float, lon: float, reach: float
) -> tuple[list[Aircraft], list[dict[str, Any]]]:
    """Read a whole download, nearest aircraft first."""
    listed = body.get("ac") if isinstance(body, dict) else None
    if not isinstance(listed, list):
        raise ValueError("no aircraft list in the reply")
    found = [
        item for raw in listed if (item := read_aircraft(raw, lat, lon, reach))
    ]
    found.sort(key=lambda item: item[0].miles)
    return [item[0] for item in found], [item[1] for item in found]


# ------------------------------------------------------------------ routes


def read_stops(body: Any) -> list[dict[str, Any]]:
    """The airports a flight number serves, in order."""
    listed = body.get("_airports") if isinstance(body, dict) else None
    stops = []
    for stop in listed if isinstance(listed, list) else []:
        if not isinstance(stop, dict):
            continue
        lat, lon = number(stop.get("lat")), number(stop.get("lon"))
        code = text(stop.get("iata")) or text(stop.get("icao"))
        city = text(stop.get("location")) or text(stop.get("name")) or code
        if lat is None or lon is None or not code:
            continue
        stops.append({"code": code, "city": city, "lat": lat, "lon": lon})
    return stops


def leg_fits(plane: Aircraft, start: dict[str, Any], end: dict[str, Any]) -> bool:
    """Whether an aircraft could be flying this leg, given what it is doing."""
    whole = miles_between(start["lat"], start["lon"], end["lat"], end["lon"])
    gone = miles_between(start["lat"], start["lon"], plane.lat, plane.lon)
    left = miles_between(plane.lat, plane.lon, end["lat"], end["lon"])
    if gone + left > whole * 1.08 + 40:
        return False  # Off to one side of it.
    if left < 40 and left < gone and plane.climb > 300:
        return False  # Climbing away from where it should land.
    if gone < 40 and gone < left and plane.climb < -300:
        return False  # Coming down where it should be leaving.
    altitude = plane.altitude if plane.altitude is not None else math.inf
    return not (altitude < 12000 and gone > 100 and left > 100)


def current_leg(
    plane: Aircraft, stops: list[dict[str, Any]]
) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """The leg being flown: it fits, and lies closest to the way ahead."""
    best = None
    best_ahead = -math.inf
    for start, end in zip(stops, stops[1:], strict=False):
        if not leg_fits(plane, start, end):
            continue
        ahead = 0.0
        if plane.track is not None:
            x = (end["lon"] - plane.lon) * math.cos(math.radians(plane.lat))
            y = end["lat"] - plane.lat
            track = math.radians(plane.track)
            ahead = (x * math.sin(track) + y * math.cos(track)) / (
                math.hypot(x, y) or 1.0
            )
        if ahead > best_ahead:
            best, best_ahead = (start, end), ahead
    return best


# ----------------------------------------------------------------- summary


@dataclass(frozen=True)
class Summary:
    """The sky in one headline and one sentence."""

    headline: str
    details: str
    near: int
    low: bool
    focus: Aircraft | None


def summarize(
    planes: list[Aircraft], near: float, *, metric: bool, place: str = "home"
) -> Summary:
    """Describe the aircraft, which must be sorted nearest first."""
    unit = "km" if metric else "mi"
    scale = KM_PER_MILE if metric else 1.0
    close = [plane for plane in planes if plane.miles <= near]
    mention = near * LOW_SHARE_OF_NEAR
    low = next(
        (
            plane
            for plane in close
            if plane.miles <= mention
            and plane.altitude is not None
            and plane.altitude < LOW_FEET
        ),
        None,
    )
    rotor = next(
        (p for p in close if p.miles <= mention and p.is_helicopter), None
    )
    span = f"{near * scale:.0f} {unit}"
    if not close:
        beyond = f"; {len(planes)} farther out" if planes else ""
        return Summary(
            f"Quiet skies near {place}",
            f"No aircraft within {span}{beyond}.",
            0,
            False,
            None,
        )
    count = len(close)
    if low:
        headline = "Low-altitude flight nearby"
    elif rotor:
        headline = "Helicopter nearby"
    elif count >= 5:
        headline = "Busy skies nearby"
    elif count >= 3:
        headline = "Several flights nearby"
    else:
        headline = "Two flights nearby" if count == 2 else "One flight nearby"

    plane = low or rotor or close[0]
    kind = "Helicopter" if plane.is_helicopter else "Flight" if plane.callsign else "Aircraft"
    parts = [" ".join(bit for bit in (kind, plane.name) if bit)]
    if plane.type_code:
        parts.append(f" ({plane.type_code})")
    parts.append(f" is {plane.miles * scale:.1f} {unit} away ")
    if plane.altitude is None:
        parts.append("with altitude unreported")
    elif plane.altitude < 100:
        parts.append("near the ground")
    else:
        parts.append(f"at {plane.altitude:,.0f} ft")
    if plane.track is not None:
        parts.append(f", heading {COMPASS[round(plane.track / 45) % 8]}")
        if plane.speed is not None:
            speed = plane.speed * 1.15078 * scale
            parts.append(f" at {speed:.0f} {'km/h' if metric else 'mph'}")
    if plane.climb > 150:
        parts.append(" and climbing")
    elif plane.climb < -150:
        parts.append(" and descending")
    if count > 1:
        parts.append(f"; {count} aircraft within {span}")
    return Summary(headline, "".join(parts) + ".", count, low is not None, plane)
