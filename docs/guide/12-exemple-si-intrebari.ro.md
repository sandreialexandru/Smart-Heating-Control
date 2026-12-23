# 12. Exemple și întrebări

*[English](12-examples-and-faq.md) · [Cuprins](README.ro.md)*

## Configurări complete

### A. Apartament cu centrală și un Generic Thermostat

**Ce există:** o centrală pe gaz pornită de un releu, un Generic Thermostat în
sufragerie, doi locuitori cu aplicația Home Assistant pe telefon.

1. Se creează casa: persoanele, zona orașului ca *zonă apropiată*, *Cel puțin o
   persoană e acasă*.
2. *Încălzirea întregii case*: Generic Thermostat, entitatea lui.
3. În Generic Thermostat se setează preseturile (de exemplu `home_temp` 21,
   `sleep_temp` 18, `eco_temp` 17, `away_temp` 15).
4. Opțiuni → *Vreme și sezon*: entitatea meteo, *Oprește încălzirea când e cald
   afară*, sezonul *Între date*.
5. Zona *Whole house* → *Reconfigurează camera*: senzorul ferestrei, programul,
   *Pornire anticipată*.

**Ce se întâmplă într-o zi lucrătoare** (cu programul implicit
`workday: 00:00 sleep, 06:00 home, 22:00 sleep`):

| Ora | Ce se întâmplă |
| --- | --- |
| 04:50 | Pornirea anticipată pornește centrala (de exemplu cu 70 de minute învățate înainte de 06:00) |
| 06:00 | `home`, sufrageria e deja la 21 °C |
| 08:10 | Ultimul pleacă la 08:00; după întârzierea de 10 minute starea casei e *aproape* (în oraș): `eco` |
| 17:30 | Cineva vine acasă: `home` |
| 22:00 | `sleep` |

*Sursa de căldură* rămâne goală: Generic Thermostat pornește deja centrala.

### B. Casă cu TRV-uri în fiecare cameră

**Ce există:** o centrală cu un releu Shelly în Home Assistant, TRV-uri Zigbee în
dormitor, sufragerie și birou, senzori de fereastră.

1. Se creează casa, *Încălzirea întregii case*: *Fiecare cameră se încălzește separat*.
2. Se adaugă câte o cameră: *Alte termostate / TRV-uri*, comanda *Temperatură*,
   nivelurile, senzorul de fereastră; opțional un senzor pe perete cu
   calibrare *Offset*; mișcarea robinetelor.
3. Opțiuni → *Sursa de căldură și cererea de căldură*: *Sursa de căldură* =
   releul Shelly al centralei; *Camere necesare* 1.

Acum, când un TRV cere căldură, integrarea pornește centrala; când nu mai cere
niciunul, o oprește.

### C. Încălzire electrică cu prize smart și fotovoltaic

**Ce există:** radiatoare electrice pe prize smart, senzori de temperatură în fiecare
cameră, panouri fotovoltaice cu senzor de putere exportată.

1. Fiecare cameră: *Comutator (releu)*, priza, histerezis 0,3 °C, timpi minimi
   0, senzorul camerei (obligatoriu).
2. Opțiuni → *Energie*: senzorul de surplus, *Surplus de la* 1000 W, *Ajustare
   cu surplus* +1 °C.

Ziua, cu soare, camerele urcă cu 1 °C (de exemplu 21 + 1 = 22 °C) din energia
proprie, iar seara consumă mai puțin.

### D. Ture de noapte

Cineva lucrează noaptea de luni până joi și doarme dimineața.

1. Opțiuni → *Zile lucrătoare și calendar*: *Ziua programului începe la*
   05:00.
2. Programul: `workday: 05:00 sleep, 14:00 home` și `weekend: 05:00 home`.

Ziua programului începe acum la 05:00. Vineri între 00:00 și 05:00 (încă în
tură) se folosește ziua de joi, adică profilul `workday` cu `home` de la 14:00.
La 05:00 începe ziua de vineri: somn (`sleep`) până la 14:00.

### E. Centrală cu releu și pompe de zonă

**Ce există:** o centrală pornită de un releu, două zone ale casei, fiecare cu
pompa ei pe o priză smart, și un senzor de temperatură (sau un termostat care
își raportează temperatura) în fiecare zonă.

1. Se creează casa, *Încălzirea întregii case*: *Fiecare cameră se încălzește
   separat*.
2. Opțiuni → *Sursa de căldură și cererea de căldură*: *Sursa de căldură* =
   releul centralei.
3. Se adaugă câte o cameră pentru fiecare zonă: *Comutator (releu)*,
   *Comutatoare (relee)* = priza pompei acelei zone, *Se încălzește de la sursa
   de căldură a casei* bifat, senzorul de temperatură al zonei.

O zonă care are nevoie de căldură își pornește pompa și pornește centrala; când
nu mai cere nicio zonă, centrala se oprește. Releul centralei se pune **o
singură dată**, la casă, nu la zone: un dispozitiv are un singur rol, deci
același releu nu poate fi releul a două camere.

