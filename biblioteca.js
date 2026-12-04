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
    async function leggiFonte(id) {
        const { blob, nome } = await file(id);
        let pagine = [], coda = [], numPagine = 0, codaDa = 0, ocr = false;
        await TestoPdf.con(blob, async (pdf) => {
            const N = numPagine = pdf.numPages;
            const lotto = (a) => Promise.all(Array.from({ length: Math.min(4, N - a + 1) }, (_, i) => TestoPdf.pagina(pdf, a + i, 'righe')));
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
                    ({ pagine, coda, codaDa } = await OcrPdf.leggiIndice(pdf));
                    ocr = true;
                }
                catch (e) {
                    console.warn('[OCR] indice non letto', e);
                }
        });
        return { fileId: id, nome, pagine, numPagine, coda, codaDa, ocr };
    }
    async function estraiIndice(l) {
        for (const p of l.pdf || []) {
            if (!p.id)
                continue;
            const f = await leggiFonte(p.id);
            if (!f)
                continue;
            const out = scegliIndice([f.pagine, f.coda || []]);
            if (out.length >= 3) {
                await Stato.salva({ ...(Stato.prendi(l.id) || l), indice: out });
                return out;
            }
        }
        return [];
    }
    const esc = (t) => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const arabo = (n) => /^\d+(\.\d+)*$/.test(n);
    const sale = (v) => v.length < 2 ? 1 : v.slice(1).filter((x, i) => x.pagina >= v[i].pagina).length / (v.length - 1);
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
    function righeDi(pagine) {
        const out = [];
        for (const t of pagine) {
            const v = Pianificatore.righeIndice(t, false, true).filter(x => x.pagina != null);
            if (v.length < 3)
                continue;
            const righe = t.split(/\r?\n/).map(r => r.replace(/\s+/g, ' ').trim());
            const pag = v.map(x => ({ ...x, pagina: x.pagina, numerata: righe.some(r => { const i = r.indexOf(x.titolo.slice(0, 8)); return i > 0 && new RegExp('(^|\\s)' + esc(x.num) + '[.)]?\\s*[-–—:]?\\s*$', 'i').test(r.slice(0, i)); }) }));
            if (!pag.some(x => x.numerata) && sale(pag) < 0.75)
                continue;
            out.push(...pag);
        }
        return out;
    }
    function scegliIndice(gruppi) {
        const punti = (r) => r.filter(x => x.numerata).length * 10 + sale(r);
        let v = gruppi.map(righeDi).filter(r => r.length >= 3).sort((a, b) => punti(b) - punti(a))[0] || [];
        const num = v.filter(x => x.numerata);
        if (num.length >= 3 && num.length * 2 >= v.length)
            v = num;
        const visti = new Set();
        v = v.filter(x => { const k = num.length >= 3 ? x.num : x.num + '|' + x.titolo + '|' + x.pagina; if (visti.has(k))
            return false; visti.add(k); return true; });
        if (num.length >= 3 && v.every(x => arabo(x.num)))
            v = v.map((x, i) => ({ x, i })).sort((a, b) => confronta(a.x.num, b.x.num) || a.i - b.i).map(o => o.x);
        return v.map(x => ({ capitolo: (x.num + ' ' + x.titolo).trim(), pagina: x.pagina }));
    }
    function controllaIndice(indice) {
        const pag = indice.map(v => parseInt(String(v.pagina), 10)), n = pag.length, lun = Array(n).fill(1), da = Array(n).fill(-1);
        let fine = -1;
        for (let i = 0; i < n; i++) {
            if (isNaN(pag[i]))
                continue;
            for (let j = 0; j < i; j++)
                if (!isNaN(pag[j]) && pag[j] <= pag[i] && lun[j] + 1 > lun[i]) {
                    lun[i] = lun[j] + 1;
                    da[i] = j;
                }
            if (fine < 0 || lun[i] > lun[fine])
                fine = i;
        }
        const buone = new Set();
        for (let i = fine; i >= 0; i = da[i])
            buone.add(i);
        const dubbie = new Set();
        pag.forEach((p, i) => { if (!isNaN(p) && !buone.has(i))
            dubbie.add(i); });
        const ultimo = {}, mancanti = [];
        for (const v of indice) {
            const m = /^\s*(\d+(?:\.\d+)*)\s/.exec(v.capitolo);
            if (!m)
                continue;
            const parti = m[1].split('.'), padre = parti.slice(0, -1).join('.'), k = +parti[parti.length - 1], prima = ultimo[padre];
            if (prima != null)
                for (let x = prima + 1; x < k && mancanti.length < 12; x++)
                    mancanti.push((padre ? padre + '.' : '') + x);
            ultimo[padre] = Math.max(prima ?? 0, k);
        }
        return { dubbie, mancanti };
    }
    async function apri(campo, materia = '') {
        await caricaChunk('biblioteca-ui.js', () => typeof BibliotecaUI !== 'undefined');
        BibliotecaUI.apri(campo, materia);
    }
    async function pagina(el) {
        await caricaChunk('biblioteca-ui.js', () => typeof BibliotecaUI !== 'undefined');
        await caricaChunk('biblioteca-pagina.js', () => typeof BibliotecaPagina !== 'undefined');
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
    return { idLibro, elenco, unisci, libri, pdfDi, file, leggiFonte, estraiIndice, controllaIndice, apri, pagina, perAppunti };
})();
