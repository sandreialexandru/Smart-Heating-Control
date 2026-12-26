"""A second device of a room: used instead of its heating by a condition, or as a help.

Setups of different homes: TRVs on a boiler with an A/C used on solar surplus,
an electric heater on a smart plug helping an underfloor (relay) room, plain
radiators, a Generic Thermostat-less relay room; the rules above (window,
pause, modes, manual changes), a device turned off or set by hand, a device
that cannot go low enough, the select, a restart and the forms.
"""

from __future__ import annotations

from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import Context, HomeAssistant, ServiceCall
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.advanced_climate.const import DOMAIN, SUBENTRY_ROOM
from tests.ha.test_ha_devices import _room, _tick, _unload

AC = {
    "hvac_modes": ["off", "heat", "cool", "auto", "dry", "fan_only"],
    "min_temp": 16,
    "max_temp": 30,
    "target_temp_step": 0.5,
}
TRV = {"hvac_modes": ["heat", "off"], "min_temp": 5, "max_temp": 30}


class Climates:
    """Thermostats that take the commands sent to them (with the context of the call)."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.calls: list[tuple[str, str, Any]] = []
        hass.services.async_register("climate", "set_hvac_mode", self._mode)
        hass.services.async_register("climate", "set_temperature", self._temp)
        hass.services.async_register("climate", "set_preset_mode", self._ignore)

    def _set(self, entity_id: str, context: Context | None, **changes: Any) -> None:
        state = self.hass.states.get(entity_id)
        attrs = dict(state.attributes)
        value = changes.pop("state", state.state)
        attrs.update(changes)
        self.hass.states.async_set(entity_id, value, attrs, context=context)

    async def _mode(self, call: ServiceCall) -> None:
        for entity_id in _ids(call):
            self.calls.append((entity_id, "mode", call.data["hvac_mode"]))
            self._set(entity_id, call.context, state=call.data["hvac_mode"])

    async def _temp(self, call: ServiceCall) -> None:
        for entity_id in _ids(call):
            self.calls.append((entity_id, "temperature", call.data["temperature"]))
            self._set(entity_id, call.context, temperature=call.data["temperature"])

    async def _ignore(self, call: ServiceCall) -> None:
        return None

    def by_hand(self, entity_id: str, **changes: Any) -> None:
        """A person changes the device (a context of its own)."""
        self._set(entity_id, Context(), **changes)


def _ids(call: ServiceCall) -> list[str]:
    ids = call.data["entity_id"]
    return [ids] if isinstance(ids, str) else list(ids)


def _state(hass: HomeAssistant, entity_id: str) -> Any:
    return hass.states.get(entity_id)


def _temp(hass: HomeAssistant, entity_id: str) -> float | None:
    return _state(hass, entity_id).attributes.get("temperature")


async def _home(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    rooms: list[tuple[str, dict[str, Any]]],
    **options: Any,
) -> tuple[MockConfigEntry, Climates]:
    """A house on Monday 12:00 local time, someone home: the schedule asks home (21 °C)."""
    await hass.config.async_set_time_zone("Europe/Bucharest")
    freezer.move_to("2026-10-12 09:00:00+00:00")
    climates = Climates(hass)
    assert await async_setup_component(
        hass,
        "input_boolean",
        {"input_boolean": {"boiler": {}, "floor": {}, "heater": {}, "surplus": {}}},
    )
    hass.states.async_set("person.ana", "home")
    hass.states.async_set("sensor.pv", "0", {"unit_of_measurement": "W"})
    hass.states.async_set("sensor.room", "18.0", {"unit_of_measurement": "°C"})
    hass.states.async_set("sensor.outdoor", "8.0", {"unit_of_measurement": "°C"})
    hass.states.async_set(
        "climate.trv", "heat", {**TRV, "temperature": 21, "current_temperature": 18}
    )
    hass.states.async_set("climate.ac", "off", {**AC, "temperature": 22, "current_temperature": 18})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={
            "persons": ["person.ana"],
            "nearby_zones": [],
            "boiler_entity": "input_boolean.boiler",
            "boiler_min_on": 0,
            "boiler_min_off": 0,
            "pv_sensor": "sensor.pv",
            "outdoor_sensor": "sensor.outdoor",
            "verify_commands": False,
            **options,
        },
        subentries_data=[
            {"data": data, "subentry_type": SUBENTRY_ROOM, "title": title, "unique_id": None}
            for title, data in rooms
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    return entry, climates


def _trv_room(**second: Any) -> dict[str, Any]:
    """TRVs on the boiler, the room sensor, an A/C used instead on solar surplus."""
    return {
        "source": "climate",
        "climates": ["climate.trv"],
        "command_mode": "temperature",
        "temperature_sensors": ["sensor.room"],
        "second_devices": ["climate.ac"],
        "second_instead": True,
        "second_command": "temperature",
        "second_criterion": "pv_surplus",
        "second_pv_threshold": 1000,
        "second_switch_minutes": 0,
        "second_offset": 2.0,
        **second,
    }


async def _surplus(hass: HomeAssistant, freezer: FrozenDateTimeFactory, watts: float) -> None:
    hass.states.async_set("sensor.pv", str(watts), {"unit_of_measurement": "W"})
    await _tick(hass, freezer, 5)


# ---------------------------------------------------------------------------
# Instead of the room's heating
# ---------------------------------------------------------------------------
async def test_solar_surplus_hands_the_room_to_the_ac_and_back(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """With surplus the A/C heats to 21 + 2 and the TRV steps back (the boiler is
    not asked); without it the A/C is turned off and the TRV takes over."""
    entry, _ = await _home(hass, freezer, [("Living", _trv_room())])
    room = _room(entry, "Living")
    # No surplus: the TRV heats, the A/C stays off.
    assert _state(hass, "climate.ac").state == "off"
    assert _temp(hass, "climate.trv") == 21
    assert room.second_plan.use is None

    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").state == "heat"
    assert _temp(hass, "climate.ac") == 23
    assert _temp(hass, "climate.trv") == 7  # frost protection: stepped back
    assert room.second_in_use
    assert not room.heat_demand
    assert room.target_temperature == 23
    info = hass.states.get("sensor.living_decision").attributes["second_device"]
    assert info["use"] == "instead" and info["why"] == "criterion"

    await _surplus(hass, freezer, 200)
    assert _state(hass, "climate.ac").state == "off"
    assert _temp(hass, "climate.trv") == 21
    assert not room.second_in_use
    await _unload(hass, entry)


async def test_the_switching_time_waits_for_the_condition_to_hold(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, _ = await _home(hass, freezer, [("Living", _trv_room(second_switch_minutes=15))])
    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").state == "off"
    await _tick(hass, freezer, 15 * 60)
    assert _state(hass, "climate.ac").state == "heat"
    await _unload(hass, entry)


async def test_the_extra_degrees_replace_the_surplus_adjustment_of_the_house(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The house adds 0.5 with surplus (its PV adjustment): the A/C gets 21 + 2, not 21 + 2.5."""
    entry, _ = await _home(hass, freezer, [("Living", _trv_room())], pv_offset=0.5)
    await _surplus(hass, freezer, 1500)
    assert _temp(hass, "climate.ac") == 23
    await _unload(hass, entry)


