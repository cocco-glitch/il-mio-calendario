"use strict";
const PdfPezzi = (() => {
    const FORMATO = 'imc-blocchi-1', opz = { lim: 9e6 };
    const K = 4096;
    async function intervalli(byte, chiedi, ko = (_) => { }) {
        const t = new (await caricaPdfJs()).PDFDataRangeTransport(byte, null);
        t.requestDataRange = (da, a) => void chiedi(da, Math.min(a, byte)).then(x => t.onDataRange(da, x), ko);
        return TestoPdf.apri(new Uint8Array(0), { data: undefined, range: t, length: byte, rangeChunkSize: K, disableAutoFetch: true, disableStream: true });
    }
    const pre = (f) => 'pezzi-' + f.id + '-' + sha256Hex(f.modificato).slice(0, 8);
    const nomeI = (f) => pre(f) + '.json', nomeB = (f, n) => pre(f) + '.b' + n;
    const motivo = (e) => String(e?.message || e).slice(0, 120);
    async function leggi(f) {
        const x = (await Drive.cerca(nomeI(f))).find(y => y.name === nomeI(f));
        if (!x)
            return { i: null };
        const i = JSON.parse(await Drive.scaricaTesto(x.id));
        if (i.formato !== FORMATO)
            return { i: null, file: x.id };
        if (i.id !== f.id || i.modificato !== f.modificato || !Array.isArray(i.blocchi) || !(i.blocco > 0))
            throw Error('Indice PDF non valido per questa versione');
        return { i, file: x.id };
    }
    const lavori = new Map();
    function prepara(f, b, nome = '', riprova = false) {
        const k = pre(f), pendente = lavori.get(k);
        if (pendente)
            return pendente;
        const lavoro = taglia(f, b, nome, riprova).finally(() => lavori.delete(k));
        lavori.set(k, lavoro);
        return lavoro;
    }
    async function taglia(f, b, nome, riprova) {
        if (IN_ARTEFATTO || !Drive.collegato || b.size <= opz.lim)
            return;
        const D = Drive.per();
        const k = 'imc-pezzi:' + f.id + '@' + f.modificato, prove = +(localStorage.getItem(k) || 0);
        if (prove >= 3 && !riprova)
            return;
        try {
            let { i, file } = await leggi(f);
            if (i?.completo && i.byte === b.size)
                return;
            if (nome)
                avviso('Preparo «' + nome + '» per Claude. Tieni aperta l’app fino alla conferma.');
            localStorage.setItem(k, String(prove + 1));
            const cart = await D.sottocartella('Pezzi');
            if (!i || i.byte !== b.size || i.blocco !== opz.lim)
                i = { formato: FORMATO, id: f.id, modificato: f.modificato, byte: b.size, blocco: opz.lim, blocchi: [], completo: false };
            for (let j = i.blocchi.length; j * i.blocco < b.size; j++) {
                i.blocchi.push(await D.carica(nomeB(f, j + 1), cart, b.slice(j * i.blocco, (j + 1) * i.blocco), 'application/octet-stream'));
                i.completo = (j + 1) * i.blocco >= b.size;
                file = await D.carica(nomeI(f), cart, JSON.stringify(i), 'application/json', file);
                localStorage.setItem(k, '0');
            }
            if (!i.scheletro) {
                const sc = await scheletro(b).catch(e => { console.warn('[PdfPezzi] scheletro non calcolato', e); return null; });
                if (sc) {
                    i.pagine = sc.pagine;
                    i.scheletro = { id: await D.carica(pre(f) + '.s', cart, new Blob(sc.tratti.map(([c, n]) => b.slice(c * K, (c + n) * K))), 'application/octet-stream'), tratti: sc.tratti };
                    file = await D.carica(nomeI(f), cart, JSON.stringify(i), 'application/json', file);
                }
            }
            localStorage.removeItem(k);
            if (nome)
                avviso('PDF di «' + nome + '» pronto anche in Claude, con figure e formule.');
        }
        catch (e) {
            Registro.errore('pdf-pezzi', e, 'avviso', ['blocchi per Claude non preparati: ' + (nome || f.id)]);
            if (nome)
                avviso('Preparazione per Claude interrotta (' + motivo(e) + '). Nella PWA apri «' + nome + '» in Biblioteca e tocca «Prepara per Claude».', 9000);
        }
    }
    async function scheletro(b) {
        const usati = new Set();
        const doc = await intervalli(b.size, async (da, a) => {
            for (let c = Math.floor(da / K); c * K < a; c++)
                usati.add(c);
            return new Uint8Array(await b.slice(da, a).arrayBuffer());
        });
        const pagine = doc.numPages;
        try {
            for (const n of [1, pagine])
                await doc.getPage(n).catch(() => undefined);
        }
        finally {
            await TestoPdf.chiudi(doc);
        }
        const tratti = [];
        let tot = 0;
        for (const c of [...usati].sort((x, y) => x - y)) {
            if ((tot += K) > opz.lim)
                break;
            const u = tratti[tratti.length - 1];
            if (u && u[0] + u[1] === c)
                u[1]++;
            else
                tratti.push([c, 1]);
        }
        return { pagine, tratti };
    }
    const indici = new Map(), docs = new Map();
    async function versione(p) {
        const id = p.id && !p.id.startsWith('locale-') ? p.id : p.drive;
        if (!id)
            return null;
        const mod = await Drive.api('files/' + id, { query: { fields: 'modifiedTime' } }).then(m => m.modifiedTime, () => undefined) || p.driveModificato;
        return mod ? { id, modificato: mod } : null;
    }
    async function indice(p, verificata) {
        const k = (p.drive || p.id || p.nome) + '@' + (p.driveModificato || '');
        if (!indici.has(k)) {
            const fonte = verificata ? Promise.resolve(verificata) : versione(p);
            indici.set(k, fonte.then(async (f) => {
                if (!f)
                    return null;
                const { i } = await leggi(f);
                return i?.completo && Number.isSafeInteger(i.byte) && i.byte > 0 && i.blocchi.length === Math.ceil(i.byte / i.blocco) ? { f, i: { ...i, pagine: i.pagine || 0 } } : null;
            }).catch(() => null));
        }
        const x = await indici.get(k);
        if (!x)
            indici.delete(k);
        return x;
    }
    async function remoto(f, i) {
        const vivi = new Map();
        const blocco = (j) => {
            let q = vivi.get(j);
            if (q) {
                vivi.delete(j);
                vivi.set(j, q);
                return q;
            }
            q = PdfCache.prendi(i.blocchi[j], undefined, f.modificato);
            q.catch(() => vivi.delete(j));
            vivi.set(j, q);
            for (const v of vivi.keys())
                if (vivi.size > 3)
                    vivi.delete(v);
            return q;
        };
        const dove = new Map();
        let pos = 0;
        for (const [c, n] of i.scheletro?.tratti || [])
            for (let x = 0; x < n; x++, pos += K)
                dove.set(c + x, pos);
        const sch = i.scheletro ? await PdfCache.prendi(i.scheletro.id, undefined, f.modificato).catch(() => null) : null;
        const d = intervalli(i.byte, async (da, a) => {
            const out = new Uint8Array(a - da), c0 = Math.floor(da / K), c1 = Math.floor((a - 1) / K);
            if (sch && Array.from({ length: c1 - c0 + 1 }, (_, x) => dove.get(c0 + x)).every(v => v !== undefined && v < sch.length)) {
                for (let c = c0; c <= c1; c++) {
                    const s0 = Math.max(da, c * K), e0 = Math.min(a, (c + 1) * K), p = dove.get(c);
                    out.set(sch.subarray(p + s0 - c * K, p + e0 - c * K), s0 - da);
                }
                return out;
            }
            const j0 = Math.floor(da / i.blocco), j1 = Math.floor((a - 1) / i.blocco);
            const bs = await Promise.all(Array.from({ length: j1 - j0 + 1 }, (_, k) => blocco(j0 + k)));
            bs.forEach((by, k) => { const base = (j0 + k) * i.blocco, s0 = Math.max(da, base), e0 = Math.min(a, base + by.length); out.set(by.subarray(s0 - base, e0 - base), s0 - da); });
            return out;
        }, e => { console.warn('[PdfPezzi] blocco non arrivato', e); docs.delete(f.id + '@' + f.modificato); void d.then(x => TestoPdf.chiudi(x), () => undefined); });
        return d;
    }
    async function pagina(p, n) {
        const x = await indice(p);
        if (!x)
            return null;
        const k = x.f.id + '@' + x.f.modificato;
        let d = docs.get(k);
        if (!d) {
            d = remoto(x.f, x.i);
            d.catch(() => docs.delete(k));
            docs.set(k, d);
        }
        try {
            const doc = await d;
            return n >= 1 && n <= doc.numPages ? { doc, n } : null;
        }
        catch (e) {
            console.warn('[PdfPezzi] PDF a blocchi non aperto', e);
            return null;
        }
    }
    function chiudi() {
        indici.clear();
        for (const v of docs.values())
            void v.then(x => TestoPdf.chiudi(x), () => undefined);
        docs.clear();
    }
    return { prepara, pagina, indice, chiudi, opz };
})();
