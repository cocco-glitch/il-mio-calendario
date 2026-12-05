# Scouting — quiz sempre completi, coda «da rivedere», interfaccia senza chiavi (04/12/2026)

## Domanda
Chi chiede 20 domande ne riceve 15–17 pronte; le altre 3–5 restano «da rivedere» in pannelli separati, ciascuno con il suo «Rigenera questa domanda», che spesso dà di nuovo una domanda sbagliata. Obiettivo:
1. arrivare a 20/20 senza interventi;
2. le domande rimaste in coda si rigenerano tutte con 1 tocco e tornano nel quiz al loro posto;
3. l'interfaccia di generazione è semplice, senza chiavi o quote in vista, e senza conferme quando un fornitore AI raggiunge il limite.

**Criterio misurabile.** Con l'AI simulata che sbaglia il 25% delle domande al primo giro, 20 richieste danno ≥ 19 pronte al primo passaggio e 20 dopo «Rigenera tutte»; 0 tocchi durante un limite 429; ≤ 7 controlli in vista nel foglio di generazione.

## Già nel progetto
- **Due motori per la stessa cosa** (contro la regola «una sola interfaccia»):
  - `CreaQuiz.crea` (`07-creaquiz.ts:208-345`) è il motore immediato, usato da Crea quiz, dal quiz dell'unità del piano e dal quiz dall'indice. Genera a blocchi di 6, fa i controlli locali (`controlla`), poi il revisore indipendente, e al massimo 3 giri.
  - `CodaQuiz` + `CodaQuizRunner` (chunk `strumenti-quiz.js`) è il motore a coda persistente della P0 (decisione 21/11). Ha i micro-batch, la ripresa, il lease, lo stato per domanda `da_correggere`/`da_rivedere`, la correzione con al massimo 3 tentativi, e già `rigeneraDomanda` e `riprovaCorrezione`.
- **Causa del 16/20** (`07-creaquiz.ts:270-291`):
  - Una domanda «sospesa» (esito del revisore mancante, copertura non confermata, revisione interrotta) va subito «da rivedere» e conta come posto occupato: `riservate = buone.concat(mancanti)`. Quindi il motore non ne genera una sostitutiva.
  - Le domande ancora «ko» al 3° giro sono scartate senza rimpiazzo.
- **Rigenerazione manuale** (`07-creaquiz.ts:363-409`):
  - Una domanda per volta: ogni tocco rifà l'intera pipeline (rilegge le fonti, genera, controlla, revisiona).
  - Se non passa, dà l'errore «Sostituzione non approvata» e la domanda resta lì.
  - Chiede a Drive il tipo di ogni fonte (`Drive.api('files/…')`), quindi con i PDF locali di un ospite può fallire.
- **Limiti dei fornitori AI**:
  - `IA.chiedi` gestisce già quote, 429 e passaggio a un altro fornitore senza chiedere nulla (CONSTRAINTS: un solo router).
  - Nella **coda**, però, un 429 interrompe il ciclo («Riprovo non prima delle …») e bisogna ritoccare «Continua»: `07-codaquizui.ts:125`.
