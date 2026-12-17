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
            void salvaSe(f, b).then(() => pezzi(f, b, prima.nome));
        }
        return { pdf: { ...prima, id: f.id, versione, pagine: info.pagine, driveModificato: f.modificato }, mappa: info.mappa };
    }
    async function salvaSe(f, b, nome = '') {
        if (IN_ARTEFATTO || !Drive.collegato)
            return;
        try {
            if ((await Drive.cerca(prefisso(f))).some(x => x.name === nomeParte(f, 0)))
                return;
            await salvaTesto(f, await TestoPdf.tutte(async () => b, 'drv:' + f.id + '@' + f.modificato, 'eol'));
            if (nome && b.size <= 9e6)
                avviso('Testo di «' + nome + '» salvato su Drive: ora il libro si apre anche in Claude.');
        }
        catch (e) {
            console.warn('[FontiStudioDrive] testo non salvato su Drive', e);
        }
    }
    async function pezzi(f, b, nome, riprova = false) {
        if (b.size <= 9e6)
            return;
        try {
            await caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined');
            await PdfPezzi.prepara(f, b, nome, riprova);
        }
        catch (e) {
            console.warn('[FontiStudioDrive] pezzi', e);
        }
    }
    const suDrive = (p) => p.id && !p.id.startsWith('locale-') ? p.id : p.drive;
    async function scaricaLibro(ids, b) {
        let i = 0;
        for (const [id, nome] of ids) {
            i++;
            const dati = await PdfCache.prendi(id, (f, t) => {
                b.textContent = 'Scarico PDF ' + i + '/' + ids.size + '… ' + (t ? Math.round(f / t * 100) + '%' : '');
            });
            if (IN_ARTEFATTO || !Drive.collegato || dati.length <= 9e6)
                continue;
            const libro = Stato.tutti('libro').find(l => !l.deleted && l.pdf?.some(p => p.id === id));
            const pdf = libro?.pdf.find(p => p.id === id) || { id, nome };
            await dalLettore(libro || null, pdf, new Blob([dati]));
        }
    }
    async function dalLettore(l, p, b, riprova = true) {
        const id = suDrive(p);
        if (IN_ARTEFATTO || !Drive.collegato || !id)
            return;
        try {
            const m = await Drive.api('files/' + id, { query: { fields: 'modifiedTime' } });
            if (!m.modifiedTime)
                return;
            const x = l && Stato.prendi(l.id);
            if (x && p.driveModificato !== m.modifiedTime)
                Stato.salva({ ...x, pdf: x.pdf.map(q => q.nome === p.nome && q.id === p.id ? { ...q, driveModificato: m.modifiedTime } : q) });
            const f = { id, modificato: m.modifiedTime };
            await salvaSe(f, b, p.nome);
            await pezzi(f, b, p.nome, riprova);
        }
        catch (e) {
            console.warn('[FontiStudioDrive] versione Drive non letta', e);
        }
    }
    const PARTE = 9e6, FORMATO = 'imc-testo-1';
    const prefisso = (f) => 'testo-' + f.id + '-' + sha256Hex(f.modificato).slice(0, 8);
    const nomeParte = (f, i) => prefisso(f) + (i ? '.p' + (i + 1) : '') + '.json';
    function dividi(voci) {
        const out = [], enc = new TextEncoder();
        let cur = [], da = 0, peso = 200;
        voci.forEach((p, i) => { const b = enc.encode(JSON.stringify(p)).length + 1; if (cur.length && peso + b > PARTE) {
            out.push({ da, voci: cur });
            cur = [];
            da = i;
            peso = 200;
        } cur.push(p); peso += b; });
        out.push({ da, voci: cur });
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
            const corpo = { formato: FORMATO, id: f.id, modificato: f.modificato, parte: i, parti: parti.length, da: parti[i].da, pagine: parti[i].voci };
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
    const nonArrivato = (nome, e) => Error('Il testo di «' + nome + '» non è ancora su Drive e il PDF non è arrivato dal connettore di Claude (al massimo 10 MB per file). Aprilo nella PWA dal sito con Drive collegato e attendi la conferma prima di riaprirlo qui. (' + String(e && e.message || e).slice(0, 120) + ')');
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
        let id = suDrive(p), mod = p.driveModificato;
        if (!id && IN_ARTEFATTO && /\.pdf$/i.test(p.nome || '')) {
            const f = await trova(p.nome).catch(() => null);
            if (f) {
                id = f.id;
                mod = f.modificato;
            }
        }
        mod = mod || (id ? await Drive.api('files/' + id, { query: { fields: 'modifiedTime' } }).then((m) => m.modifiedTime, () => undefined) : undefined);
        const t = id && mod ? await salvato({ id, modificato: mod }) : null;
        if (t)
            return t;
        throw IN_ARTEFATTO ? nonArrivato(p.nome, e) : e;
    }
    async function perLettore(p, errore) {
        if (!IN_ARTEFATTO)
            return { pagine: await alPosto(p, errore), pezzo: null };
        const id = suDrive(p);
        if (!id)
            throw errore;
        const mod = await Drive.api('files/' + id, { query: { fields: 'modifiedTime' } })
            .then(m => m.modifiedTime, () => undefined) || p.driveModificato;
        const pdf = { ...p, driveModificato: mod };
        const pronto = await caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined').then(() => true, () => false);
        const [indice, testo] = await Promise.all([
            pronto && mod ? PdfPezzi.indice(pdf, { id, modificato: mod }) : null,
            mod ? salvato({ id, modificato: mod }).catch(() => null) : null
        ]);
        if (!indice && !testo)
            throw nonArrivato(p.nome, errore);
        const pagine = testo || [];
        if (indice)
            pagine.length = indice.i.pagine || (testo ? testo.length : (await PdfPezzi.pagina(pdf, 1))?.doc.numPages || 0);
        return { pagine, pezzo: pronto ? (n) => PdfPezzi.pagina(pdf, n) : null };
    }
    async function pagineLezione(libro, numeri, errore) {
        const fonti = new Map();
        const pagine = [];
        for (const n of numeri) {
            const x = pdfDiPagina(libro, n);
            if (!x)
                throw errore;
            const file = x.f;
            const fonte = fonti.get(file) || await perLettore(file, errore);
            fonti.set(file, fonte);
            const i = n - x.base - 1;
            let testo = fonte.pagine[i];
            if (testo === undefined) {
                const q = await fonte.pezzo?.(i + 1);
                if (!q)
                    throw errore;
                testo = await TestoPdf.pagina(q.doc, q.n, 'eol');
            }
            pagine.push({ n, testo });
        }
        return pagine;
    }
    const vista = (t, zoom, attesa = false) => h('div', null, h('p.piccolo.tenue', null, attesa ? 'Carico la pagina del PDF da Drive…'
        : 'Il PDF non è arrivato. Per vedere le figure, apri il libro nella PWA con Drive collegato, attendi la conferma e riaprilo qui.'), h('p.fonti-estratto', { style: { fontSize: zoom + 'em' } }, t || (attesa ? '' : 'Pagina senza testo.')));
    async function leggibili(libri) {
        const conPdf = libri.filter(l => l.pdf.length);
        if (!conPdf.some(l => l.pdf.some(p => p.driveModificato)))
            return { n: 0, di: conPdf.length };
        const r = await Drive.api('files', { query: { q: "name contains 'testo-' and trashed = false", fields: 'files(id,name)', pageSize: '1000' } });
        const nomi = new Set((r.files || []).map(x => x.name));
        return { n: conPdf.filter(l => l.pdf.every(p => { const id = suDrive(p); return id && p.driveModificato && nomi.has(nomeParte({ id, modificato: p.driveModificato }, 0)); })).length, di: conPdf.length };
    }
    return { trova, identifica, testo, dividi, leggiTesto, salvaTesto, salvato, alPosto, vista, leggibili, dalLettore, scaricaLibro, perLettore, pagineLezione };
})();

