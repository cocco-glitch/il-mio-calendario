# Manutenzione — guida per chi modifica l'app (anche un futuro Claude)

## In breve
- PWA personale, **zero dipendenze**: TypeScript puro compilato con `tsc`, niente npm install.
- Repo `cocco-glitch/il-mio-calendario`: codice su `main`, sito pubblicato su `gh-pages` (GitHub Pages).
- Sito: https://cocco-glitch.github.io/il-mio-calendario/
- Dati: IndexedDB sul dispositivo + `dati.json` nella cartella Drive `Calendario personale/dati/` (fonte di verità).

## Origine condivisa (R6, U-125)
Il sito sta su `https://cocco-glitch.github.io`, un'origine **condivisa con ogni altro repository Pages dello stesso account** (`cocco-glitch.github.io/<altro>/`). Il browser separa i dati per origine, non per cartella: una pagina di un altro repository dell'account legge e scrive gli stessi `localStorage` (chiavi AI `imc-ai-keys`, `imc-groq-chiave`, `imc-gemini-chiave`; email e cartelle Drive `imc-*`), IndexedDB e Cache Storage dell'app, e può chiamare Google con lo stesso `client_id` pubblico.
- **Regola:** sotto `cocco-glitch` non si pubblica su Pages nient'altro che questa app. Niente demo, fork o pagine con HTML o script di terzi.
- **Mitigazioni già attive:** l'app non si apre dentro la cornice di un altro sito (`src/00-cornice.ts`). Il token Google resta in memoria, dentro `Drive`: non sta nello storage e nessuna funzione pubblica lo restituisce (U-042). Le chiavi AI sono in campi password, ma sono comunque leggibili da una pagina della stessa origine.
- **Soluzione vera:** un dominio proprio (Pages con dominio personalizzato) o un account GitHub usato solo per l'app. Il dominio va aggiunto alle origini JavaScript autorizzate del client OAuth. Sul dominio nuovo i dati locali ripartono da zero: si recuperano dal Drive con la sync.

