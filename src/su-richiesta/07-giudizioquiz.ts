// 07-giudizioquiz.ts — 24/12: la risposta scritta di un completamento è giusta? Un posto solo, senza AI (chunk quiz-sessione.js, sempre caricato prima di un quiz).
// Numeri e unità li giudica Problemi.scritta (quiz-problemi.js, caricato se una chiave comincia con un numero).
// Regole sulla lingua e sulla forma, mai su una fonte. Test: test/quiz_voto.py (gruppo B).
const GiudizioQuiz = (() => {
  const SOPRA = '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻₀₁₂₃₄₅₆₇₈₉₊₋';
  /** Pedici, apici, accenti, spazi e trattini lunghi non contano (H₂O = H2O, −5 = -5); 10³ diventa 10^3, mai 103. */
  const piana = (s: string) => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[‐-―−]/g, '-').replace(/μ/g, 'µ')
    .replace(/(^|[^A-Za-z\d])(\d+)(?=[⁰¹²³⁴-⁹⁻])/g, '$1$2^').replace(/[⁰¹²³⁴-⁻₀-₋]/g, c => '0123456789+-'[SOPRA.indexOf(c) % 12])
    .replace(/\s+/g, ' ').trim().replace(/[.;:!]+$/, '').replace(/,/g, '.');
  const norma = (s: string) => piana(s).toLowerCase();
  const NUMERO = /^[+-]?\.?\d/, numerica = (r: string) => NUMERO.test(piana(r));
  // Le maiuscole non contano, tranne quando cambiano la cosa: due formule con elementi diversi (CO e Co) o due genotipi (Aa e aa). «co2» e «Atp» restano validi.
  const FORMULA = /^(?:(?:A[cglmrstu]|B[aehikr]?|C[adelmorsu]?|D[by]|E[rsu]|F[er]?|G[ade]|H[efgo]?|I[nr]?|Kr?|L[aiu]|M[gno]|N[abdeip]?|Os?|P[abdmortu]?|R[abehnu]|S[bceimnr]?|T[abcehilm]|U|V|W|Xe|Yb?|Z[nr])\d*|[()]\d*)+[+-]?$/, GENI = /^(?:([a-hj-wyz])\1)+$/i;
  const altraCosa = (x: string, y: string) => x !== y && (GENI.test(x) || FORMULA.test(x) && FORMULA.test(y));

  /** true, false, oppure null: c'è un'unità che la domanda non chiede, quindi non si può giudicare (si chiede di toglierla, senza dire se il numero è giusto). */
  function giudica(val: string, d: Pick<DomB, 'a' | 'q'>, P?: typeof Problemi): boolean | null {
    const x = piana(val), chiavi = (d.a || []).filter(Boolean); if (!x) return false;
    if (chiavi.some(r => { const y = piana(r); return x.toLowerCase() === y.toLowerCase() && !altraCosa(x, y) && (x === y || !P || !NUMERO.test(y)); })) return true;   // 5 mg e 5 Mg: decide l'unità
    if (!NUMERO.test(x)) return false;
    return P ? P.scritta(val, chiavi.filter(numerica), d.q) : chiavi.some(r => +norma(r) === +x);
  }
  /** Voto quando non si può più chiedere (tempo scaduto): la domanda non diceva l'unità, quindi conta il numero. */
  const giusta = (val: string, d: Pick<DomB, 'a' | 'q'>, P?: typeof Problemi): boolean => !!(giudica(val, d, P) ?? giudica(val.slice(0, val.lastIndexOf(P!.leggi(val)!.u)), d, P));
  return { norma, numerica, giudica, giusta };
})();
