"use strict";
const ImportaParti = (() => {
    const s = (x) => typeof x === 'string' ? x.trim() : x == null ? '' : String(x).trim();
    const ogg = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
    const numScheda = (x) => { const v = s(x), m = /(?:^|[^A-Za-z0-9])S(\d+)$/i.exec(v) || /^S?(\d+)$/i.exec(v); return m ? Number(m[1]) : 0; };
    function nomeParte(p) {
        const m = /^(.+?)-s(\d+)(?:-(\d+))?$/i.exec(s(p));
        if (!m)
            return null;
        const da = Number(m[2]), a = Number(m[3] || m[2]);
        return { step: m[1], da: Math.min(da, a), a: Math.max(da, a) };
    }
    function classifica(j) {
        if (!ogg(j))
            return 'ignoto';
        const quiz = Array.isArray(j.quiz);
        if (s(j.parte) && quiz)
            return 'parte';
        if (quiz)
            return 'intero';
        const meta = ogg(j.meta) ? j.meta : {}, pc = ogg(j.programmaCalendario) ? j.programmaCalendario : {};
        if (s(meta.stepId) && ogg(pc.pianoStrutturato))
            return 'chiusura';
        return 'ignoto';
    }
    function stepDi(j) {
        const m = j.meta || {};
        if (s(m.stepId))
            return s(m.stepId).toLowerCase();
        const np = nomeParte(s(j.parte));
        if (np)
            return np.step.toLowerCase();
        const q = (Array.isArray(j.quiz) ? j.quiz : []).find(x => x && s(x.stepId));
        if (q)
            return s(q.stepId).toLowerCase();
        return s(m.sottoStep) ? (s(m.materia) || s(m.codiceMateria)).toLowerCase() + '-' + s(m.sottoStep) : '';
    }
    const piuVecchio = (a, b) => (a.modificato < b.modificato ? -1 : a.modificato > b.modificato ? 1 : 0) || a.name.localeCompare(b.name, 'it', { numeric: true });
    function raggruppa(files) {
        const out = [], perStep = new Map();
        for (const f of files) {
            if (f.tipo === 'parte' || f.tipo === 'chiusura') {
                const l = perStep.get(f.step) || [];
                l.push(f);
                perStep.set(f.step, l);
            }
            else
                out.push({ chiave: 'f:' + f.id, step: f.step, tipo: 'intero', files: [f], parti: [], chiusura: null, schede: [], totaleSchede: 0, domande: (f.json && f.json.quiz || []).length, domandeAttese: 0, mancanti: [], partiAttese: 0, stato: 'completo' });
        }
        for (const [step, l] of perStep) {
            const parti = l.filter(f => f.tipo === 'parte').sort(piuVecchio), chiusure = l.filter(f => f.tipo === 'chiusura').sort(piuVecchio);
            const chiusura = chiusure.length ? chiusure[chiusure.length - 1] : null;
            const ids = new Set(), sch = new Set();
            let ampiezza = 0;
            for (const p of parti) {
                for (const q of (p.json && p.json.quiz) || []) {
                    if (!q)
                        continue;
                    ids.add(s(q.id) || s(q.domanda));
                    const n = numScheda(q.scheda);
                    if (n)
                        sch.add(n);
                }
                const np = nomeParte(s(p.json?.parte));
                if (np) {
                    ampiezza = Math.max(ampiezza, np.a - np.da + 1);
                    if (!(p.json && p.json.quiz || []).some(q => q && numScheda(q.scheda)))
                        for (let n = np.da; n <= np.a; n++)
                            sch.add(n);
                }
            }
            const meta = (chiusura && chiusura.json && chiusura.json.meta) || {};
            const rip = ogg(meta.ripartizioneSchede) ? meta.ripartizioneSchede : {};
            const schede = [...sch].sort((a, b) => a - b), totale = Number(rip.totale) || 0;
            const mancanti = [];
            if (totale)
                for (let n = 1; n <= totale; n++)
                    if (!sch.has(n))
                        mancanti.push(n);
            const domandeAttese = Number(meta.domandeTotali) || 0;
            const partiAttese = totale ? Math.ceil(totale / (ampiezza || 2)) : 0;
            const stato = !chiusura ? 'senza-chiusura' : mancanti.length || (domandeAttese && ids.size < domandeAttese) || !parti.length ? 'mancano' : 'completo';
            out.push({ chiave: 's:' + step, step, tipo: 'parti', files: [...parti, ...(chiusura ? [chiusura] : [])], parti, chiusura, schede, totaleSchede: totale || schede.length, domande: ids.size, domandeAttese, mancanti, partiAttese, stato });
        }
        return out;
    }
    const bloccantiDomanda = (q) => Validatore.bloccanti(q);
    function unisci(g) {
        const perId = new Map(), duplicati = [], bloccanti = [];
        const fonti = g.tipo === 'intero' ? g.files : g.parti;
        for (const f of fonti) {
            if (!f.json) {
                bloccanti.push(f.name + ': ' + (f.errore || 'JSON non valido') + ' — parte saltata');
                continue;
            }
            const visti = new Set();
            (f.json.quiz || []).forEach((q, i) => {
                if (!q || typeof q !== 'object') {
                    bloccanti.push(f.name + ' #' + (i + 1) + ': non è una domanda');
                    return;
                }
                const id = s(q.id) || f.id + '#' + i;
                if (visti.has(id)) {
                    bloccanti.push(f.name + ': id ' + id + ' ripetuto nello stesso file — saltato');
                    return;
                }
                visti.add(id);
                const b = bloccantiDomanda(q);
                if (b.length) {
                    bloccanti.push(f.name + ' · ' + id + ': ' + b.join(', '));
                    return;
                }
                if (perId.has(id))
                    duplicati.push(id + ' (vince ' + f.name + ')');
                perId.set(id, q);
            });
        }
        const base = g.chiusura && g.chiusura.json ? g.chiusura.json : g.tipo === 'intero' && g.files[0].json ? g.files[0].json : {};
        const meta = { ...(base.meta || {}) };
        if (!s(meta.stepId) && !s(meta.sottoStep))
            meta.stepId = g.step;
        if (!s(meta.materia) && !s(meta.codiceMateria))
            meta.materia = g.step.replace(/-[\d.]+$/, '');
        return { pacchetto: { ...base, meta, quiz: [...perId.values()] }, duplicati, bloccanti };
    }
    const valida = (p, extra = {}) => Validatore.rapporto(p, extra);
    return { classifica, stepDi, nomeParte, numScheda, raggruppa, unisci, valida, bloccantiDomanda };
})();

