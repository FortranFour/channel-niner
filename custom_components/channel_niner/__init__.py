"""Channel Niner: the aircraft flying near home."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.typing import ConfigType
from homeassistant.helpers.update_coordinator import UpdateFailed

from .const import DOMAIN, VERSION
from .coordinator import (
    Niner,
    NinerConfigEntry,
    NinerCoordinator,
    SeaCoordinator,
    ships_wanted,
)
from .sensor import SHIP_SENSORS
from .ships import RESTING_CHOICES

PLATFORMS = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
STATIC = f"/{DOMAIN}_static"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the card and answer it."""
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STATIC, str(Path(__file__).parent / "www"), True)]
    )
    add_extra_js_url(hass, f"{STATIC}/channel-niner-card.js?v={VERSION}")
    websocket_api.async_register_command(hass, ws_subscribe)
    websocket_api.async_register_command(hass, ws_subscribe_ships)
    websocket_api.async_register_command(hass, ws_route)
    websocket_api.async_register_command(hass, ws_photo)
    websocket_api.async_register_command(hass, ws_ship_photo)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: NinerConfigEntry) -> bool:
    """Start downloading positions."""
    coordinator = NinerCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = Niner(coordinator)
    if ships_wanted(entry):
        entry.runtime_data.sea = SeaCoordinator(hass, entry)
        # Aircraft go on without ships if Open Waters cannot be reached.
        await entry.runtime_data.sea.async_refresh()
    else:
        registry = er.async_get(hass)
        for item in SHIP_SENSORS:
            if entity_id := registry.async_get_entity_id(
                Platform.SENSOR, DOMAIN, f"{entry.entry_id}_{item.key}"
            ):
                registry.async_remove(entity_id)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_reload(hass: HomeAssistant, entry: NinerConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: NinerConfigEntry) -> bool:
    """Stop."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


@callback
def _running(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> Niner | None:
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            return entry.runtime_data
    connection.send_error(msg["id"], "not_ready", "Channel Niner is not set up or running")
    return None


@callback
def _coordinator(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> NinerCoordinator | None:
    running = _running(hass, connection, msg)
    return running.sky if running else None


@callback
def _follow(
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
    coordinator: NinerCoordinator | SeaCoordinator,
    read: Callable[[], dict[str, Any]],
) -> None:
    """Send a card what is there now and after each download, while it is on screen."""

    @callback
    def send() -> None:
        connection.send_message(websocket_api.event_message(msg["id"], read()))

    stop_listening = coordinator.async_add_listener(send)
    stop_watching = coordinator.async_watch()

    @callback
    def leave() -> None:
        stop_listening()
        stop_watching()

    connection.subscriptions[msg["id"]] = leave
    connection.send_result(msg["id"])
    send()


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@callback
def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The aircraft."""
    if coordinator := _coordinator(hass, connection, msg):
        _follow(connection, msg, coordinator, coordinator.card_data)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/subscribe_ships",
        vol.Optional("resting", default="large"): vol.In(RESTING_CHOICES),
    }
)
@callback
def ws_subscribe_ships(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The ships."""
    if (running := _running(hass, connection, msg)) is None:
        return
    if (sea := running.sea) is None:
        connection.send_error(msg["id"], "ships_off", "Ships are switched off")
        return
    _follow(connection, msg, sea, lambda: sea.card_data(msg["resting"]))


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/route",
        vol.Required("callsign"): vol.All(str, vol.Length(max=12)),
    }
)
@websocket_api.async_response
async def ws_route(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """The airports a flight number serves."""
    if (coordinator := _coordinator(hass, connection, msg)) is None:
        return
    try:
        stops = await coordinator.async_stops(msg["callsign"])
    except UpdateFailed as error:
        connection.send_error(msg["id"], "unavailable", str(error))
        return
    connection.send_result(msg["id"], {"stops": stops})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/photo",
        vol.Required("hex"): vol.All(str, vol.Length(max=8)),
        vol.Optional("registration", default=""): vol.All(str, vol.Length(max=16)),
        vol.Optional("model", default=""): vol.All(str, vol.Length(max=8)),
    }
)
@websocket_api.async_response
async def ws_photo(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """A photograph of one aircraft."""
    if (coordinator := _coordinator(hass, connection, msg)) is None:
        return
    try:
        photo = await coordinator.async_photo(
            msg["hex"], msg["registration"], msg["model"]
        )
    except UpdateFailed as error:
        connection.send_error(msg["id"], "unavailable", str(error))
        return
    connection.send_result(msg["id"], {"photo": photo})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/ship_photo",
        vol.Required("ship"): vol.All(str, vol.Length(max=12)),
    }
)
@websocket_api.async_response
async def ws_ship_photo(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """A photograph of one ship."""
    if (running := _running(hass, connection, msg)) is None:
        return
    try:
        photo = await running.sea.async_photo(msg["ship"]) if running.sea else None
    except UpdateFailed as error:
        connection.send_error(msg["id"], "unavailable", str(error))
        return
    connection.send_result(msg["id"], {"photo": photo})
