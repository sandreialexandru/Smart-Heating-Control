"""Commands to the devices of a room.

Thermostats, TRVs and relays, the TRV boost, the learned device limits, the
check of every command and the calibration.

Part of :class:`~.room.Room` (a mixin): the methods use the state the room
keeps (``self``), set up in ``Room.__init__``.
"""

from __future__ import annotations

import asyncio
import contextvars
import logging
import math
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_TEMPERATURE,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import Context, Event, EventStateChangedData, State
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .const import (
    COMMAND_HVAC,
    COMMAND_PRESET,
    COMMAND_TEMPERATURE,
    CONF_TEMP_SENSORS,
    CONF_TRV_BOOST_TEMP,
    CONF_VERIFY_COMMANDS,
    PRESET_NONE,
    PRESETS,
    RULE_MAX,
    RULE_OVERRIDE,
    RULE_PAUSE,
    RULE_SAFETY,
    SOURCE_CLIMATE,
    SOURCE_GT,
    SOURCE_SWITCH,
    VERIFY_DELAY,
)
from .device_echo import close, limit_kind, step_margin
from .engine import (
    KIND_NONE,
    KIND_OFF,
    KIND_PRESET,
    KIND_TEMPERATURE,
    Target,
    on_off_wanted,
)
from .room_calibration import RoomCalibration
from .room_common import (
    SENT_RECENT,
    reported_values,
)
from .room_relay import RoomRelay
from .util import (
    as_list,
    call_service,
    float_attr,
    from_celsius,
    heat_mode,
    system_unit,
    to_celsius,
    valid,
)

if TYPE_CHECKING:
    from .house import House

# The same logger as the rest of the room, so the log lines keep their name.
_LOGGER = logging.getLogger(__name__.rsplit(".", 1)[0] + ".room")
# Put in heat (or on manual) and back in auto by itself this many times, each time
# within the hour after it was put in heat: left in auto. A return later than that
# (e.g. auto pressed on the device a day later) starts the count again.
AUTO_RETURNS_KEPT = 2
AUTO_RETURN_COUNTED = timedelta(hours=1)
# Presets of a thermostat that follows its own schedule (e.g. Aqara, Tuya, Moes), and the one
# that keeps the temperature sent.
SCHEDULE_PRESETS = frozenset({"schedule", "auto", "program", "programme", "timer"})
MANUAL_PRESET = "manual"
# More commands than this to one device in COMMAND_WINDOW: something keeps
# changing it back (a loop). Commands to it pause for COMMAND_PAUSE (battery, radio).
COMMAND_LIMIT = 40
COMMAND_WINDOW = timedelta(minutes=10)
COMMAND_PAUSE = timedelta(minutes=15)
# The alert ends this long after the last pause.
COMMAND_CALM = timedelta(hours=1)


# The rule of the decision an apply sends for (each apply in its own task).
_APPLYING: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "advanced_climate_applying", default=None
)


async def _at_once(*calls: Any) -> list[Any]:
    """The commands to several devices at once (a slow one does not hold the
    others back); one device: in the same step, as before."""
    if len(calls) == 1:
        return [await calls[0]]
    results = []
    # An unexpected error of one device does not stop the others: it counts as a
    # command that failed (False) and is logged.
    for result in await asyncio.gather(*calls, return_exceptions=True):
        if isinstance(result, asyncio.CancelledError):
            raise result
        if isinstance(result, BaseException):
            _LOGGER.error("Unexpected error of a device command", exc_info=result)
            result = False
        results.append(result)
    return results


