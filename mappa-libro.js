"use strict";
const MappaLibro = (() => {
    const misurataDi = (r) => r.misurata !== undefined ? r.misurata : r.fonte === 'auto' && r.mappa?.fonte !== 'mano' ? r.mappa : null;
    const daVecchio = (r) => !r.ancore && r.fonte !== 'mano' && r.misurata === undefined && r.mappa?.fonte === 'mano'
        ? { ...r, fonte: 'mano', misurata: null, ancore: r.mappa.tratti.map(t => ({ stampata: t.stampDa, pdf: t.pdfDa })) } : r;
    const firma = (r) => r.pdf.map(p => [p.nome, p.id || '', p.versione || '']);
    function indietro(m) {
        const t = m.tratti[0], s = t ? +t.stampDa : 0, k = Math.min(s - 1, t ? t.pdfDa - 1 : 0);
        return k > 0 ? { ...m, tratti: [{ ...t, pdfDa: t.pdfDa - k, stampDa: s - k }, ...m.tratti.slice(1)] } : m;
    }
    function applicaAncore(misurata, ancore) {
        if (!misurata || !misurata.tratti.length)
            return indietro(MappaPagine.daMano(ancore));
        let tratti = misurata.tratti.map(t => ({ ...t })).sort((a, b) => a.pdfDa - b.pdfDa);
        for (const a of [...ancore].sort((x, y) => x.pdf - y.pdf)) {
            const dentro = tratti.find(t => t.pdfDa <= a.pdf && a.pdf <= t.pdfA);
            const dopo = tratti.find(t => t.pdfDa > a.pdf);
            const fine = dentro ? dentro.pdfA : dopo ? dopo.pdfDa - 1 : MappaPagine.APERTO;
            if (dentro)
                dentro.pdfA = a.pdf - 1;
            tratti = tratti.filter(t => t.pdfA >= t.pdfDa);
            tratti.push({ pdfDa: a.pdf, pdfA: fine, stampDa: a.stampata });
            tratti.sort((x, y) => x.pdfDa - y.pdfDa);
        }
        return { fonte: 'mano', tratti, affidabilita: 'esatta' };
    }
    function mappaDi(r) {
        if (r.fonte === 'nessuna')
            return { fonte: 'nessuna', tratti: [], affidabilita: 'nessuna' };
        if (r.fonte === 'mano' && r.ancore && r.ancore.length)
            return applicaAncore(misurataDi(r), r.ancore);
        return misurataDi(r);
    }
    const numeroO = (x) => typeof x === 'string' && /^\s*\d+\s*$/.test(x) ? Number(x) : typeof x === 'string' ? x.trim() : x;
    const valida = (a) => MappaPagine.daMano([a]).tratti.length > 0;
    function conAncore(r, a) {
        r = daVecchio(r);
        const ancora = { stampata: numeroO(a.stampata), pdf: a.pdf }, misurata = misurataDi(r);
        const out = { ...r, misurata, ancore: [...(r.ancore || []).filter(x => x.pdf !== a.pdf), ancora].sort((x, y) => x.pdf - y.pdf), fonte: 'mano' };
        if (!misurata || !misurata.tratti.length)
            out.mappaPer = firma(r);
        out.mappa = mappaDi(out);
        return out;
    }
    const inizi = (m) => JSON.stringify((m ? m.tratti : []).map(t => [t.pdfDa, String(t.stampDa)]));
    function conMisura(r, m) {
        r = daVecchio(r);
        const out = { ...r, misurata: m, fonte: r.fonte || 'auto', mappaPer: firma(r) }, s = r.sospesa;
        if (s && s.misurata && s.misurata.tratti.length && inizi(s.misurata) === inizi(m)) {
            out.ancore = [...s.ancore.filter(a => !(r.ancore || []).some(x => x.pdf === a.pdf)), ...(r.ancore || [])].sort((x, y) => x.pdf - y.pdf);
            delete out.sospesa;
        }
        out.mappa = mappaDi(out);
        return out;
    }
    function sospendi(r) {
        r = daVecchio(r);
        const misurata = misurataDi(r), ancore = [...(r.sospesa?.ancore || []).filter(a => !(r.ancore || []).some(x => x.pdf === a.pdf)), ...(r.ancore || [])];
        const out = { ...r, misurata: null, mappa: null };
        delete out.ancore;
        delete out.mappaPer;
        delete out.sospesa;
        delete out.prova;
        delete out.pagineMano;
        if (ancore.length)
            out.sospesa = { misurata: misurata && misurata.tratti.length ? misurata : r.sospesa?.misurata || null, ancore: ancore.sort((x, y) => x.pdf - y.pdf) };
        return out;
    }
    function riprendi(r) {
        let out = { ...r };
        delete out.sospesa;
        for (const a of r.sospesa?.ancore || [])
            if (!(r.ancore || []).some(x => x.pdf === a.pdf))
                out = conAncore(out, a);
        return out;
    }
    const scarta = (r) => { const out = { ...r }; delete out.sospesa; return out; };
    function conFonte(r, fonte) {
        r = daVecchio(r);
        const out = { ...r, misurata: misurataDi(r), fonte };
        out.mappa = mappaDi(out);
        return out;
    }
    function dubbio(voci, i, pdf, N) {
        if (N && pdf > N)
            return 'Il PDF ha ' + N + ' pagine: p. ' + pdf + ' non c’è.';
        const s = Number(voci[i] && voci[i].pagina), fuori = voci.slice(0, i).filter(x => /^\d+$/.test(String(x.pagina)) && Number(x.pagina) + pdf - s < 1);
        return fuori.length && s > 0 ? 'Con p. ' + pdf + ', «' + fuori[0].capitolo + '»' + (fuori.length > 1 ? ' e altre ' + (fuori.length - 1) + ' voci' : '') + ' prima di «' + voci[i].capitolo + '» starebbero fuori dal PDF.' : '';
    }
    function conProva(r, risposte, quando) {
        const norma = (x) => String(x == null ? '' : x).trim().toLowerCase();
        let out = { ...r, misurata: misurataDi(r) };
        let ok = 0;
        for (const x of risposte) {
            if (norma(x.letta) === norma(x.stampata)) {
                ok++;
                continue;
            }
            if (norma(x.letta))
                out = conAncore(out, { pdf: x.pdf, stampata: x.letta });
        }
        out.prova = { quando, ok, tot: risposte.length };
        return out;
    }
    return { misurataDi, mappaDi, daVecchio, indietro, valida, conAncore, conMisura, conFonte, conProva, sospendi, riprendi, scarta, dubbio };
})();
