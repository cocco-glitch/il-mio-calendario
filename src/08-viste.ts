// ============================================================
// 06-viste.ts — Le schermate: Oggi, Calendario (giorno/settimana/mese/
// agenda), Promemoria, Note, Altro (impostazioni), Cerca.
// Ogni vista è una funzione che restituisce un elemento; `disegna()`
// (in 07-main.ts) ricostruisce la schermata a ogni cambio di dati.
// ============================================================

type Scheda = 'oggi' | 'cal' | 'studio' | 'biblioteca' | 'progressi' | 'appunti' | 'task' | 'altro' | 'cerca';
type VistaCal = 'giorno' | 'settimana' | 'mese' | 'agenda';

const UI = {
  scheda: 'oggi' as Scheda,
  vista: 'mese' as VistaCal,
  data: oggi(),                 // giorno selezionato nel calendario
  filtroTask: 'dafare' as 'dafare' | 'inbox' | 'fatti',
  qNote: '',
  tagNote: '',
  q: '',
  // 19/12 (Fase 1 punto 4, Studio a 3 viste): le viste sono Ripassa ('carte'), Piano, Progressi ('statistiche'). 'errori', 'esami' e 'schede'
  // restano nomi d'arrivo: aprono la loro vista e scorrono alla sezione (vistaStudioBase). 'syllabus' apre il Piano e la Preparazione.
  studioVista: 'piano' as 'schede' | 'carte' | 'piano' | 'errori' | 'statistiche' | 'esami' | 'syllabus' | 'materiali',
  matTipo: '' as '' | 'quiz' | 'carte' | 'lez' | 'app',   // «Studio unico»: filtro e ricerca di Studio › Materiali
  matCerca: '',
  mazzoAperto: undefined as string | undefined,
  pianoVoce: '',   // la voce aperta nella colonna di destra (schermo largo)
  progVista: 'ora' as 'ora' | 'memoria' | 'esami',   // «Studio unico» (22/12): le tre pagine di Progressi
  studioScorri: '',   // sezione da portare a schermo dopo il prossimo disegno di Studio (solo dagli ingressi con vaiStudio)
  studioPiano: '',
  bibLibro: '',      // U-061: libro da aprire dalla ricerca, letto una volta al montaggio
  bibVista: '',      // U-141 (R2): vista della Biblioteca scelta dal menu a tocco lungo, letta una volta al montaggio
  tabQ: '',
  tabOrd: '',
  studioStep: '',
  studioSub: null as string | null,
  soloPrior: false,
  pianoScorso: false,
  altroSez: null as string | null,   // v0.34: sotto-pagina di Altro
};
const ORA_PX = 52; // altezza di un'ora nella griglia oraria

function vai(scheda: Scheda, vista?: VistaCal, data?: Date): void {
  if (/^(note|appunti)$/.test(scheda) && studioNuovo()) { UI.studioVista = 'materiali'; UI.matTipo = 'app'; UI.matCerca = ''; UI.studioSub = null; UI.mazzoAperto = undefined; scheda = 'studio'; }   // «Studio unico»: gli appunti stanno in Materiali
  UI.scheda = scheda as string === 'note' ? 'appunti' : scheda;   // D10: le Note sono negli Appunti (comandi, link e stati vecchi)
  if (vista) UI.vista = vista;
  if (data) UI.data = inizioGiorno(data);
  disegna();
  guardia();   // U-144: la guardia del tasto Indietro torna dopo l'uscita mancata da Oggi
}
/** U-144: senza pilota il tasto Indietro del telefono chiudeva l'app al primo tocco. Con una voce di guardia nella cronologia
 *  Indietro chiude il foglio in cima, poi risale di una pagina («‹ …»), poi torna a Oggi; da Oggi avvisa ed esce al secondo. */
const guardia = () => history.state || history.pushState({ imcG: 1 }, '');
function guardiaIndietro(): void {
  guardia();
  addEventListener('popstate', e => {
    if (e.state) return;   // voci di altri (tutto schermo degli appunti); vale per i due aspetti (D3 parte 2)
    const d = [...document.querySelectorAll<HTMLDialogElement>('dialog[open]')].pop(), su = document.querySelector<HTMLElement>('.indietro'),
      menu = document.querySelector('.tendina-menu, .lungo-sfondo:not(.esce) > .lungo-menu') || radice().querySelector('.fig-zoom, .aiuto');   // [A-1, I5] ciò che sta in cima (menu, figura ingrandita, fumetto) si chiude per primo, con il suo Esc
    if (menu) menu.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', cancelable: true, bubbles: true }));
    else if (d) { if (d.dispatchEvent(new Event('cancel', { cancelable: true }))) d.close(); }
    else if (su) su.click();
    else if (UI.scheda !== 'oggi') vai('oggi');
    else return avviso('Ancora Indietro per uscire.');
    guardia();
  });
}
/** U-058 (R9): unico ingresso a Studio da fuori. Apre la vista `v`, chiude lo step aperto (o apre `o.sub`) e riporta il piano su oggi.
 *  Il tasto Studio della barra no: chiude lo step e resta sull'ultima vista (09-main.ts). */
function vaiStudio(v: typeof UI.studioVista, o: { piano?: string; step?: string; sub?: string } = {}): void {
  const syl = v === 'syllabus';
  if (v === 'carte' && studioNuovo()) { v = 'materiali'; UI.matTipo = 'carte'; UI.matCerca = ''; UI.mazzoAperto = undefined; }
  if (studioNuovo() && !syl && !o.sub && vistaStudioBase(v) !== 'piano') {   // «Studio unico»: errori, esami e numeri stanno in Progressi
    UI.progVista = v === 'esami' ? 'esami' : 'ora'; UI.studioSub = null; UI.studioScorri = v === 'errori' || v === 'schede' ? v : ''; vai('progressi');
    if (!UI.studioScorri) document.querySelector('main')!.scrollTop = 0;
    return;
  }
  UI.studioVista = syl ? 'piano' : v; UI.studioSub = o.sub || null; UI.pianoScorso = false;
  UI.studioScorri = vistaStudioBase(v) !== v && v !== 'materiali' && !syl ? v : '';
  if (o.piano) UI.studioPiano = o.piano;
  if (o.step) UI.studioStep = o.step;
  vai('studio');
  // 19/12: da dentro Studio (tocco prolungato, link) la vista nuova parte dall'alto, salvo la sezione da raggiungere
  if (!UI.studioScorri) { const m = document.querySelector('main'); if (m) m.scrollTop = 0; }
  if (syl) apriPreparazione();   // 19/12: il Syllabus di Studio era un doppione di Preparazione › «Copertura del syllabus»
}
/** «Studio unico» (22/12/2026, progetto diario/progetti/2026-12-22-studio-unico.md): la nuova sezione Studio, dietro l'interruttore di
 *  Altro › Studio e AI. Spenta: niente cambia. Accesa: Studio = Piano | Materiali, Progressi in barra al posto di Appunti. */
const studioNuovo = (): boolean => !!imp().strutturaNuova;
/** Una vista del chunk studio-nuovo.js: la prima volta uno scheletro, poi il disegno normale. */
function vistaNuova(f: () => HTMLElement): HTMLElement {
  if (typeof StudioNuovo !== 'undefined') return f();
  const el = h('div.pagina', null, h('section.card', null, scheletro('Carico')));
  caricaChunk('studio-nuovo.js', () => typeof StudioNuovo !== 'undefined').then(disegnaDaDati, (e: Error) => { svuota(el); el.append(h('section.card', null, vuoto('Non riesco a caricarla: ' + e.message, 'Sezione non disponibile', ['Riprova', disegna]))); });
  return el;
}
/** 19/12 (Studio a 3 viste): la vista che si disegna per un nome di Studio. Errori sta in Ripassa; Esami e Schede in Progressi. */
function vistaStudioBase(v: typeof UI.studioVista = UI.studioVista): 'carte' | 'piano' | 'statistiche' {
  return v === 'carte' || v === 'errori' ? 'carte' : v === 'statistiche' || v === 'esami' || v === 'schede' ? 'statistiche' : 'piano';
}

// ---------- Righe riusabili ----------
function orarioOcc(o: Occ, giorno?: Date): string {
  if (o.ev.tuttoIlGiorno) return 'Tutto il giorno';
  if (giorno && !stessoGiorno(o.inizio, giorno) && !stessoGiorno(o.fine, giorno)) return 'Tutto il giorno';
  if (giorno && !stessoGiorno(o.inizio, giorno)) return 'fino alle ' + hm(o.fine);
  if (giorno && !stessoGiorno(o.fine, giorno)) return 'dalle ' + hm(o.inizio);
  return hm(o.inizio) + ' – ' + hm(o.fine);
}
function rigaOcc(o: Occ, giorno?: Date): HTMLElement {
  const fatte = (o.ev.checklist || []).filter(v => v.fatto).length, tot = (o.ev.checklist || []).length;
  return lungo(h('button.voce-lista', { onclick: () => apriEvento(o.ev, o) },
    h('span.barra', { style: { background: coloreEvento(o.ev) } }),
    h('span.voce-corpo', null,
      h('span.voce-titolo', null, o.ev.titolo),
      h('span.voce-sotto', null, orarioOcc(o, giorno),
        o.ev.luogo ? [' · ', o.ev.luogo] : null,
        tot ? ' · ' + fatte + '/' + tot + ' ✓' : null),
    ),
    o.ev.rrule ? h('span.tenue', { title: testoRicorrenza(o.ev.rrule) }, icona('ripeti', 16)) : null,
    minutiAvvisi(o.ev).length ? h('span.tenue', null, icona('campana', 16)) : null,
    (o.ev.allegati || []).length ? h('span.tenue', null, '📎') : null,
  ), () => MenuLungo.evento(o.ev, o), o.ev.titolo);
}
function etichettaScadenza(t: Task): string {
  if (!t.scadenza) return '';
  const d = daDt(t.scadenza);
  return dataRelativa(d) + (t.scadenza.length > 10 ? ' ' + hm(d) : '');
}
/** `inAgenda` (19/12, Agenda di oggi): data e ora di oggi le dice già la colonna dell'ora, sotto resta solo la ricorrenza. */
function rigaTask(t: Task): HTMLElement { return rigaTaskIn(t, false); }   // usata anche in .map(): niente secondo parametro
function rigaTaskIn(t: Task, inAgenda: boolean): HTMLElement {
  const scad = taskScaduto(t), data = !(inAgenda && t.scadenza && t.scadenza.slice(0, 10) === ymd(new Date()));
  return h('div.voce-lista.task' + (t.fatto ? '.fatto' : ''), null,
    h('button.spunta' + (t.fatto ? '.on' : ''), {
      'aria-label': t.fatto ? 'Segna da fare' : 'Segna fatto',
      style: { '--c': coloreEvento(t) },
      onclick: () => spuntaTask(t),
    }, t.fatto ? segnoSpunta() : ''),
    lungo(h('button.voce-corpo', { onclick: () => apriTask(t) },
      h('span.voce-titolo', null, t.priorita ? h('span.prio.p' + t.priorita, null, '!'.repeat(t.priorita) + ' ') : null, t.titolo),
      (t.scadenza && data || t.rrule) ? h('span.voce-sotto' + (scad ? '.scaduto' : ''), null, data ? etichettaScadenza(t) : null, t.rrule ? (data ? ' · ' : '') + testoRicorrenza(t.rrule) : null) : null,
    ), () => MenuLungo.task(t), t.titolo),
  );
}
/** U-101 (09/12): stato vuoto unico dell'app. Solo testo = riga tenue (attese, «Cerco…»); con un titolo = blocco centrato `.stato-vuoto`
 *  (titolo, spiegazione e, se c'è, l'azione principale piena: mai un pulsante pieno disattivato). */
function vuoto(testo: string, titolo?: string, azione?: [string, () => void]): HTMLElement {
  return titolo ? h('div.vuoto.stato-vuoto', null, h('strong', null, titolo), h('span', null, testo), azione ? h('button.btn', { type: 'button', onclick: azione[1] }, azione[0]) : null)
    : h('div.vuoto', null, testo);
}
function scheda(titolo: string, ...corpo: Figlio[]): HTMLElement {
  return h('section.card', null, h('h2.card-titolo', null, titolo), corpo);
}
function taskDelGiorno(g: Date): Task[] {
  const k = ymd(g);
  return Stato.tutti<Task>('task').filter(t => !t.fatto && t.scadenza && t.scadenza.slice(0, 10) === k && categoriaVisibile(t.categoriaId)).sort(ordinaTask);
}

