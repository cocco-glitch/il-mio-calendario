# Riepilogo della notte 23→24/12/2026 (BOZZA, B la aggiorna fino al mattino)

Ogni punto si approva, si corregge o si boccia **uno per uno**. Stanotte **niente** su main, sul sito, nell'artefatto o su Drive.

## 1. Stato
- Online: main `91bee8f2`, sito deployment 8804803911, artefatto `1798063395-0ea7`.
- Ogni versione qui sotto contiene quelle prima.

## 2. Pronto da mettere online
| Versione | Ramo e commit | Test completi | D | Stato |
|---|---|---|---|---|
| 1–3 Piano: ultimi giorni, campi, virgola | `piano-numeri` `0a03fd34` | 51469571416 verde | sì | ☐ pronta |
| 4 Wind che legge | `epic-mayer-d64pzp` `817cbd20` | 51472844624 verde | sì | ☐ pronta |
| 5 Chiedi a Wind, salvataggio | `fervent-rubin-eg8l0r` `952c20c1` | 51485857535 verde (la prima era rossa, corretta) | sì | ☐ pronta |
| 6 Resto del piano, lezione ferma | `piano-dopo` `c94333c4` (con la correzione delle flashcard) | 51501147362 verde (la prima era rossa: due difetti veri, corretti) | sì | ☐ pronta, di riserva: contiene 1–5 |
| **6b Registrazione corretta (contiene la 6)** | `epic-mayer-d64pzp` `e1ce2307` | **51507656101 tutta verde** | **sì definitivo** | ☐ pronta, di riserva: contiene 1–6 |
| 6c Flashcard, dati cancellati, minuti, mappe, doppio tocco (contiene la 6b) | `fervent-rubin-eg8l0r` `8599dac0` | 51521827488 rossa: due parole tolte dalla guida | sì al resto | dentro la 6d |
| **6d Sincronizzazione con l'orologio sbagliato** | `fervent-rubin-eg8l0r` `05e75507` | **51532726762 tutta verde** | **sì definitivo** | ☐ pronta, di riserva: contiene 1–6c. Limite: dopo un orologio sbagliato non usare «Ripristina tutto» dal cestino, usa «Solo mancanti o eliminati» (corretto nella 6e) |
| **6e Spunte perse fra due dispositivi, ripassi spostati, ripassi con data futura, cestino — CONSIGLIATA** | `fervent-rubin-eg8l0r` `76793cf8` | **51540537705 tutta verde** | **sì definitivo** | ☐ **pronta: contiene 1–6d** |
| 6f Argomenti finiti senza più ripassi dopo «Ricalcola» (N29) | C, push in corso, + A, da unire | — | dopo la 6e | dopo la 6e |
| 6g Registrazioni lunghe e interrotte, avvisi impilati | F `96213779` + `3a98d89a` + `8a273cbd` | — | sì tranne gli mp3 incollati: corretti, da riprovare | dopo la 6f |
| 6h Quiz, cinque errori | `epic-mayer-d64pzp` `20275f5d` | — | no per tre difetti | F corregge |
| 7 Figure automatiche, unità e dosi | `focused-dirac-bozn5q` `adfcf76d` | da lanciare dopo l'unione | sì a figure e dosi; da rifare dopo lo spostamento | **non ancora unibile:** l'app supera il limite di peso, E alleggerisce |

La 1 corregge argomenti persi con l'esame fra 3–5 giorni: **va online prima del 06/01**.

## 3. Decisioni prese di notte, da confermare
**Piano (C)**
1. ☐ Testi nuovi: «La data dell'esame deve essere da domani in poi: resta lun 11 gen.» · «Prima dell'esame non resta nessun giorno per gli argomenti: sposta la data, o riduci simulazioni, riserve e giorni finali.» · «Tetto non cambiato, resta 0,50 $: …» · «Biologia: fino all'esame non entra nessun ripasso. Allarga giorni, orari o ore.»
1b. ☐ «I piani cambiati in due dispositivi o schede si accavallano in qualche giorno, o superano le ore che hai scritto.»
2. ☐ Più piani: quello in cui non entra niente resta com'è, gli altri si ricalcolano. Può accavallarsi: l'app lo dice, non lo risolve.

