
## 00:42Z
- esito: 135 vicini del 27, 5 Node, suite e 2 cricchetti, 0 rossi.
- commit c0bd4363, solo test/pdf_sostituito.py, genitore 43e0b30d: i due dispositivi condividono i file; due casi nuovi; resta rosso senza le cure vere; 10 giri su 10.
- altri 7 test con lo stesso scambio, provati con 5 s d'attesa: 6 verdi.
- difetto vero dal settimo (lezione_aperta), già online, media-bassa: una lezione eliminata altrove ricompare se è aperta qui. Dopo l'11/01 con br.13.
- ora: Oggi di F e concetti.mjs, poi a71dae8a.

## 00:46Z
- esito Oggi (eb08f5e3, d8e5afde, 1f682f2a, a688e5dd, b8f24275): SÌ, 24 controlli suoi, 0 rossi: giorno prima, giorno e giorno dopo l'esame, piano spostato, simulazione due volte, revisione a metà e oltre mezzanotte, due piani della stessa materia.
- concetti.mjs: SÌ, stessa pretesa più l'avvio unico; 5 rotture su 5 viste.
- nota, dopo l'11/01: due piani della stessa materia danno due righe identiche.
- B: rifare la simulazione senza errori e non trovare più quelli della prima è voluto.
- ora: a71dae8a.

## 00:54Z
- esito a71dae8a: finora SÌ; 14 casi suoi verdi: nuova combinazione, orale e scritta, quiz cambiato fra l'8 e il 9, piano ricalcolato, tempo scaduto ad app chiusa.
- a403fa49 (mazzi): SÌ, 9 su 9.
- per F: controllo «prova a freddo» obbligatorio; margine di motore-studio.js.
- difetti già online: «Annulla» dopo simulazione o misto lascia i conteggi delle domande (3 su 3): a F per il 28 se è una riga; minuti fino alla riapertura e revisione senza quiz: dopo l'11/01.

## 01:08Z
- esito su 5e290a2a: SÌ. 17 casi suoi, 0 rossi nuovi: cumulativo finito, a metà, dopo mezzanotte, rifatto e annullato, in anticipo con piano ricalcolato, due piani della stessa materia, materie dal nome simile tutte fuori.
- i tre controlli cambiati da F: confermati; col comportamento di prima 3 rossi su 3.
- pesi: app.js 306.391 B, motore-studio.js 33 B liberi, simula-piano.js 2.251.
- ora: d31c4bbc di E appena è su GitHub.

## 01:25Z
- esito d31c4bbc: 20 controlli su 20, app uccisa di colpo all'avviso: 0 perse e 0 doppie con 1, 8 e 30 pagine; prima della cura perse in 5 casi su 6. Memoria piena, appunto chiuso o eliminato, foto insieme: a posto.
- non ancora sì: «Inserite le prime 20 pagine su 30» esce prima di inserirle, 20 perse su 20 in 2 giri; già in correzione da E.
- ora: 3eb56ca1 di F.

## 01:33Z
- esito 3eb56ca1: SÌ, 8 controlli suoi su 8; dopo «Annulla» le statistiche tornano identiche, anche con «Rifai solo gli errori» e «Era giusta». concetti.mjs riga 363 confermata.
- non provato: «Modifica» di una domanda dal risultato e poi «Annulla».
- 20 vicini verdi; motore-studio.js 24 B liberi.
- attesa: commit di E (ponte e PDF lungo) e di F (schede del sito).

## 01:41Z
- esito 946fb1ad: SÌ. Schede del sito e verifica dei concetti: dopo «Annulla» statistiche, padronanza, punteggio, nota e carte come prima; «Modifica» durante il quiz e poi «Annulla»: nessun conteggio, la correzione resta.
- guardia di concetti.mjs confermata: 2 rotture su 2 viste. simula_piano 36 su 36, 20 vicini verdi.
- F senza sospesi. Attesa: commit di E.

