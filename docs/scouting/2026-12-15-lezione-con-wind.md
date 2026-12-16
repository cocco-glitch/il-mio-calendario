# Scouting — «A lezione con Wind» (15/12/2026)

## Domanda
Lo studente arriva a un'unità del piano e deve **capire** le pagine prima di esercitarsi. Oggi l'app lo fa esercitare (quiz, flashcard, mappe) ma non gli spiega.
Chi: l'utente, da telefono, nell'artefatto Claude (l'AI c'è solo lì, voce 103); lezioni salvate da rileggere anche nella PWA, offline.
Criteri per dire che funziona (misurabili, confronto entro soggetto per unità):
- **Ritenzione:** sulle unità studiate con la lezione, % di risposte giuste nel quiz della stessa unità a ≥ 2 giorni ≥ quella delle unità senza lezione (oggi la misura già esiste: padronanza per concetto `con:`).
- **Fedeltà:** 0 affermazioni senza riscontro nelle pagine su un campione di 20 pagine di 2 materie e 2 lingue (controllo con citazione locale a 0 token + giudice cieco).
- **Tempo:** prima pagina leggibile entro 3 s (testo in arrivo con `onText`), pagina successiva già pronta quando si tocca «Avanti».

## Già nel progetto
- **Spiegazioni a 3 livelli già esistenti:** `Spiega` (`src/07-spiegazioni.ts:19-23`, breve / media / dettagliata), salvate come record `spiegazione` `sp-<hash>-<livello>`, sincronizzate e leggibili offline (:7-8). È lo schema da riusare per salvare le lezioni (niente secondo archivio).
- **Wind** (`src/su-richiesta/07-mascotte.ts`, 249 righe, chunk `mascotte.js` 6.310/7.168 B): il prompt ha già una regola «LEZIONE PASSO PASSO… "Passo 1 di N"… chiedi se proseguire» (:57), ma vale solo dentro quiz e flashcard. Contesto: pagina del lettore tagliata a 6.000 caratteri (:45-50); quiz su ≤ 20 pagine / 60.000 caratteri con `[[libro, p. N]]` (:93-105). Chiama sempre `IA.chiedi(…,'veloce')` → `sample` livello `quick`.
- **Motore AI nell'artefatto:** `Artefatto.invia` (`src/su-richiesta/07-artefatto.ts:154-182`): ruolo → `modelTier` (`livelloDi`, :73-77), ≤ 250.000 B per richiesta, ≤ 8 immagini, cache attiva. Tempi misurati: quick ~0,7 s, default ~0,8 s, complex ~2 s (:6, chiamate brevi). `sample` ha `onText` (testo in arrivo), `images`, `model`/`effort` se l'utente li sceglie, `modelApplied` [C, contratto 0.2.110].
- **MemoriaIA** (`src/07-memoriaia.ts`): un solo archivio, ambiti fissi (:22-23). L'ambito `spiegazioni` impara già l'abitudine «più passaggi» per materia (`07-quizapp.ts:583`). Wind oggi non la usa.
- **Pagine del piano:** `VocePiano.sorgenteRef {fileId, pagine[]}` (`07-studio.ts:29-34`, `07-pianificatore.ts:58-59`); testo da `testoLibro()` (`07-extra.ts:389-401`, unico lettore: PDF → Biblioteca → testo salvato B1); concetto → pagine con `IndicePagine` (BM25).
- **Padronanza:** un solo percorso, `Cattura.salva(schedaId, RisultatoQuiz)` (`07-cattura.ts:79`) → `FineQuizUI.dopo` → `Concetti.assegna/aggiorna` (`con:<sk>|<slug>`, FSRS unico `07-fsrs.ts:42`) + carte dagli errori. **Leggere non conta** (`07-concetti.ts:10-13`): contano solo le verifiche. Le domande della lezione devono passare da qui.
- **Figure:** nessun ritaglio. Unico produttore di immagini riusabili: `pdfInImmagini()` (`07-manoeditor.ts:754-766`, pagina intera 1000 px JPEG 70%). Nell'artefatto, senza PDF (> 10 MB) c'è solo testo: dipende dalla Parte 2 del ponte (misura 0c non fatta).
- **Voce:** decisione 15/12 «solo dettatura, senza voci né conversazioni a voce» (`2026-12-15-mascotte-chat-vocale.md`, seconda decisione; non in `DECISIONI.md`). Esiste però ancora «🔊 Ascolta» per quiz e flashcard (`speechSynthesis`, chunk `voce-studio.js`).
- **Già deciso e non fatto:** NB-4 «tutor socratico per materia» e NB-5 «guida attiva con pre-test e citazioni» (`2026-12-08-notebooklm-confronto.md:145-148`, `DECISIONI.md:576`). La lezione li assorbe: niente strumento doppio.
- **Ingressi:** `MenuLungo.voce` (`src/08-lungo.ts:97-115`) ha già fino a 6 voci (Studia, Quiz, Sposta, Timer, Flashcard dello step, Appunto): il tetto della regola ⭐ è pieno.
- **Peso:** app.js 50 B liberi, artefatto.js 66 B, motore-studio.js 10 B. Serve un chunk nuovo (`lezione.js`) registrato in `chunks.json` e in `TETTI` di `test/prestazioni.py`; caricato con `caricaChunk`.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| **Gizmo** (AI) | Scheda «Lessons» → «Step by step»: da una domanda o da un file genera una spiegazione a passi; «Explain like I'm 5»; quiz e flashcard con ripetizione spaziata | Dal proprio materiale alla lezione in 1 tocco; quiz e ripasso nello stesso posto | Funzioni avanzate a pagamento; recensioni di siti affiliati; caricamenti fuori dal dispositivo; segnalati rallentamenti | techpoint.africa 2026, toolsforhumans, App Store 4,6/5 su 13 k voti [D] |
| **Khanmigo** (AI) | Socratico: non dà la risposta, spezza il problema in domande più piccole | Test interni su 1,36 M conversazioni: mostrare i **prerequisiti non padroneggiati e un breve ripasso** prima del passo difficile → +2,7% di risposte giuste al passo successivo; nessuna singola modifica dà guadagni grandi | Lento e a volte frustrante; Common Sense: errori in matematica; nessuno studio indipendente controllato trovato | blog Khan Academy 2026 [C]; Common Sense Media [D]; kidsaitools [D] |
| **Gemini Guided Learning** (AI) | Spiegazione a passi multimodale: immagini e diagrammi da una **banca di figure verificate**, video YouTube, quiz interattivi, flashcard | Le figure vengono da un archivio, non inventate; quiz come punti di controllo | Solo inglese/USA e ≥ 18 anni all'uscita (fonti discordanti); non usa le pagine del tuo libro | blog.google 08–09/2025, Gemini Help [C] |
| **ChatGPT Study Mode / Claude Learning mode** (AI) | Chat socratica; Claude lavora sui documenti del Progetto | Claude: radicato nei tuoi file | Nessuna struttura a pagine né criterio per proseguire; verdetti delle prove giornalistiche discordanti | Tom's Guide, Lifehacker JP, Mashable 2025 [D] |
| **NotebookLM** (già confrontato, scheda 08/12) | Risposte con citazione della fonte, guida allo studio, riassunti audio | Ogni frase rimanda al passo della fonte | Nessun percorso a pagine con verifica; nessuna padronanza | `docs/scouting/2026-12-08-notebooklm-confronto.md` [C] |
| **Brilliant** (senza AI) | Lezioni a schermate brevi, una domanda interattiva quasi a ogni schermata | Mai più di 1–2 schermate passive di fila | Contenuto scritto a mano, non dal tuo libro | conoscenza di Claude, 2025 [D] |

