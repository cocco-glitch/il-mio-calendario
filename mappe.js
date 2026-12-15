"use strict";
const MappaModello = (() => {
    const GX = 56, GY = 16;
    const largRel = (t) => t ? t.length * 7 + 32 : 0;
    const nuova = (titolo = '') => ({ id: 'mp-' + uid(), type: 'mappa', updatedAt: 0, titolo, nodi: [{ id: 'n1', t: titolo, padre: null }], legami: [], creato: ymd(new Date()) });
    const radice = (m) => m.nodi.find(n => n.padre === null) || m.nodi[0];
    const nodo = (m, id) => m.nodi.find(n => n.id === id);
    const figli = (m, id) => m.nodi.filter(n => n.padre === id);
    function sotto(m, id) {
        const s = new Set(), giro = (x) => figli(m, x).forEach(f => { s.add(f.id); giro(f.id); });
        giro(id);
        return s;
    }
    const nuovoId = (m) => { let k = m.nodi.length + 1; while (nodo(m, 'n' + k))
        k++; return 'n' + k; };
    function aggiungi(m, padre, dopo) {
        const n = { id: nuovoId(m), t: '', padre }, p = nodo(m, padre);
        if (p)
            delete p.chiuso;
        const fr = figli(m, padre), k = dopo ? fr.findIndex(f => f.id === dopo) : -1;
        if (k >= 0 && k < fr.length - 1)
            m.nodi.splice(m.nodi.indexOf(fr[k + 1]), 0, n);
        else
            m.nodi.push(n);
        return n;
    }
    function accanto(m, id) {
        const n = nodo(m, id);
        return !n || n.padre === null ? aggiungi(m, radice(m).id) : aggiungi(m, n.padre, id);
    }
    function elimina(m, id) {
        const n = nodo(m, id);
        if (!n || n.padre === null)
            return 0;
        const via = sotto(m, id);
        via.add(id);
        m.nodi = m.nodi.filter(x => !via.has(x.id));
        m.legami = m.legami.filter(l => !via.has(l.da) && !via.has(l.a));
        return via.size;
    }
    function collega(m, a, b) {
        const x = nodo(m, a), y = nodo(m, b);
        if (!x || !y || a === b || x.padre === b || y.padre === a)
            return null;
        const k = m.legami.findIndex(l => l.da === a && l.a === b || l.da === b && l.a === a);
        if (k >= 0) {
            m.legami.splice(k, 1);
            return false;
        }
        m.legami.push({ da: a, a: b });
        return true;
    }
    function visibili(m) {
        const out = [], giro = (n) => { out.push(n); if (!n.chiuso)
            figli(m, n.id).forEach(giro); };
        giro(radice(m));
        return out;
    }
    function disponi(m, dim) {
        const vis = visibili(m), d = new Map(vis.map(n => [n.id, dim(n.id)])), liv = new Map(), larg = [], alt = new Map();
        const fv = (n) => n.chiuso ? [] : figli(m, n.id);
        const profondo = (n, l) => { liv.set(n.id, l); larg[l] = Math.max(larg[l] || 0, d.get(n.id).w); fv(n).forEach(f => profondo(f, l + 1)); };
        const misura = (n) => {
            const f = fv(n), s = f.reduce((a, x) => a + misura(x), 0) + GY * Math.max(0, f.length - 1), v = Math.max(d.get(n.id).h, s);
            alt.set(n.id, v);
            return v;
        };
        const r = radice(m);
        profondo(r, 0);
        misura(r);
        const gap = larg.map((_, i) => Math.max(GX, ...vis.filter(n => liv.get(n.id) === i + 1).map(n => largRel(n.rel))));
        const xs = larg.map((_, i) => larg.slice(0, i).reduce((a, w, j) => a + w + gap[j], 0)), out = new Map();
        const metti = (n, cima) => {
            const q = d.get(n.id), c = cima + alt.get(n.id) / 2, f = fv(n);
            out.set(n.id, { x: xs[liv.get(n.id)], y: c - q.h / 2, w: q.w, h: q.h });
            let y = c - (f.reduce((a, x) => a + alt.get(x.id), 0) + GY * Math.max(0, f.length - 1)) / 2;
            for (const x of f) {
                metti(x, y);
                y += alt.get(x.id) + GY;
            }
        };
        metti(r, 0);
        return out;
    }
    function curva(a, b, scarto = 0) {
        const x1 = a.x + a.w + scarto, y1 = a.y + a.h / 2, x2 = b.x, y2 = b.y + b.h / 2, dx = (x2 - x1) / 2;
        return 'M' + x1 + ' ' + y1 + 'C' + (x1 + dx) + ' ' + y1 + ' ' + (x2 - dx) + ' ' + y2 + ' ' + x2 + ' ' + y2;
    }
    const foto = (m) => JSON.stringify({ nodi: m.nodi, legami: m.legami });
    const vuota = (m) => m.nodi.length === 1 && !radice(m).t.trim();
    function testo(m, da = radice(m).id) {
        const r = [], dentro = sotto(m, da);
        dentro.add(da);
        const giro = (n, l) => {
            const t = n.t.trim();
            if (t)
                r.push('  '.repeat(l) + '- ' + (n.rel && n.id !== da ? n.rel + ' → ' : '') + t + (n.p ? ' (p. ' + n.p + ')' : ''));
            figli(m, n.id).forEach(f => giro(f, t ? l + 1 : l));
        };
        const n0 = nodo(m, da);
        if (n0)
            giro(n0, 0);
        const tr = m.legami.filter(l => dentro.has(l.da) && dentro.has(l.a));
        if (tr.length)
            r.push('', 'Collegamenti:', ...tr.map(l => '- ' + (nodo(m, l.da)?.t || '') + ' → ' + (l.t ? l.t + ' → ' : '') + (nodo(m, l.a)?.t || '')));
        return r.join('\n');
    }
    const stima = (n) => { const c = Math.max(1, n.t.length), w = Math.min(200, Math.max(72, c * 7 + 32)); return { w, h: 44 + 20 * (Math.ceil(c * 7 / 168) - 1) }; };
    return { nuova, radice, nodo, figli, sotto, aggiungi, accanto, elimina, collega, visibili, disponi, curva, foto, vuota, testo, stima };
})();
const Mappe = (() => {
    const LEGGIBILE = .75;
    const svgN = (tag, a) => { const e = document.createElementNS('http://www.w3.org/2000/svg', tag); for (const k in a)
        e.setAttribute(k, a[k]); return e; };
    function traccia(svg, m, vis, pos) {
        svg.replaceChildren();
        const et = (t, x, y) => { const e = svgN('text', { x: String(x), y: String(y), class: 'mp-rel', 'text-anchor': 'middle' }); e.textContent = t; svg.append(e); };
        for (const n of vis) {
            if (n.padre === null)
                continue;
            const a = pos.get(n.padre), c = pos.get(n.id);
            svg.append(svgN('path', { d: MappaModello.curva(a, c, 12), class: 'mp-linea' }));
            if (n.rel)
                et(n.rel, (a.x + a.w + 12 + c.x) / 2, (a.y + a.h / 2 + c.y + c.h / 2) / 2 - 6);
        }
        for (const l of m.legami) {
            const a = pos.get(l.da), c = pos.get(l.a);
            if (!a || !c)
                continue;
            const [p, q] = a.x <= c.x ? [a, c] : [c, a];
            svg.append(svgN('path', { d: MappaModello.curva(p, q), class: 'mp-trasv' }));
            if (l.t)
                et(l.t, (p.x + p.w + q.x) / 2, (p.y + p.h / 2 + q.y + q.h / 2) / 2 - 6);
        }
    }
    const bordi = (pos) => {
        let x1 = 1e9, y1 = 1e9, x2 = -1e9, y2 = -1e9;
        pos.forEach(p => { x1 = Math.min(x1, p.x); y1 = Math.min(y1, p.y); x2 = Math.max(x2, p.x + p.w); y2 = Math.max(y2, p.y + p.h); });
        return { x1, y1, x2, y2 };
    };
    const trova = (t) => Stato.tutti('mappa').filter(x => norm(x.titolo) === norm(t)).sort((a, b) => b.updatedAt - a.updatedAt)[0];
    async function riporta(m, da, opz = {}) {
        const t = MappaModello.testo(m, da);
        if (!t) {
            avviso('Il ramo è vuoto: scrivi prima nei rettangoli.');
            return;
        }
        const primo = opz.da ? Stato.prendi(opz.da) : undefined;
        const scelte = [primo, ...Appunti.tutti().filter(a => a.id !== opz.da)].filter(Boolean).slice(0, 5).map(a => ({ testo: a.titolo || 'Appunto senza titolo', valore: a.id }));
        const v = await chiedi('Riporta in un appunto', [...scelte, { testo: 'Nuovo appunto', valore: 'nuovo' }], 'Il ramo diventa un elenco con i rientri, in fondo all’appunto.');
        if (!v)
            return;
        const tit = (da && MappaModello.nodo(m, da)?.t) || m.titolo;
        if (v === 'nuovo') {
            apriAppunto(undefined, { titolo: tit, testo: t + '\n' });
            return;
        }
        if (v === opz.da && opz.inserisci) {
            opz.inserisci(t);
            avviso('Riportato nell’appunto aperto.');
            return;
        }
        const a = Stato.prendi(v);
        if (!a)
            return;
        a.testo = a.testo.replace(/\s*$/, '') + (a.testo.trim() ? '\n\n' : '') + t + '\n';
        Appunti.salva(a);
        const vedi = () => apriAppunto(Stato.prendi(a.id) || a);
        avviso('Riportato in «' + (a.titolo || 'Appunto') + '».', 5000, vedi, [{ testo: 'Apri', fn: vedi }]);
    }
    function miniatura(m) {
        const pos = MappaModello.disponi(m, k => MappaModello.stima(MappaModello.nodo(m, k))), b = bordi(pos), pad = 12;
        const svg = svgN('svg', { viewBox: (b.x1 - pad) + ' ' + (b.y1 - pad) + ' ' + (b.x2 - b.x1 + 2 * pad) + ' ' + (b.y2 - b.y1 + 2 * pad), class: 'mp-mini-svg', 'aria-hidden': 'true', preserveAspectRatio: 'xMidYMid meet' });
        const r = MappaModello.radice(m);
        for (const n of MappaModello.visibili(m)) {
            const p = pos.get(n.id);
            if (n.padre !== null)
                svg.append(svgN('path', { d: MappaModello.curva(pos.get(n.padre), p, 0), class: 'mp-mini-l' }));
            svg.append(svgN('rect', { x: String(p.x), y: String(p.y), width: String(p.w), height: String(p.h), rx: '10', class: n.id === r.id ? 'mp-mini-r mp-mini-radice' : 'mp-mini-r' }));
        }
        return svg;
    }
    function statico(cont, m, chiusa = false) {
        const v = chiusa ? { ...m, nodi: m.nodi.map(n => n.padre === null ? { ...n, chiuso: 1 } : n) } : m;
        const linee = svgN('svg', { class: 'mp-linee', 'aria-hidden': 'true' }), piano = h('div.mp-piano', null, linee), els = new Map();
        const vis = MappaModello.visibili(v);
        for (const n of vis) {
            const el = h('div.mp-nodo' + (n.padre === null ? '.mp-radice' : ''), null, h('span.mp-t', null, n.t));
            els.set(n.id, el);
            piano.append(el);
        }
        cont.replaceChildren(piano);
        const pos = MappaModello.disponi(v, k => ({ w: els.get(k).offsetWidth, h: els.get(k).offsetHeight }));
        pos.forEach((p, k) => { const st = els.get(k).style; st.left = p.x + 'px'; st.top = p.y + 'px'; });
        const b = bordi(pos);
        linee.setAttribute('width', String(b.x2 + 24));
        linee.setAttribute('height', String(b.y2 + 24));
        traccia(linee, v, vis, pos);
        return { w: b.x2, h: b.y2, piano };
    }
    function incorpora(fig, opz = {}) {
        const t = fig.dataset.mappa || '', m = trova(t);
        if (!m) {
            fig.replaceChildren(h('button.btn-testo', { type: 'button', onclick: () => apriMappa(undefined, { ...opz, titolo: t }) }, icona('mappa', 18), 'La mappa «' + t + '» non c’è: creala'));
            return;
        }
        const tela = h('div.mp-statico');
        fig.replaceChildren(tela);
        const d = statico(tela, m), cw = fig.clientWidth || 320, sc = Math.max(LEGGIBILE, Math.min(1, (cw - 16) / Math.max(1, d.w)));
        d.piano.style.transform = 'scale(' + sc + ')';
        d.piano.style.width = d.w + 'px';
        tela.style.height = Math.ceil(d.h * sc + 16) + 'px';
        tela.classList.toggle('largo', d.w * sc > cw - 16);
        fig.tabIndex = 0;
        fig.setAttribute('role', 'button');
        fig.setAttribute('aria-label', 'Mappa «' + m.titolo + '», ' + plurale(m.nodi.length, 'concetto', 'concetti') + '. Tocca per aprirla, tieni premuto per spostarla.');
        const aprila = () => apriMappa(m.id, opz), qui = Number(fig.dataset.riga);
        fig.onclick = () => { if (!fig.classList.contains('mp-sposta'))
            aprila(); };
        fig.onkeydown = (e) => { if (e.key === 'Enter' && e.target === fig && !fig.classList.contains('mp-sposta')) {
            e.preventDefault();
            aprila();
        } };
        const passo = (d) => { const k = posti(fig), i = k.findIndex(x => x.el === fig); const j = Math.max(0, Math.min(k.length, i + (d > 0 ? 2 : -1))); if (j !== i && j !== i + 1)
            opz.sposta(qui, riga(fig.parentElement, k, j)); };
        if (opz.sposta && (!navigator.webdriver || window.__aiutiAuto))
            setTimeout(() => conAiuti(() => Aiuti.uno('mappasposta'), true), 800);
        lungo(fig, () => fig.classList.contains('mp-sposta') ? [] : [{ t: 'Apri la mappa', ic: 'mappa', f: aprila },
            opz.sposta ? { t: 'Sposta', sotto: 'Trascinala su o giù nell’appunto', ic: 'cursori', f: () => sposta(fig, m, opz) } : null,
            opz.sposta && fig.previousElementSibling ? { t: 'Sposta su', ic: 'su', f: () => passo(-1) } : null,
            opz.sposta && fig.nextElementSibling ? { t: 'Sposta giù', ic: 'giu', f: () => passo(1) } : null,
            { t: 'Riporta in un appunto', sotto: 'La mappa come elenco', ic: 'appunti', f: () => void riporta(m, undefined, opz) },
            opz.sposta ? { t: 'Togli dall’appunto', sotto: 'La mappa resta negli Appunti', ic: 'x', f: () => opz.sposta(qui, null) } : null], 'Mappa');
    }
    const posti = (fig) => [...fig.parentElement.children].filter(x => x.dataset.riga != null && !x.classList.contains('mp-posto')).map(el => ({ el: el }));
    const riga = (cont, k, j) => j < k.length ? Number(k[j].el.dataset.riga) : Number(cont.dataset.righe || 0);
    function sposta(fig, m, opz) {
        const cont = fig.parentElement, alto = fig.offsetHeight, k0 = posti(fig), da = k0.findIndex(x => x.el === fig);
        const posto = h('div.mp-posto', { 'aria-hidden': 'true' });
        posto.style.height = alto + 'px';
        fig.before(posto);
        fig.classList.add('mp-sposta');
        const tela = fig.querySelector('.mp-statico');
        tela.style.height = '';
        tela.classList.remove('largo');
        statico(tela, m, true);
        fig.append(h('div.mp-trascina.tenue.piccolo', null, 'Trascina su o giù, poi lascia'));
        fig.style.top = posto.offsetTop + 'px';
        fig.style.left = posto.offsetLeft + 'px';
        fig.style.width = posto.offsetWidth + 'px';
        fig.focus({ preventScroll: true });
        const calmo = matchMedia('(prefers-reduced-motion: reduce)').matches;
        let j = da, y0 = 0, top0 = posto.offsetTop, dito = null;
        const altri = () => k0.filter(x => x.el !== fig);
        const metti = (nj) => {
            nj = Math.max(0, Math.min(altri().length, nj));
            if (nj === j)
                return;
            const a = altri(), prima = a.map(x => x.el.getBoundingClientRect().top);
            cont.insertBefore(posto, a[nj] ? a[nj].el : null);
            j = nj;
            if (!calmo)
                a.forEach((x, i) => { const d = prima[i] - x.el.getBoundingClientRect().top; if (d)
                    x.el.animate([{ transform: 'translateY(' + d + 'px)' }, { transform: 'none' }], { duration: 180, easing: 'ease-out' }); });
        };
        const scorre = (() => { let e = cont; while (e && !(e.scrollHeight > e.clientHeight && /auto|scroll/.test(getComputedStyle(e).overflowY)))
            e = e.parentElement; return e || document.scrollingElement; })();
        const fine = (ok) => {
            document.removeEventListener('pointerdown', fuori, true);
            const qui = Number(fig.dataset.riga);
            opz.sposta(qui, ok ? riga(cont, altri(), j) : qui);
        };
        const fuori = (e) => { if (!fig.contains(e.target))
            fine(false); };
        setTimeout(() => document.addEventListener('pointerdown', fuori, true), 0);
        fig.onkeydown = (e) => {
            if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
                e.preventDefault();
                metti(j + (e.key === 'ArrowUp' ? -1 : 1));
                fig.style.top = posto.offsetTop + 'px';
            }
            else if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                fine(true);
            }
            else if (e.key === 'Escape') {
                e.preventDefault();
                e.stopPropagation();
                fine(false);
            }
        };
        fig.onpointerdown = (e) => { dito = e.pointerId; y0 = e.clientY; top0 = fig.offsetTop; try {
            fig.setPointerCapture(e.pointerId);
        }
        catch (er) {
            console.warn('mappa: cattura del dito', er);
        } };
        fig.onpointermove = (e) => {
            if (e.pointerId !== dito)
                return;
            fig.style.top = (top0 + e.clientY - y0) + 'px';
            const a = altri();
            metti(a.filter(x => { const r = x.el.getBoundingClientRect(); return r.top + r.height / 2 < e.clientY; }).length);
            if (e.clientY < 80)
                scorre.scrollTop -= 12;
            else if (e.clientY > innerHeight - 80)
                scorre.scrollTop += 12;
        };
        fig.onpointerup = (e) => { if (e.pointerId === dito) {
            dito = null;
            fine(true);
        } };
    }
    function scegli(sotto = 'Nell’appunto la vedi in Lettura; tienila premuta per spostarla.') {
        const l = Stato.tutti('mappa').sort((a, b) => b.updatedAt - a.updatedAt).slice(0, 6);
        return chiedi('Collega una mappa', [...l.map(x => ({ testo: x.titolo, valore: x.id })), { testo: 'Nuova mappa', valore: 'nuova' }], sotto).then(v => v === 'nuova' ? new Promise(ok => apriMappa(undefined, { fine: x => ok(x ? x.titolo : null) })) : v ? Stato.prendi(v)?.titolo || null : null);
    }
    return { svgN, traccia, bordi, LEGGIBILE, riporta, miniatura, incorpora, scegli, statico, trova };
})();
