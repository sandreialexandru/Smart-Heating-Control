"""A warmer level of the schedule restarts the occupancy count (#56).

Monday 12:00 local (the setup). The room goes to home at 12:50; nobody has
been in it since the start, more than the 30 minutes. It must not go to eco at
once: it stays on home for *Eco after no occupancy for* (30 minutes by
default), unless someone comes in.
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from tests.ha.test_ha_setup import _setup, _tick

DECISION = "sensor.bedroom_decision"
SCHEDULE = "all: 00:00 sleep, 12:50 home, 22:00 sleep"


def _state(hass: HomeAssistant) -> str:
    return hass.states.get(DECISION).state


async def test_the_count_starts_when_the_warmer_level_begins(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("binary_sensor.motion", "off")
    entry = await _setup(
        hass, freezer, schedule=SCHEDULE, occupancy_sensors=["binary_sensor.motion"]
    )
    await _tick(hass, freezer, 49 * 60)  # empty since 12:00, still sleep
    await _tick(hass, freezer, 2 * 60)  # 12:51: home begins
    assert hass.states.get(DECISION).attributes["preset"] == "home"
    assert _state(hass) == "schedule"
    await _tick(hass, freezer, 31 * 60)
    assert _state(hass) == "room_unoccupied"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_someone_coming_in_keeps_the_level(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("binary_sensor.motion", "off")
    entry = await _setup(
        hass, freezer, schedule=SCHEDULE, occupancy_sensors=["binary_sensor.motion"]
    )
    await _tick(hass, freezer, 51 * 60)
    hass.states.async_set("binary_sensor.motion", "on")
    await _tick(hass, freezer, 20 * 60)
    hass.states.async_set("binary_sensor.motion", "off")
    await _tick(hass, freezer, 20 * 60)
    assert _state(hass) == "schedule"  # 20 of the 30 minutes since the last motion
    assert await hass.config_entries.async_unload(entry.entry_id)