## Cosa dice la ricerca
**Tutor AI: funzionano solo con i paletti.**
- Kestin et al., *Sci Rep* 2025, RCT, N = 194, fisica a Harvard: tutor GPT con **le soluzioni corrette in mano** e passi vincolati → più apprendimento in meno tempo che la lezione attiva in aula (circa il doppio secondo la stampa) [B]. Limite: un corso, una materia.
- Bastani et al., *PNAS* 2025, ~1.000 studenti di liceo, matematica: GPT libero → +48% negli esercizi ma **−17% all'esame** senza AI; GPT-Tutor con paletti → +127% negli esercizi e esame **pari al controllo** [B]. Gli studenti con AI si sopravvalutano.
- Conflitto: Kestin dice «meglio», Bastani dice «al massimo pari». Pesa di più Bastani sulla ritenzione (esame senza AI, N 5 volte più grande); Kestin mostra che con soluzioni vere e passi obbligati si può fare meglio. Conseguenza: **la lezione deve essere ancorata alle pagine e far rispondere prima di spiegare**.
- Tutor a passi senza LLM: VanLehn 2011, g = 0,76 contro nessun tutor; Kulik & Fletcher 2016, mediana +0,66 DS su 50 valutazioni, ma solo +0,13 su test standardizzati [A].

**Domande a fine segmento.**
- Effetto del test (recupero attivo): i test di pratica battono la rilettura e le altre condizioni (Adesope et al. 2017, *Rev Educ Res*) [A]. Il valore preciso (g 0,61 o 0,70) differisce tra fonti secondarie: [?] finché non si legge il testo.
- Domande interpolate in una lezione video: meno distrazione e test finale migliore (Szpunar et al. 2013) [B]; la replica più grande (Welhaf et al. 2022, N = 195) trova solo un effetto piccolo sulla distrazione e **nessun** effetto sull'apprendimento [B]. Conclusione: le domande a fine pagina si giustificano con l'effetto del test, non con l'attenzione.

