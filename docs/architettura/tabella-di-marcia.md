# Tabella di marcia dei fix (06/12/2026, dopo v0.76.1)

Fonte: `docs/architettura/spedizione-elenco.md` (223 problemi, gravità ed effort dopo la verifica avversaria) e `piano-spedizione.md` (ondate).
Chiusi finora 14 ID (Ondata 0: U-001, U-002, U-003 tampone, U-006, U-010, U-011 con K-05 e G2B-01, U-016, U-028, U-033, U-034, U-037, U-045, U-046, K-01) più gli accorgimenti A, D, G e 6.
Aperti: **209** (12 alta, 105 media, 92 bassa). Stima del piano: S 1,5 h, M 5 h, L 12 h di lavoro agente.

**Taratura con il dato reale.** Ondata 0: stimate 31 h, fatte in 7,4 h di orologio (dal commit delle 23:43 del 05/12 a quello delle 07:06 del 06/12, con squadre in parallelo e la suite da 45 min a ogni rilascio). Rapporto 0,24. Era quasi tutta di classe S: per M e L il rapporto sarà probabilmente più alto. Intervallo prudente: 0,24–0,5.

| Ondata | Interventi radice | Aperti (alta/media/bassa) | Stima piano | Orologio stimato (×0,24–0,5) |
|---|---|---|---|---|
| 1 · Fondamenta | R1, R16, R2, R6, R15 | 39 (3/16/20) | 136 h | 33–68 h |
| 2 · Flussi e velocità | R3, R19, R21, R22 | 17 (1/10/6) | 54 h | 13–27 h |
| 3 · Un solo archivio | R9, R10, R8, R7, R5, R11, R4 | 58 (4/40/14) | 241 h | 58–120 h |
| 4 · Interfaccia | R14, R17, R12, R13, R20, R18, singolo | 95 (4/39/52) | 290 h | 69–145 h |
| **Totale** | | **209** | **720 h** | **173–360 h** |

Accorgimenti ancora da fare, in ordine: 1 (WebKit/iPad + VoiceOver: fumo WebKit in CI bloccante dal 08/12, 24 verdi di fila; restano la sessione VoiceOver sull'iPad e la suite intera su WebKit, sul PC dell'utente) → 4a (registro di calibrazione FSRS) → 2 (sync per record, Ondata 3) → 4b (grafico di calibrazione) → 5 (rassegna delle funzioni, Ondata 4) → 3 (hosting con header veri, Ondata 5) → 7 (mascotte, Ondata 5).

Ordine dentro ogni ondata: prima le gravità alte, poi le radici che sbloccano altre (R1 prima di R15, R8 prima di R9/R10), poi le basse S raggruppate per file.

## Ondata 1 — Fondamenta

### R1 — Strato dati che non mente (5 chiusi in v0.77.0, in attesa di merge)

In più, nella stessa versione: esami del sito che tornano al proprietario dopo un cambio di account; allineamento 1–3 (una sola connessione all'archivio, esportazione unica con immagini anche in emergenza, migrazioni che aspettano il sync se c'è un account). Restano aperti: l'avviso «Questa finestra non permette di salvare» quando il ripiego in memoria finisce a metà sessione; la sovrascrittura da parte del ripiego durante il passaggio ls → idb a metà sessione (finestra stretta). Entrambi sono segnalati dalla squadra.

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-004 | alta | M | Salvataggi IndexedDB falliti ingoiati: «Creato» e al riavvio il dato non c'è | `src/03-modello.ts:140,232,242`; `daRitentare` solo per i gruppi `:154-177` | ✅ v0.77.0: avviso fisso, copia d'emergenza, nuovi tentativi, riassorbimento |
| U-005 | alta | M | IndexedDB che non si apre: ripiego muto su localStorage, dati nascosti e orfani | `src/02-db.ts:42-59,90` | ✅ v0.77.0: 3 tentativi, ripiego dichiarato, riassorbimento |
| U-007 | alta | M | Backup senza immagini, «Importa backup» che non ripristina, nessuna riga su cosa contiene | `src/08-viste.ts:487-502`; `src/03-modello.ts:244-258`; `src/07-allegati.ts:14` || ✅ v0.77.0: immagini nel backup, Unisci / Solo mancanti / Ripristina (D16), riga «cosa contiene» |
| K-17 | bassa | S | `Studio.importa` ignora le lapidi: un pacchetto eliminato si ricrea | `src/07-studio.ts:124-128,138,151-176` || ✅ v0.77.0: lapidi rispettate salvo scelta dell’utente |
| U-138 | bassa | M | Migrazioni a tempo dopo il primo disegno; `schemaVersion` in due posti | `src/09-main.ts:283-286`; `src/06-drive.ts:256`; `src/08-viste.ts:500` || ✅ v0.77.0: `SCHEMA_DATI` unico, registro MIGRAZIONI prima del primo disegno |

### R16 — Feedback onesto e azioni distruttive (6 chiusi e 1 parziale in v0.78.0, in attesa di merge)

Nella stessa versione: assistente AI nel chunk `assistente.js` (app.js −3.641 B gzip, margine 3.836 B) e scheda di scouting 4a. Reperto nuovo dalla prova in Chromium: al passo 4 del Centro «pronte da importare» e «Da rifare» usano due validatori diversi e possono contraddirsi. Risolto con la regola «pronta» decisa dall'utente: un'unità è pronta solo se ha tutte le domande richieste fatte bene (vedi DECISIONI).

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-047 | media | S | Errori dei servizi esterni ingoiati (ntfy, specchio, indice, copia del codice); «Verifica le citazioni» dell'ospite mostra «google is not defined»; «Leggi Google Calendar» ignorato in silenzio senza Drive | `src/08-viste.ts:676-681,701,715`; `src/06-notifiche.ts:103,127-129`; `src/06-gcal.ts:94`; `src/su-richiesta/07-bibliotecapagina.ts:166`; `src/su-richiesta/07-centroui.ts:105-110,721`; `src/07-pianiai.ts:174-181`; `src/06-gcal.ts:143-147` || specchio Google Calendar ora nel registro (v0.76.1); ntfy, indice e copia del codice ancora no. ✅ v0.78.0: chiusi anche ntfy, indice, copia del codice, citazioni senza Drive, Leggi GC |
| U-067 | media | S | Avvisi: «tocca per annullare» solo al tocco e anche a quiz chiuso, massimo 2, regione live tardiva | `src/04-componenti.ts:102-113`; `src/07-quizapp.ts:234,486-488`; `src/09-main.ts:235-243` || ✅ v0.78.0: pulsanti veri, `role=status` all'avvio, toast chiuso col visore, l'«Annulla» non viene cacciato |
| U-108 | media | S | Spunte «fatto» senza Annulla; sui ricorrenti un tocco sposta la scadenza senza ritorno | `src/08-viste.ts:70-77`; `src/03-modello.ts:418-433`; `src/07-studio.ts:650` || ✅ v0.78.0: «Annulla» 6 s, scadenza del ricorrente ripristinata |
| U-113 | media | M | Chiavi AI: tre interfacce, cinque «Prova», «Google non accetta la chiave» quando manca la rete | `src/07-ia.ts:645-721`; `src/07-spiegazioni.ts:191-220` || ✅ v0.79.0: `IA.campoChiave(p)` unico per tutti i fornitori (v0.78.0: Prova unica con `provaFornitore`) |
| U-154 | bassa | S | Gergo tecnico ed errori AI grezzi mostrati allo studente | `src/su-richiesta/07-quoteui.ts:16`; `src/su-richiesta/07-adattapiano.ts:159` || ✅ v0.78.0: `IA.leggibile`, stati del router in parole |
| U-155 | bassa | S | Richieste ripetute a `/models` quando la rete non risponde | `src/07-ia.ts:122-134` || ✅ v0.78.0: errore di rete di `/models` ricordato 2 min per chiave (un 429 non si ricorda) |
| U-192 | bassa | S | Centro passo 4: lo stesso errore due volte, id tecnici, 78 avvisi di qualità su 36 domande senza ordine | `src/su-richiesta/07-centroui.ts:230-233,676-682` || ✅ v0.78.0: una riga per domanda, avvisi per tipo con conteggio; «X/N fatte bene» sulle attese (regola «pronta») |

### R2 — Modali e chiusure sicure (7 chiusi in v0.80.0, in attesa di merge)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-021 | media | M | Visore e foglio non modali per tastiera e VoiceOver; tre modali diverse | `src/04-componenti.ts:38-68`; `src/07-studio.ts:290-301` || ✅ v0.80.0: `modale()` unico su `<dialog>.showModal()` per foglio, dialogo e visore; titolo `h2` con `aria-labelledby`, fuoco al titolo o ad `[autofocus]`, ritorno del fuoco; `test/r2_modali.py` |
| U-023 | media | S | `tendina()`: menu senza fuoco, in fondo al DOM, senza frecce | `src/04-componenti.ts:179-201` (modello: `src/08-lungo.ts:55`) || ✅ v0.80.0: `tastiMenu()` per tendina e tocco lungo: fuoco sulla prima voce, frecce in giro, Home/Fine, Esc al pulsante, Tab chiude; dopo un ridisegno il fuoco va al pulsante nuovo |
| U-091 | media | S | Con Drive collegato «Salvare su Drive?» a ogni chiusura finché si rifiuta | `src/07-appunti.ts:180,192` || ✅ v0.80.0: il «no» si ricorda per appunto (`driveNo` = impronta del testo) finché l'appunto non cambia |
| U-141 | bassa | S | Menu a tocco lungo: manca in Biblioteca, perde il giorno, non scopribile | `src/08-lungo.ts:13-31,60-86` || ✅ v0.80.0: tocco lungo su Biblioteca (Tutti, Recenti, Preferiti, Cestino); sul Calendario non perde più il giorno |
| U-150 | bassa | S | Testate dei fogli: «Annulla» che non annulla, «Annulla» e «Chiudi» insieme; foglio «Pagine di …» con radio A–D che non segue lo stato | `src/04-componenti.ts:38-68`; `src/su-richiesta/07-suoni.ts:58-66`; `src/su-richiesta/07-strumentiquiz.ts:260-267,327` || ✅ v0.80.0: «Chiudi» quando non c'è nulla da annullare, «Annulla» solo con una bozza; i radio della fonte seguono lo stato |
| U-157 | bassa | S | Ascoltatori mai rimossi (`popstate`, coda, `keydown` del quiz: +0,3 MB per quiz); timer al secondo sempre acceso | `src/07-appunti.ts:279`; `src/su-richiesta/07-codaquizui.ts:100-101`; `src/su-richiesta/07-quoteui.ts:23-24`; `src/07-quizapp.ts:641-652`; `src/07-extra.ts:134` || ✅ v0.80.0: ascoltatori legati a `segnale` (AbortController) di foglio e visore; intervallo del Timer solo con un timer attivo, sincronizzato tra schede via `storage` |
| U-174 | bassa | S | A 360 px il fuoco passa dalla barra schede prima del contenuto | `src/09-main.ts:145` || ✅ v0.80.0: ordine DOM header → main → nav |

