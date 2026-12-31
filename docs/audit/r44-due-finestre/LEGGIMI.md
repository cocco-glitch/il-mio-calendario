# R44: due finestre, una cancella i dati o cambia account (26/12/2026)

Fuori dalla suite: è un banco di misura, non un test. Drive e Google sono finti. La cura è in `src/` dal 26/12 sera (test permanente: `test/due_finestre.py`); `cura-*.diff` sono le due bozze di partenza, tenute per le misure fatte prima.

## Difetto
Finestra di UNO ferma più di 3 s (misurato 3,3 e 4,5 s; con 2 s no) mentre un'altra finestra entra con DUE. Al risveglio la prima:
1. avvisa le altre (`annuncia({ r })` in `DB.salva`) prima di aver controllato qualcosa;
2. scrive sul disco, perché il segno `imc-svuotato` che legge è ancora quello vecchio.

La finestra di DUE riceve l'avviso, salva quei record come suoi e li carica nel Drive di DUE. Nel Drive di UNO la modifica non arriva mai e non viene detto niente.
Lo stesso avviso, arrivato in ritardo, è la causa dei rossi rari di `riparo_schede` (6 su 96 sotto carico, 7 su 96 in un altro giro).

## Cura (in `src/`)
1. **Epoca nell'archivio** (`~epoca` in `records`, la versione del database non cambia). Ogni scrittura e ogni rimozione la rilegge nella propria transazione: se è un'altra, si annulla.
2. **Ogni avviso fra finestre porta l'epoca**: con un'altra si scarta.
3. **La copia d'emergenza** (`imc-non-salvati`) porta epoca e account di chi l'ha scritta. Senza questo pezzo la fuga restava (3 su 3) con la finestra chiusa appena si sveglia o col disco che rifiuta la scrittura.
4. **Chi cancella cambia l'epoca prima dell'ultima rilettura del disco**, non insieme allo svuotamento. Senza, col blocco di 3,0 s, 2 giri su 48 perdevano la modifica in silenzio. Se la cancellazione si annulla torna l'epoca di prima.

A cambio di account ciò che non si è salvato va nel cestino di chi l'ha scritto, e l'avviso dice dove. Con «Cancella i dati» si dice soltanto.

## Misure sulla forma finale (26/12, Chromium su Linux, Drive e Google finti)
| Soglia di D | Caso | Risultato |
|---|---|---|
| R1, R3, R6 | finestra ferma 3 s | 48 su 48: 44 DUE fermato e niente perso, 4 entrato con 0 fughe, detto, ripristino uguale |
| R1, R3, R5, R6 | 5, 10 e 30 s | 48 su 48 ciascuno: 0 fughe, 0 inverse, detto, ripristino dai tasti uguale |
| R1, R3 | chiusa appena si sveglia | 48 su 48 |
| R2 | «Cancella i dati», finestra ferma o cancellazione chiesta da quella ferma | 0 tornati su 48 e 0 su 48, nessuna copia |
| R4 | che cosa vede DUE: dati, backup, copie, Cerca, Drive, disco, record letti da Wind | 0 su 144 (5, 10, 30 s) |
| R6 | 48 cambi normali | nessun avviso, nessuna copia inutile |
| R7 | tre finestre, due ferme | 24 su 24 |
| R8 | disco che rifiuta: subito, dopo la scrittura, o a chi entra | 20 su 20 ciascuno: 0 fughe, 0 perdite mute, riparte |
| R9 | 200 modifiche; due finestre dello stesso account | record uguali; 160 scambi su 160 |
| R10 | 500 salvataggi × 8; apertura con 5.000 record × 32 | +0,10 ms (4,60 → 4,70); 385 → 385 ms |
| R11 | `riparo_schede`, 8 in parallelo | 96 su 96 (prima: 6 e 7 rossi su 96, causa: un avviso arrivato dopo la cancellazione) |
| R12 | archivio di oggi aperto con la nuova; app vecchia che legge una copia firmata | record uguali; 20 su 20 |
| in più | svegliata fra rilettura e svuotamento; cancellazione annullata | 24 su 24; 24 su 24 |

## Limiti
- **L'app di prima, aperta accanto e ferma più di 3 s, fa ancora la fuga: 16 su 16.** Il suo codice non conosce l'epoca. Finisce quando ogni finestra aperta è aggiornata.
- Una voce della copia d'emergenza senza firma e senza account (chi non era mai entrato con Google) rientra sempre: di chi sia non si può sapere (limite accettato da B).
- L’app di prima, se rilegge una copia firmata, può tenersi (dal codice, non misurato) il campo `~di` (epoca e indirizzo di chi l'ha scritta) dentro il record, che resta nei dati di quella persona.
- Il cestino di UNO resta sul dispositivo dopo il cambio di account: DUE non lo vede dall'app, ma non è cifrato; chi apre gli strumenti del browser lo legge.
- Safari non è provato. In CI il gruppo «Fumo WebKit» fa i tre casi principali, ma è il WebKit di Playwright su Linux: non sospende le pagine come iPhone e iPad.
- R8 è simulato (la scrittura viene annullata o rifiutata). `Storage.overrideQuotaForOrigin` non blocca IndexedDB: un record da 4 MB si scrive lo stesso, quindi una prova basata su quella passerebbe sempre.

## Uso
`BANCO=soglie.py IMC_TEST_DIST=<build> PRIMA=<build di prima> MS=5000 python3 giri.py fuga 8 6`; i modi sono in testa a `soglie.py`. `uso.py` per R9, R10 e R12, a macchina libera. `banco.py` è il primo banco, con cui si è trovata la causa: `IMC_TEST_DIST=<build> python3 giri.py cambio-lenta 6 8`.
