# Scouting — PWA come artefatto Claude, banco AI con modello Automatico/Manuale e subagenti 1–4 (14/12/2026)

Stato: **decisioni parziali dell'utente (14/12 sera)**:
- D1 = a;
- interventi 1–20 approvati;
- API solo facoltativa;
- D5: misure da dentro l'artefatto, senza chiave API;
- vincolo «funziona bene con Claude Pro».

Poi, sempre il 14/12 sera, **D2 = a, D3 = a, D4 = a**: tutte le decisioni sono prese. Nessun codice dell'app toccato.

## Domanda

Richiesta dell'utente (voce 88 dell'handoff, testuale): «per ora elimina i banchi ai gratuite adesso rendiamo questa pwa un artefatto claude, quindi girerà solo con il nostro motore e i problemi legato al risparmio ai possono venire posticipati e nel banco ai nelle impostazioni piuttosto metti coso le opzioni di selezione modello con una voce automatica oltre che manuale e anche una con utilizzoo di subagent da 1 a 4 massimi. non ti porre più troppi problemi di risparmio ma applicali ove necessario».

Problema per lo studente: oggi con la sola Groq l'app dice «Manca la chiave AI» (guasto di `aPagamento`, `src/07-ia.ts:112`) e Gemini risponde 401. Quindi oggi quiz, spiegazioni, mascotte e revisione delle mappe non hanno un motore affidabile.

Criterio di «fatto»:
- l'app si apre come artefatto Claude privato;
- una domanda di quiz, una spiegazione e una revisione di mappa passano dal motore Claude della pagina (`sample`), senza chiavi;
- nessun riferimento a Groq o Gemini nelle impostazioni;
- banco AI con Automatica/Manuale e subagenti 1–4, salvati e rispettati, verificati da test.

## Già nel progetto

- **Fornitore Claude con chiave API** (`src/su-richiesta/07-aiclaude.ts`, notte 13→14/12). Funzioni:
  - `traduci` (:42): messaggi OpenAI → system + messages;
  - `stretto` (:53): schema JSON stretto;
  - sforzo per ruolo (:20);
  - revisore cieco su un modello diverso (:80);
  - tetto di spesa in dollari (:24).
  Si riusa quasi tutto. Nell'artefatto la chiamata diretta a `api.anthropic.com` è bloccata dal CSP, quindi serve un secondo «trasporto».
- **Gateway unico** `IA.chiedi/testo/json` (`src/07-ia.ts`, 892 righe). Tutte le funzioni AI passano da qui, quindi cambiare il motore significa cambiare un solo file più il chunk, non 15.
- **Decisione 14/12 sera:** niente correzione di `aPagamento`, si passa a questo intervento.
- **Lezione della revisione mappe (voce 88).** `accorcia` (`07-ia.ts:232`) taglia la coda del messaggio più lungo per stare nel budget al minuto di Groq (8.000 token al minuto). Era nato per Groq: con Claude il limite è 256 KiB a chiamata e il taglio diventa inutile e dannoso.

## Il runtime degli artefatti (fonte: server claude-artifacts, contratto 0.2.110, letto oggi) [C]

