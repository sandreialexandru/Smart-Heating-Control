# 4. Schedule

*[Română](04-program.ro.md) · [Contents](README.md)*

The schedule says **which level you want while someone is home**. Presence,
windows and the other rules can lower it (e.g. `away` when you leave), but
never raise it.

## The format

One **profile** per line. Every slot is `HH:MM level` and lasts until the next
one:

```
workday: 00:00 sleep, 06:00 home, 22:00 sleep
weekend: 00:00 sleep, 08:00 home, 23:00 sleep
```

Read: on workdays `sleep` from 00:00, `home` from 06:00, `sleep` from 22:00 to
the end of the day. At the weekend you get up at 08:00.

This is also the default schedule of every new room.

- The profile name is free (`workday`, `weekend`, `home_office`, `friday`…), also
  with accented letters; only `,` `:` and `#` cannot be used.
- The level can be any of `home`, `sleep`, `eco`, `away`, `comfort`,
  `activity`, or the names you gave the levels in the room settings.
- If the first slot does not start at 00:00 (or at the start of the day, see
  below), the last level of the day before continues until it. For example,
  with `workday: 06:00 home, 22:00 sleep`, between 00:00 and 06:00 the `sleep`
  from 22:00 of the day before stays.

A wrong schedule is not saved (*Invalid schedule*). If a saved schedule becomes
invalid, the room uses the default schedule and shows the alert *The schedule
is invalid (…); the default schedule is used*.

It is easiest to edit from the **card** (*Schedule*): a tap on the bar of a
profile opens it for editing (the other profiles stay as bars; a tap on one opens
that one). On the open bar:

- a tap on a part shows its level with the temperature of each level, to choose
  another, **New change at …** where it was tapped (in 5-minute steps, with the
  level of that part) and **Remove the change at …**;
- the start times are dragged, in 5-minute steps;
- each part shows its level and, when there is room, its temperature;
- before a change to a warmer level, a band shows about when the
  optimal start begins (*~05:20*): the learned model of the room, from one level
  to the next, at the outdoor temperature of now, at most the longest optimal
  start of the room. It is an estimate (the day itself may be colder or warmer),
  shown once the room has learned and while the optimal start is on;
- before a change to a cooler level, another band shows about
  when the optimal stop lowers early: how long the room, without heat, stays
  within the tolerance of the level it leaves, at most the longest optimal stop.
  Shown once the room has learned and while the optimal stop is on;
- the mouse over a bar being edited shows the time under it, in 5-minute steps.

Each band goes over in colour from one level to the next, as the room warms or
cools, with white stripes over it (slanted one way for the start, the other way
for the stop). Both are on the today bar of the room too.

The list under the bar stays, for exact times and the keyboard, and a profile can
be copied over another (see [chapter 10](10-card.md)).

## The days of every profile

Every profile has **its days** and is **on or off**. Set in the card:

| Days | Means |
| --- | --- |
| All days | every day |
| Workdays | Monday–Friday, without holidays (with the Workday sensor) |
| Weekend | Saturday, Sunday and holidays |
| Chosen days | e.g. only Friday, or Monday and Wednesday |

**Which profile a day uses**, in this order:

1. a **calendar event** titled with a profile name (even of a profile that is
   off);
2. the active profile for **that weekday** (e.g. a profile for Wednesday is
   above the workday profile, but only on Wednesdays);
3. the active profile of **workdays** or of the **weekend**;
4. the active profile for **all days**;
5. none: the day stays on **frost protection**, and the room shows the alert
   *No active schedule profile: …*.

The alert names the coming dates without a profile (today and the next 7 days,
as far as the calendar is read), as the room will really go: a day covered by a
calendar event is no gap, a holiday counts as a free day. So a room driven only
by calendar events, its own profiles off, gets no false alert. Safer still:
keep one profile active for all days as the base and let the events change only
the days that differ, so the room is not left on frost protection if the
calendar cannot be read.

**Active profiles never overlap.** Turning a profile on turns off the active
ones it would overlap: "all days" overlaps workdays and the weekend, and chosen
days overlap when they share a day. So a day never has two profiles. The card
warns before turning a profile on or off would leave days without a profile.

