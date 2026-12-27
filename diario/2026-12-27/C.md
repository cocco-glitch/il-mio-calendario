
## 00:01Z
- 00:01Z C: 5c913f6b, tutto dentro; pre-push dopo gli ultimi test sui file. Curato un rosso vero: un dispositivo scollegato non si svuotava più se Drive non dà l'impronta.

## 00:16Z
- 00:16Z C: 48 test mirati su 50 verdi. letture_fallite: difetto nell'app (motivo sbagliato quando non si legge il dispositivo; non cancella niente), in cura. pdf_sostituito S3: il Drive finto si svuotava al ricaricamento, si corregge il banco, il controllo resta uguale. B: d'accordo, con la prova che S3 sia ancora rosso su un difetto vero.

## 00:35Z
- 00:35Z C: i due rossi chiusi (motivo giusto quando non si legge il dispositivo; Drive finto che tiene i file, S3 ancora rosso su un difetto vero). Pre-push partito, atteso 01:10Z.
- B: hash e ordine delle prove mandati ad A, D, E e F.

## 01:23Z
- 01:23Z C: tutto verde tranne la velocità, sopra il limite anche per la versione online sulla stessa macchina. Niente --no-verify; stesso hash rilanciato, fine attesa 02:07Z. D intanto misura W3 su a2b68527.

## 01:40Z
- 01:40Z C: Ricalcola curato (conto caduto, elenco dei fuori), pre-push con la velocità all'inizio; R47 separabile, provato. Hash girato a D, A, E, F.

## 01:43Z
- 01:43Z C: 60da1b87 rosso per 4 ms sulla velocità; media di stanotte 211 ms contro 210 dell'online. Non si rilancia a caso: il momento lo decide la misura della sola versione online.
- B: sì al piano, no ad allargare il controllo; termine 03:30Z.

## 02:53Z
- Tarature della sola online, Errori / Oggi in ms: 01:46 216-231/134-134; 01:50 230-219/137-141; 01:56 295-315/175-166; 02:01 273-296/158-174; 02:06 290-297/188-183; 02:12 280-276/164-162; 02:17 267-270/158-147; 02:22 255-266/150-169; 02:27 283-291/174-184; 02:32 253-256/146-140; 02:37 214-229/133-130; 02:41 228-232/133-134; 02:46 152-148/98-96; 02:47 148-148/96-96.
- 02:47Z C: unica spinta di 60da1b87 partita secondo la regola; velocità verde alla misura 1 di 3. Fine attesa 03:30Z.

## 03:02Z
- 03:02Z C: contenitore riavviato alle 02:58Z, spinta interrotta; prima c'era già un rosso in gcal_interrotto. Da solo 3 su 3, con carico 3 su 3. Non rispinge da solo.
- B: numeri fissati prima (30+30+30 giri sotto carico); con zero rossi si spinge ma non si pubblica di notte. F prova la stessa cosa senza la modifica di C.

## 03:52Z
- 03:52Z C: cura di gcal_interrotto dentro; tarature della sola online dalle 03:53Z, poi una spinta. Hash girato a D, A, E, F.
- B: a D anche la domanda se il rosso è spiegato abbastanza per pubblicare.

## 04:38Z
- 04:36Z C: spinta riuscita, pre-push verde in 2473 s; tarature 118-122/76-76 e 132-128/80-78. CI in corso. Avvisati D (verdetto separato R44, R46, R49, R47), A, E, F.

## 04:40Z
- 04:40Z C: il registro della spinta dice riga e traccia di ogni rosso (a6e60d83, solo locale); provato sul rosso di stanotte. D: serie R49 partita alle 04:39Z, tutto entro le 06:15Z.

## 04:44Z
- 04:44Z C: tempo massimo alla misura di velocità (f229ed58, locale). Su R60 stesso parere di B ed E: non ferma l'uscita. CI di 749e51c2: WebKit, corpus, tipi e cricchetti verdi.

