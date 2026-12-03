# 4. Programul

*[English](04-schedule.md) · [Cuprins](README.ro.md)*

Programul spune **ce nivel se dorește cât timp cineva e acasă**. Prezența,
ferestrele și celelalte reguli îl pot coborî (de exemplu `away` când pleacă
toată lumea), dar nu îl pot ridica.

## Formatul

Un **profil** pe rând. Fiecare interval este `HH:MM nivel` și ține până la
următorul:

```
workday: 00:00 sleep, 06:00 home, 22:00 sleep
weekend: 00:00 sleep, 08:00 home, 23:00 sleep
```

Citire: în zilele lucrătoare `sleep` de la 00:00, `home` de la 06:00, `sleep`
de la 22:00 până la sfârșitul zilei. În weekend ziua începe la 08:00.

Acesta e și programul implicit al fiecărei camere noi.

- Numele profilului e liber (`workday`, `weekend`, `home_office`, `vineri`,
  `sâmbătă`…), și cu diacritice; doar `,` `:` și `#` nu se pot folosi.
- Nivelul poate fi oricare dintre `home`, `sleep`, `eco`, `away`, `comfort`,
  `activity`, sau numele date nivelurilor în setările camerei.
- Dacă primul interval nu începe la 00:00 (sau la începutul zilei, mai
  jos), până la el continuă ultimul nivel al zilei de dinainte. De exemplu, cu
  `workday: 06:00 home, 22:00 sleep`, între 00:00 și 06:00 rămâne `sleep` de la
  22:00 din ziua precedentă.

Un program greșit nu e salvat (*Program invalid*). Dacă un program salvat
devine invalid, camera folosește programul implicit și afișează alerta
*Programul e invalid (…); se folosește programul implicit*.

Cel mai ușor se editează din **card** (*Program*): o atingere pe bara unui profil
îl deschide pentru editare (celelalte profiluri rămân ca bare; o atingere pe una
o deschide pe aceea). Pe bara deschisă:

- o atingere pe o bucată arată nivelul ei, cu temperatura fiecărui nivel, ca să
  se aleagă altul, **Schimbare nouă la …** acolo unde s-a atins (în pași de 5
  minute, cu nivelul acelei bucăți) și **Șterge schimbarea de la …**;
- orele de început se trag, în pași de 5 minute;
- fiecare bucată arată nivelul și, când e loc, temperatura;
- înaintea unei schimbări spre un nivel mai cald, o bandă arată pe la
  cât începe pornirea anticipată (*~05:20*): modelul învățat al camerei, de la
  un nivel la următorul, la temperatura de afară de acum, cel mult cea mai lungă
  pornire anticipată a camerei. E o estimare (ziua respectivă poate fi mai rece
  sau mai caldă) și apare după ce camera a învățat și cât timp pornirea
  anticipată e activă;
- înaintea unei schimbări spre un nivel mai rece, o altă bandă arată
  pe la cât coboară oprirea anticipată: cât stă camera, fără căldură, în
  toleranța nivelului pe care îl lasă, cel mult cea mai lungă oprire anticipată.
  Apare după ce camera a învățat și cât timp oprirea anticipată e activă;
- mouse-ul peste o bară în editare arată ora de sub el, în pași de 5 minute.

Fiecare bandă trece în culoare de la un nivel la următorul, cum se încălzește
sau se răcește camera, cu dungi albe deasupra (înclinate într-o parte la
pornire, în cealaltă la oprire). Ambele apar și pe bara zilei de azi a camerei.

Lista de sub bară rămâne, pentru ore exacte și tastatură, iar un profil se poate
copia peste altul ([capitolul 10](10-card.ro.md)).

## Zilele fiecărui profil

Fiecare profil are **zilele lui** și e **pornit sau oprit**. Se setează din
card:

| Zile | Înseamnă |
| --- | --- |
| Toate zilele | fiecare zi |
| Zile lucrătoare | luni–vineri, fără sărbători (cu senzorul Workday) |
| Weekend | sâmbătă, duminică și sărbătorile |
| Zile anume | de exemplu doar vineri, sau luni și miercuri |

