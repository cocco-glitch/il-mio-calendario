# Layout nuovo (N59): come orientarsi

- **Codice**, in ordine di caricamento (il numero nel nome è quell'ordine): `07-rami1pezzi.ts` (blocchi, percorso, stili) e `07-rami.ts` (barra, testata) fanno `rami.js`; `07-rami2voci.ts` (voci del piano, materiali) e `07-rami3giorno.ts` (vista del giorno, «Adesso») fanno `rami-voci.js`; `07-rami4home.ts` fa `home-nuova.js`; `07-rami5studio.ts` fa `studio-rami.js`.
- Un file non fa partire niente quando si carica: ascoltatori e timer nascono alla prima schermata. `contratto.mjs` e `centro.mjs` caricano tutti i file insieme, senza una pagina.
- **Che cosa sta dove**: `10-funzioni-home.md`, `15-funzioni-studio.md`, `19-barra-vecchio-nuovo.md`.
- **Prove**: `studio_rami`, `home_rami`, `barra_rami`, `rami_ritorno` (20 ritorni su 20 dal layout di prima), `da_piano` (la funzione in comune col layout di oggi non cambia). L'atteso di «Adesso» è in `test/comune_rami.py`, calcolato senza usare il codice che controlla.
- **Prima di ogni spinta** (regola del 26/12, dopo una spinta caduta all'ultimo minuto): le prove Node e i cricchetti, pochi minuti contro quasi due ore.

```
export PATH=$PWD/node_modules/.bin:$PATH
for t in $(grep '^MJS="' test/tutti.sh | sed 's/MJS="//; s/".*//'); do node test/$t.mjs >/dev/null 2>&1 || echo "ROSSO $t"; done
for t in cricchetto_attese cricchetto_deboli metriche_css mascotte_novita prestazioni; do PYTHONPATH=test python3 test/$t.py >/dev/null 2>&1 || echo "ROSSO $t"; done
```

- Nei resoconti si scrive sempre quali gruppi di prove non sono ancora girati.
