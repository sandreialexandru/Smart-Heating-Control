// Constants of the card and the panel.

// Decisions that last only a while: the planned part of the chart shows the schedule.
export const TEMPORARY_RULES = ["window_open", "other_heat", "frost_protection", "valve_exercise"];

// Decisions that hold until something changes: the plan keeps them.
export const FLAT_RULES = [
  "mode_off", "summer", "out_of_season", "pause", "presence_far", "presence_nearby", "room_users",
  "sensor_fallback", "outdoor_cutoff", "vacation", "house_away",
];

// A target that is only a temperature (no level): neutral.
// The version of the code loaded in this page, from the folder it is served from
// (/advanced_climate/<version>/shc/); null when served otherwise (tests, a copy).
export const LOADED_VERSION = (/\/advanced_climate\/([^/]+)\/shc\//.exec(import.meta.url) || [])[1] || null;

export const TEMP_COLOR = "var(--ac-fixed)";

// Alerts that mean something does not work (red); the others are warnings (amber).
export const ALERT_ERRORS = [
  "source_unavailable",
  "circuit_unavailable",
  "device_unavailable",
  "sensor_unavailable",
  "not_accepted",
  "not_turned_on",
  "not_turned_off",
  "schedule_invalid",
  "outdoor_unavailable",
  "preset_missing",
];
// The alerts of the whole house: every room carries them too, so the line of a folded
// room leaves them out (they would repeat on all the rooms).
export const HOUSE_ALERTS = [
  "source_unavailable",
  "source_unavailable_other",
  "source_by_mode",
  "source_errors",
  "circuit_unavailable",
  "boiler_min_rooms",
  "room_difference",
  "weather_without_source",
  "outdoor_unavailable",
  "pause_long",
];

// From warm to cold, by what each level is for; none of them the colour of the
// heat (the flame, --ac-hot) nor of the alerts (amber, red).
export const PRESET_COLORS = {
  comfort: "var(--shc-level-comfort, #c2255c)",
  home: "var(--shc-level-home, #f2a900)",
  activity: "var(--shc-level-activity, #74b816)",
  eco: "var(--shc-level-eco, #2f9e8f)",
  sleep: "var(--shc-level-sleep, #5f6fd1)",
  away: "var(--shc-level-away, #8a96a3)",
  frost: "var(--shc-level-frost, #74a9cf)",
};

export const DEFAULTS = {
  show_title: true,
  show_house: true,
  show_rooms: true,
  show_timeline: true,
  show_quick_override: true,
  show_target_buttons: true,
  show_levels: true,
  show_details: true,
  show_schedule_editor: true,
  collapsed: false,
  compact: false,
  runtime_period: "day",
};

export const RUNTIME_PERIODS = ["day", "week", "month"];

// A request of the card or the panel that has not answered after this long (the
// time its data is kept) is asked again: a connection that died without a word
// would otherwise keep it waiting for good.
export const ANSWER_WAIT_MS = 5 * 60e3;

// A request that failed (the connection was down, the tab was in the background) is
// asked again after this long, not after its usual refresh.
export const FAILED_RETRY_MS = 30e3;

/**
 * A cached answer to ask for again: none yet, older than ``ms``, still waiting
 * after ANSWER_WAIT_MS, or failed (``failed``, or ``retry`` when the earlier
 * answer is kept) FAILED_RETRY_MS ago.
 */
export function stale(entry, ms) {
  if (!entry) return true;
  const wait = entry.loading ? ANSWER_WAIT_MS : entry.failed || entry.retry ? Math.min(ms, FAILED_RETRY_MS) : ms;
  return Date.now() - entry.at > wait;
}
