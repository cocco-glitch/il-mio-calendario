# Specifica — Capacità della generazione quiz: domande per run e chiavi necessarie (07/12/2026)

## Domanda dell'utente
Fino a quante domande arriva una sola run (tetto 200, pensando alle simulazioni d'esame)? Con quante chiavi, di quali fornitori, si ottiene cosa e con quale qualità? L'obiettivo è dare a chi userà l'app una **linea guida con misure** («con queste chiavi: N domande in T minuti, con questa resa»).

## Stato attuale (dal codice, 07/12)
- **Tetto 200:** esiste già nel campo «Quante domande» di Crea quiz (`src/07-creaquiz.ts:351-352`, `max: 200` + `Math.min(200, …)`). Da verificare negli altri ingressi:
  - i campi «multiple/completamenti» in Avanzate;
  - il piano a schede (`n × (nM + nF)`, :410);
  - la coda dei piani;
  - Prepara esame / ComponiQuiz.
- **Percorso reale per numeri grandi:** `CreaQuiz.avvia → CervelloQuiz.generaInCoda` (lotti da `LOTTO_DOMANDE = 6`, al massimo `ceil(N/6) + 3` lotti, `07-cervelloquiz.ts:409`), poi un giro di «Rigenera tutte».
  - Lo strumento `misura_riparazione_ai.py` usa invece `CervelloQuiz.crea` (al massimo 3 giri): va bene per 6 domande, **non per 200**.
- **Stima dei costi in app:** `stimaCosto` (`07-creaquiz.ts:357`) conta `richieste = giri × 3`, senza misure vere. La linea guida la sostituirà con numeri misurati.
- **Fornitori del router** (`src/07-ia.ts:29`): Groq, Gemini, xkiro, Cohere, Requesty. **OpenRouter non c'è.**

## Limiti delle chiavi gratuite (fatti verificati e no)
| Fornitore · modello | Ruolo nel router | Limite | Fonte |
|---|---|---|---|
| Groq · gpt-oss-120b | genera + revisiona | **1.000 richieste/giorno, 8.000 token/minuto** | intestazioni `x-ratelimit-*`, 07/12 ✅ |
| Groq · gpt-oss-20b | micro, veloce | 1.000 richieste/giorno, 8.000 token/minuto | intestazioni, 07/12 ✅ |
| Groq | — | token/giorno: **non dichiarato** nelle intestazioni | da misurare ❓ |
| Gemini · flash-lite | genera | 500 richieste/giorno | commento v0.51 (`07-ia.ts:82`), da riverificare 🟡 |
| Gemini · flash / pro | **revisiona** | 20 richieste/giorno; il 07/12 era in 503 «high demand» | commento v0.51 🟡 · sonda del 07/12 ✅ |

**Conseguenza già certa:** con la sola chiave Gemini il revisore cieco ha a disposizione solo flash/pro, quindi circa 20 richieste al giorno, e oggi erano sovraccarichi. **Una chiave Gemini da sola non basta per quiz rivisti.** Il revisore consuma 2 chiamate per lotto, quindi 20 richieste/giorno coprono circa 10 lotti, cioè al massimo ~60 domande candidate al giorno, e solo se flash risponde.

## Stima a priori per 200 domande (Gemini + Groq), da verificare con la misura
Ipotesi:
- 6 domande per lotto;
- 3–4 chiamate per lotto: scrittura, patch, revisore cieco, revisore delle correzioni;
- revisione su Groq da ~6–7k token per chiamata, quindi **≈ 1 chiamata/minuto** per il limite di 8.000 token al minuto;
- resa p = domande pronte / candidate.

| p | Lotti per 200 pronte | Chiamate di revisione Groq | Tempo minimo (limite Groq) | Token totali (≈10,5k per pronta, prova di fumo) |
|---|---|---|---|---|
| 1,0 | 34 | 68 | ~70 min | — |
| 0,6 | 56 | 112 | ~2 h | ~2,1 M |
| 0,33 (prova di fumo) | 100 | 200 | ~3,5 h | ~2,1 M |

**Rischi da misurare:**
1. Un eventuale tetto di token al giorno di Groq, non dichiarato: 200 domande consumerebbero ~0,7–1,4 M token di revisione.
2. I doppioni: per 200 domande diverse serve una fonte lunga, cioè un capitolo vero, non le 3 pagine di prova.
3. Il tetto dei lotti `ceil(N/6) + 3`: con p < 1 la coda si ferma prima di 200 (es. p = 0,6 → servirebbero ~56 lotti, il tetto ne concede 37).
   - Il terzo rischio è **confermato sul codice** (`07-cervelloquiz.ts:409-412`): oltre `maxLotti` la coda toglie `ripresa` e chiude il lavoro.
   - Il margine è fisso a +3 lotti: +300% per N = 6, solo +9% per N = 200. Con p < ~0,9 una run da 200 si ferma prima **per costruzione**.
   - Correzione proposta: un margine proporzionale (es. `ceil(N / 6 / 0,5)`, cioè una resa minima del 50%) con un tetto di sicurezza, da decidere con l'utente.

## Disegno della misura (proposta)
**Fase 1 — riparazione prima/dopo (già decisa):**
- 3 testi × 3 ripetizioni × 6 domande;
- `baseline-78346ae` contro `dopo-0c42071`, entrambe con Gemini + Groq, in sequenza;
- ~1 h ciascuna; costo 0 $ (piani gratuiti).
- Criteri: token per pronta ≤ 0,7 × baseline; rifiuto del revisore ≤ baseline.

**Fase 2 — scala (codice dopo la fase 1):**
- N = 5, 10, 20, 50, 100, 200, sul percorso reale della coda.
- Strumento esteso: richieste, pronte, da rivedere, tempo, token e chiamate per fornitore, 429/503, punto e motivo di arresto.
- Fonte: un capitolo lungo e fisso, lo stesso per tutte le taglie (proposta: ≥ 30 pagine; vedi le decisioni).
- Ripetizioni: 3 per N ≤ 20 (mediana e intervallo); 1–2 per N ≥ 50, che lì è una prova di **fattibilità** (ci arriva? in quanto?), non una stima precisa.
- Ordine casuale delle taglie e ora annotata, perché il carico dei fornitori cambia durante il giorno (il 07/12 ne è la prova).

**Fase 3 — matrice delle chiavi:**
- Configurazioni:
  - K1 = sola Gemini (attesa: revisione ferma; si misura per documentarlo);
  - K2 = Gemini + Groq;
  - K3 = K2 + un terzo fornitore (Cohere o Requesty), se l'utente ha la chiave.
- Per ogni configurazione: N = 20 e N = 200 (più il resto della scala solo su K2).
- I run da 200 vanno al massimo uno per configurazione al giorno: le quote giornaliere altrimenti si sporcano a vicenda.

**Uscita:**
- tabella «configurazione × N → completamento sì/no, tempo, pronte, resa, token, quota consumata»;
- poi, come intervento separato con scouting: `stimaCosto` con i numeri misurati e una voce in `07-aiuti.ts` («Quante chiavi servono»).

## Tempi e costi stimati (sessione cloud)
| Fase | Durata delle macchine | Note |
|---|---|---|
| 1 | ~2 h | Gratis (piani free) |
| 2 (K2) | ~8–10 h | N = 200 ≈ 2–3,5 h; N = 100 ≈ 1–2 h; il resto ≈ 3 h con le ripetizioni. Su 2 giorni per le quote |
| 3 (K1, K3) | ~4–6 h | Un giorno in più |
| Codice: tetto, strumento di scala, eventuale correzione del tetto dei lotti | ~2–3 h di lavoro | Con test E2E e mutazioni |

Il costo in dollari delle chiavi è 0 (piani gratuiti). Il costo vero è il tempo delle macchine e i limiti d'uso di questa sessione.

## Decisioni dell'utente (07/12) e avanzamento
1. **Ordine:** prima la fase 1 (riparazione prima/dopo con Gemini + Groq), poi la scala.
2. **Tetto dei lotti:** resa minima 50% → `maxLotti = ceil(N/6 × 2) + 3` (200 domande: 70 lotti invece di 37). **Fatto**, test `test/tetto_lotti.py`: con resa 50% e 30 domande prima si fermava a 24/30 dopo 8 lotti, ora 30/30 in 12 lotti. Peso del Cervello 12.219 B (margine 69 B).
3. **Fonte della scala:** testo libero di pubblico dominio, lungo e fisso (lo sceglie Claude).
4. **Matrice delle chiavi:** K1 sola Gemini, K2 Gemini + Groq, K3 + Cohere, K3' + Requesty o xkiro (chiavi dall'utente nel modulo sicuro).
5. **Tetto di 200:** già in tutti gli ingressi (Crea quiz `07-creaquiz.ts:395`, piano a schede :401; Quiz dal piano e testo libero ≤ 60).
6. **Strumento:** `misura_riparazione_ai.py` sceglie le chiavi con `IMC_CHIAVI` (es. `gemini,groq`).

