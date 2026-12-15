# Scouting — Promemoria ed eventi interpretati dall'AI (15/12/2026)

Scouting breve, richiesto dall'utente nella voce 113 dell'handoff: «lascia promemoria, eventi e cose da aggiungere al calendario all'interpretazione dell'AI». Tempo speso: circa 25 minuti, 5 ricerche web, nessun costo AI.

## Domanda

Una frase libera («mettimi un promemoria per domani alle 16:30 in cui devo comprare pane e Nutella») deve diventare il promemoria o l'evento giusto (titolo, giorno, ora, fine, ricorrenza), letto da Claude e non da un elenco di regole. Vale nel campo di Oggi, in Wind e nell'assistente.

**Criterio di fatto, misurabile:**
- su un banco di 30 frasi di più ambiti (studio di 3 materie, vita quotidiana, ricorrenze, date relative «venerdì prossimo», «tra due settimane»), titolo e data/ora giusti in ≥ 29/30 con Claude;
- tempo da Invio a «Fatto» ≤ 2,5 s nel 90% dei casi nell'artefatto;
- senza rete, o se Claude non risponde in 5 s, la frase non va persa: la legge il riconoscitore locale.

## Già nel progetto

Riusare batte rifare: quasi tutto c'è già.

| Pezzo | Dove | Cosa fa oggi |
|---|---|---|
| Riconoscitore locale `interpreta()` | `src/07-rapido.ts:25` | regole di lingua, 0 ms, offline |
| Scelta locale/AI `Assistente.eRapida` | `src/07-assistente.ts:16` | se la frase ha data o ora → locale, **mai l'AI** |
| Lettura unica `rapidoPer()` | `src/07-rapido.ts:139` | usata dal campo di Oggi (`:151`, anteprima `:159`) e da Wind (`su-richiesta/07-mascotte.ts:62`, `:127`) |
| Assistente locale `Locale.capisci` | `src/07-locale.ts:186` | stessa `interpreta()` per l'assistente |
| **Interprete AI già pronto** `AssistenteAI.capisci` | `src/su-richiesta/07-assistenteai.ts:105` | Claude traduce la frase in azioni `evento`/`promemoria` (titolo, data, inizio, fine, tutto il giorno, ripeti). Il prompt dà data, giorno della settimana, prossimi 8 giorni e fuso `Europe/Rome` (`:86-90`). Memoria degli esempi confermati (`MemoriaIA`). Livello `veloce`, temperatura 0 |
| Foglio di conferma a caselle | `07-assistenteai.ts:168-180` | più azioni in una frase, ciascuna da spuntare |
| Motore nell'artefatto | `src/07-ia.ts:654` → `Artefatto.invia` | `sample` del piano Claude, nessuna spesa a parte. Ruolo `veloce` → livello «rapide» (`07-artefatto.ts:76`) |
| Latenza misurata di `sample` (14/12) | `docs/scouting/2026-12-14-pwa-artefatto-claude.md:201` | domanda corta: quick 683/811 ms, default 743–933 ms, complex 1,9–2,9 s |
| Conferma unica in Wind (voce 110) | `07-mascotte.ts:127-134` | «Fatto: …» + Annulla + Modifica nel messaggio |
| PWA con chiave Claude | `su-richiesta/07-aiclaude.ts:19` | Haiku 5.5 a 0,10 $/M in, 0,50 $/M out; tetto 2 $/giorno |

**Conseguenza:** il lavoro non è scrivere un interprete AI, ma **cambiare chi decide**. Oggi `eRapida` manda all'AI solo le frasi *senza* data: proprio i promemoria non ci arrivano mai.

Spazio: `app.js` ha 51 B liberi (gzip); `assistente.js` 5.115/6.144 B (≈1 KB libero); `mascotte.js` 6.310/7.168 B. La logica nuova va in `assistente.js`; in `app.js` servono poche decine di byte, da compensare come nella voce 110.

## Come lo fanno le app

| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Todoist Ramble (AI, voce, 2025–26) | anteprima delle attività mentre parli; niente viene salvato finché non tocchi «Aggiungi»/«Fatto»; correzioni a voce («no, intendevo…») | controllo prima di salvare; più attività da un solo discorso | +1 tocco; 10 sessioni/mese nel piano gratuito | [Todoist help](https://www.todoist.com/help/articles/dictate-to-add-tasks-with-ramble-P1Raq7vVF), [TechCrunch 2026](https://techcrunch.com/2026/01/21/todoists-app-now-lets-you-add-tasks-to-your-to-do-list-by-speaking-to-its-ai/) [C] |
| Todoist Quick Add (classico) | riconoscitore a regole, date evidenziate mentre scrivi | istantaneo | frasi libere lette male | [C] (conoscenza di Claude, 2025) |
| Fantastical | riconoscitore a regole con anteprima dell'evento che si aggiorna a ogni tasto; parole chiave «task», «reminder», «remind me to» per i promemoria; virgolette per proteggere il titolo | anteprima viva, 0 attesa | regole, non comprensione | [Flexibits help](https://flexibits.com/fantastical/help/adding-events-and-tasks) [C] |
| Gemini + Google Calendar | l'AI crea l'evento da chat; correzione in conversazione («è il giorno X») prevista nella guida | frasi libere | errori su «oggi/domani» quando il modello non ha data o fuso giusti | [Google support](https://support.google.com/gemini/answer/15305236) [C]; [forum n8n](https://community.n8n.io/t/issues-with-google-calendar-agent-natural-date-handling-event-id-for-cancel-reschedule/189617), [Make](https://community.make.com/t/next-tuesday-is-parsed-to-the-wrong-date-in-google-calendar/91429) [D] |
| Apple Promemoria / Siri | lettura della data sul dispositivo mentre scrivi, proposta da toccare | offline | [?] dettagli non verificati in questa ricerca |

**Schema comune:** anteprima immediata a regole + AI per la frase libera + un controllo umano prima o subito dopo il salvataggio.

## Cosa dice la ricerca

- **Aritmetica delle date negli LLM:** è il punto debole noto. I banchi Test of Time e MultiTempBench separano «capire il tempo» dal «fare i conti con le date» e trovano errori nei conti; la frammentazione delle date in token abbassa l'accuratezza fino a 10 punti sulle date insolite — [Test of Time, 2024](https://arxiv.org/abs/2406.09170) [B], [MultiTempBench, 2026](https://arxiv.org/abs/2603.19017) [B], [DateAugBench, 2025](https://arxiv.org/pdf/2505.16088) [B]. Nessun banco misura proprio «venerdì prossimo» in italiano [?]. Contromisura già nel prompt: data assoluta, giorno della settimana e i prossimi 8 giorni scritti per esteso, così il modello copia invece di calcolare.
- **Promemoria e memoria prospettica:** legare l'intenzione a «quando» e «dove» (intenzioni di attuazione) migliora il ricordo di fare: d = 0,45 nei giovani adulti, 0,68 negli anziani — [Chen et al., 2015, meta-analisi di 36 confronti](https://research.polyu.edu.hk/en/publications/the-effect-of-implementation-intention-on-prospective-memory-a-sy/) [A]; d = 0,65 su 94 studi sugli obiettivi in generale (Gollwitzer & Sheeran, 2006) [A]. Limite: le meta-analisi in psicologia tendono a sovrastimare; uno studio del 2022 negli anziani non trova effetto significativo [B]. **Per noi:** un promemoria con ora e titolo giusti vale più di uno veloce ma sbagliato; un promemoria rinviato a quando si apre l'artefatto perde valore.
- **Tempi di risposta:** sotto 1 s il flusso non si interrompe, fino a 10 s l'attenzione regge con un segnale di attesa (Nielsen, 1993) [D, regola d'esperienza molto citata]. `sample` misurato a 0,7–0,9 s su domande corte: con il prompt dell'assistente (stima 700–1.000 token in ingresso, ~80 in uscita) la stima è 1–2 s [?, da misurare dal vivo].
- **Conferme e fiducia nell'automazione:** chi si fida dell'automazione controlla meno (automation bias, Parasuraman & Manzey, 2010, revisione) [A per il fenomeno, non misurato su calendari]. Le finestre di conferma ripetute vengono accettate senza leggerle; «annulla» dopo l'azione costa meno di «conferma» prima (Raskin, 2000) [D]. Conclusione: la conferma serve dove c'è un dubbio vero, non a ogni frase.

### Lezioncina di metodo (3 righe)
Un effetto «medio» in una meta-analisi (d ≈ 0,5) significa che il gruppo trattato supera in media il 69% del gruppo di controllo. Ma se gli studi pubblicati sono quelli riusciti (*bias di pubblicazione*), il d vero è più piccolo: per questo si guarda anche lo studio del 2022 che non trova l'effetto, e non si «vende» il numero come certo.

## Valutazione

| Opzione | Efficacia [livello] | Costo (ore) | Token / spesa | Rischi |
|---|---|---|---|---|
| A. Solo locale (oggi) | titoli sbagliati su frasi libere (voce 109) [dato nostro] | 0 | 0 | ogni frase nuova = regola nuova, contro la regola dell'universalità |
| B. Solo AI, senza riserva | frasi libere lette bene [B, con data nel prompt] | ~3 | 1 chiamata «rapide» per frase | offline o AI lenta = promemoria perso |
| **C. AI che decide + locale come anteprima e riserva** | come B, più nessuna perdita | **~7 ±30%** | 1 chiamata per frase; PWA con chiave ≈ 0,00012 $ a frase su Haiku 5.5, **0,0034 $ su Opus 5.5, il predefinito** (vedi «Correzione») | 1–2 s di attesa; discordanze da mostrare |
| D. PWA: frase in coda finché non si apre l'artefatto | AI anche senza chiave | ~5 in più (dipende dal ponte parte 3) | 0 nella PWA | il promemoria «tra un'ora» può scattare quando nessuno ha aperto l'artefatto; doppioni tra coda e locale |

## Proposta di fusione

Si prende:
- **da Fantastical** l'anteprima a regole che si aggiorna a ogni tasto: resta `interpreta()`, 0 ms;
- **da Todoist Ramble e Gemini** l'AI che legge la frase intera e il controllo umano;
- **dalla ricerca** il dove mettere quel controllo: solo quando serve.

Il flusso proposto:
1. **Mentre scrivi:** anteprima locale come oggi, nel campo di Oggi e in Wind.
2. **All'Invio, se c'è l'AI** (artefatto, oppure PWA con chiave, e rete presente): la frase va a `AssistenteAI.capisci`, l'unico interprete AI, lo stesso per i tre ingressi. Mentre aspetta compare «Claude legge…».
3. **Controllo a 0 token tra la lettura di Claude e quella locale:**
   - giorno e ora coincidono (o il locale non ha letto nulla) → il promemoria si crea subito, con «Fatto: … · Annulla · Modifica» come oggi;
   - giorno o ora diversi, data passata o oltre un anno, oppure più azioni nella frase → nulla si crea; un foglio mostra le letture con un tocco per scegliere (quella di Claude in testa).
4. **Riserva:** se la rete manca, Claude non risponde in 5 s o la risposta non è valida, si crea con la lettura locale e il messaggio dice «letto senza AI».
5. **Memoria:** le scelte nel foglio diventano esempi o lezioni in `MemoriaIA` (meccanismo già esistente, nessun archivio nuovo).

Si scarta la coda per l'artefatto (opzione D): un promemoria vale nel suo momento, e la coda creerebbe un secondo flusso e doppioni.

Si aggiunge di nostro:
- il confronto Claude ↔ locale come rilevatore di errori sulle date, a 0 token: è il punto debole noto degli LLM;
- Wind usa per i promemoria l'interprete dell'assistente e non il suo prompt lungo con la guida: meno token e una sola lettura.

## Piano e tattiche

1. **P1 — Chi decide (1,5 h).** `rapidoPer`/`eRapida`: con l'AI disponibile, le frasi da calendario vanno a una funzione nuova `AssistenteAI.calendario(frase, locale)` nel chunk `assistente.js`. In `app.js` restano solo il ramo e l'attesa; i byte si compensano spostando codice in un chunk, misurati. Senza AI tutto resta come oggi.
2. **P2 — Controllo e riserva (1,5 h).** Timeout 5 s, confronto giorno/ora, data plausibile, foglio di scelta riusando `scegliTra`/`foglio`. Niente elenchi di frasi: confronto di campi.
3. **P3 — Wind e assistente (1 h).** Wind chiama la stessa funzione; conferma nel messaggio come nella voce 110; `Locale.capisci` resta la riserva.
4. **P4 — Test (2 h).** Test con `sample` finto (schema di `test/artefatto_motore`): concordanza, discordanza, timeout, rete assente, frase con 2 azioni, data passata; 30 frasi di più ambiti (universalità). Il prompt non cambia, quindi non c'è un banco AI vero in CI; la prova dal vivo delle 30 frasi la fa l'utente nell'artefatto, con un tempo misurato da Invio a «Fatto».
5. **P5 — Allineamento e chiusura (1 h).**
   - tabella ✅/🟡/❌ dei tre ingressi più `eRapida`;
   - voce tutorial in `ELENCO` («Claude legge i tuoi promemoria»);
   - Chromium a 360 px, `prestazioni.py`, CI sul ramo.

Totale ~7 h ±30% (P1–P5), in 2 sessioni.

## Decisioni per l'utente

1. **Conferma:** subito con Annulla se Claude e il locale concordano, foglio di scelta solo se discordano *(consigliata)*; oppure sempre l'anteprima con «Aggiungi», come Todoist Ramble (+1 tocco a ogni promemoria); oppure sempre subito, senza foglio.
2. **PWA:** senza chiave il locale, con la chiave Claude l'AI, a circa 0,0001 $ per frase (stima su Haiku; **corretta sotto: 0,0034 $ con Opus, il modello predefinito**) *(consigliata)*; oppure la PWA sempre e solo locale.
3. **Attesa massima prima della riserva locale:** 5 s *(consigliata: la misura dice 1–2 s, 5 s copre i picchi)*; oppure 3 s o 8 s.

## Decisioni dell'utente (15/12, sera)

1. Conferma: **solo se le letture discordano** (giorno o ora diversi, data passata o oltre un anno, più cose nella frase).
2. PWA: **AI solo con la chiave Claude**, senza chiave la lettura locale.
3. Riserva locale dopo **5 s**.

### Correzione del costo nella PWA, misurata dopo la decisione

Nella valutazione avevo stimato il costo su Haiku 5.5. Il fornitore Claude della PWA (`07-aiclaude.ts:23`) usa invece il modello scelto dall'utente, che di predefinito è **Opus 5.5** (4 $/M in ingresso, 20 $/M in uscita, sforzo `low` per il ruolo veloce). Il prompt dell'interprete misurato nel test è di 1.957 caratteri, circa 560 token (a 3,5 caratteri per token, stima); l'uscita è di circa 60 token.

| Modello | Costo per frase (stima) | 10 frasi al giorno, 30 giorni |
|---|---|---|
| Opus 5.5 (predefinito) | 560 × 4 + 60 × 20 = **≈ 0,0034 $** | ≈ 1,0 $ |
| Haiku 5.5 | 560 × 0,1 + 60 × 0,5 = ≈ 0,00009 $ | ≈ 0,03 $ |

Nell'artefatto la spesa resta 0 $: `sample` consuma il piano Claude. Proposta all'utente, da confermare: nella PWA il ruolo `veloce` usa Haiku (vale anche per le risposte di Wind).

## Esito (P1–P5, commit della voce 116)

- **Un solo punto nuovo**, `AssistenteAI.leggi(frase, locale)` in `assistente.js`, usato dal campo di Oggi (`src/07-rapido.ts:153`) e da Wind (`su-richiesta/07-mascotte.ts:127`). In app.js resta il ramo `Assistente.leggi`, che usa la lettura locale se manca Claude o la rete, o se il chunk non arriva. L'assistente (`chiedi`) manda a Claude anche le frasi «creami un promemoria…».
- **Controllo a 0 token:** date confrontate per campo (giorno e ora), non per parola. La scelta mostra a parole «✨ Claude · …» e «Lettura veloce · …»; la scelta locale diventa una lezione in `MemoriaIA`.
- **Test** `test/promemoria_ai.py`, 31 controlli, 10 s, Chromium a 360 px:
  - PWA con l'API Anthropic simulata: senza chiave, date uguali, date diverse (scelta Claude e scelta locale), data passata, Annulla, 5 s senza risposta, risposta senza evento, due cose nella frase, rete assente, assistente, Wind;
  - artefatto con `sample` finto: livello `quick`, una chiamata.
- **Non provato dal vivo:** il tempo vero di `sample` con questo prompt e la qualità delle letture su 30 frasi reali (criterio di fatto). Lo prova l'utente nell'artefatto.

## Allineamento: interventi confermati dall'utente (15/12, notte)

1. **Parole-comando in `eRapida`** (`src/07-assistente.ts:18`):
   - i verbi di comando (crea, creami, fammi, apri, cerca, trova) contano ovunque nella frase; nomi e domande (quiz, flashcard, carte, appunt, lezione, studia, pacchett, come si, come faccio, dove, cosa) solo in testa;
   - così «domani alle 9 lezione di anatomia» è un evento, mentre «domani crea un quiz sulle leve» resta all'assistente anche senza Claude;
   - se Claude legge un'azione che non è un evento (per esempio un quiz), `leggi` apre il foglio dell'assistente invece della lettura locale.
2. **Haiku per l'interprete nella PWA:** `IA.chiedi(…, { economico: true })` → `AiClaude.invia` usa `claude-haiku-5-5` solo per questa chiamata. Wind e i quiz restano sul modello scelto. Nell'artefatto non cambia nulla (livello `quick`).
3. Anteprima «lo legge Claude»: non fatta, come consigliato.
- Test: `test/promemoria_ai.py` passa a 40 controlli (9 frasi di `eRapida` di materie diverse, modello Haiku, quiz letto da Claude → foglio).

## Fonti

- Todoist, «Dictate to add tasks with Ramble»: https://www.todoist.com/help/articles/dictate-to-add-tasks-with-ramble-P1Raq7vVF [C]
- TechCrunch, 21/01/2026: https://techcrunch.com/2026/01/21/todoists-app-now-lets-you-add-tasks-to-your-to-do-list-by-speaking-to-its-ai/ [C]
- Flexibits, Fantastical: https://flexibits.com/fantastical/help/adding-events-and-tasks [C]
- Google, Gemini e Calendar: https://support.google.com/gemini/answer/15305236 [C]
- Forum n8n / Make su date relative sbagliate: https://community.n8n.io/t/issues-with-google-calendar-agent-natural-date-handling-event-id-for-cancel-reschedule/189617 , https://community.make.com/t/next-tuesday-is-parsed-to-the-wrong-date-in-google-calendar/91429 [D]
- Fatemi et al., Test of Time, 2024: https://arxiv.org/abs/2406.09170 [B]
- MultiTempBench, 2026: https://arxiv.org/abs/2603.19017 [B]
- DateAugBench, 2025: https://arxiv.org/pdf/2505.16088 [B]
- Chen et al., 2015, intenzioni di attuazione e memoria prospettica: https://research.polyu.edu.hk/en/publications/the-effect-of-implementation-intention-on-prospective-memory-a-sy/ [A]
- Koo et al., 2022: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9274250/ [B]
- Gollwitzer & Sheeran, 2006 (d = 0,65, 94 studi) [A, citato dalla stessa ricerca]
- Parasuraman & Manzey, 2010, automation bias [A, conoscenza di Claude]; Nielsen, 1993, tempi di risposta [D]; Raskin, 2000 [D]
- Dati del progetto: `docs/scouting/2026-12-14-pwa-artefatto-claude.md:201` (latenze `sample`), `src/su-richiesta/07-aiclaude.ts:19` (prezzi)
