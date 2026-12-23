# Scouting — Ripresi dai tuoi errori (2026-12-23)
## Domanda
Finita una lezione, riproporre 2-3 domande sbagliate in passato su qualcosa che la lezione ha appena spiegato, anche di altre materie («sbagliato i ribosomi,
ora il reticolo»; «l'energia cinetica serve a tutte e tre le materie»). Riuscito se: i legami proposti sono veri almeno 9 volte su 10, la lezione resta identica,
la risposta vale un solo ripasso.

## Già nel progetto
Errori in `domanda` (07-domande.ts), nelle lezioni senza scheda (`esiti`) e come flashcard «errori» (doppio della stessa domanda). Scheda domanda pronta: `vocErrore`.
Mancavano: il legame fra un errore e un argomento nuovo, e il voto della flashcard gemella quando si risponde dalla scheda della domanda.

## Come lo fanno le app
| App | Soluzione | Fonte [livello] |
|---|---|---|
| Duolingo | rivede gli errori a fine lezione e in una raccolta a parte | blog.duolingo.com/how-to-review-lessons-on-duolingo, …/spaced-repetition-for-learning [C] |

Le altre app non sono state confrontate: la forma (fine lezione, saltabile) era già scelta dall'utente.

## Cosa dice la ricerca
- Rispondere a mente in classe: g = 0,50 (Yang et al. 2021) [A]. Pratica distribuita in classe: d = 0,54 [A].
- Ipercorrezione: gli errori fatti con sicurezza si correggono bene, ma tornano col tempo se non si ripassano (Butler, Fazio, Marsh 2011, pubmed 21989771) [B].
- Alternare gli argomenti dentro un testo espositivo: nessun effetto provato. Per questo il riquadro sta DOPO la lezione, non in mezzo.
- Che riproporre un errore collegato renda più di un errore a caso: **non provato** [?]. È un'ipotesi ragionevole, non un dato.

## Valutazione: come trovare il legame
Banco cieco `test/corpus/legami.json`: 60 coppie lezione-errore, 30 collegate, 26 trappole, 7 materie, italiano e inglese; scritto senza conoscere il metodo.

| Metodo | Precisione | Legami trovati | Fra materie diverse | Costo |
|---|---|---|---|---|
| una parola in comune | 29/58 = 50% | 29/30 | – | 0 |
| parole pesate, regola messa a punto su 38 coppie | 9/11 = 82% (IC95 52-95) | 9/30 | 1/17 | 0 |
| **12 candidati a parole + una chiamata Veloce, prompt dell'app** | **21/21 = 100% (IC95 85-100)** | **21/30 = 70%** | **12/17** | ~1.050 token in entrata, ~150 in uscita a lezione |

- La regola a parole faceva 12/12 sulle coppie usate per metterla a punto: sovradattamento, scoperto solo dal banco cieco.
- 28 legami veri su 30 entrano nei 12 candidati anche con 40 errori aperti insieme.
- Limiti: banco e giudice sono tutti e due modelli Claude; metà delle coppie sono collegate, nella realtà molte meno; le risposte vengono da un agente col prompt
  vero, non dalla chiamata dentro l'app.

## Decisioni
Una chiamata Veloce per lezione, nessuna con 0 candidati; senza verdetto niente riquadro (nessun ripiego a parole); verdetto in un record a parte e sincronizzato,
così vale anche nell'app installata senza chiave; «La sapevo» vota anche la flashcard gemella, una volta al giorno. Via dal progetto: niente (nessuna schermata faceva
questo); non si aggiungono archivi di errori, schede domanda o voti nuovi.
