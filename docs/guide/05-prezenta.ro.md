# 5. Prezența și vacanța

*[English](05-presence.md) · [Cuprins](README.ro.md)*

Integrarea vrea să știe dacă e cineva acasă, ca să nu încălzească o casă goală.
Pentru asta folosește locația persoanelor (de obicei din aplicația Home
Assistant de pe telefon), senzori de prezență și, opțional, distanța până acasă.

## Cele trei stări ale casei

| Starea | Când | Ce nivel primesc camerele |
| --- | --- | --- |
| **acasă** (`home`) | cineva e acasă (sau toți, după regulă) | programul |
| **aproape** (`nearby`) | nimeni acasă, dar cineva e într-o zonă apropiată (de exemplu în oraș) | `eco` sau temperatura fixă pentru *aproape* |
| **departe** (`far`) | toată lumea e în afara casei și a zonelor apropiate | `away` |

De ce trei stări: cine e la muncă în oraș se poate întoarce repede, deci casa
nu trebuie să se răcească prea mult (`eco`). Cu toată lumea plecată din oraș,
poate scădea mai mult (`away`).

Fără nicio zonă apropiată, există doar *acasă* și *departe*. Fără nicio
persoană, starea casei e mereu *acasă* și decide doar programul.

## Cum se stabilește starea fiecărei persoane

Pentru fiecare persoană:

1. starea `home` → **acasă**;
2. numele unei zone apropiate (de exemplu `București`) → **aproape**;
3. cu *Folosește coordonatele pentru zonele apropiate* (pornit implicit):
   - coordonatele GPS ale persoanei sunt în interiorul unei zone apropiate →
     **aproape** (așa se corectează și o stare `not_home` rămasă în urmă, cu
     telefonul de fapt în oraș);
   - persoana e într-o zonă (de exemplu `Birou`) al cărei centru e în
     interiorul unei zone apropiate → **aproape**;
4. altfel → **departe**.

Stările `unknown` și `unavailable` (telefon descărcat, aplicație oprită) nu
schimbă nimic: se păstrează ultima stare cunoscută. Nu sunt niciodată tratate
ca plecare.

Dacă nu se știe nimic despre nicio persoană (de exemplu imediat după prima
pornire), starea casei e *acasă*, ca să nu fie frig.

## Regula pentru „acasă”

| Regula | Starea casei e „acasă” când | Altfel |
| --- | --- | --- |
| **Cel puțin o persoană e acasă** | oricine e acasă | aproape, dacă cineva e aproape; departe, dacă toți sunt departe |
| **Toți sunt acasă** | toți cei cunoscuți sunt acasă | aproape, dacă cineva e acasă sau aproape; departe, dacă toți sunt departe |

**Exemplu cu *Toți sunt acasă*.** Andrei e acasă, Maria e la muncă în oraș:
starea casei e *aproape* (`eco`). Când vine și Maria, starea casei e *acasă* (programul).

## Senzori de prezență și modul oaspeți

- **Senzori de prezență** (mmWave, mișcare, un `input_boolean`): cât e pornit
  oricare dintre ei, starea casei e *acasă*. Util pentru cine nu are telefon (copii,
  bunici) sau ca siguranță.
- **Modul oaspeți** (comutatorul *Mod oaspeți* al casei): ține starea casei *acasă*
  indiferent de persoane, de exemplu când vin musafiri și locuitorii pleacă. Se oprește
  singur după *Modul oaspeți se oprește după* ore (0 = doar manual).

## Întârzierile

- **Întârziere la plecare** (implicit 10 minute): starea casei trece spre *aproape* sau
  *departe* doar dacă starea rămâne așa atâtea minute. Un drum scurt la magazin
  nu răcește casa. Întârzierea se numără de când a plecat ultima persoană, deci
  o repornire a Home Assistant nu o ia de la capăt.
- **Întârziere la sosire** (implicit 0): starea casei trece spre *acasă* (sau de la
  *departe* la *aproape*) după atâtea minute. De obicei 0, ca încălzirea să revină
  imediat; se mărește doar dacă GPS-ul raportează uneori greșit „acasă”.

