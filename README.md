<img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/custom_components/advanced_climate/brand/icon@2x.png" alt="Smart Heating Control" width="128" align="right">

# Smart Heating Control

**English** | [Română](README.ro.md) | [Deutsch](README.de.md) | [Nederlands](README.nl.md) | [Français](README.fr.md) | [Italiano](README.it.md) | [Español](README.es.md) | [Svenska](README.sv.md) | [Dansk](README.da.md) | [Русский](README.ru.md) | [Magyar](README.hu.md) | [Čeština](README.cs.md) | [Polski](README.pl.md) | [Українська](README.uk.md)

[![Home Assistant Marketplace Default](https://img.shields.io/badge/Home%20Assistant%20Marketplace-Default-41BDF5.svg?logo=homeassistant&logoColor=white)](https://hacs.xyz/)
[![Validate](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml)
[![Tests](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml)

**Like Smart Heating Control? Support its development:**

<a href="https://ko-fi.com/sandreialexandru"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Support on Ko-fi" height="44"></a>

**Heating for Home Assistant that knows who is home, learns how every room
heats and tells you why it does what it does.**

Warm when you get home, cool when nobody is there, never wasting heat on an
open window, and no rules to write. It works with what you already have:
Generic Thermostat, TRVs, smart thermostats or a plain relay.

<p align="center"><a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-demo.gif?v=20261222" alt="The card in use · invented people and data" width="440"></a></p>

<p align="center"><sub>The card in use · invented people and data · <a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4">the video in better quality</a></sub></p>

## What it does

**Knows who is home.** Every person is *home*, *nearby* (somewhere in your
town) or *far*. The house heats for whoever is there, keeps *eco* while you
are only nearby, goes to *away* when everyone is far, and, with Proximity
(recommended, with its direction) or a travel time sensor, starts heating
again when someone is on the way back.

**Learns every room by itself.** Each room learns how fast it warms, how it
cools, how slowly its radiators or floor react, how a boiler with a weather
curve gives more in the cold and, with a weather entity, how much the sun
warms it. Then it starts heating just early enough to be warm on time, and
stops early when the room will stay comfortable anyway. Nothing to set: a
room needs about a day, 4 hours with heating and 4 without.

**Schedules that fit your week.** Profiles for workdays, weekends, single
days or holidays (from the Workday integration), a calendar that picks the
profile of a day, or an existing Schedule helper. Edit them in the card by
dragging the times.

**Open windows and manual changes, handled.** A window sensor or a sudden
temperature drop lowers the heating; neighbouring rooms can follow. Turn a
thermostat by hand and the change is kept for as long as you chose, then the
schedule comes back.

**Weather aware.** Turns the heating off when it is warm outside (also from
the forecast), keeps a heating season, adds heat in hard frost, and lowers a
sunny room.

**Energy.** Starts the boiler only when a room needs it, follows a dynamic
tariff or solar surplus, switches to a second heat source (a heat pump while
the sun shines, the boiler when it is very cold) and counts the heating time
per day, week or month.

**Safe.** Frost protection always, a maximum temperature, every command
checked and sent again if it did not arrive, alerts for open windows,
unavailable devices, low batteries and **mold risk** at the coldest wall, and
a weekly valve exercise for TRVs.

**Explains itself.** Every room has a *Decision* sensor with the rule that
won and why, an event on every change, and diagnostics with the last 100
decisions.

**Fits your house.** Generic Thermostat (only the preset is chosen; your
thermostat keeps working as before), TRVs with calibration from a room sensor,
other thermostats, relays. °C or °F per house. In English, Romanian, German, Dutch, French, Italian, Spanish, Swedish, Danish, Russian, Hungarian, Czech, Polish and Ukrainian.

## The card

A Lovelace card comes with the integration and is added to the dashboard
resources by itself.

<table>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-hero.png?v=20261222" alt="The house with its people, mode and buttons, an open room and the other rooms folded" width="360"><br><sub>The house and its rooms</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-details.png?v=20261222" alt="Room details: temperatures, humidity, the next optimal stop and what the room learned" width="360"><br><sub>What a room learned</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-chart.png?v=20261222" alt="The chart: temperature, target, heating, outdoor temperature and the predicted temperature" width="720"><br><sub>7 days of history and the next 12 hours, with the temperature the room expects</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-light.png?v=20261222" alt="A manual change with the Set for a while section open, light theme" width="360"><br><sub>Set a level or a temperature for a while</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-compact.png?v=20261222" alt="Compact card: one tile per room" width="360"><br><sub>Compact: one tile per room</sub></td>
  </tr>
</table>

```yaml
type: custom:smart-heating-control-card
```

In the corner, an open room can show a picture and a light by its temperature,
blue to orange (both off by default).

Every part can be hidden; the options are in the [guide](docs/guide/10-card.md).

## The panel

A page of its own in the sidebar, **SHC**, for every user: the whole house on
one screen, the schedule of every room for the week ahead (copied to other
rooms with one tap), statistics (heating time and temperatures by day, week or
month, and when each room heats hour by hour), the history of the decisions
and alerts with the alerts on now on top, the humidity of the rooms with the
risk of mold, and every device of the rooms with its battery. Nothing to set
up; the [guide](docs/guide/13-panel.md) has the details.

<table>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-rooms.png?v=20261222" alt="The whole house on one screen, the rooms grouped by floor · invented people and data" width="720"><br><sub>The whole house on one screen, the rooms grouped by floor</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-schedule.png?v=20261222" alt="The week ahead of every room, with the calendar · invented people and data" width="360"><br><sub>The week ahead of every room, with the calendar</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-stats.png?v=20261222" alt="Heating time against the outdoor temperature · invented people and data" width="360"><br><sub>Heating time against the outdoor temperature</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-heatmap.png?v=20261222" alt="When each room heats, hour by hour · invented people and data" width="360"><br><sub>When each room heats, hour by hour</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-devices.png?v=20261222" alt="Humidity and mold risk, every device with its battery · invented people and data" width="360"><br><sub>Humidity and mold risk, every device with its battery</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-rooms.png?v=20261222" alt="On a phone · invented people and data" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-room.png?v=20261222" alt="On a phone · invented people and data" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-schedule.png?v=20261222" alt="On a phone · invented people and data" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-heatmap.png?v=20261222" alt="On a phone · invented people and data" width="180"></td>
  </tr>
</table>

<p align="center"><sub>On a phone · invented people and data</sub></p>

## Get started

[![Open your Home Assistant and add this repository](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=sandreialexandru&repository=Smart-Heating-Control&category=integration)

1. **Install** from the **Marketplace** (**Settings → Marketplace**, Home
   Assistant 2026.11 or newer): search for **Smart Heating Control** and
   install it, or open it with the button above; restart Home Assistant if it
   asks. Before 2026.11 the same is done in HACS, followed by a restart.
   Without either, copy `custom_components/advanced_climate` into
   `config/custom_components` and restart.
2. **Add the house**: **Settings → Devices & services → Add integration →
   Smart Heating Control**, or this button:

   [![Open your Home Assistant and add Smart Heating Control](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=advanced_climate)

   Pick the people, the thermostat that heats the house, and you are done
   for a house with one thermostat.
3. **Add rooms** (optional) with their own valves or thermostats, from the
   integration page, and put the card on a dashboard.

Requires Home Assistant **2026.6.0** or newer.

<a href="https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/configurator.png?v=20261222" alt="The configurator: every choice explained, with what it changes and an example" width="420" align="right"></a>

**Not sure what to pick?** The [interactive configurator](https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html)
starts with what heats your home and fills in the matching answers, then
walks through every form, in English or Romanian, explains each choice with
what it changes and an example, and ends with a summary of what to set and
the problems it found (such as one device in two roles).
Download the file and open it in a browser.

<br clear="right">

## Documentation

| Document | What it covers |
|---|---|
| [Guide](docs/guide/README.md) | Step by step, in plain words: every setting, every kind of heating, examples |
| [Tested devices](docs/tested-with.md) | The heating devices tested with SHC |
| [How the integration learns](docs/learning.md) | The room model, with worked examples and simulations |
| [Reference](docs/reference.md) | Every rule, sensor, attribute, service and card option, in technical detail |
| [Specification](docs/SPEC.md) | The full specification |
| [Changelog](CHANGELOG.md) | What changed, version by version |

## Questions and ideas

- A question about the setup: in the [Q&A discussions](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/q-a).
- An idea or a feature request: in the [Ideas discussions](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/ideas), where others can vote. How requests are decided: [CONTRIBUTING](CONTRIBUTING.md).
- A bug: an [issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/new/choose).
- New versions: in the [Announcements](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/announcements).

## Translations

The integration and the card: English (also British English, with holiday for vacation), Romanian, German, Dutch, French, Italian, Spanish, Swedish, Danish, Russian, Hungarian, Czech, Polish and Ukrainian. The documentation: English and Romanian.

The German, Dutch, French, Italian, Spanish, Swedish, Danish, Russian, Hungarian, Czech, Polish and Ukrainian texts are new: if you speak one of them, help make them sound right in [this issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/12).

## Support

If Smart Heating Control is useful to you, you can buy me a coffee on
[Ko-fi](https://ko-fi.com/sandreialexandru). Thank you!

## License

MIT
