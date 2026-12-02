# Cereri și idei

Principiu: SHC automatizează încălzirea (ce temperatură, când, și pornirea sursei comune); nu încălzește el, nu reglează aparatele în locul lor și nu alege cu ce energie se încălzește.

Stare: **de decis** · **mai târziu** · **nu facem** (ce e făcut, rezolvat sau există deja se scoate de aici; e în CHANGELOG sau în ghid)

## De la utilizatori

| Cerere | De unde | Stare | Note |
|---|---|---|---|
| A doua sursă electrică pe cameră (pompă aer-aer, AC) folosită când curentul e ieftin, TRV-ul ca rezervă | GitHub | nu facem | În afara principiului. Soluție: două camere cu același senzor (TRV la ținta normală, pompa cu +0,5–1 °C, fără sursa casei), oprită / pornită prin `set_override` / `clear_override` după senzorul lui de „curent ieftin”. |
| Verificări de sănătate: TRV pe programul lui intern, valvă deschisă permanent (preset `on`), TRV cu corecție proprie de temperatură, contact de fereastră care raportează foarte des, cameră care nu se încălzește niciodată, calorifer care abia ține pasul, TRV cu multe comenzi pe zi + zile rămase de baterie | noi | de decis | Avem deja: senzor mut (`sensor_silent`), fereastră deschisă mult (`window_long`), baterie, aparat/sursă/circuit indisponibil, comenzi neacceptate (`not_accepted`), fără efect (`no_effect`), diferență între camere (`room_difference`). |
| Entitate `climate` pe cameră + dashboard | noi | mai târziu | Împreună, într-un release spre Crăciun. |
| Eurotronic Spirit / Comet (SPZB0001, COZB0001, CoZB_dha): *heat* = boost (ventil deschis la maxim, Z2M setează flag-ul boost); cu comanda Temperatură SHC trece TRV-ul de pe *auto* pe *heat* (din 2.6.4) | noi (verificare baza Z2M, 2026-11-15) | mai târziu | **Risc asumat deocamdată.** Variante discutate: opțiune în cameră „Lasă termostatul pe auto” (implicit oprită, universală) sau detectare automată (pe *heat* doar dacă TRV-ul își schimbă singur ținta pe *auto*). Fără listă de modele hardcodată. |
| Aparate „doar cu moduri” (fir pilot: Comfort / Eco / Hors-gel / Off, fără temperatură): presetul aparatului pentru protecția la îngheț și același preset pe mai multe niveluri | GitHub #62, #63 (2026-12-01) | nu facem | Același preset pe mai multe niveluri strică recunoașterea modificărilor manuale (aparatul raportează Eco: Somn sau Plecat?); presetul de îngheț ar fi încă o opțiune pentru puțini. Soluție fără schimbări în SHC: un switch expus din ESPHome (pornit = Comfort, oprit = Hors-gel sau Eco), camera de tip *Switch (relay)* cu termometrul camerei; SHC reglează după temperatură și pune ordinul real pe fir, inclusiv la protecția la îngheț. Sau termostat în ESPHome și comanda Temperatură. |
| Activitatea reală de încălzire din altă sursă (priză cu măsurare de putere) pentru aparatele fără `hvac_action` (Adax local) | GitHub #16, #64 (OleBandole) | de decis (standby) | Ar corecta timpul de încălzire, graficele și învățarea (modelul învață din semnalul încălzire pornită / oprită; azi e ghicit cu histerezisul și dă zile cu 0 h deși caloriferele merg). Nu wați și praguri în SHC: varianta universală e un „Indicator de încălzire” opțional pe cameră (entități pornit / oprit, oricare pornită = încălzește; pragul îl face utilizatorul cu helperul Threshold), folosit doar pentru statistici și învățare, nu pentru cererea către centrală; indisponibil = estimarea de acum. Folosește doar cui are aparate fără `hvac_action` și un alt semnal; cerut de o singură persoană. Variante fără SHC: un termostat șablon (HACS) în fața caloriferului, cu `hvac_action` din priză (de verificat că integrarea are câmp pentru el), sau `hvac_action` cerut în integrarea Adax. Varianta pe releu (#16) refuzată de el: vrea termostatul caloriferului funcțional. |

