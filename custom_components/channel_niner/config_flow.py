"""Setting up Channel Niner."""

from __future__ import annotations

import math
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import UnitOfLength
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
)

from .const import (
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
)
from .coordinator import NinerConfigEntry


def _number(low: int, high: int, unit: str) -> NumberSelector:
    return NumberSelector(
        NumberSelectorConfig(
            min=low, max=high, step=1, unit_of_measurement=unit, mode=NumberSelectorMode.BOX
        )
    )


def _schema(hass: HomeAssistant, now: dict[str, Any], *, pace: bool) -> vol.Schema:
    """Distances are asked for, and kept, in the home's own unit."""
    metric = hass.config.units.length_unit != UnitOfLength.MILES
    unit = "km" if metric else "mi"
    fields: dict[Any, Any] = {
        vol.Required(CONF_ZONE, default=now.get(CONF_ZONE, DEFAULT_ZONE)): EntitySelector(
            EntitySelectorConfig(domain="zone")
        ),
        vol.Required(
            CONF_RANGE, default=now.get(CONF_RANGE, 16 if metric else DEFAULT_RANGE_MILES)
        ): _number(3, 160 if metric else 100, unit),
        vol.Required(
            CONF_NEAR, default=now.get(CONF_NEAR, 8 if metric else DEFAULT_NEAR_MILES)
        ): _number(1, 80 if metric else 50, unit),
    }
    fields[vol.Required(CONF_SHIPS, default=now.get(CONF_SHIPS, False))] = BooleanSelector()
    if pace:
        fields[
            vol.Required(
                CONF_SHIP_RANGE,
                default=now.get(CONF_SHIP_RANGE, 32 if metric else DEFAULT_SHIP_RANGE_MILES),
            )
        ] = _number(3, 160 if metric else 100, unit)
        fields[
            vol.Required(
                CONF_SHIP_NEAR,
                default=now.get(CONF_SHIP_NEAR, 8 if metric else DEFAULT_SHIP_NEAR_MILES),
            )
        ] = _number(1, 80 if metric else 50, unit)
        fields[
            vol.Required(CONF_WATCHED, default=now.get(CONF_WATCHED, DEFAULT_WATCHED))
        ] = _number(10, 120, "s")
        fields[
            vol.Required(CONF_BACKGROUND, default=now.get(CONF_BACKGROUND, DEFAULT_BACKGROUND))
        ] = _number(30, 3600, "s")
    return vol.Schema(fields)


def _check(answers: dict[str, Any]) -> dict[str, str]:
    if answers[CONF_NEAR] > answers[CONF_RANGE]:
        return {CONF_NEAR: "near_beyond_range"}
    if answers.get(CONF_SHIP_NEAR, 0) > answers.get(CONF_SHIP_RANGE, math.inf):
        return {CONF_SHIP_NEAR: "near_beyond_range"}
    return {}


class NinerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Ask where to look and how far."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The only step."""
        errors: dict[str, str] = {}
        if user_input is not None and not (errors := _check(user_input)):
            return self.async_create_entry(title="Channel Niner", data={}, options=user_input)
        return self.async_show_form(
            step_id="user",
            data_schema=_schema(self.hass, user_input or {}, pace=False),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: NinerConfigEntry) -> NinerOptionsFlow:
        """Change the answers later."""
        return NinerOptionsFlow()


class NinerOptionsFlow(OptionsFlow):
    """The same questions, and how often to look."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The only step."""
        errors: dict[str, str] = {}
        if user_input is not None and not (errors := _check(user_input)):
            return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=_schema(
                self.hass, user_input or dict(self.config_entry.options), pace=True
            ),
            errors=errors,
        )
