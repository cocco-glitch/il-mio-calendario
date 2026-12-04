"use strict";
const OcrPdf = (() => {
    const LIB = 'https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js', LINGUE = 'ita+eng';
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
            s.src = LIB;
            s.onload = () => ok();
            s.onerror = () => { lib = null; s.remove(); ko(new Error('serve la connessione per l’OCR (la prima volta)')); };
            document.head.appendChild(s);
        }));
    }
    async function conMotore(fn) {
        await carica();
        const w = await Promise.race([Tesseract.createWorker(LINGUE, 1), new Promise((_, ko) => setTimeout(() => ko(new Error('motore OCR non avviato')), 120000))]);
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
            });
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
    return { indice, leggiIndice, pagina, con, LINGUE };
})();
