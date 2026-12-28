# 10. The card

*[Română](10-card.ro.md) · [Contents](README.md)*

The integration has a Lovelace card with every control: the house, the rooms,
the chart, the editable schedule and the details. The same rooms, with the
schedule of the week, statistics and the history, are also on a page of their
own in the sidebar: [the SHC panel](13-panel.md).

<p align="center"><img src="../images/card-demo.gif" alt="The card in use" width="400"><br><sub>▶️ <a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4">The whole video (34 s, MP4)</a> · invented data</sub></p>

## Adding the card

The integration adds the card to the dashboard resources by itself (the address
`/advanced_climate/smart-heating-control-card.js?v=<version>`, changed with every
version, so the browser and the app load the new one). With YAML-mode
dashboards, add the address yourself as a resource of type `module`.

In a dashboard: **Add card → Smart Heating Control**. It has a visual editor.
Without any option it shows every house and room:

```yaml
type: custom:smart-heating-control-card
```

## Card options

| Option | Default | What it does |
| --- | --- | --- |
| `title` | Heating | The card title (an empty text hides it). |
| `show_title` | `true` | The title; *Show the title* in the visual editor. |
| `rooms` | all | The list of the room *Decision* sensors to show, in the order of the card (in the visual editor they are dragged by their handles). Without it every room is shown, by name. |
| `show_house` | `true` | The house part (see below). |
| `show_rooms` | `true` | The rooms. |
| `show_timeline` | `true` | The **Chart** button of every room (the chart opens with it). |
| `show_quick_override` | `true` | *Set for a while*. |
| `show_target_buttons` | `true` | The **+ / −** beside the arc of an open room (and in the panel); *+ / − beside the dial* in the visual editor. |
| `show_levels` | `true` | The level temperatures. |
| `show_details` | `true` | The room *Details*. |
| `show_schedule_editor` | `true` | The schedule editor. |
| `collapsed` | `false` | Rooms start folded (one row: a small arc, the name, the time to target, the state icons, the level and the target); tap it to open the room. |
| `compact` | `false` | One tile per room (the name, the state icons, arc with the temperature, level, target) and one row for the house; tap to open. |
| `runtime_period` | `day` | The heating time per `day`, `week` or `month` (calendar periods, from the long-term statistics); also changed by tapping the value in the card. |

**Example**: a card only for the bedroom, folded, without the schedule editor:

```yaml
type: custom:smart-heating-control-card
title: Bedroom
show_house: false
rooms:
  - sensor.bedroom_decision
show_schedule_editor: false
collapsed: true
```

<p align="center"><img src="../images/card-compact.png" alt="Compact card: one tile per room" width="380"></p>

## The house part

<p align="center"><img src="../images/card-hero.png" alt="The house with its people, mode and buttons, an open room and the other rooms folded" width="380"></p>

- The **flame** next to the presence (see below) while the house asks for heat;
  it flickers while a room of the house really heats.
- The **title** is the same in every view: the house icon and name, the
  presence (Home / Nearby / Away) and the flame.
- **Presence**, with every person as a round badge (the photo or the initial)
  in the colour of where they are: gold home, green nearby, grey far.
- **The outdoor average** (over the *Average over* hours), the **season**, the
  **heat demand** and the **heating time**, as a table with thin lines: two by
  two on a narrow card (three in a row without the heating time), all in one
  row on a wide one. Under the heat demand: since when, and the **heat source**
  of the house, on or off since when, or how long its minimum on / off time
  still holds it (*Boiler: kept off 3 min more*); a tap on it opens it.
- The **mode** (Auto / Away / Vacation / Off / Summer), the chosen one tinted
  with the accent colour of the theme.