**Exemplu.** Toată lumea pleacă la 08:00. Cu întârzierea implicită de 10
minute, starea casei trece pe *departe* la 08:10. O întoarcere la 08:05 după cheile
uitate nu schimbă nimic.

## Preîncălzirea pe drum spre casă

Când starea casei e *aproape* sau *departe*, poate începe să se încălzească **cât
cineva e pe drum spre casă**, ca să fie cald la sosire.

**Recomandat: integrarea Proximity din Home Assistant**, cu senzorii de
distanță **și** de direcție. Proximity urmărește telefoanele (aplicația Home
Assistant Companion, cu locația permisă în fundal) și află direcția din cum se
schimbă distanța: `towards` (spre casă), `away_from` (dinspre casă) sau
`stationary`. Doar direcția arată că cineva chiar **vine acasă**. Cu mai multe
persoane, se urmăresc toate într-un singur Proximity și se aleg senzorii lui
*nearest distance* și *nearest direction of travel*: urmăresc persoana cea mai
apropiată de casă, cu direcția aceleiași persoane. O *toleranță* de 50–100 m în
Proximity împiedică micile salturi ale GPS-ului să schimbe direcția.

Sunt acceptați și **senzorii de timp de deplasare** (Waze Travel Time, Google
Travel Time), câte unul pentru fiecare persoană, cu persoana ca origine și
casa ca destinație: contează drumul cel mai scurt (un senzor indisponibil e
lăsat deoparte, la fel și drumul de aproximativ 0 minute al unei persoane care e
acasă, lucru care contează la regula *Toată lumea*: cine a rămas acasă nu e „pe
drum spre casă”). Ei spun doar **la câte minute de casă** e cineva, nu dacă vine
sau pleacă: aplicația Waze sau Google nu transmite unde navighezi. Singuri,
funcționează ca o prezență măsurată în minute de drum („cineva e la mai puțin
de 10 minute de casă”), deci și cine stă la un birou sau la magazin atât de
aproape ține casa caldă. Se pun minutele sub drumurile până la locurile unde
stați des, sau se adaugă senzorul de direcție Proximity. **E recomandat
Proximity în loc, pentru că poate afla direcția.**

Cineva e **pe drum spre casă** (*arriving*) când e mai aproape decât
*Preîncălzește sub distanța* (implicit 10 km) **sau** la mai puțin decât
*Preîncălzește sub timpul* (implicit 20 minute). Cu senzorul de direcție setat,
mai trebuie să se și apropie (direcția `towards`), oricare dintre cele două l-a
făcut „aproape”.

Cât timp cineva e pe drum spre casă, regulile de prezență nu se aplică:
camerele urmează programul, ca și cum cineva ar fi deja acasă.

**Exemplu.** Întoarcerea din alt oraș. La 10 km de casă, Proximity raportează
9,8 km și direcția „towards”: casa trece pe program (de exemplu `home`) și se
încălzește pe ultimii kilometri.

## Ocuparea camerei

Separat de prezența casei, o cameră poate avea **senzori de ocupare** (mișcare,
mmWave). Dacă nu detectează pe nimeni *Eco după lipsă de ocupare de* minute
(implicit 30), camera trece pe `eco`, chiar dacă e cineva în altă cameră.

Se aplică doar când programul cere un nivel mai cald decât `eco`: de exemplu
noaptea, cu `sleep` mai rece decât `eco`, camera rămâne pe `sleep`.

**La întoarcerea acasă.** Ocuparea e pentru „e cineva acasă, dar nu în camera
asta”. Cât toată casa e plecată (toată lumea departe sau aproape, modul
*Plecat* sau *Vacanță*), camerele sunt goale din cauza casei, nu pentru că nu
le folosește nimeni. Așa că:

- pe drumul înapoi (cineva e pe drum spre casă, sau preîncălzirea dinainte de
  sfârșitul unei vacanțe) o cameră cu senzori de ocupare e socotită ocupată și
  se încălzește odată cu celelalte, oricât ar dura drumul sau preîncălzirea;
- odată ce e cineva acasă, numărătoarea ei pornește de la întoarcere: trece pe
  `eco` doar dacă nu intră nimeni în ea *Eco după lipsă de ocupare de* minute
  după aceea.

