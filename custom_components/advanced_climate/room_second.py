"""A second device of the room: used instead of the room's own heating, or as a help.

The room's own heating (its thermostats, TRVs or relays) stays the main one.
A second device (an air conditioner, a heat pump, an electric heater, an
infrared panel...) can be used in two ways, chosen in the room settings:

- **Instead**: while the criterion of the room is met (solar surplus, cheap
  power, the outdoor temperature or an entity of its own), the second device
  heats the room and the room's own devices step back, as when another device
  heats it (``other_heat``). The room then asks no heat of the heat source of
  the house. A few degrees can be added on the second device.
- **Help**: while the room is far below its target, the second device heats
  with the room's own heating, until the room is close to its target.

Everything above the schedule still decides first: a window, the pause, the
modes Off and Summer, out of season, warm outside, frost protection. A manual
change made on the room's own devices is theirs: the room heats with them
while it lasts. Part of :class:`~.room.Room` (a mixin).
"""

from __future__ import annotations

import logging
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.components.climate import HVACAction
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_TEMPERATURE,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import Context, State
from homeassistant.util import dt as dt_util

from .const import (
    COMMAND_HVAC,
    CONF_MAX_TEMP,
    CONF_MIN_OFF,
    CONF_MIN_ON,
    CONF_PRICE_LOW,
    CONF_PRICE_LOW_ENTITY,
    CONF_PRICE_SENSOR,
    CONF_PV_SENSOR,
    CONF_SECOND_COMMAND,
    CONF_SECOND_CRITERION,
    CONF_SECOND_DEVICES,
    CONF_SECOND_ENTITY,
    CONF_SECOND_HELP,
    CONF_SECOND_HELP_BELOW,
    CONF_SECOND_HELP_CRITERION,
    CONF_SECOND_HELP_START,
    CONF_SECOND_INSTEAD,
    CONF_SECOND_OFFSET,
    CONF_SECOND_OUTDOOR,
    CONF_SECOND_PV_THRESHOLD,
    CONF_SECOND_SWITCH_MINUTES,
    CRITERION_CHEAP,
    CRITERION_COLD,
    CRITERION_ENTITY,
    CRITERION_MILD,
    CRITERION_NONE,
    CRITERION_PV,
    HEAT_SOURCE_AUTO,
    HEAT_SOURCE_PRIMARY,
    HEAT_SOURCE_SECONDARY,
    MAX_DECISION_LOG,
    PRESET_AWAY,
    PRESET_FROST,
    RULE_FAR,
    RULE_HOUSE_AWAY,
    RULE_MAX,
    RULE_NEARBY,
    RULE_OCCUPIED,
    RULE_OPTIMAL_START,
    RULE_OPTIMAL_STOP,
    RULE_OVERRIDE,
    RULE_ROOM_USERS,
    RULE_SCHEDULE,
    RULE_SENSOR_FALLBACK,
    RULE_UNOCCUPIED,
    RULE_VACATION,
    SECOND_HELPING,
    SECOND_INSTEAD,
    VERIFY_DELAY,
)
from .device_echo import SentValues, close, step_margin
from .engine import (
    KIND_PRESET,
    KIND_TEMPERATURE,
    MAX_TOTAL_OFFSET,
    Decision,
    Target,
    on_off_wanted,
)
from .room_common import SENT_RECENT, SENT_STABLE
from .room_devices import _APPLYING
from .source_choice import SourceChooser
from .util import (
    as_list,
    climate_temp,
    float_attr,
    float_state,
    from_celsius,
    iso,
    system_unit,
    valid,
)

if TYPE_CHECKING:
    from .house import House

# The same logger as the rest of the room, so the log lines keep their name.
_LOGGER = logging.getLogger(__name__.rsplit(".", 1)[0] + ".room")

# Turned on and off by the room sensor: the target sent to a thermostat while on,
# above the room's (within the maximum of the house), so it heats; not the maximum
# itself, so a device left on (Home Assistant stopped) does not heat that far.
SECOND_ON_OFF_ABOVE = 2.0
# A command a device has not taken is sent once more after the check delay, then
# not again for this long (no command every few minutes to a device that beeps).
SECOND_RETRY_AFTER = timedelta(minutes=30)

