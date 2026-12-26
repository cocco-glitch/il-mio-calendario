
## 00:09Z
- spinta: 1f682f2a su GitHub, pre-push verde in 1.269 s, fbd176b7 già dentro.
- commit a688e5dd, in spinta: una revisione senza simulazione, da Oggi o dal Piano, offre il pulsante e apre la simulazione; vale anche per i piani già salvati. Rosso prima, verde ora.
- test/concetti.mjs: il controllo vecchio non era rosso con un secondo avvio, il nuovo sì; prima e dopo ad A.
- B: scatta le foto dal ramo; chiede la prova che la simulazione del 6 non segni fatta quella dell'8.

## 00:13Z
- spinta: a688e5dd su GitHub, pre-push verde in 138 s.
- prova: la simulazione fatta il 6/01 non vale per l'8; il 9 si apre quella dell'8. b8f24275, solo test, in spinta.
- blocco GRAVE, già online: con un piano AI la simulazione ignora i quiz creati per il piano. 12 domande pronte e nessuna scheda del sito: «Nessuna scheda studiata», non parte niente; con schede del sito: domande di tutte le materie. Causa: 07-componiquiz.ts, daVoce, candidati, domande; anche rivediSimulazione.
- B: sì alla cura per il 28, con l'ordine delle fonti e i limiti scritti in DA-FARE prima dei numeri.

## 00:37Z
- commit a71dae8a, in spinta: simula-piano.js, pezzo nuovo di circa 2 KB. Limiti, 17 controlli: 0 domande di altra materia, 0 doppie, quiz originali intatti, ripresa dopo una chiusura a metà, revisione = le sbagliate dell'8 anche su un secondo dispositivo (dati copiati, non sincronizzati), piani non AI uguali byte per byte.
- verifiche: 111 vicini su 112, il rosso era oggi_prove senza domande nei piani, sistemato; Node 215 su 215; due mutazioni rosse.
- domanda: i quiz creati senza passare dal piano restano fuori. B: sì ad aggiungerli, solo stessa materia; incerti e quiz di altri piani fuori.
- motore-studio.js 2 B liberi, app.js circa 940.

## 00:54Z
- a71dae8a su GitHub. Commit in spinta: 0328fce0 (quiz cumulativo: parte al tocco, al più 30 domande, senza tempo, si segna quando è finito) e a353b9ce (quiz della stessa materia senza piano).
- trappole fuori: Storia, senza materia, materia «Studio», altro piano, eliminato, da rivedere, copia. Dentro: per nome, per codice, piano eliminato, argomento fuori calendario, piano rifatto.
- scelte approvate da B: il foglio conta solo i quiz; i cumulativi si contano; doppie = stesso testo e stessa risposta.
- verifiche: 112 vicini su 112, Node 215 su 215, nessun tetto alzato. Non provati: sincronizzazione vera, iPad, «Annulla» dopo la simulazione (in corso), Orale e Scritta.

## 00:59Z
- a353b9ce su GitHub, pre-push verde in 316 s.
- commit 5e290a2a, in spinta: prova orale e scritta con sole risposte multiple finivano in un avviso e basta; ora c'è «Fai il quiz», stesse domande e stessi minuti. Rosso prima.
- ora: «Annulla» nei quiz misti, solo se è una riga.

## 01:21Z
- commit su GitHub: 5e290a2a e 3eb56ca1. «Annulla» dopo quiz misto o simulazione toglie anche i conteggi delle domande, pure dopo aver riaperto l'app; il voto arrivato da un altro dispositivo resta. 2 rossi prima, verdi ora.
- verifiche: 114 vicini su 114, Node 215 su 215; motore-studio.js 23 B liberi. concetti.mjs riga 363 più stretta, da confermare ad A.
- domanda: stesso difetto nei quiz delle schede del sito. B: sì, commit a parte.

