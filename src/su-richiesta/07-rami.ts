// 07-rami.ts — N59 (26/12/2026): l'aggancio del layout nuovo. Chunk rami.js, caricato all'avvio solo se acceso su questo dispositivo ('imc-rami', 09-main.ts).
// Scheda di A: qui sta il comune (barra, titolo, percorso, disegno), i contenuti di ogni area in un pezzo suo. vista() dà null solo se l'area non è ancora fatta,
// non ha dati, va in errore o non si scarica: allora compare la vista di sempre. Mentre il pezzo arriva c'è lo scheletro, se no per un attimo si vedrebbe la vista vecchia.
interface Area59 { nome: string; vuota: () => boolean; radice: () => Livello59; livello: (id: string) => Livello59 | null; }
const Rami = (() => {
  type Voce59 = { nome: string; carica: () => Promise<void>; area: () => Area59 | null; ko?: boolean; va?: Promise<unknown> };
  /** I pezzi si chiedono in quest'ordine: ognuno usa il precedente già alla prima riga (il numero nel nome del file è lo stesso ordine). */
  const conVoci = () => caricaChunk('rami-voci.js', () => typeof RamiGiorno !== 'undefined');
  const AREE: { [scheda: string]: Voce59 | undefined } = { oggi: { nome: 'Home', carica: () => conVoci().then(() => caricaChunk('home-nuova.js', () => typeof RamiHome !== 'undefined')), area: () => typeof RamiHome === 'undefined' ? null : RamiHome },
    studio: { nome: 'Studio', carica: () => conVoci().then(() => caricaChunk('studio-rami.js', () => typeof RamiStudio !== 'undefined')), area: () => typeof RamiStudio === 'undefined' ? null : RamiStudio },
    cal: { nome: 'Calendario', carica: () => conVoci().then(() => caricaChunk('calendario-rami.js', () => typeof RamiCalendario !== 'undefined')), area: () => typeof RamiCalendario === 'undefined' ? null : RamiCalendario },
    wind: { nome: 'Wind', carica: () => Promise.all([conVoci(), conWind(), caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined')]).then(() => caricaChunk('wind-rami.js', () => typeof RamiWind !== 'undefined')), area: () => typeof RamiWind === 'undefined' ? null : RamiWind },
    // coi pezzi che riempiono le pagine di oggi: arrivati prima, le loro righe si spostano subito. Se uno manca (senza rete) la sua parte resta com'è oggi
    altro: { nome: 'Impostazioni', carica: () => Promise.all([conVoci(),
      ...[caricaChunk('set-pilota.js', () => typeof SetPilota !== 'undefined'), caricaChunk('ai-claude.js', () => typeof AiClaude !== 'undefined'),
        caricaChunk('drive-pwa.js', () => typeof DrivePwa !== 'undefined')].map(p => p.catch(() => undefined))]).then(() => caricaChunk('impostazioni-rami.js', () => typeof RamiImpostazioni !== 'undefined')), area: () => typeof RamiImpostazioni === 'undefined' ? null : RamiImpostazioni } };
  const prendi = (v: Voce59) => v.va ||= v.carica().then(disegnaDaDati, (e: Error) => { v.ko = true; Registro.errore('vista', e); disegnaDaDati(); });
  function vista(): HTMLElement | null {
    RamiPezzi.avvia(); RamiPezzi.titola(null); const v = AREE[UI.scheda]; if (!v || v.ko) return null;
    if (UI.scheda === 'studio') {
      // chi arriva da fuori con vaiStudio() o vai('appunti') vuole una vista intera: quelle due cambiano studioVista o azzerano pianoScorso, che i rami tengono fermi (RamiPezzi.fermo)
      if (RamiPezzi.via().slice(-1)[0] !== 'vista' && !UI.studioSub && (UI.studioVista !== 'piano' || !UI.pianoScorso)) RamiPezzi.metti('studio', ['vista']);
      if (UI.studioSub) return null;
    }
    // una schermata intera di sempre, con la freccia per tornare: le viste di Studio, la griglia a ore del Calendario
    if (RamiPezzi.via().slice(-1)[0] === 'vista') {
      if (UI.scheda === 'cal' && /^[ma]/.test(UI.vista)) RamiPezzi.metti('cal', []);   // chiesto il mese da fuori: a ore ci sono solo giorno e settimana
      else { RamiPezzi.titola({ t: v.nome, da: v.nome }); return null; }
    }
    const a = v.area(); if (!a) { void prendi(v); return h('div.pagina', null, h('section.card', null, scheletro('Carico'))); }
    // «Aspetto», «Dati e backup»… chiesti da fuori: il ramo che li contiene. «Studio e AI» dalla ricerca: la mappa, dove si vedono tutti e due
    if (UI.scheda === 'altro' && UI.altroSez) { const x = UI.altroSez; UI.altroSez = null; RamiPezzi.metti('altro', x === 'studio' && prima === 'cerca' ? [] : [x === 'aspetto' ? 'asp' : x === 'calendario' ? 'cal' : x]); }
    try {
      if (a.vuota()) return null;
      // un ramo che non c'è più (voce spostata, ripassi finiti) si chiude da sé: si resta sul primo antenato ancora vivo
      let l: Livello59 | null = null; while (RamiPezzi.via().length && !(l = a.livello(RamiPezzi.via().slice(-1)[0]))) RamiPezzi.taglia(-1);
      const via = RamiPezzi.via(); return RamiPezzi.pagina(l || a.radice(), via.map((_, i) => i ? a.livello(via[i - 1])?.titolo || '…' : a.nome));
    } catch (e) { Registro.errore('vista', e); return null; }
  }
  // ---------- Barra nuova (N59.9, utente 26/12: «le sbarre di sotto vorrei che fossero quelle nuove») ----------
  const nascosta = (x: string) => (imp().tabNascoste || []).includes(x);
  /** Le aree della barra, nell'ordine in cui si scorrono col dito; Wind la aggiunge dopo(), col suo disegno.
   *  Appunti e Progressi stanno dentro Studio, Altro è l'ingranaggio in alto. Chi ha nascosto Studio ma non gli Appunti li tiene al suo posto. */
  const barra = (): [Scheda, string, string][] => [['oggi', 'Home', 'oggi'], ['cal', 'Calendario', 'cal'], !studioNuovo() && nascosta('studio') ? ['appunti', 'Appunti', 'appunti'] : ['studio', 'Studio', 'studio'], ['biblioteca', 'Biblioteca', 'libri'],
    ...(AREE.studio!.ko ? [studioNuovo() ? ['progressi', 'Progressi', 'grafico'] : ['appunti', 'Appunti', 'appunti']] as [Scheda, string, string][] : [])];
  /** Wind a una linea sola, deciso con l'utente: punte piccole, occhi grandi. Disegno fisso, nessun dato. */
  const WIND = '<path d="M45 87.6V101l5-4 5 4V87.6"/><path d="M42.6 29A29 29 0 0 0 21.7 51.3M21.7 62.7A29 29 0 0 0 78.3 62.7M78.3 51.3A29 29 0 0 0 57.4 29"/><path d="M50 14Q51.8 25.5 58.5 28.6 52.8 31 50 36.6 47.2 31 41.5 28.6 48.2 25.5 50 14Z"/>'
    + '<path d="M14.5 57 21 52.6 27 57 21 61.4ZM85.5 57 79 52.6 73 57 79 61.4Z"/><path d="M33.5 61.5Q40 50.5 46.2 61.5M53.8 61.5Q60 50.5 66.5 61.5" stroke-width="6.4"/>';
  /** L'ingranaggio della testata: quello del set (icona di Aspetto) in piccolo sembra un sole. */
  const RUOTA = '<path d="M9.7 4.1a2.3 2.3 0 0 1 4.6 0 2.3 2.3 0 0 0 3.3 1.9 2.3 2.3 0 0 1 2.3 4 2.3 2.3 0 0 0 0 3.8 2.3 2.3 0 0 1-2.3 4 2.3 2.3 0 0 0-3.3 1.9 2.3 2.3 0 0 1-4.6 0A2.3 2.3 0 0 0 6.4 17.9a2.3 2.3 0 0 1-2.3-4 2.3 2.3 0 0 0 0-3.8 2.3 2.3 0 0 1 2.3-4 2.3 2.3 0 0 0 3.3-2"/><circle cx="12" cy="12" r="3"/>';
  function segno(d: string, box: string, lato: number, tratto: number): Element {
    const t = document.createElement('template');
    t.innerHTML = '<svg width="' + lato + '" height="' + lato + '" viewBox="' + box + '" fill="none" stroke="currentColor" stroke-width="' + tratto + '" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + d + '</svg>';
    return t.content.firstElementChild!;
  }
  /** Spento solo da chi lo ha spento: nella barra Wind non copre niente. */
  const windSpento = () => { try { return localStorage.getItem('imc-mascotte') === '0'; } catch (_) { return false; } };
  /** La chat di Wind sopra la schermata dove sei, con l'argomento già scritto: finita la domanda sei ancora lì. Dalla barra invece si apre la sua pagina. */
  const conWind = () => caricaChunk('mascotte.js', () => typeof Mascotte !== 'undefined');
  const wind = (su = '') => void conWind().then(() => { Mascotte.apri(); const c = su && document.querySelector<HTMLInputElement>('.masc-corpo input'); if (c) c.value = 'Su «' + su + '»: '; }, (e: Error) => avviso('Wind non si apre: ' + e.message));
  const vaiAltro = () => { UI.altroSez = null; RamiPezzi.metti('altro', []); vai('altro'); };
  /** L'ingranaggio tiene il pallino di Drive e il puntino dell'aggiornamento, anche quando arriva a schermata ferma; il numero dei promemoria, lo stesso di Altro, sta su Calendario, dove si trovano (utente, 26/12).
   *  Chi ha nascosto Calendario lo ritrova sull'ingranaggio, con una riga in «Calendario e avvisi»: un promemoria scaduto non sparisce mai. */
  const quanti = () => Stato.tutti<Task>('task').filter(t => !t.fatto && t.scadenza && (taskScaduto(t) || t.scadenza.slice(0, 10) === ymd(oggi()))).length;
  function punto(): void {
    const n = quanti(), agg = Aggiornamento.pronto(), { sync, messaggio } = Drive.stato, b = document.querySelector('.rm-ing'); if (!b) return;
    const c = [...document.querySelectorAll('.tabbar button')].find(x => x.textContent!.includes('Cal'));
    c?.querySelector('.badge')?.remove(); c?.setAttribute('aria-label', 'Calendario' + (n ? ', ' + n + ' promemoria' : '')); if (n) c?.querySelector('.tab-ico')!.append(h('span.badge', null, String(n)));
    b.setAttribute('aria-label', 'Impostazioni' + (n && !c ? ', ' + n + ' promemoria' : '') + (agg ? ', aggiornamento pronto' : ''));
    b.replaceChildren(h('span.tab-ico', null, segno(RUOTA, '0 0 24 24', 22, 1.7), n && !c ? h('span.badge', null, String(n)) : agg ? h('span.punto-agg', { title: 'Aggiornamento pronto' }) : null),
      // Drive: il pallino della testata sta sull'angolo, se no a 360 px i pulsanti andrebbero a capo. Stessa classe: aggiornaSyncInd() lo cambia dal vivo, e il nome a voce lo segue
      sync === 'spento' ? '' : h('span.sync-ind', { id: 'rm-sy', role: 'img', 'aria-label': descrSync().testo, title: descrSync().testo }, h('span.sync-pallino.' + descrSync().cls)));
    // accesso a Drive perso: in cima a Home un tocco fa rientrare, come il pallino della testata di oggi (stesse parole, stessa funzione)
    // solo «in attesa» col messaggio chiede di rientrare: un guasto o la rete assente no. Resta finché Drive non è a posto: ogni salvataggio toglie il messaggio per 3 secondi, e la pagina ballerebbe
    if (/^[so]/.test(sync)) perso = ''; else if (messaggio && sync === 'attesa') perso = messaggio;
    document.querySelector('.rm-drive')?.remove();
    if (perso && UI.scheda === 'oggi') document.querySelector('main > div')?.prepend(h('button.btn.neutro.rm-drive', { onclick: () => Drive.login() }, perso));
    if (!sente) Drive.ascolta(punto); sente = true;
  }
  let sente = false, perso = '';
  let prima: Scheda = 'oggi';   // da dove si arriva all'ingranaggio: i suggerimenti sono di quella schermata
  const guida = () => conAiuti(() => Aiuti.mostra());
  /** Dopo il disegno di sempre: ciò che la barra nuova sposta. Le schermate non ancora rifatte restano quelle di oggi. */
  function dopo(app: HTMLElement): void {
    void caricaChunk('testi-rami.js', () => typeof TestiRami !== 'undefined').then(() => TestiRami.dopo(), () => undefined);   // senza: i testi di oggi
    RamiPezzi.stili(); const nome = AREE[UI.scheda]?.nome || (UI.scheda === 'altro' && !UI.altroSez ? 'Impostazioni' : ''); if (nome) app.querySelector('.testata h1')!.textContent = nome;
    const s = UI.scheda, nav = app.querySelector<HTMLElement>('.tabbar')!, tit = app.querySelector<HTMLElement>('.testata-tit')!, main = app.querySelector('main')!, inStudio = (s === 'appunti' && barra()[2][0] === 'studio') || s === 'progressi';
    const voce = (t: string) => [...nav.querySelectorAll('button')].find(x => x.textContent === t), c0 = AREE.cal!.ko ? null : voce('Calendario');
    // tenendo premuto Calendario: senza «Giorno» e «Agenda», che qui non ci sono più. Il tocco resta quello di sempre
    if (c0) { const c = c0.cloneNode(true) as HTMLElement; c.onclick = () => c0.click(); c0.replaceWith(lungo(c, () => MenuLungo.sezione('cal').filter(x => !/^[GA]/.test(x.t)), 'Calendario')); }
    const qui = (b?: Element) => { b?.classList.add('attivo'); b?.setAttribute('aria-current', 'page'); b?.prepend(h('span.tab-bolla', { 'aria-hidden': 'true' })); };
    if (inStudio) {
      const b = voce('Studio'); qui(b);
      if (!app.querySelector('.indietro')) tit.prepend(h('button.indietro', { type: 'button', onclick: () => b?.click() }, icona('sx', 20), 'Studio'));
    }
    if (!windSpento()) nav.append(lungo(h('button.rm-wind', { type: 'button', onclick: () => vai('wind' as Scheda) }, h('span.tab-ico', null, segno(WIND, '4 10 92 95', 26, 5.6)), h('span.tab-eti', null, 'Wind')), () => typeof Mascotte === 'undefined' ? [] : Mascotte.scorciatoie(), 'Wind'));
    if (s as string === 'wind') qui(nav.lastElementChild!);
    app.querySelectorAll('.sync-ind, .aiuti-btn').forEach(x => x.remove()); if (s !== 'altro' && s !== 'task') prima = s;
    // dentro un ramo: freccia e nome del livello; il «+» resta dove si aggiunge un impegno (Home e Oggi)
    const h1 = tit.querySelector('h1')!, r = RamiPezzi.testa(); h1.tabIndex = -1;
    if (r) { h1.textContent = r.t; tit.replaceChildren(h('div.rm-su', null, h('button.btn-ico.indietro', { type: 'button', 'aria-label': 'Torna a ' + r.da, onclick: () => { const i = main.querySelector<HTMLElement>('.indietro:not(.rm-su > *)'); if (i) i.click(); else RamiPezzi.su(); } }, icona('sx', 20)), h1)); if (r.t !== 'Oggi' && main.querySelector('.rm')) app.querySelector('.piu-testa')?.remove(); }
    app.querySelector('.testata-azioni')!.append(lungo(h('button.btn-ico.rm-ing', { type: 'button', id: 'rm-ing', 'aria-labelledby': 'rm-ing rm-sy', 'aria-current': s === 'altro' || s === 'task' ? 'page' : null, onclick: vaiAltro }), () => [{ t: 'Suggerimenti di questa schermata', ic: 'lampadina', f: guida }, ...MenuLungo.sezione('altro')], 'Impostazioni')); punto();
    // la schermata di un argomento (utente, 31/12): il titolo fa parte della pagina e scorre via con lei; nelle altre resta in alto
    if (main.querySelector('.rm > .rm-sc')) main.firstElementChild!.prepend(tit.parentElement!);
    if (s === 'altro' || s === 'task') { const i = tit.querySelector('.indietro'); if (i?.lastChild?.nodeType === 3) i.lastChild.textContent = 'Impostazioni'; }
  }
  return { vista, barra, dopo, punto, quanti, studia: () => void conVoci().then(() => RamiGiorno.studia(), (e: Error) => avviso(e.message)), wind: (x: string) => windSpento() ? null : () => wind(x), dove: () => RamiPezzi.via().join('/'),
    /** Una radice delle Impostazioni: i suggerimenti della schermata da cui si arriva. */
    altro: { dove: () => barra().find(x => x[0] === prima)?.[1] || 'la schermata', guida: () => { vai(prima); guida(); } } };
})();
