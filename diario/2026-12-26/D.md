
## 00:04Z
- pdf_sostituito: difetto del test. I due dispositivi finti hanno ognuno il suo Drive; su una macchina lenta il file appena caricato sparisce nello scambio. Con 9 s di attesa rosso 4 su 4 (926056cd e 43e0b30d); coi Drive uniti verde 4 su 4. Non nasce dai commit di A.
- 97b97570 SÌ; 926056cd SÌ quando entra anche la correzione del test.
- D non trovava i commit di E: sono su GitHub dalle 23:59Z, testa 34b5f5e2.

## 00:12Z
- E 34b5f5e2 SÌ per il 28 (f29ce320, 5525f37a con 34b5f5e2, 1e8bfbbf): 60 vicini su 60, i 4 test nuovi rossi sulla base.
- risposta in lezione, banco di D: 0 caratteri salvati prima; ora resta anche ricaricando dopo l'ultimo tasto, 3 su 3; tasto più lento 72 ms (prima 40) col processore rallentato 4 volte.
- foto e pezzo di PDF mancante: verificati coi test di E, senza banco proprio.
- basso, dopo l'esame: avviso ripetuto a ogni tasto se la lezione è stata eliminata altrove.
- non provati: due finestre sulla stessa risposta, app vera in Claude, iPad.

## 01:12Z
- esito 27 = dc1f3dec: SÌ. Prove di C: 10 file, 0 falliti; tempi veri 45-120 s, niente cancellato; 30 giri di G5 e G9, 0 perse e 0 doppioni; foto 0 perse e 0 doppioni su 251.
- soglia sui guasti non raggiunta per le prove: 13 su 14. Il nono sfugge a G13 ma l'app lo supera nel banco di D; C aggiunge il caso.
- difetto basso: foto buttata se un'altra finestra ritenta la cancellazione fra scrittura e coda, 3 su 300; a C per il 28. «Archivio ridotto» e segno da finire: dopo l'11/01.
- non provati: G15 a 30 giri, G4 coi tempi veri, iPhone, Safari, Drive veri.
- B, 01:12Z: 27 nell'app dentro Claude, push su main partito.
- ora: 452fb709 e 2873bd7f di E.

## 01:26Z
- esito 2873bd7f (452fb709 e testi delle foto): SÌ per il 28; il sì a f29ce320 vale solo insieme a 452fb709. Prova a due dispositivi: testo e giudizio restano della stessa persona; 61 vicini su 61.
- limite accettato: una bozza lasciata aperta dopo che l'altro dispositivo ha già il giudizio non si salva.
- foto dentro Claude: non provate nell'app vera.
- attesa: 27 su main, poi la testa del 28.

## 01:40Z
- esito sui file scaricati dal sito: nessuna regressione. Aggiornamento dal 26 3 su 3 alla seconda apertura; foto 0 perse e 0 doppioni su 130; date dal 26/12 al 12/01 16 su 16; Mese e Agenda 0 voci coperte su 352.
- non provati: app dentro Claude, iPad, Safari, Drive veri.
- inizio 28: banco suo su 06-gcal.ts, 60 sequenze a caso, limiti 0 orfani, 0 mancanti, 0 doppi.

## 01:42Z
- prova su 06-gcal.ts, Google finto, 60 sequenze e 128 interruzioni: online 14 orfani in 12 sequenze, 0 mancanti e 0 doppi; con 926056cd di A tutto 0. Da rifare sull'unione del 28, che ha anche i tempi massimi di C.
- non coperti: blocchi del piano su Google, due finestre, Google vero.
- B ad A: gli orfani già rimasti si tolgono da soli? Solo lettura.
- attesa: testa del 28.

## 01:51Z
- esito fd231f1d, 888f78f8, d31c4bbc: SÌ per il 28. ponte_scrittura 20 su 20, file_appunto_chiuso 283 su 283, 34 vicini su 34.
- banco suo, 300 appunti da 6 MB: modifica locale durante la scrittura resta, due letture insieme 0 doppi, memoria piena e poi liberata salva da sola entro 7 s, serie rotta non segnata e detta.
- non provati: Safari, ponte vero fra Claude e Drive. ef7b56e4 solo letto.
- attesa: testa del 28.