| Cosa | Nell'artefatto | Effetto sull'app |
|---|---|---|
| Chiedere a Claude | `claude.use("sample")` → `sample(input, {modelTier, model, effort, signal, onText, tools, images, cache})` e `sample.json` | È il motore. Gira sull'**uso del piano Claude di chi guarda**, non in dollari. Al primo invio chiede il consenso. |
| Messaggio di sistema | **Non esiste**: le istruzioni vanno in un primo turno `user` | `traduci` va adattato: il sistema diventa il primo turno utente. |
| Dimensione | 256 KiB di testo a chiamata (~250.000 caratteri) | 11 volte gli 22.000 caratteri di Groq: lotti con più fonte, niente `accorcia`. |
| Modello | `modelTier` quick/default/complex (Haiku/Sonnet/Opus), `"inherit"` = il modello usato in chat; `model` solo se l'utente lo nomina; `effort` low/medium/high; la risposta dice `modelTierApplied`/`modelApplied` | Automatica = livelli per ruolo; Manuale = modello scelto dall'utente. Se il piano non lo consente, l'app lo dice. |
| Parallelo | «A couple of calls run at once for a viewer, a few more wait their turn, and a flood rejects `rate_limited`» | **In volo ne girano davvero circa 2.** Con 4 subagenti, 2 aspettano. |
| Cache | Stessa richiesta entro 5 minuti = risposta ripetuta | «Rigenera» e le rigenerazioni del motore quiz devono passare `cache:false`. |
| Errori | `{code}`: `rate_limited`, `not_granted`, `refused`, `invalid_json`, `upstream_error`… e **mai riprovare in un ciclo** | Il router (riprova, failover fra fornitori) si riduce: un solo tentativo automatico solo per `upstream_error`, il resto lo decide l'utente. |
| Immagini | `{sample:{images:true}}`, JPEG/PNG/WebP/GIF ridotte a ~1,2 MP | «Leggi la mia scrittura» funziona. |
| Rete | `fetch` verso altri host **bloccato**; script solo da CDN elencati | **Drive (GIS + googleapis.com) non funziona**; Groq e Gemini non funzionerebbero comunque. |
| Cornice | `confirm/alert/prompt`, `window.open`, lettura appunti, microfono, service worker, download **bloccati o ignorati** | `confirm` 1 uso, `window.open` 2, `clipboard.readText` 2, `getUserMedia` 1, `SpeechRecognition` 1, service worker 1 (righe nella tabella sotto). |
| Memoria | localStorage e IndexedDB funzionano ma «may be missing or throw»; `db` è la memoria duratura (privata per persona in `data/users/<id>`) | I dati restano nel browser come oggi; il backup va su `db` (al posto di Drive) o via connettore. |
| Connettori | `mcp`: i connettori claude.ai di chi guarda (es. Google Drive) con le sue credenziali | I libri da Drive si leggono con `search_files`/`download_file_content`. Il connettore può rifiutare modifiche a file che non ha creato lui. |
| Voce | `dictation` (parlato → testo) | Sostituisce `SpeechRecognition` della mascotte. Un file audio registrato non si trascrive: Claude non legge audio. |
| App desktop | `desktop`: installabile come app dal Claude desktop | Sul telefono si apre dentro l'app Claude, senza modalità offline. |
| Pubblicazione | da file: ≤ 256 file e 64 MiB per chiamata, 32 MiB per file; pagina ≤ 16 MiB | `dist/` oggi è 33 MB e 323 file: 2 chiamate, oppure fuori `studio/banca` (7 MB) e `anteprima.html` (2 MB). |
| Sconosciuto [?] | WASM sotto il CSP dell'artefatto (Tesseract OCR), worker di pdf.js, persistenza di IndexedDB nell'app Claude per iPhone | Si verifica nel blocco 0, prima di qualsiasi riscrittura. |

## Come lo fanno le app

| App | Soluzione | Punti forti | Punti deboli | Fonte |
|---|---|---|---|---|
| ChatGPT | Selettore Auto / Instant / Thinking (/ Pro): Auto decide per domanda se serve ragionare | Predefinito senza pensieri; chi vuole decide | Criteri del router non pubblici; selettore cambiato 3+ volte in 4 mesi, utenti confusi | TechCrunch 12/08/2025 [D]; the-decoder [D]; TechRadar [D] |
| Cursor | «Auto» con classificatore per richiesta (Balance / Intelligence / Cost) + scelta manuale del modello e sforzo | Il manuale vince sempre; modalità di ottimizzazione esplicita | Auto cambia modello da solo al limite d'uso; i subagenti usano modelli diversi da quello scelto, senza interruttore | docs Cursor Router [C]; forum Cursor 2026 [D] |
| Claude.ai / Claude Code | Selettore di modello + sforzo; subagenti con modello per agente | Trasparenza sul modello usato | Consumo dei limiti non visibile per singola azione | conoscenza di Claude (06/2026) [C] |
| NotebookLM | Nessuna scelta: un solo modello | Zero carico decisionale | Nessun controllo su qualità e costo | conoscenza di Claude [C] |
| Artefatti Claude (`sample`) | `modelTier` + `model` facoltativo + `effort`; ~2 chiamate in volo per persona | Senza chiavi, consenso esplicito, sull'abbonamento | Parallelismo reale basso; niente audio; niente rete esterna | contratto 0.2.110 [C] |

