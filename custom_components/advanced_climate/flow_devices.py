"""The device forms shared by the rooms and the whole-house zone."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.helpers import entity_registry as er

from .const import (
    COMMAND_HVAC,
    COMMAND_PRESET,
    COMMAND_TEMPERATURE,
    CONF_BOILER_ENTITY,
    CONF_CIRCUITS,
    CONF_CLIMATES,
    CONF_COMMAND_MODE,
    CONF_HYSTERESIS,
    CONF_INERTIA_CONTROL,
    CONF_MIN_OFF,
    CONF_MIN_ON,
    CONF_OUTDOOR_SENSOR,
    CONF_SECOND_DEVICES,
    CONF_SECONDARY_SOURCE,
    CONF_SOURCE,
    CONF_SWITCHES,
    CONF_TEMP_SENSORS,
    CONF_TRV_BOOST,
    CONF_TRV_BOOST_TEMP,
    CONF_WEATHER,
    DOMAIN,
    GT_DOMAIN,
    ROOM_DEFAULTS,
    SOURCE_CLIMATE,
    SOURCE_GT,
    SOURCE_SWITCH,
)
from .flow_fields import _bool, _entity, _number, _opt, _req, _select, _tolerance_hot
from .util import (
    as_list,
)

# ---------------------------------------------------------------------------
# Shared room schemas (rooms and the whole-house zone)
# ---------------------------------------------------------------------------


def _devices_schema(d: dict[str, Any]) -> vol.Schema:
    """The devices of the chosen source (and the command for other thermostats)."""
    source = d[CONF_SOURCE]
    if source == SOURCE_GT:
        return vol.Schema(
            {
                vol.Required(CONF_CLIMATES, default=d.get(CONF_CLIMATES) or []): _entity(
                    "climate", multiple=True, integration=GT_DOMAIN
                )
            }
        )
    if source == SOURCE_CLIMATE:
        return vol.Schema(
            {
                vol.Required(CONF_CLIMATES, default=d.get(CONF_CLIMATES) or []): _entity(
                    "climate", multiple=True
                ),
                vol.Required(CONF_COMMAND_MODE, default=d[CONF_COMMAND_MODE]): _select(
                    [COMMAND_TEMPERATURE, COMMAND_PRESET, COMMAND_HVAC], "command_mode"
                ),
                vol.Required(CONF_TRV_BOOST, default=bool(d.get(CONF_TRV_BOOST, False))): _bool(),
            }
        )
    return vol.Schema(
        {
            vol.Required(CONF_SWITCHES, default=d.get(CONF_SWITCHES) or []): _entity(
                ["switch", "input_boolean"], multiple=True
            )
        }
    )


Skip = tuple[str | None, str | None]


def _gt_heaters(hass: Any) -> dict[str, str]:
    """Generic Thermostat climate entity -> its heater (from the GT entries)."""
    heaters: dict[str, str] = {}
    registry = er.async_get(hass)
    for gt_entry in hass.config_entries.async_entries(GT_DOMAIN):
        heater = {**gt_entry.data, **gt_entry.options}.get("heater")
        if heater:
            for item in er.async_entries_for_config_entry(registry, gt_entry.entry_id):
                if item.domain == "climate":
                    heaters[item.entity_id] = heater
    return heaters


def _entity_owners(hass: Any, skip: Skip = (None, None)) -> dict[str, tuple[str, str]]:
    """Who controls an entity already, in every house: entity -> (kind, where).

    Kinds: ``room`` (a thermostat or relay of a room), ``source`` (the heat
    source of a house), ``circuit`` (the relay of a heating circuit of a house),
    ``gt_heater`` (the relay of a Generic Thermostat used by a room). ``skip`` is (entry id, subentry id or "boiler") of what is being
    edited, so it does not count against itself.
    """
    heaters = _gt_heaters(hass)
    owners: dict[str, tuple[str, str]] = {}
    for entry in hass.config_entries.async_entries(DOMAIN):
        opts = {**entry.data, **entry.options}
        boiler = opts.get(CONF_BOILER_ENTITY)
        if boiler and skip != (entry.entry_id, "boiler"):
            owners[boiler] = ("source", entry.title)
            if secondary := opts.get(CONF_SECONDARY_SOURCE):
                owners[secondary] = ("source", entry.title)
        if skip != (entry.entry_id, "boiler"):
            for circuit in as_list(opts.get(CONF_CIRCUITS)):
                owners[circuit] = ("circuit", entry.title)
        for sub in entry.subentries.values():
            if skip == (entry.entry_id, sub.subentry_id):
                continue
            where = f"{entry.title} → {sub.title}"
            devices = [
                *(sub.data.get(CONF_CLIMATES) or []),
                *(sub.data.get(CONF_SWITCHES) or []),
                *(sub.data.get(CONF_SECOND_DEVICES) or []),
            ]
            for entity_id in devices:
                owners[entity_id] = ("room", where)
                if (heater := heaters.get(entity_id)) is not None:
                    owners.setdefault(heater, ("gt_heater", where))
    return owners


def _in_use_error(
    hass: Any, entities: list[str], skip: Skip, placeholders: dict[str, str]
) -> str | None:
    """Error key when one of ``entities`` is controlled somewhere else (fills placeholders)."""
    owners = _entity_owners(hass, skip)
    heaters = _gt_heaters(hass)
    # The relay of a chosen Generic Thermostat must not be commanded elsewhere either.
    checked = [*entities, *(heaters[e] for e in entities if e in heaters)]
    for entity_id in checked:
        if entity_id in owners:
            kind, where = owners[entity_id]
            placeholders.update({"entity": entity_id, "owner": where})
            return {
                "room": "entity_in_room",
                "source": "entity_is_source",
                "circuit": "entity_is_circuit",
            }.get(kind, "entity_is_gt_heater")
    return None


def _outdoor_error(hass: Any, sensors: list[str], placeholders: dict[str, str]) -> str | None:
    """Error key when a room temperature sensor is the outdoor sensor of a house."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        outdoor = {**entry.data, **entry.options}.get(CONF_OUTDOOR_SENSOR)
        if outdoor and outdoor in sensors:
            placeholders.update({"entity": outdoor, "owner": entry.title})
            return "room_sensor_is_outdoor"
    return None


