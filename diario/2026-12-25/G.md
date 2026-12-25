
## 21:30Z
- inizio: inventario di DA-FARE, 227 righe con etichetta (non 140), 424 hash controllati contro ab27100e; clone parziale completato prima.
- trovato: 7 voci assegnate stanotte sono già online: N60 (2f7cdcd0, f06d58c0, a9789b58), N61 (5d7b0a66), N62 (2b16a75f, a8488eb2, 92b95506), 6g.1.q (8fa6c204), 5.12.w (5d455913), 5.12.x (aac7aaf2), 5.12.y (5ea598bc, 5d81867a). Aperti: u061_cerca rosso una volta; «Riprendi quiz» in Oggi.

## 21:33Z
- esito: 226 voci: 142 chiuse, 27 prima del 28, 17 dopo l'11/01, 21 aspettano l'utente, 19 non so.
- trovato: N49.a (48ecbe4f) è nella storia di main ma tolta da 32829890, non è online.
- trovato: «frase a metà», 763c2ef1 online senza il compagno 0a9d1b5f: da verificare.
- stato: nessuna scrittura nel repo.

## 21:36Z
- verifica: «frase a metà» online con 0c6fa21d e b13f3454; 0 falsi su 50 IT e 0 su 50 EN col punto, 4 su 50 EN senza punto (finiscono con «in», «of»); 17 tronche viste su 20. Prova non alla cieca. Residuo basso, dopo l'11/01.
- verifica: 48 righe senza etichetta (non 28): 37 chiuse, 9 con una coda, 2 titoli.
- verifica: 19 «non so»: 6 chiuse, 4 aperte, 8 dopo l'11/01, 1 aspetta l'utente (N30, domanda 20).
- code dopo l'11/01: N43, N25, 5.7, 5.10.e, 6g.1.o, 6g.1.c, N53 pezzi 3-7, N37, mp3 con copertina, 3.3.q, rituali, u061_cerca. Prove dell'utente: 6e (5 prove), 3.3.g; scelte dell'utente: 3.3.b, 3.3.f.
- 6g.1.bp: a) 07-copiapdf.ts:84, media, cache che non si apre = PDF vecchio non più ricopiato; b) 06-gcal.ts:151, bassa, blocchi orfani su Google Calendar dopo 401/403; c) 03-copielocali.ts:33 e 112, bassa, «Nessuna copia» falso; d) «Scarica» con file vuoto, bassa.
- B → G: numeri di riga per l'archivio; riprodurre a); prova del backup («Solo mancanti», «Ripristina tutto»).

## 21:38Z
- stato: riproduzione di 07-copiapdf.ts:84 e prova del backup, su copia di ab27100e fuori dal repo.

## 21:42Z
- verifica: 07-copiapdf.ts:84 confermato in Chromium; con «Salva e scollega» (07-altrui.ts:70) la versione vecchia di un PDF si cancella senza avviso.
- verifica backup (limiti scritti alle 21:37:59Z, sha256 888e79b0…): 137 record, 5 foto; dispositivo nuovo 0 mancanti e 0 doppioni; «Solo mancanti» non riporta le impostazioni; «Ripristina tutto» copre una versione più recente senza copia sotto i 20 elementi (03-modello.ts:758); numeri mostrati +1; ripassi, spunte e quiz identici.
- non provati: sincronizzazione dopo il ripristino con dati ricchi, Safari e iPhone, file rovinato o enorme.
- B → C: cura della copia PDF. B → A: cura del backup. B → G: 6g.1.x2 con due dispositivi, poi sincronizzazione dopo il ripristino.

## 21:54Z
- limiti scritti alle 21:44:17Z (sha256 ea5e36e2730eca51). 6g.1.x2: 9 casi, 34 combinazioni, A e B sempre uguali.
- D1 MEDIO (07-extra.ts:694): con una parte del libro nel cestino il piano nato dall'indice apre un'altra parte, anche su un dispositivo solo.
- D2 BASSO: libro eliminato intero da una versione vecchia porta via la parte aggiunta altrove; i byte restano.
- ripristino su due dispositivi: retto, 4 combinazioni su 4, 136 record, 5 foto, 0 doppioni; «Ripristina tutto» riporta al backup anche ciò che l'altro aveva già sincronizzato.
- correzione sua: disegno a mano finto in un formato sbagliato, rifatto; stessi esiti. Non provati: Safari, sincronizzazioni nello stesso istante, orologi sfasati.
- B → E: D1 per il 28. B → G: schema «leggo, aspetto, riscrivo» nei sei file non guardati da A.

