"use strict";
const Proteggi = (() => {
    const negozio = async (modo, f) => {
        const d = await dbAudio();
        if (!d)
            return undefined;
        return new Promise(ok => {
            try {
                const t = d.transaction(['reg', 'pezzi'], modo), q = f(t.objectStore('reg'), t.objectStore('pezzi'));
                t.oncomplete = () => { d.close(); ok((q ? q.result : true)); };
                t.onerror = t.onabort = () => { d.close(); ok(undefined); };
            }
            catch (_) {
                d.close();
                ok(undefined);
            }
        });
    };
    const registrazioni = async () => ((await negozio('readonly', r => r.getAll())) || []).filter(m => m && m.n > 0);
    const daCaricare = (m) => !m.drive || (m.driveN || 0) < m.n;
    async function pdfSoloQui() {
        try {
            return (await (await caches.open('imc-pdf')).keys()).map(r => decodeURIComponent(r.url.split('/__pdf/')[1] || '').split('@')[0]).filter(id => id.startsWith('locale-') && !copiaDrive(id)).length;
        }
        catch (_) {
            return 0;
        }
    }
    function immagini() { try {
        const v = JSON.parse(localStorage.getItem('imc-allegati-attesa') || '[]');
        return Array.isArray(v) ? v.length : 0;
    }
    catch (_) {
        return 0;
    } }
    async function soloQui() {
        const [reg, pdf] = await Promise.all([registrazioni(), pdfSoloQui()]);
        return { audio: reg.filter(daCaricare).length, img: immagini(), pdf };
    }
    const n = (k, uno, piu) => k + ' ' + (k === 1 ? uno : piu);
    const elenco = (s) => [s.audio ? n(s.audio, 'registrazione audio', 'registrazioni audio') : '',
        s.img ? n(s.img, 'immagine', 'immagini') : '', s.pdf ? n(s.pdf, 'PDF della Biblioteca', 'PDF della Biblioteca') : ''].filter(Boolean).join(', ');
    const modifiche = (e) => { const m = Drive.nonSpediti(e); return m ? n(m, 'modifica', 'modifiche') : ''; };
    async function cambio(prec) {
        const cosa = [modifiche(prec), elenco(await soloQui())].filter(Boolean).join(', ');
        if (cosa)
            throw Error('Solo su questo dispositivo ci sono cose di ' + prec + ' (' + cosa + '): cambiando account andrebbero perse. '
                + 'Rientra con ' + prec + ' per salvarle su Drive, poi cambia account; per buttarle, rientra ed esci con «Esci e cancella i dati da qui».');
    }
    async function esci(cancella) {
        try {
            await Drive.sincronizza(false);
        }
        catch (e) {
            console.warn('Privacy: ultima sync non riuscita', e);
        }
        if (cancella && Drive.collegato && Drive.stato.sync !== 'ok') {
            avviso('⚠️ Drive non raggiungibile: non cancello nulla.', 9000);
            return;
        }
        if (cancella) {
            if (pdfDaCopiare())
                await conCopiaPdf();
            if (Drive.collegato)
                await caricaAudio();
            const q = await soloQui(), cosa = elenco(q);
            if (cosa && await chiedi((q.audio || q.img ? 'Cose' : 'PDF') + ' solo su questo dispositivo', [{ testo: 'Esci e cancellale', valore: 'si', pericolo: true }], 'Non ancora su Drive: ' + cosa + '. Uscendo si perdono. Riprova con la rete, oppure cancellale.') !== 'si')
                return;
            await Privacy.svuotaAccount();
        }
        else {
            const e = Privacy.accLocale(), m = e && modifiche(e);
            if (m)
                avviso('Solo su questo dispositivo: ' + m + '. Rientra con ' + e + ' per salvarle su Drive.', 9000);
            Privacy.pulisciLocalStorage(false);
        }
        Drive.logout();
        if (cancella)
            location.reload();
    }
    let inCorso = null;
    function caricaAudio() {
        if (IN_ARTEFATTO || !Drive.collegato || (imp() && imp().audioSuDrive === false))
            return Promise.resolve(0);
        return inCorso || (inCorso = (async () => {
            let fatte = 0;
            try {
                const reg = (await registrazioni()).filter(daCaricare);
                if (!reg.length)
                    return 0;
                const cart = await Drive.sottocartella('Lezioni audio');
                for (const m of reg) {
                    const b = new Blob((await negozio('readonly', (_, p) => p.getAll(IDBKeyRange.bound(m.id + '|', m.id + '|~')))) || [], { type: m.tipo });
                    const est = (m.tipo.split('/')[1] || 'm4a').split(';')[0], nome = (m.nome + ' ' + m.quando.slice(0, 16).replace('T', ' ')).replace(/[\\/:*?"<>|]/g, '-') + '.' + est;
                    const id = await Drive.carica(nome, cart, b, m.tipo || 'audio/mp4', m.drive);
                    const n0 = m.n;
                    await negozio('readwrite', r => { const q = r.get(m.id); q.onsuccess = () => { const x = q.result; if (x)
                        r.put({ ...x, drive: id, driveN: Math.max(x.driveN || 0, n0) }, m.id); }; });
                    fatte++;
                }
            }
            catch (e) {
                console.warn('[Proteggi] audio non caricato su Drive', e);
            }
            return fatte;
        })().finally(() => { inCorso = null; }));
    }
    return { soloQui, elenco, cambio, esci, caricaAudio, pdfSoloQui, immagini };
})();
