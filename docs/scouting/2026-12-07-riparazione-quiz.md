# Scouting — Riparazione mirata delle domande bocciate dal Cervello (07/12/2026)

## Domanda
Oggi il Cervello (`src/su-richiesta/07-cervelloquiz.ts`) scarta ogni domanda bocciata e la **rigenera da zero**. Una rigenerazione rimanda le fonti intere in tre chiamate: scrittura, revisore cieco e revisore delle correzioni. La proposta è mandare le bocciate **riparabili** a **una sola patch AI in batch per giro**, che restituisce solo i campi da cambiare, e poi ricontrollarle.

Criterio di fatto proposto dall'utente:
- token per domanda pronta −30% (MisuraQuiz);
- rifiuti del revisore non in aumento.

## Già nel progetto
- **P0-C della coda, formato quiz-v4 (4 opzioni):** patch per campi autorizzati, al massimo 3 tentativi, poi `da_rivedere`. Si trova in `07-codaquizrunner.ts:274-288` e in `CodaQuizQualita.promptCorrezione/applicaCorrezioni` (`07-codaquizqualita.ts`), che usa `DiagnosiQuiz.pianoPatch / leggiPatch / applicaPatch` (`07-diagnosiquiz.ts:123-206`). Collaudata con Playwright il 23/11 («patch a singolo campo, terzo fallimento da_rivedere»).
  **Limite:** `valoreValido` accetta solo `opzioni` di lunghezza 4 e `spiegazioneDistrattori` di lunghezza 3 (`07-diagnosiquiz.ts:146-150`). Le domande del Cervello hanno 5 opzioni e 4 «ew», quindi oggi la patch le rifiuterebbe tutte.
- **Correzioni locali a zero token** dentro `controlla()` (`07-creaquiz.ts:95-128`): `Locale.accorciaCorretta`, `Locale.digitabili`, `Locale.citazioneVera`. Sono il livello 1 della scala proposta e restano.
- **Cervello:** `gruppo()` (`07-cervelloquiz.ts:164-211`) esegue scrittura, `controlla`, quota della «corretta lunga», revisore cieco e revisore delle correzioni. Le bocciate locali finiscono in `scartate`; quelle del revisore in `sospese`, poi in `daRivedere` o nel feedback del giro dopo (`crea`, :247-258). Nella coda (`daPagine`, :387) c'è **un solo giro per lotto**, e così anche in `crea` con `lotto: true` (:247).
- **Misure.** `MisuraQuiz` è `{ fase, caratteri }` e conta **solo i caratteri del prompt** (`07-creaquiz.ts:22`, `chiediMisurato` :70). Mancano:
  - l'output;
  - il legame con le domande pronte;
  - il motivo dello scarto.

  Nel percorso della coda (`daPagine`) le misure **non vengono salvate**: `misure: []` resta locale. **Oggi il «−30% token per domanda pronta» non si può misurare.**
- **Regola R07, passo 3:** «Per un errore correggibile del quiz, **rigenera solo la domanda coinvolta** attraverso il router AI». La patch è una deroga a questa regola: va scritta in R07, nel repository (`docs/METODO-QUALITA-CODA.md`) e su Drive.
- **Pesi** (build del 07/12, gzip -9):
  - `quiz-cervello.js`: 10.875 B su un tetto di 12.288. **Margine 1.413 B.**
  - `strumenti-quiz.js`, che contiene DiagnosiQuiz: 101.720 B su 102.400. **Margine 680 B.**
  - Il tetto viene da `test/prestazioni.py:74` e da CONSTRAINTS.md:68.
