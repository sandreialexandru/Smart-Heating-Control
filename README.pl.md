<img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/custom_components/advanced_climate/brand/icon@2x.png" alt="Smart Heating Control" width="128" align="right">

# Smart Heating Control

[English](README.md) | [Română](README.ro.md) | [Deutsch](README.de.md) | [Nederlands](README.nl.md) | [Français](README.fr.md) | [Italiano](README.it.md) | [Español](README.es.md) | [Svenska](README.sv.md) | [Dansk](README.da.md) | [Русский](README.ru.md) | [Magyar](README.hu.md) | [Čeština](README.cs.md) | **Polski** | [Українська](README.uk.md)

[![Home Assistant Marketplace Default](https://img.shields.io/badge/Home%20Assistant%20Marketplace-Default-41BDF5.svg?logo=homeassistant&logoColor=white)](https://hacs.xyz/)
[![Validate](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml)
[![Tests](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml)

**Podoba Ci się Smart Heating Control? Wesprzyj jego rozwój:**

<a href="https://ko-fi.com/sandreialexandru"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Wesprzyj na Ko-fi" height="44"></a>

**Ogrzewanie dla Home Assistant, które wie, kto jest w domu, uczy się, jak
nagrzewa się każdy pokój, i mówi, dlaczego robi to, co robi.**

Ciepło, gdy wracasz do domu, chłodniej, gdy nikogo nie ma, żadnego grzania
przy otwartym oknie i żadnych reguł do pisania. Działa z tym, co już masz:
Generic Thermostat, głowice termostatyczne (TRV), inteligentne termostaty
albo zwykły przekaźnik.

<p align="center"><a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-demo.gif?v=20261222" alt="Karta w użyciu · zmyślone osoby i dane" width="440"></a></p>

<p align="center"><sub>Karta w użyciu · zmyślone osoby i dane · <a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4">film w lepszej jakości</a></sub></p>

## Co robi

**Wie, kto jest w domu.** Każda osoba jest *w domu*, *w pobliżu* (gdzieś w
Twoim mieście) albo *daleko*. Dom grzeje dla tych, którzy w nim są, trzyma
*eco*, gdy jesteś tylko w pobliżu, przechodzi na *away*, gdy wszyscy są
daleko, a z Proximity (zalecane, z kierunkiem) albo czujnikiem czasu dojazdu
zaczyna znowu grzać, gdy ktoś wraca.

**Sam uczy się każdego pokoju.** Każdy pokój uczy się, jak szybko się
nagrzewa, jak stygnie, jak wolno reagują jego grzejniki albo podłogówka, ile
więcej daje kocioł z krzywą grzewczą przy mrozie i, z encją pogody, ile
ogrzewa go słońce. Potem zaczyna grzać dokładnie na tyle wcześnie, żeby było
ciepło na czas, i kończy wcześniej, gdy pokój i tak zostanie komfortowy. Nic
do ustawiania: pokój potrzebuje około doby, 4 godzin z grzaniem i 4 bez.

**Harmonogramy pod Twój tydzień.** Profile na dni robocze, weekendy,
pojedyncze dni albo święta (z integracji Workday), kalendarz, który wybiera
profil na dany dzień, albo istniejący pomocnik Schedule. Edytujesz je na
karcie, przeciągając godziny.

**Otwarte okna i ręczne zmiany pod kontrolą.** Czujnik okna albo nagły spadek
temperatury zmniejsza grzanie; sąsiednie pokoje mogą pójść za nim. Przekręć
termostat ręcznie, a zmiana zostanie zachowana tak długo, jak wybrałeś, potem
wraca harmonogram.

**Zna pogodę.** Wyłącza grzanie, gdy na zewnątrz jest ciepło (także z
prognozy), pilnuje sezonu grzewczego, dodaje ciepła przy silnym mrozie i
obniża temperaturę w nasłonecznionym pokoju.

**Energia.** Uruchamia kocioł tylko wtedy, gdy pokój tego potrzebuje, korzysta
z taryfy dynamicznej albo nadwyżki z fotowoltaiki, przełącza się na drugie
źródło ciepła (pompa ciepła, gdy świeci słońce, kocioł przy dużym mrozie) i
liczy czas grzania na dzień, tydzień albo miesiąc.

**Bezpieczne.** Zawsze ochrona przed zamarzaniem, temperatura maksymalna,
każde polecenie sprawdzane i wysyłane ponownie, jeśli nie dotarło, alerty o
otwartych oknach, niedostępnych urządzeniach, słabych bateriach i **ryzyku
pleśni** przy najzimniejszej ścianie oraz cotygodniowe ćwiczenie zaworów TRV.

**Wyjaśnia się.** Każdy pokój ma czujnik *Decyzja* z regułą, która wygrała, i
powodem, zdarzenie przy każdej zmianie oraz diagnostykę z ostatnimi 100
decyzjami.

**Pasuje do Twojego domu.** Generic Thermostat (wybierany jest tylko preset;
Twój termostat działa jak wcześniej), głowice TRV z kalibracją z czujnika
pokojowego, inne termostaty, przekaźniki. °C albo °F dla domu. Po angielsku,
rumuńsku, niemiecku, niderlandzku, francusku, włosku, hiszpańsku, szwedzku,
duńsku, rosyjsku, węgiersku, czesku, polsku i ukraińsku.

## Karta

Karta Lovelace przychodzi z integracją i sama dodaje się do zasobów
dashboardu.

<table>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-hero.png?v=20261222" alt="Dom z domownikami, trybem i przyciskami, otwarty pokój i pozostałe zwinięte" width="360"><br><sub>Dom i jego pokoje</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-details.png?v=20261222" alt="Szczegóły pokoju: temperatury, wilgotność, następny optymalny stop i to, czego pokój się nauczył" width="360"><br><sub>Czego nauczył się pokój</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-chart.png?v=20261222" alt="Wykres: temperatura, cel, grzanie, temperatura zewnętrzna i przewidywana temperatura" width="720"><br><sub>7 dni historii i następne 12 godzin, z temperaturą, której pokój się spodziewa</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-light.png?v=20261222" alt="Ręczna zmiana z otwartą sekcją Ustaw na pewien czas, jasny motyw" width="360"><br><sub>Poziom albo temperatura na pewien czas</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-compact.png?v=20261222" alt="Karta kompaktowa: jeden kafelek na pokój" width="360"><br><sub>Kompaktowo: jeden kafelek na pokój</sub></td>
  </tr>
</table>

```yaml
type: custom:smart-heating-control-card
```

W rogu otwarty pokój może pokazać zdjęcie i światło zależne od temperatury,
od niebieskiego do pomarańczowego (oba domyślnie wyłączone).

Każdą część można ukryć; opcje są w [przewodniku](docs/guide/10-card.md).

## Panel

Osobna strona na pasku bocznym, **SHC**, dla każdego użytkownika: cały dom na
jednym ekranie, harmonogram każdego pokoju na nadchodzący tydzień (kopiowany
do innych pokoi jednym dotknięciem), statystyki (czas grzania i temperatury
dziennie, tygodniowo albo miesięcznie oraz kiedy każdy pokój grzeje, godzina
po godzinie), historia decyzji i alertów z bieżącymi alertami na górze,
wilgotność pokoi z ryzykiem pleśni i każde urządzenie pokoi z jego baterią.
Nic do ustawiania; szczegóły są w [przewodniku](docs/guide/13-panel.md).

<table>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-rooms.png?v=20261222" alt="Cały dom na jednym ekranie, pokoje według pięter · zmyślone osoby i dane" width="720"><br><sub>Cały dom na jednym ekranie, pokoje według pięter</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-schedule.png?v=20261222" alt="Nadchodzący tydzień każdego pokoju, z kalendarzem · zmyślone osoby i dane" width="360"><br><sub>Nadchodzący tydzień każdego pokoju, z kalendarzem</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-stats.png?v=20261222" alt="Czas grzania a temperatura zewnętrzna · zmyślone osoby i dane" width="360"><br><sub>Czas grzania a temperatura zewnętrzna</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-heatmap.png?v=20261222" alt="Kiedy każdy pokój grzeje, godzina po godzinie · zmyślone osoby i dane" width="360"><br><sub>Kiedy każdy pokój grzeje, godzina po godzinie</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-devices.png?v=20261222" alt="Wilgotność i ryzyko pleśni, każde urządzenie z baterią · zmyślone osoby i dane" width="360"><br><sub>Wilgotność i ryzyko pleśni, każde urządzenie z baterią</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-rooms.png?v=20261222" alt="Na telefonie · zmyślone osoby i dane" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-room.png?v=20261222" alt="Na telefonie · zmyślone osoby i dane" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-schedule.png?v=20261222" alt="Na telefonie · zmyślone osoby i dane" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-heatmap.png?v=20261222" alt="Na telefonie · zmyślone osoby i dane" width="180"></td>
  </tr>
</table>

<p align="center"><sub>Na telefonie · zmyślone osoby i dane</sub></p>

## Pierwsze kroki

[![Open your Home Assistant and add this repository](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=sandreialexandru&repository=Smart-Heating-Control&category=integration)

1. **Zainstaluj** z **Marketplace** (**Ustawienia → Marketplace**, Home
   Assistant 2026.11 lub nowszy): wyszukaj **Smart Heating Control** i
   zainstaluj albo otwórz przyciskiem powyżej; uruchom ponownie Home
   Assistant, jeśli o to poprosi. Przed 2026.11 to samo robi się w HACS, a
   potem restart. Bez żadnego z nich skopiuj `custom_components/advanced_climate`
   do `config/custom_components` i uruchom ponownie.
2. **Dodaj dom**: **Ustawienia → Urządzenia i usługi → Dodaj integrację →
   Smart Heating Control** albo ten przycisk:

   [![Open your Home Assistant and add Smart Heating Control](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=advanced_climate)

   Wybierz osoby i termostat, który grzeje dom, i gotowe, jeśli dom ma jeden
   termostat.
3. **Dodaj pokoje** (opcjonalnie) z ich własnymi zaworami albo termostatami,
   ze strony integracji, i umieść kartę na dashboardzie.

Wymaga Home Assistant **2026.6.0** lub nowszego.

<a href="https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/configurator.png?v=20261222" alt="Konfigurator: każdy wybór wyjaśniony, z tym, co zmienia, i przykładem" width="420" align="right"></a>

**Nie wiesz, co wybrać?** [Interaktywny konfigurator](https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html)
zaczyna od tego, co grzeje Twój dom, i wypełnia pasujące odpowiedzi, potem
przechodzi przez każdy formularz, po angielsku albo rumuńsku, wyjaśnia każdy
wybór, co zmienia, z przykładem, a na końcu podsumowuje, co ustawić, i
problemy, które znalazł (np. jedno urządzenie w dwóch rolach). Pobierz plik i
otwórz go w przeglądarce.

<br clear="right">

## Dokumentacja

Dokumentacja jest po angielsku i rumuńsku.

| Dokument | Czego dotyczy |
|---|---|
| [Przewodnik](docs/guide/README.md) | Krok po kroku, prostymi słowami: każde ustawienie, każdy rodzaj ogrzewania, przykłady |
| [Przetestowane urządzenia](docs/tested-with.md) | Urządzenia grzewcze przetestowane z SHC |
| [Jak integracja się uczy](docs/learning.md) | Model pokoju, z przeliczonymi przykładami i symulacjami |
| [Dokumentacja techniczna](docs/reference.md) | Każda reguła, czujnik, atrybut, usługa i opcja karty, ze szczegółami technicznymi |
| [Specyfikacja](docs/SPEC.md) | Pełna specyfikacja |
| [Zmiany](CHANGELOG.md) | Co się zmieniło, wersja po wersji |

## Pytania i pomysły

- Pytanie o konfigurację: w [dyskusjach Q&A](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/q-a).
- Pomysł albo prośba o funkcję: w [dyskusjach Ideas](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/ideas), gdzie inni mogą głosować. Jak zapadają decyzje: [CONTRIBUTING](CONTRIBUTING.md).
- Błąd: [issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/new/choose).
- Nowe wersje: w [Announcements](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/announcements).

## Tłumaczenia

Integracja i karta: angielski (także brytyjski), rumuński, niemiecki,
niderlandzki, francuski, włoski, hiszpański, szwedzki, duński, rosyjski,
węgierski, czeski, polski i ukraiński. Dokumentacja: angielski i rumuński.

Polskie teksty są nowe. Coś brzmi dziwnie albo powiedziałbyś to inaczej?
Napisz [w tym issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/12).

## Wsparcie

Jeśli Smart Heating Control jest dla Ciebie przydatny, możesz postawić mi
kawę na [Ko-fi](https://ko-fi.com/sandreialexandru). Dziękuję!

## Licencja

MIT