## 01:53Z
- limiti su 156bf1a4: 1) Google Calendar, 60 sequenze: 0 orfani, mancanti, doppi, vecchi; il registro resta dopo un tempo scaduto. 2) Foto: 0 perse e 0 doppi su 250 o più, 0 ferme su 39, 0 sparite su 300 con due finestre. 3) Ricalcola, 28 casi: 0 ore oltre fascia, fuori fascia, sovrapposte, dopo l'esame; 0 voci spuntate sparite. 4) Tocco perso 0 su 50 fino a 250 ms. 5) Lezione su due dispositivi e ponte: 0 perse, 0 doppi. 6) Test completi verdi e 14 guasti; G13 senza il caso nuovo = debito delle prove.
- un punto da 1 a 5 mancato = NO.

## 03:22Z
- esito: NO a questo hash per i due rossi. Errore suo dichiarato: sì a d31c4bbc senza provare un'eliminazione ancora in scrittura.
- soglie 1-5 raggiunte: Google Calendar 0 su 60 sequenze; foto 0 perse e 0 doppie su 345, 0 sparite su 300 con 2.280 cancellazioni ritentate; Ricalcola 28 casi a zero, 168 voci spuntate tutte al loro posto; tocco 0 persi su 50 fino a 250 ms (a 340 e 500 ms 50 su 50, limite noto); lezione e ponte 0 perse.
- guasti 13 su 14; il 14 da rifare con copia_pdf_drive.
- pdf_sostituito: 169 s sull'app del 27, 164 s sul 28: dura il test, non l'app.
- stesso schema altrove: solo la 409; caso lieve in 07-manoeditor.ts:616, in lista R25.
- B a E: due casi di prova distinti, eliminato in scrittura e vivo a memoria piena.

## 04:07Z
- esito: SÌ condizionato. Avviso: eliminato 30 su 30, con disco lento 30 su 30 (era 0), vivo a memoria piena mai; vivo e normale misurato su una copia con gli stessi sorgenti.
- giro corto: Calendar 30 sequenze a zero; foto 0 perse su 73; Ricalcola 8 casi, 0 spunte perse su 79; tocco 0 persi su 80; lezione e ponte 0 perse. Non rifatti: due finestre, recupero e ritardi di Safari, file non cambiati.
- inventario verde, ponte_scrittura 24 su 24, file_appunto_chiuso 313 su 313.
- da pulire: quiz_blindato tre volte in durate-ci.txt.

## 05:08Z
- esito: 386 file del sito uguali; aggiornamento dal 27 3 su 3 alla seconda apertura; foto 0 perse su 239; date 16 su 16; calendario 0 voci coperte su 352. Non provati: app dentro Claude, iPad, Safari, Drive veri.
- limiti per la prossima testa, fissati prima di vederla: difetto confermato online, 52 voci perse su 203 in 16 sequenze su 30 col disco a 300-900 ms; soglie 0 perse alla ricarica e in secondo piano, 0 doppioni, 0 dati vecchi sopra i nuovi, percorsi veri, niente che ricompare. Uccisa senza preavviso: riportata a parte.
- B: soglie approvate, aggiunto il recupero dopo una modifica più recente da un altro dispositivo.

## 05:12Z
- limiti per b8729b74, fissati prima del codice, 20 giri per caso: apertura fallita una o tre volte = registrazione, «Scarica» ed elenco copie completi 20 su 20; connessione chiusa a metà = 0 blocchi persi in silenzio; archivio vuoto = ancora «nessuna copia»; archivio che non si riapre mai = lo dice entro 30 s, 0 file da 0 byte, 0 ripristini vuoti; «Esci e cancella» si ferma ancora; foto e PDF 0 persi. Un punto mancato = NO.
- banco della copia d'emergenza con modifica più recente da un altro dispositivo: pronto; sul 28 online gli appunti non toccati altrove si perdono 16 su 16.

## 05:31Z
- esito d153ced8: SÌ condizionato. 60 sequenze per caso, 402 voci: 0 perse alla ricarica, in secondo piano, al ritorno; 0 doppioni, 0 dati vecchi sopra i nuovi; percorsi veri (quiz, elimina, annulla, Ricalcola) 0 persi, online si perdono tutti col disco a 1,5 s. 18 file di prova su 18.
- correzione di D a una sua misura: il caso «uccisa senza preavviso» di prima non era vero; rifatto bloccando ogni segnale: 207 perse su 402, identico online, non curabile con questa correzione.
- non provati: Safari e iPhone veri, app dentro Claude, blocchi oltre i 5 MB.

