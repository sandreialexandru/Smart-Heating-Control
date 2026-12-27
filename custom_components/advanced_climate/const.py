"""Constants for the Smart Heating Control integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "advanced_climate"
SUBENTRY_ROOM: Final = "room"
# A choice of profiles for several rooms, chosen from the house.
SUBENTRY_SCENARIO: Final = "scenario"
# Room id → the profiles to turn on in it.
CONF_SCENARIO_ROOMS: Final = "rooms"

STORAGE_VERSION: Final = 1
SIGNAL_UPDATE: Final = f"{DOMAIN}_update_{{}}"
EVENT_DECISION_CHANGED: Final = f"{DOMAIN}_decision_changed"

CARD_URL: Final = f"/{DOMAIN}/smart-heating-control-card.js"
# The card URL before the rename: not served; a dashboard resource with it is
# moved to CARD_URL.
LEGACY_CARD_URL: Final = f"/{DOMAIN}/advanced-climate-card.js"
# The panel in the sidebar: its address (/shc) and its element (www/shc/panel.js).
PANEL_URL: Final = "shc"
PANEL_ELEMENT: Final = "shc-panel"

# ---------------------------------------------------------------------------
# Presets (same names as Generic Thermostat)
# ---------------------------------------------------------------------------
PRESET_HOME: Final = "home"
PRESET_SLEEP: Final = "sleep"
PRESET_ECO: Final = "eco"
PRESET_AWAY: Final = "away"
PRESET_COMFORT: Final = "comfort"
PRESET_ACTIVITY: Final = "activity"
PRESET_NONE: Final = "none"
# Not a level of the device: the schedule has no active profile for the day,
# so the room keeps its frost protection.
PRESET_FROST: Final = "frost"

PRESETS: Final = (
    PRESET_HOME,
    PRESET_SLEEP,
    PRESET_ECO,
    PRESET_AWAY,
    PRESET_COMFORT,
    PRESET_ACTIVITY,
)

DEFAULT_LEVEL_TEMPS: Final = {
    PRESET_HOME: 21.0,
    PRESET_SLEEP: 18.0,
    PRESET_ECO: 17.0,
    PRESET_AWAY: 12.0,
    PRESET_COMFORT: 22.0,
    PRESET_ACTIVITY: 20.0,
}

# ---------------------------------------------------------------------------
# Presence
# ---------------------------------------------------------------------------
PRESENCE_HOME: Final = "home"
PRESENCE_NEARBY: Final = "nearby"
PRESENCE_FAR: Final = "far"
PRESENCE_STATES: Final = (PRESENCE_HOME, PRESENCE_NEARBY, PRESENCE_FAR)

HOME_RULE_ANY: Final = "any"
HOME_RULE_ALL: Final = "all"

# ---------------------------------------------------------------------------
# Global modes
# ---------------------------------------------------------------------------
MODE_AUTO: Final = "auto"
# Nobody home, set by hand (no persons needed): the away level, until changed.
MODE_AWAY: Final = "away"
MODE_VACATION: Final = "vacation"
MODE_OFF: Final = "off"
MODE_SUMMER: Final = "summer"
MODES: Final = (MODE_AUTO, MODE_AWAY, MODE_VACATION, MODE_OFF, MODE_SUMMER)

# What the panel and the card show of the house (options, Display); Auto and the
# active mode are always shown, and so is a button that is on.
CONF_SHOWN_MODES: Final = "shown_modes"
CONF_SHOW_PEOPLE: Final = "show_people"
CONF_SHOW_HOUSE_VALUES: Final = "show_house_values"
CONF_SHOW_ROOM_LIGHT: Final = "show_room_light"
CONF_SHOWN_BUTTONS: Final = "shown_buttons"
HIDABLE_MODES: Final = (MODE_AWAY, MODE_VACATION, MODE_OFF, MODE_SUMMER)
HOUSE_BUTTONS: Final = ("pause", "guests", "vacation", "reevaluate", "automatic")
DISPLAY_KEYS: Final = (
    CONF_SHOWN_MODES,
    CONF_SHOW_PEOPLE,
    CONF_SHOW_HOUSE_VALUES,
    CONF_SHOW_ROOM_LIGHT,
    CONF_SHOWN_BUTTONS,
)

# ---------------------------------------------------------------------------
# Decision rules (state of the decision sensor)
# ---------------------------------------------------------------------------
RULE_STARTING: Final = "starting"
RULE_SAFETY: Final = "frost_protection"
RULE_MAX: Final = "maximum_temperature"
RULE_PAUSE: Final = "pause"
RULE_MODE_OFF: Final = "mode_off"
RULE_SUMMER: Final = "summer"
RULE_OUT_OF_SEASON: Final = "out_of_season"
RULE_VALVE_EXERCISE: Final = "valve_exercise"
RULE_WINDOW: Final = "window_open"
# Another device the person uses heats the room (a split in heat mode): the room steps back.
RULE_OTHER_HEAT: Final = "other_heat"
# A thermostat of the room set by hand to a mode SHC does not run (cooling, drying,
# fan only): SHC leaves the room's devices alone until it leaves that mode.
RULE_DEVICE_MODE: Final = "device_mode"
RULE_OVERRIDE: Final = "manual_override"
RULE_VACATION: Final = "vacation"
RULE_HOUSE_AWAY: Final = "house_away"
RULE_FAR: Final = "presence_far"
# Nobody the room is used by is home (room option *Used by*), others are.
RULE_ROOM_USERS: Final = "room_users"
RULE_NEARBY: Final = "presence_nearby"
RULE_UNOCCUPIED: Final = "room_unoccupied"
# Raise when occupied: the room is occupied, the chosen level over a colder schedule.
RULE_OCCUPIED: Final = "room_occupied"
RULE_SENSOR_FALLBACK: Final = "sensor_fallback"
RULE_SCHEDULE: Final = "schedule"
RULE_OPTIMAL_START: Final = "optimal_start"
RULE_OPTIMAL_STOP: Final = "optimal_stop"
RULE_CUTOFF: Final = "outdoor_cutoff"

RULES: Final = (
    RULE_STARTING,
    RULE_SAFETY,
    RULE_MAX,
    RULE_PAUSE,
    RULE_MODE_OFF,
    RULE_SUMMER,
    RULE_OUT_OF_SEASON,
    RULE_VALVE_EXERCISE,
    RULE_WINDOW,
    RULE_OTHER_HEAT,
    RULE_DEVICE_MODE,
    RULE_OVERRIDE,
    RULE_VACATION,
    RULE_HOUSE_AWAY,
    RULE_FAR,
    RULE_NEARBY,
    RULE_ROOM_USERS,
    RULE_UNOCCUPIED,
    RULE_OCCUPIED,
    RULE_SENSOR_FALLBACK,
    RULE_SCHEDULE,
    RULE_OPTIMAL_START,
    RULE_OPTIMAL_STOP,
    RULE_CUTOFF,
)

# ---------------------------------------------------------------------------
# House (main config entry) options
# ---------------------------------------------------------------------------
CONF_PERSONS: Final = "persons"
CONF_HOME_RULE: Final = "home_rule"
CONF_NEARBY_ZONES: Final = "nearby_zones"
CONF_NEARBY_GEOMETRIC: Final = "nearby_geometric"
CONF_DEPARTURE_DELAY: Final = "departure_delay"
CONF_ARRIVAL_DELAY: Final = "arrival_delay"
CONF_PRESENCE_SENSORS: Final = "presence_sensors"
CONF_GUEST_EXPIRE_HOURS: Final = "guest_expire_hours"
CONF_PROXIMITY_DISTANCE: Final = "proximity_distance"
CONF_PROXIMITY_DIRECTION: Final = "proximity_direction"
CONF_TRAVEL_TIME: Final = "travel_time"
CONF_ARRIVAL_DISTANCE: Final = "arrival_distance"
CONF_ARRIVAL_MINUTES: Final = "arrival_minutes"

CONF_WORKDAY_SENSOR: Final = "workday_sensor"
CONF_CALENDAR: Final = "calendar"
CONF_DAY_BOUNDARY: Final = "day_boundary"

CONF_OUTDOOR_SENSOR: Final = "outdoor_sensor"
CONF_WEATHER: Final = "weather"
CONF_CUTOFF_ENABLED: Final = "cutoff_enabled"
CONF_CUTOFF_TEMP: Final = "cutoff_temp"
CONF_CUTOFF_HYSTERESIS: Final = "cutoff_hysteresis"
CONF_CUTOFF_AVG_HOURS: Final = "cutoff_avg_hours"
CONF_SEASON_MODE: Final = "season_mode"
CONF_SEASON_START: Final = "season_start"
CONF_SEASON_END: Final = "season_end"
CONF_SEASON_DAYS: Final = "season_days"
CONF_SEASON_TEMP: Final = "season_temp"
CONF_COMP_ENABLED: Final = "compensation_enabled"
CONF_COMP_BELOW: Final = "compensation_below"
CONF_COMP_OFFSET: Final = "compensation_offset"
CONF_FORECAST_ENABLED: Final = "forecast_enabled"
CONF_FORECAST_HOURS: Final = "forecast_hours"
CONF_WINDOW_IGNORE_ABOVE: Final = "window_ignore_above"

CONF_PRICE_SENSOR: Final = "price_sensor"
CONF_PRICE_HIGH: Final = "price_high"
CONF_PRICE_HIGH_OFFSET: Final = "price_high_offset"
CONF_PRICE_LOW: Final = "price_low"
CONF_PRICE_LOW_OFFSET: Final = "price_low_offset"
# Thresholds taken from an entity (a template sensor, an input_number), instead of the fixed ones.
CONF_PRICE_HIGH_ENTITY: Final = "price_high_entity"
CONF_PRICE_LOW_ENTITY: Final = "price_low_entity"
# The domains such a threshold may come from.
PRICE_LIMIT_DOMAINS: Final = ["sensor", "input_number", "number"]
CONF_PV_SENSOR: Final = "pv_sensor"
CONF_PV_THRESHOLD: Final = "pv_threshold"
CONF_PV_OFFSET: Final = "pv_offset"

CONF_BOILER_ENTITY: Final = "boiler_entity"
CONF_BOILER_MIN_ROOMS: Final = "boiler_min_rooms"
CONF_BOILER_MIN_ON: Final = "boiler_min_on"
CONF_BOILER_MIN_OFF: Final = "boiler_min_off"
# When no room asks for heat any more, the TRVs of the last room that asked stay
# open (the leftover heat of the source has a way through), until another room asks.
CONF_KEEP_LAST_OPEN: Final = "keep_last_open"
# A thermostat as the heat source is boosted: the maximum of the house to start
# it, the frost protection of the house to stop it (like the TRV boost).
CONF_BOILER_BOOST: Final = "boiler_boost"
# °C the boosted heat source idles at (empty: the frost protection of the house).
CONF_BOILER_IDLE_TEMP: Final = "boiler_idle_temp"
CONF_ROOM_DIFF_ALERT: Final = "room_diff_alert"
# A second heat source of the house (a heat pump, a boiler...): while it is
# chosen it gets the heat demand and the first one stays off.
CONF_SECONDARY_SOURCE: Final = "secondary_source"
# What chooses it in the Automatic choice: the PV surplus, the cold outside, the
# cheap price or an on / off entity of the user. None: chosen by hand only.
CONF_SOURCE_CRITERION: Final = "source_criterion"
CONF_SOURCE_CRITERION_ENTITY: Final = "source_criterion_entity"
CONF_SOURCE_COLD_BELOW: Final = "source_cold_below"  # °C, the "cold" criterion
# Minutes the criterion must stay changed before the source is switched.
CONF_SOURCE_SWITCH_MINUTES: Final = "source_switch_minutes"
CRITERION_NONE: Final = "none"
CRITERION_PV: Final = "pv_surplus"
CRITERION_COLD: Final = "cold"
CRITERION_CHEAP: Final = "cheap_power"
CRITERION_ENTITY: Final = "entity"
CRITERIA: Final = (CRITERION_NONE, CRITERION_PV, CRITERION_COLD, CRITERION_CHEAP, CRITERION_ENTITY)
# The choice of the heat source (the select of the house).
HEAT_SOURCE_AUTO: Final = "auto"
HEAT_SOURCE_PRIMARY: Final = "primary"
HEAT_SOURCE_SECONDARY: Final = "secondary"

CONF_OVERRIDE_MODE: Final = "override_mode"
CONF_OVERRIDE_HOURS: Final = "override_hours"
# Limits of a fixed duration of a manual change (form and services), hours.
OVERRIDE_HOURS_MIN: Final = 0.25
OVERRIDE_HOURS_MAX: Final = 72.0
CONF_OVERRIDE_SCOPE: Final = "override_scope"
CONF_REEVAL_MINUTES: Final = "reevaluation_minutes"
CONF_VACATION_PREHEAT: Final = "vacation_preheat_hours"
CONF_AUTO_VACATION_HOURS: Final = "auto_vacation_hours"

CONF_NOTIFY_SERVICE: Final = "notify_service"  # before 2.5: one service for every alert
# Who gets the alerts, by how much they matter (notify services or entities).
CONF_NOTIFY_CRITICAL: Final = "notify_critical"
CONF_NOTIFY_WARNING: Final = "notify_warning"
CONF_NOTIFY_INFO: Final = "notify_info"
CONF_NOTIFY_RESOLVED: Final = "notify_resolved"
# Quiet hours: only the important alerts are sent; the others wait for their end.
CONF_QUIET_START: Final = "quiet_start"
CONF_QUIET_END: Final = "quiet_end"
# A reminder when the pause stays on this long (hours; 0 = never).
CONF_PAUSE_REMIND_HOURS: Final = "pause_remind_hours"
CONF_ALERT_WINDOW_MINUTES: Final = "alert_window_minutes"
CONF_ALERT_UNAVAILABLE_MINUTES: Final = "alert_unavailable_minutes"
# A room temperature sensor that has sent nothing for this long (h; 0 = off).
CONF_ALERT_SILENT_HOURS: Final = "alert_silent_hours"
# A room that heats this long without the temperature rising (h; 0 = off).
CONF_ALERT_NO_EFFECT_HOURS: Final = "alert_no_effect_hours"
CONF_BATTERY_THRESHOLD: Final = "battery_threshold"
CONF_VERIFY_COMMANDS: Final = "verify_commands"

CONF_FROST_TEMP: Final = "frost_temp"
CONF_MAX_TEMP: Final = "max_temp"

OVERRIDE_FIXED: Final = "fixed"
OVERRIDE_NEXT: Final = "until_next_reevaluation"
OVERRIDE_SCOPE_ROOM: Final = "room"
OVERRIDE_SCOPE_HOUSE: Final = "house"

SEASON_ALWAYS: Final = "always"
SEASON_DATES: Final = "dates"
SEASON_AUTO: Final = "auto"

HOUSE_DEFAULTS: Final = {
    CONF_PERSONS: [],
    CONF_HOME_RULE: HOME_RULE_ANY,
    CONF_NEARBY_ZONES: [],
    CONF_NEARBY_GEOMETRIC: True,
    CONF_DEPARTURE_DELAY: 10,
    CONF_ARRIVAL_DELAY: 0,
    CONF_PRESENCE_SENSORS: [],
    CONF_GUEST_EXPIRE_HOURS: 0,
    CONF_ARRIVAL_DISTANCE: 10.0,
    CONF_ARRIVAL_MINUTES: 20,
    CONF_DAY_BOUNDARY: "00:00:00",
    CONF_SHOWN_MODES: list(HIDABLE_MODES),
    CONF_SHOW_PEOPLE: True,
    CONF_SHOW_HOUSE_VALUES: True,
    CONF_SHOW_ROOM_LIGHT: False,
    CONF_SHOWN_BUTTONS: list(HOUSE_BUTTONS),
    CONF_CUTOFF_ENABLED: False,
    CONF_CUTOFF_TEMP: 18.0,
    CONF_CUTOFF_HYSTERESIS: 1.0,
    CONF_CUTOFF_AVG_HOURS: 6,
    CONF_SEASON_MODE: SEASON_ALWAYS,
    CONF_SEASON_START: "10-15",
    CONF_SEASON_END: "04-15",
    CONF_SEASON_DAYS: 3,
    CONF_SEASON_TEMP: 15.0,
    CONF_COMP_ENABLED: False,
    CONF_COMP_BELOW: -5.0,
    CONF_COMP_OFFSET: 0.5,
    CONF_FORECAST_ENABLED: False,
    CONF_FORECAST_HOURS: 3,
    CONF_PRICE_HIGH_OFFSET: -1.0,
    CONF_PRICE_LOW_OFFSET: 0.5,
    CONF_PV_THRESHOLD: 1000.0,
    CONF_PV_OFFSET: 0.5,
    CONF_BOILER_MIN_ROOMS: 1,
    CONF_BOILER_MIN_ON: 0,
    CONF_BOILER_MIN_OFF: 0,
    CONF_KEEP_LAST_OPEN: False,
    CONF_BOILER_BOOST: True,
    CONF_SOURCE_CRITERION: CRITERION_NONE,
    CONF_SOURCE_COLD_BELOW: -5.0,
    CONF_SOURCE_SWITCH_MINUTES: 15,
    CONF_ROOM_DIFF_ALERT: 0.0,
    CONF_OVERRIDE_MODE: OVERRIDE_FIXED,
    CONF_OVERRIDE_HOURS: 2.0,
    CONF_OVERRIDE_SCOPE: OVERRIDE_SCOPE_ROOM,
    CONF_REEVAL_MINUTES: 5,
    CONF_VACATION_PREHEAT: 4.0,
    CONF_AUTO_VACATION_HOURS: 0.0,
    CONF_ALERT_WINDOW_MINUTES: 30,
    CONF_ALERT_UNAVAILABLE_MINUTES: 15,
    CONF_ALERT_SILENT_HOURS: 12.0,
    CONF_ALERT_NO_EFFECT_HOURS: 2.0,
    CONF_BATTERY_THRESHOLD: 20,
    CONF_VERIFY_COMMANDS: True,
    CONF_NOTIFY_RESOLVED: True,
    CONF_PAUSE_REMIND_HOURS: 12,
    CONF_FROST_TEMP: 7.0,
    CONF_MAX_TEMP: 25.0,
}

# ---------------------------------------------------------------------------
# Room (subentry) data
# ---------------------------------------------------------------------------
CONF_AREA: Final = "area"
# The picture of the room in the card and the panel: one of those in www/shc/pictures,
# or an image from the media of Home Assistant (what its selector returns).
CONF_ROOM_PICTURE: Final = "room_picture"
CONF_ROOM_PICTURE_MEDIA: Final = "room_picture_media"
ROOM_PICTURE_MEDIA: Final = "media"
# The card loads such an image as it is: small enough for a phone, in a format browsers show.
ROOM_PICTURE_MAX_BYTES: Final = 1_000_000
ROOM_PICTURE_TYPES: Final = (
    "image/avif",
    "image/gif",
    "image/jpeg",
    "image/png",
    "image/svg+xml",
    "image/webp",
)
ROOM_PICTURE_NONE: Final = "none"
ROOM_PICTURES: Final = (
    "bedroom",
    "living",
    "dining",
    "kitchen",
    "bathroom",
    "kids",
    "office",
    "hall",
    "laundry",
    "garage",
    "other",
)
CONF_SOURCE: Final = "source"
CONF_CLIMATES: Final = "climates"
CONF_SWITCHES: Final = "switches"
CONF_COMMAND_MODE: Final = "command_mode"
CONF_PRESET_NAMES: Final = "preset_names"
CONF_TEMP_UNIT: Final = "temperature_unit"  # house: °C or °F (values are stored in °C)
CONF_PRESET_MAP: Final = "preset_map"  # level role -> device preset (climate + preset command)
CONF_LEVELS: Final = "levels"  # level temperatures chosen in the room flow
CONF_NEARBY_MODE: Final = "nearby_mode"
CONF_NEARBY_TEMP: Final = "nearby_temp"
# Nearby never above the schedule: the lower of the two applies.
CONF_NEARBY_LIMIT: Final = "nearby_not_above_schedule"
CONF_TEMP_SENSORS: Final = "temperature_sensors"
CONF_TEMP_AGGREGATION: Final = "temperature_aggregation"
CONF_CALIBRATION_MODE: Final = "calibration_mode"
CONF_CALIBRATION_ENTITIES: Final = "calibration_entities"
CONF_HYSTERESIS: Final = "hysteresis"
# The band around the target: CONF_HYSTERESIS is how far below it the heating
# starts (the cold tolerance), CONF_TOLERANCE_HOT how far above it it stops. A
# room without the hot one saved takes the cold one (the band before, the same
# on both sides), so it is switched as before until it is changed.
CONF_TOLERANCE_HOT: Final = "tolerance_hot"
# Temperature command: the TRVs get a higher temperature while the room asks for
# heat (decided from the room sensor with the hysteresis), the target otherwise.
CONF_TRV_BOOST: Final = "trv_boost"
# The room heats from the heat source of the house (off: its own heat, e.g. electric).
CONF_USE_HOUSE_SOURCE: Final = "use_house_source"
# A room of the heat source that may start it (on) or only takes heat while
# other rooms run it (off: a secondary room).
CONF_STARTS_HOUSE_SOURCE: Final = "starts_house_source"
# While the heat source runs for other rooms, the room heats up to its target
# when it is only a little below it (within its hysteresis): it would ask soon.
CONF_TOP_UP: Final = "top_up"
# The relays of the heating circuits of the house (a pump or zone valve each),
# with the heat source; a room on the heat source may take one of them.
CONF_CIRCUITS: Final = "circuits"
# Days of calendar events read ahead: today and the next 7, like the Workday days.
CALENDAR_DAYS: Final = 8
CONF_CIRCUIT: Final = "circuit"
CONF_TRV_BOOST_TEMP: Final = "trv_boost_temperature"  # °C; empty = maximum of the house
CONF_STOP_TOLERANCE: Final = "stop_tolerance"  # comfort kept by optimal stop (other thermostats)
CONF_MIN_ON: Final = "min_on_minutes"
# Relays and on / off thermostats: start and stop by the learned inertia (inside the hysteresis).
CONF_INERTIA_CONTROL: Final = "inertia_control"
CONF_MIN_OFF: Final = "min_off_minutes"
CONF_OCCUPANCY_SENSORS: Final = "occupancy_sensors"
# Room humidity sensor: only for the mold risk alert.
CONF_HUMIDITY_SENSOR: Final = "humidity_sensor"
CONF_OCCUPANCY_MINUTES: Final = "occupancy_minutes"
# Minutes of continuous presence before a room in eco for no occupancy follows
# its schedule again (0 = at once).
CONF_OCCUPANCY_RETURN_MINUTES: Final = "occupancy_return_minutes"
OCCUPANCY_RETURN_MAX: Final = 60  # minutes
# What the occupancy sensors do: lower an empty room to eco (as always), or raise
# an occupied room to a chosen level over a colder schedule (a study used at night).
CONF_OCCUPANCY_MODE: Final = "occupancy_mode"
OCCUPANCY_LOWER: Final = "lower_when_empty"
OCCUPANCY_RAISE: Final = "raise_when_occupied"
# Raise when occupied: the level, the minutes of continuous presence before it,
# and the minutes without presence before the room follows its schedule again.
CONF_OCCUPIED_LEVEL: Final = "occupied_level"
CONF_OCCUPIED_MINUTES: Final = "occupied_minutes"
CONF_OCCUPIED_END_MINUTES: Final = "occupied_end_minutes"
CONF_WINDOW_SENSORS: Final = "window_sensors"
# Other devices that heat the room, used by the person (climate entities): while one
# heats, the room does not heat from its own system.
CONF_OTHER_HEAT: Final = "other_heat"
# A second device of the room (an AC, a heat pump, an electric heater, an infrared
# panel...): climate entities or relays the room uses besides its own heating.
CONF_SECOND_DEVICES: Final = "second_devices"
# How a thermostat among them is commanded: it keeps the temperature sent, or it
# is turned on and off by the room sensor (relays always are).
CONF_SECOND_COMMAND: Final = "second_command"
# Used instead of the room's own heating while its criterion is met.
CONF_SECOND_INSTEAD: Final = "second_instead"
# Used with the room's own heating while the room is far below its target.
CONF_SECOND_HELP: Final = "second_help"
CONF_SECOND_CRITERION: Final = "second_criterion"
CONF_SECOND_PV_THRESHOLD: Final = "second_pv_threshold"  # W, with the PV sensor of the house
CONF_SECOND_OUTDOOR: Final = "second_outdoor"  # °C, the outdoor criteria
CONF_SECOND_ENTITY: Final = "second_criterion_entity"
# Minutes the criterion must stay changed before the room switches.
CONF_SECOND_SWITCH_MINUTES: Final = "second_switch_minutes"
# Degrees added on the second device while it is used instead (heating levels only).
CONF_SECOND_OFFSET: Final = "second_offset"
# Helping: the room at least this far below its target (°C).
CONF_SECOND_HELP_BELOW: Final = "second_help_below"
# Helping also during the optimal start, and only while the criterion is met.
CONF_SECOND_HELP_START: Final = "second_help_optimal_start"
CONF_SECOND_HELP_CRITERION: Final = "second_help_criterion"
# The outdoor temperature is above the threshold (an AC heats well when it is mild).
CRITERION_MILD: Final = "mild"
SECOND_CRITERIA: Final = ("pv_surplus", "cheap_power", "mild", "cold", "entity")
# What the room uses now, and the choice of its select.
SECOND_INSTEAD: Final = "instead"
SECOND_HELPING: Final = "help"
SECOND_CHOICES: Final = ("auto", "primary", "secondary")
# Who uses the room: persons, or switches / helpers on while it is used (empty = everyone).
CONF_ROOM_USERS: Final = "room_users"
CONF_LINKED_WINDOW_SENSORS: Final = "linked_window_sensors"
CONF_WINDOW_OPEN_DELAY: Final = "window_open_delay"
CONF_WINDOW_CLOSE_DELAY: Final = "window_close_delay"
CONF_WINDOW_ACTION: Final = "window_action"
CONF_WINDOW_DROP_DETECT: Final = "window_drop_detect"
CONF_WINDOW_DROP_DEGREES: Final = "window_drop_degrees"
CONF_WINDOW_DROP_MINUTES: Final = "window_drop_minutes"
CONF_SCHEDULE_SOURCE: Final = "schedule_source"
CONF_SCHEDULE: Final = "schedule"
# Days and on / off of each profile: {name: {"days": ..., "enabled": bool}}.
CONF_PROFILE_DAYS: Final = "profile_days"
DAYS_ALL: Final = "all"
DAYS_WORKDAY: Final = "workday"
DAYS_WEEKEND: Final = "weekend"
CONF_SCHEDULE_HELPER: Final = "schedule_helper"
CONF_HELPER_ON_PRESET: Final = "helper_on_preset"
CONF_HELPER_OFF_PRESET: Final = "helper_off_preset"
CONF_OPTIMAL_START: Final = "optimal_start"
CONF_OPTIMAL_START_MAX: Final = "optimal_start_max_minutes"
CONF_OPTIMAL_STOP: Final = "optimal_stop"
CONF_OPTIMAL_STOP_MINUTES: Final = "optimal_stop_minutes"
CONF_SOLAR_OFFSET: Final = "solar_offset"
CONF_VALVE_EXERCISE: Final = "valve_exercise"
CONF_VALVE_DAY: Final = "valve_exercise_day"
CONF_VALVE_TIME: Final = "valve_exercise_time"
# A change made on one thermostat of a room with several: for that one, or the whole room.
CONF_DEVICE_CHANGE: Final = "device_change"
DEVICE_CHANGE_DEVICE: Final = "device"
DEVICE_CHANGE_ROOM: Final = "room"

SOURCE_GT: Final = "generic_thermostat"
SOURCE_CLIMATE: Final = "climate"
SOURCE_SWITCH: Final = "switch"

COMMAND_PRESET: Final = "preset"
COMMAND_TEMPERATURE: Final = "temperature"
COMMAND_HVAC: Final = "hvac_mode"

NEARBY_PRESET: Final = "preset"
NEARBY_TEMPERATURE: Final = "temperature"

AGG_MEAN: Final = "mean"
AGG_MIN: Final = "min"
AGG_MEDIAN: Final = "median"

CALIBRATION_OFF: Final = "off"
CALIBRATION_OFFSET: Final = "offset"
CALIBRATION_EXTERNAL: Final = "external"
# The external temperature is sent again at least this often (minutes), also
# unchanged: a Sonoff TRVZB goes back to its own sensor after about 120 minutes
# without a value, so 30 leaves room for three lost writes.
CALIBRATION_REFRESH_MINUTES: Final = 30

WINDOW_ACTION_FROST: Final = "frost"
WINDOW_ACTION_OFF: Final = "off"

SCHEDULE_INTERNAL: Final = "internal"
SCHEDULE_HELPER: Final = "helper"

WEEKDAYS: Final = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")

DEFAULT_SCHEDULE: Final = (
    "workday: 00:00 sleep, 06:00 home, 22:00 sleep\nweekend: 00:00 sleep, 08:00 home, 23:00 sleep"
)

ROOM_DEFAULTS: Final = {
    CONF_ROOM_PICTURE: ROOM_PICTURE_NONE,
    CONF_SOURCE: SOURCE_GT,
    CONF_USE_HOUSE_SOURCE: True,
    CONF_STARTS_HOUSE_SOURCE: True,
    CONF_CLIMATES: [],
    CONF_SWITCHES: [],
    CONF_COMMAND_MODE: COMMAND_PRESET,
    CONF_PRESET_NAMES: {},
    CONF_NEARBY_MODE: NEARBY_PRESET,
    CONF_NEARBY_TEMP: 17.0,
    CONF_NEARBY_LIMIT: False,
    CONF_TEMP_SENSORS: [],
    CONF_TEMP_AGGREGATION: AGG_MEAN,
    CONF_CALIBRATION_MODE: CALIBRATION_OFF,
    CONF_CALIBRATION_ENTITIES: [],
    CONF_HYSTERESIS: 0.3,
    CONF_TRV_BOOST: False,
    CONF_STOP_TOLERANCE: 0.0,
    CONF_MIN_ON: 0,
    CONF_INERTIA_CONTROL: True,
    CONF_MIN_OFF: 0,
    CONF_OCCUPANCY_SENSORS: [],
    CONF_OCCUPANCY_MINUTES: 30,
    CONF_OCCUPANCY_RETURN_MINUTES: 0,
    CONF_OCCUPANCY_MODE: OCCUPANCY_LOWER,
    CONF_OCCUPIED_LEVEL: PRESET_HOME,
    CONF_OCCUPIED_MINUTES: 5,
    CONF_OCCUPIED_END_MINUTES: 30,
    CONF_WINDOW_SENSORS: [],
    CONF_OTHER_HEAT: [],
    CONF_ROOM_USERS: [],
    CONF_LINKED_WINDOW_SENSORS: [],
    CONF_WINDOW_OPEN_DELAY: 60,
    CONF_WINDOW_CLOSE_DELAY: 30,
    CONF_WINDOW_ACTION: WINDOW_ACTION_FROST,
    CONF_WINDOW_DROP_DETECT: False,
    CONF_WINDOW_DROP_DEGREES: 1.0,
    CONF_WINDOW_DROP_MINUTES: 3,
    CONF_SCHEDULE_SOURCE: SCHEDULE_INTERNAL,
    CONF_SCHEDULE: DEFAULT_SCHEDULE,
    CONF_HELPER_ON_PRESET: PRESET_HOME,
    CONF_HELPER_OFF_PRESET: PRESET_SLEEP,
    CONF_OPTIMAL_START: False,
    CONF_OPTIMAL_START_MAX: 120,
    CONF_OPTIMAL_STOP: False,
    CONF_OPTIMAL_STOP_MINUTES: 30,
    CONF_SOLAR_OFFSET: 0.0,
    CONF_VALVE_EXERCISE: False,
    CONF_VALVE_DAY: "sun",
    CONF_VALVE_TIME: "10:00:00",
    CONF_DEVICE_CHANGE: DEVICE_CHANGE_DEVICE,
    CONF_SECOND_DEVICES: [],
    CONF_SECOND_COMMAND: "temperature",
    CONF_SECOND_INSTEAD: False,
    CONF_SECOND_HELP: False,
    CONF_SECOND_CRITERION: "pv_surplus",
    CONF_SECOND_PV_THRESHOLD: 1000.0,
    CONF_SECOND_OUTDOOR: 5.0,
    CONF_SECOND_SWITCH_MINUTES: 15,
    CONF_SECOND_OFFSET: 0.0,
    CONF_SECOND_HELP_BELOW: 1.0,
    CONF_SECOND_HELP_START: False,
    CONF_SECOND_HELP_CRITERION: False,
}

# Generic Thermostat option keys holding the preset temperatures.
GT_DOMAIN: Final = "generic_thermostat"
GT_PRESET_KEYS: Final = {preset: f"{preset}_temp" for preset in PRESETS}

# Timing
STARTUP_DELAY: Final = 10  # seconds after HA start before the first command
VERIFY_DELAY: Final = 120  # seconds before a command is verified
VALVE_EXERCISE_SECONDS: Final = 300
TEMP_DROP_HOLD_MINUTES: Final = 15
# How long a window sensor lost while open still counts as open.
WINDOW_LOST_HOLD_MINUTES: Final = 5
# How long a value sent to a thermostat may still come back late as its report.
SENT_RECENT_MINUTES: Final = 5
# How long the device must show the last value sent before the older ones are forgotten.
SENT_STABLE_SECONDS: Final = 60
# How long a limit learned from a thermostat is kept (then it is tried again).
DEVICE_LIMIT_HOURS: Final = 24
MAX_DECISION_LOG: Final = 100
# Alerts kept for the history of the panel (each with its start and end), per house.
MAX_ALERT_LOG: Final = MAX_DECISION_LOG

# The HVAC modes SHC runs a thermostat in: off and heating (heat_cool and auto
# while it does not say it cools). Any other mode (cool, dry, fan_only...) is the
# person's: no command goes to the device while it is in it, the heat source
# included. The one place that says which modes SHC handles: a future cooling
# would add its modes here and command them instead of leaving them alone.
MANAGED_HVAC_MODES: Final = frozenset({"off", "heat", "heat_cool", "auto"})
COOLING_ACTIONS: Final = frozenset({"cooling", "drying"})
