# N59.2 · Funzioni che la nuova Home chiama

26/12/2026, sessione G. Base: `7682be83` (unione di `39a488e4`). Righe lette nel codice, non a memoria.
Regola: la Home nuova è solo vista. Legge lo stato con le funzioni qui sotto e per agire chiama quelle che ci sono.

## Riquadri

| Riquadro | Cosa legge | Cosa chiama al tocco |
|---|---|---|
| **Adesso** | `sessioneAperta` `07-studiaora.ts:13`, `voceDaRiprendere` `:14`, `StudiaOraUI.adesso` `su-richiesta/07-studiaoraui.ts:203` | `StudiaOraUI.studia` `:228` (Inizia), `apriStudiaOra` `07-studiaora.ts:15` (altra durata), `apriSessione` `:16` (riprendi) |
| **Oggi** | `studioDiOggi` `07-studio.ts:784`, `stepDiOggi` `08-viste.ts:180`, `Studio.nomeVoce` `07-studio.ts:304`, `etichettaProva` `:780`, `coloreMateria` `:98` | si apre in rami |
| **Esame** | `esameVicino` `08-viste.ts:178`, `esamiNoti` `07-studiaora.ts:65`, `Studio.pianiAttivi`, `Studio.stepFatto` `07-studio.ts:324` | `apriPreparazione` `07-studiaora.ts:17`, `MenuLungo.esame` |
| **Rimaste indietro** | `Studio.inRitardo` `07-studio.ts:346` | si apre in rami; «Sposta» = `apriRipianifica(piano)` `07-ripianifica.ts:113` |

## Rami di «Oggi»

| Ramo | Funzione di oggi | Riuso |
|---|---|---|
| Voce del piano | `apriVoceGiorno` `07-studio.ts:798`; azioni `MenuLungo.voce` `08-lungo.ts:153`; spunta `Studio.segnaStepAMano` `07-studio.ts:337` | intero |
| Simulazione, verifica, revisione | `avviaProva` `07-studio.ts:750` | intero |
| Evento e promemoria | `occorrenzeDelGiorno` `03-modello.ts:1183`, `rigaOcc` e `rigaTaskIn` `08-viste.ts` | intero |
| Ripassi di oggi | `CodaRipasso.dovuti` e `.conta` `07-coda.ts` | intero |
| Quiz da riprendere | `quizDaRiprendere` `07-quizsessione-tipi.ts:29` | intero (dà già la riga) |
| Mattino e sera | `rigaRituali` `07-chiusura.ts:36` | intero (dà già la riga) |
| Avvisi | `avvisiOggi` `08-viste.ts:190` (giorno troppo pieno, modalità esame, com'è andato l'esame) | intero |
| Nessun dato | `iniziaIn3Passi` `08-viste.ts:261` | intero |

## Niente da separare (corretto il 26/12, dopo la prima stesura)

La prima stesura chiedeva di separare tre funzioni dalla vista. Scrivendo la Home si è visto che non serve: nessun file esistente cambia, tranne l'aggancio.

1. **Ritardo.** `Studio.inRitardo` dà solo le voci. La Home le ritrova nei piani e ne prende piano e giorno. Quali siano in ritardo lo decide sempre e solo `inRitardo`.
2. **Adesso.** La prima attività si legge da `StudiaOra.componi(minuti)`, la stessa funzione che «Inizia» usa per avviare la sessione. Il titolo grande dice quindi ciò che parte davvero.
3. **Impegni.** `occorrenzeDelGiorno` e `taskDelGiorno` ci sono già. Gli scaduti si filtrano con `taskScaduto`, come in `agendaOggi`: è l'unica riga ripetuta.

## Giornata piena

Con tre piani finti la giornata ha 22 attività. Oltre 7 righe «Oggi» si divide in mattina, pomeriggio, sera e senza orario, ognuna con il suo conto.
Dentro una parte ancora piena, i ripassi da 5 minuti stanno in un blocco solo. La prova R3 controlla che la somma delle parti faccia il totale dell'app.

## Una risposta sola (regola di B, 26/12)

«Adesso» e l'attività in evidenza dentro «Oggi» sono la stessa. Decide il motore (`StudiaOraUI.adesso`, `StudiaOra.componi`), perché è ciò che «Inizia» avvia davvero.
Con una sessione aperta vale la sua attività corrente. Se il motore non propone niente, vale la prima attività di oggi non fatta, anche con l'orario già passato.
L'ultimo caso esiste davvero: con 13 lezioni da fare e senza domande pronte il motore risponde 0 minuti (prova R12).

## Peso (26/12, gzip 9)

- `app.js`: 308.007 → 308.138 B, tetto 308.224: restano 86 B.
- `rami.js` 4,1 KB (tetto 4,5) e `home-nuova.js` 5,3 KB (tetto 6), stili compresi.
- A interruttore spento non si eseguono e i loro stili non entrano nella pagina. Il service worker li scarica comunque in sottofondo, come tutti gli altri pezzi.
