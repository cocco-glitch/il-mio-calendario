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

async function appuntiDaDrive(voci, percorso = '', conflitti = [0], D = Drive.per()) {
    let n = 0;
    for (const v of voci) {
        if (v.mimeType === 'application/vnd.google-apps.folder') {
            n += await appuntiDaDrive(await D.elencaCompleti(v.id), percorso + ' ' + v.name, conflitti, D);
            continue;
        }
        if (!/\.(md|markdown|txt)$/i.test(v.name))
            continue;
        let testo = (await D.scaricaTesto(v.id)).replace(/^\uFEFF/, '').replace(/\r/g, '');
        let titolo = v.name.replace(/\.(md|markdown|txt)$/i, '');
        const t1 = /^#\s+(.+)\n+/.exec(testo);
        if (t1) {
            titolo = t1[1].trim();
            testo = testo.slice(t1[0].length);
        }
        let a = Appunti.tutti().find(x => x.fonte && x.fonte.id === v.id) || Appunti.nuovo({ fonte: { id: v.id } });
        if (a.testo === testo && a.titolo === titolo)
            continue;
        const f = a.fonte, mio = a.testo.trim() !== '' && (f.h ? f.h !== Appunti.firma(a.titolo, a.testo) : !!f.agg && a.updatedAt > daYmd(f.agg).getTime() + 864e5);
        if (mio) {
            const c = Appunti.nuovo({ titolo: a.titolo + ' (modifiche nell’app, ' + dataBreve(new Date()) + ')', testo: a.testo, riassunto: a.riassunto, sub: a.sub, micro: a.micro, subMano: a.subMano });
            Stato.salva(c);
            Appunti.sincronizzaCarte(c);
            conflitti[0]++;
        }
        a = { ...a, titolo, testo, fonte: { id: v.id, agg: ymd(new Date()), h: Appunti.firma(titolo, testo) } };
        const col = Carte.collega(titolo, percorso).sub ? Carte.collega(titolo, percorso) : Carte.collega(v.name.replace(/\.(md|markdown|txt)$/i, ''), percorso);
        if (col.sub) {
            a.sub = col.sub;
            a.micro = col.micro;
        }
        Stato.salva(a);
        Appunti.sincronizzaCarte(a);
        n++;
    }
    return n;
}
