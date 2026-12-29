# Smart Heating Control – specificație

[English](SPEC.md) | **Română**

*Ghidul pas cu pas pentru fiecare setare: [guide/README.ro.md](guide/README.ro.md).*

Smart Heating Control calculează **o țintă pentru fiecare cameră** din program,
prezență, ferestre, vreme și modificări manuale, și o aplică dispozitivelor de
încălzire. Totul se configurează din interfață (config flow, options flow și
subintrările camerelor); nu e nevoie de YAML.

Integrarea este construită în jurul **Generic Thermostat (GT)**: folosește
aceleași nume de preseturi și nu schimbă niciodată felul în care funcționează
GT – doar alege presetul potrivit. Sunt acceptate și camere încălzite de alte
termostate, TRV-uri sau relee simple.

## Principii

- **O decizie pentru fiecare cameră, recalculată continuu.** Orice schimbare
  relevantă (persoană, zonă, fereastră, oră, vreme) declanșează o reevaluare,
  nu doar începutul unui interval. O verificare periodică (implicit la 5
  minute) prinde orice a scăpat.
- **O ierarhie a regulilor fixă și explicită** (secțiunea 12), ca două reguli
  să nu se contrazică niciodată.
- **Fiecare decizie are un motiv vizibil**: senzorul *Decizie* al camerei
  arată regula câștigătoare și un text care o explică.
- **Starea se păstrează la repornire**: modificările manuale, vacanța,
  modelul termic învățat al fiecărei camere.
- **Valori implicite sigure**: fără configurare suplimentară integrarea nu
  poate nici lăsa casa să înghețe, nici s-o supraîncălzească.
- **Opțiunile avansate sunt opționale** și rămân oprite până sunt activate.

## 1. Ce se controlează

Unitatea este **camera** (zona de încălzire). Configurarea are două niveluri: o
intrare pentru **casă** (persoane, zone, modul global, setări comune) și o
**subintrare de cameră** pentru fiecare cameră (dispozitive, senzori, ferestre,
program).

| Opțiune | Implicit | Descriere |
| --- | --- | --- |
| Unitatea de temperatură | unitatea Home Assistant | °C sau °F pentru fiecare casă, aleasă prima la configurare și schimbată cu *Reconfigurează* (valorile sunt convertite). Intern totul se păstrează în °C; fiecare dispozitiv e citit și comandat în unitatea lui, așa că unitatea casei poate fi diferită de cea a Home Assistant |
| Încălzit de | Generic Thermostat | Generic Thermostat, alte entități `climate` (TRV-uri, termostate) sau relee `switch` / `input_boolean` |
| Comanda (alte termostate) | temperatură | Temperatură / preset / pornit-oprit prin `hvac_mode` |
| Încălzește după senzorul camerei | oprită | Doar cu comanda temperatură. Cererea de căldură vine de la senzorii camerei (obligatorii), cu toleranțele la rece și la cald; cât durează, TRV-urile primesc temperatura cât încălzește (gol = maximul casei; niciodată sub țintă, niciodată peste maximul casei sau al TRV-urilor), altfel ținta. Se aplică la orice cerere de căldură, inclusiv antiînghețul; nu la mișcarea robinetelor sau la dispozitivele oprite. O pauză aduce o temperatură mai mare rămasă pe TRV-uri înapoi la țintă o dată |
| Senzori externi de temperatură | niciunul | Nu la Generic Thermostat (reglează după propriul senzor; salvarea formularului camerei scoate unul ales înainte). Folosiți în locul senzorului dispozitivului; mai mulți senzori → medie, minim sau mediană |
| Senzor de umiditate | niciunul | Doar pentru alerta de risc de mucegai (și la Generic Thermostat); unul care măsoară afară e refuzat (pe dispozitivul entității meteo sau pe cel al senzorului exterior când acesta nu are alt senzor de temperatură) |
| Calibrare TRV | oprită | Offset calculat din senzorul extern sau temperatura externă scrisă în intrarea TRV-ului (în unitatea entității TRV), de la un pas al entității (cu o mică toleranță pentru virgula mobilă) și din nou neschimbată la fiecare 30 min (un Sonoff TRVZB revine la senzorul lui după circa 120 min fără valoare). Offset: cel puțin 3 corecții la rând (sau limita) care nu au mutat temperatura raportată mai aproape de schimbarea offsetului decât de zero, împreună ≥ 1 °C, pornesc o probă: offsetul revine la valoarea dinaintea lor; orice raport care îl urmează încheie proba (funcționează, corectat imediat, fără altă probă până la reîncărcarea camerei); după 3 mutări nevăzute (înapoi, la loc, înapoi; ≥ 10 min fiecare, până la 60 min cât citirea e exact aceeași) calibrarea acelui TRV se oprește la offsetul de la început, alerta *calibration_ignored* |
| Cererea de căldură | `hvac_action` | Termostatele fără `hvac_action` sunt tratate ca releele: se consideră că încălzesc de la toleranța la rece sub temperatura setată până la toleranța la cald peste ea, iar oprirea anticipată folosește toleranța la rece ca toleranță; toleranțele se cer când un termostat nu raportează `hvac_action` sau e indisponibil la configurare |
| Sursa de căldură | niciuna | Centrala (sau releul care pornește sursa de căldură) când camerele nu o pot porni singure (TRV-uri, robinete de zonă); pornită când destule camere cer căldură (cu timpi minimi de pornire / oprire). Nu se oferă când zona întregii case e Generic Thermostat sau releu (ea pornește singură centrala; salvarea formularului scoate o sursă salvată înainte). O sursă de tip `climate` merge cât `hvac_action` e heating, când îl raportează |
| Încălzire | sursa de căldură pornită | O cameră încălzește (învățare, timp de încălzire) doar cât merge sursa ei: GT încălzește, releul e pornit, termostatul on / off încălzește (`hvac_action`, după ce a raportat o dată că încălzește; altfel pornit) și, când e setată, și *Sursa de căldură*; cu TRV-uri și fără sursă, cererea TRV-ului. Cât timp starea sursei e necunoscută nu se folosește niciun episod. Cu TRV-uri și o centrală pornită de un termostat din afara Home Assistant învățarea nu e sigură |
| Camere necesare | 1 | Câte camere trebuie să ceară căldură ca să pornească sursa de căldură. Are prioritate față de pornirea anticipată: cu mai mult de 1, o cameră aflată în pornire anticipată așteaptă până cer căldură destule camere, deci poate ajunge la țintă mai târziu |
| Ține deschis ultimul TRV | oprit (doar cu o sursă de căldură și o cameră cu TRV-uri a ei) | Când nu mai cere căldură nicio cameră, TRV-urile ultimei camere care a cerut (cea mai departe sub țintă când se opresc mai multe deodată; doar camere cu TRV ale sursei casei) primesc maximul camerei (în limita maximului TRV-ului; Pornit / oprit: pornit; Preset: acea temperatură, apoi din nou presetul), ca restul de căldură să aibă pe unde trece; între timp camera nu cere căldură, își păstrează ținta regulii (motivul *keep_open*) și învățarea ei sare peste acel timp. Se termină când cere altă cameră, o regulă mai puternică preia camera (fereastră, modificare manuală, pauză, Oprit / Vară, în afara sezonului, cald afară, mișcarea robinetelor, o zi fără profil) sau camera coboară la ținta minus histerezisul |
| Se încălzește de la sursa de căldură a casei | pornit (pe cameră, doar cu o sursă de căldură) | Oprit pentru o cameră cu încălzirea ei (electric, pompă de căldură): nu pornește sursa, nu contează la camerele necesare și încălzește cât merge propriul dispozitiv |
| Poate porni sursa de căldură a casei | pornit (pe cameră, doar pentru o cameră a sursei) | Oprit (doar cu o sursă de căldură, niciodată zona întregii case): o cameră secundară; cererea ei nu pornește sursa și nu se numără la camerele necesare (antiînghețul o pornește totuși), nu e niciodată camera rece a alertei de diferență între camere, încălzește doar cât sursa merge pentru alte camere (motivul *secondary*) și cererea ei nu oprește camera ținută deschisă |
| Se încălzește la ocazie | oprit (pe cameră, TRV-uri sau relee ale sursei) | Cât sursa merge pentru alte camere, o cameră sub țintă cu mai puțin decât toleranța la rece (care încă nu cere) primește TRV-urile deschise (maximul camerei, ca la ținerea deschisă) sau releul pornit, până la țintă (motivul *top_up*); între timp nu cere căldură (nu pornește și nu ține sursa, nu se numără la camerele necesare), doar cu circuitul deja deschis, nu peste o modificare manuală, fereastră, pauză, modul Oprit / Vară, cald afară sau oprirea optimă; învățarea sare peste acest timp; odată încălzită la ocazie până la țintă, nu mai e încălzită la ocazie până nu coboară cu toată toleranța la rece (atunci cere ea) sau până nu i se schimbă ținta (ajunsă la țintă prin încălzirea ei proprie nu contează); după aceea un TRV care încă încălzește în toleranța la rece nu cere căldură; și pentru o cameră secundară, care atunci prinde căldura cât sursa merge pentru alte camere |
| Releele circuitelor | niciunul | Releele pompelor sau ale ventilelor de zonă ale circuitelor de încălzire; o cameră a sursei își alege unul (*Circuit*). Fără sursă de căldură (ventile de zonă legate prin fir la centrală, care o pornesc singure): orice cameră își poate alege unul, iar releul e pornit cât o cameră a lui cere căldură (sau pentru antiîngheț) și oprit imediat ce nu mai cere niciuna; *Camere necesare*, camerele secundare și timpii minimi nu se aplică. Releul e pornit înainte ca sursa să pornească pentru o cameră a lui (nu pentru o cameră care așteaptă camerele necesare, nici pentru o cameră secundară; antiînghețul da) și oprit după ce sursa se oprește, sau imediat cât alt circuit ține sursa pornită. Sursa nu pornește pentru o cameră cu circuitul oprit sau indisponibil. În pauză releele nu sunt comutate, cu excepția antiînghețului (se opresc din nou doar cele pornite pentru el). Un releu indisponibil mai mult decât timpul alertei e o alertă importantă (*circuit_unavailable*) |
| Alertă diferență între camere | oprită | Alertă când o cameră rămâne sub țintă în timp ce altele sunt calde (la opțiunile Alerte, doar cu mai multe camere) |

