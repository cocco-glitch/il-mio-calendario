# Simulazione — studente nuovo, manuale di 418 pagine e programma d'esame (04/12/2026, v0.72.0)

## Scenario
- **Chi**: studente di Medicina al primo avvio, come **ospite** (non proprietario): app vuota, nessuna materia, nessun corso, nessun piano.
- **Fonti inventate** (generate da `studente-fisiologia/gen_libro.py`):
  - «Fisiologia umana.pdf»: 418 pagine PDF, 12 capitoli e 48 argomenti.
  - Indice alle pagine PDF 5–8, con puntini di guida e titoli lunghi che vanno a capo.
  - Numero stampato nella testatina, senza etichette di pagina; scarto **+12** (p. 1 del libro = p. 13 del PDF).
  - Contenuto fino a p. 398; poi Bibliografia e Indice analitico.
- **Programma** (`programma.txt`): syllabus universitario a moduli.
  - Il programma include **31** dei 48 argomenti.
  - Esclude in modo esplicito digerente, endocrinologia, metabolismo e riproduzione.
  - Esclude per omissione 3.1 e 3.5.
- **Percorso**: Biblioteca → aggiungo il PDF → Estrai indice → «＋ Crea piano» → «Parto dall'indice del libro» con il programma incollato → quiz sulla prima unità → svolgo 5 domande → quiz dall'indice su «Elettrocardiogramma».
- **Servizi simulati**:
  - AI (generatore e revisore) con risposte finte che citano frasi vere delle pagine inviate.
  - pdf.js da una copia locale, perché il CDN è bloccato nel contenitore.
  - Drive non usato.
- **Esecuzione**: Chromium (Playwright), schermo 390×844 con tocco, origine `studente.localhost`. È un contesto sicuro ma non locale per l'app, quindi lo studente risulta ospite.
- **Misure**:
  - Tempo macchina per passo.
  - Tocchi, caratteri scritti, decisioni.
  - **Tempo umano stimato con KLM adattato al telefono** [stima, non misurato su persone]: tocco 1,0 s, decisione 1,35 s, carattere 0,35 s, scelta file 6 s, incolla 2,5 s, lettura 0,25 s per riga.

## Risultato in breve
| | Prima delle correzioni | Dopo |
|---|---|---|
| Errori | **5** + 1 da valutare | **0** + 1 da valutare (3.1) |
| Indice letto | 48/48 argomenti, pagine esatte, scarto +12 ✅ | invariato ✅ |
| Unità del piano in programma | 36 unità: 4 fuori programma incluse, 1 titolo troncato | **32 unità**: 31 vere + 3.1 (discutibile) |
| Tocchi totali | 53 | **42** |
| Tempo umano (KLM), percorso completo | ~142 s | **~121 s** |
| Tempo macchina, senza attese AI | ~70 s | ~68 s (di cui 51 s per svolgere il quiz, attese di animazione comprese) |

Tempo umano per passo, dopo le correzioni:

| Passo | Tocchi | Caratteri | Umano (KLM) | Macchina |
|---|---|---|---|---|
| 0. Primo avvio | 0 | 0 | 2,5 s | 1,0 s |
| 1. Libro nella Biblioteca (materia scritta nel foglio) | 4 | 10 | 21,8 s | 1,3 s |
| 2. Estrai indice | 3 | 0 | 10,8 s | 0,4 s |
| 3. Crea piano dal libro + programma incollato + data | 7 | 10 | 22,9 s | 2,4 s |
| 4. Quiz sulla 1ª unità (Automatica → Genera) | 3 | 0 | 11,1 s | 9,3 s (AI simulata) |
| 5. Svolgo 5 domande (certezza + risposta + avanti) | 19 | 0 | 36,0 s | 51,3 s |
| 6. Quiz dall'indice: Crea → Quiz → libro → cerca «elettrocardio» | 6 | 13 | 15,9 s | 2,0 s |
| **Totale** | **42** | **33** | **≈ 2 min** | 68 s |

**Facilità**:
- Dal nulla al piano completo servono **14 tocchi e 20 caratteri, ≈ 56 s** di interazione (passi 0–3), più la lettura delle schermate.
- Un quiz per unità costa **3 tocchi, ≈ 11 s**, più l'attesa dell'AI.
- Con 32 unità: 96 tocchi, ≈ 6 min di interazione in tutto, distribuiti nelle settimane.
- Con un'AI vera, l'attesa per quiz è **sconosciuta**: qui l'AI era simulata (6,5 s).
  - La stima è di 1–3 minuti, 4–23 chiamate da 3–8 s ciascuna [?: da misurare con una chiave vera].

