# Livello per argomento e lezione adattata: studio (23/12/2026, sessione E)
Solo studio, nessun codice nell'app. Progetto di partenza: `diario/progetti/2026-12-23-livello-per-argomento/progetto.md` (B). Script: `docs/scouting/livello-per-argomento/`.

## In breve
1. **«60% in meno» non si conferma come promessa.** Vale solo se 5 concetti su 8 spariscono del tutto, domande comprese. Per una lezione su un argomento già studiato la stima è **−44%** (fra −30% e −59%). Su un piano intero **−11%** (fra −3% e −30%), perché quasi tutti gli argomenti all'inizio sono nuovi.
2. **«Piena sui punti sbagliati, breve sul resto» fa risparmiare solo il 5–7%.** Il costo sta nelle pagine mandate due volte per schermata, non nella lunghezza del testo.
3. **Rende di più, e vale per tutti, unire spiegazione e domande in una chiamata: −18%** senza decidere che cosa lo studente sa. Da provare alla cieca.
4. **I 4 stati nuovi sono un doppione.** `Concetti.stato` ne ha già 5, con FSRS (`07-concetti.ts:117`).
5. **Si decide per concetto, non per argomento**, e si sbaglia poco solo se le domande vengono prima della spiegazione.

## 1. Token di una lezione oggi
**Metodo.** Percorso vero (`Lezione.apri` con 8 concetti, come dal piano), livello Medio, carattere Amichevole, modello finto. 4 lezioni, 32 schermate, 64 chiamate: economia pubblica IT (8 pagine), psicologia EN (6), economia EN (8), fisica EN (7). Un secondo testo italiano (microbiologia) era bloccato dalla rete: l'italiano è una lezione sola.

| Per schermata | Entrata (caratteri) | Uscita (caratteri) |
|---|---|---|
| Spiegazione | 12.094 (7.371–14.472) | ~2.230 = 343 parole (banco R2, 51 spiegazioni distinte, 16/12) |
| Domande | 8.272 (3.618–10.101) | ~1.572 (3 risposte scritte da me col prompt dell'app) |
| Rispiegazione, a ogni errore | ~8.900 | ~1.300 (stima) |

- Chiamate: **2 per schermata**, più «Dividi» (17.000–22.000 caratteri) se mancano i concetti, le opzioni riscritte (Veloce, solo se servono) e una per ogni errore e ogni «Perché…?».
- Le domande si generano appena la schermata compare (`07-lezione.ts:468`), anche se poi nessuno risponde.
- Lezione da 8 schermate: **163.000 caratteri in entrata**, 30.000 in uscita. Lo stesso testo del libro parte 7–10 volte.
- In token, a 3–4 caratteri l'uno (**ipotesi: qui non c'è un contatore**): 41.000–54.000 in entrata, 7.600–10.100 in uscita. Ai prezzi di `MODELLI`: 0,16–0,21 $ con Sonnet, 0,32–0,42 $ con Opus. Nell'artefatto non si paga a consumo: contano i limiti dell'abbonamento.
- Fuori dal conto: immagini delle figure (fino a 4, mandate sia con la spiegazione sia con le domande) e ragionamento nascosto del modello.

## 2. Quanto si risparmia
Costo = entrata + 5 × uscita (il rapporto dei prezzi è 1:5 per tutti e tre i modelli). La spiegazione pesa il 59%, le domande il 41%.

