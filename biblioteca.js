"use strict";
const Biblioteca = (() => {
    const norm = (s) => String(s || '').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase();
    const slug = (x) => norm(x).replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
    const idLibro = (materia, nome) => 'lib-' + slug(materia) + '-' + slug(nome);
    const piena = (t) => String(t || '').replace(/\s/g, '').length >= 20;
    function elenco(libri, cerca = '', nome = m => m) {
        const parole = norm(cerca).split(/\s+/).filter(Boolean), gruppi = new Map();
        for (const l of libri)
            if (!l.deleted) {
                const cartella = String(l.cartella || '').trim() || nome(l.materia);
                for (const p of l.pdf || [])
                    if (p.id && parole.every(w => norm([l.nome, cartella, p.nome, nome(l.materia)].join(' ')).includes(w))) {
                        if (!gruppi.has(cartella))
                            gruppi.set(cartella, []);
                        gruppi.get(cartella).push({ libro: l.id, titolo: l.nome, materia: l.materia, cartella, pdf: p.nome, id: p.id, versione: p.versione, pagine: p.pagine });
                    }
            }
        const ord = (a, b) => a.localeCompare(b, 'it');
        return Array.from(gruppi, ([cartella, voci]) => ({ cartella, voci: voci.sort((a, b) => ord(a.titolo + ' ' + a.pdf, b.titolo + ' ' + b.pdf)) })).sort((a, b) => ord(a.cartella, b.cartella));
    }
    function unisci(prec, id, materia, nome, cartella, pdf, quando = 0) {
        const lista = (prec ? prec.pdf : []).slice(), i = lista.findIndex(p => p.nome === pdf.nome);
        if (i < 0)
            lista.push(pdf);
        else {
            const v = lista[i], cambia = (v.id || v.versione) && (v.id !== pdf.id || v.versione !== pdf.versione);
            lista[i] = { ...v, ...pdf, ...(cambia ? { precedenti: [{ id: v.id, versione: v.versione, pagine: v.pagine, quando }, ...(v.precedenti || [])].slice(0, 5) } : {}) };
        }
        if (lista.some(p => p.segmentoDa))
            lista.sort((a, b) => (a.segmentoDa || 1) - (b.segmentoDa || 1));
        return { ...prec, id, type: 'libro', updatedAt: 0, nome, materia, pdf: lista, fonte: prec ? prec.fonte : 'auto', mappa: prec ? prec.mappa : null, ...(cartella ? { cartella } : {}) };
    }
    const libri = () => Stato.tutti('libro');
    const pdfDi = (id) => { for (const l of libri())
        for (const p of l.pdf || [])
            if (p.id === id)
                return p; return undefined; };
    async function file(id) {
        const p = pdfDi(id);
        return { blob: new Blob([await PdfCache.prendi(id, undefined, id.startsWith('locale-') ? p && p.versione || id.slice(7) : undefined)]), nome: p ? p.nome : id };
    }
    const ferma = (c) => { if (c && c.fermo())
        throw new Error('Interrotto.'); };
    const mis = new Map();
    const bordi = (t) => { const r = t.split(/\n+/).map(x => x.trim()).filter(Boolean); return r.slice(0, 3).concat(r.slice(-3)).filter(x => x.length <= 60).flatMap(x => { const m = /^(\d{1,4})(?:\s|$)/.exec(x) || /(?:^|\s)(\d{1,4})$/.exec(x); return m ? [+m[1]] : []; }); };
    function allunga(m, N) {
        const t = m ? m.tratti.map(x => ({ ...x })) : [], s = t[0] && +t[0].stampDa;
        if (!t.length)
            return null;
        if (s > 1) {
            const k = Math.min(s - 1, t[0].pdfDa - 1);
            t[0].pdfDa -= k;
            t[0].stampDa = s - k;
        }
        t.forEach((x, i) => { x.pdfA = i + 1 < t.length ? t[i + 1].pdfDa - 1 : Math.max(x.pdfA, N); });
        return { ...m, tratti: t };
    }
    async function misura(pdf, et, ctl) {
        await caricaFontiStudio();
        const m = et && MappaPagine.daEtichette(et), N = pdf.numPages;
        if (m)
            return m;
        const num = Array.from({ length: N }, () => []);
        for (let k = 1; k <= 6; k++)
            for (let n = Math.max(1, Math.round(N * k / 7) - 3), f = n + 7; n < f && n <= N; n++) {
                ferma(ctl);
                num[n - 1] = bordi(await TestoPdf.pagina(pdf, n, 'eol'));
            }
        return allunga(MappaPagine.daStampati(num), N);
    }
    async function assicuraMappa(l, ctl, i = 0) {
        const id = l.indicePdf || (l.pdf.find(x => x.id) || {}).id, v = (l.indice || [])[i];
        if (!id)
            return l;
        let m = await TestoPdf.con((await file(id)).blob, async (d) => { let et = null; try {
            et = await d.getPageLabels();
        }
        catch (_) { } return misura(d, et, ctl); });
        if (!m && v) {
            const r = await chiedi('A che pagina del PDF inizia?', [{ testo: 'Salva', valore: '' }], '«' + v.capitolo + '» è a p. ' + v.pagina + ' del libro. Scrivi il numero di pagina del PDF (quello del lettore): le altre pagine si ricavano da qui.', '');
            const n = parseInt(r || '', 10), a = [{ stampata: v.pagina, pdf: n }];
            if (n > 0)
                m = allunga(MappaPagine.daMano(a), 0);
            if (m)
                return salvaMappa(l, { mappa: m, ancore: a, fonte: 'mano' });
        }
        return m ? salvaMappa(l, { mappa: m, misurata: m, fonte: 'auto' }) : l;
    }
    async function salvaMappa(l, x) {
        const r = { ...(Stato.prendi(l.id) || l), ...x };
        await Stato.salva(r);
        return r;
    }
    async function leggiFonte(id, dalPdf = false, ctl, out, materia = '') {
        let p = pdfDi(id);
        const mio = (x) => x.indicePdf ? x.indicePdf === id : x.pdf.length === 1 && x.pdf[0].id === id;
        const pronto = () => dalPdf || !p || p.segmentoDa ? undefined : libri().find(x => !x.deleted && (x.indice || []).length >= 3 && mio(x));
        const sintetico = async (l) => {
            await caricaFontiStudio();
            const righe = [], visti = new Set();
            for (const v of l.indice) {
                const pg = ' ..... ' + (MappaPagine.aPdf(l.mappa, v.pagina) ?? v.pagina), c = (/^\s*(\d+)\.\d/.exec(v.capitolo) || [])[1];
                if (c && !visti.has(c)) {
                    visti.add(c);
                    righe.push(c + ' Capitolo ' + c + pg);
                }
                righe.push(v.capitolo + pg);
            }
            const t = l.mappa && l.mappa.tratti[0];
            return { fileId: id, nome: p.nome, numPagine: p.pagine, pagine: [righe.join('\n')], bib: { voci: l.indice.length, scarto: t && isFinite(+t.stampDa) ? t.pdfDa - +t.stampDa : undefined } };
        };
        const l0 = pronto();
        if (l0)
            return sintetico(l0.mappa && l0.mappa.tratti.length ? l0 : await assicuraMappa(l0, ctl));
        const { blob, nome } = await file(id);
        let pagine = [], coda = [], numPagine = 0, codaDa = 0, ocr = false, etichette = null, stampati = null;
        await TestoPdf.con(blob, async (pdf) => {
            try {
                etichette = await pdf.getPageLabels();
            }
            catch (_) { }
            if (p ? !p.segmentoDa : materia && !dalPdf)
                stampati = await misura(pdf, etichette, ctl);
            const N = numPagine = pdf.numPages;
            const lotto = (a) => { ferma(ctl); if (ctl)
                ctl.passo('pagina ' + a + ' di ' + N); return Promise.all(Array.from({ length: Math.min(4, N - a + 1) }, (_, i) => TestoPdf.pagina(pdf, a + i, 'righe'))); };
            for (let a = 1; a <= Math.min(N, 40); a += 4) {
                const l = await lotto(a);
                pagine.push(...l);
                if (a + 3 >= 15 && Pianificatore.righeIndice(l.join('\n')).filter(v => v.pagina != null).length < 3)
                    break;
            }
            if (N > pagine.length + 4)
                for (let a = codaDa = Math.max(pagine.length + 1, N - 9); a <= N; a += 4)
                    coda.push(...await lotto(a));
            if (!pagine.concat(coda).some(piena))
                try {
                    await caricaChunk('ocr-pdf.js', () => typeof OcrPdf !== 'undefined');
                    ({ pagine, coda, codaDa } = await OcrPdf.leggiIndice(pdf, ctl));
                    ocr = true;
                }
                catch (e) {
                    ferma(ctl);
                    console.warn('[OCR] indice non letto', e);
                }
        });
        const f = { fileId: id, nome, pagine, numPagine, coda, codaDa, ocr, etichette };
        if (out)
            out.set(id, stampati);
        if (!p && materia && !dalPdf) {
            const t = nome.replace(/\.pdf$/i, '');
            await Stato.salva(unisci(undefined, idLibro(materia, t), materia, t, '', { nome, id, pagine: numPagine }));
            p = pdfDi(id);
        }
        const lib = dalPdf || !p || p.segmentoDa ? undefined : libri().find(x => !x.deleted && !(x.indice || []).length && x.pdf.some(q => q.id === id));
        if (lib)
            try {
                await salvaIndice(lib, id, f, stampati);
                const l1 = pronto();
                if (l1)
                    return sintetico(l1);
            }
            catch (e) {
                console.warn('[biblioteca] indice', e);
            }
        return f;
    }
    async function salvaIndice(l, id, f, stampati) {
        await caricaChunk('indice-libro.js', () => typeof IndiceArgomenti !== 'undefined');
        const out = IndiceArgomenti.scegli([f.pagine, f.coda || []]);
        if (!out.length)
            return [];
        const r = Stato.prendi(l.id) || l, m = !(r.mappa && r.mappa.tratti.length) && stampati;
        await Stato.salva({ ...r, indice: out, indicePdf: id, indiceIl: Date.now(), ...(m ? { mappa: m, misurata: m, fonte: 'auto' } : {}) });
        return out;
    }
    async function estraiIndice(l, ctl) {
        for (const p of l.pdf || []) {
            if (!p.id)
                continue;
            const f = await leggiFonte(p.id, true, ctl, mis);
            ferma(ctl);
            const out = f ? await salvaIndice(l, p.id, f, mis.get(p.id)) : [];
            if (out.length)
                return out;
        }
        return [];
    }
    async function apri(campo, materia = '') {
        await caricaChunk('biblioteca-ui.js', () => typeof BibliotecaUI !== 'undefined');
        BibliotecaUI.apri(campo, materia);
    }
    async function pagina(el) {
        await caricaChunk('biblioteca-ui.js', () => typeof BibliotecaUI !== 'undefined');
        await caricaChunk('biblioteca-pagina.js', () => typeof BibliotecaPagina !== 'undefined');
        await caricaChunk('indice-libro.js', () => typeof IndiceArgomenti !== 'undefined');
        BibliotecaPagina.monta(el);
    }
    async function perAppunti() {
        const pdf = libri().filter(l => !l.deleted).sort((x, y) => (y.updatedAt || 0) - (x.updatedAt || 0))
            .flatMap(l => (l.pdf || []).filter(x => x.id).map(x => ({ l, x }))).slice(0, 6);
        if (!pdf.length)
            return 'dev';
        const v = await chiedi('Cosa inserisco?', [{ testo: 'Un file dal dispositivo', valore: 'dev' }, ...pdf.map((c, i) => ({ testo: c.l.nome + (c.l.pdf.length > 1 ? ' · ' + c.x.nome.replace(/\.pdf$/i, '') : ''), valore: String(i) }))], 'PDF, slide, foto o testo dal dispositivo, oppure alcune pagine di un libro della Biblioteca.');
        const c = v == null ? null : pdf[+v];
        if (v !== 'dev' && !c)
            return null;
        if (!c)
            return 'dev';
        const r = await chiedi('Quali pagine del PDF?', [{ testo: 'Inserisci', valore: '' }], 'Numeri del PDF, non quelli stampati. Al massimo 20 pagine, es. 12-18.', '1-5');
        const m = r && r.match(/(\d+)\s*(?:[-–]\s*(\d+))?/);
        if (!m)
            return null;
        const da = Math.max(1, +m[1]), a = Math.max(da, m[2] ? +m[2] : da);
        avviso('📎 Prendo «' + c.l.nome + '» dalla Biblioteca…', 20000);
        const { blob } = await file(c.x.id);
        return { f: new File([blob], c.l.nome + ' p. ' + da + (a > da ? '-' + a : '') + '.pdf', { type: 'application/pdf' }), da, max: Math.min(20, a - da + 1) };
    }
    return { idLibro, elenco, unisci, libri, pdfDi, file, leggiFonte, estraiIndice, assicuraMappa, apri, pagina, perAppunti };
})();
