"""The calendar and the workdays of the house."""

from __future__ import annotations

import logging
from collections.abc import Iterable
from datetime import date, datetime, time, timedelta

from homeassistant.const import (
    STATE_ON,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .const import (
    CALENDAR_DAYS,
    CONF_CALENDAR,
    CONF_DAY_BOUNDARY,
    CONF_WORKDAY_SENSOR,
)
from .util import (
    calendar_moment,
    call_service,
    from_iso,
    parse_clock,
    valid,
)

_LOGGER = logging.getLogger(__name__.rsplit(".", 1)[0] + ".house")


class HouseCalendar:
    """The calendar and the workdays of the house."""

    # ------------------------------------------------------------------
    # Calendar / workday
    # ------------------------------------------------------------------
    def _update_calendar(self) -> None:
        """Read the current calendar event (profile or level name)."""
        calendar = self.options.get(CONF_CALENDAR)
        self.calendar_message = None
        self.calendar_end = None
        if not calendar:
            return
        state = self.hass.states.get(calendar)
        if state is not None and state.state == STATE_ON:
            message = state.attributes.get("message")
            self.calendar_message = str(message).strip() if message else None
            self.calendar_end = from_iso(state.attributes.get("end_time"))

    async def _async_refresh_calendar(self) -> None:
        """Read the calendar events from the start of today to the next days.

        An event titled with a profile name selects it for the whole schedule
        day it covers part of, today and the coming days alike, so the plan
        and the optimal start match what happens on that day.
        """
        calendar = self.options.get(CONF_CALENDAR)
        if not calendar or not self.hass.services.has_service("calendar", "get_events"):
            self.calendar_events = []
            return
        now = dt_util.now()
        boundary = timedelta(minutes=self.day_boundary_minutes)
        # From the start of the schedule day before now: before the first time of
        # today's schedule, the last slot of yesterday's profile still applies.
        day_start = (
            datetime.combine(
                (now - boundary).date() - timedelta(days=1), time(0), tzinfo=now.tzinfo
            )
            + boundary
        )
        try:
            response = await call_service(
                self.hass,
                "calendar",
                "get_events",
                {
                    "start_date_time": day_start.isoformat(),
                    "end_date_time": (day_start + timedelta(days=CALENDAR_DAYS + 1)).isoformat(),
                },
                target={"entity_id": calendar},
                return_response=True,
            )
        except (HomeAssistantError, ValueError) as err:
            _LOGGER.debug("calendar.get_events failed: %s", err)
            return
        events: list[tuple[datetime, datetime, str]] = []
        for item in ((response or {}).get(calendar) or {}).get("events") or []:
            start, end = calendar_moment(item.get("start")), calendar_moment(item.get("end"))
            summary = str(item.get("summary") or "").strip()
            if start is not None and end is not None and summary:
                events.append((start, end, summary))
        self.calendar_events = sorted(events)

    def calendar_profile(self, day: date, profiles: Iterable[str]) -> str | None:
        """Profile named by a calendar event that covers part of a schedule day."""
        names = {name.lower() for name in profiles}
        boundary = timedelta(minutes=self.day_boundary_minutes)
        zone = dt_util.get_default_time_zone()
        start = datetime.combine(day, time(0), tzinfo=zone) + boundary
        end = datetime.combine(day + timedelta(days=1), time(0), tzinfo=zone) + boundary
        for event_start, event_end, summary in self.calendar_events:
            if summary.lower() in names and event_start < end and event_end > start:
                return summary.lower()
        return None

    def is_workday(self, day: date) -> bool:
        """Return whether a day is a workday."""
        today = dt_util.now().date()  # local calendar day
        sensor = self.options.get(CONF_WORKDAY_SENSOR)
        if sensor and day == today:
            state = self.hass.states.get(sensor)
            if valid(state):
                return state.state == STATE_ON  # type: ignore[union-attr]
        cached = self.workday_cache.get(day.isoformat())
        if cached is not None:
            return cached
        return day.weekday() < 5

    async def _async_refresh_workdays(self, *, force: bool = False) -> None:
        """Ask the Workday integration about the next days (holidays).

        Days already known are asked about again once a day, and at once when the
        Workday sensor changes, so an edited holiday list is seen."""
        sensor = self.options.get(CONF_WORKDAY_SENSOR)
        if not sensor or not self.hass.services.has_service("workday", "check_date"):
            return
        today = dt_util.now().date()  # local calendar day
        again = force or self._workdays_read != today
        # Yesterday too: before the first time of today's schedule, the last slot
        # of yesterday's profile still applies, and a holiday picks that profile.
        for offset in range(-1, CALENDAR_DAYS):
            day = today + timedelta(days=offset)
            key = day.isoformat()
            if key in self.workday_cache and not again:
                continue
            try:
                response = await call_service(
                    self.hass,
                    "workday",
                    "check_date",
                    {"check_date": day},
                    target={"entity_id": sensor},
                    return_response=True,
                )
            except (HomeAssistantError, ValueError) as err:
                _LOGGER.debug("workday.check_date failed: %s", err)
                return
            result = (response or {}).get(sensor, {})
            if isinstance(result, dict) and "workday" in result:
                self.workday_cache[key] = bool(result["workday"])
        self._workdays_read = today
        # Drop old days (yesterday is kept).
        yesterday = (today - timedelta(days=1)).isoformat()
        for key in [k for k in self.workday_cache if k < yesterday]:
            del self.workday_cache[key]

    @property
    def day_boundary_minutes(self) -> int:
        """Return the schedule day boundary in minutes."""
        boundary = parse_clock(self.options[CONF_DAY_BOUNDARY])
        return boundary.hour * 60 + boundary.minute
