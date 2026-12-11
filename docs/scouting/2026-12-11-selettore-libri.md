# Scouting — Un solo selettore di libri e materie, una sola mappa delle pagine (R10 · U-052, 11/12/2026)

## Domanda
Lo studente sceglie «il libro» in 11 punti dell'app e ogni punto mostra un elenco diverso (6 filtri diversi): lo stesso libro c'è in un posto e manca in un altro, e in due punti viene scelto in silenzio. La mappa pagina stampata → pagina PDF si corregge in tre editor che non si parlano: una correzione fatta in Fonti viene cancellata dal Centro.
**Criterio di fatto:** (1) tutti i punti di scelta leggono da una sola funzione: stesso libro, stessa presenza, stesso ordine; (2) nessun punto aggiunge un PDF fuori dalla Biblioteca; (3) una correzione della mappa fatta in un punto sopravvive agli altri due (test: correggo in Fonti → passo dal Centro → la pagina resta corretta).

## Già nel progetto
- `Biblioteca.libri()` (`src/su-richiesta/07-biblioteca.ts:47`) esiste ma sta in un chunk: 9 dei 11 punti leggono `Stato.tutti('libro')` da soli, ciascuno col suo filtro.
- `BibliotecaUI.moduloAggiungi` / `daDispositivo` / `daDrive` (`07-bibliotecaui.ts:90,105,140`): l'unico ingresso che gestisce versioni (U-202), parti (U-036), doppioni e cestino. FontiStudio non lo usa (`07-fontistudioui.ts:127-146`).
- Modello buono della mappa già scritto: `Centro.conAncore` / `mappaDi` / `applicaAncore` (`07-centro.ts:371-400`): ancore dello studente **sopra** la misura automatica, fonte `mano`, misura conservata. Lo usa solo il Centro (`07-strumentiquiz.ts:265-321`).
- Decisioni: «Biblioteca come sorgente unica» è la radice di R10 (tabella di marcia); il Quaderno NB si appoggia a R10 (DECISIONI, riga «Dopo R8 e R10»).