## 22:01Z
- limiti prima dei numeri (sha256 44ad086e3d4c6527); sei file, 9 punti riprodotti 3 su 3, controllo in fila pulito: 2 medi (R2 chiusura, R3 mattino, due dispositivi), 1 medio-basso con un dispositivo (R1, «Chiudi la giornata»), 6 bassi. Nessun appunto, quiz o libro perso.
- a posto: 07-calpilota, 07-progpilota, 07-lettore. Tolto dal conto un caso del lettore inventato da G; R9 rifatto con un criterio corretto dopo i numeri.
- non provati: Safari, frequenza reale, orologi diversi, due compilazioni senza sincronizzare in mezzo.
- B → F: R1-R4 in un commit per il 28. B → G: due versioni dell'app insieme (vecchia e nuova) sullo stesso Drive finto.

## 22:07Z
- limiti prima dei numeri (sha256 e821ce625b13f0f5); V ab27100e, N 6bef65c1, 3 giri per caso.
- verifica: 4 casi a posto da soli; 3 restano al 10 senza ora (nota già scritta; salvataggio sul vecchio senza rete, con e senza nota). Aggiornare non basta: si corregge a mano.
- B: nessuna cura nel 26, l'utente vede già l'11; controllo a mano di data e ora al mattino.
- in corso: piano, avvisi, aggiornamento del service worker.

## 22:15Z
- verifica: V ab27100e e N 6bef65c1 sullo stesso Drive finto, 3 giri per caso: nessuna spunta, appunto o risposta persa. Piano 5 casi su 5; avvisi senza doppi secondo la documentazione di ntfy (server vero non provato); aggiornamento con appunto aperto a posto in 4 casi.
- difetto basso, già online: foglio non salvato perso se l'aggiornamento parte da un'altra scheda (6g.1.x7).
- non provati: Safari, orologi diversi, quiz a metà durante l'aggiornamento, più piani insieme, PDF e audio.
- B → G: data 11/01 senza ora; poi i 17 giorni fino all'esame con tre profili di studio.

## 22:16Z
- verifica (limite prima dei numeri, sha256 7efdb59206793838): 11/01 messo a mano senza ora: dopo l'aggiornamento la data resta e l'ora resta vuota, 3 su 3. Piano e Ricalcola identici, avviso «Domani» giusto, «Com'è andato?» dalle 18 invece che dalle 15.
- gravità bassa, nessuna cura; consiglio facoltativo al mattino. In corso: i 17 giorni fino all'esame.

## 22:32Z
- scena: 26/12 → 12/01, 6bef65c1, tre piani (10, 8, 8 argomenti da 160'), Personalizzata 10 ore, sei «Ricalcola», tre profili (tutto, 60%, un giorno saltato su 4); limiti prima dei numeri (sha256 7d1d9ecbbca67aa9, aggiunta f88170f3a5e12fdd).
- verifica: nessun argomento fatto perso; massimo 561', 578', 561' su 600'; niente dopo le 11:00 dell'11/01; ripassi minimi rispettati; 0 errori; apertura 185→228 ms. Argomenti finiti l'11/01: 26, 19, 26 su 26.
- rosso 1b: simulazioni e revisioni fatte escono dal piano dopo Ricalcola, spunta salva.
- trovati: Oggi non nomina simulazioni e revisioni dell'8 e 9/01 (MEDIO); testo di Ricalcola con tutto fatto; «già fatti» conta le lezioni.
- non provati: PDF e lezioni veri, dito, impegni in calendario, altre ore, iPhone, i dati veri dell'utente.
- B → C: cure per il 28. B → G: giornata piena a 12 ore, poi la stessa scena sulla testa del 28.

## 23:04Z
- verifica su 6bef65c1, limiti prima (sha256 68045099c7203f36, poi d78b7167a5f7f43f), 6 giri verdi, 19 controlli su 19: lezione, quiz a metà, 66 voti, appunto con 5 foto, step spostato, tutto ritrovato il giorno dopo; minuti 67 contro 66,9; 6 record arrivati da fuori mentre si scrive, niente si muove; 0 errori.
- guasti: rosso sui tre limiti; non provati quelli sullo step spostato e sullo step della lezione.
- da sapere: «Tempo di studio» non conta quiz e carte senza timer (letto).
- limiti: studio simulato 67', non 12 ore vere; non provati voce, PDF e fotocamera veri, iPhone, mezzanotte.
- B → G: pagina aperta a lungo, mezzanotte, voto annullato.
