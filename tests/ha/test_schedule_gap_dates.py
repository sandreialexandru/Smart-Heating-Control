"""The alert of days without a profile looks at the coming dates (#47).

A room may get its profile only from calendar events (its own profiles off):
those days are covered. The setup is Monday 2026-10-12, 12:00 local; the
calendar is read for today and the next 7 days.
"""

from __future__ import annotations

from datetime import date, timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, SupportsResponse
from pytest_homeassistant_custom_component.common import async_mock_service

from tests.ha.test_ha_setup import _setup, _tick

OFF = {
    "workday": {"days": "workday", "enabled": False},
    "weekend": {"days": "weekend", "enabled": False},
}


def _gap(house, room) -> dict | None:
    alert = house.active_alerts.get(f"schedule_gap_{room.id}")
    return alert["params"] if alert else None


async def test_days_covered_by_calendar_events_are_no_gap(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    hass.states.async_set("calendar.home", "off", {})
    first = date(2026, 10, 12)
    events = [
        {
            "start": (first + timedelta(days=i)).isoformat(),
            "end": (first + timedelta(days=i + 1)).isoformat(),
            "summary": "workday",
        }
        for i in range(8)
        if i != 2  # Wednesday 14 has no event
    ]
    async_mock_service(
        hass,
        "calendar",
        "get_events",
        response={"calendar.home": {"events": events}},
        supports_response=SupportsResponse.ONLY,
    )
    entry = await _setup(
        hass, freezer, house_options={"calendar": "calendar.home"}, profile_days=OFF
    )
    house = entry.runtime_data
    room = next(iter(house.rooms.values()))
    await _tick(hass, freezer, 15)
    assert hass.states.get("sensor.bedroom_decision").attributes["profile"] == "workday"
    assert _gap(house, room) == {"days": ["wed"], "dates": ["2026-10-14"]}

    # The missing day gets its event: no gap any more.
    events.append({"start": "2026-10-14", "end": "2026-10-15", "summary": "workday"})
    await house._async_refresh_calendar()
    await _tick(hass, freezer, 15)
    assert _gap(house, room) is None
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_without_a_calendar_the_coming_days_of_the_week(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    days = {
        "workday": {"days": "workday", "enabled": True},
        "weekend": {"days": "weekend", "enabled": False},
    }
    entry = await _setup(hass, freezer, profile_days=days)
    house = entry.runtime_data
    room = next(iter(house.rooms.values()))
    await _tick(hass, freezer, 15)
    assert _gap(house, room) == {"days": ["sat", "sun"], "dates": ["2026-10-17", "2026-10-18"]}
    assert await hass.config_entries.async_unload(entry.entry_id)
