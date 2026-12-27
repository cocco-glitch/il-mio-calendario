# Disco pieno davvero (26/12/2026, Chromium su Linux, disco da 60 MB)

| Spazio libero | Modifica | A disco pieno, poi si chiude e si riapre |
|---|---|---|
| 0 byte | 1 KB | salva, 3 su 3 (copia d'emergenza) |
| 0 byte | 30, 100, 300 KB | persa, 2 su 2 ciascuna |
| 0 byte | 1 MB, 4 MB | persa, 3 su 3 e 1 su 1 |
| 300 KB | 1 KB, 1 MB, 4 MB | salva, 1 giro ciascuna |
| 300 KB | 7 MB | persa, 3 su 3 |

- **Due errori diversi.** A 0 byte Chrome rifiuta l'apertura dell'archivio (`QuotaExceededError`); con poco spazio e un record grande dà `DataError: Failed to write blobs (IOError)`. Nessuno dei due arrivava all'avviso «Memoria del dispositivo piena».
- **Liberando spazio senza chiudere** la modifica si salva da sola in circa 5 s: 10 su 10 per 30 KB, 1 MB e 4 MB; 3 su 3 per 7 MB. Se lo spazio manca a lungo i tentativi si diradano fino a uno al minuto, ma tornando nell'app si riprova subito (9 su 9).
- **Liberando spazio e chiudendo senza tornare nell'app** si perde: 9 su 9, anche da 30 KB. Per questo l'avviso dice «Non chiudere l'app. Libera spazio e torna qui: si salvano da sole.»
- **Cinque modifiche insieme**, tornando nell'app: tutte e cinque salve, 10 giri su 10.
- **Cinque tipi di dato** (`tipi.py`, 20 giri ciascuno, disco saturo): appunto, evento, progresso di studio, voto di una carta e foto da 300 KB; in più una foto da 7 MB con 300 KB liberi. 120 su 120: la frase compare, si rivede tornando senza aver liberato spazio, la modifica si salva al ritorno, l'avviso va via e alla riapertura il dato c'è. Una foto che non entra nel suo archivio resta dentro l'appunto, e si salva con lui.
- **In secondo piano** per 30 s, 5 min e 30 min (`dietro.py`, orologio simulato), poi spazio liberato e ritorno senza tocchi: 10 su 10 ciascuno.
- **Con Google collegato e in rete** (Drive finto, `riapre.py`): la modifica arriva su Drive a disco ancora pieno. Browser ucciso dopo la sincronia e app riaperta: 20 su 20 a spazio liberato, 20 su 20 a disco ancora pieno. Sul dispositivo c'era la versione vecchia, e non ha mai vinto. Chi scrive sull'appunto vecchio prima che la sincronia finisca li ritrova tutti e due, il secondo come «altra versione»: 5 su 5, provato solo sugli appunti.
- **Tre modifiche di fila** allo stesso appunto: resta l'ultima, 20 su 20. **Uso normale**: 0 falsi avvisi su 48.
- **Si perde** solo chi chiude l'app senza Google o senza rete, o prima che la sincronia sia finita.
- **Che errore dà il motore** (`motore.py`, 27/12). Chromium, 9 giri su 9: la scrittura in corso cade con `UnknownError` («… FILE_ERROR_NO_SPACE»), la riapertura dell'archivio con `QuotaExceededError`: l'app riconosce la memoria piena dalla riapertura, non dalla scrittura. A quota del browser esaurita la transazione dà `QuotaExceededError`. WebKit: lo stampa il passo «Disco pieno vero in WebKit» della CI (WebKit per Linux, non Safari su iPhone).
- Non provato: iPhone, iPad, un telefono vero. Il sistema può chiudere da solo un'app in secondo piano mentre si libera spazio: in quel caso si perde.
