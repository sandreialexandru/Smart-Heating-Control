"""The schedule of the room: the day, the advance to the next level, the plan, the calendar and the valve exercise."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.const import (
    STATE_ON,
)
from homeassistant.util import dt as dt_util

from .const import (
    CALENDAR_DAYS,
    CONF_HELPER_OFF_PRESET,
    CONF_HELPER_ON_PRESET,
    CONF_SCHEDULE_HELPER,
    CONF_SCHEDULE_SOURCE,
    CONF_SOLAR_OFFSET,
    CONF_VALVE_DAY,
    CONF_VALVE_EXERCISE,
    CONF_VALVE_TIME,
    PRESET_FROST,
    RULE_SCHEDULE,
    SCHEDULE_HELPER,
    VALVE_EXERCISE_SECONDS,
    WEEKDAYS,
)
from .schedule import (
    ScheduleState,
)
from .util import (
    from_iso,
    parse_clock,
    valid,
)


class RoomSchedule:
    """The schedule of the room: the day, the advance to the next level, the plan, the calendar and the valve exercise."""

    def _day_info(self, day: date) -> tuple[bool, str | None]:
        """Whether a day is a workday, and a profile forced by the calendar.

        An event titled with a profile name selects it for the whole schedule
        day it covers part of (read from the start of yesterday for the next days,
        every hour and when the calendar changes: before the first time of today's
        schedule, the last slot of yesterday's profile applies). Today the active
        event also counts, in case the events cannot be read.
        """
        forced = None
        today = self.schedule.schedule_day(dt_util.now())  # local
        if day >= today - timedelta(days=1):
            forced = self.house.calendar_profile(day, self.schedule.profiles)
        if forced is None and day == today and self.house.calendar_message:
            message = self.house.calendar_message.lower()
            if message in self.schedule.profiles:
                forced = message
        return self.house.is_workday(day), forced

    def days_without_profile(self) -> list[date]:
        """The coming schedule days (today and the 7 after, as far as the calendar
        is read) without a profile: the room keeps its frost protection on them.

        By date, as the room will really go: a profile chosen by a calendar event
        covers its day, and a holiday or a workday on the weekend counts as one.
        """
        today = self.schedule.schedule_day(dt_util.now())
        days = (today + timedelta(days=i) for i in range(CALENDAR_DAYS))
        return [d for d in days if self.schedule.profile_for(d, *self._day_info(d)) is None]

    def can_advance(self) -> bool:
        """True when *Next now* can move the schedule on to its next level.

        Only while the room follows its schedule (no other rule, no calendar
        level, no optimal start or stop already on the next level), there is a
        next change to another level, and the schedule is not moved already.
        """
        state = self.schedule_state
        return (
            self.advance is None
            and state is not None
            and state.next_change is not None
            and state.next_preset is not None
            and state.next_preset != state.preset
            and state.profile is not None
            and state.preset != PRESET_FROST
            and self._calendar_preset() is None
            and self.decision is not None
            and self.decision.rule == RULE_SCHEDULE
        )

    def start_advance(self, now: datetime) -> bool:
        """Move the schedule on to its next level now (until that change comes)."""
        if not self.can_advance():
            return False
        state = self.schedule_state
        assert state is not None
        self.advance = {"until": state.next_change, "preset": state.next_preset, "since": now}
        self.house.async_save()
        return True

    def cancel_advance(self) -> bool:
        """Back to the schedule as it is."""
        if self.advance is None:
            return False
        self.advance = None
        self.house.async_save()
        return True

    def _advanced(self, now: datetime, state: ScheduleState | None) -> ScheduleState | None:
        """The schedule moved on: the level skipped to and the change after it.

        It ends when the change it skipped comes, or when the schedule no longer
        has that change next (another profile, an edited schedule, a scenario).
        """
        advance = self.advance
        if advance is None:
            return state
        if (
            state is None
            or now >= advance["until"]
            or state.next_change != advance["until"]
            or state.next_preset != advance["preset"]
        ):
            self.advance = None
            self.house.async_save()
            return state
        after = self._schedule_after(advance["until"])
        return ScheduleState(
            preset=advance["preset"],
            profile=state.profile,
            slot_start=advance.get("since") or now,
            next_change=after.next_change if after else None,
            next_preset=after.next_preset if after else None,
        )

    def _schedule_after(self, moment: datetime) -> ScheduleState | None:
        """The schedule at a later moment (the internal schedule only)."""
        cfg = self.config
        if cfg.get(CONF_SCHEDULE_SOURCE) == SCHEDULE_HELPER and cfg.get(CONF_SCHEDULE_HELPER):
            return None  # a helper only tells its next change
        return self.schedule.lookup(dt_util.as_local(moment), self._day_info)

    def _schedule_lookup(self, now: datetime) -> ScheduleState | None:
        """Current level and next change, from the internal schedule or a Schedule helper."""
        cfg = self.config
        if cfg.get(CONF_SCHEDULE_SOURCE) == SCHEDULE_HELPER and cfg.get(CONF_SCHEDULE_HELPER):
            state = self.hass.states.get(cfg[CONF_SCHEDULE_HELPER])
            if not valid(state):
                return None
            on = state.state == STATE_ON  # type: ignore[union-attr]
            preset = cfg[CONF_HELPER_ON_PRESET] if on else cfg[CONF_HELPER_OFF_PRESET]
            data_preset = state.attributes.get("preset")  # type: ignore[union-attr]
            if on and data_preset:
                preset = self.aliases.get(str(data_preset).lower(), preset)
            next_event = from_iso(state.attributes.get("next_event"))  # type: ignore[union-attr]
            next_preset = cfg[CONF_HELPER_OFF_PRESET] if on else cfg[CONF_HELPER_ON_PRESET]
            return ScheduleState(
                preset=preset,
                profile="helper",
                slot_start=state.last_changed,  # type: ignore[union-attr]
                next_change=next_event,
                next_preset=next_preset if next_event else None,
            )
        return self.schedule.lookup(dt_util.as_local(now), self._day_info)

    def plan(self, now: datetime, hours: float = 12) -> list[dict[str, Any]]:
        """Schedule levels for the next hours (shown by the card)."""
        state = self.schedule_state
        if state is None:
            return []
        result = [{"at": now.isoformat(), "preset": state.preset}]
        cfg = self.config
        if cfg.get(CONF_SCHEDULE_SOURCE) == SCHEDULE_HELPER and cfg.get(CONF_SCHEDULE_HELPER):
            if state.next_change and state.next_preset:
                result.append({"at": state.next_change.isoformat(), "preset": state.next_preset})
            return result
        # Moved on: from the change it skipped (that one is not a change any more).
        start = self.advance["until"] if self.advance else now
        try:
            changes = self.schedule.upcoming(
                dt_util.as_local(start), self._day_info, now + timedelta(hours=hours) - start
            )
        except Exception:  # noqa: BLE001 - the plan is only informative
            return result
        result += [{"at": moment.isoformat(), "preset": preset} for moment, preset in changes]
        return result

    def _calendar_preset(self) -> str | None:
        """Level named by the current calendar event."""
        message = self.house.calendar_message
        if not message:
            return None
        return self.aliases.get(message.lower())

    def _offsets(self) -> list[tuple[str, float]]:
        """Adjustments of the target: house ones and the solar gain of the room."""
        offsets = self.house.house_offsets()
        solar = float(self.config.get(CONF_SOLAR_OFFSET) or 0)
        if solar and self.house.sunny():
            offsets.append(("solar_gain", solar))
        return offsets

    def _valve_exercise_due(self, now: datetime) -> bool:
        """True during the weekly valve exercise."""
        if not self.config[CONF_VALVE_EXERCISE] or not self.supports_valve_exercise:
            return False
        if self._exercise_until is not None:
            if now < self._exercise_until:
                return True
            self._exercise_until = None
            return False
        local = dt_util.as_local(now)  # the day and time of the exercise are local
        if WEEKDAYS[local.weekday()] != self.config[CONF_VALVE_DAY]:
            return False
        if (
            self.house.paused
            or self.window_open
            or self.other_heat
            or self.second_in_use
            or self.override_active
            or self.device_mode is not None
        ):
            # Postponed: it starts when the pause or the manual change ends, the
            # window closes or the other device stops heating.
            return False
        start = parse_clock(self.config[CONF_VALVE_TIME])
        start_dt = local.replace(hour=start.hour, minute=start.minute, second=0, microsecond=0)
        today = local.date().isoformat()
        # From the set time until the end of that day (a pause or an open window
        # postpones it, but only to the same day).
        if start_dt <= local and self.last_exercise != today:
            self.last_exercise = today
            self._exercise_until = now + timedelta(seconds=VALVE_EXERCISE_SECONDS)
            return True
        return False
