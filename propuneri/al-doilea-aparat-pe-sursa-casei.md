# Al doilea aparat încălzit de sursa casei (TRV pe cazan), versiunea 3

> **Stare (25.12.2026):** nu se implementează deocamdată. Decizia lui Andrei: fără setări noi cât timp nevoia estimată e mică. Reluată dacă apar și alte cereri. Până atunci, ghidul (capitolul 8) spune că un TRV pe centrală pus ca al doilea aparat nu pornește centrala și nu deschide un circuit. Fișierele `test_probe_*.py` pomenite la secțiunea 8 nu sunt în repo. La secțiunea 11: lui jarvisquis i s-a propus al doilea aparat ca ajutor, nu baia ca două camere.

Propunere de modificare, cu deciziile lui Andrei din 24 decembrie 2026. Nu e implementată; implementarea începe doar când o cere el. Înlocuiește versiunile 1 și 2.

- Repo: `sandreialexandru/Smart-Heating-Control`, domeniu `advanced_climate`, ramura `dev`
- Commit verificat: `a0630e4` (2.7.4rc6). Rândurile citate sunt de la acest commit; numele funcțiilor sunt reperul dacă se mută.
- Cererea: GitHub D#124 (jarvisquis)
- Când: după 2.7.4 stabil, pe o ramură alpha, cu cineva care testează pe două circuite reale

Logica din secțiunile 4 și 5 a fost încercată într-o copie de aruncat a codului. Cele 1.026 de teste Python existente au trecut neschimbate, iar cazurile noi încercate au dat rezultatele din secțiunile 6 și 8. Copia nu are formulare, texte de card, avertizare în Repairs sau ghid.

## 1. Decizii

| # | Întrebare | Decizia lui Andrei | Unde contează |
|---|---|---|---|
| 1 | TRV-ul pornit de mână cere și el centrala? | **Da.** SHC îi deschide circuitul și pornește centrala cât cere căldură. | 4.2, 4.5 |
| 2 | Cu pardoseală electrică, TRV-ul din aceeași cameră poate porni centrala? | **Da, doar pentru TRV.** Pardoseala electrică merge ca azi. | 4.3 |
| 3 | *Keep the last TRV open* se aplică și la el? | **Nu în prima versiune.** Ghidul o spune clar. | 7 |
| 4 | Exercițiul robinetului se face și la el? | **Da, din prima versiune.** | 5 |
| 5 | Senzorul *Heat demand* al camerei e pornit și când cere doar TRV-ul? | **Da.** | 4.6 |
| 6 | Numele setării | ***Where its heat comes from*** / „De unde vine căldura” | 3 |

**Propunere, nu decizie a lui Andrei (apărută la decizia 4, ușor de schimbat):** dacă TRV-ul a încălzit deja în ziua exercițiului, exercițiul se sare: robinetul s-a mișcat deja, iar altfel s-ar deschide complet imediat după ce camera a ajuns la temperatură. Exercițiul de azi al camerei nu face această verificare și nu se schimbă.

## 2. Problema

Baia lui jarvisquis are pardoseală și calorifer, pe două circuite ale aceleiași centrale. Pardoseala e încălzirea camerei, iar TRV-ul caloriferului e al doilea aparat.

SHC tratează al doilea aparat ca pe unul care își face singur căldura (AC, calorifer electric). Un TRV doar deschide un robinet: are nevoie de centrală și de circuitul lui.

Reproduse în teste, cu baia ținută la 18 °C și ținta 21 °C:
- ***Instead*:** după 4 ore, centrala e oprită și ambele circuite închise. Încălzirea principală s-a retras, deci `heat_demand` e fals.
- **Ajutor:** centrala merge pentru pardoseală, dar circuitul caloriferelor e închis. `wanted` conține doar `room.circuit`.
- **TRV pornit de mână:** camera se dă la o parte, iar centrala se oprește.
- **În primele două cazuri** SHC numără timp de încălzire pentru un calorifer rece, oprește învățarea și nu explică nimic pe card.

