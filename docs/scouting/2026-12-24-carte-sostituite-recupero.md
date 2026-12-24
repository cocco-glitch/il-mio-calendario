# Studio — Rimettere le flashcard sostituite per errore (24/12/2026)

Solo studio, su dati inventati. Nessun codice nell'app e nessun dato vero letto. Decide l'utente.

## Il difetto
Aggiungendo una flashcard a un mazzo, una carta con la domanda simile (al più il 20% delle lettere diverse) veniva eliminata e i suoi ripassi passavano a quella nuova: «Che cosa innerva il nervo III?» spariva
aggiungendo «…nervo IV?». Corretto in ff1d3094 (test `carta_aggiunta`).
- **Nato con** U-012 (08/12, commit c04844c), che serviva a tenere i ripassi quando si corregge un refuso in un appunto.
- **Online dal** 09/12/2026, 21:32Z, versione 0.88.0. Controllato nei file pubblicati: la 0.87.1 (08/12, 20:54Z) non ha la regola, la 0.88.0 sì.
- **Da dove:** «Nuova carta», «Chiedi a Wind», mappe, quiz dei piani, pacchetti importati in un mazzo con lo stesso nome.

## Che cosa resta di una carta sostituita
Provato in Chromium sulla build di prima della correzione (952c20c1), con Drive finto.

| Dove | Che cosa c'è | Fino a quando |
|---|---|---|
| Record eliminato (dispositivo e Drive) | domanda, risposta, mazzo; a parte la memoria con tutti i voti | 30 giorni dalla cancellazione, poi resta solo l'id |
| Cestino di questo dispositivo | la carta intera, spostata lì al 30º giorno | finché il cestino resta sotto 4 MB (escono le più vecchie); non va su Drive |
| Copie del giorno | la carta ancora viva | le ultime 7 copie |

La prima scadenza possibile è l'**08/01/2027** alle 21:32Z: 15 giorni da oggi. Dopo non sparisce subito, ma resta solo nel cestino del dispositivo che l'ha spostata.

## Come si riconoscono
Una carta eliminata è sospetta se il suo mazzo esiste ancora, non viene da un appunto né da un file, e vale almeno una di queste:
1. nello stesso istante (≤ 5 ms) è stata salvata una carta simile dello stesso mazzo;
2. nello stesso istante è stata eliminata anche la sua memoria. «Elimina» a mano non tocca la memoria, quindi questa firma la lascia solo la sostituzione.

Prova con 11 carte (nervi I–VI uno dopo l'altro, mean/median, tre casi da non segnalare):
- trovate 5 delle 6 sostituite;
- nessun falso allarme su: carta eliminata a mano, mazzo eliminato, refuso corretto in un appunto.

**Mancata:** il nervo I. Non era mai stato ripassato, quindi non ha memoria, e la carta che lo ha sostituito è stata sostituita a sua volta: l'istante è andato perso.
Si può elencare a parte come «forse», per somiglianza con un'altra eliminata, ma con il rischio di falsi allarmi.

Limiti: è un campione piccolo e scritto da chi ha scritto la regola. Non dice quante carte abbia perso l'utente: quello si vede solo sui suoi dati.

## Proposta
- **Dove:** una riga nel menu di Flashcard, «Carte sostituite (N)», che compare solo se N > 0 e sparisce quando la lista è vuota. Nessuna schermata fissa in più.
- **Riga:** la carta tolta, «sostituita da …», data, numero di ripassi, «Rimetti» e «Lascia così». Una per una, mai tutte insieme.
- **«Rimetti»:** la carta torna con i voti che aveva quel giorno. La carta che l'ha sostituita non si tocca, salvo la storia: porta ancora i voti dell'altra. Consiglio di toglierle solo quelli ereditati
  e di rimetterla fra quelle da ripassare oggi; i voti dati dopo restano nel registro.
- **Quando:** prima dell'08/01, così basta leggere i record eliminati e non serve cercare nel cestino locale.

## Decisioni per l'utente
1. Fare «Carte sostituite»? Consiglio: sì, prima dell'08/01/2027.
2. La carta che ha preso il posto: togliere i voti ereditati e ripassarla oggi (consigliato), o lasciarla com'è?

## Peso e file (stima, nessun codice scritto)
| File | Che cosa | Peso stimato |
|---|---|---|
| `src/su-richiesta/07-importacarte.ts` (chunk `studio-verifica.js`, 13.881 B su 24 KB) | ricerca delle carte sospette, foglio con «Rimetti» e «Lascia così», voti ereditati | 1,2–1,6 KB, circa 60 righe |
| `src/07-carte.ts` (`app.js`) | la voce nel menu, che carica il chunk | circa 100 B |
| `src/su-richiesta/07-aiuti.ts` (4 B liberi) | voce del tutorial e riga NOVITA | circa 150 B, da togliere altrove |
| `test/carte_sostituite.py` | le 11 carte della prova, più due dispositivi | nuovo |

Il numero N nel menu va contato dal chunk: contarlo a ogni disegno di Flashcard costerebbe in `app.js`.
