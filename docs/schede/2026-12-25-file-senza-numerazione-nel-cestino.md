# 6g.1.x5 · Libro con più file senza numerazione, uno nel cestino

**Il difetto.** Un libro con «Uno.pdf» e «Due.pdf» (10 pagine l'uno, nessun «parte dal p. N») numera i file in fila: Uno 1–10, Due 11–20 (`inFila`, `src/07-appunti.ts`). Se Uno va nel cestino, Due diventa 1–10, e tutto ciò che conosce solo il numero di pagina del libro si sposta senza avviso.

**Misura** (25/12, Chromium, record nel formato di oggi; `p2:3-5` = pagine 3–5 del file Due):

| Che cosa | Oggi | Uno nel cestino | Uno rimesso | Due nel cestino |
|---|---|---|---|---|
| Piano dall'indice, pp. 3–5 | p1:3-5 | **p2:3-5** | p1:3-5 | p1:3-5 |
| Piano dall'indice, pp. 13–15 | p2:3-5 | **p2:13-15** | p2:3-5 | **p1:13-15** |
| Piano nato dal PDF Due, pp. 3–5 | p2:3-5 | p2:3-5 | p2:3-5 | p2:3-5 |
| Lezione che ricorda il file | p2:3-4 | p2:3-4 | p2:3-4 | non c'è |
| Lezione di prima del 23/12, senza file, pp. 3–4 | p1:3-4 | **p2:3-4** | p1:3-4 | p1:3-4 |
| Pagina 13 del libro | p2:3 | **p2:13** | p2:3 | **p1:13** |
| Quiz su un capitolo, pp. 13–14 | p2:3-4 | nessuna | p2:3-4 | nessuna |

In grassetto ciò che è sbagliato. Rimettere il file riporta tutto com'era: nessun dato si rovina. I segnalibri e le letture salvano nome del file e pagina nel file (`file#pagina`, letto nel codice, non provato): non dipendono dalla fila.

**Cura A, il file nel cestino tiene il suo posto nella fila.** Circa 4 righe in `inFila`. Sconsigliata: chi butta «Libro vecchio.pdf» e aggiunge «Libro nuovo.pdf» oggi legge il nuovo da pagina 1, ed è giusto. Con questa cura il vecchio terrebbe le pagine 1–10 e il piano aprirebbe il file nel cestino. Dai dati salvati i due casi non si distinguono.

**Cura B, si scrive il file prima di spostarlo nel cestino.** Quando un file va nel cestino, le unità dei piani nati dall'indice prendono il file vero e le sue pagine, e le lezioni senza file prendono la fila di quel momento. Non rinumera niente e il caso «vecchio e nuovo» resta giusto solo se si chiede allo studente quale dei due vale. Tocca record dei piani e delle lezioni, sincronizzazione e «Rimetti»: stima oltre 15 righe, più le prove su due dispositivi.

**Proposta.** Cura B dopo l'11/01, con la domanda allo studente. Fino ad allora il rimedio è rimettere il file dal cestino.