**Criterio per proseguire (le «20 domande per pagina»).**
- Mastery learning: +0,52 DS su test locali (Kulik et al. 1990, 108 valutazioni) [A], ma 0,08–0,09 su test standardizzati (replica a Slavin, fonte secondaria [?]). L'80% come soglia è una convenzione, non un dato [?].
- Riapprendimento successivo (Rawson & Dunlosky): criterio standard **1 risposta giusta per elemento**, poi sessioni distanziate; criteri più alti aiutano con rendimenti decrescenti e, se il ripasso seguirà, il tempo in più per un criterio alto non è efficiente [B].
- Conseguenza: **20 domande per pagina sono troppe.** Meglio 1 domanda per concetto della pagina (in pratica 2–5), chi sbaglia rivede il punto e riprova una variante; il resto va a FSRS nei giorni dopo.

**Livelli di spiegazione.**
- Inversione dell'esperienza (Kalyuga 2003; meta-analisi Tetzlaff et al., 5.924 partecipanti): l'aiuto che serve al principiante **danneggia** chi sa già [A]. Tre livelli scelti a mano vanno bene, ma il punto di partenza deve venire dalla padronanza del concetto, non dall'abitudine.
- «Come a 5 anni»: le semplificazioni con analogie creano idee sbagliate se non vengono poi corrette [D, conoscenza di Claude]. Il livello 1 deve dire cosa lascia fuori.

**Spiegare con parole proprie.** Auto-spiegazione su richiesta: g = 0,55 (IC 0,45–0,65; 64 studi) (Bisra et al. 2018) [A]; domanda in forma interrogativa 0,56 contro imperativa 0,40. Conseguenza: in ogni pagina una domanda «perché…?» a risposta libera, giudicata da Claude.

**Voce mentre si legge.** Narrazione identica al testo sullo schermo **peggiora** l'apprendimento; etichette brevi possono aiutare (Yue, Bjork & Bjork 2013) [B]; principio di ridondanza (Mayer & Fiorella 2021) [A]. Conflitto: Adesope & Nesbit 2012 [A] trovano che testo scritto + parlato in certe condizioni aiuta (ritmo deciso dallo studente, senza figure). Conseguenza: voce **o** testo, non entrambi sulla stessa frase; la voce serve per «ascolta senza guardare» (cammini, cucini).

**Immagini.** Parole + figure pertinenti > solo parole (principio multimediale, Mayer) [A]; dettagli seducenti (figure decorative) peggiorano l'apprendimento (Sundararajan & Adesope 2020, g ≈ −0,33) [A, valore da verificare sul testo]. Conseguenza: solo le figure del libro o schemi che servono al concetto, mai immagini di contorno.

**Errori dell'AI.** Le imprecisioni dette con tono sicuro sono difficili da notare proprio per chi è confuso (rassegne 2025 su LLM in educazione, arXiv 2503.11733, 2509.08862) [D]. Il recupero dal libro migliora ma non elimina gli errori (CMU 2025) [D].

## Valutazione
Costi stimati sui dati del progetto (righe: chunk simili, mascotte 249 righe ≈ 6,3 KB gzip). Token per pagina: istruzioni ~600 + testo della pagina 2.500–3.500 caratteri (~700–1.000 token in italiano) + memoria ~150 = **~1.600 in**; spiegazione 200 / 450 / 800 token secondo il livello + 3–5 domande ~400 = **~600–1.200 out**. Un'unità di 15 pagine ≈ **24 k in + 14 k out**, più la chat. Non costa euro: consuma il piano Claude dell'utente (quota non leggibile, voce 111).

