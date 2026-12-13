# Scouting — quiz dell'unità per livello (U-082 resto) (13/12/2026)

## Domanda
Nel foglio «Quiz» di una voce del piano AI (L1 Comprensione, L2 Elaborazione, L3 Applicazione, L4 Transfer, Ripasso) lo
studente vede sempre lo stesso quiz dell'unità. Quali domande proporre a ogni ritorno, e cosa fare quando un livello ne ha poche?
**Criterio di «fatto»:** a parità di quiz, una voce L3 propone in testa domande di applicazione (Bloom ≥ 3) se esistono, e dice
quante sono di ripiego; una voce L1 propone richiamo e comprensione; i ripassi restano «nuove o sbagliate». Test rosso → verde.

## Già nel progetto
- **Livelli del piano ≠ livelli delle domande.** Voce: `livelloCognitivo` 1–4 = Comprensione, Elaborazione, Applicazione,
  Transfer (`07-pianificatore.ts:130,134`; quote di tempo 40/25/20/15%). Domanda: `bloomLevel` 1 richiamo, 2 comprensione,
  3 applicazione/calcolo, 4 analisi (`07-neuro.ts:213`). Serve una corrispondenza, non l'uguaglianza.
- **Livello di ogni domanda:** `Neuro.bloom(d)` (`07-neuro.ts:40-47`), scritto o stimato, mai assente. Il record `qdom` lo copia
  così com'è (`su-richiesta/07-archivioquizscrivi.ts:36`): stesso valore per costruzione.
- **Distribuzione reale delle pronte** (giudici ciechi, 12/12, `quiz-variante-L.md:250`): motore BCF richiamo 77%, applicazione 8%,
  il resto comprensione; braccio A 52/25/23%. Criterio 5 del cancello (≥ 15% applicazione) rosso (`piano-spedizione.md:29`).
  Su un quiz da 200: ~154 richiamo, ~30 comprensione, ~16 applicazione, analisi quasi 0.
- **U-082 passo S** (09/12): riga «nuove o sbagliate» = mai viste, poi sbagliate l'ultima volta (`CreaQuiz.daRifare`,
  `07-creaquiz.ts:649`), mostrata dopo il primo giro (`su-richiesta/07-quizpiano.ts:96`). Test `test/u082_nuove_sbagliate.py`.
- **uid in due modi:** `r.uid || voceId.split('~')[2]` in `07-quizpiano.ts:89` e `07-archivioquizscrivi.ts:19`.
- **Pesi:** `quiz-piano.js` 5.109 / 5.120 B gzip (11 B di margine), `app.js` 307.080 / 307.200 B (120 B).
- Micro-quiz della banca: 5/6/8 domande per intensità (`07-pianificatore.ts:605-607`); il foglio della voce oggi non ha tetto.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Khan Academy (+ Khanmigo) | Livello della competenza (Familiar → Proficient → Mastered) sull'esito; la prova più alta alla fine dell'unità; un errore fa scendere di un passo; dal 2025 una domanda bonus dopo un errore | chiaro, il decadimento forza il ripasso | regole cambiate più volte | support.khanacademy.org 2018-2025, blog 2025 [C] |
| Quizlet Learn | Dalla scelta multipla allo scritto sulla stessa voce finché è padroneggiata; tipi di domanda scelti dallo studente | pochi tocchi, lo sforzo cresce | gratis solo pochi giri | help.quizlet.com [C], campustechnology 2017 [D] |
| Brainscape | Nessun livello cognitivo: fiducia 1–5 decide il ritorno; con molte carte a 1 blocca le nuove | 1 tocco per carta, niente sovraccarico | misura la fiducia, non la profondità | brainscape.com/academy [C] |
| AMBOSS (medicina) | Difficoltà 1–5 dai dati degli utenti; sessioni adattive che partono dalle lacune; filtro manuale | difficoltà misurata | «adattivo» descritto solo dal venditore | support.amboss.com [C] |
| Anki | Mazzi filtrati per tag/stato, scelti a mano | qualsiasi criterio | ricerca da scrivere, molti tocchi | docs.ankiweb.net [C], forum [D] |
| Moodle Adaptive / OpenEduCat AI | Etichetta di difficoltà o di Bloom per domanda; il docente sceglie intervallo o distribuzione | etichette esplicite | non è studio ripetuto | wiki Moodle, openeducat.org [C] |