## Idei

| Idee | Stare | Note |
|---|---|---|
| Perechi Proximity pe persoană | de decis | Timpul de drum ia deja câte un senzor pe persoană (2.6.4, contează cel mai scurt); Proximity are deja *nearest* pentru cea mai apropiată persoană. |
| Direcția din tendința timpului de drum (Waze / Maps) | de decis | |
| Dashboard generat automat (dashboard strategy): casa sus, câte un card pe cameră în grilă, opțional o pagină pe cameră | de decis | Alternativa mai mică la panou: același card, așezat automat; utilizatorul poate prelua controlul și îl modifică. Până atunci: un exemplu în ghid cu mai multe carduri (`show_rooms: false` pentru casă, `show_house: false` + `rooms:` pe cameră). |
| Linie în locul arcului (opțiune a cardului): pe rândurile pliate și, eventual, în camera deschisă | de decis | Discutat 2026-12-01, macheta în artifactul *SHC – camere pliate: arc sau linie* (două planșe). **Rând pliat:** linia pe lățimea rândului, numărul și săgeata de tendință în dreapta; scala protecția la îngheț → maximul casei (implicit 7–25 °C) dă ~17 px/grad pe ~300 px, față de ~7 px/grad pe arcul de 60 px (~125 px), iar liniile aliniate compară camerele dintr-o privire; rândul crește cu ~un sfert. **Camera deschisă:** numărul și săgeata sus, linia groasă cu capetele scalei sub ea, chipurile dedesubt pe două coloane; precizie cam egală (~380 px față de ~370 px de arc), înălțime cam egală, pierde forma arcului. Plăcile compacte rămân cu arc (o linie de ~120 px ar fi mai puțin precisă decât arcul de 84 px). Linia păstrează tot ce arată arcul: umplerea în culoarea nivelului, semnul țintei (deschis la pornirea anticipată), inelul de acum (portocaliu cu halou cât se încălzește), gri cu motiv când camera nu poate încălzi. Opțiune în editorul cardului, tradusă în 9 limbi; nu atinge integrarea. |

## Alte idei (2026-11-12)

| Idee | De unde | Stare | Note |
|---|---|---|---|
| O entitate `climate` pe cameră (ținta, nivelul, pornit/oprit), pentru asistenții vocali, cardurile de termostat, HomeKit / Google / Alexa | noi | de decis | SHC nu are `climate` pe cameră. Discutat 2026-11-12: `climate.<cameră>_termostat` pe dispozitivul camerei, fără setări noi. Arată temperatura camerei, umiditatea (dacă are senzor), ținta de acum și presetul (nivelul, cu numele camerei). Moduri: *auto* = normal (alegerea lui șterge modificarea manuală), *heat* = e activă o modificare manuală, *off* = cameră oprită (antiîngheț). Temperatura sau presetul setate de acolo = modificare manuală cu durata implicită a casei (ca *Set for a while*, fără buton Set: cardul standard trimite după ce te oprești, o nouă valoare o înlocuiește pe cea veche). Fereastra, pauza și siguranța au prioritate. De stabilit: numele, *off* = antiîngheț sau oprit, cât ține *off* (ca o modificare manuală sau până la *auto*); termostatul SHC exclus din dispozitivele camerelor (buclă). |
| Comutator „controlată de SHC” pe cameră (o cameră lăsată temporar în pace, din automatizări) | noi | de decis | Poate ajunge *off* al termostatului pe cameră, dacă îl facem. |
| Reglarea directă a deschiderii ventilului (%) | noi | nu facem | Reglează aparatul în locul lui: în afara principiului. |
| Temperatura resimțită pe cameră (umiditatea, eventual temperatura radiantă) | idee de la utilizator (2026-11-12) | de decis | Calculat cu PMV (ISO 7730): la temperaturi de casă umiditatea contează puțin (21 °C: 35% → 20,6 °C, 55% → 21,1 °C); efectul față de 50% variază cu cel mult ±0,15 °C pentru haine 0,7–1,3 clo și activitate 1,0–1,4 met, deci fără setări: resimțit = T + (umiditate − 50) × (0,025 + 0,0015 × (T − 21)). Formulele meteo (Apparent Temperature, Heat Index) exagerează în casă. Temperatura radiantă (pereți reci la 18 °C: −1,4 °C) nu se poate măsura fără senzor special: nu intră. Doar informativ, doar cu senzor de umiditate: senzor *Resimțit* pe cameră, atribut pe termostat (nu există câmp standard), în card lângă temperatură, umiditate și țintă. Nu schimbă ținta. |
| Echilibrarea camerelor (camere care se încălzesc mult mai greu decât altele) | idee de la utilizator (2026-11-12) | de decis | Sincronizarea confortului există deja: pornirea optimă pornește fiecare cameră după viteza ei învățată (livingul cu 40 min înainte, dormitorul cu 100). Împărțirea căldurii prin deschideri parțiale = echilibrare hidraulică / control procentual: nu facem. Idee rămasă: diagnostic din viteza învățată („dormitorul se încălzește de 2,5 ori mai încet decât restul casei: aerisire, robinetul de retur, calorifer mic”), ca alerta de diferență între camere, dar din învățare. |
| Control procentual al ventilului TRV (deschidere %) | discutat 2026-11-12 | nu facem | Ar face din SHC regulatorul (în afara principiului); risc dacă HA cade (TRV cu țintă mare și ultimul procent), baterie, fiecare TRV altfel; calibrarea cu senzor extern dă deja cea mai mare parte. |

