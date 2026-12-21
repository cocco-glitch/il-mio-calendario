"use strict";
const Lezione = (() => {
    const LIVELLI = ['breve', 'media', 'dettagliata'];
    const str = (x) => (typeof x === 'string' ? x : '');
    const liv = (x) => (LIVELLI.includes(x) ? x : 'media');
    const pagine = (x) => Array.from(new Set((Array.isArray(x) ? x : []).map(Number)
        .filter(n => Number.isInteger(n) && n > 0))).sort((a, b) => a - b);
    const idDi = (fileId, p) => 'lz-' + impronta(fileId + '|' + pagine(p).join(','));
    const ogg = (x) => (x && typeof x === 'object' && !Array.isArray(x) ? x : null);
    const lista = (x) => (Array.isArray(x) ? x : []);
    function schermata(x) {
        const s = ogg(x);
        if (!s)
            return null;
        const d = lista(s.domande).map(ogg).filter(q => q && typeof q.q === 'string')
            .map(q => ({ ...q, giusta: str(q.giusta), opts: q.opts ? lista(q.opts).map(str) : undefined, esiti: lista(q.esiti).filter(e => e === 0 || e === 1) }));
        return { ...s, concetto: str(s.concetto), pagine: pagine(s.pagine), testo: str(s.testo), livello: liv(s.livello), domande: d };
    }
    function pulisci(x) {
        const r = ogg(x);
        if (!r || r.type !== 'lezione' || typeof r.id !== 'string')
            return null;
        const sch = lista(r.schermate).map(schermata).filter(Boolean), p = Number(r.pos);
        const pos = Number.isInteger(p) && p >= 0 && p < sch.length ? p : 0;
        return { ...r, id: r.id, type: 'lezione', updatedAt: Number(r.updatedAt) || 0, v: 1, fileId: str(r.fileId), pagine: pagine(r.pagine), titolo: str(r.titolo), livello: liv(r.livello), schermate: sch, pos };
    }
    const prendi = (id) => pulisci(Stato.prendi(id));
    const tutte = () => Stato.tutti('lezione').map(pulisci).filter(Boolean)
        .sort((a, b) => b.updatedAt - a.updatedAt);
    const salva = (l) => Stato.salva(l);
    function nuova(f) {
        const id = idDi(f.fileId, f.pagine), c = prendi(id);
        if (c) {
            if (f.piano && c.piano !== f.piano) {
                c.piano = f.piano;
                void salva(c);
            }
            return c;
        }
        const l = pulisci({ id, type: 'lezione', updatedAt: 0, fileId: f.fileId, pagine: f.pagine, titolo: f.titolo, livello: f.livello, schermate: [], pos: 0 });
        if (f.materia)
            l.materia = f.materia;
        if (f.voce)
            l.voce = f.voce;
        if (f.piano)
            l.piano = f.piano;
        void salva(l);
        return l;
    }
    function livelloAI(c) {
        const s = typeof Artefatto !== 'undefined' ? Artefatto.scelte() : null;
        return s && s.modo === 'manuale' ? s.genera : c === 'ripara' ? 'complex' : c === 'opzioni' ? 'quick' : 'default';
    }
    async function chiedi(c, msgs, onText) {
        const r = await IA.testo(msgs, 'genera', { livello: livelloAI(c), tronca: false, onText: onText && (x => { if (!/^Thinking\.*$/.test(x.text))
                onText(x.text); }) });
        return { testo: String(r.testo || '').trim(), modello: String(r.modello || '') };
    }
    const ISTR = {
        breve: 'in modo semplice: parole di tutti i giorni, un esempio concreto, 3-4 paragrafi brevi; chiudi con un paragrafo «Qui lascio fuori: …» che dice cosa semplifichi',
        media: 'in 4-6 paragrafi, con il ragionamento passo passo',
        dettagliata: 'in modo approfondito, 6-9 paragrafi: per ogni passaggio il perché (il meccanismo), le eccezioni o i casi limite e i collegamenti con gli altri concetti delle pagine, cioè quello che una spiegazione di base salta; se le pagine dicono poco, resta più breve invece di ripetere',
    };
    const NOMI = { breve: 'Semplice', media: 'Medio', dettagliata: 'Dettagliato' };
    const CIT = /\[(pp?)\.\s*([0-9ivxlcdm]+)(?:\s*[-–]\s*([0-9ivxlcdm]+))?\]/gi;
    const em = (s) => s.split(/\*{1,2}([^*\n]+?)\*{1,2}/).map((x, i) => i % 2 ? h('em', null, x) : x);
    const paragrafi = (t) => t.split(/\n\s*\n/).map(x => x.trim()).filter(Boolean);
    const etichetta = (l, n) => String((l.mappa && l.mappa.tratti.length ? MappaPagine.aStampata(l.mappa, n) : null) ?? n);
    const pagineTesto = (t, max) => t.map(p => '[p. ' + p.s + ']\n' + p.testo.replace(/\s+/g, ' ').trim().slice(0, max)).join('\n\n');
    function citazioni(testo, etichette) {
        const ok = new Set(etichette.map(e => e.toLowerCase())), dubbie = [];
        let totali = 0, trovate = 0, senza = 0, pa = 0;
        for (const par of paragrafi(testo)) {
            const m = Array.from(par.matchAll(CIT));
            if (!m.length) {
                if (/^\W*parag/i.test(par))
                    pa++;
                else if (!/^\W*(qui lascio fuori|ti serve sapere)/i.test(par))
                    senza++;
                continue;
            }
            for (const x of m) {
                totali++;
                if (ok.has(x[2].toLowerCase()) && (!x[3] || ok.has(x[3].toLowerCase())))
                    trovate++;
                else
                    dubbie.push(x[2]);
            }
        }
        return { totali, trovate, dubbie, senza, pa };
    }
    function controllo(testo, t) {
        const m = { fonte: 'mano', affidabilita: 'esatta', tratti: t.map(p => ({ pdfDa: p.n, pdfA: p.n, stampDa: p.s })) }, tutto = t.map(p => p.testo).join(' ').toLowerCase(), voci = (x) => MappaPagine.parole(x, 99).filter(w => tutto.includes(w)), da = new Map(t.map(p => [p.s.toLowerCase(), p.n])), out = [];
        for (const par of paragrafi(testo)) {
            let prima = 0;
            for (const x of Array.from(par.matchAll(CIT))) {
                const pezzo = par.slice(prima, x.index), n = da.get(x[2].toLowerCase()), f = n && x[3] ? da.get(x[3].toLowerCase()) : n;
                prima = (x.index || 0) + x[0].length;
                let pv = voci(pezzo);
                if (pv.length < 3)
                    pv = voci((pezzo.match(/\(([^)]+)\)/g) || []).join(' '));
                const v = n ? MappaPagine.verifica(m, 'p. ' + x[2], k => t.filter(p => p.n === k || k === n && p.n > n && p.n <= f).map(p => p.testo).join(' '), pv) : { esito: '❓', pagina: null };
                out.push(v.esito === '↔' ? { esito: v.esito, a: String(v.pagina) } : { esito: v.esito });
            }
        }
        return out;
    }
    function dividi(pag, concetti) {
        const ind = IndicePagine.costruisci('lezione', pag, { radice: Locale.radice, espandi: Locale.espandi }), tutte = pag.map(p => p.n);
        return concetti.slice(0, 8).map(c => {
            const r = IndicePagine.copertura(ind, [c]).riscontri.filter(x => x.punteggio > 0).sort((a, b) => b.punteggio - a.punteggio), top = r.length ? r[0].punteggio : 0;
            const p = r.filter(x => x.punteggio >= top / 5).slice(0, 3).map(x => x.n).sort((a, b) => a - b);
            return { concetto: c, pagine: p.length ? p : tutte };
        }).sort((a, b) => a.pagine[0] - b.pagine[0]);
    }
    const quanti = (t) => {
        const n = Math.max(t.length / 2.5, t.reduce((a, p) => a + p.testo.split(/\s+/).filter(Boolean).length, 0) / 500), z = Math.min(16, Math.max(3, Math.ceil(n * 1.2))), a = Math.min(z, Math.max(2, Math.round(n * .8)));
        return a === z ? String(a) : a + '-' + z;
    };
    async function dividiAI(t) {
        const da = new Map(t.map(p => [p.s.toLowerCase(), p.n])), max = Math.max(800, Math.min(5000, Math.floor(100000 / t.length)));
        const r = await IA.chiedi([{ role: 'user', content: 'Dividi queste pagine in ' + quanti(t) + ' concetti da spiegare uno per schermata, nell\'ordine in cui il libro li tratta. '
                    + 'Per ogni concetto: un titolo breve nella lingua delle pagine e le pagine che lo trattano, con le etichette tra [p. …]. '
                    + 'Solo JSON: {"concetti":[{"titolo":"…","pagine":["…"]}]}\n\n' + pagineTesto(t, max) }], 'genera', { livello: livelloAI('spiega'), tronca: false });
        const out = lista(ogg(r.j)?.concetti).map(ogg).filter(c => c && str(c.titolo).trim()).slice(0, 16).map(c => {
            const p = lista(c.pagine).flatMap(x => {
                const s = String(x).replace(/[[\]]/g, '').trim().replace(/^p+\.\s*/i, '').toLowerCase(), [a, z] = s.split(/\s*[-–]\s*/), n = da.get(s) || da.get(a), m = da.get(s) || (z ? da.get(z) : n);
                return n && m && m >= n ? Array.from({ length: m - n + 1 }, (_, i) => n + i) : [];
            });
            return { concetto: str(c.titolo).trim(), pagine: p.length ? pagine(p) : t.map(x => x.n) };
        });
        if (!out.length)
            throw Error('Claude non ha diviso le pagine in concetti');
        return out;
    }
    const prompt = (sc, t, liv, fig = '', gia = []) => 'Sei Wind, il tutor dell\'app. Spiega il concetto «' + sc.concetto + '» ' + ISTR[liv] + '.\n'
        + 'Usa SOLO le pagine qui sotto: niente che non ci sia scritto. Ogni paragrafo finisce con la pagina da cui viene, nella forma [p. N] (più pagine: [pp. N-M]). '
        + 'Se le pagine non bastano, dillo. Scrivi in italiano anche se le pagine sono in un\'altra lingua, con i termini tecnici anche in originale tra parentesi. '
        + 'Paragrafi separati da una riga vuota, senza titoli né elenchi. ' + Locale.PREREQ + (gia.length ? ' Già spiegati nelle schermate prima: ' + gia.join('; ') + '.' : '') + memoria(sc.concetto) + fig + '\n\n' + pagineTesto(pagDi(sc, t), 6000) + bordi(pagDi(sc, t), t);
    function bordi(p, t) {
        const piano = (x) => x.testo.replace(/\s+/g, ' ').trim(), a = p[0], z = p[p.length - 1];
        const prima = t.find(x => x.n === a.n - 1), dopo = t.find(x => x.n === z.n + 1);
        let out = '';
        if (prima && /^\p{Ll}/u.test(piano(a)))
            out += '\n\n[p. ' + prima.s + ', solo la fine: il discorso comincia qui]\n' + piano(prima).slice(-600);
        if (dopo && !/[.!?…:;»"”)\]]$/.test(piano(z))) {
            const d = piano(dopo), k = d.search(/[.!?…](\s|$)/);
            out += '\n\n[p. ' + dopo.s + ', solo l\'inizio: il discorso continua qui]\n' + d.slice(0, k >= 0 && k < 800 ? k + 1 : 800);
        }
        return out;
    }
    const didascalia = Locale.didascalia;
    const figureDi = (sc, t) => pagDi(sc, t).filter(p => didascalia(p.testo)).slice(0, 2);
    const pl = () => caricaChunk('pagina-libro.js', () => typeof PaginaLibro !== 'undefined');
    const figura = (lib, n, soloFigure = false) => pl().then(() => PaginaLibro.immagine(lib, n, soloFigure), () => null);
    const fl = caricaFigure;
    function libera() {
        if (typeof PaginaLibro !== 'undefined')
            PaginaLibro.libera();
        if (typeof PdfPezzi !== 'undefined' && !Lettore.ora())
            PdfPezzi.chiudi();
    }
    async function messaggio(lz, sc, t, fa) {
        const fig = figureDi(sc, t), lib = Stato.prendi(lz.fileId);
        if (!lib)
            return fa('');
        if (IN_ARTEFATTO) {
            const pc = await fl().then(() => FigureLibro.perClaude(lib, pagDi(sc, t)), () => null);
            if (pc)
                return [{ type: 'text', text: fa(pc.nota) }, ...pc.img.map(u => ({ type: 'image_url', image_url: { url: u } }))];
            const altre = pagDi(sc, t).filter(p => !fig.includes(p));
            fig.push(...altre.slice(0, 2 - fig.length));
        }
        const img = await Promise.all(fig.map(p => IN_ARTEFATTO ? figura(lib, p.n, !didascalia(p.testo)) : null));
        const si = fig.filter((_, k) => img[k]), no = fig.filter((p, k) => !img[k] && didascalia(p.testo));
        if (!si.length && fig.length && t.every(p => p.testo.trim().length < 50))
            throw Error('Immagine della pagina non disponibile');
        const pp = (x) => x.map(p => '[p. ' + p.s + ']').join(', ');
        const testo = fa((si.length ? '\nLe immagini allegate sono le pagine ' + pp(si) + ', con figure o tabelle: se servono al concetto, '
            + 'usale (cosa mostrano, come leggerle) citando la pagina; se non servono, ignorale.' : '')
            + (no.length ? '\nNelle pagine ' + pp(no) + ' c\'è una figura o una tabella che non vedi: se serve al concetto, rimanda al libro, senza descriverla.' : ''));
        return si.length ? [{ type: 'text', text: testo }, ...img.filter(Boolean).map(u => ({ type: 'image_url', image_url: { url: u } }))] : testo;
    }
    const chiaveMat = (m) => 'livello lezione ' + String(m || '').toLowerCase().trim();
    const preferito = (m) => { const x = MemoriaIA.migliori('spiegazioni', 'livello', 99).find(y => y.k === chiaveMat(m)); return x ? liv(x.v) : undefined; };
    function memoria(c) {
        const d = MemoriaIA.migliori('spiegazioni', 'termine', 3, c).map(x => x.k);
        return (d.length ? '\nConcetti che lo studente ha sbagliato di recente: ' + d.join('; ') + '. Spiegali con più cura.' : '') + MemoriaIA.linee('spiegazioni', 4);
    }
    function metti(sc, liv, testo, modello) {
        const altri = { ...(sc.altri || {}) };
        if (sc.testo && sc.livello !== liv)
            altri[sc.livello] = { testo: sc.testo, modello: sc.modello };
        delete altri[liv];
        sc.altri = altri;
        sc.testo = testo;
        sc.livello = liv;
        sc.modello = modello;
    }
    const inCorso = new Map(), ascolta = new Map();
    const chiave = (lz, i) => lz.id + '|' + i + '|' + lz.livello;
    const SENZA = 'Da completare in Claude: questa parte non è ancora scritta';
    function genera(lz, t, i) {
        const sc = lz.schermate[i], liv = lz.livello, k = chiave(lz, i);
        if (!sc || (sc.testo && sc.livello === liv))
            return Promise.resolve();
        const alt = sc.altri && sc.altri[liv];
        if (alt) {
            metti(sc, liv, alt.testo, alt.modello);
            void salva(lz);
            return Promise.resolve();
        }
        if (!IN_ARTEFATTO || !t.length)
            return Promise.reject(Error(SENZA));
        let p = inCorso.get(k);
        if (!p) {
            p = conCarattere(t.map(x => x.testo).join(' '), car => messaggio(lz, sc, t, f => prompt(sc, t, liv, f + car, lz.schermate.slice(0, lz.schermate.indexOf(sc)).map(x => x.concetto))).then(c => chiedi('spiega', [{ role: 'user', content: c }], x => ascolta.get(k)?.(x))))
                .then(r => { if (!r.testo)
                throw Error('risposta vuota'); metti(sc, liv, Locale.nonDalLibro(r.testo), r.modello); void salva(lz); })
                .finally(() => inCorso.delete(k));
            inCorso.set(k, p);
        }
        return p;
    }
    const ordina = (q, op) => op.sort((a, b) => impronta(q + a) < impronta(q + b) ? -1 : 1);
    function domandeDa(j) {
        const o = ogg(j), out = [];
        for (const x of lista(o?.domande).map(ogg)) {
            if (!x || out.length >= 5)
                continue;
            const q = str(x.q).trim(), op = Array.from(new Set(lista(x.opts).map(y => str(y).trim()).filter(Boolean))), g = str(x.giusta).trim();
            const giusta = /^[a-e]$/i.test(g) && !op.includes(g) ? op[g.toUpperCase().charCodeAt(0) - 65] : op.find(y => y.toLowerCase() === g.toLowerCase());
            if (q && giusta && op.length >= 3 && op.length <= 5)
                out.push({ q, opts: ordina(q, op), giusta, spieg: str(x.spieg).trim() });
        }
        const p = ogg(o?.perche), pq = str(p?.q).trim();
        if (pq && str(p.attesa).trim())
            out.push({ q: pq, giusta: str(p.attesa).trim(), perche: true });
        return out;
    }
    const pagDi = (sc, t) => { const x = t.filter(p => sc.pagine.includes(p.n)); return x.length ? x : t; };
    const promptDom = (sc, t, fig = '') => 'Sei Wind, il tutor dell\'app. Scrivi le domande di verifica sul concetto «' + sc.concetto + '», in italiano, dalle pagine qui sotto.\n'
        + 'Da 2 a 5 domande a scelta multipla, una per ogni punto chiave del concetto, con 4 opzioni plausibili e una sola giusta; poi una domanda «Perché…?» '
        + 'a risposta libera su una causa o un meccanismo. ' + Locale.REGOLA_LUNGA + ' Usa SOLO le pagine: ogni spiegazione e la risposta attesa finiscono con [p. N].\n'
        + 'Solo JSON: {"domande":[{"q":"…","opts":["…","…","…","…"],"giusta":"testo identico dell\'opzione giusta","spieg":"perché è giusta [p. N]"}],'
        + '"perche":{"q":"Perché …?","attesa":"risposta attesa in 1-2 frasi [p. N]"}}' + fig + '\n\n' + pagineTesto(pagDi(sc, t), 6000);
    function generaDomande(lz, t, i) {
        const sc = lz.schermate[i], k = 'd|' + lz.id + '|' + i;
        if (!sc || sc.domande.length)
            return Promise.resolve();
        if (!IN_ARTEFATTO || !t.length)
            return Promise.reject(Error(SENZA));
        let p = inCorso.get(k);
        if (!p) {
            p = messaggio(lz, sc, t, f => promptDom(sc, t, f)).then(c => IA.chiedi([{ role: 'user', content: c }], 'genera', { livello: livelloAI('domande'), tronca: false }))
                .then(r => { const d = domandeDa(r.j); if (!d.length)
                throw Error('nessuna domanda valida nella risposta'); return lunghe(lz, sc, i, d).then(() => { sc.domande = d; void salva(lz); }); })
                .finally(() => inCorso.delete(k));
            inCorso.set(k, p);
        }
        return p;
    }
    async function lunghe(lz, sc, i, ds) {
        const da = Locale.lungheDaRiparare(ds, Locale.contaLunghe(lz.schermate.filter((_, k) => k !== i).flatMap(s => s.domande))).da.map(k => ds[k]);
        if (!da.length)
            return;
        let nuove = [];
        try {
            nuove = lista(ogg((await IA.chiedi([{ role: 'user', content: Locale.promptOpzioni(sc.concetto, da) }], 'genera', { livello: livelloAI('opzioni'), tronca: false })).j)?.domande);
        }
        catch (e) {
            console.warn('Lezione: opzioni non riscritte', errore(e));
        }
        Locale.opzioniNuove(da, nuove).forEach((x, n) => { if (x)
            da[n].opts = ordina(da[n].q, da[n].opts); });
    }
    async function giudica(d, risposta) {
        const r = await IA.chiedi([{ role: 'user', content: 'Valuta la risposta di uno studente alla domanda «' + d.q + '».\nRisposta attesa (dal libro): «' + d.giusta
                    + '»\nRisposta dello studente: «' + risposta + '»\nÈ giusta se contiene l\'idea centrale, anche con parole diverse; le piccole imprecisioni non contano. '
                    + 'Solo JSON: {"ok":true|false,"commento":"1-2 frasi in italiano: cosa va e cosa manca"}' }], 'genera', { livello: livelloAI('domande'), tronca: false });
        const o = ogg(r.j);
        if (!o || typeof o.ok !== 'boolean')
            throw Error('giudizio illeggibile');
        return { ok: o.ok, commento: str(o.commento).trim() };
    }
    const nome = (c) => c.replace(/\s*[,;\n]+\s*/g, ' ').trim();
    const promptRip = (sc, d, t) => 'Sei Wind, il tutor dell\'app. Lo studente ha sbagliato questa domanda sul concetto «' + sc.concetto
        + '»: «' + d.q + '». Ha risposto «' + (d.perche ? d.risposta : d.scelta) + '»; la risposta giusta è «' + d.giusta + '».\n'
        + 'Rispiega SOLO il punto sbagliato in un altro modo rispetto alla spiegazione già data (un esempio concreto diverso o parole più semplici), in italiano, '
        + 'in 1-2 paragrafi brevi che finiscono con [p. N]. Usa SOLO le pagine qui sotto.' + (IN_ARTEFATTO ? '\nPoi una riga con solo === e sotto una variante della domanda sullo stesso punto, '
        + 'con parole e opzioni diverse, in JSON: {"q":"…","opts":["…","…","…","…"],"giusta":"testo identico dell\'opzione giusta","spieg":"perché è giusta [p. N]"}' : '')
        + memoria(sc.concetto) + carattereWind() + '\n\n' + (t.length ? pagineTesto(pagDi(sc, t), 6000) : '[spiegazione già data, dalle pagine]\n' + sc.testo);
    const riparando = new Map(), ascoltaR = new Map();
    const effimere = new WeakMap();
    function ripara(lz, t, sc, d) {
        let p = riparando.get(d);
        if (!p) {
            MemoriaIA.nota('spiegazioni', 'termine', sc.concetto, lz.materia || null);
            p = chiedi('ripara', [{ role: 'user', content: promptRip(sc, d, t) }], x => ascoltaR.get(d)?.(x.split(/\n\s*===/)[0])).then(r => {
                const [testo, js] = r.testo.split(/\n\s*===+\s*\n?/);
                if (!testo.trim())
                    throw Error('risposta vuota');
                if (!IN_ARTEFATTO)
                    return void effimere.set(d, { t: testo.trim(), m: r.modello });
                let w;
                try {
                    w = domandeDa({ domande: [JSON.parse(js.slice(js.indexOf('{'), js.lastIndexOf('}') + 1))] })[0];
                }
                catch (_) { }
                if (w && Locale.lungheDaRiparare([w]).da.length)
                    w.nonConta = true;
                d.ripara = testo.trim();
                d.rmod = r.modello;
                if (w)
                    sc.domande.splice(sc.domande.indexOf(d) + 1, 0, { ...w, variante: true });
                void salva(lz);
            }).finally(() => riparando.delete(d));
            riparando.set(d, p);
        }
        return p;
    }
    function consegna(lz) {
        const det = [];
        lz.schermate.forEach((sc, i) => sc.domande.forEach((d, j) => (d.nonConta ? [] : d.esiti || []).slice(d.inviati || 0).forEach((e, n) => det.push({ id: lz.id + '-' + i + '-' + j + '-' + ((d.inviati || 0) + n),
            q: d.q, giusta: d.giusta, spieg: d.spieg, ok: e === 1, scelta: d.perche ? d.risposta : d.scelta, concetto: nome(sc.concetto) }))));
        if (!det.length)
            return 'niente';
        if (!lz.voce || !trovaScheda(lz.voce))
            return 'senza';
        const g = det.filter(e => e.ok).length;
        Cattura.salva(lz.voce, { imc: 'quiz-risultato', pct: Math.round(100 * g / det.length), giuste: g, totale: det.length, livelli: [], debole: null, errori: false, verifica: true, origine: 'lezione',
            tentativo: lz.id + '-' + Date.now(), dettagli: det, focus: lz.schermate.map(s => nome(s.concetto)).join(', '), titoloScheda: lz.titolo, domandeSvolte: det.map(e => e.q),
            sbagliate: det.filter(e => !e.ok).map(e => [e.q, e.giusta, e.spieg || '']) });
        for (const sc of lz.schermate)
            for (const d of sc.domande)
                d.inviati = (d.esiti || []).length;
        void salva(lz);
        return 'inviati';
    }
    const errore = (e) => String(e?.message || e);
    function righe(testo, lib, ok, nuovo, cv = []) {
        let k = 0;
        return paragrafi(testo).map(par => {
            const p = h('p' + (nuovo ? '.arrivato' : ''));
            let da = 0;
            for (const x of Array.from(par.matchAll(CIT))) {
                p.append(...em(par.slice(da, x.index)), ' ');
                da = (x.index || 0) + x[0].length;
                const c = cv[k++] || { esito: '❓' }, pg = c.a || x[2], et = c.a ? 'p. ' + c.a : (x[3] ? 'pp. ' + x[2] + '-' + x[3] : 'p. ' + x[2]), no = c.esito === '✗' || c.esito === '⚠';
                p.append(ok.has(x[2].toLowerCase()) ? h('button.linguetta' + (no ? '.dubbia' : ''), { type: 'button', onclick: () => apriLibroA(lib, pg),
                    'aria-label': no ? 'Controlla sul libro: le parole del paragrafo non sono a pagina ' + pg : 'Apri la pagina ' + pg + ' del libro' }, et + (no ? '?' : ''))
                    : h('span.linguetta.dubbia', { title: 'Pagina non trovata tra quelle della lezione' }, et + '?'));
            }
            p.append(...em(par.slice(da)));
            return p;
        });
    }
    function frase(c, cv = []) {
        if (!c.totali)
            return 'Nessuna pagina citata: controlla sul libro.';
        const d = c.dubbie.length, sp = cv.filter(x => x.a).length, no = cv.filter(x => x.esito === '✗' || x.esito === '⚠').length;
        return 'Citazioni trovate: ' + c.trovate + ' su ' + c.totali
            + (d ? ' · ' + d + (d === 1 ? ' non trovata' : ' non trovate') + ' (p.\u00a0' + c.dubbie.join(', p.\u00a0') + ')' : '')
            + (sp ? ' · ' + sp + (sp === 1 ? ' spostata alla pagina accanto' : ' spostate alla pagina accanto') : '')
            + (no ? ' · ' + no + ' da controllare sul libro: le parole non sono sulla pagina' : '')
            + (c.senza ? ' · ' + c.senza + (c.senza === 1 ? ' paragrafo senza pagina' : ' paragrafi senza pagina') : '')
            + (c.pa ? ' · Paragoni non dal\u00a0libro:\u00a0' + c.pa : '');
    }
    function posaWind(v, el) {
        const L = 52, M = 8;
        let ult = false, mano = false, t = 0;
        const posa = () => {
            const b = el.closest('dialog')?.querySelector('.masc-tasto');
            if (!b || mano)
                return;
            const an = b.getAnimations();
            if (an.length)
                return void Promise.all(an.map(x => x.finished)).then(poi, poi);
            const a = b.getBoundingClientRect(), c = v.corpo.getBoundingClientRect(), te = el.querySelector('.lz-testo').getBoundingClientRect();
            if (ult && b.style.left.startsWith('calc')) {
                mano = true;
                return;
            }
            const re = (q) => [...el.querySelectorAll(q)].map(e => e.getBoundingClientRect()).filter(r => r.width);
            const tasti = re('button,a[href],input,select,summary,[role=button],img,.lz-traccia');
            const pieni = [...el.querySelectorAll('p,h3,label')].flatMap(e => { const r = document.createRange(); r.selectNodeContents(e); return [...r.getClientRects()]; })
                .filter(r => r.width).concat(tasti, re('.lz-voce-host,.scheletro'));
            const libero = (P, x, y) => y >= c.top && !P.some(r => x < r.right + M && x + L > r.left - M && y < r.bottom + M && y + L > r.top - M);
            const cerca = (P, giu) => { for (const x of [innerWidth - 14 - L, te.right - L, c.left + 14])
                for (let y = giu; y > c.top; y -= 8)
                    if (libero(P, x, y))
                        return [x, y]; };
            if (libero(pieni, a.left, a.top))
                return;
            const p = cerca(pieni, Math.min(innerHeight - 76 - L, c.bottom - L - M)) || (libero(tasti, a.left, a.top) ? null : cerca(tasti, c.bottom - L - M));
            if (p) {
                const [x, y] = p;
                Object.assign(b.style, { left: x + 'px', top: y + 'px', right: 'auto', bottom: 'auto' });
                ult = true;
                const dx = a.left - x, dy = a.top - y;
                if (muovi())
                    b.animate([{ transform: 'translate(' + dx + 'px,' + dy + 'px)' }, { transform: 'translate(' + dx / 2 + 'px,' + (dy / 2 - 24) + 'px)' }, { transform: 'none' }], { duration: 300, easing: 'cubic-bezier(.2,.7,.3,1)' });
            }
        };
        const poi = () => { clearTimeout(t); t = window.setTimeout(posa, 200); };
        const mo = new MutationObserver(poi), ro = new ResizeObserver(poi);
        mo.observe(el.closest('dialog') || el, { childList: true, subtree: true });
        ro.observe(el);
        el.addEventListener('scroll', poi, true);
        v.segnale.addEventListener('abort', () => { mo.disconnect(); ro.disconnect(); clearTimeout(t); });
    }
    function mostra(v, lz, lib, t) {
        const ok = new Set(t.map(p => p.s.toLowerCase()));
        const pos = h('p.lz-pos'), testo = h('div.lz-testo', { 'aria-live': 'polite' }), fonti = h('p.lz-fonti'), mod = h('p.lz-modello'), figs = h('div.lz-figure');
        const livelli = h('div.segmenti.lz-livelli', { role: 'group', 'aria-label': 'Livello della spiegazione' }), indietro = h('button.btn.neutro', { type: 'button', onclick: () => vai(-1) }, 'Indietro'), avanti = h('button.btn', { type: 'button', onclick: () => vai(1) }, 'Avanti');
        const sez = h('section.lz-dom', { 'aria-label': 'Verifica' }), consiglio = h('p.lz-consiglio', { role: 'status' });
        const lato = h('div.lz-lato', null, figs, h('div.lz-fonti-riga', null, fonti, mod), sez), su = () => [v.corpo, testo, lato].forEach(e => e.scrollTop = 0);
        const radice = h('div.lz', null, pos, livelli, testo, lato, h('div.lz-nav', null, indietro, avanti));
        v.corpo.append(radice);
        posaWind(v, radice);
        v.segnale.addEventListener('abort', libera);
        const figure = (sc) => void fl().then(() => FigureLibro.metti(figs, testo, lib, pagDi(sc, t)), () => undefined);
        const vai = (d) => {
            if (lz.pos + d >= lz.schermate.length) {
                const c = consegna(lz);
                v.chiudi();
                if (c !== 'inviati' && !lz.piano)
                    avviso(c === 'senza' ? 'Lezione salvata con le tue risposte. La padronanza si aggiorna solo dalle lezioni aperte da una scheda di Studio.' : 'Lezione salvata: la riprendi da qui quando vuoi.', 6000);
                return;
            }
            lz.pos = Math.max(0, lz.pos + d);
            void salva(lz);
            disegna();
            su();
        };
        const ultimo = (d) => (d.esiti || []).slice(-1)[0];
        const consiglia = (sc) => {
            const r = sc.domande.filter(d => !d.nonConta).map(ultimo);
            consiglio.textContent = r.includes(1) ? 'Concetto verificato: puoi andare avanti.'
                : r.length && r.every(x => x === 0) ? 'Nessuna giusta: rileggi la spiegazione o prova il livello Semplice, poi vai avanti quando vuoi.'
                    : !r.some(x => x != null) && sc.domande.some(d => ultimo(d) != null) ? 'Questa risposta non conta per la verifica: vai avanti quando vuoi.' : '';
        };
        const verdetto = (giusta, testoNo) => h('p.qz-verdetto.' + (giusta ? 'ok' : 'ko'), null, giusta ? 'Giusta' : testoNo);
        const prereq = (i) => {
            const oggi = ymd(new Date()), deb = lz.schermate.slice(0, i).map((s, k) => ({ s, k })).filter(({ s }) => {
                const m = lz.voce ? Stato.tutti('memoria').find(x => !x.deleted && x.sk === lz.voce && Concetti.slug(x.etichetta || '') === Concetti.slug(nome(s.concetto))) : undefined;
                const st = m ? Concetti.stato(m, oggi).stato : '';
                return st === 'da_studiare' || st === 'da_consolidare' || s.domande.length > 0 && s.domande.every(d => ultimo(d) === 0);
            });
            return deb.length ? h('p.lz-prereq', null, 'Prima di riprovare, ripassa: ', ...deb.map(x => h('button.btn-testo', { type: 'button',
                onclick: () => { lz.pos = x.k; void salva(lz); disegna(); su(); } }, x.s.concetto))) : null;
        };
        function riparo(sc, d, i, avvia) {
            if (d.variante)
                return null;
            const el = h('div.lz-ripara', { 'aria-live': 'polite' }), et = h('p.qz-etich', null, 'Wind lo rispiega in un altro modo'), pre = prereq(i), e = effimere.get(d);
            const ancora = () => el.replaceWith(riparo(sc, d, i, true));
            if (d.ripara || e) {
                el.append(et, ...righe(d.ripara || e.t, lib, ok, false), h('p.lz-modello', null, nomeModello(d.ripara ? d.rmod : e.m)));
                if (pre)
                    el.append(pre);
                return el;
            }
            if (!IA.unaChiave) {
                if (!pre)
                    return null;
                el.append(pre);
                return el;
            }
            if (!avvia && !riparando.has(d)) {
                el.append(h('button.btn.neutro', { type: 'button', onclick: ancora }, 'Rispiegamelo'));
                return el;
            }
            el.append(et, h('span.scheletro'), h('span.scheletro.corto'));
            ascoltaR.set(d, x => el.replaceChildren(et, ...paragrafi(x).map(r => h('p', null, r))));
            ripara(lz, t, sc, d).then(() => { ascoltaR.delete(d); if (lz.pos === i && !v.segnale.aborted)
                verifica(i); }, e => {
                ascoltaR.delete(d);
                if (v.segnale.aborted)
                    return;
                el.replaceChildren(h('p', null, 'Wind non è riuscito a rispiegare: ' + errore(e) + '.'), h('button.btn.neutro', { type: 'button', onclick: ancora }, 'Prova di nuovo'));
            });
            return el;
        }
        function scelta(sc, d) {
            const box = h('div.lz-q');
            const ridisegna = (fresca) => {
                box.className = 'lz-q' + (d.variante ? ' lz-variante' : '') + (fresca ? ' qz-appena' : '');
                const fatta = !!d.scelta && ultimo(d) !== undefined;
                box.replaceChildren(h('p.lz-qt', null, d.variante ? h('span.qz-etich', null, 'Variante · ') : null, d.q), h('div.qz-opz', { role: 'group', 'aria-label': d.q }, ...(d.opts || []).map((o, k) => {
                    const g = o === d.giusta, b = h('button.qz-opz-b' + (fatta ? g ? '.ok' : o === d.scelta ? '.ko' : '.spento' : ''), { type: 'button', disabled: fatta,
                        onclick: () => { d.scelta = o; d.esiti = [...(d.esiti || []), g ? 1 : 0]; void salva(lz); ridisegna(true); consiglia(sc); } }, h('span.qz-lett', null, 'ABCDE'[k]), h('span', null, o));
                    if (fatta && g) {
                        const sp = segnoSpunta();
                        sp.classList.add('qz-spunta');
                        b.append(sp);
                    }
                    return b;
                })));
                if (d.nonConta)
                    box.append(h('p.lz-nota', null, 'Non conta per la padronanza: la risposta giusta si riconosce dalla lunghezza.'));
                if (fatta)
                    box.append(h('div.qz-box', null, verdetto(d.scelta === d.giusta, 'Sbagliata: la risposta è «' + d.giusta + '»'), d.spieg ? h('div.lz-testo', null, ...righe(d.spieg, lib, ok, false)) : null));
                const r = fatta && d.scelta !== d.giusta ? riparo(sc, d, lz.pos, fresca) : null;
                if (r)
                    box.append(r);
            };
            ridisegna(false);
            return box;
        }
        function perche(sc, d) {
            const box = h('div.lz-q.qz-elabora');
            const ridisegna = (fresca) => {
                box.className = 'lz-q qz-elabora' + (fresca ? ' qz-appena' : '');
                if (d.giudizio != null && ultimo(d) !== undefined) {
                    box.replaceChildren(h('p.lz-qt', null, d.q), h('p.lz-nota', null, 'La tua risposta: ' + (d.risposta || '')), h('div.qz-box', null, verdetto(ultimo(d) === 1, 'Da completare'), d.giudizio ? h('p', null, d.giudizio) : null, h('p.qz-etich', null, 'Risposta attesa'), h('div.lz-testo', null, ...righe(d.giusta, lib, ok, false))));
                    const r = ultimo(d) === 0 ? riparo(sc, d, lz.pos, fresca) : null;
                    if (r)
                        box.append(r);
                    return;
                }
                const campo = h('textarea', { rows: 3, 'aria-label': 'La tua risposta: ' + d.q });
                const tua = (r, si) => { d.risposta = r; d.giudizio = 'Valutata da te: ' + (si ? 'ci sei.' : 'ti manca qualcosa.'); d.esiti = [...(d.esiti || []), si ? 1 : 0]; void salva(lz); ridisegna(true); consiglia(sc); };
                const confronta = (r) => box.replaceChildren(h('p.lz-qt', null, d.q), h('p.lz-nota', null, 'La tua risposta: ' + r), h('div.qz-box', null, h('p.qz-etich', null, 'Risposta attesa'), h('div.lz-testo', null, ...righe(d.giusta, lib, ok, false)), h('p', null, 'Ci sei?'), h('div.bottoni', null, h('button.btn', { type: 'button', onclick: () => tua(r, true) }, 'Ci sono'), h('button.btn.neutro', { type: 'button', onclick: () => tua(r, false) }, 'Mi manca qualcosa'))));
                const btn = h('button.btn', { type: 'button', onclick: async () => {
                        const r = campo.value.trim();
                        if (!r) {
                            campo.focus();
                            return;
                        }
                        if (!IN_ARTEFATTO && !IA.unaChiave) {
                            confronta(r);
                            return;
                        }
                        btn.disabled = true;
                        btn.textContent = 'Wind legge…';
                        try {
                            const g = await giudica(d, r);
                            d.risposta = r;
                            d.giudizio = g.commento;
                            d.esiti = [...(d.esiti || []), g.ok ? 1 : 0];
                            void salva(lz);
                            ridisegna(true);
                            consiglia(sc);
                        }
                        catch (e) {
                            btn.disabled = false;
                            btn.textContent = 'Controlla';
                            avviso('Wind non è riuscito a leggere la risposta: ' + errore(e) + '.');
                        }
                    } }, !IN_ARTEFATTO && !IA.unaChiave ? 'Confronta' : 'Controlla');
                box.replaceChildren(h('p.lz-qt', null, d.q), campo, btn);
            };
            ridisegna(false);
            return box;
        }
        const verifica = (i) => {
            const sc = lz.schermate[i];
            if (!sc.domande.length) {
                sez.replaceChildren(h('h3', null, 'Verifica'), h('p.lz-nota', null, 'Wind prepara le domande…'));
                generaDomande(lz, t, i).then(() => { if (lz.pos === i && !v.segnale.aborted)
                    verifica(i); }, e => {
                    if (lz.pos !== i || v.segnale.aborted)
                        return;
                    sez.replaceChildren(h('h3', null, 'Verifica'), ...IN_ARTEFATTO ? [h('p', null, 'Domande non pronte: ' + errore(e) + '.'), h('button.btn.neutro', { type: 'button', onclick: () => verifica(i) }, 'Prova di nuovo')] : [h('p', null, SENZA + '.')]);
                });
                return;
            }
            sez.replaceChildren(h('h3', null, 'Verifica'), ...sc.domande.map(d => d.perche ? perche(sc, d) : scelta(sc, d)), consiglio);
            consiglia(sc);
        };
        const disegna = (nuovo = false) => {
            const i = lz.pos, sc = lz.schermate[i], k = chiave(lz, i), ultima = i === lz.schermate.length - 1;
            pos.textContent = 'Concetto ' + (i + 1) + ' di ' + lz.schermate.length + ' · ' + sc.concetto;
            livelli.replaceChildren(...['breve', 'media', 'dettagliata'].map(l => h('button' + (l === lz.livello ? '.attivo' : ''), { type: 'button', 'aria-pressed': String(l === lz.livello), onclick: () => { if (l !== lz.livello) {
                    lz.livello = l;
                    MemoriaIA.nota('spiegazioni', 'livello', chiaveMat(lz.materia), l);
                    void salva(lz);
                    disegna();
                } } }, NOMI[l])));
            indietro.disabled = i === 0;
            avanti.textContent = ultima ? 'Fine' : 'Avanti';
            figure(sc);
            if (sc.testo && sc.livello === lz.livello || sc.altri?.[lz.livello]) {
                void genera(lz, t, i);
                const cv = controllo(sc.testo, t);
                testo.replaceChildren(...righe(sc.testo, lib, ok, nuovo, cv));
                fonti.textContent = frase(citazioni(sc.testo, Array.from(ok)), cv);
                mod.textContent = nomeModello(sc.modello);
                verifica(i);
                if (!ultima)
                    void genera(lz, t, i + 1).catch(() => { });
                return;
            }
            testo.replaceChildren(h('span.scheletro'), h('span.scheletro'), h('span.scheletro.corto'));
            fonti.textContent = '';
            mod.textContent = 'Wind scrive…';
            sez.replaceChildren();
            ascolta.set(k, x => { if (lz.pos === i && chiave(lz, i) === k)
                testo.replaceChildren(...paragrafi(x).map(r => h('p', null, ...em(r)))); });
            genera(lz, t, i).then(() => { ascolta.delete(k); if (lz.pos === i && !v.segnale.aborted)
                disegna(true); }, e => {
                ascolta.delete(k);
                if (lz.pos !== i || v.segnale.aborted)
                    return;
                mod.textContent = '';
                testo.replaceChildren(...IN_ARTEFATTO ? [h('p', null, 'Wind non è riuscito a scrivere questa spiegazione: ' + errore(e) + '.'),
                    h('button.btn.neutro', { type: 'button', onclick: () => disegna() }, 'Prova di nuovo')] : [h('p', null, SENZA + '.')]);
            });
        };
        disegna();
        LezioneVoce.aggancia(v, lz);
    }
    async function apri(libroId, pag, o = {}) {
        const lib = Stato.prendi(libroId);
        if (!lib) {
            avviso('Libro non trovato nella Biblioteca.');
            return;
        }
        if (!IN_ARTEFATTO && !prendi(idDi(libroId, pag))?.schermate.length) {
            avviso(LEZIONE_IN_CLAUDE, 6000);
            return;
        }
        const lz = nuova({ fileId: libroId, pagine: pag, titolo: o.titolo || lib.nome, materia: lib.materia, voce: o.voce, piano: o.piano, livello: o.livello || preferito(lib.materia) });
        if (o.livello) {
            lz.livello = o.livello;
            MemoriaIA.nota('spiegazioni', 'livello', chiaveMat(lib.materia), o.livello);
        }
        if (o.inizio)
            lz.pos = 0;
        if (o.ascolta)
            localStorage.setItem('imc-ascolta', '1');
        if (o.livello || o.inizio)
            void salva(lz);
        const v = conWind(visore('Lezione · ' + lz.titolo, o.alChiudi)), st = h('p', { role: 'status' }, 'Leggo le pagine…');
        v.corpo.append(st);
        void caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(() => Uso.a('lz', libroId + ':' + pag[0] + '-' + pag[pag.length - 1], v.corpo), () => undefined);
        try {
            await Promise.all([caricaMotoreStudio(), caricaFontiStudio(), caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'), caricaChunk('lezione-voce.js', () => typeof LezioneVoce !== 'undefined')]);
            const pagine = await testoLibro(lib).catch(async (e) => {
                if (!IN_ARTEFATTO)
                    return [];
                await caricaFontiDrive();
                return FontiStudioDrive.pagineLezione(lib, lz.pagine, e);
            });
            const dentro = new Set(lz.pagine), t = pagine.filter(p => dentro.has(p.n)).map(p => ({ ...p, s: etichetta(lib, p.n) }));
            const scansione = t.every(p => p.testo.trim().length < 50);
            if (IN_ARTEFATTO && scansione && !t.length)
                throw Error('le pagine non hanno testo da leggere (scansione senza OCR?)');
            if (!lz.schermate.length) {
                st.textContent = 'Wind divide le pagine in concetti…';
                const parti = scansione ? t.map(p => ({ concetto: 'Pagina ' + p.s, pagine: [p.n] }))
                    : o.concetti && o.concetti.length ? dividi(t, o.concetti) : await dividiAI(t);
                lz.schermate = parti.map(x => ({ concetto: x.concetto, pagine: x.pagine, testo: '', livello: lz.livello, domande: [] }));
                lz.pos = 0;
                void salva(lz);
            }
            const k = o.concetto ? lz.schermate.findIndex(s => Concetti.slug(s.concetto) === Concetti.slug(o.concetto)) : -1;
            if (k >= 0 && k !== lz.pos) {
                lz.pos = k;
                void salva(lz);
            }
            st.remove();
            mostra(v, lz, lib, t);
        }
        catch (e) {
            st.textContent = 'Non riesco a preparare la lezione: ' + errore(e) + '.';
            v.corpo.append(h('button.btn.neutro', { type: 'button', onclick: () => { v.chiudi(); void apri(libroId, pag, o); } }, 'Prova di nuovo'));
        }
    }
    async function daStudia(l, n, s, focus, o = {}) {
        await caricaMotoreStudio();
        return apri(l.id, n, { titolo: s.titolo, voce: s.id, concetti: Concetti.etichette(focus || ''), ...o });
    }
    async function perConcetto(s, concetto, focus) {
        if (!IN_ARTEFATTO) {
            const z = tutte().find(q => q.voce === s.id && q.schermate.length);
            if (!z) {
                avviso(LEZIONE_IN_CLAUDE, 6000);
                return;
            }
            return apri(z.fileId, z.pagine, { titolo: s.titolo, voce: s.id, concetto });
        }
        await caricaFontiStudio();
        const q = { chiave: s.id, titolo: s.titolo }, quando = (l) => l.lettureStudio?.[s.id]?.quando || 0;
        const l = Stato.tutti('libro').filter(x => !x.deleted && FontiStudio.risolvi(x, q).stato === 'confermato').sort((a, b) => quando(b) - quando(a))[0];
        if (!l) {
            avviso('Scegli prima le pagine di questa scheda in «Studia»: la lezione usa quelle.', 6000);
            return;
        }
        const r = FontiStudio.risolvi(l, q);
        return daStudia(l, FontiStudio.numeri(l, r.intervalli), s, focus, { concetto });
    }
    async function dalPiano(p, v) {
        const x = fonteUnita(p, v.sorgenteRef);
        const z = tutte().find(q => q.piano === v.k), id = z ? z.fileId : x?.l.id;
        const n = z ? z.pagine : x ? Array.from({ length: x.a - x.da + 1 }, (_, i) => x.base + x.da + i) : [];
        if (!id || !n.length) {
            avviso(IN_ARTEFATTO ? 'Il PDF di questa unità non è nella Biblioteca: aggiungilo lì per fare la lezione.' : LEZIONE_IN_CLAUDE, 6000);
            return;
        }
        const c = id + ':' + n[0] + '-' + n[n.length - 1];
        const fine = () => void caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(async () => {
            await Uso.salva();
            const g = ymd(new Date());
            const sec = Uso.leggi(g, g).filter(e => e.s === 'lezione' && e.k === c).reduce((t, e) => t + e.sec, 0);
            if (sec >= 60)
                await PianiAI.adatta(A => void A.dopoTimer(v.k, Math.round(sec / 60), true));
            if (sec >= 60 && richiamoLezione(v))
                avviso('🧠 Lezione chiusa: ' + RICHIAMO_LEZIONE.min + ' minuti di richiamo a libro chiuso?', 10000, undefined, [{ testo: 'Richiamo', fn: () => conRichiamo(p, v) }]);
        }, () => undefined);
        return apri(id, n, { titolo: z?.titolo || (p.unita || []).find(u => u.uid === v.uid)?.titolo || v.t, piano: v.k, alChiudi: fine });
    }
    return { idDi, pulisci, prendi, tutte, salva, nuova, livelloAI, chiedi, citazioni, controllo, dividi, domandeDa, apri, daStudia, perConcetto, dalPiano };
})();