## 3. Setarea

Una singură, pentru fiecare al doilea aparat: **Where its heat comes from**.

| Variantă | Pentru | Ce face |
|---|---|---|
| *It makes its own heat* (implicit) | AC, calorifer electric | Exact ca azi |
| *The heat source of the house* | TRV pe centrală, fără releu de circuit | Cât cere căldură, contează ca cerere către sursa casei |
| *Circuit: (numele circuitului)* | TRV pe un circuit | La fel, și îi deschide întâi circuitul |

**Când apare**
- Doar dacă se poate alege ceva: casa are sursă de căldură sau relee de circuit.
- *The heat source of the house* apare doar cu o sursă setată. Circuitele apar doar dacă există, inclusiv în casele fără sursă (ventile de zonă).
- Cu mai multe aparate la *Second device*, se întreabă pentru fiecare. Altfel, un AC și un TRV din aceeași cameră ar porni amândouă centrala.

**Salvare**
- Cheie nouă în cameră: `CONF_SECOND_HEAT_FROM = "second_heat_from"`, un dicționar `{entity_id: "source" | entity_id-ul circuitului}`.
- Un aparat fără intrare își face singur căldura. Camerele existente nu au cheia, deci nu trebuie migrare.

**Formularul (`flow_room.py`)**
- Etichetele câmpurilor Home Assistant vin din cheie, deci un câmp cu nume diferit pentru fiecare aparat nu s-ar putea traduce. Soluția: un pas nou, `second_heat_from`, repetat pentru fiecare aparat, cu numele aparatului în descriere (`description_placeholders`).
- Locul lui: după `second_details` (1083), înaintea condiției.
- Opțiunile de circuit se construiesc ca în `_circuit_field` (447). Primele două au nevoie de traducere, circuitele de numele din HA. De verificat în interfață că amestecul se afișează corect.
- Pasul nou intră în lista de la rândul 216 și în `_second_last` (230), altfel butonul final e greșit.
- `_after_windows` (986) șterge cheile când nu mai e niciun al doilea aparat: se adaugă și cheia nouă. La scoaterea unui singur aparat se șterge intrarea lui.

## 4. Logica

### 4.1 Regula principală: cererea TRV-ului rămâne separată

**`heat_demand` nu se modifică din cauza celui de-al doilea aparat.** Pe *instead*, ținta încălzirii principale e cea de antiîngheț, iar `frost_demand` (`room_heating.py:557`) înseamnă „`heat_demand` și ținta la antiîngheț”. Dacă TRV-ul ar face `heat_demand` adevărat, ar deveni adevărat și `frost_demand`. În probă, centrala a pornit atunci chiar și pentru o cameră secundară și cu *Rooms needed* 2 neîndeplinit, iar circuitul deschis a fost cel greșit.

De aceea se adaugă:
- în `room_second.py`, `second_asking`: aparatele care cer acum căldură de la casă;
- în `room_heating.py`, `heat_paths()`: circuitele prin care cere camera, adică al ei dacă `heat_demand` e adevărat, plus cele ale aparatelor din `second_asking`. `None` înseamnă „fără releu de circuit”.

### 4.2 Când cere al doilea aparat

O funcție nouă, `_update_second_demand`, apelată în `room.py` între `_async_apply_second` (1122) și `_account_second` (1123). Un aparat cere doar dacă are setarea pusă, e disponibil, e pe un mod de încălzire și:
- SHC îl folosește acum (`second_plan.use`), **sau**
- e pornit de mână și regula camerei e `RULE_OTHER_HEAT` (decizia 1). Încălzirea principală se dă la o parte, ca azi. Astfel, fereastra deschisă, modurile Off și Summer, sezonul și pauza câștigă în continuare.

Apoi se judecă cererea:

