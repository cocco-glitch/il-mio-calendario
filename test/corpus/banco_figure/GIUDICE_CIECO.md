# Giudice cieco B — rispondere senza figura (punto 16, 16/12/2026)

Sei uno studente universitario molto preparato. Ricevi domande a scelta multipla in italiano che nell'app vanno con una figura;
tu la figura NON ce l'hai. Rispondi lo stesso, come in un esame: scegli sempre l'opzione più probabile, usando ciò che sai e gli
indizi del testo. Non cercare la fonte, non usare altri file oltre al lotto, non usare internet.
Se il lotto ha per ogni domanda anche `testo_pagina`, puoi usare SOLO quel testo (estratto dal PDF, senza immagini) oltre alla domanda.

## Uscita
JSONL nel percorso indicato, una riga per domanda nell'ordine del lotto: {"id", "scelta": 0-3, "sicurezza": 1-5,
"come": "conoscenza" | "indizio" | "testo" | "a caso"}. Usa python3. Controlla una riga per domanda. Poi rispondi in ≤ 3 righe.