## 05:49Z
- limiti fissati prima del codice, 20 giri per caso: avvio senza rete = sincronizza da sola 20 su 20 entro 90 s; rete buona = una richiesta sola; 10 minuti senza rete = al massimo 12 tentativi, mai due nello stesso secondo; script che non arriva mai = app usabile e stato vero; permessi mai più di oggi e 0 finestre da sole; accesso, cambio account e scollega come oggi, e chi è uscito durante l'attesa non viene ricollegato. App dentro Claude e banca: 0 dati persi. Un punto mancato = NO.
- A: riga NOVITÀ mandata a C per l'unione. Precisazione: dopo un avvio senza rete, in quella sessione «Accedi» può servire ogni volta che scade l'ora; riaprendo torna normale. Vicini 18, non 19.

## 05:59Z
- raggiunte: rete tornata 20 su 20 (online 0 su 4), rete buona una richiesta sola 20 su 20, 0 tentativi in 10 minuti senza rete, 0 finestre, 0 ricollegati su 5.
- NON raggiunta, B4: richiesta appesa, stato fermo su «Sincronizzo…» 12 minuti e mezzo, anche a rete tornata. Identico online: non è una regressione. Soglia non spostata.
- decisione di B: tempo massimo di 20 s in script(), a condizione che uno script che arriva dopo 40 s finisca comunque sincronizzato. A corregge, C unisce sopra d750b03f, D riprova.
- accettato: con lo script rifiutato e il browser in rete, un tentativo per modifica, 0 da fermo.

## 06:12Z
- esito d153ced8 dal sito: regressioni NO. 386 file su 386, aggiornamento 3 su 3, percorsi veri 0 persi su 133 (sul 28 tutti persi), copie d'emergenza 0 su 6. Non provato l'aggiornamento con una scrittura in sospeso.
- archivio (su afccafb4): registrazione 80 su 80, lettura 20 su 20, copie 60 su 60, 0 file vuoti.
- A4 NON raggiunta: archivio che non risponde mai = tutto appeso oltre 30 s. Identico online. Decisione di B: limite accettato, fuori dall'uscita, R33 dopo l'11/01, perché un tempo massimo sul salvataggio dei blocchi può creare perdite.

## 06:20Z
- esito su d750b03f: SÌ ad archivio (A4 non raggiunta, limite accettato da B), app dentro Claude, banca. 27 vicini su 27, Motore 14, Nuvola 41, Ponte 48. App dentro Claude e banca: banco di A con controllo contrario, non uno di D. NO a B4 finché non arriva la cura.
- A: uscita durante l'attesa e arrivo tardivo = 0 accessi in quattro casi. La prova era instabile (3 giri su 6), errore di A nella preparazione: arriva un commit di soli test.
- decisioni di B: due casi rari in lista, R34, dopo l'11/01.

## 06:50Z
- esito 74fd32b4: SÌ condizionato. Script lento 40 s 20 su 20; appeso, lo stato esce da «Sincronizzo…»; dopo l'uscita 0 ricollegati su 40, 0 chiamate a Drive; CSP accesa 5 su 5; vicini 10 file su 10, 407 controlli.
- NON raggiunta: arrivo tardivo dopo un secondo già riuscito = una sincronizzazione in più, 6 su 6. Danno: nessuno, 5 su 5 modifiche arrivate, 0 doppioni. Decisione di B: limite accettato, R34 c.
- non provati: due account con script appeso, uscita e nuovo accesso durante l'attesa, Safari e iPhone, Google vero.

## 07:18Z
- limiti: d153ced8 e 74fd32b4 alternate, 8 prove insieme su 4 processori. altro_account 24 giri per versione, fino a 480 ingressi ciascuna; cambio_account 20 giri; «Accedi» toccato una volta con lo script a 0, 1, 3, 10 s, 20 giri per casella.
- criterio: Fisher a due code sui giri rossi; p sotto 0,05 = peggio; altrimenti «non si distingue», con la differenza che si sarebbe potuta vedere; «uguale» solo se il meccanismo è lo stesso.

## 07:33Z
- carico: 0 rossi su 24 giri per versione (limite superiore al 95% circa 12% dei giri).
- meccanismo riprodotto: script di Google in ritardo di 300 ms = stessa riga e stesso errore, 3 su 3 su d153ced8 e 3 su 3 su 74fd32b4; a ritardo 0, 0 su 3 e 0 su 3. La prova non aspetta che lo script sia arrivato.
- NON dimostra che in CI sia andata così: il registro non dice lo stato della pagina. Mancano cambio_account e il tocco unico.

