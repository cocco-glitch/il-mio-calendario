# Fusione dei due artefatti (14/12/2026)

Richiesta dell'utente: confronto veloce tra l'artefatto «Il mio calendario» (slug `39bdc108-…`, lavorato a parte) e il ramo `claude/new-session-gh5h1z`, poi fusione «il meglio di entrambe» in un solo artefatto, poi lavoro dentro quell'artefatto sui commit ancora da portare su main.

## 1. Confronto (dati misurati)

| | Altro artefatto | Ramo (10479b4) |
|---|---|---|
| Base | build del 14/12 12:45 UTC, v0.90.0, costruita su `522cbdc` (13/12 20:16): 46 file su 66 identici alla build di `522cbdc` | 66 commit dopo `522cbdc` (56 file `src`, +2355/−471) |
| Sorgente | solo JS compilato: nessun TS, nessun test | TS + suite + CI |
| Diff rispetto alla base | +1.078/−57 righe in `app.js` (~77 KB di testo), +57 `strumenti-quiz.js`, +57 `motore-studio.js`, +36/−76 `ocr-pdf.js`, +13 `sessione-studio.js`, +8 `quiz-piano.js`, +6 `quiz-cervello.js`, 1–5 righe in 8 file | Mappe blocchi 1–4, mascotte, redesign con effetti, Piano, blocco 0 (build con tsc fissato) |
| Merge a tre vie del JS | conflitti: `app.js` 4, `style.css` 1, `aiuti.js` 1, `set-pilota.js` 1; gli altri 10 file si fondono puliti | — |
| Peso `app.js` gzip | 326.245 B (318,6 KB): **oltre il tetto di 300 KB** di `test/prestazioni.py:72` | 303.871 B (296,7 KB), margine 3,3 KB |

Conseguenza del peso: il codice dell'altro artefatto non può entrare in `app.js` così com'è. Va in chunk caricati al primo uso (`artefatto.js` solo dentro claude.ai, `rituali.js`, il resto nei chunk di studio già esistenti).

## 2. Cosa ha l'altro artefatto

**A. Infrastruttura per claude.ai** (si sovrappone ai blocchi 1–7 del piano in `2026-12-14-pwa-artefatto-claude.md`)

| # | Funzione | Valutazione |
|---|---|---|
| A1 | Guardia anti-cornice spenta (`if (false)`) | Giusta, ma va fatta solo nella build `--artefatto` (intervento 21): nella PWA la guardia resta |
| A2 | Download tramite `claude.use('downloads')` | Da prendere |
| A3 | **Nuvola**: specchio dei record in `db.doc('rec/'+id)`, unione per `updatedAt`, ≤240.000 caratteri, nuovo tentativo dopo 4 s su `rate_limited` | Idea giusta, posto sbagliato: `rec/` è una collezione condivisa. D2 = a chiede `data/users/<id>` privata. Da correggere e migrare i record già scritti |
| A4 | **ConnDrive**: Drive in sola lettura con il connettore (`mcp` → `search_files`, `download_file_content`, `get_file_metadata`) al posto di GIS, che nell'artefatto è bloccato | Da prendere |
| A5 | Trasporto Claude dentro `IA` (`inviaClaude`): sistema nel primo turno, turni uniti, immagini, 1 nuovo tentativo su JSON non valido, `rate_limited` +20 s, `usage_limit` +30 min, livello per funzione, 5 modelli, 8 menu per funzione, sforzo, paralleli 1–4, revisore diverso | Da prendere come base del blocco 1. Due correzioni: (1) un solo provider, `AiClaude` (`src/su-richiesta/07-aiclaude.ts`), non un secondo canale dentro `IA`; (2) 8 menu + sforzo + paralleli = 10 impostazioni (> 7, regola ⭐ tendina) → Automatica di default con i predefiniti del profilo Pro (quick per i rapidi, default per generare, complex solo a mano), Manuale in una tendina |
| A6 | `avanzaN`: k lavoratori in parallelo sulla coda quiz | Da prendere; manca il voto a maggioranza sulle domande in dubbio con ≥3 agenti (D3 = a): da aggiungere |
| A7 | OCR con Claude che legge le immagini delle pagine | Solo come alternativa facoltativa. Principale resta Tesseract locale: 0 token, provato nell'artefatto (1,35 s) |
| A8 | pdf.js da cdnjs | No: quello locale funziona nell'artefatto (86 ms) |
| A9 | Font da Google Fonts | No: i woff2 locali funzionano; la CDN è una dipendenza in più |
| A10 | `index.html` senza CSP e senza PWA; `claude:search` con un nome di persona | CSP e PWA restano nella PWA; nella build `--artefatto` si tolgono solo i link PWA; il nome esce da `claude:search` (regola della guida) |
| A11 | **CalendarioIphone**: `.ics` dei blocchi del piano (avviso 5 min, solo le novità, «PAUSA STUDIO», guida al blocco dei social) | Da prendere, dentro `esportaIcs` (`src/07-ics.ts:9`), non come secondo esportatore |
| A12 | Messaggio audio e Spiegazioni con `IA.claude` | Viene da sé con A5 |

