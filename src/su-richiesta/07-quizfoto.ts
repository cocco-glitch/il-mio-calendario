// =====================================================================
// 07-quizfoto.ts — chunk quiz-foto.js. R5 «Foto della pagina nei quiz» (16/12/2026; scheda docs/scouting/2026-12-16-foto-nei-quiz.md,
// scelte dell'utente D1 ritaglio intorno alla frase citata, D2 niente riepilogo per ora, D4 quiz e sessioni, mai in Esame né prima
// della risposta). Dopo la risposta, sotto la spiegazione: la striscia della pagina del libro con le righe della citazione evidenziate
// (la figura ritagliata se la frase è la sua didascalia); un tocco apre la pagina intera nel lettore.
// Prove: feedback con spiegazione d = 0,49 contro 0,05 del solo giusto/sbagliato [A]; testo e immagine vicini g = 0,63 [A].
// Mai una pagina sbagliata: la foto compare solo se le parole della citazione si ritrovano sulla pagina (senza citazione, niente foto).
// Regole sulla lingua (radici di 6 lettere, parole funzione IT/EN) e sulla struttura di una pagina qualsiasi, nessuna su un libro.
// Test: test/quiz_foto.py, banco test/corpus/banco_foto.mjs
// =====================================================================
const QuizFoto = (() => {
  type Riga = { y: number; s: string; a: number; z: number; h: number };
  /** Parole funzione lunghe dell'italiano e dell'inglese e parole della forma della domanda: non dicono dove sta il fatto. */
  const VUOTE = new Set(('della delle dello degli nella nelle negli sulla sulle dalla dalle questo questa questi queste quello quella quale quali quando perche '
    + 'anche molto tutti tutte sempre ancora essere which there their these those about where would could should other being between because while after '
    + 'before under corretta risposta opzione option answer correct pagina page').split(' ').map(w => w.slice(0, 6)));
  const radici = (s: string) => new Set(((s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().match(/\p{L}{5,}/gu) || [])
    .map(w => w.slice(0, 6)).filter(w => !VUOTE.has(w)));
  /** Le parole da cercare: quelle della frase citata, che è testo del libro. Senza citazione niente foto: le parole di domanda e risposta
   *  da sole indicavano la pagina sbagliata fino al 30% delle volte sui libri italiani (banco del 16/12). */
  function chiavi(d: DomB): { k: Set<string>; bi: Set<string> } | null {
    const t = (d.cit || []).map(x => x.t).join(' '), k = radici(t);
    return k.size >= 3 ? { k, bi: coppie(t) } : null;
  }
  /** Coppie di parole consecutive (a capo con trattino ricucito): la citazione è testo letterale del libro, una pagina diversa con
   *  lo stesso lessico ne ha poche (banco: falsi positivi sulla pagina ±9 dal 5,6% senza questo controllo). */
  function coppie(s: string): Set<string> {
    const w = (s || '').replace(/(\p{L})-\s+(\p{L})/gu, '$1$2').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().match(/[\p{L}\p{N}]{2,}/gu) || [];
    return new Set(w.slice(1).map((x, i) => w[i] + ' ' + x));
  }
  /** Righe della pagina + parole della citazione → la parte da mostrare [a, z] in altezza e [l, dx] in larghezza (frazioni) con i
   *  pezzi da evidenziare [alto, basso, sinistra, destra], o null se sulla pagina non ci sono il 60% delle parole e metà delle coppie di parole (almeno 3). */
  function punta(ls: Riga[], W: number, H: number, k: Set<string>, bi: Set<string>): { a: number; z: number; l: number; dx: number; ev: number[][]; r: Riga } | null {
    if (!k.size || !ls.length) return null;
    const conta = (w: Set<string>, q = k) => { let n = 0; q.forEach(x => { if (w.has(x)) n++; }); return n; }, tutto = ls.map(r => r.s).join(' ');
    const n = conta(radici(tutto));
    if (n < 3 || n / k.size < .6 || conta(coppie(tutto), bi) < .5 * bi.size) return null;
    const pr = ls.map(r => conta(radici(r.s)));
    // finestra di righe consecutive alta al più il 22% della pagina con più parole trovate
    let best = 0, ia = 0, iz = 0;
    for (let i = 0; i < ls.length; i++) for (let j = i, s = 0; j < ls.length && ls[j].y - ls[i].y <= .22 * H; j++) { s += pr[j]; if (s > best) { best = s; ia = i; iz = j; } }
    while (ia < iz && !pr[ia]) ia++;   // i bordi senza parole trovate restano fuori: la frase sta al centro della striscia
    while (iz > ia && !pr[iz]) iz--;
    const dentro = ls.slice(ia, iz + 1), pd = pr.slice(ia, iz + 1), max = Math.max(...pd), soglia = Math.max(1, Math.ceil(max / 2));
    const ev = dentro.filter((_, i) => pd[i] >= soglia).map(r => [(r.y - r.h - 1) / H, (r.y + 2) / H, Math.max(0, r.a - 3) / W, Math.min(W, r.z + 3) / W]);
    let a = (dentro[0].y - dentro[0].h - 8) / H, z = (dentro[dentro.length - 1].y + 8) / H;
    if (z - a < .14) { const c = (a + z) / 2; a = c - .07; z = c + .07; }
    // in orizzontale il blocco di testo della finestra (la colonna, a due colonne): a 360 px la frase si legge più grande
    const al = Math.min(...dentro.map(r => r.a)), az = Math.max(...dentro.map(r => r.z));
    return { a: Math.max(0, a), z: Math.min(1, z), l: Math.max(0, (al - 8) / W), dx: Math.min(1, (az + 8) / W), ev, r: dentro[pd.indexOf(max)] };
  }
  /** Il libro della domanda: dal PDF delle fonti del quiz creato, dal nome del file citato, o dal nome del libro. */
  function libroDi(d: DomB): { lib: LibroRec; f?: PdfLibro } | null {
    const q = typeof ArchivioQuiz !== 'undefined' ? ArchivioQuiz.quiz(d.sk) : null, ids = (q && q.fonti || []).map(f => f.id), r = d.sourceRef || {};
    const libri = Stato.tutti<LibroRec>('libro').filter(l => !l.deleted && l.pdf && l.pdf.length);
    const di = libri.flatMap(lib => { const f = lib.pdf.find(f => !!f.id && (ids.includes(f.id) || f.id === r.file) || !!r.file && f.nome === r.file); return f ? [{ lib, f }] : []; });
    // 25/12: due libri con lo stesso titolo o lo stesso nome di file: decide la versione del PDF; se non basta, nessuna foto invece di quella dell'altro
    if (di.length) return (di.length > 1 && r.versione ? di.find(x => x.f.versione === r.versione) : di[0]) || null;
    const nome = (r.libro || '').trim().toLowerCase(), ls = nome ? libri.filter(x => x.id === r.libro || x.nome?.trim().toLowerCase() === nome || x.pdf.some(p => p.id === r.libro)) : [];
    return ls.length === 1 ? { lib: ls[0] } : null;
  }
  /** Il numero di pagina di un riferimento: «cx-07f0, p. 2» → 2, «pp. 12–14» → 12, «119» → 119, «Pagina 12» → 12. */
  function numero(e: string): number {
    const m = /\bpp?\.?\s*(\d+)/i.exec(e) || /(\d+)\s*$/.exec(e) || /(\d+)/.exec(e); return m ? parseInt(m[1], 10) : 0;
  }
  /** Pagine del libro intero da provare, con il numero da mostrare: quelle delle citazioni e di sourceRef, dentro il PDF della fonte,
   *  nel libro intero e, con la corrispondenza delle pagine, come pagina stampata; poi la pagina dopo e quella prima. Al più 5. */
  function candidate(d: DomB, lib: LibroRec, f?: PdfLibro): Array<[number, string]> {
    const out: Array<[number, string]> = [], visti = new Set<number>(), su = (n: number | null | undefined, e: string) => { if (n && n > 0 && !visti.has(n)) { visti.add(n); out.push([n, e]); } };
    for (const e of [...(d.cit || []).map(c => c.f), d.sourceRef && d.sourceRef.pagina]) {
      const n = numero(String(e || '')); if (!(n > 0)) continue;
      const et = String(n);
      if (f) su(((inFila(lib).pdf.find(x => x.id === f.id) || f).segmentoDa || 1) - 1 + n, et);
      su(n, et);
      if (lib.mappa && lib.mappa.tratti && lib.mappa.tratti.length && typeof MappaPagine !== 'undefined') su(MappaPagine.aPdf(lib.mappa, et), et);
    }
    // la pagina prima e dopo della prima citata: le citazioni a cavallo di due pagine (banco: 608 → 609); la verifica resta la stessa
    const [p0, e0] = out[0] || [0, ''];
    if (p0) { su(p0 + 1, String(numero(e0) + 1)); su(p0 - 1, String(numero(e0) - 1)); }
    return out.slice(0, 5);
  }
  const chunk = (n: string, ok: () => boolean) => caricaChunk(n, ok).then(() => true, () => false);
  /** Allineamento 1 (16/12, D2): registro d'uso R6a, solo aperture e mai testo: «foto» mostrata (una volta per domanda), «foto-apri»
   *  toccata (il tempo sulla pagina lo conta già il lettore, «let»). Serve a decidere il riepilogo «Pagine da rivedere». */
  const uso = (s: string, k: string) => void chunk('uso.js', () => typeof Uso !== 'undefined').then(ok => { if (ok) Uso.a(s, k, undefined, () => null); });
  /** Allineamento 2 della 153 (17/12): la citazione è la didascalia `dida` della pagina n (stampata `et`): la figura ritagliata con la didascalia
   *  intera; il tocco la apre grande, «Apri nel libro» chiama `apri`. null se la figura non si trova. */
  async function figura(lib: LibroRec, n: number, et: string, dida: string, apri: (el: Element) => void): Promise<HTMLElement | null> {
    await chunk('figure-libro.js', () => typeof FigureLibro !== 'undefined'); if (typeof FigureLibro === 'undefined') return null;
    const k = dida.replace(/\s+/g, '').slice(0, 12), f = (await FigureLibro.diPagina(lib, n))?.find(x => x.dida.replace(/\s+/g, '').startsWith(k)), u = f && await FigureLibro.ritaglio(lib, n, f); if (!u) return null;
    const b: HTMLElement = h('button.qz-pag-b', { type: 'button', 'aria-label': 'Mostra grande: ' + f.dida + ', pagina ' + et, onclick: () => FigureLibro.zoom(b, u, { dida: f.dida, s: et, apri: () => apri(b) }) },
      h('img', { src: u, alt: 'Pagina ' + et + ' del libro, la parte della figura' }));
    return h('figure.qz-pag', null, b, h('figcaption.tenue.piccolo', null, f.dida + ' · p. ' + et + ' · tocca per vederla grande'));
  }
  /** La foto della domanda, o null (libro o PDF assente, citazione non ritrovata). */
  async function foto(d: DomB): Promise<HTMLElement | null> {
    const x = libroDi(d), c = chiavi(d); if (!x || !c) return null;
    if (!await chunk('pagina-libro.js', () => typeof PaginaLibro !== 'undefined')) return null;
    for (const [n, et] of candidate(d, x.lib, x.f)) {
      const q = await PaginaLibro.pagina(x.lib, n).catch(() => null); if (!q) continue;
      const pg = await q.doc.getPage(q.n), { W, H, ls } = await PaginaLibro.righe(pg, true), p = punta(ls, W, H, c.k, c.bi);
      if (!p) continue;
      let ab: [number, number] = [p.a, p.z], lr: [number, number] = [p.l, p.dx], ev = p.ev;
      const dida = Locale.didascalia(p.r.s);
      // allineamento R5 3 (16/12): nel quiz con gli strumenti il pannello «Libro» prende la pagina (quiz-sessione.js, come «Apri pagina
      // citata»); senza pannello, o PDF senza versione, il lettore a tutto schermo
      const apri = (el: Element) => { uso('foto-apri', d.id); const sg = PaginaLibro.segmento(x.lib, n);
        if (sg && (!sg.f.versione || el.dispatchEvent(new CustomEvent('qz-pagina', { bubbles: true, cancelable: true,
          detail: { libro: x.lib.id, fonte: { libro: x.lib.nome, file: sg.f.nome, versione: sg.f.versione, pagina: String(n - sg.base), numerazione: 'pdf' } } })))) void chunk('lettore.js', () => typeof Lettore !== 'undefined').then(ok => { if (ok) void Lettore.apri(x.lib, sg.f, n - sg.base); }); };
      // prima la figura trovata sulla pagina, se no la fascia
      const fg = dida && await figura(x.lib, n, et, dida, apri);
      if (fg) return fg;
      if (dida) { const fa = await PaginaLibro.fascia(pg, dida); if (fa) { ab = [fa[0], Math.min(1, Math.max(fa[1], (p.r.y + 8) / H))]; lr = [0, 1]; ev = []; } }
      const u = await PaginaLibro.immagine(x.lib, n); if (!u) return null;
      const img = await PaginaLibro.ritaglia(u, ab, lr), alto = ab[1] - ab[0], largo = lr[1] - lr[0];
      return h('figure.qz-pag', null,
        h('button.qz-pag-b', { type: 'button', 'aria-label': 'Apri la pagina ' + et + ' del libro', onclick: (e: Event) => apri(e.currentTarget as Element) },
          h('img', { src: img, alt: 'Pagina ' + et + ' del libro, la parte ' + (dida ? 'della figura' : 'citata') }),
          ...ev.map(([a, z, sx, dx]) => h('span.qz-pag-ev', { 'aria-hidden': 'true', style: { top: ((a - ab[0]) / alto * 100).toFixed(1) + '%', height: ((z - a) / alto * 100).toFixed(1) + '%', left: ((sx - lr[0]) / largo * 100).toFixed(1) + '%', width: ((dx - sx) / largo * 100).toFixed(1) + '%' } }))),
        h('figcaption.tenue.piccolo', null, (dida ? dida + ' · ' : 'Dal libro · ') + 'p. ' + et + ' · tocca per la pagina'));
    }
    return null;
  }
  const fatte = new Map<string, Promise<HTMLElement | null>>();
  /** Dopo la risposta: la foto sopra i tasti di navigazione, solo se il disegno della domanda è ancora quello (ogni disegno rifà
   *  i nodi: un'altra domanda o un ridisegno la tolgono, e il ridisegno della stessa la rimette). Una ricerca per domanda, finché PDF e numeri di pagina del libro sono quelli. */
  function metti(app: HTMLElement, d: DomB): void {
    const cor = app.querySelector('.qz-cor');
    const x = libroDi(d), k = d.id + JSON.stringify(x && [x.lib.pdf, x.lib.mappa]);
    let p = fatte.get(k); if (!p) { fatte.set(k, p = foto(d).catch(e => { console.warn('[quiz-foto]', e); return null; })); void p.then(el => { if (el) uso('foto', d.id); else fatte.delete(k); }); }
    void p.then(el => {
      if (!el || !cor || !app.contains(cor) || app.querySelector('.qz-pag')) return;
      cor.append(el);
      if (typeof Aiuti !== 'undefined') Aiuti.uno('quizfoto');   // tutorial al primo uso (voce in ELENCO)
    });
  }
  return { metti, punta, radici, coppie, candidate, numero };
})();
