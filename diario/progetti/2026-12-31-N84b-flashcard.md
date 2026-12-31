# N84.b Flashcard create da due dispositivi (dopo l'11/01)
Nota di C, 31/12/2026. Codice in c0005a75, ramo locale claude/n84b-flashcard: può sparire col contenitore, questa nota basta a rifarlo.

src/07-carte.ts, funzione `aggiungi`, riga di `const h = 'cr-' + …`:
1. `id = Stato.rec.has(h) && libero(h) ? h : libero(s) ? s : 'cr-' + uid()` (prima: `libero(h) ? h : …`). Una carta nuova non prende più l'id dal solo fronte.
2. In s, al posto di x.r: `(x.tag === 'quiz' ? di(x.r, x.tag) : x.r)`. Nei quiz la spiegazione cambia ogni volta e non deve fare un id diverso.
3. DA AGGIUNGERE, non scritta: riunione dopo la sync, in `ricuci`, fra la carta con id di prima (h) e quella nuova (s) dello stesso mazzo con stessa domanda e stessa risposta; vince h, ripassi uniti con UnioneMem.

Misura senza il punto 3: stesso mazzo da 200 carte creato su un dispositivo vecchio e uno nuovo prima della sync = 400 carte. Mazzo già sincronizzato, o due dispositivi nuovi = 200.

Criterio: caso misto 200 carte e 40 ripassi su 40, due ordini e tre dispositivi; stessa domanda con tre risposte = 3 carte e 3 ripassi (oggi 1 e 1); «CO»/«Co» due carte; quiz con spiegazione diversa una carta; tolta e rimessa ritrova i ripassi; carta con risposta diversa mai toccata; seconda sync senza scritture.
Nelle prove usare voti diversi sui due dispositivi: due voti uguali nello stesso giorno contano una volta per scelta (UnioneMem).
Peso misurato con 1 e 2: app.js 309.764 B, 17 più della sola correzione delle lezioni.
