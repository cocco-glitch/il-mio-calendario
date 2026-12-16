# Scouting — «Prepara la giornata»: quiz e materiale di una o più giornate in un tocco (16/12/2026, notte)

Scritto in assetto overnight. Le scelte sono state prese dall'agente e vanno riviste al mattino: sono elencate in fondo, in «Decisioni prese di notte».

## Domanda
Lo studente ha un piano AI, con giornate di studio e argomenti (le unità). Vuole preparare in un tocco tutto il materiale di una giornata: quiz e flashcard. Deve poter scegliere liberamente: una giornata intera, singoli argomenti, oppure una giornata e metà di un'altra.

L'interfaccia deve somigliare a Gizmo: una schermata, si sceglie, si genera. Mostra il nostro caricatore a passi e niente del blocco tecnico che oggi sta sotto.

**Criterio di fatto:** dal piano in Studio, 2 tocchi per arrivare a «Genera» (pulsante e poi «Genera»). La selezione mista giornata più singolo argomento deve funzionare. Il caricatore deve mostrare i passi. Alla fine il quiz e il mazzo di ogni argomento devono essere pronti, a 360 px senza scorrimento laterale.

## Già nel progetto
- **Caricatore a passi:** `CodaQuizUI.apri({ pianoId, tutte })` (`07-codaquizui.ts:19`) con l'HUD `disegnaHud` (r. 62–109). Ha anello N/M, 4 fasi, messaggio, stima dei minuti e pulsanti Riprendi/Riprova/Torna al piano.
- **Sotto l'HUD c'è il blocco da tagliare:** scelta del piano e del libro, elenco delle unità con caselle, materia, argomento, step a mano, quantità, testo e PDF, «Genera nella coda», guida chiavi e «Avanzate».
- **Catena di generazione:** `PianificazioneQuiz.daPianoAI` → `calcola` → `CodaQuizRunner.creaPianoDaFileConId` → un lavoro per unità → `CodaQuizQualita.innestaUnita`, che salva il quiz dell'unità `qc-coda-…`. Si riusa tutta così com'è.
- **«Prepara i quiz dell'esame»** (`07-pianiai.ts:129`): stessa coda con tutte le unità spuntate. Resta com'è; 3 test la fissano.
- **Flashcard:**
  - `Carte.nuovoMazzo` e `Carte.riempi` sono idempotenti: stessa domanda, stessa carta, i ripassi restano.
  - `CantiereQuiz.carte(testo)` estrae carte da glossari e definizioni, ma da pagine di libro ne trova poche.
  - Nessun generatore di carte dal piano.
- **Lezione:** solo interattiva, una per volta (R4: dentro la voce L1). `genera` non è esportato e `lezione.js` ha 26 B liberi.
- **Regole ⭐:**
  - tasto multifunzione → `lungo()` + tutorial;
  - menu a tendina con al massimo 5 azioni e al massimo 7 impostazioni;
  - redesign → skill unslop;
  - universalità per le carte;
  - rifinitura e movimento.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Gizmo | Importa → **una** schermata di opzioni (pagine, numero di carte, istruzioni, mazzo) → Salva; il quiz nasce dalle carte | 1 schermata, 1 pulsante | Avanzamento non documentato | gizmo.ai, help center [C] / [?] per il caricatore |
| NotebookLM | Caselle sulle fonti + riquadri «Studio» (quiz, flashcard, mappa); generazione in background | Selezione libera delle fonti; più materiali dalla stessa scelta | Nessun legame col calendario | support.google.com/notebooklm [C] |
| StudyFetch | Un caricamento → più materiali insieme | «Tutto il materiale» in un passo | Recensioni [D] | studyfetch.com [D] |
| Pattern della casella a tre stati | Genitore «misto» se i figli sono in parte scelti; tocco sul misto = tutti | Selezione per gruppo e per singolo | — | WAI-ARIA APG «Checkbox (Mixed-State)» [C] |
| Avanzamento lungo (NN/g) | Oltre 10 s: barra o «3 di 50», cosa sta facendo, lavoro in background | Riduce l'abbandono | — | nngroup.com, «Progress indicators» [C] |

## Cosa dice la ricerca
- **Test di pratica:** utili in quasi ogni formato. Il richiamo libero (flashcard) e la scelta multipla funzionano entrambi; il richiamo è un po' più forte in alcuni confronti (Adesope 2017, meta-analisi, g ≈ 0,51) [A]. → Dalla stessa domanda verificata nascono due formati, la flashcard come richiamo e il quiz come riconoscimento.
- **Effetto generazione** (d ≈ 0,40, Bertsch 2007) [A]: vale quando lo studente genera, non quando lo fa l'app. → Le carte fatte dall'app non hanno questo vantaggio. Il valore viene dal ripasso a intervalli (FSRS) e dal richiamo, non dalla creazione.
- **Spaziatura:** preparare i quiz *prima* della sessione che li usa permette il primo richiamo il giorno stesso e i successivi a intervalli (Cepeda 2006/2008) [A]. → La preselezione è la prima giornata non ancora preparata.
- **Interleaving** (g ≈ 0,42, Brunmair & Richter 2019) [A]: debole sui testi espositivi. → Mescolare argomenti di giornate diverse è permesso, non consigliato di default.
- **Carico cognitivo:** un'unica schermata con le opzioni chiuse riduce le scelte inutili [C, pratica di design]. → Le opzioni sono piegate in una riga, con il default giusto.

