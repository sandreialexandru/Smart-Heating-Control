"""A window sensor lost (unavailable, unknown, missing) while the window is open."""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.advanced_climate.window import LOST_HOLD, WindowSensors
from tests.ha.test_ha_devices import _house, _room, _tick, _unload

T0 = datetime(2026, 11, 2, 8, 0, tzinfo=UTC)
WIN = "binary_sensor.window"
DOOR = "binary_sensor.door"
TRV = {
    "hvac_modes": ["heat", "off"],
    "current_temperature": 19.0,
    "temperature": 17.0,
    "min_temp": 5.0,
    "max_temp": 30.0,
}


def _at(minutes: float) -> datetime:
    return T0 + timedelta(minutes=minutes)


# ---------------------------------------------------------------------------
# The rule on its own
# ---------------------------------------------------------------------------
def test_lost_while_open_holds_for_five_minutes() -> None:
    sensors = WindowSensors()
    assert timedelta(minutes=5) == LOST_HOLD
    assert sensors.update(T0, {"a": True}) == (True, None)
    assert sensors.update(_at(10), {"a": None}) == (True, _at(15))
    # Read again meanwhile: the time counts from the loss, not from the last look.
    assert sensors.update(_at(14.9), {"a": None}) == (True, _at(15))
    assert sensors.update(_at(15), {"a": None}) == (False, None)
    # And it does not start again by itself.
    assert sensors.update(_at(16), {"a": None}) == (False, None)


def test_lost_while_closed_or_never_seen_is_closed() -> None:
    sensors = WindowSensors()
    assert sensors.update(T0, {"a": False, "b": None}) == (False, None)
    assert sensors.update(_at(1), {"a": None, "b": None}) == (False, None)


def test_back_closed_ends_the_hold_and_a_new_loss_stays_closed() -> None:
    sensors = WindowSensors()
    sensors.update(T0, {"a": True})
    sensors.update(_at(1), {"a": None})
    assert sensors.update(_at(2), {"a": False}) == (False, None)
    assert sensors.update(_at(3), {"a": None}) == (False, None)


def test_back_open_gives_the_next_loss_its_own_time() -> None:
    sensors = WindowSensors()
    sensors.update(T0, {"a": True})
    sensors.update(_at(1), {"a": None})
    assert sensors.update(_at(5), {"a": True}) == (True, None)
    assert sensors.update(_at(6), {"a": None}) == (True, _at(11))


def test_several_sensors() -> None:
    sensors = WindowSensors()
    sensors.update(T0, {"a": True, "b": True})
    # One lost, one really open: open, nothing to wait for.
    assert sensors.update(_at(1), {"a": None, "b": True}) == (True, None)
    # The other closes: only the lost one is left, from its own loss.
    assert sensors.update(_at(3), {"a": None, "b": False}) == (True, _at(6))
    sensors.update(_at(4), {"a": None, "b": True})
    # Both lost: until the last one ends.
    assert sensors.update(_at(5), {"a": None, "b": None}) == (True, _at(10))
    assert sensors.update(_at(6), {"a": None, "b": None}) == (True, _at(10))
    assert sensors.update(_at(10), {"a": None, "b": None}) == (False, None)


def test_random_readings_against_the_rule_written_plainly() -> None:
    """Open = one reports open, or was lost while open less than 5 minutes ago."""
    rng = random.Random(9)
    for _ in range(300):
        sensors = WindowSensors()
        history: dict[str, list[tuple[datetime, bool | None]]] = {"a": [], "b": [], "c": []}
        now = T0
        for _step in range(60):
            now += timedelta(seconds=rng.choice([1, 20, 60, 150, 299, 300, 301]))
            readings = {eid: rng.choice([True, False, None, None]) for eid in history}
            for eid, value in readings.items():
                history[eid].append((now, value))
            expected = False
            for seen in history.values():
                lost_at = None
                for at, value in reversed(seen):
                    if value is not None:
                        expected |= value and (lost_at is None or now - lost_at < LOST_HOLD)
                        break
                    lost_at = at
            is_open, until = sensors.update(now, readings)
            assert is_open == expected
            assert until is None or now < until <= now + LOST_HOLD
            assert (until is not None) == (is_open and True not in readings.values())


# ---------------------------------------------------------------------------
# In a room
# ---------------------------------------------------------------------------
async def _open_room(hass: HomeAssistant, freezer: FrozenDateTimeFactory, **room: object):
    """A TRV room heating to 21 whose window has been open for a while."""
    hass.states.async_set(WIN, "off")
    hass.states.async_set(DOOR, "off")
    hass.states.async_set("climate.trv", "heat", TRV)
    async_mock_service(hass, "climate", "set_hvac_mode")
    calls = async_mock_service(hass, "climate", "set_temperature")
    options = room.pop("house", {})
    data = {
        "source": "climate",
        "climates": ["climate.trv"],
        "command_mode": "temperature",
        "window_sensors": [WIN],
        **room,
    }
    entry = await _house(hass, freezer, [("Office", data)], **options)
    office = _room(entry, "Office")
    assert not office.window_open
    hass.states.async_set(WIN, "on")
    await _tick(hass, freezer, 61)
    await _tick(hass, freezer, 1)
    return entry, office, calls