// ---------- OGGI (Home/Dashboard) ----------
// 19/12 (Fase 1 della critica, punto 1, scelte dell'utente): Oggi ha 3 elementi fissi, disegnati una volta sola.
//  1. Riepilogo: esame, ripassi, step di oggi e righello del piano (prima in OggiPilota, dopo il disegno).
//  2. «Adesso» (07-studiaora.ts): l'unico pulsante pieno; dentro anche quiz da riprendere, mattino e fine giornata.
//  3. Agenda di oggi: impegni e promemoria in un solo elenco per ora, col campo «Chiedi o aggiungi» in testa.
// Tolti: i riquadri configurabili (ordine e visibilità in Aspetto), Tempo di studio (Studio › Statistiche), Schede da rifare
// (Studio › Errori), Ripassa (Studio › Ripassa, dalla tessera), Appunto di oggi (Appunti), il secondo campo «+ Promemoria veloce».
function vistaOggi(): HTMLElement {
  const g = oggi(), testa = h('div.oggi-testa', null, maiuscola(fmt(g, { weekday: 'long', day: 'numeric', month: 'long' })));
  // v0.58.6 (U10) → 19/12: chi non ha ancora nessun dato vede «Inizia in 3 passi» al posto di «Adesso» (l'unico posto della guida)
  const vuotoTotale = !Studio.pkStep().length && !Studio.pkPiani().length && !CodaRipasso.conta()
    && !['evento', 'task', 'nota', 'appunto', 'mazzo', 'mappa'].some(t => Stato.tutti<Rec>(t).some(r => !r.deleted));
  // «Studio unico» (22/12): via le tre tessere; esame e ritardo in una riga, i ripassi di oggi qui (prima in Studio › Ripassa)
  if (studioNuovo() && !vuotoTotale) return h('div.pagina.oggi', null, testa, statoStudio(), ...avvisiOggi(), widgetStudiaOra(), widgetRipassa(), agendaOggi(g));
  return h('div.pagina.oggi', null, testa,
    vuotoTotale ? null : riepilogoOggi(),
    vuotoTotale ? iniziaIn3Passi() : widgetStudiaOra(),
    agendaOggi(g));
}

const esameVicino = () => esamiNoti().filter(e => giorniA(e.data) >= 0).sort((a, b) => a.data < b.data ? -1 : 1)[0];
/** Gli step di oggi: [fatti, tutti, da quanti piani, anche quelli che non si contano]. */
function stepDiOggi(): [number, number, number, number] { const v = studioDiOggi().filter(x => x.fatto !== undefined); return [v.filter(x => x.fatto).length, v.length, new Set(v.map(x => x.p.id)).size, Studio.vociDelGiorno(oggi()).filter(x => eStudio(x.v)).length]; }
/** «Studio unico»: «Fisiologia, esame tra 20 giorni · 0 di 2 step oggi · 1 in ritardo» (D3), e si va al Piano. Senza niente da dire non c'è.
 *  Ogni pezzo va a capo intero, col suo puntino. */
function statoStudio(): HTMLElement | null {
  const es = esameVicino(), n = es ? giorniA(es.data) : 0, r = Studio.pkPiani().length ? Studio.inRitardo().length : 0, [f, tot, np] = stepDiOggi();
  const p = [es ? h('span', null, es.nome + ', esame ' + (n ? 'tra ' + plurale(n, 'giorno', 'giorni') : 'oggi')) : null, tot ? h('span', null, f + ' di ' + tot + ' step oggi' + (np > 1 ? ', tutti i piani' : '')) : null,
    r ? h('span.in-ritardo', null, r + (tot ? '' : ' step') + ' in ritardo') : null].filter(Boolean) as HTMLElement[];
  return p.length ? h('button.btn-testo.og-stato', { type: 'button', onclick: () => vaiStudio('piano') }, p.flatMap((x, i) => i ? [' · ', x] : [x])) : null;
}
/** Righe che compaiono solo quando servono, con e senza tessere. */
function avvisiOggi(): (HTMLElement | null)[] {
  const modo = modalitaEsame();
  // 19/12 (tetto per persona, allineamento b): nei giorni oltre soglia una riga sotto le tessere; «Tieni così» nel piano la nasconde
  return [PianiAI.caricoGiorno(ymd(oggi())),
    // la Modalità esame cambia qualcosa solo negli ultimi 3 giorni (niente carte nuove, 07-carte.ts): solo allora si dice
    // 22/12: un esame appena fatto prende il posto di questa riga (com'è andato, poi il voto)
    rigaEsito() || (modo !== null && modo <= 3 ? h('div.oggi-modo', { role: 'status' }, h('span', null, 'Modalità esame: niente carte nuove, solo ripasso.'),
      h('button.btn-testo', { onclick: () => { const i = imp(); i.modoEsame = 'no'; Stato.salva(i); avviso('Modalità esame spenta: la riattivi da Altro › Studio e AI.'); } }, 'Spegni')) : null), avvisoTolti()];
}

/** Elemento 1: tre tessere (esame, ripassi, step di oggi) e il righello del piano in corso. Solo lettura. */
function riepilogoOggi(): HTMLElement {
  const es = esameVicino();
  const rip = CodaRipasso.conta();
  const [fatte, step, , previste] = stepDiOggi();
  const ritardo = Studio.pkPiani().length ? Studio.inRitardo().length : 0;
  // 14/12 effetti: la cifra cambiata dall'ultimo disegno scorre (rullo); la chiave è la tessera
  const tessera = (k: string, cifra: string, eti: string, f: () => void, pieno = 0, sotto: HTMLElement | null = null, aria = '') => h('button.og-tessera', { type: 'button', onclick: f, ...(aria ? { 'aria-label': aria, title: aria } : {}) },
    h('b', null, rullo('og-' + k, cifra)), h('span', null, eti), sotto, pieno ? h('i.og-barra', { style: { '--og': Math.round(pieno * 100) + '%' } }) : null);
  const oggiK = ymd(oggi()), estremi = (q: PkPiano) => q.giorni.map(x => x.data).filter(Boolean).sort();
  // righello: il piano in corso che finisce prima (l'esame più vicino); stesso disegno del Piano (barraRighello)
  const piano = Studio.pianiAttivi().filter(q => { const e = estremi(q); return e.length > 1 && e[e.length - 1] >= oggiK; })
    .sort((a, b) => { const x = estremi(a), y = estremi(b); return x[x.length - 1] < y[y.length - 1] ? -1 : 1; })[0];
  return h('div.og-riepilogo', { role: 'group', 'aria-label': 'Riepilogo di oggi' }, piano ? barraRighello(piano) : null,
    // l'esame apre «Preparazione» (com'è messa la preparazione per quell'esame); tutti gli esami in Studio › Altro › Esami
    // tocco prolungato: lo stesso menu dell'esame di prima (Modifica l'esame … Elimina…)
    es ? lungo(tessera('esame', giorniA(es.data) === 0 ? 'Oggi' : giorniA(es.data) + ' gg', 'all’esame', () => apriPreparazione(), 0, null,
      es.nome + ', ' + (giorniA(es.data) === 0 ? 'oggi' : 'fra ' + plurale(giorniA(es.data), 'giorno', 'giorni')) + ': apri la preparazione'), () => MenuLungo.esame(Stato.prendi<Esame>(es.id || '')), es.nome)
      : tessera('esame', '—', 'nessun esame', () => vaiStudio('esami')),
    tessera('ripassi', rip ? String(rip) : '✓', rip === 1 ? 'ripasso' : rip ? 'ripassi' : 'ripassi in pari', () => vaiStudio('carte')),
    step ? tessera('step', fatte + '/' + step, 'step di oggi', () => vaiStudio('piano'), fatte / step, ritardo ? h('span.og-ritardo', null, ritardo + ' in ritardo') : null)
      : tessera('step', previste ? String(previste) : '—', previste ? 'in programma' : Studio.pkPiani().length ? 'niente oggi' : 'nessun piano', () => vaiStudio('piano'), 0, ritardo ? h('span.og-ritardo', null, ritardo + ' in ritardo') : null),
    ...avvisiOggi());
}

/** Elemento 3: impegni e promemoria di oggi in un solo elenco per ora. Prima gli scaduti, poi quelli di tutto il giorno, poi per ora;
 *  i promemoria senza ora in fondo. Dalle 19 l'ultima riga dice cosa c'è domani. */
function agendaOggi(g: Date): HTMLElement {
  // 26/12 (6g.1.bt): simulazioni, verifiche e revisioni del piano per prime (l'elenco è corto); fatte, in fondo
  const prove = studioDiOggi().filter(x => x.prova), prova = (x: VoceOggi) => {
    const et = etichettaProva(x);
    return riga({ ora: x.v.min ? x.v.min + ' min' : '', peso: 0, el: lungo(h('button.voce-lista', { onclick: () => apriVoceGiorno(x) }, h('span.barra', { style: { background: 'var(--tenue)' } }),
      h('span.voce-corpo', null, h('span.voce-titolo', null, (x.fatto ? '✓ ' : '') + et))), () => voceAvviabile(x.v) ? MenuLungo.esame() : [], et) });
  };
  const k = ymd(g), aperti = Stato.tutti<Task>('task').filter(t => !t.fatto && t.scadenza);
  const scaduti = aperti.filter(t => taskScaduto(t) && t.scadenza!.slice(0, 10) !== k).sort(ordinaTask);
  type Riga = { ora: string; peso: number; el: HTMLElement; scaduto?: boolean };
  const righe: Riga[] = [
    ...occorrenzeDelGiorno(g).map(o => { const intero = o.ev.tuttoIlGiorno || !stessoGiorno(o.inizio, g);
      return { ora: intero ? '' : hm(o.inizio), peso: intero ? 1 : 2 + o.inizio.getHours() * 60 + o.inizio.getMinutes(), el: rigaOcc(o, g) }; }),
    ...aperti.filter(t => t.scadenza!.slice(0, 10) === k).sort(ordinaTask).map(t => { const d = daDt(t.scadenza!), conOra = t.scadenza!.length > 10;
      return { ora: conOra ? hm(d) : '', peso: conOra ? 2 + d.getHours() * 60 + d.getMinutes() : 5000, el: rigaTaskIn(t, true), scaduto: taskScaduto(t) }; }),
  ].sort((a, b) => a.peso - b.peso);
  const riga = (r: Riga) => h('div.ag-riga', null, h('span.ag-ora' + (r.scaduto ? '.scaduto' : ''), null, r.scaduto ? 'scaduto' : r.ora), r.el);
  const domani = piuGiorni(g, 1), nDomani = new Date().getHours() >= 19 ? occorrenzeDelGiorno(domani).length : 0;
  // 19/12 (Oggi ≤ 719 px a 360×780, scelta dell'utente): l'elenco occupa al più 4 righe. Con 4 voci si vedono tutte; da 5 in su
  // 3 voci (gli scaduti per primi) e «Altri N nel calendario», che apre il giorno. Con 4 voci + la riga la mattina erano 722 px.
  // «Domani» sta nella riga del titolo (prima una riga sua, 46 px).
  const tutte = [...prove.filter(x => !x.fatto).map(prova), ...scaduti.map(t => riga({ ora: '', peso: 0, el: rigaTaskIn(t, true), scaduto: true })), ...righe.map(riga), ...prove.filter(x => x.fatto).map(prova)];
  const viste = tutte.length > AGENDA_OGGI_RIGHE ? AGENDA_OGGI_RIGHE - 1 : tutte.length, altre = tutte.length - viste;
  const titolo = h('h2.card-titolo', null, 'Agenda di oggi');
  return h('section.card.agenda-oggi', { 'aria-label': 'Agenda di oggi' },
    nDomani ? h('div.ag-testa', null, titolo, h('button.btn-testo.ag-domani', { type: 'button', onclick: () => vai('cal', 'giorno', domani) }, 'Domani: ' + plurale(nDomani, 'impegno', 'impegni'), icona('dx', 16))) : titolo,
    campoRapido(),
    tutte.length ? h('div.ag-lista', null, tutte.slice(0, viste),
      altre ? h('button.btn-testo.ag-altre', { type: 'button', onclick: () => vai('cal', 'giorno', g) }, 'Altri ' + altre + ' nel calendario', icona('dx', 16)) : null)
      : vuoto('Niente in agenda. Scrivi sopra un impegno o un promemoria.'));
}
const AGENDA_OGGI_RIGHE = 4;

/** 04/12 (A1, simulazione studente) → 19/12: la guida libro → piano → studio, solo in Oggi e solo finché non c'è nessun dato. */
function iniziaIn3Passi(): HTMLElement {
  const conPiano = Studio.pkPiani().length > 0;   // anche i piani «ai_neuro» sono pacchetti-piano
  const conLibro = libriScelta().length > 0;   // U-052: un PDF «non salvato» non fa il passo 1
  const passo = (n: string, titolo: string, testo: string, fatto: boolean, azione: HTMLElement | null) =>
    h('li.primo-passo' + (fatto ? '.fatto' : ''), null, h('strong', null, (fatto ? '✓ ' : n + ' ') + titolo), h('div.tenue.piccolo', null, testo), fatto ? null : azione);
  return h('section.scheda.primi-passi.inizia-3', { 'aria-label': 'Inizia in 3 passi' },
    h('h2', null, 'Inizia in 3 passi'),
    h('ol', null,
      passo('1.', 'Aggiungi il libro', 'Il PDF del manuale nella Biblioteca: l’indice e le pagine li leggo io.', conLibro, h('button.btn', { onclick: () => vai('biblioteca') }, icona('libri', 18), ' Apri la Biblioteca')),
      passo('2.', 'Crea il piano', 'Dal libro e dal programma d’esame: scegli data e ore, il resto lo calcolo io.', conPiano, h('button.btn' + (conLibro ? '' : '.neutro'), { onclick: () => scegliPiano() }, icona('piu', 18), ' Crea piano')),
      passo('3.', 'Studia ogni giorno', 'Qui in Oggi trovi la sessione del piano con quiz e ripassi.', false, null)),
    h('div.bottoni', null, h('button.btn-testo', { onclick: () => editorCorso() }, 'Preferisci i corsi? + Nuovo corso')));
}

