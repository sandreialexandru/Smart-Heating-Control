"""The alerts and the events of the house."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.core import (
    Context,
)

from .const import (
    CONF_ALERT_UNAVAILABLE_MINUTES,
    CONF_FORECAST_HOURS,
    CONF_PAUSE_REMIND_HOURS,
    CONF_ROOM_DIFF_ALERT,
    MODE_VACATION,
)
from .engine import fmt_temp
from .room import Room
from .util import (
    delta_from_celsius,
)


class HouseAlerts:
    """The alerts and the events of the house."""

    def _check_house_events(self, now: datetime) -> None:
        """Tell the season, a planned vacation and its preheating; remind a long pause."""
        hours = float(self.options.get(CONF_PAUSE_REMIND_HOURS) or 0)
        if self.paused and self.paused_since is None:
            self.paused_since = now  # paused before this was kept
        if self.paused and hours > 0 and now - self.paused_since >= timedelta(hours=hours):
            self.notify(
                "pause_long",
                f"The heating has been paused for more than {hours:g} hours.",
                repeat=timedelta(days=1),
                code="pause_long",
                params={"hours": f"{hours:g}"},
            )
        # The planned vacation (its dates), guests aside: they only suspend it.
        planned = self.mode != MODE_VACATION and not self.auto_vacation and self._vacation_set(now)
        states = {
            "cutoff": self.cutoff_active,
            "season": self.season_active,
            "vacation": planned,
            "preheat": self.vacation_preheating(now),
        }
        told = self._told
        # Only changes are told, never the state found at the start.
        if told.get("cutoff") is not None and states["cutoff"] != told["cutoff"]:
            self._inform_cutoff(bool(states["cutoff"]))
        if told.get("season") is not None and states["season"] != told["season"]:
            self.inform("season_on" if states["season"] else "season_off")
        if told.get("vacation") is False and states["vacation"]:
            self.inform("vacation_started")
        if told.get("preheat") is False and states["preheat"]:
            self.inform("vacation_preheat")
        self._told = states

    def _inform_cutoff(self, off: bool) -> None:
        """Tell why the heating stopped (warm outside) or may run again (cold coming).

        By the measured average or by the forecast, with its mean and hours.
        """
        reason = self.cutoff_reason
        forecast = reason in ("forecast_warm", "forecast_cold")
        if forecast:
            value = self.forecast_mean
            hours = float(self.options[CONF_FORECAST_HOURS])
        else:
            value = self.outdoor_average
            hours = self.average_hours
        code = ("weather_off" if off else "weather_on") + ("_forecast" if forecast else "")
        params: dict[str, Any] = {"hours": f"{hours:g}"}
        params["temp"] = fmt_temp(value, self.unit) if value is not None else "?"
        self.inform(code, params)

    def _check_room_difference(self) -> None:
        """Alert when some rooms stay cold while others reached their target."""
        limit = float(self.options[CONF_ROOM_DIFF_ALERT] or 0)
        if limit <= 0 or len(self.rooms) < 2:
            return
        gaps = {
            room.name: gap
            for room in self.rooms.values()
            # Not a room its second device heats (its gap is of that device).
            if (gap := room.temperature_gap()) is not None
            and not getattr(room, "second_in_use", False)
        }
        if not gaps:
            return
        # A secondary room waits for the others by design: it is never "cold".
        secondary = {
            room.name
            for room in self.rooms.values()
            if room.uses_house_source and not room.starts_house_source
        }
        cold = {name: gap for name, gap in gaps.items() if gap > limit and name not in secondary}
        reached = [name for name, gap in gaps.items() if gap <= 0]
        if cold and reached:
            text = ", ".join(
                f"{name} ({delta_from_celsius(gap, self.unit):.1f} {self.unit} below target)"
                for name, gap in cold.items()
            )
            self.notify(
                "room_difference",
                f"Some rooms stay cold while others are warm: {text}.",
                repeat=timedelta(hours=6),
                code="room_difference",
                params={
                    "rooms": [
                        [name, round(delta_from_celsius(gap, self.unit), 1)]
                        for name, gap in cold.items()
                    ]
                },
            )
        else:
            self.clear_alert("room_difference")

    # ------------------------------------------------------------------
    # Contexts & notifications
    # ------------------------------------------------------------------
    def new_context(self) -> Context:
        """Create a context for our own service calls."""
        context = Context()
        self._own_contexts[context.id] = None
        while len(self._own_contexts) > 500:
            self._own_contexts.pop(next(iter(self._own_contexts)))
        return context

    def is_own_context(self, context: Context | None) -> bool:
        """Return True if the context was created by us."""
        if context is None:
            return False
        return context.id in self._own_contexts or (
            context.parent_id is not None and context.parent_id in self._own_contexts
        )

    @property
    def alert_unavailable_minutes(self) -> float:
        """Minutes before an unavailable device triggers an alert."""
        return float(self.options[CONF_ALERT_UNAVAILABLE_MINUTES])

    @property
    def active_alerts(self) -> dict[str, dict[str, Any]]:
        """Alerts that still apply (for the card): code, values, room, text."""
        return self.notifier.active

    def notify(
        self,
        key: str,
        message: str,
        *,
        title: str = "Smart Heating Control",
        repeat: timedelta | None = None,
        code: str | None = None,
        params: dict[str, Any] | None = None,
        room: str | None = None,
    ) -> None:
        """Send an alert once (or again after ``repeat``); see ``Notifier.notify``."""
        self.notifier.notify(
            key, message, title=title, repeat=repeat, code=code, params=params, room=room
        )

    def inform(self, code: str, params: dict[str, Any] | None = None) -> None:
        """Tell what the house did by itself (information, not an alert of the card)."""
        self.notifier.inform(code, params)

    def alerts_for(self, room: Room) -> list[dict[str, Any]]:
        """Alerts that apply to a room: its own and those of the whole house."""
        return self.notifier.alerts_for(room)

    def clear_alert(self, key: str) -> None:
        """The alert no longer applies: tell it when worth it, allow it again."""
        self.notifier.clear(key)
