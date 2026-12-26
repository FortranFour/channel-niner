"""Sensors that describe the sky near home."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import (
    NinerConfigEntry,
    NinerCoordinator,
    Sea,
    SeaCoordinator,
    Sky,
)
from .ships import NAMES

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class NinerSensorDescription(SensorEntityDescription):
    """A sensor and how to read it from the sky."""

    value: Callable[[Any], StateType]


SENSORS = (
    NinerSensorDescription(
        key="summary",
        translation_key="summary",
        value=lambda sky: sky.summary.headline if sky.summary else None,
    ),
    NinerSensorDescription(
        key="nearby",
        translation_key="nearby",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda sky: sky.summary.near if sky.summary else None,
    ),
    NinerSensorDescription(
        key="closest",
        translation_key="closest",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.MILES,
        suggested_display_precision=1,
        value=lambda sky: round(sky.planes[0].miles, 2) if sky.planes else None,
    ),
)


def _closest_ship(sea: Sea) -> float | None:
    return next((round(ship.miles, 2) for ship in sea.ships if ship.under_way), None)


SHIP_SENSORS = (
    NinerSensorDescription(
        key="ship_summary",
        translation_key="ship_summary",
        value=lambda sea: sea.summary.headline if sea.summary else None,
    ),
    NinerSensorDescription(
        key="ships_nearby",
        translation_key="ships_nearby",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda sea: sea.summary.near if sea.summary else None,
    ),
    NinerSensorDescription(
        key="closest_ship",
        translation_key="closest_ship",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.MILES,
        suggested_display_precision=1,
        value=_closest_ship,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NinerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors."""
    running = entry.runtime_data
    async_add_entities(SkySensor(running.sky, item) for item in SENSORS)
    if running.sea:
        async_add_entities(SeaSensor(running.sea, item) for item in SHIP_SENSORS)


class NinerSensor[CoordinatorT: (NinerCoordinator, SeaCoordinator)](
    CoordinatorEntity[CoordinatorT], SensorEntity
):
    """One fact about what is near."""

    _attr_has_entity_name = True
    entity_description: NinerSensorDescription

    def __init__(
        self, coordinator: CoordinatorT, description: NinerSensorDescription
    ) -> None:
        """Tie the sensor to the shared download."""
        super().__init__(coordinator)
        self.entity_description = description
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Channel Niner",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://github.com/FortranFour/channel-niner",
        )

    @property
    def native_value(self) -> StateType:
        """The value after the last download."""
        data = self.coordinator.data
        return self.entity_description.value(data) if data else None


class SkySensor(NinerSensor[NinerCoordinator]):
    """One fact about the sky."""

    _attr_attribution = "Positions: adsb.fi. Routes: adsb.lol."
    _unrecorded_attributes = frozenset(
        {"details", "callsign", "registration", "aircraft_type", "altitude", "route", "low"}
    )

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """The sentence behind the headline, and the aircraft it is about."""
        sky: Sky = self.coordinator.data
        if self.entity_description.key != "summary" or sky.summary is None:
            return None
        focus = sky.summary.focus
        return {
            "details": sky.summary.details,
            "low": sky.summary.low,
            "callsign": focus.callsign if focus else None,
            "registration": focus.registration if focus else None,
            "aircraft_type": focus.type_code if focus else None,
            "altitude": focus.altitude if focus else None,
            "route": sky.route,
        }


class SeaSensor(NinerSensor[SeaCoordinator]):
    """One fact about the water."""

    _attr_attribution = "Positions: Open Waters AIS and its sources."
    _unrecorded_attributes = frozenset(
        {"details", "ship", "ship_type", "length", "speed", "destination"}
    )

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """The sentence behind the headline, and the ship it is about."""
        sea: Sea = self.coordinator.data
        if self.entity_description.key != "ship_summary" or not (sea and sea.summary):
            return None
        focus = sea.summary.focus
        return {
            "details": sea.summary.details,
            "ship": focus.name if focus else None,
            "ship_type": NAMES[focus.kind] if focus else None,
            "length": focus.length if focus else None,
            "speed": focus.speed if focus else None,
            "destination": (focus.destination or None) if focus else None,
        }
