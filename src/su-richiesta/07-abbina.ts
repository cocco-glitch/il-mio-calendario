// 07-abbina.ts — 24/12/2026 (N53, pezzo 1; chunk motore-studio.js, accanto a IndicePagine): quali pagine di una fonte parlano di un argomento del piano. Modulo PURO, 0 token.
// L'argomento diventa un'impronta (titolo, concetti, le radici più tipiche delle sue pagine nel libro del piano) che si cerca nella fonte. Una pagina vale se ha abbastanza
// impronta, abbastanza concetti e se, cercata all'indietro nel libro del piano, ricade su quell'argomento. Regole sulla forma, nessuna parola di una materia.
// Soglie provate su 69 argomenti nuovi: 62% trovati, 0,4% falsi con una materia sbagliata (docs/scouting/2026-12-24-n53-pezzo0-protocollo.md).
const Abbina = (() => {
  type Arg = { uid: string; I: IndiceLibro; mie: Set<number>; m: Map<string, number>; R: Set<string> };
  let da = 0;
  /** Lavora a pezzi di 30 ms, poi lascia il passo allo schermo. */
  const respiro = (): unknown => performance.now() - da > 30 && new Promise(r => setTimeout(r)).then(() => { da = performance.now(); });
  const radici = (t: string[]) => new Set(t.flatMap(x => IndicePagine.parole(x)).map(w => IndicePagine.rad(Locale, w)));
  const idf = (I: IndiceLibro, r: string) => { const d = I.df.get(r) || 0; return Math.log(1 + (I.N - d + .5) / (d + .5)); };
  /** L'indice di IndicePagine, una pagina alla volta. */
  async function indice(pag: PaginaTestoIdx[]): Promise<IndiceLibro> {
    const I = IndicePagine.costruisci('', [], Locale); for (const p of pag) { await respiro(); IndicePagine.metti(I, p); } return I;
  }
  /** Le 24 radici più tipiche: frequenza smorzata × rarità nel libro; quelle del titolo valgono doppio. */
  const tipiche = (I: IndiceLibro, tf: Map<string, number>, T?: Set<string>) => new Map([...tf].filter(([r, f]) => r.length > 2 && !/^\d+$/.test(r) && (!T || f > 1 || T.has(r)))
    .map(([r, f]) => [r, (1 + Math.log(f)) * idf(I, r) * (T?.has(r) ? 2 : 1)] as [string, number]).sort((a, b) => b[1] - a[1]).slice(0, 24));
  /** `n` = le pagine dell'argomento nel libro del piano. */
  function argomento(I: IndiceLibro, u: Pick<UnitaAI, 'uid' | 'titolo' | 'concettiChiave'>, n: number[]): Arg {
    const tit = u.titolo.replace(/^(capitolo\s*)?[\d.\s]+/i, ''), tf = new Map<string, number>();
    for (const x of n) for (const [r, f] of I.per.get(x)?.tf || []) tf.set(r, (tf.get(r) || 0) + f);
    const R = radici([...new Set([tit, ...(u.concettiChiave || []).map(x => x.replace(/^[\d.\s]+/, ''))])].slice(0, 7)), m = tipiche(I, tf, radici([tit])), max = 1.5 * Math.max(0, ...m.values());
    for (const r of R) if (!/^\d+$/.test(r)) m.set(r, Math.max(m.get(r) || 0, max * Math.min(1, idf(I, r) / 6)));
    return { uid: u.uid, I, mie: new Set(n), m, R };
  }
  function cerca(I: IndiceLibro, m: Map<string, number>): { n: number; s: number; c: number }[] {
    const q = [...m].map(([r, w]) => [r, w, w * idf(I, r) * 2.2] as const), tot = q.reduce((a, x) => a + x[1], 0), out = [];
    for (const p of I.pagine) if (p.dup === undefined && !p.indiceAnalitico) {
      let s = 0, c = 0; for (const [r, w, k] of q) { const f = p.tf.get(r); if (f) { c += w; s += k * f / (f + 1.2 * (.25 + .75 * p.len / I.avgdl)); } }
      if (s) out.push({ n: p.n, s, c: c / tot });
    }
    return out;
  }
  /** Al più 4 pagine della fonte, dalla più vicina all'argomento. */
  async function trova(a: Arg, B: IndiceLibro): Promise<number[]> {
    const l = cerca(B, a.m), per = new Map(l.map(x => [x.n, x.s])), v = (x: { n: number; s: number }) => x.s + .35 * Math.max(per.get(x.n - 1) || 0, per.get(x.n + 1) || 0), out: number[] = [];
    for (const x of l.sort((p, q) => v(q) - v(p) || p.n - q.n).slice(0, 12)) {
      const tf = B.per.get(x.n)!.tf; if (out.length > 3 || x.c < .25 || [...a.R].filter(r => tf.has(r)).length < .4 * (a.R.size || 1)) continue;
      await respiro(); let mia = 0, max = 0; for (const y of cerca(a.I, tipiche(B, tf))) { max = Math.max(max, y.s); if (a.mie.has(y.n)) mia = Math.max(mia, y.s); }
      if (mia && mia >= .6 * max) out.push(x.n);
    }
    return out;
  }
  /** Italiano o inglese, dalle parole funzione che ogni pagina ha. */
  const lingua = (I: IndiceLibro) => { const n = (t: string) => t.split(' ').reduce((a, w) => a + (I.df.get(w) || 0), 0); return n('the and are for with') > n('che per non una con') ? 'en' : 'it'; };
  /** Il brano per Claude: la frase con più parole della domanda (radici `r`) e quelle accanto, di seguito, fino a `max` caratteri. Mai frasi lontane incollate. */
  function tratto(testo: string, r: string[], max = 900): string {
    const f = testo.replace(/(\p{Ll})-[ \t]*\n\s*(?=\p{Ll})/gu, '$1').split(/(?<=[.!?])\s+|\n+(?=\s*(?:[•▪*–-]|\p{Lu}))/u).map(x => x.replace(/\s+/g, ' ').trim()).filter(Boolean);
    const voti = f.map(x => { const R = IndicePagine.radici(Locale, x); return r.filter(y => R.has(y)).length; });
    let a = voti.indexOf(Math.max(...voti)), z = a, t = (f[a] || '').slice(0, max);
    for (let k = 0; k < 2;) { k = 0; if (z + 1 < f.length && t.length + f[z + 1].length < max) t += ' ' + f[++z]; else k++; if (a > 0 && t.length + f[a - 1].length < max) t = f[--a] + ' ' + t; else k++; }
    return t;
  }
  return { indice, argomento, trova, lingua, tratto, respiro };
})();
