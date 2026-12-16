# Scouting — R4: la lezione con Wind nel piano di studio (16/12/2026)

## Domanda
Lo studente segue un piano intelligente (`ai_neuro`): ogni unità del libro ha le voci L1 Comprensione → L2 Elaborazione → L3 Applicazione → L4 Transfer, poi i ripassi FSRS. La lezione con Wind esiste, ma dal piano AI non si apre e il suo tempo non conta. R4 la porta nel piano, fa contare i suoi minuti nel ritmo di `AdattaPiano` (intervento A di R6a) e garantisce che i quiz restino solo dal libro.
Criteri per dire che funziona (misurabili):
- **Ingresso:** dalla voce L1 di un'unità con pagine si apre la lezione sulle stesse pagine in ≤ 2 tocchi (⋯ → «Lezione con Wind»), anche a 360 px.
- **Tempo:** i minuti attivi della lezione aperta dalla voce entrano nei minuti della voce (`minutiPerVoce`), senza doppio conteggio con il timer; il ritmo mostrato nel ricalcolo cambia di conseguenza (test con orologio finto).
- **Fonti dei quiz:** con una lezione salvata che contiene un testo marcatore, il testo inviato al generatore dei quiz della stessa voce contiene solo pagine del libro e mai il marcatore (test di guardia).