// ---------- CALENDARIO ----------
function titoloCal(): string {
  const d = UI.data;
  if (UI.vista === 'mese') return maiuscola(fmt(d, { month: 'long', year: 'numeric' }));
  if (UI.vista === 'giorno') return maiuscola(fmt(d, { weekday: 'short', day: 'numeric', month: 'long' }));
  if (UI.vista === 'settimana') {
    const a = lunedi(d), b = piuGiorni(a, 6);
    return a.getDate() + (a.getMonth() !== b.getMonth() ? ' ' + fmt(a, { month: 'short' }) : '') + ' – ' + b.getDate() + ' ' + fmt(b, { month: 'short', year: 'numeric' });
  }
  return stessoGiorno(d, oggi()) ? 'Da oggi' : 'Dal ' + fmt(d, { day: 'numeric', month: 'short' });   // U-145: l'Agenda dice da quando parte
}
function spostaCal(dir: number): void {
  const d = UI.data;
  if (UI.vista === 'mese') UI.data = new Date(d.getFullYear(), d.getMonth() + dir, Math.min(d.getDate(), new Date(d.getFullYear(), d.getMonth() + dir + 1, 0).getDate()));
  else if (UI.vista === 'settimana') UI.data = piuGiorni(d, 7 * dir);
  else if (UI.vista === 'giorno') UI.data = piuGiorni(d, dir);
  else UI.data = piuGiorni(d, 30 * dir);
  disegna();
}

function vistaCalendario(): HTMLElement {
  const viste: [VistaCal, string][] = [['giorno', 'Giorno'], ['settimana', 'Settimana'], ['mese', 'Mese'], ['agenda', 'Agenda']];
  // U-145: l'input data nasce al tocco del titolo (sempre presente contava come bersaglio da 18 px in `aspetto`)
  const salta = (e: Event) => {
    document.querySelectorAll('.cal-salta').forEach(x => x.remove());
    const i = h('input.cal-salta', { type: 'date', value: ymd(UI.data), tabindex: '-1', 'aria-hidden': 'true', onchange: () => { if (i.value) { UI.data = daYmd(i.value); disegna(); } } }) as HTMLInputElement;
    (e.currentTarget as HTMLElement).after(i); try { i.showPicker(); } catch (_) { i.focus(); }
  };
  const barra = h('div.cal-barra', null,
    h('div.cal-nav', null,
      h('button.btn-ico', { 'aria-label': 'Precedente', onclick: () => spostaCal(-1) }, icona('sx')),
      // U-145: il titolo apre il calendario per andare a una data (prima tornava a oggi, doppione di «Oggi»)
      h('button.cal-titolo', { title: 'Vai a una data', 'aria-label': titoloCal() + ': vai a una data', onclick: salta }, titoloCal()),
      // [A-16] prima della freccia: comparendo dopo, la spostava e il secondo di due tocchi rapidi cadeva su «Oggi»
      stessoGiorno(UI.data, oggi()) ? null : h('button.btn-testo', { onclick: () => { UI.data = oggi(); disegna(); } }, 'Oggi'),
      h('button.btn-ico', { 'aria-label': 'Successivo', onclick: () => spostaCal(1) }, icona('dx')),
    ),
    h('div.segmenti', { role: 'tablist' }, viste.map(([v, t]) =>
      h('button' + (UI.vista === v ? '.attivo' : ''), { role: 'tab', 'aria-selected': String(UI.vista === v), onclick: () => { UI.vista = v; disegna(); } }, t))),
  );
  const corpo = UI.vista === 'mese' ? vistaMese() : UI.vista === 'agenda' ? vistaAgenda() : vistaGriglia(UI.vista === 'giorno' ? 1 : 7);
  const el = h('div.pagina.cal', null, barra, campoRapido(), corpo);   // U-143: lo stesso campo rapido in tutte le viste

  // Scorrimento orizzontale col dito per cambiare periodo.
  // U-017: non se lo stesso tocco ha trascinato un evento (prima l'evento si spostava e cambiava anche la settimana)
  let x0 = 0, y0 = 0, t0 = 0;
  el.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; t0 = performance.now(); }, { passive: true });
  el.addEventListener('touchend', e => {
    if (ultimoTrascino >= t0) return;
    const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0;
    if (Math.abs(dx) > 70 && Math.abs(dx) > Math.abs(dy) * 2) spostaCal(dx < 0 ? 1 : -1);
  }, { passive: true });
  return el;
}

/** Raggruppa le occorrenze per giorno ('YYYY-MM-DD'), contando anche gli eventi su più giorni. */
function perGiorno(da: Date, a: Date): Map<string, Occ[]> {
  const m = new Map<string, Occ[]>();
  for (const o of occorrenzeTra(da, a)) {
    let g = inizioGiorno(o.inizio < da ? da : o.inizio);
    const ultimo = o.fine > a ? a : o.fine;
    do {
      const k = ymd(g);
      if (!m.has(k)) m.set(k, []);
      m.get(k)!.push(o);
      g = piuGiorni(g, 1);
    } while (g < ultimo);
  }
  return m;
}

/** v0.57 (BP6 · INP): la cella del mese mostra ~12 caratteri; tagliare prima evita di impaginare testo invisibile
 *  (al primo disegno la sagomatura del testo delle chip costava ~80 ms con CPU 4×). Il titolo intero resta nel dettaglio del giorno. */
const chipMese = (t: string) => t.length > 18 ? t.slice(0, 17) + '…' : t;   // P0-6: il taglio si vede
const codMese = (t: string) => /^\S{1,5} \d/.test(t) ? '.cod' : '';   // I1: «Chi 4.3» tagliato a «Chi 4» sarebbe un altro argomento: qui, se non sta, «…»
function vistaMese(): HTMLElement {
  const primo = new Date(UI.data.getFullYear(), UI.data.getMonth(), 1);
  const inizio = lunedi(primo);
  const giorniMese = new Date(primo.getFullYear(), primo.getMonth() + 1, 0).getDate();
  const settimane = Math.ceil((((primo.getDay() + 6) % 7) + giorniMese) / 7);
  const fine = piuGiorni(inizio, settimane * 7);
  const mappa = perGiorno(inizio, fine);
  const griglia = h('div.mese', { style: { '--righe': String(settimane) } });
  GIORNI_BREVI.forEach(n => griglia.appendChild(h('div.mese-eti', null, n)));
  for (let i = 0; i < settimane * 7; i++) {
    const g = piuGiorni(inizio, i);
    const occ = mappa.get(ymd(g)) || [];
    const nTask = taskDelGiorno(g).length;
    const cls = (g.getMonth() !== primo.getMonth() ? '.fuori' : '') + (stessoGiorno(g, oggi()) ? '.oggi' : '') + (stessoGiorno(g, UI.data) ? '.sel' : '');
    griglia.appendChild(lungo(h('button.mese-cella' + cls, {
      'aria-label': dataLunga(g) + ', ' + plurale(occ.length, 'impegno', 'impegni') + (occ.length ? ': ' + occ.slice(0, 4).map(o => o.ev.titolo).join(', ') : ''),
      onclick: () => { if (stessoGiorno(g, UI.data)) vai('cal', 'giorno', g); else { UI.data = g; disegna(); } },
    },
      h('span.mese-num', null, String(g.getDate())),
      Studio.vociDelGiorno(g).slice(0, 2).map(x => h('span.mese-chip.studio' + codMese(x.v.speciale ? '' : Studio.etichetta(x.v.k)), { style: { '--c': x.v.speciale ? '#7c8597' : coloreChiave(x.v.k) }, title: x.v.speciale ? x.v.t : Studio.etichetta(x.v.k) }, chipMese(x.v.speciale ? x.v.t : Studio.etichetta(x.v.k)))),
      occ.slice(0, 2).map(o => h('span.mese-chip' + codMese(o.ev.titolo), { style: { '--c': coloreEvento(o.ev) }, title: o.ev.titolo }, chipMese(o.ev.titolo))),
      occ.length > 2 ? h('span.mese-altro', null, '+' + (occ.length - 2)) : null,
      nTask ? h('span.mese-task', { title: nTask + ' promemoria' }) : null,
    ), () => MenuLungo.giorno(g), dataLunga(g)));
  }
  // Sotto la griglia: dettaglio del giorno selezionato.
  const occSel = occorrenzeDelGiorno(UI.data), taskSel = taskDelGiorno(UI.data);
  return h('div', null, griglia,
    h('div.card.giorno-sel', null,
      h('div.card-titolo.riga-tra', null, h('span', null, dataLunga(UI.data)),
        h('button.btn-testo', { onclick: () => vai('cal', 'giorno', UI.data) }, 'Apri giorno')),
      Studio.vociDelGiorno(UI.data).map(rigaStudio), occSel.map(o => rigaOcc(o, UI.data)), taskSel.map(rigaTask),
      !occSel.length && !taskSel.length && !Studio.vociDelGiorno(UI.data).length ? vuoto('Niente in programma.') : null,
    ));
}

/** Dispone gli eventi sovrapposti in colonne affiancate. U-019: generica, così le sessioni del piano entrano nella stessa impaginazione. */
function impagina<T extends { inizio: Date; fine: Date }>(occ: T[], giorno: Date): { o: T; s: number; e: number; col: number; ncol: number; gr: number }[] {
  const voci = occ.map(o => {
    const s = minutoDelGiorno(o.inizio, giorno), e = minutoDelGiorno(o.fine, giorno);   // U-015: minuti d'orologio, non ms dalla mezzanotte
    return { o, s, e: Math.max(e, s + 24), col: 0, ncol: 1, gr: 0 };
  }).sort((a, b) => a.s - b.s || b.e - a.e);
  let gruppo: typeof voci = [], fineGruppo = -1, ng = 0;
  const chiudi = () => { const n = Math.max(...gruppo.map(v => v.col)) + 1; gruppo.forEach(v => { v.ncol = n; v.gr = ng; }); ng++; gruppo = []; fineGruppo = -1; };
  for (const v of voci) {
    if (gruppo.length && v.s >= fineGruppo) chiudi();
    const usate = new Set(gruppo.filter(x => x.e > v.s).map(x => x.col));
    let c = 0; while (usate.has(c)) c++;
    v.col = c; gruppo.push(v); fineGruppo = Math.max(fineGruppo, v.e);
  }
  if (gruppo.length) chiudi();
  return voci;
}

