"""The levels a room can get (#27): the card shows only these.

The ones of its schedule, plus away and eco (set by the rules too); with a
house calendar, any level (an event can name one).
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from tests.ha.test_ha_setup import _setup


def _used(hass: HomeAssistant) -> list[str]:
    return hass.states.get("sensor.bedroom_decision").attributes["used_levels"]


async def test_the_default_schedule_uses_home_and_sleep_plus_away_and_eco(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer)
    assert _used(hass) == ["home", "sleep", "eco", "away"]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_level_added_to_the_schedule_counts(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(
        hass, freezer, schedule="all: 00:00 sleep, 07:00 comfort, 18:00 activity, 23:00 sleep"
    )
    assert _used(hass) == ["sleep", "eco", "away", "comfort", "activity"]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_schedule_helper_uses_its_two_levels(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("schedule.bedroom", "off")
    entry = await _setup(
        hass,
        freezer,
        schedule_source="helper",
        schedule_helper="schedule.bedroom",
        helper_on_preset="comfort",
        helper_off_preset="sleep",
    )
    assert _used(hass) == ["sleep", "eco", "away", "comfort"]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_with_a_calendar_every_level_counts(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("calendar.heating", "off")
    entry = await _setup(hass, freezer, house_options={"calendar": "calendar.heating"})
    assert _used(hass) == ["home", "sleep", "eco", "away", "comfort", "activity"]
    assert await hass.config_entries.async_unload(entry.entry_id)
