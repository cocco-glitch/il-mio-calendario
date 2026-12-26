
## 00:29Z
- spinta: 2873bd7f alle 00:28Z.
- commit 452fb709: difetto nato con f29ce320, il testo scritto in un'altra finestra finiva sotto il giudizio di quello vecchio; rosso prima, 42 test delle lezioni verdi. I due commit vanno insieme.
- commit 2873bd7f: i due testi per le foto dell'app dentro Claude.
- verifica: 48 su 49; file_appunto_chiuso rosso 1 volta, poi 0 su 20, non spiegato. B: da spiegare rallentando la scrittura, può essere una perdita vera.
- lezione.js 12.798 su 12.800; il rilievo basso di D dopo l'11/01.

## 01:03Z
- verifica: con la scrittura rallentata a 2, 5 e 10 s e chiusura appena esce «8 pagine inserite», pagine perse 6 su 6; dopo 1 s 0 su 6. Vale anche per il sito.
- commit locali d31c4bbc (avviso a scrittura finita, perse 0 su 18; con la memoria piena «inserite» non esce) e 65eb34ca (scheda della giornata nell'app dentro Claude, tre giri uguali).
- bloccato: pre-push fermato da u071, rosso noto, mancava una riga già online. B: prendere da2be08d da main, non il commit di F; niente --no-verify.
- gialli dopo l'11/01: libro con Drive muto, lezione con Claude muto.

## 01:03Z
- stato: nessuna pull request aperta né chiusa. d31c4bbc è l'ultimo codice di E per il 28; manca la riprova di un altro (A, poi D). Spinta sbloccata da B con da2be08d.

## 01:09Z
- su GitHub alle 01:09Z: d31c4bbc, 65eb34ca, ef7b56e4 (cherry-pick di da2be08d); pre-push verde in 176 s, senza --no-verify. Nessuna pull request.
- B: ora cerca altri messaggi di successo che escono prima della scrittura, in tutta l'app.

## 01:20Z
- verifica: 110 righe di avvisi lette, scritture rallentate a 5 s, 3 giri uguali. 8 punti perdono dati se si chiude subito, 7 solo oltre circa 5 MB in attesa e uno (audio) fino a 10 s; sotto i 5 MB 0 perdite. Il più serio è il ponte: la serie resta segnata come presa.
- B: ponte e testo del PDF lungo a E, backup a C, per il 28; il resto dopo l'11/01.
- non provati: Safari, iPad, localStorage già quasi pieno.

## 01:46Z
- commit su GitHub: 888f78f8 (PDF oltre 20 pagine: «Inserisco le prime 20…») e fd231f1d (il ponte segna i dati come letti solo a scrittura finita, nei due versi: prima 300 persi su 300, ora 0; 0 doppi; memoria piena detta e poi recuperata).
- decisione: tetto fonti-drive.js da 9 a 9,25 KB, ok di B, solo quel file.
- backup a C con le prove rosse; altri 5 punti in scheda per dopo l'11/01.
- B, 01:46Z: codice del 28 chiuso, C unisce e spinge; A riprova.

## 01:51Z
- verifica: D ha dato SÌ a fd231f1d, 888f78f8, d31c4bbc e 452fb709. Nessun rilievo aperto sul codice di E per il 28; manca la riprova di A sul ponte.

## 01:56Z
- verifica: «sotto i 5 MB 0 perdite» vale solo con chiusura normale; se l'app viene uccisa di colpo si perdevano anche 240 KB. La cura del ponte copre tutti e due i casi.
- i 5 punti rimandati restano a dopo l'11/01: serve che l'app muoia nell'istante della scrittura, e il file si reimporta. B: cautela dei 10 secondi anche dopo il 28.
- la scheda si corregge sul ramo di E dopo il 28 su main.

## 03:49Z
- commit su GitHub, pre-push verde: l'avviso tace solo se l'appunto c'è ancora e non è scritto. Disco lento: 60 rossi su 60 prima, 0 su 60 ora. Casi fissi nuovi: eliminato con disco lento, eliminato a memoria piena.
- stesso schema nel ponte: falso «non ancora salvati» eliminando un appunto appena arrivato, 0 dati persi; curato, 3 giri verdi.
- B ripete sopra 491a4ec1: 0 rossi su 60, vivo a memoria piena 12 su 12 giusto.
- D: con un disco che scrive in 400 ms l'avviso mancava sempre, 30 su 30. Soglie per la testa nuova: 30, 30, 0, 0, mai «aggiunto» a memoria piena. Guasto 14 visto: 14 su 14.
- B: C unisce e spinge; A ricontrolla il ponte.

## 03:55Z
- commit 0daf5bf2, solo test: con la cura ingenua 6 rossi, con quella vera 0.
- decisione di B: la correzione del ponte in 9f9b9d9d resta nel 28; 0daf5bf2 entra solo se il pre-push di C non è già partito.
- 07-manoeditor.ts:616 non toccato, dopo l'11/01.

## 04:58Z
- commit 4b3045d4, solo documento: gli «0» valgono per la chiusura normale; il backup è segnato come curato da C. C lo prende se il pre-push non è partito.
- 07-backup.ts:79 segnalato anche da E: è già R27, lo sta curando C.

## 05:10Z
- commit a9e9b870, solo test: foto_chiusa (foto grande, poi uscita, riapertura) e risposta_chiusa (risposta in lezione, uscita subito dopo l'ultima lettera, IT ed EN), tre modi di uscire. Rosse senza la protezione, verdi sul codice vero 8 giri su 8 in Chromium. Su WebKit mai girate.
- trovato: oggi su WebKit i salvataggi li prova solo e2e, che aspetta la scrittura prima di ricaricare.
- regola del rosso fissata prima: se cade «ciò che era già salvato» è la prova; se cade solo foto o risposta è una perdita vera.
- B: spinta e test completi sul ramo di E; main non si tocca.

## 05:13Z
- commit a9e9b870 su GitHub, pre-push verde in 139 s, solo test. B: test completi 51901416747 lanciati alle 05:13Z sul ramo di E; primo giro vero su WebKit.

## 05:20Z
- verifica: foto_chiusa 20 s e risposta_chiusa 11 s verdi su WebKit al primo giro, 0 perdite, tre modi di uscire, disco lento e normale.
- rosso non legato: scorrimento_ridisegno, prova vecchia rimasta sul ramo di E; la versione curata è su main e lì era verde. Nessuna ripetizione.
- limiti: un giro solo; WebKit su Linux, non Safari su iPhone.

## 09:19Z
- commit 85e80f2d, solo documenti e strumenti: app vera, tre piani finti, isolamento TUTTO OK in Chromium, rosso in 6 rotture su 6 (due all'inizio non viste: corretto il controllo). Non pubblicata.
- visto: «L2» senza spiegazione in Studio (N59.8).

## 09:22Z
- commit 1d317b8e, solo pagina di prova: ieri 9 su 9, l'altro ieri 3 su 7, dieci giorni fa 0 su 3; tre partenze per oggi; controlla.py TUTTO OK, rosso se si toglie «ieri finito».
- stato: controllo della Home nuova in attesa del codice di G. R29 chiusa.

## 15:41Z
- 15:40Z E: su 60ca45a8, 56 livelli, chiaro e scuro, tre grandezze, 360-1180 px. Un difetto: testo molto grande a 360 px, parola lunga nel titolo spinge fuori l'ingranaggio. e7c3b557, solo pagina di prova.
- Numeri di Home e Studio uguali a quelli dei piani con oggi a 0, 4 e 8 su 8. Limiti: solo Chromium, niente dispositivi veri.
- B: il verde tratteggiato è regola approvata; correzione a G con i due rossi della CI.

## 17:22Z
- 17:21Z E: aca9be62, 2.136 schermate; cerchietto promemoria 26 px, testo tagliato in Home col testo grande; titolo lungo curato. dad393b8, livelli.py e controlla.py col Calendario; controlla.py rosso finché G non cura.

## 17:22Z
- 17:22Z E: 120 viste con titoli lunghi e testo molto grande, un difetto solo: nei riquadri sul telefono il titolo resta tagliato anche col libro aperto. A G: titolo intero sul libro aperto. E aspetta la testa di G.

## 19:33Z
- 19:33Z E: annulla_altrove non dipende più dall'ora; asserzioni intatte.
- b2ea7ae8: prova del layout con 22 libri finti. Biblioteca nuova: 30 livelli a 4 misure, 4 difetti a G.
- 19:35Z B: ae34fe4f in spinta sul ramo dell'uscita.

## 19:34Z
- 19:33Z E: 221 prove di piani, giornata, timer, promemoria e sessioni con l'orologio a 20:10, 21:30, 23:50 e 00:10; circa 80 minuti. Poi elenco dei rossi: prova fragile o difetto dell'app.

## 20:52Z
- 20:52Z E: 221 prove a 20:10, 21:30, 23:50 e 00:10: nessun difetto dell'app. u071 e quiz_blindato curate. 737 prove in giro coi pezzi in ritardo.
- B: bozza di consegne riscritta nella parte sullo stato.

## 22:27Z
- 22:26Z E: 737 prove col ritardo sui pezzi finite alle 21:51Z: 8 rossi, tutti delle prove o dello strumento, dettagli da mandare.
- E comincia ora libro_altrove (tre versioni a confronto), con precedenza su tutto.

## 22:52Z
- 22:51Z E: libro_altrove è una corsa del test: stesso rosso forzato su ae34fe4f 5/6 e b559523b 4/6, con la cura 0/6 e 0/6 (1af00a60). 737 prove: 0 difetti dell'app. Layout b68623e3: 3.168 schermate, 0 difetti.
- 22:51Z F: epoca 0 non succede (48/48); trovata una regressione di R44 con archivio ridotto, curata in 96e93f96; 196663d4 (memoria piena) su GitHub.
- B → C: testa unita sbloccata. B → D: il sì a b559523b non copre la testa finale.

## 22:59Z
- 22:59Z E: con 1af00a60 le 49 prove col Drive finto verdi, un giro ciascuna, sul codice di ae34fe4f; a35fb242 e 1af00a60 passati a C. 33809c60 (livelli.py guarda la pagina di Wind) sul suo ramo, serve a G.
- B → E: poi rilettura di 07-audiodrive.ts sulla testa unita.

## 23:04Z
- 23:03Z E: sessione_operazioni e sessione_metodi coi pezzi lenti verdi fino a 400 ms; il rosso a 1 s viene dall'orologio finto fermo (dimostrato), prova non cambiata. In attesa della testa unita di C.

## 23:26Z
- 23:26Z E: riletta la parte nuova di 07-audiodrive.ts, registrazioni senza modi di perderle; due punti aperti sulle foto, a C.

## 23:50Z
- 23:49Z E: R54 riprodotto (18 righe rosse) e curato in 841ec9a7; solo Chromium. B: sì a scheda, codice e testo; prossima uscita, non questa.