### F. Termostatul centralei ca sursă, TRV-uri în unele camere

**Ce există:** un termostat care pornește centrala (pe hol, de exemplu),
TRV-uri în câteva camere, calorifere simple fără robinete în celelalte.

1. Se creează casa, *Încălzirea întregii case*: *Fiecare cameră se încălzește
   separat*.
2. Opțiuni → *Sursa de căldură și cererea de căldură*: *Sursa de căldură* =
   termostatul; pe pagina următoare *Pornește și oprește sursa prin temperatura
   ei* bifat și *Temperatura sursei în repaus* pentru camerele fără robinete
   (de exemplu 18,5 °C).
3. Se adaugă câte o cameră pentru fiecare cameră cu TRV-uri: *Alte termostate /
   TRV-uri*, comanda *Temperatură*.

Cât o cameră cu TRV cere căldură, termostatul primește maximul și centrala
merge; cât nu cere niciuna, termostatul își ține zona la temperatura de repaus
după propriul senzor, ceea ce încălzește și camerele fără robinete.
Termostatul nu poate fi în același timp dispozitivul unei camere. Pentru acele
camere doar la anumite ore, vezi configurarea următoare.

### G. Calorifere fără robinete, după program

**Ce există:** configurarea B sau F, plus camere cu calorifere simple (fără
TRV, fără releu) care trebuie ținute calde doar la anumite ore.

1. Se adaugă o cameră pentru ele: *Comutator (releu)*, *Comutatoare (relee)*
   lăsat gol, *Se încălzește de la sursa de căldură a casei* bifat.
2. La *Senzori de temperatură*: un senzor într-una din acele camere.
3. Programul ei: de exemplu `home` doar la orele dorite, un nivel mai jos în
   rest.

Cât acea cameră e sub țintă, pornește sursa de căldură ca orice cameră; în rest
nu cere nimic. (Fără sursă de căldură a casei, o asemenea cameră nu are nimic
care s-o încălzească: e semnalată în *Setări → Reparații*.)

### H. TRV-uri care măsoară lângă calorifer

**Ce există:** TRV-uri care citesc prea cald (stau pe calorifer) și un senzor
de cameră în fiecare cameră.

1. În cameră: senzorul camerei la *Senzori de temperatură*, *Calibrare TRV* =
   *Temperatură externă* (sau *Offset* când TRV-ul nu are intrare pentru o
   temperatură din afară).
2. Opțional *Încălzește după senzorul camerei*: camera cere atunci căldură
   după senzorul ei, nu după ce raportează TRV-ul. *Temperatura cât încălzește*
   stabilește ce primesc TRV-urile între timp: gol = maximul casei (TRV-ul
   rămâne deschis până se încălzește camera); valoarea cea mai mică = chiar
   ținta (TRV-ul se oprește singur la țintă și dacă Home Assistant e oprit).

Senzorul *Decision* al camerei arată în `device_trust` dacă raportul fiecărui
TRV e crezut și, când nu e, de ce.

### I. O centrală, mai multe circuite de încălzire

**Ce există:** o centrală, o vană de zonă sau o pompă pe fiecare etaj, pe
relee, TRV-uri în camerele fiecărui etaj.

1. Opțiuni → *Sursa de căldură și cererea de căldură*: *Sursa de căldură* =
   releul centralei, iar *Releele circuitelor* = releele etajelor.
2. În fiecare cameră, pe pagina *Sursa de căldură a casei*: *Circuit*-ul ei.

O cameră care cere căldură își deschide întâi circuitul, apoi pornește
centrala; când nicio cameră a unui circuit nu mai are nevoie, întâi se
oprește centrala, apoi se închide circuitul. Dacă un releu de circuit e scos
mai târziu din casă, camerele lui sunt semnalate în *Setări → Reparații*.

### J. TRV-uri pe centrală și un aer condiționat pe surplus solar

**Ce există:** TRV-uri în sufragerie pe o centrală pe gaz, un aer condiționat
în aceeași cameră (pompă de căldură pe încălzire), panouri solare cu un senzor
al producției.

1. Opțiuni → *Energie*: *Senzor surplus fotovoltaic*.
2. Sufragerie → *Ferestre și alte surse de căldură*: *Al doilea aparat* = aerul condiționat.
3. După program: *Folosește-l în loc, după o condiție*; *Folosit în loc cât
   timp* = *Surplus solar*; *Surplus solar de la* = 1500 W (panourile trebuie
   să acopere aerul condiționat, cam 1000 W, și să mai rămână); *Grade în plus*
   = 1.

Într-o zi însorită, după ce panourile dau 1500 W timp de 15 minute, aerul
condiționat încălzește sufrageria la 22 °C (acasă 21 + 1), iar TRV-urile se
închid; centrala pornește doar pentru celelalte camere. Când pleacă soarele,
aerul condiționat se oprește și încălzesc din nou TRV-urile. Cardul arată
*Încălzește cu AC sufragerie · surplus solar* și butoanele `Automat |
Încălzirea camerei | AC sufragerie` pentru o alegere de mână.

