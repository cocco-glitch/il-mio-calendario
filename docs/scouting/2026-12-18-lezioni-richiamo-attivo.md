# Scouting — Lezioni con richiamo attivo (18/12/2026)

## Domanda
Nei piani veri al gradino G6 ci sono 17 giorni di sole lezioni nuove (L1): 255 lezioni, 7.832 min, media 31 min, ~461 min/giorno, quiz L3 = 0 (misura nella scheda `2026-12-18-tetto-analitico-persona.md`). Gli ultimi 3–5 minuti di ogni lezione dedicati al richiamo libero rendono lo studio attivo **senza aggiungere minuti e senza perdere unità**?
Criterio misurabile: (1) minuti totali del piano invariati (±0) e unità invariate; (2) quota di lezioni chiuse con un richiamo scritto ≥ 70 % nella prima settimana d'uso; (3) nel quiz del giorno dopo, accuratezza sulle unità con richiamo ≥ unità senza (confronto entro lo stesso studente).

## Già nel progetto
- **Richiamo finale** di Studia ora: 5 min in coda a ogni sessione ≥ 15 min (`07-motorestudio.ts:24,56,81`), consegna «scrivi i 3 concetti chiave di oggi e una domanda d'esame». Il foglio (`07-richiamo.ts`, chunk `richiamo.js` 4.668 B, 1.434 B gzip) salva un appunto e trasforma «domanda :: risposta» in flashcard.
- **Buco:** è uno per **sessione**, non per **lezione**: in 2 h con 4 lezioni c'è 1 richiamo. Le voci L1 del piano non lo prevedono nei loro minuti; la sessione lo ricava dal margine (`07-motorestudio.ts:58`).
- `07-sessionestudioui.ts:33` aggiunge un richiamo solo sotto i 15 min. Il chunk `sessione-studio-ui` era pieno (8.191/8.192 B, nota F4): ogni aggiunta lì va spostata in `richiamo.js`.
- Offloading già presente (`07-pianificatore.ts:740`, «richiamo orale» tra le modalità).

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Blurt (2025) | Carichi il materiale, scrivi o detti tutto ciò che ricordi, l'AI confronta con la fonte e mostra cosa manca | Brain dump puro, storico dei tentativi | Niente timer, a pagamento dopo 7 giorni | App Store [C/D] |
| Blurtr (2025) | Blurting, poi flashcard e ripasso sui punti dimenticati | Chiude il ciclo lacune → carte | 1,0/5 su 3 recensioni | App Store [C/D] |
| RemNote AI | Domande brevi dal PDF, risposta scritta o a voce, feedback AI | Integrato con note e spaziatura | Domande, non richiamo libero | remnote.com [C] |
| Quizlet Smart grading | Valuta per significato le risposte scritte | −50 % di correzioni manuali | Solo risposte brevi, a pagamento | Quizlet tech blog 2020 [C] |
| Coursera | Domanda dentro il video ogni 8–10 min | La prova il 74 % | Domande chiuse | Stanford HCI 2016 [B] |
| Khan Academy «Explain your thinking» | L'AI chiede di spiegare il ragionamento | Richiamo elaborativo | Pilota, legato agli esercizi | blog Khan [C] |

Non documentato in StudySmarter, Knowt, Brainscape, Duolingo [?].

## Cosa dice la ricerca
- **Richiamo libero contro rilettura:** a 2 giorni 68 % contro 54 % (d=0,95), a 1 settimana 56 % contro 42 %; a 5 minuti vince la rilettura. Chi rilegge si sente più sicuro e ricorda meno — Roediger & Karpicke 2006 [B].
- **Contro le mappe concettuali:** 67 % contro 45 % a una settimana, anche su domande d'inferenza — Karpicke & Blunt 2011 [B].
- **Meta-analisi:** g=0,50 (0,69 con ritardo > 1 giorno) — Rowland 2014 [A]; g≈0,61–0,70 con ogni formato — Adesope 2017 [A]; g≈0,50 in aula, 222 studi — Yang 2021 [A]; 57 % effetti medi o grandi in classi reali — Agarwal 2021 [A].
- **Interruzioni di richiamo nelle sessioni lunghe:** 2 min di quiz ogni ~5 min di videolezione: distrazione 19 % contro 39–41 %, test finale 90 % contro 68–76 % (d=1,38) — Szpunar 2013 [B]; effetto in avanti g=0,44 — Chan 2018 [A, possibile bias di pubblicazione].
- **Durata:** nessuno studio confronta 3, 5 e 10 minuti di richiamo libero. 3–5 min dopo 25–60 min di capitolo è plausibile ma **estrapolato** [?]. Con un primo richiamo sotto il ~50 % l'effetto cala: serve una consegna mirata («i 3–5 concetti della sezione»), non «tutto».
- **Feedback:** il confronto col testo aumenta l'effetto soprattutto quando il richiamo è scarso — Rowland 2014, Yang 2021 [A]; medicina, Fraundorf 2023 [A].
- **Ritardo:** il vantaggio si vede a ≥ 1–2 giorni, non subito [A]. Con 17 giorni all'esame gioca a favore; il richiamo del giorno dopo è quello che rende di più.
- **Condizioni al contorno:** con materiale molto interconnesso l'effetto cala fino a sparire — van Gog & Sweller 2015 [A]; resta piccolo e positivo — Karpicke & Aue 2015 [A]; un testo lungo e denso senza vantaggio (Redifer 2026) [?, letto solo in citazione]. Quindi richiamo **per sezione e guidato**.
- **Fatica:** nessuno studio diretto dopo 8 h di studio; una tesi (n=245) non trova più fatica percepita col richiamo che con la rilettura [B debole]. L'argomento migliore per giornate lunghe è Szpunar: meno distrazione.
- **Valutazione AI del richiamo:** scomposizione in unità d'informazione, accordo con umani φ=0,73–0,79 come tra due umani (Tang 2026, prestampa, testi brevi) [B]; ρ=0,64 (Panela 2025) [B]. **Nessuno studio** sull'effetto didattico del feedback AI sul richiamo libero [?].

