<img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/custom_components/advanced_climate/brand/icon@2x.png" alt="Smart Heating Control" width="128" align="right">

# Smart Heating Control

[English](README.md) | [Română](README.ro.md) | [Deutsch](README.de.md) | [Nederlands](README.nl.md) | [Français](README.fr.md) | [Italiano](README.it.md) | [Español](README.es.md) | [Svenska](README.sv.md) | [Dansk](README.da.md) | [Русский](README.ru.md) | **Magyar** | [Čeština](README.cs.md) | [Polski](README.pl.md) | [Українська](README.uk.md)

[![Home Assistant Marketplace Default](https://img.shields.io/badge/Home%20Assistant%20Marketplace-Default-41BDF5.svg?logo=homeassistant&logoColor=white)](https://hacs.xyz/)
[![Validate](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml)
[![Tests](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml)

**Tetszik a Smart Heating Control? Támogasd a fejlesztést:**

<a href="https://ko-fi.com/sandreialexandru"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Támogatás a Ko-fi-n" height="44"></a>

**Fűtésvezérlés Home Assistanthoz, amely tudja, ki van otthon, megtanulja,
hogyan melegszenek fel az egyes szobák, és elmondja, miért teszi, amit tesz.**

Meleg, amikor hazaérsz, hűvösebb, amikor senki sincs otthon, nincs fűtés
nyitott ablakra, és nem kell szabályokat írni. Azzal működik, ami már megvan:
Generic Thermostat, termosztátfejek, okos termosztátok vagy egy egyszerű relé.

<p align="center"><a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-demo.gif?v=20261222" alt="A kártya használat közben · kitalált személyek és adatok" width="440"></a></p>

<p align="center"><sub>A kártya használat közben · kitalált személyek és adatok · <a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4">a videó jobb minőségben</a></sub></p>

## Mit csinál

**Tudja, ki van otthon.** Mindenki *otthon*, *a közelben* (valahol a
városban) vagy *messze* van. A ház azoknak fűt, akik ott vannak, *eco* szinten
tart, amíg csak a közelben vagytok, *away* szintre vált, ha mindenki messze van,
és Proximity integrációval (ajánlott, iránnyal) vagy egy utazási idő
érzékelővel újra fűteni kezd, amikor valaki hazafelé tart.

**Magától megtanul minden szobát.** Minden szoba megtanulja, milyen gyorsan
melegszik fel, hogyan hűl ki, milyen lassan reagálnak a radiátorai vagy a
padlófűtése, hogyan ad többet hidegben egy fűtési görbés kazán, és egy időjárás
entitással azt is, mennyire melegíti a nap. Ezután pont annyival korábban kezd
fűteni, hogy időben meleg legyen, és korábban leáll, ha a szoba amúgy is meleg
marad. Nincs mit beállítani: egy szobának nagyjából egy nap kell, 4 óra fűtéssel
és 4 nélküle.

**Ütemezések a hetedhez.** Profilok hétköznapokra, hétvégékre, egyes napokra
vagy ünnepnapokra (a Workday integrációból), egy naptár, amely kiválasztja a nap
profilját, vagy egy meglévő ütemezés segéd. A kártyán az időpontok húzásával
szerkeszthetők.

**Nyitott ablakok és kézi módosítások kezelése.** Egy ablakérzékelő vagy egy
hirtelen hőmérséklet-esés lecsökkenti a fűtést; a szomszéd szobák követhetik.
Ha kézzel tekersz a termosztáton, a módosítás a választott ideig marad, utána
visszatér az ütemezés.

**Figyeli az időjárást.** Lekapcsolja a fűtést, ha kint meleg van (az előrejelzés
szerint is), tartja a fűtési szezont, plusz hőt ad nagy hidegben, és lejjebb veszi
egy napos szobát.

**Energia.** Csak akkor indítja a kazánt, ha egy szobának szüksége van rá, követi
a dinamikus áramárat vagy a napelemes többletet, átvált egy második hőforrásra
(hőszivattyú, amíg süt a nap, kazán nagy hidegben), és számolja a fűtési időt
naponta, hetente vagy havonta.

**Biztonságos.** Mindig van fagyvédelem és felső hőmérsékleti határ, minden parancs
ellenőrizve van, és újraküldi, ha nem ért célba; figyelmeztet nyitott ablakokra,
elérhetetlen eszközökre, gyenge elemekre és a leghidegebb fal **penészedési
kockázatára**, és hetente megmozgatja a szelepeket.

**Megmagyarázza magát.** Minden szobának van egy *Döntés* érzékelője a nyertes
szabállyal és az okával, minden változásnál egy eseménnyel, és egy diagnosztikával
az utolsó 100 döntéssel.

**Illik a házadhoz.** Generic Thermostat (csak az előbeállítást választja; a
termosztátod úgy működik, mint eddig), termosztátfejek szobaérzékelős
kalibrációval, más termosztátok, relék. °C vagy °F házanként. Magyarul,
angolul, románul, németül, hollandul, franciául, olaszul, spanyolul, svédül,
dánul, oroszul, csehül, lengyelül és ukránul.

## A kártya

Az integrációval együtt jön egy Lovelace kártya, és magától bekerül a
vezérlőpult erőforrásai közé.

<table>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-hero.png?v=20261222" alt="A ház és a szobái" width="360"><br><sub>A ház és a szobái</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-details.png?v=20261222" alt="Amit egy szoba megtanult" width="360"><br><sub>Amit egy szoba megtanult</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-chart.png?v=20261222" alt="7 nap előzmény és a következő 12 óra, a szoba által várt hőmérséklettel" width="720"><br><sub>7 nap előzmény és a következő 12 óra, a szoba által várt hőmérséklettel</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-light.png?v=20261222" alt="Szint vagy hőmérséklet beállítása egy időre" width="360"><br><sub>Szint vagy hőmérséklet beállítása egy időre</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-compact.png?v=20261222" alt="Kompakt: szobánként egy csempe" width="360"><br><sub>Kompakt: szobánként egy csempe</sub></td>
  </tr>
</table>

```yaml
type: custom:smart-heating-control-card
```

A sarokban a megnyitott szoba képet és a hőmérséklete szerinti fényt mutathat,
kéktől narancsig (alapból mindkettő ki van kapcsolva).

Bármelyik része elrejthető; a beállítások az
[útmutatóban](docs/guide/10-card.md) vannak (angolul).

## A panel

Saját oldal az oldalsávban, **SHC**, minden felhasználónak: az egész ház egy
képernyőn, minden szoba ütemezése a következő hétre (egy koppintással másolható
más szobákba), statisztikák (fűtési idő és hőmérsékletek naponta, hetente vagy
havonta, és hogy az egyes szobák mikor fűtenek, óráról órára), a döntések és
figyelmeztetések előzménye, felül az aktuális figyelmeztetésekkel, a szobák
páratartalma a penészedési kockázattal, és a szobák összes eszköze az elemükkel.
Nincs mit beállítani; a részletek az [útmutatóban](docs/guide/13-panel.md)
(angolul).

<table>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-rooms.png?v=20261222" alt="Az egész ház egy képernyőn, a szobák szintenként csoportosítva · kitalált személyek és adatok" width="720"><br><sub>Az egész ház egy képernyőn, a szobák szintenként csoportosítva</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-schedule.png?v=20261222" alt="Minden szoba következő hete, a naptárral · kitalált személyek és adatok" width="360"><br><sub>Minden szoba következő hete, a naptárral</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-stats.png?v=20261222" alt="Fűtési idő a külső hőmérséklethez képest · kitalált személyek és adatok" width="360"><br><sub>Fűtési idő a külső hőmérséklethez képest</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-heatmap.png?v=20261222" alt="Mikor fűtenek az egyes szobák, óráról órára · kitalált személyek és adatok" width="360"><br><sub>Mikor fűtenek az egyes szobák, óráról órára</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-devices.png?v=20261222" alt="Páratartalom és penészedési kockázat, minden eszköz az elemével · kitalált személyek és adatok" width="360"><br><sub>Páratartalom és penészedési kockázat, minden eszköz az elemével</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-rooms.png?v=20261222" alt="Telefonon · kitalált személyek és adatok" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-room.png?v=20261222" alt="Telefonon · kitalált személyek és adatok" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-schedule.png?v=20261222" alt="Telefonon · kitalált személyek és adatok" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-heatmap.png?v=20261222" alt="Telefonon · kitalált személyek és adatok" width="180"></td>
  </tr>
</table>

<p align="center"><sub>Telefonon · kitalált személyek és adatok</sub></p>

## Első lépések

[![Nyisd meg a Home Assistantot, és add hozzá ezt a tárolót](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=sandreialexandru&repository=Smart-Heating-Control&category=integration)

1. **Telepítés** a **Marketplace**-ből (**Beállítások → Marketplace**,
   Home Assistant 2026.11 vagy újabb): keresd meg a **Smart Heating Control**-t
   és telepítsd, vagy nyisd meg a fenti gombbal; indítsd újra a Home
   Assistantot, ha kéri. 2026.11 előtt ugyanez a HACS-ban, utána újraindítás.
   Egyik nélkül sem: másold a `custom_components/advanced_climate` mappát a
   `config/custom_components` mappába, és indíts újra.
2. **Add hozzá a házat**: **Beállítások → Eszközök és szolgáltatások →
   Integráció hozzáadása → Smart Heating Control**, vagy ezzel a gombbal:

   [![Nyisd meg a Home Assistantot, és add hozzá a Smart Heating Controlt](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=advanced_climate)

   Válaszd ki a személyeket és a házat fűtő termosztátot, és egy termosztátos
   háznál kész is vagy.
3. **Adj hozzá szobákat** (nem kötelező) saját szelepekkel vagy
   termosztátokkal az integráció oldalán, és tedd ki a kártyát egy
   vezérlőpultra.

Home Assistant **2026.6.0** vagy újabb szükséges.

<a href="https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/configurator.png?v=20261222" alt="A konfigurátor: minden választás elmagyarázva, hogy mit változtat, példával" width="420" align="right"></a>

**Nem tudod, mit válassz?** Az
[interaktív konfigurátor](https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html) (angolul vagy
románul) azzal kezd, ami az otthonodat fűti, kitölti az odaillő válaszokat,
végigvezet minden űrlapon, minden választást elmagyaráz azzal, hogy mit
változtat, és egy példával, végül összefoglalja, mit kell beállítani és milyen
problémákat talált (például egy eszközt két szerepben). Töltsd le a fájlt, és
nyisd meg egy böngészőben.

<br clear="right">

## Dokumentáció

A dokumentáció angolul és románul érhető el.

| Dokumentum | Miről szól |
|---|---|
| [Útmutató](docs/guide/README.md) | Lépésről lépésre, egyszerűen: minden beállítás, minden fűtéstípus, példák |
| [Tesztelve ezekkel](docs/tested-with.md) | A felhasználók által megerősített eszközök |
| [Hogyan tanul az integráció](docs/learning.md) | A szobamodell, kidolgozott példákkal és szimulációkkal |
| [Referencia](docs/reference.md) | Minden szabály, érzékelő, attribútum, szolgáltatás és kártyabeállítás, műszaki részletekkel |
| [Specifikáció](docs/SPEC.md) | A teljes specifikáció |
| [Változások](CHANGELOG.md) | Mi változott, verzióról verzióra |

## Kérdések és ötletek

- Kérdés a beállításról: a [Q&A beszélgetésekben](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/q-a).
- Ötlet vagy kérés: az [Ideas beszélgetésekben](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/ideas), ahol mások szavazhatnak. Hogyan dől el egy kérés: [CONTRIBUTING](CONTRIBUTING.md).
- Hiba: egy [issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/new/choose).
- Új verziók: az [Announcements](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/announcements) között.

## Fordítások

Az integráció és a kártya: angol (brit angol is), román, német, holland,
francia, olasz, spanyol, svéd, dán, orosz, magyar, cseh, lengyel és ukrán. A dokumentáció: angol és
román.

A magyar szövegek újak. Valami furcsán hangzik, vagy nem így mondanád? Segíts
[ebben az issue-ban](https://github.com/sandreialexandru/Smart-Heating-Control/issues/12).

## Támogatás

Ha hasznos számodra a Smart Heating Control, meghívhatsz egy kávéra a
[Ko-fi](https://ko-fi.com/sandreialexandru)-n. Köszönöm!

## Licenc

MIT
