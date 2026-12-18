# Scouting — indice profondo del libro e programma verificato sulle pagine (18/12/2026)

## Domanda
L'utente incolla un programma d'esame (testo libero, sezioni numerate con elenchi di termini specifici) e sceglie un libro (qualsiasi materia, italiano o inglese). Il generatore deve produrre un programma di studio fedele e completo:
- ogni voce del foglio legata alle pagine esatte del libro, con una prova (citazione della pagina);
- le voci assenti dal libro dichiarate, non inventate;
- l'ordine del foglio rispettato;
- il tempo proporzionato a ciò che c'è da studiare.

Richiesta dell'utente (18/12): «ricopiare l'indice per filo e per segno», usare Claude (motore AI dell'artefatto) per andare nelle pagine e verificare «veridicità e attualità».

**Criterio di fatto (banco, misurabile):**
- foglio di Biologia + Fasano: 0 sezioni ❌ su 18;
- falsi positivi (unità tenute che il foglio non chiede) ≤ 2, oggi sono 11;
- voci del foglio abbinate a pagine con citazione verificata ≥ 90%, oggi 155/300 abbinate ai soli titoli e nessuna verificata;
- ordine delle sezioni del foglio rispettato: Spearman ρ ≥ 0,9 tra ordine del foglio e prima data in calendario;
- stesso banco su un secondo libro inglese di un'altra materia (regola dell'universalità), con soglie uguali.

## Premessa da correggere
L'ipotesi dell'utente («il centro è come l'app mappa l'indice») spiega **una parte** del problema, non tutto. Dati del piano `pk-ai-mxrnf4d0`, rieseguiti con la funzione vera (`ProgrammaPiano.abbinaProgramma`: stesse 133 unità tenute e 34 escluse del piano):

| Causa | Si risolve con un indice più fine? |
|---|---|
| 1. 145/300 frammenti del foglio non abbinati (COPI, TFIID, CAP-cAMP stanno nelle pagine, non nei titoli) | **Sì**, ma solo se l'indice nuovo viene dal **corpo delle pagine**: l'indice stampato copiato alla lettera dà le stesse 167 voci |
| 2. 11 falsi positivi lessicali («Alberi genealogici» → «Albero della vita») | **No**: con più titoli ci sono più coincidenze di parole; peggiorerebbe |
| 3. Titolo rovinato «VIII INDICE GENERALE Lisosomi» (intestazione della pagina dell'indice incollata) | Sì: pulizia delle intestazioni correnti |
| 4. Ordine del foglio ignorato: lo scheduler ordina per prerequisiti e densità (`07-pianificatore.ts:415-424`) | **No** |
| 5. Tempo: 1 pagina = 80 min, 17 pagine = 97 min; 10 unità del foglio fuori calendario mentre l'ultima settimana ha 1.405 min in 7 giorni | **No** |

Altre due correzioni:
- **L'operone lac non era perso.** L'AI lo ha messo tra i concetti di 5.3.2 «Procarioti» e l'unità è in calendario il 02/01. Mancava solo nel rapporto («non trovati»). Le perdite vere sono 6.3.1 e 6.4.1 (fuori calendario per capienza) e lisosomi, gametogenesi, trinucleotidi e citochinesi (esclusi dall'abbinamento per parole).
- **«Attualità» è un altro compito.** Una citazione verificata prova che un argomento **c'è** nel libro, non che sia **vero oggi**. Giudicare l'aggiornamento scientifico di un libro richiede fonti esterne. Claude ha una data limite di conoscenza e può sbagliare. Va trattato come segnalazione separata, con fonte, mai come correzione automatica.

