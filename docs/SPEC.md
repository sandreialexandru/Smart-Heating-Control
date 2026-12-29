# Smart Heating Control – specification

**English** | [Română](SPEC.ro.md)

*Step-by-step guide for every setting: [guide/README.md](guide/README.md).*

Smart Heating Control computes **one target per room** from the schedule, presence,
windows, weather and manual changes, and applies it to the heating devices.
Everything is configured from the UI (config flow, options flow and room
subentries); no YAML is needed.

The integration is built around **Generic Thermostat (GT)**: it uses the same
preset names and never changes how GT works – it only selects the preset that
fits. Rooms heated by other thermostats, TRVs or plain relays are supported too.

## Principles

- **One decision per room, recalculated continuously.** Any relevant change
  (person, zone, window, time, weather) triggers a reevaluation, not only the
  start of a time slot. A periodic check (default every 5 minutes) catches
  anything missed.
- **A fixed and explicit rule hierarchy** (section 12), so two rules never fight.
- **Every decision has a visible reason**: the *Decision* sensor of the room
  shows the winning rule and a text explaining it.
- **State survives restarts**: manual changes, vacation, the learned thermal model of every room.
- **Safe defaults**: without extra configuration the integration can neither let
  the house freeze nor overheat it.
- **Advanced options are optional** and stay off until enabled.

## 1. What is controlled

The unit is the **room** (heating zone). The configuration has two levels: one
entry for the **house** (people, zones, global mode, shared settings) and one
**room subentry** per room (devices, sensors, windows, schedule).