## 01:34Z
- commit 946fb1ad su GitHub: «Annulla» toglie i conteggi anche nelle schede del sito e nella verifica dei concetti (trovata facendo l'elenco). 2 rossi prima, verdi ora; guardia nuova in concetti.mjs.
- elenco: i conteggi li scrive solo 07-quizapp.ts, i suoi 4 salvataggi passano tutti la funzione. Lezione e quiz HTML di Drive: letti, non provati.
- 115 vicini su 115, Node 215 su 215.
- stato: fermo fino alla testa del 28.

## 02:40Z
- verifica su 491a4ec1: concetti.mjs 42 su 42, oggi_prove e simula_piano tutto OK. Il codice di F c'è tutto con hash diversi (commit riportati da C): non cercarlo con merge-base.
- pesi: motore-studio.js 24 B liberi, aiuti.js 109, app.js 375. Non provati: iPad, sincronizzazione vera.
- stato: finito per il 28.
- B: pacchetto del 28 preparato, 375 file, 115 cambiati; oggi_prove e simula_piano verdi anche qui, 9 foto fatte.

## 09:27Z
- verifica su 39a488e4, limiti prima dei numeri (due momenti aggiunti dopo, dichiarato): tre piani, 10 giorni su 10 appena finiti i ripassi; un piano 8 su 8; il giorno in cui nasce il piano subito. L'ora non c'entra.
- causa: dimenticanza, il motore propone ripassi e prova a freddo ma mai la lezione. Correzione fuori dal motore, prototipo con 14 test vicini su 15; il rosso è un'attesa sbagliata.
- decisione di B: si corregge adesso, testi e messa online con il sì dell'utente. In lista R39. C: 50df5d58 in pre-push.

## 09:40Z
- stato: una sola funzione conta le voci non fatte di tutti i piani attivi, per «Adesso» e «Altra durata»; motore non toccato. Spinta verso le 10:00Z.
- causa confermata, la stessa di D. «Anticipa» risale al livello più basso da fare dello stesso argomento.
- decisione: prima le voci di oggi per ora, poi l'arretrato più vecchio. Testo in più proposto: «In ritardo nel piano: …».

## 10:23Z
- stato: pre-push con 302 test perché il ramo era indietro; 32 fatti, i più lunghi, tutti verdi. Lezione: allineare i rami prima di una correzione urgente.
- decisione di B: CI e uscita dal ramo di F; C porta gli strumenti dopo.
- testi: NOVITÀ «Oggi: finiti i ripassi, «Adesso» ti porta alla prima lezione del piano da fare; «Altra durata» dice quante attività mancano.»

## 11:25Z
- commit: 491e0406 (correzione 507887e6), «Adesso» nomina la prima lezione del piano, «Hai fatto tutto» solo se è vero.
- verifica: 11 rossi prima, 17 verdi dopo; 130 vicini su 130; Node 215/215; pre-push verde.
- stato: ocr_locale è una corsa nel test, causa nota; riparo_schede rosso 1 su 11, causa ignota.

## 16:31Z
- 16:31Z F: 91c8e8eb, 3 file, solo prove e strumenti. quiz-pilota.js arriva subito dopo la domanda e la sposta di 9 px (301 → 320 → 310): la prova leggeva il primo fotogramma. Rosso riprodotto 5 su 5 forzando l'ordine, 0 su 5 con la prova nuova; 110 giri su 110 della parte A, 11 su 11 interi. Cura rotta apposta: 5 rossi.
- set_pilota legato a 07-setpilota.ts nel pre-push.
- B: spinta sul ramo di F; in main con la prossima uscita di sole prove. Poi ocr_locale e riparo_schede.

## 16:38Z
- 16:38Z F: riparo_schede è un difetto dell'app, 5 rossi su 48 sotto carico, 0 su 9 da solo; 3 volte torna il record vecchio, 2 volte resta uno nuovo.
- B: misure prima del codice, cambio di account per primo; la prova non si allenta. L'uscita di «Ricalcola» non ne dipende.

## 16:42Z
- 16:42Z F: cambio di account con un'altra finestra bloccata oltre 3 s: 8 su 8 il record finisce nel Drive del secondo account, 0 su 6 sotto i 3 s. Ramo «scaduto» di soli().
- Non ancora noto: se per il primo account la modifica è anche persa.
- B: proposta di cura prima del codice; idea dell'epoca in IndexedDB da provare a rompere.

## 17:02Z
- 17:02Z F: cambio di account con finestra bloccata oltre 3 s, 16 su 16: record nel Drive di DUE e mancante in quello di UNO. Senza blocco 0 su 48.
- Rossi naturali di riparo_schede: avviso fra finestre arrivato dopo la cancellazione (3 tracce lette riga per riga).
- La sola epoca non basta: serve anche negli avvisi. Prova nel banco, nessun src toccato.

## 17:15Z
- 17:15Z F: epoca nel database + epoca negli avvisi + epoca nella copia d'emergenza (imc-non-salvati). Cambio di account con finestra bloccata: senza cura 16/16, due cose 1/16, tre 0/48; cancellazione 0/48; saluto ritardato 0/96. Prototipo solo nel banco.
- Limite: finestra con la versione vecchia bloccata oltre 3 s, 16/16, finché resta aperta.
- 91c8e8eb su GitHub, pre-push verde; ocr_locale in 09a52144, locale. In corso: test originale sotto carico, costo, caso inverso, uso vero.

## 18:34Z
- 18:34Z F: due strade di fuga (segno vecchio, avviso fra finestre). Con la cura in copia 0/48 in tutti i casi; costo per salvataggio 0,30 ms prima e dopo; +165 B, o +238 B tenendo la modifica. Safari non provato, test completi mai girati.
- Pre-push: 67 prove rosse su 83 in 60 CI non sarebbero state scelte (stima). Regola approvata da B: nessuna unione senza CI verde su quel commit esatto.
- F: in spinta 09a52144, 7a3825a3, ccb7aad8 (solo test e documenti).

## 18:38Z
- 18:38Z F: ccb7aad8 su GitHub, pre-push verde 209 s. Il cestino distingue già gli account (letto nel codice, da provare dai tasti). WebKit non c'è sulla macchina: non provato. Testa prevista 21:00Z.
- B: niente unione con «Ricalcola» finché non è su main; poi CI nuova sul commit unito.

## 18:58Z
- 18:57Z F: prova dai tasti verde; UNO rientra e ritrova titolo e testo identici, DUE non vede niente in cinque posti. Tre pezzi spostati fuori da app.js. Soglie R1-R12 in misura; non spinta.
- B: sì a due_finestre nel gruppo WebKit della CI; provare i tre pezzi spostati con la rete che cade.

## 19:27Z
- 19:27Z F: la prima cura non bastava, passavano dalla copia d'emergenza. Ora ogni voce porta epoca e account. Una prova di disco pieno era nulla (overrideQuota non limita), sostituita.

## 20:00Z
- 20:00Z F: perdita muta 2 su 48 col blocco di 3,0 s, curata; pezzi_rete_cade verde; app.js 199 B liberi, tetto fermo. Stima 21:45Z.

## 21:34Z
- 21:34Z F: due finestre e cambio di account, 48 giri per quattro durate, 0 fughe e 0 perdite mute. Limiti nel testo di R44.
- B: CI lanciata, C unisce con R49, D rilegge le prove cambiate.

## 21:38Z
- 21:38Z F: riprodotto su disco vero pieno; perdita da 30 KB in su se si chiude l'app senza liberare spazio. Cura dell'avviso pronta in locale.
- 21:38Z CI: WebKit verde su f06ba747, il pixel di troppo era un arrotondamento.

## 21:46Z
- 21:45Z F: dopo l'uscita con cancellazione le copie automatiche restano e si rimettono senza account; provato dai tasti, anche sulla versione di prima. Domanda all'utente.
- F: disco pieno, cura e test in locale, 2 rossi → 0; va a C per la prossima uscita.

## 22:37Z
- 22:37Z F: 1ac27731 su GitHub; memoria piena, si salva da sola 10 su 10 tornando nell'app, persa 9 su 9 se si libera spazio e si chiude senza tornarci. Frase più precisa chiesta all'utente.

## 23:19Z
- 23:19Z F: b139bfc2 su GitHub, pre-push verde. P1 120/120 su disco vero; P4 era rossa, curata in 0148788e; P3 resta una perdita se si chiude l'app, ma la frase lo dice.
- B → A: rilettura di CopieVere e cambio di account sulla testa unita.

## 23:25Z
- 23:25Z F: causa nella compressione del cestino (Blob.stream in WebKit), cura f771c214, nessun filtro nel test. Hash per C: e769cf1b. Segno in localStorage vecchio o rovinato 18/18.
- B → C: via alla spinta con e769cf1b.

## 23:34Z
- 23:34Z F: P5 20/20, P6 0/48, P8 20/20 su disco vero (Google e Drive finti). Bundle e769cf1b mandato a C. Poi i 48 giri sulla testa unita.

## 23:46Z
- 23:46Z F: P2 30/30, P9 non si applica. Contenitore riavviato, pre-push di e769cf1b rilanciato alle 23:44Z (atteso 23:58Z). La riapertura dopo la chiusura a disco pieno è una deduzione, giro intero in prova.

## 23:58Z
- 23:57Z F: e769cf1b spinto, 248 E2E e 47 file Node verdi. Riapertura dopo la chiusura della pagina 20/20 da Drive. In prova: browser ucciso, memoria ancora piena.
