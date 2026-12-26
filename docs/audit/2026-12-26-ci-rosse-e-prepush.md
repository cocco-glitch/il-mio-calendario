# Quante prove rosse in CI il pre-push non aveva scelto (26/12/2026)

**Domanda:** quando la CI è rossa, il pre-push di oggi avrebbe lanciato quella prova prima della spinta?

**Risultato: 67 su 83 no** (60 CI rosse dal 23/12). Le più frequenti fra quelle non scelte: `inventario` (6), `blocco_accesso` (4), `cartelle_vista` (3), `chiedi_barra` (3), `altro_account` (2).

## Come è misurato
Per ogni CI rossa: le prove «FAIL» nel log, il commit provato, la base (il `main` di quell'ora) e l'elenco che `scripts/prepush.py --elenco` sceglie OGGI per quei file.

## Limiti, tutti da tenere a mente
- La base è **ricostruita** dall'ora della CI, non registrata: se il ramo partiva da un altro punto i file cambiati sono diversi.
- Si usa il pre-push di **oggi** sui commit di allora: non dice che cosa fu lanciato davvero quel giorno.
- I rossi **instabili** non sono separati da quelli veri: una prova rossa per caso conta come una mancata.
- Le prove `.mjs` girano sempre in locale: se una è rossa in CI, il numero la conta comunque secondo l'elenco.
- È una stima di quante **coppie** (CI, prova) restano fuori, non di quanti difetti sarebbero passati: la CI le ha prese tutte.

## Che cosa se ne è fatto
- «Chi è stato rosso di recente gira sempre»: **scartata**. Ne prendeva 15 su 49 e costava da 317 a 560 s a ogni spinta.
- Tutte le prove prima di ogni spinta: **scartata**. Sono 10.888 s in serie; la CI verde ne impiega 13 minuti di mediana.
- **Regola tenuta:** nessuna unione senza CI verde su quel commit esatto. In `LEGATI` entrano solo legami diretti, uno per volta, quando un rosso li dimostra.