## Valutazione
| Opzione | Efficacia [livello] | Costo | Peso / token | Rischi |
|---|---|---|---|---|
| A. Foglio nuovo di selezione (giornate a tre stati + argomenti) → stessa coda in modalità «solo caricatore» | Richiamo e riconoscimento [A] | ~3 h | Chunk nuovo ~2 KB; +~1 KB in strumenti-quiz; app.js +~200 B | Bassi: la coda resta quella collaudata |
| B. Rifare il foglio della coda da zero | Uguale | ~8 h | Molto peso | Alto: si rompono 10+ test della coda |
| C. Flashcard con l'AI (come Wind, `carte_pagina`) | Uguale | +1 h | Token in più per ogni argomento | Fatti non verificati dal revisore |
| D. Flashcard dalle domande pronte (0 token) | Richiamo [A] su fatti già controllati dal revisore cieco sul libro | +40 min | 0 token | Le domande «Quale delle seguenti…» non diventano carte: vanno filtrate per forma |

## Proposta di fusione
- **A + D.** Si prende da Gizmo la schermata unica (scegli → Genera), da NotebookLM la selezione libera delle fonti e il lavoro in background, e la casella a tre stati dal pattern ARIA.
- **Cosa aggiungiamo noi:**
  - il raggruppamento per giornata del calendario;
  - il caricatore a passi già esistente, con la fase in più «Flashcard»;
  - flashcard a 0 token dalle domande che il revisore ha già controllato sul libro. Così i quiz restano solo dal libro e anche le carte.
- **Lezione con Wind:** resta interattiva nella voce L1 (R4); non si genera in batch.

## Piano e tattiche
1. **Test rosso** `test/genera_giornata.py`, 360 px, mock del cervello:
   - pulsante e tocco prolungato;
   - selezione a tre stati;
   - Genera;
   - caricatore senza il blocco sotto;
   - fasi con «Flashcard»;
   - quiz e mazzi pronti;
   - carte in IT e in EN, di due materie.
2. **Chunk `giornata.js`** (`07-giornata.ts`): foglio «Prepara la giornata».
3. **`CodaQuizUI.apri({ pianoId, unita, carte })`**, modalità «solo caricatore»:
   - unità scelte;
   - avvio da solo delle mancanti;
   - HUD filtrato sulla scelta;
   - fasi con «Flashcard»;
   - sotto solo stato e guida chiavi, se manca la chiave.
4. **`CodaQuizQualita.innestaUnita`:** con `specifica.carte` le domande pronte diventano carte, in un mazzo per argomento sotto il mazzo del piano. La regola di forma (scelte multiple che hanno bisogno delle opzioni) è scritta su IT e EN.
5. **Ingresso:** pulsante «Prepara la giornata» nella riga del piano AI in Studio. Il tocco prolungato offre «Oggi», «Domani» e «Tutto il piano». Tutorial in ELENCO.
6. **Allineamento:** CI, Chromium 360 px, tabella.

## Direzione di design (unslop, 5 righe; annotata e non chiesta, perché siamo in assetto overnight)
1. **Prodotto:** un quaderno di studio. La giornata è una pagina del diario, non un modulo.
2. **Gerarchia:** in testa le giornate, come righe con data in grande e numero di argomenti; gli argomenti rientrano sotto; in fondo una barra fissa con il riepilogo e un solo «Genera».
3. **Colore:** quello dei token dell'app, nessun colore nuovo; lo stato «pronti» si dice a parole e non solo col colore.
4. **Icone:** set dell'app (`icona()`), niente emoji nelle righe nuove.
5. **Movimento:** solo l'apertura della giornata (opacity e transform, 200 ms, `prefers-reduced-motion`) e la spunta.

## Decisioni prese di notte (da rivedere)
- **N1.** Ingresso nel piano AI in Studio, accanto a «Prepara i quiz dell'esame», che resta.
- **N2.** Giornata = giorno della prima voce dell'argomento in calendario: ogni argomento compare una sola volta, nel giorno in cui serve per la prima volta.
- **N3.** Flashcard dalle domande pronte, a 0 token. Niente flashcard con l'AI.
- **N4.** La lezione non si genera in batch.
- **N5.** La quantità di domande è automatica, con intensità Normale e una tendina per Leggera/Intensa.
- **N6.** Gli argomenti già pronti restano visibili con «pronti» e non sono spuntati. Se li si spunta, le domande mancanti si completano: nessun doppione nella coda.

## Fonti
- Gizmo: https://gizmo.ai e la guida d'uso dell'app [C]
- NotebookLM, «Studio» e fonti: https://support.google.com/notebooklm [C]
- WAI-ARIA APG, Checkbox mixed: https://www.w3.org/WAI/ARIA/apg/patterns/checkbox/ [C]
- NN/g, Progress Indicators: https://www.nngroup.com/articles/progress-indicators/ [C]
- Adesope, Trevisan, Sundararajan 2017, Rev. Educ. Res. 87(3) [A]
- Bertsch et al. 2007, Memory & Cognition 35(2) [A]
- Cepeda et al. 2006, Psychol. Bull. 132(3); 2008, Psychol. Sci. 19(11) [A]
- Brunmair & Richter 2019, Psychol. Bull. 145(11) [A]