async def test_window_pause_and_mode_off_stop_the_ac(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    room = _trv_room(window_sensors=["input_boolean.floor"], window_open_delay=0)
    entry, climates = await _home(hass, freezer, [("Living", room)])
    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").state == "heat"
    # A window: the A/C goes off, the TRV keeps frost protection.
    await hass.services.async_call("input_boolean", "turn_on", {"entity_id": "input_boolean.floor"})
    await _tick(hass, freezer, 5)
    assert _state(hass, "climate.ac").state == "off"
    await hass.services.async_call(
        "input_boolean", "turn_off", {"entity_id": "input_boolean.floor"}
    )
    await _tick(hass, freezer, 60)
    assert _state(hass, "climate.ac").state == "heat"
    # A pause: nothing is sent at all, also to the A/C.
    house = entry.runtime_data
    await house.async_set_pause(True)
    climates.calls.clear()
    await _surplus(hass, freezer, 0)
    await _tick(hass, freezer, 600)
    assert not [c for c in climates.calls if c[0] == "climate.ac"]
    await house.async_set_pause(False)
    await _tick(hass, freezer, 5)
    assert _state(hass, "climate.ac").state == "off"
    # Mode Off: the A/C stays off even with surplus.
    await house.async_set_mode("off")
    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").state == "off"
    await _unload(hass, entry)


async def test_a_manual_change_on_the_trv_is_heated_by_the_trv(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The TRV set by hand while the A/C heats: the room's own device takes it, the A/C goes off."""
    entry, climates = await _home(hass, freezer, [("Living", _trv_room())])
    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").state == "heat"
    climates.by_hand("climate.trv", temperature=24)
    await _tick(hass, freezer, 5)
    room = _room(entry, "Living")
    assert room.override is not None
    assert _state(hass, "climate.ac").state == "off"
    assert _temp(hass, "climate.trv") == 24
    await _unload(hass, entry)


async def test_a_temperature_set_on_the_ac_is_a_manual_change_of_the_room(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, climates = await _home(hass, freezer, [("Living", _trv_room())])
    await _surplus(hass, freezer, 1500)
    climates.by_hand("climate.ac", temperature=25)
    await _tick(hass, freezer, 5)
    room = _room(entry, "Living")
    assert room.override is not None
    assert room.override.get("source_device") == "climate.ac"
    assert _state(hass, "climate.ac").state == "heat"
    assert _temp(hass, "climate.ac") == 25
    assert _temp(hass, "climate.trv") == 7  # still stepped back
    await _unload(hass, entry)


async def test_the_ac_turned_off_by_hand_hands_the_room_back_until_the_next_time(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, climates = await _home(hass, freezer, [("Living", _trv_room())])
    await _surplus(hass, freezer, 1500)
    await _tick(hass, freezer, 90)  # shown on for a minute: an off now is a person's
    climates.by_hand("climate.ac", state="off")
    await _tick(hass, freezer, 5)
    room = _room(entry, "Living")
    assert _state(hass, "climate.ac").state == "off"
    # The TRV heats again, with the surplus adjustment of the house (+0.5 by default).
    assert _temp(hass, "climate.trv") == 21.5
    assert room.second_plan.fallback == "off_by_hand"
    # Not turned on again while the surplus lasts.
    await _tick(hass, freezer, 600)
    assert _state(hass, "climate.ac").state == "off"
    # The surplus ends and comes back: used again.
    await _surplus(hass, freezer, 0)
    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").state == "heat"
    await _unload(hass, entry)


async def test_an_unavailable_ac_leaves_the_room_to_its_trv(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, _ = await _home(hass, freezer, [("Living", _trv_room())])
    hass.states.async_set("climate.ac", "unavailable", {})
    await _surplus(hass, freezer, 1500)
    assert _temp(hass, "climate.trv") == 21.5  # 21 + the surplus adjustment of the house
    assert _room(entry, "Living").second_plan.fallback == "unavailable"
    await _unload(hass, entry)


async def test_an_ac_that_cannot_go_as_low_as_away_is_not_used(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Away (12 °C) is below the A/C's 16: the TRV keeps away, the A/C stays off."""
    entry, _ = await _home(hass, freezer, [("Living", _trv_room())])
    await entry.runtime_data.async_set_mode("away")
    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").state == "off"
    assert _temp(hass, "climate.trv") == 12.5  # away 12 + the surplus adjustment of the house
    assert _room(entry, "Living").second_plan.fallback == "below_minimum"
    await _unload(hass, entry)


async def test_the_select_forces_either_heating(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, _ = await _home(hass, freezer, [("Living", _trv_room())])
    select = "select.living_second_device"
    assert hass.states.get(select).state == "auto"
    await hass.services.async_call(
        "select", "select_option", {"entity_id": select, "option": "secondary"}, blocking=True
    )
    await _tick(hass, freezer, 5)
    assert _state(hass, "climate.ac").state == "heat"  # no surplus, chosen by hand
    await hass.services.async_call(
        "select", "select_option", {"entity_id": select, "option": "primary"}, blocking=True
    )
    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").state == "off"
    await _unload(hass, entry)


async def test_the_ac_turned_on_by_hand_is_another_device_heating(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Not used by SHC (no surplus) and turned on by a person: the TRV steps back and
    SHC does not turn it off."""
    entry, climates = await _home(hass, freezer, [("Living", _trv_room())])
    climates.by_hand("climate.ac", state="heat", hvac_action="heating")
    await _tick(hass, freezer, 5)
    assert hass.states.get("sensor.living_decision").state == "other_heat"
    assert _temp(hass, "climate.trv") == 7
    await _tick(hass, freezer, 600)
    assert _state(hass, "climate.ac").state == "heat"
    await _unload(hass, entry)


async def test_the_ac_in_cool_by_hand_is_left_alone(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, climates = await _home(hass, freezer, [("Living", _trv_room())])
    climates.by_hand("climate.ac", state="cool")
    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").state == "cool"
    assert _temp(hass, "climate.trv") == 21.5  # 21 + the surplus adjustment of the house
    assert _room(entry, "Living").second_plan.fallback == "cooling"
    await _unload(hass, entry)


async def test_after_a_restart_the_ac_turned_on_by_shc_is_turned_off(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, _ = await _home(hass, freezer, [("Living", _trv_room())])
    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").state == "heat"
    hass.states.async_set("sensor.pv", "0", {"unit_of_measurement": "W"})
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 30)
    assert _state(hass, "climate.ac").state == "off"
    await _unload(hass, entry)


async def test_the_heating_time_of_the_second_device_is_counted(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, climates = await _home(hass, freezer, [("Living", _trv_room())])
    await _surplus(hass, freezer, 1500)
    climates.by_hand("climate.ac", hvac_action="heating")
    for _ in range(6):
        await _tick(hass, freezer, 600)
    hours = float(hass.states.get("sensor.living_heating_time_of_the_second_device").state)
    assert 0.9 < hours < 1.1
    await _unload(hass, entry)


async def test_on_off_by_the_room_sensor(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Commanded on / off: on at full power below the target, off above it."""
    entry, _ = await _home(
        hass, freezer, [("Living", _trv_room(second_command="hvac_mode", second_offset=0))]
    )
    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").state == "heat"
    # 2 degrees above the room's 21, so it heats; not the maximum of the house (25):
    # left on when Home Assistant stops, it does not heat that far.
    assert _temp(hass, "climate.ac") == 23
    hass.states.async_set("sensor.room", "23.5", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    assert _state(hass, "climate.ac").state == "off"
    assert _room(entry, "Living").second_in_use  # still the A/C's, the TRV stays back
    assert _temp(hass, "climate.trv") == 7
    await _unload(hass, entry)


async def test_the_room_with_the_ac_is_never_kept_open(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, _ = await _home(hass, freezer, [("Living", _trv_room())], keep_last_open=True)
    await _surplus(hass, freezer, 1500)
    await _tick(hass, freezer, 600)
    assert entry.runtime_data.keep_open_room is None
    assert not _room(entry, "Living").can_keep_open
    await _unload(hass, entry)


async def test_a_change_from_the_card_goes_to_the_ac(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Set for a while from the card (or a service) while the A/C heats: the A/C gets it."""
    entry, _ = await _home(hass, freezer, [("Living", _trv_room())])
    await _surplus(hass, freezer, 1500)
    await hass.services.async_call(
        DOMAIN,
        "set_override",
        {"room": "Living", "temperature": 24, "duration_hours": 1},
        blocking=True,
    )
    await _tick(hass, freezer, 5)
    assert _temp(hass, "climate.ac") == 24  # a manual temperature: no extra degrees
    assert _temp(hass, "climate.trv") == 7
    await _unload(hass, entry)


async def test_frost_protection_stays_with_the_trv(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The A/C does not heat (a fault) and the room falls below frost protection:
    the TRV opens and the boiler starts for it, as always."""
    entry, _ = await _home(hass, freezer, [("Living", _trv_room())])
    await _surplus(hass, freezer, 1500)
    hass.states.async_set("sensor.room", "5.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    room = _room(entry, "Living")
    assert room.second_in_use
    assert _temp(hass, "climate.trv") == 25  # opened by the room sensor (frost)
    assert room.heat_demand
    assert room.frost_demand
    assert _state(hass, "input_boolean.boiler").state == "on"
    await _unload(hass, entry)


async def test_a_relay_room_with_a_heater_used_instead(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Valves on relays, a boiler; an infrared panel on a plug used instead on an entity."""
    room = {
        "source": "switch",
        "switches": ["input_boolean.floor"],
        "temperature_sensors": ["sensor.room"],
        "min_on_minutes": 0,
        "min_off_minutes": 0,
        "second_devices": ["input_boolean.heater"],
        "second_instead": True,
        "second_criterion": "entity",
        "second_criterion_entity": "input_boolean.surplus",
        "second_switch_minutes": 0,
    }
    entry, _ = await _home(hass, freezer, [("Office", room)])
    assert _state(hass, "input_boolean.floor").state == "on"
    assert _state(hass, "input_boolean.boiler").state == "on"
    await hass.services.async_call(
        "input_boolean", "turn_on", {"entity_id": "input_boolean.surplus"}
    )
    await _tick(hass, freezer, 5)
    assert _state(hass, "input_boolean.heater").state == "on"
    assert _state(hass, "input_boolean.floor").state == "off"
    assert _state(hass, "input_boolean.boiler").state == "off"
    # Warm: the panel is turned off by the room sensor, the valve stays closed.
    hass.states.async_set("sensor.room", "21.5", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    assert _state(hass, "input_boolean.heater").state == "off"
    assert _state(hass, "input_boolean.floor").state == "off"
    await _unload(hass, entry)


# ---------------------------------------------------------------------------
# As a help
# ---------------------------------------------------------------------------
def _floor_room(**second: Any) -> dict[str, Any]:
    """Underfloor heating on a relay, an electric heater on a plug as a help."""
    return {
        "source": "switch",
        "switches": ["input_boolean.floor"],
        "temperature_sensors": ["sensor.room"],
        "use_house_source": False,
        "min_on_minutes": 0,
        "min_off_minutes": 0,
        "second_devices": ["input_boolean.heater"],
        "second_help": True,
        "second_help_below": 1.0,
        **second,
    }


async def test_the_heater_helps_far_below_the_target_and_stops_near_it(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, _ = await _home(hass, freezer, [("Office", _floor_room())])
    # 18 °C, target 21: 3 below, the heater helps the floor.
    assert _state(hass, "input_boolean.heater").state == "on"
    assert _state(hass, "input_boolean.floor").state == "on"
    assert _room(entry, "Office").second_plan.use == "help"
    # 20.5: still below 21 - 0.3 (the hysteresis, smaller than half of 1).
    hass.states.async_set("sensor.room", "20.5", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    assert _state(hass, "input_boolean.heater").state == "on"
    # 20.8: close to the target, the heater stops; the floor goes on.
    hass.states.async_set("sensor.room", "20.8", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    assert _state(hass, "input_boolean.heater").state == "off"
    assert _state(hass, "input_boolean.floor").state == "on"
    # 20.3 is inside the band of the help: not started again before 20.0.
    hass.states.async_set("sensor.room", "20.3", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    assert _state(hass, "input_boolean.heater").state == "off"
    await _unload(hass, entry)


async def test_the_help_waits_for_its_condition(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    room = _floor_room(
        second_help_criterion=True,
        second_criterion="entity",
        second_criterion_entity="input_boolean.surplus",
        second_switch_minutes=0,
    )
    entry, _ = await _home(hass, freezer, [("Office", room)])
    assert _state(hass, "input_boolean.heater").state == "off"
    await hass.services.async_call(
        "input_boolean", "turn_on", {"entity_id": "input_boolean.surplus"}
    )
    await _tick(hass, freezer, 5)
    assert _state(hass, "input_boolean.heater").state == "on"
    await _unload(hass, entry)


async def test_plain_radiators_are_never_replaced(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Radiators without valves heat whenever the boiler runs: a saved Instead does nothing."""
    room = {
        "source": "switch",
        "switches": [],
        "temperature_sensors": ["sensor.room"],
        "second_devices": ["climate.ac"],
        "second_instead": True,
        "second_criterion": "pv_surplus",
        "second_pv_threshold": 1000,
        "second_switch_minutes": 0,
    }
    entry, _ = await _home(hass, freezer, [("Hall", room)])
    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").state == "off"
    assert not _room(entry, "Hall").second_instead_on
    assert hass.states.get("select.hall_second_device") is None
    await _unload(hass, entry)


async def test_rooms_without_a_second_device_have_nothing_new(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    room = {
        "source": "climate",
        "climates": ["climate.trv"],
        "command_mode": "temperature",
    }
    entry, _ = await _home(hass, freezer, [("Bedroom", room)])
    assert hass.states.get("select.bedroom_second_device") is None
    assert hass.states.get("sensor.bedroom_heating_time_of_the_second_device") is None
    assert hass.states.get("sensor.bedroom_decision").attributes["second_device"] is None
    await _unload(hass, entry)


# ---------------------------------------------------------------------------
# The forms: what does not apply does not appear
# ---------------------------------------------------------------------------
def _keys(result: dict) -> set[str]:
    return {str(k) for k in result["data_schema"].schema}


async def _form_house(hass: HomeAssistant, **options: Any) -> MockConfigEntry:
    hass.states.async_set("climate.ac", "off", AC)
    hass.states.async_set("climate.trv", "heat", TRV)
    hass.states.async_set("climate.other_trv", "heat", TRV)
    hass.states.async_set("switch.heater", "off")
    hass.states.async_set("sensor.room", "20", {"unit_of_measurement": "°C"})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={"persons": [], "nearby_zones": [], **options},
    )
    entry.add_to_hass(hass)
    return entry


async def _to_windows(hass: HomeAssistant, entry: MockConfigEntry, devices: dict) -> Any:
    flow = hass.config_entries.subentries
    result = await flow.async_init((entry.entry_id, SUBENTRY_ROOM), context={"source": SOURCE_USER})
    result = await flow.async_configure(
        result["flow_id"], {"name": "Living", "source": devices.pop("source")}
    )
    for _ in range(12):
        step = result["step_id"]
        if step == "windows":
            return result
        answers = {
            "devices": devices,
            "sensors": {"temperature_sensors": ["sensor.room"]},
        }.get(step, {})
        result = await flow.async_configure(result["flow_id"], answers)
    raise AssertionError(result)


async def _to(hass: HomeAssistant, result: Any, step: str, answers: dict[str, dict]) -> Any:
    flow = hass.config_entries.subentries
    for _ in range(12):
        if result.get("step_id") == step:
            return result
        result = await flow.async_configure(result["flow_id"], answers.get(result["step_id"], {}))
    raise AssertionError(result)


async def test_without_a_second_device_the_forms_are_as_before(hass: HomeAssistant) -> None:
    entry = await _form_house(hass)
    result = await _to_windows(
        hass,
        entry,
        {"source": "climate", "climates": ["climate.trv"], "command_mode": "temperature"},
    )
    assert "second_devices" in _keys(result)
    flow = hass.config_entries.subentries
    result = await flow.async_configure(result["flow_id"], {})
    assert result["step_id"] == "schedule"
    seen = []
    while result["type"] is FlowResultType.FORM:
        seen.append(result["step_id"])
        result = await flow.async_configure(result["flow_id"], {})
    assert not [s for s in seen if s.startswith("second")]
    data = next(iter(entry.subentries.values())).data
    assert not [k for k in data if k.startswith("second")]


async def test_the_forms_of_an_ac_used_instead(hass: HomeAssistant) -> None:
    entry = await _form_house(hass, pv_sensor="sensor.pv", outdoor_sensor="sensor.outdoor")
    result = await _to_windows(
        hass,
        entry,
        {"source": "climate", "climates": ["climate.trv"], "command_mode": "temperature"},
    )
    flow = hass.config_entries.subentries
    result = await flow.async_configure(result["flow_id"], {"second_devices": ["climate.ac"]})
    # After the schedule (its optimal start is known), before the extras.
    result = await _to(hass, result, "second", {"schedule": {"optimal_start": False}})
    assert _keys(result) == {"second_instead", "second_help"}
    result = await flow.async_configure(result["flow_id"], {})
    assert result["errors"] == {"base": "second_use_needed"}
    result = await flow.async_configure(result["flow_id"], {"second_instead": True})
    assert result["step_id"] == "second_details"
    # A thermostat: its command; Instead: its condition, time and degrees; no help fields.
    assert _keys(result) == {
        "second_command",
        "second_criterion",
        "second_switch_minutes",
        "second_offset",
    }
    # Only the conditions the house can tell: no cheap power without a price sensor.
    criteria = result["data_schema"].schema
    field = next(v for k, v in criteria.items() if str(k) == "second_criterion")
    assert field.config["options"] == ["pv_surplus", "mild", "cold", "entity"]
    result = await flow.async_configure(
        result["flow_id"], {"second_criterion": "mild", "second_offset": 1.5}
    )
    assert result["step_id"] == "second_criterion"
    assert _keys(result) == {"second_outdoor"}
    result = await flow.async_configure(result["flow_id"], {"second_outdoor": 3})
    while result["type"] is FlowResultType.FORM:
        result = await flow.async_configure(result["flow_id"], {})
    data = next(iter(entry.subentries.values())).data
    assert data["second_devices"] == ["climate.ac"]
    assert data["second_criterion"] == "mild"
    assert data["second_outdoor"] == 3
    assert data["second_offset"] == 1.5


async def test_the_forms_of_a_heater_as_a_help(hass: HomeAssistant) -> None:
    """A relay: no command field; the help with its optimal start only when the
    room has an optimal start; the help condition only without Instead."""
    entry = await _form_house(hass)
    result = await _to_windows(
        hass,
        entry,
        {"source": "climate", "climates": ["climate.trv"], "command_mode": "temperature"},
    )
    flow = hass.config_entries.subentries
    result = await flow.async_configure(result["flow_id"], {"second_devices": ["switch.heater"]})
    result = await _to(hass, result, "second", {"schedule": {"optimal_start": True}})
    result = await flow.async_configure(result["flow_id"], {"second_help": True})
    assert _keys(result) == {
        "second_help_below",
        "second_help_optimal_start",
        "second_help_criterion",
    }
    result = await flow.async_configure(result["flow_id"], {"second_help_criterion": True})
    assert result["step_id"] == "second_help_criterion"
    field = next(v for k, v in result["data_schema"].schema.items() if str(k) == "second_criterion")
    # A house without PV, price or outdoor sensor: only an entity of one's own.
    assert field.config["options"] == ["entity"]
    result = await flow.async_configure(result["flow_id"], {})
    assert result["step_id"] == "second_criterion"
    assert _keys(result) == {"second_criterion_entity"}


async def test_without_optimal_start_no_help_during_it(hass: HomeAssistant) -> None:
    entry = await _form_house(hass)
    result = await _to_windows(
        hass,
        entry,
        {"source": "climate", "climates": ["climate.trv"], "command_mode": "temperature"},
    )
    flow = hass.config_entries.subentries
    result = await flow.async_configure(result["flow_id"], {"second_devices": ["switch.heater"]})
    result = await _to(hass, result, "second", {"schedule": {"optimal_start": False}})
    result = await flow.async_configure(result["flow_id"], {"second_help": True})
    assert _keys(result) == {"second_help_below", "second_help_criterion"}


async def test_plain_radiators_offer_only_the_help(hass: HomeAssistant) -> None:
    entry = await _form_house(hass, boiler_entity="switch.boiler")
    hass.states.async_set("switch.boiler", "off")
    result = await _to_windows(hass, entry, {"source": "switch", "use_house_source": True})
    flow = hass.config_entries.subentries
    result = await flow.async_configure(result["flow_id"], {"second_devices": ["climate.ac"]})
    result = await _to(hass, result, "second", {})
    assert _keys(result) == {"second_help"}


async def test_the_second_device_is_checked(hass: HomeAssistant) -> None:
    """Not one of its own devices, not among the other heat, not used by another room,
    and a relay needs a room temperature."""
    entry = await _form_house(hass)
    hass.config_entries.async_add_subentry(
        entry,
        _subentry(
            "Bedroom",
            {
                "source": "climate",
                "climates": ["climate.other_trv"],
                "second_devices": ["switch.heater"],
            },
        ),
    )
    result = await _to_windows(
        hass,
        entry,
        {"source": "climate", "climates": ["climate.trv"], "command_mode": "temperature"},
    )
    flow = hass.config_entries.subentries
    result = await flow.async_configure(result["flow_id"], {"second_devices": ["climate.trv"]})
    assert result["errors"] == {"second_devices": "second_own_device"}
    result = await flow.async_configure(
        result["flow_id"], {"second_devices": ["climate.ac"], "other_heat": ["climate.ac"]}
    )
    assert result["errors"] == {"second_devices": "second_other_heat"}
    result = await flow.async_configure(result["flow_id"], {"second_devices": ["switch.heater"]})
    assert result["errors"] == {"second_devices": "entity_in_room"}
    hass.states.async_set("climate.auto_only", "auto", {"hvac_modes": ["off", "auto", "heat_cool"]})
    result = await flow.async_configure(
        result["flow_id"], {"second_devices": ["climate.auto_only"]}
    )
    assert result["errors"] == {"second_devices": "second_no_heat"}
    assert result["description_placeholders"]["entity"] == "climate.auto_only"
    result = await flow.async_configure(result["flow_id"], {"second_devices": ["climate.ac"]})
    assert result["step_id"] != "windows"


async def test_a_relay_needs_a_room_temperature(hass: HomeAssistant) -> None:
    entry = await _form_house(hass)
    flow = hass.config_entries.subentries
    result = await flow.async_init((entry.entry_id, SUBENTRY_ROOM), context={"source": SOURCE_USER})
    result = await flow.async_configure(result["flow_id"], {"name": "Living", "source": "climate"})
    result = await _to(
        hass,
        result,
        "windows",
        {"devices": {"climates": ["climate.trv"], "command_mode": "temperature"}},
    )
    result = await flow.async_configure(result["flow_id"], {"second_devices": ["switch.heater"]})
    assert result["errors"] == {"second_devices": "second_needs_sensor"}


def _subentry(title: str, data: dict) -> Any:
    from homeassistant.config_entries import ConfigSubentry

    return ConfigSubentry(data=data, subentry_type=SUBENTRY_ROOM, title=title, unique_id=None)


# ---------------------------------------------------------------------------
# Other homes: a Generic Thermostat room, the whole-house zone
# ---------------------------------------------------------------------------
async def test_a_generic_thermostat_room_with_an_ac_used_instead(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The Generic Thermostat steps back while the A/C heats at the level of the room."""
    from tests.ha.test_ha_devices import GT_OPTIONS, _gt

    gt = _gt(hass, GT_OPTIONS)
    data = {
        "source": "generic_thermostat",
        "climates": [gt],
        "second_devices": ["climate.ac"],
        "second_instead": True,
        "second_command": "temperature",
        "second_criterion": "pv_surplus",
        "second_pv_threshold": 1000,
        "second_switch_minutes": 0,
    }
    entry, climates = await _home(hass, freezer, [("Living", data)])
    room = _room(entry, "Living")
    assert _state(hass, "climate.ac").state == "off"
    assert room.target_temperature == 21.5  # the home level of the GT

    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").state == "heat"
    assert _temp(hass, "climate.ac") == 21.5  # the home level of the GT, no degrees added
    assert room.second_in_use
    # The GT steps back to its minimum (frost protection), as for another device heating.
    assert room.primary_target_temperature == 7.0
    assert (gt, "temperature", 7.0) in climates.calls
    await _surplus(hass, freezer, 0)
    assert _state(hass, "climate.ac").state == "off"
    assert not room.second_in_use
    await _unload(hass, entry)


async def test_the_whole_house_zone_may_have_a_second_device(hass: HomeAssistant) -> None:
    """The whole-house zone offers the field and the forms like any room."""
    hass.states.async_set("climate.ac", "off", AC)
    hass.states.async_set("climate.trv", "heat", TRV)
    hass.states.async_set("sensor.room", "20", {"unit_of_measurement": "°C"})
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={"persons": [], "nearby_zones": [], "boiler_entity": "input_boolean.boiler"},
        subentries_data=[
            {
                "data": {
                    "source": "climate",
                    "climates": ["climate.trv"],
                    "command_mode": "temperature",
                    "temperature_sensors": ["sensor.room"],
                },
                "subentry_type": SUBENTRY_ROOM,
                "title": "Whole house",
                "unique_id": "whole_house",
            }
        ],
    )
    entry.add_to_hass(hass)
    sub_id = next(iter(entry.subentries))
    result = await entry.start_subentry_reconfigure_flow(hass, sub_id)
    seen = []
    for _ in range(12):
        if result["type"] != FlowResultType.FORM:
            break
        seen.append(result["step_id"])
        if result["step_id"] == "windows":
            assert "second_devices" in result["data_schema"].schema
            break
        first = result["step_id"] == "reconfigure"
        user = {"name": "Whole house", "source": "climate"} if first else {}
        result = await hass.config_entries.subentries.async_configure(result["flow_id"], user)
    assert "windows" in seen, seen


# ---------------------------------------------------------------------------
# Child lock, unavailable alert, minimum on / off times
# ---------------------------------------------------------------------------
async def test_the_child_lock_undoes_a_change_on_the_ac(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """With the child lock, the A/C is set back to the room's target, and turned on again."""
    entry, climates = await _home(hass, freezer, [("Living", _trv_room())])
    room = _room(entry, "Living")
    await room.async_set_child_lock(True)
    await _surplus(hass, freezer, 1500)
    assert _temp(hass, "climate.ac") == 23
    climates.by_hand("climate.ac", temperature=27)
    await _tick(hass, freezer, 5)
    assert _temp(hass, "climate.ac") == 23
    assert room.override is None
    climates.by_hand("climate.ac", state="off")
    await _tick(hass, freezer, 5)
    assert _state(hass, "climate.ac").state == "heat"
    assert room.second_plan.fallback is None
    await _unload(hass, entry)


async def test_an_unavailable_ac_is_an_alert(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Like any device of the room: unavailable longer than the alert time (15 min)."""
    entry, _ = await _home(hass, freezer, [("Living", _trv_room())])
    hass.states.async_set("climate.ac", "unavailable", {})
    await _tick(hass, freezer, 60)
    assert "unavailable_climate.ac" not in entry.runtime_data.active_alerts
    await _tick(hass, freezer, 16 * 60)
    assert "unavailable_climate.ac" in entry.runtime_data.active_alerts
    hass.states.async_set("climate.ac", "off", {**AC, "temperature": 22, "current_temperature": 18})
    await _tick(hass, freezer, 60)
    assert "unavailable_climate.ac" not in entry.runtime_data.active_alerts
    await _unload(hass, entry)


async def test_a_heater_switched_by_the_room_keeps_the_minimum_times(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Instead, by the room sensor: on at least 10 min, then off at least 5 min."""
    room = {
        "source": "switch",
        "switches": ["input_boolean.floor"],
        "temperature_sensors": ["sensor.room"],
        "min_on_minutes": 10,
        "min_off_minutes": 5,
        "second_devices": ["input_boolean.heater"],
        "second_instead": True,
        "second_criterion": "entity",
        "second_criterion_entity": "input_boolean.surplus",
        "second_switch_minutes": 0,
    }
    entry, _ = await _home(hass, freezer, [("Office", room)])
    await hass.services.async_call(
        "input_boolean", "turn_on", {"entity_id": "input_boolean.surplus"}
    )
    await _tick(hass, freezer, 5)
    assert _state(hass, "input_boolean.heater").state == "on"
    # Warm after 2 minutes: kept on until 10 minutes after it was turned on.
    hass.states.async_set("sensor.room", "21.5", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 120)
    assert _state(hass, "input_boolean.heater").state == "on"
    await _tick(hass, freezer, 8 * 60 + 10)
    assert _state(hass, "input_boolean.heater").state == "off"
    # Cold again at once: off at least 5 minutes.
    hass.states.async_set("sensor.room", "19.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 60)
    assert _state(hass, "input_boolean.heater").state == "off"
    await _tick(hass, freezer, 4 * 60 + 10)
    assert _state(hass, "input_boolean.heater").state == "on"
    await _unload(hass, entry)


async def test_the_history_tells_when_the_ac_started_and_stopped(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Each start, stop and fallback once (not at every evaluation), kept over a restart."""
    from custom_components.advanced_climate.websocket import history

    entry, climates = await _home(hass, freezer, [("Living", _trv_room())])
    room = _room(entry, "Living")
    assert list(room.second_log) == []  # nothing happened yet
    await _surplus(hass, freezer, 1500)
    await _tick(hass, freezer, 300)  # evaluated again: no new line
    climates.by_hand("climate.ac", state="off")
    await _tick(hass, freezer, 5)
    await _surplus(hass, freezer, 0)
    log = [(s["use"], s["why"], s["criterion"], s["fallback"]) for s in room.second_log]
    assert log == [
        ("instead", "criterion", "pv_surplus", None),
        (None, None, None, "off_by_hand"),
        (None, None, None, None),
    ]
    assert all(s["devices"] == ["climate.ac"] for s in room.second_log)
    sent = history(entry.runtime_data)
    living = next(r for r in sent["rooms"] if r["name"] == "Living")
    assert [s["use"] for s in living["second"]] == ["instead", None, None]
    assert room.as_dict()["second_log"] == list(room.second_log)
    await _unload(hass, entry)


# ---------------------------------------------------------------------------
# Devices that round to their step, answer late, or have no heat mode
# ---------------------------------------------------------------------------
async def test_an_ac_with_a_step_of_one_degree_holds_a_target_between(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """21.5 shown as 22 (step 1): held, not sent again, no manual change."""
    entry, climates = await _home(hass, freezer, [("Living", _trv_room(second_offset=0.5))])
    hass.states.async_set("climate.ac", "off", {**AC, "target_temp_step": 1.0, "temperature": 26})
    await _surplus(hass, freezer, 1500)
    room = _room(entry, "Living")
    sent = [c for c in climates.calls if c[0] == "climate.ac" and c[1] == "temperature"]
    assert sent[-1][2] == 21.5
    # The AC rounds it to its step and says so in a report of its own.
    climates.by_hand("climate.ac", temperature=22)
    for _ in range(20):
        await _tick(hass, freezer, 60)
    assert room.override is None
    again = [c for c in climates.calls if c[0] == "climate.ac" and c[1] == "temperature"]
    assert len(again) == len(sent)  # not sent again in 20 minutes
    await _unload(hass, entry)


async def test_a_late_report_through_the_cloud_is_not_a_person(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Right after SHC turns it on, the AC reports its old state (off, 22) once more."""
    entry, climates = await _home(hass, freezer, [("Living", _trv_room())])
    await _surplus(hass, freezer, 1500)
    room = _room(entry, "Living")
    assert _temp(hass, "climate.ac") == 23
    climates.by_hand("climate.ac", state="off", temperature=22)  # the old state, late
    await _tick(hass, freezer, 5)
    assert room.second_plan.fallback is None
    assert room.override is None
    assert _state(hass, "climate.ac").state == "heat"  # turned on again, once
    await _unload(hass, entry)


async def test_a_device_that_does_not_take_a_command_is_not_sent_it_every_few_minutes(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Sent, sent once more after the check delay, then not again for half an hour."""
    entry, climates = await _home(hass, freezer, [("Living", _trv_room())])

    async def ignore(call: ServiceCall) -> None:
        climates.calls.append((call.data["entity_id"], "ignored", call.data.get("temperature")))

    hass.services.async_register("climate", "set_temperature", ignore)
    hass.states.async_set(
        "climate.ac", "heat", {**AC, "temperature": 22, "current_temperature": 18}
    )
    room = _room(entry, "Living")
    room._second_on.add("climate.ac")
    await _surplus(hass, freezer, 1500)
    for _ in range(25):
        await _tick(hass, freezer, 60)
    tries = [c for c in climates.calls if c[1] == "ignored" and c[0] == "climate.ac"]
    assert len(tries) == 2, tries
    await _unload(hass, entry)


async def test_a_thermostat_without_heat_mode_is_not_used(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Only auto / heat_cool (saved before, or changed since): never put in auto, the TRV heats."""
    entry, climates = await _home(hass, freezer, [("Living", _trv_room())])
    hass.states.async_set("climate.ac", "off", {**AC, "hvac_modes": ["off", "auto", "heat_cool"]})
    await _surplus(hass, freezer, 1500)
    room = _room(entry, "Living")
    assert room.second_plan.fallback == "no_heat_mode"
    assert _state(hass, "climate.ac").state == "off"
    assert not [c for c in climates.calls if c[0] == "climate.ac"]
    assert _temp(hass, "climate.trv") == 21.5  # 21 + the surplus adjustment of the house
    await _unload(hass, entry)


# ---------------------------------------------------------------------------
# Dropped off the network, an off not taken, cooling set with its temperature
# ---------------------------------------------------------------------------
async def test_an_ac_that_drops_out_while_used_is_turned_off_when_back(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Used instead an hour, gone 10 s when the surplus ends, back still heating: turned off."""
    entry, _ = await _home(hass, freezer, [("Living", _trv_room())])
    await _surplus(hass, freezer, 1500)
    await _tick(hass, freezer, 3600)
    room = _room(entry, "Living")
    heating = dict(_state(hass, "climate.ac").attributes)
    hass.states.async_set("climate.ac", "unavailable", {})
    await _surplus(hass, freezer, 0)
    hass.states.async_set("climate.ac", "heat", heating)
    await _tick(hass, freezer, 5)
    assert _state(hass, "climate.ac").state == "off"
    assert room.decision.rule != "other_heat"
    assert _temp(hass, "climate.trv") == 21  # the TRV heats again
    await _tick(hass, freezer, 2 * 3600)
    assert _state(hass, "climate.ac").state == "off"
    await _unload(hass, entry)


async def test_a_heater_that_drops_out_when_the_surplus_ends_is_turned_off_when_back(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """An electric heater on a plug: never left on with nobody turning it off."""
    room = {
        "source": "switch",
        "switches": ["input_boolean.floor"],
        "temperature_sensors": ["sensor.room"],
        "min_on_minutes": 0,
        "min_off_minutes": 0,
        "second_devices": ["input_boolean.heater"],
        "second_instead": True,
        "second_criterion": "entity",
        "second_criterion_entity": "input_boolean.surplus",
        "second_switch_minutes": 0,
    }
    entry, _ = await _home(hass, freezer, [("Office", room)])
    await hass.services.async_call(
        "input_boolean", "turn_on", {"entity_id": "input_boolean.surplus"}
    )
    await _tick(hass, freezer, 3600)
    assert _state(hass, "input_boolean.heater").state == "on"
    hass.states.async_set("input_boolean.heater", "unavailable", {})
    await hass.services.async_call(
        "input_boolean", "turn_off", {"entity_id": "input_boolean.surplus"}
    )
    await _tick(hass, freezer, 10)
    hass.states.async_set("input_boolean.heater", "on", {})
    await _tick(hass, freezer, 5)
    assert _state(hass, "input_boolean.heater").state == "off"
    await _unload(hass, entry)


async def test_an_ac_that_appears_late_after_a_restart_is_turned_off(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Turned on by SHC before the restart, not there yet when it starts, then heating."""
    entry, _ = await _home(hass, freezer, [("Living", _trv_room())])
    await _surplus(hass, freezer, 1500)
    heating = dict(_state(hass, "climate.ac").attributes)
    await _unload(hass, entry)
    hass.states.async_set("climate.ac", "unavailable", {})
    hass.states.async_set("sensor.pv", "0", {"unit_of_measurement": "W"})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 30)
    hass.states.async_set("climate.ac", "heat", heating)
    await _tick(hass, freezer, 5)
    assert _state(hass, "climate.ac").state == "off"
    assert _room(entry, "Living").decision.rule != "other_heat"
    await _unload(hass, entry)


async def test_an_off_not_taken_is_sent_again(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The first off is lost; the AC stays SHC's and gets the off once more."""
    entry, _ = await _home(hass, freezer, [("Living", _trv_room())])
    await _surplus(hass, freezer, 1500)
    await _tick(hass, freezer, 600)
    lost = {"n": 0}
    real = hass.services.async_services()["climate"]["set_hvac_mode"].job.target

    async def lose_first_off(call: ServiceCall) -> None:
        if call.data["hvac_mode"] == "off" and lost["n"] == 0:
            lost["n"] += 1
            return
        await real(call)

    hass.services.async_register("climate", "set_hvac_mode", lose_first_off)
    await _surplus(hass, freezer, 0)
    room = _room(entry, "Living")
    assert _state(hass, "climate.ac").state == "heat"  # the off was lost
    await _tick(hass, freezer, 180)  # after the check delay: sent once more
    assert _state(hass, "climate.ac").state == "off"
    assert room.decision.rule != "other_heat"
    await _unload(hass, entry)


async def test_cooling_set_with_its_temperature_is_no_manual_change(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Cool at 18 °C in one report, while used instead: left alone, the room keeps its target."""
    entry, climates = await _home(hass, freezer, [("Living", _trv_room())])
    await _surplus(hass, freezer, 1500)
    await _tick(hass, freezer, 90)
    climates.by_hand("climate.ac", state="cool", temperature=18)
    await _tick(hass, freezer, 5)
    room = _room(entry, "Living")
    assert room.override is None
    assert room.second_plan.fallback == "cooling"
    assert _state(hass, "climate.ac").state == "cool"  # the person's
    assert _temp(hass, "climate.trv") == 21.5  # the TRV heats again (21 + the surplus)
    await _unload(hass, entry)


# ---------------------------------------------------------------------------
# A second device added while it heats (a TRV left on heat): SHC's from the start
# ---------------------------------------------------------------------------
RAD = {**TRV, "temperature": 22, "current_temperature": 18}


def _bathroom(**second: Any) -> dict[str, Any]:
    """Underfloor on a relay, the radiator's TRV as a help (as in discussion #124)."""
    return _floor_room(second_devices=["climate.rad"], **second)


async def test_a_trv_heating_when_added_as_help_is_used_not_another_device(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """On heat and heating when added, 3 below the target: SHC takes it as its help,
    the floor heats too (no stepping back), and it goes off near the target."""
    hass.states.async_set("climate.rad", "heat", {**RAD, "hvac_action": "heating"})
    entry, _ = await _home(hass, freezer, [("Bath", _bathroom())])
    room = _room(entry, "Bath")
    assert room.decision.rule != "other_heat"
    assert room.second_plan.use == "help"
    assert _state(hass, "input_boolean.floor").state == "on"
    assert _state(hass, "climate.rad").state == "heat"
    hass.states.async_set("sensor.room", "20.8", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    assert _state(hass, "climate.rad").state == "off"
    assert _state(hass, "input_boolean.floor").state == "on"
    await _unload(hass, entry)


async def test_a_trv_heating_when_added_and_not_needed_is_turned_off(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Not needed (help only from 5 below): turned off at once, the floor heats.
    Turned on by a person afterwards, it is another device heating, as before."""
    hass.states.async_set("climate.rad", "heat", {**RAD, "hvac_action": "heating"})
    entry, climates = await _home(hass, freezer, [("Bath", _bathroom(second_help_below=5.0))])
    room = _room(entry, "Bath")
    assert _state(hass, "climate.rad").state == "off"
    assert room.decision.rule != "other_heat"
    assert _state(hass, "input_boolean.floor").state == "on"
    await _tick(hass, freezer, 300)  # past the check of the off
    climates.by_hand("climate.rad", state="heat", hvac_action="heating")
    await _tick(hass, freezer, 5)
    assert hass.states.get("sensor.bath_decision").state == "other_heat"
    await _tick(hass, freezer, 600)
    assert _state(hass, "climate.rad").state == "heat"  # the person's, left on
    await _unload(hass, entry)


async def test_a_device_heating_by_hand_over_a_restart_is_still_by_hand(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Seen before: on by hand while HA was down, it is not taken over at the start."""
    hass.states.async_set("climate.rad", "off", RAD)
    entry, _ = await _home(hass, freezer, [("Bath", _bathroom(second_help_below=5.0))])
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    hass.states.async_set("climate.rad", "heat", {**RAD, "hvac_action": "heating"})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.bath_decision").state == "other_heat"
    assert _state(hass, "climate.rad").state == "heat"
    await _unload(hass, entry)


async def test_a_room_saved_before_counts_its_devices_as_seen(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, hass_storage: dict
) -> None:
    """The first start after the update: a device on by hand stays the person's."""
    hass.states.async_set("climate.rad", "off", RAD)
    entry, _ = await _home(hass, freezer, [("Bath", _bathroom(second_help_below=5.0))])
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    rooms = hass_storage[f"{DOMAIN}.{entry.entry_id}"]["data"]["rooms"]
    for room in rooms.values():
        room["second"].pop("known")  # as saved by the version before
    hass.states.async_set("climate.rad", "heat", {**RAD, "hvac_action": "heating"})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.bath_decision").state == "other_heat"
    assert _state(hass, "climate.rad").state == "heat"
    await _unload(hass, entry)


async def test_a_device_added_later_while_heating_is_taken_over(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Added to a room that runs, on heat at that moment: turned off when not needed."""
    hass.states.async_set("climate.rad", "heat", {**RAD, "hvac_action": "heating"})
    room_data = _floor_room(second_devices=[], second_help=False)
    entry, _ = await _home(hass, freezer, [("Bath", room_data)])
    subentry = next(iter(entry.subentries.values()))
    hass.config_entries.async_update_subentry(
        entry,
        subentry,
        data={**subentry.data, **_bathroom(second_help_below=5.0)},
    )
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    assert _state(hass, "climate.rad").state == "off"
    assert hass.states.get("sensor.bath_decision").state != "other_heat"
    await _unload(hass, entry)


async def test_an_ac_cooling_when_added_is_left_alone(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Set to cool by a person when added: never SHC's (SHC only heats)."""
    hass.states.async_set("climate.ac2", "cool", {**AC, "temperature": 22})
    entry, _ = await _home(hass, freezer, [("Living", _trv_room(second_devices=["climate.ac2"]))])
    assert _state(hass, "climate.ac2").state == "cool"
    await _surplus(hass, freezer, 0)
    await _tick(hass, freezer, 600)
    assert _state(hass, "climate.ac2").state == "cool"
    await _unload(hass, entry)


# ---------------------------------------------------------------------------
# A thermostat with no off mode that does not report whether it heats
# ---------------------------------------------------------------------------
NO_OFF = {**RAD, "hvac_modes": ["heat"]}


async def test_a_thermostat_without_off_at_its_minimum_is_not_heating_by_hand(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Its off is its minimum in heat mode: the floor goes on heating, no heating
    time is counted, and the thermostat helps again when the room is cold."""
    hass.states.async_set("climate.rad", "heat", NO_OFF)
    entry, _ = await _home(hass, freezer, [("Bath", _bathroom())])
    room = _room(entry, "Bath")
    assert room.second_plan.use == "help"
    hass.states.async_set("sensor.room", "20.8", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    assert _temp(hass, "climate.rad") == 5
    await _tick(hass, freezer, 1800)  # long past the check of the off
    hass.states.async_set("sensor.room", "20.2", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 600)
    assert hass.states.get("sensor.bath_decision").state != "other_heat"
    assert _state(hass, "input_boolean.floor").state == "on"
    assert not room.second_heating
    hass.states.async_set("sensor.room", "17.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 600)
    assert room.second_plan.use == "help"
    assert _temp(hass, "climate.rad") == 21
    assert _state(hass, "input_boolean.floor").state == "on"
    await _unload(hass, entry)


async def test_a_thermostat_without_off_turned_up_by_hand_is_heating_by_hand(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Above its minimum, set by a person: another device heating, as before."""
    hass.states.async_set("climate.rad", "heat", {**NO_OFF, "temperature": 5})
    entry, climates = await _home(hass, freezer, [("Bath", _bathroom(second_help_below=5.0))])
    await _tick(hass, freezer, 300)
    assert _state(hass, "input_boolean.floor").state == "on"
    climates.by_hand("climate.rad", temperature=22)
    await _tick(hass, freezer, 60)
    assert hass.states.get("sensor.bath_decision").state == "other_heat"
    assert _temp(hass, "climate.rad") == 22  # the person's, left alone
    climates.by_hand("climate.rad", temperature=5)
    await _tick(hass, freezer, 60)
    assert hass.states.get("sensor.bath_decision").state != "other_heat"
    assert _state(hass, "input_boolean.floor").state == "on"
    await _unload(hass, entry)
