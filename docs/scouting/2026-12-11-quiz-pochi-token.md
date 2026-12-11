# Scouting — quiz con il minimo di token AI (11/12/2026)

## Domanda
Generare le domande sulle fonti caricate spendendo il minimo di token AI, cioè col massimo di lavoro fatto da codice deterministico,
senza scendere sotto le soglie già decise: precisione ≥ 80% dai giudici ciechi (IC95%), scarto minimo, regola dell'universalità
(qualsiasi libro, in italiano o in inglese).
**Criterio di fatto:** token d'ingresso per domanda pronta in calo, misurato a parità di libri. Precisione Opus ≥ 80% e scarto ≤ quello del giro di confronto.

## Già nel progetto (dati nostri)
- **Giro v5, 6 libri, 210 pronte su 288 candidate.** Ingresso di **7.358 caratteri per domanda pronta (≈ 2.450 token a 3 car/token)**:
  correzioni 43% (11.459 car/chiamata), scrittura 32% (7.025), revisore cieco 25% (5.532). Uscita della scrittura ≥ 741 token per pronta
  (155.637 dichiarati, Cohere non dichiara sempre). Fonte: `test/artifacts/coda-2*-v5-*.json`, campo `chiamateTutte` [B, misura nostra].
- **Dentro le chiamate (v5, 0 token):** revisore cieco 5.072 car/chiamata, di cui domande 2.020 (40%) e fonti+istruzioni 3.052;
  controllo delle correzioni 11.459 car/chiamata (~3,6 domande): ogni domanda pesa 1.681 car, di cui «perché» dei distrattori 485 (29%),
  passaggi 420 (25%), domanda+opzioni 291 (17%), citazioni 228; il resto sono le pagine citate intere e le istruzioni.
  **Candidate per pronta 1,37** (288/210): ogni scarto costa i token di una domanda intera.
- **Le FONTI viaggiano tre volte:** scrittura (pagine intere), revisore cieco (pagine intere), correzioni (pagine citate) — `07-cervelloquiz.ts:87`, `:181`, `:236-243`.
- Le regole fisse della scrittura pesano ~3.000 caratteri a ogni chiamata (`REGOLE_CERVELLO`, `07-codaquizrunner.ts:135`), pari al ~43% dell'ingresso di una scrittura.
- Precisione Opus v5 **81%**; v6c fisica-it **67% [45-83]** (distrattori il punto debole). Scarto v5 27% (0,08–0,36).
- Punteggio locale a 12 segnali per prevedere il giudizio di Opus: **AUC 0,64** (0,59 lasciando fuori un libro) → un filtro locale non sostituisce il revisore (handoff 28).
- Variante B «fatti ancorati» (`93ad31c`, spenta): chiamata 1 estrae i fatti, chiamata 2 scrive una domanda per fatto con il solo fatto e il contesto. A/B ancora da misurare.
- **Frasi «da domanda» trovate a 0 token con regole di lingua** (definizioni, copula, numero+unità, causa) per unità:
  Biologia Fasano (IT) **2–7**, fisica-it 8–17, chimica-it 10–22, economia (EN) 9–23, farmacologia (EN) 13–37, fisica (EN) 25–54.
  Sul libro dell'utente un motore solo a regole non arriva a 12 domande per unità.
- **Cache del prompt su Groq (misura 11/12, n=1):** un prefisso ripetuto conta tutto nel limite al minuto (6.510→5.474 token rimasti,
  1.490 della chiamata meno ~400 rientrati in 3 s). Nessun risparmio di quota [B, misura nostra].
- **Token reali (Groq, 11/12):** italiano piano 2,7–3,4 caratteri per token, testo scientifico denso 1,31–1,40. L'app stima 3,5 (corretto dal 413 in `d9e281a`).

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Quizlet (Magic Notes) | LLM per guida, carte e test dal file | volumi | limiti mensili, modello non dichiarato | help.quizlet.com [C] |
| RemNote | carte AI a crediti (Free 5 esecuzioni ≤ ~250 parole) | costo trasparente | tetto bassissimo | remnote.com/pricing [C] |
| Quizgecko | MCQ, V/F, cloze, matching con LLM | molti formati | allucinazioni su testi tecnici; 3 quiz/mese gratis | blog [C], recensioni [D] |
| Quillionz | l'utente sceglie le parole chiave, poi la generazione | meno token, controllo umano | ~70% di accuratezza riportata | Common Sense [D] |
| Anki / Moodle Cloze | cloze a mano, 0 token | gratis, preciso | lavoro dell'utente | docs.moodle.org [C] |
| KGQuest (ricerca) | template a regole per gruppo, LLM su UNA domanda per gruppo | 80–90% con i soli template, minuti invece di ore | serve un grafo di conoscenza, non un libro qualsiasi | arXiv 2511.11258, riassunto [C] |

