"""Channel Niner: the aircraft flying near home."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.helpers.update_coordinator import UpdateFailed

from .const import DOMAIN, VERSION
from .coordinator import NinerConfigEntry, NinerCoordinator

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
    websocket_api.async_register_command(hass, ws_route)
    websocket_api.async_register_command(hass, ws_photo)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: NinerConfigEntry) -> bool:
    """Start downloading positions."""
    coordinator = NinerCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_reload(hass: HomeAssistant, entry: NinerConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: NinerConfigEntry) -> bool:
    """Stop."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


@callback
def _coordinator(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> NinerCoordinator | None:
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            return entry.runtime_data
    connection.send_error(msg["id"], "not_ready", "Channel Niner is not set up or running")
    return None


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@callback
def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send a card the sky now and after each download, while it is on screen."""
    if (coordinator := _coordinator(hass, connection, msg)) is None:
        return

    @callback
    def send() -> None:
        connection.send_message(
            websocket_api.event_message(msg["id"], coordinator.card_data())
        )

    stop_listening = coordinator.async_add_listener(send)
    stop_watching = coordinator.async_watch()

    @callback
    def leave() -> None:
        stop_listening()
        stop_watching()

    connection.subscriptions[msg["id"]] = leave
    connection.send_result(msg["id"])
    send()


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
        photo = await coordinator.async_photo(msg["hex"], msg["registration"])
    except UpdateFailed as error:
        connection.send_error(msg["id"], "unavailable", str(error))
        return
    connection.send_result(msg["id"], {"photo": photo})