**Wind che legge (F)**
3. ☐ «Finito» e «Riascolta» in italiano anche nelle lezioni in inglese; «Riascolta» rilegge anche il titolo.
4. ☐ Saltare l'ultimo paragrafo non lo segna come ascoltato. Chiudendo col pulsante Wind non fa il giro.
5. ☐ Con le frecce ci si sposta fra le risposte, Spazio o Invio sceglie.

5b. ☐ Mentre «Registra ora» registra, lezioni, quiz e flashcard non partono a voce da soli: «Sto registrando: la voce resta spenta».
5d. ☐ Se mentre registri premi tu «Riprendi» o 🔊, la voce resta attiva fino alla fine di quella registrazione. Alternativa: tace di nuovo a ogni schermata.
5c. ☐ «Accendi l'audio: tocca l'icona in alto.», una volta per apertura.

**Chiedi a Wind e salvataggio (A)**
6. ☐ Testi degli errori: «hai raggiunto il limite di utilizzo del tuo piano di Claude. Riprova più tardi» · «troppe richieste ravvicinate a Claude: riprova tra un minuto» · «non riesco a collegarmi: controlla la rete e riprova» · «La domanda ha N caratteri: Wind ne legge 600. Accorciala.»
7. ☐ Testi del salvataggio: «Non ancora salvato» · «Profilo non salvato: la memoria di questo dispositivo è piena o bloccata.»

7b. ☐ «Ho tolto l'ultima frase: si fermava a metà.» · «Testo dell'AI fermo a metà: 1 scartata e 1 accorciata.» · etichetta «Wind. Tocca per chiedere, tieni premuto per le scorciatoie.» · un fumetto troppo lungo scorre al suo interno.

7c. ☐ Se il file delle figure cade due volte di seguito, la lezione resta senza figure e senza avviso: oggi c'è solo un secondo tentativo.

7d. ☐ Se il microfono si stacca, la registrazione riparte da sola come «parte 2», ma non se era in pausa. Ogni parte è una trascrizione a sé.

7f. ☐ «Elimina» su una carta: chiude il foglio e dice «Carta eliminata.» con «Annulla».
7g. ☐ Mappe: cambiando il testo di un rettangolo, la sua flashcard viene sostituita e riparte da zero; quella di prima è recuperabile. Nella guida «?» righe delle novità più corte. (nella 6c)

7e. ☐ Flashcard aggiunta a mano: se domanda e risposta sono già nel mazzo, «Questa carta c'è già nel mazzo.»; stessa domanda con risposta diversa, nasce una seconda carta.

**Figure e Drive (E)**
8. ☐ Drive ha 60 s per un file e 20 s per un elenco, poi «Prova di nuovo». Il secondo scarico dopo 135 s, il terzo e ultimo dopo 12 minuti; poi l'app dice che cosa fare.
9. ☐ «Sono arrivate le figure del libro» con «Mostra»; «Citazioni non controllate: mancano le pagine del libro».
9b. ☐ Se Wind scrive un numero giusto con l'unità sbagliata («300 µg» per «300 mg»), riscrive la spiegazione una volta; se sbaglia ancora, quella frase va via. È la stessa strada dei numeri inventati. (nella 7)

## 4. Domande, con il consiglio di B
1. ☐ **«Crea piano» supera le ore scritte** (200 piani su 200; scritte 3 h, il giorno più pieno ne ha 8,5–8,9). Consiglio: rispettarle nei livelli 4–7 e fare di «Giornata intera» una scelta a parte. Prezzo: 1–5 argomenti in più fuori ai livelli 3–6, 0–1,1 al livello 7.
2. ☐ **Ripassi in più nei piani lunghi:** con pochi argomenti e l'esame a 4 mesi un argomento può restare 3 mesi senza ripasso. Consiglio: sì, solo se nessun argomento resta fuori.
3. ☐ **Dopo «C'è un errore?»** la voce resta in pausa (oggi) o riparte da sola?
4. ☐ **Artefatto privato «Prova figure»** per provarle sull'iPad: va creato?

5. ☐ **Libri a pezzi più piccoli (4.1.e):** con la rete sotto circa 0,74 Mbit/s un pezzo da 9 MB può non arrivare mai (conto su un limite letto nel contratto, non misurato). Consiglio: prima misurare sull'iPad, poi decidere; i libri già su Drive andrebbero ricaricati.
6. ☐ Testo se Drive tace da 5 minuti: «Drive non risponde da 6 minuti. Se la rete è buona, chiudi l'app e riaprila; se è lenta, aspetta: può ancora arrivare».

7. ☐ **Numeri di una parola sola (5.3.b):** «tre» al posto di «due» passa ancora. Un controllo in più ne prenderebbe circa 2 su 3, con 0 falsi allarmi su 129. Consiglio: dopo l'11/01, per non cambiare i controlli a ridosso dell'esame.

8. ☐ **Flashcard corretta (5.9):** oggi, se cambi la risposta anche nel suo opposto («ipotensione» → «ipertensione»), i ripassi restano e la carta può tornare dopo settimane come se la sapessi. Tre strade: a) torna da ripassare **oggi**, la storia resta (**consiglio**: un ripasso in più anche per un refuso); b) l'app chiede ogni volta se era un errore o un refuso; c) resta com'è.

9. ☐ **Carte già sparite.** L'errore è online dal **9 dicembre**. Le carte si recuperano per 30 giorni: le prime scadono l'**8 gennaio**, tre giorni prima dell'esame. a) Aggiungiamo in Flashcard «Carte sostituite (N)», con «Rimetti» e «Lascia così» una per una? Consiglio: **sì**, subito dopo la 6. b) La carta che ha preso il posto ha i ripassi dell'altra: toglierli e ripassarla oggi (**consiglio**) o lasciarla com'è? Nessuno ha guardato i tuoi dati, quindi non sappiamo se e quante ne hai perse. **Fino ad allora non usare «Cancella i dati»**: toglierebbe anche ciò che serve al recupero. Tempo di A dopo il sì: circa 45 minuti più i test; nella prova ne ritrova 5 su 6. **Prima di «Annulla», perché scade.**

10. ☐ **Annullare un voto nel ripasso:** oggi non si può. Uno scorrimento per errore verso destra vale «Bene»; «Facile» su una carta nuova la manda al 12 gennaio, cioè **dopo l'esame**. Aggiungiamo «Annulla» per l'ultimo voto? Consiglio: sì. Tempo di A: circa 20 minuti più i test; vale per l'ultimo voto, solo nella sessione aperta. Se nel frattempo un altro dispositivo ha votato la stessa carta, si perde anche quel voto.

11. ☐ **Avviso per l'orologio sbagliato:** «Alcuni ripassi hanno una data futura (24/12/2027): l'orologio di questo dispositivo era avanti. Non contano, e quelle carte tornano alla data giusta.» Consiglio: sì.

12. ☑ **SÌ dell’utente il 24/12 (tre testi e file da 3 KB).** **Registrazioni lunghe, testi e peso:** «Trascrizione con autocorrezione, gratis con Groq entro il suo limite di minuti.» al posto di «fino a ~8 ore al giorno»; «Stai registrando una lezione: tocca «Fine» prima.» se provi a uscire o cancellare i dati. Un file nuovo da 3 KB (audio-dividi.js), scaricato solo quando serve; un altro scende da 10 a 8,5 KB. Consiglio: sì.

13. ☐ **Rifare un esame:** in Oggi, «Il piano di Biologia è fermo all'esame del 2 gennaio. Vuoi portarlo al 25?» con «Ricalcola…» e «Non è lo stesso esame». Niente si salva prima di «Conferma». Consiglio: sì, dopo l'11/01. Se un piano è finito e un altro è in regola: «In pari con i piani in corso».

14. ☐ **Carte spazzatura:** hai mai usato «Aggiorna da Drive» su un mazzo nato da un solo file .md o .json? Se no, non serve altro. Se sì, A può riconoscerle (10 su 10 nelle prove) e proporti di toglierle.

15. ☐ **Avvisi in basso, uno sopra l'altro**, con la registrazione sempre in fondo e un po' di spazio in più a fine pagina. Consiglio: sì. (nella 6g)

16. ☐ **Quiz, risposte numeriche:** se la domanda chiede solo un numero e aggiungi un'unità, «Scrivi solo il numero, senza unità.» e nessun voto finché non la togli. Consiglio: sì.

17. ☐ **Mappe, carta ritoccata a mano:** se poi cambi il rettangolo nascono due carte con la stessa domanda. Avviso proposto: «Hai ritoccato questa carta: resta com'è. Dalla mappa è nata anche la versione nuova: tieni quella che preferisci.» Consiglio: sì.

18. ☐ **Peso delle figure automatiche:** unite alla 6e l'app supera il suo limite di 3 KB. E sposta i controlli sui numeri in un file già esistente, scaricato solo quando serve. L'alternativa più ordinata è un file nuovo, numeri.js, con limite di 6,5 KB, abbassando di altrettanto quello dell'app. Consiglio: per ora il file esistente, il file nuovo dopo l'11/01.

19. ☐ **Ripassi che cadono dopo l'esame:** fuori dal piano, una scheda fatta bene due volte torna ad aprile e una carta «Facile» il 12/01. Nei giorni finali l'app può riproporli una volta: a) **tutti** (**consiglio**): negli ultimi 7 giorni (4–10/01): ogni 100 carte circa 14 al giorno, 3 minuti; ogni 10 schede circa 14 minuti al giorno; b) solo quelli con ricordo previsto sotto il 95%: quasi gratis, ma ci si fida di una stima fatta su valori medi. Nessuna data salvata cambia.

20. ☐ **Ripassi e scadenza delle carte:** il piano aspetta la scadenza delle flashcard di un argomento finito: con scadenza il 5/01 restano 2–3 ripassi, con il 10/01 uno solo. Garantirne almeno 2? C sta calcolando il costo in minuti.

## 5. Errori già online, corretti solo sui rami

- **⚠️ PRIMA COSA DA SAPERE. Una flashcard nuova può cancellarne un'altra.** Se nello stesso mazzo c'è una domanda quasi uguale («Cos'è l'ipotensione?» e aggiungi «Cos'è l'ipertensione?»), la vecchia sparisce e la nuova ne prende i ripassi. Vale per «Nuova carta», «Chiedi a Wind», mappe e quiz del piano. **Fino alla messa online: non aggiungere carte singole con domande quasi uguali nello stesso mazzo; mettile in mazzi diversi.** D, sull'app online: 20 coppie su 24 perdono la carta, senza avviso. **1.500 carte simili aggiunte una alla volta: online ne restano 40, con la 6 1.498** (mancano Co/CO e Pésca/Pèsca, corrette nella 6c). Importare un file intero non perde nulla, in nessuna versione. Anche le carte da «Chiedi a Wind» e quelle dai quiz del piano finiscono nello stesso mazzo dell'unità e possono togliersi a vicenda (provato da C: su 4 carte ne restavano 2, ora 4). Le carte tolte restano recuperabili 30 giorni: A studia come.- Esame fra 3–5 giorni: argomenti persi. Ricalcola con l'esame passato svuota il piano.
- «0,5» letto come 5 nel browser in inglese, anche nel tetto di spesa.
- Schede dei corsi: con 0,5–1,5 ore e argomenti da 120 minuti il piano nasce vuoto. «Preparazione» conta le voci e non gli argomenti.
- La pausa della voce contava come studio (20 minuti = 20). I minuti già registrati non si possono correggere con certezza.
- Due schede e memoria piena: una modifica può andare persa. **Dopo la messa online chiudi e riapri tutte le schede.**
- Lezione ferma su «Wind scrive…» se Drive non risponde.
- «Detta» mentre la lezione o il quiz leggono: il microfono si accende a voce accesa. Fino alla correzione tocca prima «Pausa».
- Guida «?» con il testo ingrandito (1,25) su schermo piccolo: i fumetti escono a destra (corretto, in fondo al treno).
- Sostituito il PDF di un libro, la foto di una domanda del quiz resta quella vecchia (corretto, nella 7).
- Un numero inventato scritto a parole passava i controlli (120 su 120; corretto nella 7: 0). Resta il limite dei numeri di una parola sola: «tre» al posto di «due» passa ancora. **Passa anche un'unità sbagliata con il numero giusto** («300 microgrammi» per «300 milligrammi»; nella 7 ne vede circa 3 su 4). **Non vede ancora «25 µg al giorno» scritto «25 mg al dì», 1.000 volte la dose** (corretto nella 7, D sì: ne vede circa 9 su 10 nei testi veri). Dosi e unità: sempre controllate sul libro.
- Dopo un tocco rapido il menu delle scorciatoie può aprirsi da solo (corretto, nella 6).
- «Registra ora» in aula: la voce di una lezione, di un quiz o delle flashcard parte e finisce nella registrazione (corretto quasi tutto; D ha trovato un caso rimasto, F lo chiude).
- **Flashcard, «Aggiorna da Drive» su un singolo file .md o .json:** lo legge come tabella, crea carte senza senso e può dare i ripassi alla carta sbagliata. **Non usarlo fino alla 6c**; con .txt, .csv o l'intera cartella non succede (corretto da A, da verificare).
- **Microfono che si stacca durante «Registra ora»: nessun avviso, e con «Fine» la trascrizione non parte (corretto da F, da verificare).** Attenzione: il tempo sulla pillola continua ad avanzare anche a microfono fermo, quindi non dice nulla. Se dopo «Fine» non parte la trascrizione: Lezione audio › «↻ Trascrivi…» dovrebbe avere l'audio fino al distacco (letto nel codice, non provato).
- **Una registrazione oltre circa 105 minuti non si trascrive** («file troppo grande da dividere»); l'audio resta salvato (F, in corso). **Fino alla correzione: ferma e ricomincia ogni ora**, per esempio durante la pausa.
- Mentre registri, **non aprire l'app in un'altra scheda per «Butta»**: toglie l'inizio della registrazione in corso. Con una telefonata, gli ultimi 10 secondi possono non essere ancora salvati (F, in corso).
- Due registrazioni insieme: la voce può tornare mentre la seconda registra, e l'elenco offre di **buttare quella in corso** (corretto da F, da verificare).
- Dati cancellati che un'altra scheda aperta può riscrivere (corretto, in fondo al treno).

**Flashcard nella 6, casi rari che restano (corretti dopo):** se modifichi una domanda e poi riscrivi quella di prima come carta nuova, la modificata sparisce; lo stesso per domande diverse solo per maiuscole o accenti (CO/Co) e per la stessa domanda con un'altra risposta.

**Difetto noto della 6, non bloccante:** se una figura arriva in ritardo mentre fai una domanda a Wind, la pagina si sposta e la risposta può uscire dallo schermo: scorri per ritrovarla. Corretto nella 7.

- Doppio tocco su Preparazione, «Studia ora», Crea, Nuova mappa o Nuova simulazione: si aprono due fogli uguali, chiudi quello sopra (C, in corso). Dopo l'esame le voci del piano restano «in ritardo»; «Nessun esame in arrivo» anche con l'esame di un piano vicino (corretti da C, da verificare).

- **Tabelle scambiate:** se nella pagina ci sono due o tre tabelle in colonna con la didascalia **sopra**, l'app può mostrare la 3.2 al posto della 3.1. Visto su PDF di prova, non sui tuoi libri. Per ora controlla che numero e contenuto corrispondano. E lo corregge, arriva con la 7: la prima versione peggiorava 2 pagine vere su 1.711.

- Pillole in basso una sopra l'altra: se un quiz è pronto mentre registri, tocca «Apri» o chiudila per ritrovare «Fine». Niente audio perso (F).

- **Secondo registratore (Memo Vocali): file sotto i 24 MB, circa 50 minuti.** Sopra, l'app li apre interi: 60 minuti usano 2,9 GB di memoria sul computer, probabilmente troppi per un iPhone; 120 minuti non passano nemmeno sul computer (F, in correzione).
- **Limite di Groq da controllare:** l'app dice «fino a ~8 ore al giorno», ma non è verificato. Il numero vero si legge in console.groq.com, sezione Limits.

- **Orologio sbagliato di oltre 24 ore su un dispositivo (avanti o indietro):** le correzioni fatte dopo sull'altro spariscono, senza avviso e senza recupero (A e D, versione online). Riguarda eventi, esami, piani, flashcard, impostazioni ed eliminazioni; gli appunti si salvano. **Rimettere a posto l'orologio non basta** per i dati già salvati con la data futura. Anche i voti dati alle carte finiscono lontani nel tempo. I dispositivi possono restare diversi fra loro anche se dicono «ok», compresi voti, quiz e ripristino da backup. Per ora: data e ora automatiche ovunque. La correzione è la prima dopo la 6c.

- **Argomenti finiti che restano senza ripassi (online dal 23/12, con Ricalcola):** se tutte le flashcard già viste di un argomento finito scadono dopo l'esame, «Ricalcola» gli toglie ogni ripasso, senza avviso, anche nella Personalizzata. Cerca nel piano le voci «🔁 Ripasso» dell'argomento da oggi all'11/01: se mancano, rivedilo da te. Un altro «Ricalcola» non aiuta finché la 6f non è online; dopo, basta premerlo una volta (2–3 ripassi per argomento, 7 casi su 7). **Succede anche da solo**, quando l'app alleggerisce il piano per 48 ore dopo molti errori.
- **Spunte perse con due dispositivi:** se ricalcoli il piano su uno mentre l'altro ha spunte non ancora sincronizzate, quelle spunte spariscono da tutti e due e non tornano. **Prima di «Ricalcola» apri l'app con la rete su tutti i dispositivi e aspetta la sincronizzazione** (C, corretto, nella 6e).
- **Quiz, cinque errori (F, provati anche sulla versione online; corretti sul ramo in parte, D no per ora):** con «Calcolo» aperto la tastiera fisica risponde alla domanda dietro; risposte numeriche giuste segnate sbagliate e viceversa (unità, «1.000»); correggere la chiave di una domanda non corregge il voto; «Annulla» e «Rifai solo gli errori» possono lasciare simulazioni false nello storico; «Chiudi la sessione» dall'avviso di stanchezza conta come errori le domande mai viste.
- **Ripasso spostato a mano o con «Chiudi la giornata»:** dopo «Ricalcola» può tornare in un giorno sbagliato, sopra ad altro. Controlla i ripassi che hai spostato tu (C, in correzione).

## 5b. Prove tue sull'iPhone per la registrazione (dopo la 6g, con la chiave Groq)
1. Registra 2 minuti; a metà fatti telefonare e rifiuta, poi blocca lo schermo 20 secondi. L'avviso conta ancora? Dopo «Fine» che cosa manca nel testo?
2. Registra 1 minuto con le cuffie e staccale a metà: compare un avviso?
3. Registra 1 minuto, a metà apri Memo Vocali, registra 5 secondi e torna: che cosa dice l'avviso?
4. Scrivi in un appunto mentre registri: «Fine» si vede sopra la tastiera?
5. Carica un Memo Vocali di oltre 50 minuti: arriva in fondo? Vicino ai minuti 17, 34 e 51 mancano parole o si ripetono?

## 6. Non provato da nessuno
iPhone e iPad veri, Safari vero (solo il motore), schermo bloccato, VoiceOver, due dispositivi veri, Drive vero, memoria piena vera.