**Example.** You have `workday` (workdays), `weekend` (weekend) and
`home_office` (only Wednesday). On Wednesday `home_office` is used, on the other
workdays `workday`, on Saturday, Sunday and holidays `weekend`.

## The profile select

Every room with its own schedule has a **Schedule profile** select, e.g.
`select.bedroom_schedule_profile`. Its options are the profiles of the room, and
it shows **the profile chosen last**, as long as it is on, also on the days it
does not cover. Its **Used today** attribute (`today`) is the profile used
today. Until a profile is chosen, or once the chosen one is turned off in the
card, the select shows the profile used today.

Choosing a profile does exactly what turning it on in the card does: it becomes
active, the active profiles of the same days are turned off, and it **stays so
until another profile is chosen**. The days it does not cover keep their own
profile.

**Example.** `workday` and `home_office` are both for workdays, `weekend` for
the weekend. Choosing `home_office` on Monday: the workdays use `home_office`
from now on, Saturday and Sunday still `weekend` (the select still shows
`home_office`, its *Used today* attribute `weekend`), and the next Monday
`home_office` again, until you choose `workday`.

Since it is a normal select, an automation, a script or a dashboard button can
set it. To switch several rooms at once, set their selects in one action; the
profiles then need the same name in those rooms:

```yaml
action: select.select_option
target:
  entity_id:
    - select.bedroom_schedule_profile
    - select.office_schedule_profile
data:
  option: home_office
```

A calendar event titled with a profile name still wins for its day. The select
then shows that profile, but does not change which one is on.

## Next now

The **Next** button of a room (on the card and the panel, next to the other
buttons of the room) moves its schedule on to its next level **now**, until the
time that change was planned for. E.g. the living room goes to `sleep` at
23:00, everyone is in bed at 22:00: *Next* puts it on `sleep` at once, and at
23:00 the schedule is `sleep` by itself, so nothing changes then.

- It is the schedule, not a manual change: the presence, the modes, the
  vacation, the windows, an empty room still apply above it, as always.
- The optimal start works from the change after it (e.g. `home` at 06:00); the
  optimal stop towards the change it skipped has nothing left to do.
- It ends by itself at the time of the change it skipped, or earlier when the
  schedule no longer has that change next (another profile, a scenario, an
  edited schedule). **Next** again (it shows as on while the schedule is moved),
  or **Automatic**, goes back at once.
- It is offered only while the room follows its schedule: not during an optimal
  start or stop (the room is already on the next level), a calendar level, a
  manual change, a day without an active profile or another rule.
- The button shows the next level and its time: the next change may be the next
  morning (`home` at 06:00), and *Next* then heats from now on.

