"""The relays: the learned inertia, what a relay is doing and the check that it did what it was told."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta

from homeassistant.const import (
    STATE_OFF,
)
from homeassistant.core import Context, State
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util

from .const import (
    COMMAND_HVAC,
    CONF_INERTIA_CONTROL,
    CONF_MIN_OFF,
    CONF_MIN_ON,
    RULE_OVERRIDE,
    SOURCE_SWITCH,
    VERIFY_DELAY,
)
from .engine import (
    Target,
)
from .util import (
    valid,
)


class RoomRelay:
    """The relays: the learned inertia, what a relay is doing and the check that it did what it was told."""

    def _inertia_extreme(
        self, now: datetime, bottom: float | None = None
    ) -> Callable[[bool], float] | None:
        """The learned model for starting and stopping by the inertia (None: the band only).

        Only once the room learned its model and with *Use the learned
        inertia* on. At or below ``bottom`` (of the band) only the heat already
        given counts, not the sun to come: a cold room does not wait for it.
        """
        if not self.config.get(CONF_INERTIA_CONTROL, True) or self.current_temp is None:
            return None
        learner = self.learner
        if not learner.model.learned:
            return None
        house = self.house
        outdoor = house.outdoor_now
        sun = house.sun_ahead(now)
        current = self.current_temp
        below = bottom is not None and round(current, 2) <= round(bottom, 2)

        def extreme(heating: bool) -> float:
            ahead = None if below and not heating else sun
            value = learner.model.extreme(current, outdoor, learner.q, heating, ahead, learner.wall)
            if not heating:
                self._inertia_peak = value
            return value

        return extreme

    def _inertia_below(self, temperature: float) -> bool:
        """The learned inertia may also stop the heating below the band of ``temperature``.

        Never for the frost protection: at that target, or in a room as cold as it,
        the heating always runs.
        """
        frost = self.frost_temp()
        return temperature > frost + 0.005 and self.current_temp > frost

    @property
    def on_off_devices(self) -> list[str]:
        """The room's own devices SHC turns on and off (none: they regulate themselves)."""
        if self.source == SOURCE_SWITCH:
            return self.switches
        return self.climates if self.command_mode == COMMAND_HVAC else []

    def _note_on_by_us(self, entity_id: str, new: State | None, context: Context) -> None:
        """A relay reported: off, it is nobody's; on by our command (also one that
        answered after the call was given up), it is SHC's to turn off."""
        if entity_id not in self.on_off_devices or not valid(new):
            return
        if new.state == STATE_OFF:  # type: ignore[union-attr]
            self.relays_on.discard(entity_id)
        elif self.house.is_own_context(context) and self._sent_on(entity_id):
            self.relays_on.add(entity_id)

    def _sent_on(self, entity_id: str) -> bool:
        """The last state sent to a relay is on."""
        return self.sent.last_value(entity_id, "state") not in (None, STATE_OFF)

    def _note_relay_state(self, actual: bool, now: datetime) -> None:
        """Remember the real relay state; a switch from outside starts the minimum time."""
        if self._relay_on is not None and actual != self._relay_on:
            self._relay_changed = now
        self._relay_on = actual

    def _relay_must_wait(self, actual: bool, now: datetime) -> bool:
        """True while the minimum on / off time of the relay runs (and note until when)."""
        if self._relay_changed is None:
            return False
        minimum = timedelta(
            minutes=float(self.config[CONF_MIN_ON] if actual else self.config[CONF_MIN_OFF])
        )
        if now - self._relay_changed < minimum:
            self.relay_waiting = "min_on" if actual else "min_off"
            self._relay_wait_until = self._relay_changed + minimum
            return True
        return False

    def _relay_actual(self) -> bool | None:
        """True when a relay (or on / off thermostat) is on now.

        A device sent on or off that has not reported it yet (a Zigbee TRV or
        relay may confirm seconds later) is taken as sent, until it reports a
        change of its state (also a person's) or the verification delay ends:
        its older state read back is not the room's (#44).
        """
        if self.follows_source:
            # No relay: the room's own (virtual) relay, as last decided.
            return bool(self._relay_on)
        now = dt_util.utcnow()
        found: list[bool] = []
        for entity_id in self.switches if self.source == SOURCE_SWITCH else self.managed_climates:
            state = self.hass.states.get(entity_id)
            if not valid(state):
                continue
            pending = self.pending_command.get(entity_id, {}).get("state")
            if pending is not None and now - pending[2] < timedelta(seconds=VERIFY_DELAY):
                found.append(pending[1] != STATE_OFF)
            else:
                found.append(state.state != STATE_OFF)  # type: ignore[union-attr]
        if not found:
            return None
        return any(found)

    async def _async_verify_relay(self, expected: Target) -> None:
        """The relays (or on / off thermostats) that never reported the state sent
        to them get it once more, then an alert."""
        mismatched: list[tuple[str, str]] = []
        for entity_id in self.switches if self.source == SOURCE_SWITCH else self.managed_climates:
            state = self.hass.states.get(entity_id)
            pending = self.pending_command.get(entity_id, {}).get("state")
            # Reported (the command, or a person's change) or there already: fine.
            if pending is None or not valid(state):
                continue
            if (state.state != STATE_OFF) == (pending[1] != STATE_OFF):  # type: ignore[union-attr]
                continue
            mismatched.append((entity_id, pending[1]))
        if not mismatched:
            self._verify_attempts = 0
            self.house.clear_alert(f"verify_{self.id}")
            return
        self._verify_attempts += 1
        if self._verify_attempts == 1:
            sent = False
            for entity_id, value in mismatched:
                if self.source == SOURCE_SWITCH:
                    sent = await self._async_switch(entity_id, value != STATE_OFF) or sent
                else:
                    sent = (
                        await self._send(
                            entity_id, "set_hvac_mode", "hvac_mode", value, "state", force=True
                        )
                        or sent
                    )
            if sent:
                self._schedule_verify(expected)
            else:
                self._verify_attempts = 0
            return
        self._verify_attempts = 0
        on = mismatched[0][1] != STATE_OFF
        entities = [entity_id for entity_id, _ in mismatched]
        self.house.notify(
            f"verify_{self.id}",
            f"{self.name}: {', '.join(entities)} did not turn {'on' if on else 'off'}.",
            repeat=timedelta(hours=6),
            code="not_turned_on" if on else "not_turned_off",
            params={"entities": entities},
            room=self.id,
        )

    def _schedule_verify(self, target: Target) -> None:
        """Check later that the devices accepted the command; retry once, then alert."""
        if self._verify_unsub:
            self._verify_unsub()
            self._verify_unsub = None
        if self._stopped:
            return
        expected = target

        async def _verify(_now: datetime) -> None:
            """Compare the devices with the command sent."""
            self._verify_unsub = None
            # A manual change set by the card or a service has no target in the
            # decision (it is "respected"); its stored target is checked instead.
            current = (
                self._override_target()
                if self.decision is not None and self.decision.rule == RULE_OVERRIDE
                else self.decision.target
                if self.decision is not None
                else None
            )
            if current != expected:
                self._verify_attempts = 0
                return
            if self.source == SOURCE_SWITCH or self.command_mode == COMMAND_HVAC:
                await self._async_verify_relay(expected)
                return
            mismatched = []
            for eid in self.managed_climates:
                state = self.hass.states.get(eid)
                if not valid(state) or self._matches(state, expected):  # type: ignore[arg-type]
                    continue
                # Still not there after the command was sent again: a TRV that
                # holds its own limit (it may have held it already, so it reported
                # no change) is learned instead of the alert. Not at the first
                # check: a TRV may just not have reported yet.
                if (
                    self._verify_attempts >= 1
                    and self._learn_device_limit(eid, state)
                    and self._matches(state, expected)  # type: ignore[arg-type]
                ):
                    continue
                mismatched.append(eid)
            if not mismatched:
                self._verify_attempts = 0
                self.not_accepted.clear()
                self.house.clear_alert(f"verify_{self.id}")
                self._update_demand()
                return
            self._verify_attempts += 1
            if self._verify_attempts == 1:
                await self._async_apply(expected, force=True)
            else:
                self._verify_attempts = 0
                self.not_accepted = dict.fromkeys(mismatched, expected)
                self.not_accepted_off = {
                    eid
                    for eid in mismatched
                    if (st := self.hass.states.get(eid)) is not None and st.state == STATE_OFF
                }
                self._update_demand()
                self.house.notify(
                    f"verify_{self.id}",
                    f"{self.name}: {', '.join(mismatched)} did not accept "
                    f"{expected.describe(self.house.unit)}.",
                    repeat=timedelta(hours=6),
                    code="not_accepted",
                    params={"entities": mismatched, "target": expected.describe(self.house.unit)},
                    room=self.id,
                )

        self._verify_unsub = async_call_later(self.hass, VERIFY_DELAY, _verify)
