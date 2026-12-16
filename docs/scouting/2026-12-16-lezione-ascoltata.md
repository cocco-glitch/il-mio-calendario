# Scouting — R3 «Lezione con Wind ascoltata» (16/12/2026)

## Domanda
Lo studente vuole seguire la lezione di Wind quando non può guardare lo schermo: mentre cammina, è sui mezzi o cucina. Gli serve una voce che legga le schermate della lezione e le domande di verifica, e un modo di rispondere. Da decidere se rispondere anche a voce.
**Criterio di fatto (misurabile):**
- Con «Ascolta» acceso, una lezione di 3 concetti si ascolta dall'inizio alla fine senza guardare lo schermo. Per ogni concetto: spiegazione → domanda con le lettere → risposta → esito → concetto dopo. Tocchi sullo schermo: solo le risposte (≤ 1 per domanda).
- Le risposte finiscono negli stessi esiti della lezione (`d.esiti`) di quando la si legge.
- I minuti di ascolto contano per la voce L1 come la lezione letta (R4).
- Funziona offline nella PWA (voci di sistema). Test con libri di 2 materie, IT ed EN.

## Già nel progetto
- **`VoceStudio`** (`src/su-richiesta/07-voce.ts`, chunk `voce-studio.js`, 1.403/2.048 B gzip). Legge con `speechSynthesis` a 0 token, anche offline. Sceglie la lingua frase per frase dalle parole funzione IT/EN (regola universale), con `domanda()` per le opzioni «A: …» ed `esito()` per «Giusto/Sbagliato · la risposta è · prima frase della spiegazione». Registra l'ascolto con `Uso.a('voc', …, vivo)`.
- **`Ascolta`** (`src/07-sezionispiegazione.ts:31-38`, in `app.js`): interruttore 🔊 del dispositivo (`imc-ascolta`), usato da quiz (`07-quizapp.ts:447`, `:482`) e flashcard (`07-carte.ts:312`). Scelta dell'utente del 10/12: la voce legge la domanda, aspetta il tocco e poi dice l'esito.
- **Lezione** (`src/su-richiesta/07-lezione.ts`): schermata = concetto, spiegazione a paragrafi con citazioni «p. N», figure, domande a scelta (`scelta()`, :437) e «perché…?» libera giudicata da Claude (`perche()`, :455). La schermata dopo si genera in anticipo (`genera(lz, t, i + 1)`, :488), quindi in ascolto di solito è già pronta.
- **Schermo acceso**: `Schermo.tieni(chi)` (`src/01-util.ts:240`, Wake Lock).
- **Dettatura**: in Wind, capacità `dictation` dell'artefatto o Web Speech (`07-mascotte.ts:180-215`). Nell'artefatto `dictation` è `null` fuori da Chromium e dall'app desktop: sull'iPhone non c'è (voce 104).
- **Decisioni passate**:
  - 15/12, mascotte: «solo dettatura, senza voci».
  - 15/12, lezione D1: niente voce in v1; «Ascolta la lezione» senza testo che scorre si valuta dopo (L8).
  - 16/12: R3 confermato nell'ordine del giro («VoceStudio, offline con voci di sistema», voce 127).
  - Questo R3 è proprio la modalità L8 rimandata: non contraddice D1.
- **Pesi**:
  - `lezione.js` 12.262/12.288 B: 26 B liberi, non basta neppure per un pulsante;
  - `app.js` ~219 B liberi; `uso.js` 12 B liberi;
  - `fonti-studio.js` 13.005/13.312 B;
  - `voce-studio.js` ~645 B liberi.
- **Nome già usato**: «Lezione audio» (`07-audio.ts`) registra e trascrive lezioni con Whisper. È un'altra cosa: il nome nuovo non deve confondersi.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| **NotebookLM** (AI) | «Audio Overview»: due voci discutono le fonti. Con la modalità interattiva tocchi «Join» e fai una domanda a voce | Senza schermo; puoi interrompere e chiedere | Copione AI su cui lo studente non ha controllo. Niente verifica né esiti. Interattivo solo in inglese, con ritardo all'avvio e dopo la domanda | support.google.com/notebooklm 16212820; blog.google dic. 2024 [C] |
| **Speechify** (AI) | Legge PDF e libri con la parola evidenziata, fino a 4,5×. Il «Voice AI Assistant» riassume e fa domande a voce sul testo aperto | Evidenziazione sincronizzata; velocità | Nessuno studio indipendente sulla ritenzione: i dati sono del produttore | apps.apple.com id1209815023; speechify.com/blog [C/D] |
| **EchoDeck** (AI) | Flashcard narrate, rispondi a voce e ricevi l'esito | Mani libere | App piccola, nessun dato sull'efficacia | apps.apple.com id6777733474 [C] |
| **Gizmo** (AI) | Nessuna modalità ascolto trovata: solo registratore con trascrizione | — | Non legge né interroga a voce | apps.apple.com id1610516671; techpoint.africa [C/D] |
| **Anki / Quizlet** | TTS sulle carte (lettura di fronte e retro) | Semplice, offline (Anki) | Nessuna spiegazione, solo carte | conoscenza di Claude, 2025 [C] |
| **Il nostro quiz** (NB-3) | Legge domanda + lettere, aspetta il tocco, dice l'esito | Già collaudato, 0 token, offline | Non c'è nella lezione | `07-voce.ts` [C] |

