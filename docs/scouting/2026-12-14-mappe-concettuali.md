# Scouting — Mappe concettuali sul modello di NotebookLM (14/12/2026)

> Stato: **decisa dall'utente il 14/12** (vedi «Decisioni prese»). Nessun codice scritto. La proposta C qui sotto è superata dall'idea dell'utente: la mappa la **costruisce lo studente**.

## Domanda
Lo studente vuole una mappa che mostri **i concetti del libro e come si collegano**, non solo i titoli dell'indice, generata dalle fonti
caricate come fa NotebookLM. Serve a orientarsi in un capitolo prima di studiarlo e a ripassarlo dopo.
Criterio di fatto (misurabile):
- su 2 libri di materie diverse, uno in italiano e uno in inglese (regola ⭐ dell'universalità), ≥ 90% dei nodi ha la citazione «p. N» verificata nel testo;
- a 360 px la mappa non scorre in orizzontale e ogni nodo è toccabile (44 px);
- i nodi sbagliati nel modo «ricostruisci» entrano nel ripasso FSRS;
- costo ≤ 1 chiamata AI per capitolo, e 0 token senza AI.

## Già nel progetto
- **NB-2 «Mappa del libro»** (`src/su-richiesta/07-mappaconcetti.ts`, 159 righe; chunk `mappa-concetti.js`, tetto 5 KB in `test/prestazioni.py:74`; test `test/nb2_mappa.py`). Fatta il 10/12:
  - albero dalla **numerazione dell'indice** (capitolo → sezione → sottosezione);
  - colori della padronanza: quiz che citano le pagine, poi FSRS dei concetti `con:`;
  - modo «Completa la mappa»: fino a 8 argomenti nascosti, prima i deboli; i sbagliati vanno nel mazzo «🗺️ Mappe dei libri»;
  - tocco sul nodo → `MenuLungo.argomento` (apri la pagina, correggi). Ingresso dalla Panoramica del libro in Biblioteca.
- **Manca rispetto a NotebookLM:** i **concetti dentro le sezioni** (oggi ci sono solo i titoli), le **relazioni** fra concetti, l'**espandi/chiudi** dei rami e il **tocco → spiegazione dalle fonti**.
- **Concetti** (`src/su-richiesta/07-concetti.ts`): le domande AI portano già un campo `concetto` (contratto quiz v3/v4), che ha una memoria FSRS `con:`. È una fonte di nodi a 0 token, ma solo per i capitoli che hanno già dei quiz.
- **NB-1 «Chiedi ai tuoi libri»** (chat con ricerca BM25 locale e citazioni): progettata (`docs/architettura/tabella-di-marcia.md:236`), **non costruita**. Il «tocco sul nodo → domanda alla chat» di NotebookLM dipende da questa.
- Decisioni già prese (08/12, `docs/DECISIONI.md:574-580`): solo ricerca locale BM25, niente embedding (privacy); la mappa deve poter essere **completata dallo studente**, non solo guardata (`docs/scouting/2026-12-08-notebooklm-confronto.md:138`).

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| NotebookLM (Google) | Mappa mentale generata dall'AI da tutte le fonti del quaderno; rami che si aprono e chiudono, «apri/chiudi tutti»; tocco su un nodo → domanda nella chat, con citazioni | Navigazione per argomenti; dal nodo alla spiegazione citata in 1 tocco | Non si può modificare; da guardare, non da costruire; non c'era nell'app per telefono (supporto Google); niente legame con la padronanza | support.google.com/notebooklm/answer/16212283 [C]; Medium, 02/2026 [D] |
| Mapify (team Xmind) | Mappa mentale dall'AI da PDF, video e lezioni; esportazione in PNG/PDF/Markdown | Veloce, molti formati in ingresso | Riassunto da guardare; da circa 9,99 $ al mese | App Store, mapify.so [C, pubblicità del produttore] |
| Algor Education | Mappa **concettuale** modificabile da testo, file, foto e audio, con flashcard e quiz | Pensata per studiare; la mappa si modifica | Dichiarazioni del produttore, nessun dato indipendente | algoreducation.com [C] |
| Xmind AI | Mappe mentali e concettuali, flashcard e quiz dai documenti | Strumento di disegno completo | Generico, non legato a un piano di studio | recensioni di terzi [D] |
| CmapTools (IHMC, Novak) | Mappa concettuale a mano: concetti, **frasi di collegamento**, collegamenti trasversali | È il modello teorico di riferimento | Nessuna AI; lento da costruire a mano | Novak e Cañas 2006 [C] |

## Cosa dice la ricerca
- **Costruire una mappa batte studiarla:** costruirla g = 0,72, studiarne una già fatta g = 0,43; effetto medio g = 0,58. Meta-analisi di 142 effetti, n = 11.814. Schroeder, Nesbit, Anguiano e Adesope, *Educ Psychol Rev* 30, 2018 [A]. → Una mappa da guardare come quella di NotebookLM vale circa 0,43; una da costruire o completare vale di più.
- **Recuperare dalla memoria batte la mappa fatta con il libro aperto:** al test finale, recupero 67% contro mappa concettuale 45%. Karpicke e Blunt, *Science* 331, 2011 [B]; revisione WWC: 1 studio, 80 studenti.
- **Una mappa fatta a memoria è un esercizio di recupero:** costruita senza il testo, vale quanto scrivere a memoria un paragrafo. Il vantaggio viene dal recupero, non dal formato. Blunt e Karpicke, *J Educ Psychol* 106, 2014 [B].
  - Aggiungere la mappa al recupero non dà altro guadagno: O'Day e Karpicke, *J Educ Psychol*, 2021 [B].
- **Mappa concettuale e mappa mentale sono cose diverse:** la mappa concettuale ha frasi di collegamento («causa», «è un tipo di») e collegamenti trasversali, cioè proposizioni; la mappa mentale ha un solo centro e linee senza etichetta. I collegamenti trasversali sono il segno della comprensione. Novak e Cañas 2006 [C, testo teorico].
- **Condizioni al contorno:**
  - gli studi usano testi brevi di scienze (1-2 pagine), non capitoli di 40 pagine [B];
  - su telefono a 360 px un grafo libero con linee incrociate è illeggibile, e questo non va oltre il [?].
  - **Conflitto:** il «costruire» della meta-analisi [A] e il «recupero puro» di Karpicke [B] non si contraddicono. Il dato più solido è che l'ingrediente attivo è il recupero; la mappa è il formato che lo rende comodo.

## Valutazione
| Opzione | Efficacia [livello] | Costo | Peso / token | Rischi |
|---|---|---|---|---|
| A. Copia di NotebookLM: mappa AI da guardare + tocco → chat | ≈ studiare una mappa, g 0,43 [A] | ~20 h, più NB-1 (L, ~30 h) | 1 chiamata AI per capitolo, più la chat | Nodi inventati se non citati; senza NB-1 il tocco non ha dove andare |
| B. Solo NB-2 com'è (indice) | Completare = recupero [B], ma solo sui titoli | 0 | 0 | I titoli non sono concetti: la mappa non spiega niente |
| **C. Fusione (consigliata): NB-2 più ricco** | Guardare (0,43) **+** ricostruire a memoria (recupero [B], costruire 0,72 [A]) | ~14-18 h in 4 blocchi | +3-4 KB nel chunk; 1 chiamata AI per capitolo, solo su richiesta, salvata; 0 token senza AI | Qualità dei nodi AI: si ripara con le citazioni verificate e con i revisori già usati per i quiz |

Stima dei token con l'opzione C, per capitolo:
- ingresso ~3.000 token: titoli della sezione + brani BM25 delle pagine del capitolo, non il capitolo intero;
- uscita ~700 token: circa 25 nodi in JSON con relazione e pagina.
Un libro di 20 capitoli fa circa **75.000 token** in tutto, dai fornitori gratuiti già configurati: costo **0 €**. Si generano solo i capitoli aperti.

## Proposta di fusione
- **Da NotebookLM:**
  - nodi generati dalle fonti, rami che si aprono e chiudono, «apri/chiudi tutti»;
  - tocco sul nodo → spiegazione **citata**. Finché non c'è NB-1, è una spiegazione di 2-3 frasi fatta dai brani BM25 della pagina del nodo, a 0 token con le frasi del libro, oppure con 1 chiamata AI.
- **Da Novak/CmapTools:**
  - ogni figlio porta la **frase di collegamento** («è causato da», «comprende»);
  - **al massimo 1-2 collegamenti trasversali per nodo**, mostrati come etichetta «↔ collegato a X», perché a 360 px non si possono disegnare linee attraverso l'albero.
- **Da Karpicke e Schroeder:** il modo «**Ricostruisci**» (evoluzione di «Completa la mappa»):
  - prima a memoria: si scrive cosa sta sotto un ramo, poi si confronta;
  - i nodi mancati vanno nel ripasso FSRS, nel mazzo che c'è già.
- **Nostro, e NotebookLM non ce l'ha:**
  - colori della padronanza, già pronti;
  - ogni nodo con la sua «p. N» verificata nel testo: un nodo senza citazione **si ripara**, cioè si cerca la pagina con BM25 (regola ⭐ dello scarto minimo), e solo dopo si scarta;
  - 0 token quando i concetti esistono già nei quiz (`concetto`);
  - funziona per qualsiasi libro: la struttura viene dall'indice, i concetti dal testo, nessun elenco di parole (regola ⭐ dell'universalità).