## Errori trovati, analisi e intervento

### E1 — Vicolo cieco in Biblioteca (bloccante) · **corretto**
- **Cosa**: con l'app vuota, «＋ Aggiungi» → «Aggiungi materiali» mostrava «Prima aggiungi una materia in Studio» con i due pulsanti disattivati. In Studio non c'è «nuova materia»: c'è «+ Nuovo corso di studio». Lo studente doveva capire da solo che un corso crea la materia: almeno 9 tocchi in più e 2 cambi di scheda.
- **Causa**: `07-bibliotecapagina.ts:70-83`. Il selettore della materia era un `selettore` semplice, senza la voce «nuova».
- **Intervento** (collegare): ora si usa lo **stesso** `campoMateria` di Crea quiz e del piano. Con l'elenco vuoto è un campo di testo («Nome della materia o dell'esame»), che crea la materia con `materiaPerNome`. Un solo selettore di materia in tutta l'app, come vuole la regola di allineamento.
- **Effetto misurato**: il passo 1 passa da 13 a 4 tocchi e da ~41 s a ~22 s.
- **Test**: `test/mappa_pagine.py` §6.

### E2 — Il programma includeva gli argomenti esclusi · **corretto**
- **Cosa**: la riga «Esclusi dal programma di questo modulo: apparato digerente, endocrinologia, metabolismo e riproduzione» era letta come un elenco di argomenti **da tenere**. Nel piano entravano 10.1 «Principi di endocrinologia», 10.5 «Pancreas endocrino», 12.1 e 12.2 «Apparato riproduttivo…». Tagliate 12 unità invece di 17.
- **Causa**: `07-programmapiano.ts` non conosceva le formule di esclusione. In più l'abbinamento accetta 1 radice su 2: la sola parola «apparato» basta a tenere «Apparato riproduttivo».
- **Intervento** (aggiornare):
  - Le righe che iniziano con «Esclus…», «Non fanno parte…», «tranne», «eccetto», «excluded», «except…» diventano `esclusi`.
  - Un'unità che abbina un escluso esce, a meno che un argomento in programma la descriva con più radici in comune.
  - Costo: +0,2 KB gzip (`piano-programma.js` 2,4/3 KB).
- **Test**: suite Node, nuovo caso «A3 (simulazione studente)».
- **Resta da valutare**:
  - 3.1 «Organizzazione del sistema nervoso»: la verità di prova la esclude, ma il programma dice «sistema nervoso autonomo». Un docente la considererebbe un'introduzione in programma: per me il comportamento attuale è accettabile.
  - Un capitolo escluso per numero («Esclusi: cap. 9») non è ancora gestito. Proposta: stessa regola applicata a `capitoli`, circa 3 righe.

### E3 — Titolo dell'unità troncato a 60 caratteri · **corretto**
- **Cosa**: «4.2 Accoppiamento eccitazione-contrazione nel muscolo scheletrico» diventava «…muscolo scheletric». Il titolo non corrispondeva più alla voce dell'indice: il ritorno «Automatica» per titolo e le statistiche per argomento perdono il collegamento.
- **Causa**: `.slice(0, 60)` in `07-pianificatore.ts:301` e in `07-mappapiano.ts:163`.
- **Intervento**: il limite sale a 120 caratteri, lo stesso del programma. Sullo schermo il testo va a capo da sé.
- **Test**: `mappa_pagine.py` §6.

### E4 — Messaggio «Piano creato» fuorviante · **corretto**
- **Cosa**: il messaggio diceva «indice a pag. 1 del PDF, scarto non stimabile (pagine stampate), 60 voci», mentre l'indice era a pp. 5–8, lo scarto +12 e gli argomenti 48. Lo studente avrebbe pensato che le pagine fossero sbagliate.
- **Causa**: il messaggio descriveva la fonte **sintetica** costruita dall'indice della Biblioteca, che è una sola pagina, come se fosse un PDF letto.
- **Intervento** (collegare): la fonte sintetica porta con sé `bib: {voci, scarto}`. Il messaggio ora dice «indice della Biblioteca, 48 argomenti, pagine del PDF = pagine del libro +12».
- **Test**: `mappa_pagine.py` §6.

