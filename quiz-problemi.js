"use strict";
const Problemi = (() => {
    const TOLL = .02, SU = '⁰¹²³⁴⁵⁶⁷⁸⁹', GIU = '₀₁₂₃₄₅₆₇₈₉';
    const alto = (n) => n.replace(/-/g, '⁻').replace(/\d/g, c => SU[+c]), basso = (s) => s.replace(/⁻/g, '-').replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹]/g, c => String(SU.indexOf(c)));
    const NOMI = [['m', 'metr[oi]|met(?:er|re)s?'], ['s', 'second[oi]|seconds?|sec'], ['min', 'minut[oi]|minutes?'], ['h', 'or[ae]|hours?'], ['d', 'giorn[oi]|days?|die'], ['g', 'gramm[oi]|grams?'],
        ['L', 'litr[oi]|lit(?:er|re)s?'], ['°', 'grad[oi]|degrees?|deg'], ['rad', 'radiant[ei]|radians?'], ['mol', 'mol[ei]|moles?'], ['N', 'newtons?'], ['J', 'joules?'], ['W', 'watts?'], ['V', 'volts?'], ['A', 'amperes?|ampère'],
        ['Pa', 'pascal'], ['Hz', 'hertz'], ['K', 'kelvin'], ['%', 'per ?cento|percent']];
    const PRE = [['k', '[ck]h?ilo'], ['c', 'centi'], ['m', 'milli'], ['µ', 'micro'], ['n', 'nano'], ['d', 'deci'], ['h', 'h?ecto|etto'], ['M', 'mega'], ['G', 'giga'], ['', '']];
    const DERIVATE = { F: 'C/V', T: 'N/A/m', Wb: 'V*s', H: 'V*s/A', S: 'A/V', Bq: 'Hz', Gy: 'J/kg', Sv: 'J/kg', M: 'mol/L' }, PREFISSI = { G: 1e9, M: 1e6, k: 1e3, c: 1e-2, m: 1e-3, µ: 1e-6, u: 1e-6, n: 1e-9, p: 1e-12 };
    function dimmi(k) {
        if (k === '%')
            return { f: .01, d: [] };
        if (k === '°')
            return { f: Math.PI / 180, d: [] };
        if (k === 'rad')
            return { f: 1, d: [] };
        const p = DERIVATE[k] ? 1 : DERIVATE[k.slice(1)] && PREFISSI[k[0]];
        if (!p)
            return Unita.leggi(k);
        const u = Unita.leggi(DERIVATE[k] || DERIVATE[k.slice(1)]);
        return { f: u.f * p, d: u.d };
    }
    function simbolo(x) {
        for (const [p, a] of PRE)
            for (const [u, b] of NOMI)
                if (RegExp('^(?:' + a + ')(?:' + b + ')$', 'i').test(x))
                    return p + u;
        return x;
    }
    const aParole = (u) => u.replace(/per ?cento|percent/gi, '%').replace(/\bmm ?(?:di )?Hg\b/g, 'mmHg').replace(/\bmc(?=[gLl]\b)/g, 'µ').replace(/(?:°|grad[oi]|degrees?) ?(?:celsius|centigrad[oi])\b/gi, '°C').replace(/\bcc\b/g, 'cm^3').replace(/\bhrs?\b/g, 'h')
        .replace(/\b(square|cubic) (\S+)/gi, (_, a, x) => x + (/^s/i.test(a) ? '^2' : '^3')).replace(/(\S+) (?:al )?(?:quadr(?:[oi]|at[oi])|squared)\b/gi, '$1^2').replace(/(\S+) (?:al )?(?:cub[oi]|cubic[oi]|cubed)\b/gi, '$1^3')
        .replace(/ orari[oa]?\b/gi, '/h').replace(/ (?:al(?:lo|la)?|per|ogni|each|every) | all['’] ?/gi, '/').replace(/(?<![A-Za-zµ°])([kmµcd]?(?:N|Pa|V|A|W))(cm|mm|m|s|h|A)\b/g, '$1*$2');
    function unita(u) {
        if (u.length > 40)
            throw new Error('unità troppo lunga');
        let s = basso(aParole(' ' + u).trim().replace(/^\//, '1/').replace(/([^\s\d*/^()⁰-⁹⁻])([⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+)/g, '$1^$2')).replace(/([A-Za-zµμΩ])(-?\d)/g, '$1^$2').replace(/\*\*/g, '^')
            .replace(/\s*[·∙×.*]\s*/g, '*').replace(/\s*([/^])\s*/g, '$1').replace(/\s+/g, '*').replace(/μ/g, 'µ').replace(/\^\+/g, '^').replace(/\*$/, '');
        s = s.replace(/\/\(([^()]*)\)/g, (_, x) => '/' + x.replace(/[*/]/g, c => c === '*' ? '/' : '*')).replace(/[()]/g, '');
        const q = { f: 1, o: 0, d: [0, 0, 0, 0, 0, 0], ign: [] };
        if (!s || s === '1')
            return q;
        let segno = 1;
        const pezzi = s.split(/([*/])/);
        for (const z of pezzi) {
            if (z === '*' || z === '/') {
                segno = z === '*' ? 1 : -1;
                continue;
            }
            if (z === '1')
                continue;
            const m = /^([^^\d-]+)(?:\^(-?\d+))?$/.exec(z);
            if (!m)
                throw new Error('unità «' + u + '» non capita');
            const e = segno * +(m[2] || 1);
            let x;
            for (const k of [m[1], simbolo(m[1]), m[1].toLowerCase()]) {
                try {
                    x = dimmi(k);
                    break;
                }
                catch (_) { }
            }
            if (!x) {
                q.ign.push(m[1].toLowerCase());
                continue;
            }
            q.f *= Math.pow(x.f, e);
            if (pezzi.length === 1 && e === 1)
                q.o = x.o || 0;
            else if (x.o)
                throw new Error('°C e °F dentro un’unità composta: usa K');
            x.d.forEach((y, i) => { q.d[i] += y * e; });
        }
        return q;
    }
    const fisica = (q) => q.d.some(Boolean), stesse = (a, b) => a.d.every((x, i) => x === b.d[i]);
    function cifre(x) {
        const a = Math.abs(x);
        if (!a)
            return '0';
        if (Math.abs(x - Math.round(x)) < 1e-9 * a && a < 1e6)
            return String(Math.round(x));
        if (a >= 1e6 || a < 1e-3) {
            const [m, e] = x.toExponential(3).split('e');
            return String(+m).replace('.', ',') + '·10' + alto(String(+e));
        }
        return String(+x.toPrecision(4)).replace('.', ',');
    }
    const unit = (u) => u.trim().replace(/^1 ?\/ ?([^/]+)$/, (_, x) => x.replace(/[()]/g, '').split('*').map(z => /\^/.test(z) ? z.replace('^', '^-') : z + '^-1').join('*')).replace(/\^\(?(-?\d+)\)?/g, (_, n) => alto(n)).replace(/\s*\*\s*/g, '·'), misura = (v, u) => cifre(v) + (u.trim() ? (/^[°%]$/.test(u.trim()) ? '' : ' ') + unit(u) : '');
    function letture(s) {
        s = s.replace(/[\s'’]/g, '').replace(/−/g, '-');
        const v = s.lastIndexOf(','), p = s.lastIndexOf('.');
        if (v >= 0 && p >= 0)
            return [+(v > p ? s.replace(/\./g, '').replace(',', '.') : s.replace(/,/g, ''))];
        if ((s.match(/,/g) || []).length > 1)
            return [+s.replace(/,/g, '')];
        if ((s.match(/\./g) || []).length > 1)
            return [+s.replace(/\./g, '')];
        return /^[+-]?[1-9]\d{0,2}[.,]\d{3}$/.test(s) ? [+s.replace(',', '.'), +s.replace(/[.,]/, '')] : [+s.replace(',', '.')];
    }
    const NUM = /^([+\-−]? ?(?:\d(?:(?:[\d.,'’]| (?=\d{3}(?!\d)))*\d)?|[.,]\d+)) ?(?:[x×·*] ?10 ?(?:\^ ?\(?([+\-−]?\d+)\)?|([⁺⁻]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)|([+\-−]\d+))|e([+\-−]?\d+)(?![a-z]))? ?(?:\/ ?(\d+(?:[.,]\d+)?))? ?(.*)$/i;
    const PRIMA = /^(?:[^=≈]*[=≈])? ?(?:circa|all['’]incirca|ca\b\.?|about|around|roughly|approx(?:imately|\.)?|[~∼])? ?/i, DOPO = / ?(?:\b(?:circa|about|approx|ca)\b)?[ .;!]*$/i;
    function leggi(t) {
        let val = '';
        t = t.slice(0, 2000).replace(/\s+/g, ' ').trim().slice(0, 200).replace(PRIMA, '').replace(/^([+\-−]?) ?([€$£]) ?/, (_, s, c) => { val = c; return s; });
        const m = NUM.exec(t.replace(/^([+\-−]? ?)10 ?(?=\^|[⁻⁰¹²³⁴⁵⁶⁷⁸⁹])/, '$11*10'));
        if (!m)
            return null;
        const k = Math.pow(10, +basso((m[2] || m[3] || m[4] || m[5] || '0').replace(/−/g, '-').replace(/[⁺+]/g, ''))), den = m[6] ? letture(m[6])[0] : 1;
        const v = letture(m[1]).map(x => x * k / den).filter(isFinite);
        return v.length ? { v, u: m[7].replace(DOPO, '') || val } : null;
    }
    const GRECHE = { α: 'alpha', β: 'beta', γ: 'gamma', δ: 'delta', ε: 'epsilon', η: 'eta', θ: 'theta', κ: 'kappa', λ: 'lambda', µ: 'mu', μ: 'mu', ν: 'nu', ρ: 'rho', σ: 'sigma', τ: 'tau', φ: 'phi', χ: 'chi', ψ: 'psi', ω: 'omega', Γ: 'Gamma', Δ: 'Delta', Θ: 'Theta', Λ: 'Lambda', Π: 'Pi', Σ: 'Sigma', Φ: 'Phi', Ψ: 'Psi', Ω: 'Omega', ℓ: 'l' };
    const nome = (s) => s.replace(/[{}]/g, '').replace(/[₀₁₂₃₄₅₆₇₈₉]/g, c => String(GIU.indexOf(c))).replace(/[\u0391-\u03c9µℓ]/g, c => GRECHE[c] || c).replace(/×/g, '*').replace(/÷/g, '/').replace(/\blog_?10\b/g, 'log').replace(/\barc(?=(?:sin|cos|tan)\b)/g, 'a');
    const LET = 'A-Za-zÀ-ÖØ-öø-ÿ_', ID = RegExp('[' + LET + 'π][' + LET + '0-9]*', 'g'), SIMB = RegExp('^[' + LET + '][' + LET + '0-9]*$'), COST = /^(?:pi|π|e)$/;
    let rad_;
    const RAD = () => rad_ || (rad_ = { ...Calcolo.FUN, sin: Math.sin, sen: Math.sin, cos: Math.cos, tan: Math.tan, tg: Math.tan, asin: Math.asin, acos: Math.acos, atan: Math.atan, rad: x => x }), funz = (n) => Object.keys(RAD()).includes(n.toLowerCase());
    const unitaDi = (p, n) => [...p.dati, ...p.passi].find(x => nome(x.n) === n)?.u, inGradi = (u = '') => { const q = unita(u); return !fisica(q) && Math.abs(q.f - Math.PI / 180) < 1e-9; };
    const TRIG = '\\b(?:sin|cos|tan|sen|tg)(?:\\^\\d+)? ?\\(', usa = (p, f, c) => (f.match(ID) || []).some(y => c(unitaDi(p, y)));
    function pronta(p, x) {
        const f = nome(x.f);
        if (!inGradi(x.u) && !usa(p, f, inGradi))
            return f;
        const g = (s) => s.replace(/(?<![\w.,])(45|90|180|270|360)(?![\w.,]|\*gr_)/g, '($1*gr_)'), y = f.replace(RegExp('(' + TRIG + ')([^()]*)(?=\\))', 'g'), (_, a, b) => a + g(b.replace(/(^|[+-]) *(\d+(?:[.,]\d+)?) *(?=[+-]|$)/g, '$1($2*gr_)')));
        return inGradi(x.u) || usa(p, f.replace(RegExp(TRIG + '[^()]*\\)', 'g'), ''), inGradi) ? g(y) : y;
    }
    function conto(p, o = {}) {
        const v = { gr_: Math.PI / 180 }, off = o.off !== false && !o.nudo ? 1 : 0, lam = o.lam || (() => 1), k = (q) => o.nudo ? 1 : q.f;
        for (const x of p.dati) {
            const q = unita(x.u);
            v[nome(x.n)] = (x.v * k(q) + off * q.o) * lam(q.d);
        }
        return p.passi.map(x => { const q = unita(x.u), y = v[nome(x.n)] = Calcolo.valuta(pronta(p, x), v, RAD()); return (y / lam(q.d) - off * q.o) / k(q); });
    }
    const PEZZI = /[\p{L}_][\p{L}\p{N}_]*|\d+(?:[.,]\d+)?|\S/gu;
    function doppia(f) {
        const t = [...f.matchAll(PEZZI)].map(m => ({ s: m[0], i: m.index, e: m.index + m[0].length })), apre = (k) => !!t[k] && /^[\p{L}\d_(√]/u.test(t[k].s);
        const fatt = (k) => {
            const s = t[k]?.s;
            if (!s)
                return k;
            if (s === '-' || s === '+')
                return fatt(k + 1);
            if (s === '(') {
                let n = 0;
                do {
                    n += t[k].s === '(' ? 1 : t[k].s === ')' ? -1 : 0;
                    k++;
                } while (n && t[k]);
            }
            else
                k = s === '√' || funz(nome(s)) ? fatt(k + (t[k + 1]?.s === '^' ? 3 : 1)) : k + 1;
            return t[k]?.s === '^' ? fatt(k + 1) : k;
        };
        for (let k = 1; k < t.length; k++) {
            const j = fatt(k + 1);
            if (!/[/÷]/.test(t[k].s) || !apre(j))
                continue;
            if (/^\d/.test(t[k - 1].s) && (k < 2 || /^[-+*(]$/.test(t[k - 2].s)) && /^\d/.test(t[k + 1].s) && j === k + 2 && (t[j].i > t[k + 1].e || t[j].s === '('))
                continue;
            let z = j;
            while (apre(z))
                z = fatt(z);
            return [f.slice(0, t[j].i) + '*' + f.slice(t[j].i), f.slice(0, t[k + 1].i) + '(' + f.slice(t[k + 1].i, t[z - 1].e) + ')' + f.slice(t[z - 1].e)];
        }
        return null;
    }
    const DUE = (f) => '«' + f + '» si legge in due modi: metti le parentesi';
    const SCALE = [1.7, 2.3, 1.3, 1.9, 2.9, 3.1], vicino = (a, b) => Math.abs(a - b) <= 1e-6 * Math.max(Math.abs(a), Math.abs(b), 1e-300);
    function esamina(p, q = '') {
        if (!p || !Array.isArray(p.dati) || !Array.isArray(p.passi) || !p.dati.length || p.dati.length > 10 || !p.passi.length || p.passi.length > 6)
            return ['servono dati e 1-6 passaggi'];
        if (p.dati.some(x => !x || typeof x.v !== 'number' || !isFinite(x.v) || typeof x.n !== 'string' || typeof x.u !== 'string') || p.passi.some(x => !x || [x.n, x.f, x.u, x.t].some(y => typeof y !== 'string') || x.f.length > 120))
            return ['dati scritti male'];
        const noti = new Set();
        for (const x of [...p.dati, ...p.passi]) {
            const n = nome(x.n);
            if (!SIMB.test(n) || n === 'pi' || funz(n) || noti.has(n))
                return ['il simbolo «' + x.n + '» non va bene o è ripetuto'];
            const m = x.f === undefined ? [] : (nome(x.f).match(ID) || []).filter(y => !noti.has(y) && !COST.test(y) && !funz(y));
            if (m.length)
                return ['nella formula «' + x.f + '» manca il dato «' + m[0] + '»'];
            noti.add(n);
        }
        try {
            for (const x of p.passi) {
                if (doppia(x.f))
                    return [DUE(x.f)];
                const f = nome(x.f);
                if (cento(p, x, q) !== x.f)
                    return [CONV];
                const m = RegExp(TRIG + ' *([\\w.,]+) *\\)').exec(f);
                if (m && !inGradi(x.u) && !usa(p, f, inGradi) && (+m[1] || p.dati.some(d => nome(d.n) === m[1] && !d.u.trim())))
                    return ['l’angolo «' + m[1] + '» è senza unità: ° o rad?'];
            }
            const y = conto(p), pari = (z) => z.every((a, i) => vicino(a, y[i]));
            const lam = (d) => d.reduce((a, e, i) => a * Math.pow(SCALE[i], e), 1), k = conto(p, { lam }).findIndex((a, i) => !vicino(a, y[i]));
            if (k >= 0)
                return ['nella formula «' + p.passi[k].f + '» le unità non danno «' + p.passi[k].u + '»: correggi formula o unità'];
            if (!pari(conto(p, { off: false })))
                return ['temperatura in °C dentro una formula: usa K, anche per le differenze'];
            const r = Math.abs(y[y.length - 1]);
            if (!(r > 1e-30 && r < 1e30))
                return ['il risultato è zero o fuori misura'];
            return [];
        }
        catch (e) {
            return [e.message];
        }
    }
    const ultimo = (p) => p.passi[p.passi.length - 1], scarto = (p) => typeof p.toll === 'number' && p.toll >= 0 && p.toll <= .1 ? p.toll : TOLL;
    const mezzo = (p) => { const q = unita(ultimo(p).u); return q.o ? .5 / q.f : 0; };
    const conta = (p, y) => { const q = unita(ultimo(p).u); return !fisica(q) && !!q.ign.length && !/[€$£]|eur/i.test(ultimo(p).u) && Number.isInteger(+y.toFixed(9)); };
    const nota = (p) => {
        const y = conto(p).pop(), u = fisica(unita(ultimo(p).u));
        return (u ? 'Numero e unità di misura. ' : '') + (conta(p, y) ? 'Serve il numero esatto.' : mezzo(p) > scarto(p) * Math.abs(y) ? 'Si accetta uno scarto di ' + cifre(mezzo(p)) + ' ' + ultimo(p).u + '.' : 'Si accetta uno scarto del ' + String(+(scarto(p) * 100).toFixed(1)).replace('.', ',') + '%.') + (u ? ' Vale ogni unità equivalente.' : '');
    };
    const sua = (u, p) => { const o = unita(ultimo(p).u).o === 273.15; return o && /^\s*c\s*$/i.test(u) || (o || p.diff) && /^\s*(?:°|grad[oi]|degrees?)\s*$/i.test(u) ? '°C' : u; };
    const ogni = (t) => Array.from(t.matchAll(/(?: (?:ogni|per|su|in|every|each|out of) |(?<=[a-z\d]) ?\/ ?)(?=\d)/gi)).map(m => ({ i: m.index, su: /su|in|out/i.test(m[0]), n: Math.max(...leggi(t.slice(m.index + m[0].length)).v) }));
    const base = (q, p) => { const y = conto(p).pop(), l = ogni(q); return p.dati.find(x => x.v >= 100 && l.some(z => z.n === x.v) && !fisica(unita(x.u)) && vicino(conto({ ...p, dati: p.dati.map(d => d === x ? { ...d, v: 2 * d.v } : d) }).pop(), 2 * y))?.v; };
    function sente(t, p) {
        t = t.slice(0, 2e3).replace(/\s+/g, ' ').slice(0, 200);
        const b = p.base, m = b && ogni(t).find(x => x.n === b || Number.isInteger(Math.log10(b))), s = leggi(t), r = m ? leggi(t.slice(0, m.i)) : s;
        if (m && r)
            r.v = r.v.map(v => v * b / m.n).concat(s.v[0] === r.v[0] ? [] : s.v);
        const n = !b && conta(p, conto(p).pop()) && ogni(t).find(x => x.su && p.dati.some(d => d.v === x.n && !fisica(unita(d.u)))), c = n && leggi(t.slice(0, n.i));
        return c && Math.max(...c.v) <= n.n ? c : r;
    }
    function manca(t, p) {
        const r = sente(t, p), a = unita(ultimo(p).u);
        if (!r)
            return fisica(a) ? 'Scrivi un numero con la sua unità di misura.' : 'Scrivi un numero.';
        if (!fisica(a))
            return '';
        if (!r.u)
            return 'Aggiungi l’unità di misura.';
        try {
            const b = unita(r.u), x = b.ign.find(y => !a.ign.includes(y));
            return x ? 'Non riconosco l’unità «' + x + '».' : '';
        }
        catch (_) {
            return 'Non riconosco l’unità «' + r.u + '».';
        }
    }
    function valuta(t, p) {
        const r = sente(t, p), y = conto(p), fine = y[y.length - 1], ul = ultimo(p), a = unita(ul.u);
        if (!r)
            return { ok: false, motivo: '' };
        let b;
        try {
            b = unita(sua(r.u, p));
        }
        catch (_) {
            return { ok: false, motivo: 'Non riconosco l’unità «' + r.u + '».' };
        }
        if (!stesse(a, b))
            return { ok: false, motivo: 'L’unità «' + unit(r.u) + '» misura un’altra grandezza: qui serve «' + unit(ul.u) + '» o una equivalente.' };
        const nuda = !r.u.trim() || b.ign.length > 0 && b.f === 1 && !fisica(b), sue = r.v.flatMap(v => nuda && !fisica(a) ? inGradi(ul.u) ? [v] : [v, v / a.f] : [(v * b.f + (p.diff ? 0 : b.o) - a.o) / a.f]);
        const sc = conta(p, fine) ? 1e-6 : Math.max(scarto(p) * Math.abs(fine), mezzo(p), 1e-12 * Math.abs(fine)), come = (z, k = 1) => sue.some(v => Math.abs(v - z) <= Math.max(sc * k, 1e-9 * Math.abs(z)));
        if (come(fine))
            return { ok: true, motivo: '' };
        if (come(-fine))
            return { ok: false, motivo: 'Il valore è giusto, il segno no.' };
        const vic = (z) => r.v.some(v => Math.abs(v - z) <= scarto(p) * Math.abs(z)), j = y.slice(0, -1).findIndex(vic);
        if (j >= 0)
            return { ok: false, motivo: 'Ti sei fermato al passaggio ' + (j + 1) + ' di ' + y.length + ': da lì manca ancora un conto.' };
        let nudo = NaN;
        try {
            nudo = conto(p, { nudo: true }).pop();
        }
        catch (_) { }
        if (vic(nudo))
            return { ok: false, motivo: 'Il conto è fatto senza convertire le unità: prima porta i dati in unità coerenti.' };
        const l = sue.map(v => Math.log10(v / fine)).find(x => isFinite(x) && Math.abs(x - Math.round(x)) < .009);
        if (l !== undefined)
            return { ok: false, motivo: 'Le cifre sono giuste, la potenza di dieci no: controlla la virgola e i prefissi delle unità.' };
        if (!conta(p, fine) && come(fine, 4))
            return { ok: false, motivo: 'Ci sei quasi: arrotonda solo alla fine.' };
        return { ok: false, motivo: '' };
    }
    const bella = (f) => f.replace(/(\d)\.(?=\d)/g, '$1,').replace(/\bsqrt\b\s*/g, '√').replace(/\bpi\b/g, 'π').replace(/\^\(?(-?\d+)\)?(?![\d.,])/g, (_, n) => alto(n)).replace(/\s*([*/+])\s*/g, (_, c) => c === '*' ? ' · ' : ' ' + c + ' ').replace(/(?<=[\p{L}\w)§⁰-⁹²³¹])\s*-\s*/gu, ' − ');
    const simb = (n) => n.replace(/_\{?([^_{}]+)\}?/g, '_{$1}');
    function riga(p, i, y = conto(p)) {
        const x = p.passi[i], val = new Map();
        p.dati.forEach(d => val.set(nome(d.n), misura(d.v, d.u)));
        p.passi.slice(0, i).forEach((d, k) => val.set(nome(d.n), misura(y[k], d.u)));
        const segni = [];
        const numeri = bella(nome(x.f).replace(ID, z => val.has(z) ? '§' + (segni.push(val.get(z)) - 1) + '§' : z)).replace(/§(\d+)§/g, (_, k) => /^[\d,]+$/.test(segni[+k]) ? segni[+k] : '(' + segni[+k] + ')');
        return simb(x.n) + ' = ' + bella(simb(x.f)) + (numeri === bella(x.f) ? '' : ' = ' + numeri) + ' = ' + misura(y[i], x.u);
    }
    const titolo = (p, i) => p.passi[i].t.trim() || 'Calcola ' + p.passi[i].n + '.';
    function passiHtml(p, visti, fmt) {
        const n = p.passi.length, y = conto(p);
        return '<div class="qz-tappe"><ol>' + p.passi.slice(0, visti).map((_, i) => '<li tabindex="-1"><p>' + fmt(titolo(p, i)) + '</p><p class="qz-conto">' + fmt(riga(p, i, y)) + '</p></li>').join('') + '</ol>'
            + (visti < n ? '<button type="button" class="btn" data-az="passo">Passaggio ' + (visti + 1) + ' di ' + n + '</button>' : '') + '</div>';
    }
    const risposta = (p) => misura(conto(p).pop(), ultimo(p).u);
    const testo = (x) => typeof x === 'string' || typeof x === 'number' ? String(x).replace(/\s*⟨\d+⟩/g, '').replace(/\s+/g, ' ').trim() : '';
    const regola = (n) => '\nScrivi anche ' + n + (n === 1 ? ' problema' : ' problemi') + ' CON CALCOLO, in un elenco a parte dello stesso JSON: "problemi":[{"applicazione","q","dati":[{"n","v","u"}],"passi":[{"t","n","f","u"}],"s","r"}]. '
        + 'Si risolve con formule o proporzioni che stanno nelle FONTI. "q" = una situazione concreta con tutti i dati, la grandezza da trovare e in quale unità, senza il risultato. '
        + '"dati": "n" = simbolo (v_0, theta), "v" = numero, "u" = unità, "" se non c\'è; anche le costanti e i numeri del testo che entrano nel conto (pure 10000 o 0,01) sono dati, con la loro unità, tranne π ed e, già noti: nelle formule scrivi pi ed e. '
        + '"passi" = da 1 a 4: "t" = che cosa si fa e perché, senza numeri; "n" = simbolo trovato; "f" = formula con i soli simboli dei dati e dei passi prima, * sempre scritto, denominatore fra parentesi, con + - * / ^ ( ) sqrt sin cos tan asin acos atan ln log exp; "u" = unità del risultato. L\'ultimo passo è la risposta. '
        + 'NON scrivere i risultati: li calcola l\'app, che scarta le formule con unità non coerenti. Unità come kg*m/s^2; angoli in ° o rad e percentuali in %: li converte l\'app, niente pi/180 né 100 nelle formule; temperature in K. "s" = i numeri delle frasi delle FONTI con formula o regola. '
        + 'Se le FONTI non danno niente da calcolare, scrivi meno problemi.';
    function messaggi(m, n) {
        return m.map(x => x.role === 'user' ? { ...x, content: x.content.replace('Scrivi  (prima le multiple).', 'Nessuna multipla: "domande":[].').replace('\n\nFONTI:\n', () => regola(n) + '\n\nFONTI:\n') } : x);
    }
    function schema(base, solo) {
        const T = { type: 'string' }, x = JSON.parse(JSON.stringify(base)), ogg = (p) => ({ type: 'object', required: Object.keys(p), properties: p });
        x.properties.problemi = { type: 'array', items: { type: 'object', required: ['q', 'dati', 'passi', 's'], properties: { applicazione: T, q: T, r: T, s: { type: 'array', items: { type: 'integer' } },
                    dati: { type: 'array', items: ogg({ n: T, v: { type: 'number' }, u: T }) }, passi: { type: 'array', items: ogg({ t: T, n: T, f: T, u: T }) } } } };
        if (solo)
            delete x.properties.domande;
        x.required = x.required.filter(k => !solo || k !== 'domande').concat('problemi');
        return x;
    }
    function daAI(j, n, cita) {
        return (Array.isArray(j?.problemi) ? j.problemi : []).filter(d => d && typeof d === 'object').slice(0, n).map(d => ({ q: testo(d.q), r: testo(d.r) || undefined, applicazione: d.applicazione, t: 'fill', lv: 'Problema', e: [], ew: [], a: [], cit: cita(d.s),
            num: forma(d) }));
    }
    function forma(x) {
        const l = (y) => (Array.isArray(y) ? y : []).filter(z => z && typeof z === 'object'), u = (y) => testo(y).replace(/^(?:-|nessuna|none|adimensionale)$/i, '');
        return { dati: l(x.dati).map(d => ({ n: testo(d.n), v: typeof d.v === 'number' ? d.v : leggi(testo(d.v))?.v[0] ?? NaN, u: u(d.u) })), passi: l(x.passi).map(d => ({ t: testo(d.t), n: testo(d.n), f: testo(d.f).replace(/^[^=]*=\s*/, ''), u: u(d.u) })), ...(typeof x.toll === 'number' ? { toll: x.toll } : {}) };
    }
    const NUMERO = /\d(?:[\d.,]*\d)?(?:\s*[·x×*]\s*10\s*(?:\^\s*-?\d+|[⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+))?/g, numeriDi = (s) => Array.from(s.matchAll(NUMERO)).flatMap(m => leggi(m[0])?.v || []);
    function dopo(r) {
        for (let giri = 0; giri < 4; giri++) {
            const w = r.slice(0, 60).replace(/^\s*-?\s*/, '').split(/[;:!?]|[,.](?=\s|$)|\)(?=\s)|\s(?:e|ed|o|a|ad|and|or|to|con|with|in|di|da|of|from|at|si|è|is)\s/)[0].trim().split(/\s+/).slice(0, 5);
            for (let n = w.length; n; n--) {
                let u = w.slice(0, n).join(' ').replace(/[.,]+$/, '');
                if ((u.match(/\(/g) || []).length > (u.match(/\)/g) || []).length)
                    u += ')';
                if (!/^[\d(]/.test(u))
                    try {
                        const q = unita(u);
                        if (u && !q.ign.length && (fisica(q) || q.f !== 1 || /^rad/.test(u)))
                            return q;
                    }
                    catch (_) { }
            }
            const l = /^\s*(?:°C?\s*)?(?:,|;|e|ed|o|a|ad|and|or|to|[-–])\s*[+\-−]?\d[\d.,]*(?=\D)/.exec(r);
            if (!l)
                return null;
            r = r.slice(l[0].length);
        }
        return null;
    }
    function nelTesto(q, d) {
        const a = unita(d.u), fi = fisica(a), vic = (x, y) => Math.abs(Math.abs(x) - Math.abs(y)) <= .006 * Math.abs(y);
        let no = 0;
        for (const m of q.matchAll(NUMERO)) {
            const v = leggi(m[0])?.v || [], b = dopo(q.slice(m.index + m[0].length));
            if (!fi && a.f === 1 ? v.some(x => vic(x, d.v)) : b && stesse(a, b) && v.some(x => vic(x * b.f + b.o, d.v * a.f + a.o) || (fi || b.f !== 1) && vic(x * b.f, d.v * a.f)) || !fi && !b && v.some(x => vic(x, d.v * a.f)))
                return 1;
            if (b && stesse(a, b) && v.some(x => vic(x, d.v)) && !vic(a.f, b.f))
                no = -1;
        }
        return no;
    }
    function chiesta(q) {
        const s = q.slice(0, q.lastIndexOf('?') + 1).split(/(?<=[.!?])\s+(?=\S)/).pop() || '';
        for (const [re, forse] of [[/\bin\s+([^?,;]{1,30}?)\s*\?$/, false], [/,\s*in\s+([^?,;]{1,30}),/, false], [/(?:quant[ie]|how many)\s+((?:cubic\s+|square\s+)?\S+(?:\s+(?:cub|quadr)\S*)?(?:\s+(?:al|all|per)\S*\s+\S+)?)/i, true]]) {
            const u = re.exec(s)?.[1].replace(/^(?:gradi|degrees)\s+(?=[CF]|celsius)/i, '°').replace(/^°celsius/i, '°C');
            if (!u)
                continue;
            try {
                const x = unita(u);
                if (!x.ign.length && (fisica(x) || x.f !== 1))
                    return { u: u.replace(/^\p{L}+$/u, simbolo), forse: forse || /^[AC]$/.test(u) };
            }
            catch (_) { }
        }
        return null;
    }
    const CENTI = /(?<![\w.,])(?:100|10000|0[.,]01|0[.,]0001|10 ?\^ ?\(?-?[24]\)?)(?![\w.,])/g, CONV = 'togli il 100 o mettilo fra i dati';
    const volte = (z) => ({ 100: 1, 10000: 2, '0.01': -1, '0.0001': -2, '10^4': 2 })[z.replace(/\s/g, '').replace(',', '.')] || 0;
    function cento(p, x, q) {
        const cs = (nome(x.f).match(CENTI) || []).map(z => 100 ** volte(z)), pc = (u) => u !== undefined && unita(u).f === .01, pct = (z) => (nome(z).match(ID) || []).filter(n => pc(unitaDi(p, n))).length, esce = pc(x.u);
        if (!cs.length || !esce && !pct(x.f))
            return x.f;
        if (doppia(x.f))
            return null;
        const ha = (l, v) => l.some(y => vicino(y, v)), dati = p.dati.map(d => pc(d.u) ? d.v / 100 : d.v);
        const nel = numeriDi(q.replace(/(\d)\s(?=\d{3}(?!\d))/g, '$1').replace(/per ?cento?\w*/gi, '%').replace(/(?<![\d.,])1 ?%/g, ha(dati, .01) ? '' : ' 0.01 ').replace(/\b(?:cento|hundred)\b/gi, ' 100 ').replace(/\b(?:diecimila|ten thousand)\b|10 ?(?:\^ ?4|⁴)(?!\d)/gi, ' 10000 '));
        const f = x.f.replace(/(?<![\p{L}\p{N}_)^/]\s*)\(([^()+-]*)\)(?!\s*\^)/gu, '$1');
        let fissi = 0;
        const g = f.replace(/\(\s*100\s*([+-][^()+-]+)\)\s*\/\s*100\b/g, '(1$1)').replace(/\b100\s*\/\s*\(\s*100\s*([+-][^()+-]+)\)/g, '1/(1$1)').replace(/[^()+-]+/g, (y, da, tutto) => {
            const w = y.split(/([*/])/), su = tutto.slice(0, da), l = [];
            let s = esce && su.split('(').length === su.split(')').length ? -1 : 0, c = 0;
            w.forEach((z, i) => { if (i % 2)
                return; const v = w[i - 1] === '/' ? -1 : 1, k = volte(z) * v; if (k) {
                c += k;
                l.push(k);
            }
            else
                s += pct(z) * v; });
            if (c && c === -s)
                return w.map((z, i) => !volte(w[i + i % 2]) ? z : i ? '' : '1').join('').replace(/^\s*1\s*\*\s*/, '');
            fissi += l.filter(k => k * s > 0).length;
            return y;
        });
        if (g === f)
            return fissi === cs.length && cs.every(k => ha(nel, k)) ? x.f : null;
        if (cs.some(k => ha(nel, k) || ha(nel, 1 / k) && !ha(dati, 1 / k)))
            return null;
        const i = p.passi.indexOf(x), y = conto({ ...p, passi: p.passi.slice(0, i) }), prova = (f, u) => conto({ dati: [...p.dati, ...p.passi.slice(0, i).map((z, k) => ({ n: z.n, v: y[k], u: z.u }))].map((d, k) => ({ ...d, v: d.v * (1.03 + k / 50), u: u(d.u) })), passi: [{ ...x, f, u: u(x.u) }] })[0];
        return vicino(prova(g, u => u), prova(x.f, u => pc(u) ? '' : u)) ? g : null;
    }
    const DIFF = /di quant[oi]|differenza|variazione|salto termico|by how (?:much|many)|difference|(?:temperature|thermal) (?:rise|increase|drop|change)|(?:change|rise|increase|drop) in temperature/i;
    function ripara(d) {
        const p = d.num, pi = (x) => x.replace(/(?<![\wÀ-ÿ])pi ?greco(?![\wÀ-ÿ])/gi, 'pi');
        p.dati = p.dati.filter(x => { const n = nome(pi(x.n)).trim(), k = /^(?:pi|π)$/i.test(n) ? Math.PI : n === 'e' ? Math.E : 0; if (!k || Math.abs(x.v - k) > .002 || !/^(?:rad)?$/.test(x.u.trim()))
            return true; if (n !== 'e')
            for (const y of p.passi)
                y.f = pi(y.f).replace(/(?<![\wÀ-ÿ])PI(?![\wÀ-ÿ])/gi, 'pi'); return false; });
        for (const x of p.passi) {
            const f = cento(p, x, d.q);
            if (f === null)
                return CONV;
            x.f = f;
        }
        for (const x of p.dati)
            if (!x.u.trim() && p.passi.some(y => RegExp(TRIG + ' *' + nome(x.n) + ' *\\)').test(nome(y.f))) && nelTesto(d.q, { ...x, u: '°' }) > 0 && dopoDi(d.q, x.v))
                x.u = '°';
        for (const [i, x] of p.passi.entries())
            for (let n = 0; n < 4; n++) {
                const f = x.f, z = doppia(f);
                if (!z)
                    break;
                const [a, b] = z.map(y => { x.f = y; return !esamina({ ...p, passi: p.passi.slice(0, i + 1) }, d.q).length; });
                x.f = a === b ? f : a ? z[0] : z[1];
                if (a === b)
                    return DUE(f);
            }
        const c = chiesta(d.q), u = ultimo(p), a = unita(u.u), k = (q) => q.d.every((e, i) => e === (i === 4 ? 1 : 0));
        p.diff = k(a) && !a.o && (/^(?:Delta|d(?=T))/.test(nome(u.n)) || DIFF.test(d.q));
        if (!p.diff)
            delete p.diff;
        p.base = base(d.q, p);
        if (p.base) {
            if (/^\s*1? ?\//.test(u.u))
                u.u = '';
        }
        else
            delete p.base;
        if (c) {
            const b = unita(c.u);
            if (!stesse(a, b))
                return c.forse ? '' : 'il testo chiede «' + c.u + '», l’ultimo passaggio dà «' + u.u + '»';
            if (!a.ign.length && !p.diff && (!vicino(a.f, b.f) || a.o !== b.o))
                u.u = c.u;
        }
        return '';
    }
    const dopoDi = (q, v) => Array.from(q.matchAll(NUMERO)).some(m => leggi(m[0])?.v.includes(v) && dopo(q.slice(m.index + m[0].length)));
    function prepara(d) {
        const p = d.num;
        let no = p && Array.isArray(p.passi) && p.passi.length && Array.isArray(p.dati) ? '' : ' ';
        try {
            no = no || ripara(d);
        }
        catch (_) { }
        no = esamina(p, d.q)[0] || no;
        if (no)
            return ['problema con calcolo: ' + no];
        const y = conto(p), c = (a, v) => a.some(x => vicino(x, v) || Math.abs(x - v) <= .006 * Math.abs(v)), q = numeriDi(d.q), dati = p.dati.map(x => x.v), dove = p.dati.map(x => nelTesto(d.q, x)), manca = p.dati.filter((_, i) => !dove[i]), falso = p.dati[dove.indexOf(-1)];
        if (falso)
            return ['problema con calcolo: il dato è «' + misura(falso.v, falso.u) + '», il testo lo dà in un’altra unità'];
        if (c(q, Math.abs(y[y.length - 1])) && !c(dati.map(Math.abs), Math.abs(y[y.length - 1])))
            return ['problema con calcolo: il testo contiene già il risultato'];
        if (manca.length)
            d.q = d.q.replace(/\s*$/, '') + ' Dati: ' + manca.map(x => simb(x.n) + ' = ' + misura(x.v, x.u)).join('; ') + '.';
        p.passi.forEach(x => { if (numeriDi(x.t).some(v => !c(dati.concat(y, Math.PI), v) && !(Number.isInteger(v) && v < 10)))
            x.t = ''; });
        const r = risposta(p);
        if (!valuta(r, p).ok)
            return ['problema con calcolo: soluzione che non si rilegge'];
        d.a = [r, cifre(y[y.length - 1])];
        d.show = r;
        d.ew = [];
        d.lv = 'Problema';
        d.e = ['Dati: ' + p.dati.map(x => simb(x.n) + ' = ' + misura(x.v, x.u)).join('; ') + '.', ...p.passi.map((_, i) => titolo(p, i) + ' ' + riga(p, i, y)), 'In sintesi: ' + simb(ultimo(p).n) + ' = ' + r + '.'];
        return [];
    }
    const trovato = (t, p) => (t = t.slice(0, 2000).replace(/\s+/g, ' ')) && valuta(t, p).ok || Array.from(t.matchAll(/[-−]?\d/g)).some((m, i, l) => (!i || !/[\d.,]/.test(t[m.index - 1] || '')) && l.length < 60 && valuta(t.slice(m.index).split(/[;,.)]\s|\s(?:e|and|circa|cioè|perché)\s|$/)[0], p).ok);
    const ALTRO = 'contenuto: alla cieca viene ';
    const cieco = (t, p) => trovato(t, p) ? '' : ALTRO + '«' + t.slice(0, 60) + '», non «' + risposta(p) + '»';
    async function riconta(ds, esiti, chiedi) {
        const l = [...esiti].filter(([i, p]) => ds[i].num && p[0]?.startsWith(ALTRO)).map(([i]) => i);
        if (!l.length)
            return;
        try {
            const r = await chiedi([{ role: 'system', content: 'Risolvi problemi con calcolo, da zero e con attenzione ai conti. Rispondi in JSON.' }, { role: 'user', content: 'Per ogni problema scrivi la formula, converti i dati in unità coerenti, fai i conti un passaggio alla volta, poi il risultato con la sua unità. JSON: {"soluzioni":[{"i":numero,"conti":"…","risposta":"numero e unità"}]}.\n\n'
                        + l.map(i => 'PROBLEMA ' + i + ': ' + ds[i].q + '\nRegole della fonte: ' + (Array.isArray(ds[i].cit) ? ds[i].cit : []).map(c => typeof c === 'string' ? c : c?.t || '').join(' ')).join('\n\n') }]);
            for (const x of Array.isArray(r.j?.soluzioni) ? r.j.soluzioni : []) {
                const i = Number(x?.i), k = l.indexOf(i);
                if (k >= 0) {
                    l.splice(k, 1);
                    if (!cieco(testo(x.risposta), ds[i].num))
                        esiti.get(i).shift();
                }
            }
        }
        catch (_) { }
    }
    return { TOLL, unita, leggi, cifre, conto, esamina, nota, manca, valuta, passiHtml, risposta, riga, regola, messaggi, schema, daAI, forma, prepara, cieco, riconta };
})();