## 2. Niveluri (preseturi)

Integrarea folosește **numele de preseturi ale Generic Thermostat**, fiecare cu
un rol fix în reguli:

| Preset | Se aplică automat când |
| --- | --- |
| `home` | Cineva e acasă și programul spune `home` |
| `sleep` | Intervalul de somn din program, cu cineva acasă |
| `eco` | Nimeni acasă, cel puțin o persoană în zona apropiată |
| `away` | Toată lumea în afara zonelor apropiate, sau vacanță |
| `comfort`, `activity` | Fără rol automat în reguli |
| `min_temp` al GT (nu e preset) | Antiîngheț: fereastră deschisă, mod Oprit |

Toate preseturile GT rămân disponibile ca preseturi: pot fi alese manual sau
folosite în program. Integrarea doar alege presetul; nu schimbă nicio funcție a
GT.

Alegerile pentru *aproape* se oferă doar când casa are zone apropiate. Pentru
*aproape* implicit este presetul `eco`. În locul presetului se poate
configura o **temperatură fixă**; integrarea o trimite la GT, care trece singur
pe presetul `none`. Cu *Nu peste program* (pe cameră, nebifat implicit) se aplică
cea mai mică dintre nivelul / temperatura pentru aproape și program, ca în oraș
noaptea să nu se încălzească mai mult decât acasă.

Fără Generic Thermostat rolurile din reguli rămân aceleași, iar setările camerei
depind de comandă:

| Comandă | Nivelurile în setările camerei |
| --- | --- |
| Preset | Fiecare nivel alege unul dintre **preseturile termostatului** (citite de pe dispozitiv). Termostatul păstrează acea temperatură; integrarea o învață pentru afișare. Un nivel fără preset e atins trimițând temperatura lui; un dispozitiv rămas pe presetul altui nivel (de exemplu `away` după vacanță) e trecut întâi pe `none`, dacă îl are. Un dispozitiv care își păstrează presetul când primește o temperatură (fereastră, fără `off`) primește apoi din nou presetul, cu temperatura cunoscută pentru el. Modul hvac nu se schimbă (preseturile pot cere `auto`). |
| Temperatură | **Nume** configurabile și o **temperatură** pentru fiecare nivel; temperatura e trimisă dispozitivului. Un dispozitiv pe `auto` (programul lui) care are `heat` e trecut pe `heat` după ce ține temperatura trimisă și a rămas pe `auto` (unul care iese singur din `auto` nu primește nicio comandă de mod; o revenire pe `auto` care nu e aleasă în Home Assistant de un utilizator nu e modificare manuală, ținta e trimisă din nou, iar unul care a revenit de două ori, de fiecare dată în ora de după ce a fost trecut pe `heat`, e lăsat pe `auto` până la reconfigurarea camerei); unul care are doar `auto` rămâne pe el. Un dispozitiv pe presetul programului lui (`schedule`, `auto`, `program`, `programme`, `timer`) care are un preset `manual` e trecut pe `manual` la fel, și înainte să fi preluat temperatura (unele o refuză cât sunt pe program). |
| Pornit / oprit (`hvac_mode`) | **Nume** configurabile și o **temperatură** pentru fiecare nivel; preseturile dispozitivului nu se folosesc, integrarea îl pornește și îl oprește în jurul temperaturii nivelului. |

