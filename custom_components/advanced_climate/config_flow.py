"""Config flow for Smart Heating Control: the house entry, room and scenario subentries."""

from __future__ import annotations

from types import MappingProxyType
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentry,
    ConfigSubentryFlow,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import selector

from . import alerts as alert_texts
from .const import (
    CONF_BOILER_ENTITY,
    CONF_BOILER_IDLE_TEMP,
    CONF_CIRCUITS,
    CONF_FROST_TEMP,
    CONF_HOME_RULE,
    CONF_MAX_TEMP,
    CONF_NEARBY_ZONES,
    CONF_NOTIFY_SERVICE,
    CONF_OUTDOOR_SENSOR,
    CONF_PERSONS,
    CONF_SECONDARY_SOURCE,
    CONF_SOURCE,
    CONF_SOURCE_COLD_BELOW,
    CONF_SOURCE_CRITERION,
    CONF_SOURCE_CRITERION_ENTITY,
    CONF_SOURCE_SWITCH_MINUTES,
    CONF_STARTS_HOUSE_SOURCE,
    CONF_TEMP_UNIT,
    CONF_USE_HOUSE_SOURCE,
    CONF_WEATHER,
    CONF_WINDOW_IGNORE_ABOVE,
    DOMAIN,
    HOME_RULE_ALL,
    HOME_RULE_ANY,
    HOUSE_DEFAULTS,
    SOURCE_CLIMATE,
    SOURCE_GT,
    SOURCE_SWITCH,
    SUBENTRY_ROOM,
    SUBENTRY_SCENARIO,
)
from .flow_devices import Skip, _in_use_error, _room_sensor_owner
from .flow_fields import (
    CONF_NAME,
    UNIT_CELSIUS,
    UNIT_FAHRENHEIT,
    _entity,
    _kept,
    _merge,
    _opt,
    _select,
    _shown,
    _text,
    _unit_select,
    _UnitForms,
)
from .flow_house import (
    HOUSE_ZONE_ID,
    HOUSE_ZONE_TITLE,
    NOTIFY_KEYS,
    SOURCE_NONE,
    _alerts_schema,
    _behavior_details,
    _behavior_schema,
    _boiler_details,
    _boiler_schema,
    _calendar_schema,
    _display_schema,
    _energy_details,
    _energy_schema,
    _HouseHeatingSteps,
    _notify_targets,
    _presence_details,
    _presence_schema,
    _source_details,
    _weather_choice_errors,
    _weather_details,
    _weather_errors,
    _weather_schema,
)
from .flow_room import RoomSubentryFlow
from .flow_scenario import ScenarioSubentryFlow
from .util import (
    as_list,
    is_fahrenheit,
    system_unit,
)

# ---------------------------------------------------------------------------
# Main config flow
# ---------------------------------------------------------------------------


