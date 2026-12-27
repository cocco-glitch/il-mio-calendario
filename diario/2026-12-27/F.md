
## 00:01Z
- 00:01Z F: P8 col browser ucciso 40/40, la versione vecchia non vince mai; caso in più sugli appunti 5/5. Limiti: Chromium, Drive finto.

## 00:06Z
- 00:06Z F: su voti, progressi ed eventi 25 giri; gli eventi perdono la prima modifica senza avviso (R56, dopo l'11/01). Giri lunghi in anticipo: 3 s e 5 s 48/48, 0 fughe.

## 00:23Z
- 00:23Z F: WebKit verde su e769cf1b, cura del cestino confermata (una corsa). Giri lunghi in anticipo: 0 fughe. Limite: versione vecchia aperta accanto alla nuova. Da rifare sulla testa unita, 20 minuti.

## 03:33Z
- 03:32Z F: riga 71, corsa fra la sincronia di A (dopo 3 s) e il blocco messo in B; cade anche senza R44 (24 su 51). L'app rispedisce ev2 una volta sola, giusto così.
- B: cura scritta da C in un commit a parte; condizione 0 scadute su 85 e la prova deve ancora vedere un doppio invio finto.

## 03:43Z
- 03:43Z F: righe esatte mandate a C. 0 scadute su 189 giri; due difetti finti visti 5 su 5; aggiunto un controllo sul doppio invio. Provata su e769cf1b, non con la modifica di C.

## 03:57Z
- 03:57Z F: col timer di 5 s armato apposta in B la cura è verde 30 su 30, la prova vecchia rossa 6 su 6. 749e51c2 resta com'è.
- B: fatto notare a D che la cura intercetta il timer, non lo toglie: dica se basta.

## 04:01Z
- 04:01Z F: cura verde 30 su 30 con l'apertura di B in corso o finita; difetto vero rosso 15 su 15; prova vecchia rossa 4 su 4 solo nel caso peggiore. Coperte: sincronia di A, timer di 5 s, apertura di B.

## 04:38Z
- 04:38Z F: fuga a 3 s 48 su 48 senza perdite; file di R44 e R47 identici a e769cf1b; prepush.py non allenta. Tetti confermati da B.

## 04:54Z
- 04:54Z F: se Safari dà un errore diverso l'app non dice «memoria piena», ma tiene la modifica e riprova. Catena: tutti i giri fatti finora come e769cf1b, 0 perdite.
- B: prima il dato in WebKit, poi eventualmente la cura; non ferma l'uscita.

## 05:01Z
- 05:00Z F: giri lunghi R44 e campione R47 finiti, 0 perdite. Limite: finestra con la versione vecchia accanto, 16 su 16. Poi R62, senza spingere fino all'uscita.

## 05:10Z
- 05:09Z F: 77072368, 5ce9da3e, acfbf23a solo locali; nessun file dell'app. Aspetta l'uscita, ferma per ricalcola_ordine.

## 05:20Z
- 05:20Z F: e7805c52, uscita dopo, testo da mostrare all'utente. Due avvisi insieme occupano mezzo schermo a 360 px: si fondono dopo l'esame.

## 05:26Z
- 05:25Z F e D: con browser più vecchi, dopo un disco pieno l'archivio del dispositivo sparisce al riavvio. Non introdotto dall'uscita.
- B: spinta di C trattenuta fino alla decisione; R47 si toglie se è peggio dell'online.

## 05:34Z
- 05:34Z F: numeri completi con Chromium 153; causa nel registro del browser; R63 in lista per dopo l'esame.
- B: via alla spinta di C con R47 dentro.

## 05:34Z
- 05:34Z F: l'avviso in due frasi va dopo l'esame; LEGGIMI corretto (467aed54, locale). F fermo fino all'uscita.

## 06:18Z
- 06:17Z F: 2 su 2 come in CI con 2,5 s di ritardo, 2 su 2 verdi con 0 e 1,5 s. La modifica si perde davvero in quel caso, detto a schermo; online va nell'account sbagliato. Cura in scrittura. Che in WebKit siano stati i 2 s non è dimostrato.

## 06:24Z
- 06:24Z F: copia sincrona firmata prima dell'attesa; 15 su 15 nei cinque casi, 2 elementi, frase completa. Ora modifiche arrivate durante l'attesa, disco lento, conferma prima di buttare, ordine con la pulizia. B: tetto di app.js fino a 301,25 KB se serve; hash a C e D appena il codice è fermo.

## 06:37Z
- 06:36Z F: tutti i punti in un ramo solo; +139 B in app.js, tetto a 301,25 KB deciso da B. R67: svuotamento oltre 4,5 s, difetto già online, si guarda dopo la consegna.

## 06:59Z
- 06:59Z F: 10 giri per soglia, tutti verdi; app.js 308.284 B. Spinta del ramo di misura in corso.
- B: C porta solo quel commit nell'uscita; D parte subito; CI automatica su tutti e due i rami.

## 07:09Z
- 07:09Z F: errore del banco, non dell'app; svuotamento vero sotto 0,1 s. La cura di R44 regge anche con 4,5 s forzati, 5 su 5.

## 07:43Z
- 07:42Z F: pre-push 268 prove verdi, 43 minuti; ramo di misura 6df1419b, CI 52076650328 in corso.
- B: C porta 463fae0f nell'uscita; previsione online spostata a circa 09:30-10:00Z.

## 08:01Z
- 08:01Z F: cestino 4-27 ms in WebKit, ipotesi dei 2 s smentita; perdita muta con la scrittura in volo, 5 su 5.
- B: l'uscita aspetta il secondo commit; griglia di tutti gli ordini prima della consegna; bundle a C per non perdere 43 minuti. Online non prima delle 10:00Z.

## 08:21Z
- 08:20Z F: quattro strade coperte (volo, epoca, editor, ricarica); «Cancella i dati» 0 residui anche con scritture ogni 5 ms; una casella impossibile spiegata. «Drive is not defined» ancora da nominare.

## 08:29Z
- 08:28Z F: date pari nello stesso millisecondo, riprodotto; griglia completa 3 ordini per 13 stati per 3 giri partita; «Drive is not defined» non riprodotto in 600 ricariche.
- B: cura di A nell'uscita 2; testa finale = F + A + E sopra 463fae0f, una spinta sola.

## 08:42Z
- 08:42Z F: b183c3e0 a C; ramo di misura WebKit col volo forzato in preparazione. Manca solo la cura di A per il cestino.

## 08:50Z
- 08:50Z F: 100 voli e 20 appunti aperti, tutti verdi sul suo banco; codice mandato a D. Ramo di misura WebKit 00b5bc50 in spinta (fino alle 09:32Z), stampa l'ordine dei segnali e le scritture in volo.

## 09:19Z
- 09:19Z F: CI 52086083114, Fumo WebKit verde; 4 casi su 28 col segno prima. B: controllo negativo in parallelo, D giudica C10.

## 09:26Z
- 09:26Z F: e40b6e88, circa 21 minuti; conta a parte la modifica in volo (Chromium: persa 3 su 4, 2 su 4, 0 su 4 con la cura). R63: rimedio trovato ma con un difetto fra 5 e 8 MB liberi.

## 09:59Z
- 09:59Z F: Chromium 153, 15 su 36 congelato; 159, 0 su 72. Rimedio provato, non entra ora. B → F: 45 minuti su Drive, 02-db.ts dell'uscita e segno per accorgersene.

## 10:07Z
- 10:07Z F: controllo negativo rosso senza cura, 0 su 6 con la cura (CI 52090217418).

## 10:36Z
- 10:36Z F: congelamento 52 su 52 con la 153 su profilo usato; rimedio non valido; la 159 sblocca 32 su 32; Drive riporta il sincronizzato 52 su 52. CI 52090217418 tutta verde.

## 10:42Z
- 10:42Z F: R62 in locale, documenti di R63 in spinta. B: R62 nella testa del 28/12; da chiarire app.js 308.063 contro 308.350.

## 10:49Z
- 10:48Z F: e02a7c0e + uscita 3 + R62 = 308.530 B (tetto già concesso a G 301,75 KB); 5 conflitti, in 01-util.ts segnalaPiena vanno tenute tutte e due le parti. Il 308.063 era gzip -9, sbagliato: vale 308.350.

## 10:57Z
- 10:57Z F: ff01ebce (documenti), W17 cade se si perde la riga della chat o la frase. A 0 byte veri le chat di Wind non cedono il posto (38 su 38), la frase compare e la modifica si salva liberando spazio (38 su 38). Niente codice. R62 pronto: 00da7e80.

## 14:59Z
- 14:58Z de29c15c, 13 prove mirate verdi; 178 byte liberi in app.js per R55, R71 e R72.

## 15:12Z
- 15:11Z 78a18760 in locale, 105 controlli. F dà a E la sua lettura di R73 e rilegge la cura.

## 15:14Z
- 15:13Z rischio più grave da provare per primo: secondo account che entra subito. Condizioni di B: nessuna ricarica che perda registrazioni, testi, modifiche o quiz; niente cicli.

## 15:43Z
- 15:43Z rilettura solo alla nascita; prima della sync fermarsi e ricaricare; controllo prima di spedire.

## 15:56Z
- 15:56Z numeri di F: rilettura 3 su 3 rossa, ricarica 0 su 9. Da provare nel commit di E: registrazione, quiz in corso, testo aperto.

## 17:00Z
- 17:00Z F corregge un suo numero: «8 su 8» era fortuna, 1 persa su 4; ora 44 su 44. Tetto app.js dell'uscita dopo il layout: 302,5 KB.

## 17:20Z
- 17:20Z i tre obbligatori verdi. R76 in lista.

## 18:33Z
- 18:33Z nessun conflitto sulla ricostruzione di F, 309.189 B, prove verdi. Patch a C dopo l'hash di E.

## 18:55Z
- 18:55Z F fermo per la quota.
