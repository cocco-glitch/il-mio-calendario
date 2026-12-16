# Scouting — R6a, registro d'uso degli strumenti (16/12/2026)

## Domanda
Per R6 (piano calibrato e proposte dell'AI) serve sapere **quale strumento è stato usato, su quale materiale, per quanto tempo**, per poi legarlo agli **esiti misurati dopo** sullo stesso materiale. Lo strumento si pesa per gli esiti, non per quanto piace.
Per chi: l'utente, su più dispositivi. Il registro è locale, senza testo e sincronizzato con gli altri record.
Criterio di «fatto»: dopo 2–3 settimane d'uso, per ogni giorno e materiale si ricostruisce quali strumenti sono stati usati, con un errore di tempo attivo entro ±20% su una prova cronometrata in Chromium. Nessun testo dell'utente nei record, nessun doppione dei dati già salvati e nessun conflitto tra due dispositivi nello stesso giorno.

## Già nel progetto (mappa del 16/12, file:riga)
Quasi tutto ciò che serve esiste già. Manca solo una parte.

| Strumento | Dove sta già | Tempo | Esito | Sincronizzato |
|---|---|---|---|---|
| Timer/Pomodoro | `sessione` `{data, inizio, minuti, k}` (`07-extra.ts:69-78`) | ✅ minuti | — | ✅ |
| Studia ora | `sessioneora.voci[]` `{tipo, metodo, sec, minPrevisti, esitoQuiz, esclusa}` (`07-studiaora.ts:6-11`) | ✅ sec (tetto 3×) | ✅ quiz | ✅ |
| Quiz | `quizsessione.stato.P[].ms`, `statq.confidenceLog {ts, corretto, certezza, ms}` (≤30), `progresso` (`07-cattura.ts:79-131`) | ✅ ms per domanda | ✅ | ✅ |
| Carte FSRS | `memoria.log [giorno, voto, certezza, secondi, modo]` (≤50, `07-carte.ts:221-228`) | ✅ sec | ✅ voto | ✅ |
| Concetti (padronanza) | `memoria` `con:` `ver:[giorno, giuste, tot, illusioni]` (≤20, `07-concetti.ts:99-115`) | — | ✅ | ✅ |
| Simulazioni | `simulazione {pct, minuti, deboli}` (`07-simulazioni.ts:9-16`) | ✅ | ✅ | ✅ |
| Pre-test a freddo | `pretest {pct}` (`07-freddo.ts:9`) | — | ✅ | ✅ |
| **Lezione con Wind** | `lezione` `{fileId, pagine, livello, schermate[].domande[].esiti}` (`07-lezione.ts:15-23`) | ❌ | ✅ (via `Cattura.salva`) | ✅ |
| **Lettore PDF** | `lettureStudio {lette[], quando}` (`07-fontistudioui.ts:197`) | ❌ | — | ✅ |
| **Mappe** | — | ❌ | — | — |
| **Ascolto (VoceStudio)** | solo la preferenza `imc-ascolta` | ❌ | — | ❌ |
| **Appunti a penna** | — | ❌ | (`appunto:` FSRS ✅) | — |

- Calibrazione già esistente: `MotoreStudio.fattori` è una media mobile (α 0,3) del rapporto reale/previsto per metodo, calcolata sulle ultime 30 `sessioneora` (`07-motorestudio.ts:34-43`). `AdattaPiano` misura il ritmo da `sessione` (`07-adattapiano.ts:20-27`). FSRS usa ancora i pesi standard (`07-fsrs.ts:8`).
- `01-registro.ts`: ultime 30 azioni (schermata ed elemento toccato), solo in locale, servono per diagnosticare i problemi tecnici. Ha **un altro scopo**: non va esteso.
- `MemoriaIA` (`07-memoriaia.ts`) contiene voci **di testo** (correzioni, termini) divise per ambito. Non è un registro di eventi.
- Sincronizzazione: ogni record va su Drive, e alla fusione vince per record l'`updatedAt` più recente (`06-drive.ts:372-379`). L'unica eccezione è `statq`, che usa un contatore per dispositivo (`03-modello.ts:359-384`). **Conseguenza:** un record giornaliero unico, scritto da due dispositivi, perde i dati di uno dei due.
- Peso: in `app.js` restano ~24 B liberi, quindi tutto va nei chunk. Spazio libero nei chunk: `lezione.js` 479 B, `lettore.js` 448 B.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Anki | `revlog`: una riga per ripasso (carta, voto, intervallo, durata in ms). L'ottimizzatore FSRS stima i parametri personali dalla storia, da ~400 ripassi in su | esiti per evento; calibrazione per utente provata su milioni di ripassi | solo carte; niente lettura o lezione | [docs Anki stats](https://docs.ankiweb.net/manual/stats.md), [dataset FSRS](https://huggingface.co/datasets/open-spaced-repetition/anki-revlogs-10k/blob/main/README.md) [C] |
| Duolingo | log di ogni esercizio, «half-life regression» per la memoria di ogni parola | modello di ritenzione dall'uso reale | invia i dati ai server; il modello è loro | Settles & Meeder 2016, ACL [B] |
| Study Time / Edutime / Study Time Record | minuti per materia, grafici giornalieri, «materia trascurata» | semplici, 0 configurazione | misurano il **tempo**, non l'efficacia | schede degli store [C/D] |
| Studylitics | tempo per corso/argomento, confronto con la finestra precedente, priorità «intelligenti» | analisi per argomento | nessuna prova pubblicata che migliori i voti | scheda App Store [C] |
| Forest, Notion, StudySmarter, RemNote (AI) | timer o statistiche di ripasso | — | dati d'uso non pubblici; la ricerca non ha trovato altro | [?] |

Schema comune: **o** registrano il tempo (le app «study timer»), **o** registrano gli esiti per evento (Anki, Duolingo). Nessuna di quelle trovate collega il tempo speso per strumento agli esiti successivi sullo stesso materiale. È proprio il pezzo che serve a R6.

## Cosa dice la ricerca
- **Le abitudini non coincidono con l'efficacia.** Nell'esperimento di Kornell & Bjork 2008 la spaziatura migliorava l'apprendimento, eppure i partecipanti giudicavano più efficace lo studio concentrato anche dopo aver visto i propri risultati. Una sintesi successiva riporta che oltre l'80% giudicava concentrato ≥ spaziato, mentre solo il 15% rendeva davvero meglio così. — [PubMed 18578849](https://pubmed.ncbi.nlm.nih.gov/18578849/), [PDF](https://bjorklab.psych.ucla.edu/wp-content/uploads/sites/13/2016/07/Kornell_Bjork_2008_PsychScience.pdf) [B]
- **Gli studenti scelgono la rilettura invece del recupero.** Nel questionario di Karpicke, Butler & Roediger 2009 la strategia più citata è rileggere; il recupero attivo compare in ~11% delle risposte (cifra riportata da una fonte secondaria). Il dato del 84% che rilegge viene dalla mia memoria del testo e non l'ho ricontrollato. Quando potevano scegliere, molti toglievano le voci invece di esercitarsi a ricordarle. — [PubMed 19358016](https://pubmed.ncbi.nlm.nih.gov/19358016/) [B]
- **Ciò che funziona davvero.** Il recupero attivo è più efficace del ristudio: g ≈ 0,50 (Rowland 2014) [A]; g ≈ 0,61 per i test di pratica (Adesope et al. 2017, *Review of Educational Research*; cifra dalla mia memoria, la ricerca ha confermato solo la citazione) [A]. Dunlosky et al. 2013: test e pratica distribuita hanno «utilità alta»; rilettura, evidenziatura e riassunto «bassa» [A].
- **Il tempo di studio predice poco.** Plant, Ericsson et al. 2005 non trovano relazione tra ore di studio e media semestrale, a parità di ambiente di studio. Una meta-analisi successiva dà r ≈ 0,15–0,19 tra tempo e media. — [sintesi](https://core.ac.uk/download/46959043.pdf) [B/A]. Per questo il registro **non deve diventare un contatore di ore da massimizzare**.
- **Log contro ricordo: i log battono la memoria, ma non sono neutri.** Il tempo dichiarato e quello registrato concordano a livello di gruppo e divergono molto per il singolo; in uno studio oltre il 50% degli studenti sbagliava la stima dei propri tempi. — [Han 2023 PLOS ONE](https://pmc.ncbi.nlm.nih.gov/articles/PMC10263321/), [WeBWorK](https://arxiv.org/pdf/2005.03826) [B]. Kovanović et al. 2015 mostrano però che **il modo di stimare il tempo sul compito** (soglia d'inattività, pagine lasciate aperte) cambia i risultati delle analisi. — [JLA 2015](https://learning-analytics.info/journals/index.php/JLA/article/view/4501) [B]
- **I cruscotti da soli non provano di aiutare.** La revisione di Matcha et al. 2020 trova cruscotti poco fondati sull'autoregolazione e studenti che faticano a interpretarli; l'efficacia risulta non conclusiva. — [IEEE TLT 2020](https://digital.library.adelaide.edu.au/items/6cb25a66-ac4c-43b5-b12c-d57be8cd9c81) [A]
- **Per arrivare alla causalità su un solo utente** esistono i trial micro-randomizzati: si alterna a caso il suggerimento a ogni occasione e ogni persona fa da controllo a sé stessa. — Klasnja et al. 2015, *Health Psychology* [B]. È materia di R6, ma R6a deve già registrare **cosa è stato proposto** e **cosa è stato scelto**.

### Lezioncina: perché il registro da solo non basta
È lo schema di uno **studio di coorte**: l'esposizione è lo strumento usato, l'esito è il recupero a distanza sullo stesso materiale. Il confondente principale è l'**indicazione**. Fai il quiz quando ti senti pronto, quindi il quiz «sembra» funzionare perché lo scegli sul materiale che sai già. È lo stesso errore di confrontare chi prende un farmaco con chi non lo prende, quando il farmaco lo prende chi sta peggio. Rimedi, in ordine di forza: confronto dentro la stessa persona e sullo stesso materiale; aggiustamento per il livello di partenza (il `prima` di `con:`); e solo con la randomizzazione (R6) una stima causale.

## Valutazione
| Opzione | Efficacia [livello] | Costo | Peso/token | Rischi |
|---|---|---|---|---|
| A. Registro unico nuovo di **tutti** gli eventi (quiz e carte compresi) | stessa base dati di C [B] | ~4 h; ganci anche in `app.js` | `app.js` senza spazio; record doppi | **doppione** dei dati quiz e carte (vietato dalla regola di allineamento) |
| B. Nessun registro: solo un lettore che unisce i record esistenti | lezione, lettore, mappe e ascolto restano invisibili a R6 | ~1 h | 0 B in `app.js` | R6 sovrastima quiz e carte, gli unici visibili (distorsione) |
| **C. Ibrido: un lettore unico + un registro solo per i buchi** | copre tutti gli strumenti; esiti già legati per chiave [B] | **~2–2,5 h** (sotto) | nuovo chunk `uso.js` ~1,2 KB; ganci 60–120 B nei chunk; 0 B in `app.js` | va fissata la soglia d'inattività (Kovanović) |

## Proposta di fusione (C)
- **Da Anki:** una riga per evento con durata ed esito, che poi serve a calibrare. Qui però le righe esistono già (`memoria.log`, `statq`), quindi non si duplicano.
- **Dalle app «timer»:** il tempo per materia, che `sessione` già fornisce. Niente grafico nuovo in R6a (vedi Matcha 2020, Plant 2005).
- **Da Duolingo/Klasnja (per R6):** salvare «proposto contro scelto». In `sessioneora` c'è già (`scelta`, `esclusa`); si aggiunge solo dove manca.
- **Aggiunta nostra:**
  1. **Record `uso`, uno per giorno e per dispositivo**: `uso-AAAA-MM-GG-<dispositivo>`. Contiene, per ogni coppia (strumento, materiale), il primo minuto del giorno, i secondi attivi e il numero di aperture: `{l: [strumento, chiave, min0, sec, n][]}`. Niente testo, solo codici e id (`fileId:p1-p2`, `k` della scheda, id del concetto). Un record per dispositivo vuol dire **zero conflitti** in sincronizzazione, con la stessa logica del contatore di `statq`.
  2. **Tempo attivo:** conta solo a pagina visibile e con un tocco, uno scorrimento o un cambio di pagina negli ultimi **3 minuti**; dopo, si ferma. È la stessa idea del tetto 3× di `sessione-studio`, e la soglia sta scritta in un campo del record, così R6 può tenerne conto.
  3. **Ganci solo sui buchi:** Lezione (anche livello e schermate fatte), Lettore (pagine viste), Mappe (apertura/modifica), Ascolto (secondi ascoltati), Appunti a penna (chunk `mano-editor.js`).
  4. **`Uso.leggi(da, a)`:** un solo lettore che restituisce l'elenco unificato `{giorno, strumento, chiave, sec, esito?}` dai record esistenti più `uso`. È la sola porta da cui passerà R6.
  5. **Trasparenza:** nella scheda del registro errori, una riga «Registro d'uso: N giorni · Esporta · Svuota». Nessuna impostazione nuova visibile, così il tetto di 7 non si supera.

## Piano e tattiche
1. **Test rossi prima:** `test/uso_registro.py` (Chromium 360 px): una lezione di 2 schermate e 1 pagina nel lettore danno un record `uso` con secondi entro ±20% del cronometro; nessuna stringa di testo dell'utente nel record; due dispositivi simulati nello stesso giorno danno 2 record e la somma corretta in `Uso.leggi`. Test Node puro per `Uso.leggi` su record finti (quiz, carte, sessione, uso).
2. **Chunk `uso.js`** (`src/su-richiesta/07-uso.ts`, ~90 righe), tetto proposto 2 KB gzip in CONSTRAINTS.
3. **Ganci** in lezione, lettore, mappe, voce e mano-editor: `caricaChunk('uso.js')` in differita, così non rallenta nulla.
4. Riga di trasparenza, voce tutorial in `ELENCO` se serve, tabella di allineamento.
5. Suite, CI sul ramo, Chromium 360 px, aggiornamento dell'handoff.

**Stima** (dai dati di L2–L6, ~1 h per blocco di ganci con test): 2–2,5 h; ~400–600k token, quasi tutti letture dalla cache della sessione; 0 €.

## Decisioni per l'utente
1. Architettura: **C ibrido (consigliata)** · A registro unico · B nessun registro.
2. Soglia d'inattività: **3 min (consigliata)** · 2 min · 5 min (più adatta alla lettura lenta, gonfia i tempi se la pagina resta aperta).
3. Conservazione: **12 mesi, poi riassunto per settimana (consigliata)**, ~180 KB l'anno in `dati.json` · per sempre · 90 giorni.
4. Interfaccia in R6a: **solo la riga di trasparenza (consigliata)** · un grafico «tempo per strumento» già ora (sconsigliato: rinforza l'idea «più ore = meglio»).
5. Ascolto e appunti a penna nel primo giro: **sì (consigliato)** · solo lezione, lettore e mappe.

## Fonti
- Kornell & Bjork 2008, *Psychological Science* 19(6): https://pubmed.ncbi.nlm.nih.gov/18578849/
- Karpicke, Butler & Roediger 2009, *Memory* 17(4): https://pubmed.ncbi.nlm.nih.gov/19358016/
- Plant et al. 2005, *Contemporary Educational Psychology* 30: https://core.ac.uk/download/46959043.pdf
- Han 2023, PLOS ONE: https://pmc.ncbi.nlm.nih.gov/articles/PMC10263321/ · WeBWorK: https://arxiv.org/pdf/2005.03826
- Kovanović et al. 2015, JLA 2(3): https://learning-analytics.info/journals/index.php/JLA/article/view/4501
- Matcha et al. 2020, IEEE TLT 13(2): https://digital.library.adelaide.edu.au/items/6cb25a66-ac4c-43b5-b12c-d57be8cd9c81
- Klasnja et al. 2015, *Health Psychology* 34: https://pmc.ncbi.nlm.nih.gov/articles/PMC4732571
- Anki/FSRS: https://docs.ankiweb.net/manual/stats.md · https://huggingface.co/datasets/open-spaced-repetition/anki-revlogs-10k/blob/main/README.md
- Rowland 2014, Adesope et al. 2017, Dunlosky et al. 2013: dalla mia memoria, citazioni confermate dalla ricerca, cifre da ricontrollare.