# The rules under which the room heats to a level of its own: the second device
# may take over (or help). Not frost protection, a window, a pause, the modes Off
# and Summer, out of season, warm outside, the valve exercise or another device
# heating the room: those decide for every device of the room.
SECOND_RULES = frozenset(
    {
        RULE_SCHEDULE,
        RULE_OPTIMAL_START,
        RULE_OPTIMAL_STOP,
        RULE_VACATION,
        RULE_HOUSE_AWAY,
        RULE_FAR,
        RULE_NEARBY,
        RULE_ROOM_USERS,
        RULE_UNOCCUPIED,
        RULE_OCCUPIED,
        RULE_SENSOR_FALLBACK,
    }
)
# The modes a thermostat heats in (it can be used as a second device).
_HEAT_MODES = frozenset({"heat", "auto", "heat_cool"})
# The levels that get no extra degrees on the second device: an empty house, frost.
_NO_OFFSET = frozenset({PRESET_AWAY, PRESET_FROST})


@dataclass(slots=True)
class SecondPlan:
    """What the second device does now."""

    # Instead, help, or None (not used).
    use: str | None = None
    # Its temperature (°C): what a thermostat gets, or where a relay stops.
    target: float | None = None
    # The devices used now (the usable ones).
    devices: list[str] = field(default_factory=list)
    # Why it is used: "criterion", "chosen" (the select), "help", "optimal_start".
    why: str | None = None
    # Wanted but not usable now: "unavailable", "off_by_hand", "below_minimum",
    # "no_temperature", "cooling".
    fallback: str | None = None
    # In a pause nothing is sent.
    hold: bool = False