**Ce profil folosește o zi**, în această ordine:

1. un **eveniment din calendar** cu numele unui profil (chiar și al unui profil
   oprit);
2. profilul activ pentru **acea zi a săptămânii** (de exemplu un profil pentru
   miercuri e mai important decât cel de zile lucrătoare, dar doar miercurea);
3. profilul activ al **zilelor lucrătoare** sau al **weekendului**;
4. profilul activ pentru **toate zilele**;
5. niciunul: ziua rămâne pe **antiîngheț**, iar camera afișează alerta *Fără
   profil activ în program: …*.

Alerta numește datele care urmează fără profil (azi și următoarele 7 zile, cât
se citește calendarul), așa cum va merge camera de fapt: o zi acoperită de un
eveniment din calendar nu e o lipsă, o sărbătoare contează ca zi liberă. Așa, o
cameră condusă doar din calendar, cu profilele ei oprite, nu primește o alertă
falsă. Mai sigur: un profil activ pe toate zilele ca bază, iar evenimentele
schimbă doar zilele care diferă, ca să nu rămână camera pe antiîngheț dacă
calendarul nu poate fi citit.

**Profilurile active nu se suprapun.** Pornirea unui profil le oprește pe cele
active cu care s-ar suprapune: „toate zilele” se suprapune cu zilele lucrătoare
și cu weekendul, iar zilele anume se suprapun când au o zi comună. Astfel o zi
nu are niciodată două profiluri. Cardul avertizează înainte ca pornirea sau
oprirea unui profil să lase zile fără profil.

**Exemplu.** Există `workday` (zile lucrătoare), `weekend` (weekend) și
`home_office` (doar miercuri). Miercuri se folosește `home_office`, în celelalte
zile lucrătoare `workday`, sâmbăta, duminica și sărbătorile `weekend`.

## Selectul de profil

Fiecare cameră cu programul ei are un select **Profil de program**, de exemplu
`select.bedroom_schedule_profile`. Opțiunile sunt profilurile camerei și arată
**ultimul profil ales**, cât timp e pornit, și în zilele pe care nu le acoperă.
Atributul **Folosit azi** (`today`) e profilul folosit azi. Până se alege un
profil, sau după ce cel ales e oprit din card, selectul arată profilul folosit
azi.

Alegerea unui profil face exact ce face pornirea lui din card: devine activ,
profilurile active pentru aceleași zile se opresc și **rămâne așa până alegi
alt profil**. Zilele pe care nu le acoperă își păstrează profilul lor.

**Exemplu.** `workday` și `home_office` sunt amândouă pentru zile lucrătoare,
`weekend` pentru weekend. Alegi `home_office` luni: de acum zilele lucrătoare
folosesc `home_office`, sâmbăta și duminica tot `weekend` (selectul arată tot
`home_office`, iar atributul *Folosit azi* `weekend`), iar lunea următoare din nou
`home_office`, până alegi `workday`.

Fiind un select obișnuit, îl poate schimba o automatizare, un script sau un
buton din dashboard. Pentru mai multe camere odată, setează selecturile lor
într-o singură acțiune; profilurile trebuie atunci să aibă același nume în acele
camere:

```yaml
action: select.select_option
target:
  entity_id:
    - select.bedroom_schedule_profile
    - select.office_schedule_profile
data:
  option: home_office
```

Un eveniment din calendar cu numele unui profil are în continuare prioritate în
ziua lui. Selectul arată atunci acel profil, dar nu schimbă care e pornit.

## Următorul acum

Butonul **Următorul** al unei camere (în card și în panou, lângă celelalte
butoane ale camerei) mută programul ei la nivelul următor **de acum**, până la
ora la care era programată acea schimbare. De exemplu, livingul trece pe `sleep`
la 23:00, toți s-au culcat la 22:00: *Următorul* îl pune imediat pe `sleep`, iar
la 23:00 programul e oricum `sleep`, deci atunci nu se mai schimbă nimic.