Cu *Folosește-l ca ajutor* pornit și el, seara aerul condiționat ajută și
caloriferele când camera e cu peste 1 °C sub țintă.

## Întrebări frecvente

**Trebuie adăugate camere?**
Nu, cu un singur termostat. Zona *Whole house* e suficientă. Camerele se adaugă
doar pentru camerele cu robinete sau termostate proprii.

**Se poate schimba temperatura de mână?**
Da. Integrarea o recunoaște ca modificare manuală și o păstrează (implicit 2
ore). Cu *Blocare modificări* pornit, schimbarea e anulată imediat.

**De ce nu pornește încălzirea?**
Primul pas e decizia camerei în card. Dacă e sub țintă și nu încălzește, cardul
spune motivul (*Nu încălzește: …*). Motive dese: fereastră deschisă, cald afară,
pauză, modul Vară, în afara sezonului, timpul minim, alte camere necesare.

**De ce camera e pe `eco` deși e cineva acasă?**
De verificat senzorul *Prezență*: poate un telefon raportează greșit (atunci
starea casei e *aproape*). Sau camera are senzori de ocupare și nu a detectat pe nimeni
de *Eco după lipsă de ocupare de* minute.

**Un nivel foarte mic în Generic Thermostat, dar camera stă mai cald.**
Nicio țintă nu poate fi sub antiîngheț. La Generic Thermostat antiînghețul e
`min_temp` al lui; pentru mai puțin, se coboară acolo.

**Pornirea anticipată pornește prea devreme sau prea târziu.**
În prima zi camera învață (până atunci folosește 60 de minute pe grad). După o
schimbare la încălzire, învățarea se poate reseta. Dacă sursa așteaptă alte
camere, așteptarea nu se învață ([capitolul 7](07-anticipare-si-invatare.ro.md)).

**Oprirea anticipată se anulează des.**
Camera se răcește mai repede decât a învățat (de exemplu ușa deschisă).
Ajută micșorarea *Opririi anticipate maxime*.

**Încălzirea s-a oprit într-o zi de toamnă însorită.**
E oprirea când e cald: media pe *Medie pe* ore a ajuns la prag. Ajută mărirea
*Medie pe* sau a pragului, sau pornirea *Folosește prognoza*, ca încălzirea să poată porni
când vine frigul.

**Casa e pe antiîngheț fără un motiv vizibil.**
Poate e o zi fără profil activ în program (camera arată alerta *Fără profil activ
în program*), modul Oprit, o fereastră deschisă sau o fereastră detectată din
scăderea temperaturii.

**Ce se întâmplă dacă Home Assistant repornește?**
Aproape totul se păstrează; nu se păstrează doar limitele TRV învățate de pe
dispozitiv ([capitolul 9](09-ferestre-manual-siguranta.ro.md#repornirea-home-assistant)).

**Cardul lipsește pe telefon („Custom element doesn't exist”), dar pe calculator merge.**
Aplicația păstrează o copie veche a paginii. În aplicația Home Assistant:
*Settings → Companion app → Troubleshooting → Reset frontend cache*, apoi
aplicația se închide complet și se deschide din nou. În browser: pagina se
reîncarcă cu Ctrl + F5.

**Merge cu mai multe case?**
Da, fiecare casă e o intrare separată a integrării. Serviciile casei cer atunci
`config_entry_id`.

**Există un aer condiționat (sau un radiator) lângă calorifere. Îl poate folosi SHC?**
Da, ca *Al doilea aparat* al camerei: în locul caloriferelor cât timp o condiție
e îndeplinită (surplus solar, curent ieftin, temperatura de afară, o entitate
proprie), sau ca ajutor când camera e mult sub țintă. Vezi [al doilea aparat al
camerei](08-sursa-si-energie.ro.md#al-doilea-aparat-al-camerei) și exemplul J.

**Merge pentru răcire (aer condiționat)?**
Nu. Integrarea e pentru încălzire.

## Ce e de făcut când ceva nu merge

1. **Decizia** camerei în card (regula și motivul).
2. **Deschide camera**: alertele ei sunt listate sub arc.
3. **Entitățile**: senzorii de temperatură, termostatul, persoanele,
   sursa de căldură; una indisponibilă explică multe.
4. **Butonul *Reevaluează*** (casa), ca decizia să fie recalculată imediat.
5. **Diagnosticul** (pagina integrării, ⋮), atașat la raportarea unei probleme
   pe GitHub: are configurația și ultimele 100 de decizii.
6. **Jurnalul de depanare**, când un dispozitiv nu face ce trebuie (pagina
   integrării, ⋮ → *Enable debug logging*): se așteaptă până
   apare problema, apoi se oprește, iar Home Assistant descarcă jurnalul. Vezi
   [capitolul 11](11-entitati-si-servicii.ro.md#jurnalul-de-depanare).