## Già nel progetto
- **Indice stampato → argomenti** (`src/su-richiesta/07-indicelibro.ts:1-5`): legge le righe «2.2 Titolo … 35» delle pagine dell'indice e salva **solo le foglie** (una voce con sottovoci non è un argomento). Fasano: 167 voci, 3 livelli, intervallo medio 3,3 pagine, ma 6.3.1 = 18 pagine e 11.1.3 = 33 pagine in una voce sola.
- **Unità del piano** (`src/su-richiesta/07-mappapiano.ts:3`, `:206-210`): «l'indice è la mappa». L'AI **non legge le pagine**: dai soli titoli stima densità e fino a 3 concetti chiave.
- **Abbinamento del programma** (`src/su-richiesta/07-programmapiano.ts:53-85`): frammenti del foglio (spezzati su virgole, punti e virgola, due punti) contro radici di parola di titolo, capitolo e concetti. Unità tenuta con ≥ metà o ≥ 2 radici distintive in comune.
- **Rapporto**: `nonTrovati` troncato a 50 (`src/07-pianificatore.ts:928`). Fasano: 145 reali, 50 mostrati.
- **Testo delle pagine:** `TestoPdf` (`src/07-testopdf.ts`) è l'unico punto che apre un PDF. Ha `tutte()` con cache e `getTextContent` con `transform`, da cui si ricava la dimensione del carattere: titoli rilevabili a 0 token.
- **OCR:** Tesseract 5.1.1 locale (`public/lib/`, chunk `ocr-pdf.js`).
- **Claude nell'artefatto:** capacità `sample` con immagini (`07-artefatto.ts:130-150`), con limiti d'uso del piano dell'utente.
- **Pagine come immagini:** `pagina-libro.js` (lezione, foto nei quiz).
- **Fasano bio.pdf: 225 MB per 557 pagine (≈ 400 KB a pagina).** Il connettore Drive restituisce testo vuoto e non scarica oltre 10 MB.
  - Probabile scansione senza livello di testo [?, da misurare sul dispositivo].
  - Se lo è, servono OCR (Tesseract) o la vista di Claude sulle immagini: il motore deve gestire **entrambi** i tipi di PDF.
- **Difetto collaterale:** il piano pesa 264 KB, oltre il tetto di 250 KB per pacco della copia di Claude (`07-artefatto.ts:229`), quindi non arriva nella copia cloud dell'artefatto.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Google NotebookLM | Risposte solo dalle fonti caricate, con citazione dei passaggi | Grounding; fino a 500.000 parole o 200 MB per fonte | Il PDF diventa testo e il layout si perde; citazione di pagina non confermata [?]; il grounding non elimina le allucinazioni [D] | support.google.com/notebooklm/answer/16269187 (2025–26) [C]; zenodo.org/records/18043672 (2025) [D] |
| Adobe Acrobat AI Assistant | Outline generato; citazioni cliccabili con sezione e pagina | Unico con citazione di pagina dichiarata | Non mappa un programma; nessuna valutazione indipendente; a pagamento | helpx.adobe.com/acrobat/using/view-citations.html (2024–25) [C] |
| StudyFetch | Materiali → set di studio e «AI Study Calendar» | Il più vicino a «materiali → piano» | Quiz banali; nessuna verifica con pagine; set persi (recensioni) | tldv.io, dupple.com (2026) [D] |
| Knowt / Quizlet | Note, flashcard e riassunti AI | Gratis o economici | Nessuna mappatura programma → libro | fritz.ai (2025) [D] |

**Schema comune:** nessuna app trovata fa la combinazione «programma con termini → pagine esatte → citazione verificata → voci assenti dichiarate → ordine → calendario» [D, sintesi]. Acrobat e NotebookLM citano; StudyFetch pianifica.

## Conoscenze tecniche (estrazione della struttura e abbinamento)
- **Fonti della struttura, in ordine di affidabilità:**
  - segnalibri del PDF (`getOutline` di pdf.js), se l'editore li ha messi [?, conoscenza di Claude];
  - indice stampato;
  - titoli del corpo riconosciuti da dimensione del carattere o grassetto, oppure dall'altezza dei riquadri dell'OCR.
- **Benchmark:** su 49 libri e 9.812 titoli, gli strumenti generici appiattiscono le gerarchie profonde; un metodo combinato arriva a precisione mediana > 0,9 (arxiv.org/html/2509.00909, 2025, preprint) [B/D]. GROBID F1 ≈ 0,74 sulle sezioni, su articoli e non su libri (arXiv 2303.09957, 2023) [B].
- **Ricerca nel testo:** BM25 è una base robusta fuori dominio. Gli embedding densi possono fare peggio; l'ibrido migliora quasi sempre (BEIR, arXiv 2104.08663, 2021 [A/B]; arXiv 2306.07471, 2023 [B]). Per termini tecnici letterali (TFIID, COPII, SNARE) la ricerca per parole sul **testo delle pagine** è il caso favorevole.
- **Recupero + modello:** Anthropic dichiara il 49% di fallimenti in meno nei top-20 con BM25 + embedding contestuali (anthropic.com/engineering/contextual-retrieval, 2024) [C, dato del produttore].
- **Citazioni dei modelli:** un modello senza recupero trova la fonte giusta nel 4–18% dei casi; con validazione tramite recupero arriva al 68%, contro il 69,2% di un umano (CiteGuard, arXiv 2510.17853, 2025) [B, compito diverso dal nostro]. Nessun dato trovato sul tasso di «pagina citata sbagliata» [?].
- **Controllo deterministico:** la citazione verbatim deve comparire nel testo della pagina dichiarata. Costa 0 token e trasforma un giudizio del modello in un fatto controllabile [D, pratica raccomandata].