Modul oaspeți se socotește ca cineva acasă. După o repornire, asta începe abia
de la următoarea plecare și întoarcere.

**Când începe un nivel mai cald.** Înainte să înceapă nivelul ei nu e așteptat
nimeni într-o cameră (doarme, încă e plecat), deci pornirea optimă o încălzește
pentru acel nivel orice ar spune senzorii de ocupare, iar când nivelul începe
(de exemplu `home` la 07:30 după `sleep`), numărătoarea pornește din acel
moment: camera rămâne pe nivel *Eco după lipsă de ocupare de* minute și trece
pe `eco` doar dacă nu intră nimeni până atunci. Mișcarea din seara dinainte nu
pune pe `eco` imediat o cameră încălzită. **Exemplu:** bucătăria e pe `home` de
la 07:30, cu pornirea optimă; la 07:30 e caldă, intri la 07:40 și rămâne pe
`home`; într-o dimineață în care nu intră nimeni, trece pe `eco` la 08:00.

**Exemplu.** Biroul are un senzor de mișcare. Cineva lucrează până la 12:00, apoi
iese din cameră. La 12:30 biroul trece pe `eco`; la următoarea intrare revine
imediat pe program.

**Revenire din eco după prezență de** (implicit 0 minute, cel mult 60) lasă camera pe `eco`
până când cineva a fost prezent fără întrerupere atât timp, deci o vizită
scurtă nu pornește încălzirea. **Exemplu** cu 10 minute: la 14:00 cineva intră
să ia o carte și iese la 14:02: biroul rămâne pe `eco`. La 14:30 cineva intră
și rămâne: la 14:40 biroul revine la program.
Prezența se numără **fără întrerupere**: un senzor de mișcare care se stinge
între mișcări (cineva stă nemișcat) reia numărătoarea. Pentru această opțiune
se potrivește mai bine un senzor de prezență (mmWave) sau unul de mișcare cu
timp lung de stingere.

## Cine folosește o cameră

O cameră se poate încălzi doar pentru unele persoane: un birou pentru cel care
lucrează acolo, o cameră de oaspeți pentru oaspeți, un dormitor pentru cei doi
care dorm în el. Opțiunea ei **Folosită de** (setările camerei, *Senzori*) îi
listează: persoane, sau comutatoare și helpere pornite cât camera e folosită
(modul oaspeți al casei, un helper propriu pentru oaspeți, comutatorul unei
grădini de iarnă).

Cât casa e acasă (cineva e acasă sau modul oaspeți e pornit):

- unul dintre ei acasă (sau un comutator din listă pornit): camera urmează
  programul;
- niciunul acasă, unul aproape (într-o zonă apropiată): `eco`, niciodată peste
  program;
- niciunul acasă sau aproape: `away`.

Întârzierile de sosire și plecare ale casei se aplică și lor, așa că o ieșire
scurtă nu răcește camera. Nivelul *away* e pe cameră: o cameră de oaspeți poate
avea un away mai blând decât restul. O persoană cu starea necunoscută păstrează
ce se știa; nimic cunoscut înseamnă acasă, ca la casă.

Cât casa însăși e plecată, aproape, pe drum spre casă sau în vacanță, camera
urmează casa, ca orice cameră. Senzorii de prezență ai casei spun că e cineva
acasă, nu cine: pentru o astfel de cameră nu contează.

**Exemplu.** Andrei și Ioana; biroul e *Folosită de* Andrei. Ioana lucrează de
acasă cât Andrei e plecat: casa e acasă, biroul trece pe `away` până se întoarce
el. Cu modul oaspeți pornit cât sunt amândoi plecați, un dormitor *Folosită de*
ei doi rămâne pe `away`, iar livingul (fără listă) și o cameră de oaspeți
*Folosită de* comutatorul modului oaspeți urmează programul.

**Ce nu face.** Preîncălzirea pe drum spre casă e a casei: senzorul de proximitate
dă distanța celei mai apropiate persoane, deci nu poate spune care vine. Camera
cuiva care e pe drum revine la program când acea persoană e acasă. Cu senzori de
ocupare, numărătoarea *Eco după lipsă de ocupare de* pornește din nou când unul
dintre ei se întoarce.

## Modul plecat

