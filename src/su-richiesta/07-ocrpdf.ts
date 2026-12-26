// 07-ocrpdf.ts — 03/12 (B3): OCR dei PDF scansionati per trovarne l'indice (chunk ocr-pdf.js, caricato solo se serve).
// Tesseract.js 5.1.1 (italiano + inglese) gira nel browser: le pagine non escono dal dispositivo.
// R6 U-043 (07/12, approvato dall'utente): libreria, worker, motore wasm e lingue sono serviti dall'app (public/lib/tesseract-5.1.1,
// 12,7 MB scaricati solo al primo OCR): niente più jsDelivr, l'OCR funziona anche offline e TUTTI i file sono quelli del repository
// (integrità npm in LEGGIMI.md). La libreria (che gira nella pagina) e il worker restano controllati con SHA-384 prima di girare.
// Si leggono solo le pagine che servono: le prime (fino a 15) e, se lì l'indice non c'è, le ultime (fino a 10) dal fondo;
// la lettura si ferma 4 pagine dopo la fine dell'indice (bastano per stimare lo scarto tra pagina stampata e del PDF).

declare const Tesseract: { createWorker(lingue: string, oem?: number, opz?: Record<string, unknown>): Promise<{ recognize(img: unknown): Promise<{ data: { text: string; confidence: number } }>; terminate(): Promise<unknown> }> };

const OcrPdf = (() => {
  const BASE = 'lib/tesseract-5.1.1/', LINGUE = 'ita+eng';
  // indirizzi assoluti: il worker parte da un blob:, dove un percorso relativo non avrebbe base
  const url = (f: string) => new URL(BASE + f, document.baseURI).href;
  const LIB_SRI = 'sha384-GJqSu7vueQ9qN0E9yLPb3Wtpd7OrgK8KmYzC8T1IysG1bcvxvIO4qtYR/D3A991F';
  const WORKER_SRI = 'sha384-zxn+VqofFzXpH99dUb3fa4ywoSBQJPy6/6oEaJHPlblZXr53a0g1Jl6720vgSzB7';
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
      const s = document.createElement('script'); s.src = url('tesseract.min.js'); s.integrity = LIB_SRI; s.crossOrigin = 'anonymous';
      s.onload = () => ok();
      s.onerror = () => { lib = null; s.remove(); ko(new Error('motore OCR non caricato: serve la connessione la prima volta, oppure il file non è quello atteso')); };
      document.head.appendChild(s);
    }));
  }

  /** Worker scaricato, controllato (SHA-384) e avviato da un indirizzo blob: così gira proprio il file verificato. */
  async function workerVerificato(): Promise<string> {
    const r = await fetch(url('worker.min.js'), { credentials: 'omit' });
    if (!r.ok) throw new Error('motore OCR non scaricato (' + r.status + ')');
    const byte = await r.arrayBuffer(), d = new Uint8Array(await crypto.subtle.digest('SHA-384', byte));
    let bin = ''; for (const x of d) bin += String.fromCharCode(x);
    if ('sha384-' + btoa(bin) !== WORKER_SRI) throw new Error('motore OCR rifiutato: il file scaricato non supera il controllo di integrità');
    return URL.createObjectURL(new Blob([byte], { type: 'text/javascript' }));
  }

  /** C (17/12): una foto vale come testo solo con confidenza media ≥ 45 (Tesseract, 0–100). Misurato: testo vero IT/EN, anche sfocato,
   *  ruotato o in corsivo, 52–95; scarabocchi 29–35. Regola del motore, uguale per ogni lingua e materia: niente testo sporco. */
  const FOTO_MIN = 45;
  type Doc = { numPages: number; getPage(n: number): Promise<any> };
  async function conMotore<T>(fn: (leggi: (pdf: Doc, n: number) => Promise<string>, foto: (img: Blob) => Promise<string>) => Promise<T>): Promise<T> {
    await carica();
    const wp = await workerVerificato();
    // createWorker ingoia i suoi errori e non si chiude mai: un file che manca lo dice solo `errorHandler` (26/12: prima 2 minuti d'attesa, sempre, nell'app dentro Claude, che non ha le lingue); per il resto si rinuncia dopo 2 minuti
    let w: Awaited<ReturnType<typeof Tesseract.createWorker>>;
    let ko = (): void => undefined; const fermo = new Promise<never>((_, no) => { ko = () => no(new Error('motore OCR non avviato')); setTimeout(ko, 120000); }); fermo.catch(() => undefined);
    try { w = await Promise.race([Tesseract.createWorker(LINGUE, 1, { workerPath: wp, workerBlobURL: false, corePath: url('core'), langPath: url('lang'), errorHandler: ko }), fermo]); }
    finally { URL.revokeObjectURL(wp); }
    try {
      return await fn(async (pdf, n) => {
        const p = await pdf.getPage(n), v0 = p.getViewport({ scale: 1 }), v = p.getViewport({ scale: Math.min(3, 1800 / v0.width) });
        const c = document.createElement('canvas'); c.width = Math.round(v.width); c.height = Math.round(v.height);
        const cx = c.getContext('2d')!; cx.fillStyle = '#fff'; cx.fillRect(0, 0, c.width, c.height);
        await p.render({ canvasContext: cx, viewport: v }).promise;
        try { return (await w.recognize(c)).data.text || ''; } finally { c.width = c.height = 0; if (typeof p.cleanup === 'function') p.cleanup(); }
      }, async img => { const d = (await w.recognize(img)).data; return d.confidence >= FOTO_MIN ? d.text || '' : ''; });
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

  /** 156: testo di foto (programma d'esame fotografato), un solo motore per tutte; lettore unico LettoreFile. */
  const foto = (img: Blob[]) => conMotore(async (_l, f) => { const t: string[] = []; for (const x of img) t.push(await f(x)); return t; });

  return { indice, leggiIndice, pagina, con, foto, LINGUE };
})();