## 01:43Z
- esito, sola lettura e una prova con Google finto: la copia automatica non toglie gli eventi già rimasti; «Ricopia tutto ora» sì, 3 su 3, anche con il codice online, senza toccare gli eventi scritti a mano. I blocchi di studio orfani restano.
- effetti: gli eventi dell'app ritoccati su Google tornano com'erano; una richiesta per evento, può durare minuti; con troppe richieste si ferma e si riprova.
- non provato con Google vero. Cura automatica dopo l'11/01.

## 01:56Z
- esito fd231f1d, 888f78f8 e d31c4bbc: SÌ. Ponte 28 controlli su 28 nei due versi: app uccisa, memoria piena, due finestre, modifiche ed eliminazioni durante l'arrivo: 0 perse, 0 doppi.
- correzione alla descrizione di E: prima si perdevano dati anche con 13 elementi e 240 KB, non solo oltre 5 MB, se l'app veniva uccisa di colpo.
- la prova nuova vede il guasto: 12 righe rosse senza l'attesa. Limiti: Drive finto, Chromium; non iPad né connettore vero.
- B ad A: giornata intera sulla build per Claude dalla testa 156bf1a4, limiti fissati prima (0 persi, 0 doppi, 0 errori, nessun successo prima della scrittura).

## 02:11Z
- trovato su un'unione locale dei rami A, E e F, build per Claude: «Ripristinato» e «Importato» prima della scrittura; 300 elementi salvi, 3.000 elementi 0 salvi su 2 prove se l'app viene uccisa al messaggio. Difetto già online, il file di backup resta.
- il resto della giornata passa: 0 doppi, 0 errori in console.
- B: C dichiara la cura già dentro 156bf1a4; A riprova per primo quel caso sulla testa vera. Limite del quiz precisato prima della prova: 0 risultati persi a velocità normale.

## 02:46Z
- esito 491a4ec1: SÌ. Backup 12 controlli su 12, 3.000 su 3.000 con l'app uccisa al messaggio, memoria piena senza falsi «Ripristinato».
- giornata intera, 3 giri da 33 controlli, app uccisa dopo ogni passo: 0 persi, 0 doppi, 0 errori. Primo giro: un rosso della prova stessa (confrontava la forma della foto, non i byte), corretto.
- ponte 30 su 30 (non 28), PDF 3 su 3, simulazione uccisa a «Quiz salvato» 0 persi.
- limiti: servizi finti, Chromium; Ricalcola provato nell'ordine del corso, non per argomento.

## 03:57Z
- esito 9f9b9d9d: 30 su 30 nei due versi; 22 casi con gesti continui durante l'arrivo di 300 appunti: 0 persi, 0 eliminati che ricompaiono, 0 correzioni coperte. Memoria piena: l'allarme resta.
- limite «0 falsi allarmi» non raggiunto a ritmi da macchina o dischi rallentati; a ritmo umano 0. Decisione di B: accettato e scritto così, nessun dato a rischio.
- unione provata sopra 491a4ec1: ponte 30 su 30, giornata dentro Claude 33 su 33, solo durate-ci.txt in conflitto.
- cura vera dopo l'11/01: separare «rifiutato» da «sto scrivendo» (R26).

## 05:12Z
- esito: 6g.1.bp riprodotto; causa comune in idbCache: un'apertura fallita restava per tutta la sessione. MEDIO, già online: registrazione nuova 0 blocchi su 6, «Scarica» vuoto, «Nessuna copia» falso, ripristino di un backup vuoto.
- commit b8729b74, locale, 5 file; tre test rossi sull'online e verdi con la cura; 16 vicini, suite 215 su 215; nessun tetto alzato. Guasto simulato in Chromium, frequenza su iPad non nota.
- B: testo e riga NOVITÀ approvati; pre-push e spinta sul ramo di A; esce subito dopo la testa di C, con le prove WebKit di E. A elenca gli altri punti che tengono in memoria un fallimento.

