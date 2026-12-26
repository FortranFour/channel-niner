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
from .coordinator import NinerConfigEntry, NinerCoordinator, Sky

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class NinerSensorDescription(SensorEntityDescription):
    """A sensor and how to read it from the sky."""

    value: Callable[[Sky], StateType]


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


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NinerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors."""
    async_add_entities(NinerSensor(entry.runtime_data, item) for item in SENSORS)


class NinerSensor(CoordinatorEntity[NinerCoordinator], SensorEntity):
    """One fact about the sky."""

    _attr_has_entity_name = True
    _attr_attribution = "Positions: adsb.fi. Routes: adsb.lol."
    _unrecorded_attributes = frozenset(
        {"details", "callsign", "registration", "aircraft_type", "altitude", "route", "low"}
    )
    entity_description: NinerSensorDescription

    def __init__(
        self, coordinator: NinerCoordinator, description: NinerSensorDescription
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
        return self.entity_description.value(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """The sentence behind the headline, and the aircraft it is about."""
        sky = self.coordinator.data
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