Lettura comune: tutti mettono un **predefinito automatico** e lasciano il **manuale come scelta consapevole**. Il difetto ricorrente è il modello cambiato in silenzio. Da noi la soluzione è mostrare sempre `modelApplied`/`modelTierApplied` («ha risposto Sonnet: il tuo piano non consente Opus qui»).

## Cosa dice la ricerca

- **Predefiniti.** L'opzione predefinita viene scelta molto più spesso delle alternative. Meta-analisi: d ≈ 0,68 su 58 studi, effetto variabile per ambito. → «Automatica» predefinita, «Manuale» a un tocco. — Jachimowicz et al., *Behavioural Public Policy* 2019 [A]
- **Troppe scelte.** La meta-analisi trova effetto medio ≈ 0, ma forte eterogeneità: il sovraccarico compare quando le opzioni sono difficili da confrontare. → 3 modelli + 3 sforzi + 4 subagenti = 36 combinazioni, troppe da mostrare insieme. Vanno in una tendina (regola ⭐ menu a tendina). — Scheibehenne, Greifeneder & Todd, *J Consumer Research* 2010 [A]
- **Più agenti e voto a maggioranza.** Campionare più risposte e votare alza l'accuratezza, e con 15–20 campioni modelli minori raggiungono i maggiori. Il guadagno cresce di meno a ogni agente in più (non ho verificato la curva esatta [?]). → Da 3 subagenti in su il voto ha senso; con 2 è solo un confronto. — Li et al., «More Agents Is All You Need», TMLR 2024, arXiv 2402.05120 [B]
- **Il giudice preferisce sé stesso.** GPT-4, GPT-3.5 e Llama 2 valutano meglio i propri testi, e la preferenza cresce con la capacità di riconoscerli (73,5% di riconoscimento per GPT-4). → Il revisore resta su un **modello diverso** da chi ha scritto, come già fa `07-aiclaude.ts:80`. — Panickssery, Bowman & Feng, NeurIPS 2024, arXiv 2404.13076 [B]
- **Apprendimento:** l'intervento non cambia la didattica (quiz, FSRS, recupero attivo restano uguali). Conta solo la latenza: un quiz che arriva in 2 minuti invece di 6 tiene lo studente nella sessione. Nessuna prova diretta su app di studio [?].

## Valutazione

| Opzione | Efficacia | Costo (ore) | Peso/token | Rischi |
|---|---|---|---|---|
| A. Solo artefatto, PWA spenta | Motore unico, zero chiavi | ~17 h | app.js −8/−12 KB gzip stimati (via router e quote) | Niente offline né installazione su telefono; dati del browser «possono mancare»; Drive da rifare |
| **B. Una sorgente, due uscite** (artefatto con `sample` principale; PWA su Pages con la chiave API Claude già fatta) | Come A, più una copia offline | ~18 h (+1 h di build doppia) | Uguale | Due percorsi da testare: mitigato perché cambia solo il «trasporto» in `AiClaude` |
| C. Lasciare Groq/Gemini come riserva | Più vie | 0 | Router intero | Contro la decisione dell'utente; Groq oggi rotto |

## Proposta di fusione (consigliata: B)

