"use strict";
async function PdfPerAppunti() {
    const tutti = libriScelta().flatMap(l => l.pdf.filter(x => x.id).map(x => ({ l, x }))), pdf = tutti.slice(0, tutti.length > 5 ? 4 : 5);
    if (!pdf.length)
        return 'dev';
    const nome = (c) => c.l.nome + (c.l.pdf.length > 1 ? ' · ' + c.x.nome.replace(/\.pdf$/i, '') : '');
    const v = await chiedi('Cosa inserisco?', [{ testo: 'Un file dal dispositivo', valore: 'dev' }, ...pdf.map((c, i) => ({ testo: nome(c), valore: String(i) })),
        ...(tutti.length > pdf.length ? [{ testo: 'Un altro libro della Biblioteca…', valore: 'altro' }] : [])], 'PDF, slide, foto o testo dal dispositivo, oppure alcune pagine di un libro della Biblioteca.');
    let c = v == null ? null : pdf[+v];
    if (v === 'altro') {
        const l = await scegliLibro('Da quale libro?'), suoi = l ? tutti.filter(t => t.l.id === l.id) : [];
        const k = suoi.length > 1 ? await chiedi('Quale file di «' + l.nome + '»?', suoi.map((t, i) => ({ testo: t.x.nome, valore: String(i) }))) : '0';
        c = k == null ? null : suoi[+k] || null;
        if (!c)
            return null;
    }
    if (v !== 'dev' && !c)
        return null;
    if (!c)
        return 'dev';
    const r = await chiedi('Quali pagine del PDF?', [{ testo: 'Inserisci', valore: '' }], 'Numeri del PDF, non quelli stampati. Al massimo 20 pagine, es. 12-18.', '1-5');
    const m = r && r.match(/(\d+)\s*(?:[-–]\s*(\d+))?/);
    if (!m)
        return null;
    const da = Math.max(1, +m[1]), a = Math.max(da, m[2] ? +m[2] : da);
    avviso('📎 Prendo «' + c.l.nome + '» dalla Biblioteca…', 20000);
    const b = await pdfOTesto(Biblioteca.file(c.x.id).then(r => r.blob), c.x), titolo = c.l.nome + ' p. ' + da + (a > da ? '-' + a : ''), max = Math.min(20, a - da + 1);
    if (Array.isArray(b)) {
        const t = (await pagineDi(b, da, da + max - 1)).map(([i, s]) => '[p. ' + i + '] ' + s).join('\n');
        if (!t)
            throw new Error('il libro ha ' + b.length + ' pagine');
        return { f: new File([t], titolo + '.txt', { type: 'text/plain' }), da, max, pagine: b };
    }
    return { f: new File([b], titolo + '.pdf', { type: 'application/pdf' }), da, max };
}