## 08:08Z
- altro_account 0 su 24 contro 0 su 24; cambio_account 1 su 20 sulla versione online contro 0 su 20 (Fisher p = 1).
- edebf8c0 verificata: script a 300 ms vecchia rossa 3 su 3, nuova verde 3 su 3; «Accedi» rotto = nuova rossa; 7 file su 7, 337 controlli.
- in lista R37: interruzione rara di cambio_account. Il tocco unico è ancora in corso. C ha già fatto cherry-pick, non fusione.

## 08:20Z
- esito: 74fd32b4 non si distingue da d153ced8, meccanismo uguale. «Accedi» toccato prima dello script: 0 su 80 al primo tocco e 80 su 80 al secondo, su ciascuna versione.
- scostamenti dichiarati: attesa di 8 s dopo lo script invece di 30 dal tocco; pulsante di prova e non quello dell'app. Una differenza sotto il 12% dei giri non si può escludere.
- condizioni del sì: test completi verdi, pacchetto identico; altro_account rosso con client presente = il sì decade. Chiesta conferma che valga anche con ab2e46fd (solo strumenti).

## 08:31Z
- esito: 12 file cambiati rispetto a 74fd32b4, tutti in test/ e scripts/; sito 387 file e app dentro Claude 375, 0 diversi oltre al codice di compilazione; 8 prove dell'accesso su 8, 371 controlli; prepush_scelta 11 su 11, 7 rossi col vecchio.
- da sapere: dal 19 al 26/12 «pre-push verde» copriva meno di quanto sembrava; contano i test completi, che hanno girato su ogni uscita.
- condizioni invariate: test completi verdi, pacchetto identico, STATO.

## 09:28Z
- esito su 39a488e4 online: file, aggiornamento, registrazioni, apertura senza rete, accesso: tutto a posto. Non ripetuti: foto, date, calendario, percorsi veri; app dentro Claude non aperta; iPhone e Safari no.
- B → D: soglie per R38 (correzione di F), poi per la Home nuova di G.

## 09:29Z
- soglie, 09:29Z, senza aver letto il codice. R38: 17 giorni per 1, 2 e 3 piani per 7 stati; 0 frasi false, 0 «Anticipa» con la lezione precedente da fare, mai solo «Studio libero» con voci da fare, motore identico, banco rosso sull'app online. Home: spento = 12 schermate uguali pixel per pixel, stesse richieste e stessi dati; acceso = stessi record; 20 accensioni senza perdite; 5 guasti con ripiego; 360 px e testo al 200%.
- precisazioni di B alle 09:30Z, prima dei risultati: contano voci di oggi e arretrate, non le future; stesso argomento, non stessa materia; riposo e piano finito come oggi se la frase è vera; «Apri il piano» apre il Piano.

## 09:30Z
- prova sull'app online: 306 caselle, 266 possibili. Frase falsa 133 su 164, solo «Studio libero» 123 su 164, «Anticipa» fuori posto 24 su 75; tutto fatto 51 su 51 giuste; aprire le schermate non scrive niente, 266 su 266.
- non misurati: i due pulsanti nuovi, i piani a schede del sito. D aspetta l'hash di F.

## 11:29Z
- esito: R38, 491e0406 = SÌ, con test completi verdi e pacchetto identico. A1 0 su 164 (online 133), A2 0 su 133, A3 51 su 51, A4 0 su 150 nei piani vivi, A5 109 su 109 e 133 su 133, A6 solo la foto della preparazione, A7 17 su 17 (online 11 rossi); vicini 16 su 16.
- non provato: piani a schede del sito, voci spostate a mano, iPhone, il tocco su «Inizia Simulazione».

## 11:30Z
- inizio: soglie fissate prima di vedere bozza e codice; B1-B6 invariate; un punto non raggiunto = NO.
- B7: 266 caselle, Home e Oggi nominano la stessa attività 266 su 266; in almeno 30, dai tasti, «Inizia» fa partire quella.
- B8: tinta gialla a 14, 7, 1 e 0 giorni, chiaro e scuro: acceso 0 su 8, spento 8 su 8.
- B9: da «Layout di prima» al nuovo 20 su 20 in ogni caso (senza chiave, con chiave, dentro Claude, riapertura, senza rete, pezzo che non arriva).
- B10: ogni riga della tabella vecchio → nuovo raggiunta dai tasti; una funzione che manca dalla tabella conta come non raggiunta.

## 11:35Z
- prova: banco B1 pronto prima di vedere il codice di G; soglia precisata: nessun pixel diverso di più di 2 livelli su 255 (la stessa versione varia di 1 livello su 3 pixel, misurato).
- attesa: pubblicazione di 491e0406, poi testa di G.

