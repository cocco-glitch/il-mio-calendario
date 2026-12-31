# Che cosa cambia nell'app a layout nuovo SPENTO, file per file

Chiesto da D il 27/12/2026: una differenza trovata a spento e assente da qui vale come rosso.
Confronto: `54acdb32` (uscita 3 di E, 27/12) contro il ramo unito. I file che l'uscita 3 cambia da sé (`06-drive.ts`, `07-audio.ts`, `07-audiodrive.ts`, `07-backup.ts`, `07-copievere.ts`, `07-proteggi.ts`) qui sono identici ai suoi, salvo ciò che aggiunge R73. I file `07-rami*.ts` non ci sono: si caricano solo da accesi.
Comando: `git diff $(git merge-base HEAD origin/main) HEAD -- <file>`.

| File | A spento |
|---|---|
| `public/style.css` | niente: una regola sola, per `.masc-chat.su`, classe messa solo da accesi |
| `src/01-util.ts` | **cambia**: a memoria piena si cancella anche `imc-chat`. Chi non ha mai acceso il layout non ha quell'archivio |
| `src/06-privacy.ts` | **cambia**: `imc-chat` si svuota al cambio di account e con «Cancella i dati»; `imc-rami` (la scelta del layout) invece resta |
| `src/06-drive.ts`, `src/06-privacy.ts`, `src/03-modello.ts` | **cambia** (R73, `2019d9ec`, non è del layout): se un'altra finestra cambia account, questa si ferma, lo dice una volta (avviso e stato di Drive: «L’account è cambiato in un’altra finestra») e si ricarica appena non c'è niente da perdere. Con una finestra sola niente |
| `src/07-sezionispiegazione.ts` | niente: solo un tipo |
| `src/09-main.ts` | niente, dietro `vuoleRami()`: anche il ridisegno quando `rami.js` arriva tardi. Una lettura di `localStorage` per disegno. Il nome della scheda in `data-scheda` è lo stesso |
| `07-aiclaude.ts` | niente: espone due funzioni che c'erano già |
| `07-aiuti.ts` | **cambia**: una voce in più nella guida («Nuovo layout») e una riga in «Novità» («C’è un nuovo layout da provare…»); esce dalle 12 la più vecchia, che resta nell'archivio. Lo sa anche Wind. Il resto no: `voci()` torna `ELENCO` se il layout è spento |
| `07-assistenteai.ts` | niente, dietro `rami()` |
| `07-biblioteca.ts` | niente, dietro `rami()` |
| `07-bibliotecapagina.ts` | niente: pezzi di funzioni spostati in funzioni con un nome (`menuLibro`, `vociMappa`, `versione`, `cestinaScelti`, `mess`, `trova`), stesso testo e stesso ordine; il disegno nuovo è dietro `rami()` |
| `07-cartelleviste.ts` | niente: a spento si esce a scrittura finita, come prima (`if (!rami()) await x`) |
| `07-giornata.ts` | niente: strada nuova solo se arriva un elenco di argomenti, e lo manda solo il layout nuovo |
| `07-lettore.ts` | niente: «Riprendi» si segna solo da accesi |
| `07-mascotte.ts` | **cambia**: 1) «Quiz su più pagine» sta in `lettore.js`, già caricato quando un libro è aperto; senza libro lo si scarica in quel momento, poi stesso messaggio; 2) chiuso un foglio di Wind aperto sopra un altro foglio di Wind, quello sotto torna attivo (prima smetteva di ricevere le risposte). Chat e scorrimento sono quelli di prima |
| `07-oggipilota.ts` | **cambia**: `set-pilota.js` (1,4 KB) si carica anche in Altro › Aspetto, per la riga dell'interruttore |
| `07-preparatutti.ts` | niente: `plurale()` al posto delle frasi scritte a mano, stesse parole; icona e frase più corta sono dietro `rami()` |
| `07-quizpagine.ts` | file nuovo: la funzione tolta da `07-mascotte.ts`, uguale |
| `07-quizpilota.ts` | niente, dietro `vuoleRami()` |
| `07-quizsessione.ts` | niente: passa un parametro in più, usato solo da accesi |
| `07-sessionestudioui.ts` | niente: il parametro `da` lo passa solo il layout nuovo; senza, stesso ordine e stessa voce |
| `07-setpilota.ts` | **cambia**: riga «Nuovo layout (in prova)» in Altro › Aspetto › Barra e vista iniziale, e accanto, solo la prima volta, il suggerimento che la spiega |
| `07-studionuovo.ts` | niente: `contenuto()` divisa in due, stesse righe nello stesso ordine |
| `07-trascina.ts` | niente: il fantasma del trascinamento cerca prima gli stessi elementi di prima; le classi in più esistono solo nel layout nuovo |

Fuori dai file: il service worker mette in copia i pezzi nuovi: 10 il 27/12 (67,0 KB compressi, 1 KB = 1.024 B), 11 dal 31/12 con `crea-rami.js` (73,5 KB; tempo non rimisurato). A 400 kbit/s il primo aggiornamento dura 1,5 secondi in più (`confronto-rete.py`, un giro: 24,3 contro 25,8). `app.js` pesa circa 0,4 KB in più per la via d'uscita (C4).

Avvisi, suggerimenti, timer e barra della selezione senza fondo nero (N59.20): solo da accesi, gli stili sono dentro `rami.js`. Lo prova `test/rami_neri.py` N5.
