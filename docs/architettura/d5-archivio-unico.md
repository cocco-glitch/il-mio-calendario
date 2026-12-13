# D5 passo (a) — archivio unico delle domande: mappa, schema, migrazione

Proposta del 13/12/2026 (voce 58 dell'handoff), base `5f5cebe`. **Stato: confermata dall'utente il 13/12 e fatta sul ramo** (§8).
Scelte dell'utente: strada **A** (§6), **doppia scrittura** per una versione (§5), **Bloom sempre, con segno «stimato»** (§4).

## 1. Mappa degli archivi (letta nel codice il 13/12)

| Archivio | Dove sta | Chi scrive | Chi legge | Ha `pianoId`/`uid`? |
|---|---|---|---|---|
| Quiz creati in app: `qcreato.domande[]` | record `qc-…`, `07-creaquiz.ts:28` | `07-creaquiz.ts:139,170,402,412,580`; `su-richiesta/07-cervelloquiz.ts:624,629,675`; `su-richiesta/07-codaquizqualita.ts:191` (unità del piano dalla coda) | facciata `07-archivioquiz.ts:11,22`; `07-creaquiz.ts:104-199,435,648`; `su-richiesta/07-quizpiano.ts:89-97`; `su-richiesta/07-crea.ts:75,86`; `su-richiesta/07-sessionestudioui.ts:82`; `su-richiesta/07-cervelloquiz.ts:532-539` | sì, solo sul contenitore (`uid` a volte dentro `voceId`, `07-quizpiano.ts:89`) |
| Domande da rivedere: `qcreato.daRivedere[]` | stesso record | come sopra | `07-creaquiz.ts:131-178`; facciata `07-archivioquiz.ts:24` | come sopra |
| Pacchetti importati: `bancaimc` | record `bq-<sk>`, `07-dominio.ts:87` | `07-dominio.ts:245,248`; `07-importadrive.ts:409,422` | `Dominio.domandeDi` → `07-quizapp.ts:126`, `07-creaquiz.ts:622`, `su-richiesta/07-sessionestudioui.ts:82`; facciata `07-archivioquiz.ts:26` | no (legati alle schede `sk`) |
| Domande aggiunte a mano: `modq` con `nuova` | record `mq-<qid>`, `07-quizapp.ts:24` | `07-quizapp.ts:779-781`; `07-aigen.ts:161` (proposta approvata); `su-richiesta/07-studioverificaui.ts:131` | `Banca.applica` `07-quizapp.ts:84-88`; facciata `07-archivioquiz.ts:28` | no |
| Modifiche e domande nascoste: `modq` senza `nuova` | stesso tipo | come sopra | `Banca.applica`, `Banca.nascoste` `07-quizapp.ts:84-91` | no: sono correzioni sopra la banca pubblicata, non domande |
| Proposte AI: `propq` | record `pq-…`, `07-aigen.ts:11` | `07-aigen.ts:115` | `07-aigen.ts:22`; Cerca | no |
| Banca pubblicata | file statici `studio/banca/*.json` (3.906 domande) | il build | `Banca.scheda` `07-quizapp.ts:125` | no: contenuto del sito, non dati dell'utente |
| Coda di generazione | IndexedDB separato `imc-coda-quiz` | runner della coda | Cerca (`07-archivioquizcerca.ts:23`) | sì (`specifica`) ma è un'area di lavoro: a fine lavoro va in `qcreato` |
| Errori dei quiz HTML: `domanda` | record `dom-…`, `07-domande.ts:11` | `07-domande.ts:39` | Studio › Errori, Cerca | no: è il diario degli errori, non una banca |

Statistiche per domanda (`statq`, id `sq-<id domanda>`) restano come sono: la chiave è l'id della domanda, che non cambia.

## 2. Problemi verificati che (a) risolve

1. **Una modifica riscrive tutto il quiz.** Approva, Modifica e Sostituisci salvano il contenitore intero (`07-creaquiz.ts:139,170`; `07-cervelloquiz.ts:624`): con 200 domande da ~1,1 KB (misura: 3.906 domande della banca, media 1.119 B; 465 domande generate dalla coda, media 1.085 B) sono ~220 KB su IndexedDB e su `dati.json` a ogni tocco.
2. **Due dispositivi si cancellano le modifiche a vicenda.** L'unione vince per record intero (`03-modello.ts:363`): telefono che modifica la domanda 3 e PC che approva la 7 dello stesso quiz → una delle due si perde. Con un record per domanda si perde solo se entrambi toccano la stessa domanda.
3. **Per trovare le domande di un'unità o di un livello si aprono tutti i quiz.** `pianoId` e `uid` stanno solo sul contenitore, e `uid` si cerca in due modi (`07-quizpiano.ts:89`).

## 3. Correzione al documento D5

`spedizione-elenco.md:549` dice che (a) «è l'unico che permette quiz diversi per livello (U-082)». **Non è esatto.** Ogni domanda ha già `bloomLevel` facoltativo (`07-quizapp.ts:19`) e `Neuro.bloom(d)` dà sempre un livello, scritto o stimato (`07-neuro.ts:40-47`); le voci del piano hanno `livelloCognitivo` 1–4 (`07-pianificatore.ts:82`). U-082 si può fare oggi filtrando le domande del quiz dell'unità, in ~2–3 h. (a) serve per i punti 1–3 della §2, non è un prerequisito di U-082.

## 4. Schema (confermato)

```ts
interface QDom extends Rec {
  type: 'qdom';
  id: string;             // 'qd-' + quiz + '~' + d.id  (d.id da solo non basta: due quiz possono avere lo stesso id)
  quiz: string;           // id del contenitore qcreato ('qc-…'): titolo, fonti, misure, ripresa restano lì
  d: DomB;                // la domanda com'è oggi, nessun campo rinominato (motore, editor ed export invariati)
  stato: 'pronta' | 'da_rivedere';
  ordine: number;         // posizione nel quiz (oggi = indice nell'array)
  pianoId?: string;       // copiati dal contenitore, così si interrogano senza aprirlo
  uid?: string;           // uid dell'unità, anche quando oggi sta dentro voceId (terzo pezzo di «COD~pid~uid~L…»)
  bloomLevel: 1 | 2 | 3 | 4;   // sempre presente: d.bloomLevel se c'è, altrimenti Neuro.bloom(d)
  bloomStimato?: true;    // il livello è una stima: si può ricalcolare se la stima migliora
  motivo?: string; tentativi?: number;   // solo per stato 'da_rivedere' (oggi in daRivedere[])
}
```

Lettura: indice in memoria per quiz e per `pianoId+uid`, ricostruito solo quando cambia `Stato.ver` (stesso schema di `Stato.tutti`). Senza indice `QuizRifare.dovute` farebbe statq × domande confronti (2.000 × 2.000 = 4 milioni).
Scrittura: `ArchivioQuiz.salvaQuiz(r)` scrive il contenitore e solo le domande cambiate, in una transazione (`Stato.atomico`; con `DB.modo === 'mem'` ripiega su `Stato.salva` uno per uno, perché `atomico` lì rifiuta: `03-modello.ts:259`). Le domande tolte diventano lapidi, così non rinascono.
Il resto del codice continua a leggere `r.domande` e `r.daRivedere`: i punti che prendono un `qcreato` (`Stato.prendi`, `Stato.tutti`, `CreaQuiz.tutti`) ricevono il contenitore già riempito dall'archivio.

## 5. Migrazione reversibile

- **All'avvio e dopo ogni sincronizzazione**: per ogni `qcreato` senza record `qdom`, si creano i record dalle due liste. Idempotente: un id già presente, anche come lapide (`Stato.esiste`), non si ricrea.
- **Doppia scrittura per una versione (proposta, cambia il piano del 13/12):** il piano diceva «vecchi archivi in sola lettura». Così però un ritorno al codice vecchio mostrerebbe i quiz fermi al giorno della migrazione, e un dispositivo ancora sulla versione vecchia (la cache del sito tiene la versione finché non si tocca «Aggiorna») non vedrebbe le domande nuove. Con la doppia scrittura le liste restano aggiornate: tornare indietro non perde niente.
- **Dispositivo con la versione vecchia che modifica un quiz:** il contenitore porta `firma` = impronta delle liste scritte dall'app nuova. Se le liste cambiano e la firma no, le ha scritte un'app vecchia: si riportano nei record domanda per domanda, vince la più recente.
- **Versione successiva, solo con l'ok dell'utente:** si svuotano le liste dei contenitori. Prima di allora nulla si cancella; restano anche i backup giornalieri su Drive (`backup/dati-AAAA-MM-GG.json`, ultimi 30).
- **Costo della doppia copia:** `dati.json` cresce di ~1,3 KB per domanda finché le liste restano (600 domande ≈ +0,8 MB; 2.000 ≈ +2,6 MB), e il guadagno del punto 1 della §2 arriva solo quando le liste si svuotano. Il punto 2 vale subito tra dispositivi aggiornati.

## 6. Ambito: tre strade

| Strada | Cosa entra | Ore | Note |
|---|---|---|---|
| **A — consigliata** | `qcreato.domande` + `daRivedere` | 10–11 | tutti i quiz legati al piano; pacchetti, modifiche e proposte restano dietro la facciata |
| B — completa | A + `bancaimc` + `modq` nuove + `propq` | 15–16 | +2 percorsi d'import, 5 letture di `Dominio.domandeDi`, approvazione AI, pulizia dei dati del sito per l'ospite (`06-privacy.ts:126`); nessuno di questi ha `pianoId`/`uid` |
| C — solo U-082 | niente archivio nuovo: filtro per livello sul quiz dell'unità | 2–3 | non risolve i punti 1–3 della §2 |

Restano fuori in ogni caso: banca pubblicata (file statici), coda di generazione (area di lavoro), errori dei quiz HTML (`domanda`), modifiche e domande nascoste della banca pubblicata (`modq` senza `nuova`).

### Stima della strada A

| Passo | Ore |
|---|---|
| Archivio: tipo, indice, riempimento del contenitore, `salvaQuiz` con differenze e doppia scrittura, firma | 2,5 |
| Migrazione all'avvio e dopo la sincronizzazione, rientro delle modifiche di un'app vecchia | 1,5 |
| 9 punti di scrittura, ~12 di lettura, «Elimina quiz» (`07-crea.ts:79`) | 2 |
| Test: Node (idempotenza, lapidi, app vecchia, due dispositivi, 2.000 domande sotto i tempi di `CONSTRAINTS.md`), E2E a 360 px (crea, modifica, approva, ricarica, quiz dal piano, Cerca), rossi sulla base | 2,5 |
| Peso: `app.js` 306.185 / 307.200 B, margine 1.015 B; l'archivio va in `app.js` (si legge all'avvio), la migrazione può stare in un chunk | 0,5–1 |
| `tutti.sh`, CI, Chromium, tabella di allineamento, handoff | 1,5 |
| **Totale** | **10–11** |

