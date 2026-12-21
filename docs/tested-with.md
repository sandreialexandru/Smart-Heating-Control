# Smart Heating Control – tested devices

*[Română](tested-with.ro.md) · [README](../README.md) · [Guide](guide/README.md)*

Any thermostat or TRV that Home Assistant shows as a `climate` entity can be
used with Smart Heating Control, whatever the brand. These heating devices
have been tested with it.

## TRVs

| Device | Connected through | Notes |
| --- | --- | --- |
| Sonoff TRVZB | Zigbee2MQTT | Commanded by temperature, with *Offset* or *External temperature input* calibration from a room sensor (*External temperature input* needs `temperature_sensor_select` set to external in Zigbee2MQTT) |
| Sonoff TRV Gen2 (TRV-ZBT) | Zigbee2MQTT | Commanded by temperature |
| Aqara W600 | Zigbee2MQTT, ZHA | Commanded by temperature or on / off; supports *External temperature input* |
| Bosch Smart Home radiator thermostat (RBSH-TRV0-ZB-EU) | ZHA | Commanded by temperature, also several in one room |
| IKEA Liljebagge | Matter | Commanded by temperature, with *Offset* calibration. Its current firmware always reports *heating*: the heating itself is not affected, but the room shows as heating and its heating speed is not learned |
| Moes TS0601 (`_TZE204_rtrmfadk`) | ZHA | Commanded by temperature, with *Offset* calibration, limited to ±6 °C by the TRV. With *Heat by the room sensor*, when the TRV reads much warmer than the room sensor, raise the house *Maximum temperature* (the TRV accepts up to 35 °C), or it closes its valve too early |
| Tuya TRV602Z | Zigbee2MQTT | Commanded by temperature. The mode can't be changed from Home Assistant, so it stays in *auto*; don't use its `on` preset (valve 100 %). The room's *Lock* keeps SHC's value if the TRV's own schedule changes it |
| EARU TRV06, AVATTO ME167, AVATTO TRV26 | Zigbee2MQTT | Commanded by temperature |
| Danfoss Living Connect | Danfoss Link CC | Commanded by temperature |

## Thermostats

| Device | Used as |
| --- | --- |
| Generic Thermostat (Home Assistant) | Heating of the whole house, or of a room |
| Hive thermostat | Heat source that starts the boiler |
| Google Nest thermostat | Heat source that starts the boiler, with its idle temperature as a floor for the rooms without TRVs |
| Drayton Wiser thermostat | Heat source that starts the boiler |
| tado X thermostat | A room commanded by temperature, with the room sensor in another room |
| Aqara W500 | Heat source, through its dry contact to the boiler |

## Other heating devices

| Device | Used as |
| --- | --- |
| Homematic IP underfloor heating (FALMOT-C12) | Each heating group as a room, through its `climate` entity |
| Heatmiser infrared floor heating | A room commanded by temperature, best in a room of its own |
| Pilot wire radiators (Atlantic) | Rooms commanded by temperature: an ESPHome thermostat on a Shelly 2.5 with a dual diode picks *Comfort*, *Eco*, *Away* or *Off* on the pilot wire; any pilot wire radiator works this way |

## Not tested yet

Danfoss Ally, Eurotronic Spirit, Homematic IP radiator thermostat, Netatmo,
Shelly TRV, Popp, Aqara E1, tado X radiator thermostat, ecobee, Honeywell
evohome.

## Contact

Questions about a device, or a device you'd like to see here:
[ha.smartheatingcontrol@gmail.com](mailto:ha.smartheatingcontrol@gmail.com)