def _outdoor_humidity_error(
    hass: Any, humidity: str | None, placeholders: dict[str, str]
) -> str | None:
    """Error key when the humidity sensor of a room is outdoors.

    It is outdoors when it belongs to the device of the weather entity of a
    house (a weather service measures only outdoors), or to the device of the
    outdoor sensor when that device has no other temperature sensor (an
    outdoor sensor). A gateway that also has indoor sensors has one more
    temperature sensor: its humidity sensors may be indoors and are accepted.
    """
    if not humidity:
        return None
    registry = er.async_get(hass)
    item = registry.async_get(humidity)
    device = item.device_id if item else None
    if device is None:
        return None

    def on_device(entity_id: str | None) -> bool:
        other = registry.async_get(entity_id) if entity_id else None
        return other is not None and other.device_id == device

    for entry in hass.config_entries.async_entries(DOMAIN):
        options = {**entry.data, **entry.options}
        outdoor = options.get(CONF_OUTDOOR_SENSOR)
        outdoors = on_device(options.get(CONF_WEATHER))
        if not outdoors and on_device(outdoor):
            outdoors = not any(
                e.entity_id != outdoor
                and e.domain == "sensor"
                and (e.device_class or e.original_device_class) == "temperature"
                for e in er.async_entries_for_device(registry, device)
            )
        if outdoors:
            placeholders.update({"entity": humidity, "owner": entry.title})
            return "humidity_sensor_is_outdoor"
    return None


