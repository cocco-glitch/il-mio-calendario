"use strict";
const IndiceSegnalibri = (() => {
    async function pagina(pdf, dest) {
        try {
            const d = typeof dest === 'string' ? await pdf.getDestination(dest) : dest, r = Array.isArray(d) ? d[0] : null;
            return r == null ? null : typeof r === 'number' ? r + 1 : (await pdf.getPageIndex(r)) + 1;
        }
        catch (_) {
            return null;
        }
    }
    async function leggi(pdf, mappa) {
        let alb = null;
        try {
            alb = await pdf.getOutline();
        }
        catch (_) {
            return [];
        }
        if (!alb || !alb.length)
            return [];
        const livelli = alb.some(n => n.items && n.items.length), out = [], m = mappa && mappa.tratti.length ? mappa : null;
        const visita = async (n, d) => {
            const figli = d < 3 ? n.items || [] : [];
            if (figli.length) {
                for (const f of figli)
                    await visita(f, d + 1);
                return;
            }
            const t = String(n.title || '').replace(/\s+/g, ' ').trim();
            if ((d === 1 && livelli) || !t || out.length >= 800)
                return;
            const p = await pagina(pdf, n.dest), s = p == null ? null : m ? MappaPagine.aStampata(m, p) : p;
            if (s != null)
                out.push({ capitolo: t, pagina: s });
        };
        for (const n of alb)
            await visita(n, 1);
        const k = (v) => v.capitolo.toLowerCase(), volte = new Map();
        out.forEach(v => volte.set(k(v), (volte.get(k(v)) || 0) + 1));
        const num = (v) => /^\d{1,3}(\.\d{1,3})*\.?\s/.test(v.capitolo), r = out.filter(v => volte.get(k(v)) < 3);
        return r.filter(num).length * 2 > r.length ? r.filter(num) : r;
    }
    const paginePdf = (N) => ({ fonte: 'auto-etichette', tratti: [{ pdfDa: 1, pdfA: N, stampDa: 1 }], affidabilita: 'esatta' });
    return { leggi, paginePdf };
})();
