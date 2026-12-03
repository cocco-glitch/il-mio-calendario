"use strict";
const SetPilota = (() => {
    const aperte = new Set();
    const aiuto = (id) => { if (!navigator.webdriver || window.__aiutiAuto)
        setTimeout(() => conAiuti(() => Aiuti.uno(id), true), 700); };
    function piega(el, t, sotto) {
        const d = h('details.og-piega.set-piega', { open: aperte.has(t), ontoggle: () => { d.open ? aperte.add(t) : aperte.delete(t); } }, h('summary', null, h('span', null, t, h('small.tenue', null, sotto)), icona('dx', 18)));
        el.replaceWith(d);
        d.append(el);
    }
    function studio(pag) {
        const mat = pag.querySelector('.gruppo .gruppo-titolo')?.parentElement;
        if (mat) {
            mat.querySelector('.gruppo-titolo').remove();
            piega(mat, 'Tipo di materia', mat.querySelectorAll('select').length + ' materie · guida AI e controlli');
        }
        const ai = [...pag.querySelectorAll(':scope > section.card')].find(c => c.querySelector(':scope > h2')?.textContent === 'Spiegazioni AI');
        if (ai) {
            ai.querySelector(':scope > h2').remove();
            piega(ai, 'Spiegazioni AI', IA.chiave('groq') ? 'chiave salvata' : 'nessuna chiave');
        }
        aiuto('setpiega');
    }
    function categorie(pag) {
        pag.querySelectorAll('.cat-riga').forEach(r => {
            const [col, nome] = r.querySelectorAll('input'), vis = r.querySelector('.interruttore input'), via = r.querySelector('.btn-ico');
            const voce = h('button.voce-lista.cat-voce', { type: 'button', onclick: () => {
                    const f = foglio({ titolo: 'Categoria', corpo: h('div.gruppo', null, riga('Nome', nome), riga('Colore', col), riga('Nel calendario', vis.parentElement)),
                        elimina: () => { f.chiudi(); via.click(); }, allaChiusura: () => disegna() });
                } }, h('span.barra', { style: { background: col.value } }), h('span.voce-corpo', null, h('span.voce-titolo', null, nome.value), vis.checked ? null : h('span.voce-sotto', null, 'nascosta')), icona('dx', 18));
            r.replaceWith(voce);
        });
        if (pag.querySelector('.cat-voce'))
            aiuto('setcat');
    }
    return {
        disegna(main) {
            const pag = main.querySelector(':scope > .pagina.sotto');
            if (!pag || pag.classList.contains('set-pilota'))
                return;
            pag.classList.add('set-pilota');
            if (UI.altroSez === 'studio')
                studio(pag);
            else
                categorie(pag);
        },
    };
})();
