"use strict";
const ProgPilota = (() => {
    const aperte = new Set();
    function serie() {
        let d = oggi(), n = 0;
        if (!minutiStudio(d, d))
            d = piuGiorni(d, -1);
        while (n < 400 && minutiStudio(d, d) > 0) {
            n++;
            d = piuGiorni(d, -1);
        }
        return n;
    }
    function riepilogo(pag) {
        const g = oggi(), sett = minutiStudio(piuGiorni(g, -6), g), prima = minutiStudio(piuGiorni(g, -13), piuGiorni(g, -7));
        const tutte = tutteLeSchede(), fatte = tutte.filter(x => Studio.fatta(x.s.id)).length, s = serie();
        const vai = (sel) => () => pag.querySelector(sel)?.scrollIntoView({ block: 'start', behavior: 'smooth' });
        const tessera = (cifra, eti, sel, pieno = 0) => h('button.og-tessera', { type: 'button', onclick: vai(sel) }, h('b', null, cifra), h('span', null, eti), pieno ? h('i.og-barra', { style: { '--og': Math.round(Math.min(1, pieno) * 100) + '%' } }) : null);
        return h('div.og-riepilogo.pr-riepilogo', { role: 'group', 'aria-label': 'Riepilogo dei progressi' }, tessera(String(s), s === 1 ? 'giorno di fila' : 'giorni di fila', '.pr-tempo'), tessera(prima ? (sett >= prima ? '↑ ' : '↓ ') + Math.abs(Math.round((sett - prima) * 100 / prima)) + '%' : '—', prima ? 'sui 7 giorni prima' : 'nessun dato dei 7 giorni prima', '.pr-tempo'), tessera(fatte + '/' + tutte.length, 'schede fatte', '.pr-materia', tutte.length ? fatte / tutte.length : 0));
    }
    return {
        disegna(main) {
            const pag = main.querySelector(':scope > .pagina'), box = pag?.querySelector(':scope > div:last-child');
            if (!pag || !box || pag.classList.contains('pr-pilota'))
                return;
            pag.classList.add('pr-pilota');
            const tempo = box.querySelector(':scope > section.card');
            tempo?.classList.add('pr-tempo');
            const gr = tempo?.querySelector('.grafico');
            if (gr) {
                gr.lastElementChild?.classList.add('pr-oggi');
                if (!Stato.tutti('sessione').length)
                    gr.style.display = 'none';
            }
            box.before(riepilogo(pag));
            let n = 0;
            box.querySelectorAll(':scope > section.card').forEach(c => {
                const tit = c.querySelector(':scope > h2.card-titolo'), t = tit?.textContent?.trim() || '';
                if (c === tempo || !t)
                    return;
                if (tit.style.getPropertyValue('--c')) {
                    c.classList.add('pr-materia');
                    return;
                }
                const d = h('details.og-piega.pr-piega', { open: aperte.has(t), ontoggle: () => { d.open ? aperte.add(t) : aperte.delete(t); } }, h('summary', null, h('span', null, t), icona('dx', 18)));
                tit.remove();
                c.replaceWith(d);
                d.append(c);
                n++;
            });
            pag.dataset.piegati = String(n);
        },
    };
})();
