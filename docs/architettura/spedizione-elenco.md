# FINALE — Spedizione di audit «Il mio calendario» v0.74.0 (main b5cbb24)

Integrazione di `UNIFICATO.md` (179 cluster), delle verifiche avversarie `V1.md`…`V5.md`, di `X6.md` (prestazioni), di `CRITICO.md` (K-01…K-21) e del secondo giro `G2A.md` (16 reperti) e `G2B.md` (19 reperti). Lavoro solo su Markdown: nessuna prova in Chromium, repository non toccato. Handoff su Drive non verificato da questo integratore.

**Regole usate.**
- Gravità finale = quella corretta dalla verifica avversaria (V1–V5). Per i cluster bassi U-124…U-179, non verificati, resta quella di UNIFICATO, salvo dove un reperto X6 verificato alza il cluster (U-124, U-147).
- Verdetti: CONF = riprodotto; CONF-CODICE = dimostrato dal codice; PARZ = vero in parte o con portata o gravità diverse; «non verificato» = cluster basso non passato dalla verifica. Per i K: «(critico)» = visto dal critico, non da un verificatore avversario.
- Effort finale: S ≤ 2 h, M ≤ 1 giorno, L > 1 giorno di lavoro agente, riferito alla **correzione consigliata** (la più semplice valida tra proposta e verifica). Quando la verifica separa un tampone S da un intervento pieno M, la colonna dà l'effort che chiude il problema per l'utente e la correzione nomina il resto.
- Secondo giro: 21 reperti G2 hanno una causa nuova e diventano U-185…U-205; 14 sono fusi in cluster esistenti (tabella §7). Verdetto «CONF (G2A/G2B)» = visto dalla squadra del secondo giro, non da un verificatore avversario. **G2A ha simulato la produzione su `http://calendario.test`, che non è un contesto sicuro (niente `navigator.locks`, G2B-15): i suoi reperti visti in modalità ospite sono marcati «da riverificare su *.localhost o https».** G2B ha usato `calendario.localhost` (contesto sicuro).
- K-05 è fuso in U-011 e K-16 in U-133 (stessa causa, come dice CRITICO). K-08 resta separato da U-035 (causa diversa). I reperti X6 sono assegnati come propone V5; quelli bassi non assegnati da V5 sono assegnati qui (tabella §1.4).
- K-20: la parte «`CLAUDE.md` non è nel repository» è falsa per scelta del progetto (le regole da remoto stanno su Drive, «00 - MEMORIA CLAUDE/01 - REGOLE AGENTI»). Restano vere le soglie superate di `CONSTRAINTS.md` e gli stati della checklist.
- Avvertenza trasversale (K-12): tutte le prove sono state fatte su 127.0.0.1, dove l'app si crede del proprietario senza account. U-065 e il doppione «BI» di U-035 sono artefatti di questa modalità.

---

## 1. Tabella principale dei problemi validi

Livello: F funzionale, A architetturale, G grafico. Intervento: radice primaria (tra parentesi una seconda radice che lo tocca).

### 1.1 Gravità alta (24)

