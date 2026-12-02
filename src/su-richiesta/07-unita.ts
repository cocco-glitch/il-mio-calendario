// 07-unita.ts — A69: unità di misura e conversioni nel calcolo del quiz. Locale, deterministico, senza eval né AI.
// Sintassi: «<espressione> <unità> in <unità> =», per esempio «72 km/h in m/s =» o «v kJ in cal =».
// Unità composte con * · / ^ e prefissi SI; temperature °C/°F/K solo come conversione semplice.
const Unita = (() => {
  // Dimensioni: m, kg, s, A, K, mol.
  type Dim = [number, number, number, number, number, number];
  type U = { f: number; d: Dim; o?: number };
  const D = (m = 0, kg = 0, s = 0, A = 0, K = 0, mol = 0): Dim => [m, kg, s, A, K, mol];
  const BASE: Record<string, U> = {
    m: { f: 1, d: D(1) }, g: { f: 1e-3, d: D(0, 1) }, t: { f: 1e3, d: D(0, 1) }, s: { f: 1, d: D(0, 0, 1) },
    min: { f: 60, d: D(0, 0, 1) }, h: { f: 3600, d: D(0, 0, 1) }, d: { f: 86400, d: D(0, 0, 1) },
    A: { f: 1, d: D(0, 0, 0, 1) }, K: { f: 1, d: D(0, 0, 0, 0, 1) }, mol: { f: 1, d: D(0, 0, 0, 0, 0, 1) },
    N: { f: 1, d: D(1, 1, -2) }, J: { f: 1, d: D(2, 1, -2) }, W: { f: 1, d: D(2, 1, -3) }, Pa: { f: 1, d: D(-1, 1, -2) },
    Hz: { f: 1, d: D(0, 0, -1) }, C: { f: 1, d: D(0, 0, 1, 1) }, V: { f: 1, d: D(2, 1, -3, -1) }, 'Ω': { f: 1, d: D(2, 1, -3, -2) },
    ohm: { f: 1, d: D(2, 1, -3, -2) }, L: { f: 1e-3, d: D(3) }, l: { f: 1e-3, d: D(3) }, bar: { f: 1e5, d: D(-1, 1, -2) },
    atm: { f: 101325, d: D(-1, 1, -2) }, mmHg: { f: 133.322387415, d: D(-1, 1, -2) }, cal: { f: 4.184, d: D(2, 1, -2) },
    eV: { f: 1.602176634e-19, d: D(2, 1, -2) }, Wh: { f: 3600, d: D(2, 1, -2) },
    '°C': { f: 1, d: D(0, 0, 0, 0, 1), o: 273.15 }, '°F': { f: 5 / 9, d: D(0, 0, 0, 0, 1), o: 459.67 * 5 / 9 },
  };
  const PREF: Record<string, number> = { G: 1e9, M: 1e6, k: 1e3, h: 1e2, d: 1e-1, c: 1e-2, m: 1e-3, 'µ': 1e-6, u: 1e-6, n: 1e-9, p: 1e-12 };
  // Prefissi ammessi solo sulle unità SI (niente «kmin» o «katm»).
  const CON_PREF = new Set(['m', 'g', 's', 'A', 'K', 'mol', 'N', 'J', 'W', 'Pa', 'Hz', 'C', 'V', 'Ω', 'L', 'l', 'bar', 'cal', 'eV', 'Wh']);
  function semplice(nome: string): U {
    if (BASE[nome]) return BASE[nome];
    for (const p of Object.keys(PREF)) if (nome.startsWith(p) && CON_PREF.has(nome.slice(p.length))) {
      const b = BASE[nome.slice(p.length)]; return { f: b.f * PREF[p], d: b.d };
    }
    throw new Error('unità «' + nome + '» non riconosciuta');
  }
  /** Unità composta: km/h, m/s^2, kg*m/s², N·m, J/(mol*K) non ammesso (niente parentesi). */
  function leggi(testo: string): U {
    const s = testo.trim().replace(/²/g, '^2').replace(/³/g, '^3').replace(/[·∙×]/g, '*').replace(/μ/g, 'µ');
    if (!s || /[()]/.test(s)) throw new Error('unità non capita');
    let f = 1, o: number | undefined; const d = D(); let segno = 1, n = 0;
    for (const pezzo of s.split(/([*/])/)) {
      if (pezzo === '*') { segno = 1; continue; } if (pezzo === '/') { segno = -1; continue; }
      const m = /^(°?[A-Za-zµΩ]+)(?:\^(-?\d+))?$/.exec(pezzo.trim()); if (!m) throw new Error('unità «' + pezzo + '» non capita');
      const u = semplice(m[1]), e = segno * (m[2] ? +m[2] : 1); n++;
      if (u.o !== undefined) { if (s !== m[1]) throw new Error('le temperature si convertono solo da sole'); o = u.o; }
      f *= Math.pow(u.f, e); for (let i = 0; i < 6; i++) d[i] += u.d[i] * e;
    }
    if (!n) throw new Error('unità non capita');
    return { f, d, o };
  }
  const uguali = (a: Dim, b: Dim) => a.every((x, i) => x === b[i]);
  /** Converte un valore tra due unità; errore esplicito se le dimensioni non coincidono. */
  function converti(valore: number, da: string, a: string): number {
    const x = leggi(da), y = leggi(a);
    if (!uguali(x.d, y.d)) throw new Error('unità non compatibili: ' + da + ' e ' + a);
    if (x.o !== undefined || y.o !== undefined) return (valore * x.f + (x.o || 0) - (y.o || 0)) / y.f;
    return valore * x.f / y.f;
  }
  const RIGA = /^(?:\s*[-*]\s*)?(?:[A-Za-zÀ-ÿ_][A-Za-zÀ-ÿ0-9_]*\s*=)?\s*(.+?)\s*(°?[A-Za-zµμΩ][A-Za-z0-9µμΩ°·∙×*/^²³]*)\s+(?:in|→|->)\s+(°?[A-Za-zµμΩ][A-Za-z0-9µμΩ°·∙×*/^²³]*)\s*=\s*$/;
  /** Riga corrente terminata da «=»: risultato con unità, errore spiegato, oppure null se non è una conversione. */
  function diagnosi(testo: string, cursore: number): { ris?: string; errore?: string } | null {
    const ini = testo.lastIndexOf('\n', cursore - 1) + 1, m = RIGA.exec(testo.slice(ini, cursore));
    if (!m) return null;
    try {
      const v = Calcolo.valuta(m[1], Calcolo.variabili(testo.slice(0, ini).split('\n')));
      return { ris: Calcolo.formatta(converti(v, m[2], m[3])) + ' ' + m[3].replace(/μ/g, 'µ') };
    } catch (e) { return { errore: (e as Error).message }; }
  }
  /** Suggerimento per la bolla: prima la conversione, poi il calcolo esistente. */
  const suggerisci = (testo: string, cursore: number): string | null => {
    const r = diagnosi(testo, cursore); return r ? r.ris || null : Calcolo.suggerisci(testo, cursore);
  };
  return { leggi, converti, diagnosi, suggerisci };
})();