| Opzione | Efficacia [livello] | Costo | Peso / token | Rischi |
|---|---|---|---|---|
| **A. Chat libera con Wind sulla pagina** (estendere la regola :57 a ogni pagina) | Bassa senza paletti: GPT libero −17% all'esame [B] | ~1 h, +200 B in `mascotte.js` | come ora | Fa da stampella; nessuna padronanza; niente salvataggio |
| **B. Lezione a pagine come Gizmo** (spiegazione + domande, livello scelto) | Media: effetto del test [A] + tutor a passi g 0,6–0,76 [A] | ~10 h, chunk nuovo ~350 righe ~5 KB | ~38 k token / unità | 20 domande per pagina = tempo perso [B]; errori dell'AI non controllati |
| **C. Fusione consigliata** (B + paletti di Bastani/Kestin + citazioni di NotebookLM + prerequisiti di Khanmigo + padronanza dell'app) | La più alta tra quelle sostenute dalle prove [A/B]; da misurare con il criterio sopra | ~17–20 h in 8 blocchi (sotto) | ~6–7 KB gzip, tetto proposto 8 KB; ~38 k token / unità | Latenza della pagina (si nasconde precaricando la successiva); fedeltà da misurare sul banco |
| **D. Voce durante la lettura** (tts mentre genera) | Negativa se legge lo stesso testo a schermo [B] | +1,5 h | `tts` ≤ 2.000 caratteri a frase | Contraddice la decisione del 15/12 |

## Proposta di fusione
**Una lezione = una voce del piano (o un intervallo di pagine), una schermata per concetto, avanti/indietro come nel quiz.** Per ogni schermata:
1. **Spiegazione dalle pagine, con citazione.** Claude riceve il testo delle pagine (`testoLibro`) e spiega il concetto al livello scelto; ogni paragrafo porta `[p. N]`; il controllo locale a 0 token verifica che la citazione esista (come il motore quiz). Il testo arriva mentre si scrive (`onText`); la schermata successiva si prepara mentre si legge.
2. **Tre livelli = i tre di `Spiega`**, con il significato chiesto dall'utente: semplice (con «cosa lascio fuori»), medio, dettagliato. Partenza dalla padronanza del concetto: nessuna verifica → medio; padronanza alta → «sintesi e domande» (inversione dell'esperienza [A]). Un tocco cambia livello; la scelta finisce in MemoriaIA (`spiegazioni`) per materia.
3. **Domande di verifica: 1 per concetto della schermata (2–5) + 1 «perché…?» a risposta libera** (auto-spiegazione [A]), mai 20. Risposta prima della spiegazione della soluzione (paletto di Bastani [B]).
4. **Errore → riparazione subito:** Wind rispiega solo il punto sbagliato con un'altra via (livello più semplice o esempio diverso), poi una variante della domanda. Se il concetto ha prerequisiti deboli (padronanza `con:`), li mostra con un ripasso breve (Khanmigo +2,7% [C]).
5. **Criterio per proseguire:** ogni concetto giusto almeno 1 volta (riapprendimento [B]). Wind lo consiglia, **non blocca**: «Avanti» resta sempre attivo.
6. **Esiti → `Cattura.salva`:** padronanza `con:`, FSRS e carte dagli errori come ogni altra verifica. I ripassi dei giorni dopo li fa FSRS, non la lezione.
7. **Approfondimento:** chat con Wind sulla schermata (pagine come contesto, citazioni); a fine lezione un riepilogo e i concetti deboli.
8. **Salvataggio:** record `lezione` sullo schema di `spiegazione` (sincronizzato, offline); nella PWA si rilegge dopo la parte 3 del ponte.

**Scarto dalle richieste originali (con il perché):**
- 20 domande per pagina → 2–5: oltre la prima risposta giusta il guadagno cala e il tempo è meglio speso nei ripassi distanziati [B].
- Modello legato al livello → modello legato al compito: spiegare semplice senza sbagliare è difficile quanto spiegare in dettaglio. `default` per spiegazioni e domande, `complex` per l'approfondimento dopo errori; scelta manuale possibile, con `modelApplied` mostrato.
- Voce mentre genera → no in v1 (ridondanza [B], decisione del 15/12). Se la vuoi: modalità «Ascolta la lezione» a schermo spento, senza testo che scorre.
- Immagini dal web → impossibili (CSP). Al loro posto la pagina del libro con la figura (quando c'è il PDF), spiegata da Claude con `images`. Schemi SVG generati: rimandati, rischio di errori.
- «Specchio» delle 5 ore / settimana → solo il consumo dell'app (chiamate, caratteri, modello) a 5 h e 7 giorni, scritto come stima, non come quota residua.

**Cosa aggiungiamo noi (che le app non hanno):** lezione dentro il piano e collegata alla padronanza per concetto, citazioni verificate a 0 token, riparazione degli errori legata ai prerequisiti, lezioni salvate offline.

## Piano e tattiche
Ogni blocco: test rosso prima, suite dalla radice, `prestazioni.py`, CI sul ramo, prova in Chromium con `sample` finto. Tabella di allineamento ✅/🟡/❌ prima del primo commit di codice.
1. **L0 — Schema e chunk (1 h):** `lezione.js` in `chunks.json` + `TETTI` (8 KB); record `lezione`; test rosso `test/lezione.py` con `sample` finto.
2. **L1 — Schermate dalle pagine (4 h):** divisione in concetti (`IndicePagine`), spiegazione con `onText`, precarico della successiva, citazioni `[p. N]` controllate a 0 token, 3 livelli, avanti/indietro, salvataggio.
3. **L2 — Domande e padronanza (3 h):** 2–5 domande + 1 «perché», risposta prima della soluzione, esiti in `Cattura.salva` → `con:`; criterio «1 giusta per concetto», consiglia e non blocca.
4. **L3 — Riparazione degli errori (2 h):** rispiegazione mirata + variante; prerequisiti deboli; `complex` solo qui; MemoriaIA `spiegazioni` (livello per materia, termini difficili).
5. **L4 — Ingressi e regole ⭐ (1,5 h):** ingresso dalla voce del piano (decisione D5), tasto «Lezione» con `lungo()` (livello, solo domande, riprendi), voce tutorial in `ELENCO`, 360 px, unslop sulla schermata nuova.
6. **L5 — Figure del libro (2 h):** pagina con figura via `pdfInImmagini` + `images` quando c'è il PDF; senza PDF solo testo (dipende dalla Parte 2 del ponte).
7. **L6 — Misura (2 h):** banco di fedeltà su 20 pagine (2 materie, IT + EN), giudice cieco; tasso di citazioni non trovate; tempo alla prima riga.
8. **L7 — Offline nella PWA:** dopo la parte 3 del ponte (lettura delle lezioni salvate). **L8 (facoltativi, se decisi):** modalità «Ascolta» con `tts`; contatore del consumo a 5 h / 7 giorni.

Totale L0–L6: **~15,5 h** di lavoro dell'agente (stima su chunk simili, ±30%); L7–L8 ~3 h. Peso: ~6–7 KB gzip nel chunk nuovo, 0 B in app.js (solo l'ingresso, compensato).