- **Scartato:**
  - grafo libero con zoom: illeggibile a 360 px [?];
  - modifica a mano dei nodi alla prima versione (Algor la ha, ma costa circa 8 h ed è [C]);
  - esportazione in immagine.

## Piano e tattiche
1. **Albero espandibile** (~3 h). NB-2 diventa un albero che si apre e si chiude: `details` accessibili, «apri/chiudi tutti» nel ⋯, a 360 px. Test: `nb2_mappa` esteso; foto 360 in chiaro e in scuro.
2. **Concetti a 0 token** (~3 h). Sotto ogni sezione entrano i `concetto` delle domande che citano le sue pagine; padronanza per concetto. Test su 2 libri di 2 materie.
3. **Concetti AI su richiesta** (~6 h). «Arricchisci il capitolo»: 1 chiamata, JSON `{nodo, relazione, padre, p, trasversali[]}`.
   - Ogni `p` viene verificata con BM25 sulla pagina; senza riscontro si ripara, poi si sospende.
   - Salvata nel record del libro; contratto con un test di mutazione.
   - Banco su 2 materie in italiano e in inglese: % di nodi con citazione verificata, tasso di scarto.
4. **Tocco sul nodo e «Ricostruisci»** (~4 h).
   - Il tocco apre un foglio: spiegazione citata (frasi del libro, 0 token), «Apri la pagina», «Quiz su questo».
   - Tenuto premuto: `lungo()` con le stesse voci (regola ⭐ dei tasti multifunzione).
   - «Ricostruisci» nasconde un ramo; i nodi mancati vanno al ripasso.
   - Voce tutorial in `07-aiuti.ts`.
