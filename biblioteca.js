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
        return { ...prec, id, type: 'libro', updatedAt: 0, nome, materia, pdf: lista, fonte: prec ? prec.fonte : 'auto', mappa: prec ? prec.mappa : null, ...(cartella ? { cartella } : {}) };
    }
    const libri = () => Stato.tutti('libro');
    const pdfDi = (id) => { for (const l of libri())
        for (const p of l.pdf || [])
            if (p.id === id)
                return p; return undefined; };
    async function file(id) {
        const p = pdfDi(id);
        if (id.startsWith('locale-'))
            return { blob: new Blob([await PdfCache.prendi(id, undefined, p && p.versione || id.slice(7))]), nome: p ? p.nome : id };
        const blob = await Drive.scaricaBlob(id);
        return { blob, nome: p ? p.nome : blob.name || id };
    }
    const ferma = (c) => { if (c && c.fermo())
        throw new Error('Interrotto.'); };
    async function leggiFonte(id, dalPdf = false, ctl) {
        const p = pdfDi(id), mio = (x) => x.indicePdf ? x.indicePdf === id : x.pdf.length === 1 && x.pdf[0].id === id;
        const pronto = () => dalPdf || !p || p.segmentoDa ? undefined : libri().find(x => !x.deleted && (x.indice || []).length >= 3 && x.mappa && x.mappa.tratti.length && mio(x));
        const sintetico = async (l) => {
            await caricaFontiStudio();
            const righe = [], visti = new Set();
            for (const v of l.indice) {
                const pg = ' ..... ' + (MappaPagine.aPdf(l.mappa, v.pagina) ?? ''), c = (/^\s*(\d+)\.\d/.exec(v.capitolo) || [])[1];
                if (c && !visti.has(c)) {
                    visti.add(c);
                    righe.push(c + ' Capitolo ' + c + pg);
                }
                righe.push(v.capitolo + pg);
            }
            return { fileId: id, nome: p.nome, numPagine: p.pagine, pagine: [righe.join('\n')] };
        };
        const l0 = pronto();
        if (l0)
            return sintetico(l0);
        const { blob, nome } = await file(id);
        let pagine = [], coda = [], numPagine = 0, codaDa = 0, ocr = false, etichette = null;
        await TestoPdf.con(blob, async (pdf) => {
            try {
                etichette = await pdf.getPageLabels();
            }
            catch (_) { }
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
        const lib = dalPdf || !p || p.segmentoDa ? undefined : libri().find(x => !x.deleted && !(x.indice || []).length && x.pdf.some(q => q.id === id));
        if (lib)
            try {
                await salvaIndice(lib, id, f);
                const l1 = pronto();
                if (l1)
                    return sintetico(l1);
            }
            catch (e) {
                console.warn('[biblioteca] indice', e);
            }
        return f;
    }
    async function salvaIndice(l, id, f) {
        await caricaChunk('indice-libro.js', () => typeof IndiceArgomenti !== 'undefined');
        const out = IndiceArgomenti.scegli([f.pagine, f.coda || []]);
        if (!out.length)
            return [];
        const r = Stato.prendi(l.id) || l, m = !r.mappa && f.etichette && (await caricaFontiStudio(), MappaPagine.daEtichette(f.etichette));
        await Stato.salva({ ...r, indice: out, indicePdf: id, ...(m ? { mappa: m, misurata: m, fonte: 'auto' } : {}) });
        return out;
    }
    async function estraiIndice(l, ctl) {
        for (const p of l.pdf || []) {
            if (!p.id)
                continue;
            const f = await leggiFonte(p.id, true, ctl);
            ferma(ctl);
            const out = f ? await salvaIndice(l, p.id, f) : [];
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
    return { idLibro, elenco, unisci, libri, pdfDi, file, leggiFonte, estraiIndice, apri, pagina, perAppunti };
})();
