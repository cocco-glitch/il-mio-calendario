"use strict";
const Suoni = (() => {
    const NOTE = {
        nav: [[740, 0, 0.05]],
        giusta: [[660, 0, 0.09], [990, 0.075, 0.16]],
        sbagliata: [[330, 0, 0.12], [262, 0.1, 0.2]],
        traguardo: [[523, 0, 0.1], [659, 0.09, 0.1], [784, 0.18, 0.1], [1047, 0.27, 0.3]],
    };
    const GRUPPO = { nav: 'nav', giusta: 'quiz', sbagliata: 'quiz', traguardo: 'traguardi' };
    const PREDEF = { nav: 0.3, quiz: 0.5, traguardi: 0.6 };
    const ultimo = {};
    function volume(g) { const v = (imp().volumi || {})[g]; return typeof v === 'number' ? v : PREDEF[g]; }
    function suona(cat, prova = false) {
        if (!prova && !Tocco.attivo())
            return;
        const adesso = performance.now();
        if ((ultimo[cat] || 0) > adesso - 120)
            return;
        ultimo[cat] = adesso;
        const c = Tocco.contesto(), v = volume(GRUPPO[cat]);
        if (!c || v <= 0)
            return;
        if (c.state === 'suspended')
            c.resume().catch(() => { });
        try {
            const t0 = c.currentTime + 0.01, uscita = c.createGain();
            uscita.gain.value = v * 0.22;
            uscita.connect(c.destination);
            for (const [f, ini, dur] of NOTE[cat]) {
                const o = c.createOscillator(), g = c.createGain();
                o.type = cat === 'sbagliata' ? 'triangle' : 'sine';
                o.frequency.setValueAtTime(f, t0 + ini);
                g.gain.setValueAtTime(0.0001, t0 + ini);
                g.gain.exponentialRampToValueAtTime(1, t0 + ini + 0.012);
                g.gain.exponentialRampToValueAtTime(0.0001, t0 + ini + dur);
                o.connect(g);
                g.connect(uscita);
                o.start(t0 + ini);
                o.stop(t0 + ini + dur + 0.02);
            }
        }
        catch (_) { }
    }
    function foglioVolumi(salva) {
        const i = imp();
        const cursore = (etichetta, valore, cambia, prova) => riga(etichetta, h('input', { type: 'range', min: '0', max: '1', step: '0.05', value: String(valore), 'aria-label': 'Volume: ' + etichetta,
            onchange: (e) => { cambia(+e.target.value); prova(); } }), h('button.btn.neutro.piccolo', { type: 'button', 'aria-label': 'Prova: ' + etichetta, onclick: prova }, 'Prova'));
        const volumi = (g, n) => salva({ volumi: { ...(imp().volumi || {}), [g]: n } });
        foglio({
            titolo: 'Volume e prova',
            corpo: h('div', null, cursore('Tocco', typeof i.volumeTap === 'number' ? i.volumeTap : 0.35, n => salva({ volumeTap: n }), () => Tocco.clic(1)), cursore('Pannelli', volume('nav'), n => volumi('nav', n), () => suona('nav', true)), cursore('Quiz', volume('quiz'), n => volumi('quiz', n), () => { suona('giusta', true); setTimeout(() => suona('sbagliata', true), 420); }), cursore('Fine quiz', volume('traguardi'), n => volumi('traguardi', n), () => suona('traguardo', true)), h('p.tenue.piccolo', null, 'Volume a zero spegne solo quel tipo. Per spegnere tutto usa «Suoni» nella scheda.')),
        });
    }
    return { suona, foglioVolumi };
})();