## Cosa dice la ricerca
- **Solo regole (senza LLM):** domande wh- accettabili 27%, 52% tra le migliori classificate — Heilman & Smith 2010 [B]. Cloze: 38% di vuoti buoni — Becker 2012 [B]; con frase scelta da un manuale di chimica, frasi buone 79–92%, chiavi buone 84–94%, item utili **75,8%** — Agarwal & Mannem 2011 [B]. **Nessuna fonte letta arriva a ≥ 80% con un metodo solo a regole.**
- **Distrattori dal testo o da un corpus:** 29% problematici (contro 19% di quelli umani); il difetto tipico è il quasi-sinonimo della chiave — Susanti 2018 [B]; la survey 2024 li giudica spesso poco plausibili — Alhazmi 2024 [A].
- **LLM:** 81,7% di MCQ che passano tutti i criteri (GPT-4, corsi di Python) — Doughty 2024 [B]; con l'autocritica gli esperti la preferiscono nel 70–80% dei confronti, ma il 7,5% ha errori di fatto — MCQG-SRefine 2024 [B].
- **Pipeline ibride:** sono le più promettenti (regole per frase e chiave, LLM per verifica o rifinitura). **Non ho trovato dati di costo** [?]. In un caso il pre-filtro costava più della finestra scorrevole (SwissText 2026 [C]): il risparmio va misurato.
- **Didattica:** il test di pratica batte il ristudio, g ≈ 0,5–0,6 — Adesope 2017 [A], Rowland 2014 [A]. Richiamo (completamento) ≥ scelta multipla quando l'informazione è recuperabile — McDaniel 2007, Greving 2018 [B]. Distrattori competitivi utili solo con feedback — Little & Bjork 2015 [B]. Quiz solo fattuali non si trasferiscono a prove di livello alto — Agarwal 2019 [B].

