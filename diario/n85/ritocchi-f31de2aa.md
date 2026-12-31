# N85, ritocchi f31de2aa sopra 9b1e679f (F, 31/12/2026, 14:36Z)
Tre righe di codice; le due prove (figura_grande.py +18 -4, figura_voce_tocchi.py +7 -3) sono solo nel ramo locale di F.

public/style.css:2122
- .lz-tasti { display: flex; gap: 8px; padding: 8px 16px; }
+ .lz-tasti { display: flex; gap: 8px; padding: 6px 16px 8px; }
public/style.css:2124
- @media (max-width: 599px) { .lz-dice, .lz-tasti { padding-inline: 8px; } }
+ @media (max-width: 599px) { .lz-dice { padding: 4px 8px 0; } .lz-tasti { padding: 4px 8px; } }
src/su-richiesta/07-figuravoce.ts:59
- sopra = lato ? 8 + parseFloat(orlo.paddingTop) : Math.max(8, bar.bottom + 8)
+ sopra = lato ? 8 + parseFloat(orlo.paddingTop) : Math.max(8, bar.bottom + (tel ? 4 : 8))
src/su-richiesta/07-aiuti.ts:44 (da far approvare all'utente)
- «"Didascalia" mostra quella del libro, un tocco fuori la chiude. Se non hai sentito…»
+ «"Didascalia" mostra quella del libro, un tocco fuori la chiude; col telefono girato si accende solo il nome. Se non hai sentito…»
