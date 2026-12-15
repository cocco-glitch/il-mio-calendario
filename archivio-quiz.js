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
        const qc = v.origine === 'miei' ? ArchivioQuiz.quiz(v.sk) : null, t = !qc && v.origine !== 'coda' ? trovaScheda(v.sk) : null;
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

const ArchivioScrivi = (() => {
    const indice = () => ArchivioQuiz.interni.indice(), firmaDi = (d, r) => ArchivioQuiz.interni.firmaDi(d, r);
    const insieme = (fai) => DB.modo === 'mem' ? Promise.all(fai()).then(() => undefined) : Stato.atomico(() => { fai(); });
    const lapide = (id, quiz) => Stato.salva({ id, type: 'qdom', updatedAt: 0, deleted: true, quiz }, true);
    function salva(r) {
        const prima = new Map((indice().get(r.id) || []).map(x => [x.id, x])), visti = new Set(), nuovi = [];
        const uid = ArchivioQuiz.uidDi(r);
        const metti = (lista, stato) => {
            const v = lista.filter(x => x && x.domanda && x.domanda.id).map(x => {
                let id = 'qd-' + r.id + '~' + x.domanda.id;
                for (let k = 2; visti.has(id); k++)
                    id = 'qd-' + r.id + '~' + x.domanda.id + '~' + k;
                visti.add(id);
                const p = prima.get(id);
                return { x, id, p, o: p && p.stato === stato ? p.ordine : NaN };
            });
            let ult = -Infinity;
            for (const y of v)
                if (y.o > ult)
                    ult = y.o;
                else
                    y.o = NaN;
            for (let i = 0; i < v.length;) {
                if (!isNaN(v[i].o)) {
                    i++;
                    continue;
                }
                let j = i;
                while (j < v.length && isNaN(v[j].o))
                    j++;
                const a = i ? v[i - 1].o : NaN, b = j < v.length ? v[j].o : NaN, n = j - i + 1;
                for (let k = i; k < j; k++)
                    v[k].o = isNaN(b) ? (isNaN(a) ? -1 : a) + k - i + 1 : isNaN(a) ? b - (j - k) : a + (b - a) * (k - i + 1) / n;
                i = j;
            }
            if (v.some((y, k) => k && y.o <= v[k - 1].o))
                v.forEach((y, k) => { y.o = k; });
            for (const { x, id, p, o } of v) {
                const d = x.domanda, b = Neuro.bloom(d), q = { id, type: 'qdom', updatedAt: 0, quiz: r.id, d, stato, ordine: o, bloomLevel: b,
                    ...(b === Number(d.bloomLevel) ? {} : { bloomStimato: true }), ...(r.pianoId ? { pianoId: r.pianoId } : {}), ...(uid ? { uid } : {}),
                    ...(stato === 'pronta' ? {} : { motivo: x.motivo, ...(x.tentativi != null ? { tentativi: x.tentativi } : {}) }) };
                if (!p || p.ordine !== o || p.stato !== stato || p.pianoId !== q.pianoId || p.uid !== q.uid || p.bloomLevel !== b || p.bloomStimato !== q.bloomStimato
                    || p.motivo !== q.motivo || p.tentativi !== q.tentativi || JSON.stringify(p.d) !== JSON.stringify(d))
                    nuovi.push(q);
            }
        };
        const dom = r.domande || [], riv = r.daRivedere || [];
        metti(dom.map(domanda => ({ domanda, motivo: '' })), 'pronta');
        metti(riv, 'da_rivedere');
        r.firmaQD = firmaDi(dom, riv);
        const via = Array.from(prima.keys()).filter(id => !visti.has(id));
        return insieme(() => [Stato.salva(r), ...nuovi.map(q => Stato.salva(q, true)), ...via.map(id => lapide(id, r.id))]).catch(e => console.warn('ArchivioScrivi: scrittura da ritentare', e));
    }
    function migra(ids, orfane) {
        const p = [];
        for (const id of ids) {
            const r = Stato.prendi(id);
            if (!r)
                continue;
            const q = ArchivioQuiz.quiz(id);
            if (q !== r && firmaDi(q.domande, q.daRivedere || []) === r.firmaQD)
                continue;
            p.push(salva(q === r ? r : q));
        }
        if (orfane.length)
            p.push(insieme(() => orfane.map(id => lapide(id, Stato.rec.get(id)?.quiz || ''))));
        return Promise.all(p);
    }
    return { salva, migra };
})();
