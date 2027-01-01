# Changelog

What changed for the users, version by version. The notes of each GitHub
release (and of each beta pre-release) are taken from here: a beta shows the
*Unreleased* section, a release its own section. Older versions: see the
GitHub releases.

## Unreleased

### ⭐ Do you like Smart Heating Control? Give it a star on GitHub

It takes one click, at the top of the
[project page](https://github.com/sandreialexandru/Smart-Heating-Control), and it
helps other people find it. Thank you!

### Fixed

- **The outdoor average follows the last hours again** (#133): in a house with
  many changes (evaluations less than a minute apart) it could stay on an old
  value for up to two days. It is used by *Turn heating off when it is warm
  outside* and by the alert *Heating without effect*.

## 2.7.4 – 2026-12-30

### New

- 🔁 **A second device in a room**: an air conditioner, an air-to-air heat pump,
  an electric heater or an infrared panel next to the room's own heating, switched
  by SHC (room options, *Windows and other heat sources* → *Second device*). Two switches, each
  with its explanation: *Use it instead, by a condition* (solar surplus, cheap
  power, mild or cold outside, an entity of yours; the room's own heating steps
  back and the boiler is not asked for that room) and *Use it as a help* (it heats
  together with the room's heating while the room is far below its target, 1 °C by
  default). Both can be on. A select and a row of buttons in the card choose
  *Automatic*, *Main* or *Second*; a chip under *Now* says what heats and why;
  its heating time is apart (card details, panel Statistics) and the panel
  History tells when it started and stopped. Commanded like the room's own
  thermostats: a value it rounds to its step or reports late is no manual change,
  and a command it does not take is sent once more, then not again for half an
  hour. A thermostat without a Heat mode is not used (it might cool). A device
  that is on when it is added is taken over by SHC, which turns it off when the
  room doesn't need it (no need to turn it off first). A thermostat with no Off
  mode is set to its minimum instead, and there it counts as off. In a pause one switched by the room
  temperature (a relay) is still turned off at the maximum temperature. Only the fields
  that apply are shown, and nothing changes for rooms without one. Guide: chapter 8.
- 🎚️ **Cold and hot tolerance instead of the hysteresis**: the heating starts at
  target − the cold tolerance and stops at target + the hot tolerance, so a room can
  heat up to its target and stop there (hot tolerance 0). Example: target 22 °C,
  cold 0.5, hot 0: on at 21.5 °C, off at 22 °C. For relays, on / off control,
  heating by the room sensor and thermostats without `hvac_action`. The old
  *Hysteresis* is now the cold tolerance (same value); the hot one starts equal to
  it, so the rooms keep their band until it is changed. Frost protection uses the
  cold tolerance on both sides. Guide: chapters 2 and 3.

### Improved

- **Clearer texts about the people of a room**: the decision *Room users away*
  replaces *Nobody of the room home* (en, cs, de, es, it, nl, ro, ru, sv), and the
  help of the schedule lists the people the room is used by among what comes
  before the schedule.
- ✨ **A finer look**: the blocks and the buttons of the card and the panel have a
  soft relief, the arc of a room glows while it heats, and the sizes of the texts
  and the corners are more even. The heating time lines up with the other values
  of the house, and long names of the modes are cut less on a phone.
- 🔘 **Two sizes of buttons**: in a room *For a while* and *Schedule* (and *Automatic*
  while there is a manual change) are big, the others smaller under them. In the
  house *Reevaluate* is smaller too, and *Automatic*, which clears the manual changes
  of all the rooms, is now called *Clear changes*. The house options (*Buttons
  shown*) use the same name.
- 📱 **The rooms on the first screen of a phone**: in the panel the house is folded
  to its people, mode, heat source and scenarios, with a line for the outdoor temperature and
  the heating time. *More* shows the rest and stays open once opened. The grouping
  is in the title of the list of rooms.
- 📐 **More room in the panel**: on a phone a gap between the house and the list
  of rooms, a little more between the rooms, and more above the name of each
  floor or circuit, so the groups stand apart. An open room on a phone starts
  right under the top bar.
- 🖼️ **No frame in a frame**: in the panel the house, the rooms, an open room and the
  other tabs stand right on the page, wider, without a big card around them, on a
  phone and on a wide screen.
- ⚠️ **The alert of a room, by its name**: a folded room says *Device unavailable* or
  *Mold risk* under its line, the most serious one first and *+1* when there are more.
  An alert of the whole house is not repeated on every room.
- ⏰ **Ready at 07:00**: while the optimal start heats a room, its line in the list
  of rooms says when the room is ready, with a thin bar under it. When the learned
  model expects it later than the change, it says the later time.
- 📈 **How much the room warmed**: while a room heats, *Details* → *Heating* says how
  much its temperature changed since the heating started, e.g. *+0.2° · from 22.2°*.
- 🪟 **Why a room does not heat, in its line**: *Window open · 7.0°*, the same for a
  room heated by another device or with its thermostat set to cool by hand.
- 🔎 **Small fixes of the look**: on a phone the number of an open room has its place
  inside the arc, times and units in *Details* no longer break over two lines, the
  *Heating* line of the learning is now called *Heating rate*, like its sensor, and
  the outdoor band of the chart has its name.
- 🎨 **Softer optimal start / stop bands** on the schedule bars and the today bar:
  the stripes fade out towards both ends, and the colour meets the levels on
  both sides without a step.
- 🌡️ **A new room starts with the *Temperature* command** (before: *Preset*), which
  suits most thermostats. The form and the guide say when *Preset* does not fit: with
  Tado the presets are for the whole home. Saved rooms keep their command.
- ⚙️ **Settings from the panel**: a gear in the top bar opens the page of the integration
  (administrators only).
- 💬 **The room settings say who decides when to heat**: with the *Temperature* or
  *Preset* command the thermostat does, by its own sensor; with relays and *On / off*
  the room sensor does. *Heat by the room sensor* is named where the sensors are picked.
- 💬 **Errors that say what to do**: a thermostat already used by another room, or by
  the house as its heat source, now comes with the way out.
- 💬 **TRV calibration**: the field shows an example of the entity to pick.
- 🇫🇷 **French texts** that read more naturally (thanks to vicdilou).
- 📊 **The optimal starts in the diagnostics**: for each of the last ones the minutes
  predicted, the minutes it took and the *Maximum early start*, so it shows
  whether a late start comes from the learning or from the limit.
- 🧱 **The learning knows the walls**: a heavy room (brick, concrete) warms up fast at
  first, then its walls take the heat. Each room now follows them too, where they are
  clearly seen, so the optimal start fits better there. Light rooms are predicted as before.
  Nothing to set.
- 🎚️ **TRVs and thermostats that regulate by themselves are learned better**: they report
  heating also while almost closed, so their heating looked far too weak and the
  optimal start began much too early. Now only the heating on the way to the target is
  learned from. What the rooms learned is kept: the model in use stays until the new one,
  learning beside it, is ready.
- 📝 **A debug log worth reading**: with debug logging on, SHC writes what every room
  decides, each command it sends and what the device answers.
- 🧯 **Heating without effect looks at the last hours**: the rise of a room is compared
  over the last *Alert when heating has no effect for* (2 hours by default), no longer
  since the heating started. A heat source that stops in the middle of a long heating
  (a stove out of pellets) is told sooner, and a shorter time now helps there too. The
  model must expect at least 0.5° (before: 0.3°), so one step of the sensor decides
  less often. The guide says that the inertia of the room is counted.
- ♨️ **Strong floor heating overheats much less after a colder level** (#129): with
  *Use the learned inertia* (on by default), the heating also stops while the room is still
  below its cold tolerance, once the heat already in the floor is enough, and starts
  again if it is not. Before, below that limit it always heated. For relays, on / off
  control and heating by the room sensor; never at the frost protection. In simulated
  rooms a strong floor went 1.1° above its target instead of 2.4°, and reached it
  about 12 minutes later in the morning; radiators stay as they were. Only the heat
  already given counts there, not the sun to come: a cold room does not wait for the sun.
- 📖 Guide: the card missing on the phone, and the debug log.

### Fixed

- 🔌 **A device taken out of a room no longer stays on**: a second device, a relay or
  a thermostat commanded *On / off* that SHC had turned on is turned off once when the
  room is saved without it, or deleted. One turned on by hand, or still used by
  another room, is left alone.
- 🌡️ **Offset calibration of a TRV that does not take the offset into account**: such a
  TRV shows the same difference after every correction, so the offset walked to its
  limit (−10° in about 100 minutes in a test) and the alert blamed the place of the
  TRV. Now, after three corrections without effect, SHC puts the offset back and looks
  whether the TRV follows. If it does, the calibration goes on; if not, it stops, the
  offset stays where it was before them and the alert says why. If an offset is
  already at its limit, set it to 0 once by hand. Guide: chapter 3.
- 🎓 **A learned room no longer goes back to *learning…*** (#129): with little
  heating (a mild spell, a strong floor that needs a few minutes a day) a room
  switched by SHC lost its learned numbers and used the default of 60 minutes per
  degree without inertia. *Reset learning* still starts anew.
- 🔥 **No more boost on a Netatmo thermostat** (#130): a thermostat that shows *auto*
  while it keeps the temperature sent (its preset says *manual*) was put in *heat*
  at every evaluation, which on Netatmo is a boost to the maximum. *Manual* now means
  that it keeps the temperature. One on its *schedule* preset, without a *manual* one,
  first gets the temperature, also when its schedule has the same one, and is put in
  *heat* only when it stays on its schedule. TRVs without such presets are put in
  *heat* as before.
- 🧯 **A command refused with an unexpected error no longer stops the room** (#130),
  e.g. a cloud that answers *too many requests*: it counts as a failed command, is
  written in the log once and is not repeated for 2 minutes, and the rest of the
  room goes on.
- 🪟 **A window sensor that drops out while the window is open** (battery, radio)
  no longer starts the heating after the *Close delay* (30 seconds by default): the
  window still counts as open for up to 5 minutes. If the sensor is not back by then,
  it counts as closed, as before, so a dead sensor does not keep the room cold.
- 🌙 **The optimal start shown in the evening**: the card counted from the temperature
  of now, so with a room still warm it said *not needed* for the next morning, or
  hours too late. It now counts the cooling until then. The start itself was right
  and is unchanged.
- 🌡️ **Radiators and floors cool down while nothing is learned**: after the mode
  *Off* or *Summer*, or after Home Assistant was off for hours, the prediction took
  them for as warm as before the pause, so the first optimal start could begin much too late,
  mostly with underfloor heating. What the rooms learned is kept by the update.
- 🔁 **No short switch between the two heat sources** when the chosen one comes
  back while the criterion waits to go to the other one, already heating in its
  place: that one goes on (before: the chosen one for a few minutes, then back).

- ❄️ **A thermostat set to cool by hand is left alone**: a split, an A/C or the
  master of a ducted system put on cool, dry or fan only gets no command while
  it stays there (before, the heating target came back after the manual change,
  e.g. 18 °C at night on cool, and the *Summer* mode turned it off). The room
  says so, asks for no heat and learns nothing meanwhile; as the heat source it
  is neither started nor stopped. Set back to heat or off, it is SHC's again.
- 🏠 **Presence no longer stays on *Far* once the people are removed**: with no
  people chosen nobody can be away, so the house counts as home (before, the last
  presence was kept, also across restarts, and the rooms stayed on *away*).
- 🇺🇦 Ukrainian: the *On / off* command said that the thermostat keeps the
  temperature; the integration does.

- 🔁 **A criterion that drops out for a few seconds no longer holds the heat
  source back**: in *Automatic*, each short gap of the criterion (a price or PV
  sensor unavailable for a moment) started the switching time again, so with a
  sensor that dropped out often the source never changed. The waiting now starts
  again only after the criterion was unknown for at least the switching time.

## 2.7.3 – 2026-12-22

### Highlight: rooms with a picture and a light

An open room can now show a picture of the room and a light by its temperature,
in its top right corner, in the card and in the panel. Both are **off by
default**, each is turned on by itself, and together the light colours the picture.

- 🖼️ **A picture of the room**: turned on for each room, in its settings, at
  *Picture*. One of the 11 that come with the integration (bedroom, living room,
  dining room, kitchen, bathroom, children's room, office, hallway, laundry,
  garage, another room) or your own, *From the media* of Home Assistant (at most
  1 MB).
- 💡 **A light by the temperature of the room**: turned on for the whole house, in
  its options, *Display in the panel and the card* → *Light of the rooms*. Blue at
  the coldest level the room uses, a soft white halfway, orange at the warmest one,
  mixed little by little in between (*away* is not counted), so it shows at a
  glance how warm the room is. It follows the temperature, not the target. A theme
  can change its colours (`shc-light-cold`, `shc-light-home`, `shc-light-warm`).

### New

- 🔥 **Heat demand gap** (#118): a house sensor with how far below its target
  the coldest room is among those that start the heat source now, and that
  room; 0 when the heat source would stay off, unavailable while paused. Read
  only, it changes no decision: for heat sources that can modulate.
- 🚪 **Raise when occupied** (#105): a room's occupancy sensors can now
  raise the room instead of lowering it. The schedule is then for the empty
  room, and someone who stays for *Raise after presence of* (5 min by default)
  raises it to a chosen level, until nobody was seen for *Back to the schedule
  after no presence for* (30 min by default). Only when the chosen level is
  warmer than the schedule, also while the optimal start or stop runs (someone
  in the room wins over lowering early to sleep); windows, manual changes, the
  modes and presence still come first, and nothing is kept over a restart. Chosen per
  room in the new *Occupancy* form, followed by the delays of the choice only
  (the two delays of *Lower when empty* moved there from *Sensors: details*);
  rooms left on *Lower when empty* work as before.

### Changed

- 🃏 **The card says why a thermostat is not believed**: in the details of the
  room, under a thermostat that did not take the target or says it heats above
  its own target, a line gives the reason, and the row stands out. Nothing is
  shown while it is believed.
- 🔎 **What a thermostat reports is judged in one place**: off, did not accept
  the target, says heating against its own reading, or believed. The heat
  demand is the same as before; the *Decision* sensor now shows the verdict on
  each thermostat in `device_trust`, with the reason, and a thermostat that keeps
  saying heating over a degree above its own target raises an alert (after the
  time of an unavailable device), since the device or its integration needs a
  look.

- 🛠️ **Setup mistakes in Repairs**: a relay room with no relay and no heat
  source of the house to heat it, and a room on a circuit relay that is no
  longer a circuit of the house, are told in *Settings → Repairs*. Messages
  only; they go away once the setting is fixed.

### Fixed

- 🔁 **The primary heat source is used again when it is back**: while it was
  unavailable the secondary one stood in, and if the criterion of *Automatic* was
  unknown at that moment (a price or PV sensor down), the secondary one kept
  heating after the primary one was back. The source chosen is now kept apart
  from the one standing in. The time the criterion is unknown no longer counts
  for the switching time either: it starts again once the criterion is known.
- 🏖️ **The automatic vacation is told once**: each change of mode while it lasted
  told again that it had started.

- 🚪 **An occupied room's level counts among the room's levels**: with *Raise
  when occupied*, the chosen level was missing from the levels of the card and
  from the scale of the room light when the schedule does not use it. So is the
  level a block of a Schedule helper names (its `preset` data).
- 🚪 **A presence sensor that drops out no longer keeps a room raised**: one that
  kept going between off and unavailable, more often than *Back to the schedule
  after no presence for*, kept the room on its occupied level with nobody in it.
  The time now counts from the end of the last real presence.
- 🧯 **A TRV turned off after it did not take the target no longer starts the
  heat source**: it asked for heat by the room's reading as long as it was marked
  as not taking the target. Turned off since, it asks for none.
- 🏡 **The fixed *nearby* temperature changed in the room settings is used**: an
  older value kept by the room always won. A new value from the settings now wins,
  like the levels; one set from the card stays until the settings change.
- 📅 **Yesterday is known after midnight**: before the first time of today's
  schedule the last slot of yesterday's profile applies; a holiday of the Workday
  integration or a calendar event of yesterday was forgotten at midnight, and that
  slot came from the profile of an ordinary day.
- 🔕 **An alert held by the quiet hours is not lost over a restart**: when Home
  Assistant restarted shortly before the end of the quiet hours, the alert showed
  in the card but never reached the phone. It is now sent when it applies again.
- 🃏 **The heating time never shows "1 h 60 min"**: the minutes are rounded
  before the hours ("2 h 00 min").
- 📊 **A month of the statistics ends with the month**: a shorter month counted 31
  days, so an optimal start of the 1st of the next month showed in it.

- 🔧 **No "rooms stay cold" alert during the valve exercise**: the exercise sets
  a high target only to open the valve, and the room was counted as far below
  it while the others were warm. A room in the valve exercise is now left out
  of that check, and out of the choice of the room kept open for the heat
  source (#116).
- 🧠 **Nothing is learned while every device of a room is unavailable**: a TRV
  that dropped out (a flat battery, out of range) stays where it was, open or
  closed, so the room was learned as not heating while it might have been.
  Such a stretch is now left out, like one with a window open.
- 📝 **A device that keeps failing is told once in the log**: a warning at the
  first failed command, then quiet until a command to it goes through again
  (said in the log too); a new failure after that is told again.
- 🏠 **"Each room heats separately" shown as chosen**: a house whose rooms
  heat with their own devices has no whole-home zone, and the form of the
  whole-home heating showed *Generic Thermostat* when opened again; it now
  shows *Each room heats separately*. The setting itself was always kept
  (#114).
- 🌡️ **An empty external temperature input is written to**: after a restart
  the input of some TRVs has no value yet (its state is unknown), and the room
  temperature was not sent until a value was typed in by hand (#112). The
  value sent does not depend on what is there, so it goes at once; an
  unavailable device and the offset mode wait as before.
- 🧯 **A TRV that is off no longer starts the heat source**: a thermostat
  turned off asks for no heat, even when it still reports *heating* (an old
  report, e.g. a state not sent again after Home Assistant restarted) (#109).
- 🧯 **A TRV whose own reading is over a degree above its own target no longer
  starts the heat source**: its *heating* is an old report (#111). A TRV kept
  saying *heating* with its target at 7 °C (mode Off) in a room at about 18 °C,
  and the zone and the boiler kept running. Up to a degree above its target, a
  TRV's *heating* is believed as before.

### Code

- 🧩 The largest files are split by job, with the code moved as it was:
  the setup forms (`config_flow.py`) into `flow_fields.py`, `flow_devices.py`,
  `flow_house.py`, `flow_room.py` and `flow_scenario.py`; the house controller
  (`house.py`) into `house_presence.py`, `house_calendar.py`,
  `house_weather.py`, `house_source.py` and `house_alerts.py`; the room into
  `room_presence.py`, `room_schedule.py`, `room_heating.py`, `room_relay.py`
  and `room_calibration.py`. Nothing changes in what it does.

## 2.7.2 – 2026-12-14

### New

- 🇺🇦 **Ukrainian language support** for the integration, card, panel, visual card
  editor, notifications and scenarios, by afok1977-collab.
- 🇵🇱 **Polish language support** for the integration, card, panel, visual card
  editor, notifications and scenarios, by mjasek.
- 💶 **Price thresholds from an entity**: *High price from* and *Low price up
  to* can each come from an entity (a template sensor, an `input_number`)
  instead of a fixed price, followed when it changes, so the thresholds can
  move with a dynamic tariff (#91).
- ⏱️ **The chart tooltip tells how long the heating under the cursor lasted**
  ("Heating · 42 min", "Heating · 18 min so far" while it still heats, and how
  long the expected heating ahead lasts), no more reading the start and the
  end by hand (#90).
- ➕ **+ / − beside the arc of an open room**, in the card and the panel: 0.1° a
  press from the target shown, sent 2 s after the last press as a manual change
  (lasting as the house sets it); held down, the step repeats. The value pulses
  until the room shows it. Not there on the small arcs, while the room may not
  heat or is at the frost protection; dimmed at the limits of the room. Card
  option `show_target_buttons` (on by default) to turn them off (#82).
- 🇨🇿 **Czech language support** for the integration, card, panel, visual card
  editor, notifications and scenarios, by Zdobr (#75); the README in Czech too.
- ⏬ **The optimal stop on the schedule, and both on the today bar**: before a
  cooler level, a band striped the other way shows about when the optimal stop
  lowers early (from the learned model and the tolerance); the today bar of a
  room shows the optimal start and stop too. The bands go over in colour from
  one level to the next (the room warms or cools on the way), with white
  stripes over them. New attribute `optimal_stop_max`
  on the *Decision* sensor.
- 🗓️ **Editing the schedule on the bar**: a tap on the bar of a profile opens it
  (the other profiles stay as bars); a tap on a part of the open bar changes its
  level (each with its temperature), adds a change where it was tapped (5-minute
  steps) or removes one. Every part shows its level and temperature, and a
  striped band shows about when the optimal start begins before a warmer level
  (the learned model, at the outdoor temperature of now). New attribute
  `optimal_start_max` on the *Decision* sensor.
- 🇭🇺 **Hungarian language support** for the integration, card, panel, visual
  card editor, notifications and scenarios, by Zsoltey (#12); the README in
  Hungarian too.
- 📈 **Warming up, in the room's Details**: the learned model drawn from the
  temperature of now, at the outdoor temperature of now: the heating from cold
  radiators with the times to +1°, +2° and +3°, and what the room does once the
  heating stops. The numbers of the learning, made visible.
- 🇷🇺 **Russian language support** for the integration, card, panel, visual
  card editor, notifications and Repairs, by thefreejr (#67).
- 📖 The README in Swedish, Danish and Russian too.
- 🎯 **Alert when the temperature offset sits at its limit** (offset
  calibration): the TRV measures too far from the room sensor and the offset
  cannot follow; check where the TRV and the sensor are placed.
- 🚨 **Alert after three failed evaluations in a row** of a room or of the heat
  source (the details are in the Home Assistant log).
- 📖 Guide: what happens if Home Assistant stops (a relay that turns itself off,
  the boiler's own limit), the limit of a Schedule helper, and calibration in a
  pause.

### Changed

- ✨ **Buttons show a temporary state that is on**: while it lasts, the icon of
  Pause breathes, Guests sway, the plane of a set Vacation floats, Next nudges
  forward while the schedule is moved and the arrows of Automatic turn now and
  then while a manual change holds; still when the card is off screen and with
  reduced motion.
- 🧹 **Less repeated in the open room**: the pill at the top shows only the
  level (the rule is under *Now*, a manual change has its band); the *Device*
  chip shows only when the thermostat reads otherwise than the room (#71).
- 🔄 **Reload after an update**: a page still open with the code of before
  shows a band to reload it (the card and the panel); new attribute
  `integration_version` on the *Decision* sensor (#71).
- 🕘 **The time under the mouse while editing a schedule**, in a bubble above
  the bar, in 5-minute steps.
- 🧩 **Buttons of one height** with or without an icon, and *Add profile* on
  the line of the name field (#71).
- 📋 **Tested with**: pilot wire radiators through an ESPHome thermostat, by
  Alindil (#63).
- 👆 **Levels in the panel open Set for a while**: a tap on a level under the
  day bar of the panel opens *Set for a while* with that level marked; a tap
  there sets it, after the hours if any (#71).
- ➡️ **Set for a while reads left to right**: the temperature, the hours, then
  *Set*; the hint says to type the hours first (#70, #71).
- ✋ **Automatic asks to confirm**: clearing every manual change of the house
  cannot be undone, so the first tap shows *Confirm?* for a few seconds and the
  second one clears (as *Forget the learning* in *Details*). A wrong tap on a
  phone no longer clears them.
- 🧠 **A closer learned inertia**: rooms whose radiators or floor warm up
  faster than they cool down get a delay for each (8 new candidates, such as
  15 / 45 minutes), and underfloor heating gets candidates at 150, 210 and
  300 minutes. In simulations the morning start missed by 2 – 5 minutes
  instead of 12 – 22 for such rooms, the same as before for the others
  (docs/learning.md, sections 5 and 9). The learning saved so far is kept;
  the new candidates are chosen once they learned a week. New attribute
  `inertia_fade_minutes`; the card's *Details* show both delays when they
  differ. Going back to an earlier version learns the rooms again (about a
  day).
- 📈 The SHC panel, on a wide screen: the chart beside the room is as tall as the room (no empty space under it).
- 🏷️ **The level names stay in English in every language** (`home`, `sleep`,
  `eco`, `away`, `comfort`, `activity`), as they are written in the schedule:
  Swedish, Danish and Russian now use them too, in the settings, the card, the
  alerts and the Russian README. The presence states and the Away mode of the
  house stay translated.
- 🔌 A relay turned on by hand that reaches the maximum temperature ends its
  manual change: the room follows its schedule again.
- 🔁 An alert that still applies after a restart is not sent again (only when
  its repeat is due); the quiet hours keep what they held.
- 🌡️ *Heating without effect* uses the outdoor temperature measured during the
  watched hours, not the one at the start.
- 👆 The card: a button waits for its service to answer (a double click sends
  once); *For a while* shows the levels and fields first, the explanation under
  them; the corners follow the theme (`--ha-card-border-radius`).

### Fixed

- 🧯 **A thermostat that did not accept the target no longer keeps the heat
  source on**: a TRV stuck after a reset stayed online saying it heats with its
  old setpoint, and the room asked for heat all day; until it holds a target
  again, the room asks by its own temperature and target, with the hysteresis
  (#104).
- 〰️ **The chart leaves a gap while SHC kept a room off**: an open window set
  to turn off, Summer, out of season or the cutoff on warm days left the room
  without a target, and the chart carried the last target over that time; the
  target line now stops there and starts again with the next target (#102).
- 💬 **The chart tooltip stays on the screen**: on a phone, near the middle of
  the chart, a long tooltip (such as *Heating · 3 h 5 min so far*) went past the
  edge; it now goes to the side where it fits, against the edge when neither
  side has room, and breaks its lines when it is wider than the whole chart.
- 📉 **The chart of a room whose thermostat reports every few seconds is drawn
  again**: with several days of such readings (some 100 000 points and more)
  it stopped with *Maximum call stack size exceeded* until the room was added
  again; its scale is now worked out point by point (#98).
- 🔍 **A second click on + in the chart zooms in again**: the reset button ⤢
  now appears at the start of the zoom buttons, so it no longer pushes + aside
  and takes its place under the pointer (#95).
- 📈 **The chart, the statistics, the history and the next days keep what they
  showed when a refresh fails** (a tab left in the background while Home
  Assistant reconnects): what failed is asked again after 30 s instead of 5
  minutes, and at once when the tab is shown again (#89).
- 🏷️ **Level labels on the chart no longer hide the temperature line**: a label
  moves under its line, or further along it, when the temperature (or the
  expected one) runs where it would sit; where the line runs all along it (a
  room going up and down around its target), the line shows through it (#88).
- 🔘 **Four buttons in a row no longer break a name inside a word** on narrower
  cards: the icon goes above the name until each button has about 130 px.
- 🔗 **No deprecation warning about the room devices** on Home Assistant
  2026.12: the link of a room to its house is set when the device info is made
  (#78).
- ⏭️ **Next on the forms that have more after them**: the room settings, the
  house setup, the option sections of two forms and the scenarios said Submit
  on every form, as if each one were the last; now Next until the last one
  (#76).
- 🎯 **A level marked from the panel's level row**: the field shows its
  temperature and *Set* sets that level; a number typed takes over (#71).
- ✨ **The chosen room in the panel**: its bar on the left bent with the rounded
  corners and looked broken; now a soft glow in the accent colour (#73).
- 🔢 **Level temperatures cut in Firefox**: the level fields are wider, so the
  value fits next to the arrows (#70).
- 💧 **The mold risk shown once**: a room with the mold risk alert showed both
  the alert triangle and the drop; the triangle now shows only the other alerts
  (#69).
- 🌡️ **The learned mean outdoor temperature** (used while the outdoor sensor is
  unknown) forgot older values per evaluation instead of per time: with
  frequent evaluations it was the mean of a few hours, not of a week.
- 🖥️ The SHC panel: a little space again between the house and the rooms (they touched).
- ⏱️ A device that does not answer no longer holds up the whole house: every
  command waits at most 30 s, then counts as failed (a late answer is still
  known as ours).
- 🧮 Offset calibration: a TRV that reports seldom no longer gets the same
  difference added again and again (a new offset only after a new report).
- 🚪 The departure delay counts from when a presence sensor stopped holding the
  house home, not from when the people left.
- 🗓️ Workday holidays are read again every day and when the Workday sensor
  changes (an edited holiday list was not seen).
- 🧾 The alert history is kept over a restart again.
- 🔐 Diagnostics leave out the room users and the presence history.
- 🗑️ Removing a house also removes its saved data.
- 🧩 `set_override` and `set_schedule` for several rooms: if one room is refused,
  none is changed.
- 🧱 An unexpected error of one device no longer stops the commands to the
  other devices of the room.
- 🔒 The child lock undoes a manual change through the evaluation of the house
  (never at the same time as one).
- 🔘 The room buttons: *Next* is counted, and no button stays alone on the last
  row.

## 2.7.1 – 2026-12-02

### New

- 🎨 **Colours from the theme**: the colours with a meaning in the card and the
  panel (heat, the levels, nearby and guests, warnings) can be changed by a Home
  Assistant theme, with the `shc-*` variables of `docs/shc-theme.yaml`. Without
  them nothing changes.

- 🔥 **Plain radiators without valves**: a *Switch (relay)* room may have no
  relay when it heats from the heat source of the house. It starts the boiler by
  its sensor and heats whenever the boiler runs, also for other rooms, so its
  learning and heating time follow the real heat (#60).

- 👥 **Who uses a room** (room option *Used by*): persons, or switches and
  helpers (guests, a winter garden) the room is heated for. While others are
  home but none of them is, the room goes to `away` (`eco` when one is nearby),
  with the delays of the house; the guest mode counts only in the rooms that list
  it. Empty: as before, for everyone (#57). Not offered on
  the whole-house zone, whose presence is already everyone's.

- ⏭️ **Next now**: the *Next* button of a room (card, panel) and the service
  `advanced_climate.advance_schedule` move its schedule on to its next level
  now, until the time of that change. It is still the schedule: presence,
  modes, windows and an empty room apply above it, and the optimal start works
  from the change after it. It ends by itself at that time or when the schedule
  changes; *Next* again (shown as on) or *Automatic* goes back (#58).

- 👁️ **What the house shows** (options of the house, *Display in the panel and
  the card*): the mode buttons, the people, the values of the house and the
  buttons, in the panel and in the card. Auto, the active mode and a button that
  is on are always shown; the mode entity keeps every mode, for automations.
  Saved without a reload (#54).

- 🇬🇧 **British English**: with Home Assistant in English (United Kingdom),
  the integration, the card, the notifications and Repairs say holiday for
  vacation and bank holiday for a public holiday (#54).

- 🇸🇪 **Swedish language support** for the integration, card, panel, visual
  card editor, notifications and Repairs.

- 🇩🇰 **Danish language support** for the integration, card, panel, visual
  card editor, notifications and Repairs, by Rpryning (#12).

- 🌀 **Another device heats the room**: a room field for the devices the
  person uses to heat it (e.g. a split A/C, `climate` entities). While one
  heats (in heat mode; in auto only while it says it heats), the room steps
  back as with a window open on frost protection, nothing is learned
  meanwhile and the reason says which device heats. SHC only reads them.
  Under *Now*, a chip shows that device with its mode and target (a tap opens
  it), with its own icon when one is set on it; the same icon on a folded room
  and a compact tile (#51).
- 📊 **What SHC did**, in the statistics of the panel: the hours the house was
  kept below its schedule by each rule (away, empty rooms, optimal stop, a
  window open), from four new house sensors (*Time away* and the others),
  counted while at least one room is under the rule.
- 🌡️ **For the same cold**, in the statistics: a period against the one
  before, as heating hours per degree between the targets and outside, so a
  colder week does not look like a worse one.
- ✅ **How the optimal start did, in the room**: reached early, with a tick,
  until the time of the level; late, beside the time to the target while it
  still heats, then how late while that level holds.
- 🎯 **A clearer arc for the room**: the target is a line across the arc in
  the colour of its level and the temperature now an open ring, in the colour
  of heat with a halo while the room heats; while it may not heat (window,
  pause, Off, Summer, warm outside) the arc goes grey with the reason under the
  temperature. During an optimal start the target line is outlined.
- ✨ **Motion where something changes**: the arc, the ring and the number move
  to a new value, a chart draws itself from the left when it opens, another
  room fades in in the panel and the statistics bars grow; nothing moves with
  *reduce motion* or while the card is off screen.
- 🔔 **On / off rooms checked too**: with *Verify commands*, a relay or an on /
  off thermostat that never reported the state sent to it gets it once more,
  then the alert *… did not turn on* or *… did not turn off*.
- 💶 **Energy in the chart**: with an energy price sensor or a PV surplus
  sensor, a lane at the top of the room chart shows when the price was high
  (red) or low (green) and when there was a PV surplus (yellow), by the limits
  of their adjustments; the values box gives the price and the surplus then.
- ⏱️ **How the optimal start did**, in the statistics of the panel: for each
  room, how its optimal starts ended in the period shown: reached in time
  (how many minutes early, on average), late (how many minutes, on average)
  or not reached while the level held.
- 🔥 **Since when, and the heat source** ([#30](https://github.com/sandreialexandru/Smart-Heating-Control/issues/30)):
  under the heat demand of the house, since when, and its heat source on or
  off since when, or how long its minimum on / off time still holds it
  (*Boiler: kept off 3 min more*), a tap opening it. In the details of a room,
  *Heating*: since when it asks for heat and heats (or stopped), with its
  heating time.

### Changed

- 🎚️ **Only the levels a room uses** in the *Levels* of the card: the ones of
  its schedule, plus *away* and *eco* (the rules set them too); with a house
  calendar all of them, since an event can name any level (#27).

- 🎨 **Clearer card and panel**: the heating time in the statistics in the
  colour of heating, as in the chart and the hours (the starts asked a lighter
  shade of it); the profile of the day and the next change on one line over the
  bar of the day (no more row under the chart); the outdoor values of the chart
  easier to read; less space between the house and the rooms in the panel.
- 🎚️ **Level temperatures in steps of 0.1** ([#45](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/45)):
  in the room options, the level numbers and the temporary target of the card
  (was 0.5). A room regulated by its sensor uses e.g. 19.8 as it is; a
  thermostat rounds it to its own step, and one that tells its step holds the
  target within half of it: not sent again and again, nor taken as refused
  (also a level in °C on a thermostat in whole °F).
- ⚡ **The devices of a room get their commands at once**, not one after the
  other: a slow one (ZHA waits for a battery TRV to confirm, sometimes half a
  minute) no longer holds the others back.
- 🔥 **The flame tells more at a glance**: grey while the room or the house
  only asks for heat (the heat source does not run yet), in the colour of heat
  and flickering while it really heats, with a glow on the house and on the
  open room.
- 🎨 **Colours that say what they mean**: the levels go from warm to cold by
  what each is for (*Comfort* raspberry, *Home* gold, *Activity* lime, *Eco*
  teal, *Sleep* indigo, *Away* slate, *Frost* ice), none of them the colour of
  the heat (the flame) nor of the alerts. Every chosen button (a mode, an open
  section, the lock) has the accent colour of the theme; the chosen room of
  the panel is marked by a bar, so an alert stays the one that stands out.
  The secondary text is a little darker, readable on the grey of the blocks
  too (at least 4.5:1).
- 📋 **Details easier to read**: groups with a title, one row per value (the
  name on the left, the value on the right), two groups side by side on a
  wide card; *Reset* in the title of *Learning*; adjustments only when there
  are some.

### Fixed

- ⏱️ The duration of `advanced_climate.set_override` in the action form goes up to
  72 hours, the most the service accepts (it offered up to 168, refused above 72).

- 🛏️ **Occupancy and the optimal start** (#56): an empty room no longer stops
  the optimal start (nobody is there yet), and when a warmer level begins the
  occupancy count starts from it, so a warmed room is not put on `eco` at once
  by the motion of the evening before.

- 🗓️ **No active schedule profile** looks at the coming dates (the next 8
  days), calendar events and holidays included, and names them: a room driven
  only by calendar events no longer gets a false alert (#47).

- 🚶 **Rooms with occupancy sensors when people come back** (#52): on the way
  home and during the preheating before the end of a vacation they now count
  as occupied and preheat with the others; once someone is home their count
  starts from the return, instead of staying on Eco until someone walks in
  after hours of an empty house.
- 🔕 **No sensor alerts at each restart** ([#48](https://github.com/sandreialexandru/Smart-Heating-Control/issues/48)):
  right after Home Assistant starts, the alert for unavailable temperature
  sensors waits for the first periodic check (*Periodic check every*), so
  sensors that simply have not reported yet raise none. The device sensor or
  eco still applies at once; a sensor still without a value then gets its alert.
- 🔥 **No short start of the heat source after a restart** ([#48](https://github.com/sandreialexandru/Smart-Heating-Control/issues/48)):
  until that first periodic check, the heat source and the circuit relays stay
  as they were found (frost protection aside), so the restored "heating" of a
  TRV that has not reported yet no longer starts the boiler for a few seconds.
- 🚪 **An empty room heated again after each restart** ([#46](https://github.com/sandreialexandru/Smart-Heating-Control/issues/46)):
  the last time someone was seen in a room with occupancy sensors is kept over
  a restart, so an empty room stays in eco instead of following its schedule
  for *Eco after no occupancy for* again. Someone present right after a restart
  (or a sensor unavailable while the house started) counts at once.
- 🔁 **An on / off thermostat or relay that confirms late** ([#44](https://github.com/sandreialexandru/Smart-Heating-Control/issues/44)):
  a Zigbee TRV or relay reports off (or on) seconds after the command; an
  evaluation in between (the heat source's own report, any room entity) read
  its older state back as the room's, so the heat demand came back for a second
  and the boiler started again (three relay clicks at each stop). Until the
  device reports, the room takes it as sent; any change of its state, also a
  person's, ends this at once.
- 🖐️ **A slow TRV taken for a manual change** ([#28](https://github.com/sandreialexandru/Smart-Heating-Control/issues/28)):
  a battery TRV that reported the new target itself while the command to it
  was still waiting (ZHA waits for it to confirm, sometimes half a minute) was
  taken for a person's change; with *A change on one thermostat: the whole
  room*, the room then kept it for the manual change time. What is sent is now
  noted before the command.
- 🖐️ **A preset sent again, with its own temperature, taken for a manual
  change**: a slow TRV on a preset sent again takes back the preset's own
  temperature and reports it by itself; that is no person's change.
- 🧩 **An error with a preset TRV when two commands met**: the check after a
  command, sent at the same time as a new decision for the same room, could
  end with an error in the log and leave that room's commands unfinished.
- ⏸️ **A command right after the pause began**: a decision made just before
  the pause (while a slow thermostat held the commands of the house) is no
  longer sent once the house is paused.

## 2.7.0 – 2026-11-23

### New

- 🏷️ **Show the title** in the visual editor of the card: the title can be
  hidden there too (until now only with an empty `title` in YAML)
  ([#27](https://github.com/sandreialexandru/Smart-Heating-Control/issues/27)).
- 🔗 **A change on one thermostat for the whole room**: in a room with several
  thermostats, *A change on one thermostat* (in the room's *Extras*) chooses
  *Only that thermostat* (as until now, the default) or *The whole room*. With
  the whole room a temperature set on one TRV is sent to the others too (each
  within its own range and limits), a preset of a level sets that level; off,
  boost, the end of a boost and only turning a TRV on again stay on that TRV.
  A temperature set while the TRV keeps showing its preset counts as the
  temperature. The card shows *on Living TRV left · whole room*
  ([#24](https://github.com/sandreialexandru/Smart-Heating-Control/issues/24),
  thanks @lars-a).
- 🇮🇹 **Italian reviewed by a native speaker**: clearer wording and the terms
  of the Italian Home Assistant (the remote sensor of a TRV was translated as
  the outdoor one) ([#23](https://github.com/sandreialexandru/Smart-Heating-Control/pull/23),
  thanks @mrCabez).
- 🇪🇸 **Spanish** for the integration (settings, entities, services, the
  notifications and the Repairs details), the card and its editor, and the
  panel, with a README in Spanish ([#21](https://github.com/sandreialexandru/Smart-Heating-Control/pull/21),
  thanks @PedroFlores199).
- 🗂️ **SHC panel**: a page of its own in the sidebar (*SHC*, for every user)
  with the whole house: the house on top, the rooms on the side, the chosen
  room in the middle, with everything the card shows and does. On a phone the
  rooms are a list and a room opens on the whole screen, with *Back*. The
  chosen room is kept in the address (`/shc#<room>`) and in the browser.
  Nothing to set up; the panel goes away with the last house deleted.
- 📊 **Statistics** (panel, *Statistics* tab): the heating time of the house
  by day, week or month (the last 14 days, 12 weeks or 12 months), each room's
  time and share over the same span, and by day how many times the heat
  source was asked to start. From the long-term statistics of Home Assistant;
  the starts from its history, so only the days it still keeps (10 by default).
  A tap on a bar shows that day, week or month: the time of the house, of each
  room and the starts asked; a tap again (or ✕) the whole span. With the
  temperatures: the mean outdoor temperature as a line over the bars, with its
  own scale on the right of the bars, the chart under it aligned with it (a
  tap on a point: its lowest and highest), the mean with the
  lowest and highest in the title and in the detail of a bar, and each room's
  mean temperature and target (its lowest and highest when hovered).
- 🔥 **Heating by hour** (panel, *Statistics* tab): for each room a row of 24
  hours, the darker the more minutes it was heated, over the last 7 days: the
  mean of the 7 days (when each room usually heats) or one of them; a tap on
  an hour shows its minutes.
- 🗓️ **The next days** (panel, *Schedule* tab): today and the next 6 days as
  the schedule will run them, every room on the day chosen with its levels
  (and their temperatures, *Eco 18°*) on a shared time line and the time now
  on today. The holidays (Workday), the
  profiles and the levels set by calendar events and the planned vacation are
  in: said above the bars, the levels and the vacation drawn over them. A tap
  on a room opens it with its schedule editor; its copy button (shown on hover,
  always on a touch screen), with the rooms to copy its schedule to.
- 📋 **Copy a schedule to other rooms** (card and panel, *Schedule* of a room):
  *Copy to other rooms* gives the rooms chosen of the house the same schedule,
  every profile with its days, in place of their own.
- 🖥️ **The panel on a wide screen**: the house in a bar (its name, people and
  values on a row; the mode, the heat source, the scenarios and its buttons
  under it); the chosen room with its chart beside it from the start (wider
  than the room), and under them its day and the temperatures of its levels. On a
  phone everything stays as in the card. The title is the name of the house
  (the name of the integration with several houses); the list of rooms is
  wider; the arrow keys go from room to room and from tab to tab, and where
  the keyboard is can be seen. The tab shown is in the address (`#week`,
  `#stats`, ...), so a link opens the panel on it.
- 🏢 **Rooms in groups** (panel): by floor (the floor of the area of the
  room) or by heating circuit, in the list of rooms, the *Schedule* and the
  *Devices*; chosen next to the tabs and kept in the browser.
- 🏘️ **Several houses** (panel): every tab shows the rooms of each house under
  its name, so rooms with the same name are told apart; in the History a room
  is written with its house (*Cabin · Bedroom*).
- 💧 **Humidity of every room** (panel, *Devices* tab): the air and the
  coldest wall of each room with a humidity sensor, those at risk of mold
  first; a tap opens its Details.
- 🔋 **Devices** (panel, *Devices* tab): every thermostat, TRV, switch and
  sensor of the rooms in one list, the unavailable ones first, with the
  battery of its device (when Home Assistant has one) and how long ago it last
  changed; a tap opens it.
- 🕘 **History** (panel, *History* tab): the decisions of every room and the
  alerts with their start and end, newest first, by day; only decisions or
  alerts, one room or all. The integration now keeps the alerts too (the last
  100 of each house, as the last 100 decisions of each room); an alert still
  on at a restart ends there and is told again after it. On top, the alerts on
  now, of every house, once each, with their room and since when (their number
  on the tab too); a tap opens the room.
- 📘 A new chapter of the guide on the panel.
- 📸 New pictures in the README: the card and the panel, on a desktop and on a
  phone (invented people and data).
- 🛒 Installing from the **Marketplace** of Home Assistant (2026.11), where the
  integration is in the default list: README, guide, reference and
  configurator; HACS stays for older versions of Home Assistant.
- 🧪 Tests of the panel and the card with a big house (24 rooms on 3 floors,
  72 devices) and with several houses, on a desktop and on a phone.

### Changed

- ↕️ **The order of the rooms in the card** ([#20](https://github.com/sandreialexandru/Smart-Heating-Control/issues/20)):
  in the visual editor the rooms chosen are dragged by their handles into the
  order of the card (the order of the `rooms` list, as in YAML).
- 📦 HACS and the Marketplace install the zip of each release (as a manual
  install does), so the number of downloads of a release on GitHub shows how
  many installed or updated to it.
- The card is made of modules that the card and the panel share; it looks and
  works as before. It loads from a folder with the version in its path, so
  every browser and the companion app load the new files after an update.

### Fixed

- 🎚️ **A preset sent again by itself** (rooms commanded by preset): when a
  thermostat that reports late did not show the command yet, the preset was
  sent again without the temperature known for it, and a thermostat whose
  presets have their own temperature went back to it, taken for a manual
  change. The temperature now goes again after the preset.
- 🃏 **The card missing after a house was deleted and another added**
  ("Custom element doesn't exist: smart-heating-control-card"): deleting the
  last house takes the card off the dashboard resources, and a house added
  then, without a restart of Home Assistant, did not put it back. It does now
  ([#25](https://github.com/sandreialexandru/Smart-Heating-Control/issues/25)).
- 🔌 **A room of several thermostats turned on and off** (*Command mode*:
  on / off): the room counts as on when one of them is, so one left off (a
  command it did not take, turned on by hand on another) stayed off. It is now
  turned on with the others.
- 📐 **The card in a narrow column** of a dashboard on a big screen (a small
  section, a masonry column): the rows of the schedule editor stuck out of the
  card, as the narrow layout followed the width of the screen and not of the
  card. They now follow the width of the room, and a field of the editor (the
  days of a profile with a long name) never gets wider than the room. On a
  small phone with big text, a folded room keeps its name: its icons go into a
  column.
- 📈 **The chart after a pinch and the bar on a phone**: the time under the
  finger could come out as no time at all, so the values showed *Invalid Date*
  and the outdoor temperature of now; the card could then fail with
  *Configuration error* until the page was loaded again. A window that is not
  a time is now never kept, the values are read from the window drawn, and far
  ahead without a forecast no outdoor value is shown (the one of now only for
  the hour ahead).
- 📈 **The chart after a lost connection**: when the history of a room could
  not be read (the connection to Home Assistant dropped for a moment), the
  chart showed only the plan, also when opened again, until the panel or the
  dashboard was left. Now it says so, and the history is asked for again when
  the chart opens again or the connection comes back; the same for the
  statistics, the history and the next days of the panel.

## 2.6.6 – 2026-11-18

### Fixed

- 🔁 **Set for a while a temperature that is a preset of the thermostat**: a
  Generic Thermostat given a temperature takes the preset that has it (23 °C:
  comfort). The room took it off that preset, the thermostat went back to its
  earlier temperature, then the temperature was sent again, over and over,
  until the room stopped sending for 15 minutes (*got 40 commands in 10 min*).
  A thermostat that already holds the temperature now stays on its preset.
- 🎛️ **Card editor: the switches show what the card does** ([#19](https://github.com/sandreialexandru/Smart-Heating-Control/issues/19)):
  on a new card the switches of the parts shown by default were off while the
  card showed those parts, so turning a part off took a switch on and off
  again. They are now on, as the card is.
- 🪟 **After a window, a thermostat's old target is not a manual change**
  ([#18](https://github.com/sandreialexandru/Smart-Heating-Control/pull/18),
  thanks @root-intruder): a TRV that wakes up after the window closed may report
  the target it had before the window (or go back to auto with it). It was taken
  for a manual change and held for hours instead of the schedule of that moment.
  Now the room follows the schedule and the thermostat is told its target again.
  A different temperature set while the window is open is still a manual change.

## 2.6.5 – 2026-11-16

### ⚠️ Before you update: the *Reference room* is removed

If you set a *Reference room* (*Heat source* options), it is no longer used
after the update: **every room of the heat source can then start the boiler**.
To keep only that room starting it, open every other room (⋮ → *Reconfigure*)
and turn off *Can start the house heat source* on the page after its devices:
those rooms become secondary rooms. They take heat while the boiler runs for
the room that starts it, as with the reference room, and frost protection still
starts the boiler for any room. Secondary rooms also allow more than one room
to start the boiler (the living room and the bedroom, the rest secondary),
which the reference room could not.

### New

- 🚰 **Zone valves without a heat source** (#10): circuit relays now work also
  without a *Heat source*, for zone valves wired to the boiler that start it
  themselves (one per floor, say). Leave the *Heat source* empty: the next page
  asks for the *Circuit relays*, and each room picks its *Circuit*. A valve opens
  while a room of it asks for heat and closes as soon as none does. Circuit
  relays left from a heat source removed earlier (they did nothing until now)
  are cleared once at the update; if you set up zone valves without a heat
  source in 2.6.5rc19, pick them again.
- 🌡️ **A thermostat on its schedule preset is put on manual** (e.g. Aqara,
  Tuya, Moes): with the *Temperature* command, a thermostat on `schedule` (or
  `auto`, `program`) that has a `manual` preset is put on `manual`, so its own
  schedule no longer changes it, as the TRVs in *auto* are put in *heat*. Also
  one that refuses the temperature while on its schedule (it was sent again
  and again). One that goes back to its schedule by itself is not a manual
  change (see below).
- 🌦️ **The weather tells what it does**: when the heating stops because it is
  warm outside, or starts again because it gets cold, the house says so
  (information), by the measured average or by the forecast, with its mean.
- 🏠 **Secondary rooms**: *Can start the house heat source* (per room, on by
  default, asked only for a room that heats from the heat source of the house).
  Off: the room never starts the boiler for itself and does not count for
  *Rooms needed*; its TRVs, valves or relays still open while it is below its
  target, so it takes heat only while the boiler runs for another room
  (enclosed balconies, a guest room, a hall). Frost protection still starts the
  boiler for it. A secondary room is never the cold room of the *Alert when a
  room stays colder than*. They replace the *Reference room* (see above). The card says *a
  secondary room: it takes heat when another room starts the heat source*.
- 🔁 **Secondary heat source**: a second heat source of the house for the
  same rooms and circuits (a heat pump next to the boiler; house option, at the
  heat source; empty by default). Only one runs, the other is kept off. The new
  *Heat source* select (and a row of buttons in the card, with the names of
  the devices) chooses *Primary*, *Secondary* or *Automatic*. Automatic follows
  a criterion: *PV surplus*, *Cold outside*, *Cheap power* or an on / off
  entity of your own, once it has stayed changed for the *Switching time* (15
  min by default). An unavailable source is replaced by the other one, with a
  warning. See the guide, chapter 8.
- 🔀 **Heating circuits** (#10): *Circuit relays* (house option, at the heat
  source; empty by default) and a *Circuit* per room on the boiler, for houses
  with several circuits on one boiler, each with its own pump or zone valve
  relay (floor heating and radiators, two floors). The relay of a room's
  circuit is turned on before the boiler starts and off after the boiler
  stops; while another circuit keeps the boiler running, a circuit no longer
  needed closes at once. The boiler is not started for a room whose circuit is
  off or unavailable (the card says *its circuit (…) is off*). A secondary room
  does not open its circuit; frost protection does. A room waiting for *Rooms
  needed* does not open its circuit, and *Keep the last TRV open* closes it
  once the boiler is off (no pump running all night). In a pause the circuit
  relays are not switched, except for frost protection.
- 🚨 **Circuit relay unavailable** (important alert): a circuit relay
  unavailable longer than *Alert when a device is unavailable longer than*.
  The rooms of its circuit get no heat, and with *Rooms needed* above 1 the
  boiler may not start for the other rooms either: repair the relay or change
  the circuits of the house.

- ♨️ **Top up while the boiler runs** (room option, off by default; TRVs or
  relays of the heat source): while the boiler runs for other rooms, a room
  only a little below its target (inside its hysteresis, so not asking yet)
  heats up to its target, so the boiler starts less often. It never starts
  nor holds the boiler, does not count for *Rooms needed*, needs its circuit
  already open, and skips a manual change, an open window, the pause and the
  optimal stop; its learning skips that time. A room kept open (*Keep the
  last TRV open*) that another room releases goes on topped up at once, its
  TRVs not closed in between. Its band is the hysteresis of the room, now
  asked also for a TRV that reports whether it heats when the room is topped
  up; *Keep the last TRV open* is asked only when a room with TRVs heats from
  the heat source. For a secondary room, which never starts the boiler, it
  catches the heat while the boiler runs for other rooms, so the room does not
  stay below its target until the next start.

- 🌍 **German, Dutch, French and Italian** for the integration (settings,
  entities, services, the notifications and the Repairs details) and the card
  (also its editor), besides English and Romanian;
  the documentation stays in English and Romanian. Help review them in #12.
  The READMEs are in the six languages, with the card demo playing on top.

### Fixed

- 🧱 **An inertia longer than 4 hours is learned** (up to 12 hours): rooms with
  underfloor heating in a thick screed or in a heavy building learned the
  longest candidate, 4 hours, as the best, so the optimal start began too late.
  Three longer candidates (6, 8 and 12 hours) are added; the learning saved
  until now is kept, and they are chosen only once they learned a week.
- 🎚️ **A thermostat as the secondary source can be switched by its mode only**:
  *Start and stop the source by its temperature* (and the *Heat source idle
  temperature*) was asked only when the primary source was a thermostat, so a
  heat pump thermostat next to a boiler relay was always held at its minimum
  while not in use, a target set on it taken back, with no way to turn that
  off. It is now asked when either source is a thermostat; off, the heat pump
  is only turned on and off, its own target and curve left alone.
- ⏱️ **Heating time of a thermostat commanded on / off** (#16): it now
  follows the thermostat (`hvac_action`), not the on / off decision. A
  thermostat left on keeps heating only in short bursts at its own target, and
  one told off can still heat: the time was counted too long or not at all.
  Only once the thermostat reported heating at least once: one whose
  `hvac_action` stays on idle keeps the on / off decision, as before.
- 🔥 **An on / off thermostat already on gets the maximum too**: found on at
  its own lower target (e.g. 17 with the room at 21), it now heats as far as
  it can, as when it is turned on, so the room reaches its target. Sent once
  each time it is on: one that keeps its own limit (22 with a maximum of 30)
  or ignores the temperature is not sent it again and again. One on its
  schedule preset (`schedule`, `auto`, `program`) with a `manual` preset is
  put on manual first, so it takes the temperature.
- 🛑 **A brake on command loops**: a device that gets more than 40 commands in
  10 minutes (something keeps changing it back: its own schedule, an
  automation, a TRV that does not keep the value) gets none for 15 minutes,
  with a warning, to save its battery and the radio. The alert ends after a
  calm hour.
- 🔁 **A TRV switching between auto and heat again and again** (#15, Tuya
  TRV602Z, since 2.6.4): put in *heat* from *auto*, some TRVs report *auto*
  again a second later, and they were put in *heat* again, every second. A TRV
  that goes back to *auto* by itself twice, each time within the hour after
  it was put in *heat*, is now left in *auto*, as before 2.6.4, also after a
  restart; reconfiguring the room tries it in *heat* again.
- 🔄 **Back to its schedule is not a manual change**: a thermostat that goes
  back to *auto* (or its schedule preset) by itself, whenever (a TRV minutes
  later, Netatmo or Tado when their manual time ends), was taken as a manual
  change and kept at the schedule of the thermostat for hours. Only *auto*
  chosen in Home Assistant by a user is a manual change now; otherwise the
  target is sent again. *Auto* pressed on the device itself is taken the same
  way; a temperature changed on it stays a manual change.
- 🎛️ **Commanded by preset, left at the frost temperature**: a thermostat
  that keeps its preset when it gets a temperature (window open, no *off*
  mode) stayed at that temperature after the window closed, and that value
  was learned as the temperature of the level. The preset is now sent again,
  with the temperature known for it (only to a device that kept that preset;
  one put on another preset, e.g. *away*, is left to it), and nothing is
  learned meanwhile.
- 🏖️ **After a vacation on the *away* preset** (#14, e.g. a heat pump with a
  holiday mode): commanded by *Preset*, with temperatures for the other
  levels, the thermostat stayed on *away*: it kept its holiday mode, or refused
  the temperature and was sent it again and again. It is now put on *none*
  first, then gets the temperature.
- 🔥 **A heat source with the range of the water** (e.g. 30–80 °C) with
  *Start and stop the source by its temperature*: it was sent 25 °C again and
  again (refused), or never heated (25–60 °C). It is now switched by its mode,
  and an alert says so once.
- 🔌 ***On / off* with the target of the thermostat below that of the room**:
  turned on, it now gets the maximum of the room as well, so its own target
  does not close it before the room is warm.
- ♨️ **Top up while the boiler runs started and stopped in a loop** with a
  sensor of a tenth of a degree: once topped up to its target, a room is
  topped up again only after it fell by the whole hysteresis (it asks itself
  then), or when its target changes (e.g. 18 to 21 at 06:00). Reaching the
  target by its own heating does not count (in 2.6.5rc21-24 the room was
  then never topped up again).
- 🔂 **The same command is not sent again** to a TRV that confirms late, while
  it has not reported a change (up to the verification after 2 minutes).
- ⏱️ **Secondary heat source: each source keeps its minimum on / off times**
  at a change: the old one stops after its minimum on time, the new one starts
  after its minimum off time.
- 🔕 The *commands paused* alert ends after a calm hour also when no command
  follows; the *minimum of the device* alert ends when the room wants more
  than that minimum again; the time the source changes is no longer shown in
  the past (while the source wanted is unavailable).
- 🌡️ **A thermostat that goes no lower than a minimum** (#14): the temperatures
  sent stay within the *min_temp* of its entity, as they already did within its
  *max_temp*. A heat pump whose entity stops at 16 °C was sent 12 °C in a
  vacation, Home Assistant refused it and it was sent again and again; now it
  is held at 16 °C and an alert tells it once. The card says it next to the
  reason (*held at 16°, the minimum of the device*); the *Decision* sensor has
  it as `held_at`. With a window open (*Frost protection*), such a thermostat
  is turned off instead, if it can be, rather than heating the open window at
  its minimum; *Mode off* keeps it at its minimum (frost protection).
- ⏸️ A change made on the devices in a pause (a heat pump making hot water,
  an automation) is no longer a manual change: in a pause something else
  controls the heating, so when the pause ends the decision is sent again. A
  manual change from the card or a service in a pause is still kept.

- 🕒 The card shows times in the *Time format* of the user profile of Home
  Assistant (24 h, 12 h, of the language or of the system); before, it always
  used the clock of the language, so English showed 12 h even when 24 h was
  set (#11).

## 2.6.4 – 2026-11-11

### New

- 🔓 **Keep the last TRV open** (house option, at the heat source, off by
  default): when no room asks for heat any more, the TRVs of the last room that
  asked stay open (the maximum of the room; On / off: on; Preset: that
  temperature), so the heat left in the boiler and the pipes has a way through,
  as with a bypass, and the valve does not move again during the night (less
  noise, less battery). Until another room asks for heat, a stronger rule takes
  the room (window, manual change, pause, mode, warm outside) or the room itself
  needs heat. The room asks for no heat meanwhile and keeps its target; it may
  get warmer than it, and its learning skips that time. The card shows *Kept
  open for the heat source*. Suggested by a user.
- 🏠 **Mode away** (#9): a fifth mode of the house, *Away*: nobody home, set by
  hand, without people or location tracking. Every room goes to `away` until
  another mode is chosen. Below a manual change of a room and the vacation,
  above the presence and the schedule; guest mode wins over it. One change for
  the whole house, from an automation, a button or a tablet.
- 📅 **Schedule profile select** (#9) for every room with its own schedule: it shows
  the profile chosen last while it is on (a workday profile on a Saturday too),
  and its *Used today* attribute the profile used today; choosing one does what
  turning it on in the card does (the active profiles of the same days go off),
  until another is chosen.
  An easy way to switch e.g. between `workday` and `home_office` from an
  automation. (Not the select of versions before 2.2, which was removed.)
- 🎬 **Scenarios** (#9): *Add scenario*, next to *Add room*: a name and, for every
  room in it, the profiles to turn on (several per room when they cover
  different days; profiles that share days are refused). The house's
  **Scenario** select and the buttons on the card choose one: it does in every
  room what its profile select does, and shows the scenario whose profiles are
  all on. A deleted room leaves the scenarios; a missing profile, overlapping
  days or a room without its own schedule is skipped and told in Repairs.
  When two scenarios match (one part of the other), the one setting more
  profiles is shown. A room that cannot take its profiles is skipped both when
  a scenario is chosen and when the select shows which one is on. A room
  switched to a schedule helper loses its profile select.

### Integration

- 🌡️ **A TRV left in auto is put in heat** (Temperature command): in *auto* a
  TRV follows its own schedule (e.g. the one stored in Zigbee2MQTT) and changes
  its target by itself, which came back as manual changes. Now, once it took
  the temperature sent and stayed in *auto*, it is put in *heat*. A thermostat
  that leaves *auto* by itself when a temperature is set (Netatmo, Tado; on
  Netatmo *heat* is a boost to the maximum) gets no mode command. A device with
  only *auto* stays in it,
  and the Preset command leaves the mode alone. *Auto* chosen by hand is still
  a manual change; with the child lock it is undone at once.
- 🚗 **Travel time for several people**: *Travel time sensors* takes one Waze
  or Google Travel Time sensor per person; the shortest trip counts, so the
  house preheats for whoever is closest to home (an unavailable sensor is left
  out). The trip of about 0 minutes of a person who is home is not someone on
  the way home (with the rule *Everybody* the heating is lowered when another
  person leaves). A single sensor chosen before keeps working. With Proximity,
  its *nearest* sensors already follow the closest person.
- The guide and the option texts now say plainly that a travel time sensor
  only tells how close someone is, not whether they are coming home, and
  recommend Proximity with its direction sensor for preheating on the way
  home.
- 🛠️ **TRV calibration that cannot work is refused** ([#6](https://github.com/sandreialexandru/Smart-Heating-Control/issues/6)):
  *Offset* or *External temperature input* without a room temperature sensor,
  or without the calibration entities, did nothing and said nothing; the room
  form now asks for them. The guide says which entity to pick and that the
  external input must also be selected on the TRV (Sonoff TRVZB:
  *temperature_sensor_select*).

### Card

- 🐞 *Set for a while*: its fields (the temperature and the hours typed) start
  again from the target of the room once the manual change ends, and the field
  lets go of the focus after *Apply* (while a field has it the card is not
  drawn again, so it could keep showing the old state).
- 🎨 **New look, easier to read** (design only, every value and button stays):
  - rooms are neutral: the level colour is only on the arc and its dot, not on
    the whole room; a room is outlined red for an alert that something does not
    work and amber for a warning (its alert icon in the same colour);
  - the arc ends exactly on the target when the room is within 0.3 °C (0.5 °F)
    of it, and the target is a dot on the arc instead of a mark across it;
    bigger, bolder temperatures;
  - the house: its values as a table with thin lines, the chosen mode and
    scenario tinted with the accent colour, the scenarios three per row in the
    same buttons as the modes, the five buttons as 3 + 2 with the icon next to
    the name (above it on a narrow card);
  - a folded room shows on one line the level, its target and the time to the
    target or the next change (*Home 21.0° · Sleep at 22:00*); a compact tile
    shows the target under *Target*, the next change, and the level below the
    arc;
  - an open room: the level and the rule in its header (*Home · Schedule*),
    *Now* and *Next* next to the arc, the buttons three per row (*Automatic*
    first while there is a manual change);
  - **messages in one shape** (a tinted band, the icon in a circle, the subject
    in bold): the pause band with a **Resume** button, the guest band with an
    **End** button, *Warm outside*, *Not heating* and the manual change with
    its end;
  - **alerts in the open room**, with a title, their number and a tap that
    opens the entity (they were the first item of the *Details*).
- ⏱️ **Set for a while with only the hours** ([#7](https://github.com/sandreialexandru/Smart-Heating-Control/issues/7)):
  with the temperature left empty, *Set* changes how long the current manual
  change lasts, from now (its level or temperature stays). Without a manual
  change, or with nothing typed, the card now says what to fill in instead of
  doing nothing.
- 📈 **Smoother chart on a phone**: a line with many points (a sensor that
  reports every minute, over 7 days) is drawn with only the points that change
  its shape, and while a finger or the mouse moves the chart it is drawn once
  per frame. Zooming and moving through the week no longer makes the card hang
  on a slower phone. A pan that ends outside the card (outside the window, for
  example) now ends properly, so the card keeps following Home Assistant. A
  card removed from the page (e.g. while editing the dashboard) no longer stays
  in memory.
- 👥 **Guest band with the Away mode**: it says the away mode is suspended and
  the rooms follow the schedule, as it does for a vacation.
- 📈 **Optimal start / stop in the chart**: its line and shaded band start at
  the level, like the other changes of the plan, instead of at the top of the
  chart, and the "start ~…" label sits right above the line.

### Alerts

- 🔇 **Silent temperature sensor**: a room temperature sensor that stays
  available but sends nothing at all (not even the same value) for 12 hours is
  told: a flat battery or a lost signal often keeps the last value, and the room
  was heated by an old one. A steady temperature is not silence. Off with 0,
  longer for sensors that report only on a change and for a template or group
  sensor (an average), which writes only when one of its sensors changes
  (*Alerts* options). A silent sensor of the room is left out until it reports
  again, like an unavailable one (the other sensors, else the thermostat, else
  eco); the sensor of a Generic Thermostat is watched too, and only told.
- 🧯 **Heating without effect**: a room that heats for 2 hours, clearly below its
  target, while its temperature rises much less than the learned model expects
  (a third of it) is told: a stuck valve, a heat source that does not start, a
  window open without a sensor. Only once the room has learned its model: before
  that, a slow heating (a floor) could not be told from a stuck one. Not with a
  window open, in frost protection or paused; a heating too weak for the cold
  outside expects little and is not told. Once the room warms up the alert
  ends and a new watch starts. Off with 0.
- The mold risk alert says the coldest wall *reached* its humidity (the value
  when the alert started; the card's humidity row shows the value now), and
  that airing and a warmer room lower *the risk*.

### Documentation

- An automation example for a room that is usually 16 °C and 22 °C while it
  is used, with `set_override` and `clear_override`, and why the integration
  has no climate entity of its own.

## 2.6.3 – 2026-11-05

🔒 The diagnostics no longer contain personal data, and HACS is now the first
way to install.

### Integration

- 🔒 **Diagnostics without personal data**: the alert recipients (phones,
  e-mail addresses), the people and where each of them is, the nearby zones,
  the distance and travel-time sensors and the text of the calendar event are
  replaced by `**REDACTED**`, since diagnostics are often attached to public
  issues.
- 🏷️ The integration has a category in Home Assistant (*Climate →
  Thermostats & heating*).

### Documentation

- The install steps start with searching *Smart Heating Control* in HACS (the
  Marketplace from Home Assistant 2026.11); the custom repository is the
  fallback. New buttons in the README add the repository and start the setup.
- A new demo of the card, with invented people.

## 2.6.2 – 2026-11-04

🔥 A thermostat that starts the boiler (Hive, Nest, Tado, Netatmo) can now be
the heat source of TRV rooms: it gets the maximum to start the boiler and an
idle temperature to stop it. 🔌 The room details list every device with its
state. 🏷️ Clearer setup choices, and a configurator that starts with what
heats your home. 🐛 Fixes in the card: the schedule editor in a dark theme,
typing a time, and the *Set for a while* fields on a narrow card.

### Integration

- 🔥 **Start and stop the source by its temperature** ([#6](https://github.com/sandreialexandru/Smart-Heating-Control/issues/6)):
  a thermostat as the heat source of the house (Hive, Nest, Tado, Netatmo, a
  Generic Thermostat) starts the boiler only by its own target and sensor, so
  switched to *heat* with a low target it never fired it. Now, like a TRV
  heated by the room sensors, it stays in its heat mode and gets the *Maximum temperature* of the
  house to start (not above its own maximum) and the *Frost protection* of the
  house to stop (not below its minimum): the boiler fires when the rooms ask,
  and the thermostat still protects against frost if Home Assistant stops. A
  target set on it by hand is taken back. New option *Start and stop the source by its temperature*
  (Heat source and heat demand → Heat source), **on by default**; off keeps the
  old behaviour (only its mode, heat / off). A thermostat without a target
  temperature is still switched by its mode.
- 🌡️ **Heat source idle temperature** (optional, with *Start and stop the source by its temperature*): what the
  thermostat source gets while no room asks, instead of the frost protection
  (e.g. 17.5 °C for a hallway thermostat that also heats radiators without
  TRVs). Below the maximum of the house.

### Setup

- 🏷️ **Clearer choices for the heating of the whole house.** *Other thermostats
  / TRVs* is now **Another thermostat for the whole home**, and *No heating
  devices yet* is now **Each room heats separately (TRVs, heaters, AC)**: a
  house with TRVs on the radiators picks the second one and adds its rooms.
  Only the labels and the explanations change; existing houses are not
  affected. The guide has a new section, *Which setup for my house?*, with
  every kind of home, and the configurator a new case for a thermostat that
  starts the boiler.
- 🏷️ **No more options called boost.** For the whole-house zone, *Boost TRV
  temperature while heating* is now **Heat by the room sensors** (also for a
  thermostat, not only for TRVs), with its page *Heating by the room sensors*.
  For a room it is now **Heat by the room sensor**, with its page *Heating by
  the room sensor* (was *TRV boost*); *Boost temperature* is now **Temperature
  while heating** in both. For the heat source the new option is **Start and
  stop the source by its temperature**. The explanation of each says when to
  choose the other one. The card shows *By the room sensor* instead of *TRV
  boost*. The explanations of the zone and of the room options now say what
  the devices get while heating: the *Temperature while heating*, by default
  the maximum temperature of the house. Only the labels and the explanations
  change; the settings are kept.

### Card

- 🔌 **Devices in the Details**: every entity of the room (thermostats,
  relays, temperature and humidity sensors, windows, occupancy, calibration)
  with its role and its state now; an unavailable, unknown or missing one is
  marked, a tap opens it. New `devices` attribute of the *Decision* sensor.
- 🐛 **Schedule editor in a dark theme**: the list of levels, the time
  fields and the time shown while dragging a handle were white on white.
  They now use the opaque background of the card, and the native pickers
  follow the dark or light theme.
- 🐛 **Typing a time in the schedule editor**: the field lost the focus after
  the first digit. Now the whole time can be typed; the bar follows at once,
  the rows are sorted again when the field is left, and Save right after
  typing still saves the new time.
- 🐛 **Set for a while on a narrow card** ([#6](https://github.com/sandreialexandru/Smart-Heating-Control/issues/6)):
  the temperature and duration fields cut their values (*17.* for 17.5,
  *aut* for auto) under their up / down arrows. The arrows are gone (the
  value is typed, or changed with the arrow keys) and the fields are a little
  wider. The *Set* button looks like the other buttons of the card.


### Configurator

- 🏠 **Your home** first: one choice (a Generic Thermostat, a smart
  thermostat, TRVs with a boiler relay, TRVs with a thermostat that starts the
  boiler, TRVs on only some radiators, heaters or air conditioners per room…)
  fills in the matching answers on the next pages; each one can still be
  changed.
- *Heated by* is no longer preselected: a page waits until it is answered.
  Its explanation is shorter, with the details under *Why?*.
- The summary flags a thermostat or relay used twice (in two rooms, or in a
  room and as the heat source).
- On a phone the progress shows the current part and step instead of cut
  labels.
### Development

- 🧪 Tests for what mutation testing found unchecked: the coldest wall below
  0 °C outside and the mold thresholds, distances between coordinates and a
  zone without them, far → nearby as an arrival, times like 24:00 or 06:60,
  the start of a schedule day that does not begin at midnight, the highest
  sun of the day in Bucharest in June and November, the clouds of every
  weather condition, and the renaming of a whole-house zone named like the
  house.
- 🧪 Tests from the first full mutation run (Python 62.8 %, card 30.2 % of
  the mutants noticed): the limit of ±3 °C on the adjustments, the levels
  exactly at the maximum or the frost protection, the edges of the band with
  the learned inertia, no optimal stop when it is off and the ones exactly on
  time, the texts in °F, which stretches the learning uses, the time to the
  target and the expected temperature during an optimal stop, every attribute
  of the *Decision* sensor, a preset or an hvac mode set by hand coming back
  after a window, the calibration within the range of its number, the valve
  exercise (5 minutes, after a manual change, only on its day), the alert for
  rooms that stay cold; in the card the history, the prediction and the
  tooltip values, and every button (mode, pause, guests, buttons of the
  house and the room, a temperature for a while, vacation dates, the
  heating time period, the schedule editor and its profiles).
- 🧬 The card's mutation jobs are split by how many mutants their lines have
  (12 jobs of about 400), not by equal lines (from 74 to 919).

## 2.6.1 – 2026-11-04

🔥 Relays, on / off thermostats and TRVs with the boost now start and stop by
the inertia the room has learned, so slow heating no longer overshoots. 📈 The
predicted temperature of the chart follows how each device really switches.
🖼️ The card is easier to read: an arrow shows whether a room warms or cools,
the learning shows as tiles and the chart legend hides or shows each line.
🧪 Many more tests, now also of the card, and a weekly mutation testing.

### 🧠 After the update

- ✅ **The learning is kept**: rooms that learned with 2.6.0 go on from there.
- 🔥 *Use the learned inertia* is **on by default** for relays, on / off
  thermostats and the TRV boost: it acts once the room has learned its model,
  only inside the hysteresis band. It can be turned off in the room options.

### Card

- ↕️ **Warming or cooling**: an arrow in the opening of the arc (also on the
  folded rows and compact tiles) while the room warms (↑) or cools (↓) by at
  least 0.2 °C per hour over the last 30 minutes, that is one step of a usual
  sensor (0.1 °C) in 30 minutes. New `temperature_trend` attribute of the
  *Decision* sensor (1, −1, 0).
- 🧠 **Learning in Details**: while learning, two bars (*with heating 2 of
  4 h*, *without heating 1 of 4 h*); once learned, one tile each for the
  heating, the inertia, the weather curve, the sun and the heat loss.
- 📈 **Chart**: tapping a legend item hides or shows its series (kept in the
  browser); the expected sun is a faint yellow area in the outdoor band, once
  the room has learned that the sun warms it.
- ⏳ A manual change with an end shows the time it has left (*until 15:10 ·
  1 h 30 min left*).
- 🏠 The house tiles are two by two on a narrow card and in one row on a wide
  one; the room buttons have short labels (*For a while*, *Levels*).
- 🔲 The line of a compact tile: the time to the target while the room heats,
  else the next change (the manual change and the open window are shown by
  their icons).

### Integration and card

- 🐛 A level that the thermostat has no preset for and whose temperature is
  unknown (e.g. a Generic Thermostat without that preset) was taken as already
  reached: nothing was sent and the *preset missing* alert never came. Now the
  alert comes.
- 🔥 **Use the learned inertia** (new option of the *On / off control* and
  *TRV boost* steps, on by default): for a relay, a thermostat commanded
  *On / off* or TRVs with the boost, once the room has learned its model, the
  heating stops a little early when the heat already given would take the
  room to the top of the hysteresis band, and starts a little early when the
  room would fall to its bottom before the heat arrives. The band and the
  minimum on / off times stay the limits; until the room has learned, only
  the band decides. In simulations the mean distance from the target fell
  from 0.33 to 0.27 °C with cast iron radiators on a relay (no more time
  above target + 0.5 °C, before 14 %), from 0.9 to 0.45 °C with floor
  heating, and from 0.28 to about 0.24 °C with TRVs with the boost (time
  above target + 0.5 °C from 5 – 7 % to almost 0). The card says *stopped
  early: the heat already given still takes the room to ~21.3°* while it
  waits (`no_heat_reason` `inertia`). See [the guide](docs/guide/07-optimal-start-stop-and-learning.md#starting-and-stopping-by-the-inertia).
- 📈 **The predicted temperature follows the device.** The chart switches the
  heating ahead as the device does: Generic Thermostat by its cold and hot
  tolerance, relays, on / off control and the TRV boost by the hysteresis (and
  the learned inertia), thermostats without `hvac_action` by the hysteresis.
  The line now goes up and down around the target as the room does, instead
  of staying flat with many short heating periods. Thermostats and TRVs that
  regulate by themselves, and a Generic Thermostat set up in YAML (its
  tolerances cannot be read), still hold the target; their heating ahead is
  one period. The *Heating rate* sensor has the `band` in its `model`.
- 🏠 Clearer words for the presence of the house: *the house state is Home*
  instead of *the house is home* (*starea casei e „acasă”* in Romanian), in
  the setup forms and in the guest mode banner of the card, so it is not
  mistaken for the level *home*.

### Development

- 🧪 The tests of the card are in the repository (`tests/card`, 55 checks in
  Chromium with a fake Home Assistant) and run in CI on every push.
- 📊 CI measures the test coverage (on the newest Home Assistant) and shows it
  in the summary of the run; it must stay at least 93 %.
- 🧪 New tests of the rooms as they are used: Generic Thermostat, thermostats
  with their own presets or on / off, TRVs in summer, a relay turned on by
  hand around an open window, the child lock, manual changes for the whole
  house or until the next reevaluation, the valve exercise, a Schedule helper,
  a calendar event, a thermostat as the heat source, tariff and solar
  adjustments, unavailable devices, low batteries, offset calibration, the
  buttons and the services (coverage from 89 % to 93 % or more).
- 🧬 Mutation testing (`tests/mutation`): about 3,700 small changes of the
  Python code, and those of the card with Stryker, each run against the
  tests, to find the mistakes no test would notice. A workflow runs it every
  week in the night to Sunday (and by hand from the Actions tab) and writes a
  report of the survivors.
- 🧩 The room controller is split by job into `room.py` (state, schedule,
  decision) and `room_devices.py`, `room_override.py`, `room_optimal.py`,
  `room_alerts.py`, `room_status.py`. Nothing changes in what it does.

### Documentation

- 📖 A new README that shows what the integration does, with a video of the
  card (40 s, played in the page) and new pictures. The technical
  details that were in it are in the new [Reference](docs/reference.md).
  The same pictures, the GIF and the video are in the card chapter of the
  [guide](docs/guide/10-card.md).
- 🏠 The same wording for the presence of the house in the guide, the
  specification and the configurator.
- 🧭 The configurator explains *Use the learned inertia*, the learned sun and the external temperature
  written again every 30 minutes.

## 2.6.0 – 2026-11-03

🧠 Every room now learns a physical model of itself and uses it for optimal
start and stop. 🌦️ The model follows the weather curve of the boiler and ☀️
the sun. 🍄 A new alert warns about mold risk. 📈 The chart keeps 7 days of
history and draws the temperature the model expects.

### 🧠 About the learning: what to expect after the update

- 🔄 **Coming from 2.5.0 or earlier, the learning starts again.** The old
  heating and cooling episodes do not fit the new model and are discarded.
  The learning of the 2.6.0 alphas (from a4) and betas is kept.
- ⏱️ **About a day until the first model.** A room needs 4 hours with
  heating and 4 hours without, as 8 stretches of 30 minutes each. In a
  lived-in room these usually come within the first day. Until then it uses
  60 minutes per degree, no inertia and the longest optimal stop you set. The
  card shows the progress, e.g. *learning… 2 of 4 h with heating, 1 of 4 h
  without*.
- 📐 **What is learned, with nothing to set:**
  - how fast the heating warms the room;
  - the 🌡️ **weather curve**: how much more a boiler with outdoor compensation
    gives in the cold, or less for a heat pump; 0 when there is none;
  - how fast the room loses heat to the outdoors;
  - the ⏳ **inertia**: how slowly the radiators or a floor heating react;
  - ☀️ how much the **sun** warms the room.
- 🌡️ **The weather curve** is learned once the room has heated at outdoor
  temperatures with a standard deviation of at least 1 °C, for example heating
  by day and by night with the outdoors ±1.5 °C apart. Until then it is 0.
- ☀️ **The sun** is learned only in a house with a weather entity, because it
  needs the clouds. It is used once clearly seen: at least 5 standard errors
  from 0, after enough sun. For example, 12 stretches of 30 minutes at a sun
  signal of 0.3 is enough (12 × 0.3² = 1.08, above the threshold of 1). A room
  without sun keeps 0. In the card *Details* the *Sun* row appears only from
  then on. It starts from 0 also for those coming from a 2.6.0 beta.
- 📉 **It keeps adapting.** Older measurements count half after 7 days, so the
  model follows a house that changes (new radiators, another boiler curve, the
  season). Measurements far from the model, like a door left open or cooking,
  count less. *Reset learning* starts from zero at once.
- 📊 **How good it is**, in simulations of fictional rooms, not measurements:
  - with a weather curve, the mean error of the optimal start fell from
    16 – 42 to 4 – 8 minutes;
  - in a room with a south window, the mean error of a 3 hour prediction fell
    from 1.1 – 1.2 °C to 0.2 °C by day and from 0.9 – 1.0 °C to under
    0.1 °C at night.

  The details, assumptions and every number are in
  [How the integration learns](https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/learning.md).

### 🏠 Integration

- 🧠 **New learning: a physical model of every room.** Instead of heating and
  cooling episodes, each room learns, continuously and with or without
  heating, how fast its heating warms it, how that changes with the outdoor
  temperature (the **weather curve** of a boiler with outdoor compensation, or
  a heat pump that gives less in the cold; 0 when there is none), how fast it
  loses heat to the outdoors and its **thermal inertia** (how slowly the heating reacts: the
  boiler, the radiators or a floor heating warm up first after a start and keep
  giving heat after a stop). The inertia is learned, nothing has to be set.
  Optimal start, optimal stop, the time to target and the expected temperature
  at the change are a minute by minute simulation of that model. Older
  measurements count less (half after 7 days), so the model follows a house
  that changes; measurements far from the model (a door left open, cooking)
  count less. In simulations of houses with a weather curve the mean error of
  the optimal start fell from 16 – 42 to 4 – 8 minutes. See
  [How the integration learns](docs/learning.md).
- ☀️ **The sun is learned too** (in a house with a weather entity): how many °C
  per hour the sun adds to each room, from the sun height (calculated from the
  time and the location of Home Assistant) and the clouds of the weather
  entity (`cloud_coverage`, else its condition). It is used only once clearly
  seen (at least 5 standard errors from 0); a room without sun keeps 0. No new
  setting, no orientation to give. The predictions count the sun of each
  minute with the clouds of the hourly forecast: a sunny morning needs a
  shorter optimal start, a sunny afternoon allows a longer optimal stop. In
  simulations of a room with a south window the mean error of a 3 hour
  prediction fell from 1.1 – 1.2 °C to 0.2 °C by day and from 0.9 – 1.0 °C to
  under 0.1 °C at night. The *Solar gain* room setting is unchanged. The *Heating
  rate* sensor shows `sun_gain`; the *Outdoor average* sensor `sun_forecast`.
- 🔄 **The learning starts again after the update.** The saved episodes do not
  fit the model and are discarded. Until a room has seen 4 hours with heating
  and 4 without (usually within the first day) the default is used: 60 minutes
  per degree, no inertia, the longest optimal stop.
- **One *Reset learning* button per room** replaces *Reset heating learning*
  and *Reset cooling learning*; the old buttons are removed by themselves.
- The *Heating rate* and *Cooling rate* sensors show the model (heating, heat
  loss, inertia, the heat reaching the room now, the learning progress); the
  episode attributes are gone. The card shows *45 min/°C now · inertia 30 min*,
  or the learning progress.
- **The *Thermostat tolerance* field is removed** (thermostats commanded by
  temperature or preset): it only marked where a heating episode started, and
  the new learning has no episodes. The *Thermostat* page now appears only for
  a thermostat that does not report `hvac_action`, to ask for its hysteresis.
- 🚶 **Back from eco after presence of** (new room option, with occupancy
  sensors; 0 minutes by default, as before, at most 60): a room in eco for no occupancy
  follows its schedule again only after someone has been present without a
  break for that long, so a short visit does not start the heating
  ([#4](https://github.com/sandreialexandru/Smart-Heating-Control/issues/4)).
- 🍄 **Mold risk alert** (a warning) for a room with the new optional *Humidity
  sensor* (rooms step *Sensors*): the humidity at the coldest wall, from the
  room temperature and humidity and the outdoor temperature (DIN 4108-2
  method); 80 % or more for an hour raises it, below 75 % it ends. Without a
  humidity sensor or without an outdoor temperature (sensor or weather entity)
  no mold alert is sent; a humidity sensor that measures outdoors (on the
  weather entity's device, or on the outdoor sensor's device when it has no
  other temperature sensor) is refused. The *Decision* sensor shows `surface_humidity`.
- 🐛 **Fix: TRV calibration with the external temperature**
  ([#5](https://github.com/sandreialexandru/Smart-Heating-Control/issues/5)).
  A change of one step was sometimes not written (in floating point
  19.7 − 19.6 is 0.0999…, below the step of 0.1), and an unchanged value was
  never written again, so a Sonoff TRVZB went back to its own sensor after
  about 120 minutes. A one step change is now written, and the external
  temperature is written again every 30 minutes even when unchanged.
- 🐛 **Fix:** after saving the options, the old settings could still wake up
  once (at the next schedule change) and send a command; it no longer does.

- The code of a room is split: what was sent to the devices and their limits
  (`device_echo.py`), open windows (`window.py`), alerts and notifications
  (`notifier.py`); the evaluation of a room runs in named steps.
- The log lines of the notifications come from
  `custom_components.advanced_climate.notifier` (before: `.house`).

### 🖼️ Card

- **The chart opens in a window** over the dashboard, larger, instead of inside
  the room (one room at a time; closes with ✕, a click outside or Esc).
  The window is always opaque, also with themes whose cards are transparent.
  It stays open and in place while the values update, and a click inside it
  (on its margin too) does not close it. Leaving the dashboard closes it (it
  does not pop up again on return); a phone turned keeps it open.
- 📈 **The chart keeps 7 days of history**: it opens on the last 24 hours and the
  next 12, zooms out up to the 7 days and moves through them with the
  navigation bar (shown only while the mouse is over the chart or a finger is
  on it) or a sideways scroll. The values under the pointer are in an opaque
  box. After the first load only what is new is fetched.
- 🔮 **Predicted temperature** in the chart (dotted), once the room has learned:
  the learned model simulated along the planned target, with the forecast and
  the expected sun; the
  periods it heats are shown lighter in the heating lane.
- A fine line at every midnight in the chart, between the days.
- 💧 **A drop icon** (*Mold risk*) on the room, folded or open and in compact
  mode, while its mold risk alert is active.
- **Details**: the state of the learning (with its usual error), the weather
  curve, the learned sun once seen (*+1.50 °C/h with the sun overhead in a clear
  sky · now +0.60 °C/h*), and with a humidity sensor the humidity of the air and at the coldest
  wall (marked *mold risk* from 80 %).

### 🛠️ Development

- CI checks the formatting (`ruff format`) and the types of the plain modules
  (mypy); new unit tests for the split parts and a test of the window timings
  of the guide.

## 2.5.0 – 2026-11-02

### Integration

- Notifications by how much an alert matters: *Important alerts to*,
  *Warnings to* and *Information to* (phones, email or any notify service or
  entity, several each). The texts are in the language of Home Assistant
  (Romanian or English), with the room. Quiet hours send only the important
  alerts; the others follow when they end, if they still apply. The end of an
  alert (a device back, a window closed, a battery replaced) is told too, and on
  a phone it replaces the alert. The start and the end of the automatic vacation
  are sent as information. A *Notification service* of an earlier version keeps
  working until the *Alerts* options are saved again; the form offers it as the
  recipient.
- Email: the addresses can be written after the notify service
  (`notify.me_gmail_com: ana@example.com, ion@example.com`) and go as its
  target, so the Google Mail integration sends the alerts too.
  A recipient written with capitals (e.g. *Notify.* from a phone keyboard) is
  accepted.
- More messages, only for rare events: a room that falls below the frost
  protection temperature (warning, its end told too), a pause left on (warning
  after *Remind when the pause lasts longer than*, 12 h by default, then once a
  day), and as information the start and end of the heating season, a planned
  vacation that starts, the preheating before the return and guest mode that
  ends by itself.
- A room can be set not to heat from the heat source of the house (*Heats from
  the heat source of the house*, in the room's devices step, shown only when the
  house has a heat source; on by default). A room with its own heat (electric
  heater, heat pump, air conditioner) then no longer starts the boiler, does not
  count for the rooms needed, and its heating and learning follow its own device.
- The whole-house heating choice explains better when to pick *No heating
  devices yet*: every room has its own heating (TRVs, electric heaters, a heat
  pump or air conditioner, underfloor heating).
- Rooms with a Generic Thermostat no longer ask for temperature sensors: GT
  keeps the temperature by the sensor of its own configuration, and the
  integration uses that one too, so the card and the learning match what GT does.

  > **Warning – Generic Thermostat rooms with temperature sensors chosen in the
  > integration:** they keep working until the room form is saved again; saving
  > it removes them. To keep another sensor, set it as the sensor of the Generic
  > Thermostat itself.
- The options show only what can apply to the house:
  - *Heat source and heat demand* is no longer in the menu when the *Whole house*
    zone is a Generic Thermostat or a relay;
  - *Alert when a room stays colder than* moved to *Alerts*, shown only with
    more than one room (its value is kept);
  - *Manual change applies to* is shown only with more than one room, the
    *Automatic vacation* only when the house has people;
  - a room's *nearby* choices are shown only when the house has nearby zones.
  A value hidden this way stays saved and works again when it can apply.

  > **Warning – houses with a Generic Thermostat or a relay on the whole house
  > that still have a *Heat source*:** it now goes away when the *Heating of the
  > whole house* is saved (no longer from the heat source form, which is gone
  > for these houses). Check before saving that the Generic Thermostat (or the
  > relay) is the one that starts the boiler.
- The interactive configurator follows the latest forms: the heat source is not
  offered for a Generic Thermostat or relay on the whole house, the colder-room
  alert under Alerts, the room option for the heat source of the house, no temperature sensors for Generic
  Thermostat rooms, the bypass warning and the clearer whole-house choice; its
  Romanian text is impersonal.
- The diagnostics list every kept heating episode (`episode_list`) and cooling
  episode (`cooling_episode_list`) of each room, not only their number.

## 2.4.3 – 2026-10-31

### Integration

- The minimum on / off times are 0 by default (no wait), for the heat source
  and for the relays of the rooms: the heat follows the demand at once, so the
  heat source stops as soon as the last room reached its target. Houses and
  rooms that saved their own values keep them; a few minutes still protect a
  boiler without its own anti-cycling or spare a mechanical relay.
- The *Heat source* is no longer offered when the *Whole house* zone is a Generic
  Thermostat or a relay: that zone already starts the boiler. The form then
  shows only the alert for a room that stays colder.

  > **Warning – houses with a Generic Thermostat or a relay on the whole house:**
  > if a *Heat source* was chosen there, it keeps working until the options form
  > *Heat source and heat demand* is saved again; saving it removes the heat
  > source. Check that the Generic Thermostat (or the relay) is the one that
  > starts the boiler before you save, since nothing else will start it then.
- The heat source form warns that with TRVs on every radiator the installation
  needs a bypass or a radiator without a TRV (also in the guide, chapter 8).

## 2.4.2 – 2026-10-30

### Integration

- A person who turns a TRV down during a boost (after the TRV showed the boost
  value) is a manual change again, not the TRV's own maximum: no false alert,
  and the next boosts are no longer cut to that value for a day. The same for
  turning it up a little during frost protection. A limit is learned only
  within 5 minutes of the command and only while the TRV has not shown the value
  sent.

## 2.4.1 – 2026-10-30

### Card

- The room buttons wrap into even rows (one row up to five buttons) instead of
  breaking their words when there are six.

### Integration

- Guest mode wins over every vacation (the vacation mode, the dates or the
  automatic one): while it is on, the rooms follow the schedule; the vacation
  goes on when it is turned off. The card band says the vacation is suspended.
  The automatic vacation comes back at once after the guests, unless one of the
  people is near or home then.
- A TRV with its own Max / Min temperature on the device (narrower than its
  entity, e.g. 25 °C on a Tuya TRV) is no longer taken for a manual change when it
  holds its limit after a boost, the valve exercise or frost protection; the next
  commands stay within it and an alert tells it (tried again after a day).
  A TRV that already held its limit (so it reports nothing new) is recognised
  by the command verification too (after the value was sent again), instead of
  being told as not accepted.

## 2.4.0 – 2026-10-29

### Card

- The room buttons (Set for a while, Schedule, Chart, Levels, Details, Lock and
  Automatic while there is a manual change) are right under the arc, with the
  sections they open; the day bar comes after them.
- The chart opens with its own **Chart** button and its history is loaded only
  then; while it is closed the next change is shown next to the arc.
- The house has the same title in every view: the house icon and name, the
  presence (Home / Nearby / Away) and the flame.
- The arc ends exactly at the room temperature (it went a little past the target
  mark when both were equal); the target mark is thinner.
- An alert icon on the folded and the open room while the room has alerts; its
  title lists them, the Details explain them.
- A new schedule profile keeps only letters, digits, spaces, "_" and "-" in its
  name (what the integration accepts), instead of being refused at saving.

### Integration

- Window detection from the temperature: a jump of the room temperature because
  a sensor stopped or came back (or the device sensor took over) no longer
  counts as an open window; a real drop still does.
- Window detection from the temperature keeps the readings of the whole window
  (e.g. 30 minutes) however often the temperature is read; before, a busy house
  could shorten a long window and miss a slow drop.
- In a room without a room sensor, a TRV that stops reporting no longer counts
  as an open window (the temperature of the other TRVs is not a drop).
- A thermostat that reports an older command late (e.g. 21 °C after 12 °C was
  already sent), or that shows the new value and then reports the old one once
  more (e.g. Tuya TS0601), is no longer taken for a manual change: the values
  sent in the last 5 minutes and the temperature or preset shown before each
  command are recognised until the device has shown the last value for 1 minute. A change
  from the card keeps its duration.
- A level named like the key of another level (e.g. Eco named "home") no longer
  turns the schedule around; the room settings refuse such a name.
- The heat source and the house checks (rooms left cold, weather alerts) are
  guarded on their own: an error of one does not skip the others.

### Releases

- Beta versions are published as pre-releases (e.g. `2.3.30b1`): HACS shows them
  only to those who turned on the beta versions for this repository.
- The release notes are written here, as text, instead of the list of commits.
