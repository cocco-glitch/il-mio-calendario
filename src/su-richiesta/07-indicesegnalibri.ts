// =====================================================================
// 07-indicesegnalibri.ts — 157 (18/12, utente «approvo»): indice di riserva dai segnalibri del PDF (chunk indice-segnalibri.js).
// Biblioteca.salvaIndice lo carica solo quando le pagine d'indice non danno argomenti (indice illeggibile o assente).
// Stessa regola dell'indice stampato (07-indicelibro.ts): si salvano gli argomenti, cioè le voci che non ne contengono altre,
// fino al 3° livello (più in basso vale l'antenato). Con due o più livelli, una voce di primo livello senza figli è apparato
// (copertina, prefazione, indice analitico) e resta fuori; così le rubriche ripetute in ogni capitolo e, se le voci sono
// per lo più numerate, quelle senza numero. Titoli come nel PDF, senza numeri inventati.
// Pagina: stampata se il libro ha la mappa (fuori dalla mappa = voce scartata), altrimenti quella del PDF.
// =====================================================================
const IndiceSegnalibri = (() => {
  type Nodo = { title?: string; dest?: unknown; items?: Nodo[] };
  /** Solo i metodi di pdf.js che servono qui. */
  type Doc = { getOutline(): Promise<Nodo[] | null>; getDestination(n: string): Promise<unknown[] | null>; getPageIndex(r: unknown): Promise<number> };
  /** Pagina (da 1) di una destinazione di pdf.js: nome, o array con il riferimento alla pagina (o il suo indice). */
  async function pagina(pdf: Doc, dest: unknown): Promise<number | null> {
    try {
      const d = typeof dest === 'string' ? await pdf.getDestination(dest) : dest, r = Array.isArray(d) ? d[0] : null;
      return r == null ? null : typeof r === 'number' ? r + 1 : (await pdf.getPageIndex(r)) + 1;
    } catch (_) { return null; }
  }
  async function leggi(pdf: Doc, mappa: MappaPag | null): Promise<VoceIndice[]> {
    let alb: Nodo[] | null = null;
    try { alb = await pdf.getOutline(); } catch (_) { return []; }
    if (!alb || !alb.length) return [];
    const livelli = alb.some(n => n.items && n.items.length), out: VoceIndice[] = [], m = mappa && mappa.tratti.length ? mappa : null;
    const visita = async (n: Nodo, d: number): Promise<void> => {
      const figli = d < 3 ? n.items || [] : [];
      if (figli.length) { for (const f of figli) await visita(f, d + 1); return; }
      const t = String(n.title || '').replace(/\s+/g, ' ').trim();
      if ((d === 1 && livelli) || !t || out.length >= 800) return;
      const p = await pagina(pdf, n.dest), s = p == null ? null : m ? MappaPagine.aStampata(m, p) : p;
      if (s != null) out.push({ capitolo: t, pagina: s });
    };
    for (const n of alb) await visita(n, 1);
    // apparato dei capitoli: un titolo identico 3+ volte (Summary, Key Terms, Riepilogo) è una rubrica, non un argomento;
    // se la maggioranza delle voci ha un numero, quelle senza numero sono apparato (come nell'indice stampato)
    const k = (v: VoceIndice) => v.capitolo.toLowerCase(), volte = new Map<string, number>();
    out.forEach(v => volte.set(k(v), (volte.get(k(v)) || 0) + 1));
    const num = (v: VoceIndice) => /^\d{1,3}(\.\d{1,3})*\.?\s/.test(v.capitolo), r = out.filter(v => volte.get(k(v))! < 3);
    return r.filter(num).length * 2 > r.length ? r.filter(num) : r;
  }
  /** R3 (20/12): senza mappa le pagine dei segnalibri sono pagine del PDF, e un PDF senza etichette ha solo i numeri del lettore:
   *  la mappa che va salvata con l'indice è «pagina del PDF = pagina», esatta, da 1 a N. */
  const paginePdf = (N: number): MappaPag => ({ fonte: 'auto-etichette', tratti: [{ pdfDa: 1, pdfA: N, stampDa: 1 }], affidabilita: 'esatta' });
  return { leggi, paginePdf };
})();
