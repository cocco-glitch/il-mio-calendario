// 07-ocrpdf.ts — 03/12 (B3): OCR dei PDF scansionati per trovarne l'indice (chunk ocr-pdf.js, caricato solo se serve).
// Tesseract.js (italiano + inglese) gira nel browser: le pagine non escono dal dispositivo. Libreria, motore wasm e lingue
// arrivano da cdn.jsdelivr.net la prima volta (≈ 9 MB, poi in cache). Dal 05/12 pdf.js invece è servito dall'app (public/lib): l'OCR resta l'unica libreria da CDN.
// Si leggono solo le pagine che servono: le prime (fino a 15) e, se lì l'indice non c'è, le ultime (fino a 10) dal fondo;
// la lettura si ferma 4 pagine dopo la fine dell'indice (bastano per stimare lo scarto tra pagina stampata e del PDF).

declare const Tesseract: { createWorker(lingue: string, oem?: number, opz?: Record<string, unknown>): Promise<{ recognize(img: unknown): Promise<{ data: { text: string } }>; terminate(): Promise<unknown> }> };

const OcrPdf = (() => {
  const LIB = 'https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js', LINGUE = 'ita+eng';
  const TESTA = 15, CODA = 10, DOPO = 4;

  /** Ordine di lettura e arresto (puro, testato): leggi(n) restituisce il testo della pagina n (1…N). */
  async function indice(N: number, leggi: (n: number) => Promise<string>, eIndice: (t: string) => boolean): Promise<{ pagine: string[]; coda: string[]; codaDa: number }> {
    const giro = async (ns: number[], metti: (t: string, n: number) => void) => {
      let visto = false, extra = 0;
      for (const n of ns) {
        const t = await leggi(n); metti(t, n);
        if (eIndice(t)) { visto = true; extra = 0; } else if (visto && ++extra >= DOPO) break;
      }
      return visto;
    };
    const pagine: string[] = [], coda: string[] = []; let codaDa = 0;
    const nt = Math.min(N, TESTA);
    if (await giro(Array.from({ length: nt }, (_, i) => i + 1), t => { pagine.push(t); }) || N <= nt) return { pagine, coda, codaDa };
    // indice in fondo: dall'ultima pagina all'indietro (dopo l'indice ci sono di solito solo colophon e pagine bianche)
    await giro(Array.from({ length: Math.min(CODA, N - nt) }, (_, i) => N - i), (t, n) => { coda.unshift(t); codaDa = n; });
    return { pagine, coda, codaDa };
  }

  let lib: Promise<void> | null = null;
  function carica(): Promise<void> {
    return lib || (lib = new Promise<void>((ok, ko) => {
      const s = document.createElement('script'); s.src = LIB;
      s.onload = () => ok();
      s.onerror = () => { lib = null; s.remove(); ko(new Error('serve la connessione per l’OCR (la prima volta)')); };
      document.head.appendChild(s);
    }));
  }

  type Doc = { numPages: number; getPage(n: number): Promise<any> };
  async function conMotore<T>(fn: (leggi: (pdf: Doc, n: number) => Promise<string>) => Promise<T>): Promise<T> {
    await carica();
    // se il motore wasm non parte (rete, CSP) createWorker non si chiude mai: dopo 2 minuti si rinuncia
    const w = await Promise.race([Tesseract.createWorker(LINGUE, 1), new Promise<never>((_, ko) => setTimeout(() => ko(new Error('motore OCR non avviato')), 120000))]);
    try {
      return await fn(async (pdf, n) => {
        const p = await pdf.getPage(n), v0 = p.getViewport({ scale: 1 }), v = p.getViewport({ scale: Math.min(3, 1800 / v0.width) });
        const c = document.createElement('canvas'); c.width = Math.round(v.width); c.height = Math.round(v.height);
        const cx = c.getContext('2d')!; cx.fillStyle = '#fff'; cx.fillRect(0, 0, c.width, c.height);
        await p.render({ canvasContext: cx, viewport: v }).promise;
        try { return (await w.recognize(c)).data.text || ''; } finally { c.width = c.height = 0; if (typeof p.cleanup === 'function') p.cleanup(); }
      });
    } finally { await w.terminate().catch(() => undefined); }
  }
  /** Testo di un PDF scansionato nelle pagine utili all'indice. pdf = documento pdf.js già aperto. */
  const leggiIndice = (pdf: Doc, ctl?: { fermo(): boolean; passo(t: string): void }) => conMotore(leggi => indice(pdf.numPages, n => {
    if (ctl && ctl.fermo()) throw new Error('Interrotto.');
    const t = 'OCR della pagina ' + n + ' per trovare l’indice…'; if (ctl) ctl.passo(t); else avviso('🔍 PDF scansionato: ' + t, 20000); return leggi(pdf, n);
  }, t => Pianificatore.righeIndice(t).filter(v => v.pagina != null).length >= 3));   // pagina d'indice: ≥ 3 voci con pagina
  /** Tappa 2: testo di una sola pagina (lettore, «Leggi con l'OCR»). */
  const pagina = (pdf: Doc, n: number) => conMotore(leggi => leggi(pdf, n));

  /** 04/12: un solo motore per più pagine (Ripara errori dell'indice). */
  const con = <T>(fn: (leggi: (pdf: Doc, n: number) => Promise<string>) => Promise<T>) => conMotore(fn);

  return { indice, leggiIndice, pagina, con, LINGUE };
})();