Schemi ricorrenti: la progressione va dal basso verso l'alto sulla stessa competenza; un errore costa un passo indietro, non un
azzeramento; c'è quasi sempre un filtro manuale. **Nessuna fonte descrive il ripiego quando un livello è esaurito** [D, deduzione].

## Cosa dice la ricerca
- **Richiamo di soli fatti → domande di ordine superiore: nessun beneficio affidabile; quiz di ordine superiore e quiz misti sì.**
  Il misto è il migliore sulle domande di ordine superiore nell'esperimento in classe. — Agarwal 2019, J Educ Psychol 111:189,
  doi:10.1037/edu0000282 [B]. Limite: 2 esperimenti di laboratorio + 1 in classe, intervalli brevi; d non trovato nel testo letto.
- **Non serve finire i fatti prima dell'ordine superiore** (stessa fonte) [B]; esami di livello alto aumentano comprensione e memoria
  dei contenuti in biologia introduttiva — Jensen, McDaniel et al. 2014, Educ Psychol Rev, doi:10.1007/s10648-013-9248-9 [B].
- **Effetto della prova:** g = 0,50 contro il ristudio — Rowland 2014, Psychol Bull 140:1432 [A].
- **Transfer del recupero:** d medio ≈ 0,40 su 192 effetti; più forte tra formati diversi e verso domande di applicazione e
  inferenza; nullo senza i moderatori — Pan & Rickard 2018, Psychol Bull 144:710, doi:10.1037/bul0000151 [A].
- **Ripassi:** variare la forma aiuta il transfer (Pan & Rickard 2018 [A]); Butler 2010 [B] trova transfer dal recupero ripetuto,
  van Eersel 2016 [B] lo trova molto più piccolo con un controllo migliore: pesa di più la replica.
- **Livelli di Bloom mescolati nella stessa sessione:** studi diretti non trovati; il dato più vicino è il quiz misto di Agarwal [B].
- **Numero minimo di domande per livello:** non trovato in letteratura; ogni soglia è una scelta di progetto [D].

## Valutazione
| Opzione | Efficacia [livello] | Costo | Peso/token | Rischi |
|---|---|---|---|---|
| 1. Filtro rigido (L3 → solo Bloom 3) | richiamo puro non porta a L3 [B], ma il filtro rigido toglie il misto [B] | ~1 h | +~150 B, 0 token | con l'8% di applicazione, L3/L4 vuote o da 2–3 domande |
| 2. **Fascia del livello + misto + ripiego** | misto ≥ tipo singolo sull'ordine superiore [B]; transfer verso applicazione [A] | ~1–1,5 h | +~350–450 B in `quiz-piano.js` (oltre il tetto di 5 KB), 0 token | proporzioni scelte da noi [D] |
| 3. Generare domande del livello mancante | migliore sul livello alto [B] | 3–5 h (prompt, coda, cancello) | token AI | tocca il motore quiz, fermo sul cancello |
| 4. Lasciare il quiz uguale per tutti | — | 0 | 0 | U-082 resta aperto |

## Proposta di fusione
- **Da Khan e Quizlet:** progressione dal basso verso l'alto sulla stessa unità; **da Agarwal:** ogni sessione è mista, con il
  livello della voce in testa; **da Brainscape/Khan:** dentro la fascia prima le mai viste, poi le sbagliate, poi le giuste.
