# R44: due finestre, una cancella i dati o cambia account (26/12/2026)

Fuori dalla suite: è un banco di misura, non un test. Drive e Google sono finti. `src/` non è toccato: le due bozze di cura sono in `cura-*.diff`.

## Difetto
Finestra di UNO ferma più di 3 s (misurato 3,3 e 4,5 s; con 2 s no) mentre un'altra finestra entra con DUE. Al risveglio la prima:
1. avvisa le altre (`annuncia({ r })` in `DB.salva`) prima di aver controllato qualcosa;
2. scrive sul disco, perché il segno `imc-svuotato` che legge è ancora quello vecchio.

La finestra di DUE riceve l'avviso, salva quei record come suoi e li carica nel Drive di DUE. Nel Drive di UNO la modifica non arriva mai e non viene detto niente.
Lo stesso avviso, arrivato in ritardo, è la causa dei rossi rari di `riparo_schede` (6 su 96 sotto carico, 7 su 96 in un altro giro).

## Misure (48 giri per caso, salvo dove è scritto)
| Caso | Oggi | Con la cura |
|---|---|---|
| `cambio-lenta`: finestra ferma 4,5 s, entra DUE | fuga 16 su 16 | fuga 0 su 48, modifica persa ma detta |
| `cambio-lenta-inverso`: dato di DUE nel Drive di UNO | 0 su 12 | 0 su 12 |
| `cambio`: scritture ogni 2 ms, nessun blocco | fuga 0 su 48 | fuga 0 su 48 |
| `cancella-lenta` | tornato 16 su 16 | 0 su 48 |
| `cancella-saluto`: `ciao` in ritardo di 6 s | tornato 16 su 16 | 0 su 48 |
| `cancella-avviso`: avviso letto 250 ms dopo | tornato 14 su 16 | 0 su 48 |
| `cambio-uso` e `cancella-uso`: una scrittura ogni 3 s | 0 su 48 e 0 su 48 | non misurato |

Un pezzo alla volta (12 giri): senza il controllo negli avvisi la fuga torna 12 su 12, senza quello nel database torna 12 su 12.

## Cura provata
Un record `~epoca` nell'archivio `records` (nessun cambio di versione del database). Chi svuota lo cambia nella stessa transazione. Ogni salvataggio lo rilegge nella propria transazione e, se è cambiato, la annulla e la finestra si ricarica.
Ogni avviso fra finestre porta l'epoca di chi scrive: con un'epoca diversa si scarta. Un avviso senza epoca (versione di prima) vale 0.
- `cura-due.diff`: +165 B in app.js, 6 B liberi.
- `cura-due-cestino.diff`: anche la modifica rifiutata va nel cestino dell'account che l'ha scritta: +238 B, 67 B oltre il tetto.
- Costo di un salvataggio: 0,30 ms prima e dopo (mediana di 8 giri da 150).

## Limiti
- La versione di prima, aperta accanto e ferma più di 3 s, scrive ancora: il suo codice non conosce l'epoca (16 su 16 col prototipo).
- `DB.rimuovi` non controlla l'epoca.
- Solo Chromium, su Linux. Safari non è provato.
- Il cestino di UNO resta sul dispositivo anche dopo «Cancella i dati»: per quel caso va deciso se è giusto.

## Uso
`IMC_TEST_DIST=<build> python3 giri.py cambio-lenta 6 8`. Modi: `cambio` o `cancella`, più `lenta`, `saluto`, `avviso`, `muta`, `inverso`, `rientro`, `uso`, `vecchia`. `MS` = durata del blocco. `TRACCIA=1 python3 banco.py cancella-avviso 1` stampa chi scrive e quando.
