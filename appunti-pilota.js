"use strict";
const AppuntiPilota = (() => {
    const via = (e) => e?.classList.add('mp-via');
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
    return {
        aggancia(v) {
            const tutto = () => testo(v);
            tutto();
            new MutationObserver(tutto).observe(v, { childList: true, subtree: true });
        },
    };
})();
