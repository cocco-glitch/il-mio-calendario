HANDOFF-ATTIVO — unico file di passaggio consegne (versione compatta)

> **Regola del file (decisa dall'utente il 18/12/2026, «Fase 0: riduci l'handoff a 20 KB»):** questo file resta **sotto i 20 KB**. Contiene solo stato, prossimo lavoro, decisioni aperte, regole vive e comandi. **Si sostituisce, non si accoda:** a ogni aggiornamento si riscrive la sezione «1. Stato» (niente righe «Precedente:») e si spuntano o tolgono le voci chiuse. Il diario di ogni intervento (cosa, commit, verifiche, numeri) va **in fondo allo storico** (§9), non qui. Prima di caricare: `wc -c` ≤ 20.480 byte.
>
> Storico completo fino al 18/12/2026 sera (1,1 MB, 7.000 righe, voci 1–157): `00 - HANDOFF-STORICO (fino al 18-12-2026).md`, stessa cartella. Si consulta per numero di voce, non si legge all'avvio.

## 1. Stato (2/1/2027, 13:15Z. **Lista unica dei lavori: §2**, versione completa in `diario/DA-FARE.md`)

- **Ruoli** in `00 - RUOLI-SESSIONI.md`: A quiz e architettura, B coordinamento, C dati e piano, D verifica (sola lettura), E coda, Biblioteca e schizzi, F lezione e figure, G nuovo layout. **Le voci le assegna solo B**; main, sito e artefatto solo B. Sessioni: A `01BbhZrmNEwYB1X2yUdtK1HU`, B `01BbhZrkkoyCFww8btcv3tJ8`, C `01BbhZrjFixsV5vwMTVnP5fh`, D `01BbhZrk42nm9cZ81FR2yM3G`, E `01BbhZrk2sLtkbSHvGQhBPrq`, F `01BbhZrj4WmqWRU99JyMt2RY`, G `01BbhZrk7oW9YcoivN3xPwUf`.
- **Diario:** ramo `claude/diario-notte`, `diario/<data UTC>/`, una voce a ogni passo (scrive solo B). `LEGGIMI.md` = regole; `TESTI-USCITA-QUIZ.md` = scritte da far approvare. Se è più recente di questo file, vale il diario.
- **MAIN = `777ff10b`** dal 2/1 16:26Z (N149 indirizzo via dalle prove, N150 chat di Wind, N151 coda dei quiz); sito 9027168335, gh-pages be38c388; app dentro Claude 39bdc108 = `1798907338-f6db` (389 file). Confronto di B: sito 131/131, app 389/389; controllo online di D passato (408 e 389 file, aggiornamento 4/4). Prima: 88401fcc (app 1798895091-677e). Mancano le prove dell'utente: Impostazioni → argomento → Impostazioni su iPad e iPhone; quiz con Claude vero; sull'iPad il menu «⋯» dell'argomento fino in fondo.
- **NOTTE 2→3/1: nessun'altra uscita.** In corso: N154 (D), N155 e N156 simulazioni di studenti chieste dall'utente (F, C); falle in DA-FARE «FALLE TROVATE DALLE SIMULAZIONI» (N157-N184), riflessioni e punti solidi in diario/progetti/2027-01-02-simulazioni-studenti.md. Al mattino: resoconto e proposta di quali curare prima dell'11/01.
- **PROSSIMA USCITA, URGENTE prima dell'8/01: N157 (P1)**: il doppio tocco su «Vedi il risultato» annulla quiz e simulazioni (iPad in orizzontale). Cura 15a86cce di E sopra 777ff10b, da 10 persi su 10 a 0; E la spinge su claude/focused-dirac-bozn5q dopo 351 prove (circa 18:00Z) e il pre-push; poi CI (la lancia B), D e sì dell'utente su uscita e riga NOVITÀ (TESTI-DELLA-NOTTE).
- **N158 (P1), stessa uscita**: «Ricalcola» si apriva senza il taglio «Senza ripassi» del piano e poi «Scegli tu» poteva lasciare fuori gli argomenti nuovi. Cura 9ef1f59c di A in locale (0 → 30 nuovi su 43); A la unisce sopra N157 e spinge UNA testa sul suo ramo, attesa 20:30-21:30Z. Con lei N185 (P1): il riposo automatico di 48 h riscrive il piano dopo pochi errori nei quiz (piano pieno: fino a 28 → 0 attività; si rimedia con «Annulla» del quiz, «Ricalcola» non basta); forse N165 e N164 a). N141 dopo l'esame, da rifare.
- **19:52Z: testa urgente 30ff2795 su claude/fervent-rubin-eg8l0r, pre-push verde; CI 53349423034 in corso, D giudica.** Pacchetto pubURG e ora/uscita_urg.sh pronti (NON lanciati): serve il sì dell'utente, che ha chiesto di essere avvisato. D 20:28Z: mai peggio di oggi; K3, K4, T1 mancate, da dire all'utente.
- **SECONDA USCITA (unisce C sopra il main nuovo):** N197 salvataggi dentro Claude (E b0f23739 + avvisi C), N173 N171 N178 N182 N199 (F, testa dbefe91b), N165 (A 91c9caa4), N200 N201 N203 N204 (G), N202 (A) se pronta. Poi N196 da solo. All'utente: prova della voce sull'iPad.
- **POI, PRIORITÀ DELL'UTENTE (2/1 sera): N196 layout nuovo di partenza (G), N193 + N195 lezione nuova con quiz in fondo (schizzo di G), N194 barra L1-L4 (regola di C).** Schizzi e testi all'utente prima del codice.
- **Online dal 31/12 (7 uscite):** via il tetto di 200 domande (N78); «Crea» con quiz e flashcard insieme (N74); «Chiedi a Wind» su tutto il libro (N83); risposte, richiami e mappe che non si perdono fra dispositivi (N89); «Scegli tu gli argomenti» (N93); flashcard degli appunti in due versioni (N91, N95, N103); figura grande coi sottotitoli (N85, N90); «Ricalcola» che tiene simulazioni e revisioni (N96). Dal 27/12 il layout nuovo, spento di partenza.
- **Fino all'11/01 solo correzioni** e ciò che l'utente ha chiesto per l'esame; dal 7 al 10/01 si corregge in avanti, non si torna indietro.
- **Esame: lunedì 11/01/2027 ore 11, SOLO Biologia e Fisica** (niente Chimica). Studio vero 6–8 ore al giorno. Un solo account Google.
- **Pesi:** tetti in CONSTRAINTS.md (R04); nelle correzioni `app.js` 311.229 B su 311.296; liberi solo 1 B in motore-studio.js, 3 in backup.js e giornata.js.
- **Mai provati da noi:** iPhone, iPad, Safari, Drive e Google Calendar veri, app vera dentro Claude.