class RoomDevices(RoomRelay, RoomCalibration):
    """Commands to the devices of a room (mixin of the room)."""

    house: House

    # ------------------------------------------------------------------
    # Commands
    # ------------------------------------------------------------------
    def _held_by_pause(self) -> bool:
        """Paused meanwhile: what was decided before the pause is not sent.

        A slow thermostat may hold the commands of the house for a while; the
        pause decides from then on (only the safety rules send in a pause).
        """
        rule = _APPLYING.get()
        if rule is None and self.decision is not None:
            rule = self.decision.rule
        return self.house.paused and rule not in (RULE_PAUSE, RULE_SAFETY, RULE_MAX)

    async def _call(self, domain: str, service: str, data: dict[str, Any]) -> bool:
        """Call a service with the context of the integration; False when it fails.

        A device getting too many commands (a loop) gets none for a while.
        """
        if self._held_by_pause():
            return False
        entity_id = data.get(ATTR_ENTITY_ID)
        key = f"{entity_id}:{domain}.{service}"
        crashed = self.calls_crashed.get(key)
        if (
            crashed is not None
            and crashed[0] == data
            and dt_util.utcnow() - crashed[1] < timedelta(seconds=VERIFY_DELAY)
        ):
            return False  # e.g. a cloud that refuses for too many requests: not at once
        if isinstance(entity_id, str) and not self._command_allowed(entity_id):
            return False
        _LOGGER.debug(
            "Room %s: sends %s.%s %s (rule: %s)",
            self.name,
            domain,
            service,
            data,
            _APPLYING.get() or (self.decision.rule if self.decision is not None else None),
        )
        try:
            await call_service(self.hass, domain, service, data, context=self.house.new_context())
        except (HomeAssistantError, ValueError) as err:
            # A device that keeps failing (dead battery, out of range) is told once
            # in the log until a command to it goes through again.
            log = _LOGGER.debug if key in self.calls_failed else _LOGGER.warning
            log("Room %s: %s.%s failed: %s", self.name, domain, service, err)
            self.calls_failed.add(key)
            return False
        except Exception as err:
            # An integration that lets its own error out (Netatmo: too many requests,
            # #130): a command that failed too, the rest of the room goes on. Told
            # once with where it comes from, then in the debug log.
            if key in self.calls_failed:
                _LOGGER.debug("Room %s: %s.%s failed: %s", self.name, domain, service, err)
            else:
                _LOGGER.exception(
                    "Unexpected error of a device command, room %s: %s.%s for %s",
                    self.name,
                    domain,
                    service,
                    entity_id,
                )
            self.calls_failed.add(key)
            self.calls_crashed[key] = (dict(data), dt_util.utcnow())
            return False
        self.calls_crashed.pop(key, None)
        if key in self.calls_failed:
            self.calls_failed.discard(key)
            _LOGGER.info("Room %s: %s.%s works again", self.name, domain, service)
        return True

    def _command_allowed(self, entity_id: str) -> bool:
        """Count a command to a device; False while it is paused for too many commands."""
        now = dt_util.utcnow()
        until = self.commands_paused_until.get(entity_id)
        if until is not None and now < until:
            return False
        self._check_commands_calm(now)
        times = [t for t in self.command_times.get(entity_id, []) if now - t < COMMAND_WINDOW]
        times.append(now)
        self.command_times[entity_id] = times
        if len(times) <= COMMAND_LIMIT:
            return True
        self.command_times[entity_id] = []
        self.commands_paused_until[entity_id] = now + COMMAND_PAUSE
        self.commands_paused_at[entity_id] = now
        count = len(times) - 1
        window = round(COMMAND_WINDOW.total_seconds() / 60)
        pause = round(COMMAND_PAUSE.total_seconds() / 60)
        _LOGGER.warning(
            "Room %s: %s got %d commands in %d min, something keeps changing it back: "
            "no commands to it for %d min (battery, radio)",
            self.name,
            entity_id,
            count,
            window,
            pause,
        )
        self.house.notify(
            f"commands_{entity_id}",
            f"{self.name}: {entity_id} got {count} commands in {window} min, something keeps "
            f"changing it back: commands paused for {pause} min to save its battery. Check "
            "its own schedule or automations.",
            code="commands_paused",
            params={"device": entity_id, "count": count, "window": window, "pause": pause},
            room=self.id,
        )
        return False

    def _check_commands_calm(self, now: datetime) -> None:
        """The alert of a device paused for too many commands ends once calm for long enough."""
        for entity_id, last in list(self.commands_paused_at.items()):
            if now - last >= COMMAND_PAUSE + COMMAND_CALM:
                del self.commands_paused_at[entity_id]
                self.house.clear_alert(f"commands_{entity_id}")

    async def _async_apply(self, target: Target, *, force: bool = False) -> None:
        """Send the commands needed to reach ``target``."""
        # The rule this apply sends for: its commands (also those of a slow
        # thermostat, sent later) are told apart from those of a newer decision.
        token = _APPLYING.set(self.decision.rule if self.decision is not None else None)
        try:
            await self._async_apply_for(target, force)
        finally:
            _APPLYING.reset(token)

    async def _async_apply_for(self, target: Target, force: bool) -> None:
        """``_async_apply`` for the rule set in ``_APPLYING``."""
        if self._held_by_pause():
            return
        on_off = self.source == SOURCE_SWITCH or self.command_mode == COMMAND_HVAC
        if target.kind == KIND_NONE:
            # Nothing is sent (pause, no schedule) unless a manual change applies.
            self.relay_waiting = None
            self._relay_wait_until = None
            if self.decision is None or self.decision.rule != RULE_OVERRIDE or not self.override:
                await self._async_boost_without_target(target)
                return
            stored = self._override_target()
            if stored is None:
                await self._async_boost_without_target(target)
                # Changed on the device: set again only after an interruption.
                if self.override.get("interrupted"):
                    self.override["interrupted"] = False
                    for entity_id, values in (self.override.get("devices") or {}).items():
                        if not await self._async_restore_device(entity_id, values):
                            # The minimum on / off time runs: set again when it ends.
                            self.override["interrupted"] = True
                return
            # Set by the card or a service: kept on the devices (relays regulate around it).
            self.override["interrupted"] = False
            target = stored
        if self._boost_capable:
            # The demand first, so the TRVs get the right temperature now. Kept
            # open for the heat source the room asks for no heat (nor remembers
            # it, so it does not go on asking once that ends).
            heat = (
                target.kind != KIND_OFF
                and self._exercise_until is None
                and not self.opened_for_source
            )
            temperature = self._resolve_temperature(target)
            if self.boost:
                self._boost_demand = heat and self._boost_wanted(temperature)
            elif (
                self._frost_boost_possible()
                and temperature is not None
                and temperature <= self.frost_temp() + 1e-9
            ):
                self._boost_demand = heat and self._frost_wanted(temperature)
            else:
                self._boost_demand = False
        sent = False
        if on_off:
            sent = await self._async_apply_relay(target)
        else:
            # All the thermostats at once (#28): a slow one (ZHA waits for a
            # battery TRV to confirm) does not hold the others back.
            sent = any(
                await _at_once(
                    *(
                        self._async_apply_climate(entity_id, target, force)
                        for entity_id in self.managed_climates
                    )
                )
            )
        if self._boost_capable:
            self._boosted = self._boost_demand
            self._boost_base = (
                None if target.kind == KIND_OFF else self._target_temperature_of(target)
            )
        if sent and self.house.options[CONF_VERIFY_COMMANDS]:
            self._schedule_verify(target)

    @property
    def boost_active(self) -> bool:
        """The TRVs hold the boost temperature now (the TRV boost or frost protection)."""
        return self._boost_capable and self._boosted

    @property
    def _boost_capable(self) -> bool:
        """TRVs commanded with a temperature or a preset can be boosted."""
        return self.source == SOURCE_CLIMATE and self.command_mode != COMMAND_HVAC

    def _frost_boost_possible(self) -> bool:
        """A TRV room without the boost, with its own room sensor (frost protection).

        The TRV next to the radiator reads warmer than the room: at the frost
        protection temperature it would not open, so it is boosted like the TRV
        boost while the room sensor is below the frost protection.
        """
        return (
            not self.boost
            and self._boost_capable
            and bool(as_list(self.config.get(CONF_TEMP_SENSORS)))
            and not self.external_failed
        )

    def _frost_wanted(self, frost: float) -> bool:
        """Frost protection demand from the room sensor: below it, up to it + the cold tolerance."""
        if self.current_temp is None:
            return False
        if self.current_temp < frost:
            return True
        if round(self.current_temp, 2) >= round(frost + self.tolerance_cold, 2):
            return False
        return self._boost_demand  # between the limits: as it was

    def _boost_wanted(self, temperature: float | None) -> bool:
        """The room asks for heat (boost rooms): the room sensor with the hysteresis.

        Between the limits it stays as it was, or follows the learned inertia
        (as a relay).
        """
        if temperature is None or self.current_temp is None:
            self.inertia_stop = None
            return False
        below, above = self.heat_band(temperature)
        want, by_model = on_off_wanted(
            self._boost_demand,
            self.current_temp,
            temperature,
            below,
            self._inertia_extreme(dt_util.utcnow(), temperature - below),
            above=above,
            below_too=self._inertia_below(temperature),
        )
        if want:
            self.inertia_stop = None
        elif by_model:
            self.inertia_stop = self._inertia_peak
        return want

    def boost_temperature(self, temperature: float) -> float:
        """Temperature the TRVs get while the room asks for heat (°C).

        The boost temperature of the room (the maximum of the house when empty),
        never below the target, never above the maximum of the house nor of the TRVs.
        """
        chosen = self.config.get(CONF_TRV_BOOST_TEMP) if self.boost else None
        value = float(chosen) if chosen not in (None, "") else self.max_temp()
        value = min(value, self.max_temp())
        device_max = self.device_max_temp()
        if device_max is not None:
            value = min(value, device_max)
        return max(value, temperature)

    def _learned_max(self) -> float | None:
        """Lowest maximum learned from the thermostats of the room (°C)."""
        unit = system_unit(self.hass)
        values = [
            float(to_celsius(v, unit))
            for eid in self.climates
            if (v := self._device_limit(eid, "max")) is not None
        ]
        return min(values) if values else None

    def _target_temperature_of(self, target: Target) -> float | None:
        """Temperature of a target, before the boost."""
        if target.kind == KIND_TEMPERATURE:
            return target.temperature
        if target.kind == KIND_PRESET:
            return self.level_temp(target.preset or "")
        return None

    def _climate_temperature(self, target: Target) -> float | None:
        """Temperature a thermostat gets for ``target`` (with the TRV boost)."""
        temperature = self._target_temperature_of(target)
        if temperature is not None and self._boost_capable and self._boost_demand:
            return self.boost_temperature(temperature)
        return temperature

    async def _async_boost_without_target(self, target: Target) -> None:
        """Boost rooms when nothing is sent (pause, no schedule, a change on the TRV).

        A boost we left on the TRVs is taken back to the target, so a TRV never
        keeps the boost temperature while nobody regulates it; the heat demand
        follows the room sensor against what the TRV is set to.
        """
        if not self._boost_capable:
            return
        # Until the TRVs report it, the temperature they hold is the one taken back.
        temperature = self._resolve_temperature(target)
        if self._boosted and self._boost_base is not None:
            temperature = self._boost_base
            base = self._boost_base
            sends = []
            for entity_id in self.climates:
                state = self.hass.states.get(entity_id)
                if valid(state):
                    assert state is not None
                    sends.append(
                        self._send(
                            entity_id,
                            "set_temperature",
                            ATTR_TEMPERATURE,
                            self._device_value(state, base),
                        )
                    )
            await _at_once(*sends)
        self._boosted = False
        heat = self._exercise_until is None
        # Without the TRV boost the demand comes from the TRVs again.
        self._boost_demand = self.boost and heat and self._boost_wanted(temperature)

    async def _async_restore_device(self, entity_id: str, values: dict[str, Any]) -> bool:
        """Set again what a person set on a device (after an interruption).

        False while the minimum on / off time of a relay (or on / off thermostat)
        runs: it is set again when that time ends.
        """
        state = self.hass.states.get(entity_id)
        if not valid(state) or not values:
            return True
        assert state is not None
        domain = entity_id.split(".", 1)[0]
        wanted = values.get("state")
        on_off = self.source == SOURCE_SWITCH or self.command_mode == COMMAND_HVAC
        if on_off and wanted and state.state != wanted:
            actual = self._relay_actual()
            now = dt_util.utcnow()
            if actual is not None:
                self._note_relay_state(actual, now)
                if (wanted != STATE_OFF) != actual and self._relay_must_wait(actual, now):
                    return False
        if domain != "climate":
            if wanted in (STATE_ON, STATE_OFF) and state.state != wanted:
                if not await self._async_switch(entity_id, wanted == STATE_ON):
                    return True
                if entity_id in self.switches:
                    self._relay_on = wanted == STATE_ON
                    self._relay_changed = dt_util.utcnow()
            return True
        if (
            wanted
            and state.state != wanted
            and await self._send(entity_id, "set_hvac_mode", "hvac_mode", wanted, "state")
            and on_off
        ):
            self._relay_on = wanted != STATE_OFF
            self._relay_changed = dt_util.utcnow()
        if wanted == STATE_OFF:
            return True
        preset = values.get("preset_mode")
        if preset not in (None, PRESET_NONE):
            if state.attributes.get("preset_mode") != preset:
                await self._send(entity_id, "set_preset_mode", "preset_mode", preset)
            return True
        temperature = values.get("temperature")
        if temperature is not None and float_attr(state, ATTR_TEMPERATURE) != temperature:
            await self._send(entity_id, "set_temperature", ATTR_TEMPERATURE, temperature)
        return True

    def sends_preset(self, preset: str) -> bool:
        """The level is sent to the device as a preset (else as a temperature)."""
        if self.source not in (SOURCE_GT, SOURCE_CLIMATE) or self.command_mode != COMMAND_PRESET:
            return False
        for entity_id in self.climates:
            state = self.hass.states.get(entity_id)
            if valid(state):
                available = list(state.attributes.get("preset_modes") or [])  # type: ignore[union-attr]
                return self._device_preset(preset, available) is not None
        return self.source == SOURCE_GT

    def _device_preset(self, preset: str, available: list[str]) -> str | None:
        """Map a level to the device preset name."""
        if self.source == SOURCE_GT:
            return preset if preset in available else None
        if self.preset_map is None:
            return None
        candidates = [self.preset_map.get(preset)]
        if self._legacy_map:
            candidates.append(preset)
        for candidate in candidates:
            if candidate and candidate in available:
                return candidate
        return None

    def _on_other_level_preset(self, state: State, target: Target) -> bool:
        """Commanded by preset, a level without a preset of its own, while the
        device is still on the preset of another level (e.g. away after a
        vacation) and can leave it (``none``): it is taken off it first."""
        if self.command_mode != COMMAND_PRESET or target.kind == KIND_OFF:
            return False
        available = list(state.attributes.get("preset_modes") or [])
        current = state.attributes.get("preset_mode")
        if PRESET_NONE not in available or current in (None, PRESET_NONE):
            return False
        # It already holds the temperature: a Generic Thermostat given a
        # temperature takes the preset that has it (22 °C: comfort). Taken off
        # it, it would go back to its earlier temperature, then take the preset
        # again with the temperature, over and over.
        if self._holds(state, target):
            return False
        # A level with a preset of its own never gets here: that preset is sent.
        used = {self._device_preset(level, available) for level in PRESETS}
        return current in used

    def _own_schedule_mode(self, state: State) -> bool:
        """A thermostat driven by temperature, left in auto (its own schedule) while it has heat.

        In auto a TRV follows the schedule stored in it and changes its target
        by itself; with the Temperature command it is put in heat, so it keeps
        the temperature sent. Only once it took the temperature and stayed in
        auto (``_holds``): many thermostats leave auto by themselves when a
        temperature is set (Netatmo, Tado), and for some heat means a boost to
        the maximum. A device with only auto keeps it (that is its heating
        mode), and the Preset command leaves the mode alone (presets may need
        auto). The same for a thermostat on its schedule preset (``schedule``,
        ``auto``, ``program``: e.g. Aqara, Tuya, Moes) that has a ``manual``
        one: it is put on manual, also before it took the temperature. One already
        on ``manual`` keeps the temperature, whatever its mode says: Netatmo shows
        auto there, and heat would be a boost (#130).
        """
        if _on_manual_preset(state):
            return False
        if self.command_mode != COMMAND_TEMPERATURE or not (
            _auto_with_heat(state) or _manual_preset(state) is not None
        ):
            return False
        # One that goes back to auto by itself again and again is left in auto.
        return state.entity_id not in self.keeps_auto

    def _schedule_asked_for(self, state: State) -> timedelta | None:
        """How long after we sent it the temperature it holds it still reports its
        schedule; None when that temperature was not sent to it on its schedule."""
        asked = self.schedule_asked.get(state.entity_id)
        if asked is None or not close(
            state.attributes.get(ATTR_TEMPERATURE), asked[0], step_margin(state)
        ):
            return None
        return state.last_reported - asked[1]

    def _heat_not_yet(self, state: State) -> bool:
        """On its schedule preset with no ``manual`` one: a temperature may take it off it.

        Its schedule may have the temperature of the target already, so holding it
        does not say that it took it from us (Netatmo, where heat is a boost): the
        temperature is sent first, and heat only when it still reports its schedule
        after the time a late answer may take. A TRV without such a preset is not
        concerned.
        """
        if not _schedule_without_manual(state):
            return False
        asked_for = self._schedule_asked_for(state)
        return asked_for is None or asked_for < SENT_RECENT

    def _took_off_schedule(
        self, entity_id: str, old: State | None, new: State | None, context: Context
    ) -> bool:
        """The temperature sent took it off its schedule, which had the same one: only
        its preset or mode changed, by our command and not by a person."""
        asked = self.schedule_asked.get(entity_id)
        if asked is None or old is None or not valid(new) or context.user_id is not None:
            return False
        assert new is not None
        return (
            _schedule_without_manual(old)
            and (_on_manual_preset(new) or new.state == "heat")
            and close(new.attributes.get(ATTR_TEMPERATURE), asked[0], step_margin(new))
        )

    def _note_schedule_left(self, entity_id: str, new: State | None) -> None:
        """Off its schedule: the next time it is on it, the temperature is sent first again."""
        if new is None or not _schedule_without_manual(new):
            self.schedule_asked.pop(entity_id, None)

    def _check_auto_return(
        self, entity_id: str, old: State | None, new: State | None, context: Context
    ) -> bool:
        """True when a thermostat goes back to auto (or its schedule preset) by itself.

        Not set from Home Assistant by a user: the device did it, whenever it
        reports it (some Tuya TRVs cannot stay in heat; a Netatmo or tado goes
        back to its schedule after its manual time). It is not a manual change:
        the target is sent again. Pressing auto on the device itself is taken
        the same way (a temperature changed there stays a manual change). After
        it went back twice once put in heat (or on manual) it is left in auto,
        as before 2.6.4.
        """
        if old is None or new is None or not valid(old) or not valid(new):
            return False
        if context.user_id is not None:
            return False  # chosen in Home Assistant by a person
        # Back from heating (turned on from off is something else).
        back_auto = new.state == "auto" and old.state not in ("auto", STATE_OFF)
        back_schedule = _on_schedule_preset(new) and not _on_schedule_preset(old)
        if not (back_auto or back_schedule):
            return False
        left = self.auto_left_at.pop(entity_id, None)
        if left is not None and dt_util.utcnow() - left > AUTO_RETURN_COUNTED:
            # Long after it was put in heat: it can stay in heat, so this is no
            # device that cannot (e.g. auto pressed on it): counted again from 0.
            self.auto_returns.pop(entity_id, None)
        elif left is not None:
            returns = self.auto_returns.get(entity_id, 0) + 1
            self.auto_returns[entity_id] = returns
            if returns >= AUTO_RETURNS_KEPT and entity_id not in self.keeps_auto:
                self.keeps_auto.add(entity_id)
                self.house.async_save()
                _LOGGER.info(
                    "Room %s: %s goes back to auto by itself, it is left in auto",
                    self.name,
                    entity_id,
                )
        return True

    def forget_auto_returns(self) -> None:
        """The room is reconfigured: its thermostats are tried in heat again."""
        self.keeps_auto.clear()
        self.reports_heating.clear()
        self.max_sent.clear()
        self.auto_returns.clear()
        self.auto_left_at.clear()
        self.schedule_asked.clear()
        self._window_before = {}
        self._window_before_until = None
        self.house.async_save()

    def _holds(self, state: State, target: Target) -> bool:
        """The thermostat holds the temperature of the target (in its own unit).

        Within half its step: a thermostat rounds what it gets to its step, so
        19.8 shown as 20.0 on a step of 0.5 is held (not sent again and again,
        nor taken as refused); without a step, within 0.05.
        """
        temperature = self._climate_temperature(target)
        if temperature is None:
            return False
        current = float_attr(state, ATTR_TEMPERATURE)
        wanted = self._device_value(state, temperature)
        return current is not None and abs(current - wanted) <= step_margin(state)

    def _matches(self, state: State, target: Target) -> bool:
        """Return True if the climate state already matches the target."""
        if target.kind == KIND_OFF:
            if STATE_OFF in (state.attributes.get("hvac_modes") or []):
                return state.state == STATE_OFF
            return float_attr(state, ATTR_TEMPERATURE) == float_attr(state, "min_temp")
        if state.state == STATE_OFF:
            return False
        if target.kind == KIND_PRESET and self.command_mode == COMMAND_PRESET:
            name = self._device_preset(
                target.preset or "", list(state.attributes.get("preset_modes") or [])
            )
            if name is not None:
                # Sent a temperature since: the preset is sent again.
                return (
                    state.attributes.get("preset_mode") == name
                    and state.entity_id not in self.preset_stale
                )
        if self._on_other_level_preset(state, target):
            return False
        # A level the thermostat has no preset for, and whose temperature is
        # unknown, is not reached, so the room says so (``preset_missing``).
        # Compared in the unit of the thermostat, as sent; taken in auto (its own
        # schedule) it still has to be put in heat.
        return self._holds(state, target) and (
            not self._own_schedule_mode(state)
            # Sent it on its schedule: its answer is waited for.
            or (self._schedule_asked_for(state) is not None and self._heat_not_yet(state))
        )

    async def _async_apply_climate(self, entity_id: str, target: Target, force: bool) -> bool:
        """Bring one thermostat to the target (mode, preset or temperature)."""
        state = self.hass.states.get(entity_id)
        if not valid(state):
            return False
        assert state is not None
        if not force and self._matches(state, target):
            return False
        self.sent.start(entity_id)
        modes = list(state.attributes.get("hvac_modes") or [])
        # Turned on only with a mode that heats (no guess when there is none).
        on_mode = heat_mode(modes) if {"heat", "auto"} & set(modes) else None

        if target.kind == KIND_OFF:
            if STATE_OFF in modes:
                return await self._send(entity_id, "set_hvac_mode", "hvac_mode", STATE_OFF, "state")
            minimum = float_attr(state, "min_temp")
            if minimum is None:
                return False
            return await self._send(
                entity_id, "set_temperature", ATTR_TEMPERATURE, minimum, force=force
            )

        own_schedule = self._own_schedule_mode(state)
        holds = own_schedule and self._holds(state, target)
        if (state.state == STATE_OFF and on_mode) or (
            holds and _auto_with_heat(state) and not self._heat_not_yet(state)
        ):
            if state.state != STATE_OFF:
                self.auto_left_at[entity_id] = dt_util.utcnow()
            await self._send(
                entity_id, "set_hvac_mode", "hvac_mode", on_mode or "heat", "state", force=force
            )
        elif own_schedule and (manual := _manual_preset(state)) is not None:
            # On its schedule preset: put on manual, so it keeps the temperature.
            # Also when it did not take the temperature: some refuse it on their
            # schedule, and manual is no boost (unlike heat for some).
            self.auto_left_at[entity_id] = dt_util.utcnow()
            sent = await self._send(
                entity_id, "set_preset_mode", "preset_mode", manual, force=force
            )
            if holds:
                return sent

        if target.kind == KIND_PRESET and self.command_mode == COMMAND_PRESET:
            available = list(state.attributes.get("preset_modes") or [])
            name = self._device_preset(target.preset or "", available)
            if name is not None:
                self.house.clear_alert(f"preset_{self.id}_{target.preset}")
                stale = self.preset_stale.get(entity_id)
                # Only a device that kept this preset with the temperature gets the
                # one known for it: one coming from another preset (e.g. away on a
                # cloud heat pump that reports late) is left to its preset.
                kept = state.attributes.get("preset_mode") == name
                followup = self.preset_followup.get(entity_id)
                if followup is not None and followup != target.preset:
                    del self.preset_followup[entity_id]
                    followup = None
                known = self.observed_temps.get(target.preset or "")
                sent = await self._send(
                    entity_id, "set_preset_mode", "preset_mode", name, force=force
                )
                if sent and stale is not None:
                    # Another apply (the check after a command, sent at the same
                    # time) may have ended it meanwhile.
                    self.preset_stale.pop(entity_id, None)
                    if kept:
                        await self._async_preset_temperature(entity_id, target.preset or "", stale)
                elif sent and followup is not None and known is not None:
                    # The command repeated (a device that has not reported yet):
                    # the temperature known for the level goes again after it.
                    await self._send(
                        entity_id,
                        "set_temperature",
                        ATTR_TEMPERATURE,
                        self._device_value(state, known),
                        keep_preset=True,
                        force=force,
                    )
                return sent
        if self._on_other_level_preset(state, target):
            # Off the preset of the level before (e.g. away), then the temperature:
            # some refuse a temperature on it, or keep its mode (a holiday mode).
            await self._send(entity_id, "set_preset_mode", "preset_mode", PRESET_NONE, force=force)
        temperature = self._climate_temperature(target)
        if temperature is None:
            self.house.notify(
                f"preset_{self.id}_{target.preset}",
                f"{self.name}: the level '{self.display_name(target.preset)}' is not "
                f"available on {entity_id} and its temperature is unknown. "
                "Configure this preset in the thermostat.",
                code="preset_missing",
                params={"level": self.display_name(target.preset), "entity": entity_id},
                room=self.id,
            )
            return False
        value = self._device_value(state, temperature)
        asking = own_schedule and _schedule_without_manual(state)
        before = self.schedule_asked.get(entity_id)
        if asking:
            # Before the call: it may leave its schedule before the call returns.
            self.schedule_asked[entity_id] = (value, dt_util.utcnow())
        sent = await self._send(entity_id, "set_temperature", ATTR_TEMPERATURE, value, force=force)
        if asking and entity_id in self.schedule_asked:
            if sent:
                # Still on it: what it reported during the call is from before.
                self.schedule_asked[entity_id] = (value, dt_util.utcnow())
            elif before is not None:
                self.schedule_asked[entity_id] = before
            else:
                del self.schedule_asked[entity_id]
        return sent

    async def _async_preset_temperature(self, entity_id: str, preset: str, sent: float) -> None:
        """After a temperature, the preset sent again: a device still holding that
        temperature (it keeps the preset with it) gets the one known for the level."""
        state = self.hass.states.get(entity_id)
        known = self.observed_temps.get(preset)
        if not valid(state) or known is None:
            return
        assert state is not None
        if float_attr(state, ATTR_TEMPERATURE) != sent:
            return
        value = self._device_value(state, known)
        if value != sent and await self._send(
            entity_id, "set_temperature", ATTR_TEMPERATURE, value, keep_preset=True
        ):
            self.preset_followup[entity_id] = preset

    def _device_value(self, state: State, temperature: float) -> float:
        """Temperature to send, in the unit of the thermostat.

        A thermostat rounds to its own step; where that would take a value
        within the maximum of the house above it, the value is rounded down to
        the step instead, so the thermostat never holds more than the maximum.
        A value meant to be above the maximum (the valve exercise) is sent as
        it is.
        """
        unit = system_unit(self.hass)
        value = round(float(from_celsius(temperature, unit)), 1)
        step = float_attr(state, "target_temp_step")
        if step:
            maximum = float(from_celsius(self.max_temp(), unit))
            if value <= maximum + 1e-9 < round(value / step) * step:
                value = round(math.floor(maximum / step + 1e-9) * step, 2)
        # The limits the device applies by itself: sent within them, so what it
        # reports is what was sent (not a manual change).
        high = self._device_limit(state.entity_id, "max")
        low = self._device_limit(state.entity_id, "min")
        if high is not None:
            value = min(value, high)
        if low is not None:
            value = max(value, low)
        return self._within_entity_range(state, value)

    def _within_entity_range(self, state: State, value: float) -> float:
        """The value within the range of the entity (Home Assistant refuses any other).

        Below its minimum (e.g. a heat pump that goes no lower than 16 for a
        vacation at 12) the room is held at that minimum, and told so once.
        """
        entity_id = state.entity_id
        high = float_attr(state, "max_temp")
        low = float_attr(state, "min_temp")
        told = self.range_min_told.get(entity_id)
        if told is not None and (low is None or low < told - 1e-9):
            # The minimum was lowered on the device: the alert no longer applies.
            del self.range_min_told[entity_id]
            self.house.clear_alert(f"range_{entity_id}_min")
        if high is not None and value > high:
            value = high
        if (
            told is not None
            and low is not None
            and value >= low - 1e-9
            and entity_id in self.range_min_told
        ):
            # The room wants it at or above the minimum again: the alert ends.
            del self.range_min_told[entity_id]
            self.house.clear_alert(f"range_{entity_id}_min")
            told = None
        if low is not None and value < low - 1e-9:
            if told is None or told != low:
                self.range_min_told[entity_id] = low
                unit = system_unit(self.hass)
                self.house.notify(
                    f"range_{entity_id}_min",
                    f"{self.name}: {entity_id} accepts at least {low:g} {unit}, so the room "
                    f"is held at {low:g} {unit} instead of {value:g} {unit}: lower the "
                    "minimum on the device (or in its app) if you want it lower.",
                    code="device_range_min",
                    params={
                        "entity": entity_id,
                        "value": f"{low:g} {unit}",
                        "target": f"{value:g} {unit}",
                    },
                    room=self.id,
                )
            value = low
        return value

    def _device_limit(self, entity_id: str, kind: str) -> float | None:
        """A limit learned from the device (its unit); forgotten after a day, to see a new setting."""
        value, expired = self.limits.get(entity_id, kind, dt_util.utcnow())
        if expired:
            self.house.clear_alert(f"limit_{entity_id}_{kind}")
        return value

    def _check_device_limit(self, entity_id: str, old: State | None, new: State | None) -> bool:
        """True when a thermostat reports its own limit instead of the value sent.

        After a boost or the valve exercise (a value above the target) it may
        report less, but at least the target: that is its own maximum. After
        frost protection or off (a value below every level) it may report more,
        but below the lowest level: that is its own minimum. Neither is a
        manual change; the limit is kept for the next commands and told.
        """
        if old is None or new is None or not valid(new):
            return False
        if float_attr(new, ATTR_TEMPERATURE) == float_attr(old, ATTR_TEMPERATURE):
            return False
        return self._learn_device_limit(entity_id, new, reported_now=True)

    def _learn_device_limit(
        self, entity_id: str, new: State | None, *, reported_now: bool = False
    ) -> bool:
        """True when what a thermostat shows now is its own limit for the last value sent.

        Also used without a change of the device (the verification, the next
        command): a TRV that already held its limit reports nothing new.
        """
        if new is None or not valid(new) or new.state == STATE_OFF:
            return False
        sent = self.sent.last_value(entity_id, ATTR_TEMPERATURE)
        reported = float_attr(new, ATTR_TEMPERATURE)
        if sent is None or reported is None:
            return False
        try:
            sent = float(sent)
        except (TypeError, ValueError):
            return False
        # A TRV that has shown the value sent accepted it: any other value after
        # that is a person's, not its limit.
        if self.sent.is_confirmed(entity_id, ATTR_TEMPERATURE):
            return False
        now = dt_util.utcnow()
        # Only right after the command: a TRV holds its limit when it gets it.
        sent_at = self.sent.last_sent_at(entity_id, ATTR_TEMPERATURE)
        if sent_at is None or now - sent_at > SENT_RECENT:
            return False
        # A value sent before, reported now (late, or once more after the new one),
        # is an echo, not a limit. (At the check, the TRV has held what it shows
        # since before the command was sent again.)
        margin = step_margin(new)
        earlier = self.sent.recent_values(entity_id, ATTR_TEMPERATURE, now)
        if (
            reported_now
            and any(close(reported, v, margin) for v in earlier)
            and not close(reported, sent, margin)
        ):
            return False
        unit = system_unit(self.hass)
        base = self._target_temperature_of(self.decision.target) if self.decision else None
        levels = [self.level_temp(p) for p in PRESETS]
        lowest = min((v for v in levels if v is not None), default=None)
        kind = limit_kind(
            sent,
            reported,
            margin,
            target=None if base is None else float(from_celsius(base, unit)),
            exercising=self._exercise_until is not None,
            lowest_level=None if lowest is None else float(from_celsius(lowest, unit)),
        )
        if kind is None:
            return False
        previous = self.limits.learn(entity_id, kind, reported, now)
        if previous is not None and abs(previous - reported) > margin:
            # The limit changed on the device: the alert tells the new value.
            self.house.clear_alert(f"limit_{entity_id}_{kind}")
        self.sent.replace(entity_id, ATTR_TEMPERATURE, reported)
        shown = f"{reported:g} {unit}"
        self.house.notify(
            f"limit_{entity_id}_{kind}",
            f"{self.name}: {entity_id} accepts at {'most' if kind == 'max' else 'least'} {shown}; "
            f"{'raise its Max temperature' if kind == 'max' else 'lower its Min temperature'} "
            "on the device if the room needs more.",
            code=f"device_limit_{kind}",
            params={"entity": entity_id, "value": shown},
            room=self.id,
        )
        return True

    async def _send(
        self,
        entity_id: str,
        service: str,
        key: str,
        value: Any,
        field: str | None = None,
        *,
        force: bool = False,
        keep_preset: bool = False,
    ) -> bool:
        """Send one climate command and remember the value it sets.

        The same command is not sent again while the device has not reported a
        change since (a TRV that confirms late), for up to the verification
        delay; ``force`` (the verification) sends it anyway.
        """
        name = field or key
        mode = self.house.unmanaged_mode(entity_id)
        if mode is not None:
            # Set by hand to cool (or dry, fan only): the person's until it leaves
            # that mode. Nothing is sent, whatever the rule (MANAGED_HVAC_MODES).
            _LOGGER.debug(
                "%s: %s is on %s, set by hand: %s not sent", self.name, entity_id, mode, service
            )
            return False
        now = dt_util.utcnow()
        waiting = self.pending_command.setdefault(entity_id, {})
        pending = waiting.get(name)
        if (
            not force
            and pending is not None
            and pending[:2] == (service, value)
            and now - pending[2] < timedelta(seconds=VERIFY_DELAY)
        ):
            return False
        # What the device shows before the command: some TRVs report it once more
        # after showing the new value, however long ago it was set. Only for the
        # temperature and the preset: turning a device off by hand right after it
        # was turned on stays a manual change.
        # As the room last saw it: a person's change that came meanwhile, not
        # handled yet, is no value the device showed before the command.
        before = (
            self.seen_states[entity_id]
            if entity_id in self.seen_states
            else self.hass.states.get(entity_id)
        )
        shown = None
        if valid(before) and name != "state":
            shown = before.state if name == "state" else before.attributes.get(name)  # type: ignore[union-attr]
        # Marked before the call: the device may report before it returns.
        stale = self.preset_stale.get(entity_id)
        if service == "set_temperature" and self.command_mode == COMMAND_PRESET and not keep_preset:
            self.preset_stale[entity_id] = float(value)
        waiting[name] = (service, value, now)
        # Noted before the call too (#28): a slow TRV (ZHA waits for it to confirm)
        # may report the new value itself while the call still waits, with a context
        # of its own. Kept when the call fails: a TRV that timed out often applies
        # the command anyway, and its late report is no person's change either.
        self.sent.record(entity_id, name, value, shown, now)
        ok = await self._call("climate", service, {ATTR_ENTITY_ID: entity_id, key: value})
        if ok:
            if name == "state" and value != STATE_OFF and entity_id in self.on_off_devices:
                self.relays_on.add(entity_id)
            return ok
        if pending is None:
            waiting.pop(name, None)
        else:
            waiting[name] = pending
        if stale is None:
            self.preset_stale.pop(entity_id, None)
        else:
            self.preset_stale[entity_id] = stale
        return ok

    def _log_report(self, event: Event[EventStateChangedData]) -> None:
        """The answer of a thermostat or relay of the room, in the debug log.

        Only when what it was set to or its heating changed: its temperature alone
        changes too often.
        """
        entity_id = event.data["entity_id"]
        if (
            entity_id not in self.climates and entity_id not in self.switches
        ) or not _LOGGER.isEnabledFor(logging.DEBUG):
            return
        before, after = (reported_values(event.data[key]) for key in ("old_state", "new_state"))
        if before != after:
            _LOGGER.debug(
                "Room %s: %s reports %s, before %s (%s)",
                self.name,
                entity_id,
                after,
                before,
                "after a command of SHC"
                if self.house.is_own_context(event.context)
                else "by itself, by hand or late",
            )

    def _note_report(self, entity_id: str, old: State | None, new: State | None) -> None:
        """A device reported a change of what was sent to it: no longer pending."""
        waiting = self.pending_command.get(entity_id)
        if not waiting or old is None or new is None:
            return
        for name in list(waiting):
            if name == "state":
                changed = old.state != new.state
            else:
                changed = old.attributes.get(name) != new.attributes.get(name)
            if changed:
                del waiting[name]

    async def _async_apply_relay(self, target: Target) -> bool:
        """On/off control for switches or climates in hvac_mode command mode."""
        now = dt_util.utcnow()
        self.relay_waiting = None
        self._relay_wait_until = None
        # The real state first: inside the hysteresis band it stays as it is
        # (also when a person switched it by hand).
        actual = self._relay_actual()
        if actual is None:
            return False
        self._note_relay_state(actual, now)
        held = self.opened_for_source
        # Just kept open for the heat source: the TRV was on only for it. The
        # band starts again from off, without the minimum on time.
        released = self._relay_held and not held
        band_from = False if released else actual
        if target.kind == KIND_OFF:
            want = False
        else:
            temperature = self._resolve_temperature(target)
            if temperature is None or self.current_temp is None:
                want = False
            else:
                below, above = self.heat_band(temperature)
                want, by_model = on_off_wanted(
                    band_from,
                    self.current_temp,
                    temperature,
                    below,
                    self._inertia_extreme(now, temperature - below),
                    above=above,
                    below_too=self._inertia_below(temperature),
                )
                if by_model and not want:
                    self.inertia_stop = self._inertia_peak
        if want or target.kind == KIND_OFF:
            self.inertia_stop = None
        if want == actual:
            sent = False
            if want and self.source != SOURCE_SWITCH:
                # Already on (turned on by hand, or on at the start): it heats as
                # far as it can too, else it keeps its own lower target. With
                # several thermostats the room is on when one is: one left off
                # (a command it did not take) is turned on with the others.

                async def keep_on(entity_id: str) -> bool:
                    state = self.hass.states.get(entity_id)
                    if valid(state) and state.state == STATE_OFF:  # type: ignore[union-attr]
                        on_mode = heat_mode(state.attributes.get("hvac_modes"))  # type: ignore[union-attr]
                        self.sent.start(entity_id)
                        if await self._send(
                            entity_id, "set_hvac_mode", "hvac_mode", on_mode, "state"
                        ):
                            await self._async_heat_to_max(entity_id, turned_on=True)
                            return True
                        return False
                    await self._async_heat_to_max(entity_id)
                    return False

                sent = any(await _at_once(*(keep_on(e) for e in self.managed_climates)))
            self._relay_held = held and want
            return sent
        if not released and self._relay_must_wait(actual, now):
            return False
        ok = True
        # All the devices at once: a slow one does not hold the others back.
        if self.source == SOURCE_SWITCH:
            ok = all(await _at_once(*(self._async_switch(e, want) for e in self.switches)))
        else:

            async def climate(entity_id: str) -> bool:
                state = self.hass.states.get(entity_id)
                on_mode = heat_mode(state.attributes.get("hvac_modes") if valid(state) else None)  # type: ignore[union-attr]
                self.sent.start(entity_id)
                sent = await self._send(
                    entity_id, "set_hvac_mode", "hvac_mode", on_mode if want else STATE_OFF, "state"
                )
                if want:
                    await self._async_heat_to_max(entity_id, turned_on=True)
                else:
                    self.max_sent.discard(entity_id)
                return sent

            ok = all(await _at_once(*(climate(e) for e in self.managed_climates)))
        if ok:
            self._relay_on = want
            self._relay_held = held and want
            if not held:
                # Kept open is no start of the room: no minimum on time after it.
                self._relay_changed = now
        return ok

    async def _async_switch(self, entity_id: str, on: bool) -> bool:
        """Turn a relay on or off; False when the call fails."""
        state = STATE_ON if on else STATE_OFF
        now = dt_util.utcnow()
        # Noted before the call: the switch may report before it returns. As
        # for a thermostat, the command waits for its report (a Zigbee relay
        # may confirm seconds later): the room takes the relay as sent meanwhile.
        before = self.sent.last.get(entity_id)
        waiting = self.pending_command.setdefault(entity_id, {})
        pending = waiting.get("state")
        self.sent.set_last(entity_id, {"state": state})
        waiting["state"] = (SERVICE_TURN_ON if on else SERVICE_TURN_OFF, state, now)
        sent = await self._call(
            entity_id.split(".", 1)[0],
            SERVICE_TURN_ON if on else SERVICE_TURN_OFF,
            {ATTR_ENTITY_ID: entity_id},
        )
        if not sent:
            if before is None:
                self.sent.last.pop(entity_id, None)
            else:
                self.sent.set_last(entity_id, before)
            if pending is None:
                waiting.pop("state", None)
            else:
                waiting["state"] = pending
        elif on:
            self.relays_on.add(entity_id)
        return sent

    async def _async_heat_to_max(self, entity_id: str, *, turned_on: bool = False) -> None:
        """An on / off thermostat that is on heats as far as it can: its own
        target (at 20 with the room at 21) would close it before the room is
        warm. The room sensor turns it off.

        Sent once per time it is on (turned on, or found on): one that keeps
        its own limit, or a schedule preset that ignores the temperature, is
        not sent it again and again. A change made on it sends it again.
        """
        state = self.hass.states.get(entity_id)
        if not valid(state):
            return
        assert state is not None
        if not turned_on and entity_id in self.max_sent:
            return
        self.max_sent.add(entity_id)
        if entity_id not in self.keeps_auto and (manual := _manual_preset(state)) is not None:
            # On its schedule preset: put on manual, so it takes the temperature.
            self.auto_left_at[entity_id] = dt_util.utcnow()
            await self._send(entity_id, "set_preset_mode", "preset_mode", manual)
        current = float_attr(state, ATTR_TEMPERATURE)
        value = self._device_value(state, self.max_temp())
        if current is not None and current != value:
            await self._send(entity_id, "set_temperature", ATTR_TEMPERATURE, value)

    async def async_apply_manual(self, target: Target, hours: float | None) -> None:
        """Service: set a manual target and keep it as an override."""
        self.apply_manual_target(target, hours)

    # ------------------------------------------------------------------
    # Setters used by entities and services
    # ------------------------------------------------------------------
    async def async_set_level(self, preset: str, value: float) -> None:
        """Set the temperature of a custom level."""
        if preset == "nearby":
            self.nearby_temp = value
        else:
            self.levels[preset] = value
        await self.house.async_evaluate_or_notify()

    async def async_set_child_lock(self, on: bool) -> None:
        """Enable or disable the child lock."""
        self.child_lock = on
        await self.house.async_evaluate_or_notify()


def _auto_with_heat(state: State) -> bool:
    """In auto (its own schedule) while it also has heat."""
    return state.state == "auto" and "heat" in (state.attributes.get("hvac_modes") or [])


def _on_schedule_preset(state: State) -> bool:
    """On the preset of its own schedule (e.g. ``schedule``, ``auto``, ``program``)."""
    preset = state.attributes.get("preset_mode")
    return isinstance(preset, str) and preset.lower() in SCHEDULE_PRESETS


def _schedule_without_manual(state: State) -> bool:
    """In auto on its schedule preset, with heat but no ``manual`` preset to choose."""
    return _auto_with_heat(state) and _on_schedule_preset(state) and _manual_preset(state) is None


def _on_manual_preset(state: State) -> bool:
    """On its ``manual`` preset: it keeps the temperature it was sent."""
    preset = state.attributes.get("preset_mode")
    return isinstance(preset, str) and preset.lower() == MANUAL_PRESET


def _manual_preset(state: State) -> str | None:
    """The manual preset to leave its schedule preset for, when it has one."""
    if not _on_schedule_preset(state):
        return None
    for preset in state.attributes.get("preset_modes") or []:
        if isinstance(preset, str) and preset.lower() == MANUAL_PRESET:
            return preset
    return None
