# N59.2 · Funzioni che la nuova Home chiama

26/12/2026, sessione G. Base: `7682be83` (unione di `39a488e4`). Righe lette nel codice, non a memoria.
Regola: la Home nuova è solo vista. Legge lo stato con le funzioni qui sotto e per agire chiama quelle che ci sono.

## Riquadri

| Riquadro | Cosa legge | Cosa chiama al tocco |
|---|---|---|
| **Adesso** | `sessioneAperta` `07-studiaora.ts:13`, `voceDaRiprendere` `:14`, `StudiaOraUI.adesso` `su-richiesta/07-studiaoraui.ts:203` | `StudiaOraUI.studia` `:228` (Inizia), `apriStudiaOra` `07-studiaora.ts:15` (altra durata), `apriSessione` `:16` (riprendi) |
| **Oggi** | `studioDiOggi` `07-studio.ts:784`, `stepDiOggi` `08-viste.ts:180`, `Studio.nomeVoce` `07-studio.ts:304`, `etichettaProva` `:780`, `coloreMateria` `:98` | si apre in rami |
| **Esame** | `esameVicino` `08-viste.ts:178`, `esamiNoti` `07-studiaora.ts:65`, `Studio.pianiAttivi`, `Studio.stepFatto` `07-studio.ts:324` | `apriPreparazione` `07-studiaora.ts:17`, `MenuLungo.esame` |
| **Rimaste indietro** | `Studio.inRitardo` `07-studio.ts:346` | si apre in rami; «Sposta» = `apriRipianifica(piano)` `07-ripianifica.ts:113` |

## Rami di «Oggi»

| Ramo | Funzione di oggi | Riuso |
|---|---|---|
| Voce del piano | `apriVoceGiorno` `07-studio.ts:798`; azioni `MenuLungo.voce` `08-lungo.ts:153`; spunta `Studio.segnaStepAMano` `07-studio.ts:337` | intero |
| Simulazione, verifica, revisione | `avviaProva` `07-studio.ts:750` | intero |
| Promemoria scaduti | primi in Oggi `08-viste.ts:235`; ora un blocco in Home accanto a «Rimaste indietro» (uno: nome, spunta e tocco che lo apre; di più: il conto, e aperti in fila), e per primi in «Oggi». Nessuno: nessun blocco. Prova `home_rami` R21 | intero |
| Evento e promemoria | `occorrenzeDelGiorno` `03-modello.ts:1183`, `rigaOcc` e `rigaTaskIn` `08-viste.ts` | intero |
| Ripassi di oggi | `CodaRipasso.dovuti` e `.conta` `07-coda.ts` | intero |
| Quiz da riprendere | `quizDaRiprendere` `07-quizsessione-tipi.ts:29` | intero (dà già la riga) |
| Mattino e sera | `rigaRituali` `07-chiusura.ts:36` | intero (dà già la riga) |
| Avvisi | `avvisiOggi` `08-viste.ts:190` (giorno troppo pieno, modalità esame, com'è andato l'esame) | intero |
| Nessun dato | `iniziaIn3Passi` `08-viste.ts:261` | intero |

## Niente da separare (corretto il 26/12, dopo la prima stesura)

La prima stesura chiedeva di separare tre funzioni dalla vista. Scrivendo la Home si è visto che non serve: nessun file esistente cambia, tranne l'aggancio.

1. **Ritardo.** `Studio.inRitardo` dà solo le voci. La Home le ritrova nei piani e ne prende piano e giorno. Quali siano in ritardo lo decide sempre e solo `inRitardo`.
2. **Adesso.** La prima attività si legge da `StudiaOra.componi(minuti)`, la stessa funzione che «Inizia» usa per avviare la sessione. Il titolo grande dice quindi ciò che parte davvero.
3. **Impegni.** `occorrenzeDelGiorno` e `taskDelGiorno` ci sono già. Gli scaduti si filtrano con `taskScaduto`, come in `agendaOggi`: è l'unica riga ripetuta.

## Dentro «Oggi» (N59.4, sostituisce mattina, pomeriggio e sera)

«Oggi» è la stessa vista di Studio, `RamiGiorno.livello` in `07-rami3giorno.ts`: striscia dei giorni, mappa di quel giorno, strumenti sul posto.
In più la Home ci mette gli impegni del giorno scelto e, solo oggi, «Come hai dormito?», «Chiudi la giornata», «Da ripassare», l'avviso di giornata piena.
Oltre 8 cose le attività fatte stanno in una riga e i ripassi di fila in un riquadro: R3 controlla che riquadri, ripassi e fatte sommati facciano il totale.

