// 07-giudizioquiz.ts — 24/12: la risposta scritta di un completamento è giusta? Un posto solo, senza AI (chunk quiz-sessione.js, sempre caricato prima di un quiz).
// Numeri e unità li giudica Problemi.scritta (quiz-problemi.js, caricato se una chiave comincia con un numero).
// Regole sulla lingua e sulla forma, mai su una fonte. Test: test/quiz_voto_scritto.py e test/quiz_coppie.py.
const GiudizioQuiz = (() => {
  const SOPRA = '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻₀₁₂₃₄₅₆₇₈₉₊₋';
  /** L'articolo davanti non cambia la risposta, se dopo c'è uno spazio («an-aerobic» non è «aerobic»). Dalla chiave si toglie solo se minuscolo («La minore» è un nome); «a» solo se la domanda è in inglese e davanti a una parola (banda A; «a tipica» è «atipica» staccata). */
  const ART = (q: string, i = '') => RegExp("^(?:(?:il|lo|la|i|gli|le|un|uno|una|dei|degli|delle|the|an" + (/\b(the|is|of|are|an)\b/i.test(q) ? '|a(?= \\p{L}{2})' : '') + ") |(?:l|un)')(?=.)", i + 'u');
  /** Pedici, apici, accenti, spazi e trattini lunghi non contano (H₂O = H2O, −5 = -5); 10³ diventa 10^3, mai 103. L'apostrofo curvo (lo scrive l'iPad da solo) è un apostrofo;
   *  virgolette o parentesi attorno a tutta la risposta, il trattino fra due lettere e gli spazi attorno a = < > non contano; attorno a + e − solo se sono da tutti e due i lati, dopo un numero, una parentesi o una lettera sola (n - 1; non β - 1, che diventerebbe la sigla β1, né x - y, che diventerebbe x y). La barra di ≠ e ∉ resta, il «!» del fattoriale e le parentesi di (0,1) anche. */
  const piana = (s: string, art?: RegExp) => String(s).normalize('NFD').replace(/[\u0300-\u0334\u0339-\u036f]/g, '').replace(/[‐-―−]/g, '-').replace(/[´`ʼ‘’′]/g, "'").replace(/[“”«»*]/g, '"').replace(/μ/g, 'µ')
    .replace(/(^|[^A-Za-z\d])(\d+)(?=[⁰¹²³⁴-⁹⁻])/g, '$1$2^').replace(/[⁰¹²³⁴-⁻₀-₋]/g, c => '0123456789+-'[SOPRA.indexOf(c) % 12]).replace(/([\p{L})])\^(?=\d)/gu, '$1')
    .replace(/\s+/g, ' ').trim().replace(/>=/g, '≥').replace(/<=/g, '≤').replace(/ ?([/=<>≤≥]) ?/g, '$1').replace(/^([+-]) (?=\d)/, '$1').replace(/(?<=[\d)]) ([+-]) (?=[\p{L}\d(])|(?<=(?<!\p{L})[a-z]) (?:([+-]) (?=[\d(])|(\+) (?=\p{L}))/giu, '$1$2$3').replace(/(?:(?<=\p{L}{2}) ?!+|[ .;:])+$/u, '').replace(/, (?=\p{L}|[-+]?\d+\)$)/gu, ',').replace(/,/g, '.')
    .replace(/^(["']+) ?(.+?) ?\1$|^\((?![-+\d]+[.;][-+\d.; ]+\)$)([^()]+)\)$/, '$2$3').replace(/(\p{L}[aeiou])'(?= |$)/gu, '$1').replace(art || /^$/, '').replace(/(\p{L})-(?=\p{L})/gu, '$1 ');
  const GRECO: Record<string, string> = { α: 'alfa', β: 'beta', γ: 'gamma', δ: 'delta', ε: 'epsilon', λ: 'lambda', σ: 'sigma', τ: 'tau', χ: 'chi', ω: 'omega' };
  /** Dopo una funzione il trattino è sempre un meno (COS-60 non è COS60); dopo un'unità solo davanti a un esponente, 1–3 (kPa-1): PM-10, MG-63 e MIN-6 sono sigle. */
  const FUNZIONE = /^((a|arc)?(sin|sen|cos|tan|tg|cot|csc)h?|log|ln|exp)$/i, UNITA = /^([kmcdnp]?(m|g|pa|j|w|v|hz|mol|ev|cal)|min|sec|atm|bar|rad)$/i;
  /** La stessa risposta con le lettere greche a parole e senza il trattino fra una parola e un numero (IL-2, omega-3); mai dopo una lettera sola o una funzione (x-1, cos-1), né se comincia con un numero (5 MΩ): lì solo la lettera greca dopo un segno (1-α). */
  const forme = (s: string) => {
    const g = (t: string) => t.replace(/[α-ω]/g, c => GRECO[c] || c).replace(/alpha/gi, 'alfa');
    return NUMERO.test(s) ? [s, s.replace(/(?<=[-+(])([α-ω]|alpha)/g, g)] : [s, g(s), g(s.replace(/(\p{L}{5,}|[A-Z]{2,}|alfa|beta)[- ](?=(\d[\d.]*))/giu, (t, w, n) => FUNZIONE.test(w) || UNITA.test(w) && /^[1-3]$/.test(n) ? t : /.{5}|alfa|beta/i.test(w) || w === w.toUpperCase() ? w : t))];
  };
  /** Scritti tutti e due in alto o in basso, uno al contrario dell'altro: x² e x₂. «x2» da tastiera vale per tutti e due. */
  const posti = (s: string) => Array.from(s.matchAll(/(\^?)([\d⁰¹²³⁴-⁹₀-₉])/g), m => { const i = SOPRA.indexOf(m[2]); return m[1] || i >= 0 && i < 12 ? 1 : i < 0 ? 0 : -1; }), opposti = (x: string, y: string) => { const p = posti(y); return posti(x).some((n, i) => n * p[i] < 0); };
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
  /** «120/80» è una coppia, non una frazione: una frazione da giudicare come numero è già ridotta. «5!» non è 5. */
  const coppia = (r: string) => { const m = /^(\d+)\/(\d+)/.exec(piana(r)); let [a, b] = m ? [+m[1], +m[2]] : [1, 0]; while (b) [a, b] = [b, a % b]; return a > 1 || /!$/.test(piana(r)); };

  /** Una formula di lettere sole (n - k, 1-α, P(A), n/N): spazi attorno ai segni (per + e − da tutti e due i lati: «n -1» può essere n e −1) e lettere greche a parole non contano,
   *  le maiuscole sì (N è la popolazione, n il campione). Il meno è segnato con ~: `piana` lo leggerebbe come il trattino di GABA-A. '' = non è una formula. */
  const formula = (s: string) => {
    const t = piana(s.replace(/alpha/gi, 'alfa').replace(/(?<!\p{L})\p{L}{3,}/gu, w => Object.keys(GRECO).find(g => GRECO[g] === w) || w).replace(/\s*([/=()])\s*| ([-‐-―−+]) /g, '$1$2').replace(/(?<! )[-‐-―−](?! )/g, '~'));
    return /^(?!.*\p{L}\p{L})(?=.*\p{L})(?=.*[\p{L}\d)][~+/=(][\p{L}\d(~])[\p{L}\d.^()~+/=!]+$/u.test(t) ? t : '';
  };
  /** Un nome o un'unità, non una formula: tutto minuscolo vale (A-T, C=O, V/Q, N/m, B-12), se la stessa lettera non c'è in due forme (n/N) e non è la N della popolazione (N-3, N-K; N-H sì). */
  const nome = (y: string) => new Set(y).size === new Set(y.toLowerCase()).size && !/^N~[\dK]/.test(y) && /^(\p{Lu}[~=]\p{Lu}|\p{Lu}~([3-9]|\d\d)|[^~+=(]+)$/u.test(y);
  /** Le stesse lettere in una formula: true o false; null = decide il confronto normale. */
  const stesse = (val: string, r: string) => { const x = formula(val), y = formula(r); return x && x.toLowerCase() === y.toLowerCase() ? x === y || nome(y) && x === y.toLowerCase() : null; };

  /** true, false, oppure null: c'è un'unità che la domanda non chiede, quindi non si può giudicare (si chiede di toglierla, senza dire se il numero è giusto). */
  function giudica(val: string, d: Pick<DomB, 'a' | 'q'>, P?: typeof Problemi): boolean | null {
    const x = piana(val), chiavi = (d.a || []).filter(Boolean); if (!x) return false;
    const nudo = /^I /.test(x) ? x : piana(val, ART(d.q, 'i'));   // «I grado», «I banda»: I è un numero romano
    if (chiavi.some(r => { const y = piana(r); return !opposti(val, r) && ((stesse(val, r) ?? [[x, y], [nudo, y], [x, piana(r, ART(d.q))]].some(([x, y]) => forme(x).some(x => forme(y).some(y => x.toLowerCase() === y.toLowerCase() && !altraCosa(x, y) && (x === y || !NUMERO.test(y) || !!P && !altraUnita(x, y, P))))))); })) return true;
    if (!NUMERO.test(x) || /!$/.test(x)) return false;
    if (!P) return /^[+-]?[\d.]+ ?[a-z%°µ]/i.test(x) ? null : chiavi.some(r => +norma(r) === +x);   // quiz-problemi.js non è arrivato: un'unità non si può confrontare
    return P.scritta(val, chiavi.filter(r => numerica(r) && !coppia(r)), d.q);
  }
  /** Voto quando non si può più chiedere (tempo scaduto): la domanda non diceva l'unità, quindi conta il numero. */
  const giusta = (val: string, d: Pick<DomB, 'a' | 'q'>, P?: typeof Problemi): boolean => !!(giudica(val, d, P) ?? giudica(P ? val.slice(0, val.lastIndexOf(P.leggi(val)!.u)) : /^[^a-z%°µμ]*/i.exec(val)![0], d, P));
  /** La domanda dice già che questa risposta è sbagliata: è fra virgolette nella spiegazione dell'errore, oppure è fra le opzioni sbagliate. */
  const esclusa = (val: string, d: DomB): boolean => giusta(val, { q: d.q, a: (d.o || []).slice(1).concat([...[d.ew || [], d.erroreTipico || ''].flat().join(' ').matchAll(/[«“"]([^«»“”"]+)[»”"]/g)].map(m => m[1])) });
  /** Il simbolo (1–2 lettere: Mg, K) da ricordare con la maiuscola, se manca nella risposta. Non se lo spazio apre la frase: lì la maiuscola è della frase; «No» non è un simbolo. */
  const simbolo = (val: string, d: DomB): string => /(^|[.?!])\s*(…|\.{4})/.test(d.q) ? '' : (d.a || []).find(r => /^[A-Z][a-z]?$/.test(r) && (!r[1] || FORMULA.test(r)) && r.toLowerCase() === val.trim()) || '';
  return { norma, numerica, giudica, giusta, esclusa, stessaScritta, simbolo };
})();
