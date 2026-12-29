# 3. Rooms

*[Română](03-camere.ro.md) · [Contents](README.md)*

A **room** is a heating zone with its devices. It is added on the integration
page with **Add room** and changed with **⋮ → Reconfigure room**. The *Whole
house* zone (made with the house) is changed the same way.

The form has several steps. Steps and fields that do not apply to your kind of
heating are skipped.

## Which kind of heating to pick

| You have… | Pick under *Heated by* | Command |
| --- | --- | --- |
| A **Generic Thermostat** for the room | Generic Thermostat | – (GT keeps its presets, the integration only picks them) |
| **TRVs** (thermostatic radiator valves) | Other thermostats / TRVs | usually *Temperature* |
| A **smart thermostat** with its own presets | Other thermostats / TRVs | *Preset* |
| A thermostat you only want to turn on / off | Other thermostats / TRVs | *On / off (hvac mode)* |
| A **relay** (smart plug, Shelly / Sonoff relay, `input_boolean`) that turns a heater or boiler on directly | Switch (relay) | – (the integration switches it itself) |
| **Plain radiators** without valves on the boiler of the house (no TRV, no relay), and a temperature sensor | Switch (relay), with no relay | – (the room starts the boiler by its sensor) |

## Step 1: Room

| Field | What to do |
| --- | --- |
| **Name** | The name of the room, e.g. "Bedroom". |
| **Area** | Optional, links the room to a Home Assistant area. |
| **Picture** | A picture in the corner of the open room, in the card and in the panel: one that comes with the integration or, with *From the media*, an image of your own, chosen in the next step. *No picture* by default ([The picture of a room](10-card.md#the-picture-of-a-room)). |
| **Heated by** | The kind of heating, from the table above. |

## Step 2: Devices

| Field | What to do |
| --- | --- |
| **Thermostats** | The thermostats of the room (for Generic Thermostat and other thermostats / TRVs). Several thermostats in one room all get the same command, e.g. two TRVs on two radiators of the living room. |
| **Switches (relays)** | The relays that heat the room (only for *Switch*). Empty, with *Heats from the heat source of the house* on: plain radiators without valves, see below. |
| **Command** | Only for other thermostats / TRVs, see below. |
| **Heat by the room sensor** | Only for other thermostats / TRVs with the *Temperature* command (otherwise *Heating by the room sensor works only with the Temperature command*), see step 3. Not the same as *Heat by the room sensors* of the whole-house zone, which does the same for a thermostat that heats the whole home. |
| **Heats from the heat source of the house** | Only when the house has a *Heat source* (on by default). On: the room's radiators are on the boiler; the room starts the boiler when it asks for heat and heats only while the boiler runs. Off: the room has its own heat (electric heater, heat pump, air conditioner); it does not start the boiler, does not count for *Rooms needed* and heats while its own device runs. |
| **Can start the house heat source** | Only for a room that heats from the heat source of the house, on the next step (on by default). Off: a secondary room; it never starts the boiler for itself, its devices open while it is below its target, so it takes heat only while the boiler runs for another room (frost protection still starts the boiler). See [chapter 8](08-heat-source-and-energy.md). |
| **Top up while the boiler runs** | Same step; only for TRVs or relays (not a Generic Thermostat). Off by default. While the boiler runs for other rooms, the room heats up to its target when it is only a little below it (less than its cold tolerance), so the boiler starts less often. See [chapter 8](08-heat-source-and-energy.md). |
| **Circuit** | Only when the house has *Circuit relays*, on the same step (without a heat source, on its own step after the devices). The heating circuit of the room (its pump or zone valve relay). Empty: the room has no circuit. See [chapter 8](08-heat-source-and-energy.md#heating-circuits). |

At least one device must be picked (otherwise *Select at least one device*),
except for plain radiators.

**Plain radiators without valves.** Radiators with no TRV and no relay, on the
boiler of the house, with a temperature sensor in the room (often the living
room next to TRV rooms). Pick *Switch (relay)*, leave *Switches* empty and keep
*Heats from the heat source of the house* on. The room then:

- asks for heat by its sensor, with the tolerances and the *On / off control*
  settings, as a relay room, and starts the boiler (unless it is a secondary
  room), opening its circuit if it has one;
- heats whenever the boiler runs (and its circuit is open), also for other
  rooms: its learning and heating time count all of it;
- cannot stop the heat while the boiler runs for other rooms, so it may go above
  its target; with a window open the boiler is not started for it, but its
  radiators still heat if the boiler runs for another room;
- is not topped up, kept open or exercised: it has nothing to command.

Without a heat source in the house, or with *Heats from the heat source of the
house* off, a relay is needed (*Without a relay the room needs the heat source
of the house*). A temperature sensor is needed on the *Sensors* step.

**A device is controlled by one room only.** The form refuses a thermostat or a
relay that another room already controls (in any house), the heat source of a
house, and the relay of a Generic Thermostat used by another room (also the
relay of a Generic Thermostat you pick here, if it is used elsewhere). Two
integrations, or two rooms, sending opposite commands to the same device would
fight. Sensors (temperature, window, occupancy) may be shared by several rooms.

### Command for other thermostats

| Command | What the integration does | Suits |
| --- | --- | --- |
| **Temperature** | Sends the temperature of every level (e.g. 21 °C for `home`). The thermostat keeps it. A TRV found in *auto* (its own schedule, e.g. the one stored in Zigbee2MQTT) is put in *heat* once it took the temperature and stayed in *auto*, so its schedule no longer changes the target. A thermostat that leaves *auto* by itself when a temperature is set (Netatmo, Tado) gets no mode command, nor does one that shows *auto* with its preset on `manual` (it keeps the temperature); a return to *auto* that is not chosen in Home Assistant (the device goes back by itself, whenever: some Tuya TRVs at once, Netatmo or Tado when their manual time ends) is not a manual change, the target is sent again; one that went back twice, each time within the hour after being put in *heat* (e.g. TRV602Z), is left in *auto* until the room is reconfigured; a device with only *auto* stays in it. *Auto* pressed on the device itself is taken the same way; a temperature changed on it stays a manual change. The same for a thermostat on its schedule preset (`schedule`, `auto`, `program`, e.g. Aqara, Tuya, Moes) that has a `manual` preset: it is put on `manual` (also when it refuses the temperature on its schedule). One on its schedule preset without a `manual` one (Netatmo) first gets the temperature and is put in *heat* only when it stays on its schedule. | Most TRVs |
| **Preset** | Every level uses a preset of the thermostat, with the temperature set in the thermostat. A level without a preset gets its temperature, and the thermostat is first taken off the preset of the level before (e.g. *away* after a vacation), when it has *none*. The mode of the thermostat is left as it is (some presets need *auto*). Not for thermostats whose presets are for the whole home, such as Tado: *home* there follows the schedule in the Tado app and *away* switches every room, so use *Temperature*. | Thermostats with well set presets |
| **On / off (hvac mode)** | The thermostat is turned on and off; the integration keeps the temperature, from the room sensor. Turned on, or found on already, it also gets the maximum of the room (when its own target is another), so its own target does not close it before the room is warm; once each time it is on (one that keeps its own limit is not sent it again), and one on its schedule preset with a `manual` preset is put on manual first. Its heating time follows what it reports (`hvac_action`: heating), once it reported heating at least once, else the time it is on. | Simple thermostats or ones with a badly placed sensor |

## Step 3: the command settings

### Relay or *On / off*: **On / off control**

| Field | Default | What it does |
| --- | --- | --- |
| Cold tolerance | 0.3 °C (0.1 – 3) | Starts at target − cold tolerance. With a chosen target of 21 °C and 0.3: at 20.7 °C. |
| Hot tolerance | the cold tolerance (0 – 3) | Stops at target + hot tolerance; 0 stops at the target. With 21 °C and 0.3: at 21.3 °C; with 0: at 21 °C. |
| Minimum on time | 0 min (0 – 60) | The shortest time it stays on. 0 = no wait. Set a few minutes for a relay that starts a boiler without its own anti-cycling, or to spare a mechanical relay. |
| Minimum off time | 0 min (0 – 60) | The shortest pause between two starts. 0 = no wait. |
| Use the learned inertia | on | Once the room has learned how slowly its heating reacts, the heating stops a little early when the heat already given would take the room to the top of the band, and starts a little early when the room would fall to the bottom of the band before the heat arrives. Off: only the tolerances decide. |

The minimum time counts from the last switch, **also one made by hand**. When it
ends, the room is checked again at once. Inside the band (in the example
between 20.7 and 21.3 °C) the relay stays as it is: if you turned it
off, it stays off. Only *Use the learned inertia* switches inside the band,
and only by what the room learned; at 21.3 °C the relay always stops. Below the
band it heats, unless the heat already given is enough to take the room to its
target (a floor that still warms it for hours).

**Example** (cast iron radiators, learned inertia 60 minutes, target 21 °C):
with the band alone the heating stops at 21.3 °C and the hot radiators take the
room to about 21.6 °C. With the learned inertia it stops at about 21.1 °C and
the room peaks at about 21.3 °C. Details and simulations in
[chapter 7](07-optimal-start-stop-and-learning.md#starting-and-stopping-by-the-inertia).

### *Temperature* or *Preset*: **Thermostat**

Shown only when the thermostat does not report when it heats (`hvac_action`)
or is unavailable during the setup; otherwise this page is skipped.

**When the room asks for heat.** With the *Temperature* command, a room whose
TRV (or thermostat) reports `hvac_action` asks for heat, and starts the boiler,
while the TRV says it heats. The room sensor is shown, written into the TRV with
the *TRV calibration* and learned from, but it does not decide, and the
tolerances are not used. A TRV that keeps heating above its target keeps the
boiler running. To have the room sensor decide, with the tolerances, turn on
*Heat by the room sensor* (below).

| Field | Default | What it does |
| --- | --- | --- |
| Cold tolerance, Hot tolerance | 0.3 °C, the cold one | Only when the thermostat does not report when it heats (`hvac_action`) or is unavailable during the setup. It then counts as heating from the cold tolerance below its set temperature up to the hot one above it, like a relay. Used for the heat demand, the boiler, the heating time, the learning; the cold one also as the tolerance of the optimal stop. |

### *Temperature* by the room sensor: **Heating by the room sensor**

With this option the *Thermostat* page is not shown: the optimal stop tolerance
is not used, the cold tolerance takes its place.

A TRV measures the temperature next to the radiator, which is warmer than the
room, so it may close before the room is warm. With *Heat by the room sensor* the
room sensor decides instead, and the TRV is kept open while the room
needs heat:

- the room **asks for heat** at target − cold tolerance and stops at target +
  hot tolerance, measured by the **room temperature sensors** (required, see step 5);
- while it asks for heat, the TRVs get the **Temperature while heating**; the rest of
  the time they get the **target**, so the TRV closes by itself and keeps the
  room even when Home Assistant is down.

| Field | Default | What it does |
| --- | --- | --- |
| Temperature while heating | empty = the maximum temperature of the house | Sent to the TRVs while the room asks for heat. Between the frost protection and the maximum of the house; never below the target and never above the maximum of the TRVs. |
| Cold tolerance, Hot tolerance | 0.3 °C (0.1 – 3), the cold one (0 – 3) | The band of the heat demand, as for relays. |
| Use the learned inertia | on | As for relays: once learned, the heating ends a little early when the heat already given would take the room to the top of the band, and starts a little early when the room would fall to its bottom first. |

**Example** (the values chosen in the form): target 20 °C, cold and hot
tolerance 0.2 °C, maximum of the house 25 °C, temperature while heating empty. At
20 − 0.2 = 19.8 °C in the room the TRVs get 25 °C; at 20 + 0.2 = 20.2 °C they get
20 °C again. Between 19.8 and 20.2 °C it stays as it was, or, with the learned inertia, ends or
starts early by what the room learned.

It applies to every heat demand, also to frost protection. Without this
option, a TRV room with temperature sensors gets the higher temperature for frost protection only
(see [chapter 9](09-windows-manual-safety.md#frost-protection)). With the
valve exercise, a window open with *Turn off*, or mode Off with devices that
turn off, there is no higher temperature. In a **pause** nothing is sent, except
that a higher temperature left on the TRVs is taken back to the target once, so
no TRV stays high while nothing regulates it. The card shows it in *Details* as
*By the room sensor*.

### Generic Thermostat

No step: Generic Thermostat has its own tolerances (`cold_tolerance`,
`hot_tolerance`) and its own minimum cycle.

## Step 4: Levels

The *nearby* fields appear only when the house has nearby zones. With a Generic
Thermostat and no nearby zones, the step has nothing to ask and is skipped.

| Field | What to do |
| --- | --- |
| **When nobody is home but someone is nearby** | *Eco preset* (uses the `eco` level) or *Fixed temperature* (a temperature chosen on the next page; with Generic Thermostat the preset becomes `none`). |
| **Not above the schedule** | Unchecked by default. Checked: when the schedule is lower than the nearby level or temperature, the schedule applies. Example with chosen values: nearby 20 °C, the schedule asks for `sleep` 18 °C at night → 18 °C. Unchecked → 20 °C. |

The rest of the step depends on the kind:

- **Generic Thermostat**: nothing else. The level temperatures are the ones set
  in Generic Thermostat (`home_temp`, `sleep_temp`, `eco_temp`, `away_temp`,
  `comfort_temp`, `activity_temp`).
- **Command *Preset***: for every level you pick the **thermostat preset** (the
  list shows the presets found on the device) and a **temperature**. The
  thermostat keeps the preset's temperature. If the thermostat has no preset
  for a level, leave the field empty and the level's temperature is sent.
- **Command *Temperature*, *On / off* and relays**: for every level a **name**
  (how it appears in the schedule and the card; you may keep the default name)
  and a **temperature**. A name cannot be the internal name of another level
  (`home`, `sleep`, `eco`, `away`, `comfort`, `activity`, `frost`): the schedule
  uses those names, so it would read the wrong level.

Default temperatures: `home` 21, `sleep` 18, `eco` 17, `away` 12, `comfort` 22,
`activity` 20 °C. They can be between the frost protection and the maximum
temperature of the house and can be changed any time from the card or from the
room's number entities. Two levels cannot have the same name. A name may use any
letters (also with accents), digits, spaces, `_` and `-`, but not `,` `:` or `#`,
which the schedule format uses.

**Names example.** For an office you may call `home` "Work" and `sleep`
"Closed". In the schedule you then write `07:00 Work, 19:00 Closed`, and the
roles stay the same: "Work" is still the `home` level.

### The **Nearby** page (only with *Fixed temperature*)

| Field | Default | What it does |
| --- | --- | --- |
| Fixed temperature when nearby | 17 °C | Sent while nobody is home and someone is nearby. Can be changed from the card. |

## Step 5: Sensors

| Field | What to do |
| --- | --- |
| **Temperature sensors** | Not shown with Generic Thermostat: GT keeps the temperature by the sensor of its own configuration, and the integration uses that one too (another sensor is changed in the GT settings). Sensors in the room: they give the room temperature. Empty = the thermostat sensor. They decide when to heat for relays and with the *On / off* command; with the *Temperature* or *Preset* command the thermostat decides, by its own sensor, unless *Heat by the room sensor* is on ([step 3](#temperature-or-preset-thermostat)). **Required for relays**, which have no sensor (otherwise *Relays need a temperature sensor of the room*), and for heating by the room sensor (otherwise *Heating by the room sensor needs a temperature sensor of the room*). The outdoor sensor of a house is refused. A sensor that reports no unit is read in the unit of the house. |
| **TRV calibration** | Only for TRVs and only with a room sensor (otherwise *TRV calibration writes the room temperature into the TRV, so it needs a temperature sensor of the room*). *Offset*: corrects the TRV sensor. *External temperature input*: writes the room temperature into the TRV (if it has that input). *Off* otherwise. |
| **Occupancy sensors** | Motion / presence sensors of the room: when the room is empty for a while it goes to `eco` even if someone is home. Empty for rooms that should only follow the schedule. |
| **Used by** | People, or switches / helpers that are on while the room is used (guests, a winter garden), the room is heated for. Empty = for everyone, as the rest of the house. Not offered on the whole-house zone. See [chapter 5](05-presence.md#who-uses-a-room). |
| **Humidity sensor** | Only for the **mold risk alert**: the humidity of the room, with the outdoor temperature of the house, gives the humidity at the coldest wall (see [chapter 9](09-windows-manual-safety.md#mold-risk)). Without it, or without an outdoor temperature (sensor or weather entity), no mold alert is sent. Also shown with Generic Thermostat. A humidity sensor that measures outdoors is refused: one of the device of the weather entity, or of the device of the outdoor sensor when that device has no other temperature sensor (an outdoor sensor; a gateway with indoor sensors too is accepted). |

The second form, **Sensors: details**, appears only when needed:

| Field | Default | When | What it does |
| --- | --- | --- | --- |
| Several sensors | Average | with several temperature sensors | *Average*, *Minimum* (the coldest) or *Median*. |
| Calibration entities | – | with calibration | The TRV number entities (offset or external temperature). The integration finds the TRV of every entity by itself (same device). Required: without them the calibration would do nothing. |
| Cold tolerance | 0.3 °C (0.1 – 3) | TRVs with a room sensor or *Top up while the boiler runs*, when no earlier page asked for it | Below the frost protection the TRVs are opened, until frost protection + it. With *Top up*, the room is topped up while it is less than this below its target. Only the cold tolerance: the hot one is not used here. |

**Calibration example** (chosen values). The TRV says 22 °C (it sits next to the
radiator), the wall sensor says 20.5 °C, and the TRV offset is 0 now. With
*Offset*, the integration adds the difference 20.5 − 22 = −1.5 °C to the current
offset, so it writes −1.5 °C, and the TRV "sees" the real room temperature. The
offset is adjusted at most every 10 minutes, the external temperature at most
every 5 minutes, and nothing in a pause. A change is written from one step of
the entity (usually 0.1 °C). The external temperature is also written again,
unchanged, every 30 minutes: some TRVs (the Sonoff TRVZB after about 120
minutes) go back to their own sensor when no value comes, so 30 minutes leave
room for a few lost writes.

**A TRV that does not take the offset into account.** Some report their
temperature without it: the difference from the room sensor stays the same after
every correction, and the offset would walk to its limit for nothing. After three
corrections in a row without effect (or once the offset is at its limit) that add
up to at least 1 °C comes a probe: the offset goes back to where it was before them.

- The TRV shows the jump: the offset works (the radiator warming up was hiding
  it), and the calibration goes on at once. The probe is not repeated.
- It does not: the offset is moved to the correction and back once more, about 10
  minutes each time, or up to an hour while the reported temperature stays exactly
  the same (some TRVs measure seldom). When these stay unseen too, the calibration
  of that TRV stops, the offset stays where it was before those corrections, and an
  alert says so. The room is then controlled as without the calibration.

It all starts again after a restart of Home Assistant or once the settings are
saved. An offset that reached its limit before this check existed is set to 0 by
hand once: otherwise nothing is corrected any more, so there is nothing to check.
*Heat by the room sensor* can be used instead of the calibration.

**Which entity to pick.** With *Offset*, the TRV's temperature calibration
entity (e.g. `number.bedroom_trv_local_temperature_calibration`). With
*External temperature input*, the TRV's external temperature entity (e.g.
`number.bedroom_trv_external_temperature_input`), **and** the TRV must be set
to use it: the integration only writes the temperature, it does not switch the
TRV's own setting. On a Sonoff TRVZB (Zigbee2MQTT) that is the
*temperature_sensor_select* setting, which must be on the external option; on
its own sensor the TRV ignores the value written. *Offset* needs nothing set on
the TRV, so it is the simpler choice.

**Room occupancy.** It works only when the schedule asks for a level warmer than
`eco`: an empty room never gets warmer than the schedule would make it. The last
time someone was seen is kept over a restart, so an empty room stays empty;
someone present right after a restart counts at once, without *Back from eco
after presence of*.

**What the occupancy sensors do** (form *Occupancy*, only with occupancy
sensors). One of two, for each room:

- **Lower when empty** (the default, as in earlier versions): the schedule is
  for when someone is in, and an empty room goes to `eco` as described above.
- **Raise when occupied**: the schedule is for when the room is empty, and
  someone who stays raises the room to a level you choose. For a room used now
  and then, such as a study used some evenings.

The next form asks only the delays of the choice. **Lower when empty**:

| Field | Default | What it does |
| --- | --- | --- |
| Eco after no occupancy for | 30 min (1 – 720) | How long the room must be empty before `eco`. |
| Back from eco after presence of | 0 min (0 – 60) | How long someone must be present without a break before a room in `eco` for no occupancy follows the schedule again. 0 = at once. A shorter visit keeps the room in `eco` and the count starts again at the next presence. |

**Raise when occupied**:

| Field | Default | What it does |
| --- | --- | --- |
| Level when occupied | `home` | The level of the room while someone is in it. Over a schedule level as warm or warmer nothing changes. `away` is not offered. |
| Raise after presence of | 5 min (0 – 60) | How long someone must be present without a break before the room is raised. 0 = at once. A shorter visit does not raise it. |
| Back to the schedule after no presence for | 30 min (1 – 720) | How long the room must be empty before it follows its schedule again. It counts from when the last sensor turned off (or became unavailable). |

Example (chosen values): `eco` 21 °C, `sleep` 19 °C, `home` 22 °C; the
schedule puts the study on `eco` by day and on `sleep` at night; level `home`,
5 and 30 minutes. By day the empty study keeps 21 °C; someone who works there
for 5 minutes raises it to 22 °C. At night it keeps 19 °C, and the same 5
minutes raise it to 22 °C. 30 minutes after the last presence it is back on
its schedule.

With this choice the schedule describes the empty room, and the room is raised
only when the schedule is colder than the chosen level. A schedule that had
`home` by day, the level for someone in the room, raises nothing by day; for an
empty room colder by day, put a colder level in the schedule (here `eco` from
09:00).

The room is raised over the schedule, the optimal start and the optimal stop:
someone in the room wins over lowering early to `sleep`, and over heating early
for a level colder than the chosen one. Heating early for a warmer level is
kept. Everything that decides before the schedule still comes first: a window,
a manual change, the pause, the modes, vacation, presence (nobody home or only
nearby), the people the room is used by, failed sensors, a day without a
profile.
Warm weather turns it off as any other level, and the price and solar
adjustments apply to the raised level. A raised room asks for heat like any
other: alone at night it starts the heat source (unless *Rooms needed to start
the heat source* asks for more). Nothing is kept over a restart: the room
follows its schedule until someone is present again for *Raise after presence
of*. The decision shows *Room occupied: home (schedule: sleep)*.

It suits a room that heats up fast (an A/C, a convector, a small room). With
slow radiators or underfloor heating, a short stay may end before the room is
warm.

## Step 6: Windows and other heat sources

| Field | What to do |
| --- | --- |
| **Window sensors** | The windows and doors of the room. Any open = window open. |
| **Windows of other rooms** | Windows that also cool this room, e.g. the living room balcony door for the hall. |
| **Detect open windows from the temperature** | A quick temperature drop counts as an open window for 15 minutes. Useful for rooms without window sensors. |
| **Other devices that heat the room** | Devices you use yourself to heat this room, e.g. a split A/C (`climate` entities, not one of the room's own devices). While one heats, the room steps back. See [another device heats the room](09-windows-manual-safety.md#another-device-heats-the-room). |
| **Second device** | Another device that SHC switches itself to heat this room: an air conditioner, an electric heater, an infrared panel (a `climate` thermostat or a relay). Used instead of the room's heating by a condition, or as a help. Empty = none, and nothing more is asked. See [second device in a room](08-heat-source-and-energy.md#second-device-in-a-room). |

The second form, **Windows: delays and action**:

| Field | Default | What it does |
| --- | --- | --- |
| Open delay | 60 s (0 – 3600) | How long a window must be open before the heating reacts. Shorter airing is ignored. |
| Close delay | 30 s (0 – 3600) | How long to wait after closing before heating again. |
| When a window is open | Frost protection | *Frost protection* keeps the minimum temperature. *Turn off* stops the heating. |
| Temperature drop | 1 °C (0.2 – 5) | Only with detection from the temperature: the drop that counts as an open window. |
| Within | 3 min (1 – 30) | The time in which the drop must happen. |

Example with the default detection values: if the temperature drops by 1 °C
within 3 minutes, the room uses the open-window action for 15 minutes.

Everything about windows: [chapter 9](09-windows-manual-safety.md).

## Step 7: Schedule

| Field | What to do |
| --- | --- |
| **Schedule source** | *Internal schedule* (written here or edited from the card) or *Schedule helper* (a Home Assistant Schedule helper decides between two levels). |
| **Optimal start** | Starts heating earlier so the next level is reached on time. The heating speed is learned in a few days. |
| **Optimal stop** | Lowers the level earlier before a colder one, as early as the room can cool without leaving the comfort of the current level. Appears only when the house options have an outdoor temperature (sensor or weather). |

Then, depending on the source:

- **Schedule** (internal): the schedule text, one profile per line, e.g.
  `workday: 00:00 sleep, 06:00 home, 22:00 sleep`. Easier to edit from the
  card. A wrong schedule gives the error *Invalid schedule*.
- **Schedule helper**: *Schedule helper* (the `schedule` entity), *Level while
  the helper is on* (`home` by default) and *Level while the helper is off*
  (`sleep` by default).

With optimal start or stop on, **Optimal start / stop** appears:

| Field | Default | What it does |
| --- | --- | --- |
| Maximum early start | 120 min (10 – 1440, i.e. up to 24 h) | The optimal start never begins earlier than this. |
| Maximum early stop | 30 min (5 – 1440, i.e. up to 24 h) | The optimal stop never begins earlier than this. Until the cooling is learned, the lower level starts exactly this early. |
| Optimal stop tolerance | 0 (0 – 2 °C) | Only for thermostats that report `hvac_action`, are not Generic Thermostat and do not use heating by the room sensor: how far below the current level the room may fall before the change. 0 = the room must not fall below the level, so it stops early only when warmer than the level. |

Details: [chapter 4](04-schedule.md) and
[chapter 7](07-optimal-start-stop-and-learning.md).

## Step 7b: Second device (only with one)

With a **Second device** chosen at step 6, after the schedule come:

1. **Second device**: two switches, *Use it instead, by a condition* and *Use it
   as a help* (at least one). *Instead* is not offered for plain radiators.
2. **Second device: how it is used**: only the fields of the switches chosen
   (the command of a thermostat, the condition, the switching time, the degrees
   added, the help threshold, the help during the optimal start).
3. **Second device: the condition**: only when the condition needs a value
   (surplus threshold, outdoor temperature, entity).

Every field: [second device in a room](08-heat-source-and-energy.md#second-device-in-a-room).

## Step 8: Extras

| Field | When | What it does |
| --- | --- | --- |
| **A change on one thermostat** | only with more than one thermostat | *Only that thermostat* (default) or *The whole room*: a temperature or a level preset set on one thermostat is sent to all ([chapter 9](09-windows-manual-safety.md#manual-changes)). |
| **Solar gain** | only with a weather entity in the house options | A negative value (e.g. −1 °C, between −3 and 0) that lowers the target while the sun shines, for rooms that get warm from the sun. 0 = off. |
| **Valve exercise** | only for TRVs not commanded *On / off* | Opens the TRVs fully for 5 minutes once a week, against limescale, in every mode (also in summer). |

With valve exercise on, **Valve exercise** appears: *Day* (Sunday by default)
and *Time* (10:00 by default; best when no heat is needed).

## Complete examples

### Bedroom with Generic Thermostat

1. *Room*: name "Bedroom", *Heated by* Generic Thermostat.
2. *Devices*: `climate.bedroom` (the Generic Thermostat entity).
3. *Levels*: *Eco preset*.
4. *Sensors*: nothing (GT already has its sensor).
5. *Windows*: the bedroom window sensor.
6. *Schedule*: internal, with optimal start.

The temperatures are changed in the Generic Thermostat settings (its presets).

### Living room with two TRVs

1. *Heated by* Other thermostats / TRVs.
2. *Devices*: the two TRVs, *Command* Temperature.
3. *Thermostat*: tolerance 0.
4. *Levels*: the temperatures (e.g. `home` 21.5 °C).
5. *Sensors*: a wall sensor, *TRV calibration* Offset, then in the details the
   offset entities of the two TRVs.
6. *Windows*: the balcony door.
7. *Schedule*: internal, with optimal start and stop.
8. *Extras*: valve exercise on Sunday at 10:00.

With TRVs the boiler must know when to start: in the house options, *Heat
source*, pick the boiler or its relay (see
[chapter 8](08-heat-source-and-energy.md)).

### Bathroom with an electric heater on a smart plug

1. *Heated by* Switch (relay).
2. *Devices*: `switch.bathroom_plug`.
3. *On / off control*: tolerances 0.3 °C, minimum times 0 (the default; an
   electric heater does not need them).
4. *Levels*: e.g. `home` 23 °C.
5. *Sensors*: the bathroom temperature sensor (required).

### Smart thermostat with its own presets

1. *Heated by* Other thermostats / TRVs, *Command* Preset.
2. *Levels*: for `home` the thermostat preset "Comfort", for `sleep` the preset
   "Night", for `away` the preset "Away"; what is missing stays empty and is
   sent as a temperature.

## The entities of a room

Every room gets a device with its entities: the decision, the target, the room
temperature, the next change, the learning, the heating time, the window, the
heat demand, the manual change, the child lock and, for rooms without Generic
Thermostat, the level temperatures. The full list:
[chapter 11](11-entities-and-services.md).
