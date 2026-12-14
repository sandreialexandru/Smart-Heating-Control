"""Raise when occupied (#105), in a running house.

A room that is set to *Raise when occupied* stays on its schedule (sleep here,
day and night) until someone has been present without a break for *Raise after
presence of*; it then takes the chosen level (home), until nobody was seen for
*Back to the schedule after no presence for*. Over a restart nothing is kept.
"""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.advanced_climate.const import SUBENTRY_ROOM
from tests.ha.test_forms_translated import NUMBER_LIMITS, _check, _house
from tests.ha.test_ha_config_flow import _keys, _until
from tests.ha.test_ha_setup import _setup, _tick

SLEEP_ALL_DAY = "workday: 00:00 sleep\nweekend: 00:00 sleep"
RAISE = {
    "occupancy_sensors": ["binary_sensor.presence"],
    "occupancy_mode": "raise_when_occupied",
    "occupied_level": "home",
    "occupied_minutes": 5,
    "occupied_end_minutes": 30,
    "schedule": SLEEP_ALL_DAY,
}


def _decision(hass: HomeAssistant) -> tuple[str, str | None]:
    state = hass.states.get("sensor.bedroom_decision")
    return state.state, state.attributes.get("preset")


async def _minutes(hass: HomeAssistant, freezer: FrozenDateTimeFactory, n: float) -> None:
    for _ in range(int(n)):
        await _tick(hass, freezer, 60)


async def _start(hass, freezer, presence: str = "off", **extra):
    hass.states.async_set("binary_sensor.presence", presence)
    entry = await _setup(hass, freezer, **{**RAISE, **extra})
    await _tick(hass, freezer, 15)
    return entry


