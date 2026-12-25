
## 21:32Z
- testi a, b, c nel codice; b dice «immagini» come l'elenco già in uso (scelta di B, da riferire all'utente).
- prova: 3 test vicini su 22 finiti, 3 verdi (drive_muto, audio_copia_chiusa, perdita_muta). drive_muto dura 493 s: B chiede di dividerlo senza togliere prove.

## 21:35Z
- prova: 6 test vicini su 22 finiti, 6 verdi.
- commit: 80e9f9a7 in locale (be + bn sopra 3cd941e0), tre testi approvati.
- prova: drive_muto diviso in tre file, stesse prove, circa 3 minuti l'uno.
- esito: N54 già online dal 24/12; resta G12 per il 27.
- limiti di D: L2, L3, L4, L5 coperti (38-57 ms contro 42); L1 manca sulle modifiche per cambio account e scollegamento; L6 da rifare su ab27100e.
- prossimo: L1, L6, G12, testa del 27; davanti passa l'unione del 26.

## 21:41Z
- prova L6 su ab27100e: letture_fallite 14 rossi, vuoto_davvero 12 rossi; sul codice nuovo tutti verdi, tre modi di guasto.
- inizio: unione locale 3cd941e0 + 6dc07397 + 6bef65c1, non spinta.
- nota: nel 27 anche 6c34420f, e0913806, 6g.1.bq e R10 se confermato. Circa metà dei 22 test, nessun rosso.

## 21:50Z
- esito: 22 test vicini a be e bn, 22 verdi; errore di sintassi in fondo al registro = tutti.sh modificato mentre girava, ora bash -n pulito.
- spinta: 21:51Z su claude/libri-omonimi, 80e9f9a7 (be + bn sopra 3cd941e0), solo per D; fine prevista 22:20Z.
- esito: unione locale 3cd941e0 + 6dc07397 + 6bef65c1: 0 conflitti, tipi, pesi, cricchetti e suite 215 su 215.
- inizio: unione con X e 8401581e, peso di app.js per primo; spinta solo dopo le foto su main. Poi R10, 6g.1.bq, G12.

## 22:22Z
- commit fbd176b7 in locale: 3cd941e0 + F (fdfb3fba) + X (247d737f). Conflitti solo negli elenchi; NOVITÀ a 12.
- prova: app.js 304.961 su 307.200, nessun tetto alzato; tipi, pesi, cricchetti 6/6, suite 215/215, 19 vicini su 19.
- commit per il 27: 907d0e31 (6g.1.bq, 4 rossi prima), 90186001 (R10, 3 rossi prima); vicini 21 su 21.
- stato: pre-push di 80e9f9a7 per D ancora in corso; porta il 27 sopra fbd176b7.

## 22:28Z
- spinta: fbd176b7 su claude/un-lavoro-alla-volta, 22:27Z; 38 test browser su 718 più i fissi e 47 Node; fine 22:38-22:42Z.
- decisione: fermato il pre-push di 80e9f9a7 (41 su 216, nessun rosso), testa superata; il 27 è unito in locale sopra fbd176b7.
- nota: foto fuori coda e archivio illeggibile già coperto nel 27 da riconta(true); scrive la prova rossa.
- B: test completi pronti a partire appena arriva.

## 22:48Z
- esito: 26 su GitHub, fbd176b7 verificato alle 22:41Z; pre-push verde, 44 browser e 47 Node, 0 saltati.
- prova 27: con l'archivio illeggibile, 4 foto su 10 perse senza domanda in «Esci e cancella», cambio account e «Salva e scollega»; rosso su fbd176b7, verde ora. Una prima stesura perdeva una foto se falliva una sola lettura: presa da letture_fallite, corretta.
- aperto: esci_cancella fuori tempo una volta sotto carico, poi 4 su 4 verdi; lo sta ripetendo.
- prossimo: unione di 43e0b30d, poi i tre punti di G.

