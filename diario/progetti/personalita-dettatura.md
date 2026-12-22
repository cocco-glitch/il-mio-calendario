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

## Errori di battitura e di contenuto nelle 26 lezioni (Claude Sonnet come correttore, 706.733 caratteri con domande e rispiegazioni; 79 segnalazioni, tutte con frase vera; circa 60 giuste, le altre discutibili)
Tipi: refusi («ssature» 5 volte, «allelich», «carboossilico», «Methanoarcina», «Creutzfeldt-Jacob» per Jakob), accordi («fibre amielinica»), glossa uguale alla parola, «v_o» al posto di «v₀» (9 volte), una lettera cirillica.
Errori di CONTENUTO, controllati nel contesto (conoscenza generale, non il libro dell'utente: da confermare lì):
1. CINEMATICA › Moto parabolico: «retta tangente [alla curva spazio-tempo] la cui inclinazione dà l'accelerazione». Dà la VELOCITÀ; l'accelerazione è la pendenza del grafico velocità-tempo.
2. Tecniche per l'identificazione › Mutazioni genomiche: «zigote con un corredo cromosomico in più (trisomia)». È UN CROMOSOMA in più; un corredo intero in più è la triploidia.
3. Membrane biologiche › Raft: chinasi Src «proteina acetilata». È ACILATA (ancorata con un acido grasso). Sta anche nella spiegazione di una domanda.
4. PRISMA › ECG, EEG, EMG: «elettromielografia». EMG = ELETTROMIOGRAFIA.
Da controllare sul libro: anticodone della selenocisteina «3'–AGU–5'» (atteso 3'–ACU–5'); «fino a un massimo di 40 kb» (forse minimo).
Le lezioni salvate NON sono state toccate.

## Pronuncia, giro su tutte le 2.492 frasi (claude/pronuncia 85d62af0)
829 dette diversamente, 0 segni meno persi, 8 frasi con un simbolo crudo (5 innocue).

## Giro 1 sul ramo di A (0c06cab), 22/12 21:55Z — prima → ora
| | 30 pulite | 8 dure |
|---|---|---|
| Carattere riconosciuto | 19 → 25 | 4 → 8 |
| Diretto | 4/6 → 2/6 (scambiato per Coach) | – |
| Frasi su ciò che manca | 0 → 0 | 1,0 → 0 |
| Termini non spiegati | 1,43 → 0,43 | 1,5 → 1,12 |
| Già detto | 1,33 → 1,3 | 1,75 → 2,38 |
| Frasi superflue | 1,7 → 2,03 | 1,88 → 3,25 |
| Fatti non nelle pagine | 0,23 → 0,67 | 0,25 → 1,88 |
| Chiarezza (1-5) | 4,0 → 3,97 | 4,0 → 3,75 |
Rifiutate da Locale.fedele con formule perse: 15/35 → 5/35.
Un primo conteggio (19/30, chiarezza 2,7) era SBAGLIATO: il banco si fermava a 4 giri e giudicava «SEGNAPOSTO». Corretto (16 giri, si ferma se trova un segnaposto).
Causa delle ripetizioni: due concetti condividono la pagina e il primo racconta anche la parte del secondo. 9 correzioni mandate ad A.

## Carattere FUORI dalla lezione (50 testi: 15 quiz, 10 rispiegazioni, 10 commenti, 15 chat; a caso = 10)
Online oggi → ramo e719bea: 28 → 33 (differenza NON certa con 50 prove). Quiz 5 → 6/15, rispiegazione 8 → 7/10, commento 3 → 7/10, chat 12 → 13/15. Ironico 3/10 in entrambi.
Causa nel quiz: «tono didattico chiaro» fisso accanto al carattere. Punto 10 mandato ad A; bersaglio ≥ 38/50, Ironico ≥ 6/10.
Banco: scratchpad lezioni/fuori.py (i prompt di rispiegazione, commento e chat sono ricopiati dal codice, il carattere e il prompt del quiz escono dall'app vera).

## Giro 2 sul ramo di A (12c3567), stessi concetti e giudici
| 30 pulite | Oggi online | Giro 1 | Giro 2 | Bersaglio |
|---|---|---|---|---|
| Carattere riconosciuto | 19 | 25 | 21 (Diretto 0/6, gli altri 21/24) | 26 |
| Già detto | 1,33 | 1,3 | 0,57 | 0,7 |
| Frasi superflue | 1,7 | 2,03 | 1,5 | 1,2 |
| Fatti non nelle pagine | 0,23 | 0,67 | 0,0 | 0,3 |
| Termini non spiegati | 1,43 | 0,43 | 0,83 | – |
| Chiarezza | 4,0 | 3,97 | 4,0 | – |
| Battute | 2.248 | 2.267 | 1.928 | – |
Duro senza Diretto (8): già detto 1,75 → 2,38 → 0,25; superflue 1,88 → 3,25 → 2,25; frasi su ciò che manca 1,0 → 0 → 0.
Formule perse: buttate 15 → 5 → 9 su 35 (testi diversi a ogni giro); nell'app la riscrittura tiene il carattere.
Il Diretto è peggiorato per una mia regola (vietati anche i verdetti secchi senza verbo). Ritocchi mandati ad A, poi giro 3.

## Fuori dalla lezione, 100 testi per versione (e6e9bb9): online oggi 55 → 67
Quiz 12 → 16/30, commento 6 → 14/20, rispiegazione 14 → 15/20, chat 23 → 22/30. Amichevole 15 → 18, Professore 15 → 18, Ironico 7 → 11, Diretto 12 → 12, Coach 6 → 8 (su 20).
Limiti: 3 domande ripetute, quindi le prove non sono indipendenti; il guadagno sul totale è probabile, non certo; quello sul commento è netto. Gli asterischi nelle spiegazioni del quiz si vedevano a schermo: tolti.
Ritocco del Coach mandato ad A (l'azione porta il ragionamento, non solo la chiusura).