class RoomSecond:
    """The second device of a room (mixin of the room)."""

    house: House

    def _init_second(self, stored: dict[str, Any]) -> None:
        """The state of the second device (from the saved state)."""
        saved = stored.get("second") or {}
        self.second_chooser = SourceChooser(
            saved.get("choice"), saved.get("active"), saved.get("decided")
        )
        # The devices SHC turned on (it turns off only those).
        self._second_on: set[str] = set(saved.get("on") or [])
        # Turned off by a person while SHC used them: left alone until SHC
        # stops wanting them, or the person turns them on again.
        self._second_off_by_hand: set[str] = set(saved.get("off_by_hand") or [])
        # The devices seen as second devices of the room. One added now is SHC's
        # from the start: found on, it is SHC's to turn off when not needed (a
        # device kept for help waits off), never "turned on by a person". A room
        # saved before this was kept counts its devices as seen.
        devices = set(self.second_devices)
        if "known" in saved or not stored:
            known = set(saved.get("known") or []) & devices
        else:
            known = devices
        self._second_known: set[str] = known
        self._second_new: set[str] = devices - known
        # The last value sent to each (a thermostat's temperature, or on / off).
        self._second_sent: dict[str, Any] = {}
        self._second_sent_at: dict[str, datetime] = {}
        # What was sent and what each device showed before (a late report of
        # an older value is no person's change), as for the room's own devices.
        self._second_echo = SentValues(SENT_RECENT, SENT_STABLE)
        # Each command tried: (entity, "state" | "temperature") -> (value, times, when).
        self._second_tries: dict[tuple[str, str], tuple[Any, int, datetime]] = {}
        # When each device switched last by the room temperature (its minimum
        # on / off time, those of the room), and the end of a minimum time waited for.
        self._second_switched: dict[str, datetime] = {}
        self._second_wait_until: datetime | None = None
        self.second_runtime_s = float(stored.get("second_runtime_s", 0.0))
        self._second_since: datetime | None = None
        self.second_plan = SecondPlan()
        self.second_heating = False
        # Helping now (the band: from the help threshold up to near the target).
        self._second_helping = False
        # When the second device started and stopped, and why (the history of the panel).
        self.second_log: deque[dict[str, Any]] = deque(
            stored.get("second_log") or [], maxlen=MAX_DECISION_LOG
        )
        last = self.second_log[-1] if self.second_log else {}
        self._second_logged: tuple[Any, ...] = (last.get("use"), last.get("fallback"))

    def second_as_dict(self) -> dict[str, Any]:
        """What is kept over a restart."""
        chooser = self.second_chooser
        return {
            "choice": chooser.choice,
            "active": chooser.active,
            "decided": chooser.decided,
            "on": sorted(self._second_on),
            "off_by_hand": sorted(self._second_off_by_hand),
            "known": sorted(self._second_known),
        }

    def _second_take_new(self) -> None:
        """A second device just added, seen for the first time: SHC's if on."""
        if not self._second_new:
            return
        for entity_id in list(self._second_new):
            state = self.hass.states.get(entity_id)
            if not valid(state):
                continue  # seen when it reports
            assert state is not None
            self._second_new.discard(entity_id)
            self._second_known.add(entity_id)
            if _is_on(state) and not (
                entity_id.startswith("climate.")
                and self.house.unmanaged_mode(entity_id) is not None
            ):
                self._second_on.add(entity_id)
        self.house.async_save()

    # ------------------------------------------------------------------
    # Settings
    # ------------------------------------------------------------------
    @property
    def second_devices(self) -> list[str]:
        """The second devices of the room."""
        return as_list(self.config.get(CONF_SECOND_DEVICES))

    @property
    def second_instead_on(self) -> bool:
        """Used instead of the room's own heating (not for plain radiators, which
        cannot be stopped: they heat whenever the heat source runs)."""
        return (
            bool(self.second_devices)
            and bool(self.config.get(CONF_SECOND_INSTEAD))
            and not self.follows_source
        )

    @property
    def second_help_on(self) -> bool:
        """Used as a help of the room's own heating."""
        return bool(self.second_devices) and bool(self.config.get(CONF_SECOND_HELP))

    @property
    def second_in_use(self) -> bool:
        """The second device is used instead of the room's own heating now."""
        return self.second_plan.use == SECOND_INSTEAD

    def _second_on_off(self, entity_id: str) -> bool:
        """Turned on and off by the room sensor: a relay, or a thermostat so commanded."""
        if not entity_id.startswith("climate."):
            return True
        return self.config.get(CONF_SECOND_COMMAND) == COMMAND_HVAC

    @property
    def second_criterion(self) -> str:
        """The criterion of the room; none when it cannot work (what it reads is missing)."""
        criterion = self.config.get(CONF_SECOND_CRITERION) or CRITERION_NONE
        opts = self.house.options
        works = {
            CRITERION_PV: bool(opts.get(CONF_PV_SENSOR)),
            CRITERION_CHEAP: bool(opts.get(CONF_PRICE_SENSOR))
            and (
                opts.get(CONF_PRICE_LOW) not in (None, "") or bool(opts.get(CONF_PRICE_LOW_ENTITY))
            ),
            CRITERION_MILD: self.house.outdoor_configured,
            CRITERION_COLD: self.house.outdoor_configured,
            CRITERION_ENTITY: bool(self.config.get(CONF_SECOND_ENTITY)),
        }
        return criterion if works.get(criterion) else CRITERION_NONE

    def second_criterion_on(self) -> bool | None:
        """The criterion of the room is met now (None: unknown now)."""
        criterion = self.second_criterion
        house = self.house
        if criterion == CRITERION_PV:
            surplus = float_state(self.hass, house.options.get(CONF_PV_SENSOR))
            threshold = float(self.config.get(CONF_SECOND_PV_THRESHOLD) or 0)
            return None if surplus is None else surplus >= threshold
        if criterion == CRITERION_CHEAP:
            price = float_state(self.hass, house.options.get(CONF_PRICE_SENSOR))
            low = house.price_limit("low")
            return None if price is None or low is None else price <= low
        if criterion in (CRITERION_MILD, CRITERION_COLD):
            outdoor = house.outdoor_now
            limit = float(self.config.get(CONF_SECOND_OUTDOOR) or 0)
            if outdoor is None:
                return None
            return outdoor > limit if criterion == CRITERION_MILD else outdoor < limit
        if criterion == CRITERION_ENTITY:
            state = self.hass.states.get(self.config[CONF_SECOND_ENTITY])
            return state.state == STATE_ON if valid(state) else None  # type: ignore[union-attr]
        return None

    @property
    def second_options(self) -> list[str]:
        """The choices of the select: Automatic only with a criterion that works."""
        manual = [HEAT_SOURCE_PRIMARY, HEAT_SOURCE_SECONDARY]
        return [HEAT_SOURCE_AUTO, *manual] if self.second_criterion != CRITERION_NONE else manual

    @property
    def second_choice(self) -> str:
        """The choice that applies (Automatic without a criterion: the room's own heating)."""
        return self.second_chooser.effective_choice(self.second_criterion != CRITERION_NONE)

    @property
    def _second_delay(self) -> timedelta:
        return timedelta(minutes=float(self.config.get(CONF_SECOND_SWITCH_MINUTES) or 0))

    def second_switch_at(self) -> datetime | None:
        """When Automatic will switch (the criterion changed, not for long yet)."""
        if self.second_choice != HEAT_SOURCE_AUTO:
            return None
        return self.second_chooser.switch_at(self.second_criterion_on(), self._second_delay)

    async def async_set_second_choice(self, option: str) -> None:
        """The select: Automatic, the room's own heating or the second device."""
        if option not in self.second_options:
            raise ValueError(f"Unknown choice {option}")
        self.second_chooser.choice = option
        self.house.async_save()
        await self.house.async_evaluate_or_notify()

    def _second_wanted(self, now: datetime) -> bool:
        """The criterion (after the switching time) or the select asks for the second device."""
        chooser = self.second_chooser
        auto = self.second_criterion != CRITERION_NONE
        want = chooser.wanted(now, self.second_criterion_on(), auto, self._second_delay)
        chooser.active = want
        return want == HEAT_SOURCE_SECONDARY

    # ------------------------------------------------------------------
    # The plan
    # ------------------------------------------------------------------
    def _second_rule_ok(self, decision: Decision, instead: bool) -> bool:
        """The room heats to a level of its own now: the second device may be used.

        A manual change: used instead only for one set from the card, a service
        or the second device itself (the room's own devices changed by hand are
        theirs while it lasts); as a help for any.
        """
        if decision.rule in SECOND_RULES:
            return decision.key != "no_profile"
        if decision.rule == RULE_MAX:
            return decision.key == "max_level"
        if decision.rule == RULE_OVERRIDE and self.override:
            if not instead:
                return True
            source = self.override.get("source_device")
            return self._override_target() is not None and source not in self.climates
        return False

    def _second_temperature(self, decision: Decision, instead: bool) -> float | None:
        """The temperature of the second device (°C) for the decision.

        Used instead, the extra degrees of the room replace the PV surplus
        adjustment of the house (not both); not on away or frost protection,
        nor over a manual change. Always within frost protection and the maximum.
        """
        target = decision.target
        preset = target.preset
        if decision.rule == RULE_OVERRIDE:
            stored = self._override_target()
            temp = self._resolve_temperature(stored) if stored is not None else None
            if temp is None:
                temp = self.target_temperature
            return None if temp is None else self._second_limited(temp)
        if decision.key in ("keep_open", "top_up"):
            temp = decision.params.get("temperature")
        elif target.kind == KIND_TEMPERATURE:
            temp = target.temperature
        elif target.kind == KIND_PRESET and preset:
            temp = self.level_temp(preset)
        else:
            temp = None
        if temp is None:
            return None
        if instead and preset not in _NO_OFFSET:
            offsets = list(decision.offsets)
            applied = _clamp(sum(delta for _label, delta in offsets))
            base = temp - applied
            kept = sum(delta for label, delta in offsets if label != "pv_surplus")
            extra = float(self.config.get(CONF_SECOND_OFFSET) or 0)
            temp = round(base + _clamp(kept + extra), 1)
        return self._second_limited(temp)

    def _second_limited(self, temp: float) -> float:
        """Within frost protection and the maximum of the house."""
        return min(max(temp, self.frost_temp()), float(self.house.options[CONF_MAX_TEMP]))

    def _second_unusable(self, entity_id: str, temp: float) -> str | None:
        """Why a second device cannot be used now (None: it can)."""
        state = self.hass.states.get(entity_id)
        if not valid(state):
            return "unavailable"
        assert state is not None
        if entity_id in self._second_off_by_hand:
            return "off_by_hand"
        if entity_id.startswith("climate."):
            if self.house.unmanaged_mode(entity_id) is not None:
                return "cooling"  # set by hand to cool: the person's
            if "heat" not in (state.attributes.get("hvac_modes") or []):
                # Only auto / heat_cool: it might cool a room warmer than its target.
                return "no_heat_mode"
            minimum = climate_temp(self.hass, state, "min_temp")
            if not self._second_on_off(entity_id) and minimum is not None and temp < minimum - 0.05:
                # It cannot hold the temperature (an AC that goes no lower than 16).
                return "below_minimum"
        if self._second_on_off(entity_id) and self.current_temp is None:
            return "no_temperature"
        return None

    def _second_plan_for(self, now: datetime, decision: Decision) -> SecondPlan:
        """What the second device does now."""
        devices = self.second_devices
        if not devices:
            return SecondPlan()
        self._second_take_new()
        # The criterion is followed also while the device is not used (the
        # switching time counts from its change).
        if not self.second_instead_on and self.second_chooser.choice != HEAT_SOURCE_AUTO:
            # No select without Instead: a choice left from before is no choice.
            self.second_chooser.choice = HEAT_SOURCE_AUTO
        wanted = self._second_wanted(now) if self.second_instead_on else False
        help_allowed = self.second_help_on and (
            self.second_instead_on
            or not self.config.get(CONF_SECOND_HELP_CRITERION)
            or self._second_wanted(now)
        )
        if self.house.paused:
            return SecondPlan(hold=True)
        fallback = None
        if wanted and self._second_rule_ok(decision, instead=True):
            temp = self._second_temperature(decision, instead=True)
            if temp is not None:
                usable, fallback = self._second_usable(temp)
                if usable:
                    why = "criterion" if self.second_choice == HEAT_SOURCE_AUTO else "chosen"
                    self._second_helping = False
                    return SecondPlan(SECOND_INSTEAD, temp, usable, why)
        if help_allowed and self._second_rule_ok(decision, instead=False):
            temp = self._second_temperature(decision, instead=False)
            why = self._second_help_band(decision, temp)
            if temp is not None and why is not None:
                usable, reason = self._second_usable(temp)
                if usable:
                    return SecondPlan(SECOND_HELPING, temp, usable, why)
                fallback = fallback or reason
        self._second_helping = False
        return SecondPlan(fallback=fallback)

    def _second_usable(self, temp: float) -> tuple[list[str], str | None]:
        """The devices usable for ``temp``, and why the first other one is not."""
        usable: list[str] = []
        reason = None
        for entity_id in self.second_devices:
            why = self._second_unusable(entity_id, temp)
            if why is None:
                usable.append(entity_id)
            elif reason is None:
                reason = why
        return usable, reason

    def _second_help_band(self, decision: Decision, temp: float | None) -> str | None:
        """Helping: from the help threshold below the target up to near it.

        Near it: the hysteresis of the room below the target, or half the help
        threshold when that is smaller (the band never closes on itself).
        With the option, also during the optimal start. Returns why, or None.
        """
        current = self.current_temp
        if temp is None or current is None:
            self._second_helping = False
            return None
        below = float(self.config.get(CONF_SECOND_HELP_BELOW) or 0)
        stop = temp - min(self.tolerance_cold, below / 2)
        start = bool(self.config.get(CONF_SECOND_HELP_START)) and (
            decision.rule == RULE_OPTIMAL_START
        )
        if self._second_helping:
            self._second_helping = current < stop
        else:
            self._second_helping = current <= temp - below or (start and current < stop)
        if not self._second_helping:
            return None
        return "optimal_start" if start else "help"

    # ------------------------------------------------------------------
    # Commands
    # ------------------------------------------------------------------
    async def _async_apply_second(self, plan: SecondPlan) -> None:
        """Command the second devices for the plan.

        The ones used get their temperature (or are turned on and off by the
        room sensor); the others are turned off when SHC had turned them on.
        A device SHC did not turn on is left alone (the person's).
        """
        if plan.hold:
            await self._second_maximum()
            return
        self._second_wait_until = None
        for entity_id in self.second_devices:
            if plan.use is not None and entity_id in plan.devices:
                await self._second_device_on(entity_id, plan)
            elif entity_id in self._second_on:
                await self._second_device_off(entity_id)
        self._log_second(plan)
        if plan.use is None and plan.fallback is None and self._second_off_by_hand:
            # Not wanted any more (not merely unusable): one turned off by hand
            # may be used the next time.
            self._second_off_by_hand.clear()
            self.house.async_save()

    async def _second_maximum(self) -> None:
        """In a pause nothing regulates one switched by the room temperature: at the
        maximum of the house or above it is turned off, as a relay room is."""
        maximum = float(self.house.options[CONF_MAX_TEMP])
        if self.current_temp is None or self.current_temp < maximum:
            return
        token = _APPLYING.set(RULE_MAX)
        try:
            for entity_id in self.second_devices:
                if entity_id in self._second_on and self._second_on_off(entity_id):
                    await self._second_device_off(entity_id)
        finally:
            _APPLYING.reset(token)

    async def _second_device_on(self, entity_id: str, plan: SecondPlan) -> None:
        """Heat with one second device."""
        state = self.hass.states.get(entity_id)
        if not valid(state) or plan.target is None:
            return
        assert state is not None
        if self._second_on_off(entity_id):
            if plan.use == SECOND_INSTEAD:
                # Used instead: the room sensor turns it on and off, around the target.
                actual = entity_id in self._second_on and _is_on(state)
                below, above = self.heat_band(plan.target)
                want, _ = on_off_wanted(
                    actual,
                    self.current_temp,  # type: ignore[arg-type]
                    plan.target,
                    below,
                    above=above,
                )
            else:
                want = True  # helping: on until the room is near its target
            on_now = entity_id in self._second_on and _is_on(state)
            if want != on_now and self._second_must_wait(entity_id, on_now):
                return
            if not want:
                if on_now:
                    await self._second_device_off(entity_id, keep=True)
                    self._second_switched[entity_id] = dt_util.utcnow()
                return
            if entity_id.startswith("climate."):
                await self._second_climate(
                    entity_id, state, self._second_limited(plan.target + SECOND_ON_OFF_ABOVE)
                )
            elif (
                not _is_on(state) or entity_id not in self._second_on
            ) and await self._second_call(entity_id, SERVICE_TURN_ON, "on"):
                self._second_on.add(entity_id)
            if not on_now:
                self._second_switched[entity_id] = dt_util.utcnow()
            return
        await self._second_climate(entity_id, state, plan.target)

    def _log_second(self, plan: SecondPlan) -> None:
        """Note when the second device starts, stops or cannot be used (and why)."""
        key = (plan.use, plan.fallback)
        if key == self._second_logged:
            return
        self._second_logged = key
        self.second_log.append(
            {
                "time": dt_util.utcnow().isoformat(),
                "use": plan.use,
                "why": plan.why,
                "criterion": self.second_criterion if plan.why == "criterion" else None,
                "devices": list(plan.devices) or list(self.second_devices[:1]),
                "fallback": plan.fallback,
            }
        )
        self.house.async_save()

    def _second_must_wait(self, entity_id: str, on_now: bool) -> bool:
        """True while the minimum on / off time of the room runs for a device
        switched by the room temperature (and note until when)."""
        last = self._second_switched.get(entity_id)
        minutes = float(self.config.get(CONF_MIN_ON if on_now else CONF_MIN_OFF) or 0)
        if last is None or minutes <= 0:
            return False
        until = last + timedelta(minutes=minutes)
        if dt_util.utcnow() >= until:
            return False
        if self._second_wait_until is None or until < self._second_wait_until:
            self._second_wait_until = until
        return True

    async def _second_climate(self, entity_id: str, state: State, temp: float) -> None:
        """A thermostat heats at ``temp`` (°C): its heat mode, then the temperature."""
        mode = "heat"  # a thermostat without it is not used (it might cool)
        if state.state != mode and not await self._second_call(
            entity_id, "set_hvac_mode", mode, {"hvac_mode": mode}
        ):
            return
        self._second_on.add(entity_id)
        value = self._device_value(state, temp)
        shown = float_attr(state, ATTR_TEMPERATURE)
        # Held within half its step: a thermostat rounds what it gets to its step
        # (21.7 shown as 22 on a step of 1), so it is neither sent again nor a person.
        if shown is not None and close(shown, value, step_margin(state)):
            self._second_sent[entity_id] = value
            return
        await self._second_call(entity_id, "set_temperature", value, {ATTR_TEMPERATURE: value})

    async def _second_device_off(self, entity_id: str, *, keep: bool = False) -> None:
        """Turn a second device off (one SHC turned on).

        It stays SHC's until it is seen off: unavailable meanwhile (a device
        that drops off the network, or appears late after a restart), or not
        taking the command, it is still SHC's to turn off, never "turned on by
        a person" (which would make the room step back and leave it heating).
        The command is sent again by the rule of ``_second_call``.
        """
        state = self.hass.states.get(entity_id)
        if not valid(state):
            return  # back, it is turned off then
        assert state is not None
        if entity_id.startswith("climate."):
            if self.house.unmanaged_mode(entity_id) is not None:
                # Set to cool by hand meanwhile: the person's now.
                self._second_on.discard(entity_id)
                return
            if STATE_OFF in (state.attributes.get("hvac_modes") or []):
                shown_off = state.state == STATE_OFF
                ok = shown_off or await self._second_call(
                    entity_id, "set_hvac_mode", STATE_OFF, {"hvac_mode": STATE_OFF}
                )
            else:
                minimum = float_attr(state, "min_temp")
                shown = float_attr(state, ATTR_TEMPERATURE)
                shown_off = minimum is None or (
                    shown is not None and close(shown, minimum, step_margin(state))
                )
                ok = shown_off or await self._second_call(
                    entity_id, "set_temperature", minimum, {ATTR_TEMPERATURE: minimum}
                )
        else:
            shown_off = not _is_on(state)
            ok = shown_off or await self._second_call(entity_id, SERVICE_TURN_OFF, "off")
        if shown_off and not keep:
            self._second_on.discard(entity_id)
            self.house.async_save()
        elif ok:
            # Sent off: SHC's until it shows it (and still used, when turned off
            # by the room sensor).
            self._second_sent[entity_id] = "off"

    async def _second_call(
        self, entity_id: str, service: str, value: Any, data: dict[str, Any] | None = None
    ) -> bool:
        """One command to a second device; noted so its report is not a person's.

        The same command is not sent again while the device has not reported it
        yet (the check delay), then once more, then not again for half an hour:
        a device that does not take it (or answers late through its cloud) gets
        no command every few minutes. True when sent, or sent already.
        """
        name = ATTR_TEMPERATURE if service == "set_temperature" else "state"
        now = dt_util.utcnow()
        tried = self._second_tries.get((entity_id, name))
        times = 1
        if tried is not None and tried[0] == value:
            _value, times, at = tried
            if now - at >= SECOND_RETRY_AFTER:
                times = 1
            elif times >= 2 or now - at < timedelta(seconds=VERIFY_DELAY):
                return True  # sent already: waiting for its report, or sent twice
            else:
                times += 1
        self._second_tries[(entity_id, name)] = (value, times, now)
        state = self.hass.states.get(entity_id)
        shown = None
        if valid(state):
            assert state is not None
            shown = state.state if name == "state" else state.attributes.get(name)
        # Noted before the call: the device may report before it returns.
        self._second_echo.record(entity_id, name, value, shown, now)
        domain = "climate" if entity_id.startswith("climate.") else entity_id.split(".", 1)[0]
        self._second_sent[entity_id] = value
        self._second_sent_at[entity_id] = now
        ok = await self._call(domain, service, {ATTR_ENTITY_ID: entity_id, **(data or {})})
        if not ok:
            self._second_sent.pop(entity_id, None)
        return ok

    def _second_taken(self, entity_id: str, new: State) -> None:
        """The device shows a command tried: it may be sent again when needed."""
        for name in ("state", ATTR_TEMPERATURE):
            tried = self._second_tries.get((entity_id, name))
            if tried is None:
                continue
            shown = new.state if name == "state" else new.attributes.get(name)
            same = (
                close(shown, tried[0], step_margin(new))
                if name == ATTR_TEMPERATURE
                else shown == tried[0]
            )
            if same:
                self._second_tries.pop((entity_id, name), None)

    # ------------------------------------------------------------------
    # Reports of the devices
    # ------------------------------------------------------------------
    def _second_changed(
        self, entity_id: str, old: State | None, new: State | None, context: Context
    ) -> None:
        """A second device changed: by SHC, by itself, or by a person.

        A person turning it off while SHC uses it hands the room back to its
        own heating until SHC stops wanting the device; a temperature set on
        it while it is used instead is a manual change of the room (it keeps
        heating with it). Turned on by a person while not used: another device
        heating the room (the room steps back), as ``other_heat``.
        """
        if old is None or new is None or not valid(new) or not valid(old):
            return
        now = dt_util.utcnow()
        self._second_taken(entity_id, new)
        if self.house.is_own_context(context) or self.house.paused:
            self._second_echo.confirm(entity_id, new, now)
            return
        if self._second_echo.is_echo(entity_id, old, new, now):
            # Its report of a command, late (also an older one, through a cloud).
            self._second_echo.confirm(entity_id, new, now)
            return
        if entity_id.startswith("climate.") and self.house.unmanaged_mode(entity_id) is not None:
            # Set to cool, dry or fan by hand: the person's, left alone; its
            # temperature (also in the same report) is no target of the room.
            return
        sent = self._second_sent.get(entity_id)
        if entity_id in self._second_on:
            if not _is_on(new) and _is_on(old):
                if sent == "off" or sent == STATE_OFF:
                    return  # its report of our off, late
                if self._second_locked(entity_id):
                    return
                _LOGGER.debug("Room %s: %s turned off by hand", self.name, entity_id)
                self._second_echo.forget(entity_id)
                self._second_on.discard(entity_id)
                self._second_off_by_hand.add(entity_id)
                self.house.async_save()
                return
            if not entity_id.startswith("climate.") or self._second_on_off(entity_id):
                return
            value = float_attr(new, ATTR_TEMPERATURE)
            if value is None or value == float_attr(old, ATTR_TEMPERATURE):
                return
            if isinstance(sent, (int, float)) and close(value, float(sent), 0.05):
                return  # its report of what was sent, late
            if self._second_locked(entity_id):
                return
            self._second_echo.forget(entity_id)
            self._second_sent[entity_id] = value
            if self.second_plan.use == SECOND_INSTEAD:
                unit = system_unit(self.hass)
                celsius = climate_temp(self.hass, new, ATTR_TEMPERATURE)
                _LOGGER.debug(
                    "Room %s: %s set to %s %s by hand: a manual change of the room",
                    self.name,
                    entity_id,
                    value,
                    unit,
                )
                self.apply_manual_target(
                    Target(KIND_TEMPERATURE, temperature=celsius), None, source_device=entity_id
                )
        elif _is_on(new) and not _is_on(old):
            # Turned on by a person: it may be used again by SHC.
            self._second_off_by_hand.discard(entity_id)

    def _second_locked(self, entity_id: str) -> bool:
        """With the child lock on, a change by hand on a device SHC uses is undone."""
        if not self.child_lock or self.decision is None:
            return False
        _LOGGER.debug("Room %s: child lock undoes the change of %s", self.name, entity_id)
        # Sent again by the next evaluation (not taken as already sent).
        self._second_sent.pop(entity_id, None)
        self._second_sent_at.pop(entity_id, None)
        for name in ("state", ATTR_TEMPERATURE):
            self._second_tries.pop((entity_id, name), None)
        self.house.async_request_evaluate(0)
        return True

    def _second_heats_by_hand(self) -> str | None:
        """A second device a person turned on to heat (not SHC): the first one, or None.

        Right after SHC turned it off, its late report is no heating by hand.
        """
        self._second_take_new()
        now = dt_util.utcnow()
        for entity_id in self.second_devices:
            if entity_id in self._second_on:
                continue
            sent_at = self._second_sent_at.get(entity_id)
            if sent_at is not None and now - sent_at < timedelta(seconds=VERIFY_DELAY):
                continue
            state = self.hass.states.get(entity_id)
            if not valid(state):
                continue
            assert state is not None
            if _heats(state):
                return entity_id
        return None

    # ------------------------------------------------------------------
    # Heating time and what the card shows
    # ------------------------------------------------------------------
    def _second_heats_now(self) -> bool:
        """A second device heats now (by SHC or by hand)."""
        for entity_id in self.second_devices:
            state = self.hass.states.get(entity_id)
            if valid(state) and _heats(state, used=entity_id in self._second_on):  # type: ignore[arg-type]
                return True
        return False

    def _account_second(self, now: datetime) -> None:
        """Add the heating time of the second device since the last look."""
        if self._second_since is not None:
            self.second_runtime_s += (now - self._second_since).total_seconds()
        self.second_heating = self._second_heats_now()
        self._second_since = now if self.second_heating else None

    def second_info(self) -> dict[str, Any] | None:
        """The second device, for the card (None without one)."""
        devices = self.second_devices
        if not devices:
            return None
        plan = self.second_plan
        unit = self.house.unit
        return {
            "entities": devices,
            "use": plan.use,
            "why": plan.why,
            "using": plan.devices,
            "fallback": plan.fallback,
            "target": None if plan.target is None else round(from_celsius(plan.target, unit), 1),
            "heating": self.second_heating,
            "instead": self.second_instead_on,
            "help": self.second_help_on,
            "choice": self.second_choice if self.second_instead_on else None,
            "options": self.second_options if self.second_instead_on else None,
            "criterion": self.second_criterion
            if self.second_instead_on or self.config.get(CONF_SECOND_HELP_CRITERION)
            else None,
            "criterion_on": self.second_criterion_on(),
            "switch_at": iso(self.second_switch_at()),
            "runtime_hours": round(self.second_runtime_s / 3600, 3),
        }


