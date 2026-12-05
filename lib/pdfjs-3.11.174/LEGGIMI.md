# pdf.js 3.11.174 (Mozilla, licenza Apache-2.0: vedi LICENSE)

Copia locale di `pdfjs-dist@3.11.174/build/pdf.min.js` e `pdf.worker.min.js`, presa dal pacchetto npm.
Integrità del pacchetto verificata il 05/12/2026 contro il registro npm:
`sha512-TdTZPf1trZ8/UFu5Cx/GXB7GZM30LT+wWUNfsi6Bq8ePLnb+woNKtDymI2mxZYBpMbonNFqKmiz684DIfnd8dA==`.

Perché locale (intervento 8, simulazione studente 05/12): prima arrivava da cdnjs, quindi il primo PDF
offline non si apriva mai e lo script girava da un'origine esterna. Il percorso contiene la versione:
i file non cambiano mai, il service worker li tiene nella cache `imc-lib` e non li riscarica a ogni versione dell'app.
Per aggiornare: nuova cartella `pdfjs-<versione>`, costante `PDFJS` in `src/07-studio.ts` e `PDFJS` in `public/sw.js`.
