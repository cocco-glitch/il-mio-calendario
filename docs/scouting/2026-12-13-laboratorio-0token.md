# Scouting — laboratorio a 0 token per il motore quiz (13/12/2026)

## Domanda
Ridurre al minimo lo scarto e i compiti dell'AI nel motore quiz: distrattori, citazione, numeri e traduzione EN→IT fatti da codice deterministico o da modelli locali (0 €), per qualsiasi libro in italiano o in inglese.
**Criterio di fatto:** ogni leva misurata nel laboratorio Python lasciando fuori un libro (IT+EN, almeno 2 materie), poi confermata dai giudici ciechi: precisione con IC95%, scarto, buone bocciate per errore.
Base: `docs/architettura/analisi-giri-0token.md` (51 giri, 455 giudizi).

## Già nel progetto
- La letteratura sulla generazione a regole è già coperta da `2026-12-11-quiz-pochi-token.md`: nessun metodo solo a regole supera l'80%, per i distrattori dal testo il 29% è problematico [B]. Non si ripete qui.
- Cantiere (variante L): 59% al giudice, 0 domande sui libri inglesi, 6% di applicazione.
- `FiltroQuiz.daTogliere` (13/12): una domanda con un distrattore assurdo esce con 4 opzioni invece di essere scartata.
- Il motore chiede **5 opzioni**: `07-filtroquiz.ts:240` ne accetta 5; `07-cervelloquiz.ts:404,415-422` accetta anche 4 come riparazione.
- Precedente per i modelli scaricati a richiesta: l'OCR con Tesseract.js in WASM da cdn.jsdelivr.net al primo uso, con CSP `wasm-unsafe-eval` (CONSTRAINTS, voce 164).
- Vincolo: nessuna dipendenza nuova senza l'approvazione dell'utente (`CONSTRAINTS.md:7`).
- Punteggio locale per saltare il revisore: AUC 0,64, 0,59 lasciando fuori un libro (handoff 28).

## Come lo fanno le app e gli strumenti
| Strumento | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Firefox Translations (Bergamot) | traduzione locale in WASM, modelli «studente» | ~17 MB per coppia (en-pt: BLEU 50,7 contro 52,5 del modello maestro da 798 MB); WASM ~6,5 MB | dimensione e qualità per en-it non trovate | Mozilla Hacks 2022 [C] |
| OPUS-MT en-it (Helsinki) | Marian; ONNX per transformers.js, CTranslate2 per Python | BLEU 30,9–31,9 (news), 48,2 (Tatoeba); CT2 int8 ~62 MB | ~130 MB in ONNX per il browser; testo tecnico non misurato | HF [C] |
| Chrome Translator API | modello del browser | 0 MB per l'app | solo Chrome ed Edge desktop: **niente Safari/iPad** | developer.chrome.com [C] |
| WikDict en-it | dizionario da Wiktionary in SQLite | CC BY-SA 4.0 | numero di voci non trovato | github karlb/wikdict-gen [C] |
| IATE | terminologia UE, ~7 M termini in 24 lingue | forte su medicina e scienza | login UE; licenza di ridistribuzione da verificare | iate.europa.eu [C] |
| LTR-DG (Liang 2018) | distrattori come ranking con feature (Random Forest, LambdaMART) | batte le baseline non supervisionate | numeri esatti non letti | ACL W18-0533 [B] |
| Questgen | sense2vec per i distrattori | open source | qualità non dichiarata | [D] |

