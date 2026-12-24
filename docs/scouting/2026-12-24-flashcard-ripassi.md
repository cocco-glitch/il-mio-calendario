# Flashcard e ripassi: ogni operazione e il test che la controlla (24/12/2026)

Chiesto da B nella notte del 24/12. «Nessuno» = provata a mano o letta nel codice, senza un test. Tutti i dati sono inventati.

| Operazione | Test | Esito della notte |
|---|---|---|
| Carta aggiunta a mano, anche simile a un'altra | `carta_aggiunta` | difetto grave corretto: cancellava la carta simile |
| Seconda carta con la stessa domanda e un'altra risposta | `carta_aggiunta` | corretto |
| Domanda corretta (carta o appunto): i ripassi seguono | `ripassi_spostati`, `carta_aggiunta` | corretto, anche fra due dispositivi |
| Carta eliminata, con «Annulla» | `carta_elimina` | aggiunto «Annulla» |
| Mazzo eliminato con i sotto-mazzi, con «Annulla» | `carte_operazioni` M, `mazzi_piani` | giusto |
| Riga tolta dall'appunto e rimessa | `carte_operazioni` A | giusto |
| Carte da una mappa, rettangolo cambiato | `nb2_mappa`, `mappe_partenza` | corretto: niente doppioni |
| Importa testo, CSV, Markdown, JSON | `carte`, `mazzo_da_drive` | corretto: JSON con altre chiavi |
| Importa un file di Anki con colonne di servizio | `k13_anki_cloze` 5 | corretto: nascevano carte «ab$1 → Basic» |
| «Aggiorna da Drive» su un file solo | `mazzo_da_drive` | corretto: nascevano carte spazzatura |
| Esporta per Anki e reimporta | `k13_anki_cloze` 5 | giusto; l'inversa e i ripassi non sono nel file |
| Condividi e reimporta | `condividi_mazzo` | giusto; ripassi e immagini fuori per scelta, detto nell'app |
| Voto, doppio tocco sul voto | `carte_operazioni` V | un voto solo. Resta: il secondo tocco può girare la carta dopo, senza votarla (`event.detail` non lo riconosce: provato, tolto) |
| Voto su una carta eliminata altrove | `carte_operazioni` E | giusto |
| Voto a mezzanotte e al cambio dell'ora | `carte_operazioni` T | giusto |
| Ripasso in ritardo di 200 giorni | `carte_operazioni` R | giusto |
| Due schede aperte | `carte_operazioni` S, `cestino_schede` | giusto |
| Ripassi su due dispositivi | `memoria_unione`, `copie_ripassi` | giusto |
| Orologio avanti o indietro: carte | `orologio_avanti` | corretto: tornavano nel 2028 |
| Orologio avanti: argomenti, concetti, pagine, appunti, domande | `orologio_ripassi` | corretto: per gli argomenti i voti nuovi non si registravano |
| Limite di 20 carte nuove al giorno, conto e coda | `carte_operazioni` L | corretto: il pulsante prometteva carte già finite |
| Limite di 150 ripassi al giorno | nessuno | letto: conto e coda usano lo stesso numero |
| Coda prima dell'esame, ripasso chiesto a mano | `carte_richiesta` | giusto |
| Filtri, difficili, 5 minuti, misto | `carte_ripasso` | giusto |
| Gira, Scelta, Scrivi, Auto | `carte`, `carte_auto`, `carte_pilota` | giusto |
| Carte dagli errori dei quiz | `carte_risposta`, `finequiz`, `richiamo_carta` | giusto |
| Memoria del telefono piena durante un voto | `riprova_salvataggi`, `salvato_vero` | avvisa; si perde solo se è piena anche la copia d'emergenza e si chiude l'app |
| Cancella i dati, altro account | `dati_cancellati`, `altro_account` | corretto |
| Backup e «Solo mancanti» | `backup_mancanti` | giusto |
| Taratura dei tempi | `taratura`, `taratura_ricordo` | giusto |

Non esistono, e quindi non hanno test: spostare una carta in un altro mazzo, annullare un voto.

## Limiti noti

- Una carta votata con l'orologio avanti di un anno e mai più rivotata: il giorno in cui il tempo raggiunge quella data, il voto torna credibile e la carta salta avanti. Accettato da B il 24/12.
- Le domande dei quiz tengono gli ultimi 30 tentativi. Tolto un voto falso, la data si ricalcola da quelli: fino a 29 tentativi in tutto torna identica (0 giorni di errore su 8.776 storie simulate). Oltre è approssimata: mediana 0 giorni; il 5% peggiore sbaglia di 1–15 giorni o più a 30 tentativi e di 2–37 o più a 60, secondo quante risposte sono giuste; massimo trovato 116 giorni in ritardo. Serve una domanda risposta più di 29 volte e un orologio sbagliato.

## La regola, in un punto solo

`Ripassi.letta` (`src/07-memoria.ts`), usata da `Stato.prendi` e `Stato.tutti`. Chi legge non vede i voti datati oltre domani; sincronizzazione, backup e unione lavorano sul record intero. Niente si cancella e niente si ridata, perché a sbagliare può essere l'orologio di adesso.
Costo misurato con 5.000 carte e 30 voti l'una: il conto passa da 0,9 a 3,4 ms, la coda da 5,5 a 9,5 ms. La coda del giorno ora si calcola una volta per disegno (Oggi la chiede 4 volte): in tutto 9 ms contro i 14–17 di prima.

## Annullare un voto: fattibilità, peso e file (nessun codice scritto)
Provato in Chromium con due dispositivi e un Drive finto, rimettendo la memoria com'era prima del voto. `UnioneMem` riconosce già un voto tolto apposta (`mancanti`): la sincronizzazione non va toccata.

| Caso | Dopo la sincronizzazione |
|---|---|
| voto non ancora inviato, voto già inviato, carta nuova | il voto tolto non torna, su tutti e due |
| voto già inviato e l'altro dispositivo ha votato la stessa carta prima dell'annullamento | **si perde anche il voto dell'altro** |

L'ultimo caso si restringe a pochi secondi se «Annulla» vale solo per l'ultimo voto e solo nella sessione aperta: è la proposta.
- `src/07-carte.ts` (`app.js`): `valuta` restituisce la memoria di prima, `avanti` ricorda coda, conteggi e carta, un pulsante li rimette. Circa 12 righe, 250–350 B.
- `src/su-richiesta/07-aiuti.ts` (4 B liberi): circa 100 B, da togliere altrove.
- `test/carta_annulla.py`: i 4 modi, ultima carta della sessione, «Di nuovo» che aveva rimesso la carta in coda, ripasso libero, due dispositivi.