1. **Motore.** `AiClaude` diventa il solo fornitore, con due trasporti:
   - `sample` quando la pagina è un artefatto;
   - la chiave API quando è la PWA su Pages.
   Il gateway `IA` resta il solo punto d'ingresso, quindi nessuna funzione cambia chiamata. Groq, Gemini, quote gratuite, rotazione, `aPagamento` e `accorcia` escono. Chiavi e contatori salvati si ripuliscono in silenzio, come per i ritirati del 13/12.
2. **Banco AI (Altro › Studio e AI › «Motore AI»).** Tre righe e una tendina:
   - **Modello: Automatica** (predefinita). Livello per ruolo:
     - quick: veloce, micro;
     - default: genera, visione, lungo;
     - complex: revisore e seconda prova di una domanda sospesa.
   - **Modello: Manuale.** Tendina con Opus 5.5, Sonnet 5.5, Haiku 5.5 (Fable 5.2 se il piano lo consente) e sforzo basso/medio/alto. Il revisore cieco usa l'altro modello.
   - **Subagenti: 1 · 2 · 3 · 4.** Scritto sotto, a parole: «ne lavorano 2 alla volta, gli altri aspettano il turno».
   - **Stato:** consenso dato/negato, chiamate di oggi, ultimo modello che ha risposto.
3. **Subagenti.** N lavoratori si dividono i lotti della coda quiz, con al massimo 2 chiamate in volo (limite della piattaforma). Da N = 3 in su, sulle sole domande «in dubbio» del revisore votano 3 revisori a maggioranza (Li 2024 [B]). Risparmio solo dove serve: il voto non tocca le domande già pronte.
4. **Cornice:**
   - `window.open` → `<a href>`;
   - `confirm` → `conferma()` dell'app;
   - mascotte → `dictation`;
   - service worker solo fuori dall'artefatto;
   - `{sample:{images:true}}` per la scrittura a mano.
5. **Drive** (D2): backup su `db` privato; libri da Drive via connettore `mcp` in sola lettura.
6. **Misura** (regola dello scarto minimo): il banco Python non può chiamare `sample`, perché `sample` esiste solo nella pagina. Per misurare con Claude serve la chiave API Anthropic nell'ambiente cloud (D5), oppure le misure vere le fa l'utente nell'artefatto.

## Piano e tattiche (stima: 9 sessioni, ~18 h)

Base dei tempi: i 9 blocchi delle Mappe del 14/12 sono durati da 50 a 125 minuti, incluse suite e CI.

| Blocco | Contenuto | Ore | Verifica |
|---|---|---|---|
| 0 | **Prova di fattibilità (passa/non passa).** `dist/` attuale pubblicata come artefatto privato, `sample` dichiarato, emulatore: si apre, chunk, pdf.js, Tesseract/WASM, localStorage/IndexedDB, una chiamata `sample` | 1 | Foto a 360 px, errori JS = 0, tabella di cosa va |
| 1 | Trasporto `sample` in `AiClaude`, sistema → primo turno, codici d'errore, `cache:false` dove serve, `modelTierApplied` | 2 | Contratto con `sample` finto, mutazioni |
| 2 | Via Groq/Gemini: gateway, quote, diagnostica, chiavi, guide, `Dominio.catenaProviderPreferita`, `limiteTesto`, budget del runner; ~25 test del router ritirati o riscritti | 3 | Suite Node + E2E, cricchetti, peso app.js |
| 3 | Banco AI nelle impostazioni (tendina, tutorial in `aiuti`, unslop passate dettagli e movimento) | 2 | E2E impostazioni, a11y, foto 360 px chiaro/scuro |
| 4 | Subagenti: N lavoratori, 2 in volo, voto a 3 sulle domande in dubbio | 2,5 | Test di coda con tempi finti; misura dal vivo (D5) |
| 5 | Cornice: `window.open`, `confirm`, `dictation`, service worker, immagini | 2 | E2E dei percorsi toccati |
| 6 | Drive: backup su `db` + libri via `mcp` (se D2 = a) | 3 | Contratto con connettore finto; prova vera dall'utente |
| 7 | Build `--artefatto`, pubblicazione da file, dichiarazione delle capacità, emulatore, CI | 1,5 | CI sul ramo, emulatore, prestazioni.py |
| 8 | Allineamento finale + handoff | 1 | Tabella ✅/🟡/❌ rifatta |

