# N59 · Dentro il lettore, la lezione e la fine del quiz

25/12/2026. Letto dal codice di `main` f06d58c0, una passata sola, senza aprire l'app: i numeri di riga valgono per quel commit. I file stanno in `src/su-richiesta/` salvo dove indicato. Sono i comandi scritti nel codice, non quelli visti sullo schermo. Restano fuori l'interno del quiz mentre si risponde e i fogli (evento, appunto, mappa).

## Lettore PDF

| Comando | Dove | Oggi |
|---|---|---|
| Chiudi | `src/07-studio.ts:384` | in alto, uguale in tutti i visori |
| Pagina precedente, successiva | `07-lettore.ts:166` | barra; anche frecce e Pag su/giù |
| Indice, Cerca nel PDF, Vai a pagina…, Ingrandisci, Schermo intero, Leggi con l’OCR, Lezione con Wind | `07-lettore.ts:168` | dentro ⋯, **7 voci** |
| Pannello laterale: voci dell'indice, campo di ricerca, risultati, chiudi | `07-lettore.ts:127` | si apre da Indice e Cerca |
| «Dall’inizio» | `07-lettore.ts:191` | nell'avviso «Riprendi da pagina…» |
| Wind: tocco = chat; tenuto premuto = Scrivi, Detta, Lezione da qui, Quiz su più pagine, Flashcard da questa pagina, Come si usa | `07-mascotte.ts:268` | tasto di Wind |

- Schermo intero non c'è su iPhone. OCR c'è solo con la pagina sulla tela.
- **Doppione:** «Lezione con Wind» sta in ⋯ e nel menu di Wind.

## Lezione

| Comando | Dove | Oggi |
|---|---|---|
| Wind, campo «Chiedi a Wind…», Chiedi | `07-chiedilezione.ts:228` | barra in cima, **provvisoria** |
| Ascolta; tenuto premuto: voce, evidenziazione (iPhone e iPad), velocità | `07-lezionevoce.ts:51`, `src/07-sezionispiegazione.ts:169` | barra in cima, **provvisoria**: il tasto audio sta per passare in alto a destra |
| Paragrafo prima, Pausa / Riprendi / Riascolta, Paragrafo dopo, Velocità, traccia dei paragrafi | `07-lezionevoce.ts:53` | solo a voce accesa, **provvisori** |
| Livello: Semplice, Medio, Dettagliato | `07-lezione.ts:541` | sotto la barra |
| Indietro, Avanti / Fine | `07-lezione.ts:387` | in fondo |
| Linguette delle pagine, nomi delle figure (aprono la figura) | `07-lezione.ts:362`, `:399` | nel testo |
| C’è un errore? → Salva la correzione, Lascia com’è | `07-lezione.ts:390`, `07-correggi.ts:274` | accanto alle fonti, solo in Claude |
| Verifica: risposte, Controlla, Ci sono / Mi manca qualcosa, Rispiegamelo, «ripassa prima» | `07-lezione.ts:446`–`:507` | dopo il testo |
| Risposta di Wind: Riprendi dal paragrafo, Negli appunti, Flashcard, Annulla | `07-chiedilezione.ts:243` | nel riquadro della risposta |
| Dopo «Fine»: Ripresi dai tuoi errori | `07-ripresi.ts:100` | foglio |
| Dopo «Fine», dal piano: Richiamo → Confronta, Salva negli Appunti | `07-lezione.ts` (`dalPiano`), `07-richiamo.ts:42` | avviso, poi foglio |

- «Prova di nuovo» compare solo quando qualcosa non riesce.
- Nell'app fuori da Claude le lezioni si riaprono, non si creano.

## Fine del quiz

| Comando | Dove | Oggi |
|---|---|---|
| Da rivedere: una voce che si apre per errore | `07-risultatoquiz.ts:19` | elenco |
| Consolida: Flashcard mirate, Blocco note, Entrambi, Lascia decidere all'app | `07-finequizui.ts:162` | riquadro |
| Dopo la scelta: Ripassale ora, Apri il blocco note, altri 5 modelli di appunti | `07-finequizui.ts:98` | al posto del riquadro |
| Esporta: Errori, Illusioni, Bloom ≥ 3 | `07-risultatoquiz.ts:22` | fila di pulsanti |
| Rifai solo gli errori, Rifai tutto (o Numeri nuovi) | `07-risultatoquiz.ts:25` | in fondo |
| Nuova combinazione | `07-risultatoquiz.ts:50` | solo dopo un quiz misto in modalità esame |
| Aggiungi una domanda, Ripristina le nascoste | `07-risultatoquiz.ts:26` | in fondo |

**Troppi insieme.** Dopo un quiz con errori si vedono fino a 11 pulsanti (4 di Consolida, 3 di Esporta, 2 di Rifai, Aggiungi, Ripristina), oltre agli errori da aprire. La regola del progetto ne ammette 5 dello stesso livello.

## Proposta per i rami (già nella bozza)

| Pezzo | Rami |
|---|---|
| Leggi | Spostati, Cerca nel PDF, Guarda meglio, Leggi la scansione, Crea da qui, Chiedi a Wind |
| Lezione | Ascolta, Livello, Chiedi a Wind, Pagine e figure, Verifica, C’è un errore?, Alla fine |
| Fine del quiz | **Rifai gli errori** (principale), Da rivedere, Consolida, Rifai o cambia, Domande |

- **Che cosa si unisce:** «Lezione con Wind» resta una volta sola, in «Crea da qui». I tre pulsanti di Esporta diventano una voce.
- Per lettore e lezione i rami dicono **dove trovare** le cose. Mentre si legge o si ascolta, i comandi devono restare sotto il dito: una mappa lì darebbe fastidio.
- La parte dell'audio va riletta quando la barra nuova è su `main`.
