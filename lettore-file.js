"use strict";
const LettoreFile = (() => {
    const ACCETTA = '.pdf,image/*,.txt,.md,text/plain,text/markdown,.docx';
    const tipo = (f) => /\.pdf$/i.test(f.name) || f.type === 'application/pdf' ? 'pdf' : /\.docx$/i.test(f.name) ? 'docx'
        : /\.(txt|md)$/i.test(f.name) || f.type.startsWith('text/') ? 'testo' : f.type.startsWith('image/') || /\.(jpe?g|png|heic|webp)$/i.test(f.name) ? 'foto' : '';
    const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" };
    async function docx(f) {
        const b = new Uint8Array(await f.arrayBuffer()), dv = new DataView(b.buffer, b.byteOffset, b.byteLength), td = new TextDecoder();
        let e = b.length - 22;
        while (e >= 0 && dv.getUint32(e, true) !== 0x06054b50)
            e--;
        if (e < 0)
            throw new Error('non è un file Word (.docx)');
        for (let i = 0, p = dv.getUint32(e + 16, true); i < dv.getUint16(e + 10, true); i++) {
            const ln = dv.getUint16(p + 28, true), off = dv.getUint32(p + 42, true);
            if (td.decode(b.subarray(p + 46, p + 46 + ln)) === 'word/document.xml') {
                const d = off + 30 + dv.getUint16(off + 26, true) + dv.getUint16(off + 28, true), dati = b.slice(d, d + dv.getUint32(p + 20, true));
                const xml = dv.getUint16(p + 10, true) === 0 ? td.decode(dati) : await new Response(new Blob([dati]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text();
                return xml.replace(/<w:tab\/>/g, '\t').replace(/<w:br[^>]*\/>/g, '\n').replace(/<\/w:p>/g, '\n').replace(/<[^>]+>/g, '')
                    .replace(/&(#x?[0-9a-f]+|\w+);/gi, (m, c) => c[0] === '#' ? String.fromCodePoint(parseInt(c.slice(c[1] === 'x' || c[1] === 'X' ? 2 : 1), c[1] === 'x' || c[1] === 'X' ? 16 : 10)) : ENT[c] || m)
                    .replace(/\n{3,}/g, '\n\n').trim();
            }
            p += 46 + ln + dv.getUint16(p + 30, true) + dv.getUint16(p + 32, true);
        }
        throw new Error('testo del file Word non trovato');
    }
    const ocr = () => caricaChunk('ocr-pdf.js', () => typeof OcrPdf !== 'undefined');
    const pdf = (f, max) => TestoPdf.con(f, async (doc) => {
        const n = Math.min(doc.numPages, max), t = [];
        for (let i = 1; i <= n; i++)
            t.push((await TestoPdf.pagina(doc, i, 'eol')).replace(/[ \t]+/g, ' ').replace(/\n\s*\n+/g, '\n').trim());
        if (t.join('').trim().length > 20 * n)
            return t.join('\n').trim();
        await ocr();
        return OcrPdf.con(async (leggi) => { const o = []; for (let i = 1; i <= Math.min(n, 10); i++)
            o.push(await leggi(doc, i)); return o.join('\n').trim(); });
    });
    async function testo(f, max = 60) {
        const k = tipo(f);
        if (k === 'testo')
            return (await f.text()).trim();
        if (k === 'docx')
            return docx(f);
        if (k === 'pdf')
            return pdf(f, max);
        if (k === 'foto') {
            await ocr();
            return (await OcrPdf.foto([f]))[0].trim();
        }
        throw new Error('formato non letto: scegli PDF, foto, testo o Word (.docx)');
    }
    return { ACCETTA, tipo, docx, testo };
})();

const Altrui = (() => {
    let idSito = null;
    function caricaIdSito() {
        if (!idSito)
            idSito = (async () => {
                const pk = new Set(), voci = new Set(), titoli = new Set();
                try {
                    const r = await fetch('studio/indice.json', { cache: 'no-cache' });
                    if (!r.ok)
                        return { pk, voci, titoli };
                    for (const f of await r.json()) {
                        const p = await fetch('studio/' + f, { cache: 'no-cache' });
                        if (!p.ok)
                            continue;
                        const c = await p.json();
                        pk.add(c.id);
                        for (const m of c.materie || [])
                            for (const ss of m.sottostep || []) {
                                voci.add(ss.k);
                                for (const mi of ss.microstep || [])
                                    for (const s of mi.schede || []) {
                                        voci.add(s.id);
                                        titoli.add(norm(s.titolo));
                                    }
                            }
                    }
                }
                catch (_) { }
                if (!pk.size)
                    idSito = null;
                return { pk, voci, titoli };
            })();
        return idSito;
    }
    async function pulisci(e) {
        const s = await caricaIdSito();
        let n = 0;
        const togli = (r) => { Stato.elimina(r.id); n++; };
        for (const r0 of Stato.esporta()) {
            const r = r0;
            if (r.deleted)
                continue;
            if (r.type === 'impostazioni' || r.type === 'categoria') {
                if (r.acc && r.acc !== e && r.type === 'impostazioni') {
                    const d0 = predefiniti()[0];
                    Stato.salva({ ...d0 }, false, d0);
                    n++;
                }
                continue;
            }
            if (r.acc && r.acc !== e) {
                togli(r);
                continue;
            }
            if (r.daSito) {
                togli(r);
                continue;
            }
            if (r.type === 'pacchetto' && r.contenuto && s.pk.has(r.contenuto.id)) {
                togli(r);
                continue;
            }
            if (['progresso', 'statq', 'modq', 'propq', 'ripasso', 'spostamento', 'notascheda'].includes(r.type)) {
                const chiave = String(r.sk || r.id || '').replace(/^(prog|rip|sp|nota|mq|pq|sq)-/, '');
                if (s.voci.has(chiave) || Array.from(s.voci).some(v => v.length > 4 && chiave.startsWith(v + '-') && /^[CBF]-/.test(v))) {
                    togli(r);
                    continue;
                }
            }
            if (r.type === 'spiegazione' && r.quiz && s.titoli.has(norm(String(r.quiz).split(' — ').pop() || ''))) {
                togli(r);
                continue;
            }
        }
        return n;
    }
    let chiesto = false;
    async function scollega() {
        await Privacy.conProteggi();
        const q = await Proteggi.soloQui(), spento = imp().audioSuDrive === false;
        q.pdf = pdfDaCopiare() ? q.pdf : 0;
        const cosa = Proteggi.elenco(spento ? { ...q, audio: 0 } : q);
        if (cosa)
            return cosa;
        if (q.audio) {
            const audio = Proteggi.elenco(q);
            if (chiesto)
                return audio;
            chiesto = true;
            if (await chiedi('Dispositivo scollegato', [{ testo: 'Cancella anche l’audio', valore: 'si', pericolo: true }], 'Il tuo account è stato scollegato da qui e i dati vanno cancellati. Solo su questo dispositivo c’è: ' + audio + ', perché il caricamento su Drive è spento. Per tenerlo, annulla e riaccendilo in Altro › Dati e backup.') !== 'si')
                return audio;
        }
        await Privacy.svuotaAccount();
        localStorage.removeItem('imc-dispositivo');
        Drive.logout();
        avviso('Questo dispositivo è stato scollegato dal tuo account: dati locali cancellati.', 10000);
        return '';
    }
    function dispositivi() {
        const mio = Privacy.idDispositivo();
        const lista = Stato.tutti('dispositivo').sort((a, b) => b.ultimo < a.ultimo ? -1 : 1);
        return scheda('Dispositivi riconosciuti', h('div.tenue.piccolo', null, 'Vedono i tuoi dati solo i dispositivi con il tuo account Google. Uno scollegato, alla prossima apertura, cancella i dati ed esce.'), ...lista.map(d => h('div.cq-fonte', null, h('span', null, d.id === mio ? '📍' : d.revocato ? '⛔' : '📱'), h('span', null, h('b', null, d.nome + (d.id === mio ? ' (questo)' : '')), h('span.tenue.piccolo', null, ' · ultimo accesso ' + new Date(d.ultimo).toLocaleString('it-IT', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) + (d.revocato ? ' · scollegato' : '')), d.id !== mio && !d.revocato ? h('div', null, h('button.btn-testo', { onclick: async () => { if (await chiedi('Scollegare «' + d.nome + '»?', [{ testo: 'Scollega', valore: 'si', pericolo: true }], 'Alla prossima apertura cancellerà i tuoi dati ed uscirà dall\'account.') === 'si') {
                d.revocato = true;
                Stato.salva(d);
                disegna();
            } } }, 'Scollega questo dispositivo')) : null))));
    }
    return { pulisci, scollega, dispositivi };
})();