- **Dato storico:** nella simulazione di Psichiatria del 05/12, 77 dei 123 scarti locali erano «corretta più lunga», prima che la soglia diventasse «marcata». Dopo quella modifica non esiste una misura con AI vera; nell'handoff, «Compito 6» è ancora aperto.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Kahoot AI | Rigenera il lotto, poi deseleziona o modifica a mano | Semplice | Nessuna riparazione mirata | [support.kahoot.com, 2025](https://support.kahoot.com/hc/en-us/articles/40988856361747) [C] |
| Wayground (ex Quizizz) | «AI Actions» per domanda: correggi grammatica, semplifica, «sostituisci con una simile» | Modifica mirata **e** rigenerazione singola | Le avvia l'utente; nessun verificatore | [help.wayground.com](https://help.wayground.com/support/solutions/articles/158000405099) [C] |
| Adobe Learning Manager | Rigenera il quiz della lezione, poi modifica a mano | — | Nessuna riparazione automatica | [experienceleague.adobe.com](https://experienceleague.adobe.com/en/docs/learning-manager/using/authors/alm-content-composer/create-course/review-edit-quiz) [C] |
| Quizgecko, Conker | Solo modifica manuale | Controllo dell'utente | — | [quizgecko.com/help](https://quizgecko.com/help/editing-your-course) [C], [controlaltachieve 2023](https://www.controlaltachieve.com/2023/12/edtech-cool-tool-conker.html) [D] |
| MCQG-SRefine (ricerca, domande stile USMLE) | Critica, correzione e confronto in ciclo | Gli esperti preferiscono le domande raffinate nel 72,5% dei casi (17,5% contro) | Gli autori: «nessuna garanzia che critica e correzione siano corrette»; nessun dato sui token | [arXiv 2410.13191, NAACL 2025](https://arxiv.org/abs/2410.13191) [B] |

Nessun prodotto trovato ripara in automatico con un verificatore. Tutti rigenerano o lasciano la modifica all'utente. Se funziona, sarebbe una cosa che hanno solo nell'app.

## Cosa dice la ricerca
- **Correggere funziona quando il segnale viene da fuori.** Se il segnale è un controllo deterministico (test, strumenti), la correzione funziona. Se viene dallo stesso modello, interrogato con un prompt, no. — Kamoi et al., TACL 2024, rassegna ([arXiv 2406.01297](https://arxiv.org/abs/2406.01297)) [A]; CRITIC, ICLR 2024 ([arXiv 2305.11738](https://arxiv.org/abs/2305.11738)) [B].
- **Senza segnale esterno si peggiora.** Su GSM8K GPT-4 scende da 95,5 a 89,0. — Huang et al., ICLR 2024 ([arXiv 2310.01798](https://arxiv.org/abs/2310.01798)) [B].
- **A parità di budget, riparare non batte rigenerare.** Su codice, rigenerare da zero dà un tasso di successo uguale o migliore. La riparazione vince solo con un feedback di qualità alta, da un modello più forte o da una persona. — Olausson et al., ICLR 2024 ([arXiv 2306.09896](https://arxiv.org/abs/2306.09896)) [B].
- **Le riparazioni introducono difetti nuovi.** Le revisioni fatte da un LLM sistemano il difetto mirato, ma aggiungono distrattori implausibili e più risposte corrette. — BenchMarker, ACL 2026 ([arXiv 2602.06221](https://arxiv.org/abs/2602.06221)) [B]. In una rassegna secondaria, il 56–68% degli item rivisti ha difetti nuovi. — Moore & Diana 2026 [D, numero non verificato sul testo originale].
- **Le regole trovano i difetti di scrittura meglio dell'LLM:** 91% contro 79% di GPT-4. — Moore et al. 2023 ([arXiv 2307.08161](https://arxiv.org/abs/2307.08161)) [B]. «Più di una risposta corretta» resta il difetto più difficile da rilevare. — SAQUET 2024 ([arXiv 2405.20529](https://arxiv.org/abs/2405.20529)) [B].
- **Perché conta anche per lo studente.** I difetti di scrittura spostano la difficoltà da 0 a 15 punti; con loro il 10–15% dei bocciati sarebbe stato promosso. — Downing 2005 [B]. I difetti penalizzano gli studenti migliori. — Tarrant & Ware 2008 [B]. Una domanda sbagliata o ambigua in un quiz di recupero **insegna l'errore**: è l'effetto della falsa informazione nel testing. — Roediger & Marsh 2005 [A]. Riparare male costa più che scartare.
- **Formato della patch:** per campo, non diff testuali. I diff a righe falliscono più spesso. — Aider, documentazione [C]; Cursor 2024 [C/D].

> **Lezioncina: verificatore esterno contro interno.** Pensa alla diagnosi differenziale. Se il controllo è un esame di laboratorio (deterministico, indipendente da chi ha fatto l'ipotesi), correggere la diagnosi su quel risultato è affidabile. Se il «controllo» è lo stesso clinico che rilegge la propria cartella, tende a confermarsi. Il nostro revisore cieco sta a metà strada: è un modello diverso che risolve la domanda senza conoscere la risposta. È più esterno di un'autocritica, ma non è un esame di laboratorio. Per questo la ricerca regge la patch sui difetti di **forma** [A/B] e solo debolmente quella sui difetti di **sostanza** [B, risultati contrastanti].

## Valutazione

### Modello dei costi
Script riproducibile nella sezione «Fonti». Le ipotesi:
- italiano ≈ 3,8 caratteri per token;
- lotto da 6 domande;
- output di scrittura ≈ 585 token per domanda;
- prompt del Cervello ≈ 3.500 caratteri;
- «già presenti» ≤ 1.500 caratteri.

Costo di una domanda **candidata** (scrittura + revisore + revisore delle correzioni, diviso 6):
- **C ≈ 4.360 token** con fonti da 22.000 caratteri (Groq, OpenRouter);
- **C ≈ 17.250 token** con fonti da 120.000 caratteri (Gemini).

Costo di una domanda **riparata** (patch con la pagina citata + mini-revisione cieca sulle pagine citate): **R ≈ 3.600 token**.

Con p = resa (pronte/candidate), r = 1 − p, f = quota di bocciate riparabili, s = successo della patch:

`token per pronta: rigenera = C/p · ripara = (C + r·f·R)/(p + r·f·s)` · **tetto del risparmio = r·f·s/(p + r·f·s)**

| p | f | s | Groq/OR: delta | Gemini: delta | Tetto |
|---|---|---|---|---|---|
| 0,6 | 0,6 | 0,7 | −6% | −18% | −22% |
| 0,5 | 0,6 | 0,7 | −12% | −25% | −30% |
| 0,4 | 0,7 | 0,7 | −22% | −37% | −42% |
| 0,5 | 0,8 | 0,8 | −19% | −34% | −39% |

**Conclusione del modello.** Il −30% **non è garantito**. Dipende dalla resa p e dalla quota riparabile f, che oggi nessuno ha misurato con un'AI vera. Con p ≥ 0,6 è irraggiungibile anche con una patch gratuita. Con fonti piccole (Groq) la patch risparmia poco, perché R ≈ 0,8·C: il grosso del costo di R è la nuova revisione.

**Leva indipendente trovata durante l'analisi.** Il revisore delle correzioni (`07-cervelloquiz.ts:113-116`) rimanda **tutte** le fonti, ma verifica solo citazioni, passaggi e motivi. Se riceve solo le pagine citate, C scende del 6% con Groq e del **27%** con Gemini, a qualunque resa. Rischio: un passaggio preso da una pagina non citata viene bocciato. Va misurato con il tasso di rifiuto.

### Opzioni
| Opzione | Efficacia [livello] | Costo (ore/righe) | Peso/token | Rischi |
|---|---|---|---|---|
| **0. Misura** (MisuraQuiz con output, motivo, pronte; salvata anche in `daPagine`) | Prerequisito: senza misura il criterio non si verifica (R07, passo 1) | ~1 h, ~40 righe + 1 test | +~150 B nel chunk cervello | Nessuno |
| **A. Patch solo sulla forma**: corretta lunga, corretta dentro un distrattore, opzioni uguali, «ew» o passi mancanti, 5 opzioni | Verificatore deterministico [A/B] | ~3 h, ~90 righe + 2 E2E | ~1,0–1,3 KB nel chunk cervello (margine 1,4 KB) | Difetti nuovi introdotti dalla patch: li fermano `controlla` e il revisore cieco |
| **B. Patch anche sulla sostanza**: ambigua, «vaga», risposta diversa del revisore | Contrastante [B]: riparare ≈ rigenerare (Olausson); rischio di difetti nuovi (BenchMarker) | +1 h, +20 righe | Uguale | Una domanda ambigua «aggiustata» che passa il revisore per caso insegna l'errore |
| **C. Revisore delle correzioni sulle sole pagine citate** | Risparmio deterministico (−6%/−27% su C) [modello] | ~1 h, ~15 righe + 1 test | ~0 B | Più rifiuti se la spiegazione usa pagine non citate |
| **D. Status quo** (rigenera) | Già misurato in E2E | 0 | — | Costo pieno |

## Proposta di fusione
1. **Prima la misura (0).** Si estende `MisuraQuiz` con `{ fase, caratteri, uscita, pronte?, motivi? }`, senza creare un secondo registro. Le misure si salvano anche nel percorso della coda. Poi si fa una **baseline** su una prova fissa (R07, passo 1), con un'AI vera e la chiave dell'utente.
2. **Patch solo sulla forma (A)**, in un batch per giro:
   - nella patch va solo la **pagina citata**, non le fonti intere;
   - i campi autorizzati per motivo: `o` + `ew` per lunghezza, contenimento e opzioni uguali; `ew` per i perché mancanti; `e` per i passi corti;
   - poi la domanda **intera** ripassa da `controlla` e dal revisore cieco, sulle pagine citate.

   **Si riusa DiagnosiQuiz (⭐ allineamento)**: `leggiPatch` così com'è; `applicaPatch` riceve un validatore di valori, così le 5 opzioni e le 4 «ew» del Cervello passano dallo stesso meccanismo. Spesa prevista: ~100 B in `strumenti-quiz.js`. La tabella motivo → campi del Cervello sta in `quiz-cervello.js`. Una sola patch per domanda: se fallisce si rigenera come oggi (livello 3).
3. **Sostanza (B) solo come prova A/B dopo la baseline:** metà delle bocciate per ambiguità si ripara, metà si rigenera; si confrontano il tasso di rifiuto del revisore e i token. Si adotta solo se è migliore su entrambi.
4. **Opzione C nello stesso intervento.** È la leva che porta più vicino al −30% con Gemini indipendentemente dalla resa, e costa ~0 B.
5. **Scarti fissi** (tua lista, confermata): doppioni, testo mancante, tipo sconosciuto, citazione non trovata.

## Piano e tattiche
1. **Misure.** `MisuraQuiz` estesa; `chiediMisurato` registra `JSON.stringify(r.j).length` come uscita, un'approssimazione che non conta il retry JSON del router; `daPagine` restituisce le misure e il runner le salva nel checkpoint. Test: misure presenti e somma coerente, con il mock.
2. **DiagnosiQuiz.** `applicaPatch(qs, patch, autorizzate, valido?)`. Test Node sui valori a 5 e a 4 opzioni, perché P0-C non deve cambiare.
3. **Cervello.** `ripara(c, bocciate)` in `gruppo()`: una chiamata con fase `'ripara'`, poi `controlla` e il revisore sulle pagine citate. `mock_cervello.py` risponde anche alla fase di patch. E2E `riparazione_quiz.py`:
   - una domanda «corretta lunga» viene riparata e diventa pronta, con una chiamata di scrittura in meno;
   - una patch che tocca campi non autorizzati viene rifiutata;
   - un doppione viene scartato senza patch.

   Prova di mutazione: senza la riparazione, il conteggio delle chiamate torna quello di oggi.
4. **Opzione C.** Il revisore delle correzioni riceve le pagine citate. Test: il prompt non contiene pagine non citate.
5. **R07, passo 3** aggiornato nel repository e su Drive (`regole-drive.py`, riga in «Da riportare sul PC»).
6. **Verifica.** Suite completa, Chromium (Crea quiz con il mock: percorso e conteggio delle chiamate), CI verde, merge solo con il tuo ok.
7. **Baseline e misura con AI vera**, sul PC o con una chiave in sessione: stessa prova prima e dopo; criterio −30% token per pronta e rifiuti del revisore ≤ baseline.

## Decisioni dell'utente (07/12)
1. **Prima la misura** (0), poi la baseline, poi la patch.
2. **Perimetro: solo forma** (A). La sostanza (B) si rigenera come oggi e potrà avere una prova A/B solo dopo la baseline.
3. **Opzione C inclusa** nell'intervento.
4. **Baseline con chiave in questa sessione**: Gemini, nell'ambiente personale «il-mio-calendario» (non nel Default), tramite il proxy. Verifica: `GET /v1beta/openai/models` → 200.

## Fonti
- Kamoi et al. 2024, TACL — https://arxiv.org/abs/2406.01297 [A]
- Huang et al. 2024, ICLR — https://arxiv.org/abs/2310.01798 [B]
- Gou et al. (CRITIC) 2024, ICLR — https://arxiv.org/abs/2305.11738 [B]
- Olausson et al. 2024, ICLR — https://arxiv.org/abs/2306.09896 [B]
- Yao et al. (MCQG-SRefine) 2025, NAACL — https://arxiv.org/abs/2410.13191 [B]
- Balepur et al. (BenchMarker) 2026, ACL — https://arxiv.org/abs/2602.06221 [B]
- Moore et al. 2023 — https://arxiv.org/abs/2307.08161 [B]; SAQUET 2024 — https://arxiv.org/abs/2405.20529 [B]
- Moore & Diana 2026, rassegna — https://arxiv.org/pdf/2610.04267 [D: numeri non verificati sul testo originale]
- Downing 2005, Adv Health Sci Educ [B]; Tarrant & Ware 2008, Med Educ [B]; Roediger & Marsh 2005, JEP:LMC [A]
- Aider, formati di modifica — https://aider.chat/docs/more/edit-formats.html [C]; Cursor, «Instant apply» 2024 [C/D]
- Limite: il fetch diretto di arxiv.org, PMC e ACL era bloccato dalla rete della sessione, quindi i numeri vengono dagli abstract e dagli estratti di ricerca.
- Modello dei costi: script Python nella sessione del 07/12; i parametri sono nella sezione «Valutazione».

## Stato al 07/12 sera e progetto esecutivo delle fasi A e C
**Fatto:** fase 0, commit 7c4280f…957c647:
- `MisuraQuiz` con `uscita`, `tokIn`/`tokOut` veri, `ms` e voce `esito` per giro (`candidate`, `revisionate`, `pronte`, `motivi` per classe);
- tabella unica `CLASSI` in `07-cervelloquiz.ts`;
- test `test/misura_quiz.py`;
- strumento `docs/simulazioni/misura_riparazione_ai.py`.

**Router** (78346ae): fallback su flash e 503 di sovraccarico dichiarato; test `test/router_sovraccarico.py`.

**Prova di fumo con Gemini vero, n = 1:** 5 chiamate, 21.026 token, 14 candidate, 6 revisionate, 2 pronte su 6, ≈ 10.500 token per pronta.

**Baseline in corso** sul router corretto: `baseline-78346ae`, 9 run.

**Progetto della fase A (patch di forma), deciso sul codice.** È migliore delle due varianti della scheda: nessuna revisione in più.
1. In `gruppo()` l'ordine diventa:
   - scrivi → `controlla` → **ripara** → `controlla` sulle riparate → revisore cieco su sane + riparate (**una sola chiamata**) → revisore delle correzioni.
   - Così R ≈ costo della sola patch (~1.400 token) invece di 3.600.
2. **Riparabili:** domande i cui problemi ricadono tutti nelle classi `lunga`, `contenuta`, `uguali`, `ew`, `passi`, `opzioni` (`CLASSI`).
   - Le classi del revisore e `doppione`, `citazione`, `testo`, `tipo`, `fill` restano scarti.
3. **Una chiamata `chiediMisurato(…, 'ripara')` per giro.** Per ogni domanda manda: indice, domanda, campi attuali, problemi e le sole pagine `[[…]]` che contengono le sue citazioni. Risposta: `{"patch":[{"i","o"?,"ew"?,"e"?}]}`.
   - Campi autorizzati: `o`+`ew` per `lunga`/`contenuta`/`uguali`/`opzioni`, `ew` per `ew`, `e` per `passi`.
   - La corretta resta `o[0]`: la patch non può spostarla. Il controllo è che `o[0]` normalizzato non cambi di significato; se la patch lo cambia, viene rifiutata.
4. **Applicazione:** `DiagnosiQuiz.applicaPatch(qs, patch, autorizzate, valido?)` con un validatore opzionale per il formato a 5 opzioni e 4 `ew`.
   - Costo: ~100 B in `strumenti-quiz.js`, dove il margine è 656 B.
   - Prima verificare che `strumenti-quiz.js` sia già caricato quando gira il Cervello (`caricaStrumentiQuiz`).
5. **Misura:** l'`esito` aggiunge `riparate` (mandate alla patch) e `riuscite` (passate a `controlla` dopo la patch).
6. **Peso:** `quiz-cervello.js` è a 11.271 B su 12.288, margine ~1.000 B. Scrivere compatto, con la tabella dei campi derivata da `CLASSI`.

**Fase C:** il revisore delle correzioni (`revisiona`, seconda chiamata) riceve solo le pagine `[[…]]` che contengono le citazioni delle domande in esame. Se nessuna pagina corrisponde, riceve tutte le fonti come oggi.

**Test:**
- `mock_cervello.py` risponde anche alla fase «ripara» e corregge la quota «lunga»;
- E2E `test/riparazione_quiz.py`:
  - una domanda «lunga» riparata diventa pronta senza una seconda scrittura (conteggio delle chiamate `genera`);
  - una patch con campi non autorizzati viene rifiutata;
  - un doppione non va alla patch;
  - il prompt del revisore delle correzioni non contiene pagine non citate;
- mutazioni rosse;
- suite completa, Chromium, CI.

**Poi:**
- R07, passo 3, nel repository e su Drive;
- misura «dopo» con lo stesso strumento e lo stesso router;
- criteri: token per pronta ≤ 0,7 × baseline e rifiuto del revisore ≤ baseline.

## Fasi A e C fatte (07/12 sera)
- `07-cervelloquiz.ts`: `CLASSI` ha un terzo campo (campi riparabili); `ripara()` manda le bocciate di sola forma a UNA patch per giro (ruolo `genera`, misura `ripara`), con le sole pagine citate; `DiagnosiQuiz.applicaPatch` riceve un validatore (5 opzioni, 4 `ew`, ≥ 4 passi); poi `controlla` + quota e un solo revisore cieco su sane + riparate. `esito` registra `riparate` (mandate) e `riuscite` (passate ai controlli locali). Le lezioni della memoria valgono anche per i difetti riparati.
- Fase C: il revisore delle correzioni riceve le sole pagine citate (ripiego: tutte le fonti).
- Test `test/riparazione_quiz.py` (15 controlli; mutazioni rosse: senza riparazione 6 FAIL, senza fase C 1, permessi ignorati 1, ogni classe riparabile 1, lezioni perse 1). `misura_quiz.py` e `distrattori_quota.py` usano ora la patch rifiutata (`vietata`) per isolare misura e quota.
- Pesi: `quiz-cervello.js` 12.212 B su 12.288 (**margine 76 B**), `strumenti-quiz.js` +9 B.
- Rischio residuo: il modello della patch può coincidere con quello del revisore cieco (il revisore evita solo il generatore); il significato della corretta lo controlla il revisore cieco, non un controllo deterministico.
- Da fare: misura «dopo» con `docs/simulazioni/misura_riparazione_ai.py` (ora somma anche `riparate`, `riuscite`, `tokRipara`) sullo stesso router, poi confronto con la baseline.

## Esito dell'A/B e decisione (07/12, 15:22)
Prova pulita sullo stesso commit (4969d11), stesse 3 fonti × 3 ripetizioni, 6 domande per run, chiavi Gemini + Groq + Cohere (K3). L'unica differenza tra i bracci è la riparazione (fase A) con la fase C.

| | senza A+C | con A+C |
|---|---|---|
| run riusciti / falliti («Nessuna domanda…») | 7 / 2 | 8 / 1 |
| domande pronte | 24 | 24 |
| token totali (run riusciti) | 181.203 | 250.631 |
| **token per pronta** (aggregato · mediana per run) | **7.550 · 6.776** | **10.443 · 7.483** |
| **rifiuto del revisore** (1 − pronte/revisionate) | **45,5%** | **57,1%** |
| mandate alla patch / riuscite ai controlli | — | 19 / 7 (token della patch: 28.497) |
| tempo medio per run | 146 s | 184 s |

- **Criterio di fatto non raggiunto:** rapporto 1,38× contro ≤ 0,7× (bootstrap su 20.000 ricampionamenti: IC95 0,73–3,25, P(≤ 0,7) = 0,019). Il rifiuto non migliora: differenza +11,6 punti, IC95 −21,4…+46,3.
- **Perché:** la patch ripara la forma, ma il revisore cieco boccia le riparate più delle sane. Inoltre i primi due scarti non sono di forma: «citazione» (14 + 25) e «rev-incompleto» (12 + 17).
- **Limite:** 9 run per braccio, varianza alta (da 0 a 6 pronte per run). I token dei run falliti non sono contati (limite dello strumento, uguale nei due bracci).
- **Decisione dell'utente:** **fase A tolta** (resta nella storia git, commit 0c42071). Restano la fase C, il pavimento del revisore (9dfb17e), gli alias di Cohere (4969d11) e il tetto dei lotti (53d4f91). Tolta la patch, il Cervello torna a 11.490 B gzip su 12.288: prima era a 12.329 B, oltre il tetto, con `prestazioni` rosso.
- **Prossimo bersaglio (da proporre):** gli scarti «citazione» e «rev-incompleto» (insieme il 52% dei motivi), dopo la misura di scala.
