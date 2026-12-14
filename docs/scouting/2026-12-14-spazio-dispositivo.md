# Scouting — spazio del dispositivo e memoria piena (intervento C, 14/12/2026)

## Domanda
Lo studente non sa quanto spazio usa l'app né che alcuni file esistono solo sul telefono; quando la memoria è piena l'app se ne accorge tardi e senza dire perché. Criterio: spazio usato/concesso e protezione visibili in Dati e backup; ogni «memoria piena» nei salvataggi diventa un avviso con la causa e la via d'uscita (E2E `spazio_dispositivo`).

## Già nel progetto
- `navigator.storage.persist()` chiamato in silenzio all'avvio (`09-main.ts:474`) e da `PdfCache` (`07-studio.ts:400`); `estimate()` mai.
- Errori di spazio inghiottiti: PDF scaricati (`07-studio.ts:445`), allegati (`07-allegati.ts:56`), audio (`07-audio.ts:117`); i record danno solo «N modifiche non salvate».
- Mappa completa dei limiti: risposta del 14/12 (voce 92 dell'handoff).

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte |
|---|---|---|---|---|
| Impostazioni di iPhone (Spazio iPhone) | barra segmentata + elenco per app + consigli | numeri in GB, azione accanto al problema | nessun dettaglio dentro l'app | [C] Apple |
| Google Drive | «X GB di 15 GB usati», barra che cambia colore e testo «quasi pieno» | stato detto a parole | — | [C] Google |
| Chrome, impostazioni del sito | spazio usato dal sito + «Cancella dati» | per sito | nascosto | [C] Chrome |
| Anki | nessun misuratore; «Controlla database» | — | l'utente scopre il problema all'errore | [D] |

## Cosa dice la ricerca e gli standard
- WCAG 2.2, 1.4.1 «Uso del colore»: lo stato non può essere detto solo dal colore → parola accanto alla barra [C].
- WebKit «Updates to Storage Policy» (2023): quota per origine 60 % del disco nel browser e nelle web app sulla Home, 15 % nelle app con browser interno; `persist()` può essere concesso [C]. Valori sul telefono dell'utente: da leggere col misuratore [?].
- Nessun effetto didattico in gioco: è affidabilità dei dati (perdere appunti o PDF costa ore di lavoro, non è misurabile qui).

## Valutazione e fusione
Barra + parola (Drive), numeri in MB/GB decimali come iPhone, azione accanto («Chiedi protezione»), più ciò che solo noi sappiamo: quanti PDF esistono solo su questo dispositivo e quante immagini aspettano Drive. Nell'artefatto anche la copia di Claude (64 × 250.000 caratteri).
Costo: chunk `spazio.js` 1,5 KB gzip (tetto 2), +≈0,3 KB in app.js per `memoriaPiena`/`segnalaPiena`.

## Piano
1. `memoriaPiena` + `segnalaPiena` in `01-util.ts` (avviso una volta al minuto, «Apri» → Dati e backup) agganciati a record, PDF, allegati, audio.
2. `spazio.js` in «I miei dati». 3. E2E `spazio_dispositivo` (12 controlli, 4 mutazioni scoperte), riga in CONSTRAINTS.

## Decisioni per l'utente
Già approvato («prosegui nell'ordine proposto»). Da leggere sul telefono: quota e protezione nell'app installata e nell'app Claude.

## Fonti
- https://webkit.org/blog/14403/updates-to-storage-policy/ (2023)
- https://developer.mozilla.org/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria
- https://www.w3.org/TR/WCAG22/#use-of-color