## Fatti emersi il 07/12 pomeriggio (prima della misura di scala)
- **Cohere (chiave di prova):** 1.000 chiamate/mese e 20 al minuto (intestazioni `X-Endpoint-Monthly-Call-Limit`, `X-Trial-Endpoint-Call-Limit`). Una run da 200 domande con Cohere come revisore ne usa una parte rilevante del mese.
- **Fonte per run:** al massimo 120.000 caratteri con la chiave Gemini, 22.000 senza (`limiteTesto`, `07-creaquiz.ts:36`); ogni lotto rimanda la stessa fonte. **Con la sola Groq una run legge ~6 pagine**: oltre qualche decina di domande ci si aspettano doppioni. Da misurare con K0.
- **Revisore cieco:** con 2+ fornitori non scende più a gpt-oss-20b (9dfb17e); con la sola Groq sì (decisione dell'utente). Schema JSON con `applicazione_verificata` ed esito per ogni domanda.
- **Cohere traduce le chiavi JSON** (`corrections`/`issue`): accettate come alias (4969d11). Il revisore cieco potrebbe fare lo stesso: da controllare nei motivi `rev-incompleto` della misura.
- **Peso del Cervello:** 12.273 B su 12.288 (**margine 15 B**). Il prossimo intervento sul Cervello deve prima recuperare spazio.
- **Messaggio fuorviante (da correggere a parte):** con la sola Groq e il 120b escluso, il router risponde «Manca la chiave AI gratuita» anche se la chiave c'è.
- **Proposta:** aggiungere **K0 = sola Groq** alla matrice: è la configurazione predefinita dell'app (`07-ia.ts:666`, Gemini «facoltativa»), quindi la più comune.
- **Fonte della scala:** `test/fixture-ai/scala/lombroso-genio-vol2.txt` (Gutenberg #59417, 116.832 caratteri). Strumento `docs/simulazioni/misura_scala_ai.py` (percorso reale della coda, metriche per fornitore e per fase, `IMC_MOCK=1` per provarlo a secco).

## Blocco trovato dalla misura di scala (07/12, 16:00–17:00)
- **Fatto:** il primo run da 20 domande (K3, fonte da 117k) è rimasto **61 minuti senza produrre nulla**. Rilanciato con l'avanzamento (a1a9053), dopo 4 minuti risultavano 3 chiamate, 2 errori e 0/20. La pillola alternava «Limite del provider: riprendo da solo…» e «Scrivo le multiple 1–6…»; errori: «Limite gratuito raggiunto su tutti i modelli», poi «gemini-3.5-flash-lite: high demand».
- **Causa:** `limiteTesto` (`07-creaquiz.ts:36`) dà 120.000 caratteri se c'è la chiave Gemini, **a prescindere dalla disponibilità di Gemini**. A quella dimensione il router (`07-ia.ts:227-229, 336-338`) ammette solo Gemini:
  - Groq: tpm 8.000 → budget ≈ 0,7 × 8.000 × 3,5 ≈ **19.600 caratteri**;
  - Cohere: tpm 20.000 → ≈ **49.000 caratteri**;
  - Gemini: tpm 250.000.

  Con Gemini in 503 o senza quota, la coda aspetta all'infinito anche con Groq e Cohere liberi.
- **Sonda delle 16:59** (endpoint OpenAI-compatibile):

  | Modello | Risultato |
  |---|---|
  | gemini-3.5-flash-lite | 200 |
  | gemini-3.5-flash | nessuna risposta in 60 s |
  | gemini-3.8-flash | 429 (quota esaurita) |
- **Conseguenza per la linea guida:** oggi «aggiungere la chiave Gemini» può **peggiorare** la tenuta di una run lunga, perché la lega a un solo fornitore.
- **Decisione dell'utente (07/12, 17:00):** prima si corregge l'app, poi si misura la scala sul codice corretto. Intervento separato: «Quiz · fonte per lotto adattata ai modelli disponibili».
  - Se il modello che regge il testo lungo non è disponibile, il lotto taglia la fonte al budget dei modelli liberi (`IA.pianificaBudgetCaratteri` esiste già).
  - Ogni lotto legge una finestra diversa della fonte: meno doppioni, anche con la sola Groq.

## Diagnosi corretta e correzione D1+D2 (07/12, 17:30–19:00)
- **L'ipotesi del «Blocco trovato» è falsificata.** Il router non ammette «solo Gemini»: nel percorso Crea quiz `tronca` non è `false` e il router accorcia il testo per Groq/Cohere (`07-ia.ts`, `accorcia`). E2E con la sola rete dei fornitori finta (router e contatori veri), `test/fonte_per_lotto.py`, prima della correzione: Gemini 503 → 20/20 in 2 s; 429 → 20/20 in 2 s; muto → 20/20 in 46 s. In tutti e tre i casi: **4/4 scritture accorciate dal router, 1 finestra di fonte su 4** (ogni lotto la stessa testa).
- **Sonde vere** (quota gratuita, 6 domande):

  | # | Difetto | Dato |
  |---|---|---|
  | D1 | errore permanente ripetuto | sola Groq: `limiteTesto` 22k < 116.832 → «Il testo supera il limite…»; contiene «limite» → `ritardo`/coda lo riprovano ogni 65 s per sempre; 0 richieste HTTP in 200 s |
  | D2 | fonte per lotto | come nel mock |
  | D3 | Cohere a 43,7k caratteri | annullata a 30.001 ms (primo byte), 4/4: la richiesta non è in streaming, il primo byte arriva a fine generazione |
  | D4 | quota giornaliera Groq | gpt-oss-120b 429 «tokens per day (TPD): Limit 200000, Used 198765»; il router non conosce il TPD e riprova ogni 65 s |
  | D5 | sovraccarico Gemini | solo Gemini, 3 modelli su 3 in 503 → «Nessun modello ha risposto» non è transitorio → pausa con errore |
  | D6 | 0 valide su 15 | 3 scritture riuscite nella run reale, nessuna domanda valida; classi di scarto non registrate (da misurare) |

- **Decisione dell'utente:** ora D1+D2; D3–D5 intervento «Router · limiti reali di Groq, Cohere e Gemini»; D6 alla prima run vera.
- **Correzione D2** (`CervelloQuiz.finestraLotto`): in un lotto della coda la fonte è una finestra che sta nel budget del modello **più piccolo** della catena di «genera» (`IA.budgetCaratteriPrudente`, lo stesso calcolo del router: così nessun ripiego la taglia) ed entro `CodaQuizRunner.FONTE_LOTTO` (12.000, lo stesso tetto della coda dei piani); blocchi di `pagineTesto` (≤ 5.000); il lotto seguente riparte dal cursore `QCreato.cursoreFonte`. Il revisore vede la stessa finestra del generatore. Una fonte che sta tutta resta com'è.
  - Perché il più piccolo e non il primo candidato (`pianificaBudgetCaratteri`): se il lotto si dimensiona su Gemini e Gemini fallisce, il ripiego su Groq accorcia di nuovo (mutazione M3 rossa: 1 revisione su 8 accorciata con Groq a 6.000 TPM).
  - Costo: con Gemini un lotto prima mandava fino a 120k caratteri (~34k token) per chiamata; ora ≤ 12k (~3,4k token). Copertura: 20 domande leggono ~25–37k caratteri su 117k; le run lunghe ruotano su tutta la fonte.
- **Correzione D1:** un lotto non lancia più «supera il limite» (la finestra lo rende inutile); in difesa la coda mette in pausa col motivo vero anche questo errore (`/troppo lungo|supera il limite/`), invece di riprovarlo ogni 65 s.
- **Dopo la correzione** (stesso E2E, 3 scenari: Gemini 503, Gemini muto, sola Groq): 20/20, 0/8 chiamate accorciate, 4 finestre diverse su 4, revisore sulla stessa finestra, cursore 8; D1 in pausa col motivo.
- **Mutazioni (tutte rosse):** M1 finestra non applicata; M2 cursore fermo; M3 budget del modello più grande; M4 regex di D1 senza «supera il limite»; M5 limite del testo anche nei lotti.
- **Allineamento (confermati dall'utente 1, 2, 3; il 4 dopo):**
  1. Modulo Crea quiz: il testo incollato arriva a `TESTO_MAX` = 120.000 caratteri con qualsiasi chiave (prima 22.000 senza Gemini, diviso per il numero di fonti): i lotti lo leggono a finestre.
  2. Stima di costo: ogni richiesta conta al massimo `FONTE_LOTTO` caratteri (÷ 3,5 come il router), non tutto il testo. 12 domande su 117k: ~44 mila token (prima ~276 mila).
  3. Coda dei piani: `selezionaPagine` usa la stessa finestra (`CodaQuizRunner.finestra`, blocchi consecutivi; prima rotazione di 1 pagina per lotto, finestre quasi uguali: [1,2] [2,3] [3,4] [4,5] → ora [1,2] [3,4] [5,6] [1,2]) e lo stesso budget comune (`IA.budgetComune`: il più piccolo dei modelli che reggono un lotto minimo; con `tronca:false` un ripiego più piccolo altrimenti salterebbe il testo).
  4. (dopo) «Rigenera tutte» e «Sostituisci» rimandano ancora tutta la fonte.
  - `FONTE_LOTTO` e `TESTO_MAX` sono costanti uniche in `07-creaquiz.ts` (globali come `LOTTO_DOMANDE`).
