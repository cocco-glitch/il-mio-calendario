"use strict";
const ArchivioCerca = (() => {
    const MAX = 8, TETTO = 30;
    const NOMI = { miei: 'Miei', importato: 'Importato', aggiunta: 'Aggiunta', banca: 'Banca', coda: 'In coda', errore: 'Errore', proposta: 'Da approvare' };
    let indice = null;
    const indiceBanca = () => indice ?? (indice = fetch('studio/banca/testi.json').then(r => r.ok ? r.json() : []).then(a => Array.isArray(a) ? a : [])
        .catch(e => { console.warn('ArchivioCerca: indice della banca non disponibile', e); indice = null; return []; }));
    async function coda() {
        try {
            if (indexedDB.databases && !(await indexedDB.databases()).some(d => d.name === 'imc-coda-quiz'))
                return [];
        }
        catch (e) {
            console.warn('ArchivioCerca: elenco dei database non disponibile', e);
        }
        await caricaStrumentiQuiz();
        const out = [];
        for (const l of await CodaQuiz.lista(CodaQuiz.accountAttuale()))
            if (l.sorgente.tipo !== 'qcreato' && !l.innestoId)
                for (const d of CodaQuizQualita.domandeProva(l))
                    out.push({ d, origine: 'coda', sk: d.sk, titolo: String(l.specifica.argomento || l.specifica.materia || 'Coda dei quiz'), lavoro: l.id });
        return out;
    }
    const NORM = new Map();
    const nn = (s) => { let r = NORM.get(s); if (r === undefined) {
        r = norm(s);
        NORM.set(s, r);
    } return r; };
    async function trova(q) {
        const out = [], visti = new Set(), ok = (s) => typeof s === 'string' && nn(s).includes(q);
        const nascoste = new Set(Stato.tutti('modq').filter(m => m.nascosta && !m.deleted).map(m => m.sk + '|' + m.qid));
        const metti = (v) => { const k = v.sk + '|' + v.d.id; if (!visti.has(k) && !nascoste.has(k) && ok(v.d.q)) {
            visti.add(k);
            out.push(v);
        } };
        ArchivioQuiz.locali(true).forEach(metti);
        for (const [id, sk, t] of await indiceBanca())
            if (ok(t)) {
                const x = trovaScheda(sk);
                if (x)
                    metti({ d: { id, sk, q: t }, origine: 'banca', sk, titolo: x.s.titolo });
            }
        (await coda().catch(e => { console.warn('ArchivioCerca: coda non letta', e); return []; })).forEach(metti);
        for (const p of AIGen.proposte())
            metti({ d: { ...p.campi, id: p.id, sk: p.sk }, origine: 'proposta', sk: p.sk, titolo: p.titolo });
        const testi = new Set(out.map(v => v.sk + '|' + nn(v.d.q)));
        for (const x of Domande.tutte())
            if (!x.deleted && !testi.has(x.schedaId + '|' + nn(x.q)))
                metti({ d: { id: x.id, sk: x.schedaId, q: x.q, show: x.giusta, e: x.spieg || '' }, origine: 'errore', sk: x.schedaId, titolo: x.titolo });
        return out;
    }
    async function completa(v) {
        const t = trovaScheda(v.sk);
        if (v.origine !== 'banca')
            return { d: { ...v.d, sk: v.d.sk || v.sk }, imm: {}, t };
        if (!t)
            return null;
        const b = await Banca.scheda(t.pk, t.m, t.micro, t.s), d = b.domande.find(x => x.id === v.d.id);
        return d ? { d, imm: b.immagini, t } : null;
    }
    const fallita = (e) => { avviso(e?.message || 'Domanda non disponibile.', 6000); return null; };
    async function apri(v) {
        if (v.origine === 'proposta') {
            AIGen.coda(v.sk);
            return;
        }
        const e = v.origine === 'errore' ? Stato.prendi(v.d.id) : null;
        if (e) {
            foglio({ titolo: 'Domanda sbagliata', corpo: vocErrore(e) });
            return;
        }
        const c = await completa(v).catch(fallita);
        if (!c) {
            avviso('Domanda non più disponibile.');
            return;
        }
        const prova = v.origine === 'coda' || !!v.daRivedere, d = c.d, qc = Stato.prendi(v.sk);
        const pk = c.t ? c.t.pk : { tipo: 'step', id: 'cerca', step: 0, titolo: '', aggiornato: '', risorse: { libri: {}, quiz: {} }, materie: [] };
        const s = { k: 1, n: 1, tipo: 'P', problemi: false, pagine: '', quizFile: '', ...(c.t ? c.t.s : {}), id: 'cerca-' + d.id, titolo: v.titolo };
        void QuizApp.apri(pk, c.t ? c.t.m : qc?.materia || 'Quiz', c.t ? c.t.micro : v.titolo, s, () => [d], { statiche: true, prova, immagini: c.imm,
            occh: '🔎 Domanda trovata · ' + NOMI[v.origine] + (prova ? ' · senza statistiche' : ''), titolo: v.titolo, chiudi: () => vai('cerca') });
    }
    async function risposta(v) {
        const c = await completa(v).catch(fallita);
        if (!c)
            return;
        const d = c.d, giusta = d.t === 'mcq' && d.o ? d.o[0] : d.show || (d.a || [])[0] || (d.sequenzaOk || []).join(' → ') || '';
        foglio({ titolo: 'Risposta', corpo: h('div.modulo', null, h('p', null, h('strong', null, d.q)), h('p', null, '✓ ' + giusta), ...(Array.isArray(d.e) ? d.e : [d.e]).filter(Boolean).map(x => h('p.tenue.piccolo', null, String(x)))) });
    }
    function voci(v) {
        const qc = v.origine === 'miei' ? Stato.prendi(v.sk) : null, t = !qc && v.origine !== 'coda' ? trovaScheda(v.sk) : null;
        if (v.origine === 'proposta')
            return [{ t: 'Apri le domande da approvare', sotto: v.titolo, ic: 'dx', f: () => void apri(v) }, { t: 'Mostra la risposta', ic: 'note', f: () => void risposta(v) }];
        return [{ t: 'Rispondi', sotto: 'la risposta resta nascosta', ic: 'studio', f: () => void apri(v) },
            { t: 'Mostra la risposta', ic: 'note', f: () => void risposta(v) },
            qc ? { t: 'Apri il quiz intero', sotto: v.titolo, ic: 'dx', f: () => CreaQuiz.apri(qc, () => vai('cerca')) } : null,
            t ? { t: 'Apri la scheda', sotto: v.titolo, ic: 'dx', f: () => apriScheda(t.pk, t.m, t.micro, t.s) } : null,
            v.origine === 'coda' ? { t: 'Apri la coda dei quiz', ic: 'dx', f: () => CodaQuizUI.apri() } : null];
    }
    async function sezione(q) {
        const l = await trova(q);
        if (!l.length)
            return null;
        const riga = (v) => lungo(h('button.voce-lista', { onclick: () => void apri(v) }, h('span.voce-corpo', null, h('span.voce-titolo', null, String(v.d.q).slice(0, 120)), h('span.voce-sotto', null, NOMI[v.origine] + (v.daRivedere ? ' · da rivedere' : '') + ' · ' + v.titolo))), () => voci(v), 'Domanda');
        const lista = h('div', null, ...l.slice(0, MAX).map(riga)), n = Math.min(l.length, TETTO);
        if (n > MAX)
            lista.append(h('button.btn-testo', { type: 'button', onclick: (e) => { e.currentTarget.replaceWith(...l.slice(MAX, n).map(riga)); } }, 'Mostra altre ' + (n - MAX)));
        return h('div', { 'data-cerca-domande': '' }, scheda('Domande · ' + l.length, lista));
    }
    return { trova, sezione, apri, risposta };
})();
