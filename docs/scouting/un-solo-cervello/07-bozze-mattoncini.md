# N59 · La mappa che si scompone

25/12/2026. Che cosa ha chiesto l'utente, in tre passi:
1. da 3 a 5 riquadri per ogni voce della barra, uno principale, che si scompongono dal grande al piccolo, con la tonalità del prototipo principale;
2. dentro ci devono stare **tutte le funzioni dell'app**, compattate in pochi tasti;
3. il tratto principale è la **ramificazione a mo' di mappa concettuale** della prima bozza.

Si prova in `prototipo/scomponi.html`. Le tre bozze colorate (Muro, Incastro, Grandi) sono scartate: commit 99bde6d5. La versione a soli blocchi, senza rami: commit f440bc78.

## Regole del disegno

1. Ogni schermata è un **tronco** scuro, che dice a che punto sei, con i suoi **rami**. Uno solo è grande: quello da usare adesso.
2. Due disegni soli. **A due lati** per scegliere (piano, argomento, materiali, impostazioni). **In fila** per le cose che hanno un ordine (ore, giorni, argomenti di un blocco): è il disegno della prima bozza.
3. Toccando un ramo, quello diventa il tronco. Gli antenati restano in alto, legati dalla linea, e si toccano per tornare.
4. Il ramo prende il colore della materia. Tratteggiato vuol dire che manca o è rimasto indietro.
5. Da 3 a 5 blocchi nella prima schermata di ogni area, al massimo 6 nelle scelte più in basso (6 anche nell'ingranaggio).
6. Tenendo premuto un blocco si vedono i suoi rami senza entrarci. È una scorciatoia, mai l'unica via.
7. I comandi rari stanno in un foglio in fondo al ramo, coi nomi dell'app; quelli pericolosi per ultimi e in rosso.

## I rami

| Area | Primo livello (il primo è il principale) | Dentro |
|---|---|---|
| Home | Adesso, Oggi, Esame, Rimaste indietro | giornata con sonno e chiusura; simulazione, appelli, modalità esame, com'è andato |
| Calendario | Settimana, Oggi, Domani, Mese, Da fare | vista a ore, agenda, vai a una data |
| Studio | Piano, Materie, Ripassa, Materiali, Crea | come vai, cambia il piano; da rifare, su misura, mazzi; appunti e mappe, quiz, lezioni, archivio; avanzate |
| Biblioteca | Riprendi, una per cartella, Elenchi | leggi, argomenti, indice, mappa, crea da qui, gestisci |
| Wind | Chiedi, due chat recenti, Tutte le chat, Il tuo Wind | aspetto, carattere, voce |
| Ingranaggio | Come si usa, Aspetto, Studio, AI e chiavi, Avvisi, Dati e copie | tutte le impostazioni |

Con più di tre cartelle la Biblioteca le raccoglie in un blocco «Cartelle».

## Quanto è completo

- Le 39 funzioni di `01-mappa-comandi.md` che chiedono un posto ce l'hanno tutte (le altre 2, dentro i quiz e dentro i fogli, non cambiano). Più 13 nominate solo dalla guida dell'app (ripara indice, modalità esame, dispositivi…). L'elenco è `COP` in `prototipo/funzioni.js`.
- `prova-scomponi.js` ci arriva solo toccando, partendo dalla barra: al massimo 4 tocchi.
- `prova-nomi.js` confronta i singoli nomi. È un confronto a parole, quindi grossolano: segnala anche i comandi che hanno solo cambiato nome (Progressi → Come vai, Inbox → Senza data, Usato da → Argomenti, Animazioni → Movimento).
- «Ha un posto» non vuol dire «funziona»: nel prototipo molti comandi in fondo ai rami si fermano con un avviso.
- Lettore PDF, lezione e fine del quiz: inventario in `09-dentro-lettore-lezione-quiz.md`, rami aggiunti. Fine del quiz e lezione stanno a 5 tocchi.
- Fuori dal conto: i comandi mentre si risponde a un quiz e dentro i fogli, che non cambiano.

## Rispetto alle scelte già fatte

Tornano la giornata a rami e gli argomenti in fila, come l'utente aveva deciso. Restano cinque voci nella barra, l'anello verde con la spunta, gli appunti dentro Studio, la chat di Wind. Cambia una cosa: l'aspetto e il carattere di Wind passano dalle impostazioni all'area Wind.

## Prima della prova con le persone

Se si sceglie questa versione, i tocchi minimi in `05-prova-compiti.md` vanno ricontati prima di cominciare.
