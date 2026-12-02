# Quiz riprendibile, note rapide, calcolo e contrassegni

Base: v0.69.0, commit `7656d08`. Pacchetto autorizzato in chat con «Continua» dopo il piano. Brief originale e addendum contenuti in `Brief_unificatore_piani_fonti_studio_quiz.docx`, insieme a `Brief_interventi_app_punti_2_9.docx`. Nessun rilascio autorizzato o eseguito.

## Comportamento

- Oggi offre «Riprendi quiz» per il tentativo incompleto più recente del dispositivo. L'apertura ordinaria della scheda avvia un quiz dalla banca aggiornata: non sostituisce l'azione esplicita di ripresa.
- Il checkpoint conserva domande, immagini, ordine delle opzioni, domanda corrente, risposte, bozze, abbinamenti parziali, certezza, contrassegni, note, calcolo, modalità e scadenza assoluta della simulazione.
- Le statistiche della risposta e il checkpoint sono salvati insieme con `Stato.atomico`. Gli esiti e il consolidamento hanno identificativi idempotenti. La riapertura non ripete la registrazione delle risposte.
- Web Locks impedisce due quiz contemporanei tra finestre dello stesso account; nella stessa finestra un nuovo quiz sostituisce quello precedente conservandone il checkpoint. Senza Web Locks il quiz persistente viene rifiutato con avviso, senza simulare una garanzia di esclusione.
- Note rapide autosalvate nella sessione, distinte dagli appunti permanenti. «Salva come appunto» crea una sola volta un record Appunto collegato alla scheda e, quando noto, al concetto. Nessuna carta viene creata implicitamente dal testo della nota e nessun appunto personale viene sovrascritto.
- Il calcolo usa `Calcolo` e `calcoliInTesto`, con trigonometria in gradi. Nessuna nuova libreria, verifica dimensionale o richiesta AI.
- Contrassegni con conteggio, navigazione durante lo svolgimento e riepilogo delle domande marcate dopo la consegna. Consultare le note finali non riapre il tentativo.
- Il compositore consente di autorizzare separatamente note e calcolo in Esame; predefiniti disabilitati. La modalità della simulazione non cambia durante lo svolgimento.
- Le anteprime `prova` restano senza checkpoint e senza strumenti che creano dati personali.
- «Salvato» appare dopo conferma della transazione; un guasto mostra «Non salvato · riprova» e mantiene le scritture per il tentativo successivo.

## File e riuso

`07-quizapp.ts` conserva il motore; contratti e ingresso leggero in `07-quizsessione-tipi.ts`. Pannelli e coordinamento dei checkpoint sono in `su-richiesta/07-quizsessione.ts`, nel nuovo chunk `quiz-sessione.js` e nel CSS omonimo caricati al primo uso. `build.mjs` e service worker includono il chunk senza inserire la creazione nel percorso di studio. Budget aggiunto: massimo 12 KB gzip, senza cambiare gli altri tetti.

`02-db.ts` segnala anche il fallimento del fallback localStorage. `03-modello.ts` raggruppa le scritture e dimentica quelle pendenti allo svuotamento account. `Cattura`, `FineQuizUI` e `ComponiQuiz` riusano progressi, padronanza, ripassi e risultati esistenti.

## Verifiche e ripresa del lavoro

Prima corsa completa: 68 passati, 2 falliti, 1 saltato. Editor: riprodotto il conflitto tra ripresa automatica e banca modificata; corretto separando apertura ordinaria e ripresa. Regole: errore prima di chiamare QuizApp perché la scheda non era ancora caricata dopo 1500 ms; ripetizione passata e aggiunta attesa esplicita della scheda, con tutte le asserzioni conservate.

Controlli mirati verdi: TypeScript, Logica 130/130, Contratto 61/61, FineQuiz 36/36, Concetti 39/39, nuovo test transazionale e Chromium `quizsessione`, editor, regole, componiquiz e prestazioni. Chromium automatico: reload, bozze, abbinamenti, note, promozione singola, contrassegni, mancati doppi aggiornamenti, seconda finestra, guasto DB simulato, timer ripreso, permessi Esame, account e layout 390/820/1280. Verifica visuale con `playwright-cli` su `test/servi.py` a 360 px e 1280 px, CSP normale, note e calcolo, nessun errore di pagina né overflow. Nessun provider reale utilizzato.

Corsa completa definitiva: **70 passati, 0 falliti, 1 saltato** (`spiegazioni`, fixture assente come prima). Log locale: `test/artifacts/suite-quiz-definitiva.log`. Il controllo mirato finale passa anche per anteprime prive di effetti e conservazione del tentativo precedente dopo «Rifai tutto».

