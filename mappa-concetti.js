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
    function padronanza(l) {
        const v = l.indice || [], nomi = new Set([l.nome, ...l.pdf.map(p => p.nome)].map(nrm)), con = typeof Concetti !== 'undefined';
        const pdf = (p) => l.mappa && typeof MappaPagine !== 'undefined' ? MappaPagine.aPdf(l.mappa, p) : typeof p === 'number' ? p : /^\d+$/.test(String(p)) ? +p : null;
        const da = v.map(x => pdf(x.pagina)), conti = v.map(() => [0, 0]), mem = v.map(() => new Set());
        for (const { d, sk } of ArchivioQuiz.locali()) {
            const s = Stato.prendi('sq-' + d.id), cc = con && d.concetto ? 'mem-con-' + Carte.hash(Concetti.chiave(sk, d.concetto)) : '';
            if ((!s || s.deleted || !s.n) && !cc)
                continue;
            for (const c of d.cit || []) {
                const m = /\bpp?\.\s*(\d+)/i.exec(String(c.f || ''));
                if (!m || !nomi.has(nrm(String(c.f).split(/[,(]/)[0])))
                    continue;
                const p = +m[1];
                let k = -1;
                da.forEach((x, i) => { if (x != null && x <= p && (k < 0 || da[k] <= x))
                    k = i; });
                if (k < 0)
                    continue;
                if (s && !s.deleted && s.n) {
                    conti[k][0] += s.ok;
                    conti[k][1] += s.n;
                }
                if (cc)
                    mem[k].add(cc);
                break;
            }
        }
        const out = new Map(), g = ymd(new Date());
        conti.forEach(([ok, n], i) => {
            const fsrs = con ? [...mem[i]].map(id => Stato.prendi(id)).filter((m) => !!m && !m.deleted).map(m => Concetti.stato(m, g)).filter(x => x.stato !== 'non_verificato') : [];
            if (fsrs.length) {
                out.set(i, Concetti.insieme(fsrs).stato);
                return;
            }
            const a = n ? ok / n : -1;
            out.set(i, a < 0 ? 'non_verificato' : a < .5 ? 'da_studiare' : a < .7 ? 'da_consolidare' : a < .85 ? 'in_consolidamento' : 'consolidato');
        });
        return out;
    }
    const pronto = () => typeof Concetti === 'undefined' && Stato.tutti('memoria').some(m => !m.deleted && String(m.er || '').startsWith('con:'))
        ? caricaMotoreStudio().catch(() => undefined) : Promise.resolve();
    const segno = (s) => s === 'non_verificato' ? null : h('span.mc-segno', { 'data-stato': s, title: NOME[s], 'aria-label': NOME[s], style: { color: COL[s] } }, ICO[s]);
    function statoDi(n, st) {
        const tutti = [n.i >= 0 ? st.get(n.i) : null, ...n.figli.map(f => statoDi(f, st))].filter((x) => !!x && x !== 'non_verificato');
        return tutti.length ? tutti.sort((a, b) => DEBOLE.indexOf(a) - DEBOLE.indexOf(b))[0] : 'non_verificato';
    }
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
    function scegliBuchi(rad, st) {
        const voci = [];
        const visita = (n) => { if (n.i >= 0)
            voci.push(n); n.figli.forEach(visita); };
        rad.forEach(visita);
        const k = Math.min(MAX_BUCHI, Math.max(1, Math.round(voci.length * .3)));
        return new Set(voci.map((n, j) => ({ n, r: DEBOLE.indexOf(st.get(n.i)), o: (j * 7919) % voci.length })).sort((a, b) => a.r - b.r || a.o - b.o).slice(0, k).map(x => x.n.i));
    }
    function inRipasso(l, voci) {
        if (!voci.length)
            return;
        if (!Stato.prendi('mz-mappe'))
            Stato.salva({ id: 'mz-mappe', type: 'mazzo', updatedAt: 0, nome: '🗺️ Mappe dei libri' }, true);
        const idM = 'mz-mp-' + Carte.hash(l.id), nome = '🗺️ ' + l.nome, m = Stato.prendi(idM);
        if (!m || m.nome !== nome)
            Stato.salva({ ...(m || {}), id: idM, type: 'mazzo', updatedAt: 0, nome, padre: 'mz-mappe' }, true);
        Carte.riempi(idM, voci.map(x => ({ ...x, tag: 'mappa' })));
    }
    function apri(id, completa = false, az) {
        const l = Stato.prendi(id);
        if (!l || !(l.indice || []).length) {
            avviso('Estrai prima l’indice del libro: la mappa nasce da lì.');
            return;
        }
        const rad = albero(l.indice), st = padronanza(l), corpo = h('div.mc');
        let buchi = completa ? scegliBuchi(rad, st) : null;
        const risposte = new Map();
        const riga = (n) => {
            const s = statoDi(n, st), buco = !!buchi && n.i >= 0 && buchi.has(n.i);
            let campo = null;
            if (buco) {
                campo = h('input', { type: 'text', autocomplete: 'off', 'aria-label': 'Argomento ' + (n.num || 'senza numero') });
                risposte.set(n.i, campo);
            }
            const tocca = !buchi && n.i >= 0 && az ? (e) => apriMenuLungo(e.currentTarget, MenuLungo.argomento(l, n.i, () => az.apri(n.i), () => az.correggi(n.i))
                .map(x => ({ ...x, f: () => { fg.chiudi(); x.f(); } })), n.titolo || n.num) : null;
            return h('li', null, h((tocca ? 'button' : 'div') + '.mc-nodo' + (buco ? '.mc-buco' : ''), { type: tocca ? 'button' : null, onclick: tocca, 'data-i': n.i >= 0 ? String(n.i) : null, 'data-stato': s, title: NOME[s], style: { borderLeftColor: COL[s] } }, h('span.mc-ico', { style: { color: COL[s] }, 'aria-hidden': 'true' }, ICO[s]), n.num && (n.i >= 0 || !n.titolo) ? h('span.mc-num', null, n.num) : null, campo || (n.titolo ? h('span.mc-t', null, n.titolo) : null)), n.figli.length ? h('ul', null, n.figli.map(riga)) : null);
        };
        const controlla = () => {
            const voce = new Map(), padre = new Map();
            const visita = (n, p) => { if (n.i >= 0) {
                voce.set(n.i, n);
                padre.set(n.i, p);
            } n.figli.forEach(f => visita(f, n)); };
            rad.forEach(n => visita(n, null));
            const sbagliate = [];
            let giuste = 0;
            risposte.forEach((campo, i) => {
                const n = voce.get(i), p = padre.get(i), bene = simile(campo.value, n.titolo);
                if (bene)
                    giuste++;
                else {
                    const fr = p ? p.figli : rad, k = fr.indexOf(n), nome = (x) => x && (x.titolo || x.num), prima = nome(fr[k - 1]), dopo = nome(fr[k + 1]);
                    sbagliate.push({ f: '🗺️ «' + l.nome + '»' + (p ? ', in «' + (p.titolo || p.num) + '»' : '') + ': quale argomento ' + (n.num ? '(' + n.num + ') ' : '')
                            + (prima && dopo ? 'sta tra «' + prima + '» e «' + dopo + '»' : prima ? 'viene dopo «' + prima + '»' : dopo ? 'viene prima di «' + dopo + '»' : 'apre il libro') + '?', r: n.titolo });
                }
                campo.replaceWith(h('span.mc-t', null, (bene ? '✔ ' : '✘ ') + n.titolo + (bene || !campo.value.trim() ? '' : ' (hai scritto «' + campo.value.trim() + '»)')));
            });
            inRipasso(l, sbagliate);
            const tot = risposte.size;
            risposte.clear();
            const esito = h('p.mc-esito', { role: 'status' }, giuste + ' su ' + tot + ' giuste.' + (sbagliate.length ? ' ' + plurale(sbagliate.length, 'argomento è andato', 'argomenti sono andati') + ' nel ripasso (Flashcard › 🗺️ Mappe dei libri).' : ' Ottimo, niente da ripassare.'));
            bottoni.replaceChildren(h('button.btn.neutro', { type: 'button', onclick: () => { buchi = null; disegna(); } }, 'Mostra tutta la mappa'));
            corpo.insertBefore(esito, bottoni);
        };
        const bottoni = h('div.bottoni');
        const disegna = () => {
            risposte.clear();
            const usati = new Set();
            st.forEach(s => usati.add(s));
            bottoni.replaceChildren(buchi
                ? h('button.btn', { type: 'button', onclick: controlla }, 'Controlla')
                : h('button.btn', { type: 'button', onclick: () => { buchi = scegliBuchi(rad, st); disegna(); } }, 'Completa la mappa'), ...(buchi ? [h('button.btn.neutro', { type: 'button', onclick: () => { buchi = null; disegna(); } }, 'Mostra tutta la mappa')] : []));
            corpo.replaceChildren(h('p.tenue.piccolo', null, buchi ? 'Scrivi gli argomenti mancanti, poi tocca «Controlla»: quelli sbagliati vanno nel ripasso.' : 'Gli argomenti dell’indice, colorati da come vanno i quiz sulle loro pagine.'), h('div.pad-legenda.mc-legenda', null, DEBOLE.filter(s => usati.has(s)).map(s => h('span', null, h('span', { style: { color: COL[s] } }, ICO[s] + ' '), NOME[s]))), bottoni, h('ul.mc-albero', null, rad.map(riga)));
        };
        disegna();
        const fg = foglio({ titolo: 'Mappa di «' + l.nome + '»', corpo, senzaBozza: true });
    }
    return { albero, padronanza, pronto, segno, simile, apri };
})();
