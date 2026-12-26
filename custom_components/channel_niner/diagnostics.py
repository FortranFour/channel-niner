"""Diagnostics, without saying where home is."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import NinerConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: NinerConfigEntry
) -> dict[str, Any]:
    """Settings and counts. Aircraft positions would give the place away."""
    coordinator = entry.runtime_data.sky
    sea = entry.runtime_data.sea
    sky = coordinator.data
    return {
        "options": {key: value for key, value in entry.options.items() if key != "zone"},
        "metric": coordinator.metric,
        "interval_seconds": coordinator.update_interval.total_seconds()
        if coordinator.update_interval
        else None,
        "last_update_success": coordinator.last_update_success,
        "aircraft": len(sky.planes) if sky else 0,
        "types": sorted({plane.type_code for plane in sky.planes}) if sky else [],
        "ships": {
            "last_update_success": sea.last_update_success,
            "count": len(sea.data.ships) if sea.data else 0,
            "under_way": sum(ship.under_way for ship in sea.data.ships) if sea.data else 0,
        }
        if sea
        else None,
    }
