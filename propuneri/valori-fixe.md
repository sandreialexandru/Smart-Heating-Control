## Valorile fixe din cod

Valorile numerice puse direct în cod (nu setări), cu originea lor. Coloana
*Tip*:

- **definiție**: unitate, format, versiune de date; nu are ce fi greșit;
- **dispozitiv**: vine din comportamentul măsurat sau documentat al unui
  dispozitiv;
- **standard**: vine dintr-un standard citat în cod;
- **simulare**: aleasă prin simulări (vezi `docs/learning.md`);
- **raționament**: aleasă prin raționament, fără date; de urmărit în
  diagnosticările primite.

Valorile de tip *definiție* (`STORAGE_VERSION`, `DATA_VERSION`,
`MINUTES_PER_DAY`, `WEEK_DAYS`, `CALENDAR_DAYS`, `MAX_DECISION_LOG`,
`MAX_DAILY_MEANS`, aliasurile `timedelta` din `room_common.py`) nu sunt
trecute mai jos.

### Comenzi și dispozitive

| Valoare | Unde | Tip | Ce se strică dacă e greșită |
| --- | --- | --- | --- |
| `VERIFY_DELAY` 120 s | const.py | raționament | prea mică: alerta *nu a acceptat* la dispozitivele lente; prea mare: un TRV blocat e crezut mai mult timp (#104) |
| `STALE_HEATING_MARGIN` 1,0 °C | device_trust.py | raționament | prea mică: un TRV în reglaj normal peste țintă nu mai e crezut și camera se oprește devreme; prea mare: un raport vechi aproape de țintă ține centrala pornită (#111) |
| `CALIBRATION_REFRESH_MINUTES` 30 | const.py | dispozitiv | TRVZB revine la senzorul propriu după aproximativ 120 min fără valoare; 30 lasă loc pentru trei scrieri pierdute |
| `CORRECTIONS_WITHOUT_EFFECT` 3 | offset_check.py | raționament | prea mică: proba se face des degeaba; prea mare: offsetul merge mai departe înainte de probă |
| `PROBE_JUMP` 1,0 °C | offset_check.py | simulare | prea mică: pasul citirii (0,5 la multe TRV-uri) ascunde mutarea și o calibrare bună pare ignorată; prea mare: abaterile mici ajung greu la probă |
| `PROBE_JUMPS` 3 | offset_check.py | simulare | prea mică: un calorifer care se răcește în timpul probei oprește o calibrare bună; prea mare: proba durează mai mult |
| `PROBE_SAME_READING` 60 min | offset_check.py | simulare | prea mică: un TRV care măsoară rar pare că ignoră offsetul; prea mare: proba durează mai mult |
| `SENT_RECENT_MINUTES` 5 | const.py | raționament | prea mică: un raport întârziat e luat drept schimbare manuală; prea mare: o schimbare reală e ignorată |
| `SENT_STABLE_SECONDS` 60 | const.py | raționament | idem, pentru valorile mai vechi trimise |
| `DEVICE_LIMIT_HOURS` 24 | const.py | raționament | cât e ținută o limită învățată a termostatului înainte de a fi încercată din nou |
| `COMMAND_LIMIT` 40 / 10 min, pauză 15 min, liniște 1 h | room_devices.py | raționament | prea mică: pauză la un dispozitiv normal care primește multe comenzi; prea mare: bateria unui TRV se consumă într-o buclă |
| `AUTO_RETURNS_KEPT` 2 în 1 h | room_devices.py | raționament | când un termostat care revine singur pe auto e lăsat pe auto |
| `STARTUP_DELAY` 10 s | const.py | raționament | prea mică: comenzi înainte ca entitățile să fie disponibile |
| `CALL_TIMEOUT_SECONDS` 30 | util.py | raționament | un dispozitiv care nu răspunde ar ține evaluarea casei |
| `VALVE_EXERCISE_SECONDS` 300 | const.py | raționament | cât stau deschise robinetele la mișcarea săptămânală |

### Ferestre, alerte, siguranță

| Valoare | Unde | Tip | Ce se strică dacă e greșită |
| --- | --- | --- | --- |
| `TEMP_DROP_HOLD_MINUTES` 15, `DROP_STALE` 15 min | const.py, window.py | raționament | cât contează o scădere bruscă de temperatură drept fereastră deschisă |
| `WINDOW_LOST_HOLD_MINUTES` 5 | const.py, window.py | raționament | cât mai e socotită deschisă o fereastră al cărei senzor dispare cât era deschisă: prea mic = se încălzește cu fereastra deschisă la o întrerupere scurtă; prea mare = camera stă rece când senzorul a murit și fereastra e deja închisă |
| `FROST_ALERT_MARGIN` 0,5 °C | room_common.py | raționament | cât sub protecția la îngheț e anunțată o cameră |
| `NO_EFFECT_BELOW` 0,5, `NO_EFFECT_CLEAR` 0,3, `NO_EFFECT_SHARE` 1/3, `NO_EFFECT_MIN_RISE` 0,5 | room_alerts.py | raționament; creșterea minimă aleasă prin simulare | alerta *încălzire fără efect*: prea strict = alerte false la încălzirea lentă; prea larg = un robinet blocat nu e anunțat. Creșterea minimă: la 0,3 o treime e 0,1°, un singur pas al senzorului |
| `ERRORS_TOLD` 3 | house.py | raționament | după câte evaluări eșuate la rând se anunță |
| `MOLD_SURFACE_RH` 80 %, `F_RSI` 0,70 | mold.py | standard | criteriile din DIN 4108-2 (și EN ISO 13788): 80 % umiditate la suprafață, factor de temperatură de cel puțin 0,70 la punțile termice; o casă veche poate fi mai rea |
| `MOLD_CLEAR_RH` 75 %, `MOLD_MINUTES` 60 | mold.py | raționament | marja de oprire a alertei și cât trebuie să dureze riscul (un duș sau gătitul nu o pornesc) |
| `MAX_TOTAL_OFFSET` 3,0 °C | engine.py | raționament | suma ajustărilor (preț, solar, compensare) e limitată la atât |
| `OVERRIDE_HOURS_MIN` 0,25 / `MAX` 72 h | const.py | raționament | limitele duratei unei modificări manuale |
| `OCCUPANCY_RETURN_MAX` 60 min | const.py | raționament | limita formularului pentru revenirea din eco |
| `AT_HOME_MINUTES` 1 | house_presence.py | raționament | un timp de drum sub un minut înseamnă deja acasă |

### Învățare și estimări

| Valoare | Unde | Tip | Ce se strică dacă e greșită |
| --- | --- | --- | --- |
| `WINDOW_MINUTES` 30, `MAX_GAP_MINUTES` 20 | learning.py | simulare | bucățile de date folosite la învățare |
| `LEARNED_WINDOWS` 8, `HEAT_WINDOW_Q` 0,5, `IDLE_WINDOW_Q` 0,2 | learning.py | simulare | cât trebuie învățat înainte ca modelul să fie folosit (4 h de încălzire și 4 h fără) |
| `HALF_LIFE_DAYS` 7, `CATCH_UP_WINDOWS` o săptămână | learning.py | simulare | cât de repede uită modelul datele vechi |
| `ROBUST_LIMIT` 2,5, `ROBUST_MIN_WINDOWS` 10, `RIDGE` 0,01 | learning.py | simulare | cât contează datele aberante |
| `CURVE_MIN_SPREAD` 1,0 °C, `SUN_MIN` 1,0, `SUN_T_MIN` 5,0 | learning.py | simulare | când se învață influența vremii și a soarelui |
| `WALL_TAU` 720 min, `WALL_T_MIN` 3,0, `WALL_MIN_WINDOWS` 16 | learning.py | simulare | pereții: cât de încet urmează camera și cât de clar trebuie să se vadă ca să fie folosiți |
| `APPROACH_NEAR` 0,1 °C, `APPROACH_AGAIN` 1,0 °C | learning.py | simulare | aparatele care se reglează singure: ce încălzire e „pe drumul spre țintă” și se învață |
| `START_SCAN_MINUTES` 15, `EXPECTED_START_KEEP` 5 min | learning.py, room_optimal.py | raționament | doar ora de pornire afișată din timp: pasul căutării și cât stă până se recalculează |
| `DEFAULT_RATE` 1 °C/h | learning.py | raționament | estimarea dinainte de învățare |
| `TURN_MARGIN` 0,05, `MAX_MINUTES` 24 h, `ESTIMATE_PASSES` 3 | learning.py, engine.py | raționament | precizia și orizontul estimărilor |
| `TREND_MINUTES` 30, `TREND_MIN` 0,2 °C | trend.py | raționament | când o cameră e afișată ca încălzindu-se sau răcindu-se |
| `MAX_SAMPLE_AGE` 48 h | outdoor.py | raționament | cât de vechi poate fi un eșantion de temperatură exterioară |

### De urmărit

Valorile de tip *raționament* care ating direct pornirea centralei sunt
`STALE_HEATING_MARGIN` și `VERIFY_DELAY`. Când o diagnosticare arată un TRV
care raportează *heating* la mai mult de un grad peste țintă în reglaj normal,
sau o alertă *nu a acceptat* la un dispozitiv care doar răspunde încet, valoarea
se revede aici, cu cazul notat.