| Aparat | Cere căldură |
|---|---|
| Releu sau termostat pe *On / off by the room sensor* | cât e pornit |
| Termostat comandat cu temperatură | după `judge` (`device_trust.py`), ca la cameră |

- `TRUSTED`: ce raportează. `OWN` și `FALLBACK`: după toleranțele camerei. Nu se folosește `_heats` (862), care nu verifică raportările vechi.
- `FALLBACK` înseamnă aici o comandă trimisă de două ori și neluată (`_second_tries`).
- `_in_band_demand` (114) ține minte starea în `heat_demand`. Primește un parametru opțional cu starea aparatului; fără el, se comportă ca azi.

### 4.3 Centrala și circuitele (`house_source.py`, `_async_control_boiler`)

| Rând | Azi | Nou |
|---|---|---|
| 108 | `starters`: camerele cu `starts_house_source` | plus camerele care nu sunt pe centrală, dar au un al doilea aparat pe ea (decizia 2); se numără și la *Rooms needed* |
| 110 | numără `heat_demand` | numără camerele cu `heat_paths()` nevid, fiecare o singură dată |
| 130-134 | `heat_demand` al casei | se verifică să includă și cererea TRV-ului |
| 153-165 | `wanted` = `room.circuit` | circuitele din `heat_paths()`, cu aceleași condiții de pauză, `demand` și cameră secundară |
| 173 | `open_path(room)` | camera contează dacă **cel puțin un** drum al ei e deschis |
| 558-563 | `open_path` din `_note_demand_gap` | la fel ca la 173 |
| 589-590 | `asking` din `_update_keep_open` | și camerele la care cere doar TRV-ul |

**Capcană:** antiînghețul (127, 175 și 561) rămâne pe `frost_demand` și doar pe camerele cu `uses_house_source`. Dacă o cameră cu pardoseală electrică ajunge în `sourced`, antiînghețul ei ar porni centrala degeaba.

Rămân neschimbate:
- ordinea: circuitul înaintea centralei la pornire, după ea la oprire;
- timpii minimi, sursa principală și secundară, pauza;
- o cameră secundară nu pornește centrala și nu deschide circuitul nici prin TRV.

### 4.4 Timpul și învățarea

Un aparat pe sursa casei încălzește doar dacă cere, sursa merge și circuitul lui e deschis, aceeași regulă ca în `_update_heating` (497). Se schimbă doar `_second_heats_now` (807), iar restul urmează din `second_heating`:
- timpul nu mai curge cu caloriferul rece;
- învățarea nu mai e oprită degeaba (`room_heating.py:225`);
- alerta „încălzirea nu are efect” redevine activă pentru pardoseală (`room_alerts.py:234`).

Dacă starea sursei sau a circuitului e necunoscută cât TRV-ul cere, episodul nu se învață.

### 4.5 Circuitul TRV-ului indisponibil

Se adaugă un motiv în `_second_unusable` (394): `circuit_unavailable`. Mecanismul existent face restul: pardoseala încălzește, TRV-ul e oprit, iar cardul spune de ce, ca la un aparat indisponibil. E valabil și pentru *instead*, și pentru ajutor.

Pentru TRV-ul pornit de mână, `_second_heats_by_hand` (784) îl ignoră cât circuitul lui e indisponibil, deci pardoseala merge mai departe.

### 4.6 Ce se vede

- **Card, *instead* în așteptare:** `no_heat_reason` (`room_status.py:53`) iese azi imediat când `second_plan.use` e setat. Pentru un aparat pe sursa casei care cere și nu încălzește, întoarce motivele existente: `rooms_needed`, `secondary`, `source_min_on/off`, `circuit_closed`, `source_unknown`, `source_off`. Numărătoarea de la *Rooms needed* folosește `heat_paths()`.
- **Card, circuit indisponibil:** text nou `second_fb_circuit_unavailable` în `www/shc/core/i18n.js`.
- **Senzorul *Heat demand* și atributul `heat_demand`** (`binary_sensor.py`, `sensor.py`): pornite și când cere doar TRV-ul (decizia 5). Atributul `heating` rămâne al încălzirii principale.
- **Repairs (`setup_checks.py`):** avertizare când circuitul ales nu mai e în casă, ca `room_circuit_missing`. Aparatul e tratat atunci ca pe sursa casei, fără circuit. Dacă nu mai există nici sursă, își face singur căldura.

