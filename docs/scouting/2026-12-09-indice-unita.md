# Scouting — U-027, un solo indice degli argomenti per tutti gli strumenti (09/12/2026)

> Raccolta fatta di notte con l'assetto overnight: **nessuna scelta è stata applicata**. Le decisioni in fondo sono per l'utente.

## Domanda

Le unità del piano AI esistono solo dentro il piano. Sette strumenti non le vedono: Studia ora, Preparazione, Statistiche, Errori, ComponiQuiz, Verifica dalla lettura, «Punti deboli per tipo». In più, a fine sessione tutti i minuti finiscono sulla prima voce.

**Per chi:** chi studia con un piano AI, cioè ogni ospite, perché il programma del sito si carica solo per il proprietario.

**Criterio di fatto:**
1. ogni strumento elenca le unità del piano AI con titolo e materia giusti;
2. una sessione di Studia ora con 3 voci scrive i minuti di ciascuna voce, non 3 × sulla prima;
3. i quiz del piano AI (`qc-…`) finiscono nella materia giusta, non nel gruppo «?».

## Già nel progetto (mappa del codice, 09/12)

**Due archivi e nessun indice comune.**
- **Corsi classici:** `PkStep`, organizzati come materie → sottostep → microstep → schede (`src/07-studio.ts:13-28`). Gli helper condivisi valgono solo per loro:
  - `tutteLeSchede` (`src/07-extra.ts:20-24`), usato da 8 moduli;
  - `trovaScheda` (`src/07-memoria.ts:158-166`);
  - `Studio.trovaSotto` (`src/07-studio.ts:223-227`).
- **Piani AI:** record `pacchetto` con `unita: UnitaAI[]`. Ogni unità ha `uid, titolo, minutiBase, fileId, nomeFile, pagine` (`src/07-pianificatore.ts:56-60`). Le chiavi hanno la forma `COD~pid~uid~L<n>` (`:542`). Non c'è un campo «libro»: il legame è solo `fileId`.
- **Biblioteca:** `LibroRec.indice` contiene voci `{capitolo, pagina stampata}` (`src/su-richiesta/07-centro.ts:32-45`).
- `07-unita.ts` non c'entra: sono le unità di misura.

**Cosa vede ciascuno strumento**

| Strumento | Vede le unità AI? | Perché (file:riga) |
|---|---|---|
| Studia ora | 🟡 solo i ripassi FSRS | `trovaSotto(k)` è null, quindi le voci nuove e i prerequisiti vengono scartati (`07-studiaoraui.ts:56,67`) |
| Preparazione | 🟡 la materia sì, gli argomenti no | le chiavi AI contano come «pianificati senza schede» (`07-preparazione.ts:67,111`) |
| Statistiche | 🟡 solo i minuti per materia | schede, medie e ritardi vengono da `tutteLeSchede` (`07-extra.ts:169-178`) |
| Sotto-step più deboli | ❌ | `Studio.pkStep()` (`07-progressi.ts:40`) |
| Punti deboli per tipo | ❌ | `materiaDi('qc-…')` restituisce '' e il risultato finisce nel gruppo «?» (`07-progressi.ts:14`; id `qc-` in `07-creaquiz.ts:439,521`) |
| Errori | ❌ schede · 🟡 domande col titolo grezzo | `trovaScheda` è null (`07-extra.ts:28`; `07-cattura.ts:89-92`) |
| ComponiQuiz | ❌ | la riga `qc-` ha `matSk` = '?' e viene tolta (`07-componiquiz.ts:73,191-192`) |
| Verifica dalla lettura | ❌ | `daVoce` si ferma su `trovaSotto` null (`07-fontistudioui.ts:5`). Nessun controllo di ruolo: l'ospite ci arriva solo con un corso fatto a mano con schede |
| AdattaPiano, QuizPiano | ✅ solo il proprio piano | `p.unita` (`07-adattapiano.ts:10`; `07-quizpiano.ts:40`) |

**Minuti, il difetto è confermato.**
- `StudiaOra.avvia` fa partire il timer su `prima = s.voci.find(v => v.k)` (`07-studiaoraui.ts:136-142`).
- `Timer.registra` scrive un solo record `sessione` con quella `k` (`07-extra.ts:70-73`).
- I secondi di ogni voce (`VoceSessione.sec`) restano in `sessioneora` e non vengono mai distribuiti.
- `AdattaPiano.minutiPerVoce` (`07-adattapiano.ts:14`) ripianifica quindi con minuti falsi: la prima voce risulta fatta tre volte, le altre mai iniziate.

**Pezzi riusabili:**
- `Studio.titoliAI` (`07-studio.ts:230`);
- `Studio.vociDelGiorno` (`:258-260`);
- `PianificazioneQuiz.daPianoAI` (`07-pianificazionequiz.ts:50-62`), che trasforma già le unità AI in microstep;
- `MappaPagine` per passare dalla pagina del PDF alla pagina stampata.

## Come lo fanno le app

| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Anki | Un mazzo per carta più etichette a livelli `materia::argomento`; statistiche per mazzo o per ricerca | Un solo archivio; tempo misurato carta per carta, quindi sempre attribuito | Nessuna vista che confronti i mazzi; le etichette sono difficili per chi inizia | docs.ankiweb.net/stats [C]; forum 2021-2025 [D] |
| RemNote | Il documento è l'argomento; la coda di un documento raccoglie ricorsivamente i figli | Appunti, carte e priorità sullo stesso albero, niente doppioni | Curva d'apprendimento ripida | help.remnote.com 2024-25 [C]; recensioni [D] |
| Brainscape | Classe → mazzo; la «padronanza» è la media della fiducia dichiarata (1–5) | Una sola misura a due livelli | È fiducia dichiarata, non un risultato: rischio di sovrastima | zendesk Brainscape [C]; G2 [D] |
| Quizlet | Insiemi e cartelle; progresso per singolo insieme | Semplice | Per lo studente nessun riepilogo che attraversi gli insiemi | help.quizlet.com [C] |
| NotebookLM (AI) | Quaderno e fonti; quiz e carte generati per fonte e argomento; gli errori diventano guide | Tutto ancorato alle fonti | Nessuna statistica per argomento, nessun tempo | blog.google 2025 [C]; stampa [D] |
| Toggl / Clockify / Shovel (tempo) | Una registrazione = un progetto; si divide a mano (Toggl, Clockify). Shovel misura il «tempo per pagina» e ricalibra le stime | Shovel è il più vicino a unità fatte di pagine e minuti | Nessuna divide una sessione da sola | support.toggl.com, clockify.me/help, guida Purdue su Shovel [C] |

**Schema comune alle app migliori:** un solo albero, dove il genitore include i figli, e statistiche ottenute filtrando quell'albero, mai elenchi doppi. Il tempo è preciso solo dove si registra nel momento in cui si studia (Anki carta per carta).

## Cosa dice la ricerca

- **Pratica di richiamo** (quiz per argomento): g = 0,50 (Rowland 2014) [A]; g ≈ 0,70 (Adesope 2017, dato da una rassegna, testo non verificato) [A]. È la parte meglio fondata. Il segnale utile per argomento è **l'esito dei quiz**.
- **Spaziatura:** Cepeda 2006, 317 esperimenti [A]. Per applicarla serve sapere quando si è visto l'ultima volta *ciascun* argomento.
- **Ripasso a più riprese su materiale d'esame:** Rawson, Dunlosky e Sciartelli 2013 [B]. I benefici si vedono anche negli esami veri del corso, con circa 3 sessioni distanziate.
- **Interleaving** (alternare gli argomenti): g = 0,42 con forte eterogeneità (Brunmair & Richter 2019) [A]. Non è significativo sui testi espositivi. Funziona tra categorie **confondibili**, per esempio le diagnosi differenziali, non tra capitoli presi a caso.
- **Sovrastima di sé:** chi si sopravvaluta smette di studiare troppo presto (Dunlosky & Rawson 2012) [B]. Quindi conviene l'esito misurato, non la fiducia dichiarata come in Brainscape.
- **Il tempo non misura l'apprendimento:** le ore di studio predicono male i voti (Plant 2005, 84 studenti) [B]. I minuti per argomento servono a **pianificare** (AdattaPiano), non a dire «hai imparato».
- **Cruscotti:** non ci sono prove che migliorino il rendimento; gli effetti sono nulli o piccoli (Kaliisa 2024, 38 studi) [A]. Le rassegne precedenti (Bodily & Verbert 2017; Matcha 2020) [A] li trovano poco valutati in contesto reale.
- **Limiti:** gran parte dei dati viene dal laboratorio con materiali semplici. Nessuno studio misura un indice unico di argomenti dentro un'app reale [?].

**Lezioncina di metodo.** «Correlazione nei log ≠ efficacia». Che chi passa più minuti su un argomento prenda voti più alti non prova che i minuti causino il voto: chi è già più motivato studia di più *e* rende di più (confondente). Per questo le prove [A] sui cruscotti valgono più dell'intuizione «vedere i propri dati aiuta».

## Valutazione

Ore stimate sulla resa del ramo: U-208 e U-209 sono costate circa 3–4 h l'una, test compresi; un adattatore per consumatore circa 1–1,5 h.

| Opzione | Efficacia [livello] | Costo | Peso | Rischi |
|---|---|---|---|---|
| **A. Indice unico in sola lettura** (`Argomenti.tutti()`: `{k, titolo, materia, origine: step\|ai\|libro, pagine, fileId, libroId?}` da `PkStep`, unità AI e indici dei libri), poi i consumatori uno alla volta | Rende misurabile per argomento l'esito dei quiz [A] e il ritardo dei ripassi [A] | ~120 righe di modulo + 7 consumatori ≈ **12–14 h** in 3 tappe | Indice calcolato al volo con memo per versione dello Stato; < 5 ms con 400 unità [?, da misurare] | Chiavi di due formati da tenere distinte; i consumatori che vogliono «schede» vanno adattati alle unità senza schede |
| B. Convertire le unità AI in `PkStep` sintetici al salvataggio del piano | Uguale ad A | ≈ 8 h | Record duplicati | **Doppione d'archivio** (contro la regola ⭐ di allineamento), migrazione a ogni Ricalcola, divergenza dei titoli |
| C. Solo i dati sbagliati: minuti divisi per voce + quiz `qc-` nella materia giusta | Corregge l'input di AdattaPiano (minuti) e di «Punti deboli» | ≈ **3 h** | 0 | Non risolve la visibilità negli strumenti |

