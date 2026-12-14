"use strict";
const OggiPilota = (() => {
    const aperte = new Set();
    const chiave = (t) => t.replace(/\s*\(\d+\)$/, '').trim();
    function riepilogo() {
        const es = esamiNoti().filter(e => giorniA(e.data) >= 0).sort((a, b) => a.data < b.data ? -1 : 1)[0];
        const rip = CodaRipasso.dovuti().reduce((t, e) => t + e.n, 0);
        const voci = Studio.vociDelGiorno(oggi()).filter(x => !x.v.speciale), fatte = voci.filter(x => Studio.stepFatto(x.v.k, x.p)).length;
        const tessera = (cifra, eti, f, pieno = 0) => h('button.og-tessera', { type: 'button', onclick: f }, h('b', null, cifra), h('span', null, eti), pieno ? h('i.og-barra', { style: { '--og': Math.round(pieno * 100) + '%' } }) : null);
        const studio = (v) => () => vaiStudio(v);
        const rg = righello();
        return h('div.og-riepilogo', { role: 'group', 'aria-label': 'Riepilogo di oggi' }, rg, es ? tessera(giorniA(es.data) === 0 ? 'Oggi' : giorniA(es.data) + ' gg', 'all’esame', studio('esami')) : tessera('—', 'nessun esame', studio('esami')), tessera(rip ? String(rip) : '✓', rip === 1 ? 'ripasso' : rip ? 'ripassi' : 'ripassi in pari', () => piega('.ripassa', true)), voci.length ? tessera(fatte + '/' + voci.length, 'step di oggi', studio('piano'), fatte / voci.length) : tessera('—', Studio.pkPiani().length ? 'niente oggi' : 'nessun piano', studio('piano')));
    }
    function righello() {
        const oggiK = ymd(oggi()), estremi = (q) => q.giorni.map(g => g.data).filter(Boolean).sort();
        const p = Studio.pianiAttivi().filter(q => { const e = estremi(q); return e.length > 1 && e[e.length - 1] >= oggiK; })
            .sort((a, b) => { const x = estremi(a), y = estremi(b); return x[x.length - 1] < y[y.length - 1] ? -1 : 1; })[0];
        if (!p)
            return null;
        const date = estremi(p);
        const passi = p.giorni.flatMap(g => g.voci.filter(v => !v.speciale));
        if (!passi.length)
            return null;
        const n = Math.min(7, passi.length), fatti = passi.map(v => Studio.stepFatto(v.k, p));
        const celle = Array.from({ length: n }, (_, i) => {
            const a = Math.floor(i * passi.length / n), b = Math.floor((i + 1) * passi.length / n);
            const f = fatti.slice(a, b);
            return f.filter(Boolean).length / Math.max(1, f.length);
        });
        const t0 = new Date(date[0]).getTime(), t1 = new Date(date[date.length - 1]).getTime(), gg = Math.round((t1 - t0) / 864e5) + 1;
        const fr = Math.max(0, Math.min(1, (oggi().getTime() - t0) / Math.max(1, t1 - t0)));
        const tacche = Math.min(29, gg), tot = fatti.filter(Boolean).length;
        return h('div.righello', { role: 'img', 'aria-label': 'Piano «' + (p.titolo || 'di studio') + '»: ' + tot + ' step fatti su ' + passi.length + '; oggi al ' + Math.round(fr * 100) + '% del tempo del piano' }, h('div.righello-passi', null, ...celle.map(c => h('i', { style: { '--p': c.toFixed(3) } }))), h('div.righello-tacche', null, ...Array.from({ length: tacche }, (_, i) => h(i % 7 === 0 ? 's.lunga' : 's'))), h('span.righello-oggi', { style: { '--oggi': (fr * 100).toFixed(1) + '%' } }));
    }
    function piega(sel, apri) {
        const d = document.querySelector(sel)?.closest('details');
        if (d) {
            d.open = apri;
            d.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
        }
    }
    function posizione(main) {
        if (ascolta) {
            ascolta = false;
            const pilotaDi = (n) => {
                const q = pilotaOn() && n.querySelector;
                if (q && n.querySelector('.carte-area'))
                    void caricaChunk('carte-pilota.js', () => typeof CartePilota < 'u').then(() => CartePilota.aggancia(n));
                else if (q && n.querySelector('.appunto-titolo'))
                    void caricaChunk('appunti-pilota.js', () => typeof AppuntiPilota < 'u').then(() => AppuntiPilota.aggancia(n));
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
            posizione(main);
            if (UI.scheda === 'studio')
                sezioni(main);
            if (UI.scheda === 'cal' || UI.scheda === 'studio' && UI.studioVista === 'piano')
                void caricaChunk('cal-pilota.js', () => typeof CalPilota < 'u').then(() => CalPilota.disegna(main));
            if (UI.scheda === 'studio' && UI.studioVista === 'statistiche')
                void caricaChunk('prog-pilota.js', () => typeof ProgPilota < 'u').then(() => ProgPilota.disegna(main));
            if (UI.scheda === 'altro' && /^(studio|calendario)$/.test(UI.altroSez || ''))
                void caricaChunk('set-pilota.js', () => typeof SetPilota < 'u').then(() => SetPilota.disegna(main));
            if (UI.scheda !== 'oggi')
                return;
            const pag = main.querySelector(':scope > .pagina');
            if (!pag || pag.classList.contains('og-pilota'))
                return;
            pag.classList.add('og-pilota');
            if (!pag.querySelector('.studia-ora'))
                return;
            const testa = pag.querySelector('.oggi-esami') || pag.querySelector('.oggi-testa');
            testa?.after(riepilogo());
            let n = 0;
            pag.querySelectorAll(':scope > section.card').forEach(c => {
                if (c.classList.contains('adesso') || c.querySelector('.studia-ora'))
                    return;
                const tit = c.querySelector(':scope > h2.card-titolo'), t = tit?.textContent || '';
                if (!t)
                    return;
                const k = chiave(t), d = h('details.og-piega', { open: aperte.has(k), ontoggle: () => { d.open ? aperte.add(k) : aperte.delete(k); } }, h('summary', null, h('span', null, t), icona('dx', 18)));
                tit.remove();
                c.replaceWith(d);
                d.append(c);
                n++;
            });
            if (n)
                pag.dataset.piegati = String(n);
        },
    };
})();
