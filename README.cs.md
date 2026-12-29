<img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/custom_components/advanced_climate/brand/icon@2x.png" alt="Smart Heating Control" width="128" align="right">

# Smart Heating Control

[English](README.md) | [Română](README.ro.md) | [Deutsch](README.de.md) | [Nederlands](README.nl.md) | [Français](README.fr.md) | [Italiano](README.it.md) | [Español](README.es.md) | [Svenska](README.sv.md) | [Dansk](README.da.md) | [Русский](README.ru.md) | [Magyar](README.hu.md) | **Čeština** | [Polski](README.pl.md) | [Українська](README.uk.md)

[![Home Assistant Marketplace Default](https://img.shields.io/badge/Home%20Assistant%20Marketplace-Default-41BDF5.svg?logo=homeassistant&logoColor=white)](https://hacs.xyz/)
[![Validate](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml)
[![Tests](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml)

**Líbí se vám Smart Heating Control? Podpořte vývoj:**

<a href="https://ko-fi.com/sandreialexandru"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Podpora na Ko-fi" height="44"></a>

**Řízení vytápění pro Home Assistant, které ví, kdo je doma, naučí se, jak
se která místnost ohřívá, a řekne vám, proč dělá to, co dělá.**

Teplo, když přijdete domů, chladněji, když nikdo doma není, žádné topení do
otevřeného okna a žádná pravidla k psaní. Funguje s tím, co už máte:
Generic Thermostat, termostatické hlavice, chytré termostaty nebo obyčejné relé.

<p align="center"><a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-demo.gif?v=20261222" alt="Ukázka karty v provozu · smyšlené osoby a data" width="440"></a></p>

<p align="center"><sub>Ukázka karty v provozu · smyšlené osoby a data · <a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4">video ve vyšší kvalitě</a></sub></p>

## Co dělá

**Ví, kdo je doma.** Každá osoba je *doma*, *poblíž* (někde ve vašem městě)
nebo *daleko*. Dům topí pro ty, kdo jsou přítomni, drží úroveň *eco*, dokud
jste jen poblíž, přejde na *away*, když jsou všichni daleko, a s integrací
Proximity (doporučeno, se směrem) nebo čidlem doby cesty začne znovu topit,
když je někdo na cestě domů.

**Sám se naučí každou místnost.** Každá místnost se naučí, jak rychle se
ohřívá, jak chladne, jak pomalu reagují její radiátory nebo podlahové topení,
jak kotel s ekvitermní křivkou dává v mrazu víc a s entitou počasí i to, jak
moc ji ohřívá slunce. Pak začne topit přesně tak brzy, aby bylo teplo včas, a
skončí dřív, když si místnost teplotu i tak udrží. Nic se nenastavuje: místnost
potřebuje zhruba den, 4 hodiny s topením a 4 bez něj.

**Rozvrhy podle vašeho týdne.** Profily pro pracovní dny, víkendy, jednotlivé
dny nebo svátky (z integrace Workday), kalendář, který vybere profil dne, nebo
existující pomocník rozvrhu. Upravují se v kartě tažením časů.

**Otevřená okna a ruční změny pod kontrolou.** Okenní čidlo nebo náhlý pokles
teploty sníží topení; reagovat mohou i sousední místnosti. Když otočíte
termostatem ručně, změna platí tak dlouho, jak jste zvolili, pak se vrátí
rozvrh.

**Sleduje počasí.** Vypne topení, když je venku teplo (i podle předpovědi),
drží topnou sezónu, přidá teplo ve velkém mrazu a ubere ve slunné místnosti.

**Energie.** Kotel spustí jen tehdy, když ho některá místnost potřebuje, řídí
se dynamickou cenou elektřiny nebo přebytkem z fotovoltaiky, přepne na druhý
zdroj tepla (tepelné čerpadlo, dokud svítí slunce, kotel ve velkém mrazu) a
počítá dobu topení za den, týden nebo měsíc.

**Bezpečný.** Vždy je ochrana proti mrazu a horní mez teploty, každý příkaz se
kontroluje a znovu odešle, pokud nedorazil; upozorní na otevřená okna,
nedostupná zařízení, slabé baterie a **riziko plísně** u nejchladnější stěny a
jednou týdně protočí ventily.

**Vysvětluje se.** Každá místnost má čidlo *Rozhodnutí* s pravidlem,
které rozhodlo, a jeho důvodem, událost při každé změně a diagnostiku s posledními
100 rozhodnutími.

**Hodí se k vašemu domu.** Generic Thermostat (jen vybírá předvolbu; váš
termostat funguje jako dosud), termostatické hlavice s kalibrací podle čidla
místnosti, jiné termostaty, relé. °C nebo °F pro každý dům. Česky, anglicky,
rumunsky, německy, nizozemsky, francouzsky, italsky, španělsky, švédsky,
dánsky, rusky, maďarsky, polsky a ukrajinsky.

## Karta

S integrací přichází karta Lovelace, která se sama přidá mezi prostředky
ovládacího panelu.

<table>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-hero.png?v=20261222" alt="Dům a jeho místnosti" width="360"><br><sub>Dům a jeho místnosti</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-details.png?v=20261222" alt="Co se místnost naučila" width="360"><br><sub>Co se místnost naučila</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-chart.png?v=20261222" alt="7 dní historie a příštích 12 hodin s očekávanou teplotou místnosti" width="720"><br><sub>7 dní historie a příštích 12 hodin s očekávanou teplotou místnosti</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-light.png?v=20261222" alt="Úroveň nebo teplota na nějakou dobu" width="360"><br><sub>Úroveň nebo teplota na nějakou dobu</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-compact.png?v=20261222" alt="Kompaktní: jedna dlaždice na místnost" width="360"><br><sub>Kompaktní: jedna dlaždice na místnost</sub></td>
  </tr>
</table>

```yaml
type: custom:smart-heating-control-card
```

V rohu může otevřená místnost zobrazit obrázek a světlo podle své teploty, od
modré po oranžovou (obojí je ve výchozím stavu vypnuté).

Kteroukoli část lze skrýt; nastavení jsou v
[průvodci](docs/guide/10-card.md) (anglicky).

## Panel

Vlastní stránka v postranním panelu, **SHC**, pro všechny uživatele: celý dům
na jedné obrazovce, rozvrh každé místnosti na příští týden (jedním klepnutím
zkopírovatelný do jiných místností), statistiky (doba topení a teploty za den,
týden nebo měsíc a kdy která místnost topí hodinu po hodině), historie
rozhodnutí a upozornění s aktuálními upozorněními nahoře, vlhkost místností s
rizikem plísně a všechna zařízení místností s jejich bateriemi. Nic se
nenastavuje; podrobnosti jsou v [průvodci](docs/guide/13-panel.md)
(anglicky).

<table>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-rooms.png?v=20261222" alt="Celý dům na jedné obrazovce, místnosti seskupené podle podlaží · smyšlené osoby a data" width="720"><br><sub>Celý dům na jedné obrazovce, místnosti seskupené podle podlaží</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-schedule.png?v=20261222" alt="Příští týden každé místnosti s kalendářem · smyšlené osoby a data" width="360"><br><sub>Příští týden každé místnosti s kalendářem</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-stats.png?v=20261222" alt="Doba topení podle venkovní teploty · smyšlené osoby a data" width="360"><br><sub>Doba topení podle venkovní teploty</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-heatmap.png?v=20261222" alt="Kdy která místnost topí, hodinu po hodině · smyšlené osoby a data" width="360"><br><sub>Kdy která místnost topí, hodinu po hodině</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-devices.png?v=20261222" alt="Vlhkost a riziko plísně, každé zařízení s baterií · smyšlené osoby a data" width="360"><br><sub>Vlhkost a riziko plísně, každé zařízení s baterií</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-rooms.png?v=20261222" alt="Na telefonu · smyšlené osoby a data" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-room.png?v=20261222" alt="Na telefonu · smyšlené osoby a data" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-schedule.png?v=20261222" alt="Na telefonu · smyšlené osoby a data" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-heatmap.png?v=20261222" alt="Na telefonu · smyšlené osoby a data" width="180"></td>
  </tr>
</table>

<p align="center"><sub>Na telefonu · smyšlené osoby a data</sub></p>

## Začínáme

[![Otevřete Home Assistant a přidejte tento repozitář](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=sandreialexandru&repository=Smart-Heating-Control&category=integration)

1. **Instalace** z **Marketplace** (**Nastavení → Marketplace**, Home
   Assistant 2026.11 nebo novější): vyhledejte **Smart Heating Control** a
   nainstalujte ho, nebo ho otevřete tlačítkem výše; pokud o to Home Assistant
   požádá, restartujte ho. Před verzí 2026.11 totéž v HACS a pak restart. Bez Marketplace
   i HACS: zkopírujte složku `custom_components/advanced_climate` do
   `config/custom_components` a restartujte.
2. **Přidejte dům**: **Nastavení → Zařízení a služby → Přidat integraci →
   Smart Heating Control**, nebo tímto tlačítkem:

   [![Otevřete Home Assistant a přidejte Smart Heating Control](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=advanced_climate)

   Vyberte osoby a termostat, který vytápí dům, a u domu s jedním
   termostatem máte hotovo.
3. **Přidejte místnosti** (nepovinné) s vlastními ventily nebo termostaty
   na stránce integrace a dejte kartu na ovládací panel.

Vyžaduje Home Assistant **2026.6.0** nebo novější.

<a href="https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/configurator.png?v=20261222" alt="Konfigurátor: u každé volby vysvětlení, co mění, a příklad" width="420" align="right"></a>

**Nevíte, co zvolit?**
[Interaktivní konfigurátor](https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html) (anglicky
nebo rumunsky) začne tím, čím topíte, vyplní odpovědi, které k tomu patří,
provede vás každým formulářem, u každé volby vysvětlí, co mění, a ukáže příklad.
Nakonec shrne, co nastavit a jaké problémy našel (například zařízení ve dvou
rolích). Stáhněte si soubor a otevřete ho v prohlížeči.

<br clear="right">

## Dokumentace

Dokumentace je v angličtině a rumunštině.

| Dokument | O čem je |
|---|---|
| [Průvodce](docs/guide/README.md) | Krok za krokem, jednoduše: každé nastavení, každý typ vytápění, příklady |
| [Ověřená zařízení](docs/tested-with.md) | Zařízení potvrzená uživateli |
| [Jak se integrace učí](docs/learning.md) | Model místnosti s propočítanými příklady a simulacemi |
| [Reference](docs/reference.md) | Každé pravidlo, čidlo, atribut, služba a nastavení karty, s technickými podrobnostmi |
| [Specifikace](docs/SPEC.md) | Úplná specifikace |
| [Změny](CHANGELOG.md) | Co se změnilo, verzi po verzi |

## Otázky a nápady

- Otázka k nastavení: v [diskuzích Q&A](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/q-a).
- Nápad nebo požadavek: v [diskuzích Ideas](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/ideas), kde mohou hlasovat i ostatní. Jak se o požadavku rozhoduje: [CONTRIBUTING](CONTRIBUTING.md).
- Chyba: [issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/new/choose).
- Nové verze: v [Announcements](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/announcements).

## Překlady

Integrace a karta: angličtina (i britská angličtina), rumunština, němčina,
nizozemština, francouzština, italština, španělština, švédština, dánština,
ruština, maďarština, čeština, polština a ukrajinština. Dokumentace: angličtina a rumunština.

České texty jsou nové, od Zdobra. Zní něco divně, nebo byste to řekli jinak?
Napište to [do tohoto issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/12).

## Podpora

Pokud je pro vás Smart Heating Control užitečný, můžete mě pozvat na kávu
na [Ko-fi](https://ko-fi.com/sandreialexandru). Děkuji!

## Licence

MIT
