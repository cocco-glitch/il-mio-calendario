# Scouting — gesti e mappa delle funzioni del blocco appunti (11/12/2026)

## Domanda
Richiesta dell'utente dell'11/12: nel foglio a mano lo scorrimento con un dito deve essere fluido su X e Y come in Obsidian, anche solo per assi
(su↔giù, sinistra↔destra, non in diagonale). Il pizzico è già fluido. In più: rimappare le funzioni dell'editor appunti in modo più intuitivo,
se non è già in programma (`FINALE.md` non ne parla; in tabella di marcia ci sono solo U-093, U-160, U-162, U-088).
Criterio: con un dito, una passata verticale a zoom > 100% non sposta il foglio di lato (deriva orizzontale = 0 px), e la passata
orizzontale non lo sposta in verticale; l'inerzia segue lo stesso asse; con due dita lo spostamento resta libero.

## Già nel progetto
- `src/su-richiesta/07-manoeditor.ts:263-301`: un dito scorre il foglio «a mano» (`touch-action: none`), libero in 2D, con inerzia;
  ciò che avanza in verticale passa alla pagina (`scorrevole()`). Nessun blocco d'asse: a zoom 250% una passata verticale con il pollice
  (che non è mai dritta, ±10–20°) sposta anche di lato.
- `:165-260`: due dita = zoom e trascinamento insieme, mattonelle scalate durante il gesto (A+B del 09/12). Questo è il «pinch fluido».
- `public/style.css:882`: il foglio è un riquadro `overflow: auto` alto `min(70vh, 900px)`, dentro la pagina che scorre a sua volta.
- Barra della penna (F, 09/12, `07-manoeditor.ts:609-647`): ▴, 5 strumenti, colore, ↶ ↷, ⋯ con fino a 8 voci.
- Barra del testo (`src/07-appunti.ts:288-294`): H, •, ::, ✨ AI, 🎙, Anteprima, ▾ → **7 tasti** (regola ⭐: più di 5 = tendina). U-093 la tocca già.
- ⋯ dell'appunto (`src/07-appunti.ts:316`): fino a **9 voci** in fila (Step e carte, Feynman, Cornell, Copri e ricorda, Riscontro AI, Drive,
  Carte, Quiz, Elimina).

## Come lo fanno le app
| App | Scorrimento con un dito | Fonte [livello] |
|---|---|---|
| iOS UIScrollView (Note, Files, Safari) | `isDirectionalLockEnabled`: l'asse si decide all'inizio della passata; diagonale solo se la passata parte in diagonale | documentazione Apple [C] |
| Obsidian (mobile) | per assi, come descritto dall'utente (provato da lui l'11/12) | prova dell'utente [D] |
| GoodNotes / Notability | un dito scorre se «disegna col dito» è spento; due dita = zoom + pan libero | documentazione e uso comune [D] |

## Cosa dice la ricerca
- Legge di Fitts e costo dei gesti: correggere a mano la deriva di una passata costa tempo e attenzione. Ridurre i gradi di libertà del gesto
  più frequente (scorrere per leggere) riduce gli errori [D, principio di progettazione, nessuno studio specifico su questo gesto].
- Carico cognitivo estraneo (Sweller): ogni correzione del foglio che «scappa di lato» è carico non legato al contenuto [A per il principio,
  ? per l'entità dell'effetto in questo caso].

## Proposta
**A — blocco d'asse per un dito (consigliata).** Dopo 10 px di movimento si sceglie l'asse dominante; se la passata è entro ±25° da un asse
si scorre solo su quello (inerzia compresa) fino al rilascio. Oltre ±25° (passata chiaramente diagonale) resta libera, come in iOS.
Due dita restano libere. ~15 righe in `07-manoeditor.ts`, E2E con passate simulate a 360 px. Peso: `mano-editor.js` +~150 B gzip.
**B — blocco rigido** (solo assi, mai diagonale): come descritto per Obsidian; più semplice, ma per spostarsi in diagonale servono 2 passate
o due dita.

**Mappa delle funzioni (da confermare voce per voce, regola di allineamento):**
1. ⋯ dell'appunto da 9 voci in fila a 3 gruppi con titolo: «Studia con questo appunto» (Feynman, Cornell, Copri e ricorda, Riscontro AI,
   Carte, Quiz), «Collega» (Step e carte, Drive), «Elimina» in fondo in rosso. Stesse funzioni, nessuna nuova.
2. Barra del testo da 7 a 5 tasti: H, •, ::, Anteprima, ▾; nella ▾ vanno ✨ Domande con l'AI e 🎙 Lezione audio (+ 📎 di U-093).
3. «Il dito scrive / il dito scorre» esce dal ⋯ della penna: tocco prolungato su ✒️ (regola dei tasti multifunzione) con «Scrivi col dito»,
   «Scorri col dito», tipo e spessore. Resta anche nel ⋯ (il tocco prolungato non è mai l'unica via).
4. ⋯ della penna solo per il foglio: Penna, Foglio, Righello, Pagine, Incolla, 100%.
Ogni punto ha il tutorial in `ELENCO` di `src/su-richiesta/07-aiuti.ts`; il cambio d'aspetto segue la skill unslop.

## Esito (11/12, scelte dell'utente: A «come iOS» e i 4 riordini; direzione unslop «indice del quaderno», modalità rifinitura)
- Blocco d'asse: `785bd11`, E2E `test/appunti_asse.py` (rosso sulla base: deriva 28–41 px, 151 con l'inerzia; ora 0).
- `tendina()` accetta `gruppo` (titolo grigio, `role=group`) e mette una linea sopra la voce pericolosa in fondo; menu alto fino a 75vh
  (a 60vh il gruppo «Dito» del ⋯ della penna restava tagliato a 360×780).
- ⋯ dell'appunto: Studia (6), Collega (Step e carte a mano, Drive), linea, Elimina. Barra del testo a 5 tasti per tutti: ✨ e 🎙 in cima
  alla ▾ (il pilota D5.4 li nascondeva via CSS; ora fa solo il segno «mp»); l'assistente vocale usa `audioAppunto` invece del pulsante.
- ⋯ della penna: Foglio, Inserisci, Dito («Dito: scrive» / «Dito: scorre» con la spunta). Tieni premuto ✒️ (`lungo`): scrivi o scorri col
  dito, tipo e spessore; tutorial `manopenna`, `apstrumenti` aperto dall'editor per tutti.
- Deviazione dalla proposta: la scelta del dito resta anche nel ⋯ (regola ⭐: il tocco prolungato non è mai l'unica via).
- E2E `test/appunti_riordino.py` (rosso sulla base: 4 KO e arresto); aggiornati senza togliere controlli appunti, appunti_pilota, calcoli, u090.
- Resta (pre-esistente): l'emoji 🎚 di «Penna: tipo, spessore» non è nel set di icone e si vede come un segno sottile.