5. **Allineamento** (regola ⭐): Panoramica del libro, scheda Indice, voce «Crea», Concetti e matrice di copertura vanno valutati con la tabella ✅/🟡/❌.

## Decisioni per l'utente
1. Strada: **C fusione** (consigliata) · A copia di NotebookLM con la chat NB-1 prima · B lasciare NB-2.
2. Forma: **albero espandibile con «↔ collegato a» (consigliata)** · grafo SVG con zoom.
3. Concetti AI: **su richiesta, per capitolo, salvati (consigliata)** · tutto il libro in una volta · mai (solo 0 token).
4. Tocco sul nodo, finché NB-1 non c'è: **spiegazione con le frasi del libro, 0 token (consigliata)** · 1 chiamata AI ogni volta.

## Decisioni prese (14/12/2026, utente)
L'idea dell'utente sostituisce la proposta C. La mappa è **uno strumento degli Appunti**:
- si crea a parte o dentro un appunto;
- se ne può selezionare una parte da riportare in un appunto;
- è un albero di rettangoli come in NotebookLM, ma **i testi li scrive lo studente**: si costruisce, non si guarda (g 0,72 contro 0,43 [A]);
- la **mascotte la revisiona** sul materiale a cui appartiene, con voto e correzioni (riscontro d = 0,48, Wisniewski, Zierer e Hattie, *Front Psychol* 2020 [A]).