**Schema comune:** chi fa ascoltare senza verificare (NotebookLM, Speechify) produce consumo passivo. Chi interroga a voce (EchoDeck, Speechify Assistant) non ha dati pubblici sull'efficacia. Nessuna delle app viste unisce una spiegazione ascoltata a domande intercalate con esiti salvati [?]: è il pezzo che abbiamo già nel quiz.

## Cosa dice la ricerca
- **Ascoltare ≈ leggere.** g = 0,07, n.s. (46 studi, 4.687 persone).
  - Leggere vince quando la lettura è al proprio ritmo (g = 0,13) e sulle **inferenze** (g = 0,36). Sul ricordo letterale non c'è differenza (g = −0,01).
  - Fonte: Clinton-Lisell 2022, *Review of Educational Research* [A].
  - Conseguenza: l'ascolto va bene per il primo passaggio e per il ripasso. Non sostituisce la lettura per capire i nessi: L1 resta «leggi il libro».
- **Leggere e ascoltare insieme non aiuta.** g = 0,18 in tutto, ma solo con ritmo imposto. Con ritmo libero non c'è effetto.
  - Fonte: Clinton-Lisell 2023, 30 studi, N = 1.945 [A].
  - La narrazione identica al testo a schermo può peggiorare: Yue, Bjork & Bjork 2013 [B]; ridondanza, Mayer & Fiorella 2021 [A].
  - Conseguenza: in ascolto lo schermo **non** fa scorrere tutto il testo. Mostra concetto, paragrafo corrente e lettere grandi. Il testo intero resta a un tocco (il contratto `tts` chiede di tenere il testo a schermo).
- **Modalità (voce + figura > testo scritto + figura).** d ≈ 0,24 sul ricordo, 0,25 sul transfer.
  - L'effetto è forte solo con ritmo imposto, figure dinamiche e materiali brevi.
  - Fonte: Wang, Xie & Li 2016, 91 studi [A]. Ci sono repliche fallite: Stiller 2007, Erasmus [B].
  - Conseguenza: guardare la figura mentre la voce spiega è un vantaggio piccolo e incerto. Non è un motivo per costruire altro.
- **Domande intercalate durante l'ascolto.**
  - Aumentano l'attenzione e riducono il vagare della mente nelle lezioni registrate: Szpunar, Khan & Schacter 2013 [B].
  - Podcast + domande > nessun podcast, sia sul test a sorpresa sia sulla ritenzione: Raupach et al. 2015, JMIR [B].
  - Test > rilettura, g ≈ 0,50: Rowland 2014 [A].
  - È il cuore della proposta: la voce si ferma su ogni domanda.
- **Rispondere a voce o col tocco/in silenzio.**
  - Recupero esplicito contro recupero mentale: nessuna differenza significativa (Putnam & Roediger 2013, *Memory & Cognition* [B]).
  - La meta-analisi trova un vantaggio minimo per il recupero esplicito, d = 0,07 (Sundqvist et al. 2017, citata in una rassegna del 2025) [A, da fonte secondaria].
  - Conseguenza: rispondere a voce **non** fa imparare di più. Serve solo per avere le mani libere.
- **Ascoltare camminando.** Il passo si protegge; i costi cadono su memoria e comprensione quando il carico sale, con l'età o con l'udito ridotto (studi del 2016–2023 su tapis roulant e strada virtuale) [B].
  - Conseguenza: nessuna domanda «perché…?» lunga mentre si cammina.
  - Ritmo regolabile (0,8–1,3×) e pausa con un tocco ovunque.
- **Limite tecnico, da verificare [?]:**
  - su iPhone `speechSynthesis` si ferma con lo schermo bloccato (comportamento noto di WebKit, non verificato qui);
  - nell'app Claude, la `tts` col telefono in tasca non è documentata.
  - Per questo serve lo schermo acceso (`Schermo.tieni`) con la luminosità del sistema; la prova va fatta sull'iPhone vero.

