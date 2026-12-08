# Collaudo a corpus: 6 libri liberi a rotazione con seme registrato (08/12/2026)

Obiettivo: provare l'app su manuali veri e mai usati (≥ 400 pagine, materie diverse), con regole che devono valere sempre e un seme che rende ogni giro ripetibile. Il collaudo a 0 token gira in CI a ogni run; l'AI vera si prova solo a mano, con lo strumento apposito.

## Corpus

Manifest: `test/corpus/libri.json`. Scaricatore con verifica dell'impronta: `test/corpus/scarica.py`. I PDF stanno solo nella cache (`~/.cache/imc-corpus`, cache della CI) e mai nel repo.

| id | Libro (OpenStax) | Pagine | Licenza |
|---|---|---|---|
| psicologia | Psychology 2e | 755 | CC BY-NC-SA 4.0 |
| psichiatria | Psychiatric-Mental Health Nursing | 1.015 | CC BY-NC-SA 4.0 |
| farmacologia | Pharmacology for Nurses | 1.229 | CC BY-NC-SA 4.0 |
| economia | Principles of Economics 3e | 995 | CC BY-NC-SA 4.0 |
| fisica | Physics | 875 | CC BY 4.0 |
| statistica | Statistics (high school) | 871 | CC BY 4.0 |

Licenza NC-SA approvata dall'utente per uso privato e non commerciale (vedi `docs/DECISIONI.md`). Nei rapporti della CI ci sono solo numeri e id delle regole, mai testo del libro.

## Strumenti

| Strumento | Cosa fa | Token | In CI |
|---|---|---|---|
| `test/corpus/collaudo.py --seme N [--mutazioni] [--dettagli]` | Per ogni libro: indice, piano AI a 0 token (`usaAI:false`), viste Oggi e Agenda, Ripianifica. Parametri (avvio, esame, ore, finestre, livello, ritardo) tirati dal seme | 0 | sì, seme = numero della run |
| `test/corpus/stress.py --seme N --scala 10,…,1000` | Crea quiz su un capitolo vero con il cervello simulato, da 10 a 1.000 domande | 0 | sì, 10/50/200/400 |
| `test/corpus/ai_vera.py --seme N --n 12` | Crea quiz con i fornitori veri (chiave dal proxy), controlli C1-C3 | reali | no (strumento) |
| `test/corpus/fonte.py` | Argomento del seme (2-15 pagine) dal PDF, condiviso da stress e AI vera | 0 | — |

Il job CI «Collaudo a corpus» è `continue-on-error` e non blocca la pubblicazione: i difetti noti (U-207, U-209) lo tengono rosso finché non vengono corretti.

## Regole

- **Indice**:
  - I1: non vuoto e denso (≥ 1 argomento ogni 30 pagine);
  - I2: pagine in ordine;
  - I3: niente argomenti mancanti o doppi;
  - I4: niente argomenti oltre la fine del PDF.
- **Piano**:
  - P0: creato, oppure critico dichiarato;
  - P1: tutti i livelli, oppure dichiarati nella nota «Piano parziale»;
  - P2: niente sessioni nel passato;
  - P3: ore massime;
  - P4: finestre;
  - P5: niente sovrapposizioni;
  - P6: livelli e prerequisiti in ordine;
  - P7: niente sessioni oltre l'esame;
  - P8: ordine del libro;
  - P9: una stima «ottimale» non può produrre un piano «critico».
- **Viste**:
  - O1: Oggi mostra le voci di oggi;
  - A1: l'Agenda mostra le voci giorno per giorno.
- **Ripianifica**:
  - R1: i ritardi sono le voci passate non fatte;
  - R2: le proposte cadono da domani all'esame;
  - R3: dopo «applica» nessun giorno supera le ore massime;
  - R4: `fattibile()` è coerente con le proposte.

Mutazioni (`--mutazioni`): per ognuna di P1-P8 si rompe il piano apposta e la regola deve scattare. Esito: 8/8 su tutti i 30 piani dei semi 1-5.

Due falsi rossi del collaudo sono stati corretti prima di contare.
- **R2.** Uno spostamento allo stesso giorno è legittimo se va in un buffer.
- **P1.** I livelli mancanti erano tutti dichiarati nella nota «Piano parziale» (`src/07-pianificatore.ts:556-566`). Il difetto vero era a monte, ed è diventato la regola P9.

## Esiti a 0 token (semi 1-5, 30 piani)

| Regola | Piani rossi | Difetto | Voce |
|---|---|---|---|
| I2/I3 | 15 (I3: 5) | Righe senza numero dell'indice OpenStax lette come argomenti: Economia, Fisica e Statistica, a ogni giro | U-207 |
| P9 | 3 | Stima «ottimale» (es. 115 h su 173) e piano «critico» con 164 attività fuori calendario | U-208 |
| R3 | 28 | Ripianifica dei piani AI oltre le ore massime (buffer senza minuti, capienza in step) | U-209 |
| P1, P2-P8, O1, A1, R1, R2, R4 | 0 | — | — |

- **Tempi**: estrazione dell'indice 0,7-1,0 s; piano 35-86 ms; circa 2 s per libro (4 s con le mutazioni).
- **CI** (run 221): 66 s in totale, di cui 2 s di scarico con la cache e 15 s di collaudo.

Stress a 0 token, seme 1: Farmacologia, 14 pagine, 36.209 caratteri.
- N = 1.000: 1.000 domande pronte in 9,8 s, 167 lotti su 337 ammessi, compito lungo massimo 96 ms, quiz da 860 KB, apertura in 0,09 s.
- N = 200: 1,3 s, 200 KB.
- Seme 2 (Psichiatria): 0 violazioni.
- Oltre 200 si arriva solo chiamando `CreaQuiz.avvia` direttamente: il modulo (anche i campi avanzati) si ferma a 200 e QuizPiano a 60 (U-211, falso allarme).

