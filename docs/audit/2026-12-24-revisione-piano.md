# Revisione del sistema «piano» (1.4), ruolo C, notte 23–24/12/2026

Provato in Chromium a 360 px, dati inventati (IT e EN), servizi spenti. **Verificata** = provata e senza difetti nei casi indicati, non «senza difetti in assoluto».
**Test** = resta un test nel repo; **a mano** = prova fatta stanotte con uno script, senza test nel repo.

## Difetti trovati

| N. | Gravità | Difetto | Stato |
|---|---|---|---|
| 1.4.a | media | salvataggio rifiutato: diceva «Piano ricalcolato» | corretto, test `ricalcola_ore` A10, anche per «Annulla» |
| 1.4.c | media | taglio 7, esame fra 3–5 giorni, fascia stretta: argomenti fuori senza motivo (19 → 14) | corretto, `piano_blindato` N11 |
| N1 | media | due piani, uno con l'esame domani: dava la colpa all'intensità | corretto, `piano_blindato` |
| N2 | media | «Crea piano»: −2 ore salvate, 0 e vuoto diventavano 3, 25 diventava 14 | corretto, `piano_campi` |
| N3 | media | «Crea piano»: orari al contrario, «0 h ci sono» senza dire perché | corretto, `piano_campi` |
| N4 | media | «Ricalcola» senza giorni: usava quelli di prima, «Ci sta tutto» | corretto, `piano_campi` |
| N5, N6 | bassa | «Ricalcola»: ore e orari sbagliati corretti in silenzio o senza motivo | corretto, `piano_campi` |
| N7 | bassa | esame entro 2 giorni: piano senza lezioni | corretto, `studio_minuzie` |
| N8 | bassa | esame fra 10 anni senza domande; il piano pesa 630 KB | si chiede oltre 2 anni, `piano_campi` |
| N9 | media | piano ripreso dalla pausa: 622′ con 6 ore scritte | si avvisa, con «Ricalcola…» a un tocco, `piano_campi` |
| N10 | media | due alleggerimenti insieme: 24 sovrapposizioni, 696′ con 9 ore | corretto, `piano_blindato` |
| N11 | media | 200 argomenti, processore rallentato 4 volte: anteprima finita in 41 s | 12,5 s, primo numero a 2,3 s; nessun test sui tempi |
| N12 | media | ripassi radi: vedi sotto | solo misurato, serve una scelta |

## Voci dell'elenco di C

| Voce | Esito |
|---|---|
| 5 «Togli materia»; 7 «Ricomincia» | verificate, a mano |
| 8, 9, 10, 11 date, ore, giorni e orari al limite | errori corretti, test |
| 13 obiettivo 1–4 | verificata a mano: ogni livello aggiunge ore e tipo di lavoro. Partenza «Ripasso»: non provata |
| 17 impegno aggiunto dopo | verificata a mano: Ricalcola lo evita |
| 21 esame lontano | errore N12 |
| 22 Ricalcola alle 20:40; 23 cambio dell'ora | verificate, a mano |
| 25 «Annulla» di «Da fare»; 26 «Mostra gli altri» | verificate, a mano |
| 27 taglio 5, poi 4, poi più ore | verificata a mano. Taglio 6 salvato: non provato (compare solo se gli altri non bastano) |
| 29 data cambiata nel foglio | verificata, a mano |
| 30 giorni, orari, sera, intensità | verificate una per una, a mano |
| 31 ordine con più piani | a mano, solo «corso»: cambia il piano aperto, non l'altro. Con l'AI: non provata |
| 34 app chiusa durante la conferma | verificata, test (pagina sostituita, non processo ucciso) |
| 36 200 argomenti | N11 |
| 37 ripresa dalla pausa | N9 |
| 39 Ripianifica con due piani AI | verificata a mano: 581′, 0 sovrapposizioni |
| 40 alleggerimento con ore condivise | N10 |
| 48 anteprima nell'artefatto | verificata: `ricalcola_anteprima` verde anche sulla build dell'artefatto (non dentro claude.ai) |
| 50 due finestre; versione vecchia dell'app | verificate a mano: stessi piani nelle due finestre; la versione prima di «Ricalcola» apre e ricalcola senza errori |
| 52 tastiera | a mano: tutti i comandi si raggiungono e hanno un nome. Lettore di schermo vero: non provato |
| 12 Calendar vero, 42 ore che tornano al gruppo, 43 esame passato, 44 avvisi di copertura, 47 service worker, 49 insiemi diversi di piani, 51 Safari vero | non provate stanotte |

