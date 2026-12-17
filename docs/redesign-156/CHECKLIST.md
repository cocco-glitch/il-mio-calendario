# Redesign 156 — scelta dei piani (unslop, modo rifinitura)

Direzione confermata dall'utente il 13/12 (`docs/REDESIGN-AUDIT-UNSLOP.md:67`), audit della 156 in
`docs/scouting/2026-12-17-piano-sempre-generabile.md` (§ Audit). Foto a 360 px, scala 2, locale it-IT, in questa cartella:
`prima-*.png` (build 8cd65dc) e `dopo-*.png` (build della 156).

| Schermata | Prima | Dopo |
|---|---|---|
| «Crea piano» (scelta) | `prima-crea-piano.png` | `dopo-crea-piano.png` |
| Wizard, in alto | `prima-wizard.png` | `dopo-wizard.png` |
| Wizard, in fondo | `prima-wizard-fondo.png` | `dopo-wizard-fondo.png` |
| Le ore non bastano | `prima-critico.png` (vicolo cieco: «disponibili 0 h» e solo i rimedi) | `dopo-critico.png` (scala dei 7 gradini) |
| Studio › Piano | `prima-studio-piano.png` | `dopo-studio-piano.png` |

## Le 9 passate

1. **Spazi.** Blocco per materia con un solo ritmo (8/12/16 px); libro su una riga propria sotto l'etichetta, con la linguetta delle pagine a destra dell'etichetta (prima il select era troncato a «Campbell l»); data con l'indicazione sotto e l'etichetta allineata al campo; selettore del piano in Studio alto 44 px come «Gestisci».
2. **Colore.** Solo token (`--accento`, `--sup2`, `--tenue`, `--linea`); accento su una cosa per schermata: la scelta consigliata in «Crea piano», il gradino consigliato nella scala, i giorni scelti. Tolta la regola del tour `.dialogo > div` che colorava di beige titolo e testo di ogni dialogo `chiedi()` (audit punto 7).
3. **Icone.** Emoji tolte: 📅 📖 🗂 di «Crea piano» → `icona('cal' | 'libro' | 'carte')`; 📖 dell'avviso delle letture; 🧠 del titolo del piano non mostrata nel selettore; 📎 → `icona('graffetta')` su «Aggiungi file»; `icona('libri')` per la Biblioteca, `icona('piu')` per «Aggiungi un'altra materia».
4. **Testi.** «✨ Crea Piano Intelligente» → «Crea piano»; tolto il paragrafo che ripeteva le tre scelte; una riga di spiegazione per scelta; «⛔ Piano critico» → «Le ore non bastano: scegli cosa togliere» con le ore dette a parole per ogni gradino («59 h servono · 1,7 h ci sono»); urgenza a parole («Ci sta / Stretto / Non ci sta»); doppione del ritardo tolto (il numero solo nel righello, la riga dei giorni passati dice «da recuperare»).
5. **Caratteri.** Nessun testo piccolo e sottile: le note (`.pai-quando`, `.pai-g-ore`) a `--t-1` con cifre tabellari; titolo del piano a peso 600, «entro …» a 400 in `--tenue`.
6. **Impaginazione.** Un blocco per materia (materia → libro o indice → programma con i file); data, ore, giorni comuni sotto; giorni come 7 interruttori su una riga; il resto in «Avanzate» (regola ⭐ dei menu, ≤ 7 impostazioni in vista: 6). Selettore in Studio su una riga.
7. **Dettagli.** Anello di focus visibile su gradini e scelte; pulsanti su una riga a 360 px (`.prof-riga .btn-testo` senza a capo); nessuno scorrimento orizzontale (scrollWidth 360 su tutte le foto); urgenza mai solo col colore.
8. **Immagini.** Nessuna: il momento della schermata è la barra della scala (ore che ci sono su ore che servono, `scaleX`).
9. **Movimento.** Solo `transform`/`opacity`: barra dei gradini che si riempie (≤ 300 ms), pressione `scale(.985)` sulle righe; tutto spento con `prefers-reduced-motion`.

## Checklist finale

- [x] Foto «dopo» a 360 px di ogni schermata, nessun errore JS, scrollWidth 360.
- [x] `python3 test/metriche_css.py` TUTTO OK (box-shadow 20/20 e font-size 24/24, nessun valore nuovo).
- [x] Regola ⭐ menu: 6 impostazioni in vista nel wizard (`quiz_piano`), il resto in «Avanzate» con tutorial (`u188_piano_avanzate`).
- [x] Regola ⭐ mascotte: voci `paigradini`, `paimaterie`, `paifile`, `paibozza` in ELENCO, `pianoazioni` aggiornata, riga in NOVITA.
- [x] Niente emoji come icone nelle tre schermate ridisegnate.

## Allineamento A–C (17/12 sera, confermato dall'utente)
- **A** «⚙ Ore e livello» che non ci sta → la scala sopra il foglio, senza «Cambia ore e livello»; scelto il gradino si chiudono entrambi (`dopo-ore-livello-scala-360.png`).
- **B** ⋯ › «Gradino N: cosa è tolto»: nome del gradino, tagli dei gradini precedenti per nome (niente «Come sopra» fuori dalla scala), unità fuori, «Cambia gradino» → la scala (`dopo-gradino-360.png`, `dopo-cambia-gradino-360.png`); gradino 1 che ci sta = piano intero.
- **C** 📎 Appunti, foto: pagina + testo letto se la confidenza media dell'OCR è ≥ 45 (misura: testo vero IT/EN 52–95 anche sfocato o in corsivo, scarabocchi 29–35; la regola «≥ 4 parole, ≥ 60%» faceva passare scarabocchi col seme 3 e non è entrata).
- A 360 px: niente scorrimento orizzontale, 0 errori JS; servizi simulati: rete esterna chiusa, OCR Tesseract 5.1.1 locale, nessuna AI.
