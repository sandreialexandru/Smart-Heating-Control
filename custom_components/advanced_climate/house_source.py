"""The heat source of the house: the boiler, the circuits, the second source, keeping valves open and the checks of the source."""

from __future__ import annotations

import logging
import math
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.climate import ClimateEntityFeature
from homeassistant.const import (
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_ON,
)
from homeassistant.core import (
    State,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .const import (
    CONF_BOILER_BOOST,
    CONF_BOILER_ENTITY,
    CONF_BOILER_IDLE_TEMP,
    CONF_BOILER_MIN_OFF,
    CONF_BOILER_MIN_ON,
    CONF_BOILER_MIN_ROOMS,
    CONF_CIRCUITS,
    CONF_COMP_ENABLED,
    CONF_CUTOFF_ENABLED,
    CONF_FORECAST_ENABLED,
    CONF_FROST_TEMP,
    CONF_KEEP_LAST_OPEN,
    CONF_MAX_TEMP,
    CONF_OUTDOOR_SENSOR,
    CONF_PRICE_LOW,
    CONF_PRICE_LOW_ENTITY,
    CONF_PRICE_SENSOR,
    CONF_PV_SENSOR,
    CONF_PV_THRESHOLD,
    CONF_SEASON_MODE,
    CONF_SECONDARY_SOURCE,
    CONF_SOURCE_COLD_BELOW,
    CONF_SOURCE_CRITERION,
    CONF_SOURCE_CRITERION_ENTITY,
    CONF_SOURCE_SWITCH_MINUTES,
    CONF_WEATHER,
    CONF_WINDOW_IGNORE_ABOVE,
    CRITERION_CHEAP,
    CRITERION_COLD,
    CRITERION_ENTITY,
    CRITERION_NONE,
    CRITERION_PV,
    HEAT_SOURCE_AUTO,
    HEAT_SOURCE_PRIMARY,
    HEAT_SOURCE_SECONDARY,
    RULE_FAR,
    RULE_HOUSE_AWAY,
    RULE_OPTIMAL_STOP,
    RULE_UNOCCUPIED,
    RULE_VACATION,
    RULE_WINDOW,
    SEASON_AUTO,
)
from .room import Room
from .util import (
    FAHRENHEIT,
    as_list,
    call_service,
    float_attr,
    float_state,
    from_celsius,
    heat_mode,
    iso,
    system_unit,
    unmanaged_mode,
    valid,
)

_LOGGER = logging.getLogger(__name__.rsplit(".", 1)[0] + ".house")


# The rules that keep the house lower than its schedule, each counted as the time
# at least one room is under it (the time of the house, not added up per room).
RULE_TIME_GROUPS: dict[str, tuple[str, ...]] = {
    "away": (RULE_HOUSE_AWAY, RULE_VACATION, RULE_FAR),
    "unoccupied": (RULE_UNOCCUPIED,),
    "optimal_stop": (RULE_OPTIMAL_STOP,),
    "window": (RULE_WINDOW,),
}


class HouseSource:
    """The heat source of the house: the boiler, the circuits, the second source, keeping valves open and the checks of the source."""

    # ------------------------------------------------------------------
    # Boiler / heat demand
    # ------------------------------------------------------------------
    async def _async_control_boiler(self, now: datetime) -> None:
        """Switch the boiler from the heat demand of the rooms, with minimum on / off times."""
        opts = self.options
        # The heat source in use (primary or secondary) is decided first.
        self._choose_source(now)
        # Only the rooms that heat from the heat source of the house start it,
        # and of them only those that may (not the secondary rooms).
        sourced = {rid: room for rid, room in self.rooms.items() if room.uses_house_source}
        starters = {rid: room for rid, room in sourced.items() if room.starts_house_source}
        needed = max(1, int(opts[CONF_BOILER_MIN_ROOMS]))
        count = sum(1 for room in starters.values() if room.heat_demand)
        demand = count >= needed if starters else False
        # More rooms needed than the house has (rooms were removed): the heat
        # source would start only for frost protection.
        if opts.get(CONF_BOILER_ENTITY) and needed > len(starters):
            self.notify(
                "boiler_min_rooms",
                f"Rooms needed to start the heat source is {needed}, but the house has "
                f"{len(starters)} rooms that can start it: the heat source starts only for "
                "frost protection.",
                code="boiler_min_rooms",
                params={"needed": needed, "rooms": len(starters)},
            )
        else:
            self.clear_alert("boiler_min_rooms")
        # Frost protection of any room starts the heat source on its own (no
        # rooms needed, also while paused).
        frost = any(room.frost_demand for room in sourced.values())
        # The house asks for heat also when a room with its own heat does; only
        # the rooms of the heat source switch the heat source.
        self.heat_demand = (
            demand
            or frost
            or any(room.heat_demand for room in self.rooms.values() if not room.uses_house_source)
        )
        # Right after a start, until the first periodic check, the heat source and
        # its circuits stay as they were found (frost protection aside): the devices
        # show their restored state until they report again, and an old "heating"
        # would start the heat source for a few seconds (#48). The rooms get their
        # commands at once all the same.
        held = not self.settled and not frost and bool(self.source_entity)
        # Circuits: the relay of a circuit opens before the heat source starts for
        # a room of it, and closes after the heat source stops. A room of a closed
        # circuit does not start the heat source (its water would have nowhere
        # to go).
        circuits = self.circuits
        if circuits:
            # Only when the heat source is to start: a room waiting for other
            # rooms does not run its pump for nothing. Without a heat source the
            # zone valves start the boiler themselves (wired): a room asking for
            # heat opens its own. In a pause something else controls the
            # heating: only for frost protection.
            source = bool(self.source_entity)
            wanted = {
                room.circuit
                for room in (sourced if source else self.rooms).values()
                if room.circuit
                and (
                    room.frost_demand
                    or (
                        not self.paused
                        and room.heat_demand
                        and (not source or (demand and room.starts_house_source))
                    )
                )
            }
            opened = [] if held else await self._async_switch_circuits(sorted(wanted), True)
            if self.paused:
                self._pause_circuits |= set(opened)

            def open_path(room: Room) -> bool:
                return room.circuit is None or self.circuit_on(room.circuit) is True

            count = sum(1 for room in starters.values() if room.heat_demand and open_path(room))
            demand = count >= needed if starters else False
            frost = any(room.frost_demand and open_path(room) for room in sourced.values())
        self._note_demand_gap(starters, sourced, demand, frost, held)
        demand = demand or frost
        # Heating time of the house: while the heat source runs (its real state),
        # without one while at least one room heats.
        configured, source_on = self.heat_source_state()
        running = bool(source_on) if configured else any(r.heating for r in self.rooms.values())
        self._note_source(now, source_on)
        self._check_source_available(now)
        self._check_circuits_available(now)
        if self._source_running_since is not None:
            self.boiler_runtime_s += (now - self._source_running_since).total_seconds()
            self._source_running_since = None
        if running:
            self._source_running_since = now
        # The time of the house under each rule that keeps it lower.
        for key, rules in RULE_TIME_GROUPS.items():
            since = self._rule_since.pop(key, None)
            if since is not None:
                self.rule_time_s[key] += (now - since).total_seconds()
            if any(room.rule in rules for room in self.rooms.values()):
                self._rule_since[key] = now

        self.source_waiting = None
        self._source_wait_until = None
        other_runs = False
        if self.secondary_source and not self.paused and not held:
            # The source not in use stays stopped, before the other one starts.
            # In a pause something else controls the heating: left alone.
            for entity_id in self.source_entities:
                if entity_id != self.source_entity:
                    other_runs |= not await self._async_stop_source(entity_id, now)
        if not other_runs and not held:
            await self._async_switch_source(now, demand, frost)
        if circuits and not held:
            # Closed only once the heat source is off, or while another one stays
            # open; without a heat source at once (the boiler stops with its valves).
            configured, running = self.heat_source_state()
            free = not configured or running is False
            still = [c for c in circuits if c in wanted and self.circuit_on(c)]
            if self.paused:
                # Only those turned on in the pause for frost protection.
                done = sorted(c for c in self._pause_circuits if c not in wanted)
                if done and (free or still):
                    await self._async_switch_circuits(done, False)
                    self._pause_circuits -= set(done)
            else:
                self._pause_circuits = set()
                if free or still:
                    await self._async_switch_circuits(
                        [c for c in circuits if c not in wanted], False
                    )

    @property
    def circuits(self) -> list[str]:
        """The relays of the heating circuits (also without a heat source: zone
        valves that start the boiler themselves)."""
        return as_list(self.options.get(CONF_CIRCUITS))

    def circuit_on(self, entity_id: str) -> bool | None:
        """Whether a circuit relay is on (None while unavailable or unknown)."""
        state = self.hass.states.get(entity_id)
        if not valid(state):
            return None
        return state.state == STATE_ON  # type: ignore[union-attr]

    async def _async_switch_circuits(self, entities: list[str], on: bool) -> list[str]:
        """Turn circuit relays on or off (those not already so); those switched."""
        switched: list[str] = []
        for entity_id in entities:
            state = self.circuit_on(entity_id)
            if state is None or state == on:
                continue
            _LOGGER.debug(
                "%s: turns %s the circuit %s", self.entry.title, "on" if on else "off", entity_id
            )
            try:
                await call_service(
                    self.hass,
                    entity_id.split(".", 1)[0],
                    SERVICE_TURN_ON if on else SERVICE_TURN_OFF,
                    {"entity_id": entity_id},
                    context=self.new_context(),
                )
            except (HomeAssistantError, ValueError) as err:
                _LOGGER.warning("Could not switch the circuit %s: %s", entity_id, err)
            else:
                switched.append(entity_id)
        return switched

    # ------------------------------------------------------------------
    # Primary and secondary heat source
    # ------------------------------------------------------------------
    @property
    def secondary_source(self) -> str | None:
        """The secondary heat source (only with a primary one)."""
        if not self.options.get(CONF_BOILER_ENTITY):
            return None
        return self.options.get(CONF_SECONDARY_SOURCE) or None

    @property
    def source_entities(self) -> list[str]:
        """The heat sources of the house: the primary one, then the secondary one."""
        primary = self.options.get(CONF_BOILER_ENTITY)
        if not primary:
            return []
        return [primary, *([self.secondary_source] if self.secondary_source else [])]

    @property
    def source_criterion(self) -> str:
        """The criterion of the Automatic choice; none when it cannot work.

        Each one needs what it reads: the PV sensor (and its threshold), an
        outdoor temperature, the price sensor with its low limit, the entity.
        """
        if not self.secondary_source:
            return CRITERION_NONE
        opts = self.options
        criterion = opts.get(CONF_SOURCE_CRITERION, CRITERION_NONE)
        works = {
            CRITERION_PV: bool(opts.get(CONF_PV_SENSOR)),
            CRITERION_COLD: self.outdoor_configured,
            CRITERION_CHEAP: bool(opts.get(CONF_PRICE_SENSOR))
            and (
                opts.get(CONF_PRICE_LOW) not in (None, "") or bool(opts.get(CONF_PRICE_LOW_ENTITY))
            ),
            CRITERION_ENTITY: bool(opts.get(CONF_SOURCE_CRITERION_ENTITY)),
        }
        return criterion if works.get(criterion) else CRITERION_NONE

    def criterion_on(self) -> bool | None:
        """The criterion asks for the secondary source (None: unknown now)."""
        opts = self.options
        criterion = self.source_criterion
        if criterion == CRITERION_PV:
            surplus = float_state(self.hass, opts.get(CONF_PV_SENSOR))
            return None if surplus is None else surplus >= float(opts[CONF_PV_THRESHOLD])
        if criterion == CRITERION_COLD:
            outdoor = self.outdoor_now
            return None if outdoor is None else outdoor < float(opts[CONF_SOURCE_COLD_BELOW])
        if criterion == CRITERION_CHEAP:
            price = float_state(self.hass, opts.get(CONF_PRICE_SENSOR))
            low = self.price_limit("low")
            return None if price is None or low is None else price <= low
        if criterion == CRITERION_ENTITY:
            state = self.hass.states.get(opts[CONF_SOURCE_CRITERION_ENTITY])
            return state.state == STATE_ON if valid(state) else None  # type: ignore[union-attr]
        return None

    @property
    def source_options(self) -> list[str]:
        """The choices of the select: Automatic only with a criterion."""
        manual = [HEAT_SOURCE_PRIMARY, HEAT_SOURCE_SECONDARY]
        return [HEAT_SOURCE_AUTO, *manual] if self.source_criterion != CRITERION_NONE else manual

    @property
    def source_choice(self) -> str:
        """The choice of the user, as it applies."""
        return self.source_chooser.effective_choice(self.source_criterion != CRITERION_NONE)

    @property
    def active_source(self) -> str:
        """The heat source in use: primary or secondary."""
        if not self.secondary_source:
            return HEAT_SOURCE_PRIMARY
        return self.source_chooser.active or HEAT_SOURCE_PRIMARY

    @property
    def source_entity(self) -> str | None:
        """The entity of the heat source in use (None without a heat source)."""
        entities = self.source_entities
        if not entities:
            return None
        return entities[1] if self.active_source == HEAT_SOURCE_SECONDARY else entities[0]

    @property
    def source_switch_at(self) -> datetime | None:
        """When Automatic will change the source (the criterion changed, not for long yet)."""
        if self.source_choice != HEAT_SOURCE_AUTO:
            return None
        at = self.source_chooser.switch_at(self.criterion_on(), self._source_switch_delay)
        # Past already: the source wanted is unavailable (the other one heats).
        if at is not None and at <= dt_util.utcnow():
            return None
        return at

    @property
    def _source_switch_delay(self) -> timedelta:
        return timedelta(minutes=float(self.options[CONF_SOURCE_SWITCH_MINUTES]))

    async def async_set_source(self, option: str) -> None:
        """Choose the heat source: automatic, primary or secondary."""
        if option not in self.source_options:
            raise HomeAssistantError(f"Unknown heat source choice {option}")
        self.source_chooser.choice = option
        await self.async_evaluate_or_notify()

    def _choose_source(self, now: datetime) -> str | None:
        """Decide the heat source in use; the entity of the one left, if it changed.

        The one wanted (by hand, or by the criterion in Automatic) is used, unless
        it is unavailable while the other one works: then the other one heats.
        """
        if not self.secondary_source:
            return None
        chooser = self.source_chooser
        auto = self.source_criterion != CRITERION_NONE
        want = chooser.wanted(now, self.criterion_on(), auto, self._source_switch_delay)
        primary, secondary = self.source_entities
        entity = {HEAT_SOURCE_PRIMARY: primary, HEAT_SOURCE_SECONDARY: secondary}
        other = HEAT_SOURCE_SECONDARY if want == HEAT_SOURCE_PRIMARY else HEAT_SOURCE_PRIMARY
        if not valid(self.hass.states.get(entity[want])) and valid(
            self.hass.states.get(entity[other])
        ):
            want = other
        previous = chooser.active
        chooser.active = want
        if previous is None or previous == want:
            return None
        # Each source keeps its own minimum on / off times: the old one stops
        # after its minimum on time, the new one starts after its minimum off
        # time (and once the old one stopped).
        self.async_save()
        return entity[previous]

    @property
    def boiler_changed(self) -> datetime | None:
        """When the heat source in use last started or stopped."""
        entity = self.source_entity
        return self.source_changed.get(entity) if entity else None

    def _source_min_wait(self, entity_id: str, is_on: bool, now: datetime) -> datetime | None:
        """Until when the minimum on (or off) time of a heat source runs (None: over)."""
        changed = self.source_changed.get(entity_id)
        if changed is None:
            return None
        opts = self.options
        minimum = timedelta(
            minutes=float(opts[CONF_BOILER_MIN_ON] if is_on else opts[CONF_BOILER_MIN_OFF])
        )
        return changed + minimum if now - changed < minimum else None

    async def _async_stop_source(self, entity_id: str, now: datetime) -> bool:
        """Keep a heat source not in use stopped (off, or at its idle temperature if
        boosted); False while it still runs its minimum on time."""
        state = self.hass.states.get(entity_id)
        if not valid(state) or self.unmanaged_mode(entity_id) is not None:
            # Set by hand to cool (or dry, fan only): the person's, not stopped.
            return True
        boost = self._source_boost(state)  # type: ignore[arg-type]
        is_on = self._source_is_on(state, boost)  # type: ignore[arg-type]
        if not is_on and (
            boost is None or self._source_settled(state, boost, False)  # type: ignore[arg-type]
        ):
            return True
        if is_on and (until := self._source_min_wait(entity_id, True, now)) is not None:
            self.source_waiting = "min_on"
            self._source_wait_until = until
            return False
        stopped = await self._async_command_source(entity_id, state, boost, False)  # type: ignore[arg-type]
        if stopped and is_on:
            self.source_changed[entity_id] = now
        return True

    async def _async_switch_source(self, now: datetime, demand: bool, frost: bool) -> None:
        """Start or stop the heat source in use, with its minimum on / off times."""
        boiler = self.source_entity
        if not boiler:
            return
        want = demand
        if not self.paused:
            # Frost protection of a pause is over once the pause ends.
            self._frost_started = False
        else:
            # Paused: only frost protection; a heat source started for it is
            # stopped again when it is no longer needed.
            if frost:
                want = True
            elif self._frost_started:
                want = False
            else:
                return
        state = self.hass.states.get(boiler)
        if not valid(state):
            return
        if self.unmanaged_mode(boiler) is not None:
            # A thermostat as the heat source, set by hand to cool (or dry, fan
            # only): neither started nor stopped until it leaves that mode.
            return
        boost = self._source_boost(state)  # type: ignore[arg-type]
        is_on = self._source_is_on(state, boost)  # type: ignore[arg-type]
        if is_on == want and (boost is None or self._source_settled(state, boost, want)):  # type: ignore[arg-type]
            return
        # Only the stop temperature of a boosted source is taken back (it was
        # changed by hand): not a start or a stop, no minimum time to wait for.
        correction = is_on == want
        if not correction and (until := self._source_min_wait(boiler, is_on, now)) is not None:
            self.source_waiting = "min_on" if is_on else "min_off"
            self._source_wait_until = until
            return
        if not await self._async_command_source(boiler, state, boost, want):  # type: ignore[arg-type]
            return
        self.boiler_on = want
        if not correction:
            self.source_changed[boiler] = now
            self._frost_started = bool(want and self.paused)

    async def _async_command_source(
        self, boiler: str, state: State, boost: tuple[float, float] | None, want: bool
    ) -> bool:
        """Start or stop one heat source; False when the command failed."""
        context = self.new_context()
        domain = boiler.split(".", 1)[0]
        _LOGGER.debug(
            "%s: %s the heat source %s%s",
            self.entry.title,
            "starts" if want else "stops",
            boiler,
            "" if boost is None else f" (sends {boost[0] if want else boost[1]})",
        )
        try:
            if domain == "climate" and boost is not None:
                # Boosted: always in its heat mode, at the maximum of the house
                # to start, at the frost protection of the house to stop.
                on_mode = heat_mode(state.attributes.get("hvac_modes"))
                await call_service(
                    self.hass,
                    "climate",
                    "set_temperature",
                    {
                        "entity_id": boiler,
                        "temperature": boost[0] if want else boost[1],
                        "hvac_mode": on_mode,
                    },
                    context=context,
                )
            elif domain == "climate":
                on_mode = heat_mode(state.attributes.get("hvac_modes"))
                await call_service(
                    self.hass,
                    "climate",
                    "set_hvac_mode",
                    {"entity_id": boiler, "hvac_mode": on_mode if want else "off"},
                    context=context,
                )
            else:
                await call_service(
                    self.hass,
                    domain,
                    SERVICE_TURN_ON if want else SERVICE_TURN_OFF,
                    {"entity_id": boiler},
                    context=context,
                )
        except (HomeAssistantError, ValueError) as err:
            _LOGGER.warning("Could not switch the heat source %s: %s", boiler, err)
            return False
        return True

    def _note_demand_gap(
        self,
        starters: dict[str, Room],
        sourced: dict[str, Room],
        demand: bool,
        frost: bool,
        held: bool,
    ) -> None:
        """How far below its target the coldest room is among those that start the
        heat source now (#118).

        The rooms are the ones the heat demand counts: those that may start the
        source and ask for heat (enough of them, on an open circuit), and those
        in frost protection. 0 when they would not start it (a room kept open or
        topped up asks for no heat); None while paused, right after a start
        (the source is left as it was) or when no such room knows its gap.
        """
        self.demand_gap = None
        self.demand_gap_room = None
        if self.paused or held:
            return
        if not demand and not frost:
            self.demand_gap = 0.0
            return

        def open_path(room: Room) -> bool:
            return room.circuit is None or self.circuit_on(room.circuit) is True

        rooms = [room for room in sourced.values() if room.frost_demand and open_path(room)]
        if demand:
            rooms += [r for r in starters.values() if r.heat_demand and open_path(r)]
        best: tuple[float, str] | None = None
        for room in rooms:
            gap = room.temperature_gap()
            if gap is not None and (best is None or gap > best[0]):
                best = (gap, room.name)
        if best is not None:
            self.demand_gap = round(max(0.0, best[0]), 2)
            self.demand_gap_room = best[1]

    def _update_keep_open(self) -> bool:
        """Choose, keep or end the room whose TRVs stay open for the heat source.

        When no room asks for heat any more, the last room that asked (the one
        furthest below its target when several stopped together) keeps its TRVs
        open, so the heat left in the source has a way through. It ends when
        another room asks for heat, when a stronger rule takes the room (window,
        manual change, pause, mode, warm outside...), or when the room itself is
        cold enough to ask for heat again. True when the room changed.
        """
        previous = self.keep_open_room
        enabled = bool(self.options.get(CONF_KEEP_LAST_OPEN)) and bool(
            self.options.get(CONF_BOILER_ENTITY)
        )
        # Only the rooms that start the heat source (a secondary room asking does
        # not start it, so it does not end the room kept open).
        sourced = [room for room in self.rooms.values() if room.starts_house_source]
        asking = [room for room in sourced if room.heat_demand and room.id != previous]
        askers = [room.id for room in asking if room.can_keep_open]
        if not enabled:
            self.keep_open_room = None
            self._last_askers = []
            return previous is not None
        held = self.rooms.get(previous) if previous else None
        if previous is not None:
            if (
                held is None
                or asking
                or not held.kept_open
                or held.keep_open_needs_heat
                or not held.can_keep_open
            ):
                self.keep_open_room = None
                self._last_askers = askers
                return True
            return False
        if asking:
            self._last_askers = askers
            return False
        # Not a room its second device heats now (its TRVs stay back).
        candidates = [
            self.rooms[rid]
            for rid in self._last_askers
            if rid in self.rooms and self.rooms[rid].can_keep_open
        ]
        self._last_askers = []
        if not candidates:
            return False

        def below(room: Room) -> float:
            gap = room.temperature_gap()
            return float("-inf") if gap is None else gap

        self.keep_open_room = max(candidates, key=below).id
        return True

    def _update_top_up(self) -> bool:
        """Choose the rooms topped up while the heat source runs (True when it changed).

        A room with the option on, a little below its target (inside its
        hysteresis, so it does not ask for heat yet), heats up to its target
        while the heat source runs for other rooms: it would ask soon and start
        it again. It asks for no heat meanwhile, so the heat source stops when
        the rooms that asked are warm, and the room is no longer topped up.
        """
        previous = self.top_up_rooms
        _, running = self.heat_source_state()
        if running is not True:
            self.top_up_rooms = set()
        else:
            self.top_up_rooms = {
                room.id for room in self.rooms.values() if room.top_up_wanted(room.id in previous)
            }
        return self.top_up_rooms != previous

    def _check_source_available(self, now: datetime) -> None:
        """Alert when a heat source has been unavailable for the configured time.

        With two heat sources the other one heats meanwhile (a warning); with
        one, or both unavailable, no heating at all (important).
        """
        entities = self.source_entities
        for entity_id in list(self._source_unavailable_since):
            if entity_id not in entities or valid(self.hass.states.get(entity_id)):
                del self._source_unavailable_since[entity_id]
                self.clear_alert(f"unavailable_{entity_id}")
        limit = timedelta(minutes=self.alert_unavailable_minutes)
        minutes = round(limit.total_seconds() / 60)
        for entity_id in entities:
            if valid(self.hass.states.get(entity_id)):
                continue
            since = self._source_unavailable_since.setdefault(entity_id, now)
            if now - since < limit:
                continue
            others = [e for e in entities if e != entity_id and valid(self.hass.states.get(e))]
            if others:
                self.notify(
                    f"unavailable_{entity_id}",
                    f"The heat source {entity_id} has been unavailable for more than "
                    f"{minutes} minutes: {others[0]} heats meanwhile.",
                    code="source_unavailable_other",
                    params={"entity": entity_id, "other": others[0], "minutes": minutes},
                )
            else:
                self.notify(
                    f"unavailable_{entity_id}",
                    f"The heat source {entity_id} has been unavailable for more than "
                    f"{minutes} minutes: the rooms cannot be heated, "
                    "not even for frost protection.",
                    code="source_unavailable",
                    params={"entity": entity_id, "minutes": minutes},
                )

    def _check_circuits_available(self, now: datetime) -> None:
        """Alert when a circuit relay has been unavailable for the configured time.

        The rooms of its circuit get no heat (the heat source is not started for
        them), and with Rooms needed the heat source may not start for the
        others either: the relay is to be repaired, or the circuits changed.
        """
        circuits = set(self.circuits)
        for entity_id in list(self._circuit_unavailable_since):
            if entity_id not in circuits or self.circuit_on(entity_id) is not None:
                del self._circuit_unavailable_since[entity_id]
                self.clear_alert(f"circuit_unavailable_{entity_id}")
        limit = timedelta(minutes=self.alert_unavailable_minutes)
        for entity_id in sorted(circuits):
            if self.circuit_on(entity_id) is not None:
                continue
            since = self._circuit_unavailable_since.setdefault(entity_id, now)
            if now - since >= limit:
                self.notify(
                    f"circuit_unavailable_{entity_id}",
                    f"The circuit relay {entity_id} has been unavailable for more than "
                    f"{limit.total_seconds() / 60:.0f} minutes: the rooms of its circuit "
                    "get no heat.",
                    code="circuit_unavailable",
                    params={"entity": entity_id, "minutes": round(limit.total_seconds() / 60)},
                )

    def _check_weather_alerts(self, now: datetime) -> None:
        """Weather functions without an outdoor temperature, and an unavailable outdoor source."""
        opts = self.options
        unused: list[str] = []
        if not self.outdoor_configured:
            if opts[CONF_CUTOFF_ENABLED]:
                unused.append("cutoff")
            if opts[CONF_SEASON_MODE] == SEASON_AUTO:
                unused.append("season_auto")
            if opts[CONF_COMP_ENABLED]:
                unused.append("compensation")
            if opts.get(CONF_WINDOW_IGNORE_ABOVE) not in (None, ""):
                unused.append("window_ignore")
        if opts[CONF_FORECAST_ENABLED] and not (
            opts.get(CONF_WEATHER) and opts[CONF_CUTOFF_ENABLED]
        ):
            unused.append("forecast")
        if unused:
            self.notify(
                "weather_without_source",
                "Weather options are on but cannot work: "
                f"{', '.join(unused)} (they need an outdoor temperature sensor or a weather "
                "entity; the forecast needs a weather entity and the cutoff).",
                code="weather_without_source",
                params={"features": unused},
            )
        else:
            self.clear_alert("weather_without_source")
        # No configured source gives an outdoor temperature (the sensor, else the
        # temperature of the weather entity) for too long.
        sources = [s for s in (opts.get(CONF_OUTDOOR_SENSOR), opts.get(CONF_WEATHER)) if s]
        if not sources or self.outdoor_temperature() is not None:
            if self._outdoor_unavailable_since is not None:
                self._outdoor_unavailable_since = None
                self.clear_alert("unavailable_outdoor")
            return
        if self._outdoor_unavailable_since is None:
            self._outdoor_unavailable_since = now
        limit = timedelta(minutes=self.alert_unavailable_minutes)
        if now - self._outdoor_unavailable_since >= limit:
            names = ", ".join(sources)
            self.notify(
                "unavailable_outdoor",
                f"No outdoor temperature from {names} for more than "
                f"{limit.total_seconds() / 60:.0f} minutes: the cutoff, the automatic season, "
                "the compensation and the optimal stop cannot use it.",
                code="outdoor_unavailable",
                params={
                    "entity": sources[0],
                    "entities": sources,
                    "minutes": round(limit.total_seconds() / 60),
                },
            )

    def _source_boost(self, state: State) -> tuple[float, float] | None:
        """(start, stop) temperatures of a boosted thermostat source, in its unit.

        Only for a climate heat source with a target temperature and the boost
        on: the maximum of the house (not above the maximum of the device) and
        the frost protection of the house (not below its minimum), on its step.
        None: switched by its mode (no boost, no temperature, not a thermostat).
        """
        # The default is never used (the options have every key): not mutated.
        boost = self.options.get(CONF_BOILER_BOOST, True)  # pragma: no mutate
        if state.domain != "climate" or not boost:
            self.clear_alert(f"source_mode_{state.entity_id}")
            return None
        attrs = state.attributes
        features = attrs.get("supported_features")
        if features is not None:
            if not int(features) & ClimateEntityFeature.TARGET_TEMPERATURE:
                return None
        elif "temperature" not in attrs:
            return None
        unit = system_unit(self.hass)
        start = float(from_celsius(float(self.options[CONF_MAX_TEMP]), unit))
        idle = self.options.get(CONF_BOILER_IDLE_TEMP)
        idle = float(self.options[CONF_FROST_TEMP]) if idle in (None, "") else float(idle)
        stop = float(from_celsius(idle, unit))
        step = float_attr(state, "target_temp_step") or (1.0 if unit == FAHRENHEIT else 0.5)
        start = math.floor(start / step + 1e-9) * step
        stop = math.ceil(stop / step - 1e-9) * step
        high = float_attr(state, "max_temp")
        low = float_attr(state, "min_temp")
        if high is not None:
            start = min(start, high)
        if low is not None:
            stop = max(stop, low)
        key = f"source_mode_{state.entity_id}"
        if (low is not None and start < low - 1e-9) or start <= stop + 1e-9:
            # Its range is that of the water (e.g. 30-80 °C), above the maximum of
            # the house: by its temperature it would never start (or Home Assistant
            # would refuse it), so it is switched by its mode, and told once.
            span = "–".join("?" if v is None else f"{v:g}" for v in (low, high)) + f" {unit}"
            self.notify(
                key,
                f"The heat source {state.entity_id} cannot be started by its temperature "
                f"(its range is {span}): it is started and stopped by its mode.",
                code="source_by_mode",
                params={"entity": state.entity_id, "range": span},
            )
            return None
        self.clear_alert(key)
        return round(start, 2), round(min(stop, start), 2)

    @staticmethod
    def _source_is_on(state: State, boost: tuple[float, float] | None) -> bool:
        """The heat source is started (boosted: in a heat mode at the start temperature)."""
        if boost is None:
            return state.state not in ("off",)
        target = float_attr(state, "temperature")
        return state.state != "off" and target is not None and target >= boost[0] - 0.05

    @staticmethod
    def _source_settled(state: State, boost: tuple[float, float], want: bool) -> bool:
        """A boosted source holds what it should: on at the start, else at the stop temperature.

        A stopped one switched off by hand or still at another temperature is
        taken to the frost protection, so it does not heat by its own sensor.
        """
        if want:
            return True
        target = float_attr(state, "temperature")
        return state.state != "off" and target is not None and abs(target - boost[1]) < 0.05

    def _note_source(self, now: datetime, source_on: bool | None) -> None:
        """Since when the heat source in use runs or stands (for the details of a room)."""
        entity_id = self.source_entity
        seen = (entity_id, source_on) if entity_id else None
        if seen == self._source_seen:
            return
        first = self._source_seen is None or self._source_seen[0] != entity_id
        self._source_seen = seen
        self.source_since = now
        if first and entity_id and source_on is not None:
            # Seen for the first time (a start): since its last change, when its
            # state tells it (a thermostat that tells it by its action does not).
            state = self.hass.states.get(entity_id)
            if state is not None and "hvac_action" not in state.attributes:
                self.source_since = state.last_changed
            else:
                self.source_since = None

    def source_details(self) -> dict[str, Any] | None:
        """The heat source in use: running or not, since when, what it waits for."""
        entity_id = self.source_entity
        if not entity_id:
            return None
        _configured, running = self.heat_source_state()
        return {
            "entity_id": entity_id,
            "on": running,
            "since": iso(self.source_since),
            "waiting": self.source_waiting,
            "until": iso(self._source_wait_until) if self.source_waiting else None,
        }

    def unmanaged_mode(self, entity_id: str) -> str | None:
        """The mode a thermostat was set to by hand that SHC does not run, or None.

        One that cooled in auto or heat_cool counts until it leaves that mode or
        heats: at its temperature it only idles, and is still cooling the room.
        """
        if not entity_id.startswith("climate."):
            return None  # a relay as the heat source has no modes
        state = self.hass.states.get(entity_id)
        if state is None or not valid(state):
            return None
        mode = unmanaged_mode(state)
        if state.state not in ("auto", "heat_cool"):
            self._cooled_in.pop(entity_id, None)
            return mode
        if mode is not None:
            self._cooled_in[entity_id] = (state.state, mode)
            return mode
        known = self._cooled_in.get(entity_id)
        if known is None:
            return None
        if known[0] != state.state or state.attributes.get("hvac_action") in (
            "heating",
            "preheating",
            "defrosting",
        ):
            del self._cooled_in[entity_id]
            return None
        return known[1]

    def heat_source_state(self) -> tuple[bool, bool | None]:
        """(configured, running) of the heat source of the house in use.

        ``running`` is None while the entity is unavailable or unknown.
        """
        entity_id = self.source_entity
        if not entity_id:
            return False, None
        state = self.hass.states.get(entity_id)
        if not valid(state):
            return True, None
        if self.unmanaged_mode(entity_id) is not None:
            return True, False  # it cools (dries, blows): no heat from it
        if entity_id.startswith("climate.") and "hvac_action" in state.attributes:  # type: ignore[union-attr]
            # A thermostat in heat mode may be idle: it runs only while heating.
            return True, state.attributes["hvac_action"] == "heating"  # type: ignore[union-attr]
        # A boosted thermostat stays in its heat mode: it runs at the start temperature.
        return True, self._source_is_on(state, self._source_boost(state))  # type: ignore[arg-type]
