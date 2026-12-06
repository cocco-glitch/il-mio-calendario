# Scouting — Registro di calibrazione FSRS, accorgimento 4a (2026-12-06)

> Solo scouting, nessun codice. Handoff su Drive **non verificato**: il mandato esclude Drive.
> Sigle delle prove: [A] meta-analisi o revisione sistematica · [B] studio sperimentale o di simulazione · [C] documentazione ufficiale o dati dichiarati · [D] forum o opinione · [?] non verificato · [M] misura fatta qui sul codice.

## Domanda
Il piano (`docs/architettura/piano-spedizione.md:39`) dice: «a ogni ripasso si salvano la ritenzione prevista e l'esito osservato». Oggi va deciso **solo** cosa registrare, dove, in che formato e con che costo. Più avanti l'accorgimento 4b, cioè il grafico «previsto contro osservato» e la correzione delle metriche di padronanza, deve funzionare senza rifare nulla.
Criterio di riuscita: dopo N settimane d'uso, 4b calcola per ogni tipo di oggetto curva di calibrazione, log loss, RMSE(bins) e AUC. Il bundle principale deve crescere di circa 0 B e `dati.json` di pochi KB al mese.

## Già nel progetto

### Scheduler
- Unico nucleo **FSRS-5 con i parametri predefiniti** (`src/07-fsrs.ts:8`, 19 pesi `W`), senza ottimizzazione per utente.
- La formula è `R = (1 + F·t/S)^-0,5` (`src/07-fsrs.ts:12`). Il passo è deterministico (`src/07-fsrs.ts:17-29`) e ragiona a giorni interi.
- La ritenzione desiderata (`Ripassi.ritenzione`, `src/07-memoria.ts:33-37`: 0,90, o 0,95 a 14 giorni dall'esame) cambia **solo l'intervallo**, non R.

### Oggetti ripassati e informazione già salvata
| Oggetto | Dove si registra il ripasso | R prevista prima della risposta | Esito osservato | Storia già salvata | Bundle |
|---|---|---|---|---|---|
| Flashcard | `Carte.valuta` `src/07-carte.ts:195-202`, chiamata da `avanti` `:283` | `Ripassi.recuperabilita(t, m.s)` dallo stato in `memoria` (`:175`) | voto 1–4 (Gira) oppure 3/1 (Scelta, Scrivi: `src/07-carte.ts:335,346-347`) | `memoria.log` = `[giorno, voto, –, secondi]`, ultimi 50 (`:201`) | app.js |
| Domanda dei quiz (solo modo «neuro», con certezza) | `registraStat` `src/07-quizapp.ts:148-170`, `Neuro.pianifica` `src/07-neuro.ts:93-115` | da `statq.neuro` (`d`, `s`, `ultimo`) | giusto/sbagliato + certezza 1–3 → voto (`votoCaso`, `src/07-neuro.ts:88-90`) | `statq.confidenceLog` = `{ts, corretto, livelloCertezza, tempoRispostaMs}`, **ultimi 10** (`MAX_LOG`, `src/07-neuro.ts:33`) | app.js |
| Sezione di un appunto | `valutaSezione` `src/07-appunti.ts:111-117` | stato in `memoria` | voto 1–4 | `memoria.log` = `[giorno, voto]`, ultimi 30 (`:116`) | app.js |
| Sotto-step del piano | `Ripassi.registra` / `salvaStato` `src/07-memoria.ts:68-114` | `Ripassi.ricordo` (`:125-128`) | voto dal punteggio della scheda (`:28`); 0 = solo esposto | `memoria.log` ultimi 50 (`:77`) + `prima` | app.js |
| Concetto (padronanza) | `Concetti.aggiorna` `src/su-richiesta/07-concetti.ts:99-115` | `Fsrs.recuperabilita` in `stato` (`:121`) | voto da giuste/totale; `ver` = `[giorno, giuste, tot, illusioni]` | `log` ultimi 50 (`:111`), `ver` ultimi 20 (`:114`) | motore-studio.js |
| Ripasso libero delle carte fuori scadenza | `src/07-carte.ts:283` (`opz.libere`), `su-richiesta/07-ripassocarte.ts:3` | — | — | **nessuna**: per scelta non tocca FSRS | — |

### Il punto chiave [M]
**I dati che servono a 4b esistono già da v0.7 (carte, sotto-step) e da v0.54 (quiz).** Ogni record `memoria` e `statq` contiene la sequenza «data, voto» dell'elemento: è l'equivalente del revlog di Anki, diviso per elemento. Il nucleo FSRS è puro e deterministico. Rigiocando il log con `Fsrs.passo` si ottiene, per ogni ripasso, lo stato prima della risposta, quindi la R che l'app prevedeva, e l'esito.

Salvare la R accanto a ogni ripasso sarebbe ridondante, finché valgono tre condizioni:
1. i pesi `W` e le regole del passo non cambiano, oppure si registra da quando cambiano;
2. i log non vengono troncati prima che 4b li legga;
3. si conosce il **modo** in cui l'esito è stato osservato.

### Lacune vere
1. **Modo della carta non registrato.** Gira, Scelta e Scrivi finiscono nello stesso log (`src/07-carte.ts:201`). «Scelta» è riconoscimento fra 4 risposte, quindi l'esito osservato è gonfiato rispetto alla R di richiamo libero. Senza il modo, 4b non separa i tre casi.
2. **Log dei quiz troncato a 10 tentativi.** Le domande più ripetute, cioè le più difficili, perdono l'inizio della storia e non si possono più rigiocare. Escluderle distorce proprio le fasce di R bassa. `src/su-richiesta/07-preparazione.ts:25,31` ammette già questo limite («il primo tentativo conta solo se il registro è completo»).
3. **Conflitti fra dispositivi.** `memoria` vince all'ultima scrittura (`src/03-modello.ts:337`). Per `statq` vincono il `confidenceLog` e `neuro` del record più recente (`StatQC.unisci`, `src/03-modello.ts:371-380`): si sommano solo i contatori. Se la stessa carta viene ripassata su due dispositivi prima della sincronizzazione, si perde un ripasso: dallo scheduling oggi, dalla calibrazione domani. Per un utente singolo è raro. Va risolto nell'accorgimento 2 (vedi Piano, punto 5).
4. **Quiz migrati da SM-2** (`src/07-neuro.ts:100`, `Fsrs.daSm2`): il primo passo FSRS non si rigioca in modo esatto. Riguarda solo i record anteriori al blocco 3. Si rigiocano «come se fosse stato FSRS fin dall'inizio» (valutazione del modello, come fa il benchmark) oppure si escludono.
5. **Arrotondamento.** `neuro.d` e `neuro.s` si salvano a 3 decimali (`src/07-neuro.ts:111-112`). Il replay deve arrotondare allo stesso modo.

### Decisioni e vincoli già in vigore
- Peso: `app.js` ≤ 313.344 B gzip -9, oggi 313.149 B: margine 195 B (`docs/DECISIONI.md:240`, `CONSTRAINTS.md:66`).
- Un solo archivio, niente doppioni (regola di allineamento, `AGENTS.md`).
- `dati.json` è un solo file, caricato intero a ogni sincronizzazione (`src/06-drive.ts:320-321`).
- I record `memoria` non vengono eliminati quando si cancella la carta. Unica eccezione è l'annulla di `src/07-cattura.ts:126`. La storia resta disponibile.
- Volumi reali [M]: 3.906 domande nella banca (`studio/banca/banca-step-2.json` 1.854, `banca-step-3.json` 2.052) e 299 schede nei pacchetti (`studio/pacchetti/step-1..3.json`). Le flashcard sono dell'utente, non nel repository.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Anki + FSRS («Evaluate», ottimizzatore) | Tabella `revlog`: una riga per ripasso (id = timestamp, carta, voto, intervallo, tempo). La R non è salvata: «Evaluate» e l'ottimizzatore ricalcolano le previsioni dalla storia | Una sola fonte di verità; si rivaluta con parametri nuovi; log loss e RMSE(bins) a richiesta | Il revlog cresce senza limiti; esiste una richiesta degli utenti per salvare la R nei log | AnkiDroid wiki «Database Structure» [C]; thread «Store Retrievability in Review Logs», forums.ankiweb.net, letto solo il titolo (host bloccato) [?]; FAQ FSRS: da Anki 24.06 nessun minimo di ripassi per ottimizzare (prima 400, poi 1.000) [C, tramite riassunto di ricerca] |
| srs-benchmark (open-spaced-repetition) | Valuta su revlog grezzi di circa 10.000 collezioni (~350 M ripassi senza quelli dello stesso giorno). Usa tre metriche: log loss, RMSE(bins) e AUC | Le bin di RMSE sono per **intervallo, numero di ripassi, numero di lapsi**, non per R prevista: la versione per R prevista era aggirabile. I ripassi dello stesso giorno si escludono. L'esito è binario: Again = 0, altri voti = 1 | Servono i dati grezzi per elemento: aggregati per fascia di R non bastano | README di srs-benchmark e wiki awesome-fsrs «The Metric», 2026 [C] |
| RemNote | FSRS-6 integrato con ottimizzatore che legge la storia dei ripassi | Pesi per utente | Nessun pannello di calibrazione documentato | help.remnote.com «The FSRS spaced repetition algorithm» [C] |
| Mochi | FSRS facoltativo, voto binario (Ricordato/Dimenticato), nessun ottimizzatore interno: la storia si esporta (.mochi) e si ottimizza fuori | La storia completa nell'esportazione basta per analizzare dopo | Niente analisi in app | mochi.cards/docs/reviewing/fsrs [C] |
| Duolingo (con AI: half-life regression) | Modello addestrato sulle tracce di ripasso (~13 M) che prevede la probabilità di richiamo; valutato con MAE, AUC e correlazione | Dimostra che il valore sta nelle tracce grezze: sulle stesse tracce si addestrano e confrontano modelli diversi | La MAE è contestata come metrica (rianalisi Papoušek) | Settles e Meeder, ACL 2016 [B]; repository duolingo/halflife-regression [C]; Papoušek, blog [D] |

Lezione comune: **tutte salvano la storia grezza dei ripassi e calcolano le previsioni dopo.** Nessuna, tra quelle documentate, salva aggregati per fascia di R.

## Cosa dice la ricerca
- **Metriche di calibrazione dei modelli di memoria.** Log loss e RMSE(bins) misurano la calibrazione, l'AUC la discriminazione. La RMSE per fasce di R prevista si può aggirare, quindi va letta insieme alle altre — awesome-fsrs wiki «The Metric», 2026 [C].
- **Quanti dati per una curva affidabile.**
  - Per curve di calibrazione flessibili servono almeno 200 eventi e 200 non-eventi — Van Calster e coll., *J Clin Epidemiol* 2016 [B, metodologico]. Per stime precise spesso servono di più, e la soglia dipende dalla distribuzione delle previsioni — Riley, Snell e coll., *J Clin Epidemiol* 2021, simulazione [B].
  - Conto fatto qui [M]: con ritenzione 0,90 i lapsi sono circa il 10%, quindi 200 lapsi ≈ **2.000 ripassi per tipo di oggetto**.
  - Con un ritmo di 100–300 ripassi al giorno servono 1–3 settimane per le carte e di più per i quiz in modo neuro.
  - Per una singola fascia: con n = 100 a p = 0,8 l'intervallo al 95% è ±7,8 punti; con n = 400 scende a ±3,9 [M, binomiale].
  - Poiché si ripassa quando R ≈ 0,9, le fasce sotto 0,7 si riempiono solo con i ritardi: serviranno mesi, e per questo conviene partire presto.
  - Limite: queste soglie vengono dalla medicina predittiva, non dalla memoria [condizione al contorno].
- **Metacognizione: la certezza dichiarata contro l'esito.**
  - L'autovalutazione dei medici è poco accurata: in 13 confronti su 20 la relazione con la misura esterna è scarsa, nulla o inversa. I meno abili e i più sicuri sono i peggiori — Davis e coll., *JAMA* 2006, revisione sistematica [A]. Sono esclusi gli studenti.
  - Negli studenti di medicina la sovrastima è persistente — *BMC Med Educ* 2022 [B]. Il marking basato sulla certezza è stato studiato su 842 studenti — Tabibzadeh e coll., *BMC Med Educ* 2020 [B].
  - La sovrastima porta a smettere troppo presto di studiare — Dunlosky e Rawson, *Learning and Instruction* 2012 [B].
  - Implicazione: il `confidenceLog` (certezza ed esito) è già un secondo registro di calibrazione, quello dello studente. 4b può mostrarlo accanto a quello del modello a costo zero.
- **Scelta multipla e probabilità di richiamo.** Su una domanda a k opzioni la risposta giusta per caso ha probabilità circa 1/k, quindi l'esito osservato ≈ R + (1 − R)/k. A R = 0,7 con 5 opzioni l'atteso è 0,76 [M, modello standard di correzione per il caso]. La curva dei quiz va quindi corretta con k, che si ricava dalla domanda: non serve registrarlo.

## Valutazione
Volumi per le stime: 200 ripassi al giorno, 365 giorni. Byte gzip misurati con sostituzioni testuali su una copia di `dist/app.js` (base 312.825 B, build locale, non quella ufficiale da 313.149 B) [M].

| Opzione | Dati per 4b | Spazio in `dati.json` | Codice in app.js | Conflitti fra dispositivi | Rischi |
|---|---|---|---|---|---|
| **(d) Il registro sono i log per elemento già esistenti, più due ritocchi: modo della carta e tetto dei quiz** | Tutto: curva per fasce di R, log loss, RMSE(bins) per intervallo/ripassi/lapsi come il benchmark, AUC, filtro dei ripassi dello stesso giorno, rivalutazione con pesi nuovi, ottimizzazione dei pesi per utente | Nuovo: modo della carta +9 B per ripasso di carta (≈ +0,3–0,6 MB l'anno se metà dei ripassi sono carte); tetto quiz 10 → 30: ≈ +50–100 KB l'anno realistici (93 B per tentativo, solo per le domande con più di 10 tentativi) | **+7 B** (modo) **+3 B** (tetto) ≈ **+10 B** | Come oggi: vince l'ultima scrittura per elemento, perdita rara | Dipende dal determinismo del replay: va protetto da un test (Piano, punto 3) |
| (a) Un record per ripasso (`calib-…`) | Tutto | ≈ 146 B per ripasso → **≈ 10,7 MB l'anno**, caricati interi a ogni sincronizzazione | ~150–250 B (5 punti di scrittura, tutti in app.js tranne i concetti) | Nessuno (id unici) | Doppione dei log; `dati.json` ingestibile prima dell'accorgimento 2 |
| (a′) Tuple compatte per dispositivo e mese (`cal-<disp>-<mese>`) | Tutto | ≈ 27 B per ripasso → **≈ 2 MB l'anno** | ~120–200 B | Nessuno (un record per dispositivo) | Doppione dei log, oltre il margine di peso |
| (b) Contatori per fascia di R × tipo × dispositivo (somme come StatQC) | Solo la curva per fasce di R e log loss sommato (AUC approssimata). Niente RMSE(bins) del benchmark, niente rivalutazione con pesi nuovi, niente ottimizzazione, niente filtri decisi dopo | ~5 KB costanti | ~200–300 B (fasce e log loss calcolati alla scrittura) | Nessuno (PN-counter) | Scelte irreversibili oggi (fasce, filtri, pesi); la RMSE per fasce di R è aggirabile [C] |
| (c) Ibrido: ultimi N grezzi + aggregati | Somma di (a′) e (b) | ≈ 1 MB l'anno o più | ~300 B | Misti | Due archivi della stessa cosa: viola «niente doppioni» |
| (e) Raccoglitore nel chunk `motore-studio.js` (caricato a ogni avvio da «Adesso», `CONSTRAINTS.md:67`): copia le voci nuove dei log in un archivio per dispositivo prima che vengano troncate | Tutto, anche oltre i tetti e senza perdite da conflitto | ≈ 27 B per ripasso, come (a′) | **0 B** (60–90 righe nel chunk) | Nessuno | Doppione; vale la pena solo se il punto 2 delle lacune pesa davvero. Si può aggiungere dopo senza rifare nulla |

## Proposta di fusione
**Opzione (d): niente archivio nuovo. Il registro di calibrazione è il log per elemento che l'app già scrive.** È il revlog di Anki diviso per elemento: le previsioni si ricalcolano dopo, come fanno Anki «Evaluate», srs-benchmark e Duolingo HLR [C].

Si aggiunge solo ciò che oggi manca e che non si può ricostruire:
1. **Modo della carta** come 5° elemento del log: `[giorno, voto, –, secondi, 'gira'|'scelta'|'scrivi']` (`src/07-carte.ts:195,201,283`). Gli altri tipi non ne hanno bisogno: appunti e sotto-step sono sempre autovalutati, i quiz hanno già la certezza e il tipo di domanda.
2. **Tetto dei tentativi dei quiz da 10 a 30** (`src/07-neuro.ts:33`), così le domande difficili restano rigiocabili.
3. **Contratto di riproduzione** scritto in `DECISIONI.md` e protetto da un test Node:
   - FSRS-5 con i `W` attuali, giorni interi locali, arrotondamento a 3 decimali per i quiz;
   - se un giorno `W` cambia, per esempio con l'ottimizzazione in 4b, si scrive da che data e il replay usa i pesi giusti per periodo;
   - in 4b l'esito binario è `voto > 1`, si scartano i ripassi dello stesso giorno (come il benchmark), i quiz si correggono per il caso con k opzioni e la R dei concetti si confronta con giuste/totale di `ver`.

**Cosa si scarta e perché.**
- (a) e (a′): doppione dei log e megabyte su un `dati.json` monolitico.
- (b): butta via proprio i dati che rendono possibile la parte di 4b chiamata «correzione delle metriche di padronanza», cioè rivalutare e ottimizzare, e congela oggi scelte che si capiranno solo vedendo i dati.
- Il ripasso libero resta fuori dal log, come deciso (`su-richiesta/07-ripassocarte.ts:3`).

**Premessa contestata.** «Va iniziato presto perché i dati devono accumularsi» è già vero da v0.7: i dati si stanno accumulando. Cominciare presto oggi vuol dire **chiudere le due lacune** (modo e tetto) e **proteggere il determinismo**, non creare un registro nuovo.

## Piano e tattiche
1. **Modo nel log delle carte.** `Carte.valuta(v, g, sec, mo?)` scrive `[oggiK, g, undefined, sec, mo]`. `avanti` passa il modo effettivo della carta. Attenzione: `modoQui` torna a «gira» se le alternative sono poche (`src/07-carte.ts:316`), quindi serve una variabile esterna o si accetta di registrare `modo`. Tipo `Memoria.log` in `src/03-modello.ts:113`. Prova: in Chromium tre carte in Gira, Scelta e Scrivi, poi verifica in IndexedDB che `memoria.log` abbia il 5° elemento. Circa 5 righe, +7 B.
2. **`MAX_LOG = 30`** in `src/07-neuro.ts:33` e commento in `src/su-richiesta/07-preparazione.ts:25`. Effetto visibile: in Preparazione la statistica «primo tentativo» conta più domande (`:31`). Prova: test Node su `Neuro.aggiungiTentativo` con 31 tentativi → ne restano 30. 2 righe, +3 B.
3. **Guardia del replay**, nuovo test Node `test/calibrazione-replay.mjs` (fuori dal bundle):
   - per carte, appunti, sotto-step, concetti e quiz genera storie sintetiche con le funzioni vere, rigioca il log da zero e verifica che `d`, `s` e `due` coincidano con quelli salvati;
   - fallisce se qualcuno cambia `W`, `Fsrs.passo` o le regole di arrotondamento senza aggiornare il contratto.
   Circa 60–80 righe.
4. **Decisione** in `docs/DECISIONI.md` con il contratto di riproduzione; in `CONSTRAINTS.md` la riga del test. Circa 10 righe.
5. **Da annotare per l'accorgimento 2** (sync per record), a costo zero oggi: unire `memoria.log` e `statq.confidenceLog` come **unione ordinata delle voci**, non con «vince l'ultimo». Così spariscono le perdite da conflitto anche per la calibrazione.
6. **Per 4b, non ora:** nuovo chunk su richiesta, per esempio `calibrazione.js`, aperto da Statistiche. Calcola curva, log loss, RMSE(bins) e AUC per tipo e per modo, più la curva certezza/esito dei quiz. Costo in app.js: solo il caricatore, circa 30–60 B, da pagare allora.

Allineamento (regola ⭐) — stato di ogni fonte rispetto a 4b:
| Fonte | Collegamento ai dati | Flusso | Interfaccia | Nota |
|---|---|---|---|---|
| Flashcard `src/07-carte.ts:195-202` | 🟡 manca il modo | ✅ | ✅ nessun cambio | punto 1 |
| Quiz neuro `src/07-quizapp.ts:157-166` | 🟡 tetto 10 | ✅ | ✅ | punto 2 (si tocca `07-neuro.ts`, non `07-quizapp.ts`) |
| Quiz senza certezza (Esame, simulazione) `src/07-quizapp.ts:449` | ❌ nessun passo FSRS, quindi nessuna previsione | ✅ per scelta | ✅ | da lasciare così: esito senza modello |
| Appunti `src/07-appunti.ts:111-117` | ✅ | ✅ | ✅ | tetto 30 ripassi per sezione, sufficiente |
| Sotto-step `src/07-memoria.ts:68-114` | ✅ | ✅ | ✅ | voto 0 = esposto, da escludere in 4b |
| Concetti `src/su-richiesta/07-concetti.ts:99-115` | ✅ | ✅ | ✅ | esito frazionario in `ver` (ultimi 20) |
| Ripasso libero `src/07-carte.ts:283` | ❌ per scelta | ✅ | ✅ | resta fuori |

## Decisioni per l'utente
1. **Dove sta il registro?**
   - **(d) Nei log per elemento che esistono già, ricalcolando la R in 4b [consigliata]**: 0 archivi nuovi, ≈ +10 B, tutte le metriche di 4b possibili.
   - (b) Contatori per fascia: piccoli, ma chiudono la strada a rivalutazione e ottimizzazione.
   - (a′) Archivio compatto per dispositivo: ≈ 2 MB l'anno in `dati.json` e oltre il margine di peso.
2. **Modo della carta nel log?**
   - **Sì, come 5° elemento, +7 B [consigliata]**: senza, «Scelta» falsa la curva delle carte.
   - No: 4b tratta tutte le carte come richiamo libero.
3. **Tetto dei tentativi dei quiz?**
   - **30 [consigliata]**: +3 B, ≈ +50–100 KB l'anno realistici.
   - 10 com'è: le domande più difficili diventano non rigiocabili, con distorsione nelle fasce basse.
   - Raccoglitore (e) nel chunk: 0 B in app.js, ma un secondo archivio.
4. **Quando farlo?**
   - **Dopo il recupero di peso del coordinatore e dopo U-067/U-108 [consigliata]**: i 10 B non vanno a togliere margine a R16, e le righe di `07-carte.ts` potrebbero toccare un eventuale Annulla del voto.
   - Subito: le modifiche sono minime.
5. **Ripasso libero nel registro?**
   - **No, come deciso il 28/11 [consigliata]**.
   - Sì, con un segno: dati in più nelle fasce di R alta, ma tocca app.js e il significato del log.

Può essere migliorato? Domanda aperta: se l'utente usa poco la modalità «neuro» dei quiz, la calibrazione dei quiz resterà scarna. Si potrebbe proporre la certezza anche fuori da «neuro», ma è una scelta didattica, non di 4a.

## Fonti
- Codice e documenti del progetto, con file e riga nel testo [M].
- open-spaced-repetition, srs-benchmark, README — https://github.com/open-spaced-repetition/srs-benchmark (letto il 06/12/2026) [C]
- open-spaced-repetition, awesome-fsrs wiki «The Metric» — https://github.com/open-spaced-repetition/awesome-fsrs/wiki/The-Metric (rev. 2026) [C]
- AnkiDroid, «Database Structure» — https://github.com/ankidroid/Anki-Android/wiki/Database-Structure [C]
- Anki forum, «Store Retrievability in Review Logs» — https://forums.ankiweb.net/t/store-retrievability-in-review-logs/65374 (solo titolo: host non raggiungibile da qui) [?]
- Anki FAQ FSRS (soglie di ripassi per l'ottimizzatore) — https://docs.ankiweb.net/faqs/frequently-asked-questions-about-fsrs.md (non letta direttamente: host bloccato; dato riportato da un riassunto di ricerca) [C/?]
- RemNote, «The FSRS spaced repetition algorithm» — https://help.remnote.com/en/articles/9124137-the-fsrs-spaced-repetition-algorithm [C]
- Mochi, «FSRS» — https://mochi.cards/docs/reviewing/fsrs/ [C]
- Settles B., Meeder B., «A Trainable Spaced Repetition Model for Language Learning», ACL 2016 — https://github.com/duolingo/halflife-regression [B]
- Papoušek J., «Analysis of Half-life Regression Model Made by Duolingo» — https://papousek.github.io/analysis-of-half-life-regression-model-made-by-duolingo.html [D]
- Van Calster B. e coll., «A calibration hierarchy for risk models was defined», J Clin Epidemiol 2016 — https://lirias.kuleuven.be/retrieve/577522 [B]
- Riley R.D., Snell K.I.E. e coll., «External validation of clinical prediction models: simulation-based sample size calculations were more reliable than rules-of-thumb», J Clin Epidemiol 2021 — https://pmc.ncbi.nlm.nih.gov/articles/PMC8352630/ [B]
- Davis D.A. e coll., «Accuracy of physician self-assessment compared with observed measures of competence», JAMA 2006 — https://pubmed.ncbi.nlm.nih.gov/16954489/ [A]
- Tabibzadeh N. e coll., BMC Med Educ 2020 — https://link.springer.com/10.1186/s12909-020-02352-6 [B]
- Sovrastima persistente negli studenti di medicina, BMC Med Educ 2022 — https://link.springer.com/10.1186/s12909-022-03820-x [B]
- Dunlosky J., Rawson K.A., «Overconfidence produces underachievement», Learning and Instruction 22 (2012) 271–280 [B, letto tramite citazioni secondarie]

Lezioncina — *calibrazione e discriminazione*. Un modello può ordinare bene le carte (AUC alta: le carte «a rischio» sono davvero quelle che dimentichi) e sbagliare i numeri: dice 90% quando ricordi il 75%. È mal calibrato. Le due proprietà si misurano separatamente: log loss e RMSE(bins) per i numeri, AUC per l'ordine. Per entrambe servono i singoli ripassi, non le medie: per questo si conserva la storia grezza e i conti si fanno dopo.
