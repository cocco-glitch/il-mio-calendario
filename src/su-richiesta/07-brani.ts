// 07-brani.ts — 24/12/2026 (N53, pezzo 2, ok dell'utente; chunk testo-wind.js; la citazione la scrive 07-citafonte.ts): «Chiedi a Wind» risponde anche dalle altre fonti della Biblioteca che parlano dello
// stesso argomento del piano (07-legami.ts). Al più 2 brani, 900 caratteri l'uno, e solo se tengono almeno metà delle parole della domanda: se no la richiesta è quella di prima.
// Un brano è una pagina come le altre (stesse prove, stessi controlli) con un numero che nessun libro ha; alla fine diventa «[Dispensa di istologia, p. 12]».
type PagFonte = { n: number; s: string; testo: string; /** come si legge nella risposta */ et: string; l: LibroRec; /** pagina stampata, o del PDF */ pag: string };
const Brani = (() => {
  /** Le pagine legate all'argomento della schermata (`ns` = pagine del libro della lezione), con quelle accanto. */
  async function vicine(q: string, ns: number[]): Promise<PagFonte[]> {
    const l = Stato.prendi<LibroRec>(q), out: PagFonte[] = []; if (!l) return out;
    await Promise.all([caricaChunk('legami.js', () => typeof Legami !== 'undefined'), caricaFontiStudio()]);
    for (const p of Legami.piani(l)) {
      const uu = p.unita.filter(u => { const x = fonteUnita(p, u); return x?.l.id === q && ns.some(n => n >= x.base + x.da && n <= x.base + x.a) });
      if (uu.length) for (const o of Stato.tutti<LibroRec>('libro')) {
        const pp = CitaFonte.intorno(o.id !== q && Legami.legame(p, o), uu); if (!pp.size) continue;
        const t = await Legami.testo(o, true, false); if (typeof t === 'string') continue;
        for (const x of t) if (pp.has(x.n) && x.testo.trim().length > 50) out.push(CitaFonte.pagina(o, x.testo, String((o.mappa?.tratti.length ? MappaPagine.aStampata(o.mappa, x.n) : null) ?? x.n), 10001 + out.length));
      }
    }
    return out;
  }
  const di = (q: string | undefined, ns: number[]): Promise<PagFonte[]> => q ? CitaFonte.entro(vicine(q, ns)) : Promise.resolve([]);
  return { di };
})();
