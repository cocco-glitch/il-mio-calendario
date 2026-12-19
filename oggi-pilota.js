"use strict";
const OggiPilota = (() => {
    function posizione(main) {
        if (ascolta) {
            ascolta = false;
            const pilotaDi = (n) => {
                const q = n instanceof Element;
                if (q && n.querySelector('.carte-area'))
                    void caricaChunk('carte-pilota.js', () => typeof CartePilota < 'u').then(() => CartePilota.aggancia(n), () => undefined);
                else if (q && n.querySelector('.appunto-titolo'))
                    void caricaChunk('appunti-pilota.js', () => typeof AppuntiPilota < 'u').then(() => AppuntiPilota.aggancia(n), () => undefined);
            };
            new MutationObserver(r => r.forEach(m => m.addedNodes.forEach(pilotaDi))).observe(document.body, { childList: true });
            [...document.body.children].forEach(pilotaDi);
        }
        const su = main.querySelector(':scope > .pagina > .btn-testo.indietro, :scope > div > .btn-testo.indietro:first-child');
        if (su)
            document.querySelector('.testata-tit h1')?.before(su);
    }
    function sezioni(main) {
        const seg = main.querySelector('.segmenti.scorre'), crea = seg?.querySelector('.crea-btn'), piu = document.querySelector('.testata-azioni .solo-pc');
        if (!seg || !crea)
            return;
        const riga = h('div.st-riga');
        seg.before(riga);
        riga.append(seg, ...Array.from(seg.querySelectorAll(':scope > .tendina-btn, .seg-azioni > .tendina-btn')));
        seg.querySelector('.seg-azioni')?.remove();
        seg.classList.remove('scorre');
        if (piu)
            piu.replaceWith(crea);
        else
            document.querySelector('.testata-azioni')?.append(crea);
    }
    let ascolta = true;
    return {
        disegna(main) {
            if (!main.isConnected)
                return;
            posizione(main);
            if (UI.scheda === 'studio')
                sezioni(main);
            if (UI.scheda === 'cal' || UI.scheda === 'studio' && vistaStudioBase() === 'piano')
                void caricaChunk('cal-pilota.js', () => typeof CalPilota < 'u').then(() => CalPilota.disegna(main), () => undefined);
            if (UI.scheda === 'studio' && vistaStudioBase() === 'statistiche')
                void caricaChunk('prog-pilota.js', () => typeof ProgPilota < 'u').then(() => ProgPilota.disegna(main), () => undefined);
            if (UI.scheda === 'altro' && /^(studio|calendario)$/.test(UI.altroSez || ''))
                void caricaChunk('set-pilota.js', () => typeof SetPilota < 'u').then(() => SetPilota.disegna(main), () => undefined);
        },
    };
})();
