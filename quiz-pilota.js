"use strict";
const QuizPilota = (() => {
    const festeggiate = new WeakMap(), memoria = new WeakMap();
    const fatta = (x) => x.picked !== null && !x.daConf;
    function etichetta(x) {
        let e = memoria.get(x);
        if (!e) {
            const s = Stato.prendi('sq-' + x.d.id), n = s && !s.deleted ? s.neuro : undefined;
            e = !s || s.deleted || !s.n ? 'Nuova' : !n ? 'Già vista' : n.due <= ymd(new Date()) ? 'Da ripassare' : n.iv >= 21 ? 'Consolidata' : 'In apprendimento';
            memoria.set(x, e);
        }
        return e;
    }
    function serie(P) {
        let ora = 0, max = 0;
        for (const x of P)
            if (fatta(x)) {
                ora = x.cert === 3 && x.ok ? ora + 1 : 0;
                max = Math.max(max, ora);
            }
        return [ora, max];
    }
    const pillola = (n, nome) => h('span.pillola-serie', { 'data-pilota': '1', role: 'img', 'aria-label': nome + ': ' + n }, h('span.pillola-serie-fiamma'), String(n));
    function disegna(root, s) {
        const app = root.querySelector('.qz-app');
        if (!app)
            return;
        app.querySelectorAll('[data-pilota]').forEach(e => e.remove());
        const nascondi = s.mq === 'esame' && !s.consegnato, [ora, max] = serie(s.P);
        if (s.finito) {
            if (nascondi)
                return;
            const padr = s.P.filter(x => x.caso === 'padronanza').length, giorni = s.P.map(x => x.srs?.iv || 0).filter(Boolean);
            const voci = [['Serie sicura migliore', max], ['Padronanze', padr], ['Giorni al ripasso più lontano', giorni.length ? '+' + Math.round(Math.max(...giorni)) : '—']];
            const c = app.querySelector('.qz-carta');
            c?.classList.add('qz-pilota');
            const tr = h('div.qz-traguardi', { 'data-pilota': '1', role: 'group', 'aria-label': 'Traguardi del quiz' }, ...voci.map(([t, v]) => h('div.qz-traguardo', null, h('b', null, String(v)), h('span', null, String(t)))));
            const liv = c?.querySelector('.qz-livelli');
            if (liv)
                liv.before(tr);
            else
                c?.prepend(tr);
            return;
        }
        const x = s.P[s.cur];
        if (!x)
            return;
        const carta = app.querySelector('.qz-carta');
        carta?.classList.add('qz-pilota');
        if (carta && root.dataset.pilotaCur !== String(s.cur)) {
            root.dataset.pilotaCur = String(s.cur);
            carta.classList.add('qz-entra');
        }
        if (s.mq === 'neuro' && !nascondi)
            app.querySelector('.qz-stat > span')?.append(' ', pillola(ora, 'Serie di risposte sicure e giuste'));
        app.querySelector('.qz-qtesta')?.append(h('span.qz-memoria', { 'data-pilota': '1' }, etichetta(x)));
        if (!fatta(x) || nascondi)
            return;
        if (x.ok) {
            const iv = x.srs ? Math.max(1, Math.round(x.srs.iv)) : 0, t0 = festeggiate.get(x) ?? performance.now(), nuova = performance.now() - t0 < 200;
            festeggiate.set(x, t0);
            const premio = h('div.qz-premio' + (nuova ? '.qz-nuovo' : ''), { 'data-pilota': '1', role: 'status' }, h('b.qz-premio-giorni', null, iv ? '+' + iv + (iv === 1 ? ' giorno' : ' giorni') : 'Giusta'), h('span', null, iv ? 'Prossimo ripasso tra ' + iv + (iv === 1 ? ' giorno' : ' giorni') : 'Senza certezza dichiarata il ripasso non cambia'), ...(x.cert === 3 && ora > 1 ? [pillola(ora, 'Serie sicura')] : []));
            const gb = premio.querySelector('.qz-premio-giorni');
            if (nuova && iv > 1 && gb)
                conta(gb, iv, k => '+' + k + ' giorni');
            app.querySelector('.qz-opz, .qz-fill, .qz-seq, .qz-abb')?.after(premio);
            return;
        }
    }
    return { disegna };
})();
