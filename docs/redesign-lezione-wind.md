# Redesign della lezione + Wind (voce R, 21/12/2026, ruolo C)

Direzione approvata dall'utente: evidenziatore che avanza con la voce (non a blocchi), figura impaginata come nel libro, Wind che si posa
nello spazio vuoto con un volo (riduci movimento: solo spostamento), layout orizzontale e colore invariati, riga delle fonti su una riga a 360 px.
Revisione di B (21/12 mattina): punti 1–6 aggiunti (risposta al tocco, colonna vuota con la voce, barra della voce, visore della figura, checklist).

Ramo `claude/lezione-redesign`. Foto: `test/artifacts/redesign_lezione_*.png` (prima/dopo, 360 e 1024×768; non versionate).
Servizi simulati in tutte le prove: `window.claude` (sample delle spiegazioni e rispiegazioni, tts finto), libro e PDF di prova.

## Cosa cambia (e cosa toglie)

| # | Cambio | Toglie o unisce | Dove |
|---|---|---|---|
| R1 | Evidenziatore parola per parola (CSS Custom Highlight `lz-detto`), stima 62 ms/carattere corretta da `onPosition`; senza l'API il paragrafo intero | lo sfondo pieno del paragrafo | `07-lezionevoce.ts` `avanza()`, `style.css` `::highlight(lz-detto)` |
| R2 | Wind si posa dove non copre righe di testo, tasti, immagini; volo 300 ms solo `transform`; riduci movimento = solo spostamento; spostato a mano resta lì | — (nessun tasto nuovo) | `07-lezione.ts` `posaWind()` |
| R3 | Figura come nel libro: immagine su bianco con filo, «Figura N» in neretto, didascalia sotto, linguetta in coda | la cornice da scheda | `07-figurelibro.ts` `dida()`, `.lz-fig` |
| R4 | Fonti e modello su una riga a 360 px («Citazioni trovate: 2 su 2 · Claude · Standard») | una riga (modello unito alle fonti) | `07-lezione.ts` `frase()`, `.lz-fonti-riga` |
| B1 | Risposta al tocco ≤ 100 ms su tutti i tasti della lezione e del visore figura; su iPhone/iPad `:active` ora vale nei visori (`touchstart` sul `<dialog>`; quello di `main` non li copriva) | — | `07-studio.ts` `visore()`, `style.css` |
| B2+B6 | Con la voce: i paragrafi già letti restano (colore secondario), i prossimi compaiono quando vengono letti; mentre Wind legge la rispiegazione la spiegazione resta intera. Stessa causa in verticale e in orizzontale | la colonna vuota | `style.css` `.lz.ascolto` |
| B3 | Barra della voce in una forma sola (nome e «Paragrafo k di n» · tasti · tratti), uguale a 360, 1024, 1366 | le due forme (riga unica in orizzontale) | `style.css` `.lz-voce`, `07-lezionevoce.ts` `conto` |
| B4 | Visore figura: «Chiudi», «p. 42», «Apri nel libro» stessa pillola a contorno 44 px | la linguetta rettangolare | `style.css` `.fig-zoom-barra .linguetta` |

## Checklist unslop (SKILL.md), voce per voce

| Voce | Esito | Nota / prova |
|---|---|---|
| Direzione scritta e seguita | ✅ | approvata dall'utente (5 righe nel mini-prompt), B ha aggiunto 1–6 |
| Spaziatura sulla griglia di 4 px, cose uguali uguali | 🟡 | regole nuove su 4/8/12/16; le pillole del visore hanno `padding: 0 14px` come `.fig-zoom-b` già esistente (14 non è multiplo di 4: lasciato per non creare una terza misura) |
| Icone, etichette, numeri in colonna | ✅ | «Paragrafo k di n» a destra, cifre tabellari; modello a destra nella riga delle fonti |
| Una scala di neutri, 3 ruoli del testo, un accento | ✅ | solo token (`--tenue`, `--linea`, `--evid`, `--accento`); nessun colore nuovo |
| Niente gradienti, testo sfumato, aloni, ombre colorate | ✅ | nessuno aggiunto |
| Niente emoji | ✅ | nessuna aggiunta (il 🔊 della testata è fuori voce) |
| Un set di icone, una misura | ✅ | invariato |
| Caratteri: pesi 400–600, niente maiuscolo spaziato, corsivo, tracking negativo | ✅ | «Figura N» a 600; il resto 400/500 |
| RTL / CJK | n/a | app in italiano/inglese |
| Niente punti esclamativi, punti in fondo alle etichette, saluti | ✅ | «Citazioni trovate: 2 su 2», «Paragrafo 1 di 2» |
| Numeri in un formato, cifre tabellari | ✅ | contatore e modello `tabular-nums` |
| Raggi annidati coerenti | ✅ | immagine `--r-xs` dentro tasto `--r-xs`; pillole `--r-pillola` |
| Stati distinguibili (riga in uso, selezione, focus) | ✅ | anello di focus su `.lz-fig` (`outline-offset: 4px`), invariato altrove |
| Tasti con lo stesso raggio | ✅ | visore figura: 3 tasti con la stessa forma, test `figure_ritagliate` C |
| Hero / prima schermata | n/a | schermata di studio, non landing |
| Prima schermata senza fascia vuota | ✅ | B2/B6: con la voce la colonna mostra la spiegazione (foto 1024); resta vuoto solo lo spazio che il testo non occupa (spiegazioni di 2 paragrafi nel sample) |
| Movimento: niente cicli né rimbalzi, una curva, nessuna proprietà di layout | ✅ | volo di Wind `transform` 300 ms `cubic-bezier(.2,.7,.3,1)`; pressione `transform` 100 ms; evidenziatore senza animazione |
| Prova del modello (nome di un'altra app) | ✅ | evidenziatore giallo sulla parola letta + linguette «p. N» + Wind posato a margine: segno di questa app |

## Regola ⭐ della rifinitura e del movimento

| Punto | Esito | Prova |
|---|---|---|
| Pulsanti su una riga a 360 px | ✅ | barra della voce, visore figura (test `figure_ritagliate` C, `lezione_orizzontale` E) |
| Anello di focus visibile | ✅ | `.lz-fig:focus-visible`, `.lz-traccia:focus-visible` |
| Niente testo piccolo e sottile; contrasto | ✅ | paragrafi letti in `--tenue` (≈ 7:1), non con l'opacità (≈ 3,3:1, scartata) |
| Urgenza anche a parole | n/a | — |
| `svh`/`dvh`, mai `100vh` | ✅ | nessun `100vh` aggiunto |
| Solo `transform`/`opacity`, ≤ 300 ms, `prefers-reduced-motion` | ✅ | volo 300 ms, pressione 100 ms; con riduci movimento: Wind si sposta senza volo, la pressione diventa opacità .7 (prova in Chromium con `reduced_motion='reduce'`: nessuna scala) |
| Niente effetti al passaggio del mouse, luccichii, filtri | ✅ | nessuno |
| Tema scuro | ✅ | foto `scuro_ridotto_360x780.png` (scuro + riduci movimento) |

## Test

Nuovi: `lezione_orizzontale` B (forma unica della barra, stessa altezza a 1024/1366/360, etichetta visibile), G (Wind non copre nulla),
H (la linguetta risponde entro 150 ms); `lezione_rispiega_voce` C (l'evidenziatore avanza); `figure_ritagliate` C (3 tasti, una forma);
`lezione_ascolta` B (a schermo il paragrafo detto e i già letti, non i prossimi).
Limite dichiarato: il `touchstart` per `:active` su iPhone/iPad non si prova in Chromium; va visto sul dispositivo.
