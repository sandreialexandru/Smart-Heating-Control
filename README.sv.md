<img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/custom_components/advanced_climate/brand/icon@2x.png" alt="Smart Heating Control" width="128" align="right">

# Smart Heating Control

[English](README.md) | [Română](README.ro.md) | [Deutsch](README.de.md) | [Nederlands](README.nl.md) | [Français](README.fr.md) | [Italiano](README.it.md) | [Español](README.es.md) | **Svenska** | [Dansk](README.da.md) | [Русский](README.ru.md) | [Magyar](README.hu.md) | [Čeština](README.cs.md) | [Polski](README.pl.md) | [Українська](README.uk.md)

[![Home Assistant Marketplace Default](https://img.shields.io/badge/Home%20Assistant%20Marketplace-Default-41BDF5.svg?logo=homeassistant&logoColor=white)](https://hacs.xyz/)
[![Validate](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml)
[![Tests](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml)

**Gillar du Smart Heating Control? Stöd utvecklingen:**

<a href="https://ko-fi.com/sandreialexandru"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Stöd på Ko-fi" height="44"></a>

**Värmestyrning för Home Assistant som vet vem som är hemma, lär sig hur
varje rum värms upp och berättar varför den gör det den gör.**

Varmt när du kommer hem, svalare när ingen är där, ingen värme till ett
öppet fönster och inga regler att skriva. Den fungerar med det du redan har:
Generic Thermostat, termostatventiler, smarta termostater eller ett enkelt
relä.

<p align="center"><a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-demo.gif?v=20261222" alt="Kortet i användning · påhittade personer och data" width="440"></a></p>

<p align="center"><sub>Kortet i användning · påhittade personer och data · <a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4">videon i bättre kvalitet</a></sub></p>

## Vad den gör

**Vet vem som är hemma.** Varje person är *hemma*, *i närheten* (någonstans
i din stad) eller *borta*. Huset värmer för den som är där, håller *eco*
medan ni bara är i närheten, går till *away* när alla är långt borta och
börjar, med Proximity (rekommenderas, med riktning) eller en sensor för
restid, värma igen när någon är på väg hem.

**Lär sig varje rum själv.** Varje rum lär sig hur snabbt det blir varmt, hur
det svalnar, hur trögt dess element eller golvvärme reagerar, hur en panna
med värmekurva ger mer när det är kallt och, med en väderentitet, hur mycket
solen värmer det. Sedan börjar det värma precis så tidigt att det är varmt i
tid, och slutar tidigare när rummet ändå håller värmen. Inget att ställa in:
ett rum behöver ungefär ett dygn, 4 timmar med värme och 4 utan.

**Scheman som passar din vecka.** Profiler för vardagar, helger, enskilda
dagar eller helgdagar (från Workday-integrationen), en kalender som väljer
dagens profil, eller en befintlig schemahjälpare. Redigera dem i kortet genom
att dra i tiderna.

**Öppna fönster och manuella ändringar tas om hand.** En fönstersensor eller
ett plötsligt temperaturfall sänker värmen; grannrummen kan följa med. Vrid
på en termostat för hand så gäller ändringen så länge du valt, sedan kommer
schemat tillbaka.

**Känner av vädret.** Stänger av värmen när det är varmt ute (även enligt
prognosen), håller en eldningssäsong, ger extra värme vid sträng kyla och
sänker ett soligt rum.

**Energi.** Startar pannan bara när ett rum behöver det, följer ett
dynamiskt elpris eller solelsöverskott, byter till en andra värmekälla
(värmepumpen medan solen skiner, pannan när det är mycket kallt) och räknar
uppvärmningstiden per dag, vecka eller månad.

**Säker.** Alltid frostskydd, en högsta temperatur, varje kommando
kontrolleras och skickas igen om det inte kom fram, varningar för öppna
fönster, otillgängliga enheter, svaga batterier och **mögelrisk** vid den
kallaste väggen, och en veckovis motionering av ventilerna.

**Förklarar sig själv.** Varje rum har en sensor *Beslut* med regeln som
vann och varför, en händelse vid varje ändring och diagnostik med de senaste
100 besluten.

**Passar ditt hus.** Generic Thermostat (bara förinställningen väljs; din
termostat fungerar som förut), termostatventiler med kalibrering från en
rumssensor, andra termostater, reläer. °C eller °F per hus. På svenska,
engelska, rumänska, tyska, nederländska, franska, italienska, spanska,
danska, ryska, ungerska, tjeckiska, polska och ukrainska.

## Kortet

Ett Lovelace-kort följer med integrationen och läggs till bland
instrumentpanelens resurser av sig självt.

<table>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-hero.png?v=20261222" alt="Huset och dess rum" width="360"><br><sub>Huset och dess rum</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-details.png?v=20261222" alt="Vad ett rum har lärt sig" width="360"><br><sub>Vad ett rum har lärt sig</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-chart.png?v=20261222" alt="7 dagars historik och de kommande 12 timmarna, med temperaturen rummet väntar sig" width="720"><br><sub>7 dagars historik och de kommande 12 timmarna, med temperaturen rummet väntar sig</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-light.png?v=20261222" alt="Ställ in en nivå eller en temperatur en stund" width="360"><br><sub>Ställ in en nivå eller en temperatur en stund</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-compact.png?v=20261222" alt="Kompakt: en ruta per rum" width="360"><br><sub>Kompakt: en ruta per rum</sub></td>
  </tr>
</table>

```yaml
type: custom:smart-heating-control-card
```

I hörnet kan ett öppet rum visa en bild och ett ljus efter temperaturen, från
blått till orange (båda är av som standard).

Varje del kan döljas; alternativen finns i
[guiden](docs/guide/10-card.md) (på engelska).

## Panelen

En egen sida i sidofältet, **SHC**, för alla användare: hela huset på en
skärm, varje rums schema för veckan framåt (kopieras till andra rum med ett
tryck), statistik (uppvärmningstid och temperaturer per dag, vecka eller
månad, och när varje rum värms timme för timme), historiken över besluten och
varningarna med de aktuella varningarna överst, rummens luftfuktighet med
mögelrisken och alla rummens enheter med sitt batteri. Inget att ställa in;
detaljerna finns i [guiden](docs/guide/13-panel.md) (på engelska).

<table>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-rooms.png?v=20261222" alt="Hela huset på en skärm, rummen grupperade per våning · påhittade personer och data" width="720"><br><sub>Hela huset på en skärm, rummen grupperade per våning</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-schedule.png?v=20261222" alt="Varje rums vecka framåt, med kalendern · påhittade personer och data" width="360"><br><sub>Varje rums vecka framåt, med kalendern</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-stats.png?v=20261222" alt="Uppvärmningstid mot utetemperaturen · påhittade personer och data" width="360"><br><sub>Uppvärmningstid mot utetemperaturen</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-heatmap.png?v=20261222" alt="När varje rum värms, timme för timme · påhittade personer och data" width="360"><br><sub>När varje rum värms, timme för timme</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-devices.png?v=20261222" alt="Luftfuktighet och mögelrisk, varje enhet med sitt batteri · påhittade personer och data" width="360"><br><sub>Luftfuktighet och mögelrisk, varje enhet med sitt batteri</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-rooms.png?v=20261222" alt="På en telefon · påhittade personer och data" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-room.png?v=20261222" alt="På en telefon · påhittade personer och data" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-schedule.png?v=20261222" alt="På en telefon · påhittade personer och data" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-heatmap.png?v=20261222" alt="På en telefon · påhittade personer och data" width="180"></td>
  </tr>
</table>

<p align="center"><sub>På en telefon · påhittade personer och data</sub></p>

## Kom igång

[![Öppna din Home Assistant och lägg till detta repository](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=sandreialexandru&repository=Smart-Heating-Control&category=integration)

1. **Installera** från **Marketplace** (**Inställningar → Marketplace**,
   Home Assistant 2026.11 eller senare): sök efter **Smart Heating Control**
   och installera den, eller öppna den med knappen ovan; starta om Home
   Assistant om den ber om det. Före 2026.11 görs samma sak i HACS, följt av
   en omstart. Utan någon av dem, kopiera `custom_components/advanced_climate`
   till `config/custom_components` och starta om.
2. **Lägg till huset**: **Inställningar → Enheter och tjänster → Lägg till
   integration → Smart Heating Control**, eller med den här knappen:

   [![Öppna din Home Assistant och lägg till Smart Heating Control](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=advanced_climate)

   Välj personerna och termostaten som värmer huset, så är du klar för ett
   hus med en termostat.
3. **Lägg till rum** (valfritt) med egna ventiler eller termostater, från
   integrationens sida, och sätt kortet på en instrumentpanel.

Kräver Home Assistant **2026.6.0** eller senare.

<a href="https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/configurator.png?v=20261222" alt="Konfiguratorn: varje val förklarat, med vad det ändrar och ett exempel" width="420" align="right"></a>

**Osäker på vad du ska välja?** Den
[interaktiva konfiguratorn](https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html)
(på engelska eller rumänska) börjar med vad som värmer ditt hem och fyller i
de svar som passar, går igenom varje formulär, förklarar varje val med vad
det ändrar och ett exempel, och slutar med en sammanfattning av vad som ska
ställas in och de problem den hittat (till exempel en enhet i två roller).
Ladda ner filen och öppna den i en webbläsare.

<br clear="right">

## Dokumentation

Dokumentationen finns på engelska och rumänska.

| Dokument | Vad det tar upp |
|---|---|
| [Guide](docs/guide/README.md) | Steg för steg, med enkla ord: varje inställning, varje typ av uppvärmning, exempel |
| [Testad med](docs/tested-with.md) | Enheterna som användare har bekräftat |
| [Hur integrationen lär sig](docs/learning.md) | Rummodellen, med genomräknade exempel och simuleringar |
| [Referens](docs/reference.md) | Varje regel, sensor, attribut, tjänst och kortalternativ, i tekniska detaljer |
| [Specifikation](docs/SPEC.md) | Den fullständiga specifikationen |
| [Ändringar](CHANGELOG.md) | Vad som ändrats, version för version |

## Frågor och idéer

- En fråga om inställningen: i [Q&A-diskussionerna](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/q-a).
- En idé eller ett önskemål: i [Ideas-diskussionerna](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/ideas), där andra kan rösta. Hur önskemål avgörs: [CONTRIBUTING](CONTRIBUTING.md).
- Ett fel: ett [issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/new/choose).
- Nya versioner: i [Announcements](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/announcements).

## Översättningar

Integrationen och kortet: engelska (även brittisk engelska), rumänska, tyska,
nederländska, franska, italienska, spanska, svenska, danska, ryska, ungerska, tjeckiska, polska och ukrainska.
Dokumentationen: engelska och rumänska.

De svenska texterna är nya. Låter något konstigt eller inte som du skulle
säga det? Hjälp till i [det här issuet](https://github.com/sandreialexandru/Smart-Heating-Control/issues/12).

## Stöd

Om Smart Heating Control är till nytta för dig kan du bjuda mig på en kaffe
på [Ko-fi](https://ko-fi.com/sandreialexandru). Tack!

## Licens

MIT
