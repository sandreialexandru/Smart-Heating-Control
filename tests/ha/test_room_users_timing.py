from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from tests.ha.test_ha_setup import _setup, _tick


async def test_exactly_at_the_departure_delay(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("person.ioana", "not_home")
    entry = await _setup(hass, freezer, room_users=["person.ioana"])
    await _tick(hass, freezer, 15)
    house = entry.runtime_data
    room = next(iter(house.rooms.values()))
    hass.states.async_set("person.andrei", "not_home")
    seen = []
    for step in (300, 150, 150, 1, 1):
        await _tick(hass, freezer, step)
        seen.append((house.presence_state, room.decision.rule, str(house._last_eval)))
    assert seen[-1][:2] == ("far", "presence_far"), seen
    assert seen[2][1] != "room_users" or seen[2][0] == "home", seen
    assert await hass.config_entries.async_unload(entry.entry_id)
