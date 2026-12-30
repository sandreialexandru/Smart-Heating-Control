# 9. Windows, manual changes and safety

*[Română](09-ferestre-manual-siguranta.ro.md) · [Contents](README.md)*

## Windows and doors

When a window opens, there is no point heating the outdoors. The integration
reacts per room.

**What happens:**

1. The window opens. If it stays open for the *Open delay* (60 seconds by
   default), the room uses *When a window is open*:
   - **Frost protection** (default): the room keeps the minimum temperature; a
     thermostat that accepts nothing that low (an AC whose minimum is 16 °C) is
     turned off instead, if it can be, so it does not heat the open window;
   - **Turn off**: the heating stops (devices that cannot be turned off get the
     frost protection temperature).
2. The window closes. After the *Close delay* (30 seconds by default), the room
   returns to what the rules say at that moment (schedule, presence, a manual
   change that was active).

Airing shorter than the open delay is ignored.

**Several sources of "window open":**

- the room's **window sensors**: any open = open. A sensor lost while open
  (`unavailable` or `unknown`: battery, radio) still counts as open for up to 5
  minutes; if it is not back by then, it counts as closed and the *Close delay*
  starts. One lost while closed stays closed;
- **windows of other rooms**: e.g. the living room balcony door also cools the
  hall;
- **detection from the temperature**: a drop of *Temperature drop* (1 °C by
  default) *Within* (3 minutes by default) counts as an open window for 15
  minutes. For rooms without sensors. A jump of the room temperature because a
  temperature sensor stopped or came back, or because the room fell back to the
  sensor of its device or one of its TRVs stopped, is not a drop: the detection starts again from the new
  value.

**When warm outside**: with *Ignore windows above* (house options), an open
window does not lower the heating when the outdoor temperature is at that value
or above.

**Alert**: if a window stays open longer than *Alert when a window is open longer
than* (30 minutes by default) while heating is needed, you get an alert.

While a window or door sensor is open, nothing is learned.

## Another device heats the room

A room can have **other devices that heat it**, used by the person, e.g. a
split A/C switched on by hand when only that room needs heat or when the
solar panels produce (the room's field *Other devices that heat the room*,
`climate` entities that are not devices of the room). SHC only reads them: it
never switches them, schedules them or chooses an energy.

While one of them heats, the room **steps back**, as with a window open on
frost protection:

- its own devices get the frost protection (valves and relays close, TRVs go
  to the frost temperature; a device of its own that cannot go that low, e.g.
  an A/C with a minimum of 16 °C, is turned off), so the room does not ask for
  heat and the boiler stops if it ran only for it; it is not kept open or
  topped up for the heat of the boiler either;
- frost protection still applies;
- nothing is learned meanwhile, so the heating speed and the optimal start of
  the room stay right;
- the room shows the reason, with its arc in grey: under *Now* the card says
  *Heated by another device*, with a chip for that device right under it (its
  name, its mode, the temperature it is set to; a tap opens it, e.g. to switch
  it off). Its icon is the one set on the entity, else a neutral heat icon, in
  *Now*, *Details* and *History*. Where there is no chip (History, the decision
  sensor) the reason names it: *Heated by another device: Haier Office*. A
  folded room and a compact tile show the same icon, like the open window, with
  the reason as its tooltip;
- there are no delays, no alert for a long open window, and it is not counted
  as time with a window open.

When it stops, the room goes back to its schedule, presence and manual changes.

**When it counts as heating:**

| State of the device | Counts |
| --- | --- |
| *Heat* | yes, also when it reached its temperature and idles, or defrosts |
| *Heat/Cool* or *Auto* | only while its `hvac_action` says *heating*, *preheating* or *defrosting* (it may cool; without `hvac_action` it does not count) |
| *Cool*, *Dry*, *Fan only*, *Off* | no |
| unknown or unavailable | the last state known is kept (as for the presence); after a restart, with nothing known yet, it does not count |

