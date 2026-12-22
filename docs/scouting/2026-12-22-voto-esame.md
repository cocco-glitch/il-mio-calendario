# Scouting e progetto — voto d'esame con questionario (22/12/2026)

Stato: PROGETTO, nessun codice. Funzione approvata dall'utente (via B); da pubblicare prima dell'esame dell'11/01/2027. Base: main 3a512b8.

## Domanda
Dopo un esame, raccogliere in circa 2 minuti com'è andato, per confrontare più avanti ciò che l'app prevedeva argomento per argomento con ciò che è successo.
Fatto quando: a 360 px il questionario si completa in ≤ 2 minuti e ≤ 25 tocchi con 5 argomenti usciti; la fotografia delle previsioni esiste anche se il piano viene poi ricalcolato o eliminato; il piano resta identico finché l'utente non conferma.

## Già nel progetto
- Nessun voto d'esame. `Esame` (07-extra.ts:11) ha nome, data, ora, materie, nota. Gli esami dei piani AI non hanno un record: la data sta nel piano (`esamiNoti`, 07-studiaora.ts:62).
- Ricordo per gruppo di elementi a una data qualunque: `Fsrs.ricordoMedio(el, giorno)` (07-fsrs.ts:45). L'app dice il ricordo a fasce, mai in % (decisione del 21/12).
- Argomento del piano = `unita[].uid`. Quiz: `ArchivioQuiz.uidDi(r)` o `voceId` (07-freddo.ts:75); domande `statq` `sq-<id>`; carte: `mazzoPiano(piano, uid)` (07-carte.ts).
- Motivi d'errore già chiesti nel quiz: «Non conoscevo il concetto», «Ho confuso due formule», «Ho letto male», «Ho indovinato» (07-quizsessione.ts).
- Unione tra dispositivi: per i tipi non speciali vince il record più recente, intero (03-modello.ts).

