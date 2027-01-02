// 07-aiuti.ts — redesign blocco 5 (27/11/2026): aiuti contestuali, nel chunk aiuti.js (fuori da app.js).
// In aggiunta alla demo facoltativa, un fumetto al primo uso, ancorato al pulsante,
// al massimo uno per visita di una schermata, e «?» nella testata per rivederli. I visti stanno in imp().aiutiVisti: le impostazioni
// sono un record dell'account sincronizzato su Drive, quindi un aiuto chiuso sul telefono non torna sul PC.
// Nei test automatici (navigator.webdriver) app.js non carica il chunk da solo, così i fumetti non coprono i pulsanti degli altri E2E
// e il download non sposta i loro tempi; test/aiuti.py lo accende con window.__aiutiAuto. Il «?» lo carica sempre.

interface Aiuto { id: string; dove: Scheda[]; sel: string; testo: string; scorri?: boolean; al?: string[] }

const Aiuti = (() => {
  const tour = () => Dominio.tutorial();
  const ELENCO: Aiuto[] = [
    { id: 'mascotte', dove: [], sel: '.masc-tasto', testo: 'Wind sta nel libro aperto, nel quiz e nella lezione. Toccalo per la chat (in lezione, il campo), col microfono detti. Tieni premuto per le scorciatoie: lezione, quiz su più pagine e flashcard. Apre e cerca da sé; per creare chiede un tocco; non elimina mai. Non copre «Avanti».' },
    { id: 'lezione', dove: ['studio'], sel: '.lz-entra', testo: 'Wind spiega e fa domande. «Chiedi a Wind» risponde dal libro e dalle fonti collegate, anche su concetti e capitoli di prima, e lo salvi in appunti o flashcard. Se nel libro non lo trova, la sua risposta sta a parte: «Non viene dal tuo libro». Rifà i conti e scrive sotto quelli che il libro non ha; il ragionamento controllalo sulla pagina. Tocca per iniziare o riprendere. Tieni premuto per livello, ascolto e riavvio. Tocca il nome di una figura per aprirla. Una domanda che si indovina dalla lunghezza della risposta non conta. Pedici e apici si vedono come sul libro; se copi il testo restano giusti: 10^6, non 106.' +
      ' In Claude «C’è un errore?» ricontrolla sul libro; lezione e flashcard cambiano solo col tuo ok. Ad alta voce il giallo segue la parola.' +
      ' Le lezioni si creano in Claude; nell\'app installata si leggono uguali, anche senza chiave.'
      + ' Senza chiave un «Perché…?» lo confronti tu con la risposta del libro: «Ci sono» o «Mi manca qualcosa». Dopo un errore Wind rispiega (con una chiave).' },
    { id: 'ripresi', dove: [], sel: '.ripresi', testo: 'Finita una lezione, fino a 3 domande che avevi sbagliato e c’entrano, anche di altre materie. Rispondi a mente e segna «La sapevo» o no: vale anche per la sua flashcard. Le sceglie Claude; se non c’è un legame vero, niente.' },
    { id: 'adesso', dove: ['oggi'], sel: '.adesso .btn.studia-ora', testo: 'Tocca per iniziare: prima i ripassi, poi la prima lezione da fare. Tieni premuto per flashcard, errori o simulazione.' },
    { id: 'oggipiega', dove: ['oggi'], sel: '.og-riepilogo .og-tessera', testo: 'Le tre tessere: l’esame apre la preparazione, i ripassi la coda in Studio (contano quelli fatti su ogni dispositivo), gli step il Piano di oggi.' },
    { id: 'agendaoggi', dove: ['oggi'], sel: '.agenda-oggi .ag-lista', testo: 'Impegni e promemoria di oggi, in cima simulazioni e revisioni del piano e gli scaduti. La simulazione fa solo domande di quella materia, prima dai quiz del piano. Da 5 voci in su se ne vedono 3: «Altri N nel calendario» apre il giorno. Tieni premuta una riga per le azioni.' },
    { id: 'pianoazioni', dove: ['studio', 'oggi', 'cal'], sel: '.st-azioni', testo: 'Le azioni dello step sono qui, o tieni premuto. Nel piano AI in testa c’è il passo del livello: prova a freddo e lezione, mappa e carte, quiz. Se il piano è nato dal gradino 2 in su, solo lezione e quiz. ' +
      'Un argomento breve fa tutti i livelli (L1–L4) in una sessione: mappa e quiz sono nel suo menu.' },
    { id: 'progpiega', dove: ['studio'], sel: '.pr-piega > summary', testo: 'Progressi: in cima esami e simulazioni, poi giorni di fila, schede fatte e tempo di studio; in fondo ogni materia con «ricordo oggi» (alto, medio o basso: stima a fasce, non tarata su di te), quanto ricorderai all’esame senza ripassi e «a rischio · Ripassa».' },
    { id: 'bibleggi', dove: ['biblioteca'], sel: '.bib-leggi', testo: '«Leggi» riprende il PDF. Nel ⋯ trovi indice, ricerca e OCR. Per le figure in Claude apri il PDF nella PWA con Drive collegato.' },
    { id: 'bibestrai', dove: ['biblioteca'], sel: '.bib-estrai', testo: 'Estrai l’indice una volta qui: quiz e piani lo trovano pronto. Se l’indice del PDF non si legge, uso i segnalibri, con le pagine del PDF. Se è stampato e il PDF non ha numeri di pagina, chiedo una pagina sola per libro.' },
    { id: 'legami', dove: ['biblioteca'], sel: '[data-legami]', testo: 'Aggiungi una dispensa: l’app cerca di quali argomenti del piano parla, e «Chiedi a Wind» la usa. Ore e date non cambiano. Se leggendo un PDF l’app si chiude, la volta dopo lo salta: «Riprova» è nella sua scheda.' +
      ' Se piano e dispensa sono in inglese, fai la domanda in inglese. Con un piano in italiano una dispensa in inglese non si collega.' },
    { id: 'bibargomenti', dove: ['biblioteca'], sel: '.bib-indice-menu', testo: 'Tocca un argomento per aprirlo nel lettore; le voci ⚠ si toccano per correggere la pagina. L’ultimo argomento va fino a fine libro: «da p. 7» finché manca la corrispondenza delle pagine.'
      + ' Nel lettore, senza corrispondenza le voci sono grigie: si calcola da sola dal PDF, se ha i numeri di pagina, se no in Obiettivo → Fonti → ⚙️ Pagine. Nel ⋯: solo da controllare, correggi una pagina, estrai di nuovo.' },
    { id: 'bibripara', dove: ['biblioteca'], sel: '.bib-ripara', testo: 'Ripara errori controlla solo le voci ⚠: cerca ogni argomento nelle pagine del libro e propone la pagina giusta. Spunta e tocca «Applica»; «Annulla» rimette com’era.' },
    { id: 'sceglidrive', dove: [], sel: '[aria-label="Dove cercare"]', testo: 'File da Drive: «Cartelle» si apre come su Drive, «Seleziona tutti» prende i file della cartella aperta.' },
    { id: 'bibclaude', dove: ['biblioteca'], sel: '[data-prepara-claude]', testo: '«Prepara per Claude» copia il libro su Drive e ne salva il testo: in Claude giornata, quiz e lettore lo leggono anche oltre i 10 MB. Fallo una volta per libro, nella PWA; un secondo tocco non rilegge il PDF.'
      + ' «Prepara tutti per Claude» lo fa per la cartella aperta. Se chiudi l’app a metà copia, di solito riprende da dov’era. «I miei dati» elenca i libri da preparare.' },
    { id: 'mappalibro', dove: ['biblioteca'], sel: '[data-bib="mappa"]', testo: 'La mappa nasce dall’indice: sotto i titoli scrivi tu i concetti. Tieni premuto per ricostruirla a memoria, farla dai concetti dei quiz o vuota.' },
    { id: 'mappapagina', dove: [], sel: '.mp-nodo button.linguetta', testo: 'Tocca la linguetta gialla e il libro si apre a quella pagina. Il bordo colorato dice come vanno i quiz lì.' },
    { id: 'mapparevisione', dove: [], sel: '.mr-voto', testo: 'Voto di prova dai giudizi di Wind. Tocca il concetto per trovarlo, la linguetta per la pagina. Accetta corregge, Scarta lascia com’è. Il tratto a sinistra indica le note aperte.' },
    { id: 'mapparicostruisci', dove: [], sel: '.mp-buco', testo: 'Tocca un «?» e scrivi il concetto che manca. «Controlla» corregge: un refuso vale giusto, i sbagliati vanno nel ripasso.' },
    { id: 'mappe', dove: [], sel: '.mp-tela .mp-radice', testo: 'Tocca un rettangolo per scriverci; + aggiunge un ramo, la freccia lo apre o chiude. Tieni premuto per far correggere a Wind, aggiungere accanto, scrivere il legame, collegare o eliminare. Revisione nel ⋯. Due dita per lo zoom; il tasto in basso rimette in vista.' },
    { id: 'apcomandi', dove: ['appunti'], sel: '.ap-comandi .tendina-btn', testo: 'Scrivi «domanda :: risposta» o {{parola}} in un appunto: diventa una flashcard. Un titolo col numero dello step lo collega al piano.' },
    { id: 'mappelista', dove: ['appunti'], sel: '.mp-tessera.ha-lungo', testo: 'Le tue mappe stanno qui, prima degli appunti. Tieni premuta una mappa per portarla in un appunto o eliminarla.' },
    { id: 'mappasposta', dove: [], sel: '.appunto-anteprima .mp-blocco.ha-lungo', testo: 'Tocca la mappa per aprirla. Tieni premuto e scegli Sposta: si richiude nel primo rettangolo e vibra; trascinala su o giù, il testo le fa posto.' },
    { id: 'mappamano', dove: [], sel: '.mano-mappa.ha-lungo', testo: 'La mappa ha la sua fascia, senza scrittura. Tieni premuto e scegli Sposta: si richiude e vibra; lasciala fra due righe e la scrittura sotto scende o risale intera. Si collega dal ⋯ › Inserisci.' },
    { id: 'ascolta', dove: [], sel: '[data-az="ascolta"]', testo: 'Ascolta legge quiz, flashcard e lezione con la voce migliore del dispositivo. Nella lezione Wind, al leggio, legge titolo, spiegazione e, dopo un errore, la rispiegazione (non le domande), poi «Riascolta»; la figura di cui parla si apre grande da sé, sulla lezione sfocata, con sotto la frase che senti;'
      + ' «Didascalia» mostra quella del libro, un tocco fuori la chiude; col telefono girato si accende solo il nome. Se non hai sentito un paragrafo, non è segnato letto.'
      + ' Tocca il nome di una figura per aprirla tu; quelle non nominate sono in fondo, in «Altre figure». Se il ritaglio non riesce vedi la pagina intera.'
      + ' La barra (o ‹ ›) cambia paragrafo; Pausa riprende dalla stessa frase. In Claude «Accendi l’audio»: tocca l’icona accanto; «Preparo la voce…»: aspetta; «Riprendi»: si è fermata. Tieni premuto per voce (poi la lezione riparte da sé), velocità e, su iPhone e iPad, evidenziatore per frase.' },
    { id: 'vocemigliore', dove: [], sel: '.voce-migliore', testo: 'Automatica usa la voce migliore che il telefono dà all’app, per ogni lingua. iPhone e iPad non danno alle app web le voci «Migliorate»:'
      + ' in Impostazioni › Accessibilità › Contenuto letto ad alta voce (iOS 26: Lettura e voce) attiva «Leggi selezione», poi Voci › Italiano › una «Migliorata» (oltre 100 MB, Wi-Fi).'
      + ' Nella lezione seleziona il testo › «Pronuncia», o due dita giù dall’alto. Android: Accessibilità › Output sintesi vocale › Google › Installa dati vocali › Italiano.' },
    { id: 'bibviste', dove: ['biblioteca'], sel: '.bv-viste', testo: 'Tocca il titolo: «Tutti i libri» li elenca con la loro cartella, anche solo quelli su Drive o su questo dispositivo.' },
    { id: 'bibcartelle', dove: ['biblioteca'], sel: '.bc-cart', testo: 'Tieni premuto un libro o una cartella e trascinalo su un’altra: se resti fermo si apre, e puoi scendere o risalire dal percorso. Se lasci senza muoverti c’è il menu, con «Sposta in…». Eliminare una cartella tiene i libri.' },
    { id: 'biblezioni', dove: ['biblioteca'], sel: '[aria-label="Lezioni"] .bib-apri', testo: 'Le lezioni create in Claude: tocca per riprendere. Tieni premuto per ricominciare, ascoltarla o aprire il libro. Le parti vuote si completano in Claude. «Cerca…» filtra anche le lezioni; nella Panoramica di un libro ci sono solo le sue.' },
    { id: 'apstrumenti', dove: [], sel: '.appunto-barra .tendina-btn', testo: 'Domande con l’AI, lezione audio (la voce tace mentre registri; se il microfono si stacca, riparte; in «Registrazioni salvate» le trascrivi, scarichi o butti una per una) e altro.' },
    { id: 'manobarra', dove: [], sel: '.mano-barra > .tendina-btn', testo: 'Barra su una riga: ritocca penna, evidenziatore o gomma per tipo e spessore, il cerchio per i colori. ⋯: Foglio, Inserisci e Dito. ▴ lascia solo lo strumento attivo con annulla e ripeti.' },
    { id: 'manopenna', dove: [], sel: '.mano-attrezzi [aria-label^="Penna"]', testo: 'Tieni premuto la penna: il dito scrive o scorre, tipo e spessore. Anche nel ⋯.' },
    { id: 'aspetto', dove: ['altro'], sel: '.apre', testo: 'Le righe con la freccia aprono le scelte.' },
    { id: 'tuowind', dove: [], sel: '.wind-palco', testo: 'Stile, colori, espressione e accessori di Wind. «Torna allo standard» annulla. In Espressione c’è «Occhi che leggono, in lezione»: su iPhone e iPad parte spento.' },
    { id: 'setpiega', dove: [], sel: '.set-piega > summary', testo: 'Impostazioni che si cambiano di rado: tocca il titolo.' },
    { id: 'setcat', dove: [], sel: '.cat-voce', testo: 'Tocca per rinominare, colorare, nascondere o eliminare una categoria.' },
    { id: 'barra', dove: ['oggi'], sel: '.tabbar button[aria-current="page"]', testo: 'Tieni premuta una sezione della barra per aprire le sue scorciatoie.' },
    { id: 'claude-legge', dove: ['oggi'], sel: 'input.rapido', testo: 'Scrivi un promemoria o un evento come lo diresti. Con Claude lo legge lui; se la lettura veloce capisce altro, scegli tu.' },
    { id: 'modoesame', dove: ['oggi'], sel: '.oggi-modo .btn-testo', testo: '«Spegni» toglie la Modalità esame: tornano le carte nuove anche negli ultimi 3 giorni. La riaccendi da Altro › Studio e AI.' },
    { id: 'ripianifica', dove: ['studio'], sel: '.ripianifica', testo: 'Ripianifica sposta gli step rimasti indietro nei prossimi giorni liberi, in un’ora libera e senza passare le ore che hai scritto.' },
    { id: 'ritorno', dove: ['studio'], sel: '.testata .indietro', testo: 'In alto a sinistra: dove sei e come tornare. Vale anche il tasto Indietro del telefono.' },
    { id: 'step', dove: ['studio'], sel: '.studio-altro', testo: 'In Altro trovi i tuoi quiz, il Centro di creazione e «+ Nuovo corso». Gli argomenti dei corsi e gli esami sono in Progressi, gli errori in Ripassa › Da rifare, il syllabus nella Preparazione del piano. Nel Centro, «Cerca materiale su Drive» ti dice se qualcosa è rimasto fuori.' },
    { id: 'quiztipi', dove: [], sel: '.qz-abb', testo: 'Quiz da un libro, fino a 3 per tipo. «Collegamento»: tocca una voce, poi la sua casella; ritoccata, si scioglie. «Con calcolo»: numero e unità; se sbagli, un passaggio alla volta. '
      + '«Metti in ordine»: tocca le voci nell’ordine giusto. «Spiegazione» o «Modifica» prima di rispondere annullano la domanda: 0 punti, resta da ripassare.' },
    { id: 'quizstrumenti', dove: [], sel: '.qz-menu', testo: '«Strumenti» (⋯) ha 4 gruppi: Domanda (segna, evidenzia, segnala), Rivedi, Fonti (libro, pagina) e Vista (schermo pulito, lettura). In orizzontale: domanda a sinistra, risposte a destra.' },
    { id: 'perche', dove: [], sel: '[data-ai="perche"]', scorri: true, testo: 'Perché ho sbagliato: l’errore spiegato dalla frase del libro, anche senza AI. Avevi ragione? In Allenamento tocca «Era giusta»: il voto si corregge e da lì quella risposta vale. Con un numero, anche a parole, solo quella volta.' },
    { id: 'copie', dove: [], sel: '.copie-btn', testo: 'Una copia dei dati al giorno resta su questo dispositivo, anche senza Drive: da qui la rimetti. Ce n’è una anche prima di ogni «Ripristina tutto» che copre qualcosa, e il cestino di ciò che hai eliminato da oltre 30 giorni. Foto, registrazioni e PDF non ci sono.' },
    { id: 'daparte', dove: [], sel: '[data-da-parte]', testo: 'Dati che facevano cadere una schermata: l’app li tiene da parte, non li cancella. «Rimetti» li riporta.' },
    { id: 'quiavevi', dove: [], sel: '.qui-avevi', testo: 'Se cambi la stessa cosa su due dispositivi, in cima al foglio trovi «Qui avevi scritto»: «Rimetti il mio» riporta il tuo testo.' },
    { id: 'scollega', dove: [], sel: '[data-scollega]', testo: 'Togli un dispositivo dal tuo account. «Salva e scollega» se è tuo; «Scollega subito» se è perso o rubato: cancella senza mandare niente.' },
    { id: 'blocco14', dove: [], sel: '[data-blocco]', testo: 'Per un telefono perso: dopo 14 giorni senza un accesso a Google l’app nasconde i dati finché non entri. Avvisa 3 giorni prima.' },
    { id: 'quizfoto', dove: [], sel: '.qz-pag-b', scorri: true, testo: 'Dopo la risposta: il pezzo di pagina con la frase citata evidenziata. Toccalo per aprirla nel pannello Libro; una figura si apre grande, con la didascalia.' },
    { id: 'cartevoto', dove: [], sel: '.carte-annulla', testo: 'Toglie l’ultimo voto: la carta torna girata e la voti di nuovo.' },
    { id: 'cartesostituite', dove: ['studio'], sel: '[data-sostituite]', testo: 'Carte sparite aggiungendone una simile: «Rimetti» le riporta coi loro ripassi, entro 30 giorni.' },
    { id: 'mazziorfani', dove: ['studio'], sel: '[data-mazzi-orfani]', testo: 'Mazzi di un piano che hai eliminato. «Tieni» li lascia e non te lo chiedo più; «Elimina» li toglie con le carte.' },
    { id: 'giornata', dove: ['studio', 'biblioteca'], sel: '[aria-label="Prepara la giornata"]',
      testo: '«Prepara la giornata» genera quiz e flashcard delle giornate o degli argomenti che scegli. Tieni premuto per oggi, domani o tutto il piano. Se chiudi mentre genera, la pillola «Coda in corso» lo riapre. Dentro Claude l’app può non vedere i quiz appena creati sul telefono: prima di «Completa» controlla che ci siano, se no li rifà.' },
    { id: 'crearami', dove: [], sel: '.cr-cosa', testo: 'Quiz e Flashcard si accendono in alto, anche insieme. In «Altri modi» il resto.' },
    { id: 'codaquiz', dove: [], sel: '.cd .cr-r', testo: 'Tocca un argomento per farlo prima, metterlo in pausa o toglierlo: le domande già pronte restano. «Aggiungi argomenti» ne mette altri in fondo.' },
    { id: 'giornatascelta', dove: [], sel: '[data-apri]', testo: 'La casella sceglie tutta la giornata, o una materia sola; la freccia apre i suoi argomenti, da scegliere uno per uno.' },
    { id: 'condividi', dove: ['studio'], sel: '[data-mazzo-altro]', testo: '⋯ › «Condividi o esporta» manda il mazzo in un file: solo le carte, senza voti, date o email. Chi lo riceve lo apre da Importa.' },
    { id: 'pianoaltro', dove: ['studio'], sel: '[aria-label="Altre azioni del piano"]', testo: 'Gestisci apre le azioni del piano. Libro e pagine: scegli il libro del piano e correggi le pagine degli argomenti. Elimina il piano conserva schede e punteggi; l\'eliminazione arriva anche sugli altri dispositivi. Tieni premuto Prepara la giornata per scegliere i giorni.' },
    { id: 'crea', dove: ['studio'], sel: '.crea-btn', testo: 'Con «Crea» fai quiz, flashcard e appunti: scegli cosa e da dove (piano, libro o argomento), al resto penso io.', scorri: true },
    { id: 'studionuova', dove: ['studio'], sel: '[aria-label="Piano e Materiali"]', testo: 'Tocca una voce del Piano per passo e materiali. In Materiali, col filtro Appunti, tieni premuto + per una mappa.' },
    { id: 'prognuova', dove: ['progressi'], sel: '.sn [role=tablist]', testo: 'Ora: il punto più debole e ogni materia. Memoria: ricordo e tempo di studio. Esami: date e voti.' },
    { id: 'studiotre', dove: ['studio'], sel: '[aria-label="Sezioni di Studio"]', testo: 'Studio ha tre viste: Ripassa (flashcard, poi le schede da rifare e le domande sbagliate), Piano e Progressi (esami, numeri, argomenti di ogni materia). Prima di un esame, nei 7 giorni prima, tornano anche i ripassi che scadrebbero dopo.' },
    { id: 'esitoesame', dove: ['studio'], sel: '.esame-voto', testo: 'Dopo un esame l’app chiede in Oggi com’è andato: 5 domande, il voto anche dopo, in trentesimi o decimi. Lo riapri da qui. Il piano non cambia da solo.' },
    { id: 'codarivedere', dove: [], sel: '.coda-scritte > summary', testo: 'Dopo 3 giri a vuoto «Elimina tutte» toglie in un tocco le domande rimaste in coda. Per scriverne o eliminarne una sola, apri questa riga.' },
    { id: 'chiaviai', dove: [], sel: '[data-guida-chiavi] > summary', scorri: true, testo: 'Qui sotto c\'è la riga della chiave Claude: «Incolla chiave», «Salva» e «Prova». Le «Chiavi gratuite» sono nella riga chiusa.' },
    { id: 'evaltri', dove: [], sel: '.ev-altri > summary', testo: 'Ripetizione, luogo, avvisi, checklist, note e allegati sono qui sotto.' },
    { id: 'avvisi', dove: [], sel: '#avvisi .avviso', testo: 'Gli avvisi in basso si chiudono da soli in 3–6 secondi (8 con un pulsante come «Annulla») o toccandoli. Non coprono mai il pulsante principale. Ne vedi uno alla volta. I promemoria 🔔 e le scadenze restano finché non li tocchi; «La rete non risponde» anche, finché quella parte dell’app non arriva.' },
    { id: 'restringi', dove: [], sel: '.studia-restringi > summary', testo: 'Materia, step, concetto e metodi sono piegati in «Restringi»: aprilo per studiare solo una parte. Senza scelte, tutto il piano. Se non c\'è niente da studiare, dice perché e propone: «Togli il filtro», «Anticipa» la prossima voce o un quiz sul libro.' },
    // 156 (17/12): Crea piano con più materie, file del programma, bozza e scala dei gradini (anche in Ricalcola)
    { id: 'paigradini', dove: [], sel: '.pai-gradino.consigliato', testo: 'Le ore non bastano: scegli un gradino. Ognuno toglie qualcosa in più (mappe e carte, ripassi, unità meno importanti) e dice le ore che servono e che hai; il consigliato è il primo che ci sta. '
      + 'In «↻ Ricalcola» i tagli restano nelle ore che hai scritto, e quello del piano è già scelto: toccalo per toglierlo. Con l’esame vicino la settimana finale si accorcia: il 30 % dei giorni rimasti, da 2 a 7, dalla data dell’esame.' },
    { id: 'paimaterie', dove: [], sel: '.pai-piu', testo: 'Più materie con lo stesso esame: «Aggiungi un’altra materia». Ognuna ha libro e programma suoi; ore e giornata si dividono secondo quanto serve a ciascuna, a ogni gradino. Nasce un piano per materia.' },
    { id: 'richiamo-lezione', dove: [], sel: '[aria-label^="Azioni: "]', testo: 'Lezioni del piano da 20 minuti in su: gli ultimi 4 minuti sono per il richiamo. Dal ⋯ della lezione (o tenendola premuta), «Richiamo»: libro chiuso, scrivi 3–5 concetti e una domanda d’esame, poi «Confronta» con i concetti chiave. Va negli Appunti; la domanda diventa una flashcard.'
      + ' Il timer della lezione avvisa agli ultimi 4 minuti, e chiusa la Lezione con Wind un avviso porta al richiamo.' },
    { id: 'carico', dove: [], sel: '.pai-carico', testo: 'Con più piani, sotto il piano: i giorni in cui lo studio impegnativo (lezioni e quiz che fanno ragionare) supera la soglia del livello, sommando le materie. È un riferimento, non un limite: «Tieni così» o «↻ Ricalcola».' },
    { id: 'paifile', dove: [], sel: '.pai-file-barra .btn', testo: '«Aggiungi file» legge il programma d’esame da PDF, foto, testo o Word, anche più file insieme, sul telefono. Ogni file è una sezione che puoi togliere. '
      + 'Con un libro della Biblioteca cerco ogni voce nelle pagine del libro: nel piano entrano solo le sezioni che la spiegano. Con l’AI, Claude sceglie la pagina giusta e ne cita una frase, che controllo sul PDF. Il calendario segue l’ordine delle sezioni del programma.' +
      ' «Rapporto» (o 📋 Programma d’esame nel piano) dice voce per voce: verificata con pagina e frase, da controllare, non trovata. Lezione e quiz partono da quelle pagine. Il 📎 degli Appunti legge anche Word e il testo delle foto.' },
    // voce 4c (20/12): «↻ Ricalcola…» del ⋯ del piano (era «Ore e livello» + «Ricalcola da oggi») con l'«Ordine» dei materiali
    { id: 'ricalcola', dove: [], sel: '.ric-campi', testo: 'Prima di salvare vedi che cosa è già fatto e perché, che cosa resta e che cosa no. «Da fare» rimette un argomento. «Simulazioni e revisioni» dice quali sono più corte o senza posto. Le ore sono della giornata, divise fra i piani attivi. Con la «Personalizzata» sono di studio: le pause si aggiungono, da 10 a 5 minuti. «Ordine» sta in Avanzate: senza argomenti nel piano l’AI li etichetta una volta, poi 0 token.' },
    { id: 'sceglitu', dove: [], sel: '.sa-c', testo: 'In Studio e in «Ricalcola». Dividi le ore fra le materie e spunta capitoli o argomenti: in basso vedi se sfori. «Avanti» mostra i nomi di chi entra e chi no; il piano cambia solo con «Conferma». Nel ⋯: torna alla proposta o togli tutti. Se i piani hanno ripassi diversi, «Com’è in ogni piano» tiene quelli di ciascuno.' },
    { id: 'paischede', dove: [], sel: '.pai-parti', testo: '«Parti da»: un libro o il suo indice, oppure le schede dei corsi. Data, ore e giorni restano.' },
    { id: 'paibozza', dove: [], sel: '.pai-bozza', testo: 'Crea piano si salva da solo mentre scrivi: se l’app si chiude, riaprilo e tocca «Riprendi». «Ricomincia» butta la bozza.' },
    { id: 'paiavanzate', dove: [], sel: '.pai-avanzate > summary', testo: 'Intensità, orari, indice e AI, piegati con i valori di sempre. «4 · Personalizzata»: ore a scelta, anche oltre 7, senza riposo automatico.' },
    { id: 'apmodello', dove: [], sel: '.appunto-modelli > summary', testo: 'Il modello della pagina: Lezione, Cornell, Esercizio, Formula, Definizione e altri.' },
    { id: 'altreopzioni', dove: [], sel: '.centro-altre > summary, .cq-quantita > summary', testo: 'Le opzioni meno usate, coi valori di sempre.' },
    // 06/12 (⭐ tasti multifunzione): un «Tieni premuto per…» per ogni tasto nuovo con il tocco prolungato
    { id: 'lungoevento', dove: ['cal'], sel: 'button.voce-lista.ha-lungo', testo: 'Tieni premuto un impegno per modificarlo, duplicarlo o eliminarlo.' },
    { id: 'lungotask', dove: ['task', 'cal'], sel: '.voce-lista.task .voce-corpo.ha-lungo', testo: 'Tieni premuto per completare, rimandare a domani, modificare o eliminare.' },
    { id: 'lungopiu', dove: ['cal', 'task', 'appunti'], sel: '.fab.ha-lungo', testo: 'Tieni premuto + per scegliere subito cosa creare: evento, promemoria, appunto o mappa.' },
    { id: 'lungomese', dove: ['cal'], sel: '.mese-cella.ha-lungo', testo: 'Tieni premuto un giorno per aprirlo, vedere l’agenda da lì o aggiungere un evento o un promemoria.' },
    { id: 'lungoindice', dove: ['biblioteca'], sel: '.bib-arg.ha-lungo', testo: 'Tieni premuto un argomento dell’indice per aprirlo nel lettore, farci un quiz o correggerne la pagina.' },
    { id: 'lungolibro', dove: ['biblioteca'], sel: '.bib-apri.ha-lungo', testo: 'Tieni premuto un libro per leggerlo, spostarlo, selezionarlo, metterlo tra i preferiti, prepararlo per Claude o cestinarlo. «Seleziona» accanto al numero dei libri mostra le caselle e «Seleziona tutti», «Fine» le toglie.' },
    { id: 'lungoappunto', dove: ['appunti'], sel: '.voce-lista.ha-lungo, .nota-tessera.ha-lungo', testo: 'Tieni premuto un appunto per aprirlo in Copri e ricorda, in vista Cornell o per ripassarne le carte.' },
    { id: 'lungoquiz', dove: ['studio'], sel: '.qc-riga .ha-lungo', testo: 'Tieni premuto un quiz creato, o tocca ⋯ accanto, per esportarlo, rinominarlo o eliminarlo.' },
    { id: 'lungoquizvoce', dove: [], sel: '.qp .voce-lista.ha-lungo', testo: 'Tieni premuto un quiz pronto per scegliere come farlo (per livello, nuove o sbagliate, tutto), esportarlo o eliminarlo.' },
    { id: 'lungoschedaquiz', dove: ['studio'], sel: '.scheda-quiz.ha-lungo', testo: 'Tieni premuto «Inizia il quiz», o tocca ⋯ accanto, per farlo nell’app o com’è su Drive, o con domande AI.' },
    { id: 'lungocerca', dove: ['cerca'], sel: 'button.voce-lista.ha-lungo:not([data-cerca-domande] *)', testo: 'Tieni premuto un risultato per modificarlo, duplicarlo o eliminarlo senza aprirlo.' },
    { id: 'lungodomanda', dove: ['cerca'], sel: '[data-cerca-domande] .voce-lista.ha-lungo', testo: 'Tocca una domanda per risponderle: la risposta resta nascosta finché non scegli. Tieni premuto per vedere subito la risposta o aprire il quiz intero.' },
    { id: 'motoreclaude', dove: ['altro'], sel: '.motore-claude select', testo: 'In Claude il motore AI è il tuo piano. «Automatica» sceglie il livello; con «Manuale» scegli Veloce, Standard o Avanzato e quanti lavori insieme (1–4). Avanzato consuma di più.' },
    { id: 'vecchieschede', dove: ['altro'], sel: '.vecchie-schede', testo: 'Vecchie schede: archiviate non compaiono, ma restano salvate; «Visibili» le riporta. Appunti, mappe, minuti e voti restano sempre.' },
    { id: 'carattere', dove: ['altro'], sel: '.carattere-wind', testo: 'Carattere di Wind, in Altro › Studio e AI: Amichevole, Diretto, Coach, Professore o Ironico. Cambia come parla Wind in chat, lezione, correzioni, quiz e mappe. I paragoni in corsivo non vengono dal libro, fatti e numeri sì.' },
    { id: 'ponte', dove: ['altro'], sel: '[data-ponte], .ponte-esito', testo: 'In Altro › Dati e backup, «Ultimo scambio» dice quanti dati sono arrivati e partiti tra l’app installata e Claude, e quando. Per passarli con un file: in Claude «Porta nella PWA», poi nell’app «Importa backup», «Prendi da Claude».' },
    { id: 'argomento', dove: [], sel: '.rm-sc', testo: 'Un argomento ha quattro livelli: L1 lezione, L2 appunto e flashcard, L3 casi, L4 domande di ragionamento. La spunta dice che il livello è fatto; il pulsante pieno è il prossimo passo. Tieni premuto un materiale per il suo menu.' },
    { id: 'layout', dove: [], sel: '[data-layout].riga', testo: 'Nuovo layout: cinque sezioni in basso (Home, Calendario, Studio, Biblioteca, Wind) e riquadri che si aprono uno dentro l’altro, dal piano al singolo argomento. Vale solo su questo dispositivo. Per tornare indietro: l’ingranaggio in alto, poi «Layout». I dati sono gli stessi.' },
    { id: 'profilo', dove: ['altro'], sel: '.prof-modifica', testo: 'Il profilo di studio (7 tocchi) decide orari, blocchi e pause del piano: lo cambi qui o da «Modifica» nel modulo del piano. Un blocco dura quanto il suo contenuto: niente minuti aggiunti per arrivare a 30.' },
    // U-074 (11/12): modulo leggero ridisegnato, fonti nel menu e scorciatoie su «Leggi»
    { id: 'cqlaltre', dove: [], sel: '.cql-altre', testo: 'Le altre fonti delle domande: file .json, quiz su Drive, un appunto, una domanda scritta a mano o l’AI.' },
    { id: 'lungoleggi', dove: [], sel: '.cql-leggi.ha-lungo', testo: '«Leggi» importa il JSON incollato, o fa i completamenti se è un testo, anche le pagine del libro senza chiave AI. Tieni premuto per i completamenti, un file, Drive o un appunto.' },
    { id: 'lungoesame', dove: ['studio'], sel: '.ha-lungo:has(> .esame-giorni)', testo: 'Tieni premuto un esame per modificarlo, simularlo, vedere le schede da rifare e i progressi o eliminarlo.' },
  ];
  /** Nel layout a rami i suggerimenti sono altri (27/12, N59). */
  const voci = () => typeof TestiRami === 'undefined' ? ELENCO : TestiRami.voci(ELENCO);
  let giaMostrato = false;

  const visti = (): string[] => imp().aiutiVisti || [];
  function segna(id: string): void {
    const i = imp();
    if ((i.aiutiVisti || []).includes(id)) return;
    i.aiutiVisti = [...(i.aiutiVisti || []), id]; Stato.salva(i, true);   // silenzioso: sincronizza senza ridisegnare (il fumetto dopo resta)
  }
  /** L'àncora esiste ed è sullo schermo (sopra la barra in basso; `ovunque`: anche più su o più giù, ci porta `apri`); con `scorri` la fila orizzontale scorre fino a mostrarla. */
  function ancora(a: Aiuto, ovunque = false): HTMLElement | null {
    const el = document.querySelector(a.sel) as HTMLElement | null;
    if (!el || !el.offsetParent) return null;
    if (a.scorri) el.scrollIntoView({ block: 'center', inline: 'nearest' });
    const r = el.getBoundingClientRect(), barra = document.querySelector('.visore') ? null : document.querySelector('.tabbar') as HTMLElement | null, t = barra?.getBoundingClientRect().top || 0;
    // 11/12 notte: nel quiz (.visore, sopra la barra) la barra non copre nulla
    // U-200: da 1280 px la barra è laterale (top 0): prima nessun fumetto trovava posto «sopra la barra», quindi niente tutorial su desktop
    const basso = t > innerHeight / 2 && !a.sel.startsWith('.tabbar') ? t : innerHeight;
    return r.width && (ovunque ? el.checkVisibility?.() !== false : r.top >= 0 && r.bottom <= basso + 1) && r.left >= 0 && r.right <= innerWidth ? el : null;
  }
  let stacca = (): void => { /* niente da staccare */ };
  function chiudi(): void { stacca(); document.querySelectorAll('.aiuto').forEach(x => x.remove()); }

  /** Apre il fumetto di `lista[k]` vicino alla sua àncora; «Avanti» passa al successivo, l'ultimo dice «Ho capito». */
  function apri(lista: [Aiuto, HTMLElement][], k: number, rifai?: (k: number) => void): void {
    chiudi();
    const [a, el] = lista[k], ultimo = k === lista.length - 1;
    // R2 (06/12): l'àncora dentro un visore o un foglio (dialog modale) → il fumetto va lì, fuori sarebbe inerte e sotto
    const app = document.getElementById('app')!, ospite = el.closest('dialog') as HTMLElement | null, cont = ospite || app, z = ospite ? 1 : parseFloat(getComputedStyle(app).zoom) || 1;
    const fine = () => { segna(a.id); if (a.dove.length) giaMostrato = true; chiudi(); };   // 22/12: «mostrato» = chiuso dall'utente; tolto da un ridisegno, dopo() lo riapre
    const fuori = (e: Event) => { if (radice().contains(b) && !b.contains(e.target as Node)) fine(); }, esc = (e: KeyboardEvent) => { if (e.key === 'Escape' && radice().contains(b)) { e.preventDefault(); fine(); } };   // I5: solo se è in cima; il tocco fuori chiude, lo scorrimento no
    const avanti = h('button.btn.piccolo', { type: 'button', onclick: () => { fine(); if (!ultimo) apri(lista, k + 1, rifai); } }, ultimo ? 'Ho capito' : 'Avanti');
    const b = h('div.aiuto', { role: 'dialog', 'aria-modal': 'false', 'aria-label': 'Suggerimento', 'data-aiuto': a.id },
      h('p', null, a.testo), h('div.aiuto-piede', null, lista.length > 1 ? h('span.tenue.piccolo', null, (k + 1) + ' di ' + lista.length) : null, avanti, a.dove.length && !ospite ? h('button.btn-testo', { onclick: () => { fine(); void tour(); } }, 'Tutorial') : null));
    cont.appendChild(b);   // dentro #app: il prossimo disegna() lo toglie da solo
    // 23/12 (5.1): «?» spiega anche ciò che sta sotto il bordo; se il fumetto non ci sta né sopra né sotto (telefono in orizzontale), l'àncora va in alto
    const q = el.getBoundingClientRect(), alto = b.offsetHeight * z + 20;
    if (!ancora(a) || (q.top < alto && q.bottom + alto > innerHeight)) el.scrollIntoView({ block: 'start', inline: 'nearest' });
    // 24/12: non ci sta ancora (testo «Molto grande»): sul lato più ampio, col testo che scorre dentro
    const q2 = el.getBoundingClientRect(), troppo = alto + 8 - Math.max(q2.top, innerHeight - q2.bottom), p = b.firstElementChild as HTMLElement;
    if (troppo > 0) { p.style.overflow = 'auto'; p.style.maxHeight = p.offsetHeight - troppo / zoomDi(p) + 'px'; }
    const metti = () => {
      if (!b.isConnected || !el.isConnected) { stacca(); if (a.dove.includes(UI.scheda)) rifai?.(k); return; }   // 22/12: tolto da un ridisegno, non da te (chiudi() stacca prima)
      const r = el.getBoundingClientRect(), w = b.offsetWidth * z, hh = b.offsetHeight * z;   // 24/12: in #app offsetWidth è senza l'ingrandimento del testo
      const sotto = r.bottom + 12 + hh < innerHeight - 8, x = Math.max(8, Math.min(innerWidth - w - 8, r.left + r.width / 2 - w / 2));
      b.classList.toggle('sotto', sotto); b.classList.toggle('sopra', !sotto);
      b.style.left = x / z + 'px'; b.style.top = Math.max(8, sotto ? r.bottom + 12 : r.top - hh - 12) / z + 'px';   // 21/12: un fumetto alto non esce mai dal bordo in alto
      b.style.setProperty('--freccia', Math.max(16, Math.min(w - 16, r.left + r.width / 2 - x)) / z + 'px');
    };
    metti();
    // intervento 3 (06/12): il fumetto segue l'àncora se il contenuto si sposta dopo (caricamenti asincroni, scorrimento, rotazione)
    const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(metti) : null;
    for (let x: HTMLElement | null = el.parentElement; ro && x && x !== cont.parentElement; x = x.parentElement) ro.observe(x);   // main ha altezza fissa e scorre: cresce la .pagina dentro
    addEventListener('resize', metti); addEventListener('scroll', metti, true);
    stacca = () => { document.removeEventListener('keydown', esc, true); document.removeEventListener('click', fuori, true); el.removeEventListener('pointerdown', fine); if (ro) ro.disconnect(); removeEventListener('resize', metti); removeEventListener('scroll', metti, true); stacca = () => { /* già staccato */ }; };
    document.addEventListener('keydown', esc, true); document.addEventListener('click', fuori, true); el.addEventListener('pointerdown', fine, { passive: true });   // usare il pulsante vale come «ho capito»
  }

  /** 16/12 notte (richiesta dell'utente, regola «mascotte aggiornata» in AGENTS.md): le novità dell'app, dalla più nuova, con le voci di ELENCO
   *  che le spiegano. Wind le legge nella guida (con la chiave) e in `novita()` (senza). Il cricchetto test/mascotte_novita.py vuole una riga
   *  per ogni voce nuova di ELENCO: così a ogni intervento la mascotte sa cosa è cambiato.
   *  19/12 (scelta dell'utente): qui restano solo le 12 più nuove, le sole che l'app usa; aggiungendo la 13ª la più vecchia passa in
   *  test/novita_archivio.json (fuori dall'app, letto dal cricchetto), così aiuti.js non cresce. */
  const NOVITA: [string, string, string[]][] = [
    ['2027-01-02', 'Quiz e simulazioni: se tocchi due volte «Vedi il risultato» il punteggio resta salvato. Per toglierlo premi «Annulla»: toccare l’avviso lo chiude.', ['avvisi']],
    ['2027-01-03', '«Ricalcola» tiene il taglio dei ripassi che il piano ha già (per esempio «Senza ripassi»): per toglierlo, toccalo.', ['paigradini', 'ricalcola']],
    ['2027-01-03', '«Ricalcola»: «La giornata di domani» conta solo lo studio, non più il tempo di riserva.', ['ricalcola']],
    ['2027-01-03', 'Dopo molti errori nei quiz il piano non si alleggerisce più da solo con la «Personalizzata» o l’esame entro 14 giorni: ti avvisa.', ['paiavanzate']],
    ['2027-01-03', '«Ricalcola» tiene il taglio dei ripassi che il piano ha già (come «Senza ripassi»): per toglierlo, toccalo.', ['paigradini', 'ricalcola']],
    ['2027-01-03', '«Ricalcola»: «La giornata di domani» conta solo lo studio, non la riserva.', ['ricalcola']],
    ['2027-01-02', 'Scegli tu gli argomenti: se i piani hanno ripassi diversi, ognuno parte coi suoi. Nel menu «Ripassi» puoi sceglierne uno per tutti.', ['sceglitu']],
    ['2027-01-02', 'Argomento: L3 mostra tutte le domande del quiz tranne quelle di L4. Prima, nei quiz importati, alcune mancavano: L3 può quindi riaprirsi.', ['argomento']],
    ['2027-01-01', 'Quiz dal piano: ogni argomento riceve le domande che gli servono, senza limite di tempo. Per il limite di prima scegli «In base al tempo».', ['giornata', 'giornatascelta']],
    ['2027-01-01', '«Prepara la giornata»: scegli più materie insieme e le prepari in una volta sola. Se un libro non si scarica, le altre materie vanno avanti.', ['giornata', 'giornatascelta']],
    ['2027-01-01', 'Coda dei quiz: «Ferma» ferma tutte le materie e le domande già pronte restano. Nel layout nuovo vedi tutti gli argomenti: toccane uno per farlo prima, metterlo in pausa o toglierlo.', ['codaquiz', 'giornata']],
    ['2027-01-01', 'Layout nuovo: «Inizia» parte dallo stesso passo che vedi nell’argomento, quando si può fare. Se manca la lezione, prima propone quella.', ['argomento']],
    ['2027-01-01', 'Formule: nelle lezioni, nei quiz e nelle flashcard pedici e apici si vedono come sul libro (V con la A in basso, x²); se copi il testo restano giuste: 10^6, non 106.', ['lezione', 'quiztipi', 'cartevoto']],
    ['2027-01-01', '«Ricalcola»: con i tagli restano più simulazioni e revisioni. Nella tendina «Simulazioni e revisioni» leggi quali sono più corte o senza posto.', ['ricalcola']],
    ['2027-01-01', 'Appunto diviso in due versioni: il primo ripasso fatto su un altro dispositivo ora conta subito.', ['apcomandi']],
  ];
  const novita = () => NOVITA.map(([d, t]) => '- ' + d.slice(8, 10) + '/' + d.slice(5, 7) + ': ' + t).join('\n');
  return {
    ELENCO, NOVITA, novita, voci,
    /** 14/12: la guida dell'app in una riga per voce, il «cervello» della mascotte (system della chat, stabile per la cache dei prompt). */
    guida: () => voci().map(a => '- [' + a.dove.join('/') + '] ' + a.testo).join('\n') + '\n\nNOVITÀ (dalla più nuova; usale se chiede cosa c\'è di nuovo):\n' + novita(),
    /** 14/12: la voce con più parole in comune con la domanda (la mascotte senza chiave AI); '' se nessuna. */
    simile(f: string): string {
      const p = norm(f).split(/\W+/).filter(x => x.length > 3), m = voci().map(a => ({ a, s: p.filter(x => norm(a.testo).includes(x)).length })).sort((x, y) => y.s - x.s)[0];
      return m && m.s ? m.a.testo : '';
    },
    /** Dopo ogni disegno di Oggi o Studio: al massimo un aiuto non ancora visto per visita della schermata.
     *  `nuova` = disegno di una schermata appena aperta (non un ridisegno della stessa); un timer di una schermata già lasciata non mostra nulla. */
    dopo(s: Scheda, nuova: boolean): void {
      if (nuova) giaMostrato = false;
      // Voce (1) 20/12: con la memoria vuota gli aiuti già visti arrivano con la prima sync dell'avvio; prima di lei ogni fumetto sarebbe un doppione
      if (!Drive.primaFatta) { void Drive.primaSync().then(() => { if (UI.scheda === s) Aiuti.dopo(s, false); }); return; }
      if (Dominio.serveBenvenuto() || s !== UI.scheda || giaMostrato || document.querySelector('.aiuto, .foglio, .lungo-sfondo, .tour')) return;
      const v = visti(); if (typeof TestiRami !== 'undefined' && TestiRami.dato(s, v)) return;
      for (const a of voci()) if (a.dove.includes(s) && !v.includes(a.id)) { const el = ancora(a); if (el) { apri([[a, el]], 0); return; } }
    },
    /** Fuori da Oggi e Studio (es. il quiz): l'aiuto `id` al primo uso; `sempre` = rivisto a richiesta («Come si usa»). */
    uno(id: string, sempre = false): void {
      const a = voci().find(x => x.id === id), el = a && ancora(a);
      if (!a || (!sempre && visti().includes(id))) return;
      if (!sempre && !Drive.primaFatta) { void Drive.primaSync().then(() => { if (el?.isConnected) Aiuti.uno(id); }); return; }   // voce (1): come dopo()
      // 12/12: se è aperto l'aiuto della schermata sotto (es. Oggi sotto il quiz) si riprova quando si chiude, finché l'ancora è sulla pagina;
      // prima si saltava e il tutorial del primo uso andava perso (perche_quiz rosso sulla CI quando il primo aiuto si chiudeva dopo 700 ms).
      // Con aperto un altro aiuto «uno» (dove vuoto) resta uno per visita: il secondo al giro dopo, come prima.
      let aperto = document.querySelector<HTMLElement>('.aiuto');
      // 31/12 (u188): coperto da un foglio non si tocca e bloccava quello del foglio: lascia il posto senza risultare visto, e torna un'altra volta
      if (aperto && el && !radice().contains(aperto) && radice().contains(el)) { chiudi(); aperto = null; }
      if (aperto) { if (el && ELENCO.find(x => x.id === aperto.dataset.aiuto)?.dove.length) setTimeout(() => el.isConnected && Aiuti.uno(id, sempre), 800); return; }
      if (el) apri([[a, el]], 0); else if (sempre) avviso(a.testo, 8000);
    },
    /** «?»: tutti gli aiuti della schermata (visti o no), uno dopo l'altro. */
    mostra(k = 0): void {
      const lista = voci().filter(a => a.dove.includes(UI.scheda)).map(a => [a, ancora(a, true)] as [Aiuto, HTMLElement | null]).filter((x): x is [Aiuto, HTMLElement] => !!x[1]);
      if (lista[k]) { giaMostrato = true; apri(lista, k, Aiuti.mostra); } else if (!k) avviso('Qui non ci sono suggerimenti.', 6000, tour, [{ testo: 'Tutorial', fn: tour }]);
    },
  };
})();
