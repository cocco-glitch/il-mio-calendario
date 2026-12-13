# Scouting — Redesign R13 radicale attorno al petrolio (13/12/2026)

Skill: scouting, poi unslop (passate colore, icone, movimento, immagini). Voce 78-bis dell'handoff.
Etichette: [A] meta-analisi o revisione · [B] esperimento singolo · [C] documentazione o dati dichiarati da un'app · [D] recensioni, forum, opinioni · [?] non verificato.

## Domanda
L'utente ha confermato la direzione (prodotto, «preciso, paziente, un po' caldo», scrivania d'esame, petrolio #0f6e78, firma «p. 42») e chiede un redesign **radicale**: altri colori, layout, icone, animazioni, suoni e sfondi.
Domanda: quali 3 combinazioni attorno al petrolio provare in prototipo, e con quali limiti dalla ricerca, perché l'aspetto aiuti lo studio invece di distrarlo?
Criterio di riuscita: l'utente sceglie 1 combinazione guardando 3 schermate vere (Oggi, Quiz, premio della flashcard) a 360 px, in chiaro e scuro, e ascoltando i suoni; ogni schermata rispetta le ⭐ (360 px, movimento ≤ 300 ms solo `transform`/`opacity`, niente aloni né loop).

## Già nel progetto
- **Scouting del 27/11** (`2026-11-27-redesign-interfaccia.md`): dettagli seducenti [A], niente sfondo animato dove si studia. Resta valido e non si ripete qui.
- **Tornata D1 del 03/12** (`design/d1/`): A «Studio calmo» (petrolio), B «Vivace» (viola, lime, magenta, tasti fisici), C «Notte di studio» (blu inchiostro, stelle ferme). L'utente scelse B con le luci di C (`REDESIGN-PIANO.md` §5). L'audit del 13/12 (`REDESIGN-AUDIT-UNSLOP.md`) giudica Vivace «slop pesante»: viola, bagliori su 9 classi, stelle. Il 13/12 l'utente ha rimesso il petrolio come base.
- **Decisioni ancora valide (§5):** gioco di livello (a), cioè solo serie e «+N giorni»; suoni accesi di default con interruttore visibile; mascotte rimandata a D6.
- **Suoni esistenti** (`src/su-richiesta/07-suoni.ts`): 4 categorie (nav, giusta, sbagliata, traguardo) con onde sinusoidali o triangolari pure, volumi per gruppo, anti-raffica di 120 ms. Funzionano, ma suonano «da videogioco generico»: nessuna identità legata al mondo «scrivania».
- **Token** (`public/style.css:9-60`): scala 13·16·20·25·31, durate 100/180/280/700 ms, 4 raggi, scala semantica `--sem-*` ≥ 5,1:1. Atkinson Hyperlegible Next locale (400 e 700).
- **Icone**: set a linea unico `icona()` (`src/04-componenti.ts:6`).

## Come lo fanno le app
| App | Soluzione visiva | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Anki | Interfaccia quasi nuda: carta, 4 tasti con l'intervallo scritto sopra | L'intervallo scritto è il feedback più onesto che esista | Brutta, nessuna ricompensa, curva d'ingresso alta | conoscenza di Claude, 2025 [C/D] |
| Duolingo | Colori pieni, personaggi, suono «giusta» allegro e ascendente, «sbagliata» discendente e smorzato, festa a fine lezione; banda verde o rossa che sale dal basso | Suono e colore diventano segnale di progresso; tono scritto «celebra, non punire» | Gioco pesante (vite, gemme) che il nostro §5 ha già escluso | design.duolingo.com (tono) [C]; analisi UX [D] |
| Brilliant | Fondo quasi nero, accento corallo #fc6e51, geometria illustrata come protagonista, percorsi colorati per argomento, animazioni Rive | Corallo su scuro = caldo senza essere infantile; l'illustrazione è la materia, non decorazione | Valori ricostruiti da terzi; il case study Rive è pubblicitario | webdesignhot (terzi) [D]; rive.app (venditore) [C] |
| AMBOSS (Qbank per Medicina) | Pagina chiara densa, tema scuro con «inverti colori» nell'esame, modalità «high-yield» che evidenzia | È il riferimento d'esame dei nostri utenti; evidenziare il fatto chiave | Recensioni: testo piccolo su telefono, UI iOS «non all'altezza», niente evidenziatore personale | support.amboss.com [C]; recensioni App Store [D] |
| Things 3 | Bianco, un accento blu, animazione di completamento curata, «restraint» come politica | Premio Apple 2017 e Mac App of the Year 2026; la spunta animata è ricompensa | Nessuna (fuori ambito: non è studio) | apps.apple.com story [C]; MacStories [D] |
| Forest | Un albero cresce mentre non tocchi il telefono; muore se esci | Lo stato visibile **è** il dato (tempo di concentrazione) | Nessuno studio controllato: solo recensioni e numeri dichiarati (60 milioni di utenti) | App Store [C]; ClickUp, Bustle [D] |