| ID | Titolo | Liv. | Gravità | Verdetto | Categoria | file:riga | Effort | Intervento | Correzione consigliata |
|---|---|---|---|---|---|---|---|---|---|
| U-001 | XSS in `htmlCarta`: l'alt delle immagini Markdown esce dall'attributo; funzione senza test | F+A | alta | CONF | sicurezza; test | `src/07-carte.ts:242-249` (alt senza `esc` a :246) | S | R6 | Prima di `md()` mettere alt e src in un array e lasciare solo l'indice; reinserirli con `esc(alt)`. Test unitario con il payload di X2. Non serve aspettare `pulisciHtml()` |
| U-003 | La cache PDF (10 file, LRU) cancella i PDF locali della Biblioteca, unica copia | F+A | alta | CONF | perdita dati | `src/07-studio.ts:345,357-358,385-386`; locali creati in `src/su-richiesta/07-bibliotecaui.ts:76-79` | S | R7 | Tampone: escludere le chiavi `locale-*` dallo sfratto e chiamare `navigator.storage.persist()`; poi la cache separata di R7 |
| U-004 | Salvataggi IndexedDB falliti ingoiati: «Creato» e al riavvio il dato non c'è | F | alta | CONF | perdita dati | `src/03-modello.ts:140,232,242`; `daRitentare` solo per i gruppi `:154-177` | M | R1 | `salva` propaga l'errore; in `traccia` il record va in `daRitentare` con avviso persistente «N modifiche non salvate» |
| U-005 | IndexedDB che non si apre: ripiego muto su localStorage, dati nascosti e orfani | F | alta | CONF | perdita dati | `src/02-db.ts:42-59,90` | M | R1 | Riprovare `apriIdb` 2–3 volte, avvisare in modo `ls`, riassorbire `imc-records` al ritorno di IDB (il caso «localStorage pieno» è bassa) |
| U-006 | Appunti: testo e tratti persi se l'app va in background o si ricarica entro 1,5 s dall'ultima pausa | F | alta | CONF | perdita dati | `src/07-appunti.ts:215-218`; `src/09-main.ts:299` | S | R2 | `salvaOra()` su `visibilitychange` (hidden) e `pagehide`; `pushState` facoltativo, con R2 |
| U-007 | Backup senza immagini, «Importa backup» che non ripristina, nessuna riga su cosa contiene | F | alta | CONF | perdita dati | `src/08-viste.ts:487-502`; `src/03-modello.ts:244-258`; `src/07-allegati.ts:14` | M | R1 | Modalità «Ripristina» esplicita e confermata (vedi C18), allegati nel file; riga «cosa contiene» (S) |
| U-010 | Fogli che si chiudono (sfondo, Esc) senza salvare né chiedere; nota svuotata = eliminata | F | alta | CONF | perdita dati | `src/04-componenti.ts:50-51`; `src/05-editor.ts:268`; `src/09-main.ts:81` | S | R2 | In `foglio()`, se c'è `opz.salva` e il modulo è cambiato, su sfondo/Esc chiedere «Salvare?» o salvare in automatico; nota svuotata = domanda |
| U-011 (+K-05, G2B-01) | Azioni distruttive senza conferma né Annulla: «Elimina appunto», «Sostituisci il testo» della trascrizione (cancella testo e flashcard con avviso «Testo aggiunto»), «Elimina mazzo e carte», «Elimina riga», «Termina» sessione | F | alta | PARZ | perdita dati | `src/07-appunti.ts:77-79,253`; `src/07-carte.ts:405,411`; `src/07-tabelle.ts:208`; `src/07-mano.ts:718`; `src/07-appunti.ts:34-49,259-260` | S | R16 | `chiedi()` con conseguenze (righe e carte perse) o avviso con Annulla che ripristina testo, carte e lapidi (snapshot prima di `salvaOra`); per la trascrizione valutare di lasciare solo «Aggiungi»; tocca anche U-012 |
| U-012 | Correggere un refuso nella domanda crea una carta nuova e perde la storia FSRS | F+A | alta | CONF | perdita dati | `src/07-carte.ts:111`; `src/07-appunti.ts:43-46` | M | R17 | In `daTesto`: se nello stesso salvataggio sparisce una carta e ne nasce una simile (edit < 20 %, stessa posizione), trasferire `mem-cr-*` sul nuovo id |
| U-013 | Import .ics: RECURRENCE-ID distrugge la serie, TZID e VTODO ignorati, reimport che sovrascrive | F | alta | CONF | perdita dati; difetto v0.74.0 | `src/06-gcal.ts:174-215` (id :186-187, `Stato.salva` cieco :198) | M | R14 | Chiave `uid+recurrence-id` → `exdate` sulla serie più evento singolo con `serieId`; TZID convertito (media); UID noto costruito ad arte: bassa |
| U-014 | Serie ricorrenti: «Tutta la serie» non sposta, eccezioni orfane, logica scritta due volte | F+A | alta | CONF | difetto v0.74.0; pulizia codice | `src/05-editor.ts:159-177,190`; `src/08-viste.ts:790-806` | M | R14 | Modulo `Serie` unico: rotazione di `byday` di Δ giorni ed eliminazione dei figli `serieId` (da Cerca: bassa, c'è conferma) |
| U-016 | Notifiche ntfy: eventi dello stesso giorno con lo stesso preavviso si sovrascrivono; rinvii a ogni giro | F | alta | CONF | difetto v0.74.0 | `src/06-notifiche.ts:63` | S | R14 | Chiave `'ev:'+o.ev.id+':'+o.chiave+':'+min` e pulizia silenziosa dei vecchi `ntf-` |
| U-019 | Il piano AI pianifica sopra gli impegni dell'app e nella griglia li copre | A+G | alta | CONF | grafica; sincronizzazione | `src/08-viste.ts:350-357`; `src/07-pianiai.ts:43`; `src/06-gcal.ts:143-147` | M | R9 | (1) S: in `occupato` unire `occorrenzeTra` dell'app a Google; (2) M: sessioni del piano dentro `impagina()` |
| U-020 (+X6-05, X6-07) | Ridisegno completo a ogni salvataggio: fuoco e testo persi (secondo Invio perso), Agenda da 60 giorni lenta, INP > 200 ms | F+A | alta | CONF | accessibilità; prestazioni; difetto v0.74.0 | `src/09-main.ts:104-145,272`; `src/07-quizapp.ts:431`; Agenda `src/08-viste.ts:367-382`; `src/07-studio.ts:238-240`; INP `src/08-viste.ts:121-124,271-273` | L | R3 | Tampone S: dopo `disegna()` rimettere il fuoco sull'elemento con lo stesso `data-fid` e `selectionStart`; poi impronta di stato (R3) e Agenda a 14 giorni con «Mostra altri» |
| U-027 (+G2A-08, G2B-03, G2B-19) | Le unità del piano AI non esistono per gli altri strumenti: Studia ora, Preparazione, Statistiche, Errori, ComponiQuiz, Verifica dalla lettura (mai raggiungibile dall'ospite), «Punti deboli per tipo»; a fine sessione tutti i minuti vanno alla prima voce | F+A | alta | CONF (G2A-08 da riverificare su *.localhost o https) | doppione/archivio unico; difetto v0.74.0 | `src/su-richiesta/07-studiaoraui.ts:55,67`; `src/07-extra.ts:28,161`; `src/su-richiesta/07-componiquiz.ts:84`; `src/07-studio.ts:655`; `src/su-richiesta/07-fontistudioui.ts:4-5,236`; `src/su-richiesta/07-studiaoraui.ts:136-143`; `src/07-extra.ts:63-75`; `src/su-richiesta/07-adattapiano.ts:12-41`; `src/07-progressi.ts:34`; `src/07-quizapp.ts:561-570` | L | R9 | Indice unico delle unità (chiavi `C~pid~U~L`, o `libroId + voce dell'indice`) letto dai consumatori; «Studia» sulle voci AI e sugli argomenti della Biblioteca; un record `sessione` per voce con i suoi `sec`; tipi di domanda salvati anche dai quiz generati (o testo corretto) |
| U-028 | Quiz di «Prepara i quiz dell'esame» trattati come esercizi a numeri: niente Consolida, «Tutto solido» al 50% | F | alta | CONF | difetto v0.74.0 | `src/07-importadrive.ts:128`; `src/07-quizapp.ts:546,552`; `src/07-creaquiz.ts:244` | S | R8 | Due correzioni: togliere `gen: true` in `daCervello` e non aprire ogni `qcreato` con la funzione `gen` |
| U-034 | La coda dei piani non riprende da sola, pur promettendolo | F | alta | CONF | difetto v0.74.0; sincronizzazione | `src/su-richiesta/07-codaquizui.ts:25`; `src/09-main.ts:286`; `src/07-creaquiz.ts:425-433`; `src/su-richiesta/07-codaquiz.ts:420-423` | M | R19 | Lavoratore di fondo per i lavori `in_coda` all'avvio e su `visibilitychange`; subito: correggere il testo |
| U-036 | Libro diviso in più file: libri separati e pagine della seconda parte sbagliate | F+A | alta | CONF-CODICE | difetto v0.74.0 | `src/su-richiesta/07-bibliotecaui.ts:64`; `segmentoDa` solo in `src/su-richiesta/07-centro.ts:347` | L | R10 | «Unisci in un libro» nella Biblioteca riusando `07-centro.ts:347` e `MasterPrompt.segmentoDa` |
| U-037 | «Appunto da questa pagina» apre una schermata vuota e non salva | F | alta | CONF | difetto v0.74.0 | `src/su-richiesta/07-fontistudioui.ts:237`; `src/07-appunti.ts:57` | S | R10 | `apriAppunto(undefined, {titolo, testo, sub})` |
| U-045 | «Importa backup» e `Stato.unisci` senza validazione: dopo la ricarica «Errore di avvio» e app inutilizzabile | F+A | alta | PARZ | sicurezza; perdita dati | `src/03-modello.ts:247-262`; `src/08-viste.ts:487-495` | M | R1 | Validazione per tipo in `unisci`, tetto su `updatedAt`, guardie `acc`/`schemaVersion`; avvio di emergenza con Altro › Dati raggiungibile |
| U-046 | Un record malformato blocca la scheda; dopo la ricarica «Errore di avvio» senza via d'uscita | F | alta | PARZ | difetto v0.74.0 | `src/09-main.ts:77-78,115` | M | R1 | Confine d'errore per vista e all'avvio; validazione in `salva`/`unisci` |
| U-187 (G2A-03) | Circuit breaker (de-load 48 h) automatico: sposta le voci di 2 giorni senza ricalcolare; giorni a 292 min su 180, 6 sovrapposizioni, L1 dopo L3 | F | alta | CONF (G2A, da riverificare su *.localhost o https) | difetto v0.74.0 | `src/07-pianificatore.ts:749-760,767-789`; `src/07-quizapp.ts:175`; `src/07-pianiai.ts:244-258` | M | R9 | Il de-load chiama `creaPiano` con `fatti` e 2 giorni leggeri (come «Ricalcola da oggi»); conferma prima di attivarlo e Annulla; test «nessuna sovrapposizione e minuti ≤ tetto» |
| K-01 | Argomenti di un corso: dopo un'eliminazione nasce una chiave doppia ed eliminarne uno cancella anche l'altro (con progressi e FSRS) | F | alta | CONF (critico) | perdita dati | `src/07-extra.ts:329,336` | S | singolo | `n = '1.' + (max numeri esistenti + 1)`; eliminare per indice; all'avvio rinumerare le chiavi doppie; E2E aggiungi 3, elimina il 2°, aggiungi, elimina l'ultimo |
| K-02 | Lezione audio solo in memoria: si perde se la trascrizione fallisce o l'app si chiude | F | alta | CONF (critico) | perdita dati | `src/su-richiesta/07-audio.ts:121,144,147-158,164` | M | singolo | Pezzi `rec.start(10000)` in IndexedDB `imc-audio`, cancellati solo dopo «Aggiungi»; in errore «Riprova» e «Salva l'audio»; ripresa all'avvio |

### 1.2 Gravità media (107)

| ID | Titolo | Liv. | Gravità | Verdetto | Categoria | file:riga | Effort | Intervento | Correzione consigliata |
|---|---|---|---|---|---|---|---|---|---|
| U-002 | Il quiz HTML in sandbox scrive record `quizesito`/`domanda`/`spiegazione`, consuma quota AI e apre popup fuori sandbox | F | media | PARZ | sicurezza | `src/07-cattura.ts:57-62`; `src/07-spiegazioni.ts:102-117`; sandbox `src/07-studio.ts:331`, `src/07-simulazioni.ts:82` | S | R6 | Validare forma e lunghezza dei messaggi, limitare `spiega-chiedi` (1 ogni 2 s), togliere `allow-popups-to-escape-sandbox` |
| U-008 | «Esci soltanto» non sincronizza, il timer resta vivo, il token si riprende da solo | F | media | PARZ | sicurezza; sincronizzazione | `src/06-privacy.ts:145-150`; `src/06-drive.ts:122-127,345-347,374-379` | S | R5 | `await sincronizza` in `esci(false)`, `clearTimeout(timerSync)` e flag «uscito» in `logout` |
| U-009 | Cambio account: testo ambiguo, dati ospite cancellati se il dispositivo aveva già un account, nessun «Cancella» senza Drive | F | media | PARZ | sicurezza; perdita dati | `src/06-privacy.ts:36-37,83-94,146,159` | M | R5 | Subito (S): «Cancella i dati da questo dispositivo» sempre presente e testo corretto; poi record senza `acc` tenuti a parte con domanda (M) |
| U-015 | Cambio d'ora: griglia sfalsata di un'ora e trascinamento che sposta di un'ora (2 giorni l'anno) | F | media | PARZ | difetto v0.74.0 | `src/08-viste.ts:294-299,792`; `src/03-modello.ts:366,376`; `src/01-util.ts:69` | M | R14 | Minuti d'orologio (`getHours()*60+getMinutes()`) invece dei ms in `impagina`, trascinamento e durate |
| U-017 | Trascinare un evento al tocco cambia anche settimana | F | media | PARZ | difetto v0.74.0 | `src/08-viste.ts:229-234,752-788` | S | R14 | In `touchstart` della pagina ignorare `e.target.closest('.gr-ev')` (1 riga) |
| U-018 | Specchio Google Calendar: orfani dopo «Ricopia tutto», id in collisione, 175 chiamate per interruttore | F | media | PARZ | sincronizzazione; prestazioni | `src/06-gcal.ts:50,96,130-134`; `src/08-viste.ts:684,689` | M | R14 | `idGoogle = hashHex(id)` con migrazione; in `tutto` non azzerare la mappa; interruttore di categoria → `allinea()` incrementale |
| U-021 | Visore e foglio non modali per tastiera e VoiceOver; tre modali diverse | F+A | media | PARZ | accessibilità; doppione/archivio unico | `src/04-componenti.ts:38-68`; `src/07-studio.ts:290-301` | M | R2 | Riusare `<dialog>.showModal()` di `chiedi()` per `foglio()` e `visore()`, con titolo `h2` e ritorno del fuoco |
| U-022 | Quiz: esito della risposta non annunciato, puntini solo colore | F+G | media | PARZ | accessibilità | `src/07-quizapp.ts:360-361,407,431` | S | R3 | `role=status` sul verdetto o fuoco su `#qz-why` dopo il ridisegno; `aria-label` sui puntini |
| U-023 | `tendina()`: menu senza fuoco, in fondo al DOM, senza frecce | F | media | PARZ | accessibilità; regola ⭐ menu | `src/04-componenti.ts:179-201` (modello: `src/08-lungo.ts:55`) | S | R2 | Copiare `08-lungo.ts:55` (fuoco sulla prima voce) più frecce, Home/End e Tab che chiude |
| U-024 | Contrasto sotto AA: voti flashcard, chip di studio, titoli materia, badge scuro | G | media | PARZ | accessibilità; grafica | `public/style.css:154,366,480-482,496`; `src/07-studio.ts:574` | M | R13 | Helper `testoColore()` da `accentoTesto()` e scala `--sem-*` (decisione D1) |
| U-025 | A 360 px i pulsanti in `.bottoni` si schiacciano e tagliano il testo («Cr/pia», Appunti) | G | media | PARZ | grafica; regola ⭐ menu | `public/style.css:176`; `src/07-appunti.ts:374-378`; `src/07-studio.ts:416-423`; `src/07-generatore.ts:294-299` | S | R13 | `.bottoni .btn { flex: 1 1 auto; min-width: 7.5rem }` (1 riga); poi ⋯ con voce in `ELENCO` |
| U-026 | Dominio fisso nei prompt («semestre filtro di Medicina», Chimica/Biologia/Fisica) in 11 punti | F+A | media | PARZ | difetto v0.74.0; pulizia codice | `src/07-appunti.ts:441,467,508`; `src/07-spiegazioni.ts:59-64`; `src/07-rapido.ts:94`; `src/07-simulazioni.ts:110`; `src/07-aigen.ts:37`; `src/su-richiesta/07-audio.ts:51`; `src/07-assistente.ts:83`; `src/07-locale.ts:130`; `src/06-trova.ts:44`; `src/07-dominio.ts:155-156` | M | R11 | Togliere il ramo `owner && universita_concorsi` di `07-dominio.ts:155-156`, materia dai dati, tutti i prompt via `Dominio.promptTutor`; test statico «nessun “semestre filtro”» |
| U-029 | Riaprire un quiz dal piano riparte da 1 e accumula tentativi aperti | F | media | PARZ | difetto v0.74.0 | `src/07-quizapp.ts:233`; `src/07-creaquiz.ts:244` | M | R8 | `QuizApp.apri` riusa `quizDaRiprendere` di `07-quizsessione-tipi.ts` (già usato da Oggi) |
| U-030 | Domande dei quiz in più archivi e motori; Cerca legge solo `qcreato` | A | media | PARZ | doppione/archivio unico | `src/07-quizrifare.ts:12`; `src/su-richiesta/07-codaquizqualita.ts:153,162`; `src/07-aigen.ts:106,152`; `src/07-domande.ts:1-12`; `src/su-richiesta/07-preparazione.ts:274` | L | R8 | Facciata `ArchivioQuiz` (domanda, tutte, cerca) poi archivio unico (decisione D5) |
| U-031 | «Ricalcola da oggi» stacca i quiz dalle voci del piano | F | media | PARZ | difetto v0.74.0 | `src/07-pianificatore.ts:449`; `src/su-richiesta/07-adattapiano.ts:44-63`; `src/su-richiesta/07-quizpiano.ts:83`; `src/07-creaquiz.ts:436` | S | R8 | Salvare `uid` in `CreaQuiz.avvia` (`quizpiano.ts:83` lo controlla già) e migrare `voceId` → `uid` |
| U-032 | Con una chiave diversa da Groq/Gemini «Genera il quiz» apre in silenzio «Le scrivo io» | F | media | PARZ | difetto v0.74.0 | `src/su-richiesta/07-quizpiano.ts:168`; `src/07-creaquiz.ts:400,549`; `src/07-assistente.ts:140` | S | R8 | `IA.pronta()` unica basata su `snapshotQuote()` |
| U-033 | «Prepara i quiz dell'esame» non segue l'ordine del calendario | F | media | PARZ | difetto v0.74.0 | `src/su-richiesta/07-codaquiz.ts:197-200,205,384` | S | R19 | `ora + i` in `lavoriDaPiano` (o campo `ordine`) |
| U-035 | Materie: sorgenti diverse nei selettori; la Biblioteca preseleziona in silenzio la prima materia («Chimica») | F+A | media | PARZ | doppione/archivio unico | `src/su-richiesta/07-centroui.ts:294`; `src/07-extra.ts:257-263`; `src/su-richiesta/07-bibliotecaui.ts:124` | M | R10 | Opzione vuota obbligatoria nel selettore; sorgente unica delle materie (corsi + record + libri) |
| U-038 | Test non eseguiti o falsi verdi: E2E fuori CI, 12 suite `.mjs` mai lanciate, `copertura.mjs` 15/16 | A | media | PARZ | test | `.github/workflows/deploy-pages.yml:29-30`; `test/tutti.sh:10-14` | M | R15 | Codice di uscita e timeout in `tutti.sh`; suite `.mjs` in CI; fumo E2E a ogni push |
| U-039 | Buchi E2E: giro Esporta → svuota → Importa, «Esci e cancella», «Elimina per sempre», Appunti dopo ricarica, Drive 401 | A | media | PARZ | test | `test/` (l'import semplice è già in `test/file_multipli.py:84-90`) | M | R15 | E2E dei flussi distruttivi e d'errore |
| U-040 | CSP che non ferma XSS né esfiltrazione; nessuna difesa dal clickjacking | F+A | media | CONF | sicurezza | `public/index.html:12` | L | R6 | Frame-busting in JS (`frame-ancestors` non vale in un meta su GitHub Pages, decisione D8); poi CSP senza `'unsafe-inline'` |
| U-047 (+G2A-09, G2A-16) | Errori dei servizi esterni ingoiati (ntfy, specchio, indice, copia del codice); «Verifica le citazioni» dell'ospite mostra «google is not defined»; «Leggi Google Calendar» ignorato in silenzio senza Drive | F | media | CONF (G2A-09 da riverificare su *.localhost o https) | difetto v0.74.0 | `src/08-viste.ts:676-681,701,715`; `src/06-notifiche.ts:103,127-129`; `src/06-gcal.ts:94`; `src/su-richiesta/07-bibliotecapagina.ts:166`; `src/su-richiesta/07-centroui.ts:105-110,721`; `src/07-pianiai.ts:174-181`; `src/06-gcal.ts:143-147` | S | R16 | Servizi che restituiscono `{ok, fallite, motivo}` e messaggi veri; senza Drive aprire il selettore di file e spegnere la casella Google con «Collega Google per usarla» |
| U-048 | Scritture concorrenti sullo stesso record: vince l'ultimo (due editor, due schede, due dispositivi) | F+A | media | CONF | sincronizzazione; perdita dati | `src/03-modello.ts:133-150,247-262`; `src/07-appunti.ts:189-190` | L | R4 | Subito `BroadcastChannel('imc')` (S); registro degli editor e copia di conflitto (L) |
| U-050 | PDF locali: il libro compare su tutti i dispositivi con l'etichetta falsa «Su questo dispositivo» | A | media | CONF | sincronizzazione | `src/su-richiesta/07-biblioteca.ts:1-7,46-51`; `src/07-studio.ts:365` | M | R7 | Etichetta calcolata da `PdfCache.presente` (come la scheda File) e azione «Carica su Drive» |
| U-051 | PDF di Drive senza versione: lettore vecchio, doppio download, pagine non contate | F | media | CONF | sincronizzazione; prestazioni | `src/06-drive.ts:441`; `src/su-richiesta/07-bibliotecaui.ts:91`; `src/su-richiesta/07-lettore.ts:28`; `src/su-richiesta/07-biblioteca.ts:51` | M | R7 | `modifiedTime` come `versione` del PdfLibro, `Biblioteca.file` via `PdfCache.prendi`: una sola chiave di cache |
| U-052 (+G2A-05) | Una decina di selettori di libri con filtri propri; FontiStudio aggira la Biblioteca; tre editor della mappa delle pagine, e «Conferma la mappa» sostituisce la misura con una sola ancora (poi il Centro la cancella) | F+A | media | CONF-CODICE (G2A-05 visto, da riverificare su *.localhost o https) | doppione/archivio unico; perdita dati | `src/su-richiesta/07-crea.ts:29`; `src/su-richiesta/07-fontistudioui.ts:123-142`; filtri in `src/07-pianiai.ts:65`, `src/07-creaquiz.ts:344`, `src/su-richiesta/07-quizpiano.ts:14`; mappa: `src/su-richiesta/07-fontiindiceui.ts:57-62`, `src/su-richiesta/07-centro.ts:396-422`, `src/su-richiesta/07-biblioteca.ts:77-87` | L | R10 | Passo S: FontiStudioUI chiama `BibliotecaUI.daDispositivo`; poi `Biblioteca.scegli()`; per la mappa una sola `Biblioteca.fissaPagina(libro, pdf, stampata)` (misura + ancore) usata da FontiIndiceUI, Biblioteca e Centro |
| U-053 | Import (.ics, backup, .imcpack) solo dal dispositivo; `scegliFile` non si risolve se si annulla | F+A | media | CONF-CODICE | doppione/archivio unico | `src/08-viste.ts:487,524,660,691`; `src/07-dominio.ts:295-306,394` | M | R10 | Helper unico `scegliFileOvunque({accept, multi})` «Dispositivo · Drive» |
| U-054 | La data d'esame del piano AI non è un esame (Oggi, Esami, ritenzione) | F+A | media | CONF | doppione/archivio unico | `src/07-pianiai.ts:71,138,186`; `src/07-studiaora.ts:62`; `src/07-memoria.ts:35` | M | R9 | Riparo S: `esamiNoti()` aggiunge `vincoliAI.dataTarget` e `Ripassi.ritenzione` usa `esamiNoti()`; poi selettore `esameId` (M) |
| U-055 | «Ripassa» conta cose diverse in Oggi, Studio e notifiche | F+A | media | CONF | doppione/archivio unico | `src/06-notifiche.ts:75-77`; `src/07-coda.ts:103`; `src/07-studio.ts:531` | M | R9 | Notifica con `CodaRipasso.conta(k)`; tab rinominato «Flashcard» o con la stessa coda in cima |
| U-056 | Riga di studio: 24 «Inizia», 142 «Quiz», 96 «Timer» nell'Agenda a 360; tocco morto sulle voci AI | F+G | media | CONF | regola ⭐ menu; doppione/archivio unico | `src/07-studio.ts:473-476,651,655-657`; `src/su-richiesta/07-calpilota.ts:21-37` | M | R9 (R12) | Un `tendina()` per riga alla fonte in `rigaStudio` (il ⋯ di CalPilota funziona già) |
| U-057 | Voci del piano AI: ora e durata ripetute, date ISO e codici nelle etichette | F+G | media | CONF | grafica | `src/07-studio.ts:472,487-489`; `src/07-pianiai.ts:186` | S | R9 | ✅ 08/12: `sottoVoce` (ora e durata una volta), `Studio.nomeVoce`/`sigla`/`etichetta` senza codici, titolo «entro 29 dic» con migrazione |
| U-058 | Andare a Studio non azzera la sotto-vista: «In ritardo» apre il posto sbagliato | F+A | media | CONF | difetto v0.74.0 | `src/07-studio.ts:503`; `src/su-richiesta/07-oggipilota.ts:13`; `src/08-lungo.ts:61` | S | R9 | `vaiStudio(vista)` globale; pilota: `studio('piano')` |
| U-059 | Note (Altro) e Appunti: due archivi di testo libero | A | media | CONF-CODICE | doppione/archivio unico | `src/05-editor.ts:240-289` (voce «Nota» :285); `src/08-viste.ts:415-438,446,454` | L | R17 | Passo S: «Nota» → `apriAppunto()`; poi migrazione idempotente sul modello N1 (`07-appunti.ts:156-166`) (decisione D10) |
| U-060 | Promemoria creato da Oggi › ＋ senza scadenza, assente in Oggi | F | media | CONF | doppione/archivio unico; difetto v0.74.0 | `src/05-editor.ts:288`; `src/08-viste.ts:122-126,387-389`; `src/07-rapido.ts:134` | S | R17 | Passare `oggi()` quando `UI.scheda==='oggi'` |
| U-061 | Cerca: «Nessun risultato» sotto i risultati; non trova libri, carte, impostazioni | F+A | media | CONF | doppione/archivio unico; difetto v0.74.0 | `src/08-viste.ts:452,459,561-566`; `src/su-richiesta/07-preparazione.ts:263-277` | M | R10 | Passo S: togliere il `vuoto` all'arrivo di `Preparazione.cerca`, parole in `PAROLE_ALTRO`; poi registro delle fonti (M) |
| U-062 | L'assistente non conosce la Biblioteca | A | media | CONF | doppione/archivio unico | `src/07-assistente.ts:25-28,91-92`; `src/07-locale.ts:128` | S | R11 | `biblioteca` in VISTE e prompt generato da `Object.keys(VISTE)` |
| U-063 | L'aggiunta rapida unisce due richieste in un solo promemoria | F | media | CONF | difetto v0.74.0 | `src/07-rapido.ts:134`; `src/07-assistente.ts:170-175` | S | R17 | In `eRapida`: se `Locale.capisci(f).length > 1` restituire false |
| U-066 | Un evento che finisce alle 00:00 compare il giorno dopo ma non in Oggi | F | media | CONF | difetto v0.74.0 | `src/03-modello.ts:370,377,396` | S | R14 | `fine > da` (con `inizio >= da`) a `:370` e `:377` |
| U-067 | Avvisi: «tocca per annullare» solo al tocco e anche a quiz chiuso, massimo 2, regione live tardiva | F | media | CONF | accessibilità; difetto v0.74.0 | `src/04-componenti.ts:102-113`; `src/07-quizapp.ts:234,486-488`; `src/09-main.ts:235-243` | S | R16 | Usare il parametro `azioni` già esistente (vero `<button>`) nei ~15 `alTocco`; `#avvisi role=status` all'avvio; togliere `toastAnnulla` alla chiusura del visore |
| U-068 | Regola ⭐ violata in Altro: Aspetto 33 input, Studio e AI 17, Calendario 15 | A+G | media | CONF | regola ⭐ menu | `src/08-viste.ts:529-531,658-734`; `src/su-richiesta/07-setpilota.ts:15-18` | L | R12 | `data-sezione` sulle card al posto del testo dei titoli (S), poi SetPilota predefinito (decisione D3) |
| U-069 | Regola ⭐ violata negli Appunti: barra penna 20 pulsanti fino a x=896, barra testo 7 | G | media | CONF | regola ⭐ menu | `src/07-mano.ts:633-687`; `src/07-appunti.ts:230-243` | M | R12 | AppuntiPilota predefinito (D3) |
| U-070 | Settimana a 360: 6 eventi sovrapposti larghi 13 px | G | media | CONF | grafica; accessibilità | `src/08-viste.ts:294-311,324-330` | M | R14 | `maxCol` (2 a 360 px) in `impagina` con il `+N` (`cl-piu`) del pilota |
| U-071 | Aiuti e «?» irraggiungibili fuori da Oggi e Studio | F | media | CONF | regola ⭐ menu | `src/09-main.ts:145,160`; `src/su-richiesta/07-aiuti.ts:16-20` | S | R12 (R18) | Condizione `ELENCO.some(a => a.dove.includes(UI.scheda))`; voci `dove:['cal']` per i gesti |
| U-073 (+G2B-10) | 13 ingressi e 3 motori per i quiz; Prova a freddo e Simulazione chiedono Google anche con domande locali; nella sessione la Prova a freddo non si spunta mai da sola | F+A | media | CONF | doppione/archivio unico | `src/07-freddo.ts:36`; `src/07-simulazioni.ts:39`; `src/07-studio.ts:320`; `src/su-richiesta/07-studiaoraui.ts:175-193` | L | R8 | Passo 1 (S–M): Prova a freddo con `QuizApp.apri(…, {modo:'esame'})` se `Banca` ha le domande; Simulazione con `ComponiQuiz` |
| U-074 (+G2B-07) | Ingressi duplicati per generare quiz: l'Automatica senza libri apre il vecchio modulo da 16 campi; il modulo leggero ha 22 controlli, prompt solo per Gemini, la clipboard negata sovrascrive il testo incollato, materia «Studio» | F | media | CONF | doppione/archivio unico; regola ⭐ menu | `src/su-richiesta/07-crea.ts:36,64`; `src/07-creaquiz.ts:251`; `src/su-richiesta/07-codaquizui.ts:349`; `src/su-richiesta/07-quizpiano.ts:78,92`; `src/07-creaquiz.ts:493-600,553,570` | M | R8 (R12) | Automatica senza libri → «Aggiungi PDF» di QuizPiano (S); poi ritiro di `CreaQuiz.nuovo`; nel frattempo: prompt in un foglio separato se la clipboard fallisce, azioni secondarie in `tendina()`, prompt per il fornitore di `profiloai`, conferma su «Svuota» |
| U-075 (+G2A-07) | Formati JSON dei quiz non condivisi: l'export della coda non si reimporta; le domande del Centro (4 opzioni) non si correggono con «Modifica», che ne vuole 5 | F+A | media | CONF | doppione/archivio unico; pulizia codice | `src/su-richiesta/07-codaquizui.ts:8-11`; `src/07-importadrive.ts:174`; `src/07-creaquiz.ts:33,83-88,495`; `src/07-aigen.ts:16`; `src/07-appunti.ts:251`; `src/07-quizapp.ts:723-727`; `src/su-richiesta/07-diagnosiquiz.ts:86` | M | R8 | Passo S: esportare con `CodaQuizQualita.pacchetto(l)` e nascondere «Importa» quando c'è ✗; poi validatore unico; per le multiple 4 o 5 opzioni ammesse anche nell'editor |
| U-076 | HUD di «Prepara i quiz»: «Pronti» con unità non generate, testi non veri | F | media | CONF | difetto v0.74.0 | `src/su-richiesta/07-codaquizui.ts:55,59,73,76,319` | M | R19 | `tot` = somma delle quantità per le unità spuntate; «Genera le N mancanti»; testo in base a `l.input?.fonti.length` |
| U-077 | «Quiz da rifare» fantasma dopo «Modifica» di una domanda | F | media | CONF | difetto v0.74.0 | `src/07-quizrifare.ts:13,18,49`; `src/07-creaquiz.ts:208` | M | R8 | Subito (S): in «Modifica» spostare o azzerare la statq; controllo di esistenza in `dovute()` (M) |
| U-078 | «Chiudi» del quiz porta a «Quiz creati in app» | F | media | CONF | difetto v0.74.0 | `src/07-creaquiz.ts:244`; `src/su-richiesta/07-quizpiano.ts:88` | S | R8 | Parametro `chiudi?` in `apri(r, chiudi?)` passato ad `avviaTentativo` |
| U-079 | «Riduci il tempo» mette in pausa la sessione; Annulla non riprende | F | media | CONF | difetto v0.74.0 | `src/su-richiesta/07-sessionestudioui.ts:170` | S | singolo | Pausa solo dentro `salva()`, non all'apertura del foglio |
| U-082 | Stesso quiz per tutti i livelli dell'unità (L1–L4 e ripassi) | A | media | CONF-CODICE | doppione/archivio unico | `src/su-richiesta/07-quizpiano.ts:83,88` | M | R8 | Passo S: per ripassi e livelli successivi proporre le domande non viste o sbagliate (come `07-componiquiz.ts:80`); `bloomLevel` dopo D5 |
| U-084 | La pillola d'errore della generazione ignora le domande già pronte | F | media | CONF | difetto v0.74.0 | `src/su-richiesta/07-cervelloquiz.ts:230`; `src/07-creaquiz.ts:425-432,458` | S | R19 | Nel catch, se il record ha domande: «7/10 pronte · 3 non riuscite — Apri / Riprova» |
| U-085 | Foglio della coda: Step/Microstep visibili anche col piano (`hidden` battuto da `display:flex`) | F+G | media | CONF | regola ⭐ menu; difetto v0.74.0 | `src/su-richiesta/07-codaquizui.ts:117,126`; `public/style.css:193` | S | R19 | `.chips[hidden]{display:none}`; valutare `[hidden]{display:none!important}` globale dopo prova su tutte le schermate |
| U-086 | Quiz creato da un capitolo intitolato col nome del libro | F | media | CONF | difetto v0.74.0 | `src/su-richiesta/07-quizpiano.ts:66,168,170`; `src/07-creaquiz.ts:435` | S | R8 | In `conferma(f)`: `c.libro && !c.p ? f.titolo : c.t` per argomento e titolo (anche in `leggero`) |
| U-088 | Annulla/Ripeti non funzionano nel testo dopo i pulsanti della barra | F | media | CONF | difetto v0.74.0 | `src/07-appunti.ts:226,229` (assegnazioni dirette a 208, 234, 245, 259, 296, 304) | M | singolo | `execCommand('insertText')` per `inserisci`/`aCapo` (S); pila propria ↶/↷ per le assegnazioni (M) |
| U-089 | Carte spazzatura: modelli che diventano carte, proposte locali sgrammaticate, «a::b» ignorato | F | media | CONF | difetto v0.74.0 | `src/07-locale.ts:97-110`; `src/07-appunti.ts:27,451,539-546` | M | R17 | Segnaposto dei modelli come «domanda :: » (risposta vuota); escludere righe con `{{` e frasi Perché/Come; accettare `::` senza spazi |
| U-091 | Con Drive collegato «Salvare su Drive?» a ogni chiusura finché si rifiuta | F | media | PARZ | difetto v0.74.0 | `src/07-appunti.ts:180,192` | S | R2 | Ricordare il «no» (per appunto o globale «Sempre/Mai/Chiedi») |
| U-092 | Ripasso degli appunti senza tetto giornaliero, doppio con le carte | F+A | media | CONF-CODICE | doppione/archivio unico | `src/07-appunti.ts:34-49,109-123`; `src/07-coda.ts:52-58,125` | M | R17 | Tetto giornaliero (S) separabile dall'unificazione sezioni/carte (M) |
| U-093 | Allegati (📎, anche dalla Biblioteca) solo in modo «A mano» | F | media | CONF | doppione/archivio unico | `src/07-appunti.ts:298,313` | M | R10 | 📎 nella barra del modo testo con `daBiblioteca()` e testo estratto dei PDF, senza cambiare modo |
| U-094 | Reimportare un appunto da Drive sovrascrive le modifiche fatte nell'app | F | media | CONF-CODICE | perdita dati | `src/07-appunti.ts:69-71` | S | R4 | Se `a.updatedAt` è più recente di `fonte.agg`, salvare una copia «(conflitto)»; dialogo Tieni/Prendi/Entrambe dopo (M) |
| U-095 | Panoramica del libro senza azioni, con id e impronte; «Usato da» non cliccabile | F+G | media | CONF | doppione/archivio unico; grafica | `src/su-richiesta/07-bibliotecapagina.ts:123-132,223` | M | R10 | Azioni «Crea piano»/«Prepara i quiz»; titolo del piano da `contenuto.titolo`; id e impronta in un dettaglio |
| U-096 | «＋» della testata: in Biblioteca e Altro apre Evento; in Studio doppione di «Crea» | F+G | media | CONF | doppione/archivio unico | `src/09-main.ts:136,147,149`; `public/style.css:330-336`; `src/07-studio.ts:535` | S | R12 | In `nuovo`: `biblioteca` → aggiunta libro; nascondere ＋ in `altro` e `studio` |
| U-098 | Troppi primari pieni; due «Inizia» con lo stesso nome e azioni diverse | F+G | media | CONF | grafica; accessibilità | `src/07-studiaora.ts:37`; `src/07-coda.ts:126` | S | R13 | `aria-label` distinto e `.neutro` per l'«Inizia» di Ripassa (testo e stile: decisione D4) |
| U-101 | Stato vuoto: componente pronto mai usato, 4 implementazioni, pulsante pieno disattivato | A+G | media | CONF | grafica; doppione/archivio unico | `public/style.css:1154-1159`; `src/08-viste.ts:84` | M | R13 | `statoVuoto({titolo,testo,azione})` con `vuoto()` come alias; in Ripassa «＋ Nuovo mazzo» pieno al posto del disattivato |
| U-102 | Bersagli piccoli: chip della fascia 38×15, spunte 26, caselle 20 | F+G | media | CONF | accessibilità | `public/style.css:191,196,206,228`; `src/07-studio.ts:650` | S | R13 | `.spunta::before { inset: -9px }` (bersaglio 44, disegno 26); `min-height: 24px` su `.mese-chip` nella fascia (soglie: D9) |
| U-103 | Layout largo: iPad verticale e PC in una colonna da telefono | G | media | CONF | grafica | `public/style.css:142,330-340` | L | R13 | Tappa S: `max-width` di «Inizia» e barra laterale da 744 px; poi griglia a 2 colonne (L) |
| U-104 | Quiz a 360: testata spezzata, una sola risposta visibile, «Avanti» fuori schermo, avviso vecchio che resta | G | media | CONF | grafica | `src/07-quizapp.ts:407-426`; `src/su-richiesta/07-risultatoquiz.ts:9-10` | M | R13 | Layout D3; chiudere l'avviso «Prima dimmi…» quando arriva certezza o risposta |
| U-105 | Aspetto: due interruttori «in prova» con archivi diversi; 8 controlli visibili | A+G | media | CONF | doppione/archivio unico; regola ⭐ menu | `src/08-viste.ts:576-577,634-635` | S | R12 | Un solo «Aspetto in prova» con una preferenza nel record; Modalità esame fuori dallo Stile |
| U-106 | Campi e interruttori senza nome accessibile (orari dell'evento, chiavi, colori della penna) | F+G | media | CONF | accessibilità | `src/04-componenti.ts:116-119`; `src/05-editor.ts:57-58`; `src/07-ia.ts:646,698`; `src/07-mano.ts:647` | S | R13 | In `riga()`: `aria-label` = etichetta + « (ora)» dal secondo controllo; `aria-label` sui campi chiave |
| U-107 | Stato selezionato o premuto non esposto (tab del calendario, chip della certezza) | F+A+G | media | CONF | accessibilità | `src/08-viste.ts:222-223,410`; `src/07-quizapp.ts:415-416` | S | R13 | `aria-selected` in 2 punti e `aria-pressed` nella certezza; componente `segmenti()` dopo (M) |
| U-108 | Spunte «fatto» senza Annulla; sui ricorrenti un tocco sposta la scadenza senza ritorno | F | media | CONF | accessibilità; perdita dati | `src/08-viste.ts:70-77`; `src/03-modello.ts:418-433`; `src/07-studio.ts:650` | S | R16 | Avviso «Fatto · Annulla» che ripristina la scadenza; nome dinamico per la voce del piano |
| U-109 | Indicatore di fuoco a 2,89:1 nel tema scuro | G | media | CONF | accessibilità | `public/style.css:126,181,307,986,988` | S | R13 | Outline e bordo a fuoco su `--accento-testo` |
| U-110 | `content-visibility:auto` lascia 83 voci dell'Agenda su 107 senza nome | F | media | CONF | accessibilità | `public/style.css:942` | S | R3 | Regola spostata su `.agenda-giorno` dopo l'accorciamento dell'Agenda (C1 sciolta) |
| U-111 | Campi di testo e select senza bordo visibile (1,14:1) | G | media | CONF | accessibilità | `public/style.css:179` | S | R13 | Bordo con `color-mix` ≥ 3:1 |
| U-112 | La suite controlla i token, non i colori computati; mancano test di fuoco per visore, foglio, tendina | A | media | PARZ | test; accessibilità | `CONSTRAINTS.md:70`; `test/aspetto.py:18-23` | M | R15 | Promuovere `X3/audit.js` a `test/a11y.py` (contrasto computato, nomi, bersagli, fuoco nei modali) |
| U-113 | Chiavi AI: tre interfacce, cinque «Prova», «Google non accetta la chiave» quando manca la rete | F+A | media | CONF | doppione/archivio unico | `src/07-ia.ts:645-721`; `src/07-spiegazioni.ts:191-220` | M | R16 | Minimo (S): `campoGemini.prova` → `provaFornitore('gemini')`; poi `campoChiave(p)` unico |
| U-114 | Il campione blu #2f6bea non cambia colore (migrazione voluta); nessun campione attivo | F | media | CONF | difetto v0.74.0 | `src/08-viste.ts:584,622` (non toccare `src/09-main.ts:38`) | S | R12 | Togliere #2f6bea da `ACCENTI` e portare il preset «Predefinito» a #0f6e78 |
| U-115 | Interruttori «Promemoria» e «Note» in «Sezioni nella barra» senza effetto | F | media | CONF | difetto v0.74.0 | `src/08-viste.ts:617-618,624`; `src/09-main.ts:120-123` | S | R12 | Togliere le due righe e `note` da `PRESET_BASE.Minimal` |
| U-116 | «Sincronizza ora» apre il login Google invece di sincronizzare | F | media | CONF | sincronizzazione | `src/08-viste.ts:512` (logica giusta in `src/08-lungo.ts:84`) | S | R5 | Riusare `Drive.collegato ? sincronizza(false) : login()` di `08-lungo.ts:84` |
| U-120 (+X6-16) | `prestazioni.py` instabile e con un carico che non contiene i dati che rallentano | A | media | CONF | test; prestazioni | `test/prestazioni.py:18,21-27,31-34,44` | M | R15 | Mediana di 5 e tetti relativi (S), poi carico con appunti, ricorrenti, piano AI e carte (M) |
| U-121 | Infrastruttura E2E fragile: porte fisse, 491 attese fisse, rete esterna aperta | A | media | CONF | test | `test/generatori.py:4-9,16,27`; `test/sync.py:98,108` | L | R15 | `test/comune.py` (porta 0, rete chiusa, `ok()`) (S), poi migrazione graduale |
| U-122 | Asserzioni deboli o sempre vere | A | media | CONF-CODICE | test | `test/fase4.py:63-66`; `test/carte.py:65,76,112`; `test/memoria.py:51,79`; `test/collaudo_filiera.py:284`; `test/importadrive.py:76`; `07-SUITE-TEST-FUNZIONALI-E-REGRESSIONE.mjs:42-45,374,999-1002` (alla radice) | M | R15 | Asserzioni esatte; prima l'avviso di tsc dentro un `catch` |
| U-123 | 48–52 E2E dipendono dai pacchetti di studio veri (e dalla modalità proprietario su 127.0.0.1) | A | media | CONF-CODICE | test | `test/fase4.py:102` e altri 47 | L | R15 | Fixture sintetiche servite con `route('**/studio/*.json')` |
| U-124 (+X6-06) | Nessun bus d'eventi; con Drive collegato un tocco fa 2 ridisegni completi nello stesso compito | F+A | media | CONF-CODICE (X6-06) | sincronizzazione; prestazioni | `src/03-modello.ts:144-150,230-234`; `src/06-drive.ts:92,343-348`; `src/09-main.ts:277`; `src/04-componenti.ts:38-60` | M | R4 | Subito (S): il listener di Drive aggiorna solo `.sync-ind` e `cambia` non avvisa se lo stato è uguale; poi `Eventi` tipizzato |
| U-147 (+X6-02, X6-08) | Serie ricorrenti srotolate dall'inizio: Oggi 224 → 102 ms coi dati grandi; long task all'avvio | A | media | CONF (X6-02) | prestazioni | `src/03-modello.ts:320-360,364-383,386-393`; `src/09-main.ts:268-297` | S | R22 | Far partire la serie vicino a `da` (escludendo `count` o calcolando `emesse`); `controllaAvvisi`/`Notifiche.programma` dopo il primo disegno |
| U-180 (X6-01) | Service worker «rete prima»: l'avvio a caldo non usa la cache (4G −0,3 s, lie-fi −6 s) | A | media | PARZ | prestazioni | `public/sw.js:43-45` | S | R21 | Cache-first dentro la versione con precache completo generato da `build.mjs` e banner «Aggiorna» evidente (D2) |
| U-181 (X6-03, X6-04, X6-21, X6-23) | Calcoli derivati senza memo per versione: appunti ri-analizzati, mazzi riordinati, Cerca che normalizza a ogni tasto, memo invalidati da ogni salvataggio | A | media | CONF (X6-03) | prestazioni | `src/07-appunti.ts:96-108,119-123,377`; `src/07-coda.ts:50-53`; `src/07-carte.ts:29`; `src/08-viste.ts:442-459`; `src/03-modello.ts:199-205,230`; `src/07-studio.ts:109-112,215` | M | R22 | Memo per `Stato.ver` **e** per giorno (`oggiK`) per appunti e mazzi (S); debounce di Cerca (S); versione per tipo (M) |
| U-182 (X6-12) | La sync Drive scarica e ricarica tutto `dati.json` a ogni modifica | A | media | CONF-CODICE | prestazioni; sincronizzazione | `src/06-drive.ts:287-318,343-348` | S | R22 | Se `firmaDati` è uguale all'ultimo sync saltare download e unione e caricare solo se ci sono `updatedAt > ultimoSync`; sync a delta (L) dopo |
| U-185 (G2A-01) | Questionario del piano AI: 3 risposte su 6 e il blocco «🎯 3 domande» non cambiano il piano (11 varianti, piano identico); avviso falso dei «micro-blocchi da 35 minuti» | F+A | media | CONF (G2A, da riverificare su *.localhost o https) | difetto v0.74.0 | `src/07-pianiai.ts:153`; `src/07-pianificatore.ts:333-337,546-548,568-584,704` | M | R9 | Decisione D19: collegare (cronotipo → `allocaGiornata`, BRAC → `pezzi(…, bio.bloccoMin)`, `w_faded`) o togliere le domande inutili; in ogni caso avviso dei 35 minuti vero; E2E «due profili → piani diversi» |
| U-186 (G2A-02) | Chi studia la sera non crea il piano: fascia tagliata alle 21:30 senza avviso; il rimedio «Aggiungi minuti» alza le ore e non le finestre (ciclo senza uscita) | F | media | CONF (G2A, da riverificare su *.localhost o https) | difetto v0.74.0 | `src/07-pianificatore.ts:115,180,258-259`; `src/07-pianiai.ts:162` | S | R9 | Limite serale come preferenza (predefinita 21:30, fino a 24:00) e detto sotto «Alle»; rimedio che allunga la fascia o non viene proposto quando il limite è la fascia |
| U-188 (G2A-04) | Wizard del piano: le domande del questionario escono dal foglio (menu a x = 396–634 a 360 px) e «Avanzate» mostra 15 impostazioni senza aiuto | G | media | CONF (G2A, da riverificare su *.localhost o https) | regola ⭐ menu; grafica; accessibilità | `public/style.css:295`; `src/07-pianiai.ts:211-218`; `src/su-richiesta/07-aiuti.ts` | S | R12 | Questionario in un `foglio()` a parte, voce `paiavanzate` in `ELENCO`; `.riga-eti { flex: 0 1 auto; min-width: 0; white-space: normal }`; test `scrollWidth <= clientWidth` a 360 |
| U-189 (G2A-06) | «📏 Misura pagine» del Centro crea in Biblioteca libri fantasma («Solo metadati», «1 file su Drive» falso), anche se il Centro viene annullato | F+A | media | CONF (G2A, da riverificare su *.localhost o https) | doppione/archivio unico; difetto v0.74.0 | `src/su-richiesta/07-strumentiquiz.ts:192-198,225-231`; `src/su-richiesta/07-centro.ts:343-356`; `src/su-richiesta/07-bibliotecapagina.ts:19` | M | R10 | Misura via `BibliotecaUI.daDispositivo` (PDF vero con id e versione) o in memoria fino a «Avanti»; mai un `libro` senza file né materia; PDF senza id = «non salvato», non «su Drive» |
| U-193 (G2B-02) | Sessione di studio: la seconda pausa non parte (tutte le pause hanno la stessa chiave) | F | media | CONF (G2B) | difetto v0.74.0 | `src/su-richiesta/07-sessionestudio.ts:4`; `src/su-richiesta/07-sessionestudioui.ts:126-127` | S | singolo | Chiave unica per pausa (indice o uid); test delle transizioni con 2 pause |
| U-194 (G2B-04) | Da ospite con il piano vuoto «Studia ora» avvia 50 minuti di solo «Richiamo finale» | F | media | CONF (G2B) | difetto v0.74.0 | `src/su-richiesta/07-sessionestudioui.ts:292-294` | S | R9 | Contare solo le voci di studio; se zero, stato vuoto con «Crea un piano» / «Scegli un capitolo dalla Biblioteca» |
| U-195 (G2B-05) | Calcolatrice del quiz a 360 px: la riga del tasto «=» è fuori schermo e il pannello copre la domanda | G | media | CONF (G2B) | grafica | `src/su-richiesta/07-quizsessione.ts:132-150`; `src/su-richiesta/07-calcolatrice.ts:77-90` | S | R13 | Su schermi bassi foglio a tutta altezza, display in alto e righe da 44 px; funzioni scientifiche al posto dei tasti base |
| U-196 (G2B-06) | Calcolatrice: «±» su un risultato esponenziale dà un numero sbagliato senza errore; «%» diverso dalle calcolatrici comuni | F | media | CONF (G2B) | difetto v0.74.0 | `src/su-richiesta/07-calcolatrice.ts:20,57-60` | S | singolo | `ultimoNumero` con mantissa ed esponente (o «±» sul risultato); convenzione di «%» dichiarata (D20); test Node |
| U-202 (G2B-14) | Biblioteca: Annulla o Esc sulla domanda di versione crea un libro doppione «Titolo (2)» | F | media | CONF (G2B) | doppione/archivio unico; difetto v0.74.0 | `src/su-richiesta/07-bibliotecaui.ts:71` | S | R10 | Tre esiti distinti, Annulla non aggiunge nulla; E2E del flusso di versione |
| U-204 (G2B-16) | Nuova versione di un PDF: indice e mappa delle pagine della vecchia restano e piano, QuizPiano e lettore li usano | F+A | media | CONF (G2B) | perdita dati; difetto v0.74.0 | `src/su-richiesta/07-biblioteca.ts:36-44`; `src/su-richiesta/07-bibliotecaui.ts:71`; `src/su-richiesta/07-quizpiano.ts:26,125`; `src/su-richiesta/07-lettore.ts:38,62`; `src/su-richiesta/07-centroui.ts:84` | M | R10 | Mappa marcata «da ricontrollare» con la firma della versione, mostrata nel dettaglio e nel wizard; consumatori con il controllo del Centro (`versionePdf`) |
| K-03 | Promemoria degli eventi spostati dal «silenzio» dopo l'inizio dell'evento, con testo falso | F | media | CONF (critico) | difetto v0.74.0 | `src/06-notifiche.ts:56,62` | S | R14 | Per gli eventi anticipare all'inizio del silenzio o scartare; testo assoluto «alle 07:00» |
| K-04 | Spegnere le notifiche o rigenerare il codice non ferma quelle già programmate (fino a 72 h) | F | media | CONF (critico) | difetto v0.74.0; sicurezza | `src/08-viste.ts:705,716`; `src/06-notifiche.ts:100,135-138` | S | R14 | Prima di spegnere o rigenerare mandare la sostituzione «✕ Annullato» per ogni registro futuro; correggere il testo |
| K-06 | Tabelle: reimportare lo stesso CSV o Google Sheet raddoppia le righe | F | media | CONF (critico) | difetto v0.74.0 | `src/07-tabelle.ts:52-72,110,180,199` | S | singolo | Sheet: sostituire le righe con la stessa `origine`; CSV: «Aggiungi / Sostituisci / Aggiorna per prima colonna» |
| K-07 | Tabelle: archivio parallelo (modello «Studio» con materie fisse) che compare solo nel Mese | F+A | media | CONF (critico) | doppione/archivio unico | `src/07-tabelle.ts:94,209`; `src/08-viste.ts:157,288`; `src/03-modello.ts:126` | M | R11 | Tabella di allineamento all'utente (D13): righe datate in Agenda/Giorno/Settimana o testo corretto; modello «Studio» via; colonna Materia dal selettore unico |
| K-08 (+G2A-11) | Editor del corso: Invio su «+ Materia» crea materie orfane, la rinomina non aggiorna il record, `nuovoCodice` duplica i codici; anche il wizard del piano crea la materia a un tentativo annullato e salva un profilo di salute mai compilato (famiglia K-18) | F+A | media | CONF (critico) | doppione/archivio unico | `src/07-extra.ts:290,298-299,307`; `src/07-pianiai.ts:70,151` | S | R10 | Creare o riusare la materia solo al salvataggio con `materiaPerNome`; la rinomina aggiorna anche il record `materia`; salvare il profilo solo se l'utente ha cambiato una risposta |
| K-09 | Service worker: versioni di app e chunk mescolate prima di «Aggiorna»; un chunk mancante eseguito come HTML | A | media | CONF (critico) | difetto v0.74.0 | `public/sw.js:35,43-45`; `src/07-sezionispiegazione.ts:20-27` | M | R21 | `salva` solo per `/studio/`; ripiego su `index.html` solo per `mode === 'navigate'`; `caricaChunk` rifiuta se dopo `onload` `!pronto()` |
| K-10 | Liste troncate: Errori oltre 60 e carte oltre 200 irraggiungibili | F | media | CONF (critico) | difetto v0.74.0 | `src/07-domande.ts:71,94`; `src/07-carte.ts:446-450` | S | singolo | «Mostra altre N» ripetibile e filtro di testo nel mazzo |
| K-11 | Primo avvio da ospite: la configurazione finisce nel Centro di creazione, Oggi indica un altro percorso | F | media | CONF (critico) | doppione/archivio unico | `src/07-dominio.ts:369`; `src/08-viste.ts:181-182` | S | singolo | Dopo «Completa» aprire il passo 1 della guida (Biblioteca) o «Cosa vuoi fare adesso?» con le 3 voci |
| K-12 | Tutte le prove e gli E2E girano come «proprietario senza account» su 127.0.0.1, che in produzione non esiste | A | media | CONF (critico) | test | `src/06-drive.ts:398`; `src/07-dominio.ts:321`; `src/07-studio.ts:135`; `src/07-creaquiz.ts:324`; `src/su-richiesta/07-centroui.ts:567` | S | R15 | Ruolo di prova esplicito `?ruolo=owner/ospite` fuori produzione; suite «host di produzione» con `--host-resolver-rules` |

### 1.3 Gravità bassa (92)

| ID | Titolo | Liv. | Gravità | Verdetto | Categoria | file:riga | Effort | Intervento | Correzione consigliata |
|---|---|---|---|---|---|---|---|---|---|
| U-041 | «Strict Privacy» inerte: nessun fornitore marcato, casella che non compare | F+A | bassa | PARZ | sicurezza | `src/07-ia.ts:192,229-236,486,717` | S | R6 | `gemini: { trainsOnFreeTier: true }`: la casella compare da sola (decisione D6) |
| U-042 | Funzioni Drive che firmano le chiamate esposte sull'oggetto globale | A | bassa | PARZ | sicurezza | `src/06-drive.ts:21,394` | M | R6 | Difesa vera: R6 (XSS, CSP); lo scope `drive.readonly` è voluto (D7) |
| U-043 | OCR da jsDelivr senza SRI; worker, wasm e lingue scaricati da Tesseract | A | bassa | PARZ | sicurezza | `src/su-richiesta/07-ocrpdf.ts:9,33-38` | M | R6 | Ospitare tesseract, worker, core e lingue in `lib/` come pdf.js |
| U-044 | Chiavi AI in campi `type=text`; testo della card in contrasto con la copia su Drive | F+A | bassa | PARZ | sicurezza | `src/07-ia.ts:44-71`; `src/07-spiegazioni.ts:44-52,192,213` | S | R6 | Campi `password` e testo della card corretto (il consenso al plurale c'è già) |
| U-049 (+X6-15) | Il SW cancella `imc-testo-pdf` a ogni aggiornamento; elenco `FILE` scritto a mano | F+A | bassa | PARZ | prestazioni; pulizia codice | `public/sw.js:3,22` | S | R21 | Prefisso conservato `imc-dati-*`; `FILE` generato da `build.mjs` con esclusioni esplicite |
| U-064 | «Chiudi la giornata» spenta di base (scelta v0.60) ma citata nella notifica serale | A | bassa | PARZ | difetto v0.74.0 | `src/03-modello.ts:126`; `src/06-notifiche.ts:78`; `src/08-viste.ts:622` | S | R12 | Togliere «Poi chiudi la giornata…» quando il riquadro è nascosto |
| U-072 | Testi che rimandano a interfacce sparite; «[object Object] carte» | F | bassa | PARZ | pulizia codice | `src/07-locale.ts:133-134`; `src/07-ia.ts:565,611,616,630`; `src/08-lungo.ts:68-71,98`; `src/su-richiesta/07-aiuti.ts:32`; `src/07-importadrive.ts:567`; `src/su-richiesta/07-preparazione.ts:16` | S | R18 | Unico bug vero: `Carte.conta(...)` è un oggetto, usare `.nuove + .ripasso`; i testi puntano agli id di `Aiuti.ELENCO` |
| U-080 | «⋯ Strumenti» del quiz apre 10 chip in linea; «Contrassegnate» doppione di «Rivedi dubbi» | A+G | bassa | PARZ | regola ⭐ menu | `src/su-richiesta/07-quizsessione.ts:62-72,159-180,310-311,351-352` | M | R12 | `foglio()` a gruppi o pannello sovrapposto; togliere «Contrassegnate» |
| U-081 | La carta comparativa mette la risposta giusta sul fronte (scelta dichiarata) | F | bassa | PARZ | difetto v0.74.0 | `src/su-richiesta/07-finequiz.ts:9,48` | S | singolo | Proposta di design (D12): fronte ««A» o «B»? Perché?» senza dire quale è giusta |
| U-083 | «Pagine lette» sale facendo un quiz (etichetta di una metrica di schede) | A | bassa | PARZ | difetto v0.74.0 | `src/07-cattura.ts:98`; `src/07-studio.ts:212,570,605` | S | R9 | ✅ 08/12: «pag. schede fatte» / «Pagine delle schede fatte»; la lettura vera resta nel visore delle fonti (scelta dell'utente) |
| U-087 | I lavori di «Verifica lettura» compaiono e girano nel foglio della coda | A | bassa | CONF | doppione/archivio unico | `src/su-richiesta/07-codaquizui.ts:226,261,284`; `src/su-richiesta/07-studioverificaui.ts:77` | S | R19 | Filtrare `!l.specifica.studioVerifica` e passare `soloLavori` ad `avanza` |
| U-090 | Editor appunti: «Lezione audio» in 3 posti, ✨ con due significati | F+G | bassa | CONF | doppione/archivio unico | `src/07-appunti.ts:234,235,255,312,314` | S | R12 | Una sola voce per azione e nomi distinti |
| U-097 | «Nascondi» e «Pausa del piano» fanno la stessa cosa | F | bassa | PARZ | doppione/archivio unico | `src/07-generatore.ts:296`; `src/07-pianiai.ts:279` | S | R12 | Per i piani AI solo la voce del menu; il pulsante resta per i piani `gen-*` |
| U-099 | Design system: `--ok` ridefinito nel quiz, `--ok-bg` mai usato, 156 hex, 145 `style:{}` | A | bassa | PARZ | pulizia codice; grafica | `public/style.css:36,55,281,631-632` | L | R13 | Passo S: togliere la ridefinizione di `--ok` in `.qz`; poi controllo automatico dei token |
| U-100 | Pulsanti: 58 aspetti, `.btn` in più regole che si sovrascrivono | A | bassa | PARZ | grafica; pulizia codice | `public/style.css:173,577-578,716,759,795` | M | R13 | Fondere `.btn` 173/716 e `:active` 578/759 (S), poi componente a 3 taglie (M) |
| U-117 | Account corrente letto in 3 modi e 26 punti (debito latente) | A | bassa | PARZ | sicurezza; pulizia codice | `src/03-modello.ts:229`; `src/su-richiesta/07-codaquiz.ts:154-159` | S | R5 | `Account.attuale()` unico |
| U-118 | Il quiz semplice carica ~121 KB gzip di strumenti avanzati; tipi centrali nel chunk del Centro | A | bassa | PARZ | prestazioni; pulizia codice | `src/su-richiesta/07-cervelloquiz.ts:319`; `src/07-sezionispiegazione.ts:43-45`; `build.mjs:69-75`; `src/su-richiesta/07-centro.ts:33-40` | M | R20 | Tipi in `03-modello.ts` (0 byte, S); chunk `coda-quiz.js` |
| U-119 (+X6-13, X6-14) | Chunk a 57–203 B dal tetto, `app.js` a 4,5 KB; caricamenti a cascata | A | bassa | PARZ | prestazioni; test | `test/prestazioni.py:49,51`; `build.mjs:24-60` | M | R20 | Tetti per gruppo, unire i chunk caricati insieme (Biblioteca, piloti), `Promise.all` sulle dipendenze; dividere `07-quizsessione.ts` |
| U-125 | Origine condivisa `cocco-glitch.github.io` | A | bassa | non verificato | sicurezza | `docs/MANUTENZIONE.md:6` | S | R6 | Documentare il rischio; dominio proprio se si sposta l'host (D8) |
| U-126 | `svgSicuro` lascia passare `<style>` | F | bassa | non verificato | sicurezza | `src/01-util.ts:126-143` | S | R6 | Aggiungere `style` ai nodi da togliere |
| U-127 | URL esterni non filtrati nei contenuti importati (`javascript:`, immagini traccianti) | F | bassa | non verificato | sicurezza | `src/07-quizapp.ts:357`; `src/07-tabelle.ts:147,202`; `src/07-carte.ts:244` | S | R6 | `urlSicuro()` comune in `01-util.ts` |
| U-128 | Titoli degli eventi in chiaro su ntfy.sh | A | bassa | non verificato | sicurezza | `src/06-notifiche.ts:91-97` | S | R6 | Categorie private accese di base |
| U-129 | Hash dell'email del proprietario senza sale | F | bassa | non verificato | sicurezza | `src/06-drive.ts:27-28` | S | R6 | Sale fisso dell'app nell'hash |
| U-130 | Email di persone reali nei test | A | bassa | non verificato | sicurezza; test | `test/zerotoken.py:73` | S | R15 | Email finte |
| U-131 | «Collega il tuo Google Drive» promesso a chiunque, ma l'app ammette 2 account | F | bassa | non verificato | sicurezza | `src/08-viste.ts:513`; `src/06-drive.ts:29,273-276` | S | R5 | Testo che dice chi può collegarsi |
| U-132 | Interni di PdfCache, coda e tipi per account ricopiati in Privacy e Biblioteca | A | bassa | non verificato | pulizia codice | `src/06-privacy.ts:54-57,65-70,124`; `src/su-richiesta/07-bibliotecaui.ts:96-103` | S | R7 | Costante `ARCHIVI` condivisa |
| U-133 (+K-16, G2A-15, G2B-18) | Codice mai eseguito ancora compilato: conservati, piano classico, revisione pagine, `comprimiImmagine`, `allocaGiornata`/`picchiCircadiani` del Pianificatore con commenti falsi, 6 funzioni in neuro, codaquizrunner, diagnosiquiz, masterprompt | A | bassa | non verificato (K-16, G2A-15, G2B-18 CONF-CODICE) | pulizia codice | `src/su-richiesta/07-conservati.ts`; `07-pianoclassico.ts`; `07-revisionepagine.ts`; `src/07-mediastore.ts:28-40`; `src/07-mano.ts:741-765`; `src/07-pianificatore.ts:1-3,21-22,551-560,568-584,765`; `src/07-neuro.ts:142`; `src/su-richiesta/07-codaquizrunner.ts:113`; `src/su-richiesta/07-diagnosiquiz.ts:175,256,297`; `src/su-richiesta/07-masterprompt.ts:78` | M | R20 | Togliere i moduli dismessi dal build; usare `comprimiImmagine` in `07-mano.ts` o toglierla (RevisionePagine: D11); il destino di `allocaGiornata` dipende da D19 |
| U-134 | Utility ricopiate: hash ×8, `norm` ×9, `esc` ×3 | A | bassa | non verificato | pulizia codice | `src/01-util.ts:98,149` | M | R20 | Utility in `01-util.ts` con calcolo identico dove forma id; misurare il peso di `app.js` prima |
| U-135 | Registrare un chunk richiede 5–6 modifiche a mano | A | bassa | non verificato | pulizia codice | `build.mjs:27-69,133`; `public/sw.js:4` | S | R20 | `chunks.json` unico da cui derivano build e `FILE` del SW |
| U-136 | File e funzioni con troppe responsabilità (`CentroUI.apri` 668 righe) | A | bassa | non verificato | pulizia codice | `src/su-richiesta/07-centroui.ts:235`; `src/07-studio.ts` | L | R20 | Spezzare per passi, dopo R8/R10 |
| U-137 | Documentazione di architettura ferma a prima dei chunk | A | bassa | non verificato | pulizia codice | `docs/MANUTENZIONE.md:22-55,63` | S | R20 | Rigenerare la mappa da `chunks.json` |
| U-138 | Migrazioni a tempo dopo il primo disegno; `schemaVersion` in due posti | A | bassa | non verificato | sincronizzazione; pulizia codice | `src/09-main.ts:283-286`; `src/06-drive.ts:256`; `src/08-viste.ts:500` | M | R1 | Registro `MIGRAZIONI` eseguito prima del primo disegno |
| U-139 | L'avviso del timer dice sempre «25 minuti» | F+A | bassa | non verificato | difetto v0.74.0 | `src/07-extra.ts:77` | S | singolo | Usare `o.durata` |
| U-140 | «Preparazione»: 238 avvisi e 4 errori 404 a ogni apertura | A | bassa | non verificato | prestazioni; pulizia codice | `src/su-richiesta/07-preparazione.ts`; `src/07-quizapp.ts:121-125` | S | R20 | Cache negativa e un solo avviso |
| U-141 | Menu a tocco lungo: manca in Biblioteca, perde il giorno, non scopribile | F | bassa | non verificato | accessibilità; difetto v0.74.0 | `src/08-lungo.ts:13-31,60-86` | S | R2 | `MenuLungo.sezione` completo con contesto; voce in `ELENCO` |
| U-142 | Il riassunto di «Adesso» ripete la prima voce e conta male | F | bassa | CONF | difetto v0.74.0 | `src/su-richiesta/07-studiaoraui.ts:202-214` | S | R9 | ✅ 08/12: «Poi» solo dalle voci dopo la prima, per tipo nell'ordine della sessione, sempre col numero; «schede da rifare» al posto di «errori» |
| U-143 | Campo rapido: ✨ a vuoto non fa nulla, segnaposto tagliato, assente in Giorno e Settimana | F+G | bassa | non verificato | grafica; regola ⭐ menu | `src/07-rapido.ts:133-147`; `src/08-viste.ts:226` | S | R17 | Un solo componente «campo rapido» montato uguale in ogni vista |
| U-144 | Senza pilota il tasto Indietro chiude l'app | F | bassa | non verificato | difetto v0.74.0 | `src/08-viste.ts:35-40` | M | R12 | `vai()` con `pushState` |
| U-145 | Agenda senza intervallo né «vai a data»; doppione «Torna a oggi» | F+G | bassa | non verificato | doppione/archivio unico | `src/08-viste.ts:202,209,218-220` | S | singolo | Titolo del periodo che apre un selettore di data |
| U-146 | Esportazione .ics incompleta; fuso Europe/Rome fisso | F+A | bassa | non verificato | sincronizzazione | `src/06-gcal.ts:60,157-171` | M | R14 | VTIMEZONE ed eccezioni nell'export |
| U-148 | Griglia: etichetta dell'ora barrata, eventi oltre 24 h senza orari | G | bassa | non verificato | grafica | `public/style.css:247`; `src/08-viste.ts:323-328` | S | R13 | Rifiniture |
| U-149 | Editor evento con 16 controlli in colonna a 360 | G | bassa | non verificato | regola ⭐ menu | `src/05-editor.ts:122-130` | S | R12 | Opzioni avanzate in un `foglio()` a gruppi con voce in `ELENCO` |
| U-150 (+G2A-10) | Testate dei fogli: «Annulla» che non annulla, «Annulla» e «Chiudi» insieme; foglio «Pagine di …» con radio A–D che non segue lo stato | F+G | bassa | non verificato (G2A-10 visto, da riverificare su *.localhost o https) | doppione/archivio unico | `src/04-componenti.ts:38-68`; `src/su-richiesta/07-suoni.ts:58-66`; `src/su-richiesta/07-strumentiquiz.ts:260-267,327` | S | R2 | «Chiudi» quando non c'è nulla da annullare |
| U-151 | «I miei quiz»: «ultima: 1/1» e «fonti:» vuoto | F | bassa | non verificato | difetto v0.74.0 | `src/07-creaquiz.ts:253-255` | S | R8 | Statistica del quiz, non della domanda; nascondere «fonti» vuoto |
| U-152 | Striscia S/P/R della sessione: primo chip tagliato, testo tecnico | G | bassa | non verificato | grafica | foglio «Sessione in corso» | S | R13 | Rifiniture |
| U-153 | «Ripianifica» proposto quando nessuno step ha posto | F | bassa | non verificato | difetto v0.74.0 | indicatore «In ritardo» di Studio › Piano | S | R9 | Controllo di fattibilità prima di proporlo |
| U-154 | Gergo tecnico ed errori AI grezzi mostrati allo studente | F+G | bassa | non verificato | grafica | `src/su-richiesta/07-quoteui.ts:16`; `src/su-richiesta/07-adattapiano.ts:159` | S | R16 | Messaggi tradotti dal router AI |
| U-155 | Richieste ripetute a `/models` quando la rete non risponde | F | bassa | non verificato | prestazioni | `src/07-ia.ts:122-134` | S | R16 | Memoria dell'errore per qualche minuto |
| U-156 | Indice non filtrato quando l'argomento non c'è, senza dirlo | F | bassa | non verificato | difetto v0.74.0 | `src/su-richiesta/07-quizpiano.ts:110-115` | S | singolo | Caso «non trovato» esplicito |
| U-157 (+X6-10, X6-11, X6-24) | Ascoltatori mai rimossi (`popstate`, coda, `keydown` del quiz: +0,3 MB per quiz); timer al secondo sempre acceso | A | bassa | PARZ (X6-10, X6-11) | prestazioni; pulizia codice | `src/07-appunti.ts:279`; `src/su-richiesta/07-codaquizui.ts:100-101`; `src/su-richiesta/07-quoteui.ts:23-24`; `src/07-quizapp.ts:641-652`; `src/07-extra.ts:134` | S | R2 | `AbortController` legato alla chiusura di foglio e visore; intervallo del Timer solo con un timer attivo |
| U-158 | «Seleziona» degli Appunti fa un quiz cumulativo con modelli propri | F+A | bassa | non verificato | doppione/archivio unico | `src/07-appunti.ts:376`; `src/su-richiesta/07-ripassocarte.ts:111-133` | S | R17 | Un solo elenco di modelli |
| U-159 | Calcolo in linea solo su righe intere; «Calcolo» del menu è solo un avviso | F | bassa | non verificato | difetto v0.74.0 | `src/07-calcolo.ts:74-79`; `src/07-appunti.ts:242` | S | singolo | Parser sull'espressione finale della riga |
| U-160 | Appunti lunghi: area fissa, scroll annidato, nessun indice | F+G | bassa | non verificato | grafica | `src/07-appunti.ts:201` | M | singolo | Area ad altezza automatica e indice delle sezioni |
| U-161 | «Promemoria» indica due cose; promemoria ed evento uguali non si collegano | F+A | bassa | non verificato | doppione/archivio unico | `src/05-editor.ts:126,215` | S | R17 | Rinominare «Avvisi» quelli dell'evento |
| U-162 | Piccole incoerenze dell'editor appunti | G | bassa | non verificato | grafica | `src/07-appunti.ts` | S | R13 | Rifiniture |
| U-163 | Dalla carta non si arriva all'appunto d'origine | F | bassa | non verificato | doppione/archivio unico | `avviaCarte`; mazzi `mz-ap-*` | S | R17 | Link «Apri l'appunto» sulle carte `mz-ap-*` |
| U-164 | Lettore: «Vai a pagina» muto, numeri PDF e stampati misti | F+G | bassa | non verificato | grafica | `src/su-richiesta/07-lettore.ts:46-48,63,74,97` | S | R10 | Rifiniture del lettore |
| U-165 | La ricerca della Biblioteca non trova gli argomenti dell'indice | F | bassa | non verificato | doppione/archivio unico | `src/su-richiesta/07-bibliotecapagina.ts:37` | S | R10 | `filtra` guarda anche `l.indice` |
| U-166 | «Correggi una pagina» accetta un numero romano per un argomento arabo | F | bassa | non verificato | difetto v0.74.0 | `src/su-richiesta/07-bibliotecapagina.ts:177` | S | R10 | Controllo di coerenza |
| U-167 | Selettore di Drive essenziale (40 risultati, niente cartelle) | F | bassa | non verificato | grafica | `src/06-drive.ts:208-215,427-459` | M | R10 | Paginazione e cartelle nel selettore unico |
| U-168 | «Scollega» ed «Esci da questo dispositivo» sono lo stesso comando | F+G | bassa | non verificato | doppione/archivio unico | `src/08-viste.ts:509`; `src/06-privacy.ts:159` | S | R5 | Un solo «Esci…» |
| U-169 | «Soglia da rifare» duplicata; 0 non accettato per soglia e pausa | F+A | bassa | non verificato | doppione/archivio unico | `src/08-viste.ts:739-743`; `src/07-extra.ts:31-33` | S | R12 | Un'impostazione sola e `Number.isFinite` invece di `parseInt(...)` con ripiego |
| U-170 | Aggiornamento: etichetta «v0.74.0 → vmxavvyr6»; controllo «stessa versione» mai attivo | F | bassa | non verificato | difetto v0.74.0 | `public/sw.js`; `src/09-main.ts:351,370` | S | R21 | Il worker risponde con la versione dell'app |
| U-171 | Regole dei quiz: lo stato «Regole predefinite» non si aggiorna | F | bassa | non verificato | difetto v0.74.0 | `src/07-regole.ts:135-138` | S | R3 | Aggiornare il testo dopo il salvataggio silenzioso |
| U-172 | Testi tagliati con ellissi a 320–360 px | G | bassa | non verificato | grafica | `public/style.css` (`.voce-titolo`); `src/08-viste.ts` (Altro) | S | R13 | A capo invece dell'ellissi |
| U-173 | Preset e categorie con nomi doppi; preset eliminato ancora «attivo» | F | bassa | non verificato | pulizia codice | `src/08-viste.ts:469-474,640-655` | S | R12 | Controllo di unicità |
| U-174 | A 360 px il fuoco passa dalla barra schede prima del contenuto | F | bassa | non verificato | accessibilità | `src/09-main.ts:145` | S | R2 | Ordine DOM header → main → nav o link «Vai al contenuto» |
| U-175 | Testo a 10 px e «Dimensione testo» al massimo 1,25 | G | bassa | non verificato | accessibilità | `public/style.css:30,353`; `src/08-viste.ts:598` | M | R13 | Minimo 12 px e scala fino a 1,5 |
| U-176 | Allineamenti a 1280 e icona «Altro» | G | bassa | non verificato | grafica | `public/style.css` | S | R13 | Titolo nella colonna del contenuto |
| U-177 | Plurali sbagliati («1 sezioni», «1 carte») | F | bassa | non verificato | grafica | `src/07-coda.ts:54`; `src/07-appunti.ts:361`; `src/08-viste.ts:272` | S | R18 | Funzione `plurale()` |
| U-178 | Biblioteca: stella dei preferiti vuota, caselle sempre visibili | G | bassa | non verificato | grafica | `src/su-richiesta/07-bibliotecapagina.ts:81`; `src/04-simboli.ts` | M | R13 | Icona piena per lo stato attivo |
| U-179 | Calendario: il piano ha lo stesso colore della categoria «Uni» | G | bassa | non verificato | grafica | `src/08-viste.ts:327,353` | S | R13 | Colore proprio del piano dalla scala `--sem-*` |
| U-183 (X6-09, X6-17, X6-18, X6-19, X6-20) | Avvio: `preparazione.js` per una riga, pacchetti del sito in serie, GSI senza account, CSS di funzioni rare, font non precaricati | A+G | bassa | non verificato | prestazioni | `src/07-studiaora.ts:20-22`; `src/07-studio.ts:125,134-140`; `src/09-main.ts:283`; `src/06-drive.ts:351-355`; `public/style.css`; `public/index.html` | M | R21 | `riempiOggi` in `motore-studio.js`; `Promise.all` sui pacchetti; GSI solo con Drive collegato; `preload` dei font; CSS su richiesta (M) |
| U-184 (X6-22) | Primo quiz di una materia: si scarica la banca intera (1,1 MB) per una scheda | A | bassa | non verificato | prestazioni | `src/07-quizapp.ts:31-38`; `build.mjs:118-128` | M | R22 | Banca divisa per microstep con indice; banche intere fuori da `dist` |
| U-190 (G2A-12) | Verifica dalla lettura: «Riprendi generazione locale» sempre visibile con esito falso; minuti 0 e domande −3 accettati | F | bassa | CONF (G2A) | difetto v0.74.0 | `src/su-richiesta/07-studioverificaui.ts:25-26,44-45,88,153` | S | singolo | Mostrare «Riprendi» solo con lavori; testo «Nessuna generazione da riprendere»; `clamp` (minuti 1–180, domande 1–10) |
| U-191 (G2A-13) | Centro passo 7: corso e piano chiamati «da Drive» per quiz scritti nel Centro; la stella propone un piano già finito | F | bassa | CONF (G2A, da riverificare su *.localhost o https) | difetto v0.74.0 | `src/07-importadrive.ts` (`proponi`, `pannelloScelta`); `src/su-richiesta/07-centroui.ts:849` | S | singolo | Nomi dall'origine («dal Centro di creazione»); niente stella sui piani con la fine nel passato |
| U-192 (G2A-14) | Centro passo 4: lo stesso errore due volte, id tecnici, 78 avvisi di qualità su 36 domande senza ordine | G | bassa | CONF (G2A, da riverificare su *.localhost o https) | grafica | `src/su-richiesta/07-centroui.ts:230-233,676-682` | S | R16 | Problemi raggruppati per domanda («S01 · 5: 3 opzioni, ne servono 4»), avvisi per tipo con conteggio |
| U-197 (G2B-08) | Appunti a mano: spostare o copiare con il lazo (e la gomma parziale) toglie il riempimento delle forme | F | bassa | CONF (G2B) | difetto v0.74.0 | `src/07-mano.ts:422,440,613-614` | S | singolo | Passare `t.f` in tutti i `codTratto` con un helper `trasla(t, dx, dy)`; test di andata e ritorno |
| U-198 (G2B-09) | Appunti a mano: «Elimina pagina» lascia i tratti che attraversano il bordo | F | bassa | CONF (G2B) | difetto v0.74.0 | `src/07-mano.ts:395-401` | S | singolo | Tagliare i tratti al bordo con la logica della gomma parziale |
| U-199 (G2B-11) | Sessione: il «Richiamo finale» scritto si salva ma non si rilegge da nessuna parte | F | bassa | CONF (G2B) | doppione/archivio unico | `src/su-richiesta/07-sessionestudioui.ts:195-219` | S | R17 | Alla chiusura salvarlo come appunto collegato al passo |
| U-200 (G2B-12) | Foglio «Studia ora»: 8 impostazioni visibili con materia e passo scelti | G | bassa | CONF (G2B) | regola ⭐ menu | `src/su-richiesta/07-sessionestudioui.ts:236-296` | S | R12 | «Materia / passo / concetto / metodi» in una `tendina()` «Restringi» con voce in `ELENCO` |
| U-201 (G2B-13) | Sessione: «Riduci» accumula gli esclusi senza limite, il pannello «Modifica» si richiude, titoli ambigui | F+G | bassa | CONF (G2B) | difetto v0.74.0 | `src/su-richiesta/07-sessionestudio.ts` (`riduci`); `src/su-richiesta/07-sessionestudioui.ts:163-194` | S | singolo | `slice(0,20)` anche in `riduci`; `details` che resta aperto; titolo del sottoparagrafo nel nome |
| U-203 (G2B-15) | Senza Web Locks (contesto non sicuro, iOS < 15.4) nessun quiz si apre, con l'errore falso «già aperto in un'altra finestra» | F | bassa | CONF (G2B) | difetto v0.74.0 | `src/su-richiesta/07-quizsessione.ts:21`; `src/07-quizapp.ts:253` | S | singolo | Ripiego su un lock in localStorage con heartbeat o apertura con avviso; messaggio con la causa vera |
| U-205 (G2B-17) | Versione del PDF proposta solo se il nome del file è identico; versioni conservate senza azioni | F | bassa | CONF (G2B) | doppione/archivio unico | `src/su-richiesta/07-bibliotecaui.ts:55-71`; `src/su-richiesta/07-bibliotecapagina.ts:124-129` | M | R10 | Somiglianza di titolo (edizione, anno) o azione «Sostituisci con una nuova versione»; «Ripristina» e «Libera spazio» sulle versioni conservate |
| K-13 | «Esporta (Anki/Quizlet)»: carte a completamento in un formato che Anki non riconosce | F | bassa | CONF (critico) | difetto v0.74.0 | `src/su-richiesta/07-preparazione.ts:278-281` | S | singolo | Secondo file `#notetype:Cloze` con `{{c1::…}}`; nome del file ripulito |
| K-14 | Nessuno stile di stampa | G | bassa | CONF (critico) | grafica | `public/style.css` (0 `@media print`) | S | R13 | `@media print` minimale (via barre e fab, griglia a tutta larghezza, `break-inside: avoid`) |
| K-15 | Opzioni di vibrazione e «Schermo intero» che su iPhone/iPad non fanno nulla | F | bassa | CONF-CODICE (critico) | difetto v0.74.0 | `src/su-richiesta/07-quizsessione.ts:308,326`; `src/07-extra.ts:110`; `src/08-viste.ts:761`; `src/su-richiesta/07-lettore.ts:90` | S | singolo | Mostrare l'opzione solo se `'vibrate' in navigator` e `requestFullscreen` esiste |
| K-17 | `Studio.importa` ignora le lapidi: un pacchetto eliminato si ricrea | A | bassa | CONF-CODICE (critico) | sincronizzazione | `src/07-studio.ts:124-128,138,151-176` | S | R1 | Se `mio.deleted` reimportare solo con scelta esplicita o con `aggiornato` successivo |
| K-18 | Profilo biopsicologico, segnalibri del lettore e fonti escluse solo su un dispositivo e lasciati a chi entra dopo | A | bassa | CONF-CODICE (critico) | sincronizzazione; sicurezza | `src/07-pianiai.ts:54-58`; `src/su-richiesta/07-lettore.ts:6-8`; `src/su-richiesta/07-strumentiquiz.ts:17`; `src/06-privacy.ts:39-47` | S | R5 | Record sincronizzati per account (`profilobio`, `segnalibro`) o chiavi con prefisso dell'account |
| K-19 | Ricerca dei pacchetti in tutto il Drive: automatica, in serie, senza conferma | A | bassa | CONF-CODICE (critico) | prestazioni | `src/06-trova.ts:80-93`; `src/07-studio.ts:151-176,559-561` | M | singolo | Letture in parallelo a lotti e foglio «Ho trovato N pacchetti: quali importo?» |
| K-20 | Cricchetti di `CONSTRAINTS.md` superati senza controllo (`any` 451/406, righe lunghe 39/36, Logica 171/169) e 4 stati ✅ della checklist smentiti | A | bassa | PARZ (parte CLAUDE.md confutata) | test; pulizia codice | `CONSTRAINTS.md`; `docs/architettura/checklist-111.md` #50, #59, #79, #95 | S | R15 | `test/cricchetti.mjs` in `tutti.sh` e in CI; aggiornare i numeri e i 4 stati della checklist |
| K-21 | Piloti «solo UI» agganciati a testi e classi del DOM; quello del quiz apre le fonti da solo | A | bassa | CONF-CODICE (critico) | pulizia codice | `src/su-richiesta/07-cartepilota.ts:30-36`; `src/su-richiesta/07-quizpilota.ts:52-55` | M | R12 | Le viste emettono `imc:esito` e i piloti ascoltano; apertura delle fonti come preferenza del quiz |

### 1.4 Dove sono finiti i reperti X6 e i K fusi

| Reperto | Gravità X6 → finale | Verdetto | Cluster | Nota |
|---|---|---|---|---|
| X6-01 | media → media | PARZ (V5) | U-180 | guadagno sul 4G −0,3 s, non −1,9 s; lie-fi −6 s confermato |
| X6-02 | media → media | CONF (V5) | U-147 | alza U-147 da bassa a media |
| X6-03 | media → media | CONF (V5) | U-181 | memo anche per giorno (`oggiK`) |
| X6-04 | bassa | non verificato | U-181 | memo di `Carte.mazzi()` |
| X6-05 | media → media | CONF-CODICE (V5) | U-020 + U-110 | scioglie C1 |
| X6-06 | media → media | CONF-CODICE (V5) | U-124 (+U-020) | 2 ridisegni nello stesso compito con Drive; alza U-124 a media |
| X6-07 | media → media | CONF-CODICE (V5) | U-020 | sintomo: si chiude con X6-02/03/06 e R3 |
| X6-08 | media → media | CONF-CODICE (V5) | U-147 + U-181 | nessun cluster nuovo |
| X6-09 | bassa | non verificato | U-183 | avvio |
| X6-10 | media → bassa | PARZ (V5) | U-157 | solo memoria |
| X6-11 | media → bassa | PARZ (V5) | U-157 | +0,3 MB per quiz; documenti trattenuti non riprodotto |
| X6-12 | media → media | CONF-CODICE (V5) | U-182 | passo S con la firma |
| X6-13 | media → bassa | PARZ (V5) | U-119 | 4,5 KB di margine non è un'emergenza |
| X6-14 | bassa | non verificato | U-119 | chunk a pochi byte dal tetto |
| X6-15 | media → — | CONFUTATO (V5, CRITICO) | U-049 (solo pulizia) | `piano-classico.js` non è mai caricato dall'app |
| X6-16 | media → media | CONF-CODICE (V5) | U-120 | insieme alla mediana di 5 |
| X6-17 | bassa | non verificato | U-183 | vale solo per il proprietario |
| X6-18 | bassa | non verificato | U-183 |  |
| X6-19 | bassa | non verificato | U-183 |  |
| X6-20 | bassa | non verificato | U-183 |  |
| X6-21 | bassa | non verificato | U-181 | debounce di Cerca |
| X6-22 | bassa | non verificato | U-184 |  |
| X6-23 | bassa | non verificato | U-181 | versione per tipo |
| X6-24 | bassa | non verificato | U-157 | timer al secondo sempre acceso |
| K-05 | media | CONF (critico) | U-011 | «Elimina mazzo e carte», «Elimina riga» |
| K-16 | bassa | CONF-CODICE (critico) | U-133 | `MediaStore.comprimiImmagine` mai chiamata |

### 1.5 Gravità cambiate dalla verifica

- **In su:** U-045 e U-046 (media → alta: backup o record malformato = «Errore di avvio»); U-124 e U-147 (bassa → media, per X6-06 e X6-02).
- **In giù a media:** U-002, U-008, U-009, U-015, U-017, U-018, U-021, U-022, U-023, U-024, U-025 (V1); U-026, U-029, U-030, U-031, U-032, U-033, U-035, U-038, U-039 (V2).
- **In giù a bassa:** U-041, U-042, U-043, U-044, U-049 (V2); U-064, U-072 (V3); U-080, U-081, U-083, U-087, U-090, U-097, U-099, U-100 (V4); U-117, U-118, U-119 (V5); K-20 (questo integratore: tolta la parte falsa, resta deriva senza effetto per l'utente).
- **Effort ridotti:** U-001 (M → S), U-003 (tampone S), U-025 (CSS S), U-067 (S, `azioni` esiste già), U-094 (copia di conflitto S), U-107 (rattoppo S), U-120 (S, M con X6-16). **Aumentati:** U-027 (M → L), U-020 (M → L con l'Agenda di X6-05).

---

## 2. Confutati (esclusi dalla tabella)

| Cosa | Fonte | Motivo |
|---|---|---|
| **U-065** Pacchetti del sito come dati dell'utente al primo avvio | V3 (+ K-12) | Artefatto di 127.0.0.1: `caricaDalSito` esce se `!Drive.eProprietario()` (`07-studio.ts:134-136`); su un host reale il profilo nuovo vede «Inizia in 3 passi». In produzione i pacchetti arrivano solo al proprietario, e lì sono suoi |
| **X6-15** `piano-classico.js` fuori dal precache | V5, CRITICO | Il chunk è usato solo da `07-conservati.ts`, escluso dalla build; nessun flusso pubblicato lo carica. Resta solo come pulizia in U-049 |
| **K-20**, parte «`CLAUDE.md` assente dal repository» | decisione del progetto | Voluto: le regole da remoto stanno su Drive («00 - MEMORIA CLAUDE/01 - REGOLE AGENTI») |
| U-011, parte «cestino di un libro senza Annulla» | V1 | `cestinaLibri` mostra un avviso con Annulla (`07-bibliotecapagina.ts:51-53`) e c'è il cestino con «Ripristina»; manca solo la menzione del piano (bassa) |
| U-030, parte «errori di un quiz dell'app assenti in Studio › Errori» | V2 | QuizApp chiama `Cattura.salva` (`07-quizapp.ts:564-570`): Errori mostra «Aperte 2» |
| U-035, parte «il Centro duplica Biologia (BI)» | V2 | Si riproduce solo con i pacchetti caricati senza record `materia` (127.0.0.1 senza account) |
| U-039, parte «Importa backup non testato» | V2 | È testato (`test/file_multipli.py:84-90`); manca il giro Esporta → svuota → Importa |
| U-112, parte «nessun test di focus e modali» | V5 | Esistono (`test/v057_bp6.py:138-142`, `test/quizsessione.py:48,150`, `test/dialoghi_testo.py:20`); mancano visore, foglio e tendina |
| U-105, parte di X4-21 «i preset non mostrano quello attivo» | V5 | Lo mostrano (`.attivo` + `aria-checked`, `08-viste.ts:631`) |
| U-108, parte «nome fisso» | V5 | Vale solo per la voce del piano; il promemoria ha «Segna fatto / Segna da fare» |
| U-119, causa «utility ricopiate nei chunk» | V5, X6 | Nessuna dichiarazione di primo livello duplicata tra `app.js` e i chunk |
| U-118, «152 KB» | V5 | Il costo in più è ~121 KB gzip, una volta per sessione |
| U-064, «spenta per errore» | V3 | Scelta v0.60 (`03-modello.ts:126`); resta solo il testo della notifica |
| U-081, «difetto» | V4 | Scelta dichiarata (`07-finequiz.ts:9`): resta come proposta didattica (D12) |
| U-114, «migrazione da togliere» | V5 | La migrazione #2f6bea → #0f6e78 è voluta e testata (`test/aspetto.py:46-48`): va tolto il campione, non la migrazione |
| U-002, «record arbitrari» | V1 | Si scrivono solo `quizesito`, `domanda`, `spiegazione` con campi controllati |
| U-009, «dati ospite cancellati in silenzio» in generale | V1 | Solo se il dispositivo aveva già un account (`prec`); con `!prec` restano |
| U-010, «Esc chiude il quiz» | V1 | Dentro l'iframe Esc non arriva al genitore |
| U-042, «scope `drive.readonly` da ridurre» | V2 | Scope voluto (`06-drive.ts:19-20`, `06-trova.ts:3`): vedi D7 |
| U-072, «Altro → Spiegazioni AI non esiste» | V3 | Porta a una card esistente dentro Studio e AI |
| U-085, «14 impostazioni» | V4 | 10 nello scenario senza libro; il difetto `hidden` resta |
| X6-01, «−1,9 s sul 4G» | V5 | Misura falsata da `ctx.route` (spegne la cache HTTP): −0,3 s sul 4G |
| X6-11, «documenti trattenuti» | V5 | Non riprodotto (2 → 2) |

---

## 3. Interventi radice aggiornati

Ore di lavoro agente con S = 1,5 h, M = 5 h, L = 12 h, ridotte dove più cluster condividono lo stesso cambio. «Grezze» = somma senza riduzione. Rispetto a UNIFICATO: due interventi nuovi (R21 service worker e avvio, R22 prestazioni coi dati grandi); U-049 passa da R7 a R21, U-085 e U-084 a R19, U-065 esce (confutato).

| # | Intervento | Cluster chiusi | Gravità max | Ore grezze | **Ore stimate** | Rischio di regressione |
|---|---|---|---|---|---|---|
| R1 | Strato dati che non mente | U-004, U-005, U-007, U-045, U-046, U-138, K-17 (7) | alta | 31,5 | **24** | alto |
| R2 | Modali e chiusure sicure | U-006, U-010, U-021, U-023, U-091, U-141, U-150, U-157, U-174 (9) | alta | 17 | **13** | medio-alto |
| R3 | Ridisegno che conserva lo stato e Agenda corta | U-020, U-022, U-110, U-171 (4) | alta | 16,5 | **14** | alto |
| R4 | Bus d'eventi e concorrenza | U-048, U-094, U-124 (3) | media | 18,5 | **15** | alto |
| R5 | Ciclo di vita dell'account | U-008, U-009, U-116, U-117, U-131, U-168, K-18 (7) | media | 14 | **10** | medio-alto |
| R6 | Difesa in profondità sui contenuti | U-001, U-002, U-040, U-041, U-042, U-043, U-044, U-125, U-126, U-127, U-128, U-129 (12) | alta | 35,5 | **27** | medio |
| R7 | Archivio PDF a due spazi | U-003, U-050, U-051, U-132 (4) | alta | 13 | **10** | medio |
| R8 | Archivio quiz unico e un motore | U-028, U-029, U-030, U-031, U-032, U-073, U-074, U-075, U-077, U-078, U-082, U-086, U-151 (13) | alta | 58 | **45** | alto |
| R9 | Piano AI come cittadino di prima classe | U-019, U-027, U-054, U-055, U-056, U-057, U-058, U-083, U-142, U-153, U-185, U-186, U-187, U-194 (14) | alta | 52,5 | **41** | alto |
| R10 | Biblioteca e materie come sorgente unica | U-035, U-036, U-037, U-052, U-053, U-061, U-093, U-095, U-164, U-165, U-166, U-167, U-189, U-202, U-204, U-205, K-08 (17) | alta | 78 | **59** | alto |
| R11 | Dominio letto dai dati | U-026, U-062, K-07 (3) | media | 11,5 | **10** | basso-medio |
| R12 | Regola ⭐ di sistema | U-064, U-068, U-069, U-071, U-080, U-090, U-096, U-097, U-105, U-114, U-115, U-144, U-149, U-169, U-173, U-188, U-200, K-21 (18) | media | 51,5 | **39** | medio |
| R13 | Fondamenta grafiche | U-024, U-025, U-098, U-099, U-100, U-101, U-102, U-103, U-104, U-106, U-107, U-109, U-111, U-148, U-152, U-162, U-172, U-175, U-176, U-178, U-179, U-195, K-14 (23) | media | 76,5 | **53** | medio |
| R14 | Calendario: tempo, serie, impaginazione, specchio, notifiche | U-013, U-014, U-015, U-016, U-017, U-018, U-066, U-070, U-146, K-03, K-04 (11) | alta | 37,5 | **28** | alto |
| R15 | Pipeline di test bloccante | U-038, U-039, U-112, U-120, U-121, U-122, U-123, U-130, K-12, K-20 (10) | media | 53,5 | **40** | basso per l'utente; alto di rossi iniziali in CI (da mettere in conto) |
| R16 | Feedback onesto e azioni distruttive | U-011, U-047, U-067, U-108, U-113, U-154, U-155, U-192 (8) | alta | 15,5 | **14** | basso |
| R17 | Un solo archivio di testo e un solo campo rapido | U-012, U-059, U-060, U-063, U-089, U-092, U-143, U-158, U-161, U-163, U-199 (11) | alta | 37,5 | **29** | alto |
| R18 | Testi da un'unica fonte | U-072, U-177 (2) | bassa | 3 | **2,5** | basso |
| R19 | Coda dei quiz affidabile | U-033, U-034, U-076, U-084, U-085, U-087 (6) | alta | 16 | **12** | medio |
| R20 | Moduli e chunk in ordine | U-118, U-119, U-133, U-134, U-135, U-136, U-137, U-140 (8) | bassa | 36,5 | **27** | medio |
| R21 | Service worker corretto e avvio leggero | U-049, U-170, U-180, U-183, K-09 (5) | media | 14,5 | **11** | alto |
| R22 | Prestazioni coi dati grandi | U-147, U-181, U-182, U-184 (4) | media | 13 | **11** | medio |
| — | Singoli | U-079, U-081, U-088, U-139, U-145, U-156, U-159, U-160, U-190, U-191, U-193, U-196, U-197, U-198, U-201, U-203, K-01, K-02, K-06, K-10, K-11, K-13, K-15, K-19 (24) | alta | 50 | **50** | basso |
| | **Totale** | 223 | | 751 | **584,5** | |

### R1 — Strato dati che non mente
- **Cosa si fa:** `salva` che propaga l'errore e mette in `daRitentare` con avviso persistente; `apriIdb` con tentativi e riassorbimento di `imc-records`; `Stato.unisci(recs,{acc})` con validazione per tipo, tetto su `updatedAt` e `schemaVersion`; confine d'errore per vista e avvio di emergenza; registro `MIGRAZIONI`; backup con allegati e «Ripristina» esplicito; lapidi rispettate da `Studio.importa`.
- **Cluster chiusi (7):** U-004, U-005, U-007, U-045, U-046, U-138, K-17. Tocca anche: U-013 (sovrascrittura cieca).
- **Gravità massima:** alta. **Ore stimate:** 24 (grezze 31,5).
- **File principali:** `src/02-db.ts`, `src/03-modello.ts`, `src/09-main.ts`, `src/08-viste.ts` (backup), `src/07-allegati.ts`, `src/07-studio.ts:124-128`.
- **Rischio di regressione:** alto: ogni salvataggio e la sync Drive passano di qui; validazione troppo severa = record legittimi rifiutati.
- **Test da aggiungere:** E2E con `put` abortito e `open` guasto; Esporta → svuota → Importa con immagine; backup malformato e record malformato → l'app si avvia e Altro › Dati è raggiungibile; unit su `unisci` (acc estraneo, `updatedAt` futuro, schema più nuovo).

### R2 — Modali e chiusure sicure
- **Cosa si fa:** Componente modale unico su `<dialog>.showModal()` per `foglio()`, `visore()`, `tendina()` e menu lungo (fuoco dentro e di ritorno, titolo `h2`); contratto «modificato» → «Salvare?» su sfondo/Esc; «Chiudi» quando non c'è nulla da annullare; `pagehide`/`visibilitychange` salvano l'editor; ascoltatori legati a un `AbortController` della chiusura.
- **Cluster chiusi (9):** U-006, U-010, U-021, U-023, U-091, U-141, U-150, U-157, U-174. Tocca anche: U-094 (avviso di conflitto).
- **Gravità massima:** alta. **Ore stimate:** 13 (grezze 17).
- **File principali:** `src/04-componenti.ts`, `src/07-studio.ts:290-301`, `src/07-appunti.ts`, `src/05-editor.ts`, `src/08-lungo.ts`, `src/07-quizapp.ts:641-652`, `src/09-main.ts`.
- **Rischio di regressione:** medio-alto: tocca tutti i fogli; verificare su Safari iPad (`showModal` e `inert`) e i test pilota.
- **Test da aggiungere:** Tab che resta nel foglio/visore/tendina e fuoco che torna all'origine; Esc e sfondo con modifiche → domanda; ricarica 400 ms dopo la scrittura → appunto salvato; ascoltatori di `window`/`document` stabili dopo 20 aperture.

### R3 — Ridisegno che conserva lo stato e Agenda corta
- **Cosa si fa:** In `disegna()` impronta del fuoco (`data-fid`), selezione, `details` aperti e scorrimento ripristinati dopo il montaggio; quiz con verdetto in regione live; Agenda a 14 giorni con «Mostra altri» e `content-visibility` su `.agenda-giorno` (C1 sciolta).
- **Cluster chiusi (4):** U-020, U-022, U-110, U-171. Tocca anche: U-124 (ridisegni da Drive).
- **Gravità massima:** alta. **Ore stimate:** 14 (grezze 16,5).
- **File principali:** `src/09-main.ts:104-145,272`, `src/08-viste.ts:367-382`, `src/07-quizapp.ts`, `public/style.css:942`, `src/07-regole.ts`.
- **Rischio di regressione:** alto: `disegna()` è il cuore dell'app; rischio di stato «appiccicoso» o fuoco su elementi spariti.
- **Test da aggiungere:** Oggi › Promemoria veloce con due Invio di fila; digitazione in Cerca durante un `Stato.salva`; Agenda: nodi e budget del salvataggio; nomi AX delle voci dell'Agenda.

### R4 — Bus d'eventi e concorrenza
- **Cosa si fa:** `Eventi.emetti/ascolta` sopra `Stato.ascolta`; listener di Drive che aggiorna solo `.sync-ind` e `cambia` che non avvisa a stato invariato; `BroadcastChannel('imc')` tra schede; registro degli editor aperti e copia di conflitto per gli appunti.
- **Cluster chiusi (3):** U-048, U-094, U-124. Tocca anche: U-034 (evento «coda»).
- **Gravità massima:** media. **Ore stimate:** 15 (grezze 18,5).
- **File principali:** `src/03-modello.ts`, `src/06-drive.ts:92,343-348`, `src/09-main.ts:277`, `src/07-appunti.ts`, `src/04-componenti.ts`.
- **Rischio di regressione:** alto: sincronizzazione e fusione; un errore qui crea doppioni o perde modifiche.
- **Test da aggiungere:** Due contesti con BroadcastChannel; due editor sullo stesso appunto; reimport da Drive con modifica locale → copia «(conflitto)»; un solo ridisegno per salvataggio con Drive collegato.

### R5 — Ciclo di vita dell'account
- **Cosa si fa:** `Account.attuale()` unico; `esci()` che sincronizza e ferma `timerSync`; flag «uscito» contro il token silenzioso; «Cancella i dati da questo dispositivo» sempre presente; un solo «Esci…»; «Sincronizza ora» con la logica di `08-lungo.ts:84`; dati locali per account (profilo, segnalibri).
- **Cluster chiusi (7):** U-008, U-009, U-116, U-117, U-131, U-168, K-18.
- **Gravità massima:** media. **Ore stimate:** 10 (grezze 14).
- **File principali:** `src/06-privacy.ts`, `src/06-drive.ts`, `src/08-viste.ts:509-513`, `src/08-lungo.ts:84`, `src/03-modello.ts:229`, `src/07-pianiai.ts:54-58`, `src/su-richiesta/07-lettore.ts:6-8`.
- **Rischio di regressione:** medio-alto: cancellazioni di dati e accesso Google.
- **Test da aggiungere:** E2E «Esci soltanto» → nessun token silenzioso dopo 5 s; «Esci e cancella»; cancellazione senza Drive; cambio account con dati ospite; «Sincronizza ora» in stato «attesa» non apre il login.

### R6 — Difesa in profondità sui contenuti
- **Cosa si fa:** Correzione locale di `htmlCarta`; `pulisciHtml()` e `urlSicuro()` in `01-util.ts`; `svgSicuro` senza `<style>`; validazione e limite dei `postMessage`, sandbox senza fuga dei popup; frame-busting; OCR ospitato in `lib/`; `trainsOnFreeTier` reale; chiavi in campi `password`; ntfy privato di base. Passo rapido (U-001, U-002, U-126, U-127, U-041, U-044): circa 7 h.
- **Cluster chiusi (12):** U-001, U-002, U-040, U-041, U-042, U-043, U-044, U-125, U-126, U-127, U-128, U-129.
- **Gravità massima:** alta. **Ore stimate:** 27 (grezze 35,5).
- **File principali:** `src/07-carte.ts`, `src/01-util.ts`, `src/07-cattura.ts`, `src/07-spiegazioni.ts`, `src/07-studio.ts:331`, `src/07-simulazioni.ts:82`, `public/index.html`, `src/su-richiesta/07-ocrpdf.ts`, `src/07-ia.ts`, `src/06-notifiche.ts`.
- **Rischio di regressione:** medio: la CSP senza `'unsafe-inline'` rompe ~145 `style:{}` e i quiz HTML; farla per ultima.
- **Test da aggiungere:** Unit di `htmlCarta` con il payload di X2; `postMessage` malformati rifiutati; `svgSicuro` toglie `<style>`; `urlSicuro('javascript:…')`; evento `securitypolicyviolation` su un payload di prova.

### R7 — Archivio PDF a due spazi
- **Cosa si fa:** Cache `imc-pdf-locali` senza sfratto (tampone immediato: escludere `locale-*`); LRU per dimensione solo per le copie di Drive con `modifiedTime` come versione e una sola chiave; etichetta da `PdfCache.presente` e «Carica su Drive»; costante `ARCHIVI` condivisa.
- **Cluster chiusi (4):** U-003, U-050, U-051, U-132. Tocca anche: U-049 (ora in R21).
- **Gravità massima:** alta. **Ore stimate:** 10 (grezze 13).
- **File principali:** `src/07-studio.ts:345-386`, `src/su-richiesta/07-biblioteca.ts`, `src/su-richiesta/07-bibliotecaui.ts`, `src/su-richiesta/07-lettore.ts`, `src/06-drive.ts:441`, `src/06-privacy.ts`.
- **Rischio di regressione:** medio: migrazione delle voci `locale-*` già in `imc-pdf`.
- **Test da aggiungere:** 12 PDF locali tutti leggibili; file di Drive cambiato → lettore aggiornato e un solo download; etichetta corretta sul dispositivo B.

### R8 — Archivio quiz unico e un motore
- **Cosa si fa:** Correzioni puntuali subito (U-028, U-031, U-032, U-078, U-086: circa 7 h); `IA.pronta()`; ripresa con `quizDaRiprendere`; facciata `ArchivioQuiz` poi archivio unico (D5); QuizApp come unico motore (Prova a freddo, Simulazione); export della coda reimportabile e validatore unico; ritiro del vecchio «Crea un quiz».
- **Cluster chiusi (13):** U-028, U-029, U-030, U-031, U-032, U-073, U-074, U-075, U-077, U-078, U-082, U-086, U-151. Tocca anche: U-074 (anche R19).
- **Gravità massima:** alta. **Ore stimate:** 45 (grezze 58).
- **File principali:** `src/07-quizapp.ts`, `src/07-creaquiz.ts`, `src/07-importadrive.ts`, `src/07-quizrifare.ts`, `src/07-domande.ts`, `src/07-aigen.ts`, `src/su-richiesta/07-quizpiano.ts`, `src/su-richiesta/07-crea.ts`, `src/su-richiesta/07-codaquizqualita.ts`, `src/07-freddo.ts`, `src/07-simulazioni.ts`.
- **Rischio di regressione:** alto: migrazione dei record quiz e delle statistiche FSRS/statq.
- **Test da aggiungere:** Ripresa dal Piano; «Ricalcola da oggi» conserva «Pronti»; solo Cohere → genera; JSON coda → «Quiz già pronti» importabile; Consolida dopo un quiz di coda; Prova a freddo senza Google.

### R9 — Piano AI come cittadino di prima classe
- **Cosa si fa:** Indice unico delle unità letto da Studia ora, Preparazione, Statistiche, Errori, ComponiQuiz, Verifica dalla lettura e Progressi; un record `sessione` per voce; de-load che ricalcola con `creaPiano` e chiede conferma; limite serale come preferenza e rimedi calcolati sulla capacità vera; questionario collegato o ridotto (D19); stato vuoto in «Studia ora»; data del piano in `esamiNoti()` e ritenzione; `occupato` con gli eventi dell'app e sessioni dentro `impagina()`; un solo ⋯ per riga di studio; conteggio «Ripassa» unico; `vaiStudio(vista)` globale.
- **Cluster chiusi (14):** U-019, U-027, U-054, U-055, U-056, U-057, U-058, U-083, U-142, U-153, U-185, U-186, U-187, U-194.
- **Gravità massima:** alta. **Ore stimate:** 41 (grezze 52,5).
- **File principali:** `src/07-pianiai.ts`, `src/07-studio.ts`, `src/08-viste.ts:350-357`, `src/su-richiesta/07-studiaoraui.ts`, `src/07-extra.ts`, `src/su-richiesta/07-componiquiz.ts`, `src/07-studiaora.ts`, `src/07-memoria.ts`, `src/06-notifiche.ts`, `src/07-coda.ts`.
- **Rischio di regressione:** alto: molti consumatori dello stesso dato; regressioni sui piani classici.
- **Test da aggiungere:** Studia ora propone le unità AI il primo giorno; «U1: 50%» in Statistiche/Errori/Preparazione; esame del piano in Esami e ritenzione; nessuna sessione sopra un evento; «Ripassa» uguale in Oggi, Studio e notifica.

### R10 — Biblioteca e materie come sorgente unica
- **Cosa si fa:** `Biblioteca.scegli()` e una sola via di aggiunta (FontiStudio e «Misura pagine» del Centro compresi); una sola `Biblioteca.fissaPagina()` per la mappa delle pagine; versioni dei PDF con tre esiti, mappa «da ricontrollare» e azioni sulle versioni conservate; helper «Dispositivo · Drive» per tutti gli import; sorgente unica delle materie senza predefinito, creata al salvataggio; parti di un libro; Panoramica con azioni; Cerca da un registro delle fonti; 📎 anche in modo testo.
- **Cluster chiusi (17):** U-035, U-036, U-037, U-052, U-053, U-061, U-093, U-095, U-164, U-165, U-166, U-167, U-189, U-202, U-204, U-205, K-08.
- **Gravità massima:** alta. **Ore stimate:** 59 (grezze 78).
- **File principali:** `src/su-richiesta/07-biblioteca*.ts`, `src/su-richiesta/07-fontistudioui.ts`, `src/su-richiesta/07-crea.ts`, `src/su-richiesta/07-centro.ts`, `src/su-richiesta/07-lettore.ts`, `src/08-viste.ts` (Cerca, import), `src/07-dominio.ts`, `src/07-extra.ts`, `src/06-drive.ts`, `src/07-appunti.ts`.
- **Rischio di regressione:** alto: tocca dati dei libri e delle materie usati da piani e quiz.
- **Test da aggiungere:** Libro in due parti → pagine giuste in lettore, quiz e piano; stesso PDF da FontiStudio e Biblioteca → un record; Cerca trova libri e carte; materia non preselezionata; rinomina propagata; nessuna materia orfana.

### R11 — Dominio letto dai dati
- **Cosa si fa:** Materie e archetipo da record, libri e piani; tutti i prompt via `Dominio.promptTutor` (ramo `07-dominio.ts:155-156` tolto); VISTE dell'assistente generate; Tabelle allineate (D13).
- **Cluster chiusi (3):** U-026, U-062, K-07.
- **Gravità massima:** media. **Ore stimate:** 10 (grezze 11,5).
- **File principali:** `src/07-dominio.ts`, `src/07-appunti.ts`, `src/07-spiegazioni.ts`, `src/07-rapido.ts`, `src/07-simulazioni.ts`, `src/07-aigen.ts`, `src/su-richiesta/07-audio.ts`, `src/07-assistente.ts`, `src/07-locale.ts`, `src/06-trova.ts`, `src/07-tabelle.ts`.
- **Rischio di regressione:** basso-medio: qualità dei prompt per il proprietario.
- **Test da aggiungere:** Test statico «nessun “semestre filtro”»; «apri la biblioteca» → Biblioteca; prompt intercettato con la materia dell'utente.

### R12 — Regola ⭐ di sistema
- **Cosa si fa:** Piloti resi robusti (`data-sezione`, evento `imc:esito`) e poi predefiniti (D3); `foglio()` a gruppi per strumenti del quiz ed editor evento; «?» generato da `ELENCO` in ogni scheda; impostazioni morte o doppie tolte da Altro; un solo «＋» per scheda; `vai()` con cronologia.
- **Cluster chiusi (18):** U-064, U-068, U-069, U-071, U-080, U-090, U-096, U-097, U-105, U-114, U-115, U-144, U-149, U-169, U-173, U-188, U-200, K-21. Tocca anche: U-056, U-085, U-074 (G2B-07).
- **Gravità massima:** media. **Ore stimate:** 39 (grezze 51,5).
- **File principali:** `src/08-viste.ts` (Altro), `src/su-richiesta/07-setpilota.ts`, `07-appuntipilota.ts`, `07-calpilota.ts`, `07-cartepilota.ts`, `07-quizpilota.ts`, `src/07-mano.ts`, `src/07-appunti.ts`, `src/su-richiesta/07-quizsessione.ts`, `src/09-main.ts`, `src/su-richiesta/07-aiuti.ts`, `src/05-editor.ts`.
- **Rischio di regressione:** medio: molte schermate; i test pilota esistenti vanno aggiornati.
- **Test da aggiungere:** Test automatico della regola ⭐ (≤ 5 azioni sorelle, ≤ 7 impostazioni, nessuno scorrimento orizzontale a 360) su Altro, Appunti a mano, editor evento; «?» presente in ogni scheda.

### R13 — Fondamenta grafiche
- **Cosa si fa:** Tappa 1 (circa 12 h): `flex: 1 1 auto` in `.bottoni`, outline e bordi su `--accento-testo`, bordo dei campi, `aria-label` in `riga()`, `aria-selected`/`aria-pressed`, area di tocco delle spunte, «Inizia» distinti, `@media print`. Tappa 2: scala `--sem-*` e `testoColore()` (D1), componente pulsante a 3 taglie, `statoVuoto()`, quiz a 360, minimo tipografico. Tappa 3: breakpoint 744 px e griglia a 2 colonne.
- **Cluster chiusi (23):** U-024, U-025, U-098, U-099, U-100, U-101, U-102, U-103, U-104, U-106, U-107, U-109, U-111, U-148, U-152, U-162, U-172, U-175, U-176, U-178, U-179, U-195, K-14.
- **Gravità massima:** media. **Ore stimate:** 53 (grezze 76,5).
- **File principali:** `public/style.css`, `src/04-componenti.ts`, `src/07-studio.ts`, `src/07-quizapp.ts`, `src/08-viste.ts`, `src/05-editor.ts`, `src/04-simboli.ts`.
- **Rischio di regressione:** medio: regressioni visive ovunque; serve il confronto a 360/768/1280.
- **Test da aggiungere:** `test/a11y.py` (contrasto computato, nomi, bersagli ≥ 24 px); foto di confronto a 360, 768, 1280 in chiaro e scuro; nessuna ellissi nei titoli.

### R14 — Calendario: tempo, serie, impaginazione, specchio, notifiche
- **Cosa si fa:** Minuti d'orologio; modulo `Serie` unico; `fine > da`; `impagina` con `maxCol`; .ics con RECURRENCE-ID/TZID/VTODO/VTIMEZONE; `GCal.allinea` incrementale con id hash; chiave ntfy con id evento, silenzio che non sposta oltre l'inizio, annullamento prima di spegnere o rigenerare; swipe che ignora `.gr-ev`.
- **Cluster chiusi (11):** U-013, U-014, U-015, U-016, U-017, U-018, U-066, U-070, U-146, K-03, K-04.
- **Gravità massima:** alta. **Ore stimate:** 28 (grezze 37,5).
- **File principali:** `src/06-gcal.ts`, `src/05-editor.ts`, `src/08-viste.ts`, `src/03-modello.ts:347-396`, `src/01-util.ts:69`, `src/06-notifiche.ts`.
- **Rischio di regressione:** alto: date, fusi e serie; dati dell'utente modificati da trascinamenti.
- **Test da aggiungere:** Giorno 25/10 e 28/03 (griglia e trascinamento); serie spostata tutta; eccezioni eliminate con la serie; .ics con RECURRENCE-ID e TZID; due eventi con lo stesso preavviso; evento 07:00 con silenzio; interruttore ntfy spento → POST di annullamento; 00:00 in Oggi.

### R15 — Pipeline di test bloccante
- **Cosa si fa:** `tutti.sh` con codice di uscita e timeout; `.mjs` in CI; E2E a gruppi con fumo a ogni push; `test/comune.py` (porta 0, rete chiusa); ruolo di prova esplicito e suite «host di produzione» su `*.localhost` o https, non su un host http qualsiasi che non è contesto sicuro (K-12, G2B-15); fixture sintetiche; `test/a11y.py`; asserzioni esatte; E2E dei flussi distruttivi; `prestazioni.py` con mediana e carico GRANDI; `test/cricchetti.mjs`.
- **Cluster chiusi (10):** U-038, U-039, U-112, U-120, U-121, U-122, U-123, U-130, K-12, K-20. Tocca anche: U-123 con K-12.
- **Gravità massima:** media. **Ore stimate:** 40 (grezze 53,5).
- **File principali:** `test/tutti.sh`, `.github/workflows/deploy-pages.yml`, `test/comune.py` (nuovo), `test/a11y.py` (nuovo), `test/prestazioni.py`, `test/*.py`, `src/06-drive.ts:398`, `CONSTRAINTS.md`, `docs/architettura/checklist-111.md`.
- **Rischio di regressione:** basso per l'utente; alto di rossi iniziali in CI (da mettere in conto).
- **Test da aggiungere:** È l'intervento che aggiunge i test: la CI fallisce se un E2E fallisce; 6 corse di `prestazioni.py` stabili; nessun E2E dipende da `/studio/` vero.

### R16 — Feedback onesto e azioni distruttive
- **Cosa si fa:** Schema «distruttiva = conferma o Annulla con conseguenze»; `avviso()` con il parametro `azioni` già esistente al posto di `alTocco`, `#avvisi role=status` all'avvio; servizi che restituiscono `{ok, fallite, motivo}`; `provaFornitore` per tutte le chiavi; messaggi senza gergo.
- **Cluster chiusi (8):** U-011, U-047, U-067, U-108, U-113, U-154, U-155, U-192. Tocca anche: U-084.
- **Gravità massima:** alta. **Ore stimate:** 14 (grezze 15,5).
- **File principali:** `src/04-componenti.ts:102-113`, `src/07-appunti.ts:253`, `src/07-carte.ts:405-411`, `src/07-tabelle.ts:208`, `src/08-viste.ts`, `src/06-notifiche.ts`, `src/06-gcal.ts:94`, `src/07-ia.ts`.
- **Rischio di regressione:** basso.
- **Test da aggiungere:** «Elimina appunto» → Annulla ripristina carte e memorie; avviso «Annulla» raggiungibile con Tab; ntfy offline → messaggio d'errore; «Prova» Gemini offline → «nessuna rete».

### R17 — Un solo archivio di testo e un solo campo rapido
- **Cosa si fa:** Note migrate negli Appunti (D10); campo rapido unico con `interpreta()`; `eRapida` che non unisce due richieste; carte con memoria trasferita al refuso; filtro dei segnaposto dei modelli; tetto giornaliero del ripasso appunti e poi un solo sistema sezioni/carte.
- **Cluster chiusi (11):** U-012, U-059, U-060, U-063, U-089, U-092, U-143, U-158, U-161, U-163, U-199.
- **Gravità massima:** alta. **Ore stimate:** 29 (grezze 37,5).
- **File principali:** `src/07-appunti.ts`, `src/07-carte.ts:111`, `src/05-editor.ts`, `src/08-viste.ts`, `src/07-rapido.ts`, `src/07-assistente.ts`, `src/07-locale.ts`, `src/07-coda.ts`.
- **Rischio di regressione:** alto: migrazione delle note e id delle carte con storia FSRS.
- **Test da aggiungere:** Refuso nel fronte → memoria conservata; migrazione note idempotente (due avvii); «domani alle 9 X e ricordami Y» → evento + promemoria; modelli che non creano carte; tetto del ripasso.

### R18 — Testi da un'unica fonte
- **Cosa si fa:** Risposte e messaggi che puntano agli id di `Aiuti.ELENCO`; `vaiA(gruppo, card)`; `plurale()`; correzione di `[object Object]`.
- **Cluster chiusi (2):** U-072, U-177. Tocca anche: U-071, U-154.
- **Gravità massima:** bassa. **Ore stimate:** 2,5 (grezze 3).
- **File principali:** `src/07-locale.ts`, `src/07-ia.ts`, `src/08-lungo.ts`, `src/su-richiesta/07-aiuti.ts`, `src/07-coda.ts`.
- **Rischio di regressione:** basso.
- **Test da aggiungere:** Unit di `plurale()`; test statico: ogni rimando a un percorso dell'interfaccia esiste in `ELENCO`.

### R19 — Coda dei quiz affidabile
- **Cosa si fa:** Un lavoratore di fondo per i lavori `in_coda` (avvio e `visibilitychange`); ordine da data; totale = unità spuntate × quantità con «Genera le N mancanti»; pillola parziale; filtro dei lavori di Verifica; `[hidden]` rispettato.
- **Cluster chiusi (6):** U-033, U-034, U-076, U-084, U-085, U-087.
- **Gravità massima:** alta. **Ore stimate:** 12 (grezze 16).
- **File principali:** `src/su-richiesta/07-codaquiz.ts`, `src/su-richiesta/07-codaquizui.ts`, `src/su-richiesta/07-cervelloquiz.ts`, `src/07-creaquiz.ts:425-460`, `src/09-main.ts:286`, `public/style.css:193`.
- **Rischio di regressione:** medio: lavori di fondo e quote AI.
- **Test da aggiungere:** Ricarica con lavori `in_coda` → ripartono; due corse → stesso ordine per data; HUD con unità mancanti; pillola «7/10 pronte».

### R20 — Moduli e chunk in ordine
- **Cosa si fa:** `chunks.json` unico da cui derivano build, `FILE` del SW e documentazione; chunk `coda-quiz.js`; tipi in `03-modello.ts`; tetti per gruppo e chunk uniti; utility in `01-util.ts` dopo misura; codice morto via (D11).
- **Cluster chiusi (8):** U-118, U-119, U-133, U-134, U-135, U-136, U-137, U-140. Tocca anche: U-132 (ora in R7).
- **Gravità massima:** bassa. **Ore stimate:** 27 (grezze 36,5).
- **File principali:** `build.mjs`, `public/sw.js`, `src/01-util.ts`, `src/su-richiesta/07-centro.ts`, `src/su-richiesta/07-cervelloquiz.ts`, `src/su-richiesta/07-centroui.ts`, `src/su-richiesta/07-conservati.ts`, `07-pianoclassico.ts`, `07-revisionepagine.ts`, `src/07-mediastore.ts`, `docs/MANUTENZIONE.md`, `test/prestazioni.py`.
- **Rischio di regressione:** medio: la build e il precache dipendono dalla tabella.
- **Test da aggiungere:** Ogni `dist/*.js` è in `FILE` o in un'esclusione esplicita; pesi per gruppo; la build fallisce se un chunk non è registrato.

### R21 — Service worker corretto e avvio leggero
- **Cosa si fa:** Cache-first dentro la versione con precache completo generato; `salva` solo per `/studio/`; ripiego su `index.html` solo per le navigazioni; `caricaChunk` che rifiuta un modulo assente; cache dati con prefisso conservato; versione dell'app nel worker; avvio senza `preparazione.js`, GSI e pacchetti in serie; font precaricati.
- **Cluster chiusi (5):** U-049, U-170, U-180, U-183, K-09.
- **Gravità massima:** media. **Ore stimate:** 11 (grezze 14,5).
- **File principali:** `public/sw.js`, `build.mjs`, `src/07-sezionispiegazione.ts:20-27`, `src/09-main.ts:283,351,370`, `src/07-studiaora.ts:20-22`, `src/07-studio.ts:134-140`, `src/06-drive.ts:351-355`, `public/index.html`.
- **Rischio di regressione:** alto: un errore nel SW blocca gli utenti su una versione o li lascia senza app offline; serve il banner «Aggiorna» evidente (D2).
- **Test da aggiungere:** Rilascio simulato come CRITICO t2: niente versioni mescolate; chunk mancante offline → errore gestito; avvio a caldo con 304; `imc-testo-pdf` conservata dopo l'aggiornamento.

### R22 — Prestazioni coi dati grandi
- **Cosa si fa:** Serie che partono vicino a `da`; memo per `Stato.ver` e per giorno (appunti, mazzi, Cerca) e poi versione per tipo; lavori d'avvio dopo il primo disegno; sync Drive saltata se la firma è uguale; banca del quiz per microstep.
- **Cluster chiusi (4):** U-147, U-181, U-182, U-184.
- **Gravità massima:** media. **Ore stimate:** 11 (grezze 13).
- **File principali:** `src/03-modello.ts:199-205,320-393`, `src/07-appunti.ts`, `src/07-coda.ts`, `src/07-carte.ts:29`, `src/08-viste.ts:442-459`, `src/06-drive.ts:287-348`, `src/09-main.ts:268-297`, `src/07-quizapp.ts:31-38`, `build.mjs:118-128`.
- **Rischio di regressione:** medio: memo non invalidata (dopo mezzanotte) o serie con `count` sbagliate.
- **Test da aggiungere:** Carico GRANDI in `prestazioni.py`: Oggi < 130 ms, salvataggio sull'Agenda; memo che cambia al cambio di giorno; serie con `count` e `until` uguali a prima; nessun download Drive se nulla è cambiato.

**Ordine consigliato** (perdita dati e sicurezza prima, poi rapporto beneficio/costo): vittorie rapide (§6) → R1 → R2 → R7 (tampone già nelle vittorie) → R16 → R5 → R14 → R6 → R3 + R22 → R21 → R19 → R15 (in parallelo, prima di R8/R9/R10) → R9 → R8 → R10 → R17 → R13 → R12 → R11 → R4 → R18 → R20.

---

## 4. Decisioni per l'utente

Contraddizioni ancora aperte e scelte che la verifica ha mostrato essere di design, non di codice. Ogni voce: domanda, opzioni, raccomandazione.

| # | Origine | Domanda | Opzioni | Raccomandazione |
|---|---|---|---|---|
| D1 | C2 | Colori dei voti delle flashcard e colori semantici: 4 colori pieni con testo bianco (X3) o una scala unica `--sem-*` con fondo chiaro e testo scuro (X4)? | (a) scala `--sem-*` per tutta l'app, voti derivati da lì; (b) 4 pieni scuriti fino a 4,5:1; (c) lasciare | (a): chiude insieme U-024, U-099 e U-179 e dà una sola regola per i colori |
| D2 | X6-01, K-09 | Service worker cache-first: l'app si apre subito anche con rete debole, ma resta sulla versione vecchia finché non si tocca «Aggiorna». Va bene? | (a) cache-first con banner «Aggiorna» ben visibile; (b) rete con attesa massima di 1,5 s poi cache; (c) lasciare «rete prima» | (a), insieme alla correzione di K-09 (niente versioni mescolate) |
| D3 | C12, K-21 | Promuovere SetPilota, AppuntiPilota e CalPilota da «in prova» a predefiniti, visto che sono la correzione pronta della regola ⭐? | (a) prima renderli robusti (`data-sezione`, evento `imc:esito`), poi predefiniti; (b) predefiniti subito; (c) restano in prova e la regola ⭐ si risolve nelle viste | (a): oggi dipendono dal testo dei titoli e sfarfallano |
| D4 | C13 | Secondo «Inizia» di Oggi (card Ripassa): che testo e che stile? | (a) «Ripassa ora (3 min)» come pulsante neutro (F1-04); (b) link «Ripassa tutti» (X4-09) | (a): resta un bersaglio grande da tocco, nome distinto, una sola azione piena per schermata |
| D5 | C5 | Modello dati dell'archivio quiz | (a) un record per domanda con `pianoId`, `uid`, `bloomLevel`; (b) un `qcreato` per unità con chiave `pianoId+uid`; (c) solo una facciata, archivi invariati | (c) subito come passo di R8, con (a) come obiettivo. 13/12: (a) fatto sul ramo per i quiz creati in app (strada A, doppia scrittura, Bloom con segno «stimato», `docs/architettura/d5-archivio-unico.md`). Correzione: (a) non era l'unica via per U-082, perché `bloomLevel` e `Neuro.bloom` esistevano già; ora però il livello sta su ogni record e il filtro per unità e livello non apre i quiz |
| D6 | C6 | Strict Privacy: segnare Gemini gratuito come «addestra sui dati» fa comparire la casella, ma attivarla toglie l'unico fornitore della lettura della scrittura a mano e delle pagine | (a) casella spenta di base con avviso su cosa si perde; (b) accesa di base per materiali clinici; (c) lasciare inerte | (a) |
| D7 | C7 | Scope Google Drive: tenere `drive.readonly` (serve alla ricerca dei pacchetti in tutto il Drive) o passare a `drive.file` + Picker? | (a) tenere e scriverlo in `docs/DECISIONI.md`; (b) `drive.file` + Picker (contro la scelta «niente Picker») | (a), rivedendo la ricerca automatica (K-19) perché chieda conferma |
| D8 | U-040, U-125 | Clickjacking e CSP: GitHub Pages non permette header (`frame-ancestors` non vale in un meta) e l'origine è condivisa | (a) frame-busting in JS e CSP più stretta nel meta; (b) spostare su un host con header e dominio proprio | (a) ora; (b) solo se si vuole una CSP vera |
| D9 | C10 | Soglia dei bersagli da tocco in `CONSTRAINTS.md` | (a) minimo 24 px (WCAG 2.5.8), obiettivo 44 px per i controlli principali su iPad; (b) 44 px ovunque | (a) |
| D10 | U-059 | Note di Altro e Appunti: un solo archivio? | (a) migrazione idempotente delle note negli Appunti e «Nota» che apre un appunto; (b) solo «Nota» → appunto, vecchie note in sola lettura; (c) lasciare | (a), come la migrazione N1 già fatta |
| D11 | C16, U-133 | `RevisionePagine` non ha chiamanti ma `CONSTRAINTS.md` la descrive attiva | (a) toglierla e correggere CONSTRAINTS; (b) collegarla alla Biblioteca | (a), salvo un uso previsto a breve |
| D12 | U-081 | Carta comparativa dopo un'illusione di competenza: oggi il fronte dice qual è la risposta giusta (scelta dichiarata) | (a) fronte ««A» o «B»? Perché?» senza dire quale; (b) lasciare | (a): conserva il richiamo attivo |
| D13 | K-07 (regola di allineamento) | Tabelle: archivio parallelo. Confermare uno per uno: (a) righe con data in Agenda/Giorno/Settimana o solo testo corretto; (b) togliere il modello «Studio»; (c) colonna Materia dal selettore unico | tre interventi indipendenti | (c) sì, (b) sì, (a) per ora solo il testo corretto |
| D14 | C3 | Appunti: un solo «Nuovo» | (a) tenere il FAB e togliere «＋ Nuovo appunto» (X4-03); (b) tenere il pulsante (F5-05) | (a), coerente con le altre schede |
| D15 | C4 | Dove sta «＋ Crea piano» | (a) `Crea.apri('piano')` unico e via gli altri; (b) nel ⋯ del piano; (c) nella tendina dei piani | (a) |
| D16 | C18, U-007 | Ripristino del backup: sovrascrive anche le modifiche recenti fatte su altri dispositivi | (a) «Ripristina» esplicito con conferma che lo dice e riepilogo; (b) ripristinare solo i record mancanti o eliminati | (a), con (b) come opzione nel dialogo |
| D17 | U-064 | «Chiudi la giornata» spenta di base dalla v0.60 | (a) resta spenta e si toglie dalla notifica serale; (b) torna accesa | (a) |
| D18 | U-114 | Campione #2f6bea che non cambia colore per la migrazione voluta | (a) sostituirlo con un altro blu; (b) toglierlo | (a) |
| D19 | U-185 (G2A-01), U-133 (G2A-15) | Questionario del piano AI: cronotipo, reazione all'errore e «🎯 3 domande» non cambiano il piano (il codice che li userebbe, `allocaGiornata`, non è mai chiamato) | (a) collegarli (cronotipo nei picchi, BRAC come blocco massimo, `w_faded`); (b) toglierli e lasciare età, sonno e pausa; (c) lasciare com'è | (b) subito (meno domande, nessuna promessa falsa), (a) solo se l'utente vuole quel tipo di personalizzazione |
| D20 | U-196 (G2B-06) | Calcolatrice: «50+10%» dà 50,1; iPhone e Windows danno 55 | (a) convenzione comune (percentuale del primo operando); (b) tenere l'attuale e dirlo | (a) |

### 4.1 Contraddizioni chiuse senza decisione

- **C1** (content-visibility contro lag dell'Agenda): sciolta da V5. Prima `content-visibility` su `.agenda-giorno` e Agenda a 14 giorni (X6-05), poi via la regola da `.voce-lista` (U-110). In R3.
- **C17** (costo di `disegna()`): sciolta da V5. 21 ms coi dati piccoli, 157–224 ms coi GRANDI a CPU 4×. Non era una contraddizione.
- **C8**: azione, non scelta. Aggiungere l'editor a mano alla matrice di `test/a11y.py` (R15).
- **C9**: non è una contraddizione (assi diversi). R2 tiene l'aspetto del foglio e cambia la semantica.
- **C11**: ridimensionata. Le utility non sono duplicate a livello di dichiarazioni (V5/X6); `app.js` ha 4,5 KB di margine. Misurare prima di spostare (R20).
- **C14**, **C15**: azioni. Correggere la checklist (#17, #50, #59, #79, #95) e rimettere la guardia della copertura 16/16 (R15, K-20).

---

## 5. Conteggi

**Problemi validi: 223** = 178 cluster di UNIFICATO (179 meno U-065) + 5 nuovi da X6 (U-180…U-184) + 21 nuovi dal secondo giro (U-185…U-205) + 19 K (21 meno K-05 e K-16, fusi). I 35 reperti G2: 21 nuovi, 14 fusi (§7). I 24 reperti X6 stanno dentro 13 cluster (5 nuovi e 8 esistenti) (§1.4).

### 5.1 Per gravità finale

| Gravità | Problemi | di cui U-001…U-179 | U-180…U-184 (X6) | U-185…U-205 (G2) | K |
|---|---|---|---|---|---|
| alta | 24 | 21 | 0 | 1 | 2 |
| media | 107 | 85 | 3 | 10 | 9 |
| bassa | 92 | 72 | 2 | 10 | 8 |
| **totale** | **223** | | | | |

Da riverificare su *.localhost o https (G2A in modalità ospite su http): 11 problemi.

Confronto con UNIFICATO (179 cluster): alta 39 → 24, media 84 → 107, bassa 56 → 92 (su 223 problemi).

### 5.2 Per verdetto

| Verdetto | Problemi |
|---|---|
| CONF | 108 |
| CONF-CODICE | 16 |
| PARZ | 44 |
| non verificato | 55 |

Nota: per i K (critico) e per U-185…U-205 (squadre G2A e G2B) «CONF» e «CONF-CODICE» non vengono da un verificatore avversario; 21 problemi G2 sono tutti CONF, di cui una parte da riverificare (§5.1). I «non verificato» sono 53 cluster bassi di UNIFICATO e 2 cluster nuovi di reperti X6 bassi.

### 5.3 Per livello

| Livello | Problemi |
|---|---|
| F | 93 |
| A | 46 |
| F+A | 37 |
| G | 22 |
| F+G | 18 |
| A+G | 6 |
| F+A+G | 1 |

Per singolo livello (un problema può averne più di uno): F 149, A 90, G 47.

### 5.4 Per categoria (un problema può averne più di una)

| Categoria | Problemi | di cui alta |
|---|---|---|
| difetto v0.74.0 | 72 | 11 |
| doppione/archivio unico | 42 | 1 |
| grafica | 29 | 1 |
| pulizia codice | 21 | 1 |
| sicurezza | 20 | 2 |
| accessibilità | 20 | 1 |
| perdita dati | 18 | 12 |
| prestazioni | 18 | 1 |
| sincronizzazione | 14 | 2 |
| regola ⭐ menu | 14 | 0 |
| test | 12 | 1 |

### 5.5 Per effort finale

S 134 · M 74 · L 15. Ore grezze 751; stimate con le riduzioni degli interventi radice 584,5 (circa 73 giornate da 8 h di lavoro agente).

### 5.6 Confutati

3 voci intere: **U-065**, **X6-15** (come difetto per l'utente), **K-20 nella parte su `CLAUDE.md`**. Più 20 parti di cluster confutate o ridimensionate (§2). Nessun cluster alto è stato confutato per intero.

---

## 6. Vittorie rapide

Problemi di gravità alta o media con effort S e correzione già chiara, in ordine di gravità e poi di intervento. Totale stimato in fondo.

| ID | Gravità | Titolo | Intervento | Correzione |
|---|---|---|---|---|
| U-006 | alta | Appunti: testo e tratti persi se l'app va in background o si ricarica entro 1,5 s dall'ultima pausa | R2 | `salvaOra()` su `visibilitychange` (hidden) e `pagehide`; `pushState` facoltativo, con R2 |
| U-010 | alta | Fogli che si chiudono (sfondo, Esc) senza salvare né chiedere; nota svuotata = eliminata | R2 | In `foglio()`, se c'è `opz.salva` e il modulo è cambiato, su sfondo/Esc chiedere «Salvare?» o salvare in automatico; nota svuotata = domanda |
| U-001 | alta | XSS in `htmlCarta`: l'alt delle immagini Markdown esce dall'attributo; funzione senza test | R6 | Prima di `md()` mettere alt e src in un array e lasciare solo l'indice; reinserirli con `esc(alt)`. Test unitario con il payload di X2. Non serve aspettare `pulisciHtml()` |
| U-003 | alta | La cache PDF (10 file, LRU) cancella i PDF locali della Biblioteca, unica copia | R7 | Tampone: escludere le chiavi `locale-*` dallo sfratto e chiamare `navigator.storage.persist()`; poi la cache separata di R7 |
| U-028 | alta | Quiz di «Prepara i quiz dell'esame» trattati come esercizi a numeri: niente Consolida, «Tutto solido» al 50% | R8 | Due correzioni: togliere `gen: true` in `daCervello` e non aprire ogni `qcreato` con la funzione `gen` |
| U-037 | alta | «Appunto da questa pagina» apre una schermata vuota e non salva | R10 | `apriAppunto(undefined, {titolo, testo, sub})` |
| U-016 | alta | Notifiche ntfy: eventi dello stesso giorno con lo stesso preavviso si sovrascrivono; rinvii a ogni giro | R14 | Chiave `'ev:'+o.ev.id+':'+o.chiave+':'+min` e pulizia silenziosa dei vecchi `ntf-` |
| U-011 (+K-05, G2B-01) | alta | Azioni distruttive senza conferma né Annulla: «Elimina appunto», «Sostituisci il testo» della trascrizione (cancella testo e flashcard con avviso «Testo aggiunto»), «Elimina mazzo e carte», «Elimina riga», «Termina» sessione | R16 | `chiedi()` con conseguenze (righe e carte perse) o avviso con Annulla che ripristina testo, carte e lapidi (snapshot prima di `salvaOra`); per la trascrizione valutare di lasciare solo «Aggiungi»; tocca anche U-012 |
| K-01 | alta | Argomenti di un corso: dopo un'eliminazione nasce una chiave doppia ed eliminarne uno cancella anche l'altro (con progressi e FSRS) | singolo | `n = '1.' + (max numeri esistenti + 1)`; eliminare per indice; all'avvio rinumerare le chiavi doppie; E2E aggiungi 3, elimina il 2°, aggiungi, elimina l'ultimo |
| U-023 | media | `tendina()`: menu senza fuoco, in fondo al DOM, senza frecce | R2 | Copiare `08-lungo.ts:55` (fuoco sulla prima voce) più frecce, Home/End e Tab che chiude |
| U-091 | media | Con Drive collegato «Salvare su Drive?» a ogni chiusura finché si rifiuta | R2 | Ricordare il «no» (per appunto o globale «Sempre/Mai/Chiedi») |
| U-022 | media | Quiz: esito della risposta non annunciato, puntini solo colore | R3 | `role=status` sul verdetto o fuoco su `#qz-why` dopo il ridisegno; `aria-label` sui puntini |
| U-110 | media | `content-visibility:auto` lascia 83 voci dell'Agenda su 107 senza nome | R3 | Regola spostata su `.agenda-giorno` dopo l'accorciamento dell'Agenda (C1 sciolta) |
| U-094 | media | Reimportare un appunto da Drive sovrascrive le modifiche fatte nell'app | R4 | Se `a.updatedAt` è più recente di `fonte.agg`, salvare una copia «(conflitto)»; dialogo Tieni/Prendi/Entrambe dopo (M) |
| U-008 | media | «Esci soltanto» non sincronizza, il timer resta vivo, il token si riprende da solo | R5 | `await sincronizza` in `esci(false)`, `clearTimeout(timerSync)` e flag «uscito» in `logout` |
| U-116 | media | «Sincronizza ora» apre il login Google invece di sincronizzare | R5 | Riusare `Drive.collegato ? sincronizza(false) : login()` di `08-lungo.ts:84` |
| U-002 | media | Il quiz HTML in sandbox scrive record `quizesito`/`domanda`/`spiegazione`, consuma quota AI e apre popup fuori sandbox | R6 | Validare forma e lunghezza dei messaggi, limitare `spiega-chiedi` (1 ogni 2 s), togliere `allow-popups-to-escape-sandbox` |
| U-031 | media | «Ricalcola da oggi» stacca i quiz dalle voci del piano | R8 | Salvare `uid` in `CreaQuiz.avvia` (`quizpiano.ts:83` lo controlla già) e migrare `voceId` → `uid` |
| U-032 | media | Con una chiave diversa da Groq/Gemini «Genera il quiz» apre in silenzio «Le scrivo io» | R8 | `IA.pronta()` unica basata su `snapshotQuote()` |
| U-078 | media | «Chiudi» del quiz porta a «Quiz creati in app» | R8 | Parametro `chiudi?` in `apri(r, chiudi?)` passato ad `avviaTentativo` |
| U-086 | media | Quiz creato da un capitolo intitolato col nome del libro | R8 | In `conferma(f)`: `c.libro && !c.p ? f.titolo : c.t` per argomento e titolo (anche in `leggero`) |
| U-057 | media | Voci del piano AI: ora e durata ripetute, date ISO e codici nelle etichette | R9 | ✅ 08/12 (vedi tabella di marcia) |
| U-058 | media | Andare a Studio non azzera la sotto-vista: «In ritardo» apre il posto sbagliato | R9 | `vaiStudio(vista)` globale; pilota: `studio('piano')` |
| U-186 (G2A-02) | media | Chi studia la sera non crea il piano: fascia tagliata alle 21:30 senza avviso; il rimedio «Aggiungi minuti» alza le ore e non le finestre (ciclo senza uscita) | R9 | Limite serale come preferenza (predefinita 21:30, fino a 24:00) e detto sotto «Alle»; rimedio che allunga la fascia o non viene proposto quando il limite è la fascia |
| U-194 (G2B-04) | media | Da ospite con il piano vuoto «Studia ora» avvia 50 minuti di solo «Richiamo finale» | R9 | Contare solo le voci di studio; se zero, stato vuoto con «Crea un piano» / «Scegli un capitolo dalla Biblioteca» |
| K-08 (+G2A-11) | media | Editor del corso: Invio su «+ Materia» crea materie orfane, la rinomina non aggiorna il record, `nuovoCodice` duplica i codici; anche il wizard del piano crea la materia a un tentativo annullato e salva un profilo di salute mai compilato (famiglia K-18) | R10 | Creare o riusare la materia solo al salvataggio con `materiaPerNome`; la rinomina aggiorna anche il record `materia`; salvare il profilo solo se l'utente ha cambiato una risposta |
| U-202 (G2B-14) | media | Biblioteca: Annulla o Esc sulla domanda di versione crea un libro doppione «Titolo (2)» | R10 | Tre esiti distinti, Annulla non aggiunge nulla; E2E del flusso di versione |
| U-062 | media | L'assistente non conosce la Biblioteca | R11 | `biblioteca` in VISTE e prompt generato da `Object.keys(VISTE)` |
| U-071 | media | Aiuti e «?» irraggiungibili fuori da Oggi e Studio | R12 (R18) | Condizione `ELENCO.some(a => a.dove.includes(UI.scheda))`; voci `dove:['cal']` per i gesti |
| U-096 | media | «＋» della testata: in Biblioteca e Altro apre Evento; in Studio doppione di «Crea» | R12 | In `nuovo`: `biblioteca` → aggiunta libro; nascondere ＋ in `altro` e `studio` |
| U-105 | media | Aspetto: due interruttori «in prova» con archivi diversi; 8 controlli visibili | R12 | Un solo «Aspetto in prova» con una preferenza nel record; Modalità esame fuori dallo Stile |
| U-114 | media | Il campione blu #2f6bea non cambia colore (migrazione voluta); nessun campione attivo | R12 | Togliere #2f6bea da `ACCENTI` e portare il preset «Predefinito» a #0f6e78 |
| U-115 | media | Interruttori «Promemoria» e «Note» in «Sezioni nella barra» senza effetto | R12 | Togliere le due righe e `note` da `PRESET_BASE.Minimal` |
| U-188 (G2A-04) | media | Wizard del piano: le domande del questionario escono dal foglio (menu a x = 396–634 a 360 px) e «Avanzate» mostra 15 impostazioni senza aiuto | R12 | Questionario in un `foglio()` a parte, voce `paiavanzate` in `ELENCO`; `.riga-eti { flex: 0 1 auto; min-width: 0; white-space: normal }`; test `scrollWidth <= clientWidth` a 360 |
| U-025 | media | A 360 px i pulsanti in `.bottoni` si schiacciano e tagliano il testo («Cr/pia», Appunti) | R13 | `.bottoni .btn { flex: 1 1 auto; min-width: 7.5rem }` (1 riga); poi ⋯ con voce in `ELENCO` |
| U-098 | media | Troppi primari pieni; due «Inizia» con lo stesso nome e azioni diverse | R13 | `aria-label` distinto e `.neutro` per l'«Inizia» di Ripassa (testo e stile: decisione D4) |
| U-102 | media | Bersagli piccoli: chip della fascia 38×15, spunte 26, caselle 20 | R13 | `.spunta::before { inset: -9px }` (bersaglio 44, disegno 26); `min-height: 24px` su `.mese-chip` nella fascia (soglie: D9) |
| U-106 | media | Campi e interruttori senza nome accessibile (orari dell'evento, chiavi, colori della penna) | R13 | In `riga()`: `aria-label` = etichetta + « (ora)» dal secondo controllo; `aria-label` sui campi chiave |
| U-107 | media | Stato selezionato o premuto non esposto (tab del calendario, chip della certezza) | R13 | `aria-selected` in 2 punti e `aria-pressed` nella certezza; componente `segmenti()` dopo (M) |
| U-109 | media | Indicatore di fuoco a 2,89:1 nel tema scuro | R13 | Outline e bordo a fuoco su `--accento-testo` |
| U-111 | media | Campi di testo e select senza bordo visibile (1,14:1) | R13 | Bordo con `color-mix` ≥ 3:1 |
| U-195 (G2B-05) | media | Calcolatrice del quiz a 360 px: la riga del tasto «=» è fuori schermo e il pannello copre la domanda | R13 | Su schermi bassi foglio a tutta altezza, display in alto e righe da 44 px; funzioni scientifiche al posto dei tasti base |
| K-03 | media | Promemoria degli eventi spostati dal «silenzio» dopo l'inizio dell'evento, con testo falso | R14 | Per gli eventi anticipare all'inizio del silenzio o scartare; testo assoluto «alle 07:00» |
| K-04 | media | Spegnere le notifiche o rigenerare il codice non ferma quelle già programmate (fino a 72 h) | R14 | Prima di spegnere o rigenerare mandare la sostituzione «✕ Annullato» per ogni registro futuro; correggere il testo |
| U-017 | media | Trascinare un evento al tocco cambia anche settimana | R14 | In `touchstart` della pagina ignorare `e.target.closest('.gr-ev')` (1 riga) |
| U-066 | media | Un evento che finisce alle 00:00 compare il giorno dopo ma non in Oggi | R14 | `fine > da` (con `inizio >= da`) a `:370` e `:377` |
| K-12 | media | Tutte le prove e gli E2E girano come «proprietario senza account» su 127.0.0.1, che in produzione non esiste | R15 | Ruolo di prova esplicito `?ruolo=owner/ospite` fuori produzione; suite «host di produzione» con `--host-resolver-rules` |
| U-047 (+G2A-09, G2A-16) | media | Errori dei servizi esterni ingoiati (ntfy, specchio, indice, copia del codice); «Verifica le citazioni» dell'ospite mostra «google is not defined»; «Leggi Google Calendar» ignorato in silenzio senza Drive | R16 | Servizi che restituiscono `{ok, fallite, motivo}` e messaggi veri; senza Drive aprire il selettore di file e spegnere la casella Google con «Collega Google per usarla» |
| U-067 | media | Avvisi: «tocca per annullare» solo al tocco e anche a quiz chiuso, massimo 2, regione live tardiva | R16 | Usare il parametro `azioni` già esistente (vero `<button>`) nei ~15 `alTocco`; `#avvisi role=status` all'avvio; togliere `toastAnnulla` alla chiusura del visore |
| U-108 | media | Spunte «fatto» senza Annulla; sui ricorrenti un tocco sposta la scadenza senza ritorno | R16 | Avviso «Fatto · Annulla» che ripristina la scadenza; nome dinamico per la voce del piano |
| U-060 | media | Promemoria creato da Oggi › ＋ senza scadenza, assente in Oggi | R17 | Passare `oggi()` quando `UI.scheda==='oggi'` |
| U-063 | media | L'aggiunta rapida unisce due richieste in un solo promemoria | R17 | In `eRapida`: se `Locale.capisci(f).length > 1` restituire false |
| U-033 | media | «Prepara i quiz dell'esame» non segue l'ordine del calendario | R19 | `ora + i` in `lavoriDaPiano` (o campo `ordine`) |
| U-084 | media | La pillola d'errore della generazione ignora le domande già pronte | R19 | Nel catch, se il record ha domande: «7/10 pronte · 3 non riuscite — Apri / Riprova» |
| U-085 | media | Foglio della coda: Step/Microstep visibili anche col piano (`hidden` battuto da `display:flex`) | R19 | `.chips[hidden]{display:none}`; valutare `[hidden]{display:none!important}` globale dopo prova su tutte le schermate |
| U-180 (X6-01) | media | Service worker «rete prima»: l'avvio a caldo non usa la cache (4G −0,3 s, lie-fi −6 s) | R21 | Cache-first dentro la versione con precache completo generato da `build.mjs` e banner «Aggiorna» evidente (D2) |
| U-147 (+X6-02, X6-08) | media | Serie ricorrenti srotolate dall'inizio: Oggi 224 → 102 ms coi dati grandi; long task all'avvio | R22 | Far partire la serie vicino a `da` (escludendo `count` o calcolando `emesse`); `controllaAvvisi`/`Notifiche.programma` dopo il primo disegno |
| U-182 (X6-12) | media | La sync Drive scarica e ricarica tutto `dati.json` a ogni modifica | R22 | Se `firmaDati` è uguale all'ultimo sync saltare download e unione e caricare solo se ci sono `updatedAt > ultimoSync`; sync a delta (L) dopo |
| K-06 | media | Tabelle: reimportare lo stesso CSV o Google Sheet raddoppia le righe | singolo | Sheet: sostituire le righe con la stessa `origine`; CSV: «Aggiungi / Sostituisci / Aggiorna per prima colonna» |
| K-10 | media | Liste troncate: Errori oltre 60 e carte oltre 200 irraggiungibili | singolo | «Mostra altre N» ripetibile e filtro di testo nel mazzo |
| K-11 | media | Primo avvio da ospite: la configurazione finisce nel Centro di creazione, Oggi indica un altro percorso | singolo | Dopo «Completa» aprire il passo 1 della guida (Biblioteca) o «Cosa vuoi fare adesso?» con le 3 voci |
| U-079 | media | «Riduci il tempo» mette in pausa la sessione; Annulla non riprende | singolo | Pausa solo dentro `salva()`, non all'apertura del foglio |
| U-193 (G2B-02) | media | Sessione di studio: la seconda pausa non parte (tutte le pause hanno la stessa chiave) | singolo | Chiave unica per pausa (indice o uid); test delle transizioni con 2 pause |
| U-196 (G2B-06) | media | Calcolatrice: «±» su un risultato esponenziale dà un numero sbagliato senza errore; «%» diverso dalle calcolatrici comuni | singolo | `ultimoNumero` con mantissa ed esponente (o «±» sul risultato); convenzione di «%» dichiarata (D20); test Node |

**64 vittorie rapide** (9 alte, 55 medie), circa 96 h grezze; molte si fanno nello stesso file (per esempio U-016, K-03, K-04 in `06-notifiche.ts`; U-085 e U-033 nella coda), quindi realisticamente circa 70 h.

Da aggiungere come primi passi S di interventi più grandi (non contati sopra perché il cluster resta M o L): U-020 (ripristino del fuoco con `data-fid`), U-019 (`occupato` con gli eventi dell'app), U-054 (`esamiNoti` + ritenzione), U-059 («Nota» → `apriAppunto()`), U-052 (FontiStudio → `daDispositivo`), U-061 (togliere il «Nessun risultato» tardivo), U-075 (export con `pacchetto(l)`), U-077 (statq in «Modifica»), U-088 (`execCommand('insertText')`), U-099 (togliere `--ok` in `.qz`), U-100 (fondere le regole `.btn`), U-113 (`provaFornitore('gemini')`), U-121 (`test/comune.py`), U-124 (listener di Drive che aggiorna solo `.sync-ind`), U-034 (correggere il testo «La coda riprende»).

---

## 7. Secondo giro (G2A, G2B): dove sono finiti i reperti

35 reperti: 21 con causa nuova (U-185…U-205), 14 fusi in cluster esistenti come indicato dalle squadre. Gravità di partenza G2: alta 2 (G2A-03, G2B-01) · media 15 · bassa 18.

| Reperto G2 | Gravità G2 | Destinazione | Intervento | Nota |
|---|---|---|---|---|
| G2A-01 | media | **U-185** nuovo | R9 | da riverificare; decisione D19 |
| G2A-02 | media | **U-186** nuovo | R9 | da riverificare |
| G2A-03 | alta | **U-187** nuovo | R9 | da riverificare; alta confermata (piano impossibile in automatico) |
| G2A-04 | media | **U-188** nuovo | R12 | da riverificare |
| G2A-05 | media | fuso in U-052 | R10 | mappa delle pagine; aggiunge «perdita dati» |
| G2A-06 | media | **U-189** nuovo | R10 | da riverificare |
| G2A-07 | media | fuso in U-075 | R8 | editor a 5 opzioni contro Centro a 4 |
| G2A-08 | media | fuso in U-027 | R9 | Verifica dalla lettura irraggiungibile per l'ospite |
| G2A-09 | bassa | fuso in U-047 | R16 | da riverificare su *.localhost o https |
| G2A-10 | bassa | fuso in U-150 | R2 | da riverificare |
| G2A-11 | bassa | fuso in K-08 (e K-18) | R10 | materia creata da un tentativo annullato; profilo salvato senza risposte |
| G2A-12 | bassa | **U-190** nuovo | singolo | provato da proprietario su 127.0.0.1 (contesto sicuro) |
| G2A-13 | bassa | **U-191** nuovo | singolo | da riverificare |
| G2A-14 | bassa | **U-192** nuovo | R16 | da riverificare |
| G2A-15 | bassa | fuso in U-133 | R20 | `allocaGiornata` e commenti falsi; D19 |
| G2A-16 | bassa | fuso in U-047 | R16 | solo codice |
| G2B-01 | alta | fuso in U-011 (tocca U-012) | R16 | «Sostituisci il testo» cancella testo e flashcard |
| G2B-02 | media | **U-193** nuovo | singolo |  |
| G2B-03 | media | fuso in U-027 | R9 | minuti della sessione sulla prima voce |
| G2B-04 | media | **U-194** nuovo | R9 |  |
| G2B-05 | media | **U-195** nuovo | R13 |  |
| G2B-06 | media | **U-196** nuovo | singolo | D20 per «%» |
| G2B-07 | media | fuso in U-074 | R8 (R12) | regola ⭐ violata dal modulo leggero |
| G2B-08 | bassa | **U-197** nuovo | singolo |  |
| G2B-09 | bassa | **U-198** nuovo | singolo |  |
| G2B-10 | bassa | fuso in U-073 | R8 | Prova a freddo nella sessione |
| G2B-11 | bassa | **U-199** nuovo | R17 |  |
| G2B-12 | bassa | **U-200** nuovo | R12 |  |
| G2B-13 | bassa | **U-201** nuovo | singolo |  |
| G2B-14 | media | **U-202** nuovo | R10 |  |
| G2B-15 | bassa | **U-203** nuovo | singolo | nota di metodo per K-12 |
| G2B-16 | media | **U-204** nuovo | R10 |  |
| G2B-17 | bassa | **U-205** nuovo | R10 |  |
| G2B-18 | bassa | fuso in U-133 | R20 |  |
| G2B-19 | bassa | fuso in U-027 | R9 | «Punti deboli per tipo» |

Cluster esistenti aggravati dal secondo giro (gravità invariata salvo dove detto): U-011 (resta alta, ora anche la trascrizione che cancella testo e carte), U-027 (resta alta, si allarga a Verifica dalla lettura, minuti di sessione e Progressi), U-052 (aggiunge «perdita dati» per la mappa delle pagine), U-133 (effort S → M).

Nota di metodo per K-12: per simulare la produzione usare `*.localhost` (contesto sicuro, ruolo ospite) o https; un host http qualsiasi toglie `navigator.locks` e nessun quiz si apre (U-203). I reperti G2A marcati vanno riprovati così.

