# 5. Presence and vacation

*[Română](05-prezenta.ro.md) · [Contents](README.md)*

The integration wants to know whether someone is home, so it does not heat an
empty house. For this it uses the location of the people (usually from the
Home Assistant app on the phone), presence sensors and, optionally, the
distance to home.

## The three states of the house

| State | When | Level of the rooms |
| --- | --- | --- |
| **home** | someone is home (or everybody, by the rule) | the schedule |
| **nearby** | nobody home, but someone is in a nearby zone (e.g. in town) | `eco` or the fixed nearby temperature |
| **far** | everybody is outside home and the nearby zones | `away` |

Why three states: if you are at work in town, you may be back in 30 minutes,
so the house should not cool down too much (`eco`). If you have left town, it
can go lower (`away`).

Without nearby zones there is only *home* and *far*. Without people, the house state
is always *home* and only the schedule decides.

## How every person is classified

For every person:

1. state `home` → **home**;
2. the name of a nearby zone (e.g. `Bucharest`) → **nearby**;
3. with *Use coordinates for nearby zones* (on by default):
   - the person's GPS coordinates are inside a nearby zone → **nearby** (this
     also fixes a stale `not_home` while the phone is actually in town);
   - the person is in a zone (e.g. `Office`) whose centre lies inside a nearby
     zone → **nearby**;
4. otherwise → **far**.

The states `unknown` and `unavailable` (flat phone battery, app stopped) change
nothing: the last known state is kept. They never count as leaving.

If nothing is known about anybody (e.g. right after the first start), the house state
is *home*, so it is not cold.

## The rule for "home"

| Rule | The house state is Home when | Otherwise |
| --- | --- | --- |
| **At least one person is home** | anybody is home | nearby, if someone is nearby; far, if everybody is far |
| **Everybody is home** | everybody known is home | nearby, if someone is home or nearby; far, if everybody is far |

**Example with *Everybody is home*.** Andrei is home, Maria is at work in town:
the house state is *nearby* (`eco`). When Maria comes too, the house state is *home* (the
schedule).

## Presence sensors and guest mode

- **Presence sensors** (mmWave, motion, an `input_boolean`): while any of them
  is on, the house state is *home*. Useful for people without a phone (children,
  grandparents) or as a safety net.