class AdvancedClimateConfigFlow(_UnitForms, _HouseHeatingSteps, ConfigFlow, domain=DOMAIN):
    """Create the house."""

    VERSION = 1
    # 2: circuit relays work also without a heat source (those left from a
    # removed heat source are cleared once, see async_migrate_entry).
    MINOR_VERSION = 2

    def __init__(self) -> None:
        """Initialize."""
        self._house: dict[str, Any] = {}
        self._zone = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """First step: name, people and nearby zones."""
        if user_input is not None:
            self._house = dict(user_input)
            return await self.async_step_heating()
        default_unit = UNIT_FAHRENHEIT if is_fahrenheit(system_unit(self.hass)) else UNIT_CELSIUS
        schema = vol.Schema(
            {
                vol.Required(CONF_TEMP_UNIT, default=default_unit): _unit_select(),
                vol.Required(CONF_NAME, default="Home"): _text(),
                vol.Required(CONF_PERSONS, default=[]): _entity("person", multiple=True),
                vol.Required(CONF_NEARBY_ZONES, default=[]): _entity("zone", multiple=True),
                vol.Required(CONF_HOME_RULE, default=HOME_RULE_ANY): _select(
                    [HOME_RULE_ANY, HOME_RULE_ALL], "home_rule"
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    def _unit(self) -> str:
        """Unit the forms of this flow use."""
        return str(self._house.get(CONF_TEMP_UNIT, UNIT_CELSIUS))

    def _last_step(self, step_id: str) -> bool:
        """The house setup goes on from its first form to what heats the house."""
        last = self._heating_last(step_id)
        return step_id != "user" if last is None else last

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the temperature unit of the house (every value is shown converted)."""
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            self.hass.config_entries.async_update_entry(
                entry, options={**entry.options, CONF_TEMP_UNIT: user_input[CONF_TEMP_UNIT]}
            )
            return self.async_abort(reason="reconfigure_successful")
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_TEMP_UNIT, default=entry.options.get(CONF_TEMP_UNIT, UNIT_CELSIUS)
                ): _unit_select()
            }
        )
        return self.async_show_form(step_id="reconfigure", data_schema=schema)

    async def _async_heating_done(self, data: dict[str, Any] | None) -> ConfigFlowResult:
        """Save the whole-house zone (None = no heating devices)."""
        options = dict(self._house)
        name = options.pop(CONF_NAME)
        subentries = []
        if data is not None:
            subentries.append(
                {
                    "data": dict(data),
                    "subentry_type": SUBENTRY_ROOM,
                    "title": HOUSE_ZONE_TITLE,
                    "unique_id": HOUSE_ZONE_ID,
                }
            )
        return self.async_create_entry(title=name, data={}, options=options, subentries=subentries)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Options flow."""
        return AdvancedClimateOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Rooms and scenarios are subentries."""
        return {SUBENTRY_ROOM: RoomSubentryFlow, SUBENTRY_SCENARIO: ScenarioSubentryFlow}


class AdvancedClimateOptionsFlow(_UnitForms, _HouseHeatingSteps, OptionsFlow):
    """House options, grouped in a menu."""

    def __init__(self) -> None:
        """Initialize."""
        self._zone = {}
        self._pending: dict[str, Any] = {}

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Menu."""
        menu = [
            "heating",
            "presence",
            "calendar",
            "weather",
            "energy",
            "boiler",
            "behavior",
            "alerts",
            "display",
        ]
        if self._whole_house_starts_source():
            menu.remove("boiler")  # the whole house starts the boiler itself
        return self.async_show_menu(step_id="init", menu_options=menu)

    def _house_zone(self) -> ConfigSubentry | None:
        """The whole-house zone, or the only room if there is just one."""
        rooms = [
            sub
            for sub in self.config_entry.subentries.values()
            if sub.subentry_type == SUBENTRY_ROOM
        ]
        for sub in rooms:
            if sub.unique_id == HOUSE_ZONE_ID:
                return sub
        return rooms[0] if len(rooms) == 1 else None

    def _unit(self) -> str:
        """Unit the forms of this flow use."""
        return str(self.config_entry.options.get(CONF_TEMP_UNIT, UNIT_CELSIUS))

    def _house_limits(self) -> tuple[float, float]:
        """Frost protection and maximum of the house (°C)."""
        options = {**HOUSE_DEFAULTS, **self.config_entry.options}
        return float(options[CONF_FROST_TEMP]), float(options[CONF_MAX_TEMP])

    def _owner_skip(self) -> Skip:
        """The whole-house zone being edited does not count against itself."""
        zone = self._house_zone()
        return (self.config_entry.entry_id, zone.subentry_id if zone else None)

    def _zone_base(self) -> dict[str, Any]:
        """Current data of the whole-house zone (empty for a new one)."""
        zone = self._house_zone()
        return dict(zone.data) if zone else {}

    def _source_default(self) -> str:
        """An existing house without a whole-house zone heats room by room: "Each room
        heats separately" is what was chosen (#114)."""
        return SOURCE_NONE

    def _zone_title(self) -> str:
        """Title of the whole-house zone."""
        zone = self._house_zone()
        return zone.title if zone else HOUSE_ZONE_TITLE

    async def _async_heating_done(self, data: dict[str, Any] | None) -> ConfigFlowResult:
        """Save the whole-house zone (None = no heating devices)."""
        zone = self._house_zone()
        entries = self.hass.config_entries
        if data is None:
            if zone is not None and zone.unique_id == HOUSE_ZONE_ID:
                entries.async_remove_subentry(self.config_entry, zone.subentry_id)
        elif zone is None:
            entries.async_add_subentry(
                self.config_entry,
                ConfigSubentry(
                    data=MappingProxyType(dict(data)),
                    subentry_type=SUBENTRY_ROOM,
                    title=HOUSE_ZONE_TITLE,
                    unique_id=HOUSE_ZONE_ID,
                ),
            )
        else:
            entries.async_update_subentry(self.config_entry, zone, data=dict(data))
        options = dict(self.config_entry.options)
        if data is not None and data.get(CONF_SOURCE) in (SOURCE_GT, SOURCE_SWITCH):
            # The whole house starts the boiler itself: no heat source is kept.
            options.pop(CONF_BOILER_ENTITY, None)
        return self.async_create_entry(data=options)

    @property
    def _values(self) -> dict[str, Any]:
        """Current options, as the forms show them."""
        return _shown({**HOUSE_DEFAULTS, **self.config_entry.options}, self._unit())

    def _last_step(self, step_id: str) -> bool:
        """A section of two forms goes on when its second one has something to ask
        with the current choices; the boiler always does (its details or circuits)."""
        last = self._heating_last(step_id)
        if last is not None:
            return last
        details = {
            "presence": _presence_details,
            "weather": _weather_details,
            "energy": _energy_details,
            "behavior": _behavior_details,
        }
        if step_id in details:
            return not details[step_id](self._values).schema
        if step_id == "boiler":
            # Without a heat source its circuits follow; with one, its details when
            # they have something to ask (the source after them only then).
            if not self._values.get(CONF_BOILER_ENTITY):
                return False
            details = _boiler_details(self._values, self._room_options(), self._trv_rooms())
            return not details.schema
        if step_id == "boiler_details":
            return not _source_details(self._pending_values).schema
        return True

    def _save(self, schema: vol.Schema, user_input: dict[str, Any]) -> ConfigFlowResult:
        """Store one form of options and close the flow."""
        return self.async_create_entry(
            data=_merge(dict(self.config_entry.options), schema, _kept(user_input, self._unit()))
        )

    # -- two forms: the choices, then only the values that apply --------------
    def _first(self, schema: vol.Schema, user_input: dict[str, Any]) -> None:
        """Keep the first form (the choices) until the second one is filled."""
        self._pending = _merge(
            dict(self.config_entry.options), schema, _kept(user_input, self._unit())
        )

    def _second(
        self,
        step_id: str,
        schema: vol.Schema,
        user_input: dict[str, Any] | None,
        errors: dict[str, str] | None = None,
        placeholders: dict[str, str] | None = None,
    ) -> ConfigFlowResult:
        """Second form with the values that apply; skipped when there are none."""
        if not schema.schema:
            return self.async_create_entry(data=self._pending)
        if user_input is not None and not errors:
            return self.async_create_entry(
                data=_merge(self._pending, schema, _kept(user_input, self._unit()))
            )
        if user_input is not None:
            schema = self.add_suggested_values_to_schema(schema, user_input)
        return self.async_show_form(
            step_id=step_id,
            data_schema=schema,
            errors=errors or {},
            description_placeholders=placeholders,
        )

    @property
    def _pending_values(self) -> dict[str, Any]:
        """Options with the first form applied, as the forms show them."""
        return _shown({**HOUSE_DEFAULTS, **self._pending}, self._unit())

    async def async_step_presence(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Presence options."""
        schema = _presence_schema(self._values)
        if user_input is not None:
            self._first(schema, user_input)
            return await self.async_step_presence_details()
        return self.async_show_form(step_id="presence", data_schema=schema)

    async def async_step_presence_details(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Preheat distances of the chosen sensors."""
        return self._second("presence_details", _presence_details(self._pending_values), user_input)

    async def async_step_calendar(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Workday and calendar options."""
        schema = _calendar_schema(self._values)
        if user_input is not None:
            return self._save(schema, user_input)
        return self.async_show_form(step_id="calendar", data_schema=schema)

    async def async_step_weather(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Weather and season options."""
        schema = _weather_schema(self._values)
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {"entity": "", "owner": ""}
        if user_input is not None:
            errors = _weather_choice_errors(user_input)
            outdoor = user_input.get(CONF_OUTDOOR_SENSOR)
            if outdoor and (room := _room_sensor_owner(self.hass, outdoor)):
                errors[CONF_OUTDOOR_SENSOR] = "outdoor_is_room_sensor"
                placeholders.update({"entity": outdoor, "owner": room})
            if not errors:
                self._first(schema, user_input)
                return await self.async_step_weather_details()
            # Show the form again with what was entered (an emptied field stays empty).
            shown = {**self._values, **user_input}
            for key in (CONF_OUTDOOR_SENSOR, CONF_WEATHER, CONF_WINDOW_IGNORE_ABOVE):
                if key not in user_input:
                    shown.pop(key, None)
            schema = _weather_schema(shown)
        return self.async_show_form(
            step_id="weather",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_weather_details(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Values of the chosen weather functions."""
        values = {**self._pending_values, **(user_input or {})}
        errors = _weather_errors(user_input) if user_input is not None else None
        return self._second("weather_details", _weather_details(values), user_input, errors)

    async def async_step_energy(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Tariff and PV sensors."""
        schema = _energy_schema(self._values)
        if user_input is not None:
            self._first(schema, user_input)
            return await self.async_step_energy_details()
        return self.async_show_form(step_id="energy", data_schema=schema)

    async def async_step_energy_details(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Thresholds and adjustments of the chosen sensors."""
        return self._second("energy_details", _energy_details(self._pending_values), user_input)

    def _room_options(self) -> list[selector.SelectOptionDict]:
        """Rooms of the house that may start its heat source (for Rooms needed)."""
        return [
            selector.SelectOptionDict(value=sub.subentry_id, label=sub.title)
            for sub in self.config_entry.subentries.values()
            if sub.subentry_type == SUBENTRY_ROOM
            and sub.data.get(CONF_USE_HOUSE_SOURCE, True)
            and sub.data.get(CONF_STARTS_HOUSE_SOURCE, True)
        ]

    def _trv_rooms(self) -> bool:
        """True when a room with TRVs heats from the heat source (it can be kept open)."""
        return any(
            sub.subentry_type == SUBENTRY_ROOM
            and sub.data.get(CONF_SOURCE) == SOURCE_CLIMATE
            and sub.data.get(CONF_USE_HOUSE_SOURCE, True)
            for sub in self.config_entry.subentries.values()
        )

    def _room_count(self) -> int:
        """Rooms of the house (the whole-house zone included)."""
        return sum(
            1 for sub in self.config_entry.subentries.values() if sub.subentry_type == SUBENTRY_ROOM
        )

    def _whole_house_starts_source(self) -> bool:
        """True when the whole-house zone (Generic Thermostat or relay) starts the boiler itself."""
        for sub in self.config_entry.subentries.values():
            if sub.subentry_type == SUBENTRY_ROOM and sub.unique_id == HOUSE_ZONE_ID:
                return sub.data.get(CONF_SOURCE) in (SOURCE_GT, SOURCE_SWITCH)
        return False

    async def async_step_boiler(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Boiler and heat demand options."""
        schema = _boiler_schema(self._values)
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {"entity": "", "owner": ""}
        if user_input is not None:
            boiler = user_input.get(CONF_BOILER_ENTITY)
            secondary = user_input.get(CONF_SECONDARY_SOURCE)
            skip = (self.config_entry.entry_id, "boiler")
            if boiler and (error := _in_use_error(self.hass, [boiler], skip, placeholders)):
                errors[CONF_BOILER_ENTITY] = error
            elif secondary and not boiler:
                errors[CONF_SECONDARY_SOURCE] = "secondary_without_primary"
            elif secondary and secondary == boiler:
                errors[CONF_SECONDARY_SOURCE] = "secondary_is_primary"
            elif secondary and (error := _in_use_error(self.hass, [secondary], skip, placeholders)):
                errors[CONF_SECONDARY_SOURCE] = error
            else:
                self._first(schema, user_input)
                if not secondary:
                    # Nothing of a secondary source is kept without it.
                    for key in (
                        CONF_SOURCE_CRITERION,
                        CONF_SOURCE_CRITERION_ENTITY,
                        CONF_SOURCE_COLD_BELOW,
                        CONF_SOURCE_SWITCH_MINUTES,
                    ):
                        self._pending.pop(key, None)
                if not boiler:
                    return await self.async_step_boiler_circuits()
                return await self.async_step_boiler_details()
            schema = _boiler_schema({**self._values, **user_input})
        return self.async_show_form(
            step_id="boiler",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_boiler_details(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Settings of the chosen boiler."""
        schema = _boiler_details(self._pending_values, self._room_options(), self._trv_rooms())
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {"entity": "", "owner": ""}
        if user_input is not None and (circuits := as_list(user_input.get(CONF_CIRCUITS))):
            sources = {
                self._pending_values.get(CONF_BOILER_ENTITY),
                self._pending_values.get(CONF_SECONDARY_SOURCE),
            }
            skip = (self.config_entry.entry_id, "boiler")
            if sources & set(circuits):
                errors[CONF_CIRCUITS] = "circuit_is_source"
            elif error := _in_use_error(self.hass, circuits, skip, placeholders):
                errors[CONF_CIRCUITS] = error
        if user_input is not None and user_input.get(CONF_BOILER_IDLE_TEMP) is not None:
            idle = _kept(user_input, self._unit())[CONF_BOILER_IDLE_TEMP]
            maximum = float({**HOUSE_DEFAULTS, **self._pending}[CONF_MAX_TEMP])
            if float(idle) >= maximum:
                # It would never stop: idle at or above what starts it.
                errors[CONF_BOILER_IDLE_TEMP] = "idle_not_below_max"
        if user_input is not None and not errors and schema.schema:
            self._pending = _merge(self._pending, schema, _kept(user_input, self._unit()))
            if _source_details(self._pending_values).schema:
                return await self.async_step_boiler_source()
            # Nothing of a criterion that does not apply is kept.
            for key in (CONF_SOURCE_CRITERION_ENTITY, CONF_SOURCE_COLD_BELOW):
                self._pending.pop(key, None)
            return self.async_create_entry(data=self._pending)
        return self._second("boiler_details", schema, user_input, errors, placeholders)

    async def async_step_boiler_circuits(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Without a heat source: the relays of zone valves that start the boiler themselves."""
        schema = vol.Schema(
            {
                _opt(CONF_CIRCUITS, self._pending_values): _entity(
                    ["switch", "input_boolean"], multiple=True
                )
            }
        )
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {"entity": "", "owner": ""}
        if user_input is not None and (circuits := as_list(user_input.get(CONF_CIRCUITS))):
            skip = (self.config_entry.entry_id, "boiler")
            if error := _in_use_error(self.hass, circuits, skip, placeholders):
                errors[CONF_CIRCUITS] = error
        return self._second("boiler_circuits", schema, user_input, errors, placeholders)

    async def async_step_boiler_source(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """What the criterion of the secondary source needs, and the switching time."""
        schema = _source_details(self._pending_values)
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {"entity": "", "owner": ""}
        if user_input is not None:
            entity = user_input.get(CONF_SOURCE_CRITERION_ENTITY)
            sources = {
                self._pending_values.get(CONF_BOILER_ENTITY),
                self._pending_values.get(CONF_SECONDARY_SOURCE),
            }
            if entity and entity in sources:
                errors[CONF_SOURCE_CRITERION_ENTITY] = "criterion_is_source"
            # Nothing of another criterion is kept.
            for key in (CONF_SOURCE_CRITERION_ENTITY, CONF_SOURCE_COLD_BELOW):
                if not any(str(getattr(m, "schema", m)) == key for m in schema.schema):
                    self._pending.pop(key, None)
        return self._second("boiler_source", schema, user_input, errors, placeholders)

    async def async_step_behavior(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Overrides, vacation and limits."""
        schema = _behavior_schema(self._values, self._room_count())
        if user_input is not None:
            self._first(schema, user_input)
            return await self.async_step_behavior_details()
        return self.async_show_form(step_id="behavior", data_schema=schema)

    async def async_step_behavior_details(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Duration of manual changes (fixed duration only)."""
        return self._second("behavior_details", _behavior_details(self._pending_values), user_input)

    async def async_step_display(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """What the panel and the card show of the house (applied without a reload)."""
        schema = _display_schema(self._values)
        if user_input is not None:
            return self._save(schema, user_input)
        return self.async_show_form(step_id="display", data_schema=schema)

    async def async_step_alerts(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Notifications."""
        schema = _alerts_schema(self._values, self._room_count(), _notify_targets(self.hass))
        errors: dict[str, str] = {}
        placeholders = {"recipient": ""}
        if user_input is not None:
            for key in NOTIFY_KEYS:
                for recipient in alert_texts.targets(user_input.get(key)):
                    if (bad := alert_texts.invalid_recipient(recipient)) is not None:
                        errors[key] = "invalid_recipient"
                        placeholders["recipient"] = bad
                        break
            if not errors:
                data = _merge(
                    dict(self.config_entry.options), schema, _kept(user_input, self._unit())
                )
                # The recipients replace the one service of earlier versions.
                data.pop(CONF_NOTIFY_SERVICE, None)
                return self.async_create_entry(data=data)
        return self.async_show_form(
            step_id="alerts",
            data_schema=self.add_suggested_values_to_schema(schema, user_input or {})
            if errors
            else schema,
            errors=errors,
            description_placeholders=placeholders,
        )
