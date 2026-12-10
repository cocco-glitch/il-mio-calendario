// 10/12 variante B «fatti ancorati» del motore quiz (esperimento A/B, proposta P1 dall'analisi di Gizmo). Chunk quiz-fatti.js, caricato dal cervello
// (07-cervelloquiz.ts) solo con localStorage imc-quiz-variante = 'fatti'. Prima i fatti atomici, ognuno legato a una frase numerata delle FONTI; poi una
// multipla per fatto, scritta leggendo solo il fatto e il suo contesto. Universale: struttura del testo (frasi numerate), nessuna parola di una materia.
// Test: test/quiz_fatti.py.
const FattiQuiz = (() => {
  const REGOLA = 'Ogni domanda mette alla prova UN fatto dei FATTI, uno per fatto nello stesso ordine: "fi" = il numero del fatto ([F2] → 2). La risposta corretta è vera per quel fatto; '
    + 'usa il contesto del fatto per distrattori plausibili e per i passaggi, con la pagina del fatto «(p. 12)». Le FONTI qui sono i FATTI con il loro contesto: niente informazioni che non ci sono.';
  interface Fatto { s: number; f: string; k: string }
  function msg(o: { argomento: string; materia: string }, numerato: string, n: number, gia: string[]): { role: string; content: string }[] {
    return [{ role: 'system', content: 'Sei un docente esperto di ' + o.materia + '. Dalle FONTI estrai fatti atomici per un quiz. Regole obbligatorie:\n- '
      + ['ogni fatto è UNA informazione verificabile affermata da una frase numerata ⟨n⟩ delle FONTI: "s" = quel numero',
        '"f" = il fatto in italiano, vero in sé, al massimo 25 parole, senza rimandi a testo, capitolo, sezione, figura, tabella o esercizio',
        '"k" = il termine chiave (1-3 parole) che la domanda metterà alla prova',
        'mai obiettivi della sezione, domande d\'esercizio, didascalie, né un valore di un esempio presentato come regola generale',
        'fatti tutti diversi tra loro e da quelli delle domande già presenti, distribuiti su TUTTO il testo, dall\'inizio alla fine'].join('\n- ')
      + '\nRispondi SOLO con JSON valido: {"fatti":[{"s":12,"f":"…","k":"…"}]}.' },
      { role: 'user', content: 'ARGOMENTO: ' + o.argomento + '\nEstrai ' + n + ' fatti.' + (gia.length ? '\n\nDOMANDE GIÀ PRESENTI (non ripeterne i fatti):\n- ' + gia.join('\n- ') : '') + '\n\nFONTI:\n' + numerato }];
  }
  const SCHEMA = { type: 'object', required: ['fatti'], properties: { fatti: { type: 'array', items: { type: 'object', required: ['s', 'f'], properties: { s: { type: 'integer' }, f: { type: 'string' }, k: { type: 'string' } } } } } };
  /** Locale, 0 token: solo fatti con una frase vera, una volta per frase; poi n fatti sparsi su tutto il testo (posizioni equidistanti nell'ordine del testo). */
  function scegli(grezzi: unknown, frasi: string[], n: number): Fatto[] {
    const visti = new Set<number>(), tutti: Fatto[] = [];
    for (const x of Array.isArray(grezzi) ? grezzi : []) {
      const s = typeof x?.s === 'number' ? x.s : typeof x?.s === 'string' ? +x.s.replace(/\D/g, '') : NaN, f = typeof x?.f === 'string' ? x.f.trim() : '';
      if (!frasi[s] || !f || visti.has(s)) continue;
      visti.add(s); tutti.push({ s, f, k: typeof x.k === 'string' ? x.k.trim() : '' });
    }
    tutti.sort((a, b) => a.s - b.s);
    if (tutti.length <= n) return tutti;
    return Array.from({ length: n }, (_, j) => tutti[n === 1 ? 0 : Math.round(j * (tutti.length - 1) / (n - 1))]);
  }
  /** Il blocco FATTI della seconda chiamata: fatto, frase della fonte con la pagina e la frase prima e dopo come contesto. */
  function blocco(fatti: Fatto[], { frasi, pag }: { frasi: string[]; pag: string[] }): string {
    return fatti.map((x, i) => '[F' + (i + 1) + '] ' + x.f + (x.k ? ' (chiave: ' + x.k + ')' : '') + '\n  frase: «' + frasi[x.s] + '»' + (pag[x.s] ? ' [' + pag[x.s] + ']' : '')
      + '\n  contesto: ' + [frasi[x.s - 1], frasi[x.s + 1]].filter(Boolean).join(' … ')).join('\n');
  }
  /** Prima chiamata e scelta locale; null senza fatti validi (il lotto segue il percorso di sempre, ⭐ scarto minimo). */
  async function prepara(chiedi: (m: { role: string; content: string }[], o: object) => Promise<{ j?: { fatti?: unknown }; modello: string }>, o: { argomento: string; materia: string },
    num: { testo: string; frasi: string[]; pag: string[] }, n: number, gia: string[], modello: (m: string) => void): Promise<{ fatti: Fatto[]; testo: string } | null> {
    const r = await chiedi(msg(o, num.testo, n * 2, gia), { temp: .3, schema: SCHEMA }); modello(r.modello);
    const fatti = scegli(r.j?.fatti, num.frasi, n);
    return fatti.length ? { fatti, testo: blocco(fatti, num) } : null;
  }
  /** Le regole della scrittura senza quella delle citazioni (le mette l'app) e senza la distribuzione sul testo (già nei fatti), più la regola dei fatti. */
  const regole = (tutte: string[]): string[] => tutte.filter(r => !/^"cit" =|^Distribuisci/.test(r)).concat(REGOLA);
  /** Lo schema della scrittura con «fi» (numero del fatto) al posto di «cit». */
  function schema(base: object): object {
    const x = JSON.parse(JSON.stringify(base)), it = x.properties.domande.items;
    delete it.properties.cit; it.properties.fi = { type: 'integer' }; it.required = it.required.map((k: string) => k === 'cit' ? 'fi' : k);
    return x;
  }
  /** Il numero di frase della domanda i: dal suo «fi» se valido, altrimenti il fatto nello stesso posto. */
  function s(fatti: { s: number }[], d: { fi?: unknown }, i: number): number {
    const fi = d.fi; delete d.fi;
    return fatti[Number.isInteger(fi) && (fi as number) >= 1 && (fi as number) <= fatti.length ? (fi as number) - 1 : Math.min(i, fatti.length - 1)].s;
  }
  return { prepara, regole, schema, s };
})();
