// 07-problemi.ts — M3 (23/12): problemi con calcolo nel quiz (chunk quiz-problemi.js, con quiz-sessione.js per Unita). Restano domande «a risposta scritta»
// (t: 'fill') con in più `num`: dati, passaggi (formula e unità) e scarto accettato. L'AI scrive testo, dati e formule; il risultato lo calcola SOLO il codice
// (Calcolo e Unita, gli stessi della calcolatrice del quiz). Le formule si provano a 0 token per invarianza, senza sapere di che materia sono:
//  - cambiando la misura di metro, chilo, secondo… il risultato deve cambiare come la sua unità (analisi dimensionale fatta coi numeri);
//  - contando i °C da −273,15 o da 0 non deve cambiare niente (se cambia, serviva il kelvin o una differenza);
//  - un giro intero in più a ogni angolo in ° non deve cambiare niente (se cambia, i gradi stanno fuori da seno, coseno o tangente).
// Le parole che non sono unità («€», «pazienti») contano come semplici etichette. Test: test/quiz_problemi.py.
const Problemi = (() => {
  interface Q { f: number; o: number; d: number[]; ign: string[]; gradi: boolean }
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
  /** «m/s²», «m s^-2», «N·m», «J/(mol*K)», «chilometri/ora» → fattore verso le unità di base, dimensioni e parole che non sono unità. */
  function unita(u: string): Q {
    let s = basso(u.trim().replace(/([^\s\d*/^()⁰-⁹⁻])([⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+)/g, '$1^$2')).replace(/per ?cento/gi, '%').replace(/([A-Za-zµμΩ])(-?\d)/g, '$1^$2').replace(/\*\*/g, '^')
      .replace(/\s*[·∙×.*]\s*/g, '*').replace(/\s*([/^])\s*/g, '$1').replace(/\s+/g, '*').replace(/μ/g, 'µ').replace(/\^\+/g, '^').replace(/\*$/, '');
    s = s.replace(/\/\(([^()]*)\)/g, (_, x: string) => '/' + x.replace(/[*/]/g, c => c === '*' ? '/' : '*')).replace(/[()]/g, '');
    const q: Q = { f: 1, o: 0, d: [0, 0, 0, 0, 0, 0], ign: [], gradi: s === '°' }; if (!s || s === '1') return q;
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
    if (s === 'gradi' || simbolo(s) === '°') q.gradi = true;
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
  const unit = (u: string) => u.trim().replace(/\^\(?(-?\d+)\)?/g, (_, n) => alto(n)).replace(/\s*\*\s*/g, '·'), misura = (v: number, u: string) => cifre(v) + (u.trim() ? (/^[°%]$/.test(u.trim()) ? '' : ' ') + unit(u) : '');
  /** Un numero scritto da una persona: «1.230» vale sia 1,23 sia 1230 (le due scritture sono in uso), «1.230,5» e «1 230» no. */
  function letture(s: string): number[] {
    s = s.replace(/[\s'’]/g, '').replace(/−/g, '-'); const v = s.lastIndexOf(','), p = s.lastIndexOf('.');
    if (v >= 0 && p >= 0) return [+(v > p ? s.replace(/\./g, '').replace(',', '.') : s.replace(/,/g, ''))];
    if ((s.match(/,/g) || []).length > 1) return [+s.replace(/,/g, '')];
    if ((s.match(/\./g) || []).length > 1) return [+s.replace(/\./g, '')];
    return /^[+-]?[1-9]\d{0,2}\.\d{3}$/.test(s) ? [+s, +s.replace('.', '')] : [+s.replace(',', '.')];
  }
  const NUM = /^\s*(?:[^=]*=)?\s*([+\-−]?\s*(?:\d(?:[\d\s.,'’]*\d)?|[.,]\d+))\s*(?:[x×·*]\s*10\s*(?:\^\s*\(?([+\-−]?\d+)\)?|([⁺⁻]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+))|e([+\-−]?\d+)(?![a-z]))?\s*(?:\/\s*(\d+(?:[.,]\d+)?))?\s*(.*?)[\s.;!]*$/i;
  function leggi(t: string): { v: number[]; u: string } | null {
    const m = NUM.exec(t.replace(/^(\s*(?:[^=]*=)?\s*[+\-−]?\s*)10\s*(?=\^|[⁻⁰¹²³⁴⁵⁶⁷⁸⁹])/, '$11*10')); if (!m) return null;
    const k = Math.pow(10, +basso((m[2] || m[3] || m[4] || '0').replace(/[−]/g, '-').replace(/⁺/g, ''))), den = m[5] ? letture(m[5])[0] : 1;
    const v = letture(m[1]).map(x => x * k / den).filter(isFinite); return v.length ? { v, u: m[6] } : null;
  }

  // ---------- il conto ----------
  const GRECHE: Record<string, string> = { α: 'alpha', β: 'beta', γ: 'gamma', δ: 'delta', ε: 'epsilon', η: 'eta', θ: 'theta', κ: 'kappa', λ: 'lambda', µ: 'mu', μ: 'mu', ν: 'nu', ρ: 'rho', σ: 'sigma', τ: 'tau', φ: 'phi', χ: 'chi', ψ: 'psi', ω: 'omega', Δ: 'Delta', Σ: 'Sigma', Φ: 'Phi', Ω: 'Omega', ℓ: 'l' };
  /** Simboli scritti in modo che Calcolo li legga: greche per esteso, pedici come cifre. */
  const nome = (s: string) => s.replace(/[_{}]/g, c => c === '_' ? '_' : '').replace(/[₀₁₂₃₄₅₆₇₈₉]/g, c => String(GIU.indexOf(c))).replace(/[α-ωΔΣΦΩµμℓ]/g, c => GRECHE[c] || c);
  const ID = /[A-Za-zÀ-ÿπ_][A-Za-zÀ-ÿ0-9_]*/g, FUNZ = /^(?:sqrt|abs|ln|log|sin|cos|tan|asin|acos|atan|sen|tg|pi|π|e)$/i;
  /** Valore di ogni passaggio nella SUA unità. `lam` = quanto vale di più ogni grandezza (scala delle misure di base), `off` = °C dallo zero assoluto, `giro` = gradi aggiunti agli angoli dati, `nudo` = numeri senza convertire. */
  function conto(p: ProblemaN, o: { lam?: (d: number[]) => number; off?: boolean; giro?: number; nudo?: boolean } = {}): number[] {
    const v: Record<string, number> = {}, off = o.off !== false && !o.nudo ? 1 : 0, lam = o.lam || (() => 1), k = (q: Q) => o.nudo ? 1 : q.f;
    for (const x of p.dati) { const q = unita(x.u); v[nome(x.n)] = q.gradi ? x.v + (o.giro || 0) : (x.v * k(q) + off * q.o) * lam(q.d); }
    return p.passi.map(x => { const q = unita(x.u), y = v[nome(x.n)] = Calcolo.valuta(nome(x.f), v); return q.gradi ? y : (y / lam(q.d) - off * q.o) / k(q); });
  }
  const SCALE = [1.7, 2.3, 1.3, 1.9, 2.9, 3.1], vicino = (a: number, b: number) => Math.abs(a - b) <= 1e-6 * Math.max(Math.abs(a), Math.abs(b), 1e-300);
  /** Difetti del problema, a 0 token; [] = dati, formule e unità stanno insieme. */
  function esamina(p: ProblemaN): string[] {
    if (!p || !Array.isArray(p.dati) || !Array.isArray(p.passi) || !p.dati.length || p.dati.length > 10 || !p.passi.length || p.passi.length > 6) return ['servono i dati e da 1 a 6 passaggi'];
    if (p.dati.some(x => !x || typeof x.v !== 'number' || !isFinite(x.v) || typeof x.n !== 'string' || typeof x.u !== 'string') || p.passi.some(x => !x || [x.n, x.f, x.u, x.t].some(y => typeof y !== 'string') || x.f.length > 120)) return ['dati o passaggi scritti male'];
    const noti = new Set<string>();
    for (const x of [...p.dati, ...p.passi] as (DatoN & PassoN)[]) {
      const n = nome(x.n); if (!/^[A-Za-zÀ-ÿ_][A-Za-zÀ-ÿ0-9_]*$/.test(n) || FUNZ.test(n) && n.toLowerCase() !== 'e' || noti.has(n)) return ['il simbolo «' + x.n + '» non va bene o è ripetuto'];
      const m = x.f === undefined ? [] : (nome(x.f).match(ID) || []).filter(y => !noti.has(y) && !FUNZ.test(y)); if (m.length) return ['nella formula «' + x.f + '» manca il dato «' + m[0] + '»'];
      noti.add(n);
    }
    try {
      const y = conto(p), pari = (z: number[], giro = false) => z.every((a, i) => vicino(a, y[i]) || giro && unita(p.passi[i].u).gradi && vicino(1 + Math.abs(((a - y[i]) % 360 + 540) % 360 - 180), 1));
      const lam = (d: number[]) => d.reduce((a, e, i) => a * Math.pow(SCALE[i], e), 1), k = conto(p, { lam }).findIndex((a, i) => !vicino(a, y[i]));
      if (k >= 0) return ['nella formula «' + p.passi[k].f + '» le unità non danno «' + p.passi[k].u + '»: correggi formula o unità'];
      if (!pari(conto(p, { off: false }))) return ['temperatura in °C dentro una formula: usa K, anche per le differenze'];
      if (!pari(conto(p, { giro: 4320 }), true)) return ['angolo in ° fuori da seno, coseno o tangente: usa rad'];
      const r = Math.abs(y[y.length - 1]); if (!(r > 1e-30 && r < 1e30)) return ['il risultato è zero o fuori misura'];
      return [];
    } catch (e) { return [(e as Error).message]; }
  }

  // ---------- la risposta dello studente ----------
  const ultimo = (p: ProblemaN) => p.passi[p.passi.length - 1], scarto = (p: ProblemaN) => typeof p.toll === 'number' && p.toll >= 0 && p.toll <= .1 ? p.toll : TOLL;
  /** Si contano cose («12 pazienti»): il numero intero dev'essere quello. */
  const conta = (p: ProblemaN, y: number) => { const q = unita(ultimo(p).u); return !fisica(q) && !!q.ign.length && !/[€$£]|eur/i.test(ultimo(p).u) && Number.isInteger(+y.toFixed(9)); };
  const nota = (p: ProblemaN): string => { const y = conto(p).pop()!, u = fisica(unita(ultimo(p).u)); return (u ? 'Numero e unità di misura. ' : '') + (conta(p, y) ? 'Serve il numero esatto.' : 'Si accetta uno scarto del ' + String(+(scarto(p) * 100).toFixed(1)).replace('.', ',') + '%.') + (u ? ' Vale ogni unità equivalente.' : ''); };
  /** Che cosa manca per poter correggere: si chiede prima, non conta come errore e non dice se il numero è giusto. */
  function manca(t: string, p: ProblemaN): string {
    const r = leggi(t), a = unita(ultimo(p).u); if (!r) return fisica(a) ? 'Scrivi un numero con la sua unità di misura.' : 'Scrivi un numero.';
    if (!fisica(a)) return ''; if (!r.u) return 'Aggiungi l’unità di misura.';
    try { const b = unita(r.u), x = b.ign.find(y => !a.ign.includes(y)); return x ? 'Non riconosco l’unità «' + x + '».' : ''; } catch (_) { return 'Non riconosco l’unità «' + r.u + '».'; }
  }
  /** Giusta o no, e se no il motivo più probabile: tutto dal conto, niente AI. */
  function valuta(t: string, p: ProblemaN): { ok: boolean; motivo: string } {
    const r = leggi(t), y = conto(p), fine = y[y.length - 1], ul = ultimo(p), a = unita(ul.u); if (!r) return { ok: false, motivo: '' };
    let b: Q; try { b = unita(a.o === 273.15 && /^\s*[cC]\s*$/.test(r.u) ? '°C' : r.u); } catch (_) { return { ok: false, motivo: '' }; }
    if (!stesse(a, b)) return { ok: false, motivo: 'L’unità «' + unit(r.u) + '» misura un’altra grandezza: qui serve «' + unit(ul.u) + '» o una equivalente.' };
    const nuda = !r.u.trim() || b.ign.length > 0 && b.f === 1 && !fisica(b), sue = r.v.flatMap(v => nuda && !fisica(a) ? [v, v / a.f] : [(v * b.f + b.o - a.o) / a.f]);
    const sc = conta(p, fine) ? 1e-6 : Math.max(scarto(p) * Math.abs(fine), 1e-12 * Math.abs(fine)), come = (z: number, k = 1) => sue.some(v => Math.abs(v - z) <= Math.max(sc * k, 1e-9 * Math.abs(z)));
    if (come(fine)) return { ok: true, motivo: '' };
    if (come(-fine)) return { ok: false, motivo: 'Il valore è giusto, il segno no.' };
    const vic = (z: number) => r.v.some(v => Math.abs(v - z) <= scarto(p) * Math.abs(z)), j = y.slice(0, -1).findIndex(vic);
    if (j >= 0) return { ok: false, motivo: 'Ti sei fermato al passaggio ' + (j + 1) + ' di ' + y.length + ': da lì manca ancora un conto.' };
    let nudo = NaN; try { nudo = conto(p, { nudo: true }).pop()!; } catch (_) { /* non si può fare */ }
    if (vic(nudo)) return { ok: false, motivo: 'Il conto è fatto senza convertire le unità: prima porta i dati in unità coerenti.' };
    const l = sue.map(v => Math.log10(v / fine)).find(x => isFinite(x) && Math.abs(x - Math.round(x)) < .009);
    if (l !== undefined) return { ok: false, motivo: 'Le cifre sono giuste, la potenza di dieci no: controlla la virgola e i prefissi delle unità.' };
    if (!conta(p, fine) && come(fine, 4)) return { ok: false, motivo: 'Ci sei quasi: arrotonda solo alla fine, non nei passaggi.' };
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
    + '"dati": "n" = simbolo (v_0, theta), "v" = numero, "u" = unità, "" se non c\'è; anche le costanti sono dati, con la loro unità. '
    + '"passi" = da 1 a 4: "t" = che cosa si fa e perché, senza numeri; "n" = simbolo trovato; "f" = formula con i soli simboli dei dati e dei passi prima, con + - * / ^ ( ) sqrt sin cos tan ln log; "u" = unità del risultato. L\'ultimo passo è la risposta. '
    + 'NON scrivere i risultati: li calcola l\'app, che scarta le formule con unità non coerenti. Unità come kg*m/s^2; angoli in °, temperature in K. "s" = i numeri delle frasi delle FONTI con formula o regola. '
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
  const numeriDi = (s: string) => Array.from(s.matchAll(/\d(?:[\d.,]*\d)?(?:\s*[·x×*]\s*10\s*(?:\^\s*-?\d+|[⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+))?/g)).flatMap(m => leggi(m[0])?.v || []);
  /** Locale, 0 token: controlla il problema, ripara ciò che si può (dato non scritto nel testo, numeri di troppo nei passaggi) e ricava risposta e correzione. */
  function prepara(d: { q: string; num: ProblemaN; [k: string]: unknown }): string[] {
    const p = d.num, no = esamina(p); if (no.length) return ['problema con calcolo: ' + no[0]];
    const y = conto(p), c = (a: number[], v: number) => a.some(x => vicino(x, v) || Math.abs(x - v) <= .006 * Math.abs(v)), q = numeriDi(d.q), dati = p.dati.map(x => x.v), manca = p.dati.filter(x => !c(q, Math.abs(x.v)));
    if (c(q, Math.abs(y[y.length - 1])) && !c(dati.map(Math.abs), Math.abs(y[y.length - 1]))) return ['problema con calcolo: il testo contiene già il risultato'];
    if (manca.length) d.q = d.q.replace(/\s*$/, '') + ' Dati: ' + manca.map(x => simb(x.n) + ' = ' + misura(x.v, x.u)).join('; ') + '.';
    p.passi.forEach(x => { if (numeriDi(x.t).some(v => !c(dati.concat(y), v) && !(Number.isInteger(v) && v < 10))) x.t = ''; });   // un numero che il conto non dà: via la frase, resta il conto
    const r = risposta(p); d.a = [r, cifre(y[y.length - 1])]; d.show = r; d.ew = []; d.lv = 'Problema';
    d.e = ['Dati: ' + p.dati.map(x => simb(x.n) + ' = ' + misura(x.v, x.u)).join('; ') + '.', ...p.passi.map((_, i) => titolo(p, i) + ' ' + riga(p, i, y)), 'In sintesi: ' + simb(ultimo(p).n) + ' = ' + r + '.'];
    return [];
  }
  const trovato = (t: string, p: ProblemaN) => valuta(t, p).ok || Array.from(t.matchAll(/[-−]?\d/g)).some((m, i, l) => (!i || !/[\d.,]/.test(t[m.index! - 1] || '')) && l.length < 60 && valuta(t.slice(m.index!).split(/[;,.)]\s|\s(?:e|and|circa|cioè|perché)\s|$/)[0], p).ok);
  /** Il revisore cieco lo risolve: basta che nella sua risposta ci sia il valore giusto. '' = torna, altrimenti il rilievo. */
  const cieco = (t: string, p: ProblemaN): string => trovato(t, p) ? '' : 'contenuto: alla cieca viene «' + t.slice(0, 60) + '», non «' + risposta(p) + '»';
  return { TOLL, unita, leggi, cifre, conto, esamina, nota, manca, valuta, passiHtml, risposta, riga, regola, messaggi, schema, daAI, forma, prepara, cieco };
})();
