"""Before the first time of today's schedule, the last slot of yesterday's profile
applies: a holiday of the Workday integration and a calendar event of yesterday
are still known after midnight (2.7.3rc18).
"""

from __future__ import annotations

from datetime import date

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.util import dt as dt_util

from tests.ha.test_ha_setup import _setup, _tick

MONDAY = date(2026, 10, 12)  # the day _setup starts on, at 12:00 local time
TUESDAY = date(2026, 10, 13)
# Workdays end in eco; the other days end in sleep. Both start at 06:00.
SCHEDULE = "workday: 06:00 home, 22:00 eco\nweekend: 06:00 home, 22:00 sleep"


def _preset(hass: HomeAssistant) -> str | None:
    return hass.states.get("sensor.bedroom_decision").attributes.get("preset")


async def test_a_holiday_yesterday_still_gives_its_night_after_midnight(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    holidays = {MONDAY.isoformat()}

    async def check_date(call: ServiceCall) -> dict:
        day = call.data["check_date"].isoformat()
        return {"binary_sensor.workday": {"workday": day not in holidays}}

    hass.services.async_register(
        "workday", "check_date", check_date, supports_response=SupportsResponse.ONLY
    )
    hass.states.async_set("binary_sensor.workday", "off")
    entry = await _setup(
        hass,
        freezer,
        house_options={"workday_sensor": "binary_sensor.workday"},
        schedule=SCHEDULE,
    )
    house = entry.runtime_data
    assert house.is_workday(MONDAY) is False
    # To Tuesday 03:00, before the first time of Tuesday's schedule (the room
    # sensor keeps reporting, so it is not taken as failed).
    for hour in range(15):
        hass.states.async_set(
            "sensor.room_temp", "18.1" if hour % 2 else "18.0", {"unit_of_measurement": "°C"}
        )
        await _tick(hass, freezer, 3600)
    hass.states.async_set("binary_sensor.workday", "on")
    await _tick(hass, freezer, 60)
    assert dt_util.now().date() == TUESDAY
    assert house.workday_cache.get(MONDAY.isoformat()) is False  # kept after midnight
    assert _preset(hass) == "sleep"  # the night of the holiday, not eco of a workday
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_a_calendar_event_of_yesterday_is_still_read_after_midnight(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("calendar.home", "off", {})
    events: list[dict] = []

    async def get_events(call: ServiceCall) -> dict:
        start = dt_util.parse_datetime(str(call.data["start_date_time"]))
        end = dt_util.parse_datetime(str(call.data["end_date_time"]))
        shown = [
            e
            for e in events
            if dt_util.parse_datetime(e["start"]) < end and dt_util.parse_datetime(e["end"]) > start
        ]
        return {"calendar.home": {"events": shown}}

    hass.services.async_register(
        "calendar", "get_events", get_events, supports_response=SupportsResponse.ONLY
    )
    entry = await _setup(hass, freezer, house_options={"calendar": "calendar.home"})
    house = entry.runtime_data
    room = next(iter(house.rooms.values()))
    name = min(room.schedule.profiles)
    events.append(
        {"start": "2026-10-12T09:00:00+03:00", "end": "2026-10-12T10:00:00+03:00", "summary": name}
    )
    # To Tuesday 03:00: Monday's event ended the day before.
    for _ in range(15):
        await _tick(hass, freezer, 3600)
    await house._async_refresh_calendar()
    assert dt_util.now().date() == TUESDAY
    assert room._day_info(MONDAY)[1] == name
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
