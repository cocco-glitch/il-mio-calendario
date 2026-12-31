// ---------- Tutte le funzioni dell'app, coi loro nomi ----------
// FG: i fogli in fondo ai rami. chiave: [titolo, 'Voce~spiegazione|Voce|!Voce pericolosa']
const FG = {
  date: ['Date ed esami', 'Primo appello~30 novembre, fra 18 giorni|Secondo appello~Da aggiungere|Aggiungi esame o appello'],
  esito: ['Com’è andato', 'Rispondi a 5 domande~Dopo l’esame|Scrivi il voto~Anche giorni dopo'],
  modoesame: ['Modalità esame', 'Ultimi 3 giorni~Niente carte nuove, solo ripasso|Spenta'],
  ore: ['Ore e giorni', 'Ore al giorno~3|Giorni liberi~Domenica|Orari, blocchi e pause~Il tuo profilo di studio|Carico dei giorni~Quanto pesa ogni giorno'],
  ricalcola: ['Ricalcola', 'Ripianifica~Sposta solo quello che è rimasto indietro|Rifai da oggi~Prima vedi che cosa cambia|Se le ore non bastano~Che cosa togliere per primo'],
  nuovopiano: ['Nuovo piano', 'Da un libro o dal suo indice|Dal programma d’esame~PDF, foto, testo o Word|Dalle schede dei corsi|Aggiungi un’altra materia|Riprendi la bozza|Avanzate~Intensità, orari, AI'],
  elimina: ['Nascondi o elimina', 'Rinomina|Nascondi|!Elimina il piano~Appunti, quiz e carte restano'],
  programma: ['Programma d’esame', 'Preparazione~9 argomenti coperti su 23|Che cosa manca|Materia della preparazione~Tutte|Aggiorna riepilogo'],
  memoria: ['Memoria', 'Quanto ricordi~82 su 100|Tempo di studio~6 ore questa settimana|Giorni di fila~4|Schede fatte~31'],
  padron: ['Padronanza', 'Per concetto~Dal più debole|Punti deboli per tipo di domanda~Calcoli, 4 errori su 9|Statistiche'],
  comefare: ['Come farlo', 'Per livello|Solo domande nuove|Solo sbagliate|A tempo~Come all’esame|Ascolta le domande'],
rivedere: ['Da rivedere', 'La domanda e la risposta giusta|Perché ho sbagliato~Con la pagina del libro|Punto debole~Per tipo di domanda|Segnala una domanda'],
  consolida: ['Consolida', 'Lascia decidere all’app|Flashcard mirate~Una per errore|Blocco note~Le correzioni sono già scritte|Tutti e due|Altri appunti~Liberi, guidati, concetti, errori, formule'],
  rifai: ['Rifai o cambia', 'Rifai tutto|Numeri nuovi~Negli esercizi di calcolo|Nuova combinazione~Dopo una simulazione'],
  domande: ['Domande', 'Aggiungi una domanda|Rimetti le domande nascoste|Esporta~Errori, illusioni, difficili'],
  lettore: ['Dentro il libro', 'Spostati~Avanti, indietro, vai a pagina, indice|Cerca nel PDF|Guarda meglio~Ingrandisci, schermo intero|Leggi la scansione~Riconosce il testo della pagina|Crea da qui~Lezione, quiz su più pagine, flashcard|Chiedi a Wind~Scrivi o detta'],
  lezioneuna: ['Dentro la lezione', 'Ascolta~Pausa, velocità, paragrafo prima e dopo|Livello~Semplice, medio, dettagliato|Chiedi a Wind~La risposta va negli appunti o in una carta|Pagine e figure~Apri il libro, ingrandisci|Verifica~Rispondi, o fattelo rispiegare|C’è un errore?~Wind ricontrolla sul libro|Alla fine~Errori da riprendere, richiamo a libro chiuso'],
  quizfile: ['Gestisci il quiz', 'Modifica le domande|Esporta|Rinomina|!Elimina il quiz'],
  carteuna: ['Gestisci le carte', 'Vedi e modifica|Scrivi una carta|Importa|Condividi o esporta|!Elimina il mazzo'],
  mieiquiz: ['I miei quiz', 'Creati nell’app|Importati|Sposta quiz importati~Dentro un argomento|Domande in preparazione'],
  mazzi: ['Tutti i mazzi', 'Biologia~48 carte|Chimica~12 carte|Nuovo mazzo|Importa carte|Condividi o esporta|Carte sostituite~Rimettile|Mazzi senza piano'],
  misura: ['Ripasso su misura', 'Materia~Tutte|Quante carte~20|Soglia «da rifare»~70 su 100'],
  appunti: ['Appunti e mappe', 'Cerca negli appunti|Tutti gli appunti|Tutte le mappe|Nuovo appunto~A tastiera o a mano|Nuova mappa|Importa~Word, PDF, foto|Seleziona~Sposta o elimina più appunti'],
  appuntouno: ['Altro sull’appunto', 'Copri e ricorda|Fai domande con l’AI|Registra la lezione|Scegli un modello~Cornell, esercizio, formula|Esporta|!Elimina l’appunto'],
  mappauna: ['La mappa', 'Apri|Ricostruisci~Riempi i concetti che mancano|Falla rivedere a Wind|Sposta in un appunto'],
  lezioni: ['Lezioni', 'La concentrazione~Da cominciare|Le membrane~Fatta stamattina|Domande riprese~3 da rifare'],
  avanz: ['Avanzate e importazioni', 'Centro di creazione~Tutte le opzioni|Domande nuove con l’AI|Scrivi una domanda a mano|Importa un file~Pacchetto .imcpack, .json, da Drive|Nuovo corso a schede'],
  archivio: ['Archivio', 'Corsi a schede~Il vecchio sistema per passi|Solo prioritarie|Segna fatta~Con il punteggio|Prova a freddo~Prima di studiare|Errori e cose da rivedere|Scarica i PDF del libro|Nuovo corso'],
  prepara: ['Prepara la giornata', 'Quiz e carte di oggi|Quiz e carte di domani|Scegli gli argomenti'],
  indice: ['Indice', 'Apri un argomento|Estrai l’indice|Correggi una voce|Ripara errori|Leggi le scansioni~Riconosce il testo delle foto'],
  mappalibro: ['Mappa del libro', 'Apri la mappa|Aggiungi i tuoi concetti|Vai alla pagina di un concetto'],
  dalibro: ['Crea da questo libro', 'Quiz|Flashcard|Piano di studio|Lezione'],
  gestlibro: ['Gestisci il libro', 'Aggiungi ai preferiti|Sposta in un’altra cartella|Seleziona più libri|Prepara per Claude~Così Wind risponde meglio|Panoramica|Dettagli tecnici|!Metti nel cestino'],
  gestcart: ['Gestisci la cartella', 'Rinomina|Colore|Nuova cartella dentro|!Elimina la cartella~I libri restano'],
  tutti: ['Tutti i libri', 'Biologia di base|Diapositive sulla cellula|Chimica generale|Fisica 1'], recenti: ['Recenti', 'Biologia di base~Pagina 112, stamattina|Chimica generale~Pagina 40, ieri'], preferiti: ['Preferiti', 'Biologia di base'], cestino: ['Cestino', 'Appunti vecchi.pdf~Rimetti|!Svuota il cestino'],
  tuowind: ['Il tuo Wind', 'Aspetto~Stile, colori e accessori|Espressione e movimento|Carattere~Amichevole, diretto, coach, professore, ironico|Voce~La migliore del telefono|Dove compare~Libro, quiz e lezione'],
  chatvecchie: ['Tutte le chat', 'Le membrane~Oggi|Come organizzo il ripasso~Ieri|Cerca nelle chat'],
  // ingranaggio
  novita: ['Novità', 'Che cosa è cambiato~Le ultime 12 novità|Rivedi il giro dell’app'],
  livello: ['Livello di studio', 'Medie e biennio|Superiori e maturità|Università|Tipo di ogni materia'], soglie: ['Ripassi e soglie', 'Ripassi al giorno~20 minuti|Soglia «da rifare»~70 su 100|Avviso sulle domande sbagliate~Dalla terza volta|Ordine nel quiz~Prima le sbagliate'], metodi: ['Metodi di studio', 'Scegli i metodi|Durata dei blocchi'], profilo: ['Profilo di studio', 'Compila~7 tocchi|Orari e pause'], vecchie: ['Vecchie schede', 'Archiviate|Visibili'],
  claude: ['Claude', 'Incolla la chiave|Prova la chiave|Modello~Veloce, standard, avanzato|!Elimina la chiave'], gemini: ['Gemini', 'Incolla la chiave|Prova la chiave|!Elimina la chiave'], groq: ['Groq', 'Incolla la chiave|Prova la chiave|!Elimina la chiave'], spesa: ['Spesa', 'Tetto al giorno~0,50 dollari|Speso oggi~Niente'], aiav: ['Avanzate', 'Spiegazioni con l’AI|Modifica avanzata~JSON|Nuova sezione Studio~In prova'],
  colore: ['Colore', 'Petrolio|Altri colori'], suoni: ['Suoni e voce', 'Suoni~Attivi|Voce'], barraset: ['Barra e vista iniziale', 'Voci della barra|Schermata di apertura~Home'],
  avvisi: ['Avvisi', 'Notifiche sul telefono|Prova un avviso|Quando avvisare'], categorie: ['Categorie', 'Studio|Personale|Salute|Università|Nuova categoria'], gcal: ['Google Calendar', 'Copia gli impegni su Google Calendar'], ics: ['File .ics', 'Importa .ics|Esporta .ics|Esporta il piano'],
  drive: ['Google Drive', 'Collega Google Drive|Aggiorna adesso~Ultimo scambio stamattina|Carica le registrazioni audio|Prendi da Claude'], copie: ['Copie di sicurezza', 'Copie automatiche~Una al giorno|Rimetti una copia|Esporta backup|Importa backup'], dispositivi: ['Dispositivi', 'Scollega un dispositivo|Telefono perso~Nasconde i dati dopo 14 giorni|Chiedi protezione'], problemi: ['Problemi tecnici', 'Elenco dei problemi|Dati messi da parte~Rimettili|Spazio occupato'], cancella: ['Cancella i dati', '!Cancella i dati da questo dispositivo~Prima ti chiede conferma']
};
// COP: ogni funzione di 01-mappa-comandi.md → [percorso, foglio o azione, testo che si deve vedere]. La prova ci arriva solo toccando.
const COP = {
  cerca: ['cerca', '', 'Scrivi almeno due lettere'], nuovo: ['home', 'nuovo', 'Evento'], rapido: ['home', 'nuovo', 'Nuovo'], aiuto: ['impostazioni', 'aiuto', 'Come si usa'], promem: ['cal/dafare', '', 'Senza data'], giornoage: ['cal>cal/mese>cal/agenda', '', 'Agenda'],
  progressi: ['studio/piano/prog', 'ap:memoria', 'Giorni di fila'], errori: ['studio/ripassa/darifare', '', 'Rifai tutte'], ritardo: ['home', '', 'Rimaste indietro'], piani: ['studio/piano/gest', 'ap:elimina', 'Elimina il piano'], syllabus: ['studio/piano/prog', 'ap:programma', 'Materia della preparazione'], giornata: ['home/g12', 'dormito', 'Come hai dormito'],
  altriq: ['studio/crea', 'ap:avanz', 'Centro di creazione'], schede: ['studio/materiali', 'ap:archivio', 'Corsi a schede'], home: ['home', '', 'Adesso'], sessione: ['home', 'altro-t', 'Solo consolidare'], timer: ['home', 'altro-t', 'Timer'], esame: ['home', '', '18 giorni'], simul: ['home/esame', '', 'simulazione'], ripassi: ['studio/ripassa', '', 'carte'],
  cal: ['cal', '', 'Mese'], naviga: ['cal/mese', 'data', 'Vai a una data'], sposta: ['home/conc', 'sposta1:conc', 'Domani'], studio: ['studio', '', 'Il tuo piano'], voce: ['home/conc', '', 'Segna fatto'], crea: ['studio/crea', '', 'Mappa'], carte: ['studio/ripassa', 'ap:mazzi', 'Nuovo mazzo'], materiali: ['studio/materiali', '', 'Lezioni'], appunti: ['studio/materiali', 'ap:appunti', 'Cerca negli appunti'], quizavvia: ['home/conc/quiz', '', 'Crea il quiz'],
  bib: ['biblioteca', 'aggiungi', 'Da Google Drive'], bibviste: ['biblioteca/elenchi', 'ap:cestino', 'Svuota'], libro: ['biblioteca/cbio/l1', 'ap:gestlibro', 'Aggiungi ai preferiti'], wind: ['wind', '', 'Detta'], imp: ['impostazioni', '', 'Dati e copie'], aspetto: ['impostazioni/aspetto', 'ap:colore', 'Petrolio'], studioai: ['impostazioni/iai', 'ap:claude', 'Incolla la chiave'], calnot: ['impostazioni/ical', 'ap:categorie', 'Nuova categoria'], dati: ['impostazioni/idati', 'ap:copie', 'Importa backup'],
  // funzioni nominate solo dalla guida dell'app
  'guida: prepara la giornata': ['home/g12', 'ap:prepara', 'domani'], 'guida: modalità esame': ['home/esame', 'ap:modoesame', 'Ultimi 3 giorni'], 'guida: com’è andato': ['home/esame', 'ap:esito', 'voto'], 'guida: ripara indice e scansioni': ['biblioteca/cbio/l1', 'ap:indice', 'Ripara errori'], 'guida: mappa del libro': ['biblioteca/cbio/l1', 'ap:mappalibro', 'concetti'], 'guida: carte sostituite': ['studio/ripassa', 'ap:mazzi', 'Carte sostituite'], 'guida: carico dei giorni': ['studio/piano/gest', 'ap:ore', 'Carico'], 'guida: ore che non bastano': ['studio/piano/gest', 'ap:ricalcola', 'non bastano'], 'guida: dispositivi': ['impostazioni/idati', 'ap:dispositivi', '14 giorni'], 'guida: il tuo Wind': ['wind', 'ap:tuowind', 'Carattere'], 'guida: registra la lezione': ['home/conc/app', 'ap:appuntouno', 'Registra'], 'guida: ricostruisci la mappa': ['home/conc/app', 'ap:mappauna', 'Ricostruisci'], 'guida: novità': ['impostazioni', 'ap:novita', 'novità'],
  // dentro il lettore, la lezione e la fine del quiz: 09-dentro-lettore-lezione-quiz.md
  'dentro: lettore PDF': ['biblioteca/cbio/l1', 'ap:lettore', 'Cerca nel PDF'], 'dentro: lezione': ['home/g12/membrane/lez', 'ap:lezioneuna', 'Semplice, medio'], 'dentro: fine quiz': ['home/g12/membrane/quiz/esito', '', 'Consolida']
};
