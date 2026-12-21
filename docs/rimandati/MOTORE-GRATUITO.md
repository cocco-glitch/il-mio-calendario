# Rimandati: motore quiz gratuito della PWA (Groq + Gemini)

Decisione dell'utente (15/12/2026): l'AI si usa solo nell'artefatto, con Claude dall'app. Ogni problema del motore gratuito della PWA
si annota qui e si rimanda. La priorità va ai problemi tecnici che non riguardano l'AI della PWA. Anche i giri del motore gratuito restano sospesi.

## R1 — I 3 rossi della CI (`fonte_per_lotto`, `rigenera_finestra`, `e1_rotazione`)

**Causa unica (riprodotta in locale il 15/12 su `9ba20f1`):** con il ritiro di Cohere (`07379b4`, 13/12), quando scrive Groq gpt-oss-120b
l'unico revisore cieco ammesso è Gemini flash/hydrogen (5 richieste/min, 20/giorno; `PROVIDER_FREE_QUOTAS`, `src/07-ia.ts:258`). Il 120b è escluso
perché ha scritto lui (`evita`). Il 20b è escluso perché i fornitori sono 2 (`piccolo`, `src/07-ia.ts:219`). Se Gemini è sovraccarico (503), muto
o a fine quota, la revisione non ha nessuno e la coda resta ferma. Con la sola Groq invece va avanti.
- `rigenera_finestra`: «Rigenera tutte · Gemini 503»: 1 scrittura Groq, revisione su Gemini 503, nessuna revisione.
- `fonte_per_lotto`: Gemini 503 e Gemini muto: 0/20 pronte in 120 s.
- `e1_rotazione`: E1 si ferma a 14/30 («Tutti i modelli in pausa»: le quote al minuto di Gemini seguono l'orologio vero, il runner sposta solo il suo); E2 (Gemini sempre 500) non chiude mai: in CI timeout a 600 s ed EPIPE.
- Conflitto: `test/revisore_pavimento.py` imponeva «con 2 fornitori il 20b non rivede mai, nemmeno se l'altro è in pausa». Con Cohere i due vincoli stavano insieme; senza Cohere no.

**Scelta dell'utente (15/12):** «20b solo come riserva»: rivede sempre prima Gemini; il 20b solo quando Gemini non risponde, come con la sola Groq.

**Applicato il 21/12 (voce 2 di A, via di B):** la patch del 15/12 è nel codice (`catena`: il 20b del revisore in fondo con `riserva: true`;
`invia`: la riserva fuori dalla rotazione, non paga il turno, si prova dopo il 15% tenuto da parte). Il file `.patch` è stato tolto.
In più, una regola misurata: se ogni revisore normale è fermo perché **non risponde** (campo `giu` del modello: 503 «high demand» o
timeout di QUEL modello) la riserva si prova **prima** di aspettarli. Prima ogni revisione della coda aspettava i 60 s della pausa di Gemini.
Se invece sono fermi per **quota** (429, finestra al minuto) si aspetta come prima. Basta il fornitore in pausa (`RP`, per esempio dopo un
timeout su un solo modello) e non scatta: in `e1_rotazione` B, con la regola larga, gli altri due modelli Gemini vivi non venivano aspettati,
i 3 guasti cadevano dentro 30 s di tempo vero e la generazione aveva un rinvio.

Prova (`revisore_pavimento`, 2 controlli nuovi): Gemini 503 + `attendi` → 20b in meno di 5 s, senza richiamare Gemini. La mutazione senza la
regola dà 60.252 ms ed è rossa. Gemini 429 di 2 s + `attendi` → aspetta e risponde Gemini.

**Caso del prodotto, chiavi Groq + Gemini con Gemini sovraccarico (503), `fonte_per_lotto`, 20 domande in 120 s:**
prima della patch 0/20; con la sola patch del 15/12 6/20 (8 chiamate: ogni revisione aspettava 60 s); con la regola del 21/12 20/20 (14 chiamate).

**Esiti (21/12, in locale):** `revisore_pavimento` 10/10 · `rigenera_finestra` verde · `e1_rotazione` verde, E1 compreso (30/30: il 14/30 del 15/12
non si riproduce più), ma dura 153 s, oltre i 90 s di `TEMPO_NB`: dentro `tutti.sh`, da non bloccante, risultava rosso per il tetto di tempo.
Verdi 3 volte di fila (rigenera 12 s, e1 153 s ogni volta): **tolti da `NON_BLOCCANTI` il 21/12**; resta solo `fonte_per_lotto`.
`fonte_per_lotto`: 503 verde, **«Gemini muto» ancora 0/20**. Il primo byte di Gemini ha un timeout di 45 s (`src/07-ia.ts:155`): due timeout in fila
più una scrittura riempiono la finestra di 120 s del test. Per chiuderlo serve accorciare il timeout di Gemini, una decisione di prodotto da
prendere con l'utente: resta in `NON_BLOCCANTI`.

**Da fare, ancora aperti dal 15/12:**
1. Soglia di A «nessun fornitore oltre il 75%» con 2 fornitori: nel test dal 13/12, misurata al 67%, mai approvata dall'utente.
2. Misura reale del 20b come revisore, a giri riaperti: il 07/12 dava esiti incompleti (0 pronte), ma la misura è precedente allo schema JSON di `9dfb17e`.
3. Gli altri resti di Cohere (voce 78 dell'handoff): inventario dei controlli (`--aggiorna`, con ok); stato che non si aggiorna dopo «Prova» della chiave Groq/Gemini.
4. «Gemini muto» di `fonte_per_lotto` (sopra): timeout di Gemini, da decidere con l'utente.

**Effetto sul rilascio (15/12, ok dell'utente, strada b):** i 3 test sono in `NON_BLOCCANTI` di `test/tutti.sh`. Girano ancora e il loro rosso si vede (riga «FAIL … non bloccante» e avviso giallo nel riepilogo di GitHub Actions), ma non ferma più «Pubblica». Quando un test torna verde, va tolto dall'elenco. Prima di questa modifica bloccavano il deploy e il sito era fermo a `f9946b1`.
