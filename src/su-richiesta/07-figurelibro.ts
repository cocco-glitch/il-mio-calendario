// =====================================================================
// 07-figurelibro.ts — chunk figure-libro.js (153, 17/12/2026; decisioni D1–D3 dell'utente nella voce 153 dell'handoff).
// Le figure di una pagina del libro, ritagliate una per una: dove sono (operator list di pdf.js), con la loro didascalia e il loro
// numero; il ritaglio nitido; da quale nome si aprono nella lezione (N49: solo lettere, niente miniature); il visore sopra la
// lezione (zoom con due dita e +/−, «Chiudi» torna allo stesso punto); le figure da mandare a Claude.
// Regola universale: solo struttura della pagina (disegni, testo corto vicino, didascalia per riga), nessuna parola di un libro.
// =====================================================================
/** Il nome di una figura nel testo (N49): `fig` è la figura che apre. */
type Rim = HTMLElement & { fig?: { i: HTMLImageElement | null; d: HTMLElement; grande: (da: HTMLElement) => void } };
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
  type FigLz = { dida: string; s: string; img: Promise<string | null> | null };
  type PagLz = { n: number; s: string; testo: string };
  type Pezzo = { b: Box; n: number };   // n: quanti tracciati (un'immagine vale 6: basta da sola a fare una figura; 0 = etichetta)
  const vuoto = (a: Box, b: Box, i: number) => Math.max(0, a[i] - b[i + 2], b[i] - a[i + 2]);   // spazio fra due riquadri: 0 in orizzontale, 1 in verticale
  const via = (a: Box, b: Box) => vuoto(a, b, 0) + vuoto(a, b, 1);   // 0 = si toccano o si sovrappongono
  const unisci = (a: Box, b: Box): Box => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])];

  /** Scatole dei disegni (tracciati dipinti e immagini) sotto la matrice corrente, nello spazio della pagina dall'alto. */
  async function scatole(pg: Pg, v: Vp): Promise<Pezzo[]> {
    const P = await caricaPdfJs(), U = P.Util as { transform(m: number[], n: number[]): number[]; applyTransform(p: number[], m: number[]): [number, number] }, { fnArray: fn, argsArray: ar } = await pg.getOperatorList();
    const nome = Object.fromEntries(Object.entries(P.OPS).map(([k, x]) => [x, k]));   // numero dell'operazione → nome
    const out: Pezzo[] = [], pila: number[][] = []; let m = [1, 0, 0, 1, 0, 0];
    const metti = (xs: number[], ys: number[], n: number) => {
      out.push({ b: xs.map((x, i): Box => { const [a, b] = v.convertToViewportPoint(...U.applyTransform([x, ys[i]], m)); return [a, b, a, b]; }).reduce(unisci), n });
    };
    for (let i = 0; i < fn.length; i++) {
      const f = nome[fn[i]], a = ar[i];
      if (f === 'save') pila.push(m);
      else if (f === 'restore' || f === 'paintFormXObjectEnd') m = pila.pop() || m;
      else if (f === 'transform') m = U.transform(m, a as number[]);
      else if (f === 'paintFormXObjectBegin') { pila.push(m); if ((a[0] as number[])?.length === 6) m = U.transform(m, a[0] as number[]); }
      else if (/^paint(Inline)?Image/.test(f)) metti([0, 1, 0, 1], [0, 0, 1, 1], 6);   // le 7 operazioni che dipingono un'immagine (non la maschera di un colore pieno)
      else if (f === 'constructPath' && !/clip|endPath/i.test(nome[fn[i + 1]])) {   // un tracciato di ritaglio (W n) non si vede
        // i punti del tracciato, anche quelli di controllo delle curve (pdf.js non mette le curve nel suo minMax)
        const ops = a[0] as number[], c = a[1] as number[], xs: number[] = [], ys: number[] = []; let k = 0;
        for (const o of ops) {
          const p = nome[o], n = p === 'closePath' ? 0 : /To$/.test(p) ? p === 'curveTo' ? 6 : 2 : 4;   // 4: rettangolo, curveTo2, curveTo3
          if (p === 'rectangle') for (const j of [0, 1, 2, 3]) xs.push(c[k] + (j & 1) * c[k + 2]), ys.push(c[k + 1] + (j >> 1) * c[k + 3]);
          else for (let j = 0; j < n; j += 2) xs.push(c[k + j]), ys.push(c[k + j + 1]);
          k += n;
        }
        if (xs[0] != null) metti(xs, ys, 1);
      }
    }
    return out;
  }

  /** Le figure della pagina, dall'alto. Disegni vicini (≤ 18 pt, anche attraverso un'etichetta corta) fanno un gruppo; un gruppo è una
   *  figura se ha un'immagine o almeno 6 tracciati e non è minuscolo; ogni riga che comincia con una didascalia (`dida`, per riga) va al
   *  gruppo più vicino (sopra, sotto o a lato), con le righe che la continuano. Pagina tutta immagine (scansione): nessuna. */
  async function trova(pg: Pg, dida: (s: string) => string | undefined): Promise<Fig[]> {
    const v = pg.getViewport({ scale: 1 }), W = v.width, H = v.height, area = (b: Box) => (b[2] - b[0]) * (b[3] - b[1]) / W / H;   // frazione della pagina
    const tutte = await scatole(pg, v);
    if (tutte.some(x => x.n > 1 && area(x.b) >= .8)) return [];
    const { ls } = await PaginaLibro.righe(pg as unknown as Parameters<typeof PaginaLibro.righe>[0], true) as { ls: Riga[] };
    const bx = (r: Riga): Box => [r.a, r.y - r.h, r.z, r.y + .25 * r.h], hs = ls.map(r => r.h).sort((a, b) => a - b), hm = hs[hs.length >> 1];
    // oltre metà pagina un tracciato è il fondo; un'immagine è una foto, se sopra non c'è il testo della pagina
    const sc = tutte.filter(({ b, n }) => area(b) < .5 || n > 1 && !ls.filter(r => r.s.length > 30 && !via(bx(r), b))[3]);
    // didascalie, ciascuna con le righe sotto che la continuano (stesso margine sinistro, interlinea normale, corpo non più grande)
    const usate = new Set<Riga>(), dd = ls.filter(r => dida(r.s)).map(r => {
      const rr = [r]; usate.add(r);
      for (let u = r; rr.length < 6;) {
        const x = ls.find(q => !usate.has(q) && q.y > u.y && q.y - u.y <= 2 * u.h && Math.abs(q.a - r.a) < 8 && q.h <= r.h + 1 && !dida(q.s));
        if (!x) break; rr.push(u = x); usate.add(x);
      }
      return { rr, k: r.s.slice(0, 12), t: /^\W*t/i.test(r.s), b: rr.map(bx).reduce(unisci) };
    });
    // etichette: testo corto e non più grande del corpo, che non è didascalia (fa da ponte fra i pezzi di un disegno)
    const et = ls.filter(r => !usate.has(r) && r.s.trim().length <= 30 && r.h <= 1.5 * hm).map(bx);
    const perChiave = (xx: Pezzo[], k: (x: Pezzo, i: number) => string | number) => {
      const m: Record<string, Pezzo[]> = {}; xx.forEach((x, i) => { const c = '_' + k(x, i); (m[c] = m[c] || []).push(x); }); return Object.values(m);   // «_»: chiavi nell'ordine d'arrivo, non numerico
    };
    const uno = (xx: Pezzo[]) => xx.reduce((g, x) => ({ b: unisci(g.b, x.b), n: g.n + x.n }));
    // una pagina può avere centinaia di migliaia di tracciati: prima si uniscono quelli con i bordi negli stessi quadretti da 9 pt (di certo vicini)
    const nodi = [...perChiave(sc, x => x.b.map(z => z / 9 | 0).join()).map(uno), ...et.map(b => ({ b, n: 0 }))].sort((a, b) => a.b[1] - b.b[1]);
    const vale = ({ b, n }: Pezzo) => Math.min(b[2] - b[0], b[3] - b[1]) >= 20 && area(b) >= .006 && n >= 6;
    // i pannelli di una figura sola, uno sotto l'altro senza didascalie in mezzo, restano insieme anche dopo la separazione
    const colonna = (gg: Pezzo[], s: number) => gg.reduce((oo: Pezzo[], g) => {
      const i = oo.findIndex(o => Math.min(o.n, g.n) > 5 && !vuoto(o.b, g.b, 0) && vuoto(o.b, g.b, 1) <= s && !dd.some(d => !via(d.b, unisci(o.b, g.b))));
      if (i < 0) oo.push(g); else oo[i] = uno([oo[i], g]); return oo;
    }, []);
    // poi, dall'alto, ogni pezzo si confronta solo con quelli che cominciano entro `s` pt dalla sua fine. Un gruppo che contiene due didascalie diverse (non la
    // copia nascosta che molti PDF hanno per l'accessibilità) sono due figure vicine, come le cornici affiancate di molte riviste: si rifà con metà distanza (24/12)
    const gruppi = (xx: Pezzo[], s: number): Pezzo[] => {
      const pa = xx.map((_, i) => i), radice = (i: number) => { while (pa[i] !== i) i = pa[i] = pa[pa[i]]; return i; };   // senza ricorsione: su una catena lunga lo stack finiva
      xx.forEach((x, i) => { for (let j = i, y; (y = xx[++j]) && y.b[1] <= x.b[3] + s;) if (x.n + y.n && vuoto(x.b, y.b, 0) <= s && vuoto(x.b, y.b, 1) <= s) pa[radice(i)] = radice(j); });
      return perChiave(xx, (_, i) => radice(i)).flatMap(yy => { const g = uno(yy), q = s > 3 && dd.filter(d => !via(d.b, g.b)).some((d, _, [e]) => d.k !== e.k) ? colonna(gruppi(yy, s / 2), s).filter(vale) : []; return q[0] ? q : g; });   // spezzato in briciole: resta intero
    };
    const figure = gruppi(nodi, 18).filter(vale);
    // Una didascalia per figura, entro un quinto della pagina, dalla coppia più vicina. In una pagina le didascalie dello stesso tipo (figure o tabelle) stanno tutte
    // dalla stessa parte, sopra o sotto; a lato e dentro valgono sempre. Senza questa regola, in colonna, quella della tabella dopo poteva prendersi la tabella prima (24/12).
    // Si provano le quattro combinazioni e si tiene quella che ne sistema di più, più da vicino; quasi a parità (20 pt) vale l'uso: sotto le figure, sopra le tabelle.
    // Una didascalia non ne scavalca un'altra per arrivare a un disegno. I disegni affiancati a quello preso sono altri pannelli della stessa figura
    // tabella (24/12): se è disegnata solo la testa (niente oltre 40 pt dall'inizio, senza contare le etichette) il riquadro si allunga fino alla riga che la chiude
    // (stessi bordi) o, se non c'è, fino alla didascalia dopo nella colonna o al fondo della pagina: mai mezza tabella
    // Dal 25/12 anche da un filetto in mezzo: finché sotto ci sono righe con almeno tre celle si va al filetto dopo, se le celle arrivano fin lì. Non con la didascalia ripetuta di nascosto
    const filetti = perChiave(sc.filter(({ b }) => b[3] - b[1] < 4), x => x.b[1] | 0).map(uno);
    const alta = (g: Box) => nodi.some(x => x.n && !via(x.b, g) && x.b[3] > g[1] + 40);
    const celle = (b: Box, y: number, z: number) => ls.some(r => r.y - r.h > y && r.y - r.h < z && ls.filter(q => Math.abs(q.y - r.y) < 3 && q.a > b[0] - 9 && q.z < b[2] + 9 && !usate.has(q)).length > 2);
    for (const { b: d, rr, t: tab, k } of dd) {
      const g = figure.filter(g => g.b[3] > rr[0].y && via(g.b, d) < 40).sort((p, q) => via(p.b, d) - via(q.b, d))[0]; if (!g || !tab) continue;
      const [l, t, r, z] = g.b, ff = filetti.filter(({ b }) => b[0] < l + 9 && b[2] > r - 9).map(x => x.b[1]);
      const sotto = (y: number) => Math.min(H, ...[...ff, ...dd.filter(({ b }) => !vuoto(b, g.b, 0)).map(x => x.b[1])].filter(q => q > y));
      let su = t, giu = z;
      if (!alta(g.b)) su = Math.max(t, d[1] - 2), giu = sotto(z);
      for (let y; !dd.some(e => e.k === k && e.rr !== rr) && celle(g.b, giu - 3, giu + 3 * hm) && ff.includes(y = sotto(giu + 3)) && celle(g.b, y - 2.5 * hm, y - .5 * hm);) giu = y;
      if (su !== t || giu !== z) nodi.push({ b: g.b = [l, su, r, giu], n: 1 });
    }
    type Coppia = { d: typeof dd[0]; g: Pezzo; b: Box; x: number };
    const vicine = dd.flatMap(d => figure.map((g): Coppia => ({ d, g, b: g.b, x: via(d.b, g.b) }))).filter(({ d: { b: d, t }, b: g, x }) => x < .2 * H && (!t || alta(g)) && !(x && dd.some(({ b }) => {
      const e = b[1] + b[3], m = d[1] + d[3]; return !vuoto(b, d, 0) && (m < e && e < 2 * g[3] || 2 * g[1] < e && e < m);
    }))).sort((a, b) => a.x - b.x || a.d.b[1] - b.d.b[1]);
    let scelte: Coppia[] = [], meglio = 1e9;
    for (const figSopra of [0, 1]) for (const tabSotto of [0, 1]) {
      const c: Coppia[] = [], lato = vicine.filter(({ d: { b: d, t }, b: g }) => {
        const m = d[1] + d[3], sopra = t ? !tabSotto : figSopra;
        return (sopra ? m < g[1] + g[3] : m > g[1] + g[3]) || !vuoto(d, g, 1) && (vuoto(d, g, 0) || 2 * g[1] < m && m < 2 * g[3]);
      });
      // ogni didascalia guarda solo il disegno più vicino dalla sua parte: se è di un'altra resta senza, mai uno più lontano (costa 30 pt: di solito sono due disegni
      // che si toccano, non si cambia parte per questo). Poi i pannelli rimasti liberi
      const presi: Pezzo[] = [];
      let costo = 20 * (figSopra + tabSotto);
      for (const q of lato) if (lato.find(o => o.d === q.d) === q) { costo += q.x - .2 * H; if (presi.includes(q.g)) costo += 30; else presi.push(q.g), c.push({ ...q }); }
      for (const q of lato) { const o = c.find(o => o.d === q.d); if (o && !presi.includes(q.g) && !vuoto(o.b, q.b, 1) && !vuoto(q.d.b, q.b, 0)) presi.push(q.g), o.b = unisci(o.b, q.b); }
      if (costo < meglio) { meglio = costo; scelte = c; }
    }
    return scelte.map(({ d, b: g }): Fig => {
      const s = d.rr.map(r => r.s.trim()).join(' ');
      // 6 pt di margine attorno al disegno, che non entra nella didascalia (`q` = quanto la didascalia sta oltre quel lato)
      return { num: nominate(s)[0].num, dida: dida(s) || s, box: g.map((z, i) => { const v = i < 2 ? -1 : 1, q = (d.b[(i + 2) % 4] - z) * v; return Math.max(0, Math.min(1, (z + v * (q < -1 ? 6 : Math.min(6, q - 1))) / (i % 2 ? H : W))); }) as Box };
    }).sort((a, b) => a.box[1] - b.box[1]);
  }

  /** Il ritaglio della figura in JPEG, largo `px` (la scala non passa 12 e il disegno 4 milioni di pixel). */
  const ritaglio = (lib: LibroRec, n: number, f: Fig, px = 1400) => PaginaLibro.una(f.box.join() + '|' + px + '|', lib, n, async q => {
    const pg = await q.doc.getPage(q.n) as Pg, v1 = pg.getViewport({ scale: 1 }), [l, t, r, b] = f.box, w = (r - l) * v1.width, hh = (b - t) * v1.height;
    const s = Math.min(px / w, 12, Math.sqrt(4e6 / (w * hh))), c = document.createElement('canvas');
    c.width = w * s; c.height = hh * s; const x = c.getContext('2d'); if (!x) return null;
    await pg.render({ canvasContext: x, viewport: pg.getViewport({ scale: s, offsetX: -l * v1.width * s, offsetY: -t * v1.height * s }) }).promise;
    const u = c.toDataURL('image/jpeg', .85); return u[9] ? u : null;   // memoria finita (iPad): «data:,», canvas nullo o un errore non si tengono, resta la didascalia e si riprova
  }).catch(() => null);
  /** Figure trovate nella pagina n del libro (null: PDF assente). */
  const diPagina = (lib: LibroRec, n: number) => PaginaLibro.una('f|', lib, n, async q => trova(await q.doc.getPage(q.n), Locale.didascalia)).catch(() => null);

  /** Didascalia su più righe: «te- trossido» torna una parola, «cis- trans» tiene il trattino. Decide il libro (`pp`): vale la forma che usa altrove, prima quella col
   *  trattino. Se non c'è nessuna delle due non si tocca: così «pre- e post-» resta com'è. */
  const cuci = (d: string, pp: PagLz[]) => d.replace(/(\p{L}{2,})- (?!(?:[eo]d?|and|or)(?!\p{L}))(\p{L}+)/giu, (t, a, b) => [a + '-' + b, a + b].find(w => pp.some(p => RegExp('(?<!\\p{L})' + w + '(?!\\p{L})', 'iu').test(p.testo))) || t);

  /** Le figure delle pagine del concetto, nell'ordine del libro. Senza PDF: le didascalie del testo, senza immagine (il tocco apre il
   *  libro). Didascalia nel testo ma figura non trovata: la fascia della pagina (voce 128) o, se nella pagina se ne trova un'altra,
   *  la pagina intera (24/12: prima spariva; la fascia poteva mostrare l'altra). Non se quel nome ha già una figura trovata: è una frase che comincia con «Table 2. …». */
  async function delConcetto(lib: LibroRec, pagine: PagLz[], libro: PagLz[]): Promise<FigLz[]> {
    const k = (d: string) => nominate(d)[0].k, out: { d: string; p: PagLz; f?: Fig; x?: Fig }[] = [];
    for (const p of pagine) {
      const dd = p.testo.split('\n').flatMap(r => Locale.didascalia(r) || []); if (!dd[0]) continue;
      const fs = await diPagina(lib, p.n) || []; for (const f of fs) out.push({ d: cuci(f.dida, libro), p, f });
      for (const d of dd) if (!out.some(o => o.p === p && k(o.d) === k(d))) out.push({ d, p, x: fs[0] });
    }
    return out.filter(o => o.f || !out.some(x => x.f && k(x.d) === k(o.d)))
      .map(({ d, p, f, x }) => ({ dida: d, s: p.s, img: f ? ritaglio(lib, p.n, f) : PaginaLibro.conDida(lib, p.n, d, x) }));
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
  function rimando(p: Element, sua: (r: { k: string }) => boolean, tasto: (testo: string, nome: string) => HTMLElement): boolean {
    // si legge il paragrafo intero: in «Figure 2.1 e 2.11» il secondo nome resta un nome anche quando il primo è già un tasto
    const w = document.createTreeWalker(p, NodeFilter.SHOW_TEXT), nn: [Text, number][] = []; let z = 0, si = false;
    for (let n: Node | null; (n = w.nextNode()); z += (n as Text).length) if (!n.parentElement!.closest('button')) nn.push([n as Text, z]);
    for (const r of nominate(p.textContent!).filter(sua).reverse()) {
      const x = nn.find(([n, z]) => z <= r.i && r.i + r.testo.length <= z + n.length); if (!x) continue;
      const c = x[0].splitText(r.i - x[1]); c.splitText(r.testo.length); c.replaceWith(tasto(r.testo, r.nome)); si = true;
    }
    return si;
  }
  /** I nomi delle figure diventano tasti nel testo e nella rispiegazione dopo un errore, che arriva dopo le figure: lì la lezione lo richiama. */
  let lega = () => {};
  /** N49 (24/12/2026, utente: «lezione solo a lettere»): le figure non stanno nella pagina, si aprono dal loro nome nel testo («Figura 7.34»,
   *  «Fig. 3.2», «Table 1»: tipo e numero, la Tabella 2.1 non è la Figura 2.1). Quelle che il testo non nomina: una riga sola in fondo, «Altre figure».
   *  Senza ritaglio (PDF assente) il nome apre il libro alla pagina. Una nuova chiamata annulla quella prima (cambio di concetto o di livello).
   *  `libro` = tutte le pagine che si hanno, per sapere quali riquadri hanno una figura loro. Tutto entra in un solo ridisegno, a ritagli pronti; con `entra` il
   *  momento lo sceglie chi chiama (`tocca` = che cosa fa il nome toccato): riceve la funzione che inserisce, che dopo una chiamata nuova non fa più niente. */
  const cita = (p: Element, s: string) => [...p.querySelectorAll('.linguetta')].some(l => l.textContent!.match(/\w+/g)?.includes(s));
  let pronte: Promise<(FigLz & { i: HTMLImageElement | null })[]>;   // le figure del concetto a schermo: la voce le aspetta (07-lezionevoce.ts)
  async function metti(testo: HTMLElement, lib: LibroRec, pagine: PagLz[], libro = pagine, tocca = (r: Rim) => r.fig!.grande(r), entra?: (metti: () => void) => void): Promise<void> {
    lega = () => {}; const g = ++giro, fs = await (pronte = delConcetto(lib, pagine, libro).then(x => Promise.all(x.map(async f => { const u = await f.img, i = (u && h('img', { src: u, alt: '' })) as HTMLImageElement | null; await i?.decode().catch(() => 0); return { ...f, i }; })))), su = () => {
    if (g !== giro) return; const legami: ((p: Element) => boolean)[] = [], altre: (string | HTMLElement)[] = [];
    const nomi = fs.map(f => nominate(f.dida)[0].k), kk = new Set([...didascalie(libro), ...nomi]), ps = [...testo.querySelectorAll(':scope > p')];
    for (const f of fs) {
      const k = nomi[fs.indexOf(f)], apri = () => apriLibroA(lib, f.s), fig = { i: f.i, d: h('span.lz-dida', null, ...dida(f.dida), ' ', h('span.linguetta', null, 'p. ' + f.s)), grande: (da: HTMLElement) => zoom(da, f.i!.src, { ...f, apri }) };
      // «Figura 3b» senza una 3b in tutto il libro: è un riquadro della Figura 3. Mai il contrario: con le sole 3a e 3b, «Figura 3» resta testo
      const sua = (r: { k: string }) => r.k === k || r.k.replace(/(\d)[a-z]$/, '$1') === k && !kk.has(r.k),
        // la stessa «Figura 2.1» in due PDF o capitoli: vale quella della pagina citata nel paragrafo. Se la citazione non ne indica una sola non si sceglie: il nome resta testo e le figure vanno in fondo, ognuna con la sua pagina
        pari = fs.filter((_, j) => nomi[j] === k), mio = (x: Element) => !pari[1] || pari.every(o => cita(x, o.s) === (o === f)),
        tasto = (testo: string, nome: string) => { const b: Rim = h('button.lz-rim', { type: 'button', 'aria-label': nome + (f.i ? ', apri la figura' : ', apri il libro a pagina ' + f.s),
          onclick: () => f.i ? tocca(b) : apri() }, testo); b.fig = fig; return b; },
        lego = (x: Element) => mio(x) && rimando(x, sua, tasto);
      legami.push(lego);
      if (!ps.filter(lego)[0]) { const n = nominate(f.dida)[0].nome + (pari[1] ? ' (p. ' + f.s + ')' : ''); altre.push(altre[0] ? ' · ' : 'Altre figure: ', tasto(n, n)); }
    }
    if (altre[0]) testo.append(h('div.lz-altre', null, ...altre));
    (lega = () => document.querySelectorAll('.lz-ripara p').forEach(p => legami.forEach(f => f(p))))(); };
    fs[0] && entra && g === giro ? entra(su) : su();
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
      if (e.key === 'Escape') { e.preventDefault(); e.stopImmediatePropagation(); return chiudi(); }
      if (e.key !== 'Tab') return; e.preventDefault();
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
    // nasce dal nome o dal riquadro toccato: 220 ms di transform e opacità, niente con il movimento ridotto
    if (!vola()) return;
    el.animate([{ opacity: 0 }, { opacity: 1 }], su);
    void Promise.resolve((img as HTMLImageElement).decode?.()).catch(() => 0).then(() => {
      const k = volo(); if (k) tela.animate(k, su);
    });
  }

  /** D3: a Claude le figure ritagliate del concetto (al più 4, larghe 800 px) con la nota che le elenca; oltre la quarta, o senza
   *  ritaglio, solo la didascalia. null se non c'è nessun ritaglio (resta la strada delle pagine intere). */
  async function perClaude(lib: LibroRec, pagine: PagLz[]): Promise<{ nota: string; img: string[] } | null> {
    const fs: (Fig & { n: number; s: string })[] = [];
    for (const p of pagine) if (Locale.didascalia(p.testo)) for (const f of await diPagina(lib, p.n) || []) fs.push({ ...f, dida: cuci(f.dida, pagine), n: p.n, s: p.s });
    const img = await Promise.all(fs.slice(0, 4).map(x => ritaglio(lib, x.n, x, 800))), si = fs.filter((_, k) => img[k]), no = fs.filter((_, k) => !img[k]), es = si[0];
    if (!es) return null;
    const el = (x: typeof fs) => x.map(y => y.dida + ' [p. ' + y.s + ']').join('; ');
    return { img: img.filter(Boolean) as string[], nota: '\nLe immagini allegate sono le figure ritagliate dalle pagine, in quest\'ordine: ' + el(si)
      + '. Se servono al concetto, usale (cosa mostrano, come leggerle) e nominale col loro numero, per esempio «Figura ' + es.num + '» [p. ' + es.s + ']; se non servono, ignorale.'
      + (no[0] ? '\nAltre figure che non vedi, solo con la didascalia: ' + el(no) + '. Se servono, rimanda al libro, senza descriverle.' : '') };
  }
  return { trova, metti, pronte: () => pronte, perClaude, zoom, lega: () => lega(), diPagina, ritaglio };
})();
