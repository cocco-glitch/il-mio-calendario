HANDOFF-ATTIVO — unico file di passaggio consegne (versione compatta)

> **Regola del file (decisa dall'utente il 18/12/2026, «Fase 0: riduci l'handoff a 20 KB»):** questo file resta **sotto i 20 KB**. Contiene solo stato, prossimo lavoro, decisioni aperte, regole vive e comandi. **Si sostituisce, non si accoda:** a ogni aggiornamento si riscrive la sezione «1. Stato» (niente righe «Precedente:») e si spuntano o tolgono le voci chiuse. Il diario di ogni intervento (cosa, commit, verifiche, numeri) va **in fondo allo storico** (§9), non qui. Prima di caricare: `wc -c` ≤ 20.480 byte.
>
> Storico completo fino al 18/12/2026 sera (1,1 MB, 7.000 righe, voci 1–157): `00 - HANDOFF-STORICO (fino al 18-12-2026).md`, stessa cartella. Si consulta per numero di voce, non si legge all'avvio.

## 1. Stato (26/12/2026, 20:55Z. **Lista unica dei lavori: §2**, versione completa in `diario/DA-FARE.md`)

- **Ruoli** in `00 - RUOLI-SESSIONI.md`: A architettura e secondo controllo, B coordinamento, C dati e piano, D verifica (sola lettura), E Biblioteca, foto e ponte, F quiz e Oggi, G nuovo layout N59 (scrive codice solo sul suo ramo). **Le voci le assegna solo B**; main, sito e artefatto solo B. Sessioni: A `01BbhZrmNEwYB1X2yUdtK1HU`, B `01BbhZrkkoyCFww8btcv3tJ8`, C `01BbhZrjFixsV5vwMTVnP5fh`, D `01BbhZrk42nm9cZ81FR2yM3G`, E `01BbhZrk2sLtkbSHvGQhBPrq`, F `01BbhZrj4WmqWRU99JyMt2RY`, G `01BbhZrk7oW9YcoivN3xPwUf`.
- **Diario:** ramo `claude/diario-notte`, `diario/<data UTC>/`, una voce a ogni passo di ogni sessione (scrive B). `LEGGIMI.md` = regole; `TESTI-DELLA-NOTTE.md` = testi decisi da B di notte, da leggere all'utente al mattino.
- **MAIN = `ae34fe4f`** («Ricalcola» negli ultimi giorni, R43 e R45, online dalle 20:51Z del 26/12), sito `8869013546` (117 file su 117 uguali), artefatto 39bdc108 = `1798316382-288d` (375 su 375). **Codice di main chiuso fino all’11/01** salvo perdite di dati o blocchi allo studio; dal 7 al 10/01 si corregge in avanti, non si torna indietro. Ogni messa online vuole un sì nuovo dell’utente. Se il diario è più recente di questo file, vale il diario.
- **PROSSIMA USCITA (non prima del 27/12, serve il sì):** R44 due finestre e cambio di account (F, ramo claude/epic-mayer-d64pzp); R46 doppio tocco su «Conferma», R49 PDF, registrazioni e foto spariti da Drive, frasi R45.b e R45.c, riga NOVITÀ (C, `45ecaca0` su claude/un-lavoro-alla-volta); test R48 (E); forse R50 chat lunga di Wind (G). C unisce, B lancia la CI, D verifica. **Fino ad allora l’utente non deve** pulire «Calendario personale» su Drive, usare «Esci e cancella» o cambiare account Google; niente «Ricalcola» il 5 e l’8/01.
- **NUOVO LAYOUT (N59), anticipato dall’utente il 26/12.** Codice SOLO sul ramo di G (`claude/magical-shannon-kf9c1g`), pagina di prova privata «Prova layout». Modello: la bozza «mappa che si scompone». Decisioni dell’utente: barra nuova a cinque voci; carta chiara, niente tinta gialla; Studio = striscia di giorni con gli anelli e UN giorno a mappa nell’ordine del piano, l’attività toccata si dirama negli strumenti; anello di oggi verde acqua, rosso solo se un’attività ha superato la sua ora, verde con la spunta se finito; «Adesso» segue l’ordine del piano. Main, sito e artefatto solo dopo l’11/01, con interruttore e un nuovo sì. Tutti gli schizzi sono approvati. Sul ramo: Home, barra, Studio, Calendario, Biblioteca (lista oltre 8 libri), Wind (ultime 30 chat solo sul dispositivo) costruiti, in verifica; Impostazioni approvate con lettere grigie al posto del rettangolo nero, codice da fare. Pagina di prova: artefatto bc2b2a0a, si aggiorna solo avvisando l’utente. Voci N59.1–N59.16.
- **Online con le due uscite di correzioni:** modifiche non più perse se si chiude o si cambia app mentre salva, archivi che si riaprono dopo un errore passeggero, sincronizzazione che riparte dopo un’apertura senza rete. Nel pre-push i test dell’accesso girano sempre (dal 19 al 26/12 non giravano).
- **Online dal 24 al 27/12:** figure che si aprono dal testo, foto negli appunti senza perdite, un PDF alla volta, nuove edizioni dei PDF, quiz e risposta scritta, Registrazioni salvate, modifiche fatte su due dispositivi, uscita e cambio di account senza perdite, Drive che non risponde, Centro quiz oltre 12 dispense, date e orari dell'esame.
- **Online col 28:** Oggi nomina e apre quiz cumulativo, simulazione e revisione; simulazione con le domande del piano e poi della stessa materia; «Annulla» toglie anche i conteggi; Ricalcola avvisa se una simulazione non trova posto; messaggi di successo solo a scrittura finita; foto e risposte nell'app dentro Claude; eventi eliminati che restavano su Google.
- **Pesi:** tetti in CONSTRAINTS.md (R04). `motore-studio.js` ha circa 24 byte liberi: chi ci scrive deve spostare qualcosa.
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

