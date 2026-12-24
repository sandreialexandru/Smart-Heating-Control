"""Selector helpers and temperature units shared by the forms."""

from __future__ import annotations

import math
from typing import Any

import voluptuous as vol
from homeassistant.helpers import selector

from .const import (
    CONF_BOILER_IDLE_TEMP,
    CONF_COMP_BELOW,
    CONF_COMP_OFFSET,
    CONF_CUTOFF_HYSTERESIS,
    CONF_CUTOFF_TEMP,
    CONF_FROST_TEMP,
    CONF_HYSTERESIS,
    CONF_MAX_TEMP,
    CONF_NEARBY_TEMP,
    CONF_OCCUPANCY_MODE,
    CONF_PRICE_HIGH_OFFSET,
    CONF_PRICE_LOW_OFFSET,
    CONF_PV_OFFSET,
    CONF_ROOM_DIFF_ALERT,
    CONF_SEASON_TEMP,
    CONF_SECOND_HELP_BELOW,
    CONF_SECOND_OFFSET,
    CONF_SECOND_OUTDOOR,
    CONF_SOLAR_OFFSET,
    CONF_SOURCE_COLD_BELOW,
    CONF_STOP_TOLERANCE,
    CONF_TOLERANCE_HOT,
    CONF_TRV_BOOST_TEMP,
    CONF_WINDOW_DROP_DEGREES,
    CONF_WINDOW_IGNORE_ABOVE,
    OCCUPANCY_RAISE,
    PRESETS,
)
from .util import (
    delta_from_celsius,
    delta_to_celsius,
    from_celsius,
    is_fahrenheit,
    to_celsius,
)

CONF_NAME = "name"

# ---------------------------------------------------------------------------
# Selector helpers
# ---------------------------------------------------------------------------


def _entity(
    domain: str | list[str], *, multiple: bool = False, **kwargs: Any
) -> selector.EntitySelector:
    """Entity picker for one or more domains."""
    return selector.EntitySelector(
        selector.EntitySelectorConfig(domain=domain, multiple=multiple, **kwargs)
    )


def _number(
    minimum: float, maximum: float, step: float = 1, unit: str | None = None
) -> selector.NumberSelector:
    """Number box with limits, step and unit."""
    config = selector.NumberSelectorConfig(
        min=minimum, max=maximum, step=step, mode=selector.NumberSelectorMode.BOX
    )
    if unit:
        config["unit_of_measurement"] = unit
    return selector.NumberSelector(config)


def _select(options: list[str], key: str) -> selector.SelectSelector:
    """Drop-down list whose labels come from the translations (``key``)."""
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=options, translation_key=key, mode=selector.SelectSelectorMode.DROPDOWN
        )
    )


def _bool() -> selector.BooleanSelector:
    """On / off switch."""
    return selector.BooleanSelector()


def _text(multiline: bool = False) -> selector.TextSelector:
    """Text field, on one or more lines."""
    return selector.TextSelector(selector.TextSelectorConfig(multiline=multiline))


def _raises(values: dict[str, Any]) -> bool:
    """The occupancy sensors raise an occupied room (instead of lowering an empty one)."""
    return values.get(CONF_OCCUPANCY_MODE) == OCCUPANCY_RAISE


def _opt(key: str, values: dict[str, Any]) -> vol.Optional:
    """Optional field pre-filled with the current value (can be cleared)."""
    return vol.Optional(key, description={"suggested_value": values.get(key)})


def _tolerance_hot(values: dict[str, Any], defaults: dict[str, Any]) -> vol.Required:
    """The hot tolerance, with the cold one (the hysteresis) when none is saved yet."""
    cold = values.get(CONF_HYSTERESIS, defaults.get(CONF_HYSTERESIS))
    return vol.Required(CONF_TOLERANCE_HOT, default=values.get(CONF_TOLERANCE_HOT, cold))


def _req(key: str, values: dict[str, Any], defaults: dict[str, Any]) -> vol.Required:
    """Required field with the current value, else the default."""
    return vol.Required(key, default=values.get(key, defaults.get(key)))


def _merge(
    current: dict[str, Any], schema: vol.Schema, user_input: dict[str, Any]
) -> dict[str, Any]:
    """Merge a step into the stored values; cleared optional fields are removed."""
    result = dict(current)
    for marker in schema.schema:
        key = str(getattr(marker, "schema", marker))
        if key in user_input:
            result[key] = user_input[key]
        else:
            result.pop(key, None)
    return result


# ---------------------------------------------------------------------------
# Temperature unit of the house. Values are stored in °C; the forms show them
# in the unit of the house and convert what the user enters back to °C.
# ---------------------------------------------------------------------------
UNIT_CELSIUS = "celsius"
UNIT_FAHRENHEIT = "fahrenheit"

