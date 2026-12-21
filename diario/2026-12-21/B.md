- 17:40Z decisione utente: «prima finiamo il cluster dai vari agenti e poi carichiamo tutto». Main fermo a 9fb1b35; ramo di raccolta claude/integrazione-21-12 = 92a7fc1 (allineamenti L-C + P7 + W6, verificati). §2.3 sospesa solo per questo blocco: ogni voce parte dall'integrazione. Alla fine: un merge su main + un aggiornamento dell'artefatto, con l'ok dell'utente.
- 21:20Z integrazione = 1bae258, main fermo a 9fb1b35. Mancano: `piccolo` e quiz in orizzontale (A), misura a mezzanotte (C), SCOUT 19 regressione (D, prenotato, parte a blocco completo). Poi ok utente → main + artefatto → Drive (handoff, bacheca, R04).
- 21:49Z decisione · utente: ⭐ regola dei modelli Claude (AGENTS.md): versione nuova → l'app si aggiorna appena possibile. Fatto fuori dal blocco: Opus e Sonnet 5.6.
- 21:49Z fatto · main f491ee3, CI ramo 50904205705 verde, Pubblica 50906456740 ok, sito = build, 360 px errori 0, artefatto 1797889597-fc97 (base confronto $S/m56main). Raccolta 460601c (contiene main). A e C avvisati.
- 21:49Z da fare · Drive a fine blocco: copia di AGENTS.md (R00), regola dei modelli in RUOLI (controllo di B a inizio sessione e prima di ogni merge su main).
- 21:56Z fatto · raccolta 1fd3b02: revisore di riserva 20b di A (rosso 2 → verde, suite 215/215, pre-push 80+32). rigenera_finestra ed e1_rotazione tornano bloccanti; fonte_per_lotto no.
- 21:56Z domanda per l'utente · Gemini muto: attesa del primo byte 45 s (07-ia.ts:155), accorciarla? Mancano al blocco: quiz in orizzontale (A, partito), misura a mezzanotte (C), SCOUT 19 (D).
- 21:58Z decisione · utente: niente attività programmata per i modelli, li segnala lui; attesa di Gemini muto da accorciare (45 → 20 s, più tempo solo per uscite lunghe). Assegnata ad A dopo il quiz in orizzontale. AGENTS.md corretto nella raccolta.
- 22:11Z decisione · utente: ok alla direzione del quiz in orizzontale (A); ok a correggere lezioni_biblioteca e il giorno del tetto di spesa Claude, oggiK in UTC (C). Mezzanotte: 0 difetti dell'app a 23:58 e 00:01.
- 22:11Z stato · raccolta 338452a. D partito con SCOUT 19 passata 1 (passata 2 = quiz orizzontale, attesa Gemini, tetto spesa). A: attesa Gemini, poi quiz. C: 2 correzioni, poi avvisi_liberi (tetto 45 min, il blocco non lo aspetta).
- 22:31Z decisione · utente «Sì a entrambe»: avvisi che coprono «Avanti» nel blocco; merge del blocco su main + sito + artefatto STANOTTE senza altra conferma, SOLO se tutti i difetti trovati sono corretti, tutto verde e D non ne trova altri. In dubbio: fermarsi e aspettare il mattino.
- 22:31Z stato · raccolta af263be = pillola/coda di piano eliminato, Ultimo scambio, Cerca nel libro (B), giorno locale della spesa (C 578d37f), attesa Gemini 20 s + 1 s/160 token (A 3e9f776). Mancano: C = Annulla del piano, cestino/copie per account + 4 ritocchi, avvisi; A = quiz in orizzontale (se non pronto per le 23:45Z esce dal blocco); D = passata 2.
- 22:31Z nota · da portare all'utente dopo il blocco: il testo dei record di un altro account resta dentro le lapidi già salvate nel dati.json (trovato da D, esiste già su main).
- 22:45Z decisione · utente in MODALITÀ NOTTE: merge del blocco come da programma (entro le 01:30Z), poi NESSUN altro merge su main, solo lavoro sui rami e rapporto nel diario. A lui non deve arrivare niente. Avvisati A, C, D.
- 22:45Z stato · raccolta locale 7900954 (af263be + «Annulla» del piano di C 22ef83a + coda di un piano eliminato, difetti A/B/C di D). In arrivo: C ceed702 (copie per account, artefatto ok) e 0ba01e2 (avvisi); A quiz in orizzontale (limite 23:45Z). Poi D passata 2, CI intera, merge.
- 22:45Z nota · il pre-push lanciato dalla cartella di main provava main, non il ramo: i push della raccolta si fanno da l2wt. Vale la CI.
- 23:05Z stato · blocco COMPLETO in claude/integrazione-21-12 = 610f681: ultimi arrivi A 2f58e89 (quiz in orizzontale) e C 9c77b1f (copie per account, avvisi). Verificato in locale sulla testa: tipi, 215/215, 5 test Node, 9 test Python verdi; quiz_orizzontale rosso sulla base (34 errori). CI intera 50921109277 partita; D fa la passata 2 sullo stesso hash. Merge solo se entrambi puliti.
- 23:05Z da decidere al mattino · (1) avviso «Risposta registrata» in alto anche sul tablet in orizzontale: la bozza lo metteva in alto solo sul telefono; in basso copriva gli aiuti. (2) quiz «sequenza»: testo in una colonna da 28 px; «abbinamento»: testi attaccati dopo la risposta. Difetti che c'erano già, visti da A, non corretti.
- 23:13Z stato · D, passata 2 su 610f681: «SI PUÒ UNIRE». Nessun dato perso o mescolato, nessuna AI non richiesta; «Annulla» vero 5 su 5; quiz in orizzontale 18 casi senza errori. Non provati: Drive, AI e artefatto veri, iPhone reale. Resta la CI 50921109277.
- 23:13Z nota · CI di A 50920072614 su 2f58e89 ROSSA su un solo controllo: prestazioni, primo disegno «Errori» 205 ms su 200. A/B alternato di A, 12 giri: 184 ms senza la voce, 176 con, 173 la raccolta. Non è una regressione, il margine è stretto. Tetto non alzato.
- 23:13Z assegnato · notte, solo rami da 610f681: A figura in orizzontale (domanda nascosta prima della risposta) e margine di «Errori», max 2 h; C avviso/Wind sopra i menu a 360 e misura della mezzanotte ad app aperta, max 1 h 30. D fermo.
- 23:13Z da decidere al mattino · (3) senza account sulla PWA il ripristino mostra i record dell'altro account fino al prossimo accesso (non salgono su Drive).
- 23:23Z fatto · **BLOCCO SU MAIN: 610f681** (da f491ee3, avanzamento diretto). CI 50921109277 verde 10/10 al primo giro, D «SI PUÒ UNIRE», pre-push 45 + 32 verde. Pubblica 50924170064 ok; sito = build su 86 file, 360 px con 0 errori. Artefatto aggiornato: 17 file, versione 1797895400-21c5, contratto invariato.
- 23:23Z decisione · da qui in poi NESSUN merge su main fino al mattino (utente). A e C lavorano solo sui rami.
- 23:23Z per l'utente al mattino · ricaricare PWA e artefatto su TUTTI i dispositivi: uno rimasto alla versione vecchia continua a mostrare elementi eliminati da più di 30 giorni.
- 23:23Z da decidere al mattino · (4) nelle lapidi già salvate in dati.json può restare testo di record di un altro account: c'era già prima del blocco.
- 23:23Z da fare al mattino su Drive · handoff §2, bacheca, copie R00 e R04, regola dei modelli in RUOLI, resoconto SCOUT 19 (pronto da D).
- 23:39Z stato · lavoro notturno di A (20548d0, CI 50924952013 verde) e C (e30fded, CI 50926692611 in corso) verificato e unito nella raccolta claude/integrazione-21-12 = 0a39dfa. NON su main. In locale: tipi, 215/215, 4 test Node, 7 test Python verdi, prestazioni compresa. Rosso sulla base: avvisi_liberi 10 (4 posizioni su 10) e quiz_orizzontale L. CI intera 50927140256 partita.
- 23:39Z da decidere al mattino · (5) unire 0a39dfa su main e aggiornare sito e artefatto: figura in orizzontale, «Errori» più leggero, avviso sul menu «Motivo dell'errore».
- 23:48Z fatto · raccolta notturna 0a39dfa: CI 50927140256 VERDE 10/10 al primo giro; verdi anche A 50924952013 e C 50926692611. D non l'ha provata a mano. A, C, D fermi.