## Cosa dice la ricerca (apprendimento)
- **Pratica distribuita:** Cepeda 2006, 839 confronti in 317 esperimenti [A]; Donoghue & Hattie 2021, d = 0,85 [A]. L'intervallo ottimale dipende dal ritardo del test. 12 h al giorno per 17 giorni contrastano con la distribuzione; mancano dati specifici sulle 12 h [?].
- **Alternanza (interleaving):** g = 0,42 in generale; con testi espositivi l'effetto **non è significativo** (Brunmair & Richter 2019, 59 studi) [A]. Non va imposta per mescolare capitoli di un libro di biologia.
- **Ordine del programma:** nessuna prova trovata che il riordino per «densità» batta l'ordine del docente [?]. L'ordine del docente incorpora prerequisiti e allineamento con l'esame (constructive alignment di Biggs [?, non riletto]). Prudenza: **ordine del foglio come predefinito**.
- **Tempo per pagina:** nessun dato verificato sull'allocazione per lunghezza o per difficoltà [?]. Ragionamento: a parità di densità, 17 pagine non possono valere quanto 1 pagina. La regola più difendibile è pagine × densità, poi corretta da padronanza ed errori.

**Lezioncina di metodo.** Verificare una citazione dimostra la *presenza* di un argomento, non la sua *validità*: sono due misure diverse, come sensibilità e specificità di un test. Un buon sistema le tiene separate: prima «c'è nel libro? a che pagina?» (verificabile al 100% per stringa), poi, a parte, «è ancora vero?» (richiede fonti esterne e resta probabilistico).

