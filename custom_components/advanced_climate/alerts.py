"""Alert texts, categories and delivery rules for the notifications.

The card shows the alerts in its own language from their code and values; the
notifications use the same texts here, in the language of Home Assistant.
"""

from __future__ import annotations

import re
from datetime import datetime, time
from typing import Any, Final

# How much an alert matters: important ones are sent at once (also in the quiet
# hours), warnings are held until the quiet hours end, information too.
CATEGORY_CRITICAL = "critical"
CATEGORY_WARNING = "warning"
CATEGORY_INFO = "info"

CATEGORIES: dict[str, str] = {
    # No heating at all, or a room that cannot heat.
    "source_unavailable": CATEGORY_CRITICAL,
    "circuit_unavailable": CATEGORY_CRITICAL,
    "device_unavailable": CATEGORY_CRITICAL,
    # The other heat source heats meanwhile.
    "source_unavailable_other": CATEGORY_WARNING,
    # Something to look at.
    "sensor_unavailable": CATEGORY_WARNING,
    "sensor_silent": CATEGORY_WARNING,
    "no_effect": CATEGORY_WARNING,
    "outdoor_unavailable": CATEGORY_WARNING,
    "window_long": CATEGORY_WARNING,
    "battery_low": CATEGORY_WARNING,
    "not_accepted": CATEGORY_WARNING,
    "not_turned_on": CATEGORY_WARNING,
    "not_turned_off": CATEGORY_WARNING,
    "room_difference": CATEGORY_WARNING,
    "device_limit_max": CATEGORY_WARNING,
    "device_limit_min": CATEGORY_WARNING,
    "device_range_min": CATEGORY_WARNING,
    "source_by_mode": CATEGORY_WARNING,
    "commands_paused": CATEGORY_WARNING,
    "calibration_limit": CATEGORY_WARNING,
    "room_errors": CATEGORY_WARNING,
    "source_errors": CATEGORY_WARNING,
    "preset_missing": CATEGORY_WARNING,
    "schedule_invalid": CATEGORY_WARNING,
    "schedule_gap": CATEGORY_WARNING,
    "weather_without_source": CATEGORY_WARNING,
    "boiler_min_rooms": CATEGORY_WARNING,
    "frost_protection": CATEGORY_WARNING,
    "pause_long": CATEGORY_WARNING,
    "mold_risk": CATEGORY_WARNING,
    # What the house did by itself.
    "auto_vacation_on": CATEGORY_INFO,
    "auto_vacation_off": CATEGORY_INFO,
    "season_on": CATEGORY_INFO,
    "season_off": CATEGORY_INFO,
    "weather_off": CATEGORY_INFO,
    "weather_off_forecast": CATEGORY_INFO,
    "weather_on": CATEGORY_INFO,
    "weather_on_forecast": CATEGORY_INFO,
    "guest_ended": CATEGORY_INFO,
    "vacation_started": CATEGORY_INFO,
    "vacation_preheat": CATEGORY_INFO,
}

# Alerts whose end is worth telling (a device back, a window closed); the others
# end because a setting changed, and no one waits for that.
RESOLVABLE = {
    "source_unavailable",
    "source_unavailable_other",
    "circuit_unavailable",
    "device_unavailable",
    "sensor_unavailable",
    "sensor_silent",
    "no_effect",
    "outdoor_unavailable",
    "window_long",
    "battery_low",
    "not_accepted",
    "not_turned_on",
    "not_turned_off",
    "frost_protection",
    "mold_risk",
    "calibration_limit",
    "room_errors",
    "source_errors",
}

