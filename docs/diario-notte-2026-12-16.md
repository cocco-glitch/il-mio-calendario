# Diario di bordo — notte e mattino del 16/12/2026 (assetto overnight)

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
- **CI:** run 49722779877 su `0c1500f`: 6 job verdi su 7. Rosso solo `cricchetto_attese` (E2E 3/4): 2 attese a tempo in `lezione_piano.py`, corrette in `326591c` insieme a quelle del test nuovo. Run di controllo 49726050150 su `326591c`: esito nella sezione «CI» qui sotto.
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

## Prepara la giornata — fatto
Scheda: `docs/scouting/2026-12-16-genera-giornata.md`, con app, ricerca, opzioni, direzione unslop in 5 righe e decisioni N1–N6.
- **Ingresso:**
  - pulsante «🃏 Prepara la giornata» nella riga del piano AI in Studio, sopra «Prepara i quiz dell'esame», che resta;
  - tieni premuto (`lungo()`): «Oggi», «Domani», «Tutto il piano (solo quiz)»;
  - tutorial `giornata` e `giornatascelta` in ELENCO.
- **Schermata unica, come Gizmo** (`07-giornata.ts`, chunk nuovo `giornata.js` da 2.288 B, tetto 3 KB):
  - giornate del calendario come righe, con casella a tre stati (`indeterminate`), freccia che apre gli argomenti, «Oggi»/«Domani» a parole, giornate passate piegate;
  - selezione libera: una giornata intera, singoli argomenti, una giornata e metà di un'altra. Il tocco sulla casella mista sceglie tutta la giornata;
  - preselezione: la prima giornata da oggi con argomenti ancora da preparare;
  - barra fissa in fondo: «Flashcard» (acceso di base), quantità (poche, normale, tante), riepilogo («4 argomenti · circa 60 domande e le flashcard · 1 già pronti») e un solo «Genera».
- **Caricatore:** `CodaQuizUI.apri({ pianoId, unita, carte, intensita })`, solo l'HUD collaudato (anello, fasi, elenco degli argomenti, pulsanti):
  - le fasi diventano Leggo il libro, Scrivo, Controllo, **Flashcard**, Pronti;
  - tolti scelta del piano e del libro, elenco delle unità, materia, step, quantità, testo e PDF, «Genera nella coda», guida e «Avanzate». La guida delle chiavi compare solo senza chiave;
  - gli argomenti scelti senza quiz partono da soli; quelli già in coda riprendono;
  - la riga di stato si vede solo prima dell'avvio o se la generazione si interrompe;
  - a fine corsa compare «Pronti: N domande e M flashcard su K argomenti».