## Già nel progetto
- **Voci del piano AI:** chiave `cod~pid~U3~L1(-parte)(.rN)`, con `uid`, `livelloCognitivo`, `min` e `sorgenteRef {fileId, nomeFile, pagine:[da, a]}` (`07-pianificatore.ts:58`, `:442`, `:547`). `fileId` è l'id del PDF nella Biblioteca (lo legge `Biblioteca.file(x.id)` in `07-quizpiano.ts:57`), non l'id del `LibroRec`: per aprire la lezione serve il passaggio PDF + pagina → libro + numero, che `FontiStudio.numeri` fa già (`07-lezione.ts:549`).
- **Quote dei livelli:** L1 = 40% del tempo dell'unità, L2 25%, L3 20%, L4 15%; ripassi = 15% di L1 (`07-pianificatore.ts:133-134`). Senza mappa AI, `minutiBase` = 8 min a pagina (30–240), quindi L1 ≈ **3,2 min a pagina**.
- **Lezione:** `Lezione.apri(libroId, pagine, {voce})`; `voce` oggi è l'id di una **scheda** di Studio e serve a `Cattura.salva` (padronanza `con:`). Se la voce non è una scheda, gli esiti restano nella lezione (`'senza'`, `07-lezione.ts:334`). Ingressi: «Studia» delle schede classiche (`07-fontistudioui.ts:236-240`), lettore (`07-lettore.ts:132`), Wind (`07-mascotte.ts:98`), padronanza (`07-sezionispiegazione.ts:45`). **Nessuno dal piano AI.**
- **Menu della voce:** `MenuLungo.voce` (`08-lungo.ts:97-115`, in `app.js`). Per una voce del piano AI «Studia» non compare (`Studio.trovaSotto` non la trova): restano Quiz, Sposta, Avvia timer, Appunto = **4 voci** (tetto della regola ⭐: 6). Il tocco sulla riga apre questo menu (`07-studio.ts:810`).
- **Ritmo:** `AdattaPiano.minutiPerVoce` somma solo i record `sessione` del timer per `k` (`07-adattapiano.ts:12-16`); il ritmo = minuti reali ÷ previsti sulle voci finite, da 60 min misurati, tra ×0,6 e ×1,6 (`:20-27`). `dopoTimer` (`:139-163`) apre «Fine sessione»: minuti correggibili, «✓ Finita / Non ancora», poi propone il ricalcolo.
- **Registro d'uso (R6a):** `Uso.a('lz', libroId:pA-pB, finestra)` misura i secondi attivi della lezione (soglia 3 min); `Uso.leggi(da, a)` restituisce eventi `{g, s, f, k, sec, n}` (`07-uso.ts:90`).
- **Quiz del piano:** `QuizPiano.automatica` prende le pagine dell'unità e `testo()` le legge dal PDF (`07-quizpiano.ts:43-62`). I record `lezione` non sono tra le fonti dei quiz (`'lezione'` in `07-cervelloquiz.ts:40` è solo un tipo di voce MemoriaIA, verificato nella voce 127). La guardia è un test che **fissa** questo comportamento.
- **Decisioni già prese:** lezione = 1 domanda per concetto + 1 «perché», Wind consiglia e non blocca (D2, D3 del 15/12); ordine del giro R1 → R2 → R6a → **R4** → R3 → R5 → R6; A rimandato a R4 (voce 131).
- **Peso libero:** `app.js` 30 B (307.170/307.200), `piano-adatta.js` 268 B (4.852/5.120), `lezione.js` 425 B (11.863/12.288), `fonti-studio.js` 289 B, `uso.js` 553 B.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| **AMBOSS** (medicina) | Piano da orario settimanale; ogni giorno **articoli** collegati a **sessioni Qbank** sullo stesso argomento; lo scheduler dice quante domande al giorno servono per la data | Lettura e domande sullo stesso argomento; carico espresso con un numero | Piano personalizzato non modificabile (solo archiviabile); nessun ribilanciamento automatico documentato; durata per articolo non trovata [?] | support.amboss.com «Custom Study Plans», «100-Day plan» [C, 2026]; community [D] |
| **UWorld Dynamic Study Planner** (medicina) | Date e ore al giorno → sequenza «cosa, quando, per quanto», alternando **lezioni/video** e **domande**; stima totale (es. 304 h) confrontata con le ore disponibili; una sessione saltata → **ridistribuisce e ricalcola** | Ripianificazione automatica dopo un buco | Il tempo stimato non si corregge con quello reale [?] | PR Newswire 12/11/2024; pagina Study Planner [C] |
| **Osmosis** (medicina) | Checklist giornaliera: **video (la lezione)**, domande, flashcard; un video **conta fatto all'80% visto**; se resti indietro il piano si ribilancia | Completamento della lezione **misurato**, non dichiarato | Ribilancia sul completamento, non sui minuti; durata per compito non documentata [?] | Osmosis Study Schedule, blog 2019–2020 [C] |
| **Blueprint / Cram Fighter** (medicina) | Le risorse diventano compiti giornalieri; tasto **Rebalance** sposta i compiti scaduti | Modello chiaro, un tocco | Rebalance manuale e non annullabile; prezzo alto | help.blueprintprep.com [C]; Test Prep Insight [D] |
| **Khan Academy** | Unità → **lezioni** (articoli, video, esercizi) **prima** dei quiz di unità; avanzamento in **padronanza** (Familiar, Proficient, Mastered), non in tempo | Gratis; il ritmo è la padronanza vera | Nessuna stima di tempo per lezione [?] | support.khanacademy.org (Mastery levels, Course structure, Reimagined 2026) [C] |
| **NotebookLM** (AI, senza piano) | Tutor sulle fonti (Learning Guide) separato da quiz e flashcard **generati solo dalle fonti, con citazione** | Il modello più chiaro di «quiz solo dalla fonte originale» | Domande a volte banali o imprecise | Workspace Updates 09/2025, blog Google [C]; TechRadar 2025 [D] |
| **Google Learn Your Way** (AI, ricerca) | Riscrive il capitolo per lo studente, **poi** quiz di sezione | N = 60: +11 punti a 3–5 giorni contro il lettore PDF | Un capitolo, componenti non separabili; i quiz nascono dal testo riscritto [?] | Google Research blog; arXiv 2509.13348 [C, dati dichiarati] |
| **StudyFetch** (AI) | Divide i caricamenti in blocchi in sequenza e li mette in calendario | Piano dal materiale dell'utente | Solo recensioni; separazione fonti/spiegazioni non documentata; addebiti dopo la disdetta | tldv 2026, dupple 2026 [D] |

**Schema comune:** la lezione è una voce (o un compito) **prima della pratica sullo stesso argomento**; il tempo è **stimato fisso**; il piano si adatta al **completamento**, non ai minuti. Nessuna delle app viste corregge il ritmo con i minuti realmente spesi [?]: qui l'app fa una cosa che le altre non fanno, e va misurata.

