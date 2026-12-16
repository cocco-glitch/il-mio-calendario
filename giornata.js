"use strict";
const PreparaGiornata = (() => {
    const GG = ['dom', 'lun', 'mar', 'mer', 'gio', 'ven', 'sab'];
    const nomeG = (d) => d ? GG[new Date(d + 'T12:00:00').getDay()] + ' ' + +d.slice(8, 10) + '/' + d.slice(5, 7) : 'Senza data';
    async function apri(pianoId, quando) {
        await caricaStrumentiQuiz();
        const p = Studio.pkPiani().find(x => x.id === pianoId);
        if (!p) {
            avviso('Piano non trovato.');
            return;
        }
        const lista = PianificazioneQuiz.daPianoAI(p, (v, g) => Studio.dataVoce(v, g, p.id)).filter(u => u.micro.pagine0 || u.micro.fileId || u.primaData);
        const lavori = (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(l => l.specifica.pianoId === p.id && l.sorgente.tipo !== 'qcreato');
        const pronte = (id) => { const l = lavori.find(x => x.specifica.microstep === id); return l ? CodaQuiz.valideDi(l.risultati || [], l.revisioni || []) : -1; };
        const oggi = ymd(new Date()), domani = ymd(piuGiorni(new Date(), 1)), giorni = new Map();
        for (const u of lista) {
            const d = u.primaData || '';
            giorni.set(d, [...(giorni.get(d) || []), u]);
        }
        const date = [...giorni.keys()], prima = quando ? (quando === 'oggi' ? oggi : domani) : date.find(d => d >= oggi && giorni.get(d).some(u => pronte(u.micro.id) < 0)) || '';
        const carte = h('input', { type: 'checkbox', checked: true, 'data-carte': '' });
        const intensita = h('select', { 'aria-label': 'Quante domande' }, h('option', { value: '1' }, 'Poche domande'), h('option', { value: '2', selected: true }, 'Domande: normale'), h('option', { value: '3' }, 'Tante domande'));
        const riepilogo = h('p.gg-riep', { role: 'status', 'aria-live': 'polite' }), genera = h('button.btn', { type: 'button' }, 'Genera');
        const tutte = () => [...elenco.querySelectorAll('input[data-uid]')];
        function sinc() {
            elenco.querySelectorAll('[data-giorno]').forEach(g => {
                const f = [...g.querySelectorAll('input[data-uid]')], n = f.filter(x => x.checked).length, c = g.querySelector('input[data-tutto]');
                c.checked = n === f.length;
                c.indeterminate = n > 0 && n < f.length;
            });
            const sc = tutte().filter(x => x.checked).map(x => x.dataset.uid), nuove = sc.filter(id => pronte(id) < 0), giaP = sc.length - nuove.length;
            const q = nuove.length ? PianificazioneQuiz.calcola({ modalita: 'auto', massimoTotale: 200, intensita: Number(intensita.value), microstep: nuove.map(id => lista.find(u => u.micro.id === id).micro) }).totale : 0;
            riepilogo.textContent = sc.length ? sc.length + (sc.length === 1 ? ' argomento' : ' argomenti') + (q ? ' · circa ' + q + ' domande' + (carte.checked ? ' e le flashcard' : '') : '') + (giaP ? ' · ' + giaP + ' già pronti' : '') : 'Scegli una giornata o un argomento';
            genera.disabled = !sc.length;
        }
        const riga = (u) => {
            const n = pronte(u.micro.id), pg = u.micro.pagine0;
            return h('label.gg-arg', null, h('input', { type: 'checkbox', 'data-uid': u.micro.id, checked: prima !== '' && u.primaData === prima && n < 0, onchange: sinc }), h('span.gg-t', null, u.titolo, h('small', null, (pg ? pagTesto(pg[0], pg[1]) + ' · ' : '') + (n < 0 ? 'da preparare' : n + (n === 1 ? ' domanda pronta' : ' domande pronte')))));
        };
        const giorno = (d) => {
            const us = giorni.get(d), lista2 = h('div.gg-lista', { hidden: d !== prima }, ...us.map(riga));
            const apriB = h('button.gg-apri', { type: 'button', 'data-apri': '', 'aria-expanded': String(d === prima), 'aria-label': 'Mostra gli argomenti di ' + nomeG(d),
                onclick: () => { lista2.hidden = !lista2.hidden; apriB.setAttribute('aria-expanded', String(!lista2.hidden)); } }, icona('giu', 18));
            const tutto = h('input', { type: 'checkbox', 'data-tutto': '', onchange: () => { lista2.querySelectorAll('input[data-uid]').forEach(x => { x.checked = tutto.checked; }); sinc(); } });
            return h('div.gg-giorno' + (d === oggi ? '.oggi' : ''), { 'data-giorno': d }, h('div.gg-testa', null, h('label.gg-data', null, tutto, h('b', null, d === oggi ? 'Oggi' : d === domani ? 'Domani' : nomeG(d)), h('small', null, us.length + (us.length === 1 ? ' argomento' : ' argomenti'))), apriB), lista2);
        };
        const passate = date.filter(d => d && d < oggi), future = date.filter(d => !d || d >= oggi);
        const elenco = h('div.gg-elenco', null, passate.length ? h('details.gg-passate', null, h('summary', null, 'Giornate passate (' + passate.length + ')'), ...passate.map(giorno)) : null, ...future.map(giorno), lista.length ? null : h('p.tenue', null, 'Questo piano non ha argomenti con pagine: i quiz nascono dalle pagine del libro.'));
        [carte, intensita].forEach(x => x.addEventListener('change', sinc));
        const corpo = h('div.gg', { 'data-giornata': '' }, h('p.tenue.piccolo', null, 'Scegli le giornate o i singoli argomenti: preparo i quiz dalle pagine del libro e, se vuoi, le flashcard dalle domande pronte.'), elenco, h('div.gg-piede', { 'data-giornata-piede': '' }, h('div.gg-cosa', null, h('label.chip', null, carte, ' Flashcard'), intensita), h('div.gg-va', null, riepilogo, genera)));
        const fg = foglio({ titolo: 'Prepara la giornata', corpo, senzaBozza: true });
        genera.onclick = () => {
            const ids = tutte().filter(x => x.checked).map(x => x.dataset.uid);
            if (!ids.length)
                return;
            fg.chiudi();
            CodaQuizUI.apri({ pianoId: p.id, unita: ids, carte: carte.checked, intensita: intensita.value });
        };
        sinc();
        if (!navigator.webdriver || window.__aiutiAuto)
            setTimeout(() => conAiuti(() => Aiuti.uno('giornatascelta'), true), 600);
    }
    return { apri };
})();
