"""Alerts of a room: mold risk, devices, windows, schedule, batteries.

Part of :class:`~.room.Room` (a mixin): the methods use the state the room
keeps (``self``), set up in ``Room.__init__``.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.core import callback
from homeassistant.helpers import (
    device_registry as dr,
)
from homeassistant.helpers import (
    entity_registry as er,
)

from .const import (
    CONF_ALERT_NO_EFFECT_HOURS,
    CONF_ALERT_SILENT_HOURS,
    CONF_ALERT_WINDOW_MINUTES,
    CONF_BATTERY_THRESHOLD,
    CONF_HUMIDITY_SENSOR,
    CONF_OCCUPANCY_SENSORS,
    CONF_SCHEDULE_HELPER,
    CONF_SCHEDULE_SOURCE,
    CONF_TEMP_SENSORS,
    CONF_WINDOW_SENSORS,
    MODE_OFF,
    MODE_SUMMER,
    RULE_OTHER_HEAT,
    RULE_PAUSE,
    RULE_SAFETY,
    RULE_VALVE_EXERCISE,
    RULE_WINDOW,
    SCHEDULE_HELPER,
    SOURCE_GT,
)
from .device_trust import IGNORED, Verdict
from .mold import MOLD_CLEAR_RH, MOLD_MINUTES, MOLD_SURFACE_RH, surface_humidity
from .room_common import (
    FROST_ALERT_MARGIN,
)
from .schedule import WEEKDAYS
from .util import (
    as_list,
    finite,
    float_state,
    from_celsius,
    valid,
)

if TYPE_CHECKING:
    from .house import House

# The sensor of a Generic Thermostat, in its config entry.
GT_TARGET_SENSOR = "target_sensor"
# Heating without effect: watched from this far below the target (°C), until
# this close to it; alerted below this share of the rise the learned model
# expects, when it expects at least the minimum rise. Only with a learned model:
# without it a slow heating (a floor) cannot be told from a stuck one.
NO_EFFECT_BELOW = 0.5
NO_EFFECT_CLEAR = 0.3
NO_EFFECT_SHARE = 1 / 3
NO_EFFECT_MIN_RISE = 0.5
# The readings kept for it, at most one in this time (the room is also evaluated
# at every change of its sensors).
NO_EFFECT_READING_EVERY = timedelta(minutes=1)


class RoomAlerts:
    """Alerts of a room (mixin of the room)."""

    house: House
    device_verdicts: dict[str, Verdict]
    _ignored_since: dict[str, datetime]

    # ------------------------------------------------------------------
    # Alerts
    # ------------------------------------------------------------------
    def _check_mold(self, now: datetime) -> None:
        """Mold risk alert: only with a humidity sensor and a known outdoor temperature.

        Without a humidity sensor or without an outdoor source in the house
        there is no alert. While a value is unknown for a moment (a sensor
        unavailable), an alert already told stays as it is: ending it would
        tell that the risk is over, and it is not known.
        """
        house = self.house
        key = f"mold_{self.id}"
        humidity = float_state(self.hass, self.config.get(CONF_HUMIDITY_SENSOR))
        self.humidity = humidity if humidity is not None and 0 <= humidity <= 100 else None
        if not self.config.get(CONF_HUMIDITY_SENSOR) or not house.outdoor_configured:
            self.surface_humidity = None
            self._mold_since = None
            house.clear_alert(key)
            return
        outdoor = house.outdoor_now
        if (
            humidity is None
            or not 0 <= humidity <= 100
            or outdoor is None
            or self.current_temp is None
        ):
            self.surface_humidity = None
            self._mold_since = None
            return
        surface = surface_humidity(self.current_temp, humidity, outdoor)
        self.surface_humidity = round(surface, 1)
        if surface >= MOLD_SURFACE_RH:
            since = self._mold_since = self._mold_since or now
            if now - since >= timedelta(minutes=MOLD_MINUTES):
                house.notify(
                    key,
                    f"{self.name}: mold risk, the coldest wall is at about {surface:.0f}% "
                    f"humidity (room {humidity:.0f}%).",
                    code="mold_risk",
                    params={"surface": round(surface), "humidity": round(humidity)},
                    room=self.id,
                )
        elif surface < MOLD_CLEAR_RH:
            self._mold_since = None
            house.clear_alert(key)

    def _temperature_sources(self) -> dict[str, bool]:
        """The entities the heating of the room depends on for its temperature.

        The sensors of the room (True: left out of the room temperature while
        silent, as when unavailable); the sensor of its Generic Thermostat,
        which switches the heating whatever the room sensors say; without room
        sensors, its thermostats. The last two cannot be left out: they are
        only told.
        """
        sources = dict.fromkeys(as_list(self.config.get(CONF_TEMP_SENSORS)), True)
        if self.source == SOURCE_GT:
            if sensor := self._gt_options().get(GT_TARGET_SENSOR):
                sources.setdefault(sensor, False)
        elif not sources:
            sources.update(dict.fromkeys(self.climates, False))
        return sources

    def _no_report_for(self, entity_id: str, now: datetime) -> bool:
        """An available entity that has reported nothing for the hours of the alert."""
        hours = float(self.house.options[CONF_ALERT_SILENT_HOURS] or 0)
        state = self.hass.states.get(entity_id)
        reported = getattr(state, "last_reported", None) if valid(state) else None
        return hours > 0 and reported is not None and now - reported >= timedelta(hours=hours)

    def _left_out(self, entity_id: str, now: datetime) -> bool:
        """A room sensor told silent that still has not reported: not used for the room."""
        return entity_id in self._silent and self._no_report_for(entity_id, now)

    def _check_silent_sensors(self, now: datetime) -> None:
        """Alert for a temperature sensor that stays available but has sent nothing for long.

        Home Assistant keeps when an entity last reported, also when the value
        did not change: a room at a steady temperature is not a silent sensor.
        A sensor with a flat battery or out of radio range often keeps its last
        value as if it worked, and the room is then heated by an old value.
        A silent sensor of the room is left out of the room temperature until
        it reports again (``_update_temperature``), like an unavailable one: the
        other sensors are used, else the thermostats, else eco.
        """
        house = self.house
        hours = float(house.options[CONF_ALERT_SILENT_HOURS] or 0)
        # Only while the sensor controls the heating (not off, summer or paused).
        relevant = (
            house.mode not in (MODE_OFF, MODE_SUMMER) and house.season_active and not house.paused
        )
        sources = self._temperature_sources()
        for entity_id in set(sources) | set(self._silent):
            key = f"silent_{entity_id}"
            silent = entity_id in sources and self._no_report_for(entity_id, now)
            if silent and relevant:
                self._silent.add(entity_id)
                left_out = sources[entity_id]
                effect = (
                    "it is left out until it reports again"
                    if left_out
                    else "the room is controlled by an old value"
                )
                house.notify(
                    key,
                    f"{self.name}: {entity_id} has sent no temperature for more than "
                    f"{hours:g} h; {effect}. Check its battery and its signal.",
                    code="sensor_silent",
                    params={"entity": entity_id, "hours": f"{hours:g}", "left_out": left_out},
                    room=self.id,
                )
            elif not silent and entity_id in self._silent:
                # Reporting again (or no longer a sensor of the room, or the alert is off).
                self._silent.discard(entity_id)
                house.clear_alert(key)

    def _check_no_effect(self, now: datetime) -> None:
        """Alert for a room that heats for long while its temperature does not rise.

        Watched while the room heats without a pause, clearly below its target
        (a TRV that holds the target keeps reporting heating), with no window
        open, outside frost protection. After the set time the rise over the last
        such time is compared with what the learned model expects for it (less
        than a third of it), so a source that stops in the middle of a long
        heating is not hidden by the rise before. A heating so slow that the
        model expects less than the minimum rise in that time is judged since it
        started. Before the model is learned nothing is told: a slow
        heating, such as a floor, could not be told from a stuck one. A room
        whose heating is too weak for the cold outside expects little and is
        not alerted. A stop of the heating ends the watch, but not one by the learned
        inertia: the heat already given must still warm the room, and with a dead
        source it would not. The alert itself ends when the room warms up.
        """
        house = self.house
        key = f"no_effect_{self.id}"
        hours = float(house.options[CONF_ALERT_NO_EFFECT_HOURS] or 0)
        temp = self.current_temp
        target = self.target_temperature
        rule = self.decision.rule if self.decision else None
        if self._no_effect_told is not None and (
            temp is None
            or hours <= 0
            or house.mode in (MODE_OFF, MODE_SUMMER)
            or not house.season_active
            or temp >= self._no_effect_told + NO_EFFECT_CLEAR
            or (target is not None and temp >= target - NO_EFFECT_CLEAR)
        ):
            self._no_effect_told = None
            # A new watch from now: else the same run, still well below the
            # expected rise since its start, would tell it again at once.
            self._no_effect_run = []
            house.clear_alert(key)
        watching = (
            hours > 0
            and self.learner.model.learned
            and (self.heating or bool(self._no_effect_run and self.inertia_stop is not None))
            and temp is not None
            and target is not None
            and not self.window_open
            and self.other_heat is None
            and not self.second_heating
            and self.device_mode is None
            and not house.paused
            and rule
            not in (RULE_SAFETY, RULE_WINDOW, RULE_OTHER_HEAT, RULE_PAUSE, RULE_VALVE_EXERCISE)
        )
        run = self._no_effect_run
        if not watching or temp >= target - (NO_EFFECT_CLEAR if run else NO_EFFECT_BELOW):  # type: ignore[operator]
            self._no_effect_run = []
            return
        reading = {
            "since": now,
            "temp": temp,
            "outdoor": house.outdoor_now,
            "q": self.learner.q,
            "wall": self.learner.wall,
            "model": self.learner.model,
            "sun": house.sun_ahead(now),
            "heating": self.heating,
        }
        if not run:
            self._no_effect_switches = []
        elif self.heating != (self._no_effect_switches or run)[-1]["heating"]:
            # Stopped by the inertia, or started again after it.
            self._no_effect_switches.append(reading)
        if not run or now - run[-1]["since"] >= NO_EFFECT_READING_EVERY:
            run.append(reading)
        # The first reading is the start of the heating; after it, only the last
        # one from before the set time and those since are needed.
        limit = now - timedelta(hours=hours)
        while len(run) > 2 and run[2]["since"] <= limit:
            del run[1]
        if run[0]["since"] > limit or self._no_effect_told is not None:
            return
        # Closer to the target than where a watch starts, a TRV may be holding it:
        # there only the rise since the start counts.
        below = temp < target - NO_EFFECT_BELOW  # type: ignore[operator]
        reading = run[1] if below and len(run) > 1 and run[1]["since"] <= limit else run[0]
        minutes, rise, expected = self._no_effect_since(reading, now, temp)  # type: ignore[arg-type]
        if expected < NO_EFFECT_MIN_RISE and reading is not run[0]:
            minutes, rise, expected = self._no_effect_since(run[0], now, temp)  # type: ignore[arg-type]
        if expected < NO_EFFECT_MIN_RISE or rise >= expected * NO_EFFECT_SHARE:
            return
        self._no_effect_told = temp
        unit = house.unit
        scale = 1.8 if unit == "°F" else 1.0
        rise_text = f"{max(0.0, rise) * scale:.1f}"
        hours_text = f"{minutes / 60:.1f}"
        expected_text = f"{expected * scale:.1f}"
        house.notify(
            key,
            f"{self.name}: heating for {hours_text} h, but the temperature rose by only "
            f"{rise_text}° (about {expected_text}° expected). Check the valve, the heat source "
            "and the windows.",
            code="no_effect",
            params={"hours": hours_text, "rise": rise_text, "expected": expected_text},
            room=self.id,
        )

    def _no_effect_since(
        self, reading: dict[str, Any], now: datetime, temp: float
    ) -> tuple[float, float, float]:
        """Minutes since a reading, the rise since then and the rise the model expects."""
        minutes = (now - reading["since"]).total_seconds() / 60
        # The outdoor temperature measured meanwhile (its mean): a night that got
        # colder expects less than the start alone would say.
        outdoor = reading["outdoor"]
        if outdoor is not None:
            mean = self.house.outdoor.average(now, minutes / 60)
            if mean is not None:
                outdoor = mean
        # On and off as it was: in one piece, unless the inertia stopped it meanwhile.
        parts = [reading]
        parts += [s for s in self._no_effect_switches if s["since"] > reading["since"]]
        ends = [part["since"] for part in parts[1:]] + [now]
        end = reading["temp"]
        for part, until in zip(parts, ends, strict=True):
            length = (until - part["since"]).total_seconds() / 60
            end = reading["model"].simulate(
                end, outdoor, part["q"], part["heating"], length, part["sun"], part["wall"]
            )
        return minutes, temp - reading["temp"], end - reading["temp"]

    def _check_stale_heating(self, now: datetime, limit: timedelta) -> None:
        """Alert for a thermostat that keeps saying heating against its own reading.

        Its report is not used for the heat demand (device_trust, #111), but the
        device or its integration needs a look: told after the same time as an
        unavailable device, and the end is told when it reports normally again.
        """
        house = self.house
        for entity_id in self.climates:
            verdict = self.device_verdicts.get(entity_id)
            key = f"stale_heating_{entity_id}"
            if verdict is None or verdict.kind != IGNORED:
                if self._ignored_since.pop(entity_id, None) is not None:
                    house.clear_alert(key)
                continue
            since = self._ignored_since.setdefault(entity_id, now)
            if now - since >= limit:
                house.notify(
                    key,
                    f"{self.name}: {entity_id} says it heats while it reads over a degree "
                    "above its own target; the report is not used.",
                    code="stale_heating",
                    params={"entities": [entity_id]},
                    room=self.id,
                )

    def _check_alerts(self, now: datetime) -> None:
        """Alerts for long open windows, unavailable devices, failed sensors and schedule errors."""
        house = self.house
        # Window open for too long while heating matters.
        if self.window_open and self.window.opened_at is not None:
            minutes = float(house.options[CONF_ALERT_WINDOW_MINUTES])
            heating_relevant = house.mode not in (MODE_OFF, MODE_SUMMER) and house.season_active
            if heating_relevant and now - self.window.opened_at >= timedelta(minutes=minutes):
                house.notify(
                    f"window_{self.id}",
                    f"{self.name}: a window has been open for more than {minutes:.0f} minutes.",
                    code="window_long",
                    params={"minutes": round(minutes)},
                    room=self.id,
                )
        # The room fell clearly below the frost protection temperature (the heating
        # cannot keep it); told once, until the room is back at it.
        frost = self.frost_temp()
        if self.current_temp is not None and self.current_temp <= frost - FROST_ALERT_MARGIN:
            unit = house.unit
            house.notify(
                f"frost_{self.id}",
                f"{self.name}: the room is below the frost protection temperature "
                f"({from_celsius(frost, unit):.1f} {unit}).",
                code="frost_protection",
                params={
                    "current": f"{from_celsius(self.current_temp, unit):.1f}",
                    "frost": f"{from_celsius(frost, unit):.1f}",
                },
                room=self.id,
            )
        elif self.current_temp is not None and self.current_temp >= frost:
            house.clear_alert(f"frost_{self.id}")
        self._check_mold(now)
        self._check_silent_sensors(now)
        self._check_no_effect(now)
        # Unavailable devices.
        limit = timedelta(minutes=house.alert_unavailable_minutes)
        self._check_stale_heating(now, limit)
        for entity_id in [*self.climates, *self.switches, *self.second_devices]:
            state = self.hass.states.get(entity_id)
            if valid(state):
                if self._unavailable_since.pop(entity_id, None) is not None:
                    house.clear_alert(f"unavailable_{entity_id}")
                continue
            since = self._unavailable_since.setdefault(entity_id, now)
            if now - since >= limit:
                house.notify(
                    f"unavailable_{entity_id}",
                    f"{self.name}: {entity_id} has been unavailable for more than "
                    f"{limit.total_seconds() / 60:.0f} minutes.",
                    code="device_unavailable",
                    params={"entity": entity_id, "minutes": round(limit.total_seconds() / 60)},
                    room=self.id,
                )
        # External sensors. Right after a start, only from the first periodic evaluation:
        # sensors that have not reported yet are no failure (#48).
        if self.external_failed and not house.settled:
            pass
        elif self.external_failed:
            fallback = "the device sensor" if not self.sensor_failed else "eco"
            house.notify(
                f"sensor_{self.id}",
                f"{self.name}: the temperature sensors are unavailable; using {fallback}.",
                code="sensor_unavailable",
                params={"fallback": "eco" if self.sensor_failed else "device"},
                room=self.id,
            )
        else:
            house.clear_alert(f"sensor_{self.id}")
        # Schedule errors.
        if self.schedule_error:
            house.notify(
                f"schedule_{self.id}",
                f"{self.name}: the schedule is invalid ({self.schedule_error}); "
                "the default schedule is used.",
                code="schedule_invalid",
                params={"error": self.schedule_error},
                room=self.id,
            )
        else:
            house.clear_alert(f"schedule_{self.id}")
        # The coming days without a profile (frost protection on those days): by
        # date, as the room will really go, so a profile chosen by a calendar
        # event, a holiday or a workday on the weekend count as they will.
        missing = (
            []
            if self.config.get(CONF_SCHEDULE_SOURCE) == SCHEDULE_HELPER
            and self.config.get(CONF_SCHEDULE_HELPER)
            else self.days_without_profile()
        )
        if missing:
            house.notify(
                f"schedule_gap_{self.id}",
                f"{self.name}: no active schedule profile on "
                + ", ".join(d.isoformat() for d in missing)
                + "; the room keeps its frost protection on those days.",
                code="schedule_gap",
                params={
                    "days": [WEEKDAYS[d.weekday()] for d in missing],
                    "dates": [d.isoformat() for d in missing],
                },
                room=self.id,
            )
        else:
            house.clear_alert(f"schedule_gap_{self.id}")

    @callback
    def check_batteries(self) -> None:
        """Alert about low batteries of the room devices."""
        threshold = float(self.house.options[CONF_BATTERY_THRESHOLD])
        entity_reg = er.async_get(self.hass)
        device_reg = dr.async_get(self.hass)
        devices: set[str] = set()
        related = (
            self.climates
            + self.switches
            + as_list(self.config.get(CONF_TEMP_SENSORS))
            + as_list(self.config.get(CONF_WINDOW_SENSORS))
            + as_list(self.config.get(CONF_OCCUPANCY_SENSORS))
        )
        for entity_id in related:
            entry = entity_reg.async_get(entity_id)
            if entry is not None and entry.device_id:
                devices.add(entry.device_id)
        for device_id in devices:
            device = device_reg.async_get(device_id)
            for entry in er.async_entries_for_device(entity_reg, device_id):
                if entry.domain != "sensor":
                    continue
                if (entry.device_class or entry.original_device_class) != "battery":
                    continue
                state = self.hass.states.get(entry.entity_id)
                if not valid(state):
                    continue
                level = finite(state.state)  # type: ignore[union-attr]
                if level is None:
                    continue
                key = f"battery_{entry.entity_id}"
                if level < threshold:
                    name = (device.name_by_user or device.name) if device else entry.entity_id
                    self.house.notify(
                        key,
                        f"{self.name}: low battery on {name} ({level:.0f}%).",
                        repeat=timedelta(days=1),
                        code="battery_low",
                        params={"device": name, "level": round(level)},
                        room=self.id,
                    )
                else:
                    self.house.clear_alert(key)