def _room_sensor_owner(hass: Any, sensor: str) -> str | None:
    """The room (house → room) that uses ``sensor`` as a temperature sensor."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        for sub in entry.subentries.values():
            if sensor in (sub.data.get(CONF_TEMP_SENSORS) or []):
                return f"{entry.title} → {sub.title}"
    return None


def _devices_done(
    d: dict[str, Any], user_input: dict[str, Any], no_relay: bool = False
) -> dict[str, str]:
    """Store the devices of the source (the others are cleared); errors if none.

    ``no_relay``: a relay room may have none, its radiators following the heat
    source of the house (they heat whenever it runs).
    """
    source = d[CONF_SOURCE]
    key = CONF_SWITCHES if source == SOURCE_SWITCH else CONF_CLIMATES
    if not user_input.get(key) and not (no_relay and source == SOURCE_SWITCH):
        return {key: "no_devices"}
    boost = source == SOURCE_CLIMATE and bool(user_input.get(CONF_TRV_BOOST, False))
    if boost and user_input.get(CONF_COMMAND_MODE) != COMMAND_TEMPERATURE:
        return {CONF_TRV_BOOST: "boost_temperature_only"}
    other = CONF_CLIMATES if source == SOURCE_SWITCH else CONF_SWITCHES
    d[key] = list(user_input[key])
    d[other] = []
    if source == SOURCE_CLIMATE:
        d[CONF_COMMAND_MODE] = user_input[CONF_COMMAND_MODE]
        d[CONF_TRV_BOOST] = boost
    return {}


def _is_on_off(d: dict[str, Any]) -> bool:
    """Relays, or thermostats switched on and off by the integration."""
    return d[CONF_SOURCE] == SOURCE_SWITCH or (
        d[CONF_SOURCE] == SOURCE_CLIMATE and d.get(CONF_COMMAND_MODE) == COMMAND_HVAC
    )


def _on_off_schema(d: dict[str, Any], with_sensors: bool) -> vol.Schema:
    """Relay control: hysteresis and minimum on / off times (and sensors when needed)."""
    fields: dict[Any, Any] = {}
    if with_sensors:
        fields[_req(CONF_TEMP_SENSORS, d, ROOM_DEFAULTS)] = _entity(
            "sensor", multiple=True, device_class="temperature"
        )
    fields[_req(CONF_HYSTERESIS, d, ROOM_DEFAULTS)] = _number(0.1, 3, 0.1, "°C")
    fields[_tolerance_hot(d, ROOM_DEFAULTS)] = _number(0, 3, 0.1, "°C")
    fields[_req(CONF_MIN_ON, d, ROOM_DEFAULTS)] = _number(0, 60, 1, "min")
    fields[_req(CONF_MIN_OFF, d, ROOM_DEFAULTS)] = _number(0, 60, 1, "min")
    fields[_req(CONF_INERTIA_CONTROL, d, ROOM_DEFAULTS)] = _bool()
    return vol.Schema(fields)


def _no_hvac_action(hass: Any, d: dict[str, Any]) -> bool:
    """A chosen thermostat may not report whether it heats (no hvac_action).

    Also True when a thermostat is unavailable now: it cannot be checked, so the
    hysteresis is asked for instead of assumed.
    """
    for entity_id in d.get(CONF_CLIMATES) or []:
        state = hass.states.get(entity_id)
        if (
            state is None
            or state.state in ("unknown", "unavailable")
            or "hvac_action" not in state.attributes
        ):
            return True
    return False


def _thermostat_schema(d: dict[str, Any], hass: Any) -> vol.Schema:
    """The hysteresis, for thermostats that may not report hvac_action (else nothing)."""
    fields: dict[Any, Any] = {}
    # Without hvac_action the heat demand is decided with the hysteresis.
    if _no_hvac_action(hass, d):
        fields[_req(CONF_HYSTERESIS, d, ROOM_DEFAULTS)] = _number(0.1, 3, 0.1, "°C")
        fields[_tolerance_hot(d, ROOM_DEFAULTS)] = _number(0, 3, 0.1, "°C")
    return vol.Schema(fields)


def _boost_possible(d: dict[str, Any]) -> bool:
    """The TRV boost exists for thermostats commanded with a temperature."""
    return d[CONF_SOURCE] == SOURCE_CLIMATE and d.get(CONF_COMMAND_MODE) == COMMAND_TEMPERATURE


def _boost_on(d: dict[str, Any]) -> bool:
    """The TRV boost is chosen."""
    return _boost_possible(d) and bool(d.get(CONF_TRV_BOOST, False))


def _boost_schema(d: dict[str, Any], low: float, high: float, with_sensors: bool) -> vol.Schema:
    """The boost temperature (empty = maximum of the house), the hysteresis and the sensors.

    ``d`` holds the values as the form shows them; ``low`` / ``high`` (°C) are the
    frost protection and the maximum of the house.
    """
    fields: dict[Any, Any] = {}
    if with_sensors:
        fields[_req(CONF_TEMP_SENSORS, d, ROOM_DEFAULTS)] = _entity(
            "sensor", multiple=True, device_class="temperature"
        )
    fields[_opt(CONF_TRV_BOOST_TEMP, d)] = _number(low, high, 0.5, "°C")
    fields[_req(CONF_HYSTERESIS, d, ROOM_DEFAULTS)] = _number(0.1, 3, 0.1, "°C")
    fields[_tolerance_hot(d, ROOM_DEFAULTS)] = _number(0, 3, 0.1, "°C")
    fields[_req(CONF_INERTIA_CONTROL, d, ROOM_DEFAULTS)] = _bool()
    return vol.Schema(fields)
