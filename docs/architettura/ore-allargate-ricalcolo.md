# N141 — Il ricalcolo perde le ore allargate (numeri, 1/1/2027)

Rimandata a dopo l'11/1: prima decide l'utente. Nessuna cura nel codice. Base: main 2bcf17f7.

## Il difetto
Alla creazione, dal terzo taglio in su («Giornata intera», «Un ripasso», «Senza ripassi», i più importanti, compresso), il piano usa la giornata del profilo, per esempio 8–23. Nei vincoli restano però le fasce scritte dall'utente. «Ricalcola» riparte da quelle e non lo dice. Nato il 23/12 con d2bdfb73 (`oreFisse`).

## Che cosa vede chi crea
Le ore sono scritte solo alla voce 3: «Come sopra, e studi in tutta la giornata del profilo, 08:00–23:00. […]». Le voci 4 e 5 cominciano con «Come sopra». L'avviso dopo la creazione dice «gradino 5», non le ore.

## Numeri
Un piano da 14 argomenti, 12 giorni, fasce 15–19, 4 ore. Minuti in calendario; fra parentesi gli argomenti fuori.

| Taglio | Creato | «Ricalcola» | «Scegli tu» |
|---|---|---|---|
| 3 | 3.970 | 1.860 (0) | 1.900 (4) |
| 4 | 3.670 | 1.860 (0) | 1.825 (3) |
| 5 | 3.510 | 1.860 (0) | 1.915 (2) |
| 6 e 7 | 3.510 | 1.860 (0) | 1.865 (6) |
| Due piani da 7, tagli 3 e 5 | 4.260 | 2.031 (0) | 1.796 (3) |

- **Data d'esame spostata:** le perde, è la stessa finestra.
- **De-load automatico:** non le perde.
- **Fine timer e arretrati:** aprono «Ricalcola»; dal codice le perdono, non provato.
- **«Annulla»** subito dopo rimette il piano identico.

## Come si riconosce un piano da curare
`vincoliAI.gradino` da 3 in su e `oreFisse` assente. Un ricalcolo col taglio scrive `oreFisse`; uno senza toglie il taglio o lo porta a 1. `rev` non basta: il de-load lo alza e tiene le ore allargate. Un piano già ricalcolato con ore scelte a mano non si tocca, fasce diverse per giorno comprese (provato: identico).

## Il prototipo e le sue tre rotture
Una funzione nel motore dà al piano le fasce larghe e, come ore, il suo giorno più pieno; «Ricalcola» la usa all'apertura. Taglio 3: 3.384 minuti con «Ricalcola», 2.975 con «Scegli tu», 0 fuori in tutti i casi. Però:
1. «Annulla» salvava il piano allargato: va copiato l'originale, prima.
2. «Ricalcola» scriveva 10,5 ore e ne usava 7: l'intensità va alzata con le ore, e detto.
3. Con due piani contava il giorno più pieno di uno solo: va sommato lo stesso giorno di tutti.

Peso del prototipo incompleto: `motore-piano.js` +92 byte (tetto lontano 86), `ricalcola.js` +11, 4 oltre il tetto. Con le correzioni altri 40–80 byte, stimati.

## Prova rossa, a parole
Si creano piani coi tagli 3, 4, 5, 6 e 7, e due piani insieme, con fasce 15–19 e 4 ore.
- All'apertura di «Ricalcola» le ore che il piano usava si vedono. Oggi: 4 ore, 15–19, e basta.
- Scelte quelle, «Conferma» non lascia fuori argomenti che prima c'erano, e il giorno più pieno non supera le ore mostrate.
- «Annulla» rimette ogni piano identico.
- Un piano con ore scelte a mano, anche diverse per giorno, dà campi e minuti identici a oggi.
- Il de-load resta com'è.

## Da decidere con l'utente
Se proporre giornate da 10 ore a chi ne aveva scritte 4. Il coordinamento propone di mostrarle come scelta, non come partenza.
