# N59 · Blocchi che si scompongono

25/12/2026. Che cosa ha chiesto l'utente: da 3 a 5 riquadri per ogni voce della barra, uno principale; toccandone uno si scompone, dal grande al piccolo (piano → oggi → argomento → materiali → crea o studia); il più intuitivo possibile, elegante, con la tonalità del prototipo principale.

Si prova in `prototipo/scomponi.html`. Le tre bozze precedenti (Muro, Incastro, Grandi) sono scartate: avevano letto «mattoncini» come uno stile. Restano nella storia di Git, commit 99bde6d5.

## Regole del disegno

1. Ogni area mostra da 3 a 5 blocchi, uno solo grande: quello da usare adesso. Più in basso al massimo 8.
2. Un blocco dice sempre il suo stato, così spesso non serve aprirlo.
3. Toccarlo lo apre nei suoi pezzi, che nascono dal punto toccato (280 ms, fermi con «riduci movimento»).
4. Dal secondo livello in poi il percorso è scritto in alto e ogni passo si tocca. Indietro sale di un livello.
5. Il blocco grande ha il pulsante per agire subito: non si è obbligati a scendere fino in fondo.
6. Tratteggiato vuol dire che manca o è rimasto indietro; bordo sottile con spunta verde vuol dire fatto.

## I livelli

| Area | Blocchi (il primo è il principale) | Si apre in |
|---|---|---|
| Home | Adesso, Oggi, Esame, Rimaste indietro | argomento, giornata, piano, ritardi |
| Calendario | Settimana, Oggi, Domani, Mese, Da fare | giorni → cose del giorno → argomento |
| Studio | Piano, Materie, Da rifare, Crea | Oggi, Prossimi giorni, Indietro, Come vai, Cambia il piano → argomento → Lezione, Quiz, Flashcard, Appunti e mappa, Libri → crea, rifai, leggi |
| Biblioteca | Riprendi, una per cartella, Aggiungi | libri → leggi, argomenti, mappa, piano, prepara |
| Wind | Chiedi a Wind, le chat recenti | chat |

## Che cosa cambia rispetto a scelte già fatte dall'utente

- La giornata non è più ad albero: è a blocchi.
- Gli argomenti di un blocco non sono più una lista a gruppi: sono blocchi, i fatti in fondo.
- Restano: cinque voci nella barra, anello verde con la spunta, appunti dentro Studio, chat di Wind.

## Punto debole

Arrivare al quiz di un argomento passando dal piano costa 5 tocchi dalla barra. Lo stesso argomento si apre in 2 dalla riga con l'ora nel blocco del piano, quindi il quiz in 3. Con più di 5 cartelle in Biblioteca la prima schermata supera i 5 blocchi: nell'app vera servirà un blocco «Tutte le cartelle».

Prova: `node prova-scomponi.js` (416 percorsi aperti, misure in 4 formati).