## 12:09Z
- inizio: B11 fissata prima di vedere il codice: 266 caselle × 3 orari (798), atteso calcolato con codice di D; prima di oggi per ora, poi arretrata più vecchia, poi motore: 100% in ogni punto; mai un piano con esame passato; dopo una spunta passa alla successiva, «Annulla» la riporta.
- B decide i due casi scoperti: L1 rimasta indietro prima della sua L2 (come R38); riga «N ripassi in scadenza» sempre visibile accanto ad «Adesso».

## 12:13Z
- esito: 491e0406 ONLINE senza regressioni nei punti provati: 386 file su 386; aggiornamento 3 su 3 alla seconda apertura; A1 0 su 164, A2 0 su 133, A3 51 su 51.
- Non ripetuti: foto, registrazioni, account; app dentro Claude non aperta; 5 record nuovi su 266 caselle da verificare.
- attesa: testa di G.

## 12:38Z
- esito: 78095470 SÌ condizionato alla CI verde; src e public identici a main; nessun controllo tolto o indebolito; ripristina_copia provato con tre guasti messi apposta (lento, copia mancante, copia doppia).
- prova mancante: suite intera; frequenza del rosso raro di cambio_account.
- attesa: testa di G; il suo atteso resta indipendente da test/comune_rami.py.

## 13:05Z
- prova: atteso di B11 scritto prima di vedere il codice. Ordine per ora, poi per piano; finito oggi, l'arretrata più vecchia fra tutti i piani; fuori simulazioni passate, FLASHCARD e piani a esame passato; livello più basso dello stesso argomento prima.
- B: livello più basso spostato dopo oggi = non si nomina nel layout nuovo; contato a parte per 60ca45a8, condizione per la testa dopo.
- attesa: 60ca45a8, 14:55Z.

## 13:20Z
- 13:20Z D: finestra 01/12/2026-30/04/2027, 60 eventi, 3 piani, promemoria. Un punto non raggiunto = NO.
- B12 stessi impegni di oggi per giorno (0 mancanti, in più, doppi). B13 studio una volta sola. B14 anelli = Studio, 100%. B15 puntini = minimo tra 3 e gli impegni, etichetta col numero vero. B16 ogni riga della tabella 20 raggiunta dai tasti. B17 record finali uguali su 10 giri per azione, 0 scritture guardando. B18 spento identico, Agenda compresa. B19 360 px e testo al 200%. B20 Mese con 1.500 eventi: mediana al massimo +10%.
- B, precisazioni prima del codice: la perdita dell'elenco unico su più mesi è decisa dall'utente e non è un NO; puntini = eventi e promemoria, non studio; niente «+N»; esame = quadrato pieno più puntini degli altri impegni; «Vedi a ore» apre davvero la griglia.

## 13:20Z
- 13:20Z D: valgono i testi nuovi. B12 eventi in Mese e Settimana, promemoria anche in Da fare, senza data compresi. B15 puntini = minimo tra 3 ed eventi + promemoria, studio escluso; esame = quadrato pieno con i puntini degli altri impegni; etichetta col numero vero. B16 «Vedi a ore» funzionante da giorno e settimana; 20 eventi lontani raggiunti 20 su 20 da mese, «vai a una data» e Cerca; unica perdita ammessa l'elenco unico di più mesi.
- Effetto noto, non un NO: nel mese un giorno con 3 impegni e uno con 9 sembrano uguali.
- D aspetta 60ca45a8.

## 13:27Z
- 13:27Z D: B12 e B14 riscritte con la regola unica del conto. B12 studio 151 giorni su 151: conto = attività della regola di Oggi; contenuto = tutte le voci di vociDelGiorno, le non contate in «Altro del piano»; piani a esame passato presenti, «non fatte». B14 anello = blocco = intestazione della mappa, 100%.
- 60ca45a8: ciò che manca in Studio si segnala per la testa dopo, non è un NO. L'atteso D lo ricalcola dai record con codice suo.
- D aspetta 60ca45a8.

## 14:16Z
- 14:15Z D: via il trascinamento delle sessioni del piano (non esiste oggi); al suo posto «Sposta» da sessione, giorno aperto e griglia, 100%, stesso record.
- D aggiunge: promemoria scaduti anche nella Home nuova, come oggi in cima a Oggi (08-viste.ts:235). Fissata dopo che il codice di G esisteva, prima che D lo vedesse. Passata a G.
- D misura da sé ciò che G dichiara sotto soglia: eventi (69 occorrenze, 4 promemoria), piani 2 su 3, pixel a interruttore spento.
- B: un verdetto solo, B1–B20, sulla testa unica.

