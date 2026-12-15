# Scouting — «A lezione con Wind» (15/12/2026)

## Domanda
Lo studente arriva a un'unità del piano e deve **capire** le pagine prima di esercitarsi. Oggi l'app lo fa esercitare (quiz, flashcard, mappe) ma non gli spiega.
Chi: l'utente, da telefono, nell'artefatto Claude (l'AI c'è solo lì, voce 103); lezioni salvate da rileggere anche nella PWA, offline.
Criteri per dire che funziona (misurabili, confronto entro soggetto per unità):
- **Ritenzione:** sulle unità studiate con la lezione, % di risposte giuste nel quiz della stessa unità a ≥ 2 giorni ≥ quella delle unità senza lezione (oggi la misura già esiste: padronanza per concetto `con:`).
- **Fedeltà:** 0 affermazioni senza riscontro nelle pagine su un campione di 20 pagine di 2 materie e 2 lingue (controllo con citazione locale a 0 token + giudice cieco).
- **Tempo:** prima pagina leggibile entro 3 s (testo in arrivo con `onText`), pagina successiva già pronta quando si tocca «Avanti».

## Già nel progetto
(PLACEHOLDER)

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
(PLACEHOLDER)

## Proposta di fusione
(PLACEHOLDER)

## Piano e tattiche
(PLACEHOLDER)

## Decisioni per l'utente
(PLACEHOLDER)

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
