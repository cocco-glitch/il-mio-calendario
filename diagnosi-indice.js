"use strict";
const DiagnosiIndice = (() => {
    const MAX = 15;
    const num = (v) => (/^\s*(\d+(?:\.\d+)*)\s/.exec(v.capitolo) || ['', ''])[1];
    const titolo = (v) => v.capitolo.replace(/^\s*\d+(?:\.\d+)*\s+/, '').trim();
    const pg = (v) => { const n = v && /^\d+$/.test(String(v.pagina).trim()) ? +v.pagina : NaN; return n > 0 ? n : null; };
    function confronta(a, b) {
        const x = a.split('.').map(Number), y = b.split('.').map(Number);
        for (let i = 0; i < Math.max(x.length, y.length); i++) {
            if (x[i] == null)
                return -1;
            if (y[i] == null)
                return 1;
            if (x[i] !== y[i])
                return x[i] - y[i];
        }
        return 0;
    }
    function errori(indice, ultima) {
        const c = IndiceArgomenti.controlla(indice), out = [], male = new Set();
        indice.forEach((v, i) => {
            const p = pg(v), tipo = c.doppie.has(i) ? 'doppione' : ultima && p && p > ultima ? 'oltre' : c.dubbie.has(i) ? 'ordine' : null;
            if (tipo) {
                male.add(i);
                out.push({ tipo, i, num: num(v), titolo: titolo(v), pagina: p, da: 0, a: 0 });
            }
        });
        for (const m of c.mancanti) {
            const i = indice.findIndex(v => !!num(v) && confronta(num(v), m) > 0);
            out.push({ tipo: 'mancante', i: i < 0 ? indice.length : i, num: m, titolo: '', pagina: null, da: 0, a: 0 });
        }
        const buona = (j) => !male.has(j) && pg(indice[j]) != null;
        for (const e of out) {
            let da = 0, a = 0;
            for (let j = e.i - 1; j >= 0 && !da; j--)
                if (buona(j))
                    da = pg(indice[j]);
            for (let j = e.tipo === 'mancante' ? e.i : e.i + 1; j < indice.length && !a; j++)
                if (buona(j))
                    a = pg(indice[j]);
            e.da = da || 1;
            e.a = Math.max(e.da, Math.min(a || Infinity, ultima || Infinity, a ? Infinity : e.da + 30));
        }
        return out.sort((x, y) => x.i - y.i || (x.tipo === 'mancante' ? -1 : 1));
    }
    const SIMILI = { '0': '869', '1': '74', '3': '8', '4': '1', '5': '6', '6': '508', '7': '1', '8': '0369', '9': '80' };
    function cifre(p, da, a) {
        const s = String(p), c = new Set();
        for (let k = 0; k < s.length; k++) {
            c.add(s.slice(0, k) + s.slice(k + 1));
            for (const x of SIMILI[s[k]] || '')
                c.add(s.slice(0, k) + x + s.slice(k + 1));
            if (k + 1 < s.length)
                c.add(s.slice(0, k) + s[k + 1] + s[k] + s.slice(k + 2));
        }
        return Array.from(c).filter(x => /^[1-9]\d*$/.test(x)).map(Number).filter(n => n !== p && n >= da && n <= a).sort((x, y) => x - y);
    }
    const norm = (t) => t.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
    const VUOTE = new Set('della delle degli dello dell nella nelle negli nello sulla sulle sugli dalla dalle dagli alla alle agli con per tra fra una uno and the from with into'.split(' '));
    const parole = (t) => norm(t).split(' ').filter(x => x.length >= 3 && !VUOTE.has(x));
    function punti(n, tit, testo) {
        const nulla = { p: 0, num: n, titolo: '' };
        if (Pianificatore.righeIndice(testo).filter(v => v.pagina != null).length >= 3)
            return nulla;
        const righe = testo.split(/\r?\n/).map(r => r.replace(/\s+/g, ' ').trim()).filter(Boolean), w = parole(tit), e = n.replace(/\./g, '\\.');
        const reN = n ? new RegExp('^(?:§\\s*)?(' + (n.includes('.') ? e + ')(?!\\d|\\.\\d)' : e + '\\.\\d+(?:\\.\\d+)*)') + '[.)]?\\s*[-–—:]?\\s*(\\S.*)?$', 'i') : null;
        let best = nulla;
        righe.forEach((r, k) => {
            const m = reN && reN.exec(r), qui = new Set(norm(r + ' ' + (righe[k + 1] || '')).split(' ')), ha = w.length ? w.filter(x => qui.has(x)).length / w.length : 0;
            const p = m ? (w.length ? (ha >= 0.5 ? 3 : 1) : (m[2] && /[a-zà-ù]{3}/i.test(m[2]) ? 3 : 1)) : (w.length >= 2 && ha >= 0.8 ? 2 : 0);
            if (p > best.p)
                best = { p, num: m ? m[1] : n, titolo: m && m[2] ? m[2].replace(/[\s.·…_-]*\d*$/, '').trim() : '' };
        });
        return best;
    }
    async function cerca(e, cand, P, leggi) {
        const da = P.aPdf(e.da);
        if (da == null)
            return null;
        const a = Math.min(P.aPdf(e.a) ?? da + MAX - 1, da + MAX - 1), giro = [];
        for (let n = Math.max(1, da); n <= a; n++)
            giro.push(n);
        for (const c of cand) {
            const n = P.aPdf(c);
            if (n != null && !giro.includes(n))
                giro.push(n);
        }
        let due = null;
        for (const n of giro) {
            const r = punti(e.num, e.titolo, await leggi(n)), st = P.aStampata(n) ?? n;
            if (r.p >= 3)
                return { st, ...r };
            if (r.p === 2 && !due)
                due = { st, ...r };
        }
        return due;
    }
    async function ripara(indice, P, ultima) {
        const testi = new Map(), out = [];
        const leggi = async (n) => { if (P.fermo && P.fermo())
            throw new Error('Interrotto.'); if (!testi.has(n)) {
            testi.set(n, await P.leggi(n).catch(() => ''));
            if (P.passo)
                P.passo(testi.size);
        } return testi.get(n); };
        let dopo = { i: -1, st: 0 };
        for (const e of errori(indice, ultima)) {
            if (e.i > dopo.i && dopo.st > e.da) {
                e.da = dopo.st;
                if (e.a < e.da)
                    e.a = Math.min(e.da + MAX - 1, ultima || Infinity);
            }
            if (e.tipo === 'doppione') {
                out.push({ ...e, nuova: null, motivo: 'voce ripetuta: la tolgo', sicura: true });
                continue;
            }
            const cand = e.pagina ? cifre(e.pagina, e.da, e.a) : [], t = await cerca(e, cand, P, leggi);
            if (t && t.p >= 3)
                dopo = { i: e.tipo === 'mancante' ? e.i - 1 : e.i, st: t.st };
            if (t)
                out.push({ ...e, num: t.num, titolo: e.titolo || t.titolo, nuova: t.st, motivo: 'titolo trovato a p. ' + t.st, sicura: t.p >= 3 || cand.includes(t.st) });
            else if (cand.length === 1)
                out.push({ ...e, nuova: cand[0], motivo: 'cifra letta male? Da verificare', sicura: false });
            else
                out.push({ ...e, nuova: null, motivo: 'non trovato tra p. ' + e.da + ' e ' + e.a, sicura: false });
        }
        return out;
    }
    function applica(indice, scelte) {
        const righe = indice.map((v, k) => ({ v, k })), via = new Set();
        for (const s of scelte) {
            if (s.tipo === 'doppione')
                via.add(s.i);
            else if (s.nuova == null)
                continue;
            else if (s.tipo === 'mancante')
                righe.push({ v: { capitolo: s.num + ' ' + (s.titolo || 'Argomento ' + s.num), pagina: s.nuova }, k: s.i - 0.5 });
            else if (indice[s.i])
                righe[s.i] = { v: { ...indice[s.i], pagina: s.nuova }, k: s.i };
        }
        return righe.filter(r => !via.has(r.k)).sort((a, b) => a.k - b.k).map(r => r.v);
    }
    async function scarto(indice, leggi, tot) {
        const male = new Set(errori(indice).map(e => e.i));
        for (const [i, v] of indice.entries()) {
            const p = pg(v);
            if (male.has(i) || !p || !num(v))
                continue;
            for (let n = p; n <= Math.min(tot, p + 24); n++)
                if (punti(num(v), titolo(v), await leggi(n)).p >= 3)
                    return n - p;
            return 0;
        }
        return 0;
    }
    const piena = (t) => t.replace(/\s/g, '').length >= 20;
    const plur = (n, uno, piu) => n + ' ' + (n === 1 ? uno : piu);
    function riga(p) {
        const nome = (p.num + ' ' + p.titolo).trim() || 'Argomento';
        if (p.tipo === 'doppione')
            return '«' + nome + '» ripetuto';
        if (p.tipo === 'mancante')
            return nome + (p.nuova != null ? ' → p. ' + p.nuova + ' (mancava)' : ' (manca)');
        return nome + ': p. ' + (p.pagina ?? '?') + (p.nuova != null ? ' → ' + p.nuova : '');
    }
    let attivo = null;
    async function apri(l, fatto) {
        if (attivo && attivo() && document.querySelector('.dx-ripara'))
            return;
        const stato = h('p.tenue', { role: 'status' }, 'Cerco gli errori nell’indice…'), corpo = h('div.dx-ripara', null, stato);
        let scelte = [], chiuso = false;
        attivo = () => !chiuso;
        foglio({ titolo: 'Ripara errori', corpo, etichettaSalva: 'Applica', allaChiusura: () => { chiuso = true; },
            salva: () => {
                const ok = scelte.filter(s => s.c && s.c.checked).map(s => s.p);
                if (!ok.length)
                    return false;
                const r = Stato.prendi(l.id) || l, prima = r.indice || [];
                void Stato.salva({ ...r, indice: applica(prima, ok) }).then(() => fatto(prima, ok.length));
            } });
        const ps = l.pdf.filter(x => x.id), seg = ps.some(x => x.segmentoDa), p0 = ps.find(x => x.id === l.indicePdf) || ps[0];
        const docs = new Map(), tot = seg ? ps.reduce((s, x) => Math.max(s, (x.segmentoDa || 1) - 1 + (x.pagine || 0)), 0) : p0 && p0.pagine || 0;
        const altrove = new Map();
        const doc = async (x) => {
            if (!docs.has(x.id) && !altrove.has(x.id)) {
                const b = await Biblioteca.file(x.id).then(r => r.blob, async (e) => { const pz = await paginaAPezzi(x, 1); return pz ? pz.doc : testoPdfAlPosto(x, e); });
                if (b instanceof Blob)
                    docs.set(x.id, await TestoPdf.apri(b));
                else
                    altrove.set(x.id, b);
            }
            return docs.get(x.id) || altrove.get(x.id);
        };
        const parte = (n) => pdfDiPagina(l, n);
        const testo = async (n) => { if (chiuso)
            throw new Error('Interrotto.'); const x = parte(n); if (!x)
            return ''; const d = await doc(x.f); return Array.isArray(d) ? d[n - x.base - 1] || '' : TestoPdf.pagina(d, n - x.base, 'righe'); };
        try {
            if (!p0)
                throw new Error('nessun PDF');
            await caricaFontiStudio();
            const v = l.indice || [], m = l.mappa && l.mappa.tratti.length ? l.mappa : null, primo = errori(v)[0];
            const prova = await testo(Math.max(1, Math.min(tot || 1, m && primo ? MappaPagine.aPdf(m, primo.da) ?? 1 : primo ? primo.da : 1)));
            const esegui = async (leggi) => {
                const sc = m ? 0 : await scarto(v, leggi, tot || 9999);
                const P = { leggi, aPdf: st => { const n = m ? MappaPagine.aPdf(m, st) : st + sc; return n != null && n >= 1 && (!tot || n <= tot) ? n : null; },
                    aStampata: n => { const s = m ? MappaPagine.aStampata(m, n) : n - sc; const x = parseInt(String(s), 10); return x > 0 ? x : null; },
                    passo: k => { if (!chiuso)
                        stato.textContent = 'Leggo le pagine del libro… ' + k + ' lette («Annulla» per fermarmi)'; }, fermo: () => chiuso };
                const ult = tot ? P.aStampata(tot) : null;
                return ripara(v, P, ult);
            };
            let props;
            if (piena(prova))
                props = await esegui(testo);
            else {
                stato.textContent = 'PDF scansionato: leggo le pagine con l’OCR (la prima volta scarica il motore, ≈ 9 MB)…';
                await caricaChunk('ocr-pdf.js', () => typeof OcrPdf !== 'undefined');
                props = await OcrPdf.con(ocr => esegui(async (n) => {
                    if (chiuso)
                        throw new Error('Interrotto.');
                    const x = parte(n);
                    if (!x)
                        return '';
                    const d = await doc(x.f);
                    if (Array.isArray(d))
                        throw new Error('in Claude questo PDF arriva solo come testo salvato, senza le pagine per l’OCR: usa «Ripara errori» nella PWA');
                    return ocr(d, n - x.base);
                }));
            }
            if (chiuso)
                return;
            const risolte = props.filter(p => p.tipo === 'doppione' || p.nuova != null), sicure = risolte.filter(p => p.sicura).length;
            stato.textContent = !props.length ? 'Nessun errore da riparare.' : plur(props.length, 'errore trovato', 'errori trovati') + ': ' + [sicure ? sicure + ' da applicare' : '', risolte.length - sicure ? (risolte.length - sicure) + ' da verificare' : '', props.length - risolte.length ? (props.length - risolte.length) + ' non trovati' : ''].filter(Boolean).join(', ') + '.';
            scelte = props.map(p => ({ p, c: p.tipo === 'doppione' || p.nuova != null ? h('input', { type: 'checkbox', checked: p.sicura, 'aria-label': riga(p) }) : null }));
            corpo.append(...[h('ul.dx-lista', null, scelte.map(({ p, c }) => h('li' + (c ? '' : '.tenue'), null, h(c ? 'label' : 'div', null, c, h('span', null, h('span', null, riga(p)), h('span.tenue.piccolo', null, p.motivo)))))),
                risolte.length < props.length ? h('p.tenue.piccolo', null, 'Quelli non trovati restano segnati con ⚠: toccali nell’indice per scrivere la pagina a mano.') : null,
                risolte.length ? h('p.tenue.piccolo', null, 'Spunta quelli da correggere e tocca «Applica»: «Annulla» poi rimette l’indice di prima.') : null].filter((x) => !!x));
        }
        catch (e) {
            console.warn('[diagnosi indice]', e);
            if (!chiuso)
                stato.textContent = 'Non riesco a leggere il PDF del libro: controlla che sia su questo dispositivo o su Drive e riprova.';
        }
        finally {
            for (const d of docs.values())
                await TestoPdf.chiudi(d);
        }
    }
    return { errori, cifre, punti, ripara, applica, scarto, apri };
})();