TEXTS: dict[str, dict[str, str]] = {
    "en": {
        "source_unavailable": "The heat source {entity} has been unavailable for more than {minutes} min: no heating, not even frost protection.",
        "source_unavailable_other": "The heat source {entity} has been unavailable for more than {minutes} min: {other} heats meanwhile.",
        "circuit_unavailable": "The circuit relay {entity} has been unavailable for more than {minutes} min: the rooms of its circuit get no heat. Repair the relay or change the circuits of the house.",
        "room_difference": "Some rooms stay cold while others are warm: {rooms}.",
        "preset_missing": "The level {level} is not available on {entity} and its temperature is unknown.",
        "not_accepted": "{entities} did not accept {target}.",
        "not_turned_on": "{entities} did not turn on.",
        "not_turned_off": "{entities} did not turn off.",
        "window_long": "A window has been open for more than {minutes} min.",
        "device_unavailable": "{entity} has been unavailable for more than {minutes} min.",
        "sensor_unavailable_device": "The temperature sensors are unavailable; the device sensor is used.",
        "sensor_unavailable_eco": "The temperature sensors are unavailable; eco is used.",
        "sensor_silent": "{entity} has sent no temperature for more than {hours} h; the room is controlled by an old value. Check its battery and its signal.",
        "sensor_silent_left_out": "{entity} has sent no temperature for more than {hours} h; it is left out until it reports again. Check its battery and its signal.",
        "no_effect": "Heating for {hours} h, but the temperature rose by only {rise}° (about {expected}° expected). Check the valve, the heat source and the windows.",
        "schedule_invalid": "The schedule is invalid ({error}); the default schedule is used.",
        "schedule_gap": "No active schedule profile: {days}; the room keeps its frost protection on those days.",
        "battery_low": "Low battery on {device} ({level}%).",
        "device_limit_max": "{entity} accepts at most {value}: raise its Max temperature on the device if the room needs more.",
        "device_limit_min": "{entity} accepts at least {value}: lower its Min temperature on the device for a lower frost protection.",
        "device_range_min": "{entity} accepts at least {value}, so the room is held at {value} instead of {target}: lower the minimum on the device (or in its app) if you want it lower.",
        "source_by_mode": "The heat source {entity} cannot be started by its temperature (its range is {range}): it is started and stopped by its mode.",
        "commands_paused": "{device} got {count} commands in {window} min, something keeps changing it back: commands paused for {pause} min to save its battery. Check its own schedule or automations.",
        "calibration_limit": "{entity}: the temperature offset sits at its limit ({value}°) and the TRV still measures differently from the room sensor. Check where the TRV and the room sensor are placed.",
        "room_errors": "The control of the room failed {count} times in a row; see the Home Assistant log.",
        "source_errors": "The control of the heat source failed {count} times in a row; see the Home Assistant log.",
        "weather_without_source": "On but not working without an outdoor temperature sensor or a weather entity: {features}.",
        "boiler_min_rooms": "Rooms needed to start the heat source is {needed}, but the house has {rooms} rooms that can start it: the heat source starts only for frost protection.",
        "outdoor_unavailable": "No outdoor temperature from {entities} for more than {minutes} min: the cutoff, the automatic season, the compensation and the optimal stop cannot use it.",
        "auto_vacation_on": "Everyone has been away for a long time: the automatic vacation started.",
        "auto_vacation_off": "The automatic vacation ended.",
        "frost_protection": "The room is {current}°, below the frost protection temperature ({frost}°): the heating cannot keep it.",
        "mold_risk": "Mold risk: the coldest wall reached about {surface}% humidity (room {humidity}%). Airing the room and keeping it warmer lower the risk.",
        "pause_long": "The heating has been paused for more than {hours} h: only frost protection works.",
        "season_on": "The heating season started.",
        "season_off": "The heating season ended: no heating until it starts again.",
        "weather_off": "Heating off: it is warm outside (average {temp} over the last {hours} h).",
        "weather_off_forecast": "Heating off: the forecast says it will be warm (mean {temp} over the next {hours} h).",
        "weather_on": "Heating on again: it is getting cold outside (average {temp} over the last {hours} h).",
        "weather_on_forecast": "Heating on again: the forecast says it will get cold (mean {temp} over the next {hours} h).",
        "guest_ended": "Guest mode ended by itself: the house follows the people again.",
        "vacation_started": "The vacation started: every room is set to away.",
        "vacation_preheat": "The vacation ends soon: the house is warmed up for your return.",
        # Resolved.
        "resolved_source_unavailable": "The heat source {entity} works again.",
        "resolved_source_unavailable_other": "The heat source {entity} works again.",
        "resolved_circuit_unavailable": "The circuit relay {entity} works again.",
        "resolved_device_unavailable": "{entity} is available again.",
        "resolved_sensor_unavailable": "The temperature sensors work again.",
        "resolved_sensor_silent": "{entity} sends the temperature again.",
        "resolved_calibration_limit": "{entity}: the temperature offset is within its range again.",
        "resolved_room_errors": "The control of the room works again.",
        "resolved_source_errors": "The control of the heat source works again.",
        "resolved_no_effect": "The room warms up again.",
        "resolved_outdoor_unavailable": "The outdoor temperature is available again.",
        "resolved_window_long": "The window is closed again.",
        "resolved_battery_low": "The battery of {device} is fine again.",
        "resolved_not_accepted": "{entities} follow the target again.",
        "resolved_not_turned_on": "{entities} follow the commands again.",
        "resolved_not_turned_off": "{entities} follow the commands again.",
        "resolved_frost_protection": "The room is back at the frost protection temperature.",
        "resolved_mold_risk": "The mold risk is over: the walls are dry enough again.",
        # Values.
        "wf_cutoff": "turn heating off when warm",
        "wf_season_auto": "automatic season",
        "wf_compensation": "outdoor compensation",
        "wf_window_ignore": "ignore windows above",
        "wf_forecast": "use the forecast (needs a weather entity and the cutoff)",
    },
    "ro": {
        "source_unavailable": "Sursa de căldură {entity} e indisponibilă de peste {minutes} min: nu se încălzește, nici pentru antiîngheț.",
        "source_unavailable_other": "Sursa de căldură {entity} e indisponibilă de peste {minutes} min: între timp încălzește {other}.",
        "circuit_unavailable": "Releul de circuit {entity} e indisponibil de peste {minutes} min: camerele circuitului lui nu primesc căldură. Trebuie reparat releul sau schimbate circuitele casei.",
        "room_difference": "Unele camere rămân reci, altele sunt calde: {rooms}.",
        "preset_missing": "Nivelul {level} nu există pe {entity} și temperatura lui e necunoscută.",
        "not_accepted": "{entities} nu a acceptat {target}.",
        "not_turned_on": "{entities} nu a pornit.",
        "not_turned_off": "{entities} nu s-a oprit.",
        "window_long": "O fereastră e deschisă de peste {minutes} min.",
        "device_unavailable": "{entity} e indisponibil de peste {minutes} min.",
        "sensor_unavailable_device": "Senzorii de temperatură sunt indisponibili; se folosește senzorul dispozitivului.",
        "sensor_unavailable_eco": "Senzorii de temperatură sunt indisponibili; se folosește eco.",
        "sensor_silent": "{entity} nu a mai trimis temperatura de peste {hours} h; camera e controlată după o valoare veche. Verifică bateria și semnalul.",
        "sensor_silent_left_out": "{entity} nu a mai trimis temperatura de peste {hours} h; e lăsat deoparte până trimite din nou. Verifică bateria și semnalul.",
        "no_effect": "Încălzește de {hours} h, dar temperatura a crescut doar cu {rise}° (așteptat aproximativ {expected}°). Verifică ventilul, sursa de căldură și ferestrele.",
        "schedule_invalid": "Programul e invalid ({error}); se folosește programul implicit.",
        "schedule_gap": "Fără profil activ în program: {days}; în acele zile camera rămâne pe antiîngheț.",
        "battery_low": "Baterie descărcată la {device} ({level}%).",
        "device_limit_max": "{entity} acceptă cel mult {value}: ridică Max temperature pe dispozitiv dacă e nevoie de mai mult.",
        "device_limit_min": "{entity} acceptă cel puțin {value}: coboară Min temperature pe dispozitiv pentru un antiîngheț mai jos.",
        "device_range_min": "{entity} acceptă cel puțin {value}, așa că camera e ținută la {value} în loc de {target}: coboară minimul pe aparat (sau în aplicația lui) dacă o vrei mai jos.",
        "source_by_mode": "Sursa de căldură {entity} nu poate fi pornită după temperatură (intervalul ei e {range}): e pornită și oprită prin mod.",
        "commands_paused": "{device} a primit {count} comenzi în {window} min, ceva îl tot schimbă înapoi: comenzile sunt oprite {pause} min, ca să-i cruțe bateria. Verifică programul lui propriu sau automatizările.",
        "calibration_limit": "{entity}: offsetul de temperatură stă la limita lui ({value}°) și TRV-ul tot măsoară altfel decât senzorul camerei. Verifică unde sunt așezate TRV-ul și senzorul camerei.",
        "room_errors": "Controlul camerei a dat eroare de {count} ori la rând; vezi jurnalul Home Assistant.",
        "source_errors": "Controlul sursei de căldură a dat eroare de {count} ori la rând; vezi jurnalul Home Assistant.",
        "weather_without_source": "Pornite, dar nu funcționează fără senzor de temperatură exterioară sau entitate meteo: {features}.",
        "boiler_min_rooms": "Camere necesare pentru pornirea sursei de căldură: {needed}, dar casa are {rooms} camere care o pot porni: sursa de căldură pornește doar pentru antiîngheț.",
        "outdoor_unavailable": "Nicio temperatură de afară de la {entities} de peste {minutes} min: oprirea când e cald, sezonul automat, compensarea și oprirea anticipată nu o pot folosi.",
        "auto_vacation_on": "Toată lumea e plecată de mult: a pornit vacanța automată.",
        "auto_vacation_off": "Vacanța automată s-a încheiat.",
        "frost_protection": "Camera are {current}°, sub temperatura de antiîngheț ({frost}°): încălzirea nu o poate menține.",
        "mold_risk": "Risc de mucegai: umiditatea la peretele cel mai rece a ajuns la aproximativ {surface}% (camera {humidity}%). Aerisirea și o cameră mai caldă scad riscul.",
        "pause_long": "Încălzirea e în pauză de peste {hours} h: funcționează doar antiînghețul.",
        "season_on": "A început sezonul de încălzire.",
        "season_off": "S-a încheiat sezonul de încălzire: nu se mai încălzește până nu reîncepe.",
        "weather_off": "Încălzirea oprită: e cald afară (media {temp} în ultimele {hours} h).",
        "weather_off_forecast": "Încălzirea oprită: prognoza spune că va fi cald (media {temp} în următoarele {hours} h).",
        "weather_on": "Încălzirea pornește din nou: se face frig afară (media {temp} în ultimele {hours} h).",
        "weather_on_forecast": "Încălzirea pornește din nou: prognoza spune că se face frig (media {temp} în următoarele {hours} h).",
        "guest_ended": "Modul oaspeți s-a oprit singur: casa urmează din nou persoanele.",
        "vacation_started": "A început vacanța: toate camerele sunt pe away.",
        "vacation_preheat": "Vacanța se termină curând: casa se încălzește pentru întoarcerea voastră.",
        "resolved_source_unavailable": "Sursa de căldură {entity} funcționează din nou.",
        "resolved_source_unavailable_other": "Sursa de căldură {entity} funcționează din nou.",
        "resolved_circuit_unavailable": "Releul de circuit {entity} funcționează din nou.",
        "resolved_device_unavailable": "{entity} e din nou disponibil.",
        "resolved_sensor_unavailable": "Senzorii de temperatură funcționează din nou.",
        "resolved_sensor_silent": "{entity} trimite din nou temperatura.",
        "resolved_calibration_limit": "{entity}: offsetul de temperatură e din nou în limitele lui.",
        "resolved_room_errors": "Controlul camerei funcționează din nou.",
        "resolved_source_errors": "Controlul sursei de căldură funcționează din nou.",
        "resolved_no_effect": "Camera se încălzește din nou.",
        "resolved_outdoor_unavailable": "Temperatura de afară e din nou disponibilă.",
        "resolved_window_long": "Fereastra e închisă din nou.",
        "resolved_battery_low": "Bateria de la {device} e din nou în regulă.",
        "resolved_not_accepted": "{entities} urmează din nou ținta.",
        "resolved_not_turned_on": "{entities} urmează din nou comenzile.",
        "resolved_not_turned_off": "{entities} urmează din nou comenzile.",
        "resolved_frost_protection": "Camera a revenit la temperatura de antiîngheț.",
        "resolved_mold_risk": "Riscul de mucegai a trecut: pereții sunt din nou destul de uscați.",
        "wf_cutoff": "oprirea când e cald",
        "wf_season_auto": "sezonul automat",
        "wf_compensation": "compensarea exterioară",
        "wf_window_ignore": "ignorarea ferestrelor peste",
        "wf_forecast": "prognoza (cere o entitate meteo și oprirea când e cald)",
    },
    "de": {
        "source_unavailable": "Die Wärmequelle {entity} ist seit mehr als {minutes} min nicht verfügbar: keine Heizung, nicht einmal Frostschutz.",
        "source_unavailable_other": "Die Wärmequelle {entity} ist seit mehr als {minutes} min nicht verfügbar: In der Zwischenzeit heizt {other}.",
        "circuit_unavailable": "Das Kreisrelais {entity} ist seit mehr als {minutes} min nicht verfügbar: Die Räume seines Kreises bekommen keine Wärme. Repariere das Relais oder ändere die Kreise des Hauses.",
        "room_difference": "Einige Räume bleiben kalt, während andere warm sind: {rooms}.",
        "preset_missing": "Die Stufe {level} gibt es auf {entity} nicht, und ihre Temperatur ist unbekannt.",
        "not_accepted": "{entities} hat {target} nicht übernommen.",
        "not_turned_on": "{entities} hat sich nicht eingeschaltet.",
        "not_turned_off": "{entities} hat sich nicht ausgeschaltet.",
        "window_long": "Ein Fenster ist seit mehr als {minutes} min offen.",
        "device_unavailable": "{entity} ist seit mehr als {minutes} min nicht verfügbar.",
        "sensor_unavailable_device": "Die Temperatursensoren sind nicht verfügbar; der Sensor des Geräts wird genutzt.",
        "sensor_unavailable_eco": "Die Temperatursensoren sind nicht verfügbar; eco wird genutzt.",
        "sensor_silent": "{entity} hat seit mehr als {hours} h keine Temperatur gesendet; der Raum wird nach einem alten Wert geregelt. Prüfe Batterie und Empfang.",
        "sensor_silent_left_out": "{entity} hat seit mehr als {hours} h keine Temperatur gesendet; er bleibt außen vor, bis er wieder meldet. Prüfe Batterie und Empfang.",
        "no_effect": "Seit {hours} h wird geheizt, aber die Temperatur ist nur um {rise}° gestiegen (erwartet etwa {expected}°). Prüfe das Ventil, die Wärmequelle und die Fenster.",
        "schedule_invalid": "Der Zeitplan ist ungültig ({error}); der Standard-Zeitplan wird genutzt.",
        "schedule_gap": "Kein aktives Zeitplan-Profil: {days}; der Raum bleibt an diesen Tagen auf Frostschutz.",
        "battery_low": "Batterie schwach bei {device} ({level} %).",
        "device_limit_max": "{entity} nimmt höchstens {value} an: Erhöhe am Gerät seine Max-Temperatur, wenn der Raum mehr braucht.",
        "device_limit_min": "{entity} nimmt mindestens {value} an: Senke am Gerät seine Min-Temperatur für einen niedrigeren Frostschutz.",
        "device_range_min": "{entity} nimmt mindestens {value} an, daher wird der Raum auf {value} statt {target} gehalten: Senke das Minimum am Gerät (oder in seiner App), wenn du es niedriger willst.",
        "source_by_mode": "Die Wärmequelle {entity} lässt sich nicht über ihre Temperatur starten (ihr Bereich ist {range}): Sie wird über ihren Modus ein- und ausgeschaltet.",
        "commands_paused": "{device} hat {count} Befehle in {window} min bekommen, etwas stellt es immer wieder zurück: Befehle pausieren {pause} min, um seine Batterie zu schonen. Prüfe seinen eigenen Zeitplan oder Automatisierungen.",
        "calibration_limit": "{entity}: Der Temperatur-Offset steht an seiner Grenze ({value}°) und das Thermostat misst immer noch anders als der Raumsensor. Prüfe, wo Thermostat und Raumsensor angebracht sind.",
        "room_errors": "Die Regelung des Raums ist {count}-mal hintereinander fehlgeschlagen; siehe das Home-Assistant-Protokoll.",
        "source_errors": "Die Regelung der Wärmequelle ist {count}-mal hintereinander fehlgeschlagen; siehe das Home-Assistant-Protokoll.",
        "weather_without_source": "Eingeschaltet, aber ohne Außentemperatursensor oder Wetter-Entität wirkungslos: {features}.",
        "boiler_min_rooms": "Zum Starten der Wärmequelle sind {needed} Räume nötig, aber das Haus hat nur {rooms} Räume, die sie starten können: Die Wärmequelle startet nur für den Frostschutz.",
        "outdoor_unavailable": "Seit mehr als {minutes} min keine Außentemperatur von {entities}: Abschaltung, automatische Heizperiode, Kompensation und optimaler Stopp können sie nicht nutzen.",
        "auto_vacation_on": "Alle sind schon lange weg: Der automatische Urlaub hat begonnen.",
        "auto_vacation_off": "Der automatische Urlaub ist zu Ende.",
        "frost_protection": "Der Raum hat {current}°, weniger als die Frostschutztemperatur ({frost}°): Die Heizung schafft es nicht, ihn zu halten.",
        "mold_risk": "Schimmelgefahr: An der kältesten Wand wurden etwa {surface} % Feuchtigkeit erreicht (Raum {humidity} %). Lüften und etwas wärmer heizen senken das Risiko.",
        "pause_long": "Die Heizung ist seit mehr als {hours} h pausiert: Nur der Frostschutz arbeitet.",
        "season_on": "Die Heizperiode hat begonnen.",
        "season_off": "Die Heizperiode ist zu Ende: keine Heizung, bis sie wieder beginnt.",
        "weather_off": "Heizung aus: Draußen ist es warm (Mittel {temp} in den letzten {hours} h).",
        "weather_off_forecast": "Heizung aus: Laut Vorhersage wird es warm (Mittel {temp} in den nächsten {hours} h).",
        "weather_on": "Heizung wieder an: Draußen wird es kalt (Mittel {temp} in den letzten {hours} h).",
        "weather_on_forecast": "Heizung wieder an: Laut Vorhersage wird es kalt (Mittel {temp} in den nächsten {hours} h).",
        "guest_ended": "Der Gastmodus hat sich selbst beendet: Das Haus richtet sich wieder nach den Personen.",
        "vacation_started": "Der Urlaub hat begonnen: Alle Räume sind auf away.",
        "vacation_preheat": "Der Urlaub endet bald: Das Haus wird für eure Rückkehr vorgeheizt.",
        "resolved_source_unavailable": "Die Wärmequelle {entity} funktioniert wieder.",
        "resolved_source_unavailable_other": "Die Wärmequelle {entity} funktioniert wieder.",
        "resolved_circuit_unavailable": "Das Kreisrelais {entity} funktioniert wieder.",
        "resolved_device_unavailable": "{entity} ist wieder verfügbar.",
        "resolved_sensor_unavailable": "Die Temperatursensoren funktionieren wieder.",
        "resolved_sensor_silent": "{entity} sendet wieder die Temperatur.",
        "resolved_calibration_limit": "{entity}: Der Temperatur-Offset liegt wieder in seinem Bereich.",
        "resolved_room_errors": "Die Regelung des Raums funktioniert wieder.",
        "resolved_source_errors": "Die Regelung der Wärmequelle funktioniert wieder.",
        "resolved_no_effect": "Der Raum wird wieder warm.",
        "resolved_outdoor_unavailable": "Die Außentemperatur ist wieder verfügbar.",
        "resolved_window_long": "Das Fenster ist wieder zu.",
        "resolved_battery_low": "Die Batterie von {device} ist wieder in Ordnung.",
        "resolved_not_accepted": "{entities} folgt wieder der Zieltemperatur.",
        "resolved_not_turned_on": "{entities} folgt wieder den Befehlen.",
        "resolved_not_turned_off": "{entities} folgt wieder den Befehlen.",
        "resolved_frost_protection": "Der Raum ist wieder auf Frostschutztemperatur.",
        "resolved_mold_risk": "Die Schimmelgefahr ist vorbei: Die Wände sind wieder trocken genug.",
        "wf_cutoff": "Heizung aus, wenn es warm ist",
        "wf_season_auto": "automatische Heizperiode",
        "wf_compensation": "Außenkompensation",
        "wf_window_ignore": "Fenster ignorieren ab",
        "wf_forecast": "Vorhersage nutzen (braucht eine Wetter-Entität und die Abschaltung)",
    },
    "nl": {
        "source_unavailable": "De warmtebron {entity} is al meer dan {minutes} min onbeschikbaar: geen verwarming, zelfs geen vorstbeveiliging.",
        "source_unavailable_other": "De warmtebron {entity} is al meer dan {minutes} min onbeschikbaar: intussen verwarmt {other}.",
        "circuit_unavailable": "Het circuitrelais {entity} is al meer dan {minutes} min onbeschikbaar: de kamers van zijn circuit krijgen geen warmte. Repareer het relais of pas de circuits van het huis aan.",
        "room_difference": "Sommige kamers blijven koud terwijl andere warm zijn: {rooms}.",
        "preset_missing": "Het niveau {level} bestaat niet op {entity} en de temperatuur ervan is onbekend.",
        "not_accepted": "{entities} heeft {target} niet overgenomen.",
        "not_turned_on": "{entities} is niet aangegaan.",
        "not_turned_off": "{entities} is niet uitgegaan.",
        "window_long": "Er staat al meer dan {minutes} min een raam open.",
        "device_unavailable": "{entity} is al meer dan {minutes} min onbeschikbaar.",
        "sensor_unavailable_device": "De temperatuursensoren zijn onbeschikbaar; de sensor van het apparaat wordt gebruikt.",
        "sensor_unavailable_eco": "De temperatuursensoren zijn onbeschikbaar; eco wordt gebruikt.",
        "sensor_silent": "{entity} heeft al meer dan {hours} u geen temperatuur gestuurd; de kamer wordt op een oude waarde geregeld. Controleer de batterij en het signaal.",
        "sensor_silent_left_out": "{entity} heeft al meer dan {hours} u geen temperatuur gestuurd; hij wordt genegeerd tot hij weer meldt. Controleer de batterij en het signaal.",
        "no_effect": "Al {hours} u aan het verwarmen, maar de temperatuur steeg maar {rise}° (ongeveer {expected}° verwacht). Controleer de kraan, de warmtebron en de ramen.",
        "schedule_invalid": "Het schema is ongeldig ({error}); het standaardschema wordt gebruikt.",
        "schedule_gap": "Geen actief schemaprofiel: {days}; de kamer blijft op die dagen op vorstbeveiliging.",
        "battery_low": "Batterij bijna leeg bij {device} ({level}%).",
        "device_limit_max": "{entity} accepteert hoogstens {value}: verhoog de maximumtemperatuur op het apparaat als de kamer meer nodig heeft.",
        "device_limit_min": "{entity} accepteert minstens {value}: verlaag de minimumtemperatuur op het apparaat voor een lagere vorstbeveiliging.",
        "device_range_min": "{entity} accepteert minstens {value}, dus de kamer wordt op {value} gehouden in plaats van {target}: verlaag het minimum op het apparaat (of in de app) als je het lager wilt.",
        "source_by_mode": "De warmtebron {entity} kan niet via haar temperatuur worden gestart (haar bereik is {range}): ze wordt via haar modus aan- en uitgezet.",
        "commands_paused": "{device} kreeg {count} opdrachten in {window} min, iets zet het steeds terug: opdrachten gepauzeerd voor {pause} min om de batterij te sparen. Controleer het eigen schema of de automatiseringen.",
        "calibration_limit": "{entity}: de temperatuurcorrectie staat op haar grens ({value}°) en de radiatorkraan meet nog steeds anders dan de kamersensor. Controleer waar de kraan en de kamersensor zitten.",
        "room_errors": "De regeling van de kamer is {count} keer achter elkaar mislukt; zie het Home Assistant-logboek.",
        "source_errors": "De regeling van de warmtebron is {count} keer achter elkaar mislukt; zie het Home Assistant-logboek.",
        "weather_without_source": "Aan, maar werkt niet zonder buitentemperatuursensor of weerentiteit: {features}.",
        "boiler_min_rooms": "Er zijn {needed} kamers nodig om de warmtebron te starten, maar het huis heeft {rooms} kamers die hem kunnen starten: de warmtebron start alleen voor vorstbeveiliging.",
        "outdoor_unavailable": "Al meer dan {minutes} min geen buitentemperatuur van {entities}: de afschakeling, het automatische seizoen, de compensatie en de optimale stop kunnen hem niet gebruiken.",
        "auto_vacation_on": "Iedereen is al lang weg: de automatische vakantie is begonnen.",
        "auto_vacation_off": "De automatische vakantie is voorbij.",
        "frost_protection": "De kamer is {current}°, onder de vorstbeveiligingstemperatuur ({frost}°): de verwarming kan haar niet op temperatuur houden.",
        "mold_risk": "Schimmelrisico: de koudste muur bereikte ongeveer {surface}% vochtigheid (kamer {humidity}%). Luchten en de kamer iets warmer houden verlagen het risico.",
        "pause_long": "De verwarming staat al meer dan {hours} u op pauze: alleen de vorstbeveiliging werkt.",
        "season_on": "Het stookseizoen is begonnen.",
        "season_off": "Het stookseizoen is voorbij: geen verwarming tot het weer begint.",
        "weather_off": "Verwarming uit: het is warm buiten (gemiddeld {temp} in de laatste {hours} uur).",
        "weather_off_forecast": "Verwarming uit: volgens de voorspelling wordt het warm (gemiddeld {temp} in de komende {hours} uur).",
        "weather_on": "Verwarming weer aan: het wordt koud buiten (gemiddeld {temp} in de laatste {hours} uur).",
        "weather_on_forecast": "Verwarming weer aan: volgens de voorspelling wordt het koud (gemiddeld {temp} in de komende {hours} uur).",
        "guest_ended": "De gastmodus is vanzelf gestopt: het huis volgt weer de personen.",
        "vacation_started": "De vakantie is begonnen: alle kamers staan op away.",
        "vacation_preheat": "De vakantie is bijna voorbij: het huis warmt op voor jullie terugkomst.",
        "resolved_source_unavailable": "De warmtebron {entity} werkt weer.",
        "resolved_source_unavailable_other": "De warmtebron {entity} werkt weer.",
        "resolved_circuit_unavailable": "Het circuitrelais {entity} werkt weer.",
        "resolved_device_unavailable": "{entity} is weer beschikbaar.",
        "resolved_sensor_unavailable": "De temperatuursensoren werken weer.",
        "resolved_sensor_silent": "{entity} stuurt weer de temperatuur.",
        "resolved_calibration_limit": "{entity}: de temperatuurcorrectie valt weer binnen haar bereik.",
        "resolved_room_errors": "De regeling van de kamer werkt weer.",
        "resolved_source_errors": "De regeling van de warmtebron werkt weer.",
        "resolved_no_effect": "De kamer warmt weer op.",
        "resolved_outdoor_unavailable": "De buitentemperatuur is weer beschikbaar.",
        "resolved_window_long": "Het raam is weer dicht.",
        "resolved_battery_low": "De batterij van {device} is weer in orde.",
        "resolved_not_accepted": "{entities} volgt de doeltemperatuur weer.",
        "resolved_not_turned_on": "{entities} volgt de opdrachten weer.",
        "resolved_not_turned_off": "{entities} volgt de opdrachten weer.",
        "resolved_frost_protection": "De kamer is weer op de vorstbeveiligingstemperatuur.",
        "resolved_mold_risk": "Het schimmelrisico is voorbij: de muren zijn weer droog genoeg.",
        "wf_cutoff": "verwarming uit als het warm is",
        "wf_season_auto": "automatisch seizoen",
        "wf_compensation": "buitencompensatie",
        "wf_window_ignore": "ramen negeren boven",
        "wf_forecast": "de voorspelling gebruiken (heeft een weerentiteit en de afschakeling nodig)",
    },
    "fr": {
        "source_unavailable": "La source de chaleur {entity} est indisponible depuis plus de {minutes} min : plus de chauffage, même pas le hors-gel.",
        "source_unavailable_other": "La source de chaleur {entity} est indisponible depuis plus de {minutes} min : {other} chauffe en attendant.",
        "circuit_unavailable": "Le relais de circuit {entity} est indisponible depuis plus de {minutes} min : les pièces de son circuit ne reçoivent pas de chaleur. Réparez le relais ou modifiez les circuits de la maison.",
        "room_difference": "Certaines pièces restent froides alors que d'autres sont chaudes : {rooms}.",
        "preset_missing": "Le niveau {level} n'existe pas sur {entity} et sa température est inconnue.",
        "not_accepted": "{entities} n'a pas accepté {target}.",
        "not_turned_on": "{entities} ne s'est pas allumé.",
        "not_turned_off": "{entities} ne s'est pas éteint.",
        "window_long": "Une fenêtre est ouverte depuis plus de {minutes} min.",
        "device_unavailable": "{entity} est indisponible depuis plus de {minutes} min.",
        "sensor_unavailable_device": "Les capteurs de température sont indisponibles ; le capteur de l'appareil est utilisé.",
        "sensor_unavailable_eco": "Les capteurs de température sont indisponibles ; eco est utilisé.",
        "sensor_silent": "{entity} n'a envoyé aucune température depuis plus de {hours} h ; la pièce est régulée sur une ancienne valeur. Vérifiez sa pile et son signal.",
        "sensor_silent_left_out": "{entity} n'a envoyé aucune température depuis plus de {hours} h ; il est écarté jusqu'à ce qu'il se manifeste. Vérifiez sa pile et son signal.",
        "no_effect": "Chauffe depuis {hours} h, mais la température n'a monté que de {rise}° (environ {expected}° attendus). Vérifiez la vanne, la source de chaleur et les fenêtres.",
        "schedule_invalid": "Le planning est invalide ({error}) ; le planning par défaut est utilisé.",
        "schedule_gap": "Aucun profil de planning actif : {days} ; la pièce reste en hors-gel ces jours-là.",
        "battery_low": "Batterie faible sur {device} ({level} %).",
        "device_limit_max": "{entity} accepte au maximum {value} : augmentez sa température max sur l'appareil si la pièce a besoin de plus.",
        "device_limit_min": "{entity} accepte au minimum {value} : baissez sa température min sur l'appareil pour un hors-gel plus bas.",
        "device_range_min": "{entity} accepte au minimum {value} : la pièce est donc maintenue à {value} au lieu de {target}. Baissez le minimum sur l'appareil (ou dans son application) si vous la voulez plus basse.",
        "source_by_mode": "La source de chaleur {entity} ne peut pas être démarrée par sa température (sa plage est {range}) : elle est démarrée et arrêtée par son mode.",
        "commands_paused": "{device} a reçu {count} commandes en {window} min, quelque chose le remet sans cesse : commandes en pause pendant {pause} min pour ménager sa pile. Vérifiez son propre planning ou les automatisations.",
        "calibration_limit": "{entity} : le décalage de température est à sa limite ({value}°) et la tête thermostatique mesure toujours autrement que le capteur de la pièce. Vérifiez l'emplacement de la tête et du capteur.",
        "room_errors": "La régulation de la pièce a échoué {count} fois de suite ; voir le journal de Home Assistant.",
        "source_errors": "La régulation de la source de chaleur a échoué {count} fois de suite ; voir le journal de Home Assistant.",
        "weather_without_source": "Activé mais sans effet sans capteur de température extérieure ni entité météo : {features}.",
        "boiler_min_rooms": "Il faut {needed} pièces pour démarrer la source de chaleur, mais la maison n'a que {rooms} pièces capables de la démarrer : la source ne démarre que pour le hors-gel.",
        "outdoor_unavailable": "Aucune température extérieure de {entities} depuis plus de {minutes} min : la coupure, la saison automatique, la compensation et l'arrêt optimal ne peuvent pas l'utiliser.",
        "auto_vacation_on": "Tout le monde est absent depuis longtemps : les vacances automatiques ont commencé.",
        "auto_vacation_off": "Les vacances automatiques sont terminées.",
        "frost_protection": "La pièce est à {current}°, sous la température hors-gel ({frost}°) : le chauffage n'arrive pas à la maintenir.",
        "mold_risk": "Risque de moisissure : le mur le plus froid a atteint environ {surface} % d'humidité (pièce {humidity} %). Aérer et garder la pièce un peu plus chaude réduisent le risque.",
        "pause_long": "Le chauffage est en pause depuis plus de {hours} h : seul le hors-gel fonctionne.",
        "season_on": "La saison de chauffe a commencé.",
        "season_off": "La saison de chauffe est terminée : pas de chauffage jusqu'à ce qu'elle reprenne.",
        "weather_off": "Chauffage arrêté : il fait doux dehors (moyenne {temp} sur les {hours} dernières h).",
        "weather_off_forecast": "Chauffage arrêté : les prévisions annoncent du doux (moyenne {temp} sur les {hours} prochaines h).",
        "weather_on": "Chauffage relancé : il fait froid dehors (moyenne {temp} sur les {hours} dernières h).",
        "weather_on_forecast": "Chauffage relancé : les prévisions annoncent du froid (moyenne {temp} sur les {hours} prochaines h).",
        "guest_ended": "Le mode invité s'est arrêté tout seul : la maison suit de nouveau les personnes.",
        "vacation_started": "Les vacances ont commencé : toutes les pièces sont en away.",
        "vacation_preheat": "Les vacances se terminent bientôt : la maison se réchauffe pour votre retour.",
        "resolved_source_unavailable": "La source de chaleur {entity} fonctionne de nouveau.",
        "resolved_source_unavailable_other": "La source de chaleur {entity} fonctionne de nouveau.",
        "resolved_circuit_unavailable": "Le relais de circuit {entity} fonctionne de nouveau.",
        "resolved_device_unavailable": "{entity} est de nouveau disponible.",
        "resolved_sensor_unavailable": "Les capteurs de température fonctionnent de nouveau.",
        "resolved_sensor_silent": "{entity} envoie de nouveau la température.",
        "resolved_calibration_limit": "{entity} : le décalage de température est de nouveau dans sa plage.",
        "resolved_room_errors": "La régulation de la pièce fonctionne de nouveau.",
        "resolved_source_errors": "La régulation de la source de chaleur fonctionne de nouveau.",
        "resolved_no_effect": "La pièce se réchauffe de nouveau.",
        "resolved_outdoor_unavailable": "La température extérieure est de nouveau disponible.",
        "resolved_window_long": "La fenêtre est refermée.",
        "resolved_battery_low": "La batterie de {device} est de nouveau correcte.",
        "resolved_not_accepted": "{entities} suit de nouveau la consigne.",
        "resolved_not_turned_on": "{entities} suit de nouveau les commandes.",
        "resolved_not_turned_off": "{entities} suit de nouveau les commandes.",
        "resolved_frost_protection": "La pièce est revenue à la température hors-gel.",
        "resolved_mold_risk": "Le risque de moisissure est passé : les murs sont de nouveau assez secs.",
        "wf_cutoff": "couper le chauffage quand il fait doux",
        "wf_season_auto": "saison automatique",
        "wf_compensation": "compensation extérieure",
        "wf_window_ignore": "ignorer les fenêtres au-dessus de",
        "wf_forecast": "utiliser les prévisions (nécessite une entité météo et la coupure)",
    },
    "it": {
        "source_unavailable": "La fonte di calore {entity} non è disponibile da più di {minutes} min: niente riscaldamento, nemmeno l'antigelo.",
        "source_unavailable_other": "La fonte di calore {entity} non è disponibile da più di {minutes} min: nel frattempo scalda {other}.",
        "circuit_unavailable": "Il relè di circuito {entity} non è disponibile da più di {minutes} min: le stanze del suo circuito non ricevono calore. Ripara il relè o cambia i circuiti della casa.",
        "room_difference": "Alcune stanze restano fredde mentre altre sono calde: {rooms}.",
        "preset_missing": "Il livello {level} non esiste su {entity} e la sua temperatura è sconosciuta.",
        "not_accepted": "{target} non accettato da {entities}.",
        "not_turned_on": "{entities} non si è acceso.",
        "not_turned_off": "{entities} non si è spento.",
        "window_long": "Una finestra è aperta da più di {minutes} min.",
        "device_unavailable": "{entity} non è disponibile da più di {minutes} min.",
        "sensor_unavailable_device": "I sensori di temperatura non sono disponibili; si usa il sensore del dispositivo.",
        "sensor_unavailable_eco": "I sensori di temperatura non sono disponibili; si usa eco.",
        "sensor_silent": "{entity} non invia una temperatura da più di {hours} h; la stanza è regolata su un valore vecchio. Controlla la batteria e il segnale.",
        "sensor_silent_left_out": "{entity} non invia una temperatura da più di {hours} h; viene escluso finché non torna a inviare. Controlla la batteria e il segnale.",
        "no_effect": "Scalda da {hours} h, ma la temperatura è salita solo di {rise}° (ne erano previsti circa {expected}°). Controlla la valvola, la fonte di calore e le finestre.",
        "schedule_invalid": "Il programma non è valido ({error}); si usa il programma predefinito.",
        "schedule_gap": "Nessun profilo di programma attivo: {days}; in quei giorni la stanza resta in antigelo.",
        "battery_low": "Batteria scarica su {device} ({level}%).",
        "device_limit_max": "{entity} accetta al massimo {value}: alza la sua temperatura massima sul dispositivo se la stanza ha bisogno di più.",
        "device_limit_min": "{entity} accetta almeno {value}: abbassa la sua temperatura minima sul dispositivo per un antigelo più basso.",
        "device_range_min": "{entity} accetta almeno {value}, quindi la stanza resta a {value} invece di {target}: abbassa il minimo sul dispositivo (o nella sua app) se la vuoi più bassa.",
        "source_by_mode": "La fonte di calore {entity} non può essere avviata con la sua temperatura (il suo intervallo è {range}): viene accesa e spenta con la sua modalità.",
        "commands_paused": "{device} ha ricevuto {count} comandi in {window} min, qualcosa lo cambia di continuo: comandi sospesi per {pause} min per risparmiare la batteria. Controlla il suo programma o le automazioni.",
        "calibration_limit": "{entity}: l'offset di temperatura è al suo limite ({value}°) e la valvola misura ancora diversamente dal sensore della stanza. Controlla dove sono posizionati la valvola e il sensore.",
        "room_errors": "Il controllo della stanza è fallito {count} volte di seguito; vedi il registro di Home Assistant.",
        "source_errors": "Il controllo della fonte di calore è fallito {count} volte di seguito; vedi il registro di Home Assistant.",
        "weather_without_source": "Attivo ma inefficace senza un sensore di temperatura esterna o un'entità meteo: {features}.",
        "boiler_min_rooms": "Servono {needed} stanze per accendere la fonte di calore, ma la casa ha solo {rooms} stanze che possono accenderla: la fonte si accende solo per l'antigelo.",
        "outdoor_unavailable": "Nessuna temperatura esterna da {entities} da più di {minutes} min: lo spegnimento, la stagione automatica, la compensazione e lo spegnimento ottimale non possono usarla.",
        "auto_vacation_on": "Sono tutti fuori da molto tempo: è iniziata la vacanza automatica.",
        "auto_vacation_off": "La vacanza automatica è finita.",
        "frost_protection": "La stanza è a {current}°, sotto la temperatura antigelo ({frost}°): il riscaldamento non riesce a mantenerla.",
        "mold_risk": "Rischio muffa: la parete più fredda ha raggiunto circa {surface}% di umidità (stanza {humidity}%). Arieggiare e tenere la stanza un po' più calda riducono il rischio.",
        "pause_long": "Il riscaldamento è in pausa da più di {hours} h: funziona solo l'antigelo.",
        "season_on": "La stagione di riscaldamento è iniziata.",
        "season_off": "La stagione di riscaldamento è finita: niente riscaldamento finché non ricomincia.",
        "weather_off": "Riscaldamento spento: fuori fa caldo (media {temp} nelle ultime {hours} h).",
        "weather_off_forecast": "Riscaldamento spento: le previsioni dicono che farà caldo (media {temp} nelle prossime {hours} h).",
        "weather_on": "Riscaldamento di nuovo acceso: fuori fa freddo (media {temp} nelle ultime {hours} h).",
        "weather_on_forecast": "Riscaldamento di nuovo acceso: le previsioni dicono che farà freddo (media {temp} nelle prossime {hours} h).",
        "guest_ended": "La modalità ospiti si è disattivata da sola: la casa segue di nuovo le persone.",
        "vacation_started": "La vacanza è iniziata: tutte le stanze sono su away.",
        "vacation_preheat": "La vacanza finisce presto: la casa si scalda per il vostro rientro.",
        "resolved_source_unavailable": "La fonte di calore {entity} funziona di nuovo.",
        "resolved_source_unavailable_other": "La fonte di calore {entity} funziona di nuovo.",
        "resolved_circuit_unavailable": "Il relè di circuito {entity} funziona di nuovo.",
        "resolved_device_unavailable": "{entity} è di nuovo disponibile.",
        "resolved_sensor_unavailable": "I sensori di temperatura funzionano di nuovo.",
        "resolved_sensor_silent": "{entity} invia di nuovo la temperatura.",
        "resolved_calibration_limit": "{entity}: l'offset di temperatura è di nuovo nel suo intervallo.",
        "resolved_room_errors": "Il controllo della stanza funziona di nuovo.",
        "resolved_source_errors": "Il controllo della fonte di calore funziona di nuovo.",
        "resolved_no_effect": "La stanza si scalda di nuovo.",
        "resolved_outdoor_unavailable": "La temperatura esterna è di nuovo disponibile.",
        "resolved_window_long": "La finestra è di nuovo chiusa.",
        "resolved_battery_low": "La batteria di {device} è di nuovo a posto.",
        "resolved_not_accepted": "{entities} segue di nuovo l'obiettivo.",
        "resolved_not_turned_on": "{entities} segue di nuovo i comandi.",
        "resolved_not_turned_off": "{entities} segue di nuovo i comandi.",
        "resolved_frost_protection": "La stanza è tornata alla temperatura antigelo.",
        "resolved_mold_risk": "Il rischio muffa è passato: le pareti sono di nuovo abbastanza asciutte.",
        "wf_cutoff": "spegnere il riscaldamento quando fa caldo",
        "wf_season_auto": "stagione automatica",
        "wf_compensation": "compensazione esterna",
        "wf_window_ignore": "ignorare le finestre sopra",
        "wf_forecast": "usare le previsioni (servono un'entità meteo e lo spegnimento)",
    },
    "es": {
        "source_unavailable": "La fuente de calor {entity} lleva más de {minutes} min no disponible: no hay calefacción, ni siquiera protección antiheladas.",
        "source_unavailable_other": "La fuente de calor {entity} lleva más de {minutes} min no disponible: mientras tanto calienta {other}.",
        "circuit_unavailable": "El relé de circuito {entity} lleva más de {minutes} min no disponible: las habitaciones de su circuito no reciben calor. Repara el relé o cambia los circuitos de la casa.",
        "room_difference": "Algunas habitaciones siguen frías mientras otras están calientes: {rooms}.",
        "preset_missing": "El nivel {level} no está disponible en {entity} y se desconoce su temperatura.",
        "not_accepted": "{entities} no ha aceptado {target}.",
        "not_turned_on": "{entities} no se ha encendido.",
        "not_turned_off": "{entities} no se ha apagado.",
        "window_long": "Hay una ventana abierta desde hace más de {minutes} min.",
        "device_unavailable": "{entity} lleva más de {minutes} min no disponible.",
        "sensor_unavailable_device": "Los sensores de temperatura no están disponibles; se usa el sensor del dispositivo.",
        "sensor_unavailable_eco": "Los sensores de temperatura no están disponibles; se usa eco.",
        "sensor_silent": "{entity} no ha enviado ninguna temperatura en más de {hours} h; la habitación se controla con un valor antiguo. Revisa su batería y su señal.",
        "sensor_silent_left_out": "{entity} no ha enviado ninguna temperatura en más de {hours} h; queda excluido hasta que vuelva a informar. Revisa su batería y su señal.",
        "no_effect": "Calentando durante {hours} h, pero la temperatura solo ha subido {rise}° (se esperaban unos {expected}°). Revisa la válvula, la fuente de calor y las ventanas.",
        "schedule_invalid": "La programación no es válida ({error}); se usa la programación predeterminada.",
        "schedule_gap": "Ningún perfil de programación activo: {days}; esos días la habitación mantiene su protección antiheladas.",
        "battery_low": "Batería baja en {device} ({level} %).",
        "device_limit_max": "{entity} acepta como máximo {value}: sube su temperatura máxima en el dispositivo si la habitación necesita más.",
        "device_limit_min": "{entity} acepta como mínimo {value}: baja su temperatura mínima en el dispositivo para tener una protección antiheladas más baja.",
        "device_range_min": "{entity} acepta como mínimo {value}, así que la habitación se mantiene a {value} en lugar de {target}: baja el mínimo en el dispositivo (o en su aplicación) si la quieres más baja.",
        "source_by_mode": "La fuente de calor {entity} no se puede encender por su temperatura (su rango es {range}): se enciende y se apaga por su modo.",
        "commands_paused": "{device} ha recibido {count} comandos en {window} min, algo lo sigue cambiando de nuevo: comandos en pausa durante {pause} min para ahorrar su batería. Revisa su propia programación o sus automatizaciones.",
        "calibration_limit": "{entity}: el ajuste de temperatura está en su límite ({value}°) y la válvula sigue midiendo distinto del sensor de la habitación. Revisa dónde están la válvula y el sensor.",
        "room_errors": "El control de la habitación ha fallado {count} veces seguidas; consulta el registro de Home Assistant.",
        "source_errors": "El control de la fuente de calor ha fallado {count} veces seguidas; consulta el registro de Home Assistant.",
        "weather_without_source": "Activado, pero no funciona sin un sensor de temperatura exterior o una entidad meteorológica: {features}.",
        "boiler_min_rooms": "Hacen falta {needed} habitaciones para encender la fuente de calor, pero la casa solo tiene {rooms} habitaciones que pueden encenderla: la fuente de calor solo se enciende para la protección antiheladas.",
        "outdoor_unavailable": "No llega temperatura exterior de {entities} desde hace más de {minutes} min: el corte, la temporada automática, la compensación y la parada óptima no pueden usarla.",
        "auto_vacation_on": "Todos llevan mucho tiempo fuera: han empezado las vacaciones automáticas.",
        "auto_vacation_off": "Las vacaciones automáticas han terminado.",
        "frost_protection": "La habitación está a {current}°, por debajo de la temperatura antiheladas ({frost}°): la calefacción no consigue mantenerla.",
        "mold_risk": "Riesgo de moho: la pared más fría ha llegado a una humedad de un {surface} % (habitación {humidity} %). Ventilar la habitación y mantenerla más caliente reduce el riesgo.",
        "pause_long": "La calefacción lleva más de {hours} h en pausa: solo funciona la protección antiheladas.",
        "season_on": "Ha empezado la temporada de calefacción.",
        "season_off": "Ha terminado la temporada de calefacción: no habrá calefacción hasta que vuelva a empezar.",
        "weather_off": "Calefacción apagada: hace calor fuera (media de {temp} en las últimas {hours} h).",
        "weather_off_forecast": "Calefacción apagada: la previsión dice que va a hacer calor (media de {temp} en las próximas {hours} h).",
        "weather_on": "Calefacción encendida de nuevo: empieza a hacer frío fuera (media de {temp} en las últimas {hours} h).",
        "weather_on_forecast": "Calefacción encendida de nuevo: la previsión dice que va a hacer frío (media de {temp} en las próximas {hours} h).",
        "guest_ended": "El modo invitados ha terminado solo: la casa vuelve a seguir a las personas.",
        "vacation_started": "Han empezado las vacaciones: todas las habitaciones están en away.",
        "vacation_preheat": "Las vacaciones terminan pronto: la casa se está calentando para tu vuelta.",
        "resolved_source_unavailable": "La fuente de calor {entity} vuelve a funcionar.",
        "resolved_source_unavailable_other": "La fuente de calor {entity} vuelve a funcionar.",
        "resolved_circuit_unavailable": "El relé de circuito {entity} vuelve a funcionar.",
        "resolved_device_unavailable": "{entity} vuelve a estar disponible.",
        "resolved_sensor_unavailable": "Los sensores de temperatura vuelven a funcionar.",
        "resolved_sensor_silent": "{entity} vuelve a enviar la temperatura.",
        "resolved_calibration_limit": "{entity}: el ajuste de temperatura vuelve a estar en su rango.",
        "resolved_room_errors": "El control de la habitación vuelve a funcionar.",
        "resolved_source_errors": "El control de la fuente de calor vuelve a funcionar.",
        "resolved_no_effect": "La habitación vuelve a calentarse.",
        "resolved_outdoor_unavailable": "La temperatura exterior vuelve a estar disponible.",
        "resolved_window_long": "La ventana vuelve a estar cerrada.",
        "resolved_battery_low": "La batería de {device} vuelve a estar bien.",
        "resolved_not_accepted": "{entities} vuelve a seguir el objetivo.",
        "resolved_not_turned_on": "{entities} vuelve a seguir las órdenes.",
        "resolved_not_turned_off": "{entities} vuelve a seguir las órdenes.",
        "resolved_frost_protection": "La habitación ha vuelto a la temperatura antiheladas.",
        "resolved_mold_risk": "El riesgo de moho ha pasado: las paredes vuelven a estar lo bastante secas.",
        "wf_cutoff": "apagar la calefacción cuando hace calor",
        "wf_season_auto": "temporada automática",
        "wf_compensation": "compensación exterior",
        "wf_window_ignore": "ignorar las ventanas por encima de",
        "wf_forecast": "usar la previsión (necesita una entidad meteorológica y el corte)",
    },
    "sv": {
        "source_unavailable": "Värmekällan {entity} har varit otillgänglig i mer än {minutes} min. Varken uppvärmning eller frostskydd fungerar.",
        "source_unavailable_other": "Värmekällan {entity} har varit otillgänglig i mer än {minutes} min. {other} värmer under tiden.",
        "circuit_unavailable": "Reläet {entity} har varit otillgängligt i mer än {minutes} min. Rummen i värmekretsen får ingen värme. Åtgärda reläet eller ändra husets värmekretsar.",
        "room_difference": "Vissa rum förblir kalla medan andra är varma: {rooms}.",
        "preset_missing": "Temperaturnivån {level} är otillgänglig på {entity} och temperaturen är okänd.",
        "not_accepted": "{entities} tog inte emot börvärdet {target}.",
        "not_turned_on": "{entities} startade inte.",
        "not_turned_off": "{entities} stängdes inte av.",
        "window_long": "Ett fönster har varit öppet i mer än {minutes} min.",
        "device_unavailable": "{entity} har varit otillgänglig i mer än {minutes} min.",
        "sensor_unavailable_device": "Temperaturgivarna är otillgängliga. Enhetens givare används.",
        "sensor_unavailable_eco": "Temperaturgivarna är otillgängliga. Eco används.",
        "sensor_silent": "{entity} har inte rapporterat någon temperatur på över {hours} h. Rummet styrs utifrån ett gammalt värde. Kontrollera batteriet och signalen.",
        "sensor_silent_left_out": "{entity} har inte rapporterat någon temperatur på över {hours} h. Givaren används igen när den börjar rapportera. Kontrollera batteriet och signalen.",
        "no_effect": "Uppvärmningen har pågått i {hours} h, men temperaturen steg bara {rise}° (förväntat cirka {expected}°). Kontrollera ventilen, värmekällan och fönstren.",
        "schedule_invalid": "Schemat är ogiltigt ({error}). Standardschemat används.",
        "schedule_gap": "Aktiv schemaprofil saknas för {days}. Frostskydd gäller för rummet de dagarna.",
        "battery_low": "Låg batterinivå för {device} ({level} %).",
        "device_limit_max": "{entity} accepterar högst {value}. Höj maxtemperaturen på enheten om rummet behöver ett högre börvärde.",
        "device_limit_min": "{entity} accepterar lägst {value}. Sänk den lägsta temperaturen på enheten om du vill ha en lägre frostskyddstemperatur.",
        "device_range_min": "{entity} accepterar lägst {value}, så rummet hålls vid {value} i stället för {target}. Sänk den lägsta temperaturen på enheten eller i dess app om du vill ha det svalare.",
        "source_by_mode": "Värmekällan {entity} kan inte startas via börvärdet (temperaturintervall {range}). Den startas och stoppas via sitt läge.",
        "commands_paused": "{device} fick {count} kommandon på {window} min. Något återställer inställningen upprepade gånger. Kommandona pausas i {pause} min för att spara batteriet. Kontrollera enhetens eget schema och automationer.",
        "calibration_limit": "{entity}: temperaturkalibreringen ligger på sin gräns ({value}°) och termostaten mäter fortfarande annorlunda än rumsgivaren. Kontrollera var termostaten och rumsgivaren sitter.",
        "room_errors": "Styrningen av rummet misslyckades {count} gånger i rad. Se Home Assistant-loggen.",
        "source_errors": "Styrningen av värmekällan misslyckades {count} gånger i rad. Se Home Assistant-loggen.",
        "weather_without_source": "Funktionerna är på men kräver en utetemperaturgivare eller en väderentitet: {features}.",
        "boiler_min_rooms": "Det krävs {needed} rum för att starta värmekällan, men huset har bara {rooms} rum som kan göra det. Värmekällan startar endast för frostskydd.",
        "outdoor_unavailable": "Ingen utetemperatur från {entities} på över {minutes} min. Reglerna för varmt ute, automatisk uppvärmningssäsong, utomhuskompensering och optimerat stopp kan inte använda den.",
        "auto_vacation_on": "Alla har varit borta länge. Automatisk semester har aktiverats.",
        "auto_vacation_off": "Automatisk semester har avslutats.",
        "frost_protection": "Rummet är {current}°, under frostskyddstemperaturen ({frost}°). Uppvärmningen klarar inte att hålla den temperaturen.",
        "mold_risk": "Mögelrisk: luftfuktigheten vid den kallaste väggen nådde cirka {surface} % ({humidity} % i rummet). Risken minskar om du vädrar och håller rummet varmare.",
        "pause_long": "Uppvärmningen har varit pausad i mer än {hours} h. Endast frostskyddet är aktivt.",
        "season_on": "Uppvärmningssäsongen har börjat.",
        "season_off": "Uppvärmningssäsongen är slut. Uppvärmningen återupptas nästa säsong.",
        "weather_off": "Uppvärmningen har stängts av eftersom det är varmt ute (i genomsnitt {temp} de senaste {hours} h).",
        "weather_off_forecast": "Uppvärmningen har stängts av eftersom prognosen visar att det blir varmt (i genomsnitt {temp} de kommande {hours} h).",
        "weather_on": "Uppvärmningen är igång igen eftersom det blir kallare ute (i genomsnitt {temp} de senaste {hours} h).",
        "weather_on_forecast": "Uppvärmningen är igång igen eftersom prognosen visar att det blir kallare (i genomsnitt {temp} de kommande {hours} h).",
        "guest_ended": "Gästläget avslutades automatiskt. Huset följer närvaron igen.",
        "vacation_started": "Semestern har börjat. Alla rum använder away.",
        "vacation_preheat": "Semestern tar snart slut. Huset värms upp inför hemkomsten.",
        "resolved_source_unavailable": "Värmekällan {entity} fungerar igen.",
        "resolved_source_unavailable_other": "Värmekällan {entity} fungerar igen.",
        "resolved_circuit_unavailable": "Reläet {entity} fungerar igen.",
        "resolved_device_unavailable": "{entity} är tillgänglig igen.",
        "resolved_sensor_unavailable": "Temperaturgivarna fungerar igen.",
        "resolved_sensor_silent": "{entity} rapporterar temperaturen igen.",
        "resolved_calibration_limit": "{entity}: temperaturkalibreringen ligger inom sitt intervall igen.",
        "resolved_room_errors": "Styrningen av rummet fungerar igen.",
        "resolved_source_errors": "Styrningen av värmekällan fungerar igen.",
        "resolved_no_effect": "Rummet värms upp igen.",
        "resolved_outdoor_unavailable": "Utetemperaturen är tillgänglig igen.",
        "resolved_window_long": "Fönstret är stängt igen.",
        "resolved_battery_low": "Batterinivån för {device} är normal igen.",
        "resolved_not_accepted": "{entities} följer börvärdet igen.",
        "resolved_not_turned_on": "{entities} svarar på kommandon igen.",
        "resolved_not_turned_off": "{entities} svarar på kommandon igen.",
        "resolved_frost_protection": "Rummet har nått frostskyddstemperaturen igen.",
        "resolved_mold_risk": "Mögelrisken är över. Väggarna är tillräckligt torra igen.",
        "wf_cutoff": "stäng av uppvärmningen när det är varmt ute",
        "wf_season_auto": "automatisk uppvärmningssäsong",
        "wf_compensation": "utomhuskompensering",
        "wf_window_ignore": "ignorera öppna fönster över temperaturgränsen",
        "wf_forecast": "använd väderprognosen (kräver en väderentitet och en gräns för varmt ute)",
    },
    "da": {
        "source_unavailable": "Varmekilden {entity} har været utilgængelig i mere end {minutes} min: ingen varme, heller ikke frostsikring.",
        "source_unavailable_other": "Varmekilden {entity} har været utilgængelig i mere end {minutes} min: {other} varmer imens.",
        "circuit_unavailable": "Kredsrelæet {entity} har været utilgængelig i mere end {minutes} min: rummene på kredsen får ingen varme. Reparer relæet eller skift husets kredse.",
        "room_difference": "Nogle rum forbliver kolde, mens andre er varme: {rooms}.",
        "preset_missing": "Niveauet {level} er ikke tilgængeligt på {entity}, og dets temperatur er ukendt.",
        "not_accepted": "{entities} accepterede ikke {target}.",
        "not_turned_on": "{entities} tændte ikke.",
        "not_turned_off": "{entities} slukkede ikke.",
        "window_long": "Et vindue har været åbent i mere end {minutes} min.",
        "device_unavailable": "{entity} har været utilgængelig i mere end {minutes} min.",
        "sensor_unavailable_device": "Temperatursensorerne er utilgængelige; enhedens sensor bruges.",
        "sensor_unavailable_eco": "Temperatursensorerne er utilgængelige; eco bruges.",
        "sensor_silent": "{entity} har ikke sendt nogen temperatur i mere end {hours} t; rummet styres efter en gammel værdi. Tjek batteri og signal.",
        "sensor_silent_left_out": "{entity} har ikke sendt nogen temperatur i mere end {hours} t; den udelades, indtil den rapporterer igen. Tjek batteri og signal.",
        "no_effect": "Har varmet i {hours} t, men temperaturen steg kun med {rise}° (ca. {expected}° forventet). Tjek ventilen, varmekilden og vinduerne.",
        "schedule_invalid": "Tidsplanen er ugyldig ({error}); standardtidsplanen bruges.",
        "schedule_gap": "Ingen aktiv tidsplanprofil: {days}; rummet holder sin frostsikring på disse dage.",
        "battery_low": "Lavt batteri på {device} ({level}%).",
        "device_limit_max": "{entity} accepterer højst {value}: hæv dens maksimumtemperatur på enheden, hvis rummet har brug for mere.",
        "device_limit_min": "{entity} accepterer mindst {value}: sænk dens minimumstemperatur på enheden for en lavere frostsikring.",
        "device_range_min": "{entity} accepterer mindst {value}, så rummet holdes på {value} i stedet for {target}: sænk minimum på enheden (eller i dens app), hvis du ønsker det lavere.",
        "source_by_mode": "Varmekilden {entity} kan ikke startes ud fra sin temperatur (dens område er {range}): den startes og stoppes via sin tilstand.",
        "commands_paused": "{device} modtog {count} kommandoer på {window} min, noget bliver ved med at ændre den tilbage: kommandoer er sat på pause i {pause} min for at spare batteri. Tjek dens egen tidsplan eller automatiseringer.",
        "calibration_limit": "{entity}: temperaturforskydningen står ved sin grænse ({value}°), og termostaten måler stadig anderledes end rumføleren. Tjek, hvor termostaten og rumføleren sidder.",
        "room_errors": "Styringen af rummet fejlede {count} gange i træk; se Home Assistant-loggen.",
        "source_errors": "Styringen af varmekilden fejlede {count} gange i træk; se Home Assistant-loggen.",
        "weather_without_source": "Slået til, men virker ikke uden en udendørs temperatursensor eller en vejrentitet: {features}.",
        "boiler_min_rooms": "Antal rum nødvendige for at starte varmekilden er {needed}, men huset har {rooms} rum, der kan starte den: varmekilden starter kun ved frostsikring.",
        "outdoor_unavailable": "Ingen udendørstemperatur fra {entities} i mere end {minutes} min: afbrydelse ved varme, automatisk sæson, udekompensering og optimalt stop kan ikke bruge den.",
        "auto_vacation_on": "Alle har været væk længe: den automatiske ferie er startet.",
        "auto_vacation_off": "Den automatiske ferie er slut.",
        "frost_protection": "Rummet er {current}°, under frostsikringstemperaturen ({frost}°): varmen kan ikke holde den.",
        "mold_risk": "Risiko for skimmelsvamp: den koldeste væg nåede ca. {surface}% luftfugtighed (rum {humidity}%). Udluftning og en højere temperatur i rummet mindsker risikoen.",
        "pause_long": "Varmen har været sat på pause i mere end {hours} t: kun frostsikring virker.",
        "season_on": "Varmesæsonen er startet.",
        "season_off": "Varmesæsonen er slut: ingen varme, før den starter igen.",
        "weather_off": "Varmen er slukket: det er varmt udenfor (gennemsnit {temp} over de sidste {hours} t).",
        "weather_off_forecast": "Varmen er slukket: prognosen siger, at det bliver varmt (gennemsnit {temp} over de næste {hours} t).",
        "weather_on": "Varmen er tændt igen: det bliver koldt udenfor (gennemsnit {temp} over de sidste {hours} t).",
        "weather_on_forecast": "Varmen er tændt igen: prognosen siger, at det bliver koldt (gennemsnit {temp} over de næste {hours} t).",
        "guest_ended": "Gæstetilstanden sluttede af sig selv: huset følger personerne igen.",
        "vacation_started": "Ferien er startet: alle rum er sat til away.",
        "vacation_preheat": "Ferien slutter snart: huset varmes op til jeres hjemkomst.",
        "resolved_source_unavailable": "Varmekilden {entity} virker igen.",
        "resolved_source_unavailable_other": "Varmekilden {entity} virker igen.",
        "resolved_circuit_unavailable": "Kredsrelæet {entity} virker igen.",
        "resolved_device_unavailable": "{entity} er tilgængelig igen.",
        "resolved_sensor_unavailable": "Temperatursensorerne virker igen.",
        "resolved_sensor_silent": "{entity} sender temperaturen igen.",
        "resolved_calibration_limit": "{entity}: temperaturforskydningen er inden for sit område igen.",
        "resolved_room_errors": "Styringen af rummet virker igen.",
        "resolved_source_errors": "Styringen af varmekilden virker igen.",
        "resolved_no_effect": "Rummet varmes op igen.",
        "resolved_outdoor_unavailable": "Udendørstemperaturen er tilgængelig igen.",
        "resolved_window_long": "Vinduet er lukket igen.",
        "resolved_battery_low": "Batteriet i {device} er i orden igen.",
        "resolved_not_accepted": "{entities} følger målet igen.",
        "resolved_not_turned_on": "{entities} følger kommandoerne igen.",
        "resolved_not_turned_off": "{entities} følger kommandoerne igen.",
        "resolved_frost_protection": "Rummet er tilbage på frostsikringstemperaturen.",
        "resolved_mold_risk": "Risikoen for skimmelsvamp er ovre: væggene er tørre nok igen.",
        "wf_cutoff": "sluk varmen, når det er varmt",
        "wf_season_auto": "automatisk sæson",
        "wf_compensation": "udendørskompensering",
        "wf_window_ignore": "ignorer vinduer over",
        "wf_forecast": "brug prognosen (kræver en vejrentitet og varmeafbrydelse)",
    },
    "ru": {
        "source_unavailable": "Источник тепла {entity} недоступен более {minutes} мин: нет отопления, даже защиты от заморозки.",
        "source_unavailable_other": "Источник тепла {entity} недоступен более {minutes} мин: пока греет {other}.",
        "circuit_unavailable": "Реле контура {entity} недоступно более {minutes} мин: комнаты его контура не получают тепла. Почините реле или измените контуры дома.",
        "room_difference": "Некоторые комнаты остаются холодными, пока другие тёплые: {rooms}.",
        "preset_missing": "Уровень {level} недоступен на {entity}, и его температура неизвестна.",
        "not_accepted": "{entities} не приняли {target}.",
        "not_turned_on": "{entities} не включились.",
        "not_turned_off": "{entities} не выключились.",
        "window_long": "Окно открыто более {minutes} мин.",
        "device_unavailable": "{entity} недоступно более {minutes} мин.",
        "sensor_unavailable_device": "Датчики температуры недоступны; используется датчик устройства.",
        "sensor_unavailable_eco": "Датчики температуры недоступны; используется eco.",
        "sensor_silent": "{entity} не присылает температуру более {hours} ч; комната управляется по старому значению. Проверьте батарею и сигнал.",
        "sensor_silent_left_out": "{entity} не присылает температуру более {hours} ч; он исключён, пока снова не отчитается. Проверьте батарею и сигнал.",
        "no_effect": "Нагрев {hours} ч, а температура поднялась только на {rise}° (ожидалось около {expected}°). Проверьте клапан, источник тепла и окна.",
        "schedule_invalid": "Расписание неверное ({error}); используется расписание по умолчанию.",
        "schedule_gap": "Нет активного профиля расписания: {days}; в эти дни комната держит защиту от заморозки.",
        "battery_low": "Низкая батарея у {device} ({level}%).",
        "device_limit_max": "{entity} принимает максимум {value}: поднимите максимальную температуру на устройстве, если комнате нужно больше.",
        "device_limit_min": "{entity} принимает минимум {value}: опустите минимальную температуру на устройстве для более низкой защиты от заморозки.",
        "device_range_min": "{entity} принимает минимум {value}, поэтому комната держится на {value} вместо {target}: опустите минимум на устройстве (или в его приложении), если нужно ниже.",
        "source_by_mode": "Источник тепла {entity} не может запускаться по температуре (его диапазон {range}): он включается и выключается режимом.",
        "commands_paused": "За {window} мин {device} получил команд: {count}; что-то постоянно меняет его обратно: команды приостановлены на {pause} мин для экономии батареи. Проверьте его собственное расписание или автоматизации.",
        "calibration_limit": "{entity}: поправка температуры на пределе ({value}°), а термоголовка всё ещё измеряет иначе, чем датчик комнаты. Проверьте, где расположены термоголовка и датчик.",
        "room_errors": "Управление комнатой не удалось {count} раз подряд; см. журнал Home Assistant.",
        "source_errors": "Управление источником тепла не удалось {count} раз подряд; см. журнал Home Assistant.",
        "weather_without_source": "Включено, но не работает без датчика уличной температуры или погодной сущности: {features}.",
        "boiler_min_rooms": "Для запуска источника нужно комнат: {needed}, но в доме {rooms} комнат, которые могут его запустить: источник запускается только для защиты от заморозки.",
        "outdoor_unavailable": "Нет уличной температуры от {entities} более {minutes} мин: отсечка, автоматический сезон, компенсация и оптимальная остановка не могут её использовать.",
        "auto_vacation_on": "Все были далеко долго: автоматический отпуск начался.",
        "auto_vacation_off": "Автоматический отпуск закончился.",
        "frost_protection": "В комнате {current}°, ниже защиты от заморозки ({frost}°): отопление не может её удержать.",
        "mold_risk": "Риск плесени: самая холодная стена достигла около {surface}% влажности (в комнате {humidity}%). Проветривание и более тёплый воздух снижают риск.",
        "pause_long": "Отопление на паузе дольше {hours} ч: работает только защита от заморозки.",
        "season_on": "Отопительный сезон начался.",
        "season_off": "Отопительный сезон закончился: отопления нет до его начала.",
        "weather_off": "Отопление выключено: на улице тепло (средняя {temp} за последние {hours} ч).",
        "weather_off_forecast": "Отопление выключено: по прогнозу будет тепло (средняя {temp} за следующие {hours} ч).",
        "weather_on": "Отопление снова включено: на улице холодает (средняя {temp} за последние {hours} ч).",
        "weather_on_forecast": "Отопление снова включено: по прогнозу похолодает (средняя {temp} за следующие {hours} ч).",
        "guest_ended": "Гостевой режим закончился сам: дом снова следует за людьми.",
        "vacation_started": "Отпуск начался: все комнаты переведены на away.",
        "vacation_preheat": "Отпуск скоро закончится: дом прогревается к возвращению.",
        "resolved_source_unavailable": "Источник тепла {entity} снова работает.",
        "resolved_source_unavailable_other": "Источник тепла {entity} снова работает.",
        "resolved_circuit_unavailable": "Реле контура {entity} снова работает.",
        "resolved_device_unavailable": "{entity} снова доступно.",
        "resolved_sensor_unavailable": "Датчики температуры снова работают.",
        "resolved_sensor_silent": "{entity} снова присылает температуру.",
        "resolved_calibration_limit": "{entity}: поправка температуры снова в своих пределах.",
        "resolved_room_errors": "Управление комнатой снова работает.",
        "resolved_source_errors": "Управление источником тепла снова работает.",
        "resolved_no_effect": "Комната снова нагревается.",
        "resolved_outdoor_unavailable": "Уличная температура снова доступна.",
        "resolved_window_long": "Окно снова закрыто.",
        "resolved_battery_low": "Батарея {device} снова в порядке.",
        "resolved_not_accepted": "{entities} снова следуют цели.",
        "resolved_not_turned_on": "{entities} снова слушаются команд.",
        "resolved_not_turned_off": "{entities} снова слушаются команд.",
        "resolved_frost_protection": "Комната снова на температуре защиты от заморозки.",
        "resolved_mold_risk": "Риск плесени прошёл: стены снова достаточно сухие.",
        "wf_cutoff": "выключать отопление, когда тепло",
        "wf_season_auto": "автоматический сезон",
        "wf_compensation": "уличная компенсация",
        "wf_window_ignore": "игнорировать окна выше",
        "wf_forecast": "использовать прогноз (нужны погодная сущность и отсечка)",
    },
}