Token della sessione di lavoro, tarati sul consumo vero di questa sessione cloud (`get_session`, dal 05/12 al 14/12):
- 4,49 miliardi di token letti dalla cache, 57,6 M scritti in cache, 5,9 M d'ingresso, 17,3 M d'uscita;
- 1.592 $ a listino Opus 5.5 su 643 commit, cioè ≈ 2,5 $ a commit;
- un blocco ha 4–5 commit, quindi costa ≈ 10–12 $.

**9 blocchi ≈ 90–110 $ a listino** (con l'abbonamento: consumo dei limiti d'uso). Il 58% del costo è rilettura della cache, cioè contesto lungo: un `/clear` a ogni blocco è il risparmio più grande.

Uso dell'app (piano dell'utente), dato misurato: una revisione di mappa costa 1.918 token in ingresso + 1.149 in uscita (banco b4w, voce 88). Il quiz con Claude si misura nel blocco 4.

## Claude Pro: le spese agentiche (vincolo dell'utente, 14/12 sera)

Fatti:
- con Pro i limiti d'uso sono più bassi di Max e si azzerano a finestre di 5 ore, con un tetto settimanale. Il numero preciso di messaggi non è pubblicato per i modelli attuali [?];
- il livello `complex` può non essere concesso: in quel caso `modelTierApplied` riporta il livello che ha risposto [C].

Regole del «profilo Pro», predefinito:
1. **Automatica sobria.**
   - quick per assistente, mascotte, comandi, micro-spiegazioni;
   - default per generare e rivedere;
   - complex solo se scelto a mano o per la seconda prova di una domanda sospesa.
2. **Poche chiamate grandi invece di tante piccole.** Un lotto = una chiamata che restituisce un array JSON di domande (consiglio esplicito del contratto di `sample`). Il revisore lavora per lotto, non per domanda. Niente `tools` (ogni giro è una richiesta in più).
3. **Subagenti.** Predefinito 1 con Pro. Il voto a 3 riguarda solo le domande in dubbio (D3).
4. **Cache.** Per le risposte stabili (spiegazione della stessa domanda, revisione di una mappa invariata) `cache:{gcTime: 24 h}`, così una ripetizione costa 0. `cache:false` solo per «Rigenera».
5. **Contatore e tetto.**
   - L'app conta chiamate e token stimati (caratteri/4) per finestra di 5 ore e per settimana. L'utente può fissare un tetto («al massimo N chiamate ogni 5 ore»).
   - Prima di un lavoro grande l'app mostra la stima, per esempio «200 domande ≈ 20 lotti + 20 revisioni ≈ 40–44 chiamate».
   - Al primo `rate_limited` con `reason:"usage_limit"` registra il totale della finestra come limite osservato: la stima si tara da sola.
6. **La coda persistente fa il resto.** Su `usage_limit` la coda quiz si ferma e riprende quando l'utente riapre l'app, dopo l'azzeramento. Mai tentativi in ciclo, come vuole il contratto.

Banco AI: riga «Piano: Pro · Max», che cambia solo i predefiniti dei punti 1 e 3.

## Decisioni per l'utente

- **D1. Dove vive l'app.**
  - (a, consigliata) Una sorgente, due uscite: artefatto con il motore della pagina + PWA su Pages con la chiave API Claude (offline e installabile sul telefono);
  - (b) solo artefatto.
- **D2. Drive nell'artefatto.**
  - (a, consigliata) Backup su `db` privato + libri da Drive col connettore in sola lettura;
  - (b) tutto col connettore;
  - (c) niente Drive nell'artefatto.
