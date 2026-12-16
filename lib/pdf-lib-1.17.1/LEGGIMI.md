# pdf-lib 1.17.1 (Andrew Dillon, licenza MIT: vedi LICENSE.md)

Copia locale di `pdf-lib@1.17.1/dist/pdf-lib.min.js`, presa dal pacchetto npm (riga del source map tolta: la mappa non c'è).
Integrità del pacchetto verificata il 16/12/2026 contro il registro npm:
`sha512-V/mpyJAoTsN4cnP31vc0wfNA1+p20evqqnap0KLoRUN0Yk/p3wN52DOEsL4oBFcLdb76hlpKPtzJIgo67j/XLw==`.

Serve solo alla PWA (scouting docs/scouting/2026-12-16-pdf-installabile.md): taglia un PDF di Drive oltre i 9,5 MB in pezzi
≤ 9 MB per gruppi di pagine, che l'artefatto di Claude scarica da sé col connettore (≤ 10 MB per file). Si carica solo quando taglia
(chunk pdf-pezzi). Non entra nell'artefatto (build-artefatto.mjs la toglie). Per aggiornare: nuova cartella `pdf-lib-<versione>`
e costante `PDFLIB` in `src/su-richiesta/07-pdfpezzi.ts`.