WEEKDAYS: dict[str, dict[str, str]] = {
    "en": {
        "mon": "Monday", "tue": "Tuesday", "wed": "Wednesday", "thu": "Thursday",
        "fri": "Friday", "sat": "Saturday", "sun": "Sunday",
    },
    "ro": {
        "mon": "luni", "tue": "marți", "wed": "miercuri", "thu": "joi",
        "fri": "vineri", "sat": "sâmbătă", "sun": "duminică",
    },
    "de": {
        "mon": "Montag", "tue": "Dienstag", "wed": "Mittwoch", "thu": "Donnerstag",
        "fri": "Freitag", "sat": "Samstag", "sun": "Sonntag",
    },
    "nl": {
        "mon": "maandag", "tue": "dinsdag", "wed": "woensdag", "thu": "donderdag",
        "fri": "vrijdag", "sat": "zaterdag", "sun": "zondag",
    },
    "fr": {
        "mon": "lundi", "tue": "mardi", "wed": "mercredi", "thu": "jeudi",
        "fri": "vendredi", "sat": "samedi", "sun": "dimanche",
    },
    "it": {
        "mon": "lunedì", "tue": "martedì", "wed": "mercoledì", "thu": "giovedì",
        "fri": "venerdì", "sat": "sabato", "sun": "domenica",
    },
    "es": {
        "mon": "lunes", "tue": "martes", "wed": "miércoles", "thu": "jueves",
        "fri": "viernes", "sat": "sábado", "sun": "domingo",
    },
    "sv": {
        "mon": "måndag", "tue": "tisdag", "wed": "onsdag", "thu": "torsdag",
        "fri": "fredag", "sat": "lördag", "sun": "söndag",
    },
    "da": {
        "mon": "mandag", "tue": "tirsdag", "wed": "onsdag", "thu": "torsdag",
        "fri": "fredag", "sat": "lørdag", "sun": "søndag",
    },
    "ru": {
        "mon": "понедельник",
        "tue": "вторник",
        "wed": "среда",
        "thu": "четверг",
        "fri": "пятница",
        "sat": "суббота",
        "sun": "воскресенье",
    },
}  # fmt: skip

