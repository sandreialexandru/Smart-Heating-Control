# 11. Entități, servicii și automatizări

*[English](11-entities-and-services.md) · [Cuprins](README.ro.md)*

Numele entităților sunt date ca în interfața în română. ID-urile încep cu numele casei sau al camerei, de exemplu
`sensor.dormitor_decision`.

## Entitățile casei

| Entitate | Ce arată / face |
| --- | --- |
| *Mod* (select) | Modul: `auto`, `away`, `vacation`, `off`, `summer`. |
| *Scenariu* (select) | Scenariile casei: arată pe cel ale cărui profiluri sunt toate pornite, alege unul (vezi [capitolul 4](04-program.ro.md#scenarii)). |
| *Sursa de căldură* (select) | Doar cu o sursă secundară: `auto` (doar cu un criteriu), `primary`, `secondary`; atribute: `active` (sursa în uz), entitățile și numele ambelor, `criterion`, `switch_at` (când o schimbă Automat). Vezi [capitolul 8](08-sursa-si-energie.ro.md#sursă-secundară). |
| *Prezență* (senzor) | `home`, `nearby`, `far`; atribute: persoanele, `arriving`, `guest_mode`, `vacation_active`, `vacation_suspended`, `vacation_preheating`, `pending`, `pending_since`. |
| *Pauză* (comutator) | Pauza. |
| *Mod oaspeți* (comutator) | Modul oaspeți (starea casei rămâne *acasă*). |
| *Început vacanță*, *Sfârșit vacanță* (dată și oră) | Perioada vacanței. Un sfârșit înainte de început (sau egal cu el) e refuzat, ca la `set_vacation`. |
| *Sezon de încălzire* (senzor binar) | Dacă e sezonul de încălzire. |
| *Cald afară* (senzor binar) | Dacă încălzirea e oprită pentru că e cald. |
| *Cerere de căldură* (senzor binar) | Dacă se cere acum căldură. |
| *Diferența cererii de căldură* (senzor) | Cu cât e sub țintă camera cea mai rece dintre cele care pornesc acum sursa de căldură (o diferență de temperatură, în unitatea casei); `0` când sursa ar rămâne oprită (nicio cameră nu cere, prea puține camere cer, doar o cameră ținută deschisă); necunoscut imediat după pornirea Home Assistant, până la prima verificare periodică; indisponibil în pauză. Atribute: `room` (camera care îl dă), `last_evaluation`. Doar citire: nu schimbă nicio decizie. Pentru o sursă de căldură care poate modula (o temperatură de tur, un nivel de modulare), modul de folosire ține de utilizator; cu o sursă care modulează, camerele învață o încălzire medie, ca la o sursă secundară. |
| *Medie afară* (senzor) | Media de afară pe *Medie pe* ore; atribute: ultima valoare, motivul opririi (`cutoff_reason`: `measured`, `forecast_warm`, `forecast_cold`), media prognozei (`forecast_mean`), pragurile, prognoza, semnalul solar așteptat la fiecare 15 minute (`sun_forecast`, cu entitate meteo). |
| *Timp de încălzire* (senzor) | Ore totale de încălzire ale casei. |
| *Timp plecați*, *Timp cu camere goale*, *Timp în oprire anticipată*, *Timp cu fereastra deschisă* (senzori) | Orele totale în care casa a fost ținută sub program de fiecare regulă (plecat, vacanță sau departe; o cameră goală; oprirea anticipată; o fereastră deschisă), cât cel puțin o cameră a fost sub ea: timpul casei, nu adunat pe camere. Apar în statisticile panoului. |
| *Anulează modificările manuale* (buton) | Anulează modificările manuale din toate camerele. |
| *Șterge vacanța* (buton) | Anulează vacanța. |
| *Reevaluează* (buton) | Recalculează totul acum. |

## Entitățile unei camere

| Entitate | Ce arată / face |
| --- | --- |
| *Decizie* (senzor) | Regula care decide acum (mai jos), cu multe atribute. |
| *Temperatură țintă* (senzor) | Ținta, în unitatea casei. |
| *Temperatura camerei* (senzor) | Temperatura camerei folosită de integrare. |
| *Următoarea schimbare* (senzor) | Următoarea schimbare din program; atribute: nivelul următor, profilul. |
| *Viteză de încălzire* (senzor) | Minute pe grad cu încălzirea pornită, la temperatura camerei și cea de afară de acum; atribute: încălzirea învățată (`heating_per_hour`), curba de temperatură (`weather_curve`), câștigul solar învățat (`sun_gain`), pierderea de căldură (`loss_per_hour`), inerția (`inertia_minutes`), căldura care ajunge acum în cameră, minutele pe grad la −10 / 0 / 10 / 20 °C, progresul învățării (`hours_heating`, `hours_idle`, `hours_needed`) ([capitolul 7](07-anticipare-si-invatare.ro.md) și [Cum învață integrarea](../learning.ro.md#13-unde-se-vede)). |
| *Viteză de răcire* (senzor) | Cât de repede scade camera acum fără încălzire (gol până se învață). |
| *Timp de încălzire* (senzor) | Ore totale de încălzire ale camerei. |
| *Cerere de căldură* (senzor binar) | Dacă camera cere căldură; atributul `heating` arată dacă sursa ei merge. |
| *Fereastră deschisă* (senzor binar) | Dacă o fereastră contează acum ca deschisă. |
| *Modificare manuală* (senzor binar) | Dacă e activă o modificare manuală. |
| *Blocare modificări* (comutator) | Blocarea pentru copii. |
| *Anulează modificarea manuală* (buton) | Anulează modificarea manuală a camerei. |
| *Resetează învățarea* (buton) | Uită învățarea camerei; camera învață din nou în circa o zi. |
| *Al doilea aparat* (select) | Doar cu un al doilea aparat folosit *În loc*: *Automat* (decide condiția), *Încălzirea principală* sau *Al doilea aparat*. Atribute: `in_use` (`instead`, `help` sau gol), `criterion`, `switch_at` (când comută Automat) (vezi [capitolul 8](08-sursa-si-energie.ro.md#al-doilea-aparat-al-camerei)). |
| *Timpul de încălzire al celui de-al doilea aparat* (senzor) | Doar cu un al doilea aparat: orele lui de încălzire, separat de ale camerei. |
| *Profil de program* (select) | Ultimul profil ales cât timp e pornit, altfel cel folosit azi (atributul *Folosit azi*: profilul folosit azi); alegerea unuia îl pornește (vezi [capitolul 4](04-program.ro.md#selectul-de-profil)). Doar pentru camerele cu programul lor. |
| *Nivel Home* … *Nivel Activity*, *Temperatură „aproape”* (numere) | Temperaturile nivelurilor, doar la camerele fără Generic Thermostat. Un nivel cu nume propriu apare ca *Level „nume”*. Din 0,1 în 0,1 (și în opțiunile camerei și la ținta temporară din card): o cameră reglată după senzorul ei folosește valoarea așa cum e; un termostat o rotunjește la pasul lui (multe TRV-uri au 0,5, deci 19,8 devine acolo 20,0); unul care își spune pasul (`target_temp_step`) ține ținta în limita a jumătate din pas, așa că nu e nici modificare manuală, nici nu i se trimite din nou. |

### Stările senzorului *Decizie*

| Stare | Înseamnă |
| --- | --- |
| `starting` | Integrarea pornește încă |
| `frost_protection` | Antiîngheț |
| `maximum_temperature` | Temperatura maximă |
| `pause` | Pauză |
| `mode_off` | Modul Oprit |
| `summer` | Modul Vară |
| `out_of_season` | În afara sezonului de încălzire |
| `valve_exercise` | Mișcarea robinetelor |
| `window_open` | Fereastră deschisă |
| `other_heat` | Alt dispozitiv încălzește camera |
| `device_mode` | Un termostat pus manual pe răcire (dezumidificare, ventilator): lăsat în pace |
| `manual_override` | Modificare manuală |
| `vacation` | Vacanță |
| `house_away` | Mod plecat |
| `presence_far` | Toți sunt departe |
| `presence_nearby` | Nimeni acasă, cineva aproape |
| `room_users` | Alții sunt acasă, nimeni dintre cei care folosesc camera (opțiunea camerei *Folosită de*) |
| `room_unoccupied` | Camera neocupată |
| `room_occupied` | Cameră ocupată (*Raise when occupied*) |
| `sensor_fallback` | Senzorii de temperatură indisponibili |
| `schedule` | Programul |
| `optimal_start` | Pornire anticipată |
| `optimal_stop` | Oprire anticipată |
| `outdoor_cutoff` | Cald afară |

### Atribute utile ale senzorului *Decizie*

| Atribut | Ce conține |
| --- | --- |
| `reason`, `reason_key`, `reason_params` | Motivul (text în engleză, și cheia cu parametrii pentru traducere) |
| `preset`, `target_temperature`, `current_temperature` | Nivelul, ținta, temperatura camerei |
| `offsets` | Ajustările active |
| `energy` | Senzorii de preț și de surplus PV cu limitele ajustărilor lor (`price`: `entity`, `high`, `low`; `pv`: `entity`, `threshold`), pentru grafic; gol fără ei; nu se păstrează în istoric |
| `profile`, `next_change`, `next_preset`, `plan` | Profilul de azi, următoarea schimbare, planul următoarelor ore |
| `time_to_target` | Minutele până la țintă |
| `temperature_trend` | 1 cât camera se încălzește, −1 cât se răcește, 0 cât e stabilă sau nu se știe încă: cel puțin 0,2 °C pe oră în ultimele 30 de minute |
| `next_estimate` | Următoarea pornire / oprire anticipată: `kind`, `at`, `preset`, `minutes`, `starts_at`, `started_at`, `outdoor`, `outdoor_source`, `learned`, `sent_as`, `temperature` |
| `optimal_start_max` | Cea mai lungă pornire anticipată a camerei, în minute; gol când pornirea anticipată e oprită |
| `optimal_stop_max` | Cea mai lungă oprire anticipată a camerei, în minute; gol când oprirea anticipată e oprită |
| `integration_version` | Versiunea integrării; cardul și panoul cer reîncărcarea paginii când diferă de codul pe care îl rulează |
| `stop_forecast` | Temperatura estimată la schimbare, în timpul unei opriri anticipate |
| `humidity` | Cu senzor de umiditate: umiditatea camerei (%) |
| `surface_humidity` | Cu senzor de umiditate și temperatură de afară: umiditatea la peretele cel mai rece (%), pentru alerta de risc de mucegai ([capitolul 9](09-ferestre-manual-siguranta.ro.md)) |
| `optimal_stop_cancelled` | Dacă oprirea anticipată a fost anulată |
| `no_heat_reason` | De ce nu încălzește o cameră sub țintă |
| `override`, `hold_until` | Modificarea manuală activă și până când ține planul actual |
| `advance`, `can_advance` | Programul mutat mai devreme (schimbarea sărită și nivelul ei) și dacă *Următorul* se oferă acum |
| `alerts` | Alertele camerei |
| `window_open`, `presence`, `heat_demand`, `heating` | Stările de acum |
| `second_device` | Doar cu un al doilea aparat: `entities`, `use` (`instead`, `help` sau gol), `why` (`criterion`, `chosen`, `help`, `optimal_start`), `using`, `fallback` (de ce încălzește camera deși e dorit al doilea aparat: `unavailable`, `off_by_hand`, `cooling`, `below_minimum`, `no_temperature`), `target`, `heating`, `instead`, `help`, `choice`, `options`, `criterion`, `criterion_on`, `switch_at`, `runtime_hours`; nu e păstrat în istoric |

## Servicii

Camera se alege cu `room` (nume sau id) sau cu `entity_id` (orice entitate a
camerei sau termostatul ei). Cu mai multe case, serviciile casei cer
`config_entry_id`. Un serviciu pentru mai multe camere (`room` și `entity_id`
împreună) le verifică întâi pe toate: dacă una e refuzată, nu se schimbă
niciuna.

### `advanced_climate.set_override`

Pune un nivel sau o temperatură ca modificare manuală.

| Câmp | Ce e |
| --- | --- |
| `room` / `entity_id` | Camera |
| `preset` | Nivelul (de exemplu `comfort`); spațiile din jur și literele mari nu contează |
| `temperature` | Temperatura, în unitatea casei |
| `duration_hours` | Orele, între 0,25 și 72 (ca în opțiunile casei); gol = regula configurată pentru modificări manuale |

Se dă fie `preset`, fie `temperature`. Temperatura e limitată între antiîngheț
și maxim. O temperatură care nu e număr (`nan`, `inf`) și o durată în afara
intervalului 0,25–72 ore (inclusiv 0 sau negativă) sunt refuzate cu o eroare.

```yaml
action: advanced_climate.set_override
data:
  room: Sufragerie
  temperature: 23
  duration_hours: 3
```

### `advanced_climate.clear_override`

Revine la automat (toate camerele, dacă nu se dă o cameră; o cameră care nu există dă o eroare): modificările manuale se termină, la fel și programul mutat mai devreme (*Următorul*).

### `advanced_climate.advance_schedule`

Mută programul unei camere la nivelul următor de acum, până vine acea schimbare
(vezi [capitolul 4](04-program.ro.md#următorul-acum)); `cancel: true` revine la
program. O cameră care nu urmează acum programul (altă regulă, un nivel din
calendar, o pornire sau oprire optimă, fără nivel următor) dă o eroare, iar
atunci nicio cameră nu e schimbată.

| Câmp | Ce este |
| --- | --- |
| `room` / `entity_id` | Camera |
| `cancel` | `true`: înapoi la program, așa cum e |

```yaml
action: advanced_climate.advance_schedule
data:
  room: Living
```

### `advanced_climate.set_vacation`

Setează perioada vacanței; valori goale o anulează.

```yaml
action: advanced_climate.set_vacation
data:
  start: "2026-12-20 08:00:00"
  end: "2026-12-27 18:00:00"
```

Sfârșitul trebuie să fie după început.

### `advanced_climate.reevaluate`

Recalculează toate camerele acum.

### `advanced_climate.set_schedule`

Înlocuiește programul unei camere: `schedule` (textul) sau `profiles` (un
obiect: profil → listă de oră și nivel), opțional `profile_days` (zilele și
pornit / oprit ale fiecărui profil). Nu merge pentru camerele cu Schedule
helper (atunci se editează helperul). Un `profiles` greșit dă o eroare clară, de
exemplu *Profile "workday": every slot needs "time" and "preset"*.

Exemplu cu `profiles`:

```yaml
action: advanced_climate.set_schedule
data:
  room: Birou
  profiles:
    workday:
      - {time: "00:00", preset: sleep}
      - {time: "07:30", preset: home}
```

```yaml
action: advanced_climate.set_schedule
data:
  room: Birou
  schedule: |
    workday: 00:00 sleep, 07:30 home, 18:00 sleep
    weekend: 00:00 sleep
```

## Evenimentul `advanced_climate_decision_changed`

Apare de fiecare dată când o cameră își schimbă decizia, cu `room`,
`old_rule`, `rule`, `old_target`, `target`, `reason`.

**Exemplu de automatizare**: o notificare când o cameră trece pe fereastră
deschisă.

<!-- {% raw %} -->
```yaml
triggers:
  - trigger: event
    event_type: advanced_climate_decision_changed
    event_data:
      rule: window_open
actions:
  - action: notify.mobile_app_telefon
    data:
      message: "Fereastră deschisă în {{ trigger.event.data.room }}"
```
<!-- {% endraw %} -->

## Alte exemple de automatizări

**Musafiri**: modul oaspeți pornit (se oprește singur după *Modul oaspeți se oprește după* ore, dacă e setată o valoare).

```yaml
actions:
  - action: switch.turn_on
    target:
      entity_id: switch.acasa_guest_mode
```

**Modul Vară la 1 mai** (dacă nu se folosește
sezonul între date sau automat):

<!-- {% raw %} -->
```yaml
triggers:
  - trigger: template
    value_template: "{{ now().month == 5 and now().day == 1 }}"
actions:
  - action: select.select_option
    target:
      entity_id: select.acasa_mode
    data:
      option: summer
```
<!-- {% endraw %} -->

**Comfort la baie pentru duș**, pornit de un buton:

```yaml
actions:
  - action: advanced_climate.set_override
    data:
      room: Baie
      preset: comfort
      duration_hours: 1
```

**O cameră de obicei la 16 °C și la 22 °C cât e folosită.** Camera are un
program cu un singur start la 00:00 pe nivelul *Home*, pus la 16 °C în
*Niveluri*. Integrarea nu are o entitate climate proprie (comandă
termostatele existente, nu le înlocuiește): temperatura se schimbă cu
acțiunile ei. În editorul de automatizări: *Adaugă acțiune* → se caută
**Smart Heating Control**.

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.birou_ocupare
    to: "on"
    id: "intra"
  - trigger: state
    entity_id: binary_sensor.birou_ocupare
    to: "off"
    for: "00:15:00"
    id: "iese"
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: "intra"
        sequence:
          # 22 °C cel mult 4 ore (apoi revine singură la 16 °C)
          - action: advanced_climate.set_override
            data:
              room: Birou
              temperature: 22
              duration_hours: 4
      - conditions:
          - condition: trigger
            id: "iese"
        sequence:
          # Înapoi la program (16 °C)
          - action: advanced_climate.clear_override
            data:
              room: Birou
```

Un script cu aceeași acțiune e și el o entitate (`script.*`): se pune pe un
dashboard ca buton sau se pornește prin voce.

## Diagnosticul

Pe pagina integrării, **⋮ → Descarcă diagnosticul** dă configurația, învățarea
fiecărei camere (`thermal_model`: numerele învățate și cei 24 de candidați de
inerție cu erorile lor), cum s-au încheiat ultimele porniri anticipate (`optimal_starts`:
minutele prezise și cele reale) și ultimele 100 de decizii ale
fiecărei camere. E util la
raportarea unei probleme. Datele personale sunt lăsate deoparte (apar ca
`**REDACTED**`): destinatarii alertelor, persoanele și unde sunt, zonele
apropiate, senzorii de distanță și de timp de drum și textul evenimentului din
calendar.

## Jurnalul de depanare

Diagnosticul arată ce a decis SHC; jurnalul de depanare arată și ce a trimis și ce
au răspuns dispozitivele. Pe pagina integrării: **⋮ → Enable debug logging**, se
așteaptă până apare problema, apoi **⋮ → Disable debug logging**: Home Assistant
descarcă jurnalul. Liniile SHC încep cu `custom_components.advanced_climate` și spun:

- ce decide fiecare cameră și când cere căldură, cu temperaturile;
- fiecare comandă către un termostat, TRV, releu, entitate de calibrare, circuit
  sau sursă de căldură, înainte să fie trimisă (una care eșuează e scrisă separat);
- ce raportează apoi dispozitivul (mod, preset, țintă, dacă încălzește) și dacă
  schimbarea a fost luată drept una manuală.

Jurnalul e al întregului Home Assistant: e bine să fie verificat înainte să fie
publicat.
