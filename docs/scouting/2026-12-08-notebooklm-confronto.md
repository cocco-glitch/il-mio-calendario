# Scouting — confronto con NotebookLM / Gemini Notebook (08/12/2026)

> Stato: **decisa dall'utente il 08/12** (vedi «Decisioni prese»), nessun codice scritto. Voci NB-1…NB-9 in `docs/architettura/tabella-di-marcia.md`, sezione «Ondata 3b — Quaderno di studio».

## Domanda
Quali meccanismi di NotebookLM (rinominato «Gemini Notebook» il 16/07/2026) aiutano davvero lo studente della nostra app, e quali si possono fare **gratis**: senza server, dal browser, con le chiavi gratuite già nel pool (`src/07-ia.ts:29-35`) o a 0 token? Criterio misurabile per ogni voce: funziona con chiave gratuita o senza AI, ha una prova di efficacia ≥ [B], non crea un doppione (regola ⭐ di allineamento).

## Limiti di questo scouting (da leggere prima)
- **I due video non li ho visti.** Sono «How to Study Anything with NotebookLM (Full System)» di James Blue (TBKjg9ObgY4) e «Use Gemini Notebook better than 99% of people (Beginner to Pro)» di Penolopie (X8TRhXvxJvU); titoli e autori sono presi dall'oEmbed di YouTube.
  - Da questo contenitore YouTube risponde con un captcha («Sign in to confirm you're not a bot»), che non ho aggirato. I sottotitoli non sono scaricabili.
  - Dei video ho solo frammenti di riassunti di terzi, tramite il motore di ricerca: livello **[D]**.
  - Se incolli le trascrizioni (YouTube → «…» → «Mostra trascrizione»), rifaccio la parte sui video.
- Le pagine ufficiali di Google non sono leggibili da qui (rete limitata). Le funzioni sono ricostruite dalla ricerca web, quasi tutte di livello **[D]**. Le quote del piano gratuito cambiano spesso e le fonti si contraddicono.
- **Prova con la tua chiave Gemini (08/12, 4 chiamate):**
  - endpoint compatibile OpenAI: 67 modelli visibili, tra cui `gemini-3.8-flash-tts`, `gemini-3.8-flash-lite-tts`, `gemini-2.5-flash-preview-tts` e `gemini-embedding-001`/`-2`;
  - **embedding funzionanti** (vettori da 3.072);
  - il modello TTS accetta la chiamata ma l'audio richiede l'endpoint nativo (`x-goog-api-key`), non provabile da qui: **TTS gratuito [?]**;
  - la ricerca Google («grounding») non è disponibile sull'endpoint compatibile: **[?]**, da provare dal browser.

## Cosa mostrano i video (frammenti, [D])
- **Video 1, James Blue — un «sistema» di studio:**
  1. carica le tue fonti;
  2. fai rispondere l'AI solo da quelle, con citazioni cliccabili;
  3. «priming» prima della lezione;
  4. guida di studio in modalità «study guide» per **metterti alla prova**, non per rileggere. Avverte che rileggere dà un falso senso di comprensione;
  5. domande «perché?» all'audio interattivo.
- **Video 2, Penolopie:**
  - risposte ancorate alle fonti con citazioni verificabili;
  - **un quaderno per progetto**: se diventa troppo largo, va diviso;
  - «Configure chat» con modi Default / Learning Guide / Custom e lunghezza della risposta;
  - riuso del contesto («context engineering», Gems).

## Come funziona NotebookLM (interfaccia e funzioni, [D] salvo dove indicato)
- **Interfaccia a 3 pannelli:** **Fonti** (caselle per scegliere su quali rispondere) · **Chat** (risposte con numeri di citazione che aprono il brano) · **Studio** (un tocco per generare). Il modello mentale è uno solo: *metti fonti → chiedi → genera*. È il suo punto di forza principale.
- **Prodotti del pannello Studio:**
  - Audio Overview: 4 formati (Deep Dive a 2 voci, Brief a 1 voce sotto i 2', Critique, Debate), 80+ lingue; lunghezza e modo interattivo («Join», domande a voce) solo in inglese;
  - Video Overview, Mind Map, Report (guida di studio, briefing, FAQ, timeline), Flashcard, Quiz (da 03/2026 con progresso salvato e «Got it/Missed it»; poi risposta breve, scelta multipla, completamento), Infografica, Slide, Tabella dati.
- **Ricerca:** «Discover sources» / Deep Research. Cerca sul web, costruisce un rapporto con citazioni e lo importa come fonte. Circa 10 al mese sul gratuito.
- **Piano gratuito (fine 2026):** 100 quaderni, 50 fonti per quaderno, ~50 domande al giorno, ~3 overview audio/video al giorno, 10 al giorno tra mappe, flashcard, quiz e report. Le fonti dicono anche che i contatori fissi sono stati sostituiti da un «budget» unico: **conflitto [D]**.
- **Punti deboli:**
  - flashcard e quiz senza ripasso spaziato vero;
  - niente piano né calendario;
  - solo online, con account Google;
  - i prodotti generati sono da guardare o ascoltare (passivi);
  - interattivo e lunghezze solo in inglese;
  - tetti giornalieri;
  - nessuna misura della padronanza.

## Già nel progetto (inventario verificato nel codice)
| Area | Stato | Dove |
|---|---|---|
| Fonti PDF (dispositivo/Drive), OCR Tesseract a 0 token | ✅ | `src/su-richiesta/07-bibliotecaui.ts:90,129`; `07-ocrpdf.ts:1-12` |
| Google Docs/Slides/txt da Drive | 🟡 solo nel vecchio «Crea quiz», non in Biblioteca | `src/06-trova.ts:95`; `src/07-creaquiz.ts:76` |
| URL web, YouTube | ❌ | — |
| Ricerca nei libri BM25 per pagina, 0 token | ✅ (ma solo dentro gli strumenti) | `src/su-richiesta/07-indicepagine.ts:5` |
| Citazione → apre la pagina del libro | ✅ | `src/07-sezionispiegazione.ts:33` (`apriPaginaCitata`) |
| Chat che risponde dalle fonti | ❌ L'assistente trasforma frasi in azioni dell'app | `src/su-richiesta/07-assistenteai.ts:12-21,96` |
| Spiegazione AI di una domanda (breve/media/dettagliata) | ✅ | `src/07-spiegazioni.ts:21-23,159` |
| Tono del tutor | 🟡 3 toni fissi + per archetipo, niente testo libero | `src/07-dominio.ts:25-31,139,153` |
| Tutor che fa domande (Feynman) | 🟡 solo sugli appunti | `src/07-appunti.ts:545-555` |
| Riassunti/guide/FAQ/glossario dalle fonti | ❌ (Cornell: riassume lo studente, l'AI controlla) | `src/07-appunti.ts:445,507` |
| Mappe mentali visuali | ❌ (mappe = pagine PDF, unità del piano in elenco) | `07-mappapagine.ts`, `07-mappapiano.ts` |
| Audio: registrazione + trascrizione Whisper (Groq) | ✅ | `src/su-richiesta/07-audio.ts:5-11`; `src/07-ia.ts:697` |
| Sintesi vocale / podcast | ❌ (`speechSynthesis`: 0 occorrenze; i modelli TTS sono esclusi: `src/07-ia.ts:106`) | — |
| Flashcard FSRS-5, import/export Anki/Quizlet | ✅ superiore | `src/07-fsrs.ts`; `src/07-carte.ts:290,401,423` |
| Quiz: 5 tipi, revisore cieco, simulazioni a tempo, prova a freddo | ✅ superiore | `07-cervelloquiz.ts`; `07-simulazioni.ts`; `07-freddo.ts` |
| Certezza × correttezza, ipercorrezione, fatica e de-load | ✅ unico | `src/07-neuro.ts:6-10,80-88,151`; `07-pianificatore.ts` |
| Piano di studio, calendario, Google Calendar, notifiche | ✅ unico | `07-pianiai.ts`; `06-gcal.ts`; `06-notifiche.ts` |
| Modalità 100% senza AI, ospite, offline | ✅ unico | `src/07-dominio.ts:162,397`; `src/07-locale.ts` |
| Appunti Markdown con carte `::`, scrittura a mano letta dall'AI | ✅ unico | `src/07-appunti.ts`; `src/07-mano.ts` |
| Salvare una risposta AI come appunto | ❌ | — |
| Embedding / RAG semantico | ❌ (si usa BM25) | `src/07-ia.ts:106` li esclude |
| Condivisione | ❌ (2 account, niente collaborazione) | `src/06-drive.ts:29` |

## Confronto in 5 colonne
### Cosa abbiamo IN PIÙ (NotebookLM non ce l'ha)
- **Ripasso spaziato vero (FSRS-5)** e **matrice certezza × correttezza con ipercorrezione**.
  - Pratica di recupero: g = 0,50 [A] (Rowland 2014) e g = 0,61 [A] (Adesope et al. 2017).
  - Spaziatura [A] (Cepeda et al. 2006).
  - NotebookLM ha quiz e flashcard ma senza calendario dei ripassi [D].
- **Piano di studio + calendario + notifiche**, con circuit breaker della fatica.
- **Funziona senza AI e offline** (0 token, algoritmi locali); in NotebookLM ogni cosa passa dal server.
- **Misura della padronanza** per concetto, registro degli errori, prova a freddo, simulazioni d'esame a tempo.
- **Scrittura a mano, appunti con carte, trascrizione delle lezioni (Whisper)**, calcolatrice, tabelle.
- **Pool di 5 fornitori gratuiti con rotazione**: nessun tetto unico come i ~50 messaggi al giorno.

### Cosa abbiamo UGUALE (o quasi)
- Fonti PDF da dispositivo e Drive; OCR.
- Quiz e flashcard generati dalle fonti, con citazione della pagina.
- Citazione cliccabile che apre il libro alla pagina (`apriPaginaCitata`).
- Tono del tutor configurabile (più povero: 3 toni fissi contro testo libero).

### Cosa ha NotebookLM in più (ci manca)
1. **Chat ancorata alle fonti** con citazioni e scelta delle fonti per domanda: *la funzione centrale, a noi manca del tutto*.
2. **Mappa mentale** generata dalle fonti.
3. **Audio Overview** (podcast a 2 voci) e Video Overview.
4. **Report**: guida di studio, briefing, FAQ, glossario, timeline.
5. **Discover / Deep Research**: cerca sul web e importa come fonte.
6. **Fonti web e YouTube**, testo incollato in Biblioteca.
7. **Istruzioni libere per quaderno** (Learning Guide socratica, Custom).
8. Infografiche, slide, tabella dati; condivisione dei quaderni; audio interattivo a voce.
9. **Interfaccia a 3 pannelli** con un solo modello mentale; da noi le stesse cose sono sparse in 6 schede (vedi sotto).

### Cosa abbiamo di RIDONDANTE (verificato nel codice e già in parte in tabella)
| Gruppo | Doppioni | Già tracciato |
|---|---|---|
| Archivi dei quiz | `qcreato`, `modq`/`propq`, banca in localStorage, `domanda`, `.imcpack`, IndexedDB della coda, innesti: **7** | R8 U-030, U-073, U-075 |
| Generatori di quiz | CreaQuiz, AIGen, CervelloQuiz, Centro + master prompt, QuizPiano (5 modi), coda, GenEsercizi: **7 ingressi** | R8 U-074 |
| Piani | generatore `gen-`, PianiAI, `07-pianoclassico.ts` (chunk **non più caricato** dall'interfaccia: codice morto) | R9, Accorgimento 5 |
| Lettori PDF | `07-lettore.ts` e `07-fontistudioui.ts` (letture salvate in due posti) | R10 U-052 |
| Selettori di file | `Dominio.scegliFile` e la sua copia `scegliFileIndice` (`07-conservati.ts:109`), più circa 15 `input file` | R10 U-052, U-053 |
| Testo libero | Note e Appunti, due archivi | R17 U-059 |
| «Studia» | card Studia ora, Studio › Ripassa, widget di Oggi | U-055, U-096 |
| Prompt esterno | master prompt e dossier per un Gemini **esterno** (`07-masterprompt.ts`, `07-dossier.ts`): con una chat interna diventano un secondo percorso per la stessa cosa | nuovo (vedi NB-1) |

### Funzioni «inutili»: cosa si può dire con onestà
- **Non c'è un dato d'uso**: l'app non conta quali pulsanti usi. Chiamare inutile una funzione senza quel dato è un'opinione [?].
- **Codice morto certo:** `07-pianoclassico.ts` non caricato; i 26 file mai citati dell'Accorgimento 5.
- **Doppioni certi:** la tabella sopra. Si tolgono unificando (R8, R10, R17), non cancellando a caso.
- **Proposta (0 token, S):** contatore locale d'uso per azione, solo sul dispositivo, mai inviato. Dopo 4 settimane la «rassegna delle funzioni» (Accorgimento 5) si fa sui dati veri.

## Interfaccia a confronto
| Aspetto | NotebookLM | Noi (360 px, `docs/inventario-controlli.json`) |
|---|---|---|
| Modello mentale | 1 (fonti → chiedi → genera) | Diversi: le stesse funzioni di studio sono in Studio, Biblioteca, Appunti, Oggi |
| Generare qualcosa | 1 tocco nel pannello Studio | 3 tocchi (Studio → ＋ Crea → tipo → fonte), 7 ingressi diversi per i quiz |
| Schermata più affollata | pochi controlli per pannello [D] | Agenda 110 controlli, Altro › Studio 44, Aspetto 35 (regola ⭐ violata, R12) |
| Fonti selezionabili per domanda | sì | solo per creare un piano |

**Lezione per noi:**
- Non va copiata l'interfaccia. Va copiato il **principio**: un solo contenitore per materia, in cui fonti, domande e prodotti stanno insieme.
- Da noi quel contenitore esiste già: la **pagina del libro/materia in Biblioteca** (R10, «Biblioteca sorgente unica»).

## Cosa dice la ricerca (per decidere *come* farle)
- **Mappe concettuali** (Schroeder, Nesbit, Anguiano, Adesope 2017/18, 142 effetti, n = 11.814) [A]:
  - effetto medio g = 0,58;
  - **costruirle** vale g = 0,72; **studiarle già fatte** vale g = 0,43.
  - → la nostra mappa deve poter essere **completata dallo studente**: nodi nascosti da riempire, collegamenti da tracciare. Non solo una mappa da guardare come in NotebookLM.
- **Ascoltare contro leggere** (Clinton-Lisell, *Review of Educational Research* 2022, 46 studi, n = 4.687) [A]:
  - differenza complessiva nulla, g = 0,07, p = 0,23;
  - la lettura vince quando il ritmo è libero (g = 0,13) e sulle domande inferenziali (g = 0,36).
  - → il podcast serve per il **tempo morto** (tragitti, cucina), non al posto dello studio.
- **Test intercalati in una lezione registrata** (Szpunar, Khan, Schacter, *PNAS* 2013) [B, conoscenza di Claude, non riverificata oggi]: meno mente vagante, più apprendimento.
  - → il nostro audio si **ferma e fa una domanda** presa dalla banca quiz. È questo che lo rende migliore di un podcast passivo.
- **Rileggere e riassumere passivamente hanno bassa utilità** (Dunlosky et al. 2013) [A]: lo dice anche il video 1.
  - → la «guida di studio» la facciamo **attiva**: prima la domanda (pre-test), poi la risposta con la citazione.
- **Effetto generazione** (Bertsch et al. 2007, d ≈ 0,40) e **autospiegazione** (Bisra et al. 2018, g ≈ 0,55) [A, conoscenza di Claude]:
  - → tutor socratico che chiede, non che spiega; estende il nostro Feynman.
- **Dettagli seduttivi** (Rey 2012, d negativo) [A, conoscenza di Claude]: video, infografiche e slide generate aggiungono forma più che sostanza.
  - → **scartati**, oltre che costosi.

## Fattibilità gratis (senza server, dal browser)
| Meccanismo | Come si fa gratis | Token | Prova del «gratis» |
|---|---|---|---|
| Chat ancorata alle fonti | BM25 già pronto sceglie ~6 pagine, poi una chiamata al ruolo «genera» con l'obbligo di citare `[p. N]`, citazioni cliccabili via `apriPaginaCitata`. Senza AI: mostra i brani BM25 (0 token) | ~5k in + 0,5k out per domanda | Groq gpt-oss-120b: 1.000 RPD ma **200k token al giorno** (`src/07-ia.ts:266`), quindi circa **36 domande al giorno** solo su Groq, più Gemini. Pool gratuito [C] |
| Ricerca semantica (opzionale) | `gemini-embedding-001` | 1 chiamata per pagina all'indicizzazione | **provato oggi con la tua chiave: funziona** (3.072 dimensioni, ~12 KB per pagina; da ridurre a 768 = 3 KB) |
| Mappa concettuale | struttura dall'**indice del libro** e dalle unità del piano (già nostri), colori dalla padronanza, SVG nostro in un chunk | 0 (AI opzionale per i collegamenti trasversali) | niente da provare |
| Ripasso audio | Web Speech API `speechSynthesis` (voci italiane del sistema, offline) + copione a 2 voci in 1 chiamata AI + pause con domanda | 0 per la voce; ~6k in + 2k out per il copione | voci di sistema gratis [C]; voce Gemini TTS **[?]** da provare dal browser |
| Guida attiva / glossario | domande prima, risposte con citazione; glossario dai termini dell'indice | 1 chiamata, o 0 per il glossario | pool gratuito |
| Tutor socratico + istruzioni per materia | prompt «Learning Guide» + campo libero per materia | come la chat | pool gratuito |
| Fonti: testo incollato, Google Docs in Biblioteca | codice già presente in CreaQuiz, da spostare | 0 | Drive già autorizzato |
| Fonti: pagina web | CORS: dal browser molte pagine non si leggono **[?]** | 0 | da misurare |
| Ricerca web «normale» | Wikipedia API (gratis, senza chiave) [C]; per medicina **Europe PMC / PubMed E-utilities** (gratis) [C, CORS **[?]**] | 0 | da misurare |
| Deep research | ciclo: piano delle query → ricerca → lettura → sintesi con citazioni → «importa come fonte». Gemini con ricerca Google **[?]** (quota gratuita non confermata) | 5–15 chiamate per ricerca | Groq Compound: la ricerca web **ora è a pagamento** (5 $ ogni 1.000 richieste [D]) → scartato |
| Fonti YouTube | da browser e da server cloud YouTube chiede il captcha (visto oggi) | — | ❌ scartato |
| Video, slide, infografiche | — | molti | ❌ scartati (costo + dettagli seduttivi) |

## Proposta di fusione
- **Il «Quaderno» = la pagina della materia/libro in Biblioteca.** Tre zone, come principio e non come copia grafica: **Fonti** (libri, appunti, registrazioni) · **Chiedi** · **Crea**.
- **«Crea» assorbe i 7 ingressi dei quiz** (R8 U-074). Le voci nuove ci entrano accanto a quiz e carte: mappa, ripasso audio, guida attiva.
- **Così le funzioni nuove riducono i doppioni invece di aggiungerne** (regola ⭐ di allineamento).
- **Da NotebookLM prendiamo:**
  - risposte solo dalle fonti con citazione;
  - scelta delle fonti per domanda;
  - generazione a un tocco;
  - un quaderno per tema.
- **Aggiungiamo noi:**
  - mappa da completare;
  - audio con domande intercalate che finiscono in FSRS;
  - guida attiva;
  - tutto anche a 0 token;
  - la padronanza colora mappa e guida.

## Piano e tattiche (in tabella di marcia, «Ondata 3b — Quaderno di studio»)
Ordine consigliato: prima ciò che pesa di più sull'apprendimento e costa meno.
1. **NB-1 Chiedi ai tuoi libri** (L): chat con citazioni, scelta delle fonti, «Salva come appunto», ripiego a 0 token con i brani.
   - Test: risposta con ≥ 1 citazione valida su un libro di prova; domanda fuori dalle fonti → «le fonti non lo dicono».
2. **NB-2 Mappa concettuale** (M): dall'indice + padronanza; modo «completa» con nodi nascosti, che vanno nel ripasso.
   - Test: mappa a 360 px senza sovrapposizioni; mutazioni.
3. **NB-3 Ripasso audio** (M): Web Speech, copione a 2 voci, pause-domanda che aggiornano FSRS.
   - Test: con `speechSynthesis` simulato, la pausa arriva e la risposta entra in FSRS.
4. **NB-4 Tutor socratico e istruzioni per materia** (M): estende Feynman e il tono di `07-dominio.ts`.
5. **NB-5 Guida attiva e glossario** (M): pre-test, risposta con citazione, glossario a 0 token dall'indice.
6. **NB-6 Fonti nuove in Biblioteca** (M): testo incollato, Google Docs/Slides (spostati da CreaQuiz); pagina web solo se il CORS lo permette.
7. **NB-7 Ricerca** (L): Wikipedia + Europe PMC/PubMed, poi deep research con import come fonte. Prima prove reali delle chiavi e del CORS.
8. **NB-8 Contatore d'uso locale** (S): base dati per l'Accorgimento 5 (funzioni inutili).
- **Voce Gemini TTS** (S, sotto NB-3): solo dopo la prova dal browser che sia gratuita.
- **Scartati:** Video Overview, slide, infografiche, fonti YouTube, condivisione dei quaderni, audio interattivo a voce (Web Speech Recognition non è affidabile su iPad [D]).
- **Stima (unità della tabella: S 1,5 h, M 5 h, L 12 h):** 2 L + 5 M + 1 S = **50,5 h di piano**, **≈ 12–25 h di orologio** con il rapporto 0,24–0,5 misurato.
- **Peso:** tutto in chunk su richiesta; `app.js` non sale (margine 3.705 B).

## Decisioni prese (utente, 08/12/2026)
1. **Quando:** opzione A, dopo R8 e R10.
2. **Ordine:** NB-1 → NB-8 confermato.
3. **Chat:** solo ricerca locale (BM25), **niente embedding**: l'app deve essere il più privata possibile. Le pagine scelte vanno comunque al fornitore AI per la risposta; il ripiego a 0 token (solo brani) resta del tutto locale.
5. **Interruttore «📱 Solo sul telefono» in NB-1** (utente, 08/12): acceso, la chat non chiama nessun fornitore e risponde con i brani BM25 citati. È sempre acceso (e bloccato) in modalità 100% senza AI, predefinito acceso con Strict Privacy. Non è un'impostazione nuova in Altro: vive accanto al campo della domanda e riusa `senzaAI`/`strictPrivacy`, quindi niente doppione (regola ⭐ di allineamento).
4. **Fonti di ricerca per materia:** scartata per ora. Al posto della sola medicina, un catalogo per ogni materia (filosofia, storia, lettere, geostoria, geografia…) diventa **NB-9, da fare alla fine**. NB-7 parte con fonti generali (Wikipedia).

## Decisioni per l'utente (testo della proposta, conservato)
1. **Quando:** (A, consigliata) dopo R8 e R10, perché il Quaderno si appoggia all'archivio unico e alla Biblioteca come sorgente unica: niente lavoro da rifare. (B) Anticipare subito dopo R9 solo NB-2 (mappa) e NB-3 (audio), che dipendono poco dagli archivi.
2. **Ordine NB-1…NB-8:** confermi o sposti?
3. **Chat:** solo BM25 (0 costi di indicizzazione) o anche embedding Gemini (funzionano con la tua chiave, ma Gemini gratuito addestra sui dati e Strict Privacy lo esclude)?
4. **Medicina:** come fonti di ricerca Europe PMC/PubMed, o anche web generico?

## Fonti
- Video: YouTube oEmbed TBKjg9ObgY4 e X8TRhXvxJvU (titolo e autore) [C]. Riassunti di terzi, solo frammenti: https://lilys.ai/en/notes/notebooklm-20260813/notebooklm-full-study-system, https://youtubesummary.com/summary/X8TRhXvxJvU [D].
- Rinomina e funzioni: https://siliconangle.com/2026/07/16/google-rebrands-notebooklm-gemini-notebook-focusing-ecosystem-accessibility/ [D]; https://workspaceupdates.googleblog.com/2026/03/new-ways-to-customize-and-interact-with-your-content-in-NotebookLM.html [C, letto solo tramite la ricerca]; https://blog.google/innovation-and-ai/products/gemini-notebook/new-study-tools-september-2026/ [C, idem]; https://capturewhitespace.com/journal/gemini-notebook-setup-and-interface [D]; https://cdil.bc.edu/resources/google-ai/adding-custom-instructions-in-notebooklm/ [D].
- Audio Overview e limiti: https://recast.studio/blog/how-to-create-notebook-lm-podcast, https://notebooklm-guide.com/notebooklm-audio-overview-limits/, https://elephas.app/blog/notebooklm-source-limits, https://freeacademy.ai/blog/notebooklm-free-vs-plus-2026 [D, in conflitto tra loro].
- Groq Compound, strumenti a pagamento: https://www.usagepricing.com/blueprint/activity/groq-2026-01-22-built-in-tools-pricing [D].
- Mappe: Schroeder et al., Educ. Psychol. Rev., https://link.springer.com/doi/10.1007/s10648-017-9403-9 [A]; Nesbit & Adesope 2006, https://sfu.ca/~jcnesbit/articles/nesbitadesope2006.htm [A].
- Ascolto/lettura: Clinton-Lisell 2022, Rev. Educ. Res., https://login.x-mol.com/paper/1476650676912693248 [A]; lettura+ascolto 2023, https://commons.und.edu/ehb-fac/75 [A].
- Conoscenza di Claude (non riverificata in questa sessione): Rowland 2014; Adesope et al. 2017; Cepeda et al. 2006; Dunlosky et al. 2013; Bertsch et al. 2007; Bisra et al. 2018; Szpunar et al. 2013; Rey 2012.
- Codice: inventario del 08/12 con `file:riga`, verificato a campione (`speechSynthesis` 0 occorrenze; Whisper `src/07-ia.ts:697`; BM25 `07-indicepagine.ts:5`; `apriPaginaCitata` `07-sezionispiegazione.ts:33`).
