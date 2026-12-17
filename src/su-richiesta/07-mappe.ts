// Mappe concettuali, blocco 1 (14/12/2026): modello ed editor. Scheda docs/scouting/2026-12-14-mappe-concettuali.md, decisioni in docs/DECISIONI.md.
// La mappa la costruisce lo studente (costruire g = 0,72 contro studiarla g = 0,43, Schroeder et al. 2018 [A]): rettangoli da sinistra a destra
// uniti da linee curve, rami che si aprono e chiudono, «+» sul rettangolo scelto, tenuto premuto = lungo(), zoom a due dita, annulla.
// Record 'mappa' sincronizzato come gli altri. Il campo `p` (pagina) e `fonte` servono ai blocchi 3-4 (punti di partenza, revisione).
// Movimento: solo transform e opacity (il ramo nuovo nasce dal padre, «rimetti in vista» scorre in 280 ms); niente con «movimento ridotto».
// Blocco 2 (14/12): miniatura nella lista Appunti, mappa incorporata in un appunto con [[🗺 titolo]] (in Lettura), «Sposta» (si richiude
// nella radice, vibra, si trascina; il testo intorno fa posto all'altezza della mappa aperta), «Riporta in un appunto» (ramo → elenco con rientri).
// Test: test/mappe_editor.py (modello con mutazioni, editor a 360 px), test/mappe_appunti.py (lista, Lettura, Sposta, Riporta).
interface NodoMappa { id: string; t: string; padre: string | null; /** frase di collegamento col padre (Novak) */ rel?: string; p?: number; chiuso?: 1; /** intervento 7: «c:concetto» o «v:voce dell'indice», per i colori e per aggiungere i concetti nuovi */ con?: string }
interface LegameMappa { da: string; a: string; t?: string }
interface MappaRec extends Rec { type: 'mappa'; titolo: string; nodi: NodoMappa[]; legami: LegameMappa[]; fonte?: { libro: string; capitolo?: string; /** intervento 7: nata dai concetti dei quiz */ concetti?: 1; /** nata dai titoli dell'indice (blocco 3): «Mappa del libro» riapre questa */ indice?: 1 }; creato?: string; /** blocco 4: l'ultima revisione della mascotte (voto, note da accettare o scartare) */ revisione?: RevisioneMappa }
interface PosMappa { x: number; y: number; w: number; h: number }

