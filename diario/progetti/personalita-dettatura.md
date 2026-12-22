# Personalità e dettatura di Wind: analisi e scheda (B, notte 22→23/12)

Campione: 26 lezioni vere, 115 concetti, 752 paragrafi, 371.896 caratteri. Niente testo delle lezioni in questo file oltre a frammenti brevi.

## Misure
| Difetto | Quanti | Causa in main a531a793 |
|---|---|---|
| «Paragone» di Wind presente (indizio del carattere) | fisica 8/20 concetti, biologia dello stesso periodo 17/26 | `conCarattere` (07-ia.ts) rifà la spiegazione SENZA carattere se `Locale.fedele` trova un numero non nelle pagine. Provati e bocciati: «10⁷» e «10^7» con pagina «107», «(3.21)», «9,81» dentro «Ti serve sapere», «i passaggi sono 3» |
| «non posso spiegarlo / le pagine non dicono» | 50 frasi certe (177 candidate) | prompt: «Se le pagine non bastano, dillo» |
| Errori vecchi fuori tema (Hardy-Weinberg in Cinematica) | 21 | `memoria(c)`: mette comunque gli errori recenti, anche se le pagine non ne parlano |
| «il libro / il testo / le pagine» | 384 (3,3 per concetto) | nessuna regola |
| Inglese tra parentesi con libro italiano | almeno 70, di cui 11 uguali alla parola («motore» (motore)) | prompt: «termini tecnici anche in originale» sempre |
| Paragrafi già detti in un concetto prima (≥25% di 5-grammi) | 21 | «Già spiegati»: solo i titoli, senza testo né divieto |
| Numeri di formula letti a voce («(3.21)») | 45 | nessuna regola |
| Simboli che la voce riceve crudi | + 158, _ 153, ₂ 79, / 51, ₁ 51, ₀ 43, % 39, − 32, ℓ 30, ₃ 27, ½ 21, ° 19, → 15, ′ 10, § 6, µ 5, ∫ 2… | `Locale.parlabile` |
| Parole incollate | «omega al quadratoR», «d al quadratox» | `parlabile`, potenza seguita da lettera |
| Glossa ripetuta a voce | «delta (delta)», «alfa («alfa»)», «theta («teta»)» | simbolo tradotto e poi glossa |
| Lettera cirillica dentro una parola italiana («fagо») | 1 | battitura del modello |

## Le due formule
1. TESTO: contesto prima, richiami dal testo vero, silenzio su quello che manca, controllo a 0 token dopo.
2. VOCE: ogni simbolo ha una lettura; una glossa uguale alla lettura si toglie; una pausa breve intorno a una formula lunga.

## Base di partenza (prompt di main a531a793, spiegazioni scritte da Claude Sonnet, giudici ciechi Haiku e Sonnet)
| Misura | Pagine pulite (30) | Prova dura (8): formule perse, pagina troncata, errori vecchi fuori tema |
|---|---|---|
| Carattere riconosciuto (caso 1 su 5) | 19/30 | 4/8 |
| Riscritte senza carattere | 0/35 | 2/8; con le stesse 35 e formule tolte dalle pagine: 15/35 |
| Frasi su ciò che manca, per concetto | 0 | 1,0 |
| Termini non spiegati | 1,43 | 1,5 |
| Paragrafi già detti prima | 1,33 | 1,75 |
| Frasi superflue | 1,7 | 1,88 |
| Chiarezza (1-5) | 4,0 | 4,0 |

Limiti: giudici della stessa famiglia del modello che scrive; fonte OpenStax tradotta, non il libro dell'utente; nessun ascolto vero.