Rischi: la differenza tra liste e record va scritta in un solo posto, perché ogni scrittura che la salta riporta il difetto del punto 2; `Stato.atomico` con IndexedDB assente; peso di `app.js`.

## 7. Allineamento prima dell'intervento (bozza, regola ⭐ del 03/12)

| Strumento | `file:riga` | Dati | Flusso | Interfaccia |
|---|---|---|---|---|
| Crea quiz, apri quiz, da rivedere | `07-creaquiz.ts:104-199` | ❌ scrive il contenitore intero | ✅ | ✅ |
| Cervello di Crea quiz | `su-richiesta/07-cervelloquiz.ts:532-629` | ❌ | ✅ | ✅ |
| Quiz dell'unità dalla coda | `su-richiesta/07-codaquizqualita.ts:191` | ❌ | ✅ | ✅ |
| Quiz del piano | `su-richiesta/07-quizpiano.ts:89` | 🟡 cerca `uid` in due modi | ✅ | ✅ |
| Sessione di Studia ora | `su-richiesta/07-sessionestudioui.ts:82` | ❌ legge `qc.domande` senza facciata | ✅ | ✅ |
| Quiz da rifare | `07-quizrifare.ts:18` | 🟡 passa dalla facciata, serve l'indice | ✅ | ✅ |
| Quiz creati (elenco, Esporta, Elimina) | `su-richiesta/07-crea.ts:75-86` | 🟡 Elimina deve togliere anche le domande | ✅ | ✅ |
| Cerca › Domande | `su-richiesta/07-archivioquizcerca.ts` | ✅ facciata | ✅ | ✅ |
| Biblioteca, ComponiQuiz, Preparazione | `07-bibliotecaui.ts:246`; `07-componiquiz.ts:81`; `07-preparazione.ts:234` | ✅ (aprono il quiz o leggono `statq`) | ✅ | ✅ |

