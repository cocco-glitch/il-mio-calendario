# N129 — Il livello scritto in ogni domanda (progetto, 1/1/2027)

Progetto: il livello non è ancora nel codice, nessuna chiamata AI. Base: main 2bcf17f7. Fatta solo la cura della scala (vedi «I quiz già fatti»). Chiamate vere dopo l'11/1 e col sì dell'utente.

## Com'è oggi
- **Il livello 4 non può nascere.** Il generatore scrive solo un tipo (Sbarramento, Applicativo, Trabocchetto, Problema). L'app ne ricava un livello, e per le domande dei quiz il massimo è 3 (`07-neuro.ts:40`). Anche se l'AI scrivesse un numero, si perderebbe in quattro passaggi: schema, `converti`, `aRisultato`, `daCervello`.
- **Perciò L4 mostra sempre «Le stesse domande di L3»** nei quiz fatti dall'app.
- **Poche domande di applicazione:** 56 su 455 secondo i giudici ciechi di dicembre, 12% [IC95% 10–16]. Quei giudici avevano tre livelli: di L4 non abbiamo nessuna misura.
- **La riga «almeno un terzo Applicativo»**, aggiunta il 13/12 per i piani fino a L3–L4, doveva restare solo se superava una misura. **Non è mai stata misurata:** nel repo ci sono gli script (`giudici_u082`), non i giudizi, e il coordinamento non ha l'esito.

## Proposta
1. **Il generatore scrive `bl` da 1 a 4.**
   - 1: ricordare un fatto.
   - 2: spiegarlo o collegarne due.
   - 3: usare una regola in un caso o in un calcolo nuovo.
   - 4: unire due o più idee della fonte in una situazione che la fonte non tratta.
   - Conta ciò che serve per rispondere, non la lunghezza della domanda. Le definizioni non nominano materie.
2. **Il controllo lo fa il revisore cieco**, nella chiamata che già esiste. Risolve la domanda e scrive il livello che gli è servito. Non vede quello del generatore.
3. **Se non concordano, vale il più basso.** Una domanda è L4 solo se lo dicono tutti e due. Nessuna domanda si scarta per il livello.
4. **L4 ha domande sue nello stesso quiz:** se il piano arriva a L4, l'ultimo lotto ne chiede almeno 4. Sostituiscono altre domande, il totale non cresce. Se non bastano si riprova una volta sola; poi la riga dice la verità, come oggi.
5. **Domande fatte senza AI e completamenti:** livello 1, senza controllo.

## Token in più, contati sui caratteri

| Voce | Caratteri |
|---|---|
| Regola al generatore, per lotto | 336 + 5 |
| Regola al revisore, per lotto | 291 + 14 |
| Risposte, per domanda | 7 + 12 |
| Richiesta di L4, una volta per quiz | 193 |
| Testo più lungo di 4 domande L4, scritto e riletto due volte (stima) | circa 3.000 |

Per un quiz di 18 domande (3 lotti): **da 1.600 a 2.000 token in più, circa 4.000 su testi densi di formule**. Un quiz così ne costa oggi 38.000–61.000 (2.100–3.400 per domanda pronta): **da +3% a +11%**. Chiamate in più: 0.
Il rischio vero è il secondo tentativo: 4 domande rifatte costano 8.000–14.000 token, circa +22%. Coi fornitori gratuiti sono 0 €, ma consumano la quota del giorno.

## I quiz già fatti
- **Da soli non cambiano:** il nome di una domanda nasce dal suo testo, quindi risposte e ripassi restano. L4 continua a dire «Le stesse domande di L3». Non propongo di rileggerli con l'AI.
- **C'era un difetto, già online, curato qui.** Appena in un quiz c'era una domanda L3 scritta, la riga L3 mostrava solo quelle e le altre sparivano dalla scala (`07-ramiargomento.ts`, `quiz`). Misurato su main prima della cura:

| Quiz | L3 mostra | L4 mostra | Fuori dalla scala |
|---|---|---|---|
| Vecchio, 12 domande | 12 | le stesse | 0 |
| Vecchio, 12 + 6 nuove | 2 | 2 | **14 su 18** |
| Nuovo, 18 (9 L1, 3 L2, 2 L3, 4 L4) | 2 | 4 | **12 su 18** |

- **Riprodotto coi tocchi su main** (L3, «Crea», «Domande scritte da me», JSON incollato, «Leggi», «Salva»): 12 domande coi livelli 1–3, L3 ne mostra 3 e 9 non sono in nessuna riga.
- **Cura:** L3 mostra tutto ciò che non è L4, prima le domande L3. I quiz senza livelli restano identici. Prova in `test/argomento_rami.py`, G4.

## Come si prova senza ingannarsi
0. **Il giudice si prova per primo.** 40 domande scritte apposta, due materie, italiano e inglese. 20 sono trappole: un caso lungo che si risolve ricordando una frase (livello 1). Se ne promuove a L3–L4 più di 3 su 20, ci si ferma. In dicembre due giudici concordavano nell'83% dei casi, ma tolto il caso è 0,65: discreto, su tre livelli facili.
1. **Giro appaiato:** 4 libri (due materie, due lingue), 16 argomenti, stesse pagine e stessa ora. Un lotto da 6 com'è oggi contro un lotto da 6 con 4 L4. Sono 192 domande, 0,4–0,65 milioni di token gratuiti.
2. **Giudice diverso** da generatore e revisore. Non sa da quale lotto viene la domanda né che livello dichiara. Circa 0,6–0,95 milioni di token.
3. **Soglie scritte prima:**
   - L4 vere fra quelle dichiarate L4: almeno 80%. Su 64 vuol dire IC95% 68–88.
   - Almeno 3 L4 pronte per argomento in 12 argomenti su 16.
   - Scarto: non più di 5 punti sopra oggi.
   - Precisione: non più di 10 punti sotto oggi. Con 96 domande per parte l'incertezza è ±13 punti: questa prova vede un crollo, non un calo piccolo.
4. **Trucchi da escludere:** contare come successo la quota dichiarata dal generatore; scegliere le soglie dopo; L4 riconoscibili solo perché più lunghe (si confrontano le lunghezze); contare come indipendenti domande dello stesso argomento (l'intervallo si calcola per argomento).
5. **Se non passa:** il livello si scrive lo stesso, la richiesta di L4 si toglie.

## Rischi
- **Più scarti su L4.** La regola «solo informazioni delle fonti» e il rilievo «fatto assente dalle fonti» colpiscono proprio le situazioni nuove. Il revisore deve sapere che la situazione è inventata apposta e che solo la risposta deve venire dalle fonti.
- **Due scale con lo stesso numero:** nel piano L4 è «Transfer», nella domanda è «analisi». Propongo una definizione sola, quella sopra.

## Ordine
La cura della scala è fatta. Ora la prova del giudice. Poi il codice del livello, e per ultimo il giro vero, che chiede il sì dell'utente perché usa quota AI.