| Forma, 8 concetti | Costo |
|---|---|
| 3 schermate su 8, niente per le altre (l'esempio del 60%) | −62% |
| Da rinforzare come nel progetto: 2–4 piene, il resto «breve» | −5/−7% |
| Domande su tutti, spiegazione intera sui concetti sbagliati: 0 / 2 / 4 | −59% / −44% / −30% |
| Come sopra, ma dopo l'errore solo la rispiegazione che esiste già: 2 | −49% (−39% se Avanzato costa il doppio) |
| Domande già in archivio + rispiegazione: 2 | −90% (è «Rifai errori»: esiste) |
| **Per tutte le lezioni: spiegazione e domande in una chiamata** | **−18%** |

**Sul piano intero.** Riaprire una lezione già scritta costa già 0 (stesso id per libro e pagine, `idDi`). Si risparmia solo alla prima lezione di un argomento che ha già risposte.

| Scenario | Argomenti con dati ma senza lezione (ipotesi) | Concetti sbagliati su 8 (ipotesi) | Lezione | Piano |
|---|---|---|---|---|
| Prudente | 10% | 4 | −30% | **−3%** |
| Medio | 25% | 2 | −44% | **−11%** |
| Ottimista | 50% | 0 | −59% | **−30%** |

Le quote sono ipotesi: quella vera si legge sul piano dell'utente. Il guadagno più certo è il **tempo**: 8 schermate sono circa 2.700 parole da leggere.

## 3. Lo stato a 0 token
**Dati che ci sono**
- Esito di ogni domanda, sicurezza e scadenza: `statq` (`07-quizapp.ts:29`), col piano e l'unità nel quiz (`Materiali.calcola`).
- Domande delle lezioni: `esiti` in ogni schermata. Carte: `memoria` FSRS del mazzo dell'unità.
- `Materiale.f = { n, tot, gg, due }` di C: non l'ho trovato nei rami su GitHub, quindi non l'ho verificato.

**Buco da chiudere prima.** La padronanza `con:` è legata alla scheda o al singolo quiz, non all'unità. Una lezione aperta dal piano non la aggiorna (`consegna` risponde «senza», `07-lezione.ts`). Oggi lo stato per argomento va quindi ricomposto da `statq` ed esiti delle lezioni.

**Quanto spesso direbbe «lo sai» a torto.** Simulazione, 40.000 concetti per profilo, col codice vero di `Concetti` e `Fsrs`. **Non sono dati di studenti.** Ipotesi: 1–4 verifiche da 2–5 domande a 4 opzioni, poi 1–21 giorni di pausa; memoria vera diversa da quella stimata (σ 0,6 sul logaritmo). «A torto» = sa meno del 70%; «grave» = meno del 50%.

| Regola | A torto: debole / medio / forte | Grave | Trova chi sa (medio) |
|---|---|---|---|
| Ultimo quiz ≥ 80% | 55 / 34 / 19% | 12 / 6 / 3% | 76% |
| ≥ 80% con almeno 3 domande | 49 / 28 / 13% | 8 / 4 / 1% | 60% |
| `Concetti`: in consolidamento o meglio | 41 / 20 / 8% | 2 / 0,4 / 0,1% | 63% |
| La stessa + 3 domande nuove oggi, tutte giuste | 31 / 13 / 5% | 1 / 0,1 / 0% | 40% |
| Solo 3 domande nuove oggi, tutte giuste | 57 / 33 / 17% | 17 / 9 / 3% | 62% |
| `Concetti`: consolidato | 5 / 1 / 0% | 0% | 13% |

- **Le «3 domande di prova» da sole sono la regola peggiore per gli errori gravi**: con 4 opzioni si indovina. Servono come conferma, non come prova.
- Domande ripetute invece che nuove: gli errori di `Concetti` salgono (46 / 24 / 9%).
- Per argomento l'errore si somma: col 10% per concetto, su 8 concetti c'è almeno un falso «lo sai» nel **57%** dei casi (se indipendenti).

**Soglia proposta.** «Lo sai, forse» = `Concetti` in consolidamento o meglio. Non toglie mai la spiegazione: mette le domande prima. Tutto il resto = lezione di oggi.

## 4. Che cosa fare, in ordine
| | Cosa | Peso stimato | Che cosa si toglie |
|---|---|---|---|
| A | Spiegazione e domande in una chiamata, separate da `===` come fa già la rispiegazione | ~+0,3 KB in testo-wind.js (523 B liberi) | una chiamata su due |
| B | Stato per unità, ricomposto da `statq`, lezioni e carte con `Concetti.stato` | ~+0,6 KB (studio-nuovo.js ha 73 B liberi: serve il ramo di A) | i 4 stati nuovi del progetto |
| C | Concetto «forse lo sai»: prima le domande; tutto giusto → avanti, errore → rispiegazione. Tasto «Spiegamelo» sempre | ~+0,4 KB in lezione.js (669 B liberi) | la forma «Da rinforzare» |
| D | Crea piano: «Partenza» parte da «Automatica» | da misurare | «Ripasso» e «Raffinamento»; resta «Tutto da zero» |

Mio tempo: 30–40 minuti a pezzo, di cui 15–20 di controlli automatici (pre-push 2–6 min, CI 12–14), sui giri di oggi. La prova alla cieca è a parte. Cartella della Biblioteca come fonte: lavoro separato, non dà lo stato.

**Per stato (quelli che esistono già)**
- non verificato, da studiare: lezione di oggi.
- da consolidare: lezione di oggi; i punti fragili hanno già un passaggio in più (`TestoWind.studente`).
- in consolidamento, consolidato: domande prima. Mai «niente lezione»: consolidato è affidabile ma trova solo il 13% di chi sa.

## 5. Dove contesto il progetto
- **Quattro stati nuovi:** doppione di `Concetti.stato`, con altri nomi per le stesse cose.
- **Stato per argomento:** troppo grosso, vedi il 57%. All'argomento si mostra «5 concetti su 8 già solidi».
- **Da rinforzare:** complica la lezione per il 5–7%.
- **Da ripassare:** se la lezione c'è già, basta «Rifai errori», a 0 token.
- **Livello uguale per tutto il piano:** qui il progetto ha ragione. I moltiplicatori 1 / 0,55 / 0,35 (`07-pianificatore.ts:173`) tagliano quasi metà dei minuti su una dichiarazione. È il difetto più serio, e riguarda il calendario, non i token.

## 6. Prova prima del codice
1. **Soglie sui dati veri, 0 token.** Uno script legge la copia dei dati sul computer dell'utente. Per ogni risposta calcola lo stato che c'era prima e guarda se poi è stata giusta. Esce solo una tabella di numeri. **Si va avanti se**, fra i concetti «forse lo sai», le risposte giuste sono almeno l'80% e il limite basso dell'IC95% supera il 70%. Servono anche almeno 20 concetti (aggiunto prima di vedere dati veri). Pronto e provato solo su dati finti: `crea_soglie.mjs` crea una pagina unica, senza rete, che legge il backup dell’app e mostra solo numeri; prova in `prova_soglie.py`. Su iPad serve un indirizzo da aprire in Safari: un file `.html` locale lì può aprirsi in anteprima senza funzionare (non provato).
2. **Una chiamata contro due, alla cieca.** 3 materie, IT ed EN, 24 schermate in coppia. Giudici che non sanno quale è quale: fedeltà, chiarezza, domande valide. Passa se la fedeltà non scende di oltre 3 punti; 24 coppie bastano per vedere un difetto grosso, non uno piccolo. Soglie complete, volumi e i due rischi che qui mancavano (domande perse dopo `===`, attesa del testo): `livello-per-argomento/PROTOCOLLO.md`; banco in `prova_unica.py`, collaudato con risposte finte.
3. **Domande prima contro lezione piena, sull'utente.** Concetti «forse lo sai» divisi a caso fra le due forme, poi 3 domande nuove dopo 7 giorni. Limite: per vedere 80% contro 65% servono circa 138 risposte per forma, per 80% contro 70% circa 293. Prima dell'11/01 è improbabile arrivarci: darebbe un indizio, non una prova.

**Consiglio.** Prima il punto 1 e la prova di A. B e C solo se le soglie reggono sui dati veri. Per l'esame dell'11/01 conviene non cambiare la forma delle lezioni adesso.