- **D3. Cosa fanno i subagenti.**
  - (a, consigliata) Si dividono i lotti, e da 3 in su votano a maggioranza sulle sole domande in dubbio;
  - (b) solo velocità;
  - (c) solo voto.
- **D4. Lezioni registrate (Whisper via Groq).**
  - (a, consigliata) Restano dettatura dal vivo (`dictation`) e trascrizione dal telefono incollata; la trascrizione dei file audio esce;
  - (b) Groq tenuto solo per l'audio.
- **D5. Misure.**
  - (a, consigliata) Chiave API Anthropic come credenziale dell'ambiente cloud, solo per il banco, con tetto di spesa (stima: ~1–3 $ a giro di banco);
  - (b) misure solo dall'utente nell'artefatto.

## Esito del blocco 0 (14/12/2026, ~20:45–21:00 UTC): PASSA

Prova fatta con la `dist/` attuale (build del commit `dfdea80`), senza riscritture, in due posti:
- **emulatore** del visore artefatti (contratto 0.2.110, Chromium, 1200 px e 390 px);
- **artefatto privato vero**: «Il mio calendario (prova artefatto)», slug `c93d8ce0-dab7-4d8d-8128-3fb7f78b11fe`, con `sample` e `db` dichiarati.

Pubblicati 92 file (17 MB) in una chiamata, senza `studio/banca` (15 MB, 12 file) né `anteprima.html`. Con la banca restano comunque sotto i limiti (≤ 256 file, 64 MiB): basta una chiamata.