Nessuna schermata cambia aspetto: regole del menu, dei tasti multifunzione e del redesign non entrano.

## 8. Fatto (13/12)

**Dove sta.** Lettura in `app.js`: `src/07-archivioquiz.ts` (tipo `QDom`, indice per quiz `:21`, firma e coerenza `:33`, riempimento
`:40`, `quiz`/`quizTutti`, `salvaQuiz` `:47`, cancello della migrazione `:54`). Scrittura e migrazione nel chunk `archivio-quiz.js`:
`src/su-richiesta/07-archivioquizscrivi.ts` (`salva` `:16`, `migra` `:51`, lapide leggera `:14`). Spostate nel chunk perché in
`app.js` sforavano il tetto: 307.798 B contro 307.200. Il chunk si precarica all'apertura di un quiz (`07-creaquiz.ts:106`), prima
di generare (`07-creaquiz.ts:96`, con il cervello), in «leggero» e nell'innesto dell'unità dalla coda (`07-codaquizqualita.ts:190`).
Senza chunk (offline al primo uso) `salvaQuiz` salva il contenitore come prima, senza firma: valgono le liste finché la
migrazione non le riporta nei record. Nessuna domanda si perde.

**Come scrive.** Contenitore con le liste più i soli record cambiati, in una transazione (`Stato.atomico`; con `DB.modo === 'mem'`
uno per uno). L'ordine di una domanda resta quello di prima finché la sequenza resta crescente: inserire, togliere o sostituire una
domanda non riscrive le altre. Una domanda tolta diventa una **lapide leggera** (`id`, `type`, `quiz`, `deleted`, ~100 B invece di
~1,1 KB per sempre in `dati.json`): la domanda resta comunque nella lapide del quiz e nelle liste del contenitore.

