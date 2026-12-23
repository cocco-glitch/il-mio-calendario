"use strict";
const MappaConcetti = (() => {
    const COL = { da_studiare: 'var(--rosso)', da_consolidare: 'color-mix(in srgb, var(--rosso) 45%, var(--sup2))',
        in_consolidamento: 'color-mix(in srgb, var(--accento) 45%, var(--sup2))', consolidato: 'var(--accento)', non_verificato: 'var(--linea)' };
    const ICO = { da_studiare: '●', da_consolidare: '◐', in_consolidamento: '◑', consolidato: '✔', non_verificato: '○' };
    const NOME = { da_studiare: 'Da studiare', da_consolidare: 'Da consolidare', in_consolidamento: 'In consolidamento', consolidato: 'Consolidato', non_verificato: 'Non verificato' };
    const DEBOLE = ['da_studiare', 'da_consolidare', 'in_consolidamento', 'non_verificato', 'consolidato'];
    const MAX_BUCHI = 8;
    function albero(indice) {
        const radici = [], per = new Map();
        const nodo = (num) => {
            let n = per.get(num);
            if (n)
                return n;
            const parti = num.split('.');
            n = { num, titolo: parti.length === 1 ? 'Capitolo ' + num : '', i: -1, figli: [] };
            per.set(num, n);
            (parti.length === 1 ? radici : nodo(parti.slice(0, -1).join('.')).figli).push(n);
            return n;
        };
        (indice || []).forEach((v, i) => {
            const m = /^\s*(\d{1,3}(?:\.\d{1,3})*)\.?\s+(\S.*)$/.exec(String(v.capitolo || ''));
            if (!m) {
                radici.push({ num: '', titolo: String(v.capitolo || '').trim(), i, figli: [] });
                return;
            }
            const n = nodo(m[1]);
            n.titolo = m[2].trim();
            n.i = i;
        });
        return radici;
    }
    const nrm = (s) => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/\.[a-z0-9]{2,4}$/, '').replace(/[^a-z0-9]+/g, ' ').trim();
    const aPdf = (l, p) => l.mappa && typeof MappaPagine !== 'undefined' ? MappaPagine.aPdf(l.mappa, p) : typeof p === 'number' ? p : /^\d+$/.test(String(p)) ? +p : null;
    const voceDi = (da, p) => { let k = -1; da.forEach((x, i) => { if (x != null && x <= p && (k < 0 || da[k] <= x))
        k = i; }); return k; };
    function citate(l) {
        const nomi = new Set([l.nome, ...l.pdf.map(p => p.nome)].map(nrm)), con = typeof Concetti !== 'undefined', da = (l.indice || []).map(x => aPdf(l, x.pagina)), out = [];
        for (const { d, sk } of ArchivioQuiz.locali()) {
            const s = Stato.prendi('sq-' + d.id), c = String(d.concetto || '').replace(/\s+/g, ' ').trim(), cc = con && c ? 'mem-con-' + Carte.hash(Concetti.chiave(sk, c)) : '';
            for (const x of d.cit || []) {
                const m = /\bpp?\.\s*(\d+)/i.exec(String(x.f || ''));
                if (!m || !nomi.has(nrm(String(x.f).split(/[,(]/)[0])))
                    continue;
                out.push({ k: voceDi(da, +m[1]), pf: +m[1], s: s && !s.deleted && s.n ? s : undefined, cc, con: c.slice(0, 120) });
                break;
            }
        }
        return out;
    }
    function misura(q) {
        const g = ymd(new Date()), fsrs = typeof Concetti !== 'undefined' ? [...new Set(q.map(x => x.cc).filter(Boolean))].map(id => Stato.prendi(id))
            .filter((m) => !!m && !m.deleted).map(m => Concetti.stato(m, g)).filter(x => x.stato !== 'non_verificato') : [];
        if (fsrs.length)
            return Concetti.insieme(fsrs).stato;
        let ok = 0, n = 0;
        for (const x of q)
            if (x.s) {
                ok += x.s.ok;
                n += x.s.n;
            }
        const a = n ? ok / n : -1;
        return a < 0 ? 'non_verificato' : a < .5 ? 'da_studiare' : a < .7 ? 'da_consolidare' : a < .85 ? 'in_consolidamento' : 'consolidato';
    }
    function padronanza(l) {
        const per = (l.indice || []).map(() => []);
        for (const x of citate(l))
            if (x.k >= 0 && (x.s || x.cc))
                per[x.k].push(x);
        return new Map(per.map((q, i) => [i, misura(q)]));
    }
    function concetti(l) {
        const out = new Map();
        for (const x of citate(l)) {
            const key = nrm(x.con + ' ');
            if (!key)
                continue;
            const c = out.get(key) || { t: x.con, k: x.k, pf: x.pf, q: [] };
            c.q.push(x);
            if (x.pf < c.pf) {
                c.pf = x.pf;
                c.k = x.k;
            }
            out.set(key, c);
        }
        return out;
    }
    const pronto = () => typeof Concetti === 'undefined' && Stato.tutti('memoria').some(m => !m.deleted && String(m.er || '').startsWith('con:'))
        ? caricaMotoreStudio().catch(() => undefined) : Promise.resolve();
    const segno = (s) => s === 'non_verificato' ? null : h('span.mc-segno', { 'data-stato': s, title: NOME[s], 'aria-label': NOME[s], style: { color: COL[s] } }, ICO[s]);
    function simile(a, b) {
        const x = nrm(a), y = nrm(b);
        if (!x)
            return false;
        if (x === y)
            return true;
        const d = Array.from({ length: x.length + 1 }, (_, i) => [i, ...Array(y.length).fill(0)]);
        for (let j = 1; j <= y.length; j++)
            d[0][j] = j;
        for (let i = 1; i <= x.length; i++)
            for (let j = 1; j <= y.length; j++) {
                d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (x[i - 1] === y[j - 1] ? 0 : 1));
                if (i > 1 && j > 1 && x[i - 1] === y[j - 2] && x[i - 2] === y[j - 1])
                    d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
            }
        return d[x.length][y.length] <= Math.max(1, Math.floor(y.length * .2));
    }
    const debole = (t) => { const x = t.filter((s) => !!s && s !== 'non_verificato'); return x.length ? x.sort((a, b) => DEBOLE.indexOf(a) - DEBOLE.indexOf(b))[0] : 'non_verificato'; };
    const delLibro = (id) => Stato.tutti('mappa').filter(m => !m.deleted && m.fonte && m.fonte.libro === id && m.fonte.indice).sort((a, b) => b.updatedAt - a.updatedAt)[0];
    const numero = (p) => typeof p === 'number' ? p : /^\s*\d+\s*$/.test(String(p)) ? +p : undefined;
    function daLibro(l) {
        const nodi = [{ id: 'n1', t: l.nome.slice(0, 200), padre: null }], rad = albero(l.indice || []);
        let k = 1;
        const molti = (l.indice || []).length > 15;
        const metti = (n, padre, liv) => {
            const x = { id: 'n' + (++k), t: (n.titolo || n.num).slice(0, 200), padre }, p = n.i >= 0 ? numero(l.indice[n.i].pagina) : undefined;
            if (p)
                x.p = p;
            if (molti && liv === 0 && n.figli.length)
                x.chiuso = 1;
            nodi.push(x);
            n.figli.forEach(f => metti(f, x.id, liv + 1));
        };
        rad.forEach(n => metti(n, 'n1', 0));
        return { id: 'mp-' + uid(), type: 'mappa', updatedAt: 0, titolo: l.nome.slice(0, 200), nodi, legami: [], fonte: { libro: l.id, indice: 1 }, creato: ymd(new Date()) };
    }
    const stamp = (l, pf) => l.mappa && typeof MappaPagine !== 'undefined' ? numero(MappaPagine.aStampata(l.mappa, pf)) : pf;
    function aggiungiConcetti(m, l) {
        const c = concetti(l), ci = new Set(m.nodi.map(n => n.con).filter(Boolean)), molti = c.size > 15;
        let nuovi = 0;
        for (const [key, x] of [...c].sort((a, b) => a[1].k - b[1].k || a[1].pf - b[1].pf)) {
            if (ci.has('c:' + key))
                continue;
            let padre = m.nodi[0].id;
            if (x.k >= 0) {
                const v = l.indice[x.k], vk = 'v:' + nrm(v.capitolo + ' '), n = m.nodi.find(y => y.con === vk);
                if (n)
                    padre = n.id;
                else {
                    const y = { id: 'n' + impronta(vk), t: String(v.capitolo).replace(/^\s*\d{1,3}(\.\d{1,3})*\.?\s+/, '').trim().slice(0, 200) || String(v.capitolo).trim(), padre, con: vk }, p = numero(v.pagina);
                    if (p)
                        y.p = p;
                    if (molti)
                        y.chiuso = 1;
                    m.nodi.push(y);
                    padre = y.id;
                }
            }
            const z = { id: 'n' + impronta('c:' + key), t: x.t, padre, con: 'c:' + key }, p = stamp(l, x.pf);
            if (p)
                z.p = p;
            m.nodi.push(z);
            nuovi++;
        }
        return nuovi;
    }
    const delConcetti = (id) => Stato.tutti('mappa').filter(m => !m.deleted && m.fonte && m.fonte.libro === id && m.fonte.concetti).sort((a, b) => b.updatedAt - a.updatedAt)[0];
    function daConcetti(l) {
        const t = ('Concetti · ' + l.nome).slice(0, 200);
        const m = { id: 'mp-' + uid(), type: 'mappa', updatedAt: 0, titolo: t, nodi: [{ id: 'n1', t, padre: null }], legami: [], fonte: { libro: l.id, concetti: 1 }, creato: ymd(new Date()) };
        return aggiungiConcetti(m, l) ? m : null;
    }
    function stati(m, l) {
        const st = padronanza(l), da = (l.indice || []).map(x => aPdf(l, x.pagina)), out = new Map(), c = m.nodi.some(n => n.con) ? concetti(l) : null;
        const giro = (n) => {
            const q = n.p != null ? aPdf(l, n.p) : null, k = q != null ? voceDi(da, q) : -1, x = c && n.con && n.con.startsWith('c:') ? c.get(n.con.slice(2)) : undefined;
            const s = debole([x ? misura(x.q) : k >= 0 ? st.get(k) || null : null, ...m.nodi.filter(f => f.padre === n.id).map(giro)]);
            out.set(n.id, s);
            return s;
        };
        const r = m.nodi.find(n => n.padre === null);
        if (r)
            giro(r);
        return out;
    }
    const soloNumero = (t) => /^(capitolo\s+)?\d{1,3}(\.\d{1,3})*\.?$/i.test(t.trim());
    function buchi(m, st) {
        const voci = m.nodi.filter(n => n.padre !== null && n.t.trim() && !soloNumero(n.t));
        const k = Math.min(MAX_BUCHI, Math.max(1, Math.round(voci.length * .3)));
        return voci.map((n, j) => ({ n, r: st ? DEBOLE.indexOf(st.get(n.id) || 'non_verificato') : 0, o: (j * 7919) % voci.length }))
            .sort((a, b) => a.r - b.r || a.o - b.o).slice(0, voci.length ? k : 0).map(x => x.n.id);
    }
    function carta(m, n) {
        const p = m.nodi.find(x => x.id === n.padre), fr = m.nodi.filter(x => x.padre === n.padre && x.t.trim()), j = fr.indexOf(n);
        const t = (x) => x && x.t.trim(), prima = t(fr[j - 1]), dopo = t(fr[j + 1]), su = p && p.padre !== null ? t(p) : '';
        const q = n.rel && p && t(p) ? '«' + t(p) + '» ' + n.rel + ': quale concetto?'
            : 'quale concetto ' + (prima && dopo ? 'sta tra «' + prima + '» e «' + dopo + '»' : prima ? 'viene dopo «' + prima + '»' : dopo ? 'viene prima di «' + dopo + '»' : su ? 'sta sotto «' + su + '»' : 'si lega al centro') + '?';
        return { f: 'Mappa «' + m.titolo + '»' + (su && !n.rel ? ', in «' + su + '»' : '') + ': ' + q + (n.p ? ' (p. ' + n.p + ')' : ''), r: n.t.trim() };
    }
    function ricorda(m, ids) {
        const voci = ids.map(id => m.nodi.find(n => n.id === id)).filter((n) => !!n && !!n.t.trim() && n.padre !== null).map(n => ({ ...carta(m, n), tag: 'mappa' }));
        if (!voci.length)
            return 0;
        const pa = Stato.prendi('mz-mappe');
        if (!pa || pa.nome === '🗺️ Mappe dei libri')
            Stato.salva({ ...(pa || {}), id: 'mz-mappe', type: 'mazzo', updatedAt: 0, nome: 'Mappe' }, true);
        const idM = 'mz-mp-' + Carte.hash(m.fonte ? m.fonte.libro : m.id), x = Stato.prendi(idM), nome = m.titolo || 'Mappa';
        if (!x || x.nome !== nome)
            Stato.salva({ ...(x || {}), id: idM, type: 'mazzo', updatedAt: 0, nome, padre: 'mz-mappe' }, true);
        Carte.riempi(idM, voci);
        return voci.length;
    }
    async function apriLibro(id, ricostruisci) {
        const l = Stato.prendi(id);
        if (!l || !(l.indice || []).length) {
            avviso('Estrai prima l’indice del libro: la mappa nasce da lì.');
            return;
        }
        let m = delLibro(id);
        if (!m) {
            m = daLibro(l);
            await Stato.salva(m);
        }
        apriMappa(m.id, { ricostruisci });
    }
    async function apriConcetti(id) {
        const l = Stato.prendi(id);
        if (!l)
            return;
        let m = delConcetti(id), n = 0;
        if (m) {
            const era = JSON.parse(JSON.stringify(m));
            n = aggiungiConcetti(m, l);
            if (n)
                await Stato.salva(m, false, era);
        }
        else {
            const x = daConcetti(l);
            if (!x) {
                avviso('Nessun quiz su questo libro porta ancora i concetti: fanne uno, poi riprova.');
                return;
            }
            m = x;
            await Stato.salva(m);
        }
        apriMappa(m.id);
        if (n)
            avviso(plurale(n, 'concetto nuovo', 'concetti nuovi') + ' dai quiz.');
    }
    return { albero, padronanza, pronto, segno, simile, delLibro, daLibro, delConcetti, daConcetti, aggiungiConcetti, stati, buchi, carta, ricorda, apriLibro, apriConcetti, NOME, COL };
})();