## Cosa dice la ricerca
**Lezione AI contro lettura del libro.**
- Riassunti umani dei punti principali > capitolo intero su domande, inferenze e transfer, fino a 6–12 mesi (Reder & Anderson 1980) [B]; gli stessi autori (1982) attribuiscono parte del vantaggio alla rilettura distanziata dei punti principali. Riassunti scritti da persone, corretti: non dice nulla sull'AI.
- Imparare da un riassunto LLM dà conoscenza più superficiale che cercare nelle fonti, anche con i link disponibili (Melumad & Yun 2025, *PNAS Nexus*, 7 esperimenti) [B]. Misura la profondità, non la ritenzione all'esame.
- AI libera: +48% in pratica, **−17% all'esame senza AI**; tutor con paletti: esame pari al controllo (Bastani et al. 2025, *PNAS*, ~1.000 studenti) [B]. Tutor ancorato a soluzioni di esperti > lezione attiva in aula, 0,63 DS, **solo post-test immediato** (Kestin et al. 2025, *Sci Rep*, N = 194) [B].
- **Conflitto:** Reder/Kestin a favore della spiegazione, Melumad/Bastani contro. Pesano di più Bastani e Melumad: riguardano testo generato da LLM, Bastani misura l'esame senza AI su un campione 5 volte più grande, e nessuno studio positivo misura la ritenzione differita. **Conseguenza: la lezione si aggiunge al libro, non lo sostituisce.**
- Errori nelle domande scritte da LLM: 6% (contro 4% umane) in medicina d'urgenza (BMC Med Educ 2025) [B]; 22% di errori fattuali in fisiologia renale (Adv Physiol Educ 2025) [B]; tutti gli studi di una revisione riportano domande difettose (BMC 2024) [A].

**Ordine.**
- Pretest prima di studiare: g = 0,54 sui contenuti chiesti, **0,04** su quelli non chiesti (St. Hilaire, Chan & Ahn 2024, meta-analisi, k = 97/91) [A]; conta il tentativo di rispondere (Richland, Kornell & Kao 2009) [B].
- Problema prima della spiegazione: g = 0,36 (IC 0,20–0,51) per concetti di matematica e scienze (Sinha & Kapur 2021, 53 studi) [A]; non è studiato sullo studio da manuale.
- Anteprima/organizzatore anticipato prima della lettura: meta-analisi esistono (Luiten 1980, Stone 1983), valori non verificati [?]; giudicate «inconclusive» da una rassegna (Mahar 1992) [D].
- Confronto diretto «spiega prima» contro «leggi prima»: **non trovato** [?]. La riesposizione ai punti principali dopo la lettura è sostenuta (Reder & Anderson) [B].

**Spaziatura e primo recupero.**
- L'intervallo ottimale cresce con la ritenzione voluta (Cepeda et al. 2006, 839 valutazioni) [A]; circa 20–40% del ritardo per un test a 1 settimana, 5–10% a 1 anno; meglio troppo lungo che troppo corto (Cepeda et al. 2008, N > 1.350) [B].
- Test > rilettura, g = 0,50 (Rowland 2014) [A, valore da fonte secondaria]; Adesope et al. 2017 [A].
- Domande dentro la lezione: g = 0,25 (IC 0,09–0,42, k = 19), l'effetto sparisce se troppo facili (Shanks et al., UCL) [A, piccola]. Sono pratica a ritardo ~0: **non sostituiscono il primo ripasso distanziato**.

**Fonti dei quiz.**
- Il beneficio del test si trasferisce poco a domande riformulate o a materiale non testato: d = 0,40 in generale, ~0 senza congruenza della risposta (Pan & Rickard 2018, 192 effetti, N = 10.382) [A]. Fare i quiz su una parafrasi AI allontana la pratica dalla forma del libro e dell'esame.
- Un testo scorrevole gonfia la sensazione di sapere (illusione di fluenza; Bjork, Dunlosky & Kornell 2012) [A narrativa]. **Conseguenza: quiz solo dal libro, con la pagina citata; la lezione resta spiegazione e feedback.**