| Cosa | Esito | Dato misurato | Cosa serve |
|---|---|---|---|
| Apertura | ❌ → ✅ | La guardia anti-clickjacking `src/00-cornice.ts:6` ferma tutto: l'artefatto è sempre dentro un iframe. Spenta nella copia di prova, l'app si apre (Oggi, barra in basso a 390 px) | Build `--artefatto` senza guardia (nuovo intervento 21) |
| Chunk su richiesta | ✅ | `mappe.js` 4 ms, `ocr-pdf.js` 2 ms, caricati con `caricaChunk` | Nulla |
| pdf.js + worker | ✅ | PDF di prova aperto, testo estratto, 86 ms | Nulla |
| WebAssembly | ✅ | Modulo minimo istanziato; il motore di Tesseract si avvia | Nulla |
| Tesseract OCR | 🟡 | Il servizio rifiuta `.gz`, `.bin`, `.traineddata` e `.data` (415 nell'emulatore, 400 alla pubblicazione: «rinominare non converte»). Con la lingua messa nella cache IndexedDB di Tesseract (`keyval-store`), «HELLO 2026» viene riconosciuto in 1,35 s | Lingue convertite in un tipo servito (base64 in `.js`, circa 6,2 MB per ita + eng) e caricate nella cache prima di `createWorker` (nuovo intervento 22) |
| localStorage | ✅ | Scrittura e lettura | Nulla |
| IndexedDB | ✅ | Apertura, scrittura e lettura. **iPhone** (app Claude 1.261209.19, iOS 18.7): il contatore delle visite sale 1 → 3 → 4 in 4 minuti, sia in IndexedDB sia in localStorage, quindi i dati restano fra un'apertura e l'altra. Non è misurato se durano giorni: WebKit può cancellare i dati scritti dagli script dopo 7 giorni senza visite [?] | Backup su `db` (D2) come rete di sicurezza |
| Service worker | – | 0 registrazioni nel frame (bloccato, come previsto) | Intervento 18 |
| Google (GIS) | ❌ previsto | `accounts.google.com/gsi/client` bloccato dal CSP | D2 (connettore `mcp` + `db`) |
| CSP del `<meta>` dell'app | ✅ | Convive con quello dell'artefatto, nessun conflitto | Nella build artefatto si sfoltisce |
| `sample`: presenza e consenso | ✅ | `claude.use("sample")` presente. Il primo invio apre «Allow use of Claude». Risposta con `text`, `truncated` e `modelTierApplied`. `limits()` = `maxPromptBytes` 262.144, `tools.maxCount` 16, livelli default/complex/quick/inherit | Nulla |
| `sample`: modello vero | ✅ | Nell'emulatore nessun modello gira («canned completion»). **Nell'artefatto vero** (3 giri dall'iPhone, 21:18–21:22 UTC, letti con `db_list` su `prove`):
- 11 chiamate su 12 riuscite;
- 1 `upstream_error` su quick, dopo 10,3 s;
- tempi a domanda corta: quick 683/811 ms, default 743/785/933 ms, complex 1.866/2.012/2.876 ms, `sample.json` 545/546/682 ms;
- `complex` concesso dal piano, `modelTierApplied` sempre uguale al livello chiesto;
- `modelApplied` sempre `null` quando si chiede solo il livello, e il modello non sa dire la propria versione;
- `sample.json` ha restituito l'oggetto esatto 3 volte su 3. | Un solo nuovo tentativo automatico, solo su `upstream_error`. Il banco AI mostra il **livello** (Veloce/Standard/Avanzato), non il nome del modello. Il nome compare solo in Manuale, se `modelApplied` lo riporta: da verificare nel blocco 1 |
| Tipi di file serviti | dato | html, css, js/mjs/wasm, csv/json/md/txt/xml/webmanifest, immagini, woff/woff2/ttf/otf, mp3/mp4/ogg/wav/webm, pdf. Nomi che iniziano con `_` riservati | `LICENSE` senza estensione → `.txt` |
| `<meta name="claude:search">` | dato | Richiesto dal servizio per ogni pagina | In `index.html` della build artefatto |

Trappola trovata e corretta: `build.mjs` usava il `tsc` globale del cloud (6.0.2), più nuovo della versione fissata (5.6.3), e la build falliva con 2 errori di tipo. Ora usa prima `node_modules/.bin/tsc`.

Interventi nuovi da aggiungere alla tabella di allineamento (blocco 7):
- **21:** guardia `00-cornice.ts`, spenta solo nella build `--artefatto`;
- **22:** lingue di Tesseract in un tipo servito, precaricate nella cache.

Costo del blocco 0: circa 20 minuti; nessun token del piano dell'utente (l'emulatore non chiama modelli).

## Fonti

- Contratto runtime artefatti 0.2.110: `describe_capabilities` (sample, mcp, db) e guida «pages» del server claude-artifacts, letti il 14/12/2026 [C]
- https://cursor.com/docs/cursor-router [C]; https://forum.cursor.com/t/model-keeps-switching-away-from-auto/162720 [D]
- https://techcrunch.com/2025/08/12/chatgpts-model-picker-is-back-and-its-complicated [D]; https://the-decoder.com/chatgpt-users-can-now-toggle-auto-fast-and-thinking-modes-for-more-control-over-gpt-5/ [D]
- Li et al. 2024, https://arxiv.org/abs/2402.05120 [B]
- Panickssery, Bowman, Feng 2024, https://arxiv.org/abs/2404.13076 [B]
- Jachimowicz et al. 2019, «When and why defaults influence decisions: a meta-analysis of default effects», *Behavioural Public Policy* [A]
- Scheibehenne, Greifeneder, Todd 2010, «Can there ever be too many options? A meta-analytic review of choice overload», *J Consumer Research* [A]

## Tabella di allineamento (regola ⭐, da confermare intervento per intervento)

Assi: D = collegamento al motore nuovo, F = flusso, I = interfaccia.

| # | Strumento | file:riga | D | F | I | Intervento |
|---|---|---|---|---|---|---|
| 1 | Gateway IA | `src/07-ia.ts:39` PROVS, `:112` aPagamento, `:232` accorcia, `:650` invia | ❌ | ❌ | – | Un solo fornitore Claude, via router/quote/rotazione/accorcia |
| 2 | Fornitore Claude | `src/su-richiesta/07-aiclaude.ts:16` MODELLI, `:76` invia, `:116` campo | 🟡 | 🟡 | 🟡 | Secondo trasporto `sample`; il campo chiave diventa «Motore AI» |
| 3 | Impostazioni › Spiegazioni AI | `src/07-spiegazioni.ts:27` chiave groq, `:194` posto Claude, `:211` sez-ai | ❌ | ❌ | ❌ | Sezione «Motore AI» (banco), via chiavi gratuite e import chiave-ai.json Groq |
| 4 | Pilota impostazioni | `src/su-richiesta/07-setpilota.ts:28` riassunto «chiave salvata» | ❌ | ✅ | 🟡 | Riassunto «Automatica · 2 subagenti» |
| 5 | Coda quiz, guida chiavi e diagnostica | `src/su-richiesta/07-codaquizui.ts:45`, `:117` | ❌ | 🟡 | ❌ | Via guida Groq/Gemini; riga «Sonnet · 2 subagenti · 1 in coda» |
| 6 | Runner quiz | `src/su-richiesta/07-codaquizrunner.ts:384` profilo Groq | ❌ | ❌ | – | Budget Claude (256 KiB); pool di N lavoratori, 2 in volo |
| 7 | Cervello quiz | `src/su-richiesta/07-cervelloquiz.ts:488` fonte per lotto | 🟡 | 🟡 | – | Finestre più grandi; voto a 3 sulle in dubbio (D3) |
| 8 | CreaQuiz | `src/07-creaquiz.ts:40` limiteTesto con IA.gemini; `:551` prompt per chatbot esterno | ❌ | 🟡 | ✅ | Limite dal motore; il prompt manuale resta (0 token) |
| 9 | Dominio | `src/07-dominio.ts:49-57` catenaProviderPreferita, modelliConsigliati | ❌ | – | – | Dati morti: via |
| 10 | Quote UI | `src/su-richiesta/07-quoteui.ts:3` | ❌ | ❌ | ❌ | Via (o stato del consenso e `rate_limited`) |
| 11 | Profili AI (prompt per chatbot esterni) | `src/su-richiesta/07-profiliai.ts:32` | ✅ | ✅ | ✅ | Nessuno |
| 12 | Audio lezioni | `src/su-richiesta/07-audio.ts:17` Whisper Groq, `:151` getUserMedia | ❌ | ❌ | ❌ | D4 |
| 13 | Mascotte, voce | `src/su-richiesta/07-mascotte.ts:182` SpeechRecognition | ❌ | 🟡 | ✅ | `dictation` |
| 14 | Mascotte e assistente, prompt di sistema | `src/su-richiesta/07-mascotte.ts:138,168`, `src/su-richiesta/07-assistenteai.ts:111` | 🟡 | ✅ | ✅ | Sistema → primo turno utente (nel trasporto, 0 modifiche qui) |
| 15 | Revisione mappe | `src/su-richiesta/07-mapperevisione.ts:159` | 🟡 | ✅ | ✅ | Sistema → primo turno; niente più taglio di `accorcia` |
| 16 | Drive | `src/06-drive.ts:117` GIS, `:157` api, `:466` window.open | ❌ | ❌ | 🟡 | D2 |
| 17 | File di studio esterni | `src/07-studio.ts:359` window.open | – | 🟡 | 🟡 | `<a href>` |
| 18 | Service worker | `src/09-main.ts:468` | – | 🟡 | – | Solo fuori dall'artefatto |
| 19 | Chiave Claude: incolla/elimina | `src/su-richiesta/07-aiclaude.ts:124` readText, `:130` confirm | 🟡 | ❌ | 🟡 | Solo nella PWA (D1); `conferma()` dell'app |
| 20 | Diagnostica gateway | `src/07-ia.ts:435` rigaDiagnostica | ❌ | 🟡 | 🟡 | Riga sui codici di `sample` |
