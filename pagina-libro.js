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
        return paginaAPezzi(sg.f, n - sg.base);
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
    function margini(es, W) {
        const per = new Map(), ini = [];
        for (const e of es) {
            const y = Math.round(e.transform[5] / 3);
            per.set(y, [...(per.get(y) || []), e]);
        }
        for (const r of per.values()) {
            let z = -1e9;
            for (const e of r.sort((p, q) => p.transform[4] - q.transform[4])) {
                const x = e.transform[4];
                if (x - z > (e.height || 8))
                    ini.push(x);
                z = Math.max(z, x + (e.width || 0));
            }
        }
        const fr = ini.map(x => [x, ini.filter(v => Math.abs(v - x) <= 3).length]).sort((p, q) => q[1] - p[1]), bs = [];
        for (const [x, n] of fr)
            if (n >= Math.max(4, .2 * ini.length) && bs.every(b => Math.abs(b - x) > .2 * W))
                bs.push(x);
        return bs.sort((p, q) => p - q);
    }
    async function righe(pg, colonne = false) {
        const { width: W, height: H } = pg.getViewport({ scale: 1 }), m = new Map();
        const es = (await TestoPdf.contenuto(pg)).filter(it => it.str && it.transform), bs = colonne ? margini(es.filter(e => e.str.trim()), W) : [];
        let u = { y: NaN, c: 0, z: 0 };
        for (const it of es) {
            const y = Math.round(it.transform[5] / 3) * 3, x = it.transform[4], h = it.height || 8;
            let c = 0;
            if (bs.length > 1) {
                c = Math.max(0, bs.filter(b => b <= x + 3).length - 1);
                if (u.y === y && u.c < c && x - u.z < .8 * h)
                    c = u.c;
            }
            else
                while (colonne && m.has(y + '|' + c) && x - m.get(y + '|' + c).z > 2.5 * h)
                    c++;
            const ky = y + '|' + c, r = m.get(ky) || { s: '', a: 1e9, z: 0, h: 0 };
            if (!it.str.trim()) {
                if (r.s && !/\s$/.test(r.s))
                    r.s += ' ';
                continue;
            }
            r.s += (r.s && x - r.z > .2 * h && !/\s$/.test(r.s) && !/^\s/.test(it.str) ? ' ' : '') + it.str;
            r.a = Math.min(r.a, x);
            r.z = Math.max(r.z, x + (it.width || 0));
            r.h = Math.max(r.h, it.height || 0);
            m.set(ky, r);
            u = { y, c, z: r.z };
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
