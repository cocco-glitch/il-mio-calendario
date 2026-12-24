# Registro delle decisioni
Una riga per scelta importante: data · decisione · motivo.

- 2026-11-11 · Piano di aggiornamento v1.0 in `docs/aggiornamento/` (anche su Drive: Calendario personale/Piano aggiornamento v1.0) · ricerca su app di studio e neuroscienze.
- 2026-11-11 · Prima dell'esame solo F0, F1, F2 e F3 ridotta (cattura punteggio quiz); il resto dal 10/12 · non togliere tempo allo studio.
- 2026-11-11 · Notifiche con ntfy (Livello A) ora, Web Push dopo · funziona in una sessione, costo zero.
- 2026-11-11 · Ripassi automatici con tetto di 30 min/giorno, più a rischio per primi · le giornate hanno già 2 step.
- 2026-11-11 · F0 minima: solo tipi `memoria`/`notifica` e impostazioni; design system dopo l'esame · non toccare l'aspetto usato ogni giorno.
- 2026-11-11 · Notifiche: studio del giorno 08:00, ripasso serale 21:30, silenzio 23:00–07:30 (slittano alle 7:30), categorie private con testo generico · scelte dell'utente.
- 2026-11-11 · ntfy: invio con `mode: 'no-cors'` (parte anche senza intestazioni CORS) e registro sincronizzato per evitare doppioni tra telefono e PC · robustezza.
- 2026-11-11 · Ripassi per SOTTO-STEP, non per scheda · per scheda ~150 h prima dell'esame (coda infinita), per sotto-step ~20 h; si propone una scheda prioritaria a rotazione, la più debole.
- 2026-11-11 · Data di apprendimento = giorno del piano se precedente all'ultima spunta · le 89 schede erano state segnate tutte l'11/11 ma fatte prima; i progressi dell'utente NON vengono modificati.
- 2026-11-11 · Ripasso aperto senza punteggio non conta; correzione nello stesso giorno ricalcola dallo stato precedente.
- 2026-11-11 · F3 ridotta: risultato dei quiz salvato in automatico con «tocca per annullare» (8 s) · scelta dell'utente.
- 2026-11-11 · «Rifai solo gli errori» non cambia il punteggio, va in nota; si salvano i tipi di domanda (`deboli`) per le statistiche future · scelta dell'utente.
- 2026-11-11 · Ripianificazione: due modi (giorni leggeri / prima possibile) con anteprima; solo piano principale · scelta tra recupero rapido e giornate sostenibili lasciata all'utente.
- 2026-11-11 · Simulazioni: risultato in un record `simulazione` separato (non tocca le schede di step); tempo scaduto = solo avviso, non chiude il quiz · come all'esame decide lo studente quando consegnare, ma il tempo effettivo viene registrato.
- 2026-11-11 · Chiusura serale: un solo rituale la sera (sonno della notte prima chiesto qui, non al mattino) · un tocco in meno al giorno.
- 2026-11-11 · Prova a freddo sulla prima scheda prioritaria dello step, risultato separato · effetto pretest (file 02 §4); non sporca punteggi e ripassi.
- 2026-11-11 · «Studia ora»: ripassi al massimo ~40% della sessione, poi il nuovo · il nuovo resta la priorità prima dell'esame, il richiamo apre la sessione (memoria «tiepida»).
- 2026-11-11 · Errori ricorrenti a livello di domanda, letti dalla sezione «Da rivedere» dei quiz (i file non cambiano); ricorrente = sbagliata ≥2 volte e ancora aperta · ripasso mirato prima delle simulazioni.
- 2026-11-11 · Ottimizzazioni con cache invalidate da `Stato.ver` invece di aggiornamenti parziali del DOM · massimo guadagno con minimo rischio, `disegna()` resta semplice.
- 2026-11-11 · Lapidi del registro notifiche rimosse dopo 7 giorni (anche quelle in arrivo dalla sync) · il registro è di servizio; i dati dell'utente mantengono le lapidi.


## v0.18 — Flashcard (12/11)
- Formati: tutti quelli testuali (Anki testo, Quizlet, CSV, Markdown stile Mochi, JSON) + file e cartelle Drive. Niente .apkg (è un database SQLite compresso: servirebbe una libreria pesante; da Anki si esporta come testo).
- Ripasso per CARTA (a differenza delle schede, qui ogni carta dura pochi secondi: 20 nuove/giorno come Anki tengono il carico sostenibile).
- «Di nuovo» rimette la carta 4 posizioni più avanti nella sessione (max 2 volte), come i passi di apprendimento di Anki.
- Scelta multipla: distrattori presi prima dallo stesso mazzo (più plausibili); se ce ne sono meno di 2, quella carta si gira. Colore + forma per ogni opzione (accessibile anche a chi non distingue i colori).
- Scrivi: confronto tollerante (maiuscole, accenti, punteggiatura finale, virgola/punto) e pulsante «Era giusta» per non punire un sinonimo.

## v0.19 — Generatore di piani (12/11)
- Procedura guidata a passi con anteprima prima di salvare (come i planner d'esame): niente piano «a scatola chiusa».
- Interleaving: ogni giorno materie diverse; dentro la materia prima i più deboli (raffinamento).
- Primo giro sul ~65% dei giorni a carico uniforme (non tutto in testa): lascia spazio a secondo giro distanziato (≥7 giorni) e simulazioni nella fase finale.
- Il secondo giro va solo agli argomenti con debolezza MISURATA ≥40%: gli argomenti mai provati hanno una stima neutra e non riempiono il calendario di ripassi inutili.
- Il piano generato non sostituisce quello principale; «Rigenera» conserva i giorni passati e toglie gli step già completati.
- Da rigenerare verso il 10/12: i punti deboli di oggi non sono quelli di dopo il primo appello.

## v0.20 — Vetro leggero (12/11)
- Vetro solo sui controlli (barra, fogli, dialoghi, pulsanti neutri), mai sul testo da leggere: la leggibilità viene prima (come le linee guida Apple per Liquid Glass).
- Opacità alta (80–88%): con troppa trasparenza le etichette della barra si confondevano con il testo sotto.
- Colore + forma per materia: accessibile anche per chi non distingue i colori e più rapido da riconoscere.
- Animazioni solo su transform/opacity, brevi (0.2–0.35 s), e solo al cambio scheda: i ridisegni frequenti (ogni salvataggio) non lampeggiano.

## v0.28 — Appunti, fase 1 (13/11)
- Modello ibrido scelto dall'utente: testo libero + elenchi annidati (RemNote) + vista Cornell (fase 2) sullo stesso appunto.
- Carte automatiche dalla sintassi `::` / `{{…}}` (RemNote, Obsidian): niente doppio lavoro appunto → carta.
- Copia su Drive solo con conferma nell'app a ogni salvataggio modificato (regola dell'utente: niente su Drive senza conferma).
- L'AI non scrive gli appunti (toglierebbe l'elaborazione generativa): le domande dai PDF/slide e dagli appunti le prepara Claude come pacchetti (fase 4).

## v0.29 — Appunti fase 2 + AI (13/11)
- iOS dà memorie separate a Safari e all'app sull'icona Home: la chiave Groq salvata in Safari non c'era nell'app. Soluzione: copia della chiave in un file privato sul Drive dell'utente, solo con la sua conferma.
- AI come allenatore, non come scrittore: propone domande (che lo studente sceglie) e commenta il riassunto (cosa manca/sbagliato) senza riscriverlo — l'elaborazione generativa resta dello studente.
- Riassunto facoltativo: una sola richiesta gentile per appunto lungo (scelta dell'utente).

## v0.31 — Scrittura a mano (13/11)
- Modello GoodNotes/Notability: pagina a quadretti/righe con penna a pressione; la conversione in testo è ciò che collega l'inchiostro a carte, quiz e AI.
- Riconoscimento solo quando l'utente preme ✨ (scelta sua): risparmia il limite gratuito e il testo si controlla sempre prima che diventi carte (Llama 4 Scout può sbagliare su grafie difficili).
- iPhone: si scrive col dito; iPad con Pencil: il dito scorre (rifiuto del palmo).

## v0.34 — Rebranding «Mix» (13/11/2026)
- Direzione scelta dall'utente sulla tela Design: impaginazione A (clinico chiaro), barra «Aggiungi» in alto (B), dati in tessere (C).
- Barra a 5 sezioni (Oggi, Calendario, Studio, Appunti, Altro). Promemoria e Note in Altro (tessere in alto) + riquadri in Oggi; avviso una tantum; la ricerca trova anche le impostazioni.
- Altro = scorciatoie + 4 gruppi (Aspetto · Studio e AI · Calendario e notifiche · Dati e backup) come sotto-pagine con «‹ Altro» e swipe dal bordo.
- Niente emoji nell'interfaccia: `04-simboli.ts` le sostituisce al volo con icone SVG (il testo dell'utente non viene toccato).
- `04-tocco.ts`: clic sonoro generato con Web Audio (disattivabile, volume regolabile), numeri che contano, animazioni di pressione e transizioni direzionali; tutto spento con «Riduci movimento» o Aspetto › Animazioni: Ridotte.
- Palette: accento #2f6bea (il vecchio #6c8cff migra da solo), Bio verde · Chi ambra · Fis viola.

## v0.35 — Gesti (13/11/2026)
- Scorrimento orizzontale tra le sezioni della barra (la pagina segue il dito; escluse zone con scorrimento proprio, calendario, tela a mano).
- Note a mano: zoom 100–400% con due dita (anteprima con transform, ridisegno nitido al rilascio; ctrl+rotella su PC), tela limitata a ~15 Mpx per iOS; barra strumenti fluttuante in basso (prima finiva sotto la testata del visore).
- «Tieni premuto» (`08-lungo.ts`): menu di scorciatoie collegate su barra, voci del piano, tessere esami, Studia ora.

## v0.36 — Blocco note stile iPad
- Barra penna in alto, barra testo nel pannello "Aa": niente più sovrapposizioni.
- Foglio a tutto schermo, zoom fino a 10×, righe/quadretti a passo costante sullo schermo.
- Inserimento PDF (max 20 pagine, pdf.js da CDN: serve rete), immagini, txt/md; il testo del PDF va negli appunti.
- Elenco note a griglia con miniature, raggruppate per materia.

## v0.37 — Controllo generale (qualità, prestazioni, sicurezza)
- Mescolamento uniforme (Fisher–Yates) in carte a scelta, quiz AI ed esercizi: prima la risposta giusta finiva più spesso in A o in fondo (31–32% invece di 20–25%).
- Service worker: dati di studio dalla cache con aggiornamento in sottofondo; rete lenta → dopo 4 s usa la cache.
- SVG dei quiz ripuliti (niente script/eventi/link javascript:) prima di entrare nella pagina; CSP minima (object-src, base-uri, form-action) e referrer stretto.
- test/tutti.sh distingue i test «saltati» dai falliti.

## v0.38 — Proposte del controllo generale
- Banca domande divisa per materia in dist (banca-step-N-C/B/F.json, generate dal build): una scheda scarica ~1/3 del file; ripiego sul file intero.
- Trappole ripetute: se scegli lo stesso distrattore 2 volte, diventa una flashcard negli «Errori dei quiz» con il perché è sbagliato (ew).
- PDF/slide negli appunti: le flashcard AI si fanno sul testo del file appena inserito (fino a 12 carte), non sull'inizio dell'appunto.

## v0.38.1 — Fisica 2.4 (corpo rigido)
Aggiunte 10 schede (8 prioritarie, 2 raffinamento: 2.4.4 e 2.4.5 scheda 3) alla banca Step 2 (180 domande, 12 immagini) e al piano. Fonti: slide UD2 parte IV (13-31) + esercitazione corpo rigido; pagine Scannicchio ancora da collocare.

## v0.39 — Blocco note: penne, forme, stabilizzazione
Scouting Freenotes / GoodNotes / Notability. Aggiunti: 4 penne (stilografica a pressione, biro, matita, tratteggio), spessore e stabilizzazione regolabili, colori personalizzati (+ ultimi 4), «disegna e tieni premuto» (linea/freccia/rettangolo/triangolo/cerchio/ellisse che poi si ruota e ridimensiona tenendo la penna), forma automatica, strumento Forme con riempimento, evidenziatore che si raddrizza, gomma parziale, sfondo a puntini, lazo con copia/incolla tra appunti, duplica e ricolora, gesti 2 dita = annulla e 3 dita = ripeti, clic e vibrazione all'aggancio. Preferenze in localStorage «pref-mano». Formato tratto retrocompatibile (5° campo = riempimento). Test: test/penne.py.

## v0.39.1 — Righello, pagine, filtro del lazo
Righello trascinabile e ruotabile (si ferma a 0/45/90°): la penna lungo il bordo traccia una riga dritta. Fogli a pagine A4 (1000×1414) con separatori numerati, finestra 📑 con miniature, vai a pagina, aggiungi/elimina pagina (annullabile). Lazo: tutto / solo inchiostro / solo allegati. Google Foto: coperto dalla libreria del telefono (📎), nessuna API.

## v0.40 — Foglio nero, barra a tendina, scarabocchio facoltativo
Tema del foglio per appunto (standard / bianco griglia scura / nero griglia chiara, inchiostro scuro mostrato chiaro sul nero). Griglia legata alla carta (si ingrandisce con lo zoom). Barra strumenti a tendina (chiusa: strumento attivo, colore, annulla/ripeti). Scarabocchio-per-cancellare spento di base, si attiva nel pannello ⚙︎.

## v0.41 — Calcoli dopo «=», lezioni audio, standard menu a tendina
- Calcolo (07-calcolo.ts): valutatore senza eval; nel testo bolla col risultato dopo «=», Invio inserisce; variabili «m=2» dalle righe sopra; trig in gradi. A mano: «=» disegnato → l AI legge solo l espressione (da confermare), il conto lo fa l app, risultato scritto in grafia accanto (allegato r:1). Opzione nel pannello ⚙︎.
- Lezioni audio (07-audio.ts): registra (32 kbps, wake lock) o carica; Groq Whisper turbo → controllo di coerenza AI (segmenti dubbi + glossario, aiutato da avg_logprob) → ritrascrizione con large-v3 e scelta tra due ascolti, senza inventare; revisione con ▶ e spunta; file >25 MB divisi in WAV 16 kHz da 10 min; audio facoltativo su Drive «Lezioni audio».
- Standard menu a tendina (tendina() in 04-componenti): in ogni barra 3-5 azioni frequenti, le rare nel menu. Applicato a: barra testo appunti, azioni appunto, foglio (sfondo/righello/pagine/incolla), viste di Studio (Statistiche/Esami/Syllabus/Tabelle).

## v0.41.1 — Icone coerenti e registrazione in sottofondo
Icone vettoriali (stesso tratto) per tutti i nuovi pulsanti: microfono, righello, calcolo, cursori penna, forme, sfondi, menu, annulla/ripeti, schermo intero. La registrazione è una pillola fissa in basso (tempo, pausa, Fine, annulla) e non blocca l appunto; anche la trascrizione lavora in sottofondo e la pillola diventa «Rivedi» finché non la apri. Nota: il mapping dell emoji 🎚 rompeva il fuoco della textarea, quindi il pulsante usa direttamente icona(cursori).

## v0.41.2 — Ottimizzazione iOS/Android e scorrimento appunti
Cache dei tratti decodificati con riquadro verticale; tratti a pressione disegnati a gruppi di spessore: ridisegno durante lo scorrimento da ~25 ms a ~3,6 ms per frame (3000 tratti). Tela «viva» a bassa latenza (desynchronized) per la penna su Android. CSS: touch-action manipulation (niente ritardo da doppio tocco), overscroll contenuto, content-visibility sugli elenchi, livelli GPU per le tele, rispetto di «riduci movimento».

## v0.41.3 — Foglio nero su Android
Tolta la tela «desynchronized»: su Android (GPU) rende la tela viva opaca e copre il foglio di nero. Tolti anche contain:size e i livelli forzati sulle tele. Il foglio dichiara color-scheme light (niente inversione dal dark mode forzato di Samsung/Chrome). Verifica con emulazione Pixel 7 e Galaxy S9+.

## v0.41.4 — Tablet (Lenovo Tab M11, Android 15)
Da 700 px in su: barra della penna su più righe (niente strumenti nascosti), bersagli da 44 px, intestazione compatta in orizzontale; passando ad «A mano» il foglio sale in cima. Anteprima della punta con la penna sospesa (hover di Lenovo Tab Pen / S Pen). Pulsante dito: solo icona, con avviso. Testi «Pencil» resi generici (Penna).

## v0.42 — Gesti come Freenotes, pacchetti ovunque nel Drive, quiz «creati in app», assistente
- Blocco note: pizzica e trascina INSIEME (il punto sotto le dita resta sotto le dita), ridisegno nitido a ogni frame
  (con molti tratti: tratto unico durante il gesto, ~4 ms/frame), elastico oltre 100%/1000% con ritorno animato,
  inerzia al rilascio, doppio tocco = 2,5× ↔ 100% (animato), tocco a 2/3 dita = annulla/ripeti solo se le dita
  non si muovono. Test: test/gesti.py (tocchi veri via CDP).
