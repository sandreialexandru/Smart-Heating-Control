# 10. Cardul

*[English](10-card.md) · [Cuprins](README.ro.md)*

Integrarea are un card Lovelace cu toate comenzile: casa, camerele, graficul,
programul editabil și detaliile. Aceleași camere, împreună cu programul
săptămânii, statisticile și istoricul, sunt și pe o pagină proprie în bara
laterală: [panoul SHC](13-panou.ro.md).

<p align="center"><img src="../images/card-demo.gif" alt="Cardul în folosire" width="400"><br><sub>▶️ <a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4">Tot videoclipul (34 s, MP4)</a> · date inventate</sub></p>

## Adăugarea cardului

Integrarea adaugă singură cardul la resursele dashboard-urilor (adresa
`/advanced_climate/smart-heating-control-card.js?v=<versiune>`, schimbată la
fiecare versiune, ca browserul și aplicația să încarce versiunea nouă). Cu
dashboard-uri în mod YAML adresa se adaugă manual ca resursă de tip `module`.

În dashboard: **Adaugă card → Smart Heating Control**. Are editor vizual. Fără
nicio opțiune arată toate casele și camerele:

```yaml
type: custom:smart-heating-control-card
```

## Opțiunile cardului

| Opțiune | Implicit | Ce face |
| --- | --- | --- |
| `title` | Încălzire | Titlul cardului (un text gol îl ascunde). |
| `show_title` | `true` | Titlul; *Afișează titlul* în editorul vizual. |
| `rooms` | toate | Lista senzorilor *Decizie* ai camerelor de arătat, în ordinea din card (în editorul vizual se trag de mânere). Fără ea se arată toate camerele, după nume. |
| `show_house` | `true` | Partea casei (mai jos). |
| `show_rooms` | `true` | Camerele. |
| `show_timeline` | `true` | Butonul **Grafic** al fiecărei camere (graficul se deschide cu el). |
| `show_quick_override` | `true` | *Setează temporar*. |
| `show_target_buttons` | `true` | Butoanele **+ / −** de lângă arcul unei camere deschise (și în panou); *+ / − lângă cerc* în editorul vizual. |
| `show_levels` | `true` | Temperaturile nivelurilor. |
| `show_details` | `true` | *Detaliile* camerei. |
| `show_schedule_editor` | `true` | Editorul programului. |
| `collapsed` | `false` | Camerele încep pliate (un rând: un arc mic, numele, timpul până la țintă, iconițele de stare, nivelul și ținta); camera se deschide atingând rândul. |
| `compact` | `false` | O placă pe cameră (numele, iconițele de stare, arc cu temperatura, nivel, țintă) și un rând pentru casă; se deschide la atingere. |
| `runtime_period` | `day` | Timpul de încălzire pe `day`, `week` sau `month` (perioade calendaristice, din statisticile pe termen lung); se schimbă și atingând valoarea în card. |

**Exemplu**: un card doar pentru dormitor, pliat, fără editorul de program:

```yaml
type: custom:smart-heating-control-card
title: Dormitor
show_house: false
rooms:
  - sensor.dormitor_decision
show_schedule_editor: false
collapsed: true
```

<p align="center"><img src="../images/card-compact.png" alt="Cardul compact: o placă pe cameră" width="380"></p>

## Partea casei

<p align="center"><img src="../images/card-hero.png" alt="Casa cu persoanele, modul și butoanele, o cameră deschisă și celelalte pliate" width="380"></p>

- **Flacăra** lângă prezență (mai jos) cât casa cere căldură; pâlpâie cât
  o cameră a casei chiar încălzește.
- **Titlul** e același în orice vedere: iconița și numele casei, prezența
  (Acasă / Aproape / Departe) și flacăra.
- **Prezența**, cu fiecare persoană ca un cerc (poza sau inițiala) în culoarea
  locului unde e: auriu acasă, verde aproape, gri departe.
