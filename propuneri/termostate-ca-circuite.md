# Termostate alese ca circuite de încălzire

> **Stare (25.12.2026):** mai târziu. Nu se implementează deocamdată. Recomandarea de a aștepta și condițiile de reluare (secțiunea 7) sunt propuneri rezultate din analiză, nu decizii separate ale lui Andrei.

- Cererea: GitHub D#124 (jarvisquis, 25.12.2026)
- Cod verificat: `dev` la `05d1368` (2.7.4rc6). Rândurile citate sunt de la acest commit; numele funcțiilor sunt reperul dacă se mută.
- Analiză din citirea codului; nu s-a scris și nu s-a probat nimic.

## 1. Cererea

jarvisquis are două circuite (pardoseală și calorifere), fără relee: fiecare are câte un termostat. *Circuit relays* primește doar `switch` și `input_boolean`.

Ce și-a făcut: două comutatoare virtuale în Home Assistant. Pornit pune termostatul pe temperatura maximă a casei, oprit îl pune pe antiîngheț. Spune că merge până acum.

Limita soluției lui: SHC vede doar comutatorul. Dacă termostatul e indisponibil sau nu a luat comanda, circuitul pare tot deschis, se numără timp de încălzire și nu apare nicio alertă.

Nu știm încă cine pornește centrala la el: fiecare termostat sau altceva.

## 2. Ideea

*Circuit relays* ar primi și `climate`, fără o setare nouă. SHC ar comanda termostatul cum comandă sursa casei cu *Start and stop the source by its temperature*:

| | Ce primește termostatul |
|---|---|
| Deschis | *heat* și temperatura maximă a casei (25 °C implicit), cel mult maximul lui |
| Închis | *heat* și temperatura de antiîngheț a casei (7 °C implicit), cel puțin minimul lui |

- Comportamentul e fix: opțiunea de la sursă nu se aplică aici, fiindcă apare doar când sursa e un termostat.
- O altă țintă de pornire decât maximul casei ar cere o setare nouă, deci nu intră.
- Un termostat folosit deja într-o cameră nu poate fi și circuit (`_in_use_error`, aceeași regulă ca azi la relee).

## 3. Ce există și ce trebuie scris

| Parte | Azi | De făcut |
|---|---|---|
| Formular | `switch` și `input_boolean`: `flow_house.py:407` și `config_flow.py:539` (fără sursă) | Și `climate`, în amândouă locurile; numele și descrierea câmpului în toate limbile |
| Temperaturile | `_source_boost` (`house_source.py:767`) | Nu se poate chema direct: citește opțiunile sursei (`boiler_boost`, temperatura de repaus) și dă alerta ei. Calculul trebuie separat. |
| Comanda | `_async_switch_circuits` (241) trimite doar `turn_on` / `turn_off` | Drum separat pentru termostate, cu mod și temperatură |
| „Deschis” | `circuit_on` (234): starea e `on` | Regulă proprie pentru termostate (riscul 1) |
| Comandă neacceptată | Nu există nici la circuite, nici la sursă | Alertă nouă |
| Reîncercări | La relee, comanda pleacă la fiecare verificare cât starea nu se schimbă | Regula din rc2 de la al doilea aparat (riscul 3) |
| Răcire pusă de mână | `unmanaged_mode` există și e folosit la sursă | Verificat înaintea fiecărei comenzi către circuit |
| Indisponibil | `_check_circuits_available` (686) | Merge și aici; textul vorbește doar de releu |

`circuit_on` e folosit și de cameră (`room_heating.py:139`, `524`), de card (`room_status.py:78`) și la pornirea centralei (`house_source.py:171`, `214`, `559`). O regulă greșită acolo se vede peste tot.

## 4. Riscuri și protecții

Planul protecțiilor e al lui Andrei. Punctele 1 și 6 sunt corectate după verificarea codului.

**1. Camera rămâne rece, fiindcă SHC crede circuitul închis**
- Plan: „deschis” nu cere potrivire exactă (24,5 °C în loc de 25 °C e tot deschis), iar o comandă neacceptată dă o alertă pe card.
- Corectură: sursa casei **nu** face asta azi. `_source_is_on` (819) cere cel mult 0,05 sub ținta de pornire, deci 24,5 în loc de 25 înseamnă oprit. Sursa are alertă doar când e indisponibilă, nu și când refuză comanda. Amândouă sunt de scris.
- Nu ajunge nici că temperatura a fost trimisă: un termostat rămas la 7 °C ar părea deschis, iar centrala ar porni cu circuitul închis. „Deschis” înseamnă că e pe încălzire **și** ținta afișată chiar a urcat.
- După o repornire a Home Assistant, SHC nu mai știe ce a trimis, deci judecă după ținta afișată.