Temperaturile din setările camerei se pot schimba și mai târziu din card sau din
entitățile număr (câte una pentru fiecare nivel controlat de integrare). Se
setează între antiînghețul și temperatura maximă ale casei.

## 3. Program

Programul spune ce nivel se dorește cât timp cineva e acasă. Prezența și
celelalte reguli îl pot coborî, dar niciodată ridica.

```
workday: 00:00 sleep, 06:00 home, 22:00 sleep
weekend: 00:00 sleep, 08:00 home, 23:00 sleep
fri:     00:00 sleep, 06:00 home, 23:30 sleep
home_office: 00:00 sleep, 07:00 comfort, 23:00 sleep
```

| Opțiune | Implicit | Descriere |
| --- | --- | --- |
| Profiluri | workday + weekend | Orice nume; fiecare cu zilele lui (toate, zile lucrătoare, weekend și sărbători sau zile anume) și pornit / oprit, setate din card. Profilurile active nu se suprapun (zilele anume doar între ele) |
| Alegerea profilului | auto | Eveniment de calendar → profilul activ al zilei → profilul activ al zilelor lucrătoare / weekendului → profilul activ pentru toate zilele → niciunul: protecție la îngheț, cu alertă |
| Zile lucrătoare | integrarea Workday | Sărbătorile vin din integrarea Workday (inclusiv zilele viitoare) |
| Calendar | niciunul | Un eveniment cu numele unui profil alege acel profil pentru toată ziua din program din care acoperă o parte (azi și următoarele 7 zile la fel; citit de la începutul zilei de azi, în fiecare oră și când calendarul se schimbă); numele unui preset alege acel nivel cât durează evenimentul |
| Sursa programului | intern | Program intern sau un **Schedule helper** existent în HA |
| Pornire anticipată | oprită | Începe încălzirea mai devreme, ca nivelul următor să fie atins la timp |
| Modelul învățat | activ cu pornirea / oprirea anticipată | Pe cameră: creștere pe oră = (h − c × afară) × q − k × (cameră − afară) + s × soare (c: curba de temperatură; soare: sin(înălțimea soarelui din oră și locația din Home Assistant) × (1 − 0,75 × acoperirea cu nori^3,4), acoperirea din `cloud_coverage` al entității meteo sau altfel din starea ei, orară din prognoză pentru predicții), q urmând pornirea / oprirea încălzirii cu inerția τ (dq/dt = (u − q) ÷ τ). h, c, k și s: metoda ponderată a celor mai mici pătrate cu o ecuație la fiecare 30 de minute de măsurători (cu sau fără încălzire), intervalele mai vechi înjumătățite la fiecare 7 zile, ponderi Huber peste 2,5 × eroarea obișnuită de predicție (după 10 intervale), o tragere foarte mică spre valoarea implicită; o pierdere negativă → 0 și restul potrivit din nou; curba doar după ce intervalele cu încălzire au o abatere standard a temperaturii de afară de cel puțin 1 °C, și 0 când n-ar mai lăsa încălzire la −20 sau 20 °C; s doar cu entitate meteo, după ce suma pătratelor semnalului solar mediu e cel puțin 1 și s e pozitiv și la cel puțin 5 erori standard de 0, altfel 0. τ: cel dintre 0 / 10 / 20 / 30 / 45 / 60 / 90 / 120 / 180 / 240 min cu cea mai mică eroare de predicție. Intervale nefolosite: senzor de fereastră sau ușă deschis, starea sursei de căldură necunoscută, exercițiul robinetelor, temperatura de afară necunoscută la o casă care o are, norii necunoscuți ziua la o casă cu entitate meteo, citiri la peste 20 min distanță, în afara sezonului rece (modurile Oprit sau Vară, în afara sezonului). Se folosește după 8 intervale cu încălzire (q mediu ≥ 0,5) și 8 fără (q mediu ≤ 0,2); până atunci 60 de minute pe grad, fără inerție. Fără sursă de temperatură de afară pierderea e o constantă (°C pe oră) și nu există curbă; adăugarea sau eliminarea sursei duce la o învățare de la început. Predicțiile: simulare minut cu minut, cel mult 24 h. Învățarea salvată înainte de 2.6 (episoade) se pierde; cea din versiunile beta 2.6.0 se păstrează, cu s de la 0 |
| Pornire anticipată maximă | 2 h (10 min – 24 h) | Limita pornirii anticipate. Odată începută, pornirea anticipată continuă până la schimbare (celelalte reguli o pot suprascrie) |
| Toleranța opririi anticipate | GT: cold tolerance; relee, încălzirea după senzorul camerei și termostate fără `hvac_action`: toleranța la rece; altele: 0 | Confortul păstrat de oprirea anticipată: cât poate coborî camera sub nivelul curent înainte de schimbare |
| Oprire anticipată maximă | 30 min (5 min – 24 h) | Limita opririi anticipate; până se învață modelul, nivelul mai mic începe cu atât mai devreme |
| Temperatura de afară pentru pornirea / oprirea anticipată | automat | Cu prognoză orară a entității meteo: media ponderată în timp a prognozei din perioada în care rulează pornirea / oprirea (fiecare valoare e valabilă pentru ora ei, valoarea măsurată până la următoarea oră din prognoză), recalculată de 3 ori pornind de la perioada găsită înainte; fără o prognoză care acoperă perioada: temperatura de afară de acum. Prognoza se citește la fiecare 30 de minute când o folosește pragul după prognoză sau o cameră cu pornire / oprire anticipată |
| Oprire anticipată | oprită | Are nevoie de o temperatură de afară (senzor sau meteo; fără ea valorile de afară salvate se șterg). Coboară nivelul cât de devreme se poate răci camera rămânând în confortul nivelului curent (toleranța de mai sus); răcirea se învață din perioadele fără cerere de căldură, ca un coeficient al diferenței interior / exterior; limitată de un maxim; continuă odată începută și se anulează (nivelul curent până la schimbare) dacă camera coboară sub confort |
| Începutul zilei | 00:00 | Pentru ture de noapte: când se schimbă ziua programului |

