# Scouting — Foto della pagina nei quiz (R5) e domande dalle figure (16) (16/12/2026)

## Domanda
Dopo una risposta al quiz lo studente vede solo testo (citazione «…», linguetta «p. N»). Per tornare al libro deve aprire il lettore
(«Apri pagina citata», solo nelle sessioni di studio). R5: mostrare la foto della pagina (o della figura) **dopo la risposta**, senza svelarla prima.
16: domande nate da una figura del libro, con la figura **nella domanda**.
Criterio di fatto: (R5) foto visibile entro 1 tocco dopo la risposta, a 360 px senza scorrimento orizzontale, 0 token, mai prima della risposta né in Esame;
(16) banco a 2 materie × IT/EN con giudici ciechi: precisione non inferiore al motore attuale (IC95%) e tasso di scarto riportato.

Decisioni già prese dall'utente (voce 128, 16/12): foto DOPO la risposta; nella domanda solo per domande nate da figure (16).

## Già nel progetto
- `07-quizapp.ts:17` la domanda ha già `img?: {i, cap, f}[]` (SVG importati dalla banca, `qz-fig` con zoom, `:451`) e `sourceRef` (`07-neuro.ts:23`: libro, pagina, file, versione, numerazione).
- `07-quizapp.ts:408/450` linguetta «p. N» (non in Esame). `07-quizapp.ts:387` citazione `<blockquote>` nella spiegazione.
- `07-quizsessione.ts:254` «Apri pagina citata» → `FontiStudio.paginaCitata` (`07-fontistudio.ts:81`): pagina stampata → pagina PDF con `MappaPagine`, controlli di versione; apre il lettore intero (molti tocchi, tutta la pagina).
- Figure: `figura(lib, n)` in `07-lezione.ts:178` (copia locale → in Claude il pezzo `PdfPezzi.pagina`) → `immagineLettore` (`07-manoeditor.ts:764`, soglia «figura vera») → `paginaInImmagine` (JPEG 1000 px, l'unico disegno di pagina); `LezioneVoce.fascia/ritaglia` (`07-lezionevoce.ts:20`) ritaglia la figura sopra la didascalia; `Lettore.didascalia` è la regola unica della didascalia.
- Motore quiz: `07-filtroquiz.ts:106` RIMANDO **scarta** le domande che citano «la figura», «tabella N»… (regola universale del 09/12). Il prompt (`07-masterprompt.ts:204`) chiede `fonte: [[Manuale, p. X]]` con pagina stampata.
- Visione: `IA.testo` con `image_url` (`07-ia.ts:754`), Claude con chiave (`07-aiclaude.ts:46`) e artefatto (`07-artefatto.ts:93`) già la passano.
- Pesi gzip: app.js 307.198/307.200 (2 B liberi) → il codice nuovo va in un chunk a richiesta; quiz-sessione.js, lezione-voce.js con margine da misurare.
