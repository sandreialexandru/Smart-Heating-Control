"""The heat of the room: keeping it open and topping it up for the heat source, the demand, the learning, the next wakeup and the record of decisions."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

from homeassistant.const import (
    ATTR_TEMPERATURE,
    STATE_OFF,
)
from homeassistant.util import dt as dt_util

from .const import (
    COMMAND_HVAC,
    CONF_BOILER_ENTITY,
    CONF_CIRCUIT,
    CONF_HYSTERESIS,
    CONF_STARTS_HOUSE_SOURCE,
    CONF_TOLERANCE_HOT,
    CONF_TOP_UP,
    CONF_USE_HOUSE_SOURCE,
    DOMAIN,
    EVENT_DECISION_CHANGED,
    MODE_OFF,
    MODE_SUMMER,
    RULE_DEVICE_MODE,
    RULE_MAX,
    RULE_OVERRIDE,
    RULE_PAUSE,
    RULE_SAFETY,
    RULE_SCHEDULE,
    RULE_VALVE_EXERCISE,
    SOURCE_CLIMATE,
    SOURCE_GT,
    SOURCE_SWITCH,
)
from .device_trust import FALLBACK, OWN, TRUSTED, Verdict, judge
from .engine import (
    KIND_NONE,
    KIND_OFF,
    KIND_PRESET,
    KIND_TEMPERATURE,
    Decision,
    Target,
)
from .learning import ThermalLearner
from .schedule import (
    ScheduleState,
)
from .util import (
    climate_temp,
    valid,
)

# The same logger as the rest of the room, so the log lines keep their name.
_LOGGER = logging.getLogger(__name__.rsplit(".", 1)[0] + ".room")


class RoomHeating:
    """The heat of the room: keeping it open and topping it up for the heat source, the demand, the learning, the next wakeup and the record of decisions."""

    @property
    def kept_open(self) -> bool:
        """The TRVs are kept open for the heat source (the last room that asked for heat)."""
        return self.decision is not None and self.decision.key == "keep_open"

    @property
    def topped_up(self) -> bool:
        """Heating up to its target while the heat source runs for other rooms."""
        return self.decision is not None and self.decision.key == "top_up"

    @property
    def opened_for_source(self) -> bool:
        """The TRVs or relay are on for the heat source of the house, not for the
        room itself (kept open, or topped up): the room asks for no heat."""
        return self.kept_open or self.topped_up

    @property
    def can_top_up(self) -> bool:
        """The room may be topped up: TRVs or a relay on the heat source of the
        house, with the option on."""
        return (
            bool(self.config.get(CONF_TOP_UP))
            and self.source in (SOURCE_CLIMATE, SOURCE_SWITCH)
            and not self.follows_source  # it heats anyway while the source runs
            and self.uses_house_source
            and bool(self.house.options.get(CONF_BOILER_ENTITY))
            # Heated by its second device instead: its own devices stay back.
            and not self.second_in_use
        )

    @property
    def tolerance_cold(self) -> float:
        """How far below the target the heating starts (°C): the field once named hysteresis."""
        return float(self.config[CONF_HYSTERESIS])

    @property
    def tolerance_hot(self) -> float:
        """How far above the target the heating stops (°C); the cold one when not set."""
        value = self.config.get(CONF_TOLERANCE_HOT)
        return float(self.config[CONF_HYSTERESIS] if value is None else value)

    def heat_band(self, temperature: float) -> tuple[float, float]:
        """(below, above) the temperature where the heating starts and stops.

        The cold and hot tolerance of the room. At the frost protection the cold
        tolerance on both sides, as the hysteresis was before: a hot tolerance of
        0 does not make a band of 0 there (on and off at each reading).
        """
        if abs(temperature - self.frost_temp()) < 0.005:
            return self.tolerance_cold, self.tolerance_cold
        return self.tolerance_cold, self.tolerance_hot

    def _in_band_demand(self, current: float, target: float) -> bool:
        """Asks for heat by the band: at or below its bottom, or inside it while heating."""
        below, above = self.heat_band(target)
        current = round(current, 2)
        return current <= round(target - below, 2) or (
            current < round(target + above, 2) and self.heat_demand
        )

    def _in_top_up_band(self) -> bool:
        """A little below the target: inside the hysteresis, not asking yet."""
        current, target = self.current_temp, self.target_temperature
        if current is None or target is None:
            return False
        return round(target - self.tolerance_cold, 2) < round(current, 2) < target

    def top_up_wanted(self, active: bool) -> bool:
        """While the heat source runs: a little below the target (inside the
        hysteresis, so not asking yet), up to the target. Its circuit, if any,
        must be open already (a pump is not started for a few tenths)."""
        # The room kept open now is not topped up; one just released (another
        # room asks) goes on at once, its TRVs not closed in between.
        if not self.can_top_up or self.house.keep_open_room == self.id:
            return False
        if not active and self.heat_demand and not self.kept_open:
            return False
        if self.circuit is not None and self.house.circuit_on(self.circuit) is not True:
            return False
        self._track_top_up(active)
        # Topped up to its target once, it is not topped up again until it fell
        # by the whole hysteresis (it asks itself there) or got another target:
        # no loop of a tenth of a degree. Reaching the target by its own heating
        # does not count: the next time it is a little below, it is topped up.
        return not self._top_up_reached and self._in_top_up_band()

    def _track_top_up(self, active: bool = False) -> None:
        """Topped up to its target: enough; down by the whole hysteresis, or
        another target: it may be topped up again."""
        current, target = self.current_temp, self.target_temperature
        if current is None or target is None:
            return
        if self._top_up_target is not None and abs(target - self._top_up_target) > 1e-9:
            # Another target (e.g. sleep 18 -> home 21 at 06:00).
            self._top_up_reached = False
        self._top_up_target = target
        if active and current >= target:
            self._top_up_reached = True
        elif round(current, 2) <= round(target - self.tolerance_cold, 2):
            self._top_up_reached = False

    @property
    def follows_source(self) -> bool:
        """A relay room without a relay: plain radiators on the heat source of the
        house. It asks for heat by its sensor (a relay of its own, but virtual) and
        heats whenever the heat source runs, for it or for other rooms."""
        return self.source == SOURCE_SWITCH and not self.switches and self.uses_house_source

    @property
    def can_keep_open(self) -> bool:
        """A room with TRVs that heats from the heat source of the house (not while
        its second device heats it instead: its TRVs stay back)."""
        return self.source == SOURCE_CLIMATE and self.uses_house_source and not self.second_in_use

    @property
    def keep_open_needs_heat(self) -> bool:
        """Kept open, but the room itself is cold enough to ask for heat again."""
        return (
            self.current_temp is not None
            and self.target_temperature is not None
            and round(self.current_temp, 2)
            <= round(self.target_temperature - self.tolerance_cold, 2)
        )

    def _keep_open_temp(self) -> float:
        """What the TRVs get while kept open: the maximum of the room, within theirs."""
        value = self.max_temp()
        device_max = self.device_max_temp()
        return value if device_max is None else min(value, device_max)

    def _note_decision(self, decision: Decision) -> None:
        """What a decision means for a manual change and the optimal stop."""
        if self.override is not None and decision.rule == RULE_OVERRIDE:
            self.override["applied"] = True
        if self.override is not None and decision.rule not in (
            RULE_OVERRIDE,
            RULE_PAUSE,
            RULE_MAX,
            RULE_DEVICE_MODE,
        ):
            # A higher rule changes the devices while the manual change lasts:
            # what the person set is set again afterwards. (Pause sends nothing;
            # the maximum limits the manual value for good.)
            self.override["interrupted"] = True
        if self.stop_cancelled and decision.rule == RULE_SCHEDULE:
            decision.description += " (optimal stop cancelled: the room got colder than expected)"
            decision.params = {**decision.params, "stop_cancelled": True}

    def _learn(self, now: datetime) -> None:
        """Learn how fast the room heats and cools (in the cold season only)."""
        house = self.house
        # Not in mode Off or Summer, nor outside the heating season.
        if house.season_active and house.mode not in (MODE_OFF, MODE_SUMMER):
            outdoor = house.outdoor_now
            # An episode is not used with a window open or another device heating
            # the room, when the outdoor
            # temperature of a house that has one became unknown, when the
            # state of the heat source is unknown, or during the valve exercise.
            # Nor while the TRVs are kept open for the heat source (the leftover
            # heat would look like a room that cools slowly).
            disturbed = (
                self._window_sensor_open()
                or self.other_heat is not None
                or self.second_heating
                or len(self.managed_climates) < len(self.climates)
                or (house.outdoor_configured and outdoor is None)
                or self.source_unknown
                or self._exercise_until is not None
                or self.opened_for_source
                or self._devices_unavailable()
            )
            seen = (now, self.heating, self.current_temp, outdoor)
            rest = (house.outdoor_configured, house.sun_now)
            if not self._regulates_itself():
                self.learned_on_approach, self.learner_next = False, None
                was_learned = self.learner.learned
                self.learner.observe(*seen, disturbed, *rest)
                if was_learned:
                    # Heating only a little (a mild spell, short runs of a strong
                    # floor) must not send it back to learning (#129).
                    self.learner.stay_learned()
                return
            holding = self._approach.holding(
                self.heating, self.current_temp, self.target_temperature
            )
            if not self.learned_on_approach and self.learner_next is None:
                if self.learner.fits[0].windows:
                    self.learner_next = ThermalLearner()
                else:
                    self.learned_on_approach = True
            if self.learner_next is None:
                was_learned = self.learner.learned
                self.learner.observe(*seen, disturbed or holding, *rest)
                if was_learned:
                    self.learner.stay_learned()
                return
            self.learner.observe(*seen, disturbed, *rest)
            self.learner_next.observe(*seen, disturbed or holding, *rest)
            if self.learner_next.learned:
                self.learner, self.learner_next = self.learner_next, None
                self.learned_on_approach = True
        else:
            # Nothing to learn, but the radiators and the walls cool down all the same.
            for learner in (self.learner, self.learner_next):
                if learner is not None:
                    learner.follow(now, self.heating, self.current_temp)

    def _regulates_itself(self) -> bool:
        """The devices hold the target on their own, opening more or less.

        Not a Generic Thermostat, a relay, on / off control or the TRV boost:
        those heat fully or not at all.
        """
        return self._boost_capable and not self.boost

    def _devices_unavailable(self) -> bool:
        """True when the room has devices and none of them is available: what the
        radiators do is then unknown (a TRV that dropped out stays where it was,
        open or closed), so the episode is not learned from."""
        devices = list(self.climates) + list(self.switches)
        return bool(devices) and not any(valid(self.hass.states.get(e)) for e in devices)

    def _next_wakeup(self, now: datetime, state: ScheduleState | None) -> datetime | None:
        """When to look again: the next change of the schedule, an end, a start."""
        wakeups = []
        if state and state.next_change:
            wakeups.append(state.next_change)
        if self.override and self.override.get("until"):
            wakeups.append(self.override["until"])
        if self._exercise_until:
            wakeups.append(self._exercise_until)
        # The arrival or departure delay of the people the room is used by ends.
        if self._users_due is not None and self._users_due > now:
            wakeups.append(self._users_due)
        # The room becomes empty, or occupied again after the presence time.
        if self._occupancy_wakeup is not None and self._occupancy_wakeup > now:
            wakeups.append(self._occupancy_wakeup)
        # The end of the minimum on / off time the relay waits for.
        if self.relay_waiting and self._relay_wait_until is not None:
            wakeups.append(self._relay_wait_until)
        # The end of the minimum on / off time a second device waits for.
        second_wait = getattr(self, "_second_wait_until", None)
        if second_wait is not None and second_wait > now:
            wakeups.append(second_wait)
        # The moment the next optimal start / stop is expected to begin (worked
        # out again at every evaluation, so the wakeup moves with it).
        estimate = self.next_estimate
        if estimate and estimate.get("started_at") is None and estimate.get("minutes"):
            begin = estimate["change"] - timedelta(minutes=float(estimate["minutes"]))
            if begin > now:
                wakeups.append(begin)
        return min(wakeups) if wakeups else None

    def _device_setpoint(self) -> float | None:
        """Highest temperature set on the thermostats (not for on / off control)."""
        if self.source == SOURCE_SWITCH or self.command_mode == COMMAND_HVAC:
            return None
        values = [
            v
            for entity_id in self.managed_climates
            if (v := climate_temp(self.hass, self.hass.states.get(entity_id), ATTR_TEMPERATURE))
            is not None
        ]
        return max(values) if values else None

    @property
    def uses_house_source(self) -> bool:
        """True when the room heats from the heat source of the house (the default)."""
        # The default is never used (the config has every key): not mutated.
        return bool(self.config.get(CONF_USE_HOUSE_SOURCE, True))  # pragma: no mutate

    @property
    def circuit(self) -> str | None:
        """The relay of the heating circuit of the room (a circuit of the house), if any."""
        circuit = self.config.get(CONF_CIRCUIT)
        # Without a heat source every room may be on a zone valve.
        if not circuit or (self.house.source_entity and not self.uses_house_source):
            return None
        return circuit if circuit in self.house.circuits else None

    @property
    def starts_house_source(self) -> bool:
        """A room of the heat source that may start it (off: a secondary room).

        Secondary only in a house with a heat source (the form asks only then)
        and never the whole-house zone (the only room of the house).
        """
        if not self.uses_house_source:
            return False
        secondary = (
            not self.config.get(CONF_STARTS_HOUSE_SOURCE, True)  # pragma: no mutate
            and bool(self.house.options.get(CONF_BOILER_ENTITY))
            and not self.is_whole_house
        )
        return not secondary

    def _frost_holding(self) -> bool:
        """Frost protection started (heating off otherwise) and the device still heats."""
        previous = self.decision
        return (
            previous is not None
            and previous.rule == RULE_SAFETY
            and previous.target.kind == KIND_TEMPERATURE
            and previous.target.preset is None
            and self.heat_demand
        )

    def _supports_off(self) -> bool:
        """True when the devices can be turned off (else the frost temperature is used)."""
        if self.source == SOURCE_SWITCH or self.command_mode == COMMAND_HVAC:
            return True
        for entity_id in self.climates:
            state = self.hass.states.get(entity_id)
            if valid(state):
                return STATE_OFF in (state.attributes.get("hvac_modes") or [])  # type: ignore[union-attr]
        return True

    def _resolve_temperature(self, target: Target) -> float | None:
        """Temperature a target stands for (level, manual temperature or the thermostat)."""
        if target.kind == KIND_TEMPERATURE:
            return target.temperature
        if target.kind == KIND_PRESET and target.preset:
            return self.level_temp(target.preset)
        if target.kind == KIND_NONE and (stored := self._override_target()) is not None:
            return self._resolve_temperature(stored)
        if target.kind == KIND_NONE:
            for entity_id in self.managed_climates or self.climates:
                value = climate_temp(self.hass, self.hass.states.get(entity_id), ATTR_TEMPERATURE)
                if value is not None:
                    return value
        return None

    def _record(self, decision: Decision, now: datetime) -> None:
        """Keep the decision history and fire an event when the decision changes."""
        previous = self.decision
        if (
            previous is not None
            and previous.rule == decision.rule
            and previous.target == decision.target
        ):
            return
        entry = {
            "time": now.isoformat(),
            "rule": decision.rule,
            "target": decision.target.as_dict(),
            "description": decision.description,
            # The reason in any language (the panel), temperatures in °C.
            "key": decision.key,
            "params": dict(decision.params),
        }
        self.decisions.append(entry)
        _LOGGER.debug(
            "Room %s: decides %s (rule: %s, target: %s)",
            self.name,
            decision.description,
            decision.rule,
            entry["target"],
        )
        self.hass.bus.async_fire(
            EVENT_DECISION_CHANGED,
            {
                "room": self.name,
                "room_id": self.id,
                "old_rule": previous.rule if previous else None,
                "old_target": previous.target.as_dict() if previous else None,
                "rule": decision.rule,
                "target": decision.target.as_dict(),
                "reason": decision.description,
            },
        )

    def _account_runtime(self, now: datetime) -> None:
        """Add the heating time since the last evaluation."""
        if self._heating_since is not None:
            self.runtime_s += (now - self._heating_since).total_seconds()
            self._heating_since = now if self.heating else None

    def _update_demand(self) -> None:
        """Whether the room asks for heat (hvac_action, else the hysteresis; relays: on)."""
        demand = False
        if self._exercise_until is not None or self.opened_for_source:
            # The valves are exercised, or kept open or topped up for the heat
            # source: no heat is asked for.
            pass
        elif self.device_mode is not None:
            # Set by hand to cool (or dry, fan only): the room asks for no heat.
            self.device_verdicts = {}
        elif self.source == SOURCE_SWITCH or self.command_mode == COMMAND_HVAC:
            demand = bool(self._relay_on)
        elif self.boost:
            demand = self._boost_demand  # from the room sensor, with the hysteresis
        else:
            verdicts: dict[str, Verdict] = {}
            # Not a split set to cool next to TRVs that heat: it asks for no heat.
            for entity_id in self.managed_climates:
                state = self.hass.states.get(entity_id)
                expected = self.not_accepted.get(entity_id)
                if expected is not None and valid(state) and self._matches(state, expected):  # type: ignore[arg-type]
                    del self.not_accepted[entity_id]  # it holds the target again
                    expected = None
                elif (
                    expected is not None
                    and valid(state)
                    and state.state == STATE_OFF  # type: ignore[union-attr]
                    and entity_id not in self.not_accepted_off
                ):
                    # Turned off after it did not take the target (by hand): it is
                    # off now, it asks for no heat (not the room's reading for it).
                    del self.not_accepted[entity_id]
                    expected = None
                verdict = judge(
                    available=valid(state),
                    is_off=valid(state) and state.state == STATE_OFF,  # type: ignore[union-attr]
                    action=state.attributes.get("hvac_action") if valid(state) else None,  # type: ignore[union-attr]
                    current=climate_temp(self.hass, state, "current_temperature")
                    if valid(state)
                    else None,
                    target=climate_temp(self.hass, state, ATTR_TEMPERATURE)
                    if valid(state)
                    else None,
                    not_accepted=expected is not None,
                )
                verdicts[entity_id] = verdict
                if verdict.kind == TRUSTED:
                    demand = demand or verdict.heating
                elif verdict.kind == FALLBACK:
                    # It does not take the target: the room's own temperature and
                    # target decide, with the hysteresis (#104). The target of the
                    # room's devices (stepped back while a second device heats).
                    current = self.current_temp
                    target = (
                        self.primary_target_temperature
                        if self.second_in_use
                        else self.target_temperature
                    )
                    if (
                        current is not None
                        and target is not None
                        and self._in_band_demand(current, target)
                    ):
                        demand = True  # below the band, or inside it while heating
                elif verdict.kind == OWN:
                    # No hvac_action: heating is decided with the hysteresis, like a relay.
                    current, target = verdict.current, verdict.target
                    if self._in_band_demand(current, target):  # type: ignore[arg-type]
                        demand = True
            self.device_verdicts = verdicts
            if self._top_up_settle:
                if self._in_top_up_band():
                    demand = False
                else:
                    self._top_up_settle = False
            # Frost protection from the room sensor (the TRVs are boosted for it).
            demand = demand or self._boost_demand
        if demand != self.heat_demand:
            self.demand_since = dt_util.utcnow()
            _LOGGER.debug(
                "Room %s: %s heat (room at %s °C, target %s °C%s)",
                self.name,
                "asks for" if demand else "no longer asks for",
                self.current_temp,
                self.target_temperature,
                "".join(f", {e}: {v.kind}" for e, v in self.device_verdicts.items()),
            )
        self.heat_demand = demand
        self._update_heating()

    def _update_heating(self) -> None:
        """Whether the room heats now (its heating time)."""
        demand = self.heat_demand
        # Heating time: by the device when it says it heats (an on / off
        # thermostat keeps its own band while on, and can heat when told off).
        if (
            self.command_mode == COMMAND_HVAC
            and self.source != SOURCE_SWITCH
            and self._exercise_until is None
            and not self.opened_for_source
        ):
            device = self._device_heating()
            if device is not None:
                demand = device
        # The room heats only while its heat source runs: its own device (GT,
        # relay, on / off thermostat) and, when one is set, the heat source of
        # the house (the boiler that TRVs and zone valves wait for).
        configured, source_on = self.house.heat_source_state()
        configured = configured and self.uses_house_source
        self.source_unknown = configured and source_on is None
        heating = demand and (not configured or bool(source_on))
        if self.follows_source:
            # Plain radiators: they heat whenever the heat source runs, also for
            # other rooms (the room cannot stop them).
            heating = configured and bool(source_on)
        # On a circuit: only while its relay is on too (the pump or valve).
        if heating and self.circuit is not None:
            heating = self.house.circuit_on(self.circuit) is True
        now = dt_util.utcnow()
        # The two checks below overlap with _account_runtime (each evaluation): their
        # mutants change nothing visible.
        if heating and self._heating_since is None:  # pragma: no mutate
            self._heating_since = now
        if not heating and self._heating_since is not None:  # pragma: no mutate
            self._account_runtime(now)
            self._heating_since = None
        if heating != self.heating:
            self.heating_since = now
            self.heating_from = self.current_temp if heating else None
        self.heating = heating

    def _device_heating(self) -> bool | None:
        """Whether a thermostat of the room says it heats (None: none says).

        Only thermostats seen reporting heating once: one whose hvac_action
        stays on idle would count no heating at all.
        """
        known = []
        for entity_id in self.climates:
            state = self.hass.states.get(entity_id)
            if not valid(state):
                continue
            action = state.attributes.get("hvac_action")  # type: ignore[union-attr]
            if action == "heating" and entity_id not in self.reports_heating:
                self.reports_heating.add(entity_id)
                self.house.async_save()
            if action is not None and entity_id in self.reports_heating:
                known.append(action)
        return any(a == "heating" for a in known) if known else None

    @property
    def frost_demand(self) -> bool:
        """The room asks for heat to stay at the frost protection temperature."""
        # While a second device heats instead, the room's own devices ask only
        # for frost protection: their target, not the one of that device.
        target = self.primary_target_temperature if self.second_in_use else self.target_temperature
        if not self.heat_demand or target is None:
            return False
        return target <= self.frost_temp()

    def _device_minimum(self) -> float | None:
        """The highest min_temp of the thermostat entities (°C), when sent temperatures."""
        if self.source not in (SOURCE_CLIMATE, SOURCE_GT) or self.command_mode == COMMAND_HVAC:
            return None
        minimums = [
            value
            for entity_id in self.climates
            if (value := climate_temp(self.hass, self.hass.states.get(entity_id), "min_temp"))
            is not None
        ]
        return max(minimums) if minimums else None

    def held_at(self) -> float | None:
        """The minimum of its thermostats (°C) when the target is below it, else None.

        Home Assistant accepts no temperature below the min_temp of an entity: a
        target below it is held at that minimum (shown in the card).
        """
        target = self.target_temperature
        if (
            target is None
            or self.decision is None
            or self.decision.target.kind == KIND_OFF
            or (self.decision.target.preset and self.sends_preset(self.decision.target.preset))
        ):
            return None
        minimum = self._device_minimum()
        if minimum is None or minimum <= target + 0.05:
            return None
        return minimum

    def temperature_gap(self) -> float | None:
        """Degrees below the target (negative when above)."""
        if self.current_temp is None or self.target_temperature is None:
            return None
        if self.decision is None or self.decision.target.kind == KIND_OFF:
            return None
        # The valve exercise sets a high target only to open the valve: no room
        # is cold against it (#116).
        if self.decision.rule == RULE_VALVE_EXERCISE:
            return None
        return round(self.target_temperature - self.current_temp, 2)

    @property
    def domain(self) -> str:
        """Integration domain."""
        return DOMAIN