## Proposta di fusione

**C subito, poi A in tappe. B scartata** (doppione).

- Da Anki prendiamo il tempo registrato al momento, a grana fine: i `sec` per voce esistono già e vanno solo scritti come record `sessione` separati.
- Da RemNote prendiamo un solo albero letto da tutti, senza elenchi doppi.
- Da NotebookLM prendiamo l'ancoraggio alla fonte: `fileId` e pagine. L'unità AI ha già tutto il necessario.
- Da Brainscape **non** prendiamo la padronanza dichiarata [B, sovrastima]: per argomento si mostra l'esito dei quiz.
- **Niente cruscotto nuovo** [A, nessun effetto provato]: l'indice serve a far *funzionare* gli strumenti esistenti, non a creare una vista in più.

## Piano e tattiche

1. **Tappa C1 (~1,5 h): minuti per voce.** A fine sessione di Studia ora, un record `sessione` per ogni voce con i suoi `sec`, arrotondati al minuto, con il resto alla voce più lunga. Togliere il caso di `inizia`/`riprendi` senza `m`/`k`. Test E2E: sessione con 3 voci → 3 record con i minuti giusti; rosso sulla base.
2. **Tappa C2 (~1,5 h): quiz `qc-` nella materia.** `materiaDi` dei quiz del piano AI ricavata dalla `k` della voce. Test: «Punti deboli per tipo» senza il gruppo «?».
3. **Tappa A1 (~4 h): modulo `Argomenti` più Studia ora ed Errori.** Test Node del modulo con un `PkStep`, un piano AI e un libro con indice, più E2E sulle due viste.
4. **Tappa A2 (~4 h): Preparazione, Statistiche, «Sotto-step più deboli».**
5. **Tappa A3 (~4 h): ComponiQuiz e Verifica dalla lettura.** Per la Verifica serve decidere che cosa verifica un'unità senza schede: le sue pagine del PDF tramite `fileId` e `pagine`.
6. A ogni tappa: tabella di allineamento ✅/🟡/❌, Chromium a 360 px, cricchetti.

## Decisioni per l'utente

1. **Ordine:** C (dati giusti, ~3 h) prima di A (visibilità, ~12 h)? *Consigliato sì:* AdattaPiano oggi ripianifica con minuti falsi.
2. **Minuti di una voce iniziata e lasciata a metà:** contano per quella voce (consigliato, è tempo vero) o solo se la voce è «fatta»?
3. **Verifica dalla lettura su un'unità AI:** verifica le pagine dell'unità (consigliato, ci sono già `fileId` e `pagine`) o la si lascia ai soli corsi con schede?
4. **Argomenti dei libri senza piano** (indice della Biblioteca): entrano nell'indice unico già in A1 o dopo?

## Fonti

- Rowland 2014, Psychological Bulletin — https://pubmed.ncbi.nlm.nih.gov/25150680/
- Adesope et al. 2017 (via rassegna PMC) — https://pmc.ncbi.nlm.nih.gov/articles/PMC10409703
- Cepeda et al. 2006 — https://pubmed.ncbi.nlm.nih.gov/16719566/
- Brunmair & Richter 2019 — https://pubmed.ncbi.nlm.nih.gov/31556629/
- Kornell & Bjork 2008 — https://pubmed.ncbi.nlm.nih.gov/18578849/
- Koriat & Bjork 2006 — https://bjorklab.psych.ucla.edu/wp-content/uploads/sites/13/2016/07/Koriat_Bjork_2006_JEP-LMC.pdf
- Rawson, Dunlosky & Sciartelli 2013 — https://www.retrievalpractice.org/archive/2018/successive-relearning
- Kaliisa et al. 2024 — https://arxiv.org/abs/2312.15042
- Bodily & Verbert 2017 — https://unpaywall.org/10.1109%2FTLT.2017.2740172
- Anki stats — https://docs.ankiweb.net/stats.html
- RemNote — https://help.remnote.com/en/articles/8892109-how-does-remnote-decide-what-flashcards-are-part-of-a-document
- Brainscape — https://brainscape.zendesk.com/hc/en-us/articles/115002385172-How-do-I-track-students-learning-data-Learners-Tab-
- Quizlet — https://help.quizlet.com/hc/en-us/articles/360049850051-Organizing-sets-in-a-class-with-folders
- NotebookLM — https://blog.google/technology/google-labs/notebooklm-student-features/
- Toggl — https://community.toggl.com/t/assign-two-or-more-projects-to-a-single-time-entry/1254
- Clockify — https://clockify.me/help/tracker/split-time-entry
- Shovel (Purdue) — https://purdue.edu/teaching-learning/programs/sst/assets/Shovel - Overview.pdf