Scelte:
1. **Rami:** tocco = scrivi nel rettangolo; il rettangolo scelto mostra un **«+»** che aggiunge un ramo; tenuto premuto = `lungo()` con Aggiungi ramo, Aggiungi accanto, Collega a…, Chiedi alla mascotte, Elimina (in fondo, in rosso, con conferma). Regola ⭐ dei tasti multifunzione.
2. **Aspetto:** come NotebookLM, rettangoli da sinistra a destra uniti da linee curve, rami che si aprono e chiudono, zoom con due dita e un tasto «rimetti in vista». Lo spostamento è sul foglio della mappa, non su una barra: la regola dei 360 px vale per barre e testi.
3. **NB-2:** diventa un **punto di partenza** dello strumento unico. «Nuova mappa» parte vuota, oppure «dai titoli dell'indice», con `MappaConcetti.albero` riusato; in quel caso i concetti li scrive lo studente. Colori della padronanza e modo «completa» (che diventa «Ricostruisci») passano alla mappa nuova. L'ingresso della Panoramica del libro apre le Mappe.
4. **Revisione:**
   - **voto in trentesimi**, dalla griglia di Novak (concetti giusti, legami corretti, gerarchia, collegamenti trasversali), con il dettaglio per criterio;
   - **note sui rettangoli** con la pagina del libro, che lo studente accetta o scarta (la mappa resta sua);
   - circa 4.500 token per revisione, fornitori gratuiti, 0 €;
   - la revisione si chiede anche dal ⋯ della mappa: la mascotte è un prototipo dietro un interruttore e il tocco prolungato non è mai l'unica via.
   - Avvertenza: l'affidabilità di un voto dato dall'AI a una mappa non è misurata [?]; il punteggio relazionale con una mappa di riferimento è il più affidabile fra quelli umani (McClure, Sonak e Suen, *J Res Sci Teach* 1999 [B]). Il voto va misurato sul banco con i giudici ciechi prima di mostrarlo come definitivo.

## Piano aggiornato (circa 24 ore in 5 blocchi)
1. **Modello ed editor** (~8 h, chunk nuovo `mappe.js`).
   - Record `mappa` `{titolo, nodi[{id, t, padre, rel?}], legami[], fonte?{libro, capitolo}, revisione?}`.
   - Albero da sinistra a destra in SVG con zoom e trascinamento (pointer events), apri/chiudi, «+», `lungo()`, annulla.
   - Test: mutazioni, 360 px in chiaro e in scuro, 0 errori.
2. **Negli Appunti** (~4 h).
   - Elenco e «Nuova mappa» (anche da «Crea»).
   - Mappa dentro un appunto: `[[🗺 titolo]]` con anteprima.
   - Selezione di un ramo → «Riporta nell'appunto» (testo a elenco).
3. **Punti di partenza e padronanza** (~4 h).
   - Vuota, dai titoli dell'indice (NB-2), dai concetti dei quiz.
   - Colori della padronanza; «Ricostruisci» a memoria → ripasso FSRS.
   - L'ingresso NB-2 punta qui; `nb2_mappa.py` va adattato, non buttato.
4. **Revisione della mascotte** (~6 h).
   - Contratto JSON `{voto30, criteri{concetti, legami, gerarchia, trasversali}, note[{nodo, tipo, testo, p}]}`.
   - Brani BM25 delle pagine della fonte; citazioni verificate, riparate prima di scartare.
   - Ingressi: mascotte e ⋯. Test di contratto con mutazione; banco con 2 materie, in italiano e in inglese.
5. **Tutorial, allineamento e foto** (~2 h). Voci in `ELENCO` (mappa, «+», tenuto premuto, revisione); tabella ✅/🟡/❌ con Appunti, Biblioteca, Concetti, mascotte e Crea.

## Fonti
- Google, «Use Mind Maps in NotebookLM», https://support.google.com/notebooklm/answer/16212283 [C]
- K. Bibi, «Mind Maps in NotebookLM», Medium, 02/2026, https://medium.com/@kombib/mind-maps-notebooklm-navigation-protocol-628362c21c23 [D]
- Schroeder, Nesbit, Anguiano, Adesope, «Studying and Constructing Concept Maps: a Meta-Analysis», Educ Psychol Rev 30:431-455, 2018, https://link.springer.com/doi/10.1007/s10648-017-9403-9 [A]
- Karpicke, Blunt, «Retrieval practice produces more learning than elaborative studying with concept mapping», Science 331:772-775, 2011, https://pubmed.ncbi.nlm.nih.gov/21252317/ [B]; revisione WWC https://ies.ed.gov/ncee/wwc/Study/67306
- Blunt, Karpicke, «Learning with retrieval-based concept mapping», J Educ Psychol 106(3):849-858, 2014, https://andymatuschak.org/prompts/Blunt2014.pdf [B]
- O'Day, Karpicke, J Educ Psychol, 2021, https://learninglab.psych.purdue.edu/downloads/2021/2021_ODay_Karpicke_JEDP.pdf [B]
- Novak, Cañas, «The Theory Underlying Concept Maps», IHMC, 2006, https://users.cs.northwestern.edu/~paritosh/papers/sketch-to-models/Novak-Canas-TheoryUnderlyingConceptMapsHQ.pdf [C]
- Mapify, https://mapify.so/use-cases/education [C]; Algor Education, https://www.algoreducation.com/en/ai-concept-map-maker [C]