### Gli 11 punti di scelta e i loro filtri (verificati nel codice, base 11096d9)
| # | Punto | file:riga | Filtro | Difetto |
|---|---|---|---|---|
| 1 | Crea › Quiz/Appunto: elenco «libri» | `src/su-richiesta/07-crea.ts:29` | PDF qualsiasi, 6 più recenti | include PDF senza id (inutilizzabili) |
| 2 | Wizard «Crea piano» › Libro | `src/su-richiesta/07-pianocrea.ts:13` | PDF con id **o** indice | — |
| 3 | Wizard › 📚 (foglio Biblioteca) | `src/su-richiesta/07-pianocrea.ts:37` → `07-bibliotecaui.ts:157` | elenco per cartella, PDF con id | secondo selettore nello stesso modulo |
| 4 | Foglio Quiz della voce di piano | `src/su-richiesta/07-quizpiano.ts:14` | PDF con id, materia **identica** o tutti | codice vs nome: «Chimica» ≠ «CHIM» → tutti |
| 5 | Coda quiz › Libro | `src/su-richiesta/07-codaquizui.ts:132` | PDF qualsiasi | include PDF senza id |
| 6 | Modulo completo Crea quiz › Fonte › Libri | `src/07-creaquiz.ts:297` | PDF con id | — |
| 7 | Piano classico › Libro | `src/su-richiesta/07-conservati.ts:75-79` | solo con indice | **preseleziona il primo e riempie l'indice in silenzio** |
| 8 | Fonti di una scheda (FontiStudio) | `src/su-richiesta/07-fontistudioui.ts:58-59` | materia identica (minuscole) | se la materia è un codice non trova nulla; aggiunta PDF propria |
| 9 | 📎 Appunti / Crea quiz «dalla Biblioteca» | `src/su-richiesta/07-biblioteca.ts:177-179` | 6 PDF più recenti | un libro vecchio non c'è |
| 10 | Pagina Biblioteca | `src/su-richiesta/07-bibliotecapagina.ts:15` | PDF qualsiasi | (riferimento visivo dell'utente) |
| 11 | Cerca › Libri | `src/su-richiesta/07-preparazione.ts:281` | PDF qualsiasi | — |

### Le tre strade della mappa
| Editor | file:riga | Cosa salva | Difetto |
|---|---|---|---|
| Fonti › «Conferma la corrispondenza» | `src/su-richiesta/07-fontiindiceui.ts:58-61`, salvato da `07-fontistudioui.ts:185` | `mappa = daMano(ancore)`; fonte del libro resta `auto`, `ancore` non salvate | la misura viene **sostituita** da una sola ancora; il Centro (`07-centro.ts:352`, fonte `auto` + misura nuova) la sovrascrive |
| Centro › A–D, ancore, prova a 3 pagine | `src/su-richiesta/07-strumentiquiz.ts:265-321` → `07-centro.ts:396-422` | `ancore` + `misurata`, fonte `mano` | modello giusto |
| Biblioteca › mappa mancante | `src/su-richiesta/07-biblioteca.ts:77-87` | una domanda, `ancore`, fonte `mano` | va bene ma non passa da `conAncore` (la misura non c'è) |

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Zotero 8 | un solo dialogo di citazione per Word, Google Docs e lettore PDF; modo «Elenco» (cerca in tutto) e modo «Libreria» (collezioni); in testa l'elemento già aperto | un archivio, un selettore, il contesto in cima | alcuni utenti rimpiangono l'albero completo | [C] zotero.org/support/kb/classic_citation_dialog (2025-26); [D] forum «Please bring back the classic dialog» |
| Zotero (lettore) | pagine dalle etichette del PDF | — | etichette mancanti o non numeriche → salti alla pagina sbagliata; nessuna correzione a mano dell'offset | [D] forums.zotero.org/discussion/129051, /128936 (2025-26) |
| NotebookLM (AI) | fonti per quaderno, spunte per limitare la chat | scelta esplicita e visibile | quaderni isolati: la stessa fonte va ricaricata in ogni quaderno, niente sposta/copia | [C] support.google.com/notebooklm/answer/16206563; [D] richiesta utenti «move sources between notebooks» |
| Calibre | una libreria per tutto, i lettori la consultano | archivio unico | numeri di pagina solo per EPUB (7.17) | [D] citato nel forum Zotero |

Lezione dalle app: **un archivio e un dialogo, con il contesto preselezionato in modo visibile** (Zotero) batte gli archivi per contenitore (NotebookLM, dove il difetto più chiesto è proprio il riuso delle fonti). Sulla mappa nessuna app vista offre un modello migliore del nostro `conAncore` (misura automatica + correzioni dello studente sopra): Zotero si ferma alle etichette del PDF, che è il nostro primo gradino.

## Cosa dice la ricerca
- Effetti dell'apprendimento (recupero, spaziatura…): **nessuno in gioco direttamente**. È infrastruttura: il beneficio è togliere attrito, non insegnare meglio.
- Carico cognitivo estraneo: lavoro sull'interfaccia che non serve al compito riduce le risorse per il compito — teoria del carico cognitivo, Sweller e coll. [A per l'effetto in istruzione; ? per la trasferibilità a un menu a tendina: non verificato].
- Legge di Hick-Hyman: tempo di scelta ~ log₂(n+1) **solo per elenchi ordinati**; per elenchi non ordinati serve la scansione lineare; la sua applicazione in HCI è spesso eccessiva — Liu et al., CHI 2020 [B]. Conseguenza pratica: elenco ordinato (materia del contesto in testa, poi alfabetico) e non 6 ordini diversi.
- Coerenza (euristica n. 4 di Nielsen): stesso oggetto, stesso aspetto e stesso comportamento [D, opinione di esperto molto citata].

## Valutazione
| Opzione | Efficacia | Costo (stima) | Peso | Rischi |
|---|---|---|---|---|
| A. Solo una funzione sorgente `libriScelta()` in app.js, selettori invariati | elenchi coerenti [D] | ~2 h | +~0,3 KB app.js | restano 6 `<select>` scritti a mano |
| **B. Funzione sorgente + un componente `campoLibro()` (select nativo: «Scegli il libro…», materia del contesto in testa, «＋ Aggiungi un libro» in fondo → modulo della Biblioteca)** | elenchi e comportamento coerenti; niente preselezione muta | ~5 h | +~0,8 KB app.js (margine 2,6 KB) | 5 test E2E vecchi da aggiornare ai nuovi nomi accessibili |
| C. Foglio di scelta con ricerca e cartelle (modello Zotero «Libreria») | migliore con > 20 libri [?] | ~10 h + redesign unslop | chunk nuovo ~3 KB | troppo per un elenco che oggi ha 6–10 libri |

## Proposta di fusione
B adesso, C solo se i libri superano ~20 (misura: oggi l'utente ne ha meno di 10 per i test del corpus). Da Zotero: un dialogo, contesto in testa e visibile. Da NotebookLM: niente, il suo difetto è il nostro punto di partenza. Nostro: «＋ Aggiungi» dentro il selettore porta al solo ingresso della Biblioteca, così nessun punto aggiunge PDF per conto suo. Mappa: un solo modello, `Centro.conAncore`, spostato in un punto raggiungibile da Fonti e Biblioteca.

## Piano e tattiche
1. **I1 — sorgente unica dei libri** (`libriScelta(opz)` + `campoLibro()` in app.js) usata dai punti 1, 2, 4, 5, 6, 7, 9, 11; punto 7 senza preselezione muta. Test E2E rosso sulla base: stesso libro (materia per codice, PDF dal dispositivo) presente in tutti i punti; il Piano classico parte da «Scegli il libro…».
2. **I2 — FontiStudio dalla Biblioteca**: selettore = `campoLibro`; «PDF dal dispositivo» passa da `BibliotecaUI.daDispositivo` (versioni, parti, doppioni). Test: stesso PDF aggiunto da Fonti e da Biblioteca → un libro solo.
3. **I3 — una sola mappa**: «Conferma la corrispondenza» salva con `conAncore` (fonte `mano`, misura conservata); test: correzione in Fonti → `Centro.libroDa` → la pagina resta; le altre pagine seguono la misura. Esempi da due materie, italiano e inglese (regola dell'universalità: tocca un sistema sulle fonti).

## Decisioni per l'utente
1. Opzione B (consigliata) o C?
2. Il punto 3 (📚 nel wizard del piano, scelta multipla di PDF) resta un secondo modo nello stesso modulo o si toglie?
3. Una volta chiuso U-052, U-035 (sorgente unica delle materie) va subito dopo?

## Fonti
- Zotero, «What happened to the classic citation dialog?» — https://www.zotero.org/support/kb/classic_citation_dialog
- Forum Zotero, pagine e etichette — https://forums.zotero.org/discussion/129051/incorrect-page-navigation-when-pdf-contains-non-numeric-or-empty-page-labels ; https://forums.zotero.org/discussion/128936/zotero-8s-pdf-reader-incorrectly-renders-custom-page-numbers-in-multi-section-document
- NotebookLM, «Create a notebook» — https://support.google.com/notebooklm/answer/16206563 ; richiesta utenti — https://notebooklm-tools.userjot.com/board/p/feature-request-move-sources-between-notebooks-in-notebooklm
- Liu, Gori, Blanch, Rioul, Guiard, CHI 2020 (Hick-Hyman in HCI) — https://core.ac.uk/download/362232415.pdf
- Hick's law — https://en.wikipedia.org/wiki/Hick%27s_law