- The **scenarios**, three per row in the same buttons as the modes (two per
  row when there are two or four), the active one tinted the same way (when
  the house has any, see [chapter 4](04-schedule.md#scenarios)).
- The **heat source**, only with a secondary one: *Automatic* (with a
  criterion) and the two sources by their names, with the one in use above
  them and, while Automatic waits, when it will change (see
  [chapter 8](08-heat-source-and-energy.md#secondary-heat-source)).
- The buttons: **Pause** and **Guests** (on / off), **Vacation** (opens
  the vacation dates), then, smaller, **Reevaluate** and **Clear changes** (clears all manual
  changes; it cannot be undone, so the first tap asks *Confirm?* for a few
  seconds and the second one clears); the icon is next to the name, above it for the big ones on a narrow card. A button
  stays coloured while its mode is on.
- **Warm outside**, while the heating is off because it is warm, with the reason
  (measured average or forecast) or when the forecast lets the heating run (see
  [chapter 6](06-weather.md)). Not shown where it cannot act: mode Off or Summer,
  outside the season, in a pause.
- A **pause band** at the top while the house is paused, with a **Resume**
  button, and a **guest band** while guest mode is on, with an **End** button
  (with its end, when it has one; it also says when a vacation or the Away mode
  waits for the guests).
- Every message has the same shape: a tinted band, the icon in a circle, the
  subject in bold and the text; amber for a warning (pause, *Warm outside*),
  green-blue for the guests, grey for information (*Not heating*, *Warm
  outside* cancelled by the forecast). A band that opens an entity ends with an
  arrow.
- In the compact card the folded house row shows the people, the presence
  (Home / Nearby / Away), the mode, the outdoor temperature and a flame while
  there is heat demand.

## A room

The header shows the name, the level (e.g. *Home*, with a dot in the colour of
the level; the decision is under *Now*), the flame, the open window
badge, and *Mold risk* (a drop) while the mold risk alert of the room is
active. The rooms are neutral: the colour of the level is only on the arc and
its target line. A room with an alert is outlined: red when something does not work
(a device, a sensor or the heat source unavailable, a temperature not
accepted, an invalid schedule, a missing level), amber for the other alerts.

A **flame** shows the heat everywhere (house, open room, folded row, compact
tile): a grey outlined circle while there is a demand for heat but the heat
source does not run yet (*Asks for heat*), a full one in the colour of heat that
flickers while the heat source really runs (*Heating*), with a glow around it on
the house and on the open room; the words appear when it is touched or hovered.
The flame of the house opens its *heat demand*: Home Assistant shows since when.

A folded room shows the arc and, under the name, one line: the level and its
target, then the time to the target while the room heats, else the next change
(e.g. *Home 21.0° · Sleep at 22:00*). While the optimal start heats it, the line
says when the room is ready (*Home 21.0° · ready at 07:00*, later than the change
when the learned model expects so), with a thin bar under it: how much of that time
has passed. A room held by an open window, by another device that heats it or by a
thermostat set to cool by hand says so first (*Window open · 7.0°*). An alert of the
room stands on a line of its own under it, by its name (*Device unavailable*): the most
serious one, with *+1* when there are more; an alert of the whole house is not repeated
there. On the right small round icons, all the
same size: heating (flame), alerts, window open, mold risk (a drop, while its
alert is active), manual change and guest mode while it is on. A compact tile
shows the same icons, the arc, the target under *Target*, the same line and
the level below the arc; the decision appears when the room is open. Below the
header:

- an **arc** with the room temperature and the target under it; the arc is
  empty at the frost protection and full at the maximum temperature of the room
  (it only shows the temperature, it does not change anything), filled up to
  the temperature now, marked by an open ring; the target is a line across the
  arc (its value on hover): in the colour of its level, in the colour of the
  text for a manual change, and open (outlined) during an optimal start, when
  it is the level that comes next; the temperatures of all the levels are
  under *Levels*; within 0.3 °C (0.5 °F) of the target the arc ends exactly
  on the target, the ring around its line;
- while the room heats, the ring is in the colour of heat, with a halo going
  out of it on the big arc; while the room may not heat (window open, pause,
  mode *Off* or *Summer*, out of season, warm outside) the arc is grey and the
  reason stands under the temperature instead of the target;
  an **arrow** in the opening of the arc (also on the small arcs) shows that
  the room is warming (↑) or cooling (↓): a change of at least 0.2 °C per hour
  over the last 30 minutes, one step of a usual sensor (0.1 °C) in 30 minutes;
  no arrow while it is steady or not known yet (the `temperature_trend`
  attribute of the *Decision* sensor);
- **+ / −** under the ends of the big arc change the target by 0.1° from the
  one shown, for any room, whatever its devices take (they round it to their
  own step). The new value shows at once and pulses; 2 seconds after the last
  press it is sent as a manual change (lasting as the house sets *Manual
  changes*, like *Set for a while* without hours), and it pulses until the room
  shows it. Held down, a button repeats the step (after half a second, 10
  steps a second). + then − back to the target sends nothing. At the frost
  protection or the maximum temperature of the room the button of that end is
  dimmed. They are not there on the small arcs (folded rooms, compact tiles),
  while the room may not heat (the grey arc) or is held at the frost
  protection, or with `show_target_buttons: false`. The *Child lock* does not
  stop them: it locks the devices, not the card;
- next to it, under **Now**, the **reason** (in the card language), the **time to target**
  (e.g. *~35 min*) or, during an optimal stop, the **expected temperature at
  the change** (*~21.5° at 22:00*), how an **optimal start** got to its level
  (reached early, with a tick, until the time of the level: *21.0° at 06:58,
  2 min early*; late, while it still heats: *~8 min · late*, then plain while
  that level holds: *21.0° at 07:12, 12 min late*), guest mode while it is on, **By the room sensor** when it is on for the
  room, and what the device itself measures when it differs from the room
  (rooms with TRVs / climate devices; a tap opens the device); under **Next**, the next level, its temperature and when (e.g.
  *Sleep 18.5° at 22:00*);
- with a [second device](08-heat-source-and-energy.md#second-device-in-a-room),
  a chip under **Now** says what heats and why (*Heating with AC · solar
  surplus · 23 °C*, *AC helps · far below the target*, or why the room's own
  heating heats although the second device is wanted); a tap opens the device.
  With *Instead*, a row of buttons under the arc: *Automatic*, *Main*,
  *Second*. Its heating time is a row of *Details*, under the room's own, with
  the same period. A folded room and a tile show a small icon while it heats
  or helps;
- **Today**: the profile of the day and, on the same line, the next change
  (*Next 22:00 → Sleep*), over a bar of the schedule day (from the house
  *Schedule day starts at*, e.g. 00 → 24 or 04 → 04), with the time now. A day
  without a profile says *frost protection*, without a bar.
While there is a manual change, a band under the arc says until when and where
it was made, and an **Automatic** button first in the row of buttons clears it
(back to automatic). If a room below its
target does not heat, a band says why (*Not heating: …*, see
[chapter 8](08-heat-source-and-energy.md#when-a-room-below-its-target-does-not-heat)).
The **alerts** of the room and of the house follow, in a list with their
number: each with a title (e.g. *Sensor silent*), the text in the language of
the card and, when it is about an entity, an arrow; a tap opens that entity.

Below, buttons (*For a while* and *Schedule* big, the others smaller under them; one is coloured only while its section is open,
with the accent colour of the theme, as every chosen button)
open the sections **For a while** (*Set for a while*),
**Schedule**, **Chart**, **Levels** (*Level temperatures*) and **Details**, each on its own (several can be open at once); an
open section's button stays coloured. A **Lock** button next to them turns the
child lock of the room on or off (coloured while on). The chart and the
sections:

### The chart

<p align="center"><img src="../images/card-chart.png" alt="The chart: temperature, target, heating, outdoor temperature and the predicted temperature" width="680"></p>

Opened with the **Chart** button in a window over the dashboard, so it has room
(its history is loaded only then); one room at a time. It closes with the ✕, a
click outside it or Esc, and when another dashboard view is opened. It keeps **7 days** of history and the next 12 hours,
and opens on the last 24 hours and the next 12:

- the room temperature;
- the **predicted temperature** ahead (dotted), once the room has learned: the
  learned model of the room (heating, weather curve, heat loss, sun, inertia)
  simulated minute by minute along the planned target, with the hourly
  forecast. The heating is switched as the device does it: Generic Thermostat
  by its *cold* and *hot tolerance*, relays, on / off control and heating
  by the room sensor by the cold and hot tolerance (and the learned inertia when it is on),
  thermostats without `hvac_action` by the tolerances. So the line goes up and down around
  the target as the room really does. Thermostats and TRVs commanded by
  temperature or preset that report `hvac_action` regulate by themselves: for
  them, and for a Generic Thermostat set up in YAML (its tolerances cannot be
  read), the line holds the target and the heating ahead is one lighter period
  ("it heats as much as it needs");
- the target, as a step line, coloured by level;
- the planned levels;
- the periods the room heated, in a lane of their own, and ahead, lighter, the
  periods the prediction heats;
- a fine line at every midnight, between the days;
- the outdoor temperature in its own band, *Outdoor*, with its own scale (measured, then the hourly forecast
  dashed) and the cutoff as a dotted line;
- the **sun** expected ahead, as a faint yellow area at the bottom of the
  outdoor band (from nothing to the full sun: overhead in a clear sky), once
  the room has learned that the sun warms it;
- the next optimal start / stop, as a shaded period;
- with an *Energy price sensor* or a *PV surplus sensor* (see
  [chapter 8](08-heat-source-and-energy.md#dynamic-tariff)), the **energy** in
  a lane at the top, until now: the high price red, the low price green (by
  *High price from* and *Low price up to*), the PV surplus yellow (from
  *Surplus from*), each sensor on its own row. The values box gives the price
  and the surplus then, in the unit of the sensor. A sensor gives no values
  ahead, so the lane ends at now; the history comes from the recorder (a sensor
  left out of it shows nothing).

Every item of the legend under the chart hides or shows its series when
tapped (crossed out while hidden); the choice is kept in this browser for all
the charts.

Values are read with the mouse, by tapping or by dragging on the chart, in an
opaque box (also with themes whose cards are transparent). Over a heating
period the box also says how long it lasted (*Heating · 42 min*), how long so
far while the room still heats (*Heating · 18 min so far*), and how long the
expected heating ahead lasts; on a phone it goes to the side where it fits.
While SHC kept the room off (a window set to turn off, Summer, out of season,
warm outside), the target line stops and starts again with the next target,
instead of carrying the last one over that time. Zoom with the
buttons (1h, 6h, −, +), double click, pinch or Ctrl + wheel, from 20 minutes up
to the 7 days; **⤢** goes back to the last 24 hours and the next 12. Move through
the history by dragging the window in the **navigation bar** below the chart, or
by scrolling sideways (a touchpad, or Shift + wheel). The navigation bar shows
while the mouse is over the chart, or while a finger is on it and for a moment
after, then hides again.

The planned part shows what will happen: the schedule; a manual change with a
duration until its end; a planned vacation until the preheating; a calendar
event until its end. A window, frost protection or the valve exercise appear
only for now. Mode Off / Summer, the pause, being away, failed sensors and *Warm
outside* appear as they are now, for the whole period.

### Next

While the room follows its schedule, **Next** (in the row of the room's
buttons) moves it on to its next level now; its tooltip says which and when.
While it is moved, the button shows as on and pressing it again goes back
(**Automatic** too, with the manual changes); the reason says *moved on from*
the time of the change. See [chapter 4](04-schedule.md#next-now).

### Set for a while

<p align="center"><img src="../images/card-light.png" alt="A manual change with Set for a while open, light theme" width="380"></p>

Set a level or a temperature for a number of hours: *[21] °C for [2] h [Set]*.
The hours go first, then a tap on a level or on *Set*.
The temperature is typed (any value, e.g. 22.5). Empty hours = the configured
rule for manual changes. Only the hours, with the temperature left empty,
change how long the current manual change lasts, from now (e.g. 3 h more);
without a manual change the card says so. A manual change with an end shows
the time it has left, e.g. *until 15:10 · 1 h 30 min left* (in 5-minute steps
above an hour). **Automatic** ends it.

From automations the same is done with the action
[`advanced_climate.set_override`](11-entities-and-services.md#advanced_climateset_override).

### Levels

The level temperatures (rooms without Generic Thermostat) and the fixed nearby
temperature. Changed right from the card, between the frost protection and the
maximum.

### Schedule

Every profile with its days and an on / off switch:

- **start times** are dragged on the day bar, in 5-minute steps, or typed (or
  picked) in the time field of each row: the bar follows at once, and the rows
  are sorted again when you leave the field;
- the **level** of each start is picked in the list next to it;
- the **days** are chosen in the editor (all, workdays, weekend, chosen days);
- a profile can be **copied** over another;
- the whole schedule (every profile with its days) can be **copied to other
  rooms** of the house with *Copy to other rooms*: the rooms chosen get it in
  place of their own (rooms that follow a Schedule helper are not listed);
- the card warns before turning a profile on or off would leave days without a
  profile (which would stay on frost protection).

### Details

<p align="center"><img src="../images/card-details.png" alt="Room details with what the room learned" width="380"></p>

The alerts of the room and the house come first. Then groups, each with its
title and one row per value (the name on the left, the value on the right), two
groups side by side when the card is wide enough:

- **Temperatures**: the room, the target, the thermostat preset, the
  **humidity** (with a humidity sensor: of the air and at the coldest wall,
  marked *mold risk* from 80 %), the adjustments when there are some, the
  level temperatures;
- **Heating**: since when the room asks for heat (*Yes · since 21:40 (25 min)*)
  and heats, or stopped; while it heats, how much the room warmed since the
  heating started and from what temperature (*+0.2° · from 22.2°*; it can be a
  little below zero until the heat reaches the room); the heating time;
- **Schedule**: the next optimal start / stop;
- **Learning**: its state (*learned* with the usual error of the model, or,
  while learning, two bars with the hours seen with and without heating out of
  the 4 needed, with the default under them), a **Reset** button in the title
  of the group (with a second click to confirm); once learned, one row each
  for the **heating rate**
  (minutes per degree now, e.g. *45 min/°C*), the **inertia** (e.g. *30 min*,
  or *15 / 45 min* when the heat fades slower than it comes),
  the **weather curve** (e.g. *+0.050 °C/h for each °C colder outdoors*, or
  *none*), the **sun** (once learned) and the **heat loss** (how fast the room
  falls now); under them **Warming up**: the learned model drawn from the
  temperature of now, at the outdoor temperature of now, with the heating
  starting from cold radiators (the times to +1°, +2° and +3°) and, dashed,
  what the room does once the heating stops after full heat;
- **Devices**: every entity of the room (thermostats, relays, temperature and
  humidity sensors, windows, occupancy, calibration) with its role and its
  state now (*20.4° → 21.0° heating*, *open*, *55 %*); one that is
  *unavailable*, *unknown* or *not found* is marked. A tap opens its dialog.

With a manual change, the card shows where it was made (card / service or on the
device), until when, *applies after: …* or *returns after: …*.

Almost every value, state or badge opens the entity's more-info dialog when
tapped.

## The light of a room

With *Light of the rooms* turned on in the options of the house ([Display in the panel
and the card](02-install-and-house.md#display-in-the-panel-and-the-card)) an open room has a light in its top right corner,
which says at a glance how warm it is **for that room**:

- blue at the coldest level the room uses, or below;
- a soft white halfway between its coldest and its warmest level;
- orange at the warmest level it uses, or above.

In between, the white goes little by little into blue or into orange. The levels
counted are the ones of its schedule and *eco*; *away* is left out, since it is for
an empty house. With a house calendar every level counts, except *away*.

**Example.** A room that uses eco 17°, sleep 18°, home 21° and comfort 22° has its
white at 19.5° (halfway from 17° to 22°). At 18° the light is 60% blue and 40%
white, at 20° 20% orange and 80% white, at 21° 60% orange and 40% white.

The ends are the levels of the room, so 20° can be warm in a bedroom and cool in a
bathroom. The light follows the temperature of the room, not the target: it
changes as the room warms or cools. It is not shown without a temperature or
without two different levels, on folded rooms or on the house. It is off by default,
and it is the same in every card and in the panel.

## The picture of a room

An open room can also show a picture in the same corner. With the light of the
rooms on, the picture takes its colour: warmer in a warm room, colder in a cold
one. With the light off it keeps its own colours.

It is chosen in the settings of the room, at *Picture* ([Rooms](03-rooms.md)).
*No picture* is the default. These come with the integration:

![The pictures of the rooms](../images/room-pictures.jpg)

In order: bedroom, living room, dining room, kitchen, bathroom, children's room,
office, hallway, laundry or utility room, garage or workshop, another room.

*From the media* asks, in the next step, for an image from the media of Home
Assistant, where your own pictures can be uploaded too. The file stays there:

- at most 1 MB, since the card loads it as it is, also on a phone away from home.
  About 700 pixels wide is enough (twice the width it is shown at, for sharp
  screens); the ones of the integration have 30 to 45 KB;
- a JPEG, PNG, WebP, AVIF, GIF or SVG file. A HEIC photo, a camera or an image
  from another server is refused;
- if it is moved or deleted, the room is shown without a picture.

## Colours

The card and the [panel](13-panel.md) follow the Home Assistant theme: text,
lines, backgrounds, the accent and light or dark. The colours that have a
meaning (heat, the levels, nearby and guests, warnings) have their own defaults,
and a theme can change them with the `shc-*` variables listed, with their
defaults, in [shc-theme.yaml](../shc-theme.yaml):

- `shc-heat-color`: the ring, the flame and the heating bars while a room heats;
- `shc-level-comfort`, `shc-level-home`, `shc-level-activity`, `shc-level-eco`,
  `shc-level-sleep`, `shc-level-away`, `shc-level-frost`: the levels, on the arc,
  the chart, the schedule and the week;
- `shc-light-cold`, `shc-light-home`, `shc-light-warm`: the light of a room (cold, halfway, warm);
- `shc-accent-color`: the chosen buttons (the accent of the theme by default);
- `shc-teal-color`, `shc-blue-color`, `shc-warning-color`, `shc-error-color`,
  `shc-ok-color`, `shc-outdoor-color`, `shc-sun-color`: nearby and guests, the
  vacation, warnings, errors, good news, the outdoor temperature and the sun.

Copy the ones to change into a theme of yours (the `themes:` of
`configuration.yaml`), set the values (any CSS colour) and reload the themes; the
others keep their defaults. Nothing changes without a theme that sets them.

**Example.** Heat in red and the home level in orange:

```yaml
My theme:
  shc-heat-color: "#e03131"
  shc-level-home: "#f08c00"
```

## Motion

Only what changes moves: a new temperature or target moves the arc, the ring
and the number to their new value, and the light of a room to its new colour; a chart draws itself from the left when it
opens; the flame flickers and a halo goes out of the ring of the arc while the
room heats. With *reduce motion* set in the system, or while the card is not on the
screen, nothing moves.

## Times

Times (chart, schedule bar, until when, vacation dates) follow the *Time zone*
setting of your Home Assistant profile: the device's, or the server's when you
chose that. Vacation dates are sent with their time zone, so they mean the same
moment on the server.

## Language

The card is in English, Romanian, German, Dutch, French, Italian, Spanish, Swedish, Danish, Russian,
Hungarian, Czech, Polish and Ukrainian,
following the Home Assistant language (another language shows English). The
decision reason and the adjustment names are translated (the *Decision* sensor
has them as `reason_key` and `reason_params`; `reason` stays the English text).