**Lezioncina di metodo.** g e d sono «differenze standardizzate»: la differenza tra le medie divisa per la deviazione standard. g = 0,07 vuol dire che le due distribuzioni si sovrappongono per ~97%: in pratica sono uguali. Un effetto «significativo» può essere irrilevante (0,07 con molti dati) e un effetto grande può non essere significativo (−0,32 con pochi studi, p = 0,16). Si guardano sempre insieme la grandezza e l'intervallo, mai il solo p.

## Valutazione
| Opzione | Efficacia [livello] | Costo (ore) | Peso/token | Rischi |
|---|---|---|---|---|
| **A. «Ascolta» nella lezione col motore del quiz** (VoceStudio): spiegazione → domanda con le lettere → tocco → esito → avanti | Ascolto ≈ lettura [A] + domande intercalate [B] | **~3,5 h ±30%** | chunk nuovo `lezione-voce.js` ~1,2–1,6 KB; `lezione.js` +~150 B (serve spazio); 0 token, 0 € | iPhone a schermo bloccato [?] |
| B. A + risposte a voce («A», «B», «la seconda») | Come A: rispondere a voce non aggiunge apprendimento [B/A] | +1,5–2 h | +~500 B; `dictation` assente su iPhone nell'artefatto, Web Speech in PWA solo online | Riconoscimento delle lettere in rumore; doppio microfono con Wind |
| C. Voce di Claude (`tts`) nell'artefatto, VoceStudio nella PWA | Uguale ad A; voce migliore [D] | +1–1,5 h + dichiarazione della capacità sull'artefatto | quota Claude non leggibile [?] | Due motori da tenere allineati |
| D. Copione AI «podcast» stile NotebookLM | Ascolto passivo, senza verifica: peggio di A [A/B] | +4 h | ~1–2k token per schermata | Testo non controllato dalle citazioni del banco L6 |

## Proposta di fusione
**Opzione A.**
- **Dal quiz NB-3:** «leggi, aspetta il tocco, di' l'esito». Stesso interruttore 🔊 (`Ascolta`, preferenza unica del dispositivo) e stesso VoceStudio: niente secondo motore.
- **Da Speechify:** il paragrafo che si sta leggendo è evidenziato. Ritmo 0,8–1,3×, salvato col dispositivo.
- **Dalla ricerca:**
  - in ascolto lo schermo mostra concetto, paragrafo corrente e lettere grandi, non il testo intero che scorre (ridondanza);
  - la domanda «perché…?» si legge come recupero mentale: «Pensa alla risposta, poi tocca *Sentila*». Wind legge la risposta attesa dal libro senza giudizio AI (0 token). L'esito resta da dare a schermo, come oggi.
- **Scartati:**
  - copione podcast (D): passivo e non verificato;
  - risposte a voce in v1 (B): nessun guadagno di apprendimento e niente `dictation` su iPhone. Rinviate a quando il registro d'uso mostra un uso reale dell'ascolto;
  - voce di Claude (C): si aggiunge dopo, dietro la stessa interfaccia, se la voce di sistema risulta brutta sul telefono.
- **Nostro:**
  - l'ascolto conta per la voce L1 del piano (R4) senza toccare `uso.js`: il chunk chiama `Uso.a('lz', stessa chiave, corpo, vivo)`;
  - lo schermo resta acceso finché la voce parla (`Schermo.tieni('lezione-voce')`).

**Nome:** «Ascolta la lezione», con il tasto 🔊 nella barra della lezione. Non «Lezione audio», che esiste già ed è la registrazione con Whisper.

## Piano e tattiche
1. **V0 — Test rosso (40 min).** `test/lezione_ascolta.py`.
   - Lezione di 3 concetti: biologia IT + economia EN, `sample` finto come nel banco L6.
   - `speechSynthesis` finto che registra le frasi e chiude ogni lettura.
   - Verifiche: ordine spiegazione → domanda → lettere; nessuna lettura delle opzioni prima della domanda; il tocco su B salva `esiti` e fa dire l'esito; avanti da solo; «perché» senza chiamata a Claude; lingua EN sulle frasi del libro inglese; tocco su ⏸ ferma.
   - Minuti `lz` con la voce attiva senza tocchi; Wake Lock chiesto e rilasciato.
