# 8. Sursa de căldură și energia

*[English](08-heat-source-and-energy.md) · [Cuprins](README.ro.md)*

## E nevoie de *Sursa de căldură*?

Depinde cine pornește centrala:

| Situația | *Sursa de căldură* |
| --- | --- |
| Un **Generic Thermostat** pornește centrala (prin releul lui) | **Niciuna.** GT pornește deja centrala; cu GT pe zona *Whole house* formularul nu oferă o sursă de căldură. |
| Un **releu** al camerei pornește direct centrala sau un radiator | **Niciuna.** Releul e deja comandat de integrare; cu un releu pe zona *Whole house* formularul nu oferă o sursă de căldură. |
| **TRV-uri** sau robinete de zonă, iar centrala are un releu sau un termostat în Home Assistant | **Se alege centrala** (sau releul ei). Integrarea o pornește când camerele cer căldură. |
| TRV-uri, iar centrala e pornită de un termostat care **nu e în Home Assistant** | Nu se poate alege nimic. Merge, dar învățarea nu e sigură ([capitolul 7](07-anticipare-si-invatare.ro.md#când-nu-se-recomandă)). |

De ce contează: un TRV doar deschide sau închide robinetul caloriferului. Dacă
centrala nu pornește, caloriferul rămâne rece.

Alegerea completă a configurării, pentru fiecare tip de locuință, e în
[capitolul 2](02-instalare-si-casa.ro.md#ce-configurare-aleg-pentru-casa-mea).
Un dispozitiv folosit de zona *Întreaga casă* sau de o cameră nu poate fi și
*Sursă de căldură* (un dispozitiv, un singur rol).

**Un termostat (Generic Thermostat sau altul) sau un releu pe toată casa, plus
camere cu TRV-uri.** Centrala merge atunci doar când zona întregii case cere
căldură (după propriul senzor). O cameră cu TRV care are nevoie de căldură cât
acel senzor e cald rămâne rece: integrarea nu poate porni centrala pentru ea.
Soluția: releul centralei ca *Sursă de căldură* în loc de pe toată casa (cu un
termostat care pornește și el centrala, un releu legat în paralel cu el), sau
termostatul folosit ca *Sursă de căldură* (cu *Pornește și oprește sursa prin temperatura ei*) în loc de pe toată casa.

## Cum comandă integrarea sursa de căldură

Sursa poate fi un `switch`, un `input_boolean` sau un `climate` (de exemplu
termostatul centralei). Un `switch` sau un `input_boolean` e pornit și oprit.

Un `climate` (un termostat Hive, Nest, Tado sau Netatmo, un Generic Thermostat)
pornește centrala doar după ținta și senzorul lui: trecut pe `heat` cu o țintă
mică, nu o pornește. De aceea, cu **Pornește și oprește sursa prin temperatura
ei** (pornit implicit) rămâne pe încălzire și primește:

- ca să **pornească**: *Temperatura maximă* a casei (implicit 25 °C), nu peste
  maximul termostatului;
- ca să se **oprească**: *Temperatura sursei în repaus*, implicit temperatura de
  *Antiîngheț* a casei (7 °C), nu sub minimul lui. La antiîngheț nu încălzește
  între timp după senzorul lui, dar protejează casa la îngheț dacă Home
  Assistant se oprește.

**Temperatura sursei în repaus** (opțională, doar cu *Pornește și oprește sursa prin temperatura ei*): o valoare mai mare,
de exemplu 17,5 °C, îl lasă pe termostat să țină zona lui la acea temperatură,
după senzorul lui, cât nicio cameră nu cere căldură. Util când încălzește și
calorifere **fără TRV** (un termostat pe hol, TRV-uri doar în unele camere):
acele camere sunt ținute cam la acea temperatură, iar o cameră cu TRV care cere
căldură primește în continuare maximul. Trebuie să fie sub maximul casei. Nu
ridicați pentru asta *Antiînghețul* casei: e și temperatura modului Oprit și a
unei ferestre deschise, și cea mai mică valoare pe care o poate avea un nivel.

O țintă pusă manual pe el e readusă. Fără *Pornește și oprește sursa prin temperatura ei*, sau pentru un termostat fără
temperatură țintă, i se schimbă doar modul: `heat` (sau `auto`, dacă nu are
`heat`) la pornire și `off` la oprire; atunci încălzește după ținta lui, care
trebuie să fie peste senzorul lui. Dezactiveaz-o pentru o pompă de căldură sau
o centrală cu curbă de încălzire sau temperatură a apei proprii: acestea rămân
controlate de dispozitiv. Opțiunea apare când sursa principală sau cea
secundară e termostat și se aplică amândurora.

> **Exemplu (un Hive pe hol, TRV-uri în camere):** livingul cere căldură, Hive
> primește 25 °C și pornește centrala deși pe hol sunt 20 °C; când livingul s-a
> încălzit primește 7 °C și centrala se oprește.

**Pornește** sursa când:

- cer căldură cel puțin *Camere necesare pentru pornirea sursei* camere
  (implicit 1, adică oricare; [camerele secundare](#când-încălzește-o-cameră) nu
  se numără), sau
- o cameră e în **antiîngheț** și are nevoie de căldură. Antiînghețul pornește
  sursa singur, fără camerele necesare și chiar în pauză.

> **Doar o cameră trebuie să pornească centrala** (de exemplu living-ul, cu
> termostatul pe care l-a avut mereu): *Poate porni sursa de căldură a casei*
> rămâne pornit la acea cameră și se oprește la celelalte, care devin camere
> secundare. Pot porni centrala și mai multe camere (living-ul și dormitorul),
> restul secundare. Asta înlocuiește *Camera de referință* din versiunile
> dinainte de 2.6.5.

**Oprește** sursa când nu mai e îndeplinită condiția.

**Timpii minimi**: *Timp minim pornită* și *Timp minim oprită* (implicit 0,
adică fără așteptare: sursa urmează imediat cererea de căldură). Cu o valoare
mai mare protejează centrala de porniri și opriri dese, pentru centralele fără
protecție proprie la cicluri scurte. Se respectă și peste o repornire a Home
Assistant. Când un timp minim se termină, integrarea verifică imediat din nou.

> [!WARNING]
> **TRV-uri pe toate caloriferele: bypass sau un calorifer fără TRV.**
>
> Când ultima cameră nu mai cere căldură (a ajuns la țintă), TRV-urile ei
> primesc ținta și decid singure: multe se închid complet (senzorul lor e lângă
> caloriferul cald), unele lasă robinetul puțin deschis. Sursa de căldură merge
> până la capătul timpului minim pornită, dacă e setat unul, iar căldura rămasă
> în ea și în țevi tot are nevoie pe unde să treacă. Instalația ar trebui să
> lase apa să circule, ca și cu TRV-uri mecanice obișnuite: un bypass automat,
> o centrală cu bypass intern sau un calorifer fără TRV (de obicei în baie).
> Fără așa ceva, se alege un *Timp minim pornită* mic sau 0 (implicit) și se
> poate folosi *Ține deschis ultimul TRV* (mai jos).

**Ține deschis ultimul TRV** (oprit implicit; doar cu o *Sursă de căldură* și
o cameră cu TRV-uri pe ea):
când nu mai cere căldură nicio cameră, TRV-urile ultimei camere care a cerut
rămân deschise, ca restul de căldură din sursă și din țevi să aibă pe unde
trece, ca printr-un bypass, iar robinetul să nu se mai miște noaptea (mai puțin
zgomot, mai puțină baterie). Când se opresc mai multe camere deodată, e aleasă
cea mai departe sub țintă.

- TRV-urile primesc temperatura maximă a camerei (în limita maximului
  TRV-ului); cele comandate *Pornit / oprit* rămân pornite. Și cele comandate
  prin *Preset* primesc acea temperatură, ca la mișcarea robinetelor, iar
  apoi din nou presetul lor.
- Între timp camera nu cere căldură: sursa rămâne oprită. Ținta ei rămâne cea
  a regulii ei (cardul o arată, cu motivul *Ținut deschis pentru sursa de
  căldură*).
- Se termină când altă cameră cere căldură, când camera e preluată de o regulă
  mai puternică (fereastră, modificare manuală, pauză, modul Oprit sau Vară,
  în afara sezonului, cald afară, mișcarea robinetelor) sau când camera însăși
  e destul de rece ca să ceară căldură (ținta minus toleranța la rece); TRV-urile
  primesc atunci din nou ținta.
- Ce accepți când o pornești: camera se poate încălzi peste țintă (cu căldura
  rămasă în instalație), iar învățarea ei sare peste timpul cât e ținută
  deschisă (un calorifer deschis ar arăta ca o cameră care se răcește încet).
- Camerele cu relee, cu Generic Thermostat sau care nu se încălzesc de la
  sursa casei nu sunt ținute deschise niciodată.

**Se încălzește la ocazie** (pe cameră, oprit implicit; doar pentru o cameră
cu TRV-uri sau relee care se încălzește de la *Sursa de căldură*, nu pentru un
Generic Thermostat, care își decide singur releul): cât centrala merge pentru
alte camere, o cameră care e puțin sub țintă, cu mai puțin decât toleranța la rece (implicit
0,3 °C), deci încă nu cere căldură, își deschide TRV-urile sau releul și se
încălzește până la țintă. Ar cere curând și ar porni din nou centrala; așa
centrala pornește mai rar.

La o **cameră secundară**, care nu pornește niciodată centrala, folosește la
confort: camera prinde căldura cât centrala merge pentru alte camere, ca să nu
rămână sub țintă până când altă cameră pornește din nou centrala.

- TRV-urile primesc temperatura maximă a camerei, ca la ținerea deschisă;
  releul e pornit. Ținta camerei rămâne cea a regulii ei (cardul arată motivul
  *Încălzită la ocazie: centrala merge deja pentru alte camere*).
- Între timp camera nu cere căldură: nu pornește centrala, nu o ține pornită
  și nu se numără la *Camere necesare*.
- Se termină la țintă, când se oprește centrala sau când camera e preluată de
  o regulă mai puternică (fereastră, modificare manuală, pauză, modul Oprit sau
  Vară, cald afară, oprirea optimă). Un TRV care încă încălzește în toleranța
  la rece după aceea nu pornește din nou centrala; sub ea, camera cere căldură
  ca de obicei.
- Odată încălzită la ocazie până la țintă, camera nu mai e încălzită la ocazie
  până nu coboară cu toată toleranța la rece și cere singură (altfel un senzor cu o zecime de grad ar
  porni-o și opri-o din nou și din nou). Când i se schimbă ținta (de exemplu
  de la 18 la 21 °C la 06:00), se verifică din nou față de ținta nouă.
  Asta e valabil doar pentru încălzirea la ocazie: o cameră care a ajuns la
  țintă prin încălzirea ei obișnuită (a cerut căldură) poate fi încălzită la
  ocazie mai târziu.
- Cu un circuit, doar cât acel circuit e deja deschis (nu se pornește o pompă
  pentru câteva zecimi de grad). Învățarea ei sare peste acest timp, ca la
  ținerea deschisă.
- Cu *Ține deschis ultimul TRV*: camera ținută deschisă nu se încălzește la
  ocazie. Când altă cameră cere căldură și camera ținută deschisă e în
  toleranța la rece, trece direct la încălzirea la ocazie: TRV-urile ei rămân
  deschise, fără să primească ținta între timp.

**În pauză** integrarea nu comandă nici sursa, nici releele circuitelor, cu o
singură excepție: antiînghețul, pentru care pornește circuitul camerei și sursa
și le oprește din nou când nu mai e nevoie (și după o repornire în timpul
pauzei). Un circuit deja pornit sau oprit la începutul pauzei rămâne cum e.

**Imediat după pornirea Home Assistant**, până la prima verificare periodică
(*Verificare periodică la*), sursa și releele circuitelor rămân cum au fost
găsite, tot cu excepția antiînghețului: dispozitivele arată starea restaurată
până raportează din nou, iar un *heating* vechi al unui TRV ar porni sursa
pentru câteva secunde. Camerele primesc oricum comenzile imediat. Adăugată sau
reîncărcată cât Home Assistant rulează, integrarea comandă sursa imediat.

**Exemplu cu camere necesare.** Patru camere cu TRV și *Camere necesare*
2. Doar dormitorul cere căldură: centrala nu pornește, iar cardul arată în
dormitor *Nu încălzește: așteaptă alte camere: 1 din 2 cer căldură*. Când cere
și sufrageria, centrala pornește.

## Circuite de încălzire

Unele case au mai multe circuite de încălzire pe aceeași centrală, fiecare cu
pompa sau ventilul lui de zonă: încălzire în pardoseală și calorifere, parterul
și etajul. Centrala nu trebuie să meargă cât toate circuitele sunt închise.

1. În opțiunile casei, la sursa de căldură, alege **Releele circuitelor**
   (`switch` sau `input_boolean`), câte unul pe circuit. Fără *Sursă de
   căldură* vezi [Ventile de zonă fără sursă de căldură](#ventile-de-zonă-fără-sursă-de-căldură).
2. La fiecare cameră pe centrală, alege-i **Circuitul** (pasul de după
   dispozitive; apare doar când casa are relee de circuit). O cameră fără
   circuit merge ca înainte.

Ce face integrarea:

- Când o cameră cere căldură, releul circuitului ei e pornit **întâi**, apoi
  centrala.
- Când nicio cameră a unui circuit nu mai are nevoie de el, centrala se oprește
  **întâi** (după timpul ei minim pornit, dacă e setat), apoi releul. Cât altă
  cameră ține centrala pornită, un circuit care nu mai e necesar e închis
  imediat.
- Centrala nu e pornită pentru o cameră al cărei circuit e oprit (indisponibil
  sau oprit de mână): cardul spune *circuitul ei (…) e oprit*.
- O cameră secundară nu își deschide circuitul; încălzește cât circuitul ei e
  deschis pentru altă cameră.
- Antiînghețul deschide circuitul și pornește centrala.
- *Ține deschis ultimul TRV* ține deschise TRV-urile acelei camere, dar
  circuitul ei se închide după ce se oprește centrala, ca o pompă să nu meargă
  toată noaptea.
- O cameră care așteaptă *Camere necesare* nu își deschide circuitul:
  circuitele se deschid doar când urmează să pornească centrala.
- În pauză circuitele nu sunt comutate, cu excepția antiînghețului.
- Un releu de circuit indisponibil mai mult de *Alertă când un dispozitiv e
  indisponibil mai mult de* e o alertă importantă: camerele circuitului lui nu
  primesc căldură, iar cu *Camere necesare* peste 1 centrala poate să nu
  pornească nici pentru celelalte camere (pompele lor pot merge atunci fără
  ea). Releul trebuie reparat sau circuitele casei schimbate.
- Fără întârzieri: releul nu așteaptă pornirea pompei sau deschiderea
  ventilului.

### Ventile de zonă fără sursă de căldură

Ventilele de zonă legate prin fir la centrală (câte unul pe etaj, de exemplu)
o pornesc singure când se deschid, prin contactul lor de capăt: centrala nu e
în Home Assistant, doar releele ventilelor. Atunci lasă *Sursa de căldură*
goală: pagina următoare cere doar **Releele circuitelor**, iar fiecare cameră
primește **Circuitul** la pasul de după dispozitive.

- Ventilul unui circuit se deschide cât o cameră a lui cere căldură și se
  închide imediat ce nu mai cere niciuna (nu e nicio centrală de așteptat).
  Centrala urmează ventilele.
- *Camere necesare*, camerele secundare și timpii minimi țin de o sursă de
  căldură: aici nu se aplică; orice cameră cu circuit și-l deschide.
- Antiînghețul deschide ventilul; în pauză ventilele nu sunt comutate, cu
  excepția antiînghețului.
- Cardul spune *circuitul ei (…) e oprit* cât o cameră cere căldură și
  ventilul ei e închis sau indisponibil, iar alerta pentru ventil indisponibil
  merge ca mai sus.
- Timpul de încălzire și învățarea urmează camerele (nu e nicio sursă de
  urmărit), ca într-o casă fără sursă.

## Sursă secundară

Unele case au două surse de căldură pentru aceleași camere: o pompă de căldură
lângă centrală, o centrală pe gaz lângă una electrică. Merge doar una odată.

1. În opțiunile casei, la sursa de căldură, alege **Sursa secundară** sub
   *Sursa de căldură* (aceleași tipuri: `switch`, `input_boolean`, `climate`).
2. Pe pagina următoare, **Alegerea automată a sursei** (opțional), apoi pe
   ultima pagină ce îi trebuie și **Timpul de comutare**.

Casa primește apoi selectul *Sursa de căldură*, iar cardul un rând de butoane
cu numele celor două aparate: `Automat | Centrală | Pompă`.

- **Principală** sau **Secundară**: încălzește doar acea sursă, orice ar zice
  criteriul. O alegere de mână se aplică imediat.
- **Automat** (doar cu un criteriu): decide criteriul, *on* = sursa secundară:

| Criteriu | Sursa secundară încălzește cât… | Folosește |
| --- | --- | --- |
| Surplus PV | senzorul PV e peste prag | *Senzor surplus fotovoltaic* și *Surplus de la* (Energie) |
| Frig afară | afară e sub *Sursa secundară sub* | senzorul exterior sau entitatea meteo |
| Curent ieftin | prețul e cel mult *Preț mic până la* | senzorul de preț (Energie) |
| Entitate proprie | entitatea aleasă e pornită | orice `binary_sensor`, `input_boolean` sau `switch` |

Apar doar criteriile pe care casa le are setate. Sursa se schimbă doar după ce
criteriul a rămas schimbat cât *Timpul de comutare* (implicit 15 min), ca un nor
să nu comute sursele de colo-colo. Cardul arată sursa în uz și, cât Automat
așteaptă, când se schimbă. Cât criteriul e necunoscut (senzorul lui e
indisponibil), sursa rămâne cum e; o întrerupere mai scurtă decât *Timpul de
comutare* nu reia așteptarea de la început, una mai lungă da.

Exemplu: centrala ca sursă de căldură, pompa ca sursă secundară, criteriul
*Surplus PV*. Cât panourile dau peste prag încălzește pompa (iar cu *Ajustare cu
surplus* camerele urcă puțin, ca pardoseala să strângă căldură); seara preia
centrala.

Sau invers: pompa ca sursă de căldură, centrala pe gaz ca sursă secundară,
criteriul *Frig afară* sub −5 °C.

Ce face integrarea:

- Sursa care nu e în uz e ținută oprită (un termostat cu boost, la temperatura
  de repaus). La o schimbare, întâi se oprește cea veche, după timpul ei minim
  pornită; apoi pornește cea nouă, după timpul ei minim oprită. Fiecare sursă
  își are timpii ei minimi.
- Dacă sursa aleasă e indisponibilă și cealaltă merge, încălzește cealaltă.
  Indisponibilă mai mult decât *Alertă când un dispozitiv e indisponibil mai
  mult de*: un avertisment care spune care încălzește între timp; amândouă
  indisponibile: alerta importantă, ca la o singură sursă. La revenire
  încălzește din nou cea aleasă; dar dacă între timp criteriul a trecut pe cea
  care deja încălzește și așteaptă timpul de comutare, aceea continuă (nu cea
  aleasă câteva minute și apoi înapoi) și devine cea aleasă după ce criteriul a
  ținut.
- Camerele, circuitele, *Camere necesare*, timpii minimi și pauza merg ca la o
  singură sursă. În pauză sursele nu sunt comutate, în afară de antiîngheț.
- Învățarea camerelor e una pentru ambele surse: o pompă pe pardoseală
  încălzește mai încet decât centrala, așa că camerele învață o medie.
- La *Surplus PV* folosește producția panourilor sau un surplus care include
  pompa: un senzor de export scade imediat ce pornește pompa, iar sursele s-ar
  schimba de colo-colo.
- O pompă legată doar pe pardoseală (caloriferele rămân pe centrală) nu e
  acoperită: ar trebui să meargă amândouă odată, pe circuite diferite. Acolo se
  folosește o automatizare. Un aparat hibrid care alege singur (un termostat
  pentru ambele) nu are nevoie de sursă secundară.

## Al doilea aparat al camerei

Multe camere au și altceva care încălzește, pe lângă calorifere sau pardoseală:
un aer condiționat, o pompă de căldură aer-aer, un radiator electric, un panou
cu infraroșu, un port-prosop pe o priză smart. **Al doilea aparat** al camerei
îl lasă pe SHC să îl pornească și să îl oprească singur, doar pentru acea
cameră. Sursa de căldură a casei (și sursa ei secundară) rămâne cum e.

Se alege în opțiunile camerei, la **Ferestre și alte surse de căldură**: câmpul **Al doilea
aparat** (un termostat `climate` sau un releu, de exemplu un `switch`). Cu un
aparat ales, după program urmează formularele **Al doilea aparat**. Fără el nu
se schimbă nimic și nu se mai cere nimic.

Nu poate fi un dispozitiv al camerei și nici unul dintre *Alte dispozitive care
încălzesc camera*: acelea sunt aparatele folosite de mână, pe care SHC doar le
citește.

### Două feluri de folosire

| Comutator | Ce face al doilea aparat |
| --- | --- |
| **Folosește-l în loc, după o condiție** | Cât timp o condiție e îndeplinită, încălzește camera **în locul** încălzirii ei. Dispozitivele camerei se retrag, ca atunci când [alt dispozitiv încălzește camera](09-ferestre-manual-siguranta.ro.md#alt-dispozitiv-încălzește-camera), iar camera nu mai cere nimic sursei casei. Altfel stă oprit. |
| **Folosește-l ca ajutor** | Cât timp camera e mult sub țintă, încălzește **împreună cu** încălzirea camerei și se oprește aproape de țintă. |

Trebuie ales cel puțin unul; pot fi pornite amândouă. Cu amândouă: cât timp
condiția e îndeplinită încălzește doar al doilea aparat; altfel încălzește
camera, iar al doilea aparat ajută când camera e mult sub țintă.

*În loc* nu e oferit pentru caloriferele simple (fără TRV, fără releu): ele
încălzesc oricând merge centrala, deci nu se pot retrage. Acolo al doilea aparat
poate doar ajuta.

Al doilea aparat e socotit un aparat care își face singur căldura (un aer
condiționat, un calorifer electric). **Un TRV pe centrală pus ca al doilea aparat
nu pornește centrala și nu deschide un circuit**: primește apă caldă doar cât
merge centrala pentru încălzirea camerei sau pentru alte camere și cât circuitul
lui e deschis. Folosit ca ajutor, centrala merge atunci deja pentru încălzirea
camerei; circuitul lui trebuie să fie deschis (fără releu de circuit sau deschis
pentru alte camere). Folosit în loc, camera nu cere nimic centralei, deci
caloriferul rămâne rece dacă nu cer căldură alte camere.

### Formularele

**Al doilea aparat: cum e folosit** arată doar ce se aplică:

| Câmp | Când | Implicit | Ce face |
| --- | --- | --- | --- |
| Cum e comandat termostatul | un aparat `climate` | Temperatură | *Temperatură*: primește ținta camerei și o ține cu senzorul lui (majoritatea aparatelor de aer condiționat). *Pornit / oprit după senzorul camerei*: temperatura camerei îl pornește și îl oprește, cu toleranțele camerei; cât e pornit primește ținta camerei plus 2 °C (în limita maximului casei), ca să încălzească, iar un aparat rămas pornit când Home Assistant se oprește nu încălzește până la maxim. Un releu e comandat mereu după temperatura camerei. |
| Folosit în loc cât timp | În loc | Surplus solar | Condiția: *Surplus solar*, *Curent ieftin*, *Blând afară*, *Frig afară*, *Entitatea ta*. Sunt oferite doar cele pe care casa le are configurate. |
| Comută după ce condiția a ținut | În loc | 15 min (0 – 240) | Cât trebuie să rămână schimbată condiția până comută camera, ca un nor să nu o comute încoace și încolo. |
| Grade în plus pe al doilea aparat | În loc | 0 (0 – 3 °C) | Cât încălzește în loc, ținta lui e mai mare cu atât, de exemplu 2 face din 19 °C 21 °C, ca energia ieftină să fie stocată în căldură. Nu la Plecat și nici la protecția la îngheț, niciodată peste temperatura maximă. **Înlocuiește** ajustarea casei pentru surplus la acest aparat (nu se adună). |
| Ajută când camera e sub țintă cu | Ajutor | 1 °C (0,2 – 5) | Ajutorul pornește la atât sub țintă. Se oprește aproape de țintă: la toleranța la rece a camerei sub ea, sau la jumătate din această valoare când aceea e mai mică. |
| Ajută și la pornirea optimă | Ajutor, cu pornirea optimă activă | oprit | La o pornire optimă al doilea aparat ajută de la început, ca nivelul să fie atins mai repede. |
| Ajută doar cât timp o condiție e îndeplinită | Ajutor fără În loc | oprit | Ajutorul doar cât timp o condiție e îndeplinită (de exemplu curent ieftin), aleasă pe formularul următor. Cu În loc pornit, ajutorul nu are o condiție a lui. |

Apoi, doar când condiția are nevoie de o valoare, **Al doilea aparat:
condiția**:

| Condiție | Câmp | Implicit |
| --- | --- | --- |
| Surplus solar | *Surplus solar de la*: valoarea pe care trebuie să o atingă senzorul de surplus al casei | 1000 W |
| Blând afară / Frig afară | *Temperatura de afară*: folosit cât e mai cald (Blând) sau mai frig (Frig) afară decât atât | 5 °C |
| Entitatea ta | *Entitate*: folosit cât e pornită (`binary_sensor`, `input_boolean`, `switch`) | – |

*Curent ieftin* nu cere nicio valoare: folosește senzorul de preț și *Preț mic
până la* (sau entitatea de preț mic) ale casei, ca la [tariful
dinamic](#tariful-dinamic).

Cele 5 °C de la *Blând afară* sunt doar un punct de plecare: se pune
temperatura de afară de la care aparatul încălzește destul de bine (sau destul
de ieftin). Exemplu: un aer condiționat mai ieftin decât gazul peste 3 °C
primește *Blând afară* și 3 °C.

La *Surplus solar* contează puterea aparatului: un senzor al puterii trimise în
rețea scade imediat ce aparatul pornește, iar camera ar comuta încoace și
încolo. Producția panourilor evită asta.

Verificările formularelor: un releu (sau un termostat pornit și oprit) cere un
senzor de temperatură în cameră; o condiție cere ce folosește casa pentru ea
(senzorul fotovoltaic, senzorul de preț și prețul mic, senzorul de afară sau
vremea).

### Ce urmează

În loc, al doilea aparat primește ținta pe care ar avea-o camera: programul,
nivelurile, pornirea și oprirea optimă, prezența, *Folosită de*, vacanța,
Plecat, schimbările manuale. Stă oprit, iar încălzirea camerei decide, cu:

- o fereastră deschisă, modul *Oprit*, *Vară*, în afara sezonului de
  încălzire, cald afară (pragul de afară);
- protecția la îngheț: minimul e ținut de încălzirea camerei;
- o schimbare manuală făcută pe dispozitivele camerei (un TRV rotit de mână):
  e ținută ca orice schimbare manuală, implicit 2 ore, pe încălzirea camerei.

În pauză nu i se trimite nimic: rămâne cum era, deci dacă încălzea, încălzește
în continuare. Unul pornit și oprit după temperatura camerei (un releu sau un
termostat comandat *Pornit / oprit*) e totuși oprit când camera ajunge la
temperatura maximă a casei. După pauză SHC decide din nou.

**Scos din cameră cât încălzește**, e oprit o singură dată după salvare, și în
pauză, dar numai dacă SHC l-a pornit. Unul pornit de mână, pus pe răcire sau
folosit în continuare de SHC (altă cameră, sursa, un circuit) nu e atins. Un
aparat indisponibil atunci e oprit când revine. La fel pentru releul camerei (sau
termostatul comandat *Pornit / oprit*) și pentru o cameră ștearsă.

O temperatură pusă de mână pe al doilea aparat cât încălzește în loc devine
schimbarea manuală a camerei, ținută pe al doilea aparat. O temperatură pusă
din card merge tot la al doilea aparat.

Încălzirea camerei preia imediat, iar cardul spune de ce, când al doilea aparat:

- e indisponibil (dacă trebuie oprit tocmai atunci, e oprit imediat ce revine:
  rămâne al lui SHC până e văzut oprit, și peste restart);
- a fost oprit de mână (până se termină condiția sau se schimbă alegerea);
- a fost pus de mână pe răcire, uscare sau ventilație (e lăsat în pace);
- nu poate coborî până la țintă (de exemplu un aer condiționat cu minimul de
  16 °C și un nivel Eco de 15 °C);
- ar fi comandat după temperatura camerei, iar camera nu o are acum;
- e un termostat fără modul *Heat* (doar *auto* sau *heat/cool*): ar putea răci
  o cameră mai caldă decât ținta, deci nu e folosit niciodată (nici formularul nu
  îl acceptă).

**Cum e comandat.** Ca termostatele camerei: o temperatură arătată în limita a
jumătate din pasul lui e considerată ținută (un aer condiționat cu pasul de 1 °C
care arată 22 pentru 21,7 nu primește valoarea din nou și nici nu e luat drept
schimbare manuală), iar un raport întârziat cu o valoare mai veche, în minutele
de după o comandă (aparatele care răspund prin cloud), nu e o schimbare făcută
de mână. O comandă pe care nu o ia e trimisă încă o dată după 2 minute, apoi nu
mai e trimisă timp de o jumătate de oră, ca un aparat care piuie la fiecare
comandă să nu primească una la câteva minute.

Cât al doilea aparat încălzește în loc, camera nu ține niciodată un ventil
deschis pentru centrală și nu e încălzită în plus; exercițiul ventilelor
așteaptă să se termine.

Un aparat comandat după temperatura camerei (un releu sau *Pornit / oprit după
senzorul camerei*) respectă *Timp minim pornit* și *Timp minim oprit* ale camerei, când
camera le are. *Blocare modificări* a camerei acoperă și al doilea aparat: o
temperatură pusă pe el sau oprirea lui sunt anulate cât SHC îl folosește.
Indisponibil mai mult decât *Alertă când un dispozitiv e indisponibil mai mult
de*: aceeași alertă ca pentru dispozitivele camerei.

Un aer condiționat pornit de mână (nu de SHC) contează ca alt dispozitiv care
încălzește camera: camera se retrage, ca la *Alte dispozitive care încălzesc
camera*.

Un dispozitiv pornit (sau care încălzește) în momentul în care e adăugat ca al
doilea dispozitiv este preluat de SHC de la început: SHC îl oprește când camera
nu are nevoie de el, deci nu trebuie oprit înainte. Pornit de mână după aceea,
contează ca mai sus.

### Alegerea camerei

Cu *În loc* pornit, camera primește selectul **Al doilea aparat**, iar cardul
un rând de butoane sub arc: `Automat | Principal | Al doilea` (numele aparatului
apare când cursorul stă pe *Al doilea* și în etichetă).

- **Automat**: decide condiția.
- **Principal** (*Încălzirea principală* în select) sau **Al doilea** (*Al
  doilea aparat*): încălzește doar acela, orice ar zice condiția. O alegere de
  mână se aplică imediat.

Sub *Acum* o etichetă spune ce încălzește și de ce: *Încălzește cu AC · surplus
solar · 23 °C*, *AC ajută · mult sub țintă* sau *AC oprit de mână: încălzește
încălzirea camerei*. O atingere deschide aparatul. O cameră strânsă, o
dală și lista de camere a panoului arată o iconiță mică cât al doilea aparat
încălzește sau ajută.

### Timpul de încălzire și învățarea

Timpul de încălzire al celui de-al doilea aparat e separat: senzorul *Timpul de
încălzire al celui de-al doilea aparat*, un rând *Al doilea aparat · azi* sub
timpul de încălzire al camerei, în detaliile cardului (o atingere schimbă
perioada, ca la al camerei), și un rând sub camera lui în *Statistici* din panou,
pe aceeași scară, fără procent (procentele sunt ale încălzirii camerelor).
Timpul de încălzire al camerei numără doar încălzirea ei. *Istoricul* din panou
arată când a pornit al doilea aparat (în loc sau ca ajutor, și de ce), când s-a
oprit sau când nu a putut fi folosit.

Cât încălzește al doilea aparat, învățarea camerei așteaptă: camera se
încălzește mai repede decât prin încălzirea ei și ar strica ce a învățat. Nici
alerta *Încălzire fără efect* nu apare atunci.

### Exemple

- **Calorifere cu TRV și un aer condiționat, panouri solare.** În loc, *Surplus
  solar* de la 1500 W, 2 grade în plus. La prânz aerul condiționat încălzește
  sufrageria la 23 °C (21 + 2), TRV-urile se închid, centrala nu pornește pentru
  acea cameră; seara preiau TRV-urile.
- **Încălzire în pardoseală și un radiator electric.** Ajutor, 1,5 °C, cu
  pornirea optimă. Într-o dimineață rece radiatorul pornește odată cu
  pardoseala și se oprește aproape de țintă, iar pardoseala continuă singură.
- **Centrală și pompă de căldură aer-aer în dormitor.** În loc după *Blând
  afară* peste 3 °C, plus Ajutor. Toamna încălzește doar pompa; în ianuarie
  încălzesc caloriferele, iar pompa ajută când camera e mult sub țintă.
- **Baie cu calorifere simple și un port-prosop pe o priză.** E oferit doar
  Ajutorul; camera are nevoie de senzorul ei de temperatură, care comandă
  priza.
- **O cameră cu Generic Thermostat.** Al doilea aparat merge la fel: Generic
  Thermostat se retrage cât timp acesta încălzește în loc.
- **Zona Toată casa.** Poate avea și ea un al doilea aparat, de exemplu un aer
  condiționat într-un apartament deschis. Folosit în loc, sursa de căldură se
  oprește pentru toată casa cât timp condiția e îndeplinită (camerele fără aer
  condiționat nu primesc căldură între timp); ca ajutor, doar adaugă.

## Când „încălzește” o cameră

Pentru învățare și pentru timpul de încălzire, o cameră **încălzește doar cât
merge sursa ei**:

- Generic Thermostat: când spune că încălzește (`hvac_action`);
- releu: când e pornit;
- termostat pornit / oprit: când raportează că încălzește (`hvac_action`),
  altfel când e pornit;
- termostat sau TRV comandat prin *Temperatură*: când raportează că încălzește
  (`hvac_action`), altfel de la toleranța la rece sub temperatura setată până
  la toleranța la cald peste ea, ca un releu;
- cu *Sursa de căldură* setată: în plus, doar cât merge și sursa (nu și pentru o
  cameră cu *Se încălzește de la sursa de căldură a casei* oprit).

**Camere cu încălzirea lor.** Într-o casă cu *Sursă de căldură*, o cameră
încălzită altfel (radiator electric, pompă de căldură, aer condiționat) are *Se
încălzește de la sursa de căldură a casei* oprit, la pasul dispozitivelor. Atunci
nu pornește centrala (nici la *Camere necesare*, nici pentru antiîngheț) și
încălzește cât merge propriul dispozitiv.

**Camere secundare.** O cameră pe centrală poate fi făcută secundară: la pasul de
după dispozitivele ei, *Poate porni sursa de căldură a casei* oprit (implicit
pornit; apare doar când camera se încălzește de la sursa casei). O cameră
secundară nu pornește niciodată centrala pentru ea, nu se numără la *Camere
necesare* și nu e camera rece din *Alertă
când o cameră rămâne mai rece cu*; TRV-urile, vanele sau releele ei se deschid totuși cât e sub țintă,
deci primește căldură doar cât centrala merge pentru altă cameră. Potrivit
pentru camere care nu trebuie să fie reci, dar nici calde la o oră anume:
balcoane închise, camera de oaspeți, hol, debara. Într-o zi blândă centrala
poate merge puțin, așa că o cameră secundară poate rămâne ore întregi sub țintă.
Antiînghețul pornește totuși centrala pentru ea, din motive de siguranță.
Învățarea și timpul ei de încălzire se numără doar cât merge centrala, ca la
orice cameră de pe centrală. O cameră secundară care cere căldură nu oprește
*Ține deschis ultimul TRV*.

O cameră care cere căldură în timp ce sursa așteaptă alte camere se răcește, iar
asta se învață ca pierdere de căldură. Cât timp starea sursei e necunoscută, nu se învață
nimic.

## Când nu încălzește o cameră sub țintă

Cardul spune de ce, iar senzorul *Decizie* are atributul `no_heat_reason`:

| Motiv | Ce înseamnă |
| --- | --- |
| camera e în toleranța termostatului | e foarte puțin sub țintă, termostatul încă așteaptă |
| în toleranța la rece de … | releul așteaptă să coboare la ținta − toleranța la rece |
| oprită mai devreme: căldura deja dată duce camera la ~… | *Folosește inerția învățată*: camera se mai încălzește singură până acolo |
| releul așteaptă timpul minim pornit / oprit | protecția releului |
| sursa de căldură așteaptă timpul minim pornit / oprit | protecția centralei |
| așteaptă alte camere: X din Y cer căldură | *Camere necesare* |
| cameră secundară: primește căldură când altă cameră pornește sursa de căldură | *Poate porni sursa de căldură a casei* oprit |
| circuitul ei (…) e oprit: pompa sau ventilul nu merge | releul circuitului camerei e oprit sau indisponibil, vezi [Circuite de încălzire](#circuite-de-încălzire) |
| sursa de căldură e oprită / starea ei e necunoscută | centrala nu merge sau nu se știe |
| termostatul e oprit | termostatul camerei e pe `off` |

## Alerte legate de sursă

- **Sursa de căldură indisponibilă** mai mult de *Alertă când un dispozitiv e
  indisponibil mai mult de* (implicit 15 minute): atunci nu se încălzește
  deloc, nici pentru antiîngheț. Cu o [sursă secundară](#sursă-secundară) care
  merge, încălzește ea între timp, iar alerta e doar un avertisment.
- **Releu de circuit indisponibil** mai mult de același timp: camerele
  circuitului lui nu primesc căldură (vezi [Circuite de
  încălzire](#circuite-de-încălzire)).
- **Alertă când o cameră rămâne mai rece cu** (la opțiunile *Alerte*, implicit
  0 = oprit, apare doar cu mai multe camere): o cameră rămâne cu atâtea grade sub
  țintă în timp ce altele sunt calde (robinet blocat, fereastră uitată deschisă).

## Dacă Home Assistant se oprește

Integrarea pornește și oprește centrala, releele și TRV-urile; dacă Home
Assistant se oprește (o eroare, o actualizare, o cădere de curent la mașina
lui), ce era pornit rămâne pornit până merge din nou. Două lucruri limitează
asta:

- un releu care se oprește singur când nu primește comenzi un timp (multe relee
  ESPHome și Zigbee au o astfel de opțiune, cu nume ca *auto off* sau
  *inching*);
- termostatul sau limita proprie a centralei, păstrată ca ultimă limită: pune-o
  puțin peste camera cea mai caldă dorită, nu la maxim.

TRV-urile sunt mai sigure: țin temperatura trimisă ultima dată.

## Tariful dinamic

Cu un *Senzor preț energie* (de exemplu Nord Pool, Tibber):

- la **preț mare** (*Preț mare de la* sau peste) se adaugă *Ajustare la preț
  mare* (implicit −1 °C): casa e puțin mai rece cât e scump;
- la **preț mic** (*Preț mic până la* sau sub) se adaugă *Ajustare la preț mic*
  (implicit +0,5 °C): casa se încălzește puțin mai mult cât e ieftin.

Pragurile sunt în unitatea senzorului (de exemplu lei/kWh). Dacă un prag e
gol, ajustarea lui nu se folosește.

**Praguri care se mută cu prețurile.** La un tarif dinamic, un preț e mare sau
mic față de celelalte ore, nu față de un număr fix. Fiecare prag poate veni în
schimb dintr-o entitate (*Preț mare de la (entitate)*, *Preț mic până la
(entitate)*): un senzor template sau un `input_number`. Se folosește valoarea
ei de acum în locul celei fixe, urmărită când se schimbă; cât nu are valoare
(indisponibilă, necunoscută), ajustarea ei nu se aplică. De exemplu cu 15% peste
și cu 10% sub prețul mediu al zilei:

```yaml
template:
  - sensor:
      - name: "Prag preț mare"
        unit_of_measurement: "€/kWh"
        state: "{{ (state_attr('sensor.energy_price', 'average') | float(0) * 1.15) | round(3) }}"
      - name: "Prag preț mic"
        unit_of_measurement: "€/kWh"
        state: "{{ (state_attr('sensor.energy_price', 'average') | float(0) * 0.90) | round(3) }}"
```

Numele atributului (`average` mai sus) depinde de integrarea de preț; unele dau
orele următoare doar printr-o acțiune, caz în care e nevoie de un senzor
template cu declanșator.

**Exemplu** (valori alese): preț mare de la 1,20, ajustarea implicită −1 °C,
`home` 21 °C. Când prețul e 1,35, ținta e 21 − 1 = 20 °C.

## Surplusul fotovoltaic

Cu un *Senzor surplus fotovoltaic* (puterea trimisă în rețea, în W): cât
surplusul e cel puțin *Surplus de la* (implicit 1000 W), se adaugă *Ajustare cu
surplus* (implicit +0,5 °C). Util doar cu încălzire electrică sau pompă de
căldură: energia proprie e folosită în loc să fie vândută ieftin. Cu centrală
și pompă de căldură, [sursa secundară](#sursă-secundară) poate și să treacă pe
pompă cât e surplus.

Ajustările de energie se adună cu celelalte (compensare, câștig solar), suma e
limitată la ±3 °C și nu se aplică niciodată unui antiîngheț
([capitolul 6](06-vreme.ro.md#cum-se-adună-ajustările)).

## Timpul de încălzire

- **Timp de încălzire** al fiecărei camere: cât timp a încălzit camera (cât a
  mers sursa ei).
- **Timp de încălzire** al casei: cât timp a mers sursa de căldură; fără sursă,
  cât timp a încălzit cel puțin o cameră.
- **Cerere de căldură** (senzor binar) al casei: dacă se cere acum căldură; al
  camerei: dacă cere camera, cu atributul `heating` (dacă sursa ei merge).

Senzorii de timp sunt totaluri crescătoare (ore), deci Home Assistant le
păstrează în statisticile pe termen lung. Cardul arată timpul pe zi, săptămână
sau lună ([capitolul 10](10-card.ro.md)).