BRITISH: Final = "en-GB"
# British English: a vacation is a holiday, and a public holiday a bank holiday.
_BRITISH_WORDS: Final = (
    (re.compile(r"(?<!bank )\b(holidays?)\b"), r"bank \1"),
    (re.compile(r"\bvacation"), "holiday"),
    (re.compile(r"\bVacation"), "Holiday"),
)


def british(text: str) -> str:
    """An English text in British English."""
    for pattern, word in _BRITISH_WORDS:
        text = pattern.sub(word, text)
    return text


TEXTS[BRITISH] = {k: british(v) for k, v in TEXTS["en"].items()}
WEEKDAYS[BRITISH] = WEEKDAYS["en"]


def language(hass_language: str | None) -> str:
    """The language of the texts: the one of Home Assistant when there are
    texts in it, English otherwise (British English has its own)."""
    full = str(hass_language or "")
    if full.lower() == BRITISH.lower():
        return BRITISH
    lang = full.lower()[:2]
    return lang if lang in TEXTS else "en"


def category(code: str | None) -> str:
    """How much an alert matters (an unknown one is a warning)."""
    return CATEGORIES.get(str(code), CATEGORY_WARNING)


def _values(lang: str, code: str, params: dict[str, Any]) -> dict[str, str]:
    """The values of an alert as text."""
    texts = TEXTS[lang]
    values = {k: str(v) for k, v in params.items()}
    if isinstance(params.get("entities"), list):
        values["entities"] = ", ".join(str(e) for e in params["entities"])
    if isinstance(params.get("rooms"), list):
        values["rooms"] = ", ".join(
            f"{name} (−{gap}°)" for name, gap in params["rooms"] if name is not None
        )
    if isinstance(params.get("features"), list):
        values["features"] = ", ".join(texts.get(f"wf_{f}", str(f)) for f in params["features"])
    if code == "schedule_gap":
        # The coming dates without a profile: "Monday 2026-12-14".
        values["days"] = ", ".join(
            f"{WEEKDAYS[lang].get(str(d), str(d))} {day}"
            for d, day in zip(params.get("days") or [], params.get("dates") or [], strict=False)
        )
    return values


