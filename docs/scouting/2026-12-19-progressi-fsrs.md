# Scouting — Progressi FSRS: «quanto ricordi» (19/12/2026)

Fase 1 punto 7 della critica architetturale. Sessione Claude Code 01BbhZriy954zBaGTKX5dtA9, ramo `claude/new-session-gh5h1z` (= main `a4c7064`).

## Domanda

Lo studente vede in Progressi quanto ha **fatto** (schede, minuti, giorni di fila), non quanto **ricorda**. Le probabilità di ricordo FSRS esistono già per ogni elemento, ma sono sparse in 4 punti e per i piani AI non compaiono affatto.
Obiettivo: per ogni materia, un solo numero «ricordi oggi» e la previsione al giorno dell'esame, che porti a un'azione (Ripassa).
Criterio di fatto misurabile: a 360 px la card di ogni materia mostra «ricordi oggi» e, se c'è un esame, «all'esame senza ripassi». La card «Sotto-step più deboli» sparisce, i controlli visibili di Progressi non salgono e il test IT+EN passa da rosso a verde.

## Già nel progetto (inventario file:riga)

| Cosa | Dove | Esito | Nota |
|---|---|---|---|
| Nucleo FSRS-5, `recuperabilita(t, s)` | `src/07-fsrs.ts:12` | ✅ | Fonte unica della R; pesi `W` predefiniti, non calibrati sull'utente (4b non fatto) |
| R di un sotto-step, `Ripassi.ricordo(k)` | `src/07-memoria.ts:125` | ✅ | Solo i record `sub:`; `null` per gli esposti |
| Chip «🧠 N%» sugli argomenti | `src/07-memoria.ts:170`, usato in `src/07-extra.ts:233` e `src/07-studio.ts:693` | 🟡 | Emoji come icona e colori esadecimali fuori dai token (`coloreRicordo`, `:169`) |
| «Sotto-step più deboli» (media punteggi + 🧠) | `src/su-richiesta/07-progressi.ts:39-53`, chiamata in `src/07-extra.ts:207` | 🗑 | Stessi dati dei chip e della card materia: doppione |
| «media punteggi» nella card materia | `src/07-extra.ts:211` | 🗑→🔁 | È il punteggio al momento del quiz; la R è la sua evoluzione nel tempo |
| «Padronanza per concetto» (stati dei concetti) | `src/07-extra.ts:164`, `src/su-richiesta/07-padronanzaui.ts:60`, `07-concetti.ts:117` | 🟡 | Modello diverso (stati, non %); le sue R entrano nel numero nuovo; unificazione da valutare dopo |
| Rischio nella coda unica | `src/07-coda.ts:25,72,102` | ✅ | Usa già la R per elemento |
| Ripassi dei piani AI | `src/07-coda.ts:88-95` | ❌ | Rischio = `1 − ritenzione desiderata`: nessuna R per elemento. Le domande dei piani AI (`statq.neuro`, `sk` `qc-…`) hanno `s` e `ultimo`, ma nessuna vista le somma |
| Ricordo nel Generatore | `src/07-generatore.ts:31,39` | ✅ | Non cambia |

Fonti di memoria FSRS con `s` e `ultimo`: `memoria` con prefisso `sub:`, `carta:`, `con:`, `pag:`, più `statq.neuro` per le domande. Materia: `materiaDi(k)` per sotto-step e voci, `PianiAI.materiaDiSk(sk)` per le domande (`src/07-pianiai.ts:15`), `subCarta` per le carte (`src/07-coda.ts:27`).

## Come lo fanno le app

| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Anki (FSRS) | Statistiche: istogramma della R, «Estimated total knowledge» = R media × carte viste; tabella «True retention» | Numero onesto, una sola formula | Lo sviluppatore di FSRS dice che il totale è approssimato; nascosto in Statistiche, nessuna azione | docs.ankiweb.net/stats [C]; forum, gen. 2025 [D] |
| RemNote | FSRS con parametri adattati all'utente; R per carta definita nell'aiuto | Calibrato per utente | Nessuna vista documentata della R media | help.remnote.com [C] |
| Duolingo (fino a ~2022) | «Strength» di parole e abilità dalle previsioni del modello (HLR), barre che calano col tempo | Oblio visibile, invita a ripassare | Funzione ritirata, motivo non dichiarato | Settles & Meeder, ACL 2016 [B]; blog Duolingo [C]; wiki dei fan [D] |
| Gizmo (AI) | Ripetizione spaziata + gioco (vite, XP, leghe) | Coinvolgimento | Nessuna misura del ricordo documentata | recensioni [D] |
| Quizlet Learn | «Mastered» per set | Semplice | Misura di completamento, non di ricordo nel tempo | non verificato [?] |

