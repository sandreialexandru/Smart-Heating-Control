# 8. Heat source and energy

*[Română](08-sursa-si-energie.ro.md) · [Contents](README.md)*

## Do you need a *Heat source*?

It depends on who starts the boiler:

| Your case | *Heat source* |
| --- | --- |
| A **Generic Thermostat** starts the boiler (through its relay) | **None.** GT already starts the boiler; with GT on the *Whole house* zone the form does not offer a heat source. |
| A room **relay** starts the boiler or a heater directly | **None.** The relay is already controlled by the integration; with a relay on the *Whole house* zone the form does not offer a heat source. |
| **TRVs** or zone valves, and the boiler has a relay or a thermostat in Home Assistant | **Pick the boiler** (or its relay). The integration starts it when rooms ask for heat. |
| TRVs, and the boiler is started by a thermostat that is **not in Home Assistant** | Nothing to pick. It works, but the learning is not reliable (see [chapter 7](07-optimal-start-stop-and-learning.md#when-it-is-not-recommended)). |

Why it matters: a TRV only opens or closes the radiator valve. If the boiler
does not start, the radiator stays cold.

The full choice of the setup, with every kind of home, is in
[chapter 2](02-install-and-house.md#which-setup-for-my-house). A device used by
the *Whole house* zone or by a room cannot also be the *Heat source* (one
device, one role).

**A thermostat (Generic Thermostat or another) or a relay on the whole house,
plus rooms with TRVs.** The boiler then runs only when the whole-house zone asks
for heat (after its own sensor). A TRV room that needs heat while that sensor is
warm stays cold: the integration cannot start the boiler for it. The way out:
the boiler relay as *Heat source* instead of on the whole house (with a
thermostat that also starts the boiler, a relay wired in parallel with it), or
the thermostat used as *Heat source* (with *Start and stop the source by its temperature*) instead of on the whole
house.

## How the integration controls the heat source

The source can be a `switch`, an `input_boolean` or a `climate` (e.g. the boiler
thermostat). A `switch` or an `input_boolean` is turned on and off.

A `climate` (a Hive, Nest, Tado or Netatmo thermostat, a Generic Thermostat)
starts the boiler only by its own target and sensor: switched to `heat` with a
low target it would not fire it. So with **Start and stop the source by its
temperature** (on by default) it stays in its heat mode and gets:

- to **start**: the *Maximum temperature* of the house (25 °C by default), not
  above the maximum of the thermostat;
- to **stop**: the *Heat source idle temperature*, by default the *Frost
  protection* temperature of the house (7 °C), not below its minimum. At the
  frost protection it does not heat by its own sensor meanwhile, but still
  protects the house against frost if Home Assistant stops.

**Heat source idle temperature** (optional, only with *Start and stop the source by its temperature*): a higher value,
e.g. 17.5 °C, lets the thermostat keep its own area at that temperature by its
own sensor while no room asks. Useful when it also heats radiators **without
TRVs** (a hallway thermostat, TRVs only in some rooms): those rooms are then
kept at about that temperature, and a TRV room that asks still gets the maximum.
It must be below the maximum of the house. Do not raise the house's *Frost
protection* for this: it is also the temperature of Off mode and of an open
window, and the lowest any level can go.

A target set on it by hand is taken back. Without *Start and stop the source by its temperature*, or for a
thermostat without a target temperature, only its mode is switched: `heat` (or
`auto`, without `heat`) to start and `off` to stop; it then heats by its own
target, which must be above its sensor. Turn it off for a heat pump or a boiler
with its own heating curve or water temperature: those stay controlled by the
device. The option is asked when the primary or the secondary source is a
thermostat, and applies to both.

> **Example (a Hive in the hallway, TRVs in the rooms):** the living room asks
> for heat, the Hive gets 25 °C and fires the boiler although the hallway is at
> 20 °C; once the living room is warm it gets 7 °C and the boiler stops.

It **starts** the source when:

- at least *Rooms needed to start the heat source* rooms ask for heat (1 by
  default, i.e. any; [secondary rooms](#when-a-room-heats) do not count), or
- a room is in **frost protection** and needs heat. Frost protection starts the
  source alone, without the rooms needed and even in a pause.

> **Only one room should start the boiler** (e.g. the living room with the
> thermostat it always had): leave *Can start the house heat source* on for
> that room and turn it off for the others, which become secondary rooms. Several
> rooms can start it too (the living room and the bedroom), the rest secondary.
> This replaces the *Reference room* of versions before 2.6.5.

It **stops** the source when the condition is no longer met.

**Minimum times**: *Heat source minimum on time* and *Heat source minimum off
time* (0 by default, that is no wait: the source follows the heat demand at
once). A larger value protects a boiler without its own anti-cycling from
frequent starts and stops. They hold over a Home Assistant restart too. When a minimum time ends,
the integration checks again at once.

> [!WARNING]
> **TRVs on every radiator: a bypass or a radiator without a TRV.**
>
> When the last room stops asking for heat (it reached its target), its TRVs
> get the target and it is up to them: many close fully (their sensor sits next
> to the warm radiator), some keep the valve slightly open. The heat source runs
> on until its minimum on time ends, when one is set, and the heat left in it
> and in the pipes still needs a way through. The installation should give the
> water one, as with plain mechanical TRVs: an automatic bypass, a boiler with
> an internal bypass, or one radiator without a TRV (often in the bathroom).
> Without one, choose a short *Heat source minimum on time* or 0 (the default),
> and consider *Keep the last TRV open* (below).

**Keep the last TRV open** (off by default; only with a *Heat source* and a
room with TRVs on it): when no
room asks for heat any more, the TRVs of the last room that asked stay open, so
the heat left in the source and the pipes has a way through, as with a bypass,
and the valve does not move again during the night (less noise, less battery).
When several rooms stop together, the one furthest below its target is chosen.

- The TRVs get the maximum temperature of the room (within the TRV's own
  maximum); TRVs commanded *On / off* stay on. TRVs commanded by *Preset* get
  that temperature too, as for the valve exercise, and their preset again
  afterwards.
- The room asks for no heat meanwhile: the heat source stays off. Its target
  stays the one of its rule (the card shows it, and the reason *Kept open for
  the heat source*).
- It ends when another room asks for heat, when a stronger rule takes the room
  (window, manual change, pause, mode Off or Summer, out of season, warm
  outside, valve exercise), or when the room itself is cold enough to ask for
  heat (its target minus the cold tolerance); the TRVs then get the target again.
- What you accept by turning it on: the room may get warmer than its target
  (by the heat left in the installation), and its learning skips the time it
  is kept open (an open radiator would look like a room that cools slowly).
- Rooms with relays, with a Generic Thermostat or that do not heat from the
  heat source of the house are never kept open.

**Top up while the boiler runs** (per room, off by default; only for a room
with TRVs or relays that heats from the *Heat source*, not a Generic
Thermostat, which decides its relay by itself): while the boiler runs for other
rooms, a room that is a little below its target, less than its cold tolerance (0.3 °C
by default), so it does not ask for heat yet, opens its TRVs or relay and heats
up to its target. It would ask soon and start the boiler again; this way the
boiler starts less often.

For a **secondary room**, which never starts the boiler, it is for comfort: the
room catches the heat while the boiler runs for other rooms, so it does not
stay below its target until another room starts the boiler again.

- The TRVs get the maximum temperature of the room, as when kept open; a relay
  is turned on. The target of the room stays the one of its rule (the card
  shows the reason *Topped up while the heat source runs for other rooms*).
- The room asks for no heat meanwhile: it never starts the boiler, never keeps
  it running and does not count for *Rooms needed*.
- It ends at the target, when the boiler stops, or when a stronger rule takes
  the room (window, manual change, pause, mode Off or Summer, warm outside, the
  optimal stop). A TRV still heating inside the cold tolerance afterwards does not
  start the boiler again; below it, the room asks for heat as usual.
- Once topped up to its target, the room is not topped up again until it fell
  by the whole cold tolerance and asked by itself (a sensor of a tenth of a degree would
  otherwise start and stop it again and again). When its target changes (e.g.
  from 18 to 21 °C at 06:00), it is looked at again against the new target.
  This holds only for a top up: a room that reached its target by its own
  heating (it asked for heat) can still be topped up later.
- With a circuit, only while that circuit is already open (no pump is started
  for a few tenths of a degree). Its learning skips that time, as when kept
  open.
- With *Keep the last TRV open*: the room kept open is not topped up. When
  another room asks for heat and the room kept open is inside its cold tolerance,
  it goes on topped up at once: its TRVs stay open, without getting the
  target in between.

**In a pause** the integration does not control the source nor the circuit
relays, with one exception: frost protection, for which it turns on the circuit
of the room and the source and turns them off again when no longer needed (also
after a restart during the pause). A circuit already on or off when the pause
began is left as it is.

**Right after Home Assistant starts**, until the first periodic check
(*Periodic check every*), the source and the circuit relays stay as they were
found, again except for frost protection: the devices show their restored state
until they report again, and an old *heating* of a TRV would start the source
for a few seconds. The rooms get their commands at once all the same. Added or
reloaded while Home Assistant runs, the integration controls the source at once.

**Rooms needed example.** You have four TRV rooms and *Rooms needed* 2. Only the
bedroom asks for heat: the boiler does not start, and the card shows in the
bedroom *Not heating: waiting for other rooms: 1 of 2 ask for heat*. When the
living room asks too, the boiler starts.

## Heating circuits

Some houses have several heating circuits on one boiler, each with its own
pump or zone valve: floor heating and radiators, the ground floor and the
upper floor. The boiler must not run while every circuit is closed.

1. In the options of the house, at the heat source, pick the **Circuit
   relays** (`switch` or `input_boolean`), one per circuit. Without a *Heat
   source* see [Zone valves without a heat source](#zone-valves-without-a-heat-source).
2. In each room on the boiler, pick its **Circuit** (the step after its
   devices; shown only when the house has circuit relays). A room without one
   works as before.

What the integration does:

- When a room asks for heat, the relay of its circuit is turned on **first**,
  then the boiler.
- When no room of a circuit needs it any more, the boiler stops **first**
  (after its minimum on time, if set), then the relay is turned off. While
  another circuit keeps the boiler running, a circuit no longer needed is
  closed at once.
- The boiler is not started for a room whose circuit is off (unavailable, or
  turned off by hand): the card says *its circuit (…) is off*.
- A secondary room does not open its circuit; it heats while its circuit is
  open for another room.
- Frost protection opens the circuit and starts the boiler.
- *Keep the last TRV open* keeps the TRVs of that room open, but its circuit
  closes once the boiler is off, so a pump does not run all night.
- A room waiting for *Rooms needed* does not open its circuit: the circuits
  open only when the boiler is to start.
- In a pause the circuits are not switched, except for frost protection.
- A circuit relay unavailable longer than *Alert when a device is unavailable
  longer than* is an important alert: the rooms of its circuit get no heat, and
  with *Rooms needed* above 1 the boiler may not start for the other rooms
  either (their pumps may then run without it). Repair the relay, or change the
  circuits of the house.
- No delays: the relay does not wait for a pump to run up or a valve to
  open.

### Zone valves without a heat source

Zone valves wired to the boiler (one per floor, say) start it themselves
when they open, through their end switch: the boiler is not in Home Assistant,
only the valve relays are. Then leave the *Heat source* empty: the next page
asks only for the **Circuit relays**, and each room gets its **Circuit** on the
step after its devices.

- The valve of a circuit opens while a room of it asks for heat, and closes
  as soon as none does (there is no boiler to wait for). The boiler follows the
  valves.
- *Rooms needed*, secondary rooms and the minimum times belong to a heat
  source: they do not apply here; every room with a circuit opens it.
- Frost protection opens the valve; in a pause the valves are not switched,
  except for frost protection.
- The card says *its circuit (…) is off* while a room asks for heat and its
  valve is closed or unavailable, and the unavailable valve alert works as
  above.
- The heating time and the learning follow the rooms (no heat source to
  watch), as in a house without one.

## Secondary heat source

Some houses have two heat sources for the same rooms: a heat pump next to the
boiler, a gas boiler next to an electric one. Only one of them runs at a time.

1. In the options of the house, at the heat source, pick the **Secondary heat
   source** under the *Heat source* (the same kinds: `switch`,
   `input_boolean`, `climate`).
2. On the next page, the **Automatic choice of the source** (optional), then
   on the last page what it needs and the **Switching time**.

The house then gets a *Heat source* select, and the card a row of buttons with
the names of the two devices: `Automatic | Boiler | Heat pump`.

- **Primary** or **Secondary**: only that source heats, whatever the criterion
  says. A choice made by hand applies at once.
- **Automatic** (only with a criterion): the criterion decides, *on* = the
  secondary source:

| Criterion | The secondary source heats while… | Uses |
| --- | --- | --- |
| PV surplus | the PV sensor is above its threshold | *PV surplus sensor* and *Surplus from* (Energy) |
| Cold outside | the outdoor temperature is below *Secondary source below* | the outdoor sensor or the weather entity |
| Cheap power | the price is at or below *Low price up to* | the price sensor (Energy) |
| Your own entity | the entity you choose is on | any `binary_sensor`, `input_boolean` or `switch` |

Only the criteria the house has set up are offered. The source changes only
once the criterion has stayed changed for the *Switching time* (15 min by
default), so a cloud does not switch the sources back and forth. The card shows
the source in use and, while Automatic waits, when it will change. While the
criterion is unknown (its sensor unavailable) the source stays as it is; a gap
shorter than the *Switching time* does not start the waiting again, a longer one
does.

Example: the boiler as the heat source, the heat pump as the secondary one,
the criterion *PV surplus*. While the panels give more than the threshold the
heat pump heats (and with *Adjustment with surplus* the rooms go a little
higher, so the floor stores heat); in the evening the boiler takes over.

Or the other way round: the heat pump as the heat source, the gas boiler as the
secondary one, the criterion *Cold outside* below −5 °C.

What the integration does:

- The source not in use is kept off (a boosted thermostat at its idle
  temperature). At a change, the old one stops first, after its own minimum on
  time; then the new one starts, after its own minimum off time. Each source
  keeps its own minimum times.
- If the chosen source is unavailable and the other one works, the other one
  heats. Unavailable longer than *Alert when a device is unavailable longer
  than*: a warning that says which one heats meanwhile; both unavailable: the
  important alert, as with one source. Back, the chosen one heats again; but
  when meanwhile the criterion has gone to the one already heating and waits
  for the switching time, that one goes on (not the chosen one for a few
  minutes and back), and becomes the chosen one once the criterion has held.
- Rooms, circuits, *Rooms needed*, the minimum times and the pause work as with
  one source. In a pause the sources are not switched, except for frost
  protection.
- The learning of the rooms is one for both sources: a heat pump on floor
  heating heats more slowly than the boiler, so the rooms learn an average.
- With *PV surplus*, use the production of the panels or a surplus that
  includes the heat pump: an export sensor drops as soon as the heat pump
  starts, and the sources would switch back and forth.
- A heat pump connected only to the floor heating (the radiators stay on the
  boiler) is not covered: both would have to run at once, on different
  circuits. Use an automation there. A hybrid unit that chooses by itself
  (one thermostat for both) needs no secondary source.

## Second device in a room

Many rooms have a second way to heat besides their radiators or floor: an air
conditioner, an air-to-air heat pump, an electric heater, an infrared panel, a
towel rail on a smart plug. The **Second device** of a room lets SHC switch it
itself, for that room only. The heat source of the house (and its secondary
source) stays as it is.

It is set in the room options, at **Windows and other heat sources**: the field **Second
device** (a `climate` thermostat, or a relay such as a `switch`). With a device
chosen, after the schedule come the forms **Second device**. Without one,
nothing changes and nothing more is asked.

It is not one of the room's own devices, nor one of the *Other devices that
heat the room*: those are the devices used by hand, which SHC only reads.

### Two ways to use it

| Switch | What the second device does |
| --- | --- |
| **Use it instead, by a condition** | While a condition is met, it heats the room **instead of** the room's own heating. The room's own devices step back, as when [another device heats the room](09-windows-manual-safety.md#another-device-heats-the-room), and the room asks the heat source of the house for nothing. Otherwise it stays off. |
| **Use it as a help** | While the room is far below its target, it heats **together with** the room's own heating, and stops close to the target. |

At least one is needed; both may be on. With both: while the condition is met
only the second device heats; otherwise the room's own heating heats and the
second device helps when the room is far below the target.

*Instead* is not offered for plain radiators (no TRV, no relay): they heat
whenever the boiler runs, so they cannot step back. There the second device can
only help.

A second device is taken as a device that makes its own heat (an air
conditioner, an electric radiator). **A TRV on the boiler set as the second
device does not start the boiler and does not open a circuit**: it gets hot
water only while the boiler runs for the room's own heating or for other rooms,
and while its circuit is open. Used as a help, the boiler already runs then for
the room's own heating; its circuit has to be open (no circuit relay, or opened
for other rooms). Used instead, the room asks the boiler for nothing, so the
radiator stays cold unless other rooms ask for heat.

### The forms

**Second device: how it is used** shows only what applies:

| Field | When | Default | What it does |
| --- | --- | --- | --- |
| How the thermostat is commanded | a `climate` device | Temperature | *Temperature*: it gets the target of the room and keeps it with its own sensor (most air conditioners). *On / off by the room sensor*: the room temperature turns it on and off, with the tolerances of the room; while on it gets the room's target plus 2 °C (within the maximum of the house), so it heats, and a device left on when Home Assistant stops does not heat to the maximum. A relay is always switched by the room temperature. |
| Used instead while | Instead | Solar surplus | The condition: *Solar surplus*, *Cheap power*, *Mild outside*, *Cold outside*, *Your own entity*. Only the ones the house has set up are offered. |
| Switch once the condition has held for | Instead | 15 min (0 – 240) | How long the condition must stay changed before the room switches, so a cloud does not switch it back and forth. |
| Degrees added on the second device | Instead | 0 (0 – 3 °C) | While it heats instead, its target is this much higher, e.g. 2 makes 19 °C into 21 °C, to store the cheap energy as heat. Not on Away or frost protection, never above the maximum temperature. It **replaces** the surplus adjustment of the house for this device (they are not added). |
| Help when the room is below its target by | Help | 1 °C (0.2 – 5) | The help starts this far below the target. It stops close to the target: at the cold tolerance of the room below it, or at half this value when that is smaller. |
| Help during the optimal start too | Help, with optimal start on | off | During an optimal start the second device helps from the beginning, so the level is reached sooner. |
| Help only while a condition is met | Help without Instead | off | The help only while a condition is met (e.g. cheap power), chosen on the next form. With Instead on, the help uses no condition of its own. |

Then, only when the condition needs a value, **Second device: the condition**:

| Condition | Field | Default |
| --- | --- | --- |
| Solar surplus | *Solar surplus from*: the value the PV surplus sensor of the house must reach | 1000 W |
| Mild outside / Cold outside | *Outdoor temperature*: used while it is warmer (Mild) or colder (Cold) than this | 5 °C |
| Your own entity | *Entity*: used while it is on (`binary_sensor`, `input_boolean`, `switch`) | – |

*Cheap power* needs no value: it uses the price sensor and the *Low price up to*
(or the low price entity) of the house, as the [dynamic tariff](#dynamic-tariff).

The 5 °C of *Mild outside* is only a starting value: set the outdoor
temperature from which the device heats well enough (or cheaply enough) for
you. Example: an air conditioner that is cheaper than gas above 3 °C gets *Mild
outside* and 3 °C.

With *Solar surplus*, mind the power of the device: a sensor of the power sent
to the grid drops as soon as the device starts, and the room would switch back
and forth. The production of the panels avoids that.

Checks of the forms: a relay (or a thermostat turned on and off) needs a room
temperature sensor; a condition needs what the house uses for it (PV sensor,
price sensor and low price, outdoor sensor or weather).

### What it follows

Instead, the second device gets the target the room would have: the schedule,
the levels, optimal start and stop, presence, *Used by*, vacation, Away, the
manual changes. It stays off, and the room's own heating decides, with:

- a window open, the mode *Off*, *Summer*, outside the heating season, warm
  outside (the outdoor cutoff);
- frost protection: the minimum is kept by the room's own heating;
- a manual change made on the room's own devices (a TRV turned by hand): it is
  kept as any manual change, 2 hours by default, on the room's own heating.

In a pause nothing is sent to it: it stays as it was, so if it was heating, it
keeps heating. One switched by the room temperature (a relay, or a thermostat
commanded *On / off*) is still turned off when the room reaches the maximum
temperature of the house. After the pause SHC decides again.

**Taken out of the room while it heats**, it is turned off once after the room is
saved, also in a pause, but only if SHC turned it on. One turned on by hand, set to
cool, or still used by SHC (another room, the heat source, a circuit) is left alone.
One that is unavailable then is turned off when it is back. The same goes for the
relay of a room (or a thermostat commanded *On / off*) and for a deleted room.

A temperature set by hand on the second device while it heats instead becomes
the manual change of the room, kept on the second device. A temperature set from
the card goes to the second device too.

The room's own heating takes over at once, and the card says why, when the
second device:

- is unavailable (when it should stop then, it is turned off as soon as it is
  back: it stays SHC's until it is seen off, also over a restart);
- was turned off by hand (until the condition ends, or the choice changes);
- was set to cool, dry or fan by hand (left alone);
- cannot go as low as the target (e.g. an air conditioner whose minimum is 16 °C
  and an Eco level of 15 °C);
- would be switched by the room temperature, and the room has none now;
- is a thermostat without a *Heat* mode (only *auto* or *heat/cool*): it might
  cool a room warmer than its target, so it is never used (the form does not
  accept one either).

**How it is commanded.** As the room's own thermostats: a temperature it shows
within half its step is held (an air conditioner with a step of 1 °C showing
22 for 21.7 is neither sent it again nor taken as a manual change), and a late
report of an older value, in the minutes after a command (devices that answer
through their cloud), is not a person's change. A command it does not take is
sent once more after 2 minutes, then not again for half an hour, so a device
that beeps at each command is not sent one every few minutes.

While the second device heats instead, the room never keeps a valve open for the
boiler and is not topped up; the valve exercise waits until it is over.

A device switched by the room temperature (a relay, or *On / off by the room
sensor*) keeps the *Minimum on time* and *Minimum off time* of the room, when
the room has them.
The *Child lock* of the room covers the second device too: a temperature set on
it, or turning it off, is undone while SHC uses it. Unavailable longer than
*Alert when a device is unavailable longer than*: the same alert as for the
room's own devices.

An air conditioner turned on by hand (not by SHC) counts as another device
heating the room: the room steps back, as with the *Other devices that heat the
room*.

A device on (or heating) at the moment it is added as the second device is
SHC's from the start: SHC turns it off when the room doesn't need it, so it
doesn't need turning off first. Turned on by hand after that, it counts as
above.

### The choice of the room

With *Instead* on, the room gets a select **Second device** and the card a row
of buttons under the arc: `Automatic | Main | Second` (the name of the device
shows when the pointer rests on *Second*, and in the chip).

- **Automatic**: the condition decides.
- **Main** (*Main heating* in the select) or **Second** (*Second device*): only
  that one heats, whatever the condition says. A choice made by hand applies at
  once.

Under *Now* a chip says what heats and why: *Heating with AC · solar surplus ·
23 °C*, *AC helps · far below the target*, or *AC turned off by hand: the room's
own heating heats*. A tap opens the device. A folded room, a tile and the list of
rooms of the panel show a small icon while the second device heats or helps.

### Heating time and learning

The heating time of the second device is apart: the sensor *Heating time of the
second device*, a row *Second device · today* under the room's own heating time
in the card details (a tap changes the period, as for the room's), and a row
under its room in the panel's *Statistics*, on the same scale, without a share
(the shares are those of the rooms' own heating). The heating time of the room
counts only its own heating. The panel's *History* tells when the second device
started (instead or helping, and why), stopped, or could not be used.

While the second device heats, the learning of the room waits: the room warms
faster than by its own heating, and that would spoil what it learned. The alert
*Heating without effect* is not raised then either.

### Examples

- **Radiators with TRVs and an air conditioner, solar panels.** Instead, *Solar
  surplus* from 1500 W, 2 degrees added. At noon the air conditioner heats the
  living room to 23 °C (21 + 2), the TRVs close, the boiler stays off for that
  room; in the evening the TRVs take over.
- **Underfloor heating and an electric heater.** Help, 1.5 °C, with the optimal
  start. On a cold morning the heater starts with the floor and stops near the
  target, while the floor goes on alone.
- **Boiler and air-to-air heat pump in the bedroom.** Instead by *Mild outside*
  above 3 °C, and Help. In autumn the heat pump heats alone; in January the
  radiators heat and the heat pump helps when the room is far below its target.
- **Bathroom with plain radiators and a towel rail on a plug.** Only Help is
  offered; the room needs its temperature sensor, which switches the plug.
- **A room with the Generic Thermostat.** The second device works the same: the
  Generic Thermostat steps back while it heats instead.
- **The Whole house zone.** It may have a second device too, e.g. one air
  conditioner in an open flat. Used instead, the heat source stops for the whole
  house while the condition is met (rooms without an air conditioner get no heat
  meanwhile); as a help, it only adds to it.

## When a room "heats"

For the learning and the heating time, a room **heats only while its source
runs**:

- Generic Thermostat: when it reports heating (`hvac_action`);
- relay: when it is on;
- on / off thermostat: when it reports heating (`hvac_action`), else when it
  is on;
- thermostat or TRV commanded by *Temperature*: when it reports heating
  (`hvac_action`), else from the cold tolerance below its set temperature up to
  the hot tolerance above it, like a relay;
- with a *Heat source* set: in addition, only while the source runs (not for a
  room with *Heats from the heat source of the house* off).

**Rooms with their own heat.** In a house with a *Heat source*, a room heated
otherwise (an electric heater, a heat pump, an air conditioner) has *Heats from
the heat source of the house* off, in its devices step. It then does not start
the boiler (neither for *Rooms needed* nor for frost protection) and heats while
its own device runs.

**Secondary rooms.** A room on the boiler can be made secondary: in the step
after its devices, *Can start the house heat source* off (on by default; asked
only when the room heats from the heat source of the house). A secondary room
never starts the boiler for itself, does not count for *Rooms needed* and is
not the cold room of the *Alert when a room stays colder than*; its
TRVs, valves or relays still open while it is below its target, so it takes
heat only while the boiler runs for another room. Good for rooms that should
not be cold but need not be warm at a set time: enclosed balconies, a guest
room, a hall, a storage room. On a mild day the boiler may run little, so a
secondary room may stay below its target for hours. Frost protection still
starts the boiler for it, for safety. Its learning and heating time count only
while the boiler runs, as for every room of the boiler. A secondary room asking
for heat does not end *Keep the last TRV open*.

A room that asks for heat while the source waits for other rooms cools down,
and this is learned as heat loss. While the state of the source is unknown,
nothing is learned.

## When a room below its target does not heat

The card says why, and the *Decision* sensor has the `no_heat_reason`
attribute:

| Reason | Meaning |
| --- | --- |
| the room is within the thermostat tolerance | only a little below the target, the thermostat still waits |
| within the cold tolerance of … | the relay waits for the room to fall to target − cold tolerance |
| stopped early: the heat already given still takes the room to ~… | *Use the learned inertia*: the room still warms by itself up to that |
| the relay waits for its minimum on / off time | relay protection |
| the heat source waits for its minimum on / off time | boiler protection |
| waiting for other rooms: X of Y ask for heat | *Rooms needed* |
| a secondary room: it takes heat when another room starts the heat source | *Can start the house heat source* off |
| its circuit (…) is off: the pump or valve does not run | the circuit relay of the room is off or unavailable, see [Heating circuits](#heating-circuits) |
| the heat source is off / its state is unknown | the boiler does not run or nobody knows |
| the thermostat is off | the room thermostat is `off` |

## Alerts about the source

- **The heat source is unavailable** longer than *Alert when a device is
  unavailable longer than* (15 minutes by default): then nothing heats, not even
  frost protection. With a [secondary heat source](#secondary-heat-source) that
  works, it heats meanwhile and the alert is only a warning.
- **A circuit relay is unavailable** longer than the same time: the rooms of its
  circuit get no heat (see [Heating circuits](#heating-circuits)).
- **Alert when a room stays colder than** (in the *Alerts* options, 0 = off by
  default, shown only with more than one room): a room stays this many degrees
  below its target while others are warm (stuck valve, window left open).

## If Home Assistant stops

The integration turns the boiler, the relays and the TRVs on and off; if Home
Assistant stops (a crash, an update, a power cut of its machine), what was on
stays on until it runs again. Two things limit that:

- a relay that turns itself off when no command comes for a while (many
  ESPHome and Zigbee relays have such an option, under names like *auto off* or
  *inching*);
- the boiler's own thermostat or limit, kept as the last ceiling: set it a
  little above the warmest room you want, not at its maximum.

TRVs are safer: they keep the temperature last sent to them.

## Dynamic tariff

With an *Energy price sensor* (e.g. Nord Pool, Tibber):

- at a **high price** (*High price from* or above), *Adjustment at high price*
  is added (−1 °C by default): the house is a bit colder while energy is
  expensive;
- at a **low price** (*Low price up to* or below), *Adjustment at low price* is
  added (+0.5 °C by default): the house warms a bit more while it is cheap.

The thresholds are in your sensor's unit (e.g. €/kWh). An empty threshold turns
its adjustment off.

**Thresholds that move with the prices.** With a dynamic tariff a price is high
or low compared to the other hours, not to one fixed number. Each threshold can
come from an entity instead (*High price from (entity)*, *Low price up to
(entity)*): a template sensor or an `input_number`. Its value now is used
instead of the fixed one and followed when it changes; while it has no value
(unavailable, unknown), there is no adjustment from it. E.g. 15% above and 10%
below the average price of the day:

```yaml
template:
  - sensor:
      - name: "Price high threshold"
        unit_of_measurement: "€/kWh"
        state: "{{ (state_attr('sensor.energy_price', 'average') | float(0) * 1.15) | round(3) }}"
      - name: "Price low threshold"
        unit_of_measurement: "€/kWh"
        state: "{{ (state_attr('sensor.energy_price', 'average') | float(0) * 0.90) | round(3) }}"
```

The name of the attribute (`average` above) depends on your price integration;
some give the coming hours only through an action, then a trigger-based template
sensor is needed.

**Example** (chosen values): high price from 0.30, the default adjustment
−1 °C, `home` 21 °C. When the price is 0.34, the target is 21 − 1 = 20 °C.

## PV surplus

With a *PV surplus sensor* (the power exported to the grid, in W): while the
surplus is at least *Surplus from* (1000 W by default), *Adjustment with
surplus* (+0.5 °C by default) is added. Useful only with electric heating or a
heat pump: you use your own energy instead of selling it cheaply. With a
boiler and a heat pump, the [secondary heat source](#secondary-heat-source) can
also switch to the heat pump while there is surplus.

The energy adjustments add up with the others (compensation, solar gain), the
sum is limited to ±3 °C and never applies to a frost protection (see
[chapter 6](06-weather.md#how-the-adjustments-add-up)).

## Heating time

- **Heating time** of every room: how long the room heated (while its source
  ran).
- **Heating time** of the house: how long the heat source ran; without a
  source, how long at least one room heated.
- **Heat demand** (binary sensor) of the house: whether heat is asked for now; of
  a room: whether the room asks, with the `heating` attribute (whether its
  source runs).

The time sensors are increasing totals (hours), so Home Assistant keeps them in
the long-term statistics. The card shows the time per day, week or month (see
[chapter 10](10-card.md)).
