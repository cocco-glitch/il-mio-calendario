// 07-rami12coda.ts — N122 (01/01/2027, schizzo approvato dall'utente via B). Chunk coda-rami.js, solo a layout nuovo acceso.
// La coda dei quiz nella schermata con l'anello: tutti gli argomenti, per piano, ognuno col suo menu. Qui si disegna soltanto: chi genera, chi è «il prossimo»
// e perché la coda è ferma li dice chi chiama, dalla stessa regola del motore. Una copia della regola qui dentro prima o poi direbbe il falso.

/** `chiave` = piano + argomento (U1, U2… ci sono in ogni piano). `esce`: genera ancora, e a fine lotto va in pausa o esce dalla coda. */
interface RigaCoda { chiave: string; piano: string; titolo: string; pronte: number; serve: number; /** id del lavoro, se ce n'è uno */ lavoro?: string; stato: 'corso' | 'coda' | 'pausa' | 'corta' | 'errore' | 'libro' | 'pronta' | 'tolta'; fase?: string; esce?: 'pausa' | 'tolta'; motivo?: string; davanti?: boolean }
interface DatiCoda { righe: RigaCoda[]; /** nell'ordine in cui vanno a schermo */ piani: { id: string; nome: string; sotto?: string; /** il suo libro non arriva: la frase intera */ manca?: string }[]; prossimo?: string; /** ora di ripresa, già scritta */ limite?: string; ferma?: boolean; /** perché non genera nessuno, in parole */ perche?: string; minuti?: number; carte?: number; nota?: string }
interface AzioniCoda { prima(r: RigaCoda): void; pausa(r: RigaCoda): void; riprendi(r: RigaCoda): void; togli(r: RigaCoda): void; libro(piano: string): void; ferma(): void; riparti(): void; aggiungi(): void; torna(): void }
/** Ciò che la coda sa già, per piano, più i lavori. `primo` = il lavoro che CodaQuiz.inOrdine mette davanti (niente se non è certo); `inVolo` = chi aspetta una risposta già chiesta. */
interface FonteCoda { gruppi: { p: { id: string; titolo: string; materia?: string }; ids: Iterable<string>; unita: Map<string, { titolo?: string }>; cop: Map<string, { pronte: number }>; quote: Map<string, { quantita: number }>; errore?: string }[];
  lavori: LavoroQuiz[]; primo?: string; inVolo: Set<string>; /** si stanno ancora creando i lavori */ creando?: boolean; pronte(l: LavoroQuiz): number; fase(l: LavoroQuiz): string }

/** N121: un piano della giornata con gli argomenti scelti e i conti suoi. `errore`: i suoi argomenti non sono partiti; `scarico`: il libro non è arrivato, non «non si legge»; `quanto`: la quantità scelta (1–4) se diversa da quella della corsa. */
interface GruppoCoda { p: PkPianoAI; ids: Set<string>; unita: Map<string, UnitaPianoCoda>; cop: Map<string, CopertoQuiz>; quote: Map<string, QuotaMicrostepQuiz>; errore?: string; scarico?: boolean; quanto?: number }
/** Ciò che la schermata prende da CodaQuizUI: la corsa (esegui, creaLavori, ferma) resta una sola, là. */
interface PonteCoda { account: string; giornate: GruppoCoda[]; stato: HTMLElement; /** «Serve una chiave AI»: in vista solo se manca */ guida: HTMLElement; disegna(): Promise<void>; esegui(l: LavoroQuiz): Promise<void>; creaLavori(G: GruppoCoda[], riapri: boolean): Promise<LavoroQuiz | null>; ferma(): Promise<void>; chiudi(): void;
  daFare(l: LavoroQuiz): boolean; pianiAI(): PkPianoAI[]; gruppo(p: PkPianoAI, ids: string[]): GruppoCoda; materiaDi(p: PkPianoAI): string; erroreDi(g: GruppoCoda): string; nCarte(l: LavoroQuiz[]): number; quanto(fermo: boolean, pronte: number, restano: number): number;
  viva(): boolean; ora(): { occupato: boolean; creando: boolean; fermata: boolean; fase: number }; /** dopo «Ferma tutto» si ricomincia */ riparti(): void; /** anche le flashcard? (senza argomento: lo dice e basta) */ carte(si?: boolean): boolean; /** ciò che la pillola riapre */ ricorda(): void }

