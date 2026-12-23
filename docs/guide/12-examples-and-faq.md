# 12. Examples and questions

*[Română](12-exemple-si-intrebari.ro.md) · [Contents](README.md)*

## Complete setups

### A. Flat with a boiler and one Generic Thermostat

**What you have:** a gas boiler started by a relay, a Generic Thermostat in the
living room, two people with the Home Assistant app on their phones.

1. Create the house: the people, the city zone as *nearby zone*, *At least one
   person is home*.
2. *Heating of the whole house*: Generic Thermostat, its entity.
3. In Generic Thermostat set the presets (e.g. `home_temp` 21, `sleep_temp` 18,
   `eco_temp` 17, `away_temp` 15).
4. Options → *Weather and season*: the weather entity, *Turn heating off when it
   is warm outside*, the season *Between dates*.
5. The *Whole house* zone → *Reconfigure room*: the window sensor, the schedule,
   *Optimal start*.

**What happens on a workday** (with the default schedule
`workday: 00:00 sleep, 06:00 home, 22:00 sleep`):

| Time | What happens |
| --- | --- |
| 04:50 | The optimal start turns the boiler on (e.g. with 70 learned minutes before 06:00) |
| 06:00 | `home`, the living room is already at 21 °C |
| 08:10 | The last person leaves at 08:00; after the 10-minute delay the house state is *nearby* (in town): `eco` |
| 17:30 | Someone comes home: `home` |
| 22:00 | `sleep` |

Leave *Heat source* empty: Generic Thermostat already starts the boiler.

### B. House with TRVs in every room

**What you have:** a boiler with a Shelly relay in Home Assistant, Zigbee TRVs
in the bedroom, the living room and the office, window sensors.

1. Create the house, *Heating of the whole house*: *Each room heats separately*.
2. Add one room each: *Other thermostats / TRVs*, command *Temperature*, the
   levels, the window sensor; optionally a wall sensor with *Offset*
   calibration; the valve exercise.
3. Options → *Heat source and heat demand*: *Heat source* = the Shelly relay of
   the boiler; *Rooms needed* 1.

Now, when a TRV asks for heat, the integration starts the boiler; when none asks
any more, it stops it.

### C. Electric heating with smart plugs and PV

**What you have:** electric heaters on smart plugs, temperature sensors in every
room, solar panels with an exported power sensor.

1. Every room: *Switch (relay)*, the plug, hysteresis 0.3 °C, minimum times 0,
   the room sensor (required).
2. Options → *Energy*: the surplus sensor, *Surplus from* 1000 W, *Adjustment
   with surplus* +1 °C.

During the day, with sun, the rooms go 1 °C higher (e.g. 21 + 1 = 22 °C) on your
own energy, and use less in the evening.

### D. Night shifts

You work nights from Monday to Thursday and sleep in the morning.

1. Options → *Workdays and calendar*: *Schedule day starts at* 05:00.
2. The schedule: `workday: 05:00 sleep, 14:00 home` and `weekend: 05:00 home`.

The schedule day now starts at 05:00. On Friday between 00:00 and 05:00 (still at
work) Thursday is used, i.e. the `workday` profile with `home` from 14:00. At
05:00 Friday begins: you sleep (`sleep`) until 14:00.

### E. Boiler with a relay and zone pumps

**What you have:** a boiler started by a relay, two zones of the house, each with
its own pump on a smart plug, and a temperature sensor (or a thermostat that
reports its temperature) in each zone.

1. Create the house, *Heating of the whole house*: *Each room heats separately*.
2. Options → *Heat source and heat demand*: *Heat source* = the relay of the
   boiler.
3. Add one room per zone: *Switch (relay)*, *Switches (relays)* = the plug of
   that zone's pump, *Heats from the heat source of the house* on, the
   temperature sensor of the zone.

A zone that needs heat turns its pump on and the boiler starts; when no zone
asks any more, the boiler stops. The boiler relay is set **once**, at the house,
not in the zones: a device has one role, so the same relay cannot be the relay
of two rooms.

### F. A boiler thermostat as the heat source, TRVs in some rooms

**What you have:** a thermostat that starts the boiler (in the hallway, for
example), TRVs in a few rooms, plain radiators without valves in the others.

1. Create the house, *Heating of the whole house*: *Each room heats separately*.
2. Options → *Heat source and heat demand*: *Heat source* = the thermostat; on
   the next page *Start and stop the source by its temperature* on, and *Heat
   source idle temperature* for the rooms without valves (e.g. 18.5 °C).
3. Add a room for each room with TRVs: *Other thermostats / TRVs*, command
   *Temperature*.

While a TRV room asks for heat, the thermostat gets the maximum and the boiler
runs; while none asks, the thermostat keeps its own area at the idle
temperature by its own sensor, which also warms the rooms without valves. The
thermostat cannot also be the device of a room. For those rooms only at certain
hours, see the next setup.

### G. Radiators without valves on a schedule

**What you have:** setup B or F, plus rooms with plain radiators (no TRV, no
relay) that should be kept warm only at certain hours.

1. Add a room for them: *Switch (relay)*, leave *Switches (relays)* empty,
   *Heats from the heat source of the house* on.
2. Its *Temperature sensors*: a sensor in one of those rooms.
3. Its schedule: e.g. `home` only in the hours you want, a lower level the rest
   of the time.

While that room is below its target it starts the heat source like any room;
the rest of the time it asks for nothing. (Without a heat source of the house,
such a room has nothing to heat it: it is told in *Settings → Repairs*.)

### H. TRVs that measure next to the radiator

**What you have:** TRVs that read too warm (they sit on the radiator) and a room
sensor in each room.

1. In the room: the room sensor in *Temperature sensors*, *TRV calibration* =
   *External temperature input* (or *Offset* when the TRV has no input for an
   outside temperature).