- **Media temperaturii de afară** (pe orele din *Medie pe*), **sezonul**,
  **cererea de căldură** și **timpul de încălzire**, ca un tabel cu linii
  subțiri: două câte două pe un card îngust (trei pe rând fără timpul de
  încălzire), toate pe un rând pe unul lat. Sub cererea de căldură: de când,
  și **sursa de căldură** a casei, pornită sau oprită de când, sau cât o mai
  ține timpul minim pornit / oprit (*Centrala: ținută oprită încă 3 min*); la
  atingere se deschide.
- **Modul** (Auto / Plecat / Vacanță / Oprit / Vară), cel ales colorat cu
  culoarea de accent a temei.
- **Scenariile**, câte trei pe rând în aceleași butoane ca modurile (câte două
  când sunt două sau patru), cel activ colorat la fel (când casa are, vezi
  [capitolul 4](04-program.ro.md#scenarii)).
- **Sursa de căldură**, doar cu o sursă secundară: *Automat* (cu un criteriu)
  și cele două surse cu numele lor, cu sursa în uz deasupra și, cât Automat
  așteaptă, când se schimbă (vezi
  [capitolul 8](08-sursa-si-energie.ro.md#sursă-secundară)).
- Butoanele: **Pauză** și **Oaspeți** (pornit / oprit), **Vacanță**
  (deschide datele vacanței), apoi, mai mici, **Reevaluează** și **Anulează modificările** (anulează
  toate modificările manuale; nu se poate reveni, așa că prima atingere cere
  *Confirmi?* câteva secunde, iar a doua anulează); iconița e lângă nume, iar la cele mari, pe un card
  îngust, deasupra lui. Un buton rămâne colorat cât modul lui e pornit.
- **Cald afară**, cât încălzirea e oprită pentru că e cald, cu motivul (media
  măsurată sau prognoza) sau când prognoza lasă încălzirea să pornească
  ([capitolul 6](06-vreme.ro.md)). Nu apare unde nu are efect: modul Oprit sau
  Vară, în afara sezonului, în pauză.
- O **bandă de pauză** sus cât casa e în pauză, cu butonul **Reia**, și o
  **bandă de oaspeți** cât modul oaspeți e pornit, cu butonul **Oprește** (cu
  sfârșitul lui, când are unul; spune și când o vacanță sau modul Plecat
  așteaptă după oaspeți).
- Toate mesajele au aceeași formă: o bandă colorată, iconița într-un cerc,
  subiectul îngroșat și textul; chihlimbar pentru avertizări (pauză, *Cald
  afară*), verde-albăstrui pentru oaspeți, gri pentru informații (*Nu
  încălzește*, *Cald afară* anulat de prognoză). O bandă care deschide o
  entitate se termină cu o săgeată.
- În cardul compact, rândul pliat al casei arată persoanele, prezența
  (Acasă / Aproape / Departe), modul, temperatura de afară și o flacără cât
  există cerere de căldură.

## O cameră

Antetul arată numele și nivelul (de exemplu *Acasă*, cu un punct în culoarea
nivelului; decizia e la *Acum*), flacăra, insigna pentru fereastră deschisă și
*Risc de mucegai* (o picătură) cât e activă alerta de mucegai a camerei.
Camerele sunt neutre: culoarea nivelului e doar pe arc și pe linia țintei. O
cameră cu alertă e conturată: roșu când ceva nu funcționează (un dispozitiv, un
senzor sau sursa de căldură indisponibile, o temperatură neacceptată, un
program invalid, un nivel lipsă), chihlimbar pentru celelalte alerte.

O **flacără** arată căldura peste tot (casa, camera deschisă, rândul pliat,
placa compactă): un cerc gri conturat cât există cerere de căldură, dar sursa
de căldură nu merge încă (*Cere căldură*), unul plin, în culoarea căldurii, care
pâlpâie cât sursa de căldură chiar merge (*Încălzește*), cu o strălucire în jur
la casă și la camera deschisă; cuvintele apar la atingere sau la mouse.
Flacăra casei deschide *cererea de căldură*: Home Assistant arată de când.

O cameră pliată arată arcul și, sub nume, un rând: nivelul și ținta lui, apoi
timpul până la țintă cât camera încălzește, altfel următoarea schimbare (de
exemplu *Acasă 21.0° · Somn la 22:00*). Cât pornirea anticipată o încălzește, rândul
spune când e gata camera (*Acasă 21.0° · gata la 07:00*, mai târziu decât schimbarea
dacă așa estimează modelul învățat), cu o bară subțire dedesubt: cât a trecut din
timpul acesta. O cameră ținută de o fereastră deschisă, de alt dispozitiv care o
încălzește sau de un termostat pus manual pe răcire spune întâi motivul
(*Fereastră deschisă · 7.0°*). O alertă a camerei stă pe un rând al ei dedesubt, cu
numele ei (*Dispozitiv indisponibil*): cea mai gravă, cu *+1* când sunt mai multe; o
alertă a întregii case nu se repetă acolo. În dreapta iconițe rotunde mici, toate
de aceeași mărime: încălzire (flacără), alerte, fereastră deschisă, risc de
mucegai (o picătură, cât e activă alerta lui), modificare manuală și modul
oaspeți cât e pornit. O placă compactă arată aceleași iconițe, arcul, ținta sub
*Țintă*, același rând și nivelul sub arc; decizia apare când camera e
deschisă. Sub antet:

- un **arc** cu temperatura camerei și ținta sub ea; arcul e gol la antiîngheț
  și plin la temperatura maximă a camerei (doar arată temperatura, nu schimbă
  nimic), umplut până la temperatura de acum, marcată de un cerc gol; ținta e
  o linie de-a curmezișul arcului (valoarea ei apare la mouse): în culoarea
  nivelului ei, în culoarea textului la o modificare manuală și goală (doar
  conturul) în timpul unei porniri anticipate, când e nivelul care urmează;
  temperaturile tuturor nivelurilor sunt la *Niveluri*; la cel mult 0,3 °C (0,5 °F) de țintă arcul se oprește exact
  la țintă, cu cercul în jurul liniei ei;
- cât camera încălzește, cercul e în culoarea căldurii, cu un halou care iese
  din el pe arcul mare; cât camera nu are voie să încălzească (fereastră deschisă,
  pauză, modul *Oprit* sau *Vară*, în afara sezonului, cald afară) arcul e gri,
  iar sub temperatură apare motivul în locul țintei; o **săgeată** în deschiderea arcului (și pe arcurile
  mici) arată că camera se încălzește (↑) sau se răcește (↓): o schimbare de
  cel puțin 0,2 °C pe oră în ultimele 30 de minute, adică un pas al unui
  senzor obișnuit (0,1 °C) în 30 de minute; fără săgeată cât e stabilă sau nu
  se știe încă (atributul `temperature_trend` al senzorului *Decizie*);
- **+ / −** sub capetele arcului mare schimbă ținta cu 0,1° față de cea afișată,
  pentru orice cameră, indiferent ce pas acceptă dispozitivele ei (o rotunjesc
  la pasul lor). Valoarea nouă apare imediat și pulsează; la 2 secunde după
  ultima apăsare e trimisă ca modificare manuală (cu durata din *Modificări
  manuale* ale casei, ca *Setează temporar* fără ore) și pulsează până când
  camera o arată. Ținut apăsat, un buton repetă pasul (după o jumătate de
  secundă, 10 pași pe secundă). + apoi − înapoi la țintă nu trimite nimic. La
  antiîngheț sau la temperatura maximă a camerei, butonul capătului respectiv e
  estompat. Nu apar pe arcurile mici (camere pliate, plăci compacte), cât camera
  nu are voie să încălzească (arcul gri) sau e ținută la antiîngheț, nici cu
  `show_target_buttons: false`. *Blocare modificări* nu le oprește: blochează
  dispozitivele, nu cardul;
- lângă el, la **Acum**, **motivul** (în limba cardului), **timpul până la țintă** (de exemplu
  *~35 min*) sau, în timpul unei opriri anticipate, **temperatura estimată la
  schimbare** (*~21.5° la 22:00*), cum a ajuns o **pornire anticipată** la nivelul
  ei (devreme, cu o bifă, până la ora nivelului: *21.0° la 06:58, cu 2 min mai
  devreme*; cu întârziere, cât încă încălzește: *~8 min · în întârziere*, apoi
  simplu cât ține nivelul: *21.0° la 07:12, cu 12 min întârziere*), modul oaspeți cât e pornit, **După senzorul camerei** când e pornită pentru
  cameră și ce măsoară dispozitivul însuși când diferă de cameră (camerele cu
  TRV / dispozitive climate; o atingere deschide dispozitivul); la **Următor**, nivelul următor, temperatura lui și ora (de
  exemplu *Somn 18.5° la 22:00*);
- cu un [al doilea aparat](08-sursa-si-energie.ro.md#al-doilea-aparat-al-camerei),
  o etichetă sub **Acum** spune ce încălzește și de ce (*Încălzește cu AC ·
  surplus solar · 23 °C*, *AC ajută · mult sub țintă*, sau de ce încălzește
  camera deși e dorit al doilea aparat); o atingere deschide aparatul. Cu *În
  loc*, un rând de butoane sub arc: *Automat*, *Principal*, *Al doilea*.
  Timpul lui de încălzire e un rând în *Detalii*, sub al camerei, cu aceeași
  perioadă. O cameră strânsă și o dală arată o iconiță mică cât încălzește sau
  ajută;
- **Azi**: profilul zilei și, pe același rând, următoarea schimbare (*Următor
  22:00 → Sleep*), peste o bară a zilei programului (de la *Ziua programului începe
  la* a casei, de exemplu 00 → 24 sau 04 → 04), cu ora de acum. O zi fără profil
  arată *antiîngheț*, fără bară.
Cât există o modificare manuală, o bandă sub arc spune până când și de unde a
fost făcută, iar butonul **Automat**, primul din rândul de butoane, o anulează
(înapoi la automat). Dacă o cameră sub
țintă nu încălzește, o bandă spune de ce (*Nu încălzește: …*,
[capitolul 8](08-sursa-si-energie.ro.md#când-nu-încălzește-o-cameră-sub-țintă)).
Urmează **alertele** camerei și ale casei, într-o listă cu numărul lor: fiecare
cu un titlu (de exemplu *Senzor tăcut*), textul în limba cardului și, când e
despre o entitate, o săgeată; o atingere deschide entitatea.

Mai jos, butoanele (*Temporar* și *Program* mari, celelalte mai mici sub ele; unul e colorat doar cât e deschisă
secțiunea lui, cu culoarea de accent a temei, ca orice buton ales) deschid secțiunile **Temporar** (*Setează temporar*),
**Program**, **Grafic**, **Niveluri** (*Temperaturile nivelurilor*) și
**Detalii**, fiecare separat (pot fi deschise mai multe deodată);
butonul unei secțiuni deschise rămâne colorat. Butonul **Blocare** de lângă ele
pornește sau oprește blocarea modificărilor în cameră (colorat cât e pornită).
Graficul și secțiunile:

### Graficul

<p align="center"><img src="../images/card-chart.png" alt="Graficul: temperatura, ținta, încălzirea, temperatura de afară și temperatura prezisă" width="680"></p>

Se deschide cu butonul **Grafic** într-o fereastră peste dashboard, ca să aibă
loc (istoricul se încarcă doar atunci); câte o cameră pe rând. Se închide cu ✕,
cu un clic în afara ei, cu Esc și la trecerea pe altă pagină a dashboard-ului. Păstrează **7 zile** de istoric și
următoarele 12 ore și se deschide pe ultimele 24 de ore și următoarele 12:

- temperatura camerei;
- **temperatura prezisă** (punctat), după ce camera a învățat: modelul
  învățat al camerei (încălzire, curbă de temperatură, pierdere de căldură,
  soare, inerție) simulat minut cu minut după ținta planificată, cu prognoza
  orară. Încălzirea pornește și se oprește cum o face dispozitivul: Generic
  Thermostat după *cold* și *hot tolerance*, releele, controlul pornit / oprit
  și încălzirea după senzorul camerei după toleranțele la rece și la cald (și după inerția
  învățată, când e pornită), termostatele fără `hvac_action` după toleranțe. Linia urcă și coboară în
  jurul țintei, cum face camera în realitate. Termostatele și TRV-urile
  comandate prin temperatură sau preset care raportează `hvac_action` se
  reglează singure: pentru ele, ca și pentru un Generic Thermostat configurat
  în YAML (toleranțele lui nu se pot citi), linia ține ținta, iar încălzirea
  prevăzută e o singură perioadă mai deschisă („încălzește cât îi trebuie”);
- ținta, ca linie în trepte, colorată după nivel;
- nivelurile planificate;
- perioadele în care camera a încălzit, pe o bandă separată, iar înainte, mai
  deschis, perioadele în care încălzește predicția;
- o linie fină la fiecare miezul nopții, între zile;
- temperatura de afară pe banda ei, *Afară*, cu scara ei (măsurată, apoi prognoza orară punctat) și
  pragul de oprire ca linie punctată;
- **soarele** așteptat, ca o zonă galbenă discretă jos pe banda temperaturii
  de afară (de la deloc la soarele plin: la zenit pe cer senin), după ce
  camera a învățat că soarele o încălzește;
- următoarea pornire / oprire anticipată, ca perioadă umbrită;
- cu un *Senzor preț energie* sau un *Senzor surplus fotovoltaic* (vezi
  [capitolul 8](08-sursa-si-energie.ro.md#tariful-dinamic)), **energia** pe o
  bandă sus, până acum: prețul mare roșu, prețul mic verde (după *Preț mare de
  la* și *Preț mic până la*), surplusul PV galben (de la *Surplus de la*),
  fiecare senzor pe rândul lui. Căsuța cu valori dă prețul și surplusul din
  acel moment, în unitatea senzorului. Un senzor nu dă valori înainte, așa că
  banda se oprește la acum; istoricul vine din recorder (un senzor exclus din
  el nu arată nimic).

Fiecare element din legenda de sub grafic ascunde sau arată seria lui la
atingere (tăiat cât e ascuns); alegerea se păstrează în acest browser pentru
toate graficele.

Valorile se citesc cu mouse-ul, la atingere sau trăgând pe grafic, într-o
căsuță opacă (și la temele cu carduri transparente). Peste o perioadă de
încălzire, căsuța spune și cât a durat (*Încălzește · 42 min*), cât a durat
până acum dacă încă încălzește (*Încălzește · 18 min până acum*) și cât durează
încălzirea așteptată; pe telefon se mută în partea în care încape. Cât SHC a
ținut camera oprită (o fereastră setată să oprească, Summer, în afara
sezonului, vreme caldă), linia țintei se oprește și reîncepe la următoarea
țintă, în loc să ducă ultima țintă peste acel timp. Zoom cu butoanele (1h, 6h,
−, +), dublu clic, ciupire sau Ctrl + rotiță, de la 20 de minute până la cele 7
zile; **⤢** revine la ultimele 24 de ore și următoarele 12. Deplasarea prin
istoric se face trăgând fereastra din **bara de navigare** de sub grafic sau
derulând lateral (touchpad sau Shift + rotiță). Bara de navigare apare cât
timp mouse-ul e peste grafic sau cât timp un deget e pe el și încă puțin după,
apoi dispare.

Partea planificată arată ce se va întâmpla: programul; o modificare manuală cu
durată până la sfârșitul ei; o vacanță planificată până la preîncălzire; un
eveniment din calendar până la sfârșitul lui. O fereastră, antiînghețul sau
mișcarea robinetelor apar doar pentru acum. Modul Oprit / Vară, pauza, plecarea,
senzorii căzuți și *Cald afară* apar așa cum sunt acum, pe toată perioada.

### Următorul

Cât camera urmează programul, **Următorul** (în rândul de butoane al camerei) o
mută la nivelul următor de acum; textul de la trecerea mouse-ului spune care și
când. Cât e mutat, butonul apare pornit și încă o apăsare revine (la fel **Automat**,
împreună cu modificările manuale); motivul spune *mutat de la* ora schimbării. Vezi [capitolul 4](04-program.ro.md#următorul-acum).

### Setează temporar

<p align="center"><img src="../images/card-light.png" alt="O modificare manuală cu Setează temporar deschis, temă deschisă" width="380"></p>

Se pune un nivel sau o temperatură pentru un număr de ore: *[21] °C pentru [2] h
[Setează]*. Orele se scriu întâi, apoi se apasă un nivel sau *Setează*. Temperatura se scrie (orice valoare, de exemplu 22,5). Ore goale =
regula configurată pentru modificările manuale. Doar orele, cu temperatura
goală, schimbă cât mai ține modificarea manuală de acum, socotit de acum (de
exemplu încă 3 h); fără o modificare manuală, cardul spune asta. O modificare
manuală cu sfârșit arată cât mai are, de exemplu *până la 15:10 · încă 1 h 30
min* (în pași de 5 minute peste o oră). **Automat** o încheie.

Din automatizări se face același lucru cu acțiunea
[`advanced_climate.set_override`](11-entitati-si-servicii.ro.md#advanced_climateset_override).

### Niveluri

Temperaturile nivelurilor (camerele fără Generic Thermostat) și temperatura
fixă pentru *aproape*. Se schimbă direct din card, între antiîngheț și maxim.

### Program

Fiecare profil cu zilele lui și un comutator pornit / oprit:

- **orele de început** se trag pe bara zilei, în pași de 5 minute, sau se scriu
  (ori se aleg) în câmpul de oră al fiecărui rând: bara se actualizează imediat,
  iar rândurile se reordonează când ieșiți din câmp;
- **nivelul** fiecărei ore se alege din lista de lângă ea;
- **zilele** se aleg în editor (toate, lucrătoare, weekend, zile anume);
- un profil se poate **copia** peste altul;
- tot programul (fiecare profil cu zilele lui) se poate **copia în alte camere**
  ale casei, cu *Copiază în alte camere*: camerele alese îl primesc în locul
  programului lor (camerele care urmează un helper de program nu apar);
- cardul avertizează înainte ca pornirea sau oprirea unui profil să lase
  zile fără profil (care ar rămâne pe antiîngheț).

### Detalii

<p align="center"><img src="../images/card-details.png" alt="Detaliile camerei cu ce a învățat camera" width="380"></p>

Mai întâi alertele camerei și ale casei. Apoi grupuri, fiecare cu titlul lui
și câte un rând pentru fiecare valoare (numele în stânga, valoarea în
dreapta), câte două grupuri alăturate când cardul e destul de lat:

- **Temperaturi**: camera, ținta, presetul termostatului, **umiditatea** (cu
  senzor de umiditate: a aerului și la peretele cel mai rece, marcată *risc de
  mucegai* de la 80 %), ajustările, când există, temperaturile nivelurilor;
- **Încălzire**: de când camera cere căldură (*Da · de la 21:40 (25 min)*) și
  încălzește, sau de când s-a oprit; cât încălzește, cu cât s-a încălzit camera
  de la pornire și de la ce temperatură (*+0.2° · de la 22.2°*; poate fi puțin
  sub zero până ajunge căldura în cameră); timpul de încălzire;
- **Program**: următoarea pornire / oprire anticipată;
- **Învățare**: starea ei (*învățat*, cu eroarea obișnuită a modelului, sau,
  în timpul învățării, două bare cu orele văzute cu și fără încălzire din cele
  4 necesare, cu valoarea implicită dedesubt), cu butonul **Resetează** în
  titlul grupului (cu un al doilea clic pentru confirmare); după ce s-a
  învățat, câte un rând pentru
  **viteza de încălzire** (minutele pe grad acum, de exemplu *45 min/°C*), **inerție**
  (de exemplu *30 min* sau *15 / 45 min* când căldura pleacă mai încet decât
  vine), **curba de temperatură** (de exemplu *+0.050 °C/h
  pentru fiecare °C mai frig afară* sau *fără*), **soare** (după ce s-a
  învățat) și **pierderea de căldură** (cât de repede scade camera acum); sub
  ele **Încălzirea**: modelul învățat desenat de la temperatura de acum, la
  temperatura de afară de acum, cu încălzirea pornind cu caloriferele reci
  (timpii până la +1°, +2° și +3°) și, punctat, ce face camera după ce
  încălzirea se oprește după încălzire deplină;
- **Dispozitive**: fiecare entitate a camerei (termostate, relee, senzori de
  temperatură și umiditate, ferestre, ocupare, calibrare) cu rolul ei și
  starea de acum (*20.4° → 21.0° încălzește*, *deschisă*, *55 %*); una
  *indisponibilă*, *necunoscută* sau care *nu există* e marcată. La atingere
  se deschide fereastra ei.

La o modificare manuală, cardul arată unde a fost făcută (card / serviciu sau pe
dispozitiv), până când, *se aplică după: …* sau *revine după: …*.

Aproape orice valoare, stare sau insignă deschide la atingere fereastra cu
detaliile entității.

## Lumina camerei

Cu *Lumina camerelor* pornită în opțiunile casei ([Afișare în panou și în
card](02-instalare-si-casa.ro.md#afișare-în-panou-și-în-card)), o cameră deschisă are o lumină în colțul dreapta sus,
care arată dintr-o privire cât de cald e **pentru camera respectivă**:

- albastră la cel mai rece nivel folosit de cameră sau sub el;
- un alb discret la jumătatea dintre cel mai rece și cel mai cald nivel;
- portocalie la cel mai cald nivel folosit sau peste el.

Între ele, albul trece treptat în albastru sau în portocaliu. Se iau în calcul
nivelurile din programul camerei și *eco*; *away* nu intră, pentru că e nivelul
casei goale. Cu un calendar al casei contează toate nivelurile, în afară de *away*.

**Exemplu.** O cameră care folosește eco 17°, sleep 18°, home 21° și comfort 22° are
albul la 19,5° (jumătatea dintre 17° și 22°). La 18° lumina e 60% albastră și 40%
albă, la 20° e 20% portocalie și 80% albă, iar la 21° e 60% portocalie și 40% albă.

Capetele sunt nivelurile camerei, deci 20° poate fi cald într-un dormitor și răcoare
într-o baie. Lumina urmează temperatura camerei, nu ținta: se schimbă pe măsură ce
camera se încălzește sau se răcește. Nu apare fără temperatură sau fără două
niveluri diferite, la camerele pliate sau la casă. Implicit e oprită și e aceeași în
toate cardurile și în panou.

## Poza camerei

O cameră deschisă poate arăta în același colț și o poză. Cu lumina camerelor
pornită, poza îi ia culoarea: mai caldă într-o cameră caldă, mai rece într-una
rece. Cu lumina oprită își păstrează culorile.

Se alege în setările camerei, la *Poză* ([Camere](03-camere.ro.md)). Implicit e
*Fără poză*. Acestea vin cu integrarea:

![Pozele camerelor](../images/room-pictures.jpg)

În ordine: dormitor, living, sufragerie, bucătărie, baie, camera copilului, birou,
hol, spălătorie sau cameră tehnică, garaj sau atelier, altă cameră.

*Din Media* cere, la pasul următor, o imagine din Media din Home Assistant, unde se
pot încărca și poze proprii. Fișierul rămâne acolo:

- cel mult 1 MB, pentru că cardul o încarcă așa cum este, și pe telefon, departe de
  casă. Ajung cam 700 de pixeli lățime (dublul lățimii la care se afișează, pentru
  ecranele fine); cele ale integrării au între 30 și 45 KB;
- un fișier JPEG, PNG, WebP, AVIF, GIF sau SVG. O poză HEIC, o cameră video sau o
  imagine de pe alt server e refuzată;
- dacă e mutată sau ștearsă, camera apare fără poză.

## Culorile

Cardul și [panoul](13-panou.ro.md) urmează tema Home Assistant: textul,
liniile, fundalurile, accentul și modul luminos sau întunecat. Culorile care au
un sens (căldura, nivelurile, aproape și oaspeții, avertizările) au valori
implicite proprii, iar o temă le poate schimba cu variabilele `shc-*` din
[shc-theme.yaml](../shc-theme.yaml), unde apar cu valorile implicite:

- `shc-heat-color`: inelul, flacăra și barele de încălzire cât camera se încălzește;
- `shc-level-comfort`, `shc-level-home`, `shc-level-activity`, `shc-level-eco`,
  `shc-level-sleep`, `shc-level-away`, `shc-level-frost`: nivelurile, pe arc, în
  grafic, în program și în săptămână;
- `shc-light-cold`, `shc-light-home`, `shc-light-warm`: lumina camerei (rece, la jumătate, caldă);
- `shc-accent-color`: butoanele alese (implicit accentul temei);
- `shc-teal-color`, `shc-blue-color`, `shc-warning-color`, `shc-error-color`,
  `shc-ok-color`, `shc-outdoor-color`, `shc-sun-color`: aproape și oaspeții,
  vacanța, avertizările, erorile, veștile bune, temperatura de afară și soarele.

Cele de schimbat se copiază într-o temă proprie (`themes:` din
`configuration.yaml`), cu valorile dorite (orice culoare CSS), apoi se reîncarcă
temele; celelalte rămân la valorile implicite. Fără o temă care le setează nu se
schimbă nimic.

**Exemplu.** Căldura în roșu și nivelul acasă în portocaliu:

```yaml
Tema mea:
  shc-heat-color: "#e03131"
  shc-level-home: "#f08c00"
```

## Mișcarea

Se mișcă doar ce se schimbă: o temperatură sau o țintă nouă mută arcul, cercul
și cifra la noua valoare, iar lumina camerei la noua ei culoare; un grafic se desenează de la stânga când se deschide;
flacăra pâlpâie și un halou iese din cercul arcului cât camera încălzește. Cu
*mișcare redusă* setată în sistem, sau cât cardul nu e pe ecran, nu se mișcă
nimic.

## Orele

Orele (grafic, bara programului, până când, datele vacanței) urmează setarea
*Fus orar* din profilul utilizatorului Home Assistant: al dispozitivului sau al
serverului, dacă acesta e ales. Datele vacanței se trimit cu fusul orar, ca să însemne același
moment pe server.

## Limba

Cardul e în engleză, română, germană, olandeză, franceză, italiană, spaniolă, suedeză, daneză, rusă,
maghiară, cehă, poloneză și ucraineană,
după limba Home Assistant (o altă limbă arată engleza). Motivul deciziei și
numele ajustărilor sunt traduse (senzorul *Decizie* le are ca `reason_key` și
`reason_params`; `reason` rămâne textul în engleză).