/** Il modello, puro: nessun DOM, provato in test/mappe_editor.py. */
const MappaModello = (() => {
  const GX = 56, GY = 16;   // spazio fra le colonne (ci passano le curve) e fra i fratelli
  /** Una frase di collegamento sta sulla curva: la colonna dopo si allarga quanto serve (stima per testo a 13 px, senza misurare il DOM). */
  const largRel = (t?: string) => t ? t.length * 7 + 32 : 0;
  const nuova = (titolo = ''): MappaRec => ({ id: 'mp-' + uid(), type: 'mappa', updatedAt: 0, titolo, nodi: [{ id: 'n1', t: titolo, padre: null }], legami: [], creato: ymd(new Date()) });
  const radice = (m: MappaRec): NodoMappa => m.nodi.find(n => n.padre === null) || m.nodi[0];
  const nodo = (m: MappaRec, id: string): NodoMappa | undefined => m.nodi.find(n => n.id === id);
  const figli = (m: MappaRec, id: string): NodoMappa[] => m.nodi.filter(n => n.padre === id);
  /** Tutti i nodi sotto `id` (lui escluso). */
  function sotto(m: MappaRec, id: string): Set<string> {
    const s = new Set<string>(), giro = (x: string) => figli(m, x).forEach(f => { s.add(f.id); giro(f.id); }); giro(id); return s;
  }
  const nuovoId = (m: MappaRec): string => { let k = m.nodi.length + 1; while (nodo(m, 'n' + k)) k++; return 'n' + k; };
  /** Un ramo nuovo sotto `padre`, dopo il fratello `dopo` (o in fondo). Il padre chiuso si riapre: il ramo nuovo si vede. */
  function aggiungi(m: MappaRec, padre: string, dopo?: string): NodoMappa {
    const n: NodoMappa = { id: nuovoId(m), t: '', padre }, p = nodo(m, padre);
    if (p) delete p.chiuso;
    const fr = figli(m, padre), k = dopo ? fr.findIndex(f => f.id === dopo) : -1;
    if (k >= 0 && k < fr.length - 1) m.nodi.splice(m.nodi.indexOf(fr[k + 1]), 0, n); else m.nodi.push(n);
    return n;
  }
  /** «Aggiungi accanto»: fratello subito dopo; per la radice, che non ha fratelli, un ramo. */
  function accanto(m: MappaRec, id: string): NodoMappa {
    const n = nodo(m, id); return !n || n.padre === null ? aggiungi(m, radice(m).id) : aggiungi(m, n.padre, id);
  }
  /** Toglie il nodo, i suoi rami e i collegamenti che li toccano. La radice resta. */
  function elimina(m: MappaRec, id: string): number {
    const n = nodo(m, id); if (!n || n.padre === null) return 0;
    const via = sotto(m, id); via.add(id);
    m.nodi = m.nodi.filter(x => !via.has(x.id)); m.legami = m.legami.filter(l => !via.has(l.da) && !via.has(l.a));
    return via.size;
  }
  /** Collegamento trasversale: lo crea, o lo toglie se c'è già (in un verso o nell'altro). Fra padre e figlio non serve: c'è già la linea. */
  function collega(m: MappaRec, a: string, b: string): boolean | null {
    const x = nodo(m, a), y = nodo(m, b); if (!x || !y || a === b || x.padre === b || y.padre === a) return null;
    const k = m.legami.findIndex(l => l.da === a && l.a === b || l.da === b && l.a === a);
    if (k >= 0) { m.legami.splice(k, 1); return false; }
    m.legami.push({ da: a, a: b }); return true;
  }
  /** Nodi visibili: un ramo chiuso nasconde tutto quello che ha sotto. */
  function visibili(m: MappaRec): NodoMappa[] {
    const out: NodoMappa[] = [], giro = (n: NodoMappa) => { out.push(n); if (!n.chiuso) figli(m, n.id).forEach(giro); }; giro(radice(m)); return out;
  }
  /** Albero ordinato da sinistra a destra (Reingold e Tilford semplificato): una colonna per livello, larga quanto il rettangolo più largo;
   *  ogni ramo occupa l'altezza dei suoi figli e il padre sta al centro, così i rami non si sovrappongono mai. */
  function disponi(m: MappaRec, dim: (id: string) => { w: number; h: number }): Map<string, PosMappa> {
    const vis = visibili(m), d = new Map(vis.map(n => [n.id, dim(n.id)])), liv = new Map<string, number>(), larg: number[] = [], alt = new Map<string, number>();
    const fv = (n: NodoMappa) => n.chiuso ? [] : figli(m, n.id);
    const profondo = (n: NodoMappa, l: number) => { liv.set(n.id, l); larg[l] = Math.max(larg[l] || 0, d.get(n.id)!.w); fv(n).forEach(f => profondo(f, l + 1)); };
    const misura = (n: NodoMappa): number => {
      const f = fv(n), s = f.reduce((a, x) => a + misura(x), 0) + GY * Math.max(0, f.length - 1), v = Math.max(d.get(n.id)!.h, s); alt.set(n.id, v); return v;
    };
    const r = radice(m); profondo(r, 0); misura(r);
    const gap = larg.map((_, i) => Math.max(GX, ...vis.filter(n => liv.get(n.id) === i + 1).map(n => largRel(n.rel))));
    const xs = larg.map((_, i) => larg.slice(0, i).reduce((a, w, j) => a + w + gap[j], 0)), out = new Map<string, PosMappa>();
    const metti = (n: NodoMappa, cima: number) => {
      const q = d.get(n.id)!, c = cima + alt.get(n.id)! / 2, f = fv(n);
      out.set(n.id, { x: xs[liv.get(n.id)!], y: c - q.h / 2, w: q.w, h: q.h });
      let y = c - (f.reduce((a, x) => a + alt.get(x.id)!, 0) + GY * Math.max(0, f.length - 1)) / 2;
      for (const x of f) { metti(x, y); y += alt.get(x.id)! + GY; }
    };
    metti(r, 0);
    return out;
  }
  /** Curva da destra del padre a sinistra del figlio (orizzontale ai due capi, come NotebookLM). */
  function curva(a: PosMappa, b: PosMappa, scarto = 0): string {
    const x1 = a.x + a.w + scarto, y1 = a.y + a.h / 2, x2 = b.x, y2 = b.y + b.h / 2, dx = (x2 - x1) / 2;
    return 'M' + x1 + ' ' + y1 + 'C' + (x1 + dx) + ' ' + y1 + ' ' + (x2 - dx) + ' ' + y2 + ' ' + x2 + ' ' + y2;
  }
  /** Copia senza i campi di servizio, per l'annulla. */
  const foto = (m: MappaRec): string => JSON.stringify({ nodi: m.nodi, legami: m.legami });
  const vuota = (m: MappaRec): boolean => m.nodi.length === 1 && !radice(m).t.trim();
  /** «Riporta in un appunto» e fonte di Crea quiz (blocco 3): il ramo `da` (o tutta la mappa) come elenco con rientri; la frase del legame davanti al figlio,
   *  i collegamenti trasversali interni al ramo in fondo. I rettangoli vuoti non si riportano (i loro rami sì, un livello più su). */
  function testo(m: MappaRec, da = radice(m).id): string {
    const r: string[] = [], dentro = sotto(m, da); dentro.add(da);
    const giro = (n: NodoMappa, l: number) => {
      const t = n.t.trim();
      if (t) r.push('  '.repeat(l) + '- ' + (n.rel && n.id !== da ? n.rel + ' → ' : '') + t + (n.p ? ' (p. ' + n.p + ')' : ''));   // blocco 3: la pagina del libro resta
      figli(m, n.id).forEach(f => giro(f, t ? l + 1 : l));
    };
    const n0 = nodo(m, da); if (n0) giro(n0, 0);
    const tr = m.legami.filter(l => dentro.has(l.da) && dentro.has(l.a));
    if (tr.length) r.push('', 'Collegamenti:', ...tr.map(l => '- ' + (nodo(m, l.da)?.t || '') + ' → ' + (l.t ? l.t + ' → ' : '') + (nodo(m, l.a)?.t || '')));
    return r.join('\n');
  }
  /** Misura stimata di un rettangolo (per la miniatura, senza DOM): una riga ogni ~22 caratteri, come .mp-nodo largo al massimo 200 px. */
  const stima = (n: NodoMappa) => { const c = Math.max(1, n.t.length), w = Math.min(200, Math.max(72, c * 7 + 32)); return { w, h: 44 + 20 * (Math.ceil(c * 7 / 168) - 1) }; };
  return { nuova, radice, nodo, figli, sotto, aggiungi, accanto, elimina, collega, visibili, disponi, curva, foto, vuota, testo, stima };
})();