2. Optionally *Heat by the room sensor*: the room then asks for heat by its
   sensor, not by what the TRV reports. *Temperature while heating* sets what
   the TRVs get meanwhile: empty = the maximum of the house (the TRV stays open
   until the room is warm); the lowest value = the target itself (the TRV also
   stops at the target by itself if Home Assistant is down).

The *Decision* sensor of the room shows in `device_trust` whether the report of
each TRV is believed, and why not when it is not.

### I. One boiler, several heating circuits

**What you have:** a boiler, a zone valve or a pump per floor on relays, TRVs in
the rooms of each floor.

1. Options → *Heat source and heat demand*: *Heat source* = the relay of the
   boiler, and *Circuit relays* = the relays of the floors.
2. In each room, on the page *Heat source of the house*: its *Circuit*.

A room that asks for heat opens its circuit first, then the boiler starts; when
no room of a circuit needs it, the boiler stops first and the circuit closes
after it. If a circuit relay is removed from the house later, its rooms are
told in *Settings → Repairs*.

### J. TRVs on a boiler and an air conditioner on solar surplus

**What you have:** TRVs in the living room on a gas boiler, an air conditioner
in the same room (heat pump in heating mode), solar panels with a sensor of
their production.

1. Options → *Energy*: the *PV surplus sensor*.
2. Living room → *Windows and other heat sources*: *Second device* = the air conditioner.
3. After the schedule: *Use it instead, by a condition*; *Used instead while* =
   *Solar surplus*; *Solar surplus from* = 1500 W (the panels must cover the
   air conditioner, about 1000 W, with some left); *Degrees added* = 1.

On a sunny day, once the panels give 1500 W for 15 minutes, the air conditioner
heats the living room to 22 °C (home 21 + 1) and the TRVs close; the boiler
starts only for the other rooms. When the sun goes, the air conditioner stops
and the TRVs heat again. The card shows *Heating with Living AC · solar surplus*
and the buttons `Automatic | Own heating | Living AC` for a choice by hand.

With *Use it as a help* on as well, in the evening the air conditioner also
helps the radiators when the room is more than 1 °C below its target.

## Frequent questions

**Do I have to add rooms?**
No, if you have one thermostat. The *Whole house* zone is enough. Add rooms only
for rooms with their own valves or thermostats.

**Can I change the temperature by hand?**
Yes. The integration recognises it as a manual change and keeps it (2 hours by
default). With *Child lock* on, the change is undone at once.

**Why does the heating not start?**
Look at the room decision in the card. If it is below the target and does not
heat, the card says why (*Not heating: …*). Common reasons: an open window, warm
outside, pause, mode Summer, outside the season, the minimum time, other rooms
needed.

**Why is the room on `eco` although I am home?**
Check the *Presence* sensor: maybe the phone reports wrongly (then the house state is
*nearby*). Or the room has occupancy sensors that did not detect you for *Eco
after no occupancy for* minutes.

**I set a very low level in Generic Thermostat, but the room stays warmer.**
No target can be below the frost protection. For Generic Thermostat the frost
protection is its `min_temp`; lower it there if you want less.

**The optimal start begins too early or too late.**
In the first day the room learns (until then it uses 60 minutes per degree). If
you changed something in the heating, reset the learning. If the source waits for
other rooms, the wait is not learned (see
[chapter 7](07-optimal-start-stop-and-learning.md)).

**The optimal stop is often cancelled.**
The room cools faster than learned (e.g. a door left open). Lower *Maximum early
stop*.

**The heating stopped on a sunny autumn day.**
That is the warm-outside cutoff: the average over *Average over* hours reached
the cutoff. Raise *Average over* or the cutoff, or turn on *Use the forecast*, so
the heating may start when the cold comes.

**The house is on frost protection and I do not see why.**
Maybe it is a day without an active profile in the schedule (the room shows the
alert *No active schedule profile*), mode Off, an open window or a window
detected from a temperature drop.

**What happens when Home Assistant restarts?**
Almost everything is kept; only the TRV limits learned from the device are not
(see [chapter 9](09-windows-manual-safety.md#restart-of-home-assistant)).

**The card is missing on the phone ("Custom element doesn't exist"), but works on the computer.**
The app still holds an old copy of the page. In the Home Assistant app:
*Settings → Companion app → Troubleshooting → Reset frontend cache*, then close
the app completely and open it again. In a browser: reload the page with
Ctrl + F5.

**Does it work with several houses?**
Yes, every house is a separate entry of the integration. The house services then
need `config_entry_id`.

**I have an air conditioner (or a heater) next to the radiators. Can SHC use it?**
Yes, as the *Second device* of the room: instead of the radiators while a
condition is met (solar surplus, cheap power, the outdoor temperature, an
entity of yours), or as a help when the room is far below its target. See
[second device in a room](08-heat-source-and-energy.md#second-device-in-a-room)
and example J.

**Does it work for cooling (air conditioning)?**
No. The integration is for heating.

## When something does not work

1. **Read the decision** of the room in the card (the rule and the reason).
2. **Open the room**: its alerts are listed under the arc.
3. **Check the entities**: the temperature sensors, the thermostat, the people,
   the heat source; an unavailable one explains a lot.
4. **Press *Reevaluate*** (house) to work out the decision again at once.
5. **Download the diagnostics** (integration page, ⋮) and attach them when you
   report a problem on GitHub: they hold the configuration and the last 100
   decisions.
6. **Turn on the debug log** when a device does not do what it should
   (integration page, ⋮ → *Enable debug logging*), wait until it happens, then
   turn it off: Home Assistant downloads the log. See
   [chapter 11](11-entities-and-services.md#debug-log).