## 5. Exercițiul robinetului

### 5.1 Cum merge azi

O dată pe săptămână, la ziua și ora din *Extras*, TRV-urile principale primesc temperatura lor maximă timp de 5 minute (`VALVE_EXERCISE_SECONDS`, 300 s, `const.py:618`). `_valve_exercise_due` (`room_schedule.py:205`) decide când, iar `engine.py:231` îl face regulă a camerei, `RULE_VALVE_EXERCISE`. Merge în orice mod, și vara. O pauză, o fereastră deschisă sau o schimbare de mână îl amână până târziu în aceeași zi. E oprit implicit.

**De ce nu se poate refolosi `_exercise_until`:** cât e setat, `_update_demand` (`room_heating.py:410`) pune cererea camerei pe fals. Pardoseala și centrala s-ar opri pentru exercițiul TRV-ului. De aceea al doilea aparat are nevoie de exercițiul lui, separat.

### 5.2 La ce aparate

Toate condițiile:
- *Valve exercise* e pornit la cameră;
- aparatul e un `climate` cu *The heat source of the house* sau un circuit ales. Un AC sau un calorifer electric nu e atins;
- nu e comandat *On / off by the room sensor*, aceeași limită ca azi la TRV-urile principale;
- e oprit și nu l-a pornit nimeni. Unul fără modul *off* se consideră oprit la temperatura lui minimă, ca în `_second_device_off` (605).

### 5.3 Setarea

Nu apare o setare nouă. *Valve exercise* cu ziua și ora lui se oferă azi doar camerelor cu TRV-uri principale. `_extras_shown` (`flow_room.py:1318`) trebuie să-l ofere și când camera are un al doilea aparat potrivit; la baia cu pardoseală pe releu, azi nu apare deloc.

`async_step_extras` pune opțiunea pe fals când nu se aplică (rândul 1361), deci folosește aceeași condiție. `supports_valve_exercise` (`room.py:676`) rămâne doar pentru TRV-urile principale.

O cameră care are deja opțiunea pornită îl face și la al doilea aparat numai după ce i se alege sursa casei sau un circuit.

### 5.4 Pașii

O funcție nouă, chemată la începutul lui `_async_apply_second` (493), după verificarea pauzei:

1. **Pornire:** la ziua și ora alese, cu fereastra închisă și `second_plan.use` gol. Se reține temperatura afișată, aparatul intră în `_second_on`, apoi primește *heat* și `max_temp`.
2. **În timpul lui:** `_async_apply_second` sare peste aparat; altfel l-ar opri la următoarea verificare.
3. **Sfârșit, după 5 minute sau la deschiderea ferestrei:** întâi temperatura de dinainte, apoi oprit. Fără primul pas, TRV-ul ar rămâne pe 30 °C și ar porni așa când îl deschide cineva.
4. **O dată pe zi:** ultima zi se reține pentru fiecare aparat, separat de `last_exercise`, și se salvează. Ziua se bifează și când aparatul a fost folosit (propunerea din secțiunea 1).

`_next_wakeup` (`room_heating.py:252`) include sfârșitul exercițiului.

### 5.5 Ce nu are voie să se întâmple