async def _end(hass: HomeAssistant, entry) -> None:
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_stay_raises_the_room_and_it_goes_back_after_the_empty_time(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _start(hass, freezer)
    assert _decision(hass) == ("schedule", "sleep")
    hass.states.async_set("binary_sensor.presence", "on")
    # The count starts at the evaluation after the change (a second later at
    # home; here at the next minute of the test): 5 minutes from there.
    await _minutes(hass, freezer, 5)
    assert _decision(hass) == ("schedule", "sleep")
    await _minutes(hass, freezer, 2)
    assert _decision(hass) == ("room_occupied", "home")
    decision = hass.states.get("sensor.bedroom_decision")
    assert decision.attributes["reason_key"] == "occupied"
    assert decision.attributes["reason_params"] == {"preset": "home", "schedule": "sleep"}
    # An hour of presence: still raised. Then the room is left.
    await _minutes(hass, freezer, 60)
    assert _decision(hass) == ("room_occupied", "home")
    hass.states.async_set("binary_sensor.presence", "off")
    await _minutes(hass, freezer, 29)
    assert _decision(hass) == ("room_occupied", "home")
    await _minutes(hass, freezer, 2)
    assert _decision(hass) == ("schedule", "sleep")
    await _end(hass, entry)


async def test_a_short_visit_does_not_raise_and_a_break_starts_the_count_again(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _start(hass, freezer)
    for _ in range(3):
        hass.states.async_set("binary_sensor.presence", "on")
        await _minutes(hass, freezer, 3)
        hass.states.async_set("binary_sensor.presence", "off")
        await _minutes(hass, freezer, 1)
        assert _decision(hass) == ("schedule", "sleep")
    await _end(hass, entry)


async def test_coming_back_while_raised_keeps_it_raised(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Out for 10 minutes and back: no new count, the empty time starts again."""
    entry = await _start(hass, freezer, presence="on")
    await _minutes(hass, freezer, 6)
    assert _decision(hass) == ("room_occupied", "home")
    hass.states.async_set("binary_sensor.presence", "off")
    await _minutes(hass, freezer, 10)
    hass.states.async_set("binary_sensor.presence", "on")
    await _minutes(hass, freezer, 1)
    assert _decision(hass) == ("room_occupied", "home")
    hass.states.async_set("binary_sensor.presence", "off")
    await _minutes(hass, freezer, 25)
    assert _decision(hass) == ("room_occupied", "home")
    await _minutes(hass, freezer, 6)
    assert _decision(hass) == ("schedule", "sleep")
    await _end(hass, entry)


async def test_a_sensor_that_becomes_unavailable_ends_the_presence(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _start(hass, freezer, presence="on")
    await _minutes(hass, freezer, 6)
    assert _decision(hass) == ("room_occupied", "home")
    hass.states.async_set("binary_sensor.presence", "unavailable")
    await _minutes(hass, freezer, 31)
    assert _decision(hass) == ("schedule", "sleep")
    await _end(hass, entry)


async def test_a_restart_keeps_nothing(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Raised, then a restart with nobody there: sleep, not home."""
    entry = await _start(hass, freezer, presence="on")
    await _minutes(hass, freezer, 6)
    assert _decision(hass) == ("room_occupied", "home")
    hass.states.async_set("binary_sensor.presence", "off")
    await _minutes(hass, freezer, 1)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    assert _decision(hass) == ("schedule", "sleep")
    # Someone in the room during the restart: counted from the start, raised after 5 minutes.
    hass.states.async_set("binary_sensor.presence", "on")
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    assert _decision(hass) == ("schedule", "sleep")
    await _minutes(hass, freezer, 6)
    assert _decision(hass) == ("room_occupied", "home")
    await _end(hass, entry)


async def test_a_warmer_schedule_is_left_alone(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The day (home): someone in the room changes nothing."""
    entry = await _start(hass, freezer, presence="on", schedule="workday: 00:00 home")
    await _minutes(hass, freezer, 10)
    assert _decision(hass) == ("schedule", "home")
    await _end(hass, entry)


async def test_window_away_and_a_manual_change_come_first(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("binary_sensor.window", "off")
    entry = await _start(
        hass, freezer, presence="on", window_sensors=["binary_sensor.window"], window_open_delay=0
    )
    await _minutes(hass, freezer, 6)
    assert _decision(hass) == ("room_occupied", "home")
    hass.states.async_set("binary_sensor.window", "on")
    await _minutes(hass, freezer, 1)
    assert _decision(hass)[0] == "window_open"
    hass.states.async_set("binary_sensor.window", "off")
    await _minutes(hass, freezer, 2)
    assert _decision(hass) == ("room_occupied", "home")
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.home_mode", "option": "away"},
        blocking=True,
    )
    await _minutes(hass, freezer, 1)
    assert _decision(hass)[0] == "house_away"
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.home_mode", "option": "auto"},
        blocking=True,
    )
    await _minutes(hass, freezer, 1)
    assert _decision(hass) == ("room_occupied", "home")
    await _end(hass, entry)


async def test_the_lower_mode_still_lowers(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """The same sensor in a room left on Lower when empty: eco, never raised."""
    entry = await _start(
        hass,
        freezer,
        occupancy_mode="lower_when_empty",
        occupancy_minutes=30,
        schedule="workday: 00:00 home",
    )
    await _minutes(hass, freezer, 31)
    assert _decision(hass)[0] == "room_unoccupied"
    hass.states.async_set("binary_sensor.presence", "on")
    await _minutes(hass, freezer, 10)
    assert _decision(hass) == ("schedule", "home")
    await _end(hass, entry)


async def test_the_forms(hass: HomeAssistant) -> None:
    """The occupancy page after the sensors; the raise page only for that choice."""
    entry = _house(hass, {"persons": ["person.andrei"], "nearby_zones": []})
    rooms = hass.config_entries.subentries
    seen: set[str] = set()
    result = await rooms.async_init(
        (entry.entry_id, SUBENTRY_ROOM), context={"source": SOURCE_USER}
    )
    result = await rooms.async_configure(result["flow_id"], {"name": "Study", "source": "switch"})
    result = await rooms.async_configure(result["flow_id"], {"switches": ["switch.study"]})
    result = await _until(hass, result, rooms, stop={"sensors"})
    result = await rooms.async_configure(
        result["flow_id"],
        {"temperature_sensors": ["sensor.room"], "occupancy_sensors": ["binary_sensor.presence"]},
    )
    # The mode first; the sensors details have nothing to ask here and are skipped.
    assert result["step_id"] == "occupancy"
    _check(result, ("config_subentries", "room"), seen)
    assert _keys(result) == {"occupancy_mode"}
    result = await rooms.async_configure(
        result["flow_id"], {"occupancy_mode": "raise_when_occupied"}
    )
    assert result["step_id"] == "occupancy_raise"
    _check(result, ("config_subentries", "room"), seen)
    assert _keys(result) == {"occupied_level", "occupied_minutes", "occupied_end_minutes"}
    levels = next(
        field.config["options"]
        for marker, field in result["data_schema"].schema.items()
        if str(marker) == "occupied_level"
    )
    assert "away" not in levels
    assert "home" in levels
    result = await rooms.async_configure(
        result["flow_id"],
        {"occupied_level": "comfort", "occupied_minutes": 3, "occupied_end_minutes": 20},
    )
    assert result["step_id"] == "windows"
    result = await _until(hass, result, rooms, stop=set())
    assert result["type"] is FlowResultType.CREATE_ENTRY
    sub = next(s for s in entry.subentries.values() if s.title == "Study")
    data = sub.data
    assert data["occupancy_mode"] == "raise_when_occupied"
    assert (data["occupied_level"], data["occupied_minutes"], data["occupied_end_minutes"]) == (
        "comfort",
        3,
        20,
    )
    # Opened again: the delays of Lower when empty are not asked any more.
    result = await _reopen(hass, entry, sub)
    result = await rooms.async_configure(
        result["flow_id"],
        {"temperature_sensors": ["sensor.room"], "occupancy_sensors": ["binary_sensor.presence"]},
    )
    assert result["step_id"] == "occupancy"
    # Back to Lower when empty: its delays, not the raise page.
    result = await rooms.async_configure(result["flow_id"], {"occupancy_mode": "lower_when_empty"})
    assert result["step_id"] == "occupancy_lower"
    _check(result, ("config_subentries", "room"), seen)
    assert _keys(result) == {"occupancy_minutes", "occupancy_return_minutes"}
    result = await rooms.async_configure(
        result["flow_id"], {"occupancy_minutes": 30, "occupancy_return_minutes": 0}
    )
    assert result["step_id"] == "windows"
    # Without occupancy sensors there is no occupancy page at all.
    result = await _reopen(hass, entry, sub)
    result = await rooms.async_configure(
        result["flow_id"], {"temperature_sensors": ["sensor.room"], "occupancy_sensors": []}
    )
    assert result["step_id"] == "windows"


async def _reopen(hass: HomeAssistant, entry, sub) -> dict:
    """The room opened again, up to its sensors."""
    rooms = hass.config_entries.subentries
    result = await entry.start_subentry_reconfigure_flow(hass, sub.subentry_id)
    result = await rooms.async_configure(result["flow_id"], {"name": "Study", "source": "switch"})
    result = await rooms.async_configure(result["flow_id"], {"switches": ["switch.study"]})
    return await _until(hass, result, rooms, stop={"sensors"})


def test_the_limits_of_the_new_fields() -> None:
    """Listed with the others, so the guide and the configurator show the same."""
    assert NUMBER_LIMITS[("occupancy_lower", "occupancy_minutes")] == (1.0, 720.0, 1.0, "min")
    assert NUMBER_LIMITS[("occupancy_lower", "occupancy_return_minutes")] == (0.0, 60.0, 1.0, "min")
    assert NUMBER_LIMITS[("occupancy_raise", "occupied_minutes")] == (0.0, 60.0, 1.0, "min")
    assert NUMBER_LIMITS[("occupancy_raise", "occupied_end_minutes")] == (1.0, 720.0, 1.0, "min")
