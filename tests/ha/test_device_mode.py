"""A thermostat set by hand to cool (or dry, fan only) is left alone.

Before, a split put on cool got the heating target once the manual change ended
(21 °C, 18 °C at night) and stayed on cool, and the summer mode turned it off
within seconds. Now nothing is sent to it while it is in a mode SHC does not run,
whatever the rule, the heat source included; it is taken back when it leaves it.
"""

from __future__ import annotations

from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.advanced_climate.const import DOMAIN, MODE_AUTO, MODE_SUMMER, SUBENTRY_ROOM
from tests.ha.test_ha_devices import _room, _tick, _unload

SPLIT = {
    "hvac_modes": ["off", "heat", "cool", "auto", "dry", "fan_only"],
    "min_temp": 16,
    "max_temp": 30,
    "current_temperature": 26.0,
}
TRV = {"hvac_modes": ["heat", "off"], "min_temp": 5, "max_temp": 30, "current_temperature": 18.0}


def _split(hass: HomeAssistant, state: str, temperature: float = 24.0, **extra: Any) -> None:
    hass.states.async_set("climate.split", state, {**SPLIT, "temperature": temperature, **extra})


def _to(calls: list[ServiceCall], entity: str) -> list[ServiceCall]:
    return [c for c in calls if c.data.get("entity_id") == entity]


async def _house(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, rooms: list[tuple[str, dict]], **opts: Any
) -> tuple[MockConfigEntry, list[ServiceCall]]:
    """Monday 12:00 local time, someone home: the schedule asks home (21 °C)."""
    await hass.config.async_set_time_zone("Europe/Bucharest")
    freezer.move_to("2026-10-12 09:00:00+00:00")
    calls: list[ServiceCall] = []

    async def _record(call: ServiceCall) -> None:
        calls.append(call)

    for service in ("set_temperature", "set_hvac_mode", "set_preset_mode"):
        hass.services.async_register("climate", service, _record)
    assert await async_setup_component(hass, "input_boolean", {"input_boolean": {"boiler": {}}})
    hass.states.async_set("person.andrei", "home")
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        options={"persons": ["person.andrei"], "nearby_zones": [], **opts},
        subentries_data=[
            {"data": data, "subentry_type": SUBENTRY_ROOM, "title": title, "unique_id": None}
            for title, data in rooms
        ],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    return entry, calls


def _split_room(**extra: Any) -> dict:
    return {
        "source": "climate",
        "climates": ["climate.split"],
        "command_mode": "temperature",
        **extra,
    }


