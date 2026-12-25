
## 21:34Z
- commit 6dc07397 (data d'esame una volta per account, 34/34; prima 6 rosse), 6bef65c1 (test dei suggerimenti; u188 36/36, u200 36/36). Push verde.
- esito: difetto dell'app, basso: «claude-legge» resta sotto il modulo del piano.
- blocco: inventario rosso sul suo ramo; scorrimento_ridisegno rosso dalle 00:00Z del 26 anche su ab27100e. In correzione, solo test.
- inizio: poi giri con l'orologio e tabella «leggo, aspetto, riscrivo».

## 21:48Z
- commit 8401581e: scorrimento_ridisegno, un file, pre-push verde 7 su 7; verde alle 21:50Z, 23:30Z, 00:10Z, 09:00Z.
- esito: inventario, nome nuovo in Agenda («… · 11:00», ora una volta sola), riferimento da aggiornare; cade anche a caso (1 su 18 su ab27100e, 5 su 18 sulla testa): causa in ricerca.
- prova: giro completo alle 26/12 07:00Z su ab27100e, 628 test, primo passaggio verso le 22:20Z.
- nota: se la CI delle foto passa le 00:00Z servono 8401581e e 7b8746d6.

## 21:48Z
- rettifica: 8401581e NON è su GitHub; pre-push rosso per archiviounico.mjs (22,9 ms contro 20), 7-8 browser suoi accesi; gli altri 46 test Node verdi. Rimisura a macchina scarica, poi un nuovo push; soglia non toccata, niente --no-verify.

## 21:52Z
- commit 8401581e ora su GitHub, pre-push verde in 170 s; archiviounico 17 su 17 otto volte su otto con carico 12: il rosso di prima era il suo carico.
- inizio: causa del rosso a caso di inventario (Altro > Studio e AI).

## 22:02Z
- commit fdfb3fba su GitHub, pre-push verde in 130 s. Causa: «Studio e AI» si piega con un pezzo caricato a parte e il test leggeva i nomi troppo presto; app a posto. Prima 13 su 32, ora 36 su 36; riferimento con i nomi veri e 7 comandi in più.
- blocco: giro del 26/12 fermato dal limite di tempo a 195 test su 628: 192 verdi, 3 rossi verdi rifatti da soli.
- inizio: i 433 mancanti su ab27100e alle 00:30Z del 26, fine prevista 22:40Z; finora noti solo scorrimento_ridisegno e u071.
- inizio: «leggo, aspetto, riscrivo», 55 punti; sospetti Centro quiz, mazzi, «Prepara tutti», stesso quiz in due finestre.

## 22:05Z
- esito: 55 punti nell'app, 24 suoi, letti uno per uno e provati con due finestre; 3 riprodotti (una volta ciascuno, senza carico): Centro quiz MEDIO (07-centroui.ts:258 e altre), mazzi rinominati e da Drive MEDIO-BASSO (07-importacarte.ts:140 e 78). Riga 732 solo letta.
- protetti: lezione, quiz in due finestre, mappe, flashcard, «Tieni», appunto su Drive, registrazioni, coda quiz, spesa Claude, «Prepara tutti», impostazioni di Wind, fonti dello studio.
- mai provati: «Studia ora» in due finestre; divisione della lezione rifatta su due dispositivi.
- prova: giro del 26/12 alle 00:30Z, 126 su 433, 1 rosso (e2e) verde da solo.
- B → F: tutte nel 28; prima il Centro quiz, poi 07-rituali, poi i mazzi; spiegare i rossi che tornano verdi.

## 22:13Z
- esito: 628 test al 26/12 su ab27100e (195 alle 07:00Z, 433 alle 00:30Z): due soli rossi da data, scorrimento_ridisegno e u071; verdi al 25/12.
- riapertura_cancella: gara del test, curata in f496a368. dati_cancellati: causa non trovata. e2e: ipotesi, da rifare sotto carico.
- inizio: Centro quiz in due finestre, test rosso scritto, cura in prova; nessun conflitto con dce44d45.
- B → F: chiarire se u071 è difetto dell'app o del test.

## 22:16Z
- correzione: u071 è un difetto vero (telefono in orizzontale, Mese e Agenda, ultimo impegno in parte dietro la barra), curato in 7b8746d6; «sbaglia il test» vale solo per scorrimento_ridisegno.
- esito e2e: 33 su 33 verdi sotto carico, rosso non riprodotto; causa provata a mano: ridisegno col dito giù (disegnaDaDati), il tocco non apre. Che sia la causa di quel rosso è probabile, non dimostrato.
- prova: Centro quiz 7 su 7, 6 rossi su ab27100e; curato anche «Applica le patch».
- B → F: cura del tocco nel 28 con cinque paletti e un tempo massimo di attesa.

## 22:33Z
- commit cf7dc75d (Centro quiz in due finestre, 7 su 7, 6 rossi su ab27100e): si rigeneravano domande già pronte; «Applica le patch» rimetteva le 18 vecchie; scheda interrotta che risultava «arrivata» dopo «Verifica le citazioni».
- commit 4d4e1a7b (tocco perso, +236 byte su app.js): massimo 1,5 s, un ridisegno solo dopo il click, nessuna attesa se il dito si sposta oltre 10 px; dito_giu 13 su 13, 7 rossi prima; 72 su 74 al primo giro, scimmia senza blocchi in 6 semi.
- aperto: lezione_lettore rosso una volta con 5 test insieme; B chiede 20 giri con e senza la cura. Safari non provato.
- spinta in corso; inizio 07-rituali.

## 22:46Z
- prova lezione_lettore, 20 giri per versione, 5 insieme: con 4d4e1a7b 0 su 20, senza 0 su 20. Il primo confronto (4 su 10 contro 0) aveva il banco sbagliato: i giri ricompilavano la stessa cartella. Limite: esclude solo oltre il 14% circa (IC95%).
- blocco risolto: pre-push di cf7dc75d e 4d4e1a7b fermato da un test non registrato in tutti.sh; riparte da una copia pulita, su GitHub c'è ancora fdfb3fba.
- commit rituali R1–R4 (07-rituali.ts, 417 byte liberi su 6 KB): 11 su 11, 4 rossi su ab27100e, 38 test del giorno verdi.
- decisioni: stesso campo cambiato nei due posti, vale quello toccato qui; l'ora proposta e mai toccata non copre; ripasso tolto apposta resta tolto.
- resta: due dispositivi scollegati, record del giorno intero, unione dopo l'11/01.
- inizio: mazzi e cartella Drive.

## 22:52Z
- esito: c9c437f1 su GitHub, pre-push verde in 177 s; hash e limiti mandati a D.
- commit ac8eefdd, mazzi e cartella Drive (07-importacarte.ts): mazzo eliminato altrove non torna; nome cambiato altrove resta; cartella eliminata a metà importazione, si ferma; carte senza mazzo dopo «Aggiorna da Drive» curate. 5 su 5, 5 rossi su ab27100e, 13 vicini verdi.
- inizio: «Studia ora» in due finestre.
- B: chiesti i testi esatti nuovi.

## 22:52Z
- prova «Studia ora», stessa sessione in due finestre: attività segnate nelle due restano tutte e due; attività esclusa si aggiorna nell'altra; chiusa in una si chiude nell'altra e un tocco dopo non la riapre. Nessuna cura.
- non provati: due dispositivi scollegati; «Riduci il tempo» mentre l'altra finestra segna.
- inizio: fumetto claude-legge sotto il modulo, solo se bastano poche righe.

## 22:53Z
- testi: mazzi «Questo mazzo non c’è più: è stato eliminato da un altro dispositivo.»; Centro quiz «Questa creazione non c’è più…» e «⚠️ Riscritte intanto in un’altra finestra, patch non applicata: S02 · 5»; rituali e tocco perso nessuna frase nuova.
- limite: cartella eliminata a metà della prima importazione, l'avviso conta anche il mazzo tolto.
- B: elenco di testi, tetti e rinvii in diario/TESTI-DELLA-NOTTE.md.

## 22:55Z
- esito: ac8eefdd su GitHub, con cf7dc75d, 4d4e1a7b, c9c437f1.
- ritirato: il fumetto claude-legge sotto il modulo non è un difetto, la prova apriva il modulo da codice.
- aperti: unione di due dispositivi scollegati (dopo l'11/01); «Riduci il tempo» con due finestre e Safari vero sul tocco perso non provati.
- B → F: 6g.1.bt, Oggi con simulazioni e revisioni. C resta su unioni e Ricalcola.

## 23:17Z
- commit eb08f5e3 in locale: una lista sola, studioDiOggi(), per tessera, Agenda e «Adesso»; la revisione si registra solo a giro finito; senza errori da rivedere sta in Agenda, fuori dal conto. oggi_prove 29 su 29, 23 rossi sull'online; 62 vicini su 64.
- rossi spiegati: u142_adesso (scenario con una simulazione, controlli invariati, verde anche sul codice vecchio); prestazioni 1,44 sotto carico, 1,05 da solo, resta il peso del ramo.
- peso nella prova di unione: 1.469 byte liberi su app.js; motore-studio.js 5 byte liberi.
- B: unire fbd176b7 adesso e spingere; sì a «Inizia la giornata» e alla settimana finale; elenco di tutte le voci speciali di un piano di 17 giorni.

## 23:36Z
- commit locali: 99f11e7a (unione, in spinta), a403fa49 (mazzi, 2 rossi poi 7 su 7), d8e5afde («Inizia la giornata» e quiz cumulativo, 6 rossi poi 35 su 35; 63 vicini su 63).
- si vedono in Oggi: simulazione 8/01, revisione 6 e 9/01 (contate), quiz cumulativo 7/01 (visto, non contato). Non si vedono: buffer, dip, offloading, riposo, riserva, de-load, esame.
- restavano fuori pur essendo studio: secondo giro, ripasso importato, argomento scritto a mano; B li vuole nel 28.
- pesi uniti al 26: app.js 1.158 liberi, motore-studio.js 22, rituali.js 345.

## 23:48Z
- blocco risolto: il push di 99f11e7a è stato fermato dal pre-push (test/concetti.mjs cercava nel sorgente l'avvio di SIM e REV); controllo aggiornato, stessa pretesa, A la verifica. Secondo push in corso.
- commit: ogni voce del piano è studio tranne riposo, riserva, buffer, de-load, esame. 118 giorni di 5 piani: 22 sbagliati prima, 0 ora; 63 vicini su 63; app.js 1.088 liberi.
- difetto trovato: con 16 o 18 giorni all'esame la settimana finale comincia da una revisione senza simulazione (6/01 per l'11/01). B: a C, quel giorno diventa quiz cumulativo, solo piani nuovi o ricalcolati.
