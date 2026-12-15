"use strict";
const FontiStudioDrive = (() => {
    async function trova(nome) {
        const fs = (await Drive.cerca(nome.replace(/\.pdf$/i, ''), 'application/pdf')).filter(f => f.name === nome);
        if (!fs.length)
            throw Error('«' + nome + '» non trovato su Drive. Puoi scegliere il PDF dal dispositivo.');
        if (fs.length !== 1)
            throw Error('Più PDF su Drive si chiamano «' + nome + '»: rinomina quello da usare o selezionalo dal dispositivo.');
        if (!fs[0].modifiedTime)
            throw Error('Versione Drive non disponibile per «' + nome + '».');
        return { nome, id: fs[0].id, modificato: fs[0].modifiedTime };
    }
    async function identifica(prima) {
        const f = await trova(prima.nome), dati = await PdfCache.prendi(f.id, undefined, f.modificato);
        const versione = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', dati))).map(x => x.toString(16).padStart(2, '0')).join('');
        const info = await TestoPdf.con(dati.slice(), async (doc) => ({ pagine: doc.numPages, mappa: MappaPagine.daEtichette(await doc.getPageLabels() || []) }));
        if (!await PdfCache.conserva(f.id, dati, versione))
            throw Error('PDF non conservato nella cache locale: riprova prima di chiudere.');
        if (!IN_ARTEFATTO && Drive.collegato) {
            const b = new Blob([dati]);
            void (async () => {
                if ((await Drive.cerca(prefisso(f))).some(x => x.name === nomeParte(f, 0)))
                    return;
                await salvaTesto(f, await TestoPdf.tutte(async () => b, 'drv:' + f.id + '@' + f.modificato, 'eol'));
            })().catch(e => console.warn('[FontiStudioDrive] testo non salvato su Drive', e));
        }
        return { pdf: { ...prima, id: f.id, versione, pagine: info.pagine, driveModificato: f.modificato }, mappa: info.mappa };
    }
    const PARTE = 9e6, FORMATO = 'imc-testo-1';
    const prefisso = (f) => 'testo-' + f.id + '-' + sha256Hex(f.modificato).slice(0, 8);
    const nomeParte = (f, i) => prefisso(f) + (i ? '.p' + (i + 1) : '') + '.json';
    function dividi(pagine) {
        const out = [], enc = new TextEncoder();
        let cur = [], da = 0, peso = 200;
        pagine.forEach((p, i) => { const b = enc.encode(JSON.stringify(p)).length + 1; if (cur.length && peso + b > PARTE) {
            out.push({ da, pagine: cur });
            cur = [];
            da = i;
            peso = 200;
        } cur.push(p); peso += b; });
        out.push({ da, pagine: cur });
        return out;
    }
    async function leggiTesto(f) {
        try {
            const fs = await Drive.cerca(prefisso(f));
            const prima = fs.find(x => x.name === nomeParte(f, 0));
            if (!prima)
                return null;
            const p0 = JSON.parse(await Drive.scaricaTesto(prima.id)), out = [];
            for (let i = 0; i < p0.parti; i++) {
                const x = i ? fs.find(y => y.name === nomeParte(f, i)) : prima;
                if (!x)
                    return null;
                const p = i ? JSON.parse(await Drive.scaricaTesto(x.id)) : p0;
                if (p.formato !== FORMATO || p.id !== f.id || p.modificato !== f.modificato || p.parte !== i || p.da !== out.length || !Array.isArray(p.pagine))
                    return null;
                out.push(...p.pagine);
            }
            return out;
        }
        catch (e) {
            console.warn('[FontiStudioDrive] testo su Drive non letto', e);
            return null;
        }
    }
    async function salvaTesto(f, pagine) {
        if (IN_ARTEFATTO || !Drive.collegato || !pagine.some(p => p.trim()))
            return;
        const cart = await Drive.sottocartella('Testi'), vecchi = (await Drive.cerca('testo-' + f.id + '-')).filter(x => x.name.startsWith('testo-' + f.id + '-'));
        const parti = dividi(pagine);
        for (let i = 0; i < parti.length; i++) {
            const corpo = { formato: FORMATO, id: f.id, modificato: f.modificato, parte: i, parti: parti.length, da: parti[i].da, pagine: parti[i].pagine };
            const stesso = vecchi.find(x => x.name === nomeParte(f, i)) || vecchi.find(x => /\.json$/.test(x.name) && (i ? x.name.includes('.p' + (i + 1) + '.') : !/\.p\d+\.json$/.test(x.name)));
            await Drive.carica(nomeParte(f, i), cart, JSON.stringify(corpo), 'application/json', stesso && stesso.id);
        }
    }
    async function salvato(f) {
        const chiave = 'drv:' + f.id + '@' + f.modificato, c = await TestoPdf.daCache(chiave, 'eol');
        if (c)
            return c;
        const d = await leggiTesto(f);
        if (d)
            await TestoPdf.inCache(chiave, 'eol', d);
        return d;
    }
    const nonArrivato = (nome, e) => Error('Il testo di «' + nome + '» non è ancora su Drive e il PDF non è arrivato dal connettore di Claude (al massimo 10 MB per file). Aprilo una volta nell’app dal sito: ne salva il testo su Drive e qui lo legge. (' + String(e && e.message || e).slice(0, 120) + ')');
    async function testo(nome) {
        const f = await trova(nome), d = await salvato(f);
        if (d)
            return d;
        let pagine;
        try {
            pagine = await TestoPdf.tutte(async () => new Blob([await PdfCache.prendi(f.id, undefined, f.modificato)]), 'drv:' + f.id + '@' + f.modificato, 'eol');
        }
        catch (e) {
            if (!IN_ARTEFATTO)
                throw e;
            throw nonArrivato(nome, e);
        }
        salvaTesto(f, pagine).catch(e => console.warn('[FontiStudioDrive] testo non salvato su Drive', e));
        return pagine;
    }
    async function alPosto(p, e) {
        const t = p.id && p.driveModificato ? await salvato({ id: p.id, modificato: p.driveModificato }) : null;
        if (t)
            return t;
        throw IN_ARTEFATTO ? nonArrivato(p.nome, e) : e;
    }
    const vista = (t, zoom) => h('div', null, h('p.piccolo.tenue', null, 'Il PDF non è arrivato: ecco il testo salvato della pagina. Figure, formule e impaginazione restano nel PDF.'), h('p.fonti-estratto', { style: { fontSize: zoom + 'em' } }, t || 'Pagina senza testo.'));
    async function leggibili(libri) {
        const conPdf = libri.filter(l => l.pdf.length);
        if (!conPdf.some(l => l.pdf.some(p => p.driveModificato)))
            return { n: 0, di: conPdf.length };
        const r = await Drive.api('files', { query: { q: "name contains 'testo-' and trashed = false", fields: 'files(id,name)', pageSize: '1000' } });
        const nomi = new Set((r.files || []).map(x => x.name));
        return { n: conPdf.filter(l => l.pdf.every(p => p.id && p.driveModificato && nomi.has(nomeParte({ id: p.id, modificato: p.driveModificato }, 0)))).length, di: conPdf.length };
    }
    return { trova, identifica, testo, dividi, leggiTesto, salvaTesto, salvato, alPosto, vista, leggibili };
})();