const Ponte = (() => {
    const FORMATO = 'imc-ponte-1', OGNI = 6e5, KS = 'imc-ponte', KL = 'imc-ponte-letto';
    const nome = (i) => 'dati.p' + (i + 1) + '.json';
    const delPonte = (f) => /^dati\.p\d+\.json$/.test(f.name);
    const leggi = (k) => { try {
        return JSON.parse(localStorage.getItem(k) || '{}') || {};
    }
    catch (_) {
        return {};
    } };
    const ricorda = (k, v) => { try {
        localStorage.setItem(k, JSON.stringify(v));
    }
    catch (_) { } };
    async function impronta(t) {
        const d = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(t));
        return Array.from(new Uint8Array(d)).map(x => x.toString(16).padStart(2, '0')).join('');
    }
    let inCorso = false, timer = 0;
    const riga = () => { if (typeof DrivePwa !== 'undefined')
        DrivePwa.aggiornaRiga(); };
    async function forse(ora = Date.now(), subito = false) {
        if (IN_ARTEFATTO || !Drive.collegato)
            return 'spento';
        if (ora - giaC > 12e4 || subito) {
            giaC = ora;
            await daClaude().catch(e => console.warn('[Ponte] dati di Claude non letti', e));
        }
        const s = leggi(KS), resto = subito ? 0 : (Number(s.t) || 0) + OGNI - ora;
        if (resto > 0 || inCorso) {
            if (!timer)
                timer = setTimeout(() => { timer = 0; void forse(); }, Math.max(resto, 6e4));
            return 'attesa';
        }
        inCorso = true;
        try {
            const records = Stato.esporta(), firma = await impronta(JSON.stringify(records));
            if (firma === s.firma) {
                ricorda(KS, { ...s, t: ora });
                riga();
                return 'uguale';
            }
            const cart = await Drive.sottocartella('ponte'), esistenti = await Drive.elencaTutti(cart);
            const parti = FontiStudioDrive.dividi(records), serie = firma.slice(0, 12) + '-' + ora.toString(36), quando = new Date(ora).toISOString();
            for (const i of [...parti.keys()].slice(1).concat(0)) {
                const corpo = { formato: FORMATO, schemaVersion: SCHEMA_DATI, serie, salvatoIl: quando, parte: i, parti: parti.length, da: parti[i].da, records: parti[i].voci };
                const f = esistenti.find(x => x.name === nome(i));
                await Drive.carica(nome(i), cart, JSON.stringify(corpo), 'application/json', f && f.id);
            }
            ricorda(KS, { t: ora, firma, parti: parti.length });
            riga();
            return 'scritto';
        }
        catch (e) {
            console.warn('[Ponte] dati non scritti su Drive', e);
            return 'errore';
        }
        finally {
            inCorso = false;
        }
    }
    async function parti(fs, p1) {
        const prima = JSON.parse(await Drive.scaricaTesto(p1.id)), records = [];
        if (prima.formato !== FORMATO || prima.parte !== 0 || !(prima.parti >= 1))
            throw Error('Il file dei dati della PWA su Drive non è leggibile (formato diverso).');
        for (let i = 0; i < prima.parti; i++) {
            const f = i ? fs.find(x => x.name === nome(i)) : p1;
            if (!f)
                return null;
            const p = i ? JSON.parse(await Drive.scaricaTesto(f.id)) : prima;
            if (p.formato !== FORMATO || p.serie !== prima.serie || p.parte !== i || p.da !== records.length || !Array.isArray(p.records))
                return null;
            records.push(...p.records);
        }
        return { records, prima };
    }
    async function aggiorna(forza = false) {
        for (let giro = 0;; giro++) {
            const fs = (await Drive.cerca('dati.p')).filter(delPonte), p1 = fs.find(f => f.name === nome(0));
            if (!p1)
                return { stato: 'assente', cambiati: 0, totale: 0, salvatoIl: '' };
            const l = leggi(KL);
            cartella = p1.parents?.[0] || cartella;
            if (!forza && l.id === p1.id && l.m === p1.modifiedTime) {
                base = Date.parse(String(l.quando)) || 0;
                return { stato: 'uguale', cambiati: 0, totale: 0, salvatoIl: String(l.quando || '') };
            }
            const x = await parti(fs, p1);
            if (!x) {
                if (giro < 1)
                    continue;
                throw Error('La PWA sta aggiornando i dati su Drive: riprova tra un minuto.');
            }
            const validi = x.records.filter(r => !!r && typeof r.id === 'string' && typeof r.type === 'string');
            await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined');
            const conto = Riepilogo.conta(validi), cambiati = Stato.unisci(validi);
            ricorda(KL, { id: p1.id, m: p1.modifiedTime, quando: x.prima.salvatoIl });
            if (cambiati)
                Drive.programma();
            base = Date.parse(x.prima.salvatoIl) || 0;
            return { stato: 'letto', cambiati, totale: x.records.length, salvatoIl: x.prima.salvatoIl, conto };
        }
    }
    const FC = 'imc-ponte-claude-1', KU = 'imc-ponte-uscito', DI_C = /^claude\.([\w-]+)\.p(\d+)\.json$/;
    const nomeC = (serie, i) => 'claude.' + serie + '.p' + (i + 1) + '.json';
    let base = 0, cartella = '', giaC = -1e9;
    async function versoPwa(ora = Date.now()) {
        const da = Math.max(base, Number(leggi(KU).t) || 0), recs = Stato.esporta().filter(r => (r.updatedAt || 0) > da && (r.updatedAt || 0) <= ora);
        if (!recs.length)
            return 0;
        if (!cartella)
            throw Error('Nessun dato della PWA su Drive: apri l’app dal sito e collega Drive, poi riprova.');
        const parti = FontiStudioDrive.dividi(recs), serie = ora.toString(36) + '-' + Math.random().toString(36).slice(2, 6), quando = new Date(ora).toISOString();
        for (const i of [...parti.keys()].slice(1).concat(0)) {
            const corpo = { formato: FC, schemaVersion: SCHEMA_DATI, serie, salvatoIl: quando, parte: i, parti: parti.length, da: parti[i].da, records: parti[i].voci };
            await Artefatto.strumento('create_file', { title: nomeC(serie, i), parentId: cartella, textContent: JSON.stringify(corpo), contentMimeType: 'application/json', disableConversionToGoogleType: true });
        }
        ricorda(KU, { t: ora });
        return recs.length;
    }
    async function daClaude() {
        const cart = await Drive.sottocartella('ponte'), fs = (await Drive.elencaTutti(cart)).filter(f => DI_C.test(f.name)), serie = new Map();
        for (const f of fs) {
            const k = DI_C.exec(f.name)[1];
            serie.set(k, (serie.get(k) || []).concat(f));
        }
        let n = 0;
        for (const k of [...serie.keys()].sort()) {
            const gruppo = serie.get(k), p1 = gruppo.find(f => f.name === nomeC(k, 0));
            if (!p1)
                continue;
            const prima = JSON.parse(await Drive.scaricaTesto(p1.id)), recs = [];
            if (prima.formato !== FC || prima.serie !== k)
                continue;
            for (let i = 0; i < prima.parti; i++) {
                const f = gruppo.find(x => x.name === nomeC(k, i)), p = !f ? null : i ? JSON.parse(await Drive.scaricaTesto(f.id)) : prima;
                if (!p || p.serie !== k || p.parte !== i || p.da !== recs.length || !Array.isArray(p.records)) {
                    recs.length = 0;
                    break;
                }
                recs.push(...p.records);
            }
            if (!recs.length)
                continue;
            await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined');
            const v = recs.filter(r => !!r && typeof r.id === 'string' && typeof r.type === 'string'), c = Riepilogo.conta(v);
            n += Stato.unisci(v);
            if (c.nuovi + c.aggiornati + c.saltati)
                avviso('Da Claude' + data(prima.salvatoIl) + ': ' + Riepilogo.frase(c) + '.', 8000);
            const cestino = Drive.idCartella('_cestino app');
            for (const f of gruppo)
                await Drive.api('files/' + f.id, { method: 'PATCH', query: { addParents: cestino, removeParents: cart, fields: 'id' } });
        }
        return n;
    }
    const data = (iso) => { const d = new Date(iso); return isNaN(+d) ? '' : ' (salvati il ' + d.toLocaleString('it-IT', { day: 'numeric', month: 'numeric', hour: '2-digit', minute: '2-digit' }) + ')'; };
    async function daPwa(tocco) {
        try {
            const e = await aggiorna(tocco);
            if (e.stato === 'assente') {
                if (tocco)
                    avviso('Nessun dato della PWA su Drive: apri l’app dal sito, collega Drive e aspetta la sincronizzazione.', 8000);
                return;
            }
            if (e.stato === 'uguale') {
                if (tocco)
                    avviso('Già aggiornato con la PWA' + data(e.salvatoIl) + '.');
                return;
            }
            if (tocco || e.cambiati)
                avviso('Dalla PWA' + data(e.salvatoIl) + ': ' + (e.conto ? Riepilogo.frase(e.conto) : e.cambiati + ' cambiati') + '.', 8000);
            verso(tocco);
        }
        catch (err) {
            if (tocco)
                avviso(String(err?.message || err).slice(0, 200), 8000);
            else
                console.warn('[Ponte] dati della PWA non letti', err);
        }
    }
    let ogni = 0;
    function verso(tocco) {
        void versoPwa().then(n => { if (tocco)
            avviso(n ? 'Mandati alla PWA ' + n + (n === 1 ? ' elemento cambiato' : ' elementi cambiati') + ' in Claude: li unisce alla prossima sincronizzazione.' : 'Niente di nuovo da mandare alla PWA.', 8000); }, e => { if (tocco)
            avviso(String(e?.message || e).slice(0, 200), 8000);
        else
            console.warn('[Ponte] dati non mandati alla PWA', e); });
        if (!ogni) {
            ogni = setInterval(() => verso(false), OGNI);
            addEventListener('visibilitychange', () => { if (document.hidden)
                verso(false); });
        }
    }
    return { forse, aggiorna, daPwa, versoPwa, daClaude, nome, nomeC, FORMATO, FC, OGNI };
})();
