// 07-aiuti.ts — redesign blocco 5 (27/11/2026): aiuti contestuali, nel chunk aiuti.js (fuori da app.js).
// In aggiunta alla demo facoltativa, un fumetto al primo uso, ancorato al pulsante,
// al massimo uno per visita di una schermata, e «?» nella testata per rivederli. I visti stanno in imp().aiutiVisti: le impostazioni
// sono un record dell'account sincronizzato su Drive, quindi un aiuto chiuso sul telefono non torna sul PC.
// Nei test automatici (navigator.webdriver) app.js non carica il chunk da solo, così i fumetti non coprono i pulsanti degli altri E2E
// e il download non sposta i loro tempi; test/aiuti.py lo accende con window.__aiutiAuto. Il «?» lo carica sempre.

interface Aiuto { id: string; dove: Scheda[]; sel: string; testo: string; scorri?: boolean }

const Aiuti = (() => {
  const tour = () => Dominio.tutorial();
  const ELENCO: Aiuto[] = [
    { id: 'mascotte', dove: [], sel: '.masc-tasto', testo: 'Wind sta nel libro aperto, nel quiz e nella lezione. Toccalo per la chat, col microfono detti. Tieni premuto per le scorciatoie: lezione, quiz su più pagine e flashcard.' },
    { id: 'lezione', dove: ['studio'], sel: '.lz-entra', testo: 'Wind spiega e fa domande. Tocca per iniziare o riprendere la lezione. Tieni premuto per livello, ascolto e riavvio. Tocca una figura per vederla grande.' },
    { id: 'adesso', dove: ['oggi'], sel: '.adesso .btn.studia-ora', testo: 'Tocca per iniziare. Tieni premuto per flashcard, errori o simulazione.' },
    { id: 'oggipiega', dove: ['oggi'], sel: '.og-piega > summary', testo: 'Sotto «Adesso» tocca i titoli per aprire i riquadri. In alto trovi esami, ripassi e studio.' },
    { id: 'pianoazioni', dove: ['studio', 'oggi', 'cal'], sel: '.st-azioni', testo: 'Le azioni dello step sono qui, o tieni premuto. Nel piano AI in testa c’è il passo del livello: prova a freddo e lezione, mappa e carte, quiz. Se il piano è nato dal gradino 2 in su, solo lezione e quiz.' +
      'Un argomento di poche pagine fa tutti i livelli in una sessione (L1–L4): il suo menu ha la mappa e il quiz di tutti i livelli.' },
    { id: 'progpiega', dove: ['studio'], sel: '.pr-piega > summary', testo: 'In alto trovi giorni di fila, minuti degli ultimi 7 giorni e schede fatte. Tocca i titoli per i dettagli.' },
    { id: 'bibleggi', dove: ['biblioteca'], sel: '.bib-leggi', testo: '«Leggi» riprende il PDF. Nel ⋯ trovi indice, ricerca e OCR. Per le figure in Claude apri il PDF nella PWA con Drive collegato.' },
    { id: 'bibestrai', dove: ['biblioteca'], sel: '.bib-estrai', testo: 'Estrai l’indice una volta qui: i quiz e i piani lo trovano già pronto. Se l’indice del PDF non si legge, uso i suoi segnalibri.' },
    { id: 'bibargomenti', dove: ['biblioteca'], sel: '.bib-indice-menu', testo: 'Tocca un argomento per aprirlo nel lettore; le voci ⚠ si toccano per correggere la pagina. Nel ⋯: solo da controllare, correggi una pagina, estrai di nuovo.' },
    { id: 'bibripara', dove: ['biblioteca'], sel: '.bib-ripara', testo: 'Ripara errori controlla solo le voci ⚠: cerca ogni argomento nelle pagine del libro e propone la pagina giusta. Spunta e tocca «Applica»; «Annulla» rimette com’era.' },
    { id: 'bibclaude', dove: ['biblioteca'], sel: '[data-prepara-claude]', testo: '«Prepara per Claude» copia il libro su Drive e ne salva il testo: in Claude giornata, quiz e lettore lo leggono anche oltre i 10 MB. Fallo una volta per libro, nella PWA; un secondo tocco non rilegge il PDF. «I miei dati» elenca i libri da preparare.' },
    { id: 'mappalibro', dove: ['biblioteca'], sel: '[data-bib="mappa"]', testo: 'La mappa nasce dall’indice: sotto i titoli scrivi tu i concetti. Tieni premuto per ricostruirla a memoria, farla dai concetti dei quiz o vuota.' },
    { id: 'mappapagina', dove: [], sel: '.mp-nodo button.linguetta', testo: 'Tocca la linguetta gialla e il libro si apre a quella pagina. Il bordo colorato dice come vanno i quiz lì (legenda in basso).' },
    { id: 'mapparevisione', dove: [], sel: '.mr-voto', testo: 'Voto di prova dai giudizi di Wind. Tocca il concetto per trovarlo, la linguetta per la pagina. Accetta corregge, Scarta lascia com’è. Il tratto a sinistra indica le note aperte.' },
    { id: 'mapparicostruisci', dove: [], sel: '.mp-buco', testo: 'Tocca un «?» e scrivi il concetto che manca. «Controlla» corregge: un refuso vale giusto, i sbagliati vanno nel ripasso.' },
    { id: 'mappe', dove: [], sel: '.mp-tela .mp-radice', testo: 'Tocca un rettangolo per scriverci; + aggiunge un ramo, la freccia lo apre o chiude. Tieni premuto per far correggere a Wind, aggiungere accanto, scrivere il legame, collegare o eliminare. Revisione nel ⋯. Due dita per lo zoom; il tasto in basso rimette in vista.' },
    { id: 'apcomandi', dove: ['appunti'], sel: '.ap-comandi .tendina-btn', testo: 'Scrivi «domanda :: risposta» o {{parola}} in un appunto: diventa una flashcard. Un titolo col numero dello step lo collega al piano. Importa e Seleziona sono in questo menu.' },
    { id: 'mappelista', dove: ['appunti'], sel: '.mp-tessera.ha-lungo', testo: 'Le tue mappe concettuali stanno qui, prima degli appunti. Tieni premuta una mappa per riportarla in un appunto o eliminarla.' },
    { id: 'mappasposta', dove: [], sel: '.appunto-anteprima .mp-blocco.ha-lungo', testo: 'Tocca la mappa per aprirla. Tieni premuto e scegli Sposta: si richiude nel primo rettangolo e vibra; trascinala su o giù, il testo le fa posto.' },
    { id: 'mappamano', dove: [], sel: '.mano-mappa.ha-lungo', testo: 'La mappa ha la sua fascia, senza scrittura. Tieni premuto e scegli Sposta: si richiude e vibra; lasciala fra due righe e la scrittura sotto scende o risale intera. Si collega dal ⋯ › Inserisci.' },
    { id: 'ascolta', dove: [], sel: '[data-az="ascolta"]', testo: 'Ascolta legge quiz, flashcard e lezione con una voce sola, la migliore del dispositivo. Tieni premuto per sceglierne un’altra o la velocità, che acceso compare sul 🔊; anche in Altro › Aspetto.' },
    { id: 'bibviste', dove: ['biblioteca'], sel: '.bv-viste', testo: 'Tocca il titolo per cambiare vista: recenti, preferiti, Drive, cartelle e cestino sono qui.' },
    { id: 'apstrumenti', dove: [], sel: '.appunto-barra .tendina-btn', testo: 'Domande con l’AI, lezione audio e gli altri strumenti di scrittura sono in questo menu.' },
    { id: 'manobarra', dove: [], sel: '.mano-barra > .tendina-btn', testo: 'Barra su una riga: ritocca penna, evidenziatore o gomma per tipo e spessore, il cerchio per i colori. ⋯: Foglio, Inserisci e Dito. ▴ lascia solo lo strumento attivo con annulla e ripeti.' },
    { id: 'manopenna', dove: [], sel: '.mano-attrezzi [aria-label^="Penna"]', testo: 'Tieni premuto la penna: il dito scrive o scorre, tipo e spessore. Anche in fondo al ⋯.' },
    { id: 'persgruppi', dove: ['altro'], sel: '.pers-gruppo > summary', testo: 'Personalizza è diviso in gruppi: tocca un titolo per aprirlo. Resta aperto mentre cambi le impostazioni.' },
    { id: 'setpiega', dove: [], sel: '.set-piega > summary', testo: 'Le impostazioni che si cambiano di rado sono chiuse qui: tocca il titolo per aprirle.' },
    { id: 'setcat', dove: [], sel: '.cat-voce', testo: 'Tocca per rinominare, colorare, nascondere o eliminare una categoria.' },
    { id: 'barra', dove: ['oggi'], sel: '.tabbar button[aria-current="page"]', testo: 'Tieni premuta una sezione della barra per aprire le sue scorciatoie.' },
    { id: 'claude-legge', dove: ['oggi'], sel: 'input.rapido', testo: 'Scrivi un promemoria o un evento come lo diresti. Con Claude lo legge lui; se la lettura veloce capisce un altro giorno o ora, scegli tu. Senza rete vale la lettura veloce.' },
    { id: 'modoesame', dove: ['oggi'], sel: '.oggi-modo .btn-testo', testo: '«Mostra tutto» spegne la Modalità esame e riporta in Oggi tutti i riquadri. La riaccendi da Altro › Aspetto.' },
    { id: 'ripianifica', dove: ['oggi', 'studio'], sel: '.ripianifica', testo: 'Ripianifica sposta gli step rimasti indietro nei prossimi giorni liberi del piano.' },
    { id: 'ritorno', dove: ['studio'], sel: '.testata .indietro', testo: 'In alto a sinistra trovi sempre dove sei e la strada per tornare. Funziona anche il tasto Indietro del telefono.' },
    { id: 'step', dove: ['studio'], sel: '.studio-altro', testo: 'In Altro trovi schede, esami, syllabus e quiz. In fondo cambi step o crei un corso.' },
    { id: 'quizstrumenti', dove: [], sel: '.qz-menu', testo: '«Strumenti» (⋯) apre gli altri comandi in 4 gruppi: Domanda (segna, evidenzia, segnala), Rivedi, Fonti (libro, pagina) e Vista (schermo pulito, lettura). Resta come lo lasci.' },
    { id: 'perche', dove: [], sel: '[data-ai="perche"]', scorri: true, testo: 'Perché ho sbagliato: l’errore spiegato dalla frase del libro, anche senza AI.' },
    { id: 'copie', dove: [], sel: '.copie-btn', testo: 'Una copia dei dati al giorno resta su questo dispositivo, anche senza Drive: da qui la rimetti.' },
    { id: 'quizfoto', dove: [], sel: '.qz-pag-b', scorri: true, testo: 'Dopo la risposta: il pezzo di pagina del libro con la frase citata evidenziata. Toccalo per aprirla nel pannello Libro; una figura si apre grande.' },
    { id: 'giornata', dove: ['studio', 'biblioteca'], sel: '[aria-label="Prepara la giornata"]', testo: '«Prepara la giornata» genera insieme i quiz e le flashcard delle giornate o degli argomenti che scegli. Tieni premuto per oggi, domani o tutto il piano.' },
    { id: 'giornatascelta', dove: [], sel: '[data-apri]', testo: 'La casella della giornata la sceglie tutta; la freccia apre i suoi argomenti, da scegliere uno per uno. Puoi prendere una giornata e metà di un’altra.' },
    { id: 'pianoaltro', dove: ['studio'], sel: '[aria-label="Altre azioni del piano"]', testo: 'Gestisci apre le azioni del piano. Elimina il piano conserva schede e punteggi. Tieni premuto Prepara la giornata per scegliere i giorni.' },
    { id: 'crea', dove: ['studio'], sel: '.crea-btn', testo: 'Con «Crea» fai quiz, flashcard e appunti: scegli cosa e da dove (piano, libro o argomento), al resto penso io.', scorri: true },
    { id: 'studioaltro', dove: [], sel: '.titolo-step', testo: 'Cambia schede da Altro.' },
    { id: 'codarivedere', dove: [], sel: '.coda-scritte > summary', testo: 'Dopo 3 giri a vuoto «Elimina tutte» toglie in un tocco le domande rimaste in coda. Per scriverne o eliminarne una sola, apri questa riga.' },
    { id: 'chiaviai', dove: [], sel: '[data-guida-chiavi] > summary', scorri: true, testo: 'Qui sotto c\'è la riga della chiave Claude: «Incolla chiave», «Salva» e «Prova», come in Altro › Studio e AI. Le chiavi gratuite sono nella riga «Chiavi gratuite», chiusa.' },
    { id: 'evaltri', dove: [], sel: '.ev-altri > summary', testo: 'Ripetizione, luogo, avvisi, checklist, note e allegati sono in questa riga: toccala per aprirli.' },
    { id: 'restringi', dove: [], sel: '.studia-restringi > summary', testo: 'Materia, step, concetto e metodi sono piegati in «Restringi»: aprilo per studiare solo una parte. Senza scelte la sessione attinge a tutto il piano.' },
    // 156 (17/12): Crea piano con più materie, file del programma, bozza e scala dei gradini (anche in Ricalcola)
    { id: 'paigradini', dove: [], sel: '.pai-gradino.consigliato', testo: 'Le ore non bastano: scegli un gradino. Ognuno toglie qualcosa in più (mappe e carte, ripassi, le unità meno importanti) e dice quante ore servono e quante ne hai. Il consigliato è il primo che ci sta. Lo stesso in Ricalcola e in «Ore e livello»; dal ⋯ del piano «Gradino N» lo cambia.' },
    { id: 'paimaterie', dove: [], sel: '.pai-piu', testo: 'Più materie con lo stesso esame: «Aggiungi un’altra materia». Ognuna ha libro e programma suoi; ore e giornata si dividono secondo quanto serve a ciascuna, a ogni gradino. Nasce un piano per materia.' },
    { id: 'richiamo-lezione', dove: [], sel: '[aria-label^="Azioni: "]', testo: 'Lezioni del piano da 20 minuti in su: gli ultimi 4 minuti sono per il richiamo. Dal ⋯ della lezione (o tenendola premuta), «Richiamo»: libro chiuso, scrivi 3–5 concetti e una domanda d’esame, poi «Confronta» con i concetti chiave. Va negli Appunti; la domanda diventa una flashcard.'
      + ' Il timer della lezione avvisa agli ultimi 4 minuti, e chiusa la Lezione con Wind un avviso porta al richiamo.' },
    { id: 'carico', dove: [], sel: '.pai-carico', testo: 'Con più piani, sotto il piano: i giorni in cui lo studio impegnativo (lezioni e quiz che fanno ragionare) supera la soglia del livello, sommando le materie. È un riferimento, non un limite: «Tieni così» o «Ore e livello».' },
    { id: 'paifile', dove: [], sel: '.pai-file-barra .btn', testo: '«Aggiungi file» legge il programma d’esame da PDF, foto, testo o Word, anche più file insieme, sul telefono. Ogni file è una sezione che puoi togliere. '
      + 'Con un libro della Biblioteca cerco ogni voce nelle pagine del libro: nel piano entrano solo le sezioni che la spiegano. Con l’AI, Claude sceglie la pagina giusta e ne cita una frase, che controllo sul PDF. Il calendario segue l’ordine delle sezioni del programma.' +
      ' «Rapporto» (o 📋 Programma d’esame nel piano) dice voce per voce: verificata con pagina e frase, da controllare, non trovata. Lezione e quiz partono da quelle pagine. Il 📎 degli Appunti legge anche Word e il testo delle foto.' },
    { id: 'paibozza', dove: [], sel: '.pai-bozza', testo: 'Crea piano si salva da solo mentre scrivi: se l’app si chiude, riaprilo e tocca «Riprendi». «Ricomincia» butta la bozza.' },
    { id: 'paiavanzate', dove: [], sel: '.pai-avanzate > summary', testo: 'Intensità, orari, indice e AI sono piegati qui, con i valori di sempre. Tocca la riga per aprirli. «4 · Personalizzata»: le ore le scegli tu, anche oltre 7.' },
    { id: 'apmodello', dove: [], sel: '.appunto-modelli > summary', testo: 'Il modello della pagina si sceglie in questa riga: Lezione, Cornell, Esercizio, Formula, Definizione e altri. Toccala per aprirla.' },
    { id: 'altreopzioni', dove: [], sel: '.centro-altre > summary, .cq-quantita > summary', testo: 'Le opzioni usate meno spesso sono piegate qui, con i valori di sempre. Tocca la riga per aprirle.' },
    // 06/12 (⭐ tasti multifunzione): un «Tieni premuto per…» per ogni tasto nuovo con il tocco prolungato
    { id: 'lungoevento', dove: ['cal'], sel: 'button.voce-lista.ha-lungo', testo: 'Tieni premuto un impegno per modificarlo, duplicarlo o eliminarlo.' },
    { id: 'lungotask', dove: ['task', 'cal'], sel: '.voce-lista.task .voce-corpo.ha-lungo', testo: 'Tieni premuto per completare, rimandare a domani, modificare o eliminare.' },
    { id: 'lungopiu', dove: ['cal', 'task', 'appunti'], sel: '.fab.ha-lungo', testo: 'Tieni premuto + per scegliere subito cosa creare: evento, promemoria, appunto o mappa.' },
    { id: 'lungomese', dove: ['cal'], sel: '.mese-cella.ha-lungo', testo: 'Tieni premuto un giorno per aprirlo, vedere l’agenda da lì o aggiungere un evento o un promemoria.' },
    { id: 'lungoindice', dove: ['biblioteca'], sel: '.bib-arg.ha-lungo', testo: 'Tieni premuto un argomento dell’indice per aprirlo nel lettore, farci un quiz o correggerne la pagina.' },
    { id: 'lungolibro', dove: ['biblioteca'], sel: '.bib-apri.ha-lungo', testo: 'Tieni premuto un libro per leggerlo, aprirne l’indice, selezionarlo, metterlo tra i preferiti, prepararlo per Claude o metterlo nel cestino. «Seleziona» accanto al numero dei libri mostra le caselle.' },
    { id: 'lungoappunto', dove: ['appunti'], sel: '.voce-lista.ha-lungo, .nota-tessera.ha-lungo', testo: 'Tieni premuto un appunto per aprirlo in Copri e ricorda, in vista Cornell o per ripassarne le carte.' },
    { id: 'lungoquiz', dove: ['studio'], sel: '.qc-riga .ha-lungo', testo: 'Tieni premuto un quiz creato, o tocca ⋯ accanto, per esportarlo, rinominarlo o eliminarlo.' },
    { id: 'lungoquizvoce', dove: [], sel: '.qp .voce-lista.ha-lungo', testo: 'Tieni premuto un quiz pronto per scegliere come farlo (per livello, nuove o sbagliate, tutto), esportarlo o eliminarlo.' },
    { id: 'lungoschedaquiz', dove: ['studio'], sel: '.scheda-quiz.ha-lungo', testo: 'Tieni premuto «Inizia il quiz», o tocca ⋯ accanto, per farlo nell’app o com’è su Drive, o con domande AI.' },
    { id: 'lungocerca', dove: ['cerca'], sel: 'button.voce-lista.ha-lungo:not([data-cerca-domande] *)', testo: 'Tieni premuto un risultato per modificarlo, duplicarlo o eliminarlo senza aprirlo.' },
    { id: 'lungodomanda', dove: ['cerca'], sel: '[data-cerca-domande] .voce-lista.ha-lungo', testo: 'Tocca una domanda per risponderle: la risposta resta nascosta finché non scegli. Tieni premuto per vedere subito la risposta o aprire il quiz intero.' },
    { id: 'motoreclaude', dove: ['altro'], sel: '.motore-claude select', testo: 'In Claude il motore AI è il tuo piano. «Automatica» sceglie il livello; con «Manuale» scegli Veloce, Standard o Avanzato e quanti lavori insieme (1–4). Avanzato consuma di più.' },
    { id: 'profilo', dove: ['altro'], sel: '.prof-modifica', testo: 'Il profilo di studio (7 tocchi) decide orari, blocchi e pause del piano: lo cambi qui o da «Modifica» nel modulo del piano.' },
    // U-074 (11/12): modulo leggero ridisegnato, fonti nel menu e scorciatoie su «Leggi»
    { id: 'cqlaltre', dove: [], sel: '.cql-altre', testo: 'Le altre fonti delle domande sono in questo menu: file .json, quiz su Drive, un appunto, una domanda scritta a mano o l’AI.' },
    { id: 'lungoleggi', dove: [], sel: '.cql-leggi.ha-lungo', testo: '«Leggi» importa il JSON incollato, o fa i completamenti se è un testo. Tieni premuto per i completamenti, un file, Drive o un appunto.' },
    { id: 'lungoesame', dove: ['oggi', 'studio'], sel: '.oggi-esame.ha-lungo, .ha-lungo:has(> .esame-giorni)', testo: 'Tieni premuto un esame per modificarlo, simularlo, vedere errori e statistiche o eliminarlo.' },
  ];
  let giaMostrato = false;

  const visti = (): string[] => imp().aiutiVisti || [];
  function segna(id: string): void {
    const i = imp();
    if ((i.aiutiVisti || []).includes(id)) return;
    i.aiutiVisti = [...(i.aiutiVisti || []), id]; Stato.salva(i, true);   // silenzioso: sincronizza senza ridisegnare (il fumetto dopo resta)
  }
  /** L'àncora esiste ed è sullo schermo (sopra la barra in basso); con `scorri` la fila orizzontale scorre fino a mostrarla. */
  function ancora(a: Aiuto): HTMLElement | null {
    const el = document.querySelector(a.sel) as HTMLElement | null;
    if (!el || !el.offsetParent) return null;
    if (a.scorri) el.scrollIntoView({ block: 'center', inline: 'nearest' });
    const r = el.getBoundingClientRect(), barra = document.querySelector('.visore') ? null : document.querySelector('.tabbar') as HTMLElement | null, t = barra?.getBoundingClientRect().top || 0;
    // 11/12 notte: nel quiz (.visore, sopra la barra) la barra non copre nulla
    // U-200: da 1280 px la barra è laterale (top 0): prima nessun fumetto trovava posto «sopra la barra», quindi niente tutorial su desktop
    const basso = t > innerHeight / 2 && !a.sel.startsWith('.tabbar') ? t : innerHeight;
    return r.width && r.top >= 0 && r.bottom <= basso + 1 && r.left >= 0 && r.right <= innerWidth ? el : null;
  }
  let stacca = (): void => { /* niente da staccare */ };
  function chiudi(): void { stacca(); document.querySelectorAll('.aiuto').forEach(x => x.remove()); }

  /** Apre il fumetto di `lista[k]` vicino alla sua àncora; «Avanti» passa al successivo, l'ultimo dice «Ho capito». */
  function apri(lista: [Aiuto, HTMLElement][], k: number): void {
    chiudi();
    const [a, el] = lista[k], ultimo = k === lista.length - 1;
    // R2 (06/12): l'àncora dentro un visore o un foglio (dialog modale) → il fumetto va lì, fuori sarebbe inerte e sotto
    const app = document.getElementById('app')!, ospite = el.closest('dialog') as HTMLElement | null, cont = ospite || app, z = ospite ? 1 : parseFloat(getComputedStyle(app).zoom) || 1;
    const fine = () => { document.removeEventListener('keydown', esc); el.removeEventListener('pointerdown', fine); segna(a.id); chiudi(); };
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') fine(); };
    const avanti = h('button.btn.piccolo', { type: 'button', onclick: () => { fine(); if (!ultimo) apri(lista, k + 1); } }, ultimo ? 'Ho capito' : 'Avanti');
    const b = h('div.aiuto', { role: 'dialog', 'aria-modal': 'false', 'aria-label': 'Suggerimento', 'data-aiuto': a.id },
      h('p', null, a.testo), h('div.aiuto-piede', null, lista.length > 1 ? h('span.tenue.piccolo', null, (k + 1) + ' di ' + lista.length) : null, avanti, a.dove.length && !ospite ? h('button.btn-testo', { onclick: () => { fine(); void tour(); } }, 'Tutorial') : null));
    cont.appendChild(b);   // dentro #app: il prossimo disegna() lo toglie da solo
    const metti = () => {
      if (!b.isConnected || !el.isConnected) { stacca(); return; }
      const r = el.getBoundingClientRect(), w = b.offsetWidth, hh = b.offsetHeight;
      const sotto = r.bottom + 12 + hh < innerHeight - 8, x = Math.max(8, Math.min(innerWidth - w - 8, r.left + r.width / 2 - w / 2));
      b.classList.toggle('sotto', sotto); b.classList.toggle('sopra', !sotto);
      b.style.left = x / z + 'px'; b.style.top = (sotto ? r.bottom + 12 : r.top - hh - 12) / z + 'px';
      b.style.setProperty('--freccia', Math.max(16, Math.min(w - 16, r.left + r.width / 2 - x)) / z + 'px');
    };
    metti();
    // intervento 3 (06/12): il fumetto segue l'àncora se il contenuto si sposta dopo (caricamenti asincroni, scorrimento, rotazione)
    const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(metti) : null;
    for (let x: HTMLElement | null = el.parentElement; ro && x && x !== cont.parentElement; x = x.parentElement) ro.observe(x);   // main ha altezza fissa e scorre: cresce la .pagina dentro
    addEventListener('resize', metti); addEventListener('scroll', metti, true);
    stacca = () => { if (ro) ro.disconnect(); removeEventListener('resize', metti); removeEventListener('scroll', metti, true); stacca = () => { /* già staccato */ }; };
    document.addEventListener('keydown', esc); el.addEventListener('pointerdown', fine, { passive: true });   // usare il pulsante vale come «ho capito»
  }

  /** 16/12 notte (richiesta dell'utente, regola «mascotte aggiornata» in AGENTS.md): le novità dell'app, dalla più nuova, con le voci di ELENCO
   *  che le spiegano. Wind le legge nella guida (con la chiave) e in `novita()` (senza). Il cricchetto test/mascotte_novita.py vuole una riga
   *  qui per ogni voce nuova di ELENCO: così a ogni intervento la mascotte sa cosa è cambiato. */
  const NOVITA: [string, string, string[]][] = [
    ['2026-12-19', 'Quiz di una voce del piano: nuovo «Da un appunto»; «Quiz già pronti su Drive» ora sta solo in Crea › Quiz.', ['step']],
    ['2026-12-19', 'Simulazione d’esame: lo schermo resta acceso fino alla consegna.', ['adesso']],
    ['2026-12-19', 'Richiamo a fine lezione: il timer della lezione avvisa quando restano 4 minuti, e chiusa la Lezione con Wind un avviso ti porta al richiamo.', ['richiamo-lezione']],
    ['2026-12-18', 'Piano: ogni lezione da 20 minuti in su chiude con 4 minuti di richiamo a libro chiuso (⋯ › Richiamo), dentro i suoi minuti; poi confronti con i concetti chiave.', ['richiamo-lezione']],
    ['2026-12-18', 'Tolto il modulo «Crea un quiz»: da mappa, pagine con Wind o oltre 15 domande il quiz parte diretto; dal piano da libro, indice, pagine o PDF; in Crea › Quiz la mappa dice se è revisionata.', ['step']],
    ['2026-12-18', 'Wind ora compare solo nel libro aperto, nel quiz e nella lezione; in Oggi torna il campo per scrivere al volo.', ['mascotte']],
    ['2026-12-18', 'Studio › Altro: «Strumenti avanzati» diventa «Centro di creazione (avanzato)» e apre subito il Centro; tolto il doppione «Genera quiz in app» (la coda parte da «Prepara la giornata» e dal piano).', ['step']],
    ['2026-12-18', 'Simulazione d’esame solo nell’app (minuti a scelta): tolta la scelta dei file HTML su Drive; lo storico resta in Studio › Esami.', ['adesso']],
    ['2026-12-18', 'Tolti gli esercizi numerici generati (tocco prolungato su «Inizia il quiz» e «I tuoi errori tipici» in Errori): valevano per un solo corso.', ['lungoschedaquiz']],
    ['2026-12-18', 'Tolte le Tabelle (Studio › Altro e riquadro in Oggi): le righe che avevi restano nei tuoi dati.', ['step']],
    ['2026-12-18', 'Piano: con più materie un avviso dice in quali giorni lo studio impegnativo sommato supera la soglia; niente viene tolto, scegli tu.', ['carico']],
    ['2026-12-18', 'Wind: nell’anteprima di un promemoria o di un evento il giallo sta sotto data e ora, non le copre più a metà.', ['mascotte']],
    ['2026-12-18', 'Ascolta: la velocità della voce si sceglie anche in quiz e flashcard (tieni premuto 🔊) e in Altro › Aspetto; acceso, il 🔊 la mostra.', ['ascolta']],
    ['2026-12-18', 'Crea piano da un libro della Biblioteca, anche senza programma: lezione e quiz di una sezione arrivano fino alla pagina dove finisce.', ['paiavanzate']],
    ['2026-12-18', 'Crea piano col programma: una sezione che finisce a metà pagina tiene anche quella pagina, e trova le voci scritte col trattino o con «e» tra due argomenti.', ['paifile']],
    ['2026-12-18', 'Crea piano con più materie: ognuna ha la sua parte della giornata anche al gradino 3; se ne elimini una, Ricalcola dà il suo tempo alle altre.', ['paimaterie']],
    ['2026-12-18', 'Più invii da Claude arrivano nella PWA con un solo avviso; poi Claude sposta i file già uniti nel cestino dell’app su Drive.', ['motoreclaude']],
    ['2026-12-18', 'Nelle schede (Calendario, Studio, Tastiera · Penna nel quiz) e nella barra in basso l’evidenza scivola dalla voce di prima; gli interruttori si allungano se premi. Animazioni: Ridotte ferma tutto.', ['persgruppi']],
    ['2026-12-18', 'Con un programma d’esame, lezione e quiz di ogni sessione partono dalle pagine dove il libro spiega le tue voci, non da tutta la sezione.', ['paifile']],
    ['2026-12-18', 'Dopo Crea piano tocca «Rapporto»: ogni voce del programma è verificata (pagina e frase), da controllare o non trovata.', ['paifile']],
    ['2026-12-18', 'Tieni premuta una sessione L1–L4 del piano: trovi la mappa da costruire e il quiz con domande di tutti i livelli.', ['pianoazioni']],
    ['2026-12-18', 'Il piano dà tempo secondo le pagine: un argomento di 1 pagina è una sessione da 30 minuti con tutti i livelli (L1–L4), non più quattro blocchi da mezz’ora.', ['pianoazioni']],
    ['2026-12-18', 'Crea piano mette in calendario le sezioni del programma nell’ordine in cui le scrivi; dentro una sezione resta l’ordine del libro.', ['paifile']],
    ['2026-12-18', 'Crea piano con l’AI: Claude controlla ogni voce del programma sulle pagine del libro e ne cita una frase; l’app la accetta solo se è davvero in quella pagina.', ['paifile']],
    ['2026-12-18', 'Crea piano cerca ogni voce del programma nelle pagine del libro della Biblioteca, non solo nei titoli: entrano le sezioni che la spiegano, e le voci che il libro non tratta sono dichiarate.', ['paifile']],
    ['2026-12-18', 'Estrai indice usa i segnalibri del PDF quando l’indice stampato non si legge.', ['bibestrai']],
    ['2026-12-18', 'Estrai indice legge anche gli indici con i puntini lunghi e i libri che non partono da pagina 1 (un volume, un capitolo); Crea piano tiene solo i capitoli che stanno nel PDF.', ['bibestrai', 'paimaterie']],
    ['2026-12-18', 'Ascolta sceglie la voce migliore del dispositivo, non più una robotica; nella tendina «Voce» puoi scegliere tu tra le voci del dispositivo.', ['ascolta']],
    ['2026-12-17', 'Anche in «Ore e livello» scegli un gradino; dal ⋯ del piano «Gradino N» dice cosa è tolto e lo cambia. Il 📎 degli Appunti legge il testo delle foto.', ['paigradini', 'paifile', 'pianoazioni']],
    ['2026-12-17', 'Crea piano: più materie con lo stesso esame, programma da PDF, foto, testo o Word, bozza che si riprende; se le ore non bastano scegli un gradino (anche in Ricalcola). Il 📎 degli Appunti legge Word.', ['paigradini', 'paimaterie', 'paifile', 'paibozza', 'pianoazioni']],
    ['2026-12-17', 'Le figure del libro arrivano ritagliate (nella lezione dopo il paragrafo che le cita, nei quiz e a Wind): un tocco le apre grandi, con lo zoom a due dita.', ['lezione', 'quizfoto']],
    ['2026-12-17', 'Ascolta: la voce scelta vale per ogni riga, anche in Claude con le sue voci; la lezione fatta in Claude riparte dal ⋯ del piano.', ['ascolta', 'pianoazioni']],
    ['2026-12-17', '«Prepara la giornata» di un piano nato dall’indice fa i quiz dalle pagine giuste del libro; la voce del piano dice il nome del libro.', ['giornatascelta', 'pianoazioni']],
    ['2026-12-17', '«Lezione con Wind», quiz e mappa dal ⋯ del piano trovano il libro anche se il piano è nato dall’indice: pagine del libro portate a quelle del PDF.', ['pianoazioni']],
    ['2026-12-17', 'Claude manda alla PWA anche molti dati insieme: li divide da sé in pezzi che Drive accetta.', ['motoreclaude']],
    ['2026-12-17', 'In Claude, Altro › Dati e backup › Google Drive dice quando è partito l’ultimo invio alla PWA o perché no; il tasto è «Sincronizza con la PWA».', ['motoreclaude']],
    ['2026-12-17', 'Piani, quiz, flashcard e lezioni fatti in Claude arrivano nella PWA via Drive, anche quelli nati prima dell’ultimo salvataggio della PWA.', ['motoreclaude']],
    ['2026-12-17', '«Lezione con Wind» dal ⋯ di una voce del piano trova il PDF in Biblioteca anche se il piano lo conosce con un altro id o solo per nome.', ['pianoazioni']],
    ['2026-12-17', 'Le domande giuste ma con un indizio (la risposta copiata dal libro o la più lunga) non finiscono più tra «da rivedere»: il revisore le riscrive e diventano pronte.', ['giornata']],
    ['2026-12-17', 'Con Claude un argomento della coda non si ferma dopo pochi tentativi a vuoto: continua finché le sue pagine danno domande.', ['giornata']],
    ['2026-12-17', '«Prepara per Claude» anche tenendo premuto un libro e da «Scarica i PDF del libro» in Studio; «I miei dati» elenca i libri da preparare.', ['bibclaude', 'lungolibro']],
    ['2026-12-17', 'Su iPad, tornando all’app dopo averla lasciata, niente più «database connection is closing»: salvataggi, coda, immagini e audio ripartono da soli.', ['copie']],
    ['2026-12-16', 'Con 🔊 Wind legge lezione, quiz e flashcard.', ['ascolta', 'lezione']],
  ];
  const novita = () => NOVITA.slice(0, 12).map(([d, t]) => '- ' + d.slice(8, 10) + '/' + d.slice(5, 7) + ': ' + t).join('\n');
  return {
    ELENCO, NOVITA, novita,
    /** 14/12: la guida dell'app in una riga per voce, il «cervello» della mascotte (system della chat, stabile per la cache dei prompt). */
    guida: () => ELENCO.map(a => '- [' + a.dove.join('/') + '] ' + a.testo).join('\n') + '\n\nNOVITÀ (dalla più nuova; usale se chiede cosa c\'è di nuovo):\n' + novita(),
    /** 14/12: la voce con più parole in comune con la domanda (la mascotte senza chiave AI); '' se nessuna. */
    simile(f: string): string {
      const p = norm(f).split(/\W+/).filter(x => x.length > 3), m = ELENCO.map(a => ({ a, s: p.filter(x => norm(a.testo).includes(x)).length })).sort((x, y) => y.s - x.s)[0];
      return m && m.s ? m.a.testo : '';
    },
    /** Dopo ogni disegno di Oggi o Studio: al massimo un aiuto non ancora visto per visita della schermata.
     *  `nuova` = disegno di una schermata appena aperta (non un ridisegno della stessa); un timer di una schermata già lasciata non mostra nulla. */
    dopo(s: Scheda, nuova: boolean): void {
      if (nuova) giaMostrato = false;
      if (Dominio.serveBenvenuto() || s !== UI.scheda || giaMostrato || document.querySelector('.aiuto, .foglio, .lungo-sfondo, .tour')) return;
      const v = visti();
      for (const a of ELENCO) if (a.dove.includes(s) && !v.includes(a.id)) { const el = ancora(a); if (el) { giaMostrato = true; apri([[a, el]], 0); return; } }
    },
    /** Fuori da Oggi e Studio (es. il quiz): l'aiuto `id` al primo uso; `sempre` = rivisto a richiesta («Come si usa»). */
    uno(id: string, sempre = false): void {
      const a = ELENCO.find(x => x.id === id), el = a && ancora(a);
      if (!a || (!sempre && visti().includes(id))) return;
      // 12/12: se è aperto l'aiuto della schermata sotto (es. Oggi sotto il quiz) si riprova quando si chiude, finché l'ancora è sulla pagina;
      // prima si saltava e il tutorial del primo uso andava perso (perche_quiz rosso sulla CI quando il primo aiuto si chiudeva dopo 700 ms).
      // Con aperto un altro aiuto «uno» (dove vuoto) resta uno per visita: il secondo al giro dopo, come prima.
      const aperto = document.querySelector<HTMLElement>('.aiuto');
      if (aperto) { if (el && ELENCO.find(x => x.id === aperto.dataset.aiuto)?.dove.length) setTimeout(() => el.isConnected && Aiuti.uno(id, sempre), 800); return; }
      if (el) apri([[a, el]], 0); else if (sempre) avviso(a.testo, 8000);
    },
    /** «?»: tutti gli aiuti della schermata (visti o no), uno dopo l'altro. */
    mostra(): void {
      const lista = ELENCO.filter(a => a.dove.includes(UI.scheda)).map(a => [a, ancora(a)] as [Aiuto, HTMLElement | null]).filter((x): x is [Aiuto, HTMLElement] => !!x[1]);
      if (lista.length) { giaMostrato = true; apri(lista, 0); } else avviso('Qui non ci sono suggerimenti.', 6000, tour, [{ testo: 'Tutorial', fn: tour }]);
    },
  };
})();