## Cosa dice la ricerca
- **3 opzioni bastano.** Togliere i distrattori più deboli fino a 3 lascia invariate o quasi difficoltà, discriminazione e affidabilità; toglierli a caso peggiora — Rodriguez 2005, meta-analisi di 27 studi [A] (letta di seconda mano).
- **Negli esami veri metà dei distrattori non funziona:** 52,2% funzionanti, 10,2% mai scelti; più distrattori funzionanti rendono l'item più discriminante — Tarrant 2009, BMC Med Educ [B].
- **Lunghezze omogenee e distrattori plausibili** sono linee guida — Haladyna, Downing & Rodriguez 2002 [C]. Dimensione dell'effetto dell'«opzione più lunga»: non trovata [?].
- **Distrattori numerici:** gli LLM li scrivono validi ma prevedono male gli errori veri degli studenti — Feng 2024 [B]. Nessuno studio trovato sul generare problemi numerici dalle formule di un libro [?].
- **Filtri locali sulle domande:** il filtro con un QA estrattivo non migliora in modo significativo il giudizio umano (155 + 155 item) — Offerijns 2020 [B]. La coerenza di andata e ritorno serve a ripulire i dati sintetici — Alberti 2019 [B]. NLI multilingue: mDeBERTa-xnli, 339 MB quantizzato, ~0,80 su XNLI (italiano non riportato) [C].
- **Filtro dei distrattori «fratelli» anch'essi veri:** nessuno studio trovato. È una lacuna della ricerca [?]: va misurato sul nostro banco.
- **Memoria su iPad:** Safari chiude la scheda in silenzio sotto pressione di memoria; bug WebKit con ONNX/WASM su iOS 26 [D]. Prima di portare un modello nel browser serve una prova su un iPad vero.