/** Da dove si apre una mappa: `da` = appunto di partenza (primo nella scelta di «Riporta»), `inserisci` = l'editor di quell'appunto è aperto
 *  e il testo va nel suo campo (salvarlo a parte lo farebbe sovrascrivere), `fine` = alla chiusura, con la mappa salvata o null. */
interface OpzMappa { titolo?: string; da?: string; inserisci?: (t: string) => void; fine?: (m: MappaRec | null) => void; /** blocco 3: mappa nuova legata a un libro; apri in «Ricostruisci» */ libro?: string; ricostruisci?: boolean; /** 17/12: l'unità del piano AI ('u:' + uid), in fonte.capitolo */ capitolo?: string }

/** Disegno condiviso (editor, miniatura, mappa dentro un appunto), «Riporta», «Sposta». L'editor è nel chunk mappe-editor.js (MappeEditor). */
const Mappe = (() => {
  const LEGGIBILE = .75;   // sotto il 75% il testo dei rettangoli (16 px) scende sotto i 12 px
  const svgN = (tag: string, a: Record<string, string>) => { const e = document.createElementNS('http://www.w3.org/2000/svg', tag); for (const k in a) e.setAttribute(k, a[k]); return e; };
  /** Curve dei rami, frasi dei legami e collegamenti trasversali: gli stessi nell'editor e nella mappa dentro un appunto. */
  function traccia(svg: SVGSVGElement, m: MappaRec, vis: NodoMappa[], pos: Map<string, PosMappa>): void {
    svg.replaceChildren();
    const et = (t: string, x: number, y: number) => { const e = svgN('text', { x: String(x), y: String(y), class: 'mp-rel', 'text-anchor': 'middle' }); e.textContent = t; svg.append(e); };
    for (const n of vis) {
      if (n.padre === null) continue;
      const a = pos.get(n.padre)!, c = pos.get(n.id)!;
      svg.append(svgN('path', { d: MappaModello.curva(a, c, 12), class: 'mp-linea' }));
      if (n.rel) et(n.rel, (a.x + a.w + 12 + c.x) / 2, (a.y + a.h / 2 + c.y + c.h / 2) / 2 - 6);
    }
    for (const l of m.legami) {
      const a = pos.get(l.da), c = pos.get(l.a); if (!a || !c) continue;
      const [p, q] = a.x <= c.x ? [a, c] : [c, a];
      svg.append(svgN('path', { d: MappaModello.curva(p, q), class: 'mp-trasv' }));
      if (l.t) et(l.t, (p.x + p.w + q.x) / 2, (p.y + p.h / 2 + q.y + q.h / 2) / 2 - 6);
    }
  }
  const bordi = (pos: Map<string, PosMappa>) => {
    let x1 = 1e9, y1 = 1e9, x2 = -1e9, y2 = -1e9;
    pos.forEach(p => { x1 = Math.min(x1, p.x); y1 = Math.min(y1, p.y); x2 = Math.max(x2, p.x + p.w); y2 = Math.max(y2, p.y + p.h); });
    return { x1, y1, x2, y2 };
  };
  /** La mappa col titolo `t` (la più recente, se ce n'è più d'una con lo stesso titolo). */
  const trova = (t: string) => Stato.tutti<MappaRec>('mappa').filter(x => norm(x.titolo) === norm(t)).sort((a, b) => b.updatedAt - a.updatedAt)[0];

  /** «Riporta in un appunto»: si sceglie fra l'appunto di partenza, i più recenti e uno nuovo. */
  async function riporta(m: MappaRec, da?: string, opz: OpzMappa = {}): Promise<void> {
    const t = MappaModello.testo(m, da); if (!t) { avviso('Il ramo è vuoto: scrivi prima nei rettangoli.'); return; }
    const primo = opz.da ? Stato.prendi<Appunto>(opz.da) : undefined;
    const scelte = [primo, ...Appunti.tutti().filter(a => a.id !== opz.da)].filter(Boolean).slice(0, 5).map(a => ({ testo: a!.titolo || 'Appunto senza titolo', valore: a!.id }));
    const v = await chiedi('Riporta in un appunto', [...scelte, { testo: 'Nuovo appunto', valore: 'nuovo' }], 'Il ramo diventa un elenco con i rientri, in fondo all’appunto.');
    if (!v) return;
    const tit = (da && MappaModello.nodo(m, da)?.t) || m.titolo;
    if (v === 'nuovo') { apriAppunto(undefined, { titolo: tit, testo: t + '\n' }); return; }
    if (v === opz.da && opz.inserisci) { opz.inserisci(t); avviso('Riportato nell’appunto aperto.'); return; }
    const a = Stato.prendi<Appunto>(v); if (!a) return;
    a.testo = a.testo.replace(/\s*$/, '') + (a.testo.trim() ? '\n\n' : '') + t + '\n'; Appunti.salva(a);
    const vedi = () => apriAppunto(Stato.prendi<Appunto>(a.id) || a);
    avviso('Riportato in «' + (a.titolo || 'Appunto') + '».', 5000, vedi, [{ testo: 'Apri', fn: vedi }]);
  }

  /** Miniatura per la tessera della lista: solo forme (rettangoli e curve), misure stimate, nessun testo da leggere. */
  function miniatura(m: MappaRec): SVGSVGElement {
    const pos = MappaModello.disponi(m, k => MappaModello.stima(MappaModello.nodo(m, k)!)), b = bordi(pos), pad = 12;
    const svg = svgN('svg', { viewBox: (b.x1 - pad) + ' ' + (b.y1 - pad) + ' ' + (b.x2 - b.x1 + 2 * pad) + ' ' + (b.y2 - b.y1 + 2 * pad), class: 'mp-mini-svg', 'aria-hidden': 'true', preserveAspectRatio: 'xMidYMid meet' }) as SVGSVGElement;
    const r = MappaModello.radice(m);
    for (const n of MappaModello.visibili(m)) {
      const p = pos.get(n.id)!;
      if (n.padre !== null) svg.append(svgN('path', { d: MappaModello.curva(pos.get(n.padre)!, p, 0), class: 'mp-mini-l' }));
      svg.append(svgN('rect', { x: String(p.x), y: String(p.y), width: String(p.w), height: String(p.h), rx: '10', class: n.id === r.id ? 'mp-mini-r mp-mini-radice' : 'mp-mini-r' }));
    }
    return svg;
  }

  /** Disegno fermo dentro `cont` (stessi rettangoli e curve dell'editor, senza pulsanti); `chiusa` = solo la radice. Rende le misure. */
  function statico(cont: HTMLElement, m: MappaRec, chiusa = false): { w: number; h: number; piano: HTMLElement } {
    const v: MappaRec = chiusa ? { ...m, nodi: m.nodi.map(n => n.padre === null ? { ...n, chiuso: 1 as const } : n) } : m;
    const linee = svgN('svg', { class: 'mp-linee', 'aria-hidden': 'true' }) as SVGSVGElement, piano = h('div.mp-piano', null, linee), els = new Map<string, HTMLElement>();
    const vis = MappaModello.visibili(v);
    for (const n of vis) { const el = h('div.mp-nodo' + (n.padre === null ? '.mp-radice' : ''), null, h('span.mp-t', null, n.t)); els.set(n.id, el); piano.append(el); }
    cont.replaceChildren(piano);
    const pos = MappaModello.disponi(v, k => ({ w: els.get(k)!.offsetWidth, h: els.get(k)!.offsetHeight }));
    pos.forEach((p, k) => { const st = els.get(k)!.style; st.left = p.x + 'px'; st.top = p.y + 'px'; });
    const b = bordi(pos);
    linee.setAttribute('width', String(b.x2 + 24)); linee.setAttribute('height', String(b.y2 + 24));
    traccia(linee, v, vis, pos);
    return { w: b.x2, h: b.y2, piano };
  }

  /** Opzioni della mappa dentro un appunto (Lettura): `sposta(da, prima)` porta la riga `da` della mappa prima della riga `prima` (null = la toglie). */
  interface OpzBlocco extends OpzMappa { sposta?: (da: number, prima: number | null) => void }
  /** [[🗺 titolo]] da solo su una riga, in Lettura: la mappa vera, larga quanto il foglio (mai sotto il 75%: oltre, scorre di lato). */
  function incorpora(fig: HTMLElement, opz: OpzBlocco = {}): void {
    const t = fig.dataset.mappa || '', m = trova(t);
    if (!m) {
      fig.replaceChildren(h('button.btn-testo', { type: 'button', onclick: () => apriMappa(undefined, { ...opz, titolo: t }) }, icona('mappa', 18), 'La mappa «' + t + '» non c’è: creala'));
      return;
    }
    const tela = h('div.mp-statico'); fig.replaceChildren(tela);
    const d = statico(tela, m), cw = fig.clientWidth || 320, sc = Math.max(LEGGIBILE, Math.min(1, (cw - 16) / Math.max(1, d.w)));
    d.piano.style.transform = 'scale(' + sc + ')'; d.piano.style.width = d.w + 'px';
    tela.style.height = Math.ceil(d.h * sc + 16) + 'px'; tela.classList.toggle('largo', d.w * sc > cw - 16);
    fig.tabIndex = 0; fig.setAttribute('role', 'button');
    fig.setAttribute('aria-label', 'Mappa «' + m.titolo + '», ' + plurale(m.nodi.length, 'concetto', 'concetti') + '. Tocca per aprirla, tieni premuto per spostarla.');
    const aprila = () => apriMappa(m.id, opz), qui = Number(fig.dataset.riga);
    fig.onclick = () => { if (!fig.classList.contains('mp-sposta')) aprila(); };
    fig.onkeydown = (e: KeyboardEvent) => { if (e.key === 'Enter' && e.target === fig && !fig.classList.contains('mp-sposta')) { e.preventDefault(); aprila(); } };
    const passo = (d: number) => { const k = posti(fig), i = k.findIndex(x => x.el === fig); const j = Math.max(0, Math.min(k.length, i + (d > 0 ? 2 : -1))); if (j !== i && j !== i + 1) opz.sposta!(qui, riga(fig.parentElement!, k, j)); };
    if (opz.sposta && (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto)) setTimeout(() => conAiuti(() => Aiuti.uno('mappasposta'), true), 800);
    lungo(fig, () => fig.classList.contains('mp-sposta') ? [] : [{ t: 'Apri la mappa', ic: 'mappa', f: aprila },
      opz.sposta ? { t: 'Sposta', sotto: 'Trascinala su o giù nell’appunto', ic: 'cursori', f: () => sposta(fig, m, opz) } : null,
      opz.sposta && fig.previousElementSibling ? { t: 'Sposta su', ic: 'su', f: () => passo(-1) } : null,
      opz.sposta && fig.nextElementSibling ? { t: 'Sposta giù', ic: 'giu', f: () => passo(1) } : null,
      { t: 'Riporta in un appunto', sotto: 'La mappa come elenco', ic: 'appunti', f: () => void riporta(m, undefined, opz) },
      opz.sposta ? { t: 'Togli dall’appunto', sotto: 'La mappa resta negli Appunti', ic: 'x', f: () => opz.sposta!(qui, null) } : null], 'Mappa');
  }
  /** I pezzi della Lettura che possono stare prima o dopo una mappa (ognuno sa da che riga del testo parte). */
  const posti = (fig: HTMLElement) => [...fig.parentElement!.children].filter(x => (x as HTMLElement).dataset.riga != null && !x.classList.contains('mp-posto')).map(el => ({ el: el as HTMLElement }));
  /** Riga del testo davanti a cui va la mappa se finisce nel posto `j` (fra i pezzi `k`; in fondo = numero di righe). */
  const riga = (cont: HTMLElement, k: { el: HTMLElement }[], j: number) => j < k.length ? Number(k[j].el.dataset.riga) : Number(cont.dataset.righe || 0);

  /** «Sposta» (decisione dell'utente 14/12): la mappa si richiude nel primo rettangolo e vibra; si trascina col dito (o frecce e Invio);
   *  fra i pezzi di testo si apre un posto alto quanto la mappa aperta, così il testo si scosta prima di lasciarla. Esc o un tocco fuori: annulla. */
  function sposta(fig: HTMLElement, m: MappaRec, opz: OpzBlocco): void {
    const cont = fig.parentElement!, alto = fig.offsetHeight, k0 = posti(fig), da = k0.findIndex(x => x.el === fig);
    const posto = h('div.mp-posto', { 'aria-hidden': 'true' }); posto.style.height = alto + 'px';
    fig.before(posto); fig.classList.add('mp-sposta');
    const tela = fig.querySelector<HTMLElement>('.mp-statico')!; tela.style.height = ''; tela.classList.remove('largo'); statico(tela, m, true);
    fig.append(h('div.mp-trascina.tenue.piccolo', null, 'Trascina su o giù, poi lascia'));
    // stesso bordo sinistro e stessa larghezza del posto tratteggiato (il contenitore ha il suo margine interno)
    fig.style.top = posto.offsetTop + 'px'; fig.style.left = posto.offsetLeft + 'px'; fig.style.width = posto.offsetWidth + 'px'; fig.focus({ preventScroll: true });
    const calmo = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let j = da, y0 = 0, top0 = posto.offsetTop, dito: number | null = null;
    const altri = () => k0.filter(x => x.el !== fig);
    /** Il posto va fra i pezzi: chi si sposta scorre fino al suo nuovo posto (FLIP, solo transform, 180 ms). */
    const metti = (nj: number) => {
      nj = Math.max(0, Math.min(altri().length, nj)); if (nj === j) return;
      const a = altri(), prima = a.map(x => x.el.getBoundingClientRect().top);
      cont.insertBefore(posto, a[nj] ? a[nj].el : null); j = nj;
      if (!calmo) a.forEach((x, i) => { const d = prima[i] - x.el.getBoundingClientRect().top; if (d) x.el.animate([{ transform: 'translateY(' + d + 'px)' }, { transform: 'none' }], { duration: 180, easing: 'ease-out' }); });
    };
    const scorre = (() => { let e: HTMLElement | null = cont; while (e && !(e.scrollHeight > e.clientHeight && /auto|scroll/.test(getComputedStyle(e).overflowY))) e = e.parentElement; return e || document.scrollingElement as HTMLElement; })();
    const fine = (ok: boolean) => {
      document.removeEventListener('pointerdown', fuori, true);
      const qui = Number(fig.dataset.riga);
      opz.sposta!(qui, ok ? riga(cont, altri(), j) : qui);
    };
    const fuori = (e: Event) => { if (!fig.contains(e.target as Node)) fine(false); };
    setTimeout(() => document.addEventListener('pointerdown', fuori, true), 0);
    fig.onkeydown = (e: KeyboardEvent) => {
      if (e.key === 'ArrowUp' || e.key === 'ArrowDown') { e.preventDefault(); metti(j + (e.key === 'ArrowUp' ? -1 : 1)); fig.style.top = posto.offsetTop + 'px'; }
      else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fine(true); }
      else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); fine(false); }
    };
    fig.onpointerdown = (e: PointerEvent) => { dito = e.pointerId; y0 = e.clientY; top0 = fig.offsetTop; try { fig.setPointerCapture(e.pointerId); } catch (er) { console.warn('mappa: cattura del dito', er); } };
    fig.onpointermove = (e: PointerEvent) => {
      if (e.pointerId !== dito) return;
      fig.style.top = (top0 + e.clientY - y0) + 'px';
      const a = altri(); metti(a.filter(x => { const r = x.el.getBoundingClientRect(); return r.top + r.height / 2 < e.clientY; }).length);
      if (e.clientY < 80) scorre.scrollTop -= 12; else if (e.clientY > innerHeight - 80) scorre.scrollTop += 12;
    };
    fig.onpointerup = (e: PointerEvent) => { if (e.pointerId === dito) { dito = null; fine(true); } };
  }

  /** «Collega una mappa» dall'editor di un appunto: rende il titolo scelto (o quello della mappa nuova, alla chiusura). */
  function scegli(sotto = 'Nell’appunto la vedi in Lettura; tienila premuta per spostarla.'): Promise<string | null> {
    const l = Stato.tutti<MappaRec>('mappa').sort((a, b) => b.updatedAt - a.updatedAt).slice(0, 6);
    return chiedi('Collega una mappa', [...l.map(x => ({ testo: x.titolo, valore: x.id })), { testo: 'Nuova mappa', valore: 'nuova' }], sotto).then(v =>
      v === 'nuova' ? new Promise<string | null>(ok => apriMappa(undefined, { fine: x => ok(x ? x.titolo : null) })) : v ? Stato.prendi<MappaRec>(v)?.titolo || null : null);
  }

  return { svgN, traccia, bordi, LEGGIBILE, riporta, miniatura, incorpora, scegli, statico, trova };
})();
