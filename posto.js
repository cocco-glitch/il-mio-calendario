"use strict";
const PostoWind = (() => {
    function segui(b) {
        const D = b.closest('dialog.con-wind'), c = D?.querySelector('.visore-corpo');
        if (!D || !c)
            return;
        let mio = b.style.left, t = 0;
        const taglio = new Map();
        const limiti = (e) => {
            if (!e || e === D)
                return [0, innerHeight];
            let l = taglio.get(e);
            if (l)
                return l;
            l = limiti(e.parentElement);
            if (getComputedStyle(e).overflowY !== 'visible') {
                const r = e.getBoundingClientRect();
                l = [Math.max(l[0], r.top), Math.min(l[1], r.bottom)];
            }
            taglio.set(e, l);
            return l;
        };
        const visto = (r, su) => { const [a, z] = limiti(su); return { left: r.left, right: r.right, top: Math.max(a, r.top), bottom: Math.min(z, r.bottom) }; };
        const re = (q) => [...D.querySelectorAll(q)].filter(e => !b.contains(e)).map(e => visto(e.getBoundingClientRect(), e.parentElement));
        function posa(da) {
            if (!D.querySelector('.lz, .qz-domanda') || b.closest('.lz-voce') || b.style.left !== mio)
                return;
            const an = b.getAnimations();
            if (an.length)
                return void Promise.all(an.map(x => x.finished)).then(poi, poi);
            taglio.clear();
            const pieno = (r) => r.right > r.left && r.bottom > r.top, k = c.getBoundingClientRect(), a = da || b.getBoundingClientRect();
            const tasti = re('button:not(:disabled), a[href], input, select, textarea, summary, [role=button], img, .lz-traccia, #avvisi .avviso').filter(pieno);
            const testi = re('.lz-voce-host, .scheletro, .qz-fig'), w = document.createTreeWalker(c, NodeFilter.SHOW_TEXT), g = document.createRange();
            while (w.nextNode())
                if (w.currentNode.nodeValue.trim()) {
                    g.selectNodeContents(w.currentNode);
                    for (const r of g.getClientRects())
                        testi.push(visto(r, w.currentNode.parentElement));
                }
            const tutti = testi.filter(pieno).concat(tasti);
            const libero = (P, x, y, L) => !P.some(r => x < r.right + 8 && x + L > r.left - 8 && y < r.bottom + 8 && y + L > r.top - 8);
            const cerca = (P, L) => { for (let x = Math.min(innerWidth, k.right) - 14 - L; x >= k.left + 8; x -= 24)
                for (let y = Math.min(innerHeight, k.bottom) - L - 8; y > k.top; y -= 8)
                    if (libero(P, x, y, L))
                        return [x, y, L]; };
            const intero = !da && b.style.visibility !== 'hidden' && a.width > 50;
            const sulTesto = (si) => b.classList.toggle('sul-testo', si);
            if (intero && libero(tutti, a.left, a.top, a.width)) {
                sulTesto(false);
                return;
            }
            let p = cerca(tutti, 52);
            sulTesto(!p);
            if (!p && intero && libero(tasti, a.left, a.top, a.width))
                return;
            p || (p = cerca(tasti, 52) || cerca(tasti, 44));
            b.style.visibility = p ? '' : 'hidden';
            if (!p)
                return;
            const [x, y, L] = p, m = (a.width - L) / 2, dx = a.left - x + m, dy = a.top - y + m;
            b.style.setProperty('--wind-lato', L + 'px');
            Object.assign(b.style, { left: x + 'px', top: y + 'px', right: 'auto', bottom: 'auto' });
            mio = b.style.left;
            if (muovi())
                b.animate([{ transform: 'translate(' + dx + 'px,' + dy + 'px) scale(' + a.width / L + ')' }, { transform: 'translate(' + dx / 2 + 'px,' + (dy / 2 - 24) + 'px)' }, { transform: 'none' }], { duration: 300, easing: 'cubic-bezier(.2,.7,.3,1)' });
        }
        const poi = () => { clearTimeout(t); t = window.setTimeout(() => posa(), 200); };
        b.addEventListener('wind-posa', e => { if (b.style.left === mio) {
            e.preventDefault();
            posa(e.detail);
        } });
        const mo = new MutationObserver(poi), ro = new ResizeObserver(poi);
        mo.observe(D, { childList: true, subtree: true, attributes: true, attributeFilter: ['disabled', 'hidden', 'open'] });
        ro.observe(c);
        D.addEventListener('scroll', poi, true);
        D.addEventListener('transitionend', poi);
        D.addEventListener('close', () => { mo.disconnect(); ro.disconnect(); clearTimeout(t); }, { once: true });
    }
    return { segui };
})();
