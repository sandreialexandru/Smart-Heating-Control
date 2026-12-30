"""A device taken out of a room (or whose room is deleted) while SHC has it on is
turned off once; one a person turned on, or one still used, is left alone."""

from __future__ import annotations

from typing import Any

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall

from tests.ha.test_ha_devices import _room, _tick, _unload
from tests.ha.test_second_device import _home, _state, _surplus, _trv_room

HEATER = "input_boolean.heater"
FLOOR = "input_boolean.floor"
RELAY_ROOM: dict[str, Any] = {
    "source": "switch",
    "switches": [FLOOR],
    "temperature_sensors": ["sensor.room"],
    "min_on_minutes": 0,
    "min_off_minutes": 0,
}
NO_SECOND = {"second_devices": [], "second_instead": False, "second_help": False}


async def _save(hass: HomeAssistant, freezer: Any, entry: Any, name: str, **data: Any) -> None:
    """The room is saved with other settings (Home Assistant loads the house again)."""
    sub = next(s for s in entry.subentries.values() if s.title == name)
    hass.config_entries.async_update_subentry(entry, sub, data={**sub.data, **data})
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)


async def _by_hand(hass: HomeAssistant, entity_id: str, on: bool) -> None:
    await hass.services.async_call(
        "input_boolean", "turn_on" if on else "turn_off", {"entity_id": entity_id}, blocking=True
    )


@pytest.mark.parametrize("device", ["climate.ac", HEATER])
@pytest.mark.parametrize("paused", [False, True])
async def test_a_second_device_removed_while_on(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, device: str, paused: bool
) -> None:
    entry, _ = await _home(hass, freezer, [("Living", _trv_room(second_devices=[device]))])
    await _surplus(hass, freezer, 1500)
    assert _state(hass, device).state != "off"
    if paused:
        await entry.runtime_data.async_set_pause(True)
    await _save(hass, freezer, entry, "Living", **NO_SECOND)
    assert _state(hass, device).state == "off"
    # Once: turned on by a person afterwards, it is theirs.
    if device == HEATER:
        await _by_hand(hass, HEATER, True)
        for _ in range(4):
            await _tick(hass, freezer, 300)
        assert _state(hass, HEATER).state == "on"
    await _unload(hass, entry)


