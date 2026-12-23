"use strict";
const FiltroQuiz = (() => {
    const { n2, parole, LV } = (() => { try {
        return CreaQuiz.interni;
    }
    catch {
        return {};
    } })();
    function simile(a, b) { const A = parole(a), B = parole(b); if (!A.size || !B.size)
        return 0; let c = 0; A.forEach(w => { if (B.has(w))
        c++; }); return c / (A.size + B.size - c); }
    const num = (s) => { const m = /^\s*([-−–]?\d+(?:[.,]\d+)?)\s*(?:[^\d\s=+*/×÷]\S*\s*)?$/.exec(s); return m ? Number(m[1].replace(',', '.').replace(/[−–]/, '-')) : NaN; };
    function valori(t) {
        const out = [];
        for (const m of t.matchAll(/\(?\s*\d+(?:[.,]\d+)?(?:\s*\)?\s*[-–−+×*/÷]\s*\(?\s*\d+(?:[.,]\d+)?\s*\)?)+/g)) {
            const s = m[0].replace(/(\d),(\d)/g, '$1.$2').replace(/[–−]/g, '-').replace(/×/g, '*').replace(/÷/g, '/').replace(/\s+/g, '');
            let i = 0;
            const somma = () => { let v = prod(); while (s[i] === '+' || s[i] === '-')
                v = s[i++] === '+' ? v + prod() : v - prod(); return v; };
            const prod = () => { let v = atomo(); while (s[i] === '*' || s[i] === '/')
                v = s[i++] === '*' ? v * atomo() : v / atomo(); return v; };
            const atomo = () => { if (s[i] === '(') {
                i++;
                const v = somma();
                if (s[i] === ')')
                    i++;
                return v;
            } const n = /^\d+(?:\.\d+)?/.exec(s.slice(i)); if (!n)
                return NaN; i += n[0].length; return Number(n[0]); };
            const v = somma();
            if (Number.isFinite(v) && (s.match(/\(/g) || []).length === (s.match(/\)/g) || []).length)
                out.push(v);
        }
        return out;
    }
    const uguale = (a, b) => Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(a), Math.abs(b));
    function rimando(o, t, k) {
        const nums = o.map(num), j = new Set(), T = n2(t);
        if (nums.every(Number.isFinite)) {
            if ((t.match(/\d+(?:[.,]\d+)?/g) || []).some(x => uguale(Number(x.replace(',', '.')), nums[k])))
                return k;
            for (const v of valori(t))
                nums.forEach((x, i) => { if (uguale(v, x))
                    j.add(i); });
        }
        else {
            const testo = o.map(x => n2(x));
            if (testo[k].length >= 6 && T.includes(testo[k]))
                return k;
            testo.forEach((x, i) => { if (x.length >= 6 && T.includes(x) && !testo.some((y, h) => h !== i && y.includes(x)))
                j.add(i); });
        }
        return j.size === 1 ? [...j][0] : -1;
    }
    function allinea(o, ew) {
        const r = ew.map((t, k) => rimando(o, t, k + 1));
        if (r.every((x, k) => x < 0 || x === k + 1))
            return ew;
        const note = r.map((x, k) => [k, x]).filter(([, x]) => x >= 0), da = note.map(([k]) => k + 1).sort().join(), a = note.map(([, x]) => x).sort().join();
        if (r.includes(0) || da !== a)
            return null;
        const z = ew.slice();
        for (const [k, x] of note)
            z[x - 1] = ew[k];
        return z;
    }
    function equivalenti(o) {
        const forma = (s) => {
            const t = n2(s).replace(/\s+/g, '').replace(/[−–]/g, '-'), q = t.indexOf('='), r = t.slice(q + 1);
            if (!/[a-z]/.test(r) || !/[+-]/.test(r.slice(1)))
                return '';
            return t.slice(0, q + 1) + r.replace(/(.)-/g, '$1+-').split('+').filter(Boolean).sort().join('+');
        };
        const f = o.map(forma), v = o.map(num);
        return o.some((_, i) => o.some((__, j) => j > i && ((f[i] && f[i] === f[j]) || (Number.isFinite(v[i]) && Number.isFinite(v[j]) && uguale(v[i], v[j])))));
    }
    const EN_F = new Set('the of and with for to is are by from on at an or not that this which was were has have its their these those'.split(' '));
    const PRESTITI = new Set(('test feedback software hardware online offline network marketing training setting screening ranking timing budget leadership partnership '
        + 'privacy hobby lobby party weekend workshop meeting shopping parking jogging camping stalking mobbing burnout lockdown link kit check okay standard performance team staff stress '
        + 'spray killer bias range trend sport computer smartphone password file web wifi email show flash kiwi whisky rugby hockey poker jockey jersey yoga yogurt baby sexy body display').split(' '));
    const morf = (w, l) => l.length > 5 && /(?:ment|ous|ful|less|ness|ship|ity|tion|sion)s?$/.test(l)
        || w === l && (l.length > 3 && /th|sh|ck|ph|wh|[kw]/.test(l) && !/(?:[aio]|(?:an|ist|ism)[ei])$/.test(l) || l.length > 4 && /(?:ing|ed|ly)$/.test(l) || /^[a-z]{3,}y$/.test(l));
    const IT_F = /\b(?:il|lo|la|gli|le|di|del|della|che|per|una|sono|nel|dei|delle)\b/g, EN_FR = /\b(?:the|of|and|is|are|to|which|that|with)\b/g;
    let LINGUE = null;
    function lingue(fonte) {
        if (LINGUE && LINGUE.fonte === fonte)
            return LINGUE;
        const it = new Set();
        let altro = '';
        for (const b of fonte.toLowerCase().split(/(?=\[\[)/)) {
            if ((b.match(IT_F) || []).length > (b.match(EN_FR) || []).length)
                for (const w of b.match(/[a-zà-ÿ]+/g) || [])
                    it.add(w);
            else
                altro += ' ' + b;
        }
        LINGUE = { fonte, it, altro };
        return LINGUE;
    }
    function inglesi(s, fonte = '') {
        const L = lingue(fonte);
        s = s.replace(/\d[\d.,]*\s*[A-Za-z]+/g, ' ').replace(/\([^)]*\)/g, ' ').replace(/\b[A-Za-z]+(?:-[A-Za-z]+)*-[A-Z][a-z]*\b/g, ' ').replace(/\b[A-Z][\w'’.-]*(?:[ \t]+(?:(?:of|and|the|for|on)[ \t]+)*[A-Z][\w'’.-]*)+/g, ' ');
        return Array.from(new Set((s.match(/[A-Za-zÀ-ÿ]+/g) || []).filter(w => {
            const l = w.toLowerCase();
            if (PRESTITI.has(l))
                return false;
            if (L.it.has(l))
                return false;
            return EN_F.has(l) && (l.length > 2 || w === l) || morf(w, l);
        })));
    }
    const IT_P = /^(?:il|lo|la|i|gli|le|un|una|uno|di|del|della|dei|delle|e|è|che|per|con|in|a|da|su|non|si|al|alla|nel|nella|più)$/i;
    function nonTradotte(o, fonte) {
        const { altro } = lingue(fonte), orig = fonte.replace(/\s+/g, ' ');
        if (!altro.trim())
            return [];
        return o.filter((x) => typeof x === 'string').map(x => x.replace(/\([^)]*\)/g, ' ').replace(/\s+/g, ' ').trim()).filter(x => {
            const w = x.match(/[A-Za-zÀ-ÿ]+/g) || [];
            if (w.length < 2 || w.filter(y => y.length >= 3).length < 2 || w.some(y => IT_P.test(y)) || !altro.replace(/\s+/g, ' ').includes(x.toLowerCase()))
                return false;
            const k = x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
            const titolo = w.filter(y => y.length >= 4).every(y => /^[A-Z]/.test(y));
            return /^the\b/i.test(x) || !/[A-Z]/.test(x) || !RegExp((titolo ? '' : '[a-z,;:(]\\s') + k).test(orig);
        });
    }
    const RIMANDO = RegExp('\\b(capitol[oi]|paragraf[oi]|nel testo|la fonte|il brano|(?:nella|dalla|questa|seguente) (?:tabella|sezione|figura|appendice|pagina)'
        + "|(?:nel|dal|questo|seguente) (?:esercizio|riquadro)|nell[’'](?:esercizio|appendice)|(?:capitolo|sezione|tabella|figura|esercizio|esempio|pagina|appendice|lab|unità|lezione|modulo) \\d+"
        + '|(?:nel|del|al|il|dal|questo) lab(?:oratorio)?|section|table|chapter'
        + "|(?:il|lo|questo) (?:testo|brano|libro|manuale|autore) (?:cita|menziona|descrive|indica|riporta|afferma|dice|elenca|presenta)|(?:cita|menziona|riporta|elenca) (?:il|lo|questo) (?:testo|brano|libro|manuale|autore)\\b|(?:indicat|descritt|riportat|menzionat|citat)[oaie] nell[’']introduzione"
        + '|obiettiv[oi] (?:di apprendimento|della sezione|del capitolo|didattic[oi])|learning objectives'
        + "|esempi[oi]\\b[^?]{0,30}\\b(?:viene|vengono|è|sono) (?:fornit|citat|propost|riportat|fatt)[oaie]|(?:viene|vengono|è|sono) (?:citat|menzionat)[oaie] (?:come|quale|quali|tra|fra)"
        + "|secondo (?:le|il|la|i|gli|lo|l['’]) ?[a-zà-ù]+ (?:descritt|illustrat|elencat|riportat|presentat)[oaie])\\b", 'i');
    const NON_FATTO = /\?\s*$|_{3,}|\b(?:learning objectives|by the end of this (?:section|chapter|module)|you will be able to|obiettivi (?:di apprendimento|della sezione|del capitolo)|al termine (?:di questa|di questo|della|del) (?:sezione|capitolo|unità|lezione)|sarai in grado di)\b/i;
    const ESTREMO = /\b(?:sempre|mai|nessun[oa]?|esclusiv\w*|unicamente|soltanto|definitiv\w*|assolut\w*|scompars\w*|eliminazion\w*|total(?:e|mente)|completa(?:mente)?|divieto|obbligo)\b/i;
    const RESTRIZIONE = /^\s*(?:sol(?:o|amente|tanto)|esclusivamente|unicamente|only|solely|exclusively)\b/i;
    const NON_DIGITABILE = /[²³¹⁰⁴-⁹⁻⁺·×÷Δδπ→←↔≈≠≤≥√∞°µ±_^]/;
    const { LUNGA, correttaLunga } = Locale;
    const NULLO = /\b(?:azzer\w*|(?:pari|ugual[ei]|scend\w*) a(?:llo)? zero|esattamente zero|annull\w* (?:complet|total|del tutto|istantan|qualsiasi|ogni)\w*|(?:complet|total)\w* annullamento|istantaneamente|(?<!tende )allinfinito|(?:becomes?|(?:drop|fall)s? to|exactly) zero|instant(?:ly|aneously)|infinitely|vanish\w* completely|completely cancel\w*)\b/;
    const SCALA = [
        ['«/2»', '(?:si )?dimezz\\w*|(?:diventa|si riduce a|scende a|cala a|ridott\\w* a|pari a|e) (?:la |alla )?meta|(?:diminuisce|cala|si riduce) di (?:meta|due volte)|(?:is |gets )?halved|halves|(?:becomes |drops to |falls to )?(?:one )?half'],
        ['«x2»', 'raddopp\\w*|(?:diventa |e )?(?:il )?doppio|(?:aumenta|cresce) di due volte|doubles?d?|twice'],
        ['«/3»', '(?:diventa |si riduce a |e )?un terzo|(?:becomes |drops to )?(?:one|a) third'], ['«x3»', 'triplic\\w*|tripl\\w*'],
        ['«/4»', '(?:diventa |si riduce a |e )?un quarto|(?:becomes |drops to )?(?:one|a) (?:quarter|fourth)'], ['«x4»', 'quadrupl\\w*'],
        ['«dir»', 'direttamente proporzional\\w*|directly proportional'], ['«inv»', 'inversamente proporzional\\w*|inversely proportional'],
        ['«=»', '(?:rimane|resta|si mantiene) (?:invariat\\w*|costante|uguale|lo stesso|la stessa)|invariat\\w*|non (?:cambia|varia)|(?:remains?|stays?) (?:the same|constant|unchanged)|unchanged|does not change|is constant'],
        ['«+»', 'aument\\w*|cresc\\w*|(?:si )?innalz\\w*|sal(?:e|gono)|increas\\w*|rises?|grows?|goes up'],
        ['«-»', 'diminu\\w*|(?:si )?riduc\\w*|cal(?:a|ano)|scend\\w*|decreas\\w*|declines?|drops?|falls?|goes down|reduc\\w*'],
    ].map(([t, p]) => [t, RegExp('\\b(?:' + p + ')\\b', 'g')]);
    const GRADO = /\b(?:lievemente|leggermente|di poco|notevolmente|sensibilmente|nettamente|fortemente|molto|poco|linearmente|proporzionalmente|in modo (?:lineare|proporzionale)|costantemente|slightly|significantly|greatly|sharply|considerably|linearly|proportionally|steadily|a little|much|(?:si|it|the|il|lo|la|l)\b)/g;
    function ridotta(x) {
        let s = n2(x).replace(/^[ .;:]+|[ .;:]+$/g, ''), t = 0;
        for (const [k, re] of SCALA)
            s = s.replace(re, () => { t++; return ' ' + k + ' '; });
        return t ? s.replace(GRADO, ' ').split(/\s+/).filter(Boolean).join(' ') : '';
    }
    const FORMULA = /^\s*([a-z][a-z0-9]?)\s*=\s*(?:(\d+(?:[.,]\d+)?)\s*[*·]?\s*([a-z][a-z0-9]?)|([a-z][a-z0-9]?)\s*\/\s*(\d+(?:[.,]\d+)?))\s*$/i;
    function formula(x) {
        const m = FORMULA.exec(x);
        if (!m)
            return '';
        const a = m[1].toLowerCase(), b = (m[3] || m[4]).toLowerCase(), k = m[3] ? Number(m[2].replace(',', '.')) : 1 / Number(m[5].replace(',', '.'));
        if (a === b || !k)
            return '';
        const r = (y) => String(Math.round(y * 1e6) / 1e6);
        return a < b ? a + '|' + b + '|' + r(k) : b + '|' + a + '|' + r(1 / k);
    }
    const REL = /^\s*([a-z]\w{0,3})\s*(>=|<=|>|<|=|≥|≤|≠)\s*([a-z0-9]\w{0,3})\s*$/i;
    const coppia = (m) => [m[1].toLowerCase(), m[3].toLowerCase()].sort().join('|');
    function daTogliere(d) {
        const v = d.o, o = d.t === 'mcq' && Array.isArray(v) && v.length >= 4 && v.length <= 5 && v.every(x => typeof x === 'string') ? v.map(n2) : 0;
        if (!o)
            return 0;
        const ok = (k) => k > 0 && (!correttaLunga(v.filter((_, j) => j !== k)) || correttaLunga(v) > 0) ? k : 0, q = n2(String(d.q || '')), z = o.map((x, k) => k && NULLO.test(x) ? k : 0).filter(Boolean);
        if (v.length === 5) {
            if (z.length && z.length < 3 && !/\b(?:non|tranne|eccetto|falsa|errata|sbagliata|not|except|false|incorrect)\b/.test(q) && !NULLO.test(q + ' ' + o[0])) {
                const k = ok(z[0]);
                if (k)
                    return k;
            }
            else {
                const c = o.map(x => { const y = x.replace(/[.!?]+$/, '').split(/\s*(?:[,;:]|\b(?:e|ed|ma|mentre|pero|and|but|while|whereas)\b)\s*/).filter(Boolean); return y[1] ? y.sort().join('|') : ''; });
                const k = ok(c.findIndex((x, i) => x && c.indexOf(x) < i));
                if (k)
                    return k;
            }
        }
        const r = v.map(ridotta), f = v.map(formula);
        for (let i = 1; i < v.length; i++)
            for (let j = 0; j < i; j++)
                if ((r[i] && r[i] === r[j]) || (f[i] && f[i] === f[j])) {
                    const k = ok(i);
                    if (k)
                        return k;
                    break;
                }
        const rk = REL.exec(v[0]);
        if (rk && !/^\d/.test(rk[1]) && !/^\d/.test(rk[3])) {
            const rel = v.map(x => REL.exec(x)), cp = coppia(rk), stessi = rel.filter((m, i) => i && m && coppia(m) === cp).length;
            if (stessi >= 2)
                for (let i = 1; i < v.length; i++) {
                    const m = rel[i];
                    if (m && coppia(m) !== cp) {
                        const k = ok(i);
                        if (k)
                            return k;
                    }
                }
        }
        return 0;
    }
    const FUNZ_C = new Set(('il lo la i gli le un uno una di a da in con su per tra fra e ed o od ma che non si sono del dello della dei degli delle al allo alla ai agli alle '
        + 'nel nello nella nei negli nelle dal dalla dai dalle sul sulla sui sulle come anche piu meno suo sua suoi sue loro questo questa quello quella '
        + 'the a an of to in on at by for with from and or is are be been as that this these those it its their into than').split(' '));
    const piene = (s) => new Set((n2(s).match(/[a-z0-9]+/g) || []).filter(w => w.length > 2 && !FUNZ_C.has(w)).map(w => w.slice(0, 6)));
    function centralita(v) {
        const S = v.map(piene);
        return S.map((A, i) => S.reduce((t, B, j) => { if (j === i)
            return t; let c = 0; A.forEach(w => { if (B.has(w))
            c++; }); return t + c / Math.max(1, A.size + B.size - c); }, 0));
    }
    function centro(v) {
        const c = centralita(v), m = Math.max(...c);
        return m > 1e-9 && c.filter(x => m - x < 1e-9).length === 1 ? c.indexOf(m) : -1;
    }
    function convergenza(o) {
        const k = centro(o);
        if (k !== 0)
            return { unico: k > 0, margine: -1, via: 0 };
        const c = centralita(o), margine = c[0] - Math.max(...c.slice(1));
        let via = 0, meglio = Infinity;
        if (o.length >= 4)
            for (let i = 1; i < o.length; i++) {
                const w = o.filter((_, j) => j !== i);
                if (centro(w) === 0 || (correttaLunga(w) && !correttaLunga(o)))
                    continue;
                const cw = centralita(w), dist = cw[0] - Math.max(...cw.slice(1));
                if (dist < meglio) {
                    meglio = dist;
                    via = i;
                }
            }
        return { unico: true, margine, via };
    }
    function convergenti(lotto) {
        let attese = 0;
        const cand = [];
        lotto.forEach((o, i) => { const r = convergenza(o); if (r.unico)
            attese += 1 / o.length; if (r.margine >= 0)
            cand.push([r.margine, i, r.via]); });
        cand.sort((a, b) => Math.round(b[0] * 1e9) - Math.round(a[0] * 1e9) || a[1] - b[1]);
        return new Map(cand.slice(0, Math.max(0, cand.length - Math.round(attese))).filter(x => x[2]).map(x => [x[1], x[2]]));
    }
    const FT = '(?:testo|fonte|brano|libro|manuale|capitolo|paragrafo)(?: \\d[\\d.]*)?', VB = '(?:indicat|riportat|descritt|spiegat|affermat|citat|specificat|dett|precisat|illustrat)[oaie]';
    const INIZIO = '(^|:\\s+|[.!?;]\\s+)', SEGNO = (m, a) => a + '\u0001';
    const MEZZO = '(?:come (?:si legge|' + VB + ')(?: anche)? (?:nel|nella|dal|dalla|in) |(?:secondo|stando a|in base a) (?:il |la |al |alla |quanto ' + VB + ' (?:nel|nella|dal|dalla) ))' + FT;
    function senzaFonte(t) {
        if (typeof t !== 'string')
            return t;
        const x = t
            .replace(RegExp(INIZIO + '(?:come (?:si legge|' + VB + ') (?:nel|nella|dal|dalla|in) ' + FT + '|(?:secondo|stando a|in base a) (?:il|la|al|alla|quanto ' + VB + ' (?:nel|nella|dal|dalla)) ' + FT + '),?\\s*', 'gi'), SEGNO)
            .replace(RegExp(INIZIO + '(?:dal|dalla|nel|nella|il|la) ' + FT + ' (?:si evince|si legge|si capisce|si deduce|emerge|risulta|afferma|dice|spiega|indica|riporta|precisa|sottolinea|chiarisce|specifica)(?: [a-zà-ù]+mente)?(?: che)?,?\\s*', 'gi'), SEGNO)
            .replace(RegExp(',\\s*' + MEZZO + '\\s*,\\s*', 'gi'), ' ')
            .replace(RegExp(',?\\s*' + MEZZO + '(?=\\s*[,.;:)!?]|$)', 'gi'), '')
            .replace(RegExp('(?<!(?:' + VB.slice(3, -7) + '|previst|trattat|menzionat)[oaie])\\s+(?:nel|nella|dal|dalla) ' + FT + '(?=\\s*[.;!?]|$)', 'gi'), '');
        return x === t ? t : x.replace(/\u0001\s*([a-zà-ù])/g, (m, c) => c.toUpperCase()).replace(/\u0001/g, '').replace(/ {2,}/g, ' ');
    }
    function conNumero(d, fonte) {
        const num = (t) => (t.match(/\d+(?:[.,]\d+)?/g) || []).map(x => x.replace(',', '.')).filter(x => x.includes('.') || x.length >= 2);
        const ns = num(d.o[0]);
        if (!ns.length || d.cit.some(c => num(c.t).some(x => ns.includes(x))))
            return;
        const pq = new Set(n2(d.q + ' ' + d.o[0]).split(/[^a-z0-9à-ù]+/).filter(w => w.length > 3).map(w => w.slice(0, 5)));
        let best = null, f = '';
        for (const riga of fonte.split(/\n+/)) {
            const h = /^\s*\[\[([^\]]+)\]\]\s*/.exec(riga);
            if (h)
                f = h[1];
            for (const t of riga.slice(h ? h[0].length : 0).split(/(?<=[.!?…])\s+/)) {
                const x = t.trim();
                if (x.length <= 20 || !num(x).includes(ns[0]))
                    continue;
                const sc = n2(x).split(/[^a-z0-9à-ù]+/).filter(w => w.length > 3 && pq.has(w.slice(0, 5))).length;
                if (!best || sc > best.s)
                    best = { t: x, f, s: sc };
            }
        }
        if (best && !d.cit.some(c => n2(c.t) === n2(best.t)))
            d.cit.push(best.f ? { t: best.t, f: best.f } : { t: best.t });
    }
    function controlla(d, fontiTesto, altre) {
        const p = d?.num ? typeof Problemi !== 'undefined' ? Problemi.prepara(d) : ['tipo sconosciuto'] : d?.t !== 'abbinamento' ? [] : typeof CollegaQuiz !== 'undefined' ? CollegaQuiz.prepara(d) : ['tipo sconosciuto'];
        if (d)
            for (const k of ['o', 'e', 'ew', 'a']) {
                if (typeof d[k] === 'string' && k[0] === 'e')
                    d[k] = [d[k]];
                if (!Array.isArray(d[k]))
                    continue;
                d[k] = d[k].map((x) => typeof x === 'number' ? String(x) : x && typeof x === 'object' && !Array.isArray(x)
                    ? Object.entries(x).map(([c, v]) => /^o\d?$/.test(c) ? String(v) : c + ': ' + v).join('\n') : x);
                if (k[0] === 'e' && d[k].length < 3)
                    d[k] = d[k].flatMap((x) => typeof x === 'string' ? x.split(/\n+|\s+(?=(?:Il concetto|Passaggio \d+|In sintesi):)/).map(y => y.trim()).filter(Boolean) : [x]);
            }
        if (!d || typeof d.q !== 'string' || d.q.trim().length < 15)
            return ['testo mancante'];
        if (Array.isArray(d.ew) && Array.isArray(d.o))
            d.ew = d.ew.map((x, k) => typeof x !== 'string' || /^[a-z_]+\d+$/i.test(x.trim()) ? ''
                : /^\s*[:–-]\s/.test(x) && typeof d.o[k + 1] === 'string' ? '«' + d.o[k + 1] + '»' + x.trim() : x);
        if (typeof d.q === 'string' && Array.isArray(d.o)) {
            const tutto = [d.q, ...d.o, ...(Array.isArray(d.e) ? d.e : []), ...(Array.isArray(d.ew) ? d.ew : [])].join(' ');
            const rip = (t) => typeof t !== 'string' ? t : t.replace(/([^\s?!]+[?!])[a-zà-ù]+$/, '$1').replace(/\b(il|lo|la|un)([aeiouàèéìòù][a-zà-ù]{3,})\b/gi, (m, a, r) => RegExp("(?:^|[\\s'’])" + r + '\\b', 'i').test(tutto) ? (a.toLowerCase() === 'un' ? a + ' ' : (a[0] === 'I' || a[0] === 'L' ? 'L' : 'l') + "'") + r : m);
            d.q = rip(d.q);
            d.o = d.o.map(rip);
            const interne = (t) => typeof t !== 'string' ? t : t.replace(/\s*\[\[[^\]]*\]\]/g, '').replace(/\s*⟨\d+⟩/g, '')
                .replace(/\s*\([^()]*\b[a-z]{2}-[0-9a-f]{8}\b[^()]*\)/g, '').replace(/\s*\b[a-z]{2}-[0-9a-f]{8}\b/g, '')
                .replace(/\s*\((?:font[ei]|fras[ei])\s*\d+(?:\s*(?:,|e|-|–)\s*\d+)*\)/gi, '')
                .replace(/\s*\((?:(?:cit(?:azione|\.)?|fras[ei]|font[ei])\s*(?:e|n\.)?\s*\d*(?:\s*(?:,|e|-|–)\s*\d+)*)?\s*\)/gi, '').replace(/\s+(?:nella|dalla|alla|della|in)\s+(?:fonte|frase)\s+\d+(?:\s*(?:,|e|-|–)\s*\d+)*\b/gi, '');
            const intest = (t) => typeof t !== 'string' ? t : interne(t).replace(/\s*\((?:[^()]*,\s*)?pp?\.\s*\d+(?:\s*[-–]\s*\d+)?\)/g, '');
            d.q = intest(d.q);
            d.o = d.o.map(intest);
            for (const k of ['e', 'ew'])
                if (Array.isArray(d[k]))
                    d[k] = d[k].map(interne);
        }
        const T = '(?:testo|fonte|brano|capitolo|paragrafo)(?: \\d[\\d.]*)?';
        d.q = d.q.replace(/^(?:secondo|stando a|in base a)(?: al?l['’]\s?| a?l['’]\s?| la | alla | il | al )(?:introduzione|premessa|conclusion[ei]|sommario|riassunto),?\s*/i, '')
            .replace(RegExp('^(?:secondo|stando a|in base a)(?: il| la| al| alla) ' + T + ',?\\s*', 'i'), '').replace(RegExp(',? (?:secondo|stando a|in base a)(?: il| la| al| alla) ' + T, 'gi'), '')
            .replace(RegExp('(?<!\\b(?:viene|vengono|è|sono|sia|siano|era|erano|stat[oaie])) (?:citat|riportat|descritt|menzionat|indicat)[oaie] (?:nel|nella|dal|dalla) ' + T + '\\b', 'gi'), '').replace(RegExp(' (?:nel|nella|dal|dalla) ' + T + '\\b', 'gi'), '').replace(/^./, (c) => c.toUpperCase());
        for (const k of ['e', 'ew'])
            if (Array.isArray(d[k]))
                d[k] = d[k].map(senzaFonte);
        if (RIMANDO.test(d.q))
            p.push('riferimento al testo: scrivi i fatti, senza citare testo, fonte, capitolo, sezione, tabella o laboratorio');
        const coppie = d.coppieOk ? d.coppieOk.flat() : [];
        {
            const en = inglesi([d.q].concat(Array.isArray(d.o) ? d.o : coppie, d.t === 'fill' && Array.isArray(d.a) ? d.a : []).join('\n'), fontiTesto).concat(nonTradotte(Array.isArray(d.o) ? d.o : [], fontiTesto));
            if (en.length)
                p.push('parole inglesi («' + en.slice(0, 3).join('», «') + '»): traduci i termini in italiano, solo la citazione resta in lingua originale');
        }
        Locale.accorciaCorretta(d);
        if (d.t === 'fill' && !d.num && Array.isArray(d.a))
            d.a = Locale.digitabili(d.a.map(String));
        if (Array.isArray(d.cit))
            d.cit = d.cit.map((c) => { if (!c || typeof c.t !== 'string')
                return c; if (n2(fontiTesto).includes(n2(c.t)))
                return c; const v = Locale.citazioneVera(c.t, fontiTesto); return v ? { ...c, t: v } : c; });
        if (Array.isArray(d.cit) && d.cit.some((c) => typeof c?.t === 'string' && !NON_FATTO.test(c.t)))
            d.cit = d.cit.filter((c) => typeof c?.t !== 'string' || !NON_FATTO.test(c.t));
        else if (Array.isArray(d.cit) && d.cit.length && d.cit.every((c) => typeof c?.t === 'string' && NON_FATTO.test(c.t)))
            p.push(d.cit.some((c) => /_{3,}/.test(c.t)) ? 'citazione con spazi da compilare (esercizio): cita una frase della fonte che contiene la risposta'
                : 'citazione che non afferma un fatto (domanda d\'esercizio od obiettivi della sezione): cita la frase della fonte che spiega la risposta');
        if (!LV.includes(d.lv))
            d.lv = d.t === 'fill' ? 'Completamento' : 'Applicativo';
        if (!Array.isArray(d.e) || d.e.filter((x) => typeof x === 'string' && x.trim()).length < 3)
            p.push('correzione passo-passo troppo corta');
        if (d.t === 'mcq') {
            if (!Array.isArray(d.o) || d.o.length !== 5 || d.o.some((x) => typeof x !== 'string' || !x.trim()))
                p.push('servono 5 opzioni');
            else {
                if (new Set(d.o.map((x) => n2(x))).size < 5)
                    p.push('opzioni uguali');
                if (correttaLunga(d.o) === 2)
                    p.push('la corretta è la più lunga (marcatamente): accorciala o allunga i distrattori');
                if (d.o.slice(1).some((x) => n2(x).includes(n2(d.o[0])) && n2(d.o[0]).length > 3))
                    p.push('la corretta è contenuta in un distrattore');
                else if (equivalenti(d.o))
                    p.push('opzioni equivalenti: due opzioni dicono la stessa cosa (stesso valore o stessa formula con i termini in altro ordine)');
                {
                    const f = (y) => [':', ';', '='].map(c => y.split(c).length - 1).join(), v = f(d.o[1]);
                    if (d.o.slice(2).every((y) => f(y) === v) && f(d.o[0]) !== v)
                        p.push('la corretta ha un formato diverso da tutti i distrattori (segni «:», «;», «=»): si riconosce senza studiare');
                }
                {
                    const x = d.o.slice(1).filter((y) => ESTREMO.test(y) || RESTRIZIONE.test(y));
                    if (((d.o.slice(1).join(' ').match(RegExp(ESTREMO.source, 'gi')) || []).length > 2 && !ESTREMO.test(d.o[0])
                        || d.o.slice(1).filter((y) => RESTRIZIONE.test(y)).length >= 3 && !RESTRIZIONE.test(d.o[0])))
                        p.push('distrattori estremi («' + x.slice(0, 2).join('», «') + '»): la risposta si indovina senza studiare, usa errori plausibili dello stesso argomento');
                }
            }
            if (senzaPerche())
                d.ew = [];
            else if (!Array.isArray(d.ew) || d.ew.length !== 4 || d.ew.some((x) => typeof x !== 'string' || !x.trim()))
                p.push('servono 4 «perché è sbagliata»');
            else if (!p.length) {
                const a = allinea(d.o, d.ew);
                if (a === null)
                    p.push('«perché è sbagliata» non corrisponde alla sua opzione: ogni spiegazione va accanto al suo distrattore');
                else
                    d.ew = a;
            }
        }
        else if (d.num) {
        }
        else if (d.t === 'fill') {
            if (!Array.isArray(d.a) || !d.a.length)
                p.push('mancano le risposte accettate');
            else if (d.a.some((x) => typeof x !== 'string' || NON_DIGITABILE.test(x)))
                p.push('risposta non digitabile da tastiera');
            if (!/……|\.\.\.|___/.test(d.q))
                p.push('manca lo spazio «……» da completare');
            if (!d.show)
                d.show = d.a && d.a[0];
            if (!Array.isArray(d.ew) || !d.ew.length)
                d.ew = ['Controlla unità, segno e ortografia della risposta.'];
        }
        else if (d.t !== 'abbinamento')
            p.push('tipo sconosciuto');
        const ft = n2(fontiTesto);
        d.cit = (Array.isArray(d.cit) ? d.cit : []).filter((c) => c && typeof c.t === 'string' && c.t.length > 20 && ft.includes(n2(c.t)));
        if (!d.cit.length)
            p.push('citazione non trovata parola per parola nelle fonti');
        else if (d.t === 'mcq' && Array.isArray(d.o) && typeof d.o[0] === 'string')
            conNumero(d, fontiTesto);
        if (altre.some(q => n2(q) === n2(d.q) || simile(q, d.q) >= .6))
            p.push('quasi uguale a un\'altra domanda');
        return p;
    }
    function senzaPerche() { try {
        return localStorage.getItem('imc-quiz-perche') !== 'sempre' || localStorage.getItem('imc-quiz-variante') === 'L';
    }
    catch {
        return true;
    } }
    return { controlla, correttaLunga, daTogliere, convergenza, convergenti, LUNGA, NON_DIGITABILE, senzaPerche };
})();

