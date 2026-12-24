// =====================================================================
// 07-figurelibro.ts — chunk figure-libro.js (153, 17/12/2026; decisioni D1–D3 dell'utente nella voce 153 dell'handoff).
// Le figure di una pagina del libro, ritagliate una per una: dove sono (operator list di pdf.js), con la loro didascalia e il loro
// numero; il ritaglio nitido; dove vanno nella lezione (la citata dopo il suo paragrafo, le altre in fondo); il visore sopra la
// lezione (zoom con due dita e +/−, «Chiudi» torna allo stesso punto); le figure da mandare a Claude.
// Regola universale: solo struttura della pagina (disegni, testo corto vicino, didascalia per riga), nessuna parola di un libro.
// =====================================================================
const FigureLibro = (() => {
  type Box = [number, number, number, number];   // sinistra, alto, destra, basso (unità della pagina, dall'alto)
  type Vp = { width: number; height: number; convertToViewportPoint(x: number, y: number): number[] };
  type Pg = { getViewport(o: { scale: number; offsetX?: number; offsetY?: number }): Vp;
    getOperatorList(): Promise<{ fnArray: number[]; argsArray: unknown[][] }>;
    render(o: { canvasContext: CanvasRenderingContext2D; viewport: Vp }): { promise: Promise<void> } };
  type Riga = { y: number; s: string; a: number; z: number; h: number };
  /** Una figura trovata: numero, didascalia intera e riquadro in frazioni della pagina. */
  type Fig = { num: string; dida: string; box: Box };
  /** Una figura della lezione (il numero sta nella didascalia, lo legge `nominate`): pagina del libro, e il ritaglio se il PDF c'è (`img` null = solo la didascalia). */
  type FigLz = { dida: string; n: number; s: string; img: Promise<string | null> | null };
  type PagLz = { n: number; s: string; testo: string };
  const dist = (a: Box, b: Box) => Math.max(0, a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3]);
  const unisci = (a: Box, b: Box): Box => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])];
  const mul = (m: number[], n: number[]) => [m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1], m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3], m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5]];
  const memo = new Map<string, Promise<unknown>>();
  /** Cache piccola: al più 24 voci (ritagli in JPEG), la più vecchia esce; «PDF assente» non si ricorda. */
  function una<T>(k: string, lib: LibroRec, n: number, f: () => Promise<T>): Promise<T> {
    if (typeof PaginaLibro != 'undefined') k += PaginaLibro.chiave(lib, n);
    let p = memo.get(k) as Promise<T> | undefined;
    if (!p) { memo.set(k, p = f()); const via = () => memo.delete(k); p.then(x => x ?? via(), via); if (memo.size > 24) memo.delete(memo.keys().next().value!); }
    return p;
  }

  /** Scatole dei disegni (tracciati dipinti e immagini) sotto la matrice corrente, nello spazio della pagina dall'alto. */
  async function scatole(pg: Pg, v: Vp): Promise<{ b: Box; img: boolean }[]> {
    const O = (await caricaPdfJs()).OPS as Record<string, number>, { fnArray: fn, argsArray: ar } = await pg.getOperatorList();
    const IMG = new Set(Object.keys(O).filter(k => /^paint(Inline)?Image/.test(k)).map(k => O[k]));   // le 7 operazioni che dipingono un'immagine (non la maschera di un colore pieno)
    const out: { b: Box; img: boolean }[] = [], pila: number[][] = []; let m = [1, 0, 0, 1, 0, 0];
    const metti = (xs: number[], ys: number[], img: boolean) => {
      out.push({ b: xs.map((x, i): Box => { const [a, b] = v.convertToViewportPoint(m[0] * x + m[2] * ys[i] + m[4], m[1] * x + m[3] * ys[i] + m[5]); return [a, b, a, b]; }).reduce(unisci), img });
    };
    for (let i = 0; i < fn.length; i++) {
      const f = fn[i], a = ar[i];
      if (f === O.save) pila.push(m);
      else if (f === O.restore) m = pila.pop() || m;
      else if (f === O.transform) m = mul(m, a as number[]);
      else if (f === O.paintFormXObjectBegin) { pila.push(m); if (Array.isArray(a[0]) && a[0].length === 6) m = mul(m, a[0] as number[]); }
      else if (f === O.paintFormXObjectEnd) m = pila.pop() || m;
      else if (IMG.has(f)) metti([0, 1, 0, 1], [0, 0, 1, 1], true);
      else if (f === O.constructPath && ![O.clip, O.eoClip, O.endPath].includes(fn[i + 1])) {   // un tracciato di ritaglio (W n) non si vede
        // i punti del tracciato, anche quelli di controllo delle curve (pdf.js non mette le curve nel suo minMax)
        const ops = a[0] as number[], c = a[1] as number[], xs: number[] = [], ys: number[] = []; let k = 0;
        for (const o of ops) {
          const n = o === O.rectangle ? 4 : o === O.curveTo ? 6 : o === O.curveTo2 || o === O.curveTo3 ? 4 : o === O.moveTo || o === O.lineTo ? 2 : 0;
          if (o === O.rectangle) for (const j of [0, 1, 2, 3]) xs.push(c[k] + (j & 1) * c[k + 2]), ys.push(c[k + 1] + (j >> 1) * c[k + 3]);
          else for (let j = 0; j < n; j += 2) xs.push(c[k + j]), ys.push(c[k + j + 1]);
          k += n;
        }
        if (xs[0] != null) metti(xs, ys, false);
      }
    }
    return out;
  }

  /** Le figure della pagina, dall'alto. Disegni vicini (≤ 18 pt, anche attraverso un'etichetta corta) fanno un gruppo; un gruppo è una
   *  figura se ha un'immagine o almeno 6 tracciati e non è minuscolo; ogni riga che comincia con una didascalia (`dida`, per riga) va al
   *  gruppo più vicino (sopra, sotto o a lato), con le righe che la continuano. Pagina tutta immagine (scansione): nessuna. */
  async function trova(pg: Pg, dida: (s: string) => string | undefined): Promise<Fig[]> {
    const v = pg.getViewport({ scale: 1 }), W = v.width, H = v.height, area = (b: Box) => (b[2] - b[0]) * (b[3] - b[1]);
    const tutte = await scatole(pg, v);
    if (tutte.some(x => x.img && area(x.b) >= .8 * W * H)) return [];
    const sc = tutte.filter(x => area(x.b) < .5 * W * H);
    const { ls } = await PaginaLibro.righe(pg as unknown as Parameters<typeof PaginaLibro.righe>[0], true) as { ls: Riga[] };
    const bx = (r: Riga): Box => [r.a, r.y - r.h, r.z, r.y + .25 * r.h], hs = ls.map(r => r.h).sort((a, b) => a - b), hm = hs[hs.length >> 1] || 10;
    // didascalie, ciascuna con le righe sotto che la continuano (stesso margine sinistro, interlinea normale, corpo non più grande)
    const usate = new Set<Riga>(), dd = ls.filter(r => dida(r.s)).map(r => {
      const rr = [r]; usate.add(r);
      for (let u = r, k = 0; k < 5; k++) {
        const x = ls.find(q => !usate.has(q) && q.y > u.y && q.y - u.y <= 2 * u.h && Math.abs(q.a - r.a) < 8 && q.h <= r.h + 1 && !dida(q.s));
        if (!x) break; rr.push(u = x); usate.add(x);
      }
      return { rr, b: rr.map(bx).reduce(unisci) };
    });
    // etichette: testo corto e non più grande del corpo, che non è didascalia (fa da ponte fra i pezzi di un disegno)
    const et = ls.filter(r => !usate.has(r) && r.s.trim().length <= 30 && r.h <= 1.5 * hm).map(bx);
    const nodi = [...sc.map(x => ({ ...x, n: 1 })), ...et.map(b => ({ b, img: false, n: 0 }))], pa = nodi.map((_, i) => i);
    const radice = (i: number): number => pa[i] === i ? i : pa[i] = radice(pa[i]);
    for (let i = 0; i < nodi.length; i++) for (let j = i + 1; j < nodi.length; j++)
      if (nodi[i].n + nodi[j].n && dist(nodi[i].b, nodi[j].b) <= 18) pa[radice(i)] = radice(j);
    const gr = new Map<number, { b: Box; img: boolean; n: number }>();
    nodi.forEach((x, i) => { const k = radice(i), g = gr.get(k); gr.set(k, g ? { b: unisci(g.b, x.b), img: g.img || x.img, n: g.n + x.n } : x); });
    const figure = [...gr.values()].filter(g => Math.min(g.b[2] - g.b[0], g.b[3] - g.b[1]) >= 20 && area(g.b) >= .012 * W * H && (g.img || g.n >= 6));
    // una didascalia per figura, entro un quinto della pagina: vale l'insieme di coppie più vicino, non la coppia più vicina. Con le didascalie sopra, in colonna,
    // quella della tabella dopo può stare più vicina alla tabella prima, e si scambiavano (24/12)
    // Una didascalia non ne scavalca un'altra della stessa colonna per arrivare a un disegno, nemmeno quella che sta dentro il riquadro
    type Coppia = { d: typeof dd[0]; g: typeof figure[0]; x: number };
    const L = .2 * H, coppie = dd.map(d => figure.map((g): Coppia => ({ d, g, x: dist(d.b, g.b) })).filter(({ g: { b: g }, x }) => x < L && !(x && dd.some(({ b }) => {
      const e = b[1] + b[3], m = d.b[1] + d.b[3]; return b[0] < d.b[2] && d.b[0] < b[2] && (m < e && e < 2 * g[3] || 2 * g[1] < e && e < m);   // mezzerie, al doppio
    }))));
    const out: Fig[] = []; let costo = 1e9, scelte: Coppia[] = [];
    const cerca = (k: number, c: number, s: Coppia[]): void => {
      if (c >= costo) return; if (!coppie[k]) { costo = c; scelte = s; return; }
      for (const q of coppie[k]) if (s.every(y => y.g !== q.g)) cerca(k + 1, c + q.x, [...s, q]);
      cerca(k + 1, c + L, s);
    };
    cerca(0, 0, []);
    // 6 pt di margine attorno al disegno
    for (const { d, g } of scelte) {
      const lati = [W, H, W, H], b = g.b.map((z, i) => i < 2 ? Math.max(0, z - 6) : Math.min(lati[i], z + 6));
      // il margine non entra nella didascalia
      for (const i of [0, 1]) {
        if (d.b[i] >= g.b[i + 2] - 1) b[i + 2] = Math.min(b[i + 2], d.b[i] - 1);
        if (d.b[i + 2] <= g.b[i] + 1) b[i] = Math.max(b[i], d.b[i + 2] + 1);
      }
      const s = d.rr.map(r => r.s.trim()).join(' ');
      out.push({ num: nominate(s)[0].num, dida: dida(s) || s, box: b.map((z, i) => z / lati[i]) as Box });
    }
    return out.sort((a, b) => a.box[1] - b.box[1]);
  }

  /** Il ritaglio della figura in JPEG, largo `px` (la scala non passa 12 e il disegno 4 milioni di pixel). */
  const ritaglio = (lib: LibroRec, n: number, f: Fig, px = 1400) => una(f.box.join() + '|' + px + '|', lib, n, async () => {
    const q = await PaginaLibro.pagina(lib, n); if (!q) return null;
    const pg = await q.doc.getPage(q.n) as Pg, v1 = pg.getViewport({ scale: 1 }), [l, t, r, b] = f.box, w = (r - l) * v1.width, hh = (b - t) * v1.height;
    const s = Math.min(px / w, 12, Math.sqrt(4e6 / (w * hh))), c = document.createElement('canvas');
    c.width = Math.max(1, Math.round(w * s)); c.height = Math.max(1, Math.round(hh * s));
    await pg.render({ canvasContext: c.getContext('2d')!, viewport: pg.getViewport({ scale: s, offsetX: -l * v1.width * s, offsetY: -t * v1.height * s }) }).promise;
    return c.toDataURL('image/jpeg', .85);
  });
  /** Figure trovate nella pagina n del libro (null: PDF assente). */
  const diPagina = (lib: LibroRec, n: number) => una('f|', lib, n, async () => {
    const q = await PaginaLibro.pagina(lib, n); return q ? trova(await q.doc.getPage(q.n), Locale.didascalia) : null;
  }).catch(() => null);

  /** Le figure delle pagine del concetto, nell'ordine del libro. Senza PDF: le didascalie del testo, senza immagine (il tocco apre il
   *  libro). Didascalia nel testo ma nessuna figura trovata sulla pagina: la fascia della pagina, come prima (voce 128). */
  async function delConcetto(lib: LibroRec, pagine: PagLz[]): Promise<FigLz[]> {
    const out: FigLz[] = []; if (typeof PaginaLibro == 'undefined') return out;
    for (const p of pagine.filter(x => Locale.didascalia(x.testo))) {
      const fs = await diPagina(lib, p.n);
      if (fs?.[0]) { for (const f of fs) out.push({ dida: f.dida, n: p.n, s: p.s, img: ritaglio(lib, p.n, f) }); continue; }
      const d = Locale.didascalia(p.testo)!;
      out.push({ dida: d, n: p.n, s: p.s, img: fs && PaginaLibro.immagine(lib, p.n).then(async u => {
        if (!u) return null; const q = await PaginaLibro.pagina(lib, p.n), f = q && await PaginaLibro.fascia(await q.doc.getPage(q.n), d).catch(() => null);
        return f ? PaginaLibro.ritaglia(u, f) : u;
      }) });
    }
    return out;
  }

  let giro = 0;
  /** Figure e tabelle nominate in un testo. `k` = tipo e numero insieme (la Tabella 2.1 non è la Figura 2.1), con le lettere attaccate o fra
   *  parentesi: 3b, 3B, 3(b) e 3 (b) sono «fig3b», «Figura 3 a pagina 12» è «fig3», A.4 non è la 4. `num` = il numero com'è scritto, `i` = dove comincia.
   *  Titolo attaccato dal PDF («Figura 2.1Titolo», «2.1L’aorta»): il numero finisce prima della maiuscola; 3BIS resta un numero suo.
   *  Elenco («Figure 2.1 e 2.11», «Figs. 3, 4 and 5»): solo dopo un plurale e se finisce con una congiunzione; `testo` dal secondo in poi è il solo
   *  numero, `nome` lo dice intero. La lettera del plurale vuole uno spazio dopo: «FigureS1» è la S1.
   *  «Figure» è singolare in inglese: vale con «e», non con «and» («Figure 3 and 12 patients»). */
  const NUM = '(?:[A-Z][.-]?)?\\d+(?:[.\\-–]\\d+)*(?:[a-z]+|\\s?\\([a-z]\\))?',
    RIF = new RegExp('\\b((fig|tab)(?:ur[ae]|ell[ae]|le)?(?:[sgb](?=\\.?\\s))?\\.?\\s*)(' + NUM + ')((?:,\\s+' + NUM + ')*,?\\s+(?:(ed?|o)|and|or|&)\\s+' + NUM + '(?![,.]?\\d|\\s?%))?', 'gi');
  const nominate = (t: string) => Array.from(t.matchAll(RIF)).flatMap(m => {
    const uno = (num: string, i: number, testa: string) => {
      const f = i + testa.length + num.search(/[a-z]*$/i);
      if (/^(?!B(?:is|IS)\b|T(?:er|ER)\b)[A-Z]['’]?\p{L}/u.test(t.slice(f))) num = t.slice(i + testa.length, f);
      return { k: (m[2] + num).toLowerCase().replace(/[-–]/g, '.').replace(/[\s()]/g, ''), num, testo: testa + num, nome: m[1] + num, i };
    }, out = [uno(m[3], m.index!, m[1])];
    if (m[4] && /(?:gure|elle|s|gg|bb)\.?\s*$/i.test(m[1]) && (m[5] || !/gure\s*$/i.test(m[1])))
      for (const x of m[4].matchAll(new RegExp(NUM, 'gi'))) out.push(uno(x[0], m.index! + m[0].length - m[4].length + x.index!, ''));
    return out;
  });
  /** Le figure che hanno una didascalia loro nelle pagine date (riga che comincia col nome, poi punteggiatura, maiuscola o fine). 1.200 pagine = 5–9 ms, a ogni cambio di concetto. */
  function didascalie(pagine: PagLz[]): Set<string> {
    const kk = new Set<string>();
    for (const p of pagine) for (const [r] of p.testo.matchAll(/^[^\S\n]*(?:fig|tab).*/gim)) {
      const t = r.trim(), f = nominate(t)[0]; if (f && !f.i && /^\s*(?:[.:–—|-]|\p{Lu}|$)/u.test(t.slice(f.testo.length))) kk.add(f.k);
    }
    return kk;
  }
  /** R (21/12): didascalia come nel libro, «Figura 2.1» in neretto e il resto di seguito. */
  const dida = (d: string): (string | HTMLElement)[] => { const t = nominate(d)[0].testo; return [h('b', null, t), d.slice(t.length)]; };
  /** Voce 2 (23/12): «Figura 2.1» nel testo diventa un tasto. Le parole restano quelle: la voce e l'evidenziatore le leggono come prima
   *  (non è una linguetta, che la voce salta). */
  function rimando(p: Element, sua: (r: { k: string }) => boolean, onclick: HTMLElement['onclick']): void {
    // si legge il paragrafo intero: in «Figure 2.1 e 2.11» il secondo nome resta un nome anche quando il primo è già un tasto
    const w = document.createTreeWalker(p, NodeFilter.SHOW_TEXT), nn: [Text, number][] = []; let z = 0;
    for (let n: Node | null; (n = w.nextNode()); z += (n as Text).length) if (!n.parentElement!.closest('button')) nn.push([n as Text, z]);
    for (const r of nominate(p.textContent!).filter(sua).reverse()) {
      const x = nn.find(([n, z]) => z <= r.i && r.i + r.testo.length <= z + n.length); if (!x) continue;
      const c = x[0].splitText(r.i - x[1]), b = h('button.lz-rim', { type: 'button', 'aria-label': r.nome + ', mostra grande' }, r.testo);
      b.onclick = onclick; c.splitText(r.testo.length); c.replaceWith(b);
    }
  }
  /** Mette le figure del concetto nella lezione: ognuna subito dopo il primo paragrafo di `testo` che la nomina («Figura 7.34»,
   *  «Fig. 3.2», «Table 1»: tipo e numero, la Tabella 2.1 non è la Figura 2.1), le altre in `fondo`. Una nuova chiamata annulla quella prima (cambio di concetto o di livello).
   *  `libro` = tutte le pagine che si hanno, per sapere quali riquadri hanno una figura loro. Tutto entra in un solo ridisegno, a miniature pronte; con `entra` il
   *  momento lo sceglie chi chiama: riceve se c'è almeno un'immagine e la funzione che inserisce, che dopo una chiamata nuova non fa più niente. */
  const cita = (p: Element, s: string) => [...p.querySelectorAll('.linguetta')].some(l => l.textContent!.match(/\w+/g)?.includes(s));
  let pronte: Promise<(FigLz & { i: HTMLImageElement | null })[]>;   // le miniature del concetto a schermo: la voce le aspetta (07-lezionevoce.ts)
  async function metti(fondo: HTMLElement, testo: HTMLElement, lib: LibroRec, pagine: PagLz[], libro = pagine, entra?: (img: boolean, metti: () => void) => void): Promise<void> {
    const g = ++giro, fs = await (pronte = delConcetto(lib, pagine).then(x => Promise.all(x.map(async f => { const u = await f.img, i = (u && h('img', { src: u, alt: '' })) as HTMLImageElement | null; await i?.decode().catch(() => 0); return { ...f, i }; })))), su = () => {
    if (g !== giro) return;
    testo.querySelectorAll(':scope > .lz-fig').forEach(x => x.remove());
    const nomi = fs.map(f => nominate(f.dida)[0].k), kk = new Set([...didascalie(libro), ...nomi]), fondi: HTMLElement[] = [], ps = [...testo.querySelectorAll<HTMLElement>(':scope > p')];
    for (const f of fs) {
      const k = nomi[fs.indexOf(f)], apri = () => apriLibroA(lib, f.s), b = h('button.lz-fig', { type: 'button', 'aria-label': 'Mostra grande: ' + f.dida + ', pagina ' + f.s }, f.i,
        h('span.lz-dida', null, ...dida(f.dida), ' ', h('span.linguetta', null, 'p. ' + f.s)));
      // «Figura 3b» senza una 3b in tutto il libro: è un riquadro della Figura 3. Mai il contrario: con le sole 3a e 3b, «Figura 3» resta testo
      const sua = (r: { k: string }) => r.k === k || r.k.replace(/(\d)[a-z]$/, '$1') === k && !kk.has(r.k),
        // la stessa «Figura 2.1» in due PDF o capitoli: vale quella della pagina citata nel paragrafo. Se la citazione non ne indica una sola non si sceglie: il nome resta testo e le figure vanno in fondo, ognuna con la sua pagina
        pari = fs.filter((_, j) => nomi[j] === k), miei = ps.filter(x => !pari[1] || pari.every(o => cita(x, o.s) === (o === f))), p = miei.find(x => nominate(x.textContent!).some(sua));
      // lo stesso tocco per la miniatura e per il nome nel testo: la figura nasce da chi è stato toccato
      b.onclick = e => f.i ? zoom(e.currentTarget as HTMLElement, f.i.src, { ...f, apri }) : apri();
      // senza immagine il nome resta testo
      if (f.i) miei.forEach(x => rimando(x, sua, b.onclick));
      let q: Element | undefined = p; while (q?.nextElementSibling?.matches('.lz-fig')) q = q.nextElementSibling;   // più figure sotto lo stesso paragrafo: nell'ordine del libro
      q ? q.after(b) : fondi.push(b);
    }
    fondo.replaceChildren(...fondi); };
    fs[0] && entra && g === giro ? entra(fs.some(f => f.i), su) : su();
  }

  /** D2: la figura grande sopra la lezione (dentro il visore, che resta com'è): zoom con due dita, +/−, doppio tocco, rotella con
   *  Ctrl; «Apri nel libro» (se c'è `apri`) e «Chiudi»; Esc chiude solo la figura; il fuoco torna a `da` senza muovere ciò che sta sotto.
   *  Allineamento 1 (17/12): l'unico visore di figure dell'app, anche per le immagini del quiz (`cont` = SVG) e la foto nei quiz. */
  function zoom(da: HTMLElement, cont: string | Element, o: { dida: string; s?: string; apri?: () => void }): void {
    // iPad: con l'ascolto acceso ogni ridisegno interrompe la voce (07-lezionevoce.ts, FERMA): si apre e si chiude in un colpo solo
    const vola = () => muovi() && !(CSS.supports('-webkit-touch-callout', 'none') && sopra.querySelector('.ascolto'));
    const sopra = da.closest('dialog') || document.body, img = (typeof cont == 'string' ? h('img', { src: cont, alt: o.dida, draggable: 'false' }) : cont) as HTMLElement;
    let s = 1, x = 0, y = 0;
    const pon = () => { const lim = (v: number, k: number) => Math.max(k *= (1 - s) / 2, Math.min(-k, v)); x = lim(x, tela.offsetWidth); y = lim(y, tela.offsetHeight);
      img.style.transform = s === 1 ? '' : 'translate(' + x + 'px,' + y + 'px) scale(' + s + ')'; };
    const scala = (k: number) => { s = Math.max(1, Math.min(6, k)); pon(); };
    const tela = h('div.fig-zoom-tela', null, img), area = h('div.fig-zoom-area', null, tela);
    const su = { duration: 220, easing: 'cubic-bezier(.2,.8,.2,1)' }, giu = { duration: 160, easing: 'ease-in', fill: 'forwards' } as const;
    const chiudi = (subito = false) => { window.removeEventListener('keydown', tasto, true);
      const via = () => { el.remove(); da.focus({ preventScroll: true }); };
      if (!vola() || subito) return via();
      const k = volo(); if (k) tela.animate(k.reverse(), giu);   // rientra da dove è nata, se si vede ancora
      el.animate([{ opacity: 1 }, { opacity: 0 }], giu).onfinish = via; };
    const volo = () => { const a = (da.querySelector('img, svg') || da).getBoundingClientRect(), b = tela.getBoundingClientRect();
      return b.width && a.bottom > 0 && a.top < innerHeight ? [{ transform: 'translate(' + (a.left - b.left) + 'px,' + (a.top - b.top) + 'px) scale(' + a.width / b.width + ')' }, { transform: 'none' }] : null; };
    const btn = (t: string, et: string, fz: () => void, c = '') => h('button.fig-zoom-b' + c, { type: 'button', 'aria-label': et, onclick: fz }, t);
    // L1 (20/12): «Chiudi» in alto a sinistra, come nei visori di foto: in basso a destra l'app Claude mette il suo tasto audio
    const chiudiB = btn('Chiudi', 'Chiudi la figura', () => chiudi(), '.largo.fig-zoom-chiudi');
    const el = h('div.fig-zoom', { role: 'dialog', 'aria-modal': 'true', 'aria-label': o.dida },
      area, chiudiB, h('div.fig-zoom-piu', null, btn('−', 'Rimpicciolisci', () => scala(s / 1.6)), btn('+', 'Ingrandisci', () => scala(s * 1.6))),
      h('p.fig-zoom-dida', null, o.dida),
      h('div.fig-zoom-barra', null, o.s ? h('span.linguetta', null, 'p. ' + o.s) : null, o.apri ? btn('Apri nel libro', 'Apri nel libro', () => { chiudi(true); o.apri!(); }, '.largo') : null));
    // Esc e Tab restano nella figura: Esc non chiude la lezione sotto, Tab gira fra i suoi pulsanti
    function tasto(e: KeyboardEvent): void {
      if (!radice().contains(el)) return;   // sopra c'è un foglio: i tasti sono suoi
      const esc = e.key === 'Escape'; if (!esc && e.key !== 'Tab') return; e.preventDefault();
      if (esc) { e.stopImmediatePropagation(); return chiudi(); }
      const bb = [...el.querySelectorAll<HTMLElement>('button')], i = bb.indexOf(document.activeElement as HTMLElement);
      bb[(i + (e.shiftKey ? -1 : 1) + bb.length) % bb.length].focus();
    }
    window.addEventListener('keydown', tasto, true);
    // due dita: la scala segue la distanza; un dito con lo zoom: sposta; doppio tocco: 1 ↔ 2,5
    const dita = new Map<number, [number, number]>(); let d0 = 0, s0 = 1, ultimo = 0, tocco: [number, number] | null = null;
    const lontano = () => { const [a, b] = [...dita.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]); };
    area.addEventListener('pointerdown', e => {
      dita.set(e.pointerId, [e.clientX, e.clientY]); try { area.setPointerCapture(e.pointerId); } catch (_) { /* puntatore sintetico */ }
      tocco = dita.size === 1 ? [e.clientX, e.clientY] : null;
      if (dita.size === 2) { d0 = lontano(); s0 = s; }
      else if (e.timeStamp - ultimo < 300) scala(s > 1 ? 1 : 2.5);   // a 1 `pon` riporta x e y a 0
      ultimo = e.timeStamp;
    });
    area.addEventListener('pointermove', e => {
      const p = dita.get(e.pointerId); if (!p) return;
      dita.set(e.pointerId, [e.clientX, e.clientY]);
      if (dita.size === 2) { if (d0) scala(s0 * lontano() / d0); }
      else if (s > 1) { x += e.clientX - p[0]; y += e.clientY - p[1]; pon(); }
    });
    // I5 (23/12): un tocco sullo sfondo scuro, fuori dalla figura, chiude come nei fogli; trascinare o usare due dita no
    area.addEventListener('click', e => { if (tocco && Math.hypot(e.clientX - tocco[0], e.clientY - tocco[1]) < 10 && !img.contains(document.elementFromPoint(e.clientX, e.clientY))) chiudi(); });
    for (const t of ['pointerup', 'pointercancel']) area.addEventListener(t, e => { dita.delete((e as PointerEvent).pointerId); if (dita.size < 2) d0 = 0; });
    area.addEventListener('wheel', e => { if (!e.ctrlKey) return; e.preventDefault(); scala(s * Math.exp(-e.deltaY / 200)); }, { passive: false });
    sopra.append(el);
    chiudiB.focus({ preventScroll: true });
    // nasce dalla miniatura: 220 ms di transform e opacità, niente con il movimento ridotto
    if (!vola()) return;
    el.animate([{ opacity: 0 }, { opacity: 1 }], su);
    void Promise.resolve((img as HTMLImageElement).decode?.()).catch(() => 0).then(() => {
      const k = volo(); if (k) tela.animate(k, su);
    });
  }

  /** D3: a Claude le figure ritagliate del concetto (al più 4, larghe 800 px) con la nota che le elenca; oltre la quarta, o senza
   *  ritaglio, solo la didascalia. null se non c'è nessun ritaglio (resta la strada delle pagine intere). */
  async function perClaude(lib: LibroRec, pagine: PagLz[]): Promise<{ nota: string; img: string[] } | null> {
    const fs: { f: Fig; p: PagLz }[] = [];
    for (const p of pagine.filter(x => Locale.didascalia(x.testo))) for (const f of await diPagina(lib, p.n) || []) fs.push({ f, p });
    const img = (await Promise.all(fs.slice(0, 4).map(x => ritaglio(lib, x.p.n, x.f, 800).catch(() => null)))), si = fs.filter((_, k) => img[k]), no = fs.filter((_, k) => !img[k]);
    if (!si.length) return null;
    const el = (x: typeof fs) => x.map(y => y.f.dida + ' [p. ' + y.p.s + ']').join('; '), es = si[0];
    return { img: img.filter(Boolean) as string[], nota: '\nLe immagini allegate sono le figure ritagliate dalle pagine, in quest\'ordine: ' + el(si)
      + '. Se servono al concetto, usale (cosa mostrano, come leggerle) e nominale col loro numero, per esempio «Figura ' + es.f.num + '» [p. ' + es.p.s + ']; se non servono, ignorale.'
      + (no.length ? '\nAltre figure che non vedi, solo con la didascalia: ' + el(no) + '. Se servono, rimanda al libro, senza descriverle.' : '') };
  }
  /** Allineamento 2 (17/12): la foto nei quiz quando la frase citata è la didascalia `dida` della pagina n (stampata `et`): la figura
   *  ritagliata con la didascalia intera; il tocco la apre grande, «Apri nel libro» chiama `apri`. null se la figura non si trova. */
  async function fotoQuiz(lib: LibroRec, n: number, et: string, dida: string, apri: (el: Element) => void): Promise<HTMLElement | null> {
    const k = dida.replace(/\s+/g, '').slice(0, 12), f = (await diPagina(lib, n))?.find(x => x.dida.replace(/\s+/g, '').startsWith(k)), u = f && await ritaglio(lib, n, f); if (!u) return null;
    const b: HTMLElement = h('button.qz-pag-b', { type: 'button', 'aria-label': 'Mostra grande: ' + f.dida + ', pagina ' + et, onclick: () => zoom(b, u, { dida: f.dida, s: et, apri: () => apri(b) }) },
      h('img', { src: u, alt: 'Pagina ' + et + ' del libro, la parte della figura' }));
    return h('figure.qz-pag', null, b, h('figcaption.tenue.piccolo', null, f.dida + ' · p. ' + et + ' · tocca per vederla grande'));
  }
  /** Allineamento 3 (17/12): Wind nel lettore (artefatto), pagina n con il testo `t`: con una didascalia, le figure ritagliate e la nota
   *  come nella lezione; se no, o senza ritagli, la pagina intera dal lettore (solo con una figura vera), come prima. */
  async function perPagina(l: { id: string; immagine: (soloFigure?: boolean) => Promise<string | null> }, n: number, t: string): Promise<{ img: string[]; nota?: string } | null> {
    const d = Locale.didascalia(t), lib = d && Stato.prendi<LibroRec>(l.id), fg = lib && await perClaude(lib, [{ n, s: String(n), testo: t }]);
    if (fg) return fg;
    const u = await l.immagine(!!t.trim() && !d).catch(() => null);
    return u ? { img: [u] } : null;
  }
  return { trova, metti, pronte: () => pronte, perClaude, zoom, fotoQuiz, perPagina };
})();
