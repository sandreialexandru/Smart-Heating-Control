# 3. Camerele

*[English](03-rooms.md) · [Cuprins](README.ro.md)*

O **cameră** este o zonă de încălzire cu dispozitivele ei. Se adaugă pe pagina
integrării cu **Adaugă cameră** și se schimbă cu **⋮ → Reconfigurează camera**.
Zona *Whole house* (creată odată cu casa) se schimbă la fel.

Formularul are mai mulți pași. Pașii și câmpurile care nu se aplică tipului ales
de încălzire sunt săriți.

## Ce tip de încălzire se alege

| Încălzirea | La *Încălzită prin* | Comanda |
| --- | --- | --- |
| Un **Generic Thermostat** pentru cameră | Generic Thermostat | – (GT își păstrează preseturile, integrarea doar le alege) |
| **TRV-uri** (robinete termostatice) | Alte termostate / TRV-uri | de obicei *Temperatură* |
| Un **termostat smart** cu preseturi proprii | Alte termostate / TRV-uri | *Preset* |
| Un termostat care doar trebuie pornit / oprit | Alte termostate / TRV-uri | *Pornit / oprit (hvac mode)* |
| Un **releu** (priză smart, releu Shelly / Sonoff, `input_boolean`) care pornește direct un radiator sau o centrală | Comutator (releu) | – (integrarea îl pornește și îl oprește singură) |
| **Calorifere simple** fără robinete pe centrala casei (fără TRV, fără releu), și un senzor de temperatură | Comutator (releu), fără releu | – (camera pornește centrala după senzorul ei) |

## Pasul 1: Cameră

