"use strict";
const OcrPdf = (() => {
    const BASE = 'lib/tesseract-5.1.1/', LINGUE = 'ita+eng';
    const url = (f) => new URL(BASE + f, document.baseURI).href;
    const LIB_SRI = 'sha384-GJqSu7vueQ9qN0E9yLPb3Wtpd7OrgK8KmYzC8T1IysG1bcvxvIO4qtYR/D3A991F';
    const WORKER_SRI = 'sha384-zxn+VqofFzXpH99dUb3fa4ywoSBQJPy6/6oEaJHPlblZXr53a0g1Jl6720vgSzB7';
    const TESTA = 15, CODA = 10, DOPO = 4;
    async function indice(N, leggi, eIndice) {
        const giro = async (ns, metti) => {
            let visto = false, extra = 0;
            for (const n of ns) {
                const t = await leggi(n);
                metti(t, n);
                if (eIndice(t)) {
                    visto = true;
                    extra = 0;
                }
                else if (visto && ++extra >= DOPO)
                    break;
            }
            return visto;
        };
        const pagine = [], coda = [];
        let codaDa = 0;
        const nt = Math.min(N, TESTA);
        if (await giro(Array.from({ length: nt }, (_, i) => i + 1), t => { pagine.push(t); }) || N <= nt)
            return { pagine, coda, codaDa };
        await giro(Array.from({ length: Math.min(CODA, N - nt) }, (_, i) => N - i), (t, n) => { coda.unshift(t); codaDa = n; });
        return { pagine, coda, codaDa };
    }
    let lib = null;
    function carica() {
        return lib || (lib = new Promise((ok, ko) => {
            const s = document.createElement('script');
            s.src = url('tesseract.min.js');
            s.integrity = LIB_SRI;
            s.crossOrigin = 'anonymous';
            s.onload = () => ok();
            s.onerror = () => { lib = null; s.remove(); ko(new Error('motore OCR non caricato: serve la connessione la prima volta, oppure il file non è quello atteso')); };
            document.head.appendChild(s);
        }));
    }
    async function workerVerificato() {
        const r = await fetch(url('worker.min.js'), { credentials: 'omit' });
        if (!r.ok)
            throw new Error('motore OCR non scaricato (' + r.status + ')');
        const byte = await r.arrayBuffer(), d = new Uint8Array(await crypto.subtle.digest('SHA-384', byte));
        let bin = '';
        for (const x of d)
            bin += String.fromCharCode(x);
        if ('sha384-' + btoa(bin) !== WORKER_SRI)
            throw new Error('motore OCR rifiutato: il file scaricato non supera il controllo di integrità');
        return URL.createObjectURL(new Blob([byte], { type: 'text/javascript' }));
    }
    const FOTO_MIN = 45;
    async function conMotore(fn) {
        await carica();
        const wp = await workerVerificato();
        let w;
        try {
            w = await Promise.race([Tesseract.createWorker(LINGUE, 1, { workerPath: wp, workerBlobURL: false, corePath: url('core'), langPath: url('lang') }), new Promise((_, ko) => setTimeout(() => ko(new Error('motore OCR non avviato')), 120000))]);
        }
        finally {
            URL.revokeObjectURL(wp);
        }
        try {
            return await fn(async (pdf, n) => {
                const p = await pdf.getPage(n), v0 = p.getViewport({ scale: 1 }), v = p.getViewport({ scale: Math.min(3, 1800 / v0.width) });
                const c = document.createElement('canvas');
                c.width = Math.round(v.width);
                c.height = Math.round(v.height);
                const cx = c.getContext('2d');
                cx.fillStyle = '#fff';
                cx.fillRect(0, 0, c.width, c.height);
                await p.render({ canvasContext: cx, viewport: v }).promise;
                try {
                    return (await w.recognize(c)).data.text || '';
                }
                finally {
                    c.width = c.height = 0;
                    if (typeof p.cleanup === 'function')
                        p.cleanup();
                }
            }, async (img) => { const d = (await w.recognize(img)).data; return d.confidence >= FOTO_MIN ? d.text || '' : ''; });
        }
        finally {
            await w.terminate().catch(() => undefined);
        }
    }
    const leggiIndice = (pdf, ctl) => conMotore(leggi => indice(pdf.numPages, n => {
        if (ctl && ctl.fermo())
            throw new Error('Interrotto.');
        const t = 'OCR della pagina ' + n + ' per trovare l’indice…';
        if (ctl)
            ctl.passo(t);
        else
            avviso('🔍 PDF scansionato: ' + t, 20000);
        return leggi(pdf, n);
    }, t => Pianificatore.righeIndice(t).filter(v => v.pagina != null).length >= 3));
    const pagina = (pdf, n) => conMotore(leggi => leggi(pdf, n));
    const con = (fn) => conMotore(fn);
    const foto = (img) => conMotore(async (_l, f) => { const t = []; for (const x of img)
        t.push(await f(x)); return t; });
    return { indice, leggiIndice, pagina, con, foto, LINGUE };
})();