## Cosa dice la ricerca

- **Stability bias:** le persone non prevedono il proprio oblio, a meno che l'oblio non sia reso evidente. Kornell & Bjork 2009, *JEP: General* 138:449 [B]; Koriat et al. 2004 [B]. → La previsione «all'esame, senza ripassi» rende evidente l'oblio. Che cambi poi il comportamento in un'app non è verificato [?].
- **Giudizi ritardati più accurati di quelli immediati** (delayed-JOL effect): Rhodes & Tauber 2011, meta-analisi [A]. → Una R calcolata da prove vere batte la sensazione di «saperlo» subito dopo lo studio.
- **Cruscotti di apprendimento:** poche prove di effetto sui risultati, effetti medi o grandi sul coinvolgimento. Matcha et al. 2020, revisione sistematica [A]; Kaliisa et al. 2024, 38 studi [A]. → Il numero da solo non insegna nulla: deve portare a un'azione (Ripassa).
- **Spaziatura e recupero attivo** (la base del ripasso che il numero invita a fare): Cepeda et al. 2006 [A]; Adesope et al. 2017, g ≈ 0,6 [A].
- **Calibrazione:** con meno di ~400 ripassi Anki consiglia i parametri predefiniti [C]; un'ottimizzazione su un solo mazzo ha abbassato la log loss da 0,51 a 0,48 [D]. → Il nostro numero è una **stima con pesi medi**: va scritto «circa» finché non c'è la calibrazione (accorgimento 4b).

Conflitto: il manuale di Anki dà il totale senza avvertenze, lo sviluppatore lo dice approssimato. Pesa di più lo sviluppatore, perché conosce la formula. Per questo scriviamo «circa» e non usiamo decimali.

## Valutazione