| Câmp | Ce se completează |
| --- | --- |
| **Nume** | Numele camerei, de exemplu „Dormitor”. |
| **Zonă** | Opțional, leagă camera de o zonă (area) din Home Assistant. |
| **Poză** | O poză în colțul camerei deschise, în card și în panou: una care vine cu integrarea sau, cu *Din Media*, o imagine proprie, aleasă la pasul următor. Implicit *Fără poză* ([Poza camerei](10-card.ro.md#poza-camerei)). |
| **Încălzită prin** | Tipul de încălzire, din tabelul de mai sus. |

## Pasul 2: Dispozitive

| Câmp | Ce se completează |
| --- | --- |
| **Termostate** | Termostatele camerei (pentru Generic Thermostat și pentru alte termostate / TRV-uri). Mai multe termostate în aceeași cameră primesc toate aceeași comandă, de exemplu două TRV-uri pe două calorifere din sufragerie. |
| **Comutatoare (relee)** | Releele care încălzesc camera (doar pentru *Comutator*). Gol, cu *Se încălzește de la sursa de căldură a casei* pornit: calorifere simple fără robinete, vezi mai jos. |
| **Comandă** | Doar pentru alte termostate / TRV-uri, mai jos. |
| **Încălzește după senzorul camerei** | Doar pentru alte termostate / TRV-uri cu comanda *Temperatură* (altfel apare *Încălzirea după senzorul camerei merge doar cu comanda Temperatură*), detalii la pasul 3. Nu e același lucru cu *Încălzește după senzorii camerelor* de la zona pentru toată casa, care face același lucru pentru un termostat ce încălzește toată casa. |
| **Se încălzește de la sursa de căldură a casei** | Doar când casa are o *Sursă de căldură* (implicit pornit). Pornit: caloriferele camerei sunt pe centrală; camera pornește centrala când cere căldură și încălzește doar cât merge centrala. Oprit: camera are încălzirea ei (radiator electric, pompă de căldură, aer condiționat); nu pornește centrala, nu contează la *Camere necesare* și încălzește cât merge propriul dispozitiv. |
| **Poate porni sursa de căldură a casei** | Doar pentru o cameră care se încălzește de la sursa casei, la pasul următor (implicit pornit). Oprit: o cameră secundară; nu pornește niciodată centrala pentru ea, dispozitivele ei se deschid cât e sub țintă, deci primește căldură doar cât centrala merge pentru altă cameră (antiînghețul pornește totuși centrala). Vezi [capitolul 8](08-sursa-si-energie.ro.md). |
| **Se încălzește la ocazie** | Același pas; doar pentru TRV-uri sau relee (nu Generic Thermostat). Oprit implicit. Cât centrala merge pentru alte camere, camera se încălzește până la țintă când e doar puțin sub ea (mai puțin decât toleranța la rece), ca centrala să pornească mai rar. Vezi [capitolul 8](08-sursa-si-energie.ro.md). |
| **Circuit** | Doar când casa are *Releele circuitelor*, la același pas (fără sursă de căldură, pe un pas al lui după dispozitive). Circuitul de încălzire al camerei (releul pompei sau al ventilului de zonă). Gol: camera nu are circuit. Vezi [capitolul 8](08-sursa-si-energie.ro.md#circuite-de-încălzire). |

Trebuie ales cel puțin un dispozitiv (altfel apare *Alege cel puțin un
dispozitiv*), cu excepția caloriferelor simple.

**Calorifere simple fără robinete.** Calorifere fără TRV și fără releu, pe
centrala casei, cu un senzor de temperatură în cameră (deseori livingul, lângă
camere cu TRV). Se alege *Comutator (releu)*, *Comutatoare* rămâne gol și *Se
încălzește de la sursa de căldură a casei* rămâne pornit. Camera atunci:

- cere căldură după senzorul ei, cu toleranțele și setările *Comandă pornit /
  oprit*, ca o cameră cu releu, și pornește centrala (dacă nu e cameră
  secundară), deschizând circuitul ei, dacă are;
- se încălzește ori de câte ori merge centrala (și circuitul ei e deschis), și
  pentru alte camere: învățarea și timpul de încălzire le iau pe toate în calcul;
- nu poate opri căldura cât centrala merge pentru alte camere, deci poate trece
  peste țintă; cu fereastra deschisă centrala nu pornește pentru ea, dar
  caloriferele ei tot încălzesc dacă centrala merge pentru altă cameră;
- nu e completată, ținută deschisă sau exersată: nu are ce comanda.

Fără sursă de căldură în casă, sau cu *Se încălzește de la sursa de căldură a
casei* oprit, e nevoie de un releu (*Fără releu, camera are nevoie de sursa de
căldură a casei*). La pasul *Senzori* e nevoie de un senzor de temperatură.

**Un dispozitiv e comandat de o singură cameră.** Formularul refuză un termostat
sau un releu pe care îl comandă deja altă cameră (din orice casă), sursa de
căldură a unei case și releul unui Generic Thermostat folosit de altă cameră
(și releul unui Generic Thermostat ales aici, dacă e folosit în altă parte). Două
camere care trimit comenzi opuse aceluiași dispozitiv s-ar contrazice. Senzorii
(de temperatură, de fereastră, de ocupare) pot fi folosiți de mai multe camere.

### Comanda pentru alte termostate

| Comandă | Ce face integrarea | Potrivit pentru |
| --- | --- | --- |
| **Temperatură** | Trimite temperatura fiecărui nivel (de exemplu 21 °C pentru `home`). Termostatul o menține. Un TRV găsit pe *auto* (programul lui, de exemplu cel salvat în Zigbee2MQTT) e trecut pe *heat* după ce a primit temperatura și a rămas pe *auto*, ca programul lui să nu mai schimbe ținta. Un termostat care iese singur din *auto* când primește o temperatură (Netatmo, Tado) nu primește nicio comandă de mod, la fel unul care arată *auto* cu presetul pe `manual` (ține temperatura); o revenire pe *auto* care nu e aleasă în Home Assistant (dispozitivul revine singur, oricând: unele TRV-uri Tuya imediat, Netatmo sau Tado când li se termină timpul manual) nu e o modificare manuală, ținta e trimisă din nou; unul care a revenit de două ori, de fiecare dată în ora de după ce a fost trecut pe *heat* (de exemplu TRV602Z), e lăsat pe *auto* până la reconfigurarea camerei; un dispozitiv care are doar *auto* rămâne pe el. *Auto* apăsat chiar pe dispozitiv e luat la fel; o temperatură schimbată pe el rămâne modificare manuală. La fel pentru un termostat pe presetul programului lui (`schedule`, `auto`, `program`, de exemplu Aqara, Tuya, Moes) care are un preset `manual`: e trecut pe `manual` (și când refuză temperatura cât e pe program). Unul pe presetul programului lui, dar fără preset `manual` (Netatmo), primește întâi temperatura și e trecut pe *heat* doar dacă rămâne pe program. | Cele mai multe TRV-uri |
| **Preset** | Fiecare nivel folosește un preset al termostatului, cu temperatura setată în termostat. Un nivel fără preset primește temperatura lui, iar termostatul e scos întâi de pe presetul nivelului de dinainte (de exemplu *away* după vacanță), dacă are *none*. Modul termostatului rămâne cum e (unele preseturi cer *auto*). Nu pentru termostate ale căror preseturi sunt pentru toată casa, cum e Tado: acolo *home* urmează programul din aplicația Tado, iar *away* schimbă toate camerele, deci se folosește *Temperatură*. | Termostate cu preseturi bine configurate |
| **Pornit / oprit (hvac mode)** | Termostatul e pornit și oprit; temperatura o ține integrarea, după senzorul camerei. Când e pornit, sau e găsit deja pornit, primește și maximul camerei (dacă are altă țintă), ca ținta lui proprie să nu-l închidă înainte să se încălzească camera; o dată de fiecare dată când e pornit (unul care își ține limita lui nu îl mai primește din nou), iar unul pe presetul lui de program care are presetul `manual` e pus întâi pe manual. Timpul lui de încălzire urmează ce raportează (`hvac_action`: heating), după ce a raportat măcar o dată că încălzește, altfel timpul cât e pornit. | Termostate simple sau cu senzor prost așezat |

## Pasul 3: setările comenzii

### Releu sau *Pornit / oprit*: **Comandă pornit / oprit**

| Câmp | Implicit | Ce face |
| --- | --- | --- |
| Toleranța la rece | 0,3 °C (0,1 – 3) | Pornește la ținta − toleranța la rece. Cu ținta aleasă 21 °C și 0,3: la 20,7 °C. |
| Toleranța la cald | cea la rece (0 – 3) | Se oprește la ținta + toleranța la cald; 0 oprește la țintă. Cu 21 °C și 0,3: la 21,3 °C; cu 0: la 21 °C. |
| Timp minim pornit | 0 min (0 – 60) | Cel mai scurt timp cât rămâne pornit. 0 = fără așteptare. Câteva minute pentru un releu care pornește o centrală fără protecție proprie la cicluri scurte sau ca să fie cruțat un releu mecanic. |
| Timp minim oprit | 0 min (0 – 60) | Cea mai scurtă pauză între două porniri. 0 = fără așteptare. |
| Folosește inerția învățată | pornit | După ce camera a învățat cât de încet reacționează încălzirea, încălzirea se oprește puțin mai devreme când căldura deja dată ar duce camera până la limita de sus a benzii și pornește puțin mai devreme când camera ar coborî la limita de jos înainte să ajungă căldura. Oprit: decid doar toleranțele. |

Timpul minim se numără de la ultima comutare, **și de la una făcută de mână**.
Când se termină, camera e verificată din nou imediat. În bandă
(în exemplu, între 20,7 și 21,3 °C) releul rămâne în starea în care e: dacă
a fost oprit de mână, rămâne oprit. Doar *Folosește inerția învățată* comută în
interiorul benzii, și doar după ce a învățat camera; la 21,3 °C releul se oprește
mereu. Sub bandă încălzește, în afară de cazul când căldura deja dată ajunge ca să
ducă singură camera la țintă (o pardoseală care o mai încălzește ore întregi).

**Exemplu** (calorifere din fontă, inerție învățată 60 de minute, ținta 21 °C):
doar cu banda, încălzirea se oprește la 21,3 °C, iar caloriferele fierbinți duc
camera la circa 21,6 °C. Cu inerția învățată se oprește pe la 21,1 °C, iar
camera ajunge la circa 21,3 °C. Detalii și simulări în
[capitolul 7](07-anticipare-si-invatare.ro.md#pornirea-și-oprirea-după-inerție).

### *Temperatură* sau *Preset*: **Termostat**

Apare doar dacă termostatul nu raportează când încălzește (`hvac_action`) sau e
indisponibil la configurare; altfel pagina se sare.

**Când cere camera căldură.** Cu comanda *Temperatură*, o cameră al cărei TRV
(sau termostat) raportează `hvac_action` cere căldură, și pornește centrala, cât
timp TRV-ul spune că încălzește. Senzorul camerei e afișat, scris în TRV cu
*Calibrare TRV* și folosit la învățare, dar nu decide, iar toleranțele nu se
folosesc. Un TRV care continuă să încălzească peste ținta lui ține centrala
pornită. Ca să decidă senzorul camerei, cu toleranțele, se pornește
*Încălzește după senzorul camerei* (mai jos).

| Câmp | Implicit | Ce face |
| --- | --- | --- |
| Toleranța la rece, Toleranța la cald | 0,3 °C, cea la rece | Apar doar dacă termostatul nu raportează când încălzește (`hvac_action`) sau e indisponibil la configurare. Atunci se consideră că încălzește de la toleranța la rece sub temperatura setată până la cea la cald peste ea, ca un releu. Folosite pentru cererea de căldură, centrală, timpul de încălzire, învățare; cea la rece și ca toleranță a opririi anticipate. |

### *Temperatură* după senzorul camerei: **Încălzire după senzorul camerei**

Cu această opțiune, pagina *Termostat* nu mai apare: toleranța opririi anticipate nu
se folosește, toleranța la rece îi ține locul.

Un TRV măsoară temperatura lângă calorifer, unde e mai cald decât în cameră, așa
că se poate închide înainte să se încălzească camera. Cu *Încălzește după senzorul
camerei* decide senzorul camerei, iar TRV-ul e ținut deschis cât
camera are nevoie de căldură:

- camera **cere căldură** de la ținta − toleranța la rece și se oprește la ținta +
  toleranța la cald, măsurat de **senzorii de temperatură ai camerei** (obligatorii,
  pasul 5);
- cât cere căldură, TRV-urile primesc **Temperatura cât încălzește**; în rest
  primesc **ținta**, așa că TRV-ul se închide singur și ține camera și când Home
  Assistant e oprit.

| Câmp | Implicit | Ce face |
| --- | --- | --- |
| Temperatura cât încălzește | gol = temperatura maximă a casei | Trimisă TRV-urilor cât camera cere căldură. Între antiîngheț și maximul casei; niciodată sub țintă și niciodată peste maximul TRV-urilor. |
| Toleranța la rece, Toleranța la cald | 0,3 °C (0,1 – 3), cea la rece (0 – 3) | Banda cererii de căldură, ca la relee. |
| Folosește inerția învățată | pornit | Ca la relee: după ce s-a învățat, încălzirea se termină puțin mai devreme când căldura deja dată ar duce camera la limita de sus a benzii și începe puțin mai devreme când camera ar coborî întâi la limita de jos. |

**Exemplu** (valorile alese în formular): ținta 20 °C, toleranțele 0,2 °C,
maximul casei 25 °C, temperatura cât încălzește goală. La 20 − 0,2 = 19,8 °C în
cameră, TRV-urile primesc 25 °C; la 20 + 0,2 = 20,2 °C primesc iar 20 °C. Între
19,8 și 20,2 °C rămâne cum era sau, cu inerția învățată, se termină ori începe
mai devreme, după ce a învățat camera.

Se aplică la orice cerere de căldură, și la antiîngheț. Fără această opțiune,
o cameră cu TRV-uri și senzori de temperatură primește temperatura mai mare doar pentru antiîngheț
([capitolul 9](09-ferestre-manual-siguranta.ro.md#antiînghețul)). La mișcarea
robinetelor, cu o fereastră deschisă și acțiunea *Oprire* sau în modul Oprit
cu dispozitive care se pot opri, nu se trimite temperatura mai mare. În **pauză**
nu se trimite nimic, doar că o temperatură mai mare rămasă pe TRV-uri e adusă
înapoi la țintă o dată, ca niciun TRV să nu rămână sus cât nu-l reglează nimic.
Cardul o arată în *Detalii* ca *După senzorul camerei*.

### Generic Thermostat

Niciun pas: Generic Thermostat are propriile toleranțe (`cold_tolerance`,
`hot_tolerance`) și propriul timp minim.

## Pasul 4: Niveluri

Câmpurile pentru *aproape* apar doar când casa are zone apropiate. La Generic
Thermostat, fără zone apropiate, pasul nu are ce întreba și e sărit.

| Câmp | Ce se completează |
| --- | --- |
| **Când nimeni nu e acasă, dar cineva e aproape** | *Preset eco* (folosește nivelul `eco`) sau *Temperatură fixă* (o temperatură aleasă pe pagina următoare; la Generic Thermostat presetul devine `none`). |
| **Nu peste program** | Nebifat implicit. Bifat: când programul e mai jos decât nivelul sau temperatura pentru *aproape*, se aplică programul. Exemplu cu valori alese: *aproape* 20 °C, programul cere noaptea `sleep` 18 °C → 18 °C. Nebifat → 20 °C. |

Restul pasului depinde de tip:

- **Generic Thermostat**: nimic altceva. Temperaturile nivelurilor sunt cele
  setate în Generic Thermostat (`home_temp`, `sleep_temp`, `eco_temp`,
  `away_temp`, `comfort_temp`, `activity_temp`).
- **Comanda *Preset***: pentru fiecare nivel se alege **presetul termostatului**
  (lista arată preseturile găsite pe dispozitiv) și o **temperatură**.
  Termostatul își păstrează temperatura presetului. Dacă termostatul nu are un
  preset pentru un nivel, câmpul rămâne gol și se trimite temperatura
  nivelului.
- **Comanda *Temperatură*, *Pornit / oprit* și releele**: pentru fiecare nivel
  un **nume** (cum apare în program și în card; numele implicit poate rămâne) și o
  **temperatură**. Un nume nu poate fi numele intern al altui nivel (`home`,
  `sleep`, `eco`, `away`, `comfort`, `activity`, `frost`): programul folosește
  aceste nume, deci ar citi alt nivel.

Temperaturile implicite: `home` 21, `sleep` 18, `eco` 17, `away` 12,
`comfort` 22, `activity` 20 °C. Ele pot fi între antiîngheț și temperatura
maximă a casei și se pot schimba oricând din card sau din entitățile număr ale
camerei. Două niveluri nu pot avea același nume. Un nume poate folosi orice litere
(și cu diacritice), cifre, spații, `_` și `-`, dar nu `,` `:` sau `#`, pe care le
folosește formatul programului.

**Exemplu de nume.** Pentru un birou, `home` se poate numi „Lucru” și
`sleep` „Închis”. Programul se scrie atunci `07:00 Lucru, 19:00 Închis`, iar rolurile
rămân aceleași: „Lucru” e tot nivelul `home`.

### Pagina **Aproape** (doar cu *Temperatură fixă*)

| Câmp | Implicit | Ce face |
| --- | --- | --- |
| Temperatură fixă pentru „aproape” | 17 °C | Trimisă cât nimeni nu e acasă și cineva e aproape. Se poate schimba din card. |

## Pasul 5: Senzori

| Câmp | Ce se completează |
| --- | --- |
| **Senzori de temperatură** | Nu apare la Generic Thermostat: GT-ul ține temperatura după senzorul din propria configurare, iar integrarea îl folosește tot pe acela (alt senzor se schimbă în setările GT-ului). Senzorii din cameră: ei dau temperatura camerei. Gol = senzorul termostatului. Ei decid când se încălzește la relee și la comanda *Pornit / oprit*; la comanda *Temperatură* sau *Preset* decide termostatul, după senzorul lui, dacă nu e pornit *Încălzește după senzorul camerei* ([pasul 3](#temperatură-sau-preset-termostat)). **Obligatorii pentru relee**, care nu au senzor (altfel apare *Releele au nevoie de un senzor de temperatură al camerei*), și pentru încălzirea după senzorul camerei (altfel apare *Încălzirea după senzorul camerei are nevoie de un senzor de temperatură al camerei*). Senzorul exterior al unei case e refuzat. Un senzor care nu raportează unitatea e citit în unitatea casei. |
| **Calibrare TRV** | Doar pentru TRV-uri și doar cu un senzor de cameră (altfel *Calibrarea TRV scrie temperatura camerei în TRV, deci are nevoie de un senzor de temperatură al camerei*). *Offset*: corectează senzorul TRV-ului. *Temperatură externă*: scrie temperatura camerei în TRV (dacă TRV-ul are această intrare). *Oprit* altfel. |
| **Senzori de ocupare** | Senzori de mișcare / prezență ai camerei: dacă camera e goală un timp, trece pe `eco` chiar dacă e cineva acasă. Gol pentru camerele care urmează doar programul. |
| **Folosită de** | Persoanele, sau comutatoarele / helperele pornite cât camera e folosită (oaspeți, o grădină de iarnă), pentru care se încălzește camera. Gol = pentru toți, ca restul casei. Nu apare la zona pentru toată casa. Vezi [capitolul 5](05-prezenta.ro.md#cine-folosește-o-cameră). |
| **Senzor de umiditate** | Doar pentru **alerta de risc de mucegai**: umiditatea camerei, cu temperatura de afară a casei, dă umiditatea la peretele cel mai rece ([capitolul 9](09-ferestre-manual-siguranta.ro.md#riscul-de-mucegai)). Fără el sau fără o temperatură de afară (senzor sau entitate meteo) nu se trimite nicio alertă de mucegai. Apare și la Generic Thermostat. Un senzor de umiditate care măsoară afară e refuzat: unul de pe dispozitivul entității meteo sau de pe dispozitivul senzorului exterior când acel dispozitiv nu are alt senzor de temperatură (un senzor de exterior; un gateway care are și senzori de interior e acceptat). |

Al doilea formular, **Senzori: detalii**, apare doar când e nevoie:

| Câmp | Implicit | Când apare | Ce face |
| --- | --- | --- | --- |
| Mai mulți senzori | Medie | cu mai mulți senzori de temperatură | *Medie*, *Minim* (cel mai rece) sau *Mediană*. |
| Entități de calibrare | – | cu calibrare | Entitățile număr ale TRV-urilor (offset sau temperatură externă). Integrarea găsește singură TRV-ul fiecărei entități (același dispozitiv). Obligatorii: fără ele calibrarea n-ar face nimic. |
| Toleranța la rece | 0,3 °C (0,1 – 3) | TRV-uri cu senzor de cameră sau *Se încălzește la ocazie*, când nicio pagină de dinainte nu a cerut-o | Sub antiîngheț TRV-urile sunt deschise, până la antiîngheț + ea. Cu *Se încălzește la ocazie*, camera e încălzită cât e sub țintă cu mai puțin decât ea. Doar toleranța la rece: cea la cald nu se folosește aici. |

**Exemplu de calibrare** (valori alese). TRV-ul spune 22 °C (e lângă
calorifer), senzorul de pe perete spune 20,5 °C, iar offsetul TRV-ului e acum 0.
Cu *Offset*, integrarea adaugă la offsetul actual diferența 20,5 − 22 = −1,5 °C,
deci scrie −1,5 °C, ca TRV-ul să „vadă” temperatura reală a camerei. Offsetul
se ajustează cel mult o dată la 10 minute, temperatura externă cel mult o dată
la 5 minute, și nimic în pauză. O schimbare se scrie de la un pas al entității
(de obicei 0,1 °C). Temperatura externă se mai scrie o dată, neschimbată, la
fiecare 30 de minute: unele TRV-uri (Sonoff TRVZB după circa 120 de minute)
revin la senzorul lor când nu primesc nicio valoare, deci 30 de minute lasă loc
pentru câteva scrieri pierdute.

**Un TRV care nu ține cont de offset.** Unele raportează temperatura fără
offset: diferența față de senzorul camerei rămâne aceeași după fiecare corecție,
iar offsetul ar ajunge degeaba la limita lui. După trei corecții la rând fără
efect (sau când offsetul a ajuns la limită), care adună cel puțin 1 °C, se face o
probă: offsetul e pus înapoi unde era înainte de ele.

- TRV-ul arată mutarea: offsetul funcționează (caloriferul care se încălzea o
  ascundea), iar calibrarea continuă imediat. Proba nu se mai repetă.
- Nu o arată: offsetul e mutat încă o dată la corecție și înapoi, câte circa 10
  minute de fiecare dată, sau cel mult o oră cât timp temperatura raportată
  rămâne exact aceeași (unele TRV-uri măsoară rar). Dacă nici acestea nu se văd,
  calibrarea acelui TRV se oprește, offsetul rămâne la valoarea dinaintea acelor
  corecții și apare o alertă. Camera e apoi controlată ca fără calibrare.

Totul se ia de la capăt după o repornire a Home Assistant sau după ce setările
sunt salvate. Un offset ajuns la limită înainte de această verificare se pune o
dată pe 0 de mână: altfel nu se mai corectează nimic, deci nu e ce verifica. În
locul calibrării se poate folosi *Încălzire după senzorul camerei*.

**Ce entitate se alege.** Cu *Offset*, entitatea de calibrare a temperaturii
TRV-ului (de exemplu `number.dormitor_trv_local_temperature_calibration`). Cu
*Temperatură externă*, entitatea de temperatură externă a TRV-ului (de exemplu
`number.dormitor_trv_external_temperature_input`), **și** TRV-ul trebuie setat
s-o folosească: integrarea doar scrie temperatura, nu schimbă setarea proprie a
TRV-ului. La un Sonoff TRVZB (Zigbee2MQTT) e setarea *temperature_sensor_select*,
care trebuie pusă pe varianta externă; pe senzorul propriu, TRV-ul ignoră
valoarea scrisă. *Offset* nu cere nimic setat pe TRV, deci e varianta mai
simplă.

**Ocuparea camerei.** Funcționează doar când programul cere un nivel mai cald
decât `eco`: o cameră goală nu ajunge niciodată mai caldă decât ar fi după
program. Ultima prezență se păstrează la o repornire, deci o cameră goală
rămâne goală; cineva prezent imediat după o repornire contează pe loc, fără
*Revenire din eco după prezență de*.

**Ce fac senzorii de ocupare** (formularul *Ocupare*, doar cu senzori de
ocupare). Una din două, pentru fiecare cameră:

- **Lower when empty** (implicit, ca în versiunile anterioare): programul e
  pentru când e cineva în cameră, iar camera goală trece pe `eco`, ca mai sus.
- **Raise when occupied**: programul e pentru camera goală, iar cineva care
  stă în cameră o urcă la un nivel ales. Pentru o cameră folosită din când în
  când, de exemplu un birou folosit în unele seri.

Formularul următor cere doar întârzierile variantei alese. **Lower when empty**:

| Câmp | Implicit | Ce face |
| --- | --- | --- |
| Eco după lipsă de ocupare de | 30 min (1 – 720) | Cât trebuie să fie goală camera până trece pe `eco`. |
| Revenire din eco după prezență de | 0 min (0 – 60) | Cât trebuie să fie cineva prezent fără întrerupere până când o cameră aflată pe `eco` din lipsă de ocupare revine la program. 0 = imediat. O vizită mai scurtă lasă camera pe `eco`, iar numărătoarea reîncepe la următoarea prezență. |

**Raise when occupied**:

| Câmp | Implicit | Ce face |
| --- | --- | --- |
| Nivel când e ocupată | `home` | Nivelul camerei cât e cineva în ea. Peste un nivel din program la fel de cald sau mai cald nu se schimbă nimic. `away` nu e oferit. |
| Urcare după prezență de | 5 min (0 – 60) | Cât trebuie să fie cineva prezent fără întrerupere până la urcare. 0 = imediat. O vizită mai scurtă nu urcă camera. |
| Revenire la program după lipsă de prezență de | 30 min (1 – 720) | Cât trebuie să fie goală camera până revine la program. Se numără de când s-a stins ultimul senzor (sau a devenit indisponibil). |

Exemplu (valori alese): `eco` 21 °C, `sleep` 19 °C, `home` 22 °C; programul
pune biroul pe `eco` ziua și pe `sleep` noaptea; nivel `home`, 5 și 30 de
minute. Ziua biroul gol ține 21 °C; cine lucrează acolo 5 minute îl urcă la
22 °C. Noaptea ține 19 °C, iar aceleași 5 minute îl urcă la 22 °C. La 30 de
minute după ultima prezență revine la program.

Cu această variantă programul descrie camera goală, iar camera e urcată doar
când programul e mai rece decât nivelul ales. Un program care avea ziua `home`,
nivelul pentru cineva în cameră, nu urcă nimic ziua; pentru o cameră goală mai
rece ziua, în program se pune un nivel mai rece (aici `eco` de la 09:00).

Camera e urcată peste program, peste pornirea optimă și peste oprirea optimă:
cineva în cameră are prioritate față de coborârea din timp la `sleep` și față
de încălzirea din timp pentru un nivel mai rece decât cel ales. Încălzirea din
timp pentru un nivel mai cald se păstrează. Tot ce decide înaintea programului
are în continuare prioritate: fereastra, modificarea manuală, pauza, modurile,
vacanța, prezența (nimeni acasă sau doar în apropiere), persoanele care
folosesc camera, senzorii căzuți, o zi fără profil. Vremea caldă o oprește ca pe orice alt nivel, iar
ajustările de preț și solare se aplică nivelului urcat. O cameră urcată cere
căldură ca oricare alta: singură noaptea pornește sursa de căldură (dacă
*Camere necesare pentru pornirea sursei* nu cere mai multe). Nimic nu se
păstrează la o repornire: camera urmează programul până când cineva e din nou
prezent cât *Urcare după prezență de*. Decizia arată *Cameră ocupată: home
(program: sleep)*.

Se potrivește unei camere care se încălzește repede (aer condiționat,
convector, cameră mică). Cu calorifere lente sau încălzire în pardoseală, o
ședere scurtă se poate termina înainte să se încălzească camera.

## Pasul 6: Ferestre și alte surse de căldură

| Câmp | Ce se completează |
| --- | --- |
| **Senzori de fereastră** | Ferestrele și ușile camerei. Oricare deschisă = fereastră deschisă. |
| **Ferestre din alte camere** | Ferestre care răcesc și camera aceasta, de exemplu ușa de balcon din sufragerie pentru hol. |
| **Detectează ferestrele deschise din temperatură** | O scădere rapidă a temperaturii e tratată ca fereastră deschisă 15 minute. Util pentru camere fără senzori de fereastră. |
| **Alte dispozitive care încălzesc camera** | Dispozitive folosite de om pentru a încălzi camera, de exemplu un split (entități `climate`, nu dispozitive ale camerei). Cât unul încălzește, camera se retrage. Vezi [alt dispozitiv încălzește camera](09-ferestre-manual-siguranta.ro.md#alt-dispozitiv-încălzește-camera). |
| **Al doilea aparat** | Alt aparat pe care SHC îl comandă singur ca să încălzească această cameră: un aer condiționat, un radiator electric, un panou cu infraroșu (un termostat `climate` sau un releu). Folosit în locul încălzirii camerei după o condiție, sau ca ajutor. Gol = niciunul și nu se mai cere nimic. Vezi [al doilea aparat al camerei](08-sursa-si-energie.ro.md#al-doilea-aparat-al-camerei). |

Al doilea formular, **Ferestre: întârzieri și acțiune**:

| Câmp | Implicit | Ce face |
| --- | --- | --- |
| Întârziere la deschidere | 60 s (0 – 3600) | Cât trebuie să fie deschisă fereastra până reacționează încălzirea. Aerisirile mai scurte sunt ignorate. |
| Întârziere la închidere | 30 s (0 – 3600) | Cât se așteaptă după închidere până se încălzește din nou. |
| Când o fereastră e deschisă | Antiîngheț | *Antiîngheț* păstrează temperatura minimă. *Oprire* oprește încălzirea. |
| Scădere de temperatură | 1 °C (0,2 – 5) | Doar cu detectarea din temperatură: scăderea care contează ca fereastră deschisă. |
| În | 3 min (1 – 30) | Timpul în care trebuie să aibă loc scăderea. |

Exemplu cu valorile implicite ale detectării: dacă temperatura scade cu 1 °C în
3 minute, camera trece 15 minute pe acțiunea pentru fereastră deschisă.

Totul despre ferestre: [capitolul 9](09-ferestre-manual-siguranta.ro.md).

## Pasul 7: Program

| Câmp | Ce se completează |
| --- | --- |
| **Sursa programului** | *Program intern* (scris aici sau editat din card) sau *Helper Program* (un Schedule helper din Home Assistant decide între două niveluri). |
| **Pornire anticipată** | Pornește încălzirea mai devreme, ca nivelul următor să fie atins la timp. Viteza de încălzire se învață în câteva zile. |
| **Oprire anticipată** | Coboară nivelul mai devreme înaintea unui nivel mai rece, cât de devreme se poate răci camera fără să iasă din confortul nivelului curent. Apare doar dacă în opțiunile casei există o temperatură de afară (senzor sau meteo). |

Apoi, după sursă:

- **Program** (intern): textul programului, un profil pe rând, de exemplu
  `workday: 00:00 sleep, 06:00 home, 22:00 sleep`. E mai ușor de editat din
  card. Un program greșit dă eroarea *Program invalid*.
- **Helper Program**: *Helper Program* (entitatea `schedule`), *Nivel cât
  helperul e pornit* (implicit `home`) și *Nivel cât helperul e oprit*
  (implicit `sleep`).

Cu pornirea sau oprirea anticipată pornită apare **Pornire / oprire
anticipată**:

| Câmp | Implicit | Ce face |
| --- | --- | --- |
| Anticipare maximă | 120 min (10 – 1440, adică până la 24 h) | Pornirea anticipată nu începe niciodată mai devreme de atât. |
| Oprire anticipată maximă | 30 min (5 – 1440, adică până la 24 h) | Oprirea anticipată nu începe niciodată mai devreme de atât. Până se învață răcirea, nivelul mai jos începe exact atât de devreme. |
| Toleranța opririi anticipate | 0 (0 – 2 °C) | Doar pentru termostatele care raportează `hvac_action`, nu sunt Generic Thermostat și nu folosesc încălzirea după senzorul camerei: cât poate coborî camera sub nivelul curent înainte de schimbare. 0 = camera nu are voie să scadă sub nivel, deci se oprește mai devreme doar când e mai caldă decât nivelul. |

Detalii: [capitolul 4](04-program.ro.md) și
[capitolul 7](07-anticipare-si-invatare.ro.md).

## Pasul 7b: Al doilea aparat (doar cu unul)

Cu un **Al doilea aparat** ales la pasul 6, după program urmează:

1. **Al doilea aparat**: două comutatoare, *Folosește-l în loc, după o
   condiție* și *Folosește-l ca ajutor* (cel puțin unul). *În loc* nu e oferit
   pentru caloriferele simple.
2. **Al doilea aparat: cum e folosit**: doar câmpurile comutatoarelor alese
   (comanda unui termostat, condiția, timpul de comutare, gradele în plus,
   pragul ajutorului, ajutorul la pornirea optimă).
3. **Al doilea aparat: condiția**: doar când condiția cere o valoare (pragul
   de surplus, temperatura de afară, entitatea).

Toate câmpurile: [al doilea aparat al camerei](08-sursa-si-energie.ro.md#al-doilea-aparat-al-camerei).

## Pasul 8: Extra

| Câmp | Când apare | Ce face |
| --- | --- | --- |
| **Schimbare pe un termostat** | doar cu mai mult de un termostat | *Doar acel termostat* (implicit) sau *Toată camera*: o temperatură sau un preset de nivel pus pe un termostat se trimite tuturor ([capitolul 9](09-ferestre-manual-siguranta.ro.md#modificările-manuale)). |
| **Câștig solar** | doar cu o entitate meteo în opțiunile casei | Valoare negativă (de exemplu −1 °C, între −3 și 0) care coboară ținta cât e soare, pentru camerele care se încălzesc de la soare. 0 = oprit. |
| **Mișcarea robinetelor** | doar pentru TRV-uri care nu sunt comandate *Pornit / oprit* | Deschide TRV-urile complet 5 minute o dată pe săptămână, contra depunerilor, în orice mod (și vara). |

Cu mișcarea robinetelor pornită apare **Mișcarea robinetelor**: *Ziua*
(implicit duminică) și *Ora* (implicit 10:00; ideal când nu e nevoie de
căldură).

## Exemple complete

### Dormitor cu Generic Thermostat

1. *Cameră*: nume „Dormitor”, *Încălzită prin* Generic Thermostat.
2. *Dispozitive*: `climate.dormitor` (entitatea Generic Thermostat).
3. *Niveluri*: *Preset eco*.
4. *Senzori*: nimic (GT are deja senzorul lui).
5. *Ferestre*: senzorul ferestrei dormitorului.
6. *Program*: intern, cu pornire anticipată.

Temperaturile se schimbă în setările Generic Thermostat (presetările lui).

### Sufragerie cu două TRV-uri

1. *Încălzită prin* Alte termostate / TRV-uri.
2. *Dispozitive*: cele două TRV-uri, *Comandă* Temperatură.
3. *Termostat*: toleranța 0.
4. *Niveluri*: temperaturile (de exemplu `home` 21,5 °C).
5. *Senzori*: un senzor pe perete, *Calibrare TRV* Offset, apoi la detalii
   entitățile de offset ale celor două TRV-uri.
6. *Ferestre*: ușa de balcon.
7. *Program*: intern, cu pornire și oprire anticipată.
8. *Extra*: mișcarea robinetelor duminică la 10:00.

Cu TRV-uri, centrala trebuie să știe când să pornească: la opțiunile casei,
*Sursa de căldură*, se alege centrala sau releul ei
([capitolul 8](08-sursa-si-energie.ro.md)).

### Baie cu radiator electric pe o priză smart

1. *Încălzită prin* Comutator (releu).
2. *Dispozitive*: `switch.priza_baie`.
3. *Comandă pornit / oprit*: toleranțe 0,3 °C, timpi minimi 0 (implicit; un
   radiator electric nu are nevoie de ei).
4. *Niveluri*: de exemplu `home` 23 °C.
5. *Senzori*: senzorul de temperatură al băii (obligatoriu).

### Termostat smart cu preseturi proprii

1. *Încălzită prin* Alte termostate / TRV-uri, *Comandă* Preset.
2. *Niveluri*: pentru `home` presetul „Comfort” al termostatului, pentru
   `sleep` presetul „Night”, pentru `away` presetul „Away”; ce lipsește rămâne
   gol și se trimite ca temperatură.

## Entitățile unei camere

Fiecare cameră primește un dispozitiv cu entitățile ei: decizia, ținta,
temperatura camerei, următoarea schimbare, învățarea, timpul de încălzire,
fereastra, cererea de căldură, modificarea manuală, blocarea pentru copii și,
pentru camerele fără Generic Thermostat, temperaturile nivelurilor. Lista
completă: [capitolul 11](11-entitati-si-servicii.ro.md).