- **Noi:** ripiego sui livelli vicini detto a parole («6 di applicazione + 14 di ripiego»), perché nessuna app lo risolve.
- **Corrispondenza proposta (voce → Bloom in testa, poi il resto):**
  | Voce | In testa | Ripiego e misto |
  |---|---|---|
  | L1 Comprensione | 1–2 | 3 |
  | L2 Elaborazione | 2–3 | 1 |
  | L3 Applicazione | 3–4 | 2, poi 1 |
  | L4 Transfer | 4, poi 3 | 2, poi 1 |
  | Ripasso | invariato: «nuove o sbagliate», tutti i livelli | — |
- **Sessione da 20 domande:** fino a 14 (70%) dalla fascia, il resto dagli altri livelli; se la fascia ne ha meno, il ripiego riempie.
- **Livello letto dal quiz riempito dall'archivio** (`Neuro.bloom(d)`): per i quiz migrati è il `bloomLevel` del record `qdom`, per
  quelli non ancora migrati vale lo stesso, quindi nessun quiz sparisce. Il segno «stimato» = domanda senza `bloomLevel` scritto.
- **Interfaccia:** per le voci L1–L4 la riga in testa diventa «▶ <quiz> · L3 Applicazione», anche al primo giro, al posto di
  «nuove o sbagliate»; il quiz intero resta. Sempre 2 righe per quiz: nessuna soglia della regola del menu superata.
- **Scartati:** filtro rigido (opzione 1: vuoto con i dati reali); generazione per livello (opzione 3: va nel motore, dopo il cancello).
- **uid in un modo solo:** `ArchivioQuiz.uidDi(r)` in `app.js`, usato da `07-quizpiano.ts` e da `07-archivioquizscrivi.ts`.

## Piano e tattiche
1. Test rossi: funzione pura `QuizPiano.perLivello` nella suite Node (fasce, misto, ripiego, ordine mai viste → sbagliate → giuste,
   esempi di due materie); E2E a 360 px con una voce L1, una L3 e un ripasso.
2. `ArchivioQuiz.uidDi` + i due punti che lo usano (intervento 2).
3. `perLivello` in `su-richiesta/07-quizpiano.ts` e la riga del foglio; `u082_nuove_sbagliate.py` aggiornato dove cambia la riga.
4. Pesi, `tutti.sh`, CI, Chromium a 360 px, tabella di allineamento, handoff.

## Decisioni per l'utente
1. Corrispondenza voce → Bloom della tabella sopra (consigliata) o filtro rigido.
2. Sessione da 20 domande (consigliata), dai minuti della voce, oppure tutte quelle della fascia.
3. Tetto di `quiz-piano.js` da 5 a 6 KB gzip (oggi a 11 B dal tetto; stima +350–450 B).
4. Ripassi invariati (consigliato) o misti per livello.

## Fonti
- Agarwal 2019: https://doi.org/10.1037/edu0000282 — sintesi dell'autrice: https://retrievalpractice.org/blooms
- Jensen et al. 2014: https://doi.org/10.1007/s10648-013-9248-9
- Rowland 2014: https://pubmed.ncbi.nlm.nih.gov/25150680/
- Pan & Rickard 2018: https://doi.org/10.1037/bul0000151
- Butler 2010: https://profiles.wustl.edu/en/publications/repeated-testing-produces-superior-transfer-of-learning-relative-/
- van Eersel et al. 2016: https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2016.01977/full
- Khan Academy: https://support.khanacademy.org/hc/en-us/articles/115002552631 ; https://blog.khanacademy.org/need-to-know-summer-2025-smarter-assignments-and-bonus-practice-questions
- Quizlet: https://help.quizlet.com/hc/articles/360030986971
- Brainscape: https://www.brainscape.com/academy/comparing-spaced-repetition-algorithms/
- AMBOSS: https://support.amboss.com/hc/en-us/articles/360035679652
- Anki: https://docs.ankiweb.net/manual/filtered-decks
- Moodle Adaptive Quiz: https://github.com/middlebury/moodle-mod_adaptivequiz/wiki/Assigning-Tags-to-Questions
- OpenEduCat: https://openeducat.org/ai-powered-quiz-generator/

