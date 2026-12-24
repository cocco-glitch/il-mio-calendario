// 07-problemi.ts — M3 (23/12): problemi con calcolo nel quiz (chunk quiz-problemi.js, con quiz-sessione.js per Unita). Restano domande «a risposta scritta»
// (t: 'fill') con in più `num`: dati, passaggi (formula e unità) e scarto accettato. L'AI scrive testo, dati e formule; il risultato lo calcola SOLO il codice
// (Calcolo e Unita, gli stessi della calcolatrice del quiz). Le formule si provano a 0 token per invarianza, senza sapere di che materia sono:
//  - cambiando la misura di metro, chilo, secondo… il risultato deve cambiare come la sua unità (analisi dimensionale fatta coi numeri);
//  - contando i °C da −273,15 o da 0 non deve cambiare niente (se cambia, serviva il kelvin o una differenza);
// Angoli: dentro il conto sono sempre in radianti (sin(ω·t) com'è nei libri); i ° li converte l'app, anche i 90, 180 e 360 scritti nelle formule.
// Il testo e i dati devono dire la stessa cosa, numero e unità; l'unità chiesta è quella del risultato.
// Le parole che non sono unità («€», «pazienti») contano come semplici etichette. Test: test/quiz_problemi.py.
const Problemi = (() => {
  interface Q { f: number; o: number; d: number[]; ign: string[] }
  const TOLL = .02, SU = '⁰¹²³⁴⁵⁶⁷⁸⁹', GIU = '₀₁₂₃₄₅₆₇₈₉';
  const alto = (n: string) => n.replace(/-/g, '⁻').replace(/\d/g, c => SU[+c]), basso = (s: string) => s.replace(/⁻/g, '-').replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹]/g, c => String(SU.indexOf(c)));
  // nomi per esteso, italiano e inglese; il prefisso (chilo-, milli-…) si stacca da solo
  const NOMI: [string, string][] = [['m', 'metr[oi]|met(?:er|re)s?'], ['s', 'second[oi]|seconds?|sec'], ['min', 'minut[oi]|minutes?'], ['h', 'or[ae]|hours?'], ['d', 'giorn[oi]|days?|die'], ['g', 'gramm[oi]|grams?'],
    ['L', 'litr[oi]|lit(?:er|re)s?'], ['°', 'grad[oi]|degrees?|deg'], ['rad', 'radiant[ei]|radians?'], ['mol', 'mol[ei]|moles?'], ['N', 'newtons?'], ['J', 'joules?'], ['W', 'watts?'], ['V', 'volts?'], ['A', 'amperes?|ampère'],
    ['Pa', 'pascal'], ['Hz', 'hertz'], ['K', 'kelvin'], ['%', 'per ?cento|percent']];
  const PRE: [string, string][] = [['k', '[ck]h?ilo'], ['c', 'centi'], ['m', 'milli'], ['µ', 'micro'], ['n', 'nano'], ['d', 'deci'], ['h', 'h?ecto|etto'], ['M', 'mega'], ['G', 'giga'], ['', '']];
  // unità derivate che la calcolatrice del quiz (Unita) non ha: scritte con quelle che ha
  const DERIVATE: Record<string, string> = { F: 'C/V', T: 'N/A/m', Wb: 'V*s', H: 'V*s/A', S: 'A/V', Bq: 'Hz', Gy: 'J/kg', Sv: 'J/kg', M: 'mol/L' }, PREFISSI: Record<string, number> = { G: 1e9, M: 1e6, k: 1e3, c: 1e-2, m: 1e-3, µ: 1e-6, u: 1e-6, n: 1e-9, p: 1e-12 };
  function dimmi(k: string): { f: number; d: number[]; o?: number } {
    if (k === '%') return { f: .01, d: [] }; if (k === '°') return { f: Math.PI / 180, d: [] }; if (k === 'rad') return { f: 1, d: [] };
    const p = DERIVATE[k] ? 1 : DERIVATE[k.slice(1)] && PREFISSI[k[0]]; if (!p) return Unita.leggi(k);
    const u = Unita.leggi(DERIVATE[k] || DERIVATE[k.slice(1)]); return { f: u.f * p, d: u.d };
  }
  function simbolo(x: string): string {
    for (const [p, a] of PRE) for (const [u, b] of NOMI) if (RegExp('^(?:' + a + ')(?:' + b + ')$', 'i').test(x)) return p + u;
    return x;
  }
  /** Unità come le scrive una persona: «metri al secondo quadrato», «km all'ora», «Nm», «mm Hg», «mcg», «cubic metres». */
  const aParole = (u: string) => u.replace(/per ?cento|percent/gi, '%').replace(/\bmm ?(?:di )?Hg\b/g, 'mmHg').replace(/\bmc(?=[gLl]\b)/g, 'µ').replace(/(?:°|grad[oi]|degrees?) ?(?:celsius|centigrad[oi])\b/gi, '°C').replace(/\bcc\b/g, 'cm^3').replace(/\bhrs?\b/g, 'h')
    .replace(/\b(square|cubic) (\S+)/gi, (_, a: string, x) => x + (/^s/i.test(a) ? '^2' : '^3')).replace(/(\S+) (?:al )?(?:quadr(?:[oi]|at[oi])|squared)\b/gi, '$1^2').replace(/(\S+) (?:al )?(?:cub[oi]|cubic[oi]|cubed)\b/gi, '$1^3')
    .replace(/ orari[oa]?\b/gi, '/h').replace(/ (?:al(?:lo|la)?|per|ogni|each|every) | all['’] ?/gi, '/').replace(/(?<![A-Za-zµ°])([kmµcd]?(?:N|Pa|V|A|W))(cm|mm|m|s|h|A)\b/g, '$1*$2');
  /** «m/s²», «m s^-2», «N·m», «J/(mol*K)», «chilometri/ora» → fattore verso le unità di base, dimensioni e parole che non sono unità. */
  function unita(u: string): Q {
    if (u.length > 40) throw new Error('unità troppo lunga');
    let s = basso(aParole(' ' + u).trim().replace(/^\//, '1/').replace(/([^\s\d*/^()⁰-⁹⁻])([⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+)/g, '$1^$2')).replace(/([A-Za-zµμΩ])(-?\d)/g, '$1^$2').replace(/\*\*/g, '^')
      .replace(/\s*[·∙×.*]\s*/g, '*').replace(/\s*([/^])\s*/g, '$1').replace(/\s+/g, '*').replace(/μ/g, 'µ').replace(/\^\+/g, '^').replace(/\*$/, '');
    s = s.replace(/\/\(([^()]*)\)/g, (_, x: string) => '/' + x.replace(/[*/]/g, c => c === '*' ? '/' : '*')).replace(/[()]/g, '');
    const q: Q = { f: 1, o: 0, d: [0, 0, 0, 0, 0, 0], ign: [] }; if (!s || s === '1') return q;
    let segno = 1; const pezzi = s.split(/([*/])/);
    for (const z of pezzi) {
      if (z === '*' || z === '/') { segno = z === '*' ? 1 : -1; continue; } if (z === '1') continue;
      const m = /^([^^\d-]+)(?:\^(-?\d+))?$/.exec(z); if (!m) throw new Error('unità «' + u + '» non capita');
      const e = segno * +(m[2] || 1); let x: { f: number; d: number[]; o?: number } | undefined;
      for (const k of [m[1], simbolo(m[1]), m[1].toLowerCase()]) { try { x = dimmi(k); break; } catch (_) { /* parola qualsiasi */ } }
      if (!x) { q.ign.push(m[1].toLowerCase()); continue; }
      q.f *= Math.pow(x.f, e); if (pezzi.length === 1 && e === 1) q.o = x.o || 0; else if (x.o) throw new Error('°C e °F dentro un’unità composta: usa K');
      x.d.forEach((y, i) => { q.d[i] += y * e; });
    }
    return q;
  }
  const fisica = (q: Q) => q.d.some(Boolean), stesse = (a: Q, b: Q) => a.d.every((x, i) => x === b.d[i]);

  // ---------- numeri ----------
  /** Cifre che si leggono: interi come sono, se no 4 cifre significative, con la virgola; molto grandi o piccoli ·10ⁿ. */
  function cifre(x: number): string {
    const a = Math.abs(x); if (!a) return '0'; if (Math.abs(x - Math.round(x)) < 1e-9 * a && a < 1e6) return String(Math.round(x));
    if (a >= 1e6 || a < 1e-3) { const [m, e] = x.toExponential(3).split('e'); return String(+m).replace('.', ',') + '·10' + alto(String(+e)); }
    return String(+x.toPrecision(4)).replace('.', ',');
  }
  const unit = (u: string) => u.trim().replace(/^1 ?\/ ?([^/]+)$/, (_, x: string) => x.replace(/[()]/g, '').split('*').map(z => /\^/.test(z) ? z.replace('^', '^-') : z + '^-1').join('*')).replace(/\^\(?(-?\d+)\)?/g, (_, n) => alto(n)).replace(/\s*\*\s*/g, '·'), misura = (v: number, u: string) => cifre(v) + (u.trim() ? (/^[°%]$/.test(u.trim()) ? '' : ' ') + unit(u) : '');
  /** Un numero scritto da una persona: «1.230» e «1,230» valgono sia 1,23 sia 1230 (italiano e inglese), «1.230,5» e «1 230» no. */
  function letture(s: string): number[] {
    s = s.replace(/[\s'’]/g, '').replace(/−/g, '-'); const v = s.lastIndexOf(','), p = s.lastIndexOf('.');
    if (v >= 0 && p >= 0) return [+(v > p ? s.replace(/\./g, '').replace(',', '.') : s.replace(/,/g, ''))];
    if ((s.match(/,/g) || []).length > 1) return [+s.replace(/,/g, '')];
    if ((s.match(/\./g) || []).length > 1) return [+s.replace(/\./g, '')];
    return /^[+-]?[1-9]\d{0,2}[.,]\d{3}$/.test(s) ? [+s.replace(',', '.'), +s.replace(/[.,]/, '')] : [+s.replace(',', '.')];
  }
  const NUM = /^([+\-−]? ?(?:\d(?:(?:[\d.,'’]| (?=\d{3}(?!\d)))*\d)?|[.,]\d+)) ?(?:[x×·*] ?10 ?(?:\^ ?\(?([+\-−]?\d+)\)?|([⁺⁻]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)|([+\-−]\d+))|e([+\-−]?\d+)(?![a-z]))? ?(?:\/ ?(\d+(?:[.,]\d+)?))? ?(.*)$/i;
  const PRIMA = /^(?:[^=≈]*[=≈])? ?(?:circa|all['’]incirca|ca\b\.?|about|around|roughly|approx(?:imately|\.)?|[~∼])? ?/i, DOPO = / ?(?:\b(?:circa|about|approx|ca)\b)?[ .;!]*$/i;
  function leggi(t: string): { v: number[]; u: string } | null {
    let val = ''; t = t.slice(0, 2000).replace(/\s+/g, ' ').trim().slice(0, 200).replace(PRIMA, '').replace(/^([+\-−]?) ?([€$£]) ?/, (_, s: string, c: string) => { val = c; return s; });   // spazi ridotti e testo corto: il tempo resta lineare
    const m = NUM.exec(t.replace(/^([+\-−]? ?)10 ?(?=\^|[⁻⁰¹²³⁴⁵⁶⁷⁸⁹])/, '$11*10')); if (!m) return null;
    const k = Math.pow(10, +basso((m[2] || m[3] || m[4] || m[5] || '0').replace(/−/g, '-').replace(/[⁺+]/g, ''))), den = m[6] ? letture(m[6])[0] : 1;
    const v = letture(m[1]).map(x => x * k / den).filter(isFinite); return v.length ? { v, u: m[7].replace(DOPO, '') || val } : null;
  }

  // ---------- completamento con una chiave numerica (24/12) ----------
  const IT = ' il lo la gli le un una di del della dei delle che per con nel nella è sono si da al alla ', EN = ' the an of to is are was were which what how with for by that has have ';
  /** «1.000»: mille in italiano, uno in inglese («1,000» al contrario). Nella chiave decide prima la forma gemella tra le accettate (1000, oppure 1,000); lingua incerta = vale solo scritta identica. */
  function valori(t: string, v: number[], l: number, chiavi: string[] = []): number[] {
    if (v.length < 2) return v;
    const [n, sep] = /\d+([.,])\d+/.exec(t)!, altro = sep === '.' ? ',' : '.';
    return chiavi.includes(n.replace(sep, '')) ? [v[1]] : chiavi.includes(n.replace(sep, altro)) ? [v[0]] : l ? [v[(sep === '.') === l > 0 ? 1 : 0]] : [];
  }
  const nota_ = (u: string) => { try { const q = unita(u); return u && !q.ign.length ? q : null; } catch (_) { return null; } };
  /** Unità chiesta attorno allo spazio da riempire: dopo («…… g») o prima («in g: ……»). Per le domande con «?» c'è `chiesta`. */
  function nelBuco(q: string): string {
    const [prima, dopo = ''] = q.split(/…+|\.{4,}/), x = /(?:^| )in ([^:;,?!]*?)(?: (?:è|vale|valgono|sono|is|are|equals))?[\s:=(]*$/i.exec(prima.slice(Math.max(0, prima.toLowerCase().lastIndexOf(' in '))));
    for (const t of [dopo.replace(/^[ (]*(?:d[ie] |of |in )?/i, ''), x?.[1] || '']) {
      const p = t.replace(/\(([^()]*)\)/g, (_, y: string) => '(' + y.replace(/ /g, '*') + ')').replace(/[.,;:?!)]+(?=\s|$)/g, ' ;').split(/\s+/), fine = p.indexOf(';');
      for (let n = Math.min(3, fine < 0 ? 3 : fine, p.length); n > 0; n--) { const u = p.slice(0, n).join(' '); if (nota_(u)) return u; }
    }
    return '';
  }
  /** Risposta a un completamento contro le chiavi numeriche; null = un'unità che la domanda non chiede: come `manca`, si chiede prima di giudicare. */
  function scritta(t: string, chiavi: string[], q: string): boolean | null {
    const r = leggi(t); if (!r) return false;
    const us = r.u.trim(); if (us && !/^[\p{L}°%€$£µΩ]/u.test(us)) return false;   // «5-6», «2^3», «5'-AAU-3'»: non è un numero con la sua unità
    const parole = ' ' + q.toLowerCase().split(/[^\p{L}\d]+/u).join(' ') + ' ', l = parole.split(' ').reduce((n, w) => n + (w && IT.includes(' ' + w + ' ') ? 1 : w && EN.includes(' ' + w + ' ') ? -1 : 0), 0);
    const sue = valori(t, r.v, l), fraz = /\d\s*\/\s*\d/, a = nota_(us), q0 = nelBuco(q) || chiesta(q)?.u || ''; let incerta = false;
    return chiavi.some(y => {
      const k = leggi(y); if (!k || fraz.test(t) && fraz.test(y)) return false;   // 2/4 per 1/2: può essere chiesta la forma ridotta
      const uk = k.u.trim(), attesa = uk || q0, b = nota_(attesa), suoi = valori(y, k.v, l, chiavi), pari = (f = 1, o = 0) => (r.v[1] && r.v[1] === k.v[1] ? suoi : sue).some(n => suoi.some(z => Math.abs(n * f + o - z) <= 1e-9 * Math.abs(z)));
      if (!us) { const c = nota_(q0); return (!uk || !!b && !!c && stesse(b, c) && b.f === c.f && b.o === c.o) && pari(); }
      if (attesa && us.toLowerCase() === attesa.toLowerCase() && !a) return pari();
      if (GiudizioQuiz.stessaScritta(us, q, attesa)) return pari();
      if (a && b && attesa) return stesse(a, b) && (fisica(a) || a.f === b.f) && pari(a.f / b.f, (a.o - b.o) / b.f);
      if (uk) return false;
      if (!a && parole.includes(' ' + us.toLowerCase() + ' ')) return pari();   // «206 ossa», se la domanda parla di ossa
      incerta = true; return false;
    }) || (incerta ? null : false);
  }

  // ---------- il conto ----------
  const GRECHE: Record<string, string> = { α: 'alpha', β: 'beta', γ: 'gamma', δ: 'delta', ε: 'epsilon', η: 'eta', θ: 'theta', κ: 'kappa', λ: 'lambda', µ: 'mu', μ: 'mu', ν: 'nu', ρ: 'rho', σ: 'sigma', τ: 'tau', φ: 'phi', χ: 'chi', ψ: 'psi', ω: 'omega', Γ: 'Gamma', Δ: 'Delta', Θ: 'Theta', Λ: 'Lambda', Π: 'Pi', Σ: 'Sigma', Φ: 'Phi', Ψ: 'Psi', Ω: 'Omega', ℓ: 'l' };
  /** Simboli scritti in modo che Calcolo li legga: greche per esteso, pedici come cifre. */
  const nome = (s: string) => s.replace(/[{}]/g, '').replace(/[₀₁₂₃₄₅₆₇₈₉]/g, c => String(GIU.indexOf(c))).replace(/[\u0391-\u03c9µℓ]/g, c => GRECHE[c] || c).replace(/×/g, '*').replace(/÷/g, '/').replace(/\blog_?10\b/g, 'log').replace(/\barc(?=(?:sin|cos|tan)\b)/g, 'a');
  const LET = 'A-Za-zÀ-ÖØ-öø-ÿ_', ID = RegExp('[' + LET + 'π][' + LET + '0-9]*', 'g'), SIMB = RegExp('^[' + LET + '][' + LET + '0-9]*$'), COST = /^(?:pi|π|e)$/;
  let rad_: typeof Calcolo.FUN;   // al primo conto: qui Calcolo può non esserci ancora
  const RAD = () => rad_ ||= { ...Calcolo.FUN, sin: Math.sin, sen: Math.sin, cos: Math.cos, tan: Math.tan, tg: Math.tan, asin: Math.asin, acos: Math.acos, atan: Math.atan, rad: x => x }, funz = (n: string) => Object.keys(RAD()).includes(n.toLowerCase());
  const unitaDi = (p: ProblemaN, n: string) => [...p.dati, ...p.passi].find(x => nome(x.n) === n)?.u, inGradi = (u = '') => { const q = unita(u); return !fisica(q) && Math.abs(q.f - Math.PI / 180) < 1e-9; };
  const TRIG = '\\b(?:sin|cos|tan|sen|tg)(?:\\^\\d+)? ?\\(', usa = (p: ProblemaN, f: string, c: (u?: string) => boolean) => (f.match(ID) || []).some(y => c(unitaDi(p, y)));
  /** La formula pronta per il conto. Dove entra o esce un angolo in °, i 45, 90, 180, 270, 360 (e i numeri sommati dentro seno, coseno, tangente) sono gradi: «θ/360·2πr», «180−α−β», «θ·π/180». */
  function pronta(p: ProblemaN, x: PassoN): string {
    const f = nome(x.f); if (!inGradi(x.u) && !usa(p, f, inGradi)) return f;
    const g = (s: string) => s.replace(/(?<![\w.,])(45|90|180|270|360)(?![\w.,]|\*gr_)/g, '($1*gr_)'), y = f.replace(RegExp('(' + TRIG + ')([^()]*)(?=\\))', 'g'), (_, a: string, b: string) => a + g(b.replace(/(^|[+-]) *(\d+(?:[.,]\d+)?) *(?=[+-]|$)/g, '$1($2*gr_)')));
    return inGradi(x.u) || usa(p, f.replace(RegExp(TRIG + '[^()]*\\)', 'g'), ''), inGradi) ? g(y) : y;   // «45·n·sin(θ)»: fuori dal seno quel 45 non è un angolo
  }
  /** Valore di ogni passaggio nella SUA unità. `lam` = quanto vale di più ogni grandezza (scala delle misure di base), `off` = °C dallo zero assoluto, `nudo` = numeri senza convertire. */
  function conto(p: ProblemaN, o: { lam?: (d: number[]) => number; off?: boolean; nudo?: boolean } = {}): number[] {
    const v: Record<string, number> = { gr_: Math.PI / 180 }, off = o.off !== false && !o.nudo ? 1 : 0, lam = o.lam || (() => 1), k = (q: Q) => o.nudo ? 1 : q.f;
    for (const x of p.dati) { const q = unita(x.u); v[nome(x.n)] = (x.v * k(q) + off * q.o) * lam(q.d); }
    return p.passi.map(x => { const q = unita(x.u), y = v[nome(x.n)] = Calcolo.valuta(pronta(p, x), v, RAD()); return (y / lam(q.d) - off * q.o) / k(q); });
  }
  const PEZZI = /[\p{L}_][\p{L}\p{N}_]*|\d+(?:[.,]\d+)?|\S/gu;
  /** Moltiplicazione sottintesa dopo «/»: «a/2b» si legge in due modi, [a/2*b, a/(2b)]. null = una lettura sola, com'è per «1/2 m v^2». */
  function doppia(f: string): [string, string] | null {
    const t = [...f.matchAll(PEZZI)].map(m => ({ s: m[0], i: m.index!, e: m.index! + m[0].length })), apre = (k: number) => !!t[k] && /^[\p{L}\d_(√]/u.test(t[k].s);
    const fatt = (k: number): number => {   // dove finisce il fattore che comincia in k
      const s = t[k]?.s; if (!s) return k; if (s === '-' || s === '+') return fatt(k + 1);
      if (s === '(') { let n = 0; do { n += t[k].s === '(' ? 1 : t[k].s === ')' ? -1 : 0; k++; } while (n && t[k]); } else k = s === '√' || funz(nome(s)) ? fatt(k + (t[k + 1]?.s === '^' ? 3 : 1)) : k + 1;
      return t[k]?.s === '^' ? fatt(k + 1) : k;
    };
    for (let k = 1; k < t.length; k++) {
      const j = fatt(k + 1); if (!/[/÷]/.test(t[k].s) || !apre(j)) continue;
      if (/^\d/.test(t[k - 1].s) && (k < 2 || /^[-+*(]$/.test(t[k - 2].s)) && /^\d/.test(t[k + 1].s) && j === k + 2 && (t[j].i > t[k + 1].e || t[j].s === '(')) continue;
      let z = j; while (apre(z)) z = fatt(z);
      return [f.slice(0, t[j].i) + '*' + f.slice(t[j].i), f.slice(0, t[k + 1].i) + '(' + f.slice(t[k + 1].i, t[z - 1].e) + ')' + f.slice(t[z - 1].e)];
    }
    return null;
  }
  const DUE = (f: string) => '«' + f + '» si legge in due modi: metti le parentesi';
  const SCALE = [1.7, 2.3, 1.3, 1.9, 2.9, 3.1], vicino = (a: number, b: number) => Math.abs(a - b) <= 1e-6 * Math.max(Math.abs(a), Math.abs(b), 1e-300);
  /** Difetti del problema, a 0 token; [] = dati, formule e unità stanno insieme. */
  function esamina(p: ProblemaN, q = ''): string[] {   // `q`: il testo, che può contenere un 100 vero
    if (!p || !Array.isArray(p.dati) || !Array.isArray(p.passi) || !p.dati.length || p.dati.length > 10 || !p.passi.length || p.passi.length > 6) return ['servono dati e 1-6 passaggi'];
    if (p.dati.some(x => !x || typeof x.v !== 'number' || !isFinite(x.v) || typeof x.n !== 'string' || typeof x.u !== 'string') || p.passi.some(x => !x || [x.n, x.f, x.u, x.t].some(y => typeof y !== 'string') || x.f.length > 120)) return ['dati scritti male'];
    const noti = new Set<string>();
    for (const x of [...p.dati, ...p.passi] as (DatoN & PassoN)[]) {
      const n = nome(x.n); if (!SIMB.test(n) || n === 'pi' || funz(n) || noti.has(n)) return ['il simbolo «' + x.n + '» non va bene o è ripetuto'];
      const m = x.f === undefined ? [] : (nome(x.f).match(ID) || []).filter(y => !noti.has(y) && !COST.test(y) && !funz(y)); if (m.length) return ['nella formula «' + x.f + '» manca il dato «' + m[0] + '»'];
      noti.add(n);
    }
    try {
      for (const x of p.passi) { if (doppia(x.f)) return [DUE(x.f)]; const f = nome(x.f); if (cento(p, x, q) !== x.f) return [CONV];
        const m = RegExp(TRIG + ' *([\\w.,]+) *\\)').exec(f); if (m && !inGradi(x.u) && !usa(p, f, inGradi) && (+m[1] || p.dati.some(d => nome(d.n) === m[1] && !d.u.trim()))) return ['l’angolo «' + m[1] + '» è senza unità: ° o rad?'];
      }
      const y = conto(p), pari = (z: number[]) => z.every((a, i) => vicino(a, y[i]));
      const lam = (d: number[]) => d.reduce((a, e, i) => a * Math.pow(SCALE[i], e), 1), k = conto(p, { lam }).findIndex((a, i) => !vicino(a, y[i]));
      if (k >= 0) return ['nella formula «' + p.passi[k].f + '» le unità non danno «' + p.passi[k].u + '»: correggi formula o unità'];
      if (!pari(conto(p, { off: false }))) return ['temperatura in °C dentro una formula: usa K, anche per le differenze'];
      const r = Math.abs(y[y.length - 1]); if (!(r > 1e-30 && r < 1e30)) return ['il risultato è zero o fuori misura'];
      return [];
    } catch (e) { return [(e as Error).message]; }
  }

  // ---------- la risposta dello studente ----------
  const ultimo = (p: ProblemaN) => p.passi[p.passi.length - 1], scarto = (p: ProblemaN) => typeof p.toll === 'number' && p.toll >= 0 && p.toll <= .1 ? p.toll : TOLL;
  /** In °C il 2% non vuol dire niente (lo zero è una scelta): almeno mezzo grado. */
  const mezzo = (p: ProblemaN) => { const q = unita(ultimo(p).u); return q.o ? .5 / q.f : 0; };
  /** Si contano cose («12 pazienti»): il numero intero dev'essere quello. */
  const conta = (p: ProblemaN, y: number) => { const q = unita(ultimo(p).u); return !fisica(q) && !!q.ign.length && !/[€$£]|eur/i.test(ultimo(p).u) && Number.isInteger(+y.toFixed(9)); };
  const nota = (p: ProblemaN): string => { const y = conto(p).pop()!, u = fisica(unita(ultimo(p).u)); 
    return (u ? 'Numero e unità di misura. ' : '') + (conta(p, y) ? 'Serve il numero esatto.' : mezzo(p) > scarto(p) * Math.abs(y) ? 'Si accetta uno scarto di ' + cifre(mezzo(p)) + ' ' + ultimo(p).u + '.' : 'Si accetta uno scarto del ' + String(+(scarto(p) * 100).toFixed(1)).replace('.', ',') + '%.') + (u ? ' Vale ogni unità equivalente.' : ''); };
  /** «50 gradi», «35 C»: per una temperatura sono °C. */
  const sua = (u: string, p: ProblemaN) => { const o = unita(ultimo(p).u).o === 273.15; return o && /^\s*c\s*$/i.test(u) || (o || p.diff) && /^\s*(?:°|grad[oi]|degrees?)\s*$/i.test(u) ? '°C' : u; };
  /** I numeri dopo «ogni», «per», «su»… o dopo una barra, con il posto. */
  const ogni = (t: string) => Array.from(t.matchAll(/(?: (?:ogni|per|su|in|every|each|out of) |(?<=[a-z\d]) ?\/ ?)(?=\d)/gi)).map(m => ({ i: m.index!, su: /su|in|out/i.test(m[0]), n: Math.max(...leggi(t.slice(m.index! + m[0].length))!.v) }));
  /** «325 casi ogni 10000 abitanti»: la base è il numero che la domanda nomina così e che moltiplica il risultato (raddoppia lui, raddoppia il risultato). */
  const base = (q: string, p: ProblemaN) => { const y = conto(p).pop()!, l = ogni(q); return p.dati.find(x => x.v >= 100 && l.some(z => z.n === x.v) && !fisica(unita(x.u)) && vicino(conto({ ...p, dati: p.dati.map(d => d === x ? { ...d, v: 2 * d.v } : d) }).pop()!, 2 * y))?.v; };
  /** La stessa base si ignora; da «ogni 100» si riporta a quella chiesta, se è una potenza di dieci. «48/2» si legge anche come frazione.
   *  Senza una base chiesta, in «20 su 500» il 500 della domanda è il totale da cui si conta: si ignora (D, 23/12). */
  function sente(t: string, p: ProblemaN): ReturnType<typeof leggi> {
    t = t.slice(0, 2e3).replace(/\s+/g, ' ').slice(0, 200); const b = p.base, m = b && ogni(t).find(x => x.n === b || Number.isInteger(Math.log10(b))), s = leggi(t), r = m ? leggi(t.slice(0, m.i)) : s; if (m && r) r.v = r.v.map(v => v * b / m.n).concat(s!.v[0] === r.v[0] ? [] : s!.v);
    const n = !b && conta(p, conto(p).pop()!) && ogni(t).find(x => x.su && p.dati.some(d => d.v === x.n && !fisica(unita(d.u)))), c = n && leggi(t.slice(0, n.i)); return c && Math.max(...c.v) <= n.n ? c : r;
  }
  /** Che cosa manca per poter correggere: si chiede prima, non conta come errore e non dice se il numero è giusto. */
  function manca(t: string, p: ProblemaN): string {
    const r = sente(t, p), a = unita(ultimo(p).u); if (!r) return fisica(a) ? 'Scrivi un numero con la sua unità di misura.' : 'Scrivi un numero.';
    if (!fisica(a)) return ''; if (!r.u) return 'Aggiungi l’unità di misura.';
    try { const b = unita(r.u), x = b.ign.find(y => !a.ign.includes(y)); return x ? 'Non riconosco l’unità «' + x + '».' : ''; } catch (_) { return 'Non riconosco l’unità «' + r.u + '».'; }
  }
  /** Giusta o no, e se no il motivo più probabile: tutto dal conto, niente AI. */
  function valuta(t: string, p: ProblemaN): { ok: boolean; motivo: string } {
    const r = sente(t, p), y = conto(p), fine = y[y.length - 1], ul = ultimo(p), a = unita(ul.u); if (!r) return { ok: false, motivo: '' };
    let b: Q; try { b = unita(sua(r.u, p)); } catch (_) { return { ok: false, motivo: 'Non riconosco l’unità «' + r.u + '».' }; }
    if (!stesse(a, b)) return { ok: false, motivo: 'L’unità «' + unit(r.u) + '» misura un’altra grandezza: qui serve «' + unit(ul.u) + '» o una equivalente.' };
    const nuda = !r.u.trim() || b.ign.length > 0 && b.f === 1 && !fisica(b), sue = r.v.flatMap(v => nuda && !fisica(a) ? inGradi(ul.u) ? [v] : [v, v / a.f] : [(v * b.f + (p.diff ? 0 : b.o) - a.o) / a.f]);
    const sc = conta(p, fine) ? 1e-6 : Math.max(scarto(p) * Math.abs(fine), mezzo(p), 1e-12 * Math.abs(fine)), come = (z: number, k = 1) => sue.some(v => Math.abs(v - z) <= Math.max(sc * k, 1e-9 * Math.abs(z)));
    if (come(fine)) return { ok: true, motivo: '' };
    if (come(-fine)) return { ok: false, motivo: 'Il valore è giusto, il segno no.' };
    const vic = (z: number) => r.v.some(v => Math.abs(v - z) <= scarto(p) * Math.abs(z)), j = y.slice(0, -1).findIndex(vic);
    if (j >= 0) return { ok: false, motivo: 'Ti sei fermato al passaggio ' + (j + 1) + ' di ' + y.length + ': da lì manca ancora un conto.' };
    let nudo = NaN; try { nudo = conto(p, { nudo: true }).pop()!; } catch (_) { /* non si può fare */ }
    if (vic(nudo)) return { ok: false, motivo: 'Il conto è fatto senza convertire le unità: prima porta i dati in unità coerenti.' };
    const l = sue.map(v => Math.log10(v / fine)).find(x => isFinite(x) && Math.abs(x - Math.round(x)) < .009);
    if (l !== undefined) return { ok: false, motivo: 'Le cifre sono giuste, la potenza di dieci no: controlla la virgola e i prefissi delle unità.' };
    if (!conta(p, fine) && come(fine, 4)) return { ok: false, motivo: 'Ci sei quasi: arrotonda solo alla fine.' };
    return { ok: false, motivo: '' };
  }

  // ---------- i passaggi ----------
  const bella = (f: string) => f.replace(/(\d)\.(?=\d)/g, '$1,').replace(/\bsqrt\b\s*/g, '√').replace(/\bpi\b/g, 'π').replace(/\^\(?(-?\d+)\)?(?![\d.,])/g, (_, n) => alto(n)).replace(/\s*([*/+])\s*/g, (_, c) => c === '*' ? ' · ' : ' ' + c + ' ').replace(/(?<=[\p{L}\w)§⁰-⁹²³¹])\s*-\s*/gu, ' − ');
  const simb = (n: string) => n.replace(/_\{?([^_{}]+)\}?/g, '_{$1}');
  /** «v = s / t = (100 m) / (72 km/h) = 5 m/s»: la formula, i numeri al suo posto, il risultato. */
  function riga(p: ProblemaN, i: number, y = conto(p)): string {
    const x = p.passi[i], val = new Map<string, string>(); p.dati.forEach(d => val.set(nome(d.n), misura(d.v, d.u))); p.passi.slice(0, i).forEach((d, k) => val.set(nome(d.n), misura(y[k], d.u)));
    const segni: string[] = [];
    const numeri = bella(nome(x.f).replace(ID, z => val.has(z) ? '§' + (segni.push(val.get(z)!) - 1) + '§' : z)).replace(/§(\d+)§/g, (_, k) => /^[\d,]+$/.test(segni[+k]) ? segni[+k] : '(' + segni[+k] + ')');
    return simb(x.n) + ' = ' + bella(simb(x.f)) + (numeri === bella(x.f) ? '' : ' = ' + numeri) + ' = ' + misura(y[i], x.u);
  }
  const titolo = (p: ProblemaN, i: number) => p.passi[i].t.trim() || 'Calcola ' + p.passi[i].n + '.';
  /** Dopo un errore i passaggi si scoprono uno alla volta (`visti`); la risposta attesa arriva con l'ultimo. Testi già ripuliti da `fmt` del quiz. */
  function passiHtml(p: ProblemaN, visti: number, fmt: (s: string) => string): string {
    const n = p.passi.length, y = conto(p);
    return '<div class="qz-tappe"><ol>' + p.passi.slice(0, visti).map((_, i) => '<li tabindex="-1"><p>' + fmt(titolo(p, i)) + '</p><p class="qz-conto">' + fmt(riga(p, i, y)) + '</p></li>').join('') + '</ol>'
      + (visti < n ? '<button type="button" class="btn" data-az="passo">Passaggio ' + (visti + 1) + ' di ' + n + '</button>' : '') + '</div>';
  }
  const risposta = (p: ProblemaN) => misura(conto(p).pop()!, ultimo(p).u);

  // ---------- scritti dall'AI, nella stessa chiamata delle multiple ----------
  const testo = (x: unknown) => typeof x === 'string' || typeof x === 'number' ? String(x).replace(/\s*⟨\d+⟩/g, '').replace(/\s+/g, ' ').trim() : '';
  const regola = (n: number): string => '\nScrivi anche ' + n + (n === 1 ? ' problema' : ' problemi') + ' CON CALCOLO, in un elenco a parte dello stesso JSON: "problemi":[{"applicazione","q","dati":[{"n","v","u"}],"passi":[{"t","n","f","u"}],"s","r"}]. '
    + 'Si risolve con formule o proporzioni che stanno nelle FONTI. "q" = una situazione concreta con tutti i dati, la grandezza da trovare e in quale unità, senza il risultato. '
    + '"dati": "n" = simbolo (v_0, theta), "v" = numero, "u" = unità, "" se non c\'è; anche le costanti e i numeri del testo che entrano nel conto (pure 10000 o 0,01) sono dati, con la loro unità, tranne π ed e, già noti: nelle formule scrivi pi ed e. '
    + '"passi" = da 1 a 4: "t" = che cosa si fa e perché, senza numeri; "n" = simbolo trovato; "f" = formula con i soli simboli dei dati e dei passi prima, * sempre scritto, denominatore fra parentesi, con + - * / ^ ( ) sqrt sin cos tan asin acos atan ln log exp; "u" = unità del risultato. L\'ultimo passo è la risposta. '
    + 'NON scrivere i risultati: li calcola l\'app, che scarta le formule con unità non coerenti. Unità come kg*m/s^2; angoli in ° o rad e percentuali in %: li converte l\'app, niente pi/180 né 100 nelle formule; temperature in K. "s" = i numeri delle frasi delle FONTI con formula o regola. '
    + 'Se le FONTI non danno niente da calcolare, scrivi meno problemi.';
  function messaggi(m: { role: string; content: string }[], n: number): { role: string; content: string }[] {
    return m.map(x => x.role === 'user' ? { ...x, content: x.content.replace('Scrivi  (prima le multiple).', 'Nessuna multipla: "domande":[].').replace('\n\nFONTI:\n', () => regola(n) + '\n\nFONTI:\n') } : x);
  }
  function schema(base: object, solo: boolean): object {
    const T = { type: 'string' }, x = JSON.parse(JSON.stringify(base)), ogg = (p: object) => ({ type: 'object', required: Object.keys(p), properties: p });
    x.properties.problemi = { type: 'array', items: { type: 'object', required: ['q', 'dati', 'passi', 's'], properties: { applicazione: T, q: T, r: T, s: { type: 'array', items: { type: 'integer' } },
      dati: { type: 'array', items: ogg({ n: T, v: { type: 'number' }, u: T }) }, passi: { type: 'array', items: ogg({ t: T, n: T, f: T, u: T }) } } } };
    if (solo) delete x.properties.domande;
    x.required = (x.required as string[]).filter(k => !solo || k !== 'domande').concat('problemi'); return x;
  }
  function daAI(j: { problemi?: unknown } | undefined, n: number, cita: (s: unknown) => unknown): Record<string, unknown>[] {
    return (Array.isArray(j?.problemi) ? j!.problemi as Record<string, unknown>[] : []).filter(d => d && typeof d === 'object').slice(0, n).map(d => ({ q: testo(d.q), r: testo(d.r) || undefined, applicazione: d.applicazione, t: 'fill', lv: 'Problema', e: [], ew: [], a: [], cit: cita(d.s),
      num: forma(d) }));
  }
  /** Da un oggetto qualsiasi (AI, file importato) ai soli campi che servono, numeri scritti come testo compresi. */
  function forma(x: { dati?: unknown; passi?: unknown; toll?: unknown }): ProblemaN {
    const l = (y: unknown) => (Array.isArray(y) ? y : []).filter(z => z && typeof z === 'object') as Record<string, unknown>[], u = (y: unknown) => testo(y).replace(/^(?:-|nessuna|none|adimensionale)$/i, '');
    return { dati: l(x.dati).map(d => ({ n: testo(d.n), v: typeof d.v === 'number' ? d.v : leggi(testo(d.v))?.v[0] ?? NaN, u: u(d.u) })), passi: l(x.passi).map(d => ({ t: testo(d.t), n: testo(d.n), f: testo(d.f).replace(/^[^=]*=\s*/, ''), u: u(d.u) })), ...(typeof x.toll === 'number' ? { toll: x.toll } : {}) };
  }
  const NUMERO = /\d(?:[\d.,]*\d)?(?:\s*[·x×*]\s*10\s*(?:\^\s*-?\d+|[⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+))?/g, numeriDi = (s: string) => Array.from(s.matchAll(NUMERO)).flatMap(m => leggi(m[0])?.v || []);
  /** L'unità scritta subito dopo un numero del testo: «5-kg», «20 a 70 °C», «4186 J/(kg·K) di…». null = nessuna che si riconosca. */
  function dopo(r: string): Q | null {
    for (let giri = 0; giri < 4; giri++) {
      const w = r.slice(0, 60).replace(/^\s*-?\s*/, '').split(/[;:!?]|[,.](?=\s|$)|\)(?=\s)|\s(?:e|ed|o|a|ad|and|or|to|con|with|in|di|da|of|from|at|si|è|is)\s/)[0].trim().split(/\s+/).slice(0, 5);
      for (let n = w.length; n; n--) { let u = w.slice(0, n).join(' ').replace(/[.,]+$/, ''); if ((u.match(/\(/g) || []).length > (u.match(/\)/g) || []).length) u += ')'; if (!/^[\d(]/.test(u)) try { const q = unita(u); if (u && !q.ign.length && (fisica(q) || q.f !== 1 || /^rad/.test(u))) return q; } catch (_) { /* parola */ } }
      const l = /^\s*(?:°C?\s*)?(?:,|;|e|ed|o|a|ad|and|or|to|[-–])\s*[+\-−]?\d[\d.,]*(?=\D)/.exec(r); if (!l) return null; r = r.slice(l[0].length);
    }
    return null;
  }
  /** Il dato nel testo: 1 = c'è, con la sua unità o una equivalente; 0 = non c'è; -1 = stesso numero e grandezza, unità diversa («5 g» per 5 kg). */
  function nelTesto(q: string, d: DatoN): number {
    const a = unita(d.u), fi = fisica(a), vic = (x: number, y: number) => Math.abs(Math.abs(x) - Math.abs(y)) <= .006 * Math.abs(y); let no = 0;
    for (const m of q.matchAll(NUMERO)) { const v = leggi(m[0])?.v || [], b = dopo(q.slice(m.index! + m[0].length));
      if (!fi && a.f === 1 ? v.some(x => vic(x, d.v)) : b && stesse(a, b) && v.some(x => vic(x * b.f + b.o, d.v * a.f + a.o) || (fi || b.f !== 1) && vic(x * b.f, d.v * a.f)) || !fi && !b && v.some(x => vic(x, d.v * a.f))) return 1;
      if (b && stesse(a, b) && v.some(x => vic(x, d.v)) && !vic(a.f, b.f)) no = -1; }
    return no;
  }
  /** L'unità che la domanda chiede: «…, in kJ?», «Qual è, in m/s, …», «Quanti grammi…», «How many litres…». */
  function chiesta(q: string): { u: string; forse: boolean } | null {
    const s = q.slice(0, q.lastIndexOf('?') + 1).split(/(?<=[.!?])\s+(?=\S)/).pop() || '';
    // `forse`: «quanti kg… per km» e «il potenziale in A» (un punto) non bastano per dire che il problema è sbagliato
    for (const [re, forse] of [[/\bin\s+([^?,;]{1,30}?)\s*\?$/, false], [/,\s*in\s+([^?,;]{1,30}),/, false], [/(?:quant[ie]|how many)\s+((?:cubic\s+|square\s+)?\S+(?:\s+(?:cub|quadr)\S*)?(?:\s+(?:al|all|per)\S*\s+\S+)?)/i, true]] as [RegExp, boolean][]) {
      const u = re.exec(s)?.[1].replace(/^(?:gradi|degrees)\s+(?=[CF]|celsius)/i, '°').replace(/^°celsius/i, '°C'); if (!u) continue;
      try { const x = unita(u); if (!x.ign.length && (fisica(x) || x.f !== 1)) return { u: u.replace(/^\p{L}+$/u, simbolo), forse: forse || /^[AC]$/.test(u) }; } catch (_) { /* «in un minuto» */ }
    }
    return null;
  }
  const CENTI = /(?<![\w.,])(?:100|10000|0[.,]01|0[.,]0001|10 ?\^ ?\(?-?[24]\)?)(?![\w.,])/g, CONV = 'togli il 100 o mettilo fra i dati';
  /** Quante volte 100: 100 → 1, 10000 e 10^4 → 2, 0,01 → −1; se no 0. */
  const volte = (z: string): number => (({ 100: 1, 10000: 2, '0.01': -1, '0.0001': -2, '10^4': 2 }) as Record<string, number>)[z.replace(/\s/g, '').replace(',', '.')] || 0;
  /** I 100 (e 10000, 0,01…) di una formula con percentuali: le converte già l'app. Si tolgono solo se il conto a mano, con le percentuali scritte come numeri (5, non 0,05), dà lo stesso risultato
   *  e se il testo non ha quel numero: lì è un dato («gruppi da 10000», «100 €»). Restano se sono un dato e non possono essere una conversione (N·10000·r). Negli altri casi null: non si sceglie in silenzio. */
  function cento(p: ProblemaN, x: PassoN, q: string): string | null {
    const cs = (nome(x.f).match(CENTI) || []).map(z => 100 ** volte(z)), pc = (u?: string) => u !== undefined && unita(u).f === .01, pct = (z: string) => (nome(z).match(ID) || []).filter(n => pc(unitaDi(p, n))).length, esce = pc(x.u);
    if (!cs.length || !esce && !pct(x.f)) return x.f; if (doppia(x.f)) return null;
    const ha = (l: number[], v: number) => l.some(y => vicino(y, v)), dati = p.dati.map(d => pc(d.u) ? d.v / 100 : d.v);
    const nel = numeriDi(q.replace(/(\d)\s(?=\d{3}(?!\d))/g, '$1').replace(/per ?cento?\w*/gi, '%').replace(/(?<![\d.,])1 ?%/g, ha(dati, .01) ? '' : ' 0.01 ').replace(/\b(?:cento|hundred)\b/gi, ' 100 ').replace(/\b(?:diecimila|ten thousand)\b|10 ?(?:\^ ?4|⁴)(?!\d)/gi, ' 10000 '));
    // «(100+i)/100» → «(1+i)», «100/(100+i)» → «1/(1+i)»
    const f = x.f.replace(/(?<![\p{L}\p{N}_)^/]\s*)\(([^()+-]*)\)(?!\s*\^)/gu, '$1'); let fissi = 0;
    const g = f.replace(/\(\s*100\s*([+-][^()+-]+)\)\s*\/\s*100\b/g, '(1$1)').replace(/\b100\s*\/\s*\(\s*100\s*([+-][^()+-]+)\)/g, '1/(1$1)').replace(/[^()+-]+/g, (y, da: number, tutto: string) => {
      const w = y.split(/([*/])/), su = tutto.slice(0, da), l: number[] = []; let s = esce && su.split('(').length === su.split(')').length ? -1 : 0, c = 0;
      w.forEach((z, i) => { if (i % 2) return; const v = w[i - 1] === '/' ? -1 : 1, k = volte(z) * v; if (k) { c += k; l.push(k); } else s += pct(z) * v; });
      if (c && c === -s) return w.map((z, i) => !volte(w[i + i % 2]) ? z : i ? '' : '1').join('').replace(/^\s*1\s*\*\s*/, '');
      fissi += l.filter(k => k * s > 0).length; return y;
    });
    if (g === f) return fissi === cs.length && cs.every(k => ha(nel, k)) ? x.f : null;
    if (cs.some(k => ha(nel, k) || ha(nel, 1 / k) && !ha(dati, 1 / k))) return null;
    const i = p.passi.indexOf(x), y = conto({ ...p, passi: p.passi.slice(0, i) }), prova = (f: string, u: (u: string) => string) => conto({ dati: [...p.dati, ...p.passi.slice(0, i).map((z, k) => ({ n: z.n, v: y[k], u: z.u }))].map((d, k) => ({ ...d, v: d.v * (1.03 + k / 50), u: u(d.u) })), passi: [{ ...x, f, u: u(x.u) }] })[0];
    return vicino(prova(g, u => u), prova(x.f, u => pc(u) ? '' : u)) ? g : null;
  }
  const DIFF = /di quant[oi]|differenza|variazione|salto termico|by how (?:much|many)|difference|(?:temperature|thermal) (?:rise|increase|drop|change)|(?:change|rise|increase|drop) in temperature/i;
  /** Prima di scartare si aggiusta (0 token): «·100» nelle percentuali, unità dell'angolo scritta nel testo, unità chiesta diversa ma equivalente. Torna il difetto che non si aggiusta. */
  function ripara(d: { q: string; num: ProblemaN }): string {
    const p = d.num, pi = (x: string) => x.replace(/(?<![\wÀ-ÿ])pi ?greco(?![\wÀ-ÿ])/gi, 'pi');
    // π (3,14…) ed e (2,718…) fra i dati: li conosce già l'app, non vanno nel testo come dati
    p.dati = p.dati.filter(x => { const n = nome(pi(x.n)).trim(), k = /^(?:pi|π)$/i.test(n) ? Math.PI : n === 'e' ? Math.E : 0; if (!k || Math.abs(x.v - k) > .002 || !/^(?:rad)?$/.test(x.u.trim())) return true; if (n !== 'e') for (const y of p.passi) y.f = pi(y.f).replace(/(?<![\wÀ-ÿ])PI(?![\wÀ-ÿ])/gi, 'pi'); return false; });
    for (const x of p.passi) { const f = cento(p, x, d.q); if (f === null) return CONV; x.f = f; }
    for (const x of p.dati) if (!x.u.trim() && p.passi.some(y => RegExp(TRIG + ' *' + nome(x.n) + ' *\\)').test(nome(y.f))) && nelTesto(d.q, { ...x, u: '°' }) > 0 && dopoDi(d.q, x.v)) x.u = '°';
    for (const [i, x] of p.passi.entries()) for (let n = 0; n < 4; n++) {   // «s/2t»: decide l'unità; se vanno bene tutt'e due le letture, non si indovina
      const f = x.f, z = doppia(f); if (!z) break;
      const [a, b] = z.map(y => { x.f = y; return !esamina({ ...p, passi: p.passi.slice(0, i + 1) }, d.q).length; }); x.f = a === b ? f : a ? z[0] : z[1]; if (a === b) return DUE(f);
    }
    const c = chiesta(d.q), u = ultimo(p), a = unita(u.u), k = (q: Q) => q.d.every((e, i) => e === (i === 4 ? 1 : 0));
    p.diff = k(a) && !a.o && (/^(?:Delta|d(?=T))/.test(nome(u.n)) || DIFF.test(d.q)); if (!p.diff) delete p.diff;
    // «ogni 10000 persone»: il risultato è già riferito a quel numero, «1/anni» non sarebbe vero
    p.base = base(d.q, p); if (p.base) { if (/^\s*1? ?\//.test(u.u)) u.u = ''; } else delete p.base;
    if (c) { const b = unita(c.u); if (!stesse(a, b)) return c.forse ? '' : 'il testo chiede «' + c.u + '», l’ultimo passaggio dà «' + u.u + '»'; if (!a.ign.length && !p.diff && (!vicino(a.f, b.f) || a.o !== b.o)) u.u = c.u; }
    return '';
  }
  const dopoDi = (q: string, v: number) => Array.from(q.matchAll(NUMERO)).some(m => leggi(m[0])?.v.includes(v) && dopo(q.slice(m.index! + m[0].length)));
  /** Locale, 0 token: controlla il problema, ripara ciò che si può (dato non scritto nel testo, numeri di troppo nei passaggi) e ricava risposta e correzione. */
  function prepara(d: { q: string; num: ProblemaN; [k: string]: unknown }): string[] {
    const p = d.num; let no = p && Array.isArray(p.passi) && p.passi.length && Array.isArray(p.dati) ? '' : ' '; try { no = no || ripara(d); } catch (_) { /* lo dice esamina */ }
    no = esamina(p, d.q)[0] || no; if (no) return ['problema con calcolo: ' + no];
    const y = conto(p), c = (a: number[], v: number) => a.some(x => vicino(x, v) || Math.abs(x - v) <= .006 * Math.abs(v)), q = numeriDi(d.q), dati = p.dati.map(x => x.v), dove = p.dati.map(x => nelTesto(d.q, x)), manca = p.dati.filter((_, i) => !dove[i]), falso = p.dati[dove.indexOf(-1)];
    if (falso) return ['problema con calcolo: il dato è «' + misura(falso.v, falso.u) + '», il testo lo dà in un’altra unità'];
    if (c(q, Math.abs(y[y.length - 1])) && !c(dati.map(Math.abs), Math.abs(y[y.length - 1]))) return ['problema con calcolo: il testo contiene già il risultato'];
    if (manca.length) d.q = d.q.replace(/\s*$/, '') + ' Dati: ' + manca.map(x => simb(x.n) + ' = ' + misura(x.v, x.u)).join('; ') + '.';
    p.passi.forEach(x => { if (numeriDi(x.t).some(v => !c(dati.concat(y, Math.PI), v) && !(Number.isInteger(v) && v < 10))) x.t = ''; });   // un numero che il conto non dà: via la frase, resta il conto
    const r = risposta(p); if (!valuta(r, p).ok) return ['problema con calcolo: soluzione che non si rilegge']; d.a = [r, cifre(y[y.length - 1])]; d.show = r; d.ew = []; d.lv = 'Problema';
    d.e = ['Dati: ' + p.dati.map(x => simb(x.n) + ' = ' + misura(x.v, x.u)).join('; ') + '.', ...p.passi.map((_, i) => titolo(p, i) + ' ' + riga(p, i, y)), 'In sintesi: ' + simb(ultimo(p).n) + ' = ' + r + '.'];
    return [];
  }
  const trovato = (t: string, p: ProblemaN) => (t = t.slice(0, 2000).replace(/\s+/g, ' ')) && valuta(t, p).ok || Array.from(t.matchAll(/[-−]?\d/g)).some((m, i, l) => (!i || !/[\d.,]/.test(t[m.index! - 1] || '')) && l.length < 60 && valuta(t.slice(m.index!).split(/[;,.)]\s|\s(?:e|and|circa|cioè|perché)\s|$/)[0], p).ok);
  const ALTRO = 'contenuto: alla cieca viene ';
  /** Il revisore cieco lo risolve: basta che nella sua risposta ci sia il valore giusto. '' = torna, altrimenti il rilievo. */
  const cieco = (t: string, p: ProblemaN): string => trovato(t, p) ? '' : ALTRO + '«' + t.slice(0, 60) + '», non «' + risposta(p) + '»';
  /** Il cieco trova un altro numero: decide un secondo conto, cieco anche lui (testo e frasi della fonte, non la soluzione). Chi ha già visto la soluzione non vota. */
  async function riconta(ds: { q: string; num?: ProblemaN; cit?: unknown }[], esiti: Map<number, string[]>, chiedi: (m: { role: string; content: string }[]) => Promise<{ j?: { soluzioni?: unknown } }>): Promise<void> {
    const l = [...esiti].filter(([i, p]) => ds[i].num && p[0]?.startsWith(ALTRO)).map(([i]) => i); if (!l.length) return;
    try {
      const r = await chiedi([{ role: 'system', content: 'Risolvi problemi con calcolo, da zero e con attenzione ai conti. Rispondi in JSON.' }, { role: 'user', content: 'Per ogni problema scrivi la formula, converti i dati in unità coerenti, fai i conti un passaggio alla volta, poi il risultato con la sua unità. JSON: {"soluzioni":[{"i":numero,"conti":"…","risposta":"numero e unità"}]}.\n\n'
        + l.map(i => 'PROBLEMA ' + i + ': ' + ds[i].q + '\nRegole della fonte: ' + (Array.isArray(ds[i].cit) ? ds[i].cit as (string | { t?: string })[] : []).map(c => typeof c === 'string' ? c : c?.t || '').join(' ')).join('\n\n') }]);
      for (const x of Array.isArray(r.j?.soluzioni) ? r.j!.soluzioni as { i?: unknown; risposta?: unknown }[] : []) { const i = Number(x?.i), k = l.indexOf(i); if (k >= 0) { l.splice(k, 1); if (!cieco(testo(x.risposta), ds[i].num!)) esiti.get(i)!.shift(); } }
    } catch (_) { /* senza secondo conto il rilievo resta */ }
  }
  return { TOLL, scritta, nota_, unita, leggi, cifre, conto, esamina, nota, manca, valuta, passiHtml, risposta, riga, regola, messaggi, schema, daAI, forma, prepara, cieco, riconta };
})();
