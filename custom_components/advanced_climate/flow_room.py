"""The room subentry flow: add or reconfigure a room."""

from __future__ import annotations

from math import ceil
from typing import Any

import voluptuous as vol
from homeassistant.components.media_source import MediaSourceError, async_resolve_media
from homeassistant.config_entries import (
    ConfigSubentryFlow,
    SubentryFlowResult,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import selector

from .const import (
    AGG_MEAN,
    AGG_MEDIAN,
    AGG_MIN,
    CALIBRATION_EXTERNAL,
    CALIBRATION_OFF,
    CALIBRATION_OFFSET,
    COMMAND_HVAC,
    COMMAND_PRESET,
    COMMAND_TEMPERATURE,
    CONF_AREA,
    CONF_BOILER_ENTITY,
    CONF_CALIBRATION_ENTITIES,
    CONF_CALIBRATION_MODE,
    CONF_CIRCUIT,
    CONF_CIRCUITS,
    CONF_CLIMATES,
    CONF_COMMAND_MODE,
    CONF_DEVICE_CHANGE,
    CONF_FROST_TEMP,
    CONF_HELPER_OFF_PRESET,
    CONF_HELPER_ON_PRESET,
    CONF_HUMIDITY_SENSOR,
    CONF_HYSTERESIS,
    CONF_LEVELS,
    CONF_LINKED_WINDOW_SENSORS,
    CONF_MAX_TEMP,
    CONF_NEARBY_LIMIT,
    CONF_NEARBY_MODE,
    CONF_NEARBY_TEMP,
    CONF_NEARBY_ZONES,
    CONF_OCCUPANCY_MINUTES,
    CONF_OCCUPANCY_MODE,
    CONF_OCCUPANCY_RETURN_MINUTES,
    CONF_OCCUPANCY_SENSORS,
    CONF_OCCUPIED_END_MINUTES,
    CONF_OCCUPIED_LEVEL,
    CONF_OCCUPIED_MINUTES,
    CONF_OPTIMAL_START,
    CONF_OPTIMAL_START_MAX,
    CONF_OPTIMAL_STOP,
    CONF_OPTIMAL_STOP_MINUTES,
    CONF_OTHER_HEAT,
    CONF_OUTDOOR_SENSOR,
    CONF_PRESET_MAP,
    CONF_PRESET_NAMES,
    CONF_PRICE_LOW,
    CONF_PRICE_LOW_ENTITY,
    CONF_PRICE_SENSOR,
    CONF_PV_SENSOR,
    CONF_ROOM_PICTURE,
    CONF_ROOM_PICTURE_MEDIA,
    CONF_ROOM_USERS,
    CONF_SCHEDULE,
    CONF_SCHEDULE_HELPER,
    CONF_SCHEDULE_SOURCE,
    CONF_SECOND_COMMAND,
    CONF_SECOND_CRITERION,
    CONF_SECOND_DEVICES,
    CONF_SECOND_ENTITY,
    CONF_SECOND_HELP,
    CONF_SECOND_HELP_BELOW,
    CONF_SECOND_HELP_CRITERION,
    CONF_SECOND_HELP_START,
    CONF_SECOND_INSTEAD,
    CONF_SECOND_OFFSET,
    CONF_SECOND_OUTDOOR,
    CONF_SECOND_PV_THRESHOLD,
    CONF_SECOND_SWITCH_MINUTES,
    CONF_SOLAR_OFFSET,
    CONF_SOURCE,
    CONF_STARTS_HOUSE_SOURCE,
    CONF_STOP_TOLERANCE,
    CONF_SWITCHES,
    CONF_TEMP_AGGREGATION,
    CONF_TEMP_SENSORS,
    CONF_TEMP_UNIT,
    CONF_TOP_UP,
    CONF_TRV_BOOST_TEMP,
    CONF_USE_HOUSE_SOURCE,
    CONF_VALVE_DAY,
    CONF_VALVE_EXERCISE,
    CONF_VALVE_TIME,
    CONF_WEATHER,
    CONF_WINDOW_ACTION,
    CONF_WINDOW_CLOSE_DELAY,
    CONF_WINDOW_DROP_DEGREES,
    CONF_WINDOW_DROP_DETECT,
    CONF_WINDOW_DROP_MINUTES,
    CONF_WINDOW_OPEN_DELAY,
    CONF_WINDOW_SENSORS,
    CRITERION_CHEAP,
    CRITERION_COLD,
    CRITERION_ENTITY,
    CRITERION_MILD,
    CRITERION_PV,
    DEFAULT_LEVEL_TEMPS,
    DEVICE_CHANGE_DEVICE,
    DEVICE_CHANGE_ROOM,
    HOUSE_DEFAULTS,
    NEARBY_PRESET,
    NEARBY_TEMPERATURE,
    OCCUPANCY_LOWER,
    OCCUPANCY_RAISE,
    OCCUPANCY_RETURN_MAX,
    PRESET_AWAY,
    PRESET_FROST,
    PRESETS,
    ROOM_DEFAULTS,
    ROOM_PICTURE_MAX_BYTES,
    ROOM_PICTURE_MEDIA,
    ROOM_PICTURE_NONE,
    ROOM_PICTURE_TYPES,
    ROOM_PICTURES,
    SCHEDULE_HELPER,
    SCHEDULE_INTERNAL,
    SECOND_CRITERIA,
    SOURCE_CLIMATE,
    SOURCE_GT,
    SOURCE_SWITCH,
    WEEKDAYS,
    WINDOW_ACTION_FROST,
    WINDOW_ACTION_OFF,
)
from .flow_devices import (
    _boost_on,
    _boost_schema,
    _devices_done,
    _devices_schema,
    _in_use_error,
    _is_on_off,
    _no_hvac_action,
    _on_off_schema,
    _outdoor_error,
    _outdoor_humidity_error,
    _thermostat_schema,
)
from .flow_fields import (
    CONF_NAME,
    UNIT_CELSIUS,
    _bool,
    _entity,
    _kept,
    _merge,
    _number,
    _opt,
    _raises,
    _req,
    _select,
    _shown,
    _text,
    _UnitForms,
)
from .flow_house import HOUSE_ZONE_ID, _own_users
from .schedule import NAME_RE, ScheduleError, parse_schedule
from .util import (
    as_list,
)

# ---------------------------------------------------------------------------
# Room subentry flow
# ---------------------------------------------------------------------------


async def _picture_error(
    hass: HomeAssistant, media_id: str, placeholders: dict[str, str]
) -> str | None:
    """Why an image of the media cannot be the picture of a room, if it cannot."""
    try:
        media = await async_resolve_media(hass, media_id, None)
        # Only a file of Home Assistant: a stream or a remote image has no size to check.
        if media.path is None or media.mime_type not in ROOM_PICTURE_TYPES:
            return "picture_not_usable"
        size = (await hass.async_add_executor_job(media.path.stat)).st_size
    except (MediaSourceError, OSError):
        return "picture_not_usable"
    if size > ROOM_PICTURE_MAX_BYTES:
        # Rounded up: just over the limit does not read as the limit.
        placeholders["size"] = f"{ceil(size / 100_000) / 10:g}"
        return "picture_too_large"
    return None


class RoomSubentryFlow(_UnitForms, ConfigSubentryFlow):
    """Add or reconfigure a room."""

    def _last_step(self, step_id: str) -> bool:
        """The room settings end with the extras, or with when the valves are
        exercised when that is on (the current choice)."""
        if step_id == "extras_valves":
            return True
        d = self._shown()
        several, solar, valves = self._extras_shown()
        if as_list(d.get(CONF_SECOND_DEVICES)) and step_id in (
            "schedule_optimal",
            "schedule_internal",
            "schedule_helper",
        ):
            return False  # the forms of the second device follow
        if step_id in ("second", "second_details", "second_help_criterion", "second_criterion"):
            return self._second_last(step_id, d, several or solar or valves)
        exercise = valves and d.get(CONF_VALVE_EXERCISE, ROOM_DEFAULTS[CONF_VALVE_EXERCISE])
        if step_id == "extras":
            return not exercise
        # A form that has nothing to ask is skipped (the extras, the limits of the
        # optimal start / stop): the one before it is then the last.
        extras = several or solar or valves
        if step_id == "schedule_optimal":
            return not extras
        if step_id in ("schedule_internal", "schedule_helper"):
            return not extras and not self._optimal_shown()
        return False

    def _second_last(self, step_id: str, d: dict[str, Any], extras: bool) -> bool:
        """The last form of the second device is the last of all when the extras
        have nothing to ask (the current choices)."""
        if extras or step_id in ("second", "second_help_criterion"):
            return False
        criterion = d.get(CONF_SECOND_CRITERION)
        condition = bool(d.get(CONF_SECOND_INSTEAD) or d.get(CONF_SECOND_HELP_CRITERION))
        has_value = criterion in (CRITERION_PV, CRITERION_MILD, CRITERION_COLD, CRITERION_ENTITY)
        if step_id == "second_details":
            return not (condition and has_value)
        return True

    def __init__(self) -> None:
        """Initialize."""
        self._data: dict[str, Any] = {}
        self._reconfigure = False
        self._subentry_id: str | None = None

    def _unit(self) -> str:
        """Unit the forms of this flow use."""
        return str(self._get_entry().options.get(CONF_TEMP_UNIT, UNIT_CELSIUS))

    def _shown(self) -> dict[str, Any]:
        """Room values as the forms show them (unit of the house)."""
        return _shown(self._data, self._unit())

    def _kept(self, user_input: dict[str, Any] | None) -> dict[str, Any]:
        """What the user entered, converted to °C for storage."""
        return _kept(user_input, self._unit())

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        """Start a new room.

        Its command starts at Temperature, not at the default of a saved room
        without one (that stays as it was): some presets are not the room's
        (Tado: of the whole home, following its own schedule).
        """
        self._data = {**ROOM_DEFAULTS, CONF_COMMAND_MODE: COMMAND_TEMPERATURE}
        return await self.async_step_basics(user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Edit an existing room."""
        subentry = self._get_reconfigure_subentry()
        self._data = {**ROOM_DEFAULTS, **subentry.data, CONF_NAME: subentry.title}
        self._reconfigure = True
        self._subentry_id = subentry.subentry_id
        return await self.async_step_basics()

    async def async_step_basics(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Name, area, picture and how the room is heated."""
        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=self._data.get(CONF_NAME, "")): _text(),
                _opt(CONF_AREA, self._data): selector.AreaSelector(),
                _req(CONF_ROOM_PICTURE, self._data, ROOM_DEFAULTS): _select(
                    [ROOM_PICTURE_NONE, *ROOM_PICTURES, ROOM_PICTURE_MEDIA], "room_picture"
                ),
                vol.Required(CONF_SOURCE, default=self._data[CONF_SOURCE]): _select(
                    [SOURCE_GT, SOURCE_CLIMATE, SOURCE_SWITCH], "source"
                ),
            }
        )
        if user_input is not None:
            self._data = _merge(self._data, schema, self._kept(user_input))
            if self._data[CONF_ROOM_PICTURE] == ROOM_PICTURE_MEDIA:
                return await self.async_step_picture()
            self._data.pop(CONF_ROOM_PICTURE_MEDIA, None)
            return await self.async_step_devices()
        return self.async_show_form(step_id="basics", data_schema=schema)

    async def async_step_picture(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """The image of the room, from the media of Home Assistant."""
        chosen = self._data.get(CONF_ROOM_PICTURE_MEDIA)
        errors: dict[str, str] = {}
        placeholders = {"size": ""}
        if user_input is not None:
            image = user_input[CONF_ROOM_PICTURE_MEDIA]
            # The one already chosen is kept without a check, also when it is gone meanwhile.
            if image != chosen and (
                error := await _picture_error(self.hass, image["media_content_id"], placeholders)
            ):
                errors[CONF_ROOM_PICTURE_MEDIA] = error
                chosen = image
            else:
                self._data[CONF_ROOM_PICTURE_MEDIA] = image
                return await self.async_step_devices()
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_ROOM_PICTURE_MEDIA, description={"suggested_value": chosen}
                ): selector.MediaSelector({"accept": ["image/*"]})
            }
        )
        return self.async_show_form(
            step_id="picture",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_devices(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """The devices that heat the room (and the command for other thermostats)."""
        d = self._data
        schema = _devices_schema(d)
        # Only a house with a heat source asks whether the room heats from it.
        with_source = bool(self._get_entry().options.get(CONF_BOILER_ENTITY))
        if with_source:
            schema = schema.extend(
                {
                    vol.Required(
                        CONF_USE_HOUSE_SOURCE, default=bool(d.get(CONF_USE_HOUSE_SOURCE, True))
                    ): _bool()
                }
            )
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {"entity": "", "owner": ""}
        if user_input is not None:
            # A relay room without a relay: radiators on the heat source of the house,
            # which they follow (not for the whole-house zone, which is the source).
            no_relay = (
                with_source
                and bool(user_input.get(CONF_USE_HOUSE_SOURCE, True))
                and not self._is_house_zone()
            )
            errors = _devices_done(d, user_input, no_relay)
            if errors.get(CONF_SWITCHES) == "no_devices" and with_source:
                errors = {CONF_SWITCHES: "no_relay_needs_source"}
            if with_source:
                d[CONF_USE_HOUSE_SOURCE] = bool(user_input.get(CONF_USE_HOUSE_SOURCE, True))
            key = CONF_SWITCHES if d[CONF_SOURCE] == SOURCE_SWITCH else CONF_CLIMATES
            skip = (self._get_entry().entry_id, self._subentry_id)
            if not errors and (
                error := _in_use_error(
                    self.hass, list(user_input.get(key) or []), skip, placeholders
                )
            ):
                errors = {key: error}
            elif not errors and set(user_input.get(key) or []) & set(
                as_list(d.get(CONF_SECOND_DEVICES))
            ):
                # The second device of the room cannot also be one of its own devices.
                errors = {key: "own_second_device"}
            if not errors:
                if with_source and d.get(CONF_USE_HOUSE_SOURCE, True) and not self._is_house_zone():
                    return await self.async_step_house_source()
                if not with_source and self._house_circuits():
                    return await self.async_step_room_circuit()
                return await self._after_devices()
        return self.async_show_form(
            step_id="devices",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    def _is_house_zone(self) -> bool:
        """The whole-house zone is reconfigured (it always starts the heat source)."""
        if not self._subentry_id:
            return False
        sub = self._get_entry().subentries.get(self._subentry_id)
        return sub is not None and sub.unique_id == HOUSE_ZONE_ID

    async def _after_devices(self) -> SubentryFlowResult:
        """The step after the devices, by how the room is controlled."""
        d = self._data
        if d[CONF_SOURCE] == SOURCE_GT:
            return await self.async_step_levels()
        if _is_on_off(d):
            return await self.async_step_control_on_off()
        if _boost_on(d):
            return await self.async_step_control_boost()
        return await self.async_step_control_thermostat()

    async def async_step_house_source(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """A room of the heat source: may it start the heat source (off: a secondary room)."""
        fields: dict[Any, Any] = {
            vol.Required(
                CONF_STARTS_HOUSE_SOURCE,
                default=bool(self._data.get(CONF_STARTS_HOUSE_SOURCE, True)),
            ): _bool()
        }
        # Topped up while the heat source runs: TRVs and relays (SHC opens them);
        # not a Generic Thermostat, which decides its relay by itself.
        top_up = self._data.get(CONF_SOURCE) in (SOURCE_CLIMATE, SOURCE_SWITCH)
        if top_up:
            fields[vol.Required(CONF_TOP_UP, default=bool(self._data.get(CONF_TOP_UP, False)))] = (
                _bool()
            )
        # The circuit of the room, among those of the house (only when it has some).
        self._circuit_field(fields)
        schema = vol.Schema(fields)
        if user_input is not None:
            self._data[CONF_STARTS_HOUSE_SOURCE] = bool(
                user_input.get(CONF_STARTS_HOUSE_SOURCE, True)
            )
            if top_up:
                self._data[CONF_TOP_UP] = bool(user_input.get(CONF_TOP_UP, False))
            else:
                self._data.pop(CONF_TOP_UP, None)
            self._keep_circuit(user_input)
            return await self._after_devices()
        return self.async_show_form(step_id="house_source", data_schema=schema)

    def _house_circuits(self) -> list[str]:
        """The circuit relays of the house (also without a heat source)."""
        return as_list(self._get_entry().options.get(CONF_CIRCUITS))

    def _circuit_field(self, fields: dict[Any, Any]) -> None:
        """The Circuit field of the room, when the house has circuits."""
        circuits = self._house_circuits()
        if not circuits:
            return
        options = [
            selector.SelectOptionDict(
                value=c,
                label=str(
                    (st := self.hass.states.get(c)) and st.attributes.get("friendly_name") or c
                ),
            )
            for c in circuits
        ]
        current = self._data.get(CONF_CIRCUIT)
        fields[
            vol.Optional(
                CONF_CIRCUIT,
                description={"suggested_value": current if current in circuits else None},
            )
        ] = selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=options, mode=selector.SelectSelectorMode.DROPDOWN
            )
        )

    def _keep_circuit(self, user_input: dict[str, Any]) -> None:
        """Keep the chosen circuit of the room (none: no circuit)."""
        if user_input.get(CONF_CIRCUIT):
            self._data[CONF_CIRCUIT] = user_input[CONF_CIRCUIT]
        else:
            self._data.pop(CONF_CIRCUIT, None)

    async def async_step_room_circuit(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Without a heat source: the circuit (zone valve) of the room, if any."""
        fields: dict[Any, Any] = {}
        self._circuit_field(fields)
        if user_input is not None:
            self._keep_circuit(user_input)
            return await self._after_devices()
        return self.async_show_form(step_id="room_circuit", data_schema=vol.Schema(fields))

    def _on_off(self) -> bool:
        """True when the room is controlled on / off (relays or hvac_mode)."""
        return _is_on_off(self._data)

    async def async_step_control_on_off(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Hysteresis and minimum times (relays and on / off)."""
        schema = _on_off_schema(self._shown(), False)
        if user_input is not None:
            self._data = _merge(self._data, schema, self._kept(user_input))
            return await self.async_step_levels()
        return self.async_show_form(step_id="control_on_off", data_schema=schema)

    async def async_step_control_thermostat(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """The hysteresis of a thermostat without hvac_action (skipped otherwise)."""
        schema = _thermostat_schema(self._shown(), self.hass)
        if not schema.schema:
            return await self.async_step_levels()
        if user_input is not None:
            self._data = _merge(self._data, schema, self._kept(user_input))
            return await self.async_step_levels()
        return self.async_show_form(step_id="control_thermostat", data_schema=schema)

    async def async_step_control_boost(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """TRV boost: its temperature (empty = maximum of the house) and the hysteresis."""
        low, high = self._safety_limits()
        shown = self._shown()
        if self._data.get(CONF_TRV_BOOST_TEMP) is not None:
            value = float(self._data[CONF_TRV_BOOST_TEMP])
            shown = {
                **shown,
                **_shown({CONF_TRV_BOOST_TEMP: min(max(value, low), high)}, self._unit()),
            }
        schema = _boost_schema(shown, low, high, False)
        if user_input is not None:
            self._data = _merge(self._data, schema, self._kept(user_input))
            return await self.async_step_levels()
        return self.async_show_form(step_id="control_boost", data_schema=schema)

    def _safety_limits(self) -> tuple[float, float]:
        """Frost protection and maximum temperature of the house (°C), the limits of a level."""
        entry = self._get_entry()
        options = {**HOUSE_DEFAULTS, **entry.data, **entry.options}
        return float(options[CONF_FROST_TEMP]), float(options[CONF_MAX_TEMP])

    def _current_levels(self) -> dict[str, float]:
        """Level temperatures in use now (edited from the card or numbers included)."""
        levels = {p: float(v) for p, v in DEFAULT_LEVEL_TEMPS.items()}
        levels.update({p: float(v) for p, v in (self._data.get(CONF_LEVELS) or {}).items()})
        house = getattr(self._get_entry(), "runtime_data", None)
        room = house.rooms.get(self._subentry_id) if house and self._subentry_id else None
        if room is not None:
            levels.update(room.levels)
        return levels

    def _device_presets(self) -> list[str]:
        """Presets offered by the chosen thermostats."""
        found: list[str] = []
        for entity_id in self._data.get(CONF_CLIMATES) or []:
            state = self.hass.states.get(entity_id)
            if state is None:
                continue
            for name in state.attributes.get("preset_modes") or []:
                if name and name != "none" and name not in found:
                    found.append(str(name))
        return found

    async def async_step_levels(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Level names or thermostat presets, level temperatures and what 'nearby' means."""
        d = self._shown()
        source = d[CONF_SOURCE]
        uses_presets = source == SOURCE_CLIMATE and d.get(CONF_COMMAND_MODE) == COMMAND_PRESET
        names = dict(d.get(CONF_PRESET_NAMES) or {})
        device_presets = self._device_presets() if uses_presets else []
        preset_map = d.get(CONF_PRESET_MAP)
        if preset_map is None:
            # No choice saved yet: the thermostat preset with the same name.
            preset_map = {
                p: names.get(p) or p for p in PRESETS if (names.get(p) or p) in device_presets
            }
        low, high = self._safety_limits()
        levels = {
            p: _shown({f"temp_{p}": min(max(v, low), high)}, self._unit())[f"temp_{p}"]
            for p, v in self._current_levels().items()
        }

        # "Nearby" happens only in a house with nearby zones.
        nearby = bool(self._get_entry().options.get(CONF_NEARBY_ZONES))
        fields: dict[Any, Any] = {}
        if nearby:
            fields[vol.Required(CONF_NEARBY_MODE, default=d[CONF_NEARBY_MODE])] = _select(
                [NEARBY_PRESET, NEARBY_TEMPERATURE], "nearby_mode"
            )
            fields[
                vol.Required(CONF_NEARBY_LIMIT, default=bool(d.get(CONF_NEARBY_LIMIT, False)))
            ] = _bool()
        if source != SOURCE_GT:
            for preset in PRESETS:
                if uses_presets:
                    key = vol.Optional(
                        f"device_{preset}", description={"suggested_value": preset_map.get(preset)}
                    )
                    fields[key] = (
                        selector.SelectSelector(
                            selector.SelectSelectorConfig(
                                options=device_presets,
                                custom_value=True,
                                mode=selector.SelectSelectorMode.DROPDOWN,
                            )
                        )
                        if device_presets
                        else _text()
                    )
                else:
                    fields[vol.Optional(f"name_{preset}", default=names.get(preset, preset))] = (
                        _text()
                    )
                # Steps of 0.1: a room regulated by its sensor uses the value as it is;
                # a thermostat gets it rounded to its own step.
                fields[vol.Required(f"temp_{preset}", default=levels[preset])] = _number(
                    low, high, 0.1, "°C"
                )
        schema = vol.Schema(fields)
        if not fields:
            # Generic Thermostat in a house without nearby zones: nothing to ask.
            return await self.async_step_sensors()
        placeholders = {"presets": ", ".join(device_presets) or "-", "name": ""}
        if user_input is not None:
            if uses_presets:
                chosen = {p: str(user_input.get(f"device_{p}") or "").strip() for p in PRESETS}
                chosen = {p: v for p, v in chosen.items() if v and v != "none"}
                values = [v.lower() for v in chosen.values()]
                new_names: dict[str, str] = {}
            else:
                chosen = {}
                new_names = {
                    p: str(user_input.get(f"name_{p}", "")).strip() or p
                    for p in PRESETS
                    if source != SOURCE_GT
                }
                values = [n.lower() for n in new_names.values()]
                bad = next((n for n in new_names.values() if not NAME_RE.fullmatch(n)), None)
                if bad is not None:
                    return self.async_show_form(
                        step_id="levels",
                        data_schema=schema,
                        errors={"base": "invalid_level_name"},
                        description_placeholders={**placeholders, "name": bad},
                    )
                # The key of another level (home, sleep, eco, away, comfort,
                # activity, frost) would take that level's place in the schedule.
                taken = next(
                    (
                        n
                        for p, n in new_names.items()
                        if n.lower() != p and (n.lower() in PRESETS or n.lower() == PRESET_FROST)
                    ),
                    None,
                )
                if taken is not None:
                    return self.async_show_form(
                        step_id="levels",
                        data_schema=schema,
                        errors={"base": "level_name_is_key"},
                        description_placeholders={**placeholders, "name": taken},
                    )
            if len(set(values)) != len(values):
                return self.async_show_form(
                    step_id="levels",
                    data_schema=schema,
                    errors={"base": "duplicate_names"},
                    description_placeholders=placeholders,
                )
            self._data[CONF_PRESET_NAMES] = new_names
            if uses_presets:
                self._data[CONF_PRESET_MAP] = chosen
            else:
                self._data.pop(CONF_PRESET_MAP, None)
            if source != SOURCE_GT:
                kept = self._kept({f"temp_{p}": user_input[f"temp_{p}"] for p in PRESETS})
                self._data[CONF_LEVELS] = {p: float(kept[f"temp_{p}"]) for p in PRESETS}
            else:
                self._data.pop(CONF_LEVELS, None)
            if nearby:
                self._data[CONF_NEARBY_MODE] = user_input[CONF_NEARBY_MODE]
                self._data[CONF_NEARBY_LIMIT] = bool(user_input.get(CONF_NEARBY_LIMIT, False))
                if user_input[CONF_NEARBY_MODE] == NEARBY_TEMPERATURE:
                    return await self.async_step_levels_nearby()
            return await self.async_step_sensors()
        return self.async_show_form(
            step_id="levels", data_schema=schema, description_placeholders=placeholders
        )

    async def async_step_levels_nearby(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Fixed temperature when someone is nearby."""
        low, high = self._safety_limits()
        current = float(self._data.get(CONF_NEARBY_TEMP, ROOM_DEFAULTS[CONF_NEARBY_TEMP]))
        shown = _shown({CONF_NEARBY_TEMP: min(max(current, low), high)}, self._unit())
        schema = vol.Schema(
            {_req(CONF_NEARBY_TEMP, shown, ROOM_DEFAULTS): _number(low, high, 0.1, "°C")}
        )
        if user_input is not None:
            self._data = _merge(self._data, schema, self._kept(user_input))
            return await self.async_step_sensors()
        return self.async_show_form(step_id="levels_nearby", data_schema=schema)

    async def async_step_sensors(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Temperature, calibration (TRVs only) and occupancy sensors."""
        d = self._shown()
        if d[CONF_SOURCE] == SOURCE_GT:
            return await self.async_step_sensors_gt(user_input)
        trv = d[CONF_SOURCE] == SOURCE_CLIMATE
        relay = d[CONF_SOURCE] == SOURCE_SWITCH
        fields: dict[Any, Any] = {
            _req(CONF_TEMP_SENSORS, d, ROOM_DEFAULTS): _entity(
                "sensor", multiple=True, device_class="temperature"
            ),
        }
        if trv:
            fields[_req(CONF_CALIBRATION_MODE, d, ROOM_DEFAULTS)] = _select(
                [CALIBRATION_OFF, CALIBRATION_OFFSET, CALIBRATION_EXTERNAL], "calibration"
            )
        fields[_req(CONF_OCCUPANCY_SENSORS, d, ROOM_DEFAULTS)] = _entity(
            ["binary_sensor", "input_boolean"], multiple=True
        )
        # Who uses the room: not for the whole-house zone (the presence of the house
        # is already everyone's).
        if not self._is_house_zone():
            fields[_req(CONF_ROOM_USERS, d, ROOM_DEFAULTS)] = _entity(
                ["person", "device_tracker", "input_boolean", "switch", "binary_sensor"],
                multiple=True,
            )
        fields[_opt(CONF_HUMIDITY_SENSOR, d)] = _entity("sensor", device_class="humidity")
        schema = vol.Schema(fields)
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {"entity": "", "owner": ""}
        if user_input is not None:
            if _own_users(self._data, user_input):
                errors[CONF_ROOM_USERS] = "room_users_own_device"
            elif relay and not user_input.get(CONF_TEMP_SENSORS):
                errors[CONF_TEMP_SENSORS] = "sensor_required"
            elif _boost_on(self._data) and not user_input.get(CONF_TEMP_SENSORS):
                errors[CONF_TEMP_SENSORS] = "boost_sensor_required"
            elif (
                trv
                and user_input.get(CONF_CALIBRATION_MODE, CALIBRATION_OFF) != CALIBRATION_OFF
                and not user_input.get(CONF_TEMP_SENSORS)
            ):
                # The calibration writes the room temperature into the TRV.
                errors[CONF_CALIBRATION_MODE] = "calibration_sensor_required"
            elif error := _outdoor_error(
                self.hass, list(user_input.get(CONF_TEMP_SENSORS) or []), placeholders
            ):
                errors[CONF_TEMP_SENSORS] = error
            elif error := _outdoor_humidity_error(
                self.hass, user_input.get(CONF_HUMIDITY_SENSOR), placeholders
            ):
                errors[CONF_HUMIDITY_SENSOR] = error
            else:
                self._data = _merge(self._data, schema, self._kept(user_input))
                if not trv:
                    self._data[CONF_CALIBRATION_MODE] = CALIBRATION_OFF
                return await self.async_step_sensors_details()
        return self.async_show_form(
            step_id="sensors",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_sensors_gt(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Occupancy sensors only: a Generic Thermostat regulates by its own sensor.

        The form has no temperature sensors, so saving it keeps none.
        """
        d = self._shown()
        fields: dict[Any, Any] = {
            _req(CONF_OCCUPANCY_SENSORS, d, ROOM_DEFAULTS): _entity(
                ["binary_sensor", "input_boolean"], multiple=True
            ),
        }
        if not self._is_house_zone():  # not for the whole house: everyone's already
            fields[_req(CONF_ROOM_USERS, d, ROOM_DEFAULTS)] = _entity(
                ["person", "device_tracker", "input_boolean", "switch", "binary_sensor"],
                multiple=True,
            )
        fields[_opt(CONF_HUMIDITY_SENSOR, d)] = _entity("sensor", device_class="humidity")
        schema = vol.Schema(fields)
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {"entity": "", "owner": ""}
        if user_input is not None:
            if _own_users(self._data, user_input):
                errors[CONF_ROOM_USERS] = "room_users_own_device"
            elif error := _outdoor_humidity_error(
                self.hass, user_input.get(CONF_HUMIDITY_SENSOR), placeholders
            ):
                errors[CONF_HUMIDITY_SENSOR] = error
            else:
                self._data = _merge(self._data, schema, self._kept(user_input))
                self._data[CONF_TEMP_SENSORS] = []
                self._data[CONF_CALIBRATION_MODE] = CALIBRATION_OFF
                return await self.async_step_sensors_details()
        return self.async_show_form(
            step_id="sensors_gt",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_sensors_details(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Only what the chosen sensors need."""
        d = self._shown()
        fields: dict[Any, Any] = {}
        if len(as_list(d.get(CONF_TEMP_SENSORS))) > 1:
            fields[_req(CONF_TEMP_AGGREGATION, d, ROOM_DEFAULTS)] = _select(
                [AGG_MEAN, AGG_MIN, AGG_MEDIAN], "aggregation"
            )
        if d.get(CONF_CALIBRATION_MODE, CALIBRATION_OFF) != CALIBRATION_OFF:
            fields[_req(CONF_CALIBRATION_ENTITIES, d, ROOM_DEFAULTS)] = _entity(
                "number", multiple=True
            )
        # TRVs with a room sensor are boosted for frost protection until frost
        # protection + hysteresis, and a room topped up while the boiler runs
        # uses it as its band; asked here when no earlier step asked for it.
        if (
            (as_list(d.get(CONF_TEMP_SENSORS)) or d.get(CONF_TOP_UP))
            and d[CONF_SOURCE] == SOURCE_CLIMATE
            and d.get(CONF_COMMAND_MODE) != COMMAND_HVAC
            and not _boost_on(d)
            and not _no_hvac_action(self.hass, d)
        ):
            fields[_req(CONF_HYSTERESIS, d, ROOM_DEFAULTS)] = _number(0.1, 3, 0.1, "°C")
        schema = vol.Schema(fields)
        if not fields:
            return await self._after_sensors()
        errors: dict[str, str] = {}
        if user_input is not None:
            if CONF_CALIBRATION_ENTITIES in schema.schema and not as_list(
                user_input.get(CONF_CALIBRATION_ENTITIES)
            ):
                # Without them the calibration chosen before does nothing.
                errors[CONF_CALIBRATION_ENTITIES] = "calibration_entities_required"
            else:
                self._data = _merge(self._data, schema, self._kept(user_input))
                return await self._after_sensors()
        return self.async_show_form(step_id="sensors_details", data_schema=schema, errors=errors)

    async def _after_sensors(self) -> SubentryFlowResult:
        """With occupancy sensors, what they do; else the windows."""
        if as_list(self._data.get(CONF_OCCUPANCY_SENSORS)):
            return await self.async_step_occupancy()
        return await self.async_step_windows()

    async def async_step_occupancy(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """What the occupancy sensors do: lower an empty room, or raise an occupied one."""
        d = self._shown()
        schema = vol.Schema(
            {
                _req(CONF_OCCUPANCY_MODE, d, ROOM_DEFAULTS): _select(
                    [OCCUPANCY_LOWER, OCCUPANCY_RAISE], "occupancy_mode"
                )
            }
        )
        if user_input is not None:
            self._data = _merge(self._data, schema, self._kept(user_input))
            if _raises(self._data):
                return await self.async_step_occupancy_raise()
            return await self.async_step_occupancy_lower()
        return self.async_show_form(step_id="occupancy", data_schema=schema)

    async def async_step_occupancy_lower(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Lower when empty: the two delays."""
        d = self._shown()
        # A value saved with the older maximum (120) is shown as the new one.
        back = min(float(d.get(CONF_OCCUPANCY_RETURN_MINUTES, 0) or 0), OCCUPANCY_RETURN_MAX)
        schema = vol.Schema(
            {
                _req(CONF_OCCUPANCY_MINUTES, d, ROOM_DEFAULTS): _number(1, 720, 1, "min"),
                vol.Required(CONF_OCCUPANCY_RETURN_MINUTES, default=back): _number(
                    0, OCCUPANCY_RETURN_MAX, 1, "min"
                ),
            }
        )
        if user_input is not None:
            self._data = _merge(self._data, schema, self._kept(user_input))
            return await self.async_step_windows()
        return self.async_show_form(step_id="occupancy_lower", data_schema=schema)

    async def async_step_occupancy_raise(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Raise when occupied: the level and the two delays."""
        d = self._shown()
        schema = vol.Schema(
            {
                _req(CONF_OCCUPIED_LEVEL, d, ROOM_DEFAULTS): _select(
                    [p for p in PRESETS if p != PRESET_AWAY], "preset"
                ),
                _req(CONF_OCCUPIED_MINUTES, d, ROOM_DEFAULTS): _number(
                    0, OCCUPANCY_RETURN_MAX, 1, "min"
                ),
                _req(CONF_OCCUPIED_END_MINUTES, d, ROOM_DEFAULTS): _number(1, 720, 1, "min"),
            }
        )
        if user_input is not None:
            self._data = _merge(self._data, schema, self._kept(user_input))
            return await self.async_step_windows()
        return self.async_show_form(step_id="occupancy_raise", data_schema=schema)

    async def async_step_windows(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Window and door sensors."""
        d = self._shown()
        schema = vol.Schema(
            {
                _req(CONF_WINDOW_SENSORS, d, ROOM_DEFAULTS): _entity(
                    ["binary_sensor", "input_boolean"], multiple=True
                ),
                _req(CONF_LINKED_WINDOW_SENSORS, d, ROOM_DEFAULTS): _entity(
                    ["binary_sensor", "input_boolean"], multiple=True
                ),
                _req(CONF_WINDOW_DROP_DETECT, d, ROOM_DEFAULTS): _bool(),
                _req(CONF_OTHER_HEAT, d, ROOM_DEFAULTS): _entity("climate", multiple=True),
                _req(CONF_SECOND_DEVICES, d, ROOM_DEFAULTS): _entity(
                    ["climate", "switch", "input_boolean"], multiple=True
                ),
            }
        )
        errors: dict[str, str] = {}
        placeholders: dict[str, str] = {"entity": "", "owner": ""}
        if user_input is not None and (
            error := self._second_devices_error(user_input, placeholders)
        ):
            errors[CONF_SECOND_DEVICES] = error
            user_input = None
        if user_input is not None:
            # A device of the room cannot be the other heat of the same room.
            own = set(as_list(self._data.get(CONF_CLIMATES)))
            if own & set(as_list(user_input.get(CONF_OTHER_HEAT))):
                errors[CONF_OTHER_HEAT] = "other_heat_own_device"
            else:
                self._data = _merge(self._data, schema, self._kept(user_input))
                return await self.async_step_windows_details()
        return self.async_show_form(
            step_id="windows",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_windows_details(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Delays and action, only with window sensors or the temperature drop detection."""
        d = self._shown()
        sensors = as_list(d.get(CONF_WINDOW_SENSORS)) + as_list(d.get(CONF_LINKED_WINDOW_SENSORS))
        drop = bool(d.get(CONF_WINDOW_DROP_DETECT))
        fields: dict[Any, Any] = {}
        if sensors or drop:
            fields[_req(CONF_WINDOW_OPEN_DELAY, d, ROOM_DEFAULTS)] = _number(0, 3600, 5, "s")
            fields[_req(CONF_WINDOW_CLOSE_DELAY, d, ROOM_DEFAULTS)] = _number(0, 3600, 5, "s")
            fields[_req(CONF_WINDOW_ACTION, d, ROOM_DEFAULTS)] = _select(
                [WINDOW_ACTION_FROST, WINDOW_ACTION_OFF], "window_action"
            )
        if drop:
            fields[_req(CONF_WINDOW_DROP_DEGREES, d, ROOM_DEFAULTS)] = _number(0.2, 5, 0.1, "°C")
            fields[_req(CONF_WINDOW_DROP_MINUTES, d, ROOM_DEFAULTS)] = _number(1, 30, 1, "min")
        schema = vol.Schema(fields)
        if not fields:
            return await self._after_windows()
        if user_input is not None:
            self._data = _merge(self._data, schema, self._kept(user_input))
            return await self._after_windows()
        return self.async_show_form(step_id="windows_details", data_schema=schema)

    async def _after_windows(self) -> SubentryFlowResult:
        """The schedule (the forms of a second device come after it)."""
        if as_list(self._data.get(CONF_SECOND_DEVICES)):
            return await self.async_step_schedule()
        # No second device: nothing of it is kept.
        for key in (
            CONF_SECOND_DEVICES,
            CONF_SECOND_INSTEAD,
            CONF_SECOND_HELP,
            CONF_SECOND_COMMAND,
            CONF_SECOND_CRITERION,
            CONF_SECOND_PV_THRESHOLD,
            CONF_SECOND_OUTDOOR,
            CONF_SECOND_ENTITY,
            CONF_SECOND_SWITCH_MINUTES,
            CONF_SECOND_OFFSET,
            CONF_SECOND_HELP_BELOW,
            CONF_SECOND_HELP_START,
            CONF_SECOND_HELP_CRITERION,
        ):
            self._data.pop(key, None)
        return await self.async_step_schedule()

    def _second_devices_error(
        self, user_input: dict[str, Any], placeholders: dict[str, str]
    ) -> str | None:
        """Why the second devices chosen cannot be used (None: they can)."""
        devices = list(user_input.get(CONF_SECOND_DEVICES) or [])
        if not devices:
            return None
        own = set(as_list(self._data.get(CONF_CLIMATES))) | set(
            as_list(self._data.get(CONF_SWITCHES))
        )
        if own & set(devices):
            return "second_own_device"
        if set(devices) & set(as_list(user_input.get(CONF_OTHER_HEAT))):
            return "second_other_heat"
        skip = (self._get_entry().entry_id, self._subentry_id)
        if error := _in_use_error(self.hass, devices, skip, placeholders):
            return error
        for entity_id in devices:
            state = self.hass.states.get(entity_id)
            modes = state.attributes.get("hvac_modes") if state is not None else None
            # Known modes without heat (only auto or heat_cool): it might cool.
            if entity_id.startswith("climate.") and modes and "heat" not in modes:
                placeholders["entity"] = entity_id
                return "second_no_heat"
        if not self._has_room_temperature() and self._second_needs_sensor(devices):
            return "second_needs_sensor"
        return None

    # ------------------------------------------------------------------
    # A second device of the room
    # ------------------------------------------------------------------
    def _plain_radiators(self) -> bool:
        """Plain radiators on the heat source of the house (no TRV, no relay): they
        heat whenever it runs, so nothing can be used instead of them."""
        d = self._data
        with_source = bool(self._get_entry().options.get(CONF_BOILER_ENTITY))
        return (
            d.get(CONF_SOURCE) == SOURCE_SWITCH
            and not as_list(d.get(CONF_SWITCHES))
            and with_source
            and bool(d.get(CONF_USE_HOUSE_SOURCE, True))
        )

    async def async_step_second(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """How the second device is used: instead of the room's heating, as a help, or both."""
        d = self._shown()
        instead = not self._plain_radiators()
        fields: dict[Any, Any] = {}
        if instead:
            fields[_req(CONF_SECOND_INSTEAD, d, ROOM_DEFAULTS)] = _bool()
        fields[_req(CONF_SECOND_HELP, d, ROOM_DEFAULTS)] = _bool()
        schema = vol.Schema(fields)
        errors: dict[str, str] = {}
        if user_input is not None:
            use_instead = instead and bool(user_input.get(CONF_SECOND_INSTEAD))
            if not (use_instead or user_input.get(CONF_SECOND_HELP)):
                errors["base"] = "second_use_needed"
            else:
                self._data = _merge(self._data, schema, self._kept(user_input))
                self._data[CONF_SECOND_INSTEAD] = use_instead
                return await self.async_step_second_details()
        return self.async_show_form(step_id="second", data_schema=schema, errors=errors)

    def _has_room_temperature(self) -> bool:
        """The room has a temperature of its own: its sensors, or a Generic Thermostat."""
        d = self._data
        return d.get(CONF_SOURCE) == SOURCE_GT or bool(as_list(d.get(CONF_TEMP_SENSORS)))

    def _second_needs_sensor(self, devices: list[str]) -> bool:
        """A relay is turned on and off by the room temperature (a thermostat may be too)."""
        return any(not e.startswith("climate.") for e in devices)

    async def async_step_second_details(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """How the second device is commanded, when it is used instead and how it helps."""
        d = self._shown()
        devices = as_list(self._data.get(CONF_SECOND_DEVICES))
        instead = bool(self._data.get(CONF_SECOND_INSTEAD))
        helps = bool(self._data.get(CONF_SECOND_HELP))
        fields: dict[Any, Any] = {}
        if any(e.startswith("climate.") for e in devices):
            fields[_req(CONF_SECOND_COMMAND, d, ROOM_DEFAULTS)] = _select(
                [COMMAND_TEMPERATURE, COMMAND_HVAC], "second_command"
            )
        if instead:
            fields[self._criterion_key(d)] = _select(self._second_criteria(), "second_criterion")
            fields[_req(CONF_SECOND_SWITCH_MINUTES, d, ROOM_DEFAULTS)] = _number(0, 240, 1, "min")
            fields[_req(CONF_SECOND_OFFSET, d, ROOM_DEFAULTS)] = _number(0, 3, 0.1, "°C")
        if helps:
            fields[_req(CONF_SECOND_HELP_BELOW, d, ROOM_DEFAULTS)] = _number(0.2, 5, 0.1, "°C")
            # Helping during the optimal start: only when the room has one.
            if d.get(CONF_OPTIMAL_START):
                fields[_req(CONF_SECOND_HELP_START, d, ROOM_DEFAULTS)] = _bool()
            if not instead:
                fields[_req(CONF_SECOND_HELP_CRITERION, d, ROOM_DEFAULTS)] = _bool()
        schema = vol.Schema(fields)
        errors: dict[str, str] = {}
        if user_input is not None:
            values = self._kept(user_input)
            command = values.get(CONF_SECOND_COMMAND, self._data.get(CONF_SECOND_COMMAND))
            if (
                command == COMMAND_HVAC
                and any(e.startswith("climate.") for e in devices)
                and not self._has_room_temperature()
            ):
                errors[CONF_SECOND_COMMAND] = "second_needs_sensor"
            else:
                self._data = _merge(self._data, schema, values)
                if instead:
                    self._data.pop(CONF_SECOND_HELP_CRITERION, None)
                if not self._data.get(CONF_OPTIMAL_START):
                    self._data.pop(CONF_SECOND_HELP_START, None)
                if instead or self._data.get(CONF_SECOND_HELP_CRITERION):
                    if not instead:
                        # The criterion of the help is chosen on the next form.
                        return await self.async_step_second_help_criterion()
                    return await self.async_step_second_criterion()
                return await self.async_step_extras()
        return self.async_show_form(step_id="second_details", data_schema=schema, errors=errors)

    async def async_step_second_help_criterion(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """The criterion the help waits for (only with *Help only when the criterion is met*)."""
        d = self._shown()
        schema = vol.Schema(
            {
                self._criterion_key(d): _select(self._second_criteria(), "second_criterion"),
                _req(CONF_SECOND_SWITCH_MINUTES, d, ROOM_DEFAULTS): _number(0, 240, 1, "min"),
            }
        )
        if user_input is not None:
            self._data = _merge(self._data, schema, self._kept(user_input))
            return await self.async_step_second_criterion()
        return self.async_show_form(step_id="second_help_criterion", data_schema=schema)

    def _second_criteria(self) -> list[str]:
        """The conditions the house can tell: each needs what it reads."""
        return [c for c in SECOND_CRITERIA if self._second_criterion_error(c) is None]

    def _criterion_key(self, d: dict[str, Any]) -> vol.Required:
        """The condition field, with the current one when it can still be told."""
        options = self._second_criteria()
        current = d.get(CONF_SECOND_CRITERION)
        return vol.Required(
            CONF_SECOND_CRITERION, default=current if current in options else options[0]
        )

    def _second_criterion_error(self, criterion: str) -> str | None:
        """What the criterion reads is missing in the house (its error key)."""
        entry = self._get_entry()
        house = {**entry.data, **entry.options}
        if criterion == CRITERION_PV and not house.get(CONF_PV_SENSOR):
            return "second_needs_pv"
        if criterion == CRITERION_CHEAP and not (
            house.get(CONF_PRICE_SENSOR)
            and (house.get(CONF_PRICE_LOW) not in (None, "") or house.get(CONF_PRICE_LOW_ENTITY))
        ):
            return "second_needs_price"
        if criterion in (CRITERION_MILD, CRITERION_COLD) and not (
            house.get(CONF_OUTDOOR_SENSOR) or house.get(CONF_WEATHER)
        ):
            return "second_needs_outdoor"
        return None

    async def async_step_second_criterion(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """The value of the criterion: the surplus, the outdoor temperature or the entity."""
        d = self._shown()
        criterion = self._data.get(CONF_SECOND_CRITERION, ROOM_DEFAULTS[CONF_SECOND_CRITERION])
        fields: dict[Any, Any] = {}
        if criterion == CRITERION_PV:
            fields[_req(CONF_SECOND_PV_THRESHOLD, d, ROOM_DEFAULTS)] = _number(0, 100000, 50, "W")
        elif criterion in (CRITERION_MILD, CRITERION_COLD):
            fields[_req(CONF_SECOND_OUTDOOR, d, ROOM_DEFAULTS)] = _number(-30, 30, 0.5, "°C")
        elif criterion == CRITERION_ENTITY:
            fields[
                vol.Required(CONF_SECOND_ENTITY, default=d.get(CONF_SECOND_ENTITY) or vol.UNDEFINED)
            ] = _entity(["binary_sensor", "input_boolean", "switch"])
        schema = vol.Schema(fields)
        errors: dict[str, str] = {}
        error = self._second_criterion_error(criterion)
        if user_input is None and not fields and error is None:
            user_input = {}
        if user_input is not None:
            if error is not None:
                errors["base"] = error
            else:
                self._data = _merge(self._data, schema, self._kept(user_input))
                if criterion != CRITERION_ENTITY:
                    self._data.pop(CONF_SECOND_ENTITY, None)
                return await self.async_step_extras()
        return self.async_show_form(step_id="second_criterion", data_schema=schema, errors=errors)

    async def async_step_schedule(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Where the schedule comes from, and optimal start / stop."""
        d = self._shown()
        entry = self._get_entry()
        house = {**entry.data, **entry.options}
        # The optimal stop needs the outdoor temperature (a sensor or weather).
        outdoor = bool(house.get(CONF_OUTDOOR_SENSOR) or house.get(CONF_WEATHER))
        fields: dict[Any, Any] = {
            _req(CONF_SCHEDULE_SOURCE, d, ROOM_DEFAULTS): _select(
                [SCHEDULE_INTERNAL, SCHEDULE_HELPER], "schedule_source"
            ),
            _req(CONF_OPTIMAL_START, d, ROOM_DEFAULTS): _bool(),
        }
        if outdoor:
            fields[_req(CONF_OPTIMAL_STOP, d, ROOM_DEFAULTS)] = _bool()
        schema = vol.Schema(fields)
        if user_input is not None:
            self._data = _merge(self._data, schema, self._kept(user_input))
            if not outdoor:
                self._data[CONF_OPTIMAL_STOP] = False
            if user_input[CONF_SCHEDULE_SOURCE] == SCHEDULE_HELPER:
                return await self.async_step_schedule_helper()
            return await self.async_step_schedule_internal()
        return self.async_show_form(step_id="schedule", data_schema=schema)

    async def async_step_schedule_internal(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """The schedule text."""
        d = {**self._data, **(user_input or {})}
        names = (
            list(PRESETS)
            + list((self._data.get(CONF_PRESET_NAMES) or {}).values())
            + list((self._data.get(CONF_PRESET_MAP) or {}).values())
        )
        schema = vol.Schema({_req(CONF_SCHEDULE, d, ROOM_DEFAULTS): _text(multiline=True)})
        errors: dict[str, str] = {}
        placeholders = {"error": ""}
        if user_input is not None:
            try:
                parse_schedule(user_input[CONF_SCHEDULE], names)
            except ScheduleError as err:
                errors[CONF_SCHEDULE] = "invalid_schedule"
                placeholders["error"] = str(err)
            if not errors:
                self._data = _merge(self._data, schema, self._kept(user_input))
                return await self.async_step_schedule_optimal()
        return self.async_show_form(
            step_id="schedule_internal",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_schedule_helper(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """A Schedule helper and the levels for on / off."""
        d = {**self._data, **(user_input or {})}
        schema = vol.Schema(
            {
                _opt(CONF_SCHEDULE_HELPER, d): _entity("schedule"),
                _req(CONF_HELPER_ON_PRESET, d, ROOM_DEFAULTS): _select(list(PRESETS), "preset"),
                _req(CONF_HELPER_OFF_PRESET, d, ROOM_DEFAULTS): _select(list(PRESETS), "preset"),
            }
        )
        errors: dict[str, str] = {}
        if user_input is not None:
            if not user_input.get(CONF_SCHEDULE_HELPER):
                errors[CONF_SCHEDULE_HELPER] = "helper_required"
            else:
                self._data = _merge(self._data, schema, self._kept(user_input))
                return await self.async_step_schedule_optimal()
        return self.async_show_form(step_id="schedule_helper", data_schema=schema, errors=errors)

    async def async_step_schedule_optimal(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Limits of optimal start / stop (only those turned on)."""
        d = self._shown()
        fields: dict[Any, Any] = {}
        if d.get(CONF_OPTIMAL_START):
            fields[_req(CONF_OPTIMAL_START_MAX, d, ROOM_DEFAULTS)] = _number(10, 1440, 5, "min")
        if d.get(CONF_OPTIMAL_STOP):
            fields[_req(CONF_OPTIMAL_STOP_MINUTES, d, ROOM_DEFAULTS)] = _number(5, 1440, 5, "min")
            # Generic Thermostat uses its cold tolerance; relays and thermostats
            # without hvac_action use the hysteresis.
            if (
                d[CONF_SOURCE] == SOURCE_CLIMATE
                and not self._on_off()
                and not _boost_on(d)
                and not _no_hvac_action(self.hass, d)
            ):
                fields[_req(CONF_STOP_TOLERANCE, d, ROOM_DEFAULTS)] = _number(0, 2, 0.1, "°C")
        schema = vol.Schema(fields)
        if not fields:
            return await self._after_schedule()
        if user_input is not None:
            self._data = _merge(self._data, schema, self._kept(user_input))
            return await self._after_schedule()
        return self.async_show_form(step_id="schedule_optimal", data_schema=schema)

    async def _after_schedule(self) -> SubentryFlowResult:
        """How the second device is used (only with one; after the schedule, so its
        optimal start is known), then the extras."""
        if as_list(self._data.get(CONF_SECOND_DEVICES)):
            return await self.async_step_second()
        return await self.async_step_extras()

    def _extras_shown(self) -> tuple[bool, bool, bool]:
        """What the extras ask: several thermostats, solar gain, valve exercise."""
        d = self._shown()
        valves = d[CONF_SOURCE] == SOURCE_CLIMATE and not self._on_off()
        # Solar gain needs the weather entity of the house (sunny or not).
        entry = self._get_entry()
        solar = bool({**entry.data, **entry.options}.get(CONF_WEATHER))
        # Several thermostats: a change made on one is for that one, or the whole room.
        several = (
            d[CONF_SOURCE] in (SOURCE_CLIMATE, SOURCE_GT) and len(as_list(d.get(CONF_CLIMATES))) > 1
        )
        return several, solar, valves

    def _optimal_shown(self) -> bool:
        """Whether the limits of optimal start / stop have a form (the current choices)."""
        d = self._shown()
        return bool(d.get(CONF_OPTIMAL_START) or d.get(CONF_OPTIMAL_STOP))

    async def async_step_extras(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """A change on one of several thermostats, solar gain and valve exercise (TRVs without on / off only)."""
        d = self._shown()
        several, solar, valves = self._extras_shown()
        fields: dict[Any, Any] = {}
        if several:
            fields[_req(CONF_DEVICE_CHANGE, d, ROOM_DEFAULTS)] = _select(
                [DEVICE_CHANGE_DEVICE, DEVICE_CHANGE_ROOM], "device_change"
            )
        if solar:
            fields[_req(CONF_SOLAR_OFFSET, d, ROOM_DEFAULTS)] = _number(-3, 0, 0.1, "°C")
        if valves:
            fields[_req(CONF_VALVE_EXERCISE, d, ROOM_DEFAULTS)] = _bool()
        schema = vol.Schema(fields)
        if not fields:
            user_input = {}
        if user_input is not None:
            self._data = _merge(self._data, schema, self._kept(user_input))
            if not several:
                self._data[CONF_DEVICE_CHANGE] = DEVICE_CHANGE_DEVICE
            if not solar:
                self._data[CONF_SOLAR_OFFSET] = 0.0
            if not valves:
                self._data[CONF_VALVE_EXERCISE] = False
            if self._data.get(CONF_VALVE_EXERCISE):
                return await self.async_step_extras_valves()
            return self._finish()
        return self.async_show_form(step_id="extras", data_schema=schema)

    async def async_step_extras_valves(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """When the valves are exercised."""
        d = self._shown()
        schema = vol.Schema(
            {
                _req(CONF_VALVE_DAY, d, ROOM_DEFAULTS): _select(list(WEEKDAYS), "weekday"),
                _req(CONF_VALVE_TIME, d, ROOM_DEFAULTS): selector.TimeSelector(),
            }
        )
        if user_input is not None:
            self._data = _merge(self._data, schema, self._kept(user_input))
            return self._finish()
        return self.async_show_form(step_id="extras_valves", data_schema=schema)

    def _finish(self) -> SubentryFlowResult:
        """Create or update the room with the collected values."""
        data = dict(self._data)
        title = str(data.pop(CONF_NAME, "Room")).strip() or "Room"
        if self._reconfigure:
            subentry = self._get_reconfigure_subentry()
            # Reconfigured (a TRV changed or set up again): the thermostats left
            # in auto are tried in heat again.
            house = getattr(self._get_entry(), "runtime_data", None)
            room = house.rooms.get(subentry.subentry_id) if house is not None else None
            if room is not None:
                room.forget_auto_returns()
            return self.async_update_and_abort(self._get_entry(), subentry, title=title, data=data)
        return self.async_create_entry(title=title, data=data)
