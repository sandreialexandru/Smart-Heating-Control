"""Raise when occupied: the level of an occupied room is one the room uses, and a
presence sensor that keeps going between off and unavailable does not keep the
room raised (2.7.3rc18).
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from tests.ha.test_ha_setup import _setup
from tests.ha.test_occupancy_raise import RAISE, _decision, _end, _minutes, _start


def _used(hass: HomeAssistant) -> list[str]:
    return hass.states.get("sensor.bedroom_decision").attributes["used_levels"]


async def test_the_level_of_an_occupied_room_counts_among_its_levels(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    # Sleep all day in the schedule, comfort when occupied: comfort is used too.
    entry = await _start(hass, freezer, occupied_level="comfort")
    assert _used(hass) == ["sleep", "eco", "away", "comfort"]
    await _end(hass, entry)


async def test_without_raise_the_occupied_level_does_not_count(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("binary_sensor.presence", "off")
    entry = await _setup(
        hass,
        freezer,
        **{**RAISE, "occupancy_mode": "lower_when_empty", "occupied_level": "comfort"},
    )
    assert _used(hass) == ["sleep", "eco", "away"]
    await _end(hass, entry)


async def test_the_level_named_by_a_schedule_helper_block_counts(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("schedule.bedroom", "on", {"preset": "activity"})
    entry = await _setup(
        hass,
        freezer,
        schedule_source="helper",
        schedule_helper="schedule.bedroom",
        helper_on_preset="comfort",
        helper_off_preset="sleep",
    )
    assert _used(hass) == ["sleep", "eco", "away", "comfort", "activity"]
    await _end(hass, entry)


async def test_a_sensor_going_between_off_and_unavailable_lets_the_room_go_back(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _start(hass, freezer, presence="on")
    await _minutes(hass, freezer, 6)
    assert _decision(hass) == ("room_occupied", "home")
    hass.states.async_set("binary_sensor.presence", "off")
    # Every 10 minutes the sensor drops out and comes back, more often than the
    # 30 minutes after which the room goes back to its schedule.
    for minute in range(1, 61):
        await _minutes(hass, freezer, 1)
        if minute % 10 == 5:
            hass.states.async_set("binary_sensor.presence", "unavailable")
        elif minute % 10 == 0:
            hass.states.async_set("binary_sensor.presence", "off")
        if minute == 29:
            assert _decision(hass) == ("room_occupied", "home")
        if minute == 32:
            assert _decision(hass) == ("schedule", "sleep")
    assert _decision(hass) == ("schedule", "sleep")
    await _end(hass, entry)


async def test_a_new_presence_after_the_drop_outs_counts_again(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _start(hass, freezer, presence="on")
    await _minutes(hass, freezer, 6)
    hass.states.async_set("binary_sensor.presence", "off")
    await _minutes(hass, freezer, 10)
    hass.states.async_set("binary_sensor.presence", "unavailable")
    await _minutes(hass, freezer, 5)
    # Back before the 30 minutes: still raised, and the end counts from the new presence.
    hass.states.async_set("binary_sensor.presence", "on")
    await _minutes(hass, freezer, 20)
    hass.states.async_set("binary_sensor.presence", "off")
    await _minutes(hass, freezer, 29)
    assert _decision(hass) == ("room_occupied", "home")
    await _minutes(hass, freezer, 2)
    assert _decision(hass) == ("schedule", "sleep")
    await _end(hass, entry)
