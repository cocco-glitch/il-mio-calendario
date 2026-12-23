# La lezione non dipende dalle figure (voce 4.1.d)

`pdf-non-blocca-lezione.patch` contiene solo questa correzione, senza le figure con la voce. Base: `91bee8f2`.

**Applicarla**, dalla radice del repo, su un ramo che parte da `91bee8f2` o lo contiene:

    git am -3 docs/scouting/figura-si-apre/pdf-non-blocca-lezione.patch

Se il ramo non ha questo file: `git show origin/claude/focused-dirac-bozn5q:docs/scouting/figura-si-apre/pdf-non-blocca-lezione.patch | git am -3`.

**Provare:** `python test/lezione_figure_lente.py` (13 controlli, circa 1 minuto; rosso su `40753cfb`), poi la suite.

**Pesi gzip su `91bee8f2`:** lezione.js 11.812 byte (tetto 12.800), pdf-pezzi.js 2.676 (3.072), pagina-libro.js 1.691 (2.048), figure-libro.js 5.499 (6.144), aiuti.js 11.123 (11.264).

**Conflitti probabili:** `test/tutti.sh` (elenco dei test) e `NOVITA` in `07-aiuti.ts`: si tengono tutte e due le parti, al massimo 12 righe in NOVITA.

**Limiti:** connettore Drive simulato. Se il testo del libro non è salvato e Drive non risponde mai, resta «Leggo le pagine…»: il testo sta solo nel PDF.