| Opzione | Efficacia [livello] | Costo | Peso | Rischi |
|---|---|---|---|---|
| 0. Niente (resta com'è) | — | 0 | 0 | Piani AI senza ricordo; doppione «Sotto-step più deboli» |
| 1. Solo sotto-step (`Ripassi.ricordo`) per materia | Previsione evidente [B] | ~1,5 h | +~0,2 KB | Vuoto per i piani AI, cioè per i 3 piani veri dell'utente |
| **2. Tutte le fonti FSRS per materia + previsione all'esame + azione** | [B] + azione richiesta da [A] | ~2,5–3,5 h | +~0,4 KB gzip (app.js ~283/300 KB) | Media tra elementi diversi (carta ≠ argomento); pesi non calibrati |
| 3. Grafico della curva per materia | Uguale a 2, più lettura | +3–4 h | +1–2 KB | Più controlli, contro la Fase 1 |

## Proposta di fusione (consigliata: opzione 2)

- **Da Anki** prendiamo la formula onesta: R media degli elementi ripassati almeno una volta, senza decimali, con «circa».
- **Da Duolingo** prendiamo l'oblio visibile, ma come previsione con una data: «all'esame dell'11/01, senza ripassi: ~54%». Niente barre che si svuotano da sole.
- **Dalla revisione dei cruscotti** viene la regola che il numero porta sempre a un'azione: «N a rischio › Ripassa».
- **Aggiungiamo noi** il calcolo per materia su tutte le fonti: sotto-step, carte, concetti, pagine e domande dei quiz, compresi i piani AI. Gli elementi solo «esposti» restano fuori.

Ogni elemento pesa 1 nella media (come in Anki). Alternativa: media per argomento prima, poi per materia. È più giusta tra tipi diversi, ma funziona solo dove c'è l'argomento (non nei piani AI) → decisione 2.

**Cosa si toglie (regola della sottrazione):**
- 🗑 la card «Sotto-step più deboli» (`07-progressi.ts:39-53`), perché i suoi dati stanno nei chip degli argomenti e nella riga nuova;
- «media punteggi» nella card materia, sostituita da «ricordi oggi».

Bilancio: una card in meno, un numero sostituito, una riga in più nella card materia. Nessuna card nuova.

**Unslop sulle parti toccate:** «🧠» diventa `icona()`; `coloreRicordo` passa ai token; l'urgenza si dice anche a parole («a rischio»).

## Piano e tattiche

1. **Test rossi prima.** Nella suite Node: `ricordoMateria` puro con fonti miste, oggi e alla data d'esame, esposti esclusi, materia senza dati → `null`. E2E `ricordo_materia.py` a 360 px: 2 materie, una IT e una EN; card con «ricordi oggi»; previsione con esame; «Sotto-step più deboli» assente; tocco su «a rischio» → Ripassa.
2. **`Ripassi.ricordoMateria(m, giorno)`** in `07-memoria.ts`: `{ r, n, aRischio }`, da `Fsrs.recuperabilita`. Nessun record nuovo e `schemaVersion` invariato.
3. **Card materia** (`07-extra.ts:211`): «ricordi oggi ~X%», poi «all'esame del GG/MM senza ripassi: ~Y% · N a rischio › Ripassa».
4. **Tolta** «Sotto-step più deboli»; chip con `icona()` e colori dai token.
5. **Tutorial e NOVITA:** voce `progpiega` aggiornata, riga in cima a NOVITA, la più vecchia nell'archivio (rotazione a 12).
6. **Verifica:** tsc, build, suite completa, CI, Chromium a 360 px con i dati di prova; inventario dei controlli rigenerato.

## Decisioni per l'utente

1. **Opzione:** 2, tutte le fonti con previsione e azione (consigliata), oppure 1, solo sotto-step.
2. **Peso nella media:** ogni elemento 1, come Anki (consigliato: vale anche per i piani AI); oppure prima per argomento.
3. **Togliere «Sotto-step più deboli» e «media punteggi»:** sì (consigliato) o no.
4. **Soglia «a rischio»:** R < 70% (consigliata: è il primo gradino arancione di `coloreRicordo`, sotto la ritenzione desiderata 0,90) o R sotto la ritenzione desiderata del giorno.
5. **Restano aperte da prima:** Studio si apre su Piano (ora) o su Ripassa; «Padronanza per concetto» da unificare in un intervento dopo.

## Fonti

- Anki Manual, Statistics: https://docs.ankiweb.net/stats.html [C]
- Forum Anki, «Estimated Total Knowledge over time» (gen. 2025): https://forums.ankiweb.net/t/feature-request-estimated-total-knowledge-over-time/53036 [D]
- Forum Anki, «Store Retrievability in Review Logs» (ago. 2025): https://forums.ankiweb.net/t/store-retrievability-in-review-logs/65374 [D]
- RemNote, Understanding Spaced Repetition: https://help.remnote.com/en/articles/9337171-understanding-spaced-repetition [C]
- Duolingo blog, How we learn how you learn: https://blog.duolingo.com/how-we-learn-how-you-learn [C]; Settles & Meeder 2016, ACL [B]
- Kornell & Bjork 2009, A stability bias in human memory: https://web.williams.edu/Psychology/Faculty/Kornell/Publications/Kornell.Bjork.2009.pdf [B]
- Rhodes & Tauber 2011, *Psychological Bulletin* 137:131 (delayed-JOL, meta-analisi) [A], dalla conoscenza di Claude (giugno 2026)
- Matcha et al. 2020, *IEEE TLT* 13(2):226: https://digital.library.adelaide.edu.au/items/6cb25a66-ac4c-43b5-b12c-d57be8cd9c81 [A]
- Kaliisa et al. 2024, revisione su 38 studi: https://arxiv.org/abs/2312.15042 [A]
- Expertium, Benchmark of Spaced Repetition Algorithms: https://expertium.github.io/Benchmark.html [C]
- Cepeda et al. 2006, *Psychological Bulletin*; Adesope et al. 2017, *Review of Educational Research* [A], dalla conoscenza di Claude
