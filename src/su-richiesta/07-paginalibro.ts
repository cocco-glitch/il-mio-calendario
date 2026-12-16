// =====================================================================
// 07-paginalibro.ts — chunk pagina-libro.js (R5, 16/12/2026; scheda docs/scouting/2026-12-16-foto-nei-quiz.md).
// L'unica sorgente delle immagini di pagina di un libro della Biblioteca, per la lezione (figure) e per il quiz (foto dopo la
// risposta): la pagina n del libro intero nel suo PDF (copia locale; in Claude il pezzo su Drive, PdfPezzi), il JPEG della pagina
// (immagineLettore), le righe con la loro posizione, la fascia della figura e il ritaglio. Uscito da lezione.js e lezione-voce.js.
// =====================================================================
const PaginaLibro = (() => {
  type DocPdf = Awaited<ReturnType<typeof TestoPdf.apri>>;
  type PaginaFig = PaginaTestoPdf & { getViewport(o: { scale: number }): { width: number; height: number } };
  /** Una riga del testo della pagina: y dall'alto, da a a z in orizzontale, h altezza (unità della pagina). */
  type Riga = { y: number; s: string; a: number; z: number; h: number };
  const aperti = new Map<string, Promise<DocPdf | null>>(), immagini = new Map<string, Promise<string | null>>();
  /** Il PDF che contiene la pagina n del libro (con i segmenti, il primo che parte prima di n) e la sua prima pagina meno uno. */
  const segmento = (lib: LibroRec, n: number) => pdfDiPagina(lib, n);   // allineamento R5 2: la conversione unica di app.js
  /** Pagina n del libro → documento aperto e pagina dentro il suo PDF. Prima la copia locale, in Claude anche il pezzo su Drive. */
  async function pagina(lib: LibroRec, n: number): Promise<{ doc: DocPdf; n: number } | null> {
    const sg = segmento(lib, n); if (!sg) return null;
    const id = sg.f.id || sg.f.nome; let d = aperti.get(id);
    if (!d) aperti.set(id, d = PdfCache.prendi(id, undefined, id.startsWith('locale-') ? sg.f.versione || id.slice(7) : undefined, true).then(x => TestoPdf.apri(x), () => null));
    const x = await d;
    if (x && n - sg.base <= x.numPages) return { doc: x, n: n - sg.base };
    // allineamento 1 del PDF in pezzi (16/12): nell'artefatto, senza il PDF intero, la pagina dal suo pezzo su Drive
    return IN_ARTEFATTO ? caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined').then(() => PdfPezzi.pagina(sg.f, n - sg.base)) : null;
  }
  /** JPEG della pagina (una volta per pagina); `soloFigure`: null se la pagina non ha una figura vera. `aperta`: il documento che il
   *  chiamante ha già aperto (il lettore, allineamento R5 4): stessa memoria, nessuna seconda copia del PDF. */
  function immagine(lib: LibroRec, n: number, soloFigure = false, aperta?: { doc: DocPdf; n: number }): Promise<string | null> {
    const k = lib.id + '|' + n + '|' + soloFigure; let p = immagini.get(k);
    if (!p) immagini.set(k, p = (aperta ? Promise.resolve(aperta) : pagina(lib, n)).then(async q => {
      if (!q) return null;
      await caricaChunk('mano-editor.js', () => typeof immagineLettore !== 'undefined');
      return immagineLettore(q.doc, q.n, soloFigure);
    }).catch(() => null));
    return p;
  }
  /** Righe della pagina dall'alto in basso (elementi di pdf.js con la stessa y, a passi di 3 unità), con larghezza e altezza della pagina.
   *  `colonne`: un vuoto orizzontale più largo di 2,5 altezze di riga apre un pezzo nuovo (libri a due colonne: il quiz evidenzia solo la
   *  colonna giusta); senza, la riga va da margine a margine (la regola delle figure conta le righe larghe). */
  async function righe(pg: PaginaFig, colonne = false): Promise<{ W: number; H: number; ls: Riga[] }> {
    const { width: W, height: H } = pg.getViewport({ scale: 1 }), m = new Map<string, Omit<Riga, 'y'>>();
    for (const it of (await TestoPdf.contenuto(pg)) as { str?: string; transform?: number[]; width?: number; height?: number }[]) {
      if (!it.str || !it.transform) continue;
      const y = Math.round(it.transform[5] / 3) * 3, x = it.transform[4];
      let c = 0; while (colonne && m.has(y + '|' + c) && x - m.get(y + '|' + c)!.z > 2.5 * (it.height || 8)) c++;
      const ky = y + '|' + c, r = m.get(ky) || { s: '', a: 1e9, z: 0, h: 0 };
      // gli spazi di pdf.js sono elementi a sé; fra due pezzi senza spazio, uno solo se c'è un vuoto (pdf.js spezza anche dentro le parole)
      if (!it.str.trim()) { if (r.s && !/\s$/.test(r.s)) r.s += ' '; continue; }
      r.s += (r.s && it.transform[4] - r.z > .2 * (it.height || 8) && !/\s$/.test(r.s) && !/^\s/.test(it.str) ? ' ' : '') + it.str;
      r.a = Math.min(r.a, it.transform[4]); r.z = Math.max(r.z, it.transform[4] + (it.width || 0)); r.h = Math.max(r.h, it.height || 0); m.set(ky, r);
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
  return { segmento, pagina, immagine, righe, fascia, ritaglia, libera };
})();
