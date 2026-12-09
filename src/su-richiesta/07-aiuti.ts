// 07-aiuti.ts — redesign blocco 5 (27/11/2026): aiuti contestuali, nel chunk aiuti.js (fuori da app.js).
// Scouting: niente tour iniziale (NN/g: chi legge il tutorial non ha più successo); un fumetto al primo uso, ancorato al pulsante,
// al massimo uno per visita di una schermata, e «?» nella testata per rivederli. I visti stanno in imp().aiutiVisti: le impostazioni
// sono un record dell'account sincronizzato su Drive, quindi un aiuto chiuso sul telefono non torna sul PC.
// Nei test automatici (navigator.webdriver) app.js non carica il chunk da solo, così i fumetti non coprono i pulsanti degli altri E2E
// e il download non sposta i loro tempi; test/aiuti.py lo accende con window.__aiutiAuto. Il «?» lo carica sempre.

interface Aiuto { id: string; dove: Scheda[]; sel: string; testo: string; scorri?: boolean }

const Aiuti = (() => {
  const ELENCO: Aiuto[] = [
    { id: 'adesso', dove: ['oggi'], sel: '.adesso .btn.studia-ora', testo: 'Tocca per iniziare. Tieni premuto per le altre scelte: flashcard, errori, simulazione.' },
    { id: 'oggipiega', dove: ['oggi'], sel: '.og-piega > summary', testo: 'Sotto «Adesso» gli altri riquadri sono chiusi: tocca un titolo per aprirlo. Le tessere in alto aprono esami, ripassi e studio.' },
    { id: 'pianoazioni', dove: ['studio', 'oggi', 'cal'], sel: '.st-azioni', testo: 'Studia, Quiz, Sposta, timer, flashcard e appunto di ogni step sono in questo menu, o tieni premuto lo step. Tocca il titolo per aprirlo.' },
    { id: 'progpiega', dove: ['studio'], sel: '.pr-piega > summary', testo: 'In alto i giorni di fila, i minuti degli ultimi 7 giorni e le schede fatte. Gli approfondimenti sono chiusi: tocca un titolo per aprirlo.' },
    { id: 'bibleggi', dove: ['biblioteca'], sel: '.bib-leggi', testo: '«Leggi» apre il PDF e riprende dall’ultima pagina. Nel lettore il ⋯ ha indice, ricerca e OCR (e lo schermo intero, se il browser lo consente).' },
    { id: 'bibestrai', dove: ['biblioteca'], sel: '.bib-estrai', testo: 'Estrai l’indice una volta qui: i quiz e i piani lo trovano già pronto.' },
    { id: 'bibargomenti', dove: ['biblioteca'], sel: '.bib-indice-menu', testo: 'Tocca un argomento per aprirlo nel lettore; le voci ⚠ si toccano per correggere la pagina. Nel ⋯: solo da controllare, correggi una pagina, estrai di nuovo.' },
    { id: 'bibripara', dove: ['biblioteca'], sel: '.bib-ripara', testo: 'Ripara errori controlla solo le voci ⚠: cerca ogni argomento nelle pagine del libro e propone la pagina giusta. Spunta e tocca «Applica»; «Annulla» rimette com’era.' },
    { id: 'bibviste', dove: ['biblioteca'], sel: '.bv-viste', testo: 'Tocca il titolo per cambiare vista: recenti, preferiti, Drive, cartelle e cestino sono qui.' },
    { id: 'apstrumenti', dove: [], sel: '.appunto-barra .tendina-btn', testo: 'Domande con l’AI, lezione audio e gli altri strumenti di scrittura sono in questo menu. Nella scrittura a mano: il cerchio colorato apre i colori, la penna toccata di nuovo sceglie tipo e spessore.' },
    { id: 'setpiega', dove: [], sel: '.set-piega > summary', testo: 'Le impostazioni che si cambiano di rado sono chiuse qui: tocca il titolo per aprirle.' },
    { id: 'setcat', dove: [], sel: '.cat-voce', testo: 'Tocca una categoria per cambiarne nome, colore o visibilità, oppure per eliminarla.' },
    { id: 'barra', dove: ['oggi'], sel: '.tabbar button[aria-current="page"]', testo: 'Tieni premuta una sezione della barra per aprire le sue scorciatoie.' },
    { id: 'modoesame', dove: ['oggi'], sel: '.oggi-modo .btn-testo', testo: '«Mostra tutto» spegne la Modalità esame e riporta in Oggi tutti i riquadri. La riaccendi da Altro › Aspetto.' },
    { id: 'ripianifica', dove: ['oggi', 'studio'], sel: '.ripianifica', testo: 'Ripianifica sposta gli step rimasti indietro nei prossimi giorni liberi del piano.' },
    { id: 'ritorno', dove: ['studio'], sel: '.testata .indietro', testo: 'In alto a sinistra trovi sempre dove sei e la strada per tornare. Funziona anche il tasto Indietro del telefono.' },
    { id: 'step', dove: ['studio'], sel: '.selettore-step', testo: 'Qui cambi step o crei un nuovo corso.' },
    { id: 'quizstrumenti', dove: [], sel: '.qz-menu', testo: 'Il pulsante con i tre puntini, «Strumenti», apre e chiude gli altri comandi del quiz: segna la domanda, rivedi i dubbi, evidenzia, libro, lettura e schermo pulito. Resta aperto o chiuso come lo lasci.' },
    { id: 'pianoaltro', dove: ['studio'], sel: '[aria-label="Altre azioni del piano"]', testo: '«Prepara i quiz dell’esame» genera i quiz di tutte le unità del piano. Pausa, ore e livello, ricalcolo, programma ed eliminazione sono in questo menu ⋯.' },
    { id: 'crea', dove: ['studio'], sel: '.crea-btn', testo: 'Con «Crea» fai quiz, flashcard e appunti: scegli cosa e da dove (piano, libro o argomento), al resto penso io.', scorri: true },
    { id: 'studioaltro', dove: ['studio'], sel: '.st-riga > .tendina-btn', testo: 'Quiz creati in app, importazione da Drive e Strumenti avanzati sono in questo menu.' },
    { id: 'codarivedere', dove: [], sel: '.coda-scritte > summary', testo: 'Dopo 3 giri a vuoto «Elimina tutte» toglie in un tocco le domande rimaste in coda. Per scriverne o eliminarne una sola, apri questa riga.' },
    { id: 'chiaviai', dove: [], sel: '[data-guida-chiavi] > summary', scorri: true, testo: 'Qui sotto ogni fornitore AI ha la sua riga: tocca il nome per aprirla. Dentro trovi sempre «Incolla chiave», «Salva» e «Prova», come in Altro › Studio e AI › Spiegazioni AI.' },
    { id: 'evaltri', dove: [], sel: '.ev-altri > summary', testo: 'Ripetizione, luogo, avvisi, checklist, note e allegati sono in questa riga: toccala per aprirli.' },
    { id: 'restringi', dove: [], sel: '.studia-restringi > summary', testo: 'Materia, step, concetto e metodi sono piegati in «Restringi»: aprilo per studiare solo una parte. Senza scelte la sessione attinge a tutto il piano.' },
    { id: 'paiavanzate', dove: [], sel: '.pai-avanzate > summary', testo: 'Intensità, orari, indice e AI sono piegati qui, con i valori di sempre. Tocca la riga per aprirli.' },
    { id: 'altreopzioni', dove: [], sel: '.centro-altre > summary, .cq-quantita > summary', testo: 'Le opzioni usate meno spesso sono piegate qui, con i valori di sempre. Tocca la riga per aprirle.' },
    // 06/12 (⭐ tasti multifunzione): un «Tieni premuto per…» per ogni tasto nuovo con il tocco prolungato
    { id: 'lungoevento', dove: ['cal'], sel: 'button.voce-lista.ha-lungo', testo: 'Tieni premuto un impegno per modificarlo, duplicarlo o eliminarlo.' },
    { id: 'lungotask', dove: ['task', 'cal'], sel: '.voce-lista.task .voce-corpo.ha-lungo', testo: 'Tieni premuto un promemoria per segnarlo fatto, rimandarlo a domani, modificarlo o eliminarlo.' },
    { id: 'lungopiu', dove: ['cal', 'task', 'note', 'appunti'], sel: '.fab.ha-lungo', testo: 'Tieni premuto + per scegliere subito cosa creare: evento, promemoria, nota o appunto.' },
    { id: 'lungomese', dove: ['cal'], sel: '.mese-cella.ha-lungo', testo: 'Tieni premuto un giorno per aprirlo, vedere l’agenda da lì o aggiungere un evento o un promemoria.' },
    { id: 'lungoindice', dove: ['biblioteca'], sel: '.bib-arg.ha-lungo', testo: 'Tieni premuto un argomento dell’indice per aprirlo nel lettore, farci un quiz o correggerne la pagina.' },
    { id: 'lungolibro', dove: ['biblioteca'], sel: '.bib-apri.ha-lungo', testo: 'Tieni premuto un libro per leggerlo, aprirne l’indice, metterlo tra i preferiti o nel cestino.' },
    { id: 'lungoappunto', dove: ['appunti'], sel: '.voce-lista.ha-lungo, .nota-tessera.ha-lungo', testo: 'Tieni premuto un appunto per aprirlo in Copri e ricorda, in vista Cornell o per ripassarne le carte.' },
    { id: 'lungoquiz', dove: ['studio'], sel: '.qc-riga .ha-lungo', testo: 'Tieni premuto un quiz creato, o tocca ⋯ accanto, per esportarlo, rinominarlo o eliminarlo.' },
    { id: 'lungonota', dove: ['note'], sel: '.nota-card.ha-lungo', testo: 'Tieni premuta una nota per eliminarla o, se è la nota di un giorno, per aprire quel giorno.' },
    { id: 'lungocerca', dove: ['cerca'], sel: 'button.voce-lista.ha-lungo', testo: 'Tieni premuto un risultato per modificarlo, duplicarlo o eliminarlo senza aprirlo.' },
    { id: 'profilo', dove: ['altro'], sel: '.prof-modifica', testo: 'Il profilo di studio (7 tocchi) decide orari, blocchi e pause del piano: lo cambi qui o da «Modifica» nel modulo del piano.' },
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
    if (a.scorri) el.scrollIntoView({ block: 'nearest', inline: 'nearest' });
    const r = el.getBoundingClientRect(), barra = document.querySelector('.tabbar') as HTMLElement | null, t = barra?.getBoundingClientRect().top || 0;
    // U-200: da 1280 px la barra è laterale (top 0): prima nessun fumetto trovava posto «sopra la barra», quindi niente tutorial su desktop
    const basso = t > innerHeight / 2 && !a.sel.startsWith('.tabbar') ? t : innerHeight;
    return r.width && r.top >= 0 && r.bottom <= basso && r.left >= 0 && r.right <= innerWidth ? el : null;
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
      h('p', null, a.testo), h('div.aiuto-piede', null, lista.length > 1 ? h('span.tenue.piccolo', null, (k + 1) + ' di ' + lista.length) : null, avanti));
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

  return {
    ELENCO,
    /** Dopo ogni disegno di Oggi o Studio: al massimo un aiuto non ancora visto per visita della schermata.
     *  `nuova` = disegno di una schermata appena aperta (non un ridisegno della stessa); un timer di una schermata già lasciata non mostra nulla. */
    dopo(s: Scheda, nuova: boolean): void {
      if (nuova) giaMostrato = false;
      if (s !== UI.scheda || giaMostrato || document.querySelector('.aiuto, .foglio, .lungo-sfondo')) return;
      const v = visti();
      for (const a of ELENCO) if (a.dove.includes(s) && !v.includes(a.id)) { const el = ancora(a); if (el) { giaMostrato = true; apri([[a, el]], 0); return; } }
    },
    /** Fuori da Oggi e Studio (es. il quiz): l'aiuto `id` al primo uso; `sempre` = rivisto a richiesta («Come si usa»). */
    uno(id: string, sempre = false): void {
      const a = ELENCO.find(x => x.id === id), el = a && ancora(a);
      if (!a || document.querySelector('.aiuto') || (!sempre && visti().includes(id))) return;
      if (el) apri([[a, el]], 0); else if (sempre) avviso(a.testo, 8000);
    },
    /** «?»: tutti gli aiuti della schermata (visti o no), uno dopo l'altro. */
    mostra(): void {
      const lista = ELENCO.filter(a => a.dove.includes(UI.scheda)).map(a => [a, ancora(a)] as [Aiuto, HTMLElement | null]).filter((x): x is [Aiuto, HTMLElement] => !!x[1]);
      if (lista.length) { giaMostrato = true; apri(lista, 0); } else avviso('Su questa schermata non ci sono suggerimenti.');
    },
    /** Accorgimento 6 (06/12, decisione 3a): «Problemi tecnici» (Altro › I miei dati). Anteprima del registro locale, poi
     *  Condividi, Copia, Scarica .txt, Svuota. Nessun invio automatico: esce dal dispositivo solo se lo condividi tu. */
    problemi(): void {
      const extra = () => 'Salvataggio: ' + DB.modo + (IA.rigaDiagnostica() ? ' · AI: ' + IA.rigaDiagnostica() : '');
      const pre = h('pre.registro-anteprima', { tabindex: '0', 'aria-label': 'Anteprima del registro' }) as HTMLElement;
      const aggiorna = () => { pre.textContent = Registro.testo(extra()); };
      aggiorna();
      const condividi = async () => {
        const t = Registro.testo(extra());
        if (navigator.share) try { await navigator.share({ text: t }); return; } catch (e: any) { if (e.name === 'AbortError') return; }
        copia();
      };
      const copia = () => navigator.clipboard.writeText(Registro.testo(extra())).then(() => avviso('Registro copiato: incollalo nel messaggio.'), () => avviso('Non riesco a copiarlo: usa «Scarica .txt».'));
      const scarica = () => {
        const a = h('a', { href: URL.createObjectURL(new Blob([Registro.testo(extra())], { type: 'text/plain' })), download: 'registro-calendario-' + ymd(oggi()) + '.txt' }) as HTMLAnchorElement;
        document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      };
      const svuota = async () => {
        if (await chiedi('Svuotare il registro?', [{ testo: 'Svuota', valore: 'si', pericolo: true }], 'Problemi e ultime azioni registrati su questo dispositivo verranno cancellati.') !== 'si') return;
        Registro.svuota(); aggiorna(); avviso('Registro svuotato.');
      };
      foglio({ titolo: 'Problemi tecnici', senzaBozza: true, corpo: h('div', null,
        h('p.tenue.piccolo', null, 'Errori e ultime azioni di questo dispositivo. Non contiene testi, appunti o chiavi: restano qui finché non li condividi tu.'),
        pre,
        h('div.bottoni.registro-azioni', null,
          h('button.btn', { type: 'button', onclick: () => void condividi() }, 'Condividi'),
          h('button.btn.neutro', { type: 'button', onclick: copia }, 'Copia'),
          h('button.btn.neutro', { type: 'button', onclick: scarica }, 'Scarica .txt'),
          h('button.btn.neutro', { type: 'button', onclick: () => void svuota() }, 'Svuota'))) as HTMLElement });
    },
  };
})();
