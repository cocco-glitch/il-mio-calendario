"use strict";
const CartePilota = (() => {
    function giorni(t) {
        const n = parseInt(t, 10);
        if (!n)
            return [t, 0];
        return /g$/.test(t) ? ['+' + n + (n === 1 ? ' giorno' : ' giorni'), n] : ['+' + t, /anno/.test(t) ? 365 : n * 30];
    }
    function aggancia(v) {
        const area = v.querySelector('.carte-area'), cont = v.querySelector('.carte-contatore');
        if (!area || !cont || v.classList.contains('cp-pilota'))
            return;
        v.classList.add('cp-pilota');
        const barra = h('i.cp-barra'), hud = h('span.cp-serie', { role: 'img', hidden: true });
        v.querySelector('.visore-testa')?.after(barra);
        cont.before(hud);
        const visti = new WeakSet();
        let ora = 0, prima = 0, max = 0, lontano = 0, premio = '';
        const serie = () => { hud.hidden = ora < 2; hud.textContent = String(ora); hud.setAttribute('aria-label', 'Serie di carte ricordate: ' + ora); };
        const pill = (testo) => h('div.cp-premio', { role: 'status' }, h('b', null, testo), ora > 1 ? h('span', null, 'serie ' + ora) : null);
        function segna(ok, t = '') {
            prima = ora;
            ora = ok ? ora + 1 : 0;
            max = Math.max(max, ora);
            const [p, gg] = ok && t ? giorni(t) : ['', 0];
            premio = p;
            lontano = Math.max(lontano, gg);
            serie();
            Tocco.suono(ok ? 'giusta' : 'sbagliata');
        }
        area.addEventListener('click', e => {
            const b = e.target.closest('button');
            if (!b || b.disabled)
                return;
            const g = /voto-(\d)/.exec(b.className);
            if (g)
                segna(+g[1] >= 3, b.querySelector('small')?.textContent || '');
            else if (b.textContent === 'Era giusta') {
                ora = prima + 1;
                max = Math.max(max, ora);
                serie();
            }
        }, true);
        area.addEventListener('pointerup', e => {
            const c = e.target.closest('.carta.girata'), dx = parseFloat(/translateX\((-?[\d.]+)/.exec(c?.style.transform || '')?.[1] || '0');
            if (Math.abs(dx) > 90)
                segna(dx > 0, dx > 0 ? area.querySelector('.voto-3 small')?.textContent || '' : '');
        }, true);
        const risposte = new WeakSet();
        const subito = (ok) => {
            const c = area.querySelector('.carta');
            if (!c || risposte.has(c))
                return;
            risposte.add(c);
            segna(ok);
            if (ok)
                area.querySelector(':scope > .bottoni')?.before(pill('Giusta'));
            premio = '';
        };
        area.addEventListener('click', e => { const o = e.target.closest('.carte-opzioni .opzione'); if (o && o.closest('.carte-opzioni').querySelector('.giusta'))
            subito(!o.classList.contains('sbagliata')); });
        area.addEventListener('submit', () => { const c = area.querySelector('.carte-campo'); if (c?.matches('.giusta, .sbagliata'))
            subito(c.classList.contains('giusta')); });
        function dopo() {
            const [i, n] = (cont.textContent || '0/1').split('/').map(Number), fine = area.querySelector('.carte-fine');
            barra.style.setProperty('--cp', Math.round((fine ? 1 : (i - 1) / (n || 1)) * 100) + '%');
            if (fine && !visti.has(fine)) {
                visti.add(fine);
                const voci = [['Serie migliore', String(max)], ['Ripasso più lontano', lontano ? '+' + lontano + ' g' : '—']];
                fine.prepend(h('div.cp-traguardi', { role: 'group', 'aria-label': 'Traguardi del ripasso' }, ...voci.map(([t, x]) => h('div.cp-traguardo', null, h('b', null, x), h('span', null, t)))));
                Tocco.suono('traguardo');
                return;
            }
            const carta = area.querySelector('.carta');
            if (!carta || visti.has(carta))
                return;
            visti.add(carta);
            carta.classList.add('cp-entra');
            if (premio) {
                area.querySelector('.carta-mazzo')?.before(pill(premio));
                premio = '';
            }
        }
        new MutationObserver(dopo).observe(area, { childList: true });
        dopo();
    }
    return { aggancia };
})();
