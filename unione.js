"use strict";
const Riepilogo = (() => {
    const senzaData = (r) => JSON.stringify({ ...r, updatedAt: 0, acc: 0 });
    function conta(recs, modo = 'unisci') {
        const c = { nuovi: 0, aggiornati: 0, presenti: 0, saltati: 0 }, visti = new Set(), limite = Date.now() + 86400000;
        for (const x of recs) {
            const e = x && typeof x === 'object' ? riparaRec({ ...x }, limite) : null;
            if (!e || visti.has(e.id))
                continue;
            visti.add(e.id);
            const m = Stato.rec.get(e.id);
            if (!m) {
                if (!e.deleted)
                    c.nuovi++;
                continue;
            }
            const ue = e.updatedAt || 0, um = m.updatedAt || 0;
            const u = modo === 'unisci' && e.type === 'memoria' && m.type === 'memoria' && typeof UnioneMem !== 'undefined' ? UnioneMem.unisci(m, e) : null;
            if (senzaData(e) === senzaData(m))
                c.presenti++;
            else if (u && senzaData(u) !== senzaData(m))
                c.aggiornati++;
            else if (modo === 'ripristina' || (modo === 'mancanti' ? !!m.deleted && !e.deleted : ue > um))
                c.aggiornati++;
            else if (modo === 'unisci' && um > ue)
                c.saltati++;
            else
                c.presenti++;
        }
        return c;
    }
    function frase(c) {
        return c.nuovi + (c.nuovi === 1 ? ' nuovo' : ' nuovi') + ' · ' + c.aggiornati + (c.aggiornati === 1 ? ' aggiornato' : ' aggiornati') + ' · '
            + c.presenti + ' già presenti' + (c.saltati ? ' · ' + c.saltati + (c.saltati === 1 ? ' saltato perché modificato' : ' saltati perché modificati') + ' qui dopo' : '');
    }
    function unisci(recs, chi) {
        const c = conta(recs), n = Stato.unisci(recs);
        if (c.nuovi + c.aggiornati)
            avviso(chi + ': ' + frase(c) + '.', 8000);
        return n;
    }
    return { conta, frase, unisci };
})();