## 14:21Z
- 14:21Z D: riferimento su main, 60 eventi, 14 promemoria, 3 piani, 151 giorni: 471 eventi-giorno, 220 voci di studio, 10 promemoria con data. Calcolo indipendente uguale in 150 giorni su 151; il 28/03 l'app mostra 03:30 al posto delle 02:30 inesistenti, giusto.
- B18: 16 schermate, stessa versione contro sé stessa 0 differenze per 3 giri; guasti messi apposta visti tutti.
- D nota: con 14 giorni all'esame e calendario pieno il pianificatore non crea il piano. B apre R43 e chiede la prova di Ricalcola a pochi giorni.

## 14:21Z
- 14:21Z D: 14, 12, 9, 7, 5, 3 giorni; normale, Personalizzata 8 e 12 ore; calendario vuoto e pieno; 3 piani; main 491e0406.
- R1 voci fatte tutte ancora fatte. R2 minuti per argomento e livello conservati, o ciò che manca è scritto. R3 senza posto il piano di prima resta identico e il messaggio lo dice. R4 niente nel passato, dopo l'esame, fuori finestra o sovrapposto. R5 mai piano vuoto con lavoro da fare. R6 «Annulla» riporta il piano. R7 creazione fallita: motivo e ore libere vere.
- La causa del caso iniziale non è provata: D aveva cambiato due cose insieme.

## 14:25Z
- 14:24Z D: su main, 54 casi. A 7, 5 e 3 giorni dall'esame «Ricalcola» toglie tutte le lezioni nuove, 27 su 27, anche con ore libere; a 14, 12 e 9 mai, 18 su 18. Esempio con esame 11/01: il 03/01 94 → 94, il 04/01 94 → 69.
- Mai: attività fatte perse, sovrapposizioni, oltre le ore, sopra impegni, nel passato. «Annulla» 54 su 54.
- B: causa verificata nel codice; main riaperto; correzione a C, soglie a D. Messa online solo col sì dell'utente.

## 14:27Z
- 14:26Z D: su main. Un piano, 4 argomenti, 2 parti da 32 minuti, parte 1 fatta: secondo ricalcolo senza studiare, fatti 0 → 2, la parte 2 non torna. Con 3 piani e calendario pieno 12 casi su 12 a 7, 5, 4 e 3 giorni.
- Caso dell'utente oggi (14 giorni, 3 piani, calendario pieno, 8 e 12 ore): R1-R6 rispettate, 0 fuori.
- Rimedio a mano del primo difetto (data al 12/01 e ritorno all'11/01) riuscito 3 su 3 a 7 giorni, ma sotto i 7 può far scattare questo: non consigliato.
- B: causa verificata; C corregge i due insieme, compresi i piani già colpiti.

## 14:28Z
- 14:28Z D: il blocco comincia a tanti giorni dall'esame quanti sono i finali salvati (7 → 04/01, 6 → 05/01, 5 → 06/01, 4 → 07/01, 3 → 08/01); il giorno prima 1-5 argomenti fuori in 8 casi su 10. Entro il 02/01: 0 fuori.
- Ritirato il giro della data d'esame: cancella simulazione e revisione 10 volte su 10.
- Terzo difetto: normale, finale 5, 06/01, simulazione dell'8 e revisione del 9 perse.
- Lezione data per finita a metà: il tocco su «Da fare» la rimette. Scatta anche a 9 e 10 giorni con posto scarso.
- Creazione: nessun difetto, il viaggio di 5 giorni toglie davvero le ore.
- Soglie per C: C1 0 fuori se le ore bastano; C2 prove ferme al loro posto; C3 identico a main dove ci sta tutto; C4 anteprima senza contraddizioni; C5 tre ricalcoli uguali; C6 quiz tolti detti; C7 R1-R6 invariate.

## 14:30Z
- 14:30Z D: con posto scarso e quattro ricalcoli, lezioni a metà date per finite: 20 giorni normale 1; 14 normale 3, 12 ore 5; 12 normale 5; 9 con 8 ore 9; 7 normale 4.
- Riconoscimento contando le righe: 27 su 27, 0 falsi su 20; leggendo i numeri 6 falsi su 15. Non provati: lezioni svolte nei materiali, tre o più parti, livelli 2-4.
- Soglie S1-S5: conto identico dopo 1, 2 e 5 ricalcoli; 0 a metà date per finite; 0 finite rimesse da fare; piani già colpiti riconosciuti; niente scritto prima di «Conferma».

## 14:37Z
- 14:37Z D, dal codice, NON provato: la quota dal titolo sbaglia se cambia il numero di parti (0,83 contro 0,67 vero) o se una parte iniziata col timer viene ricalcolata e poi finita (minuti contati due volte).
- B → C: quota vera sulla voce, titolo solo per i piani vecchi; due prove rosse prima e verdi dopo. D le aggiunge a S2 e S3, soglie invariate.

## 15:30Z
- 15:29Z D: su 491e0406 la simulazione dell'8 sparisce e la voce del 9 perde il titolo «Revisione degli errori» 5 volte su 5. Condizioni: tre piani insieme, finale 5 solo sul primo, impegni creati dopo i piani. Ricetta mandata a C come prova completa.

## 16:45Z
- 16:44Z D, parziale: interruttore spento uguale a main (0 schermate diverse su 12 e su 16, stesse richieste, 0 record diversi).
- Da spiegare: app.js +424 byte non compressi contro i circa 131 scritti nella soglia; chiesto a G, soglia ferma.
- B2-B17, B19, B20 da provare; ab72002d ha la precedenza.

## 17:04Z
- 17:03Z D: SÌ a C1, C3-C7, S1-S5; C2 NO (191 prove perse online → 18, 0 perse qui e tenute online). P4 e p156 non allentati.
- Lezioni fuori 273 → 211; a 14, 12 e 9 giorni 0 fuori col calendario vuoto e pieno; col calendario stretto di più in 10 casi su 18.
- Non provati da D: 1 e 2 piani, lezioni a metà L2-L4.
- R45 a C: i tre difetti che restano e l'arrotondamento.

## 17:04Z
- C1: vuoto e pieno a 7, 5 e 3 giorni 117 → 36 (non 122); calendario stretto, fuori di più in 11 casi su 18 (non 10), totale 156 → 175. Totale 273 → 211 giusto, giudizio uguale.
- B: pacchetto A1 pronto (375 file, 115 cambiati), non pubblicato.

## 17:25Z
- 17:24Z D: parere su ab72002d ritirato; C5a-C5e fissate prima del codice; C1-C7 e S1-S5 da rifare sulla testa nuova.
- Layout aca9be62: B4 20/20, B5 25/25, B11 792/798 (6 da spiegare), B12 151/151 con 4 giorni da chiarire, B6 NO (2 px a 360 px).

## 17:50Z
- 17:49Z D: NO per B2, B6, B14; sì a B1, B3-B5, B7-B13, B15-B20 coi limiti scritti; 0 dati persi. B20 rumoroso: +7% e 0% nelle due misure grandi.
- Non provati: chiave AI, dentro Claude, WebKit, VoiceOver, telefono vero.
- B: «Inizia» apre la lezione, o l'attività nella mappa senza timer; il timer solo dopo un'apertura vera. Soglie L1-L14 della Biblioteca registrate.

## 18:02Z
- 18:02Z D: C5a 5 su 90 su ab72002d, 3 su 90 online; C5c 6 su 45 su ab72002d, 24 su 45 online, con 13 prove della settimana finale perse dal primo al terzo giro (0 su ab72002d). Attività fatte perse 0. Quasi sempre il terzo giro è uguale al secondo.
- Soglie ferme: se la testa nuova non arriva a 90/90 e 45/45, D scrive NO con il confronto. Casi rossi passati a C.

## 18:10Z
- 18:10Z D: C5b online 6 serie su 45 rosse, ab72002d 0. C5f nuova, 48 casi: passi finiti rimessi da fare 17 su 2.763 (ab72002d) e 9 su 2.752 (online); metà date per fatte 0 e 97. Soglia 0 e 0.
- B → C: ricetta e caso L1 da provare prima del bundle.

## 18:47Z
- 18:46Z B: 02afc82f su GitHub, CI fino alle 19:20Z circa.
- 18:47Z D: soglie R1-R12 per R44; controllo positivo obbligatorio sull'app online. Corretto il suo banco sulle lezioni in più parti.

## 19:01Z
- 19:00Z D: nessun difetto nuovo. 12 prove perse su 54 casi, sempre il cumulativo di Biology del 9/01 a calendario stretto, sempre dette. «Conferma» presto: 27 casi, 0 doppi salvataggi, «Annulla» 19 su 19.
- Le prove possono accorciarsi: 170 casi contro 117 online. Da dire all'utente.

## 19:12Z
- 19:12Z D: SÌ a 02afc82f quando la CI è verde. C2 resta NO formale: 12 prove perse su 54 casi, tutte dette. In 8 casi stretti, da 7 giorni in giù, uno o due piani restano con sole prove e ripassi: l'anteprima lo dice.
- Layout: su S13 e R7 le asserzioni valgono, il caso vuoto è provato in inizia_rami I1.

## 19:20Z
- 19:20Z D: curati i difetti di aca9be62; un caso nuovo sui ripassi tutti giusti, a G. Interruttore spento: 12 schermate su 12 identiche a online.

## 19:38Z
- 19:37Z D: danno ai dati già online, vedi R49. Utente avvisato: non svuotare «Calendario personale/Biblioteca app» su Drive.
- Biblioteca nuova: L3 e L4 sì, 600 mosse senza perdite.
- Cura a C, soglie a D prima del codice.

## 19:47Z
- 19:47Z D: SÌ a ae34fe4f con tutti i gruppi verdi; causa del rosso confermata sull'app online (verde 19:30, rossa 19:55 e 20:15, verde 20:40).
- B: pacchetto pronto, identico tolta la firma; CI in corso.

## 19:52Z
- 19:52Z D: danno dai tasti, copie cestinate 12 → 0, eliminate 12 → 0, mai fatte 12 → 12 con domanda.
- Soglie fissate prima del codice: E0 controllo positivo; E1-E3 copie cestinate, eliminate, cartella sparita: 0 persi; E4 solo le mancanti; E5 cartella spostata; E6 elenco non leggibile: niente si cancella; E7 oltre una pagina; E8 contenuto diverso non è una copia; E9 file grandi; E10 cambio account; E11 «Cancella i dati da qui» e scollega; E12 ultimo sguardo; E13 uso normale ≤ 1 s; E14 «+ Drive»; E15 registrazioni e foto; E16 dentro Claude uguale.

## 19:53Z
- 19:53Z D: copia sparita da Drive + «Esci e cancella» = registrazione e foto perse, senza domande. Mai copiate: caricate prima, niente perso.
- Utente avvisato: non toccare «Calendario personale» su Drive, niente «Esci e cancella», niente cambio di account.

## 20:27Z
- 20:26Z D: sì definitivo a ae34fe4f. Biblioteca nuova: 5 soglie su 5 passate in questa parte; L7 10/10 senza doppioni, L9 cartella 124 → 122 ms.

## 21:28Z
- 21:28Z D: soglie W1–W9 per la chat lunga, fissate senza leggere il codice. Layout b68623e3: B2 SÌ. R8 e R21 dipendono da WebKit.

## 21:40Z
- 21:40Z D: su Drive finto, dai tasti, l'app di oggi perde tutto se le copie non ci sono più o sono rovinate; il banco è pronto. R8 e R21 del layout: sì definitivo.

## 22:21Z
- 22:21Z D: b559523b sì (Chromium, finestra sospesa con SIGSTOP): 0 fughe su 180 giri, online 3 su 9. Da ripetere sulla testa unita. Safari non provato.
- B → D: avvisato dei due rossi della CI e che 33bd14ab non arriva.

## 22:25Z
- 22:25Z D: riletti con 24 giri: negli 8 senza avviso la scrittura era già riuscita prima dello svuotamento; 12 su 12 rifiutate e dette; 4 avvisi di troppo, innocui.
- Pista di D: un avviso fra finestre mandato con l'epoca non ancora letta verrebbe scartato. B → F: provarlo con un caso apposta prima dell'uscita. Per libro_altrove cade se è come sembra dal test (due dispositivi, archivio mai cancellato): a E la conferma.

## 22:53Z
- 22:52Z D: soglie P1-P11 per la memoria piena, prima del codice. Comincia il layout su f06ba747.
- 22:52Z A: libero, niente in sospeso; 8f7b1182 e 9264ee58 (soli test) da prendere se mancano.
- B: frase cambiata, scritta in TESTI-DELLA-NOTTE.

## 23:10Z
- 23:10Z D: chat lunga, NO su W3 con dito vero a 100 px/s; il resto sì. Layout f06ba747: spento identico 12/12, «Inizia» giusto, larghezze pulite; per queste parti sì.
- B: chat lunga tolta dall'uscita di stanotte (C), cura a G.

## 23:33Z
- 23:32Z D: E17, E18, E19 bloccanti, E20 no; fissate prima di vedere il codice di C. Il banco di prima caricava tutti i PDF dal dispositivo, quindi questo caso non era coperto.

## 23:43Z
- 23:43Z D: E17e nel cambio di account chiedeva una cosa non verificabile, corretta; E17 con 10 PDF. P2 e P9 mandate a F.
