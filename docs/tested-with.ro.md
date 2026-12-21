# Smart Heating Control – dispozitive testate

*[English](tested-with.md) · [README](../README.ro.md) · [Ghid](guide/README.ro.md)*

Orice termostat sau TRV pe care Home Assistant îl arată ca entitate `climate`
poate fi folosit cu Smart Heating Control, indiferent de marcă. Aceste
dispozitive de încălzire au fost testate cu integrarea.

## TRV-uri

| Dispozitiv | Legat prin | Note |
| --- | --- | --- |
| Sonoff TRVZB | Zigbee2MQTT | Comandat prin temperatură, cu calibrare *Offset* sau *External temperature input* după un senzor de cameră (*External temperature input* cere `temperature_sensor_select` pus pe extern în Zigbee2MQTT) |
| Sonoff TRV Gen2 (TRV-ZBT) | Zigbee2MQTT | Comandat prin temperatură |
| Aqara W600 | Zigbee2MQTT, ZHA | Comandat prin temperatură sau pornit / oprit; acceptă *External temperature input* |
| Termostat de calorifer Bosch Smart Home (RBSH-TRV0-ZB-EU) | ZHA | Comandat prin temperatură, și mai multe în aceeași cameră |
| IKEA Liljebagge | Matter | Comandat prin temperatură, cu calibrare *Offset*. Firmware-ul actual raportează mereu *heating*: încălzirea nu e afectată, dar camera apare ca încălzind, iar viteza ei de încălzire nu se învață |
| Moes TS0601 (`_TZE204_rtrmfadk`) | ZHA | Comandat prin temperatură, cu calibrare *Offset*, limitată de TRV la ±6 °C. Cu *Heat by the room sensor*, când TRV-ul citește mult mai cald decât senzorul camerei, se ridică *Temperatura maximă* a casei (TRV-ul acceptă până la 35 °C), altfel își închide robinetul prea devreme |
| Tuya TRV602Z | Zigbee2MQTT | Comandat prin temperatură. Modul nu se poate schimba din Home Assistant, așa că rămâne pe *auto*; presetul `on` nu se folosește (valva 100 %). *Lock*-ul camerei păstrează valoarea SHC dacă programul propriu al TRV-ului o schimbă |
| EARU TRV06, AVATTO ME167, AVATTO TRV26 | Zigbee2MQTT | Comandate prin temperatură |
| Danfoss Living Connect | Danfoss Link CC | Comandat prin temperatură |

## Termostate

| Dispozitiv | Folosit ca |
| --- | --- |
| Generic Thermostat (Home Assistant) | Încălzirea întregii case sau a unei camere |
| Termostat Hive | Sursă de căldură care pornește centrala |
| Termostat Google Nest | Sursă de căldură care pornește centrala, cu temperatura de repaus ca minim pentru camerele fără TRV |
| Termostat Drayton Wiser | Sursă de căldură care pornește centrala |
| Termostat tado X | O cameră comandată prin temperatură, cu senzorul în altă cameră |
| Aqara W500 | Sursă de căldură, prin contactul uscat către centrală |

## Alte dispozitive de încălzire

| Dispozitiv | Folosit ca |
| --- | --- |
| Încălzire în pardoseală Homematic IP (FALMOT-C12) | Fiecare grup de încălzire ca o cameră, prin entitatea lui `climate` |
| Încălzire în pardoseală cu infraroșu Heatmiser | O cameră comandată prin temperatură, cel mai bine într-o cameră separată |
| Calorifere cu fir pilot (Atlantic) | Camere comandate prin temperatură: un termostat ESPHome pe un Shelly 2.5 cu diodă dublă alege *Comfort*, *Eco*, *Away* sau *Off* pe firul pilot; merge așa cu orice calorifer cu fir pilot |

## Încă netestate

Danfoss Ally, Eurotronic Spirit, termostatul de calorifer Homematic IP,
Netatmo, Shelly TRV, Popp, Aqara E1, termostatul de calorifer tado X, ecobee,
Honeywell evohome.

## Contact

Întrebări despre un dispozitiv sau un dispozitiv care ar trebui să apară aici:
[ha.smartheatingcontrol@gmail.com](mailto:ha.smartheatingcontrol@gmail.com)