**2. Se strică la casele cu relee**
- Drum separat pentru termostate. Testele vechi trec neschimbate.

**3. Prea multe comenzi**
- Regula din rc2 (`_second_call`, `room_second.py:648`): încă o dată după 2 minute, apoi pauză de 30 de minute, după care ciclul se reia.

**4. Rămâne pornit dacă pică Home Assistant**
- Termostatul se oprește singur la maximul casei. Ghidul recomandă un maxim rezonabil. Un releu rămas pornit nu are nicio limită a lui.

**5. Nu pornește, pentru că senzorul lui e cald**
- Dacă termostatul arată deja peste maximul casei, nu cere căldură. Nu se rezolvă din cod; ghidul spune să nu stea lângă o sursă de căldură.
- Cardul poate spune de ce doar dacă termostatul raportează `hvac_action`. Motivul de azi, *its circuit (…) is off*, nu acoperă cazul: ținta e ridicată, deci circuitul pare deschis. E nevoie de un text nou.

**6. Centrala pornește prea des**
- Timpii minimi de pornire și oprire există doar la *Heat source*.
- Corectură: dacă termostatul pornește singur centrala, punerea ei și la *Heat source* **nu ajută**. SHC deschide întâi circuitul, chiar și cât sursa își așteaptă timpul minim, iar termostatul pornește centrala imediat.
- *Heat source* ajută doar când termostatul comandă numai pompa sau vana. Așa trebuie scris în ghid.

**7. Termostat pus de mână pe răcire**
- SHC îl lasă în pace și îl socotește închis, deci nu pornește centrala pentru camerele lui.

## 5. De hotărât dacă se reia

1. **Cât trebuie să urce ținta ca „deschis”?** Recomandare: deschis dacă ținta afișată e mai aproape de temperatura de pornire decât de cea de oprire. Acoperă rotunjirile și nu adaugă o marjă nouă.
2. **Ținta schimbată de mână pe termostatul de circuit?** Recomandare: SHC o pune la loc, ca la sursa casei.
3. **Un termostat al cărui interval e temperatura apei (30-80 °C)?** Recomandare: comandat prin mod, *heat* și *off*, cu o alertă, ca la sursă.

## 6. Teste minime

1. Testele vechi ale circuitelor și ale sursei, neschimbate.
2. Cu *Heat source*: termostatul urcă înaintea centralei și coboară după ce ea se oprește.
3. Fără *Heat source*: urcă și coboară după cererea camerelor.
4. Țintă rotunjită (24,5): deschis. Rămas la 7 °C: închis, cu alertă, iar centrala nu pornește pentru camerele lui.
5. Răspuns întârziat prin cloud: numărul de comenzi rămâne în limită, iar centrala pornește după confirmare.
6. Repornirea Home Assistant cu circuitul deschis și cu el închis.
7. Indisponibil, pe răcire, schimbat de mână.
8. Pauză: neatins, în afară de antiîngheț, apoi pus la loc.
9. Un releu și un termostat în aceeași casă.
10. Formularul: același termostat refuzat ca sursă, ca dispozitiv al unei camere și ca circuit în același timp.

## 7. De ce mai târziu și când se reia

**De ce nu acum**
- E o singură cerere, iar la jarvisquis merge cu comutatoarele virtuale.
- Atinge pornirea centralei: o greșeală înseamnă case reci, iarna.
- E logică nouă (starea „deschis”, alerta, reîncercările, repornirea), nu doar un tip în plus la un câmp.
- Andrei nu o poate testa acasă.

**De ce nu e respinsă:** e mai generală decât TRV-ul pe centrală ca al doilea aparat. Casele cu câte un termostat pe etaj și TRV-uri în camere pot avea nevoie de ea. Câte sunt printre utilizatori nu se știe.

**Condiții de reluare (propuse)**
- o mai cere cineva cu termostat pe fiecare circuit, sau
- la jarvisquis apar probleme pe care comutatoarele virtuale nu le pot rezolva.

Atunci: pe o ramură alpha, testată de cine o cere, fără să aștepte 2.7.4 stabil (Andrei, 25.12.2026). Întâi trebuie aflat cine pornește centrala, fiindcă de asta depinde riscul 6.

Legătura cu [al doilea aparat pe sursa casei](al-doilea-aparat-pe-sursa-casei.md): sunt independente. Dacă s-ar face amândouă, circuitele cu termostat ar apărea și în lista „De unde vine căldura”.