**B. Funzioni di studio** (valgono anche nella PWA)

| # | Funzione | Valutazione |
|---|---|---|
| B13 | **CategoriaQuiz**: P prioritaria/essenziale contro R raffinamento; campo `cat` nello schema; filtro in Crea quiz, coda, piano, avvio; stima da `lv` se manca | Da prendere. Universalità: la stima usa i nomi dei livelli dell'app (`analit|valut|problem|trabocc|sintes`), non parole di una fonte → ammessa |
| B14 | **Rituali**: check-in del mattino, richiamo serale, serie con 2 giorni salvati al mese, voto di concentrazione → durata e fascia consigliate | Da prendere, con due fusioni (vedi tabella) |
| B15 | **PagineMemoria**: «A memoria» delle pagine con FSRS | Da prendere |
| B16 | Ripassi: carte per sotto-passo con %, rischio dei quiz da FSRS, alternanza, tetto | Da prendere |
| B17 | Studia ora: alternanza; pausa tranquilla 5' (≥25'), attiva 10' (≥90') | Da prendere, sulle pause che esistono già |
| B18 | Carte: modo «Auto» | Da prendere |
| B19 | Quiz: «In una frase: perché è giusta?» sul ~20% delle giuste | Da prendere |
| B20 | Richiamo finale → carta | Da fondere con U-199 (oggi diventa un appunto) |
| B21 | Festa a fine passo | Da prendere con `coriandoli()` esistente |
| B22 | Tutorial e CSS | Da riscrivere nel sistema attuale |

## 3. Tabella di allineamento (regola ⭐): strumenti vecchi contro il nuovo

Assi: D = collegamento ai dati, F = flusso, I = interfaccia.

