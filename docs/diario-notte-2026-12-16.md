# Diario di bordo — notte 16→17/12/2026 (assetto overnight)

Da innestare nell'handoff come voce 132 (e seguenti) al ritorno dell'utente. Su Drive non ho scritto nulla: handoff, R03, R04 e le altre regole su Drive sono invariati.

## Mandato dell'utente
- R4 da D1 a D4 senza chiedere: scelte tutte (a), come consigliato nella scheda `docs/scouting/2026-12-16-lezione-nel-piano.md`.
- Poi l'ultimo ritocco:
  - un pulsante nell'area di studio che genera insieme quiz e materiale di una giornata di studio;
  - selezione libera, per giornata intera (cluster) o per singolo argomento;
  - interfaccia stile Gizmo con il nostro caricatore a passi e senza il blocco sotto;
  - automazione nei documenti procedurali perché la mascotte sia aggiornata sui cambiamenti dell'app.
- Niente domande, niente modifiche a Drive o altrove. Si tiene questo diario in locale, da innestare insieme al ritorno.

## Decisioni prese di notte (da rivedere al mattino)
1. **Commit anche sul ramo remoto, non solo locali.** Il container cloud si azzera quando resta inattivo: commit solo locali andrebbero persi prima del tuo ritorno, e la CI sul ramo fa parte del «fatto». Ho fatto push solo sul ramo di sviluppo `claude/new-session-gh5h1z`; niente merge su main, niente pubblicazione.
2. **D1–D4 = (a):**
   - la lezione si aggiunge al libro, dentro la voce L1;
   - compare solo sulle voci L1;
   - gli esiti restano nella lezione, senza padronanza;
   - il tempo di L1 non cambia e lo corregge il ritmo misurato.
3. **Chunk nuovo `editor-scheda.js` (tetto 2 KB).** `app.js` aveva 30 B liberi e l'ingresso della lezione ne costava 74. Ho spostato l'editor della scheda di un corso proprio (`editorSchedaPropria`, «+ Aggiungi scheda» e «Modifica scheda») in un chunk nuovo: stesso codice, caricato al primo tocco. `app.js` passa da 307.170 a 306.601 B (599 B liberi). È un vincolo nuovo in `prestazioni.py` e CONSTRAINTS; nessun tetto alzato. Avevo provato prima `piano-classico.js`: sforava il suo tetto (3.206/3.072 B).
4. **Calcolo dei minuti della lezione per voce in `uso.js` (`Uso.perVoce`), non in `piano-adatta.js`.** `piano-adatta.js` sarebbe arrivato a 5.367/5.120 B. Il registro d'uso è già «l'unica porta» per R6: il calcolo sta lì e AdattaPiano lo chiama.

## R4 — fatto
- **B1, ingresso.**
  - Nel ⋯ e nel tocco prolungato della voce L1 di un piano intelligente con pagine compare «Lezione con Wind», con sotto «dopo aver letto pp. A–B» (`08-lungo.ts`). Le voci del menu passano da 4 a 5.
  - Condizioni: voce L1, non ripasso, `sorgenteRef` con pagine, AI disponibile (`IA.unaChiave`, come in Studia).
  - `Lezione.dalPiano(p, v)` (`07-lezione.ts`) apre la lezione:
    - libro = quello della Biblioteca che contiene il PDF dell'unità;
    - pagine del PDF → numeri del libro con `segmentoDa` (libri divisi in parti);
    - titolo = titolo dell'unità.
  - Il record `lezione` ha il campo nuovo `piano` (chiave della voce); `voce` (la scheda) resta vuota. Lo schema è retrocompatibile: `pulisci` conserva i campi.
  - PDF non nella Biblioteca → lo dice a parole.
  - `lezioneSuConcetto` è diventato `conLezione(f)`, un solo caricatore per i due ingressi da app.js.
- **B2, fine.**
  - Chiusa la lezione aperta dal piano, compare lo stesso foglio «Fine sessione» del timer (`AdattaPiano.dopoTimer(k, minuti, true)`, un solo meccanismo). I minuti sono quelli attivi di oggi presi dal registro d'uso; il foglio compare solo da 1 min in su.
  - «✓ Finita» segna la voce. I minuti corretti a mano diventano una sessione, che in quel giorno vale come il timer.
  - Senza scheda non compare più l'avviso «la padronanza si aggiorna solo dalle lezioni aperte da una scheda» quando la lezione viene dal piano: segue il foglio.
- **B3, intervento A di R6a.**
  - `minutiPerVoce` = timer + `Uso.perVoce(timer)`.
  - La lezione va alla parte di L1 della stessa unità in calendario quel giorno, se no alla voce da cui è stata aperta.
  - Nello stesso giorno, se la voce ha una sessione del timer, vale il timer: niente doppio conteggio.
  - Lettore e penna non contano: non sanno la voce.
  - `ricalcola` e `dopoTimer` caricano `uso.js` prima di calcolare. Nuovo `AdattaPiano.minuti()`.