## Valutazione
| Opzione | Efficacia [livello] | Costo stimato | Token per piano | Rischi |
|---|---|---|---|---|
| A. Indice stampato copiato «alla lettera» (proposta dell'utente) | Bassa: le 167 voci ci sono già; i sottotitoli non stanno nell'indice stampato [inferenza da Fasano: 3 livelli] | 2 h | 0 | Non risolve 4 cause su 5 |
| B. Claude legge tutto il libro e scrive il programma | Alta in teoria; citazioni non verificate = allucinazioni possibili [B] | 6 h | ~450–900k (557 pagine, testo o immagini) | Quota del piano Claude esaurita; lento; non vale nella PWA senza chiave |
| C. **Indice profondo a 0 token + abbinamento sul testo delle pagine + Claude solo per verificare con citazione controllata** | Alta: ricerca per parole forte sui termini tecnici [A/B]; verifica per stringa deterministica | **~22–24 h ±30%** (piano sotto) | ~55k (solo voci dubbie) – 170k (tutte) | Libri scansionati: OCR locale lento la prima volta [?]; tetti dei chunk da approvare |
| D. Solo correzioni locali (ordine, rapporto completo, intestazioni, tempo per pagina) | Media: chiude le cause 3–5, non la 1 | ~7 h | 0 | Restano i falsi negativi sui termini nelle pagine |

## Proposta di fusione: opzione C
- **Da Acrobat / NotebookLM:** ogni voce del programma porta la sua citazione di pagina, cliccabile verso il lettore.
- **Dai benchmark di struttura:** catena segnalibri → indice stampato → titoli del corpo; ogni titolo convalidato sul testo della pagina.
- **Da BEIR / retrieval:** prima la ricerca per parole sul testo delle pagine (0 token); il modello solo sui candidati.
- **Dalla ricerca sull'apprendimento:** ordine del foglio; niente alternanza forzata tra capitoli; tempo ∝ pagine × densità; il tetto delle ore al giorno resta un avviso esplicito.
- **Nostro:**
  - **unità = sezione dell'indice stampato** (non si frammenta il piano), con dentro i **sottotitoli del corpo** e le **pagine richieste dal foglio**;
  - unità tenuta solo se una voce del foglio ha una pagina dentro di essa: basta abbinamenti «per titolo»;
  - tabella di copertura sezione per sezione **prima** di creare il piano;
  - niente voce del foglio fuori calendario finché un giorno ha margine;
  - «attualità» come segnalazione separata e facoltativa.
- **Scartati:**
  - A, perché non cambia il risultato;
  - B, per costo, rischio di allucinazioni senza controllo e PWA senza chiave;
  - embedding locali, per peso (modelli da decine di MB) e guadagno incerto su termini tecnici [B].

## Piano e tattiche
0. **Banco e misura (3 h).**
   - Fixture: foglio di Biologia + 167 voci del Fasano + testo di pagine campione; secondo banco **inglese**, di un'altra materia, con un libro a licenza libera (per esempio un manuale OpenStax CC-BY) e un programma.
   - Test rosso con le soglie del criterio.
   - Sul dispositivo: misura del livello di testo del Fasano (caratteri per pagina di `TestoPdf`; sotto 200 → scansione).
1. **Indice profondo, 0 token (5–6 h).**
   - Segnalibri (`getOutline`).
   - Pulizia delle intestazioni correnti nell'indice stampato («VIII INDICE GENERALE …», regola sulla struttura di qualsiasi libro).
   - Titoli del corpo per dimensione del carattere (testo) o altezza dei riquadri OCR (scansioni), agganciati alla sezione stampata.
   - Cache per libro.
   - Test: libro di testo IT + libro EN + una scansione.
2. **Abbinamento sulle pagine, 0 token (4 h).**
   - Il foglio si legge per struttura: sezione numerata → voci; righe di istruzione come «nell'ordine in cui vanno studiati» riconosciute.
   - Ricerca per parole (BM25) di ogni voce su testo delle pagine + sottotitoli.
   - Unità tenute solo con pagina-prova.
   - Tutte le voci non trovate nel rapporto.
3. **Verifica con Claude e citazione controllata (4–5 h).**
   - Per sezione del foglio: voci + pagine candidate.
   - Claude risponde con pagina e citazione verbatim per voce, oppure «assente».
   - Il motore controlla la citazione per stringa.
   - Sinonimi (citodieresi/citochinesi) risolti qui.
   - Senza Claude (PWA senza chiave) resta il risultato della fase 2, marcato «non verificato».
4. **Programma e calendario (3 h).**
   - Ordine del foglio; prerequisiti solo dentro la sezione.
   - Tempo ∝ pagine richieste × densità.
   - Le voci del foglio prima di tutto: nessuna fuori calendario se c'è margine, anche nell'ultima settimana (ripassi dopo).
   - Il piano oltre i 250 KB diviso in pacchi.
5. **Rapporto e chiusura (3 h).**
   - Tabella ✅/🟡/❌ per sezione con le pagine nel wizard, prima di «Crea».
   - `ELENCO` + `NOVITA`; tabella di allineamento (Biblioteca, lezione, quiz dal piano, Copertura `07-copertura.ts`); foto a 360 px; CI.

**Totale:** ~22–24 h ±30%. **Token:** 0 per le fasi 1–2; fase 3 ≈ 55k token di ingresso per piano se vanno a Claude solo le voci dubbie (~35%), ≈ 145k + 22k di uscita se si verifica tutto. Stima: 18 sezioni × (8 pagine × ~900 token + 800 di istruzioni). Nell'artefatto 0 € (consuma la quota del piano Claude dell'utente).

## Decisioni per l'utente
1. **Granularità delle unità.**
   - (a) Unità = sezione stampata con i sottotitoli e le pagine richieste dentro. **Consigliata:** il piano resta leggibile (~130 unità).
   - (b) Unità = ogni sottotitolo (stima 500+ unità per il Fasano [?]).
2. **Verifica con Claude.**
   - (a) Solo le voci dubbie (~55k token). **Consigliata.**
   - (b) Tutte (~170k).
3. **Ordine.**
   - (a) Quello del foglio, con i prerequisiti solo dentro la sezione. **Consigliata.**
   - (b) Quello dell'app.
4. **Argomenti fuori programma.**
   - (a) Esclusi. **Consigliata.**
   - (b) Solo se avanza tempo.
5. **Attualità.**
   - (a) Fase separata e facoltativa, segnalazioni con fonte. **Consigliata.**
   - (b) Dentro la verifica (più token, più rischio di falsi allarmi).
6. **Libri scansionati.**
   - (a) OCR locale una volta per libro, con barra di progresso e cache. **Consigliata:** 0 token.
   - (b) Vista di Claude solo sulle pagine candidate.

## Decisioni dell'utente (18/12, «Confermo le consigliate»)
1. Unità = sezione stampata del libro, con dentro i sottotitoli e le pagine richieste dal foglio.
2. Claude verifica solo le voci dubbie (stima ~55k token per programma).
3. Ordine del foglio; i prerequisiti riordinano solo dentro la stessa sezione del foglio.
4. Argomenti fuori programma esclusi dal piano.
5. «Attualità» come fase separata e facoltativa, sempre con la fonte.
6. Libri scansionati: OCR sul dispositivo una volta per libro, con cache.
Ogni chunk nuovo o tetto alzato per la 157 va approvato a parte.