### E5 — Dopo «Crea» il piano non si vedeva · **corretto**
- **Cosa**: il wizard si chiudeva e Studio restava su «Corsi → Primi passi», con «1. Crea un corso» in vista. Il piano appena creato stava in un'altra scheda e lo studente doveva cercarlo.
- **Causa**: `07-pianiai.ts:200` faceva solo `disegna()`. Il generatore classico (`07-generatore.ts:267`) invece apre Studio → Piano.
- **Intervento** (allineare): stesso comportamento del generatore, si apre il piano nuovo.
- **Test**: `quiz_piano.py`.

## Attriti (non bloccanti) — proposte da confermare
| # | Attrito | Proposta | Costo stimato |
|---|---|---|---|
| A1 | Le guide «Inizia in 3 passi» (Oggi, `08-viste.ts:174`) e «Primi passi» (Studio) partono da **«Crea un corso»** e non nominano Biblioteca e libro. Sono due guide quasi uguali. | **Rigenerare** come una sola guida: 1. «Aggiungi il libro» (Biblioteca) · 2. «Crea il piano» (dal libro e dal programma) · 3. «Studia ora». «Nuovo corso» va in secondo piano. | ~25 righe, 1 test |
| A2 | Dalla scheda del libro in Biblioteca **non c'è «Quiz»**. Il percorso è Crea → Quiz → libro → «Dall'indice» → cerca → tocca: 6 tocchi e 13 caratteri, ~16 s. | **Collegare**: nella scheda «Indice» del libro, un tocco su una voce apre la conferma del quiz su quelle pagine (`QuizPiano` già pronto): 2 tocchi, ~5 s. Il tetto di `biblioteca-pagina.js` però non lo permette: vedi A5. | ~10 righe + spostamento in un chunk |
| A3 | Durante il quiz la pillola «8 pronte · 4 da rivedere (11 scartate) — Apri» **copre l'opzione C**. | **Ottimizzare**: con un quiz aperto la pillola si nasconde, oppure sale sopra la barra dei pulsanti. | ~5 righe |
| A4 | **Costo AI per un quiz**: 23 chiamate (11 di generazione, 7 di revisione, 5 di revisione delle correzioni) e ~200.000 caratteri inviati (≈ 50.000 token) per 12 domande. Il numero è gonfiato dall'AI simulata, che scrive domande quasi uguali e quindi scartate e rigenerate; con un'AI vera è da misurare. | **Ottimizzare**: (a) le rigenerazioni inviano solo le pagine citate, non tutte e 6; (b) tetto di chiamate per quiz visibile prima di «Genera» («≈ N chiamate»). | da misurare prima con una chiave vera |
| A5 | **Margine dei tetti quasi a zero**: `biblioteca-pagina.js` 8.188/8.192 B, `biblioteca.js` 4.043/4.096 B, `app.js` 310.681/313.344 B. La prossima modifica alla Biblioteca supera il tetto. | **Rigenerare la divisione**: spostare «Aggiungi materiali» e il cestino in un chunk `biblioteca-aggiungi.js`, caricato al tocco. Libera ~1,5 KB. I tetti **non** si alzano. | ~30 min |
| A6 | Con la fonte dall'indice della Biblioteca, l'**ultima unità del libro** non ha una fine del contenuto e arriva all'ultima pagina del PDF, Bibliografia compresa. Non misurato qui perché il cap. 12 è fuori programma; trovato leggendo il codice. | **Collegare**: salvare `fineContenuto` sul libro all'estrazione dell'indice (la lettura del PDF la trova già) e usarla nella fonte sintetica. | ~8 righe |

Note che **non** sono errori:
- Le 11 domande «scartate» sono un effetto dell'AI simulata: le domande finte si somigliano tra loro (Jaccard ≥ 0,6), quindi `controlla` le scarta come quasi uguali. È il comportamento giusto.
- Le 4 «da rivedere» dipendono dal revisore finto, che risponde con una lettera ai completamenti.
- Sulla stessa domanda finta i controlli locali danno 0 problemi.
- Il passo di certezza (1–3) prima di ogni risposta costa 1 tocco a domanda. Lo tengo: serve alla metacognizione e all'effetto di ipercorrezione [B].

## Come ripeterla
```bash
python3 docs/simulazioni/studente-fisiologia/gen_libro.py <cartella>          # PDF, programma.txt, verita.json
python3 docs/simulazioni/studente-fisiologia/studente.py "$PWD" <cartella> <uscita>   # serve dist/ già costruita
```
Le schermate di ogni passo finiscono nella cartella di uscita.