## Valutazione
| Opzione | Efficacia [livello] | Costo | Peso/token | Rischi |
|---|---|---|---|---|
| A. Richiamo per lezione: ogni L1 ≥ 20 min finisce con 4 min di richiamo (stessi minuti, consegna «3–5 concetti della sezione + una domanda d'esame»), confronto col testo a 0 token (titoli e pagine della sezione) | Recupero attivo [A]; durata [?] | 3–4 h (voce L1 + segmento in sessione + richiamo.js + test IT/EN) | +0,3–0,6 KB in richiamo.js / motore; 0 token | −13 % di lettura nuova (1.020 min su 7.832); lezioni < 20 min senza |
| B. Interruzioni ogni ~25 min (Szpunar) | Distrazione −50 % [B] | +1–2 h su A | come A | Più interruzioni; lezioni medie di 31 min ≈ A |
| C. Valutazione AI del richiamo (Blurt): lacune evidenziate | Accordo con umani [B]; effetto didattico [?] | 3–5 h | ~1–2 k token per richiamo, solo con chiave | Errori di valutazione; costo |
| D. Lacune → primo blocco del giorno dopo (3 min di richiamo ritardato) | Ritardo ≥ 1 giorno [A] | 2–3 h | 0 token | +3 min/giorno per materia |
| E. Lasciare (solo il richiamo per sessione) | — | 0 | 0 | 1 richiamo ogni 2–4 lezioni |

## Proposta di fusione
**A adesso, D come secondo blocco, C solo con chiave e dopo una misura.**
- Da Agarwal: 4 minuti, consegna precisa, nessun voto, niente da consegnare.
- Da Szpunar e van Gog: richiamo per sezione, non per capitolo intero.
- Da Blurtr: le lacune diventano il ripasso di domani (D).
- Da Blurt: confronto con la fonte; offline lo fa lo studente coi titoli della sezione, con la chiave lo fa Wind (C, opzionale).
- Nostro: si riusa il foglio di `07-richiamo.ts` (domanda d'esame → flashcard); il richiamo per sessione resta solo dove le lezioni non lo hanno già.

## Piano e tattiche
1. **A1 (test rosso):** `test/richiamo_lezione.py`, piani IT (biologia) ed EN (economics): ogni voce L1 ≥ 20 min ha 4 min di richiamo dentro i suoi minuti; totale del piano invariato; in sessione compare il segmento 🧠 dopo ogni lezione; nessun doppio richiamo a fine sessione.
2. **A2:** pianificatore (`d` della voce: «ultimi 4′: richiamo») + `MotoreStudio` (segmento per lezione) + `RichiamoFinale.apri` con titoli della sezione per il confronto.
3. **A3:** Wind (ELENCO + NOVITA), CI, Chromium 360 px sui dati veri, ok dell'utente per main e artefatto.
4. **Misura dopo 1 settimana:** quota di lezioni con richiamo scritto; accuratezza nel quiz del giorno dopo, unità con richiamo contro senza.

## Decisioni per l'utente
1. Strada: **A (consigliata)**, A+B, A+D subito, E?
2. Durata: **4 min (consigliata)**, 3 o 5?
3. Confronto con l'AI (C): **dopo, solo con chiave e dopo la misura (consigliato)** / subito / mai.

## Fonti
Roediger & Karpicke 2006 https://pubmed.ncbi.nlm.nih.gov/16507066/ · Karpicke & Blunt 2011 https://pubmed.ncbi.nlm.nih.gov/21252317/ · Rowland 2014 https://pubmed.ncbi.nlm.nih.gov/25150680/ · Adesope 2017 https://education.wsu.edu/documents/2018/01/rethinking-use-tests.pdf/ · Yang 2021 https://www.pubmed.gov/33683913/ · Agarwal 2021 https://link.springer.com/10.1007/s10648-021-09595-9 · retrievalpractice.org/braindump · Szpunar 2013 https://pmc.ncbi.nlm.nih.gov/articles/PMC3631699 · Chan 2018 https://works.bepress.com/jason_chan/30 · van Gog & Sweller 2015 https://link.springer.com/article/10.1007/s10648-015-9310-x · Karpicke & Aue 2015 https://link.springer.com/10.1007/s10648-015-9309-3 · Fraundorf 2023 https://pmc.ncbi.nlm.nih.gov/articles/PMC10409703 · Reintjes 2023 https://macsphere.mcmaster.ca/bitstream/11375/28793/2/Reintjes_Caitlin_M_2023_MSc.pdf · Tang 2026 https://sciety.org/articles/activity/10.64898/2026.10.01.755994 · Panela 2025 https://arxiv.org/pdf/2502.13349 · Blurt https://apps.apple.com/us/app/id6745759423 · Blurtr https://apps.apple.com/app/id6747290884 · RemNote https://www.remnote.com/feature/ai-flashcards · Quizlet https://medium.com/tech-quizlet/how-quizlet-does-smarter-grading-using-ml-and-nlp-to-grade-millions-of-answers-86514323e332 · Coursera https://hci.stanford.edu/publications/paper.php?id=314
