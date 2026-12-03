"use strict";
const AppuntiPilota = (() => {
    const via = (e) => e?.classList.add('mp-via');
    const gruppo = (cl, eti, x) => h('div.mp-gruppo.sempre.' + cl, { role: 'group', 'aria-label': eti }, ...x);
    let coloriAperti = false;
    function testo(v) {
        const b = v.querySelector('.appunto-barra'), m = b?.querySelector(':scope > .tendina-btn');
        if (!b || !m || b.classList.contains('mp'))
            return;
        b.classList.add('mp');
        const ai = b.querySelector(':scope > .ai'), au = b.querySelector(':scope > [aria-label="Lezione audio"]');
        via(ai);
        via(au);
        m.addEventListener('click', () => {
            const menu = document.querySelector('.tendina-menu');
            if (!menu)
                return;
            menu.prepend(...[['✨  Domande con l’AI', ai], ['🎙  Lezione audio', au]].filter(x => x[1]).map(([t, el]) => h('button', { role: 'menuitem', type: 'button', onclick: (e) => { e.stopPropagation(); menu._chiudi(); el.click(); } }, t)));
            const r = menu.getBoundingClientRect();
            if (r.bottom > innerHeight - 8)
                menu.style.top = Math.max(8, m.getBoundingClientRect().top - r.height - 6) + 'px';
        });
        if (!navigator.webdriver || window.__aiutiAuto)
            setTimeout(() => conAiuti(() => Aiuti.uno('apstrumenti'), true), 700);
    }
    function penna(b) {
        if (b.querySelector('.mp-gruppo'))
            return;
        const figli = Array.from(b.children), sep = figli.filter(x => x.matches('.mano-sep'));
        if (sep.length < 2)
            return;
        const tra = (a, z) => figli.slice(a ? figli.indexOf(a) + 1 : 1, z ? figli.indexOf(z) : figli.length);
        const att = tra(null, sep[0]), opz = att.find(x => /^Penna:/.test(x.getAttribute('aria-label') || ''));
        const col = tra(sep[0], sep[1]), extra = sep.length > 2 ? tra(sep[2], null) : [];
        const storia = figli.filter(x => /^(Annulla|Ripeti)$/.test(x.getAttribute('aria-label') || ''));
        const pen = att.find(x => x.getAttribute('aria-label') === 'Penna');
        if (opz && pen) {
            via(opz);
            pen.title = pen.ariaLabel = 'Penna (tocca di nuovo per tipo e spessore)';
            pen.addEventListener('click', e => { if (pen.classList.contains('attivo')) {
                e.stopImmediatePropagation();
                opz.click();
            } }, true);
        }
        extra.filter(x => x.getAttribute('aria-label') === 'Lezione audio').forEach(via);
        const tinta = col.find(x => x.matches('.attivo'))?.style.background || col[0].style.background;
        const pan = gruppo('mp-colori', 'Colori', col);
        pan.classList.remove('sempre');
        pan.hidden = !coloriAperti;
        pan.addEventListener('click', () => { coloriAperti = false; }, true);
        const cerchio = h('button.mp-colore.sempre', { type: 'button', title: 'Colori', 'aria-label': 'Colori', 'aria-expanded': String(coloriAperti), style: { background: tinta },
            onclick: () => { coloriAperti = pan.hidden; pan.hidden = !coloriAperti; cerchio.setAttribute('aria-expanded', String(coloriAperti)); } });
        sep.forEach(x => x.remove());
        b.insertBefore(gruppo('mp-attrezzi', 'Strumenti', att.filter(x => x !== opz)), b.children[1] || null);
        b.children[1].after(cerchio, pan, gruppo('mp-storia', 'Annulla e ripeti', storia));
        if (extra.length)
            b.append(gruppo('mp-extra', 'Strumenti dell’appunto', extra));
        b.classList.add('mp');
    }
    return {
        aggancia(v) {
            const tutto = () => { testo(v); v.querySelectorAll('.mano-barra').forEach(penna); };
            tutto();
            new MutationObserver(tutto).observe(v, { childList: true, subtree: true });
        },
    };
})();