## 05:15Z
- 05:15Z C: col conto rallentato di 1,5 s rossa 3 su 3, con la cura verde 3 su 3, rimesso il difetto vero rossa (rev 0 → 1). Ora le altre prove di Ricalcola col conto lento (al massimo 15 minuti), poi spinta.

## 05:35Z
- 05:35Z C: cambia solo una prova, app uguale; pre-push partito, su GitHub circa 06:20Z, CI circa 06:55Z. Il pacchetto si ricostruisce da questa testa.

## 05:35Z
- 05:35Z C: aveva letto l'alt delle 05:26 solo dopo aver avviato la spinta (il via era già arrivato): d'ora in poi legge la coda prima di ogni spinta. Togliere R47 sopra 98b75a8e: 6 revert, 0 conflitti, 7 file, nessun testo di NOVITÀ da cambiare; pesi non misurati.

## 05:51Z
- 05:50Z C: pre-push verde in 896 s, prove scelte sul solo file cambiato (lo dice C). CI 52065049042. B: pacchetto U23 costruito da quella testa.

## 06:17Z
- 06:17Z C: tre posti in fermati, due nuovi sull'audio (R64, R65). Solo lettura. B: due nella cura di F, l'audio a E.

## 07:44Z
- 07:44Z C: preso solo 463fae0f, 6 file, nessun controllo tolto; spinta con 196 prove. Conseguenza: finché il cestino rifiuta, le modifiche di UNO restano firmate in localStorage anche con DUE dentro, mai mostrate né mandate.
- B: le 25 prove in più le copre la CI completa; si può partire subito con la spinta.

## 07:44Z
- 07:45Z C: spinta di 463fae0f, 196 E2E e 47 Node, fine attesa 08:10-08:30Z; le 25 in più NON fatte, le copre la CI.
- B: E porta R54, R60, R64, R65 su 463fae0f in locale; A rifà la regressione dei file sulla cura nuova.

## 08:05Z
- 08:05Z C: 463fae0f sul ramo dell'uscita, pre-push verde in 21 minuti (201 prove, 47 Node, velocità alla misura 1). INTERMEDIO, da non pubblicare. Aspetta secondo commit di F, privacy di D, via di B.

## 08:44Z
- 08:44Z C: f75f18ae (albero b54f4878), F + A + E sopra 463fae0f; app.js 308.350 B; tipi, pesi e cricchetti verdi. Prima velocità e 4 prove vicine, poi spinta con 198 E2E: su GitHub 09:10-09:25Z.
- B: D comincia subito dallo stesso albero; A rifà R49; E porta l'uscita 3.

## 09:14Z
- 09:13Z C: pre-push verde (204 prove, 47 Node), velocità alla misura 1, quattro prove vicine verdi. CI completa in partenza; mancano CI, sì di D, pacchetto identico.

## 09:52Z
- 09:52Z C: stessa causa trovata per conto suo; forzato 5 su 5 su f75f18ae e 5 su 5 su ae34fe4f. Per chi usa l'app: un solo tentativo in più al primissimo avvio, nessuna raffica in due minuti. Cura nel solo test, 20+20 giri, poi pre-push.

## 09:57Z
- 09:57Z C: 1bf89efa sopra f75f18ae, solo test/guasto_una_volta.py; su GitHub 10:15-10:25Z. B → D: verifica diff e dist.

## 10:13Z
- 10:13Z C: 171 prove e 47 Node verdi, 0 saltati; velocità valida da f75f18ae (stessa build). B → E: hash per il porto dell'uscita 3.