## RIEPILOGO PER IL MATTINO
**Caricato stanotte:** 610f681 su main, sito e artefatto (1797895400-21c5). Ricaricare PWA e artefatto su tutti i dispositivi.
**Pronto, NON caricato:** 0a39dfa = figura in orizzontale, «Errori» più leggero (53 → 38 ms), avviso sul menu «Motivo dell'errore», test avvisi_liberi stabile.
**Da decidere:**
1. Unire 0a39dfa e aggiornare sito e artefatto. Consiglio: sì.
2. Avviso in alto anche sul tablet in orizzontale (diverso dalla bozza). Consiglio: tenerlo.
3. «Sequenza» e «abbinamento» in verticale: bozza di A, circa 12 righe CSS. Consiglio: guardare la foto, poi sì.
4. Cambio di giorno ad app aperta: 25 min + CI. Consiglio: sì.
5. «Chiudi la giornata» tra 00:00 e 05:00 vale per il giorno prima: 15 min. Consiglio: sì.
6. Wind sopra «Sicuro» con figure alte: 45–60 min. Consiglio: dopo gli altri.
7. PWA senza account: il ripristino mostra anche gli elementi dell'altro account fino al prossimo accesso. Consiglio: lasciare così.
8. Testo di un altro account nelle lapidi già salvate in dati.json: c'era già. Da valutare insieme.
**Da fare con l'utente presente:** Drive (handoff §2, bacheca, copie R00 e R04, regola dei modelli in RUOLI, resoconto SCOUT 19).
