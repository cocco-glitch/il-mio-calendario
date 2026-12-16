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

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| NotebookLM (AI) | Nel quiz «Explain» con citazioni: al passaggio il brano, un clic al passo originale | fonte a 1–2 gesti | testo, non la pagina; con fonti brevi cita tutto il documento | [Google 2025](https://blog.google/innovation-and-ai/models-and-research/google-labs/notebooklm-student-features/) [C] |
| Adobe Acrobat Student Spaces (AI) | Nel riepilogo del quiz ogni risposta ha il segno della fonte che apre la sezione del PDF | il modello più vicino: PDF vero | solo nella revisione finale; mobile solo Android | [help 2025](https://helpx.adobe.com/au/acrobat/web/student-spaces/create-flashcards-quizzes.html) [C] |
| Knowt (AI) | Image occlusion con AI dalle immagini dei file | domande sulle figure in automatico | gratis 5 occlusioni/mese; fonte di pagina non confermata | [recensione 2026](https://www.scriptbyai.com/best-ai-flashcard-generators/) [D] |
| Gizmo / StudyFetch (AI) | Quiz da PDF | rapidi | feedback senza fonte | [itechguides 2026](https://www.itechguides.com/best/ai-study-tools/gizmo/) [D] |
| Anki | Image occlusion (dalla 23.10): etichette coperte sulla figura vera | richiamo attivo sulla figura | maschere a mano, scomode su telefono | [manuale](https://docs.ankiweb.net/editing.html#image-occlusion) [C] |
| AMBOSS | Dopo la risposta: spiegazione per opzione, immagini con sovrapposizioni, link alla Library nella stessa schermata | standard del feedback elaborato con immagine | contenuti redatti da esperti, non dai libri dell'utente | [features](https://www.amboss.com/us/features) [C] |

## Cosa dice la ricerca
- Feedback elaborato: effetto medio d = 0,48 su 435 studi; il contenuto informativo è il moderatore principale — Wisniewski 2020 [A]. Al computer: solo giusto/sbagliato 0,05, risposta corretta 0,32, spiegazione 0,49 — Van der Kleij 2015 [A]. → la pagina va **accanto** alla spiegazione, non al suo posto.
- Momento: nelle MCQ il feedback (immediato o ritardato) riduce le intrusioni dei distrattori — Butler & Roediger 2008 [B]; ritardato un po' meglio — Butler, Karpicke, Roediger 2007 [B]; differenza non significativa nella meta-analisi — Van der Kleij 2015 [A]. → subito dopo la risposta va bene; un riepilogo a fine sessione aggiunge il ritardo.
- Contiguità / split-attention: testo e figura vicini aiutano, g = 0,63 — Ginns 2006 [A], Schroeder & Cenkci 2018 [A]; repliche nulle esistono (2019) [B]. → a 360 px un **ritaglio** attaccato alla spiegazione, non la pagina intera in un'altra schermata.
- Coerenza: dettagli irrilevanti peggiorano (58 studi) — Sundararajan & Adesope 2020 [A]. → immagine nella domanda solo se la domanda dipende da lei.
- Recupero su immagini: funziona con materiale visivo significativo (mappe) [B], non con forme astratte [B], misto sui diagrammi molecolari [B].
- Immagini nelle MCQ di anatomia: domande più facili (n = 174, p < 0,001) — Anat Sci Educ 2021 [B]; in istologia nessuna differenza (195 item) — BMC 2015 [B]; l'immagine può fare da suggerimento — HAPS 2023 [B]; indizi involontari = difetto classico — Haladyna 2002 [A].
- Modelli sulle figure: GPT-4V giusto con ragionamento sbagliato, errore più frequente = lettura dell'immagine — Jin 2024 npj Digit Med [B]; grafici: GPT-4o 47,1% vs umani 80,5% — CharXiv 2024 [B]; HallusionBench 2024: 31% sulle coppie, risponde «a memoria» [B]; domande con immagine risolvibili senza guardarla — MMMU-Pro 2024 [B]. Generazione di MCQ da figure: solo preprint con cicli genera→valida→correggi (MAGMA-Edu, CmOS 2025) [B-]; nessuno studio revisionato che la validi [?].

## Valutazione
| Opzione | Efficacia [livello] | Costo | Peso/token | Rischi |
|---|---|---|---|---|
| R5-a ritaglio intorno alla frase citata, sotto la spiegazione, tocco → pagina intera | contiguità [A] + feedback elaborato [A] | ~3 h (+30 min per liberare app.js) | chunk nuovo ~1,5 KB gzip; 0 token | pagina sbagliata se la mappa stampata→PDF è incerta → mostrare solo se la citazione si ritrova sulla pagina |
| R5-b pagina intera in miniatura | contiguità più debole a 360 px | ~2 h | 0 token | testo illeggibile (lo stesso problema dell'intervento 19) |
| R5-c riepilogo delle pagine a Fine quiz | ritardo [B] | +1 h | 0 token | ridondante con R5-a |
| 16-a domande da figure con modello che vede, figura senza didascalia nella domanda | [B] contrastanti; rischio indizi [A] | 5–7 h + banco ~400k token subagenti (0 €) | 1–2 immagini per chiamata (~1,5k token l'una) | modelli deboli sui grafici (47%); tocca il motore collaudato |
| 16-b solo banco di misura prima del codice | — | ~2 h, ~200k token subagenti | 0 € | nessuno: decide con i numeri |

## Proposta di fusione
- Da AMBOSS: immagine nella stessa schermata della spiegazione. Da Adobe: si apre il PDF vero. Da Anki: figura con le scritte rivelatrici coperte (per il 16).
- Noi aggiungiamo: ritaglio a 0 token legato alla citazione già verificata (`MappaPagine`), frase evidenziata, figura ritagliata con `LezioneVoce.fascia` quando la citazione sta in una figura; un'unica sorgente di immagini di pagina (estratta da `07-lezione.ts`) per lezione, Wind e quiz.
- Scartato: foto prima della risposta (indizio, già deciso), pagina intera come primo livello (illeggibile a 360 px), foto in Esame.
- 16: prima il banco (16-b), poi il codice solo se la precisione regge.

## Piano e tattiche
1. Liberare ≥ 300 B gzip in app.js (spostare un blocco a richiesta) — test `prestazioni`.
2. Sorgente unica: `figura()`/`fascia()` di `07-lezione.ts` → modulo condiviso (lezione-voce.js o chunk nuovo); la lezione lo usa (test lezione_figure verdi).
3. Chunk `quiz-foto.js`: pagina da `sourceRef` (`FontiStudio.paginaCitata`), posizione della frase con le coordinate del testo di pdf.js, ritaglio ±, evidenziazione; se la frase non si ritrova → niente foto (solo testo). Test rosso prima: `test/quiz_foto.py` (2 materie, IT+EN, Esame senza foto, prima della risposta senza foto, 360 px senza scorrimento).
4. In `07-quizapp.ts` e `07-quizsessione.ts` il gancio dopo la risposta; tocco → «Apri pagina citata» esistente (nessun secondo lettore).
5. Aiuti + NOVITA + tabella di allineamento + Chromium 360 px + CI.
6. (16) Banco: 20 figure da 4 libri (2 materie × IT/EN), domande generate con la figura, giudici ciechi con e senza figura → precisione, tasso «risolvibile senza figura», scarto. Decisione con i numeri.

## Decisioni per l'utente
Decise dall'utente il 16/12 (tutte le opzioni consigliate):
- D1 R5 = ritaglio intorno alla frase citata (figura ritagliata se la frase è in una figura), tocco → pagina intera; niente foto se la frase non si ritrova.
- D2 riepilogo a Fine quiz: no, dopo (si guarda prima il registro d'uso).
- D3 punto 16: prima il banco di misura, niente codice nel motore finché i numeri non reggono.
- D4 ambito: quiz e sessioni di studio; mai in Esame né prima della risposta.

## Fonti
Nelle tabelle e nei punti sopra; elenco completo nel resoconto del subagente (16/12/2026).

## Esito del punto 16 (16/12/2026, sera)
Banco D3 fatto (`test/corpus/banco_figure/ESITO.md`): precisione 81% [66–91], scarto 8%, ma il 97% [86–100] delle domande si risolve
senza la figura (0/40 davvero utili). Decisione dell'utente: **punto 16 chiuso**, niente 16-a né banco «occlusione». Le figure restano
nella foto dopo la risposta (R5).