async def test_a_thermostat_without_off_goes_to_its_minimum(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, climates = await _home(hass, freezer, [("Living", _trv_room())])
    climates.by_hand("climate.ac", state="heat", hvac_modes=["heat"], temperature=16)
    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").attributes["temperature"] == 23
    await _save(hass, freezer, entry, "Living", **NO_SECOND)
    assert _state(hass, "climate.ac").attributes["temperature"] == 16
    assert entry.runtime_data.released == {}
    await _unload(hass, entry)


async def test_one_a_person_turned_on_or_set_to_cool_stays(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, climates = await _home(
        hass,
        freezer,
        [
            ("Living", _trv_room()),
            ("Bath", {**RELAY_ROOM, **_only_second(HEATER)}),
        ],
    )
    await _by_hand(hass, HEATER, True)
    await _tick(hass, freezer, 5)
    await _save(hass, freezer, entry, "Bath", **NO_SECOND)
    assert _state(hass, HEATER).state == "on"
    # SHC had it on, then a person set it to cool: theirs.
    await _surplus(hass, freezer, 1500)
    assert _state(hass, "climate.ac").state == "heat"
    climates.by_hand("climate.ac", state="cool")
    await _save(hass, freezer, entry, "Living", **NO_SECOND)
    assert _state(hass, "climate.ac").state == "cool"
    await _unload(hass, entry)


def _only_second(device: str) -> dict[str, Any]:
    return {k: v for k, v in _trv_room().items() if k.startswith("second_")} | {
        "second_devices": [device],
        "second_pv_threshold": 9000,
    }


async def test_the_relay_of_a_deleted_room(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, _ = await _home(hass, freezer, [("Bath", RELAY_ROOM), ("Living", _trv_room())])
    assert _state(hass, FLOOR).state == "on"
    assert _room(entry, "Bath").relays_on == {FLOOR}
    sub = next(s for s in entry.subentries.values() if s.title == "Bath")
    hass.config_entries.async_remove_subentry(entry, sub.subentry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    assert _state(hass, FLOOR).state == "off"
    assert _state(hass, "climate.trv").state == "heat"  # the other room is as it was
    await _unload(hass, entry)


async def test_the_relay_of_a_room_replaced_by_another(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, _ = await _home(hass, freezer, [("Bath", RELAY_ROOM)])
    await _save(hass, freezer, entry, "Bath", switches=[HEATER])
    assert _state(hass, FLOOR).state == "off"
    assert _state(hass, HEATER).state == "on"
    await _unload(hass, entry)


async def test_a_relay_a_person_turned_on(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Off by the room, on by hand: not SHC's; nor one off by hand and on again."""
    entry, _ = await _home(hass, freezer, [("Bath", RELAY_ROOM)])
    room = _room(entry, "Bath")
    assert room.relays_on == {FLOOR}
    await _by_hand(hass, FLOOR, False)
    await _tick(hass, freezer, 5)
    assert room.relays_on == set()
    await _by_hand(hass, FLOOR, True)
    await _tick(hass, freezer, 5)
    assert room.relays_on == set()
    await _save(hass, freezer, entry, "Bath", switches=[HEATER])
    assert _state(hass, FLOOR).state == "on"
    await _unload(hass, entry)


async def test_an_on_off_thermostat_removed_while_on(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Told to heat to the maximum by SHC: not left like that. One commanded by its
    temperature regulates itself and is left as it is."""
    data = {**_trv_room(**NO_SECOND), "command_mode": "hvac_mode"}
    entry, climates = await _home(hass, freezer, [("Living", data)])
    climates.by_hand("climate.trv", state="off")
    await entry.runtime_data.async_clear_overrides()
    await _tick(hass, freezer, 5)
    assert _state(hass, "climate.trv").state == "heat"
    assert _room(entry, "Living").relays_on == {"climate.trv"}
    await _save(hass, freezer, entry, "Living", climates=["climate.ac"], command_mode="temperature")
    assert _state(hass, "climate.trv").state == "off"
    climates.calls.clear()
    await _save(hass, freezer, entry, "Living", climates=["climate.trv"])
    assert not [c for c in climates.calls if c[0] == "climate.ac"]
    await _unload(hass, entry)


async def test_moved_to_another_room_or_role_it_stays_shcs(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    cold = {**RELAY_ROOM, "switches": [FLOOR]}
    entry, _ = await _home(
        hass, freezer, [("Living", _trv_room(second_devices=[HEATER])), ("Bath", cold)]
    )
    await _surplus(hass, freezer, 1500)
    assert _state(hass, HEATER).state == "on"
    offs: list[str] = []
    hass.bus.async_listen(
        "state_changed",
        lambda e: offs.append(e.data["entity_id"]) if e.data["new_state"].state == "off" else None,
    )
    # First added to the other room, then taken out of this one.
    await _save(hass, freezer, entry, "Bath", switches=[FLOOR, HEATER])
    await _save(hass, freezer, entry, "Living", **NO_SECOND)
    assert HEATER not in offs
    assert _state(hass, HEATER).state == "on"
    assert HEATER in _room(entry, "Bath").relays_on
    # Taken out of that room too: SHC had it on all along.
    await _save(hass, freezer, entry, "Bath", switches=[FLOOR])
    assert _state(hass, HEATER).state == "off"
    # Used as a circuit of the house: not touched.
    options = {**entry.options, "circuits": [FLOOR]}
    hass.config_entries.async_update_entry(entry, options=options)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    assert FLOOR in entry.runtime_data._used_devices()
    await _unload(hass, entry)


async def test_one_unavailable_is_turned_off_when_it_is_back(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Also over a restart, and a command that fails is tried again."""
    entry, _ = await _home(hass, freezer, [("Bath", RELAY_ROOM)])
    hass.states.async_set(FLOOR, "unavailable")
    await _save(hass, freezer, entry, "Bath", switches=[HEATER])
    assert list(entry.runtime_data.released) == [FLOOR]
    assert await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass, freezer, 15)
    assert list(entry.runtime_data.released) == [FLOOR]
    calls = []

    async def fail_once(call: ServiceCall) -> None:
        if call.data["entity_id"] == FLOOR:
            calls.append(call)
            if len(calls) == 1:
                raise ValueError("no answer")
            hass.states.async_set(FLOOR, "off")

    hass.services.async_register("input_boolean", "turn_off", fail_once)
    hass.states.async_set(FLOOR, "on")
    for _ in range(4):
        await _tick(hass, freezer, 300)
    assert len(calls) == 2
    assert _state(hass, FLOOR).state == "off"
    assert entry.runtime_data.released == {}
    await _unload(hass, entry)
