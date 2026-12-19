"use strict";
const CantiereQuiz = (() => {
    const ART = "(?:(?:il|lo|la|i|gli|le|un|uno|una|a|an|the)\\s+|(?:l|un)['’]\\s*)";
    const ART0 = RegExp('^' + ART, 'i');
    const FUNZ = new Set(('il lo la i gli le un uno una di a da in con su per tra fra e o ma che non si è sono del della dei delle al alla nel nella come anche più '
        + 'the a an of to in on at by for with from and or but not is are was were be as that this which it its if so than then another other others each every same stesso stessa stessi stesse altro altra altri altre ogni ciascun ciascuno ciascuna').split(' '));
    const COP = "consist(?:e|ono) in|consists? of|è|sono|(?:viene|vengono|è|sono) (?:dett|chiamat|definit)[oaie]|si (?:chiama|chiamano|definisce|definiscono)|is|are|(?:is|are) (?:called|known as|defined as|termed)|refers? to";
    const NOME = "(?:si (?:chiama|chiamano)|(?:viene|vengono|è|sono) (?:dett|chiamat|denominat)[oaie]|prend(?:e|ono) il nome di|(?:is|are) (?:called|known as|termed|referred to as))";
    const AVANTI = RegExp('^([^,;:()]{3,60}?)\\s+(' + COP + ')\\s+(' + ART + ".+?)[.!…]?$", 'i');
    const INDIETRO = RegExp('^(' + ART + ".{10,}?)\\s+(" + NOME + ')\\s+([^,;:()]{2,50}?)\\s*(?:[.!…]|,\\s.*)?$', 'i');
    const NOMINATO = /(?:\b(?:not[oaie] come|denominat[oaie]|prend(?:e|ono) il nome di|known as|called|termed)|,\s*dett[oaie])\s+[«"“]?([A-Za-zÀ-ÿ][\wÀ-ÿ'’-]*(?:\s[A-Za-zÀ-ÿ][\wÀ-ÿ'’-]*){0,2}?)[»"”]?(?=[.,;:)]|\s(?:e|o|and|or|che|which|that|perché|because)\s|$)/gi;
    const PL = /^(?:sono|vengono|si chiamano|si definiscono|consistono|are|refer|prendono)\b/i;
    const NON_X = RegExp(String.raw `^(?:since|because|although|though|whereas|poiché|perché|sebbene|benché|mentre|explain|describe|calculate|note|notice|recall|remember|spiega|descrivi|calcola|ricorda|nota|osserva|thus|therefore|hence|quindi|dunque|inoltre|however|tuttavia|poi|now|ora|here|qui|also`
        + String.raw `|all|tutt[oaie]|quest[oaie]|quell[oaie]|ciò|ess[oaie]|tal[ei]|ognuno|ciascun[oa]?|these|those|they|there|he|she|we|you|what|who|one|both|such|se|quando|when|while|dove|where|also|maggiore|minore|more|less|most|nothing|niente|nulla)\b`, 'i');
    const X_REL = /\b(?:che|cui|chi|dove|which|that|who|whom|whose|where|when|non|not)\b/i;
    const NON_D = RegExp('^' + ART + "\\s*(?:altr[oaie]|another|other|esempi[oa]?|example|tipo di|kind of|type of|parte|part|modo|way|caso|case|cosa|thing|claim|fatto|fact|motivo|reason|problema|problem|uno|una|one)\\b", 'i');
    const NON_FRASE = /^(?:fig(?:ura|ure)?|tab(?:ella|le)?|grafico|graph|esempio|example|esercizio|exercise|problema|problem|domanda|question)\b\.?\s*\d|\?\s*$|_{3,}|\b(?:vedi|see|cfr)\b\.?\s+(?:fig|tab|cap|chap|sez|sec|par|p\.)|\b[\w-]+\.(?:org|com|net|edu|it)\b|•|obiettiv[oi] (?:di apprendimento|della sezione)|learning objectives|by the end of this/i;
    const ESEMPIO = /\b(?:per esempio|ad esempio|esempio|supponiamo|immagin\w+|consideriamo|se|for example|for instance|example|suppose|imagine|consider|if)\b/i;
    const RIF = /\s*\((?:[^()]*\b)?(?:fig(?:ura|ure)?|tab(?:ella|le)?|vedi|see|cfr|eq(?:uazione|uation)?|cap(?:itolo)?|chapter|sez(?:ione)?|section|§)\b[^()]*\)/gi;
    const STRUTTURA = /\b(?:fig(?:ura|ure)?|tab(?:ella|le)?|grafico|graph|cap(?:itolo)?|chapter|sez(?:ione)?|section|paragrafo|esercizio|exercise|esempio|example|appendice|appendix|eq(?:uazione|uation)?|§)\.?\s*\d/i;
    const INCOLLATO = /[a-zà-ÿ0-9-]\s(?:La|Il|Lo|Le|Gli|I|Un|Una|The|An?)\s[a-zà-ÿ]/;
    const DIPENDE = RegExp(String.raw `=|\(\d+(?:\.\d+)+\)|^\d+(?:\.\d+)+\s|^(?:pertanto|quindi|dunque|inoltre|infatti|tuttavia|così|perciò|allora|anche|ciò|quest[oaie]|quest['’]|tal[ei]|ess[oaie]|thus|therefore|hence|however|also|moreover|furthermore|this|these|that|those|it|they|such|then`
        + String.raw `|so|consideriamo|supponiamo|immaginiamo|consider|suppose|imagine|let|si (?:calcoli|determini|trovi|dimostri|stimi)|calcola(?:re)?|determina(?:re)?|trova(?:re)?|calculate|determine|find|compute|estimate|show)\b|\([a-h]\)\s*(?:,|e|ed|and)?\s*\([a-h]\)`, 'i');
    const CONTESTO = RegExp(String.raw `\b(?:ciò|quest[oaie]|quest['’]\w*|codest\w+|suddett\w+|predett\w+|infatti|invece(?! d)|tuttavia|per esempio|ad esempio|`
        + String.raw `this|these|those|such(?! as)|however|instead(?! of)|indeed|for (?:example|instance)|e\.g|we|our|you|your|`
        + String.raw `\w{2,}(?:iamo|eremo|iremo)|\w+rremo|siamo|saremo|avremo|potremo|dovremo|vedremo|faremo)(?![\wÀ-ÿ])|\((?:[a-h]|i{1,3}|iv)\)|[A-Za-zÀ-ÿ)]:\s*\d|^(?:design|see|try|use|list|draw|write|look|click|watch|read|progetta|prova|usa|elenca|disegna|scrivi|guarda|leggi)\s+(?:l['’]|\d|(?:the|an?|how|what|which|why|whether|your|il|lo|la|i|gli|le|una?|uno|come|quale|quali|perché|se)(?![\wÀ-ÿ]))|^(?:explore|observe|compare|predict|discuss|identify|esplora|osserva|confronta|prevedi|discuti|identifica)\s|^\d[\d.,]*\s*(?:[–-]\s*\d+\s*)?\(|\)\s*\d`, 'i');
    const pulisci = (s) => s.replace(/\*+|(?<=\s)_+|_+(?=\s)/g, '').replace(RIF, '').replace(/\s+/g, ' ').trim();
    const parole = (s) => s.split(' ').filter(Boolean).length;
    const n2 = (s) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[«»"“”‘’'*]/g, '').replace(/\s+/g, ' ').trim();
    const radice = (w) => { const l = n2(w); return l.length >= 6 ? l.slice(0, 5) : l; };
    const ASTRATTO = /[a-zà-ÿ]{3}(?:[st]ion|ity|ency|ism|[sz]ione|ità|enza|ismo)$/i;
    const maiuscola = (s) => s.charAt(0).toUpperCase() + s.slice(1);
    const minuscola = (s) => /^[A-Z][a-z]{0,3}['’]/.test(s) || FUNZ.has(s.split(/[\s'’]/)[0].toLowerCase()) && /^[A-ZÀ-Ý][a-zà-ÿ]*$/.test(s.split(/[\s'’]/)[0]) || /^[A-ZÀ-Ý][a-zà-ÿ]/.test(s) && !/[A-Z]/.test(s.slice(1)) ? s.charAt(0).toLowerCase() + s.slice(1) : s;
    const senzaPunto = (s) => s.replace(/[\s.!…:;,]+$/, '');
    const pagina = (f) => { const m = /pp?\.\s*[\dxivlc]+/i.exec(f || ''); return m ? ' (' + m[0] + ')' : ''; };
    function candidata(s) {
        const p = pulisci(s), w = parole(p);
        return w >= 8 && w <= 45 && /^[«"“(]?[A-ZÀ-Ý0-9]/.test(p) && /[.!…][»”"')\]]*$/.test(p) && !NON_FRASE.test(p)
            && (p.match(/[A-Za-zÀ-ÿ]/g) || []).length / p.length >= .6 && !/\s{3,}|\s[.,;:](?:\s|$)/.test(s) && !STRUTTURA.test(p) && !DIPENDE.test(p) && !INCOLLATO.test(p)
            && !CONTESTO.test(p) && (p.match(/[a-zà-ÿ0-9)]\s[A-ZÀ-Ý][a-zà-ÿ]/g) || []).length < 3;
    }
    function termine(y) {
        const w = y.split(' ');
        return y.length >= 3 && y.length <= 40 && w.length <= 4 && /^[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ'’ -]*[A-Za-zÀ-ÿ]$/.test(y) && !/^[A-Za-zÀ-ÿ]{1,4}['’]/.test(y) && w.some(z => z.length >= 4 || /^[A-Z]{2,6}$/.test(z))
            && !FUNZ.has(w[0].toLowerCase()) && !FUNZ.has(w[w.length - 1].toLowerCase()) && !NON_X.test(y);
    }
    function alternative(x) {
        const k = senzaPunto(x.replace(ART0, '').replace(/^[«"“]|[»"”]$/g, '').trim());
        const sig = /\(([^)]{2,30})\)\s*$/.exec(k), base = sig ? k.slice(0, sig.index).trim() : k;
        return [...base.split(/\s+(?:o|oppure|ovvero|or)\s+/i).map(y => y.replace(ART0, '').trim()), ...(sig ? [sig[1]] : [])].filter(y => y.length >= 2);
    }
    const PREP = { nel: 'il', nello: 'lo', nella: 'la', nei: 'i', negli: 'gli', nelle: 'le', "nell'": "l'", 'nell’': 'l’' };
    function definizione(s, minD = 4) {
        const t = pulisci(s).replace(/\b(consist(?:e|ono)) (?:in )?(nel|nello|nella|nei|negli|nelle|nell['’])\s*/gi, (m, v, a) => v + ' in ' + PREP[a.toLowerCase()] + (/['’]$/.test(a) ? '' : ' '));
        for (const p of [t, ...t.split(/[;:]\s+/).slice(1)]) {
            const d = def1(p, minD);
            if (d)
                return d;
        }
        return null;
    }
    function def1(p, minD = 4) {
        let m = AVANTI.exec(p), x = '', d = '', v = '', inv = false;
        if (m)
            [, x, v, d] = m;
        else if ((m = INDIETRO.exec(p))) {
            [, d, v, x] = m;
            inv = true;
        }
        else
            return null;
        const w = x.trim().split(' ');
        if (w.length % 2 === 0 && n2(w.slice(0, w.length / 2).join(' ')) === n2(w.slice(w.length / 2).join(' ')))
            x = w.slice(w.length / 2).join(' ');
        const alt = alternative(x);
        if (!alt.length || parole(x) > 6 || NON_X.test(x.trim()) || X_REL.test(x) || /\s(?:The|Il|La|Lo|Gli|Le|I|An?)\s/.test(x) || NON_D.test(d) || parole(d) < minD
            || /[=<>\d]/.test(d) || !termine(alt[0]))
            return null;
        return { x: alt[0], xs: x.trim().replace(/^[«"“]|[»"”]$/g, ''), d: senzaPunto(d), pl: PL.test(v), inv, alt };
    }
    function chiavi(frasi) {
        const k = new Map();
        const metti = (t) => { const y = senzaPunto(t.replace(ART0, '').trim()); if (termine(y))
            k.set(n2(y), y); };
        for (const s of frasi) {
            if (!s)
                continue;
            const d = definizione(s);
            if (d)
                d.alt.forEach(metti);
            for (const g of s.matchAll(/\*{2,3}([^*]{3,40}?)\*{2,3}/g))
                metti(g[1]);
            for (const g of pulisci(s).matchAll(NOMINATO))
                metti(g[1]);
        }
        return [...k.values()];
    }
    function distrattori(c, cand, q) {
        const R = radice(c.split(' ').pop() || c), Q = n2(q), wc = parole(c), su = n2(c).slice(-3), cap = /[A-Z]/.test(c.slice(1));
        const voti = cand.filter(y => {
            const Y = n2(y);
            return Y !== n2(c) && !FUNZ.has(Y) && !Y.includes(n2(c)) && !n2(c).includes(Y) && radice(y.split(' ').pop() || y) !== R
                && !y.split(' ').some(z => z.length > 3 && Q.includes(radice(z))) && Math.abs(parole(y) - wc) <= 2 && y.length >= c.length / 2 && y.length <= c.length * 2;
        })
            .map(y => [y, (parole(y) === wc ? 2 : wc === 1 ? -9 : 1) + (n2(y).slice(-3) === su ? 1 : 0) + (n2(y).slice(-1) === su.slice(-1) ? 1 : 0)
                - (/[A-Z]/.test(y.slice(1)) !== cap ? 2 : 0), Math.abs(y.length - c.length)])
            .filter(v => v[1] >= 2).sort((a, b) => b[1] - a[1] || a[2] - b[2]);
        const out = [];
        for (const [y] of voti)
            if (out.length < 4 && !out.some(z => radice(z) === radice(y)))
                out.push(y);
        return out;
    }
    const TEMPO = { hour: 'hours', day: 'days', week: 'weeks', year: 'years', ora: 'ore', anno: 'anni', mese: 'mesi' };
    const TITOLO = /\b(?:ESEMPIO|PROBLEMA|ESERCIZIO|SOLUZIONE|STRATEGIA|EXAMPLE|PROBLEM|EXERCISE|SOLUTION|STRATEGY|CASE STUDY|CASO CLINICO)\b|\s\d{1,3}\s+\.$/;
    const zona = (frasi, z = new Set()) => { frasi.forEach((s, n) => { if (s && TITOLO.test(s))
        for (let k = n; k <= n + (/\d\s+\.$/.test(s) ? 2 : 6); k++)
            z.add(k); }); return z; };
    const VALORE = /(?<![\w.,])(\d+(?:[.,]\d+)?)\s?(%|°[CF]|[a-zA-Zµ]{1,4}(?:\/[a-zA-Z]{1,4})?)(?![\w])/;
    function numerici(s) {
        const m = VALORE.exec(s);
        if (!m || ESEMPIO.test(s) || /×|\bx\s?10|\(\s*[A-Z]\s?\d\s*\)|\$/.test(s)
            || /(?:[–-]|\b10|\b[b-df-hj-np-tv-z])\s*$/i.test(s.slice(0, m.index)) || /^\s*(?:[–-]|[23](?![\d.,–-]))/.test(s.slice(m.index + m[0].length)) || /^[1-9]\d{0,2}[.,]\d{3}$/.test(m[1]) || FUNZ.has(m[2].toLowerCase()) || /^[A-Z][a-z]{2,}/.test(m[2]) || /\b(?:fig\w*|tab\w*|cap\w*|chapter|sez\w*|section|eq\w*|§|p)\.?\s*$/i.test(s.slice(Math.max(0, m.index - 14), m.index))
            || /\b(?:superior\w*|inferior\w*|maggior\w*|minor\w*|più|meno|oltre|sotto|sopra|almeno|massimo|minimo|fino|entro|tra|fra|above|below|over|under|more|less|greater|fewer|least|most|up to|maximum|minimum|within|between|exceed\w*|beyond)(?![\wÀ-ÿ])(?:\s+\S+){0,4}\s*$/i.test(s.slice(0, m.index))
            || /^\s*(?:\/\s*\d|(?:e|and|a|to|[–-])\s*(?:i\s|il\s|gli\s|le\s|l['’])?\s*\d)/i.test(s.slice(m.index + m[0].length)))
            return null;
        const x = Number(m[1].replace(',', '.')), dec = m[1].includes(',') ? ',' : '.', u = m[2] === '%' ? '%' : ' ' + m[2];
        if (!(x > 0) || /^\d{4}$/.test(m[1]) && x >= 1000 && x <= 2100)
            return null;
        const sg = Object.keys(TEMPO).find(k => k === m[2].toLowerCase() || TEMPO[k] === m[2].toLowerCase());
        const f = (y, r = +y.toPrecision(3)) => String(r).replace('.', dec) + (sg ? ' ' + (r === 1 ? sg : TEMPO[sg]) : u), c = f(x), o = [c];
        for (const y of [x * 2, x / 2, x * 3, x / 3, x * 4, x / 4, x * 1.5, x * 5]) {
            const z = f(y);
            if (o.length < 5 && !(u === '%' && y > 100) && !o.some(w => w.includes(z) || z.includes(w)))
                o.push(z);
        }
        return o.length === 5 ? { v: m[0], o } : null;
    }
    function passi(cosa, frasi, pag, n, corretta) {
        const dopo = frasi[n + 1] && pag[n + 1] === pag[n] && candidata(frasi[n + 1]) ? pulisci(frasi[n + 1]) : '';
        return ['Cosa chiede: ' + cosa, 'Il concetto: ' + pulisci(frasi[n]) + pagina(pag[n]),
            'Passaggio 1: ' + (dopo || 'confronta ogni opzione con la frase: solo «' + corretta + '» la rende vera.'), 'In sintesi: la risposta è «' + corretta + '».'];
    }
    const genere = (d) => {
        const w = d.replace(ART0, '').split(/[\s,;:()]+/).filter(z => z && !/ly$/i.test(z));
        let k = 0;
        if (/^(?:an?|the)\s/i.test(d))
            while (k < Math.min(5, w.length - 1) && !FUNZ.has(w[k + 1].toLowerCase()) && !/^(?:who|whose|used|often|known|called|such|like)$/i.test(w[k + 1]))
                k++;
        return radice(w[k] || '');
    };
    const radici = (s) => new Set(n2(s).split(/[^a-zà-ÿ0-9]+/).filter(w => w.length > 4 && !FUNZ.has(w)).map(radice));
    const simili = (a, b) => { const A = radici(a), B = radici(b); let n = 0; A.forEach(w => { if (B.has(w))
        n++; }); return n / Math.max(1, Math.min(A.size, B.size)); };
    const CONTRO = /^(?:non|not|no|senza|without|never|mai|piu|meno|more|less|maggior\w*|minor\w*|greater|smaller|higher|lower|larger|aument\w*|diminu\w*|increas\w*|decreas\w*)$/;
    const uguali = (a, b) => {
        if (simili(a, b) < .6)
            return false;
        const A = n2(a).split(/\W+/), B = n2(b).split(/\W+/);
        return ![...A.filter(w => !B.includes(w)), ...B.filter(w => !A.includes(w))].some(w => CONTRO.test(w));
    };
    const dentro = (x, q) => x.split(' ').some(z => z.length > 3 && n2(q).includes(radice(z)));
    function genera(frasi, pag, o = {}) {
        const out = [], K = chiavi(frasi), defs = [];
        const Z = zona(frasi);
        frasi.forEach((s, n) => { const d = s && !Z.has(n) && candidata(s) && definizione(s); if (d)
            defs.push([n, d]); });
        const c1 = (n) => pag[n] ? { t: frasi[n], f: pag[n] } : { t: frasi[n] }, cit = (n) => [c1(n)];
        const NX = new Map();
        defs.forEach(([n, d]) => { NX.set(n2(d.x), n); NX.set(d.d, n); });
        const riv = (n, alt) => { const r = [...new Set(alt.map(y => NX.get(y) ?? NX.get(n2(y))))].filter((j) => j !== undefined && j !== n).slice(0, 4).map(c1); return r.length ? { _riv: r } : {}; };
        const mcq = (tipo, n, q, c, alt, cosa, lv = 'Sbarramento', f = maiuscola) => {
            const op = [f(c), ...alt.map(f)];
            out.push({ t: 'mcq', lv, q, o: op, e: passi(cosa, frasi, pag, n, op[0]), ew: [], cit: cit(n), ...riv(n, alt), tipo, n });
        };
        const fatte = new Set(), DX = new Map(defs.map(([, d]) => [n2(d.x), d])), GX = new Map();
        for (const [, d] of defs)
            GX.set(n2(d.x), (GX.get(n2(d.x)) || new Set()).add(genere(d.d)));
        const cat = (x) => [...GX.get(n2(x)) || []].find(g => [...GX.values()].filter(v => v.has(g)).length >= 3);
        const pari = (e, f, l = 0, c = cat(e.x)) => !f || f !== e && f.pl === e.pl && !uguali(f.d, e.d) && (l ? !cat(f.x) || !!GX.get(n2(f.x))?.has(c || '') : !c || !!GX.get(n2(f.x))?.has(c));
        const quattro = (a, b) => [...a, ...b.filter(y => !a.some(z => radice(z) === radice(y)))].slice(0, 4);
        const fratelli = (x, q, e = DX.get(n2(x)), c = cat(x), K2 = K.filter(y => !c || !!GX.get(n2(y))?.has(c) || ASTRATTO.test(y) === ASTRATTO.test(x))) => e ? quattro(...[0, 1].map(l => distrattori(x, K2.filter(y => pari(e, DX.get(n2(y)), l)), q))) : distrattori(x, K2, q);
        for (const [n, d] of defs) {
            if (out.length >= (o.max || 1e9))
                break;
            if (defs.some(([, e]) => e !== d && uguali(e.d, d.d))) {
                fatte.add(n);
                continue;
            }
            const q1 = (d.pl ? 'Come si chiamano ' : 'Come si chiama ') + minuscola(d.d) + '?', a1 = dentro(d.x, q1) ? [] : fratelli(d.x, q1);
            if (a1.length === 4) {
                mcq('T1', n, q1, d.x, a1, 'il termine che corrisponde alla definizione.');
                fatte.add(n);
                continue;
            }
            if (d.inv)
                continue;
            const q2 = (d.pl ? 'Che cosa sono ' : 'Che cos’è ') + minuscola(d.xs) + '?';
            const a2 = quattro(...[0, 1].map(l => defs.filter(([, e]) => e !== d && pari(d, e, l) && !dentro(d.x, e.d) && !dentro(e.x, d.d) && !d.alt.some(z => dentro(z, e.d))).map(([, e]) => e.d)
                .sort((a, b) => Math.abs(a.length - d.d.length) - Math.abs(b.length - d.d.length))));
            if (a2.length === 4) {
                mcq('T2', n, q2, d.d, a2, 'la definizione di «' + d.x + '».');
                fatte.add(n);
            }
        }
        let alterna = 0;
        const usate = new Map();
        frasi.forEach((s, n) => {
            if (!s || fatte.has(n) || Z.has(n) || out.length >= (o.max || 1e9) || !candidata(s))
                return;
            const p = pulisci(s), num = numerici(p);
            if (num) {
                mcq('T4', n, 'Completa: «' + p.replace(num.v, '……') + '»', num.o[0], num.o.slice(1), 'il valore che completa la frase.', 'Applicativo');
                return;
            }
            const P = n2(p), k = K.filter(y => (usate.get(y) || 0) < 2 && RegExp('(?:^|[^a-z0-9])' + n2(y).replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?:$|[^a-z0-9])').test(P)).sort((a, b) => b.length - a.length)[0];
            if (!k)
                return;
            usate.set(k, (usate.get(k) || 0) + 1);
            const re = RegExp('(?<![A-Za-zÀ-ÿ])' + k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![A-Za-zÀ-ÿ])', 'gi'), occ = (p.match(re) || [''])[0], q = p.replace(re, '……');
            if (!q.includes('……') || n2(q).includes(radice(k.split(' ').pop() || k)))
                return;
            if (q.split('……').length > 2 || frasi.some((t, j) => j !== n && t && K.some(y => y !== k && RegExp('(?<![A-Za-zÀ-ÿ])' + y.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![A-Za-zÀ-ÿ])', 'i').test(t)
                && uguali(n2(q).replace(/…+/g, ' '), n2(t).replace(RegExp(n2(y), 'g'), ' ')))))
                return;
            const alt = fratelli(k, q), testo = 'Completa: «' + q + '»';
            if (alt.length === 4 && alterna++ % 2 === 0) {
                mcq('T1', n, testo, k, alt, 'il termine che completa la frase.', 'Sbarramento', /^[a-zà-ÿ]/.test(occ) ? minuscola : maiuscola);
                return;
            }
            out.push({ t: 'fill', lv: 'Completamento', q: testo, a: [k], show: k,
                e: passi('la parola che completa la frase.', frasi, pag, n, k), ew: [], cit: cit(n), ...riv(n, alt), tipo: 'T3', n });
        });
        return out;
    }
    function daTesto(testo, max = 12) {
        const frasi = [''], pag = [''];
        let p0 = '';
        for (const riga of testo.split(/\n+/)) {
            const m = /^\s*\[\[?([^\]\n]*?\bpp?\.\s*[\dxivlc]+[^\]\n]*)\]\]?\s*/i.exec(riga);
            if (m)
                p0 = m[1].trim();
            for (const x of riga.slice(m ? m[0].length : 0).split(/(?<=[.!?])\s+/)) {
                const s = x.trim().replace(/^(?:[-*•]|\d+[.)]|#+)\s*/, '');
                if (s.length >= 20) {
                    frasi.push(s);
                    pag.push(p0);
                }
            }
        }
        const out = genera(frasi, pag, { max }), fatte = new Set(out.map(d => d.n)), freq = new Map(), Z = zona(frasi);
        for (const w of n2(testo).match(/[a-zà-ÿ]{7,}/g) || [])
            freq.set(w, (freq.get(w) || 0) + 1);
        frasi.forEach((s, n) => {
            const p = pulisci(s);
            if (!s || out.length >= max || fatte.has(n) || Z.has(n) || p.length < 30 || p.length > 260 || NON_FRASE.test(p) || STRUTTURA.test(p) || CONTESTO.test(p))
                return;
            const k = (/\*\*([^*]{2,40})\*\*/.exec(s) || [])[1] || (p.match(/[A-Za-zÀ-ÿ]{7,}/g) || []).filter(w => !FUNZ.has(n2(w)) && !NON_X.test(w))
                .sort((a, b) => (freq.get(n2(a)) || 0) - (freq.get(n2(b)) || 0) || b.length - a.length)[0];
            const q = k ? p.replace(k, '……') : p;
            if (q === p || out.some(d => d.a && n2(d.a[0]) === n2(k)))
                return;
            out.push({ t: 'fill', lv: 'Completamento', q: 'Completa: «' + q + '»', a: [k], show: k, e: passi('la parola che completa la frase.', frasi, pag, n, k), ew: [], cit: [pag[n] ? { t: s, f: pag[n] } : { t: s }], tipo: 'T3', n });
        });
        return out;
    }
    function carte(testo, max = 12) {
        const o = [], visti = new Set(), righe = testo.split('\n'), Z = zona(righe);
        const add = (q, r) => {
            q = q.trim().replace(/\s+/g, ' ');
            r = r.trim().replace(/\s+/g, ' ').replace(/[.;]$/, '');
            const k = n2(q);
            if (q.length >= 8 && r.length >= 2 && r.length <= 140 && !visti.has(k)) {
                visti.add(k);
                o.push({ q, r });
            }
        };
        for (const [i, riga] of righe.entries()) {
            const l = riga.replace(/^[-*•\s]+/, '').trim().replace(/^(?:infatti|invece|tuttavia|inoltre|quindi|dunque|per esempio|ad esempio|indeed|however|instead|moreover|thus|therefore|for example|for instance),?\s+/i, '');
            if (o.length >= max)
                break;
            if (!l || /::/.test(l) || Z.has(i))
                continue;
            let m = /^\*\*(.{2,60})\*\*\s*[:\-–]\s*(.{3,140})$/.exec(l) || /^([A-ZÀ-Ý][^:]{2,50}):\s+(.{3,140})$/.exec(l);
            if (m && !CONTESTO.test(m[1])) {
                add('Che cos’è ' + m[1].replace(/\*/g, '') + '?', m[2]);
                continue;
            }
            if (CONTESTO.test(l))
                continue;
            const d = definizione(l, 3);
            if (d) {
                add(d.inv ? (d.pl ? 'Come si chiamano ' : 'Come si chiama ') + minuscola(d.d) + '?' : (d.pl ? 'Che cosa sono ' : 'Che cos’è ') + minuscola(d.xs) + '?', d.inv ? d.x : d.d);
                continue;
            }
            m = /^([A-Za-zΔρλνμ][\w ]{0,30})\s*=\s*([^=]{2,60})$/.exec(l);
            if (m && /[a-zA-Z]/.test(m[2]))
                add('Formula di ' + m[1].trim() + '?', m[1].trim() + ' = ' + m[2].trim());
        }
        return o;
    }
    function scegli(items, testo, unita, nuova, nM, nF, t3) {
        const p = (s) => s.toLowerCase().replace(/\s+/g, ' '), tf = p(testo), up = (unita || []).map(u => [u, p(u.testo)]), out = [], extra = new Set();
        const dove = new Map(items.map(d => { const t = p(d.cit?.[0]?.t || ''); return [d, tf.includes(t) ? 0 : (up.find(u => u[1].includes(t)) || [null])[0]]; }));
        for (const d of items.filter(d => dove.get(d) !== null).sort((a, b) => +(a.t !== 'mcq') - +(b.t !== 'mcq') || +!!dove.get(a) - +!!dove.get(b))) {
            const f = d.t !== 'mcq', u = dove.get(d);
            if (!(f ? nF > 0 || t3 > 0 && nM > 0 : nM > 0) || !nuova(d.q))
                continue;
            if (!f)
                nM--;
            else if (nF)
                nF--;
            else {
                t3--;
                nM--;
            }
            if (u)
                extra.add(u);
            out.push(d);
        }
        return { out, nM, nF, extra: [...extra] };
    }
    return { genera, candidata, definizione, chiavi, distrattori, numerici, daTesto, carte, scegli };
})();
