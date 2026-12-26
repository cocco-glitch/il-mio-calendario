# Drive muto (6g.1.be): che cosa si prova, scritto prima del codice

25/12/2026, C. Elenco concordato con D, soluzione approvata da B. Uscita prevista: 27/12.

## Il guasto, misurato sul codice di prima
Una richiesta a Google senza tempo massimo, se Drive non risponde, resta appesa per sempre (`06-drive.ts`, `firma`).
Il limite di 45 s c'è solo per le richieste senza corpo e senza `alt=media`.
- Sincronizzazione normale, scaricamento di `dati.json` muto: ferma oltre 900 s, 0 avvisi, 0 richieste nuove anche con «Sincronizza ora». Ricaricando parte tutto, niente perso.
- «Esci e cancella», muto dopo la sincronizzazione: con 1 o 4 PDF ferma oltre 1.000 s; con una registrazione oltre 560 s (D).
- Muto dall'inizio: 45 s, poi «Rete assente o Google non raggiungibile. Non cancello nulla.»

## La soluzione
1. Corpo di testo fino a 64 KB: 45 s. Vuole almeno 1,4 KB/s in salita: sotto, un invio vivo si interrompe. Escluso «crea calendario» su Google, che rifatto ne creerebbe un altro.
2. Scaricamenti di testo, file ed esportazioni: un battito ogni 10 s, stop dopo 6 di fila senza un byte. Nessun limite alla durata. Una sospensione del telefono vale al massimo un battito.
3. Copia dei PDF in uscita: al primo tempo scaduto si lasciano gli altri PDF e si passa all'audio. Eventi di Google Calendar: ci si ferma, il giro dopo riprende.
4. «Aspetto la copia su Drive…» dopo 2 s anche durante la sincronizzazione e la copia dei PDF.
5. In un commit separato: lo stesso battito per i PDF del lettore (`07-studio.ts`).

## Soglie
0 modifiche perse, 0 doppioni, 0 interruzioni di richieste vive. «Esci e cancella» (deciso con D, tempo misurato dal tocco sul pulsante):
- avviso entro 3 s, visibile finché si aspetta;
- a) muta già la sincronizzazione: motivo a schermo entro 90 s e ci si ferma lì, senza provare audio e PDF. I dati restano qui. Attenzione: se una sincronizzazione è già appesa quando si tocca, aspettarla e poi rifarla supera i 90 s;
- b) sincronizzazione riuscita e muto dopo: domanda entro 3 minuti in totale, con registrazione e PDF insieme. Non ci si ferma al primo tempo scaduto: se è bloccata solo la copia dei PDF, l'audio si prova lo stesso;
- ciò che è appena scaduto non si ricomincia, anche se era del giro automatico; la domanda elenca tutto ciò che è solo qui, audio e PDF;
- il tetto vale per le richieste mute: una copia lenta ma viva finisce anche oltre i 3 minuti, con l'avviso a schermo.
Ogni caso almeno una volta coi limiti veri, il resto coi tempi accorciati. Se una soglia non si raggiunge si dicono i numeri prima di spostarla.