## Fase 0: banco e misura di partenza (18/12, fatta)
- **Banco:** `test/corpus/banco_programma.py` misura il generatore vero dell'app in Chromium (Biblioteca.estraiIndice → indice → `Pianificatore.creaPiano` con il programma, 0 token). I fogli d'esame e le risposte attese stanno in `test/corpus/programmi/`; i PDF non entrano nel repo (pubblico), restano solo le impronte.
  - **EN, Psicologia:** *Psychology 2e* (OpenStax, CC BY-NC-SA), 11 sezioni, 65 voci, 3 assenti dal libro.
  - **IT, Patologia generale:** *Lezioni di Patologia generale* III ed. (Unibo AMS Acta, CC BY-NC 3.0), capitoli 9–13 (immunologia). È un libro composto: prime pagine con l'indice di tutto il libro, più 5 capitoli con due pagine stampate per foglio, divise da `scarica._componi`. 7 sezioni, 26 voci, 3 assenti. Le legature fi/ff mancano nel testo («infammasoma»).
  - **Biologia + Fasano:** banco locale fuori dal repo (`IMC_PROGRAMMI_EXTRA`). Non si può misurare qui: il PDF di 225 MB non passa dal connettore Drive. Il livello di testo va misurato sul dispositivo.
- **CI:** nel job «Collaudo a corpus», non bloccante, con l'esito in `banco-programma.json`. Non entra in `tutti.sh` finché è rosso.
- **Misura di partenza (motore di oggi, rosso atteso):**

| Banco | M1 sezioni ❌ (≤0) | M2 falsi positivi (≤2) | M3 citazioni (≥90%) | M4 ρ ordine (≥0,9) | M5 assenti dichiarate (100%) | M6 fuori calendario (0) | Voci coperte |
|---|---|---|---|---|---|---|---|
| Psicologia EN | 7 su 11 | 42 | 0% | −0,13 | 33% | 0 | 27/62 |
| Patologia IT | 6 su 7 | 47 | 0% | n.d. | 100% | 0 | 2/23 |

- **Difetti nuovi trovati dal banco** (regole universali, da correggere nelle fasi 1–2):
  - **D1. Programma ignorato in silenzio.** Con un foglio fatto di termini, meno del 30% dei frammenti trova un titolo (Psicologia 22/94, Patologia 10/38). Allora `abbinaProgramma` non taglia nulla e il piano contiene tutto il libro (88/88 e 60/60 unità). È il caso peggiore: l'utente crede di avere il suo programma e ha il libro intero.
  - **D2. Indice con numerazione «9.1.» (punto finale) non letto.** Dell'indice delle prime pagine entrano solo i capitoli («9. Il complemento…261»); i paragrafi «9.1. Generalia…263» si perdono. Entrano invece le voci di terzo livello dall'indice interno del capitolo 9: 60 voci su circa 250.
  - **D3. Pagine stampate non agganciate al PDF** (`mappa` nulla, scarto 0) quando il libro non parte da pagina 1. Qui inizia a 261, ma succede con qualsiasi volume diviso in parti. Il numero di pagina c'è nell'intestazione corrente («Capitolo 9. Il complemento 261»).
- **Prossimo:** fase 1 (indice profondo: D2, D3, segnalibri, intestazioni correnti, titoli del corpo), poi fase 2 (abbinamento sulle pagine: D1).

## Fase 1: avanzamento (18/12)
- **D2 corretto** (`eb7bacc`): `Pianificatore.righeIndice` accorcia i puntini di guida prima del limite di 160 caratteri. Patologia: indice da 60 a 406 voci. Test IT+EN nella suite (190/190).
- **D3 corretto** (`eb7bacc`):
  - `MappaPagine.daStampati` accetta scarti negativi; a parità di voti vince il più piccolo in valore assoluto;
  - la misura legge le righe per altezza (`'righe'`);
  - la prima e l'ultima riga della pagina valgono fino a 120 caratteri, per le testatine con il titolo del libro.
  - Patologia: scarto −248, cioè p. 261 = pagina 13 del PDF. Test in `contratto.mjs` (71/71).
