# Scouting — pool di AI con chiave gratuita (E2, 05/12/2026)

> **Esito (05/12/2026 sera):** Mistral è stato aggiunto e poi **ritirato** per decisione dell'utente. Con la sua chiave vera l'API risponde sempre **HTTP 402** (nessun piano API o credito), anche con il piano attivo nella console. Più fonti di terze parti dicono che la modalità gratuita attuale copre Le Chat/Studio ma non l'API senza pay-as-you-go: il dato «~1 miliardo di token al mese» qui sotto era di livello [D] e **non va più usato**. Lezione: un fornitore entra solo dopo il pulsante «Prova» con una chiave vera.

## Domanda
Allargare il pool di fornitori AI gratuiti per avere più quota e più output nei quiz, senza server (la PWA chiama i fornitori dal browser).
Criterio misurabile: ogni fornitore nuovo deve (1) accettare chiamate dal browser (CORS), (2) parlare `/chat/completions` in formato OpenAI,
(3) non chiedere carta di credito, (4) aggiungere almeno 200 richieste/giorno o 1M token/giorno, (5) passare una prova con una chiave vera.

## Già nel progetto
- Pool attuale (`src/07-ia.ts:30`): Groq, Gemini, Cohere (xkiro tolto il 12/12, Requesty il 13/12, vedi sotto). Dal 05/12 (E1) a rotazione pesata sulla quota residua, con failover automatico.