**Plecat** (*Away*) în selectul *Mod* al casei spune casei că nu e nimeni acasă,
de mână: toate camerele trec pe `away`, ca atunci când toți sunt departe, dar
fără persoane sau localizare. Rămâne așa până alegi alt mod (de obicei *Auto*).

- E sub schimbarea manuală a unei camere și sub vacanță, și peste prezență și
  program.
- Modul oaspeți are prioritate: camerele urmează programul.
- Spre deosebire de prezență, nu știe când te întorci, deci nu preîncălzește:
  înapoi pe *Auto*, camerele pleacă de la temperatura `away`. Pentru plecări cu
  întoarcerea știută, un profil cu `away` în acele ore (vezi [selectul de
  profil](04-program.ro.md#selectul-de-profil)) sau datele vacanței încălzesc la
  timp. Datele vacanței preîncălzesc doar cu modul pe *Auto*: cu *Plecat* lăsat
  pornit, camerele rămân pe `away` până e schimbat.
- E potrivit pentru o automatizare, un buton sau o tabletă: o singură schimbare
  pentru toată casa.

## Vacanța

Vacanța pune toate camerele pe `away`. Se poate porni în trei feluri:

1. **Modul *Vacanță*** (selectul *Mod* al casei): vacanță până se schimbă modul.
2. **Datele vacanței** (*Început vacanță* și *Sfârșit vacanță*, sau serviciul
   `set_vacation`): vacanța începe și se termină singură.
   - Doar cu data de sfârșit: vacanța începe acum.
   - **Preîncălzire înainte de sfârșitul vacanței** (implicit 4 ore):
     programul revine cu atâtea ore înainte de sfârșit, chiar dacă toată lumea
     e încă departe, ca să fie cald la întoarcere.
3. **Vacanța automată**: *Vacanță automată după departe timp de* (implicit 0 =
   oprită; setarea apare doar când casa are persoane). Când toți sunt departe
   atâtea ore, vacanța pornește singură.
   - Se termină când cineva ajunge *aproape* sau *acasă*, sau când e **pe drum
     spre casă** (casa se preîncălzește).
   - Dacă după asta toți sunt din nou departe (de exemplu cineva a trecut doar
     pe lângă casă), revine abia după încă atâtea ore departe.
   - Preîncălzirea dinaintea sfârșitului unei vacanțe planificate are
     prioritate față de vacanța automată.

**Modul oaspeți are prioritate față de orice vacanță** (modul, datele sau cea
automată): cât e pornit, camerele urmează programul ca și cum ar fi cineva acasă,
iar banda din card spune că vacanța e suspendată. Când e oprit, vacanța
continuă (datele și preîncălzirea rămân cum erau; vacanța automată revine
imediat, dacă atunci nu e aproape sau acasă una dintre persoane). Modul oaspeți nu se oprește
singur din cauza vacanței; pentru asta există *Modul oaspeți se oprește după*.

Într-o zi fără profil activ în program, vacanța nu aduce `away` (mai cald), ci
rămâne antiînghețul.

**Exemplu.** Plecare duminică dimineața pentru o săptămână, cu sfârșitul
vacanței sâmbăta următoare la 18:00. Cu preîncălzirea implicită de 4 ore, la
14:00 casa revine pe program, deci la 18:00 e cald.

**Exemplu de vacanță automată.** Setarea e 24 de ore. Toată lumea pleacă vineri
la 17:00 la munte, fără nicio vacanță setată. Sâmbătă la 17:00, după 24 de ore departe, casa
trece singură pe vacanță (`away`). Duminică seara, la 10 km de casă, vacanța
automată se termină și casa se încălzește.

Cardul are câmpurile pentru datele vacanței și butonul de anulare. Senzorul
*Prezență* al casei arată în atribute starea fiecărei persoane (`persons`), dacă
cineva e pe drum spre casă (`arriving`), modul oaspeți (`guest_mode`), dacă e
vacanță (`vacation_active`), dacă vacanța e suspendată de modul oaspeți
(`vacation_suspended`) sau preîncălzirea dinaintea sfârșitului ei
(`vacation_preheating`), și o schimbare care așteaptă întârzierea (`pending`,
`pending_since`).