2. **V1 — Spazio (20 min).** Liberare ~200 B in `lezione.js` spostando nel chunk nuovo codice che serve solo a schermo (per esempio `frase()`). In alternativa, tetto 12 → 13 KB (decisione dell'utente). Tetto di `lezione-voce.js` in `TETTI`: 2 KB.
3. **V2 — Chunk `lezione-voce.js` (1 h 15).** Sequenza sopra VoceStudio, evidenziazione del paragrafo, ritmo, ⏸/▶, Wake Lock, `Uso.a`.
4. **V3 — Aggancio e regole ⭐ (40 min).**
   - 🔊 nella barra del visore della lezione;
   - «Ascolta la lezione» come 4ª voce del tocco prolungato del tasto «Lezione con Wind» (oggi 3 voci, `07-fontistudioui.ts:249`);
   - tutorial in `ELENCO` + riga `NOVITA` con la data vera. `aiuti.js` ha 40 B liberi: prima si spostano le righe vecchie;
   - tabella di allineamento.
5. **V4 — Verifiche (40 min).** Chromium 360 px: foto con e senza ascolto, chiaro e scuro. Suite mirata (`nb3_ascolta`, `lezione_*`, `uso_registro`, `prestazioni`, `metriche_css`, `mascotte_novita`) e CI sul ramo. Prova sull'iPhone vero da segnare come in sospeso.

**Totale ~3,5 h ±30%** (stima su R4: 4 h per un intervento di forma simile). Il motore della voce esiste già, quindi resta sotto. Runtime: 0 token, 0 €.

## Decisioni per l'utente
1. **Risposte a voce:** (a) no in v1, solo tocco sulle lettere grandi (consigliata: guadagno d ≈ 0,07 [A], niente `dictation` su iPhone) · (b) sì subito, +1,5–2 h.
2. **Voce:** (a) VoceStudio ovunque (consigliata: un motore, offline, già collaudato) · (b) voce di Claude nell'artefatto, +1–1,5 h, con la dichiarazione `tts` sull'artefatto.
3. **Spazio in `lezione.js`:** (a) spostare ~200 B di codice nel chunk nuovo (consigliata: nessun tetto alzato) · (b) tetto 12 → 13 KB.
4. **«Perché…?» in ascolto:** (a) recupero mentale + «Sentila», 0 token (consigliata) · (b) saltarla e lasciarla a schermo.

## Fonti
- Clinton-Lisell 2022, Reading vs listening — https://doi.org/10.1007/s10648-021-09653-2 · https://www.x-mol.com/paper/1476650676912693248 · https://www.techlearning.com/news/listen-without-guilt-audiobooks-offer-similar-comprehension-as-reading
- Clinton-Lisell 2023, Reading while listening — https://files.eric.ed.gov/fulltext/EJ1403866.pdf
- Wang, Xie & Li 2016, effetto di modalità, 91 studi — https://journal.psych.ac.cn/xlkxjz/EN/Y2016/V24/I3/335 · Mayer, cap. «Modality principle» — https://www.cambridge.org/core/books/multimedia-learning/modality-principle/E5CD6E01CEA0B568CE260F66A3CD0D1F · Stiller 2007 — https://epub.uni-regensburg.de/3353/1/koeln_isi_2007_original.pdf · repliche fallite — https://repub.eur.nl/pub/74771
- Putnam & Roediger 2013 — https://www.carleton.edu/ltc/news/journal-article-by-adam-putnam-2/ · rassegna 2025 (Sundqvist 2017, d = 0,07) — https://link.springer.com/article/10.1007/s10648-025-10040-4
- Raupach et al. 2015, podcast + domande — https://www.jmir.org/2015/9/e223/ · podcast contro testo (EEG, 2022) — https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9733582/
- Ascolto camminando — https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10675893/ · https://pubs.asha.org/doi/10.1044/2023_JSLHR-23-00198 · https://pubmed.ncbi.nlm.nih.gov/30239280/
- NotebookLM — https://support.google.com/notebooklm/answer/16212820 · https://blog.google/technology/google-labs/notebooklm-new-features-december-2024/ · https://www.engadget.com/ai/googles-notebooklm-audio-overviews-will-now-let-you-call-in-with-a-question-210700150.html
- Speechify — https://apps.apple.com/us/app/speechify-text-to-speech/id1209815023 · https://speechify.com/blog/how-students-use-speechify-voice-ai-to-study/ · https://dev.to/techsifted/speechify-review-2026-the-best-text-to-speech-app-for-students-and-power-readers-142e
- EchoDeck — https://apps.apple.com/mk/app/id6777733474 · Gizmo — https://apps.apple.com/us/app/gizmo-ai-tutor/id1610516671 · https://techpoint.africa/guide/gizmo-ai-review/
- Già citate nella scheda del 15/12: Yue, Bjork & Bjork 2013; Mayer & Fiorella 2021; Szpunar, Khan & Schacter 2013; Rowland 2014.
- Contratto artefatto 0.2.110, capacità `tts` (≤ 2.000 caratteri, `onLine`, `pause`/`resume`, `setRate` 0,7–1,5, tenere il testo a schermo) — `describe_capabilities` [C]