Controllo aggiuntivo dopo la suite: `anteprima.html` include JS e CSS degli strumenti e apre le note senza richieste esterne al chunk o al suo stile. Nuova esecuzione completa di `test/quizsessione.py` verde sulla build che include questa compatibilità. Il codice del motore quiz è invariato rispetto alla suite verde; l'ultima modifica al chunk amplia soltanto il riconoscimento del CSS già incluso nell'anteprima.

Limiti del pacchetto: ripresa sullo stesso dispositivo, quiz nativi (non il contenuto degli iframe HTML), nessuna estensione ai controlli delle fonti o alla correzione differita già esistente. I quiz numerici ripresi mantengono i numeri del checkpoint: il pulsante propone «Rifai tutto», senza promettere una nuova generazione. Oggi espone il tentativo incompleto più recente; un selettore completo dello storico non fa parte di questa tranche.

I cinque JSON di `studio/pacchetti`, `.playwright-cli/`, `AGENTS.md` e `test/artifacts/` erano già modificati o non tracciati all'avvio e non vanno inclusi automaticamente in un commit. Nessun aggiornamento Drive: richiede autorizzazione esplicita secondo la matrice.

## Revisione per il rilascio — 27/11/2026, Codex

Decisione tecnica: **non rilasciare ancora**. Base verificata: HEAD `7656d08`, v0.69.0. Handoff attivo e matrice letti direttamente su Drive: l'handoff termina con il rilascio v0.68.0 e non contiene questo pacchetto; la deroga F della matrice permette a Codex anche la revisione. Nessun push, commit o aggiornamento Drive eseguito. Diff applicativi e dati preesistenti preservati.