def _clamp(value: float) -> float:
    """The sum of the adjustments, within the limit of the engine."""
    return max(-MAX_TOTAL_OFFSET, min(MAX_TOTAL_OFFSET, value))


def _is_on(state: State) -> bool:
    """A relay on, or a thermostat not off."""
    if state.entity_id.startswith("climate."):
        return state.state != STATE_OFF
    return state.state == STATE_ON


def _heats(state: State, *, used: bool = False) -> bool:
    """A second device heats now.

    A thermostat by what it reports (heating, preheating, defrosting) when it
    reports it; without that, in heat mode while SHC uses it, or in heat mode
    turned on by a person. One with no off mode, held at its minimum, is off
    (that is how SHC turns it off). A relay: on.
    """
    if not state.entity_id.startswith("climate."):
        return state.state == STATE_ON
    if state.state not in _HEAT_MODES:
        return False
    action = state.attributes.get("hvac_action")
    if action is not None:
        return action in (HVACAction.HEATING, HVACAction.PREHEATING, HVACAction.DEFROSTING)
    if _off_at_minimum(state):
        return False
    return state.state == "heat" or used


def _off_at_minimum(state: State) -> bool:
    """A thermostat with no off mode, at its minimum: as off as it can be."""
    if STATE_OFF in (state.attributes.get("hvac_modes") or []):
        return False
    minimum = float_attr(state, "min_temp")
    shown = float_attr(state, ATTR_TEMPERATURE)
    return minimum is not None and shown is not None and close(shown, minimum, step_margin(state))
