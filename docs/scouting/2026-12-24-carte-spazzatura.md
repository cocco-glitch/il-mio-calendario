# Carte spazzatura di «Aggiorna da Drive»: come riconoscerle (studio, 24/12/2026)

Solo studio, chiesto da B. Niente codice nell'app prima del sì dell'utente.

## Il difetto
Nella versione online (0.90.0), «Aggiorna da Drive» su un mazzo nato da **un solo** file .md o .json rilegge il file come tabella. Nascono carte come «}», «mazzo: Eco», «f: Dove si trova il ribosoma?», mezze risposte usate come domande. Corretto sul ramo, non ancora online: la correzione evita quelle nuove, non toglie quelle già nate.

## Misura
App online vera: importa, 3 ripassi per carta, «Aggiorna». Poi app corretta e di nuovo «Aggiorna». Tre carte buone, IT ed EN, dati inventati, Drive finto.

| File | Dopo «Aggiorna» online | Dopo l'app corretta | Spazzatura riconosciuta | Buone scambiate per spazzatura |
|---|---|---|---|---|
| .md «domanda :: risposta» | 3 buone + 3 | 3 buone con i ripassi + 3 | 3 su 3 | 0 |
| .md con --- e === | 3 buone + 2 | 3 buone con i ripassi + 2 | 2 su 2 | 0 |
| .json su più righe | **0 buone**, 5 | 3 buone, **2 senza ripassi** + 4 | 4 su 4 | 0 |
| .json su una riga | 2 buone + 1 | 3 buone, **1 senza ripassi** + 1 | 1 su 1 | 0 |

Con il JSON i ripassi veri passano alla carta rovinata: 3 carte buone su 6 ripartono da zero.

## Come si riconoscono
Non dalla forma del testo («}» è facile, «A shortage → often» no): una regola sul testo cancellerebbe carte vere. Si rilegge il file da Drive in due modi, quello giusto e quello sbagliato di prima. È spazzatura la carta che esce **solo** dalla lettura sbagliata, con domanda e risposta identiche. Vale per ogni materia e lingua, senza elenchi di parole.

Limiti:
- serve il file. Se è stato cambiato dopo l'aggiornamento sbagliato, le carte nate dalla versione vecchia non si riconoscono: restano, e si tolgono a mano;
- una carta spazzatura corretta a mano dallo studente non è più identica: resta, ed è giusto così;
- misurato su 4 file inventati, non sui mazzi veri dell'utente.

## Proposta
Dentro «Aggiorna da Drive», nessun pulsante nuovo: se trova spazzatura, un riquadro «N carte nate da un errore di lettura» con l'elenco, «Togli» e «Lascia». «Togli» le elimina con «Annulla» e, dove la carta rovinata contiene la domanda buona per intero, rende i ripassi alla carta buona. Circa 30 righe in `07-importacarte.ts` e un test; `studio-verifica.js` ha posto.

## Decisione per l'utente
Aggiungere il riquadro? Consiglio: **solo se ha usato «Aggiorna da Drive» su un .md o un .json singolo**. Se non l'ha mai fatto non ci sono carte da togliere, e il riquadro sarebbe codice inutile.