const CervelloQuiz = (() => {
    const { n2, parole, limiteTesto, leggi, fontiDi } = (() => { try {
        return CreaQuiz.interni;
    }
    catch {
        return {};
    } })(), { controlla, correttaLunga, daTogliere, convergenti, LUNGA, senzaPerche } = (() => { try {
        return FiltroQuiz;
    }
    catch {
        return {};
    } })();
    const normR = (s) => n2(s).replace(',', '.').replace(/[^a-z0-9.\- ]/g, '').trim();
    function giustaR(v, a) { const x = normR(v); return !!x && a.some(y => { const z = normR(y); return x === z || (/^-?\d+(\.\d+)?$/.test(x) && /^-?\d+(\.\d+)?$/.test(z) && Number(x) === Number(z)); }); }
    function linkFonte(fonti, f) {
        const x = fonti.find(y => f && n2(f).includes(n2(y.nome)));
        if (!x || x.id === 'testo-incollato')
            return undefined;
        const p = /p\.\s*(\d+)/.exec(f);
        return 'https://drive.google.com/file/d/' + x.id + '/view' + (p ? '#page=' + p[1] : '');
    }
    const LEZIONE = [
        [/corretta è la più lunga/, 'Scrivi l\'opzione corretta breve quanto i distrattori: mai la più lunga né la più dettagliata.'],
        [/contenuta in un distrattore/, 'Il testo della corretta non deve comparire dentro un distrattore.'],
        [/citazione non trovata/, 'Copia le citazioni carattere per carattere dalle FONTI (stessa punteggiatura), nella lingua della fonte, senza tradurre, riassumere né unire frasi diverse.'],
        [/non digitabile/, 'Nei completamenti solo risposte digitabili da tastiera: niente apici, pedici, ², ·, Δ, π, frecce.'],
        [/4 «perché/, 'Per ogni multipla scrivi esattamente 4 testi in "ew", uno per distrattore, nello stesso ordine.'],
        [/alla cieca|più risposte difendibili/, 'Ogni multipla deve avere UNA sola risposta difendibile secondo la fonte: distrattori chiaramente sbagliati, niente opzioni parzialmente vere.'],
        [/ha completato con/, 'Nei completamenti la frase deve ammettere una sola risposta: aggiungi contesto e metti tra le risposte accettate le varianti corrette.'],
        [/quasi uguale/, 'Varia concetto e formulazione di ogni domanda: niente domande che chiedono la stessa cosa.'],
        [/manca lo spazio/, 'Nei completamenti scrivi «……» nel punto dove va la risposta.'],
        [/troppo corta/, 'La correzione deve avere almeno 4 passaggi: Cosa chiede, Il concetto, i Passaggi, In sintesi.'],
        [/^contenuto:/, 'Controlla ogni affermazione sulla fonte prima di scriverla; niente dati che la fonte non contiene.'],
        [/^italiano:/, 'Rileggi l\'italiano: accordi, accenti (è/e, perché, più), apostrofi e punteggiatura.'],
        [/^parole inglesi/, 'Traduci in italiano i termini inglesi della fonte in domanda e opzioni; in inglese solo citazioni e nomi propri.'],
        [/non corrisponde alla sua opzione/, 'Ogni «ew» spiega proprio il distrattore nella stessa posizione e inizia con l\'opzione tra «».'],
        [/opzioni equivalenti/, 'Ogni opzione dice una cosa diversa: niente stesso valore scritto in due modi né la stessa formula con i termini scambiati.'],
        [/^riferimento al testo/, 'Fatti veri in sé: mai rimandi a testo, capitolo, sezione, tabella o laboratorio.'],
        [/distrattori estremi/, 'Distrattori plausibili, mai estremi o assurdi: la risposta non si deve indovinare senza studiare.'],
        [/formato diverso/, 'La corretta ha lo stesso formato dei distrattori (stessi segni, stessa struttura).'],
        [/spazi da compilare/, 'Cita una frase che contiene la risposta, mai una riga d\'esercizio con «____».'],
    ];
    function impara(problemi, materia) {
        for (const p of problemi)
            for (const [re, l] of LEZIONE)
                if (re.test(p)) {
                    MemoriaIA.nota('quiz', 'lezione', l.slice(0, 60), l);
                    if (/^italiano:/.test(p))
                        MemoriaIA.nota('quiz', 'lezione', 'ita-' + p.slice(9, 60), 'Errore già fatto (' + materia + '): ' + p.slice(9, 160));
                }
    }
    const REGOLE = [
        'Adatta il linguaggio, gli esempi e le applicazioni alla materia e alle fonti indicate. Italiano corretto e frasi chiare: traduci i termini tecnici della fonte (es. «Bivariate data» → «dati bivariati», «task» → «compito»); in lingua originale restano solo citazioni e nomi propri.',
        'Fatti veri in sé: mai «secondo l\'introduzione», «nel capitolo», «quale esempio viene fornito», «nel lab», «la tabella», «la sezione».',
        'Un valore di un esempio o grafico del libro (D0, «6%») non è un fatto generale: chiedi il concetto o dai i dati nella domanda.',
        'Usa SOLO le informazioni delle FONTI: niente dati, numeri o fatti che non ci sono. Se un calcolo serve, i dati devono essere nel testo della domanda.',
        REGOLA_ARGOMENTO,
        'Multiple (t:"mcq"): 5 opzioni in "o", la CORRETTA È SEMPRE LA PRIMA (verranno mescolate). ' + Locale.REGOLA_LUNGA + ' '
            + 'Ogni distrattore nasce da un errore tipico preciso (formula invertita, unità non convertita, fattore 2, concetti simili confusi, lettura affrettata), plausibile per chi ha studiato poco: '
            + 'mai estremo o assurdo («eliminazione totale», «uso esclusivo», «Solo…»), stesso formato della corretta.',
        'Completamenti (t:"fill", lv:"Completamento"): testo con «……» al posto della risposta; "a" = risposte accettate DIGITABILI da tastiera iPhone (numeri semplici, parole; niente apici, pedici, ², ⁻, ·, Δ, π, →); varianti utili (sinonimi, singolare/plurale, con/senza unità); "show" = risposta da mostrare.',
        'Tipi "lv": Sbarramento (teoria), Applicativo, Trabocchetto, Problema (calcoli), Completamento. Mix adeguato a quanto richiesto.',
        'Correzione "e" = array di passaggi DISCORSIVI (come un tutor che spiega a voce): "Cosa chiede: …", "Il concetto: … (p. 12)", poi "Passaggio 1: …", "Passaggio 2: …" (nei calcoli: formula, formula inversa esplicita, da dove viene OGNI numero, conversioni di unità esplicite, unità fino in fondo), infine "In sintesi: …" (la regola da ricordare). Minimo 4 elementi.',
        '"ew" (solo mcq) = 4 testi, uno per ogni distrattore nello stesso ordine di o[1..4], ognuno inizia con l\'opzione tra «»: perché è sbagliata secondo le FONTI e quale errore di ragionamento c\'è dietro. Per i completamenti "ew" = 1 testo con gli errori più probabili.',
        '"cit" = 1-2 frasi delle FONTI che sostengono la risposta, indicate col loro numero: {"s":12} per la frase ⟨12⟩ (l\'app copia la frase). Almeno una per domanda. "r" = fonte breve (file, pagina).',
        'Niente domande duplicate o quasi uguali tra loro né con quelle elencate come già presenti.',
        'Distribuisci le domande su TUTTO il testo delle FONTI, dall\'inizio alla fine: ogni domanda su un fatto diverso, citazioni da parti diverse (non solo dalle prime frasi).',
    ];
    function schema(mcq) {
        const T = { type: 'string' }, L = (n, m) => ({ type: 'array', items: T, minItems: n, ...(m ? { maxItems: m } : {}) });
        const d = mcq ? { o: L(5, 5), e: L(4), ...(senzaPerche() ? {} : { ew: L(4, 4) }) } : { a: L(1), show: T, e: L(4), ew: L(1) };
        return { type: 'object', required: ['domande'], properties: { applicazioni: L(0), domande: { type: 'array', items: { type: 'object', required: ['cit', 'q', ...Object.keys(d)],
                        properties: { cit: { type: 'array', minItems: 1, maxItems: 2, items: { type: 'object', required: ['s'], properties: { s: { type: 'integer' } } } }, lv: T, q: T, ...d, r: T, applicazione: T, cat: { type: 'string', enum: ['P', 'R'] } } } } } };
    }
    const GIA_MAX = 1500;
    function ultimeGia(gia, max = GIA_MAX) {
        const out = [];
        let tot = 50;
        for (let i = gia.length - 1; i >= 0 && out.length < 40; i--) {
            const q = gia[i].length > 90 ? gia[i].slice(0, 89) + '…' : gia[i];
            if (tot + q.length + 3 > max)
                break;
            out.unshift(q);
            tot += q.length + 3;
        }
        return out;
    }
    function msgGenera(o, fonti, nMcq, nFill, gia, applicazioni, feedback = '', fatti = '') {
        const sp = senzaPerche(), regole = (fatti ? FattiQuiz.regole(REGOLE) : REGOLE).map(r => sp && r.startsWith('"ew"') ? 'Completamenti: "ew" = 1 testo con gli errori più probabili; nelle multiple niente "ew".' : r);
        const elenco = regole.join('\n- ') + '\n- ' + CategoriaQuiz.regola(o.categoria);
        return [{ role: 'system', content: ('Sei un docente esperto che scrive schede di quiz di ' + o.materia + '. Regole obbligatorie:\n- ' + elenco + MemoriaIA.linee('quiz', 8) + '\nRispondi SOLO con JSON valido: {"applicazioni":["sottoargomento — azione concreta"],"domande":[{"applicazione","t","lv","cat","q","o","e","ew","a","show","r",' + (fatti ? '"fi"' : '"cit":[{"s"}]') + '}]}.')
                    .replace(/ Per i completamenti[^\n]*|\n- (?:Nei c|C)ompletamenti[^\n]*|"a","show",|"ew",/g, x => nFill || x === '"ew",' && !sp ? x : '') },
            { role: 'user', content: 'ARGOMENTO: ' + o.argomento + '\nCOSA VOGLIO: ' + o.cosa + (o.extra ? '\nINDICAZIONI: ' + o.extra : '') + '\n\nScrivi ' + (nMcq ? nMcq + ' domande a risposta multipla' : '') + (nMcq && nFill ? ' e ' : '') + (nFill ? nFill + ' completamenti' : '') + ' (prima le multiple).'
                    + (applicazioni.length ? '\nUsa queste applicazioni, copiando il nome esatto in ogni domanda: ' + JSON.stringify(applicazioni)
                        : '\nRicava dalle fonti le applicazioni richieste per questo argomento, incluse quelle che non entrano nel quiz. Elencale in applicazioni. Per ogni domanda copia in applicazione la voce che mette alla prova.')
                    + (gia.length ? '\n\nDOMANDE GIÀ PRESENTI (non ripeterle):\n- ' + gia.join('\n- ') : '') + (feedback ? '\n\nCORREGGI QUESTI PROBLEMI:\n' + feedback : '')
                    + (fatti ? '\n\nFATTI:\n' + fatti : '\n\nFONTI:\n' + numera(fonti).testo) }];
    }
    const variante = () => { try {
        return localStorage.getItem('imc-quiz-variante') || '';
    }
    catch {
        return '';
    } };
    const NUMERATE = new WeakMap();
    function numera(fonti) {
        let x = NUMERATE.get(fonti);
        if (x)
            return x;
        const frasi = [''], pag = [''];
        let f0 = '';
        const testo = fonti.map(f => (f0 = '', f.testo).split(/\n+/).map(riga => {
            const h = /^\s*\[\[([^\]]+)\]\]\s*/.exec(riga), out = [];
            if (h) {
                f0 = h[1];
                out.push(h[0].trim());
            }
            for (const t of riga.slice(h ? h[0].length : 0).split(/(?<=[.!?…])\s+/)) {
                const s = t.trim();
                if (s)
                    out.push(s.length > 20 ? (pag.push(f0), '⟨' + (frasi.push(s) - 1) + '⟩ ' + s) : s);
            }
            return out.join('\n');
        }).join('\n')).join('\n\n');
        NUMERATE.set(fonti, x = { testo, frasi, pag });
        return x;
    }
    function citDaNumeri(cit, fonti) {
        const { frasi, pag } = numera(fonti);
        return (Array.isArray(cit) ? cit : cit ? [cit] : []).flatMap((c) => {
            const o = c && typeof c === 'object' ? c : null, k = (Array.isArray(o?.s) ? o.s : [o ? o.s ?? o.n : c]).map(x => typeof x === 'number' ? x : typeof x === 'string' && /^\s*⟨?\d+⟩?\s*$/.test(x) ? +x.replace(/\D/g, '') : NaN).filter(n => frasi[n]);
            if (k.length)
                return k.map((n) => pag[n] ? { t: frasi[n], f: pag[n] } : { t: frasi[n] });
            return o && typeof o.t === 'string' ? [{ ...o, t: o.t.replace(/⟨\d+⟩\s*/g, '') }] : [c];
        });
    }
    function perRevisori(fonti, cit, prima, riv = []) {
        let k = 2;
        try {
            const v = localStorage.getItem('imc-quiz-finestra');
            if (v === 'no')
                return prima;
            if (v && /^\d$/.test(v))
                k = +v;
        }
        catch { }
        const { frasi, pag } = numera(fonti), sel = new Set(), f2 = frasi.map(n2);
        const cerca = (c, k) => {
            const t = n2(String(c?.t || c));
            if (t.length < 21)
                return 1;
            let si = 0;
            f2.forEach((f, n) => { if (n && (t.includes(f) || f.includes(t))) {
                si = 1;
                for (let j = n - k; j <= n + k; j++)
                    if (j > 0 && frasi[j])
                        sel.add(j);
            } });
            return si;
        };
        const fuori = riv.filter(c => !cerca(c, 0)).map(c => (c.f ? '[[' + c.f + ']]\n' : '') + c.t).join('\n'), coda = (x) => fuori ? x + '\n\n' + fuori : x;
        for (const c of cit)
            if (!cerca(c, k))
                return coda(prima);
        let out = '', u = -9, p = '';
        for (const j of [...sel].sort((a, b) => a - b)) {
            out += (pag[j] !== p ? '[[' + (p = pag[j]) + ']]\n' : j > u + 1 ? '…\n' : '') + frasi[j] + '\n';
            u = j;
        }
        return coda(out && out.length <= prima.length ? out.trim() : prima);
    }
    const contesti = new WeakMap();
    async function chiediMisurato(misure, ...parametri) {
        const [messaggi, fase] = parametri, m = { fase, caratteri: messaggi.reduce((n, x) => n + x.content.length, 0) }, t0 = Date.now();
        const ctx = contesti.get(misure), uscita = ctx ? ctx.uscita : 0, chiamata = ctx ? ctx.chiamata : null;
        misure.push(m);
        if (uscita)
            parametri[2] = { ...(parametri[2] || {}), maxOut: uscita, tronca: false, prudente: true };
        parametri[2] = { attendi: 70e3, ...(parametri[2] || {}) };
        const r = await (chiamata ? chiamata(...parametri) : IA.chiedi(...parametri));
        m.uscita = JSON.stringify(r?.j ?? '').length;
        m.ms = Date.now() - t0;
        if (r?.uso) {
            m.tokIn = r.uso.in;
            m.tokOut = r.uso.out;
        }
        return r;
    }
    const DUBBIO = /ha scelto un'altra opzione|il revisore ha completato con|più risposte difendibili|^contenuto: /;
    async function votoGiudici(sane, esiti, c, evita, sospese, problemi, passo) {
        if (IA.paralleli < 3)
            return;
        const dubbie = sane.filter((d, i) => { const p = esiti.get(i); return sospese.has(d) && !!p && p.length > 0 && p.every(m => DUBBIO.test(m)); });
        if (!dubbie.length)
            return;
        passo('Voto di 3 giudici su ' + dubbie.length + (dubbie.length === 1 ? ' domanda in dubbio…' : ' domande in dubbio…'));
        const voti = await Promise.all([0, 1, 2].map(async () => {
            const copie = dubbie.map(d => JSON.parse(JSON.stringify(d)));
            const r = await revisiona(copie, c.fonti, evita, c.specifica, c.misure, { rifatta: true, livello: 'complex' }).catch(() => null);
            return dubbie.map((d, k) => !!r && r.esiti.get(k)?.length === 0 && JSON.stringify(copie[k]) === JSON.stringify(d));
        }));
        let tornate = 0;
        dubbie.forEach((d, k) => {
            const si = voti.filter(v => v[k]).length;
            if (si >= 2) {
                sospese.delete(d);
                problemi.delete(d);
                tornate++;
            }
            else
                sospese.set(d, sospese.get(d) + ' · voto di 3 giudici: ' + si + ' su 3 a favore');
        });
        passo('Voto dei giudici: ' + tornate + ' su ' + dubbie.length + ' tornano pronte.');
    }
    const CLASSI = [[/^la corretta è la più lunga/, 'lunga'], [/^la corretta è contenuta/, 'contenuta'], [/opzioni uguali/, 'uguali'], [/4 «perché/, 'ew'],
        [/troppo corta/, 'passi'], [/servono 5 opzioni/, 'opzioni'], [/quasi uguale/, 'doppione'], [/citazione non trovata/, 'citazione'], [/testo mancante/, 'testo'],
        [/tipo sconosciuto/, 'tipo'], [/risposte accettate|non digitabile|manca lo spazio/, 'fill'], [/altra opzione|ha completato con/, 'rev-altra'],
        [/più risposte difendibili/, 'rev-ambigua'], [/^contenuto:/, 'rev-contenuto'], [/^italiano:/, 'rev-italiano'], [/^Correzione:/, 'rev-correzione'],
        [/Applicazione didattica/, 'rev-applicazione'], [/Copertura/, 'copertura'], [/Esito|incompleto/, 'rev-incompleto'], [/Revisione/, 'rev-pausa'], [/^parole inglesi/, 'inglese'], [/non corrisponde alla sua opzione/, 'ew-altra'],
        [/opzioni equivalenti/, 'equivalenti'], [/^riferimento al testo/, 'riferimento'], [/distrattori estremi/, 'estremi'], [/formato diverso/, 'formato'], [/spazi da compilare/, 'esercizio'], [/coppie/, 'coppie'], [/ha collegato/, 'rev-altra']];
    const SOLO_PAGINA = /^(?=[^;]{0,100}$)(?=.*\b(pagin\w*|pages?|p\.\s?\d+))(?=.*\b(riferiment\w*|rimand\w*|referenc\w*|rimuov\w*|togli\w*|remov\w*|elimin\w*|delet\w*))(?!.*\b(errat\w*|sbagliat\w*|scorrett\w*|wrong|incorrect|calcol\w*|formul\w*|unit[àa]|units?\b|segn[oi]\b|valor\w*|value))/i;
    const classe = (m) => (CLASSI.find(([re]) => re.test(m)) || [0, 'altro'])[1];
    const citate = (cit, testo) => {
        const ci = cit.map(x => n2(String(typeof x === 'string' ? x : x?.t || ''))).filter(x => x.length > 20);
        return testo.split(/(?=\[\[)/).filter(p => { const t = n2(p); return ci.some(x => t.includes(x)); }).join('\n\n');
    };
    const dorme = (ms) => new Promise(ok => setTimeout(ok, ms));
    const inPausa = (e) => !!e?.transitorio || /in pausa per i limiti|Limite gratuito raggiunto/i.test(String(e?.message || e));
    const SOVRACCARICO = /sovraccaric|non raggiungibil/i;
    function attesaRevisore() {
        const ora = Date.now(), fine = Object.values(IA.snapshotQuote().provider)
            .filter(x => x.haChiave && x.ripristinoIl && x.ripristinoIl > ora).map(x => x.ripristinoIl);
        return Math.min(90e3, Math.max(1e3, fine.length ? Math.min(...fine) - ora + 500 : 65e3));
    }
    function campiNuovi(c, d) {
        if (!c || typeof c !== 'object' || Array.isArray(c))
            return {};
        if (!d.o) {
            const v = c, a = [v.risposte, v.opzioni, [(String(v.passaggi || '').match(/risposta è «([^»]+)»/) || [])[1]]].find(x => Array.isArray(x) && typeof x[0] == 'string' && x[0].trim()), q = String(v.domanda || '');
            return { ...v, risposte: a, domanda: a && q && !q.includes('……') ? q.replace(RegExp(a[0].replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'i'), '……') : v.domanda };
        }
        const v = c, s = (x) => typeof x === 'string' && x.trim() ? x : '', out = { ...v };
        const corr = s(v.corretta) || d.o[0], o = d.o.slice(), ew = Array.isArray(d.ew) ? d.ew.slice() : [];
        if (Array.isArray(v.distrattori) && !Array.isArray(v.opzioni)) {
            v.distrattori.forEach((x, k) => {
                const y = x && typeof x === 'object' ? x : null;
                const n = Number(y?.n) || k + 1, t = typeof x === 'string' ? x : s(y?.opzione);
                if (n >= 1 && n <= 4 && t) {
                    o[n] = t;
                    if (s(y?.perche))
                        ew[n - 1] = String(y.perche);
                }
            });
            o[0] = corr;
            out.opzioni = o;
            if (!Array.isArray(v.perche))
                out.perche = ew;
        }
        else if (Array.isArray(v.opzioni) && v.opzioni.length === 4)
            out.opzioni = [corr, ...v.opzioni];
        else if (s(v.corretta) && !Array.isArray(v.opzioni)) {
            o[0] = corr;
            out.opzioni = o;
        }
        if (Array.isArray(out.perche) && out.perche.length === 5 && !s(out.perche[0]))
            out.perche = out.perche.slice(1);
        return out;
    }
    async function revisiona(ds, fonti, evita, specifica = '', misure = [], extra = {}) {
        const L = 'ABCDE', ordini = ds.map(d => d.t === 'mcq' ? mescolaU([0, 1, 2, 3, 4]) : d._cp ? mescolaU(d._cp.map((_, k) => k)) : []), abb = ds.some(d => d._cp), tutte = fonti.map(f => f.testo).join('\n\n');
        const cit = (d) => Array.isArray(d.cit) ? d.cit.map((c) => typeof c === 'object' && c && c.t || c) : d.cit;
        const NEGATIVA = /\b(?:tranne|eccetto|ad\s+eccezione|except)\b|(?:quale|quali|cosa|which|what)(?:(?!\b(?:when|if|because|since|while|quando|se|perch|poich|mentre)\b)[^?]){0,80}?(?:\bnon\s+(?:è|e'|sono|rappresenta(?:no)?|appartiene|corrisponde|descrive|vale|valgono|si\s+applica|fa\s+parte|caratterizza)|\s(?:è|e'|sono)\s+(?:fals|errat|sbagliat|scorrett)|\b(?:is|are|does|do)\s+not\b|\b(?:isn|aren|doesn|don)['’]t\b|\bfalse\b|\bincorrect\b|\bleast\b)/i;
        const INDIZI = /indizi|\bcl?ues?\b|ripet|riprend|alla\s+lettera|verbatim|più\s+(?:lung|dettagl)|longest|most\s+detail|concordan|agreement|specular|mirror|gloss|parentes|test-?wis/i;
        const GRAVE = /no[nt]\s+(?:è\s+)?(?:sostenut|support|present)|contra(?:ddi|dict)|anch[e'’]\s*(?:[^\s.;]+\s+){0,4}?(?:corrett|ver[aoie]\b|giust)|also\s+(?:\S+\s+)?(?:correct|true|right)|più\s+rispost|than\s+one|ambigu|difendibil|defensible|inventat|not\s+(?:found\s+)?in\s+the\s+(?:source|text)/i;
        const SBAGLIATA = /(?:corrett[ao]|risposta|answer|key)\s+(?:\S+\s+)?(?:è|e'|risulta|is)\s+(?:\S+\s+)?(?:errat|sbagliat|fals|incorre[ct]t|wrong)/i;
        const LIEVE = /\b(?:nessun\w*|senza|no[nt]?|without)\s+(?:[^\s,.;]+\s+){0,2}?(?:error|ambigu)\w*/gi;
        const nn = (x) => x.toLowerCase().replace(/[^a-z0-9à-ù]+/g, ' ').trim(), NEGA = /(?:^|[^a-zà-ù])(?:non|né|ma|invece|tuttavia|not|no|but|however|instead)(?![a-zà-ù])|errat|sbagliat|fals[aoei]|incorrett|wrong|incorrect/i;
        const elenco = ds.map((d, i) => (d.num ? i + ') [problema: numero e unità] ' + d.q : d.t === 'mcq' ? i + ') ' + d.q + '\n' + ordini[i].map((k, j) => '   ' + L[j] + ') ' + d.o[k]).join('\n') : i + ') ' + (d._cp ? CO.elenco(d, ordini[i]) : '[completamento] ' + d.q)) + (d.applicazione ? '\nApplicazione da verificare: ' + d.applicazione : ''));
        const r = await chiediMisurato(misure, [{ role: 'system', content: 'Sei un revisore severo di quiz universitari italiani. Hai SOLO le fonti. Rispondi in JSON.' },
            { role: 'user', content: 'Risolvi ogni domanda basandoti SOLO sulle fonti, poi controllala. JSON: {"esiti":[{"i":numero,"risposta":"lettera A-E oppure testo del completamento","ambigua":bool,"errori_contenuto":"…o vuoto","errori_italiano":"…o vuoto","applicazione_verificata":bool}]}, un esito per OGNI domanda. applicazione_verificata (se è indicata una applicazione): vera solo se la fonte sostiene questa applicazione e rispondere richiede davvero quella capacità. Segnala in errori_contenuto gli indizi da dettaglio, concordanza grammaticale o ripetizione della consegna, i distrattori implausibili e gli scostamenti dalla specifica confermata; non segnalare che i distrattori sono sbagliati (è il loro scopo). ' + specifica + (abb ? CO.CIECO : '') + ' Segnala come ambigua una multipla con più opzioni difendibili, anche quando le fonti descrivono un\'altra opzione con le stesse proprietà che la domanda chiede. Segnala errori di italiano (ortografia, grammatica, concordanze, punteggiatura) anche piccoli.\n\nDOMANDE:\n' + elenco.join('\n\n') + '\n\nFONTI:\n' + perRevisori(fonti, ds.flatMap(d => cit(d) || []), tutte, ds.flatMap(d => d._riv || [])) }], 'revisiona', { evita, temp: 0, ...extra });
        const esiti = new Map(), cieca = new Map(), verifica = new Set(), lievi = new Set();
        for (const x of (r.j && r.j.esiti) || []) {
            if (!x || !Number.isInteger(x.i) || !ds[x.i])
                continue;
            const i = x.i, d = ds[i], p = [];
            if (typeof x.ambigua === 'string' && /^(?:true|false|s[iì]|no)$/i.test(x.ambigua.trim()))
                x.ambigua = /^(?:true|s)/i.test(x.ambigua.trim());
            for (const k of ['errori_contenuto', 'errori_italiano'])
                if (x[k] == null || x[k] === false)
                    x[k] = '';
            if (typeof x.risposta === 'string' && d.t === 'mcq')
                x.risposta = x.risposta.replace(/^\W*(?:[Oo]pzione|[Rr]isposta|[Oo]ption|[Aa]nswer)?\W*([A-E])\b.*$/s, '$1');
            if (d._cp && x.risposta && typeof x.risposta === 'object')
                x.risposta = JSON.stringify(x.risposta);
            if (esiti.has(i) || typeof x.risposta !== 'string' || !x.risposta.trim() ||
                typeof x.ambigua !== 'boolean' || typeof x.errori_contenuto !== 'string' || typeof x.errori_italiano !== 'string') {
                esiti.set(i, ['Esito incompleto o duplicato.']);
                continue;
            }
            if (d.t === 'mcq') {
                const lettera = x.risposta.trim().toUpperCase();
                const k = /^[A-E]$/.test(lettera) ? L.indexOf(lettera) : -1;
                if (k >= 0 && ordini[i][k] !== 0)
                    cieca.set(i, ordini[i][k]);
                if (k < 0 || ordini[i][k] !== 0)
                    p.push('il revisore, risolvendola alla cieca, ha scelto un\'altra opzione: la domanda è ambigua o la risposta indicata è sbagliata');
            }
            else if (d._cp)
                p.push(...CO.verdetto(d, x.risposta, ordini[i]));
            else if (d.num) {
                const no = PR.cieco(x.risposta, d.num);
                if (no)
                    p.push(no);
            }
            else if (!giustaR(String(x.risposta || ''), d.a || []))
                p.push('il revisore ha completato con «' + String(x.risposta || '').slice(0, 40) + '»: rendi la frase univoca o aggiungi la variante se corretta');
            if (d.applicazione && x.applicazione_verificata !== true)
                d.appNo = 1;
            if (x.ambigua)
                p.push('più risposte difendibili');
            {
                const t0 = String(x.errori_contenuto || '').trim(), g = d.t === 'mcq' ? L[ordini[i].indexOf(0)] : '', lettere = (y) => d.t === 'mcq' ? [...y.matchAll(/\b([A-E])\b(?![a-zà-ù'’])/g)].map(m => m[1]) : [];
                const t = t0.split(/(?<=[.;!?])\s+/).filter(f => { const l = lettere(f); return !(g && l.length && l.every(y => y === g) && /(?:^|\s)(?:è|e'|risulta|is)\s+(?:quella\s+|la\s+risposta\s+|the\s+)?(?:corrett|giust|esatt|correct|right)/i.test(f) && !NEGA.test(f)); }).join(' ');
                const lt = lettere(t);
                const solo = lt.length && !lt.includes(g), vero = /difendibil|anch[e'’]\s*(?:ess[oa]\s*)?ver|ambigu|equivalent/i.test(t) || /(?<!\b(?:non|not|né|nor)\s+(?:\S+\s+){0,2})\b(?:corrett[oaie]|correct)\b/i.test(t);
                const co = d.t === 'mcq' ? nn(String(d.o[0])) : '', conferma = co.length >= 3 && nn(t).includes(co) && lt.every(x => x === g) && !NEGA.test(t);
                const indizio = d.t === 'mcq' && !p.length && INDIZI.test(t) && ![GRAVE, SBAGLIATA].some(r => r.test(t.replace(LIEVE, ' '))) && !t.split(/(?<=[.;!?])\s+/).some(f => lettere(f).includes(g) && /errat|sbagliat|fals[aoei]\b|incorre[ct]t|wrong|non\s+(?:è\s+)?corrett/i.test(f));
                if (t && !conferma && !(solo && !vero)) {
                    if (indizio) {
                        d._correggi = (d._correggi || []).concat('indizi: ' + t + ' (togli l\'indizio cambiando il meno possibile: corretta con parole tue, opzioni di lunghezza e dettaglio simili; contenuto e risposta giusta restano)');
                        lievi.add(i);
                    }
                    else {
                        p.push('contenuto: ' + t);
                        if (!lt.length)
                            verifica.add(i);
                    }
                }
            }
            if (x.errori_italiano && String(x.errori_italiano).trim().length > 0) {
                if (!p.length && (d.t !== 'fill' || d.num)) {
                    d._correggi = (d._correggi || []).concat('italiano: ' + String(x.errori_italiano).trim() + ' (correggi solo se l\'errore c\'è davvero, cambiando solo quelle parole)');
                    lievi.add(i);
                }
                else
                    p.push('italiano: ' + x.errori_italiano);
            }
            esiti.set(i, p);
        }
        if (ds.some(d => d.num))
            await PR.riconta(ds, esiti, m => chiediMisurato(misure, m, 'revisiona', { evita, temp: 0, ...extra }));
        const arbitra = (i) => cieca.has(i) && !!esiti.get(i)?.length && esiti.get(i).slice(1).every(m => m.startsWith('contenuto: '));
        const rilievo = (i) => (esiti.get(i) || []).slice(1).map(m => m.slice(11)).join(' ');
        const daVerificare = (i) => verifica.has(i) && !cieca.has(i) && esiti.get(i)?.length === 1;
        const sp = senzaPerche(), correzioni = ds.flatMap((d, i) => esiti.get(i)?.length === 0 || arbitra(i) || daVerificare(i) ? [d.t === 'mcq'
                ? { i, ...(d._correggi ? { correggi: d._correggi } : {}), domanda: d.q, ...(NEGATIVA.test(d.q) ? { forma: 'negativa' } : {}), corretta: d.o[0],
                    distrattori: d.o.slice(1).map((o, k) => sp ? { n: k + 1, opzione: o } : { n: k + 1, opzione: o, perche: Array.isArray(d.ew) ? d.ew[k] : '' }), passaggi: d.e, citazioni: cit(d),
                    ...(arbitra(i) ? { scelto_alla_cieca: cieca.get(i), ...(rilievo(i) ? { rilievo_cieco: rilievo(i) } : {}) } : {}) }
                : d._cp ? { i, ...(d._correggi ? { correggi: d._correggi } : {}), domanda: d.q, coppie: d.coppieOk, passaggi: d.e, citazioni: cit(d) }
                    : { i, ...(d._correggi ? { correggi: d._correggi } : {}), domanda: d.q, risposte: d.a, mostrata: d.show, passaggi: d.e, errori_tipici: d.ew, citazioni: cit(d) }] : []);
        let riparate = 0, giudizi = [];
        if (correzioni.length) {
            const cc = correzioni.flatMap(x => x.citazioni || []);
            const controllo = await chiediMisurato(misure, [
                { role: 'system', content: 'Sei un revisore delle correzioni didattiche. Le FONTI sono l\'unica verità. Rispondi in JSON.' },
                { role: 'user', content: (abb ? CO.CORREZIONI : '') + 'Per ogni domanda controlla sulle FONTI: (1) la corretta (o le risposte accettate) è sostenuta e completa; (2) ognuno dei 4 distrattori è davvero sbagliato; (3) il «perche» di ogni distrattore è vero e spiega PROPRIO quell\'opzione; (4) passaggi, formule e unità sono corretti e le citazioni sostengono la risposta (il rimando alla pagina «(p. 12)» nei passaggi e nei «perche» è voluto, non è un errore); (5) ogni distrattore è plausibile per chi ha studiato poco: stesso argomento e stessa forma della corretta, non assurdo, non casuale, non palesemente fuori tema. Restituisci {"correzioni":[{"i":numero,"corretta_ok":bool,"distrattori_errati":[4 bool: true se il distrattore n.1..4 è davvero sbagliato],"distrattori_deboli":[4 bool: true se il distrattore n.1..4 è assurdo o non plausibile],"perche_ok":[4 bool: true se il «perche» del distrattore n.1..4 è vero e riguarda proprio lui],"passaggi_ok":bool,"problema":"breve, vuoto se tutto va","perche_nuovi":{"n":"solo per un «perche» falso: il perché vero di quel distrattore, dalle fonti"},"distrattori_nuovi":{"n":{"opzione":"solo per un distrattore anch\'esso corretto o debole: un errore plausibile dello stesso argomento, sbagliato secondo le FONTI, lungo come gli altri","perche":"…"}},"passaggi_nuovi":["solo se passaggi_ok è false: i passaggi corretti"],"campi_nuovi":{"domanda":"…","opzioni":["la corretta per prima","…5"],"perche":["…4"],"passaggi":["…"]}}]}, uno per OGNI domanda (completamenti: elenchi vuoti). «scelto_alla_cieca» = distrattore scelto da chi non aveva la soluzione: controlla bene se è davvero sbagliato; «rilievo_cieco» = la sua obiezione: se è fondata scrivila in «problema». «correggi»: difetti di forma da togliere: rispondi anche con «campi_nuovi» (completamenti: «domanda» con «……» al posto della risposta e sempre «risposte», tradotte), solo i campi che cambi, cambiando il meno possibile e fedele alle FONTI. «forma»: «negativa» (quale è falsa, NON, tranne): la corretta è l\'affermazione falsa o esclusa e i distrattori sono affermazioni VERE; «davvero sbagliato» vuol dire che non risponde alla domanda e il «perche» spiega perché è vera.\n'.replace(sp ? /\(3\)[^;]*; | e nei «perche»|"perche_ok":[^\]]*\],|"perche_nuovi":\{[^}]*\},|,"perche":"…"|"perche":\["…4"\],| e il «perche»[^.]*/g : /^$/, '') + JSON.stringify(correzioni) + '\nFONTI:\n' + perRevisori(fonti, cc, citate(cc, tutte) || tutte, correzioni.flatMap(x => ds[x.i]._riv || [])) },
            ], 'revisiona', { evita, temp: 0, ...extra });
            const cj = controllo.j || {};
            giudizi = Array.isArray(cj.correzioni) ? cj.correzioni : Array.isArray(cj.corrections) ? cj.corrections : Array.isArray(cj) ? cj : [];
            for (const { i } of correzioni) {
                const voci = giudizi.filter(v => v && typeof v === 'object' && Number(v.i) === i), v = voci[0] || {}, pr = [v.problema, v.issue, v.problem].find(x => x !== undefined);
                const testo0 = pr === null || pr === false ? '' : Array.isArray(pr) ? pr.filter(Boolean).join('; ') : typeof pr === 'string' ? pr.trim() : undefined;
                const soloPagina = v.passaggi_ok === false && typeof testo0 === 'string' && SOLO_PAGINA.test(testo0), testo = soloPagina ? '' : testo0;
                const no = (x) => Array.isArray(x) ? x.map((y, k) => y === false ? k + 1 : 0).filter(Boolean) : [], pk = sp ? [] : no(v.perche_ok);
                const dn = v.distrattori_nuovi, nd = Array.isArray(dn) ? Object.fromEntries(dn.map((y, k) => [y && y.n || k + 1, y])) : dn && typeof dn === 'object' && 'n' in dn && 'opzione' in dn ? { [dn.n]: dn } : dn;
                v.distrattori_nuovi = nd;
                let de = no(v.distrattori_errati).filter(() => !(NEGATIVA.test(String(ds[i].q)) && !cieca.has(i)));
                if (de.length && !testo && v.corretta_ok === true && !cieca.has(i) && !daVerificare(i) && !de.some(k => nd && typeof nd === 'object' && (nd[k] || nd[String(k)])))
                    de = [];
                const d = ds[i], co = d.t === 'mcq' ? nn(String(d.o[0])) : '';
                const conferma = co.length >= 8 && typeof testo === 'string' && nn(testo).includes(co);
                const m = [v.corretta_ok === false && !conferma && 'la risposta corretta non è sostenuta dalle fonti', de.length && 'distrattore ' + de.join(', ') + ' anch\'esso corretto',
                    pk.length && '«perché» del distrattore ' + pk.join(', ') + ' falso o di un\'altra opzione', v.passaggi_ok === false && !soloPagina && 'passaggi errati'].filter(Boolean);
                const bool = typeof v.corretta_ok === 'boolean' || typeof v.passaggi_ok === 'boolean';
                if (m.length && v.corretta_ok === true && voci.length === 1 && !cieca.has(i) && !daVerificare(i) && d.t === 'mcq') {
                    const nuovo = (o, n) => o && typeof o === 'object' ? o[n] ?? o[String(n)] : undefined, tx = (x) => typeof x === 'string' && x.trim().length >= 3;
                    const n = { ...d, o: d.o.slice(), ew: d.ew.slice(), e: d.e };
                    let pieno = true;
                    for (const k of pk) {
                        const t = nuovo(v.perche_nuovi, k);
                        if (tx(t))
                            n.ew[k - 1] = t;
                        else
                            pieno = false;
                    }
                    for (const k of de) {
                        const t = nuovo(v.distrattori_nuovi, k);
                        if (t && tx(t.opzione) && (sp || tx(t.perche))) {
                            n.o[k] = t.opzione;
                            n.ew[k - 1] = t.perche;
                        }
                        else
                            pieno = false;
                    }
                    if (v.passaggi_ok === false && !soloPagina) {
                        if (Array.isArray(v.passaggi_nuovi) && v.passaggi_nuovi.length >= 3 && v.passaggi_nuovi.every(tx))
                            n.e = v.passaggi_nuovi;
                        else
                            pieno = false;
                    }
                    if (pieno && !controlla(n, tutte, []).length) {
                        Object.assign(d, n);
                        esiti.set(i, []);
                        riparate++;
                        continue;
                    }
                }
                const deb = Array.isArray(v.distrattori_deboli) ? v.distrattori_deboli.map((y, k) => y === true ? k + 1 : 0).filter(Boolean) : [];
                if (deb.length && !m.length && voci.length === 1 && v.corretta_ok !== false && !cieca.has(i) && !daVerificare(i) && d.t === 'mcq' && esiti.get(i)?.length === 0) {
                    const nuovo = (o, n) => o && typeof o === 'object' ? o[String(n)] : undefined, tx = (x) => typeof x === 'string' && x.trim().length >= 3;
                    const n = { ...d, o: d.o.slice(), ew: Array.isArray(d.ew) ? d.ew.slice() : d.ew };
                    let cambiate = 0;
                    for (const k of deb) {
                        const t = nuovo(v.distrattori_nuovi, k);
                        if (t && tx(t.opzione) && (sp || tx(t.perche)) && Array.isArray(n.ew)) {
                            n.o[k] = t.opzione;
                            n.ew[k - 1] = t.perche;
                            cambiate++;
                        }
                    }
                    if (cambiate && !controlla(n, tutte, []).length) {
                        Object.assign(d, n);
                        riparate++;
                    }
                }
                if (cieca.has(i)) {
                    const k = cieca.get(i);
                    if (!m.length && (!rilievo(i) || !testo) && v.corretta_ok === true && Array.isArray(v.distrattori_errati) && v.distrattori_errati[k - 1] === true)
                        esiti.set(i, []);
                    continue;
                }
                if (daVerificare(i)) {
                    if (voci.length === 1 && !m.length && !testo)
                        esiti.set(i, []);
                    else if (voci.length === 1 && (m.length || testo))
                        esiti.set(i, ['Correzione: ' + (m.length ? m.join('; ') + (testo ? ' (' + testo + ')' : '') : testo)]);
                    continue;
                }
                if (voci.length !== 1 || (!bool && testo === undefined))
                    esiti.set(i, ['Esito incompleto o duplicato.']);
                else if (m.length || (!bool && testo))
                    esiti.set(i, ['Correzione: ' + (m.length ? m.join('; ') + (testo ? ' (' + testo + ')' : '') : testo)]);
            }
        }
        for (const [i, d] of ds.entries()) {
            if (!d._correggi)
                continue;
            const gz = giudizi.find(x => x && typeof x === 'object' && Number(x.i) === i) || {}, v = campiNuovi(gz.campi_nuovi, d), tx = (x, n) => Array.isArray(x) && x.every(y => typeof y === 'string' && y.trim()) && (!n || x.length === n);
            const n = { ...d, q: typeof v.domanda === 'string' && v.domanda.trim().length >= 15 ? v.domanda : d.q, o: tx(v.opzioni, 5) ? v.opzioni : d.o, ew: tx(v.perche, 4) ? v.perche : d.ew, e: tx(v.passaggi) && v.passaggi.length >= 3 ? v.passaggi : d.e,
                ...(d.t === 'fill' && tx(v.risposte) ? { a: v.risposte, show: v.risposte[0] } : {}), ...(d._cp ? CO.correggi({ ...d, q: v.domanda || d.q }, v) : {}) };
            delete n._correggi;
            const cambiato = JSON.stringify([n.q, n.o, n.ew, n.e, n.a, n.show]) !== JSON.stringify([d.q, d.o, d.ew, d.e, d.a, d.show]), quota = d._correggi.some((m) => /in troppe domande/.test(m));
            const pr = [gz.problema, gz.issue, gz.problem].find(x => x !== undefined);
            const sciolto = !cambiato && lievi.has(i) && d._correggi.every((m) => /^(?:italiano|indizi):/.test(m)) && !(Array.isArray(pr) ? pr.filter(Boolean).join('') : typeof pr === 'string' ? pr.trim() : '');
            if (esiti.get(i)?.length === 0 && sciolto)
                continue;
            if (esiti.get(i)?.length === 0 && cambiato && !controlla(n, tutte, []).length && (!quota || correttaLunga(n.o) === 0)) {
                Object.assign(d, n);
                riparate++;
            }
            else
                esiti.set(i, [FORMA]);
        }
        if (riparate)
            misure[misure.length - 1].riparate = riparate;
        return { esiti, modello: r.modello, prov: r.prov };
    }
    let CO, PR;
    async function scrivi(c, nM, nF, feedback, passo) {
        const out = [], { o, applicazioni } = c;
        let nA = c.nAbb || 0, nP = c.nNum || 0;
        const blocco = async (multiple, completamenti, abb = 0, num = 0) => {
            const col = (m) => { if (abb)
                m = CO.messaggi(m, abb); return num ? PR.messaggi(m, num) : m; };
            const tutte = c.gia.concat(c.buone.concat(out).map(d => d.q)), oo = { ...o, extra: [o.extra, c.specifica].filter(Boolean).join('\n') };
            const senza = c.budgetPrompt ? col(msgGenera(oo, c.fonti, multiple, completamenti, [], applicazioni, feedback)).reduce((t, m) => t + m.content.length, 0) : 0;
            const gia = ultimeGia(tutte, c.budgetPrompt ? Math.min(GIA_MAX, c.budgetPrompt - senza) : GIA_MAX);
            let fq = null;
            if (multiple && !completamenti && !abb && !num && variante() === 'fatti') {
                await caricaChunk('quiz-fatti.js', () => typeof FattiQuiz !== 'undefined');
                fq = await FattiQuiz.prepara((m, op) => chiediMisurato(c.misure, m, 'genera', op), oo, numera(c.fonti), multiple, gia, x => c.modelli.add(x));
            }
            const r = await chiediMisurato(c.misure, col(msgGenera(oo, c.fonti, fq ? fq.fatti.length : multiple, fq ? 0 : completamenti, gia, applicazioni, feedback, fq?.testo)), 'genera', { temp: .5, attese: (multiple + completamenti + abb + num) * IA.TOK_DOMANDA, schema: fq ? FattiQuiz.schema(schema(true)) : [abb && CO, num && PR].reduce((s, x) => x ? x.schema(s, !multiple) : s, schema(!!multiple || !!abb || !!num)) });
            c.modelli.add(r.modello);
            if (c.imparaApplicazioni && !applicazioni.length && Array.isArray(r.j?.applicazioni)) {
                for (const nome of r.j.applicazioni) {
                    if (typeof nome === 'string' && nome.trim() && !applicazioni.includes(nome.trim()))
                        applicazioni.push(nome.trim());
                }
            }
            for (const [i, d] of (r.j?.domande || []).slice(0, multiple + completamenti).concat(abb ? CO.leggi(r.j, abb, s => citDaNumeri([{ s }], c.fonti)[0]) : [], num ? PR.daAI(r.j, num, s => citDaNumeri([{ s }], c.fonti)) : []).entries()) {
                const applicazione = typeof d.applicazione === 'string' ? d.applicazione.trim() : '';
                if (c.soloApplicazione && applicazione !== c.soloApplicazione)
                    continue;
                const fill = !multiple && d && !d.num && typeof d.q === 'string' ? { a: typeof d.a === 'string' ? [d.a] : d.a,
                    q: /……|\.\.\.|___/.test(d.q) ? d.q : d.q.replace(/\[\s*…+\s*\]|\(\s*…+\s*\)|_{2,}|…+/, '……') } : {};
                out.push({ ...d, ...fill, cit: d._cp || d.num ? d.cit : citDaNumeri(fq ? [{ s: FattiQuiz.s(fq.fatti, d, i) }] : d.cit, c.fonti), _prov: r.prov, _da: r.prov + (r.modello ? ':' + r.modello : ''), applicazione: applicazioni.includes(applicazione) ? applicazione : undefined,
                    t: d._cp || d.num ? d.t : multiple ? 'mcq' : 'fill', lv: multiple || d._cp || d.num ? d.lv : 'Completamento', ...CategoriaQuiz.decidi(d, o.categoria) });
            }
        };
        let extra = [];
        if (variante() === 'L' && !c.soloApplicazione && c.o.categoria !== 'raffinamento' && await caricaChunk('quiz-cantiere.js', () => typeof CantiereQuiz !== 'undefined').then(() => typeof CantiereQuiz !== 'undefined', () => 0)) {
            const { frasi, pag } = numera(c.unita || c.fonti), gia = c.cantiere || (c.cantiere = new Set(c.gia.concat(c.buone.map(d => d.q)).map(n2)));
            const s = CantiereQuiz.scegli(CantiereQuiz.genera(frasi, pag), c.testoFonti, c.unita, q => !gia.has(n2(q)) && !!gia.add(n2(q)), nM, nF, nF ? 0 : Math.floor((c.quotaT3 || 0) * nM));
            ({ nM, nF, extra } = s);
            for (const { tipo, n, ...d } of s.out) {
                out.push({ ...d, _prov: 'cantiere', _da: 'cantiere' });
                c.modelli.add('cantiere');
                (c.provate || (c.provate = [])).push(d.q);
            }
        }
        for (let k = 0; k < nM; k += LOTTO_DOMANDE) {
            passo('Scrivo le multiple ' + (k + 1) + '–' + Math.min(nM, k + LOTTO_DOMANDE) + '…');
            await blocco(Math.min(LOTTO_DOMANDE, nM - k), 0, nA, nP);
            nA = nP = 0;
        }
        if (nA || nP) {
            passo('Scrivo i collegamenti…');
            await blocco(0, 0, nA, nP);
        }
        if (nF) {
            passo('Scrivo i completamenti…');
            await blocco(0, nF);
        }
        if (extra.length) {
            c.fonti = c.fonti.concat(extra);
            c.testoFonti += '\n\n' + extra.map(f => f.testo).join('\n\n');
        }
        return out;
    }
    const FORMA = 'Difetti di forma non riparati dal revisore.';
    const RIPARABILE = /^(?:la corretta è la più lunga|la corretta è contenuta|opzioni uguali|opzioni equivalenti|la corretta ha un formato|distrattori estremi|parole inglesi|servono 4 «perché|«perché è sbagliata» non corrisponde|riferimento al testo|correzione passo-passo troppo corta)/;
    async function gruppo(c, nM, nF, feedback, passo, giro = 1) {
        const rip = c.riprendi;
        if (rip) {
            rip.modelli.forEach(m => c.modelli.add(m));
            delete c.riprendi;
        }
        const candidate = rip ? rip.candidate : await scrivi(c, nM, nF, feedback, passo);
        passo('Controlli automatici (giro ' + giro + ')…');
        const problemi = new Map(), sospese = new Map();
        candidate.forEach((d, i) => { const p = controlla(d, c.testoFonti, c.banca.concat(c.buone.map(x => x.q), candidate.filter((_, j) => j !== i).map(x => x.q))); if (p.length)
            problemi.set(d, p); });
        {
            const mcq = (x) => x && x.t === 'mcq' && Array.isArray(x.o) && x.o.length >= 4;
            let tot = c.buone.filter(mcq).length, lunghe = c.buone.filter(x => mcq(x) && correttaLunga(x.o) > 0).length;
            for (const d of candidate) {
                if (problemi.has(d) || !mcq(d))
                    continue;
                if (correttaLunga(d.o) === 1) {
                    if (lunghe && (lunghe + 1) > LUNGA.quota * (tot + 1)) {
                        problemi.set(d, ['la corretta è la più lunga in troppe domande (oltre il ' + Math.round(100 * LUNGA.quota) + '%): accorciala o allunga i distrattori']);
                        continue;
                    }
                    lunghe++;
                }
                tot++;
            }
        }
        {
            const t = {};
            for (const d of candidate) {
                const k = String(d._prov || '');
                if (!k)
                    continue;
                (t[k] = t[k] || [0, 0])[1]++;
                if (!problemi.has(d))
                    t[k][0]++;
            }
            for (const k in t)
                IA.segnalaQualita('genera', k, t[k][0], t[k][1]);
        }
        for (const d of candidate) {
            const p = problemi.get(d), quattro = Array.isArray(d.o) && d.o.length === 4 && d.o.every((x) => typeof x === 'string' && x.trim());
            if (p && (d.t === 'mcq' && Array.isArray(d.o) && (d.o.length === 5 || quattro) && p.every(m => RIPARABILE.test(m) || (quattro && /^servono 5 opzioni/.test(m)))
                || (d.t === 'fill' || d._cp) && p.every(m => /^parole inglesi/.test(m) || d._cp && /^(?:coppie troppo|riferimento al)/.test(m)))) {
                d._correggi = p.map(m => quattro && /^servono 5 opzioni/.test(m) ? 'servono 5 opzioni: manca un distrattore, aggiungilo come n 4 (sbagliato secondo le FONTI, plausibile, della stessa forma degli altri) con il suo «perché»' : m);
                problemi.delete(d);
            }
        }
        const sane = candidate.filter(d => !problemi.has(d));
        if (sane.length) {
            passo('Revisione indipendente: un altro modello risolve le domande alla cieca e controlla l\'italiano…');
            const gen = Array.from(c.modelli).pop() || '';
            try {
                const rv = await revisiona(sane, c.fonti, gen, c.specifica, c.misure).catch(async (e) => {
                    if (c.rilanciaRevisione || !inPausa(e))
                        throw e;
                    const ms = attesaRevisore();
                    passo('Il revisore è ' + (SOVRACCARICO.test(String(e?.message || e)) ? 'sovraccarico' : 'in pausa per il limite gratuito') + ': riprendo alle ' + new Date(Date.now() + ms).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit', second: '2-digit' }) + '…');
                    await dorme(ms);
                    return revisiona(sane, c.fonti, gen, c.specifica, c.misure);
                });
                c.modelli.add(rv.modello);
                {
                    const manca = sane.map((_, i) => i).filter(i => { const e = rv.esiti.get(i); return !e || e[0] === 'Esito incompleto o duplicato.'; });
                    if (manca.length) {
                        const r2 = await revisiona(manca.map(i => sane[i]), c.fonti, gen, c.specifica, c.misure).catch(() => null);
                        if (r2) {
                            c.modelli.add(r2.modello);
                            manca.forEach((i, k) => { const e = r2.esiti.get(k); if (e && e[0] !== 'Esito incompleto o duplicato.')
                                rv.esiti.set(i, e); });
                        }
                    }
                }
                {
                    const mal = sane.filter((_, i) => { const e = rv.esiti.get(i); return !e || e[0] === 'Esito incompleto o duplicato.' || e.some(m => /ha scelto un'altra opzione/.test(m)); }).length;
                    if (rv.prov)
                        IA.segnalaQualita('revisiona', rv.prov, sane.length - mal, sane.length);
                }
                sane.forEach((d, i) => {
                    const p = rv.esiti.get(i);
                    if (c.scheda && d.applicazione !== c.scheda.copertura)
                        sospese.set(d, 'Copertura della scheda non confermata.');
                    else if (!p || p[0] === 'Esito incompleto o duplicato.')
                        sospese.set(d, p ? p[0] : 'Esito del revisore mancante.');
                    else if (d.appNo && c.soloApplicazione)
                        sospese.set(d, 'Applicazione didattica da verificare.');
                    else if (d._correggi && p.length && p[0] === FORMA)
                        problemi.set(d, d._correggi);
                    else if (p.length) {
                        sospese.set(d, p.join(' · '));
                        problemi.set(d, p);
                    }
                    if (d.appNo) {
                        if (!c.soloApplicazione)
                            delete d.applicazione;
                        delete d.appNo;
                    }
                    delete d._correggi;
                });
                await votoGiudici(sane, rv.esiti, c, gen, sospese, problemi, passo);
            }
            catch (e) {
                if (c.rilanciaRevisione) {
                    if (e && typeof e === 'object')
                        e.daRivedere = { candidate: candidate.map(d => { const x = { ...d }; delete x._correggi; return x; }), modelli: Array.from(c.modelli) };
                    throw e;
                }
                if (inPausa(e))
                    c.revisoreInPausa = true;
                passo(c.revisoreInPausa ? 'Revisore ancora in pausa: salvo le domande da rivedere, le rigeneri o le rivedi quando l’AI torna disponibile.' : 'Revisione interrotta. Salvo le domande da rivedere.');
                sane.forEach(d => { if (d._correggi) {
                    problemi.set(d, d._correggi);
                    delete d._correggi;
                }
                else
                    sospese.set(d, c.revisoreInPausa ? 'Revisione non fatta: l’AI gratuita era in pausa.' : 'Revisione interrotta.'); });
            }
        }
        problemi.forEach(p => impara(p, c.o.materia));
        const ridotteD = new Set(), pronte = sane.filter(d => !sospese.has(d) && !problemi.has(d));
        const togli = (d, k) => { const m = d.o.length; d.o.splice(k, 1); if (Array.isArray(d.ew) && d.ew.length === m - 1)
            d.ew.splice(k - 1, 1); ridotteD.add(d); };
        for (const d of pronte)
            for (let n = 0, k = 0; n < 2 && Array.isArray(d.o) && d.o.length > 3 && (k = daTogliere(d)); n++)
                togli(d, k);
        const scelte = pronte.filter(d => d.t === 'mcq' && Array.isArray(d.o) && d.o.every((x) => typeof x === 'string'));
        if (convergenti)
            convergenti(scelte.map(d => d.o)).forEach((k, i) => togli(scelte[i], k));
        const ridotte = ridotteD.size;
        {
            const motivi = {};
            for (const d of candidate)
                if (problemi.has(d) || sospese.has(d))
                    for (const k of new Set((problemi.get(d) || [sospese.get(d)]).map(classe)))
                        motivi[k] = (motivi[k] || 0) + 1;
            const altri = Array.from(new Set(candidate.flatMap(d => problemi.get(d) || (sospese.has(d) ? [sospese.get(d)] : [])).filter(m => classe(m) === 'altro'))).slice(0, 4).map(m => m.slice(0, 160));
            c.misure.push({ fase: 'esito', caratteri: 0, candidate: candidate.length, revisionate: sane.length, pronte: sane.filter(d => !sospese.has(d) && !problemi.has(d)).length, motivi, ...(ridotte ? { ridotte } : {}), ...(altri.length ? { altri } : {}) });
        }
        return { pronte: sane.filter(d => !sospese.has(d) && !problemi.has(d)), sospese: Array.from(sospese), scartate: candidate.filter(d => problemi.has(d) && !sospese.has(d)).length,
            difetti: candidate.filter(d => problemi.has(d) || sospese.has(d)).map(d => [d, (problemi.get(d) || [sospese.get(d)]).join('; ')]) };
    }
    async function finestraLotto(o, fonti, da, vicino) {
        const base = msgGenera(o, [], o.nMcq, o.nFill, [], [], '').reduce((t, m) => t + m.content.length, 0) + RISERVA_LOTTO + (o.nAbb ? CO.regola(o.nAbb).length : 0) + (o.nNum ? PR.regola(o.nNum).length : 0);
        const budget = await IA.budgetComune('genera', IA.USCITA.genera, base + 2000);
        if (budget === null)
            return null;
        const max = Math.min(FONTE_LOTTO, Math.floor((budget - base) / 1.08));
        if (fonti.reduce((t, f) => t + f.testo.length, 0) <= max)
            return null;
        const pagine = fonti.flatMap(f => f.testo.split(/(?=\[\[)/).filter(p => p.trim()).flatMap(p => {
            const testa = (p.match(/^\[\[[^\]]*\]\]/) || [''])[0];
            return CodaQuizRunner.pagineTesto(p.slice(testa.length), Math.min(5000, max - testa.length - 2)).map(x => ({ f, testa, testo: x.testo }));
        }));
        if (!pagine.length)
            return null;
        const v = n2(vicino || '').slice(0, 60), i = v ? pagine.findIndex(p => n2(p.testo).includes(v)) : -1;
        const { scelti: scelte, cursore } = CodaQuizRunner.finestra(pagine, i < 0 ? da : i, max, p => p.testa.length + 2);
        const per = new Map();
        for (const p of scelte) {
            const a = per.get(p.f) || [];
            a.push((p.testa ? p.testa + '\n' : '') + p.testo);
            per.set(p.f, a);
        }
        return { fonti: Array.from(per, ([f, t]) => ({ ...f, testo: t.join('\n\n') })), cursore, budget };
    }
    const RISERVA_LOTTO = 800;
    async function crea(o, passo, destinazione) {
        const { nAbb, nNum } = o;
        if (nNum)
            PR = await caricaProblemi();
        if (nAbb)
            await caricaChunk('quiz-collega.js', () => typeof CollegaQuiz !== 'undefined').then(() => { CO = CollegaQuiz; });
        const chiavi = Array.from(new Set((o.argomento + ' ' + o.extra).split(/[\s,;:/()«»"]+/).map(n2).filter(w => w.length > 3))).slice(0, 12);
        const fonti = [];
        const testoIncollato = o.testoIncollato?.trim();
        const quota = limiteTesto(o.fonti.length + (testoIncollato ? 1 : 0));
        if (testoIncollato) {
            if (testoIncollato.length > quota && !destinazione)
                throw new Error('Il testo supera il limite per queste fonti (' + quota + ' caratteri). Riduci il testo o togli una fonte.');
            fonti.push({ id: 'testo-incollato', nome: 'Testo incollato', pagine: '', testo: '[[Testo incollato]]\n' + testoIncollato });
        }
        for (const f of o.fonti) {
            const x = await leggi(f, chiavi, quota, passo, o.argomento);
            if (x)
                fonti.push(x);
        }
        if (!fonti.length)
            throw new Error('Nelle fonti scelte non ho trovato pagine su «' + o.argomento + '». Prova parole chiave diverse (sinonimi, nome del capitolo) o altre fonti.');
        const scheda = o.scheda === undefined ? undefined : o.pianoSchede?.[o.scheda];
        const misure = [];
        if (scheda) {
            const termini = Array.from(parole(scheda.micro + ' ' + scheda.copertura));
            for (const fonte of fonti) {
                const pagine = fonte.testo.split(/(?=\[\[)/).filter(p => p.trim() && !/^\[\[Testo incollato\]\]\s*$/.test(p));
                if (pagine.length < 2)
                    continue;
                const pertinenti = pagine.filter(p => termini.some(w => parole(p).has(w)));
                if (pertinenti.length)
                    fonte.testo = pertinenti.join('\n');
            }
        }
        const q = destinazione?.quiz, d0 = q && [...q.domande, ...(q.daRivedere || []).map(x => x.domanda)].find(d => d.id === (destinazione?.sostituisci || destinazione?.rigenera?.[0]));
        const tutteFonti = fonti.slice(), finestra = q ? await finestraLotto(o, fonti, q.cursoreFonte || 0, d0?.cit?.[0]?.t) : null;
        if (finestra)
            fonti.splice(0, fonti.length, ...finestra.fonti);
        const testoFonti = fonti.map(f => f.testo).join('\n');
        const banca = ArchivioQuiz.quizTutti().flatMap(r => r.domande.map(d => d.q)).slice(-200);
        if (destinazione)
            banca.push(...destinazione.quiz.domande.map(d => d.q), ...(destinazione.quiz.daRivedere || []).map(x => x.domanda.q));
        const specifica = scheda ? 'Scheda confermata: ' + JSON.stringify(scheda) : '';
        const c = { o, fonti, testoFonti, banca, gia: (destinazione?.quiz.domande || []).map(d => d.q), buone: [], modelli: new Set(), misure, specifica, scheda,
            applicazioni: destinazione?.applicazione ? [destinazione.applicazione] : scheda ? [scheda.copertura] : [...(destinazione?.quiz.applicazioni || [])],
            soloApplicazione: destinazione?.applicazione, imparaApplicazioni: !destinazione || !!destinazione.lotto, budgetPrompt: finestra?.budget };
        const { modelli, applicazioni } = c;
        let scartate = 0, fb = '';
        const sospese = new Map();
        const giri = destinazione?.lotto ? 1 : 3;
        for (let giro = 1; giro <= giri; giro++) {
            const [mancaM, mancaF, mancaA, mancaP] = TIPI_QUIZ.map(t => Math.max(0, chiesteTipo(o, t) - contaTipo(c.buone, t)));
            if (!(mancaM + mancaF + mancaA + mancaP) || c.revisoreInPausa)
                break;
            c.nAbb = mancaA;
            c.nNum = mancaP;
            if (giro > 1)
                passo('Rigenero ' + (mancaM + mancaF + mancaA + mancaP) + ' domande con i problemi trovati…');
            const f2 = giro > 1 && finestra && await finestraLotto(o, tutteFonti, q.cursoreFonte || 0, d0?.cit?.[0]?.t);
            if (f2)
                Object.assign(c, { fonti: f2.fonti, testoFonti: f2.fonti.map(f => f.testo).join('\n'), budgetPrompt: f2.budget });
            const g = await gruppo(c, mancaM, mancaF, fb, passo, giro);
            c.buone.push(...g.pronte);
            g.sospese.forEach(([d, m]) => sospese.set(d, m));
            scartate += g.scartate;
            fb = g.difetti.slice(0, 8).map(([d, m]) => '- «' + String(d.q).slice(0, 90) + '»: ' + m).join('\n');
        }
        let buone = c.buone;
        buone = TIPI_QUIZ.flatMap(t => buone.filter(d => tipoQuiz(d) === t).slice(0, chiesteTipo(o, t)));
        if (!buone.length && !sospese.size && (!destinazione?.lotto || !scartate && !nAbb && !nNum))
            throw new Error('Nessuna domanda ha superato i controlli. Prova con fonti più pertinenti o un argomento più preciso.');
        const id = destinazione?.quiz.id || 'qc-' + uid();
        const converti = (d, i) => ({ ...(d.cat ? { cat: d.cat, catStimata: d.catStimata } : CategoriaQuiz.decidi(d, o.categoria)), schedaQuiz: o.scheda, id: id + '-' + (destinazione ? uid() : i + 1), sk: id, applicazione: d.applicazione, t: d.t, lv: d.lv, q: String(d.q).trim(), o: d.t === 'mcq' ? d.o.map((x) => String(x).trim()) : undefined,
            a: d.t === 'fill' ? d.a.map(String) : undefined, show: d.t === 'fill' ? String(d.show || d.a[0]) : d._cp ? d.show : undefined, ...(d._cp ? { coppieOk: d.coppieOk } : {}), ...(d.num ? { num: d.num } : {}), e: d.e.map(String), ew: (d.ew || []).map(String), r: String(d.r || fonti[0].nome),
            cit: d.cit.map((c) => {
                const fonte = fonti.find(f => n2(f.testo).includes(n2(c.t)));
                const porzione = fonte?.testo.split(/(?=\[\[)/).find(t => n2(t).includes(n2(c.t)));
                const nome = porzione?.match(/^\[\[([^\]]+)\]\]/)?.[1] || fonte?.nome || '';
                return { t: c.t.trim(), f: nome, l: linkFonte(fonti, nome) };
            }), gen: true });
        const domande = buone.map(converti);
        const daRivedere = TIPI_QUIZ.flatMap(tipo => Array.from(sospese).filter(([d]) => tipoQuiz(d) === tipo)
            .slice(0, chiesteTipo(o, tipo) - contaTipo(domande, tipo))
            .map(([d, motivo], i) => ({ domanda: converti(d, domande.length + (tipo === 'mcq' ? 0 : o.nMcq + (tipo === 'fill' ? 0 : o.nFill)) + i), motivo })));
        if (destinazione) {
            const precedente = destinazione.quiz;
            const attuale = ArchivioQuiz.quiz(id);
            if (!attuale || attuale.deleted || attuale.acc !== precedente.acc || attuale.updatedAt !== precedente.updatedAt) {
                throw new Error('Il quiz è cambiato. Riapri la mappa per aggiornarlo.');
            }
            let pendenti = attuale.daRivedere || [];
            if (destinazione.sostituisci) {
                if (!domande.length)
                    throw new Error('Sostituzione non approvata. La domanda originale resta da rivedere. ' + (daRivedere[0]?.motivo || ''));
                pendenti = pendenti.filter(x => x.domanda.id !== destinazione.sostituisci);
            }
            else if (destinazione.rigenera) {
                const via = new Set();
                for (const tipo of TIPI_QUIZ) {
                    const n = contaTipo(domande, tipo);
                    pendenti.filter(x => tipoQuiz(x.domanda) === tipo && destinazione.rigenera.includes(x.domanda.id)).slice(0, n).forEach(x => via.add(x.domanda.id));
                }
                pendenti = pendenti.filter(x => !via.has(x.domanda.id)).map(x => destinazione.rigenera.includes(x.domanda.id) ? { ...x, tentativi: (x.tentativi || 0) + 1 } : x);
            }
            else {
                pendenti = pendenti.concat(daRivedere);
            }
            const posizione = attuale.domande.findIndex(d => d.id === destinazione.sostituisci);
            const aggiornate = attuale.domande.slice();
            aggiornate.splice(posizione < 0 ? aggiornate.length : posizione, posizione < 0 ? 0 : 1, ...domande);
            const aggiornato = { ...attuale, misure: (attuale.misure || []).concat(misure), domande: aggiornate, daRivedere: pendenti,
                modelli: Array.from(new Set(attuale.modelli.concat(Array.from(modelli)))), scartate: attuale.scartate + scartate };
            if (destinazione.lotto && attuale.ripresa) {
                aggiornato.fonti = tutteFonti.map(f => ({ nome: f.nome, id: f.id, pagine: f.pagine, mimeType: o.fonti.find(x => x.id === f.id)?.mimeType }));
                if (finestra)
                    aggiornato.cursoreFonte = finestra.cursore;
                aggiornato.applicazioni = Array.from(new Set([...(attuale.applicazioni || []), ...applicazioni]));
                const tutte = aggiornato.domande, presF = contaTipo(tutte, 'fill');
                let rip = attuale.ripresa;
                if (o.nFill && !contaTipo(domande, 'fill') && !rip.pianoSchede) {
                    rip = { ...rip, vuotiF: (rip.vuotiF || 0) + 1 };
                    if (rip.vuotiF >= 2 && rip.nFill > presF) {
                        passo('I completamenti non superano i controlli: li sostituisco con ' + (rip.nFill - presF) + ' multiple…');
                        rip = { ...rip, nMcq: rip.nMcq + rip.nFill - presF, nFill: presF };
                    }
                    aggiornato.ripresa = rip;
                }
                rip = ripiegoTipi(rip, domande, aggiornato, o, passo);
                if (TIPI_QUIZ.every(t => contaTipo(tutte, t) >= chiesteTipo(rip, t)))
                    delete aggiornato.ripresa;
            }
            await ArchivioQuiz.salvaQuiz(aggiornato);
            return aggiornato;
        }
        const rec = { id, misure, type: 'qcreato', updatedAt: 0, titolo: o.argomento.charAt(0).toUpperCase() + o.argomento.slice(1), materia: o.materia, argomento: o.argomento, cosa: o.cosa,
            fonti: fonti.map(f => ({ nome: f.nome, id: f.id, pagine: f.pagine, mimeType: o.fonti.find(x => x.id === f.id)?.mimeType })), testoIncollato, applicazioni, domande, daRivedere, creato: new Date().toISOString(), modelli: Array.from(modelli), scartate };
        void ArchivioQuiz.salvaQuiz(rec);
        for (const f of fonti) {
            const pp = new Set();
            for (const d of domande)
                for (const c of d.cit || []) {
                    const m = /p\.\s*(\d+)/.exec(c.f);
                    if (m && n2(c.f).includes(n2(f.nome).slice(0, 15)))
                        pp.add(m[1]);
                }
            if (pp.size)
                MemoriaIA.nota('ricerca', 'pagine', f.id + '|' + o.argomento, Array.from(pp).join(','));
        }
        return rec;
    }
    async function rigeneraTutte(r, passo) {
        const fonti = await fontiDi(r);
        const gruppi = new Map();
        for (const x of r.daRivedere || [])
            gruppi.set(x.domanda.schedaQuiz, [...(gruppi.get(x.domanda.schedaQuiz) || []), x]);
        for (const [scheda, coda] of gruppi) {
            const [nMcq, nFill, nAbb, nNum] = TIPI_QUIZ.map(t => contaTipo(coda.map(x => x.domanda), t));
            const extra = 'Riscrivi queste domande correggendo il problema indicato:\n' + coda.slice(0, 12).map(x => '- «' + x.domanda.q.slice(0, 120) + '»' + (x.domanda.applicazione ? ' (applicazione: ' + x.domanda.applicazione + ')' : '') + ': ' + x.motivo).join('\n');
            r = await crea({ ...r, scheda, fonti, extra, nMcq, nFill, nAbb, nNum }, passo, { quiz: ArchivioQuiz.quiz(r.id) || r, rigenera: coda.map(x => x.domanda.id) });
        }
        return r;
    }
    async function lotto(r, passo) {
        const o = r.ripresa, tutte = r.domande;
        const scheda = o.pianoSchede?.findIndex((s, i) => tutte.filter(d => d.schedaQuiz === i).length < s.multiple + s.completamenti);
        const target = scheda === undefined ? undefined : o.pianoSchede?.[scheda];
        const presenti = target ? tutte.filter(d => d.schedaQuiz === scheda) : tutte;
        const [mM, mF, mA, mP] = TIPI_QUIZ.map(t => Math.max(0, (target ? t === 'mcq' ? target.multiple : t === 'fill' ? target.completamenti : 0 : chiesteTipo(o, t)) - contaTipo(presenti, t)));
        const lotti = Math.ceil((mM + mF + mA + mP) / LOTTO_DOMANDE), nAbb = mA && Math.ceil(mA / lotti), nNum = mP && Math.ceil(mP / lotti), nMcq = Math.min(LOTTO_DOMANDE - nAbb - nNum, mM), nFill = Math.min(LOTTO_DOMANDE - nAbb - nNum - nMcq, mF);
        return crea({ ...o, scheda, nMcq, nFill, nAbb, nNum }, passo, { quiz: r, lotto: true });
    }
    const TRANSITORIO = /429|limite|quota|pausa|rete|network|fetch|timeout|tempo|5\d\d/i;
    async function generaInCoda(o, r, stato) {
        await caricaStrumentiQuiz();
        const acc = CodaQuiz.accountAttuale(), src = { tipo: 'qcreato', id: r.id, versione: 'v1' }, tot = o.nMcq + o.nFill + (o.nAbb || 0) + (o.nNum || 0), spec = { quantita: tot };
        let l = await CodaQuiz.aggiungi(acc, src, spec);
        if (l.stato === 'completato' || l.stato === 'annullato') {
            await CodaQuiz.elimina(acc, l.id);
            l = await CodaQuiz.aggiungi(acc, src, spec);
        }
        if (l.stato === 'in_pausa')
            l = await CodaQuiz.riprendi(acc, l.id, Date.now(), true);
        const maxLotti = Math.ceil(tot / LOTTO_DOMANDE * 2) + 3;
        Schermo.tieni('creaquiz');
        try {
            for (let lotti = 1;; lotti++) {
                const x = ArchivioQuiz.quiz(r.id) || r;
                if (lotti > maxLotti && x.ripresa) {
                    const y = { ...x };
                    delete y.ripresa;
                    await ArchivioQuiz.salvaQuiz(y);
                }
                const fatti = x.domande.length;
                const e = await CodaQuizRunner.avanza(acc, undefined, { soloLavori: [l.id], passo: t => { stato.textContent = fatti + '/' + tot + ' · ' + t; } });
                if (e.esito === 'completato')
                    break;
                if (e.esito === 'checkpoint')
                    continue;
                if (e.esito === 'occupato') {
                    stato.textContent = 'Un’altra scheda sta generando questo quiz…';
                    await dorme(5000);
                    await CodaQuiz.recuperaInterrotti(acc);
                    lotti--;
                    continue;
                }
                const ll = e.lavoro || (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
                if (!ll || ll.stato === 'completato')
                    break;
                if (ll.stato === 'in_pausa' || ll.stato === 'annullato')
                    throw new Error(ll.ultimoErrore || 'Generazione in pausa.');
                if (ll.stato === 'in_esecuzione') {
                    stato.textContent = 'Riprendo la generazione interrotta…';
                    await dorme(5000);
                    await CodaQuiz.recuperaInterrotti(acc);
                    lotti--;
                    continue;
                }
                if (e.esito === 'rimandato' && !e.transitorio && !TRANSITORIO.test(e.errore || '')) {
                    await CodaQuiz.pausa(acc, l.id);
                    throw new Error(e.errore || 'Generazione interrotta.');
                }
                const attesa = Math.max(1000, (ll.prossimoTentativoIl || 0) - Date.now());
                stato.textContent = (e.esito !== 'rimandato' ? 'In attesa' : SOVRACCARICO.test(e.errore || '') ? 'Modelli AI sovraccarichi' : 'Limite del provider') + ': riprendo da solo alle ' + new Date(Date.now() + attesa).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' });
                lotti--;
                await dorme(attesa);
            }
        }
        finally {
            Schermo.tieni('creaquiz', false);
        }
        return ArchivioQuiz.quiz(r.id) || r;
    }
    async function daPagine(x, passo) {
        const intesta = (p) => '[[' + (p.fileNome || x.nome) + ', p. ' + (p.paginaFile || p.n) + ']]\n' + p.testo, testo = x.pagine.map(intesta).join('\n\n');
        const o = { argomento: x.argomento, materia: x.materia, cosa: 'mix di teoria, applicazioni, trabocchetti e problemi come nelle schede', extra: x.extra, categoria: x.categoria, fonti: [], nMcq: x.n, nFill: 0 };
        const c = { o, fonti: [{ id: x.id, nome: x.nome, pagine: x.pagine.map(p => p.paginaFile || p.n).join(','), testo }], testoFonti: testo, banca: x.gia.slice(-200), gia: x.gia.slice(-40),
            buone: [], modelli: new Set(), misure: [], specifica: '', applicazioni: [], imparaApplicazioni: true, rilanciaRevisione: true, budgetPrompt: x.budgetPrompt, riprendi: x.riprendi, quotaT3: 0.3,
            unita: x.unita?.map(p => ({ nome: x.nome, id: x.id, pagine: String(p.paginaFile || p.n), testo: intesta(p) })) };
        const base = x.chiama || IA.chiedi, provider = new Set();
        contesti.set(c.misure, { chiamata: async (...p) => { const r = await base(...p); if (r && r.prov)
                provider.add(String(r.prov)); return r; }, uscita: x.maxOut || 0 });
        const g = await gruppo(c, x.n, 0, x.feedback || '', passo);
        return { ...g, modelli: Array.from(c.modelli), provider: Array.from(provider), misure: c.misure, cantiere: c.provate };
    }
    return { crea, rigeneraTutte, lotto, generaInCoda, daPagine, finestra: perRevisori };
})();
