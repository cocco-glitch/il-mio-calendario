# N53 «La Biblioteca è il cervello di Wind»: studio (24/12/2026, A)

Solo studio e schizzo (`2026-12-24-schizzo-n53-360.png`): nessun codice. Codice letto su d7d44fea + aac112ee.

**In breve.** Collegare fonti nella stessa lingua si può, a 0 token e con pochi falsi (circa 1%), ma il metodo perde ancora quasi metà dei collegamenti: 45% in inglese, 65% su dispense italiane vere con le soglie ferme. Fra italiano e inglese non è pronto. L'app deve quindi dire «non ho trovato», mai «non c'è». La conferma in italiano su fonti nuove è fatta (2d): 68% collegati, 1,6% falsi; in medicina 79%, in diritto e programmazione 45%.

## 1. Chi legge le fonti oggi

| Punto | Dove | Che cosa legge | Stato |
|---|---|---|---|
| Creazione del piano | `07-motorepiano.ts:609`, `07-pianocrea.ts:155` | `vincoliAI.sorgentiDriveIds`, fissate alla creazione | ❌ ferme |
| Ricalcola, adattamento | `07-adattapiano.ts:104`, `07-ricalcola.ts:15` | le unità già nel piano, mai le fonti | ✅ giusto: non va toccato |
| Fonte di un'unità | `07-extra.ts:532` `fonteUnita` | UN libro, un PDF, da–a (lo usano lezione, quiz, mappe, minuti) | ❌ un libro solo |
| Lezione | `07-lezione.ts:565`, `:573`, `:635` | un `libroId` con le sue pagine | ❌ un libro solo |
| Richiami nella lezione | `07-lezione.ts:271` | le altre pagine dello stesso libro | ❌ un libro solo |
| Chiedi a Wind | `07-chiedilezione.ts:31-33` | pagine del concetto più 2, stesso libro | ❌ un libro solo |
| Domande della lezione, rispiega | `07-lezione.ts:296`, `:335` | le pagine della schermata | ❌ un libro solo |
| Quiz della voce | `07-quizpiano.ts:45`, `07-pianificazionequiz.ts:61` | `trattoUnita`: un tratto | ❌ un libro solo |
| Coda quiz | `07-codaquizui.ts:166`, `:381` | le fonti del piano, più di una | 🟡 più fonti, ma quelle fissate |
| Carte, Ripresi | `07-ripassocarte.ts`, `07-ripresi.ts` | domande già fatte, nessuna fonte | ✅ niente da fare |
| Scheda del libro | `07-bibliotecapagina.ts:138-142` | «Nessun piano usa ancora questo libro», «Crea piano» | 🗑 da sostituire |

## 2. Misura

### 2a. Prima prova, con giudici ciechi

**Banco.** Codice vero di `IndicePagine` e `Locale`. Argomento del libro A → pagine di una fonte B di altri autori. Inglese: OpenStax (web), pagine simulate da 430 parole. Italiano: Manuale Debian → Guida di riferimento Debian, Termodinamica (2025) → Corso di fisica (1912, OCR), Appunti Python → guida MagPi. Soglie scelte su metà degli argomenti di 6 coppie inglesi; il campione inglese dei giudici usa l'altra metà degli argomenti, ma 4 di quelle stesse coppie. Le coppie italiane non erano servite per le soglie. 56 argomenti, 226 pagine, giudici ciechi al metodo. Accordo su 57 pagine: 95%, kappa 0,87. Fra parentesi l'IC95%.

| | Oggi | In prova |
|---|---|---|
| Prima pagina utile, tutti | 22/51 = 43% (31–57) | 19/26 = 73% (54–86) |
| Pagine proposte utili (oggi le prime 3, in prova fino a 4) | 57/153 = 37% (30–45) | 53/74 = 72% (60–81) |
| stesso dato, inglese | 43/96 = 45% (35–55) | 44/62 = 71% (59–81) |
| stesso dato, italiano | 14/57 = 25% (15–37) | 9/12 = 75% (47–91) |
| Pagine fuori tema | 46/153 = 30% (23–38) | 0/74 (0–5) |
| Argomenti presenti in B e collegati | 27/30 = 90% (74–97) | 23/30 = 77% (59–88) |
| FALSI: argomento assente, materia giusta | 22/26 = 85% (66–94) | 2/26 = 8% (2–24) |
| FALSI: materia sbagliata | 479/586 = 81,7% (78–85) | 3/586 = 0,5% (0,2–1,5) |

