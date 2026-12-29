"""Room controller: decides and commands one heating zone."""

from __future__ import annotations

import dataclasses
import logging
from collections import deque
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.components.climate import HVACAction, HVACMode
from homeassistant.config_entries import ConfigSubentry
from homeassistant.const import (
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import Event, EventStateChangedData, State, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import (
    area_registry as ar,
)
from homeassistant.helpers import (
    entity_registry as er,
)
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.util import dt as dt_util

from .const import (
    COMMAND_HVAC,
    COMMAND_PRESET,
    COMMAND_TEMPERATURE,
    CONF_AREA,
    CONF_CALENDAR,
    CONF_CLIMATES,
    CONF_COMMAND_MODE,
    CONF_FROST_TEMP,
    CONF_HELPER_OFF_PRESET,
    CONF_HELPER_ON_PRESET,
    CONF_LEVELS,
    CONF_LINKED_WINDOW_SENSORS,
    CONF_MAX_TEMP,
    CONF_NEARBY_LIMIT,
    CONF_NEARBY_MODE,
    CONF_NEARBY_TEMP,
    CONF_OCCUPANCY_MODE,
    CONF_OCCUPANCY_SENSORS,
    CONF_OCCUPIED_LEVEL,
    CONF_OPTIMAL_START,
    CONF_OPTIMAL_START_MAX,
    CONF_OPTIMAL_STOP,
    CONF_OPTIMAL_STOP_MINUTES,
    CONF_OTHER_HEAT,
    CONF_PRESET_MAP,
    CONF_PRESET_NAMES,
    CONF_PROFILE_DAYS,
    CONF_ROOM_PICTURE,
    CONF_ROOM_PICTURE_MEDIA,
    CONF_ROOM_USERS,
    CONF_SCHEDULE,
    CONF_SCHEDULE_HELPER,
    CONF_SCHEDULE_SOURCE,
    CONF_SOURCE,
    CONF_SWITCHES,
    CONF_TEMP_AGGREGATION,
    CONF_TEMP_SENSORS,
    CONF_TRV_BOOST,
    CONF_WINDOW_ACTION,
    CONF_WINDOW_CLOSE_DELAY,
    CONF_WINDOW_DROP_DEGREES,
    CONF_WINDOW_DROP_DETECT,
    CONF_WINDOW_DROP_MINUTES,
    CONF_WINDOW_OPEN_DELAY,
    CONF_WINDOW_SENSORS,
    DEFAULT_LEVEL_TEMPS,
    DEFAULT_SCHEDULE,
    GT_DOMAIN,
    GT_PRESET_KEYS,
    MAX_DECISION_LOG,
    MODE_AUTO,
    MODE_AWAY,
    MODE_VACATION,
    OCCUPANCY_RAISE,
    PRESET_AWAY,
    PRESET_ECO,
    PRESET_FROST,
    PRESETS,
    ROOM_DEFAULTS,
    ROOM_PICTURE_MEDIA,
    ROOM_PICTURES,
    RULE_MAX,
    RULE_OPTIMAL_START,
    RULE_OPTIMAL_STOP,
    RULE_SCHEDULE,
    RULE_STARTING,
    SCHEDULE_HELPER,
    SECOND_INSTEAD,
    SOURCE_CLIMATE,
    SOURCE_GT,
    SOURCE_SWITCH,
)
from .device_echo import DeviceLimits, SentValues
from .device_trust import Verdict
from .engine import (
    Decision,
    RoomInputs,
    Target,
    decide,
    optimal_schedule,
    optimal_stop_state,
)
from .learning import Approach, ThermalLearner
from .offset_check import OffsetCheck
from .preheat import PreheatTracker
from .presence import PresenceDebouncer
from .room_alerts import RoomAlerts
from .room_common import (
    DEVICE_LIMIT_KEEP,
    SENT_RECENT,
    SENT_STABLE,
)
from .room_devices import RoomDevices
from .room_heating import RoomHeating
from .room_optimal import RoomOptimal
from .room_override import RoomOverride
from .room_presence import RoomPresence
from .room_schedule import RoomSchedule
from .room_second import RoomSecond
from .room_status import RoomStatus
from .schedule import (
    Schedule,
    ScheduleError,
    ScheduleState,
    Slot,
    overlap,
    parse_schedule,
)
from .trend import TemperatureTrend
from .util import (
    aggregate,
    as_list,
    climate_temp,
    finite,
    from_iso,
    iso,
    system_unit,
    temp_state,
    to_celsius,
    valid,
)
from .window import TemperatureDrop, WindowSensors, WindowState

if TYPE_CHECKING:
    from .house import House

_LOGGER = logging.getLogger(__name__)


class Room(
    RoomDevices,
    RoomOverride,
    RoomOptimal,
    RoomAlerts,
    RoomStatus,
    RoomPresence,
    RoomSchedule,
    RoomHeating,
    RoomSecond,
):
    """Controller for one room (config subentry)."""

    def __init__(self, house: House, subentry: ConfigSubentry, stored: dict[str, Any]) -> None:
        """Initialize."""
        self.house = house
        self.hass = house.hass
        self.id = subentry.subentry_id
        self.name = subentry.title
        self.unique_id = subentry.unique_id
        self.config: dict[str, Any] = {**ROOM_DEFAULTS, **subentry.data}
        self.source: str = self.config[CONF_SOURCE]
        self.climates = as_list(self.config.get(CONF_CLIMATES))
        self.switches = as_list(self.config.get(CONF_SWITCHES))
        self.command_mode: str = (
            COMMAND_PRESET if self.source == SOURCE_GT else self.config[CONF_COMMAND_MODE]
        )
        # TRV boost: the heat demand comes from the room sensor (hysteresis) and
        # the TRVs get the boost temperature while it lasts, the target otherwise.
        self.boost = (
            self.source == SOURCE_CLIMATE
            and self.command_mode == COMMAND_TEMPERATURE
            and bool(self.config.get(CONF_TRV_BOOST, False))
        )
        self._boost_demand = False  # the room asks for heat (boost rooms)
        self._boosted = False  # the TRVs hold the boost temperature we sent
        # The child lock undid a manual change: the next evaluation sends anyway.
        self._force_apply = False
        self._boost_base: float | None = None  # the target under the boost (°C)

        # Custom level names (when not using Generic Thermostat).
        names = dict(self.config.get(CONF_PRESET_NAMES) or {})
        self.preset_names: dict[str, str] = {
            p: (str(names.get(p)).strip() or p) if names.get(p) else p for p in PRESETS
        }
        # Climate devices commanded with presets: which device preset each level uses.
        # Levels without a device preset are reached with a temperature.
        self.preset_map: dict[str, str] | None = None
        self._legacy_map = False
        if self.source == SOURCE_CLIMATE and self.command_mode == COMMAND_PRESET:
            raw = self.config.get(CONF_PRESET_MAP)
            if raw is None:
                # No preset map saved: the level name (or the role) is the device preset.
                self._legacy_map = True
                raw = dict(self.preset_names)
            self.preset_map = {
                p: str(v).strip()
                for p, v in dict(raw).items()
                if p in PRESETS and v and str(v).strip()
            }
            if not self._legacy_map:
                self.preset_names = {p: self.preset_map.get(p, p) for p in PRESETS}
        self.aliases: dict[str, str] = {p: p for p in PRESETS}
        for role, name in self.preset_names.items():
            # A name that is the key of another level (e.g. Eco named "home", or a
            # device preset "comfort" used for home) never takes that key over:
            # the schedule keeps the keys, so it would read the wrong level.
            if name.lower() in PRESETS or name.lower() == PRESET_FROST:
                continue
            self.aliases[name.lower()] = role

        # Schedule
        self.schedule_error: str | None = None
        self.schedule = self._build_schedule(self.config.get(CONF_SCHEDULE) or DEFAULT_SCHEDULE)
        self.schedule_state: ScheduleState | None = None

        # Persisted state
        self.levels: dict[str, float] = {
            p: float(stored.get("levels", {}).get(p, DEFAULT_LEVEL_TEMPS[p])) for p in PRESETS
        }
        configured = self.config.get(CONF_LEVELS) or None
        if configured and configured != stored.get("levels_config"):
            # New temperatures chosen in the room settings win over older edits.
            for preset, value in configured.items():
                if preset in PRESETS and value is not None:
                    self.levels[preset] = float(value)
        self.levels_config: dict[str, float] | None = configured
        nearby_config = self.config.get(CONF_NEARBY_TEMP)
        self.nearby_temp: float = float(stored.get("nearby_temp", nearby_config or 17.0))
        if (
            "nearby_config" in stored
            and nearby_config is not None
            and nearby_config != stored["nearby_config"]
        ):
            # A new temperature chosen in the room settings wins over an older edit
            # from the card, like the levels. State saved before 2.7.3 has no
            # "nearby_config": what the card set is kept.
            self.nearby_temp = float(nearby_config)
        self.nearby_config: float | None = nearby_config
        self.override: dict[str, Any] | None = stored.get("override")
        if self.override is not None:
            self.override["until"] = from_iso(self.override.get("until"))
            self.override["since"] = from_iso(self.override.get("since"))
        self.child_lock = bool(stored.get("child_lock", False))
        # The thermal model of the room (heating, heat loss and inertia).
        self.learner = ThermalLearner.from_dict(stored.get("thermal"))
        # Devices that regulate by themselves: only the heating on the way to the
        # target is learned from. A model learned before from all of it stays in
        # use while the next one learns beside it, until that one is ready.
        self._approach = Approach()
        self.learned_on_approach = bool(stored.get("thermal_approach", False))
        waiting = stored.get("thermal_next")
        self.learner_next = ThermalLearner.from_dict(waiting) if waiting else None
        self.runtime_s = float(stored.get("runtime_s", 0.0))
        self.observed_temps: dict[str, float] = {
            str(k): float(v) for k, v in (stored.get("observed_temps") or {}).items()
        }
        self.decisions: deque[dict[str, Any]] = deque(
            stored.get("decisions", []), maxlen=MAX_DECISION_LOG
        )
        # The last state of each thermostat the room handled.
        self.seen_states: dict[str, State | None] = {}
        # How the optimal starts ended (as many as the decisions are kept).
        self.preheats = PreheatTracker(stored.get("preheats"), MAX_DECISION_LOG)
        self.last_exercise: str | None = stored.get("last_exercise")
        # The profile chosen last from its select (shown while it is on).
        self.chosen_profile: str | None = stored.get("chosen_profile")
        # The presence of the people the room is used by (room option *Used by*),
        # with the arrival and departure delays of the house.
        self.users_presence = PresenceDebouncer.from_dict(stored.get("users_presence"))
        self._users_due: datetime | None = None
        # The schedule moved on to its next level early (the card's *Next now*):
        # the change skipped ("until") and its level, until that change comes.
        advance = stored.get("advance") or {}
        until = from_iso(advance.get("until"))
        self.advance: dict[str, Any] | None = (
            {
                "until": until,
                "preset": advance.get("preset"),
                "since": from_iso(advance.get("since")),
            }
            if until is not None and advance.get("preset")
            else None
        )

        # Runtime state
        self.decision: Decision | None = None
        self.current_temp: float | None = None
        self.target_temperature: float | None = None
        # The target of the room's own devices: the room's, or what they step
        # back to while a second device heats instead of them.
        self.primary_target_temperature: float | None = None
        self.heat_demand = False
        # Since when the room asks for heat and heats, or stopped (None: not
        # since this start of the integration).
        self.demand_since: datetime | None = None
        self.heating_since: datetime | None = None
        # The room temperature when it began to heat (None: not heating, or not known then).
        self.heating_from: float | None = None
        # The heat source runs for this room (see _update_demand); the learning
        # and the heating time count only then.
        self.heating = False
        self.source_unknown = False
        self.next_wakeup: datetime | None = None
        # The window state after the delays, and a quick drop of the temperature.
        self.window = WindowState()
        self.window_sensors = WindowSensors()
        # Another device the person uses heats the room (its entity id), and the
        # last state known of each (kept while one is unknown or unavailable).
        self.other_heat: str | None = None
        self._other_heat_known: dict[str, bool] = {}
        # Every thermostat of the room set by hand to cool (or dry, fan only):
        # the first one and its mode; SHC leaves the room alone meanwhile.
        self.device_mode: tuple[str, str] | None = None
        self.temp_drop = TemperatureDrop()
        # What the thermostats held before the window took the room, and until
        # when a device may still report those values as its own: a sleepy TRV
        # woken by the commands after the window restores its old target.
        self._window_before: dict[str, dict[str, Any]] = {}
        self._window_before_until: datetime | None = None
        # Warming or cooling now (the arrow of the card).
        self.trend = TemperatureTrend()
        self._window_timer: Callable[[], None] | None = None
        # The last time someone was seen, kept over a restart (#46): an empty room
        # stays empty, instead of counting from the start again.
        self._last_occupied: datetime | None = from_iso(stored.get("last_occupied"))
        self._last_occupied_saved = self._last_occupied
        # Restored and nobody seen since the start: a presence then counts at once
        # (a sensor that was unavailable while the house started is no return).
        self._occupancy_restored = self._last_occupied is not None
        # Since when someone is present in a room that is in eco for no occupancy.
        self._present_since: datetime | None = None
        self._occupancy_wakeup: datetime | None = None
        # Raise when occupied: since when someone is present without a break (not
        # raised yet), the last moment someone was seen, and whether the room is
        # raised. Not kept over a restart: the room waits for a presence again.
        self._raise_present_since: datetime | None = None
        self._raise_last_seen: datetime | None = None
        self._raise_ended: datetime | None = None  # when the presence ended (None: not yet)
        self._raised = False
        # The house at the last evaluation for the occupancy: gone (far, nearby,
        # Away, Vacation), returning (on the way home, vacation preheating) or
        # home; None until known after a start (#52).
        self._house_away: str | None = None
        # The level of the schedule at the last look (a warmer one starting restarts
        # the occupancy count).
        self._schedule_level: str | None = None
        self._started_at = dt_util.utcnow()
        self._exercise_until: datetime | None = None
        self._relay_on: bool | None = None
        # An on / off TRV turned on only to be kept open for the heat source.
        self._relay_held = False
        # Just topped up (the heat source stopped before the target): a TRV
        # still heating inside the hysteresis does not ask for heat (it would
        # start the boiler again at once), until the room leaves the band.
        self._top_up_settle = False
        # The relays (or on / off thermostats) SHC turned on, until seen off: one taken
        # out of the room meanwhile is turned off (house_release). Kept over a restart.
        self.relays_on: set[str] = set(stored.get("relays_on") or []) & set(self.on_off_devices)
        # Kept over a restart: the minimum on / off time of the relay holds.
        self._relay_changed: datetime | None = from_iso(stored.get("relay_changed"))
        self._heating_since: datetime | None = None
        self._unsubs: list[Callable[[], None]] = []
        self._verify_unsub: Callable[[], None] | None = None
        self._stopped = False
        self._verify_attempts = 0
        # Thermostats that did not accept the target sent twice (the not accepted
        # alert), with that target: their "heating" is not trusted for the demand
        # until they hold a target again (#104).
        self.not_accepted: dict[str, Target] = {}
        # Of those, the ones that were off when marked: turned off later (by hand),
        # one is off, not a thermostat that refuses the target.
        self.not_accepted_off: set[str] = set()
        # What the room made of each thermostat at the last evaluation (device_trust).
        self.device_verdicts: dict[str, Verdict] = {}
        # Since when each thermostat says heating against its own reading (alert).
        self._ignored_since: dict[str, datetime] = {}
        self._unavailable_since: dict[str, datetime] = {}
        # Temperature sensors told as silent (no report for long).
        self._silent: set[str] = set()
        # Heating without effect: the readings of the heating watched now (time,
        # temperature, the model then), and the temperature when it was told.
        self._no_effect_run: list[dict[str, Any]] = []
        # When the learned inertia stopped and started the heating during it.
        self._no_effect_switches: list[dict[str, Any]] = []
        self._no_effect_told: float | None = None
        # Mold risk: since when the wall surface is humid enough, and its humidity now.
        self._mold_since: datetime | None = None
        self.humidity: float | None = None
        self.surface_humidity: float | None = None
        self._calibration_written: dict[str, datetime] = {}
        # Whether each TRV takes its offset into account (offset calibration). Only
        # the corrections without effect are kept over a restart, not what came of them.
        self.offset_checks: dict[str, OffsetCheck] = {
            str(eid): OffsetCheck(kept) for eid, kept in (stored.get("offset_checks") or {}).items()
        }
        self.sensor_failed = False
        self.external_failed = False
        self.signature: tuple | None = None
        # The schedule change an optimal start / stop already began for.
        self._optimal_for: datetime | None = None
        self._optimal_rule: str | None = None
        # The change whose optimal stop was cancelled (the room got too cold).
        self._stop_cancelled_for: datetime | None = None
        self.stop_cancelled = False
        # Optimal start / stop expected for the next scheduled change.
        self.next_estimate: dict[str, Any] | None = None
        # The expected start shown on the card, kept a few minutes: what it was
        # worked out from, when, and the result (see expected_start).
        self._expected_start: tuple[tuple, datetime, dict[str, Any]] | None = None
        # A relay that should switch but waits for its minimum on / off time.
        self.relay_waiting: str | None = None
        # Stopped early by the learned inertia: the temperature it still reaches (°C).
        self.inertia_stop: float | None = None
        self._inertia_peak: float | None = None
        # When the minimum on / off time of the relay ends (while it waits).
        self._relay_wait_until: datetime | None = None
        # The values sent to each device: a device that reports them later (a
        # sleepy Zigbee TRV), or reports an older one once more, is not a person.
        self.sent = SentValues(SENT_RECENT, SENT_STABLE)
        # Limits a thermostat applies on the device itself, below its entity range
        # (e.g. "Max temperature" 25 on a Tuya TRV whose entity goes to 35).
        self.limits = DeviceLimits(DEVICE_LIMIT_KEEP)
        # The minimum of a thermostat entity told to the user: {entity: its min_temp}.
        self.range_min_told: dict[str, float] = {}
        # Thermostats put from auto in heat, and when (to see if they go back by themselves).
        self.auto_left_at: dict[str, datetime] = {}
        # Thermostats sent a temperature while on their schedule preset: which, and
        # when (does it take them off their schedule?).
        self.schedule_asked: dict[str, tuple[float, datetime]] = {}
        # Thermostats that go back to auto by themselves: how often, and those left in auto.
        self.auto_returns: dict[str, int] = {}
        # Kept over a restart: it is not tried in heat again (a moment of "on").
        self.keeps_auto: set[str] = set(stored.get("keeps_auto") or [])
        # Thermostats seen reporting heating: their hvac_action is trusted for the
        # heating time (one stuck on idle is not).
        self.reports_heating: set[str] = set(stored.get("reports_heating") or [])
        # On / off thermostats that got the maximum while on (sent once per on).
        self.max_sent: set[str] = set()
        # Commanded by preset and sent a temperature since: the preset shown no
        # longer says what the device holds (some keep the preset with it).
        self.preset_stale: dict[str, float] = {
            str(k): float(v) for k, v in (stored.get("preset_stale") or {}).items()
        }
        # The temperature sent after a preset (the one known for its level), by
        # device: sent again after the preset when the command is repeated, else
        # the preset alone would take the device back to its own temperature.
        self.preset_followup: dict[str, str] = {}
        # Topped up to its target: not again until the room asks by itself
        # (and the target it was topped up to: a new target is looked at again).
        self._top_up_reached = False
        self._top_up_target: float | None = None
        # The last command to each device, until it reports a change: not sent twice.
        self.pending_command: dict[str, dict[str, tuple[str, Any, datetime]]] = {}
        # Commands to each device (a loop guard), and the pauses after too many.
        self.command_times: dict[str, list[datetime]] = {}
        # Devices whose last command failed: told once in the log, not every cycle.
        self.calls_failed: set[str] = set()
        # Commands that ended in an unexpected error of their integration: the
        # command, and when (not sent again at once).
        self.calls_crashed: dict[str, tuple[dict[str, Any], datetime]] = {}
        self.commands_paused_until: dict[str, datetime] = {}
        self.commands_paused_at: dict[str, datetime] = {}
        # A second device of the room (instead of its heating, or as a help).
        self._init_second(stored)

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def apply_schedule(self, text: str, profile_days: dict | None = None) -> None:
        """Use a new schedule (and the days of its profiles) without reloading."""
        self.config[CONF_SCHEDULE] = text
        self.config[CONF_PROFILE_DAYS] = profile_days
        self.schedule_error = None
        self.schedule = self._build_schedule(text)

    async def async_activate_profile(self, name: str) -> None:
        """Turn a profile on, as in the card: the active ones of the same days go off."""
        if name not in self.schedule.profile_names:
            raise HomeAssistantError(f"Unknown profile {name}")
        self.activate_profiles([name])

    def activate_profiles(self, names: list[str]) -> None:
        """Turn profiles on (see ``_activate_profiles``); one profile is noted as chosen.

        The profile select shows the one chosen while it stays on, also on the
        days it does not cover; several (a scenario) leave it to today's profile.
        """
        self.chosen_profile = names[0] if len(names) == 1 else None
        self.house.async_save()
        self._activate_profiles(names)

    def _activate_profiles(self, names: list[str]) -> None:
        """Turn profiles on; the active ones sharing days with them go off.

        Saved in the room like the days chosen in the card (the update listener
        applies them without a reload). The profiles must not share days among
        themselves (the scenarios check it).
        """
        days = {n: dict(item) for n, item in self.schedule.profile_days.items()}
        for name in names:
            chosen = days[name]["days"]
            for other, item in days.items():
                if other not in names and item["enabled"] and overlap(chosen, item["days"]):
                    item["enabled"] = False
            days[name]["enabled"] = True
        if days == self.schedule.profile_days:
            self.house.async_notify_listeners()
            return
        entry = self.house.entry
        subentry = entry.subentries[self.id]
        self.hass.config_entries.async_update_subentry(
            entry, subentry, data={**subentry.data, CONF_PROFILE_DAYS: days}
        )

    def _build_schedule(self, text: str) -> Schedule:
        """Parse the schedule text; the default schedule is used when it is invalid."""
        valid_names = list(PRESETS) + [n for n in self.preset_names.values() if n not in PRESETS]
        try:
            profiles = parse_schedule(text, valid_names)
        except ScheduleError as err:
            self.schedule_error = str(err)
            _LOGGER.error("Room %s: invalid schedule (%s); using the default", self.name, err)
            profiles = parse_schedule(DEFAULT_SCHEDULE, PRESETS)
        normalized = {
            name: [Slot(s.minute, self.aliases.get(s.preset.lower(), s.preset)) for s in slots]
            for name, slots in profiles.items()
        }
        days = self.config.get(CONF_PROFILE_DAYS) if not self.schedule_error else None
        return Schedule(normalized, self.house.day_boundary_minutes, days)

    @callback
    def async_start(self) -> None:
        """Start tracking the room entities."""
        cfg = self.config
        tracked = set(self.climates) | set(self.switches)
        tracked |= set(as_list(cfg.get(CONF_TEMP_SENSORS)))
        tracked |= set(as_list(cfg.get(CONF_WINDOW_SENSORS)))
        tracked |= set(as_list(cfg.get(CONF_LINKED_WINDOW_SENSORS)))
        tracked |= set(as_list(cfg.get(CONF_OTHER_HEAT)))
        tracked |= set(self.second_devices)
        tracked |= set(as_list(cfg.get(CONF_OCCUPANCY_SENSORS)))
        tracked |= set(as_list(cfg.get(CONF_ROOM_USERS)))
        if cfg.get(CONF_SCHEDULE_SOURCE) == SCHEDULE_HELPER and cfg.get(CONF_SCHEDULE_HELPER):
            tracked.add(cfg[CONF_SCHEDULE_HELPER])
        if tracked:
            self._unsubs.append(
                async_track_state_change_event(
                    self.hass, sorted(tracked), self._async_entity_changed
                )
            )
        self._update_temperature(dt_util.utcnow())
        self._update_window(dt_util.utcnow())

    @callback
    def async_stop(self) -> None:
        """Stop all listeners and timers."""
        # A command still being sent does not plan new timers afterwards.
        self._stopped = True
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        for attr in ("_window_timer", "_verify_unsub"):
            unsub = getattr(self, attr)
            if unsub:
                unsub()
                setattr(self, attr, None)

    def as_dict(self) -> dict[str, Any]:
        """Data persisted between restarts."""
        override = None
        if self.override:
            override = {
                **self.override,
                "until": iso(self.override.get("until")),
                "since": iso(self.override.get("since")),
            }
        return {
            "levels": self.levels,
            "levels_config": self.levels_config,
            "nearby_temp": self.nearby_temp,
            "nearby_config": self.nearby_config,
            "override": override,
            "child_lock": self.child_lock,
            "thermal": self.learner.as_dict(),
            "thermal_approach": self.learned_on_approach,
            "thermal_next": None if self.learner_next is None else self.learner_next.as_dict(),
            "runtime_s": round(self.runtime_s, 1),
            "observed_temps": self.observed_temps,
            "preset_stale": self.preset_stale,
            "keeps_auto": sorted(self.keeps_auto),
            "reports_heating": sorted(self.reports_heating),
            "decisions": list(self.decisions),
            "preheats": list(self.preheats.results),
            "last_exercise": self.last_exercise,
            "chosen_profile": self.chosen_profile,
            "advance": {
                "until": iso(self.advance["until"]),
                "preset": self.advance["preset"],
                "since": iso(self.advance.get("since")),
            }
            if self.advance
            else None,
            "users_presence": self.users_presence.as_dict(),
            "relay_changed": iso(self._relay_changed),
            "relays_on": sorted(self.relays_on),
            "offset_checks": {
                eid: kept
                for eid, check in self.offset_checks.items()
                if (kept := check.as_dict()) is not None
            },
            "last_occupied": iso(self._last_occupied),
            "second": self.second_as_dict(),
            "second_runtime_s": round(self.second_runtime_s, 1),
            "second_log": list(self.second_log),
        }

    # ------------------------------------------------------------------
    # Properties used by entities
    # ------------------------------------------------------------------
    @property
    def window_open(self) -> bool:
        """The window counts as open (after the delays)."""
        return self.window.open

    @window_open.setter
    def window_open(self, value: bool) -> None:
        self.window.open = value

    @property
    def is_whole_house(self) -> bool:
        """True for the zone created with the house."""
        return self.unique_id == "whole_house"

    @property
    def picture(self) -> str | None:
        """Picture chosen for the room, if any: its name, or the id of an image of the media."""
        name = self.config.get(CONF_ROOM_PICTURE)
        if name == ROOM_PICTURE_MEDIA:
            media = self.config.get(CONF_ROOM_PICTURE_MEDIA) or {}
            return media.get("media_content_id")
        return name if name in ROOM_PICTURES else None

    @property
    def area_name(self) -> str | None:
        """Name of the configured area."""
        area_id = self.config.get(CONF_AREA)
        if not area_id:
            return None
        area = ar.async_get(self.hass).async_get_area(area_id)
        return area.name if area else None

    @property
    def uses_custom_levels(self) -> bool:
        """True when the temperatures of the levels are set by this integration."""
        return self.source != SOURCE_GT

    @property
    def device_levels(self) -> list[str]:
        """Levels whose temperature is kept by the thermostat itself."""
        if self.source == SOURCE_GT:
            return list(PRESETS)
        if self.preset_map is None:
            return []
        if self._legacy_map:
            available = self.device_presets()
            return [p for p in PRESETS if self._device_preset(p, available) is not None]
        return [p for p in PRESETS if p in self.preset_map]

    @property
    def editable_levels(self) -> list[str]:
        """Levels whose temperature is set in this integration."""
        if self.source == SOURCE_GT:
            return []
        if self._legacy_map:
            # Without a saved preset map every level stays editable.
            return list(PRESETS)
        return [p for p in PRESETS if p not in self.device_levels]

    def level_of_device_preset(self, name: str | None) -> str | None:
        """Level that uses the given device preset."""
        if not name:
            return None
        if self.source == SOURCE_GT:
            return name if name in PRESETS else None
        if self.preset_map is not None:
            for preset, device in self.preset_map.items():
                if device == name:
                    return preset
            if self._legacy_map and name in PRESETS:
                return name
        return None

    @property
    def supports_valve_exercise(self) -> bool:
        """Valve exercise only makes sense for climate devices (TRVs)."""
        return self.source == SOURCE_CLIMATE and self.command_mode != COMMAND_HVAC

    @property
    def rule(self) -> str:
        """The current decision rule."""
        return self.decision.rule if self.decision else RULE_STARTING

    @property
    def override_active(self) -> bool:
        """Return True if a manual override is active."""
        return self.override is not None

    def display_name(self, preset: str | None) -> str | None:
        """Return the user facing name of a level."""
        if preset is None:
            return None
        return self.preset_names.get(preset, preset)

    # ------------------------------------------------------------------
    # Temperatures of the levels
    # ------------------------------------------------------------------
    def _gt_options(self) -> dict[str, Any]:
        """Options of the Generic Thermostat config entry, if any."""
        if self.source != SOURCE_GT or not self.climates:
            return {}
        registry = er.async_get(self.hass)
        entry = registry.async_get(self.climates[0])
        if entry is None or entry.config_entry_id is None:
            return {}
        config_entry = self.hass.config_entries.async_get_entry(entry.config_entry_id)
        if config_entry is None or config_entry.domain != GT_DOMAIN:
            return {}
        return dict(config_entry.options)

    def used_levels(self) -> list[str]:
        """The levels this room can get: the ones of its schedule, plus away and eco.

        With *Raise when occupied*, the level of an occupied room counts too. Away and eco are set by the rules too (the Away mode, the vacation, people
        nearby, an empty room, sensors that fail), so they are always counted. An
        event of the house calendar can name any level: then all of them count.
        """
        if self.house.options.get(CONF_CALENDAR):
            return list(PRESETS)
        used = {PRESET_AWAY, PRESET_ECO}
        cfg = self.config
        if cfg.get(CONF_SCHEDULE_SOURCE) == SCHEDULE_HELPER and cfg.get(CONF_SCHEDULE_HELPER):
            used |= {cfg[CONF_HELPER_ON_PRESET], cfg[CONF_HELPER_OFF_PRESET]}
            # A block of the helper can name its own level (its "preset" data):
            # the one it gives now counts too.
            state = self.hass.states.get(cfg[CONF_SCHEDULE_HELPER])
            if valid(state) and state.state == STATE_ON:  # type: ignore[union-attr]
                named = state.attributes.get("preset")  # type: ignore[union-attr]
                if named:
                    used.add(self.aliases.get(str(named).lower(), cfg[CONF_HELPER_ON_PRESET]))
        else:
            used |= {slot.preset for slots in self.schedule.profiles.values() for slot in slots}
        if cfg.get(CONF_OCCUPANCY_MODE) == OCCUPANCY_RAISE and cfg.get(CONF_OCCUPIED_LEVEL):
            used.add(cfg[CONF_OCCUPIED_LEVEL])  # the level of an occupied room
        return [p for p in PRESETS if p in used]

    def level_temp(self, preset: str) -> float | None:
        """Return the temperature of a level, if known."""
        if preset == PRESET_FROST:
            return self.frost_temp()  # a day without an active profile
        if preset not in PRESETS:
            return None
        if self.source != SOURCE_GT:
            if preset in self.device_levels and preset in self.observed_temps:
                # The thermostat keeps this preset; show what it really uses.
                return self.observed_temps[preset]
            return self.levels.get(preset)
        value = self._gt_options().get(GT_PRESET_KEYS[preset])
        if (number := finite(value)) is not None:
            return float(to_celsius(number, system_unit(self.hass)))
        return self.observed_temps.get(preset)

    def device_presets(self) -> list[str]:
        """Presets supported by the first available climate entity."""
        for entity_id in self.climates:
            state = self.hass.states.get(entity_id)
            if valid(state):
                return list(state.attributes.get("preset_modes") or [])  # type: ignore[union-attr]
        return []

    def device_preset(self) -> str | None:
        """Preset currently active on the first available thermostat."""
        for entity_id in self.climates:
            state = self.hass.states.get(entity_id)
            if valid(state):
                return state.attributes.get("preset_mode")  # type: ignore[union-attr]
        return None

    def frost_temp(self) -> float:
        """Frost protection temperature."""
        if self.source == SOURCE_GT:
            for entity_id in self.climates:
                value = climate_temp(self.hass, self.hass.states.get(entity_id), "min_temp")
                if value is not None:
                    return value
            gt_min = self._gt_options().get("min_temp")
            if gt_min is not None:
                return float(to_celsius(float(gt_min), system_unit(self.hass)))
        return float(self.house.options[CONF_FROST_TEMP])

    def max_temp(self) -> float:
        """Maximum allowed temperature."""
        maximum = float(self.house.options[CONF_MAX_TEMP])
        for entity_id in self.climates:
            value = climate_temp(self.hass, self.hass.states.get(entity_id), "max_temp")
            if value is not None:
                maximum = min(maximum, value) if self.source != SOURCE_GT else maximum
        return maximum

    def device_max_temp(self) -> float | None:
        """Highest temperature the thermostats accept (valve exercise, boost).

        Their entity range, or the lower maximum a device showed it applies.
        """
        values = [
            v
            for entity_id in self.climates
            if (v := climate_temp(self.hass, self.hass.states.get(entity_id), "max_temp"))
            is not None
        ]
        learned = self._learned_max()
        if learned is not None:
            values.append(learned)
        return min(values) if values else None

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def _device_changed(self, entity_id: str, new: State | None, old: State | None = None) -> None:
        """A device changed, not by the integration: a manual change, except in a pause.

        In a pause something else controls the heating (a heat pump making hot
        water, an automation, a person by hand): what it leaves on the devices
        is no choice for after the pause. Its values are not ours any more, so
        the decision is sent again when the pause ends.
        """
        if self.house.paused:
            self.sent.forget(entity_id)
            return
        self._handle_manual_change(entity_id, new, old)

    @callback
    def _async_entity_changed(self, event: Event[EventStateChangedData]) -> None:
        """A room entity changed: detect manual changes and evaluate again."""
        entity_id = event.data["entity_id"]
        old: State | None = event.data["old_state"]
        new: State | None = event.data["new_state"]
        now = dt_util.utcnow()
        self._log_report(event)
        self._note_on_by_us(entity_id, new, event.context)
        if entity_id in self.switches:
            # The state sent to it reported: no longer waited for.
            self._note_report(entity_id, old, new)
        if entity_id in self.climates:
            # What the room has seen of it (a command in flight reads this, not
            # a change of a person not handled yet).
            self.seen_states[entity_id] = new
            self._note_report(entity_id, old, new)
            taken = self._took_off_schedule(entity_id, old, new, event.context)
            self._note_schedule_left(entity_id, new)
            cools = self.house.unmanaged_mode(entity_id) is not None
            if not cools:
                self._remember_preset_temp(new)
            if cools:
                # Set by hand to cool (dry, fan only): its temperature is no
                # heating target, for this room or the others; left alone.
                self.sent.forget(entity_id)
                self.pending_command.pop(entity_id, None)
            elif self._check_device_limit(entity_id, old, new):
                pass  # its own limit, not a person
            elif self._check_auto_return(entity_id, old, new, event.context):
                pass  # back in auto by itself after heat, not a person
            elif taken:
                self.sent.confirm(entity_id, new, now)  # off its schedule by our temperature
            elif self._is_manual_change(event, old, new):
                self._device_changed(entity_id, new, old)
                self.max_sent.discard(entity_id)
            else:
                self.sent.confirm(entity_id, new, now)
            if self.command_mode == COMMAND_HVAC:
                # On / off: the heating time follows the thermostat at once.
                self._update_heating()
        elif entity_id in self.switches:
            if (
                old is not None
                and new is not None
                and valid(old)
                and valid(new)
                and old.state != new.state
                and not self.house.is_own_context(event.context)
                and not self.sent.is_echo(entity_id, old, new, now)
            ):
                self._device_changed(entity_id, new, old)
                self.max_sent.discard(entity_id)
        if entity_id in self.second_devices:
            self._second_changed(entity_id, old, new, event.context)
        if entity_id in as_list(self.config.get(CONF_TEMP_SENSORS)) or entity_id in self.climates:
            self._update_temperature(now)
        self._update_window(now)
        self.house.async_request_evaluate()

    def reset_learning(self) -> None:
        """Forget the learned thermal model (it is learned again from now)."""
        self.learner.reset()
        self.learner_next = None
        self.house.async_save()

    # ------------------------------------------------------------------
    # Inputs
    # ------------------------------------------------------------------
    def _update_temperature(self, now: datetime) -> None:
        """Room temperature from the sensors, else from the thermostats."""
        sensors = as_list(self.config.get(CONF_TEMP_SENSORS))
        values = []
        reporting = []
        for entity_id in sensors:
            # A sensor told silent (no report for long) holds an old value: it is
            # left out until it reports again, like an unavailable one.
            if self._left_out(entity_id, now):
                continue
            value = temp_state(self.hass, entity_id, self.house.unit)
            if value is not None:
                values.append(value)
                reporting.append(entity_id)
        external = aggregate(values, self.config[CONF_TEMP_AGGREGATION])
        self.external_failed = bool(sensors) and external is None
        device = None
        device_reporting = []
        device_values = []
        for eid in self.climates:
            v = climate_temp(self.hass, self.hass.states.get(eid), "current_temperature")
            if v is not None:
                device_values.append(v)
                device_reporting.append(eid)
        if device_values:
            device = round(sum(device_values) / len(device_values), 2)
        self.current_temp = external if external is not None else device
        # Without any temperature a relay cannot be regulated.
        needs_temp = self.source == SOURCE_SWITCH or self.command_mode == COMMAND_HVAC or self.boost
        self.sensor_failed = self.current_temp is None and (bool(sensors) or needs_temp)
        # A quick drop of the temperature counts as an open window (a change of
        # the sensors that give it is not a drop).
        sources = tuple(reporting) if external is not None else ("device", *device_reporting)
        self.temp_drop.update(
            now,
            sources,
            self.current_temp,
            enabled=bool(self.config[CONF_WINDOW_DROP_DETECT]),
            minutes=float(self.config[CONF_WINDOW_DROP_MINUTES]),
            degrees=float(self.config[CONF_WINDOW_DROP_DEGREES]),
        )
        self.trend.update(now, sources, self.current_temp)

    def external_temperature(self) -> float | None:
        """Aggregated external sensors only."""
        values = [
            v
            for entity_id in as_list(self.config.get(CONF_TEMP_SENSORS))
            if not self._left_out(entity_id, dt_util.utcnow())
            and (v := temp_state(self.hass, entity_id, self.house.unit)) is not None
        ]
        return aggregate(values, self.config[CONF_TEMP_AGGREGATION])

    @property
    def managed_climates(self) -> list[str]:
        """The thermostats SHC commands now: not one set by hand to cool."""
        return [e for e in self.climates if self.house.unmanaged_mode(e) is None]

    def _device_mode_now(self) -> tuple[str, str] | None:
        """The first thermostat and its mode, when every thermostat of the room
        that reports a state is in a mode SHC does not run (cool, dry, fan only).

        One still heating (a TRV next to a split set to cool) keeps the room
        SHC's: the split is still left alone, by ``_send``. Unknown or
        unavailable ones do not count.
        """
        found: tuple[str, str] | None = None
        for entity_id in self.climates:
            state = self.hass.states.get(entity_id)
            if not valid(state):
                continue
            mode = self.house.unmanaged_mode(entity_id)
            if mode is None:
                return None
            if found is None:
                found = (entity_id, mode)
        return found

    def _other_heat_now(self) -> str | None:
        """The other device that heats the room now (the first one), or None.

        In heat mode it counts, also when it reached its temperature and idles or
        defrosts: it keeps the room. In heat_cool or auto only while hvac_action
        says it heats (it may cool, and without hvac_action it cannot be told).
        An unknown or unavailable state keeps the last one known, as the presence
        does; nothing known (e.g. after a restart) counts as not heating.
        """
        found = None
        for entity_id in as_list(self.config.get(CONF_OTHER_HEAT)):
            st = self.hass.states.get(entity_id)
            if st is None or st.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
                heats = self._other_heat_known.get(entity_id, False)
            else:
                heats = st.state == HVACMode.HEAT or (
                    st.state in (HVACMode.HEAT_COOL, HVACMode.AUTO)
                    and st.attributes.get("hvac_action")
                    in (HVACAction.HEATING, HVACAction.PREHEATING, HVACAction.DEFROSTING)
                )
                self._other_heat_known[entity_id] = heats
            if heats and found is None:
                found = entity_id
        # A second device turned on by a person (not SHC) heats the room too.
        return found or self._second_heats_by_hand()

    def _read_window_sensors(self, now: datetime) -> tuple[bool, datetime | None]:
        """The window and door sensors (of the room and linked): (any open, when to check again).

        One lost while open still counts for a few minutes (see WindowSensors).
        """
        readings: dict[str, bool | None] = {}
        for entity_id in as_list(self.config.get(CONF_WINDOW_SENSORS)) + as_list(
            self.config.get(CONF_LINKED_WINDOW_SENSORS)
        ):
            state = self.hass.states.get(entity_id)
            readings[entity_id] = state.state == STATE_ON if valid(state) else None  # type: ignore[union-attr]
        return self.window_sensors.update(now, readings)

    def _window_sensor_open(self) -> bool:
        """A window or door sensor of the room (or a linked one) is open right now."""
        return self._read_window_sensors(dt_util.utcnow())[0]

    def _window_raw(self, now: datetime) -> tuple[bool, datetime | None]:
        """Window state before the delays (sensors or a quick drop), when to check again."""
        # Read also while the windows are ignored, to know what each sensor said last.
        sensor_open, recheck = self._read_window_sensors(now)
        if self.house.windows_ignored:
            return False, None
        return sensor_open or self.temp_drop.active(now), recheck

    def _update_window(self, now: datetime) -> None:
        """Debounce the window state with the open / close delays."""
        raw, recheck = self._window_raw(now)
        was_open = self.window.open
        due, closed = self.window.update(
            now,
            raw,
            timedelta(seconds=float(self.config[CONF_WINDOW_OPEN_DELAY])),
            timedelta(seconds=float(self.config[CONF_WINDOW_CLOSE_DELAY])),
        )
        if self.window.open and not was_open:
            # Also when a rule above the window holds the room (pause, mode Off
            # or Summer, no season): nothing is sent then, the device keeps its
            # values and the memory ends a few minutes after the window closes.
            self._remember_before_window()
        if closed:
            self._window_closed(now)
            self.house.clear_alert(f"window_{self.id}")
        if recheck is not None:
            due = min(due, recheck) if due else recheck
        until = self.temp_drop.until
        if until is not None and now < until:
            due = min(due, until) if due else until
        if self._window_timer:
            self._window_timer()
            self._window_timer = None
        if due is not None:
            delay = max((due - now).total_seconds(), 0) + 0.5

            @callback
            def _recheck(_now: datetime) -> None:
                """Check the window again when a delay ends."""
                self._window_timer = None
                self._update_window(dt_util.utcnow())
                self.house.async_request_evaluate(0)

            if not self._stopped:
                self._window_timer = async_call_later(self.hass, delay, _recheck)

    # ------------------------------------------------------------------
    # Evaluation
    # ------------------------------------------------------------------
    async def async_evaluate(self, now: datetime) -> None:
        """Decide and apply.

        The steps, in order: read the room, follow the schedule (with the
        optimal start / stop), decide, command the devices, learn, check the
        alerts and plan the next look.
        """
        self._update_temperature(now)
        self._update_window(now)
        self._account_runtime(now)

        state = self._advanced(now, self._schedule_lookup(now))
        self.schedule_state = state
        self._note_schedule_step(now, state)
        preset, schedule_rule = self._schedule_preset(now, state)
        inputs = self._inputs(now, state, preset, schedule_rule)
        decision = decide(inputs)
        if (
            self.override is not None
            and decision.rule == RULE_MAX
            and decision.key == "max_room"
            and not self.house.paused
        ):
            # A relay / on-off room turned on by hand reached the maximum: the
            # manual change ends and the room follows its schedule again.
            self.clear_override()
            inputs = self._inputs(now, state, preset, schedule_rule)
            decision = decide(inputs)
        self._note_decision(decision)
        self._record(decision, now)
        topped = self.topped_up
        self.decision = decision
        if topped and not self.topped_up:
            self._top_up_settle = True
        # Kept open for the heat source: the target of the room stays the one
        # of its rule (the TRVs only are opened further).
        self.target_temperature = (
            decision.params.get("temperature")
            if self.opened_for_source
            else self._resolve_temperature(decision.target)
        )
        # A second device: used instead of the room's own devices (they step
        # back, as for another device heating the room), as a help, or not.
        plan = self._second_plan_for(now, decision)
        self.second_plan = plan
        primary = decision.target
        self.primary_target_temperature = self.target_temperature
        if plan.use == SECOND_INSTEAD:
            back = decide(
                dataclasses.replace(
                    inputs, other_heat=plan.devices[0], keep_open=False, top_up=False
                )
            )
            primary = back.target
            self.primary_target_temperature = self._resolve_temperature(primary)
            self.target_temperature = plan.target

        self.preheats.observe(
            now,
            decision.rule == RULE_OPTIMAL_START,
            state.next_change if state else None,
            state.next_preset if state else None,
            self.level_temp(state.next_preset) if state and state.next_preset else None,
            self.current_temp,
            state.preset if state and decision.rule == RULE_SCHEDULE else None,
            self._start_plan() if decision.rule == RULE_OPTIMAL_START else None,
        )
        force, self._force_apply = self._force_apply, False
        await self._async_apply(primary, force=force)
        await self._async_apply_second(plan)
        self._account_second(now)
        await self._async_calibrate(now)
        self._update_demand()
        self._learn(now)
        self._check_commands_calm(now)
        self._track_top_up()
        self._check_alerts(now)
        self.next_wakeup = self._next_wakeup(now, state)

    def _schedule_preset(
        self, now: datetime, state: ScheduleState | None
    ) -> tuple[str | None, str]:
        """The level the schedule (or the calendar) asks for now, and its rule.

        The optimal start / stop may take the next level early; what they work
        out is kept in ``next_estimate`` for the card and the next wakeup.
        """
        house = self.house
        preset = state.preset if state else None
        schedule_rule = "schedule"
        calendar_preset = self._calendar_preset()
        previous_estimate, self.next_estimate = self.next_estimate, None
        if calendar_preset is not None:
            preset = calendar_preset
            self._optimal_for = None
        elif state is not None:
            same = self._optimal_for is not None and self._optimal_for == state.next_change
            started = same and self._optimal_rule == RULE_OPTIMAL_START
            stop_allowed, stop_started, self.stop_cancelled = optimal_stop_state(
                same and self._optimal_rule == RULE_OPTIMAL_STOP,
                self._stop_cancelled_for is not None
                and self._stop_cancelled_for == state.next_change,
                self.current_temp,
                self.comfort_floor(state.preset),
            )
            self._stop_cancelled_for = state.next_change if self.stop_cancelled else None
            # The optimal stop needs the outdoor temperature (sensor or weather).
            outdoor_known = house.outdoor_configured and house.outdoor_now is not None
            estimate = self.optimal_estimate(now, state, outdoor_known, stop_allowed)
            start_needed = (
                estimate["needed"]
                if estimate and estimate["kind"] == RULE_OPTIMAL_START
                else self._start_needed(state.next_preset, house.outdoor_now, now)
            )
            stop_needed = (
                estimate["needed"]
                if estimate and estimate["kind"] == RULE_OPTIMAL_STOP
                else self.stop_needed(state.preset, house.outdoor_now)
            )
            preset, schedule_rule = optimal_schedule(
                now,
                state.preset,
                state.next_change,
                state.next_preset,
                self.current_temp,
                self.level_temp,
                start_needed,
                bool(self.config[CONF_OPTIMAL_START]),
                float(self.config[CONF_OPTIMAL_START_MAX]),
                bool(self.config[CONF_OPTIMAL_STOP]) and stop_allowed and outdoor_known,
                float(self.config[CONF_OPTIMAL_STOP_MINUTES]),
                started,
                stop_needed,
                stop_started,
            )
            optimal = schedule_rule in (RULE_OPTIMAL_START, RULE_OPTIMAL_STOP)
            self._optimal_for = state.next_change if optimal else None
            self._optimal_rule = schedule_rule if optimal else None
            if (
                optimal
                and previous_estimate is not None
                and previous_estimate.get("started_at") is not None
                and previous_estimate["change"] == state.next_change
                and previous_estimate["kind"] == schedule_rule
            ):
                # Running: what it started with is kept.
                estimate = previous_estimate
            elif estimate is not None:
                estimate["started_at"] = (
                    now if optimal and estimate["kind"] == schedule_rule else None
                )
            self.next_estimate = estimate
        return preset, schedule_rule

    def _inputs(
        self, now: datetime, state: ScheduleState | None, preset: str | None, schedule_rule: str
    ) -> RoomInputs:
        """What the decision needs: the house, the room and the schedule now.

        Also notes what the decision depends on (``signature``): a manual change
        lasts until it changes (see ``_check_override``).
        """
        house = self.house
        self.other_heat = self._other_heat_now()
        self.device_mode = self._device_mode_now()
        vacation = house.vacation_active(now)
        preheat = not vacation and house.vacation_preheating(now)
        room_users = self._room_users(now)
        signature = (
            house.mode,
            house.presence_state,
            room_users,
            house.arriving,
            vacation,
            preheat,
            preset,
            state.profile if state else None,
            self.window_open,
            self.other_heat,
            house.cutoff_active,
            house.season_active,
        )
        self.signature = signature
        self._check_override(now, signature)
        valve = self._valve_exercise_due(now)
        self._note_return(now, house, vacation, room_users)
        raise_mode = self.config.get(CONF_OCCUPANCY_MODE) == OCCUPANCY_RAISE

        return RoomInputs(
            now=now,
            # Guests win over the vacation and away modes: the rooms follow the schedule.
            mode=MODE_AUTO
            if house.mode in (MODE_VACATION, MODE_AWAY) and house.guest
            else house.mode,
            paused=house.paused,
            season_active=house.season_active,
            cutoff_active=house.cutoff_active,
            valve_exercise=valve,
            window_open=self.window_open,
            window_action=self.config[CONF_WINDOW_ACTION],
            override_active=self.override_active,
            vacation_active=vacation,
            presence=house.presence_state or "home",
            arriving=house.arriving,
            room_unoccupied=not raise_mode and self._room_unoccupied(now),
            room_occupied=raise_mode and self._room_occupied(now),
            occupied_level=self.config.get(CONF_OCCUPIED_LEVEL) if raise_mode else None,
            sensor_failed=self.sensor_failed,
            schedule_preset=preset,
            schedule_rule=schedule_rule,
            current_temp=self.current_temp,
            frost_temp=self.frost_temp(),
            max_temp=self.max_temp(),
            exercise_temp=self.device_max_temp(),
            nearby_mode=self.config[CONF_NEARBY_MODE],
            nearby_limit=bool(self.config.get(CONF_NEARBY_LIMIT, False)),
            nearby_temp=self.nearby_temp,
            level_temp=self.level_temp,
            offsets=self._offsets(),
            supports_off=self._supports_off(),
            device_min=self._device_minimum(),
            unit=self.house.unit,
            vacation_preheat=preheat,
            frost_holding=self._frost_holding(),
            device_setpoint=self._device_setpoint(),
            on_off=self.source == SOURCE_SWITCH or self.command_mode == COMMAND_HVAC,
            keep_open=house.keep_open_room == self.id,
            keep_open_temp=self._keep_open_temp(),
            top_up=self.id in house.top_up_rooms,
            other_heat=self.other_heat,
            device_mode=self.device_mode,
            room_users=room_users,
        )
