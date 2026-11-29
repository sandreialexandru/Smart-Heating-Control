"""Room occupancy when people come back (#52).

While the whole house is gone the rooms are empty because of the house; on the
way back (on the way home, the preheating before the end of a vacation) a room
with occupancy sensors counts as occupied, and once someone is home its count
starts from then.
"""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.advanced_climate.const import DOMAIN
from tests.ha.test_ha_setup import _setup, _tick

KM = {"unit_of_measurement": "km"}


def _state(hass: HomeAssistant) -> str:
    return hass.states.get("sensor.bedroom_decision").state


async def _minutes(hass: HomeAssistant, freezer: FrozenDateTimeFactory, n: int) -> None:
    for _ in range(n):
        await _tick(hass, freezer, 60)


async def _gone_far(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Everybody leaves: far after the departure delay (10 min), then two hours."""
    hass.states.async_set("person.andrei", "not_home")
    await _minutes(hass, freezer, 11)
    assert hass.states.get("sensor.home_presence").state == "far"
    await _minutes(hass, freezer, 120)
    assert _state(hass) == "presence_far"


async def test_on_the_way_home_the_room_preheats_and_counts_from_the_return(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The case of #52: a camera as occupancy sensor, nobody seen for hours."""
    hass.states.async_set("binary_sensor.motion", "off")
    hass.states.async_set("sensor.distance", "50", KM)
    entry = await _setup(
        hass,
        freezer,
        house_options={"proximity_distance": "sensor.distance"},
        occupancy_sensors=["binary_sensor.motion"],
        occupancy_minutes=30,
    )
    await _gone_far(hass, freezer)
    # 5 km away (under the 10 km by default): on the way home, the room preheats
    # with the others, and keeps it on a drive longer than the 30 minutes.
    hass.states.async_set("sensor.distance", "5", KM)
    await _tick(hass, freezer, 15)
    assert entry.runtime_data.arriving
    assert _state(hass) == "schedule"
    await _minutes(hass, freezer, 45)
    assert _state(hass) == "schedule"
    # Home: nobody walks in, eco 30 minutes after the return, not before.
    hass.states.async_set("person.andrei", "home")
    hass.states.async_set("sensor.distance", "0", KM)
    await _minutes(hass, freezer, 1)
    room = next(iter(entry.runtime_data.rooms.values()))
    seen = (
        hass.states.get("sensor.home_presence").state,
        entry.runtime_data.arriving,
        room._house_away,
        room._last_occupied,
        room._occupancy_wakeup,
    )
    assert seen[:3] == ("home", False, "home"), seen
    await _minutes(hass, freezer, 28)
    assert _state(hass) == "schedule"
    await _minutes(hass, freezer, 2)
    assert _state(hass) == "room_unoccupied", (seen, room._last_occupied, room._occupancy_wakeup)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_coming_home_without_preheating_also_starts_the_count_again(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Without a proximity sensor: from far straight home."""
    hass.states.async_set("binary_sensor.motion", "off")
    entry = await _setup(
        hass, freezer, occupancy_sensors=["binary_sensor.motion"], occupancy_minutes=30
    )
    await _gone_far(hass, freezer)
    hass.states.async_set("person.andrei", "home")
    await _tick(hass, freezer, 15)
    assert _state(hass) == "schedule"
    await _minutes(hass, freezer, 31)
    assert _state(hass) == "room_unoccupied"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_back_from_the_away_mode(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """The Away mode set by hand, then Auto with someone home."""
    hass.states.async_set("binary_sensor.motion", "off")
    entry = await _setup(
        hass, freezer, occupancy_sensors=["binary_sensor.motion"], occupancy_minutes=30
    )
    await _minutes(hass, freezer, 31)
    assert _state(hass) == "room_unoccupied"
    for option, minutes in (("away", 90), ("auto", 0)):
        await hass.services.async_call(
            "select",
            "select_option",
            {"entity_id": "select.home_mode", "option": option},
            blocking=True,
        )
        await _minutes(hass, freezer, minutes)
    await _tick(hass, freezer, 15)
    assert _state(hass) == "schedule"
    await _minutes(hass, freezer, 31)
    assert _state(hass) == "room_unoccupied"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_the_preheating_before_the_end_of_a_vacation_holds_the_room(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Everybody still far: the 4 hours of preheating keep the room on its schedule."""
    hass.states.async_set("binary_sensor.motion", "off")
    entry = await _setup(
        hass, freezer, occupancy_sensors=["binary_sensor.motion"], occupancy_minutes=30
    )
    await _gone_far(hass, freezer)
    end = dt_util.utcnow() + timedelta(hours=5)
    await hass.services.async_call(DOMAIN, "set_vacation", {"end": end.isoformat()}, blocking=True)
    await _minutes(hass, freezer, 30)
    assert _state(hass) == "vacation"
    await _minutes(hass, freezer, 40)
    assert entry.runtime_data.vacation_preheating(dt_util.utcnow())
    assert _state(hass) == "schedule"
    await _minutes(hass, freezer, 90)
    assert _state(hass) == "schedule"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_someone_home_all_the_time_works_as_before(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Nobody leaves: the room still goes to eco after its 30 minutes."""
    hass.states.async_set("binary_sensor.motion", "off")
    entry = await _setup(
        hass, freezer, occupancy_sensors=["binary_sensor.motion"], occupancy_minutes=30
    )
    await _minutes(hass, freezer, 31)
    assert _state(hass) == "room_unoccupied"
    await _minutes(hass, freezer, 60)
    assert _state(hass) == "room_unoccupied"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_restart_while_gone_then_the_return(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Restarted while everybody is far: the return still starts the count again."""
    hass.states.async_set("binary_sensor.motion", "off")
    entry = await _setup(
        hass, freezer, occupancy_sensors=["binary_sensor.motion"], occupancy_minutes=30
    )
    await _gone_far(hass, freezer)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await _tick(hass, freezer, 15)
    assert _state(hass) == "presence_far"
    hass.states.async_set("person.andrei", "home")
    await _tick(hass, freezer, 15)
    assert _state(hass) == "schedule"
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
