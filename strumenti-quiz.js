"use strict";
const Centro = (() => {
    const s = (x) => typeof x === 'string' ? x.trim() : x == null ? '' : String(x).trim();
    const slug = (x) => String(x || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z]+/g, '');
    const nelloStep = (m, step) => /^\d+(\.\d+)*$/.test(m) && m.startsWith(step + '.');
    const due = (n) => String(n).padStart(2, '0');
    const prefisso = (o) => slug(o.materia) + '-' + s(o.step);
    const nomeParte = (o, da, a = da) => prefisso(o) + '-s' + da + (a !== da ? '-' + a : '');
    const codiceDi = (o) => s(o.codice).toUpperCase().replace(/[^A-Z]/g, '') || 'X';
    function daPiano(p, step) {
        step = s(step);
        const avvisi = [...(p.avvisi || [])], schede = [], blocchi = [], numeri = [];
        for (const b of p.blocchi || []) {
            const micro = b.copre.flatMap(c => c.micro);
            const dentro = b.codice === step || nelloStep(b.codice, step) || micro.some(m => nelloStep(m, step));
            if (!dentro) {
                avvisi.push('Blocco ' + b.codice + ' (' + b.titolo + ') non è dello step ' + step + ': ignorato');
                continue;
            }
            blocchi.push(b.titolo);
            const cat = /raffin/i.test(b.titolo) ? 'raffinamento' : 'prioritaria';
            for (const c of b.copre) {
                const validi = c.micro.filter(m => nelloStep(m, step)), fuori = c.micro.filter(m => !nelloStep(m, step));
                if (fuori.length)
                    avvisi.push('Microstep fuori dallo step ' + step + ': ' + fuori.join(', ') + (validi.length ? '' : ' → scheda in ' + step + '.1'));
                for (const n of c.schede) {
                    numeri.push(n);
                    schede.push({ n, micro: validi.length ? validi : [step + '.1'], categoria: cat, blocco: b.titolo });
                }
            }
        }
        if (numeri.some((n, i) => n !== i + 1)) {
            avvisi.push('Schede rinumerate 1–' + schede.length + ' nell\'ordine del piano (erano ' + numeri.map(n => 'S' + n).join(' ') + ')');
            schede.forEach((x, i) => { x.n = i + 1; });
        }
        if (!schede.length)
            avvisi.push('Nessuna scheda per lo step ' + step);
        const inclusi = new Set(schede.flatMap(x => x.micro));
        const programma = p.programma && {
            step: { ...p.programma.step, prerequisiti: p.programma.step.prerequisiti?.filter(k => k !== step && !nelloStep(k, step)) },
            microstep: Object.fromEntries(Object.entries(p.programma.microstep).filter(([k]) => inclusi.has(k)).map(([k, v]) => [k, {
                    ...v, prerequisiti: v.prerequisiti?.filter(n => n !== k && n !== step && (!nelloStep(n, step) || inclusi.has(n))),
                }])),
        };
        return { step, schede, blocchi, avvisi, ...(programma && { programma }) };
    }
    function schede(p, o) {
        const cod = codiceDi(o);
        return p.schede.map(x => ({ n: x.n, sigla: 'S' + due(x.n), id: cod + '-' + x.micro[0] + '-' + x.n, micro: x.micro.slice(), categoria: x.categoria, blocco: x.blocco }));
    }
    const fonte = (x) => x.fonte || x.micro[0];
    function gruppi(p) {
        const m = new Map();
        for (const x of p.schede) {
            const l = m.get(x.micro[0]) || [];
            l.push(x);
            m.set(x.micro[0], l);
        }
        return [...m.entries()].map(([micro, schede]) => ({ micro, schede }));
    }
    const copia = (p) => JSON.parse(JSON.stringify(p));
    function nuovoCodice(p, ms) {
        const padre = ms.slice(0, ms.lastIndexOf('.')), usati = p.schede.flatMap(x => [...x.micro, fonte(x)]);
        let max = 0;
        for (const m of usati) {
            const r = m.slice(padre.length + 1);
            if (m.startsWith(padre + '.') && /^\d+$/.test(r))
                max = Math.max(max, +r);
        }
        return padre + '.' + (max + 1);
    }
    function unisci(p, a, b) {
        const q = copia(p);
        if (a === b)
            return q;
        const finto = (q.nuovi || []).includes(b);
        for (const x of q.schede)
            if (x.micro[0] === b) {
                x.fonte = fonte(x);
                x.micro = [...new Set([a, ...x.micro.filter(m => !(finto && m === b))])];
                if (x.fonte === b && finto)
                    delete x.fonte;
                if (x.fonte === x.micro[0])
                    delete x.fonte;
            }
        if (finto)
            q.nuovi = q.nuovi.filter(m => m !== b);
        if (q.nuovi && !q.nuovi.length)
            delete q.nuovi;
        return q;
    }
    function dividi(p, ms, dopo) {
        const q = copia(p), g = q.schede.filter(x => x.micro[0] === ms), i = g.findIndex(x => x.n === dopo);
        if (i < 0 || i >= g.length - 1)
            return null;
        const cod = nuovoCodice(q, ms);
        for (const x of g.slice(i + 1)) {
            x.fonte = fonte(x);
            x.micro = [cod, ...x.micro.slice(1).filter(m => m !== cod)];
        }
        q.nuovi = [...(q.nuovi || []), cod];
        return q;
    }
    function minutiMicro(p, minB = 50) {
        const g = gruppi(p), m = ripartisci(Math.max(1, p.blocchi.length) * minB, g.map(x => x.schede.length)), out = {};
        g.forEach((x, i) => { out[x.micro] = m[i]; });
        return out;
    }
    const MAX_CONCETTI = 4;
    function proposte(p, sg, lingua) {
        const out = [], g = gruppi(p), minB = sg.minBlocco || 50, sess = sg.minSessione || minB, min = minutiMicro(p, minB);
        const concetti = (ms) => [...new Set((sg.concetti && sg.concetti[ms] || []).map(c => String(c || '').trim().toLowerCase()).filter(Boolean))];
        for (const x of g) {
            if (x.schede.length < 2)
                continue;
            const nc = concetti(x.micro).length, perche = nc > MAX_CONCETTI ? nc + ' concetti nuovi (più di ' + MAX_CONCETTI + ')' : min[x.micro] > sess ? '~' + min[x.micro] + ' min (più di una sessione da ' + sess + ')' : '';
            if (perche)
                out.push({ tipo: 'dividi', micro: x.micro, dopo: x.schede[Math.ceil(x.schede.length / 2) - 1].n, motivo: 'Dividi ' + x.micro + '? ' + perche });
        }
        const unita = g.map(x => {
            const f = fonte(x.schede[0]), pg = sg.pagine && sg.pagine[f], cc = concetti(x.micro);
            return { uid: x.micro, titolo: [...new Set(x.schede.map(y => y.blocco))].join(' · ') || x.micro, concettiChiave: cc.length >= 2 ? cc : undefined, pagine: pg, fileId: pg ? 'libro' : undefined };
        });
        for (const d of Copertura.coppie(unita, lingua).duplicati)
            out.push({ tipo: 'unisci', micro: d.a, con: d.b, motivo: 'Unisci ' + d.b + ' a ' + d.a + '? Stessi concetti e pagine sovrapposte al ' + Math.round(d.sovrapp * 100) + '%' });
        return out;
    }
    function riallinea(vecchio, flusso, nuovo) {
        const ok = !!vecchio && !!flusso && !nuovo.azzera;
        return nuovo.schede.map(x => {
            const v = ok ? vecchio.schede.find(y => y.n === x.n) : undefined, f = v ? flusso.find(y => y.n === x.n) : undefined;
            return f && fonte(v) === fonte(x) && v.categoria === x.categoria ? { ...f } : { n: x.n, stato: 'da-fare' };
        });
    }
    const dataBreve = (d) => { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s(d)); return m ? m[3] + '/' + m[2] + '/' + m[1] : ''; };
    function ripartisci(tot, pesi) {
        const somma = pesi.reduce((a, b) => a + b, 0) || 1;
        const out = pesi.map(p => Math.floor(tot * p / somma));
        let resto = tot - out.reduce((a, b) => a + b, 0);
        for (let i = 0; resto > 0 && out.length; i = (i + 1) % out.length, resto--)
            out[i]++;
        return out;
    }
    function chiusura(p, o) {
        const pref = prefisso(o), cod = codiceDi(o), step = s(o.step) || p.step, per = o.perScheda || 18, minB = o.minBlocco || 50;
        const sigla = (n) => pref + '-S' + due(n);
        const perMicro = new Map();
        for (const x of p.schede) {
            const l = perMicro.get(x.micro[0]) || [];
            l.push(x);
            perMicro.set(x.micro[0], l);
        }
        const nBlocchi = Math.max(1, p.blocchi.length), durata = nBlocchi * minB;
        const voci = [...perMicro.entries()], minuti = ripartisci(durata, voci.map(([, l]) => l.length));
        const sottoSchede = voci.map(([micro, l], i) => {
            const didattica = p.programma?.microstep[micro];
            return {
                codice: micro, titolo: didattica?.titolo || l[0].blocco || micro,
                microstep: [...new Set(l.flatMap(x => x.micro))], durataMin: minuti[i], wakefulRestMin: 12,
                schedePrioritarie: l.filter(x => x.categoria === 'prioritaria').map(x => sigla(x.n)),
                schedeRaffinamento: l.filter(x => x.categoria === 'raffinamento').map(x => sigla(x.n)),
                ...(didattica && { didattica: { ...didattica, verificaMin: didattica.verificaMin === undefined ? undefined : Math.min(didattica.verificaMin, minuti[i]) } }),
            };
        });
        const prio = p.schede.filter(x => x.categoria === 'prioritaria').map(x => sigla(x.n)), raff = p.schede.filter(x => x.categoria === 'raffinamento').map(x => sigla(x.n));
        const tutte = p.schede.map(x => sigla(x.n)), base = prio.length ? prio : tutte;
        const titolo = s(o.titolo) || p.blocchi[0] || step, data = dataBreve(o.data || '');
        const programma = {};
        if (data)
            programma.formatoGeneraMjs = [cod + '|' + (s(o.unita) || 'UD' + step.split('.')[0]) + '|' + titolo + '|' + p.schede.length + '|' + step + '|' + data];
        programma.pianoStrutturato = {
            materiaCodice: cod, step, origine: 'ai_neuro', durataTotaleMin: durata, blocchiBRAC: nBlocchi, sottoSchede,
            ...(p.programma && { didattica: p.programma.step }),
            ancoraggiRipassoFSRS: [{ intervallo: '+1g', target: base }, { intervallo: '+3g', target: base }, { intervallo: '+7g', target: raff.length ? raff : tutte }],
        };
        const meta = { schemaVersion: 2, origine: 'centro', materia: s(o.materia), codiceMateria: cod, unita: s(o.unita) || 'UD' + step.split('.')[0], stepId: pref, sottoStep: step, titolo,
            domandeTotali: p.schede.length * per, ripartizioneSchede: { totale: p.schede.length } };
        if (s(o.archetipo))
            meta.archetipo = s(o.archetipo);
        return { meta, programmaCalendario: programma };
    }
    const arrivata = (x) => x.stato === 'arrivata';
    function passoDi(r) {
        if (!s(r.materia) || !s(r.step))
            return 1;
        const sc = r.schede || [], e = r.esiti || {};
        if (!r.piano || !sc.length)
            return 2;
        if (!sc.every(arrivata))
            return 3;
        if (!e.controllato)
            return 4;
        if ((e.daCorreggere || 0) > 0)
            return 5;
        return e.provato ? 7 : 6;
    }
    const prossimaScheda = (r) => ((r.schede || []).filter(x => !arrivata(x)).sort((a, b) => a.n - b.n)[0] || { n: 0 }).n;
    const cmpNum = (a, b) => { const x = a.split('.').map(Number), y = b.split('.').map(Number); for (let i = 0; i < Math.max(x.length, y.length); i++) {
        const d = (x[i] || 0) - (y[i] || 0);
        if (d)
            return d;
    } return 0; };
    const DATA_FISSA = '2000-01-01';
    function albero(gruppi) {
        const perCartella = new Map();
        for (const g of gruppi) {
            const cartella = (g.files[0] && g.files[0].cartella) || '';
            const st = { chiave: g.chiave, step: g.step, sotto: '', stato: g.stato, schede: 0, domande: 0, microstep: [] };
            try {
                const tr = ImportaQuiz.traduci(ImportaParti.unisci(g).pacchetto, DATA_FISSA), dom = new Map(tr.banche.map(b => [b.sk, b.domande.length]));
                st.sotto = tr.sotto;
                st.domande = tr.domande;
                st.microstep = tr.sub.microstep.map(m => ({ n: m.n, schede: m.schede.map(x => x.k), domande: m.schede.reduce((a, x) => a + (dom.get(x.id) || 0), 0) }));
                st.schede = st.microstep.reduce((a, m) => a + m.schede.length, 0);
            }
            catch (e) {
                st.errore = e.message;
            }
            const l = perCartella.get(cartella) || [];
            l.push(st);
            perCartella.set(cartella, l);
        }
        return [...perCartella.entries()].sort(([a], [b]) => a.localeCompare(b, 'it'))
            .map(([cartella, steps]) => ({ cartella, steps: steps.sort((a, b) => cmpNum(a.sotto, b.sotto) || a.step.localeCompare(b.step)) }));
    }
    function filtra(j, scelti) {
        const out = JSON.parse(JSON.stringify(j)), ok = new Set(scelti.map(s));
        const ps = (out.programmaCalendario && out.programmaCalendario.pianoStrutturato) || null;
        const quiz = Array.isArray(out.quiz) ? out.quiz : [], tieni = (x) => ok.has(s(x.codice || x.sottoStep));
        const sez = (Array.isArray(out.sottoSchede) ? out.sottoSchede : ps && Array.isArray(ps.sottoSchede) ? ps.sottoSchede : []).filter(x => x && tieni(x));
        const ampliato = quiz.some(q => q && ImportaParti.numScheda(q.scheda));
        let resta, bersaglio = null;
        if (ampliato) {
            const numeri = new Set();
            for (const m of ImportaQuiz.traduci(j, DATA_FISSA).sub.microstep)
                if (ok.has(m.n))
                    for (const x of m.schede)
                        numeri.add(x.k);
            const primo = ImportaParti.numScheda((quiz.find(q => q && ImportaParti.numScheda(q.scheda)) || {}).scheda);
            resta = q => numeri.has(ImportaParti.numScheda(q.scheda) || primo);
            bersaglio = t => numeri.has(ImportaParti.numScheda(t));
        }
        else {
            const ids = new Set(sez.flatMap(x => [...(x.schedePrioritarie || []), ...(x.schedeRaffinamento || []), ...(x.rangeId || [])].map(s)));
            resta = q => ids.has(s(q.id)) || ok.has(s(q.sottoStep));
        }
        out.quiz = quiz.filter(q => q && resta(q));
        if (Array.isArray(out.sottoSchede))
            out.sottoSchede = out.sottoSchede.filter(x => x && tieni(x));
        if (ps) {
            if (Array.isArray(ps.sottoSchede))
                ps.sottoSchede = ps.sottoSchede.filter(x => x && tieni(x));
            const min = sez.reduce((a, x) => a + (Number(x.durataMin || x.durataBracMin) || 0), 0);
            if (min > 0)
                ps.durataTotaleMin = min;
            if (bersaglio && Array.isArray(ps.ancoraggiRipassoFSRS)) {
                const b = bersaglio;
                ps.ancoraggiRipassoFSRS = ps.ancoraggiRipassoFSRS.filter(a => a).map(a => Array.isArray(a.target) && a.target.length ? { ...a, target: a.target.filter(t => b(s(t))) } : a)
                    .filter(a => !Array.isArray(a.target) || a.target.length);
            }
        }
        out.meta = { ...(out.meta || {}), domandeTotali: out.quiz.length };
        return out;
    }
    const codiceVoce = (v) => MappaPagine.codiceVoce(s(v.capitolo));
    function pagineMicrostep(indice, mappa, ms) {
        return MappaPagine.dallIndice(indice || [], mappa, s(ms));
    }
    function mappaAuto(etichette, numeriPerPagina) {
        return (etichette && MappaPagine.daEtichette(etichette)) || MappaPagine.daStampati(numeriPerPagina || []);
    }
    function descriviMappa(m) {
        if (!m || (!m.tratti.length && m.fonte !== 'nessuna'))
            return '⚪ pagine non rilevate: indicale tu a mano (pagina del libro = pagina del PDF)';
        if (m.fonte === 'nessuna')
            return '⚪ senza numeri di pagina: si cita per capitolo e paragrafo';
        const n = m.tratti.length, tratti = n > 1 ? ', ' + n + ' tratti' : '';
        if (m.fonte === 'mano')
            return '🟢 pagine esatte (indicate a mano' + tratti + ')';
        if (m.fonte === 'auto-etichette')
            return '🟢 pagine esatte (etichette del PDF' + tratti + ')';
        return '🟡 pagine stimate dai numeri stampati' + (n > 1 ? ' (' + n + ' tratti)' : '') + ': controllale con la prova';
    }
    const idLibro = (materia, nome) => FontiStudio.idLibro(materia, nome);
    function libroDa(materia, l, prec) {
        const base = prec && !prec.deleted ? { ...prec } : { id: idLibro(materia, l.nome), type: 'libro', updatedAt: 0, nome: l.nome, materia, pdf: [], fonte: 'auto', mappa: null };
        base.nome = l.nome;
        base.materia = materia;
        base.pdf = l.pdf.map(nome => {
            const sd = l.segmenti ? MasterPrompt.segmentoDa(nome) : null, noto = base.pdf.find(p => p.nome === nome);
            return { ...noto, nome, ...(sd ? { segmentoDa: sd } : {}) };
        });
        if (l.lettura)
            base.lettura = l.lettura;
        const misuraNuova = l.mappa && l.mappa.fonte !== 'mano' && l.mappa.fonte !== 'nessuna' ? l.mappa : null;
        if (misuraNuova)
            return MappaLibro.conMisura(base, misuraNuova);
        const b = MappaLibro.daVecchio(base);
        b.misurata = MappaLibro.misurataDi(b);
        if (b.mappa === undefined)
            b.mappa = null;
        return b;
    }
    function unisciSegmenti(segmenti) {
        const con = segmenti.filter(x => x.mappa && x.mappa.tratti.length);
        if (!con.length)
            return null;
        const tratti = con.flatMap(x => x.mappa.tratti.map(t => ({ pdfDa: t.pdfDa + x.base, pdfA: t.pdfA + x.base, stampDa: t.stampDa })));
        const stimata = con.some(x => x.mappa.affidabilita !== 'esatta');
        return { fonte: con.every(x => x.mappa.fonte === 'auto-etichette') ? 'auto-etichette' : 'auto-stampati', tratti, affidabilita: stimata ? 'stimata' : 'esatta' };
    }
    function descriviLibro(r) {
        let s = r.fonte === 'indice' ? '📑 capitoli dall’indice · ' + (r.mappa ? descriviMappa(r.mappa) : '🟡 pagine stimate dall’indice (PDF non mappato)') : descriviMappa(r.mappa);
        if (r.prova) {
            const [a, m, g] = r.prova.quando.split('-');
            s += ' · provata il ' + g + '/' + m + '/' + a + ': ' + r.prova.ok + '/' + r.prova.tot;
        }
        return s;
    }
    function paginePer(libri, micro) {
        const out = {};
        for (const ms of micro)
            for (const l of libri) {
                if (!l || l.deleted || !l.indice || !l.indice.length)
                    continue;
                const p = pagineMicrostep(l.indice, l.mappa, ms);
                if (p) {
                    out[ms] = p;
                    break;
                }
            }
        return out;
    }
    const MAX_PAGINE = 40;
    function terminiMicro(indice, ms, altri) {
        const v = (indice || []).find(x => codiceVoce(x) === s(ms));
        return [v ? s(v.capitolo).replace(/^\s*\d+(?:\.\d+)*\s*/, '') : '', ...altri.map(x => s(x))].filter((x, i, a) => x && a.indexOf(x) === i);
    }
    function trattoMigliore(c) {
        const forte = c.riscontri.find(r => r.classe === 'trattazione' || r.classe === 'approfondimento' || r.classe === 'applicazione');
        const tr = c.tratti.slice().sort((a, b) => a.da - b.da), i = forte ? tr.findIndex(t => forte.n >= t.da && forte.n <= t.a) : -1;
        if (i < 0)
            return null;
        let da = tr[i].da, a = tr[i].a, sx = i - 1, dx = i + 1;
        for (;;) {
            const L = sx >= 0 && da - tr[sx].a <= 3 && a - tr[sx].da + 1 <= MAX_PAGINE ? tr[sx] : null, R = dx < tr.length && tr[dx].da - a <= 3 && tr[dx].a - da + 1 <= MAX_PAGINE ? tr[dx] : null;
            if (L) {
                da = L.da;
                sx--;
            }
            else if (R) {
                a = R.a;
                dx++;
            }
            else
                break;
        }
        if (c.riscontri.some(r => r.n >= da && r.n <= a && (r.classe === 'trattazione' || r.classe === 'approfondimento'))) {
            const esercizi = new Set(c.riscontri.filter(r => r.raccoltaEsercizi).map(r => r.n));
            while (esercizi.has(da))
                da++;
            while (esercizi.has(a))
                a--;
        }
        return [da, Math.min(a, da + MAX_PAGINE - 1)];
    }
    function pagineTrovate(l, testi, ms, termini, lingua, verificate = []) {
        const m = l.mappa && l.mappa.tratti.length && l.mappa.fonte !== 'nessuna' ? l.mappa : null;
        const daIndice = l.indice && l.indice.length ? pagineMicrostep(l.indice, l.mappa, ms) : null;
        const iv = daIndice && daIndice.pdfDa !== null && daIndice.pdfA !== null ? [daIndice.pdfDa, daIndice.pdfA] : undefined;
        const corr = (l.pagineMano || {})[s(ms)] || {};
        const copertura = IndicePagine.copertura(IndicePagine.costruisci(l.nome, testi, lingua), termini, { intervallo: iv, verificate, incluse: corr.incluse, escluse: corr.escluse });
        if (daIndice && daIndice.pdfDa !== null)
            return { pagine: daIndice, copertura, fonte: 'indice' };
        const t = trattoMigliore(copertura);
        if (!t)
            return { pagine: null, copertura, fonte: 'testo' };
        const st = (n) => { const x = m ? MappaPagine.aStampata(m, n) : null; return x !== null ? x : n; };
        return { pagine: { stampDa: st(t[0]), stampA: st(t[1]), pdfDa: t[0], pdfA: t[1], affidabilita: m ? m.affidabilita : 'nessuna' }, copertura, fonte: 'testo' };
    }
    function descriviTrovate(x) {
        const st = x.copertura.stato === 'coperto' ? '🟢 trattato' : x.copertura.stato === 'da_verificare' ? '🟡 da verificare' : '🔴 non trovato';
        if (!x.pagine)
            return st + ' nel libro: nessuna pagina tratta il microstep (controlla il programma o indica le pagine a mano)';
        const p = x.pagine, pdf = p.pdfDa === null ? 'PDF da individuare' : p.pdfA === null ? 'PDF ' + p.pdfDa + ', fine da confermare' : p.pdfDa === p.pdfA ? 'PDF ' + p.pdfDa : 'PDF ' + p.pdfDa + '–' + p.pdfA;
        return st + ' · ' + (x.fonte === 'indice' ? 'pagine dall’indice' : 'pagine trovate nel testo') + ': p. ' + p.stampDa + (p.stampA !== null && p.stampA !== p.stampDa ? '–' + p.stampA : '') + ' (' + pdf + ')'
            + (x.copertura.stato === 'da_verificare' ? ' — un solo segnale: verifica le citazioni dopo l’import' : '');
    }
    function paroleChiave(q) {
        const o = Array.isArray(q.opzioni) ? q.opzioni : [], e = q.esatta;
        return MappaPagine.parole(String(q.domanda || '') + ' ' + (typeof e === 'number' && typeof o[e] === 'string' ? o[e] : ''));
    }
    const verificabile = (m) => !!m && m.fonte !== 'nessuna' && m.tratti.length > 0;
    function pagineDaLeggere(qs, m) {
        const pagine = new Set();
        if (verificabile(m))
            for (const q of qs)
                if (typeof q.fonte === 'string')
                    MappaPagine.verifica(m, q.fonte, p => { pagine.add(p); return ''; }, ['x']);
        return [...pagine].filter(p => p > 0).sort((a, b) => a - b);
    }
    const cambiaPagina = (t, da, a) => t.replace(new RegExp('(\\bpp?\\.\\s*)' + String(da) + '\\b', 'i'), '$1' + String(a));
    function verificaCitazioni(qs, m, testoPagina) {
        const out = { qs: [...qs], registro: [], problemi: [], ok: 0, dubbi: [], verificate: [] };
        const segna = (p) => { const n = p !== null ? MappaPagine.aPdf(m, p) : null; if (n !== null && !out.verificate.includes(n))
            out.verificate.push(n); };
        if (!verificabile(m))
            return out;
        qs.forEach((q, i) => {
            if (typeof q.fonte !== 'string' || !q.fonte.trim())
                return;
            const id = String(q.id), v = MappaPagine.verifica(m, q.fonte, testoPagina, paroleChiave(q));
            const vecchia = (/\bpp?\.\s*(\d{1,5}|[ivxlcdm]+)\b/i.exec(q.fonte) || [])[1];
            if (v.esito === '✅') {
                out.ok++;
                segna(v.pagina);
            }
            else if (v.esito === '❓')
                out.dubbi.push(id);
            else if (v.esito === '↔' && vecchia && v.pagina !== null) {
                const n = { ...q, fonte: cambiaPagina(q.fonte, vecchia, v.pagina) };
                if (typeof q.sourceRef === 'string')
                    n.sourceRef = cambiaPagina(q.sourceRef, vecchia, v.pagina);
                if (typeof q.spiegazione === 'string')
                    n.spiegazione = q.spiegazione.replace(/\[\[[^\]]*\]\]/g, c => cambiaPagina(c, vecchia, v.pagina));
                out.qs[i] = n;
                segna(v.pagina);
                out.registro.push(id + ': p. ' + vecchia + ' → p. ' + v.pagina + ' (i concetti sono sulla pagina accanto)');
            }
            else
                out.problemi.push({ sev: 'err', id, msg: 'citazione p. ' + (vecchia || v.pagina) + ': ' + (v.esito === '⚠' ? 'sulla pagina solo parte dei concetti della domanda' : 'la pagina non contiene i concetti della domanda') });
        });
        out.verificate.sort((a, b) => a - b);
        return out;
    }
    function citazioniDubbie(recs, valida) {
        const out = [];
        for (const r of recs) {
            const c = r.citazioni, titolo = r.nomeMateria + ' · step ' + r.step;
            if (r.deleted || !c)
                continue;
            if (!valida(r)) {
                out.push({ rec: r.id, titolo, domanda: '*', tipo: 'da_ripetere', motivo: 'fonte o domande cambiate dopo la verifica: ripetila' });
                continue;
            }
            for (const id of c.dubbi)
                out.push({ rec: r.id, titolo, domanda: id, tipo: 'non_verificabile', motivo: 'pagina senza testo leggibile o citazione senza numero' });
            for (const p of c.problemi)
                out.push({ rec: r.id, titolo, domanda: p.id, tipo: 'pagina_errata', motivo: p.msg });
        }
        return out;
    }
    const posizione = (q) => { const m = /-(\d+)$/.exec(String(q.id || '')); return m ? Number(m[1]) : 0; };
    function unisciDomande(gia, nuove) {
        const per = new Map();
        for (const q of [...gia, ...nuove])
            per.set(String(q.id), q);
        return [...per.values()].sort((a, b) => posizione(a) - posizione(b));
    }
    function partiIncollate(parti, quiz) {
        const ci = new Set(quiz.map(posizione));
        return parti.map(p => { for (let k = p.da; k <= p.a; k++)
            if (!ci.has(k))
                return false; return true; });
    }
    return { citazioniDubbie, prefisso, nomeParte, unisciDomande, partiIncollate, daPiano, schede, chiusura, passoDi, prossimaScheda, albero, filtra, pagineMicrostep, mappaAuto, descriviMappa, idLibro, libroDa, unisciSegmenti, descriviLibro, paginePer, paroleChiave, pagineDaLeggere, verificaCitazioni, terminiMicro, pagineTrovate, descriviTrovate,
        fonte, gruppi, unisci, dividi, nuovoCodice, minutiMicro, proposte, riallinea, MAX_CONCETTI };
})();

async function testiDaFile(fl) {
    const fs = Array.from(fl || []).sort((a, b) => a.name.localeCompare(b.name, 'it', { numeric: true }));
    const t = await Promise.all(fs.map(f => f.text()));
    return t.length === 1 ? t[0] : t.map(x => /```/.test(x) ? x : '```json\n' + x.trim() + '\n```').join('\n\n');
}
function chipFile(input, testo) {
    input.classList.add('solo-lettori');
    return h('label.chip.chip-file', null, input, testo);
}
const CentroUI = (() => {
    const PASSI = ['Obiettivo', 'Piano', 'Quiz', 'Controllo', 'Correggi', 'Prova', 'Importa'];
    const RE_STEP = /^\d+(\.\d+)*$/;
    const FORMATI_QUIZ = ['quiz-v4', 'quiz-v3', 'quiz-v2', 'quiz-058', 'parte'];
    const vaiScheda = (x) => vai(x);
    const PER = () => PROFILO_STANDARD.perScheda;
    const SEGNO = { err: '⛔', warn: '⚠️', info: 'ℹ️' };
    const sig = (n) => 'S' + String(n).padStart(2, '0');
    const statoTesto = (x) => x.stato === 'arrivata' ? 'arrivata' : x.stato === 'interrotta' ? 'interrotta' : 'da fare';
    const aperte = () => Stato.tutti('creazione').filter(r => !r.deleted && !(r.esiti && r.esiti.importato))
        .sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0));
    const pref = (r) => Centro.prefisso({ materia: r.nomeMateria, step: r.step });
    const idParte = (r, n) => 'prq-' + pref(r) + '-s' + n;
    function parteDi(r, n) {
        const p = Stato.prendi(idParte(r, n));
        return p && !p.deleted ? p : null;
    }
    function domande(r) {
        const qs = [], daScheda = new Map();
        for (const x of r.schede || []) {
            const p = parteDi(r, x.n);
            if (p)
                for (const q of p.quiz) {
                    qs.push(q);
                    daScheda.set(String(q.id), x.n);
                }
        }
        return { qs, daScheda };
    }
    function salvaDomande(r, qs, daScheda) {
        const per = new Map();
        for (const q of qs) {
            const n = daScheda.get(String(q.id));
            if (n) {
                const l = per.get(n) || [];
                l.push(q);
                per.set(n, l);
            }
        }
        for (const [n, l] of per) {
            const p = parteDi(r, n);
            if (p)
                Stato.salva({ ...p, quiz: l }, true);
        }
    }
    function controlla(qs, avvisi = false, citazioni = []) {
        const v = Validatore.valida(qs), visti = new Set(), problemi = [];
        const tutti = [...[...v.bloccanti].flatMap(([id, ms]) => ms.map(msg => ({ sev: 'err', id, msg }))), ...v.qualita, ...v.insieme, ...citazioni];
        for (const p of tutti) {
            const k = p.id + '|' + p.msg;
            if (!visti.has(k)) {
                visti.add(k);
                problemi.push(p);
            }
        }
        const corr = DiagnosiQuiz.promptCorrezione(qs, problemi, { avvisi });
        return { v, problemi, corr };
    }
    const libriVerificabili = (r) => (r.fonti ? r.fonti.libri : []).map(l => Stato.prendi(Centro.idLibro(r.nomeMateria, l.nome)))
        .filter((x) => !!x && !x.deleted && x.fonte !== 'nessuna' && !!x.mappa && x.mappa.fonte !== 'nessuna' && x.mappa.tratti.length > 0);
    const pdfScelti = new Map();
    const validitaDrive = new Map();
    const chiavePdf = (l, nome) => JSON.stringify([Drive.stato.email, l.id, nome]);
    const versionePdf = (l, nome) => pdfScelti.get(chiavePdf(l, nome))?.versione;
    function firmaCitazioni(l, qs) {
        return sha256Hex(JSON.stringify([l.id, l.mappa, l.pdf.map(f => [f, versionePdf(l, f.nome)]),
            qs.map(q => [q.id, q.domanda, q.fonte])]));
    }
    const chiaveValidita = (r) => JSON.stringify([Drive.stato.email, r.id, r.citazioni?.firma, r.citazioni?.drive]);
    function citazioniValide(r, qs) {
        const l = libriVerificabili(r)[0], c = r.citazioni;
        if (!l || !c?.firma || c.firma !== firmaCitazioni(l, qs) || !c.drive)
            return false;
        return c.drive.length === 0 || validitaDrive.get(chiaveValidita(r)) === 'valida';
    }
    function problemiCit(r, qs) {
        const c = r.citazioni;
        if (!c || !citazioniValide(r, qs))
            return [];
        return c.problemi.map(({ sev, id, msg }) => ({ sev, id, msg }));
    }
    async function pdfDrive(nome) {
        await caricaFontiDrive();
        return FontiStudioDrive.trova(nome);
    }
    const pdfBiblioteca = (l, nome) => { const p = l.pdf.find(f => f.nome === nome); return p && p.id && p.id.startsWith('locale-') ? p.id : ''; };
    const bloboBiblioteca = async (id) => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); return (await Biblioteca.file(id)).blob; };
    async function datiPdf(l, nome, versioni) {
        const loc = pdfScelti.get(chiavePdf(l, nome)), bib = pdfBiblioteca(l, nome);
        if (loc)
            return new Uint8Array(await loc.file.arrayBuffer());
        if (bib)
            return pdfOTesto(bloboBiblioteca(bib).then(b => b.arrayBuffer()).then(x => new Uint8Array(x)), l.pdf.find(p => p.id === bib));
        const f = await pdfDrive(nome).catch(e => { throw Drive.collegato ? e : new Error('il PDF «' + nome + '» non è sul dispositivo e Google Drive non è collegato'); });
        if (versioni)
            versioni.set(nome, f);
        return pdfOTesto(PdfCache.prendi(f.id, undefined, f.modificato), { id: f.id, nome, driveModificato: f.modificato });
    }
    async function testiPagine(l, pagine, avanza, versioni) {
        const testi = new Map();
        const seg = l.pdf.map(f => ({ nome: f.nome, base: f.segmentoDa ? f.segmentoDa - 1 : 0 })).sort((a, b) => a.base - b.base);
        for (const [k, sg] of seg.entries()) {
            const fine = k + 1 < seg.length ? seg[k + 1].base : Infinity, mie = pagine.filter(p => p > sg.base && p <= fine);
            if (!mie.length)
                continue;
            avanza('Apro «' + sg.nome + '»…');
            const d = await datiPdf(l, sg.nome, versioni);
            if (Array.isArray(d)) {
                for (const p of mie)
                    if (p - sg.base <= d.length)
                        testi.set(p, TestoPdf.spaziDaEol(d[p - sg.base - 1]));
                continue;
            }
            await TestoPdf.con(d, async (doc) => {
                for (const p of mie) {
                    if (p - sg.base > doc.numPages)
                        continue;
                    testi.set(p, await TestoPdf.pagina(doc, p - sg.base, 'spazi'));
                }
            });
        }
        return testi;
    }
    function profiloAI() {
        const r = Stato.prendi('profiloai');
        return r && !r.deleted && r.profilo ? { ...ProfiliAI.preset(r.profilo.id), ...r.profilo } : ProfiliAI.preset('gemini');
    }
    function salvaProfiloAI(p) {
        const gia = Stato.prendi('profiloai');
        Stato.salva({ id: 'profiloai', type: 'profiloai', updatedAt: gia ? gia.updatedAt : 0, profilo: p }, true);
    }
    const numero = (n) => n.toLocaleString('it-IT');
    const descriviProfilo = (p) => {
        const N = ProfiliAI.parti(PROFILO_STANDARD.perScheda, p.perRisposta).length;
        return (N > 1 ? 'Ogni scheda in ' + N + ' parti da al massimo ' + p.perRisposta + ' domande' : 'Una scheda per risposta')
            + (p.file ? ' · allega i PDF nella chat.' : ' · non legge file: incollo io il testo del PDF' + (p.maxCaratteri ? ' (prompt entro ' + numero(p.maxCaratteri) + ' caratteri).' : '.'));
    };
    function campoAI() {
        let p = profiloAI();
        const sel = selettore(ProfiliAI.PRESET.map(x => [x.id, x.nome]), p.id);
        sel.setAttribute('aria-label', 'Quale AI usi?');
        const per = h('input', { type: 'number', min: '1', max: '50', inputmode: 'numeric', 'aria-label': 'Domande al massimo per risposta', value: String(p.perRisposta) });
        const max = h('input', { type: 'number', min: '0', step: '1000', inputmode: 'numeric', 'aria-label': 'Caratteri massimi del prompt (0 = nessun tetto)', value: String(p.maxCaratteri) });
        const file = h('input', { type: 'checkbox', 'aria-label': 'L\'AI legge i file allegati', checked: p.file || undefined });
        const campi = h('div.chips', null, h('label.piccolo', null, 'Domande per risposta ', per), h('label.piccolo', null, 'Caratteri max ', max), h('label.piccolo', null, file, ' legge i file'));
        const descr = h('p.piccolo.tenue', { 'aria-live': 'polite' });
        const mostra = () => { campi.style.display = p.id === 'personalizzato' ? '' : 'none'; descr.textContent = descriviProfilo(p); };
        sel.addEventListener('change', () => {
            p = ProfiliAI.preset(sel.value);
            per.value = String(p.perRisposta);
            max.value = String(p.maxCaratteri);
            file.checked = p.file;
            salvaProfiloAI(p);
            mostra();
        });
        const campo = () => {
            const n = Math.max(1, Math.min(50, Math.floor(Number(per.value)) || 1)), c = Math.max(0, Math.floor(Number(max.value)) || 0);
            p = { ...p, perRisposta: n, maxCaratteri: c, file: file.checked };
            salvaProfiloAI(p);
            mostra();
        };
        for (const x of [per, max, file])
            x.addEventListener('change', campo);
        mostra();
        return h('div', null, h('label.piccolo', null, 'Quale AI usi?'), sel, campi, descr);
    }
    function libroPer(r, ms) {
        for (const l of r.fonti ? r.fonti.libri : []) {
            const libro = Stato.prendi(Centro.idLibro(r.nomeMateria, l.nome));
            if (!libro || libro.deleted || !libro.indice || !libro.indice.length || !libro.pdf.length)
                continue;
            const p = Centro.pagineMicrostep(libro.indice, libro.mappa, ms);
            if (p && p.pdfDa !== null)
                return { libro, p };
        }
        return null;
    }
    const testoLibroCentro = (l) => testoLibro(l, nome => pdfScelti.get(chiavePdf(l, nome)));
    const trovatePer = new Map();
    async function trovaPagine(r, ms) {
        for (const lf of r.fonti ? r.fonti.libri : []) {
            const l = Stato.prendi(Centro.idLibro(r.nomeMateria, lf.nome));
            if (!l || l.deleted || !l.pdf.length)
                continue;
            const testi = await testoLibroCentro(l);
            const sc = r.piano ? r.piano.schede.find(x => Centro.fonte(x) === ms) : undefined;
            const termini = Centro.terminiMicro(l.indice, ms, [sc ? sc.blocco : undefined]);
            const verificate = r.citazioni && r.citazioni.libro === l.nome ? r.citazioni.verificate || [] : [];
            const trovate = Centro.pagineTrovate(l, testi, ms, termini.length ? termini : [r.titolo || r.step], { radice: Locale.radice, espandi: Locale.espandi }, verificate);
            trovatePer.set(r.id + '|' + ms, trovate);
            return { trovate, testi };
        }
        return null;
    }
    async function materialeDi(r, ms) {
        const x = libroPer(r, ms);
        if (x && x.p.pdfDa !== null) {
            if (x.p.pdfA === null)
                return null;
            const da = x.p.pdfDa, a = x.p.pdfA;
            const testi = await testiPagine(x.libro, Array.from({ length: a - da + 1 }, (_, i) => da + i), () => { });
            return ProfiliAI.pagine(testi, da, a);
        }
        const t = await trovaPagine(r, ms).catch(e => { console.warn('[centro] IndicePagine', e); return null; });
        const p = t && t.trovate.pagine;
        if (!t || !p || p.pdfDa === null || p.pdfA === null)
            return null;
        const da = p.pdfDa, a = p.pdfA;
        return ProfiliAI.pagine(new Map(t.testi.filter(x => x.n >= da && x.n <= a).map(x => [x.n, x.testo])), da, a);
    }
    const plur = (n, uno, piu) => n + ' ' + (n === 1 ? uno : piu);
    const nomeQ = (id) => { const m = /(S\d+)-0*(\d+)$/i.exec(id); return m ? m[1].toUpperCase() + ' · ' + m[2] : /^(insieme|quiz|tutte)$/i.test(id) ? 'Tutto il quiz' : id.replace(/^\((riga \d+)\)$/, '$1'); };
    const nDomande = (ps) => plur(new Set(ps.map(p => p.id).filter(id => !/^(scheda|insieme|quiz|tutte)\b/i.test(id))).size, 'domanda', 'domande');
    const gruppi = (ps, chiave) => { const g = new Map(); for (const p of ps) {
        const k = chiave(p);
        g.set(k, [...(g.get(k) || []), p]);
    } return [...g]; };
    const lista = (etichetta, righe, max = 40) => righe.length
        ? h('ul.piccolo.centro-avvisi', { 'aria-label': etichetta }, ...righe.slice(0, max), righe.length > max ? h('li.tenue', null, '…e altre ' + (righe.length - max) + ' righe') : null) : null;
    const elencoProblemi = (problemi, etichetta, mano = []) => {
        const amano = new Set(mano.map(p => p.id + '|' + p.msg));
        const unisci = (ps) => gruppi(ps, p => /^chiave mancante: /.test(p.msg) ? 'chiave mancante' : p.msg + '|' + amano.has(p.id + '|' + p.msg))
            .map(([k, g]) => (k === 'chiave mancante' ? 'chiavi mancanti: ' + g.map(p => p.msg.slice(17)).join(', ') : g[0].msg) + (g.some(p => amano.has(p.id + '|' + p.msg)) ? ' ✋' : '')).join('; ');
        return lista(etichetta, gruppi(problemi, p => p.id).map(([id, ps]) => h('li', null, SEGNO[ps[0].sev] + ' ' + nomeQ(id) + ': ' + unisci(ps))));
    };
    const elencoAvvisi = (problemi, etichetta) => lista(etichetta, gruppi(problemi, p => p.msg.split(/\s*[(:]/)[0].trim())
        .sort((a, b) => b[1].length - a[1].length).map(([tipo, ps]) => {
        const ids = [...new Set(ps.map(p => nomeQ(p.id)))];
        const nd = nDomande(ps);
        return h('li', null, SEGNO[ps[0].sev] + ' ' + tipo + ' · ' + (nd.startsWith('0 ') ? '' : nd + ': ') + ids.slice(0, 8).join(', ') + (ids.length > 8 ? '…' : ''));
    }));
    function apri(testoCondiviso = null) {
        const condiviso = testoCondiviso === null ? null : String(testoCondiviso);
        let rec = aperte()[0] || null;
        let passo = condiviso === null ? (rec ? Centro.passoDi(rec) : 1) : 4;
        if (rec?.citazioni?.drive)
            validitaDrive.delete(chiaveValidita(rec));
        const indicatore = h('p.centro-passo', { role: 'status', 'aria-live': 'polite' });
        const indietro = h('button.chip', { type: 'button', 'aria-label': 'Torna al passo precedente' }, '← Indietro');
        const zona = h('div.centro-zona');
        indietro.addEventListener('click', () => { if (passo > 1)
            vai(passo - 1); });
        let nota = null;
        let registroRip = [];
        function salva(r) { Stato.salva(r, true); rec = r; }
        async function riconfermaDrive(r, forza = false) {
            const c = r.citazioni;
            if (!c?.drive?.length)
                return;
            const k = chiaveValidita(r);
            if (!forza && validitaDrive.has(k))
                return;
            validitaDrive.set(k, 'attesa');
            try {
                const correnti = await Promise.all(c.drive.map(x => pdfDrive(x.nome)));
                validitaDrive.set(k, JSON.stringify(correnti) === JSON.stringify(c.drive) ? 'valida' : 'cambiata');
            }
            catch (e) {
                console.warn('[centro] riconferma PDF Drive', e);
                validitaDrive.set(k, 'non-disponibile');
            }
            if (rec && rec.id === r.id && passo === 4)
                vai(4);
        }
        function ricontrolla() {
            if (rec?.citazioni?.drive?.length)
                void riconfermaDrive(rec, true);
            vai(4);
        }
        function vai(n) {
            if (condiviso !== null) {
                passo = 4;
                indicatore.textContent = 'Passo 4 di 7 · Controllo — risposta condivisa';
                indietro.disabled = true;
                indietro.style.visibility = 'hidden';
                svuota(zona);
                zona.appendChild(passoCondiviso(condiviso));
                const primoCondiviso = zona.querySelector('button, textarea');
                if (primoCondiviso)
                    primoCondiviso.focus({ preventScroll: true });
                return;
            }
            passo = Math.max(1, Math.min(7, n));
            svuota(dubbie);
            const pd = pannelloDubbie();
            if (pd)
                dubbie.appendChild(pd);
            indicatore.textContent = 'Passo ' + passo + ' di 7 · ' + PASSI[passo - 1] + (rec ? ' — ' + rec.nomeMateria + ' · step ' + rec.step : '');
            indietro.disabled = passo === 1;
            indietro.style.visibility = passo === 1 ? 'hidden' : '';
            svuota(zona);
            const corpo = passo === 1 ? passoObiettivo() : passo === 2 ? passoPiano() : passo === 3 ? passoQuiz()
                : passo === 4 ? passoControllo() : passo === 5 ? passoCorreggi() : passo === 6 ? passoProva() : passoImporta();
            if (nota) {
                corpo.insertBefore(nota, corpo.firstChild);
                nota = null;
            }
            zona.appendChild(corpo);
            if (passo === 4 && rec?.citazioni?.drive?.length && !validitaDrive.has(chiaveValidita(rec)))
                void riconfermaDrive(rec);
            const primo = zona.querySelector('input, select, textarea, button');
            if (primo)
                primo.focus({ preventScroll: true });
        }
        function passoObiettivo() {
            const cm = campoMateria(materieScelta(rec ? rec.materia : ''), rec ? rec.materia : '', materiaPerNome, true);
            const sel = cm.el.querySelector('select');
            if (sel)
                sel.setAttribute('aria-label', 'Materia');
            const step = h('input', { type: 'text', inputmode: 'decimal', placeholder: 'es. 3.3', 'aria-label': 'Step (es. 3.3)', value: rec ? rec.step : '' });
            const titolo = h('input', { type: 'text', placeholder: 'Titolo dello step (facoltativo)', 'aria-label': 'Titolo dello step', value: (rec && rec.titolo) || '' });
            const data = h('input', { type: 'date', 'aria-label': 'Data prevista', value: (rec && rec.data) || '' });
            const intens = selettore([['leggera', 'Leggera (10–14 schede)'], ['standard', 'Standard (18–25 schede)'], ['intensa', 'Intensa (24–30 schede)']], (rec && rec.intensita) || 'standard');
            intens.setAttribute('aria-label', 'Intensità');
            const opzArch = Object.values(ARCHETIPI_DISCIPLINARI).map(a => [a.id, ICONE_ARCHETIPO[a.id] + ' ' + a.etichetta]);
            const codiceScelto = () => sel && sel.value !== '__nuova__' ? sel.value : '';
            const arch = selettore(opzArch, codiceScelto() ? Dominio.archetipoMateria(codiceScelto()) : 'scienze_sperimentali');
            arch.setAttribute('aria-label', 'Tipo di materia (archetipo)');
            if (sel)
                sel.addEventListener('change', () => { const c = codiceScelto(); if (c)
                    arch.value = Dominio.archetipoMateria(c); });
            const nomeMat = () => {
                const c = codiceScelto();
                if (c)
                    return nomeMateria(c);
                const t = cm.el.matches('input.campo-materia-nuova') ? cm.el : cm.el.querySelector('input.campo-materia-nuova');
                return t ? t.value.trim() : '';
            };
            const fonti = StrumentiQuiz.raccoltaFonti(nomeMat, rec ? rec.fonti : undefined);
            const altri = aperte().filter(r => !rec || r.id !== rec.id);
            const riprendi = altri.length ? h('div', null, h('p.piccolo.tenue', null, 'Altri step in corso:'), h('div.chips', null, ...altri.slice(0, 8).map(r => h('button.chip', { type: 'button', onclick: () => { rec = r; vai(Centro.passoDi(r)); } }, r.nomeMateria + ' · ' + r.step + ' (passo ' + Centro.passoDi(r) + ')')))) : null;
            const nuovo = rec ? h('button.chip', { type: 'button', onclick: () => { rec = null; vai(1); } }, '＋ Nuovo step') : null;
            function avanti() {
                const codice = codiceMateria(cm.value);
                if (!codice) {
                    avviso('Scegli o scrivi la materia.');
                    return;
                }
                const st = step.value.trim();
                if (!RE_STEP.test(st)) {
                    avviso('Scrivi lo step come numero, es. 3.3.');
                    step.focus();
                    return;
                }
                const m = Stato.prendi('mat-' + codice), nome = m ? m.nome : codice;
                if (eArchetipo(arch.value) && (!m || m.archetipo !== arch.value))
                    Dominio.impostaArchetipo(codice, arch.value);
                const id = 'cre-' + Centro.prefisso({ materia: nome, step: st });
                const gia = Stato.prendi(id);
                const base = gia && !gia.deleted ? gia : { id, type: 'creazione', updatedAt: 0, materia: codice, nomeMateria: nome, step: st, schede: [], esiti: {} };
                const fv = fonti.valori();
                for (const l of fv.libri) {
                    const prec = Stato.prendi(Centro.idLibro(nome, l.nome)), nuovo = Centro.libroDa(nome, l, prec);
                    if (!prec || JSON.stringify(prec) !== JSON.stringify(nuovo))
                        Stato.salva(nuovo, true);
                }
                salva({ ...base, materia: codice, nomeMateria: nome, step: st, titolo: titolo.value.trim() || undefined, data: data.value || undefined,
                    intensita: intens.value, fonti: fv });
                vai(Math.max(2, Centro.passoDi(rec)));
            }
            if ((!navigator.webdriver || window.__aiutiAuto))
                setTimeout(() => conAiuti(() => Aiuti.uno('altreopzioni'), true), 700);
            return h('div.centro-passo-corpo', null, h('p.piccolo.tenue', null, 'Scegli la materia e lo step: l\'app prepara il prompt del piano, poi quello di ogni scheda.'), riprendi, nuovo, h('label.piccolo', null, 'Materia'), cm.el, h('label.piccolo', null, 'Step'), step, h('details.centro-altre', null, h('summary', null, 'Altre opzioni: data, titolo, quantità di schede, tipo di materia, AI'), data, titolo, intens, h('label.piccolo', null, 'Tipo di materia'), arch, campoAI()), h('h3.centro-sotto', null, 'Fonti'), fonti.el, h('button.btn', { type: 'button', onclick: avanti }, 'Avanti →'));
        }
        function opzioniMP(r) {
            const fv = r.fonti || { libri: [], slide: [], guide: [], indici: [], quiz: [], vietati: [] };
            const dos = StrumentiQuiz.regoleDossier(r.nomeMateria, r.materia, r.step, [...fv.libri.flatMap(l => l.pdf), ...fv.slide, ...fv.guide, ...fv.indici, ...fv.quiz]);
            const arch = Dominio.archetipoMateria(r.materia);
            const opz = { materia: r.nomeMateria, codice: r.materia, step: r.step, titolo: r.titolo, data: r.data, intensita: r.intensita,
                archetipo: arch, etichettaArchetipo: ARCHETIPI_DISCIPLINARI[arch].etichetta, tono: Dominio.profilo().tonoSpiegazioneAI,
                libri: fv.libri, slide: fv.slide, guide: fv.guide, indici: fv.indici, quizEsistenti: fv.quiz, vietati: [...new Set([...fv.vietati, ...StrumentiQuiz.esclusi()])],
                idEsistenti: StrumentiQuiz.idGiaUsati(), dossier: dos.problemi.length ? [] : dos.regole };
            return { opz, dos };
        }
        function rispostaAI(etichetta, segnaposto, bottone, leggi) {
            const ta = h('textarea', { rows: 6, placeholder: segnaposto, 'aria-label': etichetta, spellcheck: 'false' });
            const daFile = h('input', { type: 'file', multiple: true, accept: '.json,.txt,application/json,text/plain', 'aria-label': etichetta + ' da uno o più file' });
            daFile.addEventListener('change', async () => { if (daFile.files && daFile.files.length) {
                ta.value = await testiDaFile(daFile.files);
                leggi(ta.value);
            } daFile.value = ''; });
            return h('div.centro-passo-corpo', null, ta, h('div.chips', null, h('button.chip', { type: 'button', onclick: () => leggi(ta.value) }, bottone), chipFile(daFile, 'Apri da file')));
        }
        const notaDi = (righe) => h('div.centro-nota', { role: 'status' }, ...righe.map(t => h('p.piccolo', null, t)));
        const copiabile = (testo, etichetta, bottone) => {
            const out = h('textarea', { rows: 5, readonly: true, 'aria-label': etichetta, spellcheck: 'false' });
            out.value = testo;
            return [h('button.btn', { type: 'button', onclick: () => { StrumentiQuiz.copia(testo, out); } }, bottone), out];
        };
        function passoCondiviso(testo) {
            const originale = h('textarea', { rows: 5, readonly: true, 'aria-label': 'Testo condiviso da controllare', spellcheck: 'false' });
            originale.value = testo;
            const l = Contratto.leggi(testo), quiz = FORMATI_QUIZ.includes(l.formato);
            const errore = l.errori[0] || (l.formato === 'ignoto' ? 'Serve un blocco JSON con «quiz».' : 'Il testo è un ' + l.formato + ', non una risposta quiz.');
            const continua = l.troncato ? copiabile(Contratto.continua(l, { perScheda: PER() }), 'Prompt per continuare la risposta condivisa', 'Copia «continua da qui»') : [];
            if (!quiz)
                return h('div.centro-passo-corpo', null, h('p.piccolo', null, '✗ Non trovo domande di quiz. ' + errore), ...continua, h('details', null, h('summary.piccolo', null, 'Testo ricevuto'), originale));
            const grezze = Contratto.aQuiz(l), rip = Validatore.ripara(grezze), qs = rip.qs;
            const { v, problemi, corr } = controlla(qs), err = problemi.filter(p => p.sev === 'err'), warn = problemi.filter(p => p.sev !== 'err');
            return h('div.centro-passo-corpo', null, h('p.piccolo', null, h('b', null, qs.length + ' domande condivise'), ' · pronte da importare ' + v.pronte + ' · da correggere con patch ' + corr.nDomande), l.troncato ? h('p.piccolo', null, '✂️ La risposta sembra interrotta: le domande complete restano visibili qui.') : null, rip.log.length ? h('details', null, h('summary.piccolo', null, '↔ Riparazioni applicabili: ' + rip.log.length), h('ul.piccolo.tenue.centro-avvisi', { 'aria-label': 'Riparazioni della risposta condivisa' }, ...rip.log.map(t => h('li', null, t)))) : null, err.length ? h('h3.centro-sotto', null, '✗ Da rifare') : null, elencoProblemi(err, 'Problemi da rifare'), warn.length ? h('details', null, h('summary.piccolo', null, '⚠️ Avvisi di qualità: ' + warn.length + ' su ' + nDomande(warn)), elencoAvvisi(warn, 'Avvisi di qualità')) : null, !problemi.length ? h('p.piccolo', null, '✓ Nessun problema trovato.') : null, ...continua, h('details', null, h('summary.piccolo', null, 'Testo ricevuto'), originale));
        }
        function passoPiano() {
            const r = rec;
            const { opz, dos } = opzioniMP(r);
            const testoPrompt = MasterPrompt.costruisciPiano(opz, true);
            const out = h('textarea', { rows: 6, readonly: true, 'aria-label': 'Prompt del piano da copiare nell\'AI' });
            out.value = testoPrompt;
            const copia = h('button.btn', { type: 'button', onclick: () => { StrumentiQuiz.copia(testoPrompt, out); } }, '📋 Copia il prompt del piano');
            const incolla = h('textarea', { rows: 6, placeholder: 'Incolla qui la risposta dell\'AI (il piano)…', 'aria-label': 'Risposta dell\'AI con il piano' });
            const daFile = h('input', { type: 'file', multiple: true, accept: '.json,.txt,application/json,text/plain', 'aria-label': 'Apri la risposta dell\'AI da uno o più file' });
            daFile.addEventListener('change', async () => { if (daFile.files && daFile.files.length) {
                incolla.value = await testiDaFile(daFile.files);
                leggi();
            } daFile.value = ''; });
            const esito = h('div', { role: 'status', 'aria-live': 'polite' });
            const anteprima = h('div.centro-anteprima');
            let piano = r.piano ? JSON.parse(JSON.stringify(r.piano)) : null;
            function leggi() {
                const l = Contratto.leggi(incolla.value);
                svuota(esito);
                if (l.formato !== 'piano-v1' && l.formato !== 'piano-righe') {
                    esito.appendChild(h('p.piccolo', null, '⛔ Non trovo un piano. ' + (l.errori[0] || 'Serve il blocco piano-v1 (o le righe @B / COPRE).')));
                    return;
                }
                piano = { ...Centro.daPiano(Contratto.aPiano(l), r.step), azzera: true };
                disegna();
            }
            function disegna() {
                svuota(anteprima);
                if (!piano)
                    return;
                const p = piano;
                const rinumera = () => p.schede.forEach((x, i) => { x.n = i + 1; });
                if (p.avvisi.length)
                    anteprima.appendChild(h('ul.piccolo.centro-avvisi', { 'aria-label': 'Avvisi sul piano' }, ...p.avvisi.map(a => h('li', null, '⚠️ ' + a))));
                anteprima.appendChild(h('p.piccolo', null, h('b', null, p.schede.length + ' schede'), ' · ' + p.blocchi.length + ' blocchi: correggi microstep e categoria se serve.'));
                if (p.programma)
                    anteprima.appendChild(h('p.piccolo', null, [p.programma.step.obiettivo,
                        p.programma.step.prerequisiti?.length ? 'Prerequisiti ' + p.programma.step.prerequisiti.join(', ') : ''].filter(Boolean).join(' · ') || 'Obiettivo dello step da precisare.'));
                const cambia = (q) => { if (!q)
                    return; piano = q; disegna(); };
                const conc = {}, pag = {};
                for (const x of p.schede) {
                    const f = (r.schede || []).find(y => y.n === x.n), pt = f && f.stato !== 'da-fare' ? parteDi(r, x.n) : null;
                    if (pt)
                        (conc[x.micro[0]] = conc[x.micro[0]] || []).push(...pt.quiz.map(q => String(q.concetto || '')).filter(Boolean));
                    const fo = Centro.fonte(x), lp = libroPer(r, fo), tv = trovatePer.get(r.id + '|' + fo), pg = lp ? lp.p : tv && tv.pagine;
                    if (pg && pg.pdfDa !== null && !pag[fo])
                        pag[fo] = [pg.pdfDa, pg.pdfA !== null ? pg.pdfA : pg.pdfDa];
                }
                const prop = Centro.proposte(p, { pagine: pag, concetti: conc }, { radice: Locale.radice, espandi: Locale.espandi });
                if (prop.length)
                    anteprima.appendChild(h('ul.piccolo.centro-avvisi', { 'aria-label': 'Proposte sui microstep' }, ...prop.map(x => h('li.riga-tra', null, '💡 ' + x.motivo, h('button.chip', { type: 'button', 'aria-label': x.motivo, onclick: () => cambia(x.tipo === 'unisci' ? Centro.unisci(p, x.micro, x.con) : Centro.dividi(p, x.micro, x.dopo)) }, x.tipo === 'unisci' ? '⤵ Unisci' : '✂ Dividi')))));
                const lista = h('ol.centro-schede', { 'aria-label': 'Schede del piano' }), gg = Centro.gruppi(p), min = Centro.minutiMicro(p);
                gg.forEach((g, gi) => {
                    const dopo = gg[gi + 1];
                    lista.appendChild(h('li.riga-tra.centro-gruppo', null, h('span.piccolo', null, h('b', null, 'Microstep ' + g.micro), ' · ' + g.schede.length + (g.schede.length === 1 ? ' scheda' : ' schede') + ' · ~' + min[g.micro] + ' min'), dopo ? h('button.chip', { type: 'button', 'aria-label': 'Unisci il microstep ' + dopo.micro + ' a ' + g.micro, onclick: () => cambia(Centro.unisci(p, g.micro, dopo.micro)) }, '⤵ Unisci al successivo') : null));
                    const d = p.programma?.microstep[g.micro];
                    if (d) {
                        const riga = (nome, valori) => valori?.length ? nome + ' ' + valori.join(', ') : '';
                        const pagine = [...new Set(g.schede.map(x => pag[Centro.fonte(x)]?.join('–')).filter(Boolean))];
                        const voci = [d.descrizione, d.obiettivo, riga('Da verificare', d.obiettivi), riga('Concetti', d.concetti),
                            riga('Esclusi', d.esclusi), riga('Prerequisiti', d.prerequisiti), riga('Metodi', d.metodi),
                            d.difficolta ? 'Difficoltà ' + d.difficolta + '/5' : '', d.verificaMin ? 'Verifica ~' + Math.min(d.verificaMin, min[g.micro]) + ' min' : '',
                            pagine.length ? 'Pagine PDF ' + pagine.join(', ') : 'Pagine da verificare',
                            g.schede.length * PER() + ' domande previste', d.completamento ? 'Completamento ' + d.completamento : ''];
                        lista.appendChild(h('li.piccolo', null, h('details', null, h('summary', null, d.titolo || 'Dettaglio didattico ' + g.micro), h('ul', null, voci.filter(Boolean).map(t => h('li', null, t))))));
                    }
                    else if (p.programma)
                        lista.appendChild(h('li.piccolo.tenue', null, 'Obiettivi e criteri da precisare per ' + g.micro));
                    g.schede.forEach((x, k) => {
                        const i = p.schede.indexOf(x);
                        const micro = h('input', { type: 'text', value: x.micro.join(', '), 'aria-label': 'Microstep della scheda S' + x.n, size: 8 });
                        micro.addEventListener('change', () => {
                            const v = micro.value.split(/[,;\s]+/).map(m => m.trim()).filter(Boolean), ok = v.filter(m => RE_STEP.test(m) && m.startsWith(p.step + '.'));
                            if (!ok.length) {
                                avviso('Microstep dello step ' + p.step + ', es. ' + p.step + '.1');
                                micro.value = x.micro.join(', ');
                                return;
                            }
                            x.micro = ok;
                            delete x.fonte;
                            disegna();
                        });
                        const cat = selettore([['prioritaria', 'Prioritaria'], ['raffinamento', 'Raffinamento']], x.categoria, function () { x.categoria = this.value; });
                        cat.setAttribute('aria-label', 'Categoria della scheda S' + x.n);
                        const togli = h('button.btn-ico', { type: 'button', 'aria-label': 'Togli la scheda S' + x.n, onclick: () => { p.schede.splice(i, 1); rinumera(); p.azzera = true; disegna(); } }, '✕');
                        lista.appendChild(h('li.riga-tra', null, h('span', null, h('b', null, 'S' + String(x.n).padStart(2, '0')), h('span.piccolo.tenue', null, ' ' + x.blocco)), h('span.chips', null, micro, cat, togli)));
                        if (k < g.schede.length - 1)
                            lista.appendChild(h('li.centro-taglio', null, h('button.chip', { type: 'button', 'aria-label': 'Dividi il microstep ' + g.micro + ' dopo la scheda S' + x.n,
                                onclick: () => cambia(Centro.dividi(p, g.micro, x.n)) }, '✂ Dividi qui')));
                    });
                });
                anteprima.appendChild(lista);
                const aggiungi = h('button.chip', { type: 'button', onclick: () => {
                        const ult = p.schede[p.schede.length - 1];
                        p.schede.push({ n: p.schede.length + 1, micro: ult ? ult.micro.slice() : [p.step + '.1'], categoria: 'prioritaria', blocco: ult ? ult.blocco : (p.blocchi[0] || p.step), ...(ult && ult.fonte ? { fonte: ult.fonte } : {}) });
                        disegna();
                    } }, '＋ Aggiungi scheda');
                const approva = h('button.btn', { type: 'button', onclick: () => {
                        if (!p.schede.length) {
                            avviso('Il piano non ha schede.');
                            return;
                        }
                        const sc = Centro.riallinea(r.piano, r.schede, p), gia = sc.filter(x => x.stato !== 'da-fare').length;
                        delete p.azzera;
                        salva({ ...r, piano: p, schede: sc, esiti: {} });
                        avviso('Piano salvato: ' + p.schede.length + ' schede' + (gia ? ' (' + (gia === 1 ? '1 già scritta resta' : gia + ' già scritte restano') + ': non si rigenera)' : '') + '.');
                        vai(3);
                    } }, '✅ Approva il piano');
                anteprima.appendChild(h('div.chips', null, aggiungi, approva));
            }
            if (piano)
                disegna();
            return h('div.centro-passo-corpo', null, h('p.piccolo.tenue', null, '1) Copia il prompt e incollalo nella chat dell\'AI, allegando le fonti. 2) Incolla qui la risposta: l\'app numera le schede e ti mostra il piano.'), dos.problemi.length ? h('p.piccolo', null, '⛔ Il dossier conteneva dati identificativi: nel prompt non è stato messo.') : null, copia, out, h('h3.centro-sotto', null, 'Risposta dell\'AI'), incolla, h('div.chips', null, h('button.chip', { type: 'button', onclick: leggi }, 'Leggi il piano'), chipFile(daFile, 'Apri da file')), esito, anteprima);
        }
        let scelta = 0, coppia = true;
        let parteScelta = 0, conTesto = true;
        const mixPer = new Map();
        const testiPer = new Map();
        function campiMix(r, m) {
            const tot = PER(), ALTRI = [['completamento', 'Completamento'], ['ordinamento', 'Ordinamento'], ['aperta', 'Aperta'], ['codice', 'Codice']];
            const ins = ALTRI.map(([t, nome]) => h('input', { type: 'number', min: '0', max: String(tot), inputmode: 'numeric', 'aria-label': 'Domande di tipo ' + nome.toLowerCase() + ' per scheda', value: String(m[t]) }));
            const cambia = () => {
                const nuovo = { ...m };
                let resto = tot;
                ALTRI.forEach(([k], j) => { nuovo[k] = Math.max(0, Math.min(resto, Math.floor(Number(ins[j].value)) || 0)); resto -= nuovo[k]; });
                nuovo.mcq = resto;
                mixPer.set(r.id, nuovo);
                vai(3);
            };
            ins.forEach(i => i.addEventListener('change', cambia));
            const etichette = ALTRI.map(([, nome], j) => h('label.piccolo.chip', null, nome + ' ', ins[j]));
            return h('div', { role: 'group', 'aria-label': 'Tipi di domanda per scheda' }, h('p.piccolo', null, h('b', null, 'Tipi di domanda'), ' · risposta multipla ' + m.mcq + ' · totale ' + tot), h('div.chips', null, ...etichette));
        }
        function passoQuiz() {
            const r = rec, sc = r.schede || [], piano = r.piano;
            if (!piano || !sc.length) {
                vai(2);
                return h('div');
            }
            const delPiano = (n) => piano.schede.find(x => x.n === n);
            const flusso = (n) => sc.find(x => x.n === n);
            const n0 = scelta && flusso(scelta) ? scelta : Centro.prossimaScheda(r);
            const tutte = !n0;
            const prof = profiloAI(), parti = ProfiliAI.parti(PER(), prof.perRisposta), aParti = parti.length > 1;
            const cur = n0 ? flusso(n0) : null, continua = !!cur && cur.stato === 'interrotta' && !aParti;
            const succ = cur && !continua && coppia && !aParti ? flusso(n0 + 1) : undefined;
            const bersaglio = cur ? [n0, ...(succ && succ.stato === 'da-fare' ? [succ.n] : [])] : [];
            const lista = h('ol.centro-schede', { 'aria-label': 'Schede dello step' }, ...sc.map(x => {
                const p = delPiano(x.n), parte = x.stato !== 'da-fare' ? parteDi(r, x.n) : null, n = parte ? parte.quiz.length : 0;
                const etich = x.stato === 'interrotta' ? (aParti ? 'Prossima parte' : 'Continua da qui') : x.stato === 'arrivata' ? 'Riscrivi' : 'Scrivi';
                const aria = x.stato === 'interrotta' ? (aParti ? 'Prossima parte della scheda ' + sig(x.n) : 'Continua la scheda ' + sig(x.n) + ' da dove si è interrotta') : (x.stato === 'arrivata' ? 'Riscrivi' : 'Scrivi') + ' la scheda ' + sig(x.n);
                const attiva = bersaglio.includes(x.n);
                return h('li.riga-tra' + (attiva ? '.centro-attiva' : ''), { 'aria-current': attiva ? 'true' : undefined }, h('span', null, h('b', null, sig(x.n)), h('span.piccolo.tenue', null, ' ' + (p ? p.micro[0] + ' · ' + p.categoria : '') + ' · ' + statoTesto(x) + (n ? ' (' + n + '/' + PER() + ')' : ''))), h('button.chip', { type: 'button', 'aria-label': aria, onclick: () => { scelta = x.n; parteScelta = 0; vai(3); } }, etich));
            }));
            const arrivate = sc.filter(x => x.stato === 'arrivata').length;
            const testa = h('p.piccolo', null, h('b', null, arrivate + ' di ' + sc.length + ' schede arrivate'));
            if (tutte)
                return h('div.centro-passo-corpo', null, testa, lista, h('p.piccolo', null, 'Tutte le schede sono arrivate: ora l\'app le controlla.'), h('button.btn', { type: 'button', onclick: () => vai(4) }, 'Avanti: Controllo →'));
            const casella = h('input', { type: 'checkbox', checked: coppia || undefined });
            casella.addEventListener('change', () => { coppia = casella.checked; vai(3); });
            let testoPrompt, zonaTrovate = null, rigaTesto = null, bloccoParti = null, mixEl = null, parte;
            if (continua) {
                const gia = (parteDi(r, n0) || { quiz: [] }).quiz, ult = gia[gia.length - 1];
                const ultimo = ult ? String(ult.domanda || ult.id || '').slice(0, 160) : undefined;
                testoPrompt = Contratto.continua({ formato: 'quiz-v3', dati: { step: pref(r), scheda: sig(n0), quiz: gia }, blocchi: [], riparazioni: [],
                    troncato: true, ultimoCompleto: ultimo, avvisi: [], errori: [] }, { perScheda: PER() });
            }
            else {
                const lst = bersaglio.map(n => delPiano(n)).filter((x) => !!x);
                const libri = (r.fonti ? r.fonti.libri : []).map(l => Stato.prendi(Centro.idLibro(r.nomeMateria, l.nome))).filter((x) => !!x);
                const pagine = {}, daFonte = Centro.paginePer(libri, lst.map(Centro.fonte));
                for (const x of lst) {
                    const f = Centro.fonte(x), tv = trovatePer.get(r.id + '|' + f), pg = daFonte[f] || (tv && tv.pagine);
                    if (pg && !pagine[x.micro[0]])
                        pagine[x.micro[0]] = pg;
                }
                const proprietario = Drive.eProprietario();
                const mix = mixPer.get(r.id) || ProfiliAI.mix(Dominio.archetipoMateria(r.materia), proprietario, PER());
                if (!proprietario)
                    mixEl = campiMix(r, mix);
                if (aParti) {
                    const fatte = Centro.partiIncollate(parti, (parteDi(r, n0) || { quiz: [] }).quiz);
                    const k = parteScelta && parteScelta <= parti.length ? parteScelta : (fatte.indexOf(false) + 1 || 1);
                    parte = parti[k - 1];
                    bloccoParti = h('div', { role: 'group', 'aria-label': 'Parti della scheda ' + sig(n0) }, h('p.piccolo', null, h('b', null, 'Parti di ' + sig(n0)), ' · ' + fatte.filter(Boolean).length + ' di ' + parti.length + ' incollate'), h('div.chips', null, ...parti.map((p, i) => h('button.chip', { type: 'button', 'aria-pressed': p.k === k ? 'true' : 'false',
                        'aria-label': 'Parte ' + p.k + ' di ' + p.N + ', domande ' + p.da + '–' + p.a + ', ' + (fatte[i] ? 'incollata' : 'da fare'),
                        onclick: () => { parteScelta = p.k; vai(3); } }, (fatte[i] ? '✓ ' : '⏳ ') + p.k + '/' + p.N + ' (' + p.da + '–' + p.a + ')'))));
                }
                let materiale;
                if (!prof.file) {
                    const ms = lst.length ? Centro.fonte(lst[0]) : '', t = testiPer.get(r.id + '|' + ms);
                    if (t === undefined && ms) {
                        testiPer.set(r.id + '|' + ms, 'attesa');
                        materialeDi(r, ms).catch(() => null).then(x => { testiPer.set(r.id + '|' + ms, x); if (passo === 3 && rec && rec.id === r.id)
                            vai(3); });
                    }
                    if (t === undefined && ms || t === 'attesa')
                        return h('div.centro-passo-corpo', null, testa, lista, bloccoParti, h('p.piccolo', { role: 'status' }, '⏳ Estraggo il testo del PDF per ' + sig(n0) + '…'));
                    materiale = conTesto && t ? t : null;
                }
                const res = MasterPrompt.promptSchede({ ...opzioniMP(r).opz, mix, parteAI: parte, materiale, maxCaratteri: prof.file ? undefined : prof.maxCaratteri }, lst.map(x => ({ n: x.n, sigla: sig(x.n), micro: x.micro, categoria: x.categoria, blocco: x.blocco })), pagine);
                testoPrompt = res.testo;
                if (materiale !== undefined) {
                    const mt = res.materiale, ci = !!mt && mt.pagine.length > 0, t = testiPer.get(r.id + '|' + (lst.length ? Centro.fonte(lst[0]) : ''));
                    const disponibile = !!t && t !== 'attesa' && t.some(x => !x.vuota);
                    const cas = h('input', { type: 'checkbox', checked: conTesto && disponibile || undefined, disabled: !disponibile || undefined });
                    cas.addEventListener('change', () => { conTesto = cas.checked; vai(3); });
                    const tv = trovatePer.get(r.id + '|' + (lst.length ? Centro.fonte(lst[0]) : ''));
                    if (tv)
                        zonaTrovate = h('p.piccolo', { role: 'status' }, Centro.descriviTrovate(tv));
                    const aperto = libroPer(r, lst.length ? Centro.fonte(lst[0]) : '');
                    if (aperto && aperto.p.pdfA === null)
                        zonaTrovate = h('p.piccolo', { role: 'status' }, 'Inizio a p. ' + aperto.p.stampDa + ' (PDF ' + aperto.p.pdfDa + '), fine da confermare nell’indice del libro: nessun intervallo presunto incluso nel prompt.');
                    rigaTesto = h('label.riga-tra.piccolo', null, ci ? 'Includo ' + mt.pagine.length + (mt.pagine.length === 1 ? ' pagina, ' : ' pagine, ') + numero(mt.caratteri) + ' caratteri del tuo PDF' + (mt.escluse ? ' (tagliato: ' + mt.escluse + ' pagine fuori)' : '')
                        : disponibile ? 'Testo del PDF tolto dal prompt' : 'Testo del PDF non disponibile: il prompt dice «materiale non incluso»', cas);
                }
            }
            const titolo = (continua ? 'Continua ' : 'Prompt per ') + bersaglio.map(sig).join(' e ') + (parte ? ' · parte ' + parte.k + ' di ' + parte.N : '');
            return h('div.centro-passo-corpo', null, testa, lista, bloccoParti, mixEl, h('h3.centro-sotto', null, titolo), continua ? h('p.piccolo.tenue', null, 'Incolla questo prompt nella stessa chat: l\'AI scrive solo le domande che mancano.')
                : aParti ? h('p.piccolo.tenue', null, descriviProfilo(prof))
                    : h('label.riga-tra.piccolo', null, '2 schede per messaggio (36 domande)', casella), zonaTrovate, rigaTesto, ...copiabile(testoPrompt, 'Prompt da copiare nell\'AI per ' + bersaglio.map(sig).join(' e '), continua ? '📋 Copia «continua da qui»' : '📋 Copia il prompt'), h('h3.centro-sotto', null, 'Risposta dell\'AI'), rispostaAI('Risposta dell\'AI con le schede ' + bersaglio.map(sig).join(' e '), 'Incolla qui la risposta (anche la chat intera)…', 'Leggi la risposta', t => leggiSchede(r, t, bersaglio, continua)));
        }
        function leggiSchede(r, testo, bersaglio, continua) {
            const l = Contratto.leggi(testo), piano = r.piano;
            if (!FORMATI_QUIZ.includes(l.formato)) {
                avviso('⛔ Non trovo domande di quiz. ' + (l.errori[0] || (l.formato === 'ignoto' ? 'Serve il blocco JSON con «quiz».' : 'È un ' + l.formato + '.')), 6000);
                return;
            }
            const d = (l.dati && typeof l.dati === 'object' ? l.dati : {}), nuove = (Array.isArray(d.quiz) ? d.quiz : []);
            let dati = d;
            if (continua) {
                const gia = (parteDi(r, bersaglio[0]) || { quiz: [] }).quiz, testi = new Set(gia.map(q => String(q.domanda || '').trim()));
                const solo = nuove.filter(q => !testi.has(String(q.domanda || '').trim()));
                dati = { ...d, scheda: sig(bersaglio[0]), quiz: [...gia, ...solo.map(q => ({ ...q, scheda: q.scheda || sig(bersaglio[0]) }))] };
            }
            const qs = Contratto.aQuiz({ ...l, dati }, { step: pref(r), scheda: bersaglio[0] });
            const diParte = Number(d.da) >= 1;
            const perScheda = new Map(), fuori = [];
            for (const q of qs) {
                const n = ImportaParti.numScheda(q.scheda) || bersaglio[0], p = piano.schede.find(x => x.n === n);
                if (!p) {
                    if (!fuori.includes(n))
                        fuori.push(n);
                    continue;
                }
                const lst = perScheda.get(n) || [];
                lst.push({ ...q, categoria: p.categoria, sottoStep: q.sottoStep || p.micro[0] });
                perScheda.set(n, lst);
            }
            if (!perScheda.size) {
                avviso('⛔ Nessuna domanda delle schede del piano in questa risposta.', 6000);
                return;
            }
            const righe = [], schede = (r.schede || []).map(x => ({ ...x }));
            for (let [n, lst] of [...perScheda].sort((a, b) => a[0] - b[0])) {
                const id = idParte(r, n), gia = Stato.prendi(id);
                if (diParte && gia && !gia.deleted)
                    lst = Centro.unisciDomande(gia.quiz, lst);
                Stato.salva({ id, type: 'parteq', updatedAt: gia ? gia.updatedAt : 0, cre: r.id, parte: Centro.nomeParte({ materia: r.nomeMateria, step: r.step }, n), scheda: n, quiz: lst }, true);
                const x = schede.find(s => s.n === n), ok = lst.length >= PER();
                x.stato = ok ? 'arrivata' : 'interrotta';
                x.parteId = id;
                righe.push((ok ? '✅ ' : '✂️ ') + sig(n) + ': ' + lst.length + ' domande' + (ok ? '' : ' su ' + PER() + (diParte ? ' — ora la prossima parte' : ' — premi «Continua da qui»')));
            }
            if (fuori.length)
                righe.push('⚠️ Ignorate le domande di ' + fuori.map(sig).join(', ') + ': non sono nel piano.');
            for (const n of bersaglio)
                if (!perScheda.has(n))
                    righe.push('⏳ ' + sig(n) + ': nessuna domanda arrivata.');
            if (l.riparazioni.length)
                righe.push('🔧 ' + l.riparazioni.join(' · '));
            for (const a of l.avvisi.slice(0, 5))
                righe.push('⚠️ ' + a);
            salva({ ...r, schede, esiti: {} });
            scelta = 0;
            parteScelta = 0;
            nota = notaDi(righe);
            registroRip = [];
            vai(3);
        }
        function passoControllo() {
            const r = rec, { qs: grezze, daScheda } = domande(r);
            const rip = Validatore.ripara(grezze);
            if (rip.log.length) {
                salvaDomande(r, rip.qs, daScheda);
                registroRip = [...registroRip, ...rip.log];
            }
            const qs = rip.qs, { v, problemi, corr } = controlla(qs, false, problemiCit(r, qs));
            const daCorreggere = corr.nDomande;
            salva({ ...r, esiti: { ...(r.esiti || {}), controllato: true, daCorreggere } });
            const err = problemi.filter(p => p.sev === 'err'), warn = problemi.filter(p => p.sev !== 'err');
            const attese = Math.max(qs.length, (r.schede || []).length * PER()), conErr = new Set(err.map(p => p.id));
            const buone = qs.filter((q, i) => !conErr.has(String(q.id || '') || '(riga ' + (i + 1) + ')')).length, mancano = attese - buone;
            return h('div.centro-passo-corpo', null, h('p.piccolo', null, h('b', null, buone + '/' + attese + ' fatte bene'), ' · arrivate ' + qs.length + ' · da correggere con patch ' + daCorreggere + (v.pronte > buone ? ' · importabili ' + v.pronte : '')), registroRip.length ? h('details', null, h('summary.piccolo', null, '🔧 Riparazioni automatiche già fatte: ' + registroRip.length), h('ul.piccolo.tenue.centro-avvisi', { 'aria-label': 'Riparazioni automatiche' }, ...registroRip.map(t => h('li', null, t)))) : null, err.length ? h('h3.centro-sotto', null, '⛔ Da rifare · ' + nDomande(err)) : null, elencoProblemi(err, 'Problemi da rifare', corr.manuali), corr.manuali.length ? h('p.piccolo.tenue', null, '✋ = da sistemare a mano: le patch non bastano (' + corr.manuali.length + ').') : null, warn.length ? h('details', null, h('summary.piccolo', null, '⚠️ Avvisi di qualità: ' + warn.length + ' su ' + nDomande(warn)), elencoAvvisi(warn, 'Avvisi di qualità')) : null, !problemi.length ? h('p.piccolo', null, '✅ Nessun problema trovato.') : null, bloccoCitazioni(r, qs), h('div.chips', null, daCorreggere ? h('button.btn', { type: 'button', onclick: () => vai(5) }, 'Correggi ' + daCorreggere + (daCorreggere === 1 ? ' domanda →' : ' domande →'))
                : mancano > 0 ? h('button.btn', { type: 'button', onclick: () => vai(3) }, 'Completa le schede: ' + plur(mancano, 'domanda manca', 'domande mancano'))
                    : h('button.btn', { type: 'button', onclick: () => vai(6) }, 'Avanti: Prova →'), !daCorreggere && mancano > 0 && buone ? h('button.chip', { type: 'button', onclick: () => vai(6) }, 'Prova intanto le ' + buone + ' buone') : null, h('button.chip', { type: 'button', onclick: ricontrolla }, '🔁 Ricontrolla'), !daCorreggere && mancano > 0 ? null : h('button.chip', { type: 'button', onclick: () => vai(3) }, '📋 Torna alle schede')));
        }
        function bloccoCitazioni(r, qs) {
            const libri = libriVerificabili(r), l = libri[0], c = r.citazioni;
            if (!l)
                return h('div', null, h('h3.centro-sotto', null, '📖 Citazioni sul libro'), h('p.piccolo.tenue', null, 'Nessun libro con la corrispondenza delle pagine: le citazioni non si possono verificare sul PDF (' + DOVE_MAPPA + ').'));
            const stato = h('span.piccolo', { role: 'status' }), btn = h('button.chip', { type: 'button', 'aria-label': 'Verifica le citazioni sul PDF di ' + l.nome }, '🔎 Verifica le citazioni sul PDF');
            const scegli = h('input', { type: 'file', accept: 'application/pdf', multiple: true, 'aria-label': 'Scegli dal dispositivo il PDF di ' + l.nome });
            const altro = h('details', null, h('summary.piccolo', null, 'Usa un altro PDF dal dispositivo'), chipFile(scegli, 'Scegli il PDF'));
            scegli.addEventListener('change', () => {
                for (const f of Array.from(scegli.files || []))
                    pdfScelti.set(chiavePdf(l, f.name), { file: f, versione: f.size + ':' + f.lastModified });
                testiPer.clear();
                trovatePer.clear();
                nota = notaDi([(scegli.files || []).length + ' PDF scelti: ora verifica.']);
                vai(4);
            });
            btn.addEventListener('click', async () => {
                btn.disabled = true;
                try {
                    const pagine = Centro.pagineDaLeggere(qs, l.mappa);
                    if (!pagine.length) {
                        stato.textContent = 'Nessuna citazione con numero di pagina da verificare.';
                        return;
                    }
                    const versioni = new Map();
                    const testi = await testiPagine(l, pagine, m => { stato.textContent = m; }, versioni);
                    const { qs: dopo, daScheda } = domande(r), res = Centro.verificaCitazioni(dopo, l.mappa, p => testi.get(p) || '');
                    if (res.registro.length)
                        salvaDomande(r, res.qs, daScheda);
                    const fonteDi = (id) => String((res.qs.find(q => String(q.id) === id) || {}).fonte || '');
                    const nuovo = { ...r, citazioni: { quando: ymd(new Date()), libro: l.nome, firma: firmaCitazioni(l, res.qs),
                            drive: Array.from(versioni.values()), ok: res.ok, dubbi: res.dubbi, registro: res.registro, verificate: res.verificate,
                            problemi: res.problemi.map(p => ({ ...p, fonte: fonteDi(p.id) })) } };
                    validitaDrive.set(chiaveValidita(nuovo), 'valida');
                    salva(nuovo);
                    vai(4);
                }
                catch (e) {
                    console.warn('[centro] verifica citazioni', e);
                    stato.textContent = '⛔ ' + (e instanceof Error ? e.message : String(e)) + ': scegli il PDF dal dispositivo e riprova.';
                    altro.open = true;
                    btn.disabled = false;
                }
            });
            const fatto = c && c.libro === l.nome && citazioniValide(r, qs) ? (() => {
                const [a, m, g] = c.quando.split('-'), np = problemiCit(r, qs).length;
                return [h('p.piccolo', null, 'Verificate il ' + g + '/' + m + '/' + a + ' su «' + l.nome + '»: ✅ ' + c.ok + ' giuste · ↔ ' + c.registro.length + ' corrette da sole · ⚠/✗ ' + np + ' nel prompt di correzione · ❓ ' + c.dubbi.length + ' non verificabili'),
                    c.dubbi.length ? h('p.piccolo.tenue', null, '❓ Pagina senza testo leggibile o citazione senza numero: ' + c.dubbi.join(', ') + '. Controllale tu sul libro.') : null,
                    c.registro.length ? h('details', null, h('summary.piccolo', null, '↔ Citazioni corrette sulla pagina accanto: ' + c.registro.length), h('ul.piccolo.tenue.centro-avvisi', { 'aria-label': 'Citazioni corrette' }, ...c.registro.map(t => h('li', null, t)))) : null];
            })() : [c ? h('p.piccolo', null, 'Verifica precedente da ripetere: la fonte è cambiata o deve essere riconfermata.')
                    : h('p.piccolo.tenue', null, 'Controlla che ogni «fonte» citi la pagina giusta di «' + l.nome + '»: l\'app legge la pagina (e quelle accanto) e cerca le parole chiave della domanda.' + (libri.length > 1 ? ' Si usa il primo libro con la mappa.' : ''))];
            return h('div', null, h('h3.centro-sotto', null, '📖 Citazioni sul libro'), ...fatto, h('p.piccolo.tenue', null, 'Il PDF viene dalla Biblioteca' + (l.pdf.every(f => pdfBiblioteca(l, f.nome)) ? ' (salvato su questo dispositivo).' : ' o dal tuo Drive.')), h('div.chips', null, btn), altro, stato);
        }
        let conAvvisi = false;
        function passoCorreggi() {
            const r = rec, { qs, daScheda } = domande(r), { corr } = controlla(qs, conAvvisi, problemiCit(r, qs));
            const casella = h('input', { type: 'checkbox', checked: conAvvisi || undefined });
            casella.addEventListener('change', () => { conAvvisi = casella.checked; vai(5); });
            function applica(t) {
                const lp = DiagnosiQuiz.leggiPatch(t);
                if ('errore' in lp) {
                    avviso('⛔ ' + lp.errore, 6000);
                    return;
                }
                const ap = DiagnosiQuiz.applicaPatch(qs, lp.patch, corr.autorizzate);
                salvaDomande(r, ap.qs, daScheda);
                const dopo = controlla(ap.qs, false, problemiCit(r, ap.qs)), resta = dopo.corr.nDomande;
                salva({ ...r, esiti: { ...(r.esiti || {}), controllato: true, daCorreggere: resta } });
                const righe = ['🩹 Patch applicate a ' + ap.n + (ap.n === 1 ? ' domanda' : ' domande') + '.',
                    ...(ap.mancanti.length ? ['⚠️ Id non trovati: ' + ap.mancanti.join(', ')] : []),
                    ...(ap.rifiutate.length ? ['⛔ Patch rifiutate: ' + ap.rifiutate.join('; ')] : []),
                    resta ? '⛔ Restano ' + resta + ' domande da correggere: ecco il nuovo prompt.' : '✅ Ricontrollo superato: nessuna domanda da correggere.'];
                nota = notaDi(righe);
                vai(resta ? 5 : 6);
            }
            return h('div.centro-passo-corpo', null, h('p.piccolo.tenue', null, '1) Copia il prompt di correzione nella stessa chat: l\'AI rimanda solo i campi da rifare. 2) Incolla le patch: l\'app le applica e ricontrolla.'), h('label.riga-tra.piccolo', null, 'Chiedi di correggere anche gli avvisi', casella), h('p.piccolo', null, h('b', null, corr.nDomande + (corr.nDomande === 1 ? ' domanda' : ' domande')), ' nel prompt'), ...copiabile(corr.testo, 'Prompt di correzione da copiare nell\'AI', '📋 Copia il prompt di correzione'), corr.manuali.length ? h('p.piccolo', null, '✋ Da sistemare a mano: ' + corr.manuali.map(p => p.id + ' — ' + p.msg).join('; ')) : null, corr.globali.length ? h('p.piccolo', null, '⚠️ Squilibri d\'insieme (non si correggono con patch): ' + corr.globali.slice(0, 5).map(p => p.id + ' — ' + p.msg).join('; ')) : null, h('h3.centro-sotto', null, 'Patch dell\'AI'), rispostaAI('Patch JSON dell\'AI', 'Incolla qui le patch ([{"id":"…","campo":"…"}])…', '🩹 Applica le patch', applica), h('div.chips', null, h('button.chip', { type: 'button', onclick: ricontrolla }, '🔁 Ricontrolla'), h('button.chip', { type: 'button', 'aria-label': 'Prosegui senza correggere: le domande bloccate non si importano',
                onclick: () => { salva({ ...r, esiti: { ...(r.esiti || {}), controllato: true, daCorreggere: 0 } }); vai(6); } }, '⏭ Prosegui senza correggere')));
        }
        const provate = new Set();
        function domandeProva(r, n) {
            const p = parteDi(r, n), qs = p ? p.quiz : [], sk = 'prova-' + pref(r) + '-s' + n;
            const lista = qs.map(q => ImportaQuiz.domanda(q, sk, pref(r))).filter((d) => !!d);
            return { lista, escluse: qs.length - lista.length };
        }
        function prova(r, n) {
            const { lista } = domandeProva(r, n), p = r.piano.schede.find(x => x.n === n);
            if (!lista.length) {
                avviso('Nessuna domanda valida da provare in ' + sig(n) + '.');
                return;
            }
            const pk = { tipo: 'step', id: 'prova', step: 0, titolo: '', aggiornato: '', risorse: { libri: {}, quiz: {} }, materie: [] };
            const s = { id: 'prova-' + pref(r) + '-s' + n, k: n, n: (r.schede || []).length, titolo: 'Prova ' + sig(n), tipo: 'P', problemi: false, pagine: '', quizFile: '' };
            provate.add(n);
            fg.chiudi();
            QuizApp.apri(pk, r.materia, p ? p.micro[0] : r.step, s, () => lista, { occh: '🧪 Prova · ' + r.nomeMateria + ' ' + r.step + ' · ' + sig(n) + ' · senza statistiche',
                titolo: 'Prova della scheda ' + sig(n), prova: true, chiudi: () => { apriFoglio(); vai(6); } });
        }
        function passoProva() {
            const r = rec, sc = r.schede || [], piano = r.piano;
            const lista = h('ol.centro-schede', { 'aria-label': 'Schede da provare' }, ...sc.map(x => {
                const p = piano.schede.find(y => y.n === x.n), { lista: l, escluse } = domandeProva(r, x.n);
                return h('li.riga-tra', null, h('span', null, h('b', null, sig(x.n)), h('span.piccolo.tenue', null, ' ' + (p ? p.micro[0] : '') + ' · ' + l.length + ' domande' + (escluse ? ' (' + escluse + ' bloccate escluse)' : '') + (provate.has(x.n) ? ' · provata' : ''))), h('button.chip', { type: 'button', 'aria-label': 'Prova la scheda ' + sig(x.n) + ' nel quiz in app', disabled: l.length ? undefined : true, onclick: () => prova(r, x.n) }, '▶ Prova la scheda'));
            }));
            const avanti = () => { salva({ ...r, esiti: { ...(r.esiti || {}), provato: true } }); vai(7); };
            return h('div.centro-passo-corpo', null, h('p.piccolo.tenue', null, 'Fai il quiz di una scheda come lo vedrà lo studente. È una prova: non salva statistiche, ripassi né flashcard.'), lista, h('div.chips', null, h('button.btn', { type: 'button', onclick: avanti }, provate.size ? 'Avanti: Importa →' : 'Salta la prova: Importa →'), h('button.chip', { type: 'button', onclick: () => vai(4) }, '🔁 Torna al controllo')));
        }
        const CARTELLA = '🏗️ Centro di creazione';
        function letture(r) {
            const step = pref(r), quando = (n) => new Date(n || 0).toISOString();
            const parti = (r.schede || []).filter(x => x.stato !== 'da-fare').map(x => parteDi(r, x.n)).filter((p) => !!p)
                .map(p => ({ id: p.id, name: p.parte + '.json', cartella: CARTELLA, modificato: quando(p.updatedAt), tipo: 'parte', step, json: { parte: p.parte, quiz: p.quiz } }));
            const ch = Centro.chiusura(r.piano, { materia: r.nomeMateria, codice: r.materia, step: r.step, titolo: r.titolo, data: r.data, archetipo: Dominio.archetipoMateria(r.materia), perScheda: PER() });
            return [...parti, { id: 'chi-' + r.id, name: step + '-chiusura.json', cartella: CARTELLA, modificato: '', tipo: 'chiusura', step, json: ch }];
        }
        function passoImporta() {
            const r = rec, g = ImportaParti.raggruppa(letture(r)).find(x => x.tipo === 'parti');
            const esito = h('div.centro-nota', { role: 'status', hidden: true }), zona = h('div');
            if (!g)
                return h('div.centro-passo-corpo', null, h('p.piccolo', null, 'Nessuna scheda arrivata da importare.'), h('button.chip', { type: 'button', onclick: () => vai(3) }, '← Torna ai quiz'));
            const [cart] = Centro.albero([g]), st = cart.steps[0];
            const spunte = [];
            const conta = h('p.piccolo', { 'aria-live': 'polite' }), tutto = h('input', { type: 'checkbox', 'aria-label': 'Tutto lo step ' + st.sotto });
            const vaiBtn = h('button.btn', { type: 'button' }, 'Avanti: dove lo metto? →');
            const scelti = () => spunte.filter(x => x.el.checked);
            function aggiorna() {
                const sel = scelti(), sch = sel.reduce((a, x) => a + x.schede, 0), dom = sel.reduce((a, x) => a + x.domande, 0);
                tutto.checked = sel.length === spunte.length;
                tutto.indeterminate = sel.length > 0 && sel.length < spunte.length;
                conta.textContent = sel.length ? 'Selezionati: ' + sel.length + ' microstep · ' + sch + (sch === 1 ? ' scheda' : ' schede') + ' · ' + dom + ' domande' : 'Seleziona almeno un microstep.';
                vaiBtn.disabled = !sel.length;
                svuota(zona);
            }
            const voci = st.microstep.map(m => {
                const el = h('input', { type: 'checkbox', 'aria-label': 'Microstep ' + m.n });
                el.checked = true;
                el.addEventListener('change', aggiorna);
                spunte.push({ n: m.n, el, schede: m.schede.length, domande: m.domande });
                return h('li', null, h('label', null, el, ' ' + m.n + ' ', h('span.piccolo.tenue', null, m.schede.map(sig).join(', ') + ' · ' + m.domande + ' domande')));
            });
            tutto.checked = true;
            tutto.addEventListener('change', () => { for (const x of spunte)
                x.el.checked = tutto.checked; aggiorna(); });
            vaiBtn.addEventListener('click', () => {
                const u = ImportaParti.unisci(g), pk = Centro.filtra(u.pacchetto, scelti().map(x => x.n));
                const rapporto = ImportaParti.valida(pk, { bloccanti: u.bloccanti, duplicati: u.duplicati, completo: true });
                let t;
                try {
                    t = ImportaQuiz.traduci(ImportaQuiz.rinumera(pk));
                }
                catch (e) {
                    esito.hidden = false;
                    esito.textContent = '✗ ' + e.message;
                    return;
                }
                const prima = Stato.prendi('inn-' + t.k);
                svuota(zona);
                zona.appendChild(ImportaQuiz.pannelloScelta(t.k, t.nome + ' ' + t.sotto + ' · ' + t.titolo, ImportaQuiz.proponi(t), prima ? { corso: prima.corso, piano: prima.piano, data: prima.data } : null, prima ? 'Reimporta' : 'Inserisci', sc => {
                    const inn = ImportaDrive.salva(t, sc, CARTELLA, { accumula: true, rapporto });
                    salva({ ...r, esiti: { ...(r.esiti || {}), importato: true } });
                    svuota(zona);
                    esito.hidden = false;
                    svuota(esito);
                    const ns = t.sub.microstep.reduce((a, m) => a + m.schede.length, 0);
                    esito.append(h('p', null, '✓ ' + t.domande + ' domande · ' + ns + (ns === 1 ? ' scheda' : ' schede') + ' nei tuoi programmi (' + Studio.sigla(inn.k) + ').'), h('p.piccolo.tenue', null, prima ? 'Reimport: aggiornate le schede già presenti, nessun doppione.' : 'Le trovi in Oggi e in «Studia ora» nel giorno scelto.'), h('button.chip', { type: 'button', onclick: () => { fg.chiudi(); vaiScheda('oggi'); } }, '📅 Vai a Oggi'));
                }));
                const b = zona.querySelector('select, button');
                if (b)
                    b.focus({ preventScroll: true });
            });
            aggiorna();
            return h('div.centro-passo-corpo', null, h('p.piccolo.tenue', null, 'Scegli cosa importare. Il file di chiusura (sotto-schede, ripassi +1/+3/+7 g, durata) lo scrive l\'app dal piano approvato.'), h('ul.centro-albero', { 'aria-label': 'Cosa importare' }, h('li', null, h('span.piccolo.tenue', null, '📁 ' + cart.cartella), h('ul', null, h('li', null, h('label.forte', null, tutto, ' ' + r.nomeMateria + ' ' + st.sotto + ' ', h('span.piccolo.tenue', null, st.schede + ' schede · ' + st.domande + ' domande')), h('ul', null, ...voci))))), st.errore ? h('p.piccolo', null, '⚠️ ' + st.errore) : null, conta, h('div.chips', null, vaiBtn, h('button.chip', { type: 'button', onclick: () => vai(6) }, '← Torna alla prova')), zona, esito);
        }
        function impostazioni() {
            const ta = h('textarea', { rows: 4, 'aria-label': 'Fonti escluse, una per riga' });
            const stato = h('p.piccolo.tenue', { role: 'status' });
            const carica = () => { ta.value = StrumentiQuiz.esclusi().join('\n'); };
            carica();
            return h('div', null, QuoteUI.pannello(), h('details.centro-impostazioni', null, h('summary.piccolo', null, '⚙️ Impostazioni del Centro'), h('p.piccolo.tenue', null, 'Fonti escluse (eserciziari commerciali): l\'AI non deve usarle e i file con questi nomi non entrano tra le fonti. Una per riga.'), ta, h('div.chips', null, h('button.chip', { type: 'button', onclick: () => { StrumentiQuiz.salvaEsclusi(ta.value.split('\n')); carica(); stato.textContent = '✓ Lista salvata (' + StrumentiQuiz.esclusi().length + ').'; } }, '💾 Salva lista'), h('button.chip', { type: 'button', onclick: () => { StrumentiQuiz.salvaEsclusi(null); carica(); stato.textContent = 'Ripristinata la lista predefinita.'; } }, '↺ Predefiniti')), stato));
        }
        const dubbie = h('div');
        function pannelloDubbie() {
            const tutti = Stato.tutti('creazione'), voci = Centro.citazioniDubbie(tutti, (r) => {
                const l = libriVerificabili(r)[0];
                return !!l && r.citazioni?.firma === firmaCitazioni(l, domande(r).qs);
            });
            if (!voci.length)
                return null;
            return h('details.centro-dubbie', null, h('summary', null, 'Citazioni da verificare (' + voci.length + ')'), h('p.piccolo.tenue', null, 'Riferimenti che l’app non ha potuto confermare sul libro: controllali tu prima di usare le domande per la padronanza.'), h('ul.piccolo.centro-avvisi', { 'aria-label': 'Citazioni da verificare' }, ...voci.map(x => h('li', null, (x.tipo === 'pagina_errata' ? '✗ ' : x.tipo === 'da_ripetere' ? '↻ ' : '❓ ') + x.titolo + ' · ' + (x.domanda === '*' ? 'tutte le domande' : x.domanda) + ': ' + x.motivo + ' ', h('button.btn-testo', { type: 'button', onclick: () => { const r = tutti.find(y => y.id === x.rec); if (r) {
                    rec = r;
                    vai(4);
                } } }, 'Apri')))));
        }
        const corpo = h('div.centro', null, h('div.riga-tra', null, indicatore, indietro), dubbie, zona, impostazioni());
        let fg = { chiudi: () => undefined };
        const apriFoglio = () => { fg = foglio({ titolo: 'Centro di creazione', corpo }); };
        apriFoglio();
        vai(passo);
    }
    return { apri, interni: { testiPagine } };
})();

const CodaQuiz = (() => {
    const NOME_DB = 'imc-coda-quiz';
    const STORE_LAVORI = 'lavori', STORE_LEASE = 'lease';
    const TERMINALI = new Set(['completato', 'annullato']);
    const PASSI = {
        in_coda: ['in_esecuzione', 'in_pausa', 'annullato'],
        in_esecuzione: ['in_coda', 'in_pausa', 'completato', 'annullato'],
        in_pausa: ['in_coda', 'annullato'],
        completato: [],
        annullato: [],
    };
    let tab = '';
    function canonico(v) {
        if (v === null || typeof v !== 'object')
            return JSON.stringify(v);
        if (Array.isArray(v))
            return '[' + v.map(canonico).join(',') + ']';
        const o = v;
        return '{' + Object.keys(o).sort().map(k => JSON.stringify(k) + ':' + canonico(o[k])).join(',') + '}';
    }
    function hash(s) {
        let a = 0x811c9dc5, b = 0x9e3779b9 ^ s.length;
        for (let i = 0; i < s.length; i++) {
            const c = s.charCodeAt(i);
            a = Math.imul(a ^ c, 0x01000193);
            b = Math.imul(b ^ c, 0x5bd1e995);
            b ^= b >>> 13;
        }
        return (a >>> 0).toString(36) + (b >>> 0).toString(36);
    }
    function accountPulito(account) {
        const a = String(account || '').trim().toLowerCase();
        if (!a)
            throw new Error('account della coda mancante');
        return a;
    }
    function sorgentePulita(s) {
        if (!s || !['testo', 'pdf', 'libro_pdf', 'qcreato'].includes(s.tipo) || !String(s.id || '').trim() || !String(s.versione || '').trim())
            throw new Error('sorgente della coda non valida');
        return { tipo: s.tipo, id: String(s.id).trim(), versione: String(s.versione).trim() };
    }
    function idDeterministico(account, sorgente, specifica) {
        return 'cq-' + hash(canonico([accountPulito(account), sorgentePulita(sorgente), specifica || {}]));
    }
    function copiaInput(input) {
        if (!input)
            return undefined;
        return {
            pagine: (input.pagine || []).map(p => ({ n: Math.max(1, Math.floor(Number(p.n)) || 1), testo: String(p.testo || ''),
                fileId: p.fileId ? String(p.fileId) : undefined, fileNome: p.fileNome ? String(p.fileNome) : undefined,
                paginaFile: p.paginaFile ? Math.max(1, Math.floor(Number(p.paginaFile)) || 1) : undefined })),
            pagineVuote: Math.max(0, Math.floor(Number(input.pagineVuote)) || 0),
            fonti: input.fonti?.map(f => ({ id: String(f.id), nome: String(f.nome), versione: String(f.versione),
                pagine: Math.max(0, Math.floor(Number(f.pagine)) || 0), pagineVuote: Math.max(0, Math.floor(Number(f.pagineVuote)) || 0),
                primaPagina: Math.max(0, Math.floor(Number(f.primaPagina)) || 0), ultimaPagina: Math.max(0, Math.floor(Number(f.ultimaPagina)) || 0) })),
        };
    }
    function nuovo(account, sorgente, specifica, ora = Date.now(), input) {
        const acc = accountPulito(account), src = sorgentePulita(sorgente), spec = specifica || {};
        return { account: acc, id: idDeterministico(acc, src, spec), stato: 'in_coda', tentativi: 0, sorgente: src, specifica: spec,
            creatoIl: ora, aggiornatoIl: ora, prossimoTentativoIl: null, ultimoErrore: null, input: copiaInput(input), risultati: [], revisioni: [], checkpoint: [] };
    }
    function lavoriDaPiano(account, sorgente, base, piano, ora = Date.now(), input) {
        const quote = piano && Array.isArray(piano.perMicrostep) ? piano.perMicrostep : [], visti = new Set();
        const totale = quote.reduce((n, q) => n + Math.floor(Number(q.quantita) || 0), 0);
        if (!quote.length || totale !== Math.floor(Number(piano.totale) || 0) || totale < 1 || totale > 200)
            throw new Error('piano quantità della coda non valido');
        return quote.map((q, i) => {
            const id = String(q.id || '').trim(), quantita = Math.floor(Number(q.quantita) || 0);
            if (!id || visti.has(id) || quantita < 1 || quantita > 200)
                throw new Error('quota microstep della coda non valida');
            visti.add(id);
            const mirato = {};
            if (q.argomento)
                mirato.argomento = String(q.argomento).slice(0, 300);
            if (q.pagine0 && q.pagine0[0] >= 1 && q.pagine0[1] >= q.pagine0[0]) {
                mirato.pagineDa = Math.floor(q.pagine0[0]);
                mirato.pagineA = Math.floor(q.pagine0[1]);
            }
            if (q.fileId)
                mirato.fileId = String(q.fileId);
            if (q.nomeFile)
                mirato.fileNome = String(q.nomeFile);
            if (Number(q.livello) >= 3)
                mirato.livello = Math.min(4, Math.floor(Number(q.livello)));
            return nuovo(account, sorgente, { ...(base || {}), ...mirato, microstep: id, quantita }, ora + i, input);
        });
    }
    function cambia(l, stato, ora = Date.now()) {
        if (l.stato === stato)
            return { ...l };
        if (!PASSI[l.stato].includes(stato))
            throw new Error('transizione non valida: ' + l.stato + ' -> ' + stato);
        return { ...l, stato, aggiornatoIl: ora, richiestaInCorso: undefined };
    }
    function proprietarioTab() {
        if (tab)
            return tab;
        const c = typeof globalThis !== 'undefined' ? globalThis.crypto : undefined;
        tab = 'tab-' + (c && typeof c.randomUUID === 'function' ? c.randomUUID() : Date.now().toString(36) + '-' + Math.random().toString(36).slice(2));
        try {
            if (locks()) {
                void locks().request(LOCK + tab, () => new Promise(() => undefined));
                conLock = true;
            }
        }
        catch (_) {
            conLock = false;
        }
        return tab;
    }
    const LOCK = 'imc-coda-scheda-';
    let conLock = false;
    const locks = () => typeof navigator !== 'undefined' && navigator.locks && typeof navigator.locks.request === 'function' ? navigator.locks : null;
    async function liberaSeChiusa(acc, ora) {
        const lm = locks();
        if (!lm)
            return;
        const d = await db(), l = await new Promise((ok, ko) => { const rq = d.transaction(STORE_LEASE, 'readonly').objectStore(STORE_LEASE).get(acc); rq.onsuccess = () => ok(rq.result); rq.onerror = () => ko(rq.error); });
        if (!l || !l.vivo || l.scadeIl <= ora || l.proprietario === proprietarioTab())
            return;
        const tenuti = await lm.query().then(q => (q.held || []).map(x => x.name), () => null);
        if (!tenuti || tenuti.includes(LOCK + l.proprietario))
            return;
        await new Promise((ok, ko) => {
            const tx = d.transaction(STORE_LEASE, 'readwrite'), st = tx.objectStore(STORE_LEASE), rq = st.get(acc);
            rq.onsuccess = () => { const x = rq.result; if (x && x.proprietario === l.proprietario)
                st.delete(acc); };
            tx.oncomplete = () => ok();
            tx.onerror = () => ko(tx.error);
            tx.onabort = () => ko(tx.error);
        });
    }
    function accountAttuale() {
        const drive = typeof Drive !== 'undefined' && Drive.stato && Drive.stato.email ? String(Drive.stato.email) : '';
        const locale = typeof Privacy !== 'undefined' ? Privacy.accLocale() : '';
        if (drive || locale)
            return accountPulito(drive || locale);
        return 'ospite:' + (typeof Privacy !== 'undefined' ? Privacy.idDispositivo() : 'locale');
    }
    let dbc = null;
    const db = () => (dbc || (dbc = idbCache(() => new Promise((ok, ko) => {
        try {
            const rq = indexedDB.open(NOME_DB, 1);
            rq.onupgradeneeded = () => {
                if (!rq.result.objectStoreNames.contains(STORE_LAVORI))
                    rq.result.createObjectStore(STORE_LAVORI, { keyPath: ['account', 'id'] });
                if (!rq.result.objectStoreNames.contains(STORE_LEASE))
                    rq.result.createObjectStore(STORE_LEASE, { keyPath: 'account' });
            };
            rq.onsuccess = () => { rq.result.onversionchange = () => rq.result.close(); ok(rq.result); };
            rq.onerror = () => ko(rq.error || new Error('IndexedDB della coda non disponibile'));
            rq.onblocked = () => ko(new Error('IndexedDB della coda bloccato'));
        }
        catch (e) {
            ko(e);
        }
    }), STORE_LEASE)))();
    const chiave = (account, id) => [accountPulito(account), id];
    function tuttiDaStore(st, ok, ko) {
        const rq = st.getAll();
        rq.onsuccess = () => ok((rq.result || []));
        rq.onerror = () => ko(rq.error);
    }
    async function aggiungi(account, sorgente, specifica, ora = Date.now(), input) {
        const d = await db(), l = nuovo(account, sorgente, specifica, ora, input);
        return new Promise((ok, ko) => {
            const tx = d.transaction(STORE_LAVORI, 'readwrite'), st = tx.objectStore(STORE_LAVORI), rq = st.get(chiave(l.account, l.id));
            let out = l;
            rq.onsuccess = () => {
                if (rq.result) {
                    out = rq.result;
                    if (input && !out.input) {
                        out = { ...out, input: copiaInput(input) };
                        st.put(out);
                    }
                }
                else
                    st.put(l);
            };
            tx.oncomplete = () => ok(out);
            tx.onerror = () => ko(tx.error);
            tx.onabort = () => ko(tx.error || new Error('salvataggio della coda annullato'));
        });
    }
    async function aggiungiPiano(account, sorgente, base, piano, ora = Date.now(), input) {
        const lavori = lavoriDaPiano(account, sorgente, base, piano, ora, input), out = [];
        for (const l of lavori)
            out.push(await aggiungi(l.account, l.sorgente, l.specifica, l.creatoIl, input));
        return out;
    }
    async function lista(account) {
        const acc = accountPulito(account), d = await db();
        return new Promise((ok, ko) => tuttiDaStore(d.transaction(STORE_LAVORI).objectStore(STORE_LAVORI), xs => ok(xs.filter(x => x.account === acc).sort((a, b) => a.creatoIl - b.creatoIl || a.id.localeCompare(b.id))), ko));
    }
    async function aggiorna(account, id, fn) {
        const d = await db(), key = chiave(account, id);
        return new Promise((ok, ko) => {
            const tx = d.transaction(STORE_LAVORI, 'readwrite'), st = tx.objectStore(STORE_LAVORI), rq = st.get(key);
            let out = null;
            let causa = null;
            rq.onsuccess = () => { if (!rq.result) {
                causa = new Error('lavoro non trovato');
                tx.abort();
                return;
            } try {
                out = fn(rq.result);
                st.put(out);
            }
            catch (e) {
                causa = e;
                tx.abort();
            } };
            tx.oncomplete = () => out ? ok(out) : ko(causa || new Error('lavoro non trovato'));
            tx.onerror = () => ko(causa || tx.error);
            tx.onabort = () => ko(causa || tx.error || new Error('aggiornamento annullato'));
        });
    }
    const pausa = (account, id, ora = Date.now()) => aggiorna(account, id, l => cambia(l, 'in_pausa', ora));
    const riprendi = (account, id, ora = Date.now(), subito = false) => aggiorna(account, id, l => ({ ...cambia(l, 'in_coda', ora), ...(subito ? { prossimoTentativoIl: null } : {}), prioritaIl: ora,
        ...(l.stato === 'in_pausa' ? { giroDa: (l.checkpoint || []).length, autoGiri: 0 } : {}) }));
    const annulla = (account, id, ora = Date.now()) => aggiorna(account, id, l => TERMINALI.has(l.stato) ? { ...l } : cambia(l, 'annullato', ora));
    const completa = (account, id, ora = Date.now()) => aggiorna(account, id, l => cambia(l, 'completato', ora));
    const segnaRichiesta = (account, id) => aggiorna(account, id, l => l.stato === 'in_esecuzione' ? { ...l, richiestaInCorso: true } : { ...l });
    const guasti = (l) => l.guasti && l.guasti[1] === (l.checkpoint || []).length ? l.guasti[0] : 0;
    function rimanda(account, id, errore, prossimoTentativoIl, ora = Date.now(), guasto = false) {
        return aggiorna(account, id, l => l.stato !== 'in_esecuzione' ? { ...l }
            : guasto && guasti(l) >= 3 ? { ...cambia(l, 'in_pausa', ora), tentativi: l.tentativi + 1, guasti: undefined, prossimoTentativoIl: null, ultimoErrore: 'Quattro risposte di fila inutilizzabili: ' + errore }
                : ({ ...cambia(l, 'in_coda', ora), tentativi: l.tentativi + 1, ...(guasto ? { guasti: [guasti(l) + 1, (l.checkpoint || []).length] } : {}),
                    ultimoErrore: String(errore || 'errore sconosciuto'), prossimoTentativoIl }));
    }
    const fermaIncerto = (account, id, errore, ora = Date.now()) => aggiorna(account, id, l => l.stato !== 'in_esecuzione' ? { ...l }
        : ({ ...cambia(l, 'in_pausa', ora), tentativi: l.tentativi + 1, ultimoErrore: String(errore), prossimoTentativoIl: null }));
    function salvaQualita(account, id, cp, esiti, totale, sostituisci, ora = Date.now()) {
        return aggiorna(account, id, l => {
            if (l.stato !== 'in_esecuzione')
                return { ...l };
            const cps = l.checkpoint || [];
            if (cps.some(x => x.id === cp.id))
                return { ...cambia(l, 'in_coda', ora) };
            const risultati = (l.risultati || []).slice(), revisioni = (l.revisioni || []).slice();
            const ids = new Set(esiti.map(e => e.id));
            if (sostituisci)
                for (let i = revisioni.length - 1; i >= 0; i--)
                    if (ids.has(revisioni[i].id))
                        revisioni.splice(i, 1);
            for (const e of CodaQuizQualita.perStudio(esiti, !!l.specifica.studioVerifica)) {
                if (e.stato === 'pronta') {
                    if (!risultati.some(q => String(q.id || '') === e.id))
                        risultati.push(e.domanda);
                }
                else {
                    const r = { id: e.id, domanda: e.domanda, stato: e.stato, tentativi: e.tentativi, motivi: e.motivi.slice(), pagine: e.pagine.slice(), cronologia: e.cronologia?.slice() };
                    const i = revisioni.findIndex(x => x.id === e.id);
                    if (i >= 0)
                        revisioni[i] = r;
                    else
                        revisioni.push(r);
                }
            }
            const rapporto = CodaQuizQualita.rapporto(risultati, revisioni, ora), ch = chiusura(risultati, revisioni, rapporto.daCorreggere, totale);
            return { ...cambia(l, ch.stato, ora), risultati: risultati.slice(0, totale), revisioni,
                rapportoQualita: rapporto, checkpoint: [...cps, { ...cp, salvatoIl: ora }], prossimoTentativoIl: null, ultimoErrore: ch.motivo };
        });
    }
    function salvaCervello(account, id, cp, pronte, sospese, totale, ora = Date.now()) {
        return aggiorna(account, id, l => {
            if (l.stato !== 'in_esecuzione')
                return { ...l };
            const cps = l.checkpoint || [];
            if (cps.some(x => x.id === cp.id))
                return { ...cambia(l, 'in_coda', ora) };
            const risultati = (l.risultati || []).slice(), revisioni = (l.revisioni || []).slice();
            const rev = (d, stato, motivi) => ({ id: String(d.id), domanda: d, stato, tentativi: 3, motivi, pagine: [] });
            for (const e of CodaQuizQualita.perStudio(pronte.map(d => ({ id: String(d.id), domanda: d, stato: 'pronta', tentativi: 0, motivi: [], pagine: [] })), !!l.specifica.studioVerifica)) {
                if (e.stato === 'pronta') {
                    if (!risultati.some(q => String(q.id || '') === e.id))
                        risultati.push(e.domanda);
                }
                else
                    revisioni.push(rev({ ...e.domanda, daVerificare: true }, 'da_rivedere', e.motivi));
            }
            for (const x of sospese)
                revisioni.push(rev(x.domanda, 'da_rivedere', [x.motivo]));
            const valide = risultati.length + revisioni.filter(r => r.domanda.daVerificare).length;
            const ultimi = [...cps.slice(l.giroDa || 0), cp].slice(-3), fermo = ultimi.length === 3 && ultimi.every(x => !x.ottenute);
            const pieno = valide >= Math.max(1, totale);
            const claude = typeof claudeRuntime === 'function' && !!claudeRuntime(), giri = claude ? AUTO_GIRI_CLAUDE : AUTO_GIRI;
            const fatti = claude && cp.ottenute > 0 ? 0 : (l.autoGiri || 0);
            const auto = !pieno && fermo && fatti < giri;
            const storiche = pieno || auto ? [...(l.revisioniStoriche || []), ...revisioni.filter(sospesa)] : l.revisioniStoriche;
            if (pieno || auto)
                for (let i = revisioni.length - 1; i >= 0; i--)
                    if (sospesa(revisioni[i]))
                        revisioni.splice(i, 1);
            const pausa = fermo && !pieno && !auto;
            return { ...cambia(l, pieno ? 'completato' : pausa ? 'in_pausa' : 'in_coda', ora), risultati: risultati.slice(0, totale), revisioni, revisioniStoriche: storiche,
                ...(auto ? { autoGiri: fatti + 1, giroDa: cps.length + 1 } : fatti !== (l.autoGiri || 0) ? { autoGiri: fatti } : {}),
                rapportoQualita: CodaQuizQualita.rapporto(risultati, revisioni, ora), checkpoint: [...cps, { ...cp, salvatoIl: ora }], prossimoTentativoIl: null,
                ultimoErrore: pausa ? (claude ? (3 + 3 * giri) + ' lotti di fila senza domande nuove: le pagine di quest’unità non ne danno altre. Controlla le pagine o «Rigenera»'
                    : '3 lotti di fila senza domande valide anche dopo ' + giri + ' giri automatici: «Rigenera» per riprovare con altri modelli')
                    : auto ? 'Giro automatico ' + (fatti + 1) + ' di ' + giri + ': rigenero le domande mancanti' : null };
        });
    }
    const AUTO_GIRI = 2;
    const AUTO_GIRI_CLAUDE = 5;
    const sospesa = (r) => r.domanda.motore === 'cervello' && !r.domanda.daVerificare;
    const bocciata = (r) => r.stato === 'da_rivedere' && !r.domanda.daVerificare;
    const valideDi = (risultati, revisioni) => risultati.length + revisioni.filter(r => r.domanda.daVerificare).length;
    function chiusura(risultati, revisioni, daCorreggere, quantita) {
        const tot = Math.max(1, quantita), v = valideDi(risultati, revisioni), b = revisioni.filter(bocciata).length;
        if (v >= tot)
            return { stato: 'completato', motivo: null };
        if (!daCorreggere && v + b >= tot)
            return { stato: 'in_pausa', motivo: v + '/' + tot + ' fatte bene: ' + (tot - v) + ' da rigenerare' };
        return { stato: 'in_coda', motivo: null };
    }
    const incompleta = (l) => l.stato !== 'annullato' && valideDi(l.risultati || [], l.revisioni || []) < Math.max(1, Number(l.specifica.quantita) || 1);
    function rigeneraCoda(account, id, ora = Date.now()) {
        return aggiorna(account, id, l => {
            const via = (l.revisioni || []).filter(bocciata);
            if (!via.length)
                throw new Error('nessuna domanda in coda da rigenerare');
            return { ...l, stato: 'in_coda', aggiornatoIl: ora, revisioni: (l.revisioni || []).filter(r => !bocciata(r)), revisioniStoriche: [...(l.revisioniStoriche || []), ...via],
                rigenerazioni: (l.rigenerazioni || 0) + 1, giroDa: (l.checkpoint || []).length, prossimoTentativoIl: null, ultimoErrore: null, prioritaIl: ora, autoGiri: 0 };
        });
    }
    function chiudiSospesa(account, id, domandaId, scritta, ora = Date.now()) {
        return aggiorna(account, id, l => {
            const r = (l.revisioni || []).find(x => x.id === domandaId && sospesa(x));
            if (!r)
                throw new Error('domanda in coda non trovata');
            const revisioni = (l.revisioni || []).filter(x => x !== r), risultati = scritta ? [...(l.risultati || []), scritta] : (l.risultati || []).slice();
            const totale = Math.max(1, Number(l.specifica.quantita) || 1), fine = valideDi(risultati, revisioni) >= totale;
            return { ...l, stato: fine ? 'completato' : l.stato === 'completato' ? 'in_pausa' : l.stato, aggiornatoIl: ora, risultati, revisioni, revisioniStoriche: [...(l.revisioniStoriche || []), r],
                rapportoQualita: CodaQuizQualita.rapporto(risultati, revisioni, ora) };
        });
    }
    const salvaBatchQualita = (account, id, cp, esiti, totale, ora = Date.now()) => salvaQualita(account, id, cp, esiti, totale, false, ora);
    const salvaCorrezioni = (account, id, cp, esiti, totale, ora = Date.now()) => salvaQualita(account, id, cp, esiti, totale, true, ora);
    const passoEsterno = (account, id, fine, ora = Date.now()) => aggiorna(account, id, l => l.stato !== 'in_esecuzione' ? { ...l }
        : ({ ...cambia(l, fine ? 'completato' : 'in_coda', ora), richiestaInCorso: false, tentativi: 0, prossimoTentativoIl: null, ultimoErrore: null,
            checkpoint: [...(l.checkpoint || []), { id: 'lotto-' + ((l.checkpoint || []).length + 1), da: 0, richieste: 0, ottenute: 0, provider: '', modello: '', salvatoIl: ora }] }));
    const segnaInnesto = (account, id, innestoId, ora = Date.now()) => aggiorna(account, id, l => ({ ...l, innestoId, aggiornatoIl: ora }));
    function rigeneraDomanda(account, id, domandaId, ora = Date.now()) {
        return aggiorna(account, id, l => {
            const revisioni = (l.revisioni || []).slice(), i = revisioni.findIndex(x => x.id === domandaId && x.stato === 'da_rivedere');
            if (i < 0)
                throw new Error('domanda da rivedere non trovata');
            const [vecchia] = revisioni.splice(i, 1), storiche = [...(l.revisioniStoriche || []), vecchia];
            return { ...l, stato: 'in_coda', aggiornatoIl: ora, revisioni, revisioniStoriche: storiche, rigenerazioni: (l.rigenerazioni || 0) + 1, prossimoTentativoIl: null, ultimoErrore: null,
                giroDa: (l.checkpoint || []).length, prioritaIl: ora, autoGiri: 0 };
        });
    }
    function riprovaCorrezione(account, id, domandaId, ora = Date.now()) {
        return aggiorna(account, id, l => {
            if ((l.revisioni || []).some(r => r.id === domandaId && r.domanda.motore === 'cervello'))
                throw new Error('domanda del motore unico: usa «Rigenera»');
            const revisioni = (l.revisioni || []).map(r => r.id === domandaId && r.stato === 'da_rivedere'
                ? { ...r, stato: 'da_correggere', tentativi: 0, motivi: r.motivi.filter(m => !/^Correzione:/.test(m)) } : r);
            if (!revisioni.some(r => r.id === domandaId && r.stato === 'da_correggere'))
                throw new Error('domanda da rivedere non trovata');
            return { ...l, stato: 'in_coda', aggiornatoIl: ora, revisioni,
                rapportoQualita: CodaQuizQualita.rapporto(l.risultati || [], revisioni, ora), prossimoTentativoIl: null, ultimoErrore: null };
        });
    }
    function rivalidaLocale(account, id, ora = Date.now()) {
        return aggiorna(account, id, l => {
            if (!l.input)
                throw new Error('testo delle pagine non disponibile nella coda');
            const risultati = (l.risultati || []).slice(), revisioni = [], gia = risultati.slice();
            for (const r of l.revisioni || []) {
                if (r.domanda.motore === 'cervello') {
                    revisioni.push(r);
                    continue;
                }
                const e = CodaQuizQualita.perStudio(CodaQuizQualita.validaDomande([r.domanda], l.input.pagine, gia, r.tentativi, !l.specifica.studioVerifica), !!l.specifica.studioVerifica)[0];
                if (e.stato === 'pronta') {
                    if (!risultati.some(q => String(q.id || '') === e.id))
                        risultati.push(e.domanda);
                    gia.push(e.domanda);
                }
                else
                    revisioni.push({ id: e.id, domanda: e.domanda, stato: e.stato, tentativi: e.tentativi,
                        motivi: e.motivi, pagine: e.pagine, cronologia: r.cronologia?.slice() });
            }
            const rapporto = CodaQuizQualita.rapporto(risultati, revisioni, ora), totale = Math.max(1, Number(l.specifica.quantita) || 1), ch = chiusura(risultati, revisioni, rapporto.daCorreggere, totale);
            return { ...l, stato: ch.stato, aggiornatoIl: ora, risultati: risultati.slice(0, totale), revisioni,
                rapportoQualita: rapporto, prossimoTentativoIl: null, ultimoErrore: ch.motivo };
        });
    }
    async function elimina(account, id) {
        const d = await db(), key = chiave(account, id);
        return new Promise((ok, ko) => {
            const tx = d.transaction(STORE_LAVORI, 'readwrite'), st = tx.objectStore(STORE_LAVORI), rq = st.get(key);
            let tolto = false;
            let causa = null;
            rq.onsuccess = () => {
                const l = rq.result;
                if (!l)
                    return;
                if (!TERMINALI.has(l.stato)) {
                    causa = new Error('prima annulla o completa il lavoro');
                    tx.abort();
                    return;
                }
                st.delete(key);
                tolto = true;
            };
            tx.oncomplete = () => ok(tolto);
            tx.onerror = () => ko(causa || tx.error);
            tx.onabort = () => ko(causa || tx.error || new Error('cancellazione sicura annullata'));
        });
    }
    async function acquisisciLease(account, proprietario = proprietarioTab(), ora = Date.now(), durataMs = 15000) {
        const acc = accountPulito(account);
        await liberaSeChiusa(acc, ora);
        const d = await db(), vivo = conLock && proprietario === proprietarioTab();
        return new Promise((ok, ko) => {
            const tx = d.transaction(STORE_LEASE, 'readwrite'), st = tx.objectStore(STORE_LEASE), rq = st.get(acc);
            let preso = false;
            rq.onsuccess = () => { const l = rq.result; if (!l || l.scadeIl <= ora || l.proprietario === proprietario) {
                st.put({ account: acc, proprietario, scadeIl: ora + Math.max(1000, durataMs), aggiornatoIl: ora, ...(vivo ? { vivo } : {}) });
                preso = true;
            } };
            tx.oncomplete = () => ok(preso);
            tx.onerror = () => ko(tx.error);
            tx.onabort = () => ko(tx.error || new Error('lease annullato'));
        });
    }
    const rinnovaLease = acquisisciLease;
    async function rilasciaLease(account, proprietario = proprietarioTab()) {
        const acc = accountPulito(account), d = await db();
        return new Promise((ok, ko) => {
            const tx = d.transaction(STORE_LEASE, 'readwrite'), st = tx.objectStore(STORE_LEASE), rq = st.get(acc);
            let tolto = false;
            rq.onsuccess = () => { const l = rq.result; if (l && l.proprietario === proprietario) {
                st.delete(acc);
                tolto = true;
            } };
            tx.oncomplete = () => ok(tolto);
            tx.onerror = () => ko(tx.error);
            tx.onabort = () => ko(tx.error || new Error('rilascio lease annullato'));
        });
    }
    async function prossimo(account, proprietario = proprietarioTab(), ora = Date.now(), soloLavori) {
        const acc = accountPulito(account), d = await db();
        return new Promise((ok, ko) => {
            const tx = d.transaction([STORE_LEASE, STORE_LAVORI], 'readwrite'), sl = tx.objectStore(STORE_LEASE), sj = tx.objectStore(STORE_LAVORI);
            let out = null;
            const lr = sl.get(acc);
            lr.onsuccess = () => {
                const lease = lr.result;
                if (!lease || lease.proprietario !== proprietario || lease.scadeIl <= ora)
                    return;
                tuttiDaStore(sj, xs => {
                    const candidati = xs.filter(x => x.account === acc && (!soloLavori || soloLavori.includes(x.id)) && x.stato === 'in_coda' && (x.prossimoTentativoIl === null || x.prossimoTentativoIl <= ora))
                        .sort((a, b) => (b.prioritaIl || 0) - (a.prioritaIl || 0) || a.creatoIl - b.creatoIl || a.id.localeCompare(b.id));
                    if (candidati[0]) {
                        out = cambia(candidati[0], 'in_esecuzione', ora);
                        sj.put(out);
                    }
                }, e => { console.warn('CodaQuiz: lettura prossimo fallita', e); tx.abort(); });
            };
            tx.oncomplete = () => ok(out);
            tx.onerror = () => ko(tx.error);
            tx.onabort = () => ko(tx.error || new Error('presa del lavoro annullata'));
        });
    }
    async function recuperaInterrotti(account, ora = Date.now()) {
        const acc = accountPulito(account);
        await liberaSeChiusa(acc, ora);
        const d = await db();
        return new Promise((ok, ko) => {
            const tx = d.transaction([STORE_LEASE, STORE_LAVORI], 'readwrite'), sl = tx.objectStore(STORE_LEASE), sj = tx.objectStore(STORE_LAVORI);
            let n = 0;
            const lr = sl.get(acc);
            lr.onsuccess = () => {
                const lease = lr.result;
                if (lease && lease.scadeIl > ora)
                    return;
                if (lease)
                    sl.delete(acc);
                tuttiDaStore(sj, xs => {
                    for (const l of xs)
                        if (l.account === acc && l.stato === 'in_esecuzione') {
                            const incerta = l.richiestaInCorso && l.sorgente.tipo !== 'qcreato';
                            const ultimoErrore = incerta ? 'Esito incerto dopo l’invio: ripresa automatica, senza doppioni.' : l.ultimoErrore || 'esecuzione interrotta: ripresa automatica';
                            sj.put({ ...cambia(l, 'in_coda', ora), ultimoErrore });
                            n++;
                        }
                }, e => { console.warn('CodaQuiz: recupero fallito', e); tx.abort(); });
            };
            tx.oncomplete = () => ok(n);
            tx.onerror = () => ko(tx.error);
            tx.onabort = () => ko(tx.error || new Error('recupero della coda annullato'));
        });
    }
    async function svuotaTutto() {
        const d = await db();
        await new Promise((ok, ko) => {
            const tx = d.transaction([STORE_LAVORI, STORE_LEASE], 'readwrite');
            tx.objectStore(STORE_LAVORI).clear();
            tx.objectStore(STORE_LEASE).clear();
            tx.oncomplete = () => ok();
            tx.onerror = () => ko(tx.error);
            tx.onabort = () => ko(tx.error || new Error('pulizia della coda annullata'));
        });
    }
    const sveglia = (chi, si = true) => Schermo.tieni('coda:' + chi, si);
    if (typeof document !== 'undefined') {
        const riattiva = () => { if (document.hidden)
            return; recuperaInterrotti(accountAttuale()).catch(e => console.warn('CodaQuiz: ripresa non riuscita', e)); };
        document.addEventListener('visibilitychange', riattiva);
        riattiva();
    }
    return { bocciata, valideDi, incompleta, NOME_DB, nuovo, lavoriDaPiano, idDeterministico, cambia, aggiungi, aggiungiPiano, lista, pausa, riprendi, annulla, completa, rimanda, guasti, fermaIncerto, salvaBatchQualita, salvaCervello, rigeneraCoda, chiudiSospesa, salvaCorrezioni, passoEsterno, segnaInnesto, rigeneraDomanda, riprovaCorrezione, rivalidaLocale, elimina,
        acquisisciLease, rinnovaLease, rilasciaLease, prossimo, sveglia, segnaRichiesta, recuperaInterrotti, svuotaTutto, proprietarioTab, accountAttuale };
})();

const CodaQuizQualita = (() => {
    const STOP = new Set(['alla', 'alle', 'anche', 'come', 'con', 'cosa', 'dalla', 'delle', 'dello', 'dove', 'nella', 'nelle', 'oltre', 'pagina', 'perche', 'quale', 'sono', 'sulla', 'sulle', 'viene']);
    const testo = (v) => typeof v === 'string' ? v.trim() : '';
    const nomeNorm = (s) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim();
    const parole = (s) => (String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').match(/[a-z0-9]{4,}/g) || []).filter(x => !STOP.has(x));
    const numeri = (s) => (s.toLowerCase().match(/[a-z0-9]*\d[a-z0-9]*/g) || []).map(x => '#' + x);
    const firma = (q) => [...parole(testo(q.domanda)), ...numeri(testo(q.domanda))].join(' ');
    const SOGLIA_QUASI = 0.5;
    const radiciDi = (s) => [...parole(s).filter(x => !/\d/.test(x)).map(x => x.slice(0, 6)), ...numeri(s)];
    function radici(q) {
        const op = Array.isArray(q.opzioni) ? q.opzioni : [], e = Number(q.esatta), ris = Number.isInteger(e) && op[e] != null ? String(op[e]) : '';
        return { t: new Set(radiciDi(testo(q.domanda) + ' ' + ris)), r: new Set(radiciDi(ris)) };
    }
    const comuni = (a, b) => { let n = 0; a.forEach(x => { if (b.has(x))
        n++; }); return n; };
    function quasiUguale(a, b) {
        const dati = (s) => [...s].filter(x => x[0] === '#').sort().join(' ');
        if (a.t.size < 3 || b.t.size < 3 || dati(a.t) !== dati(b.t))
            return false;
        if (a.r.size && b.r.size && comuni(a.r, b.r) * 2 < Math.min(a.r.size, b.r.size))
            return false;
        const nr = comuni(a.r, b.r);
        if (a.r.size >= 4 && b.r.size >= 4 && nr / (a.r.size + b.r.size - nr) >= 0.6)
            return true;
        const n = comuni(a.t, b.t);
        if (a.r.size && nr === a.r.size && nr === b.r.size && n >= 0.6 * Math.min(a.t.size, b.t.size))
            return true;
        return n / (a.t.size + b.t.size - n) >= SOGLIA_QUASI;
    }
    const citaz = (q) => (q.citazioni || []).map(c => String(c && (c.t || c) || '').toLowerCase().replace(/[^a-z0-9]+/g, '')).filter(x => x.length > 15);
    const jac = (a, b) => { const A = new Set(a), B = new Set(b), n = comuni(A, B); return n / Math.max(1, A.size + B.size - n); };
    const risDi = (q) => radiciDi(String(q.opzioni?.[Number(q.esatta)] ?? q.risposte?.[0] ?? ''));
    function gemella(a, b) {
        const x = citaz(a), y = citaz(b);
        if (!x.some(u => y.some(v => u.includes(v) || v.includes(u))))
            return false;
        const A = new Set(risDi(a)), B = new Set(risDi(b)), n = comuni(A, B), min = Math.min(A.size, B.size);
        const stessa = (min >= 2 || A.size === B.size) && n / Math.max(1, A.size + B.size - n) >= .5;
        return stessa || (min >= 2 && n === min) || jac(radiciDi(testo(a.domanda)), radiciDi(testo(b.domanda))) >= .55;
    }
    function pagineCitate(q) {
        const out = new Set(), s = [q.fonte, q.sourceRef, q.spiegazione].map(testo).join(' '), re = /(?:^|[^\p{L}])(?:pagin[ae]|page|pag\.?|pp?\.?)[\s:]*(\d+)/giu;
        let m;
        while ((m = re.exec(s)))
            out.add(Number(m[1]));
        return [...out].filter(n => n > 0).sort((a, b) => a - b);
    }
    function allineaFonteLocale(q0, pagine) {
        const citate = new Set(pagineCitate(q0));
        if (pagine.some(p => citate.has(p.n)))
            return q0;
        const esatta = Number(q0.esatta), opzioni = Array.isArray(q0.opzioni) ? q0.opzioni : [];
        const chiavi = new Set(parole([q0.domanda, Number.isInteger(esatta) ? opzioni[esatta] : '', q0.spiegazione].map(String).join(' ')));
        let migliore = null, punti = 0;
        for (const p of pagine) {
            const pp = new Set(parole(p.testo));
            let n = 0;
            chiavi.forEach(k => { if (pp.has(k))
                n++; });
            if (n > punti) {
                punti = n;
                migliore = p;
            }
        }
        if (!migliore || punti < 2)
            return q0;
        const fonte = 'Pagina ' + migliore.n, citazione = '[[Fonte, p. ' + migliore.n + ']]', q = { ...q0, fonte, sourceRef: fonte };
        const sp = testo(q.spiegazione);
        q.spiegazione = sp ? (sp.includes('[[') ? sp.replace(/\[\[[^\]]+\]\]/g, citazione) : sp + ' ' + citazione) : citazione;
        return q;
    }
    function motivi(q, pagine, firme, ids, simili = []) {
        const id = testo(q.id) || '(senza id)', out = [], v = Validatore.valida([q]);
        for (const x of v.bloccanti.get(id) || [])
            out.push('Formato: ' + x);
        for (const p of v.qualita.filter(p => p.sev === 'err' && p.msg !== 'la risposta corretta è marcatamente più lunga dei distrattori'))
            out.push('Didattica: ' + p.msg);
        const f = firma(q), r = radici(q);
        if (!f || firme.has(f) || simili.some(s => quasiUguale(r, s)))
            out.push('Deduplica: domanda uguale o quasi uguale a una già presente');
        if (ids.has(id))
            out.push('Deduplica: ID già presente');
        const cit = pagineCitate(q), disponibili = new Map(pagine.map(p => [p.n, p.testo])), valide = cit.filter(n => disponibili.has(n));
        if (!valide.length)
            out.push('Fonte: manca una pagina presente nel micro-batch');
        else {
            const base = new Set(valide.flatMap(n => parole(disponibili.get(n) || ''))), qpar = new Set(parole([q.domanda, q.spiegazione, ...(Array.isArray(q.opzioni) ? q.opzioni : [])].map(String).join(' ')));
            let comuni = 0;
            qpar.forEach(x => { if (base.has(x))
                comuni++; });
            if (comuni < 2)
                out.push('Fonte: la domanda non ha riscontro testuale sufficiente nelle pagine citate');
        }
        return { motivi: [...new Set(out)], pagine: valide };
    }
    function validaDomande(qs, pagine, esistenti = [], tentativi = 0, riallinea = true) {
        const firme = new Set(esistenti.map(firma).filter(Boolean)), ids = new Set(esistenti.map(q => testo(q.id)).filter(Boolean)), out = [];
        const simili = esistenti.map(radici);
        for (const q0 of qs) {
            const base = { sottoStep: '', categoria: 'prioritaria', tipoItem: '', coppiaGemellaId: '', ...q0 };
            const riparata = (Validatore.ripara([base]).qs[0] || base), q = riallinea ? allineaFonteLocale(riparata, pagine) : riparata;
            const id = testo(q.id) || 'senza-id-' + (out.length + 1), r = motivi(q, pagine, firme, ids, simili);
            const stato = r.motivi.length ? (tentativi >= 3 ? 'da_rivedere' : 'da_correggere') : 'pronta';
            out.push({ id, domanda: q, stato, tentativi, motivi: r.motivi, pagine: r.pagine.length ? r.pagine : pagine.map(p => p.n) });
            firme.add(firma(q));
            ids.add(id);
            simili.push(radici(q));
        }
        return out;
    }
    function rapporto(pronte, revisioni, ora = Date.now()) {
        const tutte = [...pronte, ...revisioni.map(r => r.domanda)].filter(q => q.motore !== 'cervello'), v = Validatore.valida(tutte);
        return { pronte: pronte.length, daCorreggere: revisioni.filter(r => r.stato === 'da_correggere').length,
            daRivedere: revisioni.filter(r => r.stato === 'da_rivedere').length,
            problemiPacchetto: v.insieme.filter(p => !/ha \d+ domande invece di \d+/.test(p.msg)).map(p => p.msg), aggiornatoIl: ora };
    }
    function perStudio(esiti, richiesta) {
        if (!richiesta)
            return esiti;
        return esiti.map(e => e.stato === 'pronta' ? { ...e, domanda: { ...e.domanda, daVerificare: true }, stato: 'da_rivedere', motivi: [...e.motivi,
                'Formato controllato. Verifica fonte, risposta e spiegazione nella revisione scientifica prima di misurare la padronanza.'] } : e);
    }
    function promptCorrezione(rs, pagine) {
        const qs = rs.map(r => r.domanda), v = Validatore.valida(qs), problemi = [...v.qualita.filter(p => p.sev === 'err')];
        for (const r of rs)
            for (const m of r.motivi)
                problemi.push({ sev: 'err', id: r.id, msg: m });
        const base = Validatore.promptCorrezione(qs, problemi), prima = pagine.map(p => '\n--- PAGINA ' + p.n + ' ---\n' + p.testo).join('');
        let w = prima;
        try {
            if (typeof CervelloQuiz !== 'undefined' && pagine.length)
                w = CervelloQuiz.finestra([{ nome: '', id: '', pagine: '', testo: pagine.map(p => '[[Pagina ' + p.n + ']]\n' + p.testo).join('\n\n') }], qs.flatMap(q => Array.isArray(q.citazioni) ? q.citazioni : []), prima);
        }
        catch {
            w = prima;
        }
        const fonte = w === prima ? prima : '\n' + w;
        return [{ role: 'system', content: 'Correggi solo le domande elencate. Restituisci esclusivamente un array JSON di patch con id e soli campi modificati. Non riscrivere domande pronte, non contare e non fare riepiloghi.' },
            { role: 'user', content: base + '\n\nOgni fonte/sourceRef deve essere "Pagina N" e la spiegazione deve citare [[Fonte, p. N]], usando solo le pagine seguenti.' + fonte }];
    }
    function applicaCorrezioni(rs, risposta, pagine, esistenti, riallinea = true) {
        const qs = rs.map(r => r.domanda), v = Validatore.valida(qs), problemi = [...v.qualita.filter(p => p.sev === 'err')];
        for (const r of rs)
            for (const m of r.motivi)
                problemi.push({ sev: 'err', id: r.id, msg: m });
        const piano = DiagnosiQuiz.pianoPatch(qs, problemi), letto = DiagnosiQuiz.leggiPatch(JSON.stringify(risposta)), patch = 'patch' in letto ? letto.patch : [];
        const ap = DiagnosiQuiz.applicaPatch(qs, patch, piano), applicate = ap.qs, idsPatch = new Set(patch.map(p => testo(p.id)).filter(Boolean));
        const out = [], gia = esistenti.slice();
        rs.forEach((r, i) => {
            const tentativi = r.tentativi + 1, e = validaDomande([applicate[i] || r.domanda], pagine, gia, tentativi, riallinea)[0];
            const rifiuto = ap.rifiutate.find(x => x.startsWith(r.id + ':'));
            if ((!idsPatch.has(r.id) || rifiuto) && e.stato !== 'pronta')
                e.motivi = [...new Set([rifiuto ? 'Correzione: ' + rifiuto : 'Correzione: nessuna patch ricevuta per questa domanda', ...e.motivi])];
            e.cronologia = [...(r.cronologia || []), { tentativo: tentativi, motivi: e.motivi.slice(), campi: piano[r.id] || [], esito: e.stato }];
            out.push(e);
            if (e.stato === 'pronta')
                gia.push(e.domanda);
        });
        return out;
    }
    function pacchetto(l) {
        const step0 = testo(l.specifica.step), m = /(\d+(?:\.\d+)*)\s*$/.exec(step0), sotto = m ? m[1] : '';
        if (!sotto)
            throw new Error('indica uno step numerico (per esempio 3.3) prima dell’innesto');
        const materia = testo(l.specifica.materia) || 'Materia';
        const codiceDato = testo(l.specifica.codiceMateria).toUpperCase().replace(/[^A-Z]/g, '');
        const materiaCorso = typeof Studio !== 'undefined' ? Studio.pkStep().flatMap(p => p.materie).find(m => nomeNorm(m.nome) === nomeNorm(materia)) : undefined;
        const codice = codiceDato || (materiaCorso ? materiaCorso.m : typeof materiaPerNome === 'function' ? materiaPerNome(materia) : materia.charAt(0).toUpperCase());
        const micro = testo(l.specifica.microstep) || sotto + '.1';
        const stepId = /[a-z]/i.test(step0) ? step0.toLowerCase().replace(/\s+/g, '-') : materia.toLowerCase().replace(/[^a-z0-9]+/g, '-') + '-' + sotto;
        return { meta: { materia, codiceMateria: codice, stepId, sottoStep: sotto, titolo: testo(l.specifica.argomento) || materia },
            quiz: (l.risultati || []).map(q => ({ ...q, sottoStep: testo(q.sottoStep) || micro })) };
    }
    function domandeProva(l) {
        const sk = 'prova-coda-' + l.id, step = testo(l.specifica.step) || 'coda-' + l.id;
        return (l.risultati || []).map(q => ImportaQuiz.domanda(q, sk, step)).filter((q) => !!q);
    }
    function innesta(l) {
        if (l.account !== CodaQuiz.accountAttuale())
            throw new Error('il lavoro appartiene a un altro account');
        if (l.stato !== 'completato')
            throw new Error('completa prima validazione e correzioni');
        if (!(l.risultati || []).length)
            throw new Error('non ci sono domande pronte da innestare');
        const p = ImportaQuiz.rinumera(pacchetto(l)), t = ImportaQuiz.traduci(p), d = ImportaQuiz.proponi(t), sc = { corso: d.corsi[0].id, piano: d.piani[0].id, data: d.piani[0].data || ymd(oggi()) };
        return ImportaDrive.salva(t, sc, 'coda:' + l.id, { accumula: true, rapporto: Validatore.rapporto(p, { completo: true }) });
    }
    async function innestaUnita(l) {
        const pianoId = testo(l.specifica.pianoId), uid = testo(l.specifica.microstep);
        if (!pianoId || !uid || !['completato', 'in_pausa'].includes(l.stato) || !(l.risultati || []).length)
            return l;
        const id = 'qc-coda-' + l.id.replace(/[^a-z0-9-]/gi, '').slice(-24), step = testo(l.specifica.step) || uid;
        const domande = (l.risultati || []).map(q => ImportaQuiz.domanda(q, id, step)).filter((q) => !!q).map(q => ({ ...q, sk: id }));
        await ArchivioQuiz.pronto();
        const prima = ArchivioQuiz.quiz(id), fonte = testo(l.specifica.fileNome);
        await ArchivioQuiz.salvaQuiz({ ...(prima || {}), id, type: 'qcreato', updatedAt: prima?.updatedAt || 0, titolo: testo(l.specifica.argomento) || uid, argomento: testo(l.specifica.argomento) || uid,
            materia: testo(l.specifica.materia) || 'Studio', cosa: 'coda del piano', pianoId, uid, codaId: l.id, fonti: fonte ? [{ id: testo(l.specifica.fileId) || fonte, nome: fonte,
                    pagine: l.specifica.pagineDa ? String(l.specifica.pagineDa) + '–' + String(l.specifica.pagineA) : '' }] : [], domande, creato: prima?.creato || new Date().toISOString(),
            modelli: [...new Set((l.checkpoint || []).map(c => c.modello).filter(Boolean))], scartate: 0, misure: (l.checkpoint || []).flatMap(c => c.misure || []) });
        if (l.specifica.carte && typeof FineQuiz !== 'undefined')
            carteUnita(pianoId, uid, testo(l.specifica.argomento).split(' · ')[0] || uid, domande);
        return l.innestoId === id ? l : CodaQuiz.segnaInnesto(l.account, l.id, id);
    }
    const mazzoUnita = (pianoId, uid) => mazzoPiano(pianoId, uid);
    function carteUnita(pianoId, uid, titolo, domande) {
        const c = FineQuiz.daPronte(domande);
        if (!c.length || Stato.rec.get('pk-' + pianoId)?.deleted)
            return;
        const id = creaMazzoPiano(pianoId, uid, titolo);
        Carte.riempi(id, c.map(x => ({ f: x.f, r: x.r, tag: 'quiz' })));
    }
    function carteMancanti(L) {
        for (const l of L) {
            const pid = testo(l.specifica.pianoId), uid = testo(l.specifica.microstep), pk = Stato.rec.get('pk-' + pid);
            if (!l.specifica.carte || !l.innestoId || !uid || !pk || pk.deleted || Stato.rec.get(mazzoUnita(pid, uid)) || typeof FineQuiz === 'undefined')
                continue;
            const q = ArchivioQuiz.quiz(l.innestoId);
            if (q && !q.deleted)
                carteUnita(pid, uid, testo(l.specifica.argomento).split(' · ')[0] || uid, q.domande);
        }
    }
    return { firma, gemella, pagineCitate, allineaFonteLocale, validaDomande, perStudio, rapporto, promptCorrezione, applicaCorrezioni, pacchetto, domandeProva, innesta, innestaUnita, carteMancanti, mazzoUnita };
})();

const CodaQuizRunner = (() => {
    const parole = (s) => (String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').match(/[a-z0-9]{3,}/g) || []);
    const compatta = (s) => String(s || '').replace(/\s+/g, ' ').trim();
    const intero = (v, min, max, ripiego) => Math.max(min, Math.min(max, Math.floor(Number(v)) || ripiego));
    function indicazioni(sp) {
        const L = Number(sp.livello);
        return [sp.step, sp.microstep].filter(Boolean).join(' · ') + (L >= 3 ? (sp.step || sp.microstep ? '\n' : '') + 'Il piano porta questa unità al livello L' + Math.min(4, Math.floor(L))
            + ' (applicazione): almeno un terzo delle domande di tipo Applicativo o Problema, cioè un caso, un esempio o un calcolo nuovo da risolvere con le pagine fornite.' : '');
    }
    function specifica(o) {
        return { quantita: intero(o && o.quantita, 1, 200, 30), materia: compatta(o && o.materia || '') || undefined,
            argomento: compatta(o && o.argomento || '') || undefined, step: compatta(o && o.step || '') || undefined,
            microstep: compatta(o && o.microstep || '') || undefined, codiceMateria: compatta(o && o.codiceMateria || '').toUpperCase() || undefined,
            archetipo: compatta(o && o.archetipo || '') || undefined, maxPerBatch: intero(o && o.maxPerBatch, 1, 8, LOTTO_DOMANDE),
            maxCaratteriFonte: intero(o && o.maxCaratteriFonte, 2000, 24000, 12000), categoria: CategoriaQuiz.valida(o && o.categoria || CategoriaQuiz.attuale()), ...(o && o.pianoId ? { pianoId: compatta(o.pianoId).slice(0, 80) } : {}), ...(o && o.carte ? { carte: true } : {}) };
    }
    function pagineTesto(testo, max = 5000) {
        const ps = String(testo || '').replace(/\r/g, '').split(/\n\s*\n/).map(compatta).filter(Boolean), out = [];
        let blocco = '';
        const salva = () => { if (blocco) {
            out.push({ n: out.length + 1, testo: blocco });
            blocco = '';
        } };
        for (const p of ps.length ? ps : [compatta(testo)]) {
            if (p.length > max) {
                salva();
                for (let i = 0; i < p.length; i += max)
                    out.push({ n: out.length + 1, testo: p.slice(i, i + max) });
            }
            else if (!blocco || blocco.length + p.length + 2 <= max)
                blocco += (blocco ? '\n\n' : '') + p;
            else {
                salva();
                blocco = p;
            }
        }
        salva();
        return out;
    }
    async function creaDaTesto(account, testo, o, id) {
        const pulito = String(testo || '').trim();
        if (!pulito)
            throw new Error('incolla del testo prima di creare la coda');
        const sp = specifica(o), versione = 'sha256:' + sha256Hex(pulito), pagine = pagineTesto(pulito);
        return CodaQuiz.aggiungi(account, { tipo: 'testo', id: id || 'testo-' + versione.slice(7, 19), versione }, sp, Date.now(), { pagine, pagineVuote: 0 });
    }
    async function creaPianoDaTesto(account, testo, o, piano, id) {
        const pulito = String(testo || '').trim();
        if (!pulito)
            throw new Error('incolla del testo prima di creare la coda');
        const sp = specifica(o), versione = 'sha256:' + sha256Hex(pulito), pagine = pagineTesto(pulito);
        return CodaQuiz.aggiungiPiano(account, { tipo: 'testo', id: id || 'testo-' + versione.slice(7, 19), versione }, sp, piano, Date.now(), { pagine, pagineVuote: 0 });
    }
    async function creaDaPaginePdf(account, id, versione, pagine, o) {
        const tutte = (pagine || []).map(p => ({ n: Math.max(1, Math.floor(Number(p.n)) || 1), testo: compatta(p.testo) })), leggibili = tutte.filter(p => p.testo);
        if (!leggibili.length)
            throw new Error('Il PDF non contiene testo leggibile. L’OCR non fa parte di questa versione.');
        return CodaQuiz.aggiungi(account, { tipo: 'pdf', id: compatta(id) || 'pdf', versione: compatta(versione) || 'sha256:' + sha256Hex(leggibili.map(p => p.testo).join('\n')) }, specifica(o), Date.now(), { pagine: leggibili, pagineVuote: tutte.length - leggibili.length });
    }
    async function creaPianoDaPaginePdf(account, id, versione, pagine, o, piano) {
        const tutte = (pagine || []).map(p => ({ n: Math.max(1, Math.floor(Number(p.n)) || 1), testo: compatta(p.testo) })), leggibili = tutte.filter(p => p.testo);
        if (!leggibili.length)
            throw new Error('Il PDF non contiene testo leggibile. L’OCR non fa parte di questa versione.');
        return CodaQuiz.aggiungiPiano(account, { tipo: 'pdf', id: compatta(id) || 'pdf', versione: compatta(versione) || 'sha256:' + sha256Hex(leggibili.map(p => p.testo).join('\n')) }, specifica(o), piano, Date.now(), { pagine: leggibili, pagineVuote: tutte.length - leggibili.length });
    }
    async function creaDaLibroPdf(account, documenti, o) {
        const pronto = preparaLibroPdf(documenti);
        return CodaQuiz.aggiungi(account, pronto.sorgente, specifica(o), Date.now(), pronto.input);
    }
    function preparaLibroPdf(documenti) {
        if (!documenti || documenti.length < 2)
            throw new Error('scegli almeno due PDF per creare un libro virtuale');
        const pagine = [], fonti = [];
        let vuote = 0;
        documenti.forEach((d, indice) => {
            const nome = compatta(d.nome || d.id) || 'PDF ' + (indice + 1), id = compatta(d.id) || 'pdf-' + (indice + 1);
            const versione = compatta(d.versione) || 'sha256:' + sha256Hex((d.pagine || []).map(p => p.testo).join('\n'));
            const prima = pagine.length + 1, tutte = d.pagine || [], leggibili = tutte.filter(p => compatta(p.testo));
            leggibili.forEach(p => pagine.push({ n: pagine.length + 1, testo: compatta(p.testo), fileId: id, fileNome: nome,
                paginaFile: Math.max(1, Math.floor(Number(p.n)) || 1) }));
            const nVuote = tutte.length - leggibili.length;
            vuote += nVuote;
            fonti.push({ id, nome, versione, pagine: leggibili.length, pagineVuote: nVuote,
                primaPagina: leggibili.length ? prima : 0, ultimaPagina: leggibili.length ? pagine.length : 0 });
        });
        if (!pagine.length)
            throw new Error('I PDF non contengono testo leggibile. L’OCR non fa parte di questa versione.');
        const impronta = JSON.stringify(fonti.map(f => [f.id, f.versione, f.pagine, f.pagineVuote]));
        const versione = 'sha256:' + sha256Hex(impronta), id = 'libro-' + versione.slice(7, 19);
        return { sorgente: { tipo: 'libro_pdf', id, versione }, input: { pagine, pagineVuote: vuote, fonti } };
    }
    async function creaPianoDaLibroPdf(account, documenti, o, piano) {
        const pronto = preparaLibroPdf(documenti);
        return CodaQuiz.aggiungiPiano(account, pronto.sorgente, specifica(o), piano, Date.now(), pronto.input);
    }
    async function estraiPdf(file, id) {
        if (!file || !/\.pdf$/i.test(file.name || ''))
            throw new Error('scegli un PDF');
        const pagine = [];
        await TestoPdf.con(file, async (doc) => {
            for (let n = 1; n <= doc.numPages; n++)
                pagine.push({ n, testo: await TestoPdf.pagina(doc, n, 'spazi') });
        });
        return { id: id || file.name, nome: file.name, versione: 'sha256:' + sha256Hex(pagine.map(p => p.testo).join('\n')), pagine };
    }
    async function creaPianoDaPdf(account, file, o, piano) {
        const d = await estraiPdf(file);
        return creaPianoDaPaginePdf(account, d.id, d.versione, d.pagine, o, piano);
    }
    async function creaPianoDaPdfs(account, files, o, piano) {
        if (!files || files.length < 2)
            throw new Error('scegli almeno due PDF per creare un libro virtuale');
        const documenti = [];
        for (const file of files)
            documenti.push(await estraiPdf(file));
        return creaPianoDaLibroPdf(account, documenti, o, piano);
    }
    async function documentoDaFonte(v) {
        const nome = v.pdf.nome.replace(/\.pdf$/i, '') + '.pdf';
        let b;
        try {
            b = await v.scarica();
        }
        catch (e) {
            await caricaFontiDrive();
            const pagine = (await FontiStudioDrive.alPosto(v.pdf, e)).map((t, i) => ({ n: i + 1, testo: TestoPdf.spaziDaEol(t) }));
            return { id: v.id, nome, versione: 'sha256:' + sha256Hex(pagine.map(x => x.testo).join('\n')), pagine };
        }
        return estraiPdf(new File([b], nome, { type: 'application/pdf' }), v.id);
    }
    async function creaPianoDaFileConId(account, voci, o, piano) {
        if (!voci || !voci.length)
            throw new Error('nessun PDF delle fonti del piano');
        const documenti = [];
        for (const v of voci)
            documenti.push(await documentoDaFonte(v));
        return documenti.length > 1 ? creaPianoDaLibroPdf(account, documenti, o, piano)
            : creaPianoDaPaginePdf(account, documenti[0].id, documenti[0].versione, documenti[0].pagine, o, piano);
    }
    const REGOLE_CERVELLO = 3000;
    const NUMERI_FRASI = 1.08;
    const maxOutPer = (n) => Math.min(4096, Math.max(900, n * IA.TOK_DOMANDA));
    function limiteDaMessaggi(l, messaggi, budgetCaratteri) {
        const configurato = intero(l.specifica.maxCaratteriFonte, 2000, 24000, FONTE_LOTTO);
        const istruzioni = messaggi.reduce((tot, m) => tot + m.content.length, 0) + 80;
        const budget = budgetCaratteri == null ? configurato + istruzioni : budgetCaratteri;
        return Math.max(0, Math.min(configurato, budget - istruzioni));
    }
    const limiteFonte = (l, n, budgetCaratteri) => limiteDaMessaggi(l, prompt(l, n, []), budgetCaratteri);
    const limiteCorrezione = (l, revisioni, budgetCaratteri) => limiteDaMessaggi(l, CodaQuizQualita.promptCorrezione(revisioni, []), budgetCaratteri);
    function ritagliaPagine(pagine, batch, max) {
        if (max <= 0)
            return [];
        const finestra = (p) => {
            if (p.testo.length <= max)
                return p;
            const blocchi = Math.ceil(p.testo.length / max), da = (batch % blocchi) * max;
            return { ...p, testo: p.testo.slice(da, da + max).trim() };
        };
        const out = [];
        let caratteri = 0;
        for (const originale of pagine) {
            const p = finestra(originale);
            if (out.length && caratteri + p.testo.length > max)
                continue;
            out.push(p);
            caratteri += p.testo.length;
            if (caratteri >= max)
                break;
        }
        return out;
    }
    function confini(pagine, argomento) {
        const tit = String(argomento || '').split(' · ')[0], m = /^\s*(\d{1,3})((?:\.\d{1,2})+)\s+(\S+)/.exec(tit);
        if (!m || !pagine.length)
            return pagine;
        const proprio = m[1] + m[2], cap = +m[1], prof = m[2].split('.').length - 1, prima = m[3].replace(/[^\p{L}\p{N}]/gu, '');
        const RIMANDO = /(?:^|[^\p{L}])(?:fig(?:ure|ura)?|tab(?:le|ella)?|eq(?:uation|uazione)?|esempio|example|problema?|exercise|esercizio|capitolo|chapter|sezione|section|par(?:agrafo)?|vedi|see|cfr|box|riquadro|scheda|approfondimento|focus)\.?[\s*_]*$/iu, SIGLA = /(?:^|[^\p{L}])\p{Lu}{1,4}[\s*_]*$/u;
        const sezioni = (t) => [...t.matchAll(new RegExp('(?<![\\d.,])(\\d{1,3})((?:\\.(?:[1-9]|[12]\\d|30)){' + prof + '})(?![\\d.,])\\.?[\\s*_#]+(\\p{Lu}\\p{L}+)', 'gu'))]
            .filter(x => (y => !RIMANDO.test(y) && !SIGLA.test(y))(t.slice(Math.max(0, x.index - 16), x.index)) && (+x[1] === cap || +x[1] === cap + 1));
        const dopo = (x) => { const u = (x[1] + x[2]).split('.').map(Number), v = proprio.split('.').map(Number); const i = u.findIndex((n, k) => n !== v[k]); return i >= 0 && u[i] > v[i]; };
        const altra = (t, da, visto) => sezioni(t.slice(da)).find(x => x[1] + x[2] !== proprio && (visto || dopo(x)));
        const t0 = pagine[0].testo, inizio = sezioni(t0).find(x => x[1] + x[2] === proprio && x[3].toLowerCase() === prima.toLowerCase()
            && !((y => y && y.index < 120)(altra(t0, x.index + x[0].length, true))));
        const out = [];
        for (const [i, p] of pagine.entries()) {
            const da = i === 0 && inizio ? inizio.index : 0, cerca = i === 0 && inizio ? da + inizio[0].length : 0;
            const fine = altra(p.testo, cerca, !!inizio), testo = p.testo.slice(da, fine ? cerca + fine.index : p.testo.length).trim();
            if (testo)
                out.push(testo === p.testo ? p : { ...p, testo });
            if (fine)
                break;
        }
        return out.reduce((n, p) => n + p.testo.length, 0) >= 400 ? out : pagine;
    }
    const ART = new Set('il lo la i gli le un uno una del dello della dei degli delle al allo alla ai agli alle dal dalla dai dalle nel nello nella nei negli nelle sul sulla sui sulle the an'.split(' '));
    const PREP = new Set('di da in con su per tra fra of to on at by for with from into'.split(' ')), CONG = new Set('e ed o che ma and or but that'.split(' '));
    const ATTACCO = new Set('di da del dello della dei degli delle la le lo gli per con the of'.split(' ')), PREP_EN = new Set('in to on by for from with into at'.split(' '));
    const COPPIE_OK = new Set(['il che', 'al di', 'del di', 'of in', 'per di', 'i e', 'i o']);
    const SEMPLICE = new Set('di da in su'.split(' ')), DET = new Set('il lo la gli le'.split(' ')), ATONO = new Set('si ci vi ne mi ti'.split(' '));
    const funz = (w) => ART.has(w) || PREP.has(w) || CONG.has(w);
    function rimescolato(pagine) {
        const voc = new Map();
        for (const p of pagine)
            for (const w of p.testo.match(/[\p{L}’']+/gu) || [])
                voc.set(w, (voc.get(w) || 0) + 1);
        const segni = (tok) => {
            const out = [];
            for (let k = 1; k < tok.length; k++) {
                const a = tok[k - 1].toLowerCase(), b = tok[k].toLowerCase();
                if (COPPIE_OK.has(a + ' ' + b))
                    continue;
                if ((ART.has(a) && (ART.has(b) || PREP.has(b) || CONG.has(b) || ATONO.has(b))) || (SEMPLICE.has(a) && DET.has(b)) || (PREP.has(a) && PREP.has(b) && !(PREP_EN.has(b) && (PREP_EN.has(a) || a === 'of'))))
                    out.push([k - 1, k]);
            }
            tok.forEach((t, k) => {
                const g = t.slice(1);
                if (/^\p{L}/u.test(t) && g === g.toLowerCase() && !funz(t.toLowerCase())
                    && ((t.length >= 3 && /^[bcdfghjklmnpqrstvwxz]/i.test(t) && ATTACCO.has(g)) || (t.length >= 5 && voc.get(t) === 1 && (voc.get(g) || 0) >= 1)))
                    out.push([k, k]);
            });
            return out;
        };
        return pagine.map(p => {
            const m = [...p.testo.matchAll(/[\p{L}’']+|[^\s\p{L}’']+/gu)], sig = segni(m.map(x => x[0])), W = 30, P = 15;
            const nella = (i) => sig.filter(([a]) => a >= i * P && a < i * P + W), fin = [];
            for (let k = 0; k + W <= Math.max(W, m.length); k += P)
                fin.push(nella(fin.length).length);
            const via = fin.map(s => s >= 3);
            for (let cambia = true; cambia;) {
                cambia = false;
                fin.forEach((s, i) => { if (!via[i] && s >= 2 && (via[i - 1] || via[i + 1])) {
                    via[i] = true;
                    cambia = true;
                } });
            }
            if (!via.some(Boolean))
                return p;
            const tagli = [];
            via.forEach((v, i) => {
                const d = v ? nella(i) : [];
                if (!d.length)
                    return;
                const a = Math.min(...d.map(x => x[0])), b = Math.max(...d.map(x => x[1])), u = tagli[tagli.length - 1];
                if (u && a <= u[1] + 1)
                    u[1] = Math.max(u[1], b);
                else
                    tagli.push([a, b]);
            });
            for (const t of tagli)
                for (let cambia = true; cambia;) {
                    cambia = false;
                    for (const [a, b] of sig) {
                        if (a < t[0] && b >= t[0] - 15) {
                            t[0] = a;
                            cambia = true;
                        }
                        if (b > t[1] && a <= t[1] + 15) {
                            t[1] = b;
                            cambia = true;
                        }
                    }
                }
            let testo = '', da = 0;
            for (const [a, b] of tagli) {
                testo += p.testo.slice(da, m[a].index) + ' ';
                da = m[b].index + m[b][0].length;
            }
            testo = (testo + p.testo.slice(da)).replace(/\s+/g, ' ').trim();
            return { ...p, testo };
        }).filter(p => p.testo);
    }
    function pagineDelLavoro(l) {
        const tutte = (l.input && l.input.pagine) || [], s = l.specifica;
        const da = Math.floor(Number(s.pagineDa)) || 0, a = Math.floor(Number(s.pagineA)) || 0;
        if (da < 1 || a < da)
            return tutte;
        const f = String(s.fileId || ''), nome = String(s.fileNome || ''), libro = !!(l.input && (l.input.fonti || []).length);
        if (!libro && f && l.sorgente.id !== f && l.sorgente.id !== nome)
            return tutte;
        const dentro = tutte.filter(p => {
            const num = libro ? (p.paginaFile || p.n) : p.n;
            const stesso = !libro || (!f && !nome) || p.fileId === f || (!!nome && p.fileNome === nome);
            return stesso && num >= da && num <= a;
        });
        return dentro.length ? confini(dentro, String(s.argomento || '')) : tutte;
    }
    function pezzi(t, m) {
        const out = [];
        let i = 0;
        while (i < t.length) {
            if (t.length - i <= m) {
                out.push(t.slice(i).trim());
                break;
            }
            const w = t.slice(i, i + m);
            let k = -1;
            for (const x of w.matchAll(/[.!?…](?=["»”’)]?\s)/g))
                if (x.index >= m / 2)
                    k = x.index + 1;
            if (k < 0) {
                const s = w.lastIndexOf(' ');
                k = s >= m / 2 ? s : m;
            }
            out.push(t.slice(i, i + k).trim());
            i += k;
        }
        return out.filter(Boolean);
    }
    const QUOTA_LOTTO = 4000;
    function selezionaPagine(l, batch, n = grandezzaBatch(l), budgetCaratteri) {
        const input = l.input, max = limiteFonte(l, n, budgetCaratteri);
        if (!input)
            return [];
        const chiavi = [...new Set(parole(String(l.specifica.materia || '') + ' ' + String(l.specifica.argomento || '')))];
        const righe = rimescolato(pagineDelLavoro(l)).map(p => ({ p, punti: chiavi.reduce((n, k) => n + (parole(p.testo).includes(k) ? 1 : 0), 0) }))
            .sort((a, b) => b.punti - a.punti || a.p.n - b.p.n);
        if (!righe.length)
            return [];
        if (max <= 0)
            return [];
        const tot = righe.reduce((t, r) => t + r.p.testo.length, 0), parti = Math.max(1, Math.ceil(Number(l.specifica.quantita || 0) / Math.max(1, n)));
        const m = Math.min(max, Math.max(QUOTA_LOTTO, Math.ceil(tot / parti)));
        const blocchi = righe.flatMap(r => r.p.testo.length <= m ? [r.p] : pezzi(r.p.testo, m).map(testo => ({ ...r.p, testo })));
        let da = 0;
        for (let k = 0; k < batch; k++)
            da = finestra(blocchi, da, m).cursore;
        return finestra(blocchi, da, m).scelti.sort((a, b) => a.n - b.n);
    }
    function finestra(blocchi, da, max, extra = () => 0) {
        const scelti = [];
        let tot = 0, i = blocchi.length ? da % blocchi.length : 0;
        while (scelti.length < blocchi.length) {
            const b = blocchi[i], l = b.testo.length + extra(b);
            if (scelti.length && tot + l > max)
                break;
            scelti.push(b);
            tot += l;
            i = (i + 1) % blocchi.length;
        }
        return { scelti, cursore: i };
    }
    const LOTTO = { min: 2, utiliPerSalire: 2, coda: 3 };
    function lottoAdattivo(l) {
        const base = intero(l.specifica.maxPerBatch, 1, 8, LOTTO_DOMANDE);
        let n = base, utili = 0;
        for (const c of (l.checkpoint || []).slice(l.giroDa || 0)) {
            if (!(c.richieste > 0))
                continue;
            if (!c.ottenute) {
                n = Math.max(Math.min(n, LOTTO.min), Math.floor(n / 2));
                utili = 0;
            }
            else if (++utili >= LOTTO.utiliPerSalire) {
                n = Math.min(base, n + 1);
                utili = 0;
            }
        }
        return n;
    }
    function grandezzaBatch(l) {
        const fatti = (l.risultati || []).length + (l.revisioni || []).filter(r => r.domanda.motore !== 'cervello' || r.domanda.daVerificare).length, totale = intero(l.specifica.quantita, 1, 200, 30);
        const manca = totale - fatti, lotto = lottoAdattivo(l);
        return manca <= 0 ? 0 : Math.min(lotto, Math.max(manca, LOTTO.coda));
    }
    function prompt(l, n, pagine) {
        const fonte = pagine.map(p => '\n--- PAGINA ' + p.n + (p.fileNome ? ' · ' + p.fileNome + ' · pagina originale ' + p.paginaFile : '') + ' ---\n' + p.testo).join('');
        const target = [l.specifica.materia, l.specifica.argomento].filter(Boolean).join(' · ') || 'contenuto fornito';
        const regole = 'Genera quiz usando solo la fonte. ' + REGOLA_ARGOMENTO + ' Rispondi con un solo oggetto JSON {"formato":"quiz-v4","quiz":[...]}. ' +
            'Ogni domanda deve avere tipo "mcq", livello 1..4, domanda, 4 opzioni con la corretta in posizione 0, spiegazione con citazione [[Fonte, p. N]], ' +
            '3 spiegazioneDistrattori di almeno 30 caratteri, 3 distractorTypes, erroreTipico e fonte "Pagina N". Non scrivere id, esatta, markdown o testo fuori dal JSON.';
        return [
            { role: 'system', content: regole },
            { role: 'user', content: 'TARGET: ' + target + '\nCrea esattamente ' + n + ' domande nuove, autonome e non ripetitive.'
                    + (l.specifica.studioVerifica ? '\nNon ripetere queste domande già presenti: ' + JSON.stringify(l.specifica.domandeEsistenti || []) : '') + fonte },
        ];
    }
    function adattaPagineAlBudget(pagine, budgetCaratteri, creaMessaggi) {
        if (budgetCaratteri == null)
            return pagine;
        const out = pagine.map(p => ({ ...p }));
        const lunghezza = () => creaMessaggi(out).reduce((tot, m) => tot + m.content.length, 0);
        while (out.length) {
            const eccedenza = lunghezza() - budgetCaratteri;
            if (eccedenza <= 0)
                break;
            const ultima = out[out.length - 1];
            if (ultima.testo.length <= eccedenza + 80)
                out.pop();
            else
                ultima.testo = ultima.testo.slice(0, Math.max(0, ultima.testo.length - eccedenza - 16)).trim();
        }
        return out;
    }
    function domandeDa(risposta, l, n) {
        const lettura = Contratto.leggi(JSON.stringify(risposta)), fatti = (l.risultati || []).length + (l.revisioni || []).length;
        const qs = Contratto.aQuiz(lettura, { step: String(l.specifica.step || l.id.slice(3, 11)), scheda: 1, da: fatti + 1,
            sottoStep: l.specifica.microstep ? String(l.specifica.microstep) : undefined });
        if (!qs.length)
            throw new Error(lettura.errori[0] || 'la risposta AI non contiene domande leggibili');
        return qs.slice(0, n);
    }
    const ritardo = (errore, tentativi) => /429|limite|quota|pausa/i.test(errore) ? 65e3 : Math.min(15 * 60e3, 30e3 * Math.pow(2, Math.min(5, tentativi)));
    const daRivedere = new Map();
    const passiInVolo = new Map();
    async function avanza(account, proprietario = CodaQuiz.proprietarioTab(), d = {}) {
        let chiaveLotto = '';
        const ora = d.ora || (() => Date.now()), t0 = ora(), chiaveVolo = account + '|' + proprietario;
        if (!await CodaQuiz.acquisisciLease(account, proprietario, t0, 120000))
            return { esito: 'occupato' };
        passiInVolo.set(chiaveVolo, (passiInVolo.get(chiaveVolo) || 0) + 1);
        let l = null;
        CodaQuiz.sveglia('lotto');
        try {
            l = await CodaQuiz.prossimo(account, proprietario, t0, d.soloLavori);
            if (!l)
                return { esito: 'vuoto' };
            if (l.sorgente.tipo === 'qcreato') {
                const r = ArchivioQuiz.quiz(l.sorgente.id);
                if (!r || r.deleted) {
                    await CodaQuiz.annulla(account, l.id, ora());
                    return { esito: 'vuoto' };
                }
                if (r.ripresa) {
                    await CodaQuiz.segnaRichiesta(account, l.id);
                    await CreaQuiz.lotto(r, d.passo || (() => undefined));
                }
                const fatto = !Stato.prendi(r.id)?.ripresa, salvato = await CodaQuiz.passoEsterno(account, l.id, fatto, ora());
                return { esito: fatto ? 'completato' : 'checkpoint', lavoro: salvato };
            }
            let n = Math.max(1, grandezzaBatch(l) >> CodaQuiz.guasti(l));
            const totale = intero(l.specifica.quantita, 1, 200, 30), batch = (l.checkpoint || []).length;
            const pendenti = (l.revisioni || []).filter(x => x.stato === 'da_correggere').slice(0, 1);
            let maxOut = maxOutPer(pendenti.length || n), piano = null;
            if (d.chiama)
                piano = { caratteri: IA.budgetCaratteriPrudente(maxOut, 'groq') };
            else {
                const archetipo = l.specifica.archetipo ? String(l.specifica.archetipo) : undefined, minimo = pendenti.length ? 1 : n;
                for (let candidato = minimo; candidato >= 1; candidato--) {
                    const uscita = maxOutPer(pendenti.length || candidato), p = await IA.pianificaBudgetCaratteri('genera', uscita, { archetipo });
                    if (p) {
                        n = pendenti.length ? n : candidato;
                        maxOut = uscita;
                        piano = p;
                        break;
                    }
                }
                if (!piano)
                    throw IA.soloBloccati() ? IA.erroreBlocco() : new Error('Nessun provider disponibile ha budget sufficiente per una domanda: controlla chiavi e quota oppure aggiungi Gemini.');
                if (!pendenti.length) {
                    const istruzioni = prompt(l, n, []).reduce((t, m) => t + m.content.length, 0) + 80 + REGOLE_CERVELLO, comune = await IA.budgetComune('genera', maxOut, istruzioni + 2000);
                    if (comune !== null)
                        piano = { ...piano, caratteri: Math.min(piano.caratteri, comune) };
                }
            }
            const numeri = new Set(pendenti.flatMap(x => x.pagine));
            let pagine = pendenti.length && l.input
                ? ritagliaPagine(l.input.pagine.filter(p => numeri.has(p.n)), batch, limiteCorrezione(l, pendenti, piano?.caratteri)) : selezionaPagine(l, batch, n, piano ? Math.max(2000, Math.floor((piano.caratteri - REGOLE_CERVELLO) / NUMERI_FRASI)) : undefined);
            pagine = adattaPagineAlBudget(pagine, piano?.caratteri, ps => pendenti.length
                ? CodaQuizQualita.promptCorrezione(pendenti, ps) : [...prompt(l, n, ps), { role: 'system', content: ' '.repeat(REGOLE_CERVELLO) }]);
            if (!pendenti.length && (!n || !pagine.length))
                throw new Error('la sorgente non contiene testo utilizzabile');
            const pronto = await CodaQuiz.segnaRichiesta(account, l.id);
            if (!pronto.richiestaInCorso)
                return { esito: 'vuoto', lavoro: pronto };
            if (pendenti.length) {
                await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined');
                const chiama = d.chiama || ((m, o) => IA.chiedi(m, 'genera', o)), opzioni = { maxOut, tronca: false, prudente: true,
                    archetipo: l.specifica.archetipo ? String(l.specifica.archetipo) : undefined };
                const battito = setInterval(() => { CodaQuiz.rinnovaLease(account, proprietario, Date.now(), 120000).catch(e => console.warn('CodaQuizRunner: rinnovo lease fallito', e)); }, 30000);
                let r;
                try {
                    r = await chiama(CodaQuizQualita.promptCorrezione(pendenti, pagine), opzioni);
                }
                finally {
                    clearInterval(battito);
                }
                const esiti = CodaQuizQualita.perStudio(CodaQuizQualita.applicaCorrezioni(pendenti, r.j, pagine, l.risultati || [], !l.specifica.studioVerifica), !!l.specifica.studioVerifica);
                const tentativo = Math.max(...esiti.map(e => e.tentativi));
                const salvato = await CodaQuiz.salvaCorrezioni(account, l.id, { id: 'fix-' + pendenti.map(x => x.id).join('-') + '-' + tentativo,
                    da: 0, richieste: pendenti.length, ottenute: esiti.filter(e => e.stato === 'pronta').length, provider: r.prov, modello: r.modello, salvatoIl: ora() }, esiti, totale, ora());
                return { esito: salvato.stato === 'completato' ? 'completato' : 'checkpoint', lavoro: salvato };
            }
            await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined');
            const sp = l.specifica, archetipo = sp.archetipo ? String(sp.archetipo) : undefined, lid = l.id;
            const gia = [...(l.risultati || []), ...(l.revisioni || []).map(x => x.domanda), ...(l.revisioniStoriche || []).map(x => x.domanda)].map(q => String(q.domanda || '')).concat((l.checkpoint || []).flatMap(x => x.cantiere || [])).filter(Boolean);
            chiaveLotto = n + '|' + pagine.map(p => p.n + ':' + p.testo.length).join(',');
            const tenute = daRivedere.get(lid);
            daRivedere.delete(lid);
            const riprendi = tenute && tenute.chiave === chiaveLotto && ora() - tenute.t < 6 * 36e5 ? { candidate: tenute.candidate, modelli: tenute.modelli } : undefined;
            const battito = setInterval(() => { CodaQuiz.rinnovaLease(account, proprietario, Date.now(), 120000).catch(e => console.warn('CodaQuizRunner: rinnovo lease fallito', e)); }, 30000);
            let g;
            try {
                g = await CervelloQuiz.daPagine({ materia: String(sp.materia || 'Studio'), argomento: String(sp.argomento || sp.materia || 'contenuto fornito'), extra: indicazioni(sp), categoria: sp.categoria,
                    nome: String(sp.fileNome || l.sorgente.id), id: String(sp.fileId || l.sorgente.id), n, gia, pagine, unita: pagineDelLavoro(l), maxOut, budgetPrompt: piano?.caratteri, riprendi,
                    chiama: d.chiama ? (m, fase, o) => d.chiama(m, { ...o, archetipo, fase }) : undefined }, d.passo || (() => undefined));
            }
            finally {
                clearInterval(battito);
            }
            const fatti = (l.risultati || []).length, micro = sp.microstep ? String(sp.microstep) : undefined;
            const aRisultato = (x, i) => ({ id: 'cv-' + lid.slice(-8) + '-' + (batch + 1) + '-' + (i + 1), motore: 'cervello', tipo: x.t === 'fill' ? 'completamento' : 'mcq', livello: x.lv,
                domanda: String(x.q).trim(), opzioni: x.t === 'mcq' ? x.o.map((v) => String(v).trim()) : undefined, esatta: x.t === 'mcq' ? 0 : undefined,
                risposte: x.t === 'fill' ? (x.a || []).map(String) : undefined, show: x.show, passi: (x.e || []).map(String), spiegazione: (x.e || []).map(String).join('\n'),
                spiegazioneDistrattori: (x.ew || []).map(String), citazioni: x.cit, fonte: String(x.cit?.[0]?.f || x.r || ''), applicazione: x.applicazione, sottoStep: micro, categoria: x.cat === 'R' ? 'raffinamento' : 'prioritaria', prov: x._da });
            const nuove = [], mot = g.misure.filter(m => m.fase === 'esito').pop()?.motivi;
            for (const q of g.pronte.map(aRisultato))
                if ((l.risultati || []).concat(nuove).some(y => CodaQuizQualita.gemella(q, y))) {
                    if (mot)
                        mot.doppione = (mot.doppione || 0) + 1;
                }
                else
                    nuove.push(q);
            const salvato = await CodaQuiz.salvaCervello(account, l.id, { id: 'cv-' + (batch + 1) + '-' + n + '-r' + (l.rigenerazioni || 0), da: fatti + 1, richieste: n, ottenute: nuove.length,
                provider: g.provider.join(' + '), modello: g.modelli.join(' + '), salvatoIl: ora(), misure: g.misure, cantiere: g.cantiere }, nuove, g.sospese.map(([x, m], i) => ({ domanda: aRisultato(x, g.pronte.length + i), motivo: m })), totale, ora());
            if (salvato.stato === 'in_pausa' || salvato.stato === 'annullato')
                return { esito: 'vuoto', lavoro: salvato.stato === 'in_pausa' ? await CodaQuizQualita.innestaUnita(salvato) : salvato };
            if (salvato.stato === 'completato')
                return { esito: 'completato', lavoro: await CodaQuizQualita.innestaUnita(salvato) };
            return { esito: 'checkpoint', lavoro: salvato };
        }
        catch (e) {
            const x = e, riprovaIl = Number(x && x.riprovaIl) || 0;
            const msg = String(e instanceof Error ? e.message : e), quando = riprovaIl > ora() ? riprovaIl : ora() + ritardo(msg, l ? l.tentativi : 0);
            if (!l)
                throw e;
            {
                const dr = e?.daRivedere;
                if (dr && chiaveLotto && dr.candidate.length)
                    daRivedere.set(l.id, { chiave: chiaveLotto, t: ora(), ...dr });
            }
            if (/troppo lungo|supera il limite/i.test(msg) || e?.bloccoRete) {
                const salvato = await CodaQuiz.fermaIncerto(account, l.id, msg, ora());
                return { esito: 'vuoto', lavoro: salvato, errore: msg };
            }
            const salvato = await CodaQuiz.rimanda(account, l.id, msg, quando, ora(), /illeggibil|troncat|vuota|malformat/i.test(msg));
            return salvato.stato === 'in_coda' ? { esito: 'rimandato', lavoro: salvato, prossimoTentativoIl: quando, errore: msg, transitorio: !!(x && x.transitorio) }
                : { esito: 'vuoto', lavoro: salvato };
        }
        finally {
            const resta = (passiInVolo.get(chiaveVolo) || 1) - 1;
            if (resta)
                passiInVolo.set(chiaveVolo, resta);
            else {
                passiInVolo.delete(chiaveVolo);
                CodaQuiz.sveglia('lotto', false);
                await CodaQuiz.rilasciaLease(account, proprietario).catch(e => console.warn('CodaQuizRunner: rilascio lease fallito', e));
            }
        }
    }
    async function avanzaN(account, proprietario = CodaQuiz.proprietarioTab(), d = {}) {
        const p = d.paralleli ?? (d.chiama ? 1 : IA.paralleli), ora = (d.ora || (() => Date.now()))();
        const dovuti = p > 1 ? (await CodaQuiz.lista(account)).filter(x => (!d.soloLavori || d.soloLavori.includes(x.id)) && x.stato === 'in_coda'
            && (x.prossimoTentativoIl === null || x.prossimoTentativoIl <= ora)).length : 1;
        const k = Math.max(1, Math.min(p, dovuti));
        if (k === 1)
            return CodaQuizRunner.avanza(account, proprietario, d);
        const tutti = await Promise.all(Array.from({ length: k }, (_, i) => new Promise(r => setTimeout(r, i * 400)).then(() => CodaQuizRunner.avanza(account, proprietario, d))
            .catch((e) => ({ esito: 'rimandato', errore: String(e instanceof Error ? e.message : e), transitorio: true }))));
        return { ...sceltoTra(tutti), tutti };
    }
    function sceltoTra(tutti) {
        const primo = (es) => tutti.find(x => x.esito === es);
        return primo('completato') || primo('checkpoint') || tutti.filter(x => x.esito === 'rimandato').sort((a, b) => (a.prossimoTentativoIl || 0) - (b.prossimoTentativoIl || 0))[0]
            || tutti.find(x => x.esito === 'vuoto' && x.lavoro) || primo('vuoto') || primo('occupato') || tutti[0];
    }
    return { specifica, indicazioni, confini, rimescolato, pagineTesto, creaDaTesto, creaPianoDaTesto, creaDaPaginePdf, creaPianoDaPaginePdf, creaDaLibroPdf, creaPianoDaLibroPdf,
        creaPianoDaPdf, creaPianoDaPdfs, creaPianoDaFileConId, documentoDaFonte, selezionaPagine, pagineDelLavoro, grandezzaBatch, lottoAdattivo, LOTTO, finestra, prompt, domandeDa, avanza, avanzaN, sceltoTra };
})();

const CodaQuizUI = (() => {
    const etichettaStato = { in_coda: 'In coda', in_esecuzione: 'In esecuzione', in_pausa: 'In pausa', completato: 'Completato', annullato: 'Annullato' };
    const diCoda = (l) => l.sorgente.tipo !== 'qcreato' && !l.specifica.studioVerifica;
    const pianoVia = (id) => !!id && !!Stato.rec.get('pk-' + id)?.deleted;
    const daFare = (l) => diCoda(l) && !pianoVia(l.specifica.pianoId);
    const dataOra = (n) => n ? new Date(n).toLocaleString('it-IT', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit' }) : '';
    function scarica(l) {
        let j;
        try {
            j = CodaQuizQualita.pacchetto(l);
        }
        catch (_) {
            j = { formato: 'quiz-v2', quiz: l.risultati || [] };
            avviso('Scaricato senza step: per reimportarlo indica lo step del lavoro (per esempio 3.3).', 7000);
        }
        const a = document.createElement('a'), blob = new Blob([JSON.stringify(j, null, 2)], { type: 'application/json' });
        a.href = URL.createObjectURL(blob);
        a.download = 'quiz-generato-' + l.id + '.json';
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    }
    let ultima = {};
    function apri(o = {}) {
        if (pianoVia(o.pianoId))
            o = {};
        ultima = o;
        const account = CodaQuiz.accountAttuale(), materia = campoMateria(materieScelta().map(([, n]) => [n, n]), '', n => { materiaPerNome(n); return n.trim(); }, true);
        const argomento = h('input', { type: 'text', placeholder: 'Argomento', 'aria-label': 'Argomento del quiz' });
        const step = h('input', { type: 'text', placeholder: 'Step (es. 3.3)', 'aria-label': 'Step di destinazione del quiz' });
        const microstep = h('input', { type: 'text', placeholder: 'Microstep, anche più di uno (es. 3.3.1, 3.3.2)', 'aria-label': 'Microstep di destinazione del quiz' });
        const quantita = h('input', { type: 'number', min: '1', max: '200', value: '30', inputmode: 'numeric', 'aria-label': 'Numero di domande' });
        const modalita = h('select', { 'aria-label': 'Modalità quantità quiz' }, h('option', { value: 'auto' }, 'Automatica'), h('option', { value: 'manuale' }, 'Totale manuale'));
        const intensita = h('select', { 'aria-label': 'Intensità quantità quiz' }, h('option', { value: '1' }, 'Leggera'), h('option', { value: '2' }, 'Normale'), h('option', { value: '3' }, 'Intensa'));
        intensita.value = o.intensita || '2';
        const proposta = h('div.centro-nota', { role: 'status', 'aria-live': 'polite', 'data-piano-quantita': '' }, 'Indica uno o più microstep e calcola la proposta.');
        const testo = h('textarea', { rows: '8', placeholder: 'Incolla appunti o testo del libro…', 'aria-label': 'Testo da cui generare il quiz' });
        const pdf = h('input', { type: 'file', accept: 'application/pdf,.pdf', multiple: true, 'aria-label': 'Uno o più PDF testuali da cui generare il quiz' });
        const stato = h('p.piccolo', { role: 'status', 'aria-live': 'polite' }, 'La coda continua anche a foglio chiuso, finché l’app è aperta, e riprende da sola quando la riapri. Non lavora a browser o dispositivo chiusi.');
        const elenco = h('div', { 'data-coda-aperta': '1' }), acFoglio = new AbortController(), quote = QuoteUI.pannello(acFoglio.signal);
        let occupato = false, ripresa = 0, guida = false;
        const aiRiga = h('p.piccolo', { 'data-ai-riga': '' });
        const guidaChiavi = h('details.cq-chiavi', { 'data-guida-chiavi': '', hidden: true }, h('summary', null, '🔑 Serve una chiave AI: come averla in 2 minuti'), h('ol.piccolo', null, h('li', null, 'Apri platform.claude.com e accedi (in «Billing» si ricarica qualche euro: Claude è a pagamento).'), h('li', null, '«API Keys» → «Create Key». Copia la chiave intera (inizia con sk-ant-).'), h('li', null, 'Incollala qui sotto, tocca «Salva» e poi «Prova».')), Spiega.campoClaude(), h('details.chiavi-gratuite', null, h('summary', null, 'Chiavi gratuite (Groq, Gemini) · nascoste per ora'), IA.campoChiave('groq', true), IA.campoChiave('gemini')), h('p.tenue.piccolo', null, 'Le chiavi restano su questo dispositivo. Stato, quote e privacy: Altro › Studio e AI › Spiegazioni AI.'));
        guidaChiavi.addEventListener('click', () => { setTimeout(statoAI, 400); setTimeout(statoAI, 4000); });
        guidaChiavi.addEventListener('toggle', () => { if (guidaChiavi.open && (!navigator.webdriver || window.__aiutiAuto))
            setTimeout(() => conAiuti(() => Aiuti.uno('chiaviai'), true), 500); });
        const giorno = !!(o.unita && o.unita.length), scelte = new Set(o.unita || []), esame = !!o.tutte || giorno;
        const hud = h('section.cq-hud', { 'data-avanzamento': '', hidden: true });
        const avanzate = h('details.cq-avanzate', { 'data-avanzate': '' }, h('summary', null, 'Avanzate: stato dell’AI, coda ed errori'));
        let fase = 0, faseUnita = '', attesaFino = 0, hudVisto = false;
        let ritmo = null;
        const FASI = ['Leggo il libro', 'Scrivo', 'Controllo', ...(o.carte ? ['Flashcard'] : []), 'Pronti'];
        const segnaFase = (txt) => { fase = /Scrivo|Rigenero/.test(txt) ? 1 : /Controll|Revision/.test(txt) ? 2 : fase; };
        const titoloLavoro = (l) => { const id = String(l.specifica.microstep || ''); return unitaPiano.get(id)?.titolo || String(l.specifica.argomento || id || 'unità'); };
        function disegnaHud(lavori) {
            if (!esame)
                return;
            const pid = pianoScelto ? pianoScelto.id : '', ls = lavori.filter(l => pid && l.specifica.pianoId === pid && (!giorno || scelte.has(String(l.specifica.microstep || ''))));
            hud.hidden = !ls.length;
            if (giorno)
                stato.hidden = !hud.hidden && !/^Generazione interrotta/.test(stato.textContent || '');
            if (!ls.length)
                return;
            if (!hudVisto) {
                hudVisto = true;
                avanzate.open = false;
                setTimeout(() => hud.scrollIntoView({ block: 'start' }), 50);
            }
            const q = (l) => Number(l.specifica.quantita) || 0, p = (l) => Math.min(CodaQuiz.valideDi(l.risultati || [], l.revisioni || []), q(l));
            const conLavoro = new Set(ls.map(l => String(l.specifica.microstep || ''))), mancanti = idsMicrostep().filter(id => unitaPiano.has(id) && !conLavoro.has(id));
            const quotaDi = (id) => pianoQuantita?.perMicrostep.find(x => x.id === id)?.quantita || 0;
            const tot = ls.reduce((s, l) => s + q(l), 0) + mancanti.reduce((s, id) => s + quotaDi(id), 0), pronte = ls.reduce((s, l) => s + p(l), 0);
            const attivi = ls.filter(l => l.stato === 'in_coda' || l.stato === 'in_esecuzione'), pausa = ls.filter(l => l.stato === 'in_pausa' || l.stato === 'completato' && CodaQuiz.incompleta(l));
            const finito = !attivi.length, ora = Date.now(), inAttesa = !finito && attesaFino > ora;
            const corrente = ls.find(l => l.stato === 'in_esecuzione') || attivi[0];
            const nomeUnita = faseUnita || (corrente ? titoloLavoro(corrente) : '');
            const fa = finito ? FASI.length - 1 : fase, C = 540.4, quota = tot ? pronte / tot : 0;
            hud.className = 'cq-hud' + (finito && !pausa.length && !mancanti.length ? ' fatto' : '');
            const svg = '<svg class="anello" width="180" height="180" viewBox="0 0 200 200" role="img" aria-label="' + pronte + ' di ' + tot + ' domande pronte">' +
                '<circle class="fondo" cx="100" cy="100" r="86" fill="none" stroke-width="14"/>' +
                '<circle class="pieno" cx="100" cy="100" r="86" fill="none" stroke-width="14" stroke-linecap="round" stroke-dasharray="' + C + '" stroke-dashoffset="' + (C * (1 - quota)).toFixed(1) + '" transform="rotate(-90 100 100)"/>' +
                '<text x="100" y="98" text-anchor="middle" font-size="38" font-weight="700">' + pronte + '</text>' +
                '<text class="sotto" x="100" y="124" text-anchor="middle" font-size="14">di ' + tot + ' pronte</text></svg>';
            const restano = tot - pronte;
            if (finito || inAttesa)
                ritmo = null;
            else if (!ritmo || pronte < ritmo.p)
                ritmo = { t: ora, p: pronte };
            const minuti = CodaQuizUI.stima(ritmo, pronte, restano, ora);
            const msg = finito && mancanti.length ? mancanti.length + ' unità ancora senza quiz · ' + pronte + (pronte === 1 ? ' domanda pronta' : ' domande pronte')
                : finito ? (pausa.length ? 'Fatto: ' + pronte + ' domande pronte · ' + pausa.length + (pausa.length === 1 ? ' unità da completare' : ' unità da completare') : giorno ? 'Pronti: ' + pronte + ' domande' + (o.carte ? ' e ' + nCarte(pid, ls) + ' flashcard' : '') + ' su ' + ls.length + (ls.length === 1 ? ' argomento' : ' argomenti') : 'Pronti: ' + pronte + ' domande su ' + ls.length + ' unità')
                    : inAttesa ? 'In pausa breve' : quota >= 0.85 ? 'Quasi fatto: controllo le ultime ' + restano
                        : (fa === 1 ? 'Sto scrivendo le domande su «' : fa === 2 ? 'Controllo le domande su «' : 'Leggo le pagine di «') + nomeUnita + '»';
            const msg2 = finito && mancanti.length ? 'Le unità con i quiz si studiano già; quelle mancanti usano solo le loro pagine.'
                : finito ? (pausa.length ? 'Le unità da completare hanno «Rigenera» qui sotto; le buone si studiano già.' : 'Ogni domanda pronta ha superato il controllo del revisore sulle pagine ' + (ls.some(l => (l.input?.fonti || []).length) ? 'del libro.' : 'della fonte.'))
                    : inAttesa ? 'L’AI gratuita si ricarica alle ' + dataOra(attesaFino) + ': riprendo da solo.'
                        : (minuti ? 'Circa ' + minuti + (minuti === 1 ? ' minuto' : ' minuti') + ' al ritmo attuale · ' : 'Calcolo il tempo dalle prime domande pronte · ') + 'lascia aperta questa schermata: dopo le pause riprendo da solo.';
            const stUnita = (l) => l.stato === 'completato' && !CodaQuiz.incompleta(l) ? p(l) + '/' + q(l) : l.stato === 'in_pausa' || l.stato === 'completato' ? p(l) + '/' + q(l) + ' · da completare' : l.stato === 'in_esecuzione' ? p(l) + '/' + q(l) : l.stato === 'annullato' ? 'annullata' : 'in attesa';
            const ordine = (l) => ({ in_esecuzione: 0, in_pausa: 1, in_coda: 2, completato: 3, annullato: 4 }[l.stato] ?? 5);
            const righe = [...ls.slice().sort((a, b) => ordine(a) - ordine(b)).map(l => [titoloLavoro(l), stUnita(l)]), ...mancanti.map(id => [unitaPiano.get(id)?.titolo || id, 'senza quiz'])], vista = righe.slice(0, 5);
            hud.textContent = '';
            hud.insertAdjacentHTML('afterbegin', svg);
            hud.append(...[h('p.msg', { role: 'status' }, msg),
                h('p.msg2', null, inAttesa ? h('span.pill', null, 'Pausa breve') : null, msg2),
                h('ol.fasi', { 'aria-label': 'Fasi' }, ...FASI.map((x, i) => h('li' + (i < fa ? '.fatta' : i === fa ? '.ora' : ''), i === fa ? { 'aria-current': 'step' } : null, x))),
                h('ul.unita', null, ...vista.map(([t, n]) => h('li', null, h('span.t', null, t), h('span.n', null, n))), righe.length > vista.length ? h('li.tenue', null, 'e altre ' + (righe.length - vista.length) + ' unità') : null),
                !occupato && !attivi.length && mancanti.length ? h('button.btn', { type: 'button', onclick: () => generaMancanti(mancanti) }, 'Genera le ' + mancanti.length + ' mancanti') : null,
                !occupato && !inAttesa && attivi.length ? h('button.btn', { type: 'button', onclick: () => esegui(attivi[0]) }, 'Riprendi') : null,
                !occupato && !attivi.length && pausa.length ? h('button.btn.neutro', { type: 'button', onclick: async () => { const ora = Date.now(), x = []; for (const l of pausa)
                        x.push(await CodaQuiz.riprendi(account, l.id, ora)); void esegui(x[0]); } }, 'Riprova le unità in pausa') : null,
                finito ? h('button.btn' + (pausa.length || mancanti.length ? '.neutro' : ''), { type: 'button', onclick: () => chiudiFoglio() }, 'Torna al piano') : null].filter(Boolean));
        }
        const nCarte = (pid, ls) => { const m = new Set(ls.map(l => CodaQuizQualita.mazzoUnita(pid, String(l.specifica.microstep || '')))); return Carte.carte().filter(c => !c.deleted && m.has(c.mazzo)).length; };
        function generaMancanti(ids) {
            elencoUnita.querySelectorAll('input[type=checkbox]').forEach(c => { c.checked = ids.includes(c.value); });
            sincronizzaUnita();
            void avvia();
        }
        const statoAI = () => {
            const ps = Object.values(IA.snapshotQuote().provider);
            const pronti = IA.claude || ps.some(x => ['configurato', 'disponibile', 'guardia_85'].includes(x.stato)), quando = ps.map(x => x.ripristinoIl).filter(Boolean);
            const riga = IA.rigaDiagnostica();
            const s = IA.sli();
            guidaChiavi.hidden = pronti || !!quando.length;
            aiRiga.textContent = pronti ? (s.sottoSlo ? '🟡 AI pronta, qualità sotto l’obiettivo del ' + Math.round(100 * IA.SLO_QUALITA) + '%: i fornitori che sbagliano di più passano in riserva' : '🟢 AI pronta') + (riga ? ' · ' + riga : '') : IA.soloBloccati() ? '⛔ ' + IA.erroreBlocco().message : quando.length ? '⏸️ AI in pausa fino alle ' + dataOra(Math.min(...quando)) + ': la coda riprende da sola' : '⚪ Nessuna chiave AI: senza, la coda non parte. Guida qui sotto.';
        };
        statoAI();
        const ascoltaAI = () => { if (aiRiga.isConnected)
            statoAI();
        else if (!occupato)
            window.removeEventListener('imc-ai-diagnostica', ascoltaAI); };
        window.addEventListener('imc-ai-diagnostica', ascoltaAI, { signal: acFoglio.signal });
        let chiudiFoglio = () => { };
        let pianoQuantita = null;
        const idsMicrostep = () => [...new Set(microstep.value.split(/[\s,;]+/).map(x => x.trim()).filter(Boolean))];
        const pianiAI = () => Studio.pkPiani().filter(p => p.origine === 'ai_neuro');
        let unitaPiano = new Map(), pianoScelto = null;
        const sceltaPiano = h('select', { 'aria-label': 'Piano AI da cui prendere i microstep' }, h('option', { value: '' }, 'Microstep scritti a mano'), ...pianiAI().map(p => h('option', { value: p.id }, p.titolo)));
        const libri = libriScelta(), senzaLibro = () => pianoScelto ? 'Le fonti del piano' : 'Nessun libro: testo o PDF qui sotto';
        const libro = campoLibro(libriScelta, '', { vuota: senzaLibro(), etichetta: 'Libro della Biblioteca da cui generare il quiz' });
        libro.hidden = !libri.length;
        const senza = h('details.cq-senza', { open: !libri.length }, h('summary', null, 'Senza libro: incolla il testo o scegli un PDF'), testo, chipFile(pdf, 'Scegli i PDF'));
        libro.addEventListener('change', () => { if (!libro.value && !pianoScelto)
            senza.open = true; });
        const aMano = h('div.chips', null, step, microstep), dalPiano = h('p.piccolo.tenue', { hidden: true }, 'Step e microstep vengono dal piano: scegli le unità qui sopra.');
        const elencoUnita = h('div.coda-unita', { 'data-unita-piano': '' });
        const LIMITE_UNITA = 8;
        function sincronizzaUnita() {
            const scelte = Array.from(elencoUnita.querySelectorAll('input[type=checkbox]:checked')).map(c => c.value);
            microstep.value = scelte.join(', ');
            calcolaProposta();
            if (esame && !hud.hidden)
                void CodaQuiz.lista(account).then(l => disegnaHud(l.filter(diCoda)));
        }
        function mostraPiano(id, tutte = false) {
            pianoScelto = pianiAI().find(p => p.id === id) || null;
            elencoUnita.textContent = '';
            unitaPiano = new Map();
            aMano.hidden = !!pianoScelto;
            dalPiano.hidden = !pianoScelto;
            libro.options[0].textContent = senzaLibro();
            if (!pianoScelto) {
                microstep.value = '';
                calcolaProposta();
                return;
            }
            const fontiPiano = new Set(pianoScelto.vincoliAI.sorgentiDriveIds || []), suo = libriScelta().find(l => l.pdf.some(x => x.id && fontiPiano.has(x.id)));
            libro.value = suo ? suo.id : '';
            const lista = PianificazioneQuiz.daPianoAI(pianoScelto, (v, g) => Studio.dataVoce(v, g, pianoScelto.id));
            unitaPiano = new Map(lista.map(x => [x.micro.id, x]));
            if (!materia.value)
                materia.value = nomeMateria(pianoScelto.vincoliAI.materiaCodice) || pianoScelto.vincoliAI.materiaCodice;
            const oggi = ymd(new Date()), prossime = lista.filter(x => !x.primaData || x.primaData >= oggi).slice(0, LIMITE_UNITA).map(x => x.micro.id);
            const pre = new Set(giorno ? [...scelte] : tutte ? lista.map(x => x.micro.id) : prossime.length ? prossime : lista.slice(0, LIMITE_UNITA).map(x => x.micro.id));
            const data = (d) => d ? d.slice(8, 10) + '/' + d.slice(5, 7) : 'non in calendario';
            elencoUnita.append(h('p.piccolo.tenue', null, lista.length + ' unità nel piano, in ordine di calendario. Ogni unità diventa un lavoro che usa solo le sue pagine.'), h('div.chips', null, h('button.chip', { type: 'button', onclick: () => { elencoUnita.querySelectorAll('input[type=checkbox]').forEach(c => { c.checked = true; }); sincronizzaUnita(); } }, 'Tutte'), h('button.chip', { type: 'button', onclick: () => { elencoUnita.querySelectorAll('input[type=checkbox]').forEach(c => { c.checked = false; }); sincronizzaUnita(); } }, 'Nessuna')), h('div', { style: 'max-height:14em;overflow:auto' }, ...lista.map(x => h('label.piccolo', { style: 'display:block' }, h('input', { type: 'checkbox', value: x.micro.id, checked: pre.has(x.micro.id), onchange: sincronizzaUnita }), ' ' + x.titolo + (x.micro.pagine0 ? ' · ' + pagTesto(x.micro.pagine0[0], x.micro.pagine0[1]) : '') + ' · ' + data(x.primaData)))));
            sincronizzaUnita();
        }
        sceltaPiano.addEventListener('change', () => mostraPiano(sceltaPiano.value));
        function calcolaProposta() {
            const ids = idsMicrostep();
            if (!ids.length) {
                pianoQuantita = null;
                proposta.textContent = 'Indica uno o più microstep per calcolare la copertura.';
                return null;
            }
            pianoQuantita = PianificazioneQuiz.calcola({ modalita: modalita.value === 'manuale' ? 'manuale' : 'auto', totaleManuale: Number(quantita.value), massimoTotale: 200,
                intensita: Number(intensita.value), microstep: ids.map(id => unitaPiano.get(id)?.micro || { id }) });
            const nome = (id) => unitaPiano.get(id)?.titolo || id;
            proposta.textContent = 'Proposta: ' + pianoQuantita.totale + ' domande totali · ' + pianoQuantita.perMicrostep.map(x => nome(x.id) + ': ' + x.quantita).join(' · ') +
                (pianoQuantita.avvisi.length ? ' · ' + pianoQuantita.avvisi.join(' ') : '');
            return pianoQuantita;
        }
        const calcolaBtn = h('button.chip', { type: 'button', 'aria-label': 'Calcola proposta quantità', onclick: calcolaProposta }, 'Calcola proposta');
        const opzioni = () => ({ quantita: Number(quantita.value), materia: materia.value, argomento: argomento.value, step: step.value, microstep: idsMicrostep()[0] || microstep.value, categoria: CategoriaQuiz.attuale(), ...(pianoScelto ? { pianoId: pianoScelto.id } : {}), ...(o.carte ? { carte: true } : {}) });
        const sospesa = (r) => r.domanda.motore === 'cervello' && !r.domanda.daVerificare;
        const GIRI = 3;
        function codaRivedere(l) {
            const coda = (l.revisioni || []).filter(CodaQuiz.bocciata);
            if (!coda.length)
                return null;
            const giri = l.rigenerazioni || 0, sk = 'coda-' + l.id, step = String(l.specifica.step || sk);
            const fatto = (p, msg) => p.then(async (x) => { await CodaQuizQualita.innestaUnita(x); stato.textContent = msg; await disegna(); }, e => { stato.textContent = String(e instanceof Error ? e.message : e); });
            const aMano = (d) => ({ id: 'mano-' + l.id.slice(-8) + '-' + Date.now().toString(36), motore: 'cervello', manuale: true, tipo: d.t === 'fill' ? 'completamento' : 'mcq', livello: d.lv,
                domanda: d.q, opzioni: d.o, esatta: d.o ? 0 : undefined, risposte: d.a, show: d.show, passi: Array.isArray(d.e) ? d.e : [d.e], spiegazione: Array.isArray(d.e) ? d.e.join('\n') : d.e,
                spiegazioneDistrattori: d.ew, citazioni: d.cit, fonte: d.r, sottoStep: l.specifica.microstep });
            if (giri >= GIRI && (!navigator.webdriver || window.__aiutiAuto))
                setTimeout(() => conAiuti(() => Aiuti.uno('codarivedere'), true), 600);
            return h('div.gruppo', { 'data-coda-rivedere': '' }, h('p.piccolo', null, h('b', null, CodaQuiz.valideDi(l.risultati || [], l.revisioni || []) + '/' + (Number(l.specifica.quantita) || 0) + ' fatte bene · ' + coda.length + ' da rigenerare'), giri ? ' · giro ' + giri + (giri >= GIRI ? ': se restano bocciate, la fonte potrebbe non bastare' : '') : ''), h('details', null, h('summary.piccolo', null, 'Perché sono in coda'), ...coda.map(r => h('p.piccolo', null, String(r.domanda.domanda || r.id).slice(0, 140) + ' — ' + r.motivi.join(' · ')))), h('button.btn', { type: 'button', onclick: () => fatto(CodaQuiz.rigeneraCoda(account, l.id).then(x => { void esegui(x); return x; }), 'Rigenero le ' + coda.length + ' domande in coda…') }, 'Rigenera tutte (' + coda.length + ')'), giri < GIRI ? null : h('div', null, h('button.btn', { type: 'button', onclick: async () => {
                    if (await chiedi('Eliminare le ' + coda.length + ' domande in coda?', [{ testo: 'Elimina tutte', valore: 's', pericolo: true }], 'Restano in archivio; il quiz tiene le ' + (l.risultati || []).length + ' pronte.') !== 's')
                        return;
                    let x = l;
                    for (const r of coda)
                        x = await CodaQuiz.chiudiSospesa(account, l.id, r.id);
                    void fatto(Promise.resolve(x), 'Domande in coda eliminate (restano in archivio).');
                } }, 'Elimina tutte (' + coda.length + ')'), h('details.coda-scritte', null, h('summary.piccolo', null, 'Una per una: scrivila tu o eliminala'), ...coda.map(r => h('div.gruppo', null, h('p.piccolo', null, String(r.domanda.domanda || r.id)), h('p.piccolo.tenue', null, 'Dopo ' + GIRI + ' giri: ' + r.motivi.join(' · ')), h('div.chips', null, h('button.chip', { type: 'button', onclick: () => {
                    const d = ImportaQuiz.domanda(r.domanda, sk, step);
                    if (!d) {
                        stato.textContent = 'Domanda non leggibile: eliminala.';
                        return;
                    }
                    Editor.apri(d, sk, nuova => { if (nuova)
                        void fatto(CodaQuiz.chiudiSospesa(account, l.id, r.id, aMano(nuova)), 'Domanda scritta a mano: ora è tra le pronte.'); }, true);
                } }, 'Scrivila tu'), h('button.chip', { type: 'button', onclick: () => fatto(CodaQuiz.chiudiSospesa(account, l.id, r.id), 'Domanda eliminata dalla coda (resta in archivio).') }, 'Elimina')))))));
        }
        function dettagliQualita(l) {
            const q = l.rapportoQualita, revisioni = (l.revisioni || []).filter(r => !sospesa(r));
            if (!q && !revisioni.length)
                return null;
            const problemi = q?.problemiPacchetto || [];
            return h('details', null, h('summary.piccolo', null, 'Dettagli qualità · ' + (q ? q.pronte + ' pronte · ' + q.daCorreggere + ' da correggere · ' + q.daRivedere + ' da rivedere' : revisioni.length + ' da controllare')), problemi.length ? h('div', null, h('p.piccolo', null, h('b', null, 'Controlli del pacchetto')), h('ul.piccolo', null, ...problemi.map(x => h('li', null, x))))
                : h('p.piccolo.tenue', null, 'Nessun problema complessivo rilevato.'), revisioni.length ? h('div', null, h('p.piccolo', null, h('b', null, 'Domande non pronte')), ...revisioni.map(r => h('details', null, h('summary.piccolo', null, (r.stato === 'da_rivedere' ? 'Da rivedere' : 'Da correggere') + ' · ' + String(r.domanda.domanda || r.id).slice(0, 120)), h('p.piccolo.tenue', null, 'Tentativi: ' + r.tentativi + (r.pagine.length ? ' · pagine: ' + r.pagine.join(', ') : '')), h('ul.piccolo', null, ...r.motivi.map(x => h('li', null, x))), r.cronologia?.length ? h('details', null, h('summary.piccolo', null, 'Cronologia'), h('ul.piccolo', null, ...r.cronologia.map(x => h('li', null, 'Tentativo ' + x.tentativo + ' · ' + x.esito + ' · ' + x.campi.join(', '))))) : null, r.stato === 'da_rivedere' ? h('div.chips', null, h('button.chip', { type: 'button', onclick: async () => { await CodaQuiz.riprovaCorrezione(account, l.id, r.id); stato.textContent = 'Correzione riaperta senza rigenerare la domanda; cronologia conservata.'; await disegna(); } }, 'Riprova correzione'), h('button.chip', { type: 'button', onclick: async () => { await CodaQuiz.rigeneraDomanda(account, l.id, r.id); stato.textContent = 'Rigenerazione individuale accodata: la domanda precedente resta nella cronologia e non conta nella copertura.'; await disegna(); } }, 'Rigenera questa domanda')) : null))) : null);
        }
        function prova(l) {
            const lista = CodaQuizQualita.domandeProva(l);
            if (!lista.length) {
                stato.textContent = 'Nessuna domanda pronta da provare.';
                return;
            }
            const materiaQ = String(l.specifica.materia || 'Quiz generato'), micro = String(l.specifica.microstep || l.specifica.step || 'Quiz generato');
            const titolo = String(l.specifica.argomento || materiaQ), sk = 'prova-coda-' + l.id;
            const pk = { tipo: 'step', id: 'prova-coda', step: 0, titolo: '', aggiornato: '', risorse: { libri: {}, quiz: {} }, materie: [] };
            const s = { id: sk, k: 1, n: 1, titolo, tipo: 'P', problemi: false, pagine: '', quizFile: '' };
            chiudiFoglio();
            void QuizApp.apri(pk, materiaQ, micro, s, () => lista, { occh: 'Prova · coda quiz · senza statistiche', titolo, prova: true, chiudi: () => apri() });
        }
        async function pianifica() {
            if (occupato || !guida || !elenco.isConnected)
                return;
            const L = (await CodaQuiz.lista(account)).filter(x => daFare(x) && x.stato === 'in_coda');
            clearTimeout(ripresa);
            CodaQuiz.sveglia('foglio', L.length > 0);
            if (!L.length)
                return;
            const l = L.reduce((a, b) => (a.prossimoTentativoIl || 0) <= (b.prossimoTentativoIl || 0) ? a : b);
            ripresa = window.setTimeout(() => { void esegui(l); }, Math.max(300, (l.prossimoTentativoIl || 0) - Date.now() + 250));
        }
        document.addEventListener('visibilitychange', () => { if (!document.hidden) {
            ritmo = null;
            void pianifica();
        } }, { signal: acFoglio.signal });
        async function esegui(l) {
            if (occupato)
                return;
            occupato = guida = true;
            CodaQuiz.sveglia('foglio');
            let altrove = false;
            try {
                QuoteUI.aggiorna(quote.querySelector('[data-quote-ai]'));
                if (l.stato === 'completato' && !(await CodaQuiz.lista(account)).some(x => daFare(x) && /^in_(coda|esecuzione)$/.test(x.stato))) {
                    stato.textContent = 'Questo lavoro è già completo: puoi scaricare il JSON dalla coda.';
                    return;
                }
                if (l.stato === 'annullato') {
                    stato.textContent = 'Questo lavoro è annullato: eliminalo dalla coda prima di ricrearlo con le stesse opzioni.';
                    return;
                }
                if (l.stato === 'in_pausa') {
                    l = await CodaQuiz.riprendi(account, l.id);
                    QuoteUI.aggiorna(quote.querySelector('[data-quote-ai]'));
                }
                stato.textContent = IA.paralleli > 1 ? 'Generazione in corso con Claude: ' + IA.paralleli + ' lavori insieme al massimo.' : 'Generazione in corso: il router AI gestisce la quota.';
                const finiti = new Set();
                while (elenco.isConnected) {
                    fase = 0;
                    faseUnita = '';
                    attesaFino = 0;
                    const soloLavori = (await CodaQuiz.lista(account)).filter(x => daFare(x) || x.id === l.id).map(x => x.id);
                    const r = await CodaQuizRunner.avanzaN(account, undefined, { soloLavori, ...(esame ? { passo: (x) => { segnaFase(x); void CodaQuiz.lista(account).then(disegnaHud); } } : {}) });
                    await disegna();
                    if (r.esito === 'checkpoint') {
                        const q = r.lavoro?.rapportoQualita;
                        stato.textContent = 'Checkpoint salvato: ' + (q ? q.pronte + ' pronte · ' + q.daCorreggere + ' da correggere · ' + q.daRivedere + ' da rivedere' : (r.lavoro?.risultati || []).length + ' domande') + '. Continuo…';
                        continue;
                    }
                    if (r.esito === 'completato') {
                        const q = r.lavoro?.rapportoQualita, n = (r.lavoro?.risultati || []).length;
                        stato.textContent = n ? 'Completato: ' + n + ' pronte' + (q && q.daRivedere ? ' · ' + q.daRivedere + ' da rivedere' : '') + '. Solo le pronte contano nella copertura.'
                            : 'Nessuna domanda pronta da quest’unità' + (q && q.daRivedere ? ': ' + q.daRivedere + ' da rivedere in «Dettagli qualità» qui sotto.' : ': prova con più pagine o un’altra unità.');
                        if (r.lavoro?.stato === 'completato' && !finiti.has(r.lavoro.id) && finiti.add(r.lavoro.id) && (await CodaQuiz.lista(account)).some(x => daFare(x) && x.id !== r.lavoro?.id && x.stato === 'in_coda'))
                            continue;
                    }
                    else if (r.esito === 'vuoto' && r.lavoro && (r.lavoro.stato === 'in_pausa' || r.lavoro.stato === 'annullato')) {
                        const resta = (await CodaQuiz.lista(account)).filter(x => daFare(x) && x.id !== r.lavoro.id && x.stato === 'in_coda').length;
                        stato.textContent = 'Un’unità è in pausa' + (r.lavoro.ultimoErrore ? ' (' + r.lavoro.ultimoErrore + ')' : '') + (resta ? '. Continuo con le altre ' + resta + '…' : '.');
                        if (resta)
                            continue;
                    }
                    else if (r.esito === 'rimandato') {
                        const attesa = Math.max(1000, (r.prossimoTentativoIl || Date.now() + 65000) - Date.now());
                        attesaFino = Date.now() + attesa;
                        stato.textContent = 'Limite del provider raggiunto. Riprendo da solo alle ' + dataOra(Date.now() + attesa) + '.';
                        clearTimeout(ripresa);
                        const fermo = r.lavoro?.id || l.id;
                        ripresa = window.setTimeout(async () => { if (!elenco.isConnected)
                            return; const x = (await CodaQuiz.lista(account)).find(y => y.id === fermo); if (x)
                            void esegui(x); }, attesa);
                    }
                    else if (r.esito === 'occupato' || !r.lavoro && (await CodaQuiz.lista(account)).some(x => daFare(x) && x.stato === 'in_esecuzione')) {
                        stato.textContent = r.esito === 'occupato' ? 'Un’altra generazione sta usando la coda: riprendo tra pochi secondi.' : 'Finisco le domande già iniziate.';
                        clearTimeout(ripresa);
                        altrove = true;
                        ripresa = window.setTimeout(async () => { if (!elenco.isConnected)
                            return; const x = (await CodaQuiz.lista(account)).find(y => y.id === l.id); if (x)
                            void esegui(x); }, r.esito === 'occupato' ? 5000 : 1500);
                    }
                    break;
                }
            }
            catch (e) {
                stato.textContent = 'Generazione interrotta: ' + String(e instanceof Error ? e.message : e);
            }
            finally {
                occupato = false;
                await disegna();
                if (!altrove)
                    await pianifica();
            }
        }
        async function disegna() {
            const lavori = (await CodaQuiz.lista(account)).filter(diCoda);
            elenco.textContent = '';
            disegnaHud(lavori);
            if (!lavori.length) {
                elenco.appendChild(h('p.piccolo.tenue', null, 'Nessun lavoro in coda su questo account.'));
                return;
            }
            const daRigenerare = lavori.filter(l => (l.stato === 'completato' || l.stato === 'in_pausa') && (l.revisioni || []).some(CodaQuiz.bocciata));
            if (daRigenerare.length > 1) {
                const quante = daRigenerare.reduce((t, l) => t + (l.revisioni || []).filter(CodaQuiz.bocciata).length, 0);
                elenco.appendChild(h('div.gruppo', { 'data-rigenera-unita': '' }, h('button.btn', { type: 'button', onclick: async () => {
                        let primo = null;
                        try {
                            const ora = Date.now();
                            for (const l of daRigenerare) {
                                const x = await CodaQuiz.rigeneraCoda(account, l.id, ora);
                                primo = primo || x;
                            }
                        }
                        catch (e) {
                            stato.textContent = String(e instanceof Error ? e.message : e);
                        }
                        stato.textContent = 'Rigenero ' + quante + ' domande in coda di ' + daRigenerare.length + ' unità…';
                        await disegna();
                        if (primo)
                            void esegui(primo);
                    } }, 'Rigenera tutte le unità (' + quante + ' domande)')));
            }
            for (const l of lavori.slice().reverse()) {
                const n = (l.risultati || []).length, tot = Number(l.specifica.quantita) || 0, q = l.rapportoQualita;
                const fonti = l.input?.fonti || [], origine = fonti.length ? ' · libro virtuale: ' + fonti.length + ' file, ' + l.input.pagine.length + ' pagine' : '';
                const azioni = [];
                const daRigenerareSolo = l.stato === 'in_pausa' && / fatte bene: \d+ da rigenerare$/.test(l.ultimoErrore || '') && (l.revisioni || []).some(CodaQuiz.bocciata);
                if (l.stato === 'in_coda' || l.stato === 'in_pausa' && !daRigenerareSolo)
                    azioni.push(h('button.chip', { type: 'button', onclick: () => esegui(l) }, l.stato === 'in_pausa' ? 'Riprendi' : 'Continua'));
                if (l.stato === 'in_coda' || l.stato === 'in_esecuzione')
                    azioni.push(h('button.chip', { type: 'button', onclick: async () => { await CodaQuiz.pausa(account, l.id); stato.textContent = 'Coda in pausa.'; QuoteUI.aggiorna(quote.querySelector('[data-quote-ai]')); await disegna(); } }, 'Pausa'));
                if (!['completato', 'annullato'].includes(l.stato))
                    azioni.push(h('button.chip', { type: 'button', onclick: async () => { await CodaQuiz.annulla(account, l.id); stato.textContent = 'Lavoro annullato; i checkpoint restano visibili finché non lo elimini.'; await disegna(); } }, 'Annulla'));
                if (n)
                    azioni.push(h('button.chip', { type: 'button', onclick: () => prova(l), 'aria-label': 'Prova ' + n + (n === 1 ? ' domanda pronta' : ' domande pronte') }, '▶ Prova le pronte'));
                if ((l.revisioni || []).some(r => r.domanda.motore !== 'cervello'))
                    azioni.push(h('button.chip', { type: 'button', onclick: async () => {
                            const r = await CodaQuiz.rivalidaLocale(account, l.id);
                            const q = r.rapportoQualita;
                            stato.textContent = 'Rivalidazione locale completata senza usare crediti: ' + (r.risultati || []).length + ' pronte' + (q ? ' · ' + q.daCorreggere + ' da correggere · ' + q.daRivedere + ' da rivedere.' : '.');
                            await disegna();
                        } }, 'Rivalida gratis'));
                if (l.stato === 'completato')
                    azioni.push(h('button.chip', { type: 'button', onclick: () => scarica(l) }, 'Scarica JSON'));
                if (l.stato === 'completato' && !l.innestoId && n && !l.specifica.pianoId)
                    azioni.push(h('button.chip', { type: 'button', onclick: async () => {
                            try {
                                const inn = CodaQuizQualita.innesta(l);
                                await CodaQuiz.segnaInnesto(account, l.id, inn.id);
                                stato.textContent = 'Quiz innestato in modo idempotente nel corso e nel piano: ' + Studio.sigla(inn.k) + '.';
                                await disegna();
                            }
                            catch (e) {
                                stato.textContent = String(e instanceof Error ? e.message : e);
                            }
                        } }, 'Innestalo nel piano'));
                if (l.stato === 'completato' || l.stato === 'annullato')
                    azioni.push(h('button.chip', { type: 'button', onclick: async () => { await CodaQuiz.elimina(account, l.id); await disegna(); } }, 'Elimina'));
                elenco.appendChild(h('section.card', { 'data-coda-id': l.id }, h('p', null, h('b', null, etichettaStato[l.stato]), ' · ', String(l.specifica.materia || l.specifica.argomento || l.sorgente.id)), h('p.piccolo.tenue', null, CodaQuiz.valideDi(l.risultati || [], l.revisioni || []) + '/' + tot + ' pronte' + origine + (q ? ' · ' + q.daCorreggere + ' da correggere · ' + q.daRivedere + ' da rivedere' : '') + ' · ' + (l.checkpoint || []).length + ' checkpoint' + (l.innestoId ? ' · innestato' : '') + (l.ultimoErrore && !daRigenerareSolo ? ' · ' + l.ultimoErrore : '') +
                    (l.prossimoTentativoIl ? ' · non prima delle ' + dataOra(l.prossimoTentativoIl) : '')), codaRivedere(l), dettagliQualita(l), h('div.chips', null, ...azioni)));
            }
        }
        const pdfDelPiano = (id) => {
            const nome = [...unitaPiano.values()].find(u => u.micro.fileId === id)?.micro.nomeFile || pianoScelto?.unita.find(u => u.fileId === id)?.nomeFile;
            return pdfDelLibro(id, nome)?.f || (nome ? { nome } : undefined);
        };
        const avvia = async () => {
            if (occupato)
                return;
            try {
                const l = libriScelta().find(x => x.id === libro.value);
                if (l) {
                    const piano = calcolaProposta();
                    if (!piano)
                        throw new Error('indica almeno un microstep prima di creare la coda');
                    await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
                    stato.textContent = 'Leggo «' + l.nome + '» dalla Biblioteca…';
                    const voci = l.pdf.map(x => { const id = x.id || x.nome; return { id, pdf: x, scarica: async () => (await Biblioteca.file(id)).blob }; });
                    const lavoriB = await CodaQuizRunner.creaPianoDaFileConId(account, voci, { ...opzioni(), materia: opzioni().materia || nomeMateria(l.materia) }, piano);
                    await disegna();
                    await esegui(lavoriB[0]);
                    return;
                }
                const files = Array.from(pdf.files || []);
                stato.textContent = files.length > 1 ? 'Costruisco il libro virtuale dai PDF (senza OCR)…' : files.length ? 'Estraggo il testo del PDF (senza OCR)…' : 'Preparo il testo…';
                const piano = calcolaProposta();
                if (!piano)
                    throw new Error('indica almeno un microstep prima di creare la coda');
                if (!files.length && !testo.value.trim() && pianoScelto) {
                    const delleUnita = idsMicrostep().map(id => unitaPiano.get(id)?.micro.fileId).filter((x) => !!x && x !== 'indice');
                    const ids = Array.from(new Set(delleUnita.length ? delleUnita : pianoScelto.vincoliAI.sorgentiDriveIds || []));
                    if (!ids.length)
                        throw new Error('il piano non ha fonti Drive: scegli i PDF o incolla il testo');
                    stato.textContent = 'Scarico da Drive i PDF del piano (' + ids.length + ')…';
                    await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
                    const voci = ids.map(id => {
                        const p = pdfDelPiano(id);
                        return { id, pdf: p || { id, nome: 'PDF del piano caricato solo su un dispositivo (' + id.slice(0, 14) + '…)' },
                            scarica: async () => p && p.id ? (await Biblioteca.file(p.id)).blob : Drive.scaricaBlob(id) };
                    });
                    const lavoriD = await CodaQuizRunner.creaPianoDaFileConId(account, voci, opzioni(), piano);
                    await disegna();
                    await esegui(lavoriD[0]);
                    return;
                }
                const lavori = files.length > 1 ? await CodaQuizRunner.creaPianoDaPdfs(account, files, opzioni(), piano)
                    : files.length ? await CodaQuizRunner.creaPianoDaPdf(account, files[0], opzioni(), piano) : await CodaQuizRunner.creaPianoDaTesto(account, testo.value, opzioni(), piano);
                await disegna();
                await esegui(lavori[0]);
            }
            catch (e) {
                stato.textContent = String(e instanceof Error ? e.message : e);
            }
        };
        const catSel = CategoriaQuiz.selettore();
        const qta = [h('div.chips', null, modalita, quantita, intensita, calcolaBtn), h('div.chips', null, catSel),
            h('p.piccolo.tenue', null, 'La proposta copre tutto: ogni microstep ha il suo lavoro.')];
        const riassunto = h('summary'), testoQta = () => { riassunto.textContent = 'Quantità: ' + (modalita.value === 'manuale' ? quantita.value + ' domande' : 'automatica') + ', ' + intensita.selectedOptions[0].text.toLowerCase(); };
        [modalita, quantita, intensita].forEach(x => x.addEventListener('change', testoQta));
        testoQta();
        const corpo = giorno ? h('div', null, hud, guidaChiavi, stato, h('div', { hidden: true }, elenco)) : h('div', null, h('p.piccolo.tenue', null, 'Genera con l’AI già configurata, a piccoli lotti.'), h('div.chips', null, sceltaPiano, libro), elencoUnita, dalPiano, h('div.chips', null, materia.el, argomento), aMano, h('details.cq-quantita', null, riassunto, ...qta), proposta, senza, h('button.btn', { type: 'button', onclick: avvia }, 'Genera nella coda'), ...(esame ? [guidaChiavi, avanzate] : [aiRiga, guidaChiavi, stato, h('h3', null, 'Coda locale'), elenco]), quote);
        if (esame && !giorno) {
            avanzate.open = true;
            avanzate.append(aiRiga, stato, h('h3', null, 'Coda locale'), elenco);
            corpo.prepend(hud);
        }
        const fg = foglio({ titolo: giorno ? 'Prepara la giornata' : 'Genera quiz in app', corpo, allaChiusura: () => { clearTimeout(ripresa); CodaQuiz.sveglia('foglio', false); setTimeout(() => { void CreaQuiz.proseguiPiani(); }, 300); } });
        chiudiFoglio = fg.chiudi;
        fg.segnale.addEventListener('abort', () => acFoglio.abort());
        if (!giorno && (!navigator.webdriver || window.__aiutiAuto))
            setTimeout(() => conAiuti(() => Aiuti.uno('altreopzioni'), true), 700);
        const pre = o.pianoId && pianiAI().some(p => p.id === o.pianoId) ? o.pianoId : (pianiAI()[0] || { id: '' }).id;
        if (pre) {
            sceltaPiano.value = pre;
            mostraPiano(pre, !!o.tutte && pre === o.pianoId);
        }
        CodaQuiz.recuperaInterrotti(account).then(disegna).then(async () => {
            if (!giorno || !pianoScelto)
                return;
            const L = (await CodaQuiz.lista(account)).filter(l => diCoda(l) && l.specifica.pianoId === pianoScelto.id), con = new Set(L.map(l => String(l.specifica.microstep || '')));
            const manc = [...scelte].filter(id => unitaPiano.has(id) && !con.has(id)), a = L.find(l => scelte.has(String(l.specifica.microstep || '')) && ['in_coda', 'in_esecuzione'].includes(l.stato));
            if (manc.length)
                generaMancanti(manc);
            else if (a)
                void esegui(a);
        }).catch(e => { stato.textContent = String(e); });
    }
    let sottofondo = false, ripresaPiani = 0;
    async function prosegui() {
        if (sottofondo || document.querySelector('[data-coda-aperta]'))
            return;
        sottofondo = true;
        clearTimeout(ripresaPiani);
        CodaQuiz.sveglia('sottofondo');
        let tieni = false;
        const acc = CodaQuiz.accountAttuale();
        const aspetta = async (q) => {
            const quando = q || Math.min(...(await CodaQuiz.lista(acc)).filter(l => daFare(l) && l.stato === 'in_coda').map(l => l.prossimoTentativoIl || 0));
            if (!isFinite(quando))
                return;
            tieni = true;
            clearTimeout(ripresaPiani);
            pillolaCoda('Coda in attesa del limite AI · riprende alle ' + new Date(Math.max(quando, Date.now())).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' }), false);
            ripresaPiani = window.setTimeout(() => { void CreaQuiz.proseguiPiani(); }, Math.max(quando > Date.now() ? 1000 : 5000, quando - Date.now()));
        };
        try {
            await CodaQuiz.recuperaInterrotti(acc);
            CodaQuizQualita.carteMancanti(await CodaQuiz.lista(acc));
            const fatti = new Set();
            for (let giri = 0; giri < 500; giri++) {
                if (document.querySelector('[data-coda-aperta]'))
                    return;
                const L = (await CodaQuiz.lista(acc)).filter(daFare), ids = L.filter(l => l.stato === 'in_coda').map(l => l.id);
                if (!ids.length) {
                    if (fatti.size)
                        avviso('Coda dei piani completata: ' + fatti.size + (fatti.size === 1 ? ' unità pronta.' : ' unità pronte.'));
                    return;
                }
                const tot = L.filter(l => l.stato !== 'annullato').length, pronte = L.filter(l => l.stato === 'completato').length;
                pillolaCoda('Coda in corso · ' + pronte + '/' + tot + ' unità', true);
                const r = await CodaQuizRunner.avanzaN(acc, undefined, { soloLavori: ids });
                for (const x of r.tutti || [])
                    if (x.esito === 'completato' && x.lavoro)
                        fatti.add(x.lavoro.id);
                if (r.esito === 'checkpoint')
                    continue;
                if (r.esito === 'completato') {
                    if (r.lavoro)
                        fatti.add(r.lavoro.id);
                    continue;
                }
                if (r.esito === 'vuoto' && r.lavoro && (r.lavoro.stato === 'in_pausa' || r.lavoro.stato === 'annullato'))
                    continue;
                if (r.esito === 'rimandato') {
                    await aspetta(r.prossimoTentativoIl || Date.now() + 65000);
                    return;
                }
                if (r.esito === 'occupato') {
                    tieni = true;
                    ripresaPiani = window.setTimeout(() => { void CreaQuiz.proseguiPiani(); }, 5000);
                    return;
                }
                await aspetta();
                return;
            }
        }
        catch (e) {
            console.warn('Coda dei piani: ripresa rimandata', e);
        }
        finally {
            sottofondo = false;
            CodaQuiz.sveglia('sottofondo', tieni);
            if (!tieni)
                pillolaCoda(null);
        }
    }
    function pillolaCoda(testo, lavora = true) {
        let p = document.querySelector('[data-coda-sottofondo]');
        if (testo === null) {
            p?.remove();
            return;
        }
        if (!p) {
            p = h('button.audio-pillola.coda-sottofondo', { type: 'button', 'data-coda-sottofondo': '', 'aria-live': 'polite',
                onclick: () => { pillolaCoda(null); apri(ultima); } }, h('span.audio-giro'), h('span.audio-stato'));
            radice().appendChild(p);
        }
        p.classList.toggle('lavora', lavora);
        p.querySelector('.audio-stato').textContent = testo;
        p.setAttribute('aria-label', testo + '. Tocca per aprire la coda.');
    }
    function stima(r, pronte, restano, ora) {
        const fatte = r ? pronte - r.p : 0, dt = r ? ora - r.t : 0;
        return restano > 0 && fatte >= 2 && dt >= 60000 ? Math.max(1, Math.ceil(restano * dt / fatte / 60000)) : 0;
    }
    return { apri, prosegui, stima };
})();

const CHIAVI_QUIZ = ['id', 'stepId', 'sottoStep', 'scheda', 'categoria', 'livelloCognitivo', 'livello', 'tipoItem', 'coppiaGemellaId', 'erroreTipico',
    'domanda', 'opzioni', 'esatta', 'spiegazione', 'spiegazioneDistrattori', 'distractorTypes', 'fonte', 'sourceRef'];
const Contratto = (() => {
    const LETTERE = 'ABCD';
    const ogg = (v) => !!v && typeof v === 'object' && !Array.isArray(v);
    const str = (v) => typeof v === 'string' ? v.trim() : typeof v === 'number' ? String(v) : '';
    const pad2 = (n) => String(n).padStart(2, '0');
    const QUIZ = ['quiz-v4', 'quiz-v3', 'quiz-v2', 'quiz-058', 'parte'];
    function riparaVirgole(s) {
        let out = '', dentro = false, esc = false;
        for (let i = 0; i < s.length; i++) {
            const c = s[i];
            if (dentro) {
                out += c;
                if (esc)
                    esc = false;
                else if (c === '\\')
                    esc = true;
                else if (c === '"')
                    dentro = false;
                continue;
            }
            if (c === '"') {
                dentro = true;
                out += c;
                continue;
            }
            if (c === ',') {
                let j = i + 1;
                while (j < s.length && /\s/.test(s[j]))
                    j++;
                if (s[j] === '}' || s[j] === ']')
                    continue;
            }
            out += c;
        }
        return out;
    }
    function bilanciato(s) {
        const i = s.search(/[{[]/);
        if (i < 0)
            return null;
        let d = 0, dentro = false, esc = false;
        for (let j = i; j < s.length; j++) {
            const c = s[j];
            if (dentro) {
                if (esc)
                    esc = false;
                else if (c === '\\')
                    esc = true;
                else if (c === '"')
                    dentro = false;
                continue;
            }
            if (c === '"')
                dentro = true;
            else if (c === '{' || c === '[')
                d++;
            else if (c === '}' || c === ']') {
                d--;
                if (!d)
                    return s.slice(i, j + 1);
            }
        }
        return null;
    }
    const parse = (s) => { try {
        return { ok: true, d: JSON.parse(JsonAI.riparaLatex(s)) };
    }
    catch (_) {
        return { ok: false };
    } };
    function blocchiDi(t) {
        const re = /```[a-zA-Z]*[ \t]*\n?([\s\S]*?)```/g, out = [];
        let m, fine = 0, fuori = '';
        while ((m = re.exec(t))) {
            fuori += t.slice(fine, m.index);
            if (m[1].trim())
                out.push(m[1].trim());
            fine = re.lastIndex;
        }
        const resto = t.slice(fine), aperto = resto.search(/```/);
        if (aperto >= 0) {
            fuori += resto.slice(0, aperto);
            const r = resto.slice(aperto).replace(/^```[a-zA-Z]*/, '').trim();
            if (r)
                out.push(r);
        }
        else
            fuori += resto;
        return out.length ? { blocchi: out, fuori: !!fuori.trim() } : { blocchi: [t.trim()], fuori: false };
    }
    function formatoDi(d, avvisi) {
        if (Array.isArray(d)) {
            const qs = d.filter(ogg);
            if (qs.some(q => 'opzioni' in q || 'domanda' in q))
                return { formato: qs.some(q => 'esatta' in q) ? 'quiz-v2' : 'quiz-v3', dati: { quiz: qs } };
            return { formato: 'ignoto', dati: d };
        }
        if (!ogg(d))
            return { formato: 'ignoto', dati: d };
        const f = str(d.formato);
        if (f) {
            const q = /^quiz-v(\d+)/i.exec(f), p = /^piano-v(\d+)/i.exec(f);
            if (q && Array.isArray(d.quiz)) {
                const n = Number(q[1]);
                if (n === 4)
                    return { formato: 'quiz-v4', dati: d };
                if (n > 4)
                    avvisi.push('Formato «' + f + '» più nuovo dell\'app: lo leggo come quiz-v3 (aggiorna l\'app se manca qualcosa)');
                return { formato: n >= 3 ? 'quiz-v3' : 'quiz-v2', dati: d };
            }
            if (p) {
                if (Number(p[1]) > 1)
                    avvisi.push('Formato «' + f + '» più nuovo dell\'app: lo leggo come piano-v1');
                return { formato: 'piano-v1', dati: d };
            }
            avvisi.push('Formato «' + f + '» sconosciuto: lo riconosco dal contenuto');
        }
        if (Array.isArray(d.quiz)) {
            if (str(d.parte))
                return { formato: 'parte', dati: d };
            if (ogg(d.meta))
                return { formato: 'quiz-058', dati: d };
            return { formato: d.quiz.some(q => ogg(q) && 'esatta' in q) ? 'quiz-v2' : 'quiz-v3', dati: d };
        }
        if (ogg(d.meta) && ogg(d.programmaCalendario))
            return { formato: 'chiusura', dati: d };
        if (Array.isArray(d.blocchi))
            return { formato: 'piano-v1', dati: d };
        return { formato: 'ignoto', dati: d };
    }
    function leggiBlocco(b, rip, avvisi) {
        let s = b.trim(), r = parse(s);
        if (!r.ok) {
            const e = bilanciato(s);
            if (e && e !== s) {
                s = e;
                r = parse(s);
                if (r.ok)
                    rip.push('testo intorno al JSON ignorato');
            }
        }
        if (!r.ok && /[“”]/.test(s)) {
            s = s.replace(/[“”]/g, '"');
            const e = bilanciato(s);
            if (e)
                s = e;
            r = parse(s);
            rip.push('virgolette tipografiche sostituite');
        }
        if (!r.ok) {
            const v = riparaVirgole(s);
            if (v !== s) {
                s = v;
                r = parse(s);
                rip.push('virgole finali rimosse');
            }
        }
        if (r.ok)
            return { ...formatoDi(r.d, avvisi), troncato: false };
        const qs = JsonAI.recuperaArrayParziale(s, s.indexOf('"quiz"') >= 0 ? '"quiz"' : '').filter(ogg);
        if (!qs.length)
            return null;
        const testata = {};
        for (const k of ['formato', 'step', 'scheda', 'sottoStep', 'parte']) {
            const m = new RegExp('"' + k + '"\\s*:\\s*"([^"]*)"').exec(s.slice(0, s.indexOf('"quiz"') >= 0 ? s.indexOf('"quiz"') : 0));
            if (m)
                testata[k] = m[1];
        }
        const ultimo = qs[qs.length - 1];
        rip.push('risposta interrotta: tenute ' + qs.length + ' domande complete');
        const f = formatoDi({ ...testata, quiz: qs }, avvisi);
        return { ...f, troncato: true, ultimo: str(ultimo.domanda) || str(ultimo.id) };
    }
    function leggi(testo) {
        const l = { formato: 'ignoto', dati: null, blocchi: [], riparazioni: [], troncato: false, avvisi: [], errori: [] };
        const t = JsonAI.pulisci(testo).trim();
        if (!t) {
            l.errori.push('Il testo è vuoto.');
            return l;
        }
        if (!/[{[]/.test(t) && /^\s*@B\s/m.test(t)) {
            l.formato = 'piano-righe';
            l.dati = t;
            return l;
        }
        const { blocchi, fuori } = blocchiDi(t);
        if (blocchi.length > 1 || fuori)
            l.riparazioni.push(fuori ? 'testo fuori dai blocchi di codice ignorato' : 'blocchi di codice uniti');
        else if (/```/.test(t))
            l.riparazioni.push('blocco markdown rimosso');
        blocchi.forEach((b, k) => {
            const r = leggiBlocco(b, l.riparazioni, l.avvisi);
            if (!r) {
                l.errori.push('Blocco ' + (k + 1) + ': JSON non leggibile.');
                return;
            }
            l.blocchi.push({ formato: r.formato, dati: r.dati, troncato: r.troncato });
            if (r.troncato) {
                l.troncato = true;
                l.ultimoCompleto = r.ultimo;
            }
        });
        l.riparazioni = [...new Set(l.riparazioni)];
        const quiz = l.blocchi.filter(b => QUIZ.includes(b.formato));
        if (quiz.length) {
            const primo = quiz[0], testa = ogg(primo.dati) ? primo.dati : {};
            l.formato = primo.formato;
            l.dati = quiz.length === 1 ? primo.dati : { ...testa, quiz: quiz.flatMap(b => ogg(b.dati) && Array.isArray(b.dati.quiz) ? b.dati.quiz : []) };
        }
        else if (l.blocchi.length) {
            l.formato = l.blocchi[0].formato;
            l.dati = l.blocchi[0].dati;
        }
        return l;
    }
    const livelloN = (v) => { const n = Number(str(v).replace(/^L/i, '')); return Number.isInteger(n) && n >= 1 && n <= 4 ? n : 0; };
    const numScheda = (v) => ImportaParti.numScheda(v);
    const eMcq = (q) => !str(q.tipo) || str(q.tipo) === 'mcq';
    const haEsatta = (q) => q.esatta !== undefined && q.esatta !== null && q.esatta !== '';
    function seme(step, scheda) {
        let h = 2166136261;
        for (const c of step + '#' + scheda) {
            h ^= c.charCodeAt(0);
            h = Math.imul(h, 16777619);
        }
        return h >>> 0;
    }
    function tabellaPosizioni(n, sem) {
        let x = (sem >>> 0) || 1;
        const rnd = () => { x ^= x << 13; x >>>= 0; x ^= x >>> 17; x ^= x << 5; x >>>= 0; return x / 4294967296; };
        const out = [];
        while (out.length < n) {
            const p = [0, 1, 2, 3];
            for (let i = 3; i > 0; i--) {
                const j = Math.floor(rnd() * (i + 1));
                [p[i], p[j]] = [p[j], p[i]];
            }
            out.push(...p);
        }
        return out.slice(0, n);
    }
    function assegna(qs, ctx = {}) {
        const step = str(ctx.step).toLowerCase(), n0 = numScheda(ctx.scheda) || 1, conta = new Map();
        const primo = Math.max(1, Math.floor(Number(ctx.da) || 1));
        return qs.map(q0 => {
            const q = { ...q0 }, n = numScheda(q.scheda) || n0, k = (conta.get(n) ?? primo - 1) + 1, base = (step ? step + '-' : '') + 'S' + pad2(n);
            conta.set(n, k);
            if (!str(q.id))
                q.id = base + '-' + pad2(k);
            if (!/-S\d+$/i.test(str(q.scheda)))
                q.scheda = base;
            if (step && !str(q.stepId))
                q.stepId = step;
            const sotto = str(q.sottoStep) || str(ctx.sottoStep);
            if (sotto)
                q.sottoStep = sotto;
            q.categoria = str(q.categoria) || str(ctx.categoria) || 'prioritaria';
            const lv = livelloN(q.livelloCognitivo) || livelloN(q.livello);
            if (lv) {
                q.livelloCognitivo = lv;
                q.livello = 'L' + lv;
            }
            const g = str(q.gemella);
            if (g && !str(q.coppiaGemellaId))
                q.coppiaGemellaId = (step ? step + '-' : '') + g.toLowerCase();
            if (!q.sourceRef && str(q.fonte))
                q.sourceRef = str(q.fonte);
            return q;
        });
    }
    const LETTERA_LIBERA = /(^|[^A-Za-z0-9])[A-D]\)/;
    function riscriviLettere(sp, mappa, pos) {
        const re = new RegExp(RE_SEZ_SPIEGAZIONE.source, 'g'), tagli = [];
        let m;
        while ((m = re.exec(sp)))
            tagli.push({ i: m.index, fine: re.lastIndex, et: m[1] });
        let out = sp.slice(0, tagli.length ? tagli[0].i : sp.length), libere = LETTERA_LIBERA.test(out);
        tagli.forEach((c, k) => {
            let corpo = sp.slice(c.fine, k + 1 < tagli.length ? tagli[k + 1].i : sp.length);
            if (/^RISPOSTA/.test(c.et))
                corpo = corpo.replace(/^(\s*)([A-D])\)/, (_, a) => a + LETTERE[pos] + ')');
            else if (/^PERCH/.test(c.et))
                corpo = corpo.replace(/(^|[^A-Za-z0-9])([A-D])\)/g, (_, a, l) => a + LETTERE[mappa[LETTERE.indexOf(l)]] + ')');
            else if (LETTERA_LIBERA.test(corpo))
                libere = true;
            out += sp.slice(c.i, c.fine) + corpo;
        });
        return { testo: out, libere };
    }
    function mescola(q, pos, avvisi = []) {
        const o = Array.isArray(q.opzioni) ? q.opzioni.slice() : [];
        if (o.length < 2 || !(pos >= 0 && pos < o.length))
            return { ...q, esatta: 0 };
        const resto = o.slice(1), mappa = o.map((_, i) => i === 0 ? pos : i - 1 < pos ? i - 1 : i);
        const r = { ...q, opzioni: [...resto.slice(0, pos), o[0], ...resto.slice(pos)], esatta: pos };
        if (typeof q.spiegazione === 'string') {
            const w = riscriviLettere(q.spiegazione, mappa, pos);
            r.spiegazione = w.testo;
            if (w.libere)
                avvisi.push('«' + str(q.domanda).slice(0, 50) + '…»: c\'è una lettera d\'opzione fuori da «RISPOSTA ESATTA» e «PERCHÉ GLI ALTRI NO» — non riscritta, controllala');
        }
        return r;
    }
    function aQuiz(l, ctx = {}) {
        if (!QUIZ.includes(l.formato))
            return [];
        const d = ogg(l.dati) ? l.dati : {}, qs = (Array.isArray(d.quiz) ? d.quiz : []).filter(ogg).map(q => ({ ...q }));
        if (l.formato !== 'quiz-v3' && l.formato !== 'quiz-v4')
            return qs;
        const step = (str(ctx.step) || str(d.step)).toLowerCase(), sch = numScheda(d.scheda) || numScheda(ctx.scheda) || 1;
        const fatte = assegna(qs, { ...ctx, step, scheda: sch, sottoStep: str(d.sottoStep) || str(ctx.sottoStep), da: Number(d.da) || ctx.da });
        const perScheda = new Map();
        fatte.forEach((q, i) => { if (haEsatta(q) || !eMcq(q))
            return; const n = numScheda(q.scheda) || sch, v = perScheda.get(n) || []; v.push(i); perScheda.set(n, v); });
        for (const [n, idx] of perScheda) {
            const tab = tabellaPosizioni(idx.length, ctx.seme ?? seme(step, n));
            idx.forEach((i, k) => { fatte[i] = mescola(fatte[i], tab[k], l.avvisi); });
        }
        return fatte;
    }
    function programmaPiano(dati) {
        if (!ogg(dati))
            return;
        const testo = (v) => typeof v === 'string' ? v.trim().slice(0, 350) || undefined : undefined;
        const elenco = (v) => Array.isArray(v) ? [...new Set(v.map(testo).filter((t) => !!t))].slice(0, 15) : [];
        const codice = /^\d+(?:\.\d+)*$/;
        const base = (v) => ({ obiettivo: testo(v.obiettivo), prerequisiti: elenco(v.prerequisiti).filter(c => codice.test(c)) });
        const metodi = ['fonte', 'quiz', 'carte', 'appunto', 'richiamo', 'errori', 'diagnostico'];
        const microstep = {};
        for (const [n, v] of Object.entries(ogg(dati.microstep) ? dati.microstep : {})) {
            if (!codice.test(n) || !ogg(v))
                continue;
            const difficolta = [1, 2, 3, 4, 5].find(livello => v.difficolta === livello);
            const verificaMin = typeof v.verificaMin === 'number' && Number.isSafeInteger(v.verificaMin) && v.verificaMin > 0 ? Math.min(180, v.verificaMin) : undefined;
            microstep[n] = { ...base(v), titolo: testo(v.titolo), descrizione: testo(v.descrizione), obiettivi: elenco(v.obiettivi),
                concetti: elenco(v.concetti), esclusi: elenco(v.esclusi), difficolta, verificaMin,
                metodi: elenco(v.metodi).filter((m) => metodi.some(x => x === m)), completamento: testo(v.completamento) };
        }
        return { step: base(ogg(dati.step) ? dati.step : {}), microstep };
    }
    function aPiano(l) {
        const avvisi = [], blocchi = [];
        const schedeDi = (xs) => xs.map(numScheda).filter(n => n > 0);
        const lista = (v) => (Array.isArray(v) ? v : []);
        if (l.formato === 'piano-righe') {
            let cur = null, ignorate = 0;
            for (const riga of String(l.dati).split('\n').map(r => r.trim()).filter(Boolean)) {
                let m = /^@B\s+(\S+)\s*(?:\|\s*(.*))?$/.exec(riga);
                if (m) {
                    cur = { codice: m[1], titolo: str(m[2]) || m[1], copre: [] };
                    blocchi.push(cur);
                    continue;
                }
                m = /^COPRE\s+(.*?)\s*\|\s*(.*)$/i.exec(riga);
                if (!m) {
                    ignorate++;
                    continue;
                }
                if (!cur) {
                    avvisi.push('«' + riga + '» viene prima di ogni @B: ignorata');
                    continue;
                }
                const tok = m[1].split(/[\s,]+/).filter(Boolean), schede = schedeDi(tok), micro = m[2].split(/[\s,]+/).filter(Boolean);
                if (schede.length !== tok.length)
                    avvisi.push('Blocco ' + cur.codice + ': schede illeggibili in «' + riga + '»');
                if (schede.length)
                    cur.copre.push({ schede, micro });
            }
            if (ignorate)
                avvisi.push(ignorate + (ignorate === 1 ? ' riga ignorata' : ' righe ignorate') + ' (né @B né COPRE)');
        }
        else if (l.formato === 'piano-v1') {
            for (const b of lista(ogg(l.dati) ? l.dati.blocchi : null).filter(ogg)) {
                const codice = str(b.codice);
                if (!codice) {
                    avvisi.push('Blocco senza codice: ignorato');
                    continue;
                }
                const copre = lista(b.copre).filter(ogg).map(c => ({ schede: schedeDi(lista(c.schede)), micro: lista(c.micro).map(str).filter(Boolean) })).filter(c => c.schede.length);
                blocchi.push({ codice, titolo: str(b.titolo) || codice, copre });
            }
        }
        else
            avvisi.push('Non è un piano (formato ' + l.formato + ')');
        const programma = l.formato === 'piano-v1' && ogg(l.dati) ? programmaPiano(l.dati.programma) : undefined;
        return { blocchi, avvisi, ...(programma && { programma }) };
    }
    function continua(l, o = {}) {
        const per = o.perScheda || 18, d = ogg(l.dati) ? l.dati : {}, n = Array.isArray(d.quiz) ? d.quiz.length : 0;
        const scheda = str(d.scheda) || 'S01', da = n + 1, mancano = Math.max(0, per - n);
        const v4 = l.formato === 'quiz-v4' || (Array.isArray(d.quiz) && d.quiz.some(q => ogg(q) && !!str(q.tipo) && str(q.tipo) !== 'mcq'));
        const testa = JSON.stringify({ formato: v4 ? 'quiz-v4' : 'quiz-v3', ...(str(d.step) ? { step: str(d.step) } : {}), scheda, ...(str(d.sottoStep) ? { sottoStep: str(d.sottoStep) } : {}) }).slice(0, -1);
        return ['CONTINUA DA QUI — la risposta precedente si è interrotta a metà.',
            'Scheda ' + scheda + ': sono arrivate complete ' + n + ' domande. Scrivi le ' + mancano + ' domande che mancano (dalla ' + da + ' alla ' + per + ') e solo quelle.',
            l.ultimoCompleto ? 'L\'ultima domanda arrivata completa è: «' + l.ultimoCompleto + '». Riprendi subito dopo, senza riscrivere quelle già arrivate.' : 'Non riscrivere le domande già arrivate.',
            'Segui la stessa sequenza di livelli' + (v4 ? ' e di tipi' : '') + ' e le stesse regole del prompt iniziale, dalla posizione ' + da + '.',
            'Stesso formato, un solo blocco di codice JSON: ' + testa + ',"quiz":[ … ]}'].join('\n');
    }
    function pacchetti(testo) {
        const l = leggi(testo), out = [];
        for (const b of l.blocchi) {
            const d = ogg(b.dati) ? b.dati : {};
            if (b.formato === 'chiusura') {
                out.push(d);
                continue;
            }
            if (b.formato === 'piano-v1') {
                l.avvisi.push('C\'è un piano: si importa da «✨ Crea Piano Intelligente», non da qui');
                continue;
            }
            if (!QUIZ.includes(b.formato))
                continue;
            const meta = ogg(d.meta) ? d.meta : {}, np = ImportaParti.nomeParte(str(d.parte));
            const step = (str(d.step) || str(meta.stepId) || (np ? np.step : '')).toLowerCase();
            const quiz = aQuiz({ ...l, formato: b.formato, dati: d }, { step });
            const m2 = { ...meta };
            if (step && !str(m2.stepId))
                m2.stepId = step;
            if (step && !str(m2.materia))
                m2.materia = step.replace(/-[\d.]+$/, '');
            if (str(d.sottoStep) && !str(m2.sottoStep))
                m2.sottoStep = str(d.sottoStep);
            out.push({ ...d, meta: m2, quiz });
        }
        return { lettura: l, pacchetti: out };
    }
    return { LETTERE, riparaVirgole, bilanciato, blocchiDi, formatoDi, leggi, continua, seme, tabellaPosizioni, assegna, mescola, aQuiz, aPiano, pacchetti };
})();

const DiagnosiQuiz = (() => {
    const CHIAVI = CHIAVI_QUIZ;
    const PER_SCHEDA = 18;
    const LETTERE = 'ABCD';
    const oggetto = (v) => !!v && typeof v === 'object' && !Array.isArray(v);
    const testo = (v) => typeof v === 'string' ? v : '';
    function riparaVirgole(s) {
        let out = '', str = false, esc = false;
        for (let i = 0; i < s.length; i++) {
            const c = s[i];
            if (str) {
                out += c;
                if (esc)
                    esc = false;
                else if (c === '\\')
                    esc = true;
                else if (c === '"')
                    str = false;
                continue;
            }
            if (c === '"') {
                str = true;
                out += c;
                continue;
            }
            if (c === ',') {
                let j = i + 1;
                while (j < s.length && /\s/.test(s[j]))
                    j++;
                if (s[j] === '}' || s[j] === ']')
                    continue;
            }
            out += c;
        }
        return out;
    }
    function blocchiDi(t) {
        const re = /```[a-zA-Z]*\s*\n?([\s\S]*?)```/g, out = [];
        let m;
        while ((m = re.exec(t)))
            if (m[1].trim())
                out.push(m[1].trim());
        return out.length ? out : [t.trim()];
    }
    function leggi(t) {
        const r = { quiz: [], parti: [], chiusura: null, errori: [], riparato: false, blocchi: 0 };
        const pulito = String(t || '').replace(/^﻿/, '').trim();
        if (!pulito) {
            r.errori.push('Il testo è vuoto.');
            return r;
        }
        blocchiDi(pulito).forEach((b, k) => {
            let d;
            try {
                d = JSON.parse(b);
            }
            catch (e) {
                try {
                    d = JSON.parse(riparaVirgole(b));
                    r.riparato = true;
                }
                catch (_e2) {
                    r.errori.push('Blocco ' + (k + 1) + ': JSON non valido (' + (e instanceof Error ? e.message : String(e)) + ').');
                    return;
                }
            }
            r.blocchi++;
            if (Array.isArray(d)) {
                r.quiz.push(...d.filter(oggetto));
                return;
            }
            if (!oggetto(d)) {
                r.errori.push('Blocco ' + (k + 1) + ': formato non riconosciuto.');
                return;
            }
            if (Array.isArray(d.quiz)) {
                r.quiz.push(...d.quiz.filter(oggetto));
                if (testo(d.parte))
                    r.parti.push(testo(d.parte));
            }
            if (oggetto(d.meta) && oggetto(d.programmaCalendario))
                r.chiusura = d;
            else if (!Array.isArray(d.quiz))
                r.errori.push('Blocco ' + (k + 1) + ': cerco un elenco di domande o un oggetto con la chiave "quiz".');
        });
        return r;
    }
    const sezioni = (sp) => sezioniSpiegazione(sp);
    const letteraDichiarata = (sp) => Validatore.letteraDichiarata(sp);
    const citazioni = (x) => Validatore.citazioni(x);
    const analizza = (qs) => Validatore.analizza(qs);
    const CONSIGLI = [
        [/^chiave mancante: (.+)/, m => ['Aggiungi la chiave «' + m[1] + '» con un valore del tipo corretto.', 'L\'import scarta gli oggetti incompleti.']],
        [/^chiave in più: (.+)/, m => ['Rimuovi la chiave «' + m[1] + '»: non fa parte del formato.', 'Il formato è fisso; chiavi estranee confondono l\'import.']],
        [/ID duplicato/, () => ['Assegna un ID univoco materia-x.y-NNN senza riusare numeri già presenti.', 'Con un ID duplicato una domanda sovrascrive l\'altra.']],
        [/livelloCognitivo deve essere/, () => ['Scrivi livelloCognitivo come numero da 1 a 4, senza virgolette.', 'Serve alla progressione di difficoltà (L1 → L4).']],
        [/non coincide con livelloCognitivo/, () => ['Allinea «livello» a «livelloCognitivo» (3 → "L3").', 'Altrimenti i conteggi per livello sono sbagliati.']],
        [/domanda mancante/, () => ['Scrivi un testo di domanda completo.', 'Senza testo la domanda non è utilizzabile.']],
        [/tutte\/nessuna delle precedenti/, () => ['Elimina «tutte/nessuna delle precedenti» da domanda e opzioni.', 'Si risponde per esclusione senza conoscere il contenuto.']],
        [/4 opzioni testuali/, () => ['Porta le opzioni a esattamente 4 stringhe non vuote.', 'L\'app usa 4 opzioni e l\'indice di «esatta».']],
        [/opzioni duplicate/, () => ['Rendi le 4 opzioni distinte.', 'Opzioni uguali rendono la domanda ambigua.']],
        [/esatta deve essere/, () => ['Imposta «esatta» come intero 0–3 (posizione della risposta giusta).', 'L\'app legge opzioni[esatta] come corretta.']],
        [/RISPOSTA ESATTA: /, () => ['Allinea la lettera in «RISPOSTA ESATTA» a «esatta» (0=A … 3=D), o correggi «esatta» se è lei a essere sbagliata.', 'Una delle due è sbagliata: lo studente vedrebbe la soluzione contraddetta.']],
        [/la più lunga/, () => ['Accorcia la corretta o arricchisci i distrattori, senza cambiare il significato.', 'Altrimenti si impara a scegliere la risposta più lunga.']],
        [/contenuto in un distrattore/, () => ['Riformula il distrattore perché non contenga il testo della corretta.', 'Avresti due risposte difendibili.']],
        [/molto più corta/, () => ['Porta la corretta a una lunghezza simile ai distrattori.', 'Una corretta molto più corta si riconosce a colpo d\'occhio.']],
        [/confutazioni duplicate/, () => ['Scrivi una confutazione diversa per ciascun distrattore.', 'Ogni distrattore nasce da un errore diverso.']],
        [/spiegazioneDistrattori/, () => ['Scrivi 3 confutazioni, una per distrattore, nell\'ordine delle opzioni saltando la corretta.', 'È il feedback «Perché la tua risposta è sbagliata».']],
        [/distractorTypes/, () => ['Fornisci 3 etichette di tipo di errore, nello stesso ordine delle confutazioni.', 'Classificano gli errori dello studente.']],
        [/erroreTipico/, () => ['Scrivi in una frase l\'errore di ragionamento che la domanda intercetta.', 'L\'app lo mostra quando sbagli.']],
        [/spiegazione mancante/, () => ['Scrivi la spiegazione con COSA CHIEDE / CONCETTO E MECCANISMO / RISPOSTA ESATTA / PERCHÉ GLI ALTRI NO / IN SINTESI e [[Manuale, p. X]].', 'È ciò che si studia dopo la risposta.']],
        [/spiegazione corta/, () => ['Amplia la spiegazione ad almeno 600 caratteri (meccanismo e confronto coi distrattori).', 'Una spiegazione breve non insegna il perché.']],
        [/manca la citazione/, () => ['Aggiungi in fondo [[Manuale, p. X]] con la pagina reale del libro cartaceo.', 'Senza fonte non si può ricontrollare.']],
        [/non coincide con fonte/, () => ['Rendi la citazione [[…]] della spiegazione coerente con «fonte».', 'Fonte e spiegazione devono rimandare alle stesse pagine.']],
        [/fonte mancante/, () => ['Compila «fonte» con manuale e pagina reale (e copia in sourceRef).', 'Ogni risposta deve essere verificabile.']],
        [/da verificare/, () => ['Sostituisci con una pagina reale controllata sul PDF.', 'Una fonte non verificata è un rischio di errore.']],
        [/sourceRef diverso/, () => ['Imposta sourceRef uguale a fonte.', 'Le due chiavi devono coincidere.']],
        [/^citazione p\. /, () => ['Cerca sul libro la pagina reale che contiene questi concetti e correggi la pagina in fonte, sourceRef e [[…]] della spiegazione.', 'Il controllo sul testo del PDF non ha trovato i concetti della domanda sulla pagina citata né su quelle accanto.']],
        [/stanno nella stessa scheda/, () => ['Sposta un membro della coppia gemella in un\'altra scheda.', 'La coppia serve a ripetere il concetto a distanza.']],
        [/ha (\d+) domande invece di/, m => ['Porta la scheda a ' + PER_SCHEDA + ' domande (ora ' + m[1] + ').', 'Ignoralo se hai caricato solo una parte del file.']],
        [/livello L(\d): (\d+) domande \(atteso (.+)\)/, m => ['Riequilibra: L' + m[1] + ' ha ' + m[2] + ' domande, atteso ' + m[3] + '.', 'Il mix 25/35/25/15 garantisce progressione.']],
        [/meno di 3 posizioni|per 3 domande di fila/, () => ['Ridistribuisci la posizione della corretta (aggiorna «esatta» e l\'ordine delle confutazioni).', 'Posizioni ripetute rendono la risposta prevedibile.']],
        [/nel (\d+)% dei casi \(massimo 25%\)/, () => ['Riscrivi le opzioni delle domande segnate «la più lunga».', 'Vedi la regola sulla lunghezza.']],
        [/esatta=(\d) nel/, m => ['Sposta la corretta dalla posizione ' + m[1] + ' in alcune domande.', 'Le 4 posizioni vanno usate in modo omogeneo.']],
        [/^L(\d) al/, m => ['Riequilibra la quota di domande L' + m[1] + '.', 'Il mix di livelli deve rispettare le percentuali.']],
    ];
    function consiglio(msg) {
        for (const [re, fn] of CONSIGLI) {
            const m = msg.match(re);
            if (m)
                return fn(m);
        }
        return ['Correggi secondo il formato di riferimento.', 'Regola del formato non rispettata.'];
    }
    const autoFix = (qs) => Validatore.ripara(qs);
    function leggiPatch(t) {
        let s = String(t || '').trim();
        if (!s)
            return { errore: 'Il riquadro è vuoto.' };
        const m = s.match(/```(?:json)?\s*([\s\S]*?)```/);
        if (m)
            s = m[1].trim();
        let d;
        try {
            d = JSON.parse(riparaVirgole(s));
        }
        catch (e) {
            try {
                d = s.split(/\n+/).map(l => l.trim().replace(/,$/, '')).filter(l => l && l !== '[' && l !== ']').map(l => JSON.parse(l));
            }
            catch (_e2) {
                return { errore: 'JSON non valido: ' + (e instanceof Error ? e.message : String(e)) };
            }
        }
        if (oggetto(d) && Array.isArray(d.quiz))
            d = d.quiz;
        if (oggetto(d) && Array.isArray(d.patch))
            d = d.patch;
        if (oggetto(d)) {
            const o = d;
            d = o.id !== undefined ? [o] : Object.keys(o).map(k => ({ id: k, ...(oggetto(o[k]) ? o[k] : {}) }));
        }
        if (!Array.isArray(d))
            return { errore: 'Non trovo un elenco di patch (serve un array di oggetti con «id»).' };
        const patch = d.filter(oggetto).map(o => {
            const p = { ...o };
            if (p.spiegazione === undefined && p.explanation !== undefined)
                p.spiegazione = p.explanation;
            delete p.explanation;
            return p;
        });
        return { patch };
    }
    const valoreValido = (k, v) => k === 'opzioni' ? Array.isArray(v) && v.length === 4 && v.every(x => typeof x === 'string' && x.trim())
        : k === 'spiegazioneDistrattori' || k === 'distractorTypes' ? Array.isArray(v) && v.length === 3 && v.every(x => typeof x === 'string' && x.trim())
            : k === 'esatta' ? Number.isInteger(v) && Number(v) >= 0 && Number(v) <= 3
                : k === 'livelloCognitivo' ? Number.isInteger(v) && Number(v) >= 1 && Number(v) <= 4
                    : ['domanda', 'spiegazione', 'fonte', 'sourceRef', 'erroreTipico', 'livello'].includes(k) ? typeof v === 'string' && !!v.trim() : true;
    function applicaPatch(qs, patch, autorizzate) {
        const out = qs.map(q => oggetto(q) ? { ...q } : q), log = [], mancanti = [], rifiutate = [];
        let n = 0;
        for (const originale of patch) {
            if (originale.id === undefined) {
                mancanti.push('elemento senza id');
                continue;
            }
            const p = { ...originale }, q = out.find(x => oggetto(x) && x.id === p.id);
            if (!q) {
                mancanti.push(String(p.id));
                continue;
            }
            const permessi = autorizzate && autorizzate[String(p.id)];
            if (permessi && permessi.includes('fonte') && permessi.includes('sourceRef')) {
                if (p.fonte === undefined && typeof p.sourceRef === 'string')
                    p.fonte = p.sourceRef;
                if (p.sourceRef === undefined && typeof p.fonte === 'string')
                    p.sourceRef = p.fonte;
            }
            const ch = Object.keys(p).filter(k => k !== 'id');
            const vietati = ch.filter(k => !CHIAVI.includes(k) || (permessi && !permessi.includes(k)) || !valoreValido(k, p[k]));
            if (!ch.length || vietati.length) {
                const msg = p.id + ': patch rifiutata' + (vietati.length ? ', campi non autorizzati o malformati: ' + vietati.join(', ') : ', nessun campo');
                rifiutate.push(msg);
                log.push(msg);
                continue;
            }
            for (const k of ch)
                q[k] = p[k];
            if (ch.length) {
                n++;
                log.push(p.id + ': aggiornati ' + ch.join(', '));
            }
            else
                log.push(p.id + ': nessun campo da aggiornare');
        }
        return { qs: out, log, mancanti, rifiutate, n };
    }
    function jsonFinale(qs, parte) {
        const ord = (q) => { if (!oggetto(q))
            return q; const o = {}; for (const k of CHIAVI)
            if (k in q)
                o[k] = q[k]; for (const k of Object.keys(q))
            if (!(k in o))
                o[k] = q[k]; return o; };
        return '{"parte":' + JSON.stringify(parte || 'DA-COMPILARE') + ',"quiz":[\n' + qs.map(q => '  ' + JSON.stringify(ord(q))).join(',\n') + '\n]}';
    }
    const A_MANO = /ID duplicato|stanno nella stessa scheda|domande invece di|per 3 domande di fila/;
    const SPEC = [
        [/^chiave mancante: (.+)/, m => ({ f: [m[1]], c: ['domanda'] })],
        [/livelloCognitivo deve essere/, () => ({ f: ['livelloCognitivo', 'livello'], c: ['domanda'] })],
        [/domanda mancante/, () => ({ f: ['domanda'], c: ['opzioni', 'esatta'] })],
        [/tutte\/nessuna delle precedenti/, () => ({ f: ['domanda', 'opzioni', 'esatta', 'spiegazioneDistrattori', 'distractorTypes'], c: ['domanda', 'opzioni', 'esatta', 'spiegazioneDistrattori'] })],
        [/4 opzioni testuali|opzioni (?:semanticamente )?duplicate/, () => ({ f: ['opzioni', 'esatta', 'spiegazioneDistrattori', 'distractorTypes'], c: ['domanda', 'opzioni', 'esatta'] })],
        [/esatta deve essere/, () => ({ f: ['esatta'], c: ['domanda', 'opzioni'] })],
        [/RISPOSTA ESATTA: /, () => ({ f: ['esatta', 'spiegazione'], c: ['domanda', 'opzioni', 'esatta', 'spiegazione'] })],
        [/più lunga|contenuto in un distrattore|molto più corta/, () => ({ f: ['opzioni'], c: ['domanda', 'opzioni', 'esatta'] })],
        [/spiegazioneDistrattori/, () => ({ f: ['spiegazioneDistrattori'], c: ['domanda', 'opzioni', 'esatta', 'spiegazioneDistrattori'] })],
        [/distractorTypes/, () => ({ f: ['distractorTypes'], c: ['opzioni', 'esatta', 'spiegazioneDistrattori'] })],
        [/erroreTipico/, () => ({ f: ['erroreTipico'], c: ['domanda', 'opzioni', 'esatta'] })],
        [/spiegazione mancante|spiegazione corta|manca la citazione|non coincide con fonte/, () => ({ f: ['spiegazione'], c: ['domanda', 'opzioni', 'esatta', 'spiegazione', 'fonte'] })],
        [/fonte mancante/, () => ({ f: ['fonte', 'sourceRef'], c: ['domanda', 'citazione'] })],
        [/da verificare/, () => ({ f: ['fonte', 'sourceRef', 'spiegazione'], c: ['domanda', 'fonte', 'spiegazione'] })],
        [/sourceRef diverso/, () => ({ f: ['sourceRef'], c: ['fonte'] })],
        [/Bloom L[1-4] dichiarato/, () => ({ f: ['domanda'], c: ['domanda', 'opzioni', 'esatta'] })],
        [/^citazione p\. /, () => ({ f: ['fonte', 'sourceRef', 'spiegazione'], c: ['domanda', 'opzioni', 'esatta', 'fonte', 'citazione'] })],
        [/manca una pagina presente nel micro-batch|non ha riscontro testuale sufficiente/, () => ({ f: ['fonte', 'sourceRef', 'spiegazione'], c: ['domanda', 'opzioni', 'esatta', 'fonte', 'citazione'] })],
    ];
    const specDi = (msg) => { msg = msg.replace(/^(?:Formato|Didattica|Fonte|Correzione):\s*/, ''); for (const [re, fn] of SPEC) {
        const m = msg.match(re);
        if (m)
            return fn(m);
    } return { f: [], c: ['domanda'] }; };
    function pianoPatch(qs, problemi) {
        const ids = new Set(qs.filter(oggetto).map(q => String(q.id || ''))), out = {};
        for (const p of problemi.filter(x => x.sev === 'err' && ids.has(x.id))) {
            const a = out[p.id] || [];
            for (const f of specDi(p.msg).f)
                if (CHIAVI.includes(f) && !a.includes(f))
                    a.push(f);
            out[p.id] = a;
        }
        return out;
    }
    function riga(q, k) {
        const o = Array.isArray(q.opzioni) ? q.opzioni : null, e = q.esatta;
        if (k === 'domanda')
            return 'Domanda: ' + testo(q.domanda);
        if (k === 'opzioni')
            return o ? 'Opzioni: ' + o.map((x, j) => (LETTERE[j] || String(j + 1)) + ') ' + String(x)).join(' | ') : 'Opzioni: (assenti)';
        if (k === 'esatta')
            return 'Esatta attuale: ' + (Number.isInteger(e) && e >= 0 && e < 4 ? LETTERE[e] + ' (indice ' + e + ')' : String(e));
        if (k === 'spiegazioneDistrattori')
            return 'Confutazioni attuali: ' + (Array.isArray(q.spiegazioneDistrattori) ? q.spiegazioneDistrattori.map((x, j) => (j + 1) + ') ' + String(x)).join(' ') : '(assenti)');
        if (k === 'spiegazione')
            return 'Spiegazione attuale (' + testo(q.spiegazione).length + ' car.): ' + (testo(q.spiegazione) || '(assente)');
        if (k === 'citazione') {
            const c = citazioni(testo(q.spiegazione));
            return 'Citazione nella spiegazione: ' + (c.length ? c.join(' ') : '(nessuna)');
        }
        if (k === 'fonte')
            return 'Fonte attuale: ' + (testo(q.fonte) || '(assente)');
        return k + ': ' + JSON.stringify(q[k]);
    }
    function promptCorrezione(qs, problemi, o = {}) {
        const sel = problemi.filter(p => p.sev === 'err' || (o.avvisi && p.sev === 'warn'));
        const perQ = new Map(), manuali = [], globali = [];
        for (const p of sel) {
            if (A_MANO.test(p.msg)) {
                manuali.push(p);
                continue;
            }
            const q = qs.find(x => oggetto(x) && x.id === p.id);
            if (!q) {
                globali.push(p);
                continue;
            }
            if (p.msg === 'chiave mancante: fonte' && sel.some(j => j.id === p.id && /^fonte mancante/.test(j.msg)))
                continue;
            const sp = specDi(p.msg), a = perQ.get(p.id) || { q, f: new Set(), c: new Set(), righe: [] };
            sp.f.forEach(x => a.f.add(x));
            sp.c.forEach(x => a.c.add(x));
            const [fix, why] = consiglio(p.msg);
            a.righe.push('- ' + p.msg + ' → ' + fix + (o.perche ? ' (perché: ' + why + ')' : ''));
            perQ.set(p.id, a);
        }
        const out = [];
        if (o.gem)
            out.push('CORREZIONE CHIRURGICA — solo patch JSON: per ogni domanda un oggetto con «id» e SOLO i campi dopo RESTITUISCI; un unico blocco di codice compatto (un oggetto per riga), nessun altro testo.');
        else
            out.push('CORREZIONE CHIRURGICA QUIZ — restituisci SOLO patch JSON.', '1. Per ogni domanda elencata rispondi con un oggetto con «id» e SOLO i campi indicati dopo RESTITUISCI. Non rimandare la scheda e non toccare le altre domande.', '2. Un unico blocco di codice JSON: array con un oggetto per riga, compatto, senza commenti né altro testo.', '3. Non cambiare il contenuto scientifico se non serve; cita pagine reali del libro cartaceo; niente eserciziari commerciali.', '4. Non cambiare l\'ordine delle opzioni né «esatta» se non richiesto; se modifichi un\'opzione, adatta la confutazione relativa.', '5. Niente controlli, conteggi o riepiloghi: il controllo è automatico.', 'Formato: [{"id":"...","campo":"..."},{"id":"...","campo":"..."}]');
        out.push('');
        if (!perQ.size)
            out.push('Nessuna patch da chiedere con le impostazioni attuali.');
        else {
            out.push('DOMANDE DA CORREGGERE: ' + perQ.size);
            const ordine = ['domanda', 'opzioni', 'esatta', 'spiegazioneDistrattori', 'spiegazione', 'fonte', 'citazione'];
            perQ.forEach((a, id) => {
                out.push('', '### ' + id, 'RESTITUISCI: ' + (a.f.size ? [...a.f].join(', ') : '(vedi problemi)'), ...a.righe);
                ordine.filter(k => a.c.has(k)).forEach(k => out.push(riga(a.q, k)));
            });
        }
        return { testo: out.join('\n'), nDomande: perQ.size, manuali, globali, autorizzate: pianoPatch(qs, sel) };
    }
    function pianoConteggi(n) {
        const p = [0.25, 0.35, 0.25, 0.15], raw = p.map(x => x * n), fl = raw.map(Math.floor);
        const resto = n - fl.reduce((a, b) => a + b, 0);
        const ord = raw.map((r, i) => [r - fl[i], i]).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
        for (let k = 0; k < resto; k++)
            fl[ord[k][1]]++;
        return fl;
    }
    function mescola(a, rnd) { const b = a.slice(); for (let i = b.length - 1; i > 0; i--) {
        const j = Math.floor(rnd() * (i + 1));
        [b[i], b[j]] = [b[j], b[i]];
    } return b; }
    function piano(n, rnd = Math.random) {
        const lv = [];
        pianoConteggi(n).forEach((k, i) => { for (let j = 0; j < k; j++)
            lv.push(i + 1); });
        const base = Math.floor(n / 4), pc = [base, base, base, base];
        mescola([0, 1, 2, 3], rnd).slice(0, n % 4).forEach(i => pc[i]++);
        const ps = [];
        pc.forEach((k, i) => { for (let j = 0; j < k; j++)
            ps.push(i); });
        const ok = (a) => { for (let i = 2; i < a.length; i++)
            if (a[i] === a[i - 1] && a[i] === a[i - 2])
                return false; return true; };
        for (let t = 0; t < 3000; t++) {
            const a = mescola(lv, rnd), b = mescola(ps, rnd);
            if (ok(a) && ok(b))
                return a.map((l, i) => ({ lv: l, es: b[i] }));
        }
        return lv.map((l, i) => ({ lv: l, es: ps[i] }));
    }
    const pad3 = (x) => String(x).padStart(3, '0');
    function tabella(prefisso, primo, righe) {
        return ['TABELLA DI ASSEGNAZIONE (domande ' + pad3(primo) + '–' + pad3(primo + righe.length - 1) + ')',
            'Per ogni riga usa ESATTAMENTE id e livello indicati e metti la risposta giusta nella posizione indicata (esatta: 0=A, 1=B, 2=C, 3=D). Non cambiare l\'assegnazione.',
            ...righe.map((p, i) => prefisso + '-' + pad3(primo + i) + ' | L' + p.lv + ' | esatta=' + p.es + ' (' + LETTERE[p.es] + ')')].join('\n');
    }
    const REGOLE_GEM = ['REGOLE DI FORMATO (da mettere nelle istruzioni del Gem)',
        '- Rispondi solo con blocchi di codice JSON, una domanda per riga, compatti, senza commenti né testo fuori dal formato richiesto.',
        '- Se ricevi una TABELLA DI ASSEGNAZIONE, segui alla lettera id, livello e posizione della risposta esatta di ogni riga.',
        '- In ogni domanda almeno un distrattore deve avere più caratteri della risposta corretta.',
        '- spiegazioneDistrattori e distractorTypes: 3 elementi, nell\'ordine delle opzioni saltando la corretta.',
        '- Non eseguire controlli o conteggi finali estesi: la verifica la fa l\'app.',
        '- Se ricevi una CORREZIONE CHIRURGICA, restituisci solo patch: un oggetto per domanda con «id» e i soli campi dopo RESTITUISCI, mai la scheda intera.'].join('\n');
    return { CHIAVI, PER_SCHEDA, LETTERE, riparaVirgole, leggi, sezioni, letteraDichiarata, analizza, consiglio, autoFix, leggiPatch, applicaPatch, pianoPatch, jsonFinale,
        promptCorrezione, pianoConteggi, piano, tabella, REGOLE_GEM };
})();

const Dossier = (() => {
    const MIN_ARG = 5, SOGLIA_DEBOLE = 0.6, MAX_CONFUSIONI = 5, MAX_REGOLE = 8, TAGLIO = 140;
    const pct = (a, b) => Math.round(100 * a / b);
    const taglia = (s) => { const x = String(s || '').replace(/\s+/g, ' ').trim(); return x.length > TAGLIO ? x.slice(0, TAGLIO - 1) + '…' : x; };
    const mediana = (a) => { if (!a.length)
        return 0; const s = a.slice().sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
    function argomentoDaSk(sk) {
        const m = /(\d+(?:\.\d+)+|\d+)(?=-(?:S?\d+)$|$)/i.exec(String(sk || ''));
        return m ? m[1] : '';
    }
    const nelloStep = (arg, step) => !step || arg === step || arg.startsWith(step + '.');
    function calcola(dati, o) {
        const step = String(o.step || '').trim();
        const stat = (dati.stat || []).filter(s => s && nelloStep(argomentoDaSk(s.sk), step));
        const voci = [];
        const perArg = new Map();
        for (const s of stat) {
            const a = argomentoDaSk(s.sk);
            if (!a)
                continue;
            const l = perArg.get(a) || [];
            l.push(s);
            perArg.set(a, l);
        }
        const tentativi = stat.reduce((x, s) => x + (s.n || 0), 0);
        const g = dati.giorniEsame;
        if (typeof g === 'number' && g >= 0) {
            const motivo = 'Esame tra ' + g + (g === 1 ? ' giorno.' : ' giorni.');
            if (g <= 7)
                voci.push({ id: 'esame', tipo: 'esame', titolo: 'Esame vicino', motivo, peso: 100,
                    regola: 'Esame tra pochi giorni: niente approfondimenti fuori programma; privilegia domande d\'esame L3–L4 e trabocchetti sui sotto-step deboli.' });
            else if (g <= 21)
                voci.push({ id: 'esame', tipo: 'esame', titolo: 'Esame entro tre settimane', motivo, peso: 45,
                    regola: 'Esame entro tre settimane: bilancia richiamo (L1–L2) e applicazione (L3–L4) in ogni scheda.' });
            else
                voci.push({ id: 'esame', tipo: 'esame', titolo: 'Esame lontano', motivo: motivo + ' C\'è tempo per costruire le basi.', peso: 5 });
        }
        for (const [arg, xs] of perArg) {
            const n = xs.reduce((a, s) => a + (s.n || 0), 0), ok = xs.reduce((a, s) => a + (s.ok || 0), 0);
            if (n >= MIN_ARG && ok / n < SOGLIA_DEBOLE)
                voci.push({ id: 'debole:' + arg, tipo: 'debole', arg, titolo: 'Sotto-step ' + arg + ' debole',
                    motivo: pct(ok, n) + ' % di risposte giuste su ' + n + ' tentativi.', peso: 80 + Math.round(60 - 100 * ok / n),
                    regola: 'Sotto-step ' + arg + ': aggiungi almeno una scheda in più, con più domande L3 (trabocchetti) e confutazioni esplicite.' });
            const ill = xs.filter(s => !s.aperta).filter(s => s.caso === 'illusione_competenza' || (s.tag || []).includes('illusione_competenza') ||
                (s.log || []).some(t => !t.corretto && t.certezza === 3)).length;
            if (ill >= 2)
                voci.push({ id: 'illusione:' + arg, tipo: 'illusione', arg, titolo: 'Sicurezza mal riposta nel sotto-step ' + arg,
                    motivo: ill + ' domande sbagliate dicendo «sicuro».', peso: 70 + ill,
                    regola: 'Sotto-step ' + arg + ': ci sono risposte sbagliate date con sicurezza; aggiungi coppie gemelle (G1, G2…) e trabocchetti L3 sui punti che sembrano facili.' });
            const rip = xs.filter(s => typeof s.ease === 'number' && (s.reps || 0) >= 1);
            if (rip.length >= 3) {
                const e = rip.reduce((a, s) => a + s.ease, 0) / rip.length;
                if (e <= 2.0)
                    voci.push({ id: 'oblio:' + arg, tipo: 'oblio', arg, titolo: 'Il sotto-step ' + arg + ' si dimentica in fretta',
                        motivo: 'Facilità media dei ripassi ' + e.toFixed(1).replace('.', ',') + ' su ' + rip.length + ' domande (2,5 = normale).', peso: 50,
                        regola: 'Sotto-step ' + arg + ': più domande di richiamo (L1–L2) sugli stessi concetti, formulate in modi diversi.' });
            }
        }
        const conf = [];
        for (const s of stat)
            if (s.scelte && !s.aperta && !/^g-/.test(s.qid))
                for (const [scelta, volte] of Object.entries(s.scelte))
                    if (volte >= 2 && scelta.trim())
                        conf.push({ s, scelta, volte });
        conf.sort((a, b) => b.volte - a.volte || (a.s.qid < b.s.qid ? -1 : a.s.qid > b.s.qid ? 1 : 0) || (a.scelta < b.scelta ? -1 : 1));
        for (const c of conf.slice(0, MAX_CONFUSIONI)) {
            const arg = argomentoDaSk(c.s.sk), dove = c.s.testo ? 'a «' + taglia(c.s.testo) + '»' : 'nel sotto-step ' + arg;
            voci.push({ id: 'confusione:' + c.s.qid + ':' + taglia(c.scelta).slice(0, 24), tipo: 'confusione', arg, titolo: 'Idea sbagliata ricorrente (sotto-step ' + arg + ')',
                motivo: 'Risposta sbagliata «' + taglia(c.scelta) + '» scelta ' + c.volte + ' volte.', peso: 60 + c.volte,
                regola: 'Smonta l\'idea sbagliata: ' + dove + ' si risponde spesso «' + taglia(c.scelta) + '». Aggiungi 2 domande con questa risposta come distrattore e confutazione esplicita.' });
        }
        const tL1 = stat.filter(s => s.livello === 1).flatMap(s => (s.log || []).map(t => t.ms).filter(ms => ms > 0));
        if (tL1.length >= 8) {
            const m = mediana(tL1);
            if (m > 25000)
                voci.push({ id: 'tempo:L1', tipo: 'tempo', titolo: 'Domande di base lente', motivo: 'Mediana ' + Math.round(m / 1000) + ' s per una domanda L1 (su ' + tL1.length + ' risposte).', peso: 40,
                    regola: 'Domande L1 brevi: testo sotto le 25 parole, una sola idea per domanda.' });
        }
        const tutti = stat.flatMap(s => s.log || []).filter(t => t && t.ts && !isNaN(Date.parse(t.ts))).sort((a, b) => Date.parse(a.ts) - Date.parse(b.ts));
        const sessioni = [];
        for (const t of tutti) {
            const u = sessioni[sessioni.length - 1];
            if (u && Date.parse(t.ts) - Date.parse(u[u.length - 1].ts) <= 20 * 60000)
                u.push(t);
            else
                sessioni.push([t]);
        }
        const cali = [];
        for (const s of sessioni) {
            if (s.length < 12)
                continue;
            const base = s.slice(0, 8), acc0 = base.filter(t => t.corretto).length / 8, ms0 = mediana(base.map(t => t.ms).filter(x => x > 0));
            for (let i = 8; i + 5 <= s.length; i++) {
                const w = s.slice(i, i + 5), acc = w.filter(t => t.corretto).length / 5, ms = mediana(w.map(t => t.ms).filter(x => x > 0));
                if (acc < acc0 - 0.25 || (ms0 > 0 && ms > 1.6 * ms0)) {
                    const primo = w.findIndex(t => !t.corretto);
                    cali.push(i + (primo >= 0 ? primo : 0));
                    break;
                }
            }
        }
        if (cali.length >= 2) {
            const n = Math.round(mediana(cali));
            voci.push({ id: 'concentrazione', tipo: 'concentrazione', titolo: 'La concentrazione cala dopo circa ' + n + ' domande',
                motivo: 'Mediana su ' + cali.length + ' sessioni: fai una pausa breve ogni ' + n + ' domande.', peso: 20 });
        }
        const FASCE = ['notte', 'mattina', 'pomeriggio', 'sera'];
        const perF = FASCE.map(() => ({ n: 0, ok: 0 }));
        for (const t of tutti) {
            const f = perF[Math.floor(new Date(t.ts).getHours() / 6)];
            f.n++;
            if (t.corretto)
                f.ok++;
        }
        const valide = perF.map((f, i) => ({ i, n: f.n, p: f.n ? f.ok / f.n : 0 })).filter(f => f.n >= 10).sort((a, b) => b.p - a.p || a.i - b.i);
        if (valide.length >= 2) {
            const su = valide[0], giu = valide[valide.length - 1];
            if (su.p - giu.p >= 0.15)
                voci.push({ id: 'orario', tipo: 'orario', titolo: 'Rendi di più di ' + FASCE[su.i],
                    motivo: FASCE[su.i] + ' ' + Math.round(100 * su.p) + ' % · ' + FASCE[giu.i] + ' ' + Math.round(100 * giu.p) + ' % di risposte giuste.', peso: 15 });
        }
        const mg = dati.minutiGiorno;
        if (typeof mg === 'number' && mg > 0)
            voci.push({ id: 'studio', tipo: 'studio', titolo: 'Circa ' + Math.round(mg) + ' minuti nei giorni di studio',
                motivo: 'Media degli ultimi 14 giorni in cui hai studiato.', peso: 10 });
        voci.sort((a, b) => b.peso - a.peso || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
        return { materia: o.materia, step, voci, tentativi, insufficiente: tentativi < MIN_ARG };
    }
    function regole(d, escluse = []) {
        const via = new Set(escluse);
        return d.voci.filter(v => v.regola && !via.has(v.id)).slice(0, MAX_REGOLE).map(v => v.regola);
    }
    function testo(d, r) {
        const L = ['Dossier — ' + d.materia + (d.step ? ' · step ' + d.step : ' · tutta la materia') + ' (' + d.tentativi + ' risposte)'];
        if (d.insufficiente)
            L.push('Dati insufficienti: servono più quiz fatti in app perché il dossier dica qualcosa.');
        for (const v of d.voci)
            L.push('• ' + v.titolo + ' — ' + v.motivo + (v.regola ? '' : ' (solo per te)'));
        L.push('All\'AI vanno ' + (r.length === 1 ? '1 regola.' : r.length + ' regole.'));
        return L.join('\n');
    }
    function controllaPrivacy(t, ctx = {}) {
        const s = String(t || ''), basso = s.toLowerCase(), out = new Set();
        if (/[\w.+-]+@[\w-]+\.[\w.-]+/.test(s))
            out.add('Contiene un\'email.');
        const email = String(ctx.email || '').toLowerCase();
        if (email) {
            const loc = email.split('@')[0];
            if (basso.includes(email) || (loc.length >= 4 && basso.includes(loc)))
                out.add('Contiene l\'email dell\'account (o una sua parte).');
        }
        const nome = String(ctx.nome || '').trim().toLowerCase();
        if (nome.length >= 3 && basso.includes(nome))
            out.add('Contiene il nome dell\'account.');
        if ((ctx.dispositivo && s.includes(ctx.dispositivo)) || /\bdev-[a-z0-9]{6,}/i.test(s))
            out.add('Contiene l\'id del dispositivo.');
        if (/\b\d{4}-\d{2}-\d{2}\b/.test(s) || /\b\d{1,2}\/\d{1,2}\/\d{2,4}\b/.test(s))
            out.add('Contiene una data.');
        if (/\b([01]?\d|2[0-3]):[0-5]\d\b/.test(s))
            out.add('Contiene un\'ora esatta.');
        for (const f of ctx.nomiFile || []) {
            const x = String(f || '').toLowerCase(), senza = x.replace(/\.[a-z0-9]{2,5}$/, '');
            if (senza.length >= 5 && basso.includes(senza)) {
                out.add('Contiene il nome di un file.');
                break;
            }
        }
        if (/(?:\+|\b00)\d{2}[\s.-]?\d{2,4}[\s.-]?\d{5,8}\b/.test(s) || /\b3\d{2}[\s.-]?\d{6,7}\b/.test(s))
            out.add('Contiene un numero di telefono.');
        return [...out];
    }
    return { argomentoDaSk, nelloStep, calcola, regole, testo, controllaPrivacy };
})();

const MasterPrompt = (() => {
    function paginaLeggibile(t) {
        const s = String(t || '').replace(/\s+/g, ' ').trim();
        if (s.length < 200)
            return false;
        const lettere = (s.match(/[A-Za-zÀ-ÿ]/g) || []).length;
        return lettere / s.replace(/ /g, '').length >= 0.6;
    }
    function indiceLettura(testi) {
        const campione = testi.length, leggibili = testi.filter(paginaLeggibile).length;
        const pct = campione ? Math.round(100 * leggibili / campione) : 0;
        const media = campione ? Math.round(testi.reduce((a, t) => a + String(t || '').trim().length, 0) / campione) : 0;
        return { campione, leggibili, pct, media, giudizio: pct >= 85 ? 'testo pieno' : pct >= 50 ? 'parziale' : 'scansione' };
    }
    function pagineCampione(totale, k = 24) {
        if (totale <= k)
            return Array.from({ length: totale }, (_, i) => i + 1);
        const out = new Set();
        for (let i = 0; i < k; i++)
            out.add(1 + Math.round(i * (totale - 1) / (k - 1)));
        return [...out];
    }
    const segmentoDa = (nome) => MappaPagine.segmentoDa(nome);
    const nomeLibro = (nome) => MappaPagine.nomeLibro(nome);
    function numeroStampato(t) {
        const righe = String(t || '').split(/\n+/).map(r => r.trim()).filter(Boolean);
        const bordi = righe.slice(0, 3).concat(righe.slice(-3)).filter(r => r.length <= 60);
        const out = [];
        for (const r of bordi) {
            const m = /^(\d{1,4})(?:\s|$)/.exec(r) || /(?:^|\s)(\d{1,4})$/.exec(r);
            if (m)
                out.push(Number(m[1]));
        }
        return out;
    }
    function stimaOffset(campioni) {
        const voti = new Map();
        for (const c of campioni) {
            const visti = new Set();
            for (const n of numeroStampato(c.testo)) {
                const d = c.pdf - n;
                if (d >= 0 && d <= 60 && !visti.has(d)) {
                    visti.add(d);
                    voti.set(d, (voti.get(d) || 0) + 1);
                }
            }
        }
        let best = null, nb = 0;
        voti.forEach((v, d) => { if (v > nb || (v === nb && best !== null && d < best)) {
            best = d;
            nb = v;
        } });
        return best !== null && nb >= 3 && nb >= 0.3 * campioni.length ? best : null;
    }
    const slug = (s) => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z]+/g, '');
    function prossimo(ids, prefisso) {
        const re = new RegExp('(?:^|-)' + prefisso.replace(/[.]/g, '\\.') + '-(\\d{3})$');
        let max = 0;
        for (const id of ids) {
            const m = re.exec(String(id));
            if (m)
                max = Math.max(max, Number(m[1]));
        }
        return { primo: max + 1, scheda: Math.ceil(max / 18) + 1 };
    }
    const RANGE_SCHEDE = { leggera: [10, 14], standard: [18, 25], intensa: [24, 30] };
    const SEQUENZA_LIVELLI = [1, 1, 2, 1, 2, 2, 3, 1, 2, 3, 2, 4, 1, 3, 2, 4, 3, 4];
    const CHIAVI_V3 = ['livello', 'gemella', 'tipoItem', 'erroreTipico', 'concetto', 'domanda', 'opzioni', 'spiegazione', 'spiegazioneDistrattori', 'distractorTypes', 'fonte'];
    function regolaArchetipo(arch, materia) {
        const m = slug(materia);
        if (arch === 'stem_calcolo')
            return 'Q-E. Materia di calcolo: ogni scheda "Problemi su …" ha numeri che tornano; grafici (P–V, v–t, s–t, funzioni) descritti a parole; formula inversa e unità SI sempre esplicite.';
        if (arch === 'umanistico_storico')
            return 'Q-E. Materia umanistica: niente nozionismo di sole date; usa cause → eventi → conseguenze, confronti tra autori/correnti, passi di fonti da interpretare, cronologie relative.';
        if (arch === 'giuridico_economico')
            return 'Q-E. Materia giuridico-economica: regola + eccezione, casi pratici, articoli/norme citati con precisione; distrattori da norme vicine o eccezioni dimenticate.';
        if (arch === 'lingue_letteratura')
            return 'Q-E. Lingue/letteratura: grammatica e lessico SEMPRE in contesto (frasi intere), analisi di brevi passi; distrattori da falsi amici, accordi, tempi verbali.';
        if (arch === 'informatica_coding')
            return 'Q-E. Informatica: frammenti di codice brevi inline, «cosa stampa», complessità, casi limite; distrattori da off-by-one, tipi, precedenza degli operatori.';
        if (m.startsWith('biolog'))
            return 'Q-E. BIOLOGIA: niente domande su tabelle; usa strutture, processi, fasi, meccanismi, casi clinici.';
        if (m.startsWith('chimic') || m.startsWith('fisic'))
            return 'Q-E. ' + materia.toUpperCase() + ': dove serve, domande su grafici (P–V, v–t, curve di riscaldamento, energia di reazione) descritti a parole; problemi con numeri che tornano.';
        return 'Q-E. Scienze sperimentali: meccanismi, processi, esperimenti e casi clinici/applicativi; niente domande su tabelle da memorizzare.';
    }
    const conCalcoli = (arch, materia) => arch === 'stem_calcolo' || arch === 'informatica_coding' || /^(chimic|fisic)/.test(slug(materia));
    function registro(tono) {
        if (tono === 'semplice_esempi')
            return 'Registro delle spiegazioni: semplice, frasi brevi, un esempio concreto per concetto.';
        if (tono === 'didattico_chiaro')
            return 'Registro delle spiegazioni: didattico e chiaro, termini tecnici spiegati alla prima occorrenza.';
        return 'Registro delle spiegazioni: tecnico-accademico, terminologia del manuale.';
    }
    function rigaLibro(l) {
        const segs = l.segmenti || l.pdf.some(p => segmentoDa(p) !== null);
        const parti = [' - ' + l.nome + ' (' + l.pdf.length + ' PDF' + (segs ? ' a segmenti: il numero nel nome è la pagina PDF assoluta di inizio' : '') + ').'];
        const tratti = l.mappa && l.mappa.tratti.length ? l.mappa.tratti : typeof l.offset === 'number' ? [{ pdfDa: l.offset + 1, pdfA: MappaPagine.APERTO, stampDa: 1 }] : [];
        if (tratti.length)
            parti.push('Pagine (misurate dall\'app): ' + tratti.map(t => {
                const fine = t.pdfA >= MappaPagine.APERTO ? '' : '–' + MappaPagine.aStampata({ fonte: 'mano', tratti: [t], affidabilita: 'esatta' }, t.pdfA);
                return 'stampate ' + t.stampDa + fine + ' = PDF ' + t.pdfDa + (fine ? '–' + t.pdfA : ' in poi');
            }).join('; ') + (segs ? '; dentro un segmento: pagina = PDF assoluta − inizio segmento + 1' : '') + '. Cita SEMPRE la pagina stampata.');
        else
            parti.push('Pagine stampate non misurate: nella citazione scrivi capitolo e paragrafo (es. [[Manuale, cap. 3, par. 3.2]]), senza numero di pagina.');
        const r = l.lettura;
        if (r) {
            parti.push('Indice di lettura ' + r.pct + '% (' + r.leggibili + '/' + r.campione + ' pagine campione con testo).');
            if (r.giudizio === 'parziale')
                parti.push('Alcune pagine sono immagini: cita SOLO pagine di cui hai letto un passaggio chiaro; per il resto usa slide o un\'altra pagina dello stesso argomento.');
            if (r.giudizio === 'scansione')
                parti.push('È una SCANSIONE senza testo: leggi le pagine come immagini e verifica a vista ogni pagina citata; se non ci riesci scrivi «BLOCCO: <libro, pagine>» invece di inventare.');
        }
        return parti.join(' ');
    }
    const SBARRA = '==========================================================';
    const sezione = (S, t) => S.push('', SBARRA, t, SBARRA);
    const elenco = (xs, max = 12) => xs.slice(0, max).map(x => '«' + x + '»').join(', ') + (xs.length > max ? ' e altri ' + (xs.length - max) : '');
    function base(o) {
        const mat = String(o.materia || 'Materia').trim(), ms = slug(mat) || 'materia', cod = String(o.codice || mat.charAt(0)).toUpperCase();
        const step = String(o.step || '1.1').trim(), arch = o.archetipo || 'scienze_sperimentali';
        return { mat, ms, cod, step, pref: ms + '-' + step, ud: o.unita || 'UD' + step.split('.')[0], arch };
    }
    const RUOLO = 'Sei l\'architetto didattico e neuroscientifico dell\'app di studio «il-mio-calendario». Lavori in AUTONOMIA: nessuno allungherà o correggerà il tuo output a mano (un controllo automatico scarta ciò che non rispetta il formato). Quantità e qualità qui sotto sono obbligatorie. Tutto in italiano, niente chiacchiere.';
    const rigaMateria = (o) => { const b = base(o); return ' - Materia: ' + b.mat + ' (codice ' + b.cod + ', id in minuscolo «' + b.ms + '») · archetipo: ' + (o.etichettaArchetipo || b.arch) + '.'; };
    function righeStudente(o, classico = false) {
        const S = [];
        if (o.dossier && o.dossier.length)
            S.push(' - Dossier dello studente (calcolato dall\'app sui suoi quiz, già deciso: ' + (classico ? 'applica queste regole senza ricalcolare nulla' : 'applica queste regole così come sono') + '):', ...o.dossier.map(r => '   • ' + r));
        else if (o.puntiDeboli && o.puntiDeboli.length)
            S.push(' - Punti deboli misurati dall\'app (risposte corrette < 60%): ' + o.puntiDeboli.join('; ') + '. Dedica a questi argomenti almeno una scheda in più, con più L3 (trabocchetti) e confutazioni molto esplicite.');
        if (o.note)
            S.push(' - Richieste dello studente: ' + o.note);
        return S;
    }
    const COMPATIBILITA = [
        ' - «📥 Importa quiz da Drive» legge i .json nelle cartelle che finiscono in «quiz»: domanda → testo, opzioni → 4 risposte (la corretta la scrivi SEMPRE in `opzioni[0]`, l\'app la sposta in una posizione bilanciata), ' +
            'spiegazione → correzione passo-passo divisa nelle sezioni COSA CHIEDE / CONCETTO E MECCANISMO / IN SINTESI, fonte → riferimento, livello (NUMERO 1–4) → livello di Bloom.',
        ' - L\'app MESCOLA le opzioni: per questo le confutazioni vanno in `spiegazioneDistrattori` (l\'app le mostra accanto all\'opzione scelta) e le lettere dentro `spiegazione` le riscrive l\'app dopo aver mescolato.',
        ' - «Allenamento Neuro»: certezza 1/2/3 dopo ogni risposta; sicuro+sbagliato = illusione di competenza → la domanda torna oggi in «Quiz da rifare» con la confutazione del distrattore scelto e il tuo `erroreTipico`.',
        ' - Interleaving per step e livello; coppie gemelle (`gemella`) e `distractorTypes` alimentano trabocchetti e statistiche.',
        ' - ID, step, sotto-step, posizione dell\'esatta, conteggi e controlli li fa l\'app: tu scrivi SOLO il contenuto. Reimportare aggiorna, non duplica.'
    ];
    function fonti(o, intro) {
        const { mat } = base(o), quiz = o.quizEsistenti || [], slide = o.slide || [], vietati = o.vietati || [], libri = o.libri || [];
        const S = [intro];
        let k = 1;
        if (quiz.length)
            S.push(' ' + (k++) + '. Quiz già esistenti (non duplicare argomenti già coperti): ' + elenco(quiz) + '.');
        else
            S.push(' ' + (k++) + '. La cartella «' + mat + ' quiz», se esiste, per sapere cosa è già coperto.');
        if (o.guide && o.guide.length)
            S.push(' ' + (k++) + '. Syllabus, programma e appelli d\'esame come MODELLO di stile, difficoltà e trabocchetti: ' + elenco(o.guide) + '.');
        if (slide.length)
            S.push(' ' + (k++) + '. Slide e dispense dei docenti: ' + elenco(slide) + '.');
        if (o.indici && o.indici.length)
            S.push(' ' + (k++) + '. Indici dei libri (per trovare capitoli e pagine): ' + elenco(o.indici) + '.');
        S.push(' ' + (k++) + '. Il libro di testo, solo le pagine dello step (le trovi dall\'indice).');
        if (vietati.length)
            S.push('VIETATO usare come fonte: ' + elenco(vietati) + ' (eserciziari commerciali).');
        S.push('Se un file non è apribile o un PDF è troncato: NON inventare. Scrivi «BLOCCO: <file/capitolo non leggibile>» e fermati.');
        if (libri.length) {
            S.push('', 'MAPPA LIBRI E PAGINE — misurata dall\'app:');
            libri.forEach(l => S.push(rigaLibro(l)));
        }
        return S;
    }
    function regoleScheda(o, calcoli, v4 = false) {
        const { mat, arch } = base(o);
        return [v4 ? ' - 1 SCHEDA = 18 domande dei tipi nella SEQUENZA decisa dall\'app (sotto); le mcq con ESATTAMENTE 4 opzioni. Ogni scheda copre un solo microstep e contiene tutti e 4 i livelli.'
                : ' - 1 SCHEDA = 18 domande a risposta multipla con ESATTAMENTE 4 opzioni; ogni scheda copre un solo microstep e contiene tutti e 4 i livelli.',
            ' - NON scrivere id, stepId, sottoStep, esatta, livelloCognitivo, sourceRef: li aggiunge l\'app.',
            '', 'LIVELLI — segui questa SEQUENZA per le 18 domande di ogni scheda (1ª, 2ª, … 18ª): ' + SEQUENZA_LIVELLI.join(', ') + '.',
            ' - 1 richiamo attivo · 2 applicazione · 3 trabocchetto (illusione di competenza) · 4 sintesi trasversale / caso.',
            ' - Coppie gemelle: due domande su concetti speculari, in schede diverse, con la stessa etichetta `"gemella": "G1"` (poi G2, G3…); circa 1 coppia ogni 3 schede.',
            ' - `erroreTipico` sempre valorizzato: l\'errore di ragionamento dietro il distrattore principale.',
            ' - `concetto`: 2–5 parole, il concetto che la domanda verifica; da 3 a 6 concetti per scheda, scritti SEMPRE uguali per le domande sullo stesso concetto (l\'app ne misura la padronanza).',
            '', 'REGOLE DI QUALITÀ (il controllo automatico le verifica)',
            ' Q-A. La risposta corretta va SEMPRE in `opzioni[0]`: la posizione la sceglie l\'app.',
            ' Q-B. La corretta NON deve essere la più lunga: scrivila breve e allunga i distrattori.',
            ' Q-C. Distrattori plausibili, ognuno nato da un errore preciso; il testo della corretta non deve stare dentro un distrattore. Mai «tutte/nessuna delle precedenti».',
            ' Q-D. Nessun duplicato o quasi-duplicato, né nello step né rispetto a ciò che esiste già. Stile = appello vero.',
            ' ' + regolaArchetipo(arch, mat),
            ' Q-F. Italiano corretto; pedici/apici come `_{2}` e `^{2}`; risultati numerici semplici con unità SI.',
            calcoli,
            '', 'CAMPO `spiegazione`' + (v4 ? ' delle mcq' : '') + ' (lunga e completa, almeno un paragrafo pieno; nei calcoli tutti i passaggi), con queste etichette ESATTE in maiuscolo:',
            ' COSA CHIEDE: … CONCETTO E MECCANISMO: … RISPOSTA ESATTA: A) «testo» … PERCHÉ GLI ALTRI NO: B) … C) … D) … IN SINTESI: … [[Manuale, p. X]]',
            ' Scrivi le lettere come se la corretta fosse A (cioè `opzioni[0]`): l\'app le riscrive dopo aver mescolato. La citazione [[…]] è uguale a `fonte`.',
            ' VIETATO «p. da verificare» o pagine inventate: se non hai letto la pagina, «BLOCCO: …» e non consegnare quella scheda.'];
    }
    const ESEMPIO = '{"scheda":"S01","categoria":"prioritaria","livello":1,"tipoItem":"richiamo_attivo_…","erroreTipico":"Scambiare … con …","concetto":"…",' +
        '"domanda":"…?","opzioni":["risposta corretta, non la più lunga","distrattore plausibile e dettagliato","distrattore plausibile e dettagliato","distrattore plausibile e dettagliato"],' +
        '"spiegazione":"COSA CHIEDE: … CONCETTO E MECCANISMO: … RISPOSTA ESATTA: A) «…». PERCHÉ GLI ALTRI NO: B) … C) … D) … IN SINTESI: … [[Manuale, p. X]]",' +
        '"spiegazioneDistrattori":["perché B è sbagliata …","perché C è sbagliata …","perché D è sbagliata …"],"distractorTypes":["confusione_…","inversione_…","caso_limite_…"],"fonte":"[[Manuale, p. X]]"}';
    const AUTOVERIFICA = [' [ ] Livelli nell\'ordine della sequenza; la corretta in opzioni[0], breve, non contenuta in un distrattore.',
        ' [ ] Ogni spiegazione ha le 5 etichette, è completa, ha RISPOSTA ESATTA: A) e la citazione [[…]] uguale a `fonte`.',
        ' [ ] JSON valido: doppi apici, nessuna virgola finale; nessuna pagina «da verificare».'];
    function costruisci(o) {
        const { mat, ms, cod, step, pref, ud, arch } = base(o), [smin, smax] = RANGE_SCHEDE[o.intensita || 'standard'];
        const pm = o.perMessaggio === 1 ? 1 : 2, nx = prossimo(o.idEsistenti || [], pref);
        const blocchi = smax <= 14 ? '2–3' : '3–4', durata = smax <= 14 ? '~95–140' : '~185–190';
        const S = [];
        const sez = (t) => sezione(S, t);
        S.push('REGOLA ZERO — UNICO OUTPUT CONSENTITO (prevale su tutto)', 'Il TUO UNICO PRODOTTO sono blocchi ```json scritti qui in chat: le SCHEDE DI QUIZ e, alla fine dello step, il blocco di CHIUSURA (sotto-schede BRAC, ripassi, righe calendario). L\'app ricostruisce tutto da sola quando il file viene importato.', 'NON PRODURRE MAI: teoria, riassunti, dispense, mappe, formulari, file (.docx/.pdf/.html…), mini-app. Se stai per scriverne, fermati e torna alle schede.', 'Prima risposta: esegui subito la Fase 1 (tabella + righe calendario) e poi la prima consegna di schede, senza introduzioni.');
        S.push('', 'RUOLO', RUOLO, registro(o.tono || 'tecnico_accademico'));
        sez('TARGET (già compilato dall\'app)');
        S.push(rigaMateria(o), ' - Step: ' + step + (o.titolo ? ' «' + o.titolo + '»' : '') + ' · unità ' + ud + ' · data: ' + (o.data || 'da definire') + '.', ' - Schede: ' + smin + '–' + smax + ' (1 scheda = 18 domande) raggruppate in ' + blocchi + ' sotto-schede BRAC da 45–50 min (' + durata + ' min in tutto).', ' - Prima scheda: S' + String(nx.scheda).padStart(2, '0') + (nx.primo > 1 ? ' (le schede precedenti esistono già: non riscriverle)' : '') + '.');
        S.push(...righeStudente(o, true));
        sez('COMPATIBILITÀ CON L\'APP — COSA FA L\'APP DEI TUOI QUIZ');
        S.push(...COMPATIBILITA);
        sez('FASE 0 — ALLINEAMENTO (a ogni nuova chat)');
        S.push(...fonti(o, 'Leggi sul Drive collegato, in quest\'ordine:'));
        sez('FASE 1 — ANALISI AUTONOMA DELLO STEP (senza chiedere approvazione)');
        S.push(' P1. Analizza l\'argomento da syllabus, libro, slide e appelli.', ' P2. Stabilisci i MICROSTEP (' + step + '.1, ' + step + '.2, …) che coprono tutto lo step senza sovrapposizioni e senza duplicare ciò che esiste già.', ' P3. Per OGNI microstep decidi quante schede servono in base ai suoi ambiti: numero NON uniforme, minimo 2, 3–4 se ha molti ambiti.');
        if (conCalcoli(arch, mat))
            S.push(' P4. Dove compare una formula, un rapporto o un calcolo: schede dedicate «Problemi su …» OLTRE a quelle teoriche.');
        S.push(' P5. Verifica la copertura di ogni microstep e riempi i buchi.', ' P6. Dividi le schede in PRIORITARIE (~70%) e RAFFINAMENTO (~30%).', ' Soglia obbligatoria: ' + smin + '–' + smax + ' schede in tutto. Raggruppa i microstep in ' + blocchi + ' SOTTOSCHEDE = blocchi BRAC da 45–50 min.', ' Output della Fase 1 (primo messaggio, poi procedi): a) righe calendario `' + cod + '|' + ud + '|ARGOMENTO|N|' + step + '|' + (o.data || 'da definire') + '`; b) tabella microstep → n. schede → prioritarie/raffinamento → pagine del libro → sotto-scheda; c) totale schede e domande.');
        sez('FASE 2 — GENERAZIONE A SCHEDE');
        S.push(...regoleScheda(o, ' Q-G. Ogni calcolo deve tornare: ricalcola e verifica l\'ordine di grandezza prima di consegnare.'));
        sez('FASE 3 — CONSEGNA (niente troncamenti)');
        S.push(' - Un messaggio = ' + (pm === 2 ? '2 schede (36 domande); se il limite di output tronca il JSON, scendi a 1 scheda' : '1 scheda (18 domande)') + '. MAI accorciare spiegazioni o ridurre domande.', ' - Formato di ogni messaggio:', '   1. `STEP ' + ms + ' ' + step + ' · SCHEDA <n>' + (pm === 2 ? ' e <n+1>' : '') + ' di <N> · microstep <x.y.z>`', '   2. UN SOLO blocco ```json valido (doppi apici, zero virgole finali, nessun commento): { "formato": "quiz-v3", "parte": "' + pref + '-s<n>' + (pm === 2 ? '-<n+1>' : '') + '", "quiz": [ … ] } con `"scheda": "S<n>"` e `"categoria": "prioritaria"|"raffinamento"` in ogni domanda', '      Campi di ogni domanda: ' + CHIAVI_V3.join(', ') + ' (gemella solo se fa parte di una coppia).', '      livello = NUMERO 1–4 dalla sequenza; spiegazioneDistrattori e distractorTypes = 3 stringhe ciascuno, per opzioni[1], [2], [3].', '   3. `STATO: schede consegnate X/N — prossimo: <microstep>. Scrivi "avanti".`', ' - Dopo «avanti» consegni le schede successive: niente riassunti né conferme.', ' - Ultimo messaggio dello step: blocco ```json di CHIUSURA:', '   { "meta": { "schemaVersion": 2, "materia": "' + mat + '", "codiceMateria": "' + cod + '", "unita": "' + ud + '", "stepId": "' + pref + '", "sottoStep": "' + step + '", "titolo": "…", "archetipo": "' + arch + '", "fonti": [ … ] },', '     "programmaCalendario": { "formatoGeneraMjs": [ "' + cod + '|' + ud + '|…|N|' + step + '|…" ], "pianoStrutturato": { "materiaCodice": "' + cod + '", "step": "' + step + '", "origine": "ai_neuro", "durataTotaleMin": N, "blocchiBRAC": N,', '       "sottoSchede": [ { "codice": "' + step + '.<k>", "titolo": "…", "microstep": ["…"], "durataMin": 45|50, "wakefulRestMin": 12, "schedePrioritarie": ["' + pref + '-S01"], "schedeRaffinamento": ["…"], "fonte": "[[Manuale, pp. …]]" } ],', '       "ancoraggiRipassoFSRS": [ { "intervallo": "+1g", "target": [ID scheda], "livello": "L3" }, { "intervallo": "+3g", "target": [ID scheda], "livello": "L3-L4" }, { "intervallo": "+7g", "target": [ID scheda], "livello": "Raffinamento" } ] } } }', '   Ogni scheda compare in esattamente una sotto-scheda. Il file si chiama `' + ms + '_' + step.replace(/\./g, '_') + '_quiz_e_calendario.json` e va nella cartella «' + mat + ' quiz».');
        if (o.tabella) {
            S.push('');
            S.push(o.tabella);
        }
        if (o.gem)
            S.push('', 'Se le istruzioni del Gem chiedono id, esatta o conteggi (regole vecchie), valgono QUESTE: formato quiz-v3, giusta in opzioni[0].');
        sez('ESEMPIO DI FORMATO (non copiarne il contenuto: imita struttura e livello di dettaglio)');
        S.push(ESEMPIO);
        sez('AUTOVERIFICA PRIMA DI OGNI CONSEGNA');
        S.push(...AUTOVERIFICA, 'Non contare e non riepilogare: i conteggi e i controlli li fa l\'app. Parti ora dalla FASE 0.');
        return S.join('\n');
    }
    function costruisciPiano(o, programmaDidattico = false) {
        const { mat, step, arch } = base(o), [smin, smax] = RANGE_SCHEDE[o.intensita || 'standard'];
        const blocchi = smax <= 14 ? '2–3' : '3–4';
        const S = [];
        S.push('REGOLA ZERO — UNICO OUTPUT CONSENTITO (prevale su tutto)', 'Il TUO UNICO PRODOTTO è il PIANO dello step: UN SOLO blocco ```json in formato piano-v1 (oppure le righe @B / COPRE descritte sotto). Niente domande in questo messaggio: le schede le chiederà l\'app dopo, una alla volta.', 'NON PRODURRE MAI: teoria, riassunti, tabelle di ore, date, righe di calendario, file. Rispondi subito con il piano, senza introduzioni.');
        S.push('', 'RUOLO', RUOLO);
        sezione(S, 'TARGET (già compilato dall\'app)');
        S.push(rigaMateria(o), ' - Step: ' + step + (o.titolo ? ' «' + o.titolo + '»' : '') + '.', ' - Schede: ' + smin + '–' + smax + ' in tutto (1 scheda = 18 domande, scritte dopo), raggruppate in ' + blocchi + ' blocchi di studio da 45–50 min.');
        S.push(...righeStudente(o));
        sezione(S, 'FASE 0 — ALLINEAMENTO');
        S.push(...fonti(o, 'Leggi sul Drive collegato, in quest\'ordine:'));
        sezione(S, 'FASE 1 — PIANO DELLO STEP (senza chiedere approvazione)');
        S.push(' P1. Analizza l\'argomento da syllabus, libro, slide e appelli.', ' P2. Stabilisci i MICROSTEP (' + step + '.1, ' + step + '.2, …) che coprono tutto lo step senza sovrapposizioni e senza duplicare ciò che esiste già.', ' P3. Per OGNI microstep decidi quante schede servono in base ai suoi ambiti: numero NON uniforme, minimo 2, 3–4 se ha molti ambiti.');
        if (conCalcoli(arch, mat))
            S.push(' P4. Dove compare una formula, un rapporto o un calcolo: schede dedicate «Problemi su …» OLTRE a quelle teoriche.');
        S.push(' P5. Verifica la copertura di ogni microstep e riempi i buchi.', ' P6. Circa il 70% delle schede sono PRIORITARIE, il 30% di RAFFINAMENTO: metti quelle di raffinamento in un blocco a parte il cui titolo inizia con «Raffinamento».', ' P7. Raggruppa le schede in ' + blocchi + ' BLOCCHI da 45–50 min; numera le schede S1, S2, … nell\'ordine di studio (l\'app controlla e sistema la numerazione).');
        sezione(S, 'FORMATO DEL PIANO');
        S.push('JSON (preferito):', '{ "formato": "piano-v1", "blocchi": [ { "codice": "' + step + '", "titolo": "<argomento del blocco>", "copre": [ { "schede": ["S1", "S2"], "micro": ["' + step + '.1"] }, { "schede": ["S3"], "micro": ["' + step + '.2", "' + step + '.3"] } ] },', '  { "codice": "' + step + '", "titolo": "Raffinamento – <argomento>", "copre": [ { "schede": ["S9"], "micro": ["' + step + '.1"] } ] } ] }', ...(programmaDidattico ? [
            'Nel JSON aggiungi «programma»: { "step": { "obiettivo": "…", "prerequisiti": [] }, "microstep": { "' + step + '.1": { "titolo": "…", "descrizione": "…", "obiettivi": [], "concetti": [], "esclusi": [], "prerequisiti": [], "difficolta": 3, "verificaMin": 5, "metodi": ["fonte", "quiz"], "completamento": "…" } } }.',
            'Usa solo codici del piano o prerequisiti documentati. Difficoltà da 1 a 5, verificaMin è una stima. I metodi ammessi sono fonte, quiz, carte, appunto, richiamo, errori e diagnostico. Ometti dati che non puoi motivare con le fonti.',
        ] : []), 'Oppure a righe (una riga @B per blocco, una COPRE per gruppo di schede):', '@B ' + step + ' | <argomento del blocco>', 'COPRE S1 S2 | ' + step + '.1', 'COPRE S3 | ' + step + '.2 ' + step + '.3', ' - Ogni scheda copre un solo microstep principale (il primo elencato) e compare una sola volta.', ' - Durata, ripassi, date e file finale li calcola l\'app dal piano: non scriverli.');
        return S.join('\n');
    }
    const TIPO_NOME = { mcq: 'risposta multipla', completamento: 'completamento', ordinamento: 'ordinamento', aperta: 'aperta', codice: 'codice' };
    const conAltriTipi = (m) => !!m && Object.keys(m).some(t => t !== 'mcq' && m[t] > 0);
    function trattiTipi(seq, da, a) {
        const out = [];
        for (let i = da; i <= a;) {
            let j = i;
            while (j < a && seq[j] === seq[i - 1])
                j++;
            out.push((i === j ? String(i) : i + '–' + j) + ' ' + TIPO_NOME[seq[i - 1] || 'mcq']);
            i = j + 1;
        }
        return out.join(', ');
    }
    function regoleTipi(m, pa) {
        const seq = ProfiliAI.sequenza(m), c = (t) => m[t] > 0, presenti = Object.keys(TIPO_NOME).filter(c);
        const S = ['', 'TIPI DI DOMANDA — decisi dall\'app; segui questa SEQUENZA di posizioni (1ª, 2ª, … 18ª): ' + trattiTipi(seq, 1, seq.length) + '.'];
        if (pa)
            S.push(' - In questa parte: posizioni ' + pa.da + '–' + pa.a + ': ' + trattiTipi(seq, pa.da, pa.a) + '.');
        S.push(' - Ogni domanda ha `"tipo"`: ' + presenti.map(t => '"' + t + '"').join(' | ') + '.');
        if (c('mcq'))
            S.push(' - mcq: 4 opzioni con la corretta in `opzioni[0]`, come nelle regole qui sopra.');
        if (c('completamento'))
            S.push(' - completamento: in `domanda` il buco è scritto ESATTAMENTE `___` (tre trattini bassi); `risposte` = le risposte accettate (almeno una).');
        if (c('ordinamento'))
            S.push(' - ordinamento: `elementi` = da 3 a 7 voci già nell\'ordine giusto, senza numeri o lettere davanti (le mescola l\'app).');
        if (c('aperta') || c('codice'))
            S.push(' - ' + presenti.filter(t => t === 'aperta' || t === 'codice').join(' e ') + ': `rubrica` = da 2 a 5 punti che una risposta completa deve toccare; `rispostaModello` = la risposta ideale.');
        if (c('codice'))
            S.push(' - codice: anche `linguaggio` = il linguaggio di programmazione (es. "python", "sql").');
        S.push(' - Tipi diversi da mcq: niente `opzioni`, `spiegazioneDistrattori` e `distractorTypes`; `spiegazione` breve che chiude con la citazione [[…]] uguale a `fonte`.');
        return S;
    }
    const ESEMPI_V4 = {
        completamento: '{"scheda":"S01","categoria":"prioritaria","tipo":"completamento","livello":1,"tipoItem":"richiamo_attivo_…","erroreTipico":"Scambiare … con …","domanda":"… ___ …","risposte":["…"],"spiegazione":"… [[Manuale, p. X]]","fonte":"[[Manuale, p. X]]"}',
        ordinamento: '{"scheda":"S01","categoria":"prioritaria","tipo":"ordinamento","livello":2,"tipoItem":"sequenza_…","erroreTipico":"Invertire … e …","domanda":"Metti in ordine …","elementi":["primo","secondo","terzo"],"spiegazione":"… [[Manuale, p. X]]","fonte":"[[Manuale, p. X]]"}',
        aperta: '{"scheda":"S01","categoria":"prioritaria","tipo":"aperta","livello":4,"tipoItem":"sintesi_…","erroreTipico":"Dimenticare …","domanda":"Spiega perché …","rubrica":["punto 1","punto 2","punto 3"],"rispostaModello":"…","spiegazione":"… [[Manuale, p. X]]","fonte":"[[Manuale, p. X]]"}',
        codice: '{"scheda":"S01","categoria":"prioritaria","tipo":"codice","livello":3,"tipoItem":"scrittura_codice_…","erroreTipico":"Off-by-one in …","domanda":"Scrivi una funzione che …","linguaggio":"python","rubrica":["punto 1","punto 2"],"rispostaModello":"…","spiegazione":"… [[Manuale, p. X]]","fonte":"[[Manuale, p. X]]"}',
    };
    function righeMateriale(t, p) {
        const mappa = p && p.pdfDa !== null ? { fonte: 'mano', tratti: [{ pdfDa: p.pdfDa, pdfA: p.pdfA !== null ? p.pdfA : MappaPagine.APERTO, stampDa: p.stampDa }], affidabilita: 'esatta' } : null;
        const stampata = (n) => { if (!mappa)
            return ''; const x = MappaPagine.aStampata(mappa, n); return x !== null && x !== undefined && x !== '' ? ' = p. ' + x : ''; };
        if (!t.pagine.length)
            return ['Materiale non incluso: ' + (t.escluse ? 'il testo del PDF non entra nel limite della tua AI' : t.vuote ? 'le pagine del PDF sono immagini senza testo' : 'il PDF non è disponibile') +
                    '. Scrivi solo ciò che è certo per questo microstep e nella `fonte` metti capitolo e paragrafo, senza numero di pagina: l\'app segna queste citazioni da verificare.'];
        const S = ['Non aprire file: usa SOLO il testo qui sotto, estratto dall\'app dal PDF del libro (' + t.pagine.length + ' pagine, ' + t.caratteri + ' caratteri). Cita la pagina stampata indicata in ogni intestazione.'];
        if (t.escluse)
            S.push('Il testo è TAGLIATO a fine pagina dopo la PDF ' + t.pagine[t.pagine.length - 1].n + ' per stare nel limite della tua AI: scrivi domande solo su ciò che leggi qui.');
        if (t.vuote)
            S.push('Le pagine che nel PDF sono solo immagini non sono incluse: non citarle.');
        for (const pg of t.pagine)
            S.push('', '--- PDF p. ' + pg.n + stampata(pg.n) + ' ---', pg.testo);
        return S;
    }
    const SEGNO_MATERIALE = '\u0000MATERIALE\u0000';
    function costruisciSchede(o, schede, pagine) {
        return promptSchede(o, schede, pagine).testo;
    }
    function promptSchede(o, schede, pagine) {
        const { ms, step, pref } = base(o), l = schede.slice().sort((a, b) => a.n - b.n);
        const v4 = conAltriTipi(o.mix), pa = o.parteAI, fmt = v4 ? 'quiz-v4' : 'quiz-v3';
        const pag = (x) => {
            const p = pagine && pagine[x.micro[0]];
            if (!p)
                return '';
            const pdf = p.pdfDa !== null ? ' (PDF ' + p.pdfDa + (p.pdfA !== null ? '–' + p.pdfA : ' in poi') + ')' : '';
            return ' · ' + (p.stampA !== null ? 'pagine ' + p.stampDa + '–' + p.stampA : 'pagine dalla ' + p.stampDa) + ' del libro' + pdf;
        };
        const conPagine = l.some(x => pag(x));
        const da = l.length ? l[0].n : 1, a = l.length ? l[l.length - 1].n : da;
        const parte = pref + '-s' + da + (a !== da ? '-' + a : ''), sigla = (x) => x.sigla || 'S' + String(x.n).padStart(2, '0');
        const S = [];
        S.push('REGOLA ZERO — UNICO OUTPUT CONSENTITO (prevale su tutto)', 'Il TUO UNICO PRODOTTO è UN SOLO blocco ```json con le SCHEDE DI QUIZ elencate qui sotto, e nient\'altro: niente piano, niente riepiloghi, niente file.', 'NON PRODURRE MAI: teoria, riassunti, dispense, mappe, formulari, file (.docx/.pdf/.html…), mini-app.');
        S.push('', 'RUOLO', RUOLO, registro(o.tono || 'tecnico_accademico'));
        sezione(S, 'TARGET (già compilato dall\'app)');
        S.push(rigaMateria(o), ' - Step: ' + step + (o.titolo ? ' «' + o.titolo + '»' : '') + '.', ' - Schede da scrivere ora (' + l.length + ' × 18 domande):', ...l.map(x => '   • ' + sigla(x) + ' · microstep ' + x.micro.join(', ') + ' · ' + x.categoria + (x.blocco ? ' · blocco «' + x.blocco + '»' : '') + pag(x)));
        if (conPagine)
            S.push(' - Cita solo le pagine indicate per la scheda (numero stampato del libro); il PDF serve a trovarle.');
        if (pa) {
            const id = (x, k) => pref + '-S' + String(x.n).padStart(2, '0') + '-' + String(k).padStart(2, '0');
            S.push(' - PARTE ' + pa.k + ' di ' + pa.N + ': scrivi SOLO le domande dalla ' + pa.da + ' alla ' + pa.a + ' di ' + (l.length > 1 ? 'ogni scheda' : sigla(l[0] || { n: 1, micro: [], categoria: 'prioritaria' })) +
                ' (livelli ' + SEQUENZA_LIVELLI.slice(pa.da - 1, pa.a).join(', ') + '). Gli ID (' + l.map(x => id(x, pa.da) + ' … ' + id(x, pa.a)).join('; ') + ') li assegna l\'app: non scriverli.');
        }
        S.push(...righeStudente(o));
        sezione(S, 'COMPATIBILITÀ CON L\'APP — COSA FA L\'APP DEI TUOI QUIZ');
        S.push(...COMPATIBILITA);
        if (o.materiale === undefined) {
            sezione(S, 'FONTI');
            S.push(...fonti(o, 'Usa solo il materiale dello step, in quest\'ordine:'));
        }
        else {
            sezione(S, 'MATERIALE — testo del libro estratto dall\'app');
            S.push(SEGNO_MATERIALE);
        }
        sezione(S, 'FASE 2 — GENERAZIONE DELLE SCHEDE');
        S.push(...regoleScheda(o, ' Q-G. Ogni calcolo deve tornare: verifica risultato e ordine di grandezza prima di consegnare.', v4));
        if (v4 && o.mix)
            S.push(...regoleTipi(o.mix, pa));
        sezione(S, 'CONSEGNA');
        S.push(' - Prima riga: `STEP ' + ms + ' ' + step + ' · ' + l.map(sigla).join(' e ') + '`.', ' - Poi UN SOLO blocco ```json valido (doppi apici, zero virgole finali, nessun commento):', '   { "formato": "' + fmt + '", "parte": "' + parte + '"' + (pa ? ', "da": ' + pa.da : '') + ', "quiz": [ … ] }', '   Ogni domanda ha `"scheda"` (' + l.map(x => '"' + sigla(x) + '"').join(' o ') + ') e `"categoria"` come nell\'elenco sopra.', '   Campi di ogni ' + (v4 ? 'mcq: tipo, ' : 'domanda: ') + CHIAVI_V3.join(', ') + ' (gemella solo se fa parte di una coppia).');
        if (v4)
            S.push('   Campi degli altri tipi: tipo, livello, gemella, tipoItem, erroreTipico, domanda, spiegazione, fonte e i campi del tipo (vedi TIPI DI DOMANDA).');
        S.push('   livello = NUMERO 1–4 dalla sequenza; spiegazioneDistrattori e distractorTypes = 3 stringhe ciascuno, per opzioni[1], [2], [3].', ' - MAI accorciare spiegazioni o ridurre domande. Se il limite di output ti ferma, fermati dopo una domanda completa: l\'app ti chiederà il resto.');
        if (o.gem)
            S.push('', 'Se le istruzioni del Gem chiedono id, esatta o conteggi (regole vecchie), valgono QUESTE: formato ' + fmt + ', giusta in opzioni[0].');
        sezione(S, 'ESEMPIO DI FORMATO (non copiarne il contenuto: imita struttura e livello di dettaglio)');
        if (v4 && o.mix) {
            const m = o.mix;
            if (m.mcq > 0)
                S.push(ESEMPIO.replace('{"scheda":"S01","categoria":"prioritaria",', '{"scheda":"S01","categoria":"prioritaria","tipo":"mcq",'));
            Object.keys(ESEMPI_V4).filter(t => m[t] > 0).forEach(t => S.push(ESEMPI_V4[t]));
        }
        else
            S.push(ESEMPIO);
        sezione(S, 'AUTOVERIFICA PRIMA DI CONSEGNARE');
        S.push(...AUTOVERIFICA);
        if (v4)
            S.push(' [ ] Tipi nelle posizioni della sequenza; completamento con `___`; ordinamento con 3–7 elementi; aperta/codice con rubrica di 2–5 punti.');
        S.push('Numeri, posizioni e controlli li fa l\'app: non riepilogare. Parti ora con ' + sigla(l[0] || { n: 1, micro: [], categoria: 'prioritaria' }) + '.');
        let testo = S.join('\n'), materiale = null;
        if (o.materiale !== undefined) {
            const max = o.maxCaratteri && o.maxCaratteri > 0 ? o.maxCaratteri : 0, p0 = pagine && l[0] ? pagine[l[0].micro[0]] || null : null;
            let budget = max ? max - (testo.length - SEGNO_MATERIALE.length) : 0;
            for (let giro = 0; giro < 50; giro++) {
                materiale = ProfiliAI.tetto(o.materiale || [], max ? Math.max(1, budget) : 0);
                const righe = righeMateriale(materiale, p0).join('\n');
                testo = S.join('\n').replace(SEGNO_MATERIALE, () => righe);
                if (!max || testo.length <= max || !materiale.pagine.length)
                    break;
                budget -= testo.length - max;
            }
        }
        return { testo, materiale };
    }
    return { paginaLeggibile, indiceLettura, pagineCampione, segmentoDa, nomeLibro, numeroStampato, stimaOffset, slug, prossimo, RANGE_SCHEDE, SEQUENZA_LIVELLI, CHIAVI_V3, regolaArchetipo, costruisci, costruisciPiano, costruisciSchede, promptSchede };
})();

const PianificazioneQuiz = (() => {
    const numero = (v, max) => Math.max(0, Math.min(max, Math.floor(Number(v)) || 0));
    const ordineId = (id) => { let h = 2166136261; for (const c of id)
        h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; };
    const segnale = (m, id) => m && Object.prototype.hasOwnProperty.call(m, id) ? m[id] : undefined;
    function daUnita(u, id, s) {
        const intervallo = u && (pagineStudio(u) || u.pagine), pagineUnita = intervallo && Number.isFinite(intervallo[0]) && Number.isFinite(intervallo[1]) && intervallo[1] >= intervallo[0]
            ? Math.floor(intervallo[1] - intervallo[0] + 1) : undefined;
        return {
            id,
            pagine: segnale(s.pagine, id) ?? pagineUnita,
            concetti: u && Array.isArray(u.concettiChiave) ? u.concettiChiave.length : undefined,
            applicazioni: segnale(s.applicazioni, id) ?? (u && u.applicazioni ? u.applicazioni : undefined),
            densita: u ? u.densita : undefined,
            livelliRichiesti: segnale(s.livelliRichiesti, id),
            minutiDisponibili: segnale(s.minutiDisponibili, id),
            priorita: u ? !!u.priorita : undefined,
            argomento: u ? [u.titolo].concat((u.concettiChiave || []).slice(0, 4)).filter(Boolean).join(' · ') : undefined,
            pagine0: intervallo && pagineUnita ? [Math.floor(intervallo[0]), Math.floor(intervallo[1])] : undefined,
            fileId: u && u.fileId || undefined, nomeFile: u && u.nomeFile || undefined,
        };
    }
    function daPianoAI(p, dataDi = (_v, g) => g.data) {
        const minuti = {}, livelli = {}, prima = new Map();
        for (const g of (p && p.giorni) || [])
            for (const v of g.voci || []) {
                const uid = v.uid;
                if (!uid || v.isRipassoFSRS || v.isBuffer || v.isOffloading || v.isDeload)
                    continue;
                minuti[uid] = (minuti[uid] || 0) + (Number(v.min) || 0);
                livelli[uid] = Math.max(livelli[uid] || 0, Number(v.livelloFino || v.livelloCognitivo) || 0);
                const d = dataDi(v, g);
                if (d && (!prima.has(uid) || d < prima.get(uid)))
                    prima.set(uid, d);
            }
        for (const k of Object.keys(minuti))
            if (!minuti[k])
                delete minuti[k];
        const segnali = { minutiDisponibili: minuti, livelliRichiesti: livelli };
        const vera = (u) => {
            const x = u.fileId === 'indice' && typeof fonteUnita === 'function' ? fonteUnita(p, u) : undefined;
            return x ? { ...u, fileId: x.f.id, nomeFile: x.f.nome, pagine: [x.da, x.a] } : u;
        };
        return ((p && p.unita) || []).map((u, i) => ({ u: vera(u), i })).map(({ u, i }) => ({ i, x: { micro: daUnita(u, String(u.uid), segnali), titolo: u.titolo, primaData: prima.get(u.uid) || '' } }))
            .sort((a, b) => (a.x.primaData || '9999') < (b.x.primaData || '9999') ? -1 : (a.x.primaData || '9999') > (b.x.primaData || '9999') ? 1 : a.i - b.i).map(r => r.x);
    }
    function daUnitaAI(unita, segnali = {}) {
        return (unita || []).map(u => daUnita(u, String(u.uid), segnali));
    }
    function daPianoV1(piano, unita = [], segnali = {}) {
        const note = new Map((unita || []).map(u => [String(u.uid), u])), ids = [], visti = new Set();
        for (const b of (piano && piano.blocchi) || [])
            for (const c of b.copre || [])
                for (const valore of c.micro || []) {
                    const id = String(valore || '').trim();
                    if (id && !visti.has(id)) {
                        visti.add(id);
                        ids.push(id);
                    }
                }
        return ids.map(id => daUnita(note.get(id), id, segnali));
    }
    function ridistribuisci(q, totale) {
        const liberi = Math.max(0, totale - q.length), somma = q.reduce((a, x) => a + x.quantita, 0) || q.length;
        const quote = q.map(x => { const esatta = liberi * x.quantita / somma; return { id: x.id, n: 1 + Math.floor(esatta), resto: esatta - Math.floor(esatta) }; });
        let mancanti = totale - quote.reduce((a, x) => a + x.n, 0);
        const ordine = quote.slice().sort((a, b) => b.resto - a.resto || ordineId(a.id) - ordineId(b.id) || a.id.localeCompare(b.id));
        for (let i = 0; i < mancanti; i++)
            ordine[i % ordine.length].n++;
        const perId = new Map(quote.map(x => [x.id, x.n]));
        return q.map(x => ({ ...x, quantita: perId.get(x.id) || 1, motivi: x.motivi.concat('Ridotta dal massimo globale.') }));
    }
    function automatica(x, intensita) {
        let contenuto = 0;
        const motivi = ['Base minima di copertura.'];
        const pagine = numero(x.pagine, 1000);
        if (pagine) {
            contenuto += Math.ceil(pagine / 2);
            motivi.push(pagine + ' pagine.');
        }
        const concetti = numero(x.concetti, 200);
        if (concetti) {
            contenuto += Math.ceil(concetti / 2);
            motivi.push(concetti + ' concetti.');
        }
        const applicazioni = numero(x.applicazioni, 50);
        if (applicazioni) {
            contenuto += applicazioni * 2;
            motivi.push(applicazioni + ' applicazioni.');
        }
        const densita = numero(x.densita, 5);
        if (densita) {
            if (densita !== 3)
                motivi.push('Densità ' + densita + '/5.');
            contenuto = contenuto ? Math.ceil(contenuto * densita / 3) : Math.max(0, densita - 1) * 2;
        }
        let quantita = 4 + contenuto;
        const livelli = numero(x.livelliRichiesti, 4);
        if (livelli > 1) {
            quantita += (livelli - 1) * 2;
            motivi.push(livelli + ' livelli cognitivi.');
        }
        if (x.priorita) {
            quantita = Math.ceil(quantita * 1.2);
            motivi.push('Priorità nel piano.');
        }
        quantita = Math.max(1, Math.round(quantita * ([0.8, 1, 1.2][intensita - 1] || 1)));
        const minuti = numero(x.minutiDisponibili, 100000);
        if (minuti) {
            const capTempo = Math.max(1, Math.floor(minuti / 2));
            if (capTempo < quantita) {
                quantita = capTempo;
                motivi.push('Copertura ridotta dal tempo disponibile: ' + minuti + ' minuti.');
            }
        }
        return { id: String(x.id), quantita, motivi, ...bersaglio(x) };
    }
    function bersaglio(x) {
        const o = {};
        if (x.argomento)
            o.argomento = String(x.argomento);
        if (x.pagine0 && x.pagine0[0] >= 1 && x.pagine0[1] >= x.pagine0[0])
            o.pagine0 = [x.pagine0[0], x.pagine0[1]];
        if (x.fileId)
            o.fileId = String(x.fileId);
        if (x.nomeFile)
            o.nomeFile = String(x.nomeFile);
        const lv = numero(x.livelliRichiesti, 4);
        if (lv >= 3)
            o.livello = lv;
        return o;
    }
    function calcola(r) {
        const micro = (r.microstep || []).map(x => ({ ...x })), n = micro.length;
        if (!n)
            return { totale: 0, perMicrostep: [], avvisi: ['Nessun microstep da coprire.'] };
        const massimo = Math.max(n, Math.min(200, Math.floor(Number(r.massimoTotale)) || n));
        if (r.modalita === 'auto') {
            let perMicrostep = micro.map(x => automatica(x, r.intensita));
            const stimato = perMicrostep.reduce((a, x) => a + x.quantita, 0), tagliato = stimato > massimo;
            if (tagliato)
                perMicrostep = ridistribuisci(perMicrostep, massimo);
            const ridotti = perMicrostep.filter(x => x.motivi.some(m => /^Copertura ridotta/.test(m))).map(x => x.id);
            return { totale: perMicrostep.reduce((a, x) => a + x.quantita, 0), perMicrostep,
                avvisi: (ridotti.length ? ['Tempo insufficiente: copertura ridotta per ' + ridotti.join(', ') + '.'] : [])
                    .concat(tagliato ? ['Stima di ' + stimato + ' domande ridotta al massimo consentito di ' + massimo + '.'] : []) };
        }
        const richiesto = Math.floor(Number(r.totaleManuale)) || n;
        const totale = Math.max(n, Math.min(massimo, richiesto)), base = Math.floor(totale / n), resto = totale % n;
        const extra = new Set(micro.slice().sort((a, b) => ordineId(String(a.id)) - ordineId(String(b.id)) || String(a.id).localeCompare(String(b.id))).slice(0, resto).map(x => String(x.id)));
        const avvisi = richiesto > massimo ? ['Totale ridotto al massimo consentito di ' + massimo + ' domande.']
            : richiesto < n ? ['Totale aumentato a ' + n + ': serve almeno una domanda per microstep.'] : [];
        return {
            totale,
            perMicrostep: micro.map(x => ({ id: String(x.id), quantita: base + (extra.has(String(x.id)) ? 1 : 0), motivi: ['Distribuzione del totale scelto.'], ...bersaglio(x) })),
            avvisi,
        };
    }
    return { calcola, daUnitaAI, daPianoV1, daPianoAI };
})();

const ProfiliAI = (() => {
    const grande = (id, nome) => ({ id, nome, contesto: 'grande', file: true, json: 'alta', perRisposta: 18, maxCaratteri: 0 });
    const COPILOT = { contesto: 'medio', file: false, json: 'media', perRisposta: 10, maxCaratteri: 40000 };
    const PRESET = [
        grande('gemini', 'Gemini'), grande('chatgpt', 'ChatGPT'), grande('claude', 'Claude'),
        { id: 'copilot', nome: 'Copilot', ...COPILOT },
        { id: 'locale', nome: 'AI locale', contesto: 'piccolo', file: false, json: 'bassa', perRisposta: 6, maxCaratteri: 12000 },
        { id: 'personalizzato', nome: 'Personalizzato', ...COPILOT },
    ];
    const preset = (id) => ({ ...(PRESET.find(p => p.id === id) || PRESET[0]) });
    const TIPI = ['mcq', 'completamento', 'ordinamento', 'aperta', 'codice'];
    const MIX = {
        scienze_sperimentali: { mcq: 70, completamento: 15, ordinamento: 15, aperta: 0, codice: 0 },
        stem_calcolo: { mcq: 60, completamento: 25, ordinamento: 15, aperta: 0, codice: 0 },
        informatica_coding: { mcq: 50, completamento: 10, ordinamento: 10, aperta: 0, codice: 30 },
        umanistico_storico: { mcq: 50, completamento: 10, ordinamento: 10, aperta: 30, codice: 0 },
        lingue_letteratura: { mcq: 40, completamento: 40, ordinamento: 10, aperta: 10, codice: 0 },
        giuridico_economico: { mcq: 60, completamento: 10, ordinamento: 10, aperta: 20, codice: 0 },
    };
    function mix(archetipo, proprietario, n) {
        const SOLO_MCQ = { mcq: 100, completamento: 0, ordinamento: 0, aperta: 0, codice: 0 };
        const perc = proprietario || !Object.prototype.hasOwnProperty.call(MIX, archetipo) ? SOLO_MCQ : MIX[archetipo];
        const quote = TIPI.map(tipo => perc[tipo] * n / 100);
        const out = {};
        TIPI.forEach((tipo, i) => { out[tipo] = Math.floor(quote[i]); });
        let resto = n - TIPI.reduce((s, tipo) => s + out[tipo], 0);
        const ordine = TIPI.map((tipo, i) => ({ tipo, r: quote[i] - out[tipo], i })).sort((x, y) => y.r - x.r || x.i - y.i);
        for (const o of ordine) {
            if (resto <= 0)
                break;
            if (o.r > 0) {
                out[o.tipo]++;
                resto--;
            }
        }
        return out;
    }
    function parti(n, perRisposta) {
        const passo = perRisposta >= 1 ? Math.floor(perRisposta) : Math.max(n, 1);
        const N = n > 0 ? Math.ceil(n / passo) : 0, out = [];
        for (let k = 1; k <= N; k++)
            out.push({ k, N, da: (k - 1) * passo + 1, a: Math.min(n, k * passo) });
        return out;
    }
    function tetto(pagine, max) {
        const tenute = [];
        let caratteri = 0, escluse = 0, vuote = 0;
        for (const p of pagine) {
            if (p.vuota || !p.testo.trim()) {
                vuote++;
                continue;
            }
            if (escluse || (max > 0 && caratteri + p.testo.length > max)) {
                escluse++;
                continue;
            }
            tenute.push(p);
            caratteri += p.testo.length;
        }
        return { pagine: tenute, caratteri, escluse, vuote };
    }
    function pagine(testi, da, a) {
        const out = [];
        for (let n = Math.max(1, da); n <= a; n++) {
            const testo = (testi.get(n) || '').trim();
            out.push(testo ? { n, testo } : { n, testo: '', vuota: true });
        }
        return out;
    }
    const sequenza = (m) => TIPI.flatMap(tipo => Array.from({ length: Math.max(0, Math.floor(m[tipo] || 0)) }, () => tipo));
    return { PRESET, preset, parti, mix, tetto, pagine, sequenza };
})();

const QuoteUI = (() => {
    const nomi = { groq: 'Groq', gemini: 'Gemini' };
    const STATI = { configurato: 'pronto', disponibile: 'funziona', guardia_85: 'quasi al limite', cooldown: 'in pausa', non_raggiungibile: 'non raggiungibile',
        esaurito: 'quota finita', senza_chiave: 'senza chiave', autenticazione_fallita: 'chiave rifiutata', errore_temporaneo: 'guasto momentaneo' };
    const ora = (n) => n ? new Date(n).toLocaleString('it-IT', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }) : '';
    function aggiorna(el) {
        const s = IA.snapshotQuote(), ps = Object.values(s.provider);
        el.textContent = '';
        const disponibili = ps.filter(x => ['configurato', 'disponibile', 'guardia_85'].includes(x.stato));
        el.append(h('p.piccolo', null, h('b', null, 'AI in uso: '), s.attivo ? nomi[s.attivo] || s.attivo : 'nessuna'));
        if (!disponibili.length) {
            const prossimi = ps.map(x => x.ripristinoIl).filter(Boolean), quando = prossimi.length ? Math.min(...prossimi) : null;
            el.append(h('p.piccolo', { role: 'status' }, '⛔ Nessuna AI disponibile' + (quando ? ' · prossimo tentativo utile ' + ora(quando) : ' · configura almeno una chiave valida.')));
        }
        el.append(h('ul.piccolo', null, ...ps.map(x => {
            const q = x.origineQuota === 'misurata' ? x.quotaDisponibile + ' richieste (misurata)' : x.origineQuota === 'stimata' ? (x.quotaStimata == null ? 'stima insufficiente' : 'circa ' + x.quotaStimata + ' richieste, stima locale') : 'quota sconosciuta';
            const motivo = x.stato === 'configurato' ? ' · chiave presente, non ancora provata' : x.stato === 'disponibile' ? ' · ultima richiesta riuscita'
                : x.stato === 'guardia_85' ? ' · usato l\'85% della quota gratuita' : '';
            return h('li', null, (s.attivo === x.id ? '▶ ' : '') + nomi[x.id] + ': ' + (STATI[x.stato] || x.stato) + motivo + ' · ' + q + (x.microBatchResidui == null ? '' : ' · ≤' + x.microBatchResidui + ' blocchi di domande') + (x.ripristinoIl ? ' · riprova ' + ora(x.ripristinoIl) : '') + (x.ultimoErroreHttp ? ' · ' + IA.leggibile('HTTP ' + x.ultimoErroreHttp) : '') + (x.ultimoErroreRete ? ' · ' + IA.leggibile(x.ultimoErroreRete) : ''));
        })));
        if (s.failover.length)
            el.append(h('details', null, h('summary.piccolo', null, 'Cambi di AI recenti · ' + s.failover.length), h('ul.piccolo', null, ...s.failover.slice(-5).reverse().map(x => h('li', null, ora(x.quando) + ' · ' + x.da + ' → ' + x.a + ' · ' + x.motivo)))));
    }
    function pannello(segnale) {
        const corpo = h('div', { 'data-quote-ai': '1' }), box = h('details.card', null, h('summary', null, 'Dettagli tecnici: quote dei provider AI'), corpo);
        const ascolta = () => { if (box.isConnected)
            aggiorna(corpo);
        else
            window.removeEventListener('imc-ai-diagnostica', ascolta); };
        window.addEventListener('imc-ai-diagnostica', ascolta, { signal: segnale });
        aggiorna(corpo);
        return box;
    }
    return { pannello, aggiorna };
})();

const StrumentiQuiz = (() => {
    const K_CENTRO_ESCLUSI = 'imc-centro-esclusi', ESCLUSI_BASE = ['Testbusters', 'Alpha Test', 'Editest'];
    function esclusi() {
        try {
            const x = JSON.parse(localStorage.getItem(K_CENTRO_ESCLUSI) || 'null');
            return Array.isArray(x) ? x.filter(v => typeof v === 'string' && v.trim()).map(v => v.trim()) : ESCLUSI_BASE.slice();
        }
        catch (e) {
            console.warn('[centro] lista esclusi illeggibile', e);
            return ESCLUSI_BASE.slice();
        }
    }
    function salvaEsclusi(xs) {
        try {
            if (xs)
                localStorage.setItem(K_CENTRO_ESCLUSI, JSON.stringify([...new Set(xs.map(v => v.trim()).filter(Boolean))].slice(0, 50)));
            else
                localStorage.removeItem(K_CENTRO_ESCLUSI);
        }
        catch (e) {
            console.warn('[centro] lista esclusi non salvata', e);
        }
    }
    const reNome = (v) => new RegExp(v.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/\s+/g, ' ?'), 'i');
    const vietato = (n) => /\bTB\b|TB\.pdf/i.test(n) || esclusi().some(v => reNome(v).test(n));
    const RE_GUIDE = /syllabus|programma|appell|esame|prova|simulazion/i;
    const RE_SLIDE = /slide|lezion|dispens|presentaz/i;
    const RE_INDICE = /indice|sommario|toc\b/i;
    async function copia(t, ta) {
        try {
            await navigator.clipboard.writeText(t);
            avviso('Copiato: incollalo in Gemini.');
        }
        catch (_) {
            if (ta) {
                ta.focus();
                ta.select();
            }
            avviso('Appunti non disponibili: seleziona e copia dal riquadro.', 5000);
        }
    }
    const area = (etichetta, righe, sola = false) => h('textarea', { rows: righe, 'aria-label': etichetta, readonly: sola || undefined, spellcheck: 'false' });
    const etichette = async (doc) => { try {
        return await doc.getPageLabels();
    }
    catch (e) {
        console.warn('[misura] etichette pagine', e);
        return null;
    } };
    async function misuraPdf(dati, avanza) {
        return TestoPdf.con(dati, async (doc) => misuraDa(doc.numPages, await etichette(doc), i => TestoPdf.pagina(doc, i, 'eol'), avanza));
    }
    async function misuraSalvata(f, e, avanza) {
        const testi = await testoAlPosto(f.id, f.name, e), pz = await paginaAPezzi({ id: f.id, nome: f.name }, 1);
        return misuraDa(testi.length, pz ? await etichette(pz.doc) : null, async (i) => testi[i - 1] || '', avanza);
    }
    async function misuraDa(tot, et, testo, avanza) {
        const campione = new Set(MasterPrompt.pagineCampione(tot));
        const conEtichette = !!(et && MappaPagine.daEtichette(et));
        const testi = [], numeri = [];
        for (let i = 1; i <= tot; i++) {
            if (conEtichette && !campione.has(i))
                continue;
            if (avanza && !conEtichette && i % 20 === 0)
                avanza('Leggo i numeri di pagina: ' + i + '/' + tot + '…');
            const t = await testo(i);
            if (campione.has(i))
                testi.push(t);
            numeri[i - 1] = conEtichette ? [] : MasterPrompt.numeroStampato(t);
        }
        return { lettura: MasterPrompt.indiceLettura(testi), mappa: Centro.mappaAuto(et, numeri), pagine: tot };
    }
    async function misura(g, avanza) {
        let lettura = null;
        const segmenti = [];
        for (const [k, f] of g.files.entries()) {
            const pre = g.files.length > 1 ? 'PDF ' + (k + 1) + '/' + g.files.length + ': ' : '';
            avanza(pre + (f.file ? 'leggo il file…' : 'scarico da Drive…'));
            const passo = (m) => avanza(pre + m);
            const r = f.file ? await misuraPdf(f.file, passo) : await Drive.scaricaBlob(f.id).then(b => misuraPdf(b, passo), e => misuraSalvata(f, e, passo));
            if (!lettura || r.lettura.pct < lettura.pct)
                lettura = r.lettura;
            segmenti.push({ mappa: r.mappa, base: g.libro.segmenti ? (MasterPrompt.segmentoDa(f.name) || 1) - 1 : 0 });
        }
        return { lettura, mappa: Centro.unisciSegmenti(segmenti) };
    }
    const K_ESCLUSE = 'imc-dossier-escluse';
    function escluseLette() {
        try {
            const x = JSON.parse(localStorage.getItem(K_ESCLUSE) || '[]');
            return Array.isArray(x) ? x.filter(v => typeof v === 'string') : [];
        }
        catch (e) {
            console.warn('[dossier] voci escluse illeggibili', e);
            return [];
        }
    }
    function datiDossier(nome, codice) {
        const ms = MasterPrompt.slug(nome), cod = codice.toLowerCase(), nuovo = VecchieSchede.nuovo(codice).toLowerCase();
        const testi = new Map();
        for (const v of ArchivioQuiz.locali())
            testi.set(v.d.id, v.d);
        const stat = [];
        for (const s of Stato.tutti('statq')) {
            const sk = String(s.sk || '').toLowerCase();
            if (!sk || !(sk.includes(ms) || sk.startsWith(cod + '-') || sk.startsWith(nuovo + '-')))
                continue;
            const qid = s.id.replace(/^sq-/, ''), d = testi.get(qid), nr = s.neuro;
            stat.push({ qid, sk: s.sk, n: s.n || 0, ok: s.ok || 0, scelte: s.scelte, testo: d ? d.q : undefined,
                caso: nr && nr.ultimoCaso, tag: nr && nr.tag, ease: nr && nr.ease, reps: nr && nr.reps,
                livello: d ? Neuro.bloom(d) : undefined,
                aperta: d && d.t === 'risposta_aperta_rubrica' ? true : undefined,
                log: (s.confidenceLog || []).map(t => ({ ts: t.ts, corretto: t.corretto, certezza: t.livelloCertezza, ms: t.tempoRispostaMs })) });
        }
        const oggiY = ymd(new Date()), t0 = Date.parse(oggiY + 'T00:00:00');
        const esami = Stato.tutti('esame').filter(e => e.data >= oggiY && (!e.materie || !e.materie.length || traMaterie(e.materie, codice))).sort((a, b) => a.data < b.data ? -1 : 1);
        const giorniEsame = esami.length ? Math.round((Date.parse(esami[0].data + 'T00:00:00') - t0) / 86400000) : null;
        const da = ymd(new Date(t0 - 14 * 86400000)), perG = new Map();
        for (const s of tempoStudiato())
            if (traMaterie([s.m || ''], codice) && s.data >= da && s.data <= oggiY)
                perG.set(s.data, (perG.get(s.data) || 0) + (s.minuti || 0));
        const minutiGiorno = perG.size ? [...perG.values()].reduce((a, b) => a + b, 0) / perG.size : null;
        return { stat, giorniEsame, minutiGiorno };
    }
    function idGiaUsati() {
        const out = [];
        for (const b of Stato.tutti('bancaimc', true))
            for (const d of b.domande || [])
                if (d && d.id)
                    out.push(d.id);
        return out;
    }
    function classifica(fs) {
        const altri = { slide: [], guide: [], quiz: [], vietati: [], indici: [] };
        const libri = new Map();
        for (const f of fs) {
            const n = f.name, pdf = /\.pdf$/i.test(n) || f.mimeType === 'application/pdf';
            if (vietato(n))
                altri.vietati.push(f);
            else if (/\.json$/i.test(n) || /quiz/i.test(n))
                altri.quiz.push(f);
            else if (RE_INDICE.test(n))
                altri.indici.push(f);
            else if (RE_GUIDE.test(n))
                altri.guide.push(f);
            else if (RE_SLIDE.test(n) || /presentation|powerpoint/i.test(f.mimeType))
                altri.slide.push(f);
            else if (pdf) {
                const k = MasterPrompt.nomeLibro(n);
                libri.set(k, (libri.get(k) || []).concat(f));
            }
            else
                altri.slide.push(f);
        }
        return { libri, altri };
    }
    function raccoltaFonti(nomeMateria, iniziali) {
        const stato = h('p.piccolo.tenue', { role: 'status', 'aria-live': 'polite' });
        const elenco = h('div');
        let gruppi = [];
        let altri = classifica([]).altri;
        const scelti = new Set();
        const incollate = area('Fonti senza Drive: un nome di file per riga (libro, syllabus, slide…)', 3);
        if (iniziali)
            incollate.value = [...iniziali.libri.flatMap(l => l.pdf), ...iniziali.guide, ...iniziali.slide, ...iniziali.indici, ...iniziali.quiz].join('\n');
        const daFile = h('input', { type: 'file', multiple: true, 'aria-label': 'Scegli i file delle fonti dal dispositivo (si usa solo il nome)' });
        daFile.addEventListener('change', () => {
            const nomi = Array.from(daFile.files || []).map(f => f.name), gia = new Set(incollate.value.split('\n').map(x => x.trim()).filter(Boolean));
            incollate.value = [...gia, ...nomi.filter(n => !gia.has(n))].join('\n');
            daFile.value = '';
        });
        async function cercaDrive() {
            if (serveGoogle())
                return;
            const nome = nomeMateria();
            if (!nome) {
                avviso('Scegli o scrivi la materia.');
                return;
            }
            stato.textContent = 'Cerco su Drive…';
            elenco.textContent = '';
            const visti = new Map();
            const aggiungi = (fs) => fs.forEach(f => { if (f.mimeType !== 'application/vnd.google-apps.folder' && !visti.has(f.id))
                visti.set(f.id, f); });
            try {
                aggiungi(await Drive.cerca(nome));
                for (const c of (await Drive.cercaCartelle(nome)).slice(0, 6))
                    aggiungi((await Drive.elencaCompleti(c.id)).slice(0, 200));
                for (const t of ['syllabus', 'programma', 'appell'])
                    aggiungi((await Drive.cerca(t)).filter(f => new RegExp(MasterPrompt.slug(nome).slice(0, 5), 'i').test(MasterPrompt.slug(f.name)) || /syllabus/i.test(f.name)));
            }
            catch (e) {
                stato.textContent = '⚠️ Ricerca non riuscita: ' + (e instanceof Error ? e.message : String(e));
                return;
            }
            const fs = [...visti.values()], c = classifica(fs);
            altri = c.altri;
            gruppi = [...c.libri.entries()].map(([nomeL, files]) => gruppoLibro(nomeL, files));
            scelti.clear();
            [...altri.slide, ...altri.guide, ...altri.quiz, ...altri.indici].forEach(f => scelti.add(f.id));
            stato.textContent = fs.length ? 'Trovati ' + fs.length + ' file: togli la spunta a quelli da non usare e misura i libri.' : 'Nessun file trovato con il nome della materia: il prompt chiederà all\'AI di cercarli.';
            disegnaElenco();
        }
        function daRecord(libro) {
            const rec = Stato.prendi(Centro.idLibro(nomeMateria(), libro.nome));
            if (rec && !rec.deleted) {
                if (rec.lettura)
                    libro.lettura = rec.lettura;
                libro.mappa = rec.mappa;
            }
            return libro;
        }
        function gruppoLibro(nomeL, files) {
            const fs = files.slice().sort((a, b) => (MasterPrompt.segmentoDa(a.name) || 0) - (MasterPrompt.segmentoDa(b.name) || 0));
            return { usa: true, files: fs, libro: daRecord({ nome: nomeL, pdf: fs.map(f => f.name), segmenti: fs.some(f => MasterPrompt.segmentoDa(f.name) !== null) }) };
        }
        const daPdf = h('input', { type: 'file', accept: 'application/pdf,.pdf', multiple: true, 'aria-label': 'Scegli i PDF del libro da misurare' });
        daPdf.addEventListener('change', () => {
            const fs = Array.from(daPdf.files || []).map((file, i) => ({ id: 'loc-' + i + '-' + file.name, name: file.name, mimeType: 'application/pdf', file }));
            daPdf.value = '';
            for (const [nomeL, files] of classifica(fs).libri)
                gruppi = gruppi.filter(g => g.libro.nome !== nomeL).concat(gruppoLibro(nomeL, files));
            disegnaElenco();
        });
        function disegnaElenco() {
            elenco.textContent = '';
            if (gruppi.length)
                elenco.appendChild(h('p', null, h('b', null, '📚 Libri')));
            gruppi.forEach(g => {
                const c = h('input', { type: 'checkbox', checked: g.usa || undefined, 'aria-label': 'Usa ' + g.libro.nome });
                c.addEventListener('change', () => { g.usa = c.checked; });
                const esito = h('span.piccolo.tenue', { role: 'status', 'aria-live': 'polite' }, g.libro.lettura || g.libro.mappa ? descrivi(g) : g.files.length + ' PDF' + (g.libro.segmenti ? ' a segmenti' : ''));
                const b = h('button.chip', { type: 'button', 'aria-label': 'Misura pagine e leggibilità di ' + g.libro.nome }, '📏 Misura pagine');
                b.addEventListener('click', async () => {
                    b.disabled = true;
                    try {
                        const r = await misura(g, m => { esito.textContent = m; });
                        g.libro.lettura = r.lettura;
                        g.libro.mappa = r.mappa;
                        delete g.libro.offset;
                        const mat = nomeMateria(), prec = mat ? Stato.prendi(Centro.idLibro(mat, g.libro.nome)) : null;
                        if (prec && !prec.deleted)
                            g.libro.mappa = Centro.libroDa(mat, g.libro, prec).mappa;
                        esito.textContent = descrivi(g);
                    }
                    catch (e) {
                        esito.textContent = '⚠️ ' + (e instanceof Error ? e.message : String(e));
                    }
                    b.disabled = false;
                });
                const bp = h('button.chip', { type: 'button', 'aria-label': 'Pagine di ' + g.libro.nome + ': fonte, ancore, indice e prova', onclick: () => foglioPagine(g, esito) }, '⚙️ Pagine');
                elenco.appendChild(h('div.riga', null, h('label', null, c, ' ' + g.libro.nome), h('div', null, esito, ' ', b, ' ', bp)));
            });
            const sez = (titolo, xs, nota) => {
                if (!xs.length)
                    return;
                elenco.appendChild(h('p', null, h('b', null, titolo), nota ? h('span.piccolo.tenue', null, ' ' + nota) : null));
                xs.slice(0, 25).forEach(f => {
                    const c = h('input', { type: 'checkbox', checked: scelti.has(f.id) || undefined, 'aria-label': 'Usa ' + f.name });
                    c.addEventListener('change', () => { if (c.checked)
                        scelti.add(f.id);
                    else
                        scelti.delete(f.id); });
                    elenco.appendChild(h('label.riga-tra.piccolo', null, f.name, c));
                });
            };
            sez('🎞️ Slide e dispense', altri.slide);
            sez('🧭 Syllabus e appelli', altri.guide);
            sez('📑 Indici', altri.indici);
            sez('🧩 Quiz già fatti', altri.quiz, '(l\'AI non li duplicherà)');
            if (altri.vietati.length)
                elenco.appendChild(h('p.piccolo', null, '🚫 Esclusi come fonte (eserciziari commerciali): ' + altri.vietati.map(f => f.name).slice(0, 8).join(', ')));
        }
        function descrivi(g) {
            const r = g.libro.lettura, sim = !r ? '' : r.giudizio === 'testo pieno' ? '🟢' : r.giudizio === 'parziale' ? '🟡' : '🔴';
            const rec = nomeMateria() ? Stato.prendi(Centro.idLibro(nomeMateria(), g.libro.nome)) : null;
            return (r ? sim + ' lettura ' + r.pct + '% (' + r.giudizio + ') · ' : '') + (rec && !rec.deleted ? Centro.descriviLibro(rec) : Centro.descriviMappa(g.libro.mappa || null));
        }
        function recordDi(g) {
            const mat = nomeMateria();
            if (!mat)
                return null;
            const prec = Stato.prendi(Centro.idLibro(mat, g.libro.nome)), nuovo = Centro.libroDa(mat, g.libro, prec);
            if (!prec || JSON.stringify(prec) !== JSON.stringify(nuovo))
                Stato.salva(nuovo, true);
            return nuovo;
        }
        const blobLibro = new Map();
        async function disegnaPagina(g, pdf, tela, nota) {
            const conBase = g.files.map(f => ({ f, base: g.libro.segmenti ? (MasterPrompt.segmentoDa(f.name) || 1) - 1 : 0 })).sort((a, b) => a.base - b.base);
            const x = conBase.filter(c => c.base < pdf).pop();
            if (!x) {
                nota.textContent = 'Apri tu il PDF alla pagina ' + pdf + ' e leggi il numero stampato.';
                tela.hidden = true;
                return;
            }
            nota.textContent = 'Carico la pagina ' + pdf + '…';
            const sk = h('span.scheletro.blocco', { 'aria-hidden': 'true' });
            tela.before(sk);
            try {
                let b = x.f.file || blobLibro.get(x.f.id), pz = null;
                const n = pdf - x.base;
                if (!b)
                    try {
                        b = await Drive.scaricaBlob(x.f.id);
                        blobLibro.set(x.f.id, b);
                    }
                    catch (e) {
                        pz = await paginaAPezzi({ id: x.f.id, nome: x.f.name }, n);
                        if (!pz) {
                            const r = ((await testoAlPosto(x.f.id, x.f.name, e))[n - 1] || '').split('\n').map(s => s.trim()).filter(Boolean);
                            nota.textContent = r.length ? 'In Claude la pagina ' + pdf + ' c’è solo come testo. Inizia con «' + r[0].slice(0, 80) + '» e finisce con «' + r[r.length - 1].slice(0, 80) + '»: quale numero è stampato?'
                                : 'La pagina ' + pdf + ' non ha testo: apri tu il PDF e leggi il numero stampato.';
                            tela.hidden = true;
                            return;
                        }
                    }
                const doc = pz ? pz.doc : await TestoPdf.apri(b);
                try {
                    if (n > doc.numPages) {
                        nota.textContent = 'Il PDF ha solo ' + (doc.numPages + x.base) + ' pagine.';
                        tela.hidden = true;
                        return;
                    }
                    const pag = await doc.getPage(n), base = pag.getViewport({ scale: 1 });
                    const dpr = Math.min(window.devicePixelRatio || 1, 2), larg = Math.min(560, (tela.parentElement?.clientWidth || 320) - 8);
                    const vp = pag.getViewport({ scale: (larg / base.width) * dpr });
                    tela.width = vp.width;
                    tela.height = vp.height;
                    tela.style.width = vp.width / dpr + 'px';
                    sk.remove();
                    tela.hidden = false;
                    arrivato(tela);
                    await pag.render({ canvasContext: tela.getContext('2d'), viewport: vp }).promise;
                    nota.textContent = 'Pagina ' + pdf + ' del PDF: quale numero è stampato (in alto o in basso)?';
                }
                finally {
                    if (!pz)
                        await TestoPdf.chiudi(doc);
                }
            }
            catch (e) {
                nota.textContent = '⚠️ Pagina non mostrata: ' + (e instanceof Error ? e.message : String(e));
                tela.hidden = true;
            }
            finally {
                sk.remove();
            }
        }
        function foglioPagine(g, esito) {
            let rec = recordDi(g);
            if (!rec) {
                avviso('Scegli o scrivi la materia.');
                return;
            }
            const riga = h('p', { role: 'status', 'aria-live': 'polite' });
            const salva = (r) => { rec = r; Stato.salva(r, true); riga.textContent = Centro.descriviLibro(r); disegnaAncore(); sceltaFonte?.querySelectorAll('input[type=radio]').forEach(x => { x.checked = x.value === r.fonte; }); };
            riga.textContent = Centro.descriviLibro(rec);
            const FONTI = [['auto', 'A · 📏 automatica (misura del PDF)'], ['mano', 'B · ✍️ guidata: leggo io i numeri stampati'], ['indice', 'C · 📑 dall’indice del libro'], ['nessuna', 'D · ⚪ senza numeri di pagina (capitoli e paragrafi)']];
            const sceltaFonte = h('fieldset', null, h('legend', null, 'Da dove prendo le pagine'), ...FONTI.map(([v, t]) => {
                const r = h('input', { type: 'radio', name: 'fonte-pagine', value: v, checked: rec.fonte === v || undefined });
                r.addEventListener('change', () => { if (r.checked)
                    salva(MappaLibro.conFonte(rec, v)); });
                return h('label.riga', null, r, ' ' + t);
            }));
            const tela = h('canvas.pdf-tela', { hidden: true }), notaB = h('p.piccolo.tenue', { 'aria-live': 'polite' });
            const pagPdf = h('input', { type: 'number', min: '1', value: '10', 'aria-label': 'Pagina del PDF da guardare' });
            const stampata = h('input', { type: 'text', inputmode: 'numeric', 'aria-label': 'Numero stampato su questa pagina' });
            const elencoAncore = h('ul.piccolo');
            function disegnaAncore() {
                elencoAncore.textContent = '';
                (rec.ancore || []).forEach(a => elencoAncore.appendChild(h('li', null, 'PDF ' + a.pdf + ' → pagina ' + a.stampata)));
                const n = rec.sospesa ? rec.sospesa.ancore.length : 0;
                if (n)
                    elencoAncore.appendChild(h('li.tenue', { 'data-sospese': String(n) }, (n === 1 ? '1 pagina confermata' : n + ' pagine confermate') + ' sulla versione precedente del PDF ' + (n === 1 ? 'è sospesa' : 'sono sospese') + ': riprendi o scarta da Biblioteca › libro › Panoramica.'));
            }
            disegnaAncore();
            const righeB = area('Oppure una riga per ancora: «pagina 5 = PDF 9»', 2);
            const sezB = h('details', null, h('summary', null, '✍️ B · leggo io i numeri (ancore)'), h('div.riga', null, pagPdf, h('button.chip', { type: 'button', 'aria-label': 'Mostra la pagina del PDF', onclick: () => { disegnaPagina(g, Number(pagPdf.value) || 1, tela, notaB); } }, '👁️ Mostra')), notaB, tela, h('div.riga', null, stampata, h('button.chip', { type: 'button', 'aria-label': 'Aggiungi ancora', onclick: () => {
                    const p = Number(pagPdf.value), s = stampata.value.trim();
                    if (!(p >= 1) || !s) {
                        avviso('Scrivi la pagina del PDF e il numero stampato.');
                        return;
                    }
                    salva(MappaLibro.conAncore(rec, { pdf: p, stampata: s }));
                    stampata.value = '';
                } }, '➕ Aggiungi ancora')), righeB, h('button.chip', { type: 'button', 'aria-label': 'Salva le ancore scritte', onclick: () => {
                    let r = rec, n = 0;
                    for (const t of righeB.value.split('\n')) {
                        const m = /^\s*(?:pagina|pag\.?|p\.?)?\s*([0-9]+|[ivxlcdm]+)\s*=\s*(?:pdf\s*)?([0-9]+)\s*$/i.exec(t);
                        if (m) {
                            r = MappaLibro.conAncore(r, { stampata: m[1], pdf: Number(m[2]) });
                            n++;
                        }
                    }
                    if (!n) {
                        avviso('Nessuna riga «pagina N = PDF M» riconosciuta.');
                        return;
                    }
                    salva(r);
                    righeB.value = '';
                } }, '💾 Salva righe'), elencoAncore);
            const testoIndice = area('Incolla qui l’indice del libro (una voce per riga, con il numero di pagina)', 5);
            if ((rec.indice || []).length)
                testoIndice.value = testoIndiceLibro(rec);
            const notaC = h('p.piccolo.tenue', { 'aria-live': 'polite' }, rec.indice ? rec.indice.length + ' voci dell’indice salvate.' : '');
            const sezC = h('details', null, h('summary', null, '📑 C · indice del libro'), testoIndice, h('button.chip', { type: 'button', 'aria-label': 'Leggi l’indice', onclick: async () => {
                    await caricaChunk('indice-libro.js', () => typeof IndiceArgomenti !== 'undefined');
                    const v = IndiceArgomenti.daTesto(testoIndice.value);
                    if (!v.length) {
                        notaC.textContent = 'Nessuna voce con numero di pagina riconosciuta.';
                        return;
                    }
                    salva({ ...rec, indice: v });
                    notaC.textContent = v.length + ' voci dell’indice salvate.';
                } }, '📑 Leggi indice'), notaC);
            const sezProva = h('div');
            const avviaProva = () => {
                sezProva.textContent = '';
                const camp = MappaPagine.campioneProva(rec.mappa, 3, Date.now() % 997 + 1);
                if (!camp.length) {
                    sezProva.appendChild(h('p.piccolo.tenue', null, 'Prima serve la corrispondenza delle pagine (misura, ancore o indice).'));
                    return;
                }
                sezProva.appendChild(h('p.piccolo.tenue', null, 'Apri ogni pagina e correggi il numero se sul libro è diverso.'));
                const campi = camp.map(c => {
                    const inp = h('input', { type: 'text', inputmode: 'numeric', value: String(c.stampata), 'aria-label': 'Numero stampato sulla pagina ' + c.pdf + ' del PDF' });
                    const t = h('canvas.pdf-tela', { hidden: true }), n = h('p.piccolo.tenue', { 'aria-live': 'polite' });
                    sezProva.appendChild(h('div', null, h('div.riga', null, h('span', null, 'PDF ' + c.pdf + ': '), inp, h('button.chip', { type: 'button', 'aria-label': 'Mostra la pagina ' + c.pdf + ' del PDF', onclick: () => { disegnaPagina(g, c.pdf, t, n); } }, '👁️')), n, t));
                    return { c, inp };
                });
                sezProva.appendChild(h('button.btn', { type: 'button', 'aria-label': 'Conferma la prova', onclick: () => {
                        salva(MappaLibro.conProva(rec, campi.map(x => ({ pdf: x.c.pdf, stampata: x.c.stampata, letta: x.inp.value })), ymd(new Date())));
                        sezProva.textContent = '';
                    } }, '✅ Conferma prova'));
            };
            const corpo = h('div', null, riga, sceltaFonte, sezB, sezC, h('button.chip', { type: 'button', 'aria-label': 'Prova la corrispondenza su 3 pagine', onclick: avviaProva }, '🧪 Prova a 3 pagine'), sezProva);
            foglio({ titolo: '📄 Pagine di ' + g.libro.nome, corpo, allaChiusura: () => {
                    if (rec) {
                        if (rec.lettura)
                            g.libro.lettura = rec.lettura;
                        g.libro.mappa = rec.mappa;
                    }
                    esito.textContent = descrivi(g);
                } });
        }
        function daIncollate() {
            const fs = incollate.value.split('\n').map(x => x.trim()).filter(Boolean).map((name, i) => ({ id: 'man-' + i, name, mimeType: '' }));
            return classifica(fs);
        }
        function valori() {
            const m = daIncollate(), nomi = (xs, tutti = false) => xs.filter(f => tutti || scelti.has(f.id)).map(f => f.name);
            const libriMan = [...m.libri.entries()].map(([nome, files]) => daRecord({ nome, pdf: files.map(f => f.name) }));
            const libriDrv = gruppi.filter(g => g.usa).map(g => g.libro), visti = new Set(libriDrv.map(l => l.nome));
            return { libri: [...libriDrv, ...libriMan.filter(l => !visti.has(l.nome))],
                slide: [...nomi(altri.slide), ...nomi(m.altri.slide, true)], guide: [...nomi(altri.guide), ...nomi(m.altri.guide, true)],
                indici: [...nomi(altri.indici), ...nomi(m.altri.indici, true)], quiz: [...nomi(altri.quiz), ...nomi(m.altri.quiz, true)],
                vietati: [...altri.vietati, ...m.altri.vietati].map(f => f.name) };
        }
        const nomiNoti = () => [...gruppi.flatMap(g => g.files), ...altri.slide, ...altri.guide, ...altri.quiz, ...altri.indici, ...altri.vietati].map(f => f.name)
            .concat(incollate.value.split('\n').map(x => x.trim()).filter(Boolean));
        const el = h('div.fonti', null, h('button.btn.neutro', { type: 'button', onclick: () => { cercaDrive(); } }, '🔎 Cerca materiale su Drive'), stato, elenco, h('details', { open: (!Drive.pronto && !!iniziali) || undefined }, h('summary', null, '📎 Fonti senza Drive (nomi dei file da allegare all\'AI)'), h('p.piccolo.tenue', null, 'Scrivi un nome per riga o scegli i file: l\'app legge solo il nome, i file li alleghi tu alla chat dell\'AI.'), incollate, chipFile(daFile, 'Scegli i file'), h('p.piccolo.tenue', null, 'Misura le pagine di un libro dal dispositivo: l\'app legge i numeri di pagina del PDF qui (il file non viene salvato né inviato).'), chipFile(daPdf, 'Scegli i PDF')));
        return { el, valori, nomiNoti };
    }
    function regoleDossier(nome, codice, stepV, nomiFile, escl = escluseLette()) {
        if (!nome)
            return { d: null, regole: [], problemi: [] };
        const dati = datiDossier(nome, codice), oggiY = ymd(new Date());
        const d0 = Dossier.calcola(dati, { materia: nome, step: stepV, oggi: oggiY });
        const d = d0.tentativi || !d0.step ? d0 : Dossier.calcola(dati, { materia: nome, oggi: oggiY });
        const regole = Dossier.regole(d, escl);
        return { d, regole, problemi: Dossier.controllaPrivacy(regole.join('\n'), { email: Privacy.accLocale(), dispositivo: Privacy.idDispositivo(), nomiFile }) };
    }
    return { raccoltaFonti, datiDossier, regoleDossier, idGiaUsati, copia, esclusi, salvaEsclusi, vietato };
})();

const PROFILO_STANDARD = { perScheda: 18, opzioni: 4, quoteLivello: [25, 35, 25, 15], rangeScheda: [[4, 5], [6, 7], [4, 5], [2, 3]], spiegazioneMin: 600, confutazioneMin: 30,
    tolLivello: 3, tolPosizione: 10, lungaMax: 25, schedeStep: [18, 25], brac: [45, 50] };
const Validatore = (() => {
    const LETTERE = 'ABCD';
    const oggetto = (v) => !!v && typeof v === 'object' && !Array.isArray(v);
    const testo = (v) => typeof v === 'string' ? v : '';
    const s = (x) => typeof x === 'string' ? x.trim() : x == null ? '' : String(x).trim();
    function letteraDichiarata(sp) {
        const m = /RISPOSTA ESATTA\s*:\s*([A-D])\s*[)\].:]/.exec(String(sp || ''));
        return m ? LETTERE.indexOf(m[1]) : null;
    }
    const citazioni = (x) => (String(x || '').match(/\[\[[^\]]+\]\]/g) || []);
    const numeriPagina = (x) => new Set((String(x).match(/\d+/g) || []).map(Number));
    const normSem = (x) => s(x).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/\b(il|lo|la|i|gli|le|un|uno|una)\b/g, ' ').replace(/[^a-z0-9]+/g, ' ').replace(/\s+/g, ' ').trim();
    const doppioniSem = (a) => a.some((x, i) => a.some((y, j) => { if (j >= i)
        return false; const nx = normSem(x), ny = normSem(y), corta = nx.length < ny.length ? nx : ny, lunga = nx.length < ny.length ? ny : nx; return corta !== lunga && corta.split(' ').length >= 3 && (' ' + lunga + ' ').includes(' ' + corta + ' '); }));
    const fonteNorm = (x) => { const v = s(x), m = /^\s*(?:pagina|pag\.?|p\.?)\s*[:#-]?\s*(\d+)\s*$/i.exec(v); return m ? 'Pagina ' + Number(m[1]) : v; };
    const rispostaEsplicita = (sp) => { const m = /RISPOSTA ESATTA\s*:\s*([A-D])\s*[)\].:-]\s*([^\n.]{3,240})/i.exec(sp); return m ? { lettera: LETTERE.indexOf(m[1].toUpperCase()), testo: normSem(m[2]) } : null; };
    function bloccanti(q, P = PROFILO_STANDARD) {
        const b = [], o = Array.isArray(q.opzioni) ? q.opzioni : [];
        if (!s(q.domanda))
            b.push('testo mancante');
        const tipo = s(q.tipo) || 'mcq', piene = (v) => Array.isArray(v) ? v.map(s).filter(Boolean) : [];
        if (tipo !== 'mcq') {
            if (tipo === 'completamento') {
                if (!s(q.domanda).includes('___'))
                    b.push('completamento senza «___» nel testo');
                if (!piene(q.risposte).length)
                    b.push('completamento senza risposte');
            }
            else if (tipo === 'ordinamento') {
                const n = piene(q.elementi).length;
                if (n < 3 || n > 7)
                    b.push(n + ' elementi da ordinare invece di 3–7');
            }
            else if (tipo === 'aperta' || tipo === 'codice') {
                const n = piene(q.rubrica).length;
                if (n < 2 || n > 5)
                    b.push(n + ' punti di rubrica invece di 2–5');
                if (!s(q.rispostaModello))
                    b.push('manca la rispostaModello');
                if (tipo === 'codice' && !s(q.linguaggio))
                    b.push('codice senza linguaggio');
            }
            else
                b.push('tipo «' + tipo + '» sconosciuto');
            return b;
        }
        if (o.length !== P.opzioni)
            b.push(o.length + ' opzioni invece di ' + P.opzioni);
        const e = Number(q.esatta);
        if (!Number.isInteger(e) || e < 0 || e >= P.opzioni || e >= o.length)
            b.push('«esatta» fuori da 0..' + (P.opzioni - 1));
        return b;
    }
    const pct = (n, tot) => tot ? Math.round(n * 100 / tot) : 0;
    const livelloDi = (q) => { const n = Number(s(q.livelloCognitivo).replace(/^L/i, '')) || Number(s(q.livello).replace(/^L/i, '')); return n >= 1 && n <= 4 ? n : 0; };
    function rapporto(p, extra = {}, P = PROFILO_STANDARD) {
        const quiz = (p.quiz || []).filter(q => q && typeof q === 'object'), tot = quiz.length;
        const bloccanti = (extra.bloccanti || []).slice(), avvisi = [], righe = [];
        if (extra.duplicati && extra.duplicati.length)
            avvisi.push(extra.duplicati.length + ' domande ripetute tra parti: tengo la più recente (' + extra.duplicati.slice(0, 3).join('; ') + (extra.duplicati.length > 3 ? '…' : '') + ')');
        if (!tot)
            return { bloccanti, avvisi, righe: ['Nessuna domanda valida'] };
        const perScheda = new Map();
        for (const q of quiz) {
            const n = ImportaParti.numScheda(q.scheda);
            if (n)
                perScheda.set(n, (perScheda.get(n) || 0) + 1);
        }
        if (perScheda.size) {
            const storte = [...perScheda].filter(([, c]) => c !== P.perScheda).sort((a, b) => a[0] - b[0]);
            righe.push(perScheda.size + ' schede · ' + tot + ' domande');
            if (storte.length)
                avvisi.push('Schede con domande ≠ ' + P.perScheda + ': ' + storte.slice(0, 6).map(([n, c]) => 'S' + String(n).padStart(2, '0') + '=' + c).join(', ') + (storte.length > 6 ? '…' : ''));
            if (extra.completo !== false && (perScheda.size < P.schedeStep[0] || perScheda.size > P.schedeStep[1]))
                avvisi.push(perScheda.size + ' schede nello step (attese ' + P.schedeStep.join('–') + ')');
        }
        else
            righe.push(tot + ' domande');
        const liv = [0, 0, 0, 0];
        for (const q of quiz) {
            const l = livelloDi(q);
            if (l)
                liv[l - 1]++;
        }
        const lp = liv.map(n => pct(n, tot));
        righe.push('Livelli L1–L4: ' + lp.join('/') + '% (attesi ' + P.quoteLivello.join('/') + ')');
        if (lp.some((x, i) => Math.abs(x - P.quoteLivello[i]) > P.tolLivello))
            avvisi.push('Livelli fuori soglia (±' + P.tolLivello + '): ' + lp.join('/') + '% invece di ' + P.quoteLivello.join('/'));
        const pos = Array(P.opzioni).fill(0);
        let lunga = 0;
        for (const q of quiz) {
            const e = Number(q.esatta), o = (q.opzioni || []).map(x => s(x).length);
            if (e >= 0 && e < P.opzioni)
                pos[e]++;
            if (o.length > 1 && e >= 0 && e < o.length && Locale.correttaLunga((q.opzioni || []).map(s), e))
                lunga++;
        }
        const pp = pos.map(n => pct(n, tot));
        righe.push('Esatta in A/B/C/D: ' + pp.join('/') + '% · corretta più lunga: ' + pct(lunga, tot) + '%');
        if (pp.some(x => Math.abs(x - 100 / P.opzioni) > P.tolPosizione))
            avvisi.push('Posizione dell\'esatta sbilanciata: ' + pp.join('/') + '% (attesa ~' + Math.round(100 / P.opzioni) + '% ciascuna)');
        if (pct(lunga, tot) > P.lungaMax)
            avvisi.push('La corretta è la più lunga nel ' + pct(lunga, tot) + '% delle domande (attesa ≤ ' + P.lungaMax + '%): si indovina dalla lunghezza');
        const gem = new Map();
        for (const q of quiz) {
            const g = s(q.coppiaGemellaId);
            if (g)
                gem.set(g, (gem.get(g) || 0) + 1);
        }
        const coppie = [...gem.values()].filter(n => n >= 2).length, sole = [...gem].filter(([, n]) => n < 2).map(([g]) => g);
        const schede = perScheda.size || Math.ceil(tot / P.perScheda), attese = Math.floor(schede / 3);
        righe.push('Coppie gemelle complete: ' + coppie);
        if (coppie < attese)
            avvisi.push('Coppie gemelle: ' + coppie + ' (attese ≥ ' + attese + ', una ogni 3 schede)');
        if (sole.length)
            avvisi.push(sole.length + ' gemelle senza l\'altra metà: ' + sole.slice(0, 3).join(', ') + (sole.length > 3 ? '…' : ''));
        const senzaErrore = quiz.filter(q => !s(q.erroreTipico)).length;
        if (senzaErrore)
            avvisi.push(senzaErrore + ' domande senza «erroreTipico»');
        const conSd = quiz.filter(q => q.spiegazioneDistrattori !== undefined);
        const sdStorte = (conSd.length || perScheda.size ? quiz : []).filter(q => !(Array.isArray(q.spiegazioneDistrattori) && q.spiegazioneDistrattori.length === P.opzioni - 1)).length;
        if (sdStorte)
            avvisi.push(sdStorte + ' domande senza ' + (P.opzioni - 1) + ' «spiegazioneDistrattori»');
        const daVerificare = quiz.filter(q => /da verificare|p\.\s*_{2,}/i.test(s(q.fonte))).length;
        if (daVerificare)
            avvisi.push(daVerificare + ' fonti «da verificare» o senza pagina');
        const fuori = (m) => m < P.brac[0] || m > P.brac[1];
        const ps = (p.programmaCalendario && p.programmaCalendario.pianoStrutturato) || {};
        const brac = (Array.isArray(ps.sottoSchede) ? ps.sottoSchede : Array.isArray(p.sottoSchede) ? p.sottoSchede : []).map(x => Number(x && (x.durataBracMin || x.durataMin)) || 0).filter(Boolean);
        if (brac.some(fuori))
            avvisi.push('Blocchi di studio fuori ' + P.brac.join('–') + ' min (BRAC): ' + brac.filter(fuori).join(', '));
        return { bloccanti, avvisi, righe };
    }
    function analizza(qs, P = PROFILO_STANDARD) {
        const problemi = [], add = (sev, id, msg) => { problemi.push({ sev, id, msg }); };
        const visti = new Set(), schede = new Map(), gemelle = new Map();
        const lv = [0, 0, 0, 0], es = [0, 0, 0, 0];
        let lunga = 0;
        qs.forEach((q0, i) => {
            if (!oggetto(q0)) {
                add('err', '(riga ' + (i + 1) + ')', 'elemento non valido');
                return;
            }
            const q = q0, id = testo(q.id) || '(riga ' + (i + 1) + ')';
            const mcq = !testo(q.tipo) || q.tipo === 'mcq';
            for (const k of mcq ? CHIAVI_QUIZ : CHIAVI_BASE_V4)
                if (!(k in q))
                    add('err', id, 'chiave mancante: ' + k);
            for (const k of Object.keys(q))
                if (!CHIAVI_QUIZ.includes(k) && !CHIAVI_V4.includes(k) && !FACOLTATIVE.includes(k))
                    add('warn', id, 'chiave in più: ' + k);
            if ('concetto' in q && (typeof q.concetto !== 'string' || !q.concetto.trim() || q.concetto.length > 60))
                add('warn', id, 'concetto: 2–5 parole (al massimo 60 caratteri); senza, l\'app lo assegna da sola');
            if (testo(q.id)) {
                if (visti.has(id))
                    add('err', id, 'ID duplicato');
                visti.add(id);
            }
            const L = q.livelloCognitivo;
            const lOk = typeof L === 'number' && [1, 2, 3, 4].includes(L);
            if (!lOk)
                add('err', id, 'livelloCognitivo deve essere un numero da 1 a 4, senza virgolette');
            else {
                lv[L - 1]++;
                if (q.livello !== 'L' + L)
                    add('err', id, 'livello (' + String(q.livello) + ') non coincide con livelloCognitivo (' + L + ')');
            }
            const o = q.opzioni;
            if (testo(q.domanda).trim().length < 10)
                add('err', id, 'domanda mancante o troppo breve');
            if (RIF_TESTO.test(testo(q.domanda)))
                add('err', id, 'la domanda cita «il testo/la fonte»: riscrivila sull\'argomento, autonoma come in un esame');
            if (!mcq) {
                if (!testo(q.fonte).trim())
                    add('err', id, 'fonte mancante');
                else if (/verificar/i.test(testo(q.fonte) + ' ' + testo(q.spiegazione)))
                    add('err', id, 'pagina «da verificare»: vietata');
                const nome = testo(q.scheda) || '(senza scheda)', s = schede.get(nome) || { nome, n: 0, lv: [0, 0, 0, 0], es: [0, 0, 0, 0], seq: [] };
                s.n++;
                if (lOk)
                    s.lv[L - 1]++;
                schede.set(nome, s);
                return;
            }
            else if (/tutte le precedenti|nessuna delle precedenti/i.test(testo(q.domanda) + ' ' + (Array.isArray(o) ? o.join(' ') : '')))
                add('warn', id, 'usa «tutte/nessuna delle precedenti»');
            const esOk = Number.isInteger(q.esatta) && q.esatta >= 0 && q.esatta < P.opzioni;
            if (!Array.isArray(o) || o.length !== P.opzioni || o.some(x => typeof x !== 'string' || !x.trim()))
                add('err', id, 'servono esattamente ' + P.opzioni + ' opzioni testuali');
            else {
                const op = o;
                if (new Set(op.map(normSem)).size < P.opzioni || doppioniSem(op))
                    add('err', id, new Set(op.map(x => x.trim().toLowerCase())).size < P.opzioni ? 'opzioni duplicate' : 'opzioni semanticamente duplicate');
                if (!esOk)
                    add('err', id, 'esatta deve essere un intero da 0 a ' + (P.opzioni - 1));
                else {
                    const e = q.esatta, c = op[e], altre = op.filter((_, j) => j !== e);
                    es[e]++;
                    const lv = Locale.correttaLunga(op, e);
                    if (lv) {
                        lunga++;
                        add(lv === 2 ? 'err' : 'info', id, lv === 2 ? 'la risposta corretta è marcatamente più lunga dei distrattori' : 'la risposta corretta è la più lunga');
                    }
                    const numero = (s) => /^[+-]?(?:\d+(?:[.,]\d+)?|[.,]\d+)(?:e[+-]?\d+)?$/i.test(s.trim()) ? Number(s.trim().replace(',', '.')) : NaN;
                    if (altre.some(x => !(Number.isFinite(numero(c)) && Number.isFinite(numero(x)) && numero(c) !== numero(x)) && x.toLowerCase().includes(c.toLowerCase())))
                        add('err', id, 'il testo della corretta è contenuto in un distrattore');
                    if (c.length < 0.45 * Math.min(...altre.map(x => x.length)))
                        add('warn', id, 'la corretta è molto più corta delle altre: si nota');
                    const dich = letteraDichiarata(testo(q.spiegazione));
                    if (dich !== null && dich !== e)
                        add('err', id, 'la spiegazione dice «RISPOSTA ESATTA: ' + LETTERE[dich] + ')» ma esatta = ' + e + ' (' + LETTERE[e] + ')');
                }
            }
            if (!esOk && !(Array.isArray(o) && o.length === P.opzioni) && 'esatta' in q && !Number.isInteger(q.esatta))
                add('err', id, 'esatta deve essere un intero da 0 a ' + (P.opzioni - 1));
            const sd = q.spiegazioneDistrattori;
            if (!Array.isArray(sd) || sd.length !== P.opzioni - 1 || sd.some(x => typeof x !== 'string' || x.trim().length < P.confutazioneMin))
                add('err', id, 'spiegazioneDistrattori: servono ' + (P.opzioni - 1) + ' confutazioni (almeno ' + P.confutazioneMin + ' caratteri ciascuna)');
            else {
                if (new Set(sd.map(normSem)).size < P.opzioni - 1)
                    add('err', id, 'spiegazioneDistrattori: confutazioni duplicate o semanticamente uguali');
                if (sd.some(x => /(?:questa|tale) (?:opzione|risposta).{0,25}(?:sbagliat|non (?:è|e) corrett)|non pertinente senza|semplicemente errat/i.test(String(x))))
                    add('err', id, 'spiegazioneDistrattori: confutazioni generiche, serve il motivo specifico');
            }
            if (!Array.isArray(q.distractorTypes) || q.distractorTypes.length !== P.opzioni - 1)
                add('err', id, 'distractorTypes: servono ' + (P.opzioni - 1) + ' stringhe');
            if (!testo(q.erroreTipico).trim())
                add('err', id, 'erroreTipico vuoto o null');
            const sp = testo(q.spiegazione), fonte = testo(q.fonte).trim();
            if (typeof q.spiegazione !== 'string')
                add('err', id, 'spiegazione mancante');
            else {
                if (sp.length < P.spiegazioneMin)
                    add('warn', id, 'spiegazione corta (' + sp.length + ' caratteri, minimo ~' + P.spiegazioneMin + ')');
                if (!citazioni(sp).length)
                    add('warn', id, 'nella spiegazione manca la citazione [[Manuale, p. X]]');
                else if (fonte) {
                    const pf = numeriPagina(fonte), ps = numeriPagina(citazioni(sp).join(' '));
                    if (pf.size && ![...pf].some(n => ps.has(n)))
                        add('warn', id, 'la citazione nella spiegazione non coincide con fonte');
                }
            }
            if (!fonte)
                add('err', id, 'fonte mancante');
            else {
                if (/verificar/i.test(fonte + ' ' + sp))
                    add('err', id, 'pagina «da verificare»: vietata');
                if (!oggetto(q.sourceRef) && q.sourceRef !== q.fonte)
                    add('warn', id, 'sourceRef diverso da fonte');
            }
            if (lOk) {
                const d = normSem(q.domanda), recupero = /^(qual e|quale e|come si definisce|indica|riconosci|che cosa e)\b/.test(d), alto = /(caso|scenario|situazione|dati|risultati|confront|analizz|valut|relazione|conseguenza|applic)/.test(d);
                if (L === 4 && recupero && !alto)
                    add('err', id, 'Bloom L4 dichiarato ma la richiesta effettiva è di riconoscimento/recupero');
                if (L === 1 && alto && d.split(' ').length > 8)
                    add('err', id, 'Bloom L1 dichiarato ma la richiesta effettiva richiede applicazione o analisi');
            }
            const gid = testo(q.coppiaGemellaId);
            if (gid) {
                const a = gemelle.get(gid) || [];
                a.push({ id, scheda: testo(q.scheda) });
                gemelle.set(gid, a);
            }
            const nome = testo(q.scheda) || '(senza scheda)';
            const s = schede.get(nome) || { nome, n: 0, lv: [0, 0, 0, 0], es: [0, 0, 0, 0], seq: [] };
            s.n++;
            if (lOk)
                s.lv[L - 1]++;
            if (esOk) {
                s.es[q.esatta]++;
                s.seq.push(q.esatta);
            }
            schede.set(nome, s);
        });
        schede.forEach(s => {
            const chi = 'scheda ' + s.nome;
            if (s.n !== P.perScheda)
                add('err', chi, 'ha ' + s.n + ' domande invece di ' + P.perScheda + ' (può essere normale solo se hai caricato una parte del file)');
            else {
                P.rangeScheda.forEach(([a, b], k) => { if (s.lv[k] < a || s.lv[k] > b)
                    add('warn', chi, 'livello L' + (k + 1) + ': ' + s.lv[k] + ' domande (atteso ' + a + '–' + b + ')'); });
                if (s.es.filter(x => x > 0).length < 3)
                    add('warn', chi, 'la risposta esatta usa meno di 3 posizioni diverse');
            }
            for (let i = 2; i < s.seq.length; i++)
                if (s.seq[i] === s.seq[i - 1] && s.seq[i] === s.seq[i - 2]) {
                    add('warn', chi, 'risposta esatta nella stessa posizione (' + LETTERE[s.seq[i]] + ') per 3 domande di fila');
                    break;
                }
        });
        gemelle.forEach((a, k) => {
            if (a.length === 1)
                add('info', 'gemella ' + k, 'membro presente: ' + a[0].id + ' (scheda ' + a[0].scheda + '). L\'altro membro deve stare in una scheda diversa.');
            else if (new Set(a.map(x => x.scheda)).size < a.length)
                add('warn', 'gemella ' + k, 'i due membri stanno nella stessa scheda');
        });
        const n = qs.length;
        if (n >= P.perScheda && 100 * lunga / n > P.lungaMax)
            add('err', 'insieme', 'la corretta è la più lunga nel ' + Math.round(100 * lunga / n) + '% dei casi (massimo ' + P.lungaMax + '%)');
        if (n >= 2 * P.perScheda) {
            es.forEach((c, j) => { const p = 100 * c / n; if (Math.abs(p - 100 / P.opzioni) > P.tolPosizione)
                add('warn', 'insieme', 'esatta=' + j + ' nel ' + Math.round(p) + '% dei casi (atteso ~' + Math.round(100 / P.opzioni) + '%)'); });
            P.quoteLivello.forEach((t, k) => { const p = 100 * lv[k] / n; if (Math.abs(p - t) > P.tolLivello)
                add('warn', 'insieme', 'L' + (k + 1) + ' al ' + Math.round(p) + '% (atteso ' + t + '% ±' + P.tolLivello + ')'); });
        }
        const conErrori = new Set(problemi.filter(p => p.sev === 'err').map(p => p.id));
        const pronte = qs.filter((q, i) => oggetto(q) && !conErrori.has(testo(q.id) || '(riga ' + (i + 1) + ')')).length;
        return { problemi, n, lv, es, lunga, schede: [...schede.values()].map(({ nome, n: nn, lv: l, es: e }) => ({ nome, n: nn, lv: l, es: e })), gemelle: gemelle.size, pronte };
    }
    function valida(qs, P = PROFILO_STANDARD) {
        const blocchi = new Map(), visti = new Set();
        let pronte = 0;
        qs.forEach((q, i) => {
            const id = oggetto(q) && testo(q.id) ? testo(q.id) : '(riga ' + (i + 1) + ')';
            const b = oggetto(q) ? bloccanti(q, P) : ['non è una domanda'];
            if (visti.has(id))
                b.push('ID doppio: vale la prima domanda con questo id');
            visti.add(id);
            if (b.length)
                blocchi.set(id, [...(blocchi.get(id) || []), ...b]);
            else
                pronte++;
        });
        const analisi = analizza(qs, P), globale = (p) => /^(scheda |insieme|gemella )/.test(p.id);
        return { bloccanti: blocchi, qualita: analisi.problemi.filter(p => !globale(p)), insieme: analisi.problemi.filter(globale), pronte, analisi };
    }
    const FACOLTATIVE = ['concetto'];
    const CHIAVI_V4 = ['tipo', 'risposte', 'elementi', 'rubrica', 'rispostaModello', 'linguaggio'];
    const CHIAVI_BASE_V4 = ['id', 'stepId', 'scheda', 'categoria', 'livelloCognitivo', 'livello', 'domanda', 'fonte', 'sourceRef'];
    const BUCHI = /\[\s*(?:\.\.\.|…)?\s*\]|_{4,}|…|\.{3}/g;
    const PREFISSO = /^\s*(?:\d{1,2}|[a-z])[.)]\s+/i;
    function ripara(qs) {
        const log = [];
        const out = qs.map(q0 => {
            if (!oggetto(q0))
                return q0;
            const q = { ...q0 }, id = testo(q.id) || '?';
            for (const k of Object.keys(q))
                if (!CHIAVI_QUIZ.includes(k) && !CHIAVI_V4.includes(k) && !FACOLTATIVE.includes(k)) {
                    log.push(id + ': rimossa la chiave in più «' + k + '»');
                    delete q[k];
                }
            if (typeof q.domanda === 'string' && RIF_TESTO_INIZIO.test(q.domanda)) {
                const d = q.domanda.replace(RIF_TESTO_INIZIO, '');
                if (d.length >= 10) {
                    q.domanda = d.charAt(0).toUpperCase() + d.slice(1);
                    log.push(id + ': tolto «secondo il testo» all\'inizio della domanda');
                }
            }
            if (q.tipo === 'completamento' && typeof q.domanda === 'string') {
                const d = q.domanda.replace(BUCHI, '___');
                if (d !== q.domanda) {
                    log.push(id + ': segnaposto del buco reso «___»');
                    q.domanda = d;
                }
            }
            if (q.tipo === 'ordinamento' && Array.isArray(q.elementi) && q.elementi.some(e => typeof e === 'string' && PREFISSO.test(e))) {
                log.push(id + ': tolti i prefissi di numerazione dagli elementi');
                q.elementi = q.elementi.map(e => typeof e === 'string' ? e.replace(PREFISSO, '') : e);
            }
            for (const k of ['domanda', 'spiegazione', 'fonte', 'erroreTipico']) {
                const v = q[k];
                if (typeof v === 'string' && v !== v.trim()) {
                    log.push(id + ': tolti spazi superflui in «' + k + '»');
                    q[k] = v.trim();
                }
            }
            if (Array.isArray(q.opzioni) && q.opzioni.some(o => typeof o === 'string' && o !== o.trim())) {
                log.push(id + ': tolti spazi superflui nelle opzioni');
                q.opzioni = q.opzioni.map(o => typeof o === 'string' ? o.trim() : o);
            }
            if (typeof q.livelloCognitivo === 'string' && /^L?[1-4]$/i.test(q.livelloCognitivo.trim())) {
                log.push(id + ': livelloCognitivo da testo a numero');
                q.livelloCognitivo = Number(q.livelloCognitivo.trim().replace(/^L/i, ''));
            }
            if (typeof q.esatta === 'string' && /^[0-3]$/.test(q.esatta.trim())) {
                log.push(id + ': esatta da testo a numero');
                q.esatta = Number(q.esatta.trim());
            }
            if (Array.isArray(q.opzioni) && typeof q.spiegazione === 'string') {
                const r = rispostaEsplicita(q.spiegazione), op = q.opzioni.map(normSem);
                if (r && r.testo) {
                    const candidati = op.map((x, i) => ({ x, i })).filter(x => x.x && (r.testo === x.x || r.testo.includes(x.x) || x.x.includes(r.testo)));
                    if (candidati.length === 1) {
                        const e = candidati[0].i, prima = Number(q.esatta);
                        if (prima !== e) {
                            q.esatta = e;
                            log.push(id + ': esatta riallineata al testo della risposta (' + prima + ' → ' + e + ')');
                        }
                        if (r.lettera !== e) {
                            q.spiegazione = q.spiegazione.replace(/(RISPOSTA ESATTA\s*:\s*)[A-D]/i, '$1' + LETTERE[e]).replace(/\b(risposta|opzione)\s+(?:corretta\s+)?[A-D]\b/gi, (_m, a) => a + ' ' + LETTERE[e]);
                            log.push(id + ': lettera della risposta aggiornata a ' + LETTERE[e]);
                        }
                    }
                }
            }
            const lc = q.livelloCognitivo;
            if (typeof lc === 'number' && [1, 2, 3, 4].includes(lc) && q.livello !== 'L' + lc) {
                log.push(id + ': livello allineato a livelloCognitivo (' + (q.livello === undefined ? 'mancante' : String(q.livello)) + ' → L' + lc + ')');
                q.livello = 'L' + lc;
            }
            const f = fonteNorm(q.fonte), sr = fonteNorm(q.sourceRef);
            if (f && q.fonte !== f) {
                q.fonte = f;
                log.push(id + ': formato fonte normalizzato');
            }
            if (f && !oggetto(q.sourceRef) && q.sourceRef !== f) {
                log.push(id + (sr !== f ? ': sourceRef reso uguale a fonte' : ': formato sourceRef normalizzato'));
                q.sourceRef = f;
            }
            return q;
        });
        return { qs: out, log };
    }
    const promptCorrezione = (qs, problemi, o = {}) => DiagnosiQuiz.promptCorrezione(qs, problemi, o).testo;
    return { PROFILO_STANDARD, LETTERE, letteraDichiarata, citazioni, bloccanti, rapporto, analizza, valida, ripara, promptCorrezione };
})();