## Le prove
| | Guasto | Atteso | Giri |
|---|---|---|---|
| G1 | sync normale, scaricamento di `dati.json` muto | entro 70 s lo dice; la sync dopo riparte e manda tutto | 3 |
| G2 | uscita, muto dopo la sync, 1 e 4 PDF | come le soglie, niente cancellato | 3 |
| G3 | muto a metà scaricamento | come G1, niente JSON a metà unito | 3 |
| G4 | pezzi ogni 50, 58 e 65 s per 10 minuti | 50 e 58 finiscono; 65 si misura e si scrive (il confine è fra 60 e 70 s) | 3 |
| G5 | `dati.json` scritto, risposta persa, modifica nel frattempo | 0 perse, 0 doppioni; intanto l'uscita la conta come non salvata | 30, più 10 sul codice di prima |
| G6 | cartella creata, risposta persa | una cartella sola | 3 |
| G7 | evento Google creato, risposta persa; muto a metà di 50 eventi | un evento solo; ci si ferma al primo, il giro dopo completa | 3 |
| G8 | timer fermi 1 minuto e 1 ora a metà scaricamento | finisce, 0 interruzioni | 3 |
| G9 | due dispositivi, uno muto | l'altro lavora; poi uguali, 0 perse | 30, più 10 sul codice di prima |
| G10 | cambio account con una richiesta di UNO appesa | niente di UNO nel Drive di DUE | 3 |
| G11 | corpo di testo di 63 e 65 KB | il primo ha il limite, il secondo no | 3 |
| G12 | PDF del lettore a pezzi, muto e ripreso | riparte dai pezzi già arrivati | 3 |
| G13 | uscita, muto dall'inizio e muto dopo la prima sync, con e senza registrazione e PDF | le soglie; si scrive quale richiesta resta appesa | 3 |
| G14 | dopo la scadenza, rete tornata, si riprova | esce, tutto su Drive, 0 doppioni | 3 |
| G15 | scaduta, e POI la risposta arriva | 0 doppioni, nessun record vecchio sopra uno nuovo | 30, più 10 sul codice di prima |
| G16 | pagina nascosta, timer a 1 al minuto | finisce o riparte, mai «Rete assente» falsa | 3 |
| G17 | 20 KB/s, `dati.json` da 5 MB | finisce | 3 |
| G18 | 401 a metà attesa | un rinnovo solo, l'attesa non raddoppia | 3 |
| G19 | due finestre, una appesa col lucchetto | l'altra non resta ferma per sempre | 3 |

Con 0 difetti su n prove il limite superiore al 95% è circa 3/n: 30 prove a istanti casuali escludono difetti oltre il 10%, non quelli più rari.
Il caso su un iPhone vero non si può provare qui: sospensione e secondo piano sono simulati fermando o rallentando i timer.

## Limite accettato
Una copia grande che si ammutolisce a metà aspetta il limite del suo caricamento, 120 s più 50 s per MB: con 10 MB oltre 10 minuti, più dei 3 minuti. Il browser non dice quanti byte sono saliti, quindi non si distingue da una copia lenta. L'avviso resta a schermo. Accettato da D e B.

## G20 (6g.1.bn): letture locali fallite
«Non ho potuto leggere» non vale mai «vuoto»: si riprova una volta, poi non si cancella e lo si dice. `test/letture_fallite.py`: tre strade che cancellano, quattro archivi, ogni lettura che fallisce da sola o tutte: 108 casi, 0 cancellazioni. Sul codice di prima: 15 casi con dati cancellati senza domanda.
«Cancella i dati da qui» (senza account) non si ferma: lì la domanda dice già che si perde tutto, ed è la via d'uscita se un archivio è rotto per sempre.

## W1-W4 (6g.1.bn, rilievi di E): vuoto davvero
Se foto, coda quiz, audio o PDF non si svuotavano, l'errore si ingoiava e l'account dopo li trovava: la lezione di UNO finiva nel Drive di DUE. Ora ogni archivio dice se è vuoto davvero.
Se no resta il segno `imc-da-vuotare`, con l'ora e l'impronta di chi usciva: si ritenta alla riapertura e all'accesso, e finché c'è può rientrare solo lui (i residui sono suoi). Senza impronta non entra nessuno. Ciò che nasce dopo quell'ora (lezioni, PDF dei libri nuovi, foto in attesa) non si tocca.
In «Archivio ridotto» resta il segno `imc-svuota`: si finisce quando l'archivio grande si riapre. `test/vuoto_davvero.py`.
Niente vicolo cieco: «Cancella i dati da qui» funziona senza accesso; un archivio IndexedDB che non si apre più si butta intero. Resta un caso solo: la cache dei PDF rotta per sempre, dove servono le impostazioni del browser (cancella i dati del sito).