| Option | Default | Description |
| --- | --- | --- |
| Temperature unit | unit of Home Assistant | °C or °F per house, chosen first at setup and changed with *Reconfigure* (the values are converted). Inside, everything is kept in °C; each device is read and commanded in its own unit, so the house unit may differ from the one of Home Assistant |
| Heated by | Generic Thermostat | Generic Thermostat, other `climate` entities (TRVs, thermostats) or `switch` / `input_boolean` relays |
| Command (other thermostats) | temperature | Temperature / preset / on-off via `hvac_mode` |
| Heat by the room sensor | off | Temperature command only. The heat demand comes from the room sensors (required) with the cold and hot tolerance; while it lasts the TRVs get the temperature while heating (empty = maximum of the house; never below the target, never above the maximum of the house or of the TRVs), otherwise the target. Applies to every heat demand, frost protection included; not to the valve exercise or to devices turned off. A pause takes a boost left on the TRVs back to the target once |
| External temperature sensors | none | Not with Generic Thermostat (it regulates by its own sensor; saving the room form drops one chosen before). Used instead of the device sensor; several sensors → mean, minimum or median |
| Humidity sensor | none | Only for the mold risk alert (also with Generic Thermostat); one that measures outdoors is refused (on the weather entity's device, or on the outdoor sensor's device when it has no other temperature sensor) |
| TRV calibration | off | Offset calculated from the external sensor, or the external temperature written to the TRV input (in the unit of the TRV entity), from one step of the entity (with a small tolerance for floating point) and again unchanged every 30 min (a Sonoff TRVZB falls back to its own sensor after about 120 min without a value). Offset: at least 3 corrections in a row (or the limit) that did not move the reported temperature nearer to the change of the offset than to none, together ≥ 1 °C, start a probe: the offset goes back to its value before them; any report that follows it ends the probe (works, corrected again at once, not probed again until the room is loaded again); after 3 jumps unseen (back, forth, back; ≥ 10 min each, up to 60 min while the reading is exactly the same) the calibration of that TRV stops at the starting offset, alert *calibration_ignored* |
| Heat demand | `hvac_action` | Thermostats without `hvac_action` are handled like relays: they count as heating from the cold tolerance below their set temperature to the hot tolerance above it, and the optimal stop uses the cold tolerance as its comfort; the tolerances are asked for when a thermostat does not report `hvac_action` or is unavailable during the setup |
| Heat source | none | The boiler (or the relay that starts the heat source) when the rooms cannot start it themselves (TRVs, zone valves); switched on when enough rooms ask for heat (with minimum on/off times). Not offered when the whole-house zone is a Generic Thermostat or a relay (it starts the boiler itself; saving the form removes one saved before). A `climate` heat source runs while its `hvac_action` is heating, when it reports one |
| Heating | heat source running | A room heats (learning, heating time) only while its heat source runs: GT heating, the relay on, an on / off thermostat heating (`hvac_action`, once it reported heating; else on), and the *Heat source* too when set; with TRVs and no heat source, the demand of the TRV. While the heat source state is unknown no episode is used. With TRVs and a boiler started by a thermostat outside Home Assistant the learning is not reliable |
| Rooms needed | 1 | Number of rooms that must ask for heat to start the heat source. It has priority over optimal start: with more than 1, a room in optimal start waits until enough rooms ask for heat, so it may reach its target later |
| Keep the last TRV open | off (only with a heat source and a TRV room of it) | When no room asks for heat any more, the TRVs of the last room that asked (the one furthest below its target when several stop together; TRV rooms of the heat source only) get the maximum of the room (within the TRV's maximum; On / off: on; Preset: that temperature, then the preset again), so the leftover heat has a way through; the room asks for no heat meanwhile, keeps the target of its rule (reason *keep_open*) and its learning skips that time. Ends when another room asks, a stronger rule takes the room (window, manual change, pause, Off / Summer, out of season, cutoff, valve exercise, a day without a profile) or the room falls to its target minus the hysteresis |
| Heats from the heat source of the house | on (per room, only with a heat source) | Off for a room with its own heat (electric, heat pump): it does not start the heat source, does not count for the rooms needed and heats while its own device runs |
| Can start the house heat source | on (per room, only for a room of the heat source) | Off (only with a heat source, never the whole-house zone): a secondary room; its demand does not start the heat source nor count for the rooms needed (frost protection still starts it), is never the cold room of the room difference alert, it heats only while the source runs for other rooms (no-heat reason *secondary*) and its demand does not end the room kept open |
| Top up while the boiler runs | off (per room, TRVs or relays of the heat source) | While the heat source runs for other rooms, a room less than its cold tolerance below the target (not asking yet) gets its TRVs opened (the maximum of the room, as when kept open) or its relay on, up to its target (reason *top_up*); it asks for no heat meanwhile (never starts nor holds the source, not counted for the rooms needed), only with its circuit already open, not over a manual change, window, pause, mode Off / Summer, warm outside or the optimal stop; its learning skips that time; once topped up to its target it is not topped up again until it fell by the whole cold tolerance (it asks itself then) or its target changed (reaching the target by its own heating does not count); afterwards a TRV still heating inside the cold tolerance does not ask for heat; also for a secondary room, which then catches the heat while the source runs for others |
| Circuit relays | none | Pump or zone valve relays of the heating circuits; a room of the heat source picks one (*Circuit*). Without a heat source (zone valves wired to the boiler, which start it themselves): every room may pick one, and the relay is on while a room of it asks for heat (or for frost protection) and off at once when none does; *Rooms needed*, secondary rooms and the minimum times do not apply. The relay is turned on before the source starts for a room of it (not for a room waiting for the rooms needed, nor for a secondary room; frost protection does) and off after the source stops, or at once while another circuit keeps the source running. The source is not started for a room whose circuit is off or unavailable. In a pause the relays are not switched, except for frost protection (only those turned on for it are turned off again). A relay unavailable longer than the alert time is an important alert (*circuit_unavailable*) |
| Secondary heat source | none (only with a heat source) | A second heat source of the same rooms and circuits; only one runs, the other is kept off (a boosted thermostat at its idle temperature). The *Heat source* select chooses: `primary`, `secondary`, or `auto` (only with a criterion that can work). A choice by hand applies at once; an unavailable source is replaced by the other one (warning *source_unavailable_other*; both unavailable: *source_unavailable*). At a change the old one stops first, after its own minimum on time, then the new one starts, after its own minimum off time (each source keeps its own times). In a pause the sources are not switched, except for frost protection |
| Automatic choice of the source | none | `pv_surplus` (the PV sensor at or above its threshold), `cold` (the outdoor temperature below *Secondary source below*, −5 °C by default), `cheap_power` (the price at or below its low limit), `entity` (an on / off entity is on); on = the secondary source. The source changes once the criterion has stayed changed for the *Switching time* (15 min by default; 0 = at once); an unknown criterion keeps the source in use; while it waits to go to the source already running (heating for the chosen one, unavailable), that one is kept, and chosen once the criterion has held (not the chosen one back and again) |
| Room difference alert | off | Alert when a room stays colder than the target while others are warm (in the Alerts options, only with more than one room) |

## 2. Levels (presets)

The integration uses the **Generic Thermostat preset names**, each with a fixed
role in the rules:

| Preset | Applied automatically when |
| --- | --- |
| `home` | Someone is home and the schedule says `home` |
| `sleep` | Sleep slot of the schedule with someone home |
| `eco` | Nobody home, at least one person in the nearby zone |
| `away` | Everyone outside the nearby zones, or vacation |
| `comfort`, `activity` | No automatic role in the rules |
| `min_temp` of GT (not a preset) | Frost protection: window open, mode Off |

All GT presets remain available as presets: they can be chosen manually or used
in the schedule. The integration only selects the preset; it does not change any
functionality of GT.

The *nearby* choices are offered only when the house has nearby zones. For *nearby*
the default is the `eco` preset. Instead of the preset a **fixed
temperature** can be configured; the integration sends it to GT, which switches
to preset `none` by itself. With *Not above the schedule* (per room, unchecked
by default) the lower of the nearby level / temperature and the schedule
applies, so being in town at night does not heat more than being home.

Without Generic Thermostat the roles in the rules stay the same and the room
settings depend on the command:

| Command | Levels in the room settings |
| --- | --- |
| Preset | Each level picks one of the **thermostat's own presets** (read from the device). The thermostat keeps that temperature; the integration learns it for display. A level without a preset is reached by sending its temperature; a device still on the preset of another level (e.g. `away` after a vacation) is first put on `none`, if it has it. A device that keeps its preset when sent a temperature (window, no `off`) gets its preset again afterwards, with the temperature known for it. The hvac mode is not changed (presets may need `auto`). |
| Temperature | Configurable **names** and a **temperature** per level; the temperature is sent to the device. A device in `auto` (its own schedule) that has `heat` is put in `heat` once it holds the temperature sent and stayed in `auto` (one that leaves `auto` by itself gets no mode command; a return to `auto` not chosen in Home Assistant by a user is not a manual change, the target is sent again, and one that went back twice, each time within the hour after being put in `heat`, is left in `auto` until the room is reconfigured); one with only `auto` stays in it. A device on its schedule preset (`schedule`, `auto`, `program`, `programme`, `timer`) that has a `manual` preset is put on `manual` the same way, also before it took the temperature (some refuse it on their schedule). |
| On / off (`hvac_mode`) | Configurable **names** and a **temperature** per level; the device presets are not used, the integration switches it on and off around the level temperature. |

The temperatures set in the room settings can also be changed later from the
card or the number entities (one per level the integration controls). They are
set between the frost protection and the maximum temperature of the house.

## 3. Schedule

The schedule says which level is wanted while someone is home. Presence and the
other rules can lower it but never raise it.

```
workday: 00:00 sleep, 06:00 home, 22:00 sleep
weekend: 00:00 sleep, 08:00 home, 23:00 sleep
fri:     00:00 sleep, 06:00 home, 23:30 sleep
home_office: 00:00 sleep, 07:00 comfort, 23:00 sleep
```

| Option | Default | Description |
| --- | --- | --- |
| Profiles | workday + weekend | Any names; each with its days (all, workdays, weekend days and holidays, or chosen weekdays) and on / off, set in the card. Active profiles do not overlap (chosen weekdays only among themselves) |
| Profile selection | auto | Calendar event → active profile of the weekday → active profile of workdays / weekend days → active profile of all days → none: frost protection, with an alert |
| Workdays | Workday integration | Holidays come from the Workday integration (including future days) |
| Calendar | none | An event titled with a profile name selects that profile for the whole schedule day it covers part of (today and the next 7 days alike; read from the start of today, every hour and when the calendar changes); a preset name selects that level while the event runs |
| Schedule source | internal | Internal schedule or an existing HA **Schedule helper** |
| Optimal start | off | Start heating early so the next level is reached on time |
| Learned model | on with optimal start / stop | Per room: rise per hour = (h − c × outdoor) × q − k × (room − outdoor) + s × sun (c: the weather curve; sun: sin(sun elevation from the time and the Home Assistant location) × (1 − 0.75 × cloud cover^3.4), the cover from `cloud_coverage` of the weather entity or else its condition, hourly from the forecast for the predictions), q following the heating on / off with the inertia τ (dq/dt = (u − q) ÷ τ). h, c, k and s: weighted least squares of one equation per 30 minutes of measurements (heating or not), older stretches halved every 7 days, Huber weights beyond 2.5 × the usual prediction error (after 10 stretches), a tiny pull to the default; a negative loss → 0 and the rest fitted again; the curve only once the heating stretches have an outdoor standard deviation of at least 1 °C, and 0 when it would leave no heating at −20 or 20 °C; s only with a weather entity, once the sum of the squared mean sun signals is at least 1 and s is positive and at least 5 standard errors from 0, else 0. τ: the one of 0 / 10 / 20 / 30 / 45 / 60 / 90 / 120 / 180 / 240 min with the smallest prediction error. Stretches not used: window or door sensor open, heat source state unknown, valve exercise, outdoor temperature unknown in a house that has one, clouds unknown in daylight in a house with a weather entity, readings more than 20 min apart, outside the cold season (mode Off or Summer, outside the season). Used after 8 stretches with heating (mean q ≥ 0.5) and 8 without (mean q ≤ 0.2); until then 60 minutes per degree, no inertia. Without an outdoor source the loss is a constant (°C per hour) and no curve; adding or removing the source learns anew. Predictions: minute by minute simulation, at most 24 h. Learning saved before 2.6 (episodes) is discarded; that of the 2.6.0 betas is kept, with s from 0 |
| Maximum early start | 2 h (10 min – 24 h) | Limit of the optimal start. Once started, the optimal start continues until the change (the other rules can still override it) |
| Optimal stop tolerance | GT: cold tolerance; relays, heating by the room sensor and thermostats without `hvac_action`: the cold tolerance; others: 0 | The comfort kept by the optimal stop: how far below the current level the room may fall before the change |
| Maximum early stop | 30 min (5 min – 24 h) | Limit of the optimal stop; until the model is learned the lower level starts this early |
| Outdoor temperature of the optimal start / stop | automatic | With an hourly forecast of the weather entity: the time-weighted mean forecast of the period the start / stop runs (each value holds for its hour, the measured value until the next forecast hour), worked out again 3 times from the period found before; without a forecast covering the period: the outdoor temperature of now. The forecast is read every 30 minutes when the forecast cutoff or a room with optimal start / stop uses it |
| Optimal stop | off | Needs an outdoor temperature (sensor or weather; without one the saved outdoor values are dropped). Lower the level as early as the room can cool and stay in the comfort of the current level (the tolerance above); the cooling is learned from periods without heat demand, as a coefficient of the inside / outside difference; limited by a maximum; continues once started, cancelled (current level until the change) if the room falls below the comfort |
| Day boundary | 00:00 | For night shifts: when the schedule day changes |

## 4. Presence

The house presence has three states: **home / nearby / far**, plus optional
per-room occupancy.

| Option | Default | Description |
| --- | --- | --- |
| People | – | Which `person` entities count |
| Home rule | at least one | "At least one" or "everybody" home |
| Nearby zones | none | Zones (e.g. Bucharest) where the house state is *nearby* instead of *far* |
| Zones inside a nearby zone | automatic | A zone in the city (e.g. Office) also counts as nearby, computed from coordinates |
| Proximity | off | Distance and direction; preheat only when someone is coming home |
| Arrival threshold | 10 km or 20 min | Distance or travel time from which preheating starts |
| Departure delay | 10 min | Wait before the house state changes after the last person leaves |
| Arrival delay | 0 min | Wait before someone counts as arrived |
| Presence sensors | none | mmWave / motion / switches keep the house state *home* |
| Room occupancy | off | The room goes to eco after X minutes without occupancy (30 by default); it follows the schedule again after Y minutes of presence without a break (0 by default = at once; a shorter presence keeps eco and the count starts again); while the house is gone (far, nearby, Away, Vacation) it does not count: on the way back (arriving, vacation preheating) the room counts as occupied, and its count starts again when someone is home (#52) |
| Raise when occupied | off | Room choice instead of the line above: the schedule is for the empty room; someone present for X minutes without a break (5 by default) raises the room to a chosen level (home by default), only when that level is warmer than the schedule, the optimal start or the optimal stop; back to them Y minutes after the last presence (30 by default); nothing is kept over a restart (#105) |
| Guest mode | off | Forces *home*, with optional automatic expiry; wins over every vacation (mode, dates, automatic), which goes on when it is turned off |

`unknown` / `unavailable` person states are treated as "no change", never as a
departure.

## 5. Windows and doors

An open window lowers the room to frost protection or turns it off; when it
closes the room returns to whatever the rules say at that moment.

| Option | Default | Description |
| --- | --- | --- |
| Window sensors | none | Any of them open = open; one lost (unavailable, unknown) while open still counts as open for up to 5 min, then as closed |
| Open delay | 60 s | Ignore very short airing |
| Close delay | 30 s | Wait before resuming |
| Action | frost protection | Frost protection or off |
| Detect from temperature | off | A quick drop (e.g. 1 °C in 3 min) counts as an open window; a jump because a temperature sensor stopped or came back (or the device sensor took over) is not a drop: the detection starts again from the new value |
| Windows of other rooms | none | e.g. the balcony door of the living room also affects the hall |
| Alert after | 30 min | Notification while heating is relevant |
| Ignore above outdoor temperature | off | In spring/autumn airing does not lower heating |

## 6. Weather and season

Weather can turn heating off or adjust the target; it can never raise it above
what the schedule asks.

| Option | Default | Description |
| --- | --- | --- |
| Outdoor temperature | `weather` | Local sensor or the weather entity. The cutoff, the automatic season, the compensation and ignoring windows need one (the options form refuses them otherwise; saved without one: alert, and the automatic season counts as always on); no temperature from any configured source (sensor, else the weather temperature) for longer than the alert time: alert |
| Cutoff | 18 °C | Heating off when the average is at or above it; on again at or below cutoff − hysteresis (hysteresis 1 °C) |
| Average over | 6 h (at least 1 h) | Average, not the instantaneous value. Also how long an outdoor value stays valid: with no new value for this time the outdoor temperature is unknown (no cutoff, compensation or ignored windows, no learning episodes, no optimal stop) until the sensor or weather reports again |
| Heating season | always | Always, between dates (e.g. 10-15 → 04-15) or automatic |
| Automatic season | 3 days / 15 °C | Starts/ends after X consecutive days below/above the threshold (the X days before today; each day a time-weighted mean of the time covered, added up as the values come and saved, so a restart does not change it; a day without any value breaks the run) |
| Outdoor compensation | off | Small adjustment, e.g. +0.5 °C below −5 °C |
| Forecast | off | Needs a weather entity and the cutoff. Only the mean forecast of the next forecast hours (each value for its hour, the measured value until the next forecast hour), never a single hour. Heating off by the measured average and that mean at or below the resume temperature: the heating may run (rooms heat when they need it); above it: the heating stays off. Heating running and that mean at or above the cutoff: the heating is turned off earlier and stays off until the mean falls to the resume temperature (same hysteresis as the measured average; the state is saved) |
| Solar gain per room | off | Negative offset while the sun shines (needs the weather entity) |

## 7. Manual changes

A change made by a person (app, TRV, HA) is respected for a defined time; then
the integration takes control again.

| Option | Default | Description |
| --- | --- | --- |
| Detection | on | Changes made by the integration are told apart by their context, or because the device only reports the values the integration sent (also while the command to it still runs, also the values sent in the last 5 minutes and the temperature or preset shown before each command, until the device has shown the last value for 1 minute: an older value reported late, or once more after the new one, is recognised too) |
| Entity range | always | Temperatures sent to a thermostat stay within the *min_temp* / *max_temp* of its entity (Home Assistant refuses any other). Below its minimum the room is held at that minimum, with the alert *device_range_min* once; it ends when the entity shows a lower minimum |
| TRV limits | learned | A TRV that holds less than the temperature while heating / the valve exercise sent (at least the target) or more than frost protection / off sent (below the lowest level) holds its own Max / Min temperature: not a manual change, the next commands stay within it, alert, kept 24 h (not over a restart or reload). Learned only within 5 minutes of the command and only while the TRV has not shown the value sent; after that a different value is a manual change |
| Duration | configurable, universal | One rule for every manual change, including turning GT off: **fixed duration** (X hours) or **until the next reevaluation** triggered by a change (slot, presence, window, mode). The periodic check does not end it |
| Scope | room | Whole house only when rooms have their own valves; offered only with more than one room |
| Pause | – | Switch: no commands at all, no TRV calibration (frost protection and the maximum temperature still apply). A change made on the devices in a pause is no manual change: when the pause ends the decision is sent again. The heat source and the circuit relays are not switched, except for frost protection |
| Child lock | off | Manual changes are reverted immediately |
| Clear | – | Button per room and for the house |
| Card / service | – | A level or temperature set from the card or with `set_override` is sent only while the manual change applies (not in a pause, with a window open, in mode Off / Summer…), and stays on the devices for its whole time |
| After an interruption | – | When a higher rule changed the devices during a manual change (window, frost protection, mode), the manual value is set again once it ends: the card / service value, or what the person set on the device (mode, preset, temperature, relay on / off). The maximum temperature limits it for good |

## 8. Global modes

One select for the house: **Auto / Away / Vacation / Off / Summer**.

| Mode | What it does | Options |
| --- | --- | --- |
| Auto | Schedule + presence + every rule | – |
| Away | Nobody home, set by hand: `away` in every room until changed (no people needed; guest mode wins; no preheating) | – |
| Vacation | `away` in every room | Start and end dates (only an end: from now), preheat X hours before the end (default 4 h; the schedule applies even while everyone is far), automatic vacation after Y hours far away (offered only when the house has people; the preheating before the end of a planned vacation wins over it; it ends when someone is arriving and comes back only after another Y hours far away) |
| Off | Frost protection only (`min_temp` of GT) | – |
| Summer | Heating off | Automatic switch with the season (section 6) |

## 9. Energy and heat source protection

| Option | Default | Description |
| --- | --- | --- |
| Cold tolerance (`hysteresis`) | 0.3 °C (0.1 – 3) | Relays, on / off control, heating by the room sensor and thermostats without `hvac_action` (not with GT, which has its own tolerances): the heating starts at or below target − it. Also the top up band, the room kept open, the optimal stop comfort, the stop of the help of a second device and the frost protection by the room sensor |
| Hot tolerance (`tolerance_hot`) | the cold one (0 – 3) | Where the cold one decides a band: the heating stops at or above target + it; 0 stops at the target. Not saved: the cold one (the band of before). Not used at the frost protection (the cold one on both sides: no band of 0). Limits compared to the hundredth |
| Minimum on / off time | 0 / 0 min | Relays only (not with GT); counted from the last switch, also one made by hand; the room is evaluated again when it ends (also for the heat source of the house, whose own minimum on / off time is 0 / 0 min by default); inside the band the relay keeps its real state; a manual value set again after a window also waits for it |
| Use the learned inertia | on | Relays, on / off control and heating by the room sensor: once the room model is learned, inside the band the heating stops when the highest temperature ahead without heating (the heat already given) reaches target + hot tolerance, and starts when the lowest one ahead with heating (before the heat arrives) reaches target − cold tolerance; below the band it stops by the same rule, without counting the sun to come, and starts again when the highest temperature ahead no longer reaches the target (never at the frost protection); the top of the band and the minimum times stay the limits; `no_heat_reason` `inertia` with the expected temperature |
| Dynamic tariff | off | Lower by X °C above a price, preheat below a price |
| PV surplus | off | Raise by X °C with surplus |
| Statistics | on | Heating hours per room and for the house |
| Second device of a room | none (room option `second_devices`, at *Windows and other heat sources*) | A `climate` or a relay that SHC switches itself for this room (not a device of the room nor an `other_heat`), with two switches (at least one). *Instead* (not for plain radiators): while its condition holds (`pv_surplus`, `cheap_power`, `mild`, `cold`, `entity`; only those the house can use; *Switching time* 15 min; the select `auto` / `primary` / `secondary` forces it) it gets the room target (schedule, levels, optimal start / stop, presence, `room_users`, vacation, Away, a manual change made on it or from the card) plus *Degrees added* (0 – 3 °C, instead of the house PV adjustment, not on Away or frost, within frost .. max), and the room's own devices step back as for `other_heat` (no demand, never kept open or topped up, valve exercise postponed); not over a window, pause, mode Off / Summer, out of season, frost protection, or a manual change made on the room's own devices. *Help*: on at *X* below the target (1 °C), off at target − min(cold tolerance, X/2), optionally from the start of an optimal start, optionally only while a condition holds (without Instead). Fallback to the room's own heating: unavailable, turned off by hand (until the plan no longer wants it), cooling by hand, below its minimum, no room temperature for an on / off command, no `heat` mode (only auto / heat_cool: refused by the form too). Stays SHC's (in the set it turned on, kept over a restart) until it is seen off: unavailable or not taking the off, it is turned off when back, never taken as turned on by a person; removed from the room while on (also the relay or on / off thermostat of a room, or a deleted room), it is turned off once after the save, also in a pause, unless SHC still uses it elsewhere; a report in an unmanaged mode (cool, dry, fan) is no manual change. Commands as for the room's devices: held within half its step, late reports of older values (SentValues, 5 min, stable after 60 s) are no person; a command not taken is sent once more after the check delay (2 min), then not again for 30 min. On / off: the room target + 2 °C (within the house maximum) while on. Turned on by hand it counts as `other_heat`. Switched by the room temperature it keeps the minimum on / off times of the room; the child lock undoes a change on it while used; unavailable longer than the alert time: *device_unavailable*. Own heating time sensor; the room learning skips the time it heats; decision attribute `second_device`; its starts, stops and fallbacks kept (last 100, over restarts) for the panel History; card: chip under Now, buttons `Automatic | Main | Second` (only with Instead), an icon on folded rooms and tiles while it heats; panel Statistics: a row under its room, not in the shares |

## 10. Safety and resilience

| Option | Default | Description |
| --- | --- | --- |
| Frost protection | on | Lower limit, also in Off and Pause (GT: its minimum temperature); once heating, it continues until the device stops asking for heat. A room in frost protection starts the heat source on its own (no rooms needed, also while paused). TRV rooms with room sensors: decided from the room sensor (below frost protection until it + the cold tolerance; relays and on / off control: the cold tolerance on both sides), the TRVs get the maximum of the house (or the temperature while heating) meanwhile |
| Maximum temperature | 25 °C | Upper limit of every target: a level above it is sent as the maximum, a set point above it (manual change, pause) is lowered to it, a relay or hvac_mode room is turned off while the room is at it or above (manual change, pause; it is not turned on again to heat back up), the service and the card stay within it, and a thermostat that rounds to its step gets the step just below the maximum. Shown as the rule *Maximum temperature* |
| Sensor unavailable | device sensor | External sensor down → device sensor → eco (never above the schedule: a lower level, e.g. away, stays), with alert |
| Device unavailable | alert after 15 min | The other rooms keep working; also for the heat source (then not even frost protection can heat) |
| Command verification | on | Retry once after 2 min, then alert |
| A change on one thermostat | only that thermostat | With several thermostats: a temperature or a preset set on one stays on it, or (*the whole room*) becomes the room target sent to all, like a change from the card; off and a preset that is no level stay on that thermostat |
| Valve exercise | off | Weekly full opening of the TRVs, in every mode (also in summer and outside the season); a pause, a manual change or an open window postpones it to later the same day; it does not ask for heat and its period is not learned |
| Low battery | alert below 20 % | TRVs and sensors of the room |
| Mold risk | with a humidity sensor | Only for a room with a *Humidity sensor* and a house with an outdoor temperature (else no alert): coldest wall = outdoor + 0.70 × (room − outdoor) (DIN 4108-2), humidity there from the vapour of the room air (Magnus formula); never warmer than the room; a warning at ≥ 80 % for 60 min, ended below 75 %, kept while a value is unavailable; `surface_humidity` on the decision sensor |
| Restart | restore | Manual changes, vacation and learned data are kept (not the 30 minutes being measured). Not kept (restart or reload): the TRV limits learned from the device, learned again when met |
| Periodic reevaluation | 5 min | In addition to events |
| Invalid values | refused | A sensor value, attribute or saved value that is not a number (`nan`, `inf`) counts as unavailable or is dropped; a temperature sensor without a unit is read in the unit of the house. `set_override` refuses a temperature that is not a number and a duration outside 0.25–72 h (as in the form); the vacation entities refuse an end not after the start; a malformed `set_schedule` profile gives a clear error |
| One owner per device | form check | A thermostat or relay is controlled by one room only (in every house); the heat source is not a room device; the relay of a Generic Thermostat used by a room is neither a room device nor a heat source; the outdoor sensor is not a room temperature sensor. Sensors may be shared |
| Rooms needed | ≤ rooms | The form allows at most the number of rooms of the house that heat from the heat source; an alert when rooms are removed and fewer remain |
| Time | UTC inside | Durations (heating time, learning, manual changes, delays, vacation preheat) are real time, also across a DST change; the schedule, workdays and daily means use the local time. A schedule slot in the hour repeated at the end of summer time applies once (at its first occurrence); one in the hour skipped in spring starts when that hour ends (e.g. 03:30 → 04:00). |

## 11. Visibility

| Entity / interface | Shows |
| --- | --- |
| `sensor.<room>_decision` | Winning rule (enum) + reason, preset, schedule, next change, plan, time to the target, expected temperature at the change during an optimal stop, whether an optimal stop was cancelled, the next optimal start / stop (`next_estimate`: kind, change, preset, sent as preset or temperature, level temperature, minutes, start, outdoor temperature and its source, learned) |
| `sensor.<room>_target_temperature`, `sensor.<room>_room_temperature` | Target and room temperature, in the unit of the house |
| `sensor.<room>_heating_rate` | Minutes per degree with the heating on, at the room and outdoor temperatures of now (the model: heating, weather curve, sun gain, loss, inertia, heat reaching now, error, minutes per degree at −10 / 0 / 10 / 20 °C, learning progress) |
| `sensor.<room>_cooling_rate` | How fast the room falls now without heating, empty until learned (loss, inertia, tolerance) |
| `sensor.<room>_heating_time`, `sensor.<house>_heating_time` (`…_heating_runtime` when created before 2.3.18) | Total heating time (total increasing): a room while its heat source runs, the house while the heat source runs (without one, while a room heats) |
| `sensor.<room>_next_change` | Next scheduled change |
| `binary_sensor.<room>_heat_demand` | Whether the room asks for heat; the `heating` attribute tells if its heat source runs |
| `sensor.<house>_presence` | home / nearby / far |
| `select.<house>_mode` | Global mode |
| `select.<house>_scenario` | Scenarios (subentries: a name and the profiles to turn on in each of its rooms): shows the one whose profiles are all on, chooses one; problems told in Repairs |
| `select.<room>_schedule_profile` | The profile chosen last while it is on, else the one used today (attribute `today`); choosing one turns it on as in the card (rooms with their own schedule) |
| `number.*`, `button.*`, `switch.*` | Levels, clear overrides, reset learning (per room), guest mode, pause, child lock |
| Services | `set_override`, `clear_override`, `set_vacation`, `reevaluate`, `set_schedule` |
| Events | `advanced_climate_decision_changed` with room, old and new target and reason |
| Lovelace card | Room state and decision; chart in a window over the dashboard with 7 days of history and the next 12 h planned, opened on the last 24 h and the next 12 (temperature, the temperature predicted by the learned model, with the heating switched as the device does (the GT tolerances, the cold and hot tolerance, the learned inertia; the target held for thermostats that regulate by themselves), target, heating and the predicted heating, a line at every midnight), zoom from 20 minutes to 7 days, a navigation bar shown while the mouse or a finger is on the chart, sideways scrolling, values in an opaque box; schedule editable by dragging (5 minutes), copy of a day; time to the target or, during an optimal stop, the expected temperature at the change; the next optimal start / stop in the room details; chart with a degree grid, the target as a step line, the heating in its own lane, the outdoor temperature (measured and forecast) in its own band and the next optimal start / stop; why a room below its target does not heat; why the heating is off because it is warm (measured average or forecast mean), or that the forecast lets it run; a pause band with Resume and a guest band with End, every message in one shape (tinted band, icon, subject in bold); the alerts in the open room with a title and their number, the room outlined red or amber; learning status in the details; the origin of a manual change; links to the entities; heating time per day / week / month; compact mode (one tile per room); the room temperature as an arc between the frost protection and the maximum (display only); today's profile as a bar; buttons that open the room sections independently; house buttons (Pause and Guests switch directly, with a band at the top while on; Vacation opens its dates); an open room shows the level and the decision in its header and Now / Next next to the arc; a folded room one line (level and target, time to target or next change) and state icons of one size (heating, alerts, window, manual change, guest mode); the target as a line across the arc in the colour of its level (cut out of it; text colour for a manual change, outlined during an optimal start), the temperature now an open ring, the arc ending on the target within 0.3 °C; the ring in the colour of heat while the room heats (a halo on the big arc); the arc grey with the reason under the temperature while the room may not heat (window, pause, Off / Summer, out of season, warm outside); motion only on a change (the arc, the ring and the number to a new value, a chart drawn from the left when it opens, the panel room fading in, the statistics bars growing), none with reduced motion or off screen; rooms neutral, the level colour only on the arc; the chosen mode and scenario tinted with the accent; house values as a table with thin lines, two by two on a narrow card and in one row on a wide one; short labels on the room buttons; a ↑ / ↓ arrow on the arc while the room warms or cools (≥ 0.2 °C/h over 30 minutes); the learning as progress bars, then one tile per learned value; a legend that hides and shows each series; the expected sun in the outdoor band; the energy (high / low price, PV surplus by the limits of their adjustments) in a lane at the top until now; the time a manual change has left; the compact tile line: time to target while heating, else the next change; how an optimal start got to its level under Now (early with a tick until the time of the level, late beside the time to the target while it heats, then reached late while the level holds); in the statistics of the panel the last whole period against the one before for the same cold (heating hours per degree between the mean target and outside) and what SHC did (hours of the house under away, empty rooms, optimal stop, window open, from the house sensors) |
| Diagnostics | Configuration, the thermal model of every room (with the 24 inertia candidates and their errors), and the last 100 decisions |

## 12. Rule hierarchy

Rules are evaluated from the top down for every room; the first rule that
applies sets the level.

1. **Safety** – frost protection and maximum temperature, always applied: also
   to a manual change, in pause, to the `set_override` service and the card,
   and frost protection starts the heat source on its own
2. **Pause**; right under it, **a thermostat set to cool by hand** (every `climate` of the room that reports a state is in a mode outside `MANAGED_HVAC_MODES` – cool, dry, fan_only – or in heat_cool / auto with hvac_action cooling / drying): rule `device_mode`, no command at all (not even safety), over every mode of the house; no demand, no learning, valve exercise postponed, a manual change not marked interrupted. Whatever the rule, `_send` sends nothing to a `climate` in such a mode (a split next to a TRV), and a `climate` heat source in it is neither started nor stopped. The one place for a future cooling: `MANAGED_HVAC_MODES` and `unmanaged_mode` (util)
3. **Valve exercise** – in every mode, not with a window open
4. **Mode Off / Summer / out of season**
5. **Window open** (frost protection below the minimum of the thermostat entity: off, if it can be turned off); right under it, **another device heats the room** (room option `other_heat`, `climate` entities: heat mode counts, heat_cool / auto only with hvac_action heating / preheating / defrosting, unknown or unavailable keeps the last state known, nothing known after a restart = not heating): frost protection as for the window (off below the device), not adjusted, kept open or topped up, no learning, valve exercise postponed, a manual change set again after it (one until the next reevaluation ends when it starts or stops); reason `other_heat` with the entity; the card: Now without the name and a chip under it (name, mode, target, more-info; colour of heat), the icon of the entity when set (mdi) else mdi:heat-wave in Now, Details and History
6. **Manual change**
7. **Vacation** (a day without an active profile: frost protection, above `away`)
8. **Mode Away** – `away` (a day without an active profile: frost protection)
9. **Presence** – far → `away` (a day without an active profile: frost protection), nearby → `eco` (or the fixed temperature; with *Not above the schedule* the lower of it and the schedule), home → schedule
10. **Who uses the room** (room option `room_users`: persons, device trackers, switches, helpers, binary sensors; only while the house is home) – none of them home → `away` (rule `room_users`), one nearby → `eco` never above the schedule; the delays of the house, debounced per room and kept over a restart; unknown keeps the last state, nothing known = home; the presence sensors of the house do not count; a return restarts the occupancy count (as #52); no preheating on the way home per person
11. **Schedule** – with optimal start / stop and room occupancy

Final adjustments (outdoor cutoff, compensation, tariff, PV, solar gain) only
correct a heating target by a few tenths of a degree (never a frost protection:
mode Off or Summer, outside the season, a window, a day without a profile), and
the result always goes through the safety limits. The reason shown by the decision sensor is the
winning rule.

## 13. Glossary RO → EN

| Română | English |
| --- | --- |
| Casă / cameră | house / room |
| Program / profil / interval | schedule / profile / time slot |
| Prezență: acasă / aproape / departe | presence: home / nearby / far |
| Zonă apropiată | nearby zone |
| Fereastră deschisă | window open |
| Intervenție manuală | manual override |
| Durată fixă / până la următoarea reevaluare | fixed duration / until next reevaluation |
| Mod global: Auto / Plecat / Vacanță / Oprit / Vară | global mode: auto / away / vacation / off / summer |
| Pauză | pause |
| Antiîngheț | frost protection |
| Pornire / oprire anticipată | optimal start / optimal stop |
| Sezon de încălzire | heating season |
| Prag de oprire (temperatură exterioară) | outdoor cutoff |
| Câștig solar | solar gain |
| Viteză de încălzire / răcire | heating rate / cooling rate |
| Toleranța opririi anticipate | optimal stop tolerance |
| Unitatea de temperatură | temperature unit |
| Sursa de căldură | heat source |
| Cererea către centrală | heat demand |
| Mod oaspeți | guest mode |
| Motiv curent | decision reason |
| Mișcarea robinetelor | valve exercise |
| Reevaluare | reevaluation |
