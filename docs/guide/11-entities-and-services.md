# 11. Entities, services and automations

*[Română](11-entitati-si-servicii.ro.md) · [Contents](README.md)*

Entity names are given as in the English interface. IDs start with the name of
the house or the room, e.g. `sensor.bedroom_decision`.

## House entities

| Entity | Shows / does |
| --- | --- |
| *Mode* (select) | The mode: `auto`, `away`, `vacation`, `off`, `summer`. |
| *Scenario* (select) | The scenarios of the house: shows the one whose profiles are all on, chooses one (see [chapter 4](04-schedule.md#scenarios)). |
| *Heat source* (select) | Only with a secondary heat source: `auto` (only with a criterion), `primary`, `secondary`; attributes: `active` (the source in use), the entities and names of both, `criterion`, `switch_at` (when Automatic will change it). See [chapter 8](08-heat-source-and-energy.md#secondary-heat-source). |
| *Presence* (sensor) | `home`, `nearby`, `far`; attributes: the people, `arriving`, `guest_mode`, `vacation_active`, `vacation_suspended`, `vacation_preheating`, `pending`, `pending_since`. |
| *Pause* (switch) | The pause. |
| *Guest mode* (switch) | Guest mode (the house state stays *home*). |
| *Vacation start*, *Vacation end* (date and time) | The vacation period. An end before (or equal to) the start is refused, as with `set_vacation`. |
| *Heating season* (binary sensor) | Whether it is the heating season. |
| *Warm outside* (binary sensor) | Whether the heating is off because it is warm. |
| *Heat demand* (binary sensor) | Whether heat is asked for now. |
| *Heat demand gap* (sensor) | How far below its target the coldest room is among those that start the heat source now (a temperature difference, in the unit of the house); `0` when the heat source would stay off (no room asks, too few rooms ask, only a room kept open); unknown right after Home Assistant starts, until the first periodic check; unavailable while paused. Attributes: `room` (the room that sets it), `last_evaluation`. Read only: it changes no decision. For a heat source that can modulate (a flow temperature, a modulation level), the user decides how to use it; with a modulating source the rooms learn an average heating, as with a secondary heat source. |
| *Outdoor average* (sensor) | The outdoor average over *Average over* hours; attributes: the latest value, the cutoff reason (`cutoff_reason`: `measured`, `forecast_warm`, `forecast_cold`), the forecast mean (`forecast_mean`), the thresholds, the forecast, the expected sun signal every 15 minutes (`sun_forecast`, with a weather entity). |
| *Heating time* (sensor) | Total heating hours of the house. |
| *Time away*, *Time with empty rooms*, *Time in optimal stop*, *Time with a window open* (sensors) | Total hours the house was kept below its schedule by each rule (away, vacation or far; a room empty; the optimal stop; a window open), while at least one room was under it: the time of the house, not added up per room. Shown in the statistics of the panel. |
| *Clear manual changes* (button) | Clears the manual changes of every room. |
| *Clear vacation* (button) | Clears the vacation. |
| *Reevaluate* (button) | Works everything out again now. |

## Room entities

| Entity | Shows / does |
| --- | --- |
| *Decision* (sensor) | The rule deciding now (see below), with many attributes. |
| *Target temperature* (sensor) | The target, in the unit of the house. |
| *Room temperature* (sensor) | The room temperature used by the integration. |
| *Next change* (sensor) | The next schedule change; attributes: the next level, the profile. |
| *Heating rate* (sensor) | Minutes per degree with the heating on, at the room and outdoor temperatures now; attributes: the learned heating (`heating_per_hour`), weather curve (`weather_curve`), learned sun gain (`sun_gain`), heat loss (`loss_per_hour`), inertia (`inertia_minutes`), the heat reaching the room now, the minutes per degree at −10 / 0 / 10 / 20 °C, the learning progress (`hours_heating`, `hours_idle`, `hours_needed`) (see [chapter 7](07-optimal-start-stop-and-learning.md) and [How the integration learns](../learning.md#13-where-to-see-it)). |
| *Cooling rate* (sensor) | How fast the room falls now without heating (empty until learned). |
| *Heating time* (sensor) | Total heating hours of the room. |
| *Heat demand* (binary sensor) | Whether the room asks for heat; the `heating` attribute shows whether its source runs. |
| *Window open* (binary sensor) | Whether a window counts as open now. |
| *Manual change* (binary sensor) | Whether a manual change is active. |
| *Child lock* (switch) | The child lock. |
| *Clear manual change* (button) | Clears the room's manual change. |
| *Reset learning* (button) | Forgets the room's learning; the room learns again within about a day. |
| *Second device* (select) | Only with a second device used *Instead*: *Automatic* (the condition decides), *Main heating* or *Second device*. Attributes: `in_use` (`instead`, `help` or empty), `criterion`, `switch_at` (when Automatic will switch) (see [chapter 8](08-heat-source-and-energy.md#second-device-in-a-room)). |
| *Heating time of the second device* (sensor) | Only with a second device: its heating hours, apart from the room's own. |
| *Schedule profile* (select) | The profile chosen last while it is on, else the one used today (attribute *Used today*: the profile used today); choosing one turns it on (see [chapter 4](04-schedule.md#the-profile-select)). Only for rooms with their own schedule. |
| *Level Home* … *Level Activity*, *Nearby temperature* (numbers) | The level temperatures, only for rooms without Generic Thermostat. A level with its own name appears as *Level "name"*. In steps of 0.1 (also in the room options and the temporary target of the card): a room regulated by its sensor uses the value as it is; a thermostat rounds it to its own step (many TRVs use 0.5, so 19.8 becomes 20.0 there); one that tells its step (`target_temp_step`) holds the target within half of it, so it is neither a manual change nor sent again. |

### States of the *Decision* sensor

| State | Means |
| --- | --- |
| `starting` | The integration is still starting |
| `frost_protection` | Frost protection |
| `maximum_temperature` | Maximum temperature |
| `pause` | Pause |
| `mode_off` | Mode Off |
| `summer` | Mode Summer |
| `out_of_season` | Outside the heating season |
| `valve_exercise` | Valve exercise |
| `window_open` | Window open |
| `other_heat` | Another device heats the room |
| `device_mode` | A thermostat set to cool (dry, fan only) by hand: left alone |
| `manual_override` | Manual change |
| `vacation` | Vacation |
| `house_away` | Mode away |
| `presence_far` | Everybody is far |
| `presence_nearby` | Nobody home, someone nearby |
| `room_users` | Others are home, nobody the room is used by (room option *Used by*) |
| `room_unoccupied` | Room unoccupied |
| `room_occupied` | Room occupied (*Raise when occupied*) |
| `sensor_fallback` | Temperature sensors unavailable |
| `schedule` | The schedule |
| `optimal_start` | Optimal start |
| `optimal_stop` | Optimal stop |
| `outdoor_cutoff` | Warm outside |

### Useful attributes of the *Decision* sensor

| Attribute | Contains |
| --- | --- |
| `reason`, `reason_key`, `reason_params` | The reason (English text, and the key with parameters for translation) |
| `preset`, `target_temperature`, `current_temperature` | The level, the target, the room temperature |
| `offsets` | The active adjustments |
| `energy` | The price and PV surplus sensors with the limits of their adjustments (`price`: `entity`, `high`, `low`; `pv`: `entity`, `threshold`), for the chart; empty without them; not kept in the history |
| `profile`, `next_change`, `next_preset`, `plan` | Today's profile, the next change, the plan of the next hours |
| `time_to_target` | Minutes to the target |
| `temperature_trend` | 1 while the room warms, −1 while it cools, 0 when steady or not known yet: at least 0.2 °C per hour over the last 30 minutes |
| `next_estimate` | The next optimal start / stop: `kind`, `at`, `preset`, `minutes`, `starts_at`, `started_at`, `outdoor`, `outdoor_source`, `learned`, `sent_as`, `temperature` |
| `optimal_start_max` | The longest optimal start of the room in minutes; empty when the optimal start is off |
| `optimal_stop_max` | The longest optimal stop of the room in minutes; empty when the optimal stop is off |
| `integration_version` | The version of the integration; the card and the panel ask for a page reload when it differs from the code they run |
| `stop_forecast` | The expected temperature at the change, during an optimal stop |
| `humidity` | With a humidity sensor: the humidity of the room (%) |
| `surface_humidity` | With a humidity sensor and an outdoor temperature: the humidity at the coldest wall (%), for the mold risk alert ([chapter 9](09-windows-manual-safety.md)) |
| `optimal_stop_cancelled` | Whether the optimal stop was cancelled |
| `no_heat_reason` | Why a room below its target does not heat |
| `override`, `hold_until` | The active manual change and until when the current plan holds |
| `advance`, `can_advance` | The schedule moved on early (the change it skipped and its level), and whether *Next* is offered now |
| `alerts` | The room's alerts |
| `window_open`, `presence`, `heat_demand`, `heating` | The current states |
| `second_device` | Only with a second device: `entities`, `use` (`instead`, `help` or empty), `why` (`criterion`, `chosen`, `help`, `optimal_start`), `using`, `fallback` (why the room's own heating heats although the second device is wanted: `unavailable`, `off_by_hand`, `cooling`, `below_minimum`, `no_temperature`), `target`, `heating`, `instead`, `help`, `choice`, `options`, `criterion`, `criterion_on`, `switch_at`, `runtime_hours`; not kept in the history |

## Services

The room is picked with `room` (name or id) or with `entity_id` (any entity of
the room or its thermostat). With several houses, the house services need
`config_entry_id`. A service for several rooms (`room` and `entity_id`
together) checks them all first: if one is refused, none is changed.

### `advanced_climate.set_override`

Sets a level or a temperature as a manual change.

| Field | What it is |
| --- | --- |
| `room` / `entity_id` | The room |
| `preset` | The level (e.g. `comfort`); spaces around it and capitals do not matter |
| `temperature` | The temperature, in the unit of the house |
| `duration_hours` | Hours, between 0.25 and 72 (as in the house options); empty = the configured rule for manual changes |

Give either `preset` or `temperature`. The temperature is limited between the
frost protection and the maximum. A temperature that is not a number (`nan`,
`inf`) and a duration outside 0.25–72 hours (0 or negative included) are
refused with an error.

```yaml
action: advanced_climate.set_override
data:
  room: Living room
  temperature: 23
  duration_hours: 3
```

### `advanced_climate.clear_override`

Back to automatic (every room, when no room is given; a room that does not exist gives an error): the manual changes end, and so does a schedule moved on early (*Next*).

### `advanced_climate.advance_schedule`

Moves the schedule of a room on to its next level now, until that change comes
(see [chapter 4](04-schedule.md#next-now)); `cancel: true` goes back to the
schedule. A room that does not follow its schedule now (another rule, a
calendar level, an optimal start or stop, no next level) gives an error, and
then no room is changed.

| Field | What it is |
| --- | --- |
| `room` / `entity_id` | The room |
| `cancel` | `true`: back to the schedule as it is |

```yaml
action: advanced_climate.advance_schedule
data:
  room: Living room
```

### `advanced_climate.set_vacation`

Sets the vacation period; empty values clear it.

```yaml
action: advanced_climate.set_vacation
data:
  start: "2026-12-20 08:00:00"
  end: "2026-12-27 18:00:00"
```

The end must be after the start.

### `advanced_climate.reevaluate`

Works out every room again now.

### `advanced_climate.set_schedule`

Replaces the schedule of a room: `schedule` (the text) or `profiles` (an object:
profile → list of time and level), optionally `profile_days` (the days and on /
off of every profile). Not for rooms with a Schedule helper (edit the helper
instead). Malformed `profiles` give a clear error, e.g. *Profile "workday":
every slot needs "time" and "preset"*.

`profiles` example:

```yaml
action: advanced_climate.set_schedule
data:
  room: Office
  profiles:
    workday:
      - {time: "00:00", preset: sleep}
      - {time: "07:30", preset: home}
```

```yaml
action: advanced_climate.set_schedule
data:
  room: Office
  schedule: |
    workday: 00:00 sleep, 07:30 home, 18:00 sleep
    weekend: 00:00 sleep
```

## The event `advanced_climate_decision_changed`

Fired every time a room changes its decision, with `room`, `old_rule`, `rule`,
`old_target`, `target`, `reason`.

**Automation example**: a notification when a room goes to open window.

<!-- {% raw %} -->
```yaml
triggers:
  - trigger: event
    event_type: advanced_climate_decision_changed
    event_data:
      rule: window_open
actions:
  - action: notify.mobile_app_phone
    data:
      message: "Window open in {{ trigger.event.data.room }}"
```
<!-- {% endraw %} -->

## More automation examples

**Guests**: guest mode on (it turns off by itself after *Guest mode turns off
after* hours, if you set a value).

```yaml
actions:
  - action: switch.turn_on
    target:
      entity_id: switch.home_guest_mode
```

**Summer mode on 1 May** (if you do not use the between-dates or automatic
season):

<!-- {% raw %} -->
```yaml
triggers:
  - trigger: template
    value_template: "{{ now().month == 5 and now().day == 1 }}"
actions:
  - action: select.select_option
    target:
      entity_id: select.home_mode
    data:
      option: summer
```
<!-- {% endraw %} -->

**Comfort in the bathroom while you shower**, started by a button:

```yaml
actions:
  - action: advanced_climate.set_override
    data:
      room: Bathroom
      preset: comfort
      duration_hours: 1
```

**A room that is usually 16 °C, and 22 °C while it is used.** The room has a
schedule with one start at 00:00 on the level *Home*, set to 16 °C in
*Levels*. The integration has no climate entity of its own (it commands your
thermostats, it does not replace them): the temperature is changed with its
actions. In the automation editor: *Add action* → search **Smart Heating
Control**.

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.office_occupancy
    to: "on"
    id: "in"
  - trigger: state
    entity_id: binary_sensor.office_occupancy
    to: "off"
    for: "00:15:00"
    id: "out"
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: "in"
        sequence:
          # 22 °C for at most 4 hours (it goes back to 16 °C by itself)
          - action: advanced_climate.set_override
            data:
              room: Office
              temperature: 22
              duration_hours: 4
      - conditions:
          - condition: trigger
            id: "out"
        sequence:
          # Back to the schedule (16 °C)
          - action: advanced_climate.clear_override
            data:
              room: Office
```

A script with the same action is an entity (`script.*`) too: put it on a
dashboard as a button, or start it by voice.

## Diagnostics

On the integration page, **⋮ → Download diagnostics** gives the configuration,
the learning of every room (`thermal_model`: the learned numbers and the 24
inertia candidates with their errors, without and with walls), how its last optimal starts ended (`optimal_starts`:
the minutes predicted and the real ones) and the last 100 decisions of every room. Useful
when you report a problem. Personal data is left out (shown as `**REDACTED**`):
the alert recipients, the people and where they are, the nearby zones, the
distance and travel-time sensors and the text of the calendar event.

## Debug log

The diagnostics show what SHC decided; the debug log also shows what it sent and
what the devices answered. On the integration page: **⋮ → Enable debug logging**,
wait until the problem happens, then **⋮ → Disable debug logging**: Home Assistant
downloads the log. The lines of SHC start with
`custom_components.advanced_climate` and tell:

- what each room decides and when it asks for heat, with the temperatures;
- every command sent to a thermostat, TRV, relay, calibration entity, circuit or
  heat source, before it is sent (one that fails is told apart);
- what the device reports afterwards (mode, preset, target, whether it heats),
  and whether the change was taken as a manual one.

The log is of the whole Home Assistant: look through it before you post it.