Lezione comune: nelle app migliori il colore pieno e il suono stanno **solo** dove c'è un evento (risposta, completamento); il resto è quieto. Forest mostra il modello giusto per lo «sfondo vivo»: cambia perché cambia lo stato, non perché gira un'animazione.

## Cosa dice la ricerca
- **Dettagli seducenti**: decorazioni interessanti ma non pertinenti peggiorano l'apprendimento; effetto piccolo ma stabile su 58 studi (Sundararajan & Adesope 2020) [A]. Già nel progetto: sfondi fermi dove si studia.
- **Design emotivo**: colori caldi e forme «con un volto» nei materiali **migliorano** ricordo (d = 0,39, k = 18) e comprensione (d = 0,32, k = 14), con un effetto appena marginale sull'umore (d = 0,11) — Brom, Stárková, D'Mello 2018, 33 campioni, N = 2.924 [A]; replica 2021 con aumento dell'umore g = 0,09 [A]. **Condizione**: l'emozione deve stare nel materiale da imparare o nell'evento di feedback, non in decorazioni scollegate (lì torna il dettaglio seducente). Questo concilia le due meta-analisi e giustifica il «caldo» del carattere.
- **Colore e prestazione**: il rosso che peggiora i test (Elliot 2007) e il «blu creativo, rosso preciso» (Mehta & Zhu 2009) non reggono. La meta-analisi di 67 effetti (Gnambs 2020) non trova prove dopo la correzione per il bias di pubblicazione [A]; la replica di Mehta & Zhu con 263 persone contro 69 fallisce [B]. → Il corallo della combinazione B è **ammesso**: nessun danno dimostrato. Vale anche il contrario: nessuna palette «aumenta la concentrazione»; si sceglie per leggibilità e carattere.
- **Chiaro o scuro per leggere**: il testo scuro su fondo chiaro vince nella lettura e nella correzione di bozze, di più con testo piccolo e di notte con luce ambientale bassa (rassegna NN/g dei lavori di Piepenbrock e colleghi) [B]; con il tema scuro uno studio del 2025 trova pupille più dilatate ma carico percepito minore [B]. → La combinazione C (notte) va bene per sessioni serali e ripassi brevi; **il quiz lungo resta più leggibile in chiaro**. Ogni combinazione ha entrambi i temi.
- **Feedback**: effetto medio d = 0,48 con forte eterogeneità (Wisniewski, Zierer, Hattie 2020) [A]; nell'apprendimento da testo g = 0,35, più forte se subito dopo la lettura (Swart 2019) [A]; tra 38 corsi universitari immediato e differito si equivalgono (ManyClasses 1, 2021) [B]. → Il feedback immediato resta, ma deve **informare** (giusta o sbagliata, perché, pagina) e non solo festeggiare.
- **Suono**: nessuno studio misura il «dlin» della risposta giusta in un'app di quiz [?]. Nel motorio il suono informativo legato all'azione aiuta, quello generico non aggiunge niente (2017-2025) [B]; nel multimediale il suono concorrente carica la memoria di lavoro uditiva (Moreno & Mayer 2000) [B]. → Suoni **brevi (< 400 ms), legati all'evento, mai durante la lettura**, sempre spegnibili; il suono di «sbagliata» non deve punire (tono smorzato, non un cicalino).

