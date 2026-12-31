# N94 «La bussola del libro» — schizzo e misura del 31/12/2026

Schizzo di scouting, **nessun codice dell'app**: il codice si scrive dopo l'11/01.

## I file
- `bussola.html` + `dati.js`: lo schizzo toccabile. Si apre da solo in un browser. I caratteri dell'app non sono incorporati (pesano 1,5 MB in base64): lo schizzo usa quelli di sistema, quindi le proporzioni del testo non sono esattamente quelle dell'app.
  **Le ricomparse nei dati sono di esempio, scritte a mano.** Il libro finto è modellato su OpenStax Biology 2e.
- `00-soglia-scritta-prima.md`: la definizione di «ricomparsa utile» e le soglie di accettazione, scritte **prima** di scaricare qualunque testo.
- `estrai.py`, `misura2.py`, `misura2.json`: la misura a 0 token su OpenStax Biology 2e (nessuna chiamata a modelli). `estrai.py` trasforma le pagine scaricate in pezzi con il loro tipo; `misura2.py` sceglie 20 argomenti con seme fisso 94 e conta le ricomparse; `misura2.json` tiene, per ogni argomento, gli esempi accettati e scartati.
  Le pagine scaricate (93 MB) non stanno nel repo: `misura2.py` le riscarica da openstax.org.

## Le foto
`360-chiaro.webp`, `360-scuro.webp`, `ipad-chiaro.webp`: lo schizzo com'era il 31/12, a 360 px al chiaro e al buio e su iPad orizzontale. Guardate a 360 px e su iPad: nessun errore in console, niente che esca dalla larghezza, nessun tasto sotto i 44 px.

## Che cosa dice la misura
1. **L'indice analitico non serve.** Su 2.321 voci dell'indice di Biology 2e, 2.225 (95,9%) rimandano a una sola sezione, 90 (3,9%) a due, 6 (0,3%) a tre o più. Quell'indice dice dove un termine è **definito**, non dove **ricompare**. Il «dove ritorna» va costruito dal testo del libro quando entra in Biblioteca.
2. **Nel testo le ricomparse ci sono, ma quasi la metà è rumore.** Su 20 argomenti scelti a caso fra quelli con almeno 3 ricomparse: 280 ricomparse grezze (mediana 6 per argomento), 149 utili secondo la definizione scritta prima (53%), 131 solo nominate (47%). Mediana delle utili: 3 per argomento. Quattro argomenti su 20 superano le 12 utili; due su 20 ne hanno zero.
3. **Controllo a mano** su 12 ricomparse giudicate utili, prese a caso: 10 informative, 2 deboli. Precisione stimata 83%, intervallo al 95% da 55% a 95% con 12 casi: è un indizio, non una misura.
4. **Il limite vero è l'omonimia.** «source», definito nel capitolo 30 come l'organo che carica gli zuccheri nel floema, compare in 68 sezioni; «All organisms use a source of energy» passa il filtro senza parlare di quel concetto. «microscope» fa 22 ricomparse e 1 sola utile. Togliendo l'unico termine sopra il 25% delle sezioni il tasso scende dal 53% al 51%: non è una questione di frequenza, e una soglia non la risolve.

## Due limiti da non dimenticare
- I 20 argomenti hanno **per scelta** almeno 3 ricomparse: le mediane non valgono per un argomento qualsiasi del libro.
- I libri dell'utente sono **in italiano** e non hanno le pagine «Key Terms» di OpenStax: i termini dovranno venire dai titoli dei capitoli e dai concetti delle lezioni. **La precisione in italiano è ignota**: va misurata prima di scrivere il codice.

## Che cosa mostra lo schizzo
- partenza: il libro al centro, i capitoli come rami, gli argomenti come tasti;
- argomento al centro: che cosa spiega, **«Dove si usa»** (aperto, con la frase del libro e la pagina, perché lo studente controlli da solo) e **«Dove è solo nominato»** (chiuso, col numero);
- un argomento poco saputo nei posti dove ritorna è segnato con «qui potresti fare fatica» e il motivo scritto a parole, non solo con un colore;
- su ogni ricomparsa un tasto **«Non c'entra»**, perché l'omonimia esiste e lo studente la vede prima di noi;
- percorso in alto (Biologia › mitocondri › apoptosi) e ritorno con un tocco;
- **vista a elenco** per chi legge con VoiceOver, con le stesse informazioni;
- chiaro e scuro, 360 px e iPad orizzontale, tasti da 44 px in su.

## Che cosa toglie (regola della sottrazione)
Niente, per ora: è uno schizzo e non entra nell'app. Quando entrerà, la proposta dovrà dire che cosa toglie. Prima candidata: le mappe dei concetti scritti a mano non si toccano, ma i loro nodi prendono le ricomparse da qui invece di avere un archivio proprio, così resta un solo posto dove sta scritto che cosa è legato a che cosa.
