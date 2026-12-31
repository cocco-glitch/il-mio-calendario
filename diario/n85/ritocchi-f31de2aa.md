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

# Aggiornamento alla testa 039cd434 (31/12, 15:24Z)
n85-039cd434.patch.gz = tutto il CODICE da ac00a5bd (git apply), sha256 del file decompresso 5b4da1b01f9d8965acb5621a81fec224691b6e41f026ad7957d39dd2bcb42394. Verificate le impronte di F: style.css b8e34ead…, 07-figuravoce.ts 06076cdd…, 07-aiuti.ts 87f2c6e5…, 07-figurelibro.ts 6a98b53a…, durate-ci.txt 216d0154….
MANCANO le ultime versioni di test/figura_grande.py (attesa 151df84f…), test/figura_voce_tocchi.py (28d510f6…), prestazioni.py (tetto figure-libro.js 6,55 KB) e la riga di CONSTRAINTS.md: chieste a F.

# Testa be668ed1 (31/12, 16:03Z)
07-figurelibro.ts:156: (?!(?:[eo]d?|and|or)\b) diventa (?!(?:[eo]d?|and|or)(?!\p{L})): \b guarda solo le lettere ASCII e «micro- oèdema» restava spezzato. 6.666 B su 6.707.
Impronte: 07-figurelibro.ts a33c1141ee57d6d8f8154e9c54e0ce534e8a04ef66ffefdc824eed4d1490eb77, test/figura_grande.py 9f3dea32717d9afb030f79bc9f8dee46ebe744ba33a491f5802bc1adce33b85d; le altre come a 039cd434. Le prove intere arrivano da F a pre-push verde.
