# 156 — Piano sempre generabile e più materie insieme (17/12/2026)

## Richiesta dell'utente
1. Se il piano non è fattibile deve poter essere creato comunque: prima una valutazione in più (oltre ai rimedi di oggi) che taglia ripassi e strumenti diversi da lezione e quiz; il minimo garantito è **lezione + quiz**.
2. Selezionare **più materie insieme**: un piano per materia, una casella «programma» per ogni materia selezionata.
3. Tutto deve restare generabile anche su più materie.
4. (Messaggio successivo) Protocollo che includa entrambe le uscite estreme: prima solo le unità più importanti, poi compressione sotto il tempo minimo; prima ancora valutare se basta la finestra intera del profilo (es. 8–23 = 15 h al giorno).

## Già nel progetto (mappa del codice, 17/12)
- Fattibilità: `calcolaFattibilita` (`src/07-pianificatore.ts:310-338`), `rapporto = necessarie/disponibili`: ≤ 0,90 ottimale, ≤ 1,15 serrato, oltre critico (anche esame entro domani o nella finestra finale).
- Oggi se critico **nessun piano**: `creaPiano` r.826 e r.832 `return { piano: null, … }`; il wizard (`07-pianocrea.ts` `mostraRimedi` r.100-114) mostra «⛔ Piano critico» e 5 rimedi (sopravvivenza = solo L1 + ripassi, sera, più minuti, sposta data, finale breve), poi l'utente ripreme «Crea».
- `oreNecessarie` (r.251-260) conta sempre `minRipasso × 4` per unità: i ripassi non si possono togliere.
- Piano parziale esiste già (`compilaTimelineNeuro`, r.578-588: nota «Piano parziale. Attività fuori calendario …»), raggiunto solo quando la stima non è critica.
- Strumenti per livello (`MenuLungo.voce`, `src/08-lungo.ts:106-128`): L1 lezione/prova a freddo; L2 mappa + flashcard; L3/L4 quiz; ripasso = flashcard; quiz in tutte. Voci speciali `~DIP~` (flashcard + Cornell), `~OFF~` (micro-quiz, flashcard, Cornell), `~FIN~`.
- Una sola materia (`campoMateria`, `src/07-extra.ts:290`) e una sola casella programma (`07-pianocrea.ts:53`, `v.programma`, abbinamento senza AI `ProgrammaPiano.abbinaProgramma`). Selettore a chip riusabile: `editorEsame` (`07-extra.ts:246-251`).
- Più piani AI: il secondo vede gli orari occupati dal primo (`altriAI`, `07-pianiai.ts:34-44`), ma `maxOreGiorno` non è condiviso. Id piano `'ai-' + Date.now().toString(36)`: in un ciclo servono `pid` distinti e salvataggio in sequenza.
- Pesi: `piano-crea.js` 6.093/6.144 B (51 B liberi), `piano-adatta.js` 5.117/5.120 B (3 B liberi), `app.js` ~271/300 KB.

## Cosa dice la ricerca (conoscenze di Claude, studi noti; nessuno scouting web per questo intervento)
- Spaziatura e recupero attivo sono le due tecniche ad «alta utilità» — Dunlosky et al. 2013 [A]; effetto della spaziatura — Cepeda et al. 2006 [A]; effetto del test — Adesope et al. 2017 [A]. ⇒ i ripassi si tolgono per ultimi e a gradi (4 → 1 → 0).
- Mappe, appunti, riletture: utilità moderata o bassa (Dunlosky 2013 [A]); il quiz copre già il recupero.
- Pratica concentrata sostenibile ~4 h/giorno (Ericsson et al. 1993 [B]); il sonno ridotto peggiora il consolidamento [A, letteratura sul sonno e la memoria]. ⇒ la finestra intera del profilo si usa, ma con avviso esplicito.

## Decisioni dell'utente (17/12/2026)
1. **Ordine dei gradini: prima taglia, poi allunga.**
   - G1 tutto nelle ore indicate (oggi);
   - G2 via mappe, flashcard extra, appunti, Cornell (`~DIP~`, `~OFF~` diventano quiz/lezione; L2 tolto): restano lezione e quiz;
   - G3 finestra intera del profilo (es. 8–23 = 15 h), con avviso;
   - G4 ripassi da 4 a 1 per unità;
   - G5 ripassi a 0;
   - G6 solo le unità più importanti (priorità del programma/indice, poi densità) con l'elenco di quelle fuori;
   - G7 compressione: le importanti restano al tempo minimo per capirle, si comprimono prima le altre; il piano dice quali sono sotto il minimo.
   L'ultimo gradino crea sempre un piano: il piano è sempre generabile.
