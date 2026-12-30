<img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/custom_components/advanced_climate/brand/icon@2x.png" alt="Smart Heating Control" width="128" align="right">

# Smart Heating Control

[English](README.md) | [Română](README.ro.md) | [Deutsch](README.de.md) | [Nederlands](README.nl.md) | [Français](README.fr.md) | **Italiano** | [Español](README.es.md) | [Svenska](README.sv.md) | [Dansk](README.da.md) | [Русский](README.ru.md) | [Magyar](README.hu.md) | [Čeština](README.cs.md) | [Polski](README.pl.md) | [Українська](README.uk.md)

[![Home Assistant Marketplace Default](https://img.shields.io/badge/Home%20Assistant%20Marketplace-Default-41BDF5.svg?logo=homeassistant&logoColor=white)](https://hacs.xyz/)
[![Validate](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml)
[![Tests](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml)

**Ti piace Smart Heating Control? Sostieni il suo sviluppo:**

<a href="https://ko-fi.com/sandreialexandru"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Support on Ko-fi" height="44"></a>

**Un riscaldamento per Home Assistant che sa chi è in casa, impara come si
scalda ogni stanza e ti dice perché fa quello che fa.**

Caldo quando torni, più fresco quando non c'è nessuno, niente calore sprecato
da una finestra aperta e nessuna regola da scrivere. Funziona con quello che
hai già: Generic Thermostat, valvole termostatiche, termostati smart o un
semplice relè.

<p align="center"><a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-demo.gif?v=20261222" alt="La scheda in uso · persone e dati inventati" width="440"></a></p>

<p align="center"><sub>La scheda in uso · persone e dati inventati · <a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4">il video in qualità migliore</a></sub></p>

## Cosa fa

**Sa chi è in casa.** Ogni persona è *a casa*, *vicino* (da qualche parte
nella tua città) o *lontano*. La casa scalda per chi c'è, resta su *eco*
finché siete solo nei paraggi, passa ad *away* quando tutti sono lontani e,
con Proximity (consigliato, con la direzione) o un sensore del tempo di
viaggio, ricomincia a scaldare quando qualcuno sta tornando.

**Impara da sola ogni stanza.** Ogni stanza impara quanto velocemente si
scalda, come si raffredda, quanto lentamente reagiscono i termosifoni o il
pavimento radiante, quanto una caldaia con curva climatica dà di più col
freddo e, con un'entità meteo, quanto la scalda il sole. Poi inizia a
scaldare quanto basta per essere calda in orario, e si ferma prima quando la
stanza resterà comunque confortevole. Niente da impostare: a una stanza serve
circa un giorno, 4 ore con il riscaldamento e 4 senza.

**Programmi su misura per la tua settimana.** Profili per i giorni
lavorativi, il fine settimana, singoli giorni o i festivi (dall'integrazione
Workday), un calendario che sceglie il profilo di un giorno, o un aiutante
Programma esistente. Si modificano nella scheda trascinando gli orari.

**Finestre aperte e modifiche manuali, gestite.** Un sensore della finestra o
un calo improvviso di temperatura abbassa il riscaldamento; le stanze vicine
possono seguire. Giri a mano un termostato e la modifica resta per il tempo
che hai scelto, poi torna il programma.

**Attenta al meteo.** Spegne il riscaldamento quando fuori fa caldo (anche in
base alle previsioni), gestisce una stagione di riscaldamento, aggiunge calore
col gelo intenso e abbassa una stanza al sole.

**Energia.** Accende la caldaia solo quando una stanza ne ha bisogno, segue
una tariffa dinamica o il surplus fotovoltaico, passa a una seconda fonte di
calore (la pompa di calore finché c'è sole, la caldaia col gelo intenso) e
conta il tempo di riscaldamento per giorno, settimana o mese.

**Sicura.** Sempre l'antigelo, una temperatura massima, ogni comando
controllato e rinviato se non è arrivato, avvisi per finestre aperte,
dispositivi non disponibili, batterie scariche e **rischio muffa** sulla
parete più fredda, e un movimento settimanale delle valvole termostatiche.

**Si spiega da sola.** Ogni stanza ha un sensore *Decisione* con la regola
che ha vinto e il motivo, un evento a ogni cambio e una diagnostica con le
ultime 100 decisioni.

**Si adatta alla tua casa.** Generic Thermostat (si sceglie solo il preset;
il tuo termostato funziona come prima), valvole termostatiche calibrate da un
sensore della stanza, altri termostati, relè. °C o °F per casa. In italiano,
inglese, rumeno, tedesco, olandese, francese, spagnolo, svedese, danese, russo, ungherese, ceco, polacco e ucraino.

## La scheda

Con l'integrazione arriva una scheda Lovelace, che si aggiunge da sola alle
risorse della dashboard.

<table>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-hero.png?v=20261222" alt="La casa con le persone, la modalità e i pulsanti, una stanza aperta e le altre chiuse" width="360"><br><sub>La casa e le sue stanze</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-details.png?v=20261222" alt="Dettagli di una stanza: temperature, umidità, il prossimo spegnimento ottimale e cosa ha imparato la stanza" width="360"><br><sub>Cosa ha imparato una stanza</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-chart.png?v=20261222" alt="Il grafico: temperatura, obiettivo, riscaldamento, temperatura esterna e temperatura prevista" width="720"><br><sub>7 giorni di cronologia e le prossime 12 ore, con la temperatura che la stanza si aspetta</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-light.png?v=20261222" alt="Una modifica manuale con la sezione Imposta temporaneamente aperta, tema chiaro" width="360"><br><sub>Impostare un livello o una temperatura temporaneamente</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-compact.png?v=20261222" alt="Scheda compatta: un riquadro per stanza" width="360"><br><sub>Compatta: un riquadro per stanza</sub></td>
  </tr>
</table>

```yaml
type: custom:smart-heating-control-card
```

Nell'angolo, una stanza aperta può mostrare un'immagine e una luce in base alla
temperatura, dal blu all'arancione (entrambe disattivate di default).

Ogni parte si può nascondere; le opzioni sono nella
[guida](docs/guide/10-card.md) (in inglese).

## Il pannello

Una pagina propria nella barra laterale, **SHC**, per tutti gli utenti: tutta
la casa su una schermata, il programma di tutte le stanze per la settimana in
arrivo (copiato in altre stanze con un tocco), statistiche (tempo di
riscaldamento e temperature per giorno, settimana o mese, e quando scalda ogni
stanza, ora per ora), la cronologia delle decisioni e degli avvisi con gli
avvisi attuali in alto, l'umidità delle stanze con il rischio di muffa e tutti
i dispositivi delle stanze con la loro batteria. Nulla da configurare; i
dettagli sono nella [guida](docs/guide/13-panel.md) (in inglese).

<table>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-rooms.png?v=20261222" alt="Tutta la casa su una schermata, le stanze per piano · persone e dati inventati" width="720"><br><sub>Tutta la casa su una schermata, le stanze per piano</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-schedule.png?v=20261222" alt="La settimana in arrivo di ogni stanza, con il calendario · persone e dati inventati" width="360"><br><sub>La settimana in arrivo di ogni stanza, con il calendario</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-stats.png?v=20261222" alt="Il tempo di riscaldamento rispetto alla temperatura esterna · persone e dati inventati" width="360"><br><sub>Il tempo di riscaldamento rispetto alla temperatura esterna</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-heatmap.png?v=20261222" alt="Quando scalda ogni stanza, ora per ora · persone e dati inventati" width="360"><br><sub>Quando scalda ogni stanza, ora per ora</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-devices.png?v=20261222" alt="Umidità e rischio di muffa, ogni dispositivo con la sua batteria · persone e dati inventati" width="360"><br><sub>Umidità e rischio di muffa, ogni dispositivo con la sua batteria</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-rooms.png?v=20261222" alt="Sul telefono · persone e dati inventati" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-room.png?v=20261222" alt="Sul telefono · persone e dati inventati" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-schedule.png?v=20261222" alt="Sul telefono · persone e dati inventati" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-heatmap.png?v=20261222" alt="Sul telefono · persone e dati inventati" width="180"></td>
  </tr>
</table>

<p align="center"><sub>Sul telefono · persone e dati inventati</sub></p>

## Per iniziare

[![Apri il tuo Home Assistant e aggiungi questo repository](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=sandreialexandru&repository=Smart-Heating-Control&category=integration)

1. **Installa** dal **Marketplace** (**Impostazioni → Marketplace**, Home
   Assistant 2026.11 o successivo): cerca **Smart Heating Control** e
   installalo, oppure aprilo con il pulsante qui sopra; riavvia Home Assistant
   se lo chiede. Prima della 2026.11 si fa allo stesso modo in HACS, poi si
   riavvia. Senza nessuno dei due, copia `custom_components/advanced_climate`
   in `config/custom_components` e riavvia.
2. **Aggiungi la casa**: **Impostazioni → Dispositivi e servizi → Aggiungi
   integrazione → Smart Heating Control**, oppure con questo pulsante:

   [![Apri il tuo Home Assistant e aggiungi Smart Heating Control](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=advanced_climate)

   Scegli le persone e il termostato che scalda la casa: per una casa con un
   solo termostato hai finito.
3. **Aggiungi le stanze** (facoltativo) con le loro valvole o i loro
   termostati, dalla pagina dell'integrazione, e metti la scheda su una
   dashboard.

Richiede Home Assistant **2026.6.0** o successivo.

**Non sai cosa scegliere?** Il
[configuratore interattivo](https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html)
(in inglese o rumeno) parte da cosa scalda la tua casa e compila le risposte
adatte, passa per ogni modulo, spiega ogni scelta con cosa cambia e un
esempio, e finisce con un riepilogo di cosa impostare e dei problemi trovati
(come un dispositivo in due ruoli). Scarica il file e aprilo in un browser.

## Documentazione

La documentazione è in inglese e in rumeno.

| Documento | Cosa contiene |
|---|---|
| [Guida](docs/guide/README.md) | Passo per passo, in parole semplici: ogni impostazione, ogni tipo di riscaldamento, esempi |
| [Testato con](docs/tested-with.md) | I dispositivi confermati dagli utenti |
| [Come impara l'integrazione](docs/learning.md) | Il modello della stanza, con esempi svolti e simulazioni |
| [Riferimento](docs/reference.md) | Ogni regola, sensore, attributo, servizio e opzione della scheda, nel dettaglio tecnico |
| [Specifica](docs/SPEC.md) | La specifica completa |
| [Novità](CHANGELOG.md) | Cosa è cambiato, versione per versione |

## Domande e idee

- Una domanda sulla configurazione: nelle [discussioni Q&A](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/q-a).
- Un'idea o una richiesta di funzione: nelle [discussioni Ideas](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/ideas), dove gli altri possono votare. Come si decidono le richieste: [CONTRIBUTING](CONTRIBUTING.md).
- Un bug: una [issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/new/choose).
- Le nuove versioni: negli [Announcements](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/announcements).

## Traduzioni

Integrazione e scheda: inglese (anche britannico), rumeno, tedesco, olandese, francese,
italiano, spagnolo, svedese, danese, russo, ungherese, ceco, polacco e ucraino. Documentazione: inglese e rumeno.

I testi in italiano sono nuovi. Qualcosa suona strano o lo diresti in un
altro modo? Aiutaci in [questa issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/12).

## Supporto

Se Smart Heating Control ti è utile, puoi offrirmi un caffè su
[Ko-fi](https://ko-fi.com/sandreialexandru). Grazie!

## Licenza

MIT
