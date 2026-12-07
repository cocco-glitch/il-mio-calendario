"use strict";
const OggiPilota = (() => {
    const aperte = new Set();
    const chiave = (t) => t.replace(/\s*\(\d+\)$/, '').trim();
    function riepilogo() {
        const es = esamiNoti().filter(e => giorniA(e.data) >= 0).sort((a, b) => a.data < b.data ? -1 : 1)[0];
        const rip = CodaRipasso.dovuti().reduce((t, e) => t + e.n, 0);
        const voci = Studio.vociDelGiorno(oggi()).filter(x => !x.v.speciale), fatte = voci.filter(x => Studio.stepFatto(x.v.k, x.p)).length;
        const tessera = (cifra, eti, f, pieno = 0) => h('button.og-tessera', { type: 'button', onclick: f }, h('b', null, cifra), h('span', null, eti), pieno ? h('i.og-barra', { style: { '--og': Math.round(pieno * 100) + '%' } }) : null);
        const studio = (v) => () => { UI.studioVista = v || UI.studioVista; UI.studioSub = null; vai('studio'); };
        return h('div.og-riepilogo', { role: 'group', 'aria-label': 'Riepilogo di oggi' }, es ? tessera(giorniA(es.data) === 0 ? 'Oggi' : giorniA(es.data) + ' gg', 'all’esame', studio('esami')) : tessera('—', 'nessun esame', studio('esami')), tessera(rip ? String(rip) : '✓', rip === 1 ? 'ripasso' : rip ? 'ripassi' : 'ripassi in pari', () => piega('.ripassa', true)), voci.length ? tessera(fatte + '/' + voci.length, 'step di oggi', studio(null), fatte / voci.length) : tessera('—', Studio.pkPiani().length ? 'niente oggi' : 'nessun piano', studio(null)));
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
            addEventListener('popstate', () => { if (pilotaOn() && !history.state?.imcPos)
                document.querySelector('.testata .indietro')?.click(); });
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
        const sotto = !!document.querySelector('.testata .indietro'), segnata = history.state?.imcPos;
        if (sotto && !segnata)
            history.pushState({ imcPos: 1 }, '');
        else if (!sotto && segnata)
            history.back();
    }
    function sezioni(main) {
        const seg = main.querySelector('.segmenti.scorre'), crea = seg?.querySelector('.crea-btn'), piu = document.querySelector('.testata-azioni .solo-pc');
        if (!seg || !crea || !piu)
            return;
        const riga = h('div.st-riga');
        seg.before(riga);
        riga.append(seg, ...Array.from(seg.querySelectorAll(':scope > .tendina-btn, .seg-azioni > .tendina-btn')));
        seg.querySelector('.seg-azioni')?.remove();
        seg.classList.remove('scorre');
        piu.replaceWith(crea);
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