## AI vera (seme 1: Fisica 13.2 «Wave Properties», 6 pagine, 15.330 caratteri, 12 domande a scelta multipla)

Chiavi: groq, gemini, cohere. Xkiro è rifiutata (401, U-210); Requesty ha la chiave valida ma il credito è esaurito.

| Giro | Pronte | In revisione | Scartate | Tempo | Chiamate | Token (ingresso + uscita) | Scarti «citazione» |
|---|---|---|---|---|---|---|---|
| quiz12 | 1 | 2 | 42 | 821 s | 13 | 41.567 | — |
| quiz12b | 0 | 3 | 39 | 645 s | 12 | 51.011 | 28 su 39 |
| quiz12c | 0 | 8 | 51 | 1.249 s | 18 | 67.294 | 42 su 51 |

Le 72 domande grezze di quiz12c, con le citazioni proposte prima dei controlli:

| Fornitore (modello) | Domande | Con citazioni | Nella lingua della fonte | Citazioni grezze che superano il controllo finale |
|---|---|---|---|---|
| groq (gpt-oss-120b) | 37 | 37 | 10 (27 tradotte in italiano) | 12 su 72 in totale; 1 in più dopo la riparazione |
| gemini (3.5-flash-lite) | 19 | 4 | 4 | |
| cohere (command-a-plus) | 16 | 6 | 6 | |

- **Esclusa la causa ipotizzata in `src/07-creaquiz.ts:108`.** Nessuna citazione passava il confronto senza punteggiatura per poi cadere al controllo finale (0 su 72).
- **Cause misurate:**
  - Groq traduce le citazioni nella lingua della domanda (73%) e in 5 chiamate di scrittura su 8 tronca l'uscita a 3.072 token.
  - Gemini e Cohere spesso non danno citazioni (25 domande su 35). Non è chiaro se le omettano o le scrivano con un'altra chiave: lo strumento legge solo `cit[].t`, come l'app.
- **La fonte di Fisica è mutilata:** pdf.js perde le formule e restano gli esercizi «a. b. c. d.».
- **Qualità delle domande in revisione:** buona. Ampiezza, periodo da 50 Hz, distrattori plausibili, citazioni inglesi letterali.
- **Rampa non lanciata** (5 giri singoli, 4 cumulativi, 200 domande con tutti i fornitori). Con 0 pronte su 12, il costo per domanda pronta non è definito; il primo giro ne dava 1 ogni 41,6k token. Prima va corretta la resa (voce U-212).

### U-212: citazioni nella lingua della fonte (08/12, sera)

Stesso seme 1, stesse chiavi (groq, gemini, cohere), 12 domande a scelta multipla.

| Giro | Cosa cambia | Pronte | In revisione | Scartate | Scarti «citazione» | Tempo | Token (ingresso + uscita) | Token per pronta |
|---|---|---|---|---|---|---|---|---|
| quiz12c | prima di U-212 | 0 | 8 | 51 | 42 (82%) | 1.249 s | 67.294 | — |
| u212a | regola `cit`: lingua della fonte, senza tradurre, "t" e "f", almeno una per domanda | 9 | 3 | 31 | 10 (32%) | 523 s | 68.875 | 7.653 |
| u212b | + `trattoFonte`: citazione con la formula persa dal PDF → tratto vero della fonte | **12** | 0 | 25 | **2 (8%)** | 569 s | 73.062 | 6.088 |
| u212c | stessa cosa, regola accorciata (peso di `quiz-cervello.js`) | **11** | 1 | 28 | **7 (25%)** | 888 s | 80.626 | 7.330 |

- **Esito:** criterio di U-212 (≥ 6 pronte su 12, scarti «citazione» < 30%) rispettato da u212b e u212c, cioè dal codice consegnato; u212a (solo il prompt) no (32%). Variabilità tra due giri uguali: 12 contro 11 pronte, 8% contro 25% di scarti «citazione»: con modelli non deterministici un giro solo non basta a confrontare due versioni.
- **Citazioni grezze di u212a** (48 domande con citazione su 49): in italiano 4 su 46 (prima 27 su 37 per Groq), alla lettera 36 su 48 (prima 12 su 72).
- **Gemini e Cohere le scrivono nel formato giusto** (`[{t, f}]`): prima le omettevano, non usavano un'altra chiave.
- **Le 12 citazioni grezze che restavano fuori** erano quasi tutte formule rimesse dal modello dove pdf.js le ha perse («the relationship … is f = 1/T or just as…» contro «… is  or  just as…»), più un pedice (`v_w` contro `v w`) che il confronto «solo lettere» di `07-creaquiz.ts:108` lasciava passare e la riga 128 bocciava. Rigiocate nel controllo dell'app dopo `trattoFonte`: bocciate da 9 a 4, e le 4 sono quasi solo formula.
- **Qualità a campione (u212b, 3 su 12):** buona. Ampiezza, gabbiano che percorre 2X in un ciclo, velocità da 10 m e 5 s; citazioni inglesi alla lettera. Un difetto di contenuto: «onda in una ciotola» per «ocean wave» (traduzione del modello nel testo della domanda).
- **Resta da fare** (fuori da U-212): Groq gpt-oss-120b ragiona dentro i token di uscita e in quiz12c tronca a 3.072 (`maxOutPer`, `07-codaquizrunner.ts:136`); le formule perse da pdf.js (proposta U-213: ritaglio della pagina).
