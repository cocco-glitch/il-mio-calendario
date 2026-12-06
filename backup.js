"use strict";
const Backup = (() => {
    const NOMI = {
        evento: ['evento', 'eventi'], task: ['promemoria', 'promemoria'], appunto: ['appunto', 'appunti'], nota: ['nota', 'note'],
        carta: ['flashcard', 'flashcard'], mazzo: ['mazzo', 'mazzi'], esame: ['esame', 'esami'], categoria: ['categoria', 'categorie'],
    };
    function riepilogo(recs) {
        const c = new Map();
        let altri = 0;
        for (const r of recs)
            if (r && !r.deleted) {
                if (NOMI[r.type])
                    c.set(r.type, (c.get(r.type) || 0) + 1);
                else
                    altri++;
            }
        const parti = Object.keys(NOMI).filter(k => c.get(k)).map(k => c.get(k) + ' ' + NOMI[k][c.get(k) === 1 ? 0 : 1]);
        if (altri)
            parti.push(altri + (altri === 1 ? ' altro dato' : ' altri dati'));
        return parti.length ? parti.length > 1 ? parti.slice(0, -1).join(', ') + ' e ' + parti[parti.length - 1] : parti[0] : 'nessun elemento';
    }
    const immagini = (n) => n + (n === 1 ? ' immagine' : ' immagini');
    async function esporta() {
        const { recs, allegati, mancanti } = await scaricaDati('backup'), nImg = Object.keys(allegati).length;
        avviso('Backup: ' + riepilogo(recs) + (nImg || mancanti ? ' · ' + immagini(nImg) : '') + (mancanti ? ' (' + mancanti + ' non trovate su questo dispositivo)' : '') + '.', 7000);
    }
    async function importa(files) {
        const recs = [], allegati = {};
        let rotti = 0, data = '';
        for (const f of files) {
            try {
                const d = JSON.parse(await f.text()), lista = Array.isArray(d) ? d : d && Array.isArray(d.records) ? d.records : null;
                if (!lista)
                    throw new Error('nessun elenco di record');
                recs.push(...lista);
                if (d.allegati && typeof d.allegati === 'object')
                    for (const [k, v] of Object.entries(d.allegati))
                        if (typeof v === 'string')
                            allegati[k] = v;
                if (typeof d.esportatoIl === 'string' && d.esportatoIl > data)
                    data = d.esportatoIl;
            }
            catch (e) {
                rotti++;
                Registro.errore('import', e, 'avviso', ['backup non leggibile']);
            }
        }
        if (!recs.length) {
            avviso(rotti ? 'File non valido: non è un backup di Il mio calendario.' : 'Il backup è vuoto.');
            return;
        }
        const qui = Stato.esporta().filter(r => !r.deleted).length, nImg = Object.keys(allegati).length;
        const quando = data ? 'del ' + new Date(data).toLocaleDateString('it-IT', { day: 'numeric', month: 'long', year: 'numeric' }) : 'senza data';
        const scelta = await chiedi('Importare il backup?', [
            { testo: 'Unisci', valore: 'unisci' },
            { testo: 'Solo mancanti o eliminati', valore: 'mancanti' },
            { testo: 'Ripristina tutto', valore: 'ripristina', pericolo: true }
        ], 'Backup ' + quando + ': ' + riepilogo(recs) + (nImg ? ', ' + immagini(nImg) : '') + (rotti ? ' (' + rotti + ' file non leggibili)' : '') + '. Qui ora: ' + qui + ' elementi.\n\n' +
            '«Unisci»: per ogni elemento vince la versione più recente.\n«Solo mancanti o eliminati»: rimette ciò che qui non c’è più, il resto non cambia.\n' +
            '«Ripristina tutto»: riporta ogni elemento com’era nel backup, anche sopra modifiche più recenti fatte qui o su altri dispositivi. Ciò che hai creato dopo il backup resta.');
        if (scelta !== 'unisci' && scelta !== 'mancanti' && scelta !== 'ripristina')
            return;
        let img = 0;
        for (const [rif, d] of Object.entries(allegati))
            if (d.startsWith('data:') && Allegati.rifDi(d) === rif && await Allegati.metti(d))
                img++;
        const n = Stato.unisci(recs, scelta);
        applicaTema();
        avviso((scelta === 'ripristina' ? 'Ripristino completato: ' : 'Importazione completata: ') + n + (n === 1 ? ' elemento aggiornato' : ' elementi aggiornati') + (nImg ? ', ' + immagini(img) + ' su ' + nImg : '') + '.', 7000);
    }
    return { esporta, importa, riepilogo };
})();