TEMP_ABSOLUTE_KEYS = {
    CONF_CUTOFF_TEMP,
    CONF_SEASON_TEMP,
    CONF_COMP_BELOW,
    CONF_WINDOW_IGNORE_ABOVE,
    CONF_FROST_TEMP,
    CONF_MAX_TEMP,
    CONF_NEARBY_TEMP,
    CONF_TRV_BOOST_TEMP,
    CONF_BOILER_IDLE_TEMP,
    CONF_SOURCE_COLD_BELOW,
    CONF_SECOND_OUTDOOR,
    *(f"temp_{p}" for p in PRESETS),
}
TEMP_DELTA_KEYS = {
    CONF_CUTOFF_HYSTERESIS,
    CONF_COMP_OFFSET,
    CONF_PRICE_HIGH_OFFSET,
    CONF_PRICE_LOW_OFFSET,
    CONF_PV_OFFSET,
    CONF_ROOM_DIFF_ALERT,
    CONF_HYSTERESIS,
    CONF_TOLERANCE_HOT,
    CONF_STOP_TOLERANCE,
    CONF_WINDOW_DROP_DEGREES,
    CONF_SOLAR_OFFSET,
    CONF_SECOND_OFFSET,
    CONF_SECOND_HELP_BELOW,
}


def _fahrenheit(unit: str | None) -> bool:
    """True when the forms are in °F."""
    return is_fahrenheit(unit)


def _shown(values: dict[str, Any], unit: str | None) -> dict[str, Any]:
    """Stored values (°C) as the form shows them."""
    if not _fahrenheit(unit):
        return dict(values)
    out = dict(values)
    for key, value in values.items():
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            continue
        if key in TEMP_ABSOLUTE_KEYS:
            out[key] = round(float(from_celsius(value, unit)), 1)
        elif key in TEMP_DELTA_KEYS:
            out[key] = round(float(delta_from_celsius(value, unit)), 2)
    return out


def _kept(user_input: dict[str, Any] | None, unit: str | None) -> dict[str, Any]:
    """What the user entered, converted back to °C for storage."""
    values = dict(user_input or {})
    if not _fahrenheit(unit):
        return values
    for key, value in list(values.items()):
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            continue
        if key in TEMP_ABSOLUTE_KEYS:
            values[key] = round(float(to_celsius(value, unit)), 3)
        elif key in TEMP_DELTA_KEYS:
            values[key] = round(float(delta_to_celsius(value, unit)), 3)
    return values


def _unitize(schema: vol.Schema, unit: str | None) -> vol.Schema:
    """Number fields of temperatures in the unit of the house."""
    if not _fahrenheit(unit):
        return schema
    fields: dict[Any, Any] = {}
    for marker, field in schema.schema.items():
        key = str(getattr(marker, "schema", marker))
        absolute = key in TEMP_ABSOLUTE_KEYS
        if (absolute or key in TEMP_DELTA_KEYS) and isinstance(field, selector.NumberSelector):
            config = dict(field.config)
            for bound, rounding in (("min", math.floor), ("max", math.ceil)):
                if config.get(bound) is not None:
                    value = float(config[bound])
                    converted = value * 1.8 + 32 if absolute else value * 1.8
                    # Rounded outwards to a tenth, so a converted value at the limit
                    # is accepted and a small minimum (e.g. 0.1 °C) does not become 0.
                    config[bound] = rounding(round(converted * 10, 6)) / 10
            config["unit_of_measurement"] = "°F"
            field = selector.NumberSelector(selector.NumberSelectorConfig(**config))
        fields[marker] = field
    return vol.Schema(fields)


class _UnitForms:
    """Forms shown in the unit of the house."""

    def _unit(self) -> str:
        """Unit the forms of this flow use."""
        return UNIT_CELSIUS

    def _last_step(self, step_id: str) -> bool:
        """Whether nothing follows this form: Home Assistant writes Submit on its
        button, Next otherwise (#76). When the answer on the form decides, the
        answer it shows (the current one) is taken."""
        return True

    def async_show_form(
        self, *, step_id: str, data_schema: vol.Schema | None = None, **kwargs: Any
    ) -> Any:
        """Show a form with its temperature fields in the unit of the house."""
        if data_schema is not None:
            data_schema = _unitize(data_schema, self._unit())
        kwargs.setdefault("last_step", self._last_step(step_id))
        return super().async_show_form(  # type: ignore[misc]
            step_id=step_id, data_schema=data_schema, **kwargs
        )


def _unit_select() -> selector.SelectSelector:
    """Choice between °C and °F."""
    return _select([UNIT_CELSIUS, UNIT_FAHRENHEIT], "temperature_unit")