- **Banco dopo D2–D3:** Patologia M1 da 6 a 3 sezioni ❌, voci coperte da 2/23 a 11/23; Psicologia invariata.
- **D4 trovato:** il wizard passava a `creaPiano` l'indice con le **pagine stampate** (`testoIndiceLibro`) e non sa dove finisce il PDF. Così le voci di capitoli che il PDF non contiene (Patologia 17, 25, 35…) entrano nel piano: 41 falsi positivi su 62 unità.
- **D4 corretto:**
  - `Biblioteca.leggiFonte` → `sintetico`: con la mappa, una voce che cade fuori dal PDF non entra più;
  - `testoIndiceLibro`, ripiego del wizard quando il PDF non si legge: stessa regola.
  - Test `piano_indice_biblioteca` D, IT ed EN, sulle due strade: rossi prima, verdi dopo.
  - Banco Patologia: falsi positivi da 41 a 7, voci assenti dichiarate 100%.
- **Sottotitoli, finti grassetti, legature** (`f4eeae9`): in `TestoPdf`, l'unico lettore di PDF dell'app.
  - modo `'struttura'`: scarta il testo ristampato due volte (finto grassetto), riunisce i pezzi che si toccano (maiuscoletto «D» + «ESTINO»), segna `## ` i titoli per carattere ≥ 1,15× il corpo **oppure** per numero di paragrafo a più livelli («10.1.8. Destino»);
  - prova reale: Patologia pdf 35–42 trova 10.1, 10.1.1–10.1.9, 10.2 (prima solo 10.1 e 10.2); Psychology pdf 90–100 trova 3.2–3.4 e i sottotitoli non numerati, nessun titolo falso nuovo;
  - rumore che resta: i titoli dei riquadri ripetuti («LINK TO LEARNING»). Regola per la fase 2, sulla struttura e quindi valida per ogni libro: un titolo identico che torna in molte pagine è un riquadro, non una sezione;
  - `TestoPdf.chiave()`: chiave di confronto con legature ricondotte a una «f» su entrambi i lati («inflammasoma» = «infammasoma», «office» = «ofce»), parole spezzate a fine riga riunite, niente accenti. Limite noto: un composto a capo («self-\nreport») si riunisce, quindi il cercatore confronta anche senza spazi;
  - `'spazi'`, `'eol'` e `'righe'` invariati, così gli hash delle versioni non cambiano; test IT+EN nella suite (192/192).
- **Cache per libro:** c'è già. `TestoPdf.tutte(dati, chiave, modo)` salva per chiave e per modo, quindi `'struttura'` è coperto senza codice nuovo.
- **Segnalibri del PDF** (`9e4d8a4`, utente «approvo e procedi»): chunk `indice-segnalibri.js`, 749 B con tetto 2 KB; `biblioteca.js` arriva a 3.909/4.096 B.
  - Si carica solo quando le pagine d'indice non danno argomenti (`Biblioteca.salvaIndice`).
  - Stessa regola dell'indice stampato: si tengono le voci che non ne contengono altre, fino al 3° livello. Pagina stampata se c'è la mappa, altrimenti quella del PDF.
  - Apparato escluso con 3 regole sulla struttura: voce di primo livello senza figli; titolo ripetuto 3 o più volte (Summary, Key Terms); voce senza numero quando la maggioranza è numerata.
  - Prova: `test/indice_segnalibri.py` IT+EN, rosso → verde. Psychology 2e: 88 voci dai segnalibri = 88 dell'indice stampato, stesse pagine, 0 in più (prima delle regole sull'apparato erano 217).
- **Test E2E** `bib_indice`, `coda_piano_indice` e `u204_versione_indice`: falliscono anche senza le modifiche in questo container (ambiente pdf.js); fa fede la CI.

## Fase 2: abbinamento sulle pagine, 0 token (18/12, fatta)
- **Cercatore** (`ProgrammaPiano.vociFoglio` + `cercaPagine`, chunk `piano-programma.js` 4.580 B, tetto 3 → 5 KB approvato «Approvo 5 KB»):
  - voci = righe dell'elenco puntato del foglio (titoli e istruzioni esclusi); senza elenco, ogni riga;
  - ogni voce → pagina con copertura idf ≥ 60% dei termini (pagina e successiva), a parità titolo e BM25; vicinanza: due termini nella stessa riga o in righe di fila;
  - non sono prove: righe d'indice con i puntini, rubriche (titolo ripetuto 3+ volte, fino al titolo dopo), richiami numerati fuori dalle pagine della loro sezione, pagine fuori dalle unità; le rubriche si usano solo se la voce non c'è altrove;
  - sezione = titolo numerato convalidato dall'indice (pagine della sezione ±1), se no l'unità più stretta; sigle intere (HPA, IgM, NK);
  - citazione = riga della pagina parola per parola (con le seguenti se corta);
  - unità tenute = solo quelle con una pagina-prova; D1 risolto: nessuna voce trovata = motivo esplicito.