1. **P1 — una riprova può ripristinare un risultato annullato.** In `Stato.atomico`, `daRitentare` conserva copie delle scritture fallite; `Stato.salva` fuori da un gruppo non aggiorna quelle copie. Riproduzione Node sul vero `03-modello.ts` trasposto con TypeScript, usando un DB simulato: fallire il salvataggio atomico di progresso e checkpoint; ripristinare il DB; eliminare il progresso con `Stato.elimina` (come nell'annullo di Cattura); salvare un nuovo checkpoint. Dopo l'annullo il DB contiene `deleted: true`; dopo il checkpoint contiene di nuovo `punteggio: 100`, senza `deleted`, mentre la memoria lo considera ancora eliminato. Al reload il progresso ritorna. Correzione richiesta: coordinare le scritture ordinarie e la coda delle riprove, impedendo a uno snapshot precedente di sovrascrivere una modifica più recente, incluse le lapidi.

2. **P1 — consolidamento incompleto senza recupero dopo interruzione.** `registraRisultato` imposta `registrato = true` e salva il checkpoint con l'esito; `Cattura.salva` avvia poi `FineQuizUI.dopo` con una Promise separata. Se la pagina si chiude prima di quel seguito, o la sua transazione fallisce e poi si ricarica, l'esito resta registrato senza il marcatore `qfine` e senza i relativi aggiornamenti di padronanza/carte. Alla ripresa `risultato()` esce subito quando `registrato` è vero: manca un percorso che riconcili il consolidamento pendente. Rilievo verificato sul flusso del sorgente; non riprodotto in Chromium in questa sessione. Correzione richiesta: persistere il lavoro di consolidamento pendente e completarlo in modo idempotente alla riapertura, separando gli effetti dalla ricostruzione dell'interfaccia.

Verifiche della revisione: `npx tsc --noEmit` verde, `git diff --check` verde, `node test/quizsessione.mjs` 3/3 (errore disco simulato previsto). Letto il log definitivo precedente: 70 ok, 0 falliti, 1 saltato E2. Nessuna nuova suite completa: nessun codice applicativo modificato. Nuova prova Chromium non eseguita: Python assente dal PATH, WSL prima restituisce `Bash/E_ACCESSDENIED` e, con esecuzione elevata, `execvpe(/bin/bash) failed: No such file or directory`; nessun interprete trovato nelle posizioni Windows controllate. Le prove Chromium del pacchetto precedente restano quelle documentate sopra. Nessun provider reale usato.

Prossimo passo: correggere i due P1, aggiungere regressioni per annullo dopo guasto e reload prima del consolidamento, quindi verificare in Chromium locale e rieseguire i controlli canonici. Solo dopo rivalutare il rilascio con autorizzazione esplicita, versione distinta, fetch, CI e controllo del sito.

## Correzioni P1 — 27/11/2026, Codex

Autorizzazione: «Procedi» dopo la revisione. Nessun rilascio incluso in questa correzione; base e diff preesistenti conservati.

- `03-modello.ts`: anche i salvataggi ordinari e le unioni aggiornano l'eventuale copia da ritentare; una conferma rimuove solo la copia che ha effettivamente scritto. Le rimozioni fisiche scartano le scritture pendenti dei record rimossi. Regressione prima rossa, poi verde sul vero modulo trasposto, con DB simulato e ricaricamento di Stato; coperti anche annullo fallito, versione più recente dalla sincronizzazione e rimozione locale.
- `07-cattura.ts`: il marcatore dell'esito conserva il risultato necessario al consolidamento, il dispositivo e la scheda nella stessa transazione del checkpoint. Il recupero cerca i lavori senza `qfine`, usa il blocco Web Locks del quiz e rilegge il DB dopo averlo acquisito, così una seconda finestra vede il lavoro già concluso. Un esito annullato o un account cambiato impedisce il seguito asincrono tardivo.
- `07-finequizui.ts`: restituisce la conferma della transazione; il recupero applica i dati senza creare riquadri o toast su un altro quiz. `09-main.ts` richiama il recupero dopo il caricamento delle schede e al ritorno nell'app. Nessuna richiesta AI aggiunta.
- `test/quizsessione.mjs`: 7/7. `test/quizsessione.py`: aggiunte prove Chromium su download del motore interrotto, reload prima del consolidamento, guasto della transazione di consolidamento, seconda riapertura senza duplicati e annullo durante il download. Il caso del download prima del fix va in timeout sul marcatore mancante; dopo il fix passa con CSP normale. Conservate tutte le prove precedenti.
- Guardia statica della suite Logica aggiornata per riconoscere il controllo `ancoraValido()` prima di `FineQuizUI.dopo`; mantenuta la verifica del caricamento del motore e aggiunto il divieto esplicito di caricare la creazione in Cattura. Nessuna soglia abbassata.

Verifiche già concluse: TypeScript, Logica 130/130, Contratto 61/61, FineQuiz 36/36, Concetti 39/39, `git diff --check` e Chromium `quizsessione` verdi. Prova `playwright-cli` su `test/servi.py` con CSP normale a 360 e 1280 px: annullo dopo guasto del risultato, riprova da nota rapida, reload senza progresso ripristinato, recupero del consolidamento e secondo reload senza duplicati; nessun errore di pagina o overflow. Screenshot in `../scratchpad/quiz-p1-mobile.png` e `quiz-p1-desktop.png`, script `quiz-p1-verifica.js`. Simulati soltanto guasti del DB e indisponibilità del chunk locale; nessun provider o account reale utilizzato.

Misura gzip livello 9 della build corretta: app.js 310.964 B (margine 2.380 B sul tetto), motore-studio.js 27.846 B, strumenti-quiz.js 92.479 B, quiz-sessione.js 2.942 B. Il runtime Python precedente è stato individuato in `scratchpad/verifica-quiz.sh` (`AppData/Local/Python/pythoncore-3.15-64/python.exe`); richiede esecuzione elevata nel sandbox. Verifiche complete eseguite con lo stesso script e Git Bash; la prima corsa è conservata in `test/artifacts/suite-quiz-p1.log` e la corsa definitiva nel log sotto.

Controllo aggiuntivo con `playwright-cli` (`../scratchpad/quiz-p1-finestre.js`): due finestre dello stesso profilo con lo stesso lavoro pendente, una delle quali con Stato precedente al consolidamento dell'altra; acquisizione concorrente del blocco, poi ripetizione da entrambe. Esito: una sola risposta consolidata, nessun doppio aggiornamento.

Prima corsa completa delle correzioni: **69 passati, 1 fallito, 1 saltato E2**. Fallisce soltanto `aspetto` con timeout di click; prova isolata iniziale fallita con `bounding_box()` nullo, due corse diagnostiche e una ripetizione originale verdi. Evidenze in `test/artifacts/aspetto-p1.log`, `aspetto-diagnosi*.log`, `aspetto-traccia.log`, `aspetto-p1-ripetizione.log`. La diagnostica mostra che il primo `.btn` usato dalla prova dell'onda può essere «Aggiorna pacchetti da Drive»: il rilascio sul pulsante ne attiva anche l'azione, estranea alla verifica del pointerdown. `test/aspetto.py` ora rilascia fuori dal pulsante e acquisisce la geometria della pagina soltanto quando è visibile, con una lettura atomica nel browser. Tutte le asserzioni sono conservate, nessun cambiamento all'interfaccia o alle soglie. Prova isolata corretta verde (`aspetto-p1-stabile.log`).

**Corsa canonica definitiva: 70 passati, 0 falliti, 1 saltato previsto** (`spiegazioni`, E2). TypeScript e build completati dallo stesso comando; processo terminato con codice 0. Log: `test/artifacts/suite-quiz-p1-definitiva.log`. Inclusi `aspetto`, `quizsessione`, collaudo di filiera, CSP, isolamento account e prestazioni. Nessun codice applicativo cambiato dopo questa build; le verifiche visuali e con due finestre riguardano lo stesso sorgente.

**Decisione aggiornata: i due P1 sono chiusi; il pacchetto supera la revisione locale ed è pronto per preparare il rilascio.** Nessun commit, bump di versione, push o aggiornamento Drive eseguito. Base ancora `7656d08` / v0.69.0. Tutti i diff preesistenti restano nel workspace, inclusi quelli estranei al pacchetto. Prossimo passo, dopo autorizzazione esplicita alla pubblicazione: selezionare soltanto i file del pacchetto e delle correzioni, assegnare una versione distinta, verificare il candidato, fare fetch prima del push e seguire CI e controllo Chromium del sito. Non includere automaticamente i JSON generati di studio, `AGENTS.md`, `.playwright-cli/` o `test/artifacts/`.

## Preparazione del candidato v0.71.0 — 27/11/2026

Autorizzazione: «Continua» dopo la consegna delle correzioni. Questa fase prepara un candidato locale; il push e le scritture su Drive restano da autorizzare. Il fetch trova `origin/main` a `1c4c436`, v0.70.0, discendente di `7656d08`: cambia soltanto la costante VERSIONE e la relativa asserzione della suite. La prossima versione disponibile è quindi **v0.71.0**. Il checkout di lavoro resta sul ramo `claude/sweet-einstein-3489ux`; nessun reset, stash o checkout dei diff esistenti.

Candidato costruito in `../scratchpad/candidato-v0.71.0` dalla base remota `1c4c436`, copiando esclusivamente questi file del pacchetto:

```text
07-SUITE-TEST-FUNZIONALI-E-REGRESSIONE.mjs
CONSTRAINTS.md
build.mjs
public/sw.js
public/quiz-sessione.css
src/02-db.ts
src/03-modello.ts
src/07-cattura.ts
src/07-quizapp.ts
src/07-quizsessione-tipi.ts
src/08-viste.ts
src/09-main.ts
src/su-richiesta/07-componiquiz.ts
src/su-richiesta/07-finequizui.ts
src/su-richiesta/07-quizsessione.ts
test/aspetto.py
test/prestazioni.py
test/regole.py
test/tutti.sh
test/quizsessione.mjs
test/quizsessione.py
docs/scouting/2026-11-27-quiz-riprendibile.md
```

Esclusi i cinque JSON generati di studio, `AGENTS.md`, `.playwright-cli/`, `test/artifacts/` e i file dello scratchpad. Prima della preparazione salvati nello scratchpad il diff completo iniziale e le impronte dei JSON e di AGENTS; servono a verificare che i dati estranei restino identici. Il candidato usa le dipendenze TypeScript già installate, senza aggiungerne.

**Esito del candidato isolato v0.71.0:** comando canonico, build e Logica 130/130 verdi; suite completa **70 passati, 0 falliti, 1 saltato previsto (E2, fixture spiegazioni assente)**. Log `../scratchpad/suite-candidato-v071.log`. Audit: 0 vulnerabilità di ogni gravità (`audit-candidato-v071-system-ca.json`); il primo tentativo, conservato separatamente, falliva sulla catena dei certificati, risolto con `node --use-system-ca`, senza disattivare TLS o modificare la configurazione npm.

Chromium tramite `playwright-cli` sulla build isolata, servita con `test/servi.py` alla porta 8792: VERSIONE verificata 0.71.0, annullo dopo guasto e riprova senza progresso ripristinato, consolidamento recuperato una sola volta dopo due reload, pannello note a 360/1280 px senza overflow o errori di pagina; due finestre con Stato inizialmente obsoleto consolidano una sola risposta. Script e screenshot `../scratchpad/quiz-v071-*`. Nessun provider o account reale usato. Pesi gzip invariati (app.js 310.964 B; motore 27.846 B; strumenti 92.479 B; sessione 2.942 B), SW senza segnaposti. L'artefatto remoto `origin/gh-pages` riporta 0.70.0.

I 22 file selezionati sono stati verificati tramite impronte durante le prove; dopo i test è aggiornata soltanto questa documentazione. Il commit locale del candidato è destinato al ramo separato `codex/release-v0.71.0`, con genitore `1c4c436`, usando un indice Git alternativo: indice, ramo e diff del checkout originale restano preservati. Identificativo e manifest di consegna nello scratchpad (`candidato-v071-consegna.json`). Il push e l'aggiornamento Drive non sono eseguiti. Prossimo passo: approvare il commit candidato per il push su main, ripetere il fetch prima di pubblicare, poi controllare CI e sito in Chromium.
