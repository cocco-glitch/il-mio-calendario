
## 00:06Z
- 00:05Z CI 53215518412 su 8c139c09 verde 10 su 10. Manca il verdetto di D; messa online al mattino.

## 00:10Z
- 00:12Z B: pacchetto pronto e intatto; delle sette scritte di D, quattro sono davvero nuove. Si chiedono al mattino.

## 01:06Z
- 01:05Z e4c8bf4c verde, D sì. G unisce anche i dati rovinati, NOVITÀ e guida: una testa sola.

## 02:48Z
- 02:50Z B: l'attesa della versione unica era scaduta dopo 2 ore, rimessa. G: giro intero 16.814 casi, 0 difetti; prima spinta bloccata dal pre-push (3 prove Node senza la vera norm(), app identica), corretta; seconda spinta in corso dalle 02:42Z. D controlli che le tre prove non abbiano perso verifiche.

## 03:25Z
- 03:25Z G: 15e567e3 su claude/magical-shannon-kf9c1g, pre-push verde 2.533 s (Node 49, E2E 203), 16.814 casi 0 difetti, app.js 4 B liberi (la prossima aggiunta lì deve prima togliere). CI lanciata da B. D: verifica della differenza da e4c8bf4c, con combinazioni di due guasti insieme. Online dopo i quiz, col sì dell'utente a foto e testi.