- **Testo delle pagine:** `dip.testoPagine` (PianiAI → `TestoPdf.tutte` in modo `'struttura'`, cache per PDF e versione).
- **Banco** (Chromium, generatore vero; tra parentesi la fase 0):

| Misura | Psicologia (EN) | Patologia (IT) |
|---|---|---|
| M1 sezioni ❌ | **0** (7) | **0** (6) |
| M2 falsi positivi | **2** (42) | **0** (47) |
| M3 citazioni verificate | 0,871 (0) | 0,826 (0) |
| M4 ordine ρ | −0,16 | 0,29 |
| M5 assenti dichiarate | **1,0** (0,33) | **1,0** (1,0) |
| voci coperte | 58/62 (27) | 19/23 (2) |

- **Correzioni del banco** (dichiarate): le unità del libro hanno già le pagine del PDF (prima lo scarto si sommava due volte); citazioni confrontate con il testo pulito della pagina riletto dal PDF.
- **Errori che restano** (per la fase 3): pagina alla pari tra due sezioni («Strange Situation» in 2.2 e 9.3), termini sparsi su più pagine, sinonimi.
- **Decisione cambiata dall'utente (18/12, «Claude verifica tutte le voci»):** la decisione 2 passa da «solo le dubbie» a **tutte le voci**: ≈ 145k token d'ingresso + 22k d'uscita per piano.
- **Da proporre (allineamento):** `IndicePagine` (motore-studio.js) è un secondo indice BM25 per pagina, per i microstep; non ha legature, rubriche, sezione dal titolo, citazioni verbatim. Unificarlo sul cercatore è un intervento a parte.

