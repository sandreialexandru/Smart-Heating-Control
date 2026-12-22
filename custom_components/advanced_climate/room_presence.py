"""Who is in the room: its users, the return home and the occupancy sensors."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from homeassistant.const import (
    STATE_ON,
)

from .const import (
    CONF_ARRIVAL_DELAY,
    CONF_DEPARTURE_DELAY,
    CONF_OCCUPANCY_MINUTES,
    CONF_OCCUPANCY_RETURN_MINUTES,
    CONF_OCCUPANCY_SENSORS,
    CONF_OCCUPIED_END_MINUTES,
    CONF_OCCUPIED_MINUTES,
    CONF_ROOM_USERS,
    MODE_AWAY,
    MODE_VACATION,
    OCCUPANCY_RETURN_MAX,
    PRESENCE_FAR,
    PRESENCE_HOME,
    PRESENCE_NEARBY,
)
from .presence import raw_room_presence
from .schedule import (
    ScheduleState,
)
from .util import (
    as_list,
)

if TYPE_CHECKING:
    from .house import House


class RoomPresence:
    """Who is in the room: its users, the return home and the occupancy sensors."""

    def _room_users(self, now: datetime) -> str | None:
        """Home / nearby / far of the people the room is used by, while the house is home.

        None when the room has no such list, or the house is not home (then the
        presence of the house applies, as for every room). Debounced with the
        arrival and departure delays of the house; unknown keeps what was known.
        """
        users = as_list(self.config.get(CONF_ROOM_USERS))
        self._users_due = None
        if not users:
            return None
        house = self.house
        raw = raw_room_presence([house.user_classes.get(u) for u in users])
        if raw is None and self.users_presence.current is None:
            raw = PRESENCE_HOME  # nothing known yet: as the house, home (safe for comfort)
        raw_since = None
        if raw is not None and raw != PRESENCE_HOME:
            changes = [
                st.last_changed for u in users if (st := self.hass.states.get(u)) is not None
            ]
            raw_since = max(changes) if changes else None
        self._users_due = self.users_presence.update(
            raw,
            now,
            timedelta(minutes=float(house.options[CONF_ARRIVAL_DELAY])),
            timedelta(minutes=float(house.options[CONF_DEPARTURE_DELAY])),
            raw_since,
        )
        if (house.presence_state or PRESENCE_HOME) != PRESENCE_HOME:
            return None
        return self.users_presence.current

    def _note_return(
        self, now: datetime, house: House, vacation: bool, room_users: str | None = None
    ) -> None:
        """People come back: the occupancy of the room starts again (#52).

        Room occupancy is for "someone is home, but not in this room". While the
        whole house is gone (everybody far or nearby, the Away or Vacation mode)
        the rooms are empty because of the house, not because nobody uses them.
        So while the house is on its way back (someone on the way home, or the
        preheating before the end of a vacation) a room with occupancy sensors
        counts as occupied, and once someone is home its count starts from then:
        it goes to eco only if nobody enters it for *Eco after no occupancy for*
        after the return. Guest mode counts as someone home; for a room with
        *Used by*, only its people count. Not after a start: an empty room stays
        empty over a restart (#46).
        """
        presence = house.presence_state or PRESENCE_HOME
        if room_users in (PRESENCE_FAR, PRESENCE_NEARBY):
            # Others are home (or guests), nobody the room is used by: gone for this room.
            state = "gone"
        elif house.guest:
            state = PRESENCE_HOME
        elif house.mode in (MODE_AWAY, MODE_VACATION) or vacation:
            state = "gone"
        elif presence in (PRESENCE_FAR, PRESENCE_NEARBY):
            state = "returning" if house.arriving or house.vacation_preheating(now) else "gone"
        else:
            state = PRESENCE_HOME
        if (
            self._house_away in ("gone", "returning")
            and state in ("returning", PRESENCE_HOME)
            and as_list(self.config.get(CONF_OCCUPANCY_SENSORS))
        ):
            self._last_occupied = now
            self._present_since = None
            self._occupancy_restored = False
        self._house_away = state

    def _note_schedule_step(self, now: datetime, state: ScheduleState | None) -> None:
        """A warmer level of the schedule begins: the occupancy count starts from it.

        Nobody was expected in the room before (asleep, out): the motion of the
        evening before must not put the warmed room on eco at once. It stays on
        the level for *Eco after no occupancy for*, unless someone comes in.
        """
        preset = state.preset if state is not None else None
        previous, self._schedule_level = self._schedule_level, preset
        if previous is None or preset is None or preset == previous:
            return
        if not as_list(self.config.get(CONF_OCCUPANCY_SENSORS)):
            return
        new, old = self.level_temp(preset), self.level_temp(previous)
        if new is not None and old is not None and new > old:
            self._last_occupied = now
            self._present_since = None
            self._occupancy_restored = False

    def _room_unoccupied(self, now: datetime) -> bool:
        """True when the room counts as empty (eco for no occupancy).

        Empty after the occupancy sensors were off for *Eco after no occupancy
        for*; occupied again after someone was present without a break for
        *Back from eco after presence of* (0 = at once). A presence that ends
        sooner leaves the room in eco and the count starts again.
        """
        self._occupancy_wakeup = None
        sensors = as_list(self.config.get(CONF_OCCUPANCY_SENSORS))
        if not sensors:
            self._present_since = None
            return False
        since = self._last_occupied or self._started_at
        empty = now - since >= timedelta(minutes=float(self.config[CONF_OCCUPANCY_MINUTES]))
        present = any(
            (st := self.hass.states.get(eid)) is not None and st.state == STATE_ON
            for eid in sensors
        )
        if not present:
            self._present_since = None
            # Nobody seen since the start: the count runs from it, and goes on over a
            # restart from there.
            self._last_occupied = since
            if self._last_occupied != self._last_occupied_saved:
                # The last presence, kept once the room is empty.
                self._last_occupied_saved = self._last_occupied
                self.house.async_save()
            if not empty:
                self._occupancy_wakeup = since + timedelta(
                    minutes=float(self.config[CONF_OCCUPANCY_MINUTES])
                )
            return empty
        back = timedelta(
            minutes=min(
                float(self.config.get(CONF_OCCUPANCY_RETURN_MINUTES, 0) or 0),
                OCCUPANCY_RETURN_MAX,
            )
        )
        restored, self._occupancy_restored = self._occupancy_restored, False
        if empty and back > timedelta(0) and not restored:
            self._present_since = self._present_since or now
            if now - self._present_since < back:
                self._occupancy_wakeup = self._present_since + back
                return True
        self._present_since = None
        self._last_occupied = now
        return False

    def _room_occupied(self, now: datetime) -> bool:
        """True while the room counts as occupied (*Raise when occupied*).

        Occupied after someone was present without a break for *Raise after
        presence of* (0 = at once); a presence that ends sooner counts for
        nothing and the count starts again. Occupied until nobody was seen for
        *Back to the schedule after no presence for*: the end of the presence is
        when the last sensor turned off (or became unavailable). Nothing is kept
        over a restart: the room follows its schedule until a presence is seen.
        """
        self._occupancy_wakeup = None
        sensors = as_list(self.config.get(CONF_OCCUPANCY_SENSORS))
        if not sensors:
            self._raise_present_since = self._raise_last_seen = self._raise_ended = None
            self._raised = False
            return False
        states = [self.hass.states.get(eid) for eid in sensors]
        present = any(st is not None and st.state == STATE_ON for st in states)
        up = timedelta(
            minutes=min(
                max(float(self.config.get(CONF_OCCUPIED_MINUTES) or 0), 0.0),
                OCCUPANCY_RETURN_MAX,
            )
        )
        end = timedelta(minutes=max(float(self.config.get(CONF_OCCUPIED_END_MINUTES) or 0), 1.0))
        if present:
            self._raise_last_seen = now
            self._raise_ended = None
            if self._raised:
                return True
            self._raise_present_since = self._raise_present_since or now
            if now - self._raise_present_since >= up:
                self._raised = True
                self._raise_present_since = None
                return True
            self._occupancy_wakeup = self._raise_present_since + up
            return False
        self._raise_present_since = None
        if not self._raised:
            return False
        if self._raise_ended is None:
            # The presence ended when the last sensor turned off, not at the next
            # look. Kept from then: a sensor that keeps going between off and
            # unavailable does not move the end again.
            self._raise_ended = max(
                [
                    self._raise_last_seen or now,
                    *(st.last_changed for st in states if st is not None),
                ]
            )
        last = self._raise_ended
        if now - last >= end:
            self._raised = False
            self._raise_last_seen = self._raise_ended = None
            return False
        self._occupancy_wakeup = last + end
        return True
