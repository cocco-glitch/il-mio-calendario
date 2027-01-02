// 07-citafonte.ts — 24/12/2026 (N53, pezzo 2; chunk motore-studio.js): come si legge nella risposta di Wind una pagina presa da un'altra fonte (07-brani.ts la cerca).
// Sta qui perché non usa altri pezzi: la ricerca, che usa Legami e MappaPagine, è in testo-wind.js.
const CitaFonte = (() => {
  /** La riga in più nella richiesta a Claude, solo quando ci sono brani di altre fonti. */
  const REGOLA = 'Valgono anche «altre_fonti», brani di altre sue dispense: usale solo per ciò che le pagine del libro non dicono, con la loro «p». Se due fonti non concordano, dillo e cita entrambe.\n';
  const pagina = (l: LibroRec, testo: string, pag: string, n: number): PagFonte => ({ n, s: String(n), testo, l, pag, et: '[' + (l.nome || '').replace(/[[\]]/g, '') + ', p. ' + pag + ']' });
  /** Le unità del piano che spiegano queste pagine del libro della lezione. */
  const unita = (p: PkPianoAI, q: string, ns: number[]) => p.unita.filter(u => { const x = fonteUnita(p, u); return x?.l.id === q && ns.some(n => n >= x.base + x.da && n <= x.base + x.a); });
  /** Le pagine di un legame per queste unità, con quelle accanto. */
  const intorno = (r: LegameRec | string | false | undefined, uu: UnitaAI[]) => new Set(r && typeof r === 'object' ? uu.flatMap(u => (r.u[u.uid] || []).flatMap(n => [n - 1, n, n + 1])) : []);
  /** Mai far aspettare la domanda più di 6 secondi: senza fonti la risposta viene dal libro, come prima. */
  const entro = (p: Promise<PagFonte[]>): Promise<PagFonte[]> => Promise.race([p.catch(e => { console.warn('[Altre fonti]', e); return []; }), new Promise<PagFonte[]>(r => setTimeout(() => r([]), 6e3))]);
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
  return { REGOLA, pagina, unita, intorno, entro, usate, scrivi, nudo, linguette };
})();