## Valutazione
| Leva | Efficacia [livello] | Costo | Peso/token | Rischi |
|---|---|---|---|---|
| 1a. Opzioni 3–4: togliere i distrattori peggiori invece di scartare | [A] Rodriguez; sui nostri dati 24 bocciate su 74 hanno solo il difetto «distrattori»: tetto +9,5 punti | lab 2–3 h, porting ~2 h | 0 token | serve un riconoscitore del distrattore peggiore (oggi LR+ 2,1 sull'italiano); fedeltà alle simulazioni d'esame a 5 opzioni |
| 1b. Distrattori dalla struttura del libro (elenchi, stessa sezione, stessa forma) con filtro «fratelli veri» | [B] Liang 2018; il filtro [?] | lab 4–6 h | 0 | ambiguità di classe: 11 bocciate nel cantiere |
| 1c. Numerici con il modello d'errore (×10, ÷10, inverso, unità) sulla chiave numerica | [B] Feng 2024 (in negativo per gli LLM) | lab 2 h | 0 | solo dove la chiave è un numero con unità |
| 2. Citazione riancorata con BM25 | nessuno studio [?]; i nostri 17 scarti e 10 bocciate | lab 1–2 h | 0 | frase sbagliata scelta: si misura |
| 3. Numeri all'italiana | regola di lingua; 9 bocciate tra numeri e calcoli | 1 h | 0 | — |
| 4. Traduzione EN→IT locale | Bergamot [C]; OPUS-MT BLEU ~31 [C] | lab 2–3 h; browser 1–2 giorni + prova su iPad | 17–130 MB scaricati a richiesta | memoria iOS; dipendenza nuova |
| 5. Verifica locale per saltare il revisore (NLI, QA) | Offerijns: non significativo [B]; AUC 0,64 nostra | — | 339 MB | **scartata per ora** |

## Proposta di fusione
- **Da Rodriguez:** meno opzioni ma buone. Nella pratica la riparazione tiene 3–4 opzioni togliendo le peggiori, invece di scartare la domanda.
- **Da Liang:** ranking dei distrattori con feature universali: tipo, forma, lunghezza, presenza nella fonte, distanza dalla chiave.
- **Da Bergamot/OPUS-MT:** traduzione locale, prima nel laboratorio per misurare la qualità sulle frasi dei nostri libri, poi nel browser solo se regge e se l'iPad la sostiene.
- **Nostro:** il filtro «fratelli veri» (un candidato che il libro afferma come vero nello stesso elenco o nella stessa frase della chiave non è un distrattore), la citazione riancorata con BM25 e i numeri all'italiana.
- **Scartati:** NLI e QA locali (pesanti, effetto non dimostrato) e la Chrome Translator API (assente su iPad).

## Piano e tattiche
1. **Dataset unico** (`test/corpus/lab/`, Python, 0 token): le 455 domande giudicate con verdetto, criteri e note, più pronte e sospese dei 51 giri, con le pagine delle unità.
2. **Leve 1a, 2, 3** nel laboratorio, con la validazione «lascia fuori un libro». Soglie fissate prima: una leva entra se fa +≥ 2 punti di precisione stimata o −≥ 2 punti di scarto, con ≤ 1 buona bocciata in più, su IT ed EN.
3. **Leve 1b e 1c** con le stesse soglie.
4. **Traduzione:** OPUS-MT CT2 contro Argos su 200 frasi dei libri inglesi, misurata dal giudice (~50k token Opus) o con il ritorno EN→IT→EN; poi una prova di Bergamot su iPad vero, che fa l'utente.
5. **Porting in TypeScript** delle leve che passano (FiltroQuiz o cantiere), poi test, cricchetti, CI, Chromium a 360 px, e un giro dei giudici di conferma (~250k Opus).

## Decisioni per l'utente
1. Opzioni nei quiz di pratica: 3–4 ammesse come riparazione (consigliato), con le simulazioni d'esame solo a 5? Oppure 5 sempre?
2. Laboratorio: posso scaricare nel container OPUS-MT CT2 (~62 MB) e WikDict (CC BY-SA) per misurare la traduzione? Solo nel laboratorio, nessuna dipendenza nell'app per ora.
3. Ordine: 1a → 2 → 3 → 1b/1c → 4 (consigliato), oppure prima la traduzione, che sblocca il cantiere sui libri inglesi?

## Fonti
Rodriguez 2005 (sintesi) https://u.osu.edu/cvmofficeofteachingandlearning/2018/02/02/how-many-options-should-a-multiple-choice-question-have-maybe-just-3/ ·
Tarrant 2009 https://link.springer.com/article/10.1186/1472-6920-9-40 · Liang 2018 https://aclanthology.org/W18-0533/ · Ha & Yaneva 2018 https://aclanthology.org/W18-0548/ ·
Feng 2024 https://arxiv.org/abs/2404.02124 · Alhazmi 2024 https://arxiv.org/abs/2402.01512 · Alberti 2019 https://aclanthology.org/P19-1620/ · Offerijns 2020 https://arxiv.org/abs/2010.09598 ·
DisGeM 2024 https://arxiv.org/abs/2409.18263 · Mozilla Hacks 2022 https://hacks.mozilla.org/2022/06/training-efficient-neural-network-models-for-firefox-translations/ ·
https://huggingface.co/Helsinki-NLP/opus-mt-en-it · https://huggingface.co/Xenova/opus-mt-en-it · https://huggingface.co/playto-mt/opus-mt-en-it-ct2 · https://developer.chrome.com/docs/ai/translator-api ·
https://github.com/karlb/wikdict-gen · https://kaikki.org/dictionary/rawdata.html · https://online-help.iate.europa.eu/technical-info/iate-download/ ·
https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7 · https://bugs.webkit.org/show_bug.cgi?id=304810 [D]

## Esito leva 1c + scale (13/12/2026, `test/corpus/lab/leva1c.py`, 0 token)
- **Base onesta:** i dati giudicati sono di prima di `FiltroQuiz.daTogliere` (estremo nullo e doppione in altro ordine). Replicato: recupera da solo +1 (cantiere) e +3 (AI) pronte. La 1c conta solo ciò che aggiunge sopra.
- **Regole (lingua IT/EN e forma):** doppioni sulla stessa posizione di scala (direzione, multipli, proporzionalità, avverbi di grado tolti), formule equivalenti («R = 2f» = «f = R/2» per rapporto), relazioni fuori scala («n2 = 0» quando la corretta e ≥ 2 distrattori confrontano n1 e n2). Al massimo 2 distrattori tolti, mai sotto 3 opzioni.
- **Numeri:** AI 69,8% → 71,1% (+1,3 punti, IC95% 66–76), cantiere +0,0; **0 buone toccate** su 445; scarto invariato. Sotto la soglia (+2): **non entra da sola**, nessun giudice speso.
- **Modello d'errore numerico (M5):** ×10/÷10 nel cantiere 9 distrattori cattivi e 7 buoni (già tolti il 12/12), ×2/÷2 2 e 14; nell'AI nessuna classe citata come cattiva. Delle 103 domande a chiave numerica, 5 sono bocciate per i soli distrattori, e nessuna per un rapporto sbagliato: doppioni, valori fuori scala, unità equivalenti, opzioni non numeriche. Il generatore ×10/÷10/inverso/unità non ha margine sul banco.

## Esito leva D e pacchetto 1c + D (13/12/2026, `test/corpus/lab/levaD.py`, 0 token; scelta A dell'utente)
- **D1 convergenza:** la corretta è l'opzione centrale unica in 43 domande su 117 (37%), contro 23,4 attese a caso (z ≈ 4,5). Togliendo ogni volta il distrattore che la rende centrale si scende a 10 contro 21,6: il segnale si capovolge. **A quota per lotto** (come `LUNGA.quota`: si riparano le più marcate solo fino al livello del caso) si arriva a 28 contro 22,5 (z ≈ 1,3), con 17 domande toccate, di cui 11 buone che passano da 5 a 4 opzioni.
- **D2 accordo:** margine 0 (i 2 casi «un alcol zuccherino» → «Sali» sono del cantiere p3, già coperti dal filtro di numero del 12/12). **D3 ripetizione:** LR+ 2,3, ma 6 buone su 15: non si ripara a 0 token e resta al revisore.
- **Pacchetto B1 → 1c → D1:** cantiere +1,0 punti, AI +1,3 punti sopra FiltroQuiz di oggi. **Sotto la soglia di +2**; scarto invariato.
- **Peso:** `quiz-cervello.js` è a 26.604/26.624 B gzip: ogni porting richiede di alzare il tetto (decisione dell'utente).

## Esito leva 4, traduzione EN→IT locale, prima parte (13/12/2026, `test/corpus/lab/leva4*.py|mjs`, 0 token)
- **Modelli:** pesi originali OPUS-MT en-it (opus-2019-12-04) e it-en (opus-2019-12-18) dal server degli autori (CSC), MD5 = ETag, SHA-256 in `leva4_prepara.py`; licenza **CC BY 4.0** (file nello zip; la scheda HF dice Apache 2.0). Convertiti in CTranslate2 int8 con il convertitore ufficiale: **90,5 MB** ciascuno non compressi (la stima di 62 MB era il pacchetto compresso). I pacchetti CT2 già pronti su HF sono stati scartati: autore senza storia (playto-mt) o `model.bin` mancante (gaudi). WikDict en-it: 83.523 voci, 15,6 MB, CC BY-SA 4.0.
- **Velocità (CPU del container, 4 fili):** 2.866 frasi delle 18 unità inglesi in 193 s (**14,8 frasi/s**).
- **Campione:** 200 frasi del cantiere (100 farmacologia, 100 fisica): 91 frasi delle domande, 55 definizioni, 14 elenchi, 40 candidate.
- **Soglie fissate prima:** R1 chrF2 mediano del ritorno ≥ 60; R2 termine chiave conservato in italiano ≥ 80%; R3 il cantiere sulle frasi tradotte fa ≥ 50% delle domande dell'inglese, e ≥ 70% senza «parole inglesi».
- **R1 passa:** chrF2 mediano **83,4** (IQR 74,3–89,9; farmacologia 82,2, fisica 84,8); 1 frase su 200 sotto 40.
- **R2, misura automatica (WikDict, affini, numeri): 107/136 = 79% → non passa di 0,6 punti.** Audit a mano dello strumento, su positivi e negativi:
  - 22 dei 29 «persi» sono tradotti bene, ma WikDict non ha il composto («onda di impulso», «fronte d'onda», «idrossido di alluminio», MRI → «risonanza magnetica»);
  - 1 chiave è un errore del cantiere («Whenever there»);
  - errori veri: «hearing» sparito, Rarefaction → «rarità», «by heat» → «dal calore», Gauge pressure → «pressione del calibro»;
  - 5 falsi positivi: «Rarefaction» lasciato in inglese 3 volte, «luminous flux» → «flusso più luminoso», «Pantiprazolo».
  - **Conservazione reale: 120–124 su 135 (89–92%)**, a seconda dei casi dubbi («boom sonoro», «Psillium»).
- **R3 passa:**

  | | domande | pronte al filtro | «parole inglesi» |
  |---|---|---|---|
  | farmacologia, inglese | 36 | 0 | 34 |
  | farmacologia, tradotta | 44 | 44 | 0 |
  | fisica, inglese | 55 | 0 | 54 |
  | fisica, tradotta | 58 | 56 | 0 |

  In inglese il revisore AI (L7) deve tradurre 88 domande su 91, a token. Con la traduzione locale non ne deve tradurre nessuna.
- **Difetti visti a campione:** un refuso della traduzione si propaga ai distrattori («Pantiprazolo»); termini rari tradotti male (sopra); distrattori di un'altra categoria («Stitichezza» fra i farmaci), che è un difetto del cantiere già noto e non della traduzione.
- **Limite della misura:** il ritorno misura la coerenza fra due modelli, non la fedeltà; il filtro locale non vede un termine sbagliato. La qualità delle domande italiane si misura solo con il giudice.

## Esito leva 4, seconda parte: giudice Opus cieco (13/12/2026, `test/corpus/lab/leva4_giudice.py`, scelta dell'utente)
- **Lotto:** 40 domande nuove (cantiere sulle frasi tradotte in locale, 20 farmacologia + 20 fisica, prese fra le 100 che passano il filtro) mescolate a 12 controlli del braccio L sui libri inglesi (cantiere, poi traduzione e revisione AI). Stesso brief del passo 3, con un estratto di ±700 caratteri al posto delle pagine. Regola fissata prima: regge se le nuove hanno verdetto 1 ≥ 37% (47% storico − 10 punti) e italiano corretto ≥ 80%.
- **Taratura:** i controlli concordano con il giudizio di prima in 10 casi su 12, quindi vale il riferimento storico del 47%. In questo giro i controlli hanno 6/12 = 50% [25–75].
- **Nuove: 6/40 = 15% [7–29]** (farmacologia 1/20, fisica 5/20); italiano corretto 16/40 = 40%; 0 risposte false. **NON regge.**
- **Cause, per criterio (una domanda può averne più d'una):** italiano 24, distrattori 16, univocità 15, autonomia 5.
  - Traduzione: calchi («rate» → «velocità», «actual» → «attuali», «media» → «mezzi di comunicazione»), inglese rimasto («defecating», «antisecretory», «up-and-down»), refusi che diventano distrattori («Pantiprazolo», «Psillium», «Meticellulosa»), senso alterato («energia prodotta dal calore»).
  - Cantiere, già noti: ambiguità di classe (un farmaco fra gli altri della stessa classe), soggetto o contesto mancante, età nei casi clinici, «Stitichezza» e «Trattamento» fra i farmaci.
- **Tetto con una traduzione perfetta:** le domande bocciate solo per l'italiano sono 9. Con quelle e i distrattori nati da un refuso si arriverebbe al 38–45%: circa quanto il braccio L di oggi (47%). La traduzione locale, nel caso migliore, risparmierebbe i token di L7 senza alzare la precisione; con OPUS-MT base la abbassa di ~30 punti.
- **Lezione di metodo:** il ritorno EN→IT→EN (chrF mediano 83) non vedeva calchi e falsi amici, che sopravvivono al ritorno. Era un cancello necessario, non sufficiente, come era scritto nel limite della misura.
- **Costo:** il giudice ha usato 126k token, contro i ~50k stimati. Il lotto (102k caratteri) e il ragionamento per domanda pesano ~2,5× la mia stima.
- **Decisione dell'utente (13/12): archiviata.** La leva 4 non entra. La traduzione dei libri inglesi resta al revisore AI (L7). Modelli più grandi (opus-mt-tc-big, ~240 MB int8) non hanno senso nel browser dell'iPad. Gli script restano nel laboratorio per una prova futura.