Conflitto da notare: emotivo [A, positivo] contro seducente [A, negativo]. Pesa di più la **pertinenza**: lo stesso colore caldo aiuta se segnala l'evento («+3 giorni») e distrae se riempie lo sfondo durante la lettura.

## Valutazione
| Opzione | Efficacia [livello] | Costo | Peso | Rischi |
|---|---|---|---|---|
| **A · Carta ed evidenziatore** (carta calda, inchiostro petrolio, giallo evidenziatore solo sul fatto chiave e sul premio, righello come barra) | Evidenziare il fatto chiave = segnalazione [A, principio di segnalazione di Mayer]; massima leggibilità in chiaro [B] | Token: ~60 righe di CSS; righello e linguetta già pensati | +0 KB di font; CSS ≈ +2 KB gzip | Il giallo su chiaro ha poco contrasto come testo: si usa **solo come fondo** sotto testo scuro |
| **B · Petrolio e corallo** (complementari; corallo per serie e premio, tasti fisici dal vecchio Vivace ma senza bagliori) | Design emotivo caldo nel feedback [A]; corallo non nuoce [A] | ~80 righe di CSS + tasti fisici (esistono in Vivace) | CSS ≈ +2,5 KB gzip | Il corallo si confonde col rosso dell'errore: l'errore usa `--sem-rosso` + parola + icona |
| **C · Notte petrolio** (superfici petrolio profondo, acqua chiara per l'accento, ambra lampada per serie e premio) | Comodo di sera [B]; meno leggibile per testi lunghi [B] | ~70 righe di CSS; ricava i temi dai token | CSS ≈ +2 KB gzip | Superfici tinte = segno unslop se il tinto è saturo: si tiene sotto il 12% di croma |
| Tenere Vivace come 4ª opzione | Nessun vantaggio dimostrato sulle altre | Mantenere 20 selettori e i token `--neon-*` | `style.css:82-119, 1214-1274` | Audit: slop pesante; doppione di B |

**Sfondo «vivo ma fermo» (per tutte e 3):** lo sfondo cambia **con lo stato**, con una dissolvenza in `opacity` di 280 ms, poi sta fermo.
- **In Oggi**, la fase dell'esame tinge il quaderno: lontano neutro, ultime 2 settimane appena caldo, giorno prima calmo e fermo.
- **Sempre in Oggi**, l'ora del giorno muove la «luce» sul foglio: si ricalcola all'apertura, non in loop.
- **Nel quiz** lo sfondo resta fermo e neutro, per i dettagli seducenti [A].
- **Il premio** è l'unico momento di colore pieno.

È il modello di Forest (lo stato visibile è il dato), senza l'albero.

## Proposta di fusione
- **Base:** petrolio e Atkinson restano; si tiene la scala dei token.
- **Da Anki:** l'intervallo scritto («+3 giorni») come cuore del premio.
- **Da Duolingo:** coppia di suoni ascendente/discendente e il tono «celebra, non punire»; la banda di feedback che sale dal basso.
- **Da Brilliant:** il corallo caldo su petrolio e la materia come illustrazione (molecola, pagina del libro), non decorazione.
- **Da AMBOSS:** l'evidenziatore del fatto chiave.
- **Da Things:** la spunta che si disegna come ricompensa.
- **Scartato:** vite e gemme; sfondi in loop; stelle; bagliori fuori dal premio; il viola.
- **Nostro:** linguetta «p. 42» come firma; barra unica «esame + step»; suoni con timbro diverso per combinazione (A carta e matita, B marimba, C campanella di vetro).

**Raccomandazione:**
- La scelta spetta all'utente sulle foto.
- Per le prove, **A** è la più coerente con il mondo «scrivania d'esame» e con la lettura in chiaro.
- **B** è la più calda.
- **C** è la migliore di sera.
- Vivace va **ritirato** dopo la scelta: è un doppione di B, ed è slop secondo l'audit.

## Piano e tattiche
1. **Prototipi statici** in `design/r13/`: un file HTML con 3 combinazioni × 3 schermate × 2 temi, più la prova dei suoni in WebAudio. Non aggiungono byte all'app.
2. **Foto** a 360 × 780 con Chromium: 18 schermate. Si controllano 0 scorrimento orizzontale, il contrasto del testo ≥ 4,5:1 e il ramo `prefers-reduced-motion`.
3. **Scelta dell'utente**, poi U-099 e U-100: token e componenti nella combinazione scelta. Poi le aree in ordine.
4. **Dopo la scelta:** ritiro di Vivace, se confermato, con la tabella di allineamento.

## Decisioni per l'utente
1. **Quale combinazione** (A, B o C), oppure una fusione: per esempio A di giorno e C di sera.
2. **Vivace:** ritirarlo (consigliato) o tenerlo come opzione in Aspetto.
3. **Sfondo:** la proposta «cambia con lo stato, poi fermo» va bene, o lo sfondo resta fisso?
4. **Suoni:** il timbro della combinazione scelta sostituisce gli attuali 4 suoni, con gli stessi volumi e lo stesso interruttore?

## Decisioni prese (utente, 13/12/2026, 22:50)
1. **Combinazione A · Carta ed evidenziatore.** Neutri caldi, accento petrolio, giallo evidenziatore solo sul fatto chiave e sul premio, Newsreader per titoli, domanda e numeri, barra a righello, suoni di matita e carta.
2. **Vivace ritirato.** Si toglie con la tabella di allineamento: 20 selettori `data-stile="vivace"`, token `--neon-*`, voce in Aspetto.
3. **Sfondo che cambia con la fase dell'esame e poi resta fermo: approvato.**
4. **Suoni: approvati.** Il timbro «matita e carta» sostituisce i 4 suoni di `src/su-richiesta/07-suoni.ts`, con gli stessi volumi e lo stesso interruttore.

## Fonti
- Brom, Stárková, D'Mello 2018, meta-analisi design emotivo: https://artemis.ms.mff.cuni.cz/main/papers/emodesign_manuscript_1rev_180928_FINAL_norev.pdf · revisione 2024: https://slejournal.springeropen.com/counter/pdf/10.1186/s40561-024-00332-7.pdf
- Gnambs 2020, rosso e prestazione cognitiva: https://pmc.ncbi.nlm.nih.gov/articles/PMC7704521/ · replica Mehta & Zhu: https://www.psychologicalscience.org/video/failure-to-replicate-the-mehta-and-zhu-2009-color-effect.html
- NN/g, chiaro e scuro: https://www.nngroup.com/articles/dark-mode/ · White Rose 2025, modalità di sfondo e prestazione: https://eprints.whiterose.ac.uk/id/eprint/231852/
- Feedback: Swart 2019 https://www.frontiersin.org/articles/10.3389/fpsyg.2019.03087/full · ManyClasses 1: https://ifp.nyu.edu/2021/journal-article-abstracts/manyclasses-1-assessing-the-generalizable-effect-of-immediate-feedback-versus-delayed-feedback-across-many-college-classes/ · Smith & Kimball 2010: https://www.ou.edu/memorylab/pdfs/SmithKimball_2010_LearningFromFeedback_ms.pdf
- Suono: https://pmc.ncbi.nlm.nih.gov/articles/PMC5603639 · Moreno & Mayer 2000: https://tecfa.unige.ch/tecfa/teaching/methodo/Moreno_Mayer00.pdf · https://www.frontiersin.org/journals/behavioral-neuroscience/articles/10.3389/fnbeh.2025.1680277/pdf
- Duolingo: https://design.duolingo.com/writing/tone · https://thecognitiveload.substack.com/p/a-40-day-duolingo-streak
- Brilliant: https://www.webdesignhot.com/design.md/brilliant-org/ · https://rive.app/blog/how-brilliant-org-motivates-learners-with-rive-animations
- AMBOSS: https://support.amboss.com/hc/en-us/articles/4405110787092-Dark-Mode · https://justuseapp.com/en/app/1169403493/amboss-qbank-for-medical-exams/reviews
- Things: https://apps.apple.com/us/story/id1462498106 · https://www.macstories.net/reviews/things-3-beauty-and-delight-in-a-task-manager/
- Forest: https://clickup.com/learn/topic/productivity/tools/forest/ · https://apps.apple.com/us/app/id866450515