## Voci solo di D

| Voce | Esito |
|---|---|
| ritardo di 1, 7 e 15 giorni | verificata a mano: nessuna sovrapposizione, mai oltre le ore |
| voce spostata a mano e poi ricalcolo | verificata a mano: nessuna voce doppia |
| ricalcolare due volte non cambia niente | verificata, a mano |
| proprietà su 260 piani a caso (62 con argomenti fuori) | 0 oltre le ore, 0 sovrapposizioni, 0 dopo l'esame o prima di oggi, 0 argomenti spariti, 0 casi con più ore e più argomenti fuori |
| memoria piena | 1.4.a |
| scansione, programma che taglia tutto, prerequisiti in cerchio, AI che fallisce, stessa voce da quattro punti, app aperta a mezzanotte, libro aggiunto dopo, backup a metà piano, stessi numeri in tutte le schermate | non provate stanotte |

## Domande di D su 84a4273f

- **Più piani, argomenti persi:** nell'app vera nessuna perdita. 48 combinazioni (2 e 3 piani, 4 fasce, 6 orari, Personalizzata) contro il pianificatore di
  4cd52926, prima delle ore nette: 0 peggiori, 21 migliori, argomenti fuori in tutto da 922 a 856. Le 59 perdite vengono dal banco, che divide le ore in quote fisse.
- **5 minuti fra piani diversi anche nei livelli 1–3:** provato e tolto. In 24 combinazioni non restano più blocchi attaccati, ma 4 combinazioni con fascia
  stretta perdono 1–2 argomenti (689 → 694 fuori in tutto). Resta un limite scritto; se la pausa conta più di quegli argomenti, è una riga.
- **Tre piani alleggeriti insieme:** 6, 9 e 12 ore, 0 sovrapposizioni, mai oltre le ore, «Annulla» rimette tutto. Test in `piano_blindato`.
- **Taglio 2, esame a 3 giorni, 9 ore, 60 argomenti (15 → 14):** non riprodotto. 60 piani a caso con quei valori: contro 4cd52926 mai meno, contro 1493da13 e 91bee8f2 uguali.
- **Memoria piena, app chiusa e riaperta:** il ricalcolo torna dalla copia d'emergenza, anche se la memoria è ancora piena; l'avviso con «Riprova» resta.

## N12: i ripassi si fermano troppo presto

Ogni argomento ha 4 ripassi, a distanze fisse dalla lezione (circa 1, 3, 8 e 17 giorni con lo Standard; 1, 2, 5 e 10 con l'Intensivo). Con 30 argomenti:

| Esame fra | Intervallo più lungo senza rivedere un argomento, mediana (Standard) | Intensivo |
|---|---|---|
| 30 giorni | 6 | 14 |
| 60 | 33 | 44 |
| 80 | 53 | 64 |
| 120 | 93 | 104 |
| 180 | 153 | 164 |

Il problema comincia già a 60 giorni, non a 80, ed è peggiore con l'intensità più alta. Nel conto non ci sono i 6 giorni finali di quiz cumulativi e
simulazioni, né le carte, che hanno la loro scadenza vera nei Ripassi.

**Proposta (non applicata):** dopo il quarto ripasso la serie continua raddoppiando la distanza (circa 36, 75, 155 giorni) fino alla settimana finale. Costo:
5 minuti per ripasso e argomento. Con 30 argomenti e lo Standard: +2,5 h con l'esame a 60 giorni, +5 h a 120, +7,5 h a 180, contro 10 h di ripassi di oggi.
Da misurare prima di applicarla: argomenti fuori con le ore strette. Nei piani pieni i ripassi in più cedono il posto alle lezioni.
**Alternativa:** distanza fissa di 21 giorni dopo il quarto. Più semplice, ma a 180 giorni costa circa 7 ripassi per argomento invece di 3.
