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

**Rete lenta e blocco perso.** Mai più di due scarichi vivi dello stesso blocco. «Prova di nuovo» si riattacca a quello in arrivo; il secondo parte quando il primo
ha 90 s (`SECONDO_SCARICO`) o fallisce. Con t = inizio del secondo, un blocco che da solo chiede 190 s si apre a 380 − t, uno perso a t. Misurato in tempo vero con
Drive simulato: 290 s con due tocchi, 90 s con un tocco. Prima il blocco da 190 s chiedeva 395 s e 5 scarichi (misura di D). A 1 Mbit/s il blocco dura 96 s: il
secondo parte 6 s prima della fine e non serve.

**Limiti:** connettore Drive, voce e AI simulati. Se intanto resta muto anche un elenco, il blocco si richiede subito: scritto, senza un test suo.