### Aggiornamento 12/12/2026 sera (prove con chiavi vere, 0 €)
- **xkiro ritirato** (scelta dell'utente). Dal browser non risponde: preflight CORS 404 da `https://cocco-glitch.github.io` e da `localhost`, risposta CORS solo per l'origine «null». La sua documentazione (docs.xkiro.com › Authentication) dice di non mettere mai la chiave «in code that ships to a browser or mobile app». I tre modelli che l'app usava come gratuiti erano passati a pagamento (403 «premium model requires an active paid plan»); la chiave nuova funzionava solo da server su `qwen/qwen3.8-max:free`.
- **Requesty solo con modelli a prezzo 0** (`input_price`/`output_price` = 0 in `/models`, costo riportato 0 in ogni risposta). Prima l'app sceglieva `vertex/gemini-3.8-flash` a 0,75 $/M in ingresso e 3,75 $/M in uscita. Banco di 5 domande per modello (IT ed EN; farmacologia, chimica, fisica, psichiatria, storia), `scratchpad/v57/banco_requesty.py`:

| Modello | Tempo (mediana, intervallo) | JSON valido | JSON senza recinto ``` | Token di ragionamento | Addestra sui dati |
|---|---|---|---|---|---|
| `nvidia/nemotron-3-ultra-550b-a55b` | 9,6 s (5,8–11,3) | 5/5 | 5/5 | 60–298 | sì (dichiarato) |
| `google/gemma-4-31b-it` | 30,1 s (27,0–33,1) | 5/5 | 0/5 | 670–861 | no |
| `nvidia/nemotron-3.5-lightning-30b-a3b` | — | 0/2 | — | tutti i token (testo vuoto) | sì |

Scelta: nemotron-ultra per primo (3 volte più veloce, JSON pulito); gemma di riserva e unico con Strict Privacy attiva (filtro per modello su `data_used_for_training`); lightning escluso. La correttezza delle domande la misurano i giudici ciechi nel giro di misura (voce 57-quater).
- Ritirati:
  - **Mistral e OpenRouter, v0.53 (18/11).** Nell'handoff il motivo non è scritto: c'è solo «rimossi» [?]. Indizi nel codice:
    - l'opzione `openrouterHasCredits10Usd` dice che la quota utile di OpenRouter richiedeva 10 $ di credito;
    - `trainsOnFreeTier`, usato con Strict Privacy, riguarda il piano gratuito di Mistral, che addestra sui dati.
  - **Cerebras e SambaNova, v0.60 (19/11).** Decisione dell'utente: «mai verificati con una chiave vera» (`src/07-ia.ts:9`).
- Lezione del progetto: un fornitore non entra senza una prova con una chiave vera.
- CSP: ogni host nuovo va in `connect-src` di `public/index.html:12`; lo controllano `test/csp.py` e la suite Node.

## Candidati (dati al 05/12/2026)
Livelli di prova:
- **[C]** documentazione ufficiale;
- **[D]** blog o forum;
- **[?]** non verificato.

Il CORS **non l'ho potuto misurare**: il proxy di questa sessione cloud blocca gli host (403). Va misurato dal tuo browser (comando in fondo).

| Fornitore | Quota gratuita | Carta | OpenAI-compat. | CORS dal browser | Addestra sui dati gratuiti | Stato |
|---|---|---|---|---|---|---|
| **OpenRouter** (modelli `:free`) | 20 RPM, **50 RPD**; 1.000 RPD dopo un acquisto una tantum ≥ 10 crediti [C] | no (sì per 1.000 RPD) | sì | sì, `Access-Control-Allow-Origin: *` [D] | dipende dal modello e dal fornitore a valle [?] | 🟡 utile solo con i 10 $; a 50 RPD vale meno di Requesty (200) |
| **Mistral** (Free mode, ex «Experiment») | ~1 req/s, ~500k TPM, ~1 miliardo di token al mese [D]; limiti veri nella console [C] | no, serve il telefono [D] | sì | probabile [D] | **sì, con opt-out** [C] | 🟢 il candidato più forte per volume; con Strict Privacy resta escluso salvo opt-out |
| **GitHub Models** | Copilot Free: 15 RPM / **150 RPD** (modelli «low»), 10 RPM / 50 RPD («high»); 8k token in ingresso [C] | no | sì | non trovato [?] | no, secondo la policy GitHub [?] | 🟡 quota media; 8k di ingresso costringe a lotti piccoli |
| **Cerebras** | **niente più tier gratuito permanente**: credito una tantum di 5 $ con carta, scade in 30 giorni; prova a 5 RPM / 1M TPD [C, D] | **sì** | sì | [?] | [?] | 🔴 esce dal criterio «senza carta» |
| **SambaNova** | gratuito senza metodo di pagamento; ~20 RPM / ~20 RPD per modello [D] | no | sì | [?] | [?] | 🔴 20 RPD è troppo poco per il costo di integrarlo |
| **NVIDIA NIM** (build.nvidia.com) | 40 RPM, credito iniziale; solo per prototipi, non per produzione [D, forum NVIDIA] | no | sì | **no**: nessun `Access-Control-Allow-Origin` [D, forum NVIDIA] | [?] | 🔴 inutilizzabile senza server |

Perché i ritiri valgono ancora:
- **Cerebras:** il motivo è più forte di prima, perché il tier gratuito permanente è finito il 21/07/2026 [D].
- **SambaNova:** la quota gratuita è minima.
- **OpenRouter:** resta il limite di 50 RPD senza i 10 $.
- **Mistral:** è l'unico ritiro da riconsiderare. Il motivo probabile, l'addestramento sui dati, oggi si spegne con un interruttore nella console [D, da verificare].

## Valutazione
| Opzione | Quota in più al giorno | Costo stimato | Rischi |
|---|---|---|---|
| Mistral | ~33M token (1 miliardo / 30) | ~1,5 h: `Prov`, `BASE`, `PATTERN`, `PROVIDER_FREE_QUOTAS` con `trainsOnFreeTier`, CSP, test v051 e csp | addestramento (opt-out), CORS da confermare |
| GitHub Models | 150 richieste | ~1,5 h più un'ora per i lotti piccoli (8k) | la chiave è un token GitHub personale: va trattata come segreto più delicato |
| OpenRouter (10 $) | 1.000 richieste | ~1 h | costa 10 $ una volta; modelli `:free` che cambiano spesso |

## Proposta di fusione
1. **Prima Mistral.**
   - Ha la quota più alta, non chiede la carta ed è OpenAI-compatibile.
   - Entra con `trainsOnFreeTier: true`, così Strict Privacy lo esclude finché non spegni l'addestramento.
2. **GitHub Models secondo, solo se Mistral non basta.** La quota è modesta, l'ingresso è stretto (8k) e la chiave delicata.
3. **Scartati per ora:**
   - Cerebras: carta obbligatoria;
   - SambaNova: 20 RPD;
   - NVIDIA: niente CORS;
   - OpenRouter: 50 RPD, salvo tua decisione sui 10 $.

## Piano e tattiche
Il piano parte solo dopo la tua scelta:
1. **Prova dal tuo browser,** sul sito dell'app, con la console aperta: CORS più una richiesta vera con la tua chiave. Nessun dato personale nel prompt.
2. **Codice:**
   - fornitore in `07-ia.ts`;
   - host in `connect-src`;
   - test `v051_quote` (quota) e `csp`;
   - il nuovo fornitore entra nella rotazione E1 automaticamente, senza altro codice.
3. **Misura reale:** un'unità di 15 domande, contando le richieste per fornitore nella riga di diagnostica.

## Decisioni per l'utente
1. Aggiungiamo **Mistral**? (consigliato)
2. Vuoi spegnere l'addestramento nella console Mistral, così resta usabile anche con Strict Privacy?
3. OpenRouter con 10 $ una tantum: sì o no?
4. GitHub Models: subito, o solo se dopo Mistral la quota non basta?

## Come misurare il CORS dal tuo browser
Apri l'app, poi la console (F12) e incolla, sostituendo `CHIAVE`:

```js
fetch('https://api.mistral.ai/v1/models', { headers: { Authorization: 'Bearer CHIAVE' } }).then(r => console.log('CORS ok', r.status)).catch(e => console.log('CORS bloccato', e))
```

Se compare «CORS bloccato» (TypeError), il fornitore non si può usare senza server.

## Fonti
- OpenRouter, limiti: https://openrouter.ai/docs/api/reference/limits [C]
- Mistral, addestramento sui dati e piano Experiment: https://help.mistral.ai/en/articles/323757-do-you-use-my-user-data-to-train-your-artificial-intelligence-models · https://help.mistral.ai/en/articles/450104-how-can-i-try-the-api-for-free-with-the-experiment-plan [C]
- Mistral, limiti (di terzi): https://mintlify.com/cheahjs/free-llm-api-resources/providers/free/mistral-plateforme [D]
- GitHub Models, limiti: https://docs.github.com/en/github-models/use-github-models/prototyping-with-ai-models [C]
- Cerebras, limiti e fine del tier gratuito: https://inference-docs.cerebras.ai/support/rate-limits [C] · https://apidog.com/blog/cerebras-api-free-tier/ [D]
- SambaNova, limiti: https://docs.sambanova.ai/docs/en/models/rate-limits [C] · https://toolfreebie.com/sambanova-cloud-free-api/ [D]
- NVIDIA, CORS e limiti: https://forums.developer.nvidia.com/t/please-handle-cors-to-make-it-possible-to-make-calls-from-the-browser/310061 · https://forums.developer.nvidia.com/t/is-nim-free/369368 [D]
- CORS di OpenRouter e Mistral (di terzi): https://llmapicheck.dev/docs/providers [D]
- Confronto generale: https://openrouter.ai/blog/tutorials/free-llm-apis-compared/ [D]

### Aggiornamento 13/12/2026 (misura vera, 0 €): Requesty ritirato
- **Scelta dell'utente**, dopo la misura con la coda vera (fisica EN, 2 unità × 5, sola Requesty, Chromium): **0/10 pronte** senza streaming (7 generazioni su 8 annullate al primo byte, 45 s: gemma manda tutto a generazione finita, 74 s per 10 domande) e **0/10 anche con lo streaming** (gemma genera 2 volte su 5; poi 429 di Requesty dopo pochi minuti e nemotron come revisore con JSON malformato).
- Il banco del 12/12 (5 domande brevi per modello) non prevedeva questo: con i prompt veri (≈3.700 token in ingresso, 10 domande in uscita) i tempi e i limiti cambiano. Lezione di metodo: un fornitore si giudica sul carico vero, non su un banco di prompt corti.
- Chiave e contatori salvati si ripuliscono in silenzio (`RITIRATI`), come per xkiro.

