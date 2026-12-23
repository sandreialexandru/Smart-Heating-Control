"""The house forms: presence, calendar, weather, energy, heat source, behaviour, alerts, and the whole-house heating steps."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.helpers import selector

from .const import (
    COMMAND_TEMPERATURE,
    CONF_ALERT_NO_EFFECT_HOURS,
    CONF_ALERT_SILENT_HOURS,
    CONF_ALERT_UNAVAILABLE_MINUTES,
    CONF_ALERT_WINDOW_MINUTES,
    CONF_ARRIVAL_DELAY,
    CONF_ARRIVAL_DISTANCE,
    CONF_ARRIVAL_MINUTES,
    CONF_AUTO_VACATION_HOURS,
    CONF_BATTERY_THRESHOLD,
    CONF_BOILER_BOOST,
    CONF_BOILER_ENTITY,
    CONF_BOILER_IDLE_TEMP,
    CONF_BOILER_MIN_OFF,
    CONF_BOILER_MIN_ON,
    CONF_BOILER_MIN_ROOMS,
    CONF_CALENDAR,
    CONF_CIRCUITS,
    CONF_CLIMATES,
    CONF_COMMAND_MODE,
    CONF_COMP_BELOW,
    CONF_COMP_ENABLED,
    CONF_COMP_OFFSET,
    CONF_CUTOFF_AVG_HOURS,
    CONF_CUTOFF_ENABLED,
    CONF_CUTOFF_HYSTERESIS,
    CONF_CUTOFF_TEMP,
    CONF_DAY_BOUNDARY,
    CONF_DEPARTURE_DELAY,
    CONF_FORECAST_ENABLED,
    CONF_FORECAST_HOURS,
    CONF_FROST_TEMP,
    CONF_GUEST_EXPIRE_HOURS,
    CONF_HOME_RULE,
    CONF_KEEP_LAST_OPEN,
    CONF_MAX_TEMP,
    CONF_NEARBY_GEOMETRIC,
    CONF_NEARBY_ZONES,
    CONF_NOTIFY_CRITICAL,
    CONF_NOTIFY_INFO,
    CONF_NOTIFY_RESOLVED,
    CONF_NOTIFY_SERVICE,
    CONF_NOTIFY_WARNING,
    CONF_OUTDOOR_SENSOR,
    CONF_OVERRIDE_HOURS,
    CONF_OVERRIDE_MODE,
    CONF_OVERRIDE_SCOPE,
    CONF_PAUSE_REMIND_HOURS,
    CONF_PERSONS,
    CONF_PRESENCE_SENSORS,
    CONF_PRICE_HIGH,
    CONF_PRICE_HIGH_ENTITY,
    CONF_PRICE_HIGH_OFFSET,
    CONF_PRICE_LOW,
    CONF_PRICE_LOW_ENTITY,
    CONF_PRICE_LOW_OFFSET,
    CONF_PRICE_SENSOR,
    CONF_PROXIMITY_DIRECTION,
    CONF_PROXIMITY_DISTANCE,
    CONF_PV_OFFSET,
    CONF_PV_SENSOR,
    CONF_PV_THRESHOLD,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_REEVAL_MINUTES,
    CONF_ROOM_DIFF_ALERT,
    CONF_ROOM_USERS,
    CONF_SEASON_DAYS,
    CONF_SEASON_END,
    CONF_SEASON_MODE,
    CONF_SEASON_START,
    CONF_SEASON_TEMP,
    CONF_SECONDARY_SOURCE,
    CONF_SHOW_HOUSE_VALUES,
    CONF_SHOW_PEOPLE,
    CONF_SHOW_ROOM_LIGHT,
    CONF_SHOWN_BUTTONS,
    CONF_SHOWN_MODES,
    CONF_SOURCE,
    CONF_SOURCE_COLD_BELOW,
    CONF_SOURCE_CRITERION,
    CONF_SOURCE_CRITERION_ENTITY,
    CONF_SOURCE_SWITCH_MINUTES,
    CONF_SWITCHES,
    CONF_TEMP_SENSORS,
    CONF_TRAVEL_TIME,
    CONF_TRV_BOOST_TEMP,
    CONF_VACATION_PREHEAT,
    CONF_VERIFY_COMMANDS,
    CONF_WEATHER,
    CONF_WINDOW_IGNORE_ABOVE,
    CONF_WORKDAY_SENSOR,
    CRITERION_CHEAP,
    CRITERION_COLD,
    CRITERION_ENTITY,
    CRITERION_NONE,
    CRITERION_PV,
    HIDABLE_MODES,
    HOME_RULE_ALL,
    HOME_RULE_ANY,
    HOUSE_BUTTONS,
    HOUSE_DEFAULTS,
    OVERRIDE_FIXED,
    OVERRIDE_HOURS_MAX,
    OVERRIDE_HOURS_MIN,
    OVERRIDE_NEXT,
    OVERRIDE_SCOPE_HOUSE,
    OVERRIDE_SCOPE_ROOM,
    PRICE_LIMIT_DOMAINS,
    ROOM_DEFAULTS,
    SEASON_ALWAYS,
    SEASON_AUTO,
    SEASON_DATES,
    SOURCE_CLIMATE,
    SOURCE_GT,
    SOURCE_SWITCH,
)
from .flow_devices import (
    Skip,
    _boost_on,
    _boost_schema,
    _devices_done,
    _devices_schema,
    _in_use_error,
    _is_on_off,
    _on_off_schema,
    _outdoor_error,
    _thermostat_schema,
)
from .flow_fields import _bool, _entity, _kept, _merge, _number, _opt, _req, _select, _shown, _text
from .outdoor import parse_month_day
from .util import (
    as_list,
)

# ---------------------------------------------------------------------------
# House schemas (used by the options flow). Each group has a first form with
# the choices and the sensors, and a second form only with the values that
# apply to what was chosen (skipped when nothing applies).
# ---------------------------------------------------------------------------


def _presence_schema(v: dict[str, Any]) -> vol.Schema:
    """People, home rule, nearby zones and what presence information is used."""
    d = HOUSE_DEFAULTS
    return vol.Schema(
        {
            _req(CONF_PERSONS, v, d): _entity("person", multiple=True),
            _req(CONF_HOME_RULE, v, d): _select([HOME_RULE_ANY, HOME_RULE_ALL], "home_rule"),
            _req(CONF_NEARBY_ZONES, v, d): _entity("zone", multiple=True),
            _req(CONF_NEARBY_GEOMETRIC, v, d): _bool(),
            _req(CONF_DEPARTURE_DELAY, v, d): _number(0, 240, 1, "min"),
            _req(CONF_ARRIVAL_DELAY, v, d): _number(0, 240, 1, "min"),
            _req(CONF_PRESENCE_SENSORS, v, d): _entity(
                ["binary_sensor", "input_boolean", "switch"], multiple=True
            ),
            _req(CONF_GUEST_EXPIRE_HOURS, v, d): _number(0, 720, 1, "h"),
            _opt(CONF_PROXIMITY_DISTANCE, v): _entity("sensor"),
            _opt(CONF_PROXIMITY_DIRECTION, v): _entity("sensor"),
            # One travel time sensor per person (Waze, Google): the shortest counts.
            vol.Optional(
                CONF_TRAVEL_TIME,
                description={"suggested_value": as_list(v.get(CONF_TRAVEL_TIME)) or None},
            ): _entity("sensor", multiple=True),
        }
    )


def _presence_details(v: dict[str, Any]) -> vol.Schema:
    """Values that apply to the presence choices (delays, distances, guests)."""
    d = HOUSE_DEFAULTS
    fields: dict[Any, Any] = {}
    if v.get(CONF_PROXIMITY_DISTANCE):
        fields[_req(CONF_ARRIVAL_DISTANCE, v, d)] = _number(0, 500, 0.5, "km")
    if v.get(CONF_TRAVEL_TIME):
        fields[_req(CONF_ARRIVAL_MINUTES, v, d)] = _number(0, 240, 1, "min")
    return vol.Schema(fields)


def _calendar_schema(v: dict[str, Any]) -> vol.Schema:
    """Calendar and Workday sensor that choose the schedule profile."""
    d = HOUSE_DEFAULTS
    return vol.Schema(
        {
            _opt(CONF_WORKDAY_SENSOR, v): _entity("binary_sensor"),
            _opt(CONF_CALENDAR, v): _entity("calendar"),
            _req(CONF_DAY_BOUNDARY, v, d): selector.TimeSelector(),
        }
    )


def _checks(options: tuple[str, ...], key: str) -> selector.SelectSelector:
    """Check boxes whose labels come from the translations (``key``)."""
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=list(options),
            translation_key=key,
            multiple=True,
            mode=selector.SelectSelectorMode.LIST,
        )
    )


def _own_users(data: dict[str, Any], user_input: dict[str, Any]) -> bool:
    """A relay or thermostat of the room cannot say who uses the same room."""
    own = set(as_list(data.get(CONF_CLIMATES))) | set(as_list(data.get(CONF_SWITCHES)))
    return bool(own & set(as_list(user_input.get(CONF_ROOM_USERS))))


def _display_schema(v: dict[str, Any]) -> vol.Schema:
    """What the panel and the card show of the house."""
    d = HOUSE_DEFAULTS
    return vol.Schema(
        {
            _req(CONF_SHOWN_MODES, v, d): _checks(HIDABLE_MODES, CONF_SHOWN_MODES),
            _req(CONF_SHOW_PEOPLE, v, d): _bool(),
            _req(CONF_SHOW_HOUSE_VALUES, v, d): _bool(),
            _req(CONF_SHOW_ROOM_LIGHT, v, d): _bool(),
            _req(CONF_SHOWN_BUTTONS, v, d): _checks(HOUSE_BUTTONS, CONF_SHOWN_BUTTONS),
        }
    )


def _weather_schema(v: dict[str, Any]) -> vol.Schema:
    """Outdoor source and which weather features are used."""
    d = HOUSE_DEFAULTS
    return vol.Schema(
        {
            _opt(CONF_OUTDOOR_SENSOR, v): _entity("sensor", device_class="temperature"),
            _opt(CONF_WEATHER, v): _entity("weather"),
            _req(CONF_CUTOFF_ENABLED, v, d): _bool(),
            _req(CONF_FORECAST_ENABLED, v, d): _bool(),
            _req(CONF_SEASON_MODE, v, d): _select(
                [SEASON_ALWAYS, SEASON_DATES, SEASON_AUTO], "season_mode"
            ),
            _req(CONF_COMP_ENABLED, v, d): _bool(),
            _opt(CONF_WINDOW_IGNORE_ABOVE, v): _number(0, 40, 0.5, "°C"),
        }
    )


def _weather_details(v: dict[str, Any]) -> vol.Schema:
    """Values of the chosen weather features (cutoff, season, compensation, forecast)."""
    d = HOUSE_DEFAULTS
    fields: dict[Any, Any] = {}
    # The forecast needs the cutoff (checked on the first page): "and" is the same.
    if v.get(CONF_CUTOFF_ENABLED) or v.get(CONF_FORECAST_ENABLED):  # pragma: no mutate
        fields[_req(CONF_CUTOFF_TEMP, v, d)] = _number(5, 30, 0.5, "°C")
    if v.get(CONF_CUTOFF_ENABLED):
        fields[_req(CONF_CUTOFF_HYSTERESIS, v, d)] = _number(0, 5, 0.1, "°C")
        fields[_req(CONF_CUTOFF_AVG_HOURS, v, d)] = _number(1, 48, 1, "h")
    if v.get(CONF_FORECAST_ENABLED):
        fields[_req(CONF_FORECAST_HOURS, v, d)] = _number(1, 24, 1, "h")
    if v.get(CONF_SEASON_MODE) == SEASON_DATES:
        fields[_req(CONF_SEASON_START, v, d)] = _text()
        fields[_req(CONF_SEASON_END, v, d)] = _text()
    if v.get(CONF_SEASON_MODE) == SEASON_AUTO:
        fields[_req(CONF_SEASON_DAYS, v, d)] = _number(1, 14, 1, "d")
        fields[_req(CONF_SEASON_TEMP, v, d)] = _number(0, 25, 0.5, "°C")
    if v.get(CONF_COMP_ENABLED):
        fields[_req(CONF_COMP_BELOW, v, d)] = _number(-30, 15, 0.5, "°C")
        fields[_req(CONF_COMP_OFFSET, v, d)] = _number(-3, 3, 0.1, "°C")
    return vol.Schema(fields)


def _weather_choice_errors(user_input: dict[str, Any]) -> dict[str, str]:
    """Weather functions that need an outdoor temperature or a weather entity."""
    errors: dict[str, str] = {}
    outdoor = bool(user_input.get(CONF_OUTDOOR_SENSOR) or user_input.get(CONF_WEATHER))
    if not outdoor:
        if user_input.get(CONF_CUTOFF_ENABLED):
            errors[CONF_CUTOFF_ENABLED] = "outdoor_required"
        if user_input.get(CONF_SEASON_MODE) == SEASON_AUTO:
            errors[CONF_SEASON_MODE] = "outdoor_required"
        if user_input.get(CONF_COMP_ENABLED):
            errors[CONF_COMP_ENABLED] = "outdoor_required"
        if user_input.get(CONF_WINDOW_IGNORE_ABOVE) not in (None, ""):
            errors[CONF_WINDOW_IGNORE_ABOVE] = "outdoor_required"
    if user_input.get(CONF_FORECAST_ENABLED):
        if not user_input.get(CONF_WEATHER):
            errors[CONF_FORECAST_ENABLED] = "weather_required"
        elif not user_input.get(CONF_CUTOFF_ENABLED):
            errors[CONF_FORECAST_ENABLED] = "cutoff_required"
    return errors


def _weather_errors(user_input: dict[str, Any]) -> dict[str, str]:
    """Check the heating season dates (MM-DD)."""
    errors: dict[str, str] = {}
    for key in (CONF_SEASON_START, CONF_SEASON_END):
        if key in user_input:
            try:
                parse_month_day(str(user_input.get(key, "")))
            except ValueError:
                errors[key] = "invalid_month_day"
    return errors


def _energy_schema(v: dict[str, Any]) -> vol.Schema:
    """Tariff and PV sensors."""
    return vol.Schema(
        {
            _opt(CONF_PRICE_SENSOR, v): _entity("sensor"),
            _opt(CONF_PV_SENSOR, v): _entity("sensor"),
        }
    )


def _energy_details(v: dict[str, Any]) -> vol.Schema:
    """Price limits and adjustments for the chosen energy sensors."""
    d = HOUSE_DEFAULTS
    fields: dict[Any, Any] = {}
    if v.get(CONF_PRICE_SENSOR):
        # Each threshold: a fixed price, or an entity that gives it (used instead when set).
        fields[_opt(CONF_PRICE_HIGH, v)] = _number(-1000, 1000, 0.001)
        fields[_opt(CONF_PRICE_HIGH_ENTITY, v)] = _entity(PRICE_LIMIT_DOMAINS)
        fields[_req(CONF_PRICE_HIGH_OFFSET, v, d)] = _number(-3, 3, 0.1, "°C")
        fields[_opt(CONF_PRICE_LOW, v)] = _number(-1000, 1000, 0.001)
        fields[_opt(CONF_PRICE_LOW_ENTITY, v)] = _entity(PRICE_LIMIT_DOMAINS)
        fields[_req(CONF_PRICE_LOW_OFFSET, v, d)] = _number(-3, 3, 0.1, "°C")
    if v.get(CONF_PV_SENSOR):
        fields[_req(CONF_PV_THRESHOLD, v, d)] = _number(0, 100000, 10, "W")
        fields[_req(CONF_PV_OFFSET, v, d)] = _number(-3, 3, 0.1, "°C")
    return vol.Schema(fields)


SOURCE_DOMAINS = ["switch", "climate", "input_boolean"]


def _boiler_schema(v: dict[str, Any]) -> vol.Schema:
    """The heat source of the house, and an optional secondary one."""
    return vol.Schema(
        {
            _opt(CONF_BOILER_ENTITY, v): _entity(SOURCE_DOMAINS),
            _opt(CONF_SECONDARY_SOURCE, v): _entity(SOURCE_DOMAINS),
        }
    )


def source_criteria(v: dict[str, Any]) -> list[str]:
    """The criteria of the secondary source that can work with these options."""
    criteria = [CRITERION_NONE]
    if v.get(CONF_PV_SENSOR):
        criteria.append(CRITERION_PV)
    if v.get(CONF_OUTDOOR_SENSOR) or v.get(CONF_WEATHER):
        criteria.append(CRITERION_COLD)
    if v.get(CONF_PRICE_SENSOR) and (
        v.get(CONF_PRICE_LOW) not in (None, "") or v.get(CONF_PRICE_LOW_ENTITY)
    ):
        criteria.append(CRITERION_CHEAP)
    criteria.append(CRITERION_ENTITY)
    return criteria


def _source_details(v: dict[str, Any]) -> vol.Schema:
    """What the criterion of the secondary source needs, and the switching time."""
    d = HOUSE_DEFAULTS
    criterion = v.get(CONF_SOURCE_CRITERION, CRITERION_NONE)
    fields: dict[Any, Any] = {}
    if not v.get(CONF_SECONDARY_SOURCE) or criterion not in source_criteria(v)[1:]:
        return vol.Schema(fields)
    if criterion == CRITERION_ENTITY:
        fields[
            vol.Required(
                CONF_SOURCE_CRITERION_ENTITY,
                description={"suggested_value": v.get(CONF_SOURCE_CRITERION_ENTITY)},
            )
        ] = _entity(["binary_sensor", "input_boolean", "switch"])
    if criterion == CRITERION_COLD:
        fields[_req(CONF_SOURCE_COLD_BELOW, v, d)] = _number(-30, 20, 0.5, "°C")
    fields[_req(CONF_SOURCE_SWITCH_MINUTES, v, d)] = _number(0, 240, 1, "min")
    return vol.Schema(fields)


def _boiler_details(
    v: dict[str, Any], rooms: list[selector.SelectOptionDict], trv_rooms: bool = True
) -> vol.Schema:
    """Boiler timing and the rooms that decide it."""
    d = HOUSE_DEFAULTS
    fields: dict[Any, Any] = {}
    if v.get(CONF_BOILER_ENTITY):
        # At most as many rooms as the house has now (at least 1).
        most = max(1, len(rooms))
        shown = {
            **v,
            CONF_BOILER_MIN_ROOMS: min(
                int(v.get(CONF_BOILER_MIN_ROOMS, d[CONF_BOILER_MIN_ROOMS])), most
            ),
        }
        fields[_req(CONF_BOILER_MIN_ROOMS, shown, d)] = _number(1, most, 1)
        fields[_req(CONF_BOILER_MIN_ON, v, d)] = _number(0, 60, 1, "min")
        fields[_req(CONF_BOILER_MIN_OFF, v, d)] = _number(0, 60, 1, "min")
        if trv_rooms:
            # Only TRV rooms of the heat source are kept open.
            fields[_req(CONF_KEEP_LAST_OPEN, v, d)] = _bool()
        # The relays of the heating circuits (pumps or zone valves), if any.
        fields[_opt(CONF_CIRCUITS, v)] = _entity(["switch", "input_boolean"], multiple=True)
        if v.get(CONF_SECONDARY_SOURCE):
            # What chooses the secondary source in Automatic (only what can work).
            criteria = source_criteria(v)
            chosen = v.get(CONF_SOURCE_CRITERION)
            shown = {CONF_SOURCE_CRITERION: chosen if chosen in criteria else CRITERION_NONE}
            fields[_req(CONF_SOURCE_CRITERION, shown, d)] = _select(criteria, "source_criterion")
        if any(
            str(v.get(key) or "").startswith("climate.")
            for key in (CONF_BOILER_ENTITY, CONF_SECONDARY_SOURCE)
        ):
            # A thermostat as a heat source (primary or secondary): boosted like
            # the TRVs, or switched by its mode only.
            fields[_req(CONF_BOILER_BOOST, v, d)] = selector.BooleanSelector()
            # Empty: the frost protection of the house (only with the boost).
            fields[_opt(CONF_BOILER_IDLE_TEMP, v)] = _number(3, 30, 0.5, "°C")
    return vol.Schema(fields)


def _behavior_schema(v: dict[str, Any], rooms: int) -> vol.Schema:
    """Manual changes, vacation and safety choices (only those that can apply)."""
    d = HOUSE_DEFAULTS
    fields: dict[Any, Any] = {
        _req(CONF_OVERRIDE_MODE, v, d): _select([OVERRIDE_FIXED, OVERRIDE_NEXT], "override_mode"),
    }
    if rooms > 1:
        # Copying a manual change to every room needs more than one room.
        fields[_req(CONF_OVERRIDE_SCOPE, v, d)] = _select(
            [OVERRIDE_SCOPE_ROOM, OVERRIDE_SCOPE_HOUSE], "override_scope"
        )
    fields[_req(CONF_VACATION_PREHEAT, v, d)] = _number(0, 48, 0.5, "h")
    if v.get(CONF_PERSONS):
        # Without people the house is never all away.
        fields[_req(CONF_AUTO_VACATION_HOURS, v, d)] = _number(0, 720, 1, "h")
    fields[_req(CONF_FROST_TEMP, v, d)] = _number(3, 15, 0.5, "°C")
    fields[_req(CONF_MAX_TEMP, v, d)] = _number(15, 35, 0.5, "°C")
    fields[_req(CONF_REEVAL_MINUTES, v, d)] = _number(1, 60, 1, "min")
    return vol.Schema(fields)


def _behavior_details(v: dict[str, Any]) -> vol.Schema:
    """Values that apply to the behavior choices."""
    d = HOUSE_DEFAULTS
    if v.get(CONF_OVERRIDE_MODE) == OVERRIDE_FIXED:
        return vol.Schema(
            {
                _req(CONF_OVERRIDE_HOURS, v, d): _number(
                    OVERRIDE_HOURS_MIN, OVERRIDE_HOURS_MAX, 0.25, "h"
                )
            }
        )
    return vol.Schema({})


NOTIFY_KEYS = (CONF_NOTIFY_CRITICAL, CONF_NOTIFY_WARNING, CONF_NOTIFY_INFO)


def _notify_targets(hass: Any) -> list[str]:
    """The notify services and entities of Home Assistant, for the recipients."""
    names = [
        f"notify.{name}"
        for name in sorted(hass.services.async_services_for_domain("notify"))
        if name not in ("send_message", "persistent_notification")
    ]
    names += sorted(hass.states.async_entity_ids("notify"))
    return list(dict.fromkeys(names))


def _alerts_schema(v: dict[str, Any], rooms: int, targets: list[str] | None = None) -> vol.Schema:
    """Notifications: who gets what, quiet hours, and when an alert is raised."""
    d = HOUSE_DEFAULTS
    if not any(k in v for k in NOTIFY_KEYS) and v.get(CONF_NOTIFY_SERVICE):
        # Before 2.5 one service got every alert: shown for the important ones
        # and the warnings, as it worked.
        legacy = str(v[CONF_NOTIFY_SERVICE])
        legacy = legacy if "." in legacy else f"notify.{legacy}"
        v = {**v, CONF_NOTIFY_CRITICAL: [legacy], CONF_NOTIFY_WARNING: [legacy]}
    recipients = selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=targets or [],
            multiple=True,
            custom_value=True,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )
    fields: dict[Any, Any] = {
        _opt(CONF_NOTIFY_CRITICAL, v): recipients,
        _opt(CONF_NOTIFY_WARNING, v): recipients,
        _opt(CONF_NOTIFY_INFO, v): recipients,
        _req(CONF_NOTIFY_RESOLVED, v, d): _bool(),
        _opt(CONF_QUIET_START, v): selector.TimeSelector(),
        _opt(CONF_QUIET_END, v): selector.TimeSelector(),
        _req(CONF_PAUSE_REMIND_HOURS, v, d): _number(0, 168, 1, "h"),
        _req(CONF_ALERT_WINDOW_MINUTES, v, d): _number(1, 720, 1, "min"),
        _req(CONF_ALERT_UNAVAILABLE_MINUTES, v, d): _number(1, 720, 1, "min"),
        _req(CONF_ALERT_SILENT_HOURS, v, d): _number(0, 48, 0.5, "h"),
        _req(CONF_ALERT_NO_EFFECT_HOURS, v, d): _number(0, 12, 0.5, "h"),
        _req(CONF_BATTERY_THRESHOLD, v, d): _number(1, 100, 1, "%"),
        _req(CONF_VERIFY_COMMANDS, v, d): _bool(),
    }
    if rooms > 1:
        # It compares the rooms with each other.
        fields[_req(CONF_ROOM_DIFF_ALERT, v, d)] = _number(0, 10, 0.5, "°C")
    return vol.Schema(fields)


# ---------------------------------------------------------------------------
# Whole-house heating (a zone created together with the house)
# ---------------------------------------------------------------------------
HOUSE_ZONE_ID = "whole_house"
HOUSE_ZONE_TITLE = "Whole house"
SOURCE_NONE = "none"


class _HouseHeatingSteps:
    """Heating of the whole house: source, devices, then the command settings."""

    _zone: dict[str, Any]

    def _zone_base(self) -> dict[str, Any]:
        """Current data of the whole-house zone (empty for a new one)."""
        return {}

    def _source_default(self) -> str:
        """The choice shown without a whole-house zone: a Generic Thermostat for a new
        house."""
        return SOURCE_GT

    def _heating_last(self, step_id: str) -> bool | None:
        """The steps of what heats the whole house: whether nothing follows them
        (None: not one of them)."""
        zone = getattr(self, "_zone", None) or self._zone_base()
        source = zone.get(CONF_SOURCE, self._source_default())
        if step_id == "heating":
            return source == SOURCE_NONE
        if step_id == "heating_devices":
            if source == SOURCE_GT:
                return True
            if source == SOURCE_SWITCH or not as_list(zone.get(CONF_CLIMATES)):
                # Relays always have their settings; devices not chosen yet: Next is safer.
                return False
            if _is_on_off(zone) or _boost_on(zone):
                return False
            # The thermostat form is skipped when it has nothing to ask.
            shown = _shown(zone, self._unit())  # type: ignore[attr-defined]
            return not _thermostat_schema(shown, self.hass).schema  # type: ignore[attr-defined]
        if step_id in ("heating_on_off", "heating_thermostat", "heating_boost"):
            return True
        return None

    def _zone_title(self) -> str:
        """Title of the whole-house zone."""
        return HOUSE_ZONE_TITLE

    def _owner_skip(self) -> Skip:
        """(entry, subentry) of the zone being edited, not counted as another owner."""
        return (None, None)

    def _house_limits(self) -> tuple[float, float]:
        """Frost protection and maximum of the house (°C)."""
        return float(HOUSE_DEFAULTS[CONF_FROST_TEMP]), float(HOUSE_DEFAULTS[CONF_MAX_TEMP])

    async def _async_heating_done(self, data: dict[str, Any] | None) -> Any:
        """Save the zone (None = no heating devices)."""
        raise NotImplementedError

    async def async_step_heating(self, user_input: dict[str, Any] | None = None) -> Any:
        """What heats the whole house."""
        base = self._zone_base()
        if user_input is not None:
            if user_input[CONF_SOURCE] == SOURCE_NONE:
                return await self._async_heating_done(None)
            # A new zone starts at the Temperature command, like a new room.
            defaults = {**ROOM_DEFAULTS, CONF_COMMAND_MODE: COMMAND_TEMPERATURE}
            self._zone = {
                **(ROOM_DEFAULTS if base else defaults),
                **base,
                CONF_SOURCE: user_input[CONF_SOURCE],
            }
            return await self.async_step_heating_devices()
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SOURCE, default=base.get(CONF_SOURCE, self._source_default())
                ): _select([SOURCE_GT, SOURCE_CLIMATE, SOURCE_SWITCH, SOURCE_NONE], "house_source")
            }
        )
        return self.async_show_form(  # type: ignore[attr-defined]
            step_id="heating",
            data_schema=schema,
            description_placeholders={"zone": self._zone_title()},
        )

    async def async_step_heating_devices(self, user_input: dict[str, Any] | None = None) -> Any:
        """The devices (and the command for other thermostats)."""
        z = self._zone
        schema = _devices_schema(z)
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {"entity": "", "owner": ""}
        if user_input is not None:
            errors = _devices_done(z, user_input)
            key = CONF_SWITCHES if z[CONF_SOURCE] == SOURCE_SWITCH else CONF_CLIMATES
            if not errors and (
                error := _in_use_error(
                    self.hass,  # type: ignore[attr-defined]
                    list(user_input.get(key) or []),
                    self._owner_skip(),
                    placeholders,
                )
            ):
                errors = {key: error}
            if not errors:
                if z[CONF_SOURCE] == SOURCE_GT:
                    return await self._async_heating_done(z)
                if _is_on_off(z):
                    return await self.async_step_heating_on_off()
                if _boost_on(z):
                    return await self.async_step_heating_boost()
                return await self.async_step_heating_thermostat()
        return self.async_show_form(  # type: ignore[attr-defined]
            step_id="heating_devices",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_heating_on_off(self, user_input: dict[str, Any] | None = None) -> Any:
        """On / off settings (relays need a temperature sensor)."""
        z = self._zone
        relay = z[CONF_SOURCE] == SOURCE_SWITCH
        schema = _on_off_schema(_shown(z, self._unit()), relay)  # type: ignore[attr-defined]
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {"entity": "", "owner": ""}
        if user_input is not None:
            if relay and not user_input.get(CONF_TEMP_SENSORS):
                errors[CONF_TEMP_SENSORS] = "sensor_required"
            elif error := _outdoor_error(
                self.hass,  # type: ignore[attr-defined]
                list(user_input.get(CONF_TEMP_SENSORS) or []),
                placeholders,
            ):
                errors[CONF_TEMP_SENSORS] = error
            else:
                self._zone = _merge(z, schema, _kept(user_input, self._unit()))  # type: ignore[attr-defined]
                return await self._async_heating_done(self._zone)
        return self.async_show_form(  # type: ignore[attr-defined]
            step_id="heating_on_off",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_heating_thermostat(self, user_input: dict[str, Any] | None = None) -> Any:
        """The hysteresis of a thermostat without hvac_action (skipped otherwise)."""
        schema = _thermostat_schema(_shown(self._zone, self._unit()), self.hass)  # type: ignore[attr-defined]
        if not schema.schema:
            return await self._async_heating_done(self._zone)
        if user_input is not None:
            self._zone = _merge(self._zone, schema, _kept(user_input, self._unit()))  # type: ignore[attr-defined]
            return await self._async_heating_done(self._zone)
        return self.async_show_form(  # type: ignore[attr-defined]
            step_id="heating_thermostat", data_schema=schema
        )

    async def async_step_heating_boost(self, user_input: dict[str, Any] | None = None) -> Any:
        """TRV boost: its temperature, the hysteresis and the room sensors it needs."""
        low, high = self._house_limits()
        shown = _shown(self._zone, self._unit())  # type: ignore[attr-defined]
        if shown.get(CONF_TRV_BOOST_TEMP) is not None:
            value = float(self._zone[CONF_TRV_BOOST_TEMP])
            shown = {
                **shown,
                **_shown({CONF_TRV_BOOST_TEMP: min(max(value, low), high)}, self._unit()),  # type: ignore[attr-defined]
            }
        schema = _boost_schema(shown, low, high, True)
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {"entity": "", "owner": ""}
        if user_input is not None:
            sensors = list(user_input.get(CONF_TEMP_SENSORS) or [])
            if not sensors:
                errors[CONF_TEMP_SENSORS] = "boost_sensor_required"
            elif error := _outdoor_error(self.hass, sensors, placeholders):  # type: ignore[attr-defined]
                errors[CONF_TEMP_SENSORS] = error
            else:
                self._zone = _merge(self._zone, schema, _kept(user_input, self._unit()))  # type: ignore[attr-defined]
                return await self._async_heating_done(self._zone)
        return self.async_show_form(  # type: ignore[attr-defined]
            step_id="heating_boost",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )
