# Un solo cervello, poche aree (N59, utente 24/12/2026)
Stato: IDEA in sviluppo, nessun codice. Si costruisce DOPO l'11/01/2027. Continua «Studio unico» (`2026-12-22-studio-unico.md`), non lo sostituisce.

## Richieste dell'utente (24/12 sera)
- Un cervello operativo (gli strumenti di studio) e uno teorico (le fonti), uniti sotto Wind. Sotto complesso e collegato, sopra facile.
- **Home** ridotta ai minimi termini: ci si decide la propria sessione di studio («cosa che ancora non c'è… o se c'è è poco intuitiva») e ci sono le cose del calendario, più o meno come adesso.
- **Studio**: a che punto è il piano e che cosa c'è da fare, più facile da guardare, organizzato come la Biblioteca. Materiali e piano ridotti a INSIEMI che si aprono, non nomi sparsi. Insiemi visibilmente connessi: il piano con il materiale creato per lui, e a quale livello del piano sta. «Una gerarchia scomponibile, come se fosse Lego.»
- **Wind**: una schermata sua nella barra, con la sua icona tutta bianca nello stile delle icone dell'app, non disegnata come la mascotte. Un chatbot normale: sessioni, chat salvate.
- **Altro** diventa «Impostazioni».
- «Ragionaci nei momenti morti», per arrivare dopo l'11/01 con una base discreta.

## Che cosa c'è già (letto su 1f24a883)
- La scelta della sessione ESISTE, ma è nascosta: Oggi, «Adesso», «Altra durata» (o dito tenuto su «Inizia»). Permette durata, obiettivo, metodi, materia e argomento. L'utente non l'ha riconosciuta: è un difetto di posizione, non di funzione.
- «Nuova sezione Studio» (Altro, Studio e AI, «In prova»): Studio = Piano | Materiali, Progressi al posto di Appunti. Spenta di partenza.
- Ogni materiale sa già a quale argomento del piano appartiene (`Materiali.tutto()`, campo `u`); nei Materiali i gruppi ci sono, ma aperti e in fila: si vede l'elenco, non l'insieme. Resta il gruppo «Senza argomento».
- La chat di Wind sa la schermata aperta, non la Biblioteca né gli errori; la storia si perde chiudendo la pagina.
- «Altro» contiene quattro gruppi e sono tutti impostazioni: rinominarlo è corretto.

## Proposta di B
Barra a 5 voci: **Home, Studio, Biblioteca, Wind, Impostazioni**. Calendario intero a un tocco dalla Home; Appunti tra i materiali; Progressi dentro Studio, accanto al piano.
1. HOME: esame e giorni mancanti; «La tua sessione» già compilata (quanto tempo, su che cosa, come) e modificabile sul posto; sotto, la giornata.
2. STUDIO a mattoncini: Materia, Piano, Blocco, Argomento, Materiale. Ogni livello è lo stesso mattoncino: nome, quanto è fatto, che cosa contiene, UN pulsante («Continua»). Si apre un livello alla volta.
3. WIND: elenco delle chat, ognuna legabile a una materia o a un argomento; cerca nella Biblioteca e conosce il livello dello studente attraverso il centro unico.
4. CENTRO UNICO (cervello): contesto(argomento) = fonti + livello + piano. Lo usano chat, lezione e campo della Home.

## Deciso dall'utente
- 24/12 sera: «gli appunti li metterei dentro Studio, accanto a quiz e carte». Biblioteca = quello che arriva da fuori (libri, dispense); Studio = quello che crei tu.

## Da decidere con l'utente
- Chat salvate: anche sugli altri dispositivi? Pesano sullo spazio e sulla sincronizzazione.
- Icona di Wind: «bianca» = linea semplice che segue il colore delle altre icone (nel tema chiaro il bianco su bianco non si vedrebbe). Da confermare con lo schizzo.
- Materiali senza argomento: un mattoncino «Da sistemare»?

## Rischi
- È un ridisegno: mai durante la preparazione di un esame, sempre dietro interruttore, con la vecchia vista disponibile.
- Nessun dato cambia forma nella prima versione: solo come si mostra.

## Passi
1. 28/12–10/01, solo tempi morti: schizzo cliccabile con dati finti. 2. Dopo l'11/01: l'utente lo prova. 3. Prova con 5 studenti che non conoscono l'app: 5 compiti (inizia una sessione da 25 minuti; trova la lezione di un argomento; che cosa manca al piano; chiedi una cosa a Wind; aggiungi un PDF), si contano riusciti, secondi e tocchi, contro l'app di oggi. 4. Stima dei tempi e codice a pezzi.