- E programul, nu o modificare manuală: prezența, modurile, vacanța, ferestrele,
  camera goală se aplică în continuare peste el, ca întotdeauna.
- Pornirea optimă lucrează de la schimbarea de după (de exemplu `home` la
  06:00); oprirea optimă spre schimbarea sărită nu mai are ce face.
- Se termină singur la ora schimbării sărite, sau mai devreme când programul nu
  mai are acea schimbare ca următoare (alt profil, un scenariu, programul
  editat). Încă un **Următorul** (apare pornit cât programul e mutat), sau
  **Automat**, revine imediat.
- Se oferă doar cât camera urmează programul: nu în timpul unei porniri sau
  opriri optime (camera e deja pe nivelul următor), al unui nivel din calendar,
  al unei modificări manuale, într-o zi fără profil activ sau sub altă regulă.
- Butonul arată nivelul următor și ora lui: schimbarea următoare poate fi a doua
  zi dimineață (`home` la 06:00), iar *Următorul* încălzește atunci de acum.

La fel dintr-o automatizare sau un buton de dashboard: serviciul
[`advanced_climate.advance_schedule`](11-entitati-si-servicii.ro.md#advanced_climateadvance_schedule).

## Scenarii

Un **scenariu** pornește profiluri alese în mai multe camere odată: de exemplu
*Lucru de acasă* = `home_office` în birou și în living, `workday` în
dormitor. E o scurtătură pentru setarea selecturilor lor de profil una câte
una; nu adaugă nicio stare și nicio regulă a lui.

**Adăugare**: *Setări → Dispozitive și servicii → Smart Heating Control →
Adaugă scenariu* (lângă *Adaugă cameră*). Îi dai un nume, bifezi camerele (doar
cele cu programul lor), apoi alegi pentru fiecare cameră profilurile de pornit.
Mai multe profiluri ale unei camere sunt în regulă când acoperă zile diferite
(de exemplu `home_office` pentru zilele lucrătoare și `weekend` pentru
weekend); profilurile cu zile comune sunt refuzate. Camerele lăsate afară nu
sunt atinse. Meniul ⋮ al unui scenariu îl reconfigurează sau îl șterge.

**Folosire**: selectul **Scenariu** al casei (`select.home_scenario`), butoanele
de scenariu din card sau o automatizare:

```yaml
action: select.select_option
target:
  entity_id: select.home_scenario
data:
  option: Lucru de acasă
```

Alegerea unui scenariu face în fiecare cameră a lui ce face selectul ei de
profil: profilurile lui pornesc, cele active pe aceleași zile se opresc și
rămân așa până se schimbă. Selectul arată scenariul ale cărui profiluri sunt
toate pornite; după ce o cameră e schimbată de mână și nu se mai potrivește
niciunul, nu arată niciunul. O cameră din scenariu care nu-și poate primi
profilurile (vezi mai jos) e sărită, și când se alege scenariul, și când
selectul verifică care e pornit.

Modurile casei (Plecat, Vacanță, Oprit), prezența, ferestrele și schimbările
manuale trec în continuare peste program, ca întotdeauna; un eveniment din
calendar câștigă în ziua lui.

**Când se schimbă ceva mai târziu**:

- o cameră e redenumită: nimic de făcut, scenariul o urmează;
- o cameră e ștearsă: dispare din scenarii; un scenariu rămas fără camere
  rămâne și e semnalat în *Setări → Reparații*;
- un profil al unui scenariu e șters sau redenumit, zilele lui se suprapun acum
  cu alt profil din același scenariu, sau camera a trecut pe un schedule
  helper: camera e sărită când e ales scenariul și e semnalată în *Reparații*
  până când scenariul e reconfigurat (mesajul dispare apoi singur).

## Zile lucrătoare și sărbători

Fără senzor Workday, luni–vineri sunt zile lucrătoare. Cu senzorul integrării
**Workday** (opțiunile casei, *Zile lucrătoare și calendar*), sărbătorile sunt
tratate ca weekend. Integrarea întreabă Workday și despre următoarele 7 zile,
ca planul (și pornirea anticipată) pentru mâine să știe că mâine e sărbătoare.

## Calendarul

Opțional, se poate alege un **calendar** din Home Assistant (de exemplu un calendar
local sau Google). Titlul evenimentului contează:

- **Numele unui profil** (de exemplu `home_office`): profilul se folosește
  pentru **toată ziua** din care evenimentul acoperă o parte. Regula e aceeași
  azi și în zilele următoare, ca planul și pornirea anticipată calculate cu o
  zi înainte să corespundă cu ce se întâmplă.
- **Numele unui nivel** (de exemplu `away` sau `comfort`): nivelul se aplică
  **cât durează evenimentul**, în locul programului.

Evenimentele se citesc de la începutul zilei de azi pe următoarele 7 zile, în
fiecare oră și imediat ce se schimbă calendarul.

**Exemple.**

- Un eveniment de toată ziua „weekend” într-o zi de marți (zi liberă luată):
  marți se folosește profilul `weekend`.
- Un eveniment „weekend” marți 10:00–16:00: tot profilul `weekend`, pentru toată
  ziua de marți.
- Un eveniment „away” vineri 09:00–17:00 (un curs în altă parte): vineri între 09:00 și
  17:00 nivelul e `away`, apoi revine programul.

Regulile de mai sus de program (fereastră, prezență, siguranță) se aplică și
peste calendar.

## Începutul zilei (ture de noapte)

*Ziua programului începe la* (implicit 00:00) mută momentul în care se schimbă
ziua programului.

**Exemplu.** Cineva lucrează în ture de noapte și se culcă vineri dimineața la
04:00.
Cu începutul zilei la 05:00, intervalul de vineri 00:00–05:00 aparține încă
zilei de joi: se folosește profilul de joi (zi lucrătoare) până la 05:00, nu cel
de vineri.

## Schimbarea orei

Programul folosește ora locală, dar ține cont de momentul real:

- **toamna**, când ora 03:00–04:00 se repetă, un interval din acea oră (de exemplu
  `03:30 home`) se aplică **o singură dată**, la prima apariție; a doua oară
  camera nu se întoarce la nivelul de dinainte;
- **primăvara**, când ora 03:00–04:00 nu există, un interval din ea (`03:30`)
  începe la **04:00**, iar pornirea anticipată se calculează pentru 04:00.

## Schedule helper

În loc de programul intern se poate folosi un **Schedule helper** al Home
Assistant (*Setări → Dispozitive și servicii → Ajutoare → Program*). Integrarea
folosește un nivel cât helperul e pornit (implicit `home`) și altul cât e oprit
(implicit `sleep`).

E potrivit când există deja un astfel de helper. Programul intern e mai bogat
(mai multe niveluri, profiluri pe zile, editor în card). Un helper spune doar
următorul pornit sau oprit: nivelul următoarei lui schimbări e cel setat pentru
acea stare în setările camerei (un `preset` din datele unui bloc se vede doar
când începe blocul), iar pornirea / oprirea optimă planifică cu acel nivel.

## Ce se întâmplă la ora unei schimbări

La ora din program, camera trece pe nivelul nou. Cu **pornirea anticipată**,
încălzirea poate începe mai devreme, ca nivelul nou să fie atins exact la ora
din program; cu **oprirea anticipată**, un nivel mai rece poate începe mai
devreme ([capitolul 7](07-anticipare-si-invatare.ro.md)).

Senzorul *Următoarea schimbare* al camerei arată următoarea schimbare, iar cardul arată
în grafic ce urmează în următoarele 12 ore.

## Schimbarea programului dintr-o automatizare

Serviciul `advanced_climate.set_schedule` înlocuiește programul unei camere
([capitolul 11](11-entitati-si-servicii.ro.md#servicii)):

```yaml
action: advanced_climate.set_schedule
data:
  room: Dormitor
  schedule: |
    workday: 00:00 sleep, 06:30 home, 22:30 sleep
    weekend: 00:00 sleep, 09:00 home, 23:30 sleep
```