function vistaGriglia(nGiorni: number): HTMLElement {
  const primo = nGiorni === 1 ? UI.data : lunedi(UI.data);
  const giorni: Date[] = []; for (let i = 0; i < nGiorni; i++) giorni.push(piuGiorni(primo, i));
  const mappa = perGiorno(primo, piuGiorni(primo, nGiorni));
  const col = { gridTemplateColumns: '44px repeat(' + nGiorni + ', minmax(0, 1fr))' };

  const testa = h('div.gr-testa', { style: col }, h('span'), giorni.map(g =>
    h('button.gr-giorno' + (stessoGiorno(g, oggi()) ? '.oggi' : ''), { onclick: () => vai('cal', 'giorno', g) },
      h('span.gr-sett', null, GIORNI_BREVI[(g.getDay() + 6) % 7]), h('span.gr-num', null, String(g.getDate())))));

  const lungo = (o: Occ) => o.ev.tuttoIlGiorno || o.fine.getTime() - o.inizio.getTime() >= 86400000;
  const orariLungo = (o: Occ, g: Date) => o.ev.tuttoIlGiorno ? '' : [stessoGiorno(g, o.inizio) ? 'dalle ' + hm(o.inizio) : '', stessoGiorno(g, o.fine) ? 'fino alle ' + hm(o.fine) : ''].filter(Boolean).join(' ');
  const fascia = h('div.gr-fascia', { style: col }, h('span.gr-fascia-eti', null, 'giorno'), giorni.map(g => {
    const occ = (mappa.get(ymd(g)) || []).filter(lungo);
    // 19/12: prima gli eventi, poi gli step del piano, poi i promemoria. In settimana il pilota (07-calpilota.ts) mostra 2 voci + «+N»:
    // con gli step davanti, un esame o un viaggio «tutto il giorno» finiva sempre dietro il «+N»
    return h('div.gr-fascia-col', null,
      occ.map(o => { const q = orariLungo(o, g);   // U-148: un evento di più giorni con orari dice da quando e fino a quando
        return h('button.mese-chip', { style: { '--c': coloreEvento(o.ev) }, title: o.ev.titolo + (o.ev.tuttoIlGiorno ? '' : ' · da ' + dataBreve(o.inizio) + ' ' + hm(o.inizio) + ' a ' + dataBreve(o.fine) + ' ' + hm(o.fine)), onclick: () => apriEvento(o.ev, o) }, o.ev.titolo, q ? h('span.gr-ev-ora', null, ' ' + q) : null); }),
      Studio.vociDelGiorno(g).filter(x => !(x.v as any).ora).map(x => h('button.mese-chip.studio', { style: { '--c': x.v.speciale ? '#7c8597' : coloreChiave(x.v.k) }, title: x.v.speciale ? x.v.t : Studio.etichetta(x.v.k), onclick: () => rigaStudio(x).click() }, x.v.speciale ? x.v.t : Studio.etichetta(x.v.k) + (nGiorni === 1 ? ' · ' + x.v.t : ''))),
      taskDelGiorno(g).map(t => h('button.mese-chip.task', { style: { '--c': coloreEvento(t) }, title: t.titolo, onclick: () => apriTask(t) }, '○ ' + t.titolo)));
  }));

  // U-070: colonne per gruppo di sovrapposti che stanno a 24 px (larghezza dalla pagina di adesso; nel giorno nessun limite)
  const maxCol = nGiorni === 1 ? Infinity : Math.max(1, Math.floor(((document.querySelector('main')?.clientWidth || innerWidth) - 44) / nGiorni / 24));
  const ore = h('div.gr-ore'); for (let i = 1; i < 24; i++) ore.appendChild(h('span', { style: { top: i * ORA_PX + 'px' } }, pad2(i) + ':00'));
  const corpo = h('div.gr-corpo', { style: { ...col, height: 24 * ORA_PX + 'px', '--ora': ORA_PX + 'px' } }, ore, giorni.map(g => {
    const colonna = h('div.gr-col' + (stessoGiorno(g, oggi()) ? '.oggi' : ''), {
      onclick: (e: MouseEvent) => {
        if (e.target !== colonna) return;
        // tocco su uno spazio vuoto: nuovo evento a quell'ora (arrotondata alla mezz'ora)
        const min = Math.floor((e.offsetY / ORA_PX) * 2) * 30;
        const d = new Date(g); d.setHours(0, min, 0, 0);
        apriEvento(undefined, undefined, { inizio: d, tuttoIlGiorno: false });
      },
    });
    // U-019 (08/12): eventi e sessioni del piano AI in UNA impaginazione; prima le sessioni erano larghe tutta la colonna
    // e disegnate dopo, sopra gli eventi che coprivano
    const blocchi: { inizio: Date; fine: Date; o?: Occ; x?: any }[] = (mappa.get(ymd(g)) || []).filter(o => !lungo(o)).map(o => ({ ...o, o }));
    for (const x of Studio.vociDelGiorno(g)) {   // B1: sessioni del piano AI al loro orario
      const v: any = x.v; if (!v.ora) continue;
      const i = daDt(ymd(g) + 'T' + v.ora);
      blocchi.push({ inizio: i, fine: new Date(+i + (v.min || 0) * 6e4), x });   // senza minuti: il riquadro più basso, non una data non valida
    }
    // U-070: per gruppo di sovrapposti al massimo le colonne larghe 24 px (D5.8); le voci in più vanno in un «+N» che apre il giorno.
    // A 360 px la colonna della settimana è ~38 px: il gruppo diventa un riquadro col numero (prima 6 eventi = 6 colonne da 6 px)
    const extra = new Map<number, { s: number; e: number; n: number; tot: number }>();
    for (const b of impagina(blocchi, g)) {
      const n = Math.min(b.ncol, maxCol);
      if (b.ncol > n && b.col >= n - 1) { const q = extra.get(b.gr) || { s: b.s, e: b.e, n, tot: 0 }; q.s = Math.min(q.s, b.s); q.e = Math.max(q.e, b.e); q.tot++; extra.set(b.gr, q); continue; }
      const { o, x } = b.o, v = x && x.v, breve = b.e - b.s < 45;
      const el = h('button.gr-ev' + (breve ? '.breve' : ''), {
        style: { top: (b.s / 60) * ORA_PX + 'px', height: Math.max(20, ((b.e - b.s) / 60) * ORA_PX - 2) + 'px', left: (b.col / n) * 100 + '%', width: 'calc(' + 100 / n + '% - 2px)', '--c': o ? coloreEvento(o.ev) : v.speciale ? '#7c8597' : coloreChiave(v.k) },
        onclick: (e: Event) => { e.stopPropagation(); o ? apriEvento(o.ev, o) : rigaStudio(x).click(); },
      }, o ? [h('span.gr-ev-tit', null, o.ev.titolo), breve ? null : h('span.gr-ev-ora', null, hm(o.inizio) + (nGiorni === 1 ? ' – ' + hm(o.fine) : ''), o.ev.luogo && nGiorni === 1 ? ' · ' + o.ev.luogo : null), h('span.gr-maniglia', { 'aria-hidden': 'true' })]
        : [h('span.gr-ev-tit', null, (breve ? v.ora + ' ' : '') + (nGiorni === 1 ? Studio.nomeVoce(v) : v.speciale ? v.t : Studio.etichetta(v.k))), breve ? null : h('span.gr-ev-ora', null, v.ora + ' · ' + v.min + ' min')]);
      colonna.appendChild(o ? trascinabile(el, o, nGiorni) : el);
    }
    for (const q of extra.values()) {
      const h0 = pad2(Math.floor(q.s / 60)) + ':' + pad2(q.s % 60);
      colonna.appendChild(h('button.gr-ev.gr-piu', {
        style: { top: (q.s / 60) * ORA_PX + 'px', height: Math.max(20, ((q.e - q.s) / 60) * ORA_PX - 2) + 'px', left: ((q.n - 1) / q.n) * 100 + '%', width: 'calc(' + 100 / q.n + '% - 2px)' },
        'aria-label': (q.n === 1 ? q.tot + ' voci sovrapposte' : 'Altre ' + q.tot + ' voci') + ' dalle ' + h0 + ': apri il giorno',
        onclick: (e: Event) => { e.stopPropagation(); vai('cal', 'giorno', g); },
      }, (q.n === 1 ? '' : '+') + q.tot));
    }
    if (stessoGiorno(g, oggi())) {
      const ora = new Date();
      colonna.appendChild(h('div.gr-adesso', { style: { top: ((ora.getHours() * 60 + ora.getMinutes()) / 60) * ORA_PX + 'px' } }));
    }
    return colonna;
  }));
  return h('div.griglia' + (nGiorni === 1 ? '.uno' : ''), null, testa, fascia, h('div.gr-scroll', null, corpo));
}

/** v0.80.2: l'agenda si allunga scorrendo, a blocchi di 60 giorni fino a 2 anni (prima: finestra fissa di 60 giorni); il primo blocco è di 14 (U-020).
 *  Quanti giorni sono caricati resta in memoria finché non cambia il giorno di partenza: un salvataggio ridisegna senza accorciarla. */
// U-020 (R3): il primo disegno ha 14 giorni (prima 60 nello stesso compito del tocco: 206–278 ms con CPU 4×);
// il resto arriva al fotogramma dopo, scorrendo o con «Mostra i giorni successivi»
// 08/12 (resto di U-020): i blocchi si fermano anche a un tetto di VOCI. Con giornate piene (dataset di `prestazioni`: ~15 voci
// al giorno) 14 giorni erano 1.700 nodi, 10 schermate: apertura 172 ms di mediana, 3 su 7 oltre 200 (CPU 4×); e un blocco
// da 60 giorni pieni, scorrendo, ~11.000 nodi in un compito. Il giorno che supera il tetto entra intero; con dati radi
// comanda il tetto dei giorni, come prima.
const AGENDA_PRIMO = 14, AGENDA_BLOCCO = 60, AGENDA_TETTO = 730, AGENDA_VOCI_PRIMO = 40, AGENDA_VOCI_BLOCCO = 100;
let agendaCaricata = { da: '', giorni: AGENDA_PRIMO };
// P0-2 audit 17/12: un solo ascolto di scorrimento per volta. Prima ogni ridisegno (salvataggio, sync) ne aggiungeva uno che
// tratteneva la lista vecchia finché non si scorreva: +490 nodi a ridisegno, 40.860 dopo 80 ridisegni.
let agendaAscolto: AbortController | null = null;
function vistaAgenda(): HTMLElement {
  agendaAscolto?.abort(); agendaAscolto = new AbortController();
  const segnale = agendaAscolto.signal;
  const da = UI.data, chiave = ymd(da);
  // rientro da un'altra vista: la lista riparte dall'alto (lo scorrimento non si conserva), quindi dal primo blocco;
  // un ridisegno con l'Agenda aperta (salvataggio, sync) tiene invece tutti i giorni già caricati
  const rientro = (document.querySelector('main') as HTMLElement | null)?.dataset.scheda !== 'calagenda';
  const nuova = agendaCaricata.da !== chiave || rientro;
  if (nuova) agendaCaricata = { da: chiave, giorni: AGENDA_PRIMO };
  const lista = h('div.agenda');
  let agendaMese = -1;   // mese dell'ultimo giorno disegnato: i blocchi successivi proseguono la stessa lista
  const blocco = (dal: number, al: number, tetto: number) => {
    const mappa = perGiorno(piuGiorni(da, dal), piuGiorni(da, al)), giorni: HTMLElement[] = [];
    let voci = 0;
    for (let i = dal; i < al; i++) {
      const g = piuGiorni(da, i);
      const occ = mappa.get(ymd(g)) || [], tasks = taskDelGiorno(g), st = Studio.vociDelGiorno(g);
      if (!occ.length && !tasks.length && !st.length) continue;
      giorni.push(h('div.agenda-giorno' + (stessoGiorno(g, oggi()) ? '.oggi' : ''), { 'data-data': ymd(g) },   // come nel Piano
        h('button.agenda-data', { 'aria-label': fmt(g, { weekday: 'long', day: 'numeric', month: 'long' }), onclick: () => vai('cal', 'giorno', g) },
          h('span.agenda-num', null, String(g.getDate())), h('span.agenda-sett', null, fmt(g, { weekday: 'short' })),
          // allineamento al Piano (14/12): il mese solo al primo giorno della lista e quando cambia, non ripetuto in ogni giorno
          g.getMonth() !== agendaMese ? h('span.agenda-mese', null, fmt(g, { month: 'short' })) : null),
        h('div.agenda-voci', null, st.map(rigaStudio), occ.map(o => rigaOcc(o, g)), tasks.map(rigaTask))));
      agendaMese = g.getMonth();
      voci += st.length + occ.length + tasks.length;
      if (voci >= tetto) return { giorni, fine: i + 1 };
    }
    return { giorni, fine: al };
  };
  const primo = blocco(0, agendaCaricata.giorni, nuova ? AGENDA_VOCI_PRIMO : Infinity);
  agendaCaricata.giorni = primo.fine;
  aggiungi(lista, primo.giorni);
  const fine = () => {
    const ultimo = fmt(piuGiorni(da, AGENDA_TETTO - 1), { day: 'numeric', month: 'long', year: 'numeric' });
    lista.appendChild(lista.querySelector('.agenda-giorno')
      ? h('p.agenda-fine', null, 'L\'agenda arriva al ' + ultimo + '. Per andare oltre usa › in alto o il Mese.')
      : h('div.agenda-fine', null, vuoto('Niente in programma nei prossimi 2 anni.')));
  };
  if (agendaCaricata.giorni >= AGENDA_TETTO) { fine(); return lista; }
  // sentinella: la carica l'IntersectionObserver quando si avvicina allo schermo; il pulsante serve a tastiera e lettori di schermo
  const altro = h('button.btn-testo', { type: 'button', onclick: () => carica() }, 'Mostra i giorni successivi');
  const sentinella = h('div.agenda-altro', null, altro);
  lista.appendChild(sentinella);
  // IntersectionObserver più un ripiego sullo scorrimento (in WebKit, CI del 06/12, l'observer da solo non caricava): un controllo per fotogramma
  const vicina = () => sentinella.isConnected && sentinella.getBoundingClientRect().top < innerHeight + 600;
  let fotogramma = 0;
  const controlla = () => { if (fotogramma) return; fotogramma = requestAnimationFrame(() => { fotogramma = 0; if (vicina()) carica(); }); };
  const suScorri = () => { if (!sentinella.isConnected) { removeEventListener('scroll', suScorri, true); return; } controlla(); };
  addEventListener('scroll', suScorri, { capture: true, passive: true, signal: segnale });
  const io = typeof IntersectionObserver === 'function'
    ? new IntersectionObserver(v => { if (!sentinella.isConnected) { io!.disconnect(); return; } if (v.some(x => x.isIntersecting)) carica(); }, { rootMargin: '0px 0px 600px 0px' })
    : null;
  segnale.addEventListener('abort', () => io?.disconnect());
  function carica(): void {
    if (!sentinella.isConnected) return;
    const dal = agendaCaricata.giorni, r = blocco(dal, Math.min(AGENDA_TETTO, dal + AGENDA_BLOCCO), AGENDA_VOCI_BLOCCO);
    agendaCaricata.giorni = r.fine;
    for (const g of r.giorni) lista.insertBefore(g, sentinella);
    if (r.fine >= AGENDA_TETTO) { if (io) io.disconnect(); removeEventListener('scroll', suScorri, true); sentinella.remove(); fine(); return; }
    controlla();   // ancora in vista (blocco vuoto o corto): il prossimo fotogramma carica ancora
  }
  if (io) io.observe(sentinella);
  controlla();
  return lista;
}