## Seconda bozza, 24/12 sera (parole dell'utente e proposta)
- Utente: la bozza «va molto bene»; ha dimenticato il calendario, va rimesso; l'icona di Wind deve far capire la bussola (rosa dei venti); più attenzione a fatto e non fatto per giorni e orari, meno invadente di adesso; blocchi lunghi a lista; materiali e voci del giorno a rami, come nelle mappe concettuali.
- Regola proposta da B: rami solo sotto un elemento solo e fino a circa 7 voci; oltre, lista. Rami in tre punti: giorno in Home, giorno in Calendario, materiale di un argomento. Lista per materie, blocchi, argomenti, Biblioteca.
- Barra: Home, Calendario, Studio, Biblioteca, Wind. Impostazioni diventa l'ingranaggio in alto (6 voci non ci stanno): cambia quello che l'utente aveva detto, da confermare.
- Segni: fatto = colore della materia e testo attenuato; adesso = bordo; da fare = grigio; rimasto indietro = tratteggio, niente rosso. Anello intorno al giorno = quota fatta.
- Icona: A bussola con il viso (consigliata da B), B rosa dei venti. `aspetta` l'utente.

## Terza bozza, 24/12 sera (deciso dall'utente)
- Icona di Wind: la mascotte vera ripassata a linea come Home, Studio e Biblioteca, nera sul chiaro e bianca sullo scuro, sia nella barra sia nella chat. Le opzioni A e B sono superate.
- Anello del giorno: rosso all'inizio, poi giallo, poi verde; giorno chiuso = cerchio verde pieno. Soglie proposte da B: rosso sotto il 40%, giallo fino al 75%, verde oltre. L'arco dice la quota anche senza colori.
- Troppe voci: l'utente lascia decidere a B. Scelta: argomenti a LISTA, divisi in Adesso / Prossimi 3 / Fatti (chiuso); giorni a RAMI, al massimo 7: oltre, le fatte diventano un ramo solo e i ripassi un altro (11 voci = 5 rami).
- Da decidere: giorno passato con zero fatte (anello vuoto o segno); Impostazioni come ingranaggio.

## Quarta bozza, 24/12 notte (deciso dall'utente)
- Giorno passato con zero fatte: anello TRATTEGGIATO.
- Chat: Wind resta quello di adesso, a colori, e segue le impostazioni di aspetto. L'icona a linea vale SOLO per la barra: punte più piccole e occhi più grandi, più vicina all'originale.
- Lista o rami: approvata l'ipotesi di B (argomenti a lista con gruppi, giorni a rami fino a 7).
- L'utente crea una sessione nuova solo per questo. Identità: G · Interfaccia, vedi sotto.

## G · Interfaccia: incarico
- Che cosa fa: sviluppa N59, cioè prototipo da toccare (HTML con dati inventati), schizzi, testi, percorso dell'utente, prova con 5 studenti. Generatori in progetti/un-solo-cervello/.
- Che cosa NON fa prima dell'11/01: niente righe in src/ o public/ dell'app, niente pubblicazioni sul sito o sull'artefatto dell'app. Dopo l'11/01 il codice parte solo col sì dell'utente.
- Legge prima: questo file, diario/DA-FARE.md (N59, N57, N58, gruppo 8), CONSTRAINTS.md.
- Regole: schizzo a 360 px, 414 px e iPad, tema chiaro e scuro, testo grande; bersagli di 44 px; al massimo 7 voci per menu; niente significato affidato solo al colore; i materiali che esistono oggi devono avere tutti un posto (inventario prima del disegno).
- Coordina B: G chiede a B prima di toccare file di altri; spinge solo sul ramo della sua sessione.
- Primo passo: inventario di tutte le schermate e i pulsanti di oggi, con il posto nuovo di ciascuno e quelli senza posto. Poi prototipo.
- Domande ancora aperte: Impostazioni come ingranaggio in alto; livelli della scala Biologia → La cellula → Le membrane.

## Anello, DECISO dall'utente (25/12, 00:16)
«solo verde con la spunta»: verde riservato al «fatto» (#1d7a4f chiaro, #73d3a1 scuro), l'arco dice la quota, giorno chiuso = anello completo con spunta, numero leggibile; tratteggiato = giorno passato con zero fatte. Rosso, giallo, cerchio pieno e nero sono superati.
