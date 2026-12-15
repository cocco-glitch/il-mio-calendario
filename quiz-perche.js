"use strict";
const QuizPerche = (() => {
    const spieg = (d) => String(Array.isArray(d.e) ? d.e.join(' ') : d.e || '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 700);
    function box(d, m) {
        const st = m.get(d.id || d.q), sp = spieg(d);
        if (!st)
            return '<div class="qz-box qz-elabora"><span class="qz-etich">In una frase: perché è giusta?</span>'
                + '<textarea id="qz-perche" rows="2" aria-label="In una frase: perché è giusta?" placeholder="Il meccanismo, non la risposta ripetuta"></textarea>'
                + '<div class="chips"><button type="button" class="chip" data-az="pq">Confronta</button><button type="button" class="chip" data-az="pqsalta">Salta</button></div></div>';
        if (!st.t)
            return '';
        return '<div class="qz-box qz-elabora"><span class="qz-etich">Il tuo perché</span><p>' + esc(st.t) + '</p>'
            + (sp ? '<span class="qz-etich">Spiegazione</span><p>' + esc(sp) + '</p>' : '<p class="tenue">Questa domanda non ha una spiegazione salvata: confronta con le pagine.</p>')
            + (st.ai ? '<span class="qz-etich">Controllo AI</span><p>' + esc(st.ai) + '</p>' : st.attesa ? '<p class="tenue">Controllo in corso…</p>'
                : Dominio.senzaAI() ? '' : '<div class="chips"><button type="button" class="chip" data-az="pqai">Controlla con l’AI</button></div>') + '</div>';
    }
    async function azione(az, d, m, radice, ridisegna) {
        const k = d.id || d.q;
        if (az === 'pq' || az === 'pqsalta') {
            const t = az === 'pq' ? (radice.querySelector('#qz-perche')?.value || '').trim() : '';
            if (az === 'pq' && !t) {
                avviso('Scrivi prima il tuo perché, anche in poche parole.');
                return;
            }
            m.set(k, { t });
            ridisegna();
            return;
        }
        const st = m.get(k);
        if (az !== 'pqai' || !st || !st.t || st.attesa)
            return;
        st.attesa = true;
        ridisegna();
        const giusta = d.t === 'mcq' ? testoPiano(d.o[0]) : String(d.show || (d.a || [''])[0]);
        try {
            const r = await IA.testo([{ role: 'user', content: 'Domanda: ' + testoPiano(d.q) + '\nRisposta corretta: ' + giusta + '\nSpiegazione: ' + (spieg(d) || '(nessuna)')
                        + '\n\nLo studente ha scritto perché è giusta: «' + st.t + '».\nIn italiano, al massimo 2 frasi, con il tu: il suo perché coglie il meccanismo? Se manca qualcosa, di\' solo cosa.' }], 'micro');
            st.ai = String(r.testo || '').trim().slice(0, 500);
        }
        catch (e) {
            st.ai = 'Controllo non riuscito: ' + String(e?.message || e).slice(0, 120);
        }
        st.attesa = false;
        ridisegna();
    }
    return { box, azione };
})();