**Tempo e ritmo.**
- Lettura silenziosa in inglese: 238 parole/min per la non fiction (Brysbaert 2019, 190 studi) [A]; **esclude la lettura per memorizzare**, che è più lenta (valore [?]); italiano non verificato [?].
- Si sottostimano i tempi: tesi stimata 33,9 giorni, reale 55,5 (Buehler, Griffin & Ross 1994) [B, valore da fonte secondaria].
- Piani adattati al ritmo misurato con esiti migliori: **nessun RCT trovato** [?]. È un correttivo ragionevole della sottostima; l'efficacia va misurata nell'app.

**Lezioncina di metodo.** «Nessuna prova trovata» non è «prova che non funziona»: è assenza di dati. Quando la decisione non ha prove dirette (qui: lezione prima o dopo la lettura), si sceglie l'opzione **reversibile e misurabile** e si raccolgono i dati per decidere dopo. R6a raccoglie già i minuti; R6 confronterà le unità con e senza lezione (criterio di ritenzione della scheda del 15/12).

## Valutazione
Stime sui dati del progetto: blocchi simili di R6a (registro + ganci, ~2,5 h) e L4 della lezione (ingresso + `lungo()`, ~1,5 h).

| Opzione | Efficacia [livello] | Costo | Peso / token | Rischi |
|---|---|---|---|---|
| **A. Lezione dentro la voce L1, aggiunta alla lettura** (⋯ → «Lezione con Wind»; minuti nella voce; «Fine sessione» alla chiusura) | Riesposizione ai punti principali [B] senza togliere il libro (Bastani, Melumad [B]) | **~4–4,5 h** | app.js +~150 B da compensare; piano-adatta +~200 B; lezione +~120 B; 0 token di AI | Il tempo di L1 (3,2 min/pag) può non bastare per libro + lezione: lo corregge il ritmo misurato |
| **B. Voce «Lezione» separata nel piano** (nuovo compito tra L1 e L2, come AMBOSS/Osmosis) | Uguale ad A; ordine più visibile [D] | ~8–10 h (pianificatore, quote, ricalcolo, ripasso FSRS, test del motore) | Pianificatore in app.js: ~+500 B da spostare in un chunk | Cambia le quote validate (L1 40%); più voci al giorno; rischio sui test del pianificatore |
| **C. Lezione al posto della lettura in L1** | **Contro le prove** su LLM e ritenzione [B] | ~3 h | come A | Conoscenza più superficiale; errori dell'AI non controllati dal libro |
| **D. Solo intervento A (minuti), senza ingresso** | Nessuna (manca il legame lezione ↔ voce, voce 131) | ~1 h | — | Indovina la voce: scartata in R6a |

