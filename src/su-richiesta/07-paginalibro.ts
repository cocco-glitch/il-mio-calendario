// =====================================================================
// 07-paginalibro.ts — chunk pagina-libro.js (R5, 16/12/2026; scheda docs/scouting/2026-12-16-foto-nei-quiz.md).
// L'unica sorgente delle immagini di pagina di un libro della Biblioteca, per la lezione (figure) e per il quiz (foto dopo la
// risposta): la pagina n del libro intero nel suo PDF (copia locale; in Claude il pezzo su Drive, PdfPezzi), il JPEG della pagina
// (immagineLettore), le righe con la loro posizione, la fascia della figura e il ritaglio. Uscito da lezione.js e lezione-voce.js.
// =====================================================================
const PaginaLibro = (() => {
  type DocPdf = Awaited<ReturnType<typeof TestoPdf.apri>>;
  type PaginaFig = PaginaTestoPdf & { getViewport(o: { scale: number }): { width: number; height: number; convertToViewportPoint(x: number, y: number): number[] } };
  /** Una riga del testo della pagina: y dall'alto, da a a z in orizzontale, h altezza (unità della pagina). */
  type Riga = { y: number; s: string; a: number; z: number; h: number };
  const aperti = new Map<string, Promise<DocPdf | null>>(), immagini = new Map<string, Promise<string | null>>();
  /** Il PDF che contiene la pagina n del libro (con i segmenti, il primo che parte prima di n) e la sua prima pagina meno uno. */
  const segmento = (lib: LibroRec, n: number) => pdfDiPagina(lib, n);   // allineamento R5 2: la conversione unica di app.js
  /** Nome in memoria di una pagina: il PDF con la sua versione, così un PDF sostituito non mostra le figure di prima. L'assenza non si ricorda: può arrivare dopo. */
  const chiave = (lib: LibroRec, n: number) => { const s = segmento(lib, n); return s ? (s.f.id || s.f.nome) + '@' + s.f.versione + '|' + (n - s.base) : ''; };
  /** Pagina n del libro → documento aperto e pagina dentro il suo PDF. Prima la copia locale, in Claude anche il pezzo su Drive. */
  async function pagina(lib: LibroRec, n: number): Promise<{ doc: DocPdf; n: number } | null> {
    const sg = segmento(lib, n); if (!sg) return null;
    const id = sg.f.id || sg.f.nome, k = id + '@' + sg.f.versione; let d = aperti.get(k);
    if (!d) aperti.set(k, d = PdfCache.prendi(id, undefined, id.startsWith('locale-') ? sg.f.versione || id.slice(7) : undefined, true).then(x => TestoPdf.apri(x)).catch(() => { aperti.delete(k); return null; }));
    const x = await d;
    if (x && n - sg.base <= x.numPages) return { doc: x, n: n - sg.base };
    // allineamento 1 del PDF in pezzi (16/12): nell'artefatto, senza il PDF intero, la pagina dal suo pezzo su Drive
    return paginaAPezzi(sg.f, n - sg.base);
  }
  const memo = new Map<string, Promise<unknown>>();
  /** Lavoro sulla pagina n del PDF, con una memoria piccola per le figure (07-figurelibro.ts): al più 24 voci (ritagli in JPEG), la più vecchia esce; un esito vuoto (PDF assente, immagine non riuscita) non si ricorda. */
  function una<T>(k: string, lib: LibroRec, n: number, f: (q: { doc: DocPdf; n: number }) => Promise<T | null>): Promise<T | null> {
    k += chiave(lib, n); let p = memo.get(k) as Promise<T | null> | undefined;
    if (!p) { memo.set(k, p = pagina(lib, n).then(q => q && f(q))); const via = () => memo.delete(k); p.then(x => x ?? via(), via); if (memo.size > 24) memo.delete(memo.keys().next().value!); }
    return p;
  }
  /** JPEG della pagina (una volta per pagina); `soloFigure`: null se la pagina non ha una figura vera. `aperta`: il documento che il
   *  chiamante ha già aperto (il lettore, allineamento R5 4): stessa memoria, nessuna seconda copia del PDF. */
  function immagine(lib: LibroRec, n: number, soloFigure = false, aperta?: { doc: DocPdf; n: number }): Promise<string | null> {
    const k = chiave(lib, n) + '|' + soloFigure; let p = immagini.get(k);
    if (!p) immagini.set(k, p = (aperta ? Promise.resolve(aperta) : pagina(lib, n)).then(async q => {
      if (!q) { immagini.delete(k); return null; }
      await caricaChunk('mano-editor.js', () => typeof immagineLettore !== 'undefined');
      return immagineLettore(q.doc, q.n, soloFigure);
    }).catch(() => { immagini.delete(k); return null; }));
    return p;
  }
  type ElPdf = { str?: string; transform?: number[]; width?: number; height?: number };
  /** R1 (didascalie a due colonne, 20/12): i margini sinistri delle colonne sono le x da cui partono molti pezzi di riga (primo elemento
   *  della sua y, o elemento dopo un vuoto più largo di un'altezza di riga), ciascuno ≥ 20% dei pezzi e ≥ 4, distanti ≥ 20% della pagina. */
  function margini(es: ElPdf[], W: number): number[] {
    const per = new Map<number, ElPdf[]>(), ini: number[] = [];
    for (const e of es) { const y = Math.round(e.transform![5] / 3); per.set(y, [...(per.get(y) || []), e]); }
    for (const r of per.values()) { let z = -1e9; for (const e of r.sort((p, q) => p.transform![4] - q.transform![4])) { const x = e.transform![4];
      if (x - z > (e.height || 8)) ini.push(x); z = Math.max(z, x + (e.width || 0)); } }
    const fr = ini.map(x => [x, ini.filter(v => Math.abs(v - x) <= 3).length]).sort((p, q) => q[1] - p[1]), bs: number[] = [];
    for (const [x, n] of fr) if (n >= Math.max(4, .2 * ini.length) && bs.every(b => Math.abs(b - x) > .2 * W)) bs.push(x);
    return bs.sort((p, q) => p - q);
  }
  /** Righe della pagina dall'alto in basso (elementi di pdf.js con la stessa y, a passi di 3 unità), con larghezza e altezza della pagina.
   *  `colonne`: un pezzo per colonna (libri a due colonne: il quiz evidenzia solo la colonna giusta, la didascalia non prende la colonna
   *  accanto). Le colonne sono quelle dei margini sinistri frequenti (R1): un elemento va nella colonna del margine più a destra che
   *  non supera, salvo che continui senza vuoto il pezzo a sinistra (parola in corsivo di una riga larga). Senza due margini, un vuoto più
   *  largo di 2,5 altezze di riga apre un pezzo nuovo. Senza `colonne` la riga va da margine a margine (la regola delle figure conta le righe larghe). */
  async function righe(pg: PaginaFig, colonne = false): Promise<{ W: number; H: number; ls: Riga[] }> {
    const v = pg.getViewport({ scale: 1 }), { width: W, height: H } = v, m = new Map<string, Omit<Riga, 'y'>>();
    const es = ((await TestoPdf.contenuto(pg)) as ElPdf[]).filter(it => it.str && it.transform)
      // dove si vedono, come i disegni: in una pagina ruotata o rifilata (CropBox) le coordinate del file sono altre (24/12)
      .map(it => { const [x, y] = v.convertToViewportPoint(it.transform![4], it.transform![5]); return { ...it, transform: [0, 0, 0, 0, x, H - y] }; }), bs = colonne ? margini(es.filter(e => e.str!.trim()), W) : [];
    let u = { y: NaN, c: 0, z: 0 };
    for (const it of es) {
      const y = Math.round(it.transform![5] / 3) * 3, x = it.transform![4], h = it.height || 8;
      let c = 0;
      if (bs.length > 1) { c = Math.max(0, bs.filter(b => b <= x + 3).length - 1); if (u.y === y && u.c < c && x - u.z < .8 * h) c = u.c; }
      else while (colonne && m.has(y + '|' + c) && x - m.get(y + '|' + c)!.z > (Locale.didascalia(it.str!) ? .8 : 2.5) * h) c++;
      const ky = y + '|' + c, r = m.get(ky) || { s: '', a: 1e9, z: 0, h: 0 };
      if (!it.str!.trim()) { if (r.s && !/\s$/.test(r.s)) r.s += ' '; continue; }
      r.s += (r.s && x - r.z > .2 * h && !/\s$/.test(r.s) && !/^\s/.test(it.str!) ? ' ' : '') + it.str;
      r.a = Math.min(r.a, x); r.z = Math.max(r.z, x + (it.width || 0)); r.h = Math.max(r.h, it.height || 0); m.set(ky, r); u = { y, c, z: r.z };
    }
    return { W, H, ls: [...m].map(([k, r]) => ({ y: H - parseInt(k, 10), ...r })).sort((a, b) => a.y - b.y || a.a - b.a) };
  }

  /** 19 (voce 128): la miniatura è la figura, non la pagina intera. Le righe di testo larghe (≥45% della pagina) sono il corpo; la
   *  figura è la fascia tra la didascalia e la riga di corpo più vicina sopra o, se troppo bassa, sotto (tabelle col titolo sopra).
   *  Senza didascalia trovata o fascia < 12% della pagina: null (la pagina intera). Regola sulla struttura di una pagina qualsiasi. */
  async function fascia(pg: PaginaFig, dida: string): Promise<[number, number] | null> {
    const { W, H, ls } = await righe(pg), k = dida.slice(0, 14).replace(/\s+/g, '');
    const c = ls.find(r => r.s.replace(/\s+/g, '').startsWith(k)); if (!c) return null;
    const corpo = ls.filter(r => r !== c && r.z - r.a >= .45 * W), su = corpo.filter(r => r.y < c.y - c.h).pop(), giu = corpo.find(r => r.y > c.y + c.h);
    const f: [number, number] = [su ? su.y + 4 : 0, c.y - c.h - 2], g: [number, number] = [c.y + 4, giu ? giu.y - giu.h - 4 : H];   // la didascalia resta fuori: è scritta sotto
    const b = f[1] - f[0] >= .12 * H ? f : g[1] - g[0] >= .12 * H ? g : null;
    return b && [Math.max(0, b[0] / H), Math.min(1, b[1] / H)];
  }
  /** La pagina in immagine ritagliata tra a e z (frazioni dell'altezza) e, se dati, tra l e r (della larghezza): stesso JPEG, nessun
   *  secondo disegno della pagina. */
  const ritaglia = (u: string, [a, z]: [number, number], [l, r]: [number, number] = [0, 1]) => new Promise<string>(ok => {
    const i = new Image(); i.onload = () => { const c = document.createElement('canvas'), y = Math.round(a * i.height), x = Math.round(l * i.width);
      c.width = Math.max(1, Math.round(r * i.width) - x); c.height = Math.max(1, Math.round(z * i.height) - y);
      c.getContext('2d')!.drawImage(i, -x, -y); ok(c.toDataURL('image/jpeg', .8)); }; i.onerror = () => ok(u); i.src = u; });
  function libera(): void {
    for (const d of aperti.values()) void d.then(x => TestoPdf.chiudi(x));
    aperti.clear(); immagini.clear();
  }
  /** La fascia della figura con la didascalia `d` in immagine; se la fascia non si trova o con `intera`, la pagina intera. */
  async function conDida(lib: LibroRec, n: number, d: string, intera?: unknown): Promise<string | null> {
    const u = await immagine(lib, n); if (!u || intera) return u;
    const q = await pagina(lib, n), f = q && await fascia(await q.doc.getPage(q.n), d).catch(() => null);
    return f ? ritaglia(u, f) : u;
  }
  return { segmento, chiave, una, pagina, immagine, righe, fascia, ritaglia, conDida, libera };
})();