**Its place in the [order of the rules](01-concepts.md#the-order-of-the-rules):**
right under the window. A pause, the modes *Off* and *Summer*, the time out of
season and an open window win over it; it wins over a manual change, the
vacation, the presence and the schedule. As with a window, a manual change is
set again when it stops (one *Until next reevaluation* ends when it starts or
stops heating). The weekly valve exercise waits until it stops.

**Example.** The office has a radiator on an on / off valve and a split. At
18 °C the radiator heats and the boiler runs only for the office. The split is
switched on: the valve closes and the boiler stops. Switched off in the
evening: the office follows its schedule again and the radiator heats if the
room is below its target.

## A thermostat set to cool by hand

SHC heats only. A thermostat of a room (a split, an A/C, the master of a ducted
system as the heat source) that the person sets to **cool**, **dry** or **fan
only** (in *heat_cool* or *auto*: while it says it cools or dries) is theirs
until it leaves that mode: SHC sends it nothing, in every mode of the house
(*Summer* and *Off* do not turn it off), and as the heat source it is neither
started nor stopped. When every thermostat of the room is in such a mode the
room says so (*Cooling (or fan) set by hand: left alone*), asks for no heat and
learns nothing meanwhile; a TRV next to a split on cool still heats as before.
Set back to *heat* or *off*, that is a manual change like any
other, and the device then follows the room again.

## Manual changes

A **manual change** is any change made by a person: on the thermostat, on the
TRV, in its app, in Home Assistant, from the card or with the `set_override`
service. The integration keeps it for a while, then takes over again.

**How it recognises them.** Commands sent by the integration carry their own
"context" in Home Assistant, so the integration knows which are its own. A
device that only reports later what the integration sent it (e.g. a battery
Zigbee TRV that wakes up rarely, or one that reports the new value while the
command to it still waits for its confirmation) is not a manual change, also
when it reports an older value after a newer one was sent: the values sent in
the last 5 minutes and the temperature or preset the device showed before each command are
recognised too,
until the device has shown the last value for 1 minute (some TRVs show the new
value at once and then report the old one once more); after that any other value
is a manual change.

**The range of the entity.** Every thermostat gets temperatures within the
*min_temp* / *max_temp* of its entity (Home Assistant refuses any other). A
level below its minimum is sent as that minimum: e.g. a heat pump whose entity
goes no lower than 16 °C is held at 16 °C during a vacation at 12 °C, and an
alert tells it once (*… accepts at least 16 °C, so the room is held at 16 °C
instead of 12 °C …*); the card adds *held at 16°, the minimum of the device* to
the reason. Lower the minimum on the device, or in its app, for less;
the alert ends when the entity shows the lower minimum.

**Limits of the device.** Some TRVs have their own *Max temperature* /
*Min temperature* on the device, narrower than the range of their entity (e.g.
25 °C on a Tuya TRV whose entity goes to 35 °C). When a TRV reports less than the
temperature while heating or the valve exercise sent (but at least the target), or more than frost
protection / off sent (but below the lowest level), that is its limit, not a
manual change: the next commands stay within it, and an alert tells it. A limit
is learned only within 5 minutes of the command and only while the TRV has not
shown the value sent: once it has shown it, it accepted it, so a different value
afterwards is a person's (a manual change). A TRV
that already held its limit (so it reports nothing) is recognised by the command
check: after the command was sent again and the TRV still holds it. The
limit is tried again after a day, so a new setting on the device is seen.

**How long** (*Manual changes are kept*, in the house options):

| Choice | Ends |
| --- | --- |
| **Fixed duration** (default, 2 hours) | after *Fixed duration* hours |
| **Until next reevaluation** | when something important changes: the schedule level, the profile, the presence, someone on the way home, the vacation or its preheating, a window, another device heating the room, the mode, the warm-outside cutoff, the season. The periodic check does not end it. |

**Example with *Until next reevaluation*.** It is 20:00, the schedule asks for
`home` 21 °C until 22:00, and you set 23 °C on the thermostat. The change holds
until 22:00, when the schedule goes to `sleep`; then the room goes to `sleep`.

**What it applies to** (*Manual change applies to*): **Only that room**
(default) or **Whole house** (a change in one room is copied to every room;
only when every room has its own valves).

**A room with several thermostats** (*A change on one thermostat*, in the
room's *Extras*):

| Choice | A temperature or a preset set on one thermostat |
| --- | --- |
| **Only that thermostat** (default) | stays on that thermostat; the others keep the decision. |
| **The whole room** | is taken like a change from the card: it becomes the temperature of the room and is sent to every thermostat of the room, each within its own range, step and limits. A preset of a level (e.g. *Eco*) sets that level. |

With *The whole room*, off and a preset that is no level (e.g. *Boost*) still
stay on that thermostat. The value is taken as the thermostat shows it. The
duration, *Manual change applies to*, the child lock, the pause and the windows
work as for a change from the card. The card shows where it was made: *on
Living TRV left · whole room*. A thermostat that reports late what was sent to
it (a battery TRV) does not start a new change. With *The whole room*, turn off
the thermostats' own features that change their target (their window detection,
boost) and use window sensors in the room instead: such a change would be taken
for the whole room. For a room with different kinds of devices (an air
conditioner and a radiator, floor heating and a TRV) *Only that thermostat* is
the better choice.

**A wall thermostat as the remote of the room.** A wall sensor or thermostat
with its own setpoint (shown in Home Assistant as a climate entity) can control
the whole room: add it to the room's thermostats, next to the TRVs, and choose
*The whole room*. A setpoint changed on it then counts as a manual change for
the room and is sent to every TRV; the room temperature still comes from the
room's temperature sensors. In the first minutes after SHC sent a value to it,
setting on it exactly the value it showed before is taken as a late report of
that value (as some TRVs do) and the target is sent again; any other value is
kept.

**If a more important rule steps in.** If a window opens during a manual change
(or another device heats the room, frost protection steps in, or the mode changes), the devices follow that
rule. When it ends, the manual value is set again: the value from the card /
service, or what you set on the device (mode, preset, temperature, relay on /
off). For a relay, setting it again respects the minimum on / off time. The card
shows *returns after: …* while it is interrupted.

**From the card or the service.** A level or a temperature set from the card
(*Set for a while*) or with `set_override` is sent only while the manual change
applies (not in a pause, not with an open window, not in mode Off or Summer) and
stays on the devices for its whole duration. While a rule above keeps it away,
the card shows *applies after: …*. The temperature is always between the frost
protection and the maximum.

**Clearing**: the room's *Clear manual change* button, *Back to automatic* in
the card, the house button for every room, or the `clear_override` service.

## Child lock

The room's *Child lock* switch (also in the card, under *Set for a while*): any
manual change on the device is undone at once, and the room returns to the
integration's decision. Useful for a TRV within reach of children. With the
*Temperature* command this also takes a TRV switched to *auto* (its own
schedule) back to *heat*; without the child lock, *auto* chosen in Home
Assistant is a manual change like any other, kept as long as the manual change
lasts. *Auto* that the device goes back to by itself (or that is pressed on the
device) is not a manual change: the target is sent again. The lock is for the
devices only: the card (*Set for a while*, + / −, the levels) still changes the
room.

## Pause

The house's *Pause* switch stops every command of the integration: nothing
changes on the devices and no TRV calibration is done (some TRVs then go back
to their own sensor after a while, until the pause ends). These stay on, for
safety:

- **frost protection**: a room that is too cold gets heat (and the heat source
  is started for it, then stopped);
- **maximum temperature**: a set temperature above the maximum is lowered, and a
  relay or on / off room is turned off while at the maximum or above (also a
  second device switched that way);
- **heating by the room sensor**: a higher temperature left on the TRVs when the
  pause starts is taken back to the target once (see [chapter 3](03-rooms.md)).

The card shows a band at the top while the house is paused. A manual change
from the card or a service made in a pause is kept and sent after the pause.
A change made **on the devices** in a pause is not a manual change: in a pause
something else controls the heating (a heat pump making hot water, an
automation, you by hand), so when the pause ends the integration sends its
decision again.

> **An automation that pauses the house** (for example while a heat pump makes
> hot water): change the devices back first, wait until they report it (a
> *Wait for a template* on their state), and turn the pause off last. A device
> change after the pause has ended is a manual change again.

## The house modes

The house's *Mode* select:

| Mode | What it does |
| --- | --- |
| **Auto** | Every rule: schedule, presence, windows, weather… |
| **Away** | Nobody home, set by hand: `away` in every room, until changed (see [chapter 5](05-presence.md#the-away-mode)) |
| **Vacation** | `away` in every room (see [chapter 5](05-presence.md#vacation)) |
| **Off** | Only frost protection |
| **Summer** | Heating off (frost protection stays as safety). With the automatic or between-dates season, heating stops by itself outside the season. |

## Frost protection

The lowest temperature a room ever gets:

- the *Frost protection* value of the house options (7 °C by default, between 3
  and 15 °C);
- for rooms with Generic Thermostat, the minimum temperature of GT
  (`min_temp`).

It **always** applies: in mode Off, in a pause, over a manual change, with an
open window. Once a room heats for frost protection, it continues until the
device stops asking for heat (it does not switch on and off around the limit).
A level set below frost protection (e.g. in Generic Thermostat) is raised to it,
and the decision shows *Frost protection (sleep is below 7°)*.

No level can be set below frost protection in the integration: the fields, the
card and the services have it as their minimum.

**TRVs with a room sensor.** A TRV measures next to the radiator, warmer than
the room: with the room at 5 °C and the TRV reading 8 °C (example values), a
TRV set to 7 °C would not open. So in a TRV room with its own temperature
sensors, frost protection is decided from the room sensor: below the frost
protection the room asks for heat (the heat source starts) and the TRVs get the
maximum temperature of the house (or the temperature while heating of the room
with *Heat by the room sensor*), until the room reaches frost protection + the
cold tolerance. Then they get the frost protection temperature again. The cold
tolerance is the room setting (the hot one is not used at the frost protection,
so a hot tolerance of 0 gives no band of 0 there); when the earlier steps did
not ask for it, the *Sensors: details* step asks for it. Relays and on / off
control use the cold tolerance on both sides of the frost protection.

## Maximum temperature

*Maximum temperature* (25 °C by default, between 15 and 35 °C). No target goes
above it:

- a higher level is sent as the maximum;
- a temperature set on a thermostat above the maximum (manual change, pause) is
  lowered to it;
- a relay or on / off room is **turned off** while the room is at the maximum or
  above; below it, it is not turned on again to heat back up. A relay turned on
  by hand ends its manual change there: the room follows its schedule again;
- a thermostat that rounds to its step gets the step just below the maximum.

The decision then shows the rule *Maximum temperature*.

## Failed sensors

If the room temperature sensors are unavailable:

1. the device sensor (thermostat, TRV) is used, if it has one;
2. if that does not work either, the room goes to `eco`, but never above the
   schedule: if the schedule asks for a lower level (e.g. `away`), that stays.

In both cases you get an alert. Right after a start of Home Assistant, the
alert waits for the first periodic evaluation (*Periodic check every*): sensors
that simply have not reported yet raise none, while the device sensor or `eco`
applies at once all the same (added or reloaded while Home Assistant runs, the
alert comes at once). A sensor value that is not a number (`nan`,
`inf`) counts as unavailable.

## Command checks

With *Verify commands* (on by default), 2 minutes after a command the
integration checks that the device accepted it (also for a manual change from
the card). If not, it sends it again once; if it still fails, it raises the alert
*… did not accept …*. An on / off room (a relay, or a thermostat turned on and
off) is checked the same way: a device that never reported the state sent to
it gets it once more, then the alert *… did not turn on* or *… did not turn
off*. Turn the check off only if a device reports its state very slowly.

A command refused with an unexpected error (e.g. a cloud that answers *too many
requests*) counts as failed: it is written in the log once and is not repeated for
2 minutes, while the rest of the room goes on.

A thermostat that did not accept the target is no longer believed when it says
it heats: a TRV stuck after a reset can stay online with its last values
(heating, the old setpoint) and would keep the heat source on for hours. Until
it holds a target again, the room asks for heat by its own temperature and
target, with the tolerances, like a thermostat that does not report whether it
heats.

The same goes for what a thermostat reports in two more cases. A thermostat
that is off asks for no heat, whatever it reports. One that says it heats while
its own reading is over a degree above its own target contradicts itself (an
old state, e.g. a Zigbee TRV whose state was not sent again after Home Assistant
restarted) and is not believed either; up to a degree above, the normal
regulation of a TRV, it is. The *Decision* sensor of the room shows, in
`device_trust`, what the room made of each thermostat (`trusted`, `off`,
`fallback` for one that did not accept the target, `ignored`, `own` for one
that does not report whether it heats), with the reason; in the card, the
details of the room show under such a thermostat why it is not believed. A
thermostat that keeps
contradicting itself for the time of an unavailable device raises the alert
*… says it heats while it reads over a degree above its own target*: its report
is not used meanwhile, but the device or its integration needs a look. Its end
is told when it reports normally again.

Until an on / off device reports the state sent to it (a Zigbee TRV or relay
may confirm seconds later), the room takes it as sent: its older state, read
back meanwhile, does not turn the room's heat demand on again, nor start the
heat source again. Any change of its state (also a person's) ends this at once;
a device that does not report within the 2 minutes is read as it is again.

## Valve exercise

For TRVs (*Valve exercise*, in the room's *Extras* step): once a week, on the
chosen day and time (Sunday at 10:00 by default), the TRVs open fully for 5
minutes, against limescale. It runs in every mode, in summer and outside the
season too. A pause, a manual change or an open window postpones it to later
the same day. It does not ask the boiler for heat, and its period is not
learned.

## The alerts

Alerts are shown in the card, in the room *Details*, in the language of the
card. They are also sent, in the language of Home Assistant (Romanian, German,
Dutch, French, Italian, Spanish, Swedish, Danish or Russian), to the recipients
chosen in the options (*Alerts*), by how much they matter:

- **important**: no heating, the heat source or a thermostat unavailable.
  Sent at once, also in the quiet hours;
- **warnings**: every other alert of the list below. In the quiet hours they
  wait until the quiet hours end and are sent only if they still apply;
- **information**: what the house did by itself: the heating season started or
  ended, the heating stopped because it is warm outside or starts again because
  it gets cold (by the measured average or by the forecast, with its mean), a
  planned vacation started, the house warms up before your return, the
  automatic vacation started or ended, guest mode ended by itself. Not shown in
  the card.

A recipient is a notify service (a phone, `notify.mobile_app_...`) or a notify
entity. For email, write the addresses after the service:
`notify.me_gmail_com: ana@example.com, ion@example.com`. The Google Mail
integration sends nothing without them; with SMTP set up in YAML the addresses
of its configuration are used when none are written.

A category without recipients becomes a notification in Home Assistant
(information is then not told). With *Tell when an alert ends*, an unavailable
device that works again, a closed window, a replaced battery or a command
accepted again is told too; on a phone (`notify.mobile_app_...`) the message
replaces the alert. An alert is not repeated often.

A house set up before 2.5 with a *Notification service* keeps sending every
alert to it until the *Alerts* options are saved again: the form then offers it
as the recipient of the important alerts and of the warnings.

| Alert | When |
| --- | --- |
| A window has been open for more than … min | the window open longer than the alert threshold, while heat is needed |
| … has been unavailable for more than … min | a thermostat or sensor unavailable longer than the alert threshold (important) |
| The heat source … has been unavailable | then nothing heats, not even frost protection (important) |
| The circuit relay … has been unavailable | the rooms of its circuit get no heat; repair the relay or change the circuits (important) |
| No outdoor temperature from … | no configured source (sensor, weather) gives a temperature for longer than the alert threshold |
| On but not working without an outdoor temperature sensor or a weather entity | weather functions on without the source they need |
| The temperature sensors are unavailable | the device sensor or `eco` is used |
| … has sent no temperature for more than … h | a room temperature sensor stays available but has sent no value at all (not even the same one) for *Alert when a temperature sensor sends nothing for* (12 h by default), while the heating is on (not off, summer or paused). A silent sensor of the room is left out until it reports again, like an unavailable one: the other sensors are used, else the thermostat, else `eco`. The sensor of a Generic Thermostat and a thermostat without a room sensor are only told (the room still follows them). It ends when the sensor reports again |
| Heating for … h, but the temperature rose by only …° | see *Heating without effect* below |
| Low battery on … | below *Low battery below* (20 % by default) |
| … did not accept … | the command check failed twice |
| … says it heats while it reads over a degree above its own target | a thermostat contradicts itself for longer than the alert threshold of unavailable devices; its report is not used (above, *A thermostat that did not accept the target*); its end is told |
| … did not turn on / off | the command check of an on / off room failed twice: the device never reported the state sent to it |
| … got … commands in … min, something keeps changing it back … | a device is changed back again and again (its own schedule, an automation, a TRV that does not keep the value): no commands to it for 15 min, to save its battery; the alert ends after a calm hour |
| … accepts at least …, so the room is held at … | the entity of the thermostat goes no lower than that minimum (above, *The range of the entity*) |
| … accepts at most / at least … | the TRV keeps its own *Max / Min temperature* set on the device (above, *Limits of the device*) |
| Some rooms stay cold while others are warm | with *Alert when a room stays colder than* |
| The level … is not available on … | a preset chosen for a level is missing on the thermostat and its temperature is unknown |
| The schedule is invalid | the default schedule is used |
| No active schedule profile: … | coming dates (the next 8 days) without a profile, calendar events included (frost protection) |
| Rooms needed to start the heat source is … | more rooms needed than the house has (rooms were removed): the heat source starts only for frost protection |
| The room is …°, below the frost protection temperature | the room is 0.5° or more below it: the heating cannot keep it (its end is told when it is back) |
| The heating has been paused for more than … h | the pause is on longer than *Remind when the pause lasts longer than* (12 h by default), then once a day |
| … the temperature offset sits at its limit (…°) … | offset calibration: the offset is at the minimum or maximum of its entity and more would still be needed, so the TRV measures too far from the room sensor (placed by the radiator or on a cold wall, or the room sensor in a draught). It ends when less is needed |
| … the TRV does not take the temperature offset into account … | offset calibration: the temperature the TRV reports does not change when its offset does, so its calibration is stopped and the offset stays where it was before the corrections without effect ([chapter 3](03-rooms.md)). It goes away at a restart or once the settings are saved, then the TRV is checked again |
| The control of the room / of the heat source failed … times in a row | three evaluations in a row ended in an error (the details are in the Home Assistant log); it ends at the first evaluation without one |
| Mold risk: the coldest wall reached about …% humidity | only for a room with a *Humidity sensor* and a house with an outdoor temperature: see *Mold risk* below |


Two setup mistakes are told in *Settings → Repairs* instead, since they come
from the settings, not from a device: a relay room with no relay that does not
heat from a heat source of the house either (nothing heats it; usually after the
heat source of the house was removed), and a room on a circuit relay that is no
longer a circuit of the house (the room is then taken as having no circuit, so
its radiators may get no water). They change no decision and go away by
themselves once the setting is fixed.

### Mold risk

The air of a room holds its water vapour; the coldest place of an outer wall
(a corner, the side of a window) is colder than the air, so the same vapour is
a higher humidity there. Mold can grow where that humidity stays at **80 %**
or more (the criterion of the DIN 4108-2 standard).

The alert needs a **Humidity sensor** in the room (rooms step *Sensors*) and an
**outdoor temperature** of the house (sensor or weather entity). Without either,
no mold alert is sent.

1. The coldest wall: outdoor + 0.70 × (room − outdoor). 0.70 is the least the
   standard asks of a wall at a thermal bridge; an older house may be colder.
   When it is warmer outside than inside, no wall is colder than the room, so
   the room temperature is used: the humidity at the walls is then the one of
   the room.
2. The humidity there: the vapour of the room air (its humidity × the
   saturation pressure at the room temperature) over the saturation pressure at
   the wall temperature (Magnus formula).
3. The alert is sent when it has stayed at 80 % or more for **60 minutes** (so a
   shower or cooking does not raise it), and ends below **75 %**. While the
   humidity sensor or the outdoor temperature is unavailable, an alert already
   sent stays: it is not known whether the risk is over.

**Example**: room 20 °C with 60 % humidity, outdoors 0 °C. Wall: 0 + 0.70 × 20 =
14 °C. Saturation pressure: 23.3 hPa at 20 °C, 16.0 hPa at 14 °C; the vapour
0.60 × 23.3 = 14.0 hPa is 14.0 ÷ 16.0 = **88 %** at the wall: the alert is sent
after an hour. With 50 % in the room: about 73 %, no alert. The *Decision*
sensor shows the value in `surface_humidity`.

What helps: airing briefly and often, not drying laundry in the room, not
letting the room get too cold, furniture a few centimetres from outer walls.

### Heating without effect

A room is watched while it heats without a stop, at least 0.5° below its target
(a TRV that holds the target keeps reporting heating, and that is fine), with no
window open, outside frost protection and the pause. After *Alert when heating
has no effect for* (2 h by default) its rise over the last such time is compared
with the rise the learned model expects for it: with the inertia of the room (the
time until the heat arrives), its heat loss, and the outdoor temperature
measured meanwhile (its mean over those hours, so a night that got colder
expects less). The alert is sent below a third of it. Because only the last hours
count, a heat source that stops in the middle of a long heating (a stove out of
pellets) is not hidden by the rise before. A pause by the learned
inertia (the heat already given should be enough) does not end the watch, and the
model counts it.

The rise is counted since the heating started in two cases: when the model
expects under 0.5° in the set time (a slow floor), and between 0.5° and 0.3° below
the target, where a TRV may only be holding the temperature. A room whose heating
is too weak for the cold outside expects under 0.5° also since the start, and gets
no alert: there is nothing wrong with it.

A shorter time tells sooner, but it must leave the room time to warm up: with a
time in which the model expects only about 0.5°, a heating that starts a little
later than usual can already raise the alert.

**Before the room has learned its model there is no alert**: a
slow heating, such as a floor, can rise very little in the first hours, and
could not be told from a stuck one.

The usual causes: a stuck valve, a heat
source that does not start, a window open without a sensor, a radiator full of
air. The alert ends when the room warms up (0.3° above where it was told, or
close to its target). A TRV that reports it is not heating (it measures a warm
spot of its own) does not count as heating, so it is not told here: an
external sensor with calibration ([chapter 3](03-rooms.md)) fixes that.

**Example**: a learned room at 18 °C that should warm about 1.4° in 2 hours
rose by 0.2°: the alert is sent. Had it risen 0.8°, no alert. Had it
risen 3° in the first three hours and nothing in the next two: the alert is sent.

## Restart of Home Assistant

Kept: manual changes, the vacation and the automatic vacation, the mode, the
pause, the guests, the learning of every room (not the 30 minutes being
measured), the outdoor averages
(including the daily means for the season), the forecast cutoff, the times of
the last switches of the boiler and relays, and whether the boiler was started
for frost protection, the alerts (their list in the history, when each was sent
and what the quiet hours still hold: an alert that still applies is not sent
again after a restart, only when its repeat is due). After a restart the
integration continues where it left off.

Not kept (on a restart or a reload of the integration): the limits learned
from what the TRVs apply on the device (their own Max / Min temperature). They
are learned again at the first boost or command that meets them, so a restart
or a reload is also the way to forget them before the day is over.
