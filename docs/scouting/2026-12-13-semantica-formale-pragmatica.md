# Scouting — semantica formale e pragmatica per il motore quiz (13/12/2026)

## Domanda
Proposta dell'utente: tradurre le frasi del libro in una forma matematica (logica, semantica formale, pragmatica cognitiva) e usare Python invece dell'AI per scegliere i distrattori e giudicare l'idoneità delle domande (corretta, univoca, autonoma).
**Criterio di utilità:** una regola entra solo se sul banco (`test/corpus/lab/`, 455 domande giudicate, lascia fuori un libro, IT+EN) dà +≥ 2 punti di precisione o −≥ 2 di scarto, come le leve 1a–1c.

## Già nel progetto
- Regole a 0 token sulla forma della domanda in `FiltroQuiz` (`src/su-richiesta/07-filtroquiz.ts`): corretta più lunga, contenuta, opzioni equivalenti, estremi e nulli (`NULLO`, riga 140), formato diverso, inglese, rimandi al testo.
- Laboratorio del 13/12: 1a (riconoscere il distrattore cattivo) AUC 0,48–0,60; 1b (distrattori dalla struttura del libro) LR+ 1,0–1,1 e copertura 0–20%; verifica locale NLI/QA scartata per peso (339 MB) ed effetto non dimostrato (Offerijns 2020 [B]).
- Scouting 11/12: nessun metodo solo a regole supera l'80% di item utili [B].

## Come lo fanno gli altri
| Sistema | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| SAQUET (Carnegie Mellon) | 19 difetti di scrittura (IWF) con regole + NLP, LLM solo su alcuni | regole: 91% dei difetti trovati dagli umani contro 79% di GPT-4, 200 domande, 4 materie | revisione 2026 su 14 studi: l'accuratezza alta nasconde una rilevazione debole delle domande difettose | Moore 2023 [B]; Moore & Diana 2026 [B] |
| DisGeM, EduMCQ | filtro NLI: via il distrattore implicato dalla risposta o dal brano | toglie i «fratelli veri» (es. «denver» per «Denver») | modello neurale; tassi d'errore non riportati | DisGeM 2024 [B]; EduMCQ [D] |
| Parser AMR (grafo del significato) | frase → grafo di predicati e argomenti | la rappresentazione «matematica» più vicina all'idea | Smatch inglese ~84, italiano 65–74 (fra lingue); modelli neurali da centinaia di MB | XL-AMR 2020, Translate-then-parse 2021 [B] |
| OpenIE da manuale | frase → tripla soggetto–relazione–oggetto | semplice, interpretabile | accuratezza 70% su un manuale di AI | Textbook to triples 2021 [B] |
| Vero/falso per negazione e antonimi | affermazione falsa = vera con antonimo o negazione | falso per costruzione | servono antonimi (WordNet) e la frase giusta | Zou 2022 [B]; This is not a Dataset 2023 [B] |
| RSA (Rational Speech Acts) | parlante e ascoltatore bayesiani che ragionano l'uno sull'altro | spiega implicature e ambiguità con numeri | serve già una semantica letterale; nessun lavoro trovato sulle domande a scelta multipla | Goodman & Frank 2016; Shen 2019 [B]; quiz [?] |

## Cosa dice la ricerca
- **Il collo di bottiglia è la traduzione in logica, non il calcolo.** I parser semantici sono modelli statistici. Gli errori si moltiplicano: con un parser all'85% e un'estrazione al 70% resta ~60% di frasi giuste — AMR [B], OpenIE [B].
- **Mondo aperto.** Un libro afferma ciò che è vero, non elenca ciò che è falso. Da un libro la logica dimostra al più che un distrattore è vero anch'esso (implicato: fratello vero), mai che è falso e plausibile. Sul nostro banco i fratelli veri etichettati sono 6 su 455 — banco 13/12.
- **La pragmatica serve davvero, ma come difetti di scrittura.** Molti IWF sono violazioni delle massime di Grice: l'opzione più lunga e più precisa (quantità), «sempre/mai» (implicature scalari), «un» + plurale (presupposizione e accordo), la parola della domanda ripetuta nella risposta (relazione). Le regole li trovano bene (91% [B]) e il numero di difetti predice difficoltà e discriminazione IRT su >7.000 domande STEM, ma non sostituisce la validazione sui dati — Schmucker & Moore 2025 [B].
- **Distrattori competitivi.** Rispondere a una domanda a scelta multipla con alternative plausibili migliora anche il ricordo delle informazioni legate ai distrattori; con alternative non competitive l'effetto sparisce — Little & Bjork 2015 [B]: un solo gruppo di ricerca, repliche indipendenti non trovate.

