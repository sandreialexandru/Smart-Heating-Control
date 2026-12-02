---
title: SHC – Smart Heating Control for Home Assistant
description: >-
  Room-by-room heating schedules for Home Assistant that follow presence,
  windows and weather. TRVs, Generic Thermostat, relays and boiler control.
---

# SHC – Smart Heating Control

**Smart Heating Control (SHC)** is a custom integration for
[Home Assistant](https://www.home-assistant.io/), installed with HACS, that
runs the heating of a whole house room by room. You set a schedule for every
room, and SHC adjusts it on its own:

- **presence**: home, nearby or far away, with preheating on the way back;
- **windows**: from window sensors, or from a sudden drop of the temperature;
- **weather**: no heating when it is warm outside, a heating season, the
  forecast;
- **manual changes**: a thermostat turned by hand is respected for a while,
  then the schedule takes over again;
- **optimal start and stop**: every room learns how fast it heats and cools,
  so it is warm when the schedule says, not an hour later;
- **the heat source**: the boiler or the heat pump starts from the heat demand
  of the rooms, with circuits, minimum on and off times and safety limits.

It works with the thermostats you already have: TRVs (Zigbee, Tuya, Danfoss,
Sonoff…), Generic Thermostat and plain relays with a room temperature sensor.
Every room says what it decided and why, in a card and a panel included with
the integration, in ten languages.

## Start here

- [The complete guide](guide/README.md): every setting, with examples
  ([română](guide/README.ro.md))
- [The interactive configurator](configurator.html): set up step by step, with
  an explanation for every choice
- [How the rooms learn](learning.md): the thermal model behind optimal start and
  stop
- [Devices it was tested with](tested-with.md)
- [Install with HACS and the source code on GitHub](https://github.com/sandreialexandru/Smart-Heating-Control)