### Decisioni dell'utente dal 21 al 23/12 (vive)
- ⭐ **Modelli Claude:** l'uscita di una versione la segnala l'utente; si aggiorna subito (`MODELLI` in `07-aiclaude.ts`; mai un id nell'artefatto). Testo in AGENTS.md.
- ⭐ **iPhone e iPad:** nessun ridisegno mentre la voce parla (`test/lezione_ferma.py`). Causa confermata dall'utente.
- **Fonti:** materiali di ogni tipo (libri, diapositive, dispense, appunti, foto). **Il libro è la base**: se si contraddicono prevale il libro. Le altre fonti si agganciano ai suoi capitoli e arricchiscono (esempi, parole più semplici, esercizi, foto, paragoni), al massimo 1 aggiunta per concetto. Flashcard, quiz e piano usano le stesse fonti e cartelle.
  - Le diapositive collegate non aggiungono ore al piano, tranne gli argomenti che esistono solo lì. L'app propone i collegamenti, lo studente conferma. Appunti fotografati non confermati: solo esempi.
- **Rimandi:** nei quiz la pagina si tocca solo DOPO la risposta; la voce dice solo «Dalle diapositive».
- **Figure dal testo:** ogni rimando a una figura del libro è evidenziato, si apre e chiude a mano; quando Wind la spiega si apre da sola allargandosi dal rettangolo del testo e rientra quando ha finito. Solo la figura citata; la stessa in due fonti = quella del libro; due diverse con lo stesso scopo = una dopo l'altra nell'ordine del discorso; solo se resta ambiguo, affiancate e toccabili.
- **Biblioteca a cartelle:** online; gesto provato dall'utente sull'iPad; eliminare una cartella tiene il contenuto.
- **Wind personalizzabile:** petrolio e giallo = versione standard; via lo stile «Linea»; Pixel da migliorare; molti accessori combinabili (testa, viso, collo); in lezione leggio e occhi che leggono. Bozza: artefatto «Wind e la lezione».
- **«Chiedi a Wind»:** a 0 token senza chiave; sulle verifiche dà un indizio, non la soluzione; risponde sempre in italiano; i controlli sui numeri restano, senza cercare altri casi rari.
- **Esame dell'utente: 11/01/2027.** Profilo di studio e M5: dopo l'esame.
- **Personalizzata:** le ore scritte sono di studio nette; pause fino a 5 minuti solo se serve; sotto il 60% di risposte giuste restano sempre 2 ripassi.
- **Notte (25/12):** nessuna domanda all'utente fino al mattino; B decide i testi e li elenca; tetti alzati solo se serve, col motivo; su Drive solo B, mai eliminare, copia prima di modificare; tutto nel diario.
- **Interfaccia:** «solo verde con la spunta»; anello dei giorni rosso, giallo, verde; Wind com'è in chat, solo il tratto nel menu.
- **App per molti:** dopo che è solida, l'utente vuole farla provare a più persone possibile e misurare i risultati.
- **Dal 31/12 (vive):** elenchi divisi per materia e ore scelte a numero, mai con una barra; nei livelli L1 lezione, L2 appunto e flashcard, L3 casi, L4 domande di ragionamento; niente riquadri neri; G resta sulla scala, i nuovi schizzi vanno alle altre sessioni; su una verifica aperta Wind dice solo la pagina da rileggere.
- **Fonti per le prove con l'AI:** niente pagine OpenStax né i due libri FUP; solo testi con permesso scritto. Nessuna chiamata vera a Claude senza il sì dell'utente.
- **Codice fra sessioni:** messaggio compresso con impronte o proprio ramo, mai pagine nell'account dell'utente. Nessun ramo nuovo senza il suo permesso.
- **Spinta su main** solo da una cartella ferma sul commit spinto, con `core.hooksPath` = `.githooks`; verde vale solo con la riga «pre-push: verde in N s».

## 2. DA FARE (copia breve di `diario/DA-FARE.md`, ramo `claude/diario-notte`; se non coincidono vale il diario)

**Regole (utente, 23 e 24/12/2026):**
- Ciò che nasce da una cosa appena messa online si innesta **subito sotto di lei**, mai in fondo. Prima l'urgenza dell'utente, poi si blinda tutto il sistema (§4). Un gruppo si chiude solo senza figli aperti.
- **Niente vive solo in chat o nel diario:** ogni richiesta, problema o proposta approvata entra in lista nello stesso commit, con numero, urgenza e chi la fa. La lista la scrive solo B. Prossimo numero libero: N154.

**🔴 SUBITO:** testa unica delle correzioni, con N144 e N147 (scala tagliata dopo Impostazioni, G).

**🟠 POI, prima dell'11/01 se verde:**
- **N92, scala L1–L4:** online dal 1/1 21:54Z. Resta N131 (menu «⋯» da 10 a 7 voci), da proporre all'utente, dopo l'11/01.
- **N79, domande della lezione solo su ciò che è già spiegato** (F). Primo giro alla cieca: fuori posto dal 14,1% allo 0,8% (caso peggiore 6,3%), ma 2 criteri non passati. **Secondo giro RIMANDATO a dopo l'11/01 (utente, 1/1):** la chiave Groq è quasi certamente la sua, niente chiamate fino ad allora. Alternativa offerta dall'utente: la quota Claude, con preventivo e sì sul numero. Campione di 18 lezioni da Wikibooks pronto, regole v5 15b8ef05….
- Guardare Oggi il 6, 7, 8 e 9 gennaio.

**⚪ DOPO L'ESAME, in quest'ordine:**
- **N94, mappa dei concetti e dei collegamenti** («bussola»): solo F, grafica e calcoli; codice nell'app dopo l'11/01. Carattere scelto: A. F è FERMA: per trovare più termini servono i titoli dei paragrafi, circa 85.000 token contro i circa 50.000 rimasti del tetto detto all'utente. Decide l'utente: andare avanti o aspettare.
- N75 gruppi 2–5 (schermate vecchie nel layout nuovo), N76 dividere una lezione, N77 pronuncia (sigle, kilobasi, accenti), N81 ritaglio delle figure, N73 tempi di studio che imparano, N80 app come plugin di Claude (con N115, diritti sui libri), difetti rari N97–N126.
- **N53** le fonti nuove entrano da sole nei piani (cervello teorico). **7.1, 8.6, 8.7** Wind e difficoltà che si adattano a chi studia: prima un aiuto, poi più facile; la stanchezza conta.
- **8. ULTIMA: personalità di Wind su misura**, anche insieme.

## 3. Decisioni e prove che aspettano l'utente

1. **N94:** andare avanti adesso coi titoli dei paragrafi (circa 85.000 token) o dopo l'11/01.
2. **Correzioni:** foto e scritte, quando CI e D sono verdi.
3. **Dopo le formule:** prova di copia sull'iPad, 30 secondi.
4. **Entro il 07/01:** «Scegli tu gli argomenti» da UN dispositivo; «Carte sostituite» in Ripassa da un dispositivo solo; qualche quiz per materia; iscrizione all'appello (29/12–08/01).
5. **Permessi:** commit di soli documenti in main; cancellare il ramo vecchio `claude/epic-mayer-d64pzp` (53 frasi di Biology 2e senza attribuzione) e le pagine private di servizio; file LICENSE; 4 PR di Dependabot.
6. **Domande vecchie:** 3.3.b, 3.3.f, 3.3.o, 4.1.e, 6h.6, 7.5.b, N49.a, N49.c, domanda 20.
7. **Subagenti:** nullaosta fino al 06/01/2027, poi richiederlo.

## 4. Regole vive (dove stanno)

- **Regole ⭐ dell'utente** (modelli Claude, menu + tutorial, allineamento, tasti multifunzione, cambio d'intervento, assetto overnight, universalità, scarto minimo, redesign con unslop, rifinitura e movimento, mascotte aggiornata, prima l'artefatto): `AGENTS.md` del repo (R02) e `CLAUDE.md` (R03, solo su PC e Drive). Su Drive: `01 - REGOLE AGENTI/R00 - INDICE REGOLE.md`.
- ⭐ **Dall'errore al sistema** (utente, 23/12/2026; vale di giorno e di notte): un errore in una funzione obbliga a rivedere **tutto il sistema a cui appartiene**, non solo il punto segnalato.
  1. Se quella funzione serve subito all'utente, prima si corregge l'errore e si porta online (D, CI verde, suo ok). La revisione non lo trattiene, ma B la mette in coda nello stesso momento.
  2. Subito dopo: elenco di ogni funzione, opzione, pulsante, stato e combinazione del sistema, con una prova per voce. Esiti: `verificata`, `errore` (test rosso prima, verde dopo), `limite` (in MANUTENZIONE).
  3. Si chiude solo quando nessuna voce è `errore` o «mai provata». Tabella nel diario, riassunto all'utente. Testo completo: `diario/LEGGIMI.md` sul ramo `claude/diario-notte`.
- **Asticella del codice:** `CONSTRAINTS.md` (R04). Non si indebolisce per far passare una modifica; i tetti si alzano solo con l'ok dell'utente.
- **Vincoli inviolabili** (R03): `schemaVersion` retrocompatibile; mai unire record con `acc` diverso; Google Calendar legge solo `primary` e scrive solo su `gcalMirrorCalendarId`; mai eliminare file da Drive (solo `_cestino app`); id schede `<materia>-<microstep>-<k>` mai cambiati; `git fetch` prima di pubblicare.
- **Pubblicazione:** niente merge su `main`, aggiornamento dell'artefatto o pubblicazione del sito senza l'ok esplicito dell'utente. Prima del merge: CI verde e Chromium a 360 px. Solo il ruolo B (RUOLI §2.8).
- **Subagenti per Claude Code** (nullaosta dell'utente del 06/12, aggiornato l'08/12, **scade il 06/01/2027**: alla scadenza chiedere se rinnovare, con il consuntivo del mese):
  - Haiku e Sonnet senza limite di numero, purché utili; Opus con stima di token e costo prima.
  - E2E mai in parallelo né insieme alla build (una sola `dist/`); codice in parallelo solo in worktree separati.
  - Ogni `file:riga` restituito si verifica a mano; prompt autosufficiente; consuntivo dei token dopo ogni uso.
  - Prima di leggere un file da Drive: dimensione con `get_file_metadata` (`read_file_content` restituisce sempre il file intero, fino a 80 pagine).
  - Prezzi: ricontrollarli con la skill `claude-api` prima di citarli.
- **Codex:** `GUIDA-PLUGIN.md` (R05) e `MEMORIA-CODEX-CALENDARIO.md` (R06).
- **Fine di ogni intervento:** riga di bacheca (RUOLI §4; §1–§2 di questo file li riscrive B); `/clear`; rinominare la sessione; mini-prompt di ripartenza ≤ 15 righe.
- **Postmortem** per ogni bug segnalato: 5 righe (causa, perché non visto, rimedio, test, riga di `docs/architettura/checklist-111.md`), nello storico.

## 5. Ruoli (da `00 - MATRICE-SINERGIA.md`)

- **Sessioni Claude Code: A, B, C, D, più E, F e G** in `00 - RUOLI-SESSIONI.md` (avvio con «Ruolo: A|B|C|D» e il mini-prompt del §7). B assegna e unisce; A, C, D lavorano solo sulle voci assegnate e prenotano i file in bacheca.
- **Claude Code:** architettura, decisioni di prodotto, UX, onboarding, revisione, coordinamento del rilascio, controllo didattico a campione.
- **Codex:** implementazione circoscritta, migrazioni, contratti e import, indagine tecnica, regressioni.
- **Gemini:** PDF lunghi, ricerca di fonti, pre-scouting, generazione massiva.
- **Fonte di verità:** `diario/DA-FARE.md` per i lavori, questo file per lo stato stabile, la bacheca per file prenotati. Un solo responsabile per pacchetto.

## 6. Comandi canonici

- Repo sul PC: `Desktop/proj.calendario/il-mio-calendario`. Push su `main` → `gh-pages` via Actions (`.github/workflows/deploy-pages.yml`). `git fetch` prima di pubblicare.
- **Installazione:** `npm install` (TypeScript 5.6.3, esbuild 0.28.2; nessuna dipendenza a runtime).
- **Verifica completa:** `npx tsc --noEmit && node build.mjs && bash test/tutti.sh 2>&1 | tail -n 35`.
  - Un gruppo come in CI: `GRUPPO=k/6 bash test/tutti.sh`; voci singole: `SOLO="nome1 nome2"`; elenco: `ELENCO=1`.
- **Suite Node:** `node 07-SUITE-TEST-FUNZIONALI-E-REGRESSIONE.mjs` (il numero può solo salire).
- **Contratto AI:** `node test/contratto.mjs`.
- **Pre-push:** `.githooks/pre-push` → `python3 scripts/prepush.py --gancio` (< 3 min, solo i test toccati); mai saltarlo: né `--no-verify` né `PREPUSH=0`.
- **CI di un ramo:** `gh api -X POST repos/cocco-glitch/il-mio-calendario/actions/workflows/deploy-pages.yml/dispatches -f ref=<ramo>`.
- **Prestazioni e tetti dei chunk:** `python3 test/prestazioni.py`. Mappa dei chunk: `node scripts/mappa-chunk.mjs`.
- **Artefatto:** `node build-artefatto.mjs` → `dist-artefatto/`; caricare solo i file di `diff -rq <build precedente> dist-artefatto`.
- **Verifica in app (sempre, prima di dire «fatto»):**
  - `python3 test/servi.py` serve `dist/` su `127.0.0.1:8791` (non `http.server`).
  - Chromium a 360 px; desktop 1280×800. Sito: `https://cocco-glitch.github.io/il-mio-calendario/`.
  - Trappole: globali con `page.evaluate`; scheda = `UI.scheda`; selettori per `aria-label`; ospite = togliere `pacchetto` ed `esame`; `?ruolo=proprietario|ospite`; chiudere fogli e visori prima dei clic.
  - Porte: 8765 `neuro_certezza`, 8790 anteprima, 8791 `servi.py`.
- **Deploy finito:** run «Pubblica» del commit verde (per `head_sha`), poi confronto sito/`dist/` (ritentare dopo 40 s: propagazione).

## 7. Trappole dei connettori e di Drive

- **Aggiornare questo file:** il connettore non riscrive un file esistente: nuova copia con lo stesso titolo (`create_file` text/markdown, `disableConversionToGoogleType`) e il vecchio rinominato «(vecchio GG-MM x)». Ogni scrittura su Drive chiede un permesso all'utente: farle di giorno, in blocco.
- **Storico:** nuova copia con lo stesso titolo `00 - HANDOFF-STORICO (fino al …).md`, vecchio rinominato. Non si scarica a ogni task.
- **Regole su Drive:** se modifichi un file elencato in R00, aggiorna la sua copia nello stesso task (procedura in R00).
- **Mai eliminare** su Drive: solo spostare (`_cestino app`, `_archivio`).

## 8. Fatti utili da ricordare

- **Architettura:** PWA TypeScript senza bundler; `build.mjs` concatena `src/*.ts` in `app.js`; `src/su-richiesta/*` va in chunk caricati con `caricaChunk` (registro: `chunks.json`). Dati: IndexedDB + `dati.json` su Drive, unione per record last-write-wins (updatedAt); eliminazione = lapide che non scade (`03-modello.ts:367`); copie locali automatiche (`03-copielocali.ts`).
- **Artefatto:** dati nella «nuvola» di Claude (`07-artefatto.ts`): 64 pacchi da ≤ 250 KB per hash + documenti `g<hash>-k` per i record grandi (dal 20/12); db 100 MB / 25.000 documenti (`db_usage`). Ponte PWA ↔ artefatto su Drive (`ponte/`): Claude scrive `claude.<serie>.pN.json`; la PWA scrive `dati.a|b.pN.json` a doppio buffer con indice `dati.p1.json` (formato `imc-ponte-2`, dal 20/12; l'artefatto legge anche il formato 1).
- **AI in app:** Groq e Gemini nella PWA; nell'artefatto `window.claude`.
- **Collaudo a corpus** (job CI non bloccante): banco programma M1–M6, soglia 0,9.
- **Critica del 18/12:** 183 file e 40.029 righe TS; 1.177 commit in 38 giorni; test deboli (97 `ok(True`, 61 `except: pass`, 107 `if count()`, 560 attese fisse). Wind e «Inizia in 3 passi» doppio: risolti; zeri barrati: scelta del carattere.

## 9. Come trovare le cose nello storico

`00 - HANDOFF-STORICO (fino al 18-12-2026).md`: intestazioni `## <numero> — <data> — <titolo>`. Si cerca per numero; una parola chiave con `grep` sul file scaricato.

| Tema | Voci |
|---|---|
| Regole dei subagenti, cassetta Codex, P0 motore quiz, 13 aree | prime sezioni |
| Archivio quiz unico (U-030), D5 | FINALE del 10–11/12 |
| Lezione con Wind (L0–L7), registro d'uso, revisioni R1–R6 | 118–140 |
| Audit di solidità, allineamenti, merge di Codex | 143 |
| Fix P0 dell'audit | 144, 144-bis…quinquies |
| Rimozione degli strumenti isolati | 145 |
| iPad «database connection is closing» | 146 |
| Prepara la giornata più veloce, indizi riparati | 147–151 |
| Ponte artefatto ↔ PWA | 152, 152-bis…quater, ponte-pulizia |
| Figure nella lezione, voci selezionabili | 153, 154 |
| Voci naturali offline | 155, 155 V0 |
| Piano sempre generabile (7 gradini) | 156 |
| Indice profondo, programma verificato, M3 | 157 |
| Piani-equità, scarto di Biologia (decisione C) | ultime sezioni |