## 11:27Z
- 11:27Z C: uscita 2 riscontrata (main, gh-pages 589c8825); R58 d8d66156 in spinta. B → C: R55 (PDF tolti dalla cache senza guardare l'originale) da riprodurre subito.

## 11:29Z
- 11:29Z C: 3 su 3 con 404 e 403, 0 avvisi. B: cura in locale sopra l'uscita 3, controllo dopo l'apertura, uscita 5 dopo il layout.

## 11:29Z
- 11:29Z C: cura su copia usa e getta della build: eliminato, 403, cestino, 503 = 0 perdite su 3 ciascuno; originale sano esce come prima con una richiesta; cache a 11 se non confermato. Non provati: artefatto, rete appesa, PDF a pezzi oltre 20 MB.

## 11:31Z
- 11:30Z C: nel connettore get_file_metadata non dice se un file è nel cestino. B: si toglie solo se il file esiste ed è leggibile; da valutare search_files con trashed = true (letto nello schema, non provato). Caso d) nessuna perdita: Drive tiene le versioni, l'app salva solo la pagina.

## 12:04Z
- 12:03Z C: R58 d8d66156 su GitHub, pre-push verde. R55 scritta in locale, +109 B, 0 perdite nella prova; esce dopo il layout col sì dell'utente. B: tetto invariato, sta nei 301,75 KB del layout.

## 12:09Z
- 12:09Z C: b539eaed in spinta (R58, velocità mai saltata, controlli brevi prima e fermata immediata). Solo file dei controlli, nessuna prova tolta. CI in attesa. R55: gruppo Node 54 su 54, da riportare su 54acdb32.

## 13:29Z
- 13:28Z rituali_due_finestre: tocco durante la salita del foglio, riprodotto (dito a 40, 80, 120 ms: 20 su 20 persi; a foglio fermo 0). Cura 3b0367c5. Inferenza dichiarata: in CI Playwright l'ha visto fermo prima dell'animazione.

## 13:39Z
- 13:39Z 3b0367c5 su GitHub, pre-push verde (345 s). L'impronta diversa era solo un commento.
- R55 = 6c5487f9 in locale: conflitti solo in tre elenchi; app.js 308.494 B, 14 oltre il tetto attuale.
- Scheda tocchi: 79 prove su 744 esposte, rischio basso (0 su oltre 1.000 qui, 1 in CI).

## 13:58Z
- 13:58Z 79e03555, nessun conflitto. Dopo uscita 3 e layout C unisce R55, R71 e la prova di R70 in una testa sola.

## 14:58Z
- 14:58Z buco trovato grazie ai criteri di A, da riprodurre; cura con id@modifiedTime, dopo la lettura di A.

## 15:09Z
- 15:08Z originale svuotato, e scarico oltre 20 MB interrotto: si perde la copia locale. Cura +103 B misurata, tetto fino a 302 KB approvato da B.

## 15:15Z
- 15:15Z i due rossi di A chiusi. Errore di C preso da pdf_pezzi prima di uscire: dentro Claude un libro da 160 MB non si sarebbe aperto. Tre prove adeguate con dati finti più veri.

## 16:04Z
- 16:04Z c64b8175. Due difetti trovati da C prima della consegna. Unione dopo il layout: R55 + R71 + R72 + R62 + 3b0367c5 + N59.23.

## 16:33Z
- 16:33Z due commit sopra e51bfca0, fermo fino al layout in main.

## 16:36Z
- 16:36Z due guasti messi apposta: limite 11 → rosse pdf_registro 1, pdf_a_pezzi 1, pdf_originale 4; ordine sbagliato → 1, 1, 9. pdf_dispositivo non copre lo sfratto. Rilettura della riga ad A.

## 18:37Z
- 18:37Z sopra 38f2a91d, ramo locale claude/unione-28: tre conflitti, nessuno nell'app. app.js 309.196 misurati, previsti circa 309.568 su 309.760. Dentro anche i quattro commit di R58 (sì di B). NOVITÀ 6 e 7 le scrive C.

## 23:59Z
- 23:59Z dal 28/12 (14 giorni all'esame, ritenzione 0,95) il ripasso più lontano passa da 16 a 7 giorni, come previsto; finequiz_rami F2 ne aspettava sempre 16, rossa anche su main 5524d0af. Prova corretta con due valori esatti. Pre-push 274 verdi e quel rosso; rifatto intero, spinta verso le 00:55Z. Le cinque prove uscita + registrazioni verdi.