## Valutazione
| Opzione | Efficacia [livello] | Costo (stima) | Token d'ingresso (stima) | Rischi |
|---|---|---|---|---|
| A. Solo regole (cloze e distrattori locali) | ≤ 76% di item utili [B] | 2–3 giorni | 0 | sotto soglia; 2–7 frasi per unità sulla Fasano |
| B. Controllo delle correzioni sulle frasi citate ± 2 vicine invece delle pagine intere (il revisore cieco resta com'è: lì le fonti sono solo ~2.000 car e la finestra per 6 domande non costa meno) | da misurare; il revisore vede ancora le prove | ~3 h, ~30 righe | **≈ −9% del totale** [?] | il revisore non vede un distrattore vero altrove nell'unità |
| C. Regole della scrittura accorciate (lo schema JSON impone già la forma) | neutra se le regole tolte sono già nello schema | ~2 h | −7% | regressioni di forma (si vedono sul banco) |
| D. Frasi scelte in locale per la scrittura (punteggio, non filtro; ripiego sulle pagine intere) | frasi buone 79–92% [B] | ~4 h | −15/−25% sulla scrittura [?] | copertura dell'unità; poche frasi nei testi italiani |
| E. Completamenti a 0 token dalle definizioni, poi revisore sottile | utili 38–76% prima della revisione [B] | ~1 giorno | ~0 in scrittura, revisore piccolo | domande banali, risposta ambigua; poche per unità |
| F. «Perché» dei distrattori (`ew`) scritto solo quando lo studente sceglie quel distrattore (1 su 4, ~30% di errori → ~8% del volume di oggi) | feedback ancora presente al momento dell'errore [B]; i passaggi della corretta restano | ~4 h + interfaccia | **≈ −8% d'ingresso e ≈ −20/−25% d'uscita** [?] | serve la rete a fine quiz (offline niente «perché» nuovo); il secondo revisore oggi controlla gli `ew` |
| I. Meno scarto (riparare invece di riscrivere, regola ⭐) | precisione invariata | già in corso | **ogni punto di scarto in meno = −1,4% di token** | — |
| G. Punteggio locale per saltare il revisore | AUC 0,64 sui nostri dati [B] | — | — | **scartata** |
| H. Cache del prompt | nessun risparmio di quota su Groq [B, n=1] | — | — | **scartata** |

## Proposta di fusione
**B + C subito, I sempre, D dopo la misura, E come aggiunta, F solo con il sì dell'utente (cambia il feedback); A, G, H scartate.**
- Da KGQuest e Agarwal si prende la parte deterministica: scelta della frase e della chiave a regole, citazione esatta già garantita da `⟨n⟩`.
- Dagli LLM si tiene solo ciò che le regole non sanno fare sopra l'80%: scrivere i distrattori competitivi e giudicare.
- Ogni chiamata deve vedere solo le frasi che le servono.
- **Stima del guadagno** [?], da confermare col giro di misura (la prima stima di −50% era sbagliata: nel revisore le fonti pesano poco):
  B+C ≈ −16% d'ingresso (da ~2.450 a ~2.050 token per pronta); con F ≈ −24% d'ingresso e ≈ −20/−25% d'uscita (≈ 1.850 + ~560);
  con D ≈ −30/−35% d'ingresso. Con i 2 modelli Groq (200k token/giorno ciascuno, ingresso+uscita ≈ 3.200 per pronta oggi): da ~125 a ~165–190 pronte al giorno solo con Groq.
  Il resto del tetto lo danno Gemini e Cohere (quote a richieste, non a token).

## Piano e tattiche
1. **Banco a 0 token** su `chiamateTutte` del v5/v6e. Ricostruire i prompt di B e C e misurarne i caratteri; nessuna chiamata.
2. **B.** Il controllo delle correzioni riceve, per ogni domanda, le frasi citate più le 2 precedenti e le 2 successive, numerate, al posto delle pagine intere. Test E2E con mock: il prompt non contiene più le pagine intere; precisione invariata sul banco del filtro.
3. **C.** Regole accorciate. Si tolgono solo quelle già imposte dallo schema, prova `quiz_schema` e banco.
4. **Giro vero A/B**, 2 libri (biologia-it e fisica in inglese), 12 domande × 3 unità, stesse chiavi. Misure: token/pronta, scarto, giudici ciechi Opus+Sonnet con IC95%.
5. **D ed E** solo se il punto 4 conferma la precisione; F solo su decisione dell'utente.
Vincolo: `quiz-cervello.js` è a 23,995/24 KB. B e C vanno fatti senza crescere (oppure con il tetto alzato dall'utente).

## Aggiunta 11/12 sera: variante L e prova vera
**Richiesta dell'utente:** domande fatte senza AI, AI solo come revisore delle regole quiz.
**Prova vera int1** (Groq, Gemini e Cohere; Biologia Fasano; 3 unità × 8 domande): 24 pronte su 24, 30 candidate, scarto 20%, 9 riparate.
- Ingresso: 8.213 caratteri per pronta, così ripartiti: correzioni 49%, scrittura 27%, revisore 23%.
- Conferma il dato v5 (43/32/25): **la voce più cara è il controllo delle correzioni, non la scrittura.**
- I token di Cohere risultavano 0 su 14 chiamate (streaming senza `include_usage`), corretto in f588179.

**Variante L** = frase, chiave e domanda scelte in locale (citazione `⟨n⟩` esatta) + distrattori candidati presi dai termini dello stesso tipo nel libro + un'unica chiamata AI che revisiona con le regole quiz e ripara il campo difettoso.
- Tetto teorico del risparmio: −27/−32% (la sola scrittura). Arriva a −50/−75% [?] solo se le domande locali richiedono meno correzioni.
- Rischi: con le sole regole gli item utili sono il 27–76% [B] e i distrattori problematici il 29% [B]; le frasi candidate sulla Fasano sono 2–7 per unità; le domande sono di richiamo più che di applicazione.

**Soglie pre-registrate** (fissate prima della misura, non si spostano dopo):
- L si adotta solo con precisione ≥ 80% (giudici ciechi, IC95%), scarto ≤ quello di B+C e volume ≥ 200 domande per libro, su almeno un libro italiano e uno inglese.
- Altrimenti L resta solo dove regge (per unità), il resto passa a B+C.

## Decisioni per l'utente
1. B+C subito (consigliato) o prima l'A/B della variante «fatti ancorati»?
2. Tetto di `quiz-cervello.js`: 24 → 25 KB, oppure spostare codice in un chunk nuovo?
3. F («perché» dei distrattori su richiesta): sì o no? Cambia ciò che lo studente vede subito dopo un errore.
4. Giudici Opus per il giro di misura: costo stimato da confermare prima del lancio.
5. Variante L come terzo braccio dell'A/B (consigliato) oppure subito al posto della scrittura AI?

## Fonti
Heilman & Smith 2010 https://aclanthology.org/N10-1086/ · Becker et al. 2012 https://aclanthology.org/N12-1092/ · Agarwal & Mannem 2011 https://aclanthology.org/W11-1407/ ·
Susanti et al. 2018 https://pmc.ncbi.nlm.nih.gov/articles/PMC6294274/ · Alhazmi et al. 2024 https://arxiv.org/abs/2402.01512 · Awalurahman & Budi 2024 https://pmc.ncbi.nlm.nih.gov/articles/PMC11623049/ ·
Doughty et al. 2024 https://arxiv.org/abs/2312.03173 · MCQG-SRefine 2024 https://arxiv.org/pdf/2410.13191 · Kurdi et al. 2020 https://link.springer.com/10.1007/s40593-019-00186-y (non letto per intero) ·
Adesope et al. 2017 https://doi.org/10.3102/0034654316689306 · Rowland 2014 https://pubmed.ncbi.nlm.nih.gov/25150680/ · McDaniel et al. 2007 https://pmc.ncbi.nlm.nih.gov/articles/PMC2527983 ·
Greving & Richter 2018 https://pmc.ncbi.nlm.nih.gov/articles/PMC6288371 · Little & Bjork https://bjorklab.psych.ucla.edu/wp-content/uploads/sites/13/2017/01/LittleBjorkMC2014.pdf ·
KGQuest https://www.alphaxiv.org/overview/2511.11258 · SwissText 2026 https://preview.aclanthology.org/ingest-swisstext/2026.swisstext-1.4.pdf · RemNote https://remnote.com/pricing · Quizlet https://help.quizlet.com/hc/articles/18312306436365