async def _set(hass: HomeAssistant, freezer: FrozenDateTimeFactory, entity: str, state: str | None):
    if state is None:
        hass.states.async_remove(entity)
    else:
        hass.states.async_set(entity, state)
    await _tick(hass, freezer, 1)


@pytest.mark.parametrize("lost", ["unavailable", "unknown", None])
async def test_the_room_stays_on_the_window_then_heats(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, lost: str | None
) -> None:
    """5 minutes and the close delay, without any other event."""
    # A check every hour: only the room's own timer can end it on time.
    entry, room, calls = await _open_room(hass, freezer, house={"reevaluation_minutes": 60})
    assert room.window_open
    assert calls[-1].data["temperature"] == 7.0
    sent = len(calls)
    await _set(hass, freezer, WIN, lost)
    await _tick(hass, freezer, 290)  # 4:51
    assert room.window_open and room._window_sensor_open()
    await _tick(hass, freezer, 11)  # 5:02: the close delay started
    assert room.window_open and not room._window_sensor_open()
    assert {c.data["temperature"] for c in calls[sent:]} <= {7.0}
    await _tick(hass, freezer, 31)
    assert not room.window_open
    await _tick(hass, freezer, 1)
    assert room.decision.rule == "schedule"
    assert calls[-1].data["temperature"] == 21.0
    # Back, still open: a window opened again, after the open delay.
    await _set(hass, freezer, WIN, "on")
    assert not room.window_open
    await _tick(hass, freezer, 61)
    assert room.window_open
    await _unload(hass, entry)


async def test_back_closed_heats_after_the_close_delay(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, room, calls = await _open_room(hass, freezer)
    await _set(hass, freezer, WIN, "unavailable")
    await _tick(hass, freezer, 60)
    await _set(hass, freezer, WIN, "off")
    assert room.window_open
    await _tick(hass, freezer, 31)
    await _tick(hass, freezer, 1)
    assert not room.window_open
    assert calls[-1].data["temperature"] == 21.0
    await _unload(hass, entry)


async def test_a_flapping_sensor_keeps_the_window_open_and_its_alert_time(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, room, calls = await _open_room(hass, freezer)
    opened, sent = room.window.opened_at, len(calls)
    for _ in range(6):
        await _set(hass, freezer, WIN, "unavailable")
        await _tick(hass, freezer, 200)
        await _set(hass, freezer, WIN, "unknown")
        await _tick(hass, freezer, 60)
        await _set(hass, freezer, WIN, "on")
        await _tick(hass, freezer, 60)
        assert room.window_open
    assert room.window.opened_at == opened
    assert {c.data["temperature"] for c in calls[sent:]} <= {7.0}
    await _unload(hass, entry)


async def test_a_closed_window_lost_changes_nothing(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, room, calls = await _open_room(hass, freezer)
    await _set(hass, freezer, WIN, "off")
    # Lost inside the close delay: it was seen closed, the delay goes on.
    await _set(hass, freezer, WIN, "unavailable")
    await _tick(hass, freezer, 30)
    assert not room.window_open
    for _ in range(8):
        await _tick(hass, freezer, 60)
        assert not room.window_open
    assert calls[-1].data["temperature"] == 21.0
    await _unload(hass, entry)


async def test_a_linked_sensor_lost_next_to_one_that_reports(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry, room, _calls = await _open_room(hass, freezer, linked_window_sensors=[DOOR])
    await _set(hass, freezer, DOOR, "on")
    await _set(hass, freezer, DOOR, "unavailable")
    await _tick(hass, freezer, 120)
    # The room's own window closes: the door, lost while open, still counts.
    await _set(hass, freezer, WIN, "off")
    await _tick(hass, freezer, 60)
    assert room.window_open
    await _tick(hass, freezer, 130)
    await _tick(hass, freezer, 31)
    assert not room.window_open
    await _unload(hass, entry)


async def test_lost_while_the_windows_are_ignored(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Warm outside: not counted; the 5 minutes run from the loss all the same."""
    hass.states.async_set("sensor.outdoor", "22", {"unit_of_measurement": "°C"})
    entry, room, _calls = await _open_room(
        hass, freezer, house={"outdoor_sensor": "sensor.outdoor", "window_ignore_above": 18}
    )
    assert entry.runtime_data.windows_ignored and not room.window_open
    await _set(hass, freezer, WIN, "unavailable")
    await _tick(hass, freezer, 320)
    hass.states.async_set("sensor.outdoor", "5", {"unit_of_measurement": "°C"})
    await _tick(hass, freezer, 61)
    assert not entry.runtime_data.windows_ignored
    await _tick(hass, freezer, 61)
    assert not room.window_open
    await _unload(hass, entry)


async def test_unavailable_at_the_start_is_closed(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """After a restart nothing is known of the sensor: the room heats, as before."""
    hass.states.async_set(WIN, "unavailable")
    hass.states.async_set("climate.trv", "heat", TRV)
    async_mock_service(hass, "climate", "set_temperature")
    data = {
        "source": "climate",
        "climates": ["climate.trv"],
        "command_mode": "temperature",
        "window_sensors": [WIN],
    }
    entry = await _house(hass, freezer, [("Office", data)])
    room = _room(entry, "Office")
    await _tick(hass, freezer, 120)
    assert not room.window_open and room.decision.rule == "schedule"
    await _unload(hass, entry)