## 4. Prezență

Prezența casei are trei stări: **acasă / aproape / departe**, plus ocuparea
opțională a fiecărei camere.

| Opțiune | Implicit | Descriere |
| --- | --- | --- |
| Persoane | – | Ce entități `person` contează |
| Regula pentru acasă | cel puțin una | „Cel puțin una” sau „toată lumea” acasă |
| Zone apropiate | niciuna | Zone (de exemplu București) în care starea casei e *aproape* în loc de *departe* |
| Zone din interiorul unei zone apropiate | automat | O zonă din oraș (de exemplu Birou) contează și ea ca aproape, calculat după coordonate |
| Proximity | oprit | Distanță și direcție; preîncălzire doar când cineva vine spre casă |
| Prag de sosire | 10 km sau 20 min | Distanța sau timpul de drum de la care începe preîncălzirea |
| Întârziere la plecare | 10 min | Așteptare înainte ca starea casei să se schimbe după plecarea ultimei persoane |
| Întârziere la sosire | 0 min | Așteptare înainte ca cineva să fie considerat sosit |
| Senzori de prezență | niciunul | mmWave / mișcare / comutatoare țin starea casei *acasă* |
| Ocuparea camerei | oprită | Camera trece pe eco după X minute fără ocupare (implicit 30); revine la program după Y minute de prezență fără întrerupere (implicit 0 = imediat; o prezență mai scurtă păstrează eco, iar numărătoarea reîncepe); cât casa e plecată (departe, aproape, Plecat, Vacanță) nu se numără: pe drumul înapoi (spre casă, preîncălzirea vacanței) camera e socotită ocupată, iar numărătoarea reîncepe când e cineva acasă (#52) |
| Urcare când e ocupată (Raise when occupied) | oprită | Alegere a camerei în locul rândului de mai sus: programul e pentru camera goală; cineva prezent X minute fără întrerupere (implicit 5) urcă camera la un nivel ales (implicit home), doar când acel nivel e mai cald decât programul, pornirea optimă sau oprirea optimă; revine la ele la Y minute după ultima prezență (implicit 30); nimic nu se păstrează la o repornire (#105) |
| Mod oaspeți | oprit | Forțează *acasă*, cu expirare automată opțională; are prioritate față de orice vacanță (mod, date, automată), care continuă când e oprit |

Stările `unknown` / `unavailable` ale persoanelor sunt tratate ca „nicio
schimbare”, niciodată ca plecare.

## 5. Ferestre și uși

O fereastră deschisă coboară camera la antiîngheț sau oprește încălzirea; când
se închide, camera revine la ce spun regulile în acel moment.

| Opțiune | Implicit | Descriere |
| --- | --- | --- |
| Senzori de fereastră | niciunul | Oricare deschis = deschis; unul pierdut (indisponibil, necunoscut) cât era deschis mai e socotit deschis cel mult 5 min, apoi închis |
| Întârziere la deschidere | 60 s | Ignoră aerisirile foarte scurte |
| Întârziere la închidere | 30 s | Așteptare înainte de reluare |
| Acțiune | antiîngheț | Antiîngheț sau oprit |
| Detectare după temperatură | oprită | O scădere rapidă (de exemplu 1 °C în 3 min) contează ca fereastră deschisă; un salt pentru că un senzor de temperatură s-a oprit sau a revenit (ori a preluat senzorul dispozitivului) nu e o scădere: detectarea pornește din nou de la valoarea nouă |
| Ferestrele altor camere | niciuna | de exemplu ușa de balcon a sufrageriei afectează și holul |
| Alertă după | 30 min | Notificare cât timp încălzirea contează |
| Ignoră peste temperatura de afară | oprit | Primăvara / toamna aerisirea nu coboară încălzirea |

## 6. Vreme și sezon

Vremea poate opri încălzirea sau ajusta ținta; nu o poate ridica niciodată peste
ce cere programul.

| Opțiune | Implicit | Descriere |
| --- | --- | --- |
| Temperatura de afară | `weather` | Senzor local sau entitatea meteo. Oprirea când e cald, sezonul automat, compensarea și ignorarea ferestrelor au nevoie de una (altfel formularul de opțiuni le refuză; salvate fără: alertă, iar sezonul automat contează ca mereu pornit); nicio temperatură de la nicio sursă configurată (senzorul, altfel temperatura din meteo) mai mult de timpul de alertă: alertă |
| Prag de oprire | 18 °C | Încălzire oprită când media e la prag sau peste; repornește la prag − histerezis sau sub (histerezis 1 °C) |
| Medie pe | 6 h (cel puțin 1 h) | Media, nu valoarea instantanee. Este și cât rămâne valabilă o valoare de afară: fără o valoare nouă în acest timp, temperatura de afară e necunoscută (fără prag de oprire, compensare sau ferestre ignorate, fără episoade de învățare, fără oprire anticipată) până când senzorul sau meteo raportează din nou |
| Sezon de încălzire | mereu | Mereu, între date (de exemplu 10-15 → 04-15) sau automat |
| Sezon automat | 3 zile / 15 °C | Începe / se termină după X zile consecutive sub / peste prag (cele X zile dinaintea zilei de azi; fiecare zi cu media ponderată în timp a timpului acoperit, adunată pe măsură ce vin valorile și salvată, deci un restart nu o schimbă; o zi fără nicio valoare întrerupe șirul) |
| Compensare după temperatura de afară | oprită | Ajustare mică, de exemplu +0,5 °C sub −5 °C |
| Prognoză | oprită | Are nevoie de o entitate meteo și de oprirea când e cald. Doar media prognozei pe următoarele ore de prognoză (fiecare valoare pentru ora ei, valoarea măsurată până la următoarea oră din prognoză), niciodată o singură oră. Încălzire oprită de media măsurată și acea medie la temperatura de repornire sau sub ea: încălzirea poate porni (camerele încălzesc la nevoie); peste ea: încălzirea rămâne oprită. Încălzire pornită și acea medie la prag sau peste: încălzirea se oprește mai devreme și rămâne oprită până când media scade la temperatura de repornire (același histerezis ca la media măsurată; starea se salvează) |
| Câștig solar pe cameră | oprit | Ajustare negativă cât e soare (are nevoie de entitatea meteo) |

## 7. Modificări manuale

O schimbare făcută de o persoană (aplicație, TRV, HA) este respectată un timp
definit; apoi integrarea preia din nou controlul.

| Opțiune | Implicit | Descriere |
| --- | --- | --- |
| Detectare | activă | Schimbările făcute de integrare se recunosc după context, sau pentru că dispozitivul doar raportează valorile trimise de integrare (și cât timp comanda către el încă rulează, și valorile trimise în ultimele 5 minute și temperatura sau presetul arătate înainte de fiecare comandă, până când dispozitivul arată ultima valoare de 1 minut: o valoare veche raportată târziu, sau încă o dată după cea nouă, e recunoscută și ea) |
| Intervalul entității | mereu | Temperaturile trimise unui termostat rămân în *min_temp* / *max_temp* ale entității (Home Assistant refuză orice altceva). Sub minimul ei camera e ținută la acel minim, cu alerta *device_range_min* o dată; se încheie când entitatea arată un minim mai mic |
| Limitele TRV | învățate | Un TRV care ține mai puțin decât a trimis temperatura cât încălzește / mișcarea robinetelor (cel puțin ținta) sau mai mult decât a trimis antiînghețul / oprirea (sub cel mai jos nivel) își ține propriile Max / Min temperature: nu e modificare manuală, comenzile următoare rămân în ele, alertă, păstrate 24 h (nu peste o repornire sau reîncărcare). Se învață doar în 5 minute de la comandă și doar cât TRV-ul nu a arătat valoarea trimisă; după aceea o altă valoare e modificare manuală |
| Durată | configurabilă, universală | O singură regulă pentru orice modificare manuală, inclusiv oprirea GT: **durată fixă** (X ore) sau **până la următoarea reevaluare** declanșată de o schimbare (interval, prezență, fereastră, mod). Verificarea periodică nu o încheie |
| Domeniu | cameră | Toată casa doar când camerele au robinete proprii; se oferă doar cu mai multe camere |
| Pauză | – | Comutator: nicio comandă, fără calibrarea TRV (antiînghețul și temperatura maximă se aplică în continuare). O schimbare făcută pe dispozitive în pauză nu e o modificare manuală: la sfârșitul pauzei decizia e trimisă din nou. Sursa de căldură și releele circuitelor nu sunt comutate, cu excepția antiînghețului |
| Blocare pentru copii | oprită | Modificările manuale sunt anulate imediat |
| Anulare | – | Buton pentru fiecare cameră și pentru casă |
| Card / serviciu | – | Un nivel sau o temperatură puse din card sau cu `set_override` se trimit doar cât se aplică modificarea manuală (nu în pauză, cu fereastra deschisă, în modul Oprit / Vară…) și rămân pe dispozitive tot timpul ei |
| După o întrerupere | – | Când o regulă de mai sus a schimbat dispozitivele în timpul unei modificări manuale (fereastră, antiîngheț, mod), valoarea manuală se pune din nou după ce se termină: valoarea din card / serviciu sau ce a pus persoana pe dispozitiv (mod, preset, temperatură, releu pornit / oprit). Temperatura maximă o limitează definitiv |

## 8. Moduri globale

Un select pentru casă: **Auto / Plecat / Vacanță / Oprit / Vară**.

| Mod | Ce face | Opțiuni |
| --- | --- | --- |
| Auto | Program + prezență + toate regulile | – |
| Plecat | Nu e nimeni acasă, setat de mână: `away` în toate camerele până se schimbă (fără persoane; modul oaspeți are prioritate; fără preîncălzire) | – |
| Vacanță | `away` în toate camerele | Date de început și sfârșit (doar sfârșit: de acum), preîncălzire cu X ore înainte de sfârșit (implicit 4 h; programul se aplică chiar dacă toată lumea e departe), vacanță automată după Y ore departe (se oferă doar când casa are persoane; preîncălzirea dinaintea sfârșitului unei vacanțe planificate are prioritate; se termină când cineva e pe drum spre casă și revine doar după alte Y ore departe) |
| Oprit | Doar antiîngheț (`min_temp` al GT) | – |
| Vară | Încălzire oprită | Comutare automată cu sezonul (secțiunea 6) |

## 9. Energie și protecția sursei de căldură

| Opțiune | Implicit | Descriere |
| --- | --- | --- |
| Toleranța la rece (`hysteresis`) | 0,3 °C (0,1 – 3) | Relee, control pornit / oprit, încălzirea după senzorul camerei și termostate fără `hvac_action` (nu cu GT, care are propriile toleranțe): încălzirea pornește la ținta − ea sau sub. Și banda încălzirii la ocazie, camera ținută deschisă, confortul opririi anticipate, oprirea ajutorului celui de-al doilea aparat și antiînghețul după senzorul camerei |
| Toleranța la cald (`tolerance_hot`) | cea la rece (0 – 3) | Unde cea la rece decide o bandă: încălzirea se oprește la ținta + ea sau peste; 0 oprește la țintă. Nesalvată: cea la rece (banda de dinainte). Nu se folosește la antiîngheț (cea la rece pe ambele părți: nicio bandă de 0). Limitele se compară la sutime |
| Timp minim de pornire / oprire | 0 / 0 min | Doar relee (nu cu GT); se numără de la ultima comutare, și una făcută de mână; camera e evaluată din nou când se termină (la fel pentru sursa de căldură a casei, al cărei timp minim pornită / oprită e implicit 0 / 0 min); în bandă releul își păstrează starea reală; o valoare manuală refăcută după o fereastră îl așteaptă și ea |
| Folosește inerția învățată | pornit | Relee, control pornit / oprit și încălzirea după senzorul camerei: după ce modelul camerei e învățat, în bandă încălzirea se oprește când cea mai mare temperatură de până atunci fără încălzire (căldura deja dată) ajunge la țintă + toleranța la cald și pornește când cea mai mică cu încălzire (până ajunge căldura) ajunge la țintă − toleranța la rece; sub bandă se oprește după aceeași regulă, fără soarele care urmează, și pornește din nou când cea mai mare temperatură de până atunci nu mai ajunge la țintă (niciodată la protecția la îngheț); limita de sus a benzii și timpii minimi rămân limitele; `no_heat_reason` `inertia` cu temperatura așteptată |
| Tarif dinamic | oprit | Coboară cu X °C peste un preț, preîncălzește sub un preț |
| Surplus fotovoltaic | oprit | Ridică cu X °C când există surplus |
| Statistici | active | Ore de încălzire pe cameră și pentru casă |
| Al doilea aparat al camerei | niciunul (opțiunea camerei `second_devices`, la *Ferestre și alte surse de căldură*) | Un `climate` sau un releu pe care SHC îl comandă singur pentru această cameră (nu un dispozitiv al camerei și nici un `other_heat`), cu două comutatoare (cel puțin unul). *În loc* (nu pentru calorifere simple): cât timp condiția ține (`pv_surplus`, `cheap_power`, `mild`, `cold`, `entity`; doar cele pe care casa le poate folosi; *Timp de comutare* 15 min; selectul `auto` / `primary` / `secondary` o forțează) primește ținta camerei (program, niveluri, pornire / oprire optimă, prezență, `room_users`, vacanță, Plecat, o schimbare manuală făcută pe el sau din card) plus *Grade în plus* (0 – 3 °C, în locul ajustării PV a casei, nu la Plecat sau îngheț, între îngheț .. maxim), iar dispozitivele camerei se retrag ca la `other_heat` (fără cerere, niciodată ținută deschisă sau încălzită în plus, exercițiul ventilelor amânat); nu peste fereastră, pauză, mod Oprit / Vară, în afara sezonului, protecția la îngheț sau o schimbare manuală făcută pe dispozitivele camerei. *Ajutor*: pornit la *X* sub țintă (1 °C), oprit la țintă − min(toleranța la rece, X/2), opțional de la începutul pornirii optime, opțional doar cât timp ține o condiție (fără În loc). Revine la încălzirea camerei: indisponibil, oprit de mână (până nu mai e dorit), pus pe răcire de mână, sub minimul lui, fără temperatura camerei la o comandă pornit / oprit, fără modul `heat` (doar auto / heat_cool: refuzat și de formular). Rămâne al lui SHC (în lista celor pornite de el, păstrată peste restart) până e văzut oprit: indisponibil sau neluând oprirea, e oprit la revenire, niciodată luat drept pornit de om; scos din cameră cât e pornit (la fel releul sau termostatul pornit / oprit al unei camere, ori o cameră ștearsă), e oprit o dată după salvare, și în pauză, dacă SHC nu îl mai folosește în altă parte; un raport într-un mod neadministrat (răcire, uscare, ventilație) nu e schimbare manuală. Comenzi ca la dispozitivele camerei: ținută în limita a jumătate de pas, rapoartele întârziate cu valori vechi (SentValues, 5 min, stabil după 60 s) nu sunt ale omului; o comandă neluată e trimisă încă o dată după 2 min, apoi nu mai e trimisă 30 min. Pornit / oprit: ținta camerei + 2 °C (în limita maximului casei) cât e pornit. Pornit de mână contează ca `other_heat`. Comandat după temperatura camerei respectă timpii minimi ai camerei; blocarea modificărilor anulează o schimbare pe el cât e folosit; indisponibil peste timpul alertei: *device_unavailable*. Senzor propriu de timp de încălzire; învățarea camerei sare timpul în care el încălzește; atributul deciziei `second_device`; pornirile, opririle și revenirile păstrate (ultimele 100, peste restart) pentru Istoricul panoului; card: eticheta sub Acum, butoanele `Automat | Principal | Al doilea` (doar cu În loc), o iconiță pe camerele strânse și dale cât încălzește; Statistici în panou: un rând sub camera lui, nu intră în procente |

## 10. Siguranță și reziliență

| Opțiune | Implicit | Descriere |
| --- | --- | --- |
| Antiîngheț | activ | Limita de jos, și în modurile Oprit și Pauză (GT: temperatura lui minimă); odată ce încălzește, continuă până când dispozitivul nu mai cere căldură. O cameră în antiîngheț pornește singură sursa de căldură (fără camere necesare, și în pauză). Camerele cu TRV-uri și senzori proprii: se decide după senzorul camerei (sub antiîngheț până la el + toleranța la rece), iar TRV-urile primesc între timp maximul casei (sau temperatura cât încălzește) |
| Temperatură maximă | 25 °C | Limita de sus a oricărei ținte: un nivel peste ea se trimite ca maxim, o temperatură setată peste ea (modificare manuală, pauză) e coborâtă la ea, o cameră cu releu sau comandată cu hvac_mode e oprită cât temperatura camerei e la maxim sau peste (modificare manuală, pauză; nu e pornită din nou ca să încălzească la loc), serviciul și cardul rămân în limită, iar un termostat care rotunjește la pasul lui primește pasul imediat sub maxim. Apare ca regula *Temperatură maximă* |
| Senzor indisponibil | senzorul dispozitivului | Senzor extern căzut → senzorul dispozitivului → eco (niciodată peste program: un nivel mai jos, de exemplu away, rămâne), cu alertă |
| Dispozitiv indisponibil | alertă după 15 min | Celelalte camere funcționează în continuare; și pentru sursa de căldură (atunci nici antiînghețul nu poate încălzi) |
| Verificarea comenzilor | activă | Reîncearcă o dată după 2 min, apoi alertă |
| Schimbare pe un termostat | doar acel termostat | Cu mai multe termostate: o temperatură sau un preset pus pe unul rămâne pe el, sau (*toată camera*) devine ținta camerei trimisă tuturor, ca o schimbare din card; oprirea și un preset care nu e nivel rămân pe acel termostat |
| Mișcarea robinetelor | oprită | Deschidere completă săptămânală a TRV-urilor, în orice mod (și vara și în afara sezonului); o pauză, o modificare manuală sau o fereastră deschisă o amână pentru mai târziu în aceeași zi; nu cere căldură și perioada ei nu se învață |
| Baterie descărcată | alertă sub 20 % | TRV-urile și senzorii camerei |
| Risc de mucegai | cu senzor de umiditate | Doar pentru o cameră cu *Senzor de umiditate* și o casă cu temperatură de afară (altfel nicio alertă): peretele cel mai rece = afară + 0,70 × (cameră − afară) (DIN 4108-2), umiditatea acolo din vaporii aerului camerei (formula Magnus); niciodată mai cald decât camera; avertizare la ≥ 80 % timp de 60 min, încheiată sub 75 %, păstrată cât o valoare e indisponibilă; `surface_humidity` la senzorul de decizie |
| Repornire | restaurare | Modificările manuale, vacanța și datele învățate se păstrează (nu și cele 30 de minute în curs de măsurare). Nu se păstrează (repornire sau reîncărcare): limitele TRV învățate de pe dispozitiv, care se învață din nou când apar |
| Reevaluare periodică | 5 min | Pe lângă evenimente |
| Valori invalide | refuzate | O valoare de senzor, un atribut sau o valoare salvată care nu e număr (`nan`, `inf`) e tratată ca indisponibilă sau e eliminată; un senzor de temperatură fără unitate e citit în unitatea casei. `set_override` refuză o temperatură care nu e număr și o durată în afara intervalului 0,25–72 h (ca în formular); entitățile vacanței refuză un sfârșit care nu e după început; un profil `set_schedule` greșit dă o eroare clară |
| Un singur proprietar pe dispozitiv | verificare în formular | Un termostat sau un releu e comandat de o singură cameră (din toate casele); sursa de căldură nu e dispozitivul unei camere; releul unui Generic Thermostat folosit de o cameră nu e nici dispozitiv de cameră, nici sursă de căldură; senzorul exterior nu e senzor de temperatură al unei camere. Senzorii pot fi comuni |
| Camere necesare | ≤ camere | Formularul permite cel mult numărul de camere ale casei care se încălzesc de la sursa de căldură; alertă când se șterg camere și rămân mai puține |
| Timp | UTC intern | Duratele (timp de încălzire, învățare, modificări manuale, întârzieri, preîncălzirea dinaintea sfârșitului vacanței) sunt în timp real, și peste schimbarea orei; programul, zilele lucrătoare și mediile zilnice folosesc ora locală. Un interval din program aflat în ora repetată la sfârșitul orei de vară se aplică o singură dată (la prima apariție); unul din ora sărită primăvara începe când se termină acea oră (de exemplu 03:30 → 04:00). |

## 11. Vizibilitate

| Entitate / interfață | Arată |
| --- | --- |
| `sensor.<room>_decision` | Regula câștigătoare (enum) + motiv, preset, program, următoarea schimbare, planul, timpul până la țintă, temperatura estimată la schimbare în timpul unei opriri anticipate, dacă o oprire anticipată a fost anulată, următoarea pornire / oprire anticipată (`next_estimate`: tip, schimbare, preset, trimis ca preset sau temperatură, temperatura nivelului, minute, început, temperatura de afară și sursa ei, învățat) |
| `sensor.<room>_target_temperature`, `sensor.<room>_room_temperature` | Ținta și temperatura camerei, în unitatea casei |
| `sensor.<room>_heating_rate` | Minutele pe grad cu încălzirea pornită, la temperatura camerei și cea de afară de acum (modelul: încălzire, curbă de temperatură, câștig solar, pierdere, inerție, căldura care ajunge acum, eroare, minute pe grad la −10 / 0 / 10 / 20 °C, progresul învățării) |
| `sensor.<room>_cooling_rate` | Cât de repede scade camera acum fără încălzire, gol până se învață (pierdere, inerție, toleranță) |
| `sensor.<room>_heating_runtime`, `sensor.<house>_heating_runtime` | Timpul total de încălzire (total crescător): o cameră cât merge sursa ei, casa cât merge sursa de căldură (fără ea, cât încălzește o cameră) |
| `sensor.<room>_next_change` | Următoarea schimbare din program |
| `binary_sensor.<room>_heat_demand` | Dacă camera cere căldură; atributul `heating` arată dacă sursa ei merge |
| `sensor.<house>_presence` | acasă / aproape / departe |
| `select.<house>_mode` | Modul global |
| `select.<house>_scenario` | Scenarii (subintrări: un nume și profilurile de pornit în fiecare cameră a lui): arată pe cel ale cărui profiluri sunt toate pornite, alege unul; problemele apar la Reparații |
| `select.<room>_schedule_profile` | Ultimul profil ales cât timp e pornit, altfel cel folosit azi (atributul `today`); alegerea unuia îl pornește ca în card (camerele cu programul lor) |
| `number.*`, `button.*`, `switch.*` | Niveluri, anularea modificărilor manuale, resetarea învățării (pe cameră), mod oaspeți, pauză, blocare pentru copii |
| Servicii | `set_override`, `clear_override`, `set_vacation`, `reevaluate`, `set_schedule` |
| Evenimente | `advanced_climate_decision_changed` cu camera, ținta veche și nouă și motivul |
| Cardul Lovelace | Starea și decizia camerei; grafic într-o fereastră peste dashboard cu 7 zile de istoric și următoarele 12 h planificate, deschis pe ultimele 24 h și următoarele 12 (temperatură, temperatura prezisă de modelul învățat, cu încălzirea pornită și oprită ca de dispozitiv (toleranțele GT, toleranțele la rece și la cald, inerția învățată; ținta ținută la termostatele care se reglează singure), țintă, încălzire și încălzirea prezisă, o linie la fiecare miezul nopții), zoom de la 20 de minute la 7 zile, o bară de navigare vizibilă cât mouse-ul sau un deget e pe grafic, derulare laterală, valori într-o căsuță opacă; program editabil prin tragere (5 minute), copierea unei zile; timpul până la țintă sau, în timpul unei opriri anticipate, temperatura estimată la schimbare; următoarea pornire / oprire anticipată în detaliile camerei; grafic cu grilă pe grade, ținta ca linie în trepte, încălzirea pe o bandă separată, temperatura de afară (măsurată și prognozată) pe banda ei și următoarea pornire / oprire anticipată; de ce nu încălzește o cameră sub țintă; de ce e oprită încălzirea pentru că e cald (media măsurată sau media prognozei) sau că prognoza o lasă să pornească; bandă de pauză cu Reia și bandă de oaspeți cu Oprește, toate mesajele în aceeași formă (bandă colorată, iconiță, subiect îngroșat); alertele în camera deschisă cu titlu și numărul lor, camera conturată roșu sau chihlimbar; starea învățării în detalii; originea modificării manuale; linkuri către entități; timpul de încălzire pe zi / săptămână / lună; mod compact (o placă pe cameră); temperatura camerei ca arc între antiîngheț și maxim (doar afișare); profilul zilei ca bară; butoane care deschid separat secțiunile camerei; butoanele casei (Pauză și Oaspeți comută direct, cu o bandă sus cât sunt pornite; Vacanță își deschide datele); camera deschisă arată nivelul și decizia în antet și Acum / Următor lângă arc; camera pliată un rând (nivel și țintă, timpul până la țintă sau următoarea schimbare) și iconițe de stare de aceeași mărime (încălzire, alerte, fereastră, modificare manuală, mod oaspeți); ținta ca linie de-a curmezișul arcului în culoarea nivelului ei (tăiată în el; culoarea textului la o modificare manuală, goală în timpul unei porniri anticipate), temperatura de acum un cerc gol, arcul oprindu-se la țintă la cel mult 0,3 °C; cercul în culoarea căldurii cât camera încălzește (un halou pe arcul mare); arcul gri cu motivul sub temperatură cât camera nu are voie să încălzească (fereastră, pauză, Oprit / Vară, în afara sezonului, cald afară); mișcare doar la o schimbare (arcul, cercul și cifra la o valoare nouă, graficul desenat de la stânga când se deschide, camera din panou cu o estompare, barele statisticilor crescând), deloc cu mișcare redusă sau în afara ecranului; camere neutre, culoarea nivelului doar pe arc; modul și scenariul alese colorate cu accentul; valorile casei ca tabel cu linii subțiri, două câte două pe un card îngust și pe un rând pe unul lat; etichete scurte pe butoanele camerei; o săgeată ↑ / ↓ pe arc cât camera se încălzește sau se răcește (≥ 0,2 °C/h în 30 de minute); învățarea ca bare de progres, apoi câte o placă pe valoare învățată; o legendă care ascunde și arată fiecare serie; soarele așteptat pe banda temperaturii de afară; energia (preț mare / mic, surplus PV, după limitele ajustărilor lor) pe o bandă sus, până acum; cât mai are o modificare manuală; rândul plăcii compacte: timpul până la țintă cât încălzește, altfel următoarea schimbare; cum a ajuns o pornire anticipată la nivel, la Acum (devreme cu bifă până la ora nivelului, întârzierea lângă timpul până la țintă cât încălzește, apoi atins cu întârziere cât ține nivelul); în statisticile panoului ultima perioadă întreagă față de cea dinainte la același frig (ore de încălzire pe grad între ținta medie și afară) și ce a făcut SHC (orele casei sub plecat, camere goale, oprire anticipată, fereastră, din senzorii casei) |
| Diagnostic | Configurația, modelul termic al fiecărei camere (cu cei 24 de candidați de inerție și erorile lor) și ultimele 100 de decizii |

## 12. Ierarhia regulilor

Regulile sunt evaluate de sus în jos pentru fiecare cameră; prima regulă care se
aplică stabilește nivelul.

1. **Siguranță** – antiîngheț și temperatură maximă, aplicate mereu: și unei
   modificări manuale, în pauză, serviciului `set_override` și cardului, iar
   antiînghețul pornește singur sursa de căldură
2. **Pauză**; imediat sub ea, **un termostat pus manual pe răcire** (toate entitățile `climate` ale camerei care raportează o stare sunt într-un mod din afara `MANAGED_HVAC_MODES` – cool, dry, fan_only – sau pe heat_cool / auto cu hvac_action cooling / drying): regula `device_mode`, nicio comandă (nici de siguranță), peste orice mod al casei; fără cerere de căldură, fără învățare, mișcarea robinetelor amânată, o modificare manuală nemarcată ca întreruptă. Indiferent de regulă, `_send` nu trimite nimic unei entități `climate` într-un astfel de mod (un split lângă un TRV), iar o sursă de căldură `climate` în el nu e nici pornită, nici oprită. Locul unic pentru o eventuală răcire: `MANAGED_HVAC_MODES` și `unmanaged_mode` (util)
3. **Mișcarea robinetelor** – în orice mod, nu cu o fereastră deschisă
4. **Mod Oprit / Vară / în afara sezonului**
5. **Fereastră deschisă** (antiîngheț sub minimul entității termostatului: oprit, dacă se poate opri); imediat sub ea, **alt dispozitiv încălzește camera** (opțiunea camerei `other_heat`, entități `climate`: modul heat contează, heat_cool / auto doar cu hvac_action heating / preheating / defrosting, necunoscut sau indisponibil păstrează ultima stare cunoscută, nimic cunoscut după o repornire = nu încălzește): antiîngheț ca la fereastră (oprit sub dispozitiv), fără ajustări, fără ținut deschis sau completare, fără învățare, mișcarea robinetelor amânată, o modificare manuală pusă la loc după ea (una până la următoarea reevaluare se încheie când pornește sau se oprește); motivul `other_heat` cu entitatea; cardul: Acum fără nume și un chip dedesubt (nume, mod, țintă, more-info; culoarea căldurii), iconița entității când e setată (mdi), altfel mdi:heat-wave, la Acum, Detalii și Istoric
6. **Modificare manuală**
7. **Vacanță** (o zi fără profil activ: antiîngheț, peste `away`)
8. **Modul Plecat** – `away` (o zi fără profil activ: antiîngheț)
9. **Prezență** – departe → `away` (o zi fără profil activ: antiîngheț), aproape → `eco` (sau temperatura fixă; cu *Nu peste program* cea mai mică dintre ea și program), acasă → program
10. **Cine folosește camera** (opțiunea camerei `room_users`: persoane, device trackers, comutatoare, helpere, binary sensors; doar cât casa e acasă) – niciunul acasă → `away` (regula `room_users`), unul aproape → `eco` niciodată peste program; întârzierile casei, cu stare proprie pe cameră păstrată la repornire; necunoscut păstrează ultima stare, nimic cunoscut = acasă; senzorii de prezență ai casei nu contează; o întoarcere repornește numărătoarea ocupării (ca la #52); fără preîncălzire pe drum spre casă pe persoană
11. **Program** – cu pornire / oprire anticipată și ocuparea camerei

Ajustările finale (prag de temperatură exterioară, compensare, tarif,
fotovoltaic, câștig solar) corectează o țintă de încălzire doar cu câteva zecimi
de grad (niciodată un antiîngheț: modul Oprit sau Vară, în afara sezonului,
fereastră, zi fără profil), iar rezultatul trece mereu prin limitele de
siguranță. Motivul arătat
de senzorul de decizie este regula câștigătoare.

## 13. Glosar RO → EN

| Română | English |
| --- | --- |
| Casă / cameră | house / room |
| Program / profil / interval | schedule / profile / time slot |
| Prezență: acasă / aproape / departe | presence: home / nearby / far |
| Zonă apropiată | nearby zone |
| Fereastră deschisă | window open |
| Intervenție manuală | manual override |
| Durată fixă / până la următoarea reevaluare | fixed duration / until next reevaluation |
| Mod global: Auto / Plecat / Vacanță / Oprit / Vară | global mode: auto / away / vacation / off / summer |
| Pauză | pause |
| Antiîngheț | frost protection |
| Pornire / oprire anticipată | optimal start / optimal stop |
| Sezon de încălzire | heating season |
| Prag de oprire (temperatură exterioară) | outdoor cutoff |
| Câștig solar | solar gain |
| Viteză de încălzire / răcire | heating rate / cooling rate |
| Toleranța opririi anticipate | optimal stop tolerance |
| Unitatea de temperatură | temperature unit |
| Sursa de căldură | heat source |
| Cererea către centrală | heat demand |
| Mod oaspeți | guest mode |
| Motiv curent | decision reason |
| Mișcarea robinetelor | valve exercise |
| Reevaluare | reevaluation |