## Misure a 0 token sui nostri dati (13/12, solo lettura)
- **Domande «a scala»** (risposta e ≥ 2 altre opzioni con aumenta/diminuisce/invariato, doppio/metà, diretta/inversa, tutti/alcuni/nessuno): 54 su 445. Hanno distrattori bocciati 14 volte (26%, contro il 20% medio); 10 sono bocciate solo per i distrattori. **Tetto: +2,2 punti** se si riparassero tutte.
- **Indizio di convergenza** (la corretta è l'opzione che condivide più parole con le altre, un trucco noto agli studenti): AI 30% su 233 domande, cantiere 33% su 59, contro il ~20% atteso a caso con 5 opzioni (z ≈ 3,8). Lo studente che sceglie l'opzione «centrale» indovina 1 volta su 3. Oggi nessuna regola lo controlla.
- Difetti del rubrica IWF assenti in `FiltroQuiz`: convergenza, accordo grammaticale domanda–opzione («un» + «Sali»), parola della domanda ripetuta nella risposta («glicosidi di senna» → «Senna»). In `07-cervelloquiz.ts` e nel cantiere ci sono controlli su ripetizione e plurale: va verificato quanto coprono.

## Valutazione
| Opzione | Efficacia [livello] | Costo | Peso/token | Rischi |
|---|---|---|---|---|
| A. Logica completa: frase → formule, inferenza in Python | [?] su domande d'esame; parser 65–84 Smatch [B] | settimane | parser neurale 100+ MB, cioè AI locale | errori a cascata; mondo aperto: non dimostra il falso |
| B. RSA per scegliere i distrattori | [?] per le domande a scelta multipla | giorni | richiede una semantica di partenza | ricerca pura, nessun dato sul nostro compito |
| C. Scale semantiche (scale di Horn e contrari): distrattori = altri membri della scala della risposta | falso per costruzione se la risposta è sulla scala; [B] per la generazione di falso per antonimo | lab 2–3 h | 0 | tetto +2,2 punti: al limite della soglia; serve la scala giusta (più, meno, uguale) |
| D. Difetti pragmatici (IWF) mancanti: convergenza, accordo, ripetizione | regole al 91% [B]; convergenza misurata qui (30% contro 20%) | lab 2–3 h, porting ~2 h | 0 | il giudice Opus non valuta la convergenza: guadagno di validità, non di «precisione» misurata |

## Proposta di fusione
- **Scartare A e B come motore:** la trasformazione in logica è proprio il compito che fa l'AI. Farla con regole rende il 27–76% [B], e un parser statistico è AI locale (peso, iPad). L'idea resta valida come lente teorica, non come pezzo dell'app.
- **Prendere dalla semantica formale le scale (C):** per le domande su variazioni, proporzioni e quantificatori i distrattori diventano i membri contrari della stessa scala, falsi per costruzione e competitivi. Si fonde con la 1c (numerici): stessa logica, «modello d'errore» su grandezza e direzione.
- **Prendere dalla pragmatica i difetti di scrittura (D):** convergenza, accordo e ripetizione si aggiungono a `FiltroQuiz` come riparazione (scarto minimo): si cambia o si toglie l'opzione, non si scarta la domanda.
- **Nostro:** misura della convergenza e scala come forma della domanda, regole sulla lingua IT/EN ammesse dall'universalità.

## Piano e tattiche (dopo l'ok)
1. Leva 1c allargata a «1c + scale»: modello d'errore sui numeri e contrari di scala sulle direzioni; banco a 0 token, poi giudici su un campione (~100k token Opus) se supera la soglia.
2. Leva D nel laboratorio: convergenza, accordo, ripetizione; misura su bocciate e buone (LR+, buone toccate), lasciando fuori un libro.
3. Porting in TypeScript solo delle leve che passano.

## Decisioni per l'utente
1. Scartare logica completa e RSA come motore, tenendole come teoria (consigliato), oppure un prototipo di prova (stima: 2–3 giorni, esito [?])?
2. Fondere le scale nella 1c (consigliato) o tenerle come leva a parte?
3. La convergenza va misurata con i giudici (non è nei loro criteri), oppure entra come regola di forma senza giudice, perché misurabile a 0 token?

## Fonti
Moore 2023 https://arxiv.org/abs/2307.08161 · Moore & Diana 2026 https://aclanthology.org/2026.aimecon-wip.58/ · Schmucker & Moore 2025 https://arxiv.org/abs/2503.10533 · EDM 2026 https://educationaldatamining.org/edm2026/proceedings/2026.EDM.full-papers.122/index.html ·
DisGeM 2024 https://arxiv.org/abs/2409.18263 · EduMCQ https://github.com/OmPatil41105/EduMCQ · Plausible distractors 2025 https://arxiv.org/abs/2501.13125 ·
XL-AMR 2020 https://iris.uniroma1.it/bitstream/11573/1494222/1/Bolloshmi_XL-AMR_2020.pdf · Translate-then-parse 2021 https://arxiv.org/abs/2106.04565 · Bilingual AMR 2021 https://arxiv.org/abs/2106.04814 · IWCS 2023 https://aclanthology.org/2023.iwcs-1.25.pdf ·
Textbook to triples 2021 https://arxiv.org/abs/2111.10692 · Zou 2022 https://aclanthology.org/2022.bea-1.10 · This is not a Dataset 2023 https://arxiv.org/abs/2310.15941 · TFDG 2024 https://aclanthology.org/2024.inlg-main.16 ·
RSA domande-risposte https://escholarship.org/uc/item/4423w5kp · Pragmatically informative generation 2019 https://arxiv.org/abs/1904.01301 · IMPPRES 2020 https://arxiv.org/abs/2004.03066 ·
Little & Bjork https://bjorklab.psych.ucla.edu/wp-content/uploads/sites/13/2017/01/LittleBjorkMC2014.pdf · DISTO 2023 https://arxiv.org/abs/2304.04881

## Decise dall'utente (13/12/2026)
Tutte e tre le opzioni consigliate: (1) logica completa e RSA restano teoria, non motore; (2) scale semantiche fuse nella leva 1c; (3) la convergenza entra come regola di forma misurata a 0 token, senza giudice.