The same from an automation or a dashboard button: the service
[`advanced_climate.advance_schedule`](11-entities-and-services.md#advanced_climateadvance_schedule).

## Scenarios

A **scenario** turns on chosen profiles in several rooms at once: e.g. *Home
office* = `home_office` in the office and the living room, `workday` in the
bedroom. It is a shortcut for setting their profile selects one by one; it
adds no state and no rules of its own.

**Add one**: *Settings → Devices & services → Smart Heating Control →
Add scenario* (next to *Add room*). Give it a name, tick its rooms (only rooms
with their own schedule), then choose for every room the profiles to turn on.
Several profiles of a room are fine when they cover different days (e.g.
`home_office` for workdays and `weekend` for the weekend); profiles that share
days are refused. Rooms left out of the scenario are not touched. The ⋮ menu of
a scenario reconfigures or deletes it.

**Use it**: the house's **Scenario** select (`select.home_scenario`), the
scenario buttons on the card, or an automation:

```yaml
action: select.select_option
target:
  entity_id: select.home_scenario
data:
  option: Home office
```

Choosing a scenario does in every room of it what its profile select does: its
profiles go on, the active profiles of the same days go off, and they stay
until changed. The select shows the scenario whose profiles are all on; after a
room is changed by hand so that none matches, it shows none. A room of the
scenario that cannot take its profiles (see below) is skipped, both when the
scenario is chosen and when the select checks which one is on.

The modes of the house (Away, Vacation, Off), the presence, the windows and the
manual changes still win over the schedule, as always; a calendar event still
wins for its day.

**When something changes later**:

- a room is renamed: nothing to do, the scenario follows it;
- a room is deleted: it leaves the scenarios; a scenario left without rooms
  stays, and is told in *Settings → Repairs*;
- a profile of a scenario is deleted or renamed, or its days now overlap
  another profile of the same scenario, or the room switched to a schedule
  helper: that room is skipped when the scenario is chosen, and it is told in
  *Repairs* until the scenario is reconfigured (the message then goes away by
  itself).

## Workdays and holidays

Without a Workday sensor, Monday–Friday are workdays. With the sensor of the
**Workday** integration (house options, *Workdays and calendar*), holidays count
as weekend. The integration also asks Workday about the next 7 days, so the plan
(and the optimal start) for tomorrow knows that tomorrow is a holiday.

## The calendar

Optionally, you can pick a Home Assistant **calendar** (e.g. a local or Google
calendar). The event title matters:

- **A profile name** (e.g. `home_office`): the profile is used for **the whole
  day** the event covers part of. The rule is the same today and on the coming
  days, so the plan and the optimal start worked out the day before match what
  happens.
- **A level name** (e.g. `away` or `comfort`): the level applies **while the
  event lasts**, instead of the schedule.

Events are read from the start of today for the next 7 days, every hour and as
soon as the calendar changes.

**Examples.**

- An all-day event "weekend" on a Tuesday (a day off): on Tuesday the `weekend`
  profile is used.
- An event "weekend" on Tuesday 10:00–16:00: still the `weekend` profile, for the
  whole Tuesday.
- An event "away" on Friday 09:00–17:00 (you are at a course): on Friday between
  09:00 and 17:00 the level is `away`, then the schedule returns.

The rules above the schedule (window, presence, safety) apply over the calendar
too.

## The start of the day (night shifts)

*Schedule day starts at* (00:00 by default) moves the moment the schedule day
changes.

**Example.** You work night shifts and go to bed on Friday morning at 04:00.
With the day starting at 05:00, Friday 00:00–05:00 still belongs to Thursday:
Thursday's profile (a workday) is used until 05:00, not Friday's.

## Change of the clock

The schedule uses the local clock but follows the real time:

- **in autumn**, when the hour 03:00–04:00 repeats, a slot in that hour (e.g.
  `03:30 home`) applies **once**, at its first occurrence; the second time the
  room does not go back to the level before;
- **in spring**, when the hour 03:00–04:00 does not exist, a slot in it
  (`03:30`) starts at **04:00**, and the optimal start is worked out for 04:00.

## Schedule helper

Instead of the internal schedule you can use a Home Assistant **Schedule
helper** (*Settings → Devices & services → Helpers → Schedule*). The integration
uses one level while the helper is on (`home` by default) and another while it
is off (`sleep` by default).

It suits you if you already have such a helper. The internal schedule is richer
(more levels, profiles per day, editor in the card). A helper only tells its
next on or off: the level of its next change is the one set for that state in
the room settings (a `preset` in the data of a block is seen only once the
block starts), and optimal start / stop plan with that level.

## What happens at a change

At the schedule time, the room goes to the new level. With **optimal start**
the heating can begin earlier, so the new level is reached exactly at the
schedule time; with **optimal stop** a colder level can begin earlier (see
[chapter 7](07-optimal-start-stop-and-learning.md)).

The room's *Next change* sensor shows the next change, and the card shows in
the chart what comes in the next 12 hours.

## Changing the schedule from an automation

The service `advanced_climate.set_schedule` replaces the schedule of a room
(see [chapter 11](11-entities-and-services.md#services)):

```yaml
action: advanced_climate.set_schedule
data:
  room: Bedroom
  schedule: |
    workday: 00:00 sleep, 06:30 home, 22:30 sleep
    weekend: 00:00 sleep, 09:00 home, 23:30 sleep
```