### R6 — Difesa in profondità sui contenuti (7 chiusi, 2 parziali, 1 aperto in v0.80.0, in attesa di merge)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-040 | media | L | CSP che non ferma XSS né esfiltrazione; nessuna difesa dal clickjacking | `public/index.html:12` || ✅ v0.83.0 (decisione dell'utente 07/12): `script-src` senza `'unsafe-inline'`; quiz HTML in `quiz-host.html` (CSP sua, rete chiusa) via `iframeQuiz`; clickjacking da v0.80.0 (`src/00-cornice.ts`); jsDelivr fuori (U-043). `style-src 'unsafe-inline'` resta (stili inline in tutta l'app, rischio basso) |
| U-041 | bassa | S | «Strict Privacy» inerte: nessun fornitore marcato, casella che non compare | `src/07-ia.ts:192,229-236,486,717` || ✅ v0.80.0: Gemini (piano gratuito) marcato come fornitore che addestra; la casella compare in Altro › Spiegazioni AI |
| U-042 | bassa | M | Funzioni Drive che firmano le chiamate esposte sull'oggetto globale | `src/06-drive.ts:21,394` || ✅ v0.80.0: `Drive.firma(url, opz)`; `tokenValido` non è più sull'oggetto globale |
| U-043 | bassa | M | OCR da jsDelivr senza SRI; worker, wasm e lingue scaricati da Tesseract | `src/su-richiesta/07-ocrpdf.ts:9,33-38` || ✅ v0.83.0 (decisione dell'utente 07/12): Tesseract 5.1.1, motori LSTM e lingue ita+eng in `public/lib/tesseract-5.1.1` (12,7 MB, integrità npm in LEGGIMI), jsDelivr fuori dalla CSP; test `ocr_locale` (OCR vero a rete chiusa) e `r6_contenuti` |
| U-044 | bassa | S | Chiavi AI in campi `type=text`; testo della card in contrasto con la copia su Drive | `src/07-ia.ts:44-71`; `src/07-spiegazioni.ts:44-52,192,213` || ✅ v0.80.0: chiavi AI in campi `type=password` |
| U-125 | bassa | S | Origine condivisa `cocco-glitch.github.io` | `docs/MANUTENZIONE.md:6` || ✅ v0.80.0: regola scritta in `docs/MANUTENZIONE.md` (nient'altro su Pages sotto lo stesso account) |
| U-126 | bassa | S | `svgSicuro` lascia passare `<style>` | `src/01-util.ts:126-143` || ✅ v0.80.0: `svgSicuro` toglie `<style>` |
| U-127 | bassa | S | URL esterni non filtrati nei contenuti importati (`javascript:`, immagini traccianti) | `src/07-quizapp.ts:357`; `src/07-tabelle.ts:147,202`; `src/07-carte.ts:244` || ✅ v0.80.0: `urlSicuro()` su link di quiz, tabelle, allegati e visore; immagini esterne delle carte senza Referer. Bloccarle del tutto: decisione dell'utente |
| U-128 | bassa | S | Titoli degli eventi in chiaro su ntfy.sh | `src/06-notifiche.ts:91-97` || ✅ v0.80.0: interruttore `ntfyTitoli`, spento di base (le notifiche dicono «Promemoria»); da confermare con l'utente |
| U-129 | bassa | S | Hash dell'email del proprietario senza sale | `src/06-drive.ts:27-28` || 🟡 v0.83.0: sale + 2.000 iterazioni con memo (19 ms la prima volta), proprietario rigenerato (verificato in locale: l'hash vecchio corrispondeva all'account di Drive). Il secondo account resta senza sale finché l'utente non dà l'indirizzo |

### R15 — Pipeline di test bloccante (4 chiusi, 6 parziali in v0.80.0, in attesa di merge)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| K-12 | media | S | Tutte le prove e gli E2E girano come «proprietario senza account» su 127.0.0.1, che in produzione non esiste | `src/06-drive.ts:398`; `src/07-dominio.ts:321`; `src/07-studio.ts:135`; `src/07-creaquiz.ts:324`; `src/su-richiesta/07-centroui.ts:567` || ✅ v0.83.0 (07/12): default rovesciato, proprietario locale solo con `?ruolo=owner` (`src/06-drive.ts`); fixture `ruolo_url(..., 'owner')` nei 66 E2E che ne hanno bisogno (misura: 97 ok, 66 rossi senza fixture); `r15_ospite` con il caso B0 |
| U-038 | media | M | Test non eseguiti o falsi verdi: E2E fuori CI, 12 suite `.mjs` mai lanciate, `copertura.mjs` 15/16 | `.github/workflows/deploy-pages.yml:29-30`; `test/tutti.sh:10-14` | 🟡 v0.80.0 (workflow valido dopo 0730048: chiavi `env` doppie per maiuscole/minuscole; deploy solo da main; mai ancora eseguito su GitHub). R15-a (06/12): `tutti.sh` con `GRUPPO=k/N`, `SOLO`, `ELENCO`, `TEMPO_MAX`, `DURATE`; CI con job `e2e` in 4 gruppi (rete esterna chiusa da `test/ci/rete_chiusa.py`) che bloccano il deploy, WebKit non bloccante; suite .mjs già in `tutti.sh`, Copertura 16/16. Da confermare al primo giro in Actions |
| U-039 | media | M | Buchi E2E: giro Esporta → svuota → Importa, «Esci e cancella», «Elimina per sempre», Appunti dopo ricarica, Drive 401 | `test/` (l'import semplice è già in `test/file_multipli.py:84-90`) || ✅ v0.80.0: `test/r15_buchi.py` (35 controlli: Esporta → svuota → Importa, Esci e cancella, Elimina per sempre, Appunti dopo ricarica…). Difetto trovato e non corretto: ricaricando a metà scrittura di un appunto si perde l'ultima frase |
| U-112 | media | M | La suite controlla i token, non i colori computati; mancano test di fuoco per visore, foglio, tendina | `CONSTRAINTS.md:70`; `test/aspetto.py:18-23` || ✅ v0.80.0: fuoco di visore, foglio e tendina in `r2_modali.py`; `test/a11y.py` con i colori calcolati a 360 px in 2 temi (cricchetto: contrasto 92, bersagli 0) |
| U-120 | media | M | `prestazioni.py` instabile e con un carico che non contiene i dati che rallentano | `test/prestazioni.py:18,21-27,31-34,44` | 🟡 v0.80.0, parte S. R15-a (06/12): mediane (5 pagine nuove, 15 campioni dopo riscaldamento), soglie invariate, codice di uscita; con carico sintetico 4/6 giri rossi prima, 0/6 dopo. Resta la parte M (carico con appunti, ricorrenti, piano AI, carte) |
| U-121 | media | L | Infrastruttura E2E fragile: porte fisse, 491 attese fisse, rete esterna aperta | `test/generatori.py:4-9,16,27`; `test/sync.py:98,108` || 🟡 v0.80.0: `test/comune.py` (porta 0, rete chiusa, ruolo), 9 test convertiti, `test/cricchetto_attese.py` (570). Restano ~120 test da migrare |
| U-122 | media | M | Asserzioni deboli o sempre vere | `test/fase4.py:63-66`; `test/carte.py:65,76,112`; `test/memoria.py:51,79`; `test/collaudo_filiera.py:284`; `test/importadrive.py:76`; `07-SUITE-TEST-FUNZIONALI-E-REGRESSIONE.mjs:42-45,374,999-1002` (alla radice) | ✅ v0.80.0. R15-a (06/12): asserzioni esatte con prova di mutazione; `carte.py` ora rosso su un difetto vero di `Carte.coda` (coppia dello stesso mazzo in fondo alla coda, `src/07-carte.ts:182`): corretta dal coordinatore in v0.80.0 (`Carte.coda` porta indietro l'ultima carta tra due mazzi diversi), `carte.py` verde |
| U-123 | media | L | 48–52 E2E dipendono dai pacchetti di studio veri (e dalla modalità proprietario su 127.0.0.1) | `test/fase4.py:102` e altri 47 || 🟡 v0.80.0: piano delle fixture stimato 24–30 h, non iniziato |
| K-20 | bassa | S | Cricchetti di `CONSTRAINTS.md` superati senza controllo (`any` 451/406, righe lunghe 39/36, Logica 171/169) e 4 stati ✅ della checklist smentiti | `CONSTRAINTS.md`; `docs/architettura/checklist-111.md` #50, #59, #79, #95 | ✅ v0.80.0. R15-a (06/12): numeri rimisurati, `test/cricchetti.mjs` in `tutti.sh` e in CI, checklist #50 #79 #95 → 🟡, #59 → ✅. `any` 442 > 406: decisione dell'utente |
| U-130 | bassa | S | Email di persone reali nei test | `test/zerotoken.py:73` | 🟡 v0.80.0. R15-a (06/12): `zerotoken.py` e `secondo.py` con indirizzi su example.com. Restano 6 usi dell'email del proprietario in 5 test (fase4, secondo, studio, sync, v049_versione) che passano dal login (hash ammesso): servono un aggancio di prova in `src/06-drive.ts` (K-12/U-123) |

## Ondata 2 — Flussi e velocità

### R3 — Ridisegno che conserva lo stato e Agenda corta (4 aperti, 16.5 h)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-020 | alta | L | Ridisegno completo a ogni salvataggio: fuoco e testo persi (secondo Invio perso), Agenda da 60 giorni lenta, INP > 200 ms | `src/09-main.ts:104-145,272`; `src/07-quizapp.ts:431`; Agenda `src/08-viste.ts:367-382`; `src/07-studio.ts:238-240`; INP `src/08-viste.ts:121-124,271-273` | 🟡 v0.83.0: `invioSalva` (secondo Invio) e `disegnaDaDati` (ridisegno rinviato mentre si scrive, 1.200 ms); test `r3_ridisegno`. 🟡 (08/12, v0.87.0 su main): Agenda corta, primo disegno di 14 giorni nel compito del tocco (prima 60), il resto al fotogramma dopo, scorrendo o con «Mostra i giorni successivi»; test `agenda_corta` (rosso prima: 60 giorni; con pochi impegni la lista si allunga da sola). Misura (CPU 4×, 120 giorni con 3 impegni, mediane di 10): apertura 62,5/71,5 → 25,8/28,0 ms; sul dataset di `prestazioni` (impegni solo fino al 28/12) 196 → 189 ms, nel rumore. 🟡 (08/12, v0.87.1): blocchi dell'Agenda con tetto di VOCI (primo 40, poi 100; il giorno che lo supera entra intero) e rientro dal primo blocco; con giornate piene (dataset di `prestazioni`) apertura 145–183 → 53–64 ms di mediana, massimi 220–264 → ≤ 82 (CPU 4×, 3 giri alternati; «Oggi» di controllo invariata); blocco scorrendo 72–124 ms invece di 60 giorni in un compito. Test `agenda_voci` (rosso prima 3 FAIL; mutazioni 5/5). Misura INP per vista (tocco singolo, fino al fotogramma dopo, CPU 4×, 4.600 record): tutte le viste < 200 ms di mediana; massimi oltre 200 solo in Errori (201, 1 su 7). «Impronta di stato» (ridisegno parziale) ACCANTONATA dall'utente l'08/12: si riprende solo se una misura la richiede |
| U-022 | media | S | Quiz: esito della risposta non annunciato, puntini solo colore | `src/07-quizapp.ts:360-361,407,431` | ✅ v0.83.0: zona `role=status` fuori da `app` con il verdetto, puntini con testo e forma; test `r3_accessibilita` |
| U-110 | media | S | `content-visibility:auto` lascia 83 voci dell'Agenda su 107 senza nome | `public/style.css:942` | ✅ v0.80.2 (content-visibility tolto); v0.83.0 controllo permanente: 0 pulsanti senza nome su 328 |
| U-171 | bassa | S | Regole dei quiz: lo stato «Regole predefinite» non si aggiorna | `src/07-regole.ts:135-138` | ✅ v0.83.0: `aggiornaSezione()` sul posto, fuoco sulla tendina; test `r3_accessibilita` |

### R19 — Coda dei quiz affidabile (0 aperti; chiuso in v0.84.0)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-076 | media | M | HUD di «Prepara i quiz»: «Pronti» con unità non generate, testi non veri | `src/su-richiesta/07-codaquizui.ts:55,59,73,76,319` | ✅ v0.84.0: il totale conta le unità spuntate senza lavoro; «N unità ancora senza quiz» e «Genera le N mancanti» (spunta solo quelle, niente doppioni); «pagine del libro» solo con fonti; test `hud_mancanti` (mutazioni 5/5) |
| U-084 | media | S | La pillola d'errore della generazione ignora le domande già pronte | `src/su-richiesta/07-cervelloquiz.ts:230`; `src/07-creaquiz.ts:425-432,458` | ✅ v0.84.0: la pillola dice «n/tot pronte · k non riuscite», «Apri» le pronte, «Riprova» completa la stessa bozza; test `pillola_parziale` (mutazioni 2/2) |
| U-085 | media | S | Foglio della coda: Step/Microstep visibili anche col piano (`hidden` battuto da `display:flex`) | `src/su-richiesta/07-codaquizui.ts:117,126`; `public/style.css:193` | ✅ v0.84.0: regola globale `[hidden]{display:none!important}`, via 5 toppe per classe (tetto `!important` invariato 19); controllo in `prepara_esame` |
| U-087 | bassa | S | I lavori di «Verifica lettura» compaiono e girano nel foglio della coda | `src/su-richiesta/07-codaquizui.ts:226,261,284`; `src/su-richiesta/07-studioverificaui.ts:77` | ✅ v0.84.0: predicato unico `diCoda` (elenco, HUD, corsa con `soloLavori`, coda in sottofondo, che li prendeva anche lei); test `coda_verifica` (mutazioni 3/3) |

### R21 — Service worker corretto e avvio leggero (U-183 in parte sul ramo; K-09, U-180, U-049, U-170 chiusi in v0.85.0)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| K-09 | media | M | Service worker: versioni di app e chunk mescolate prima di «Aggiorna»; un chunk mancante eseguito come HTML | `public/sw.js:35,43-45`; `src/07-sezionispiegazione.ts:20-27` | ✅ v0.85.0: file della versione dalla sua cache, ripiego index.html solo per navigazioni, `caricaChunk` rifiuta un file senza il modulo; test `sw_versione` (mutazioni 6/6) |
| U-180 | media | S | Service worker «rete prima»: l'avvio a caldo non usa la cache (4G −0,3 s, lie-fi −6 s) | `public/sw.js:43-45` | ✅ v0.85.0: cache prima dentro la versione (precache completo), la nuova entra con «Aggiorna» o da sola a freddo |
| U-049 | bassa | S | Il SW cancella `imc-testo-pdf` a ogni aggiornamento; elenco `FILE` scritto a mano | `public/sw.js:3,22` | ✅ v0.85.0: si cancellano solo le cache `imc-<build>` (imc-testo-pdf resta); `FILE` generato da `build.mjs` con `FUORI_DAL_WORKER` |
| U-170 | bassa | S | Aggiornamento: etichetta «v0.74.0 → vmxavvyr6»; controllo «stessa versione» mai attivo | `public/sw.js`; `src/09-main.ts:351,370` | ✅ v0.85.0: il worker risponde «app+build»; confronto sulla build (`BUILD`), etichetta «v0.84.0 → v0.85.0» o «correzioni» |
| U-183 | bassa | M | Avvio: `preparazione.js` per una riga, pacchetti del sito in serie, GSI senza account, CSS di funzioni rare, font non precaricati | `src/07-studiaora.ts:20-22`; `src/07-studio.ts:125,134-140`; `src/09-main.ts:283`; `src/06-drive.ts:351-355`; `public/style.css`; `public/index.html` | ✅ (08/12, v0.87.0 su main): font 400/700 precaricati da `index.html` (il browser li prende dal preload); pacchetti del sito scaricati insieme e importati nell'ordine dell'indice, uno che manca non ferma gli altri (prima: in serie, e un errore interrompeva l'elenco). Test `avvio_leggero` (rosso prima 4 FAIL). NON fatti, con motivo: GSI pigro (script già asincrono; 9 punti di accesso e rischio popup bloccato), `preparazione.js` nel nucleo (8 KB gzip in cache del worker; `app.js` a 305/306 KB), CSS delle funzioni rare (misurato 08/12: all'avvio si usano ~115 regole su ~1.150, 15 KB su 129; A/B con CSS ridotto alle sole regole d'avvio, CPU 4×, 12 giri alternati: FCP 360 contro 410 ms di mediana, distribuzioni sovrapposte, nessun guadagno; resta solo ~24 KB gzip di rete alla prima visita, poi in cache del worker: non vale un secondo meccanismo di caricamento e il rischio di pagine senza stile) |

### R22 — Prestazioni coi dati grandi (0 aperti: U-147, U-181, U-182 in v0.86.0; U-184 in v0.87.0)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-147 | media | S | Serie ricorrenti srotolate dall'inizio: Oggi 224 → 102 ms coi dati grandi; long task all'avvio | `src/03-modello.ts:320-360,364-383,386-393`; `src/09-main.ts:268-297` | ✅ (v0.86.0) parte 1 (08/12): la serie parte vicino alla finestra se non ha `count` (200 serie di 5 anni: 167,8 → 1,6 ms); sparisce anche il tetto dei 3000 passi (una serie di 10 anni oggi non compariva); test `serie_veloci` (equivalenza su 400 casi, mutazioni 5/5). ✅ (08/12, sul ramo) anche `controllaAvvisi`/`Notifiche.programma` dopo il primo fotogramma (`src/09-main.ts`), test `avvio_avvisi` (mutazioni 3/3) |
| U-181 | media | M | Calcoli derivati senza memo per versione: appunti ri-analizzati, mazzi riordinati, Cerca che normalizza a ogni tasto, memo invalidati da ogni salvataggio | `src/07-appunti.ts:96-108,119-123,377`; `src/07-coda.ts:50-53`; `src/07-carte.ts:29`; `src/08-viste.ts:442-459`; `src/03-modello.ts:199-205,230`; `src/07-studio.ts:109-112,215` | 🟡 (08/12, v0.86.0): fatte le parti S. `normRec` (`src/01-util.ts`) per Cerca, Note e Appunti: un tasto con 400 eventi chiama `norm` 5 volte invece di 406; sezioni degli appunti per testo (180 analisi → 0 a dati fermi); «appunti da ripassare» per (`Stato.ver`, giorno); `Carte.mazzi()` per `Stato.ver` (237 confronti → 0). Test `memo_derivati` (spie sul lavoro, non cronometro; mutazioni 7/7). Versione per tipo (M) misurata e NON fatta: dopo un salvataggio estraneo il ricalcolo delle memo di Studio (`pkStep`, `pkPiani`) costa < 0,01 ms con CPU 4× e il disegno di Oggi 11–12 ms; si riapre solo se un profilo mostra una memo costosa |
| U-182 | media | S | La sync Drive scarica e ricarica tutto `dati.json` a ogni modifica | `src/06-drive.ts:287-318,343-348` | ✅ (08/12, v0.86.0): se la firma di `dati.json` è quella lasciata dall'ultimo sync riuscito (anche quella restituita dal proprio caricamento), niente download né unione; si carica solo se qui c'è di più nuovo. Sync completo al primo giro dopo l'apertura, con record spariti qui (`Stato.generazione`), cambio account, backup del giorno da fare, risposta senza `version`. Trovato e corretto anche: dati locali di un altro account a metà sync → `dati.json` doppio e backup nella radice di Drive. Test `sync_firma` (mutazioni 5/5; il caso nuovo fallisce su main) |
| U-184 | bassa | M | Primo quiz di una materia: si scarica la banca intera (1,1 MB) per una scheda | `src/07-quizapp.ts:31-38`; `build.mjs:118-128` | ✅ (08/12, v0.87.0): la build scrive anche un file per scheda (`studio/banca/scheda/<id>.json`, 217 file, mediana 4,7 KB gzip, massimo 7,8 KB, contro 79–170 KB della materia); `Banca.scheda` lo usa se la materia non è già in memoria; se manca, ripiega sulla materia. Test `banca_scheda` (tutte le 3.906 domande nei file, stesse domande e ordine della materia; rosso prima 5 FAIL; mutazione rilevata). Banche intere lasciate in `dist` come ultimo ripiego |

## Ondata 3 — Un solo archivio

### R9 — Piano AI come cittadino di prima classe (12 aperti, 46.0 h; U-209 e U-208 chiusi sul ramo il 09/12)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-019 | alta | M | Il piano AI pianifica sopra gli impegni dell'app e nella griglia li copre | `src/08-viste.ts:350-357`; `src/07-pianiai.ts:43`; `src/06-gcal.ts:143-147` | ✅ 08/12 (68ff59b, 631bde2): impegni dell'app nell'occupato (ricorrenze, categorie nascoste; «tutto il giorno» no), sessioni ed eventi in una sola impaginazione della griglia; E2E `u019_piano_impegni` |
| U-027 | alta | L | Le unità del piano AI non esistono per gli altri strumenti: Studia ora, Preparazione, Statistiche, Errori, ComponiQuiz, Verifica dalla lettura (mai raggiungibile dall'ospite), «Punti deboli per tipo»; a fine sessione tutti i minuti vanno alla prima voce | `src/su-richiesta/07-studiaoraui.ts:55,67`; `src/07-extra.ts:28,161`; `src/su-richiesta/07-componiquiz.ts:84`; `src/07-studio.ts:655`; `src/su-richiesta/07-fontistudioui.ts:4-5,236`; `src/su-richiesta/07-studiaoraui.ts:136-143`; `src/07-extra.ts:63-75`; `src/su-richiesta/07-adattapiano.ts:12-41`; `src/07-progressi.ts:34`; `src/07-quizapp.ts:561-570` | 🟡 09/12 notte: scouting fatto, `docs/scouting/2026-12-09-indice-unita.md` (mappa dei 9 consumatori, prove [A]/[B], opzioni A/B/C con ore). Proposta: C (minuti per voce, quiz `qc-` nella materia, ~3 h) poi A (indice unico `Argomenti` in 3 tappe, ~12 h); B scartata (doppione). 4 decisioni per l'utente. **Tappa C1 fatta di notte** (difetto confermato, reversibile): a fine blocco del timer di «Studia ora» un record `sessione` per voce, minuti divisi coi secondi di ciascuna voce in questa sessione (`SessioneStudio.quote`, nel motore; totale del timer invariato; voci senza argomento → materia della sessione); test `test/u027_minuti_voci.py` 7 controlli, rosso prima (tutto sulla prima voce). Decisione 2 presa di notte in via reversibile: una voce lasciata a metà conta i suoi minuti. **Tappa C2 fatta di notte:** «Punti deboli per tipo» mette i quiz creati (`qc-…`) nella materia della voce del piano (`voceId`) o in quella scritta nel quiz, non in «?» (`src/07-progressi.ts:15`); test `test/u027_deboli_qc.py` 6 controlli, rosso prima. Resta A (indice unico, ~12 h) con le decisioni 1, 3, 4 |
| U-187 | alta | M | Circuit breaker (de-load 48 h) automatico: sposta le voci di 2 giorni senza ricalcolare; giorni a 292 min su 180, 6 sovrapposizioni, L1 dopo L3 | `src/07-pianificatore.ts:749-760,767-789`; `src/07-quizapp.ts:175`; `src/07-pianiai.ts:244-258` | ✅ 08/12 (2144c79): ricalcolo dalla fine del de-load (giorni del de-load interi, ripassi non doppi); critico = niente de-load con i rimedi; annullabile anche a ricalcolo in corso; E2E `u187_deload` |
| ALL-1/2/3 | alta | S | Allineamento dei piani AI dopo U-019: due piani AI si sovrappongono; lo specchio Google mette le sessioni all'ora fissa dell'avviso e da 60'; l'anticipo dopo un'illusione mette un'attività da 45' in un buffer da 20' sopra la voce dopo | `src/07-pianiai.ts:38-43,81`; `src/06-gcal.ts:122-129`; `src/07-pianificatore.ts:696-704` | ✅ 08/12 (c09f73c; prima il wizard nel chunk piano-crea.js, 94ce806): occupato con le sessioni degli altri piani AI alla data reale; specchio all'orario e con la durata vera; buffer solo se l'attività ci sta (finestre, impegni, altre voci). Rosso prima: 58/58 sopra, 08:30–09:30 invece di 16:20–16:55, L3 18:00–18:45 sopra le 18:20. Mutazioni 9/9 rosse. Aperto a parte: creazione → primo ricalcolo non è un'identità (blocchi 48' → 30', 53 → 40 sessioni) |
| U-054 | media | M | La data d'esame del piano AI non è un esame (Oggi, Esami, ritenzione) | `src/07-pianiai.ts:71,138,186`; `src/07-studiaora.ts:62`; `src/07-memoria.ts:35` |  |
| U-055 | media | M | «Ripassa» conta cose diverse in Oggi, Studio e notifiche | `src/06-notifiche.ts:75-77`; `src/07-coda.ts:103`; `src/07-studio.ts:531` |  |
| U-056 | media | M | Riga di studio: 24 «Inizia», 142 «Quiz», 96 «Timer» nell'Agenda a 360; tocco morto sulle voci AI | `src/07-studio.ts:473-476,651,655-657`; `src/su-richiesta/07-calpilota.ts:21-37` | ✅ 08/12 (sul ramo, opzione A scelta dall'utente): ⋯ visibile + tocco prolungato con la stessa lista `MenuLungo.voce` (Studia · Quiz · Sposta · Avvia timer · Flashcard · Appunto) in Piano, Oggi e Agenda; testo della riga del Piano a 360 px 3 → 152 px; voce senza schede: il tocco apre il menu; ⋯ di CalPilota tolto. E2E `test/u056_riga.py` (base: 3 FAIL + interruzione; mutazioni 9/10 + 1 equivalente). In main (dd37c1a). Allineamenti dell'08/12: nel Piano simulazioni, verifiche e revisioni si avviano al tocco, con un solo criterio `voceAvviabile()` (`test/u056_sim_piano.py`); nell'indice del libro in Biblioteca la pagina va sotto il titolo (titolo minimo 50 → 263 px, «Quiz» non esce più dallo schermo) e c'è il tocco prolungato sull'argomento (`test/u056_bib_indice.py`) |
| U-057 | media | S | Voci del piano AI: ora e durata ripetute, date ISO e codici nelle etichette | `src/07-studio.ts:472,487-489`; `src/07-pianiai.ts:186` | ✅ 08/12 (sul ramo): ora e durata una volta (`sottoVoce`, anche per Buffer nel Piano); titolo di riga `Studio.nomeVoce` («Chi · Legami chimici 1 · L1 Comprensione», prima «Chi C1 L1 · …»); `Studio.etichetta` leggibile anche da sola (mai `~`, date compatte o ISO; «settimana finale 22 dic»); `Studio.sigla` dove il nome sta già sotto (Sposta, Chiusura, Ripianifica); titolo del piano «🧠 Chimica entro 29 dic» (`PianiAI.titolo`) e migrazione dei piani salvati (`PianiAI.migraTitoli` nel registro MIGRAZIONI). E2E `u057_etichette` (27 controlli; base 15 FAIL; mutazioni 11/11 rosse). Allineamento 1 (ok dell'utente): livello davanti al nome dell'unità («Chi · L1 Comprensione · Legami chimici 1 (1/2)»), solo vista; in Oggi resta visibile prima dei puntini (28 controlli, mutazione 3 FAIL) |
| U-058 | media | S | Andare a Studio non azzera la sotto-vista: «In ritardo» apre il posto sbagliato | `src/07-studio.ts:503`; `src/su-richiesta/07-oggipilota.ts:13`; `src/08-lungo.ts:61` | ✅ 08/12 (sul ramo): un solo ingresso `vaiStudio(vista, { piano, step, sub })` in `src/08-viste.ts` (sceglie la vista, chiude lo step aperto, riporta il piano su oggi) per tutti gli ingressi da fuori Studio (29 chiamate in 11 file, prima scritte a mano: 18 non chiudevano lo step, la tessera del pilota apriva l’ultima vista guardata); la tessera «step di oggi» del pilota apre il Piano. Il tasto Studio della barra resta com'era (chiude lo step, tiene l'ultima vista). E2E `test/u058_studio.py` (rosso sulla base: 8 FAIL; mutazioni 10/10) |
| U-185 | media | M | Questionario del piano AI: 3 risposte su 6 e il blocco «🎯 3 domande» non cambiano il piano (11 varianti, piano identico); avviso falso dei «micro-blocchi da 35 minuti» | `src/07-pianiai.ts:153`; `src/07-pianificatore.ts:333-337,546-548,568-584,704` |  |
| U-186 | media | S | Chi studia la sera non crea il piano: fascia tagliata alle 21:30 senza avviso; il rimedio «Aggiungi minuti» alza le ore e non le finestre (ciclo senza uscita) | `src/07-pianificatore.ts:115,180,258-259`; `src/su-richiesta/07-pianocrea.ts:93` (il wizard è nel chunk dal 08/12, 94ce806) | ✅ 08/12 (f204e35): limite serale detto sotto «Alle» e sceglibile fino ad «Alle» (`limiteSera`, 21:30–24:00), anche in «⚙ Ore e livello»; piano critico per il taglio lo dice e propone «Studia anche dopo le 21:30»; «più minuti» simulato sulla capacità vera (ore, finestre o entrambe; finestre fino al limite serale poi dalle 7:00; ore entro il livello concesso dal sonno; non proposto se non basta). Rosso prima: E2E `u186_sera` 8 FAIL, Node 4 FAIL. Mutazioni 13/15 rosse (2 equivalenti). |
| U-194 | media | S | Da ospite con il piano vuoto «Studia ora» avvia 50 minuti di solo «Richiamo finale» | `src/su-richiesta/07-sessionestudioui.ts:292-294` | ✅ 08/12 (sul ramo): il foglio «▶ Studia ora» conta solo le voci di studio; se sono zero, senza piani dice «Non c'è ancora niente da studiare» con «＋ Crea piano» e «📚 Apri la Biblioteca» (stessi ingressi di «Inizia in 3 passi»), con piani il messaggio di prima; «Inizia» non avvia e lo spiega. Motore invariato (il richiamo finale resta dopo lo studio). E2E `u194_vuoto` (rosso 6 FAIL sulla base, mutazioni 9/9 rosse) |
| U-083 | bassa | S | «Pagine lette» sale facendo un quiz (etichetta di una metrica di schede) | `src/07-cattura.ts:98`; `src/07-studio.ts:212,570,605` (misurati l'08/12: `:220,622,657`) | ✅ 08/12 (sul ramo, opzione A scelta dall'utente): misura prima, 1 quiz senza letture → totale 0/97 → 3/97, sottostep 0 → 3 di 23. Ora «pag. schede fatte» nella casella (1 riga a 360 px, 17 px come le vicine; il testo intero andava su 2 righe) e «Pagine delle schede fatte: x di y» nel sottostep; campo `pagLette` → `pagFatte`. Metrica invariata. La lettura vera resta nel visore delle fonti («Pagina letta», `lettureStudio`), scelta dell'utente. Scouting `docs/scouting/2026-12-08-pagine-lette.md`. E2E `test/u083_pagine.py` (base 5 FAIL; mutazioni 7/7 rosse) |
| U-142 | bassa | S | Il riassunto di «Adesso» ripete la prima voce e conta male | `src/su-richiesta/07-studiaoraui.ts:202-214` | ✅ 08/12 (sul ramo): misura prima a 360 px, tre casi: «🧊 Prova a freddo Chi 2.2 … Poi: Chi 2.2» (6 schede ridotte all'argomento della prima voce), «✏️ Da rifare · Bio 1.1 … Poi: Chi 2.2 + 3 errori» (prima voce ricontata; 3 = schede, non errori), «🎯 Quiz da rifare (2) … Poi: … + 2 quiz da rifare + … + Bio 2.2» (prima voce ricontata, ordine fisso diverso dalla sessione). Ora «Poi» elenca solo le voci dopo la prima, un pezzo per tipo nell'ordine della sessione, sempre col numero e con singolare/plurale giusti: «2 schede da rifare + 1 prova a freddo + 3 schede da studiare (Chi 2.2)»; l'argomento della prima voce non si ripete. Stesse parole del registro errori («schede da rifare»). E2E `test/u142_adesso.py` (3 scenari, 35 controlli; base 8 FAIL; mutazioni 8/8 rosse). `motore-studio.js` 30.141 B gzip (+122). Allineamento 1 (ok dell'utente): «Ripassa» dice «N ripasso/ripassi» al posto di «N sotto-step», anche nella riga della coda (scenario D, base 5 FAIL, mutazioni 4/4); allineamento 2: `allinea_piani_ai` con l'orologio fisso (era rosso di sera anche sulla base) |
| U-153 | bassa | S | «Ripianifica» proposto quando nessuno step ha posto | indicatore «In ritardo» di Studio › Piano | ✅ 08/12 (sul ramo): misura prima a 360 px (02/12, chiusura del piano il 03/12): 35 step in ritardo, 0 giorni utili, «Ripianifica» in Oggi e Studio, foglio con 35 «nessun posto», «Conferma» → «Spostati 0 step». Ora `Ripianifica.fattibile()` (`src/07-ripianifica.ts`) decide pulsante dell'indicatore (`src/07-studio.ts:560`), pulsante del piano scelto (`:603`), voce del menu esame (`src/08-lungo.ts:124`, allineamento 1) e foglio («Chiudi», niente «Spostati 0 step»); la chiusura serale promette «potrai ripianificarlo» solo se resta posto (`src/07-chiusura.ts:51`, allineamento 2). E2E `u153_ripianifica` (orologio fisso, 29 controlli): base 5 + 3 FAIL, mutazioni 13/13 rosse; `aiuti` con orologio fisso, `inventario` −4 «Ripianifica» del 03/12. |
| U-206 | bassa | S | L'indicatore «In ritardo di N step» conta tutti i piani attivi, «Ripianifica» sposta solo quelli del piano principale (70 contro 35 con un piano generato) | `src/07-studio.ts:554,560` | scelta di prodotto: scouting (allineamento 3 di U-153) |
| U-208 | media | M | La stima di fattibilità dice «ottimale», il piano esce «critico»: Psicologia 115 h necessarie su 173 disponibili, eppure 164 attività fuori calendario e le ultime 9 unità mai iniziate (la nota «Piano parziale» lo dice, la stima no). 3 piani su 30 (semi 1-5) | `src/07-pianificatore.ts:245,294-318` (stima) contro `:411-566` (`compilaTimelineNeuro`) | ✅ 09/12 notte sul ramo. Causa (misurata): il calendario mette ogni livello in blocchi da 30′ a maxB (`pezzi`), la stima contava i minuti grezzi; un'unità di 3 pagine valeva 30′ stimati e 120′ in calendario (psicologia: 115 h stimate, 142 h di studio messe e 164 attività ancora fuori). Fix: `oreNecessarie(…, maxB)` conta i blocchi come `compilaTimelineNeuro` (`bloccoStima`); `pezzi` non tronca più i minuti (n·max < min). Taratura su 42 piani (semi 1–7): rapporto ≤ 0,89 → 28 piani tutti completi; ≥ 1,21 → 9 piani tutti critici; P9 da 7 rossi a 0. `SERRATO` 1,15 invariato (fascia 1,0–1,15: 3 casi, 2 critici: decisione da rivedere). Test Node «U-208» (rosso su ba144db) |
| U-209 | media | S | Ripianifica dei piani AI supera le ore massime del giorno: lo step entra in un buffer senza confrontarne i minuti, e senza buffer i giorni si contano a step contro `capienza` = voci del giorno più pieno + 1 (es. 108 → 228 minuti su 120). 28 piani su 30 | `src/07-pianificatore.ts:563,768-777`; `src/07-ripianifica.ts:25-41,51-61` | ✅ 09/12 notte sul ramo. Nei piani AI il tetto del giorno è in minuti (ore massime; 60′ il giorno prima dell'esame), non in numero di step; un buffer prende lo step solo se lo contiene e se il giorno non supera il tetto (`riassorbi(…, entra)`); «Giorni leggeri» sceglie il giorno con meno minuti; testi del foglio allineati. Corpus: R3 da 6/6 libri rossi (seme 1) a 0 su 42 piani (semi 1–7). `test/u209_ripianifica_ore.py` 12 controlli (rosso su ba144db: 9 FAIL); test Node `testIsolamentoPianiEsistenti` aggiornato al contratto corretto (rosso sulla base) |

### R10 — Biblioteca e materie come sorgente unica (14 aperti, 65 h; U-207 e U-202 chiusi sul ramo il 09/12, U-036 a metà)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-036 | alta | L | Libro diviso in più file: libri separati e pagine della seconda parte sbagliate | `src/su-richiesta/07-bibliotecaui.ts:64-70` (`aggiungi`), `src/su-richiesta/07-biblioteca.ts:43-44` (`unisci`), `src/su-richiesta/07-mappapagine.ts` (`parteDi`) | 🟡 09/12 notte sul ramo, parte 1: all'aggiunta (dispositivo e Drive) «Titolo a-b.pdf» entra nel libro «Titolo» con `segmentoDa` = a, se l'intervallo è credibile (combacia con le pagine del PDF ±5%; senza pagine note ≥ 10 pagine e non due anni) e se quel libro è già a parti; le parti restano in ordine di pagina (prima, aggiunte al contrario, «pagina n» apriva la parte sbagliata). `segmentoDa`/`nomeLibro` hanno una sola fonte, `MappaPagine`; `MasterPrompt` delega. Test `test/u036_libro_diviso.py` (7 controlli, rosso su 7c90854). **Resta**, parte 2 (~3 h): «Unisci in un libro» per i libri già separati prima di questa versione: interfaccia nuova, da decidere con l'utente |
| K-08 | media | S | Editor del corso: Invio su «+ Materia» crea materie orfane, la rinomina non aggiorna il record, `nuovoCodice` duplica i codici; anche il wizard del piano crea la materia a un tentativo annullato e salva un profilo di salute mai compilato (famiglia K-18) | `src/07-extra.ts:290,298-299,307`; `src/07-pianiai.ts:70,151` |  |
| U-035 | media | M | Materie: sorgenti diverse nei selettori; la Biblioteca preseleziona in silenzio la prima materia («Chimica») | `src/su-richiesta/07-centroui.ts:294`; `src/07-extra.ts:257-263`; `src/su-richiesta/07-bibliotecaui.ts:124` |  |
| U-052 | media | L | Una decina di selettori di libri con filtri propri; FontiStudio aggira la Biblioteca; tre editor della mappa delle pagine, e «Conferma la mappa» sostituisce la misura con una sola ancora (poi il Centro la cancella) | `src/su-richiesta/07-crea.ts:29`; `src/su-richiesta/07-fontistudioui.ts:123-142`; filtri in `src/07-pianiai.ts:65`, `src/07-creaquiz.ts:344`, `src/su-richiesta/07-quizpiano.ts:14`; mappa: `src/su-richiesta/07-fontiindiceui.ts:57-62`, `src/su-richiesta/07-centro.ts:396-422`, `src/su-richiesta/07-biblioteca.ts:77-87` |  |
| U-053 | media | M | Import (.ics, backup, .imcpack) solo dal dispositivo; `scegliFile` non si risolve se si annulla | `src/08-viste.ts:487,524,660,691`; `src/07-dominio.ts:295-306,394` |  |
| U-061 | media | M | Cerca: «Nessun risultato» sotto i risultati; non trova libri, carte, impostazioni | `src/08-viste.ts:452,459,561-566`; `src/su-richiesta/07-preparazione.ts:263-277` |  |
| U-093 | media | M | Allegati (📎, anche dalla Biblioteca) solo in modo «A mano» | `src/07-appunti.ts:298,313` |  |
| U-095 | media | M | Panoramica del libro senza azioni, con id e impronte; «Usato da» non cliccabile | `src/su-richiesta/07-bibliotecapagina.ts:123-132,223` |  |
| U-189 | media | M | «📏 Misura pagine» del Centro crea in Biblioteca libri fantasma («Solo metadati», «1 file su Drive» falso), anche se il Centro viene annullato | `src/su-richiesta/07-strumentiquiz.ts:192-198,225-231`; `src/su-richiesta/07-centro.ts:343-356`; `src/su-richiesta/07-bibliotecapagina.ts:19` |  |
| U-202 | media | S | Biblioteca: Annulla o Esc sulla domanda di versione crea un libro doppione «Titolo (2)» | `src/su-richiesta/07-bibliotecaui.ts:82-84,89` | ✅ 09/12 notte sul ramo: tre esiti distinti (nuova versione / libro diverso / niente); Annulla o Esc non aggiungono il file, lo dicono nella nota e tolgono i suoi byte dalla cache. Test `test/u202_versione_annulla.py` 8 controlli, rosso prima («Dup (2)»), mutazione della pulizia della cache rossa |
| U-204 | media | M | Nuova versione di un PDF: indice e mappa delle pagine della vecchia restano e piano, QuizPiano e lettore li usano | `src/su-richiesta/07-biblioteca.ts:36-44`; `src/su-richiesta/07-bibliotecaui.ts:71`; `src/su-richiesta/07-quizpiano.ts:26,125`; `src/su-richiesta/07-lettore.ts:38,62`; `src/su-richiesta/07-centroui.ts:84` |  |
| U-164 | bassa | S | Lettore: «Vai a pagina» muto, numeri PDF e stampati misti | `src/su-richiesta/07-lettore.ts:46-48,63,74,97` |  |
| U-165 | bassa | S | La ricerca della Biblioteca non trova gli argomenti dell'indice | `src/su-richiesta/07-bibliotecapagina.ts:37` |  |
| U-166 | bassa | S | «Correggi una pagina» accetta un numero romano per un argomento arabo | `src/su-richiesta/07-bibliotecapagina.ts:177` |  |
| U-167 | bassa | M | Selettore di Drive essenziale (40 risultati, niente cartelle) | `src/06-drive.ts:208-215,427-459` |  |
| U-205 | bassa | M | Versione del PDF proposta solo se il nome del file è identico; versioni conservate senza azioni | `src/su-richiesta/07-bibliotecaui.ts:55-71`; `src/su-richiesta/07-bibliotecapagina.ts:124-129` |  |
| U-207 | media | M | Indice dei libri con l'impaginazione OpenStax: le righe senza numero («CHAPTER 1» a capo, poi «Introduction 5», «Key Terms 41») diventano argomenti con la pagina di un altro capitolo; pagine all'indietro, un capitolo mancante, un'unità «Introduction» di 272 pagine. 3 libri su 6 (Economia, Fisica, Statistica), a ogni giro | `src/su-richiesta/07-indicelibro.ts:28-99` (`prepara`, `righeDi`, `scegli`) | ✅ 09/12 notte sul ramo. Causa: con ≥ 3 voci numerate le righe senza numero restavano se erano la maggioranza (OpenStax: «Introduction», «Key Terms», «Review Questions» in ogni capitolo) e il loro numero progressivo, riordinato con i veri, le metteva dopo l'ultimo capitolo («35 Critical Thinking Questions → 81»). Fix in `scegli`: con sezioni a più livelli (≥ 3 «x.y») restano solo le voci numerate. Corpus: I2/I3 da 3 libri rossi a 0 (economia 1–34, fisica 1–23, statistica 1–13 completi, 0 pagine all'indietro). Fixture OpenStax sintetica in `test/bib_indice.py` (rossa su ba144db) |

### R8 — Archivio quiz unico e un motore (12 aperti, 56.5 h)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-029 | media | M | Riaprire un quiz dal piano riparte da 1 e accumula tentativi aperti | `src/07-quizapp.ts:233`; `src/07-creaquiz.ts:244` |  |
| U-030 | media | L | Domande dei quiz in più archivi e motori; Cerca legge solo `qcreato` | `src/07-quizrifare.ts:12`; `src/su-richiesta/07-codaquizqualita.ts:153,162`; `src/07-aigen.ts:106,152`; `src/07-domande.ts:1-12`; `src/su-richiesta/07-preparazione.ts:274` |  |
| U-031 | media | S | «Ricalcola da oggi» stacca i quiz dalle voci del piano | `src/07-pianificatore.ts:449`; `src/su-richiesta/07-adattapiano.ts:44-63`; `src/su-richiesta/07-quizpiano.ts:84`; `src/07-creaquiz.ts:436` | ✅ 09/12 notte sul ramo: il foglio Quiz della voce trova i quiz dell'unità (uid, o terzo pezzo di «COD~pid~uid~L…» per quelli salvati prima: nessuna migrazione), quindi anche dopo «Ricalcola» (chiavi `.r<rev>`) e dagli altri livelli della stessa unità; non da altre unità né da altri piani. 0 byte in app.js. Test `test/u031_quiz_ricalcola.py` 6 controlli, rosso prima |
| U-032 | media | S | Con una chiave diversa da Groq/Gemini «Genera il quiz» apre in silenzio «Le scrivo io» | `src/su-richiesta/07-quizpiano.ts:168`; `src/07-creaquiz.ts:400,549`; `src/07-assistente.ts:140` |  |
| U-073 | media | L | 13 ingressi e 3 motori per i quiz; Prova a freddo e Simulazione chiedono Google anche con domande locali; nella sessione la Prova a freddo non si spunta mai da sola | `src/07-freddo.ts:36`; `src/07-simulazioni.ts:39`; `src/07-studio.ts:320`; `src/su-richiesta/07-studiaoraui.ts:175-193` |  |
| U-074 | media | M | Ingressi duplicati per generare quiz: l'Automatica senza libri apre il vecchio modulo da 16 campi; il modulo leggero ha 22 controlli, prompt solo per Gemini, la clipboard negata sovrascrive il testo incollato, materia «Studio» | `src/su-richiesta/07-crea.ts:36,64`; `src/07-creaquiz.ts:251`; `src/su-richiesta/07-codaquizui.ts:349`; `src/su-richiesta/07-quizpiano.ts:78,92`; `src/07-creaquiz.ts:493-600,553,570` |  |
| U-075 | media | M | Formati JSON dei quiz non condivisi: l'export della coda non si reimporta; le domande del Centro (4 opzioni) non si correggono con «Modifica», che ne vuole 5 | `src/su-richiesta/07-codaquizui.ts:8-11`; `src/07-importadrive.ts:174`; `src/07-creaquiz.ts:33,83-88,495`; `src/07-aigen.ts:16`; `src/07-appunti.ts:251`; `src/07-quizapp.ts:723-727`; `src/su-richiesta/07-diagnosiquiz.ts:86` |  |
| U-077 | media | M | «Quiz da rifare» fantasma dopo «Modifica» di una domanda | `src/07-quizrifare.ts:13,18,49`; `src/07-creaquiz.ts:208` |  |
| U-078 | media | S | «Chiudi» del quiz porta a «Quiz creati in app» | `src/07-creaquiz.ts:244`; `src/su-richiesta/07-quizpiano.ts:88` |  |
| U-082 | media | M | Stesso quiz per tutti i livelli dell'unità (L1–L4 e ripassi) | `src/su-richiesta/07-quizpiano.ts:83,88` |  |
| U-086 | media | S | Quiz creato da un capitolo intitolato col nome del libro | `src/su-richiesta/07-quizpiano.ts:66,168,170`; `src/07-creaquiz.ts:435` |  |
| U-151 | bassa | S | «I miei quiz»: «ultima: 1/1» e «fonti:» vuoto | `src/07-creaquiz.ts:253-255` |  |

### R7 — Archivio PDF a due spazi (3 aperti, 11.5 h)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-050 | media | M | PDF locali: il libro compare su tutti i dispositivi con l'etichetta falsa «Su questo dispositivo» | `src/su-richiesta/07-biblioteca.ts:1-7,46-51`; `src/07-studio.ts:365` |  |
| U-051 | media | M | PDF di Drive senza versione: lettore vecchio, doppio download, pagine non contate | `src/06-drive.ts:441`; `src/su-richiesta/07-bibliotecaui.ts:91`; `src/su-richiesta/07-lettore.ts:28`; `src/su-richiesta/07-biblioteca.ts:51` |  |
| U-132 | bassa | S | Interni di PdfCache, coda e tipi per account ricopiati in Privacy e Biblioteca | `src/06-privacy.ts:54-57,65-70,124`; `src/su-richiesta/07-bibliotecaui.ts:96-103` |  |

### R5 — Ciclo di vita dell'account (7 aperti, 14.0 h)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-008 | media | S | «Esci soltanto» non sincronizza, il timer resta vivo, il token si riprende da solo | `src/06-privacy.ts:145-150`; `src/06-drive.ts:122-127,345-347,374-379` |  |
| U-009 | media | M | Cambio account: testo ambiguo, dati ospite cancellati se il dispositivo aveva già un account, nessun «Cancella» senza Drive | `src/06-privacy.ts:36-37,83-94,146,159` |  |
| U-116 | media | S | «Sincronizza ora» apre il login Google invece di sincronizzare | `src/08-viste.ts:512` (logica giusta in `src/08-lungo.ts:84`) |  |
| K-18 | bassa | S | Profilo biopsicologico, segnalibri del lettore e fonti escluse solo su un dispositivo e lasciati a chi entra dopo | `src/07-pianiai.ts:54-58`; `src/su-richiesta/07-lettore.ts:6-8`; `src/su-richiesta/07-strumentiquiz.ts:17`; `src/06-privacy.ts:39-47` |  |
| U-117 | bassa | S | Account corrente letto in 3 modi e 26 punti (debito latente) | `src/03-modello.ts:229`; `src/su-richiesta/07-codaquiz.ts:154-159` |  |
| U-131 | bassa | S | «Collega il tuo Google Drive» promesso a chiunque, ma l'app ammette 2 account | `src/08-viste.ts:513`; `src/06-drive.ts:29,273-276` |  |
| U-168 | bassa | S | «Scollega» ed «Esci da questo dispositivo» sono lo stesso comando | `src/08-viste.ts:509`; `src/06-privacy.ts:159` |  |

### R11 — Dominio letto dai dati (3 aperti, 11.5 h)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| K-07 | media | M | Tabelle: archivio parallelo (modello «Studio» con materie fisse) che compare solo nel Mese | `src/07-tabelle.ts:94,209`; `src/08-viste.ts:157,288`; `src/03-modello.ts:126` |  |
| U-026 | media | M | Dominio fisso nei prompt («semestre filtro di Medicina», Chimica/Biologia/Fisica) in 11 punti | `src/07-appunti.ts:441,467,508`; `src/07-spiegazioni.ts:59-64`; `src/07-rapido.ts:94`; `src/07-simulazioni.ts:110`; `src/07-aigen.ts:37`; `src/su-richiesta/07-audio.ts:51`; `src/07-assistente.ts:83`; `src/07-locale.ts:130`; `src/06-trova.ts:44`; `src/07-dominio.ts:155-156` |  |
| U-062 | media | S | L'assistente non conosce la Biblioteca | `src/07-assistente.ts:25-28,91-92`; `src/07-locale.ts:128` |  |

### R4 — Bus d'eventi e concorrenza (3 aperti, 18.5 h)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-048 | media | L | Scritture concorrenti sullo stesso record: vince l'ultimo (due editor, due schede, due dispositivi) | `src/03-modello.ts:133-150,247-262`; `src/07-appunti.ts:189-190` |  |
| U-094 | media | S | Reimportare un appunto da Drive sovrascrive le modifiche fatte nell'app | `src/07-appunti.ts:69-71` |  |
| U-124 | media | M | Nessun bus d'eventi; con Drive collegato un tocco fa 2 ridisegni completi nello stesso compito | `src/03-modello.ts:144-150,230-234`; `src/06-drive.ts:92,343-348`; `src/09-main.ts:277`; `src/04-componenti.ts:38-60` |  |

## Ondata 3b — Quaderno di studio (CONFERMATA dall'utente 08/12: dopo R8 e R10, ordine NB-1…NB-8)

Fonte: `docs/scouting/2026-12-08-notebooklm-confronto.md` (confronto con NotebookLM / Gemini Notebook). Principio: il «Quaderno» è la pagina della materia/libro in Biblioteca con tre zone, Fonti · Chiedi · Crea. «Crea» assorbe gli ingressi dei quiz (R8 U-074), così le funzioni nuove tolgono doppioni invece di aggiungerne. Tutto gratis: 0 token o pool di chiavi gratuite, nessun server, tutto in chunk. Si fa dopo R8 e R10 (scelta A dell'utente). Privacy: la ricerca nelle fonti è solo locale (BM25), niente embedding.

| ID | Priorità | Effort | Cosa | Base già nel codice | Prova di efficacia | Nota |
|---|---|---|---|---|---|---|
| NB-1 | 1 | L | **Chiedi ai tuoi libri**: chat che risponde solo dalle fonti scelte, citazioni `[p. N]` cliccabili, «Salva come appunto», ripiego a 0 token con i brani BM25. **Solo ricerca locale BM25, niente embedding** (decisione dell'utente, privacy). **Interruttore «📱 Solo sul telefono»** (deciso 08/12): acceso = nessuna chiamata AI, risponde con i brani BM25 citati; forzato acceso e bloccato con la spiegazione se `Dominio.senzaAI()` (`src/07-dominio.ts:162`); predefinito acceso se Strict Privacy (`src/07-ia.ts:216`) è attiva; stato visibile accanto al campo della domanda. Test: con l'interruttore acceso, 0 richieste di rete verso i fornitori | `src/su-richiesta/07-indicepagine.ts:5` (BM25), `src/07-sezionispiegazione.ts:33` (`apriPaginaCitata`), ruolo «genera» di `src/07-ia.ts` | risposte verificabili; autospiegazione g≈0,55 [A] se in modo tutor | ~36 domande/giorno solo su Groq (200k TPD, `src/07-ia.ts:266`) + Gemini; master prompt e dossier esterni diventano doppioni da rivedere |
| NB-2 | 2 | M | **Mappa concettuale** dall'indice del libro e dalle unità, colorata dalla padronanza, con modo «completa» (nodi nascosti che entrano nel ripasso) | `07-indicelibro.ts`, `07-mappapiano.ts`, `07-padronanzaui.ts` | costruire g=0,72 contro studiare g=0,43 [A] (Schroeder et al.) | 0 token; SVG nostro in un chunk |
| NB-3 | 3 | M | **Ripasso audio**: copione a 2 voci (1 chiamata) letto con `speechSynthesis`, pause con una domanda della banca che aggiorna FSRS | `07-fsrs.ts`, banca quiz | ascolto≈lettura g=0,07 [A]; test intercalati [B] | voce Gemini TTS (S) solo dopo la prova dal browser che sia gratuita [?] |
| NB-4 | 4 | M | **Tutor socratico + istruzioni libere per materia** (Learning Guide) | Feynman `src/07-appunti.ts:545-555`; toni `src/07-dominio.ts:25-31,153` | generazione d≈0,40, autospiegazione g≈0,55 [A] | estende, non duplica |
| NB-5 | 5 | M | **Guida attiva e glossario**: prima la domanda, poi la risposta con citazione; glossario a 0 token dall'indice | indice del libro, BM25 | rileggere e riassumere: bassa utilità [A] → per questo attiva | niente «riassunto da leggere» |
| NB-6 | 6 | M | **Fonti nuove in Biblioteca**: testo incollato, Google Docs/Slides (spostati da CreaQuiz), pagina web se il CORS lo permette [?] | `src/06-trova.ts:95`, `src/07-creaquiz.ts:76` | — | con R10 U-052: un solo selettore |
| NB-7 | 7 | L | **Ricerca**: fonti generali (Wikipedia), poi deep research (piano → cerca → leggi → sintesi citata → importa come fonte) | — | — | prima prove reali di chiavi e CORS; Groq Compound scartato (ricerca web a pagamento) |
| NB-8 | 8 | S | **Contatore d'uso locale** per azione (solo sul dispositivo) | — | — | dati veri per l'Accorgimento 5 (funzioni inutili) |
| NB-9 | ultima | L | **Catalogo di fonti di ricerca per materia** (medicina, filosofia, storia, lettere, geostoria, geografia…), una scheda di scouting per materia | NB-7 | — | **accantonata dall'utente (08/12)**: da fare alla fine, dopo tutte le ondate; sostituisce la scelta «Europe PMC/PubMed per medicina» |

Scartati: Video Overview, slide, infografiche (costo e dettagli seduttivi [A]), fonti YouTube (captcha anche da server), condivisione dei quaderni, audio interattivo a voce. Stima: 50,5 h di piano, ≈ 12–25 h di orologio.

## Ondata 4 — Interfaccia

### R14 — Calendario: tempo, serie, impaginazione, specchio, notifiche (8 aperti, 26.0 h; U-013 e U-014 chiusi sul ramo il 08/12)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-013 | alta | M | Import .ics: RECURRENCE-ID distrugge la serie, TZID e VTODO ignorati, reimport che sovrascrive | `src/06-gcal.ts:174-215` (id :186-187, `Stato.salva` cieco :198) || ✅ 08/12 sul ramo (c04844c): RECURRENCE-ID → eccezione + evento staccato, CANCELLED → esclusione, TZID convertito in ora di Roma, VTODO → attività, reimport con impronta (nuovo/uguale/aggiornato/non sovrascritto); import/export nel chunk `ics.js` (3,3 KB) |
| U-014 | alta | M | Serie ricorrenti: «Tutta la serie» non sposta, eccezioni orfane, logica scritta due volte | `src/05-editor.ts:159-177,190`; `src/08-viste.ts:790-806` || ✅ 08/12 sul ramo (c04844c): modulo `Serie` unico (escludi/stacca/sposta/elimina) usato da editor e griglia; «Tutta la serie» sposta giorni, eccezioni e fine; eliminare la serie toglie gli staccati |
| K-03 | media | S | Promemoria degli eventi spostati dal «silenzio» dopo l'inizio dell'evento, con testo falso | `src/06-notifiche.ts:56,62` |  |
| K-04 | media | S | Spegnere le notifiche o rigenerare il codice non ferma quelle già programmate (fino a 72 h) | `src/08-viste.ts:705,716`; `src/06-notifiche.ts:100,135-138` |  |
| U-015 | media | M | Cambio d'ora: griglia sfalsata di un'ora e trascinamento che sposta di un'ora (2 giorni l'anno) | `src/08-viste.ts:294-299,792`; `src/03-modello.ts:366,376`; `src/01-util.ts:69` |  |
| U-017 | media | S | Trascinare un evento al tocco cambia anche settimana | `src/08-viste.ts:229-234,752-788` |  |
| U-018 | media | M | Specchio Google Calendar: orfani dopo «Ricopia tutto», id in collisione, 175 chiamate per interruttore | `src/06-gcal.ts:50,96,130-134`; `src/08-viste.ts:684,689` |  |
| U-066 | media | S | Un evento che finisce alle 00:00 compare il giorno dopo ma non in Oggi | `src/03-modello.ts:370,377,396` |  |
| U-070 | media | M | Settimana a 360: 6 eventi sovrapposti larghi 13 px | `src/08-viste.ts:294-311,324-330` |  |
| U-146 | bassa | M | Esportazione .ics incompleta; fuso Europe/Rome fisso | `src/06-gcal.ts:60,157-171` |  |

### R17 — Un solo archivio di testo e un solo campo rapido (10 aperti, 32.5 h; U-012 chiuso sul ramo il 08/12)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-012 | alta | M | Correggere un refuso nella domanda crea una carta nuova e perde la storia FSRS | `src/07-carte.ts:111`; `src/07-appunti.ts:43-46` || ✅ 08/12 sul ramo (c04844c): la carta riscritta (Damerau ≤ 20%) eredita memoria FSRS, inversa e contesto; prova rossa sulla build precedente 2 FAIL |
| U-059 | media | L | Note (Altro) e Appunti: due archivi di testo libero | `src/05-editor.ts:240-289` (voce «Nota» :285); `src/08-viste.ts:415-438,446,454` |  |
| U-060 | media | S | Promemoria creato da Oggi › ＋ senza scadenza, assente in Oggi | `src/05-editor.ts:288`; `src/08-viste.ts:122-126,387-389`; `src/07-rapido.ts:134` |  |
| U-063 | media | S | L'aggiunta rapida unisce due richieste in un solo promemoria | `src/07-rapido.ts:134`; `src/07-assistente.ts:170-175` |  |
| U-089 | media | M | Carte spazzatura: modelli che diventano carte, proposte locali sgrammaticate, «a::b» ignorato | `src/07-locale.ts:97-110`; `src/07-appunti.ts:27,451,539-546` |  |
| U-092 | media | M | Ripasso degli appunti senza tetto giornaliero, doppio con le carte | `src/07-appunti.ts:34-49,109-123`; `src/07-coda.ts:52-58,125` |  |
| U-143 | bassa | S | Campo rapido: ✨ a vuoto non fa nulla, segnaposto tagliato, assente in Giorno e Settimana | `src/07-rapido.ts:133-147`; `src/08-viste.ts:226` |  |
| U-158 | bassa | S | «Seleziona» degli Appunti fa un quiz cumulativo con modelli propri | `src/07-appunti.ts:376`; `src/su-richiesta/07-ripassocarte.ts:111-133` |  |
| U-161 | bassa | S | «Promemoria» indica due cose; promemoria ed evento uguali non si collegano | `src/05-editor.ts:126,215` |  |
| U-163 | bassa | S | Dalla carta non si arriva all'appunto d'origine | `avviaCarte`; mazzi `mz-ap-*` |  |
| U-199 | bassa | S | Sessione: il «Richiamo finale» scritto si salva ma non si rilegge da nessuna parte | `src/su-richiesta/07-sessionestudioui.ts:195-219` |  |

### R12 — Regola ⭐ di sistema (18 aperti, 51.5 h)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-068 | media | L | Regola ⭐ violata in Altro: Aspetto 33 input, Studio e AI 17, Calendario 15 | `src/08-viste.ts:529-531,658-734`; `src/su-richiesta/07-setpilota.ts:15-18` |  |
| U-069 | media | M | Regola ⭐ violata negli Appunti: barra penna 20 pulsanti fino a x=896, barra testo 7 | `src/07-mano.ts:633-687`; `src/07-appunti.ts:230-243` |  |
| U-071 | media | S | Aiuti e «?» irraggiungibili fuori da Oggi e Studio | `src/09-main.ts:145,160`; `src/su-richiesta/07-aiuti.ts:16-20` |  |
| U-096 | media | S | «＋» della testata: in Biblioteca e Altro apre Evento; in Studio doppione di «Crea» | `src/09-main.ts:136,147,149`; `public/style.css:330-336`; `src/07-studio.ts:535` |  |
| U-105 | media | S | Aspetto: due interruttori «in prova» con archivi diversi; 8 controlli visibili | `src/08-viste.ts:576-577,634-635` |  |
| U-114 | media | S | Il campione blu #2f6bea non cambia colore (migrazione voluta); nessun campione attivo | `src/08-viste.ts:584,622` (non toccare `src/09-main.ts:38`) |  |
| U-115 | media | S | Interruttori «Promemoria» e «Note» in «Sezioni nella barra» senza effetto | `src/08-viste.ts:617-618,624`; `src/09-main.ts:120-123` |  |
| U-188 | media | S | Wizard del piano: le domande del questionario escono dal foglio (menu a x = 396–634 a 360 px) e «Avanzate» mostra 15 impostazioni senza aiuto | `public/style.css:295`; `src/07-pianiai.ts:211-218`; `src/su-richiesta/07-aiuti.ts` |  |
| K-21 | bassa | M | Piloti «solo UI» agganciati a testi e classi del DOM; quello del quiz apre le fonti da solo | `src/su-richiesta/07-cartepilota.ts:30-36`; `src/su-richiesta/07-quizpilota.ts:52-55` |  |
| U-064 | bassa | S | «Chiudi la giornata» spenta di base (scelta v0.60) ma citata nella notifica serale | `src/03-modello.ts:126`; `src/06-notifiche.ts:78`; `src/08-viste.ts:622` |  |
| U-080 | bassa | M | «⋯ Strumenti» del quiz apre 10 chip in linea; «Contrassegnate» doppione di «Rivedi dubbi» | `src/su-richiesta/07-quizsessione.ts:62-72,159-180,310-311,351-352` |  |
| U-090 | bassa | S | Editor appunti: «Lezione audio» in 3 posti, ✨ con due significati | `src/07-appunti.ts:234,235,255,312,314` |  |
| U-097 | bassa | S | «Nascondi» e «Pausa del piano» fanno la stessa cosa | `src/07-generatore.ts:296`; `src/07-pianiai.ts:279` |  |
| U-144 | bassa | M | Senza pilota il tasto Indietro chiude l'app | `src/08-viste.ts:35-40` |  |
| U-149 | bassa | S | Editor evento con 16 controlli in colonna a 360 | `src/05-editor.ts:122-130` |  |
| U-169 | bassa | S | «Soglia da rifare» duplicata; 0 non accettato per soglia e pausa | `src/08-viste.ts:739-743`; `src/07-extra.ts:31-33` |  |
| U-173 | bassa | S | Preset e categorie con nomi doppi; preset eliminato ancora «attivo» | `src/08-viste.ts:469-474,640-655` |  |
| U-200 | bassa | S | Foglio «Studia ora»: 8 impostazioni visibili con materia e passo scelti | `src/su-richiesta/07-sessionestudioui.ts:236-296` |  |

### R13 — Fondamenta grafiche (23 aperti, 76.5 h)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-024 | media | M | Contrasto sotto AA: voti flashcard, chip di studio, titoli materia, badge scuro | `public/style.css:154,366,480-482,496`; `src/07-studio.ts:574` |  |
| U-025 | media | S | A 360 px i pulsanti in `.bottoni` si schiacciano e tagliano il testo («Cr/pia», Appunti) | `public/style.css:176`; `src/07-appunti.ts:374-378`; `src/07-studio.ts:416-423`; `src/07-generatore.ts:294-299` |  |
| U-098 | media | S | Troppi primari pieni; due «Inizia» con lo stesso nome e azioni diverse | `src/07-studiaora.ts:37`; `src/07-coda.ts:126` |  |
| U-101 | media | M | Stato vuoto: componente pronto mai usato, 4 implementazioni, pulsante pieno disattivato | `public/style.css:1154-1159`; `src/08-viste.ts:84` |  |
| U-102 | media | S | Bersagli piccoli: chip della fascia 38×15, spunte 26, caselle 20 | `public/style.css:191,196,206,228`; `src/07-studio.ts:650` |  |
| U-103 | media | L | Layout largo: iPad verticale e PC in una colonna da telefono | `public/style.css:142,330-340` |  |
| U-104 | media | M | Quiz a 360: testata spezzata, una sola risposta visibile, «Avanti» fuori schermo, avviso vecchio che resta | `src/07-quizapp.ts:407-426`; `src/su-richiesta/07-risultatoquiz.ts:9-10` |  |
| U-106 | media | S | Campi e interruttori senza nome accessibile (orari dell'evento, chiavi, colori della penna) | `src/04-componenti.ts:116-119`; `src/05-editor.ts:57-58`; `src/07-ia.ts:646,698`; `src/07-mano.ts:647` |  |
| U-107 | media | S | Stato selezionato o premuto non esposto (tab del calendario, chip della certezza) | `src/08-viste.ts:222-223,410`; `src/07-quizapp.ts:415-416` |  |
| U-109 | media | S | Indicatore di fuoco a 2,89:1 nel tema scuro | `public/style.css:126,181,307,986,988` |  |
| U-111 | media | S | Campi di testo e select senza bordo visibile (1,14:1) | `public/style.css:179` |  |
| U-195 | media | S | Calcolatrice del quiz a 360 px: la riga del tasto «=» è fuori schermo e il pannello copre la domanda | `src/su-richiesta/07-quizsessione.ts:132-150`; `src/su-richiesta/07-calcolatrice.ts:77-90` |  |
| K-14 | bassa | S | Nessuno stile di stampa | `public/style.css` (0 `@media print`) |  |
| U-099 | bassa | L | Design system: `--ok` ridefinito nel quiz, `--ok-bg` mai usato, 156 hex, 145 `style:{}` | `public/style.css:36,55,281,631-632` |  |
| U-100 | bassa | M | Pulsanti: 58 aspetti, `.btn` in più regole che si sovrascrivono | `public/style.css:173,577-578,716,759,795` |  |
| U-148 | bassa | S | Griglia: etichetta dell'ora barrata, eventi oltre 24 h senza orari | `public/style.css:247`; `src/08-viste.ts:323-328` |  |
| U-152 | bassa | S | Striscia S/P/R della sessione: primo chip tagliato, testo tecnico | foglio «Sessione in corso» |  |
| U-162 | bassa | S | Piccole incoerenze dell'editor appunti | `src/07-appunti.ts` |  |
| U-172 | bassa | S | Testi tagliati con ellissi a 320–360 px | `public/style.css` (`.voce-titolo`); `src/08-viste.ts` (Altro) |  |
| U-175 | bassa | M | Testo a 10 px e «Dimensione testo» al massimo 1,25 | `public/style.css:30,353`; `src/08-viste.ts:598` |  |
| U-176 | bassa | S | Allineamenti a 1280 e icona «Altro» | `public/style.css` |  |
| U-178 | bassa | M | Biblioteca: stella dei preferiti vuota, caselle sempre visibili | `src/su-richiesta/07-bibliotecapagina.ts:81`; `src/04-simboli.ts` |  |
| U-179 | bassa | S | Calendario: il piano ha lo stesso colore della categoria «Uni» | `src/08-viste.ts:327,353` |  |

### R20 — Moduli e chunk in ordine (8 aperti, 36.5 h)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-118 | bassa | M | Il quiz semplice carica ~121 KB gzip di strumenti avanzati; tipi centrali nel chunk del Centro | `src/su-richiesta/07-cervelloquiz.ts:319`; `src/07-sezionispiegazione.ts:43-45`; `build.mjs:69-75`; `src/su-richiesta/07-centro.ts:33-40` |  |
| U-119 | bassa | M | Chunk a 57–203 B dal tetto, `app.js` a 4,5 KB; caricamenti a cascata | `test/prestazioni.py:49,51`; `build.mjs:24-60` |  |
| U-133 | bassa | M | Codice mai eseguito ancora compilato: conservati, piano classico, revisione pagine, `comprimiImmagine`, ~~`allocaGiornata`/`picchiCircadiani` del Pianificatore~~ (v0.82.0: `allocaGiornata` tolta, `picchiCircadiani` usata dal piano da v0.81.0), 6 funzioni in neuro, codaquizrunner, diagnosiquiz, masterprompt | `src/su-richiesta/07-conservati.ts`; `07-pianoclassico.ts`; `07-revisionepagine.ts`; `src/07-mediastore.ts:28-40`; `src/07-mano.ts:741-765`; `src/07-pianificatore.ts:1-3,21-22,551-560,568-584,765`; `src/07-neuro.ts:142`; `src/su-richiesta/07-codaquizrunner.ts:113`; `src/su-richiesta/07-diagnosiquiz.ts:175,256,297`; `src/su-richiesta/07-masterprompt.ts:78` |  |
| U-134 | bassa | M | Utility ricopiate: hash ×8, `norm` ×9, `esc` ×3 | `src/01-util.ts:98,149` |  |
| U-135 | bassa | S | Registrare un chunk richiede 5–6 modifiche a mano | `build.mjs:27-69,133`; `public/sw.js:4` |  |
| U-136 | bassa | L | File e funzioni con troppe responsabilità (`CentroUI.apri` 668 righe) | `src/su-richiesta/07-centroui.ts:235`; `src/07-studio.ts` |  |
| U-137 | bassa | S | Documentazione di architettura ferma a prima dei chunk | `docs/MANUTENZIONE.md:22-55,63` |  |
| U-140 | bassa | S | «Preparazione»: 238 avvisi e 4 errori 404 a ogni apertura | `src/su-richiesta/07-preparazione.ts`; `src/07-quizapp.ts:121-125` |  |

### R18 — Testi da un'unica fonte (2 aperti, 3.0 h)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| U-072 | bassa | S | Testi che rimandano a interfacce sparite; «[object Object] carte» | `src/07-locale.ts:133-134`; `src/07-ia.ts:565,611,616,630`; `src/08-lungo.ts:68-71,98`; `src/su-richiesta/07-aiuti.ts:32`; `src/07-importadrive.ts:567`; `src/su-richiesta/07-preparazione.ts:16` |  |
| U-177 | bassa | S | Plurali sbagliati («1 sezioni», «1 carte») | `src/07-coda.ts:54`; `src/07-appunti.ts:361`; `src/08-viste.ts:272` |  |

### singolo — Interventi singoli (21 aperti, 45.5 h; U-212 chiuso sul ramo il 08/12, U-210 il 09/12)

| ID | Gravità | Effort | Problema | file:riga | Nota |
|---|---|---|---|---|---|
| K-02 | alta | M | Lezione audio solo in memoria: si perde se la trascrizione fallisce o l'app si chiude | `src/su-richiesta/07-audio.ts:121,144,147-158,164` || ✅ 09/12 notte sul ramo: la registrazione va in IndexedDB (`imc-audio`, blocchi da 10 s) mentre registri e resta finché non la aggiungi all'appunto o la butti (con conferma). All'avvio un avviso la segnala, «🎙 Lezione audio» la ripropone, una trascrizione fallita mostra «↻ Riprova» e «l'audio resta salvato»; il cambio di account la svuota. E2E `k02_audio` (microfono finto di Chromium, 10 controlli) |
| K-06 | media | S | Tabelle: reimportare lo stesso CSV o Google Sheet raddoppia le righe | `src/07-tabelle.ts:52-72,110,180,199` |  |
| K-10 | media | S | Liste troncate: Errori oltre 60 e carte oltre 200 irraggiungibili | `src/07-domande.ts:71,94`; `src/07-carte.ts:446-450` |  |
| K-11 | media | S | Primo avvio da ospite: la configurazione finisce nel Centro di creazione, Oggi indica un altro percorso | `src/07-dominio.ts:369`; `src/08-viste.ts:181-182` |  |
| U-079 | media | S | «Riduci il tempo» mette in pausa la sessione; Annulla non riprende | `src/su-richiesta/07-sessionestudioui.ts:170` |  |
| U-088 | media | M | Annulla/Ripeti non funzionano nel testo dopo i pulsanti della barra | `src/07-appunti.ts:226,229` (assegnazioni dirette a 208, 234, 245, 259, 296, 304) |  |
| U-193 | media | S | Sessione di studio: la seconda pausa non parte (tutte le pause hanno la stessa chiave) | `src/su-richiesta/07-sessionestudio.ts:4`; `src/su-richiesta/07-sessionestudioui.ts:126-127` |  |
| U-196 | media | S | Calcolatrice: «±» su un risultato esponenziale dà un numero sbagliato senza errore; «%» diverso dalle calcolatrici comuni | `src/su-richiesta/07-calcolatrice.ts:20,57-60` |  |
| K-13 | bassa | S | «Esporta (Anki/Quizlet)»: carte a completamento in un formato che Anki non riconosce | `src/su-richiesta/07-preparazione.ts:278-281` |  |
| K-15 | bassa | S | Opzioni di vibrazione e «Schermo intero» che su iPhone/iPad non fanno nulla | `src/su-richiesta/07-quizsessione.ts:308,326`; `src/07-extra.ts:110`; `src/08-viste.ts:761`; `src/su-richiesta/07-lettore.ts:90` |  |
| K-19 | bassa | M | Ricerca dei pacchetti in tutto il Drive: automatica, in serie, senza conferma | `src/06-trova.ts:80-93`; `src/07-studio.ts:151-176,559-561` |  |
| U-081 | bassa | S | La carta comparativa mette la risposta giusta sul fronte (scelta dichiarata) | `src/su-richiesta/07-finequiz.ts:9,48` |  |
| U-139 | bassa | S | L'avviso del timer dice sempre «25 minuti» | `src/07-extra.ts:77` |  |
| U-145 | bassa | S | Agenda senza intervallo né «vai a data»; doppione «Torna a oggi» | `src/08-viste.ts:202,209,218-220` |  |
| U-156 | bassa | S | Indice non filtrato quando l'argomento non c'è, senza dirlo | `src/su-richiesta/07-quizpiano.ts:110-115` |  |
| U-159 | bassa | S | Calcolo in linea solo su righe intere; «Calcolo» del menu è solo un avviso | `src/07-calcolo.ts:74-79`; `src/07-appunti.ts:242` |  |
| U-160 | bassa | M | Appunti lunghi: area fissa, scroll annidato, nessun indice | `src/07-appunti.ts:201` |  |
| U-190 | bassa | S | Verifica dalla lettura: «Riprendi generazione locale» sempre visibile con esito falso; minuti 0 e domande −3 accettati | `src/su-richiesta/07-studioverificaui.ts:25-26,44-45,88,153` |  |
| U-191 | bassa | S | Centro passo 7: corso e piano chiamati «da Drive» per quiz scritti nel Centro; la stella propone un piano già finito | `src/07-importadrive.ts` (`proponi`, `pannelloScelta`); `src/su-richiesta/07-centroui.ts:849` |  |
| U-197 | bassa | S | Appunti a mano: spostare o copiare con il lazo (e la gomma parziale) toglie il riempimento delle forme | `src/07-mano.ts:422,440,613-614` |  |
| U-198 | bassa | S | Appunti a mano: «Elimina pagina» lascia i tratti che attraversano il bordo | `src/07-mano.ts:395-401` |  |
| U-201 | bassa | S | Sessione: «Riduci» accumula gli esclusi senza limite, il pannello «Modifica» si richiude, titoli ambigui | `src/su-richiesta/07-sessionestudio.ts` (`riduci`); `src/su-richiesta/07-sessionestudioui.ts:163-194` |  |
| U-203 | bassa | S | Senza Web Locks (contesto non sicuro, iOS < 15.4) nessun quiz si apre, con l'errore falso «già aperto in un'altra finestra» | `src/su-richiesta/07-quizsessione.ts:21`; `src/07-quizapp.ts:253` |  |
| U-212 | alta | S | Crea quiz con fonti in inglese: 0 pronte su 12 in due giri. Il 72-82% degli scarti è «citazione»: Groq traduce le citazioni in italiano (27 su 37), Gemini e Cohere spesso non le danno (25 domande su 35). Il prompt chiede «parola per parola» ma non «nella lingua della fonte, senza tradurre» | `src/su-richiesta/07-cervelloquiz.ts:45` (regola `cit`), `:21` (feedback) | ✅ 08/12 sul ramo (6ed3ad8, 6e44a56, 3b37af8): prompt «nella lingua della fonte, senza tradurre»; `Locale.trattoFonte` ripara la citazione con la formula persa da pdf.js. AI vera seme 1 (`ai_vera.py`): da 0 a 12 e 11 pronte su 12 (u212b, u212c), scarti per citazione 8% e 25% (`docs/simulazioni/2026-12-08-collaudo-corpus.md`) |
| U-210 | media | S | Chiave AI rifiutata (xkiro: 401 «Invalid or disabled API key») mostrata come «Modelli AI sovraccarichi: riprendo da solo alle…» e ritentata ogni minuto senza fine (20 errori in 10 minuti): `solo401` non scatta, l'errore passa per transitorio | `src/07-ia.ts:639-640,678-684`; `src/su-richiesta/07-cervelloquiz.ts:93,438` | ✅ 09/12 notte sul ramo. Causa (provata con curl sull'endpoint vero): xkiro non ha CORS (preflight 404, 401 senza `Access-Control-Allow-Origin`), quindi il browser vede solo «errore di rete», trattato come transitorio: `NO` non scattava mai e la coda rimandava ogni minuto. Fix: errori di rete di fila per fornitore (`RETE`), dal 2° è un blocco (pausa 5 min, poi 6 h; azzerato da una risposta, da `azzera`, dall'evento `online`); errore non transitorio con `bloccoRete` e cosa fare; la coda quiz mette il lavoro in pausa col motivo vero e il foglio non dice più «Limite del provider». `test/u210_cors.py` 11 controlli (rosso su ba144db: 6 FAIL) |
| U-211 | bassa | S | ~~Crea quiz: campi avanzati senza tetto~~ Falso allarme dello stress test: il modulo limita già multiple + completamenti a 200 (anche schede × quantità) e QuizPiano a 60. Solo l'API interna `CreaQuiz.avvia` accetta di più (1.000 in 9,8 s), ma nessun percorso dell'app la chiama oltre 200 | `src/07-creaquiz.ts:399,405`; `src/su-richiesta/07-quizpiano.ts:163,165`; `src/07-creaquiz.ts:438` | 08/12: l'utente sceglie il tetto di 200 anche sui campi avanzati, già vero. Aperta la scelta: guardia anche in `avvia` (contratto P0.67: 1-200) |