## Una risposta sola: l'ordine del piano (utente, 26/12, 12:09Z)

Home, Oggi e Studio nominano la stessa attività, e «Inizia» fa partire quella. La sceglie `RamiGiorno.adesso`, in quest'ordine:

1. la prima attività non fatta di oggi, come sta nella mappa, anche se la sua ora è passata; senza orario, in fondo;
2. finito oggi, la più vecchia rimasta indietro;
3. finite anche quelle, o senza un piano in corso, il motore, come nel layout di prima.

Se dello stesso argomento manca un livello più basso, di oggi o rimasto indietro, viene prima quello (rimandato a un giorno dopo, no): lo decide `SessioneStudioUI.daPiano`, la funzione che usa anche l'app di oggi.
«Prossima, 15:00» se deve ancora venire, poi «Adesso»: cambia da sé quando arriva l'ora.
«Inizia» apre il primo passo dell'attività (quello del motore: lezione, quiz, prova a freddo) e avvia il timer coi minuti scritti. La sessione composta dal motore resta in «altro».
Sotto, «N cose da ripassare»: numero e parole di Ripassa. Non dice «in scadenza» perché il conto comprende le carte nuove.
Prove: `studio_rami` S7 e S13, `home_rami` R7 e R12. L'atteso è calcolato a parte, in `test/comune_rami.py`.

## Dalla Home di prima a questa, cosa per cosa (N59.10)

La bozza scelta dall'utente è il modello. I tocchi si contano dalla Home. Provato in Chromium da `test/home_rami.py`, R16-R20.

| Prima | Tocchi | Adesso | Tocchi |
|---|---|---|---|
| Riga «Inizia la giornata» sopra tutto | 1 | Oggi, primo ramo «Come hai dormito?» | 2 |
| Riga «Chiudi la giornata» la sera | 1 | Oggi, ultimo ramo | 2 |
| Avviso «Oggi 5 h di studio impegnativo» | | «Giornata piena» nel blocco Oggi; l'avviso intero è la prima cosa dentro Oggi | 1 |
| Modalità esame e «Spegni» | 1 | «Solo ripasso, niente carte nuove» nel blocco Esame; intera, con «Spegni», dentro Esame | 2 |
| Com'è andato l'esame | 1 | Resta in Home | 1 |
| Campo «Chiedi o aggiungi…» | 1 | Wind nella barra, o «+» in Home e in Oggi. Con Wind spento il campo resta in Oggi | 1 |
| Rimaste indietro: «Guardale o spostale» | 1 | Riga tratteggiata con «Sposta»: apre l'elenco, non sposta da sola | 1 |
| «?» dei suggerimenti | 1 | Ingranaggio, «Suggerimenti»; oppure ingranaggio tenuto premuto | 2 |
| Pallino di Drive nella testata | | Sull'angolo dell'ingranaggio, con la voce per VoiceOver | |
| Elenco delle attività della sessione (tocco su «Adesso») | 1 | «Adesso», «altro»: la sessione composta dal motore. Il tocco apre l'argomento, come nella bozza | 1 |

## Dentro un argomento

Il primo passo e i materiali vengono da `StudioNuovo.materialiVoce` (la stessa funzione del foglio della voce); per i corsi a schede da `MenuLungo.voce`.
In evidenza sta il prossimo passo; sotto, i rami degli altri tipi: Lezione, Quiz, Flashcard, Appunti, Mappa, Libro, tratteggiati se da creare. In fondo Chiedi a Wind, Segna fatto, Sposta.
Ciò che non è un ramo (timer, prova a freddo, richiamo, giorno nel piano) sta in «Altre azioni», al massimo 7 voci. R19 passa tutti i menu diversi del piano di prova e controlla che nessuna azione sia persa.
Il codice è in `07-rami2voci.ts`, un pezzo suo, perché Studio apre lo stesso livello.

## Peso (26/12, gzip 9)

- `app.js`: 308.007 → 308.138 B, tetto 308.224: restano 86 B.
- Con N59.10: `rami.js` 7.135 B (tetto 7 KB), `rami-voci.js` 2.440 B (2,5 KB), `home-nuova.js` 5.093 B (6 KB), stili compresi. `app.js` 308.152 B.
- A interruttore spento non si eseguono e i loro stili non entrano nella pagina. Il service worker li scarica comunque in sottofondo, come tutti gli altri pezzi.