- Il 93% scritto in `07-indicepagine.ts` vale dentro il libro del piano, non fra fonti diverse.
- Un argomento conta come «presente» se almeno una pagina proposta da un metodo è utile: quelli che nessun metodo trova non si vedono, quindi il richiamo vero può essere più basso.
- In italiano gli argomenti presenti sono solo 7: per questo c'è la prova 2b.

### 2b. Soglie ferme, coppie mai viste

6 libri inglesi nuovi e 4 dispense universitarie italiane di medicina (diapositive passate con l'OCR: errori veri). Nessun giudice: in inglese «giusto» = la sezione che ha almeno 2 termini in grassetto in comune, scelti dagli autori; in italiano = la lezione gemella, decisa da me dai titoli, quindi non alla cieca. Numeri più severi di 2a e non confrontabili con quelli.

| | Coppie delle soglie | Coppie nuove, inglese | Dispense nuove, italiano |
|---|---|---|---|
| Collegati alla parte giusta | 87/141 = 62% (53–69) | 104/188 = 55% (48–62) | 6/17 = 35% (17–59) |
| Prima pagina giusta, senza soglie | 88/141 = 62% | 103/188 = 55% | 13/17 = 76% (53–90) |
| Oggi, prima pagina giusta | 70/141 = 50% | 85/188 = 45% | 11/17 = 65% (41–83) |
| FALSI, materia sbagliata: in prova | 3/586 = 0,5% (0,2–1,5) | 2/360 = 0,6% (0,2–2,0) | 1/181 = 0,6% (0,1–3,1) |
| FALSI, materia sbagliata: oggi | 479/586 = 81,7% | 329/360 = 91,4% | 128/181 = 70,7% |

- I falsi restano sotto l'1% anche su coppie nuove: questo dato regge.
- Il richiamo in inglese cala poco (intervalli sovrapposti). In italiano crolla: la pagina giusta c'è, ma la soglia sulla copertura la ferma (11 casi su 17), perché l'impronta si riempie di errori dell'OCR e di parole inglesi.
- **Rimedio provato:** la copertura conta solo le radici che l'altra fonte conosce (≥ 0,35, con almeno il 30% di radici note). Italiano 12/17, ma scelto su questi stessi 17: ottimistico. Su dati non usati per sceglierlo: inglese 104/188, uguale; falsi 8/586 = 1,4% (0,7–2,7).
- Restano da misurare su coppie nuove i falsi con argomento assente nella materia giusta (2a: 8%).

### 2c. Italiano → inglese

Soglie ferme, 77 argomenti (genetica, biologia molecolare, patologia, microbiologia, termodinamica) verso libri inglesi della stessa materia; falsi su 160 argomenti verso 8 libri d'altra materia. I persi veri sono al massimo quelli scritti: non so quanti dei 77 argomenti ci siano davvero nel libro inglese.

| Strada | Collegati | Non collegati | Falsi | Costo |
|---|---|---|---|---|
| Nessuna (metodo com'è) | 0/46 | 46/46 | 0 | 0 |
| Termini affini (ph→f…), prova su 15 | 3/15 | 12/15 | 1/15 con economia, 1/15 con psicologia | 0 token |
| Dizionario libero FreeDict (3.261 lemmi), soglie ferme | 8/77 = 10% | 69/77 | 1/160 = 0,6% | 0 token, circa 100 KB, licenza GPL da valutare |
| Stesso dizionario, copertura allentata | 19/77 = 25% | 58/77 | 8/160 = 5%; almeno 2 dei 19 visibilmente sbagliati dal titolo | uguale |
| Glossario scritto da Claude, una volta per piano | **non misurato** | | | stima sotto |

- Sui manuali Debian nelle due lingue il dizionario a soglie ferme collega 29 sezioni su 68, tutte e 29 alla gemella giusta: poche ma sicure. Però l'informatica ha molte parole uguali nelle due lingue.
- Il dizionario non ha i termini tecnici: per questo perde tanto.
- **Glossario di Claude:** ho affidato la prova a un agente con Haiku 5.5, su elenchi di parole di 6 materie. La richiesta è stata rifiutata dalle protezioni del modello (codice `[bio]`), probabilmente per gli elenchi di microbiologia o patologia. Non l'ho aggirata. Conta anche per il prodotto: un glossario di medicina può essere rifiutato, quindi l'app deve reggere senza.
- **Costo stimato, non misurato:** circa 500 parole per piano = 2.800 token in ingresso e 6.500 in uscita. Haiku 5.5 circa 0,4 centesimi, Sonnet 5.6 circa 7. Una volta per piano, non per libro: vale per tutte le fonti inglesi della materia.
- **Consiglio:** nella prima versione le fonti in un'altra lingua non si collegano da sole, e l'app lo dice.

### 2d. Conferma su fonti italiane nuove

Protocollo scritto e depositato prima della prova: `2026-12-24-n53-pezzo0-protocollo.md`, con risultato, limiti e consiglio sulle soglie.

**Il metodo in prova, 0 token.** 1) L'argomento diventa un'impronta: titolo, concetti e le 24 radici più tipiche delle sue pagine nel libro del piano. 2) BM25 sulla fonte nuova, con le pagine vicine della stessa sezione che si sostengono. 3) Tre condizioni insieme: copertura dell'impronta ≥ 0,25, concetti presenti ≥ 0,4, ricerca all'indietro (la pagina trovata, cercata nel libro del piano, ricade sull'argomento) ≥ 0,6. Se una manca: «qui non c'è». Regole sulla forma, nessuna parola di una materia.
**Tempo:** indice di 1.591 pagine 0,7 s, poi 5–78 ms per argomento, su questo container. Su iPhone non misurato: va a pezzi.

## 3. Disegno

- Record `legame`, uno per piano e fonte, con id ricavato dai due: `{ piano, fonte, versione del PDF, versione del metodo, unità → pagine, tolti }`. Circa 3 KB per 40 argomenti (stima).
- Si calcola quando arriva una fonte o cambia la sua versione, un argomento alla volta; ripetibile: stessi dati, stesso risultato, quindi due dispositivi scrivono lo stesso record. `tolti` (scelte dello studente) si unisce per data e vince sul calcolo.
- Serve la sincronizzazione perché un dispositivo può non avere il testo del PDF.
- Il piano non cambia: niente scritture in `giorni`, `unita`, spunte, `sorgentiDriveIds`. Il legame si legge accanto.
- Solo fonti della stessa materia. Lo 0,5% protegge se la materia del libro è sbagliata.
- Un solo punto di lettura, accanto a `fonteUnita`: lezione, Chiedi a Wind e quiz lo chiamano tutti.

## 4. Costo per concetto spiegato

Prompt vero di oggi: 8.600–12.400 caratteri = 4.000–6.000 token. Conversione ricavata dai token contati per i giudici: 2,6 caratteri per token in inglese (uguale a 0,382 token per carattere del registro dei quiz), circa 2,0 in italiano. Non ho una chiave per contarli uno per uno: margine stimato ±15%.

| In più | Pagine intere | Brani scelti (≤ 900 caratteri) |
|---|---|---|
| 1 | 1.060–1.600 token (+26–34%) | 185–405 |
| 2 | 2.120–3.200 (+52–68%) | 370–810 (+9–17%) |
| 4 | 4.240–6.400 (+105–136%) | 740–1.620 |

Proposta: 2 brani. Per una lezione di 5 concetti: 1.900–4.100 token in più in ingresso e circa 600 in uscita (stima). Con chiave e Sonnet 5.6 (2 $ e 10 $ per milione): 1,0–1,4 centesimi. In Claude conta sulla quota del piano. Le pagine intere non servono: costano da 3 a 8 volte tanto.

## 5. Casi difficili

| Caso | Risposta proposta | Prova |
|---|---|---|
| Fonti che si contraddicono | il libro del piano resta la spiegazione; il riquadro dice «La dispensa scrive invece…» con le due pagine, senza scegliere | da provare con giudici |
| Stessa lezione in due file | terne di parole uguali oltre il 50% = doppione, nessun approfondimento | misurato: mediana 87% fra due libri con lo stesso testo (59 su 60 oltre metà), 48% fra due parenti |
| PDF senza testo | lo dice la scheda, con «Leggi le pagine» (OCR sul dispositivo, che c'è già per indice e pagina singola) | misurato con l'OCR vero, 20 pagine simulate: 6,5 s a pagina in italiano, 5,0 in inglese, parole sbagliate al massimo 0,2%; memoria del browser da 461 a 1.317 MB. Container, non iPhone |
| Materia sbagliata | filtro sulla materia, poi le tre condizioni | misurato: 0,5–1,4% |
| Fonte tolta o sostituita | il legame porta la versione: cambia, si rifà; tolta, sparisce; la lezione già scritta resta con la sua citazione | da provare |
| Lezioni già create | mai rigenerate: «C'è materiale nuovo», decide lo studente | da provare |
| Fonte in un'altra lingua | nessun legame, e la scheda lo dice | vedi 2c |
| 40–50 PDF insieme | un solo riepilogo alla fine; il calcolo va in coda, una fonte alla volta | tempo da misurare sul telefono |

## 6. Pezzi

| | Che cosa | Token | Rischio per il piano | Tempo mio |
|---|---|---|---|---|
| 0 | conferma del rimedio su dispense italiane nuove, con argomenti assenti e giudici | 0 nell'app | nessuno | 1–2 h |
| 1 | calcolo del legame, scheda «Nelle lezioni di Wind» con l'elenco e l'apertura della pagina, riepilogo unico dopo un'aggiunta di molti PDF, avviso per PDF scansionato o in un'altra lingua. Toglie «Crea piano» dalla scheda | 0 | nessuno: non scrive nel piano | 4–5 h |
| 2 | «Chiedi a Wind» cerca anche nelle fonti legate; valgono i controlli delle prove che ha già | +2 brani a domanda | nessuno | 2 h |
| 3 | riquadro «Per approfondire» nelle lezioni nuove. Cambia un prompt congelato: serve il sì e un giro di giudici | +2 brani a concetto | nessuno | 3–4 h più i giudici |
| 4 | «C'è materiale nuovo» sulle lezioni fatte; prima del tocco dice quante richieste usa | solo se tocchi «Aggiorna» | nessuno | 2 h |
| 5 | «Argomento nuovo»: entra in `unitaFuori`, che esiste già, e «Ricalcola» lo vede | 0 | tocca il piano: dopo l'11/01 | 3 h |
| 6 | fonti in un'altra lingua | una volta per piano | nessuno | da misurare |
| 7 | «Leggi le pagine»: OCR del libro intero, a pezzi e riprendibile. Ultimo, dopo una prova su un telefono vero | 0 | nessuno | 4–6 h |

Prima dell'11/01: 0, poi 1 e 2 se la conferma regge; 3 e 4 solo se i giudici danno un esito buono. Tempi: stima sui lavori di oggi, pre-push di 17–19 minuti compreso, CI e revisioni escluse.
Pesi: il pezzo 1 vuole un chunk nuovo, circa 3 KB: serve il sì dell'utente al tetto. `chiedi-lezione.js` ha 352 B liberi su 10 KB: il pezzo 2 va quasi tutto nel chunk nuovo.
Sottrazione: escono «Nessun piano usa ancora questo libro» e «Crea piano» dalla scheda; la 6.1 «Fonti insieme» si chiude qui.

## 7. Non misurato

Qualità dell'approfondimento scritto da Wind; «serve al programma»; riconoscimento di un argomento nuovo; la qualità del glossario AI; il richiamo su libri italiani scritti in prosa e moderni; PDF veri con intestazioni e colonne; tempi su iPhone.