## Decisioni per l'utente
Opzione consigliata in testa.
- **D1 Voce:** (a) niente voce in v1, poi eventuale modalità «Ascolta la lezione» senza testo a schermo · (b) voce mentre genera, come chiesto (contro le prove sulla ridondanza e la decisione del 15/12).
- **D2 Domande per schermata:** (a) 1 per concetto (2–5) + 1 «perché» · (b) fino a 20 come chiesto · (c) numero scelto dall'utente.
- **D3 Criterio per proseguire:** (a) Wind consiglia, «Avanti» sempre attivo · (b) blocco finché ogni concetto non è giusto una volta.
- **D4 Modello:** (a) automatico per compito (`default`; `complex` per l'approfondimento), manuale possibile · (b) legato al livello (semplice → Haiku, dettagliato → Opus).
- **D5 Ingresso:** il menu della voce ha già 6 voci. (a) pulsante «Lezione con Wind» dentro «Studia» (le pagine dello step) + scorciatoia nel tocco prolungato di Wind · (b) «Lezione» al posto di «Avvia timer» nel menu della voce.
- **D6 Ordine:** (a) promemoria/eventi all'AI (piccolo, uso quotidiano) → lezione L0–L6 → ponte parte 3 + L7 · (b) prima la lezione.

## Decisioni prese (15/12/2026, risposte dell'utente)
- **D1 Voce:** niente voce in v1 (consigliata). La decisione «solo dettatura» del 15/12 resta valida; un'eventuale modalità «Ascolta la lezione» senza testo a schermo si valuta dopo.
- **D2 + D3 Domande e criterio:** 1 domanda per concetto (2–5) + 1 «perché…?»; errore → rispiegazione e variante; Wind consiglia di proseguire quando ogni concetto è giusto 1 volta, «Avanti» sempre attivo.
- **D4 Modello:** automatico per compito (`default`; `complex` per l'approfondimento dopo gli errori), forzabile a mano, `modelApplied` mostrato.
- **D5 Ingresso:** pulsante «Lezione con Wind» dentro «Studia» (vista delle pagine dello step) + scorciatoia nel tocco prolungato di Wind; menu della voce del piano invariato.
- **D6 Ordine (approvato il 15/12):** 1) promemoria/eventi interpretati dall'AI; 2) lezione L0–L6; 3) ponte parte 3 + L7 (lezioni offline nella PWA). L'utente approva anche tutte le altre proposte della scheda (fusione e piano).

## Risultati di L6 (16/12/2026): banco di fedeltà e intervento 7
**Metodo.** Strumento `test/corpus/banco_lezione.py` (misura, non CI): percorso vero dell'artefatto (`Lezione.apri` → «Dividi» →
una schermata per concetto → Avanti fino in fondo, Chromium 360 px), `sample` finto che ripete risposte registrate. Le risposte le
ha scritte Claude Sonnet fuori dall'app con il prompt dell'app alla lettera (3 giri: «Dividi», spiegazioni, misura), livello Medio.
20 pagine, 5 lezioni, 4 materie, 2 lingue: biologia (4 pp.), chimica (4), fisica (2) in italiano (testo dell'utente, mai nel repo);
psicologia (5) ed economia (5) in inglese (corpus OpenStax, finestra di 5 pagine dal seme fisso «L6:<libro>», ≥1.800 caratteri a
pagina). 25 schermate, 133 paragrafi, 134 citazioni. Due giudici ciechi (Opus, Sonnet) con `BRIEF` scritto prima: solo pagine e
paragrafi mescolati, senza autore né esiti dei controlli.

**Numeri (IC95% di Wilson):**
| Misura | Valore |
|---|---|
| Citazioni non trovate tra le pagine della lezione | 0/134 (0–2,8%) |
| Paragrafi senza pagina | 0/133 |
| Fedeltà, giudice Opus | 130/133 = 97,7% (93,6–99,2); IT 75/75, EN 55/58 |
| Fedeltà, giudice Sonnet | 132/133 = 99,2% (95,9–99,9) |
| Pagina citata giusta (Opus / Sonnet) | 132/133 / 133/133 |
| Accordo tra giudici | 131/133; κ = 0,49 (pochi casi negativi: κ basso per costruzione) |
| Prima riga, parte dell'app | 58–62 ms la prima lezione (chunk freddo), 10–14 ms le altre; Avanti 0–60 ms (precarico) |
Il tempo del modello non è misurato: nell'artefatto dipende da Claude; nella PWA le chiavi gratuite sono nascoste (13/12) e la
chiave Claude costa. Nella PWA `onText` non c'è: la prima riga arriva a spiegazione finita.

**Errori trovati dai giudici:** 2 dei 3 paragrafi infedeli dicono «le pagine si interrompono qui», ma il seguito è su un'altra pagina
della lezione: il prompt della schermata ha solo le pagine del concetto (`pagDi`). Il terzo è un'analogia non nel libro.

**Intervento 7 (controllo delle parole, `Lezione.controllo`, 0 token).** Per ogni [p. N] le parole chiave del testo che la precede
(`MappaPagine.parole`, la regola dei quiz) che compaiono in qualche pagina della lezione, cercate con `MappaPagine.verifica` sulla
pagina citata e su quelle accanto. Meno di 3 (spiegazione in italiano su un libro inglese): solo i termini originali tra parentesi;
senza, non si giudica. Calibrazione sulle 134 citazioni vere (tutte giuste per i giudici) e su citazioni spostate apposta:
| Caso | IT | EN |
|---|---|---|
| Citazioni giuste: allarmi (⚠/✗) | 0/74 | 2/38 verificabili; 21/59 non verificabili |
| Spostate di 1 pagina: corrette (↔) | 52/74 (70%) | 21/56 (38%) |
| ↔ verso la pagina giusta | 73/73 | |
| Spostate di ≥2 pagine: segnalate | 31/49 (63%; IC 49–75) | 22/58 (38%; IC 27–51) |
Prima versione (le prime 8 parole del paragrafo, come nei quiz): 9 allarmi sulle citazioni giuste; le frasi di contorno («Dalle
pagine si ricostruisce…») e le parole di un'altra lingua abbassavano la quota. Si segnalano ⚠ e ✗: con il solo ✗ le pagine lontane
scoperte in italiano erano il 18%.
Limite: il controllo è lessicale. Un paragrafo che inventa un fatto con le parole della pagina giusta passa; per questo resta il
giudice cieco del banco.

## Risultati di R1 e R2 (16/12/2026): figura vera e «quanto testo» su 5/10/15/20 pagine

**R1, figura vera dal PDF.** 3 pagine di *Neuroscience* (OpenStax, pp. 28–30, figure 1.19 e 1.20), Chromium 360 px, artefatto con `sample` finto (spiegazione scritta a mano). Le pagine con didascalia vanno a Claude come JPEG (137 e 124 kB) e compaiono come miniature toccabili, dentro lo schermo. Problemi visti: la miniatura è la pagina intera larga ~160 px, quindi la figura non si legge; la didascalia OpenStax si porta dietro i crediti («Image credit: … website:»); la riga del modello dice «livello default» (parola inglese, da `nomeModello`).

**Bug trovato e corretto (`fa91fcd`).** «Dividi» chiede le etichette «tra [p. …]» e Claude risponde «[p. 36]» (16 risposte su 16). L'app toglieva solo «p.»: nessuna pagina riconosciuta e ogni concetto riceveva TUTTE le pagine. Ora accetta anche le parentesi e gli intervalli. Effetto: i prompt delle schermate scendono da 2,65 a 0,51 milioni di caratteri sul banco (−81%). Test `lezione_dividi.py`, rosso prima (6/8).

**R2, metodo.** 4 materie e 2 lingue: fisica (dispense IT, ~110 parole/pagina), biologia (slide IT, ~36 parole/pagina), psicologia ed economia (OpenStax EN, ~500 parole/pagina). Finestre di 20 pagine dal seme «R2:<libro>», con lezioni da 5/10/15 pagine prese dall'inizio della stessa finestra. Risposte di Claude Sonnet al posto del modello dell'app, con il prompt alla lettera: Medio su 16 lezioni (89 schermate), Semplice e Dettagliato su quelle da 5 e 20 pagine (43 + 43). Giudici ciechi Opus con il brief scritto prima: divisione (16 casi) e sufficienza (175 casi mescolati, livello nascosto). 40 casi rigiudicati da un secondo giudice.

**A, divisione in concetti.**
| | concetti per 5/10/15/20 pp. | grana secondo il giudice | copertura |
|---|---|---|---|
| fisica IT | 2/4/6/8 | giusta 3, troppo frammentata 1 (5 pp.) | 1,00 |
| biologia IT | 3/4/6/8 | giusta 3, troppo frammentata 1 (5 pp.) | 0,90–1,00 |
| psicologia EN | 3/6/7/8 | troppo accorpata 4/4 | 0,85–0,95 |
| economia EN | 3/5/8/8 | troppo accorpata 4/4 | 0,85–0,92 |
Titoli usabili come nodi di una mappa: 15/16. Causa: il tetto fisso di 2-8 concetti, indipendente dalla quantità di testo. A 20 pagine EN ci sono ~10.000 parole per 8 concetti, cioè ~1.250 parole del libro per concetto.

**B, sufficienza (voto 1-5; ≥4 = basta per capire), spiegazioni distinte** (le lezioni annidate ripetono prompt identici: 175 casi, 137 distinti):
| Livello | parole/schermata | voto | ≥4 (IC95%) | «superficiale» |
|---|---|---|---|---|
| Semplice | 231 | 4,28 | 37/43 = 86% (73–93) | 0 |
| Medio | 343 | 4,76 | 49/51 = 96% (87–99) | 0 |
| Dettagliato | 358 | 4,70 | 43/43 = 100% (92–100) | 0 |
Semplice sui libri EN densi: 17/22 = 77% (57–90). I voti 3 cadono su concetti accorpati (es. linguaggio + concetti + intelligenza in un'unica schermata). Dettagliato è lungo quasi come Medio (+4% di parole) e il giudice lo segna «troppo» 4 volte, su materiale scarno. Accordo tra giudici (40 casi): identico 29, ±1 40/40, sufficiente sì/no 38/40, kappa pesato 0,61.

**Quanto testo.** Totale Medio a 20 pagine: fisica 2.036 parole, biologia 1.452, psicologia 3.270, economia 4.432 (~10–22 min di lettura). Rapporto spiegazione/libro: sulle slide la spiegazione è più lunga del libro (1,8–2,5), sui libri densi scende da 0,48–0,54 (5 pp.) a 0,34–0,40 (20 pp.), e al livello Semplice a 0,22.

**Limiti.** Scrittori e giudici sono modelli Claude: possibile indulgenza verso testi simili ai propri. Manca un giudizio umano. Le risposte non vengono dal modello vero dell'app.

## Interventi 19–24 (16/12/2026, confermati dall'utente) e misura di 22 e 24

**19–21 (`8386b88`).**
- **19:** la miniatura è la fascia della figura, non la pagina intera. La fascia sta tra la didascalia e la riga di corpo più vicina (righe larghe almeno il 45% della pagina); le etichette del disegno sono corte e non la spezzano.
- **20:** `Lettore.didascalia` toglie i crediti.
- **21:** «Claude · Standard/Veloce/Avanzato» al posto di «claude-default».

**22 e 24 (`5b0312a`).**
- **22:** «Dividi» chiede ~1 concetto ogni 500 parole o ogni 2,5 pagine, tra 2 e 16, e ne tiene fino a 16. Pagine fino a 5.000 battute.
- **24:** Dettagliato chiede il perché, i casi limite e i collegamenti, e di restare breve sul materiale scarno.

**Misura, stesse 8 lezioni (5 e 20 pp.), stesso brief, giudici ciechi Opus:**
| | prima (tetto 2-8) | dopo (22) |
|---|---|---|
| concetti 5/20 pp.: fisica, biologia, psicologia, economia | 2-3/8, 3/8, 3/8, 3/8 | 3/9, 3/9, 5/16, 6/16 |
| divisione «giusta» | 2/8 | 7/8 (1 «troppo frammentata»: esercizi di fisica a 5 pp.) |
| «troppo accorpata» | 4/8 | 0/8 |
| copertura | 0,938 | 0,965 |
| rapporto spiegazione/libro, Medio, EN 20 pp. | 0,34–0,40 | 0,58–0,61 |
| parole Medio a 20 pp. EN | 3.270–4.432 (16–22 min) | 5.885–6.458 (29–32 min) |
| sufficienza Medio (≥4) | 49/51 = 96% | campione 22/22 (IC 85–100) |
| Dettagliato rispetto a Medio, parole | +4% | +29–41% sui libri densi; più corto sulle slide (−18% fisica 5 pp.) |
| Dettagliato «troppo» | 4/43 | 0/22 |
Limiti: i giudici sono agenti nuovi a ogni giro, con lo stesso brief; il campione di sufficienza dopo 22/24 è di 44 casi (22 + 22). Il costo dei 16 concetti è il tempo: a 20 pagine dense una lezione Medio dura ~30 minuti di lettura (si riprende dove si era rimasti).

**23, ANNULLATO dall'utente (16/12):** la mappa deve ricollegare tutto (indice, concetti dei quiz), non riassumere la sola lezione: una mappa per lezione sarebbe ridondante con i punti di partenza che esistono già. Proposta che era stata fatta:

**23 (scouting breve, prove già nella scheda delle Mappe del 14/12).**
Lo strumento Mappe ha già i «punti di partenza» (`07-mappaconcetti.ts`: dall'indice e dai concetti dei quiz) e «Ricostruisci a memoria». La mappa della lezione diventa un terzo punto di partenza, senza un secondo editor né un secondo archivio. Il centro è il titolo della lezione; i rettangoli sono i concetti nell'ordine, con la pagina e il colore della padronanza. Le prove: costruire la mappa (g = 0,72) rende più che studiarla già fatta (g = 0,43; Schroeder et al. 2018 [A]). Le app che generano mappe dai PDF con l'AI producono quindi un oggetto da guardare, cioè lo studio passivo. La proposta perciò è: a fine lezione «Ricostruisci la mappa» (titoli nascosti da riscrivere, legami da tracciare a mano), 0 token.

## Fonti
- Kestin et al. 2025, AI tutoring outperforms in-class active learning, *Scientific Reports* — https://pmc.ncbi.nlm.nih.gov/articles/PMC12179260/
- Bastani et al. 2025, Generative AI without guardrails can harm learning, *PNAS* 122(26) — https://ideas.repec.org/a/nas/journl/v122y2025pe2422633122.html · https://knowledge.wharton.upenn.edu/article/without-guardrails-generative-ai-can-harm-education
- Khan Academy, How we're building a better AI tutor (2026) — https://blog.khanacademy.org/?p=21314 · Common Sense Media — https://www.commonsensemedia.org/ai-ratings/khanmigo
- Gemini Guided Learning — https://blog.google/outreach-initiatives/education/guided-learning/ · https://support.google.com/gemini/answer/16448384
- Gizmo — https://techpoint.africa/guide/gizmo-ai-review/ · https://toolsforhumans.ai/ai-tools/gizmo · https://apps.apple.com/us/app/gizmo-ai-tutor/id1610516671
- Study modes a confronto — https://www.tomsguide.com/ai/i-tested-chatgpt-5-study-mode-vs-claude-learning-mode-with-7-prompts-heres-the-winner · https://www.whytryai.com/p/ai-study-modes
- VanLehn 2011; Kulik & Fletcher 2016 (sintesi) — https://arxiv.org/pdf/2511.04997 · https://journals.sagepub.com/doi/abs/10.3102/0034654315581420
- Adesope, Trevisan & Sundararajan 2017, Rethinking the use of tests — https://education.wsu.edu/documents/2018/01/rethinking-use-tests.pdf/
- Szpunar, Khan & Schacter 2013 — https://pmc.ncbi.nlm.nih.gov/articles/PMC3631699 · Welhaf et al. 2022 — https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8964911/
- Kulik, Kulik & Bangert-Drowns 1990, mastery learning — https://www.academia.edu/81783373/Effectiveness_of_Mastery_Learning_Programs_A_Meta_Analysis
- Riapprendimento successivo, criterio — https://link.springer.com/article/10.1007/s10648-023-09809-2 · https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-successive-relearning-dunlosky-greve-badali-wissman-rawson.pdf
- Inversione dell'esperienza — https://www.doi.org/10.1007/S10648-007-9054-3 · https://d-nb.info/1398457086/34
- Bisra et al. 2018, self-explanation — https://doi.org/10.1007/s10648-018-9434-x
- Ridondanza — https://sites.lifesci.ucla.edu/psych-bjorklab/wp-content/uploads/sites/13/2016/07/YueBjorkBjork2013_redundancy.pdf · https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2023.1148035/full
- LLM in educazione, errori e affidamento — https://arxiv.org/pdf/2503.11733 · https://arxiv.org/pdf/2509.08862 · https://arxiv.org/abs/2509.16772v1
- Contratto artefatto 0.2.110, capacità `sample` (`onText`, `modelTier`, `model`/`effort`, `images`, `webSearch`) e `tts` — `describe_capabilities` [C]
