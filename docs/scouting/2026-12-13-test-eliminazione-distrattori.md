# Scouting — test di eliminazione dei distrattori (13/12/2026)

## Domanda
Le domande «pronte» bocciate dai giudici Opus hanno come primo difetto i distrattori assurdi o deboli: 9/25 bocciate in chimica-it, 14/20 in fisica (giro g57). Il revisore delle correzioni dovrebbe segnarli (`distrattori_deboli`) e sostituirli, ma sulle 23 pronte bocciate per i distrattori ne aveva segnate **0** (voce 76 dell'handoff, misura sui campi `rev` di `coda-57-g57-chimica-it.json` e `coda-26-g57-fisica.json`).
Per chi: lo studente, che con un distrattore assurdo indovina senza aver studiato e quindi non si allena a richiamare.
Criterio di riuscita: sul banco, il nuovo controllo segna ≥ 12 delle 23 bocciate (≥ 50%) e ≤ 10% delle 100 pronte buone; poi, nel giro vero con giudice, la precisione delle pronte sale di ≥ 3 punti con lo scarto che non cresce.

## Già nel progetto
- Prompt del revisore delle correzioni: domanda «distrattori_deboli: true se il distrattore è assurdo o non plausibile» e chiede un sostituto (`src/su-richiesta/07-cervelloquiz.ts:265`). La sostituzione esiste e funziona (`:299-305`), ma il segnale non arriva: 8/96 domande segnate in chimica, 12/166 in fisica, 0 tra le 23 bocciate.
- `FiltroQuiz.daTogliere` (D1, 13/12): toglie a 0 token il distrattore che afferma un estremo nullo o infinito o ripete un'altra opzione. Il laboratorio ne stima +1,3 punti (`2026-12-13-laboratorio-0token.md`).
- Pronte da 4 opzioni ammesse dal 13/12: togliere un distrattore è una riparazione già prevista.
- Scheda «riparazione quiz» (07/12): la correzione funziona quando il segnale viene da fuori del modello, non dallo stesso modello interrogato con un prompt (Kamoi 2024 [A]).
- Scheda «semantica formale» (13/12): da un libro non si dimostra che un distrattore è falso e plausibile; regole linguistiche solo per i difetti di scrittura.

## Come lo fanno le app
| App / strumento | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Aila (Oak National, assistente per docenti con AI) | Un valutatore automatico dei materiali segnala i distrattori come area debole; il team ha corretto il prompt principale | Il problema è stato misurato su larga scala | I docenti giudicano ancora molti distrattori deboli: «opzioni concettualmente troppo diverse» | [Chartered College](https://my.chartered.college/?p=37752), [CEUR 3994](https://ceur-ws.org/Vol-3994/short2.pdf) [C/D] |
| BenchMarker (strumento di ricerca) | Rubrica di 19 regole sui difetti di scrittura + passo «solo opzioni»: un LLM risponde senza la domanda e prova a ricostruirla | Il passo «solo opzioni» è un comportamento, non un giudizio | Pensato per benchmark, non per lo studio; costo per item non dichiarato | [arXiv 2602.06221](https://arxiv.org/pdf/2602.06221) [B] |
| SAQUET | 19 criteri con regole, NLP e verifica LLM solo dove serve | Ibrido, LLM selettivo | «Più di una risposta corretta» resta difficile | [arXiv 2610.04267](https://arxiv.org/pdf/2610.04267) [B] |
| MCQG-SRefine | Critica, correzione e confronto in ciclo, con la plausibilità dei distrattori tra i criteri | Esperti preferiscono le domande raffinate nel 72,5% | Nessuna garanzia sulla critica; costo alto | [arXiv 2410.13191](https://arxiv.org/html/2410.13191) [B] |
| Quizlet, Kahoot AI, Quizgecko | Nessun controllo pubblico dei distrattori trovato | — | — | ricerca senza risultati [?] |

## Cosa dice la ricerca
- **Distrattori plausibili, mai assurdi:** è una delle 31 regole di scrittura validate su 27 manuali e 27 studi — Haladyna, Downing & Rodriguez 2002, *Applied Measurement in Education* 15(3) [A, rassegna]. Il «test di eliminazione» come tecnica di controllo è una conseguenza pratica di questa regola, non un metodo validato a sé [?].
- **Un distrattore che nessuno sceglie non serve:** si definisce non funzionante se lo sceglie meno del 5% degli studenti; nel lavoro di Haladyna e Downing su 477 item, oltre il 38% dei distrattori era non funzionante — [BMC Med Educ 2009](https://link.springer.com/article/10.1186/1472-6920-9-40) [B].
- **Toglierlo non peggiora l'item:** eliminare il distrattore meno funzionante non cambia in modo significativo la difficoltà e lascia gli altri più discriminanti — Rodriguez 2005, meta-analisi [A]; Tarrant & Ware [B]. Tre opzioni sono considerate ottimali — Rodriguez 2005 [A]. **Quindi togliere è una riparazione valida quanto sostituire, e costa 0 token.**
- **Gli LLM giudici sono indulgenti proprio sulla plausibilità:** un giudice Claude-3 Haiku su 6 criteri ha dato «plausibili» quasi tutti i distrattori, letto dagli autori come incapacità di vederli; l'accordo con le persone è più basso sulla plausibilità (κ 0,65) che sull'omogeneità (κ 0,77); il giudice funziona meglio se è forte almeno quanto il generatore — [MDPI Computers 2026](https://www.mdpi.com/2073-431x/15/2/130), [UMich 2024](https://websites.umich.edu/~kevynct/pubs/L_S_2024_WorkInProgress_Question_Generation_CRFinal2.pdf) [B]. **Coincide con la nostra misura: 0/23.**
- **Gli LLM rispondono anche senza la domanda:** con le sole opzioni l'accuratezza supera il caso; non è memoria, sfruttano la dinamica del gruppo di opzioni — Balepur et al. 2024, [arXiv 2402.12483](https://arxiv.org/html/2402.12483v1) [B]. Un risolutore «a libro chiuso» è quindi un sensore di indovinabilità, cioè di distrattori eliminabili.
- **Distrattori LLM e plausibilità:** gli esperti giudicano validi il 70% di domande e chiavi, ma solo il 37% dei distrattori — HEDGE 2024 [B]; meno del 20% degli MCQ LLM passa tutti i controlli e i distrattori implausibili sono il difetto più comune — [scispace](https://scispace.com/pdf/docimological-quality-analysis-of-llm-generated-multiple-hhhelzpsgq.pdf) [C].
- **Effetto sull'apprendimento:** con alternative competitive il quiz aiuta a ricordare anche ciò che riguarda i distrattori; con alternative non competitive l'effetto sparisce — Little & Bjork 2015 [B, un solo gruppo].
- **Non trovato:** nessun lavoro usa un «studente simulato che elimina» come rilevatore di difetti. È una combinazione nuova di pezzi noti: va misurata, non presunta.

## Valutazione
| Opzione | Efficacia [livello] | Costo | Token | Rischi |
|---|---|---|---|---|
| A. Riscrivere la domanda nel prompt del revisore («assurdo?» più insistente) | bassa: i giudici sono indulgenti sulla plausibilità [B], e oggi 0/23 | 0,5 h | 0 in più | nessun segnale esterno: stesso modello, stessa domanda |
| B. Test di eliminazione come giudizio: «chi non ha studiato lo esclude col buon senso? sì/no» per distrattore, nella stessa chiamata | da misurare; resta un giudizio, ma su una previsione concreta | 1 h | +~5% uscita | potrebbe restare indulgente come A |
| C. **Risolutore a libro chiuso:** una chiamata breve per lotto con domanda e opzioni ma **senza fonti**; per ogni domanda indica la risposta e le opzioni che ha escluso **senza conoscenze del libro** | segnale comportamentale, esterno al revisore (Balepur [B]; principio di Kamoi [A]) | 2–3 h | +1 chiamata corta per lotto (~1,5k in, ~0,4k out) | segna anche distrattori esclusi per cultura generale: serve la soglia sul banco |
| D. Riparare togliendo invece di sostituire: il distrattore segnato si toglie (5→4 opzioni) se il revisore non scrive un sostituto valido | Rodriguez 2005 [A]: nessuna perdita di qualità | 0,5 h | 0 | 4 opzioni: probabilità di indovinare 25% invece di 20% |

## Proposta di fusione
**C + D, con B come braccio di confronto sul banco.**
- Da BenchMarker e Balepur prendiamo il segnale comportamentale (rispondere senza informazioni piene), al posto del giudizio sulla plausibilità che la letteratura e i nostri dati danno per inaffidabile.
- Da Rodriguez prendiamo la riparazione: un distrattore eliminabile si sostituisce se il revisore ne scrive uno valido, altrimenti si toglie. Nessuno scarto in più (⭐ scarto minimo).
- Nostro: il controllo vale per qualsiasi libro e materia perché non guarda il contenuto ma il comportamento di un risolutore senza fonti (⭐ universalità); bocciare il distrattore richiede che sia escluso «senza il libro» e non solo «sbagliato».

## Piano e tattiche
1. **Banco (0 €, quota gratuita):** 23 pronte bocciate per i distrattori + 100 buone del giro g57, chimica-it (IT) e fisica (EN), opzioni rimescolate. Bracci A, B, C con il modello del revisore vero (gpt-oss-120b su Groq o Gemini Flash), stesse domande. Misura per braccio: bocciate segnate su 23 (sensibilità) e buone segnate su 100 (falsi allarmi), con IC95%. Soglia: sensibilità ≥ 50% e falsi allarmi ≤ 10%. ~10 chiamate per braccio, sotto l'1% della quota giornaliera. **Dopo U-082** (14/12), per non consumare la quota del giro.
2. Se C passa: bandiera `localStorage` (spenta di serie), chiamata a libro chiuso dopo il revisore cieco, riparazione D; test con mock in `test/` su esempi di almeno due materie.
3. Giro vero chimica-it + fisica con la bandiera accesa + giudice Opus cieco sulle pronte (~2,4k token Opus per domanda, ~180 domande ≈ 430k). Decisione con i numeri: precisione con IC95%, scarto, buone bocciate per errore.
4. Se nessun braccio passa la soglia del banco: la leva si archivia e i distrattori restano al giudizio del revisore.

## Decisioni per l'utente
1. Braccio principale: **C, risolutore a libro chiuso (consigliato)**, perché è l'unico con un segnale esterno al revisore; oppure B, più economico ma ancora un giudizio.
2. Riparazione di un distrattore eliminabile senza sostituto valido: **togliere (consigliato, Rodriguez [A], 0 token)** oppure sospendere la domanda.
3. Momento del banco: **dopo U-082 di domani (consigliato)**, oppure stanotte con il rischio di consumare quota utile al giro delle 10:00.

## Fonti
Haladyna, Downing & Rodriguez 2002, Applied Measurement in Education 15(3):309-333 · Rodriguez 2005 (tre opzioni, meta-analisi) · [Tarrant, Ware & Mohammed 2009, BMC Med Educ](https://link.springer.com/article/10.1186/1472-6920-9-40) · [Balepur et al. 2024, arXiv 2402.12483](https://arxiv.org/html/2402.12483v1) · [BenchMarker, arXiv 2602.06221](https://arxiv.org/pdf/2602.06221) · [SAQUET/QA, arXiv 2610.04267](https://arxiv.org/pdf/2610.04267) · [MCQG-SRefine, arXiv 2410.13191](https://arxiv.org/html/2410.13191) · [Distrattori multimodali, MDPI Computers 2026](https://www.mdpi.com/2073-431x/15/2/130) · [UMich 2024](https://websites.umich.edu/~kevynct/pubs/L_S_2024_WorkInProgress_Question_Generation_CRFinal2.pdf) · [Distrattori matematica LLM, arXiv 2404.02124](https://arxiv.org/html/2404.02124) · [Aila, Chartered College](https://my.chartered.college/?p=37752) · [Aila, CEUR 3994](https://ceur-ws.org/Vol-3994/short2.pdf) · [Qualità docimologica MCQ LLM](https://scispace.com/pdf/docimological-quality-analysis-of-llm-generated-multiple-hhhelzpsgq.pdf) · Kamoi et al. 2024, TACL (arXiv 2406.01297) · Little & Bjork 2015.

## Decisioni dell'utente (13/12 sera)
1. Controllo: **C, risolutore a libro chiuso.**
2. Distrattore eliminabile senza sostituto valido: **si toglie** (5 → 4 opzioni).
3. Banco: **dopo U-082** (14/12, dopo il giro delle 10:00 UTC), con la quota gratuita.

## Aggiornamento (13/12 notte, prima dei dati)
- Misura a 0 token: `FiltroQuiz.daTogliere` (D1, nell'app dal 13/12, assente nel giro g57) toglie già un distrattore in **11/23** bocciate e **5/100** buone.
- **Criterio secondario (utente):** il braccio C deve trovare **≥ 6 delle 12** bocciate che D1 non prende. Il criterio principale resta quello della scheda.
- Il banco usa le chiavi **groq,gemini**, perché Cohere esce dall'app (scelta dell'utente). In g57 Cohere serviva gran parte delle correzioni: il braccio A rifatto oggi è il confronto equo, non lo 0/23 di g57.
- **Momento (utente):** domani mattina, 14/12. Script: `test/corpus/lab/eliminazione.py`.