def alert_text(
    lang: str,
    code: str | None,
    params: dict[str, Any] | None,
    fallback: str,
    *,
    resolved: bool = False,
) -> str:
    """The text of an alert (or of its end) in a language; ``fallback`` when unknown."""
    if not code:
        return fallback
    params = params or {}
    key = code
    if code == "sensor_unavailable" and not resolved:
        key = f"sensor_unavailable_{params.get('fallback') or 'device'}"
    if code == "sensor_silent" and params.get("left_out"):
        key = "sensor_silent_left_out"
    if resolved:
        key = f"resolved_{code}"
    template = TEXTS[lang].get(key)
    if template is None:
        return fallback
    try:
        return template.format(**_values(lang, code, params))
    except (KeyError, IndexError, ValueError, TypeError):
        return fallback


def parse_time(value: Any) -> time | None:
    """A time of the options ("HH:MM[:SS]"), None when empty or invalid."""
    if not value:
        return None
    try:
        parts = [int(p) for p in str(value).split(":")]
        return time(parts[0], parts[1] if len(parts) > 1 else 0)
    except (ValueError, IndexError):
        return None


def in_quiet_hours(local_now: datetime, start: time | None, end: time | None) -> bool:
    """True in the quiet hours (they may go past midnight; equal times: none)."""
    if start is None or end is None or start == end:
        return False
    now = local_now.time().replace(second=0, microsecond=0)
    if start < end:
        return start <= now < end
    return now >= start or now < end


