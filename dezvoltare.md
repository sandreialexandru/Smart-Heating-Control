# Dezvoltare: reguli de versiuni și valorile fixe din cod

Document intern, în română, ca `cereri.md`. Nu face parte din ghid.

## Versiuni și release-uri

- **Stabil** (`main`): `X.Y.Z`. Un release stabil iese la un ritm previzibil,
  de exemplu la două săptămâni, sau mai devreme doar pentru o reparație urgentă
  (fără încălzire, centrala pornită fără motiv, pierderi de setări).
- **Release candidate** (`dev`): `X.Y.ZrcN`, pentru versiunea stabilă care
  urmează. Reparațiile se grupează în același rc cât se poate, ca testerii să
  aibă timp să-l încerce; un rc nou nu înlocuiește în aceeași zi un rc nefolosit
  decât pentru o reparație urgentă.
- **Alpha** (ramură `alpha/...`): `X.Y.ZaN`, cu aceeași versiune ca rc-ul în
  lucru. Atenție: un alpha e mai mic decât orice rc al aceleiași versiuni, deci
  HACS îi oferă testerului alpha rc-ul (fără funcția testată); testerul e
  anunțat să nu-l instaleze, iar alpha se aduce în rc cât de repede se poate.
- **Alpha primește tot ce intră în `dev`**: după fiecare commit pe `dev`,
  `dev` se aduce în ramura alpha (merge), cu un alpha nou dacă testerul trebuie
  să-l primească. Niciodată invers, până la decizia de a intra în `dev`.
- Versiunea e în 3 locuri: `manifest.json`, `www/shc/card.js` (`CARD_VERSION`)
  și `www/smart-heating-control-card.js`.
- Release-ul automat rulează după testele de pe `main`, `dev` și `refactor`;
  pentru `alpha/...` se pornește manual (*Run workflow* pe ramură), după ce
  testele ramurii au trecut, cât regula nouă din `release.yml` nu e pe `main`.
- Regula de bază rămâne: **testele vechi nu se modifică** ca să treacă o
  schimbare nouă. Un test vechi care pică arată o regresie sau o decizie de
  luat împreună.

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
| `FROST_ALERT_MARGIN` 0,5 °C | room_common.py | raționament | cât sub protecția la îngheț e anunțată o cameră |
| `NO_EFFECT_BELOW` 0,5, `NO_EFFECT_CLEAR` 0,3, `NO_EFFECT_SHARE` 1/3, `NO_EFFECT_MIN_RISE` 0,3 | room_alerts.py | raționament | alerta *încălzire fără efect*: prea strict = alerte false la încălzirea lentă; prea larg = un robinet blocat nu e anunțat |
| `ERRORS_TOLD` 3 | house.py | raționament | după câte evaluări eșuate la rând se anunță |
| `MOLD_SURFACE_RH` 80 %, `F_RSI` 0,70 | mold.py | standard | criteriile din DIN 4108-2 (și EN ISO 13788): 80 % umiditate la suprafață, factor de temperatură de cel puțin 0,70 la punțile termice; o casă veche poate fi mai rea |
| `MOLD_CLEAR_RH` 75 %, `MOLD_MINUTES` 60 | mold.py | raționament | marja de oprire a alertei și cât trebuie să dureze riscul (un duș sau gătitul nu o pornesc) |
| `MAX_TOTAL_OFFSET` 3,0 °C | engine.py | raționament | suma ajustărilor (preț, solar, compensare) e limitată la atât |
| `OVERRIDE_HOURS_MIN` 0,25 / `MAX` 72 h | const.py | raționament | limitele duratei unei modificări manuale |
| `OCCUPANCY_RETURN_MAX` 60 min | const.py | raționament | limita formularului pentru revenirea din eco |
| `AT_HOME_MINUTES` 1 | house.py | raționament | un timp de drum sub un minut înseamnă deja acasă |

### Învățare și estimări

| Valoare | Unde | Tip | Ce se strică dacă e greșită |
| --- | --- | --- | --- |
| `WINDOW_MINUTES` 30, `MAX_GAP_MINUTES` 20 | learning.py | simulare | bucățile de date folosite la învățare |
| `LEARNED_WINDOWS` 8, `HEAT_WINDOW_Q` 0,5, `IDLE_WINDOW_Q` 0,2 | learning.py | simulare | cât trebuie învățat înainte ca modelul să fie folosit (4 h de încălzire și 4 h fără) |
| `HALF_LIFE_DAYS` 7, `CATCH_UP_WINDOWS` o săptămână | learning.py | simulare | cât de repede uită modelul datele vechi |
| `ROBUST_LIMIT` 2,5, `ROBUST_MIN_WINDOWS` 10, `RIDGE` 0,01 | learning.py | simulare | cât contează datele aberante |
| `CURVE_MIN_SPREAD` 1,0 °C, `SUN_MIN` 1,0, `SUN_T_MIN` 5,0 | learning.py | simulare | când se învață influența vremii și a soarelui |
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