- **B4, guardia.** Il quiz della voce prende le pagine del PDF dell'unità (`QuizPiano.automatica`). Un controllo fisso verifica che i moduli che scrivono e scelgono le domande non leggano mai i record `lezione`:
  - quiz-piano, quiz-cervello, quiz-cantiere, quiz-fatti, quiz-configura, quiz-perche;
  - crea, esercizi.
- **Tutorial:** voce `pianoazioni` di ELENCO aggiornata, non doppia («nelle voci di comprensione del piano anche la lezione con Wind, dopo la lettura»).
- **Test:** `test/lezione_piano.py`, 25 controlli; fisiologia IT e economia EN, con il libro EN diviso in due parti. Era rosso prima del codice: `Lezione.dalPiano is not a function`, nessuna voce «Lezione con Wind» nel menu. Ora è tutto verde in locale.
- **Peso:**

  | File | Prima | Dopo | Tetto |
  |---|---|---|---|
  | `app.js` | 307.170 | 306.601 | 307.200 |
  | `lezione.js` | 11.863 | 12.262 | 12.288 (restano solo 26 B liberi) |
  | `piano-adatta.js` | 4.852 | 5.117 | 5.120 |
  | `uso.js` | 3.543 | 3.896 | 4.096 |
  | `editor-scheda.js` | — | 1.325 | 2.048 |
  | `aiuti.js` | — | 6.586 | 7.168 |

## Verifiche di R4
- **Suite mirata locale, 23 voci:** 22 verdi al primo giro; rossa `suite-node`.
  - Causa: `07-padronanzaui.ts`, che sta nel motore di studio, nominava `Lezione`, e il motore non deve nominare la creazione.
  - Rimedio: `conLezione('perConcetto', …)` per nome (`0c1500f`).
  - Dopo: suite-node 184/184 e mirata di nuovo verde.
- **Voci della suite mirata:**
  - suite-node, versatile, quiz_piano, aiuti, v052, v057, inventario, metriche_css, a11y, prestazioni;
  - u209, u071, u148, u054, piano_ricalcola_avvio, agenda_voci, piano_redesign, u056, u073;
  - lezione, lezione_ingressi, lezione_piano, uso_registro.
- **Chromium 360 px (dSF 1), percorso provato:** Studio › Piano › ⋯ della voce «L1 Comprensione · Potenziale di membrana» → «Lezione con Wind» → la lezione si apre (Guyton pp. 1–3) → Esc → «Fine sessione» con 25 min dal registro d'uso → corretto a 30 → «✓ Finita» → voce fatta.
  - Foto: `test/artifacts/r4_menu_voce.png`, `test/artifacts/r4_fine_sessione.png` (fuori dal repo, `.gitignore`).
  - Servizi simulati: `sample` del visore (Claude finto), Drive (cerca, scaricaTesto, api), PdfCache (il PDF non arriva), registro d'uso con 1.500 s scritti a mano. Nessuna AI vera.
- **CI:** run 49722779877 su `0c1500f` (esito più sotto).
- **Da notare:** la voce L1 di 3 pagine prevede 36 min (40% di 90). Lettura più lezione Medio possono superarli: lo correggerà il ritmo misurato (D4a).

## Tabella di allineamento di R4 (da confermare intervento per intervento)
| Strumento | Collegamento | Flusso | Interfaccia | Nota |
|---|---|---|---|---|
| Studia (`07-fontistudioui.ts:236`) | 🟡 | ✅ | ✅ | La lezione da scheda aggiorna la padronanza, quella dal piano no (D3a). Incoerenza voluta: decidi tu se uniformare (D3a ovunque) |
| Lettore «Lezione con Wind · pp.» (`07-lettore.ts:131`) e Wind (`07-mascotte.ts:98`) | 🟡 | ✅ | ✅ | Se le pagine sono le stesse dell'unità è lo stesso record (stesso id) e i minuti contano; su pagine diverse no → **R4-1** (proposta: legare alla voce L1 aperta oggi con le stesse pagine del PDF) |
| Timer e «Fine sessione» (`07-adattapiano.ts`) | ✅ | ✅ | ✅ | Un solo foglio |
| Quiz del piano (`07-quizpiano.ts:42`) | ✅ | ✅ | ✅ | Guardia nel test |
| `MotoreStudio.fattori` (`07-motorestudio.ts:35`) e «Studia ora» | ❌ | ❌ | — | La lezione non è un metodo di Studia ora → **R4-2** (con R6: serve il dato di durata vero) |
| Statistiche (`07-extra.ts:180`) | 🟡 | — | 🟡 | Minuti solo dal timer → con R6 |
| MemoriaIA (livello per materia) | ✅ | ✅ | — | La lezione dal piano usa il livello preferito della materia |
| Wind (conoscenza delle funzioni) | ❌ | — | — | Wind non sa che la lezione è nel piano → vedi automazione mascotte, più sotto |

Interventi proposti, in ordine: R4-1 (~30 min), R4-2 (con R6). Non li ho applicati: non sono urgenti e cambiano il comportamento.

## Bloccati / da fare al mattino
- Copie su Drive di CONSTRAINTS (R04) e dell'handoff: non aggiornate per tua istruzione. CONSTRAINTS è cambiato nel repo (riga del tetto di `editor-scheda.js`).