| Strumento esistente | D | F | I | Intervento proposto |
|---|---|---|---|---|
| Gateway IA `src/07-ia.ts:34` + `AiClaude` `src/su-richiesta/07-aiclaude.ts` | 🟡 | ❌ | 🟡 | 1. Il trasporto di A5 entra in `AiClaude`; `IA` resta l'unico ingresso; il pannello va in tendina (Automatica/Manuale) |
| Sincronizzazione Drive `src/06-drive.ts:82` | ❌ | ❌ | 🟡 | 2. Nell'artefatto: Nuvola privata in `data/users/<id>` + ConnDrive per leggere; nella PWA nulla cambia |
| Coda quiz `CodaQuizRunner.avanza` (`src/su-richiesta/07-cervelloquiz.ts:683`) | ✅ | 🟡 | ✅ | 3. `avanzaN` con k da 1 a 4 + voto a maggioranza da 3 agenti |
| Crea quiz `src/su-richiesta/07-crea.ts`, quiz-piano, avvio del tentativo | 🟡 | 🟡 | 🟡 | 4. Categoria P/R: un solo selettore condiviso, usato nei 4 punti |
| Chiusura della giornata `src/07-chiusura.ts:56` («10–15 min di richiamo a memoria») | ❌ | ❌ | 🟡 | 5. Il richiamo serale dei Rituali diventa questa riga della chiusura: niente secondo richiamo |
| Profilo del piano (sonno, `src/su-richiesta/07-adattapiano.ts:93`) | ❌ | 🟡 | ✅ | 6. Il check-in del mattino scrive il sonno nello stesso profilo che legge il piano |
| Widget di Oggi `src/08-viste.ts:126` | 🟡 | ✅ | 🟡 | 7. Widget «rituali» nella lista esistente |
| Ripassi `src/07-memoria.ts:21` | 🟡 | 🟡 | 🟡 | 8. Adattatore `pagine` + gruppi per sotto-passo + alternanza + tetto |
| «Ricostruisci a memoria» degli appunti `src/07-appunti.ts:519` | 🟡 | ✅ | 🟡 | 9. «A memoria» delle pagine usa la stessa memoria FSRS e la stessa voce, non un'altra schermata |
| Pause `src/07-extra.ts:92` (`avviaPausa`) e pausa fatica `src/07-quizapp.ts:654` | ✅ | 🟡 | ✅ | 10. Le pause di Studia ora chiamano `avviaPausa` |
| Carte `src/07-carte.ts:25` (`gira`/`scelta`/`scrivi`) | ✅ | 🟡 | 🟡 | 11. Modo `auto` nel segmentato: da verificare a 360 px con 4 voci |
| Richiamo finale `src/07-appunti.ts:59` (U-199, appunto) | 🟡 | ❌ | ✅ | 12. La domanda d'esame scritta diventa carta; il resto resta appunto |
| Esportazione `.ics` `src/07-ics.ts:9` | 🟡 | ❌ | 🟡 | 13. CalendarioIphone come opzione «solo blocchi del piano, con avvisi» di `esportaIcs` |
| Coriandoli `src/04-componenti.ts:240` | ✅ | ✅ | ✅ | 14. La festa di fine passo chiama `coriandoli()` |
| Menu lungo di Studia `src/07-studiaora.ts:46` | ✅ | 🟡 | ✅ | 15. Voce «Richiamo serale» → porta alla chiusura (max 6 voci) |
| OCR `ocr-pdf.js` (Tesseract) | ✅ | ✅ | ✅ | 16. Claude vision solo come alternativa se Tesseract non trova testo |

## 4. Quale artefatto diventa quello fuso

Consigliato: **nuova versione dell'artefatto `39bdc108-…`**. Motivi: tiene l'URL che l'utente usa e i dati che Nuvola ha già scritto in `rec/` (da migrare nello spazio privato); le versioni precedenti restano nella cronologia, quindi è reversibile. L'artefatto di prova `c93d8ce0-…` resta per gli esperimenti.

## 5. Piano a blocchi e stima

Base della stima: blocco 0 ≈ 5 $ e ≈ 2 h; il tasso tarato nello scouting è 10–12 $ per blocco di porting con test.

| Blocco | Contenuto | Tempo agente | Costo |
|---|---|---|---|
| F1 | Build `--artefatto` (guardia, link PWA, `claude:search`, download, tipi serviti), chunk `artefatto.js`, pubblicazione su `39bdc108` | 1,5–2 h | 8–10 $ |
| F2 | Trasporto Claude in `AiClaude` + tendina Automatica/Manuale + `avanzaN` con voto (interventi 1, 3) | 2–3 h | 10–14 $ |
| F3 | Nuvola privata + migrazione `rec/` + ConnDrive (2) | 2 h | 10–12 $ |
| F4 | Categoria P/R + perché-è-giusta + carte Auto + richiamo finale → carta (4, 11, 12) | 2 h | 10–12 $ |
| F5 | Rituali, PagineMemoria, Ripassi, pause, festa, `.ics` (5–10, 13–15) | 3 h | 12–15 $ |
| Totale | | **10,5–12 h** | **50–63 $** |

