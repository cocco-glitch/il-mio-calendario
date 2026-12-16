"use strict";
const PaginaLibro = (() => {
    const aperti = new Map(), immagini = new Map();
    const segmento = (lib, n) => pdfDiPagina(lib, n);
    async function pagina(lib, n) {
        const sg = segmento(lib, n);
        if (!sg)
            return null;
        const id = sg.f.id || sg.f.nome;
        let d = aperti.get(id);
        if (!d)
            aperti.set(id, d = PdfCache.prendi(id, undefined, id.startsWith('locale-') ? sg.f.versione || id.slice(7) : undefined, true).then(x => TestoPdf.apri(x), () => null));
        const x = await d;
        if (x && n - sg.base <= x.numPages)
            return { doc: x, n: n - sg.base };
        return IN_ARTEFATTO ? caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined').then(() => PdfPezzi.pagina(sg.f, n - sg.base)) : null;
    }
    function immagine(lib, n, soloFigure = false, aperta) {
        const k = lib.id + '|' + n + '|' + soloFigure;
        let p = immagini.get(k);
        if (!p)
            immagini.set(k, p = (aperta ? Promise.resolve(aperta) : pagina(lib, n)).then(async (q) => {
                if (!q)
                    return null;
                await caricaChunk('mano-editor.js', () => typeof immagineLettore !== 'undefined');
                return immagineLettore(q.doc, q.n, soloFigure);
            }).catch(() => null));
        return p;
    }
    async function righe(pg, colonne = false) {
        const { width: W, height: H } = pg.getViewport({ scale: 1 }), m = new Map();
        for (const it of (await TestoPdf.contenuto(pg))) {
            if (!it.str || !it.transform)
                continue;
            const y = Math.round(it.transform[5] / 3) * 3, x = it.transform[4];
            let c = 0;
            while (colonne && m.has(y + '|' + c) && x - m.get(y + '|' + c).z > 2.5 * (it.height || 8))
                c++;
            const ky = y + '|' + c, r = m.get(ky) || { s: '', a: 1e9, z: 0, h: 0 };
            if (!it.str.trim()) {
                if (r.s && !/\s$/.test(r.s))
                    r.s += ' ';
                continue;
            }
            r.s += (r.s && it.transform[4] - r.z > .2 * (it.height || 8) && !/\s$/.test(r.s) && !/^\s/.test(it.str) ? ' ' : '') + it.str;
            r.a = Math.min(r.a, it.transform[4]);
            r.z = Math.max(r.z, it.transform[4] + (it.width || 0));
            r.h = Math.max(r.h, it.height || 0);
            m.set(ky, r);
        }
        return { W, H, ls: [...m].map(([k, r]) => ({ y: H - parseInt(k, 10), ...r })).sort((a, b) => a.y - b.y || a.a - b.a) };
    }
    async function fascia(pg, dida) {
        const { W, H, ls } = await righe(pg), k = dida.slice(0, 14).replace(/\s+/g, '');
        const c = ls.find(r => r.s.replace(/\s+/g, '').startsWith(k));
        if (!c)
            return null;
        const corpo = ls.filter(r => r !== c && r.z - r.a >= .45 * W), su = corpo.filter(r => r.y < c.y - c.h).pop(), giu = corpo.find(r => r.y > c.y + c.h);
        const f = [su ? su.y + 4 : 0, c.y - c.h - 2], g = [c.y + 4, giu ? giu.y - giu.h - 4 : H];
        const b = f[1] - f[0] >= .12 * H ? f : g[1] - g[0] >= .12 * H ? g : null;
        return b && [Math.max(0, b[0] / H), Math.min(1, b[1] / H)];
    }
    const ritaglia = (u, [a, z], [l, r] = [0, 1]) => new Promise(ok => {
        const i = new Image();
        i.onload = () => {
            const c = document.createElement('canvas'), y = Math.round(a * i.height), x = Math.round(l * i.width);
            c.width = Math.max(1, Math.round(r * i.width) - x);
            c.height = Math.max(1, Math.round(z * i.height) - y);
            c.getContext('2d').drawImage(i, -x, -y);
            ok(c.toDataURL('image/jpeg', .8));
        };
        i.onerror = () => ok(u);
        i.src = u;
    });
    function libera() {
        for (const d of aperti.values())
            void d.then(x => TestoPdf.chiudi(x));
        aperti.clear();
        immagini.clear();
    }
    return { segmento, pagina, immagine, righe, fascia, ritaglia, libera };
})();
