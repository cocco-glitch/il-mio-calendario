# R73: due finestre, l'account cambia in una sola (27/12)

Base della patch: 38f2a91d. Si applica con `git apply`. Non è un commit pronto: mancano la prova in `test/`, WebKit e la suite completa.

## La regola
`stato.email` non si azzera mai da fuori: dice di chi sono i dati in memoria. Se il disco dice un altro account la finestra si segna **ferma** fino alla ricarica:
non sincronizza, non spedisce, non prende l'account nuovo. Se il disco non si legge è «non lo so»: quella volta non si fa niente.

## Dove si legge o si scrive l'account
Colonne: che cosa dice il disco rispetto alla memoria (UNO). «Nessuno» = finestra aperta senza account, sul disco DUE. (P) provato, (L) solo letto.

| Punto (righe di 38f2a91d) | Disco vuoto | Uguale | Diverso (DUE) | Finestra senza nessuno |
|---|---|---|---|---|
| nascita, 06-drive:116, controllo in finisci | ricarica (P) | niente (P) | ricarica, diventa DUE (P) | ricarica se nel frattempo entra qualcuno (L) |
| sincronizza:398 e dopo tokenValido:404 | ferma (P) | parte (P) | ferma (P) | ferma, poi ricarica (P) |
| legato:225, quindi firma, per() e l'invio:481 | NOLOGIN (L) | passa (P) | NOLOGIN, niente a DUE (P) | NOLOGIN (L) |
| login:556 e tocca:540 | ferma (P) | come oggi (P) | ferma (P) | si ricarica come DUE, Google che dice UNO è rifiutato (P) |
| primaDiUnire:414 e 447, entra() | non ci si arriva (P) | come oggi (P) | non ci si arriva (P) | non ci si arriva (P) |
| logout:581 | resta vuoto (P) | esce (P) | esce anche DUE, come oggi (L) | esce anche DUE, come oggi (L) |
| svuota: Privacy:107, dimenticaCartelle(true) | la finestra che cancella non si confronta (P) | idem (P) | idem (P) | idem (L) |
| firma acc in Stato.salva, 03-modello:704 | UNO, oggi nessuna firma (L) | UNO (P) | UNO, oggi DUE (L) | DUE, come oggi (L) |
| copia d'emergenza e cestino, firma():355, fermati:498 | UNO (L) | UNO (P) | cestino di UNO (P) | senza nome, come oggi (L) |
| record tolti, restano() in 02-db:108 | legge il disco, come oggi (L) | (P) | come oggi (L) | come oggi (L) |
| unione dei record da un'altra finestra, epoca in 02-db:57 e 72 | come oggi (L) | (P) | scartati se l'archivio è stato svuotato (P) | presi: stesso archivio (P) |
| chat del layout, 07-rami8chat:13 | UNO: accLocale resta dopo «Esci soltanto» (L) | UNO (P) | null: non salva (L) | null: non salva (L) |
| audio, foto e PDF in coda (per(): 07-proteggi:112, 07-allegati:144, 07-copiapdf:77) | restano in coda (L) | partono (P) | non partono (L) | non partono (L) |
| quiz, richiamo e sessione di studio (confrontano imc-email da sé) | «Account cambiato», come oggi (L) | (P) | come oggi (L) | come oggi (L) |

## Esiti in Chromium, Drive finto
| Caso | Oggi | Disegno di E delle 16:20Z | Questa variante |
|---|---|---|---|
| ferma 7 s con modifica non salvata: resta nel cestino | 8/8 | **0/8** | 44/44 |
| dati di UNO nel Drive di DUE (gli stessi giri e quelli senza modifiche) | 0 | 0/12 | 0 |
| «Esci soltanto» con Google lento: resta uscito | 2/2 | **0/2** | 5/5 |
| UNO esce e rientra mentre si scrive: il testo resta, la finestra riparte e lo spedisce | non provato | testo sì, **ripartenza no** 0/2 | 4/4 |
| una lettura che fallisce, tre di fila | non provato | si ricarica una volta 3/3 (una lettura) | nessun effetto 4/4; tre di fila: salta una sync 4/4 |

Le 18 prove sull'account passano (due_finestre 75, cambio_account 204, altro_account 66…), fatte prima dell'ultimo ritocco, la seconda lettura in `altrove()`.

**Attenzione:** una prima versione ricaricava senza aspettare `fermati()` e ha perso la modifica 1 volta su 4. Per questo c'è `Stato.fermo`.