## 2. DA FARE (copia breve di `diario/DA-FARE.md`, ramo `claude/diario-notte`; se non coincidono vale il diario)

**Regole (utente, 23 e 24/12/2026):**
- Ciò che nasce da una cosa appena messa online si innesta **subito sotto di lei**, mai in fondo. Prima l'urgenza dell'utente, poi si blinda tutto il sistema (§4). Un gruppo si chiude solo senza figli aperti.
- **Niente vive solo in chat o nel diario:** ogni richiesta, problema o proposta approvata entra in lista nello stesso commit, con numero, urgenza e chi la fa.
- Chi trova un problema lo manda a B con numero a cui si lega, gravità, caso minimo. La lista la scrive solo B.

**🔴 SUBITO:** testa di G con Studio (`60ca45a8`, spinta in corso) → test completi sul suo ramo → D con B1–B11; poi la testa seguente (`5ffed05d` e successive) con i 47 test Node e la suite base rifatti; Calendario di G (N59.12); risposte dell’utente su Studio e «Prova layout».

**🟠 FINO ALL'11/01:** solo correzioni di difetti che toccano dati, voti, piano o studio. Guardare Oggi il 6, 7, 8 e 9 gennaio.

**⚪ DOPO L'ESAME, in quest'ordine:**
- Difetti rimandati: unione per campo (`docs/schede/2026-12-26-unione-per-campo.md`), lezione eliminata che ricompare (br.14), altri messaggi prima della scrittura (R13.m), R15–R19, posto riservato alla simulazione, tempo di studio che non conta quiz e carte senza timer.
- **N53** le fonti nuove entrano da sole nei piani (cervello teorico). **N59** nuovo layout: in costruzione sul ramo di G, messa online dopo l’11/01 (cervello operativo).
- **7.** Livello per argomento, voto stimato contro vero. **7.1** Wind che si adatta a chi studia (terzo cervello).
- **8. ULTIMA: personalità di Wind su misura**, anche insieme; schizzo e prova alla cieca prima del codice. Frasi a fine paragrafo variabili secondo la personalità.

## 3. Decisioni e prove che aspettano l'utente

1. **Entro il 07/01:** «Carte sostituite» in Ripassa, da un dispositivo solo; qualche quiz per ogni materia, con la materia scritta; iscrizione al secondo appello (29/12–08/01).
2. **Sui dispositivi:** aprire, chiudere e riaprire l'app su iPhone e iPad; data d'esame 11 gennaio; una foto in un appunto e una risposta scritta nell'app dentro Claude.
3. **Domande vecchie, non urgenti:** 3.3.b, 3.3.f, 3.3.o, 4.1.e, 6h.6, 7.5.b, N49.a, N49.c, domanda 20, «Ripristina tutti» nel cestino.
4. **Drive:** copie doppie dei PDF (6g.1.s); cartella «Calendario personale» inattesa in un altro account: scrivere a B prima di eliminarla.
5. **4 PR di Dependabot** (#1–#4) da valutare. Nessun'altra pull request.
6. **Subagenti:** nullaosta fino al 06/01/2027, poi richiederlo.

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
