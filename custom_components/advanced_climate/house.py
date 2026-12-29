"""House controller: global state, presence, weather, energy and the boiler."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    EVENT_HOMEASSISTANT_STARTED,
)
from homeassistant.core import (
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_call_later,
    async_track_point_in_time,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_BOILER_ENTITY,
    CONF_CALENDAR,
    CONF_OUTDOOR_SENSOR,
    CONF_OVERRIDE_SCOPE,
    CONF_PERSONS,
    CONF_PRESENCE_SENSORS,
    CONF_PRICE_HIGH_ENTITY,
    CONF_PRICE_LOW_ENTITY,
    CONF_PRICE_SENSOR,
    CONF_PROXIMITY_DIRECTION,
    CONF_PROXIMITY_DISTANCE,
    CONF_PV_SENSOR,
    CONF_REEVAL_MINUTES,
    CONF_SHOW_HOUSE_VALUES,
    CONF_SHOW_PEOPLE,
    CONF_SHOW_ROOM_LIGHT,
    CONF_SHOWN_BUTTONS,
    CONF_SHOWN_MODES,
    CONF_SOURCE_CRITERION_ENTITY,
    CONF_TRAVEL_TIME,
    CONF_WEATHER,
    CONF_WORKDAY_SENSOR,
    DOMAIN,
    HIDABLE_MODES,
    HOUSE_BUTTONS,
    HOUSE_DEFAULTS,
    MODE_AUTO,
    MODES,
    OVERRIDE_SCOPE_HOUSE,
    SIGNAL_UPDATE,
    STARTUP_DELAY,
    STORAGE_VERSION,
    SUBENTRY_ROOM,
)
from .house_alerts import HouseAlerts
from .house_calendar import HouseCalendar
from .house_presence import HousePresence
from .house_release import HouseRelease
from .house_source import RULE_TIME_GROUPS, HouseSource
from .house_weather import HouseWeather
from .notifier import Notifier
from .outdoor import OutdoorTracker
from .presence import (
    PresenceDebouncer,
)
from .room import Room
from .room_common import reported_values
from .source_choice import SourceChooser
from .util import (
    as_list,
    from_iso,
    iso,
    valid,
)

_LOGGER = logging.getLogger(__name__)
# Evaluations in a row that failed before it is told (one alone may be a moment).
ERRORS_TOLD = 3


class House(HousePresence, HouseCalendar, HouseWeather, HouseSource, HouseAlerts, HouseRelease):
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
        # The automatic vacation was just ended by a change of mode (no message).
        self._auto_vacation_by_mode = False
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
        # How far below its target the coldest room is among those that start the
        # heat source now (°C, 0 when none does, None while paused or unknown),
        # and that room (#118): read only, for heat sources that modulate.
        self.demand_gap: float | None = None
        self.demand_gap_room: str | None = None
        # The room whose TRVs are kept open for the heat source (the last room
        # that asked for heat), and the rooms that asked at the last evaluation.
        self.keep_open_room: str | None = None
        # The rooms topped up while the heat source runs for other rooms.
        self.top_up_rooms: set[str] = set()
        self._last_askers: list[str] = []
        self.boiler_on: bool | None = None
        self.source_changed: dict[str, datetime] = {}
        # Thermostats seen cooling in auto or heat_cool: {entity: (state, mode)}.
        self._cooled_in: dict[str, tuple[str, str]] = {}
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
        # Devices taken out of the rooms while SHC had them on: turned off once.
        self._init_release()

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
        self.source_chooser = SourceChooser(
            house.get("source_choice"), house.get("source_active"), house.get("source_decided")
        )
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
        self._find_released(house.get("released"), room_data)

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
        if _LOGGER.isEnabledFor(logging.DEBUG):
            before, after = (reported_values(event.data[key]) for key in ("old_state", "new_state"))
            if before != after:
                _LOGGER.debug(
                    "%s: %s reports %s, before %s",
                    self.entry.title,
                    event.data["entity_id"],
                    after,
                    before,
                )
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
                "source_decided": self.source_chooser.decided,
                "workday_cache": dict(list(self.workday_cache.items())[-20:]),
                "alert_journal": list(self.notifier.journal),
                "alerts": self.notifier.as_dict(),
                "released": sorted(self.released),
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
            # Only while it is on: without the key the rooms have no light.
            **({"room_light": True} if opts[CONF_SHOW_ROOM_LIGHT] else {}),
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

        try:
            await self._async_turn_off_released(now)
        except Exception:
            _LOGGER.exception("Error turning off the removed devices of %s", self.entry.title)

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