- **Guest mode** (the house's *Guest mode* switch): keeps the house state *home*
  whatever the people do, e.g. when guests stay and you leave. It turns off by
  itself after *Guest mode turns off after* hours (0 = only by hand).

## The delays

- **Departure delay** (10 minutes by default): the house moves towards
  *nearby* or *far* only if the state stays so this many minutes. A short trip
  to the shop does not cool the house. The delay counts from when the last
  person left, so a Home Assistant restart does not start it again.
- **Arrival delay** (0 by default): the house state moves towards *home* (or from
  *far* to *nearby*) after this many minutes. Keep 0 so the heating returns at
  once; raise it only if GPS sometimes reports "home" by mistake.

**Example.** You leave at 08:00. With the default delay of 10 minutes, the house state
goes to *far* at 08:10. If you come back at 08:05 for the forgotten keys, nothing
happens.

## Preheating on the way home

While you are *nearby* or *far*, the house can start to warm up **while you are
on the way home**, so it is warm when you arrive.

**Recommended: the Home Assistant Proximity integration**, with its distance
**and** direction sensors. Proximity follows the phones (Home Assistant
Companion app with location allowed in the background) and works out the
direction from how the distance changes: `towards` home, `away_from` it or
`stationary`. Only the direction tells that someone is really **coming
home**. With several people, track them all in one Proximity and pick its
*nearest distance* and *nearest direction of travel* sensors: they follow
whoever is closest to home, with the direction of that same person. A
*tolerance* of 50–100 m in Proximity keeps small GPS jumps from changing the
direction.

**Travel time sensors** (Waze Travel Time, Google Travel Time), one per person
with the person as origin and home as destination, are also accepted: the
shortest trip counts (a sensor that is unavailable is left out, and so is the
trip of about 0 minutes of a person who is home, which matters with the rule
*Everybody*: the one still home is not "on the way home"). They only
tell **how far away in minutes** someone is, not whether they are coming or
going: the Waze or Google app does not share where you navigate to. On their
own they work like presence measured in driving time ("someone is less than 10
minutes from home"), so sitting at an office or at the shop that close keeps
the house warm. Set the minutes below the trips to the places where you spend
time, or add the Proximity direction sensor. **Proximity is recommended
instead, because it can tell the direction.**

Someone is **on the way home** (*arriving*) when closer than *Preheat below
distance* (10 km by default) **or** less than *Preheat below travel time* (20
minutes by default) away. With the direction sensor set, they must also be
coming closer (direction `towards`), whichever of the two made them close.

While someone is on the way home, the presence rules do not apply: the rooms
follow the schedule, as if you were already home.

**Example.** You come back from another city. At 10 km from home, Proximity
reports 9.8 km and direction "towards": the house goes to the schedule (e.g.
`home`) and warms up while you drive the last kilometres.

## Room occupancy

Apart from the presence of the house, a room can have **occupancy sensors**
(motion, mmWave). If they detect nobody for *Eco after no occupancy for* minutes
(30 by default), the room goes to `eco`, even if someone is in another room.

It applies only when the schedule asks for a level warmer than `eco`: e.g. at
night, with `sleep` colder than `eco`, the room stays on `sleep`.

**When people come back.** Occupancy is for "someone is home, but not in this
room". While the whole house is gone (everybody far or nearby, the *Away* or
*Vacation* mode), the rooms are empty because of the house, not because nobody
uses them. So:

- on the way back (someone on the way home, or the preheating before the end
  of a vacation) a room with occupancy sensors counts as occupied and preheats
  with the others, however long the drive or the preheating;
- once someone is home, its count starts from the return: it goes to `eco`
  only if nobody enters it for *Eco after no occupancy for* minutes after it.

Guest mode counts as someone home. After a restart this starts only with the
next departure and return.

**When a warmer level begins.** Nobody is expected in a room before its level
begins (asleep, still out), so the optimal start heats it for that level whatever
the occupancy sensors say, and when the level begins (e.g. `home` at 07:30
after `sleep`), the count starts from that moment: the room stays on the level
for *Eco after no occupancy for* minutes and goes to `eco` only if nobody comes
in by then. The motion of the evening before does not put a warmed room on
`eco` at once. **Example:** the kitchen is `home` from 07:30 with the optimal
start; it is warm at 07:30, you come in at 07:40 and it stays on `home`; on a
morning nobody comes in, it goes to `eco` at 08:00.

**Example.** The office has a motion sensor. You work until 12:00, then leave
the room. At 12:30 the office goes to `eco`; when you come back in, it returns
to the schedule at once.

**Back from eco after presence of** (0 minutes by default, at most 60) keeps the room in
`eco` until someone has been present without a break for that long, so a short
visit does not start the heating. **Example** with 10 minutes: at 14:00 someone
comes in to take a book and leaves at 14:02: the office stays on `eco`. At
14:30 someone comes in and stays: at 14:40 the office returns to the schedule.
The presence counts **without a break**: a motion sensor that turns off between
movements (someone sitting still) starts the count again. A presence sensor
(mmWave) or a motion sensor with a long clear time suits this option better.

## Who uses a room

A room can be heated only for some people: an office for the one who works
there, a guest room for the guests, a bedroom for the two who sleep in it. Its
option **Used by** (room settings, *Sensors*) lists them: persons, or switches
and helpers that are on while the room is used (the guest mode of the house,
your own guest helper, a winter garden switch).

While the house is home (someone is, or the guest mode is on):

- one of them home (or a switch of the list on): the room follows its schedule;
- none of them home, one nearby (in a nearby zone): `eco`, never above the
  schedule;
- none of them home or nearby: `away`.

The arrival and departure delays of the house apply to them too, so a short trip
out does not cool the room. The *away* level is per room: a guest room can keep
a milder away than the rest. A person whose state is unknown keeps what was
known; nothing known at all counts as home, as for the house.

While the house itself is away, nearby, on the way home or on vacation, the room
follows the house like every other room. The presence sensors of the house say
that someone is home, not who: they do not count for such a room.

**Example.** Andrei and Ioana; the office is *Used by* Andrei. Ioana works from
home while Andrei is out: the house is home, the office goes to `away` until he
comes back. With the guest mode on while both are away, a bedroom *Used by*
the two of them stays on `away`, while the living room (no list) and a guest room
*Used by* the guest mode switch follow their schedule.

**What it does not do.** The preheating on the way home is for the house: the
proximity sensor gives the distance of the nearest person, so it cannot tell
which one is coming. A room of someone on the way home goes back to its schedule
when that person is home. With occupancy sensors, the count of *Eco after no
occupancy for* starts again when one of them comes back.

## The away mode

**Away** in the house's *Mode* select tells the house that nobody is home, by
hand: every room goes to `away`, as when everybody is far, but without people
or location tracking. It stays until you choose another mode (usually *Auto*).

- It is below a manual change of a room and the vacation, and above the
  presence and the schedule.
- Guest mode wins over it: the rooms follow the schedule.
- Unlike the presence, it does not know when you come back, so it does not
  preheat: back on *Auto*, the rooms start from the away temperature. For
  absences with a known return, a schedule profile with `away` during those
  hours (see [the profile select](04-schedule.md#the-profile-select)) or the
  vacation dates preheat in time. The vacation dates preheat only with the mode
  on *Auto*: with *Away* left on, the rooms stay on `away` until it is changed.
- It suits an automation, a button or a tablet: one change for the whole house.

## Vacation

Vacation sets every room to `away`. It can start in three ways:

1. **The *Vacation* mode** (the house's *Mode* select): vacation until you
   change it.
2. **The vacation dates** (*Vacation start* and *Vacation end*, or the service
   `set_vacation`): the vacation starts and ends by itself.
   - Only an end date: the vacation starts now.
   - **Preheat before the end of a vacation** (4 hours by default): the schedule
     returns this many hours before the end, even if everybody is still far
     away, so it is warm when you come back.
3. **Automatic vacation**: *Automatic vacation after everyone is far for* (0 = off by
   default; shown only when the house has people). When everybody has been far
   this many hours, the vacation starts by itself.
   - It ends when someone is *nearby* or *home*, or **on the way home** (the
     house preheats).
   - If everybody is then far again (e.g. you only passed by), it comes back only
     after another that many hours far.
   - The preheating before the end of a planned vacation wins over the automatic
     vacation.

**Guest mode wins over every vacation** (the mode, the dates or the automatic
one): while it is on, the rooms follow the schedule as if someone were home and
the card band says the vacation is suspended. When it is turned off, the
vacation goes on (the dates and the preheating stay as they were; the automatic
vacation comes back at once, unless one of the people is near or home then). Guest mode is
not turned off by itself because of a vacation: set *Guest mode turns off after*
if you want that.

On a day without an active schedule profile, the vacation does not bring `away`
(warmer), frost protection stays.

**Example.** You leave on Sunday morning for a week and set the end of the
vacation on the next Saturday at 18:00. With the default preheating of 4 hours,
at 14:00 the house returns to the schedule, so at 18:00 it is warm.

**Automatic vacation example.** You set 24 hours. You leave on Friday at 17:00
for the mountains and set no vacation. On Saturday at 17:00, after 24 hours far
away, the house goes to vacation (`away`) by itself. On Sunday evening, 10 km
from home, the automatic vacation ends and the house warms up.

The card has the vacation date fields and the clear button. The house's
*Presence* sensor shows in its attributes the state of every person
(`persons`), whether someone is on the way home (`arriving`), the guest mode
(`guest_mode`), whether a vacation is on (`vacation_active`), whether guest mode
suspends a vacation (`vacation_suspended`) or its preheating
(`vacation_preheating`), and a change waiting for its delay (`pending`,
`pending_since`).
