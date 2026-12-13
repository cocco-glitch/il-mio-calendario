# Variante L e sostegni a 0 token: architettura e collaudo coordinato (11/12/2026 sera)

Decisione dell'utente dell'11/12 sera:
- B e C subito;
- tetto di `quiz-cervello.js` a 25 KB (12/12: 26 KB, decisione dell'utente, per la memoria del cantiere nel lavoro);
- F sì: il «perché» di un distrattore si scrive solo quando lo studente lo sceglie;
- giudici Opus sì;
- variante L (domande fatte in locale, AI solo come revisore) impostata insieme a tutti i sostegni a 0 token, con **un solo collaudo coordinato** per spendere meno token.

Scheda di partenza: `docs/scouting/2026-12-11-quiz-pochi-token.md`.

## 1. Dove va il costo oggi (misurato, prova vera int1 dell'11/12)
| Fase | Chiamate | Token d'ingresso | Token d'uscita | Note |
|---|---|---|---|---|
| Scrittura (Groq e Gemini) | 8 | 17.419 | 20.254 | **l'uscita supera l'ingresso**: domande, opzioni, 4 «perché», passaggi |
| Revisore cieco | 9 | ~15.300 (46.318 car / ~3,0) | piccola | Cohere non contava i token, corretto in f588179 |
| Controllo delle correzioni | 8 | ~32.400 (97.341 car / ~3,0) | piccola | il JSON di una domanda pesa 1.681 car (perché 485, passaggi 420) |

**Correzione della stima di stamattina:** contando anche l'uscita (Groq conta ingresso + uscita nei 200k token al giorno), la scrittura vale **~40% dei token**, non il 27–32%. Il tetto teorico del risparmio di L sale di conseguenza. I conteggi di Cohere si misurano dal prossimo giro (f588179).

### 1.1 Misura di B e C prima del codice (11/12 notte, 0 token, `test/corpus/banco_prompt.mjs`)
**La stima della scheda di scouting (B + C ≈ −16% d'ingresso) era sbagliata.** Contava le pagine intere dell'unità (~10.000 car), ma la coda manda ai revisori solo il pezzo del lotto: 1.500–3.000 car di FONTI a chiamata. Con 5–6 domande le finestre ± 2 si sovrappongono e coprono quasi tutto il pezzo.

| int1 (197.118 car d'ingresso) | FONTI di allora | ± 2 (scelto) | ± 1 | ± 0 |
|---|---|---|---|---|
| Revisore cieco, 8 chiamate | 18.899 | −2.722 (−6,7% del prompt) | −6.698 (−16,4%) | −11.897 (−29,2%) |
| Correzioni, 6 su 8 misurabili (2 registri troncati) | 15.878 | −2.150 (−3,3%) | −5.897 (−9,0%) | −10.253 (−15,6%) |

- **C** (regole e lezioni dei completamenti fuori dai lotti di sole multiple, doppione di `REGOLA_ARGOMENTO` tolto): −444 car a chiamata di scrittura, −3.552 su int1 (−1,8%). Le regole di forma restano: servono quando il fornitore non regge lo schema JSON.
- **B ± 2 + C: −8.424 car misurabili, −4,3% dell'ingresso di int1.** Revisore cieco ± 2 su altri giri: fisica-it v6e −14,1%, economia v6e −10,7%, farmacologia v6e −2,6% (registri parziali).
- **La leva più grande è F:** i «perché» pesano ≥ 21.731 car nelle correzioni di int1 (11% dell'ingresso) e 17.955 dei 53.889 car d'uscita della scrittura (33%).
- **F misurato col codice vero (11/12 notte, blocco 2, `banco_prompt.mjs` sezione F):** su int1 l'uscita della scrittura perde gli «ew», 18.043 car su 52.952 (34,1%, ≈ 6.900 token a 0,382 tok/car del giro); l'ingresso perde 24.971 car (12,7% del giro): correzioni 20.539 car di «perche» nel JSON + 348 car d'istruzioni × 8 chiamate (24,0% delle correzioni), scrittura 206 car × 8. Sugli altri registri la quota d'uscita è stabile: fisica-it v6e 32,8%, economia EN v6e 32,9%, biologia-it v6e 33,9% (l'ingresso lì vale 2,4–3,3% perché i registri v6e hanno 1–3 correzioni, troncate).
- La finestra è un parametro (`imc-quiz-finestra`: 0–9, predefinito 2, `no` = testo di prima per il braccio A): il collaudo può provare ± 1 senza codice nuovo. Sotto ± 2 solo con misura dello scarto.

## 2. Variante L: pipeline
```
FONTI numerate ⟨n⟩ (numera(), già esiste)
  │  0 token ─────────────────────────────────────────────────────────────
  ├─ L1 Frasi candidate (D): punteggio di lingua e struttura, non filtro
  ├─ L2 Chiave: termine definito, termine nominato, valore con unità
  ├─ L3 Item: T1 «Come si chiama…?» · T2 «Che cos'è X?» · T3 completamento (E) · T4 valore numerico
  ├─ L4 Distrattori dal libro: chiavi sorelle dello stesso tipo (stessa unità o capitolo)
  ├─ L5 Passaggi locali: frase citata ± 1 con «(p. N)»; nessun «perché» dei distrattori (F)
  ├─ filtro locale esistente (controlla) + riparazioni a 0 token (I)
  │  AI ────────────────────────────────────────────────────────────────────
  ├─ L6 Revisore cieco con la finestra B (frasi citate ± 2), non le pagine intere
  └─ L7 Controllo delle correzioni con finestra B, senza «perché» da controllare:
        sostituisce i distrattori deboli o anch'essi corretti nella stessa chiamata (I)
  Ripiego per unità: se L dà meno della quota, il resto lo scrive l'AI (percorso B+C).
```

### Moduli e file
| Pezzo | Dove | Token | Note |
|---|---|---|---|
| L1–L5 «cantiere» | nuovo `src/su-richiesta/07-cantierequiz.ts`, chunk nuovo `quiz-cantiere.js` (tetto 9 KB: proposto 6, alzato dall'utente il 12/12 a 7, a 8 per i filtri dopo i giudici e a 9 per zona d'esercizio e unità di tempo) | 0 | funzioni pure, testabili in Node come `FiltroQuiz` |
| L6–L7 | `revisiona()` di `07-cervelloquiz.ts`, con l'opzione `finestra` (B) e l'opzione `senzaPerche` (F) | AI | nessun terzo revisore: si riusano le 2 chiamate di oggi |
| B (finestra) | `citate()` → frasi citate ± 2 numerate al posto delle pagine intere | − | vale anche per il percorso AI di oggi |
| C (regole corte) | `msgGenera()`: si tolgono le regole già imposte dallo schema JSON | − | solo il percorso AI |
| F (perché su richiesta) | quiz in app: alla risposta sbagliata «Perché è sbagliata?» → 1 chiamata piccola (domanda + distrattore + frase citata), salvata nella domanda | ~300 token per errore, solo quando serve | senza rete si mostra la frase citata (0 token) |
| Scelta della variante | `localStorage imc-quiz-variante` = 'L' (come 'fatti' per la B) | − | spenta di predefinito fino al collaudo |

### Regole di L1–L4 (⭐ universalità: solo lingua e struttura, IT ed EN)
- **L1, frase candidata:**
  - definitoria: «X è/sono…», «si chiama/viene detto/si definisce», «X is/are…», «is called/known as/defined as»;
  - causale: «perché/poiché/quindi», «because/therefore»;
  - enumerativa e numerica: valore + unità;
  - lunghezza 8–45 parole.
  - Escluse: intestazioni, didascalie («Figura/Tabella/Figure/Table N»), consegne d'esercizio, obiettivi della sezione, rimandi («vedi capitolo»).
- **L2, chiave:**
  - il soggetto nominale prima del verbo definitorio, oppure il termine dopo «si chiama/called»;
  - per T4, numero + unità.
  - Scartata la chiave che compare nella domanda in un'altra forma (stessa radice).
- **L4, distrattori:**
  - chiavi di altre frasi definitorie della stessa unità, poi dello stesso capitolo;
  - stessa categoria morfologica (suffisso, numero di parole, maiuscola iniziale) e lunghezza simile alla corretta (regola della corretta più lunga);
  - per T4: valori perturbati con regole (×0,5, ×2, ± un ordine di grandezza, unità sorella).
  - Servono almeno 4: altrimenti l'item passa a T3 (completamento) o va al ripiego.
- **Vietato (⭐ universalità):** elenchi di termini di una materia, nomi o pagine di un libro.
- **Prova:** banco con 6 libri (biologia-it, chimica-it, fisica-it, fisica EN, economia EN, farmacologia EN).

## 3. Sostegni a 0 token messi in gioco e dove agiscono
| Sostegno | Percorso AI di oggi | Variante L | Misura nel banco offline |
|---|---|---|---|
| B finestra ± 2 | revisore e controllo correzioni | revisore e controllo correzioni | caratteri del prompt ricostruito |
| C regole corte | scrittura | — | caratteri del prompt |
| D frasi scelte in locale | scrittura (frasi in evidenza, il resto resta) | L1 | frasi per unità, copertura dell'unità |
| E completamenti locali | — | T3 | item per unità |
| F perché su richiesta | scrittura senza `ew` | L5 | caratteri d'uscita tolti |
| I riparare prima di scartare | già attivo | già attivo + L7 | scarto, riparate |
| Filtro locale `controlla` | già attivo | sugli item di L | item che passano |

## 4. Collaudo coordinato (un giro solo)
### Passo 1 · banco a 0 token (nessuna chiamata AI)
- L1–L5 girano sui 6 libri del corpus e producono:
  - item per unità e per libro → criterio «≥ 200 per libro»;
  - quota di item che passano il filtro locale;
  - caratteri dei prompt B, C, F ricostruiti sulle chiamate registrate (`chiamateTutte` di int1, v5, v6e).
- **Uscita:** stima dei token per pronta di ogni braccio prima di spendere un token.
- **Se L non arriva a 200 domande per libro su almeno 2 libri, ci si ferma qui** e si discute con l'utente.

### Passo 1 · esito (12/12, 0 token)
Strumenti: `test/corpus/banco_cantiere.mjs` (domande del cantiere per libro), `banco_prompt.mjs --json` (A e BCF in token sui registri v6e), `banco_l.mjs` (L con il `revisiona()` vero e un fornitore finto che registra i prompt; 12 domande per unità in blocchi da 6 come la coda; ripiego = token per pronta di BCF; ipotesi ottimista: ogni domanda del cantiere diventa pronta).

| libro | A tok/pronta | BCF | L | L vs BCF | cantiere su 36 chieste | dal cantiere in coda su 200 |
|---|---|---|---|---|---|---|
| biologia-it | 5.955 | 5.193 | 4.728 | −9% | 5 (0 mult + 5 compl) | 34 |
| chimica-it | 2.839 | 2.449 | 1.874 | −23% | 15 (10 + 5) | 200 |
| fisica-it | 7.072 | 5.683 | 4.386 | −23% | 10 (7 + 3) | 200 |
| fisica EN | 3.865 | 3.129 | 2.628 | −16% | 10 (4 + 6) | 131 |
| economia EN | 7.199 | 6.029 | 5.279 | −12% | 6 (4 + 2) | 200 |
| farmacologia EN | — (v6e senza pronte) | — | — | — | 36 (35 + 1) | 200 |

- **Soglia di arresto superata:** L arriva a 200 domande per libro (in coda) su 4 libri su 6, uno IT (chimica-it, fisica-it) e uno EN (economia, farmacologia).
- **BCF vs A:** −13% / −20% di token per pronta (soglia di adozione −15%: al limite, decide il passo 2).
- **Una domanda del cantiere costa ~1.000–1.300 token** (revisione: cieco + correzioni, più la traduzione per le inglesi) contro ~2.400–6.000 di una pronta BCF: il risparmio di L è proporzionale alla quota coperta dal cantiere.
- **Quota dei completamenti in pratica:** il 30% di un blocco da 6 per difetto è 1 completamento (16,7%). Su fisica EN (535 completamenti in proiezione, 97 multiple) è il limite che pesa.
- **Biologia-it non misura L:** il cantiere copre 5 domande su 36 (solo completamenti), il braccio L sarebbe all'86% ripiego BCF.

### Passo 2 · giro vero A/B/L con gli stessi semi
| Braccio | Cosa | Libri × unità × domande |
|---|---|---|
| A (controllo) | percorso di oggi | 2 × 2 × 12 |
| BCF | percorso AI con B + C + F | 2 × 4 × 12 |
| L | L + B + F, ripiego BCF dove L non basta | 2 × 4 × 12 |

- **Libri:** biologia-it (Fasano) e fisica EN.
- **A ridotto (2 unità):** fa da controllo contemporaneo e il confronto storico resta il v5 (Opus 81%). Una misura in meno di metà, risparmio di ~190k token gratuiti.
- **Chiavi:** Groq, Gemini e Cohere gratuite; Cohere ha 1.000 chiamate al mese.
- **Durata:** stima di 1–2 giorni di quota Groq (200k token al giorno per modello): ~95 pronte A, ~95 BCF, ~95 L.

### Passo 2 · esito (12/12, giro vero, fornitori gratuiti)
Stesse unità dei registri v6e (`--testo`), semi 23 e 26, 12 domande per unità; bracci alternati per spartire le quote. 6 giri in 54 min, 0 € di spesa, 636.322 token (ingresso + uscita).

| giro | unità | pronte/chieste | candidate | scarto | token (in+out) | tok/pronta | dal cantiere |
|---|---|---|---|---|---|---|---|
| A chimica-it | 2 | 24/24 | 49 | 51% | 154.433 | 6.435 | — |
| BCF chimica-it | 3 | 36/36 | 45 | 20% | 77.388 | 2.150 | — |
| L chimica-it | 3 | 36/36 | 60 | 40% | 105.095 | 2.919 | 5 |
| A fisica EN | 2 | 24/24 | 31 | 23% | 61.122 | 2.547 | — |
| BCF fisica EN | 3 | 36/36 | 62 | 42% | 121.596 | 3.378 | — |
| L fisica EN | 3 | 36/36 | 61 | 41% | 116.688 | 3.241 | 0 |

- **Il cantiere ha dato 5 pronte su 72 (7%), non 25 (35%) come nel passo 1.** Percorso delle sue domande (generate sull'unità intera → arrivate ai revisori → pronte): chimica-it 17 → 6 → 5; fisica EN 26 (4 multiple, 22 completamenti) → 0 → 0. Tre cause:
  1. **completamenti inglesi non riparabili:** la riparazione nella stessa chiamata di L7 (`_correggi`) vale solo per le multiple; un completamento con «parole inglesi» si scarta (motivo «inglese»). Su fisica EN sono 22 su 26. `banco_l.mjs` li contava come traducibili: errore del modello di stima;
  2. **il cantiere vede solo le pagine del blocco:** la coda passa a ogni blocco una finestra dell'unità (`selezionaPagine` + `adattaPagineAlBudget`, `07-codaquizrunner.ts:387-389`), non l'unità intera come nel banco;
  3. **1 completamento per blocco da 6** (30% per difetto).
- **Rumore fra giri:** A chimica-it costa 6.435 tok/pronta qui e 2.839 nel v6e sullo stesso testo (×2,3). Con un giro per braccio le differenze di token del ±20–30% non si distinguono dal rumore: BCF è −67% su chimica-it e +33% su fisica EN rispetto ad A.
- **Conseguenza:** il braccio L di questo giro è per il 93% ripiego BCF; il passo 3 non può giudicare L. Prima vanno corrette le cause 1 e 2, poi si ripete solo L.

### Passo 2b · solo L, dopo le correzioni delle cause 1 e 2 (12/12, commit 128aa7d)
Stessi semi e unità del passo 2. Correzioni: i completamenti con sole «parole inglesi» vanno a L7 (domanda e risposte tradotte nella stessa chiamata; il filtro controlla anche le risposte); la coda passa al cervello l'unità intera (`unita`), `CantiereQuiz.scegli` prende prima le domande della finestra e aggiunge ai revisori le pagine citate fuori finestra. 2 giri, 17 min 39 s, 243.442 token, 0 €.

| giro | pronte | dal cantiere (pronte) | cantiere → revisori | candidate | scarto | token | tok/pronta | car d'ingresso/pronta | chiamate genera |
|---|---|---|---|---|---|---|---|---|---|
| BCF chimica-it (passo 2) | 36 | — | — | 45 | 20% | 77.388 | 2.150 | 4.558 | 8 |
| L chimica-it (passo 2) | 36 | 5 | 6/17 | 60 | 40% | 105.095 | 2.919 | 5.850 | 12 |
| **L chimica-it (2b)** | 36 | **12** (3 completamenti) | **15/17** | 54 | 33% | 107.282 | 2.980 | 6.351 | 11 |
| BCF fisica EN (passo 2) | 36 | — | — | 62 | 42% | 121.596 | 3.378 | 8.245 | 16 |
| L fisica EN (passo 2) | 36 | 0 | 0/26 | 61 | 41% | 116.688 | 3.241 | 8.255 | 16 |
| **L fisica EN (2b)** | 36 | **3, tutte sbagliate** | 6/26 | 83 | 57% | 136.160 | 3.782 | 9.627 | 19 |

- **Chimica-it:** le cause 1 e 2 erano quelle giuste (dal cantiere 5 → 12 pronte, 15 domande su 17 arrivano ai revisori), ma i token non scendono.
- **Causa 4, ripiego per blocco:** un blocco coperto in parte chiama comunque l'AI con tutta la finestra di pagine; il cantiere risparmia solo l'uscita della scrittura (chimica-it: genera 14.021 token d'uscita contro 15.746 di BCF) e le chiamate di scrittura non calano (11 contro 8). **Tetto strutturale di L:** il cantiere sostituisce solo chi scrive, non i revisori; la scrittura pesa il 31–48% dei token dei giri, quindi a copertura c il risparmio massimo è circa c × 37–47% (chimica-it, c = 33%: −12…−16%; farmacologia, c ≈ 100%: −37…−47%).
- **Causa 5, domande del cantiere riproposte:** una domanda del cantiere scartata dopo i revisori non entra in `gia` (risultati + sospese) e il blocco dopo la ripropone: su fisica EN 32 passaggi al cieco per 8 domande distinte («The luminous flux of a bulb…» 7 volte), 26 scarti «inglese». Si paga più volte la stessa domanda.
- **Causa 6, numeri rotti dal PDF (difetto di precisione):** «2,000 lm» letto come 2 lm (separatore delle migliaia preso per decimale), «3.00 10 8 m/s» → «8 m/s» e «the r 2 term» → «2 term» (esponente perso nell'estrazione). Il cieco sceglie l'opzione più vicina e L7 le traduce: sono le 3 pronte del cantiere su fisica EN, tutte sbagliate. L è spenta per difetto (`imc-quiz-variante`), quindi non arrivano all'utente. Nel banco a 0 token sui 6 libri il caso riguarda 2 domande numeriche su 54.
- **Rumore dei token:** i modelli che ragionano contano il ragionamento nell'uscita (revisiona: command-a-plus circa 2.700 token d'uscita a chiamata, command-a-03 circa 260); quale modello risponde dipende dalle quote. Per confrontare le varianti si usano i caratteri d'ingresso per pronta e le chiamate, non i token d'uscita.
- **Conseguenza:** il passo 3 non si lancia; prima vanno corrette le cause 6 (precisione) e 5 (spreco), e va decisa la 4 (ripiego per unità) sapendo il tetto.

### Passo 2c · L dopo numeri rotti e memoria del cantiere (12/12, commit 6f0598e)
Correzioni: niente domande numeriche da esponenti persi, apici dell'unità e migliaia ambigue; le domande del cantiere date in un lotto si salvano nel checkpoint e non tornano nei lotti dopo. Farmacologia aggiunta (copertura alta; il suo giro v6e non ha pronte, quindi manca un braccio di riferimento). 3 giri, 14 min 40 s, 251.262 token, 0 €.

| giro | pronte | dal cantiere | candidate | scarto | token | tok/pronta | car d'ingresso/pronta | chiamate genera | passaggi al cieco (ripetuti) |
|---|---|---|---|---|---|---|---|---|---|
| BCF chimica-it (passo 2) | 36 | — | 45 | 20% | 77.388 | 2.150 | 4.558 | 8 | 51 |
| **L chimica-it (2c)** | 36 | **14** (5 completamenti) | 50 | 28% | 80.189 | 2.227 | 5.504 | 9 | 50 (0) |
| BCF fisica EN (passo 2) | 36 | — | 62 | 42% | 121.596 | 3.378 | 8.245 | 16 | — |
| **L fisica EN (2c)** | 36 | **0** | 69 | 48% | 113.310 | 3.148 | 8.404 | 16 | 61 (0; nel 2b 78 con 7 ripetute) |
| **L farmacologia (2c)** | 36 | **32** | 46 | 22% | 57.763 | 1.605 | 4.037 | 2 | 46 (0) |

- **Memoria:** nessuna domanda passa due volte dal cieco (nel 2b su fisica una arrivava 7 volte).
- **Numeri:** nessuna domanda numerica rotta fra le pronte; nel banco dei 6 libri si perde solo «2 lm» (53 domande numeriche su 54).
- **Farmacologia (copertura 32/36):** 1.605 tok/pronta, 2 sole chiamate di scrittura, 4 min 25 s; il più basso dei giri del collaudo, ma senza braccio di riferimento sullo stesso testo.
- **Fisica EN, causa 7, completamenti tradotti a metà:** 9 domande del cantiere arrivate a L7, 0 pronte. Il revisore vero traduce la domanda ma non manda «risposte» (la scrive nella riga «In sintesi» dei passaggi o sotto «opzioni»), oppure toglie «……» lasciando la risposta nella domanda; la risposta inglese restava e il filtro scartava. Riparato a 0 token in `campiNuovi` (commit 2c461b1, dopo il giro).
- **Chimica-it:** il cantiere copre il 39% (14/36) ma i token per pronta restano quelli di BCF (+4%, dentro il rumore): la causa 4 (ripiego per blocco) resta.

### Passo 2d · fisica L dopo la causa 7, farmacologia BCF di riferimento (12/12, commit 4b811f0)
Fisica EN rifatta con i completamenti tradotti riparati (2c461b1); farmacologia con il braccio BCF che mancava. 2 giri, 5 min 56 s, 162.039 token, 0 €, 0 errori dei fornitori.

| giro | pronte | dal cantiere | candidate | scarto | token | tok/pronta | car d'ingresso/pronta | chiamate genera |
|---|---|---|---|---|---|---|---|---|
| BCF fisica EN (passo 2) | 36 | — | 62 | 42% | 121.596 | 3.378 | 8.245 | 16 |
| **L fisica EN (2d)** | 36 | **4** (completamenti tradotti) | 51 | **29%** | 87.183 | **2.422** | **6.294** | **10** |
| **BCF farmacologia (2d)** | 36 | — | 42 | **14%** | 74.856 | 2.079 | 4.294 | 8 |
| L farmacologia (2c) | 36 | 32 | 46 | 22% | 57.763 | 1.605 | 4.037 | 2 |

- **Fisica EN:** la causa 7 è chiusa (4 completamenti del cantiere arrivano tradotti e pronti; nel 2c erano 0). Rispetto a BCF: −24% di caratteri d'ingresso per pronta, 10 chiamate di scrittura invece di 16, scarto 29% contro 42%. Il cantiere copre solo il 4/36: il risparmio viene soprattutto da meno scarti (4 ancora per «inglese»), quindi va confermato con un secondo seme prima di attribuirlo a L.
- **Farmacologia:** L scrive con 2 chiamate invece di 8 e usa −23% di token per pronta, ma i caratteri d'ingresso calano solo del 6% (i revisori leggono tutto come in BCF, e L7 traduce le domande del cantiere) e lo scarto sale da 14% a 22% (8 scarti «inglese»). Lo scarto peggiore va contro la regola dello scarto minimo: è la prima cosa da guardare dopo i giudici.

### Passo 3 · giudici ciechi
- Opus giudica tutte le pronte e le sospese, mescolate senza il braccio.
- Seconda lettura Sonnet sul 30%, per l'accordo tra giudici.
- **Misure per braccio:**
  - precisione con IC95% (Wilson);
  - scarto = (candidate − pronte) / candidate;
  - buone bocciate a torto;
  - token d'ingresso e d'uscita per pronta;
  - item per unità.

### Soglie pre-registrate (non si spostano dopo)
- **L si adotta se tutte e quattro valgono:**
  1. precisione ≥ 80% e limite inferiore dell'IC95% ≥ 70%;
  2. differenza con BCF ≥ −5 punti;
  3. scarto ≤ BCF;
  4. ≥ 200 domande per libro (banco) su un libro IT e uno EN.
- **BCF sostituisce A se:** precisione non inferiore di oltre 5 punti e token per pronta ≥ 15% in meno.
- **Limite onesto di potenza:** con ~95 pronte per braccio l'IC95% è ± 8 punti. Si vedono differenze di ~12 punti, non di 3. Lo dico prima di misurare.

### Passo 3 · esito (12/12, giudici ciechi)
**Protocollo:**
- 292 domande (264 pronte e 28 sospese) di A, BCF ed L su chimica-it, fisica EN e farmacologia, in 9 lotti per unità.
- Opus le giudica tutte; Sonnet rilegge il 30% (88).
- I giudici non sanno né il braccio né se la domanda è pronta o sospesa.
- Si giudicano domanda, opzioni o risposte e citazioni, senza passaggi e senza «perché»: le sospese non li hanno, e con F esistono solo in A.
- Verdetto 1 = «la daresti a uno studente così com'è»: un difetto lieve (refuso, distrattore assurdo) basta per lo 0.
- Brief, script e giudizi sono in `test/corpus/giudici_p3/` (`calcola.py` rifà le tabelle); i lotti con il testo dei libri restano fuori dal repository.
- **Costo:** 12 subagenti, circa 1,27 milioni di token elaborati, contro i ~370k stimati. La stima contava una lettura del lotto, ma ogni giudice rilegge il suo contesto a ogni passo (7–10 passi). Durata 4 minuti in parallelo.

| Libro | Braccio | Pronte | Verdetto 1 (Opus) | IC95% | Bloccanti | Lievi | Sospese giudicate buone |
|---|---|---|---|---|---|---|---|
| chimica-it | A | 24 | 58% | 39–76 | 3 | 7 | 1 su 2 |
| chimica-it | BCF | 36 | 78% | 62–88 | 4 | 4 | 2 su 5 |
| chimica-it | L | 36 | 53% | 37–68 | 7 | 10 | 1 su 8 |
| fisica EN | A | 24 | 58% | 39–76 | 0 | 10 | 0 su 2 |
| fisica EN | BCF | 36 | 69% | 53–82 | 4 | 7 | 3 su 6 |
| fisica EN | L | 36 | 67% | 50–80 | 2 | 10 | 0 su 3 |
| farmacologia | BCF | 36 | 72% | 56–84 | 1 | 9 | 2 su 2 |
| farmacologia | L | 36 | **31%** | 18–47 | 16 | 9 | — |

- **Per braccio:**
  - A 58% [44–71] su 48;
  - BCF 73% [64–81] su 108;
  - L 50% [41–59] su 108;
  - sugli stessi due libri (chimica + fisica): A 58%, BCF 74% [62–82], L 60% [48–70].
- **Senza difetti bloccanti** (i lievi si riparano a 0 token): A 94% [83–98], BCF 92% [85–96], L 77% [68–84].
- **Dentro L, per provenienza:**
  - domande del cantiere 26% [16–40] su 50, 56% senza bloccanti;
  - domande scritte dall'AI 71% [58–81] su 58, 95% senza bloccanti, cioè come BCF.

  Il cantiere è la parte debole; il ripiego AI no.
- **Livello (Bloom) delle pronte:**
  - A: richiamo 52%, comprensione 25%, applicazione 23%;
  - BCF: richiamo 77%, applicazione 8%;
  - L: richiamo 83%, applicazione 6%.

  BCF fa meno domande di applicazione di A; non si sa ancora se per B, C o F.
- **Accordo tra giudici:** Opus e Sonnet concordano sull'86% (kappa 0,72, accordo sostanziale). Sonnet è più indulgente su A e BCF (75% e 80% contro 50% e 66% sul campione).
- **Cause nelle 37 domande del cantiere bocciate:**
  - distrattori 22;
  - risposta non univoca 20;
  - non autonoma 15;
  - italiano 13.

  Le forme ricorrenti, tutte di struttura e quindi generalizzabili:
  1. Definizioni («Che cos'è X?», «Come si chiama un Y che…») con i distrattori presi dalle definizioni di voci della stessa classe, che valgono anche per la voce chiesta (farmacologia, 9 bloccanti).
  2. Frasi senza contesto: anafore («ciò», «In questi casi», «infatti», «La bottiglia») e dati di esempi svolti («1,13 atm», «500 K») che nella frase niente determina.
  3. Frammenti di tabella (intestazioni incollate, dosi senza il farmaco; «10 gr» letto come grammi).
  4. Distrattori ×10 o ÷10 implausibili e distrattori di altra categoria («Stitichezza», «lussac», «Sali»).
  5. Nomi lasciati in inglese dalla traduzione di L7 («Omeprazole») e refusi da PDF («piÜ»).

  I revisori L6 e L7 non le fermano: il cieco trova la parola della frase e la conferma, senza vedere che anche altre opzioni sono vere.

**Verifica delle soglie pre-registrate:**
- **L:**
  1. precisione ≥ 80% con limite inferiore ≥ 70% — ✗ (50% [41–59]);
  2. differenza da BCF ≥ −5 punti — ✗ (−23; −14 sugli stessi due libri);
  3. scarto ≤ BCF — ✗ (chimica 28% contro 20%, farmacologia 22% contro 14%; solo fisica 29% contro 42%).

  **L non si adotta.** Resta spenta per difetto, come è già.

  **12/12, decisione dell'utente («procedi», proposta 2):** F accesa per difetto (`FiltroQuiz.senzaPerche`: vale per ogni chiave tranne `imc-quiz-perche = 'sempre'`, che rimette il braccio A per i collaudi; `coda_vera.py --perche sempre`). B e C erano già il percorso per difetto, quindi oggi l'app scrive come BCF. Riserva dichiarata: livello «applicazione» 8% in BCF contro 23% in A.
- **BCF al posto di A:**
  - precisione non inferiore di oltre 5 punti — ✓ (+16 sugli stessi libri);
  - token per pronta ≥ 15% in meno — ✓ sul totale (A 4.491, BCF 2.764: −38%), ma ✗ su fisica da sola (+33%; su chimica −67%).

  Soglia raggiunta sul totale, con due riserve: A ha solo 24 pronte per libro (2 unità), e BCF fa meno domande di applicazione.

### Rigiudizio del cantiere dopo i filtri universali (12/12, proposta 1, commit 3b6a725)

Il cantiere aveva il 26% [16–40] di domande buone dopo i revisori (passo 3). Le forme bocciate sono diventate regole di lingua e di struttura (⭐ universalità; `test/cantiere.mjs` 29/29, IT+EN su 6 materie, ogni regola rossa senza il codice nuovo):
- frase che non sta in piedi da sola (rimandi, voce dell'autore, consegne d'esercizio, parte di figura, righe di tabella);
- T4 con un comparativo, un intervallo o due unità; distrattori senza ×10 e ÷10;
- T1/T2: distrattori della stessa categoria (genere comune ad almeno 3 termini), completati senza un'altra categoria; definizioni quasi uguali → nessuna domanda;
- T3: chiave ripetuta, oppure un'altra frase dell'unità completata da un altro termine.

| Misura | Valore |
|---|---|
| Domande del banco (6 libri, 0 token) | 159 → 75 (−53%) |
| Rigiudizio, 2 giudici Opus, primo giro di regole (77 domande nuove + 8 ancore, 263.512 token) | 35/77 = **45% [35–57]**; ancore 7/8 (l'ottava è un errore di preparazione del lotto) |
| Stima a 0 token con le regole finali, sui verdetti già dati | 28/48 = **58% [44–71]**; tolte 29 (22 bocciate, 7 buone); 11 nuove non giudicate |
| Domande buone sui 6 libri (volume × precisione) | ≈ 41 prima (159 × 26%, misurato dopo i revisori: il grezzo non era migliore), ≈ 44 dopo (75 × 58%, grezzo senza revisori): stesse buone, metà della spazzatura |

Soglia per riprovare L (circa 70% al giudice): **non raggiunta**. Bocciate che restano: dati di esempi o di problemi nei T4, ambiguità di classe nei T2/T3 («un antiacido…» completato da più farmaci della stessa classe), refusi della fonte, scenari d'esercizio senza consegna in testa. L resta spenta; il cantiere migliora intanto Crea quiz «dal testo» e le flashcard locali.

### Rigiudizio di conferma (12/12, proposta 3 della voce 55, commit 226de2b)

Regole entrate dopo l'ablazione (ognuna tolta da sola sui verdetti già dati): **zona d'esercizio** (niente domande dagli enunciati di esempi svolti, problemi, casi clinici ed esercizi numerati) e **unità di tempo** («2 hours», «1 ora»). Provate e scartate perché toglievano più buone che bocciate: chiave in testa con fratelli, T2 senza categorie.

| Misura | Valore |
|---|---|
| Domande del banco (6 libri, 0 token) | 75 → 69 |
| Lotto | 54 domande del cantiere (chimica-it 8, fisica EN 10, farmacologia 36) + 8 ancore a verdetto noto; 2 giudici Opus ciechi, 236.025 token |
| Verdetto 1 | 32/54 = **59% [46–71]**; senza le sole bocciate lievi 43/54 = 80% [67–88] |
| Per libro | chimica-it 4/8 = 50% [22–78]; farmacologia 21/36 = 58% [42–73]; fisica EN 7/10 = 70% [40–89] |
| Per tipo | T1 6/12 = 50% [25–75]; T2 1/5 = 20% [4–62]; T3 19/28 = 68% [49–82]; T4 6/9 = 67% [35–88] |
| Ancore | 7/7 (l'ottava esclusa: scelta multipla senza opzioni, errore di preparazione del lotto, lo stesso del rigiudizio precedente) |
| Ripetibilità del giudice | 49/50 domande con la stessa frase del giro precedente (opzioni solo rimescolate, o completamento ↔ scelta) hanno lo stesso verdetto; l'unica che cambia è l'unità di tempo (0 → 1, «2 hours»). 4 frasi mai giudicate: 2 buone |

**La stima a 0 token (66% [51–78]) non è confermata, per un errore di selezione.** Riconosceva una domanda già giudicata dalla frase più le opzioni nell'ordine: le domande con le opzioni rimescolate dalle regole di categoria finivano tra le «nuove non giudicate», e per lo più erano bocciate (13 su 21). Con la chiave sulla sola frase la stima avrebbe dato 29/50 = 58%; il giudice, sulle stesse 50, 30/50 = 60%. Per le prossime stime la chiave è la frase.

Bocciate che restano (22): **ambiguità di classe 11** (la frase vale anche per un altro termine della stessa classe descritto nelle pagine: H2-bloccanti, inibitori di pompa, antiacidi, lassativi osmotici); **distrattori di un'altra categoria 9** («Constipation» o «Laxative dependency» tra i farmaci, farmaci come distrattori di un disturbo); **frase non autonoma 4** (righe di tabella, scenario d'esercizio, frase monca, consegna senza articolo «Explore …»); **refusi della fonte 2**. Soglia per riprovare L (circa 70%): **non raggiunta**, L resta spenta. Tetto teorico se le 15 bocciate per classe e categoria sparissero senza perdere buone: 32/39 = 82%.

**Il filtro CONTESTO sulle domande scritte dall'AI? No (misura a 0 token, 12/12, proposta 2 della voce 55).** Sulle 242 domande AI giudicate da Opus nel passo 3 solo 4 erano «non autonome», e CONTESTO non ne prende nessuna; ne prende 5 (1 buona, 4 bocciate per altri motivi) dove «questo», «ciò» rimandano al testo della domanda stessa, che è italiano corretto. Richiamo sulle bocciate 4/85 = 5%, al prezzo di una buona: non entra in `FiltroQuiz`. Script: `node` su chiave e lotti del passo 3 (`p5-misura.mjs` nella cartella di lavoro della sessione).

### Proposte 1–3 della voce 56 (12/12 sera): stima a 0 token con la chiave sulla frase

Metodo: il cantiere di prima e quello nuovo girano sulle unità del rigiudizio; una domanda si riconosce dalla frase citata (libro + frase), il verdetto è quello dei giudici Opus (rigiudizio e passo precedente, 77 frasi giudicate). Prova della stima: sul cantiere di prima dà 32/54 = 59% [46–71], identico al rigiudizio. Poi il banco dei 6 libri (3 IT, 3 EN) per gli effetti fuori dal lotto giudicato.

| Proposta | Esito | Misura |
|---|---|---|
| 1. Ambiguità di classe: un termine della stessa categoria che un'altra frase descrive con le stesse parole piene (≥ 2 e ≥ 30%) esce dai distrattori; il completamento ambiguo diventa multipla | **Non entra** (regola dell'universalità: senza guadagno misurato la regola non entra, il caso resta ai revisori) | Con lo scarto quando la riparazione non trova 4 distrattori: 8 domande tolte, **4 bocciate e 4 buone** (Psyllium «wafer», Polyethylene glycol, Senna «teas», Omeprazole «prototype»), stima 60% [45–72]. Con il ripiego (la domanda resta com'era): **0 riparazioni riuscite** sul lotto, stima invariata. La sovrapposizione di parole non separa le buone dalle bocciate (Famotidine bocciata: 4 parole con Cimetidine; Famotidine buona: 3): l'ambiguità di classe è semantica |
| 2. Fuori dalla categoria della risposta (termine senza definizione o che completa a 4) un nome astratto (-tion/-sion, -ity, -ency, -ism; -zione/-sione, -ità, -enza, -ismo, con almeno 3 lettere prima: «Prism», «Cation», «City» non lo sono) non fa da distrattore a un termine concreto, e viceversa | Entra | Lotto: cambiano solo le 2 bocciate prese di mira («Constipation» fra i lassativi → la domanda diventa «Che cos'è psyllium?»; «Laxative dependency» fra i liquidi → Sorbitol); nessuna buona toccata. Banco: nessun'altra domanda cambia nei 6 libri. Variante larga (anche con la risposta senza categoria, misurata dopo): cambia 1 sola domanda del lotto, «volume», dove «pressione» ed «espressione» lasciano il posto a «continua» e «qual», peggio: resta la stretta |
| 3. Consegne senza articolo con i verbi che non sono anche nomi (explore, observe, compare, predict, discuss, identify; esplora, osserva, confronta, prevedi, discuti, identifica); zona d'esercizio anche nelle flashcard dall'appunto (`carte()`) | Entra | Lotto: tolta la sola bocciata «Explore …… of light». Banco: nessun'altra domanda cambia. «Use of…», «Design of…», «List prices…», «Leggi e principi…» restano frasi |

Stima dopo 2 + 3 (chiave sulla frase): **32/53 = 60% [47–72]**; tetto se le 2 bocciate cambiate dalla proposta 2 diventano buone: 34/53 = 64% [51–76]. **Soglia del 70% per il rigiudizio (proposta 4) non raggiunta nemmeno nel caso migliore: il rigiudizio non si lancia** (condizione confermata dall'utente), L resta spenta. `quiz-cantiere.js` 8.361/9.216 B gzip (+96 B). Test: `test/cantiere.mjs` 35/35, i tre nuovi rossi senza il codice in ogni lingua.

Bocciate che restano (21 su 53): ambiguità di classe 8 (alla portata dei revisori AI, non di una regola sulla lingua); distrattori di un'altra categoria 4 (2 cambiati dalla proposta 2, da rigiudicare; «nome», «lussac» fra le grandezze; farmaci come distrattori di un disturbo); refusi o righe di tabella della fonte 3; sinonimi assenti dall'unità 2 («densità», «lumens»); frasi da scenario o monche 2; completamenti banali o con la risposta nella frase 2 («castor bean» → «Castor oil»: il controllo guarda solo l'ultima parola della chiave). Fra le chiavi dell'unità entrano anche parole che non sono termini («nome», «lussac», «qual», «continua»): danno distrattori assurdi.

### Proposta 1 della voce 57 (12/12 notte): sospese buone e bloccanti di BCF, stima a 0 token sui verdetti del passo 3
Banco: le 292 domande del passo 3 (A, BCF, L su chimica-it, fisica EN e farmacologia) con i verdetti Opus; per ogni regola si conta chi fermerebbe fra buone, lievi e bloccanti.

| Regola candidata (struttura del libro o della risposta del revisore) | Bloccanti fermate | Buone fermate | Esito |
|---|---|---|---|
| Citazione fuori dalla sezione dell'argomento | 0 (la citazione di df668d6e0 è dentro la 30.3) | — | non entra |
| Citazione = opzione «a./b./c.» di un esercizio dentro il testo | 1 (d981c310c) | 1 (+3 lievi) | non entra: una sola fonte (fisica EN) |
| Citazione «spazzatura» (≥ 25% di parole numeriche, o «\|») | 1 (d2f911343) | 4 | non entra |
| Sospesa per «distrattore N anch'esso corretto» senza motivo (03d739e, già nel codice) | — | libera 4 buone su 6 (tutti i bracci; 1 lieve, 1 bloccante) | resta |
| Sospesa per «distrattore anch'esso corretto» con motivo | — | 2 buone su 5 (2 lievi, 1 bloccante) | non si tocca |
| Sospesa per rilievo «contenuto» | — | 2 buone su 3 | non si tocca: 3 casi |

- **Sospese buone (criterio 4):** 7 su 13 misurate prima di 03d739e; dopo, la stima è 4 su 9 (IC95% 19–73). Con 9–13 sospese il criterio non si decide: servono almeno 30 sospese giudicate.
- **Bloccanti (criterio 2):** 9 su 108; 7 sono di significato (due risposte difendibili 4, formule equivalenti comprese; risposta non nelle pagine 2; citazione di un'altra parte del capitolo 1) e nessuna regola di lingua o di struttura le separa senza fermare buone. La leva è il revisore AI, che si misura solo con un giro vero.
- **Conclusione:** a 0 token i criteri 2 e 4 non si spostano oltre 03d739e. Le misure attuali sono anteriori a F accesa per difetto (bf8d827) e a 03d739e: prima di altre modifiche serve un giro unico di misura col codice attuale.

### Giro unico di misura del cancello (voce 57, 12/12 sera): chimica-it col codice attuale (F accesa, 03d739e)
- **Giro vero:** `coda_vera.py --testo` sul libro intero (pagine 119–234, capitoli 5–8, 28 sezioni, testo da Drive), 20 unità da 10 (il piano accetta al massimo 200 domande: `07-codaquiz.ts:117`), fornitori gratuiti, 0 €.
- **Fermo per quota:** 70 pronte in 7 unità complete, poi tutti i fornitori in pausa per 341 min (`oltreTetto: "quota"`, 18,6 min di corsa). Le quote non erano fresche: oggi sono girati i passi 2–2d. Hanno risposto solo gemini, groq e cohere; xkiro e requesty nessuna chiamata riuscita.
- **Giudici:** Opus cieco su tutte le 80 domande (70 pronte + 10 sospese), protocollo del passo 3 (`test/corpus/giudici_g57/`, `calcola.py`), senza seconda lettura Sonnet. Circa 250k token.

| Criterio | Soglia | chimica-it, giro 57 | Esito |
|---|---|---|---|
| 1 Precisione delle pronte | ≥ 80%, limite inferiore ≥ 70% | 64% [53–74] su 70 | ❌ |
| 2 Bloccanti fra le pronte | ≤ 5% | 6 = 8,6% | ❌ |
| 3 Scarto | ≤ 25% | 31% | ❌ |
| 4 Sospese giudicate buone | ≤ 1 su 3 | 1 su 10 | ✅ |
| 5 Applicazione | ≥ 15% | 19% | ✅ |
| 6 200 pronte, 0 € | sì | 70, poi quota esaurita | ❌ (quote non fresche) |
| 8 Tempo per 200 | ≤ 30 min | censurato: 70 in 18,6 min; prima sessione da 12 pronta in 55 s | da rifare a quote fresche |

- **Difetti delle pronte (Opus):** distrattori 13%, citazione 10%, univoca 9%, italiano 7%, corretta 6%, autonoma 4%.
- **Dalle note dei giudici, sulle 80:** risposta indicata falsa 8 (4 calcoli sbagliati senza l'opzione esatta fra le scelte, 3 domande «quale è falsa» con la chiave invertita, 1 «errore comune» inventato); distrattori assurdi 7, tutti lievi; domande che dipendono da figura, tabella o «sistema in esame» 4; fatto assente dalle pagine 4.
- **Lettura:** le sospese sono giuste (9 su 10 cattive) e le domande di applicazione sono salite al 19% (8% al passo 3), ma la precisione è scesa da 78% [62–88] su 36 a 64% su 70, con il libro intero al posto di 3 sezioni. I calcoli e la forma negativa sono i primi bloccanti da attaccare; i distrattori assurdi sono lievi (riparabili).

### Prevalenza 0 token (12–13/12 notte, scelta dell'utente): passi 1 e 2

Regola fissata prima di misurare (confermata dall'utente): L diventa il motore principale solo se la precisione al giudice cieco è ≥ BCF − 5 punti **e** i token per domanda pronta scendono di almeno il 30%.

**Passo 1, quanto dà il cantiere a 0 token** (`banco_cantiere.mjs` e conteggio per unità, filtro vero, lingua esclusa sui libri EN perché la traduce L7):

| Libro | Unità | Pagine per unità | Buone per unità (mediana; min–max) | Unità con 0 | Coperte (al massimo 10 per unità) |
|---|---|---|---|---|---|
| chimica-it (giro g57, 20 unità) | 20 | 4,1 | 3 (0–33) | 6 | 67 su 200 = 34% |
| biologia-it, chimica-it, fisica-it (banco) | 3 ciascuno | 3,0–4,0 | 2–4 | 0–1 | — |
| fisica, economia, farmacologia EN (banco) | 3 ciascuno | 4,7–12,0 | 1–9 | 0–1 | — |

Prima del giudice il cantiere copre circa un terzo delle domande di un piano; con la precisione stimata del 60% sono circa il 20% di domande buone a 0 token. Il resto lo scrive l'AI: la prevalenza 0 token, per ora, non c'è.

**Passo 2, ambiguità di classe ai revisori** (commit 7580969). Il cantiere conosce le frasi che definiscono le altre opzioni (`ItemCantiere._riv`, al massimo 4): entrano nella finestra B del revisore cieco e di quello delle correzioni, da sole (± 0), e quelle fuori dalle fonti in coda con la loro pagina. Il prompt del cieco chiede di segnalare come ambigua anche la multipla in cui le fonti descrivono un'altra opzione con le proprietà chieste. Lo studente non le vede (`converti` copia solo i campi della domanda). Universale: frasi e pagine, nessun elenco di parole.

| Misura a 0 token (rigiudizio, chiave = frase) | Esito |
|---|---|
| Bocciate per ambiguità di classe che ora portano la frase rivale | **9 su 9** (farmacologia) |
| Bocciate «non univoche» fuori portata (sinonimi assenti dall'unità: «densità», «lumens»; opzioni nulle) | 3 (chimica-it 2, fisica 1) |
| Buone che portano frasi rivali (rischio di falsi «ambigua»: sospese buone) | 21 su 35 |
| Costo | 33–127 token in più per domanda del cantiere (il massimo in farmacologia); `quiz-cantiere.js` 8.479/9.216, `quiz-cervello.js` 26.031/26.624 B gzip |

Che i revisori AI usino davvero la frase (e che non sospendano le buone) si vede solo con l'AI: lo misura il passo 3 (giro vero L contro BCF sulle stesse unità, giudici ciechi). Se il cieco sceglie il distrattore rivale, il secondo revisore arbitra; un distrattore «anch'esso corretto» trovato così oggi sospende e non si ripara (vale per tutte le domande: 17 bocciate e 1 buona fra le 18 sospese «alla cieca» del passo 3 e del giro g57). Ripararlo è il candidato successivo, da decidere sui numeri del passo 3.

### Giro di fisica EN, primo tentativo (13/12 notte, assetto overnight): fermato dalle quote, nessun dato
- **Cosa è successo.** Partito alle 01:12 UTC (seme 26, 20 unità × 10, groq + gemini + cohere + requesty). In 20 minuti ≈ 50 pronte (5 unità), poi 1 h 40 min senza pronte nuove: «Limite gratuito raggiunto su tutti i modelli» (429 veri) e «Nessun modello ha risposto». Chiuso dal limite dei processi in background (2 h) prima del salvataggio, che avviene solo a fine giro: **dati persi**.
- **Perché.** Le quote non erano fresche: Gemini «flash» azzera alle 08:00 UTC (mezzanotte del Pacifico), non a mezzanotte italiana; gpt-oss-120b di Groq ha 200.000 token al giorno; il giro di chimica-it (12/12 sera) ne aveva già usato la maggior parte. Prova diretta alle 03:20 UTC: gemini-3.5-flash e 3.6-flash 429, 3.5-flash-lite 200, Groq 200, Cohere 200.
- **Requesty da sola** (fisica EN, 2 unità × 5, 12 min): 0/10 pronte. Senza streaming 7 generazioni su 8 annullate al primo byte (45 s): gemma manda tutto a generazione finita (74 s per 10 domande, prova curl). **Con lo streaming** (e9ac4ff) il primo byte arriva a 1,1 s e gemma genera 2 volte su 5, ma restano i 429 di Requesty e nemotron come revisore dà JSON malformato: 0/10 pronte anche dopo. Il contributo di Requesty alla capacità gratuita è marginale.
- **Banco.** `coda_vera.py --stallo-min` (22b92a0): senza pronte nuove per 30 minuti il giro si chiude e salva; il tetto va tenuto sotto il limite dei processi in background (105 min con 2 h).
- **Lettura per il criterio 6** (200 pronte per libro a 0 €): con le chiavi di oggi la capacità gratuita di un giorno basta per un libro solo, non per due di fila. Il secondo libro va misurato a quote azzerate (rilancio programmato alle 08:06 UTC).

### Giro di fisica EN, secondo tentativo, e tabella del cancello su due libri (13/12 mattina)
- **Giro** (08:06 UTC, quote di Gemini appena azzerate, senza Requesty ritirato in 776d7a1; groq + gemini + cohere): **146/200 pronte in 44,5 min**, 14 unità complete su 20, poi fermo per quota. **Groq: 0 chiamate riuscite** (tetto di 200.000 token al giorno di gpt-oss-120b ancora esaurito dai giri del giorno prima). Chiamate: gemini 91 (7 modelli), cohere 26, errori 10. 2.435 token per pronta, scarto 17,5%, 33 riparate a 0 token, prima sessione (12 pronte) a 232 s.
- **Giudici ciechi Opus** (protocollo del passo 3, `test/corpus/giudici_g57/`, 4 lotti, 83 domande: 8 sospese + 75 pronte a caso; ≈400k token, 0 €).

| Criterio (soglia) | chimica-it | fisica EN | Totale | Esito |
|---|---|---|---|---|
| 1 Precisione (≥ 80%, IC95% inf. ≥ 70%) | 64% [53–74] | 73% [62–82] | **69% [61–76]** | ❌ |
| 2 Bloccanti (≤ 5%) | 8,6% | 4,0% | **6,2%** | ❌ (fisica ✅) |
| 3 Scarto per libro (≤ 25%) | 31% | 18% | — | ❌ (fisica ✅) |
| 4 Sospese buone (≤ 1 su 3) | 1 su 10 | 3 su 8 | **4 su 18** | ✅ |
| 5 Applicazione (≥ 15%) | 19% | 11% | **14%** | ❌ (chimica ✅) |
| 6 200 pronte a 0 € in un giro | 70 | 146 | — | ❌ (quota) |
| 7 Suite, CI, Chromium | — | — | ✅ (75f30ab) | ✅ |
| 8 Tempo per 200 (≤ 30 min) | censurato | proiezione 61 min | — | ❌ |

- **Lettura.** 2 criteri su 8 verdi in totale (4 e 7). Fisica da sola ne passa 4 su 8 (2, 3, 4, 7): la differenza fra i libri pesa quanto quella fra le varianti. Gli IC95% dei due libri si sovrappongono (53–74 contro 62–82): la differenza di precisione non è dimostrata.
- **Dove sbaglia.** Criteri falliti sulle pronte giudicate (145): distrattori 16%, univoca 6%, citazione 6%, italiano 6%, corretta 3%, autonoma 3%. In fisica il difetto dominante sono i **distrattori doppioni o assurdi** (8 domande nel solo lotto 2: «raddoppia se la frequenza raddoppia» = «direttamente proporzionale», «N/m²» = «Pa»), quasi tutti lievi, cioè riparabili a 0 token secondo la regola dello scarto minimo.
- **Capacità (criteri 6 e 8).** Con Gemini fresco e Groq esaurito un giorno dà ≈150 pronte; due libri di fila non stanno in un giorno.

### Riparazione a 0 token dei distrattori assurdi e doppioni (13/12, voce 57-quinquies proposta 1)
- **Perché:** nel giro g57 il difetto più frequente delle pronte bocciate da Opus sono i distrattori (16% delle pronte). Ho letto le 75 pronte del g57 e del passo 3 con `distrattori = 0`. Le classi sono tre:
  - estremi nulli o infiniti detti a parole («si azzera», «pari a zero», «annulla completamente», «istantaneamente»);
  - doppioni (stesse frasi in altro ordine, stessa relazione scritta in due modi);
  - assurdità di contenuto («effetto fotoelettrico galattico»), che a 0 token non si riconoscono.
- **Cosa fa:** `FiltroQuiz.daTogliere` (`src/su-richiesta/07-filtroquiz.ts`) e, nel cervello, la riga prima delle misure di `gruppo()`. Nelle domande **pronte** a 5 opzioni toglie al massimo un distrattore:
  - un **estremo nullo o infinito detto a parole**, se la domanda e la corretta non ne parlano, la domanda non è negativa e i distrattori nulli sono al massimo 2 (con 3 o più è il tema della domanda);
  - un **doppione**: le stesse frasi coordinate in altro ordine («A cambia, ma B resta» / «B resta, ma A cambia»), anche rispetto alla corretta. Le coppie scambiate («alte T e basse P» / «basse T e alte P») non sono doppioni.
  - **Mai** se dopo la rimozione la corretta diventerebbe la più lunga, perché sarebbe un indizio.
  - Restano 4 opzioni: il quiz, l'editor (U-075) e il «Suggerimento» accettano da 2 a 5 opzioni. I «perché» restano allineati. Le misure dell'esito contano le `ridotte`, e `coda_vera.py` le riporta.
- **⭐ Universalità:** solo regole di lingua (avverbi ed espressioni di annullamento, IT e EN) e di forma (frasi coordinate), nessun lessico di materia. Termini come «velocità istantanea», «zero assoluto», «si annullano a vicenda» e «tende all'infinito» non sono toccati.
- **Banco** (`test/corpus/banco_distrattori.mjs`, 0 token): pronte giudicate da Opus del g57 e del passo 3; chimica, fisica e farmacologia; libri IT e EN.

  | Classe (Opus) | Pronte | Toccate |
  |---|---|---|
  | distrattori bocciati, BCF/A | 44 | 14 |
  | distrattori bocciati, L | 31 | 3 |
  | buone, BCF/A | 207 | 6 |
  | buone, L | 51 | 3 |
  | bocciate per altro | 67 | 2 |

  Nelle 9 buone toccate il distrattore tolto è anch'esso assurdo, e il giudice lo aveva tollerato: restano buone con 4 opzioni. Le 2 «per altro» erano già difettose: in una il tolto era «angolo di incidenza pari a zero», un caso sensato. È il rischio della regola, e costa solo un'opzione in meno.
- **Stima sul cancello** (verdetti g57, chiave = frase): diventano buone solo le pronte in cui il giudice citava **soltanto** il distrattore tolto, cioè 3 su 145.
  - Precisione da 69% [61–76] a **71% [63–78]** (chimica da 64% a 66%, fisica da 73% a 76%).
  - Distrattori falliti da 16% a 14%.
  - Bloccanti 6,2% e scarto invariati: non si scarta nulla.
  - Le altre 14 toccate migliorano, ma hanno anche un altro difetto.
  - Nessun criterio del cancello cambia colore: resta **2 su 8**.
- **Perché togliere invece di sostituire:** è la riparazione locale della ⭐ regola dello scarto minimo. Sostituire costa token nel revisore, e lo fa già `distrattori_deboli`, che queste non le aveva prese.
  - La meta-analisi di Rodriguez (2005, *Educational Measurement: Issues and Practice* 24(2)) trova 3 opzioni buone quanto 4–5: il quarto e il quinto distrattore sono spesso «non funzionali».
  - Il prezzo: la probabilità di indovinare passa dal 20% al 25%.
- **Test:**
  - `test/distrattori.mjs`: 19 casi su 4 materie, IT e EN, rosso senza la funzione.
  - `test/distrattori_pronte.py`: Crea quiz con il cervello finto (opzione `assurdo`) in economia IT e fisica EN. Le pronte hanno 4 opzioni senza «si azzera», i «perché» sono allineati, il quiz mostra A–D a 360 px; nel controllo restano 5. Sulla build di prima fallisce in 10 punti.
- **Peso:** `quiz-cervello.js` da 26.031 a 26.593 B gzip, su un tetto di 26.624.
- **Cosa resta** (assurdità di contenuto, 58 delle 75): non si riconosce con regole di forma senza lessico di materia. Strade possibili:
  - un criterio più netto nel prompt del revisore delle correzioni (`distrattori_deboli`), qualche token nella stessa chiamata;
  - un controllo «parole del distrattore assenti dalle fonti» non vale per i libri inglesi, perché le domande sono in italiano: per la ⭐ universalità non entra.

### La fonte come dizionario del motore (13/12, idea dell'utente): misura a 0 token, non entra come regola
- **Idea:** usare la fonte caricata come dizionario, così le parole proprie del libro valgono come vere invece di essere sospettate.
- **Universalità:** il dizionario si costruisce mentre l'app gira, da qualunque fonte carichi l'utente, quindi è universale per costruzione. La regola ⭐ vieta solo gli elenchi scritti a mano nel codice e presi da una fonte o da una materia.
- **Esiste già dove serve:** `lingue(fonte)` (`07-filtroquiz.ts`, 09/12) raccoglie le parole delle parti italiane della fonte e non le segnala come inglesi: è il caso dei prestiti di disciplina, come «craving» e «coping». `nonTradotte` usa la fonte per riconoscere i nomi propri. `impara(p, materia)` tiene la memoria degli errori per materia.
- **Quanto scarta oggi il motore per parole vere** (g57): filtro «inglese» 2 casi, revisore «italiano» 3, su 279 candidate (1,8%). È il tetto del guadagno possibile sullo scarto.
- **L'altra direzione, «parole assenti dalla fonte = distrattore sospetto»** (`test/corpus/banco_dizionario.py`; g57 + passo 3, giudice Opus):

  | Libri | Distrattori assurdi con metà o più delle parole assenti | Distrattori di domande buone, stessa condizione |
  |---|---|---|
  | italiani | 15 su 30 (50%) | 72 su 306 (24%) |
  | inglesi | 59 su 62 (95%) | 463 su 542 (85%): le domande sono in italiano, la fonte no |

  - **Rapporto di verosimiglianza positivo** (italiano): 0,50 / 0,24 = **2,1**, un test debole. Con il 9% di distrattori assurdi, uno segnalato è assurdo solo nel 17% dei casi: per ogni assurdo preso si toccherebbero circa 5 distrattori buoni.
  - **Esito:** non entra come regola.
- **Il punto di metodo:** essere presente nella fonte è un fatto di lessico, non la verità di una frase. «lussac», «nome» e «continua» (distrattori del cantiere) erano parole della fonte e i giudici li hanno bocciati; «la pressione si azzera» usa parole del capitolo e resta assurda. Le assurdità di contenuto restano al revisore AI, che legge le fonti.

## 5. Ordine di lavoro e stime (ritmo del progetto)
| # | Blocco | Ore stimate | Test |
|---|---|---|---|
| 1 | B (finestra) + C (regole corte), con il tetto a 25 KB — **fatto 11/12 notte** (quiz-cervello.js 24.978 B) | 4–5 | `test/finestra.mjs` (41), `test/finestra_revisori.py` (E2E), `test/corpus/banco_prompt.mjs` |
| 2 | F lato motore: scrittura e revisione senza `ew` per la variante — **fatto 11/12 notte** (`FiltroQuiz.senzaPerche`: `imc-quiz-perche` = 'richiesta' o variante 'L'; quiz-cervello.js 25.216 B) | 2 | `test/finestra.mjs` (60), `test/finestra_revisori.py` caso H, `banco_prompt.mjs` sezione F |
| 3 | F lato quiz: «Perché è sbagliata?» alla risposta sbagliata — **fatto 11/12 notte**. «🎯 Perché ho sbagliato» (`07-quizapp.ts:420` → `Neuro.imbuto`) ora: la micro-chiamata riceve la frase citata (`promptMicro` `cit`: «secondo la fonte» + `Fonte:` ≤ 20 parole, la domanda cede 18 parole e resta ≤ 120); senza AI o senza rete mostra la frase citata («Dalla fonte, senza AI») al posto dell'errore; fumetto `perche` in `ELENCO` alla prima risposta (scorre il tasto al centro; `dialog.visore` `overflow: clip` perché lo scorrimento non sposti il quiz). Pesi: app.js 307.140/307.200, quiz-sessione.js 12.178/12.288, aiuti.js 5.119/5.120 B | 1–2 (era 4–6) | `test/perche_quiz.py` (17 controlli, IT+EN, 360 px), suite Node «prompt micro con la frase citata» |
| 4 | L1–L5 cantiere (chunk nuovo) + banco a 0 token sui 6 libri — **fatto 12/12** (`quiz-cantiere.js`; banco: chimica-it ~425 e fisica-it ~333 su 300 p. in proiezione, biologia-it ~164; EN 0 pronte senza la traduzione di L7). Allineamento: i completamenti senza AI di Crea quiz (`Neuro.cloze`) e le flashcard locali degli appunti (`Locale.carteDaTesto`) passano dal cantiere, app.js −744 B | 8–12 | `test/cantiere.mjs` (17), `test/corpus/banco_cantiere.mjs` |
| 5 | L6–L7 + ripiego per unità + variante 'L' — **fatto 12/12**: `scrivi()` di `07-cervelloquiz.ts` con `imc-quiz-variante` = 'L' prende dal cantiere le domande del lotto, poi filtro, cieco (L6) e correzioni (L7) di sempre con B e F; le domande di una fonte inglese arrivano a L7 con «correggi: parole inglesi» e tornano tradotte nella stessa chiamata; l'AI scrive solo le mancanti (ripiego). Le domande già provate non tornano ai revisori (memoria nel `Cervello` per i 3 giri di Crea quiz). Il cantiere fa multiple solo se ha 4 distrattori; dal 12/12 (utente) nella coda, che chiede sole multiple, i suoi completamenti (T3) entrano fino al 30% della quota, dopo le multiple (`quotaT3` in `daPagine`); Crea quiz con «solo multiple» non li prende | 4–6 | `test/variante_l.py` (E2E, 10 controlli), `test/cantiere.mjs` (scrivi) |
| 6 | Collaudo: passo 1 (0 token), passo 2 (giro vero), passo 3 (giudici) | 1–2 giorni di quota | — |

Totale lavoro: **22–31 ore** prima del giro vero.

## 6. Costi
- **Giro vero:** solo fornitori gratuiti già configurati, nessuna spesa in denaro. Stima ~700–900k token gratuiti in tutto, su 1–2 giorni.
- **Giudici Opus:**
  - ~290 domande × ~900 token letti (domanda + finestra citata) + brief;
  - ≈ 300–350k token d'ingresso e ~50k d'uscita, in subagenti di questa sessione.
  - La cifra in dollari si conferma con i prezzi correnti prima del lancio (passo 3).

## 7. Rischi
- **Domande solo di richiamo:** T1–T4 non coprono applicazione e ragionamento. Il braccio L si giudica anche sul «livello» (Bloom); il ripiego AI resta per le domande di applicazione.
- **Volume in italiano:** sulla Fasano le frasi candidate sono 2–7 per unità. Con il ripiego per unità L non scende sotto BCF, ma il risparmio si riduce.
- **F senza rete:** offline non nasce un «perché» nuovo, si mostra la frase citata.
- **Peso:** chunk nuovo da 6 KB, nessun byte su `app.js` (margine 152 B).