- **Flashcard, 0 token, solo dal libro.**
  - Le domande pronte, già controllate dal revisore sulle pagine, diventano carte: `FineQuiz.daPronte` (domanda → giusta + spiegazione ≤ 300, la stessa forma della carta d'errore) e `CodaQuizQualita.innestaUnita`.
  - Un mazzo per argomento sotto il mazzo del piano, con id fissi: rigenerare non duplica e i ripassi restano.
  - Restano fuori le domande che senza opzioni non stanno in piedi. La regola guarda solo la forma della domanda, IT ed EN: «quale delle seguenti / which of the following», «quale affermazione… / which statement…», «tranne / except», le negative «quale… non», la giusta «tutte / nessuna delle precedenti».
- **Difetto trovato dal test e corretto:** la specifica della coda (`CodaQuizRunner.specifica`) scartava i campi nuovi, quindi «carte» si perdeva prima di arrivare all'innesto.
- **Test:** `test/genera_giornata.py`, 38 controlli. Era rosso prima del codice (pulsante assente). Ora verde, 2 volte di fila. Copre fisiologia IT ed economia EN per la regola delle carte.
- **Verifiche:**
  - suite mirata 28/28 + 8/8 + 2/2 in locale, suite Node 184/184, `tsc` pulito;
  - `cricchetto_attese` era rosso in CI per i miei test (17 attese a tempo): sostituite con condizioni, ora 566/566.
- **Chromium 360 px, percorso provato:** Studio › Piano → «Prepara la giornata» (una riga) → tieni premuto (3 voci) → tocco → schermata (9 giornate, la prima scelta) → seconda giornata a metà (casella mista) → Genera → caricatore → Pronti (8 domande, 4 flashcard, 4 argomenti) → mazzi nel piano.
  - Foto: `test/artifacts/gg_piano.png`, `gg_scelta.png`, `gg_caricatore.png`.
  - Servizi simulati: IA.chiedi = mockCervello (150 ms), Drive.scaricaBlob, CodaQuizRunner.creaPianoDaFileConId (lavori da testo, 2 domande per argomento).
- **Peso** (gzip B, dist): app.js 306.757/307.200; strumenti-quiz.js 104.294/106.496; motore-studio.js 31.071/31.744; aiuti.js 6.984/7.168; giornata.js 2.288/3.072.

### Tabella di allineamento di «Prepara la giornata» (da confermare intervento per intervento)
| Strumento | Collegamento | Flusso | Interfaccia | Nota |
|---|---|---|---|---|
| «Prepara i quiz dell'esame» (`07-pianiai.ts`, sotto il pulsante nuovo) | ✅ | ✅ | 🟡 | Due pulsanti principali uno sopra l'altro → **G-1**: toglierlo dalla vista (resta in «Tutto il piano» del tocco prolungato); vanno aggiornati 3 test che lo cercano |
| Scheda del libro in Biblioteca, «Prepara i quiz dell'esame» (`07-bibliotecapagina.ts:133`) | ✅ | 🟡 | 🟡 | **G-2**: aprire «Prepara la giornata» sul piano del libro |
| Crea › quiz da un piano (`07-crea.ts` → foglio «Genera quiz in app» con tutto il blocco) | 🟡 | 🟡 | ❌ | **G-3**: dal piano passare per la schermata nuova; il foglio vecchio resta per libro, testo e PDF |
| Flashcard (Ripassa) e voci «🃏 Dip / Offloading» del piano | ✅ | 🟡 | ✅ | I mazzi del piano ci sono, ma la voce Dip non apre il mazzo degli argomenti del giorno → **G-4** |
| Carte d'errore di Fine quiz (`07-finequizui.ts:17`) | 🟡 | ✅ | ✅ | La stessa domanda può avere la carta nel mazzo del piano e in quello degli errori → **G-5**: `esiste()` guarda anche i mazzi `mz-pg-` |
| Quiz della voce del piano (`QuizPiano`) | ✅ | ✅ | ✅ | Usa i quiz `qc-coda-` dell'argomento |
| Lezione con Wind | — | — | — | Non si genera in batch (N4): resta nella voce L1 |
| Wind | ✅ | ✅ | ✅ | Riga in NOVITA |

Ordine proposto: G-5 (~20 min, evita doppioni), G-1 (~20 min), G-3 (~40 min), G-2 (~15 min), G-4 (~40 min). Non li ho applicati: cambiano comportamenti visibili e vanno confermati.

## Mascotte aggiornata — fatto
- **Come funziona già:** Wind conosce l'app dalla guida `Aiuti.guida()`, cioè le voci di ELENCO, che entra nel suo prompt di sistema (`07-mascotte.ts:60`). Una funzione con la sua voce in ELENCO è nota a Wind da sola.
- **Aggiunto:**
  - **elenco `NOVITA`** in `07-aiuti.ts`, con data, testo e id delle voci, dalla più nuova. Entra nella guida di Wind («NOVITÀ… usale se chiede cosa c'è di nuovo»). Senza chiave, Wind risponde a «cosa c'è di nuovo?» con `Aiuti.novita()`;
  - **automazione:** cricchetto `test/mascotte_novita.py` (statico, 0 s, in `tutti.sh` e CI). Fallisce se una voce nuova di ELENCO non ha la sua riga in NOVITA, se una riga nomina voci inesistenti o se l'ordine è sbagliato. La base sono le 62 voci al 16/12;
  - **regola ⭐ «mascotte aggiornata»** in `AGENTS.md`, il documento procedurale del repo: a ogni intervento visibile si aggiornano la voce di ELENCO e una riga di NOVITA;
  - `test/mascotte.py` controlla la risposta senza chiave.
- **Righe di oggi:** «Prepara la giornata» e «Lezione con Wind nel piano».

## CI
- `49722779877` su `0c1500f` (R4): rossa solo per `cricchetto_attese` (attese a tempo nei miei test) → corretta.
- `49726050150` su `326591c`: rossa solo per `progressi_redesign` (E2E 1/4).
  - In locale è verde 5 volte su 5. In CI leggeva il testo prima che lo stile fosse applicato («0giorni di fila»).
  - Il test ora aspetta l'impaginazione delle tessere (`9907afa`): stessa verifica, niente allentato.
- **`49727546954` su `9907afa` (testa del ramo, tutto il lavoro della notte): VERDE**, 7 job su 7 (Tipi, suite Node e cricchetti; corpus; WebKit; E2E 1–4). «Pubblica» saltato perché il ramo non è main.

## Commit della notte (ramo `claude/new-session-gh5h1z`, main invariato a `4194577`)
`755dfdf` scouting R4 · `3e24a41` R4 · `0c1500f` R4 suite-node · `a11c650` diario R4 · `c14cab7` Prepara la giornata · `326591c` attese su condizioni · `dc10231` mascotte aggiornata · diario · `9907afa` progressi_redesign robusto.

## Bloccati / da fare al mattino
- Copie su Drive di CONSTRAINTS (R04) e dell'handoff: non aggiornate per tua istruzione. CONSTRAINTS è cambiato nel repo (riga del tetto di `editor-scheda.js`).
- Copia su Drive di `AGENTS.md` (regola nuova «mascotte aggiornata») e di R03 CLAUDE.md, se vuoi la regola anche lì: da fare con `../regole-drive.py` dopo il tuo ok.
- CONSTRAINTS su Drive: righe dei tetti nuovi di `editor-scheda.js` (2 KB) e `giornata.js` (3 KB).
- Allineamento: R4-1, R4-2, G-1…G-5 da confermare uno per uno.

## Mattino — dopo il tuo «sì» (assetto overnight spento)
- **Approvati:** innesto del diario nell'handoff, copie su Drive delle regole, G-1 e G-5. Ancora da confermare: G-2, G-3, G-4, R4-1, R4-2.
- **G-1 (`b21d8cd`):** nel piano resta un solo pulsante principale, «Prepara la giornata». «Prepara i quiz dell'esame» esce dalla vista ed è in «Tutto il piano» del tocco prolungato. Aggiornati il tutorial `pianoaltro` e una riga NOVITA (2026-12-16); i test `prepara_esame`, `v057_bp6` e `genera_giornata` cercano il pulsante nuovo e verificano che il vecchio sia assente (stesse verifiche, non allentate).
- **G-5 (`b21d8cd`):** a fine quiz non nasce la carta d'errore se la stessa domanda è già il fronte di una flashcard del piano (mazzi `mz-pg-`). Le illusioni di padronanza (giusta ma con poca sicurezza) hanno sempre la loro carta. Controllo nuovo in `genera_giornata`: `[True, False, False, True]` = fronte del piano / domanda nuova / illusione / errore già presente.
- **Verifiche:** `tsc` pulito; suite Node 184/184; suite mirata 18/18 (genera_giornata, prepara_esame, v057_bp6, ondata0_quiz, avanzamento_esame, hud_mancanti, finequiz, finequiz_redesign, carte_auto, aiuti, u071, mascotte, mascotte_novita, piano_redesign, studio_redesign, prestazioni, a11y, inventario); cricchetto attese 566/566.
- **Chromium 360 px:** Studio › Piano → un solo pulsante «Prepara la giornata», sotto subito il cruscotto «Giorno 1 di 40». Foto `test/artifacts/gg_piano.png`. Servizi simulati come la notte.
- **Pesi (gzip B):** app.js 306.697/307.200; motore-studio.js 31.131/31.744; aiuti.js 7.057/7.168 (111 B liberi: la prossima riga NOVITA lunga può sforare, valutare di spostare le righe vecchie).

## Mattino, secondo giro — G-2, G-3, G-4, R4-1 e R03 («applicali tutti e copia la regola»)
- **G-2:** la scheda del libro in Biblioteca mostra lo stesso tasto «Prepara la giornata» del piano in Studio: tocco = scelta di giornate e argomenti; tieni premuto = Oggi, Domani, Tutto il piano. C'è un solo tasto, `tastoGiornata(id)` in `07-sezionispiegazione.ts`, usato da `07-pianiai.ts` e da `07-bibliotecapagina.ts:133`; il tutorial `giornata` vale anche in Biblioteca.
- **G-3:** Crea › Quiz › il piano apre «Prepara la giornata» (`07-crea.ts`), con sottotitolo «Scegli giornate o argomenti, con le flashcard». Crea › Quiz da libro, testo o PDF resta con il foglio di sempre.
- **G-4:** il tocco sulle voci «🃏 Dip» e «🃏 Offloading» del piano (in Oggi e in Studio › Piano) apre le flashcard degli argomenti di quel giorno, prese dai mazzi di «Prepara la giornata». Se non ce ne sono, apre quelle di tutto il piano; se non ce n'è nessuna, un avviso dice di crearle con «Prepara la giornata». Il ripasso è «a richiesta», quindi include anche le carte non ancora scadute. L'id del mazzo si calcola in un solo punto, `mazzoPiano()` in `07-carte.ts`, usato anche da `CodaQuizQualita.mazzoUnita`.
- **R4-1:** una lezione aperta dal lettore o da Wind, senza voce, conta per la voce L1 dello stesso libro con più pagine in comune. Le pagine del PDF vengono convertite in numeri del libro come in `Lezione.dalPiano`. Il giorno lo decide la regola esistente: conta la voce L1 della stessa unità in calendario quel giorno. Una lezione su pagine fuori dal piano non conta per nessuna voce. Il calcolo è in `Uso.perVoce` (`07-uso.ts`).
- **R4-2** resta da fare con R6: per mettere la lezione tra i metodi di «Studia ora» (`07-motorestudio.ts:35`) serve la sua durata e resa misurate, che arriveranno dal registro d'uso. Aggiungerla adesso significherebbe inventarne il peso.
- **R03 su Drive:** sezione «⭐ Regola della mascotte aggiornata», con in più: la data della riga NOVITA è quella vera del giorno (orologio del sistema o di Drive), non quella stimata. La copia vecchia è in `_archivio`, «(fino al 16-12 08.30)».
- **Test rossi prima (codice vecchio, nuovi test):**
  - `lezione_piano`: R4-1 `[0, 0]` minuti, 2 controlli falliti;
  - `genera_giornata`: `mazzoPiano is not defined`;
  - `ondata0_quiz`: il pulsante del libro era ancora «Prepara i quiz dell'esame».
- **Peso (gzip B):**

  | File | Prima | Dopo | Tetto |
  |---|---|---|---|
  | `uso.js` | 3.896 | 4.084 | 4.096 |
  | `app.js` | 306.697 | 306.981 | 307.200 |
  | `aiuti.js` | 7.057 | 7.128 | 7.168 |
  | `giornata.js` | — | 2.294 | 3.072 |

  Nessun tetto alzato. Per `uso.js` ho riscritto il calcolo in forma compatta: da 4.179 a 4.084 B.

### Tabella di allineamento dopo questo giro
| Strumento | Collegamento | Flusso | Interfaccia | Nota |
|---|---|---|---|---|
| Piano AI in Studio (`07-pianiai.ts:131`) | ✅ | ✅ | ✅ | Un solo tasto, condiviso |
| Scheda del libro (`07-bibliotecapagina.ts:133`) | ✅ | ✅ | ✅ | G-2 |
| Crea › Quiz › piano (`07-crea.ts:49`) | ✅ | ✅ | ✅ | G-3 |
| Voci Dip/Offloading (`07-studio.ts:558`) | ✅ | ✅ | 🟡 | G-4. La riga non dice ancora «tocca per le flashcard»: il sottotitolo è quello del pianificatore |
| Lezione dal lettore e da Wind (`07-uso.ts:117`) | ✅ | 🟡 | ✅ | R4-1: i minuti contano. Il foglio «Fine sessione» compare solo per la lezione aperta dal piano |
| «Studia ora» (`07-motorestudio.ts:35`) | ❌ | ❌ | — | R4-2, con R6 |
- **Chromium 360 px, percorsi provati:**
  - Biblioteca › Biologia di prova › Panoramica: riquadro «Studio» con «Prepara la giornata» → tocco → giornate del piano del libro (`test/artifacts/g2_libro.png`);
  - Crea › Quiz › «Piano esame» («Scegli giornate o argomenti, con le flashcard») → scelta delle giornate;
  - Studio › Piano › «🃏 Dip post-prandiale» → «Argomenti del giorno», 1/3 carte (`test/artifacts/g4_dip.png`).
  - Servizi simulati: mockCervello, Drive.scaricaBlob, CodaQuizRunner.creaPianoDaFileConId; il registro d'uso per R4-1 è scritto a mano nel test.
- **Suite mirata:** 25/27 verdi al primo giro.
  - `suite-node`: un controllo statico cercava ancora la vecchia chiamata di Crea › piano. Ora cerca `conGiornata`, con la stessa verifica.
  - `prestazioni` («Oggi» 132–176 ms su un limite di 130): fallisce allo stesso modo anche con il codice di prima (155 ms, più altri due limiti), quindi è la macchina virtuale. Decide la CI.
