// 07-brani.ts — 24/12/2026 (N53, pezzo 2, ok dell'utente; chunk testo-wind.js): «Chiedi a Wind» risponde anche dalle altre fonti della Biblioteca che parlano dello
// stesso argomento del piano (07-legami.ts). Al più 2 brani, 900 caratteri l'uno, e solo se tengono almeno metà delle parole della domanda: se no la richiesta è quella di prima.
// Un brano è una pagina come le altre (stesse prove, stessi controlli) con un numero che nessun libro ha; alla fine diventa «[Dispensa di istologia, p. 12]».
type PagFonte = { n: number; s: string; testo: string; /** come si legge nella risposta */ et: string; l: LibroRec; /** pagina stampata, o del PDF */ pag: string };
const Brani = (() => {
  /** Le pagine legate all'argomento della schermata (`ns` = pagine del libro della lezione), con quelle accanto. */
  async function vicine(q: string, ns: number[]): Promise<PagFonte[]> {
    const l = Stato.prendi<LibroRec>(q), out: PagFonte[] = []; if (!l) return out;
    await Promise.all([caricaChunk('legami.js', () => typeof Legami !== 'undefined'), caricaMotoreStudio(), caricaFontiStudio()]);
    for (const p of Legami.piani(l)) {
      const uu = p.unita.filter(u => { const x = fonteUnita(p, u); return x?.l.id === q && ns.some(n => n >= x.base + x.da && n <= x.base + x.a) });
      if (uu.length) for (const o of Stato.tutti<LibroRec>('libro')) {
        const r = o.id !== q && Legami.legame(p, o), pp = new Set(r && typeof r === 'object' ? uu.flatMap(u => (r.u[u.uid] || []).flatMap(n => [n - 1, n, n + 1])) : []); if (!pp.size) continue;
        const t = await Legami.testo(o, true, false); if (typeof t === 'string') continue;
        for (const x of t) if (pp.has(x.n) && x.testo.trim().length > 50) { const n = 10001 + out.length, pag = String((o.mappa?.tratti.length ? MappaPagine.aStampata(o.mappa, x.n) : null) ?? x.n); out.push({ n, s: String(n), testo: x.testo, l: o, pag, et: '[' + o.nome.replace(/[[\]]/g, '') + ', p. ' + pag + ']' }); }
      }
    }
    return out;
  }
  /** Mai far aspettare la domanda più di 6 secondi: senza fonti la risposta viene dal libro, come prima. */
  const di = (q: string | undefined, ns: number[]): Promise<PagFonte[]> => q ? Promise.race([vicine(q, ns).catch(e => { console.warn('[Brani]', e); return []; }), new Promise<PagFonte[]>(r => setTimeout(() => r([]), 6e3))]) : Promise.resolve([]);
  const CITATA = /\[pp?\.\s*(1\d{4})\]/g;
  const usate = (t: string, f: PagFonte[]) => f.filter(x => [...t.matchAll(CITATA)].some(m => m[1] === x.s));
  const scrivi = (t: string, f: PagFonte[]) => t.replace(CITATA, (x, s: string) => f.find(y => y.s === s)?.et || x);
  /** Per la domanda dopo: senza titolo e pagina della fonte, i cui numeri non sono dati. */
  const nudo = (x: RispostaChiedi) => (x.fonti || []).reduce((t, f) => t.split(' ' + f.et).join(''), x.testo);
  /** «[Dispensa, p. 12]» diventa la linguetta che apre quella fonte. */
  function linguette(righe: HTMLElement[], f: PagFonte[]): HTMLElement[] {
    for (const r of righe) for (const x of f) for (let n: Node | null = r.firstChild; n; n = n.nextSibling) {
      const i = n instanceof Text ? n.data.indexOf(x.et) : -1; if (i < 0) continue;
      const b = (n as Text).splitText(i), dopo = b.splitText(x.et.length), l = h('button.linguetta', { type: 'button', 'aria-label': 'Apri ' + x.et.slice(1, -1), onclick: () => apriLibroA(x.l, x.pag) }, x.et.slice(1, -1));
      // il punto dopo la linguetta non va a capo da solo
      if (/^[.,;:!?)]/.test(dopo.data)) { b.replaceWith(h('span', null, l, dopo.data[0])); dopo.data = dopo.data.slice(1); } else b.replaceWith(l);
    }
    return righe;
  }
  return { di, usate, scrivi, nudo, linguette };
})();
