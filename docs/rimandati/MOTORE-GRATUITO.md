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

**Lavoro a metà, NON applicato al ramo:** `docs/rimandati/2026-12-15-revisore-riserva-20b.patch` (da applicare con `git apply`).
- `catena()`: per `revisiona` il 20b va in fondo con `riserva: true` invece di essere scartato.
- `invia()`: la riserva resta fuori dalla rotazione (il credito è comune ai ruoli) e non paga il turno. Si prova solo dopo il 15% di quota tenuto da parte e dopo la decisione di aspettare (`attendi`). Con la riserva subito, B di `e1_rotazione` diventava rosso: i guasti iniettati cadevano su Groq.
- `revisore_pavimento.py`: il controllo 2 diventa «Gemini in pausa → 20b, solo dopo Gemini, mai il 120b». Controllo nuovo: «Gemini oltre la soglia ma non pieno → ancora Gemini» (mutazione con la riserva anticipata: scoperta).

**Esiti con la patch (in locale):** `revisore_pavimento` 8/8, `rigenera_finestra` e `fonte_per_lotto` TUTTO OK. `e1_rotazione`: A, B, C, D, E2 verdi (32 s invece di più di 600). **E1 ancora rosso: 14/30**, non diagnosticato (interrotto). Ipotesi da verificare: Gemini a quota al minuto, `!provati` e `attendi`.

**Da fare quando si riprende:**
1. Diagnosi di E1 con la patch. Lo script di traccia è da rifare (stampa `esiti` e `log` dello scenario E).
2. Soglia di A «nessun fornitore oltre il 75%» con 2 fornitori: era già nel test dal 13/12, misurata al 67%, mai approvata dall'utente.
3. Suite intera e CI. Poi misura reale del 20b come revisore, a giri riaperti: il 07/12 dava esiti incompleti (0 pronte), ma la misura è precedente allo schema JSON di `9dfb17e`.
4. Gli altri resti di Cohere (voce 78 dell'handoff): inventario dei controlli (`--aggiorna`, con ok); stato che non si aggiorna dopo «Prova» della chiave Groq/Gemini.

**Effetto sul rilascio (15/12, ok dell'utente, strada b):** i 3 test sono in `NON_BLOCCANTI` di `test/tutti.sh`. Girano ancora e il loro rosso si vede (riga «FAIL … non bloccante» e avviso giallo nel riepilogo di GitHub Actions), ma non ferma più «Pubblica». Quando un test torna verde, va tolto dall'elenco. Prima di questa modifica bloccavano il deploy e il sito era fermo a `f9946b1`.