## Regole dell'utente (non negoziabili)
1. Niente caricato sul suo Drive e niente cestinato senza il suo **ok esplicito** (vale per chi sviluppa; l'app stessa scrive solo nella sua cartella).
2. L'app **non elimina mai** file dal Drive: al massimo li sposta in `Calendario personale/_cestino app/`.
3. Mai toccare i vecchi file Gemini su Drive. Mai modificare le mini-app quiz HTML.
4. Risposte in italiano, aggiornamenti brevi.

## Come si lavora
```
node build.mjs            # compila (tsc), rigenera i pacchetti studio, crea dist/
python3 test/e2e.py       # calendario, eventi, ricorrenze, promemoria, note, tema
python3 test/sync.py      # sync Drive (finto Drive): merge, lapidi, backup, offline
python3 test/studio.py    # modulo Studio, quiz, PDF, piani, syllabus, tabelle
python3 test/fase4.py     # aggiunta rapida, .ics, specchio Google Calendar, preset
python3 test/versatile.py # corsi propri, errori, timer, statistiche, esami, trascinamento
```
Pubblicare: copiare `dist/` (senza `anteprima.html`) nel ramo `gh-pages` e fare push. GitHub Pages a volte impiega minuti; se resta indietro, l'utente può rilanciare "pages build and deployment" da Actions.
Verifica versione online: in fondo ad Altro compare `v<VERSIONE>` (costante in `src/09-main.ts`: alzarla a ogni rilascio).

## Struttura del codice (`src/`, script globali concatenati in ordine di nome)
| File | Cosa fa |
|---|---|
| 01-util | `h()` per creare il DOM, date "a muro" (`YYYY-MM-DDTHH:mm`), markdown minimale |
| 02-db | IndexedDB → localStorage → memoria |
| 03-modello | tipi, `Stato` (salva/elimina/unisci, notifica), ricorrenze, promemoria |
| 04-componenti | foglio modale, `chiedi()` (al posto di confirm), `avviso()`, campo ricorrenza, icone |
| 05-editor | editor evento / promemoria / nota |
| 06-drive | login GIS, Drive API, sync, backup, allegati, selettore file interno `scegliFileDrive()` |
| 06-gcal | specchio su Google Calendar, import/export .ics |
| 06-notifiche | notifiche via ntfy: `calcola()` (prossime 72 h), `allinea()` (invia solo le nuove/cambiate, registro `notifica`), sostituzione silenziosa con lo stesso `sequence_id` quando un evento cambia/sparisce |
| 07-memoria | ripassi FSRS-5 per SOTTO-STEP: `passo()` (formule pubbliche, parametri predefiniti), `registra()` chiamata da `Studio.segna`, `inizializza()`, `delGiorno()` con tetto minuti, `schedaDaProporre()` a rotazione; record `memoria` id `mem-sub-<k>` |
| 07-cattura | lettura del risultato dei quiz: `inietta()` aggiunge alla copia scaricata un osservatore (MutationObserver) che legge `.score .big`, `.score .pct`, `.lvrow`, `.weak`, `.stat` e manda `postMessage`; `salva()` con Annulla. Se il motore dei quiz cambia questi selettori, aggiornare la stringa SPIA (il file su Drive non si tocca mai) |
| 07-ripianifica | step in ritardo del piano principale → giorni utili (esclusi SIM/VERIFICA/CHIUSURA/SPRINT/RIPOSO; Riserva max 2, altri max 3) con `Studio.sposta` |
| 07-simulazioni | cartella trovata con `Drive.cercaCartelle` (salvata in `imp().cartellaSimulazioni`), timer con Wake Lock, risultato via `Cattura.osserva(…, callback)`, record `simulazione` |
| 07-progressi | `puntiDeboli()` somma `Progresso.deboli` per materia e `Simulazione.deboli` (19/12: tolta «Sotto-step più deboli»; il ricordo per materia è `Ripassi.ricordoMateria`, in app.js) |
| 07-chiusura | riquadro serale (dalle 19), foglio di chiusura, record `giorno` (`g-YYYY-MM-DD`), `sezioneSonno()` in Statistiche (dalle 3 giornate) |
| 07-freddo | prova a freddo: `apriQuiz(…, cb)` con callback (il risultato non passa da `Studio.segna`), record `pretest` (`pre-<k>`), confronto nell'avviso di `Cattura.salva` |
| 07-spiegazioni | v0.21: «✨ Spiegazione AI» nei quiz aperti dall'app: `Spiega.inietta()` aggiunge alla copia del quiz uno script (funzione `spiaAI`, autonoma) che, sotto `#why`, mostra breve/media/dettagliata e manda `spiega-chiedi` (domanda, opzioni, corretta, scelta, citazioni di `#expl`, passi) al genitore; il genitore chiama Groq (`openai/gpt-oss-120b`, riserva `llama-3.3-70b-versatile`), chiave SOLO in localStorage `imc-groq-chiave` (mai nei record), risultato nel record `spiegazione` id `sp-<hash domanda+corretta>-<livello>` (si sincronizza su Drive: ok dell'utente del 12/11/2026). Altro → Spiegazioni AI. Test: `test/spiegazioni.py` |
| 07-studiaora | `StudiaOra.componi(minuti)` (ordine: ripassi ≤40%, freddo/prioritarie del giorno, errori, pause, richiamo), stato in localStorage `imc-studia-ora`, `Timer.avvia({durata})` |
| 07-domande | `Domande.registra(scheda, titolo, risultato)` da `Cattura.salva` e dalle simulazioni (con annulla); giuste contate solo se il quiz mostra «Da rivedere» o fa 100%; `sezioneDomande()` in Errori |
| 07-extra | corsi creati dall'utente, registro errori, timer, statistiche, esami |
| 07-genesercizi | v0.24 Quiz Studio Q3: `Generatori.MODELLI` = esercizi numerici a regole (dati casuali, formula, distrattori da errori tipici con chiave `dk` e perché, passi). `genera()` scarta opzioni doppie o entro il 3%, completa con fattori ×10/÷2 (o ±1 per i conteggi). Pulsante «🎲 Esercizi nuovi» nella scheda se il microstep ha modelli; quiz nativo con `gen` (non tocca il progresso della scheda; statistiche `sq-g-<modello>` con le scelte per tipo d'errore). Test: `test/generatori.py` (`-v` stampa un esempio per modello) |
| 07-regole | v0.25 Quiz Studio Q4: `Regole.get()` = regole JSON (predefinite in `PREDEFINITE`, modificate nel record `regole` id `regole-quiz`). Categorie d'errore → chiavi `dk` dei distrattori generati (ogni dk dei modelli DEVE avere una categoria: lo verifica `test/regole.py`). Avviso nel quiz dalla N-esima volta (`avvisoRisposta`), quota di esercizi dai modelli più sbagliati (`scegliModelli`, usata da `Generatori.serie`), ordine `deboli-prima` (`ordina`), «I tuoi errori tipici» in Studio → Errori, «Regole dei quiz» in Altro (menu + JSON avanzato + Copia per Claude). |
| 07-aigen | v0.27 Quiz Studio Q5: `AIGen.genera` chiede a Groq (`Spiega.chat`, JSON) 5 domande a risposta multipla basate SOLO sulle citazioni `cit` della scheda; `controlla` (formato, 5 opzioni diverse, 4 `ew`, correzione ≥2 righe, doppioni con similarità ≥0.6); `esame` le risolve alla cieca con opzioni mescolate (scarta ambigue o sbagliate). Le superstiti sono record `propq` (id `pq-…`, sincronizzati) nella coda `AIGen.coda()`: Approva → record `modq` nuova (qid `q-ai-…`), Modifica → Editor, Scarta → eliminato. Pulsante «🤖 Domande AI» nella scheda; riquadro in Studio → Errori con «Genera per il punto più debole» (`piuDebole`: rapporto errori da `statq`, poi punteggio). Test: `test/aigen.py` (Groq simulato). |
| 07-quizapp | v0.22 Quiz Studio Q0+Q1: `Banca` legge `studio/banca/banca-step-N.json` (generata da `quiz/build/banca.js` dai sorgenti delle schede: formato `{schede, immagini, domande[]}`, opzione corretta sempre in `o[0]`, id domanda `q-<hash scheda+testo>`); le schede assenti (Step 1, 2.1) le estrae al volo dal quiz HTML in un iframe isolato (`estraiDaHtml`, copia in localStorage `imc-banca-<sk>`). `QuizApp.apri()` = quiz nativo (pulsante «🧩 Quiz nell'app» nella scheda): suggerimento, fonti, correzione, ✨ AI, risultato via `Cattura.salva`; statistiche per domanda nel record `statq` (`sq-<id>`: n, ok, scelte sbagliate). Test: `test/quizapp.py`. **Q2 (v0.23) editor** (`Editor.apri`): «✏️ Modifica» nel quiz, «➕ Aggiungi una domanda» e «↩︎ Ripristina le domande nascoste» nel risultato; record `modq` (`mq-<id domanda>`: `campi` sovrascritti, `nascosta`, `nuova`, `originale` per il ripristino) applicati da `Banca.applica` sopra la banca, che non cambia mai. Test: `test/editor.py` |
| 07-rapido | aggiunta rapida in italiano (`interpreta()`) |
| 07-studio | pacchetti studio, progressi, piani, syllabus, quiz in iframe, PDF (pdf.js + cache) |
| 07-tabelle | tabelle personalizzate, CSV, Google Sheet |
| 08-viste | schermate (Oggi, Calendario, Promemoria, Note, Cerca, Altro) |
| 09-main | avvio, `disegna()`, `applicaTema()`, avvisi in-app, service worker |

Principi: `disegna()` ricostruisce la schermata a ogni modifica (semplice e sufficiente); `Stato.salva(r, true)` salva senza ridisegnare. Ogni salvataggio programma la sync Drive e lo specchio Calendar.

**Cache (v0.17):** le letture costose (`Stato.tutti`, pacchetti, indici di sotto-step e schede, pagine, icone, formati di data) sono memorizzate e si invalidano da sole con `Stato.ver`, che cambia a ogni `salva`/`unisci`. Non modificare `rec` senza passare da `Stato.salva`/`unisci`, altrimenti le cache restano vecchie. Le lapidi del registro notifiche si rimuovono dopo 7 giorni (`Stato.pulisci`).

## Codice su richiesta (chunk)
`src/su-richiesta/*.ts` non entra in `app.js`: `build.mjs` lo unisce in file a parte di `dist/`, che l'app scarica al primo uso con `caricaChunk('<file>', () => typeof Modulo !== 'undefined')` (stessi controlli di tipo di `app.js`; i commenti non pesano: `removeComments`).
**Registrare un chunk (U-135):** 1) una voce in `chunks.json` (file → moduli in ordine, nota); 2) un tetto in `TETTI` di `test/prestazioni.py` (la prova lo pretende per ogni chunk); 3) `caricaChunk` nel punto d'uso; 4) `node scripts/mappa-chunk.mjs` per questa tabella. Cache offline del worker e `anteprima.html` seguono da soli.
<!-- mappa-chunk: generata da chunks.json con `node scripts/mappa-chunk.mjs`; la suite la controlla -->
| File in `dist/` | Moduli (`src/su-richiesta/07-…`) | Nota |
|---|---|---|
| `motore-studio.js` | abbina, citafonte, componiquiz, concetti, copertura, finequiz, finequizui, indicepagine, motorestudio, paccoquiz, padronanzaui, quizesporta, sessionestudio, studiaoraui, verificaconcetti | percorso di studio (Studia ora, fine quiz, concetti, padronanza, IndicePagine, Copertura); strumenti-quiz.js lo richiede caricato prima |
| `artefatto.js` | artefatto | 14/12 fusione F1: solo nella build per claude.ai (build-artefatto.mjs), caricato da 09-main se IN_ARTEFATTO: download dal visore; poi Claude e db (F2–F3) |
| `simula-piano.js` | simulapiano | 26/12: simulazione di un piano AI con le sue domande e revisione degli errori; chiamato da ComponiQuiz (motore-studio.js) al primo uso |
| `aiuti.js` | aiuti | redesign blocco 5: aiuti contestuali, caricati dopo il disegno di Oggi e Studio |
| `domande-ai.js` | aigendomande | 23/12 (spazio in app.js): domande nuove dall'AI, esame alla cieca e coda da approvare, al primo uso |
| `quiz-creato.js` | quizcreato | 23/12 (spazio in app.js): la scheda di un quiz creato in app, al primo uso |
| `quiz-scrivi.js` | promptgemini, quizscrivi | 23/12 (spazio in app.js): «Scrivi o importa domande», senza AI, al primo uso |
| `wind-aspetto.js` | windaspetto | 23/12: aspetto di Wind scelto dallo studente (stile, colori, accessori); solo se ne ha scelto uno o apre «Il tuo Wind» |
| `suoni.js` | suoni | D2 (03/12): suoni di pannelli, quiz e traguardi, al primo suono |
| `lezioni-audio.js` | audio | 27/11: lezione audio, caricata al primo uso (lezioneAudio) |
| `audio-drive.js` | audiodrive | 25/12 3.3.i (soglie di D): la copia delle registrazioni su Drive, con id chiesto prima e impronta; uscita da proteggi.js, caricata solo se c'è qualcosa da mandare, tetto 2 KB |
| `registrazioni.js` | registrazioni | 25/12 3.3.i (schizzo ok utente via B): «Registrazioni salvate (N)» di «Lezione audio»: trascrivi, scarica o butta una per una; al primo tocco, tetto 2 KB |
| `audio-dividi.js` | audiodividi | 24/12: divide un audio lungo senza decodificarlo; uscito da lezioni-audio.js, solo oltre 24 MB o per riascoltare i punti dubbi |
| `quiz-sessione.js` | quizsessione, risultatoquiz, unita, giudizioquiz |  |
| `quiz-configura.js` | configuraquiz |  |
| `pagina-libro.js` | paginalibro | 16/12 R5: l'unica sorgente delle immagini di pagina dei libri (pagina dal PDF locale o dal pezzo in Claude, JPEG, righe, fascia della figura, ritaglio), per la lezione e la foto nei quiz |
| `figure-libro.js` | figurelibro | 17/12 (153): figure della pagina ritagliate una per una (operator list di pdf.js e didascalia per riga), posto nella lezione, visore con zoom, figure per Claude; usa pagina-libro.js |
| `quiz-foto.js` | quizfoto | 16/12 R5: foto della pagina citata dopo la risposta (scheda docs/scouting/2026-12-16-foto-nei-quiz.md), al primo uso |
| `importa-quiz.js` | importadrive-parti, importaquiz | 23/12 R3 (app.js più leggera): lettura dei pacchetti quiz e «Quiz già pronti»; con strumenti-quiz.js arriva sempre |
| `quiz-estrai.js` | quizestrai | 16/12 R5 (spazio in app.js): estrazione delle domande da un quiz HTML della banca, al primo download di una scheda |
| `quiz-calcolatrice.js` | calcolatrice | v0.72: calcolatrice a tasti del quiz; 24/12: tutto il pannello «Calcolo» (spazio in quiz-sessione.js), preso all'apertura del quiz |
| `quiz-pilota.js` | quizpilota | D3 (03/12): pilota del quiz; sempre attivo dal 19/12 |
| `oggi-pilota.js` | oggipilota | D4 (03/12): pilota di Oggi; sempre attivo dal 19/12 |
| `carte-pilota.js` | cartepilota, esportamazzo | 22/12: anche l'esportazione di un mazzo (da backup.js, pieno). D5.1 (03/12): pilota delle Flashcard, caricato da oggi-pilota al primo ripasso |
| `cal-pilota.js` | calpilota | D5.2 (03/12): pilota di Piani e Calendario, caricato da oggi-pilota |
| `appunti-pilota.js` | appuntipilota, appuntoaperto | 22/12: ospita AppuntoAperto (l'appunto aperto che cambia altrove), caricato da apriAppunto. D5.4 (03/12): pilota degli Appunti, caricato da oggi-pilota all'apertura di un appunto |
| `taratura.js` | taratura | M4 (23/12): taratura del ricordo sulle flashcard, caricata da Studio › Flashcard |
| `prog-pilota.js` | progpilota | D5.6 (03/12): pilota di Statistiche, caricato da oggi-pilota |
| `set-pilota.js` | setpilota | D5.7 (03/12): pilota delle Impostazioni, caricato da oggi-pilota |
| `carte-ripasso.js` | ripassocarte | 28/11: ripasso su misura delle flashcard (A129–A133, A140), al primo uso |
| `fonti-studio.js` | mappapagine, fontistudio, fontistudioui |  |
| `fonti-drive.js` | fontistudiodrive, ponte, doppioni, riparapdf | 22/12: anche Doppioni (un solo dati.json, C-3), alla prima sync di ogni apertura. 15/12 ponte parte 1: anche Ponte (dati della PWA in ponte/dati.pN.json, letti dall'artefatto), dopo FontiStudioDrive di cui usa il divisore |
| `drive-pwa.js` | drivepwa | 15/12 allineamento del ponte (I1–I2): scheda Google Drive della PWA collegata (account, riga «Dati per Claude», Sincronizza ora, Esci), uscita da app.js; all'apertura di Altro › I miei dati |
| `fonti-indice.js` | fontiindiceui, altrui, copievere | 23/12 (S1): ospita Altrui (la parte rara di Privacy: scollegare un dispositivo, dati di altri account), prima in lettore-file.js |
| `mappa-libro.js` | mappalibro | U-052 I3 (11/12): l'unica regola della mappa delle pagine, caricata con fonti-studio.js (caricaFontiStudio): fuori da lì per il suo tetto |
| `piano-mappa.js` | mappapiano |  |
| `mano-disegno.js` | manopf, manodisegno | 23/12: disegno della scrittura a mano (tratti, foglio, immagine della pagina) e penna perfect-freehand fuori da app.js; al primo uso di una pagina a mano (miniature degli Appunti, Cornell, copia su Drive) e insieme a mano-editor.js |
| `mano-editor.js` | manoeditor | 09/12 intervento G: editor a penna fuori da app.js (il disegno è in mano-disegno.js, i dati in app.js) |
| `piano-programma.js` | datapiano, programmapiano | M3/157: programma d'esame e pagina dove finisce la sezione, caricato da Crea piano |
| `giornata.js` | giornata | 16/12 notte («Prepara la giornata», docs/scouting/2026-12-16-genera-giornata.md): scelta di giornate e argomenti del piano AI; apre il caricatore della coda (strumenti-quiz.js, caricato prima) |
| `editor-scheda.js` | editorscheda | 16/12 (R4, peso di app.js): editor della scheda di un corso proprio, al primo tocco |
| `piano-adatta.js` | adattapiano |  |
| `scegli-argomenti.js` | sceltaargomenti, sceltaargomentiui | 31/12 (N93, chiesto dall'utente): scelta a mano degli argomenti da «Ricalcola»; conti di C, vista di E |
| `ricalcola.js` | ricalcola | 23/12 (ok utente, 8 KB): anteprima di «Ricalcola» con più piani insieme; caricato da AdattaPiano.modifica |
| `motore-piano.js` | motorepiano | 24/12 (ok utente, 14 KB): calcolo dei piani uscito da 07-pianificatore.ts; si carica prima di piano-crea, piano-adatta e piano-mappa (lo fa caricaChunk) |
| `piano-crea.js` | contiricalcolo, pianocrea, verificaprogramma | 08/12 (peso di app.js): wizard «✨ Crea Piano Intelligente», al primo tocco |
| `piano-schede.js` | generapiano, pianoschede | I4 (23/12): «Crea piano» dalle schede dei corsi, al posto di generatore-ui.js (5 passaggi); 25/12: anche il calcolo del piano, uscito da app.js |
| `ai-claude.js` | aiclaude | notte 13→14/12: fornitore Claude con la chiave dell'utente (Messages API, spesa, riquadro della chiave), al primo uso |
| `lezione.js` | lezione | 15/12 «A lezione con Wind» L0: record lezione (una per fonte e pagine), modello per compito (D4), chiamata al gateway; al primo «Lezione con Wind» |
| `testo-wind.js` | brani, domandelezione, testowind | prompt e controlli della spiegazione di Wind; 23/12: anche le domande della lezione (uscite da lezione.js) |
| `correggi.js` | correggi | 23/12 (M1): «C'è un errore?» nella lezione, controllo sul libro e correzione di flashcard; anche il prompt della rispiegazione (uscito da lezione.js) |
| `chiedi-lezione.js` | chiedilezione, mosselezione | 23/12 (utente): «Chiedi a Wind» durante la lezione; controlli della risposta e barra in cima alla lezione (campo, riquadro); movimenti della figura; caricato con lezione.js |
| `ripresi.js` | ripresi | 23/12 (utente): «Ripresi dai tuoi errori» a fine lezione; caricato da lezione.js all'ultima schermata |
| `tour.js` | tour | Dimostrazione al primo accesso e dai suggerimenti |
| `voci-locali.js` | vocilocali | Scelta, prova e riproduzione delle cinque voci offline di Ascolta |
| `esito.js` | esito | 22/12: com'è andato l'esame (questionario, voto in 30 o 10) e fotografia delle previsioni per argomento prima dell'inizio; da Oggi, Progressi e menu dell'esame passato |
| `rimbalzo.js` | rimbalzo | Lancio di Wind e animazioni di impatto |
| `posto.js` | posto | 22/12: il posto di Wind nella lezione e nel quiz, mai sopra un comando (prima in lezione.js, solo per la lezione); caricato da vento.js |
| `figura-voce.js` | figuravoce | 23/12: la figura nominata si apre da sé mentre Wind ne parla; caricato da lezione-voce.js solo con la voce accesa |
| `leggio.js` | leggio | 22/12: Wind al leggio mentre legge la lezione (disegno a pezzi, 7 gesti, bocca, passaggio da e verso il volo); caricato da lezione-voce.js solo con la voce accesa |
| `vento.js` | vento | Gesti e movimento di Wind, solo con la mascotte attiva |
| `mascotte.js` | mascotte | 14/12 notte: prototipo della mascotte assistente, dietro interruttore (Altro › Studio e AI › Claude) |
| `assistente.js` | assistenteai | 06/12 (peso di app.js): assistente AI della home, al primo invio dal campo di Oggi |
| `proteggi.js` | proteggi | intervento D (15/12): ciò che è solo sul dispositivo, cambio di account protetto, uscita, audio su Drive; caricato da Privacy (uscita, cambio account), dalla sync e da Spazio |
| `prepara-tutti.js` | preparatutti | 24/12 (N36, voce chiesta dall'utente): coda «Prepara tutti per Claude» della Biblioteca, un libro alla volta, con ripresa; al primo riquadro della cartella, dai libri selezionati e all'avvio se è rimasta una coda |
| `copia-pdf.js` | copiapdf | 14/12 intervento A: copia su Drive («Biblioteca app») dei PDF scelti dal dispositivo, alla sync e prima di «Esci e cancella» |
| `spazio.js` | spazio | 14/12 intervento C: spazio del dispositivo, protezione e PDF solo qui, in Dati e backup |
| `unione.js` | riepilogo | 15/12 allineamento del ponte (I3): i 4 numeri di ogni unione (nuovi, aggiornati, già presenti, saltati), contati prima di Stato.unisci; da Importa backup, dal ponte e dal pacchetto della parte 3 |
| `uso.js` | uso | 16/12 R6a: registro d'uso degli strumenti (lezione, lettore, mappe, penna, ascolto), lettore unico Uso.leggi per R6 e foglio «Problemi tecnici» (uscito da backup.js); caricato dai ganci degli strumenti e da Problemi tecnici |
| `backup.js` | backup | 06/12 (U-007): esportazione con immagini e importazione con scelta, al primo tocco |
| `ics.js` | ics | 08/12 (U-013, peso di app.js): import ed export .ics, al primo uso |
| `ics-piano.js` | icspiano | 15/12 fusione F5c: blocchi del piano in .ics, pausa dai social e guida a Comandi, dal tasto «Esporta .ics» dopo ics.js |
| `progressi.js` | progressi | 09/12 (peso di app.js): «Punti deboli» di Statistiche, all'apertura della vista |
| `lettore-file.js` | impronta, lettorefile, aggiungipdf | 156 (17/12): lettore unico del testo dei file (PDF, foto con OCR, testo, Word .docx) per il programma del wizard e gli allegati degli Appunti |
| `ocr-pdf.js` | ocrpdf | 03/12 tappa 2: lettore dei PDF della Biblioteca |
| `biblioteca.js` | biblioteca |  |
| `indice-libro.js` | indicelibro | 04/12: indice ad argomenti (Biblioteca, Strumenti quiz) |
| `indice-segnalibri.js` | indicesegnalibri | 157 (18/12, utente «approvo»): indice di riserva dai segnalibri del PDF, solo quando le pagine d'indice non danno argomenti |
| `diagnosi-indice.js` | diagnosiindice | 04/12: «Ripara errori» dell'indice, al primo uso |
| `cartelle.js` | cartelle, letturapdf | 24/12 N53: anche il registro del PDF in lettura (LetturaPdf). 23/12 (bozza provata dall'utente): cartelle della Biblioteca, dove sta ogni materiale; caricato con biblioteca-ui.js |
| `trascina.js` | trascina | 23/12 (gesto provato dall'utente sull'iPad): tieni premuto e trascina nelle cartelle della Biblioteca; caricato dopo la pagina, non al tocco (iOS) |
| `cartelle-viste.js` | cartelleviste | 23/12 (bozza provata dall'utente): riquadri delle cartelle, percorso e «Sposta in…»; caricato con la pagina della Biblioteca |
| `biblioteca-ui.js` | bibliotecaui |  |
| `biblioteca-pagina.js` | bibliotecapagina |  |
| `libro-piano.js` | libropiano | 25/12 casi 3 e 7 (D, via B): «Libro e pagine» di un piano già creato; al primo tocco, tetto 3 KB |
| `legami.js` | legami | 24/12 N53 pezzo 1 (utente via B): a quali argomenti dei piani serve una fonte della Biblioteca, scheda «Nelle lezioni di Wind» e riepilogo dopo un'aggiunta; caricato con la pagina della Biblioteca, tetto 3 KB |
| `rami.js` | rami1pezzi, rami | 26/12 N59 (sì dell'utente via B): il layout a rami, la parte comune (barra, percorso, disegno, stili); caricato all'avvio solo se acceso su questo dispositivo (imc-rami) |
| `rami-voci.js` | rami2voci, rami3giorno | 26/12 N59.10, N59.4: le voci del piano nel layout a rami (nome, blocco, argomento coi materiali) e la vista di un giorno (striscia degli anelli, mappa, strumenti sul posto), in comune fra Home e Studio; lo chiede rami.js prima dell'area |
| `studio-rami.js` | rami5studio | 26/12 N59.4: Studio nel layout a rami (piano, materie, ripassa, materiali, crea); lo chiede rami.js al primo ingresso in Studio |
| `calendario-rami.js` | rami6calendario | 26/12 N59: il Calendario nel layout a rami (mese a cerchi, giorno, settimana, Da fare); lo chiede rami.js al primo ingresso in Calendario |
| `wind-rami.js` | rami8chat, rami9wind | 26/12 N59: Wind nel layout a rami: le ultime 30 chat, solo su questo dispositivo (archivio imc-chat), e le schermate; lo chiede rami.js al primo ingresso in Wind, tetto 6,5 KB |
| `impostazioni-rami.js` | rami9zimpostazioni | 26/12 N59: le Impostazioni nel layout a rami: tema in cima, cinque rami, un livello per volta; sposta le righe vive di vistaAltro(), non rifà i comandi; lo chiede rami.js al primo ingresso, tetto 9 KB |
| `biblioteca-rami.js` | rami7biblioteca | 26/12 N59: la Biblioteca nel layout a rami (cartelle, lista, libro aperto sul posto); solo disegno, le azioni restano in biblioteca-pagina.js; lo chiede biblioteca.js a layout nuovo acceso, tetto 7,25 KB |
| `finequiz-rami.js` | rami10fine | 27/12 N59 (sì dell'utente): la fine del quiz nel layout a rami (risultato, quattro rami, un livello per volta); sposta i pulsanti di oggi, non li rifà; lo chiede quiz-pilota.js a layout nuovo acceso |
| `crea-rami.js` | rami11crea | 31/12 N75.1 e N74 (schizzo approvato dall'utente): «Crea» del layout a rami: Quiz e Flashcard in alto, la giornata, un argomento del piano, «Altri modi»; lo chiedono crea.js e quiz-piano.js a layout nuovo acceso, tetto 6,25 KB |
| `argomento-rami.js` | ramiargomento | 31/12 N92 (schizzo approvato dall'utente): la schermata di un argomento nel layout a rami, una scala da L1 a L4 coi suoi strumenti; la chiede rami-voci.js al primo argomento aperto |
| `coda-rami.js` | rami12coda | 01/01 N122 (schizzo approvato dall'utente): la coda dei quiz nel layout a rami: tutti gli argomenti per piano, menu per ognuno, due comandi generali; solo disegno, le regole restano nel motore; lo chiede la coda a layout nuovo acceso, dopo crea-rami.js (stesso filo e stesse righe) |
| `testi-rami.js` | rami9testi | 27/12 N59 (B): le parole del layout a rami: la tabella delle strade «Altro › …», il nome dell'intensità, i suggerimenti delle schermate nuove; lo chiede rami.js dopo il primo disegno, se manca restano i testi di oggi |
| `home-nuova.js` | rami4home | 26/12 N59: la Home del layout a rami; la chiede rami.js |
| `studio-nuovo.js` | materiali, studionuovo | 22/12 «Studio unico» (utente via B, «si a entrambe»): lettura unica dei materiali e viste nuove di Studio, dietro l'interruttore; caricato alla prima apertura; tetto 10 KB |
| `biblioteca-viste.js` | bibliotecaviste | 21/12 L-C (utente via B): viste «Lezioni» e «Nel cestino» della Biblioteca, il Cestino uscito da biblioteca-pagina.js; caricato alla scelta della vista |
| `biblioteca-appunti.js` | bibliotecaappunti, importaappunti | 22/12: anche l'import degli appunti da Drive (da app.js, pieno). U-052 (11/12): il 📎 di Appunti e Crea quiz (pagine di un libro), fuori da biblioteca.js per il suo tetto |
| `lettore.js` | lettore, quizpagine |  |
| `pdf-pezzi.js` | pdfpezzi | 16/12 PDF installabile in Claude: la PWA divide il file in blocchi di byte ≤ 9 MB su Drive più uno scheletro dell'apertura (niente pdf-lib); l'artefatto lo apre a intervalli con pdf.js, 0 click |
| `crea.js` | crea | 04/12 motore unico: scrittura e revisione dei quiz, al primo «Genera» |
| `profilo-studio.js` | profilostudio | D19 (06/12): profilo di studio a schede, al primo piano o a «Modifica» |
| `quiz-piano.js` | quizpiano |  |
| `quiz-cervello.js` | filtroquiz, cervelloquiz | 09/12: anche il filtro locale delle domande (FiltroQuiz), prima in app.js |
| `quiz-cantiere.js` | cantierequiz | 12/12: variante L, L1–L5 (domande fatte in locale, 0 token), solo con la variante L |
| `mappe.js` | mappe, qualitafontestudio | 25/12: ospita QualitaFonteStudio (quiz e N53 insieme riempivano motore-studio.js, e studio-verifica.js è pieno): la chiede chi la usa, con conMappe; 14/12 mappe concettuali: modello, disegno, miniature della lista, mappa dentro un appunto (Lettura, Sposta), Riporta; alla lista con mappe o al primo «Nuova mappa» |
| `mappe-editor.js` | mappeeditor | 14/12 mappe concettuali: l'editor a tutto schermo (rettangoli, zoom, annulla), dopo mappe.js, solo quando si apre una mappa |
| `mappe-revisione.js` | mapperevisione | 14/12 mappe blocco 4: revisione della mascotte (giudizi dell'AI sui brani del libro, voto in trentesimi calcolato in locale, note da accettare o scartare), al primo «Revisione» |
| `mappe-mano.js` | mappemano | 14/12 mappe sul foglio a mano: fascia riservata, scrittura che scende a blocco, Sposta; dopo mappe.js e mano-editor.js, solo se il foglio ha una mappa o se ne collega una |
| `mappa-concetti.js` | mappaconcetti | 10/12 NB-2: mappa del libro da completare (0 token), dalla Panoramica del libro |
| `voce-studio.js` | voce | 10/12 NB-3: «🔊 Ascolta», voce del sistema per quiz e flashcard (0 token), caricata solo se accesa |
| `lezione-voce.js` | lezionevoce | 16/12 R3: «Ascolta la lezione» (voce di Claude nell'artefatto o del sistema, Sentila, pausa e velocità) + ritaglio delle figure uscito da lezione.js; caricato con la lezione |
| `quiz-problemi.js` | problemi | 23/12 (M3): problemi con calcolo, scritti in Crea › Quiz e corretti nel quiz; caricato solo se il quiz ne ha o ne chiede |
| `quiz-collega.js` | cervellocollega | 22/12: domande di «Collegamento» scritte dall'AI in Crea › Quiz, caricato solo se il quiz ne chiede |
| `quiz-fatti.js` | cervellofatti | 10/12: variante B «fatti ancorati» del motore quiz (A/B), caricata solo se accesa |
| `studio-verifica.js` | importacarte, numeri, pedici, editordomanda, rubrica | 24/12 (spazio in app.js): editor di una domanda; fonti e controllo delle domande in Studio; 23/12 (S2): ospita CondividiMazzo (un mazzo a un compagno, in un file); 24/12: e ImportaCarte (importare flashcard, menu di un mazzo) e Numeri (numeri di una spiegazione contro le pagine; usciti da app.js, li carica la lezione prima di chiamare Wind) |
| `pronuncia.js` | pronuncia | 22/12: come si dicono formule, unità e simboli (Pronuncia); caricato solo a voce accesa |
| `sessione-studio.js` | sessionestudioui |  |
| `quiz-perche.js` | quizperche | 14/12 fusione F4: «In una frase: perché è giusta?» dopo ~1 risposta giusta su 5 (auto-spiegazione); 24/12: pannello «Note rapide» (spazio in quiz-sessione.js) |
| `rituali.js` | rituali | 15/12 fusione F5a: rituali della giornata (mattino, chiusura serale spostata da app.js, richiamo serale, serie, concentrazione) |
| `richiamo.js` | richiamo | 14/12 fusione F4: foglio del richiamo finale (uscito da sessione-studio.js) con la domanda d'esame che diventa flashcard |
| `preparazione.js` | preparazione |  |
| `archivio-quiz.js` | archivioquizcerca, archivioquizscrivi | U-030 (10/12): Cerca › Domande su tutti gli archivi (facciata ArchivioQuiz in app.js), al primo «Cerca»; D5 (a) (13/12): scrittura per record e migrazione delle domande dei quiz creati in app, all'apertura di un quiz o prima di generarne |
| `strumenti-quiz.js` | gli altri 17: centro, centroui, codaquiz, codaquizqualita, codaquizrunner, codaquizui, condividimazzo, contratto, diagnosiquiz, dossier, masterprompt, pianificazionequiz, profiliai, quoteui, strumentiquiz, studioverificaui, validatore | si forma da solo con i moduli non assegnati |
| (non pubblicati) | conservati | controllati da tsc, fuori da dist/ |
<!-- /mappa-chunk -->

## Dati e sincronizzazione
- Tutto è un **record** `{ id, type, updatedAt, deleted? }`. Tipi: `evento`, `task`, `nota`, `categoria`, `impostazioni`, `preset`, `pacchetto`, `progresso`, `spostamento`, `tabella`, `materia`, `sessione`, `esame`, `notifica` (registro ntfy), `memoria` (ripassi), `simulazione`, `giorno` (chiusura serale), `pretest`, `domanda`, `spiegazione`, `statq`, `modq`.
- Eliminare = `deleted: true` (lapide). Unione = per record, vince `updatedAt` più alto.
- Backup giornaliero `backup/dati-YYYY-MM-DD.json`, ultimi 30 (i vecchi in `_cestino app`).
- **«Ricalcola» e il lavoro svolto (23/12, `07-adattapiano.ts`, `07-ricalcola.ts`).** Una voce riconosciuta ha `mat` = ora dell'ultimo lavoro svolto
  (mai l'ora del ricalcolo); «Segna da fare» vince se è più recente. Le parti lette di una lezione stanno in `vista` (ms) e crescono soltanto.
  Limiti accettati: un dispositivo non aggiornato che legge una lezione non segna le parti finché non si aggiorna; orologi sfasati più della
  distanza fra il segno e lo studio; una lezione di prima saltata all'ultima parte, con tutte le parti già scritte, risulta letta; i minuti di
  timer si confrontano col segno a giorni, non a minuti.
  Altri limiti dell'anteprima: due dispositivi senza rete che ricalcolano insiemi diversi di piani possono lasciare voci sovrapposte fino al
  prossimo «Ricalcola» (dopo l'unione lo dice `AdattaPiano.dopoUnione`); lo stesso per un piano tolto dalla pausa; «Annulla» c'è solo per 10 secondi; con l'esame a 5 giorni un argomento sotto il
  60% può avere meno di 2 ripassi.
  **Pause della «Personalizzata» (23/12, scelta dell'utente):** le ore scritte sono di studio, le pause si aggiungono sopra. `pausaDopo` (07-pianificatore.ts)
  rifà il conto dopo ogni blocco: 10′ se il resto del giorno entra nella fascia, se no meno, mai sotto i 5′. Con più piani conta anche i minuti
  dei piani non ancora in calendario (`poi`). `pausa` nel piano = la più corta usata, la dice la frase di `ContiRicalcolo.coda`. Fra due piani diversi
  almeno 5′ (`scosta` in `capacita`). I livelli 1–3 e la pausa ogni 30 minuti non cambiano. «Ne hai N h» = `oreUsabili`; le soglie di fattibilità
  restano su `oreDisponibili`. Limiti: due piani, uno con l'esame alle porte e l'altro che non ci sta, niente ore consigliate; con «Tutti i piani
  attivi» spento la frase sulle ore conta solo il piano aperto; nei livelli 1–3 fra piani diversi la pausa può mancare.
  Misure di D su 91bee8f2: i 5′ fra piani diversi tolgono 1–2 argomenti in 5 combinazioni su 18 con 2–3 piani (quattro con fascia 17–21, una con
  14 ore fra le 8 e le 21); «ne hai N h» sta poco sopra ciò che si riempie (104/102, 158/153) e si allontana con la fascia corta (21/17) e con due
  piani (86/76), al massimo 10 h.
- **Campi del piano (24/12, `ContiRicalcolo.campi`).** Un controllo solo per «Crea piano», schede e «Ricalcola»: ci si ferma prima del conto, si dice
  campo e rimedio, nessun valore cambia da solo. Esame entro 2 giorni: «Crea piano» non crea (`PianiAI.dataNo`), perché non entrerebbe nessuna
  lezione; oltre 2 anni si chiede conferma (`lontana`; un piano di 10 anni pesa 630 KB). Dal gradino 3 «Crea piano» usa la giornata intera del
  profilo, oltre le ore e gli orari scritti: lo dice il testo del gradino.
- **Piano ripreso dalla pausa (24/12, `AdattaPiano.ripreso`).** Torna con gli orari di prima: se si accavalla o supera le ore si avvisa, il ricalcolo lo sceglie l'utente.
- **Alleggerimento per affaticamento (24/12).** Con più piani si ricalcola uno alla volta (`controllaFatica`): insieme ognuno vedeva gli orari vecchi
  dell'altro e le voci si sovrapponevano.
- **Ponte PWA → artefatto (15/12, `src/su-richiesta/07-ponte.ts`, chunk `fonti-drive.js`).** Dopo ogni sync riuscita la PWA scrive `Calendario personale/ponte/dati.p1.json … dati.pN.json` (parti ≤ 9 MB col divisore `FontiStudioDrive.dividi`, la p1 per ultima, `formato: 'imc-ponte-1'`, `serie` uguale in tutte le parti), solo se l'impronta SHA-256 dei record è cambiata e al massimo ogni 10 minuti; «Sincronizza ora» salta l'attesa. L'artefatto la legge col connettore all'apertura e con «Aggiorna dalla PWA» → `Stato.unisci`: gli id sono gli stessi, quindi niente doppioni; serie spaiate = si riprova una volta, poi «riprova tra un minuto». Stato in `localStorage`: `imc-ponte` (PWA) e `imc-ponte-letto` (artefatto). Test: `node test/ponte.mjs`, `test/ponte_dati.py`.
- **Ponte artefatto → PWA (parte 3, 16/12, stesso file).** In Claude, dopo «Aggiorna dalla PWA», ogni 10 min e quando la scheda va in secondo piano, `Ponte.versoPwa` scrive con `create_file` del connettore i record cambiati dopo l'ultima lettura (`updatedAt` > base) in `ponte/claude.<serie>.pN.json` (`formato: 'imc-ponte-claude-1'`, parti ≤ 9 MB, la p1 per ultima). La PWA, a ogni sync (al massimo ogni 2 min), con `Ponte.daClaude` unisce in una volta le serie complete non ancora unite (per id vince l'`updatedAt` più alto), con **un solo avviso** coi 4 numeri del riepilogo, e scrive nella prima parte del ponte la lista `uniti` (18/12). La PWA (scope `drive.file`) non può spostare i file del connettore: li sposta in `_cestino app` l'artefatto con `update_file` (`parentId`), quando legge `uniti` (`Ponte.pulisci`; mai cancellati; senza permesso smette fino alla riapertura). Una serie senza p1 o con parti sbagliate resta dov'è. Servono le capacità `create_file` e `update_file` di Google Drive dichiarate nell'artefatto. Test: `node test/ponte.mjs` C1–C14, `ponte_dati` H.
- **L7, lezioni senza il libro (16/12, `src/su-richiesta/07-lezione.ts`).** Una lezione salvata (anche fatta in Claude e arrivata col ponte) si apre nella PWA anche senza il PDF sul dispositivo; le parti non ancora scritte dicono «questa parte non è ancora scritta: aprila con il libro sul dispositivo o in Claude» invece di chiamare l'AI su un testo vuoto.
- **Numeri e unità di Wind contro il libro (24/12, `src/su-richiesta/07-numeri.ts`).** `Numeri.fedele`, `conversione`, `altraUnita`, `numeri`, `inCifre`, `lettere`, `glosse`: usciti da `07-locale.ts` perché li usa solo la lezione (`app.js` da 303.700 a 297.822 B gzip). Stanno in `studio-verifica.js`, l'unico file a richiesta con posto; `conTesto` (`07-lezione.ts`) lo carica prima di `testo-wind.js`. Chi li usa da un altro file deve aspettare `conTesto`: se il file non arriva la richiesta a Claude non parte (`test/numeri_rete.py`); per leggere una lezione già scritta basta `conTW`. Test: `test/fedele.mjs`, `test/testo_wind.mjs`.
- **La lezione non dipende dalle figure (23/12, `messaggio` in `src/su-richiesta/07-lezione.ts`).** In Claude un PDF oltre i 9 MB arriva a blocchi da Drive. Claude guarda le figure mentre scrive: partendo subito, la spiegazione salvata resterebbe per sempre senza la loro descrizione. Perciò si aspettano 15 s dove c'è una didascalia, 2 s dove non c'è, 45 s nelle pagine scansionate (lì l'immagine è il testo); se Drive rifiuta il blocco si parte subito. I 15 s vengono dal criterio per la prima pagina di un PDF a blocchi, non da una misura del connettore vero, che manca. Figure arrivate a testo già scritto: non si scartano e non entrano mentre la voce legge (`LezioneVoce.parla`, non `.ascolto`, che vuol dire solo «voce accesa»); entrano da sole alla prima pausa o a fine lettura, e a voce spenta con «Mostra». **Tempo massimo di Drive in Claude**: sta in un punto solo, `strumento` di `07-artefatto.ts` (60 s un contenuto, 20 s elenchi e metadati; mai le scritture, perché su Drive potrebbero essere riuscite). Nella PWA lo scarico di un file non ha limite, per scelta del 16/12 (`firma` in `06-drive.ts`). Test: `test/lezione_figure_lente.py`, `test/lezione_figure_voce.py`, `test/lezione_rete_lenta.py`. **Scarichi vivi** (`scarica`, `ALTRI`): uno scarico sano deve sempre poter finire, quindi nessuno si ferma né si dimentica finché non ne arriva uno; poi gli altri si annullano (`signal`). Il secondo parte a 135 s o quando il primo fallisce, il terzo e ultimo a 12 minuti; dopo 5 minuti l'errore dice come uscirne. 135 s perché il contratto di `mcp` chiude da sé una chiamata senza risposta dopo circa 130 (letto, non misurato). Test: `test/scarichi_lenti.mjs`, orologio finto e ogni durata. **Lezione già scritta**: `mostra` si apre anche con `t` vuoto e lo riempie dopo (`arriva`); chi genera testo nuovo passa da `conPag`, così Claude non riceve mai una richiesta senza pagine. Test: `test/lezione_senza_pagine.py`.
- **Ricetta per livello nel piano AI (17/12, `src/08-lungo.ts` `MenuLungo.voce` + `mappaUnita`, `src/07-freddo.ts` `freddoPiano`; scheda `docs/scouting/2026-12-17-ordine-strumenti-nel-piano.md`).** Per le voci del piano intelligente il menu mette in testa lo strumento del livello: L1 «Prova a freddo» (finché non c'è il record `pretest` `pre-<k>`) e la lezione; L2 «Costruisci la mappa» / «Mappa dell'unità» e «Flashcard»; L3–L4 «Quiz» con «applicazione»/«transfer»; ripasso «Flashcard». Con la mappa dell'unità (più di 2 rettangoli) L3, L4 e ripassi offrono «Ricostruisci la mappa». La mappa è legata all'unità con `fonte.capitolo = 'u:' + uid` (opzione `capitolo` di `OpzMappa`, scritta dall'editor alla creazione); senza libro nella Biblioteca si ritrova per titolo. La prova a freddo usa 5 domande sparse fra quelle già pronte dell'unità (0 token), in modo prova (niente statq, tentativi, carte); senza domande propone «Prepara la giornata». Le voci delle schede classiche non cambiano. Test: `piano_ricetta` (IT fisiologia + EN economia, 360 px; mutazioni: senza capitolo 5 rossi, senza prova a freddo 3, domande non sparse 1).
- **Riepilogo di un'unione** (`src/su-richiesta/07-riepilogo.ts`, chunk `unione.js`): `Riepilogo.conta(recs, modo)` prima di `Stato.unisci`, `Riepilogo.frase()` → «N nuovi · N aggiornati · N già presenti · N saltati perché modificati qui dopo». Lo usano «Importa backup», il ponte e, nell'artefatto, la prima lettura della copia di Claude (`Riepilogo.unisci`, che parla solo se cambia qualcosa); il chunk va caricato da chi chiama (un chunk non può caricare sé stesso).
- **Immagini dei record nell'artefatto** (`src/07-allegati.ts`): senza accesso Google, `Allegati.risolvi` cerca `<hash>.img` col connettore per nome esatto (niente cartelle: il connettore non le crea) e accetta il file solo se il contenuto corrisponde al riferimento.
- **Foto degli appunti in coda per Drive** (`src/07-allegati.ts`, 25/12): dalla coda `imc-allegati-attesa` esce una foto solo quando Drive l'ha confermata, rileggendo la coda in quel momento; una finestra alla volta (lucchetto `imc-allegati`). `riconta()` rimette in coda, una volta per dispositivo (segno `imc-allegati-contate`), le foto citate negli appunti e presenti qui. Test: `foto_in_coda.py`, `foto_recupero.py`. **Limiti noti:** chi ha fatto «Esci soltanto» prima dell'aggiornamento e poi entra con un altro account viene fermato, perché le foto del primo risultano da confermare: basta rientrare una volta col primo, come dice già l'avviso (`Proteggi.cambio`). Senza `navigator.locks` due finestre possono ancora caricare due volte la stessa foto.
- Google: Client ID, chiave API (non più usata: niente Picker) e account ammesso in cima a `06-drive.ts`. Scope: `drive.file`, `drive.readonly`, e `calendar.app.created` solo con lo specchio attivo. Progetto Google Cloud in modalità Testing, unico utente di test = l'utente.

## Aggiungere un nuovo step di studio (lavoro ricorrente)
1. Leggere la "Scheda di studio - Step N" (PDF) e il file delle schede da fare/ridondanti in `materiale studio`.
2. Scrivere `studio/sorgenti/step-N.txt` come `step-2.txt`: una riga `@` per sotto-step, una riga `=` con i numeri attesi (schede P, schede R, pagine P, pagine R, pagine totali), una riga per scheda (`P|R microstep k/n | titolo | pagine | slide`). I titoli devono coincidere con i nomi dei file quiz (`<microstep> <titolo> (scheda k di n).html`).
3. `node studio/genera.mjs`: deve stampare `ok` per ogni sotto-step. Poi build, test, pubblicare. In alternativa caricare il JSON in `Calendario personale/studio/` (solo con l'ok dell'utente): l'app lo legge con "Aggiorna pacchetti da Drive".
4. Gli `id` delle schede (`<materia>-<microstep>-<k>`) non vanno mai cambiati: i progressi dell'utente sono legati a quelli.
5. Piani e syllabus: si aggiornano in `studio/genera.mjs` (sezioni piano, COP, RAF). Formato completo in `docs/formato-studio.md`.

## Cose note / possibili sviluppi
- Notifiche: in-app + **ntfy** (v0.7, Altro → Notifiche sul telefono) + specchio Google Calendar. Limite ntfy.sh: programmazione max 3 giorni avanti e niente annullamento sul server (si sostituisce in silenzio dopo il vecchio orario). Web Push con Cloudflare Worker: dopo l'esame (piano F1 Livello B).
- Piano di aggiornamento v1.0: `docs/aggiornamento/` (leggere `00-INDICE.md`); decisioni in `docs/DECISIONI.md`.
- PIN locale opzionale non fatto (i dati sono comunque solo sul dispositivo dell'utente e sul suo Drive).

### «Chiedi a Wind»: «Torna alla lezione» (23/12)
Si torna dov'eri con dito, rotella, frecce e Pag giù, anche col campo attivo (`test/chiedi_barra.py`, gruppo N). Limite: col fuoco nella barra, trascinare la barra di scorrimento laterale non conta (solo computer).

### I dati cancellati non tornano da un'altra scheda (24/12)
- «Cancella i dati» e la rimozione dei record di un altro account lasciano un segno in localStorage (`imc-svuotato`, `src/02-db.ts`). Il canale fra le schede non basta: può mancare, e un avviso partito prima della cancellazione arriva dopo.
- «Cancella tutto» segna due volte. All'inizio (`corso`) le altre schede smettono di scrivere; alla fine si ricaricano. Se chi cancella muore a metà, dopo 5 s il segno non vale più e si riparte coi dati che ci sono.
- Per i record tolti si filtra solo ciò che arriva da una scheda rimasta indietro. Una scheda in pari può riscriverli (backup, ritorno all'account di prima): escono dal segno.
- Un segno illeggibile o sparito non cancella niente. Test: `test/dati_cancellati.py`.
- Limite: a memoria di localStorage piena il segno non si scrive e resta solo il canale, come prima.

### «Salvato» detto solo quando è vero (23/12)
- Un messaggio che resta scritto dopo un salvataggio passa da `seSalvato(dove, testo)` (`src/04-componenti.ts`): `Stato.salva` a memoria piena non rifiuta, quindi aspettarlo non dice com'è andata. Chi parla subito dopo `Stato.salva` non lo aspetta: con un disco muto resterebbe zitto.
- Prove a disco pieno: `salvato_vero`, `riprova_salvataggi`, e dentro `quizsessione`, `componiquiz`, `finequiz`, `importaparti`, `v063_centro`, `pdf_wind`, `u075_formati`, `bib_indice`.
- Senza prova propria (usano la stessa funzione): le due «Aggiungi all'appunto come flashcard», «Leggi indice» negli strumenti quiz; in Biblioteca «correggi pagina», «Estrai indice» e i messaggi delle cartelle.
- Due schede aperte tengono nella copia d'emergenza (`imc-non-salvati`) ognuna le proprie voci (id e data). Prima di riprovare si rilegge il disco: se un'altra ha scritto una versione più recente si uniscono, non la si copre. Se la memoria piena rifiuta anche quella copia, resta solo l'avviso: chiudendo l'app la modifica si perde.

### «Chiedi a Wind»: altri limiti, dalla revisione completa (23/12)
- Domanda mista («sono stanco, e quante gemme restano?»): Wind risponde sul libro, della stanchezza non dice nulla.
- Pagina ricaricata a metà risposta: la domanda non riparte da sola (costerebbe una seconda chiamata).
- Istruzioni nascoste nel libro o nella domanda: non chiudono il blocco dei dati e il codice resta testo; che il modello le ignori si vede solo con risposte vere.
- Mai provati qui: tastiera a schermo e dettatura dell'iPad; app installata con fornitori diversi da Gemini.
Prove: `test/chiedi_voci.py` (una per voce), `test/chiedi_barra.py`, `test/chiedi_lezione.py`, `test/chiedi.mjs`.

### «Chiedi a Wind»: come cerca nel libro (31/12, N83)
- La ricerca è `altre()` in `07-chiedilezione.ts`, a 0 token. Misura: `node test/corpus/banco_chiedi.mjs --passate uscita.json --banco banco.json [--src <altra versione>/src]`, poi si guarda se la frase con la risposta sta in `testo`.
- Su 74 domande di prova (3 libri interi, italiano e inglese): prima 40, ora 57. Ne restano fuori soprattutto quelle con parole diverse dal libro («due note insieme», «accordi»): per queste c'è il secondo giro, con le parole date da Claude.
- Provato e scartato: 12 altri ordinamenti (copertura, finestre, pagine vicine, parole delle pagine migliori), tutti entro 2 domande; 10 pagine invece di 6, 2 domande in più; una soglia che toglie le pagine deboli, che perdeva la risposta nelle pagine lunghe.
- `scheletro()` avvicina la stessa parola greca o latina in italiano e in inglese. Parole di origine diversa («foglia», «leaf») non si trovano così.
- La verifica aperta si riconosce dalle parole (3 su 5) o dalla soluzione scritta: chiesta con altre parole, la ferma solo il modello.
- I numeri si controllano sulle sole pagine delle «prove», non su tutte quelle passate (31/12, prova di D: con più pagine, il «48 grammi» di una reggeva il «48 ore» dello studente, citato con un'altra pagina). Se il numero sta in una pagina senza prova si richiede, e la richiesta dice di aggiungere la sua frase. Su 56 risposte vere registrate nessun esito è cambiato.
- «Il libro dice N», con N scritto solo dallo studente, è respinto (`DETTO`): prima usciva, e sotto la riga diceva «non dal libro: N». Il riquadro perde le frasi che citano il libro come fonte.
- La pagina sta solo accanto a ciò che dice (`pagine()`): una frase con un numero solo dello studente la perde, e se non ne resta nessuna si aggiunge la frase del libro, «…» [p. N], presa dalla pagina e non dalla copia del modello, al più 25 parole; un numero che sta in un'altra delle prove sposta lì la citazione.
- Secondo giro: una pagina già passata intera non torna, una passata solo in parte sì, se le parole nuove danno un altro tratto. Prima era esclusa anche lei (3 mancate su 10 nella prova di D). Dopo la prova di D su 66b21e54: 6 pagine (erano 4) e, in più e senza competere con loro, la parte non mostrata di 2 pagine tagliate che non tornano. Misura a 0 token su 562 frasi non mostrate di 3 libri: con parole di ricerca imprecise, pagine tagliate 87% → 92%, pagine nuove 80% → 86%, nessuna persa; prompt del secondo giro 18.050 → 21.130 caratteri, come il primo. Provato e scartato: portare solo i resti al posto della ricerca (97% → 78%).
- Limite: se nella pagina della prova lo stesso numero misura un'altra cosa, passa (vedi sotto, «stesso valore, significato diverso»).
- «Calcolato dall’app: 2 × 39,10 = 78,2.» (`riga()` e `rifatti` in `conti()`): un risultato che nel libro non c'è, scritto dal codice solo se il conto è stato rifatto con numeri veri. Senza unità, che l'app non sa verificare; «≈» se la risposta arrotonda; il segno è quello del conto; al più gli ultimi 3 passaggi. Se la risposta scrive già il conto, niente riga. «1.250» si legge in due modi: vale quello che dà il risultato scritto, con la virgola sempre decimale nel risultato; se tornano tutti e due, nessuna riga (31/12, prova di D: 54 false su 5.671; ora 0 su 27.856 con quattro semi nuovi, perse il 2% delle righe vere ambigue e nessuna delle altre).
- Il segno (31/12, D): se ogni conto che dà quel numero è positivo e la risposta lo scrive col meno («-500», «meno 500», «minus 500»), si richiede. `Numeri.negativi` dice che cosa è un meno: non «10 kg meno 5 kg», «più o meno 5», «- 5» di un elenco, «fra -2 e 2», né un numero che col meno sta già nelle pagine o nella domanda. Il contrario (conto negativo, risposta senza segno: «cala di 50») resta accettato.
- Limite: la riga dice che il conto è giusto, non che è quello da fare. «900 mg sono 9 g» col conto 900/100 esce con «900 / 100 = 9».

### «Chiedi a Wind»: limiti accettati del controllo dei numeri (23/12)
Il controllo sta in `conti()` di `src/su-richiesta/07-chiedilezione.ts`; i casi in `test/chiedi.mjs`. Non sono difetti da rincorrere uno per uno:
- una conclusione falsa accanto a un confronto vero («Sì, va bene: 40 sono più di 30») passa con la riga «Dal tuo messaggio, non dal libro»: il codice vede i numeri, non il senso;
- una conversione sbagliata con un conto coerente («900 mg sono 9 g», conto 900/100) passa, con la riga su 900: l'app rifà il conto, non sa che andava diviso per 1000;
- «non è vero che 900 mg superano 2 g», giusta, è respinta: la negazione conta solo fra il numero e il segno;
- stesso valore, significato diverso: il libro dice «correlazione 0,4», Wind scrive «guarisce il 40%». Il numero c'è, il controllo non sa che cosa misura;
- «3 mila» è letto 3;
- «…, 50 resta il massimo», giusta, è respinta: dopo la virgola solo «è/sono» dicono che comincia un'altra frase;
- percentuali: se il «%» sta solo nel titolo di una tabella la riga esce lo stesso; il libro dice 25% e lo studente «25 scuole»: nessuna riga;
- un numero sbagliato scritto senza conto, ma che per caso sta nelle pagine, passa; così «100*2*2» se 100 sta nelle pagine;
- un confronto falso con più di due parole fra il numero e il segno («900 mg è una quantità superiore al massimo di 2 g») passa con la riga: allargare la regola respingerebbe «a 82 anni la dose è meno di 50 mg»;
- «900 mg equivalgono a 9 g» è un'uguaglianza, non un confronto: passa con la riga;
- unità: si convertono massa, volume, lunghezza e tempo fino alle settimane. Mesi, anni, temperature, unità composte (mg/kg, al giorno, m²) e sconosciute: nessun giudizio, solo la riga, se non sono scritte uguali dalle due parti;
- numeri in lettere nella risposta: non controllati (nelle pagine sì, anche composti);
- «8–23 = 15 h» è letto come una sottrazione: 5 falsi allarmi su 5.916 righe del repo. Costano una seconda chiamata.

## Evoluzione
Il piano per rendere l'app adatta a qualsiasi studio è in `docs/PROGRESSIONE.md`: leggerlo prima di aggiungere funzioni.


**Flashcard (v0.18, `07-carte.ts`):** record `mazzo` e `carta`; l'id della carta è `cr-<hash(mazzo + fronte normalizzato)>`, così reimportare lo stesso file aggiorna invece di duplicare e i ripassi (`memoria` con id `mem-cr-<id>` e `-r` per l'inversa, `er` = `carta:…`) restano. Il motore è lo stesso dei sotto-step (`Ripassi.passo/intervallo/ritenzione`). Collegamento allo step: `Carte.collega(nome)` cerca «N.N» o «N.N.N» nel nome (e la materia nel percorso), solo se il risultato è unico; i sotto-mazzi lo ereditano. Impostazioni facoltative: `carteNuove` (20), `carteRipassi` (150), `modoCarte`. Le immagini Drive si scaricano al bisogno (`caricaImmagini`) e restano in memoria come objectURL. Test: `test/carte.py`.

**Generatore di piani (v0.19, `07-generatore.ts`; dal 25/12 il calcolo è in `su-richiesta/07-generapiano.ts`):** produce un pacchetto `piano` con id `gen-…`, campo `generato` (le opzioni, per «Rigenera») e `capienza` (argomenti al giorno, usata da `Ripianifica.giorniUtili`). Voci speciali: `SIM-n` (aprono le simulazioni), `REV-n`, `RISERVA-n`, `FINALE-n`, `RIPOSO`, `G2-<k>` (secondo giro: il tocco apre il sotto-step). `Generatore.debolezza(k)` = 1 − media punteggi prioritarie (0.6 se nessun dato) + 0.1 per scheda da rifare (max 0.3) + mezzo deficit di ricordo sotto 0.8. `Ripianifica.*` accetta ora il piano come parametro (predefinito: il principale). Test: `test/generatore.py`, `test/piano_rigenera_uguale.py`.

**Vetro (v0.20):** tutto in fondo a `public/style.css` sotto `:root[data-vetro="si"]` e dentro `@supports (backdrop-filter)`: senza supporto o con `imp().vetro = 'no'` restano le superfici piene. Variabili `--vetro`, `--vetro-forte`, `--vetro-bordo`, `--vetro-ombra`, `--vetro-blur`, curve `--molla` e `--dolce`. Sul telefono la `.tabbar` è `position: fixed` e `main` ha il padding inferiore: le viste con altezza al 100% (calendario) finiscono sopra la barra. `main.entra` (animazione di ingresso) solo quando cambia scheda. Forme: `formaMateria(code)`, `segnoMateria(k)`. Test: `test/vetro.py`.

**Piani nascosti (v0.20.1):** `imp().pianiNascosti` (id). Usa `Studio.pianiAttivi()` per tutto ciò che è «operativo» (giorno, ritardi, calendario Google, ripassi); `Studio.pkPiani()` solo dove servono tutti (vista Piano).

## Seconda persona (v0.26)
- `src/06-drive.ts`: `PROPRIETARIO` + `SECONDO_ACCOUNT` (vuoto finché non si scrive il suo Gmail). Deve anche essere
  tra gli utenti di prova del progetto Google Cloud (console → Google Auth Platform → Pubblico/Audience).
- Il programma pubblicato col sito (`studio/pacchetti`) si carica solo per il proprietario (`Drive.eProprietario()`);
  i record importati dal sito hanno `daSito: true` e al primo accesso di un altro account `Studio.togliSito()` li elimina.
- Kit per il suo Claude: `docs/kit-studio/DIRETTIVE-QUIZ.md` + `studio/strumenti/quiz/` (motore, build, verifica, esempio).
  Test: `test/secondo.py`.

**Appunti (v0.28, `07-appunti.ts`):** record `appunto`; carte nel mazzo `mz-ap-<id>` sotto `mz-appunti`, campo `ctx` della carta = percorso dei titoli. `Appunti.sincronizzaCarte` aggiunge/toglie le carte in base al testo. Drive: `Drive.sottocartella('Appunti')`, `drive.h` = hash del contenuto caricato (per sapere se la copia è da aggiornare); la richiesta di conferma (`chiediDrive`) parte alla chiusura dell'editor. Test: `test/appunti.py`.

**Appunti fase 2 + AI (v0.29):** `Appunti.sezioni/valutaSezione/daRipassare` (memoria `mem-ap-<id>-<hash sezione>`, `er` = `appunto:…`); `apriCornell(a, copri)`; `aiDomande`, `aiRiassunto` usano `Spiega.chat`. Chiave Groq: `Spiega.pronta()` = chiave locale o recupero da `dati/chiave-ai.json` (scritto solo dopo conferma, da `salvaSuDrive`); recupero automatico anche dopo ogni sync riuscita.

**Appunti fase 3 (v0.30):** `Appunti.errori(a)` (domande aperte dello stesso sotto-step), `Appunti.importaDrive(voci)` (campo `fonte.id`, separato dalla copia `drive`), `widgetAppunti` (widget `appunti`), voce `appunto` in «Studia ora». Sezioni mai ripassate diventano «da ripassare» solo da `creato` + 1 giorno.

**Scrittura a mano (v0.31, `07-mano.ts`):** `Appunto.mano = { t, h, sf }`, tratti compatti «colore|spessore|tipo|x,y,p …» su larghezza logica 1000. `paginaMano(contenitore, dati, cambia)` = editor (Pointer Events; dopo la prima `pen` il tocco non disegna; `touchstart/move` dello stilo con preventDefault contro Scribble). `immagineMano(m)` = PNG; `leggiScrittura` usa `Spiega.vede` (Groq `qwen/qwen3.8-27b` (riserva: Llama 4 Scout)). Su Drive `manoPng` = id del PNG.

**Appunti attivi (v0.32):** `spiegamelo(a, sezione)` (Groq JSON, voto 1-4 → `Appunti.valutaSezione`), `Appunti.sezionePer(a, testo)` (sezione con più parole in comune, minimo 2), `Appunti.aggiungiRiga` (sotto «## Dagli errori dei quiz»), `rigaAppuntoErrore(d)` in Studio → Errori, `conLink/attivaLink` per `[[…]]`, `Appunti.citatoDa/trova`.

**Modelli e lazo (v0.33):** `MODELLI_APPUNTO` (testo + sfondo `Mano.sf`, nuovi sfondi `cornell` ed `esercizio` disegnati in `disegnaMano`). In `paginaMano`: strumento `lazo` (poligono → tratti con più di metà dei punti dentro; trascinamento del riquadro; azioni elimina / `cartaDaSelezione` con `Spiega.vede` sulla sola selezione → callback `allaCarta`), `eScarabocchio` (≥6 inversioni orizzontali, lunghezza > 3× larghezza, altezza < 140) + `cancellaSotto`.
