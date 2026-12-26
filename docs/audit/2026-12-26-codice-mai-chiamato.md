# Codice in app.js che l'app non chiama mai (26/12/2026)

- `Neuro.varianti`, `calcola` ed `espandiTemplate` (`src/07-neuro.ts`, circa 40 righe): varianti numeriche di una domanda-modello. In `src/` nessuno le chiama; le verificano due prove della suite Node.
- **Decisione di B (26/12):** si tolgono dopo l'11/01/2027, insieme alla loro prova, in un commit a parte. Fino ad allora restano.
- Come sono state trovate: ricerca di `Neuro.varianti` in tutto `src/`. Non è una ricerca completa del codice morto: altre funzioni possono esserci.