const ImportaQuiz = (() => {
    const { CORSO_DRV, PIANO_DRV, cmpNum, eliminaImportati, importati, innesti, migraVecchi, numeroK, perdita, piuGiorni, s, salva, sposta, tolto, udDi } = ImportaDrive;
    const hash = (t) => { let x = 5381; for (let i = 0; i < t.length; i++)
        x = ((x << 5) + x + t.charCodeAt(i)) | 0; return (x >>> 0).toString(36); };
    const LV = { 1: 'Sbarramento', 2: 'Applicativo', 3: 'Applicativo', 4: 'Problema' };
    const TIPI_D = ['misconception', 'inversione_causa', 'confusione_termine', 'caso_limite', 'plausibile_generico'];
    const nomeDi = (cod) => typeof nomeMateria === 'function' ? nomeMateria(cod) : cod;
    const eNomeQuiz = (nome) => /_quiz_e_calendario(_v[\w.-]+)?\.json$/i.test(nome);
    const breve = (d) => d ? d.slice(8, 10) + '/' + d.slice(5, 7) : '';
    function giorniIntervallo(t) { const m = /\+?\s*(\d+)\s*([gs])/i.exec(t); return m ? Number(m[1]) * (m[2].toLowerCase() === 's' ? 7 : 1) : 0; }
    function dataDa(t, oggiK) {
        const m = /(\d{1,2})\/(\d{1,2})(?:\/(\d{2,4}))?/.exec(t);
        if (!m)
            return '';
        const dd = m[1].padStart(2, '0'), mm = m[2].padStart(2, '0');
        if (m[3])
            return (m[3].length === 2 ? '20' + m[3] : m[3]) + '-' + mm + '-' + dd;
        const a = Number(oggiK.slice(0, 4)), cand = [a - 1, a, a + 1].map(y => y + '-' + mm + '-' + dd);
        const dist = (d) => Math.abs(new Date(d + 'T12:00:00').getTime() - new Date(oggiK + 'T12:00:00').getTime());
        return cand.sort((x, y) => dist(x) - dist(y))[0];
    }
    const livello = (x) => { const n = Number(s(x).replace(/^L/i, '')); return n >= 1 && n <= 4 ? n : 0; };
    function rifFonte(x, k) {
        if (x && typeof x === 'object') {
            const o = x, r = {};
            for (const c of ['libro', 'capitolo', 'pagina', 'file', 'versione'])
                if (s(o[c]))
                    r[c] = s(o[c]);
            if (!Object.keys(r).length)
                return undefined;
            if (o.numerazione === 'pdf' || o.numerazione === 'stampata')
                r.numerazione = o.numerazione;
            return { ...r, stepId: s(o.stepId) || k };
        }
        const t = s(x);
        if (!t)
            return undefined;
        const cap = /cap(?:itolo)?\.?\s*([\w.]+)/i.exec(t), pag = /(?:^|[^a-z])pp?\.\s*(\d+(?:\s*[-–]\s*\d+)?)/i.exec(t);
        const libro = s(t.split(/[,;]|\bcap/i)[0]);
        return { ...(libro ? { libro } : {}), ...(cap ? { capitolo: cap[1] } : {}), ...(pag ? { pagina: pag[1].replace(/\s/g, '') } : {}), stepId: k };
    }
    function perDistrattore(v, es) {
        const out = {};
        if (Array.isArray(v))
            v.map(s).forEach((x, i) => { if (x)
                out[i + 1] = x; });
        else if (v && typeof v === 'object')
            for (const [kk, x] of Object.entries(v)) {
                const j = Number(kk);
                if (Number.isInteger(j) && j >= 0 && j <= 3 && j !== es && s(x))
                    out[j < es ? j + 1 : j] = s(x);
            }
        return Object.keys(out).length ? out : null;
    }
    const cat = (x, d) => { const c = s(x.categoria); if (c)
        d.cat = /raffin/i.test(c) ? 'R' : 'P'; return d; };
    function domanda(x, sk, k) {
        if (x.motore === 'cervello') {
            const d = daCervello(x, sk, k);
            return d && cat(x, d);
        }
        if (s(x.tipo) && s(x.tipo) !== 'mcq')
            return altroTipo(x, sk, k);
        const opz = Array.isArray(x.opzioni) ? x.opzioni.map(s) : [];
        const es = Number(x.esatta);
        if (!s(x.domanda) || opz.length !== 4 || opz.some(o => !o) || !Number.isInteger(es) || es < 0 || es > 3)
            return null;
        const bl = livello(x.livelloCognitivo) || livello(x.livello);
        const d = { id: 'q-drv-' + (s(x.id) || hash(sk + '|' + s(x.domanda))), sk, t: 'mcq', lv: LV[bl] || 'Applicativo', q: s(x.domanda),
            o: [opz[es], ...opz.filter((_, i) => i !== es)], e: s(x.spiegazione), stepId: k };
        if (s(x.fonte))
            d.r = s(x.fonte);
        if (bl)
            d.bloomLevel = bl;
        if (s(x.spiegazione))
            d.spiegazione = s(x.spiegazione);
        const sd = perDistrattore(x.spiegazioneDistrattori, es);
        if (sd)
            d.spiegazioneDistrattori = sd;
        const dt = perDistrattore(x.distractorTypes, es);
        if (dt) {
            const m = {};
            for (const [i, v] of Object.entries(dt)) {
                const tv = v.toLowerCase().replace(/[\s-]+/g, '_');
                if (TIPI_D.includes(tv))
                    m[Number(i)] = tv;
            }
            if (Object.keys(m).length)
                d.distractorTypes = m;
        }
        const sr = rifFonte(x.sourceRef, k) || (s(x.fonte) ? rifFonte(x.fonte, k) : undefined);
        if (sr)
            d.sourceRef = sr;
        if (s(x.sottoStep))
            d.subtopic = s(x.sottoStep);
        if (s(x.erroreTipico))
            d.erroreTipico = s(x.erroreTipico);
        if (s(x.concetto))
            d.concetto = s(x.concetto).slice(0, 60);
        return cat(x, d);
    }
    function daCervello(x, sk, k) {
        const fill = x.tipo === 'completamento', o = Array.isArray(x.opzioni) ? x.opzioni.map(s) : [], a = Array.isArray(x.risposte) ? x.risposte.map(s).filter(Boolean) : [];
        if (!s(x.domanda) || (fill ? !a.length : o.length < 4 || o.some(v => !v)))
            return null;
        const passi = Array.isArray(x.passi) ? x.passi.map(s).filter(Boolean) : [];
        const d = { id: 'q-drv-' + (s(x.id) || hash(sk + '|' + s(x.domanda))), sk, t: fill ? 'fill' : 'mcq', lv: s(x.livello) || (fill ? 'Completamento' : 'Applicativo'), q: s(x.domanda),
            e: passi.length ? passi : s(x.spiegazione), stepId: k };
        if (fill) {
            d.a = a;
            d.show = s(x.show) || a[0];
        }
        else
            d.o = o;
        if (Array.isArray(x.spiegazioneDistrattori))
            d.ew = x.spiegazioneDistrattori.map(s);
        if (Array.isArray(x.citazioni))
            d.cit = x.citazioni.filter((c) => c && s(c.t)).map((c) => ({ t: s(c.t), f: s(c.f) }));
        if (s(x.fonte)) {
            d.r = s(x.fonte);
            const sr = rifFonte(x.fonte, k);
            if (sr)
                d.sourceRef = sr;
        }
        if (s(x.applicazione))
            d.applicazione = s(x.applicazione);
        if (s(x.sottoStep))
            d.subtopic = s(x.sottoStep);
        return d;
    }
    function altroTipo(x, sk, k) {
        const l = (v) => Array.isArray(v) ? v.map(s).filter(Boolean) : [], tipo = s(x.tipo);
        if (!s(x.domanda))
            return null;
        const bl = livello(x.livelloCognitivo) || livello(x.livello);
        const d = { id: 'q-drv-' + (s(x.id) || hash(sk + '|' + s(x.domanda))), sk, t: 'fill', lv: LV[bl] || 'Applicativo', q: s(x.domanda), e: s(x.spiegazione), stepId: k };
        if (tipo === 'completamento') {
            const a = l(x.risposte);
            if (!a.length || !s(x.domanda).includes('___'))
                return null;
            d.a = a;
            d.show = a[0];
        }
        else if (tipo === 'ordinamento') {
            const el = l(x.elementi);
            if (el.length < 3 || el.length > 7)
                return null;
            d.t = 'sequenza';
            d.sequenzaOk = el;
            d.show = el.join(' → ');
        }
        else if (tipo === 'aperta' || tipo === 'codice') {
            const rb = l(x.rubrica);
            if (rb.length < 2 || rb.length > 5 || !s(x.rispostaModello) || (tipo === 'codice' && !s(x.linguaggio)))
                return null;
            d.t = 'risposta_aperta_rubrica';
            d.rubricaPunti = rb;
            d.show = s(x.rispostaModello);
            if (tipo === 'codice')
                d.linguaCodice = s(x.linguaggio);
        }
        else
            return null;
        if (s(x.fonte))
            d.r = s(x.fonte);
        if (bl)
            d.bloomLevel = bl;
        if (s(x.spiegazione))
            d.spiegazione = s(x.spiegazione);
        const sr = rifFonte(x.sourceRef, k) || (s(x.fonte) ? rifFonte(x.fonte, k) : undefined);
        if (sr)
            d.sourceRef = sr;
        if (s(x.sottoStep))
            d.subtopic = s(x.sottoStep);
        if (s(x.erroreTipico))
            d.erroreTipico = s(x.erroreTipico);
        if (s(x.concetto))
            d.concetto = s(x.concetto).slice(0, 60);
        return d;
    }
    function falla(msg) { throw new Error(msg); }
    function rinumera(j) {
        const t = traduci(j), cod = VecchieSchede.nuovo(t.cod);
        return Stato.prendi('inn-' + cod + t.sotto) || VecchieSchede.attivo() && VecchieSchede.chiave(t.k) ? { ...j, meta: { ...j.meta, materia: t.nome, codiceMateria: cod } } : j;
    }
    function traduci(j, oggiK = ymd(oggi())) {
        if (!j || typeof j !== 'object')
            return falla('Il file non è un oggetto JSON.');
        const meta = j.meta || {}, pc = j.programmaCalendario || {}, ps = pc.pianoStrutturato || {};
        const g0 = (Array.isArray(pc.formatoGeneraMjs) ? pc.formatoGeneraMjs : []).map(s).filter(Boolean)[0] || '';
        const gc = g0 ? g0.split('|').map(s) : [];
        const sez0 = (Array.isArray(j.sottoSchede) ? j.sottoSchede : Array.isArray(ps.sottoSchede) ? ps.sottoSchede : []).filter(x => x && typeof x === 'object');
        const sotto = s(meta.sottoStep) || ((/(\d+(?:\.\d+)+)\s*$/.exec(s(meta.stepId)) || [])[1] || '') || gc[4] || '';
        if (!sotto)
            return falla('Manca il sotto-step (meta.sottoStep o meta.stepId).');
        if (!/^\d+(\.\d+)*$/.test(sotto))
            return falla('Sotto-step non valido: ' + sotto);
        if (!Array.isArray(j.quiz) || !j.quiz.length)
            return falla('Il pacchetto non contiene quiz.');
        const mat = s(meta.materia), codGrezzo = s(meta.codiceMateria) || (/^[A-Za-z]{1,4}$/.test(mat) ? mat : '') || gc[0] || mat.slice(0, 1);
        const cod = codGrezzo.toUpperCase().replace(/[^A-Z]/g, '') || 'X', k = cod + sotto;
        const nome = (mat.length > 4 ? mat.charAt(0).toUpperCase() + mat.slice(1) : '') || nomeDi(cod);
        const titolo = s(meta.titolo) || gc[2] || sotto;
        const programma = (micro) => {
            for (const m of micro) {
                const d = sez0.find(x => s(x.codice || x.sottoStep) === m.n)?.didattica;
                if (d && typeof d === 'object' && !Array.isArray(d))
                    m.didattica = d;
            }
            const didattica = ps.didattica;
            return { k, n: sotto, titolo, posizione: '', microstep: micro, innesto: true,
                ...(didattica && typeof didattica === 'object' && !Array.isArray(didattica) && { didattica }) };
        };
        const quiz = j.quiz.filter(q => q && typeof q === 'object');
        if (quiz.some(q => ImportaParti.numScheda(q.scheda))) {
            const r = perSchede(quiz, sez0, cod, k, sotto, titolo, Number(meta.ripartizioneSchede && meta.ripartizioneSchede.totale) || 0);
            return { k, cod, nome, sotto, ud: s(meta.unitaDidattica || meta.unita) || gc[1] || '', titolo, min: Number(ps.durataTotaleMin) || r.min, dataPacchetto: gc.length ? dataDa(gc[gc.length - 1], oggiK) : '',
                sub: programma(r.micro), banche: r.banche, ripassi: ripassiDi(ps, r.mappa), domande: r.banche.reduce((a, b) => a + b.domande.length, 0), scartate: r.scartate };
        }
        const perId = new Map(quiz.map((q, i) => [s(q.id) || '#' + i, q]));
        const usate = new Set(), banche = [];
        let scart = 0;
        const raccogli = (ids, sk) => {
            const out = [];
            for (const id of ids) {
                const q = perId.get(id);
                if (!q || usate.has(id))
                    continue;
                usate.add(id);
                const d = domanda(q, sk, k);
                if (d)
                    out.push(d);
                else
                    scart++;
            }
            return out;
        };
        const raff = (id) => /raffin/i.test(s((perId.get(id) || {}).categoria));
        const micro = [];
        let min = 0;
        const elenchi = sez0.map(x => {
            const range = (x.rangeId || []).map(s);
            return { x, n: s(x.codice || x.sottoStep), idsP: [...(x.schedePrioritarie || []).map(s), ...range.filter(id => !raff(id))], idsR: [...(x.schedeRaffinamento || []).map(s), ...range.filter(raff)] };
        }).filter(e => e.n);
        const elencate = new Set(elenchi.flatMap(e => [...e.idsP, ...e.idsR]));
        for (const e of elenchi)
            for (const [id, q] of perId)
                if (!elencate.has(id) && s(q.sottoStep) === e.n) {
                    (raff(id) ? e.idsR : e.idsP).push(id);
                    elencate.add(id);
                }
        for (const { x, n, idsP, idsR } of elenchi) {
            const p = raccogli(idsP, cod + '-' + n + '-1'), r = raccogli(idsR, cod + '-' + n + '-2');
            const tit = s(x.titolo) || n, schede = [{ id: cod + '-' + n + '-1', k: 1, n: r.length ? 2 : 1, titolo: tit, tipo: 'P', problemi: false, pagine: '', quizFile: '' }];
            if (r.length)
                schede.push({ id: cod + '-' + n + '-2', k: 2, n: 2, titolo: tit + ' · raffinamento', tipo: 'R', problemi: false, pagine: '', quizFile: '' });
            banche.push({ sk: cod + '-' + n + '-1', domande: p });
            if (r.length)
                banche.push({ sk: cod + '-' + n + '-2', domande: r });
            micro.push({ n, schede });
            min += Number(x.durataMin || x.durataBracMin) || 0;
        }
        const resto = [...perId.keys()].filter(id => !usate.has(id));
        if (resto.length) {
            if (!micro.length) {
                const n = sotto + '.1';
                micro.push({ n, schede: [{ id: cod + '-' + n + '-1', k: 1, n: 1, titolo, tipo: 'P', problemi: false, pagine: '', quizFile: '' }] });
                banche.push({ sk: cod + '-' + n + '-1', domande: [] });
            }
            const b = banche[0];
            b.domande.push(...raccogli(resto, b.sk));
        }
        const piene = banche.filter(b => b.domande.length);
        const ripassi = ripassiDi(ps, new Map());
        const sub = programma(micro);
        return { k, cod, nome, sotto, ud: s(meta.unitaDidattica || meta.unita) || gc[1] || '', titolo, min: Number(ps.durataTotaleMin) || min, dataPacchetto: gc.length ? dataDa(gc[gc.length - 1], oggiK) : '',
            sub, banche: piene, ripassi, domande: piene.reduce((a, b) => a + b.domande.length, 0), scartate: scart };
    }
    function ripassiDi(ps, mappa) {
        const out = [];
        for (const a of Array.isArray(ps.ancoraggiRipassoFSRS) ? ps.ancoraggiRipassoFSRS : []) {
            const n = giorniIntervallo(s(a && a.intervallo));
            if (!n)
                continue;
            const target = (Array.isArray(a.target) ? a.target : []).map(x => mappa.get(ImportaParti.numScheda(x)) || '').filter(Boolean);
            const gia = out.find(r => r.giorni === n);
            if (gia) {
                if (target.length)
                    gia.target = [...new Set([...(gia.target || []), ...target])];
                continue;
            }
            out.push(target.length ? { giorni: n, etichetta: s(a.intervallo), target } : { giorni: n, etichetta: s(a.intervallo) });
        }
        return out.sort((x, y) => x.giorni - y.giorni);
    }
    function perSchede(quiz, sez, cod, k, sotto, titolo, totale) {
        const daElenco = new Map(), titoloMicro = new Map();
        let min = 0;
        for (const x of sez) {
            const n = s(x.codice || x.sottoStep);
            if (!n)
                continue;
            titoloMicro.set(n, s(x.titolo) || n);
            min += Number(x.durataBracMin || x.durataMin) || 0;
            for (const [l, tipo] of [[x.schedePrioritarie, 'P'], [x.schedeRaffinamento, 'R']])
                for (const id of l || []) {
                    const m = ImportaParti.numScheda(id);
                    if (m && !daElenco.has(m))
                        daElenco.set(m, { n, tipo, tit: s(x.titolo) || n });
                }
        }
        const ok = (n) => /^\d+(\.\d+)*$/.test(n) && (n === sotto || n.startsWith(sotto + '.'));
        const schede = new Map();
        let primo = 0;
        for (const q of quiz) {
            const n = ImportaParti.numScheda(q.scheda) || primo;
            if (!n)
                continue;
            if (!primo)
                primo = n;
            let c = schede.get(n);
            if (!c) {
                const e = daElenco.get(n), ms = s(q.sottoStep);
                c = { micro: e ? e.n : ok(ms) ? ms : sotto + '.1', tipo: e ? e.tipo : /raffin/i.test(s(q.categoria)) ? 'R' : 'P', qs: [] };
                schede.set(n, c);
            }
            c.qs.push(q);
        }
        const nTot = Math.max(totale, ...schede.keys()), usate = new Set(), perMicro = new Map(), banche = [], mappa = new Map();
        let scartate = 0;
        for (const n of [...schede.keys()].sort((a, b) => a - b)) {
            const c = schede.get(n), sk = cod + '-' + c.micro + '-' + n, dom = [];
            for (const q of c.qs) {
                const d = domanda(q, sk, k);
                if (!d) {
                    scartate++;
                    continue;
                }
                if (usate.has(d.id))
                    continue;
                usate.add(d.id);
                dom.push(d);
            }
            if (!dom.length)
                continue;
            mappa.set(n, sk);
            banche.push({ sk, domande: dom });
            const l = perMicro.get(c.micro) || [];
            perMicro.set(c.micro, l);
            l.push({ id: sk, k: n, n: nTot, titolo: (titoloMicro.get(c.micro) || titolo) + ' · scheda ' + n + (c.tipo === 'R' ? ' (raffinamento)' : ''), tipo: c.tipo, problemi: false, pagine: '', quizFile: '' });
        }
        const micro = [...perMicro.keys()].sort(cmpNum).map(n => ({ n, schede: perMicro.get(n) }));
        return { micro, banche, mappa, scartate, min };
    }
    const vociDi = (p) => p.giorni.flatMap(g => g.voci.filter(v => !v.speciale).map(v => ({ v, data: g.data })));
    function riconosci(t, corsi, piani, oggiK = ymd(oggi())) {
        const ud = udDi(t.sotto), idDrv = CORSO_DRV + ud, c = [];
        let drv = null;
        for (const pk of corsi) {
            if (pk.id.startsWith(CORSO_DRV) && pk.id !== idDrv)
                continue;
            const m = pk.materie.find(x => x.m === t.cod);
            const nativo = !!(m && m.sottostep.some(x => x.k === t.k && !x.innesto));
            const prima = m ? m.sottostep.filter(x => cmpNum(x.n, t.sotto) < 0 && udDi(x.n) === ud).sort((a, b) => cmpNum(a.n, b.n)).pop() : undefined;
            let punti = 10, motivo = 'Corso senza ' + t.nome + ': la aggiunge';
            if (nativo) {
                punti = 100;
                motivo = 'Contiene già ' + t.k + ': le domande vanno sulle sue schede';
            }
            else if (m && pk.step === ud) {
                punti = 90;
                motivo = prima ? t.k + ' va dopo ' + prima.k + ' (stessa UD ' + ud + ')' : 'Stessa UD ' + ud + ' e stessa materia';
            }
            else if (pk.step === ud) {
                punti = 75;
                motivo = 'Stessa UD ' + ud + ': aggiunge ' + t.nome;
            }
            else if (m) {
                punti = Math.max(20, 60 - Math.abs(pk.step - ud) * 5);
                motivo = 'Stessa materia, ma è lo step ' + pk.step;
            }
            else if (pk.proprio)
                punti = 15;
            if (pk.id === idDrv) {
                drv = { id: '', titolo: pk.titolo, punti: 0, motivo: '' };
                continue;
            }
            c.push({ id: pk.id, titolo: pk.titolo, punti, motivo });
        }
        const alto = c.some(x => x.punti >= 75);
        c.push({ id: '', titolo: drv ? drv.titolo : 'Nuovo corso «Step ' + ud + (t.ud ? ' (' + t.ud + ')' : '') + ' · importati»', punti: alto ? 30 : 70,
            motivo: alto ? 'Un corso a parte per la UD ' + ud : 'Nessun tuo corso ha la UD ' + ud + ': ' + (drv ? 'va con gli altri ' + t.nome + ' ' + ud + '.x importati' : 'ne crea uno (ci andranno anche gli altri ' + ud + '.x)') });
        const pacchettoOk = t.dataPacchetto && t.dataPacchetto >= oggiK ? t.dataPacchetto : '';
        const p = [];
        for (const pi of piani) {
            if (pi.id === PIANO_DRV)
                continue;
            const fine = pi.giorni.reduce((m, g) => g.data > m ? g.data : m, ''), finito = !!fine && fine < oggiK, giu = finito ? 70 : 0, cosa = finito ? ' · piano finito il ' + breve(fine) : '';
            const voci = vociDi(pi).filter(x => !x.v.innesto), gia = voci.find(x => x.v.k === t.k), raff = pi.modo === 'raffinamento' ? 25 : 0;
            if (gia) {
                p.push({ id: pi.id, titolo: pi.titolo, punti: 100 - raff - giu, data: gia.data >= oggiK ? gia.data : oggiK, motivo: (gia.data >= oggiK ? 'Già previsto il ' + breve(gia.data) : 'Era previsto il ' + breve(gia.data) + ' (in ritardo): lo porto a oggi') + cosa });
                continue;
            }
            const stessa = voci.filter(x => materiaDi(x.v.k) === t.cod && /^[A-Z]+\d/.test(x.v.k));
            const prec = stessa.filter(x => cmpNum(numeroK(x.v.k), t.sotto) < 0).sort((a, b) => cmpNum(numeroK(a.v.k), numeroK(b.v.k))).pop();
            if (prec) {
                const d = pacchettoOk || [piuGiorni(prec.data, 1), oggiK].sort().pop();
                p.push({ id: pi.id, titolo: pi.titolo, punti: 80 - raff - giu, data: d, motivo: 'Dopo ' + prec.v.k + ' (' + breve(prec.data) + ')' + cosa });
                continue;
            }
            p.push({ id: pi.id, titolo: pi.titolo, punti: (stessa.length ? 60 : 40) - raff - giu, data: pacchettoOk || oggiK, motivo: (stessa.length ? 'Piano con ' + t.nome : 'Piano senza ' + t.nome) + cosa });
        }
        p.push({ id: '', titolo: '📥 Piano «Quiz importati»', punti: 35, data: pacchettoOk || oggiK, motivo: 'Un piano a parte solo per i quiz importati' });
        const ord = (a, b) => b.punti - a.punti;
        return { corsi: c.sort(ord), piani: p.sort(ord) };
    }
    async function elenca() {
        const cartelle = (await Drive.cercaCartelle('quiz')).filter(c => /(^|\s)quiz$/i.test(c.name.trim()));
        const out = [];
        for (const c of cartelle)
            for (const f of await Drive.elencaCompleti(c.id))
                if (/\.json$/i.test(f.name))
                    out.push({ id: f.id, name: f.name, cartella: c.name, modificato: f.modifiedTime || '' });
        return out.sort((a, b) => (Number(eNomeQuiz(b.name)) - Number(eNomeQuiz(a.name))) || a.name.localeCompare(b.name, 'it', { numeric: true }));
    }
    function daTesto(testo, b) {
        const r = Contratto.pacchetti(testo), ps = r.pacchetti.map(p => p).filter(p => ImportaParti.classifica(p) !== 'ignoto');
        if (!ps.length) {
            const j = JsonAI.parseTollerante(testo).dati;
            if (j && typeof j === 'object' && j.formato === 'imcpack-v1' && !Dominio.valida(j))
                return { voci: [{ ...b, tipo: 'ignoto', step: '', json: null, imcpack: j, errore: 'È un corso .imcpack, senza step' }], lettura: r.lettura };
            return { voci: [{ ...b, tipo: 'ignoto', step: '', json: null, errore: r.lettura.errori[0] || r.lettura.avvisi[0] || 'Non è un pacchetto quiz' }], lettura: r.lettura };
        }
        return { voci: ps.map((j, k) => ({ ...b, id: ps.length > 1 ? b.id + '#' + (k + 1) : b.id, tipo: ImportaParti.classifica(j), step: ImportaParti.stepDi(j), json: j })), lettura: r.lettura };
    }
    async function leggiTutti(files) {
        const out = new Array(files.length);
        let i = 0;
        const lavora = async () => {
            while (i < files.length) {
                const n = i++, f = files[n], b = { id: f.id, name: f.name, cartella: f.cartella, modificato: f.modificato || '' };
                try {
                    out[n] = daTesto(await Drive.scaricaTesto(f.id), b).voci;
                }
                catch (e) {
                    if (String(e instanceof Error ? e.message : e) === 'NOLOGIN')
                        throw e;
                    out[n] = [{ ...b, tipo: 'ignoto', step: '', json: null, errore: 'JSON non valido' }];
                }
            }
        };
        await Promise.all([lavora(), lavora(), lavora(), lavora()]);
        return out.flat();
    }
    async function leggiFile(f) { return traduci(JsonAI.leggiFile(await Drive.scaricaTesto(f.id))); }
    function preparaGruppo(g, oggiK = ymd(oggi()), prima = (j) => j) {
        const u = ImportaParti.unisci(g);
        const rapporto = ImportaParti.valida(u.pacchetto, { bloccanti: u.bloccanti, duplicati: u.duplicati, completo: g.tipo === 'intero' || g.stato === 'completo' });
        if (g.tipo === 'parti' && !g.chiusura)
            rapporto.avvisi.unshift('Manca il file di chiusura: importo domande e schede, il piano dei ripassi arriverà con la chiusura');
        if (g.tipo === 'parti' && g.mancanti.length)
            rapporto.avvisi.unshift('Mancano le schede ' + g.mancanti.map(n => 'S' + String(n).padStart(2, '0')).join(', '));
        const t = traduci(prima(u.pacchetto), oggiK);
        if (t.scartate)
            rapporto.avvisi.push(t.scartate + ' domande scartate (opzioni ≠ 4 o «esatta» fuori 0..3)');
        return { t, rapporto };
    }
    const proponi = (t) => riconosci(t, Studio.pkStep(), Studio.pianiAttivi());
    const nomeCorso = (x) => { const p = x.corso && Studio.pkStep().find(c => c.id === x.corso); return p ? p.titolo : 'Step ' + udDi(numeroK(x.k)) + ' · importati'; };
    const nomePiano = (x) => { const p = x.piano && Studio.pkPiani().find(c => c.id === x.piano); return p ? p.titolo : '📥 Quiz importati'; };
    const dove = (x) => nomeCorso(x) + ' · ' + nomePiano(x) + ', ' + (x.data === ymd(oggi()) ? 'oggi' : breve(x.data));
    function pannelloScelta(k, titolo, d, iniziale, etichetta, ok) {
        k = titolo.split(' · ')[0];
        const opz = (l) => l.map((x, i) => [x.id, (i === 0 ? '★ ' : '') + x.titolo]);
        const motivoC = h('div.tenue.piccolo'), motivoP = h('div.tenue.piccolo');
        const giorno = h('input', { type: 'date', 'aria-label': 'Giorno nel piano per ' + k, value: (iniziale && iniziale.data) || d.piani[0].data || ymd(oggi()) });
        const sc = selettore(opz(d.corsi), iniziale && d.corsi.some(x => x.id === iniziale.corso) ? iniziale.corso : d.corsi[0].id, () => aggiorna(false));
        const sp = selettore(opz(d.piani), iniziale && d.piani.some(x => x.id === iniziale.piano) ? iniziale.piano : d.piani[0].id, () => aggiorna(true));
        sc.setAttribute('aria-label', 'Corso di destinazione per ' + k);
        sp.setAttribute('aria-label', 'Piano di destinazione per ' + k);
        function aggiorna(nuovaData) {
            const c = d.corsi.find(x => x.id === sc.value), p = d.piani.find(x => x.id === sp.value);
            motivoC.textContent = c ? '🧭 ' + c.motivo : '';
            motivoP.textContent = p ? '🗓 ' + p.motivo : '';
            if (nuovaData && p && p.data)
                giorno.value = p.data;
        }
        aggiorna(false);
        return h('div.innesto-scelta', { style: { margin: '8px 0', padding: '8px', border: '1px solid var(--bordo, #8884)', borderRadius: '10px' } }, h('div.forte.piccolo', null, 'Dove lo metto? ' + titolo), riga('Corso', sc), motivoC, riga('Piano', sp), motivoP, riga('Giorno', giorno), h('div.bottoni', null, h('button.btn', { 'aria-label': etichetta + ' ' + k, onclick: () => ok({ corso: sc.value, piano: sp.value, data: giorno.value || ymd(oggi()) }) }, '✓ ' + etichetta)));
    }
    function listaInnesti(cont) {
        svuota(cont);
        const l = innesti();
        if (!l.length)
            return;
        cont.appendChild(h('div.gruppo-titolo', null, 'Già nei tuoi programmi'));
        for (const x of l) {
            const zona = h('div'), info = h('div.tenue.piccolo', null, '→ ' + dove(x));
            const cambia = h('button.btn.neutro', { 'aria-label': 'Cambia percorso ' + Studio.sigla(x.k) }, 'Cambia percorso');
            cambia.onclick = () => {
                if (zona.firstChild) {
                    svuota(zona);
                    return;
                }
                const t = { k: x.k, cod: x.cod, nome: x.nome, sotto: numeroK(x.k), ud: x.ud, dataPacchetto: '' };
                zona.appendChild(pannelloScelta(x.k, x.nome + ' ' + numeroK(x.k), proponi(t), { corso: x.corso, piano: x.piano, data: x.data }, 'Sposta qui', scelta => {
                    sposta(x.k, scelta);
                    avviso('🧭 ' + Studio.sigla(x.k) + ' → ' + dove(Stato.prendi(x.id)), 5000);
                    listaInnesti(cont);
                }));
            };
            const togli = h('button.btn-testo', { 'aria-label': 'Togli ' + Studio.sigla(x.k), onclick: () => { chiedi('Togliere ' + Studio.sigla(x.k) + ' dai programmi?', [{ testo: 'Togli', valore: 'si', pericolo: true }], perdita([x])).then(r => { if (r) {
                    eliminaImportati([x], Studio.sigla(x.k) + ' tolto dai programmi.');
                    listaInnesti(cont);
                } }); } }, 'Togli');
            cont.appendChild(h('div.cat-riga', null, h('div', { style: { flex: '1', minWidth: '0' } }, h('div.forte', null, Studio.etichetta(x.k) + ' · ' + x.titolo), info, zona), h('div.bottoni', null, cambia, togli)));
        }
    }
    function gestisci() {
        migraVecchi();
        const cont = h('div');
        foglio({ titolo: 'Percorsi dei quiz importati', corpo: cont });
        listaInnesti(cont);
        if (!cont.firstChild)
            cont.appendChild(h('p.tenue', null, 'Nessun quiz importato da Drive. Usa «📥 Importa quiz da Drive».'));
    }
    const pad2 = (n) => String(n).padStart(2, '0');
    const nomeStep = (step) => { const m = /^(.+?)-(\d+(?:\.\d+)*)$/.exec(step); return m ? m[1].charAt(0).toUpperCase() + m[1].slice(1) + ' ' + m[2] : step; };
    function rigaGruppo(g) {
        const titolo = nomeStep(g.step) + ' · ' + g.totaleSchede + ' schede · ' + g.domande + ' domande · ' + g.parti.length + '/' + (g.partiAttese || '?') + ' parti';
        const stato = g.stato === 'completo' ? '✅ Completo'
            : g.stato === 'senza-chiusura' ? '⏳ Manca il file di chiusura (piano e ripassi)'
                : '🧩 Mancano parti' + (g.mancanti.length ? ': schede ' + g.mancanti.map(n => 'S' + pad2(n)).join(', ') : g.domandeAttese ? ' (' + g.domande + '/' + g.domandeAttese + ' domande)' : '');
        return { titolo, stato };
    }
    function riepilogo(r) {
        const n = r.bloccanti.length, a = r.avvisi.length;
        return h('details.drv-qualita', null, h('summary.piccolo', null, n ? '⛔ ' + n + ' bloccanti (saltati) · ' + a + ' avvisi' : a ? '⚠️ ' + a + ' avvisi di qualità' : '✓ Controllo qualità superato'), h('ul.piccolo', { style: { margin: '4px 0', paddingLeft: '18px' } }, ...r.bloccanti.slice(0, 12).map(x => h('li', { style: { color: 'var(--rosso, #c0392b)' } }, x)), ...r.avvisi.map(x => h('li', null, x)), ...r.righe.map(x => h('li.tenue', null, x))));
    }
    function mostraGruppi(letti, lista, gia, f) {
        const gruppi = ImportaParti.raggruppa(letti.filter(x => x.tipo !== 'ignoto')), ignoti = letti.filter(x => x.tipo === 'ignoto');
        for (const g of gruppi) {
            const esito = h('div.tenue.piccolo'), zona = h('div');
            let prep = null, errore = '';
            try {
                prep = preparaGruppo(g, undefined, rinumera);
            }
            catch (e) {
                errore = String(e instanceof Error ? e.message : e);
            }
            const man = g.files[0].id.startsWith('man-'), etichetta = g.tipo === 'intero' && !(man && g.step) ? g.files[0].name : nomeStep(g.step);
            const btn = h('button.btn', { 'aria-label': 'Importa ' + etichetta }, Stato.prendi('inn-' + (prep ? prep.t.k : '')) ? 'Reimporta' : 'Importa');
            if (!prep) {
                btn.disabled = true;
                esito.textContent = '✗ ' + errore;
            }
            btn.onclick = () => {
                if (!prep)
                    return;
                const { t, rapporto } = prep, d = proponi(t), prima = Stato.prendi('inn-' + t.k);
                svuota(zona);
                esito.textContent = 'Riconosciuto: ' + t.nome + ' ' + t.sotto + (t.ud ? ' · ' + t.ud : '') + ' · ' + t.domande + ' domande' + (t.scartate ? ' (' + t.scartate + ' scartate)' : '') + (t.dataPacchetto ? ' · pacchetto del ' + breve(t.dataPacchetto) : '');
                zona.appendChild(pannelloScelta(t.k, t.nome + ' ' + t.sotto + ' · ' + t.titolo, d, prima ? { corso: prima.corso, piano: prima.piano, data: prima.data } : null, 'Inserisci', sc => {
                    const t0 = performance.now(), inn = salva(t, sc, etichetta, { accumula: g.tipo === 'parti', rapporto });
                    console.info('ImportaDrive.salva', t.k, t.domande, 'domande', Math.round(performance.now() - t0), 'ms');
                    svuota(zona);
                    btn.textContent = 'Reimporta';
                    esito.textContent = '✓ ' + t.domande + ' domande in Banca · ' + dove(inn) + (g.tipo === 'parti' && !g.chiusura ? ' · il piano arriverà con il file di chiusura' : '');
                    listaInnesti(gia);
                    avviso('📥 ' + Studio.sigla(t.k) + ' → ' + dove(inn), 5000, () => { f.chiudi(); vai('oggi'); });
                }));
            };
            let titolo, sotto;
            if (g.tipo === 'intero') {
                titolo = etichetta;
                sotto = '📁 ' + g.files[0].cartella + (man || eNomeQuiz(g.files[0].name) ? '' : ' · schema da verificare');
            }
            else {
                const r = rigaGruppo(g);
                titolo = r.titolo;
                sotto = '📁 ' + g.files[0].cartella + ' · ' + r.stato;
            }
            lista.appendChild(h('div.cat-riga', { 'data-step': g.step }, h('div', { style: { flex: '1', minWidth: '0' } }, h('div.forte', { style: { overflowWrap: 'anywhere' } }, titolo), h('div.tenue.piccolo.drv-stato', null, sotto), prep ? riepilogo(prep.rapporto) : null, esito, zona), btn));
        }
        for (const x of ignoti) {
            if (x.imcpack) {
                const esito = h('div.tenue.piccolo');
                const btn = h('button.btn', { type: 'button', 'aria-label': 'Importa come corso ' + x.name, onclick: () => {
                        try {
                            const r = Dominio.importa(x.imcpack);
                            btn.disabled = true;
                            esito.textContent = '✓ «' + r.pk.titolo + '»: ' + r.domande + ' domande' + (r.scartate ? ' (' + r.scartate + ' scartate perché incomplete)' : '') + '. Lo trovi in Studio.';
                        }
                        catch (e) {
                            esito.textContent = '✗ ' + String(e instanceof Error ? e.message : e);
                        }
                    } }, 'Importa come corso');
                lista.appendChild(h('div.cat-riga', null, h('div', { style: { flex: '1', minWidth: '0' } }, h('div.forte', { style: { overflowWrap: 'anywhere' } }, x.name), h('div.tenue.piccolo', null, '📁 ' + x.cartella + ' · ' + x.errore + ': si importa a sé, con il suo programma.'), esito), btn));
                continue;
            }
            lista.appendChild(h('div.cat-riga', null, h('div', { style: { flex: '1', minWidth: '0' } }, h('div.forte', { style: { overflowWrap: 'anywhere' } }, x.name), h('div.tenue.piccolo', null, '📁 ' + x.cartella + ' · ✗ ' + (x.errore || 'non riconosciuto') + ' (saltato)'))));
        }
        const corsi = ignoti.filter(x => x.imcpack).length, non = ignoti.length - corsi;
        return gruppi.length + (gruppi.length === 1 ? ' pacchetto trovato' : ' pacchetti trovati') + (corsi ? ', ' + corsi + (corsi === 1 ? ' corso .imcpack' : ' corsi .imcpack') : '') + (non ? ' (' + non + ' non riconosciuti)' : '') + (gruppi.length ? '. «Importa» riconosce dove va nei tuoi programmi: puoi cambiarlo prima di confermare.' : '.');
    }
    function manuale(pronti, gia, f) {
        const stato = h('p.tenue.piccolo', { role: 'status' }), lista = h('div.lista-drv');
        let n = 0;
        const leggiTesti = (testi) => pronti.then(() => {
            svuota(lista);
            const voci = [], tronche = [];
            for (const x of testi) {
                const r = daTesto(x.testo, { id: 'man-' + (++n), name: x.name, cartella: x.cartella, modificato: '' });
                voci.push(...r.voci);
                if (r.lettura.troncato)
                    tronche.push(r.lettura);
            }
            stato.textContent = mostraGruppi(voci, lista, gia, f);
            for (const l of tronche) {
                const copia = async () => { const p = Contratto.continua(l); try {
                    await navigator.clipboard.writeText(p);
                    avviso('Prompt copiato: incollalo in Gemini.');
                }
                catch (_) {
                    area.value = p;
                    avviso('Appunti non disponibili: il prompt è nel riquadro, copialo da lì.', 6000);
                } };
                lista.appendChild(h('div.cat-riga', null, h('div.tenue.piccolo', { style: { flex: '1', minWidth: '0' } }, '✂️ La risposta si è interrotta a metà' + (l.ultimoCompleto ? ' dopo «' + l.ultimoCompleto.slice(0, 60) + '…»' : '') + ': le domande complete si importano, per le altre chiedi a Gemini di continuare.'), h('button.btn.neutro', { type: 'button', 'aria-label': 'Copia prompt continua da qui', onclick: copia }, '📋 Copia «continua da qui»')));
            }
        }).catch((e) => { stato.textContent = '⚠️ ' + String(e instanceof Error ? e.message : e); });
        const area = h('textarea', { rows: 5, 'aria-label': 'Testo da importare', placeholder: 'Incolla qui la risposta di Gemini (anche più blocchi di codice)…', style: { width: '100%', boxSizing: 'border-box' } });
        const zonaTesto = h('div', { hidden: true }, area, h('button.btn', { type: 'button', onclick: () => leggiTesti([{ testo: area.value, name: 'Testo incollato', cartella: 'incollato' }]) }, 'Leggi'));
        const scegli = h('input', { type: 'file', accept: '.json,.txt,application/json,text/plain', multiple: true, 'aria-label': 'File da importare', style: { display: 'none' },
            onchange: async () => { const fs = Array.from(scegli.files || []); scegli.value = ''; leggiTesti(await Promise.all(fs.map(async (x) => ({ testo: await x.text(), name: x.name, cartella: 'file' })))); } });
        return h('div.drv-manuale', null, h('div', { style: { display: 'flex', gap: '8px', flexWrap: 'wrap' } }, h('button.btn.neutro', { type: 'button', 'aria-label': 'Incolla testo', onclick: () => { zonaTesto.hidden = !zonaTesto.hidden; if (!zonaTesto.hidden)
                area.focus(); } }, 'Incolla testo'), h('button.btn.neutro', { type: 'button', 'aria-label': 'Scegli file', onclick: () => scegli.click() }, 'Scegli file'), scegli), zonaTesto, stato, lista);
    }
    function apri() {
        migraVecchi();
        const stato = h('p.tenue', { role: 'status' }, 'Cerco le cartelle «… quiz» su Drive…');
        const gia = h('div'), lista = h('div.lista-drv');
        const pronti = caricaStrumentiQuiz().catch((e) => { throw new Error('Strumenti quiz non disponibili: ' + e.message); });
        const corpo = h('div', null, stato, lista, gia);
        const f = foglio({ titolo: 'Quiz già pronti su Drive', corpo });
        corpo.insertBefore(manuale(pronti, gia, f), stato);
        listaInnesti(gia);
        if (!Drive.pronto) {
            svuota(stato);
            stato.append('Senza Drive collegato: incolla la risposta di Gemini o scegli i file .json. ', h('button.btn.neutro', { type: 'button', onclick: () => { f.chiudi(); serveGoogle(); } }, 'Collega Drive'));
            return;
        }
        Promise.all([elenca(), pronti]).then(async ([files]) => {
            if (!files.length) {
                stato.textContent = 'Nessun .json nelle cartelle «… quiz» del tuo Drive.';
                return;
            }
            stato.textContent = 'Leggo ' + files.length + ' file…';
            stato.textContent = mostraGruppi(await leggiTutti(files), lista, gia, f);
        }).catch((e) => {
            console.warn('ImportaQuiz.elenca', e);
            const m = String(e instanceof Error ? e.message : e);
            stato.textContent = /^Strumenti quiz/.test(m) ? '⚠️ ' + m : Drive.leggibile(e);
        });
    }
    return { traduci, rinumera, domanda, riconosci, elenca, daTesto, leggiFile, preparaGruppo, proponi, pannelloScelta, apri, gestisci, eNomeQuiz };
})();
