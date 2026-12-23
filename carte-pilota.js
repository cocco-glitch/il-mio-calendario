"use strict";
const CartePilota = (() => {
    const giorni = (d) => !d ? '<10 min' : d < 30 ? '+' + d + (d === 1 ? ' giorno' : ' giorni') : d < 365 ? '+' + Math.round(d / 30) + ' mesi' : '+1 anno';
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
        const pill = (testo) => {
            const b = h('b', null, testo), n = /^\+\d/.test(testo) ? parseInt(testo.slice(1), 10) : 0;
            conta(b, n, k => testo.replace(/\d+/, String(k)));
            return h('div.cp-premio', { role: 'status', 'aria-label': testo }, b, ora > 1 ? h('span', null, 'serie ' + ora) : null);
        };
        let giusta = false;
        function segna(ok, gg = 0) {
            prima = ora;
            ora = ok ? ora + 1 : 0;
            max = Math.max(max, ora);
            giusta = ok;
            premio = ok && gg >= 0 ? giorni(gg) : '';
            lontano = Math.max(lontano, ok ? gg : 0);
            serie();
            Tocco.suono(ok ? 'giusta' : 'sbagliata');
        }
        const risposte = new WeakSet();
        area.addEventListener('imc:esito', e => {
            const d = e.detail, c = area.querySelector('.carta');
            if ('ok' in d) {
                if (!c || risposte.has(c))
                    return;
                risposte.add(c);
                segna(d.ok, -1);
                if (d.ok)
                    area.querySelector(':scope > .bottoni')?.before(pill('Giusta'));
            }
            else if (!c || !risposte.has(c))
                segna(d.g >= 3, d.gg);
            else if (d.g >= 3 && !giusta) {
                ora = prima + 1;
                max = Math.max(max, ora);
                giusta = true;
                serie();
            }
        });
        function dopo() {
            const [i, n] = (cont.textContent || '0/1').split('/').map(Number), fine = area.querySelector('.carte-fine');
            const quota = fine ? 1 : (i - 1) / (n || 1);
            barra.style.setProperty('--cp', Math.round(quota * 100) + '%');
            barra.style.setProperty('--cpn', String(Math.round(quota * 1000) / 1000));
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

function esportaMazzo(m) {
    const riga = (a) => a.map(x => (x || '').replace(/[\t\r\n]+/g, ' ')).join('\t'), carte = Carte.carteDi(m.id);
    const nome = (m.nome || '').replace(/[\\/:*?"<>|\x00-\x1f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 80) || 'Mazzo';
    const salva = (righe, file) => h('a', { download: file + '.txt',
        href: URL.createObjectURL(new Blob([righe.join('\n')], { type: 'text/plain' })) }).click();
    const base = carte.filter(c => c.tipo !== 'cloze').map(c => riga([c.f, c.r]));
    const buchi = carte.filter(c => c.tipo === 'cloze').map(c => riga([c.f.replace(/\{\{((?:[^{}]|\{[^{}]*\})+)\}\}/g, '{{c1::$1}}'), c.r]));
    if (base.length || !buchi.length)
        salva(['#separator:tab', '#html:false', '#columns:Fronte\tRetro', ...base], nome);
    if (buchi.length)
        salva(['#separator:tab', '#html:false', '#notetype:Cloze', '#columns:Testo\tExtra', ...buchi], nome + ' (completamento)');
    if (base.length && buchi.length)
        avviso('Scaricati 2 file: «' + nome + '» (carte base) e «' + nome + ' (completamento)» da importare in Anki con il tipo «Cloze».');
    return (base.length || !buchi.length ? 1 : 0) + (buchi.length ? 1 : 0);
}