## Fatto (13/12, commit b6b343b) e allineamento
Scelte dell'utente: fascia + misto, 20 domande, ripassi invariati, tetto `quiz-piano.js` 5 → 6 KB (oggi 5.827 B).
Codice: `su-richiesta/07-quizpiano.ts:65` (`st`), `:67` (`daRifare`, spostato da `app.js`), `:77` (`perLivello`), `:114` (livello della
voce, ripassi esclusi), `:121` (riga «▶ <quiz> · L<n>»); `07-archivioquiz.ts:50` (`uidDi`), usato in `07-quizpiano.ts:112` e
`07-archivioquizscrivi.ts:19`. Test: `test/quizlivello.mjs` 13/13 (base 0/13), `test/u082_livello.py` a 360 px (base: interrotto).

| Strumento | `file:riga` | Dati | Flusso | Interfaccia |
|---|---|---|---|---|
| Foglio Quiz della voce | `su-richiesta/07-quizpiano.ts:65-86,112-124` | ✅ livello = `Neuro.bloom` = `bloomLevel` del record | ✅ | ✅ 2 righe per quiz, come prima |
| Scrittura per record | `su-richiesta/07-archivioquizscrivi.ts:19` | ✅ `uidDi` | ✅ | — |
| Esporta «Bloom 3-4» | `07-quizapp.ts:227-232`, `07-neuro.ts:409` | ✅ `Neuro.bloom` | ✅ | ✅ |
| Copertura Bloom della pipeline | `07-neuro.ts:420-424` | ✅ `Neuro.bloom` | ✅ | ✅ |
| Statistiche per l'analisi degli errori | `su-richiesta/07-strumentiquiz.ts:80,93` | ✅ 13/12 `Neuro.bloom` (era `LV_NUM`, Trabocchetto 3, Problema 4); guardia in `test/quizlivello.mjs` | ✅ | ✅ |
| Coda per unità del piano | `su-richiesta/07-pianificazionequiz.ts:55,95` | ✅ 13/12 il livello L3–L4 va dalla quota (`bersaglio`) al lavoro (`lavoriDaPiano`) al generatore (`CodaQuizRunner.indicazioni`: «almeno un terzo Applicativo o Problema»); **da misurare** con i giudici ciechi (precisione, scarto, quota di applicazione) | ✅ | ✅ |
| Righe «▶ quiz» nel foglio della voce | `su-richiesta/07-quizpiano.ts:121-124` contro `su-richiesta/07-crea.ts:85` | ✅ | ✅ | ✅ 13/12 tocco prolungato: varianti, Esporta, Elimina in fondo con conferma; tutorial `lungoquizvoce` |
| Micro-quiz della banca (voci G2) | `07-creaquiz.ts:617-621` | ✅ voci senza livello | ✅ | ✅ |
| Quiz da rifare, Studia ora | `07-quizrifare.ts`, `su-richiesta/07-sessionestudioui.ts:79-88` | ✅ scelgono per ripasso a intervalli, non per voce | ✅ | ✅ |

Interventi proposti, in ordine (dati, flusso, interfaccia), ognuno da confermare:
1. `07-strumentiquiz.ts:80,93`: livello da `Neuro.bloom` (un solo calcolo del livello). ~10–15 min, 0 token.
2. Coda per unità: quando il piano ha voci L3/L4, chiedere al generatore una quota di domande di livello 3–4. Tocca il prompt del
   motore quiz: va misurato con i giudici ciechi (criterio 5 del cancello, ≥ 15% applicazione; oggi 8%). ~2–4 h più un giro di misura.
3. Tocco prolungato sulle righe «▶ quiz» del foglio della voce, con le voci di «Quiz creati in app» e la voce tutorial in `ELENCO`.
   ~30–45 min.