2. **Chi decide: mostra la scala e sceglie l'utente.** Al posto di «⛔ Piano critico, nessun piano» il wizard elenca i gradini con ore necessarie, ore usate e cosa toglie ciascuno; un tocco crea il piano su quel gradino. I 5 rimedi di oggi restano offerti (allungano il tempo senza tagliare).
3. **Più materie: stessa data per tutte.** Selettore a chip delle materie; per ogni materia selezionata un blocco con libro (Biblioteca filtrata per materia) e casella programma (1 materia = 1 casella, 3 materie = 3 caselle). Una data d'esame unica, ore al giorno come totale unico diviso tra le materie; la scala dei gradini si applica a tutte insieme finché tutte ci stanno. Un piano per materia, creati in sequenza con `pid` distinti.
4. **Compressione: prima le importanti, poi le altre** (vedi G7).

## Piano a blocchi (da fare nella sessione nuova, test rossi prima, IT+EN, due materie diverse)
1. **Motore (`07-pianificatore.ts`, app.js):** `VincoliPianoAI.taglio?: { strumenti?: boolean; ripassi?: 0|1|4; finestraIntera?: boolean; soloImportanti?: boolean; comprimi?: boolean }`; `oreNecessarie` e `compilaTimelineNeuro` lo rispettano; `scala(v, unita, ctx)` restituisce per ogni gradino `{ g, ore, disponibili, stato, tolto }` e il primo che ci sta. `creaPiano` non restituisce più `piano: null` quando è richiesto un gradino. Test Node in `07-SUITE…mjs` (aggiornare `testFattibilitaCritica` r.479: oggi attende `piano === null`).
2. **Strumenti tolti (G2):** con `taglio.strumenti` niente L2, `~DIP~`/`~OFF~` come quiz/lezione, e `MenuLungo.voce` del piano non offre mappa, flashcard, appunti (regola dell'allineamento: le voci restano raggiungibili da fuori del piano).
3. **Wizard:** scala dei gradini al posto del vicolo cieco (`mostraRimedi`), probabilmente in un chunk nuovo (`piano-crea.js` ha 51 B liberi): un tetto nuovo o alzato va chiesto all'utente.
4. **Più materie:** chip delle materie, blocchi per materia (libro + programma), data unica, ore condivise; creazione in sequenza; scala calcolata sull'insieme.
5. **Aiuti e mascotte:** voce ELENCO per la scala dei gradini e per le più materie, riga NOVITA; regola dei menu a tendina se il wizard supera 7 impostazioni visibili.
6. **Allineamento:** Ricalcola (`07-adattapiano.ts:61`, oggi «⛔ Da oggi il piano è critico») deve offrire la stessa scala; tabella ✅/🟡/❌ all'utente prima del commit.
7. Chromium 360 px (wizard con 1 e 3 materie, scala aperta), suite, CI.

## Test previsti
- Node: scala su un caso critico IT (biologia) ed EN (economia): ogni gradino riduce le ore; G7 crea sempre un piano; G4/G5 riducono i ripassi; G2 non contiene voci L2 né `~DIP~` flashcard.
- E2E: wizard con 2 materie (2 caselle programma), stessa data, ore condivise: 2 piani creati, somma dei minuti giornalieri ≤ ore indicate (o finestra intera se scelto G3); scala mostrata quando critico, tocco → piano creato; nessun «Piano critico» senza uscita.
- Aggiornare i test che oggi attendono «Piano critico|Piano non creato» (`k08_wizard_materia`, `u186_sera`, `intensita_personalizzata`, `piano_indice_biblioteca`).

## Redesign della scelta dei piani (unslop, dentro la 156) — audit e direzione CONFERMATA dall'utente (17/12/2026)
Foto «prima» a 360 px rifatte con lo script della sessione (2 piani AI + piano del sito): Studio › Piano, foglio «＋ Crea piano», wizard. Modo: rifinitura (polish) sulla direzione già confermata il 13/12 (`docs/REDESIGN-AUDIT-UNSLOP.md:67`).

**Audit (16 segni)**
- Studio › Piano: (1) selettore «Piano di studio 11/11 → 03/12» su due righe, altezza diversa da «Gestisci»; (2) due file di controlli a pillola impilate prima del contenuto; (3) «In ritardo di 35 step · Quali» e la riga «35 step non fatti» dicono la stessa cosa (doppione).
- «＋ Crea piano» (`src/07-generatore.ts:161`): (4) emoji come icone 📅 📖 🗂; (5) tre pulsanti pieni dello stesso peso; (6) paragrafo centrato in un riquadro che ripete le tre opzioni; (7) titolo e «Annulla» in riquadri beige.
- Wizard (`src/su-richiesta/07-pianocrea.ts`): (8) «✦ Crea Piano Intelligente» (scintilla AI, Iniziali Maiuscole); (9) si parte dall'indice del libro invece che da materia e data; (10) data in formato americano 12/29/2026; (11) giorni su due righe; (12) «Compila ora» va a capo; (13) 8 impostazioni visibili (regola ⭐ tendina oltre 7); (14) nota sotto «Avanzate» che spiega il codice invece di dire cosa succede all'utente; (15) testo piccolo e sottile nelle note; (16) il wizard si ridisegna una volta sola, con le funzioni della 156.

**Direzione (5 righe)**
1. Prodotto: il calendario di studio di chi prepara gli esami di Medicina: dice cosa studiare, lo verifica e lo rimette in calendario.
2. Carattere: preciso, paziente, un po' caldo.
3. Mondo: la scrivania d'esame; neutri grigi appena caldi, accento petrolio #0f6e78 solo sull'azione principale.
4. Momenti: nel wizard la barra di fattibilità della scala dei gradini (ore necessarie contro disponibili per gradino, disegnata con cura); in Studio la barra del piano che c'è già. Il resto sobrio: le tre scelte di «Crea piano» diventano righe con icona `icona()`, titolo e una riga di spiegazione, accento solo sulla consigliata.
5. Firma: la linguetta «pp. 1–420» sul libro di ogni materia nel wizard, cifre tabellari e zero barrato.

**Da fare nella 156:** 9 passate unslop su queste 3 schermate (spazi, colore, icone, testi, caratteri, impaginazione, dettagli, immagini, movimento) con i token di `public/style.css` e i cricchetti di `test/metriche_css.py`; wizard: materie a chip → per materia libro (linguetta pagine) + programma → data unica in formato italiano → ore → giorni su una riga (7 interruttori) → tendina «Avanzate» con il resto; selettore in Studio su una riga con titolo + date in secondo piano; doppione del ritardo tolto; checklist con le foto «dopo» a 360 px.

## Programma da file e bozza del wizard — decisioni dell'utente (17/12/2026, ~21:55 UTC)
**Problema segnalato:** il programma si inserisce solo come testo incollato; sull'iPad, per copiarlo da più documenti bisogna cambiare schermata o app, e iOS può ricaricare la PWA facendo sparire il wizard.
1. **Programma da file, per ogni materia:** accanto alla casella del programma, «Aggiungi file» con scelta di **più file insieme** (`<input type=file multiple>`), senza lasciare la schermata. Formati: **PDF, foto (testo riconosciuto sul dispositivo), .txt/.md e Word .docx**. Lettura **riusata** da quella degli allegati degli Appunti (`src/07-appunti.ts:423` `allegaFile`: PDF con pdf.js, foto con l'OCR, testo): regola dell'allineamento, un solo lettore — estrarla in una funzione condivisa invece di copiarla. `.docx` è nuovo: lettura locale (zip + `word/document.xml`, `DecompressionStream('deflate-raw')`), ~1 h; da offrire poi anche agli Appunti (allineamento). Il testo estratto si accoda alla casella con il nome del file come titolo e resta modificabile; elenco dei file aggiunti con «togli». Limite 20.000 caratteri per materia come oggi (r.85), con avviso se si supera.
2. **Bozza automatica del wizard:** materie, libri, programmi (testo estratto), data, ore, giorni e avanzate salvati sul dispositivo a ogni modifica; se iOS ricarica l'app, «＋ Crea piano» riapre la bozza («Riprendi la bozza del …» / «Ricomincia»). La bozza si cancella quando il piano è creato o con Annulla confermato.
**Test aggiunti:** E2E con 2 materie: 3 file in una sola scelta (PDF IT biologia, foto EN economia, .docx IT) → testo nelle caselle giuste, IT+EN; ricarica della pagina a metà compilazione → bozza ripresa identica; piano creato → bozza cancellata. ELENCO: voce per «Aggiungi file» del programma e per la bozza.
