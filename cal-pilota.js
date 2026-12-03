"use strict";
const CalPilota = (() => {
    let prima = null, fatti = null;
    function calendario(pag) {
        const ora = { v: UI.vista, t: UI.data.getTime() }, corpo = pag.lastElementChild;
        if (prima && prima.v === ora.v && prima.t !== ora.t && corpo)
            corpo.classList.add(ora.t > prima.t ? 'cl-da-dx' : 'cl-da-sx');
        prima = ora;
        if (UI.vista !== 'giorno')
            pag.querySelectorAll('.gr-fascia-col').forEach((c, i) => {
                const ch = Array.from(c.children);
                if (ch.length < 4)
                    return;
                ch.slice(2).forEach(x => x.style.display = 'none');
                c.append(h('button.mese-chip.cl-piu', { 'aria-label': 'Altre ' + (ch.length - 2) + ' voci: apri il giorno', onclick: () => pag.querySelectorAll('.gr-giorno')[i]?.click() }, '+' + (ch.length - 2)));
            });
    }
    function piano(ag) {
        let n = 0;
        ag.querySelectorAll(':scope > .agenda-giorno').forEach(g => {
            g.querySelectorAll('.voce-lista.task').forEach(r => {
                const az = Array.from(r.querySelectorAll(':scope > .btn-testo'));
                if (!az.length)
                    return;
                az.forEach(b => b.hidden = true);
                const t = r.querySelector('.voce-titolo')?.textContent || 'step';
                const m = tendina('⋯', () => az.map(b => ({ testo: b.textContent || '', azione: () => b.click() })), 'Azioni: ' + t);
                m.classList.add('cl-azioni');
                r.append(m);
            });
            const sp = g.querySelectorAll('.spunta'), on = g.querySelectorAll('.spunta.on').length;
            n += on;
            if (sp.length)
                g.querySelector('.agenda-data')?.append(h('span.cl-conto' + (on === sp.length ? '.ok' : ''), null, on === sp.length ? '✓ fatto' : on + '/' + sp.length));
        });
        const p = UI.studioPiano || '';
        if (fatti && fatti.p === p && n > fatti.n)
            Tocco.suono('giusta');
        fatti = { p, n };
    }
    return {
        disegna(main) {
            const pag = main.querySelector(':scope > .pagina.cal');
            if (UI.scheda !== 'cal')
                prima = null;
            if (UI.scheda === 'cal' && pag && !pag.classList.contains('cl-pilota')) {
                pag.classList.add('cl-pilota');
                calendario(pag);
            }
            if (UI.scheda !== 'studio' || UI.studioVista !== 'piano')
                return;
            main.querySelectorAll('.agenda:not(.cl-piano)').forEach(ag => {
                if (!ag.querySelector('.voce-lista.task'))
                    return;
                ag.classList.add('cl-piano');
                piano(ag);
            });
        },
    };
})();