## Proposta di fusione
**Opzione A.** La lezione sta **dentro la voce L1** dell'unità, come consolidamento dopo la lettura delle stesse pagine. Il libro resta la fonte e il quiz resta dal libro.
1. **Ingresso (da Khan e Osmosis: lezione prima della pratica, sullo stesso argomento):** nel ⋯ e nel tocco prolungato della voce del piano AI compare «Lezione con Wind» quando la voce ha pagine (`sorgenteRef`), con sotto la dicitura «dopo aver letto p. A–B». Il menu passa da 4 a 5 voci (tetto 6). Si apre sulle pagine dell'unità: il PDF e le sue pagine diventano libro e numeri con `FontiStudio.numeri`. Dalle voci L2–L4 e dai ripassi non compare: lì si elabora e si applica (quiz dal libro), mentre la lezione resta raggiungibile da lettore e Wind.
2. **Legame affidabile:** il record `lezione` salva la chiave della voce del piano (`piano: k`). Il legame è scritto all'apertura, non indovinato dopo: è quello che mancava per A in R6a.
3. **Minuti (A, novità rispetto alle app):** `minutiPerVoce` somma, oltre al timer, i secondi attivi `lz` di `Uso.leggi` delle lezioni legate a quella voce. **Niente doppio conteggio:** nei giorni in cui la voce ha già una sessione del timer vale il timer (l'utente lo corregge a mano). La regola è a 0 token e valida per ogni libro.
4. **Fine della lezione dal piano (da Osmosis: il completamento si misura):** alla chiusura compare lo stesso foglio «Fine sessione» del timer, con i minuti misurati correggibili, «✓ Finita / Non ancora» e la proposta di ricalcolo. Un solo foglio: `dopoTimer` diventa `dopo(k, minuti)`, senza un secondo meccanismo.
5. **Esiti delle domande:** sono pratica a ritardo ~0 (Shanks [A]; Cepeda [A]) e restano nella lezione. Il primo ripasso distanziato resta quello FSRS del piano, e la padronanza dell'unità la fanno i quiz dal libro. Dalle schede di Studio resta tutto com'è (`Cattura.salva`, decisione del 15/12): vedi la decisione D3.
6. **Guardia «quiz solo dal libro» (da NotebookLM):** un test fissa che il testo inviato al generatore dei quiz della voce venga solo dalle pagine del PDF. Con una lezione salvata che contiene un marcatore, il marcatore non compare mai.
7. **Stime di tempo:** il pianificatore resta com'è; corregge il ritmo misurato (minimo 60 min, ×0,6–1,6). Non si inventa un fattore «+lezione» senza dati (Brysbaert esclude la lettura per memorizzare [A]).

**Cosa scartiamo e perché:**
- la lezione al posto del libro (C), per le prove contro su LLM e ritenzione [B];
- la voce separata (B), che costa il doppio, tocca quote validate e non ha prove migliori;
- un pretest obbligatorio prima della lettura: è sostenuto [A] ma è un'altra funzione (la lezione fa già rispondere prima della soluzione), da valutare a parte.

## Piano e tattiche
Ogni blocco ha un test rosso prima del codice. Poi la suite dalla radice, `prestazioni.py`, la CI sul ramo e Chromium a 360 px con `sample` finto. La tabella di allineamento va prima del commit finale.
1. **B1 — Ingresso (1–1,25 h).**
   - «Lezione con Wind» in `MenuLungo.voce` per le voci con `sorgenteRef` e L1.
   - Apertura via chunk (`Lezione.dalPiano(p, v)` in `lezione.js`).
   - PDF → libro e numeri.
   - Compensazione in app.js: si sposta una funzione in un chunk, da scegliere con `scripts/mappa-chunk.mjs`.
   - Voce tutorial in `ELENCO` («Tieni premuto una voce del piano per…»: aggiornata, non doppia).
   - Test `test/lezione_piano.py`, anatomia IT ed economia EN.
2. **B2 — Legame e fine (1 h).**
   - Campo `piano` nel record `lezione`.
   - `AdattaPiano.dopo(k, minuti)` riusato alla chiusura della lezione.
   - Test: «Finita» segna la voce, «Non ancora» propone il ricalcolo.
3. **B3 — Minuti nel ritmo, cioè l'intervento A (45 min).**
   - `minutiPerVoce` con `Uso.leggi` (`uso.js` caricato da `ricalcola` e da `dopo`).
   - Regola «timer vince nello stesso giorno».
   - Test con orologio finto: lezione 30 min + timer 0 → la voce ha 30 min; lezione + timer lo stesso giorno → solo il timer.
4. **B4 — Guardia e chiusura (1 h).**
   - Test «quiz solo dal libro» con un marcatore.
   - `tutti.sh` e `durate-ci.txt`.
   - Chromium a 360 px: Piano → ⋯ → Lezione → Fine → ricalcolo.
   - Tabella di allineamento; handoff.

Totale **~4–4,5 h** di lavoro dell'agente (±30%, stima su R6a e L4). Peso: app.js ≤ 307.200 B dopo la compensazione; `piano-adatta.js` e `lezione.js` dentro i tetti attuali. 0 € e 0 token di AI nell'app. Token dell'agente: stima non misurata, nell'ordine di una sessione R6a.

## Decisioni per l'utente
Opzione consigliata in testa.
- **D1 Ruolo della lezione:** (a) si aggiunge al libro dentro L1, come consolidamento dopo la lettura · (b) voce separata nel piano (≈ doppio del lavoro) · (c) al posto della lettura (contro le prove).
- **D2 Su quali voci:** (a) solo L1 Comprensione · (b) L1 e L2 (Dettagliato per l'elaborazione) · (c) tutte le voci con pagine.
- **D3 Esiti delle domande della lezione aperta dal piano:** (a) restano nella lezione, la padronanza la fanno i quiz dal libro (pratica a ritardo 0, domande AI con errori 6–22%) · (b) vanno in padronanza come da Studia, il che richiede di legare la voce AI a una scheda: lavoro in più, da stimare.
- **D4 Tempo di L1:** (a) invariato, lo corregge il ritmo misurato · (b) +X% a L1 quando si usa la lezione (X senza dati).
- **Nota sull'incoerenza:** con D3(a), la lezione aperta da Studia aggiorna la padronanza e quella aperta dal piano no. Se vuoi un solo comportamento, la scelta coerente con le prove è (a) ovunque. Cambierebbe però la decisione del 15/12, quindi resta una tua scelta.

## Fonti
- AMBOSS Custom Study Plans: https://support.amboss.com/hc/en-us/articles/4416258516884 · 100-Day plan: https://amboss.com/int/medicalstudyplan
- UWorld Dynamic Study Planner: https://prnewswire.com/news-releases/uworld-introduces-dynamic-study-planner-to-optimize-prep-time-for-shelf-and-licensing-medical-exams-302302149.html · https://medical.uworld.com/usmle/features/study-planner/
- Osmosis Study Schedule: https://www.osmosis.org/product/study-schedule · https://www.osmosis.org/blog/2020/01/28/how-to-build-an-osmosis-study-schedule-for-2020
- Blueprint Rebalancing: https://help.blueprintprep.com/en/articles/5702218-rebalancing-your-study-schedule · https://testprepinsight.com/reviews/cram-fighter-review/
- Khan Academy: https://support.khanacademy.org/hc/en-us/articles/115002552631 · https://support.khanacademy.org/hc/en-us/articles/46935588089997
- NotebookLM: https://workspaceupdates.googleblog.com/2025/09/flashcards-quizzes-reports-notebook-lm-google-education.html
- Learn Your Way: https://research.google/blog/learn-your-way-reimagining-textbooks-with-generative-ai/ · https://arxiv.org/html/2509.13348v1
- StudyFetch: https://tldv.io/blog/studyfetch-review/
- Reder & Anderson 1980: https://www.andrew.cmu.edu/user/reder/publications/80_lmr_jra.html
- Melumad & Yun 2025, PNAS Nexus: https://www.eurekalert.org/news-releases/1103235
- Bastani et al. 2025, PNAS: https://doi.org/10.1073/pnas.2422633122
- Kestin et al. 2025, Sci Rep: https://pmc.ncbi.nlm.nih.gov/articles/PMC12179260/
- Sinha & Kapur 2021, RER: https://doi.org/10.3102/00346543211019105
- Richland, Kornell & Kao 2009: https://pubmed.ncbi.nlm.nih.gov/19751074/
- St. Hilaire, Chan & Ahn 2024: https://doi.org/10.3758/s13423-023-02353-8
- Pan & Carpenter 2023: https://link.springer.com/10.1007/s10648-023-09814-5
- Cepeda et al. 2006: https://pubmed.ncbi.nlm.nih.gov/16719566/ · 2008: https://pubmed.ncbi.nlm.nih.gov/19076480/
- Rowland 2014: https://pubmed.ncbi.nlm.nih.gov/25150680/ · Adesope et al. 2017: https://education.wsu.edu/documents/2018/01/rethinking-use-tests.pdf/
- Domande intercalate (Shanks et al.): https://discovery.ucl.ac.uk/id/eprint/10200739/3/Shanks_Don_Boustani_Yang_Shanks_FINAL.pdf
- Pan & Rickard 2018: https://sc-pan.github.io/pdf/PR_2018.pdf
- Errori LLM: https://pubmed.ncbi.nlm.nih.gov/39923067/ · https://researchdiscovery.drexel.edu/esploro/outputs/journalArticle/LLM-Generated-Multiple-Choice-Practice-Quizzes-for/991022059818004721 · https://link.springer.com/10.1186/s12909-024-05239-y
- Bjork, Dunlosky & Kornell 2012: https://bjorklab.psych.ucla.edu/wp-content/uploads/sites/13/2016/07/RBjork_Dunlosky_Kornell_2012.pdf
- Brysbaert 2019: https://www.Gwern.net/doc/psychology/linguistics/2019-brysbaert.pdf
- Buehler, Griffin & Ross 1994: https://bear.warrington.ufl.edu/brenner/mar7588/Papers/buehler-et-al-1994.pdf
