# Mappa dei sistemi AI — notte 13→14/12/2026

Revisione in sola lettura di tutti i sistemi dell'app collegati all'AI. Base: commit `85f4c4f`.
Il lavoro della notte parte da qui: fornitore Claude, chiavi gratuite nascoste, assistente.
Le righe citate valgono per quel commit.

## 1. Fornitori (`src/07-ia.ts`, dentro app.js)
- **Registro.**
  - `Prov = 'groq' | 'gemini'` (`:35`), `PROVS`, `ALTRI = []`, `NOMI` (`:39-42`).
  - `RITIRATI = mistral, openrouter, xkiro, requesty, cohere` (`:44`). Le loro chiavi salvate si ripuliscono in silenzio.
- **Endpoint.** Entrambi i fornitori hanno un endpoint compatibile con OpenAI (`BASE`, `:46-47`):
  - Groq `api.groq.com/openai/v1`;
  - Gemini `generativelanguage.googleapis.com/v1beta/openai`.
- **Modelli.** Non ci sono ID fissi.
  - Per ruolo: `PATTERN` e `RISERVA` (`:86-95`), `ESCLUSI` (`:105`).
  - `scegli()` tiene al massimo 3 modelli per ruolo (`:117-132`).
  - `disponibili()` legge GET /models e lo ricorda per 12 ore (`:135-150`).
  - I modelli a pagamento si scartano: `aPagamento` (`:111-115`).
- **Ruoli.** `genera`, `revisiona`, `veloce`, `visione`, `lungo`, `micro`.
  - Catene in `CATENA` (`:96-101`), riordinate dall'archetipo della fonte (`:204-209`, `07-dominio.ts:138`).
  - `catena()` salta i fornitori senza chiave, quelli esclusi dalla privacy e quelli in pausa (`:211-225`).
- **Richiesta.**
  - `richiesta()` (`:189-201`) usa Bearer; Gemini ripiega su `x-goog-api-key` e poi su `?key=`.
  - `tenta()` (`:614-640`): `response_format` json_schema, poi json_object, poi testo; se il JSON è illeggibile chiede una seconda volta «solo JSON».
  - La risposta è `choices[0].message.content`; l'uso si legge da `usage.prompt_tokens/completion_tokens`.
- **Router `invia()` (`:649-741`).**
  - Primo giro sui modelli dove il testo sta intero; secondo giro accorciando il testo.
  - Poi la riserva del 15 %, poi gli altri modelli; la catena si rifà una volta sola.
  - Rotazione pesata sulla quota per `genera` e `revisiona` (`:388-431`).
  - Al massimo 2 richieste in volo per fornitore (`:534-553`).
  - `esito()` (`:489-532`) decide le pause:
    - 429 attende retry-after, poi 65 s, poi mezzanotte;
    - 404/410: modello in pausa 24 h;
    - 413: impara la scala dei token;
    - 401/403: chiave rifiutata;
    - 402: fornitore fermo 6 h;
    - 503: modello in pausa 60 s;
    - altri 5xx: fornitore in pausa 30 s.
- **Budget.**
  - `LIMITI` e `USCITA` (`:245-248`).
  - `PROVIDER_FREE_QUOTAS` con guardia all'85 % (`:257-265`).
  - Contatori nel localStorage `imc-ai-uso` (`:285-306`).
  - **Non esiste un budget in denaro.**
- **Chiavi.**
  - localStorage `imc-ai-keys` = `{v:2, chiavi:{…}}`, più le voci storiche `imc-groq-chiave` / `imc-gemini-chiave` (`:50-80`). Sono **in chiaro**.
  - Il formato si controlla con un avviso (`:82-83`).
  - L'uscita dall'account le cancella (`06-privacy.ts:39`).
  - `salvaSuDrive` (`07-spiegazioni.ts:44-53`) copia **tutte** le chiavi in `dati/chiave-ai.json`.
- **Prova.** `provaFornitore(p)` (`:815-843`) fa GET /models, poi POST «Rispondi solo: ok».
- **Trascrizione.** `trascrivi()` usa solo Whisper di Groq (`:749-767`).
- **Rete.** La CSP (`public/index.html:15`) permette tra i fornitori AI solo Groq e Gemini. I quiz in iframe hanno `connect-src 'none'`.