- **Interfaccia «Genera quiz in app»** (`07-codaquizui.ts`): 13 controlli in vista (regola: al massimo 7), più «Dettagli tecnici: quote dei provider AI» con lo stato di ogni chiave.
- **Vincolo P0 non negoziabile**: «una domanda senza evidenza sufficiente resta da_rivedere», con al massimo 3 tentativi di correzione. Quindi 20/20 è l'obiettivo, non una garanzia: una domanda che la fonte non sostiene non va forzata nel quiz.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Quizgecko | Domande modificabili e cancellabili; rigenerazione manuale | Controllo dell'utente | Nessun riempimento automatico fino al numero chiesto | [iSpring 2026](https://www.ispringsolutions.com/blog/ai-quiz-generators) [D] |
| Generatori generici (Taskade, Jotform, Coursebox) | «Generate more» e rigenera finché sei soddisfatto | Semplice | Tutto a mano; nessun controllo di qualità dichiarato | [Taskade](https://www.taskade.com/blog/ai-quiz-generators.md), [Jotform](https://www.jotform.com/ai/ai-quiz-generators/) [D] |
| Criteri di valutazione EdTech | «Rigenerare una domanda senza rifare il quiz» e «aggiungere domande senza rigenerare» come criteri di qualità | Conferma il bisogno | — | [Edcafe](https://www.edcafe.ai/blog/ai-quiz-generator-evaluation) [D] |
| Knowt, Gizmo | PDF → quiz e flashcard | Flusso veloce | Nessuna informazione su rigenerazione o numero garantito | [RemNote blog](https://alpha.remnote.com/blog/top-ai-quiz-makers) [D] |

Nessuna app trovata riempie da sola fino al numero richiesto: sarebbe un vantaggio nostro.

## Cosa dice la ricerca
- **Rigenerazione mirata e reinnesto**: in ORQA le domande che falliscono un controllo vanno a una rigenerazione mirata e rientrano nella pipeline nel punto del fallimento, invece di essere scartate. È il modello della tua proposta. — [arXiv 2609.12366, 2026](https://arxiv.org/pdf/2609.12366) [B]
- **Generatore e verificatore separati**: pipeline a più agenti (analisi, generazione, verifica): 88,9% di domande di alta qualità contro 44,4% della generazione in un colpo solo. — [CEUR Vol-4346](https://ceur-ws.org/Vol-4346/paper7.pdf) [B]
- **I distrattori sono la parte difficile**: domanda e risposta giusta sono facili per un LLM, i distrattori buoni no; servono filtri dedicati. Coerente con i nostri motivi più frequenti («distrattore più lungo», «il revisore sceglie un'altra risposta»). — [arXiv 2405.13622](https://arxiv.org/pdf/2405.13622) [B]
- **Generare in abbondanza e selezionare** produce domande giudicate di alta qualità da esperti. Giustifica il «sovra-campionamento» (+15%) al primo giro. — [arXiv 2512.10110](https://www.arxiv.org/pdf/2512.10110) [B]
- **Revisione della letteratura**: 14 lavori su difetti delle domande, revisione e screening. — [Moore & Diana, AIME-Con 2026](https://aclanthology.org/2026.aimecon-wip.58/) [A-]
- **Didattica**: una domanda sbagliata o ambigua in un quiz di recupero insegna l'errore (ipercorrezione al contrario, effetto della falsa informazione nel testing) [A, Roediger & Marsh 2005]. Per questo il vincolo P0 «da rivedere, non forzata» resta giusto.
- **Non verificato [?]**: nessuno studio confronta «rigenera finché passa» con «nessun tentativo» per costo e qualità; il tetto di 3 tentativi resta una scelta prudente.

## Valutazione
| Opzione | Efficacia | Costo | Token | Rischi |
|---|---|---|---|---|
| A. Riparare `CreaQuiz.crea`: riempimento fino al numero chiesto + «Rigenera tutte» in un solo invio | 20/20 quasi sempre [B per il modello ORQA] | ~180 righe, 2 test; 1 sessione (~3 h) | +1 chiamata di generazione e 1 di revisione per giro di riempimento; meno di oggi, quando ogni rigenerazione singola costa una pipeline intera | I due motori restano due |
| B. Un solo motore: Crea quiz usa la coda (`CodaQuiz`) dietro le quinte | Uguale ad A, più ripresa dopo chiusura e lease | ~600 righe, test P0 da riadattare; 2–3 sessioni | Uguale | Alto: tocca P0 e piano, già rilasciati |
| C. Solo l'interfaccia (pulsante unico sopra il ciclo di oggi) | Basso: rifà le stesse pipeline e gli stessi errori | ~40 righe | Alto | Non risolve la causa |

## Proposta di fusione (consigliata: A ora, B come passo successivo)
1. **Riempimento automatico fino al numero chiesto** (causa del 16/20):
   - le sospese non occupano posti, il motore genera le sostitutive finché le pronte sono N, entro un tetto di giri;
   - primo giro sovra-campionato del 15% (20 → 23 candidate) [B];
   - le eccedenti buone vanno nella banca come riserva, non si buttano.
2. **Coda «da rivedere» con un solo pulsante**:
   - «Rigenera le 4 da rivedere» manda tutte le domande in un solo invio, ciascuna con il suo motivo e solo le pagine che cita (A4a);
   - poi controlli locali e revisore;
   - le domande che passano tornano al posto esatto (innesto, come ORQA);
   - al massimo 3 tentativi per domanda (P0); alla terza volta la domanda esce con «Scrivila tu o eliminala».
3. **Automatico**: a fine generazione, se restano domande da rivedere, parte da solo 1 giro di «Rigenera tutte» senza tocchi. Il pulsante serve per i giri successivi.
4. **Limiti senza conferme**:
   - nella coda, un 429 programma la ripresa da sola all'ora indicata (timer finché l'app è visibile, più la ripresa al ritorno visibile già esistente);
   - nessun tocco, nessuna finestra;
   - in `CreaQuiz` il router fa già il passaggio a un altro fornitore senza chiedere nulla: da verificare con un test 429 simulato.
5. **Interfaccia «Genera quiz»**:
   - in vista solo Libro o piano, Unità, Quante domande e Genera: ≤ 7 controlli;
   - tutto il resto in «Avanzate» con un aiuto in `ELENCO` (regola menu);
   - il pannello delle quote e chiavi esce dalla vista: al suo posto una riga «AI pronta» oppure «AI in pausa fino alle 14:05, riprende da sola»;
   - le chiavi restano solo in Altro → Spiegazioni AI;
   - la vista del quiz mostra «16/20 pronte · 4 in coda» con barra e pulsante; i dettagli tecnici sono piegati.
6. **A4b**: prima di «Genera», una riga «≈ N richieste AI · ≈ T token»: stima da numero di domande, pagine e giri; misurata dopo.

## Piano e tattiche
1. Test rosso: AI simulata con il 25% di domande difettose, 20 richieste → oggi esce 16/20 (riproduzione).
2. Riempimento fino al numero chiesto in `crea` (sospese fuori dal conteggio, sovra-campionamento, riserva) → 20/20.
3. `rigeneraTutte(r)`: un solo invio, pagine citate, innesto al posto, contatore dei tentativi su `daRivedere[i].tentativi`; giro automatico a fine generazione.
4. Interfaccia: vista quiz compatta + pulsante; foglio «Genera quiz» ≤ 7 controlli con «Avanzate»; quote via.
5. Coda: ripresa automatica dopo 429 (timer); test con 429 simulato, 0 tocchi.
6. Stima «≈ N richieste» prima di Genera; confronto con le misure reali (`r.misure`).
7. Simulazione studente ripetuta: 20 richieste → 20/20, tocchi e token misurati.

## Decisioni per l'utente
- A (riparare il motore immediato) ora e B (un solo motore) dopo, oppure B subito?
- Il giro automatico di «Rigenera tutte» a fine generazione: sì (consigliato) o solo a mano?
- Dopo 3 tentativi una domanda esce dalla coda con «scrivila tu o eliminala» (consigliato, vincolo P0), oppure resta in coda senza limite?

## Esito (04/12, implementato)
Decisioni dell'utente: «Ripara ora, unifica dopo» · «un giro automatico» · «dopo 3 tentativi esce: scrivila tu o elimina».

- **Causa del 16/20** (`src/07-creaquiz.ts`, ciclo di `crea`): le sospese occupavano posti (`riservate = buone.concat(mancanti)`), quindi il ciclo non rigenerava. Adesso contano solo le pronte.
- **A lotti (Crea quiz, Quiz dal piano)**: un solo giro per lotto; le mancanti entrano nel lotto successivo. Non c'è più un invio delle fonti intere solo per 1–2 domande. In coda restano solo le sospese che mancano al numero.
- **Rigenera tutte**: una richiesta per gruppo di scheda. Ogni domanda porta il suo motivo e la sua applicazione. Ogni nuova pronta prende il posto di una in coda dello stesso tipo; le altre contano un tentativo. Al 3° tentativo escono con «Scrivila tu / Elimina».
- **Giro automatico**: a fine generazione parte un «Rigenera tutte» prima della pillola. La pillola mostra «N/T pronte · M in coda».
- **Vista**: la lista di `details` con un pulsante per domanda è sostituita da una riga «N/T pronte · M in coda», un pulsante e un «Perché sono in coda» piegato.
- **A4b**: sotto «Quante domande» c'è «Stima: fino a R richieste AI · circa T token». È un tetto: lotti da 6, +1/3 di rimpiazzi, × 3 richieste, ciascuna con il testo della fonte + ~1500 token.
- **Coda in app**: una riga «🟢 AI pronta / ⏸️ in pausa fino alle … / ⚪ nessuna chiave». Provider, chiavi e quote sono piegati in fondo. Dopo un 429 la coda riparte da sola allo scadere del limite, finché il foglio è aperto.
- **429 in Crea quiz**: il router gestisce il limite senza chiedere conferme. Test con un 429 simulato: 6/6 e 0 dialoghi.

Misure (test `test/quiz_venti.py`, AI simulata con il 25% di domande che il revisore cieco sbaglia):
| Caso | Prima | Dopo |
|---|---|---|
| 20 richieste | 15–17 pronte, 3–5 da rivedere (segnalazione utente) | **20/20**, 0 in coda |
| Richieste di generazione per 20 | 4 (ma solo ~15 pronte) | 6 (4 lotti + 2 di rimpiazzo); 10 con i rimpiazzi dentro ogni lotto, scartato |
| Tocchi per rigenerare 4 domande | 4 × (apri tendina + Rigenera) = 8 | 0 (giro automatico) o 1 |
| Coda dopo un 429 | ferma, serve «Continua» | riparte da sola (0 tocchi) |

Non fatto e perché: il sovracampionamento del 15% nel primo giro. Costerebbe +15% di token anche quando non serve; i lotti successivi coprono già le mancanti.

## Motore unico (04–05/12): decisioni e collaudo da studente

Decisioni dell'utente: revisore cieco sempre; formato «5 opzioni + passo-passo» per tutte le domande, piani compresi; archivio in un blocco a parte; un solo merge alla fine.

| Blocco | Cosa | Stato |
|---|---|---|
| B1 | Il «cervello» (scrittura, controlli locali, revisore cieco, revisore delle correzioni) estratto da Crea quiz | fatto |
| B2 | Crea quiz passa dalla coda persistente: lease tra schede, ripresa dopo un limite e alla riapertura | fatto |
| B3 | La coda dei piani genera con lo stesso cervello (chunk `quiz-cervello.js`) | fatto |
| B4 | Una sola vista di revisione: «Rigenera tutte» (3 giri), poi «Scrivila tu» / «Elimina» | fatto |
| B5 | Pulizia, simulazione da studente, suite | in corso |

Simulazione da studente del 05/12 (`docs/simulazioni/studente-fisiologia/studente_unificato.py`):
- manuale di 418 pagine, 32 unità, AI simulata che cita le pagine;
- il revisore sbaglia 1 domanda su 7, e tutte quelle di un'unità «difficile».

La simulazione ha trovato 8 difetti, corretti prima del merge:

| # | Difetto | Correzione |
|---|---|---|
| 1 | Coda del piano ferma dopo la 1ª unità (7 «Continua» da toccare) | si passa da soli all'unità successiva |
| 2 | Elenco «domande già presenti» senza tetto: dopo ~8 domande «testo troppo lungo» | tetto di 1.500 caratteri nel prompt; i doppioni li ferma il controllo locale su tutta la banca |
| 3 | «Testo troppo lungo» mostrato come «Limite del provider, riprendo da solo» e riprovato all'infinito | il lavoro va in pausa con il motivo vero |
| 4 | Dopo la riapertura le attese del lease contavano come lotti: quiz chiuso a 4/12 | le attese non consumano lotti; quiz ripreso a 16/16 in 12 s |
| 5 | Lease di una scheda chiusa: 120 s di attesa | Web Lock per scheda: un lease di una scheda chiusa si libera subito |
| 6 | Coda dei piani ferma su «un'altra scheda sta usando la coda» | riprova da sola dopo 5 s |
| 7 | Revisore senza quota: 3 lotti a 0 pronte chiudevano l'unità come «completata» | nella coda l'errore del revisore rimanda il lotto |
| 8 | Pillola «n/(n+in coda)»: 4/4 sembrava completo | ora mostra «n/richieste» |

Il collaudo ha trovato anche 3 difetti di progetto. L'utente ha deciso il 05/12:

| # | Prima | Decisione | Ora |
|---|---|---|---|
| 9 | Innesto dei piani dal libro impossibile: le unità «U1…» non hanno uno step numerico. Serviva 1 tocco per unità | un'unità completata diventa da sola il quiz dell'unità, nello stesso archivio di Crea quiz (qcreato con pianoId e uid) | 7 unità su 7 e 87 domande su 87 nel piano, 0 tocchi; il pulsante «Quiz» della voce mostra «Pronti · Domande: 15» |
| 10 | Dopo 3 giri, 14 «Elimina» in fila (regola delle più di 5 azioni) | «Elimina tutte» con conferma, singole piegate, tutorial «codarivedere» | da 14 tocchi a 2 |
| 11 | «Rigenera tutte» da toccare unità per unità | «Rigenera tutte le unità» in cima alla coda | 1 tocco per giro, per qualunque numero di unità |
| 12 | Con la quota libera, la ripresa automatica ripartiva dal primo lavoro, già completo, e la coda si fermava | si riprende il lavoro rimandato | coda di 8 unità completa in circa 170 s, con 2 pause per la quota |

## Fonti
- iSpring, «The 12 Best AI Quiz Generators», 2026 — https://www.ispringsolutions.com/blog/ai-quiz-generators
- Taskade, «Best AI Quiz Generators in 2026» — https://www.taskade.com/blog/ai-quiz-generators.md
- Jotform, «15 best AI quiz generators», 2026 — https://www.jotform.com/ai/ai-quiz-generators/
- Edcafe, «What Makes a Good AI Quiz Generator?» — https://www.edcafe.ai/blog/ai-quiz-generator-evaluation
- RemNote blog, «Top AI quiz makers» — https://alpha.remnote.com/blog/top-ai-quiz-makers
- ORQA, arXiv 2609.12366 (2026) — https://arxiv.org/pdf/2609.12366
- Multi-agent MCQ pipeline, CEUR Vol-4346 — https://ceur-ws.org/Vol-4346/paper7.pdf
- Automated Evaluation of RAG with Exam Generation, arXiv 2405.13622 — https://arxiv.org/pdf/2405.13622
- Generate-then-validate con Phi-2, arXiv 2512.10110 — https://www.arxiv.org/pdf/2512.10110
- Moore & Diana, AIME-Con 2026 — https://aclanthology.org/2026.aimecon-wip.58/
- Roediger & Marsh, «The positive and negative consequences of multiple-choice testing», JEP:LMC 2005