## Din analiza de interfață și psihologie (2026-11-27)

Analiză a proiectelor de încălzire asemănătoare, a ghidului de design Home Assistant (carduri cu o acțiune principală clară, „features” pe cardul tile, Material 3) și a principiilor despre utilizatori (feedback detaliat, comparația cu propriul trecut, gradientul țintei, regula peak-end, legea lui Hick, tehnologia calmă).

| Idee | Principiul | Stare | Note |
|---|---|---|---|
| Simulator „−1 °C” pe cameră | feedback concret | de decis | Cât ar scădea încălzirea camerei cu un grad mai puțin, din modelul învățat (încălzire, pierderi, curba vremii), nu din istoric. Doar pentru camerele învățate. |
| Camerele comparate pe m² | comparație între camere | de decis | Atributul `area` există; statisticile împart timpul doar procentual. Pe m² se vede camera care pierde căldură (izolație). |
| Casa „calmă”: un singur rând liniștit când totul e în regulă | tehnologia calmă | de decis | Iese în față doar ce cere atenție (alerte, fereastră, pauză). |
| SHC ca „feature” pe cardul tile din Home Assistant (nivelul, „temporar”) | legea lui Jakob | de decis | Pentru cine nu vrea cardul mare; cardurile tile suportă controale rapide prin „features”. |
| Rezumat săptămânal opțional, prin notificare | feedback, tehnologia calmă | de decis | Un singur mesaj pe săptămână: orele pe regulă și comparația după vreme. |
| Diagnoza din învățare (o cameră se încălzește mult mai încet decât a învățat) | feedback | de decis | Aceeași idee ca la *Echilibrarea camerelor* de mai sus; pragul de discutat. |
| Butoanele camerei: trei vizibile (Temporar, Program, Grafic), restul sub „Mai mult” | legea lui Hick | de decis | Doar dacă șase butoane par prea multe. |
| Partea vizuală: duratele animațiilor, tema închisă și tab-ul Istoric, dimensiunile în grila Sections | ghid de design | mai târziu | Animațiile: scurte (~300 ms) pentru tranziții funcționale, ~650 ms pentru cele expresive (arcul e deja așa). Grila Sections: rând de 56 px, spațiu de 8 px. |
| Frunză „eco”, serii, insigne | — | nu facem | Moralizează și transformă încălzirea în joc. |
| Slider confort / eficiență | — | nu facem | Histerezisul, inerția și oprirea anticipată fac deja asta, cu sens clar. |
| Comparația cu alte case | — | nu facem | SHC nu are și nu trebuie să aibă date din afara casei. |

