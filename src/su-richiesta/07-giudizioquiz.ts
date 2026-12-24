// 07-giudizioquiz.ts — 24/12: la risposta scritta di un completamento è giusta? Un posto solo, senza AI (chunk quiz-sessione.js, sempre caricato prima di un quiz).
// Numeri e unità li giudica Problemi.scritta (quiz-problemi.js, caricato se una chiave comincia con un numero).
// Regole sulla lingua e sulla forma, mai su una fonte. Test: test/quiz_voto.py (gruppo B).
const GiudizioQuiz = (() => {
  const SOPRA = '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻₀₁₂₃₄₅₆₇₈₉₊₋';
  /** Pedici, apici, accenti, spazi e trattini lunghi non contano (H₂O = H2O, −5 = -5); 10³ diventa 10^3, mai 103. L'apostrofo curvo (lo scrive l'iPad da solo) è un apostrofo;
   *  virgolette o parentesi attorno a tutta la risposta, il trattino fra due lettere e gli spazi attorno a = < > non contano. */
  const piana = (s: string) => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[‐-―−]/g, '-').replace(/[´`ʼ‘’′]/g, "'").replace(/[“”«»*]/g, '"').replace(/μ/g, 'µ')
    .replace(/(^|[^A-Za-z\d])(\d+)(?=[⁰¹²³⁴-⁹⁻])/g, '$1$2^').replace(/[⁰¹²³⁴-⁻₀-₋]/g, c => '0123456789+-'[SOPRA.indexOf(c) % 12])
    .replace(/\s+/g, ' ').trim().replace(/ ?([/=<>≤≥]) ?/g, '$1').replace(/^([+-]) (?=\d)/, '$1').replace(/[ .;:!]+$/, '').replace(/,/g, '.')
    .replace(/^(["']+) ?(.+?) ?\1$|^\(([^()]+)\)$/, '$2$3').replace(/(\p{L})-(?=\p{L})/gu, '$1 ');
  /** L'articolo davanti non cambia la risposta. Dalla chiave si toglie solo se minuscolo («La minore» è un nome); «a» e «i» restano (banda A, banda I). */
  const ART = /^(?:(?:il|lo|la|gli|le|un|uno|una|the|an) |(?:l|un)')(?=.)/;
  const norma = (s: string) => piana(s).toLowerCase();
  const NUMERO = /^[+-]?\.?\d/, numerica = (r: string) => NUMERO.test(piana(r));
  // Le maiuscole non contano, tranne quando cambiano la cosa: due formule con elementi diversi (CO e Co) o due genotipi (Aa e aa). «co2» e «Atp» restano validi.
  const FORMULA = /^(?:(?:A[cglmrstu]|B[aehikr]?|C[adelmorsu]?|D[by]|E[rsu]|F[er]?|G[ade]|H[efgo]?|I[nr]?|Kr?|L[aiu]|M[gno]|N[abdeip]?|Os?|P[abdmortu]?|R[abehnu]|S[bceimnr]?|T[abcehilm]|U|V|W|Xe|Yb?|Z[nr])\d*|[()]\d*)+[+-]?$/, GENI = /^(?:([a-hj-wyz])\1)+$/i;
  // CU per Cu è maiuscolo e basta; CO, NO e HF invece esistono
  const altraCosa = (x: string, y: string) => x !== y && (GENI.test(x) || FORMULA.test(x) && FORMULA.test(y) && !(/^[A-Z][a-z]$/.test(y) && x === y.toUpperCase() && !/^(CO|NO|HF)$/.test(x)));
  /** Cambiano solo le maiuscole dopo un numero: sono due unità diverse (5 mg e 5 Mg, 5 M e 5 m)? Attaccato al numero e di un'altra grandezza è un nome (70S, 30s). */
  const altraUnita = (x: string, y: string, P: typeof Problemi) => {
    const [a, b] = [x, y].map(s => P.nota_((P.leggi(s)?.u || '').trim())), g = (q: typeof a) => String(q!.d); if (!a || !b) return false;
    return g(a) === g(b) ? a.f !== b.f || a.o !== b.o : /\d \D/.test(y);
  };
  /** L'unità della risposta è scritta come nella domanda, subito dopo lo spazio («…… mEq/l», «…… mg al giorno» ma non «…… kg · m/s»), oppure sono gradi detti a parole. */
  function stessaScritta(us: string, q: string, attesa: string): boolean {
    if (/^°/.test(attesa)) return ['', norma(attesa.slice(1))].includes(norma(us).replace(/^(°|gradi|degrees?) ?/, ''));
    const f = Problemi.nota_(us) ? piana : norma, u = f(us), dopo = f(q.split(/…+|\.{4,}/)[1] || ''), w = dopo.slice(u.length);   // m e M sono due unità
    return dopo.startsWith(u) && (!w || /^[ .,;:?!)]/.test(w) && !/^ ?[·*×^/]/.test(w) && !Problemi.nota_(w.trim().split(/[ .,;:?!)]/)[0]));
  }
  /** «120/80» è una coppia, non una frazione: una frazione da giudicare come numero è già ridotta. */
  const coppia = (r: string) => { const m = /^(\d+)\/(\d+)/.exec(piana(r)); let [a, b] = m ? [+m[1], +m[2]] : [1, 0]; while (b) [a, b] = [b, a % b]; return a > 1; };

  /** true, false, oppure null: c'è un'unità che la domanda non chiede, quindi non si può giudicare (si chiede di toglierla, senza dire se il numero è giusto). */
  function giudica(val: string, d: Pick<DomB, 'a' | 'q'>, P?: typeof Problemi): boolean | null {
    const x = piana(val), chiavi = (d.a || []).filter(Boolean); if (!x) return false;
    const nudo = x.replace(RegExp(ART, 'i'), '');
    if (chiavi.some(r => { const y = piana(r); return ([[x, y], [nudo, y], [x, y.replace(ART, '')]]).some(([x, y]) => x.toLowerCase() === y.toLowerCase() && !altraCosa(x, y) && (x === y || !P || !NUMERO.test(y) || !altraUnita(val, r, P))); })) return true;
    if (!NUMERO.test(x)) return false;
    if (!P) return /^[+-]?[\d.]+ ?[a-z%°µ]/i.test(x) ? null : chiavi.some(r => +norma(r) === +x);   // quiz-problemi.js non è arrivato: un'unità non si può confrontare
    return P.scritta(val, chiavi.filter(r => numerica(r) && !coppia(r)), d.q);
  }
  /** Voto quando non si può più chiedere (tempo scaduto): la domanda non diceva l'unità, quindi conta il numero. */
  const giusta = (val: string, d: Pick<DomB, 'a' | 'q'>, P?: typeof Problemi): boolean => !!(giudica(val, d, P) ?? giudica(P ? val.slice(0, val.lastIndexOf(P.leggi(val)!.u)) : /^[^a-z%°µμ]*/i.exec(val)![0], d, P));
  return { norma, numerica, giudica, giusta, stessaScritta };
})();
