# N59 · Bozze a mattoncini

25/12/2026. L'utente ha chiesto altre bozze «di questo tipo di design a mattoncini», tenendo il prototipo come principale. Si toccano in `prototipo/bozze.html`: in alto si sceglie la bozza. Dati, azioni e cinque aree sono quelli del prototipo; cambiano Home, Calendario (settimana), Studio e la pagina di un argomento.

| Bozza | Che cosa vuol dire il mattone | Punto forte | Prezzo |
|---|---|---|---|
| Principale | una voce sul ramo | si legge in ordine di tempo | poco colore, molte righe uguali |
| Muro | più è grande, più tempo richiede; pieno vuol dire fatto | la settimana si legge come carico di lavoro | l'ordine delle ore si perde un po': i fatti vanno in fondo |
| Incastro | un pezzo da agganciare; quello che manca è un posto vuoto | nell'argomento si vede subito che cosa manca | più alto: in Home si vedono 2 voci intere sotto quella di adesso |
| Grandi | un'area intera; uno solo colorato | la scelta è una sola, buona per chi apre l'app la prima volta | meno cose sullo schermo, si scorre di più |

Nel Muro la misura del tempo è esatta nella settimana (altezza dei mattoni, con un minimo per quelli da 10 minuti). Nella giornata la larghezza è limitata fra 38% e 62%, se no il testo non ci sta. In Studio e nell'argomento la larghezza non vuol dire niente.

Muro toglie l'anello verde dalla settimana, che l'utente aveva scelto: resta nel mese, e il giorno finito ha la spunta. Muro, Incastro e Grandi non disegnano la giornata a rami. Se una di queste parti piace, va detto all'utente che cambia una scelta già fatta.

Prova: `node prova-bozze.js` (27 compiti, 10 schermate per bozza in 4 formati).