// ---------- PROMEMORIA ----------
function vistaTask(): HTMLElement {
  const tutti = Stato.tutti<Task>('task');
  const rapido = h('input.rapido', { type: 'text', placeholder: 'Nuovo promemoria…', 'aria-label': 'Nuovo promemoria: scrivi e premi Invio, va in Inbox', enterKeyHint: 'done',   // redesign 15/12: il segnaposto lungo era tagliato a 360 px
    onkeydown: invioSalva(t => Stato.salva({ id: uid(), type: 'task', updatedAt: 0, titolo: t, priorita: 0, fatto: false })) }) as HTMLInputElement;
  const filtri: [typeof UI.filtroTask, string][] = [['dafare', 'Da fare'], ['inbox', 'Inbox'], ['fatti', 'Fatti']];
  const corpo = h('div');
  // P1-9 (audit 17/12): i gruppi si raccolgono e si disegnano a blocchi da 50 con «Mostra altri» (i titoli contano tutto il gruppo)
  const gruppi: GruppoBlocchi<Task>[] = [];
  const gruppo = (titolo: string, voci: Task[], cls = '') => { if (voci.length) gruppi.push({ voci, sezione: () => { const s = h('section.card', null, h('h2.card-titolo' + cls, null, titolo + ' · ' + voci.length)); return [s, s]; } }); };

  if (UI.filtroTask === 'fatti') {
    const fatti = tutti.filter(t => t.fatto).sort((a, b) => (b.fattoIl || '') < (a.fattoIl || '') ? -1 : 1);
    if (fatti.length) gruppo('Completati', fatti); else corpo.appendChild(vuoto('Ancora nessun promemoria completato.'));
  } else if (UI.filtroTask === 'inbox') {
    const inbox = tutti.filter(t => !t.fatto && !t.scadenza).sort((a, b) => b.priorita - a.priorita || b.updatedAt - a.updatedAt);
    if (inbox.length) gruppo('Inbox (senza data)', inbox); else corpo.appendChild(vuoto('Inbox vuota.'));
  } else {
    const aperti = tutti.filter(t => !t.fatto).sort(ordinaTask);
    const k = ymd(oggi());
    gruppo('Scaduti', aperti.filter(taskScaduto), '.scaduto');
    gruppo('Oggi', aperti.filter(t => !taskScaduto(t) && t.scadenza && t.scadenza.slice(0, 10) === k));
    gruppo('Prossimi', aperti.filter(t => t.scadenza && t.scadenza.slice(0, 10) > k));
    gruppo('Inbox (senza data)', aperti.filter(t => !t.scadenza));
    if (!aperti.length) corpo.appendChild(vuoto('Tutto fatto. Niente da fare.'));
  }
  aggiungi(corpo, aBlocchi('task', UI.filtroTask, gruppi, rigaTask));
  return h('div.pagina', null,
    h('div.segmenti', { role: 'tablist' }, filtri.map(([v, t]) => h('button' + (UI.filtroTask === v ? '.attivo' : ''), { role: 'tab', 'aria-selected': String(UI.filtroTask === v), onclick: () => { UI.filtroTask = v; disegna(); } }, t))),
    rapido, corpo);
}

// ---------- NOTE ----------
// ---------- CERCA (globale) ----------
function vistaCerca(): HTMLElement {
  const ris = h('div');
  function aggiorna(): void {
    svuota(ris);
    const q = norm(UI.q.trim());
    if (q.length < 2) { ris.appendChild(vuoto('Scrivi almeno 2 lettere: cerco in eventi, promemoria, impostazioni, libri, flashcard, step, appunti, concetti e domande.')); return; }
    const ev = Stato.tutti<Evento>('evento').filter(e => normRec('ev:' + e.id, e.titolo + ' ' + (e.luogo || '') + ' ' + (e.note || '')).includes(q)).sort((a, b) => a.inizio < b.inizio ? 1 : -1);
    const tk = Stato.tutti<Task>('task').filter(t => normRec('task:' + t.id, t.titolo + ' ' + (t.note || '')).includes(q));
    // allineamento P1-9 (19/12): eventi e promemoria a blocchi da 50 (prima oltre la 50ª voce non c'era modo di vederle)
    if (ev.length) aggiungi(ris, aBlocchi('cerca-ev', q, [{ voci: ev, sezione: () => { const s = scheda('Eventi · ' + ev.length); return [s, s]; } }], e => lungo(h('button.voce-lista', { onclick: () => apriEvento(e) },
      h('span.barra', { style: { background: coloreEvento(e) } }),
      h('span.voce-corpo', null, h('span.voce-titolo', null, e.titolo), h('span.voce-sotto', null, fmt(daDt(e.inizio), { day: 'numeric', month: 'short', year: 'numeric' }), e.rrule ? ' · ' + testoRicorrenza(e.rrule) : ''))), () => MenuLungo.evento(e), e.titolo)));
    // U-061: «Nessun risultato» solo dopo la ricerca nello studio (prima compariva e restava sotto i risultati arrivati dopo)
    const nessuno = () => !ev.length && !tk.length && !imps.length;
    // U-030: le domande di tutti gli archivi (chunk archivio-quiz.js) sotto i risultati dello studio, ognuno nel suo posto
    const studio = h('div'), domande = h('div'); ris.prepend(studio, domande);
    const attuale = () => ris.isConnected && norm(UI.q.trim()) === q;
    void Promise.all([
      caricaChunk('preparazione.js', () => typeof Preparazione !== 'undefined').then(() => Preparazione.cerca(q), () => null).then(x => { if (x && attuale()) studio.append(x); return x; }),
      caricaChunk('archivio-quiz.js', () => typeof ArchivioCerca !== 'undefined').then(() => ArchivioCerca.sezione(q)).catch(e => { console.warn('Cerca: domande', e); return null; })
        .then(x => { if (x && attuale()) domande.append(x); return x; })
    ]).then(([x, y]) => { if (!x && !y && attuale() && nessuno()) ris.appendChild(vuoto('Nessun risultato.')); });
    if (tk.length) aggiungi(ris, aBlocchi('cerca-tk', q, [{ voci: tk, sezione: () => { const s = scheda('Promemoria · ' + tk.length); return [s, s]; } }], rigaTask));
    const imps = GRUPPI_ALTRO.filter(g => norm(g[1] + ' ' + g[2] + ' ' + PAROLE_ALTRO[g[0]]).split(/\s+/).some(p => p.startsWith(q) || q.split(/\s+/).some(w => w.length > 2 && p.startsWith(w))));
    if (imps.length) ris.appendChild(scheda('Impostazioni', imps.map(g => h('button.voce-lista', { onclick: () => { UI.altroSez = g[0]; vai('altro'); } },
      h('span.voce-corpo', null, h('span.voce-titolo', null, g[1]), h('span.voce-sotto', null, 'Altro › ' + g[1] + ' · ' + g[2]))))));
  }
  aggiorna();
  const campo = h('input.rapido', { type: 'search', placeholder: 'Cerca ovunque…', value: UI.q, oninput: (e: Event) => { UI.q = (e.target as HTMLInputElement).value; aggiorna(); } }) as HTMLInputElement;
  setTimeout(() => { if (document.activeElement !== campo && !UI.q) campo.focus(); }, 50);
  return h('div.pagina', null, campo, ris);
}

// ---------- ALTRO (impostazioni base; l'editor completo arriva in Fase 4) ----------
// v0.73: scheda Biblioteca (la pagina è nel chunk biblioteca-pagina.js)
const vistaBiblioteca = () => { const d = h('div.pagina', null, typeof BibliotecaPagina === 'undefined' && h('section.card', null, scheletro('Carico'))); caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined').then(() => Biblioteca.pagina(d))
  .then(() => { const v = UI.bibVista, l = UI.bibLibro; if (v || l) { UI.bibVista = ''; UI.bibLibro = ''; Object.assign(BibliotecaPagina.stato, { vista: v || 'tutti', libro: l, tab: 'panoramica' }); BibliotecaPagina.monta(d); } })   // U-141 (R2): vista scelta dal tocco lungo
  .catch(e => { console.warn('Biblioteca', e); d.replaceChildren(h('section.card', null, vuoto('Serve la connessione la prima volta.', 'Non disponibile', ['Riprova', disegna]))); }); return d; };