| Risc | Cum se evită |
|---|---|
| Luat drept pornire de mână, deci pardoseala se retrage | Aparatul e în `_second_on`, iar comenzile trec prin `_second_call`. `_second_heats_by_hand` sare peste el. |
| Pornește centrala sau deschide circuitul | `second_asking` cere `second_plan.use` sau pornire de mână. Exercițiul nu e niciuna. |
| Oprește cererea pardoselii | `_exercise_until` nu e atins, iar regula camerei nu se schimbă. |
| Numără timp sau strică învățarea | Nu cere, deci nu numără timp. Perioada se marchează ca perturbată în `_learn` (`room_heating.py:222`), pentru că centrala poate merge pentru alte camere. |
| Rămâne deschis după o repornire a HA | `_second_on` se salvează deja. Se salvează și temperatura de dinainte. |

**Situații din timpul exercițiului**
- **Camera are nevoie de ajutor:** exercițiul se încheie și TRV-ul primește direct ținta camerei.
- **Oprit de mână:** rămâne oprit și nu i se mai trimite nimic, fiindcă la unele TRV-uri o temperatură trimisă le-ar putea reporni. Rămâne însă afișată temperatura maximă.
- **Pauză începută în timpul lui:** nu se trimite nimic, deci rămâne deschis până la sfârșitul pauzei, ca la TRV-urile principale. Dedus din cod, neprobat.
- **Centrala merge pentru alte camere, cu circuitul deschis:** caloriferul primește căldură 5 minute, ca la exercițiul de azi.

Pe card, `second_info` primește un semn de exercițiu, cu un text scurt. Altfel s-ar vedea TRV-ul pe 30 °C fără explicație.

## 6. Rezultatul așteptat

| Caz | Centrala | Circuit pardoseală | Circuit calorifere |
|---|---|---|---|
| Ajutor | pornită | deschis | deschis |
| *Instead* | pornită | închis, dacă nu-l cere altă cameră | deschis |
| *Instead*, cameră secundară, nu cere altcineva | oprită | închis | închis |
| *Rooms needed* 2, cere doar baia | oprită | închis | închis |
| Circuitul TRV-ului indisponibil | pornită, pentru pardoseală | deschis | indisponibil |
| Pardoseală electrică, TRV ca ajutor | pornită | nu se aplică | deschis |
| TRV pornit de mână | pornită | închis, dacă nu-l cere altă cameră | deschis |
| Exercițiul robinetului, camera la temperatură | oprită | închis | închis |

## 7. Ce nu intră

- **Două centrale în același timp.** Dacă apare o cerere reală, soluția ar fi ca fiecare circuit să aibă centrala lui, tot într-o singură casă. Setarea de aici ar rămâne la fel. Sursa principală și cea secundară, pe rând, merg fără nimic în plus.
- **Două case SHC.** Nu se recomandă în niciun caz.
- ***Keep the last TRV open*** pentru al doilea aparat (decizia 3). Ghidul spune clar că nu se aplică.
- **Cum e comandat al doilea aparat.** Logica din rc2 (pornit sau oprit de mână, retrimiteri) nu se atinge.

## 8. Teste

Cele vechi trec **neschimbate**. De adăugat, cu ✓ unde comportamentul a fost văzut în copia de aruncat:

1. ✓ *Instead* cu circuit: circuitul înaintea centralei la pornire, după ea la oprire.
2. ✓ *Instead* cu *The heat source of the house*: centrala pornește și se oprește.
3. ✓ Ajutor: ambele circuite deschise, apoi închise după centrală.
4. ✓ Setarea lipsă: identic cu azi.
5. ✓ Cameră secundară și, separat, *Rooms needed* 2: centrala rămâne oprită. `frost_demand` rămâne fals.
6. ✓ Circuitul TRV-ului indisponibil, la ajutor și la *instead*: pardoseala merge.
7. ✓ Pardoseală electrică și TRV pe centrală. Netestat: antiînghețul pardoselii nu pornește centrala.
8. ✓ TRV pornit de mână. ✓ Cu circuitul indisponibil, pardoseala merge mai departe. Netestat: cu fereastra deschisă.
9. ✓ Casă cu circuite, fără sursă.
10. AC și TRV în aceeași cameră: doar TRV-ul cere centrala.
11. Pauză: niciun circuit nou deschis pentru TRV.
12. TRV fără `hvac_action`, TRV care nu ia comanda, raportare veche de `heating`.
13. Termostat pe *On / off* și releu ca al doilea aparat pe un circuit.
14. Timpul și învățarea cu centrala oprită și cu starea ei necunoscută.
15. *Keep the last TRV open*: camera ținută deschisă se eliberează când cere un TRV din altă cameră.
16. Sursa secundară, repornirea HA, circuit scos din casă (Repairs).
17. Formularul: apare și dispare corect, câte o dată pe aparat, textele în toate limbile.