Ogni blocco: test che fissa il comportamento, suite, `prestazioni.py` (tetto 300 KB), CI sul ramo, emulatore, ripubblicazione. Merge su main solo con l'ok esplicito dell'utente.

## 6. Conferme dell'utente e avanzamento

14/12, ~22:00 UTC: l'utente conferma tutti i 16 interventi e la destinazione `39bdc108`.

**F1 fatto** (build per claude.ai):
- `build-artefatto.mjs`: da `dist/` a `dist-artefatto/` (318 file, 2 chiamate di pubblicazione). Tolti `sw.js`, `manifest.webmanifest`, `.nojekyll`, `anteprima.html` e le lingue Tesseract `.gz` (tornano con l'intervento 22); `LICENSE` → `LICENSE.txt`; `claude:search` senza nomi subito dopo `<title>`; segnaposto `'__ARTEFATTO__'` → `'si'` in `app.js`.
- `src/00-cornice.ts`: `IN_ARTEFATTO` e `claudeRuntime()`; la guardia anti-cornice resta accesa nella PWA (`test/r6_contenuti.py` verde).
- Chunk `artefatto.js` (`src/su-richiesta/07-artefatto.ts`, tetto 8 KB): i download `<a download>` con `blob:`/`data:` passano da `claude.use('downloads')`.
- Test `test/artefatto_build.mjs` (10/10) in `test/tutti.sh`.
- Visore simulato: l'app parte (barra presente, niente guardia, niente service worker), `artefatto.js` caricato, un download apre la finestra del visore «Let this artifact download a file? prova.txt 4 B». Unico errore in console: lo script di Google Identity bloccato dalla CSP del visore, atteso (lo sostituisce ConnDrive in F3).

**Quando si pubblica su `39bdc108`:** solo alla parità con l'artefatto attuale (fine F2 + F3 almeno: trasporto Claude e Nuvola, che legge i record già scritti in `rec/`). Pubblicare F1 lì adesso toglierebbe all'utente l'AI di Claude (la build F1 usa ancora Groq/Gemini, bloccati nel visore), le categorie dei quiz e i rituali; e se la memoria del browser non passa da una versione all'altra dell'artefatto (non misurato), l'app ripartirebbe vuota finché Nuvola non rilegge `rec/`. Intanto F1 va sull'artefatto di prova `c93d8ce0`.

**F2 fatto** (motore `sample`, tendina, lavori in parallelo):
- `5415efb` (parte 1): dentro claude.ai `IA.invia` passa da `Artefatto.invia` (chunk `artefatto.js`, non `ai-claude.js`: lì restavano 0,66 KB sul tetto di 5 KB, e `sample` esiste solo nel visore). Istruzioni nel primo turno, turni uniti, immagini, tetto di 250.000 byte, 1 nuovo tentativo su `upstream_error` e su JSON illeggibile, `rate_limited` 20 s, `usage_limit` 30 min, «Rigenera» senza cache. Riquadro «Motore AI: Claude» con Automatica/Manuale (5 scelte in Manuale) e voce di tutorial `motoreclaude`. `Dominio.senzaAI()` ora conta anche la chiave Claude (prima diceva «100% senza AI» con la sola chiave Claude: difetto anche della PWA).
- parte 2: Automatica = **1 lavoro alla volta** (profilo Pro dello scouting: «Subagenti: predefinito 1 con Pro»; nell'altro artefatto erano 2), fino a 4 in Manuale. `CodaQuizRunner.avanzaN`: fino a `IA.paralleli` passi insieme, ognuno su un lavoro diverso; lease rilasciato dall'ultimo passo. Usato dal foglio della coda e dalla ripresa in sottofondo.
- Difetto trovato dal test e corretto: il cervello teneva `chiamata` e `maxOut` in due variabili del modulo, rimesse a posto alla fine di ogni lotto; con due lotti insieme il primo che finiva le toglieva al secondo. Ora sono per lotto (`WeakMap` sulle misure del lotto).
- Controlli statici v0.64.3/v0.64.4 e `contratto.mjs` («runner sequenziale, niente Promise.all»): stretti sulla nuova regola, non tolti. Restano vietati `fetch`, `Promise.race` e `Promise.any` in tutto il runner e `Promise.all` fuori da `avanzaN`; in più `avanzaN` deve essere limitato da `IA.paralleli` e dai lavori dovuti. 3 mutazioni su 3 scoperte.
- Test: `test/artefatto_motore.mjs` 13/13 (5 mutazioni su 5), `test/coda_parallela.py` (A–E; mutazione del contatore del lease scoperta). Regressione: `coda_priorita`, `coda_riprova`, `coda_non_si_ferma`, `coda_studio`, `finestra_revisori`, `ondata0_quiz`, `misura_quiz` verdi.
- **Resta per F2:** il voto a maggioranza sulle domande in dubbio con 3 o più lavori (D3 = a). Va nel cervello, dove la domanda diventa sospesa: blocco a parte (F2b).

**F2b fatto** (voto a maggioranza, D3 = a):
- `votoGiudici` in `src/su-richiesta/07-cervelloquiz.ts`, dopo la revisione di ogni lotto. Si attiva solo con 3 o più lavori in parallelo, cioè in Manuale nell'artefatto; nella PWA e in Automatica le chiamate restano quelle di sempre.
- Va al voto solo una domanda sospesa per un **dubbio di risposta**: il revisore cieco ha scelto un'altra opzione o ha completato diversamente, ci sono più risposte difendibili, oppure c'è un rilievo di contenuto. Le domande sospese per forma, italiano o esito incompleto non si votano.
- Ci sono 3 giudici indipendenti. Ognuno è un `revisiona` completo, con revisore cieco e revisore delle correzioni, sulle sole domande in dubbio del lotto. Usano il livello **complex** (profilo Pro: «complex per la seconda prova di una domanda sospesa») e lavorano senza cache, altrimenti 3 chiamate uguali darebbero la stessa risposta.
- Un voto conta a favore solo se il giudice non ha rilievi e non ha ritoccato la domanda. I giudici lavorano su copie, e la domanda non cambia senza revisione. Con 2 voti su 3 la domanda torna pronta. Altrimenti resta sospesa e il motivo riporta anche il voto tentato, per esempio «· voto di 3 giudici: 1 su 3 a favore» (⭐ scarto minimo). Un giudice caduto conta come voto contrario e il lotto prosegue.
- Costo: al massimo 3 × (1 o 2) chiamate complex per lotto, solo quando il lotto ha domande in dubbio.
- `Opz.livello` in `IA` e in `Artefatto.livelloDi`: se chi chiama indica un livello valido, prevale sulle scelte del riquadro.
- Test: `test/voto_giudici.py` (casi A–E; biologia in italiano e fisica in inglese; i giudici riconoscono la domanda dal testo, non dalla posizione), 16/16 controlli. Mutazioni scoperte 6 su 6: soglia a 1 voto, 2 giudici, senza complex, con cache, voto anche con 1 lavoro, voto anche sulle sospese non in dubbio. In `artefatto_motore.mjs` c'è un caso nuovo sul livello imposto, ora 14/14. Regressione verde: `coda_*`, `finestra_revisori`, `misura_quiz`, `riparazione_quiz`, `quiz_precisione`, `distrattori_quota`, `quiz_forme`, `ondata0_quiz`. Tetto di `quiz-cervello.js`: 28,6 KB su 29.

**F3 fatto** (Nuvola privata e Drive dal connettore, A3–A4, D2 = a):
- **Nuvola** (`Artefatto.sincronizza`, chunk `artefatto.js`): i record stanno in `data/users/<id>/p0…p63`, cioè nello spazio di chi guarda, privato anche per il proprietario; l'id viene da `user.id()`, quindi serve dichiarare la capacità `user`. Si usa un documento per **pacco**, scelto per hash dell'id, e non un documento per record. Così una sync legge una pagina sola (al massimo 64 documenti) e riscrive solo i pacchi cambiati. I limiti del contratto: 25.000 documenti per artefatto, 256 KiB per documento, letture da 1000 senza cursore. La capacità è 64 × 250 KB = 16 MB; il `dati.json` vero della PWA era di 7,7 MB al 14/12. Unione con `Stato.unisci` (vince l'`updatedAt` più alto), come la sync di Drive. Prima di scrivere un pacco lo si rilegge, così un record scritto nel frattempo da un altro dispositivo resta; una lapide già ripulita qui non torna. Se un pacco è pieno, il record più grande resta sul dispositivo, contato e indicato nello stato della sync. Una lettura dalla cache non confermata unisce ma non scrive. Su `resource_exhausted` o `unavailable` c'è un solo nuovo tentativo; `quota_exceeded` viene detto a parole.
- **Migrazione da `rec/`** (la collezione condivisa dell'artefatto di prima): la fa solo il proprietario, una volta per dispositivo, e **copia senza cancellare**. Al 14/12 `rec/` aveva 19 record (180 KB). Svuotarlo resta una scelta dell'utente, da fare dopo aver controllato la copia privata.
- **Agganci in `06-drive.ts`** (solo se `IN_ARTEFATTO`; nella PWA non cambia nulla, `sync`, `sync_firma` e `importadrive` sono verdi): `sincronizza` e `programma` vanno alla Nuvola; `precarica` non carica Google Identity, bloccata dal visore; `login` fa una prova del connettore; `pronto` vale vero; esportato `cambia`, così l'indicatore della sync mostra la Nuvola.
- **Drive dal connettore** (`Artefatto.drive`): l'unico aggancio è `Drive.firma`, da cui passano `api()` e le letture dirette (`07-studio.ts:418`, `:431`). Gli elenchi passano per `search_files`, con la ricerca tradotta nella sintassi del connettore letta dal suo schema (`title`, `parentId`; l'ordine per nome si fa sul dispositivo). Il contenuto e gli export passano per `download_file_content`: la risorsa incorporata in base64 è stata vista su un download vero il 14/12. I metadati passano per `get_file_metadata`. In sola lettura: POST, upload e Calendar sono rifiutati con un messaggio. Gli errori del connettore sono detti in italiano. Limite noto: i PDF molto grandi (su Drive ce n'è uno da 225 MB) probabilmente non passano dal connettore; per quelli si carica il file dal dispositivo.
- Test `test/artefatto_nuvola.mjs`: 16/16, 8 mutazioni su 8 scoperte. Le mutazioni: niente rilettura, lapide che resta, tutti i pacchi riscritti, migrazione anche per chi non è proprietario, scrittura dalla cache, ricerca senza `parentId`, nessun nuovo tentativo, scrittura su Drive. I `any` aggiunti sono stati sostituiti da tipi veri (cricchetto a 432, tetto 435). `artefatto.js` è a 7,6 KB su 8, `app.js` a 297 su 300.
- Visore simulato con `db` e `user`: all'avvio i 5 record locali vanno in 5 pacchi e l'indicatore dice «Sincronizzato · 22:59». Un `Stato.salva` arriva nella Nuvola entro 5,5 s. Nessun errore nella pagina. Il connettore Drive non si può provare nell'emulatore: lo coprono i test con il `mcp` finto, costruito sulla forma delle risposte vere.