## Come lo fanno le app
| App | Soluzione | Forte | Debole | Fonte |
|---|---|---|---|---|
| MyStudyLife | voto per esame e media | il voto sta accanto all'esame | nessuna domanda di riflessione trovata | [sito](https://mystudylife.com/tour/) [C] |
| GradePilot, UniTracks | voti, previsione del finale, obiettivi | utili per la media | nessun legame trovato con gli argomenti | [App Store](https://apps.apple.com/us/app/gradepilot/id6758963810) [C] |
| AMBOSS | previsione del punteggio; l'utente può inviare il voto vero | chiude il cerchio previsto/osservato | un solo numero; precisione dichiarata dall'azienda | [sito](https://amboss.com/us/score-predictor) [C] |

Ricerca breve (4 ricerche): nessuna app trovata salva la previsione per argomento prima dell'esame. Non è una prova che non esista.

## Cosa dice la ricerca
- **Questionario dopo l'esame (exam wrapper):** in un solo corso nessun effetto su voti e metacognizione (Soicher e Gurung 2017, [scheda](https://liberalarts.oregonstate.edu/biblio/do-exam-wrappers-increase-metacognition-and-performance-single-course-intervention)) [B]; risultati misti con più corsi ([Hodges e altri 2020](https://files.eric.ed.gov/fulltext/EJ1290331.pdf)) [B]. Nessuna meta-analisi trovata. → Non si promette che alzi i voti: serve a raccogliere dati e a scegliere cosa riprendere.
- **Giudizio su sé stessi:** chi va peggio resta troppo ottimista anche dopo più esami ([Intelligence 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10607382)) [B]. → «Quanto ti sentivi pronto» si salva accanto al risultato, non al suo posto.
- **Senno di poi (hindsight bias):** saputo l'esito, il ricordo di quanto ci si sentiva pronti si sposta verso l'esito (effetto noto, meta-analisi; dalla conoscenza di Claude, non riverificato ora) [?]. → Le domande vanno fatte PRIMA di sapere il voto. Il voto si aggiunge dopo.

## Valutazione
| Opzione | Pro | Contro |
|---|---|---|
| Campi nel record `esame` | un record in meno | gli esami dei piani non hanno record; modificare l'aula su un altro dispositivo cancellerebbe le risposte (vince l'ultimo) |
| **Due tipi nuovi: fotografia e risposte** | niente conflitti senza toccare 03-modello.ts; resta se il piano sparisce | due tipi in più |
| Ricostruire le previsioni dopo, dallo storico | nessuna fotografia | lo storico è tagliato (30–50 voci), un ricalcolo cambia gli argomenti, i conflitti lo bucano |

## Proposta
### Record
`fotoesame`, id `fe-<chiave>-<data>-<dispositivo>`: `{ chiave, data, nome, materie, pianoId, presa, tardiva?, arg: [[uid, titolo, R 0–1, elementi, giuste, totali]] }`. `chiave` = id dell'esame o `p-<piano>`.
- Una per dispositivo: nessuna sovrascrive l'altra. Per il confronto vale l'ultima presa prima dell'esame.
- Automatica e silenziosa, a ogni primo avvio del giorno dai 3 giorni prima fino all'ora dell'esame (senza ora: le 8:00). Dopo l'inizio non si tocca più.
- Se l'app non è stata aperta prima, si scatta alla prima apertura dopo, segnata `tardiva` e calcolata alla data dell'esame.
- Peso stimato: ~75 byte ad argomento, ~3 KB per un piano da 40.

`esitoesame`, id `ee-<chiave>-<data>`: `{ stato: 'fatto'|'saltato', rimandato?, pronto: 1–4, usciti: [[uid, 'bene'|'cosi'|'male']], fuori?: true, difficolta: string[], voto?: { scala: 30|10, n, lode? } | 'no', votoIl? }`. Vince l'ultimo: lo scrive solo l'utente con «Salva».

### Domande (testo esatto)
Titolo: «Com'è andato l'esame di Biologia?» · sotto: «2 minuti. Meglio adesso, prima di sapere il voto.»
1. «Quanto ti sentivi pronto, prima di entrare?» Per niente · Poco · Abbastanza · Molto
2. «Quali argomenti sono usciti?» elenco del piano per capitolo, tocco per scegliere · «Anche altro, fuori dal piano» · «Non ricordo»
3. «Come sono andati?» una riga per ogni argomento scelto: Bene · Così così · Male
4. «Che cosa ti ha messo in difficoltà?» più risposte: Non l'avevo studiato · Lo sapevo ma non mi è venuto · Ho confuso due cose simili · Non ho capito la domanda · Poco tempo · Agitazione · Niente di particolare
5. «Che voto hai preso?» Non lo so ancora · In trentesimi (18–30, «e lode») · In decimi (0–10, anche mezzi) · Non superato
Pulsanti: «Salva» · «Più tardi» (torna domani) · «Salta questo esame» (si riapre da Progressi).
Dopo «Salva»: «Vuoi riprendere i 3 argomenti andati male?» → «Ripassa adesso» · «Non ora». Il piano non cambia.

### Dove appare
- **Oggi:** una riga sotto le tessere, nel posto della riga «Modalità esame» (che a esame passato non c'è, quindi Oggi non si allunga). «Com'è andato l'esame di Biologia?» · «Rispondi» · «Più tardi». Dalle 2 ore dopo l'inizio (senza ora: dalle 18:00) per 30 giorni. Risposto senza voto: «Hai saputo il voto di Biologia?» dopo 7 giorni.
- **Progressi › Esami passati:** a destra «27/30», «8/10», «Non superato» o «Com'è andato?». Compaiono anche gli esami dei soli piani.
- **Toglie:** negli esami passati il menu perde «Simulazione d'esame» e «Ripianifica i ritardi», inutili a esame fatto, e guadagna «Com'è andato».

### File e pesi
| File | Cosa | Peso |
|---|---|---|
| `src/su-richiesta/07-esito.ts` nuovo, chunk `esito.js` | questionario e fotografia | ~3,5 KB, tetto nuovo 4 KB |
| `src/07-extra.ts`, `08-viste.ts`, `08-lungo.ts`, `09-main.ts` | tipi, Progressi, riga in Oggi, menu, scatto | ~0,6 KB su 16 liberi in app.js |
| `src/su-richiesta/07-aiuti.ts` | voce ELENCO e riga NOVITA | 169 B liberi: va accorciato un testo |
| `chunks.json`, `test/` | registro e prove | – |

Non servono 03-modello.ts, 07-memoria.ts, 07-studio.ts, backup.js (1 B libero: nel riepilogo i record contano come «altri dati»).

### Prove
`test/esito_esame.py`, orologio simulato, 360 px, due materie (una IT, una EN): fotografia presa prima e identica dopo nuovi ripassi, ricalcolo ed eliminazione del piano; tardiva; esame spostato; due dispositivi con fotografie diverse e risposte unite; 18–30 e lode, 0–10, non superato, mai convertiti; più tardi, salta, riapri; voto aggiunto dopo; piano identico byte per byte; esame solo nel piano; altro account; artefatto. Più `prestazioni.py` (Oggi ≤ 719 px).

### Stima
150–190 minuti più CI: chunk 70, agganci 30, prove 60, guida e pesi 15.

## Decisioni per l'utente
1. Domande subito dopo l'esame e voto aggiunto quando esce? **Consigliato: sì** (senno di poi).
2. Chunk nuovo `esito.js` con tetto 4 KB? **Consigliato: sì** (app.js e gli altri chunk non lo ospitano senza alzare un tetto).
3. Dopo il questionario solo «Ripassa adesso» sugli argomenti andati male, senza piano di recupero? **Consigliato: sì** per l'11/01; il piano di recupero dopo.

## Limiti
Un esame è un caso solo: con pochi esami il confronto previsto/osservato descrive, non dimostra. «Argomento uscito» e «andato male» sono ricordi dell'utente, non correzioni del docente.