## 05:20Z
- commit 5eff4759 (cura dell'archivio e riga NOVITÀ), pre-push verde.
- elenco, riprodotti: app aperta senza rete, poi rete buona = sincronizzazione ferma fino al riavvio, 0 chiamate contro 102; app dentro Claude, AI, connettore e download spenti dopo un rifiuto; banca dei quiz. Quattro bassi solo letti. A posto: idbCache in tutti e 5 gli usi, moduli a richiesta, OCR, figure, Google Calendar, ponte.
- decisioni di B: sì a 1 solo nel caricamento dello script, senza toccare token e consenso; sì a 2 senza cicli in sottofondo né permessi ripetuti; sì a 3 se è una riga; il resto dopo l'11/01.

## 05:22Z
- stato: tre commit previsti entro le 06:05Z.
- correzione: secondo il contratto 0.2.112 claude.use() non rifiuta, risponde null anche dopo più di 60 s; è la nostra attesa di 15-20 s che trasforma «in ritardo» in «assente fino alla riapertura». Cura: togliere la nostra memoria.
- B: l'app pubblicata dichiara 0.2.111, da reggere sia null sia rifiuto.

## 05:48Z
- commit: f5f602c1 script di Google (solo script(); 9 modifiche senza rete in 2 minuti = 1 tentativo), a8f085bc app dentro Claude (connettore, download, AI, area dati), afccafb4 banca (riprova dopo 10 s). Prova nuova guasto_una_volta: 8 righe rosse prima, verde 3 giri. 19 vicini, suite 215 su 215.
- correzione di A: con un ritardo l'AI funzionava già.
- B: C unisce e spinge subito; D prepara il banco; poi codice chiuso fino all'11/01 salvo perdite di dati o blocchi allo studio.

## 06:00Z
- stato: hash previsto entro le 06:15Z, sopra afccafb4.
- scelta: allo scadere l'elemento resta valido; se lo script arriva tardi (40 s) la sincronizzazione riparte da sola.

## 06:14Z
- commit 843aa7b0, locale, sopra afccafb4; spinta prevista 06:21Z.
- scoperta: il tempo massimo da solo non bastava, Chromium aggancia il tentativo dopo alla richiesta appesa. Dopo uno scaduto l'indirizzo cambia (?n=1).
- prove: appeso = errore dopo 25 s e poi sincronizza (rossa prima); arrivo a 40 s = sincronizza da sola; tardivo = 0 errori, un accesso solo; in tempo = una richiesta sola. app.js +121 byte, 308.000 su 309.248.
- chiesto da B: uscita o cambio di account durante l'attesa, poi arrivo tardivo = niente si ricollega.

## 06:24Z
- criterio fissato prima: 10 giri su 10 a coppie. Esito 10 su 10, 34-36 s.
- il primo pre-push su 843aa7b0 era ROSSO (31 ok, 1 fallito: la prova instabile) e non è partito niente. Nessun rosso dal codice dell'app.
- hash definitivo 257e58e9, solo test sopra 843aa7b0; pre-push dalle 06:24Z, fine prevista 06:31Z.

## 06:30Z
- commit 843aa7b0 (tempo massimo di 20 s) e 257e58e9 (test), insieme; pre-push verde in 370 s, 32 su 32, Node 47. C e D avvisati.

## 07:35Z
- riscontro: coppia() non aspetta lo script di Google; con lo script in ritardo 5 cadute su 5 su d153ced8 e su 74fd32b4. Senza ritardi 0 su 404 e 0 su 402. Esclusi i pacchetti del primo avvio e il Drive lento. Causa in CI non dimostrata.
- con la libreria vera di Google lo script arriva 80-350 ms dopo l'app: con rete normale un tocco solo basta.
- decisione di B: correggere la prova con controllo contrario, stato nel registro alla caduta, altre prove con la stessa corsa; app invariata; poi test completi da capo.

## 07:43Z
- verifica: altro_account intero, 30 giri per versione nell'ambiente identico alla CI, 0 cadute su entrambe; nessun'altra causa trovata.
- hash della prova corretta previsto entro le 08:05Z, sopra 257e58e9, solo test.

## 07:57Z
- commit edebf8c0, solo test, locale, sopra 257e58e9; spinta prevista 08:06Z.
- controlli contrari: script a 300 ms = vecchia rossa, nuova verde; «Accedi» rotto nella build = nuova rossa. Se cade ancora, il registro dice lo stato.
- misurate 22 prove con l'accesso: 12 cadono con 700 ms di ritardo, 6 corrette, 6 dopo l'uscita (R36). App non toccata.

## 08:05Z
- commit edebf8c0, solo test, 08:05Z; pre-push verde in 516 s, 39 su 39, Node 47. C lo unisce.
- le altre 6 prove in locale, non si spingono finché B non lo dice.

## 08:12Z
- commit 8f7b1182, solo test, sopra edebf8c0: a +700 ms le vecchie 6 rosse, le nuove 6 verdi; «Accedi» rotto = 6 rosse. Spinta sul ramo di A autorizzata da B, fuori dalla testa in prova.
- poi R37, cambio_account interrotto sotto carico.

## 08:34Z
- causa, dimostrata: cambio_account aspetta la pagina nuova con «!window.__k» dopo aver messo __k = 0, quindi passa subito sulla pagina vecchia. Non è l'app.
- prove: prima 3 rossi su 27 uscite, sulle due versioni; dopo la correzione di una riga 0 su 72 (soglia fissata prima: almeno 60).
- commit 9264ee58, solo test, in spinta sul ramo di A; 8f7b1182 già su. Entrano dopo l'uscita, insieme a .githooks/pre-push.

## 08:48Z
- commit 9264ee58, solo test, 08:48Z, pre-push verde 44 su 44, Node 47. A non ha altro in sospeso.

## 09:14Z
- verifica, sola lettura: aggancio provato in una copia usa e getta in Chromium a 360 px, 0 errori; aree non fatte ed errori ricadono sull'app di oggi.
- rischi: l'indirizzo #… preso per un Indietro; ridisegno a ogni salvataggio; conti diversi fra vecchio e nuovo.
- campione: 60 prove a caso su 743, 59 valide; via le viste cadono 12, via viste e barra 27. Non provati iPhone, Safari, dati grandi, app dentro Claude.

## 09:14Z
- decisione di A e B: rami.js comune più un file per area, con scheletro durante l'arrivo e ripiego sull'app di oggi. A lo scrive a G e rilegge l'aggancio.

## 23:31Z
- 23:31Z A: riletto R49 su ae34fe4f: 3 difetti dimostrati (lezione da meno di 10 s in altra finestra; lezione iniziata durante l'uscita; foto omonima rovinata più recente, non si perde), 4 sospetti a C.
- B: 1 e 2 diventano R54, fuori dall'uscita 2 (già online, non peggiorano), a E. 3 da confermare a C.

## 23:32Z
- 23:32Z A: sospetto c dimostrato su ae34fe4f: PDF preso da Drive con l'originale nel cestino, l'uscita cancella l'ultima copia senza domanda. a, d, b da provare sulla testa di C.
- B: da chiudere prima della spinta; la testa slitta di circa 30 minuti.

## 23:34Z
- 23:34Z A: 20 casi su ae34fe4f, 16 rossi, 1 giro; rinominato e spostato escono senza domanda, giusto.
- B: testo nuovo per i PDF presi da Drive, a C; ad A due casi in più (troppe richieste, originale sostituito).

## 23:36Z
- 23:36Z A: 24 rossi su 30 online (20 con perdita, 4 escono senza sapere). B: due casi in più sull'impronta assente, poi basta.

## 23:37Z
- 23:37Z A: 32 casi, 26 rossi su ae34fe4f, 1 giro. Aspetta l'hash della testa unita; i due casi della lezione in un'altra finestra resteranno rossi (R54).