- 06-trova.ts: ricerca universale nel Drive (contenuto «pacchetto-studio», nome, cartella e cartella madre, materie
  dell'utente, cartelle già usate = apprendimento, recenza). Pacchetti, schede quiz e PDF del libro si trovano anche
  se le cartelle del pacchetto appartengono a un altro account. Al primo avvio di un account nuovo la ricerca parte da sola.
- 07-ia.ts: modelli gratuiti per ruolo con ripiego automatico: genera (Gemini 2.5 Flash se c'è la chiave, poi
  gpt-oss-120b, llama-3.3-70b), revisiona (modello diverso da chi ha generato), veloce (gpt-oss-20b). Chiave Gemini facoltativa.
- 07-creaquiz.ts: quiz «✨ creati in app» col metodo delle DIRETTIVE (12+6, tipi, passo-passo, ew, citazioni verbatim),
  fonti trovate nel Drive con il perché, lettura solo delle pagine pertinenti, controlli automatici (corretta mai più
  lunga, completamenti digitabili, citazioni verificate parola per parola, doppioni), revisione indipendente alla cieca
  + italiano, rigenerazione (max 2 giri). Studio → Altro ▾ → Quiz creati in app.
- 07-assistente.ts: il campo della home è anche l'assistente (✨): eventi/promemoria con data restano locali; il resto
  diventa azioni tipizzate (evento, promemoria, appunto, quiz, carte, cerca, apri vista, studia ora, lezione audio,
  pacchetti, risposta) confermate con un tocco.

## v0.43 — Memoria degli assistenti AI (07-memoriaia.ts)
Un solo algoritmo (voci con conferme × recenza, dimezzamento 45 giorni, tetto 300 per ambito, sincronizzato) usato da
tutte le AI con ambiti specifici + linee guida generali:
- ricerca: «dove sta cosa» (argomento → file; file → pagine utili; pacchetti noti con data; JSON che non sono pacchetti).
  Fonti: con memoria buona 1 query invece di 6; pacchetti: dopo una ricerca completa, per 7 giorni solo file modificati,
  e i pacchetti invariati non si riscaricano. CreaQuiz manda meno testo (−35%) quando conosce le pagine utili.
- quiz: i problemi trovati da controlli e revisore diventano lezioni nel prompt del generatore.
- audio: correzioni accettate «come suona → come si scrive» (differenze parola per parola); termini nel prompt di Whisper
  (agisce sul riconoscimento dei suoni); dopo 2 conferme la correzione si applica da sola senza AI; le rifiutate si indeboliscono.
- calcolo / scrittura: segni della grafia confusi (es. 7→1) dalle correzioni dell'utente, passati all'AI che legge.
- assistente: richieste confermate = esempi (few-shot); azioni tolte = lezioni; richiesta senza date già confermata 2 volte = nessuna chiamata AI.
- spiegazioni: se dopo la breve chiede la dettagliata, lezione per quella materia.
Altro → Spiegazioni AI → «Memoria degli assistenti»: vedere e far dimenticare. Test: test/memoria.py (anche sotto sforzo: 5000 voci).

## v0.44 — Algoritmi locali (zero token), assistente riparato, privacy tra account
- 07-locale.ts: intenzioni dell'assistente in italiano (quiz/materia/tipo, carte, appunti, cerca, apri vista, studia ora,
  lezione audio, pacchetti, guida d'uso, più richieste in una frase, eventi/promemoria via 07-rapido); pulizia delle fonti
  (intestazioni ripetute, righe spezzate), radici e sinonimi di studio, frasi chiave; quiz: corretta accorciata, citazione
  sostituita con la frase vera più simile, risposte rese digitabili; audio: intercalari/ripetizioni, segmenti dubbi in
  locale (all'AI solo quelli, nelle lezioni lunghe), parole quasi uguali ai termini noti; flashcard per regole (l'AI solo
  per «altre»); spiegazione breve dalla correzione passo-passo; concetti mancanti nel riassunto + testo ridotto all'AI.
- Assistente: era la risposta dell'AI scartata se usava nomi diversi (actions/type/title/elenco nudo): ora normalizzata;
  prima prova gli algoritmi locali (funziona anche senza chiave); se nessuno capisce propone scelte, mai «riscrivi».
- 06-privacy.ts: «acc» su ogni record; cambio di account sul dispositivo = dati locali cancellati PRIMA dell'unione;
  record di altri account mai uniti; per i non proprietari pulizia (con lapide) di programma/progressi/statistiche del
  proprietario; ricerca pacchetti solo su file di proprietà ('me' in owners); dispositivi riconosciuti con «Scollega»
  remoto (alla riapertura cancella ed esce); «Esci» con cancellazione dei dati dal dispositivo. Identità = account Google.

## v0.44.1 — Chiavi AI e modelli disponibili
Chiavi Gemini nuove «AQ.» accettate (Bearer → x-goog-api-key → ?key=). I modelli non sono più fissi: GET /models di Groq e Gemini (ricordato 12 h) e per ogni ruolo il migliore che la chiave può usare; modelli ritirati o senza accesso saltati; anche Spiega.chat ripiega sui disponibili. Finestra «Pacchetti dal Drive» con tasto Fatto.

## Audit pre-BP6 (19/11)
- 2026-11-19 · v0.56.2 di sicurezza prima della BP6: pdf.js con `isEvalSupported:false`, SW `replaceAll`, `esc` unico nel quiz, suite Node nel deploy, `onabort` IndexedDB, `VERSIONE` vera, contrasto tema scuro (+ vista Piano raggiungibile se non già fatta) · tutte < 1 h, una è urgente (CVE-2024-4367).
- 2026-11-19 · Asticella di qualità scritta in `CONSTRAINTS.md` (floor, soglie, cricchetti, eccezioni con scadenza) · evitare che le correzioni della BP6 abbassino i controlli.
- 2026-11-19 · La BP6 parte dalle priorità dell'audit, non dalla blueprint originale: TECH-01 rinviata, TECH-02 = unificare le tre fonti di ritenzione, TECH-03 su `07-appunti.ts`, TECH-10 come estensione di `06-drive.ts` · alcune premesse della blueprint non corrispondono al codice.
- 2026-11-19 · Scope Drive: **resta `drive.readonly`** (decisione dell'utente all'avvio della BP6) · Picker + `drive.file` non adottato: `G_SCOPE` invariato.

## v0.57.0 — BP6: hardening, UX studente, allineamento audit
- 2026-11-19 · A6: «Esci» e cambio account cancellano anche chiavi AI (`imc-ai-keys` e vecchie), contatori d'uso, cache della banca quiz e archivio allegati; restano solo le preferenze del dispositivo · dati sensibili legati all'account precedente.
- 2026-11-19 · U4/E4: le due email sostituite da hash SHA-256 (`sha256Hex` sincrono in `06-drive.ts`, verificato contro `crypto` di Node) · nessun dato di terzi nel sito pubblico; sincrono perché `eProprietario()` deve riflettere sempre l’email attuale.
- 2026-11-19 · A13 CSP: `default-src 'self'`, `object-src 'none'`, `base-uri 'self'`, niente `unsafe-eval`, `connect-src` con i soli host Google e provider AI di `07-ia.ts`. `'unsafe-inline'` resta per i quiz in `srcdoc` · i test Playwright usano `bypass_csp` (la loro `wait_for_function` usa eval); `test/csp.py` gira senza bypass e fallisce a ogni violazione.
- 2026-11-19 · A14: immagini/pagine PDF dei fogli a mano fuori da `dati.json` (`07-allegati.ts`): riferimento `imc-img:<hash>`, byte in IndexedDB e su Drive in `Allegati app/` (solo file nuovi, mai cancellazioni). Migrazione all'avvio: il data-URL è sostituito solo dopo la scrittura riuscita; `schemaVersion` resta 2 · niente più upload da ~7 MB.
- 2026-11-19 · A15/A16: un solo parser JSON (`01-json.ts`, `JsonAI`) per quiz, `.imcpack` e risposte AI; una sola fonte di ritenzione (`Ripassi.ritenzione(giorno, minimo)`), usata anche dall'FSRS del pianificatore · tre copie divergenti prima.
- 2026-11-19 · Banca quiz in localStorage con LRU (max 40 copie e tetto in byte); SW con `cache: 'reload'` in `addAll` · niente quota piena né cache HTTP vecchia nel precache.
- 2026-11-19 · `chiedi()` è un `<dialog>` con `showModal()`: Esc, focus sul primo pulsante e ripristino; avvisi spostati sopra il visore del quiz · «Chiudi» mai coperto.
- 2026-12-23 · I4: «＋ Crea piano» apre subito un solo modulo; «Parti da» sceglie libro o indice, oppure schede dei corsi. Via la scelta a tre del 19/11, la procedura in 5 passaggi e «Incolla un elenco» (doppione dell’indice incollato; gli argomenti già incollati nei piani restano).
- 2026-11-19 · Un solo ingresso «＋ Crea piano» con tre modalità (dalle schede, Intelligente, dal libro); «Crea piano dal libro» riusa il corso con lo stesso nome; «Primi passi» nello Studio vuoto (anche senza login); «ricordami di …» → «Di …» senza prefisso.
- 2026-11-19 · INP: il primo layout di Mese costava per le combinazioni font-size/peso nuove (~65 ms ciascuna a CPU 4×) → token `--fs-xs`/`--fw-xs` condivisi con Oggi e chip troncati; Errori con 20 domande + «Mostra altre» e `content-visibility` · primo disegno < 200 ms, ora in `prestazioni.py`.
- 2026-11-19 · `esc()` codifica anche `'` · attributi tra apici singoli sicuri.

## v0.58.3 — Importa quiz da Drive a parti (19/11)
- 2026-11-19 · Formato riconosciuto dal CONTENUTO (`ImportaParti.classifica`): file intero (v2 o ampliato), parte `{parte, quiz}`, chiusura `{meta.stepId, programmaCalendario.pianoStrutturato}` senza `quiz` · Gemini produce 2 schede per messaggio, i nomi dei file non sono affidabili.
- 2026-11-19 · Nuovo standard: 1 scheda Gemini (18 domande, `scheda: biologia-3.3-S01`) = 1 scheda dell'app `B-<sottoStep>-<n>`; P/R dalle liste di SCHEDE della chiusura, altrimenti da `categoria`/`sottoStep` · una scheda resta un'unità di studio, non una domanda; i file v2 interi restano invariati.
- 2026-11-19 · Le parti si accumulano: reimportare (anche una parte alla volta o in ordine sparso) aggiorna gli stessi id, le schede già importate restano; ID duplicato tra parti → vince il file più recente (modifiedTime), segnalato · stesso risultato in qualunque ordine.
- 2026-11-19 · Senza chiusura: domande in Banca e corso con microstep da `sottoStep`+`categoria`, niente ripassi; avviso «il piano arriverà con il file di chiusura».
- 2026-11-19 · Validatore locale (zero token) prima di «Importa», salvato nell'innesto (`rapporto`): bloccanti (opzioni ≠ 4, esatta fuori 0..3, ID duplicato nella stessa parte, JSON illeggibile) saltano solo la domanda/parte; avvisi (18/scheda, 18–25 schede, L1–L4 25/35/25/15 ±3, posizione di `esatta`, corretta più lunga >25%, gemelle, erroreTipico, spiegazioneDistrattori, fonti «da verificare», BRAC 45–50) non bloccano.
- 2026-11-19 · Ripassi FSRS con `target` = id schede dell'app (+1/+3/+7 g); la data del pacchetto resta solo nella nota · come v0.58.1.
- 2026-11-19 · Banca: già in IndexedDB (`bancaimc`), nessuno spostamento; misura 1.710 domande in 5 step: preparazione + salvataggio 24 ms.

## v0.58.4 — Peso (19/11)
- 2026-11-19 · `removeComments: true` in `tsconfig.json`: `app.js` 338 → 283 KB gzip senza cambiare codice · i commenti restano nel sorgente `src/`, nessun test leggeva commenti dalla build, nessun `/*!` di licenza in `src/` (pdf.js è caricato a parte). Soglia peso stretta a 306 KB (+8 %) e test Node che blocca il ritorno a `false`.

## v0.58.5 — HUD che non copre (19/11)
- 2026-11-19 · Avvisi spostati in basso, sopra barra, timer e «+» (a destra lasciano 84 px al pulsante flottante); con foglio o visore aperto vanno in fondo allo schermo · in alto coprivano Cerca/+ e Annulla/Salva dei fogli (U1). Al massimo 2 visibili, lo stesso testo sostituisce il precedente; quelli senza scadenza si tolgono per ultimi (B2).
- 2026-11-19 · Niente più banner fisso «Nuova versione pronta» (U2): all'avvio a freddo, se non c'è timer né foglio né campo di testo attivo, l'app si aggiorna da sola; altrimenti puntino sul tab Altro (con nome accessibile) e riga «Aggiornamento pronto (vX → vY) · Aggiorna» in Altro. L'app chiede al worker in attesa la sua versione (`'versione?'` su MessageChannel, 1,5 s): se è uguale a quella in uso non propone nulla (B1); se non risponde (worker vecchio) la tratta come diversa.
- 2026-11-19 · Con il timer attivo le pagine (non il calendario) hanno 160 px di spazio in fondo, 88 su PC: l'ultima tessera resta sopra la pillola (U9). Test `test/v0585_hud.py` con `elementFromPoint` a 390 px e 1280 px.

## v0.59 — Coda unica (19/11)
- 2026-11-19 · `CodaRipasso` (`src/07-coda.ts`): le 5 sorgenti di ripasso (sotto-step FSRS, flashcard, quiz da rifare/statq, appunti Cornell, ripassi FSRS della timeline L1–L4 del piano) diventano adapter di sola lettura che chiamano le funzioni che già decidevano cosa è dovuto · nessuno stato riscritto, nessun nuovo record, `schemaVersion` invariato; equivalenza verificata in `test/v059_coda.py` prima della UI.
- 2026-11-19 · Priorità = rischio di oblio (1 − recuperabilità; carte solo nuove 0,05; illusioni di competenza 0,5) × (1 + vicinanza esame, 0..1 su 60 giorni), arrotondata a 0,05 così a parità resta l'ordine storico (step, carte, quiz, appunti, piano).
- 2026-11-19 · Oggi: «Ripassi di oggi», «Flashcard di oggi» e «Appunti da ripassare» diventano un solo riquadro «🧠 Ripassa (N)» con riepilogo per sorgente, prime 5 voci e ▶ Inizia sulla più urgente (U6). Le preferenze vecchie `carte`/`appunti` sono ignorate senza errori. Studia ora compone dalla stessa coda con i tetti di prima e ora include anche i ripassi del piano (prima mancavano).

## v0.59.1 — Oggi non nasconde lo studio (19/11)
- 2026-11-19 · Trovato dal vivo con playwright-cli (sito, ospite): senza corsi e senza agenda, ma con piano/carte/appunti, Oggi mostrava solo «Inizia in 3 passi» e nascondeva «Ripassa (N)». `vuotoTotale` ora conta anche piani, coda di ripasso, appunti e mazzi: la guida resta sopra i riquadri soliti. Test: `test/v0586_vicoli.py`, suite Node 84/84.

## v0.76.0 — Registro locale dei problemi tecnici (06/12, accorgimento 6)
- 2026-12-06 · Registro solo su questo dispositivo (`src/01-registro.ts`), nessuna telemetria: `imc-errori` (100 voci, ripetizioni contate, ≤ 60.000 caratteri) e `imc-registro` (ultime 30 azioni) in localStorage, così funziona anche con IndexedDB rotto · scheda `docs/scouting/2026-12-06-registro-errori.md`.
- 2026-12-06 · Decisione utente 1a: le azioni registrano ora, schermata e `tag.classe` dell'elemento, mai testo o etichetta (prima: testo del pulsante, 99 caratteri) · niente titoli di appunti o domande nel registro.
- 2026-12-06 · Decisione utente 2a: `console.error`/`warn` entrano nel registro con livello errore/avviso; stesso confine + messaggio = una voce ×N.
- 2026-12-06 · Oscuramento alla scrittura: chiavi AI (`AIza…`, `gsk_…`, `sk-…`, `ya29.…`), `Bearer …`, parametri `key/token/auth/code=`, email, stringhe ≥ 32 caratteri tipo chiave, frammenti di JSON nei messaggi di V8. Pila ridotta a 3 righe `file.js:riga:colonna`.
- 2026-12-06 · Decisione utente 3a: un solo ingresso «Problemi tecnici (N)» in Altro › I miei dati (anteprima, Condividi, Copia, Scarica .txt, Svuota con conferma); «Segnala un blocco» sostituito. Avvio fallito: «Copia il registro» senza chunk. Nome «Problemi tecnici» perché «Registro errori» indica già le risposte sbagliate dei quiz (`07-extra.ts`).
- 2026-12-06 · Peso: la procedura guidata del generatore di piani passa nel chunk `generatore-ui.js` (4,1 KB gzip); `app.js` 311.121 B ≤ 313.344 B senza alzare il tetto.

## v0.76.1 — Allineamento del registro (06/12, interventi 1–3 approvati)
- 2026-12-06 · Drive: un guasto della sincronizzazione entra nel registro come [sync]; «non collegato» e rete assente no (sono stati, non guasti).
- 2026-12-06 · Google Calendar: evento o blocco del piano non copiato, impegni di primary non letti e allineamento rimandato entrano come [calendario·avviso] (`GCal.annota`); 401/403 no (autorizzazione, già mostrata).
- 2026-12-06 · Fumetto degli aiuti: si riposiziona se il contenuto sopra cambia altezza (ResizeObserver sugli antenati: `main` ha altezza fissa e scorre), allo scorrimento e al ridimensionamento; si stacca alla chiusura. Prima restava dov'era nato.

## v0.77.0 — R1 · Strato dati che non mente (06/12, «procedi con R1»)
- 2026-12-06 · U-004: un salvataggio IndexedDB fallito non sparisce più. Il record va in `daRitentare` e in una copia d'emergenza `imc-non-salvati` (localStorage). Compare un avviso fisso «⚠ N modifiche non salvate su questo dispositivo · tocca per riprovare». I nuovi tentativi partono da 2 s e arrivano al massimo a 60 s. All'avvio la copia viene riassorbita e riscritta. Prima: «Creato» e, al riavvio, il dato non c'era.
- 2026-12-06 · U-005: IndexedDB si apre con 3 tentativi (pause di 150 e 600 ms). Il ripiego su localStorage è dichiarato con un avviso fisso «Archivio ridotto»; con «solo memoria» l'avviso dice che i dati non si salvano. Quando IndexedDB torna, i dati scritti nel ripiego vengono riassorbiti (vince il più recente) con l'avviso «Ho recuperato N dati». Prima: ripiego muto e dati nascosti.
- 2026-12-06 · U-007 (D16): backup e importazione nel chunk `backup.js` (2,0 KB gzip). Il backup contiene le immagini dei fogli a mano (`allegati`, formato versione 2: le versioni vecchie dell'app leggono comunque `records`). L'importazione mostra un riepilogo e chiede «Unisci / Solo mancanti o eliminati / Ripristina tutto». «Ripristina» dà ai record una data nuova, così vince anche nella sincronizzazione. Un'immagine entra solo se il suo hash corrisponde al riferimento. In Altro › I miei dati c'è la riga «cosa contiene / cosa non contiene» (chiavi AI e PDF della Biblioteca esclusi).
- 2026-12-06 · K-17: `Studio.importa` non ricrea un pacchetto eliminato dai caricamenti automatici (sito, scansione di Drive). Lo ricrea solo per una scelta esplicita (generatore, piani AI). Eccezione: le lapidi messe da `togliSito` al cambio di account (`tolto: 'account'`) non fermano il ricaricamento del programma del sito per il proprietario (lo ha segnalato `test/secondo.py` nella suite completa).
- 2026-12-06 · U-138: un solo `SCHEMA_DATI = 2` (`src/02-db.ts`) usato da Drive, dal backup e dall'esportazione d'emergenza. Il registro `MIGRAZIONI` gira subito dopo `Stato.carica()` e prima del primo disegno; una migrazione fallita va nel registro come [avvio·avviso]. Prima: le note del giorno migravano 1,2 s dopo la prima schermata. Il controllo della suite Node «schemaVersion invariata» ora verifica la costante e i suoi tre usi (prima cercava il letterale in `08-viste.ts`).
- 2026-12-06 · Senza DOM o timer (sandbox dei test in Node) l'avviso e i nuovi tentativi automatici non partono: `test/quizsessione.mjs` 8/8, anche rieseguito con timer veri. `file_multipli` ora sceglie «Unisci» nel dialogo e verifica che il riepilogo conti entrambi i file.
- 2026-12-06 · Prova: `test/strato_dati.py`, 25 controlli. Sulla build v0.76.1 fallisce (U-138 FAIL, U-004 assente). app.js 312.600 B ≤ 313.344 B.
- 2026-12-06 · Esami del sito: al ritorno del proprietario tornano anche gli esami tolti al cambio di account (lapide `tolto: 'account'`); quelli eliminati dall'utente restano eliminati (ok dell'utente «correggi anche gli esami dentro R1»).
- 2026-12-06 · Allineamento 1–3 (ok dell'utente), fatto da una squadra parallela: 3 specialisti in copie isolate e un supervisore con il compito di trovare difetti. 1 e 3 approvati e integrati; 2 respinto due volte e assorbito nel lavoro principale.
  - (1) `DB.apri` riusa la connessione già aperta: `07-cattura.ts` non ne apre più una seconda. Quando l'archivio completo torna a metà sessione, l'avviso «Archivio ridotto» sparisce e anche i dati rimasti solo in memoria vengono riassorbiti.
  - (3) Una sola esportazione, `scaricaDati` (`09-main.ts`), per il backup e per la copia d'emergenza. Anche l'emergenza contiene le immagini, con 3 s al massimo; scaduto il tempo, entrano solo quelle già in memoria e non partono altri download.
- 2026-12-06 · Rimodulazione di U-138 per l'impatto segnalato dal supervisore. Con un account (collegato, oppure dati con `acc` dopo «Esci soltanto») le migrazioni aspettano un sync riuscito, poi rigirano dopo ognuno. Il motivo: un record creato da una migrazione prende updatedAt = ora e, se gira prima di aver ricevuto i dati degli altri dispositivi, batte la stessa cosa già migrata e modificata altrove. Senza account restano prima del primo disegno. `ImportaDrive.migraVecchi` entra nel registro con la stessa attesa.
- 2026-12-06 · Prove: `test/r1_archivio.py` (nuovo), `test/importadrive.py` (avvio e Drive collegato A/B), `strato_dati` (esami e «Esci soltanto»). Sul commit 5056cf3, prima dell'allineamento, tutte falliscono. app.js 313.149 B ≤ 313.344 B: restano 195 B, e la prossima aggiunta al bundle principale deve spostare codice in un chunk.

## v0.78.0 — R16 · Feedback onesto (06/12, «approvo tutto procedi»)
- 2026-12-06 · U-067: `#avvisi` nasce all'avvio (`role=status`, `aria-live=polite`) e resta dopo i ridisegni. I vecchi «· tocca per annullare/riprovare» diventano un pulsante vero «Annulla»/«Riprova» (Tab e Invio). Il toast «Annulla» del quiz sparisce quando si chiude il visore. Con al massimo 2 avvisi, si toglie prima quello semplice: un «Annulla» non viene più cacciato da un «Provo…».
- 2026-12-06 · U-108: la spunta «fatto» offre «Annulla» per 6 s. Sui promemoria ricorrenti riporta la scadenza di prima; prima il tocco la spostava senza ritorno.
- 2026-12-06 · U-155: un errore di `/models` si ricorda per 2 minuti per quella chiave, che quindi non viene più richiesta a raffica senza rete. `IA.azzera` (chiave nuova) cancella il ricordo.
- 2026-12-06 · U-113 (parte minima S): «Prova» di Gemini usa `provaFornitore` come gli altri fornitori, e senza rete dice «Sei offline», non «Google non accetta la chiave». Resta aperta l'unificazione delle tre interfacce delle chiavi (`campoChiave(p)` unico, effort M).
- 2026-12-06 · U-047: nessun errore inghiottito in silenzio. In ogni punto c'è ora un messaggio:
  - Google Calendar: un solo `erroreGC` per i quattro interruttori;
  - ntfy: «Riprogramma ora» da offline lo dice, e se la copia del codice fallisce il codice si mostra;
  - indice della Biblioteca: «non sono riuscito a leggere il PDF (…)» invece di «non ho trovato un indice»;
  - citazioni senza Drive: messaggio chiaro invece di «google is not defined»;
  - «Leggi Google Calendar» senza Google collegato;
  - esportazione quiz con appunti non disponibili: non dice più «copiato».
- 2026-12-06 · U-154: `IA.leggibile(e)` traduce gli errori AI grezzi: rete, tempo scaduto, JSON, 401/403, 429, 5xx. Il pannello delle quote dice «AI in uso», gli stati in parole («quasi al limite», «chiave rifiutata») e «Cambi di AI recenti». `test/v065_router.py` controlla le parole nuove con lo stesso significato.
- 2026-12-06 · U-192: al passo 4 del Centro c'è una riga per domanda («S01 · 7: …»), con le chiavi mancanti unite e ✋ sulle voci da sistemare a mano; non c'è più la seconda lista ripetuta. Gli avvisi sono raggruppati per tipo, dal più frequente, con le domande coinvolte. I titoli contano le domande (una scheda non conta come domanda).
- 2026-12-06 · Recupero di peso (subagente, in parallelo): l'assistente AI della home passa nel chunk `assistente.js` (5,0 KB gzip, tetto 6). In app.js restano `eRapida` e il caricatore. Se il chunk non arriva, l'avviso offre «Riprova» con la stessa frase; il subagente aveva segnalato che altrimenti la frase andava persa. app.js 309.508 B ≤ 313.344 B: margine 3.836 B (prima 195).
- 2026-12-06 · Scouting 4a (subagente): scheda `docs/scouting/2026-12-06-calibrazione-fsrs.md`. Nessun codice prima della decisione dell'utente.
- 2026-12-06 · Prova: `test/r16_feedback.py`, 34 controlli. Sulla build v0.77.0 ne falliscono 21 (U-067, U-108, U-155, U-154, U-113, U-047, U-192); sulla v0.78.0 passano tutti. Nuovo reperto dalla prova in Chromium: al passo 4 «pronte da importare 8» convive con «Da rifare · 8 domande», perché i validatori sono due e diversi. Va deciso con l'utente cosa vuol dire «pronta».
- 2026-12-06 · Correzioni dalla suite completa (122 ok, 6 ko, 1 saltato su 3c9ff60):
  - finequizui: l'avviso «carte create» si aggancia di nuovo al toast con «Annulla»;
  - U-155 vale solo per gli errori di rete: un 429 di `/models` non blocca la chiave per 2 minuti;
  - citazioni senza Drive: si prova Drive prima di dire che non è collegato;
  - bug preesistente (si riproduce anche su v0.77.0): in Crea quiz un revisore in pausa per quota bocciava tutte le domande e consumava i giri a vuoto. Ora aspetta la fine della pausa (massimo 90 s, 65 s se non è nota) e riprova una volta. Se è ancora in pausa, si ferma con «Revisione non fatta: l'AI gratuita era in pausa.»;
  - `quiz_venti` faceva cadere il 429 su `/models` per caso: ora colpisce la generazione.
- 2026-12-06 · **Regola «pronta»** (utente: «perché siano pronte devono essere necessariamente 11/11»). Prima le domande bocciate occupavano i posti: un'unità con 0 buone e 11 bocciate risultava «completata» e dopo 3 giri «Rigenera» spariva. Ora:
  - un'unità è «completata» solo se le domande fatte bene arrivano al numero richiesto; contano anche quelle buone in attesa della verifica dello studente (scelta: «sì, come da verificare»);
  - se restano solo bocciate, l'unità va «in pausa» con il motivo «X/T fatte bene: K da rigenerare». Le buone entrano subito nel quiz dell'unità (scelta: «sì, ma segnata 8/11») e l'elenco mostra «da completare»;
  - «Rigenera» resta sempre disponibile, nella coda e in Crea quiz (scelta: «rigenera sempre»). Dopo 3 giri si aggiungono «Elimina» e «Scrivila tu»;
  - la riga di Crea quiz dice «da rigenerare o scrivere a mano»;
  - le unità «completate» salvate prima della regola, se incomplete, si vedono «da completare» con «Rigenera»; anche le bocciate del percorso storico (non del cervello) si possono rigenerare;
  - Centro, passo 4: «X/N fatte bene» sulle domande attese dalle schede, al posto di «pronte da importare». Con domande difettose il primo pulsante è «Correggi», con domande mancanti «Completa le schede»;
  - un'unità in pausa per le bocciate non mostra «Riprendi», che non farebbe nulla: l'azione è «Rigenera tutte», e il motivo compare una volta sola. La riga «X/T pronte» della scheda conta anche le domande «da verificare»;
  - prova: `test/pronta.py`, 17 controlli. Sulla build 21b03a3 ne falliscono 9; sulla nuova passano tutti. Tre attese di `v0642_codaquiz` e `v065_qualita` e due di `quiz_venti` controllavano proprio la regola vecchia («0/1 → completato», «niente Rigenera dopo 3 giri»): ora controllano la nuova, che è più severa.
- 2026-12-06 · Test Node in `tutti.sh`. 14 file `test/*.mjs` non giravano nella suite, e così:
  - `contratto.mjs` falliva 3 controlli dalla v0.75.1 (`LOTTO_DOMANDE` sta in app.js e il banco non la caricava): ora la legge dal sorgente;
  - `copertura.mjs` cercava «Ricalcola conserva gli avvisi» in `07-pianiai.ts`, ma dal 03/12 Ricalcola è in `07-adattapiano.ts:53`. Il comportamento era intatto: il test ora lo controlla lì.
  Restano fuori `analizza_indice` e `pilota-pagine`, che sono strumenti e non test.

## v0.79.0 — Accorgimento 4a · registro di calibrazione (06/12, «Procedi con merge, interventi 1-5 e scouting»)
- 2026-12-06 · Merge della v0.78.0 su main (f1b3563, fast-forward) con l'ok dell'utente, dopo la suite completa verde: 143 ok, 0 falliti, 1 saltato noto.
- 2026-12-06 · **4a, scelte consigliate dello scouting approvate** (`docs/scouting/2026-12-06-calibrazione-fsrs.md`): nessun archivio nuovo. Il registro di calibrazione è il log per elemento che l'app scrive già (opzione d). Si aggiunge solo ciò che non si può ricostruire:
  - **modo della carta** come 5° elemento del log (`[giorno, voto, –, secondi, 'gira'|'scelta'|'scrivi']`, `07-carte.ts`). Si registra il modo effettivo: «Scelta» con meno di 2 alternative ripiega su «Gira» e il log dice «gira». Le voci vecchie hanno 4 elementi e valgono come modo sconosciuto;
  - **tentativi dei quiz fino a 30** per domanda (`Neuro.MAX_LOG`, prima 10): le domande difficili restano rigiocabili;
  - il ripasso libero resta fuori dal log, come deciso il 28/11.
- 2026-12-06 · **Contratto di riproduzione** (lo usa 4b; lo protegge `test/calibrazione.py`):
  - nucleo FSRS-5 con i `W` di `07-fsrs.ts` (invariati dal blocco 3 del 26/11). Se `W` cambia, si scrive qui da che data, e il replay usa i pesi del periodo giusto;
  - giorni = date locali `AAAA-MM-GG`, distanza a giorni interi (mezzogiorno UTC). Lo stesso giorno vale t = 0;
  - carte e sezioni degli appunti: si applicano tutte le voci del log in ordine, comprese più voci nello stesso giorno;
  - sotto-step: voto 0 = solo esposto, e il voto vero successivo riparte da zero. La correzione dello stesso giorno sostituisce la voce;
  - concetti: una voce per giorno, perché gli esiti dello stesso giorno si sommano;
  - quiz «neuro»: il giorno è quello locale di `ts` (un tentativo alle 00:30 conta nel giorno nuovo), il voto è `votoCaso(caso(certezza, corretto))`, e d e s si arrotondano a 3 decimali dopo ogni passo;
  - si rigioca solo un log integro (meno voci del tetto). I record SM-2 migrati (`Fsrs.daSm2`) si escludono, oppure si valutano «come se FSRS fin dall'inizio»;
  - la scadenza (`due`) si ritrova solo con la ritenzione di quel giorno, che dipende dalla data d'esame di allora e non è nel log: 4b usa d e s (cioè R), non `due`;
  - per 4b: esito binario = voto > 1; si scartano i ripassi dello stesso giorno; per i quiz si corregge per il caso con k opzioni; per i concetti la R si confronta con giuste/totale di `ver`.
- 2026-12-06 · Prova: `test/calibrazione.py`, 15 controlli. Sulla v0.78.0 ne falliscono 8 (modo, tetto, replay dei quiz troncato a 10). Il replay di carte, appunti, sotto-step e concetti passa anche sulla v0.78.0: è la conferma che i dati per la calibrazione si accumulano dalla v0.7. Nota per l'accorgimento 2 (sync per record): `memoria.log` e `statq.confidenceLog` vanno uniti come unione ordinata delle voci, non con «vince l'ultimo».
- 2026-12-06 · **Allineamento R16, interventi 1–5** (approvati dall'utente; eseguiti da 3 subagenti in copie isolate, raggruppati per file per evitare conflitti; verificati e integrati dal coordinatore):
  - **1–2, errori detti in italiano con un solo traduttore.** `IA.leggibile(e, g?)` copre AI e Google (accesso, quota, 404, 5xx, tempo scaduto). `Drive.leggibile`, `Drive.avvisa` (pulsante «Accedi» o «Riprova») ed `erroreGC` lo riusano. Coperti quiz, spiegazioni, assistente, Piano intelligente, Crea quiz, appunti, editor, audio, PDF del libro, tabelle, importazione da Drive, selettore Drive, stato della sincronizzazione e carte. Il registro dei problemi tecnici conserva l'errore grezzo. Un 403 di quota non apre più il login. Restano in inglese gli errori JavaScript interni (si possono intercettare a parte, circa 30 B).
  - **3–4, ogni avviso toccabile ha un pulsante vero.** Un avviso con `alTocco` e senza azioni riceve «Apri». Dove «Apri» non basta il nome è esplicito: Aggiorna, Scrivi, Crea, Backup, ✨ Crea domande e carte. Tolti i testi «tocca qui» e «tocca per». Lo specchio di Google Calendar all'attivazione usa `erroreGC`. Lasciato: «Nessuna domanda ha superato i controlli… Riprova» in `07-aigen.ts`, perché servirebbe un comportamento nuovo (rilanciare la generazione).
  - **5 (U-113 parte M), una sola interfaccia per le chiavi.** `IA.campoChiave(p)` è una riga apribile per fornitore: campo con nome, «Incolla», «Salva» e «Prova» con aria-label, esito letto dal lettore di schermo, stessa validazione e stessi messaggi. Sostituisce `campoGroq`, `campoGemini` e le righe di `campoAltri`. All'apertura di Altro › Spiegazioni AI i pulsanti visibili passano da 6 a 4. Tutorial «chiaviai».
  - **Prove** (tutte rosse sulla v0.78.0): `r16_feedback` +31 controlli, `calcoli` +2, `r16_azioni` nuovo (20), `chiavi_uniche` nuovo; controlli aggiunti in `v049_versione`, `assistente` e `importadrive`.
  - **Peso:** app.js 309.806 B (+287 B dalla v0.78.0, margine 3.538 B). Il chunk `strumenti-quiz.js` è a 101.680 B su 102.400: restano circa 720 B. Il prossimo intervento su quel chunk sposta codice altrove prima di aggiungerne.
  - **Costo dei subagenti:** A 278 mila token in 23 minuti, B 174 mila in 12, C 234 mila in 17. Totale circa 686 mila token.

## v0.80.0 — Ondata 1 chiusa: R2, R6, R15 (06/12, «procedi con R2, R6 e R15»)
- 2026-12-06 · **Metodo**: R6, R15-a (CI e asserzioni) e R15-b (buchi E2E e infrastruttura) affidati a 3 subagenti in copie isolate, con patch e senza commit; R2 fatto dal coordinatore, che ha integrato e verificato tutto. Costo dei subagenti: R6 288.892 token (22 min), R15-b 287.223 (30 min), R15-a 331.735 (45 min).
- 2026-12-06 · **R2, un solo modale.** `modale(d, esc)` in `04-componenti.ts` su `<dialog>.showModal()` per foglio, dialogo e visore:
  - titolo `h2` con `aria-labelledby`; fuoco al titolo o ad `[autofocus]`; il fuoco torna dove era;
  - Esc gestito sul `keydown` (su Chromium il `preventDefault` del `cancel` non basta: al secondo il browser chiude lo stesso, misurato);
  - i modali stanno sempre nel `body`: un visore aperto da un foglio non sparisce quando il foglio si chiude;
  - menu, avvisi, fumetti e festa vanno su `radice()`, cioè sopra il modale in cima;
  - il visore va a schermo intero tramite `.visore-dentro`, perché un `<dialog>` non può andarci;
  - il nome accessibile viene dall'`h2`: un glifo trasformato in icona (▶) non si legge più. I test cercano «Studia ora».
- 2026-12-06 · **R2, tastiera e pulizia**: `tastiMenu()` per tendina e tocco lungo (U-023). Dopo un ridisegno a menu aperto, Esc riporta il fuoco al pulsante nuovo (difetto trovato nella prova in Chromium). Ascoltatori legati al `segnale` della chiusura e intervallo del Timer solo con un timer attivo (U-157). Il «no» a «Salvare su Drive?» vale finché l'appunto non cambia (U-091). Testate «Chiudi»/«Annulla» coerenti (U-150). Tocco lungo su Biblioteca (U-141). Ordine DOM header → main → nav (U-174).
- 2026-12-06 · **R6, difesa sui contenuti**:
  - l'app non parte dentro un iframe di un altro sito; GitHub Pages non permette `frame-ancestors`, quindi la difesa è in JS (`00-cornice.ts`);
  - la CSP ammette jsDelivr solo per i percorsi di Tesseract 5.1.1, con SRI sullo script;
  - `Drive.firma` sostituisce `tokenValido` esposto; `urlSicuro` filtra i link importati e sincronizzati; `svgSicuro` toglie `<style>`;
  - chiavi AI in campi password; «Strict Privacy» funziona;
  - **titoli su ntfy spenti di base** (`ntfyTitoli`): le notifiche dicono «Promemoria». Da confermare con l'utente.
  - Prova: `test/r6_contenuti.py`, 24 FAIL sulla v0.79.0 → 0.
- 2026-12-06 · **R15, test che bloccano**:
  - `tutti.sh` esce con codice d'errore e si divide in gruppi (`GRUPPO=k/N`, bilanciati con `test/durate-ci.txt`);
  - la CI ha 4 gruppi E2E con la rete esterna chiusa; il deploy parte solo dopo il verde; WebKit gira come prova di fumo non bloccante (accorgimento 1);
  - `test/cricchetti.mjs` legge i tetti da `CONSTRAINTS.md`; `test/cricchetto_attese.py` impedisce nuove attese fisse (570);
  - `test/comune.py` dà porta libera, rete chiusa e ruolo; `?ruolo=ospite` toglie il proprietario locale;
  - asserzioni sempre vere rese esatte con prova di mutazione. Una ha scoperto un difetto vero, corretto: `Carte.coda` lasciava due carte dello stesso mazzo in fondo;
  - `prestazioni.py` misura a mediana: con carico, rossi falsi da 4 giri su 6 a 0 su 6;
  - `test/a11y.py` misura i colori calcolati a 360 px: 92 testi sotto AA (cricchetto, scende soltanto), 0 bersagli piccoli.
- 2026-12-06 · **Correzioni dopo la prima suite completa** (148 ok, 5 rossi, 1 saltato noto):
  - `gemello()`: alla chiusura di modale, tendina e tocco lungo il fuoco va al pulsante nuovo uguale, se un ridisegno ha sostituito quello di partenza (r2_modali era rosso solo sotto carico: ora la prova è deterministica);
  - le pillole (registrazione audio, «sto lavorando», assistente, coda quiz in sottofondo) nascono su `radice()` e `modale()` le porta con sé: con un modale aperto erano sotto il top layer, invisibili e non toccabili (calcoli);
  - il pannello Libro del quiz cerca `.visore-corpo` dentro `.visore-dentro` (quiz_libro), anche nel CSS;
  - quiz_ambiente e mappa_pagine: selettori sul dialogo giusto, perché anche il visore del quiz è un `<dialog>`;
  - v052_multidominio (rosso solo nel secondo giro): il test leggeva il nome della materia prima che i pacchetti fossero importati; ora aspetta `Studio.pkStep()`, come appunti e aigen.
- 2026-12-06 · **Workflow non valido, causa trovata**: GitHub confronta le chiavi di `env` senza distinguere maiuscole e minuscole, quindi `https_proxy` e `HTTPS_PROXY` erano la stessa chiave e il file veniva scartato (esecuzione fallita con 0 job a ogni push). Trovata per bisezione: un workflow valido con `on: push: branches: [main]` non crea esecuzioni sugli altri rami. Restano le sole chiavi minuscole, che Chromium e Python leggono. Il job deploy ha `if: github.ref == 'refs/heads/main'`: «Run workflow» su un ramo fa i test senza pubblicare.
- 2026-12-06 · **Pesi**: app.js 311.944 B gzip su 313.344 (v0.79.0: 309.806; +2.138). quiz-sessione.js 12.236 su 12.288. biblioteca-pagina.js 8.156 su 8.192: la logica della vista dal tocco lungo è in app.js.
- 2026-12-06 · **Aperte per l'utente**:
  - `any` 442 contro il cricchetto approvato di 406: il controllo blocca a 442;
  - U-129 (serve l'email in chiaro per il sale);
  - U-043 (ospitare l'OCR, 10–15 MB);
  - U-127 (bloccare le immagini esterne delle carte);
  - U-040 (`unsafe-inline`);
  - K-12 (rovesciare il default dopo le fixture);
  - ricarica a metà scrittura di un appunto che perde l'ultima frase (non corretto);
  - primo giro vero della CI (a mano sul ramo, circa 75 minuti-runner, oppure al merge su main).

## v0.80.1 — interventi di allineamento 1-3 e decisioni scelte da Claude (06/12, «ti approvo l'1,2,3; per le decisioni scegli tu le più utili subito»)
- 2026-12-06 · **Scelta delle decisioni delegate.** Subito: il bug che perde un appunto alla ricarica (perdita di dati), `svgSicuro` senza aggiramenti (sicurezza, costa poco), la regola della cassetta in R05, poi la CI sul ramo e, se verde, il merge. Rimandati come rifinitura o lavori grandi: `any` 442, U-129, U-043, U-127, U-040, K-12 con le fixture. U-128: i titoli ntfy restano spenti di base (privacy).
- 2026-12-06 · **Appunto perso alla ricarica.** Riprodotto con una ricarica vera: 6 giri su 6 perdevano l'appunto intero, non solo l'ultima frase. `pagehide` salvava già (U-006), ma la transazione IndexedDB partita mentre la pagina si scarica non arriva a `oncomplete`. Ora `Stato` conta le scritture non confermate (`sospesi`) e, mentre si esce (`pagehide` o app in background), le mette anche nella copia d'emergenza in localStorage, che è sincrona; `carica()` la riassorbe già (U-004) solo se più recente di IndexedDB. Prova: `test/appunto_ricarica.py` (rosso 6/6 prima, verde dopo).
- 2026-12-06 · **Allineamento 1-2, Esc.** Nel visore Esc chiude prima lo zoom dell'immagine del quiz e il tutto schermo della mano (con `zonaMano.esc` = `history.back()`, come il tasto Indietro), poi il visore. Prima Esc non faceva nulla. Due controlli nuovi in `r2_modali` (rossi senza la correzione).
- 2026-12-06 · **`svgSicuro`.** La revisione di sicurezza aveva notato (confidenza 3/10) che un escape CSS (`u\72 l(`) o `image-set()` aggiravano il controllo testuale su `url(`: un SVG importato poteva far partire una richiesta esterna (niente script). Ora esce ogni attributo con `\` o con `image(`, `image-set(`, `cross-fade(`, `element(`, `src(`. Gli stili innocui (`fill`, `stroke`, `rgb()`) restano. Due controlli nuovi in `r6_contenuti`.
- 2026-12-06 · **Allineamento 3, test su `comune.py`.** Migrazione meccanica (script, nessun test cambiato nello scopo): 119 file usano `servi()` al posto di 3-5 righe di server copiate; 5 restano a parte perché hanno un server su misura (`e1_rotazione`, `formati_esame`, `prova_chiave`, `servi`, `v057_bp6`). Ora 132 file di test su 142 (più `comune.py`) usano `comune`.
- 2026-12-06 · **Regola della cassetta degli attrezzi** scritta in R05 su Drive (nuova copia, vecchia in `_archivio`, riga «da riportare sul PC» in R00).
- 2026-12-06 · **Pesi**: app.js 312.316 B su 313.344 (+372 rispetto alla v0.80.0).
- 2026-12-06 · **Primo giro vero della CI su GitHub** (3 esecuzioni a mano sul ramo, deploy saltato dalla guardia). Rossi trovati, tutti assenti in locale:
  - gare nei test, corrette: `aiuti` (misura a metà dell'animazione d'entrata), `v057_bp6` (ramo che girava solo in CI con un testo vecchio), `quizsessione` (riprendi() prima del caricamento dopo la ricarica), `r6_contenuti` (nome `servi` in conflitto dopo la migrazione), `appunto_ricarica` (mancava «TUTTO OK»);
  - **`calcoli` resta rosso solo in CI**: il tocco fuori dal menu della barra dell'appunto cade su `.visore-corpo` ma il menu non si chiude. Non riprodotto in locale (neanche con il salvataggio automatico a menu aperto). Aperto.
  - **WebKit (iPad), fumo non bloccante, 6 ok su 8**: «mese mostra la serie» era una gara del test (ora 5 di 5); **AbortError «Old view transition aborted by new view transition»** era un difetto vero (promessa `ready` non gestita, finiva nel registro errori): corretto in `transizione()`; **dall'agenda il foglio dell'evento non si apre** dopo aver eliminato un'occorrenza (nessun dialog aperto, 8 voci): causa non trovata, aperto. Serve una prova sull'iPad vero o un altro giro con più diagnosi.
  - `tutti.sh` ha `DETTAGLI=n` (ultime righe dei test rossi nel log): gli artefatti con le schermate non si scaricano dalla sessione cloud (host bloccato).
- 2026-12-06 · **Merge su main non fatto**: la CI su Chromium non è ancora tutta verde (`calcoli`) e su WebKit resta un comportamento non spiegato in un flusso del calendario.


## v0.80.2 — agenda che si allunga scorrendo, «Elimina» sempre in vista (06/12, segnalazione dall'iPad)
- 2026-12-06 · **Agenda a blocchi**: prima mostrava una finestra fissa di 60 giorni (scorrendo non arrivava altro). Ora una sentinella con `IntersectionObserver` (600 px d'anticipo) aggiunge blocchi da 60 giorni fino a **2 anni** (730), poi un messaggio dice fin dove arriva e rimanda a › o al Mese. Il pulsante «Mostra i giorni successivi» nella sentinella serve a tastiera e lettori di schermo. I giorni caricati restano in memoria finché non cambia il giorno di partenza: un salvataggio ridisegna senza accorciare l'agenda né perdere lo scorrimento. Tetto scelto perché le ricorrenze senza fine non hanno un «ultimo evento» da cui fermarsi.
- 2026-12-06 · **«Elimina» nel piede fisso del foglio** (`.foglio-piede`), non più in fondo al corpo: misurato prima a y=1063–1220 su schermi alti 820–1180 px (fuori schermo su telefono 390×844, iPad orizzontale 1180×820 e, con un evento ricorrente, anche iPad verticale 820×1180). Vale per tutti i 10 fogli con `elimina` (un'unica interfaccia).
- Test: `test/agenda_elimina.py` (8 FAIL sulla v0.80.1 → 0): agenda fino a +400 giorni, messaggio di fine, giorni che restano dopo un ridisegno, ripartenza cambiando data, «Elimina» visibile e non coperto a 3 misure, percorso Elimina › Solo questo evento › altra voce (il rosso WebKit della CI, verde in Chromium).
- app.js 312.911 B (+550) su 313.344.
- 2026-12-06 · **`calcoli` rosso solo in CI, causa trovata**: la tendina registrava l'ascoltatore «tocco fuori» con `setTimeout(0)`; sotto carico (runner a 2 core) il tocco arrivava prima del timer e il menu restava aperto. Il timer non serviva: il `pointerdown` che apre il menu precede sempre il `click`, quindi non può essere catturato. Ora l'ascoltatore si registra subito. Controllo deterministico in `calcoli.py` (apertura e tocco fuori nello stesso istante): rosso prima, verde dopo.
- 2026-12-06 · **Agenda in CI (Chromium e WebKit) non si allungava** con il solo `IntersectionObserver` (in locale sì): aggiunto un ripiego sullo scorrimento (ascoltatore in cattura, passivo, un controllo per fotogramma) e un controllo dopo ogni blocco caricato al posto del trucco «unobserve/observe». Nuovo controllo in `agenda_elimina`: con `IntersectionObserver` cancellato l'agenda arriva comunque a +200 giorni. app.js 313.026 B su 313.344 (margine 318 B).
- 2026-12-06 · `chiavi_uniche`: i «Prova» del foglio guida partono nello stesso istante (la guida si chiude 400 ms dopo il primo salvataggio; uno per volta, sotto carico, l'ultimo non trovava più il foglio). Gara del test, non dell'app.
- 2026-12-06 · **Nuova regola ⭐ dei tasti multifunzione** (utente): in `AGENTS.md` e su Drive (R02, R03, indice R00).
- 2026-12-06 · **Scorrimento a scatti nei piani (segnalazione dall'iPad)**: `content-visibility: auto` su `.voce-lista`/`.nota-tessera` (e sulle card del Registro errori) faceva saltare il contenuto a ogni ridisegno: le voci ricreate sopra lo schermo tornavano alla stima di 88 px (480 px le card). Misurato senza scroll anchoring (come Safari): −2202 px nel piano, +736 px nell'agenda; 0 px senza la regola. I ridisegni arrivano proprio mentre si scorre (salvataggi in sottofondo: quiz in creazione, sync). Tolta la regola; `prestazioni`, `v057_bp6`, `cerca_studio` restano verdi. Nuovo `test/scorrimento_ridisegno.py` (anche nel job WebKit). Probabile anche causa del tocco che in WebKit «mancava» la voce dell'agenda (posizione cambiata tra misura e tocco).

- 2026-12-06 · **Quiz da 14 fermo a 8 (segnalazione dell'utente), causa trovata e riprodotta** (`test/quiz_completamenti.py`, 4 FAIL → 0): un quiz 8 multiple + 6 completamenti si genera a lotti; quando un lotto di soli completamenti non ne faceva passare nessuno ai controlli locali, `crea()` lanciava «Nessuna domanda ha superato i controlli», errore non transitorio → tutta la generazione in pausa a 8/14. Tre correzioni nel chunk `quiz-cervello.js`: (1) in un lotto della coda zero pronte non ferma più tutto, si prosegue fino a `maxLotti`; (2) lo spazio dei completamenti scritto «…», «[…]» o «____» viene riportato a «……» e «a» come testo singolo diventa un elenco (prima scartati come «manca lo spazio» / «mancano le risposte»); (3) dopo 2 lotti di completamenti senza nessuna pronta, i completamenti mancanti diventano multiple, così il quiz arriva al numero chiesto. Ipotesi sulla causa reale nell'app: il modello scrive lo spazio diversamente da «……» (non verificato sui log dell'utente: il registro locale in Altro lo direbbe).
- 2026-12-06 · **Tasti multifunzione, interventi 1–6** (regola ⭐, ordine dell'utente 1, 2, 4, 3, 5, 6), tutti con `lungo()` e voci in `MenuLungo`: voce evento (Modifica · Duplica · Elimina…), voce promemoria (Segna fatto · Rimanda a domani · Modifica · Elimina…), «+» Nuovo (Evento · Promemoria · Nota · Appunto, la stessa lista del tocco normale: `apriNuovo` ora la riusa, una sola lista; spento in Studio, dove il «+» è Crea), libro in Biblioteca (Leggi · Indice · Preferiti · Nel cestino… con conferma; «Apri» è il tocco normale), appunto in vista elenco (stesse voci della griglia, una funzione sola), giorno del mese (Apri il giorno · Agenda da qui · Nuovo evento · Nuovo promemoria). Le eliminazioni passano dalle stesse funzioni dell'editor (`eliminaEvento`, `eliminaTask`), con conferma. 6 voci tutorial «Tieni premuto…» in `ELENCO` (in coda, per non cambiare la sequenza fissata di Oggi). Test `test/tasti_lunghi.py` (anche nel job WebKit).
- 2026-12-06 · Precisazione sul lotto vuoto (rosso di `test/assistente.py`, che resta com'era): prosegue solo se il modello ha scritto domande poi scartate dai controlli; se non ne scrive nessuna, resta la pausa «Nessuna domanda…» con «Riprendi generazione» (un quiz troncato in silenzio sarebbe peggio).
- 2026-12-06 · Tocco lungo, due difetti trovati nelle verifiche: (1) WebKit/Safari non trasforma Maiusc+F10 in `contextmenu` (rosso nel job WebKit): `lungo()` gestisce anche il tasto; (2) su iPad, con un ridisegno a dito premuto il pulsante si staccava e il menu finiva in alto a sinistra (y 8 invece di 513): la posizione viene dal pulsante nuovo uguale (`gemello`). Entrambi con prova in `tasti_lunghi` (rossa prima, verde dopo).
- Peso: app.js 313.287 B su 313.344 (57 B di margine); recuperati ~250 B spostando `giustaR`/`linkFonte` (usati solo dal cervello dei quiz) nel chunk `quiz-cervello.js` (10,9 KB su 12).
- `biblioteca-pagina.js` era già a 8.177 B sul tetto di 8.192: con il menu del libro saliva a 8.361 (rosso di `prestazioni` in CI, non lanciato in locale prima del push: errore mio). Riportato a 8.134 spostando `usiLibro` (funzione pura) in `biblioteca-ui.js` (5,2 KB su 6) e riusando `cestinaLibri` per il singolo libro. Tetti invariati.

## v0.80.3 — tocco prolungato sui quiz creati (06/12 sera, allineamento ⭐ tasti multifunzione, intervento 1 confermato dall'utente)

- **«I miei quiz»**: ogni riga ha le scorciatoie Esporta quiz · Rinomina · Elimina… (rossa, in fondo, con conferma). Le stesse voci sono nel ⋯ visibile accanto alla riga: prima di oggi un quiz creato non si poteva né rinominare né eliminare da nessuna parte, e il tocco prolungato non può essere l'unica via (regola ⭐). Una sola lista di voci (`menu(r)`) serve tocco prolungato e ⋯.
- **Rinomina** salva sul record fresco (`Stato.prendi`), mai su quello disegnato: le domande arrivate nel frattempo non si perdono. Con una generazione in corso (`ripresa`) avvisa e non tocca il quiz: rinominare cambia `updatedAt` e la generazione si fermerebbe con «Il quiz è cambiato». **Elimina** è sempre possibile: il runner della coda annulla i lavori dei quiz eliminati e `crea()` rifiuta un quiz eliminato.
- **Peso**: l'elenco è passato da `CreaQuiz.elenco` (app.js) al chunk `crea.js` (`Crea.quizCreati`, caricato al tocco). app.js 313.287 → 312.973 B (margine 371 B), crea.js 2.877 su 4.096. «1 domande» → «1 domanda».
- **Subagente scartato**: la proposta di togliere `allocaGiornata` (~900 B) non regge, perché la suite Node la usa 5 volte e la funzione è legata alla decisione D19 ancora aperta (collegare il questionario del piano AI o rimuoverlo).
- Test: `tasti_lunghi` sezione 7 (9 controlli: voci, ⋯ uguale, Rinomina, blocco in generazione, Elimina con conferma, tocco normale invariato); tutorial `lungoquiz` in aiuti.

## v0.80.4 — tocco prolungato su note, risultati di Cerca ed esami (06/12 notte, allineamento ⭐ interventi 2–4, «procedi … anche con gli interventi verificando il 4»)

- **Note** (elenco Note e Cerca): Elimina… e, per la nota di un giorno, «Apri il giorno». Nessuna voce inventata: la nota non ha altre azioni. `eliminaNota` è condivisa da editor e menu.
- **Cerca, eventi**: Modifica · Duplica · Elimina… sull'evento intero, come il tocco normale. Su una serie «Elimina» toglie la serie, senza «Solo questo evento», perché un risultato di ricerca non è un'occorrenza. `MenuLungo.evento(ev, o?)`: senza occorrenza lavora sull'evento.
- **Esami, verifica del 4**: in Oggi la riga dell'esame aveva già il tocco prolungato, ma con voci generiche. La lista in Studio › Esami non lo aveva: il riferimento «esami in Oggi» del 06/12 era sbagliato. Ora `MenuLungo.esame(e)` aggiunge «Modifica l'esame» (non in Studio, dove è il tocco normale) ed Elimina… (`eliminaEsame`, condivisa con l'editor). Gli esami ricavati dai piani non sono record e non hanno Modifica né Elimina: `esamiNoti()` porta ora l'`id` dei record.
- Peso: app.js 312.973 → 313.134 B (margine 210 B); aiuti.js 4.749 su 5.120 (3 tutorial: lungonota, lungocerca, lungoesame).
- Test `tasti_lunghi`: sezioni 8–10 (16 controlli). La sezione 7 ora aspetta il quiz aperto prima di Esc: sotto carico Esc arrivava prima del visore e andava perso.

## v0.81.0 — profilo di studio a schede, solo domande con prove che cambiano il piano (06/12 notte, D19)

Scouting in `docs/scouting/2026-12-06-questionario-piano.md`. L'utente ha scelto: rMEQ a 5 domande, togliere le domande senza prove, questionario al primo piano e poi «Modifica».
- **Diagnosi**: delle 6 + 3 domande, 2 avevano effetto solo in parte (pausa e sonno), 7 nessuno. Il cronotipo andava solo in `allocaGiornata`, che il piano vero non chiama. `v.pesi` non era mai letto. Le «🎯 3 domande» costavano una chiamata AI senza effetto.
- **Domande nuove (7)**: rMEQ (Adan & Almirall 1991) con 5 domande → mattutino (≥ 18), intermedio (12–17), serotino (≤ 11); risposte incomplete → intermedio. Poi ore di sonno (< 6, 6–7, 7–9, > 9) e pausa preferita (30, 45, un'ora o più).
- **Tolte**: età (il tetto < 16 non ha prove); canale preferito (stili di apprendimento, Pashler 2008 [A]); reazione agli errori (esempi svolti o problemi dipendono da quanto sai già, expertise reversal [B]: ora li decide il «livello di partenza»); pesi e calibrazione AI.
- **Cosa cambia nel piano vero** (`compilaTimelineNeuro`):
  - blocchi ≤ pausa preferita (sempre ≤ 50′), con pausa di 5′ dopo 30′ e 10′ altrimenti;
  - inizio del giorno spostato dentro la finestra per sovrapporsi alle fasce del cronotipo, solo se il carico ci sta tutto (sposta, non toglie);
  - nella fascia prima L1/L3, fuori prima L2/L4;
  - sonno < 6 h → livello ≤ 2, con l'avviso riscritto senza promesse («scelta prudente», ≥ 7 h);
  - L3 con indicazione «esempi svolti» se si parte da zero, «subito problemi» per il raffinamento.
- **Misure** (suite Node, stessi piani e ore): quota dei minuti analitici nelle fasce serali per il piano serotino contro il mattutino, 71% vs 0% (finestra 8–20), 51% vs 28% (15–19), 79% vs 14% (14–20). Ore di studio identiche. L'effetto atteso sul rendimento resta piccolo (Chauhan 2025 [A]).
- **Interfaccia**:
  - chunk `profilo-studio.js` (2,8 KB), una domanda per schermata, card ≥ 52 px con emoji, puntini di avanzamento, «Perché te lo chiedo», «Non so» (valore prudente), «Salta», riepilogo a chip modificabili e «Così cambia il tuo piano»;
  - il tocco sceglie e va avanti; da tastiera le frecce scelgono soltanto (Invio o «Avanti»);
  - si apre da solo al primo «Crea»; poi riga «Profilo: … · Modifica» nel modulo, in «Ore e livello» e in Altro › Studio e AI. Tutorial `profilo`.
- **Allineamento ⭐** (confermati A e B):
  - A: «Ricalcola» usa il profilo attuale;
  - B: il timer prende blocco e pausa dal profilo; tolte da Altro le righe doppione «Sessione di studio 25» e «Pausa 5».
  - Non fatti: C (`allocaGiornata` resta, usata solo dai test) e D (calo di dopo pranzo per cronotipo, prove deboli).
- **Test cambiati perché cambia la specifica**, non per allentarli:
  - suite Node: età < 16 ora senza tetto, 7 domande, niente pesi/calibrazione, cronotipi a 3 classi, pausa 30/45/60 al posto di 35/55/80/100;
  - `quiz_piano` e `r16_feedback`: precondizione «profilo già compilato»;
  - `versatile`: timer 30 + 5 dal profilo invece di 25 + 5.
  - Nuovi: 3 test Node D19 e l'E2E `profilo_studio` (37 controlli).
- Peso: app.js 313.134 → 310.650 B (−2.484 B: tolti selettori, calibrazione AI e pesi); profilo-studio.js 2.819 su 4.096; piano-adatta.js 4.701.

**Correzioni dopo il primo giro di CI (4 rossi, 06/12 notte):**
- Il questionario si apre **dopo** i controlli dei campi (materia, data, giorni): prima rispondevi a 7 domande e poi leggevi «Scegli la data». Controllo nuovo in `profilo_studio` (1b). `v0586_vicoli` prova il wizard con il profilo già salvato (il questionario ha il suo test).
- `metriche_css`: raggio letterale 4px → `var(--r-xs)`.
- `cricchetto_attese`: l'attesa fissa di 400 ms in `profilo_studio` è diventata un orologio finto (`clock.run_for`); prova di mutazione (le frecce che vanno avanti) → il test diventa rosso.
- `inventario`: tolte dal riferimento solo le 2 voci volute («Sessione di studio», «Pausa»); `--aggiorna` in locale avrebbe aggiunto ~100 voci dei dati del programma di questo container.
- `r16_feedback` U-067 (rosso casuale, 2/8 sul ramo, 0/5 su main): prima di «Annulla» ci sono da 16 a oltre 60 fermate di Tab, perché Oggi si disegna a pezzi; il tetto fisso era 60 e l'avviso di prova durava 8 s. Tetto 300 (solo contro i cicli infiniti) e avviso di 60 s: 0 rossi su 10.

## v0.81.1 — timer con la durata vera, `matrice` con attesa sul riempimento (06/12/2026 notte)

- **Timer** (`src/07-extra.ts` `avvia`): l'avviso «▶ Timer avviato: N minuti» mostra la durata con cui il timer parte davvero (prima mostrava sempre quella del profilo, anche con 20′ scelti da «Studia ora»). Stesso difetto nel tocco prolungato su uno step (`src/08-lungo.ts:102`): «25 min» scritto fisso → durata del profilo. Test `profilo_studio` 12b e 12c, rossi con il codice vecchio (prova di mutazione).
- **`matrice`** (2 rossi su ~22 giri di CI, sempre a 10 s, di solito 1–2 s). Escluso con prove: CPU lenta (0/12 con rallentamento 6–20×), schede richiuse da un ridisegno (le riapre `src/09-main.ts:199-205`), errore dello script Google (ignorato da `Drive.precarica`). Causa non trovata. Il test ora tocca la scheda a sezione completa, aspetta la fine vera del riempimento (righe o stato senza «⏳», fino a 20 s) e, se fallisce, stampa scheda aperta/matrice avviata/testo di stato; prova di mutazione: con la banca bloccata è rosso dopo ~20 s con lo stato «⏳ Carico le domande della scheda…».
- Scartata una modifica all'app (ricordare le schede aperte in Padronanza): era un doppione del meccanismo di `09-main.ts`.

## v0.82.0 — profilo, interventi C e D (06/12/2026 notte)

Richiesta dell'utente: «fai gli interventi C e D del profilo» (scartati in v0.81.0).

- **D: calo di dopo pranzo per cronotipo.** 12:30–14:30 mattutino, 13–15 intermedio e senza profilo (come prima), 13:30–15:30 serotino. Prove: il calo è circadiano e capita anche senza pranzo (Monk 2005, rassegna [C]; modello di Bes, Jobert e Schulz 2009 [B]); la fase tra mattutini e serotini estremi differisce di 2–3 h [C]; **nessuno studio misura l'orario del calo per cronotipo [?]**. Per questo lo spostamento è prudente, 30′: le classi rMEQ comprendono anche i tipi moderati. Nel calo restano solo flashcard e cue Cornell, mai L1/L3. Il riepilogo del questionario mostra la fascia («Così cambia il tuo piano»).
- **C: via `allocaGiornata`** (con `INIZIO_GIORNATA`, `SlotGiornata`, `TipoSlot`): il piano non la chiamava. I suoi test ora girano sul piano vero (`creaPiano`): tetto analitico ≤ 230′/giorno con un programma di 12 unità da 6 h, offloading oltre il tetto, mai oltre le 21:30, blocchi ≤ pausa preferita, pausa dopo ogni blocco, sonno < 6 h → livello 2 con blocchi da 30 e pause da 5. Prove di mutazione: senza D, senza tetto, senza pause → i test nuovi diventano rossi.
- **Regole che esistevano solo in `allocaGiornata`, quindi mai applicate al piano vero, e che ora spariscono con i loro test:** «dalle 20:30 solo consolidamento» ed «esempi svolti nei primi 2 giorni». La seconda nel piano vero c'è in altra forma (L3 da zero con esempi svolti, da v0.81.0, test «D19 piano vero»). La prima è da decidere a parte, se serve.
- Limite noto: la voce «flashcard nel calo» nasce solo se il blocco precedente finisce dentro la fascia; se finisce poco prima, lo studio riprende alla fine del calo e il buco resta vuoto (comportamento già presente con 13–15).

## v0.82.1 — CI di main rossa il 07/12: test legati alla data e corsa del pilota delle carte (07/12/2026)

Il merge della v0.82.0 su main (stesso commit verde sul ramo il 06/12) è uscito rosso il 07/12: `carte_pilota` (E2E 3/4 e WebKit), `finequiz` e `v065_ecosistema` (E2E 2/4). Pubblicazione saltata: online restava la 0.81.1.

- **Causa 1, la data.** Nei dati di esempio c'è il «Primo appello semestre filtro» del 10/12/2026. Dal 07/12 mancano 3 giorni: `modalitaEsame()` vale 3 e `Carte.nuovePerGiorno()` dà 0 carte nuove (regola voluta). I tre test creavano carte nuove e le volevano ripassare subito. Prova: la stessa build cade il 07/12 e passa con l'orologio al 06/12; cade allo stesso modo anche la v0.81.1. Correzione: nei tre test `modoEsame: 'no'`, con il motivo scritto accanto (non provano quella regola).
- **Causa 2, la corsa.** `oggi-pilota.js` aggancia il pilota delle carte con un MutationObserver sul body creato al primo disegno: un ripasso aperto mentre il modulo arrivava era già nel body e restava senza pilota. Il test aspettava `typeof OggiPilota` (definito prima del disegno), quindi poteva cadere nella finestra. Correzione: all'avvio dell'osservatore si passano anche i figli già presenti del body. Test deterministico nuovo in `carte_pilota` (modulo tenuto fermo con `route`, ripasso aperto, modulo rilasciato), rosso senza la correzione (prova di mutazione); il percorso normale ora aspetta `.pagina.og-pilota`.
- **Deciso dall'utente (07/12: «sì, ignora quel limite»).** Negli ultimi 3 giorni prima di un esame «🃏 Ripassale ora» a fine quiz rispondeva «Nessuna carta da ripassare oggi. 🎉» anche con le carte appena create dagli errori. Ora `Carte.coda(ids, giorno, richiesta = true)` salta lo zero della modalità esame (resta il tetto normale di carte nuove al giorno); la coda automatica (Oggi, Studia ora, mazzi) lo mantiene. Controllo in `finequiz`: esame fra 2 giorni, coda automatica vuota, «Ripassale ora» apre la carta; rosso senza la correzione.
- **Allineamento (07/12, approvato dall'utente: «aggiungili entrambi»).** Un solo meccanismo: `avviaCarte(ids, titolo, { richiesta: true })`. Lo usano «🃏 Ripassale ora» (fine quiz), «🃏 Ripassa gli errori come flashcard» (Errori, `07-domande.ts:92`) e «🃏 Ripassa le sue carte» dell'appunto, sia dal menu ⋯ dell'editor (`07-appunti.ts:270`) sia dal tocco lungo nella lista (`07-appunti.ts:393`): è la stessa azione con la stessa etichetta, quindi deve comportarsi allo stesso modo. Restano con la regola della modalità esame: tutti i mazzi, singolo mazzo, flashcard dello step, «Carte dagli appunti», Studia ora e la coda di Oggi. Test nuovo `carte_richiesta` (data fissa 08/12, esame di esempio fra 2 giorni): rosso per ciascun pulsante se gli si toglie `richiesta`.

## v0.83.0 — decisioni dell'utente sui punti in sospeso dell'Ondata 1 (07/12/2026)

Risposta dell'utente: approvati K-12 con le fixture, il cricchetto `any` 442, U-129, U-043 (OCR ospitato), U-040 (CSP senza `'unsafe-inline'` e clickjacking), la regola «la sera solo consolidamento». WebKit dal PC: rimandato (l'utente è fuori casa).

- **`any` 442**: diventa il cricchetto approvato (CONSTRAINTS.md), può solo scendere.
- **U-129**: `hashEmail` = SHA-256 con sale `imc-account-v1|` e 2.000 iterazioni, ricordato per indirizzo. 10.000 iterazioni costavano 94 ms la prima volta (compito lungo all'avvio), 2.000 circa 19 ms: un tentativo di indovinare costa comunque 2.001 SHA-256 invece di 1. L'hash vecchio n.1 corrispondeva all'account proprietario di Drive (verificato in locale, nessun indirizzo nel repository): rigenerato. Il n.2 (secondo account) non corrisponde a nessun indirizzo noto: resta in `HASH_AMMESSI_SENZA_SALE` finché l'utente non dà l'indirizzo. Controllo nuovo in `r6_contenuti` con un indirizzo di prova; i 5 test che entrano come proprietario passano.
- **«La sera solo consolidamento»: non implementata, rimessa all'utente.** Le prove disponibili vanno in senso contrario: imparare poco prima di dormire si ricorda meglio che imparare al mattino (Gais, Lucas & Born 2006, Learn Mem 13:259) [B]; imparare la sera e ripassare la mattina dopo dimezza i ripassi necessari e migliora il ricordo a 6 mesi (Mazza et al. 2016, Psychol Sci 27:1321) [B]. Vietare il materiale nuovo dopo le 20:30 toglierebbe proprio quella finestra.

### U-020 (R3, Ondata 2): il salvataggio non ruba più fuoco e testo a chi scrive

Cause (dalla scheda R3): ogni `Stato.salva` chiamava `disegna()`, che ricostruisce la pagina. Due effetti misurati con `test/r3_ridisegno.py` sulla v0.83.0 prima della correzione: 1) nei tre campi che salvano con Invio (promemoria veloce di Oggi, campo rapido di Promemoria, nuova categoria) il secondo Invio dato subito dopo il primo andava perso o doppiato, perché il campo non si svuotava prima del ridisegno; 2) un salvataggio in sottofondo (sync, timer) mentre si scrive la nota del giorno sostituiva la textarea sotto le dita.

Decisione:
- `invioSalva(fn)` in `src/01-util.ts`: svuota il campo **prima** di salvare, poi chiama `fn(testo)`. Un solo gestore per i tre campi, niente doppioni.
- `disegnaDaDati()` in `src/09-main.ts` al posto di `disegna()` per `Stato.ascolta` e `Drive.ascolta`: se l'utente sta scrivendo in un campo di testo dentro `<main>` (ultimo tasto da meno di `PAUSA_SCRITTURA` = 1.200 ms) il ridisegno aspetta la pausa; poi `ricordaFuoco`/`ripristinaFuoco` rimettono testo e fuoco. La navigazione e i tocchi chiamano ancora `disegna()` subito.
- Prove di mutazione: senza lo svuotamento 3 FAIL; con `Stato.ascolta(disegna)` FAIL sulla nota. Con la correzione 3/3.
- **Correzione dopo la CI del ramo (run 47792769630, gruppo 4 e WebKit rossi su `e2e` «promemoria in Inbox» e `set_pilota` «+ Nuova categoria»)**: il rinvio scattava anche dopo Invio, perché l'ultimo tasto era recente, e la voce nuova compariva 1,2 s dopo. Regressione vera, non test fragile. Ora `staScrivendo()` vale solo se il campo contiene ancora testo: `invioSalva` lo svuota, quindi dopo Invio il ridisegno è immediato. Mutazione: senza il controllo sul campo vuoto `e2e` torna rosso in locale.
- Prestazioni (`test/prestazioni.py`, 4.655 record): Oggi 95 ms, Agenda 170 ms, salvataggio su Oggi 34 ms di mediana, tutto sotto i tetti.

Resta aperto (U-020 🟡): il ridisegno completo resta il meccanismo; l'INP > 200 ms e l'Agenda da 60 giorni non sono ancora misurati con un INP vero (serve una traccia di interazione, non i tempi di `disegna`). Allineamento (gli altri campi che reagiscono a Invio):
| Campo | Salva nello Stato | Esito |
|---|---|---|
| Campo rapido ✨ `src/07-rapido.ts:140` | sì (`creaDaRapido`) | ✅ già protetto da `bozzaRapido` (05/12) e ora dal rinvio del ridisegno |
| Voce di checklist nell'editor `src/05-editor.ts:83` | no (lista locale del modale) | ✅ |
| Campo di `chiedi()` `src/04-componenti.ts:144`, ricerca nel Lettore `src/su-richiesta/07-lettore.ts:78`, calcolatrice `src/07-calcolo.ts:95`, profilo `src/su-richiesta/07-profilostudio.ts:55`, quiz `src/07-quizapp.ts:652` | no | ✅ |

Nessun secondo meccanismo: `invioSalva` è l'unico gestore per «Invio = salva e svuota».

### R3: U-022, U-110, U-171 (07/12/2026)

- **U-022 (quiz)**: `app.innerHTML` si riscrive a ogni risposta, quindi un `role=status` dentro `app` non verrebbe mai annunciato. Ora c'è una zona `p.solo-lettori[role=status]` accanto ad `app`, che resta fra un ridisegno e l'altro. Dopo ogni risposta riceve il testo di `.qz-verdetto` (stesso testo che si vede, nessun doppione). I puntini hanno `role=img` con «N corrette, N sbagliate, N da fare» (in Esame solo «Domanda x di N», perché l'esito resta nascosto fino alla fine). Oltre al colore cambia la forma (WCAG 1.4.1): sbagliata = puntino vuoto con bordo interno (`outline` con offset negativo: con una `box-shadow` nuova il cricchetto `metriche_css` andava a 27 su un tetto di 26, rosso nella CI 47794500096), attuale = cerchiato. Classe `.solo-lettori` nuova in `style.css`: è la prima del progetto, da riusare.
- **U-110 (Agenda)**: già risolto in v0.80.2, quando è stato tolto `content-visibility:auto` dalle liste per il salto dello scorrimento. Misura con l'albero di accessibilità di Chromium (CDP), 120 eventi: 185 voci, 328 pulsanti, 0 senza nome. Ora c'è un controllo permanente, compreso «nessun content-visibility:auto nella pagina».
- **U-171 (Regole dei quiz)**: le tendine salvano senza ridisegnare (`Stato.salva(…, true)`), quindi «Regole predefinite» restava fermo. Ora `aggiornaSezione()` aggiorna sul posto la riga di stato, il pulsante «Ripristina predefinite» (nella modifica avanzata) e il JSON. Il fuoco resta sulla tendina; con un ridisegno completo sarebbe caduto, perché `ricordaFuoco` non segue le `<select>`.
- Test `test/r3_accessibilita.py` (22 controlli). Mutazione: senza le correzioni U-022 il test si ferma alla ricerca della zona di stato.

### U-043: OCR servito dall'app (07/12/2026, approvato dall'utente)

- **Prima**: libreria e worker da jsDelivr con SHA-384; motore wasm (3,9 MB) e lingue (4,6 MB) scaricati dal worker senza nessun controllo possibile; con la rete assente l'OCR non partiva.
- **Ora**: `public/lib/tesseract-5.1.1/` con `tesseract.min.js`, `worker.min.js`, i due motori «lstm» (SIMD e non SIMD: l'app usa `oem = 1`, gli altri due motori non servono), `ita` ed `eng` `4.0.0_best_int`. Totale 12,7 MB. Si scarica solo al primo OCR: il service worker tiene tutto `lib/` nella cache «imc-lib», ma non lo mette nella lista dell'installazione.
- **Integrità**: i 4 pacchetti sono verificati contro `npm view … dist.integrity` (sha512, in LEGGIMI.md). Gli SHA-384 già nel codice coincidono con i file copiati, quindi la copia è identica a quella pubblicata. Libreria e worker restano controllati prima di girare: è difesa in profondità contro un deploy manomesso.
- **CSP**: jsDelivr esce da tutte le direttive, un'origine esterna in meno. Resta `'wasm-unsafe-eval'`, necessario al motore.
- **Prove**:
  - `test/ocr_locale.py`: OCR vero con la CSP pubblicata e la rete esterna chiusa. Un indice italiano su canvas viene letto per intero in 0,9 s (dopo il primo caricamento), con 3 righe con pagina per `Pianificatore.righeIndice` e nessuna richiesta fuori dall'app. Mutazione: con il codice precedente 4 FAIL (OCR non avviato).
  - `r6_contenuti`: libreria e worker manomessi sugli stessi percorsi, entrambi rifiutati. Il percorso buono ora è sempre provato; prima serviva `TESSERACT_DIR`.

### U-040: CSP senza `'unsafe-inline'` negli script (07/12/2026, approvato dall'utente)

- **Problema**: i quiz HTML (Drive, simulazioni, estrazione della banca) erano iframe `srcdoc`. Un documento `srcdoc` eredita la CSP della pagina che lo crea, e i quiz sono pieni di script inline: per questo l'app teneva `'unsafe-inline'` in `script-src`. Così un'iniezione HTML nella pagina, per esempio un `<img onerror>`, sarebbe stata eseguita.
- **Soluzione**: `iframeQuiz(sel, attrs, html)` in `src/01-util.ts`, unica funzione per i 3 punti (`07-studio.ts`, `07-simulazioni.ts`, `07-quizapp.ts`). L'iframe sandbox carica `public/quiz-host.html`, un URL vero, quindi niente eredità della CSP. Quella pagina ha una CSP sua: script inline sì, `connect-src 'none'`, `form-action 'none'`, `base-uri 'none'`. Riceve l'HTML con `postMessage`, una volta sola e solo da `parent`, e lo scrive con `document.open/write`. `contentWindow` resta lo stesso, quindi Cattura, Spiega e la spia della banca funzionano senza modifiche.
- **Anteprima a file unico** (`dist/anteprima.html`, solo per prove locali): ha il codice inline, quindi lì la build rimette `'unsafe-inline'`. `index.html` pubblicato non lo ha.
- **Offline**: `quiz-host.html` è nella lista del service worker.
- **Resta** `style-src 'unsafe-inline'`: gli stili inline sono usati in tutta l'app (`h()` con `style`). Uno stile iniettato non esegue codice; il rischio residuo è l'esfiltrazione via CSS, limitata da `img-src`/`font-src`.
- **Prove** (`r6_contenuti`, con la CSP vera):
  - `<img onerror>` e `<script>` iniettati non girano, e la CSP li segnala;
  - un `srcdoc` con script inline non gira più;
  - un quiz con script inline e `onclick` gira in `quiz-host.html`;
  - dal quiz `fetch` verso un fornitore AI fallisce (rete chiusa);
  - `localStorage` e cookie dell'app sono negati (origine opaca), e la chiave di prova non esce.
- **Test adattati allo stesso scopo**: `sicurezza_contenuti`, `r16_feedback`, `domande`, `f3` e `spiegazioni` creavano i quiz con `srcdoc` a mano; ora usano `iframeQuiz` come l'app. Con la CSP vera i 2 test senza `bypass_csp` erano rossi: era la prova che il blocco funziona. 16 E2E dei quiz in iframe verdi in locale.
- **Nota di test**: con `service_workers='block'` Playwright genera un errore «serviceWorker» nei frame in sandbox. Verificato: senza l'opzione, 0 errori. Si filtra come già faceva `sicurezza_contenuti`.

### K-12: proprietario locale solo su richiesta (07/12/2026, approvato dall'utente con le fixture)

- **Problema**: senza account, su 127.0.0.1, localhost e `file:` `Drive.eProprietario()` rispondeva sì. Tutti gli E2E giravano come «proprietario senza account», un ramo che in produzione non esiste: un difetto visibile solo agli utenti qualunque non sarebbe mai emerso.
- **Soluzione**: default rovesciato in `src/06-drive.ts`. Il proprietario locale va chiesto con `?ruolo=owner`; senza flag si è ospiti anche in locale. Fuori da 127.0.0.1/localhost/`file:` il flag non conta (provato da `r15_ospite`, caso C). In produzione non cambia nulla: lì decide l'hash dell'account.
- **Misura** (suite E2E completa col default nuovo e senza fixture): 97 ok, 66 rossi, 1 saltato. I 66 rossi sono esattamente i test che leggono il programma del sito o i dati del proprietario (Studio, quiz, carte, fonti, piano).
- **Fixture**: nei 66 test `ruolo_url(URL, 'owner')` di `test/comune.py`, con il motivo scritto accanto. I 97 verdi restano senza flag e ora provano il percorso dell'utente qualunque. Script di applicazione fuori dal repository (scratchpad), perché è una modifica una tantum.
- **`r15_ospite`**: nuovo caso B0 (127.0.0.1 senza flag = ospite) e mutazione documentata (il default di prima lo fa diventare rosso).


## v0.84.0 — R19 coda dei quiz affidabile (08/12/2026 notte, delega dell'utente «decidi tu»)
- **U-085**: `[hidden]` vince sempre con una regola globale, non con toppe per classe · le toppe erano 5 e ogni `display` nuovo ne avrebbe chiesta un'altra. Conseguenza: col piano scelto i microstep a mano non si vedono più (era il design di T5, «a mano solo senza piano»); `quiz_piano` ora sceglie «Microstep scritti a mano» come farebbe l'utente.
- **U-084**: dopo un errore la pillola riprende la STESSA bozza · niente quiz doppi con le stesse domande.
- **U-087**: un solo predicato `diCoda` decide cosa appartiene al foglio della coda · i filtri erano 6 copie e la coda in sottofondo prendeva anche i lavori di «Verifica lettura».
- **U-076**: l'HUD conta le unità spuntate senza lavoro e offre «Genera le N mancanti», che lascia spuntate solo quelle · «Pronti» con unità mai generate era falso; rigenerare tutte avrebbe creato doppioni. Il fixture di `avanzamento_esame` dà ai lavori il `microstep` dell'unità, come `lavoriDaPiano`.
- **Peso**: `strumenti-quiz.js` era a 100,1 KB gzip (tetto 100). Tolto codice morto invece di alzare il tetto: `DiagnosiQuiz.avvisiUso` (senza chiamanti da f0aa4ec del 03/12, che tolse il pannello di correzione a mano) e `CodaQuizRunner.creaDaPdf`. Ora 99,4 KB.

## 08/12/2026 mattina — decisioni dell'utente dopo la notte
- **Ondata 3, R9: opzione A** · prima i difetti senza scelte di prodotto: U-019, U-187, U-186, U-194, U-058, U-057, U-083, U-142, U-153. Le voci con scelte di prodotto (U-027 indice unico delle unità, U-055 cosa conta «Ripassa», U-056 riga di studio a 360 px) vengono dopo, con scouting.
- **Fumo WebKit resta bloccante** (1 rosso su 29 run; diagnosi nel log e schermate come artifact se si ripete).
- **«Impronta di stato» (ridisegno parziale, resto di U-020) accantonata** finché una misura non la richiede: dopo v0.87.1 nessuna vista supera 200 ms di mediana (CPU 4×, 4.600 record).

## v0.87.1 — Agenda a blocchi di voci (08/12/2026 mattina, delega dell'utente)
- **Diagnosi prima del rimedio** · il profilo di `prestazioni` attribuiva ~60% del tempo a `disegna()` stessa: era il layout forzato dal ciclo di misura (due `disegna()` di fila), non dall'app. In un tocco singolo c'è un solo Layout e nessun layout forzato. L'INP approssimato (dal tocco al fotogramma dopo, CPU 4×, 4.600 record) è sotto i 200 ms di mediana in tutte le viste; l'Agenda era l'unica con massimi oltre (fino a 288): 14 giorni da ~15 voci = 1.700 nodi.
- **Rimedio mirato invece del ridisegno parziale (L)** · tetto di voci per blocco (primo 40, poi 100) oltre a quello dei giorni; rientrando nell'Agenda si riparte dal primo blocco (la lista ripartiva comunque dall'alto). Apertura 145–183 → 53–64 ms di mediana. L'«impronta di stato» resta in tabella, da fare solo se una misura la richiede.
- **Rischio considerato** · con dati radi non cambia nulla (comanda il tetto dei giorni); il ridisegno dopo un salvataggio, ad Agenda aperta, tiene tutti i giorni caricati (test, punto 4).
- **Primo rosso del WebKit bloccante** (push di 2620d51 su main, run 48010094063): la scimmia di `blocco_app` (seme 3, 360 px) ha trovato un foglio modale in Oggi rimasto in cima dopo 3 Esc e 4 «Chiudi». Pubblicazione saltata, sito fermo a v0.87.0. Primo rosso su 29 run dalla cache; lo stesso sha è verde nelle 2 CI del ramo. Il gate NON è stato tolto e il job non è stato rilanciato alla cieca: il log ora riporta i 14 passi prima del blocco e il contenuto in cima (titolo e pulsanti), e il job WebKit carica le schermate se rosso. Se si ripete, si ha la prova per correggere.

## v0.87.0 — Agenda corta, avvio leggero, banca per scheda (08/12/2026 notte, delega dell'utente)
- **Agenda: primo disegno di 14 giorni** (U-020) · il tocco aspetta solo ciò che si vede; il resto arriva al fotogramma dopo, scorrendo o con «Mostra i giorni successivi». Con 120 giorni pieni: 62,5/71,5 → 25,8/28,0 ms (CPU 4×). L'inventario dei controlli carica 74 giorni (⊇ i 60 di prima), così il riferimento non perde voci.
- **Avvio: font precaricati e pacchetti del sito insieme** (U-183) · un pacchetto che non arriva non ferma più gli altri. NON fatti, con motivo: GSI pigro (script già asincrono, 9 punti di accesso, rischio popup bloccato), `preparazione.js` nel nucleo (`app.js` a 305,7/306 KB).
- **Banca delle domande per scheda** (U-184) · il primo quiz scarica ~5 KB invece di 79–170 KB; la banca della materia resta il ripiego e, se è già in memoria, si usa quella (niente richieste in più).
- **Test instabile `regole` corretto alla causa** · non era il carico: `endsWith` sceglieva la risposta giusta «22,2 atm» al posto di «2 atm» in °C (2 combinazioni su 90 di `c-osmotica`, enumerate).
- **Fumo WebKit bloccante** (accorgimento 1) · il deploy ora aspetta anche il job WebKit: 24 verdi di fila su 24 run dopo la cache (07/12 23:18 → 08/12 05:05, 158–199 s). Rischio accettato: se la cache scade (7 giorni senza run) l'installazione dal mirror lento può superare i 25 min e fermare la pubblicazione; si rilancia.
- **`esame_strumenti` rosso in CI su 6920871 (2 run su 2), causa nel test** · le schede ora arrivano prima che il chunk del motore (`ComponiQuiz`) sia caricato da altro; il test lo chiede con `caricaMotoreStudio()` come `componiquiz.py`. Nell'app i punti d'ingresso usano già `conMotoreStudio`.
- **CSS delle funzioni rare NON spezzato** (resto di U-183, chiuso) · misura: all'avvio ~115 regole su ~1.150; con il CSS ridotto alle sole regole d'avvio (18,9 contro 128,6 KB) il primo disegno non migliora (FCP mediana 410 contro 360 ms, CPU 4×, 12 giri alternati, nel rumore). Il costo è solo ~24 KB gzip alla prima visita.

## v0.86.0 — R22 prestazioni coi dati grandi (08/12/2026 notte, delega dell'utente)
- **Le serie ricorrenti partono vicino alla finestra** (U-147) · senza `count` si saltano i passi interi prima della finestra (200 serie di 5 anni: 167,8 → 1,6 ms); con `count` si srotola dall'inizio perché serve contare le occorrenze. Sparito il tetto dei 3000 passi, che nascondeva le serie giornaliere più vecchie di ~8 anni.
- **Promemoria e notifiche dopo il primo fotogramma** (U-147) · l'avvio disegna prima, poi controlla; un promemoria scattato ad app chiusa compare lo stesso, un fotogramma dopo.
- **La sync si fida di ciò che sa solo finché la firma di Drive è quella** (U-182) · firma = version + modifiedTime di `dati.json`, presa dal download o dalla risposta del proprio caricamento; tenuta solo in memoria. Si torna al sync completo a ogni apertura, se spariscono record qui, al cambio account e quando serve il backup del giorno: in caso di dubbio si scarica, mai il contrario.
- **Memo per testo e per versione dei dati** (U-181, parti S) · `normRec` confronta il testo grezzo invece di `updatedAt`, così resta giusto anche per record modificati senza salvarli; le memo restituiscono copie. La versione per tipo (M) non si fa: misurata, il ricalcolo dopo un salvataggio estraneo costa < 0,01 ms (CPU 4×); complessità senza guadagno.

## v0.85.0 — R21 service worker con una sola versione dell'app (08/12/2026 notte, delega dell'utente)
- **Cache prima, dentro la versione** (K-09, U-180): i file dell'app arrivano dalla cache della loro versione, mai mescolati con quelli nuovi del server; la versione nuova entra con «Aggiorna» (o da sola all'avvio a freddo, come da v0.58.5) · coerenza e avvio a caldo veloce valgono più dell'«ultima versione subito»: prima la rete prima con 4 s mescolava file e li salvava nella cache vecchia.
- **Ripiego su index.html solo per le navigazioni** · un .js che manca offline deve fallire (caricaChunk lo dice), non diventare HTML eseguito come script («Unexpected token '<'», riprodotto dal test).
- **Si cancellano solo le cache di versione `imc-<build>`** (U-049) · le cache dei dati (`imc-testo-pdf`, `imc-pdf`, `imc-lib`) sopravvivono agli aggiornamenti; l'elenco dei file lo genera la build, con le esclusioni scritte in `FUORI_DAL_WORKER`.
- **Il worker risponde «app+build»** (U-170) · l'app confronta la build (non la versione) e mostra il numero vero; con la stessa versione e una build nuova dice «correzioni».
- **Test**: `page.wait_for_function` con una funzione `async` non aspetta (la promessa conta come «vera»): `attendi_async` in `test/comune.py`, usata dove serviva (coda_studio, coda_verifica, sw_versione).
- U-183 (avvio leggero) resta aperto in R21.

## R9 sul ramo, in main con 48d9dfd (08/12/2026 sera, ok dell'utente) — versione invariata 0.87.1
- **De-load di 48 h** (U-187, confermato dall'utente l'08/12) · il de-load ripianifica dalla sua fine; se da lì il piano è critico il de-load NON si applica e l'avviso dice perché, con i rimedi · prima stipava i capitoli dopo la pausa (giorni a 283 min su 180, sovrapposizioni).
- **Occupato del pianificatore = impegni dell'app + Google primary + sessioni degli altri piani AI** (U-019, allineamento 1) · alla data reale delle voci (spostamenti compresi), mai il piano stesso; «tutto il giorno» non occupa ore.
- **Specchio Google delle sessioni con orario all'orario e con la durata veri** (allineamento 2) · le voci senza orario restano all'ora dell'avviso, firma invariata (niente reinvii in massa).
- **Anticipo dopo un'illusione solo se l'attività ci sta** (allineamento 3) · altrimenti nessuno scambio.
- **Wizard del piano AI nel chunk `piano-crea.js`** · per il tetto di `app.js`; la build nuova arriva lo stesso (cache per build, U-170: «correzioni»).

## Quaderno di studio (Ondata 3b), confronto con NotebookLM (08/12/2026 sera, decisione dell'utente)
- **Dopo R8 e R10** · il Quaderno (pagina della materia/libro in Biblioteca: Fonti · Chiedi · Crea) si appoggia all'archivio unico dei quiz e alla Biblioteca come sorgente unica; anticiparlo vorrebbe dire rifarlo.
- **Ordine NB-1 → NB-8** · chat con citazioni, mappa da completare, ripasso audio con domande, tutor socratico, guida attiva, fonti nuove, ricerca, contatore d'uso.
- **NB-4 (tutor socratico) e NB-5 (guida attiva con pre-test e citazioni) assorbiti da «A lezione con Wind»** (15/12/2026, intervento 5 dell'allineamento confermato dall'utente) · la lezione fa rispondere prima di spiegare, cita le pagine e ripara gli errori: niente strumento doppio. Scheda `docs/scouting/2026-12-15-lezione-con-wind.md`.
- **Chat solo con ricerca locale (BM25), niente embedding** · privacy: nessun indice dei libri presso un fornitore.
- **Interruttore «📱 Solo sul telefono» in NB-1** · acceso = nessuna chiamata AI, risposte fatte dai brani citati; forzato in «100% senza AI», predefinito acceso con Strict Privacy; accanto al campo della domanda, non in Altro (niente impostazione doppia).
- **Fonti di ricerca per materia accantonate (NB-9, alla fine)** · un catalogo per ogni materia, non solo medicina; NB-7 parte con fonti generali.
- Scheda: `docs/scouting/2026-12-08-notebooklm-confronto.md`.

## U-186 e U-194 in main con 7286c82 (08/12/2026 sera, decisioni dell'utente)
- **Merge su main di 7286c82** (U-186 + U-194) · fast-forward con ok dell'utente.
- **Limite serale = preferenza con consenso** · la casella «Studia fino alle HH:MM» è spenta per predefinito; senza consenso il piano si ferma alle 21:30 come prima. Confermata la scelta presa da Claude in U-186.
- **Allineamento 1-2 di U-186 approvato** · (1) il ripasso serale arriva dopo l'ultima sessione del giorno, mai prima dell'ora scelta e mai dentro il silenzio (un minuto prima del suo inizio); (2) l'avviso del ricalcolo critico ha il pulsante «⚙ Ore e livello», tranne quando nasce da quel foglio.

## U-058 in main, cricchetto e U-056 (08/12/2026 sera, decisioni dell'utente)
- **Merge su main di c57d1f1** (U-058, `vaiStudio()` unico) · fast-forward con ok dell'utente; run 48071716535 tutta verde, «Pubblica» compresa.
- **Allineamento 1 di U-058: cricchetto** · `test/cricchetti.mjs` conta i `vai('studio')` fuori da `vaiStudio()`, floor 0 come le soppressioni.
- **Allineamento 2: U-056 anticipato prima di U-057** · nel Piano a 360 px il testo delle righe era largo 3 px (preesistente).
- **U-056, opzione A** · un ⋯ visibile accanto alla riga e il tocco prolungato aprono la stessa lista (`MenuLungo.voce`), in Piano, Oggi e Agenda; il ⋯ a valle di CalPilota tolto (un solo meccanismo, alla fonte). Scartati «Studia visibile + ⋯» (testo ~88 px) e «pulsanti sotto il testo» (+44 px a voce, 142 «Quiz» nell'Agenda).
- **Le 6 voci** · Studia (solo con schede) · Quiz · Sposta · Avvia timer (durata della voce se c'è) · Flashcard dello step (se ci sono) · Appunto. Tolte «Apri …» (lo fa il tocco normale) ed «Errori di questo step» (apriva Errori generali, non filtrati).
- **Voce senza schede nel Piano** · il tocco apre il menu (prima tocco morto).
- Scheda: `docs/scouting/2026-12-08-azioni-riga-studio.md`.

## U-056 in main e i due allineamenti (08/12/2026 sera, decisioni dell'utente)
- **Merge su main di dd37c1a** (cricchetto e U-056) · fast-forward con ok dell'utente; run 48083014141 su main verde.
- **Allineamento 1: simulazioni nel Piano** · nel Piano il tocco su SIM, VERIFICA, REV- o ~FIN~ con 📝/🔍 non faceva niente: `menu` era nullo e il tocco prolungato vuoto. Ora c'è un solo criterio, `voceAvviabile()` in `src/07-studio.ts`, per Oggi, Piano e Calendario (che passa da `rigaStudio`). Il Piano usa lo stesso avvio (`ComponiQuiz.daVoce`), la stessa scritta «▶ tocca per iniziare» e le azioni d'esame al tocco prolungato. E2E `test/u056_sim_piano.py`: 15 controlli, sulla base 4 FAIL. Mutazioni: 7 rosse su 8, più 1 equivalente (le chiavi SIM, REV e ~FIN~ nascono tutte speciali).
- **Allineamento 2: indice del libro in Biblioteca a 360 px** · la misura ha smentito la correzione prevista. La pagina con l'avviso («pp. 131–1139 ⚠ 1009 pagine», 176-206 px) non andava mai a capo, quindi schiacciava il titolo fino a 50 px su 5 righe e, nelle righe ⚠, spingeva «Quiz» fuori dallo schermo. Un ⋯ al posto di «Quiz» avrebbe recuperato solo 12 px. Scelta dell'utente: pagina e avviso su una seconda riga sotto il titolo (titolo minimo 263 px, «Quiz» resta in fila con 1 tocco), più il tocco prolungato sull'argomento (Apri nel lettore · Quiz · Correggi la pagina) con la voce tutorial `lungoindice`. Le voci stanno in `MenuLungo.argomento(l, i, apri, correggi)` (`src/08-lungo.ts`); il chunk passa solo le due azioni che vivono lì. Prima erano scritte nel chunk, ma così `biblioteca-pagina.js` saliva a 8.214 B gzip, oltre il tetto di 8.192 B di `prestazioni`, che non si alza: ora è a 8.180 B (prima della modifica 8.155). Anche le parole lunghissime vanno a capo (`overflow-wrap: anywhere`). E2E `test/u056_bib_indice.py`: 14 controlli, sulla base 7 FAIL. Mutazioni: 9 rosse su 9.

## U-057 e allineamento 1 (08/12/2026 sera, decisioni dell'utente)
- **U-057: voci del piano AI** · ora e durata una volta sola (`sottoVoce`, anche per il Buffer nel Piano); titolo di riga «Chi · … » senza codici d'unità (`Studio.nomeVoce`); `Studio.etichetta` leggibile da sola (mai `~`, date compatte o ISO); `Studio.sigla` dove il nome sta già sotto (Sposta, Chiusura, Ripianifica); titolo del piano «🧠 Chimica entro 29 dic» e migrazione idempotente dei piani salvati. Formato scelto da Claude (difetto senza scelte di prodotto, R9 opzione A).
- **Allineamento 1 approvato («ok 1»)** · nelle voci AI il livello va davanti: «Chi · L1 Comprensione · Legami chimici 1 (1/2)». Motivo: in Oggi il titolo sta su una riga e con nomi d'unità lunghi il livello finiva nei puntini. Solo vista, i dati salvati non cambiano.
- **Non fatti** · (2) rinvio una tantum a Google Calendar dei titoli già copiati (restano col titolo vecchio finché la sessione non cambia: la firma usa `v.t`); (3) griglia della settimana a 32 px illeggibile (preesistente).
- **Merge su main** · chiesto dall'utente insieme all'allineamento 1 («Ok 1 e poi merge»), dopo suite e 2 CI verdi.

## U-083: «pagine lette» (08/12/2026 sera, decisioni dell'utente)
- **Etichetta: opzione A** · nella casella del totale di Studio › Schede «pag. schede fatte», nel sottostep «Pagine delle schede fatte: x di y». Il numero conta le pagine delle schede fatte (quiz, spunta ✓ o foglio della scheda), non le pagine lette: misurato, 1 quiz senza nessuna lettura lo portava da 0/97 a 3/97. Il testo intero «pagine delle schede fatte» nella casella da 95 px andava su 2 righe (35 px contro 17 delle vicine); «pag.» è già nella legenda sotto.
- **Lettura vera: resta nel visore delle fonti** · la casella «Pagina letta» (`LibroRec.lettureStudio`, pagine del PDF) accanto a «citate/verificate». Nessun secondo contatore in Schede: rileggere ha utilità bassa (Dunlosky et al. 2013 [A]) e la facilità della lettura gonfia il giudizio di apprendimento (Bjork, Dunlosky, Kornell 2013 [A]). Scheda: `docs/scouting/2026-12-08-pagine-lette.md`.

## U-142 e allineamenti 1-2 (08/12/2026 sera, decisioni dell'utente)
- **U-142: riassunto di «Adesso»** · «Poi» elenca solo le voci dopo la prima, un pezzo per tipo nell'ordine della sessione, sempre col numero; «schede da rifare» al posto di «errori» (contava schede, non errori). Merge su main approvato («Ok al merge»): main = dc57ef9.
- **Allineamento 1 approvato** · il riquadro «Ripassa» di Oggi dice «N ripasso/ripassi» come «Adesso», al posto di «N sotto-step», anche nella riga «+N ripassi in coda per i prossimi giorni» (stesso riquadro, stessi elementi). «1 dal piano» resta com'è.
- **Allineamento 2 approvato** · `test/allinea_piani_ai.py` con l'orologio fisso all'08/12 alle 10:00. Con l'ora reale, dalle 19 circa il controllo 6 era rosso anche sulla base, perché le finestre 09-20 non lasciavano posto all'anticipo.

## U-153 e allineamenti 1-2; subagenti (08/12/2026 sera, decisioni dell'utente)
- **U-153: controllo di fattibilità** · «Ripianifica» (indicatore di Oggi e di Studio › Piano, «↻ Ripianifica i ritardi di questo piano») si propone solo se almeno uno step in ritardo trova un giorno o un buffer prima della chiusura (`Ripianifica.fattibile()`). Il foglio senza posto dice «Chiudi» e non annuncia «Spostati 0 step». Difetto senza scelte di prodotto (R9 opzione A): nessuno scouting.
- **Ritocchi della revisione in cieco approvati** · prima il controllo economico del piano scelto, poi `fattibile()`; nel test anche «Giorni leggeri» deve trovare posto per gli stessi step di «Prima possibile».
- **Allineamento 1 approvato** · la voce «Ripianifica i ritardi» del tocco prolungato sull'esame segue la stessa regola del pulsante (`tasti_lunghi` la attende solo se `fattibile()`).
- **Allineamento 2 approvato** · la chiusura serale promette «potrai ripianificarlo dopo» solo se dopo domani resta un giorno utile; altrimenti «prima della chiusura del piano non restano giorni liberi per ripianificarlo».
- **Allineamento 3 in coda, con scouting** · l'indicatore conta i ritardi di tutti i piani attivi, «Ripianifica» sposta solo quelli del piano principale: scelta di prodotto.
- **Subagenti** · da oggi Claude Code può usare subagenti Haiku e Sonnet senza limite di numero, per qualsiasi lavoro, purché utili e non ingombranti; obiettivo: più efficienza e più lavori insieme. Restano i vincoli tecnici: niente E2E in parallelo né build mentre girano i test (una sola `dist/`), codice in parallelo solo in worktree separati, ogni `file:riga` restituito si verifica prima di usarlo. Opus solo con la regola precedente (stima dei costi prima).

## Collaudo a corpus (08/12/2026 sera, decisioni dell'utente)
- **Licenza: CC BY-NC-SA accettata per uso privato** · 4 dei 6 libri OpenStax (Psicologia, Psichiatria, Farmacologia, Economia) sono NC-SA; Fisica e Statistica sono CC BY. Il collaudo non è commerciale. I PDF stanno solo nella cache locale e in quella della CI, verificati con SHA-256 (`test/corpus/libri.json`), mai nel repo. I rapporti della CI contengono solo numeri e id delle regole, mai testo del libro. I quiz con AI vera si fanno solo in sessione, con `test/corpus/ai_vera.py`.
- **Job CI «Collaudo a corpus» non bloccante** (`continue-on-error`, fuori dai `needs` della pubblicazione): seme = numero della run; resta rosso finché U-207 e U-209 non sono corretti. Scelta tecnica, da confermare.
- Esiti e regole: `docs/simulazioni/2026-12-08-collaudo-corpus.md`; difetti in tabella di marcia U-207…U-211.

## U-026 prompt neutri (09/12/2026, regola ⭐ dell'universalità)
- Il prompt del tutor non ha più un ramo fisso per il proprietario («Sei un tutor di X per il semestre filtro di Medicina»): vale lo stesso prompt per archetipo e tono di chiunque. Cambia la specifica di `test/v052_multidominio.py` (prima: «identico a prima» per il proprietario).
- Motivo: la regola dell'universalità (09/12) chiede che ciò che lavora sulle fonti valga per qualsiasi libro e materia; un prompt che presume Medicina orienta l'AI su un dominio sbagliato per gli altri utenti e anche per il proprietario fuori da Chimica/Biologia/Fisica.
- Restano solo nell'interfaccia: il suffisso « semestre filtro» tolto dai nomi degli esami e la riga «Account proprietario» delle impostazioni (descrivono dati reali, non istruiscono l'AI).

## D11 — codice mai eseguito (09/12)
Scelta dell'utente: togliere il codice morto per liberare app.js (era a 2 B dal tetto). Opzione (a) di D11: `RevisionePagine` tolta (nessun chiamante) e CONSTRAINTS corretto; con lei `MediaStore.comprimiImmagine` e 24 nomi esportati inutilizzati. I test che controllavano solo quel codice sono usciti con lui (2 della suite, 3 controlli di `v050_aggiorna`). Il piano classico resta (chunk mai caricato dall'app, decisione D19).

## Decisioni del 09/12 pomeriggio (D1, D3, D12, D19)
- **D1 (a):** una sola scala di colori semantici `--sem-*` (fondo chiaro, testo scuro, contrasto ≥ 4,5:1) per tutta l'app; voti delle carte e colore del piano derivano da lì (chiude U-024, U-099, U-179).
- **D3 (a):** i piloti «in prova» prima diventano robusti (`data-sezione`, evento `imc:esito` invece del testo dei titoli), poi predefiniti.
- **D12 (a):** carta comparativa con il fronte «“A” o “B”? Perché?» senza dire quale (richiamo attivo).
- **D19:** il questionario era già stato ridotto il 06/12 (v0.81.0): restano solo domande che cambiano il piano (rMEQ, sonno, pausa); «reazione all'errore» e le 3 domande AI erano già tolte. L'utente chiede di rimandare a fine progetto ogni personalizzazione ulteriore del piano (cronotipo più fine, blocco massimo, reazione all'errore).

## Decisioni del 09/12 sera (D10, D13, U-175, rilascio)
- **D10 (a):** le Note di Altro si uniscono agli Appunti con una migrazione idempotente (una volta sola, titolo, testo e data conservati); «Nota» apre un appunto. Un solo archivio di testo libero (regola ⭐ di allineamento).
- **D13 (a, b, c):** Tabelle — le righe con data compaiono anche in Agenda, Giorno e Settimana; tolto il modello «Studio» con materie fisse; la colonna Materia usa il selettore materie dell'app.
- **U-175:** testo minimo 12 px (i 10 e 11 px salgono a 12, verificato il Mese a 360 px); «Dimensione testo» resta fino a 1,25 (la scala è uno zoom della pagina: 1,5 richiederebbe di rifarla in rem).
- **Rilascio:** merge su `main` stasera solo con batteria completa, CI e giri v3 con AI vera verdi, e riepilogo all'utente prima.
- **U-130 resta aperto:** il proprietario si riconosce dall'hash SHA-256 della sua email; togliere l'indirizzo dai test richiederebbe un hash di prova accettato anche in produzione (una porta laterale).

## Appunti a penna (09/12 sera, scouting `docs/scouting/2026-12-09-penna-appunti.md`)
- **Approvati, in quest'ordine:** G editor a penna in un chunk (`mano-editor.js`) → A+B cache a mattonelle dei tratti fermi e pizzico sulla bitmap, nitido al rilascio → C tratto vivo una volta per fotogramma, punti predetti solo sul livello vivo (mai salvati), curve sui punti medi → D `touch-action: none` sul foglio con scorrimento a un dito gestito dall'app → F testata compatta in «A mano» e barra della penna su una riga con tendina (⭐ menu + tutorial).
- **Criterio di fatto:** scorrimento e pizzico a ≤ 16,7 ms a fotogramma con CPU 4× su 400 tratti (oggi 34 ms di mediana, p95 79 ms); foglio ≥ 65% dello schermo a 360 px (oggi parte a 344 px su 780).
- **perfect-freehand (MIT, ~2 KB):** solo dopo le curve, se il tratto non basta. Il formato dei tratti salvati non cambia in nessun intervento.
- **Esito (09/12 sera):** G cca8fdb (app.js 311 → 295 KB gzip) · A+B d58d55e (CPU 4×, 400 tratti: scorrimento 34,2 → 16,6 ms di mediana, p95 79 → 18; pizzico 51,6 → 16,9 ms, p95 104 → 18: il pizzico resta 0,2 ms sopra il criterio, è il passo del fotogramma di Chromium headless) · C 6898874 + 37e7432 · D 9b269a8 (il dito scorre con inerzia e passa alla pagina, palmo e dito ignorati per 500 ms dopo la penna; corretto il doppio tocco che scattava dopo due trascinamenti) · F b767d94 (a 360 × 780 il foglio parte a 160 px invece di 300: 546 px visibili, 70%; barra 10 pulsanti su una riga, anche a tutto schermo). Test penna_mattonelle, penna_tratto, penna_dito, penna_barra, ognuno rosso sul codice di prima. E (perfect-freehand) approvato dall'utente la sera stessa: sorgente 1.2.3 incorporato in `src/07-manopf.ts` (MIT, avviso in app.js, app.js +2,1 KB gzip); la stilografica è un contorno riempito, pressione vera con penna e simulata dalla velocità per dito e mouse (thinning 0,3 invece di 0,53: agli spessori dell'app quasi ogni movimento è «veloce»); forme e righello a spessore costante. Pagina di 400 tratti, CPU 4×: 111 → 80 ms di mediana. Test penna_pf (3 punti rossi prima).

## D3 parte 2 — «Nuovo aspetto» predefinito (09/12 sera)
- I piloti (Oggi, Studio, Calendario e Piano, Statistiche, Impostazioni, Appunti, Flashcard, Quiz) sono accesi di predefinito; «Altro › Aspetto › Nuovo aspetto: No» li spegne (preferenza del dispositivo `imc-quiz-preferenze.pilota = false`).
- All'avvio il modulo di Oggi si scarica subito e Oggi resta nascosto finché il pilota non l'ha sistemato, al massimo 0,4 s: niente Oggi classico per un istante.
- Il tasto Indietro del telefono è uno solo per i due aspetti (U-144, `guardiaIndietro`): tolta la cronologia propria del pilota, che col pilota acceso non chiudeva i fogli, da Altro non tornava a Oggi e non avvisava prima di uscire (u144_indietro rosso col pilota acceso, verde ora).
- I piloti piegano i riquadri, non tolgono funzioni: i 43 test che provano l'aspetto classico lo dichiarano con `classico(ctx)` (test/comune.py); i test `*_pilota` provano l'aspetto nuovo.

## v0.88.0 — rilascio su main (09/12/2026 sera, richiesta dell'utente)
- Porta su main i 212 commit dal 08/12 sera: «Nuovo aspetto» predefinito (D3), appunti a penna (cache a mattonelle, pizzico, tratto in rAF con curve e perfect-freehand, editor in modulo a parte), Note migrate negli Appunti (D10), Tabelle unificate (D13), testo minimo 12 px (U-175), motore quiz v5 (pagine tagliate alla sezione, testo rimescolato, riparazione nel revisore, copertura dell'unità, 3 riparazioni a 0 token dai giudici v5), FINALE.md (U-101, U-080, U-051, U-178 e precedenti).
- Motore quiz al rilascio: giro v5 giudicato da Opus 75% [69-81] e Sonnet 81% [76-86], scarto 27%; obiettivo 80-90% non ancora raggiunto (prossimo: giro v6, handoff sezione 24).

## v0.90.0 — rilascio su main (11/12/2026 sera, richiesta dell'utente)
- Porta su main i commit da 4a3112f in poi:
  - R10 U-052 I3: una sola mappa delle pagine `MappaLibro` con la firma di versione U-204.
  - R10 U-204 chiuso: la mappa di una versione vecchia resta sospesa; il lettore rimisura in sottofondo le pagine stampate.
  - Intervento 1 «coda quiz che non si ferma»: schermo acceso durante la generazione, ripresa da sola alla scadenza e al ritorno nell'app, Cohere fuori fino al mese nuovo dopo «Trial key … / month», Groq 413 con il limite vero e la scala token/caratteri imparata.
  - Cohere in streaming chiede il conteggio dei token.
  - Allineamento: un solo `Schermo` (01-util.ts) per coda, registrazione, simulazioni e Crea quiz.
  - Scouting «quiz con il minimo di token» (docs/scouting/2026-12-11-quiz-pochi-token.md).
- Tetto di `quiz-cervello.js` da 24 a 25 KB (ok dell'utente 11/12 sera).
- Premessa smentita da chiamate vere: nel 413 di Groq max_tokens non conta. La causa è la sottostima dei token su testo denso (1,3–1,4 caratteri per token).
- Prova vera int1 (Groq, Gemini e Cohere; Biologia Fasano; 3 unità × 8 domande): 24/24 pronte, scarto 20%, 8.213 caratteri d'ingresso per pronta (correzioni 49%, scrittura 27%, revisore 23%).

## v0.89.0 — rilascio su main (11/12/2026 pomeriggio, richiesta dell'utente)
- Porta su main i 42 commit dal 09/12 sera (a1efbe3 → 1168753): motore quiz v6 e N6-N12 (regola ⭐ dello scarto minimo: riparare prima di scartare), variante B «fatti ancorati» solo per l'A/B (spenta di predefinito), NB-2 mappa del libro con i colori di padronanza, NB-3 «🔊 Ascolta» con la voce del sistema, U-073 (quiz e simulazioni nell'app senza Google), U-030 (Cerca trova e apre le domande di tutti gli archivi), U-074 (un ingresso solo per creare quiz, modulo leggero rifatto), U-075 (JSON dei quiz da ogni ingresso), R10 U-052 I1-I2 (un solo selettore dei libri, Fonti dalla Biblioteca), R10 U-035 M (materie da una sola sorgente, niente materie fisse né scelte in silenzio), appunti (blocco d'asse dello scorrimento, editor riordinato), skill unslop e regola ⭐ del redesign.
- Verifiche al rilascio: CI 48793589611 verde su 1168753 (Node e cricchetti, E2E 4/4, fumo WebKit con blocco_app, collaudo a corpus).
- Motore quiz al rilascio: giro v6e (build ddeb16c) giudicato da Opus: fisica 77% [59-88], scarto 34,8%; chimica-it 64%, scarto 21,7%; gli altri libri non misurabili per le quote Gemini. Obiettivo 80-90% non ancora raggiunto; l'A/B «fatti ancorati» aspetta la quota Gemini.

## Mappe concettuali negli Appunti, sul modello di NotebookLM (14/12/2026, decisione dell'utente)
- **Strumento degli Appunti, costruito dallo studente** · si crea a parte o dentro un appunto e se ne riporta una parte in un appunto; rettangoli da sinistra a destra come in NotebookLM, ma i testi li scrive lo studente (costruire g 0,72 contro studiare 0,43 [A]).
- **Rami** · tocco = scrivi; «+» visibile sul rettangolo scelto; tenuto premuto = tendina `lungo()` (Aggiungi ramo, Aggiungi accanto, Collega a…, Chiedi alla mascotte, Elimina).
- **Aspetto** · come NotebookLM, con zoom a due dita e «rimetti in vista»; rami che si aprono e chiudono.
- **NB-2 «Mappa del libro» diventa un punto di partenza** · niente doppioni: «dai titoli dell'indice»; padronanza e «Ricostruisci» passano alla mappa nuova.
- **Revisione della mascotte** · voto in trentesimi dalla griglia di Novak più note con la pagina, che lo studente accetta o scarta; anche dal ⋯; voto da misurare sul banco prima di mostrarlo come definitivo.
- Scheda: `docs/scouting/2026-12-14-mappe-concettuali.md`. Piano: 5 blocchi, ~24 h.

## Mappe concettuali, blocco 2: le mappe negli Appunti (14/12/2026, decisioni dell'utente)
- **Lista** · cartella «Mappe» in testa con la miniatura (rettangoli e curve); comandi «＋ Appunto» · «＋ Mappa» · ⋯ (Importa, Seleziona) su una riga a 360 px; il consiglio su «domanda :: risposta» passa nel tutorial.
- **Dentro un appunto** · `[[🗺 titolo]]` su una riga sua è la mappa vera in Lettura (strada A: l'editor di testo resta un campo solo); un appunto con una mappa si apre in Lettura.
- **Spostarla** · tenuto premuto = `lungo()` con «Sposta» (non un ⋯ sul blocco): la mappa si richiude nel primo rettangolo e vibra; si trascina, e fra i paragrafi si apre un posto alto quanto la mappa aperta. Anche «Sposta su/giù» e «Togli dall'appunto».
- **Vibrazione** · unica eccezione alla regola dei 300 ms (±1° ogni 250 ms, solo in modalità Sposta, ferma con movimento ridotto); scritta in R03.
- **Riporta in un appunto** · ramo → elenco con rientri, frase del legame davanti al figlio, collegamenti in fondo; destinazione: l'appunto di partenza, i recenti o uno nuovo.
- **Ingressi** · «Mappa» nel «+» (Crea), «Nuova mappa» stabile nel tenuto premuto di Appunti, l'assistente capisce «crea una mappa su …».
- Chunk: l'editor passa in `mappe-editor.js` (8 KB come `mappe.js`), così lista e Lettura non lo caricano.

## Mappe sul foglio a mano (14/12/2026, richiesta dell'utente: «molto importante»)
- **Stessa funzione della Lettura, sul foglio a mano** · la mappa vera a tutta larghezza sopra il foglio, che segue zoom e scorrimento; si collega da ⋯ › Inserisci › «Collega una mappa» (nessun tasto nuovo in barra).
- **La scrittura sotto scende a blocco** · i tagli passano solo fra due righe (mai dentro un tratto, un allegato o un'altra mappa); tutto ciò che sta sotto si sposta intero dell'altezza della mappa, senza deformarsi; togliendola o spostandola, il buco si richiude.
- **Fascia riservata** · dentro non si scrive (la parte di un tratto che ci entra si toglie) e non entra altro: lazo, Duplica, Incolla e allegati che ci finiscono ne escono in blocco dal lato più vicino.
- **Tenuto premuto** · `lungo()`: Apri la mappa, Sposta (richiusa nel primo rettangolo, vibra, una linea mostra dove andrà; frecce, Invio, Esc), In cima al foglio, In fondo al foglio, Riporta in un appunto, Togli dal foglio. ↶ annulla tutto.
- **Se la mappa cambia** · alla riapertura del foglio la fascia prende la nuova altezza e la scrittura sotto si adatta in blocco. Nelle miniature e nell'esportazione c'è una cornice col titolo.
- Chunk nuovo `mappe-mano.js` ≤ 4 KB (`mano-editor.js` era a 19,3/20 KB), caricato solo se il foglio ha una mappa o se ne collega una.

## Audit 17/12 n. 16 — voci, icone e font fuori dalla cache di versione (19/12/2026, ok dell'utente «confermo la 16»)
- **Misura di partenza:** a ogni versione il worker riscaricava 102 file, 5,59 MiB; 11 di questi (voci, icone, font: 2,95 MiB, il 52,8%) non cambiano fra le versioni. L'audit stimava 1,7 MB: dato vecchio.
- **Cache `imc-statici` con chiave = percorso + impronta** (`?h=` + primi 12 caratteri dello sha256 del contenuto, calcolati da `build.mjs` in `STATICI`) · all'installazione si scarica solo un file la cui impronta manca; all'attivazione si tolgono solo le impronte non più usate. Un file che cambia contenuto senza cambiare nome riceve un'impronta nuova e arriva nuovo (scelta contro «nomi con hash»: i percorsi restano quelli di sempre, nessun riferimento da cambiare).
- **La banca quiz (`/studio/`) in `imc-studio`**, conservata fra le versioni; resta «cache subito, aggiornamento in sottofondo» come da v0.37. Sono dati pubblici del sito, uguali per tutti: non rientrano nella pulizia al cambio d'account.
- **Garanzia invariata:** se uno statico non si scarica l'installazione fallisce come per gli altri file (l'app resta tutta offline). I nomi `imc-statici` (7 lettere) e `imc-studio` (6) non rientrano nel filtro delle cache di versione `imc-<8+ caratteri>`.
- **Effetto:** da una versione alla successiva si scaricano 91 file, 2,64 MiB, più gli statici cambiati (di solito nessuno). Il primo aggiornamento dopo questa versione li scarica ancora una volta, per riempire la cache nuova.
- **Test:** `test/sw_statici.py` (un font tolto dal server non blocca l'aggiornamento; un'icona cambiata arriva nuova e la sua impronta vecchia sparisce; la banca quiz resta offline dopo «Aggiorna»); `sw_versione` e `v050_aggiorna` cercano la cache di versione per nome e non più come «la prima `imc-` qualsiasi».
- Toglie: 2,95 MiB riscaricati a ogni versione. Non aggiunge schermate né impostazioni: niente riga NOVITA (Wind non ha nulla di nuovo da spiegare).

## 2026-12-22 · Risposte AI scritte in una forma un po' sbagliata (`src/01-json.ts`)

- **Fatto:** a capo e tab veri dentro una stringa e virgole finali si riparano nell'app, solo dopo che la lettura normale non riesce: niente seconda richiesta all'AI. Una risposta troncata non si ripara: si chiede di nuovo. «…cresce\ne poi…» è un a capo + «e», non `\ne`, solo fra parole e in una stringa senza segni di formula; `\nu`, `\to` e `\neq` restano LaTeX.
- **Chiuso, elenco completo dei comandi LaTeX** (`\binom`, `\textbf`… perdono la prima lettera): l'app non disegna formule e i prompt dei contenuti non chiedono LaTeX, quindi anche riparato si leggerebbe «\binom» per esteso.
- **Chiuso, parentesi quadre prima del JSON** («Dalle fonti [3]: {…}»): scegliere quale parentesi è quella giusta può rompere risposte che oggi si leggono bene. Si riapre con un caso vero.
- **Limite:** quanto spesso capiti con le AI vere non è misurato, perché nel repo non ci sono risposte grezze.
- Toglie: una richiesta AI ripetuta. Nessuna schermata né impostazione nuova: niente riga NOVITA.

## 22/12/2026 notte · Personalità di Wind: il carattere resta e il testo cita davvero
- **Fatto:** i cinque caratteri hanno ognuno una cosa che notano per prima (schede di D, scelte di B) e si sentono in ogni paragrafo della lezione, nelle correzioni, nel quiz, in chat e nelle mappe. Via quote di battute, formule fisse e incoraggiamenti.
- **Causa del carattere che spariva:** `Locale.fedele` bocciava numeri giusti (esponenti, numeri di formula, conteggi del discorso, formule perse dal PDF) e la seconda chiamata si faceva senza carattere. Ora le regole sono di forma e la seconda chiamata tiene il carattere e dice quali numeri togliere.
- **Se fallisce anche la seconda:** nessuna terza chiamata; resta la versione da cui si toglie meno, senza le frasi con numeri che le pagine non hanno. Il ripiego senza carattere non dava garanzie: il suo testo non veniva ricontrollato.
- **Formule perse:** si riconoscono da un numero di formula a fine riga senza «=», o da almeno due parole-ponte seguite subito da punteggiatura («è  .»). Solo su quelle pagine un numero dentro un calcolo non si boccia, perché non si può giudicare.
- **Limite:** le pagine con formule perse accettano anche un conto sbagliato; la padronanza e le citazioni non ne dipendono.
- **Dove stanno:** prompt e controlli in `testo-wind.js` (4.085 B su 4.096); i passaggi per i richiami in `IndicePagine.richiami`; lettere e glosse in `Locale`, accanto a `fedele`. Nessun tetto alzato.
- Toglie: `conCarattere` da app.js, `prompt` e la `memoria` vecchia da lezione.js, la frase «Se le pagine non bastano, dillo». Aggiunge il chunk `testo-wind.js`.
- **Correzioni dopo i giudici alla cieca** (38 spiegazioni vere; carattere 19 → 25 su 30, ma ripetizioni ferme a 1,3 e frasi superflue da 1,7 a 2,03): nel prompt gli altri concetti di una pagina condivisa e i termini già definiti; ogni frase aggiunge qualcosa; lunghezza indicativa per livello. A 0 token: via dal «Ti serve sapere» un termine già definito; nei richiami solo frasi intere, mai obiettivi né elenchi. Diretto senza imperativi (era scambiato per Coach), Ironico con uno spunto e al massimo due riprese.
- **Limite dei passaggi citabili:** il verbo si riconosce dalla forma (ausiliari, «si…», desinenze): «La forza cambia il moto» non si riconosce e non si cita. Meglio un richiamo in meno che un pezzo di elenco.
- **Fuori dalla lezione** (giudice alla cieca, 50 testi: 28 → 33, Ironico 3 su 10): nel quiz il carattere chiude il prompt e il «tono didattico chiaro» predefinito non lo annulla più; ogni reazione dice anche come suona. «spieg» delle domande si legge dopo il verdetto, giusto o sbagliato: porta ciò che il carattere nota, non la reazione all'errore.
- **Secondo giro dei giudici:** già detto 1,33 → 0,57, fatti fuori pagina 0,23 → 0, superflue 1,5, ma il Diretto 0 su 6 (preso per Professore): senza comandi né frasi secche non aveva più voce. Ora dà del tu, dà un verdetto secco per caso e una frase che dice perché. Nel prompt le frasi già scritte che parlano delle stesse cose delle pagine (l'esempio raccontato da capo in ogni schermata); «Ti serve sapere» fino a 3 termini. testo-wind.js 4 → 5 KB, ok dell'utente.
- **Coach nelle correzioni:** 8 su 20 riconosciuti, perché spiegava come gli altri e metteva l'azione in fondo. Ora l'azione porta il ragionamento: ciò che andava, subito l'imperativo che fa rifare il passaggio, poi che cosa se ne ricava.
- 2026-12-23 · «Ripresi dai tuoi errori» a fine lezione: i legami li giudica una chiamata Veloce, non le parole in comune · banco cieco di 60 coppie: 9/11 giusti e 1/17 fra materie diverse con le sole parole, 21/21 e 12/17 con il giudice (docs/scouting/2026-12-23-ripresi-dagli-errori.md).
- 2026-12-24 · N53, pezzi 1 e 2: le fonti della Biblioteca si collegano da sole agli argomenti dei piani (record `legame`, a parte: il piano non cambia) e «Chiedi a Wind» riceve al più 2 brani di 900 caratteri da lì · soglie prudenti: 62% trovati, 0,4% falsi con una materia sbagliata, meglio un legame perso che uno falso. Il brano è un tratto continuo della pagina: il filtro dei passaggi citabili scartava frasi giuste con un verbo che non riconosce. Senza brani la richiesta a Claude è identica a prima (docs/scouting/2026-12-24-biblioteca-cervello-di-wind.md).
- 2026-12-24 · N53, rilievi di D: il PDF in lettura si scrive su disco (IndexedDB, transazione chiusa) prima di aprirlo; se l'app cade lì, alla riapertura si salta e lo si rilegge solo con «Riprova» · localStorage arriva su disco dopo qualche secondo, e il browser ucciso perdeva l'elenco da riprendere. Chiusura e ricarica lasciano un segno (pagehide, pagina nascosta) e non danno la colpa al PDF. Una fonte vale per un piano solo se la sua materia è quella del piano e non sta nella cartella di un'altra: nel dubbio fuori, senza cambiare la materia.
