"use strict";
const FigureLibro = (() => {
    const D = 18, MARGINE = 6;
    const dist = (a, b) => Math.max(0, a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3]);
    const unisci = (a, b) => [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])];
    const mul = (m, n) => [m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1], m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3], m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5]];
    const memo = new Map();
    function una(k, f) {
        let p = memo.get(k);
        if (!p) {
            memo.set(k, p = f());
            p.catch(() => memo.delete(k));
            if (memo.size > 24)
                memo.delete(memo.keys().next().value);
        }
        return p;
    }
    async function scatole(pg, v) {
        const O = (await caricaPdfJs()).OPS, { fnArray: fn, argsArray: ar } = await pg.getOperatorList();
        const IMG = new Set(['paintImageXObject', 'paintInlineImageXObject', 'paintImageMaskXObject', 'paintImageXObjectRepeat', 'paintImageMaskXObjectRepeat', 'paintInlineImageXObjectGroup', 'paintImageMaskXObjectGroup'].map(k => O[k]));
        const NIENTE = new Set([O.clip, O.eoClip, O.endPath]);
        const out = [], pila = [];
        let m = [1, 0, 0, 1, 0, 0];
        const metti = (xs, ys, img) => {
            const p = xs.map((x, i) => v.convertToViewportPoint(m[0] * x + m[2] * ys[i] + m[4], m[1] * x + m[3] * ys[i] + m[5]));
            out.push({ b: [Math.min(...p.map(q => q[0])), Math.min(...p.map(q => q[1])), Math.max(...p.map(q => q[0])), Math.max(...p.map(q => q[1]))], img });
        };
        for (let i = 0; i < fn.length; i++) {
            const f = fn[i], a = ar[i];
            if (f === O.save)
                pila.push(m);
            else if (f === O.restore)
                m = pila.pop() || m;
            else if (f === O.transform)
                m = mul(m, a);
            else if (f === O.paintFormXObjectBegin) {
                pila.push(m);
                if (Array.isArray(a[0]) && a[0].length === 6)
                    m = mul(m, a[0]);
            }
            else if (f === O.paintFormXObjectEnd)
                m = pila.pop() || m;
            else if (IMG.has(f))
                metti([0, 1, 0, 1], [0, 0, 1, 1], true);
            else if (f === O.constructPath && !NIENTE.has(fn[i + 1])) {
                const ops = a[0], c = a[1], xs = [], ys = [];
                let k = 0;
                for (const o of ops) {
                    const n = o === O.rectangle ? 4 : o === O.curveTo ? 6 : o === O.curveTo2 || o === O.curveTo3 ? 4 : o === O.moveTo || o === O.lineTo ? 2 : 0;
                    if (o === O.rectangle)
                        xs.push(c[k], c[k] + c[k + 2]), ys.push(c[k + 1], c[k + 1] + c[k + 3]);
                    else
                        for (let j = 0; j < n; j += 2)
                            xs.push(c[k + j]), ys.push(c[k + j + 1]);
                    k += n;
                }
                if (xs.length)
                    metti([Math.min(...xs), Math.max(...xs), Math.min(...xs), Math.max(...xs)], [Math.min(...ys), Math.min(...ys), Math.max(...ys), Math.max(...ys)], false);
            }
        }
        return out;
    }
    async function trova(pg, dida) {
        const v = pg.getViewport({ scale: 1 }), W = v.width, H = v.height, area = (b) => (b[2] - b[0]) * (b[3] - b[1]);
        const tutte = await scatole(pg, v);
        if (tutte.some(x => x.img && area(x.b) >= .8 * W * H))
            return [];
        const sc = tutte.filter(x => area(x.b) < .5 * W * H);
        const { ls } = await PaginaLibro.righe(pg, true);
        const bx = (r) => [r.a, r.y - r.h, r.z, r.y + .25 * r.h], hs = ls.map(r => r.h).sort((a, b) => a - b), hm = hs[hs.length >> 1] || 10;
        const usate = new Set(), dd = ls.filter(r => dida(r.s)).map(r => {
            const rr = [r];
            usate.add(r);
            for (let u = r, k = 0; k < 5; k++) {
                const x = ls.find(q => !usate.has(q) && q.y > u.y && q.y - u.y <= 2 * u.h && Math.abs(q.a - r.a) < 8 && q.h <= r.h + 1 && !dida(q.s));
                if (!x)
                    break;
                rr.push(u = x);
                usate.add(x);
            }
            return { r, rr, b: rr.map(bx).reduce(unisci) };
        });
        const et = ls.filter(r => !usate.has(r) && r.s.trim().length <= 30 && r.h <= 1.5 * hm).map(bx);
        const nodi = [...sc.map(x => ({ b: x.b, img: x.img, et: false })), ...et.map(b => ({ b, img: false, et: true }))], pa = nodi.map((_, i) => i);
        const radice = (i) => pa[i] === i ? i : pa[i] = radice(pa[i]);
        for (let i = 0; i < nodi.length; i++)
            for (let j = i + 1; j < nodi.length; j++)
                if (!(nodi[i].et && nodi[j].et) && dist(nodi[i].b, nodi[j].b) <= D)
                    pa[radice(i)] = radice(j);
        const gr = new Map();
        nodi.forEach((x, i) => { const k = radice(i), g = gr.get(k); if (!g)
            gr.set(k, { b: x.b, img: x.img, n: x.et ? 0 : 1 });
        else {
            g.b = unisci(g.b, x.b);
            g.img || (g.img = x.img);
            g.n += x.et ? 0 : 1;
        } });
        const figure = [...gr.values()].filter(g => Math.min(g.b[2] - g.b[0], g.b[3] - g.b[1]) >= 20 && area(g.b) >= .012 * W * H && (g.img || g.n >= 6));
        const coppie = dd.flatMap(d => figure.map(g => ({ d, g, x: dist(d.b, g.b) }))).filter(c => c.x < .2 * H).sort((a, b) => a.x - b.x), out = [];
        const prese = new Set();
        for (const { d, g } of coppie) {
            if (prese.has(d) || prese.has(g))
                continue;
            prese.add(d);
            prese.add(g);
            const b = [Math.max(0, g.b[0] - MARGINE), Math.max(0, g.b[1] - MARGINE), Math.min(W, g.b[2] + MARGINE), Math.min(H, g.b[3] + MARGINE)];
            if (d.b[1] >= g.b[3] - 1)
                b[3] = Math.min(b[3], d.b[1] - 1);
            else if (d.b[3] <= g.b[1] + 1)
                b[1] = Math.max(b[1], d.b[3] + 1);
            else if (d.b[2] <= g.b[0] + 1)
                b[0] = Math.max(b[0], d.b[2] + 1);
            else if (d.b[0] >= g.b[2] - 1)
                b[2] = Math.min(b[2], d.b[0] - 1);
            const s = d.rr.map(r => r.s.trim()).join(' ');
            out.push({ num: nominate(s)[0].num, dida: dida(s) || s, box: [b[0] / W, b[1] / H, b[2] / W, b[3] / H] });
        }
        return out.sort((a, b) => a.box[1] - b.box[1]);
    }
    const ritaglio = (lib, n, f, px = 1400) => una('r|' + lib.id + '|' + n + '|' + f.box.join() + '|' + px, async () => {
        const q = await PaginaLibro.pagina(lib, n);
        if (!q)
            return null;
        const pg = await q.doc.getPage(q.n), v1 = pg.getViewport({ scale: 1 }), [l, t, r, b] = f.box, w = (r - l) * v1.width, hh = (b - t) * v1.height;
        const s = Math.min(px / w, 12, Math.sqrt(4e6 / (w * hh))), c = document.createElement('canvas');
        c.width = Math.max(1, Math.round(w * s));
        c.height = Math.max(1, Math.round(hh * s));
        const cx = c.getContext('2d');
        cx.fillStyle = '#fff';
        cx.fillRect(0, 0, c.width, c.height);
        await pg.render({ canvasContext: cx, viewport: pg.getViewport({ scale: s, offsetX: -l * v1.width * s, offsetY: -t * v1.height * s }) }).promise;
        return c.toDataURL('image/jpeg', .85);
    });
    const diPagina = (lib, n) => una('f|' + lib.id + '|' + n, async () => {
        const q = await PaginaLibro.pagina(lib, n);
        return q ? trova(await q.doc.getPage(q.n), Locale.didascalia) : null;
    }).catch(() => null);
    async function delConcetto(lib, pagine) {
        const out = [];
        for (const p of pagine.filter(x => Locale.didascalia(x.testo))) {
            const fs = await diPagina(lib, p.n);
            if (fs?.length) {
                for (const f of fs)
                    out.push({ dida: f.dida, n: p.n, s: p.s, img: ritaglio(lib, p.n, f) });
                continue;
            }
            const d = Locale.didascalia(p.testo) || '';
            out.push({ dida: d, n: p.n, s: p.s, img: fs ? PaginaLibro.immagine(lib, p.n).then(async (u) => {
                    if (!u)
                        return null;
                    const q = await PaginaLibro.pagina(lib, p.n), f = q && await PaginaLibro.fascia(await q.doc.getPage(q.n), d).catch(() => null);
                    return f ? PaginaLibro.ritaglia(u, f) : u;
                }) : Promise.resolve(null) });
        }
        return out;
    }
    let giro = 0;
    const nominate = (t) => Array.from(t.matchAll(/\b(fig|tab)(?:ur[ae]s?|ell[ae]|les?|s)?\.?\s*((?:[A-Z][.-]?)?\d+(?:[.\-–]\d+)*(?:[a-z]+|\s?\([a-z]\))?)/gi), m => ({ k: (m[1] + m[2]).toLowerCase().replace(/[-–]/g, '.').replace(/[\s()]/g, ''), num: m[2], testo: m[0], i: m.index }));
    const dida = (d) => { const t = nominate(d)[0].testo; return [h('b', null, t), d.slice(t.length)]; };
    function rimando(p, sua, onclick) {
        const w = document.createTreeWalker(p, NodeFilter.SHOW_TEXT), nn = [];
        for (let n; (n = w.nextNode());)
            if (!n.parentElement.closest('button'))
                nn.push(n);
        for (const n of nn)
            for (const r of nominate(n.data).filter(sua).reverse()) {
                const c = n.splitText(r.i), b = h('button.lz-rim', { type: 'button', 'aria-label': r.testo + ', mostra grande' }, r.testo);
                b.onclick = onclick;
                c.splitText(r.testo.length);
                c.replaceWith(b);
            }
    }
    async function metti(fondo, testo, lib, pagine) {
        const g = ++giro, fs = await delConcetto(lib, pagine);
        if (g !== giro)
            return;
        testo.querySelectorAll(':scope > .lz-fig').forEach(x => x.remove());
        const kk = fs.map(f => nominate(f.dida)[0].k), fondi = [], ps = [...testo.querySelectorAll(':scope > p')];
        for (const f of fs) {
            const { k, num } = nominate(f.dida)[0], b = h('button.lz-fig', { type: 'button', 'data-num': num, 'aria-label': 'Mostra grande: ' + f.dida + ', pagina ' + f.s }, h('span.lz-dida', null, ...dida(f.dida), ' ', h('span.linguetta', null, 'p. ' + f.s)));
            const sua = (r) => r.k === k || r.k.replace(/(\d)[a-z]$/, '$1') === k && !kk.includes(r.k), p = ps.find(x => nominate(x.textContent || '').some(sua));
            b.onclick = e => { const da = e.currentTarget; void f.img.then(u => u ? zoom(da, u, { dida: f.dida, s: f.s, apri: () => apriLibroA(lib, f.s) }) : apriLibroA(lib, f.s)); };
            void f.img.then(u => { if (u) {
                b.prepend(h('img', { src: u, alt: '' }));
                ps.forEach(x => rimando(x, sua, b.onclick));
            } });
            if (p)
                p.after(b);
            else
                fondi.push(b);
        }
        fondo.replaceChildren(...fondi);
    }
    function zoom(da, cont, o) {
        const vola = () => muovi() && !(CSS.supports('-webkit-touch-callout', 'none') && sopra.querySelector('.ascolto'));
        const sopra = da.closest('dialog') || document.body, img = (typeof cont == 'string' ? h('img', { src: cont, alt: o.dida, draggable: 'false' }) : cont);
        let s = 1, x = 0, y = 0;
        const pon = () => {
            const lim = (v, k) => Math.max(k *= (1 - s) / 2, Math.min(-k, v));
            x = lim(x, tela.offsetWidth);
            y = lim(y, tela.offsetHeight);
            img.style.transform = s === 1 ? '' : 'translate(' + x + 'px,' + y + 'px) scale(' + s + ')';
        };
        const scala = (k) => { s = Math.max(1, Math.min(6, k)); pon(); };
        const tela = h('div.fig-zoom-tela', null, img), area = h('div.fig-zoom-area', null, tela);
        const su = { duration: 220, easing: 'cubic-bezier(.2,.8,.2,1)' }, giu = { duration: 160, easing: 'ease-in', fill: 'forwards' };
        const chiudi = (subito = false) => {
            window.removeEventListener('keydown', tasto, true);
            const via = () => { el.remove(); da.focus({ preventScroll: true }); };
            if (!vola() || subito) {
                via();
                return;
            }
            const k = volo();
            if (k)
                tela.animate(k.reverse(), giu);
            el.animate([{ opacity: 1 }, { opacity: 0 }], giu).onfinish = via;
        };
        const volo = () => {
            const a = (da.querySelector('img, svg') || da).getBoundingClientRect(), b = tela.getBoundingClientRect();
            return b.width && a.bottom > 0 && a.top < innerHeight ? [{ transform: 'translate(' + (a.left - b.left) + 'px,' + (a.top - b.top) + 'px) scale(' + a.width / b.width + ')' }, { transform: 'none' }] : null;
        };
        const btn = (t, et, fz, c = '') => h('button.fig-zoom-b' + c, { type: 'button', 'aria-label': et, onclick: fz }, t);
        const chiudiB = btn('Chiudi', 'Chiudi la figura', () => chiudi(), '.largo.fig-zoom-chiudi');
        const el = h('div.fig-zoom', { role: 'dialog', 'aria-modal': 'true', 'aria-label': o.dida }, area, chiudiB, h('div.fig-zoom-piu', null, btn('−', 'Rimpicciolisci', () => scala(s / 1.6)), btn('+', 'Ingrandisci', () => scala(s * 1.6))), h('p.fig-zoom-dida', null, o.dida), h('div.fig-zoom-barra', null, o.s ? h('span.linguetta', null, 'p. ' + o.s) : null, o.apri ? btn('Apri nel libro', 'Apri nel libro', () => { chiudi(true); o.apri(); }, '.largo') : null));
        function tasto(e) {
            if (!radice().contains(el))
                return;
            if (e.key === 'Escape') {
                e.preventDefault();
                e.stopImmediatePropagation();
                chiudi();
                return;
            }
            if (e.key !== 'Tab')
                return;
            const bb = [...el.querySelectorAll('button')], i = bb.indexOf(document.activeElement);
            e.preventDefault();
            bb[(i + (e.shiftKey ? -1 : 1) + bb.length) % bb.length].focus();
        }
        window.addEventListener('keydown', tasto, true);
        const dita = new Map();
        let d0 = 0, s0 = 1, ultimo = 0, tocco = null;
        const lontano = () => { const [a, b] = [...dita.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]); };
        area.addEventListener('pointerdown', e => {
            dita.set(e.pointerId, [e.clientX, e.clientY]);
            try {
                area.setPointerCapture(e.pointerId);
            }
            catch (_) { }
            tocco = dita.size === 1 ? [e.clientX, e.clientY] : null;
            if (dita.size === 2) {
                d0 = lontano();
                s0 = s;
            }
            else if (e.timeStamp - ultimo < 300)
                scala(s > 1 ? 1 : 2.5);
            ultimo = e.timeStamp;
        });
        area.addEventListener('pointermove', e => {
            const p = dita.get(e.pointerId);
            if (!p)
                return;
            dita.set(e.pointerId, [e.clientX, e.clientY]);
            if (dita.size === 2) {
                if (d0)
                    scala(s0 * lontano() / d0);
            }
            else if (s > 1) {
                x += e.clientX - p[0];
                y += e.clientY - p[1];
                pon();
            }
        });
        const alza = (e) => { dita.delete(e.pointerId); if (dita.size < 2)
            d0 = 0; };
        area.addEventListener('click', e => { if (tocco && Math.hypot(e.clientX - tocco[0], e.clientY - tocco[1]) < 10 && !img.contains(document.elementFromPoint(e.clientX, e.clientY)))
            chiudi(); });
        area.addEventListener('pointerup', alza);
        area.addEventListener('pointercancel', alza);
        area.addEventListener('wheel', e => { if (!e.ctrlKey)
            return; e.preventDefault(); scala(s * Math.exp(-e.deltaY / 200)); }, { passive: false });
        sopra.append(el);
        chiudiB.focus({ preventScroll: true });
        if (!vola())
            return;
        el.animate([{ opacity: 0 }, { opacity: 1 }], su);
        void Promise.resolve(img.decode?.()).catch(() => 0).then(() => {
            const k = volo();
            if (k)
                tela.animate(k, su);
        });
    }
    async function perClaude(lib, pagine) {
        const fs = [];
        for (const p of pagine.filter(x => Locale.didascalia(x.testo)))
            for (const f of await diPagina(lib, p.n) || [])
                fs.push({ f, p });
        const img = (await Promise.all(fs.slice(0, 4).map(x => ritaglio(lib, x.p.n, x.f, 800).catch(() => null)))), si = fs.filter((_, k) => img[k]), no = fs.filter((_, k) => !img[k]);
        if (!si.length)
            return null;
        const el = (x) => x.map(y => y.f.dida + ' [p. ' + y.p.s + ']').join('; '), es = si[0];
        return { img: img.filter(Boolean), nota: '\nLe immagini allegate sono le figure ritagliate dalle pagine, in quest\'ordine: ' + el(si)
                + '. Se servono al concetto, usale (cosa mostrano, come leggerle) e nominale col loro numero, per esempio «Figura ' + es.f.num + '» [p. ' + es.p.s + ']; se non servono, ignorale.'
                + (no.length ? '\nAltre figure che non vedi, solo con la didascalia: ' + el(no) + '. Se servono, rimanda al libro, senza descriverle.' : '') };
    }
    async function diDidascalia(lib, n, dida) {
        const k = dida.replace(/\s+/g, '').slice(0, 12), f = (await diPagina(lib, n))?.find(x => x.dida.replace(/\s+/g, '').startsWith(k)), u = f && await ritaglio(lib, n, f);
        return u ? { u, dida: f.dida } : null;
    }
    async function fotoQuiz(lib, n, et, dida, apri) {
        const g = await diDidascalia(lib, n, dida);
        if (!g)
            return null;
        const b = h('button.qz-pag-b', { type: 'button', 'aria-label': 'Mostra grande: ' + g.dida + ', pagina ' + et, onclick: () => zoom(b, g.u, { dida: g.dida, s: et, apri: () => apri(b) }) }, h('img', { src: g.u, alt: 'Pagina ' + et + ' del libro, la parte della figura' }));
        return h('figure.qz-pag', null, b, h('figcaption.tenue.piccolo', null, g.dida + ' · p. ' + et + ' · tocca per vederla grande'));
    }
    async function perPagina(l, n, t) {
        const d = Locale.didascalia(t), lib = d && Stato.prendi(l.id), fg = lib && await perClaude(lib, [{ n, s: String(n), testo: t }]);
        if (fg)
            return fg;
        const u = await l.immagine(!!t.trim() && !d).catch(() => null);
        return u ? { img: [u] } : null;
    }
    return { trova, metti, perClaude, zoom, fotoQuiz, perPagina };
})();