**Quando migra.** In `MIGRAZIONI` (`09-main.ts:371`): all'avvio se non c'è un account Drive, altrimenti dopo il primo sync riuscito
e poi a ogni sync. Lo stesso accade dopo «Elimina quiz» (`07-crea.ts:79`). Il chunk si carica solo se c'è lavoro:
- liste non coerenti con la firma (quiz di prima, app vecchia, salvataggio senza chunk): valgono le liste;
- liste coerenti ma record diversi (unione da due dispositivi): valgono i record e si riscrivono le liste;
- domande di quiz eliminati: diventano lapidi.

**Misure.**
- Pesi gzip -9: `app.js` 307.079 / 307.200 B (margine 121 B); `archivio-quiz.js` 3.680 / 4.096 B; `quiz-cervello.js` 26.604 / 26.624 B;
  `sessione-studio.js` 8.190 / 8.192 B (base 8.187: il margine era già di 5 B).
- Oggi in `test/prestazioni.py` (CPU 4×), 3 coppie alternate sulla stessa macchina: base 96/90/94 ms, nuova 95/95/88 ms; nessuna differenza
  (il dataset non ha quiz creati in app né `statq`, il disegno di Oggi non passa dall'archivio).
- Node, 2.000 domande (10 quiz × 200): migrazione una tantum 141 ms; modifica di una domanda 3,4 ms; lettura di tutti i quiz 12,6 ms;
  unione più lettura su un secondo dispositivo 42 ms. I tetti del test sono un quarto di quelli di `CONSTRAINTS.md` (CPU 4× nel browser).
- Quiz da rifare (card di Oggi, `07-coda.ts:45`) chiede la scheda una volta per ogni domanda dovuta. 2.000 richieste: 19,4 ms senza
  la copia per versione dei dati, cioè ~78 ms a CPU 4× sui 130 ms di Oggi; 0,8 ms con la copia. Soglia del test: 8 ms.

**Test.**
- `test/archiviounico.mjs`, 17 casi: migrazione, doppia scrittura, stesso id due volte, idempotenza, scrittura per differenze,
  lapide che non rinasce, cambio da rivedere → pronta, migrazione rimandata, voce senza domanda, app vecchia, chunk offline,
  due dispositivi, quiz eliminato, record illeggibile, prestazioni, guardie statiche, più un controllo che riproduce il difetto
  di prima. Sulla base `0407107`: 1/15, passa solo il controllo; ora 17/17; senza la copia per versione 16/17.
- `test/archivio_unico.py`, Chromium a 360 px: migrazione al riavvio, Studio › Quiz creati in app › «Elimina» della domanda sospesa
  (si scrivono solo il contenitore e la lapide), riavvio, Cerca › Domande. Sulla build della base: rosso, la migrazione non crea record.

**Casi limite coperti.**
- Una migrazione rimandata ricontrolla il quiz prima di scriverlo: se nel frattempo si è riallineato non lo riscrive, perché un
  `updatedAt` nuovo farebbe dire al cervello «Il quiz è cambiato».
- Una voce senza domanda in una lista non ferma il salvataggio delle altre.
- `salva` non rifiuta, come `Stato.salva`: una scrittura fallita resta da ritentare, con l'avviso «modifiche non salvate».
- Il modulo del chunk si valuta anche senza `app.js` (test dei chunk), perché legge `ArchivioQuiz` solo quando scrive.

**Comportamenti da sapere.**
- Ripristino di un backup fatto dopo la migrazione: una domanda aggiunta dopo il backup resta, perché i record si uniscono uno
  per uno. Prima spariva con il quiz intero. Un backup fatto prima della migrazione si comporta come prima.
- `dati.json` porta per una versione due copie di ogni domanda (~1,3 KB in più per domanda). Svuotare le liste dei contenitori è il
  passo successivo e si fa solo con l'ok dell'utente.

## 9. Allineamento dopo l'intervento

| Strumento | `file:riga` | Dati | Flusso | Interfaccia |
|---|---|---|---|---|
| Crea quiz: apri, approva, modifica, scrivila tu/elimina | `07-creaquiz.ts:105-172` | ✅ `salvaQuiz` | ✅ | ✅ invariata |
| Crea quiz: avvia, coda, leggero | `07-creaquiz.ts:404-431,583` | ✅ | ✅ | ✅ |
| Cervello di Crea quiz | `su-richiesta/07-cervelloquiz.ts:536-691` | ✅ | ✅ | ✅ |
| Quiz dell'unità dalla coda | `su-richiesta/07-codaquizqualita.ts:190-192` | ✅ | ✅ | ✅ |
| Lotto della coda (runner) | `su-richiesta/07-codaquizrunner.ts:364` | ✅ legge dall'archivio | ✅ | ✅ |
| Sessione di Studia ora | `su-richiesta/07-sessionestudioui.ts:79` | ✅ prima leggeva `qc.domande` grezzo | ✅ | ✅ |
| Quiz da rifare | `07-quizrifare.ts:18,41` | ✅ facciata e indice | ✅ | ✅ |
| Quiz creati: elenco, Esporta, Rinomina, Elimina | `su-richiesta/07-crea.ts:72-79` | ✅ Elimina toglie anche le domande | ✅ | ✅ |
| Cerca › Domande | `su-richiesta/07-archivioquizcerca.ts:76` | ✅ | ✅ | ✅ |
| Biblioteca › elementi salvati | `su-richiesta/07-bibliotecaui.ts:246` | ✅ apre con `CreaQuiz.apri`, che riempie | ✅ | ✅ |
| Quiz del piano (voce) | `su-richiesta/07-quizpiano.ts:89` | ✅ 13/12: `uid` da `ArchivioQuiz.uidDi`, un solo punto (anche in `07-archivioquizscrivi.ts`) | ✅ | ✅ |
| Quiz per livello (U-082, resto) | `su-richiesta/07-quizpiano.ts` (`perLivello`) | ✅ 13/12: fascia del livello + misto + ripiego, livello = `Neuro.bloom` = `bloomLevel` del record | ✅ | ✅ |
| Pacchetti, modifiche, proposte AI | `07-dominio.ts:87`; `07-quizapp.ts:24`; `07-aigen.ts:11` | 🟡 fuori dall'ambito A (scelta dell'utente), dietro la facciata | ✅ | ✅ |
