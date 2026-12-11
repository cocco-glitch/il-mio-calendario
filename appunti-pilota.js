"use strict";
const AppuntiPilota = (() => {
    function testo(v) {
        const b = v.querySelector('.appunto-barra');
        if (!b || b.classList.contains('mp'))
            return;
        b.classList.add('mp');
    }
    return {
        aggancia(v) {
            const tutto = () => testo(v);
            tutto();
            new MutationObserver(tutto).observe(v, { childList: true, subtree: true });
        },
    };
})();