## 2. Interfaccia delle chiavi
- `campoChiave(p)` (`07-ia.ts:777-798`): `details.chiave-ai` con campo password e pulsanti Incolla, Salva e Prova.
- `campoAltri()` (`:844-871`): privacy (Strict Privacy) e stato dei fornitori.
- `Spiega.sezione()` (`07-spiegazioni.ts:194-203`, id `sez-ai`) è montata in Altro › Studio e AI (`08-viste.ts:621`).
- Guida «Serve una chiave AI gratuita»: `su-richiesta/07-codaquizui.ts:38-45`, tutorial `chiaviai` (`07-aiuti.ts:40`).
- Il pilota delle Impostazioni ripiega la sezione (`su-richiesta/07-setpilota.ts:17-18`).
- Test su questi testi:
  - `inventario.py` con `docs/inventario-controlli.json`;
  - `chiavi_uniche`, `guida_chiavi`, `r16_feedback`, `r6_contenuti`, `spiegazioni`, `v051_quote`, `prova_chiave`, `u025_bottoni_stretti`.

## 3. Chi usa l'AI
| Consumatore | Ingresso | Ruolo | Risposta |
|---|---|---|---|
| Spiegazioni (quiz in iframe) | `07-spiegazioni.ts:103-124` → `genera` | genera | testo |
| Spiegazioni (quiz nativo) | `07-quizapp.ts:538-578` | micro / genera | testo |
| Generatore del quiz | `07-creaquiz.ts:397` → `su-richiesta/07-cervelloquiz.ts:514-714` | genera + revisore cieco `revisiona` (modello diverso) | JSON |
| Coda persistente | `su-richiesta/07-codaquizrunner.ts:380-418` | genera | JSON |
| Domande da schede | `07-aigen.ts:62-96` | genera | JSON |
| Flashcard, riassunto, Feynman (appunti) | `07-appunti.ts:524-601` | `Spiega.chat` | JSON |
| Piano intelligente | `su-richiesta/07-mappapiano.ts:263` | genera | JSON nel testo |
| Lezione audio | `su-richiesta/07-audio.ts` | Whisper di Groq + chat | JSON |
| Scrittura a mano e foto | `su-richiesta/07-manoeditor.ts` | visione | testo |
| Assistente della home | `07-rapido.ts:132-154` → `07-assistente.ts` → `su-richiesta/07-assistenteai.ts:136-174` | veloce, temperatura 0 | JSON `{azioni}` |

**Assistente della home.** Il flusso è questo:
1. Frasi semplici (eventi e promemoria) restano in locale, a 0 token.
2. Altrimenti si prova `Locale.capisci`, con regole a 0 token.
3. Poi `MemoriaIA`.
4. Solo alla fine si chiama l'AI.

Le azioni previste sono `evento`, `promemoria`, `appunto`, `quiz`, `carte`, `cerca`, `apri`, `studia_ora`, `lezione_audio`, `pacchetti`, `quiz_creati` e `risposta`. Le esegue `esegui` (`:63-82`).

**Lettore PDF.** Il lettore (`su-richiesta/07-lettore.ts`) disegna le pagine su canvas e **non ha uno strato di testo**: oggi non si può né selezionare né evidenziare. Il testo per pagina c'è già: `07-testopdf.ts` (`pagina`, `tutte`, cache `imc-testo-pdf`).

**Assenti.** Nel codice non c'è nessuna chat e nessun «caso clinico».

## 4. Mock e test
- `test/mock_cervello.py` (circa 30 test) usa una finta `chiama()`.
- Altri modi di simulare:
  - `fetch` finto in assistente, chiavi, e1_rotazione, router_limiti;
  - `pg.route` su `api.groq.com`;
  - `test/rete_fornitori.py`, che **simula ancora Cohere**.
- Test strutturali:
  - `csp.py:27-33` vuole esattamente Groq e Gemini;
  - `v046_gateway.py:16-18` permette domini solo in `07-ia.ts`;
  - la suite Node (`:383-399`) controlla CATENA e i fornitori proibiti.