async def test_a_split_put_on_cool_gets_no_heating_target_after_the_manual_change(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _split(hass, "heat", 21.0)
    entry, calls = await _house(hass, freezer, [("Living", _split_room())])
    room = _room(entry, "Living")
    # Put on cool by hand, at 24 °C.
    _split(hass, "cool", 24.0, hvac_action="cooling")
    await _tick(hass, freezer, 15)
    calls.clear()
    assert room.decision.rule == "device_mode"
    assert room.decision.params == {"entity": "climate.split", "mode": "cool"}
    # Well past the 2 h of a manual change, and into the night (sleep).
    for _ in range(14):
        await _tick(hass, freezer, 30 * 60)
    assert _to(calls, "climate.split") == []
    assert room.decision.rule == "device_mode"
    assert not room.heat_demand
    # Back to heat by hand: the room is SHC's again.
    _split(hass, "heat", 24.0, hvac_action="idle")
    await _tick(hass, freezer, 15)
    assert room.decision.rule != "device_mode"
    await _unload(hass, entry)


async def test_the_summer_mode_does_not_turn_off_a_split_that_cools(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _split(hass, "heat", 21.0)
    entry, calls = await _house(hass, freezer, [("Living", _split_room())])
    house = entry.runtime_data
    await house.async_set_mode(MODE_SUMMER)
    await _tick(hass, freezer, 15)
    # Summer turns the split off (it heated): as before.
    assert any(c.data.get("hvac_mode") == "off" for c in _to(calls, "climate.split"))
    hass.states.async_set("climate.split", "off", {**SPLIT, "temperature": 21.0})
    await _tick(hass, freezer, 15)
    calls.clear()
    # The person turns it on to cool: it stays on.
    _split(hass, "cool", 24.0, hvac_action="cooling")
    for _ in range(4):
        await _tick(hass, freezer, 60)
    assert _to(calls, "climate.split") == []
    assert _room(entry, "Living").decision.rule == "device_mode"
    await house.async_set_mode(MODE_AUTO)
    await _tick(hass, freezer, 15)
    assert _to(calls, "climate.split") == []
    await _unload(hass, entry)


async def test_dry_fan_and_auto_cooling_are_left_alone_too(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    _split(hass, "heat", 21.0)
    entry, calls = await _house(hass, freezer, [("Living", _split_room())])
    room = _room(entry, "Living")
    for state, action, mode in (
        ("dry", "drying", "dry"),
        ("fan_only", "fan", "fan_only"),
        ("auto", "cooling", "cool"),
        ("heat_cool", "drying", "dry"),
    ):
        _split(hass, state, 24.0, hvac_action=action)
        await _tick(hass, freezer, 15)
        calls.clear()
        await _tick(hass, freezer, 3 * 3600)
        assert _to(calls, "climate.split") == [], state
        assert room.decision.params["mode"] == mode, state
        # At its temperature it idles, still in that mode: not taken back.
        if state in ("auto", "heat_cool"):
            _split(hass, state, 24.0, hvac_action="idle")
            await _tick(hass, freezer, 3 * 3600)
            assert _to(calls, "climate.split") == [], state
    # Auto that heats is SHC's, as before.
    _split(hass, "auto", 24.0, hvac_action="heating")
    await _tick(hass, freezer, 15)
    assert room.decision.rule != "device_mode"
    await _unload(hass, entry)


async def test_a_trv_next_to_a_cooling_split_still_heats(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """One room, a TRV and a split: the split on cool is left alone, the TRV still runs."""
    _split(hass, "heat", 21.0)
    hass.states.async_set("climate.trv", "heat", {**TRV, "temperature": 21.0})
    entry, calls = await _house(
        hass,
        freezer,
        [("Living", _split_room(climates=["climate.split", "climate.trv"]))],
    )
    room = _room(entry, "Living")
    _split(hass, "cool", 24.0, hvac_action="cooling")
    await _tick(hass, freezer, 15)
    calls.clear()
    # The night: the TRV gets sleep, the split nothing.
    await _tick(hass, freezer, 12 * 3600)
    assert room.decision.rule == "schedule"
    assert room.override is None  # 24 on the split is no heating target
    assert _to(calls, "climate.split") == []
    assert _to(calls, "climate.trv")
    # The TRV took it; the split is not told as not accepting the target.
    sent = _to(calls, "climate.trv")[-1].data["temperature"]
    hass.states.async_set("climate.trv", "heat", {**TRV, "temperature": sent})
    for _ in range(6):
        await _tick(hass, freezer, 5 * 60)
    assert not room.not_accepted
    await _unload(hass, entry)


async def test_a_heat_source_thermostat_on_cool_is_neither_started_nor_stopped(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The master of a ducted system as the heat source, set to cool by hand."""
    hass.states.async_set(
        "climate.master", "heat", {**SPLIT, "temperature": 21.0, "hvac_action": "idle"}
    )
    hass.states.async_set("climate.trv", "heat", {**TRV, "temperature": 21.0})
    entry, calls = await _house(
        hass,
        freezer,
        [
            (
                "Hall",
                {"source": "climate", "climates": ["climate.trv"], "command_mode": "temperature"},
            )
        ],
        boiler_entity="climate.master",
        boiler_boost=False,
        boiler_min_on=0,
        boiler_min_off=0,
    )
    hass.states.async_set(
        "climate.master", "cool", {**SPLIT, "temperature": 24.0, "hvac_action": "cooling"}
    )
    await _tick(hass, freezer, 15)
    calls.clear()
    # The hall asks for heat, then stops asking: the master gets nothing either way.
    for current in (16.0, 25.0):
        hass.states.async_set(
            "climate.trv",
            "heat",
            {
                **TRV,
                "temperature": 21.0,
                "current_temperature": current,
                "hvac_action": "heating" if current < 21 else "idle",
            },
        )
        await _tick(hass, freezer, 60)
        assert _to(calls, "climate.master") == []
        assert entry.runtime_data.heat_source_state() == (True, False)
    await _unload(hass, entry)
