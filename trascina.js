"use strict";
const Trascina = (() => {
    let g = null, radice = null, ctx = null, X = 0, Y = 0;
    let angolo;
    function sotto() {
        if (g.appena && Math.hypot(X - g.appena.x, Y - g.appena.y) < 14)
            return null;
        g.appena = undefined;
        return document.elementFromPoint(X, Y)?.closest('.pagina.bib [data-dest]') || null;
    }
    function scorre() { let e = document.querySelector('.pagina.bib'); while (e && !(e.scrollHeight > e.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(e).overflowY)))
        e = e.parentElement; return e; }
    const quiVista = () => document.querySelector('.bib-centro')?.dataset.qui;
    const nellaPagina = () => { const e = document.elementFromPoint(X, Y); return !!e && !e.closest('.bib-barra') && !!document.querySelector('.pagina.bib')?.parentElement?.contains(e); };
    const pulisci = () => document.querySelectorAll('.bc-sopra, .bc-no').forEach(x => { x.classList.remove('bc-sopra', 'bc-no'); x.getAnimations?.({ subtree: true }).forEach(a => a.cancel()); });
    function lascia() {
        if (!g)
            return;
        const { el, copia, fant, t, apre, raf } = g;
        g = null;
        clearTimeout(t);
        clearTimeout(apre);
        cancelAnimationFrame(raf);
        pulisci();
        el.classList.remove('premendo', 'bc-su');
        fant?.remove();
        if (copia?.isConnected)
            copia.replaceWith(el);
        else if (copia)
            el.remove();
        if (copia)
            angolo.remove();
        document.querySelectorAll('.bc-via').forEach(x => x.classList.remove('bc-via'));
    }
    function solleva() {
        const e = g.el, f = g.fant = h('div.bc-fant', { 'aria-hidden': 'true' }, h('div', null, e.querySelector('.bib-icona, .bc-fig')?.cloneNode(true), h('span', null, e.querySelector('.bib-tit')?.textContent || '')));
        g.stato = 'mosso';
        e.classList.remove('premendo', 'bc-su');
        const c = g.copia = e.cloneNode(true);
        c.classList.add('bc-via');
        e.replaceWith(c);
        (angolo || (angolo = h('div.bc-angolo', { 'aria-hidden': 'true' }))).replaceChildren(e);
        document.body.append(angolo, f);
        segui();
        const basso = document.querySelector('.tabbar')?.getBoundingClientRect(), fondo = basso && basso.top > innerHeight / 2 ? basso.top : innerHeight;
        const giro = () => { const v = Y < 80 ? -9 : Y > fondo - 60 ? 9 : 0; if (!g)
            return; if (v) {
            scorre()?.scrollBy(0, v);
            segui();
        } g.raf = requestAnimationFrame(giro); };
        giro();
    }
    function segui() {
        const f = g.fant;
        f.style.transform = 'translate(' + Math.max(6, Math.min(X - 30, innerWidth - f.offsetWidth - 6)) + 'px,' + (Y - f.offsetHeight - 14) + 'px)';
        const b = sotto(), d = b?.dataset.dest;
        if (b === g.su)
            return;
        pulisci();
        clearTimeout(g.apre);
        g.su = b;
        if (!b || d === quiVista())
            return;
        if (!Cartelle.puo(g.id, d)) {
            b.classList.add('bc-no');
            return;
        }
        b.classList.add('bc-sopra');
        if (muovi())
            b.animate([{ transform: 'scaleX(0)' }, { transform: 'none' }], { duration: 750, pseudoElement: '::after' });
        g.apre = window.setTimeout(() => { if (g?.su !== b)
            return; g.su = undefined; g.appena = { x: X, y: Y }; ctx().vai(d); document.querySelector('.pagina.bib [data-ogg="' + CSS.escape(g.id) + '"]')?.classList.add('bc-via'); }, 750);
    }
    function giu(e) {
        const t = e.target, el = t.closest('[data-ogg]');
        if (g || !el || e.button > 0 || t.closest('input'))
            return;
        e.stopPropagation();
        X = e.clientX;
        Y = e.clientY;
        el.classList.add('premendo');
        g = { id: el.dataset.ogg, el, p: e.pointerId, x: X, y: Y, stato: 'giu', apre: 0, raf: 0, t: window.setTimeout(() => { if (!g)
                return; g.stato = 'pronto'; el.classList.remove('premendo'); el.classList.add('bc-su'); Tocco.clic(1.2); }, 450) };
    }
    const muove = (e) => {
        if (!g || e.pointerId !== g.p)
            return;
        X = e.clientX;
        Y = e.clientY;
        const d = Math.hypot(X - g.x, Y - g.y);
        if (g.stato === 'giu') {
            if (d > 10)
                lascia();
            return;
        }
        if (g.stato === 'pronto' && d > 8)
            solleva();
        else if (g.stato === 'mosso')
            segui();
    };
    function su(e) {
        if (!g || e.pointerId !== g.p)
            return;
        const { stato, id, el, fant } = g;
        if (stato === 'giu') {
            lascia();
            return;
        }
        if (stato === 'pronto') {
            lascia();
            (el.matches('.ha-lungo') ? el : el.querySelector('.ha-lungo') || el).dispatchEvent(new MouseEvent('contextmenu', { cancelable: true }));
            return;
        }
        X = e.clientX;
        Y = e.clientY;
        const c = ctx(), b = sotto(), d = b ? b.dataset.dest : nellaPagina() ? quiVista() : undefined, r = b?.getBoundingClientRect(), ok = d != null && Cartelle.puo(id, d) && Cartelle.di(id) !== d;
        lungoAppena = performance.now();
        lascia();
        if (!ok || d == null)
            return;
        if (r && fant && muovi()) {
            document.body.append(fant);
            fant.animate([{ opacity: 1 }, { transform: 'translate(' + r.left + 'px,' + r.top + 'px) scale(.35)', opacity: .2 }], { duration: 200, easing: 'ease-in' }).onfinish = () => fant.remove();
        }
        void CartelleViste.fai([id], d, c);
    }
    const ferma = (e) => { if (g && g.stato !== 'giu' && e.cancelable)
        e.preventDefault();
    else if (!g && !radice?.isConnected)
        spegni(); };
    const menu = (e) => { if (g && e.isTrusted) {
        e.preventDefault();
        e.stopPropagation();
    } };
    const esc = (e) => { if (g && e.key === 'Escape') {
        e.preventDefault();
        e.stopPropagation();
        lascia();
    } }, annulla = (e) => { if (g?.p === e.pointerId)
        lascia(); };
    const eventi = [['pointerdown', giu, { capture: true }], ['pointermove', muove, {}], ['pointerup', su, {}], ['pointercancel', annulla, {}], ['touchmove', ferma, { passive: false }], ['contextmenu', menu, { capture: true }], ['keydown', esc, { capture: true }]];
    function spegni() { lascia(); for (const [n, f, o] of eventi)
        document.removeEventListener(n, f, o); radice = null; }
    function monta(el, c) { if (!radice)
        for (const [n, f, o] of eventi)
            document.addEventListener(n, f, o); radice = el; ctx = c; }
    return { monta, get attivo() { return !!g; } };
})();
