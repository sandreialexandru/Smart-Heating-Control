"""The presence of the house: zones, people, guests, the modes and the vacation."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.const import (
    STATE_OFF,
    STATE_ON,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ARRIVAL_DELAY,
    CONF_ARRIVAL_DISTANCE,
    CONF_ARRIVAL_MINUTES,
    CONF_AUTO_VACATION_HOURS,
    CONF_DEPARTURE_DELAY,
    CONF_GUEST_EXPIRE_HOURS,
    CONF_HOME_RULE,
    CONF_NEARBY_GEOMETRIC,
    CONF_NEARBY_ZONES,
    CONF_PERSONS,
    CONF_PRESENCE_SENSORS,
    CONF_PROXIMITY_DIRECTION,
    CONF_PROXIMITY_DISTANCE,
    CONF_ROOM_USERS,
    CONF_TRAVEL_TIME,
    CONF_VACATION_PREHEAT,
    MODE_VACATION,
    MODES,
    PRESENCE_FAR,
    PRESENCE_HOME,
)
from .presence import (
    PersonInfo,
    ZoneInfo,
    classify_person,
    is_arriving,
    raw_house_presence,
)
from .util import (
    as_list,
    distance_km,
    float_attr,
    minutes_value,
    valid,
)

# A travel time of at most this many minutes is of a person already at home.
AT_HOME_MINUTES = 1.0


class HousePresence:
    """The presence of the house: zones, people, guests, the modes and the vacation."""

    # ------------------------------------------------------------------
    # Presence
    # ------------------------------------------------------------------
    def _zones(self) -> list[ZoneInfo]:
        """Every zone of Home Assistant with its position and radius."""
        zones = []
        for state in self.hass.states.async_all("zone"):
            zones.append(
                ZoneInfo(
                    state.entity_id,
                    str(state.attributes.get("friendly_name", state.object_id)),
                    float_attr(state, "latitude"),
                    float_attr(state, "longitude"),
                    float_attr(state, "radius") or 0.0,
                )
            )
        return zones

    def _update_user_classes(
        self, classes: dict[str, str | None], nearby: list[ZoneInfo], zones: list[ZoneInfo]
    ) -> None:
        """Home / nearby / far of what the rooms are used by.

        A person (or device tracker) by the zones, like the people of the house;
        a switch, helper or binary sensor: on is home, off is far. Unknown keeps
        what was known.
        """
        geometric = bool(self.options[CONF_NEARBY_GEOMETRIC])
        result: dict[str, str | None] = {}
        for room in self.rooms.values():
            for entity_id in as_list(room.config.get(CONF_ROOM_USERS)):
                if entity_id in result:
                    continue
                state = self.hass.states.get(entity_id)
                value: str | None
                if entity_id in classes:
                    value = classes[entity_id]
                elif entity_id.split(".", 1)[0] in ("person", "device_tracker"):
                    info = PersonInfo(
                        entity_id,
                        state.state if state else None,
                        float_attr(state, "latitude"),
                        float_attr(state, "longitude"),
                    )
                    value = classify_person(info, nearby, zones, geometric)
                elif state is not None and state.state in (STATE_ON, "home"):
                    value = PRESENCE_HOME
                elif state is not None and state.state in (STATE_OFF, "not_home"):
                    value = PRESENCE_FAR
                else:
                    value = None
                if value is None:
                    value = self.user_classes.get(entity_id)
                result[entity_id] = value
        self.user_classes = result

    def _update_presence(self, now: datetime) -> None:
        """Classify the people, debounce the house presence and detect who is coming home."""
        opts = self.options
        zones = self._zones()
        nearby_ids = set(as_list(opts.get(CONF_NEARBY_ZONES)))
        nearby = [z for z in zones if z.entity_id in nearby_ids]
        classes: dict[str, str | None] = {}
        for entity_id in as_list(opts.get(CONF_PERSONS)):
            state = self.hass.states.get(entity_id)
            info = PersonInfo(
                entity_id,
                state.state if state else None,
                float_attr(state, "latitude"),
                float_attr(state, "longitude"),
            )
            result = classify_person(info, nearby, zones, bool(opts[CONF_NEARBY_GEOMETRIC]))
            if result is None:
                # Unknown: keep what we knew before.
                result = self.person_classes.get(entity_id)
            classes[entity_id] = result
        self.person_classes = classes
        self._update_user_classes(classes, nearby, zones)

        sensors_home = any(
            (st := self.hass.states.get(eid)) is not None and st.state in (STATE_ON, "home")
            for eid in as_list(opts.get(CONF_PRESENCE_SENSORS))
        )
        raw = raw_house_presence(
            list(classes.values()), opts[CONF_HOME_RULE], sensors_home, self.guest
        )
        if raw is None and (self.presence.current is None or not as_list(opts.get(CONF_PERSONS))):
            # No information at all: assume home (safe for comfort). Also with no
            # people chosen (removed later): nobody can be away, so the presence
            # known before (far, kept across restarts) no longer holds.
            raw = PRESENCE_HOME
        # A departure counts from when the house really stopped being home, so a
        # restart or a change of the settings does not start the departure delay
        # again: the last move of a person, or later a presence sensor that held
        # the house home after they left turned off. (The end of guest mode is
        # not a departure: the people left long before, and it is turned off on
        # purpose.)
        raw_since = None
        if raw is not None and raw != PRESENCE_HOME:
            changes = [
                st.last_changed
                for entity_id in (
                    *as_list(opts.get(CONF_PERSONS)),
                    *as_list(opts.get(CONF_PRESENCE_SENSORS)),
                )
                if (st := self.hass.states.get(entity_id)) is not None
            ]
            raw_since = max(changes) if changes else None
        self._presence_due = self.presence.update(
            raw,
            now,
            timedelta(minutes=float(opts[CONF_ARRIVAL_DELAY])),
            timedelta(minutes=float(opts[CONF_DEPARTURE_DELAY])),
            raw_since,
        )

        # On the way home (preheat).
        self.arriving = False
        if self.presence.current != PRESENCE_HOME:
            distance = None
            if opts.get(CONF_PROXIMITY_DISTANCE):
                distance = distance_km(self.hass.states.get(opts[CONF_PROXIMITY_DISTANCE]))
            direction = None
            if opts.get(CONF_PROXIMITY_DIRECTION):
                dstate = self.hass.states.get(opts[CONF_PROXIMITY_DIRECTION])
                direction = dstate.state if valid(dstate) else None
            # One travel time per person: whoever is closest to home counts
            # (a sensor that is unavailable is left out). A person at home (the
            # rule Everybody: the house is not home while someone is away) has a
            # trip of about 0 minutes and is not on the way home: as many such
            # trips as there are people at home are left out.
            trips = [
                minutes_value(self.hass.states.get(e)) for e in as_list(opts.get(CONF_TRAVEL_TIME))
            ]
            known = sorted(t for t in trips if t is not None)
            at_home = sum(1 for c in classes.values() if c == PRESENCE_HOME)
            while at_home and known and known[0] <= AT_HOME_MINUTES:
                known.pop(0)
                at_home -= 1
            travel = known[0] if known else None
            if distance is not None or travel is not None:
                self.arriving = is_arriving(
                    distance,
                    direction,
                    travel,
                    float(opts[CONF_ARRIVAL_DISTANCE]),
                    float(opts[CONF_ARRIVAL_MINUTES]),
                    bool(opts.get(CONF_PROXIMITY_DIRECTION)),
                )

        # Automatic vacation after a long time far away.
        hours = float(opts[CONF_AUTO_VACATION_HOURS] or 0)
        was_auto_vacation = self.auto_vacation
        self._update_auto_vacation(now, classes, hours)
        if self.auto_vacation != was_auto_vacation and not (
            self.auto_vacation and self._auto_vacation_by_mode
        ):
            self.inform("auto_vacation_on" if self.auto_vacation else "auto_vacation_off")
        # A change of mode ends the automatic vacation without a message; when
        # everyone is still far away it starts again at once, without one either
        # (it was told when it started).
        self._auto_vacation_by_mode = False

    def _update_auto_vacation(self, now: datetime, classes: dict, hours: float) -> None:
        """Start or end the automatic vacation from the presence of the people."""
        opts = self.options
        if self.guest:
            # Guests make the house home, not the people: the automatic vacation
            # is kept as it is (it does not apply while they are there) and comes
            # back when guest mode is turned off; then the presence of the people
            # decides as always (someone home or near ends it).
            pass
        elif self._auto_vacation_resume and self.presence.current != PRESENCE_FAR:
            # Guests just left: the automatic vacation comes back while every person
            # is far (a person's departure delay may still run); someone of the
            # people home or near ends it.
            people = raw_house_presence(list(classes.values()), opts[CONF_HOME_RULE], False, False)
            if people is not None and people != PRESENCE_FAR:
                self._auto_vacation_resume = False
                self.auto_vacation = False
                self.auto_vacation_reset = None
        elif self.presence.current != PRESENCE_FAR:
            self.auto_vacation = False
            self.auto_vacation_reset = None
        elif self.arriving:
            self._auto_vacation_resume = False
            # On the way home: the automatic vacation ends (the house preheats)
            # and the time far away counts again from now.
            self.auto_vacation = False
            self.auto_vacation_reset = now
        elif hours > 0:
            self._auto_vacation_resume = False
            far = self.presence.far_for(now)
            if self.auto_vacation_reset is not None:
                far = min(far, now - self.auto_vacation_reset)
            if far >= timedelta(hours=hours):
                self.auto_vacation = True

    @property
    def presence_state(self) -> str | None:
        """Effective house presence."""
        return self.presence.current

    def _update_guest(self, now: datetime) -> None:
        """End guest mode when it expires."""
        if self.guest and self.guest_until and now >= self.guest_until:
            self.guest = False
            self.guest_until = None
            self._auto_vacation_resume = self.auto_vacation
            self.inform("guest_ended")

    async def async_set_guest(self, on: bool) -> None:
        """Turn guest mode on or off."""
        if self.guest and not on:
            self._auto_vacation_resume = self.auto_vacation
        self.guest = on
        hours = float(self.options[CONF_GUEST_EXPIRE_HOURS] or 0)
        self.guest_until = dt_util.utcnow() + timedelta(hours=hours) if on and hours > 0 else None
        await self.async_evaluate_or_notify()

    async def async_set_pause(self, on: bool) -> None:
        """Pause or resume."""
        if on and not self.paused:
            self.paused_since = dt_util.utcnow()
        elif not on:
            self.paused_since = None
            self.clear_alert("pause_long")
        self.paused = on
        await self.async_evaluate_or_notify()

    async def async_set_mode(self, mode: str) -> None:
        """Set the global mode."""
        if mode not in MODES:
            raise HomeAssistantError(f"Unknown mode {mode}")
        self.mode = mode
        if mode != MODE_VACATION and self.auto_vacation:
            self.auto_vacation = False
            self._auto_vacation_by_mode = True
        await self.async_evaluate_or_notify()

    async def async_set_vacation(
        self, start: datetime | None, end: datetime | None, *, partial: bool = False
    ) -> None:
        """Set the vacation period. With ``partial`` only given values change."""
        if not partial or start is not None:
            self.vacation_start = start
        if not partial or end is not None:
            self.vacation_end = end
        await self.async_evaluate_or_notify()

    async def async_evaluate_or_notify(self) -> None:
        """Evaluate if started, else just refresh the entities."""
        self.async_save()
        if self.started:
            await self.async_evaluate()
        else:
            self.async_notify_listeners()

    # ------------------------------------------------------------------
    # Vacation
    # ------------------------------------------------------------------
    def _vacation_resume(self) -> datetime | None:
        """When the heating starts again before the end of the vacation."""
        if self.vacation_end is None:
            return None
        # In UTC, so the preheating lasts the real number of hours across a DST change.
        return dt_util.as_utc(self.vacation_end) - timedelta(
            hours=float(self.options[CONF_VACATION_PREHEAT])
        )

    def _update_vacation(self, now: datetime) -> None:
        """Forget a vacation period that has ended."""
        if self.vacation_end and now >= self.vacation_end:
            self.vacation_start = None
            self.vacation_end = None

    def vacation_until(self, now: datetime) -> datetime | None:
        """When the vacation level ends (the preheating starts); None when unknown."""
        if self.mode == MODE_VACATION:
            return None  # the mode, until it is changed
        resume = self._vacation_resume()
        return resume if resume is not None and resume > now else None

    def vacation_active(self, now: datetime | None = None) -> bool:
        """Return True when the vacation level applies.

        Guest mode wins over every vacation (planned, automatic or the mode):
        while it is on the rooms follow the schedule; the vacation goes on
        when it is turned off.
        """
        if self.guest:
            return False
        return self._vacation_set(now)

    def vacation_suspended(self, now: datetime | None = None) -> bool:
        """A vacation would apply, but guest mode is on."""
        return self.guest and self._vacation_set(now)

    def _vacation_set(self, now: datetime | None = None) -> bool:
        """A vacation applies (mode, automatic or planned), guests aside."""
        now = now or dt_util.utcnow()
        if self.mode == MODE_VACATION:
            return True
        # The preheating before the end of a planned vacation wins over the
        # automatic vacation (everyone has been far away for a long time).
        if self.vacation_preheating(now):
            return False
        if self.auto_vacation:
            return True
        if self.vacation_start is None and self.vacation_end is None:
            return False
        # Only an end: the vacation runs from now until then.
        start_ok = self.vacation_start is None or now >= self.vacation_start
        resume = self._vacation_resume()
        end_ok = resume is None or now < resume
        return start_ok and end_ok

    def vacation_preheating(self, now: datetime | None = None) -> bool:
        """The last hours before the end of a vacation: the schedule applies again."""
        now = now or dt_util.utcnow()
        if self.mode == MODE_VACATION or self.vacation_end is None:
            return False
        resume = self._vacation_resume()
        started = self.vacation_start is None or now >= self.vacation_start
        return started and resume is not None and resume <= now < self.vacation_end