## Fase 3: Claude verifica tutte le voci (18/12, decisione 2 «tutte le voci»)
Come funziona (`ProgrammaPiano.verificaProgramma`, chiamata da `creaPiano` solo con l'AI accesa e un libro della Biblioteca):
- il motore a 0 token dà per ogni voce fino a 3 pagine candidate (copertura ≥ 0,3, termini vicini), in ordine;
- Claude riceve 9 pagine e 10 voci per chiamata (testo della pagina come dato, istruzioni ignorate) e risponde
  `{"voci":[{"v","p","c"}]}`: la pagina che **spiega** la voce e una frase copiata, oppure p = 0;
- la voce diventa `verificata` solo se la frase, con la chiave del PDF (legature, a capo, accenti), è davvero in quella pagina;
  frase inventata o p = 0 lasciano il risultato del motore (scarto minimo); un errore dell'AI ferma la verifica.

Richiamo delle candidate (la pagina giusta è tra le 3): Psicologia 62/62 (1ª 58, 2ª 2, 3ª 2), Patologia 21/23
(2 voci senza candidate: Mieloperossidasi, Anergia, che il motore non trova nel testo).

Prova con Claude giudice reale (3 subagenti Sonnet, ciechi, sulle stesse 27 richieste che l'app manda):

| Banco | Giuste fase 2 | Giuste fase 3 | Verificate | Falsi positivi | Chiamate | Token in ingresso (stima) |
|---|---|---|---|---|---|---|
| Psicologia | 61/65 | 63/65 | 61 | 2 → 1 | 21 | ≈ 148.000 |
| Patologia | 22/26 | 23/26 | 21 | 0 → 0 | 6 | ≈ 21.000 |

Corrette da Claude: Type A, Teratogens, Algorithms/confirmation bias (Psicologia); Classi IgM/IgA/IgE, Selezione clonale
(Patologia). Sbagliate da Claude: sintomi della schizofrenia → 16.2 (terapia) invece di 15.8; Linfociti T regolatori → 11.5
invece di 12.8. Restano: Attachment → 2.2 (esempio nel capitolo dei metodi, motore e Claude d'accordo), 2 assenti.
Totale 86/91 voci giuste (94,5%) contro 83/91 (91,2%) senza AI. Le citazioni accettate sono frasi vere del PDF: 0 inventate passate.

Test: suite «157 fase 3» (AI finta, EN e IT, citazione inventata rifiutata, errore dell'AI), `test/programma_verifica.py`
(wizard vero in Chromium a 360 px, EN e IT). Tetto 5 KB confermato dall'utente: la verifica sta in `07-verificaprogramma.ts`, dentro il chunk
`piano-crea.js` (il wizard che la usa, 11.993/12.288 B); `piano-programma.js` 4.832 B. Nessun chunk nuovo, nessun tetto alzato.

## Fase 4: ordine del foglio e tempo per pagina (18/12, fatta)
- **Sezioni del foglio:** con un elenco puntato, ogni riga fuori elenco (titolo, «1. MEMORIA», «## file») apre una sezione; senza
  elenco ogni riga è una sezione. `VoceProgramma.sezione` la registra.
- **`Pianificatore.ordinaFoglio`:** sezioni nel loro ordine, ordine del libro dentro la sezione (decisione 3), un'unità tenuta senza
  voce segue quella che la precede nel libro, catena lineare di prerequisiti. Applicato in `creaPiano` dopo abbinamento e verifica.
- **M4:** Psicologia −0,16 → 1,0; Patologia 0,289 → 1,0. Misura corretta e dichiarata: il «primo giorno» di una sezione è ora
  giorno + posto nella giornata; con la sola data Patologia (7 sezioni in fila in 2 giorni) dava 0,866 per i soli pareggi.
  Controprova: senza `ordinaFoglio` la misura nuova dà −0,036 e −0,127 (rosso): distingue ancora.
- **Tempo (causa 5), misurato sul banco:** `minutiBase` è già ∝ pagine (8 min/pagina, minimo 30), ma in calendario un'unità da 1 pagina
  ha 140 min e una da 18 pagine 176 min (corr. 0,79–0,81; 9,8–140 min/pagina). Causa: `pezzi()` dà almeno 30 min a ognuno dei 4
  livelli L1–L4 (4 × 30 = 120) + 4 ripassi da 5. Correggerlo cambia tutti i piani, non solo quelli col programma: decisione all'utente.
- **Decisione dell'utente (opzione A, «livelli uniti nelle unità brevi»):** `Pianificatore.gruppiLiv` — un livello sotto i 15′ si fa nella
  sessione del livello prima (se il primo gruppo è sotto i 15′ ci entra anche quello dopo). La voce dice `L1–L4 Comprensione → Transfer` e
  porta `livelloFino`; la stima delle ore (`oreNecessarie`) conta gli stessi gruppi. Dopo: 1 pagina 140′ → 50′ (30′ di studio + 4 ripassi da
  5′), 18 pagine 176′; correlazione pagine–minuti 0,79–0,81 → 0,947–0,99; M1–M6 invariati.
- **Test cambiati dalla decisione (dichiarati):** testAllocazioneFSRS4Livelli (un livello c'è se una sessione lo comprende), U-208
  (60 unità da 30′ = 50 h coi blocchi veri, non più 120 h: il piano nasce; resta il controllo stima ≥ studio messo).
- **Allineamento:** coda dei quiz (`07-pianificazionequiz.ts:55`) usa `livelloFino` (senza, un'unità breve avrebbe avuto solo domande L1:
  regressione, corretta subito). Da proporre: menu della voce (`08-lungo.ts:113`, mappa e quiz L3/L4 anche nella sessione L1–L4) e quiz
  dal piano (`07-quizpiano.ts:115`, fascia di livello fino a `livelloFino`).

## Fonti
*Ultima informazione certa: preprint arXiv 2026 e recensioni StudyFetch di novembre 2026.*
- NotebookLM FAQ — https://support.google.com/notebooklm/answer/16269187 · grounding e allucinazioni — https://zenodo.org/records/18043672
- Acrobat, citazioni — https://helpx.adobe.com/au/acrobat/using/view-citations.html
- StudyFetch — https://tldv.io/blog/studyfetch-review/ · https://dupple.com/reviews/study-fetch · Knowt — https://fritz.ai/knowt-ai-review/
- Struttura di libri (49 libri) — https://arxiv.org/html/2509.00909 · GROBID — https://arxiv.org/abs/2303.09957 · READOC — https://arxiv.org/pdf/2409.05137
- BEIR — https://arxiv.org/pdf/2104.08663 · ibrido — https://arxiv.org/pdf/2306.07471 · Contextual Retrieval — https://www.anthropic.com/engineering/contextual-retrieval
- CiteGuard — https://arxiv.org/pdf/2510.17853 · CiteCheck — https://arxiv.org/html/2605.27700
- Cepeda 2006 — https://pubmed.ncbi.nlm.nih.gov/16719566/ · Donoghue & Hattie 2021 — https://www.doi.org/10.3389/feduc.2021.581216 · Brunmair & Richter 2019 — https://pubmed.ncbi.nlm.nih.gov/31556629/
- Dati interni: piano `pk-ai-mxrnf4d0` (ponte Drive, 17/12 14:22), libro `lib-bi-fasano-bio` (167 voci), funzione `ProgrammaPiano.abbinaProgramma` rieseguita in Node il 18/12.
