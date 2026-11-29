"""Another device heats the room (a split the person uses): the room steps back.

Setups of different people: on / off valves (relays) with a boiler, a TRV room,
a room whose own device is an A/C (frost protection below its minimum: off),
the states of the other device (heat, idle, defrost, auto, cool, unavailable),
a restart, a manual change, the learning and the form.
"""

from __future__ import annotations

from typing import Any

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.advanced_climate.const import DOMAIN, SUBENTRY_ROOM
from tests.ha.test_ha_config_flow import _house_with_rooms, _until
from tests.ha.test_ha_devices import _room, _tick, _unload

SPLIT = {
    "hvac_modes": ["off", "heat", "cool", "auto", "dry", "fan_only"],
    "min_temp": 16,
    "max_temp": 30,
}
TRV = {"hvac_modes": ["heat", "off"], "min_temp": 5, "max_temp": 30, "current_temperature": 18.0}


def _split(
    hass: HomeAssistant, state: str, action: str | None = None, entity: str = "climate.split"
) -> None:
    attrs: dict[str, Any] = dict(SPLIT)
    if action is not None:
        attrs["hvac_action"] = action
    hass.states.async_set(entity, state, attrs)


async def _house(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, **office: Any
) -> MockConfigEntry:
    """His house: the office and the bedroom on on / off valves, a boiler; a TRV room.

    Monday 12:00 local time, someone home: the schedule asks home (21 °C).
    """
    await hass.config.async_set_time_zone("Europe/Bucharest")
    freezer.move_to("2026-10-12 09:00:00+00:00")
    async_mock_service(hass, "climate", "set_temperature")
    async_mock_service(hass, "climate", "set_hvac_mode")
    assert await async_setup_component(
        hass,
        "input_boolean",
        {"input_boolean": {"boiler": {}, "office_valve": {}, "bedroom_valve": {}}},
    )
    hass.states.async_set("person.andrei", "home")
    for name, value in (("office", 18.0), ("bedroom", 22.0)):
        hass.states.async_set(f"sensor.{name}_temp", str(value), {"unit_of_measurement": "°C"})
    hass.states.async_set("climate.trv", "heat", {**TRV, "current_temperature": 22.0})
    _split(hass, "off")

    def relay(name: str, **extra: Any) -> dict[str, Any]:
        return {
            "source": "switch",
            "switches": [f"input_boolean.{name}_valve"],
            "temperature_sensors": [f"sensor.{name}_temp"],
            "min_on_minutes": 0,
            "min_off_minutes": 0,
            **extra,
        }

    rooms = [
        ("Office", relay("office", **{"other_heat": ["climate.split"], **office})),
        ("Bedroom", relay("bedroom")),
        ("Hall", {"source": "climate", "climates": ["climate.trv"], "command_mode": "temperature"}),
    ]
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={
            "persons": ["person.andrei"],
            "nearby_zones": [],
            "boiler_entity": "input_boolean.boiler",
            "boiler_min_on": 0,
            "boiler_min_off": 0,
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
    return entry


def _on(hass: HomeAssistant, entity_id: str) -> bool:
    return hass.states.get(entity_id).state == "on"


def _decision(hass: HomeAssistant) -> Any:
    return hass.states.get("sensor.office_decision")


async def test_the_only_room_asking_steps_back_and_the_boiler_stops(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Case 1: the office at 18 °C heats by its radiator alone; the split goes on."""
    entry = await _house(hass, freezer)
    assert _on(hass, "input_boolean.office_valve")
    assert _on(hass, "input_boolean.boiler")
    _split(hass, "heat", "heating")
    await _tick(hass, freezer, 5)
    decision = _decision(hass)
    assert decision.state == "other_heat"
    assert decision.attributes["reason_key"] == "other_heat"
    assert decision.attributes["reason_params"] == {"entity": "climate.split"}
    assert not _on(hass, "input_boolean.office_valve")
    assert not _on(hass, "input_boolean.boiler")
    assert hass.states.get("binary_sensor.office_heat_demand").state == "off"
    # The split goes off: back to the schedule, the radiator and the boiler again.
    _split(hass, "off", "off")
    await _tick(hass, freezer, 5)
    assert _decision(hass).state == "schedule"
    assert _on(hass, "input_boolean.office_valve")
    assert _on(hass, "input_boolean.boiler")
    await _unload(hass, entry)


async def test_the_valve_closes_while_the_boiler_runs_for_another_room(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Case 2: the boiler also runs for the bedroom: the office valve closes all the same."""
    entry = await _house(hass, freezer)
    hass.states.async_set("sensor.bedroom_temp", "18.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    assert _on(hass, "input_boolean.bedroom_valve") and _on(hass, "input_boolean.office_valve")
    _split(hass, "heat", "heating")
    await _tick(hass, freezer, 5)
    assert not _on(hass, "input_boolean.office_valve")
    assert _on(hass, "input_boolean.bedroom_valve")
    assert _on(hass, "input_boolean.boiler")
    # Not topped up or kept open for the heat of the boiler either.
    for _ in range(10):
        await _tick(hass, freezer, 60)
    assert not _on(hass, "input_boolean.office_valve")
    await _unload(hass, entry)


async def test_a_warm_room_does_not_open_while_the_split_heats(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Case 3: the office is warm, the split goes on, the room cools: the valve stays shut."""
    entry = await _house(hass, freezer)
    hass.states.async_set("sensor.office_temp", "21.5", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 5)
    assert not _on(hass, "input_boolean.office_valve")
    _split(hass, "heat", "idle")
    await _tick(hass, freezer, 5)
    hass.states.async_set("sensor.office_temp", "19.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 60)
    assert not _on(hass, "input_boolean.office_valve")
    # Below the frost protection the room still heats (safety).
    hass.states.async_set("sensor.office_temp", "5.0", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 60)
    assert _on(hass, "input_boolean.office_valve")
    await _unload(hass, entry)


async def test_the_states_that_count(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Heat counts (also idle, off as action, defrosting, without hvac_action);
    heat_cool and auto only while hvac_action says it heats; the rest never."""
    entry = await _house(hass, freezer)
    room = _room(entry, "Office")
    cases = [
        ("heat", "heating", True),
        ("heat", "idle", True),
        ("heat", "defrosting", True),
        ("heat", "off", True),
        ("heat", None, True),
        ("auto", "heating", True),
        ("auto", "preheating", True),
        ("heat_cool", "defrosting", True),
        ("auto", "idle", False),
        ("auto", "cooling", False),
        ("auto", None, False),
        ("heat_cool", None, False),
        ("cool", "cooling", False),
        ("dry", "drying", False),
        ("fan_only", "fan", False),
        ("off", "off", False),
        ("off", None, False),
    ]
    for state, action, counts in cases:
        _split(hass, state, action)
        await _tick(hass, freezer, 5)
        assert (room.other_heat == "climate.split") is counts, (state, action)
        assert (_decision(hass).state == "other_heat") is counts, (state, action)
    await _unload(hass, entry)


async def test_unavailable_keeps_the_last_state_known(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Like the presence: an unknown or unavailable state changes nothing."""
    entry = await _house(hass, freezer)
    room = _room(entry, "Office")
    _split(hass, "heat", "heating")
    await _tick(hass, freezer, 5)
    for gone in ("unavailable", "unknown"):
        hass.states.async_set("climate.split", gone, {})
        await _tick(hass, freezer, 600)
        assert room.other_heat == "climate.split", gone
        assert not _on(hass, "input_boolean.office_valve")
    _split(hass, "off")
    await _tick(hass, freezer, 5)
    hass.states.async_set("climate.split", "unavailable", {})
    await _tick(hass, freezer, 600)
    assert room.other_heat is None
    assert _on(hass, "input_boolean.office_valve")
    # Removed altogether: the last state known as well.
    _split(hass, "heat")
    await _tick(hass, freezer, 5)
    hass.states.async_remove("climate.split")
    await _tick(hass, freezer, 60)
    assert room.other_heat == "climate.split"
    await _unload(hass, entry)


async def test_after_a_restart_nothing_known_is_not_heating(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The last state known is not kept over a restart; one in heat counts at once."""
    entry = await _house(hass, freezer)
    _split(hass, "heat", "heating")
    await _tick(hass, freezer, 5)
    hass.states.async_set("climate.split", "unavailable", {})
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    assert _room(entry, "Office").other_heat is None
    _split(hass, "heat", "idle")
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    assert _room(entry, "Office").other_heat == "climate.split"
    assert _decision(hass).state == "other_heat"
    await _unload(hass, entry)


async def test_over_a_manual_change_which_comes_back_after_it(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """As with a window: the split wins over a manual change, set again when it stops."""
    entry = await _house(hass, freezer)
    await hass.services.async_call(
        DOMAIN, "set_override", {"room": "Office", "temperature": 23}, blocking=True
    )
    await _tick(hass, freezer, 5)
    assert _decision(hass).state == "manual_override"
    assert _on(hass, "input_boolean.office_valve")
    _split(hass, "heat", "heating")
    await _tick(hass, freezer, 5)
    assert _decision(hass).state == "other_heat"
    assert not _on(hass, "input_boolean.office_valve")
    _split(hass, "off")
    await _tick(hass, freezer, 5)
    assert _decision(hass).state == "manual_override"
    assert _on(hass, "input_boolean.office_valve")
    await _unload(hass, entry)


async def test_nothing_is_learned_while_it_heats(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The stretches with the split heating are disturbed: thrown away."""
    entry = await _house(hass, freezer)
    room = _room(entry, "Office")
    seen: list[bool] = []
    learner = type(room.learner)
    original = learner.observe

    def spy_method(self, now, heating, temp, outdoor, disturbed, *args):
        if self is room.learner:
            seen.append(disturbed)
        return original(self, now, heating, temp, outdoor, disturbed, *args)

    monkeypatch.setattr(learner, "observe", spy_method)
    await _tick(hass, freezer, 60)
    assert seen and not any(seen)
    seen.clear()
    _split(hass, "heat", "heating")
    for _ in range(5):
        await _tick(hass, freezer, 60)
    assert seen and all(seen)
    seen.clear()
    _split(hass, "off")
    await _tick(hass, freezer, 60)
    assert seen and not seen[-1]
    await _unload(hass, entry)


async def test_other_rooms_and_a_trv_room_are_not_touched(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Only the room with the split steps back."""
    entry = await _house(hass, freezer)
    _split(hass, "heat", "heating")
    await _tick(hass, freezer, 5)
    assert hass.states.get("sensor.bedroom_decision").state == "schedule"
    assert hass.states.get("sensor.hall_decision").state == "schedule"
    await _unload(hass, entry)


async def test_a_room_with_an_ac_of_its_own_turns_it_off(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """A room heated by its own A/C (minimum 16 °C) and a stove as the other heat:
    the frost protection is below the A/C, so it is turned off, as with a window."""
    await hass.config.async_set_time_zone("Europe/Bucharest")
    freezer.move_to("2026-10-12 09:00:00+00:00")
    async_mock_service(hass, "climate", "set_temperature")
    modes = async_mock_service(hass, "climate", "set_hvac_mode")
    hass.states.async_set("person.andrei", "home")
    hass.states.async_set(
        "climate.room_ac", "heat", {**SPLIT, "current_temperature": 18.0, "temperature": 21}
    )
    _split(hass, "off", entity="climate.stove")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={"persons": ["person.andrei"], "nearby_zones": []},
        subentries_data=[
            {
                "data": {
                    "source": "climate",
                    "climates": ["climate.room_ac"],
                    "command_mode": "temperature",
                    "other_heat": ["climate.stove"],
                },
                "subentry_type": SUBENTRY_ROOM,
                "title": "Living",
                "unique_id": None,
            }
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    _split(hass, "heat", entity="climate.stove")
    await _tick(hass, freezer, 5)
    assert hass.states.get("sensor.living_decision").state == "other_heat"
    assert any(c.data.get("hvac_mode") == "off" for c in modes)
    await _unload(hass, entry)


async def test_the_form_refuses_a_device_of_the_room(hass: HomeAssistant) -> None:
    """The other heat is not one of the room's own thermostats; a split is kept."""
    hass.states.async_set(
        "climate.trv", "heat", {"hvac_modes": ["heat", "off"], "hvac_action": "idle"}
    )
    hass.states.async_set("climate.split", "off", SPLIT)
    entry = _house_with_rooms(hass)
    rooms = hass.config_entries.subentries
    result = await rooms.async_init(
        (entry.entry_id, SUBENTRY_ROOM), context={"source": SOURCE_USER}
    )
    result = await rooms.async_configure(result["flow_id"], {"name": "Den", "source": "climate"})
    result = await rooms.async_configure(
        result["flow_id"], {"climates": ["climate.trv"], "command_mode": "temperature"}
    )
    result = await _until(hass, result, rooms, stop={"windows"})
    assert result["step_id"] == "windows"
    base = {"window_sensors": [], "linked_window_sensors": [], "window_drop_detect": False}
    result = await rooms.async_configure(result["flow_id"], {**base, "other_heat": ["climate.trv"]})
    assert result["step_id"] == "windows"
    assert result["errors"] == {"other_heat": "other_heat_own_device"}
    result = await rooms.async_configure(
        result["flow_id"], {**base, "other_heat": ["climate.split"]}
    )
    result = await _until(hass, result, rooms, stop=set())
    assert result["type"] is FlowResultType.CREATE_ENTRY
    data = next(sub for sub in entry.subentries.values() if sub.title == "Den").data
    assert data["other_heat"] == ["climate.split"]


async def test_two_other_devices_any_one_counts_the_first_named(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """More than one other device: any one heating is enough, the reason names the
    first one that heats in the order chosen, the last state known kept for each."""
    _split(hass, "off", entity="climate.stove")
    entry = await _house(hass, freezer, other_heat=["climate.split", "climate.stove"])
    room = _room(entry, "Office")
    _split(hass, "heat", entity="climate.stove")
    await _tick(hass, freezer, 5)
    assert room.other_heat == "climate.stove"
    _split(hass, "heat", "idle")
    await _tick(hass, freezer, 5)
    assert room.other_heat == "climate.split"
    assert _decision(hass).attributes["reason_params"] == {"entity": "climate.split"}
    _split(hass, "off")
    hass.states.async_set("climate.stove", "unavailable", {})
    await _tick(hass, freezer, 60)
    assert room.other_heat == "climate.stove", "its last state known"
    assert not _on(hass, "input_boolean.office_valve")
    _split(hass, "off", entity="climate.stove")
    await _tick(hass, freezer, 5)
    assert room.other_heat is None
    assert _on(hass, "input_boolean.office_valve")
    await _unload(hass, entry)
