"""House controller: global state, presence, weather, energy and the boiler."""

from __future__ import annotations

import asyncio
import logging
import math
from collections.abc import Callable, Iterable
from datetime import date, datetime, time, timedelta
from typing import Any

from homeassistant.components.climate import ClimateEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    EVENT_HOMEASSISTANT_STARTED,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import (
    Context,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_call_later,
    async_track_point_in_time,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import sun as sun_signal
from .const import (
    CALENDAR_DAYS,
    CONF_ALERT_UNAVAILABLE_MINUTES,
    CONF_ARRIVAL_DELAY,
    CONF_ARRIVAL_DISTANCE,
    CONF_ARRIVAL_MINUTES,
    CONF_AUTO_VACATION_HOURS,
    CONF_BOILER_BOOST,
    CONF_BOILER_ENTITY,
    CONF_BOILER_IDLE_TEMP,
    CONF_BOILER_MIN_OFF,
    CONF_BOILER_MIN_ON,
    CONF_BOILER_MIN_ROOMS,
    CONF_CALENDAR,
    CONF_CIRCUITS,
    CONF_COMP_BELOW,
    CONF_COMP_ENABLED,
    CONF_COMP_OFFSET,
    CONF_CUTOFF_AVG_HOURS,
    CONF_CUTOFF_ENABLED,
    CONF_CUTOFF_HYSTERESIS,
    CONF_CUTOFF_TEMP,
    CONF_DAY_BOUNDARY,
    CONF_DEPARTURE_DELAY,
    CONF_FORECAST_ENABLED,
    CONF_FORECAST_HOURS,
    CONF_FROST_TEMP,
    CONF_GUEST_EXPIRE_HOURS,
    CONF_HOME_RULE,
    CONF_KEEP_LAST_OPEN,
    CONF_MAX_TEMP,
    CONF_NEARBY_GEOMETRIC,
    CONF_NEARBY_ZONES,
    CONF_OPTIMAL_START,
    CONF_OPTIMAL_STOP,
    CONF_OUTDOOR_SENSOR,
    CONF_OVERRIDE_SCOPE,
    CONF_PAUSE_REMIND_HOURS,
    CONF_PERSONS,
    CONF_PRESENCE_SENSORS,
    CONF_PRICE_HIGH,
    CONF_PRICE_HIGH_ENTITY,
    CONF_PRICE_HIGH_OFFSET,
    CONF_PRICE_LOW,
    CONF_PRICE_LOW_ENTITY,
    CONF_PRICE_LOW_OFFSET,
    CONF_PRICE_SENSOR,
    CONF_PROXIMITY_DIRECTION,
    CONF_PROXIMITY_DISTANCE,
    CONF_PV_OFFSET,
    CONF_PV_SENSOR,
    CONF_PV_THRESHOLD,
    CONF_REEVAL_MINUTES,
    CONF_ROOM_DIFF_ALERT,
    CONF_ROOM_USERS,
    CONF_SEASON_DAYS,
    CONF_SEASON_END,
    CONF_SEASON_MODE,
    CONF_SEASON_START,
    CONF_SEASON_TEMP,
    CONF_SECONDARY_SOURCE,
    CONF_SHOW_HOUSE_VALUES,
    CONF_SHOW_PEOPLE,
    CONF_SHOWN_BUTTONS,
    CONF_SHOWN_MODES,
    CONF_SOURCE_COLD_BELOW,
    CONF_SOURCE_CRITERION,
    CONF_SOURCE_CRITERION_ENTITY,
    CONF_SOURCE_SWITCH_MINUTES,
    CONF_TEMP_UNIT,
    CONF_TRAVEL_TIME,
    CONF_VACATION_PREHEAT,
    CONF_WEATHER,
    CONF_WINDOW_IGNORE_ABOVE,
    CONF_WORKDAY_SENSOR,
    CRITERION_CHEAP,
    CRITERION_COLD,
    CRITERION_ENTITY,
    CRITERION_NONE,
    CRITERION_PV,
    DOMAIN,
    HEAT_SOURCE_AUTO,
    HEAT_SOURCE_PRIMARY,
    HEAT_SOURCE_SECONDARY,
    HIDABLE_MODES,
    HOUSE_BUTTONS,
    HOUSE_DEFAULTS,
    MODE_AUTO,
    MODE_VACATION,
    MODES,
    OVERRIDE_SCOPE_HOUSE,
    PRESENCE_FAR,
    PRESENCE_HOME,
    RULE_FAR,
    RULE_HOUSE_AWAY,
    RULE_OPTIMAL_STOP,
    RULE_UNOCCUPIED,
    RULE_VACATION,
    RULE_WINDOW,
    SEASON_AUTO,
    SIGNAL_UPDATE,
    STARTUP_DELAY,
    STORAGE_VERSION,
    SUBENTRY_ROOM,
)
from .engine import fmt_temp
from .notifier import Notifier
from .outdoor import OutdoorTracker, expected_outdoor
from .presence import (
    PersonInfo,
    PresenceDebouncer,
    ZoneInfo,
    classify_person,
    is_arriving,
    raw_house_presence,
)
from .room import Room
from .source_choice import SourceChooser
from .util import (
    CELSIUS,
    FAHRENHEIT,
    as_list,
    calendar_moment,
    call_service,
    delta_from_celsius,
    distance_km,
    float_attr,
    float_state,
    from_celsius,
    from_iso,
    heat_mode,
    is_fahrenheit,
    iso,
    minutes_value,
    parse_clock,
    system_unit,
    temp_state,
    to_celsius,
    valid,
)

_LOGGER = logging.getLogger(__name__)
# Evaluations in a row that failed before it is told (one alone may be a moment).
ERRORS_TOLD = 3

# A travel time of at most this many minutes is of a person already at home.
AT_HOME_MINUTES = 1.0


# The rules that keep the house lower than its schedule, each counted as the time
# at least one room is under it (the time of the house, not added up per room).
RULE_TIME_GROUPS: dict[str, tuple[str, ...]] = {
    "away": (RULE_HOUSE_AWAY, RULE_VACATION, RULE_FAR),
    "unoccupied": (RULE_UNOCCUPIED,),
    "optimal_stop": (RULE_OPTIMAL_STOP,),
    "window": (RULE_WINDOW,),
}


class House:
    """Controller for one Smart Heating Control config entry (the house)."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize."""
        self.hass = hass
        self.entry = entry
        self.options: dict[str, Any] = {**HOUSE_DEFAULTS, **entry.data, **entry.options}
        self.store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self.rooms: dict[str, Room] = {}
        self.device_id: str | None = None
        self.config_snapshot: tuple | None = None
        self.started = False
        # After a start of Home Assistant, the first periodic check has run: until
        # then the devices may still show their restored state (#48), so a room
        # without a temperature raises no alert (its fallback applies at once all the
        # same) and the heat source stays as it was found. Set up while Home
        # Assistant runs (added, reloaded), the states are live: settled at once.
        self.settled = False

        # Persisted state
        self.mode = MODE_AUTO
        self.paused = False
        self.guest = False
        self.guest_until: datetime | None = None
        self.vacation_start: datetime | None = None
        self.vacation_end: datetime | None = None
        self.auto_vacation = False
        # Last time an arrival ended the automatic vacation (far time counts from it).
        self.auto_vacation_reset: datetime | None = None
        # The automatic vacation was on when guest mode ended: it comes back even
        # while the departure delay of a person who came by meanwhile still runs.
        self._auto_vacation_resume = False
        self.presence = PresenceDebouncer()
        self.outdoor = OutdoorTracker()
        self.boiler_runtime_s = 0.0
        # Time of the house under each rule of RULE_TIME_GROUPS (seconds) and since when now.
        self.rule_time_s: dict[str, float] = dict.fromkeys(RULE_TIME_GROUPS, 0.0)
        self._rule_since: dict[str, datetime] = {}
        self.workday_cache: dict[str, bool] = {}
        # The local day the Workday integration was last asked about every day.
        self._workdays_read: date | None = None

        # Runtime state
        self.person_classes: dict[str, str | None] = {}
        # The people and switches the rooms are used by (room option *Used by*):
        # home / nearby / far, kept when unknown.
        self.user_classes: dict[str, str | None] = {}
        self.arriving = False
        # End of the current calendar event (its level holds until then).
        self.calendar_end: datetime | None = None
        # Hourly forecast (UTC moment, °C), for the optimal start / stop.
        self.hourly_forecast: list[tuple[datetime, float]] = []
        # Hourly cloud cover forecast (UTC moment, 0 … 1), for the sun gain.
        self.hourly_cover: list[tuple[datetime, float]] = []
        self.calendar_message: str | None = None
        # Events of the next days (start, end, summary): profiles of the coming days.
        self.calendar_events: list[tuple[datetime, datetime, str]] = []
        self.heat_demand = False
        # The room whose TRVs are kept open for the heat source (the last room
        # that asked for heat), and the rooms that asked at the last evaluation.
        self.keep_open_room: str | None = None
        # The rooms topped up while the heat source runs for other rooms.
        self.top_up_rooms: set[str] = set()
        self._last_askers: list[str] = []
        self.boiler_on: bool | None = None
        self.source_changed: dict[str, datetime] = {}
        self._source_running_since: datetime | None = None
        self._frost_started = False  # heat source started for frost protection while paused
        # Circuits turned on in a pause for frost protection: off again once it
        # no longer needs them; the others are left alone in a pause.
        self._pause_circuits: set[str] = set()
        # Since when each circuit relay has been unavailable.
        self._circuit_unavailable_since: dict[str, datetime] = {}
        self._source_wait_until: datetime | None = None
        # Since when each heat source has been unavailable.
        self._source_unavailable_since: dict[str, datetime] = {}
        # Primary or secondary heat source: the choice of the user and the one in use.
        self.source_chooser = SourceChooser()
        self._outdoor_unavailable_since: datetime | None = None
        # Alerts and messages: for the card and the notify services.
        self.notifier = Notifier(self)
        # Since when the pause is on (for its reminder).
        self.paused_since: datetime | None = None
        # The last season / planned vacation state told (None: not known yet).
        self._told: dict[str, Any] = {}
        # Why the heat source waits: "min_on" / "min_off" (minimum times), else None.
        self.source_waiting: str | None = None
        # The heat source in use as last seen: running or not, and since when
        # (None: not known, e.g. a thermostat that only tells it by its action).
        self._source_seen: tuple[str, bool | None] | None = None
        self.source_since: datetime | None = None
        self._unsubs: list[Callable[[], None]] = []
        self._timer_unsub: Callable[[], None] | None = None
        self._eval_unsub: Callable[[], None] | None = None
        self._presence_due: datetime | None = None
        self._last_eval: datetime | None = None
        self._own_contexts: dict[str, None] = {}  # ordered set
        self._started_unsub: Callable[[], None] | None = None
        # Evaluations never run at the same time (timer, events and services).
        self._eval_lock = asyncio.Lock()
        # Errors in a row of the control of each room and of the heat source.
        self._errors: dict[str, int] = {}

    # ------------------------------------------------------------------
    # Setup / teardown
    # ------------------------------------------------------------------
    async def async_setup(self) -> None:
        """Load state, create rooms and start listening."""
        data = await self.store.async_load() or {}
        house = data.get("house", {})
        self.mode = house.get("mode", MODE_AUTO) if house.get("mode") in MODES else MODE_AUTO
        self.paused = bool(house.get("paused", False))
        self.paused_since = from_iso(house.get("paused_since")) if self.paused else None
        self.guest = bool(house.get("guest", False))
        self.guest_until = from_iso(house.get("guest_until"))
        self.vacation_start = from_iso(house.get("vacation_start"))
        self.vacation_end = from_iso(house.get("vacation_end"))
        self.auto_vacation = bool(house.get("auto_vacation", False))
        self.auto_vacation_reset = from_iso(house.get("auto_vacation_reset"))
        self.presence = PresenceDebouncer.from_dict(house.get("presence"))
        self.outdoor = OutdoorTracker.from_dict(house.get("outdoor"))
        if not self.outdoor_configured:
            # No outdoor sensor or weather: the saved outdoor values are not used.
            season = self.outdoor.season_active
            self.outdoor = OutdoorTracker()
            self.outdoor.season_active = season
        # Daily means are per local calendar day.
        self.outdoor.tz = dt_util.get_default_time_zone()
        # Without a new value for the averaging window of the cutoff, the outdoor
        # temperature is unknown.
        self.outdoor.max_age = timedelta(hours=self.average_hours)
        self.boiler_runtime_s = float(house.get("boiler_runtime_s", 0.0))
        saved = house.get("rule_time_s") or {}
        self.rule_time_s = {k: float(saved.get(k, 0.0)) for k in RULE_TIME_GROUPS}
        self._frost_started = bool(house.get("frost_started", False))
        # When each heat source last started or stopped (its minimum on / off times).
        self.source_changed: dict[str, datetime] = {
            str(k): t
            for k, v in (house.get("source_changed") or {}).items()
            if (t := from_iso(v)) is not None
        }
        old = from_iso(house.get("boiler_changed"))
        if not self.source_changed and old and (primary := self.options.get(CONF_BOILER_ENTITY)):
            # Saved before 2.6.5: one time, that of the heat source (the primary).
            self.source_changed[str(primary)] = old
        self.source_chooser = SourceChooser(house.get("source_choice"), house.get("source_active"))
        self.workday_cache = dict(house.get("workday_cache", {}))
        restart = dt_util.utcnow()
        self.notifier.load_journal(house.get("alert_journal") or [], restart)
        self.notifier.load(house.get("alerts"), restart)

        room_data = data.get("rooms", {})
        for subentry in self.entry.subentries.values():
            if subentry.subentry_type != SUBENTRY_ROOM:
                continue
            room = Room(self, subentry, room_data.get(subentry.subentry_id, {}))
            self.rooms[subentry.subentry_id] = room

        self._subscribe()
        for room in self.rooms.values():
            room.async_start()

        if self.hass.is_running:
            self.settled = True
            self._unsubs.append(async_call_later(self.hass, STARTUP_DELAY, self._async_start))
        else:
            self._started_unsub = self.hass.bus.async_listen_once(
                EVENT_HOMEASSISTANT_STARTED, self._async_on_ha_started
            )

    async def _async_on_ha_started(self, _event: Event) -> None:
        """Start controlling a little after Home Assistant has started."""
        self._started_unsub = None
        self._unsubs.append(async_call_later(self.hass, STARTUP_DELAY, self._async_start))

    async def _async_start(self, _now: datetime | None = None) -> None:
        """Start controlling after Home Assistant is up."""
        self.started = True
        minutes = max(1, int(self.options[CONF_REEVAL_MINUTES]))
        self._unsubs.append(
            async_track_time_interval(self.hass, self._async_periodic, timedelta(minutes=minutes))
        )
        self._unsubs.append(
            async_track_time_interval(self.hass, self._async_hourly, timedelta(hours=1))
        )
        if self._forecast_needed():
            self._unsubs.append(
                async_track_time_interval(
                    self.hass,
                    self._async_refresh_forecast,
                    timedelta(minutes=30),
                )
            )
            await self._async_refresh_forecast()
        await self._async_refresh_workdays()
        await self._async_refresh_calendar()
        await self.async_evaluate()

    async def async_unload(self) -> None:
        """Stop listening and save."""
        # An evaluation still running does not plan a new timer afterwards.
        self.started = False
        if self._started_unsub is not None:
            self._started_unsub()
            self._started_unsub = None
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._timer_unsub:
            self._timer_unsub()
            self._timer_unsub = None
        if self._eval_unsub:
            self._eval_unsub()
            self._eval_unsub = None
        for room in self.rooms.values():
            room.async_stop()
        # An evaluation still running ends first: what it sent is saved with the
        # rest, so the house loaded next knows those commands as its own.
        async with self._eval_lock:
            await self.store.async_save(self._data_to_save())

    def _subscribe(self) -> None:
        """Track the house level entities."""
        opts = self.options
        entities: list[str] = []
        entities += as_list(opts.get(CONF_PERSONS))
        entities += as_list(opts.get(CONF_PRESENCE_SENSORS))
        entities += as_list(opts.get(CONF_TRAVEL_TIME))
        for key in (
            CONF_PROXIMITY_DISTANCE,
            CONF_PROXIMITY_DIRECTION,
            CONF_WORKDAY_SENSOR,
            CONF_CALENDAR,
            CONF_OUTDOOR_SENSOR,
            CONF_WEATHER,
            CONF_PRICE_SENSOR,
            CONF_PRICE_HIGH_ENTITY,
            CONF_PRICE_LOW_ENTITY,
            CONF_PV_SENSOR,
            CONF_SOURCE_CRITERION_ENTITY,
        ):
            if opts.get(key):
                entities.append(opts[key])
        if entities:
            self._unsubs.append(
                async_track_state_change_event(
                    self.hass, sorted(set(entities)), self._async_house_entity_changed
                )
            )
        if opts.get(CONF_BOILER_ENTITY) or self.circuits:
            self._unsubs.append(
                async_track_state_change_event(
                    self.hass,
                    [*self.source_entities, *self.circuits],
                    self._async_boiler_changed,
                )
            )

    @callback
    def _async_house_entity_changed(self, event: Event[EventStateChangedData]) -> None:
        """A house entity changed (person, sensor, weather...): evaluate again."""
        entity_id = event.data["entity_id"]
        new = event.data["new_state"]
        if entity_id in (self.options.get(CONF_OUTDOOR_SENSOR), self.options.get(CONF_WEATHER)):
            self._sample_outdoor()
        if entity_id == self.options.get(CONF_WORKDAY_SENSOR) and valid(new):
            # Its holidays or workdays may have been edited: ask again about every day.
            self.entry.async_create_task(
                self.hass, self._async_refresh_workdays(force=True), "advanced_climate workdays"
            )
        if entity_id == self.options.get(CONF_CALENDAR):
            self.entry.async_create_task(
                self.hass, self._async_refresh_calendar(), "advanced_climate calendar"
            )
        self.async_request_evaluate()

    @callback
    def _async_boiler_changed(self, event: Event[EventStateChangedData]) -> None:
        """The heat source or a circuit started or stopped (by us or not): evaluate again.

        The learning and the heating time follow the real state of the heat
        source, so they start and stop when it changes.
        """
        self.async_request_evaluate()

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def _data_to_save(self) -> dict[str, Any]:
        """State kept between restarts."""
        return {
            "house": {
                "mode": self.mode,
                "paused": self.paused,
                "paused_since": self.paused_since.isoformat() if self.paused_since else None,
                "guest": self.guest,
                "guest_until": iso(self.guest_until),
                "vacation_start": iso(self.vacation_start),
                "vacation_end": iso(self.vacation_end),
                "auto_vacation": self.auto_vacation,
                "auto_vacation_reset": iso(self.auto_vacation_reset),
                "presence": self.presence.as_dict(),
                "outdoor": self.outdoor.as_dict(),
                "boiler_runtime_s": round(self.boiler_runtime_s, 1),
                "rule_time_s": {k: round(v, 1) for k, v in self.rule_time_s.items()},
                # Kept over a restart: a heat source started for frost protection
                # in a pause is stopped again, and the minimum on / off time holds.
                "frost_started": self._frost_started,
                "source_changed": {k: iso(v) for k, v in self.source_changed.items()},
                "source_choice": self.source_chooser.choice,
                "source_active": self.source_chooser.active,
                "workday_cache": dict(list(self.workday_cache.items())[-20:]),
                "alert_journal": list(self.notifier.journal),
                "alerts": self.notifier.as_dict(),
            },
            "rooms": {room_id: room.as_dict() for room_id, room in self.rooms.items()},
        }

    @callback
    def async_save(self) -> None:
        """Schedule a save."""
        self.store.async_delay_save(self._data_to_save, 10)

    # ------------------------------------------------------------------
    # Evaluation scheduling
    # ------------------------------------------------------------------
    @callback
    def display(self) -> dict[str, Any]:
        """What the panel and the card show of the house (options, Display)."""
        opts = self.options
        return {
            "modes": [m for m in HIDABLE_MODES if m in opts[CONF_SHOWN_MODES]],
            "people": bool(opts[CONF_SHOW_PEOPLE]),
            "values": bool(opts[CONF_SHOW_HOUSE_VALUES]),
            "buttons": [b for b in HOUSE_BUTTONS if b in opts[CONF_SHOWN_BUTTONS]],
        }

    def async_request_evaluate(self, delay: float = 1.0) -> None:
        """Debounced evaluation request."""
        if not self.started:
            self.async_notify_listeners()
            return
        if self._eval_unsub is not None:
            return

        async def _run(_now: datetime) -> None:
            """Run the requested evaluation."""
            self._eval_unsub = None
            await self.async_evaluate()

        self._eval_unsub = async_call_later(self.hass, delay, _run)

    async def _async_periodic(self, _now: datetime) -> None:
        """Periodic evaluation, in addition to the events."""
        self.settled = True
        await self.async_evaluate()

    async def _async_hourly(self, _now: datetime) -> None:
        """Hourly checks: batteries, the Workday calendar and the calendar events."""
        for room in self.rooms.values():
            room.check_batteries()
        await self._async_refresh_workdays()
        await self._async_refresh_calendar()

    async def async_evaluate(self) -> None:
        """Evaluate the house and all rooms, then send commands."""
        if not self.started:
            return
        async with self._eval_lock:
            await self._async_evaluate_locked()

    async def _async_evaluate_locked(self) -> None:
        """Evaluate the house and every room, then send the commands."""
        now = dt_util.utcnow()
        self._last_eval = now
        self._sample_outdoor()
        self._update_weather(now)
        self._update_guest(now)
        self._update_presence(now)
        self._update_calendar()
        self._update_vacation(now)

        for room in list(self.rooms.values()):
            try:
                await room.async_evaluate(now)
            except Exception:
                _LOGGER.exception("Error evaluating room %s", room.name)
                self._count_error(f"room_errors_{room.id}", "room_errors", room.id)
            else:
                self._count_error(f"room_errors_{room.id}", None)

        # An unexpected error of the heat source or of the checks does not stop
        # the timer, the saving and the update of the entities.
        # Each on its own: an error of one does not skip the others.
        try:
            await self._async_control_boiler(now)
        except Exception:
            _LOGGER.exception("Error controlling the heat source of %s", self.entry.title)
            self._count_error("source_errors", "source_errors")
        else:
            self._count_error("source_errors", None)
        if self._update_keep_open() | self._update_top_up():
            # The room kept open or topped up (or no longer) gets its TRVs set now.
            self.async_request_evaluate()
        try:
            self._check_room_difference()
            self._check_weather_alerts(now)
            self._check_house_events(now)
        except Exception:
            _LOGGER.exception("Error in the checks of %s", self.entry.title)
        self.notifier.flush(now)
        self._schedule_timer(now)
        self.async_save()
        self.async_notify_listeners()

    def _count_error(self, key: str, code: str | None, room: str | None = None) -> None:
        """Errors in a row of the control of a room or of the heat source: told
        after a few (one alone may be a moment), ended by an evaluation without."""
        if code is None:
            if self._errors.pop(key, 0):
                self.clear_alert(key)
            return
        count = self._errors[key] = self._errors.get(key, 0) + 1
        if count >= ERRORS_TOLD:
            what = "the room" if room else "the heat source"
            self.notify(
                key,
                f"The control of {what} failed {count} times in a row; see the log.",
                code=code,
                params={"count": count},
                room=room,
            )

    @callback
    def async_notify_listeners(self) -> None:
        """Tell the entities to refresh."""
        async_dispatcher_send(self.hass, SIGNAL_UPDATE.format(self.entry.entry_id))

    def _schedule_timer(self, now: datetime) -> None:
        """Wake up at the next known change (schedule, presence delay...)."""
        candidates = [t for t in (room.next_wakeup for room in self.rooms.values()) if t]
        if self._presence_due:
            candidates.append(self._presence_due)
        if self.guest_until:
            candidates.append(self.guest_until)
        # The end of the minimum on / off time the heat source waits for.
        if self.source_waiting and self._source_wait_until is not None:
            candidates.append(self._source_wait_until)
        # Automatic changes the heat source once the criterion stayed changed long enough.
        if (switch_at := self.source_switch_at) is not None:
            candidates.append(switch_at)
        for moment in (self.vacation_start, self._vacation_resume(), self.vacation_end):
            if moment and moment > now:
                candidates.append(moment)
        # The end of the quiet hours sends what they held.
        if self.notifier.deferred and (quiet_end := self.notifier.quiet_end(now)) is not None:
            candidates.append(quiet_end)
        candidates = [t for t in candidates if t > now]
        if self._timer_unsub:
            self._timer_unsub()
            self._timer_unsub = None
        if not candidates or not self.started:
            return
        when = min(candidates) + timedelta(seconds=1)

        async def _fire(_now: datetime) -> None:
            """Evaluate at the planned moment."""
            self._timer_unsub = None
            await self.async_evaluate()

        self._timer_unsub = async_track_point_in_time(self.hass, _fire, when)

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
        if raw is None and self.presence.current is None:
            raw = PRESENCE_HOME  # no information at all: assume home (safe for comfort)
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
        if self.auto_vacation != was_auto_vacation:
            self.inform("auto_vacation_on" if self.auto_vacation else "auto_vacation_off")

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
        if mode != MODE_VACATION:
            self.auto_vacation = False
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

    # ------------------------------------------------------------------
    # Calendar / workday
    # ------------------------------------------------------------------
    def _update_calendar(self) -> None:
        """Read the current calendar event (profile or level name)."""
        calendar = self.options.get(CONF_CALENDAR)
        self.calendar_message = None
        self.calendar_end = None
        if not calendar:
            return
        state = self.hass.states.get(calendar)
        if state is not None and state.state == STATE_ON:
            message = state.attributes.get("message")
            self.calendar_message = str(message).strip() if message else None
            self.calendar_end = from_iso(state.attributes.get("end_time"))

    async def _async_refresh_calendar(self) -> None:
        """Read the calendar events from the start of today to the next days.

        An event titled with a profile name selects it for the whole schedule
        day it covers part of, today and the coming days alike, so the plan
        and the optimal start match what happens on that day.
        """
        calendar = self.options.get(CONF_CALENDAR)
        if not calendar or not self.hass.services.has_service("calendar", "get_events"):
            self.calendar_events = []
            return
        now = dt_util.now()
        boundary = timedelta(minutes=self.day_boundary_minutes)
        # The start of the schedule day of now (an event that ended today counts).
        day_start = datetime.combine((now - boundary).date(), time(0), tzinfo=now.tzinfo) + boundary
        try:
            response = await call_service(
                self.hass,
                "calendar",
                "get_events",
                {
                    "start_date_time": day_start.isoformat(),
                    "end_date_time": (day_start + timedelta(days=CALENDAR_DAYS)).isoformat(),
                },
                target={"entity_id": calendar},
                return_response=True,
            )
        except (HomeAssistantError, ValueError) as err:
            _LOGGER.debug("calendar.get_events failed: %s", err)
            return
        events: list[tuple[datetime, datetime, str]] = []
        for item in ((response or {}).get(calendar) or {}).get("events") or []:
            start, end = calendar_moment(item.get("start")), calendar_moment(item.get("end"))
            summary = str(item.get("summary") or "").strip()
            if start is not None and end is not None and summary:
                events.append((start, end, summary))
        self.calendar_events = sorted(events)

    def calendar_profile(self, day: date, profiles: Iterable[str]) -> str | None:
        """Profile named by a calendar event that covers part of a schedule day."""
        names = {name.lower() for name in profiles}
        boundary = timedelta(minutes=self.day_boundary_minutes)
        zone = dt_util.get_default_time_zone()
        start = datetime.combine(day, time(0), tzinfo=zone) + boundary
        end = datetime.combine(day + timedelta(days=1), time(0), tzinfo=zone) + boundary
        for event_start, event_end, summary in self.calendar_events:
            if summary.lower() in names and event_start < end and event_end > start:
                return summary.lower()
        return None

    def is_workday(self, day: date) -> bool:
        """Return whether a day is a workday."""
        today = dt_util.now().date()  # local calendar day
        sensor = self.options.get(CONF_WORKDAY_SENSOR)
        if sensor and day == today:
            state = self.hass.states.get(sensor)
            if valid(state):
                return state.state == STATE_ON  # type: ignore[union-attr]
        cached = self.workday_cache.get(day.isoformat())
        if cached is not None:
            return cached
        return day.weekday() < 5

    async def _async_refresh_workdays(self, *, force: bool = False) -> None:
        """Ask the Workday integration about the next days (holidays).

        Days already known are asked about again once a day, and at once when the
        Workday sensor changes, so an edited holiday list is seen."""
        sensor = self.options.get(CONF_WORKDAY_SENSOR)
        if not sensor or not self.hass.services.has_service("workday", "check_date"):
            return
        today = dt_util.now().date()  # local calendar day
        again = force or self._workdays_read != today
        for offset in range(CALENDAR_DAYS):
            day = today + timedelta(days=offset)
            key = day.isoformat()
            if key in self.workday_cache and not again:
                continue
            try:
                response = await call_service(
                    self.hass,
                    "workday",
                    "check_date",
                    {"check_date": day},
                    target={"entity_id": sensor},
                    return_response=True,
                )
            except (HomeAssistantError, ValueError) as err:
                _LOGGER.debug("workday.check_date failed: %s", err)
                return
            result = (response or {}).get(sensor, {})
            if isinstance(result, dict) and "workday" in result:
                self.workday_cache[key] = bool(result["workday"])
        self._workdays_read = today
        # Drop old days.
        for key in [k for k in self.workday_cache if k < today.isoformat()]:
            del self.workday_cache[key]

    @property
    def day_boundary_minutes(self) -> int:
        """Return the schedule day boundary in minutes."""
        boundary = parse_clock(self.options[CONF_DAY_BOUNDARY])
        return boundary.hour * 60 + boundary.minute

    # ------------------------------------------------------------------
    # Weather, season and energy
    # ------------------------------------------------------------------
    def outdoor_temperature(self) -> float | None:
        """Return the current outdoor temperature."""
        sensor = self.options.get(CONF_OUTDOOR_SENSOR)
        if sensor:
            value = temp_state(self.hass, sensor, self.unit)
            if value is not None:
                return value
        weather = self.options.get(CONF_WEATHER)
        if weather:
            state = self.hass.states.get(weather)
            return to_celsius(float_attr(state, "temperature"), self._weather_unit(state))
        return None

    @property
    def outdoor_now(self) -> float | None:
        """Latest outdoor temperature, None when unknown (or older than the window)."""
        return self.outdoor.latest(dt_util.utcnow())

    @property
    def outdoor_configured(self) -> bool:
        """An outdoor temperature sensor or a weather entity is set for the house."""
        return bool(self.options.get(CONF_OUTDOOR_SENSOR) or self.options.get(CONF_WEATHER))

    def _weather_unit(self, state: State | None) -> str:
        """Temperature unit of the weather entity."""
        unit = state.attributes.get("temperature_unit") if state is not None else None
        return str(unit) if unit else system_unit(self.hass)

    @property
    def unit(self) -> str:
        """Temperature unit of this house for the user (°C or °F)."""
        return FAHRENHEIT if is_fahrenheit(self.options.get(CONF_TEMP_UNIT)) else CELSIUS

    def _sample_outdoor(self) -> None:
        """Record the current outdoor temperature."""
        value = self.outdoor_temperature()
        if value is not None:
            self.outdoor.add(dt_util.utcnow(), value)

    def _update_weather(self, now: datetime) -> None:
        """Update the outdoor cutoff and the heating season."""
        opts = self.options
        average = self.outdoor.average(now, self.average_hours)
        self.outdoor.update_cutoff(
            average, float(opts[CONF_CUTOFF_TEMP]), float(opts[CONF_CUTOFF_HYSTERESIS])
        )
        self.outdoor.update_forecast_cutoff(
            self.forecast_mean if opts[CONF_CUTOFF_ENABLED] else None,
            float(opts[CONF_CUTOFF_TEMP]),
            float(opts[CONF_CUTOFF_HYSTERESIS]),
        )
        self.outdoor.update_season(
            dt_util.as_local(now).date(),
            opts[CONF_SEASON_MODE],
            str(opts[CONF_SEASON_START]),
            str(opts[CONF_SEASON_END]),
            int(opts[CONF_SEASON_DAYS]),
            float(opts[CONF_SEASON_TEMP]),
        )

    @property
    def outdoor_average(self) -> float | None:
        """Outdoor average used by the cutoff."""
        return self.outdoor.average(dt_util.utcnow(), self.average_hours)

    @property
    def average_hours(self) -> float:
        """Averaging time of the outdoor temperature (at least 1 hour)."""
        return max(1.0, float(self.options[CONF_CUTOFF_AVG_HOURS]))

    @property
    def forecast_mean(self) -> float | None:
        """Mean outdoor temperature forecast for the next forecast hours (None without one).

        Used only with "Use the forecast" on. Each hourly value holds for its
        hour; until the next forecast hour the measured temperature is used.
        """
        opts = self.options
        if not (opts.get(CONF_WEATHER) and opts[CONF_FORECAST_ENABLED] and self.hourly_forecast):
            return None
        now = dt_util.utcnow()
        end = now + timedelta(hours=float(opts[CONF_FORECAST_HOURS]))
        mean, source = expected_outdoor(now, now, end, self.outdoor_now, self.hourly_forecast)
        return mean if source == "forecast" else None

    @property
    def cutoff_reason(self) -> str | None:
        """Why the heating is off because it is warm outside, or why it may run.

        Only means are used, no single forecast hour.
        ``measured``: the measured average reached the threshold (heating off
        until it falls to threshold − hysteresis);
        ``forecast_warm``: the measured average is below the threshold but the
        forecast mean of the next forecast hours reached it (heating off
        earlier, until that mean falls to threshold − hysteresis);
        ``forecast_cold``: the measured average keeps the heating off but the
        forecast mean is at or below threshold − hysteresis (heating may run);
        None: heating may run.
        """
        opts = self.options
        if not opts[CONF_CUTOFF_ENABLED]:
            return None
        threshold = float(opts[CONF_CUTOFF_TEMP])
        resume = threshold - float(opts[CONF_CUTOFF_HYSTERESIS])
        mean = self.forecast_mean
        # An unknown outdoor temperature does not cut the heating off.
        if self.outdoor_average is not None and self.outdoor.cutoff_active:
            return "forecast_cold" if mean is not None and mean <= resume else "measured"
        if mean is not None and self.outdoor.forecast_cutoff_active:
            return "forecast_warm"
        return None

    @property
    def cutoff_active(self) -> bool:
        """Return True when heating is cut off by warm weather."""
        return self.cutoff_reason in ("measured", "forecast_warm")

    @property
    def forecast_cutoff(self) -> bool:
        """The heating is off earlier because the forecast mean is warm."""
        return self.cutoff_reason == "forecast_warm"

    @property
    def season_active(self) -> bool:
        """Return True inside the heating season.

        The automatic season needs an outdoor temperature: without a sensor or
        a weather entity it counts as always on (it can never stay off).
        """
        if self.options[CONF_SEASON_MODE] == SEASON_AUTO and not self.outdoor_configured:
            return True
        return self.outdoor.season_active

    def _forecast_needed(self) -> bool:
        """The hourly forecast is read for the cutoff or an optimal start / stop."""
        if not self.options.get(CONF_WEATHER):
            return False
        return bool(self.options[CONF_FORECAST_ENABLED]) or any(
            room.config.get(CONF_OPTIMAL_START) or room.config.get(CONF_OPTIMAL_STOP)
            for room in self.rooms.values()
        )

    async def _async_refresh_forecast(self, _now: datetime | None = None) -> None:
        """Read the hourly forecast; on the timer, apply it right away."""
        await self._async_read_forecast()
        if _now is not None:
            # The forecast decides the cutoff and the optimal start / stop.
            await self.async_evaluate()

    async def _async_read_forecast(self) -> None:
        """Read the hourly forecast: for the cutoff and the optimal start / stop."""
        weather = self.options.get(CONF_WEATHER)
        if not weather or not self._forecast_needed():
            self.hourly_forecast = []
            self.hourly_cover = []
            return
        try:
            response = await call_service(
                self.hass,
                "weather",
                "get_forecasts",
                {"type": "hourly"},
                target={"entity_id": weather},
                return_response=True,
            )
        except (HomeAssistantError, ValueError) as err:
            _LOGGER.debug("Forecast not available: %s", err)
            self.hourly_forecast = []
            self.hourly_cover = []
            return
        forecast = ((response or {}).get(weather) or {}).get("forecast") or []
        unit = self._weather_unit(self.hass.states.get(weather))
        hourly: list[tuple[datetime, float]] = []
        cover: list[tuple[datetime, float]] = []
        for item in forecast:
            moment = from_iso(item.get("datetime"))
            if moment is None:
                continue
            sky = sun_signal.cover_of(item.get("cloud_coverage"), item.get("condition"))
            if sky is not None:
                cover.append((dt_util.as_utc(moment), sky))
            temp = item.get("temperature")
            if temp is None:
                continue
            try:
                value = float(to_celsius(float(temp), unit))
            except (TypeError, ValueError):
                continue
            hourly.append((dt_util.as_utc(moment), value))
        self.hourly_forecast = sorted(hourly)
        self.hourly_cover = sorted(cover)

    @property
    def cloud_cover_now(self) -> float | None:
        """Cloud cover of now (0 … 1) from the weather entity; None without one."""
        weather = self.options.get(CONF_WEATHER)
        state = self.hass.states.get(weather) if weather else None
        if not valid(state):
            return None
        assert state is not None
        return sun_signal.cover_of(state.attributes.get("cloud_coverage"), state.state)

    @property
    def sun_now(self) -> float | None:
        """The sun signal of now, for the learning (``sun.py``).

        0 without a weather entity (the sun gain is not learned: the clouds
        are not known); None in daylight while the clouds are unknown.
        """
        if not self.options.get(CONF_WEATHER):
            return 0.0
        return sun_signal.signal(
            dt_util.utcnow(),
            self.hass.config.latitude,
            self.hass.config.longitude,
            self.cloud_cover_now,
        )

    def sun_ahead(self, start: datetime) -> Callable[[float], float] | None:
        """The sun signal ``minute`` minutes after ``start``, for the predictions.

        The cloud cover is the one of the hourly forecast for that hour, else
        the one of now; with neither, no sun is counted. None without a
        weather entity.
        """
        if not self.options.get(CONF_WEATHER):
            return None
        start = dt_util.as_utc(start)
        now_cover = self.cloud_cover_now
        hourly = list(self.hourly_cover)
        latitude, longitude = self.hass.config.latitude, self.hass.config.longitude
        cache: dict[int, float] = {}

        def at(minute: float) -> float:
            # Every 5 minutes is close enough (the sun moves 1.25° in that time).
            slot = int(minute // 5)
            if slot not in cache:
                moment = start + timedelta(minutes=slot * 5 + 2.5)
                cover = now_cover
                for hour, value in hourly:
                    if hour <= moment < hour + timedelta(hours=1):
                        cover = value
                        break
                value = sun_signal.signal(moment, latitude, longitude, cover)
                cache[slot] = value if value is not None else 0.0
            return cache[slot]

        return at

    def sun_forecast(self, hours: float = 12) -> list[tuple[datetime, float]]:
        """The expected sun signal every 15 minutes for the next hours (for the card)."""
        now = dt_util.utcnow().replace(second=0, microsecond=0)
        at = self.sun_ahead(now)
        if at is None:
            return []
        return [
            (now + timedelta(minutes=minute), round(at(minute), 3))
            for minute in range(0, int(hours * 60) + 1, 15)
        ]

    def forecast_ahead(self, hours: float = 12) -> list[tuple[datetime, float]]:
        """Hourly forecast for the next hours (the hour that holds now included)."""
        now = dt_util.utcnow()
        end = now + timedelta(hours=hours)
        return [
            (t, v) for t, v in self.hourly_forecast if t + timedelta(hours=1) > now and t <= end
        ]

    def outdoor_between(self, start: datetime, end: datetime) -> tuple[float | None, str]:
        """Mean outdoor temperature expected between two moments ("forecast" or "now")."""
        return expected_outdoor(
            dt_util.utcnow(),
            dt_util.as_utc(start),
            dt_util.as_utc(end),
            self.outdoor_now,
            self.hourly_forecast,
        )

    @property
    def windows_ignored(self) -> bool:
        """Windows are ignored when it is warm outside."""
        limit = self.options.get(CONF_WINDOW_IGNORE_ABOVE)
        if limit in (None, ""):
            return False
        current = self.outdoor_now
        return current is not None and current >= float(limit)

    def house_offsets(self) -> list[tuple[str, float]]:
        """Adjustments shared by all rooms."""
        opts = self.options
        offsets: list[tuple[str, float]] = []
        outdoor = self.outdoor_now
        if (
            opts[CONF_COMP_ENABLED]
            and outdoor is not None
            and outdoor < float(opts[CONF_COMP_BELOW])
        ):
            offsets.append(("compensation", float(opts[CONF_COMP_OFFSET])))
        price = float_state(self.hass, opts.get(CONF_PRICE_SENSOR))
        if price is not None:
            high = self.price_limit("high")
            low = self.price_limit("low")
            if high is not None and price >= high:
                offsets.append(("tariff_high", float(opts[CONF_PRICE_HIGH_OFFSET])))
            elif low is not None and price <= low:
                offsets.append(("tariff_low", float(opts[CONF_PRICE_LOW_OFFSET])))
        surplus = float_state(self.hass, opts.get(CONF_PV_SENSOR))
        if surplus is not None and surplus >= float(opts[CONF_PV_THRESHOLD]):
            offsets.append(("pv_surplus", float(opts[CONF_PV_OFFSET])))
        return offsets

    def price_limit(self, kind: str) -> float | None:
        """The high or low price threshold now (``kind``: "high" | "low").

        From its entity when one is set (a template sensor, an input_number):
        its value now, None while it has none (no adjustment rather than a
        guessed one). Else the fixed price; None when empty.
        """
        opts = self.options
        entity = opts.get(CONF_PRICE_HIGH_ENTITY if kind == "high" else CONF_PRICE_LOW_ENTITY)
        if entity:
            return float_state(self.hass, entity)
        value = opts.get(CONF_PRICE_HIGH if kind == "high" else CONF_PRICE_LOW)
        return None if value in (None, "") else float(value)

    def energy_limits(self) -> dict[str, Any] | None:
        """The price and PV surplus sensors with their limits, for the chart of the card.

        The same limits as the adjustments: a high price from ``high``, a low one
        up to ``low``, a surplus from ``threshold``. None without either sensor.
        """
        opts = self.options

        def limit(key: str) -> float | None:
            value = opts.get(key)
            return None if value in (None, "") else float(value)

        price = opts.get(CONF_PRICE_SENSOR)
        pv = opts.get(CONF_PV_SENSOR)
        if not price and not pv:
            return None
        return {
            "price": {
                "entity": price,
                "high": self.price_limit("high"),
                "low": self.price_limit("low"),
            }
            if price
            else None,
            "pv": {"entity": pv, "threshold": limit(CONF_PV_THRESHOLD)} if pv else None,
        }

    def sunny(self) -> bool:
        """Return True when the sun is up and the sky is clear."""
        sun = self.hass.states.get("sun.sun")
        elevation = float_attr(sun, "elevation")
        if elevation is None or elevation < 10:
            return False
        weather = self.options.get(CONF_WEATHER)
        if not weather:
            return False  # solar gain needs the weather entity
        state = self.hass.states.get(weather)
        return valid(state) and state.state in ("sunny", "clear", "partlycloudy")  # type: ignore[union-attr]

    # ------------------------------------------------------------------
    # Overrides
    # ------------------------------------------------------------------
    @property
    def override_scope_house(self) -> bool:
        """Return True if a manual change applies to every room."""
        return self.options[CONF_OVERRIDE_SCOPE] == OVERRIDE_SCOPE_HOUSE

    async def async_clear_overrides(self) -> None:
        """Back to the schedule as it is: all manual changes, and a schedule moved
        on early (*Next*), end."""
        for room in self.rooms.values():
            room.clear_override()
            room.cancel_advance()
        await self.async_evaluate_or_notify()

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
        if not valid(state):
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
            if held is None or asking or not held.kept_open or held.keep_open_needs_heat:
                self.keep_open_room = None
                self._last_askers = askers
                return True
            return False
        if asking:
            self._last_askers = askers
            return False
        candidates = [self.rooms[rid] for rid in self._last_askers if rid in self.rooms]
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
        if entity_id.startswith("climate.") and "hvac_action" in state.attributes:  # type: ignore[union-attr]
            # A thermostat in heat mode may be idle: it runs only while heating.
            return True, state.attributes["hvac_action"] == "heating"  # type: ignore[union-attr]
        # A boosted thermostat stays in its heat mode: it runs at the start temperature.
        return True, self._source_is_on(state, self._source_boost(state))  # type: ignore[arg-type]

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
            if (gap := room.temperature_gap()) is not None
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

    # ------------------------------------------------------------------
    # Diagnostics
    # ------------------------------------------------------------------
    def diagnostics(self) -> dict[str, Any]:
        """Return diagnostics data."""
        return {
            "mode": self.mode,
            "paused": self.paused,
            "guest": self.guest,
            "presence": self.presence.current,
            "presence_history": self.presence.history,
            "person_classes": self.person_classes,
            "arriving": self.arriving,
            "vacation_active": self.vacation_active(),
            "vacation_preheating": self.vacation_preheating(),
            "vacation_start": iso(self.vacation_start),
            "vacation_end": iso(self.vacation_end),
            "outdoor_latest": self.outdoor_now,
            "outdoor_average": self.outdoor_average,
            "cutoff_active": self.cutoff_active,
            "forecast_cutoff": self.forecast_cutoff,
            "season_active": self.season_active,
            "daily_means": self.outdoor.daily_means,
            "heat_demand": self.heat_demand,
            "keep_open_room": self.keep_open_room,
            "top_up_rooms": sorted(self.top_up_rooms),
            "heat_source": {
                "choice": self.source_choice,
                "active": self.active_source,
                "entity": self.source_entity,
                "criterion": self.source_criterion,
                "criterion_on": self.criterion_on(),
                "switch_at": iso(self.source_switch_at),
            },
            "house_offsets": self.house_offsets(),
            "calendar_message": self.calendar_message,
            "last_evaluation": iso(self._last_eval),
            "rooms": {room.name: room.diagnostics() for room in self.rooms.values()},
        }
