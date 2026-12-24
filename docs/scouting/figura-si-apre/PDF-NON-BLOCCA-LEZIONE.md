# La lezione non dipende dalle figure né da un Drive muto (voce 4.1.d)

`pdf-non-blocca-lezione.patch` contiene solo queste correzioni, senza le figure che si aprono con la voce. Base: `91bee8f2`.
Sostituisce la versione di `04e3b41b`, che perdeva le figure lente con la voce accesa (trovato da D).

**Applicarla**, dalla radice del repo, su un ramo che contiene `91bee8f2`:

    git fetch origin claude/focused-dirac-bozn5q
    git show origin/claude/focused-dirac-bozn5q:docs/scouting/figura-si-apre/pdf-non-blocca-lezione.patch | git am -3

**Che cosa corregge** (tutto nell'app in Claude, già online):
- blocco del PDF rifiutato o senza risposta: la spiegazione parte lo stesso; 15 s dove c'è una figura con didascalia, 2 s dove non c'è;
- figure in ritardo: mai scartate, mai inserite mentre la voce parla; entrano alla prima pausa, a fine lettura o con «Mostra»;
- testo del libro non salvato e Drive muto: errore dopo 60 s circa, con la causa giusta, e «Prova di nuovo» che richiede davvero;
- Wind nel lettore: la domanda parte dopo 15 s anche se la figura della pagina non arriva;
- dopo un blocco fallito basta riaprire la lezione, senza riavviare l'app.

**Provare:** `python test/lezione_figure_lente.py`, `lezione_figure_voce.py` e `lezione_rete_lenta.py` (circa 1 minuto l'uno), poi la suite.

**Conflitti probabili:** `test/tutti.sh` (elenco dei test), `NOVITA` in `07-aiuti.ts` (si tengono tutte e due le parti, al massimo 12 righe),
`07-lezionevoce.ts` con la testa di F (qui si aggiunge solo l'attesa delle miniature, al massimo 2 s, prima di leggere).

**Rete lenta e blocco perso.** Regola: uno scarico sano deve sempre poter finire. Nessuno si ferma né si dimentica prima che uno arrivi; arrivato uno, gli altri si
annullano. «Prova di nuovo» si riattacca a quello in arrivo; il secondo parte a 135 s o quando il primo fallisce, il terzo e ultimo a 12 minuti. Un blocco arrivato
quando nessuno lo aspettava resta 5 minuti per il prossimo tocco. Dopo 5 minuti l'errore dice come uscirne.

Banco `test/scarichi_lenti.mjs`: vere funzioni, orologio finto, banda divisa in parti uguali, un tocco 5 s dopo ogni errore.

| Blocco da solo | 30 s | 96 s | 190 s | 200 s | 240 s | 280 s | 400 s | 600 s | uno perso | due persi |
|---|---|---|---|---|---|---|---|---|---|---|
| Prima (`61b76480`) | 30 | 102 | 290 | mai | mai | mai | mai | mai | 120 | 345 |
| Ora | 30 | 96 | 245 | 265 | 345 | 425 | 665 | 1.238 | 165 | 750 |

I due casi persi hanno poi un blocco da 30 s. In 288 combinazioni di durata, ritardo del tocco e tipo di rete il caso peggiore è 2,08 volte lo scarico da solo.

**Perché 135 s e non 90.** Il contratto di `mcp` (0.2.111) dice che una chiamata senza risposta viene chiusa dopo circa 130 s. Con il secondo a 90 s, un blocco sano da
120 s rallentato a metà supera i 130 s, viene chiuso, e così all'infinito. Letto nel contratto, non misurato su Claude vero.

**Limiti:** connettore Drive, voce e AI simulati. Se la piattaforma chiude davvero a 130 s, un blocco più lento non arriva in nessuna versione, neanche in quella online: la cura
è fare blocchi più piccoli, non aspettare di più. L'annullamento è «best effort»: il banco prova anche il caso in cui non libera la rete.