def targets(value: Any) -> list[str]:
    """The recipients chosen for a category, as written (duplicates dropped).

    A recipient is a notify service or entity, optionally followed by the email
    addresses it sends to: ``notify.me_gmail_com: ana@example.com, ion@example.com``
    (Google Mail and other mail services need them).
    """
    if not value:
        return []
    if isinstance(value, str):
        value = [value]
    result = []
    for item in value:
        item = str(item).strip()
        if not item:
            continue
        name, _, addresses = item.partition(":")
        # Services and entities are lower case (a phone keyboard may write "Notify.").
        name = name.strip().lower()
        if "." not in name:
            name = f"notify.{name}"
        recipient = f"{name}: {addresses.strip()}" if addresses.strip() else name
        if recipient not in result:
            result.append(recipient)
    return result


def split_recipient(recipient: str) -> tuple[str, list[str]]:
    """The notify service or entity of a recipient and its email addresses."""
    name, _, addresses = recipient.partition(":")
    found = [a.strip() for a in addresses.replace(";", ",").split(",") if a.strip()]
    return name.strip().lower(), found


def invalid_recipient(recipient: str) -> str | None:
    """The first part of a recipient that cannot be used, None when it is fine."""
    name, addresses = split_recipient(recipient)
    if not name.startswith("notify.") or len(name) <= len("notify.") or " " in name:
        return name or recipient
    for address in addresses:
        local, at, domain = address.partition("@")
        if not at or not local or "." not in domain or " " in address:
            return address
    return None