function vistaAltro(): HTMLElement {
  const i = imp();
  const salvaImp = (mod: Partial<Impostazioni>) => { Object.assign(i, mod); Stato.salva(i); applicaTema(); };

  // U-173: niente due categorie con lo stesso nome (nel menu dell'evento non si distinguevano)
  const catDoppia = (n: string, id = ''): boolean => { const c = categorie().find(x => x.id !== id && x.nome.trim().toLocaleLowerCase() === n.toLocaleLowerCase()); if (c) avviso('La categoria «' + c.nome + '» c’è già.'); return !!c; };
  // 25/12: solo il campo toccato, sulla categoria di adesso (può essere cambiata su un altro dispositivo)
  const salvaCat = (c: Categoria, m: Partial<Categoria>, rimetti: (r: Categoria) => void): void => {
    const r = Stato.prendi<Categoria>(c.id), ora = r && copiaDi(r); if (!ora) { nonCe('categoria', true); return; }
    const no = riportaCampi(c, { ...c, ...m }, ora); if (no.length) { Object.assign(c, ora); rimetti(ora); cambiatoAltrove([[ora.nome, no]]); return; }
    Object.assign(c, m); Stato.salva(ora); };
  const cats = categorie().map(c0 => copiaDi(c0)).map(c => h('div.cat-riga', null,
    h('input', { type: 'color', value: c.colore, 'aria-label': 'Colore di ' + c.nome, onchange: (e: Event) => { const el = e.target as HTMLInputElement; salvaCat(c, { colore: el.value }, r => { el.value = r.colore; }); } }),
    h('input', { type: 'text', value: c.nome, 'aria-label': 'Nome categoria', onchange: (e: Event) => { const el = e.target as HTMLInputElement, v = el.value.trim(); if (!v) return; if (catDoppia(v, c.id)) { el.value = c.nome; return; } salvaCat(c, { nome: v }, r => { el.value = r.nome; }); } }),
    h('label.interruttore', { title: 'Mostra/nascondi nel calendario' }, h('input', { type: 'checkbox', 'aria-label': 'Mostra «' + c.nome + '» nel calendario', checked: c.visibile, onchange: (e: Event) => { const el = e.target as HTMLInputElement; salvaCat(c, { visibile: el.checked }, r => { el.checked = r.visibile; }); } }), h('span')),
    h('button.btn-ico', { 'aria-label': 'Elimina categoria ' + c.nome, onclick: () => chiedi('Eliminare la categoria?', [{ testo: 'Elimina', valore: 'si', pericolo: true }], c.nome + ' — gli eventi restano, senza categoria.').then(s => { if (s) Stato.elimina(c.id); }) }, icona('x', 18)),
  ));
  const colori = ['#6c8cff', '#2fbf8f', '#f0708a', '#e9a23b', '#a78bfa', '#38bdf8', '#f97316'];
  const nuovaCat = h('input', { type: 'text', placeholder: '+ Nuova categoria',
    onkeydown: invioSalva(t => catDoppia(t) || Stato.salva({ id: uid(), type: 'categoria', updatedAt: 0, nome: t, colore: colori[categorie().length % colori.length], visibile: true, ordine: categorie().length })) }) as HTMLInputElement;

  // U-007 (R1, 06/12): esportazione con le immagini e importazione con riepilogo e scelta (D16) nel chunk backup.js
  const conBackup = (f: () => unknown) => caricaChunk('backup.js', () => typeof Backup !== 'undefined').then(f, () => avviso('Backup non disponibile: serve la connessione la prima volta.'));
  // trasferimento sicuro (21/12): lo stesso campo file per «Importa backup» e «Prendi da Claude» (`daClaude` dice quale dei due)
  let daClaude = false;
  const fileImport = h('input', { type: 'file', multiple: true, accept: '.json,application/json', style: { display: 'none' }, onchange: () => {
    const fs = Array.from(fileImport.files || []), c = daClaude; fileImport.value = '';
    if (fs.length) void conBackup(() => caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined').then(() => c ? Backup.prendi(fs) : Backup.importa(fs)));
  } }) as HTMLInputElement;
  const importa = (c: boolean) => { daClaude = c; fileImport.click(); };
  const importaMenu = tendina('Importa backup ▾', () => [{ testo: 'Da un backup', azione: () => importa(false) }, { testo: 'Prendi da Claude', azione: () => importa(true) }], 'Importa backup'); importaMenu.classList.add('btn', 'neutro', 'importa-btn');
  // versione di prova a file unico. 20/12: l'artefatto di Claude non ha il manifest ma non è un'anteprima (bloccava «Esporta backup»)
  const anteprima = !IN_ARTEFATTO && !document.querySelector('link[rel="manifest"]');
  const esporta = () => {
    if (anteprima) { avviso("Nell'anteprima l'esportazione non è disponibile: funziona nell'app installata."); return; }
    void conBackup(() => Backup.esporta());
  };
  const memoria = { idb: 'sul dispositivo', ls: 'sul dispositivo (spazio ridotto)', mem: 'solo temporaneo: questa finestra non permette il salvataggio' }[DB.modo];

  const ds = descrSync();
  const boxArt = h('div');   // voce 98: dentro Claude dal chunk artefatto.js (connettore e copia di Claude); I1–I2 del ponte: nella PWA collegata da drive-pwa.js
  if (IN_ARTEFATTO) void caricaChunk('artefatto.js', () => typeof Artefatto !== 'undefined').then(() => Artefatto.schedaDrive(boxArt));
  else if (Drive.collegato) void caricaChunk('drive-pwa.js', () => typeof DrivePwa !== 'undefined').then(() => DrivePwa.scheda(boxArt), () => boxArt.replaceChildren(h('div.tenue.piccolo', null, 'Account: ' + Drive.stato.email + '. «Sincronizza ora» ed «Esci» arrivano con la connessione.')));   // I1–I2 del ponte: PWA collegata (account, ponte, Sincronizza ora, Esci)
  const sezDrive = scheda('Google Drive',
    h('div.sync-riga', null, h('span.sync-pallino.' + ds.cls), h('span', null, ds.testo)),
    IN_ARTEFATTO || Drive.collegato ? boxArt
      : [h('div.tenue.piccolo', null, 'Collega il tuo Google Drive: i dati si salvano in una cartella «Calendario personale» e compaiono identici su iPhone e PC. Solo il tuo account potrà vederli. L\'app è privata: accetta solo gli account autorizzati; con un altro account l\'accesso viene rifiutato e i dati restano su questo dispositivo.'),
         h('div.bottoni', null, h('button.btn', { onclick: () => Drive.login() }, 'Accedi con Google'))],
  );

  // intervento C (14/12): spazio usato, protezione e ciò che esiste solo qui (chunk spazio.js)
  const boxSpazio = h('div', { 'aria-live': 'polite' }, scheletro('Misuro lo spazio del dispositivo', 2));
  void caricaChunk('spazio.js', () => typeof Spazio !== 'undefined').then(() => Spazio.disegna(boxSpazio), () => boxSpazio.replaceChildren());
  const sezDati = scheda('I miei dati',
      h('div.tenue.piccolo', null, 'Salvataggio: ' + memoria + '.'), boxSpazio,
      anteprima ? h('div.tenue.piccolo', null, 'Questa è l\'anteprima di prova: i dati restano solo in questo browser e possono andare persi.') : null,
      h('div.tenue.piccolo', null, 'Il backup contiene eventi, promemoria, appunti, flashcard, quiz, piani, impostazioni e immagini dei fogli a mano. Non contiene le chiavi AI, i PDF della Biblioteca né le registrazioni audio. Una copia automatica al giorno resta anche su questo dispositivo.'),   // U-007, P0-5
      h('div.bottoni', null,
        h('button.btn', { onclick: esporta }, 'Esporta backup'),
        // 22/12 (regola dei menu): con «Chiedi protezione» i tasti erano 6; i due modi di importare stanno in un menu solo
        IN_ARTEFATTO ? h('button.btn.neutro', { onclick: () => importa(false) }, 'Importa backup') : importaMenu, fileImport,
        // trasferimento sicuro (21/12): dall'artefatto alla PWA con un file, in due tasti (07-backup.ts)
        IN_ARTEFATTO ? h('button.btn.neutro', { onclick: () => conBackup(() => Backup.porta()) }, 'Porta nella PWA') : null,
        // P0-5 audit 17/12: copie automatiche di questo dispositivo, anche senza Drive (03-copielocali.ts)
        h('button.btn.neutro.copie-btn', { onclick: () => conBackup(() => caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined').then(() => Backup.copie())) }, 'Copie automatiche'),
        // U-009: senza Drive non c'era modo di cancellare i dati da qui (con Drive è in «Esci da questo dispositivo»)
        Drive.collegato || IN_ARTEFATTO ? null : h('button.btn.neutro', { onclick: () => conBackup(() => Backup.cancellaQui()) }, 'Cancella i dati da qui')));
  const versione = h('div.tenue.piccolo.centro', null, 'Il mio calendario · v' + VERSIONE, ' · ', h('button.btn-testo', { type: 'button', onclick: apriProblemi }, 'Problemi tecnici (' + Registro.errori().length + ')'), Aggiornamento.cerca());   // accorgimento 6

  // v0.34: Altro = scorciatoie in vista + 4 gruppi di impostazioni (sotto-pagine)
  switch (UI.altroSez) {
    case 'aspetto': return h('div.pagina.sotto', null, sezioneAspetto(salvaImp));   // Fase 1 punto 6 (19/12): 38 → 7 controlli
    case 'studio': return h('div.pagina.sotto', null, Dominio.sezione(), sezioneStudio(salvaImp), Spiega.sezione(), h('details.personalizza', null, h('summary', null, 'Avanzate', icona('dx', 18)), Regole.sezioneAltro()));   // v0.60: il raro in «Avanzate»   // v0.52: profilo e materie
    case 'calendario': return h('div.pagina.sotto', null, scheda('Categorie', cats, nuovaCat), sezioneNotifiche(salvaImp), sezioneCalendari(salvaImp));
    case 'dati': return h('div.pagina.sotto', null, Sicuro.riga(), sezDrive, sezDati, versione);
  }
  const nTask = Stato.tutti<Task>('task').filter(t => !t.fatto).length;
  const tessera = (sch: Scheda, ic: string, tit: string, sotto: string, cls: string) =>
    h('button.tessera-altro.' + cls, { onclick: () => vai(sch) }, h('span.tessera-ico', null, icona(ic, 20)), h('span.tessera-tit', null, tit), h('span.tenue.piccolo', null, sotto));
  return h('div.pagina', null,
    Aggiornamento.riga(),
    h('div.tessere-altro', null,
      tessera('task', 'task', 'Promemoria', nTask ? nTask + ' da fare' : 'Niente da fare', 'arancio')),   // D10: le Note sono negli Appunti
    h('div.gruppo-titolo.fuori', null, 'Impostazioni'),
    h('div.card.lista-gruppi', null, GRUPPI_ALTRO.map(([k, tit, sotto, ic, col]) =>
      h('button.riga-gruppo', { onclick: () => { UI.altroSez = k; disegna(); } },
        h('span.gruppo-ico', { 'data-col': col }, icona(ic, 18)),   // redesign blocco 6: icone nel tono dell'accento (il colore resta nei dati)
        // redesign blocco 6: lo stato di Drive è una riga di «Dati e backup» (prima una card a sé, doppione); collegato, lo mostra la testata
        h('span.voce-corpo', null, h('span.voce-titolo', null, tit), h('span.voce-sotto', null, k === 'dati' && !Drive.collegato ? h('span.sync-pallino.' + ds.cls) : null, k === 'dati' && !Drive.collegato ? 'Google Drive non collegato' : sotto)),
        icona('dx', 18)))),
    versione,
  );
}

/** v0.34: i gruppi di Altro: [chiave, titolo, sottotitolo, icona, colore]. Anche la ricerca li usa. */
const GRUPPI_ALTRO: [string, string, string, string, string][] = [
  ['aspetto', 'Aspetto', 'Tema, colore, testo, suoni e voce, barra', 'ingranaggio', '#0B5FD9'],
  ['studio', 'Studio e AI', 'Piano, ripassi, chiave AI, regole', 'studio', '#0E9F6E'],
  ['calendario', 'Calendario e notifiche', 'Categorie, avvisi, Google Calendar e .ics', 'cal', '#D97706'],
  ['dati', 'Dati e backup', 'Google Drive, esporta, importa', 'nuvola', '#64748B'],
];
/** Parole che portano a ciascun gruppo dalla ricerca. */
const PAROLE_ALTRO: Record<string, string> = {
  aspetto: 'tema scuro chiaro colore accento testo dimensione grande barra sezioni vista iniziale voce voci velocità volume offline ascolta suono suoni tap clic animazioni movimento wind',
  studio: 'studio modalità esame piano ripassi ripasso fsrs ai intelligenza artificiale groq chiave regole quiz profilo cronotipo sonno pausa serale sera silenzio soglia rifare metodi spiegazioni',
  calendario: 'categorie categoria notifiche notifica avvisi promemoria google calendar ics calendari esterni',
  dati: 'drive google sincronizza sincronizzazione backup esporta importa dati account scollega problemi tecnici registro versione salvataggio memoria',
};


// ---------- Impostazioni: aspetto ----------
type SalvaImp = (mod: Partial<Impostazioni>) => void;
const nomeCat = (c: Categoria) => [h('span.campione', { style: { background: c.colore, display: 'inline-block', width: '12px', height: '12px', marginRight: '8px', verticalAlign: 'middle' } }), c.nome];
/** Riga con interruttore, la stessa in Aspetto, Google Calendar e Notifiche. `eti` è il nome detto a voce, se diverso dal testo. */
const rigaSi = (nome: Figlio, on: boolean, cambia: (v: boolean) => void, eti = nome as string, nota?: string) => h('div.widget-riga', null, h('span.nome', null, nome, nota ? h('div.tenue.piccolo', null, nota) : null),
  h('label.interruttore', null, h('input', { type: 'checkbox', 'aria-label': eti, checked: on, onchange: (e: Event) => cambia((e.target as HTMLInputElement).checked) }), h('span')));
const ACCENTI = ['#0f6e78', '#2fbf8f', '#e9a23b', '#f0708a', '#a78bfa', '#38bdf8', '#f97316', '#64748b'];
/** 19/12: il nome di ogni campione, scritto nella riga e letto dai lettori di schermo (prima «Accento #0f6e78»). */
const NOMI_ACCENTO: Record<string, string> = { '#0f6e78': 'Petrolio', '#2fbf8f': 'Menta', '#e9a23b': 'Ambra', '#f0708a': 'Rosa', '#a78bfa': 'Lavanda', '#38bdf8': 'Cielo', '#f97316': 'Arancio', '#64748b': 'Ardesia' };
const SEZIONI_BARRA_BASE: [string, string][] = [['cal', 'Calendario'], ['studio', 'Studio'], ['biblioteca', 'Biblioteca'], ['appunti', 'Appunti']];
/** Con «Studio unico» gli appunti stanno in Studio, che quindi non si nasconde. */
const sezioniBarra = (): [string, string][] => studioNuovo() ? [['cal', 'Calendario'], ['biblioteca', 'Biblioteca'], ['progressi', 'Progressi']] : SEZIONI_BARRA_BASE;

/** U-114: l'accento in uso, con la stessa migrazione dell'avvio (`09-main.ts`): i vecchi blu valgono il predefinito. */
const accentoInUso = (i: Impostazioni) => !i.accento || i.accento === '#6c8cff' || i.accento === '#2f6bea' ? '#0f6e78' : i.accento;

/** Fase 1 punto 6 (19/12/2026, scelte dell'utente): Aspetto da 38 a 7 controlli, in una scheda sola e senza gruppi da aprire.
 *  Tolti: i 3 preset e «I miei preset», carattere, densità, angoli, effetto vetro, sfondo, colore libero, «Nuovo aspetto».
 *  I loro valori salvati restano nei dati e sono ignorati (`applicaTema`, 09-main.ts). Modalità esame è in Studio e AI.
 *  Tre righe aprono un foglio: colore (8 campioni), suoni e voce (Suoni.foglioVoce), sezioni nella barra.
 *  Erano 8 righe nella proposta; «Suoni» è entrato nel foglio per la ⭐ regola dei menu (più di 7 impostazioni → menu).
 *  23/12 (ok dell'utente): «Vista iniziale» è nel foglio della barra; al suo posto «Il tuo Wind» (07-windaspetto.ts, a richiesta). */
function sezioneAspetto(salva: SalvaImp): HTMLElement {
  const i = imp() as any, acc = accentoInUso(i), nomeAcc = NOMI_ACCENTO[acc] || 'Personale', tabN = new Set<string>(i.tabNascoste || []);
  const sel = (o: [string, string][], v: string, k: string, num = false) => selettore(o, v, function (this: HTMLSelectElement) { salva({ [k]: num ? +this.value : this.value } as any); });
  // una riga che apre un foglio: mostra il valore in uso e la freccia (direzione unslop confermata il 19/12)
  const apre = (nome: string, valore: string, f: () => void, prima?: HTMLElement) => riga(nome,
    h('button.btn.neutro.piccolo.apre', { type: 'button', 'aria-label': nome + ': ' + valore, onclick: f }, prima || null, h('span', null, valore), icona('dx', 16)));
  const colore = () => {
    const scelte = h('div.acc-scelte', { role: 'radiogroup', 'aria-label': 'Colore accento' },
      ACCENTI.map(c => h('button.acc-scelta', { type: 'button', role: 'radio', 'aria-checked': String(c === acc), onclick: () => { f.chiudi(); salva({ accento: c }); disegna(); } },
        h('span.campione' + (c === acc ? '.attivo' : ''), { style: { background: c }, 'aria-hidden': 'true' }), h('span', null, NOMI_ACCENTO[c]))));
    frecce(scelte); const f = foglio({ titolo: 'Colore accento', senzaBozza: true, corpo: scelte });
  };
  const SEZIONI_BARRA = sezioniBarra();
  const barra = () => foglio({ titolo: 'Barra e vista iniziale', senzaBozza: true, allaChiusura: () => disegna(), corpo: h('div', null,
    // U-115: solo le sezioni che la barra ha davvero (09-main.ts, `schede`); Oggi e Altro restano sempre
    SEZIONI_BARRA.map(([s, t]) => rigaSi(t, !tabN.has(s), v => { v ? tabN.delete(s) : tabN.add(s); salva({ tabNascoste: [...tabN] }); }, 'Mostra «' + t + '» nella barra')),
    riga('Barra su PC', sel([['auto', 'Laterale'], ['basso', 'In basso']], i.nav || 'auto', 'nav')),
    h('div.tenue.piccolo', null, (studioNuovo() ? 'Oggi, Studio e Altro' : 'Oggi e Altro') + ' restano sempre nella barra.'),
    riga('Vista iniziale', sel([['oggi', 'Oggi'], ['giorno', 'Giorno'], ['settimana', 'Settimana'], ['mese', 'Mese'], ['agenda', 'Agenda']], i.vistaIniziale, 'vistaIniziale'))) });
  const visibili = SEZIONI_BARRA.filter(([s]) => !tabN.has(s)).length;
  // in testa al foglio «Suoni e voce» (07-suoni.ts): interruttore unico dei suoni (D2) e la voce di Ascolta, la stessa del 🔊 tenuto premuto
  const righeVoce = () => [
    riga('Suoni', selettore([['si', 'Attivi'], ['no', 'Spenti']], Tocco.attivo() ? 'si' : 'no', function (this: HTMLSelectElement) { salva({ suono: this.value } as any); if (this.value === 'si') Tocco.clic(); })),
    riga('Voce di Ascolta', h('button.btn.neutro.piccolo', { type: 'button', onclick: Ascolta.scegli }, 'Scegli e prova')),
    riga('Velocità della voce', selettore([...Ascolta.RITMI].sort((a, b) => a - b).map(r => [String(r), Ascolta.nomeRitmo(r)] as [string, string]), String(Ascolta.ritmo()), function (this: HTMLSelectElement) { Ascolta.metti(Number(this.value)); })),
    ...(Ascolta.puoFrasi() ? [riga('Evidenziatore della lezione', selettore([['', 'Per paragrafo'], ['1', 'Per frase']], Ascolta.frasi() ? '1' : '', function (this: HTMLSelectElement) { Ascolta.mettiFrasi(!!this.value); }))] : [])];
  // senza titolo della scheda: la pagina si chiama già «Aspetto» (unslop: niente doppioni di intestazione)
  return h('section.card', { 'aria-label': 'Aspetto' },
    riga('Tema', sel([['auto', 'Automatico'], ['chiaro', 'Chiaro'], ['scuro', 'Scuro']], i.tema, 'tema')),
    apre('Colore accento', nomeAcc, colore, h('span.pallino-acc', { style: { background: acc }, 'aria-hidden': 'true' })),
    riga('Dimensione testo', sel([['0.9', 'Piccolo'], ['1', 'Normale'], ['1.1', 'Grande'], ['1.25', 'Molto grande']], String(i.scala || 1), 'scala', true)),
    // ⭐ regola dei menu (al più 7 impostazioni in vista): l'interruttore dei suoni sta in testa al foglio «Suoni e voce»
    apre('Suoni e voce', Tocco.attivo() ? 'Attivi' : 'Spenti', () => Tocco.conSuoni(() => Suoni.foglioVoce(salva, ...righeVoce()))),
    riga('Animazioni', sel([['si', 'Attive'], ['no', 'Ridotte']], i.animazioni === 'no' ? 'no' : 'si', 'animazioni')),
    apre('Il tuo Wind', i.aspettoWind ? 'Personale' : 'Standard', () => caricaChunk('wind-aspetto.js', () => typeof WindAspetto !== 'undefined').then(() => WindAspetto.apri())),
    apre('Barra e vista iniziale', visibili + ' su ' + SEZIONI_BARRA.length, barra),
    h('div.tenue.piccolo', null, '«Riduci movimento» del dispositivo spegne le animazioni anche qui.'));
}

/** R16 (U-047): un errore dello specchio su Google Calendar si dice sempre; prima tre interruttori lo inghiottivano. */
function erroreGC(err: unknown): void {
  const m = Drive.leggibile(err);   // R16: un solo traduttore degli errori di Google
  if (/^Accedi/.test(m)) { Drive.login(); avviso('Autorizza Google Calendar e riprova.'); }
  else avviso(navigator.onLine === false ? 'Sei offline: lo specchio su Google Calendar si aggiorna quando torni online.' : 'Google Calendar non aggiornato. ' + m, 8000);
}
/** 08/12 (U-013): import ed export .ics stanno nel chunk ics.js, caricato al primo uso. */
const conIcs = () => caricaChunk('ics.js', () => typeof importaIcs !== 'undefined').catch(e => { avviso('File .ics non disponibili: serve la connessione la prima volta.'); throw e; });
function sezioneCalendari(salva: SalvaImp): HTMLElement {
  const i = imp(), cats = new Set(i.gcalCategorie || []);
  const fileIcs = h('input', { type: 'file', multiple: true, accept: '.ics,text/calendar', style: { display: 'none' }, onchange: () => {
    const fs = Array.from(fileIcs.files || []); if (!fs.length) return;
    Promise.all(fs.map(f => f.text())).then(tt => conIcs().then(() => tt)).then(async tt => {
      const opz = [{ testo: 'Nessuna categoria', valore: '' }].concat(categorie().map(c => ({ testo: c.nome, valore: c.id })));
      const cat = await chiedi('In quale categoria?', opz, fs.map(f => f.name).join(', '));   // una sola domanda per tutti i file
      if (cat === null) return;
      const t: Record<string, number> = {}; for (const txt of tt) for (const [k, v] of Object.entries(importaIcs(txt, cat || undefined))) t[k] = (t[k] || 0) + v;
      const parti = ([[t.nuovi, 'nuovo', 'nuovi'], [t.aggiornati, 'aggiornato', 'aggiornati'], [t.eccezioni, 'eccezione di serie', 'eccezioni di serie'], [t.attivita, 'attività', 'attività'], [t.invariati, 'già uguale', 'già uguali'], [t.conservati, 'non sovrascritto perché modificato qui', 'non sovrascritti perché modificati qui']] as [number, string, string][]).filter(x => x[0]).map(x => x[0] + ' ' + x[x[0] === 1 ? 1 : 2]);
      avviso(parti.length ? 'Da ' + (fs.length > 1 ? fs.length + ' file' : fs[0].name) + ': ' + parti.join(', ') + '.' : 'Nessun evento trovato.', t.conservati ? 8000 : undefined);
    }).catch(() => undefined);   // chunk non scaricato: l'avviso l'ha già dato conIcs
  } }) as HTMLInputElement;
  const esporta = () => conIcs().then(() => caricaChunk('ics-piano.js', () => typeof IcsPiano !== 'undefined')).then(() => IcsPiano.scegli(), () => undefined);   // F5c: calendario intero o blocchi del piano
  return scheda('Google Calendar e file .ics', IN_ARTEFATTO ? h('div.tenue.piccolo', null, 'Specchio su Google Calendar. ' + SOLO_APP) : [
    h('div.tenue.piccolo', null, 'Gli avvisi dentro l\'app arrivano solo ad app aperta. Per le notifiche vere sull\'iPhone attiva lo specchio: gli eventi vengono copiati in un calendario Google dedicato («' + GCal.GCAL_NOME + '») e le notifiche arrivano dall\'app Google Calendar o da Calendario di iOS (aggiungendo il tuo account Google). L\'app può toccare solo quel calendario, non gli altri tuoi.'),
    rigaSi('Specchio su Google Calendar', !!i.gcal, on => {
        salva({ gcal: on });
        if (on) { Drive.login(); setTimeout(() => GCal.allinea(true).then(n => avviso('Specchio attivo: ' + n + ' elementi copiati su Google Calendar.')).catch(erroreGC), 2500); }
      }),
    i.gcal ? [h('div.gruppo-titolo', null, 'Categorie da copiare (nessuna scelta = tutte)'),
      categorie().map(c => rigaSi(nomeCat(c), cats.has(c.id), v => { v ? cats.add(c.id) : cats.delete(c.id); salva({ gcalCategorie: Array.from(cats) }); GCal.allinea().catch(erroreGC); }, 'Copia «' + c.nome + '» su Google Calendar')),
      rigaSi('Copia anche il piano di studio', !!i.gcalStudio, v => { salva({ gcalStudio: v }); GCal.allinea().then(n => avviso('Specchio aggiornato (' + n + ').')).catch(erroreGC); }),
      i.gcalStudio ? riga('Avviso dello studio', h('input', { type: 'time', value: i.gcalStudioOra || '', onchange: (e: Event) => { salva({ gcalStudioOra: (e.target as HTMLInputElement).value }); GCal.allinea().catch(erroreGC); } }), h('span.tenue.piccolo', null, 'vuoto = tutto il giorno')) : null,
      h('div.tenue.piccolo', null, 'Si copiano: eventi delle categorie scelte, promemoria con un orario' + (i.gcalStudio ? ' e blocchi del piano di studio.' : '. Se non vedi nulla su Google Calendar, è probabile che non ci siano ancora eventi da copiare.')),
      h('button.btn.neutro', { onclick: () => GCal.allinea(true).then(n => avviso('Ricopiati ' + n + ' elementi.')).catch(erroreGC) }, 'Ricopia tutto ora')] : null],
    h('div.gruppo-titolo', null, 'File .ics'),
    h('div.bottoni', null, h('button.btn.neutro', { onclick: () => fileIcs.click() }, 'Importa .ics'), h('button.btn.neutro', { onclick: esporta }, 'Esporta .ics'), fileIcs));
}

// ---------- v0.7: Notifiche sul telefono (ntfy) ----------
function sezioneNotifiche(salva: SalvaImp): HTMLElement {
  const i = imp(), T = Object.assign({ promemoria: true, studio: true, sera: true, esami: true }, i.ntfyTipi || {});
  const priv = new Set(i.ntfyPrivate || []);
  const ora = (k: 'ntfyMattino' | 'ntfySera' | 'ntfySilenzioDa' | 'ntfySilenzioA', def: string) => h('input', { type: 'time', value: (i as any)[k] || def, onchange: (e: Event) => salva({ [k]: (e.target as HTMLInputElement).value || def } as any) });
  const tipo = (k: keyof typeof T, nome: string, nota: string) => rigaSi(nome, !!T[k], v => salva({ ntfyTipi: Object.assign({}, T, { [k]: v }) }), nome, nota);
  const copia = (t: string) => { try { navigator.clipboard.writeText(t).then(() => avviso('Codice copiato: incollalo nell\'app ntfy.'), () => avviso(t, 15000)); } catch (_) { avviso(t, 15000); } };   // U-047: copia negata → il codice si mostra
  const futuri = Stato.tutti<NotificaReg>('notifica').filter(r => r.at > Date.now()).length;
  return scheda('Notifiche sul telefono',
    h('div.tenue.piccolo', null, 'Avvisi anche ad app chiusa, tramite l\'app gratuita ntfy. L\'app programma le notifiche dei prossimi 3 giorni ogni volta che la apri o modifichi qualcosa.'),
    rigaSi('Notifiche sul telefono', !!i.ntfy, v => {
      if (v) { Notifiche.attiva(); avviso('Attivate: segui i 3 passi qui sotto.', 6000); }
      else void Notifiche.spegni().then(f => avviso(f ? 'Notifiche spente. ' + f + ' già programmate non si sono potute annullare (rete): potrebbero arrivare.' : 'Notifiche spente.', f ? 8000 : 3000)); }),
    i.ntfy && i.ntfyTopic ? [
      h('div.gruppo-titolo', null, 'Collega l\'iPhone (una volta sola)'),
      h('ol.tenue.piccolo', { style: { paddingLeft: '18px', margin: '4px 0 8px' } },
        h('li', null, 'Installa «ntfy» dall\'App Store (gratis) e consenti le notifiche.'),
        h('li', null, 'In ntfy tocca «+», incolla il codice qui sotto e tocca «Subscribe».'),
        h('li', null, 'Torna qui e tocca «Prova»: deve arrivare «✅ Notifiche attive».')),
      h('div.widget-riga', null, h('code', { style: { fontSize: 'var(--fs-m)', wordBreak: 'break-all' } }, i.ntfyTopic), h('button.btn.neutro', { onclick: () => copia(i.ntfyTopic!) }, 'Copia')),
      h('div.bottoni', null,
        h('button.btn', { onclick: () => Notifiche.prova().then(() => avviso('Inviata: controlla il telefono.')).catch(e => avviso('Invio non riuscito: ' + (e.message || e), 8000)) }, 'Prova'),
        h('button.btn.neutro', { onclick: () => !navigator.onLine ? avviso('Sei offline: collegati e riprova.') : Notifiche.allinea().then(n => avviso(Notifiche.errore ? 'Non riuscito: ' + Notifiche.errore : n ? 'Mandate ' + n + ' notifiche.' : 'Già tutto programmato.', 7000)) }, 'Riprogramma ora'),   // U-047
        h('button.btn.neutro', { onclick: async () => { const r = await chiedi('Nuovo codice?', [{ testo: 'Genera nuovo codice', valore: 'si', pericolo: true }], 'Il vecchio smette di ricevere. Dovrai iscriverti in ntfy al nuovo codice.'); if (r) { Notifiche.rigenera(); avviso('Nuovo codice creato.'); } } }, 'Nuovo codice')),
      h('div.tenue.piccolo', null, futuri + ' notifiche programmate nei prossimi giorni.'),
      h('div.gruppo-titolo', null, 'Cosa ricevere'),
      tipo('promemoria', 'Avvisi degli eventi e promemoria', 'gli avvisi impostati negli eventi e i promemoria con orario'),
      tipo('studio', 'Studio di oggi', 'la mattina: gli step del piano del giorno'),
      tipo('sera', 'Ripasso prima di dormire', 'la sera dei giorni di studio: 10–15 min di richiamo'),
      tipo('esami', 'Esami e simulazioni vicini', '7, 3 e 1 giorno prima'),
      h('div.gruppo-titolo', null, 'Orari'),
      riga('Studio di oggi', ora('ntfyMattino', Notifiche.PRED.mattino)),
      riga('Ripasso serale', ora('ntfySera', Notifiche.PRED.sera)),
      riga('Silenzio dalle', ora('ntfySilenzioDa', Notifiche.PRED.silDa)),
      riga('alle', ora('ntfySilenzioA', Notifiche.PRED.silA)),
      h('div.tenue.piccolo', null, 'Le notifiche che cadono nel silenzio arrivano alla fine del silenzio.'),
      // R6 (U-128): di base niente titoli né luoghi su ntfy.sh; le categorie private compaiono solo se i titoli sono accesi
      h('div.gruppo-titolo', null, 'Testo delle notifiche'),
      h('div.tenue.piccolo', null, 'I testi passano dal server pubblico ntfy.sh senza cifratura: di base per eventi e task arriva solo «Promemoria», senza titolo né luogo.'),
      rigaSi('Mostra titoli e luoghi', !!i.ntfyTitoli, v => salva({ ntfyTitoli: v }), undefined, 'visibili a chi gestisce il server ntfy'),
      i.ntfyTitoli ? [h('div.tenue.piccolo', null, 'Categorie private: per queste arriva comunque solo «Promemoria».'),
        categorie().map(c => rigaSi(nomeCat(c), priv.has(c.id), v => { v ? priv.add(c.id) : priv.delete(c.id); salva({ ntfyPrivate: [...priv] }); }, '«' + c.nome + '» privata'))] : null,
    ] : null);
}

function sezioneStudio(salva: SalvaImp): HTMLElement {
  const i = imp() as any;
  const num = (k: string, def: number, min: number, max: number) => h('input', { type: 'number', min: String(min), max: String(max), inputMode: 'numeric', value: String(i[k] ?? def), onchange: (e: Event) => { const n = parseInt((e.target as HTMLInputElement).value, 10); salva({ [k]: Number.isFinite(n) ? Math.max(min, Math.min(max, n)) : def } as any); } });   // U-169: 0 è un valore, non «vuoto»
  return scheda('Studio',
    riga('Soglia «da rifare»', num('sogliaErrori', 70, 0, 100), h('span.dopo', null, '%')),
    riga('Ripassi al giorno', num('ripassoMinuti', 30, 10, 240), h('span.dopo', null, 'min')),
    riga('Metodi di studio', h('button.btn-testo', { onclick: () => conMotoreStudio(() => StudiaOraUI.preferenze()) }, 'Scegli')),
    // D19 (06/12): il profilo che il piano usa (rMEQ, sonno, pausa), lo stesso del modulo del piano
    // 19/12 (Fase 1 punto 6): da Aspetto a qui; «Spegni» in Oggi e «Mostra tutto» nei conservati la spengono, qui si riaccende
    riga('Modalità esame', selettore([['auto', 'Ultimi 21 giorni'], ['no', 'Spenta']], i.modoEsame === 'no' ? 'no' : 'auto', function (this: HTMLSelectElement) { salva({ modoEsame: this.value as Impostazioni['modoEsame'] }); })),
    // 20/12 voce 3: come parla Wind nella chat e nelle rispiegazioni (non il livello del linguaggio, che viene dal profilo)
    riga('Carattere di Wind', Object.assign(selettore(Object.entries(CARATTERI_WIND).map(([k, c]) => [k, c[0]]), i.carattereWind || 'amichevole', function (this: HTMLSelectElement) { salva({ carattereWind: this.value as Impostazioni['carattereWind'] }); }), { className: 'carattere-wind' })),
    riga('Profilo di studio', h('button.btn-testo.prof-modifica', { onclick: () => void PianiAI.chiediProfilo().then(() => disegna()) }, PianiAI.profiloSalvato() ? 'Modifica' : 'Compila')),
    riga('Nuova sezione Studio', selettore([['no', 'Spenta'], ['si', 'In prova']], studioNuovo() ? 'si' : 'no', function (this: HTMLSelectElement) { salva({ strutturaNuova: this.value === 'si' }); })),   // «Studio unico» (22/12)
    VecchieSchede.ci() ? riga('Vecchie schede (Step)', Object.assign(selettore([['archiviate', 'Archiviate'], ['visibili', 'Visibili']], VecchieSchede.attivo() ? 'archiviate' : 'visibili', function (this: HTMLSelectElement) { salva({ vecchieSchede: this.value as Impostazioni['vecchieSchede'] }); }), { className: 'vecchie-schede' })) : null,
    h('div.tenue.piccolo', null, 'Le schede fatte tornano nei ripassi (FSRS) quando stai per dimenticarle. Circa ' + Ripassi.MIN_SCHEDA + ' min a scheda.'));
}

// ---------- Trascinamento degli eventi (vista Giorno/Settimana) ----------
// Tieni premuto (circa 0,3 s) e trascina per spostare; trascina la lineetta in basso per cambiare la durata.
// Passi di 15 minuti; nella settimana si può spostare anche di giorno. Le serie chiedono "solo questo / tutta la serie".
const PASSO = 15;
let ultimoTrascino = -1;   // U-017: istante dell'ultimo trascinamento partito (lo scorrimento del calendario lo ignora)
function trascinabile(el: HTMLElement, o: Occ, nGiorni: number): HTMLElement {
  let x0 = 0, y0 = 0, attivo = false, ridim = false, dMin = 0, dGiorni = 0, timer = 0, larg = 0, mosso = false, pid = -1;
  const reset = () => { clearTimeout(timer); el.classList.remove('trascino'); el.style.transform = ''; el.style.height = el.dataset.h || el.style.height; attivo = false; pid = -1; };
  el.addEventListener('pointerdown', (e: PointerEvent) => {
    if (e.button !== 0) return;
    x0 = e.clientX; y0 = e.clientY; mosso = false; dMin = 0; dGiorni = 0; pid = e.pointerId;
    ridim = (e.target as HTMLElement).classList.contains('gr-maniglia');
    larg = (el.parentElement as HTMLElement).getBoundingClientRect().width;
    el.dataset.h = el.style.height;
    const parti = () => { if (!el.isConnected) return; attivo = true; ultimoTrascino = performance.now(); el.classList.add('trascino'); try { el.setPointerCapture(pid); } catch (_) { /* niente */ } try { navigator.vibrate && navigator.vibrate(15); } catch (_) { /* niente */ } };
    if (e.pointerType === 'mouse' || ridim) parti(); else timer = window.setTimeout(parti, 300);
  });
  el.addEventListener('pointermove', (e: PointerEvent) => {
    if (e.pointerId !== pid) return;
    const dx = e.clientX - x0, dy = e.clientY - y0;
    if (!attivo) { if (Math.abs(dx) > 8 || Math.abs(dy) > 8) clearTimeout(timer); return; }
    if (Math.abs(dx) > 3 || Math.abs(dy) > 3) mosso = true;
    dMin = Math.round((dy / ORA_PX) * 60 / PASSO) * PASSO;
    if (ridim) { const h0 = parseFloat(el.dataset.h || '0'); el.style.height = Math.max(ORA_PX / 4, h0 + (dMin / 60) * ORA_PX) + 'px'; return; }
    dGiorni = nGiorni > 1 ? Math.round(dx / larg) : 0;
    el.style.transform = 'translate(' + dGiorni * larg + 'px,' + (dMin / 60) * ORA_PX + 'px)';
  });
  el.addEventListener('touchmove', (e: TouchEvent) => { if (attivo) e.preventDefault(); }, { passive: false });
  const fine = (e: PointerEvent) => {
    if (e.pointerId !== pid) return;
    const eraAttivo = attivo && mosso, dm = dMin, dg = dGiorni, r = ridim;
    reset();
    if (!eraAttivo || (!dm && !dg)) return;
    el.dataset.trascinato = '1'; setTimeout(() => delete el.dataset.trascinato, 50);
    spostaOccorrenza(o, r ? 0 : dm + dg * 1440, dm);
  };
  el.addEventListener('pointerup', fine);
  el.addEventListener('pointercancel', (e: PointerEvent) => { if (e.pointerId === pid) reset(); });
  // dopo un trascinamento non deve aprirsi l'editor
  el.addEventListener('click', (e: Event) => { if (el.dataset.trascinato) { e.stopImmediatePropagation(); e.preventDefault(); } }, true);
  return el;
}
/** Sposta un'occorrenza: deltaInizio (min) sposta tutto, deltaFine (min) allunga/accorcia solo la fine (ridimensionamento). */
async function spostaOccorrenza(o: Occ, deltaInizio: number, deltaFine: number): Promise<void> {
  const ridim = deltaInizio === 0;
  const nuovoI = piuMinutiOrologio(o.inizio, deltaInizio), nuovaF = piuMinutiOrologio(o.fine, ridim ? deltaFine : deltaInizio);   // U-015
  if (nuovaF <= nuovoI) return;
  const ev = Stato.prendi<Evento>(o.ev.id); if (!ev) return;
  if (!ev.rrule) { ev.inizio = dtStr(nuovoI); ev.fine = dtStr(nuovaF); Stato.salva(ev); avviso('Spostato: ' + ev.titolo + ' · ' + dataBreve(nuovoI) + ' ' + hm(nuovoI) + '–' + hm(nuovaF)); return; }
  const era = copiaDi(ev), s = await chiedi('Evento ricorrente', [{ testo: 'Solo questo evento', valore: 'uno' }, { testo: 'Tutta la serie', valore: 'tutti' }], ev.titolo); if (!s) return;
  // 28/12: con la domanda aperta può arrivare una modifica da un altro dispositivo. Si sposta la serie com'è adesso; se intanto sono cambiati orari o ripetizione, il gesto era su un'altra serie. Test: test/serie_trascinata.py
  const c = Stato.prendi<Evento>(ev.id); if (!c) { nonCe('evento'); return; }
  const no = (['inizio', 'fine', 'rrule', 'exdate'] as (keyof Evento)[]).filter(k => testoCampo(era[k]) !== testoCampo(c[k])); if (no.length) { cambiatoAltrove([[c.titolo, no]], false); return; }
  if (s === 'uno') Serie.stacca(c, o.chiave, { inizio: dtStr(nuovoI), fine: dtStr(nuovaF) });   // U-014: modulo Serie
  else Serie.sposta(c, deltaInizio, ridim ? deltaFine : deltaInizio);
}