## 03:26Z
- 03:30Z B ha letto la differenza di src in 15e567e3. Sospetti NON riprodotti: n2 non passa più da String() (numero dall'AI → TypeError?); parseFloat nei campi numerici («2026-12-31» → 2026?). D li prova prima e dopo; se il primo è vero la cura è di G.

## 04:00Z
- 04:00Z D: NO a 15e567e3. «1 h 30» diventa «1 min» (parseFloat in 03-modello.ts). Il sospetto su n2 NON si riproduce: norm() fa già String().
- B: cura di una riga a G, più un caso che diventi rosso; meglio un valore assente che uno falso. Quiz (8c139c09) e N128 (e4c8bf4c) restano SÌ.
- N143 in lista: quattro difetti vecchi con due guasti insieme, dopo l'11/01.

## 04:04Z
- 04:05Z D: soglie-min.md 584dff38 congelate prima dell'hash. La cura di una riga lasciava «undefined min» in Calendario > Giorno: serve anche 08-viste.ts:459. Passata a G.
- D misura: con e4c8bf4c «1 h 30» in un piano importato lascia vuoti i primi 4 giorni dell'altro piano dopo «Ricalcola»; con la cura no. Non misurato sulla versione online.

## 04:06Z
- 04:06Z G: riga della porta curata in locale, caso con nove testi rosso con parseFloat e verde con la cura; app.js 2 B liberi. Il «45 min» di Oggi è il blocco del profilo di studio. Manca la seconda riga (08-viste.ts:459), mandata alle 04:05Z. Spinta dopo la fine della CI su 15e567e3; hash previsto verso le 05:00Z.
- B: attesa della testa nuova avviata, lancia la CI da sola.

## 04:08Z
- 04:07Z CI 53241802564 su 15e567e3: rossi orologio_sync (libro eliminato che non arriva all'altro dispositivo), campi_unione C14, salvataggi_lotto D. Il pre-push di G non le aveva scelte (203 su 821).
- B, lettura da verificare: «+» su libro.nome, libro.materia e carta.mazzo tratta come rovinato un record sano a cui manca un campo. Spinta fermata, prove intoccabili, G rivede ogni «+» nuovo.
- D: misura se lo stesso meccanismo riporta record eliminati già nella versione online e in quella dei quiz.

## 04:30Z
- 04:30Z D: difetto già online su statq rovinati, 8 guasti su 4.732; soglie-ritorno.md 90fd5e7b. Eliminazioni di record ripuliti: 0 su 6.462 tornano a orologi pari, 11 (solo statq senza sk) con 25 h di scarto.
- D causa del libro: unione a vuoto che alza la data di 1 ms, più campo mancante ripulito, più orologio indietro.
- B: cura a C su e4c8bf4c, patch a G, testa unica; app.js fino a 311.040 B. I quiz (8c139c09) non peggiorano nulla e non si bloccano.

## 04:31Z
- 04:31Z G: tolto il «+» da libro.nome/materia, lezione.schermate/pagine, carta.mazzo, esame.nome; tenuto su qcreato.domande (B d'accordo). Prova nuova campi_assenti.py, 25 casi × 3 orologi. Le tre prove rosse ora verdi, non toccate. app.js 4 B liberi.
- B: il gancio deve scegliere le prove di sincronizzazione quando cambia 03-modello.ts. Una sola spinta, dopo la patch di C.

## 04:34Z
- 04:34Z G: c92650827 in locale, non spinto. Spiegate C14 e salvataggi_lotto D (stessa radice, il «+»). Il gancio ora sceglie sempre le prove di sincronizzazione quando cambia 03-modello.ts o un'unione. In corso 175 prove e giro intero, circa 1 h 50; poi la patch di C.
- B: N145 (titolo tagliato in Calendario > Giorno) dopo l'11/01, non perde dati.

## 04:34Z
- 04:34Z D: storia completa letta, 4.000 storie simulate, 0 forme guaste. Restano solo i file esterni già rovinati. Soglie della testa unica congelate: soglie-unica.md 0dee088f (9 punti), più soglie-min.md.

## 04:38Z
- 04:38Z C: banco statq 232 casi, da 8 blocchi a 0. Patch prevista 06:15Z. Peso 155 B oltre 311.040: B alza il limite possibile a 311.296 se serve, col numero misurato.

## 05:15Z
- 05:14Z C: patch 7dd86302 su e4c8bf4c. Un record che non si unisce va con «vince l'ultimo», chi perde va nel cestino locale, gli altri proseguono. Date alzate da sole: da 594 combinazioni a 0 su 7.224 casi. Nel ponte con Claude due invii che non si univano perdevano il primo: curato. unione_rovinati 27 falliti → 0; banco 4.738 casi → 0; pre-push senza spinta verde.
- B: G unisce, pre-push, spinta; app.js previsto 311.205 B su 311.296. Poi CI e D (U1–U9).

## 05:18Z
- 05:18Z G: unione fatta, app.js 311.208 B su 311.296 (limite confermato da B). Libro senza nome faceva cadere la Biblioteca (mai spinto): rimesso il «+» solo a libro.nome. Chiave doppia nel gancio corretta, con guardia.

## 05:22Z
- 05:22Z G: unione verde su campi_assenti, unione_rovinati, orologio_sync, forma_rami, Node 215/215. In corso 176 prove di sync e unione, poi giro intero, pre-push, spinta verso le 07:45Z. CI fino alle 08:30Z circa, poi D: esito previsto verso le 09:00Z.

## 05:45Z
- 05:45Z B: quiz pronti, mancano quattro scritte da approvare: non pubblicati, perché il sì di ieri non le copre. Correzioni: G in prova sull'unione 046cffc16, spinta prevista 07:45Z. A, C, E libere; D aspetta l'hash; F ferma in attesa dell'utente. Nessuna sessione bloccata senza motivo.

## 07:27Z
- 07:26Z G: spinta NON fatta. Su 046cffc16 rossi campi_unione C14 (il «+» su libro.nome) e 1 difetto su 16.814 casi (esame senza nome scriveva «undefined» in Oggi e Calendario). Curati in locale; 175 prove su 176 verdi; app.js 311.210 B su 311.296.
- 07:28Z B → G: accettato. Prima del pre-push: tutti i lettori di libro.nome, ripieghi mai salvati nei dati, e le tre prove rosse della CI 53241802564. Un pre-push solo, poi hash a B e D.
- B: pronta verso le 10:00Z (11:00 ora locale) invece delle 09:00Z, se non escono altri rossi.

## 07:38Z
- 07:38Z G: cercando col compilatore tutti i lettori del nome mancante ne ha trovati altri 5 che cadevano, curati. Prova nuova: il nome di ripiego non si salva nel record e la data resta uguale qui e su Drive (rossa su 046cffc16). Eccezione voluta: la fotografia dell'esame, che è un record suo.
- Residuo N146: circa 27 scritte che direbbero «undefined», senza cadute. In corso il giro libro ed esame e 85 prove di sincronizzazione.

## 08:08Z
- 08:08Z G: b436e4231 (locale): 1.974 casi libro ed esame, 48 viste, 0 difetti; 86 prove su 86. Gli altri tipi di record e 91 prove di sincronizzazione sono misurati su 046cffc16, non rifatti: li copre la CI completa. Pre-push e spinta in corso, fine prevista 08:51Z.
- METODO (G): per trovare chi legge un campo che può mancare, renderlo facoltativo in una copia dei sorgenti e far elencare i lettori a tsc; le scritte unite con «+» vanno cercate a parte. Da rifare per ogni campo tolto dai «+» di FORMA_REC.

## 08:14Z
- 08:14Z G: primo pre-push fermo dopo 136 s, niente spinto: un'attesa a tempo fisso nella prova nuova (cricchetto_attese 539 su 538). Limite non toccato, prova corretta: verde 3 su 3, rossa sui due codici difettosi. Codice dell'app uguale a b436e4231. Secondo pre-push: 215 prove su 823, spinta prevista 09:00Z.

## 08:50Z
- 08:50Z UTENTE: «approvo» alle quattro scritte e alla messa online dei quiz, su sito e app dentro Claude. Fine della modalità notte.
- B: main 2bcf17f7, CI 53215518412 verde, pacchetto intatto (389 file, 129 da mandare). Spinta di 8c139c09 partita.

## 08:51Z
- 08:49Z G: spinta 9ede90b8af1c52df259e491fa417944b87b8949d, pre-push verde 2.089 s, Node 49 su 49, E2E 215 su 215. CI 53274443347 in corso.
- PESI: liberi 1 B in motore-studio.js, 3 in backup.js e giornata.js; la firma della build ne sposta 2–4. Prima della prossima testa B alza quei tre tetti del minimo, con misura e motivo in CONSTRAINTS.md.

## 09:18Z
- 09:15Z main = 8c139c09, pre-push verde 1.496 s, E2E 183 su 183. Sito: deployment 9021313348, 131 file su 131 uguali, prova a 360 px senza errori.
- 09:18Z app dentro Claude 1798881512-c120, 389 file uguali al pacchetto. D fa il controllo online.
- Mancano: prova su iPhone e iPad veri e con Claude vero.

## 09:23Z
- 09:21Z UTENTE, foto dall'iPad: «qui è tagliato» (riquadro «Lezione» della scala).
- B: riprodotto su 8c139c09. Due pezzi definiscono le stesse classi rm-li e rm-st; gli stili di Impostazioni restano nella pagina. A G: cura, prova nei due versi, cricchetto. Entra nelle correzioni.

## 09:29Z
- 09:28Z G: riprodotto, 28 elementi cambiano a 360 e 1180 px. Cura: rinominate le due classi in Impostazioni (rm-li → rm-il, rm-st → rm-ib), che cura i due versi e tocca una prova invece di sei. In corso il confronto degli stili di circa 47 viste, da sole e con tutti i pezzi caricati, nei due ordini; poi cricchetto e tre tetti. Ora da confermare.
- 09:27Z CI 53274443347: 4 su 10 verdi, 6 in corso, nessun rosso. G non spinge finché non è finita.

## 09:34Z
- 09:34Z CI 53274443347 su 9ede90b8 VERDE, 10 su 10. D dà il verdetto su questa testa; sopra entra solo N147. G può spingere.

## 09:36Z
- 09:35Z D: quiz online a posto (sito 408 file su 408, app 389 su 389, aggiornamento 12 su 12). Testa unica 9ede90b8: SÌ, scarto su U6 (10 casi su 6.487, letti uguali).
- 09:36Z B: U6 accettato per iscritto; chiesta la lettura anche negli altri tre ordini. N148 generatore casuale, N149 indirizzo nel repository pubblico: lo decide l'utente.

## 09:42Z
- 09:42Z G: quattro conflitti veri, non uno: scala e Impostazioni (rm-li, rm-st, 28 elementi); Calendario e Biblioteca (rm-tes, titolo a 56 px); Wind e le altre aree (rm-rg:focus-within, cornice verde); «Scegli argomenti» e tutta l'app (regola senza classe: icone ruotate di 90° o grigie). Dopo la cura 48 viste, 0 differenze a 360 e 1180 px. app.js 311.227 B.
- Mancano prova fissa, cricchetto, tre tetti. Commit verso le 10:45Z, spinta 11:25Z, CI 12:10Z, D 12:15Z (stima di B).

## 09:42Z
- UTENTE: «si grazie» alla sostituzione dell'indirizzo nei file di prova.
- B → C: patch di sole prove sopra 9ede90b8 con cricchetto, a G entro le 10:35Z; se tarda esce dopo, N147 non aspetta.

## 09:49Z
- 09:49Z D: U6, 40 letture su 40 uguali nei quattro ordini. N147 mancato da D nei quiz perché provava ogni schermata da sola. Su 9ede90b8 cambiano 18 schermate su 23 a 360 px e 20 su 23 a 1180 px. Soglie soglie-n147.md fc7bc4b6, scritte prima dell'hash.
- REGOLA (B): ogni controllo di schermate si fa da sola E dopo averne aperte altre. D aggiunge Crea, coda, fine quiz e «Scegli argomenti».
- Cricchetto: vietata la stessa classe nuda in due pezzi e vietato un selettore senza classe o id del pezzo.

## 09:57Z
- 09:56Z G: altri due conflitti: Wind e Impostazioni da 760 px (rm-du) e ordine di carico degli stili comuni. Prova nuova stili_pezzi (11 schermate, due ordini, 360 e 1180 px) e cricchetto_stili nei controlli brevi. Tetti: motore-studio.js 31,05, backup.js 3,35, giornata.js 4,3 KB. Spinta prevista 11:00–11:10Z.
- B: scarto su V2 accettato per iscritto (.rm-lato h2 nel foglio comune: cambia solo con parole lunghissime nella colonna di Home); D controlla i titoli normali.

## 10:08Z
- 10:07Z C: N149 fatta (8e1dbc24, 19 file, codice dell'app uguale). Le prove dipendevano dall'impronta dell'account ammesso: ora usano un proprietario finto. 84 su 84 verdi, controlli brevi 18 su 18. Resta la storia di git: solo consiglio all'utente.

## 10:12Z
- 10:12Z D: N147 c'è dalla scala (2bcf17f7), non dai quiz: stessi numeri sulle tre versioni. Soglie soglie-n147-v2.md 4d94f5af (sostituiscono fc7bc4b6), 27 schermate, 12 «altre», tre stati, anche aperta per prima. Base su 9ede90b8: 21 diverse a 360 px, 22 a 1180 px, rumore del banco 0. Non provati: tema scuro e Safari.
- REGOLA: ogni schermata si prova da sola, dopo le altre e aperta per prima.

## 10:17Z
- 10:17Z G: pre-push partito su 193f04941 (41b69e0c6 N147, 193f04941 N149). Fine prevista 10:55–11:05Z. 22 schermate da sole uguali a prima, salvo il titolo lungo nella colonna di Home.
- wind_rami W14: 1 rossa su 11 sul codice nuovo, 0 su 10 sul vecchio. Numeri piccoli: B fa fare a C 60 giri su tutt'e due e chiede la causa.

## 10:22Z
- 10:21Z G: primo pre-push fermo dopo 137 s: le due prove nuove stampavano «TUTTO VERDE» e tutti.sh cerca «TUTTO OK». Corretto in 91df3e278, codice dell'app uguale a 41b69e0c6. Secondo pre-push, circa 198 prove, fine prevista 10:58–11:05Z.

## 10:31Z
- 10:30Z C: W14 su 9ede90b8 60 giri verdi su 60. Il rosso ha però la forma di un difetto vero dell'app, già online: due ridisegni ravvicinati fanno saltare la chat in cima. Riprodotto 6 su 6 con un pezzo in ritardo. N150, a C, dopo N147.

## 11:01Z
- 11:00Z G: pre-push ROSSO dopo 2.332 s, 192 su 197. Rosse: barra_rami, sync_tocco, proteggi_dati, libro_unione, campi_unione. Sospetto N149, non provato.
- B: G le lancia senza N149, C con N149 da sola. Se la causa è N149 esce da questa testa e N147 riparte da sola. Stima nuova: N147 spinta 11:50Z, CI 12:35Z, D 12:45Z.

## 11:05Z
- 11:05Z C: 4 rossi su 5 sono di N149 (sync_tocco, proteggi_dati, libro_unione, campi_unione); barra_rami no. «84 su 84» era vero, ma la catena conta 108 prove. N149 rifatta (89dcb55a2), esce con N150.
- B → G: N147 da sola, prima la causa di barra_rami.

## 11:05Z
- 11:05Z G: barra_rami era N147: la prova cercava .rm-st, ora .rm-ib; nome corretto, asserzione identica. Testa 88401fccf = 9ede90b8 + 3 commit, senza N149; codice dell'app uguale a 41b69e0c6. Le 5 rosse lì sono verdi. Terzo pre-push, fine prevista 11:45–11:50Z. Per N149 le prove da sistemare erano 13.

## 11:42Z
- 11:40Z G: spinta 88401fccfa57a089cedf20d1974ec9accf73d8f8, pre-push verde 2.129 s, Node 49 su 49, E2E 190 su 190. CI 53292311200 lanciata 11:41Z.
- B: pacchetto e script di uscita in preparazione; niente online senza CI verde, sì di D e sì dell'utente.

## 11:42Z
- B: pacchetto pubCORR da 88401fcc, 389 file, 129 cambiati, nessuno tolto. Scala dopo Impostazioni, rifatta in scuro a 1180 e 360 px: nessun taglio.
- B: foto e testi mandati all'utente, chiesto un solo sì per sito e app dentro Claude, valido solo con CI verde e sì di D.

## 11:56Z
- 11:55Z C: W14 60 su 60 anche su 88401fcc. Controprova account su N149: le prove che devono rifiutare restano rosse se tolgo il rifiuto. Giro N149: 200 su 202; coda_motore e coda_rovinata cadono a volte anche senza N149: N151, a E.

## 11:56Z
- 11:56Z C corregge: coda_rovinata rossa 2 su 3 sulla base e 1 su 3 con N149 (etichette scambiate). Sintomi: «Riprendi» manca dal menu, o la riga sparisce durante il tocco.

## 12:15Z
- 12:15Z C: N149 = f58389ef, N150 = c814fff8, sopra 88401fcc. 131 prove sulla testa: 130 verdi, rossa coda_rovinata (N151). 153 solo su 9ede90b8, verdi. Suite completa, CI e WebKit non ancora girati.
- B: via alla spinta sul ramo di C; main e claude/magical-shannon non si toccano.

## 12:18Z
- 12:17Z E: N151, 27593e49b, difetto vero raro e due prove corrette. Le righe della coda non si muovono di continuo (8 fotogrammi su 1.044).
- B: C ferma il pre-push, mette N151 sopra c814fff81 e spinge una volta sola.

## 12:18Z
- 12:18Z E: patch di N151 a C con impronta. Testo di N151.b proposto, da approvare dopo l'11/01.

## 12:26Z
- B: CI 53292311200 su 88401fcc finita: success. Mancano il verdetto di D e il sì dell'utente.
- 12:19Z C: testa locale 8de9bbcd6 (N149 + N150 + N151), pre-push previsto finito 13:05–13:25Z.

## 12:26Z
- 12:26Z D: SÌ su 88401fcc. Stili diversi da 21–22 schermate a 0; scuro uguale; 5 prove con nomi cambiati, stessi conteggi, nessuna a vuoto. Impostazioni → argomento su Safari NON provato: lo prova l'utente dopo l'uscita.
- B accetta per iscritto i due scarti di sola posizione (3 px in «Spazio sul dispositivo», striscia dei giorni a 360 px già nella base).
- Online solo dopo il sì dell'utente, non ancora arrivato.

## 12:27Z
- UTENTE: «si» ai testi e alla messa online di 88401fcc su sito e app dentro Claude.
- B: spinta su main partita con pre-push completo.

## 12:33Z
- 12:33Z D: soglie-testa-c-v3.md ffdfcc48, fissate prima del codice. N151 riprodotta a ordine forzato su 88401fcc: 9 guasti su 24 con COPPIE di gesti (Pausa→Riprendi, Togli→Annulla, Ferma tutto→Riprendi tutto) su argomenti con più gruppi di domande; 0 su 40 con un gesto solo, 0 con un gruppo solo.
- N150: sulla base chi rilegge più su finisce in cima 6 casi su 24 con ridisegni nello stesso giro.
- B: il consiglio «evita Annulla» dato all'utente si restringe: evitare di riprendere subito dopo aver messo in pausa o tolto.

## 12:35Z
- 12:35Z C: spinta fermata, niente uscito. Il banco di D ha mostrato che uscendo subito da Wind un «+» restava sulla Home: ora 0, con prova. N151 23 su 23, coda_motore e coda_rovinata 3 su 3. wind-rami.js 6.650 B su 6.656. Fine prevista 13:15–13:35Z.

## 13:05Z
- 13:02Z main = 88401fcc, pre-push verde 2.055 s; sito 131 file su 131, deployment 9024288850. 13:04Z app dentro Claude 1798895091-677e, 389 file su 389 uguali al pacchetto.
- Da far provare all'utente: Impostazioni → argomento → Impostazioni su iPad e iPhone.

## 13:05Z
- B: handoff allineato all'uscita delle 13:04Z.

## 13:12Z
- B: tolto PREPUSH=0 da diario/diario.sh.
- B: le 11 copie di prove sul ramo del diario NON cambiate: diventerebbero rosse sul codice vecchio. N149.a, dopo l'11/01.

## 13:13Z
- B: handoff riscritto sullo stato delle 13:15Z; copia su Drive in aggiornamento (la vecchia si rinomina, non si cancella).

## 13:14Z
- 13:14Z B: «00 - HANDOFF-ATTIVO.md» su Drive è il nuovo (id 1GBvl6Y1MBbpQp7Fnya873s8ENUq0FVpq, 18.647 B); il precedente rinominato «(vecchio 02-01-2027 a)», niente cancellato.
- B → E: Impostazioni → argomento e gli altri conflitti curati, provati in WebKit sulla versione online. Solo misura.

## 13:30Z
- 13:30Z D: sito 408 su 408, app dentro Claude 389 su 389, aggiornamento 12 su 12, 27 schermate una dopo l'altra 0 stili diversi, 9 prove su 9. Safari vero non provato.
- N151: chiudere l'app e riaprire la coda risolve il blocco, 7 su 7, 0 domande ripagate.

## 13:33Z
- 13:33Z E: su 88401fcc in WebKitGTK 2.52.6, scuro, 360 e 1180 px, 120 controlli su 120; controprova rossa sul codice di prima. L'iPad vero resta da guardare.
- Due cose fuori da N147: titolo di Impostazioni disallineato (N152, dopo l'11/01) e avviso che copre «Avanti» nel quiz a 360 px (N153, E misura).

## 13:35Z
- 13:34Z C: spinta 7fbbb687b85bd325452cc8e8d5f8e907b22a5776, pre-push verde 3.098 s, E2E 236 su 236, Node 49. CI 53304558224 lanciata.
- B: letta la differenza in src (4 file), pacchetto e script pronti.

## 13:40Z
- UTENTE: «si» alla messa online di 7fbbb687 su sito e app dentro Claude, solo con test tutti verdi e sì di D.
- B: la spinta parte da sola quando ci sono entrambi; il sì di D lo registro io dopo averlo letto.

## 13:40Z
- 13:40Z E: l'avviso nel quiz a 360 px copre una risposta della domanda dopo, non «Avanti». Costa un tocco, nessun dato perso. B: dopo l'11/01, d'accordo con E.

## 13:41Z
- 13:41Z E: archivio di N153 consegnato all'utente nella sessione E; N151 in 7fbbb687 identica alla sua patch.

## 14:19Z
- B: CI 53304558224 su 7fbbb687: completed failure. Manca il verdetto di D.

## 14:19Z
- 14:19Z CI 53304558224: 8 gruppi verdi, 2 rossi. svuota_account V3 (c): contesto distrutto da una navigazione. stili_pezzi T1 360 px: «Impostazioni › dati» 529,375 contro 546,25 px.
- La spinta su main non è partita. Cause a C e a G, niente rilancio allo stesso codice. Online resta 88401fcc.

## 14:27Z
- 14:26Z C: causa riprodotta a ordine forzato anche su main 88401fcc. La prova toglieva la rete alla seconda finestra DOPO averla aperta: se la macchina è lenta la finestra si sincronizza e l'altra si ricarica mentre la prova la legge. Due finestre con modifiche non spedite: 17 giri, 0 perse. Cura di sole prove (rete=False alla nascita). In attesa di G per stili_pezzi.

## 14:29Z
- 14:28Z D: codice dell'app SÌ. N151 0 guasti su 64 a ordine forzato (base 9), chiamate uguali, 0 domande perse. N150 tutte le soglie, compreso il rientro in Wind 36 su 36. Le 60 storie casuali non vedono N151: «1 su 60» era un falso.
- stili_pezzi T1: la riga «Spazio sul dispositivo» passa da «Misuro…» al valore e va a capo. È la prova, non lo stile. A G.
- B: il residuo di 2 ms (N151.c) non entra, così src resta quello giudicato.

## 14:32Z
- 14:31Z G: stili_pezzi, solo test: aspetta che ogni riga abbia il suo comando; 10 giri su 10, controprova rossa. «Misuro…» da solo non bastava: arriva in ritardo anche l'interruttore di «Registrazioni su Drive».
- 14:31Z C: schema «finestra aperta e rete tolta dopo» in 5 punti, tutti allineati. C unisce e spinge.

## 14:38Z
- 14:38Z C: 777ff10b0b2af9e4460f94d6ebfebc6d32d9d3cb sopra 7fbbb687, 6 file di sole prove, src identico. Pre-push 184 prove, fine prevista 15:17Z.
- B: stima nuova, CI 16:05Z, online 16:45Z.

## 14:39Z
- UTENTE: «sì, se i test sono verdi metti online» (777ff10b, sito e app dentro Claude; condizioni chieste: test tutti verdi e sì di D).

## 15:17Z
- 15:16Z C: spinta 777ff10b, pre-push verde 2.307 s, E2E 184 su 184. CI 53316177939 in corso, fine prevista 16:02Z.
- B: cartella della spinta sul commit, pacchetto pronto, uscita in attesa di CI verde e sì di D.

## 15:27Z
- UTENTE: «overnight mode». Esce solo 777ff10b, già autorizzata, a CI verde e sì di D. Poi niente altro online.
- B: D prova generale 3-11 gennaio (N154), A N141 in locale, E N151.c e WebKit, C pronta, F e G ferme.

## 15:33Z
- UTENTE: una simulazione da studente sotto esame e una da studente revisore generale; falle, riflessioni e punti solidi nel diario, falle in lista per priorità. Poi di nuovo overnight.
- B: N155 a F, N156 a C. Scheda e ordine di priorità fissati prima dei risultati.

## 15:38Z
- 15:37Z E: WebKit, iPad in orizzontale, doppio tocco su «Vedi il risultato»: risultato annullato 5 su 5. Già online.
- B: causa verificata nel codice. E scrive la cura in locale, davanti a N151.c. Uscita prima dell'8/01 col sì dell'utente.

## 15:46Z
- 15:46Z C: N156 in corso, un solo studente simulato, banco locale su 777ff10b. Non misurabili lì, da non contare come falle: qualità dei testi AI, riapertura senza rete, voce, stampa, notifiche, app dentro Claude.

## 15:48Z
- A 15:47Z: 0a2f9654 in locale, patch b3f8889c…; rossa prima (35 controlli), verde dopo. «Ricalcola» toglie minuti, «Scegli tu» toglie argomenti.
- B: prima di consigliare prima o dopo l'esame, A misura il caso con «Senza ripassi» e 12 ore messe a mano.

## 15:48Z
- 15:48Z F: banco di N155 in piedi, un solo studente simulato, 10 compiti, iPhone e iPad, AI e Drive finti. N94 col tag locale n94-bussola-d98e61ca (solo nel contenitore di F).
- Da verificare, non ancora una falla: in Home «Esame, 55 attività su 78» e «Rimaste indietro 5» contro 43 non fatte e 7 arretrate nei dati di prova.

## 15:51Z
- 15:51Z F: RITIRATO. In Home «55 attività su 78», «Oggi 0 su 4» e «Rimaste indietro 5» sono conti diversi e con un'etichetta; Studio › Piano dà la stessa cifra. Nessuna falla.
- F: le voci doppie dell'11/01 nel banco vengono dalla semina (piano.json ha già i due appelli), da scartare. Da provare coi tasti dopo l'esame: aggiungere a mano un esame che l'app ha già non dà un avviso di doppione.

## 15:57Z
- A 15:56Z: con 12 ore e «Senza ripassi», «Ricalcola» a 7 ore riparte senza taglio; poi «Scegli tu» dà 0 nuovi su 43 (3 su 3, dati inventati).
- B: N158 davanti a tutto dopo N157, cura in locale. N141 dopo l'esame, rifatta.

## 16:00Z
- 15:59Z CI 53316177939 verde 10 su 10, WebKit compreso. Manca il verdetto di D; la spinta aspetta solo quello.

## 16:00Z
- 16:00Z D: SÌ su 777ff10b (sito 401 file, 0 diversi da 7fbbb687). Non conferma la causa di V3 (c) data da C: 0 rossi su 26. V10 ballerina a macchina carica, cura nota.
- B: CI verde, sì di D e sì dell'utente delle 14:39Z: la spinta parte.

## 16:03Z
- 16:02Z A: uscita con «Scegli tu» → «Senza ripassi» → «Torna alla proposta», 12 su 12 su dati inventati. Nuove voci N158.b e N158.c.

## 16:09Z
- 16:08Z C: cinque falle confermate (1 P2, 4 P3), nessuna P1, una scartata per errore del banco. Sequenza di V3 (c) mandata a D: 6 rossi su 6.

## 16:13Z
- 16:12Z D, N154 parziale: N158 riprodotta su altri dati. Solido finora: 0 risposte, 0 voti persi, 0 differenze fra 3 dispositivi in 9 giorni.

## 16:13Z
- 16:13Z E: perdita anche nei quiz normali su iPad in orizzontale (3 su 3); 4 avvisi su 26 disfano se toccati. Cura scritta, 10 su 10; controprova in corso.

## 16:15Z
- 16:15Z F: studente sotto esame, 10 compiti su 10; una P1 («Ricalcola» dagli arretrati), tre P2, una P3, una P4; tre scartate per colpa del banco.
- B: N164 ad A (voluto o difetto?), causa di N165 a F.

## 16:21Z
- 16:21Z F: ritira due numeri (domani e lunedì erano già vuoti; 23 contro 43 confrontava conti diversi). Resta la contraddizione fra «Ci sta tutto», «Restano 25 min» e anteprima. B: P2, d'accordo.

## 16:24Z
- 16:24Z E: N157 15a86cce, da 10 persi su 10 a 0; WebKit 0 su 8. Quiz e simulazione a tempo in WebKit: 0 risposte perse oltre al doppio tocco. N151.c pronta, aspetta l'11/01.
- B: via alla spinta sul ramo di E dopo le 351 prove; niente online stanotte.

## 16:25Z
- B: riga NOVITÀ di N157 messa nel commit di E; l'utente la vede prima dell'uscita. 351 prove fino a circa 18:00Z, poi pre-push.

## 16:25Z
- 16:25Z F: blocco 2, cinque P2 e cinque P3 rifatte; le altre segnate «non rifatta». Filo comune: parole di chiusura scritte con lavoro ancora aperto. 11 punti solidi con prova.

## 16:27Z
- 16:27Z E: riga messa, la più vecchia in archivio (11 righe), aiuti.js 12.997 B su 13.056, app.js 311.294. 38 prove su 351, 0 rossi nuovi.

## 16:29Z
- 16:26Z main = 777ff10b, pre-push verde 1.524 s; 16:27Z sito, 131 file su 131; 16:28Z app dentro Claude 1798907338-f6db, 389 su 389 uguali al pacchetto.
- B: stanotte nient'altro online. Controllo online a D.

## 16:29Z
- 16:29Z F: «sei in pari» è deciso dopo aver tolto i ripassi non spostabili e su un piano solo. Cura ad A dopo N158.

## 16:33Z
- 16:32Z A: N158 9ef1f59c, «Scegli tu» da 0 a 30 nuovi su 43; piani senza taglio identici 24 su 24. N164: non si perde niente, anteprima con la riserva.
- B: una testa sola domattina, N157 (E) con sopra N158 (A) e, se pronte, N165 e N164 a). Tetto ricalcola.js 9,85 KB accettato.

## 16:34Z
- 16:33Z F: rapporto intero dello studente sotto esame, impronte verificate; tutte le falle già in lista (N164-N184).

## 16:37Z
- 16:36Z D: dopo 2 errori su 4 il piano si alleggerisce da solo per 48 h e toglie attività in 3 giorni su 7. B: confermato nel codice, cura ad A, soglie a D.
- N186 da capire: attività finita che ricompare, 1 seme su 3.

## 16:40Z
- 16:40Z C: due errori «Sicuro» tolgono gli argomenti nuovi di oggi; dopo «Ricalcola» basta un altro errore. Caso passato ad A.

## 16:46Z
- 16:46Z F: N173, N171, N182, N178 con causa e righe; N176 confermata; iPhone e iPad coincidono.
- B: cinque correzioni piccole a F in locale, per la scelta di domattina; N165 passa da A a F.

## 16:47Z
- 16:47Z A: N164 a) 9aff840a entra nella testa; N165 91c9caa4 pronta, fuori da questa testa.
- B: tetto app.js 304,5 KB per N185; testa sul ramo claude/fervent-rubin-eg8l0r dopo E.

## 16:48Z
- 16:47Z F: sezione 8 aggiunta, impronta verificata.

## 16:48Z
- 16:48Z D: prova generale 3-11 gennaio senza dati persi; N186 spiegata, P2; uscita dal riposo valida dal 3 al 7, non l'8.
- D: sito 408/408 e app 389/389 confermati. Soglie di N157, N158, N185 congelate prima del codice.

## 16:50Z
- 16:50Z D: il 9 piano identico dopo il riposo; consiglio invariato, l'8 e il 9 non ricalcolare.

## 16:51Z
- 16:51Z C: 23 falle, 1 P1 già nota (N185), 7 P2; voti da 4 (piano) a 9 (calendario, dati, aspetto). Nuove N187-N191.
- B: rapporto intero chiesto a C; patch di sole prove ad A entro le 18:30Z.

## 16:53Z
- 16:53Z C: due righe di sole prove, passate ad A.

## 16:57Z
- 16:56Z C: schede intere con impronte; N187: basta una lezione arretrata per rompere l'ordine.
- B: P3 e P4 messe in lista sotto N191, dopo l'esame.

## 17:06Z
- 17:06Z F: 1f416777 (mattina dell'esame con nome e ora), 2e96fecb (sicurezza chiesta prima). Ora N178 e N182.

## 17:08Z
- 17:08Z A: 45228f39; nel suo caso il riposo portava il piano da 95 a 10 attività, ora 95. Aspetta E per la testa unica.
- B: scostamento accettato per dopoQuiz (N192); D rilegge le quattro prove cambiate.

## 17:13Z
- 17:12Z D: il 7/01 un piano pieno passa da 28 attività a 0. «Annulla» del quiz rimette tutto, «Ricalcola» no.
- B: all'utente, niente quiz fino all'uscita di N185.

## 17:48Z
- UTENTE: quiz in un pacchetto unico dopo la lezione; barra L1-L4 in quarti; lezione col design nuovo; layout nuovo definitivo. «adesso overnight».
- B: N196 a G per prima, N193 e N195 uno schizzo solo (G), N194 regola e misura (C). Vanno subito dopo le tre P1.

## 17:48Z
- 17:47Z F: 5d93ef37 e c0e19f2d; con N173, N171 e N165 fanno la seconda uscita, dopo quella urgente.

## 17:51Z
- 17:51Z G: memoria dell'app dentro Claude che può svuotarsi alla chiusura, e rete di sicurezza che spegne dopo due chiusure in fretta. Cura approvata da B.
- B: N197 a D, che cos'altro si perderebbe per la stessa causa.

## 17:53Z
- 17:53Z C: regola unica per FATTO e SO, 22 casi su 22; cinque difetti dei conti di «Ricalcola» (N198, P3).
- B: barra nello schizzo unico di G; tre domande per l'utente domattina.

## 17:58Z
- 17:58Z B: main = 777ff10b, online su sito e app dentro Claude. D (N154) e A (N141) hanno finito.
- E: controllo completo di N157 in corso (257 prove), ramo ancora 2a4d14a9. Avvisi: 344 verdi su 351; 5 rosse toccavano l'avviso invece del pulsante e sono state spostate sul pulsante, 1 era un'impostazione delle foto, wind_spazio cade a volte anche senza la correzione (2 su 24 contro 1 su 24).
- A aspetta l'hash di E. Nessuna uscita stanotte.

## 18:02Z
- 18:01Z G: schizzo N193 + N195 pronto, B l'ha guardato e chiede quattro ritocchi. N196 scritta, prove in corso.
- B: corretto quanto detto all'utente: 0 token solo per i concetti già aperti.

## 18:07Z
- 18:07Z F: rapporto con riprove, cause e le quattro correzioni scritte (sha256 ef7b84a9…), archiviato in progetti/.

## 18:14Z
- 18:15Z G: schizzo con barra L1-L4 e ritocchi; N196 regge versioni miste e blocchi. B accetta, esce dopo la versione urgente.

## 18:20Z
- 18:19Z F: ramo ricostruito, una sola riga NOVITÀ, due esami nello stesso giorno provati (13 controlli su 13). aiuti.js senza più spazio: 45 byte.

## 18:21Z
- 18:21Z F, testo di B, apostrofi curvi nel sorgente, id ['layout','certezza','finequiz','giornata']: 'Home: il giorno dell’esame mostra nome e ora. Quiz: la sicurezza si dice prima di rispondere e «Rifai» conta errori e saltate. «Prepara la giornata» mostra anche i giorni da fare.' (179 caratteri, aiuti.js 43 byte liberi). genera_giornata: la copre la CI.

## 18:26Z
- 18:25Z E: 255 verdi su 256, la rossa era un errore nella guida, corretto. La patch passa ad A; un solo pre-push per la testa urgente.

## 18:30Z
- 18:30Z E: 9ccb21c7 in un pacco git verificato (15 file), ad A. B: una sola riga NOVITÀ per le tre correzioni urgenti.
- CONSTRAINTS.md cambia: la copia su Drive si aggiorna di giorno, dopo l'uscita.

## 18:32Z
- 18:32Z A: N157 + N158 + N164 a) + N185 + prove di C unite; app.js 311.384 B, aiuti.js 13.136 B. Prove vicine, poi pre-push completo (circa 65-75 minuti), spinta attesa verso le 20:10Z.

## 18:38Z
- 18:37Z D: a gesto singolo salvo da 5 s in poi; flashcard ogni 2 s e chiusura di colpo, persi 20 su 20; foto e registrazioni mai copiate; Nuvola assente senza avviso. Che su iPad succeda davvero non è provato.
- B: N197.a a E, N197.b a C, soglie a D prima del codice.

## 18:43Z
- 18:43Z E: due cause nel salvataggio verso Claude, cura approvata da B; aggiunta N197.d, appunti scritti senza pause.

## 18:44Z
- 18:44Z D: W1-W13; appunto perso in secondo piano 3 su 3, salvo 3 su 3 se si salva un attimo prima. A E e C.

## 18:45Z
- 18:44Z D: al massimo 450 scritture in 10 minuti; dopo un rifiuto si riprende da sola. D libera per la versione urgente.

## 18:46Z
- 18:46Z A: 65 prove vicine su 67; le 2 rosse erano una macchina carica (da sola verde) e un difetto della prova altro_account, già su main e corretto. 24 piani senza taglio identici su 24.
- PER D, pretese cambiate. A: tagli_misti, u187_deload 8, piano_carte_lontane, piano_blindato N10, altro_account e svuota_account (solo attese), ricalcola_anteprima. E, annullano dal pulsante: assistente, domande, f3, piano_vita, quiz_voto, ripianifica, sessione_ripresa_quiz, v065_ecosistema. Nuova: annulla_doppio.
- Tetti: app.js 304,25, aiuti.js 12,9, ricalcola.js 9,85 KB.

## 18:56Z
- 18:55Z C: avvisi per foto, registrazioni, PDF e salvataggio assente; 25 controlli rossi prima, verdi dopo. C unirà anche la cura di E.

## 18:56Z
- 18:56Z D: il tetto ai giri era più stretto del comportamento di oggi; corretto, B accetta.

## 18:57Z
- UTENTE: «se serve fare una pubblicazione avvertimi che la pubblichiamo». B avvisa quando 30ff2795 ha test verdi e sì di D.

## 18:59Z
- 19:00Z E: da 20 voti persi a 3 al massimo; appunti scritti senza pause, difetto confermato e curato (da 30 s e oltre a 9,6 s).

## 19:08Z
- 19:08Z D: con quiz veri il piano si svuota in 42 casi su 42; doppio tocco a fine quiz annulla 39 volte su 40 con l'iPad in orizzontale.

## 19:09Z
- 19:09Z D: la frase guarda solo le voci rimaste. Non blocca la versione urgente; cura a F, seconda uscita.

## 19:22Z
- 19:22Z G: trovato e curato un ridisegno durante la voce col layout nuovo (N200). Le prove si convertono a gruppi nei due layout.

## 19:25Z
- 19:25Z F: si festeggia solo se le voci mancanti sono state spuntate davvero; se ci sono argomenti fuori la frase lo dice. Cinque correzioni per la seconda uscita, più N165 e N200.

## 19:27Z
- 19:26Z E: N197.a e N197.d finite, 116 prove vicine su 116; spedite a C.
- B: seconda uscita = N197, serie di F, N165, N200; N196 da solo dopo.

## 19:42Z
- 19:42Z G: niente più ridisegni dietro la lezione mentre la voce parla, nei due layout; «Scrivi» di Wind nella lezione apriva la pagina sbagliata (N201).

## 19:43Z
- 19:43Z C: cura di E e avvisi uniti, compreso il salvataggio che si interrompe a metà. C unirà la seconda uscita sul main nuovo.

## 19:53Z
- 19:52Z A: testa unica 30ff2795, pre-push verde in 65 minuti. CI 53349423034 in corso, D al lavoro.
- B: pacchetto e script di uscita pronti; partono solo dopo CI verde, sì di D e sì dell'utente.

## 19:53Z
- B: handoff aggiornato alle 19:53Z.

## 19:59Z
- 19:59Z C: testa nuova dd8958df7 dopo il rilievo di D. B accetta l'eccezione ai 2 minuti.

## 20:02Z
- 20:02Z G: solo 3 prove su 284 segnalavano difetti veri del layout nuovo, già curati (N200, N201).
- B: app.js a 304,75 KB per N196.

## 20:11Z
- 20:11Z D: piano mai svuotato in 42 casi su 42, ripassi mai aggiunti in 18 su 18. K3 non rispettata alla lettera l'8-9/01 (N202). Sì o no previsto alle 21:00Z.

## 20:13Z
- 20:13Z G: terzo difetto vero del layout nuovo, i quiz dai piani importati nascevano slegati. Serie N200+N201+N203 per la seconda uscita.

## 20:22Z
- 20:22Z G: quarto difetto vero del layout nuovo, curato in locale; seconda uscita.

## 20:28Z
- 20:28Z D: quiz mai annullati su 200 doppi tocchi; l'8-9/01 attività tolte 58 contro 126 di oggi, ma non sempre nominate (N202, ad A).
- B: non blocca; le tre mancanze vanno dette all'utente nella richiesta di approvazione.

## 20:29Z
- 20:29Z B: testa urgente su GitHub, CI sui sei gruppi lunghi, D alle ultime prove, pacchetto pronto. N196, schizzo e N197 finiti in locale. Ricontrollo alle 21:45Z.

## 20:33Z
- 20:32Z CI su 30ff2795: 147 ok e 1 rossa nel gruppo 5/6 (piano_foglio). B ferma l'uscita, A e D al lavoro.

## 20:35Z
- 20:35Z D: tenere il taglio è la regola voluta; prove di A rilette, nessuna allentata. Il sì alla pubblicazione sulla testa nuova con CI verde.

## 20:36Z
- 20:36Z A: prova aggiornata (0772fb58). CORREZIONE: «pre-push completo 244 su 244» era impreciso, erano 244 scelte su 829.
- B: via alla spinta solo con i gruppi 1 e 4 finiti e le 51 vicine verdi.

## 20:37Z
- 20:37Z G: le sei scorciatoie tornano anche nella Home a mappa. La voce di B sul testo di «Ricalcola» passa a N206.

## 20:37Z
- 20:37Z CI: tutto verde tranne piano_foglio, la cui correzione è pronta (0772fb58). B dà il via alla spinta di A e lancia la CI all'arrivo.

## 20:40Z
- 20:40Z A: gancio con 124 prove, sul ramo verso le 21:05Z; poi CI, fine verso le 21:50Z.

## 20:45Z
- 20:45Z A: N202 quasi chiusa; le flashcard già fatte restano sempre.

## 20:49Z
- 20:49Z G: cinque correzioni del layout nuovo in una patch; 33 prove dei quiz verdi nei due layout. Ora «Ricalcola» e piano.

## 21:14Z
- 21:14Z G: sesto difetto del layout nuovo, curato; prove di «Ricalcola» e piano verdi nei due layout.