const CodaRami = (() => {
  const CSS = `.cd { overflow-anchor: none; } .cd :is(h3, p, ul) { margin: 0; } .cd ul { padding: 0; list-style: none; } .cd small { font-size: 14px; font-variant-numeric: tabular-nums; }
.cd-capo { display: grid; grid-template-columns: 104px minmax(0, 1fr); gap: 16px; align-items: center; overflow-wrap:anywhere; } .cd-capo h3 { font: 600 18px/1.3 var(--font-base); } .cd-tasti { margin-top: 16px; } .cd > .cr-fila { margin-top: 4px; } .cd-capo p, .cd-manca { font-size: 15px; } .cd-capo p { margin-top: 4px; color: var(--tenue); }
.cd circle { fill: none; stroke: var(--linea); stroke-width: 3; } .cd .pieno { stroke: var(--accento); stroke-linecap: round; transition: stroke-dashoffset var(--mv-medio) var(--curva); } .cd-anello { display: block; } .cd-anello circle { stroke-width: 12; } .fatto > .pieno { stroke: var(--ok); } .fermo > .pieno { stroke: var(--muto); }
.cd text { fill: var(--testo); text-anchor: middle; font: 600 48px var(--font-base); font-variant-numeric: tabular-nums; } .cd .d { fill: var(--tenue); font-size: 26px; font-weight: 400; }
.cd-tasti, .cd-manca { display: flex; flex-wrap: wrap; align-items: stretch; gap: 8px; } .cd-tasti .btn { flex: 1 1 128px; min-height: 48px; display: flex; align-items: center; justify-content: center; gap: 8px; } .cd-manca { align-items: center; padding: 0 4px 8px; } .cd-manca p { flex: 1 1 160px; } .cd-manca .btn { min-height: 44px; }
.cd .cr-fila { gap: 16px; } .cd .cr-g::before { top: -16px; } .cd .cr-g :is(h3, summary) { font-size: 16px; font-weight: 600; } .cd .cr-g span { font-weight: 400; } .cd .cr-g :is(h3, summary) span { font-size: 14px; margin-left: 8px; }
.cd summary { display: flex; align-items: center; list-style: none; } .cd summary .ico { margin-left: auto; } .cd [open] > summary .ico { transform: rotate(180deg); }
.cd .cr-r { padding: 8px 12px; } .cd .cr-r b { font-weight: 400; } .cd .cr-r > .ico { color: var(--muto); } .guarda small { color: var(--testo); } .cr-r > .cd-s { width: 26px; height: 26px; flex: none; display: grid; place-items: center; color: var(--tenue); } .cr-r > .ok { color: var(--ok); }
@media (min-width: 1000px) { dialog:has(.cd) .foglio { max-width: 1000px; } .cd > .cr-fila { margin: 0; } .cd { display: grid; grid-template-columns: 300px minmax(0, 1fr); gap: 0 40px; align-items: start; } .cd-alto { position: sticky; top: 0; } .cd .cr-g:first-child::before { top: 0; } }`;
  /** Il filo dei rami e le righe sono quelli di «Crea» (CreaRami.stili): chi chiama carica prima crea-rami.js, che serve anche ad «Aggiungi argomenti». */
  const stili = () => { if (typeof CreaRami !== 'undefined') CreaRami.stili(); if (!document.getElementById('cd-stili')) document.head.append(h('style', { id: 'cd-stili' }, CSS)); };
  /** Il codice dell'argomento da solo non basta: due piani hanno gli stessi (U1, U2…). */
  const chiave = (piano: unknown, id: unknown) => (piano || '') + '|' + id;
  const arg = (n: number) => plurale(n, 'argomento', 'argomenti'), dom = (n: number) => plurale(n, 'domanda', 'domande'), dp = (n: number) => plurale(n, 'domanda pronta', 'domande pronte');
  const restano = (n: number) => !n ? 'Non ha ancora domande: puoi rimetterlo quando vuoi' : n === 1 ? 'La domanda già pronta resta nel quiz' : 'Le ' + n + ' domande già pronte restano nel quiz';
  const via = (r: RigaCoda) => r.stato === 'pronta' || r.stato === 'tolta', guarda = (r: RigaCoda) => r.stato === 'corta' || r.stato === 'errore' || r.stato === 'libro';

  /** Dai lavori veri alle righe (funzione pura). Chi genera lo dice lo stato del lavoro o una risposta ancora in volo; il prossimo lo dice il motore (`primo`), mai l'ordine a schermo. */
  function dati(f: FonteCoda): DatiCoda {
    const peso: Record<string, number> = { in_esecuzione: 0, in_coda: 1, in_pausa: 2, completato: 3, annullato: 4 }, di = (l: LavoroQuiz) => chiave(l.specifica.pianoId, l.specifica.microstep || l.id);
    const L = new Map<string, LavoroQuiz>(); for (const l of f.lavori) { const x = L.get(di(l)); if (!x || peso[l.stato] < peso[x.stato]) L.set(di(l), l); }
    const righe = f.gruppi.flatMap(g => [...g.ids].map((id): RigaCoda => {
      const k = chiave(g.p.id, id), l = L.get(k), fatte = l ? f.pronte(l) : 0, pronte = Math.max(fatte, g.cop.get(id)?.pronte || 0);
      // un argomento con domande arrivate da un altro dispositivo: il lavoro chiede solo quelle che mancano, `serve` è il totale
      const serve = Math.max(pronte, Number(l?.specifica.serve || l?.specifica.quantita) || g.quote.get(id)?.quantita || 0), r: RigaCoda = { chiave: k, piano: g.p.id, titolo: g.unita.get(id)?.titolo || String(l?.specifica.argomento || id), pronte, serve, stato: 'coda' };
      r.lavoro = l?.id; const err = l?.ultimoErrore || '', vola = !!l && f.inVolo.has(l.id);
      if (!l && !f.creando) r.motivo = 'Non è entrato in coda';   // testo da approvare dall'utente (lo porta B)
      if (!l) r.stato = pronte && pronte >= serve ? 'pronta' : g.errore ? 'libro' : f.creando ? 'coda' : 'errore';
      else if (l.stato === 'in_esecuzione' || vola) { r.stato = 'corso'; r.fase = f.fase(l); if (l.stato === 'in_pausa' || l.stato === 'annullato') r.esce = l.stato === 'in_pausa' ? 'pausa' : 'tolta'; }
      else if (l.stato === 'annullato') r.stato = 'tolta';
      else if (l.stato === 'in_coda') r.davanti = !!l.prioritaIl;
      else if (pronte >= serve) r.stato = 'pronta';
      else if (l.stato === 'in_pausa' && !err) r.stato = 'pausa';
      else { r.stato = !err || /lotti di fila/.test(err) ? 'corta' : 'errore'; r.motivo = err; }
      return r;
    }));
    const nome = (p: FonteCoda['gruppi'][0]['p']) => p.materia || p.titolo, primo = f.lavori.find(l => l.id === f.primo);
    return { righe, piani: f.gruppi.map(({ p }) => ({ id: p.id, nome: nome(p), sotto: f.gruppi.some(y => y.p !== p && nome(y.p) === nome(p)) ? p.titolo : undefined })), prossimo: primo && di(primo) };
  }

  /** Lo stato a parole. «Il prossimo» solo per la chiave che dice il motore: se non è certo (limite, attesa) chi chiama non la passa. */
  function dice(r: RigaCoda, d: DatiCoda): string {
    const q = r.pronte + ' di ' + r.serve, n = r.pronte ? q : dom(r.serve);
    if (via(r)) return dp(r.pronte) + (r.stato === 'tolta' ? ', tolto dalla coda' : '');
    if (r.esce) return q + ', finisco le domande iniziate';
    return r.stato === 'corta' ? q + '. Da queste pagine non escono altre domande valide' : r.stato === 'errore' ? q + '. ' + (r.motivo || 'Non è riuscito') : r.stato === 'libro' ? n + ', aspetta il libro'
      : r.stato === 'pausa' ? 'In pausa, ' + q : r.stato === 'corso' ? q + ', ' + (d.limite ? 'riprende alle ' + d.limite : r.fase || 'leggo le pagine') : (r.chiave === d.prossimo ? 'Il prossimo, ' : '') + n;
  }
  function voci(r: RigaCoda, d: DatiCoda, a: AzioniCoda): VoceLungo[] {
    const gira = r.stato === 'corso' && !d.limite, v: (VoceLungo | false)[] = [
      r.stato === 'coda' && r.chiave !== d.prossimo && { t: 'Fai prima', sotto: 'Parte appena si libera un posto', ic: 'su', f: () => a.prima(r) },
      (r.stato === 'coda' || r.stato === 'corso' && !r.esce) && { t: 'Metti in pausa', sotto: gira ? 'Finisce le domande iniziate, poi si ferma' : 'Gli altri vanno avanti', ic: 'pausa', f: () => a.pausa(r) },
      (r.stato === 'pausa' || r.esce === 'pausa') && { t: 'Riprendi', sotto: r.esce ? 'Continua senza fermarsi' : 'Riparte da qui, prima degli altri', ic: 'play', f: () => a.riprendi(r) },
      r.stato === 'libro' && { t: 'Riprova il libro', sotto: 'Vale per tutti gli argomenti di questo libro', ic: 'ripeti', f: () => a.libro(r.piano) },
      (r.stato === 'corta' || r.stato === 'errore') && { t: 'Riprova', sotto: 'Usa altre richieste all’AI e può finire uguale', ic: 'ripeti', f: () => a.riprendi(r) },
      r.esce !== 'tolta' && { t: 'Togli dalla coda', sotto: restano(r.pronte), ic: 'x', f: () => a.togli(r) }];   // non in rosso (B, 01/01): non si perde niente e c'è «Annulla»
    return v.filter(Boolean) as VoceLungo[];
  }
  const cerchio = (r: number, f: number, n: number, cx: number) => {
    const c = 2 * Math.PI * r;
    return '<circle cx="' + cx + '" cy="' + cx + '" r="' + r + '"/>' + (f ? '<circle class="pieno" cx="' + cx + '" cy="' + cx + '" r="' + r + '" stroke-dasharray="' + c.toFixed(1) + '" stroke-dashoffset="' + (c * (1 - Math.min(1, f / (n || 1)))).toFixed(1) + '" transform="rotate(-90 ' + cx + ' ' + cx + ')"/>' : ''); };
  const svg = (n: number, dentro: string, c = false): Node => { const t = document.createElement('template'); t.innerHTML = '<svg' + (c ? ' class="ico"' : '') + ' width="' + n + '" height="' + n + '" viewBox="0 0 ' + n + ' ' + n + '" aria-hidden="true">' + dentro + '</svg>'; return t.content.firstChild!; };
  function segno(r: RigaCoda, d: DatiCoda): [string, () => Node] {
    const ic = via(r) ? 'spunta' : r.stato === 'libro' || d.limite && !guarda(r) && r.stato !== 'pausa' ? 'sveglia' : r.stato === 'pausa' ? 'pausa' : guarda(r) ? 'avvertenza' : '';
    return [ic || r.pronte + '/' + r.serve, () => ic ? icona(ic, 20) : svg(26, cerchio(10, r.pronte, r.serve, 13))];
  }
  /** Il messaggio in alto: che cosa succede, e quanto manca o perché è ferma. */
  function messaggio(d: DatiCoda, pronte: number, manca: number): [string, string] {
    const c = d.righe.filter(r => r.stato === 'corso'), attivi = c.length + d.righe.filter(r => r.stato === 'coda').length, pausa = d.righe.some(r => r.stato === 'pausa'), g = d.righe.filter(guarda).length;
    if (!d.righe.length) return ['La coda è vuota', 'Aggiungi gli argomenti da preparare.'];
    if (d.limite && attivi) return ['Riprendo da solo alle ' + d.limite, 'L’AI gratuita ha finito le richieste e si ricarica. Intanto puoi riordinare la coda.'];
    if (d.ferma && c.length) return ['Finisco le domande iniziate', 'Poi la coda si ferma.'];
    if (!attivi && pausa) return ['Coda in pausa', !pronte ? 'Nessuna domanda ancora.' : pronte === 1 ? 'La domanda pronta si studia già.' : 'Le ' + pronte + ' domande pronte si studiano già.'];
    if (!attivi) return g ? ['Fatto, con ' + arg(g) + ' da guardare', (manca === 1 ? 'Manca 1 domanda' : 'Mancano ' + manca + ' domande') + '. Quelle pronte si studiano già.']
      : [dp(pronte) + (d.carte ? ' e ' + d.carte + ' flashcard' : '') + ' su ' + arg(d.righe.length), 'Ogni domanda ha superato il controllo sulle pagine del libro.'];
    if (!c.length) return ['In attesa', d.perche || 'Riprendo tra pochi secondi.'];
    return [c.length > 1 ? 'Lavoro su ' + c.length + ' argomenti insieme' : 'Lavoro su «' + c[0].titolo + '»', (d.minuti ? 'Finisco tra circa ' + plurale(d.minuti, 'minuto', 'minuti') + '. ' : 'Il tempo lo stimo dalle prime domande. ') + 'Tieni aperta l’app.'];
  }

  /** Una schermata che resta la stessa: `mostra` aggiorna le righe che ci sono, così il dito, il fuoco e il punto in cui si legge non si perdono. */
  function crea(a: AzioniCoda): { el: HTMLElement; mostra: (d: DatiCoda) => void } {
    stili(); const righe = new Map<string, { li: HTMLElement; b: HTMLElement; s: HTMLElement; p: HTMLElement; t: HTMLElement; via: boolean; seg: string }>();
    const scrivi = (e: HTMLElement, t: string) => { if (e.textContent !== t) e.textContent = t; };
    let dati: DatiCoda = { righe: [], piani: [] }, forma = '', aperti = false, scarto = 0;   // scarto: lo scorrimento si arrotonda, e mezzo punto a ogni giro diventava una deriva
    const anello = h('div'), m1 = h('h3', { role: 'status' }), m2 = h('p'), tasti = h('div.cd-tasti'), rami = h('div.cr-fila');
    const el = h('div.cd.cr', { 'data-coda': '' }, h('div.cd-alto', null, h('div.cd-capo', null, anello, h('div', null, m1, m2)), tasti), rami);
    const tasto = (k: string, t: string, ic: string, f: () => void, pieno = false) => h('button.btn' + (pieno ? '' : '.neutro'), { type: 'button', 'data-k': k, onclick: f }, ic ? icona(ic, 20) : null, t);
    function riga(r: RigaCoda, conPiano: boolean): HTMLElement {
      let x = righe.get(r.chiave); const v = via(r);
      if (!x || x.via !== v) {
        const s = h('span.cd-s'), t = h('b'), p = h('small'), apre = () => { const o = dati.righe.find(y => y.chiave === r.chiave); if (o) apriMenuLungo(b, voci(o, dati, a), o.titolo); };
        const b: HTMLElement = v ? h('div.cr-r', null, s, h('span', null, t, p)) : h('button.cr-r', { type: 'button', 'data-riga': r.chiave, 'aria-haspopup': 'menu', onclick: apre, oncontextmenu: (e: Event) => { e.preventDefault(); apre(); } }, s, h('span', null, t, p), svg(20, '<path d="M4 10h.01M10 10h.01M16 10h.01" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/>', true));
        righe.set(r.chiave, x = { li: h('li', null, b), b, s, p, t, via: v, seg: '' });
      }
      const nome = conPiano && dati.piani.length > 1 ? dati.piani.find(y => y.id === r.piano)!.nome + ', ' : '', w = dice(r, dati), [k, fa] = segno(r, dati);
      scrivi(x.t, r.titolo); scrivi(x.p, nome + (nome ? w.replace(/^I[ln] /, y => y.toLowerCase()) : w)); x.b.classList.toggle('guarda', guarda(r));
      if (x.seg !== k) { x.seg = k; x.s.className = 'cd-s' + (v ? ' ok' : ''); x.s.replaceChildren(fa()); }
      return x.li;
    }
    function mostra(d: DatiCoda): void {
      // ciò che si sta leggendo resta fermo: si misura prima di scrivere, perché anche un testo che va a capo sposta le righe sotto. Col testo grande il foglio è ingrandito (zoom) e lo scorrimento no: la misura si riporta alla sua scala
      const ordine = [...rami.querySelectorAll<HTMLElement>('[data-riga]')], alto = (x: HTMLElement) => x.getBoundingClientRect().top;
      let sc: HTMLElement | null = el.parentElement; while (sc && !(sc.scrollHeight > sc.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(sc).overflowY))) sc = sc.parentElement;
      const cima = sc ? alto(sc) : 0, fermo = sc?.scrollTop ? ordine.find(x => alto(x) >= cima) : undefined, y0 = fermo ? alto(fermo) - scarto : 0;
      const resta = () => { scarto = 0; if (fermo?.isConnected) { sc!.scrollTop += (alto(fermo) - y0) / zoomDi(fermo); scarto = alto(fermo) - y0; if (Math.abs(scarto) > 2) scarto = 0; } };
      dati = d; const visti = d.righe.filter(r => r.stato !== 'tolta' || r.pronte), somma = (f: (r: RigaCoda) => number) => visti.reduce((n, r) => n + f(r), 0), serve = (r: RigaCoda) => r.stato === 'tolta' ? r.pronte : r.serve, pronte = somma(r => r.pronte), tot = somma(serve);
      const attivi = visti.some(r => r.stato === 'corso' || r.stato === 'coda'), pausa = visti.some(r => r.stato === 'pausa'), g = visti.some(guarda);
      const [t1, t2] = messaggio({ ...d, righe: visti }, pronte, tot - pronte); scrivi(m1, t1); scrivi(m2, t2 + (d.nota ? ' ' + d.nota : ''));
      const c = anello.querySelector('.pieno'), fatto = visti.length && !attivi && !pausa && !g, cl = 'cd-anello' + (fatto ? ' fatto' : !attivi || d.limite ? ' fermo' : '');
      if (!c !== !pronte || !anello.firstChild) anello.innerHTML = '<svg width="104" height="104" viewBox="0 0 200 200" role="img">' + cerchio(86, pronte, tot, 100) + '<text x="100" y="96"></text><text class="d" x="100" y="124"></text><text class="d" x="100" y="150"></text></svg>';
      else if (c) c.setAttribute('stroke-dashoffset', (2 * Math.PI * 86 * (1 - pronte / (tot || 1))).toFixed(1));
      const svg = anello.firstChild as SVGElement; svg.setAttribute('class', cl); svg.setAttribute('aria-label', pronte + ' di ' + tot + ' domande pronte'); [String(pronte), 'di ' + tot, tot === 1 ? 'pronta' : 'pronte'].forEach((t, i) => { svg.querySelectorAll('text')[i].textContent = t; });

      // «Adesso»: chi genera davvero, poi chi è stato portato davanti. Il resto per piano, in fondo i pronti
      const su = visti.filter(r => r.stato === 'corso').concat(visti.filter(r => r.stato === 'coda' && r.davanti)), resto = visti.filter(r => !via(r) && !su.includes(r)), pronti = visti.filter(via), senza = (id: string) => resto.some(r => r.piano === id && r.stato === 'libro');
      const gruppi: [string, RigaCoda[]][] = [['', su], ...d.piani.map((p): [string, RigaCoda[]] => [p.id, resto.filter(r => r.piano === p.id)]), ['pronti', pronti]];
      const comandi = attivi && !d.ferma ? 'f' : pausa || d.ferma ? 'r' : visti.length ? 't' : '', genera = su.some(r => r.stato === 'corso') && !d.limite;
      const nuova = JSON.stringify([comandi, genera, attivi, d.piani, gruppi.map(([k, l]) => [k, l.map(r => r.chiave + (via(r) ? '+' : '')), senza(k)])]);   // d.piani porta anche la frase del libro che manca
      for (const [k, l] of gruppi) for (const r of l) riga(r, !k || k === 'pronti');
      if (nuova === forma) { resta(); return; } forma = nuova;

      // la forma cambia: le righe si spostano, non si rifanno. Il fuoco torna dov'era (o sul tasto vicino, se l'argomento è uscito)
      const su0 = document.activeElement as HTMLElement | null, dentro = !!su0 && el.contains(su0), chi = dentro ? su0!.dataset.riga || su0!.dataset.k : '', posto = ordine.indexOf(su0!);
      tasti.replaceChildren(...[comandi === 'f' ? tasto('ferma', 'Ferma tutto', 'pausa', a.ferma) : comandi === 'r' ? tasto('ferma', 'Riprendi tutto', 'play', a.riparti, true) : comandi ? tasto('ferma', 'Torna al piano', '', a.torna, true) : null, tasto('piu', 'Aggiungi argomenti', 'piu', a.aggiungi, !comandi)].filter(Boolean) as Node[]);
      const lista = (l: RigaCoda[]) => h('ul.cr-l', null, l.map(r => righe.get(r.chiave)!.li));
      rami.replaceChildren(...gruppi.filter(x => x[1].length).map(([k, l]) => {
        const p = d.piani.find(x => x.id === k);
        if (k === 'pronti') return h('section.cr-g', null, h('details', { open: aperti, ontoggle: (e: Event) => { aperti = (e.currentTarget as HTMLDetailsElement).open; } }, h('summary', { 'data-k': 'pronti' }, 'Pronti', h('span', null, arg(l.length)), icona('giu', 18)), lista(l)));
        return h('section.cr-g', null, h('h3', null, !p ? genera ? 'Adesso' : 'In cima' : d.piani.length > 1 ? p.nome : 'Da fare', p ? h('span', null, (p.sotto ? p.sotto + ', ' : '') + arg(l.length)) : null),
          p && senza(k) ? h('div.cd-manca', null, h('p', null, p.manca || ''), h('button.btn.neutro', { type: 'button', 'data-k': 'libro-' + k, onclick: () => a.libro(k) }, 'Riprova')) : null, lista(l));
      }));
      const tocca = [...el.querySelectorAll<HTMLElement>('[data-riga], [data-k]')];
      if (dentro && !document.activeElement?.closest('.cd')) (tocca.find(x => (x.dataset.riga || x.dataset.k) === chi) || ordine.slice(posto + 1).concat(ordine.slice(0, Math.max(0, posto)).reverse()).find(x => x.isConnected) || tocca[0])?.focus({ preventScroll: true });
      resta();
    }
    return { el, mostra };
  }
  /** La schermata attaccata alla coda vera. I fatti vengono dal motore; qui stanno ciò che si vede e i gesti. */
  function aggancia(p: PonteCoda): { el: HTMLElement; mostra: (l: LavoroQuiz[]) => void } {
    const viste = new Map<string, GruppoCoda>(), firme = new Map<string, string>(), tolti = new Set<string>(), FASE = ['leggo le pagine', 'scrivo le domande', 'controllo le domande'];
    let ultimi: DatiCoda = { righe: [], piani: [] }, lavori: LavoroQuiz[] = [], guarda = 0, salto = false, partita = false;
    /** Tutta la coda, non solo gli argomenti di questa apertura: «Il prossimo» può essere di un altro piano. Chi è entrato nella vista ci resta, così le domande pronte non calano. */
    function gruppi(L: LavoroQuiz[]): FonteCoda['gruppi'] {
      for (const g of p.giornate) viste.set(g.p.id, { ...g, ids: new Set([...viste.get(g.p.id)?.ids || [], ...g.ids]) });
      for (const l of L) if (/^in_/.test(l.stato)) {
        const pid = String(l.specifica.pianoId || ''), x = p.pianiAI().find(y => y.id === pid);
        if (!viste.has(pid)) viste.set(pid, x ? p.gruppo(x, []) : { p: { id: pid, titolo: 'Altre domande' } as PkPianoAI, ids: new Set(), unita: new Map(), cop: new Map(), quote: new Map() });
        viste.get(pid)!.ids.add(String(l.specifica.microstep || l.id));
      }
      // le domande già pronte degli altri piani (quelle dei piani scelti le conta già la corsa): si ricontano quando cambiano
      for (const [pid, g] of viste) if (pid && !p.giornate.some(x => x.p.id === pid)) {
        const f = L.filter(l => l.specifica.pianoId === pid).map(l => (l.risultati || []).length).join();
        if (f !== firme.get(pid)) { firme.set(pid, f); void CodaQuiz.coperti(p.account, pid).then(c => { g.cop = c; mostra(lavori); }); }
      }
      return [...viste.values()].map(g => ({ ...g, p: { id: g.p.id, titolo: g.p.titolo.replace(/ entro .*$/, ''), materia: g.p.vincoliAI && p.materiaDi(g.p) } }));
    }
    function mostra(tutti: LavoroQuiz[]): void {
      const o = p.ora(); lavori = tutti; partita ||= o.creando || !p.giornate.length; if (!partita || !p.viva()) return;   // prima dei conti non si sa quante domande servono
      const ora = Date.now(), L = tutti.filter(p.daFare), girano = L.filter(l => l.stato === 'in_esecuzione' || CodaQuiz.inVolo.has(l.id)).length;
      const attivi = L.filter(l => /^in_(coda|esecuzione)$/.test(l.stato)), pronti = CodaQuiz.inOrdine(L, ora), vuoto = o.occupato && !o.fermata && !girano && !!pronti.length;
      clearTimeout(guarda); const riguarda = (ms: number) => { guarda = window.setTimeout(() => { if (p.viva()) void p.disegna(); }, ms); };
      if (vuoto && !salto) { salto = true; riguarda(700); return; }   // fra un gruppo e l'altro, per un attimo, non genera nessuno: la schermata non sfarfalla
      salto = vuoto; if (!o.occupato && L.some(l => l.stato !== 'in_esecuzione' && CodaQuiz.inVolo.has(l.id))) riguarda(1000);
      // fermi tutti fino a un'ora: «Il prossimo» non è certo, e il motivo si dice
      const attesa = !girano && attivi.length && !pronti.length ? Math.min(...attivi.map(l => l.prossimoTentativoIl || 0)) : 0, alle = attesa ? hm(new Date(attesa)) : '';
      const senzaRete = navigator.onLine === false, muta = !p.guida.hidden, G = gruppi(L);
      const d = dati({ gruppi: G, lavori: L, primo: attesa || senzaRete || muta ? undefined : pronti[0]?.id, inVolo: CodaQuiz.inVolo, creando: o.creando,
        pronte: l => CodaQuiz.valideDi(l.risultati || [], l.revisioni || []), fase: () => girano > 1 ? 'preparo le domande' : FASE[o.fase] });
      for (const r of d.righe) if (tolti.has(r.chiave) && r.stato !== 'corso') r.stato = 'tolta';
      for (const g of p.giornate) if (g.errore) d.piani.find(x => x.id === g.p.id)!.manca = p.erroreDi(g);
      const pronte = d.righe.reduce((n, r) => n + r.pronte, 0), restano = d.righe.reduce((n, r) => n + (r.stato === 'tolta' ? 0 : r.serve - r.pronte), 0);
      d.minuti = p.quanto(!girano && !vuoto, pronte, restano); if (p.carte()) d.carte = p.nCarte(L);
      if (alle && !muta && !IA.claude && attivi.some(l => /limit|quota|429/i.test(l.ultimoErrore || ''))) d.limite = alle;
      d.ferma = !attivi.length && (o.fermata || L.some(CodaQuiz.fermato));
      d.perche = muta ? 'Serve una chiave AI: la guida è qui sopra.' : ((senzaRete ? 'Manca la connessione. ' : o.creando ? p.stato.textContent || 'Leggo il libro.' : '') + (alle ? 'Riprovo da solo alle ' + alle + '.' : '')).trim();
      if (CodaQuizUI.syncFerma()) d.nota = 'Non riesco a sincronizzare: se generi anche su un altro dispositivo, le stesse domande mancanti si aggiungono due volte.';
      v.mostra(ultimi = d); p.stato.hidden = !/^Generazione interrotta/.test(p.stato.textContent || '');
    }
    /** Ogni gesto: lo fa il motore, poi si ridisegna; se la coda era ferma parte il primo in ordine. */
    async function gesto(f: () => Promise<unknown>): Promise<void> {
      try { await f(); } catch (e) { avviso(String(e instanceof Error ? e.message : e), 6000); }
      await p.disegna(); if (p.ora().occupato || !p.viva()) return;
      const a = CodaQuiz.inOrdine((await CodaQuiz.lista(p.account)).filter(p.daFare))[0]; if (a) void p.esegui(a);
    }
    /** Di nuovo in coda. Con una risposta ancora in volo continua quella: una seconda chiamata rifarebbe le stesse domande. */
    async function rimetti(id: string, ora = Date.now()): Promise<void> {
      const l = (await CodaQuiz.lista(p.account)).find(x => x.id === id), male = (l?.revisioni || []).some(CodaQuiz.bocciata); if (!l || l.stato === 'in_esecuzione') return;
      if (CodaQuiz.inVolo.has(id)) await CodaQuiz.rimetti({ ...l, stato: 'in_esecuzione', fermato: undefined, prioritaIl: l.fermato ? l.prioritaIl : ora });
      else if (male && (l.stato === 'completato' || /da rigenerare$/.test(l.ultimoErrore || ''))) await CodaQuiz.rigeneraCoda(p.account, id, ora);
      else if (l.stato !== 'completato') await CodaQuiz.riprendi(p.account, id, ora);
      else await CodaQuiz.rimetti({ ...l, stato: 'in_coda', prioritaIl: ora, giroDa: (l.checkpoint || []).length, autoGiri: 0, ultimoErrore: null, prossimoTentativoIl: null });
    }
    /** Chi non è entrato in coda (il libro non arrivava): solo chi manca, anche mentre gli altri vanno avanti. Toccato due volte vale una. */
    async function crea1(G = p.giornate, riapri = true): Promise<void> {
      if (p.ora().creando) return; p.riparti(); await p.creaLavori(G, riapri); if (p.ora().fermata) await p.ferma();   // «Ferma tutto» toccato mentre si leggeva il libro
    }
    async function togli(r: RigaCoda): Promise<void> {
      const id = r.chiave.slice(r.piano.length + 1), g = p.giornate.find(x => x.p.id === r.piano), prima = (await CodaQuiz.lista(p.account)).find(l => l.id === r.lavoro), era = !!g?.ids.delete(id); tolti.add(r.chiave); p.ricorda();
      if (prima && /^in_/.test(prima.stato)) await CodaQuizQualita.innestaUnita(await CodaQuiz.annulla(p.account, prima.id));
      avviso('«' + r.titolo + '» tolto dalla coda. ' + restano(r.pronte), 10000, undefined, [{ testo: 'Annulla', fn: () => void gesto(async () => { tolti.delete(r.chiave); if (era) g!.ids.add(id); p.ricorda(); if (prima) await CodaQuiz.rimetti(prima); }) }]);
    }
    async function metti(piani: { pianoId: string; unita: string[] }[], carte: boolean, quanto: number): Promise<void> {
      const G: GruppoCoda[] = []; let n = 0; p.carte(carte);
      for (const y of piani) {
        const x = p.pianiAI().find(z => z.id === y.pianoId); if (!x) continue;
        const g = { ...p.gruppo(x, y.unita), quanto }, m = p.giornate.find(z => z.p.id === x.id); G.push(g); n += y.unita.length;
        if (m) m.quanto = quanto; else p.giornate.push(g); for (const u of y.unita) { m?.ids.add(u); tolti.delete(chiave(x.id, u)); }
      }
      p.ricorda(); avviso(plurale(n, 'argomento aggiunto', 'argomenti aggiunti') + ' in fondo alla coda'); await crea1(G, false);
      for (const g of G) if (g.errore) Object.assign(p.giornate.find(x => x.p.id === g.p.id)!, { errore: g.errore, scarico: g.scarico });
    }
    const v = crea({
      prima: r => void gesto(() => CodaQuiz.riprendi(p.account, r.lavoro!)), pausa: r => void gesto(() => CodaQuiz.pausa(p.account, r.lavoro!)),
      riprendi: r => void gesto(async () => { p.riparti(); await (r.lavoro ? rimetti(r.lavoro) : crea1()); }), togli: r => void gesto(() => togli(r)), libro: () => void gesto(() => crea1()),
      ferma: () => void p.ferma(), torna: p.chiudi,
      riparti: () => void gesto(async () => { p.riparti(); const ora = Date.now(), L = (await CodaQuiz.lista(p.account)).filter(l => p.daFare(l) && l.stato === 'in_pausa'), F = L.filter(CodaQuiz.fermato); for (const l of F.length ? F : L.filter(x => !x.ultimoErrore)) await rimetti(l.id, ora); }),
      aggiungi: () => void caricaChunk('giornata.js', () => typeof PreparaGiornata !== 'undefined').then(() => PreparaGiornata.apri(p.pianiAI().map(x => x.id), undefined, {
        inCoda: async () => { await p.disegna(); return new Set(ultimi.righe.filter(r => !via(r)).map(r => r.chiave)); }, metti: (x, carte, quanto) => void gesto(() => metti(x, carte, quanto)) })).catch((e: Error) => avviso(e.message)) });
    if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno('codaquiz'), true), 1500);   // il menu di ogni riga non si vede: lo dice il tutorial
    return { el: v.el, mostra };
  }
  return { crea, restano, dati, chiave, aggancia };
})();
