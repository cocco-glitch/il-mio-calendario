# Tesseract.js 5.1.1: OCR dei PDF scansionati, servito dall'app

Licenze:
- tesseract.js e tesseract.js-core: Apache-2.0 (`LICENSE.md` e `core/LICENSE`);
- modelli di lingua `@tesseract.js-data`: MIT, ricavati da tessdata_best di Tesseract (Apache-2.0).

Copia locale dal registro npm (R6 U-043, 07/12/2026, approvata dall'utente). Prima libreria, worker, motore wasm e lingue arrivavano da cdn.jsdelivr.net. Del motore e delle lingue (circa 10 MB) non si poteva verificare l'integrità, e l'OCR non funzionava offline.

| File | Origine nel pacchetto | Byte |
|---|---|---|
| `tesseract.min.js` | `tesseract.js@5.1.1/dist/` | 66.695 |
| `worker.min.js` | `tesseract.js@5.1.1/dist/` | 123.724 |
| `core/tesseract-core-simd-lstm.wasm.js` | `tesseract.js-core@5.1.1/` (dispositivi con SIMD) | 3.938.657 |
| `core/tesseract-core-lstm.wasm.js` | `tesseract.js-core@5.1.1/` (senza SIMD) | 3.938.277 |
| `lang/ita.traineddata.gz` | `@tesseract.js-data/ita@1.0.0/4.0.0_best_int/` | 1.660.998 |
| `lang/eng.traineddata.gz` | `@tesseract.js-data/eng@1.0.0/4.0.0_best_int/` | 2.952.873 |

Totale 12,7 MB. Si scaricano solo al primo OCR, mai all'installazione. Le lingue poi restano anche nell'IndexedDB di Tesseract.

Servono solo i motori «lstm», perché l'app avvia Tesseract con `oem = 1` (solo LSTM). Il worker sceglie fra i due in base al supporto SIMD del dispositivo.

Integrità dei pacchetti, verificata contro `npm view <pacchetto> dist.integrity`:
- `tesseract.js@5.1.1`: `sha512-lzVl/Ar3P3zhpUT31NjqeCo1f+D5+YfpZ5J62eo2S14QNVOmHBTtbchHm/YAbOOOzCegFnKf4B3Qih9LuldcYQ==`
- `tesseract.js-core@5.1.1`: `sha512-KX3bYSU5iGcO1XJa+QGPbi+Zjo2qq6eBhNjSGR5E5q0JtzkoipJKOUQD7ph8kFyteCEfEQ0maWLu8MCXtvX5uQ==`
- `@tesseract.js-data/ita@1.0.0`: `sha512-Sx19NVYve5VAxEBDL6CWTX+evlvzV+iAS5ejJywcHVsmir/C9Tzw2fExoh97QFc06t48tYZA8VrMobsBzMAEhA==`
- `@tesseract.js-data/eng@1.0.0`: `sha512-mbTumm6KQPUHyzTPQaF3ObXYnx0SqqfV2nabqFVQBwD6Kl7PhGSLSzOlfFTWy0P3BjghaSKA2W9GB19Jk+ZcTg==`

Gli SHA-384 di `tesseract.min.js` e `worker.min.js` nel codice (`LIB_SRI`, `WORKER_SRI`) sono quelli pubblicati prima per jsDelivr. Coincidono con questi file: la copia è identica.

Per aggiornare:
1. Crea una cartella nuova `tesseract-<versione>`.
2. Aggiorna `BASE` e gli SRI in `src/su-richiesta/07-ocrpdf.ts`.
3. Aggiorna `test/csp.py`.
Il service worker tiene tutto `lib/` nella cache «imc-lib».
