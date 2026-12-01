"""*Next now* (#58): the schedule of a room moves on to its next level early.

Monday 12:00 local (the setup): the workday is home until 22:00, then sleep,
then home at 06:00. The schedule moved on is still the schedule: the rules
above it (presence, mode, window) still apply.
"""

from __future__ import annotations

from datetime import datetime

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components.advanced_climate.const import DOMAIN
from tests.ha.test_ha_setup import _setup, _tick

DECISION = "sensor.bedroom_decision"


def _attrs(hass: HomeAssistant) -> dict:
    return hass.states.get(DECISION).attributes


def _local(text: str) -> datetime:
    return dt_util.parse_datetime(text).astimezone(dt_util.get_default_time_zone())


async def _advance(hass: HomeAssistant, cancel: bool = False) -> None:
    await hass.services.async_call(
        DOMAIN, "advance_schedule", {"room": "Bedroom", "cancel": cancel}, blocking=True
    )
    await hass.async_block_till_done()


async def test_next_now_until_the_change_then_the_schedule(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    a = _attrs(hass)
    assert a["preset"] == "home" and a["can_advance"] is True and a["advance"] is None
    assert _local(a["next_change"]).hour == 22

    await _advance(hass)
    a = _attrs(hass)
    assert hass.states.get(DECISION).state == "schedule"
    assert a["preset"] == "sleep"
    assert _local(a["advance"]["until"]).hour == 22 and a["advance"]["preset"] == "sleep"
    assert a["can_advance"] is False
    # The next change is the one after the skipped one: home at 06:00 tomorrow.
    nxt = _local(a["next_change"])
    assert (nxt.day, nxt.hour, a["next_preset"]) == (13, 6, "home")
    # The plan starts on sleep and has no change at 22:00.
    assert a["plan"][0]["preset"] == "sleep"
    assert all(_local(p["at"]).hour != 22 for p in a["plan"][1:])

    # Kept over a restart.
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await _tick(hass, freezer, 15)
    assert _attrs(hass)["preset"] == "sleep" and _attrs(hass)["advance"] is not None

    # 22:00 comes: the schedule is sleep by itself, the move ends without a jump.
    await _tick(hass, freezer, 10 * 3600)
    a = _attrs(hass)
    assert a["advance"] is None and a["preset"] == "sleep"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_cancel_goes_back_to_the_schedule(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    await _advance(hass)
    assert _attrs(hass)["preset"] == "sleep"
    await _advance(hass, cancel=True)
    a = _attrs(hass)
    assert a["preset"] == "home" and a["advance"] is None and a["can_advance"] is True
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_the_rules_above_the_schedule_still_apply(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    await _advance(hass)
    hass.states.async_set("person.andrei", "not_home")
    await _tick(hass, freezer, 11 * 60)  # the departure delay (10 minutes by default)
    assert hass.states.get(DECISION).state == "presence_far"
    hass.states.async_set("person.andrei", "home")
    await _tick(hass, freezer, 60)
    a = _attrs(hass)
    assert hass.states.get(DECISION).state == "schedule" and a["preset"] == "sleep"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_refused_when_the_room_does_not_follow_its_schedule(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.home_mode", "option": "away"},
        blocking=True,
    )
    await _tick(hass, freezer, 15)
    assert _attrs(hass)["can_advance"] is False
    with pytest.raises(ServiceValidationError):
        await _advance(hass)
    assert _attrs(hass)["advance"] is None
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_new_schedule_ends_the_move(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    await _advance(hass)
    await hass.services.async_call(
        DOMAIN,
        "set_schedule",
        {
            "room": "Bedroom",
            "profiles": {
                "workday": [
                    {"time": "00:00", "preset": "sleep"},
                    {"time": "06:00", "preset": "home"},
                    {"time": "21:00", "preset": "sleep"},
                ]
            },
        },
        blocking=True,
    )
    await _tick(hass, freezer, 15)
    a = _attrs(hass)
    assert a["advance"] is None and a["preset"] == "home"
    assert _local(a["next_change"]).hour == 21
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_automatic_also_ends_the_move(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Automatic is back to the schedule as it is: the manual change and the move end."""
    entry = await _setup(hass, freezer)
    await _tick(hass, freezer, 15)
    await _advance(hass)
    await hass.services.async_call(
        DOMAIN, "set_override", {"room": "Bedroom", "preset": "comfort"}, blocking=True
    )
    await _tick(hass, freezer, 15)
    assert hass.states.get(DECISION).state == "manual_override"
    await hass.services.async_call(DOMAIN, "clear_override", {"room": "Bedroom"}, blocking=True)
    await _tick(hass, freezer, 15)
    a = _attrs(hass)
    assert hass.states.get(DECISION).state == "schedule"
    assert a["advance"] is None and a["preset"] == "home"

    # The same from the house button (every room).
    await _advance(hass)
    house = entry.runtime_data
    await house.async_clear_overrides()
    await _tick(hass, freezer, 15)
    assert _attrs(hass)["advance"] is None and _attrs(hass)["preset"] == "home"
    assert await hass.config_entries.async_unload(entry.entry_id)
