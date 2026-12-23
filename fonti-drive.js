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
    function dividi(voci, max = PARTE) {
        const out = [], enc = new TextEncoder();
        let cur = [], da = 0, peso = 200;
        voci.forEach((p, i) => { const b = enc.encode(JSON.stringify(p)).length + 1; if (cur.length && peso + b > max) {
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
    async function salvaTesto(f, pagine, D = Drive.per()) {
        if (IN_ARTEFATTO || !Drive.collegato || !pagine.some(p => p.trim()))
            return;
        const cart = await D.sottocartella('Testi'), vecchi = (await D.cerca('testo-' + f.id + '-')).filter(x => x.name.startsWith('testo-' + f.id + '-'));
        const parti = dividi(pagine);
        for (let i = 0; i < parti.length; i++) {
            const corpo = { formato: FORMATO, id: f.id, modificato: f.modificato, parte: i, parti: parti.length, da: parti[i].da, pagine: parti[i].voci };
            const stesso = vecchi.find(x => x.name === nomeParte(f, i)) || vecchi.find(x => /\.json$/.test(x.name) && (i ? x.name.includes('.p' + (i + 1) + '.') : !/\.p\d+\.json$/.test(x.name)));
            await D.carica(nomeParte(f, i), cart, JSON.stringify(corpo), 'application/json', stesso && stesso.id);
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
    const nonArrivato = (nome, e) => Error('Il testo di «' + nome + '» non è ancora su Drive e il PDF non è arrivato dal connettore di Claude (al massimo 10 MB per file). Nella PWA dal sito tocca «Prepara per Claude» nel libro in Biblioteca. (' + String(e && e.message || e).slice(0, 120) + ')');
    async function testo(nome) {
        const D = Drive.per(), f = await trova(nome), d = await salvato(f);
        if (d)
            return d;
        D.per();
        let pagine;
        try {
            pagine = await TestoPdf.tutte(async () => new Blob([await PdfCache.prendi(f.id, undefined, f.modificato)]), 'drv:' + f.id + '@' + f.modificato, 'eol');
        }
        catch (e) {
            if (!IN_ARTEFATTO)
                throw e;
            throw nonArrivato(nome, e);
        }
        salvaTesto(f, pagine, D).catch(e => console.warn('[FontiStudioDrive] testo non salvato su Drive', e));
        return pagine;
    }
    async function alPosto(p, e) {
        let id = suDrive(p), mod = p.driveModificato;
        if (!id && IN_ARTEFATTO && /\.pdf$/i.test(p.nome)) {
            const f = await trova(p.nome).catch(() => null);
            if (f)
                ({ id, modificato: mod } = f);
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
        : 'Il PDF non è arrivato. Per le figure, nella PWA tocca «Prepara per Claude» nel libro in Biblioteca.'), h('p.fonti-estratto', { style: { fontSize: zoom + 'em' } }, t || (attesa ? '' : 'Pagina senza testo.')));
    async function leggibili(libri) {
        const conPdf = libri.filter(l => l.pdf.length);
        let nomi = new Set();
        if (conPdf.some(l => l.pdf.some(p => p.driveModificato)))
            nomi = new Set(((await Drive.api('files', { query: { q: "name contains 'testo-' and trashed = false", fields: 'files(id,name)', pageSize: '1000' } })).files || []).map(x => x.name));
        const mancano = conPdf.filter(l => !l.pdf.every(p => { const id = suDrive(p); return id && p.driveModificato && nomi.has(nomeParte({ id, modificato: p.driveModificato }, 0)); }));
        return { n: conPdf.length - mancano.length, di: conPdf.length, mancano };
    }
    return { trova, identifica, testo, dividi, leggiTesto, salvaTesto, salvato, alPosto, vista, leggibili, dalLettore, scaricaLibro, perLettore, pagineLezione };
})();

const Ponte = (() => {
    const FORMATO = 'imc-ponte-1', F2 = 'imc-ponte-2', OGNI = 6e5, KS = 'imc-ponte', KL = 'imc-ponte-letto';
    const nomeS = (pos, i) => 'dati.' + pos + '.p' + (i + 1) + '.json';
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
    const indice = async (es) => {
        const f = es.find(x => x.name === nome(0));
        return f ? Drive.scaricaTesto(f.id).then(t => JSON.parse(t), () => null) : null;
    };
    const riga = () => { if (typeof DrivePwa !== 'undefined')
        DrivePwa.aggiornaRiga(); };
    async function forse(ora = Date.now(), subito = false) {
        if (IN_ARTEFATTO || !Drive.collegato)
            return 'spento';
        const D = Drive.per();
        if (!Drive.lettura)
            esitoC('per riceverli concedi la lettura di Drive (pulsante qui sotto).');
        else if (ora - giaC > 12e4 || subito) {
            giaC = ora;
            await daClaude().then(() => esitoC(''), e => { guasto(false, e); esitoC(String(e?.message || e).slice(0, 160)); });
        }
        const s = leggi(KS), resto = subito ? 0 : (Number(s.t) || 0) + OGNI - ora;
        if (resto > 0 || inCorso) {
            if (!timer)
                timer = setTimeout(() => { timer = 0; void forse(); }, Math.max(resto, 6e4));
            return 'attesa';
        }
        inCorso = true;
        try {
            const records = Stato.esporta().map(intero), uniti = (leggi(KC).s || []), firma = await impronta(JSON.stringify(records) + '|' + uniti.join(','));
            if (firma === s.firma) {
                if (!Scambio.quando('m'))
                    Scambio.segna('m', records.length, Number(s.t) || ora);
                ricorda(KS, { ...s, t: ora });
                riga();
                return 'uguale';
            }
            const cart = await D.sottocartella('ponte'), parti = FontiStudioDrive.dividi(records), serie = firma.slice(0, 12) + '-' + ora.toString(36), quando = new Date(ora).toISOString();
            let es = await D.elencaTutti(cart), prima = await indice(es), pos = 'a';
            const id = (n) => es.find(x => x.name === n)?.id;
            for (let giro = 1;; giro++) {
                pos = prima && prima.formato === F2 && prima.pos === 'a' ? 'b' : 'a';
                for (const i of parti.keys())
                    await D.carica(nomeS(pos, i), cart, JSON.stringify({ formato: F2, schemaVersion: SCHEMA_DATI, serie, salvatoIl: quando, parte: i, parti: parti.length, da: parti[i].da, records: parti[i].voci }), 'application/json', id(nomeS(pos, i)));
                es = await D.elencaTutti(cart);
                const dopo = await indice(es);
                if ((dopo?.serie || '') === (prima?.serie || '') && dopo?.pos === prima?.pos)
                    break;
                if (giro >= 3) {
                    ricorda(KS, { t: ora, m: 'Dati per Claude non scritti: un altro dispositivo li sta scrivendo insieme a questo. Riprovo alla prossima sincronizzazione.' });
                    riga();
                    return 'errore';
                }
                prima = dopo;
            }
            await D.carica(nome(0), cart, JSON.stringify({ formato: F2, schemaVersion: SCHEMA_DATI, serie, pos, salvatoIl: quando, parte: -1, parti: parti.length, da: 0, records: [], uniti }), 'application/json', id(nome(0)));
            ricorda(KS, { t: ora, firma, parti: parti.length });
            Scambio.segna('m', records.length, ora);
            riga();
            return 'scritto';
        }
        catch (e) {
            guasto(false, e);
            return 'errore';
        }
        finally {
            inCorso = false;
        }
    }
    function esitoC(m) {
        ricorda('imc-ponte-cq', { m });
        riga();
        if (m && !detto) {
            detto = true;
            avviso('Dati da Claude non uniti: ' + m, 8000);
        }
    }
    async function parti(fs, p1, fmt = FORMATO, nm = nome, letta) {
        const prima = letta || JSON.parse(await Drive.scaricaTesto(p1.id)), records = [];
        if (prima.formato !== fmt || prima.parte !== 0 || !(prima.parti >= 1))
            throw Error('Il file della PWA su Drive non è leggibile.');
        for (let i = 0; i < prima.parti; i++) {
            const f = i ? fs.find(x => x.name === nm(i)) : p1;
            if (!f)
                return null;
            const p = i ? JSON.parse(await Drive.scaricaTesto(f.id)) : prima;
            if (p.formato !== fmt || p.serie !== prima.serie || p.parte !== i || p.da !== records.length || !Array.isArray(p.records))
                return null;
            records.push(...p.records);
        }
        return { records, prima };
    }
    async function aggiorna(forza = false) {
        for (let giro = 0;; giro++) {
            const fs = (await Drive.cerca('dati.p', '', true)).filter(delPonte), p1 = fs.find(f => f.name === nome(0));
            if (!p1)
                return { stato: 'assente', cambiati: 0, totale: 0, salvatoIl: '' };
            const l = leggi(KL);
            cartella = p1.parents?.[0] || cartella;
            if (!forza && l.id === p1.id && l.m === p1.modifiedTime && versioni())
                return { stato: 'uguale', cambiati: 0, totale: 0, salvatoIl: String(l.quando || '') };
            const i0 = JSON.parse(await Drive.scaricaTesto(p1.id));
            const p0 = i0.pos === 'b' ? 'b' : 'a';
            const x = i0.formato === F2 ? await (async () => {
                for (const pos of [p0, p0 === 'a' ? 'b' : 'a']) {
                    const fs2 = await Drive.cerca('dati.' + pos + '.p', '', true), d0 = fs2.find(f => f.name === nomeS(pos, 0));
                    const y = d0 && await parti(fs2, d0, F2, i => nomeS(pos, i)).catch(() => null);
                    if (y)
                        return { records: y.records, prima: { ...y.prima, uniti: i0.uniti } };
                }
                return null;
            })() : await parti(fs, p1, FORMATO, nome, i0);
            if (!x) {
                if (giro < 1)
                    continue;
                throw Error('La PWA sta aggiornando i dati su Drive: riprova tra un minuto.');
            }
            const { c: conto, n: cambiati } = await unisci(x.records);
            ricorda(KL, { id: p1.id, m: p1.modifiedTime, quando: x.prima.salvatoIl });
            ricorda(KP, { s: x.prima.uniti || [] });
            void pulisci().catch(() => 0);
            vers = {};
            for (const r of x.records)
                if (r && r.id)
                    vers[r.id] = r.updatedAt || 0;
            ricorda(KV, vers);
            ricevuta(vers, Date.parse(x.prima.salvatoIl) || 0);
            if (cambiati)
                Drive.programma();
            Scambio.segna('r', x.records.length);
            return { stato: 'letto', cambiati, totale: x.records.length, salvatoIl: x.prima.salvatoIl, conto };
        }
    }
    const FC = 'imc-ponte-claude-1', KU = 'imc-ponte-uscito', DI_C = /^claude\.([\w-]+)\.p(\d+)\.json$/;
    const nomeC = (serie, i) => 'claude.' + serie + '.p' + (i + 1) + '.json';
    const KV = 'imc-ponte-v', KC = 'imc-ponte-c', KE = 'imc-ponte-e', KB = 'imc-ponte-l', KP = 'imc-ponte-pulisci', KM = 'imc-ponte-mandati', KN = 'imc-ponte-rimandati', KO = 'imc-ponte-orfani';
    const TRASPORTO = /large|risposto|no reply|request failed|time|network|fetch/i;
    let vers = null, cartella = '', giaC = -1e9;
    const versioni = () => { const x = vers || leggi(KV); return Object.keys(x).length ? vers = x : null; };
    function ricevuta(v, salvato) {
        const m = leggi(KM), volte = leggi(KN);
        let cambi = false;
        for (const id in volte)
            if (!(id in m) || (v[id] ?? -1) >= volte[id][0]) {
                delete volte[id];
                cambi = true;
            }
        if (salvato > (Number(leggi(KU).t) || 0) + 3e5)
            for (const id in m) {
                const n = volte[id]?.[0] === m[id] ? volte[id][1] : 0;
                if ((v[id] ?? -1) < m[id] && n < 3) {
                    volte[id] = [m[id], n + 1];
                    delete m[id];
                    cambi = true;
                }
            }
        if (cambi) {
            ricorda(KM, m);
            ricorda(KN, volte);
        }
    }
    async function versoPwa(ora = Date.now()) {
        const v = versioni(), m = leggi(KM), u = (r) => r.updatedAt || 0;
        if (!cartella || !v)
            throw Error(NESSUNO);
        const recs = Stato.esporta().map(intero).filter(r => u(r) <= ora && u(r) > (v[r.id] ?? -1) && u(r) > (m[r.id] ?? -1));
        if (!recs.length)
            return 0;
        let lim = Number(leggi(KB).b) || 1 << 20, tentativi = 0;
        for (;;) {
            const parti = FontiStudioDrive.dividi(recs, lim), serie = ora.toString(36) + '-' + Math.random().toString(36).slice(2, 6), quando = new Date(ora).toISOString();
            let s = lim;
            try {
                for (const i of [...parti.keys()].slice(1).concat(0)) {
                    const testo = JSON.stringify({ formato: FC, schemaVersion: SCHEMA_DATI, serie, salvatoIl: quando, parte: i, parti: parti.length, da: parti[i].da, records: parti[i].voci });
                    s = testo.length;
                    await Artefatto.strumento('create_file', { title: nomeC(serie, i), parentId: cartella, textContent: testo, contentMimeType: 'application/json', disableConversionToGoogleType: true });
                }
                break;
            }
            catch (e) {
                ricorda(KO, { s: (leggi(KO).s || []).concat(serie).slice(-50) });
                if (!TRASPORTO.test(String(e?.message || e)) || lim < 1024 || ++tentativi >= 10)
                    throw e;
                lim = Math.min(lim, s) >> 1;
            }
        }
        for (const r of recs)
            m[r.id] = u(r);
        for (const id in m)
            if ((v[id] ?? -1) >= m[id])
                delete m[id];
        ricorda(KB, { b: lim });
        ricorda(KU, { t: ora });
        ricorda(KM, m);
        Scambio.segna('m', recs.length, ora);
        return recs.length;
    }
    let unendo = null;
    function daClaude() { return unendo || (unendo = unisciClaude().finally(() => { unendo = null; })); }
    async function unisciClaude() {
        const D = Drive.per(), cart = await D.sottocartella('ponte'), fs = (await D.elencaTutti(cart)).filter(f => DI_C.test(f.name)), serie = new Map();
        for (const f of fs) {
            const k = DI_C.exec(f.name)[1];
            serie.set(k, (serie.get(k) || []).concat(f));
        }
        const prima = (leggi(KC).s || []), uniti = prima.filter(k => serie.has(k)), nuove = [], tutti = new Map();
        let da = '', a = '';
        const saltate = [];
        for (const k of [...serie.keys()].sort()) {
            const gruppo = serie.get(k), p1 = gruppo.find(f => f.name === nomeC(k, 0));
            if (!p1 || uniti.includes(k))
                continue;
            let motivo = 'una parte manca';
            const x = await parti(gruppo, p1, FC, i => nomeC(k, i)).catch(e => { motivo = String(e?.message || e).slice(0, 80); return null; });
            if (!x || x.prima.serie !== k) {
                saltate.push(k + ': ' + motivo);
                continue;
            }
            if (!x.records.length)
                continue;
            for (const r of x.records) {
                const m = r && tutti.get(r.id), u = r && unisciRec(m, r);
                if (u)
                    tutti.set(r.id, u);
                else if (r && (!m || (r.updatedAt || 0) >= (m.updatedAt || 0)))
                    tutti.set(r.id, r);
            }
            nuove.push(k);
            da = da || x.prima.salvatoIl;
            a = x.prima.salvatoIl;
        }
        let n = 0;
        D.idCartella('app');
        if (nuove.length) {
            const io = Privacy.accLocale(), presi = [...tutti.values()].filter(r => !io || !r.acc || r.acc === io), altrui = tutti.size - presi.length;
            const { c, n: m } = await unisci(presi);
            n = m;
            if (n)
                Drive.programma();
            Scambio.segna('r', tutti.size);
            const quando = nuove.length < 2 ? data(da) : ' (' + nuove.length + ' invii' + (giorno(da) && giorno(a) ? ', dal ' + giorno(da) + ' al ' + giorno(a) : '') + ')';
            if (c.nuovi + c.aggiornati + c.saltati + altrui)
                avviso('Da Claude' + quando + ': ' + Riepilogo.frase(c) + (altrui ? ' · ' + altrui + ' di un altro account, non presi' : '') + '.', 8000);
        }
        if (nuove.length || uniti.length !== prima.length)
            ricorda(KC, { s: uniti.concat(nuove).slice(-500) });
        if (saltate.length)
            throw Error((nuove.length + saltate.length) + ' invii trovati, ' + nuove.length + ' uniti, ' + saltate.length + ' illeggibili (' + saltate[0] + ').');
        return n;
    }
    let pulendo = null, sposta = true;
    function pulisci() {
        return pulendo || (pulendo = (async () => {
            const s = (leggi(KP).s || []).concat((leggi(KO).s || []));
            if (!IN_ARTEFATTO || !sposta || !cartella || !s.length)
                return 0;
            const fs = (await Drive.elencaTutti(cartella)).filter(f => { const m = DI_C.exec(f.name); return !!m && s.includes(m[1]); });
            if (!fs.length) {
                ricorda(KO, {});
                return 0;
            }
            const cestino = (await Drive.cercaCartelle('_cestino app', true)).find(c => c.name === '_cestino app');
            if (!cestino)
                return 0;
            let n = 0;
            for (const f of fs) {
                try {
                    await Artefatto.strumento('update_file', { fileId: f.id, parentId: cestino.id });
                    n++;
                }
                catch (e) {
                    if (e?.codice === 'not_granted')
                        sposta = false;
                    console.warn('[Ponte] pulizia', e);
                    break;
                }
            }
            return n;
        })().finally(() => { pulendo = null; }));
    }
    async function unisci(rs) {
        await caricaChunk('unione.js', () => typeof Riepilogo !== 'undefined');
        const v = rs.filter(r => !!r && typeof r.id === 'string' && typeof r.type === 'string');
        return { c: Riepilogo.conta(v), n: Stato.unisci(v) };
    }
    const NESSUNO = 'Nessun dato della PWA su Drive: apri l’app dal sito e collega Drive, poi riprova.';
    const guasto = (tocco, e) => { if (tocco)
        avviso(String(e?.message || e).slice(0, 200), 8000);
    else
        console.warn('[Ponte]', e); };
    const giorno = (iso) => { const d = new Date(iso); return isNaN(+d) ? '' : d.toLocaleString('it-IT', { dateStyle: 'short', timeStyle: 'short' }); };
    const data = (iso) => giorno(iso) ? ' (salvati il ' + giorno(iso) + ')' : '';
    async function daPwa(tocco) {
        try {
            const e = await aggiorna(tocco);
            ricorda(KR, {});
            if (e.stato === 'assente') {
                if (tocco)
                    avviso(NESSUNO, 8000);
                return;
            }
            if (e.stato === 'uguale') {
                if (tocco)
                    avviso('Già aggiornato con la PWA' + data(e.salvatoIl) + '.');
            }
            else if (tocco || e.cambiati)
                avviso('Dalla PWA' + data(e.salvatoIl) + ': ' + (e.conto ? Riepilogo.frase(e.conto) : e.cambiati + ' cambiati') + '.', 8000);
            verso(tocco);
        }
        catch (err) {
            ricorda(KR, { m: String(err?.message || err).slice(0, 160) });
            guasto(tocco, err);
        }
        finally {
            mostra();
        }
    }
    const KR = 'imc-ponte-r', esito = () => {
        const e = leggi(KE), t = Number(leggi(KU).t) || 0, r = String(leggi(KR).m || '');
        return (r ? 'Dati dalla PWA non letti: ' + r + ' ' : '') + (Number(e.t) > t ? 'Ultimo invio alla PWA non riuscito: ' + e.m : Scambio.riga());
    };
    const mostra = () => document.querySelectorAll('.ponte-esito').forEach(x => { x.textContent = esito(); });
    let ogni = 0, detto = false;
    function verso(tocco) {
        void versoPwa().then(n => { ricorda(KE, {}); mostra(); if (tocco)
            avviso(n ? 'Mandati alla PWA: ' + n + ' elementi. Li unisce alla prossima sincronizzazione.' : 'Niente di nuovo da mandare alla PWA.', 8000); }, e => { const m = String(e?.message || e).slice(0, 200); ricorda(KE, { t: Date.now(), m }); mostra(); if (tocco || !detto)
            avviso('Invio alla PWA non riuscito: ' + m, 8000); detto = true; });
        if (!ogni) {
            ogni = setInterval(() => verso(false), OGNI);
            addEventListener('visibilitychange', () => { if (document.hidden)
                verso(false); });
        }
    }
    return { forse, aggiorna, daPwa, versoPwa, daClaude, pulisci, esito };
})();

const Doppioni = (() => {
    async function trova() {
        const app = await Drive.omonimi(CARTELLA_APP, 'root', true), dati = [];
        for (const a of app)
            for (const d of await Drive.omonimi('dati', a, true))
                dati.push(...await Drive.omonimi('dati.json', d));
        return { app, dati };
    }
    async function unisci(l, email) {
        const dopo = [];
        let n = 0;
        for (const f of l) {
            const m = f.mio && await Drive.firmaDati(f.id).catch(() => ''), j = await Drive.scaricaTesto(f.id).then(t => JSON.parse(t), () => null), r = Array.isArray(j) ? j : j?.records;
            if (!Array.isArray(r) || Number(j.schemaVersion) > SCHEMA_DATI)
                continue;
            Stato.unisci(r.filter(x => !x.acc || x.acc === email.toLowerCase()));
            n++;
            if (m)
                dopo.push([f.id, m]);
        }
        return { n, dopo };
    }
    async function rinomina(l) {
        for (const [id, m] of l)
            if (await Drive.firmaDati(id).catch(() => '') === m)
                await Drive.api('files/' + id, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: 'dati-unito-' + ymd(new Date()) + '-' + hm(new Date()).replace(':', '') + '.json' }), query: { fields: 'id' } }).catch(e => console.warn('Drive: doppione non rinominato', e));
        avviso('Su Drive i dati erano in più file: li ho uniti in uno. Niente è stato eliminato.', 8000);
    }
    async function copiaDelGiorno(testo) {
        const nome = 'dati-' + ymd(new Date()) + '.json', dir = Drive.idCartella('backup');
        if (await Drive.trovaFile(nome, dir))
            return;
        await Drive.carica(nome, dir, testo, 'application/json');
        const tutti = (await Drive.elenca(dir, " and name contains 'dati-'")).sort((a, b) => a.name < b.name ? 1 : -1);
        for (const f of tutti.slice(30))
            await Drive.api('files/' + f.id, { method: 'PATCH', query: { addParents: Drive.idCartella('_cestino app'), removeParents: dir, fields: 'id' } });
    }
    return { trova, unisci, rinomina, copiaDelGiorno };
})();
