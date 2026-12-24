// 07-paccoquiz.ts — 24/12 (spazio in app.js): le domande da esportare, in testo e in .imcpack; funzioni pure uscite identiche da 07-neuro.ts.
const PaccoQuiz = (() => {
  type FiltroExp = 'errori' | 'illusione' | 'bloom3' | 'tutti';
  /** stat: per id domanda → { esito, neuro } (dal record 'statq'). */
  function daEsportare<T extends { id: string }>(domande: T[], stat: Record<string, { esito?: boolean; n?: number; neuro?: SrsN } | undefined>, f: FiltroExp): T[] {
    return domande.filter(d => {
      const s = stat[d.id];
      if (f === 'errori') return !!s && !!s.n && s.esito === false;
      if (f === 'illusione') return !!s && !!s.neuro && !!s.neuro.tag && s.neuro.tag.includes('illusione_competenza');
      if (f === 'bloom3') return Neuro.bloom(d) >= 3;
      return true;
    });
  }
  /** Formato compatto per il ripasso esterno: «D: … / R: … / Perché: …». */
  function compatto(domande: any[]): string {
    return domande.map((d, i) => (i + 1) + '. ' + d.q.replace(/\s+/g, ' ') + '\n   R: ' + (d.t === 'mcq' ? d.o[0] : (d.show || (d.a || [''])[0])) + (Neuro.bloom(d) ? '  [Bloom ' + Neuro.bloom(d) + ']' : '')
      + ((d.spiegazione || (Array.isArray(d.e) ? d.e[d.e.length - 1] : d.e)) ? '\n   Perché: ' + String(d.spiegazione || (Array.isArray(d.e) ? d.e[d.e.length - 1] : d.e)).replace(/^[^:]{2,20}:\s*/, '').slice(0, 240) : '')).join('\n');
  }
  /** Pacchetto .imcpack-v1 con le sole domande (niente statistiche, SRS, chiavi o account: confidenceLog tolto). */
  function pacchetto(domande: any[], o: { titolo: string; archetipo: string; modalita: string; oggi: string }): any {
    const per: Record<string, any[]> = {};
    for (const d of domande) { const c: any = { ...d }; delete c.confidenceLog; delete c.mod; delete c.nuova; delete c.gen; (per[c.sk || 'senza-scheda'] = per[c.sk || 'senza-scheda'] || []).push(c); }
    return { formato: 'imcpack-v1', titolo: o.titolo, descrizione: 'Esportato da Il mio calendario (' + domande.length + ' domande)', archetipo: o.archetipo, livelloConsigliato: o.modalita, dataCreazione: o.oggi,
      programma: [{ codiceStep: 'export', titolo: o.titolo, sottostep: Object.keys(per).map(sk => ({ sk, titolo: sk })) }], domande: per, flashcard: [] };
  }
  return { daEsportare, compatto, pacchetto };
})();
