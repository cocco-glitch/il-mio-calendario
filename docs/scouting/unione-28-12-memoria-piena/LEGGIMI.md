# Unione del 28/12: memoria piena, la chat cede il posto e la frase resta

`segnalaPiena` (`src/01-util.ts`) è stata cambiata su due rami. Nell'unione servono **tutte e due** le parti, in quest'ordine: la riga che toglie `imc-chat` (layout nuovo), poi le due righe con `mod` e la frase «Non chiudere l'app. Libera spazio e torna qui: si salvano da sole.» (uscita 3).

## La prova
`w17.patch` aggiunge il blocco W17 a `test/chat_wind.py` di e02a7c0e: `git apply docs/scouting/unione-28-12-memoria-piena/w17.patch`. Va messa **nel commit dell'unione**: sul layout nuovo da solo è rossa, perché lì la frase non c'è.

| Build | W17 |
|---|---|
| Unione con tutte e due le parti (e02a7c0e + f75f18ae + R62) | verde, 6 giri interi su 6 |
| Senza la riga della chat | rossa: «le chat hanno ceduto il posto» |
| Senza la frase | rossa: «la frase dice di non chiudere l'app» |

## Su un disco pieno vero
W17 simula l'errore, e lì la cancellazione riesce sempre. Con `disco_vero.py` (tmpfs da 60 MB, Chromium 159, 12 chat):

| Spazio libero | Modifica | Le chat | La frase | La modifica |
|---|---|---|---|---|
| 0 byte | 300 byte, 30 KB, 1 MB | **restano, 38 su 38** | compare 38 su 38 | in attesa; si salva liberando spazio, 38 su 38 |
| 300 KB | 7 MB | cedono il posto, 8 su 8 | compare 8 su 8 | si salva senza liberare altro, 8 su 8 |
| 300 KB | 1 MB | restano | non serve | si salva subito, 8 su 8 |
| 2 MB | 7 MB | restano | non serve | si salva subito, 8 su 8 |

A 0 byte la cancellazione cade in circa 3-10 ms con `QuotaExceededError` («Encountered full disk while opening backing store»): il browser non riesce ad aprire l'archivio nemmeno per cancellarlo. Nessun dato perso e nessun avviso falso: le chat ci sono ancora e l'app non dice di averle cancellate. Ma lì il loro sacrificio non aiuta: conta la frase.

Non provato: se con 300 KB liberi la modifica da 7 MB si salvi proprio grazie alle chat tolte (manca il confronto senza quella riga); WebKit, telefoni veri.
