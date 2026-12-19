"use strict";
const Suoni = (() => {
    const GRUPPO = { nav: 'nav', rimbalzo: 'nav', giusta: 'quiz', sbagliata: 'quiz', traguardo: 'traguardi' };
    const PREDEF = { nav: 0.3, quiz: 0.5, traguardi: 0.6 };
    const LIVELLO = { nav: 0.28, rimbalzo: 0.42, giusta: 0.49, sbagliata: 0.35, traguardo: 0.61 };
    const ultimo = {};
    function tratto([c, d], t, dur, f, f2, q, grana, vol = 1) {
        const n = Math.ceil(c.sampleRate * dur), b = c.createBuffer(1, n, c.sampleRate), x = b.getChannelData(0), passo = Math.round(c.sampleRate * 0.004);
        let g = 1, meta = 1;
        for (let i = 0; i < n; i++) {
            if (i % passo === 0)
                meta = 1 - grana * Math.random();
            g += (meta - g) * 0.02;
            x[i] = (Math.random() * 2 - 1) * g * Math.min(1, i / n / 0.15) * Math.min(1, (1 - i / n) / 0.35);
        }
        const s = c.createBufferSource(), fl = c.createBiquadFilter(), v = c.createGain();
        s.buffer = b;
        fl.type = f2 ? 'bandpass' : 'lowpass';
        fl.Q.value = q;
        v.gain.value = vol;
        fl.frequency.setValueAtTime(f, t);
        if (f2)
            fl.frequency.exponentialRampToValueAtTime(f2, t + dur);
        s.connect(fl);
        fl.connect(v);
        v.connect(d);
        s.start(t);
    }
    function nota([c, d], f, t, dur, vol, tipo = 'triangle', att = 0.004, f2 = 0) {
        const o = c.createOscillator(), g = c.createGain();
        o.type = tipo;
        o.frequency.setValueAtTime(f, t);
        if (f2)
            o.frequency.exponentialRampToValueAtTime(f2, t + dur);
        g.gain.setValueAtTime(0.0001, t);
        g.gain.exponentialRampToValueAtTime(vol, t + att);
        g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
        o.connect(g);
        g.connect(d);
        o.start(t);
        o.stop(t + dur + 0.02);
    }
    const SUONO = {
        rimbalzo: (u, t) => { nota(u, 470, t, .12, .8, 'sine', .004, 185); nota(u, 550, t + .055, .14, .44, 'sine', .006, 880); },
        nav: (u, t) => tratto(u, t, 0.12, 1100, 2900, 0.8, 0.5),
        giusta: (u, t) => { tratto(u, t, 0.045, 2600, 3600, 1.3, 0.6); tratto(u, t + 0.06, 0.11, 3000, 5200, 1.3, 0.6, 0.85); nota(u, 784, t + 0.05, 0.14, 0.3); nota(u, 1175, t + 0.12, 0.24, 0.28); },
        sbagliata: (u, t) => { tratto(u, t, 0.07, 900, 0, 0.7, 0.8); tratto(u, t + 0.09, 0.08, 780, 0, 0.7, 0.8, 0.85); nota(u, 262, t + 0.02, 0.24, 0.4, 'sine', 0.012, 220); },
        traguardo: (u, t) => { tratto(u, t, 0.24, 700, 3600, 0.7, 0.4, 0.8); [523, 659, 784].forEach((f, i) => nota(u, f, t + 0.14 + i * 0.08, 0.2, 0.26)); nota(u, 1047, t + 0.38, 0.5, 0.28); },
    };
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
            const uscita = c.createGain();
            uscita.gain.value = v * LIVELLO[cat];
            uscita.connect(c.destination);
            SUONO[cat]([c, uscita], c.currentTime + 0.01);
        }
        catch (_) { }
    }
    function foglioVoce(salva, ...testa) {
        const i = imp();
        const cursore = (etichetta, valore, cambia, prova) => riga(etichetta, h('input', { type: 'range', min: '0', max: '1', step: '0.05', value: String(valore), 'aria-label': 'Volume: ' + etichetta,
            onchange: (e) => { cambia(+e.target.value); prova(); } }), h('button.btn.neutro.piccolo', { type: 'button', 'aria-label': 'Prova: ' + etichetta, onclick: prova }, 'Prova'));
        const volumi = (g, n) => salva({ volumi: { ...(imp().volumi || {}), [g]: n } });
        foglio({
            titolo: 'Suoni e voce', allaChiusura: () => disegna(),
            corpo: h('div', null, ...testa, h('div.gruppo-titolo', null, 'Volume'), cursore('Tocco', typeof i.volumeTap === 'number' ? i.volumeTap : 0.35, n => salva({ volumeTap: n }), () => Tocco.clic(1)), cursore('Pannelli', volume('nav'), n => volumi('nav', n), () => suona('nav', true)), cursore('Quiz', volume('quiz'), n => volumi('quiz', n), () => { suona('giusta', true); setTimeout(() => suona('sbagliata', true), 420); }), cursore('Fine quiz', volume('traguardi'), n => volumi('traguardi', n), () => suona('traguardo', true)), h('p.tenue.piccolo', null, 'Volume a zero spegne solo quel tipo. Su iPhone il suono parte al primo tocco.')),
        });
    }
    return { suona, foglioVoce };
})();