## 22:50Z
- commit 27 in locale 24ec27d0, discende da fbd176b7; app.js 306.221 su 307.200; backup.js 3 → 3,25 KB; tipi, cricchetti 6 su 6, Node 215 su 215; 22 prove vicine in corso.
- mascotte_novita rosso fino alle 00:00Z (righe con data 27/12): non si tocca, si spinge dopo.
- esci_cancella: rosso per una stesura intermedia sua, corretta, 6 su 6.
- schizzo Oggi: una funzione sola per tessera, Agenda e «Adesso», con simulazioni e revisioni; simulazione fatta = c'è il suo record.
- B: sì ai tre punti e ai testi, tre condizioni (mai «in ritardo», una sola in «Adesso», niente «0 su N» eterno); G12 dopo l'11/01; app.js fino a 302 KB solo se serve.

## 23:07Z
- commit afaf141f in locale sopra 24ec27d0 (28): Ricalcola tiene le simulazioni svolte; testi «Hai già fatto tutto…».
- decisione: la prima condizione, approvata da B, era sbagliata; «già fatti» conta le lezioni; ora servono anche mappe, carte e quiz.
- prova: 8 rossi prima, verdi ora; Ricalcola 11 su 11; Node 215 su 215; app.js 306.324; piano-adatta.js 5,1 KB, sì di B.
- 27: 24ec27d0 ferma, 22 prove vicine quasi finite, nessun rosso.

## 23:12Z
- prova 24ec27d0: 22 su 22 verdi alle 23:11Z (Drive muto, cancellazioni, foto, account, backup, prestazioni). Aspetta «26 su main» e le 00:00Z.
- intanto unisce in locale i commit di E e F per il 28; B chiede i pesi provvisori di app.js e aiuti.js.

## 23:19Z
- commit fcc5c6f7 in locale sopra il 27: afaf141f, F fino a ac8eefdd, E fino a 250b1451, A fino a 926056cd. Mancano Oggi e le NOVITÀ.
- pesi: app.js 306.923 (277 liberi), aiuti.js 12.187 (101 liberi), ricalcola.js 8 → 8,1 KB.
- prova: tipi, cricchetti 6 su 6, Node 215 su 215, 12 vicini su 12 prima di A; ora quelli di A. Un solo conflitto di codice, 06-gcal.ts.
- B: tetto di app.js a 302 KB solo sulla misura vera; prova apposta su 06-gcal.ts con le due cure insieme.

## 23:31Z
- prova gcal_interrotto (342a7639, in locale): Google muto fra «segnato» e «mandato», 12 casi, nessun evento doppio, perso o rimasto; coi guasti 11 rossi senza la cura di A, 10 senza quella di C.
- prova: 14 test vicini ai commit di A verdi.
- stato: 27 fermo a 24ec27d0, aspetta «26 su main» e Oggi di F.

## 23:35Z
- spinta: 24ec27d0 parte da sola alle 00:00:10Z, pre-push completo, 47 test nel browser su 726 più i fissi e 47 Node; fine prevista 00:25-00:30Z.
- da leggere per primi: 07-proteggi.ts, 07-allegati.ts (riconta), 06-privacy.ts (resto).

## 23:40Z
- blocco: 24ec27d0 non è stato spinto; u036_libro_diviso rosso su un solo controllo (riga 83), gli altri verdi; non era fra i 47 test scelti dal pre-push, l'avrebbero trovato solo i test completi.
- C, D e B arrivano separatamente alla stessa conclusione: regola nuova giusta, attesa del test da scrivere in modo esplicito.
- C aspetta il commit di A, poi unisce, rilancia i test vicini e spinge dopo le 00:00Z.

## 23:46Z
- commit dc1f3dec = 24ec27d0 + 97b97570, solo il test; niente del 28. u036, fonti_rimaste_fuori e libro_fonti_centro verdi.
- spinta automatica alle 00:00:10Z, pre-push completo, fine 00:25-00:30Z.
- prova in corso: 237 test vicini che il pre-push non sceglie; un rosso ferma la spinta.

## 23:58Z
- commit in locale per il 28 (07-motorepiano.ts): una revisione degli errori esiste solo se il giorno prima c'è la simulazione, altrimenti quiz cumulativo con la sua parte di argomenti. Copre anche D-2 e il giorno di simulazione libero.
- prova: da 7 a 40 giorni, 422 revisioni sbagliate in 1.138 piani → 0; 1.520 piani a confronto, nessun orario, minuto o giorno cambia; le voci fatte non si muovono.
- la spinta del 27 aspetta le 00:00Z.
