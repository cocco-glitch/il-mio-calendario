"use strict";
const Spazio = (() => {
    const num = (x, cifre) => x.toLocaleString('it-IT', { maximumFractionDigits: cifre });
    const peso = (b) => b >= 1e9 ? num(b / 1e9, 1) + ' GB' : num(Math.max(0.1, b / 1e6), b < 1e7 ? 1 : 0) + ' MB';
    const stato = (f) => f < 0.7 ? ['Spazio sufficiente', 'var(--accento)'] : f < 0.9 ? ['Spazio in esaurimento', 'var(--sem-arancio)'] : ['Quasi pieno: libera spazio', 'var(--rosso)'];
    async function disegna(box) {
        const sm = navigator.storage;
        await Privacy.conProteggi();
        const [st, prot, solo] = await Promise.all([sm && sm.estimate ? sm.estimate().catch(() => null) : null, sm && sm.persisted ? sm.persisted().catch(() => false) : false, Proteggi.soloQui()]);
        const nPdf = solo.pdf, nAtt = solo.img, righe = [];
        if (st && st.quota) {
            const f = Math.min(1, (st.usage || 0) / st.quota), [parola, colore] = stato(f);
            righe.push(h('div.piccolo', null, 'Usati ' + peso(st.usage || 0) + ' su ' + peso(st.quota) + ' concessi all\'app · ', h('strong', null, parola)), h('div.barra-av', { role: 'progressbar', 'aria-label': 'Spazio usato', 'aria-valuenow': String(Math.round(f * 100)), 'aria-valuemin': '0', 'aria-valuemax': '100' }, h('div', { style: { transform: 'scaleX(' + f.toFixed(3) + ')', background: colore } })));
        }
        else
            righe.push(h('div.tenue.piccolo', null, 'Questo browser non dice quanto spazio concede all\'app.'));
        righe.push(h('div.tenue.piccolo', null, prot ? 'Protetto: il sistema non cancella da solo i dati salvati qui.'
            : 'Non protetto: con il telefono pieno il sistema può cancellare i dati salvati qui (non quelli su Drive).'));
        if (!prot && sm && sm.persist)
            righe.push(h('div.bottoni', null, h('button.btn.neutro', { type: 'button', onclick: async () => {
                    const ok = await sm.persist().catch(() => false);
                    avviso(ok ? 'Protezione attiva.' : 'Il sistema non ha concesso la protezione: tieni i dati importanti su Drive.', 6000);
                    void disegna(box);
                } }, 'Chiedi protezione')));
        if (nPdf)
            righe.push(h('div.piccolo', null, h('strong', null, nPdf + (nPdf === 1 ? ' PDF della Biblioteca è' : ' PDF della Biblioteca sono') + ' solo su questo dispositivo'), IN_ARTEFATTO ? ': per averli anche altrove, caricali dall\'app installata.' : Drive.collegato ? ': li copio su Drive alla prossima sincronizzazione.' : ': collega Google Drive per averne una copia.'));
        if (nAtt)
            righe.push(h('div.tenue.piccolo', null, nAtt + (nAtt === 1 ? ' immagine aspetta' : ' immagini aspettano') + ' di essere caricate su Drive.'));
        if (solo.audio)
            righe.push(h('div.tenue.piccolo', null, solo.audio + (solo.audio === 1 ? ' registrazione audio è' : ' registrazioni audio sono') + ' solo su questo dispositivo'
                + (IN_ARTEFATTO ? '.' : imp().audioSuDrive === false ? ': il caricamento automatico è spento.' : Drive.collegato ? ': le carico su Drive alla prossima sincronizzazione.' : ': collega Drive per salvarle.')));
        if (!IN_ARTEFATTO) {
            const cb = h('input', { type: 'checkbox', 'aria-label': 'Carica le registrazioni audio su Drive', checked: imp().audioSuDrive !== false, onchange: () => { Stato.salva({ ...imp(), audioSuDrive: cb.checked }); if (cb.checked)
                    void Proteggi.caricaAudio(); } });
            righe.push(h('div.widget-riga', null, h('span.nome', null, 'Audio su Drive («Lezioni audio»)'), h('label.interruttore', null, cb, h('span'))));
        }
        const libri = Stato.tutti('libro').filter(l => !l.deleted && (l.pdf || []).length), leg = h('div.tenue.piccolo');
        if (libri.length && (IN_ARTEFATTO || Drive.collegato)) {
            righe.push(leg);
            void caricaFontiDrive().then(() => FontiStudioDrive.leggibili(libri)).then(({ n, di, mancano: m }) => {
                leg.textContent = 'Leggibili anche in Claude: ' + n + ' su ' + di + (di === 1 ? ' libro' : ' libri') + ' (testo salvato su Drive).';
                const t = 'Da preparare', voci = m.map(l => ({ testo: l.nome, azione: () => { UI.bibLibro = l.id; vai('biblioteca'); } }));
                if (m.length)
                    leg.after(h('div.piccolo', { 'data-da-preparare': '' }, t + ': ', m.length > 5 ? tendina(m.length + ' libri ▾', () => voci, t)
                        : voci.map((v, i) => [i ? ', ' : '', h('button.btn-testo', { type: 'button', onclick: v.azione }, v.testo)])));
            }).catch(() => leg.remove());
        }
        if (IN_ARTEFATTO && typeof Artefatto !== 'undefined') {
            const usato = JSON.stringify(Stato.esporta()).length;
            righe.push(h('div.tenue.piccolo', null, 'Copia di Claude: ' + peso(usato) + ' su ' + peso(Artefatto.capienza) + ' (' + Math.round(usato / Artefatto.capienza * 100) + ' %).'));
        }
        box.replaceChildren(arrivato(h('div.spazio', null, righe)));
    }
    return { disegna, peso };
})();
