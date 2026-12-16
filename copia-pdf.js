"use strict";
const CopiaPdf = (() => {
    let corsa = null;
    function daCopiare() {
        const v = [];
        for (const l of Stato.tutti('libro'))
            if (!l.deleted)
                for (const p of l.pdf || [])
                    if (p.id && p.id.startsWith('locale-') && !p.drive)
                        v.push({ l, p });
        return v;
    }
    async function giaSuDrive(hash, cart) {
        const r = await Drive.api('files', { query: { q: "appProperties has { key='imcHash' and value='" + hash + "' } and '" + cart + "' in parents and trashed = false", fields: 'files(id)', spaces: 'drive' } });
        return r.files && r.files[0] ? r.files[0].id : '';
    }
    async function carica(nome, dati, hash, cart) {
        const ini = await Drive.firma('https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&fields=id', { method: 'POST',
            headers: { 'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Type': 'application/pdf', 'X-Upload-Content-Length': String(dati.length) },
            body: JSON.stringify({ name: nome, parents: [cart], mimeType: 'application/pdf', appProperties: { imcHash: hash } }) });
        const dove = ini.ok ? ini.headers.get('Location') : '';
        if (!dove)
            throw new Error('Drive ' + ini.status + ': caricamento non avviato');
        const r = await Drive.firma(dove, { method: 'PUT', headers: { 'Content-Type': 'application/pdf' }, body: dati });
        if (!r.ok)
            throw new Error('Drive ' + r.status + ': caricamento non riuscito');
        return (await r.json()).id;
    }
    async function giro() {
        const lista = daCopiare();
        if (!lista.length || IN_ARTEFATTO || !Drive.collegato)
            return lista.length;
        let cart = '', fatti = 0;
        for (const { l, p } of lista) {
            try {
                const dati = await PdfCache.prendi(p.id, undefined, p.versione, true);
                const hash = p.versione || p.id.slice(7);
                cart = cart || await Drive.sottocartella('Biblioteca app');
                const id = await giaSuDrive(hash, cart) || await carica(p.nome, dati, hash, cart);
                const ora = Stato.prendi(l.id), q = ora && (ora.pdf || []).find(x => x.id === p.id);
                if (ora && q && !q.drive) {
                    q.drive = id;
                    Stato.salva(ora);
                    if (dati.length > 9e6) {
                        const blob = new Blob([dati]);
                        void caricaFontiDrive().then(() => FontiStudioDrive.dalLettore(ora, q, blob, false))
                            .catch(e => console.warn('[CopiaPdf] preparazione per Claude', e));
                    }
                }
                fatti++;
            }
            catch (e) {
                console.warn('CopiaPdf: «' + p.nome + '» resta solo su questo dispositivo', e);
            }
        }
        if (fatti)
            avviso(fatti === 1 ? '1 PDF della Biblioteca copiato su Drive.' : fatti + ' PDF della Biblioteca copiati su Drive.');
        return lista.length - fatti;
    }
    function copiaTutti() { return corsa || (corsa = giro().finally(() => { corsa = null; })); }
    return { copiaTutti, daCopiare };
})();
