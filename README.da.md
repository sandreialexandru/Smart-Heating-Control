<img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/custom_components/advanced_climate/brand/icon@2x.png" alt="Smart Heating Control" width="128" align="right">

# Smart Heating Control

[English](README.md) | [Română](README.ro.md) | [Deutsch](README.de.md) | [Nederlands](README.nl.md) | [Français](README.fr.md) | [Italiano](README.it.md) | [Español](README.es.md) | [Svenska](README.sv.md) | **Dansk** | [Русский](README.ru.md) | [Magyar](README.hu.md) | [Čeština](README.cs.md) | [Polski](README.pl.md) | [Українська](README.uk.md)

[![Home Assistant Marketplace Default](https://img.shields.io/badge/Home%20Assistant%20Marketplace-Default-41BDF5.svg?logo=homeassistant&logoColor=white)](https://hacs.xyz/)
[![Validate](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml)
[![Tests](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml)

**Kan du lide Smart Heating Control? Støt udviklingen:**

<a href="https://ko-fi.com/sandreialexandru"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Støt på Ko-fi" height="44"></a>

**Varmestyring til Home Assistant, der ved, hvem der er hjemme, lærer,
hvordan hvert rum varmes op, og fortæller dig, hvorfor den gør, som den gør.**

Varmt, når du kommer hjem, køligere, når ingen er der, ingen varme til et
åbent vindue og ingen regler at skrive. Den arbejder med det, du allerede
har: Generic Thermostat, radiatortermostater, smarte termostater eller et
simpelt relæ.

<p align="center"><a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-demo.gif?v=20261222" alt="Kortet i brug · opdigtede personer og data" width="440"></a></p>

<p align="center"><sub>Kortet i brug · opdigtede personer og data · <a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4">videoen i bedre kvalitet</a></sub></p>

## Hvad den gør

**Ved, hvem der er hjemme.** Hver person er *hjemme*, *i nærheden* (et sted
i din by) eller *langt væk*. Huset varmer for dem, der er der, holder *eco*,
mens I kun er i nærheden, går til *away*, når alle er langt væk, og begynder
med Proximity (anbefales, med retning) eller en rejsetidssensor at varme op
igen, når nogen er på vej hjem.

**Lærer hvert rum af sig selv.** Hvert rum lærer, hvor hurtigt det bliver
varmt, hvordan det køler af, hvor langsomt dets radiatorer eller gulvvarme
reagerer, hvordan en kedel med varmekurve giver mere i kulde og, med en
vejrentitet, hvor meget solen varmer det. Så begynder det at varme lige
tidligt nok til at være varmt til tiden og stopper tidligere, når rummet
alligevel holder varmen. Intet at indstille: et rum skal bruge omkring et
døgn, 4 timer med varme og 4 uden.

**Tidsplaner, der passer til din uge.** Profiler for hverdage, weekender,
enkelte dage eller helligdage (fra Workday-integrationen), en kalender, der
vælger dagens profil, eller en eksisterende tidsplanhjælper. Rediger dem i
kortet ved at trække i tiderne.

**Åbne vinduer og manuelle ændringer klares.** En vinduessensor eller et
pludseligt temperaturfald sænker varmen; naborummene kan følge med. Drej på
en termostat i hånden, og ændringen gælder, så længe du har valgt, hvorefter
tidsplanen vender tilbage.

**Kender vejret.** Slukker for varmen, når det er varmt udenfor (også ud fra
prognosen), holder en fyringssæson, giver ekstra varme i hård frost og
sænker et solrigt rum.

**Energi.** Starter kedlen kun, når et rum har brug for det, følger en
dynamisk elpris eller solcelleoverskud, skifter til en anden varmekilde
(varmepumpen, mens solen skinner, kedlen, når det er meget koldt) og tæller
opvarmningstiden pr. dag, uge eller måned.

**Sikker.** Altid frostbeskyttelse, en maksimal temperatur, hver kommando
kontrolleres og sendes igen, hvis den ikke nåede frem, advarsler om åbne
vinduer, utilgængelige enheder, svage batterier og **skimmelrisiko** ved den
koldeste væg, og en ugentlig motionering af ventilerne.

**Forklarer sig selv.** Hvert rum har en sensor *Beslutning* med reglen, der
vandt, og hvorfor, en hændelse ved hver ændring og diagnosticering med de
seneste 100 beslutninger.

**Passer til dit hus.** Generic Thermostat (kun forindstillingen vælges; din
termostat arbejder videre som før), radiatortermostater med kalibrering fra
en rumsensor, andre termostater, relæer. °C eller °F pr. hus. På dansk,
engelsk, rumænsk, tysk, nederlandsk, fransk, italiensk, spansk, svensk,
russisk, ungarsk, tjekkisk, polsk og ukrainsk.

## Kortet

Et Lovelace-kort følger med integrationen og bliver selv tilføjet til
dashboardets ressourcer.

<table>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-hero.png?v=20261222" alt="Huset og dets rum" width="360"><br><sub>Huset og dets rum</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-details.png?v=20261222" alt="Hvad et rum har lært" width="360"><br><sub>Hvad et rum har lært</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-chart.png?v=20261222" alt="7 dages historik og de næste 12 timer, med den temperatur rummet forventer" width="720"><br><sub>7 dages historik og de næste 12 timer, med den temperatur rummet forventer</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-light.png?v=20261222" alt="Sæt et niveau eller en temperatur for en tid" width="360"><br><sub>Sæt et niveau eller en temperatur for en tid</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-compact.png?v=20261222" alt="Kompakt: én flise pr. rum" width="360"><br><sub>Kompakt: én flise pr. rum</sub></td>
  </tr>
</table>

```yaml
type: custom:smart-heating-control-card
```

I hjørnet kan et åbent rum vise et billede og et lys efter temperaturen, fra blå
til orange (begge er slået fra som standard).

Hver del kan skjules; mulighederne står i
[guiden](docs/guide/10-card.md) (på engelsk).

## Panelet

En side for sig selv i sidepanelet, **SHC**, for alle brugere: hele huset på
én skærm, hvert rums tidsplan for ugen frem (kopieres til andre rum med ét
tryk), statistik (opvarmningstid og temperaturer pr. dag, uge eller måned, og
hvornår hvert rum varmer, time for time), historikken over beslutninger og
advarsler med de aktuelle advarsler øverst, rummenes luftfugtighed med
skimmelrisikoen og alle rummenes enheder med deres batteri. Intet at sætte
op; detaljerne står i [guiden](docs/guide/13-panel.md) (på engelsk).

<table>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-rooms.png?v=20261222" alt="Hele huset på én skærm, rummene grupperet efter etage · opdigtede personer og data" width="720"><br><sub>Hele huset på én skærm, rummene grupperet efter etage</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-schedule.png?v=20261222" alt="Hvert rums uge frem, med kalenderen · opdigtede personer og data" width="360"><br><sub>Hvert rums uge frem, med kalenderen</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-stats.png?v=20261222" alt="Opvarmningstid mod udetemperaturen · opdigtede personer og data" width="360"><br><sub>Opvarmningstid mod udetemperaturen</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-heatmap.png?v=20261222" alt="Hvornår hvert rum varmer, time for time · opdigtede personer og data" width="360"><br><sub>Hvornår hvert rum varmer, time for time</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-devices.png?v=20261222" alt="Luftfugtighed og skimmelrisiko, hver enhed med sit batteri · opdigtede personer og data" width="360"><br><sub>Luftfugtighed og skimmelrisiko, hver enhed med sit batteri</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-rooms.png?v=20261222" alt="På en telefon · opdigtede personer og data" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-room.png?v=20261222" alt="På en telefon · opdigtede personer og data" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-schedule.png?v=20261222" alt="På en telefon · opdigtede personer og data" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-heatmap.png?v=20261222" alt="På en telefon · opdigtede personer og data" width="180"></td>
  </tr>
</table>

<p align="center"><sub>På en telefon · opdigtede personer og data</sub></p>

## Kom i gang

[![Åbn din Home Assistant og tilføj dette repository](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=sandreialexandru&repository=Smart-Heating-Control&category=integration)

1. **Installer** fra **Marketplace** (**Indstillinger → Marketplace**, Home
   Assistant 2026.11 eller nyere): søg efter **Smart Heating Control** og
   installer den, eller åbn den med knappen ovenfor; genstart Home Assistant,
   hvis den beder om det. Før 2026.11 gøres det samme i HACS, efterfulgt af en
   genstart. Uden nogen af dem kopieres `custom_components/advanced_climate`
   til `config/custom_components`, og der genstartes.
2. **Tilføj huset**: **Indstillinger → Enheder og tjenester → Tilføj
   integration → Smart Heating Control**, eller med denne knap:

   [![Åbn din Home Assistant og tilføj Smart Heating Control](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=advanced_climate)

   Vælg personerne og termostaten, der varmer huset, så er du færdig for et
   hus med én termostat.
3. **Tilføj rum** (valgfrit) med egne ventiler eller termostater fra
   integrationens side, og sæt kortet på et dashboard.

Kræver Home Assistant **2026.6.0** eller nyere.

<a href="https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/configurator.png?v=20261222" alt="Konfiguratoren: hvert valg forklaret, med hvad det ændrer og et eksempel" width="420" align="right"></a>

**I tvivl om, hvad du skal vælge?** Den
[interaktive konfigurator](https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html)
(på engelsk eller rumænsk) begynder med, hvad der varmer dit hjem, og udfylder
de svar, der passer, går gennem hver formular, forklarer hvert valg med hvad
det ændrer og et eksempel, og slutter med en oversigt over, hvad der skal
indstilles, og de problemer den fandt (for eksempel en enhed i to roller).
Download filen, og åbn den i en browser.

<br clear="right">

## Dokumentation

Dokumentationen findes på engelsk og rumænsk.

| Dokument | Hvad det dækker |
|---|---|
| [Guide](docs/guide/README.md) | Trin for trin, med enkle ord: hver indstilling, hver type opvarmning, eksempler |
| [Testet med](docs/tested-with.md) | De enheder, som brugere har bekræftet |
| [Hvordan integrationen lærer](docs/learning.md) | Rummodellen, med gennemregnede eksempler og simuleringer |
| [Reference](docs/reference.md) | Hver regel, sensor, attribut, tjeneste og kortmulighed, i tekniske detaljer |
| [Specifikation](docs/SPEC.md) | Den fulde specifikation |
| [Ændringer](CHANGELOG.md) | Hvad der er ændret, version for version |

## Spørgsmål og idéer

- Et spørgsmål om opsætningen: i [Q&A-diskussionerne](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/q-a).
- En idé eller et ønske: i [Ideas-diskussionerne](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/ideas), hvor andre kan stemme. Hvordan ønsker afgøres: [CONTRIBUTING](CONTRIBUTING.md).
- En fejl: et [issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/new/choose).
- Nye versioner: i [Announcements](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/announcements).

## Oversættelser

Integrationen og kortet: engelsk (også britisk engelsk), rumænsk, tysk,
nederlandsk, fransk, italiensk, spansk, svensk, dansk, russisk, ungarsk, tjekkisk, polsk og ukrainsk.
Dokumentationen: engelsk og rumænsk.

De danske tekster er nye. Lyder noget mærkeligt eller ikke, som du ville
sige det? Hjælp til i [dette issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/12).

## Støtte

Hvis Smart Heating Control er nyttig for dig, kan du give mig en kop kaffe
på [Ko-fi](https://ko-fi.com/sandreialexandru). Tak!

## Licens

MIT
