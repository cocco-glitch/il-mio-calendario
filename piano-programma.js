"use strict";
const ProgrammaPiano = (() => {
    const VUOTE = new Set(('alla alle allo agli dalla dalle dallo degli della delle dello negli nella nelle nello sugli sulla sulle sullo come con per tra fra una uno del dei nel nei sul sui gli che non più loro sono anche '
        + 'the and for with from into this that their what which about over under onto '
        + 'introduzione cenni generale generali elementi concetti principi nozioni fondamenti parte modulo unita lezione argomenti argomento capitolo capitoli paragrafo '
        + 'programma esame corso syllabus contenuti studio introduction basic basics overview chapter chapters part unit lesson topics topic course content').split(' '));
    const senzaAccenti = (s) => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
    const radice = (w) => { let x = w.replace(/[aeiouy]+$/, ''); if (x.length > 4)
        x = x.replace(/s$/, ''); return x.slice(0, 7); };
    const radici = (s) => new Set(senzaAccenti(s).split(/[^a-z0-9]+/).filter(w => w.length >= 3 && !/^\d+$/.test(w) && !VUOTE.has(w)).map(radice).filter(w => w.length >= 3));
    const RE_SALTA = /^(testi|libri|bibliografi|materiale didattico|modalit|metodi di valutazione|valutazione|prerequisit|obiettivi|risultati di apprendimento|orario|ricevimento|docente|textbook|reading|reference|assessment|grading|prerequisite|learning outcome|office hour)/;
    const RE_CONTENUTI = /^(programma|contenuti|argomenti|syllabus|indice|content|topics|course outline|outline)/;
    const RE_ESCLUSI = /^(esclus|non (e|sono|fa|fanno) (oggetto|parte|in programma|richiest)|tranne|eccett|ad eccezione|excluded|excluding|except|not (included|required|covered))/;
    const RE_ETICHETTA = /^(modulo|unit[aà]|lezione|settimana|parte|blocco|module|unit|lesson|week|part|block)\s*[\divx]+\b\s*[:.)\-–—]?\s*/i;
    function argomentiProgramma(testo) {
        const argomenti = [], esclusi = [], capitoli = new Set();
        let salta = false;
        const capRe = /\b(?:cap(?:itol[oi])?|chapters?|ch)\.?\s*(\d{1,3}(?:\s*(?:[-–,]|e|and|to|a)\s*\d{1,3})*)/gi;
        for (const r0 of String(testo || '').slice(0, 20000).split(/\r?\n/)) {
            let r = r0.replace(/\s+/g, ' ').trim();
            if (!r)
                continue;
            const t = senzaAccenti(r).replace(/^[#*\-•·\d.)\s]+/, '');
            if (RE_SALTA.test(t) && r.length < 60) {
                salta = true;
                continue;
            }
            if (RE_CONTENUTI.test(t) && r.length < 40) {
                salta = false;
                continue;
            }
            if (salta)
                continue;
            const via = RE_ESCLUSI.test(t), dove = via ? esclusi : argomenti;
            if (via)
                r = r.replace(/^[^:]*:\s*/, '');
            if (!via)
                for (const m of r.matchAll(capRe)) {
                    const nums = m[1].split(/\s*(?:,|\be\b|\band\b)\s*/i);
                    for (const n of nums) {
                        const q = /(\d+)\s*(?:[-–]|to|a)\s*(\d+)/.exec(n);
                        if (q) {
                            for (let k = +q[1]; k <= Math.min(+q[2], +q[1] + 50); k++)
                                capitoli.add(k);
                        }
                        else if (/^\d+$/.test(n.trim()))
                            capitoli.add(+n.trim());
                    }
                }
            r = r.replace(capRe, ' ').replace(/\s+/g, ' ').trim().replace(/^[-•*·▪◦–—]\s*/, '').replace(/^\(?\d{1,2}(?:\.\d{1,2})*[.)]?\s+/, '').replace(RE_ETICHETTA, '');
            const pezzi = r.split(/\s*[;,•]\s*|\s+[-–—]\s+|:\s+/).map(x => x.replace(/[.\s]+$/, '').trim()).filter(x => radici(x).size);
            for (const p of pezzi)
                if (p.length <= 120 && !dove.includes(p))
                    dove.push(p);
        }
        return { argomenti: argomenti.slice(0, 300), capitoli: Array.from(capitoli).sort((a, b) => a - b), esclusi: esclusi.slice(0, 100) };
    }
    const PUNTO = /^(?:[-•*·▪◦–—]|\d{1,2}\.\d{1,2}[.)]?|[a-z][.)])\s+/;
    function vociFoglio(testo, sez = []) {
        const tutti = new Set(argomentiProgramma(testo).argomenti), out = [];
        let n = 0;
        const righe = String(testo || '').slice(0, 20000).split(/\r?\n/).map(r => r.replace(/\s+/g, ' ').trim()).filter(Boolean), elenco = righe.some(r => PUNTO.test(r));
        for (const r of righe) {
            if (!elenco || !PUNTO.test(r))
                n++;
            if (elenco && !PUNTO.test(r))
                continue;
            const v = r.replace(PUNTO, '').trim(), a = argomentiProgramma('- ' + v).argomenti;
            if (a.length && a.every(x => tutti.has(x)) && !out.includes(v)) {
                out.push(v);
                sez.push(n);
            }
        }
        return out.slice(0, 300);
    }
    const sigle = (s) => s === s.toUpperCase() ? [] : (s.match(/\b(?=[a-z0-9]*[A-Z][a-z0-9]*[A-Z])[A-Za-z0-9]{2,6}\b/g) || []).map(x => '#' + x.toLowerCase());
    const tok = (s) => senzaAccenti(TestoPdf.chiave(s + ' ' + (s.match(/\p{L}{2,}-\p{L}{3,}/gu) || []).join(' ').replace(/-/g, ''))).split(/[^a-z0-9]+/).filter(w => w.length >= 3 && !/^\d+$/.test(w) && !VUOTE.has(w)).map(radice).filter(w => w.length >= 3).concat(sigle(s));
    function cercaPagine(voci0, unita, pagine) {
        const P = [], df = new Map(), volte = new Map(), resto = new Map();
        const tit = (r) => senzaAccenti(r).replace(/[^a-z]+/g, ' ').trim(), F = Object.keys(pagine);
        for (const f of F)
            for (const t of pagine[f])
                for (const r of t.split('\n'))
                    if (r.startsWith('## ')) {
                        const k = tit(r);
                        if (k)
                            volte.set(k, (volte.get(k) || 0) + 1);
                    }
        for (const f of F) {
            const dentro = unita.filter(u => u.fileId === f && u.pagine);
            let s = '', a = false, prima;
            const diNum = (n) => dentro.filter(u => u.num && (n === u.num || n.startsWith(u.num + '.'))).sort((x, y) => y.num.length - x.num.length)[0];
            const L = pagine[f].flatMap((t, i) => t.split('\n').map(r0 => { const h = r0.startsWith('## '); return { h, x: (h ? r0.slice(3) : r0).trim(), p: i + 1 }; }))
                .filter(z => z.x && !/(?:\s?[.·…_]){4,}\s?\d{1,4}$/.test(z.x));
            const R = pagine[f].map(() => []);
            L.forEach(z => {
                if (z.h) {
                    const m = /^(\d{1,3}(?:\.\d{1,3})+)\.?(?:\s|$)/.exec(z.x), u = m && diNum(m[1]);
                    if (m) {
                        if (u ? u.pagine[0] - 1 <= z.p && z.p <= u.pagine[1] + 1 : !a) {
                            s = m[1];
                            a = false;
                        }
                    }
                    else
                        a = (volte.get(tit(z.x)) || 0) >= 3;
                }
                R[z.p - 1].push({ t: z.x, w: new Set(tok(z.x)), h: z.h, s, a, p: z.p });
                const u = !z.h && s ? diNum(s) : undefined;
                if (u && u.pagine[1] === z.p - 1)
                    resto.set(u.uid, (resto.get(u.uid) || 0) + z.x.length);
            });
            R.forEach((r, i) => {
                const p = i + 1, tf = [new Map(), new Map()];
                let n = 0;
                for (const z of r)
                    for (const k of z.w) {
                        const c = z.h ? 3 : 1;
                        for (const m of z.a ? [tf[1]] : tf)
                            m.set(k, (m.get(k) || 0) + c);
                        n += c;
                    }
                if (dentro.length && !dentro.some(u => u.pagine[0] <= p && p <= u.pagine[1])) {
                    prima = undefined;
                    return;
                }
                tf[1].forEach((_, k) => df.set(k, (df.get(k) || 0) + 1));
                const x = { f, p, r, tf, n };
                if (prima)
                    prima.dopo = x;
                P.push(prima = x);
            });
        }
        const N = P.length || 1, lm = P.reduce((a, x) => a + x.n, 0) / N || 1;
        const idf = (k) => Math.log(1 + (N - (df.get(k) || 0) + 0.5) / ((df.get(k) || 0) + 0.5));
        const vicini = (T, x, l, G) => {
            if (T.length < 2)
                return true;
            const r = x.r.concat(x.dopo ? x.dopo.r : []).filter(z => l || !z.a);
            return r.some((z, i) => T.filter(k => z.w.has(k) || !!r[i + 1] && r[i + 1].w.has(k)).length >= 2)
                || G.length > 1 && G.some(g => g.length === 1 && r.some(z => z.w.has(g[0])));
        };
        const cerca = (T, tot, l, G) => {
            const L = [];
            for (const x of P) {
                let q = 0, s = 0;
                for (const k of T) {
                    const c = x.tf[l].get(k) || 0, d = x.dopo && x.dopo.tf[l].get(k) || 0;
                    if (c || d)
                        q += idf(k);
                    if (c)
                        s += idf(k) * c * 2.2 / (c + 1.2 * (0.25 + 0.75 * x.n / lm));
                }
                if (s)
                    L.push({ q: Math.round(q / tot * 100) / 100, h: T.filter(k => x.r.some(z => z.h && z.w.has(k) && (l || !z.a))).length, s, x });
            }
            const out = [];
            for (const b of L.sort((a, b) => b.q - a.q || b.h - a.h || b.s - a.s)) {
                if (b.q < 0.3 || out.length > 2)
                    break;
                if (vicini(T, b.x, l, G))
                    out.push(b);
            }
            return out;
        };
        const righe = (x, l) => x.r.concat(x.dopo ? x.dopo.r : []).filter(z => l || !z.a);
        const unitaDi = (f, c) => {
            const mie = unita.filter(u => u.fileId === f), num = mie.filter(u => u.num && (c.s === u.num || c.s.startsWith(u.num + '.'))).sort((a, z) => z.num.length - a.num.length)[0];
            const u = num || mie.filter(z => z.pagine && z.pagine[0] <= c.p && c.p <= z.pagine[1]).sort((a, z) => (a.pagine[1] - a.pagine[0]) - (z.pagine[1] - z.pagine[0]))[0];
            return u ? [u.uid] : [];
        };
        const cand = [];
        const voci = voci0.map((voce, i) => {
            const T = Array.from(new Set(tok(voce))), tot = T.reduce((a, k) => a + idf(k), 0);
            const G = voce.split(/\s+(?:e|ed|and|&)\s+|[;,/]/i).map(tok);
            const c0 = T.length ? cerca(T, tot, 0, G) : [], c1 = T.length ? cerca(T, tot, 1, G) : [];
            const l = c0[0] && c0[0].q >= 0.6 ? 0 : 1, b = l ? c1[0] && c1[0].q >= 0.6 ? c1[0] : null : c0[0];
            cand[i] = Array.from(new Set(c0.concat(c1).map(z => z.x))).slice(0, 3);
            if (!b)
                return { voce, unita: [], stato: 'assente' };
            const r = righe(b.x, l), conta = (z) => T.filter(k => z.w.has(k)).length;
            const c = r.reduce((a, z) => conta(z) > conta(a) || conta(z) === conta(a) && z.p < a.p ? z : a, r[0]);
            let cit = c.t;
            for (let i = r.indexOf(c) + 1; cit.length < 40 && i < r.length && r[i].p === c.p; i++)
                cit += ' ' + r[i].t;
            return { voce, unita: unitaDi(b.x.f, c), pagina: c.p, citazione: cit.slice(0, 240), stato: 'trovata' };
        });
        const testo = (x) => x.r.map(z => (z.h ? '## ' : '') + z.t).join('\n');
        const luogo = (x, frase) => { const k = ck(frase).slice(0, 12); return unitaDi(x.f, x.r.find(z => ck(z.t).includes(k) || k.startsWith(ck(z.t).slice(0, 12))) || x.r[0]); };
        return { voci, cand, testo, luogo, resto };
    }
    const ck = (s) => TestoPdf.chiave(s).replace(/ /g, '');
    const allunga = (unita, pagine) => {
        const r = cercaPagine([], unita, pagine).resto;
        return unita.map(u => (r.get(u.uid) || 0) >= 120 ? { ...u, pagine: [u.pagine[0], u.pagine[1] + 1] } : u);
    };
    function daVoci(testo, unita, voci, vuoto) {
        const t = new Set(voci.flatMap(v => v.unita)), cap = argomentiProgramma(testo).capitoli;
        unita.forEach(u => { const c = parseInt(String(u.num || '').split('.')[0], 10); if (cap.includes(c) && /^\d/.test(String(u.num || '')))
            t.add(u.uid); });
        const nonTrovati = voci.filter(v => v.stato === 'assente').map(v => v.voce);
        if (!t.size)
            return { ...vuoto, voci, nonTrovati, motivo: 'nessuna voce del programma trovata nelle pagine del libro: piano completo' };
        return { applicato: true, argomenti: voci.length, tenute: unita.filter(u => t.has(u.uid)).map(u => u.uid), escluse: unita.filter(u => !t.has(u.uid)).map(u => u.titolo), nonTrovati, voci };
    }
    function abbinaProgramma(testo, unita, pagine) {
        const { argomenti, capitoli, esclusi } = argomentiProgramma(testo);
        const vuoto = { applicato: false, argomenti: argomenti.length, tenute: unita.map(u => u.uid), escluse: [], nonTrovati: [] };
        if (!argomenti.length && !capitoli.length)
            return { ...vuoto, motivo: 'nessun argomento riconosciuto nel programma' };
        if (pagine && unita.some(u => u.fileId && pagine[u.fileId]))
            return daVoci(testo, unita, cercaVoci(testo, unita, pagine).voci, vuoto);
        const ru = unita.map(u => radici([u.titolo.replace(/\(introduzione\)/i, ''), u.sezione || '', ...(u.concettiChiave || [])].join(' ')));
        const tenute = new Set(), trovati = new Set(), via = new Set();
        const df = new Map();
        ru.forEach(s => s.forEach(x => df.set(x, (df.get(x) || 0) + 1)));
        const generica = (x) => unita.length >= 8 && (df.get(x) || 0) > unita.length * 0.2;
        const rt = unita.map(u => radici([u.titolo.replace(/\(introduzione\)/i, ''), ...(u.concettiChiave || [])].join(' ')));
        const rs = unita.map(u => radici(u.sezione || ''));
        const conta = (a, r) => {
            const ra = radici(a), dist = Array.from(ra).filter(x => !generica(x));
            if (!dist.length) {
                let c = 0;
                ra.forEach(x => { if (r.has(x))
                    c++; });
                return c && c === ra.size ? c * 10 : 0;
            }
            let c = 0, g = 0;
            dist.forEach(x => { if (r.has(x))
                c++; });
            ra.forEach(x => { if (generica(x) && r.has(x))
                g++; });
            return c && (c * 2 >= dist.length || c >= 2) ? c * 10 + g : 0;
        };
        const punti = (a, i) => {
            const ra = radici(a);
            if (rs[i].size && ra.size && Array.from(ra).every(x => rs[i].has(x)))
                return ra.size * 10;
            return conta(a, Array.from(ra).some(x => rt[i].has(x)) ? ru[i] : rt[i]);
        };
        const puntiVia = (a, i) => conta(a, ru[i]);
        unita.forEach((u, i) => { const e = Math.max(0, ...esclusi.map(a => puntiVia(a, i))); if (e && e >= Math.max(0, ...argomenti.map(a => punti(a, i))))
            via.add(u.uid); });
        unita.forEach(u => { const c = parseInt(String(u.num || '').split('.')[0], 10); if (capitoli.length && /^\d/.test(String(u.num || '')) && capitoli.includes(c))
            tenute.add(u.uid); });
        for (const a of argomenti)
            unita.forEach((u, i) => { if (punti(a, i)) {
                trovati.add(a);
                if (!via.has(u.uid))
                    tenute.add(u.uid);
            } });
        via.forEach(x => tenute.delete(x));
        const nonTrovati = argomenti.filter(a => !trovati.has(a));
        const quota = argomenti.length ? trovati.size / argomenti.length : 1;
        if (!tenute.size || (argomenti.length && quota < 0.3 && !capitoli.length))
            return { ...vuoto, nonTrovati, motivo: 'programma non abbinato all’indice (' + trovati.size + '/' + argomenti.length + ' argomenti): piano completo' };
        return { applicato: true, argomenti: argomenti.length, tenute: unita.filter(u => tenute.has(u.uid)).map(u => u.uid),
            escluse: unita.filter(u => !tenute.has(u.uid)).map(u => u.titolo), nonTrovati };
    }
    function cercaVoci(testo, unita, pagine) {
        const s = [], r = cercaPagine(vociFoglio(testo, s), unita, pagine);
        r.voci.forEach((v, i) => v.sezione = s[i]);
        return r;
    }
    function descriviLetture(letture) {
        const rng = (p) => p.length > 1 ? p[0] + '–' + p[p.length - 1] : String(p[0]);
        return letture.map(l => l.nome + ': ' + (l.ocr ? '[OCR ita+eng] ' : '') + (l.esito === 'scansione' ? 'PDF senza testo (scansione' + (l.ocr ? ', nulla di leggibile con l’OCR' : ', OCR non riuscito: serve la connessione la prima volta') + '): incolla l’indice nel blocco della materia'
            : l.esito === 'bib' ? 'indice della Biblioteca, ' + l.voci + ' argomenti' + (l.scarto != null ? ', pagine del PDF = pagine del libro ' + (l.scarto >= 0 ? '+' : '') + l.scarto : '')
                : l.esito === 'assente' ? 'indice non trovato, piano sull’intero file: incolla l’indice nel blocco della materia'
                    : 'indice ' + (l.esito === 'fine' ? 'in fondo, ' : '') + 'a pag. ' + rng(l.pagine) + ' del PDF, ' + (l.scarto == null ? 'scarto non stimabile (pagine stampate)' : 'scarto ' + (l.scarto >= 0 ? '+' : '') + l.scarto)
                        + ', ' + l.voci + ' voci' + (l.fine ? '; il contenuto finisce a pag. ' + l.fine + ' (' + (l.apparato === 'indice' ? 'poi l’indice' : l.apparato) + ')' : ''))).join(' · ');
    }
    return { descriviLetture, argomentiProgramma, abbinaProgramma, vociFoglio, cercaVoci, daVoci, ck, allunga };
})();