## 5. Comandi riusabili da un assistente
- **Navigazione:**
  - `vai(scheda, vista?, data?)` (`08-viste.ts:38`) e `vaiStudio(v, …)` (`:62`);
  - `UI.altroSez`, `UI.bibLibro` e `UI.bibVista`.
- **Quiz:**
  - `CreaQuiz.perArgomento` / `perLibro` / `dalPiano` / `avvia` (`07-creaquiz.ts:397-644`);
  - `QuizPiano.daLibro` / `daVoce` (`su-richiesta/07-quizpiano.ts`).
- **Lettore e studio:** `apriPdf(fileId, pagina, titolo)` (`07-studio.ts:453-461`) e `apriStudiaOra()` (`07-studiaora.ts:15`).
- **Creazione:**
  - `creaDaRapido`, `apriEvento`, `apriTask`;
  - `apriAppunto`;
  - API `Carte` (`07-carte.ts:263`);
  - `apriGeneratore`.
- **Conoscenza dell'app:**
  - `Aiuti.ELENCO` (`su-richiesta/07-aiuti.ts:11-64`, circa 50 voci `{id, dove, sel, testo}`);
  - `AIUTO` di `07-locale.ts:142-150`;
  - `PAROLE_ALTRO` (`08-viste.ts:650-656`).
- **Chunk su richiesta:**
  - `caricaChunk(file, pronto)` (`07-sezionispiegazione.ts:20-29`), registrati in `chunks.json`;
  - il service worker li elenca da solo;
  - `test/prestazioni.py` vuole un tetto per ogni chunk.

## 6. Peso
- app.js con gzip -9: 306.337 B contro un tetto di 307.200 B, quindi **863 B di margine**.
- Margine dei chunk:
  - assistente.js 4,98 KB su 6 KB;
  - aiuti.js 5,2 KB su 6 KB;
  - **lettore.js 3,98 KB su 4 KB.**
- Il codice nuovo va in chunk nuovi, con un aggancio di poche righe in app.js.

## 7. Voce
- **Sintesi:** c'è (`su-richiesta/07-voce.ts`, `VoceStudio.dici`, `speechSynthesis`).
- **Microfono:** si usa solo per registrare la lezione audio (MediaRecorder + Whisper).
- **Riconoscimento vocale:** nessun uso di `SpeechRecognition`.

## Rischi e incoerenze
1. **Chiavi in chiaro** in localStorage. La copia su Drive porterebbe con sé anche una chiave Claude a pagamento: va esclusa.
2. **Ritiro di Cohere a metà.**
   - Riferimento dell'inventario non aggiornato.
   - `rete_fornitori.py` simula ancora Cohere: i test `fonte_per_lotto` e `rigenera_finestra` ne risentono.
   - Commenti rimasti in `07-cervelloquiz.ts`.
3. **Dati morti** in `07-dominio.ts:49-60`: nvidia, github, command-a, gpt-4o, kimi.
4. **Dipendenza implicita da Groq.**
   - `Spiega.pronta` è vera solo con una chiave Groq. Senza, a ogni chiamata prova a leggere la chiave da Drive.
   - La lezione audio usa solo Whisper.
   - `IA.gemini` decide il tetto di testo dei PDF.
5. **Il router dà per scontati fornitori gratuiti compatibili con OpenAI.** Claude (API Messages) cambia:
   - `system` separato;
   - `max_tokens` obbligatorio;
   - nessun json_object;
   - campo `usage` con altri nomi;
   - stato 529 per il sovraccarico;
   - intestazioni `x-api-key`, `anthropic-version` e accesso diretto dal browser.
6. **Revisore cieco.** Vuole un modello diverso dallo scrittore: con la sola chiave Claude servono 2 modelli Claude.
7. **Testi d'errore** che parlano di «chiave gratuita Groq» (`07-ia.ts:651`, `07-assistenteai.ts:143`, `07-locale.ts:148`).

## Cosa ne ha fatto la notte
Vedi `docs/notte-1314/RAPPORTO.md`.