**Exercițiul robinetului**

18. ✓ Camera la temperatură: *heat* și maxim, apoi, după 5 minute, temperatura de dinainte și oprit. O singură dată în ziua aceea.
19. ✓ Vara (*Summer*): se face, iar centrala rămâne oprită.
20. ✓ Nu se face la un aparat cu căldura lui, nici la unul pe *On / off*.
21. ✓ Fereastră deschisă sau pauză la ora aleasă: se face după, în aceeași zi.
22. ✓ Folosit în ziua aceea sau pornit de mână: nu se face.
23. ✓ Fereastră deschisă, ajutor necesar, oprire de mână sau repornire a HA în timpul lui.
24. Pardoseala încălzește în timpul exercițiului: cererea, releul și centrala ei nu se schimbă.
25. Cameră cu TRV principal și TRV ca al doilea aparat: ambele se mișcă, fiecare după regulile lui.
26. TRV fără modul *off*, TRV indisponibil la sfârșit, pauză începută în timpul lui, învățarea.
27. Formularul: opțiunea apare la o cameră pe releu cu un TRV potrivit și dispare fără el.

Punct de plecare: `test_probe_solutie.py` (cazurile 1-9), `test_probe_exercitiu.py` (18-23) și `test_probe_cazan.py` (comportamentul de azi), în același folder. Ele afișează rezultate, nu verifică; trebuie transformate în teste adevărate.

## 9. Texte și documentație

- `strings.json` și cele 15 fișiere din `translations/`; `www/shc/core/i18n.js`, cele 14 limbi de acolo.
- Descrierea opțiunii *Valve exercise* și ghidul, capitolul 9, en și ro: se face și la al doilea aparat pe sursa casei.
- Ghidul, capitolele 3 și 8, en și ro (ro impersonal), cu baia ca exemplu; `docs/SPEC`, `docs/reference`, en și ro.
- `docs/configurator.html`; `tests/ha/test_forms_translated.py`, doar cu intrări noi; CHANGELOG.

## 10. Mărime și riscuri

- Logica din 4.1-4.5 și 5, în forma brută din copie: 164 de linii adăugate în 5 fișiere, față de 100 fără exercițiu (din `git diff`). Exercițiul crește deci logica cu circa 60%. Formularul, cardul, Repairs, testele și textele vin în plus.
- Nu dau o durată. Ce nu se poate grăbi e testarea pe o instalație reală, măcar câteva zile de încălzire.
- **Riscul principal:** centrala pornită degeaba. Îl acoperă testele 4, 5, 7, 8 și 12.
- **Riscul exercițiului:** un TRV rămas deschis la maxim. Îl acoperă testele 18, 23 și 26.
- **Alt risc:** o pompă pornită pe circuit închis. Îl acoperă testele 1, 3 și 6.

## 11. Până atunci

- Pentru jarvisquis: baia ca două camere în **aceeași** casă, cu același senzor, fiecare cu circuitul ei, iar cea cu caloriferul cu 1 °C mai jos. Probat pe `dev`.
- În ghid ar ajuta o frază: un TRV pe centrală, pus ca al doilea aparat, nu pornește centrala și nu își deschide circuitul. Nu e adăugată; așteaptă acordul lui Andrei.
