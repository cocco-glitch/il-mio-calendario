# Scouting — Registro locale degli errori (accorgimento 6, Ondata 1) (06/12/2026)

## Domanda
Quando qualcosa si rompe sul telefono o sull'iPad dell'utente (salvataggio fallito, IndexedDB che non si apre, chunk non caricato, AI in errore), oggi la traccia si perde. Serve un registro **solo locale** (nessuna telemetria) che sopravviva al riavvio, non contenga dati personali o chiavi, e si possa esportare da Altro per diagnosticare il guasto.
Criterio misurabile: un errore provocato in Chromium (globale, di confine, all'avvio) compare nel file esportato dopo un ricaricamento, con versione, schermata, confine e ora; 0 chiavi o testi dell'utente nel file (test con chiavi finte `AIza…`, `gsk_…`, `sk-…`, `Bearer …`, `?key=`).

## Già nel progetto
- `Registro` in `src/09-main.ts:73` (04/12, blocco su iPad): `localStorage['imc-registro']`, **ultime 30 righe** tra tocchi e errori, ascolta `error` e `unhandledrejection`; usato da `09-main.ts:160` (confine d'errore della vista) e `:438` (avvio fallito).
- «Segnala un blocco» in Altro › I miei dati (`08-viste.ts:525`) → `Aiuti.segnala()` (`su-richiesta/07-aiuti.ts:96`): condivide o copia versione + userAgent + registro.
- `IA.rigaDiagnostica()` (`07-ia.ts:382`): riassunto dell'uso dell'AI nella sessione.
- Schermata «L'app non è riuscita ad avviarsi» (`09-main.ts:436`) con «Riprova» e «Scarica una copia dei dati», ma senza il registro.
- 100 `console.warn/error` in 44 file: oggi non arrivano al registro.

Limiti misurati del registro attuale:
1. 30 righe condivise con i tocchi: un errore esce dopo 30 tocchi.
2. Solo il messaggio (99 caratteri): niente stack, niente confine, niente conteggio delle ripetizioni.
3. Registra il testo dei pulsanti: può contenere titoli di appunti o di libri. Nessuna redazione: un errore di rete Gemini può contenere `?key=AIza…`.
4. Scrive su localStorage a ogni tocco (sincrono).

Vincolo: app.js ha 442 B di margine sul tetto di 306 KB (decisione utente: tetto invariato fino ai test ad app finita).

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Sentry (SDK JS) | Eventi d'errore + «breadcrumb» (ultime 100 azioni), lista di chiavi sensibili oscurate, hook `beforeSend`/`beforeBreadcrumb` | Separazione errori/azioni; redazione per chiave; avvertimento esplicito: «non loggare dati personali se i log finiscono nelle breadcrumb» | Telemetria verso server esterno (esclusa qui); AI «Seer» per la causa [?] | docs.sentry.io options, sensitive-data [C] |
| Obsidian | Comando «Show debug info» → «Copy to clipboard»: versione, sistema, plugin | 1 tocco, l'utente vede cosa copia | Niente storico degli errori: serve la console sviluppatore | forum.obsidian.md [D] |
| Anki | Finestra d'errore con traceback + «Copy Debug Info» (versioni, add-on attivi) | Il report nasce nel momento del guasto | Spesso solo «Unknown error»; il pulsante stesso ha bloccato Anki 24.04/24.06 su macOS | forums.ankiweb.net [D] |
| Joplin | `log.txt` nella cartella profilo, livello debug con `flags.txt` | Storico completo | File cresciuto fino a GB; `log-database.txt` **conteneva il testo delle note** | joplinapp.org debugging [C]; discourse.joplinapp.org [D] |

## Cosa dice la ricerca
- Apprendimento: nessun effetto didattico diretto; il beneficio è indiretto (meno dati persi = meno studio rifatto). Dirlo è più onesto che forzare una citazione. [—]
- Ergonomia degli errori: euristica 9 di Nielsen «aiutare a riconoscere, diagnosticare e recuperare dagli errori» — messaggi in linguaggio semplice + via d'uscita. [D] (euristica d'esperto, non RCT)
- Privacy: principio di minimizzazione dei dati (GDPR art. 5.1.c): raccogliere solo il necessario. Il caso Joplin mostra il rischio concreto di un log che copia contenuti. [C]/[D]

## Valutazione
| Opzione | Efficacia diagnostica | Costo | Peso app.js | Rischi |
|---|---|---|---|---|
| A. Lasciare com'è | bassa (30 righe, niente stack) | 0 | 0 | errori persi, chiavi possibili nel testo copiato |
| B. Nuovo modulo separato | alta | ~4 h | +0,8–1 KB | **doppione** di Registro (vietato dalla regola ⭐) |
| C. **Estendere Registro** (due anelli, redazione, confini, export in chunk) | alta | ~3–4 h | +~0,5 KB, da compensare spostando codice in un chunk | redazione incompleta → test con chiavi finte |

## Proposta di fusione (C)
- Da Sentry: **errori separati dalle azioni** (anello errori 100 voci, anello azioni 30 voci) e redazione per schema (chiavi AI, `Bearer`, `?key=`, email). Avviso Sentry applicato: le azioni non registrano testo libero.
- Da Obsidian/Anki: un solo tocco per copiare/condividere, con **anteprima** di cosa esce (l'utente vede il testo prima di mandarlo).
- Da Joplin (lezione al contrario): tetto di dimensione (≤ 64 KB) e **mai** contenuti dell'utente.
- Nostro: campo **confine** (avvio, vista, idb, salvataggio, import, chunk, ai, rete, console, globale) e **conteggio** delle ripetizioni (stesso confine + messaggio → ×N, prima/ultima ora). Cattura di `console.error/warn` (100 punti in 44 file) senza toccarli uno per uno. Il registro sta in localStorage: funziona anche quando IndexedDB è rotto, il caso che più serve diagnosticare.
- Un'unica interfaccia: «Segnala un blocco» diventa «Registro errori (N)» in Altro › I miei dati; la schermata di avvio fallito guadagna «Copia il registro».

## Piano e tattiche
1. Test rosso `test/registro_errori.py`: errore globale, promessa rifiutata, `console.error`, confine vista, IDB finto rotto, chunk mancante → presenti dopo ricarica; 31 tocchi non cancellano l'errore; ripetizioni contate; chiavi finte oscurate; anteprima ed esportazione; schermata di avvio con «Copia il registro».
2. `Registro` (app.js): due anelli, `errore(confine, e)`, redazione, conteggio, stack ridotto a 3 righe `file:riga` dei nostri script. Compensare il peso spostando codice raro in un chunk (app.js ≤ 313.344 B).
3. Confini R1: `Registro.errore` in salvataggio fallito (`03-modello.ts`), ripiego IDB (`02-db.ts`), import backup, `caricaChunk`, errori AI finali.
4. UI ed export nel chunk `aiuti.js`: anteprima, Condividi/Copia/Scarica .txt, Svuota (con conferma).
5. Suite completa, Chromium a 360 px, tabella di allineamento ✅/🟡/❌.

## Decisioni per l'utente
1. Tocchi nel registro: (consigliato) solo il tipo di elemento e la schermata, **senza testo** · oppure testo tagliato a 30 caratteri e oscurato · oppure niente tocchi.
2. Cattura di `console.error/warn` nel registro: (consigliato) sì, con conteggio delle ripetizioni · oppure solo errori espliciti.
3. Interfaccia: (consigliato) «Segnala un blocco» diventa «Registro errori (N)» con anteprima, Condividi/Copia/Scarica, Svuota · oppure due voci separate.

## Fonti
- Sentry, Options (maxBreadcrumbs 100): https://docs.sentry.io/platforms/javascript/configuration/options/ [C]
- Sentry, Scrubbing Sensitive Data: https://docs.sentry.io/platforms/javascript/data-management/sensitive-data/ [C]
- Obsidian forum, «Show debug info»: https://forum.obsidian.md/t/properties-plugin-unable-to-type-accented-characters/64509/6 [D]
- Anki forum, Copy Debug Info: https://forums.ankiweb.net/t/need-help-for-debug-info/42280 · bug del pulsante: https://forums.ankiweb.net/t/bug-copy-debug-info-button-crashes-anki-24-04-and-24-06-3/50852 [D]
- Joplin, debugging: https://joplinapp.org/help/apps/debugging [C] · log con le note: https://discourse.joplinapp.org/t/log-database-txt-contains-notes/9418/6 · log senza limite: https://discourse.joplinapp.org/t/joplin-log-file-growing-without-limit/31118 [D]
- Nielsen, 10 Usability Heuristics (1994/2020) [D] · GDPR art. 5.1.c [C]
