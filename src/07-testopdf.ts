// 07-testopdf.ts — Motore unificato, blocco 1 (N3): UNICO punto in cui l'app apre un PDF e ne legge il testo.
// Prima 10 chiamate a pdf.js `getDocument` in 9 file, con 3 modi diversi di unire il testo e chiusure non uniformi
// (creaquiz leggeva fino a 700 pagine senza mai chiudere il documento). Qui: apertura sempre senza eval
// (CVE-2024-4367), chiusura garantita con `con()`, `page.cleanup()` dopo ogni lettura, formati del testo invariati.
//
// I formati restano quelli di prima, byte per byte, perché alcuni chiamanti calcolano un hash del testo
// (es. la `versione` di un PDF nella coda quiz): cambiarli farebbe sembrare «nuovo» un libro già lavorato.
//   'spazi' → str unite da uno spazio            (Centro, coda quiz, piani AI, pagine scelte in Creaquiz)
//   'eol'   → str + a capo dove pdf.js segna EOL (misura del master prompt, appunti da PDF, ricerca in Creaquiz)
//   'righe' → righe ricostruite dalla coordinata y (indice del programma nel wizard)
//   'struttura' → 157: righe come 'righe', senza i doppioni dei finti grassetti, parole unite se i pezzi si toccano,
//                 titoli del corpo (carattere più grande del testo della pagina) segnati «## »: per cercare nelle pagine

type ModoTestoPdf = 'spazi' | 'eol' | 'righe' | 'struttura';
interface ElementoTestoPdf { str?: string; hasEOL?: boolean; transform?: number[]; type?: string; id?: string; width?: number; }
interface PaginaTestoPdf {
  getTextContent(opzioni?: { includeMarkedContent: true }): Promise<{ items: ElementoTestoPdf[] }>;
  cleanup?: () => unknown;
}

/** N54 (24/12): un PDF grande di Drive tenuto in cache a pezzi da 4 MB. Si legge a intervalli come un Blob (`size`, `slice(da, a).arrayBuffer()`): in memoria stanno al più 3 pezzi.
 *  WebKit, 160 MB: scaricarlo intero portava la pagina a circa 1.030 MB, a pezzi a 270. */
const PEZZO_PDF = 4194304;
class PdfAPezzi {
  private vivi = new Map<number, Promise<Uint8Array>>();
  constructor(readonly size: number, private readonly pezzo: (j: number) => Promise<Uint8Array>) { /* campi */ }
  private prendi(j: number): Promise<Uint8Array> {
    const m = this.vivi, q = m.get(j) || this.pezzo(j); m.delete(j); m.set(j, q); q.catch(() => m.delete(j));
    for (const k of m.keys()) if (m.size > 3) m.delete(k);
    return q;
  }
  async byte(da: number, a: number): Promise<Uint8Array> {
    a = Math.min(a, this.size); const o = new Uint8Array(Math.max(0, a - da));
    for (let j = Math.floor(da / PEZZO_PDF); j * PEZZO_PDF < a; j++) { const b = await this.prendi(j), i = j * PEZZO_PDF, x = Math.max(da, i); o.set(b.subarray(x - i, a - i), x - da); }
    return o;
  }
  stream(): ReadableStream<Uint8Array> { let da = 0; return new ReadableStream({ pull: async x => { if (da >= this.size) x.close(); else { x.enqueue(await this.byte(da, da + PEZZO_PDF)); da += PEZZO_PDF; } } }); }
  slice(da = 0, a = this.size) { return { arrayBuffer: () => this.byte(da, a).then(x => x.buffer as ArrayBuffer), blob: () => this.byte(da, a).then(x => new Blob([x as unknown as BlobPart])) }; }
}
type FilePdf = Blob | PdfAPezzi;
/** Ciò che dà PdfCache.prendi, come file. */
const filePdf = (x: Uint8Array | PdfAPezzi): FilePdf => x instanceof PdfAPezzi ? x : new Blob([x as unknown as BlobPart]);
const TestoPdf = (() => {
  /** Righe di una pagina: un elemento va a capo quando la sua y differisce di oltre 2 punti dalla precedente. */
  function righe(items: ElementoTestoPdf[]): string[] {
    const out: string[] = []; let y: number | null = null, r = '';
    for (const it of items) {
      const yy = Math.round(it.transform ? it.transform[5] : 0);
      if (y !== null && Math.abs(yy - y) > 2) { out.push(r); r = ''; }
      r += (r && !r.endsWith(' ') ? ' ' : '') + it.str; y = yy;
    }
    if (r) out.push(r);
    return out;
  }
  /**
   * 157: righe «pulite» per cercare nelle pagine, con i titoli del corpo. Regole sulla forma di qualsiasi PDF:
   * - finto grassetto: lo stesso pezzo ristampato quasi nello stesso punto (entro 3 punti) si legge una volta;
   * - due pezzi che si toccano (spazio < 15% del carattere) sono la stessa parola («D» + «ESTINO» in maiuscoletto);
   * - titolo: riga corta (≤ 90 caratteri, con lettere, non finisce con il punto) con il carattere ≥ 1,15 volte quello del testo
   *   (mediana pesata sui caratteri della pagina), oppure che comincia con un numero di paragrafo a più livelli («10.1.8. Destino»).
   */
  function struttura(items: ElementoTestoPdf[]): string {
    const dim = (it: ElementoTestoPdf) => it.transform ? Math.hypot(it.transform[2], it.transform[3]) || Math.abs(it.transform[0]) : 0;
    const visti: ElementoTestoPdf[] = [], buoni: ElementoTestoPdf[] = [];
    for (const it of items) {
      const s = it.str || '', t = it.transform;
      if (!s.trim()) { if (s) buoni.push(it); continue; }
      if (t && visti.some(v => v.str === s && Math.abs(v.transform![4] - t[4]) < 3 && Math.abs(v.transform![5] - t[5]) < 3)) continue;
      if (t) { visti.push(it); if (visti.length > 8) visti.shift(); }
      buoni.push(it);
    }
    const pesi: [number, number][] = buoni.filter(x => (x.str || '').trim()).map(x => [dim(x), (x.str || '').trim().length]);
    pesi.sort((a, b) => a[0] - b[0]);
    const tot = pesi.reduce((a, x) => a + x[1], 0); let acc = 0, corpo = 0;
    for (const [d, n] of pesi) { acc += n; if (acc * 2 >= tot) { corpo = d; break; } }
    const out: string[] = []; let y: number | null = null, r = '', max = 0, prima: ElementoTestoPdf | null = null;
    const chiudi = () => { const x = r.replace(/\s+/g, ' ').trim(); if (x) out.push(x.length <= 90 && /\p{L}/u.test(x) && !/[.;:,]$/.test(x) && (corpo && max >= corpo * 1.15 || /^\d{1,2}(\.\d{1,2}){1,3}\.?\s+\p{Lu}/u.test(x)) ? '## ' + x : x); r = ''; max = 0; prima = null; };
    for (const it of buoni) {
      const t = it.transform, yy = Math.round(t ? t[5] : 0), s = it.str || '';
      if (y !== null && Math.abs(yy - y) > 2) chiudi();
      const p: ElementoTestoPdf | null = prima, tp = p && p.transform;
      const tocca = !!(tp && t && p!.width != null && t[4] - (tp[4] + p!.width) < 0.15 * (dim(it) || 1) && t[4] >= tp[4]);
      r += r && !tocca && !r.endsWith(' ') && !s.startsWith(' ') ? ' ' + s : s;
      if (s.trim()) { max = Math.max(max, dim(it)); prima = it; }
      y = yy;
    }
    chiudi();
    return out.join('\n');
  }
  /** Testo di una pagina nel formato richiesto (funzione pura, testata in Node). */
  function formatta(items: ElementoTestoPdf[], modo: ModoTestoPdf = 'spazi'): string {
    if (modo === 'eol') return items.map(x => (x.str || '') + (x.hasEOL ? '\n' : ' ')).join('');
    if (modo === 'righe') return righe(items).join('\n');
    if (modo === 'struttura') return struttura(items);
    return items.map(x => x.str || '').join(' ');
  }
  /** N54: un documento letto a intervalli. Chiuso perché un pezzo manca, pdf.js lascia in sospeso per sempre chi aspetta una pagina: qui ogni attesa finisce con `guasto`. */
  type PaginaVigilata = { render(o: object): { promise: Promise<unknown>; cancel(): void }; getTextContent(...a: unknown[]): Promise<unknown>; getOperatorList(...a: unknown[]): Promise<unknown> };
  function vigila<D extends { getPage(n: number): Promise<PaginaVigilata> }>(doc: D, guasto: Promise<never>): D {
    const con = <T>(p: Promise<T>): Promise<T> => Promise.race([p, guasto]), get = doc.getPage.bind(doc), viste = new WeakSet<object>();
    doc.getPage = async n => {
      const p = await con(get(n)); if (viste.has(p)) return p; viste.add(p);
      for (const k of ['getTextContent', 'getOperatorList'] as const) { const f = p[k].bind(p); p[k] = (...a) => con(f(...a)); }
      const r = p.render.bind(p); p.render = o => { const t = r(o); return { promise: con(t.promise), cancel: () => t.cancel() }; };
      return p;
    };
    return doc;
  }
  /** Apre un PDF (Blob, File, ArrayBuffer o byte) con pdf.js, sempre senza eval. `o` al posto dei byte: lettura a intervalli
   *  (PdfPezzi, 16/12: range, length…); isEvalSupported viene dopo, quindi nessuna opzione lo riaccende. */
  async function apri(dati: FilePdf | ArrayBuffer | Uint8Array, o?: object): Promise<any> {
    if (dati instanceof PdfAPezzi) return caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined').then(() => PdfPezzi.apri(dati));   // N54
    const L = await caricaPdfJs();
    const data = dati instanceof Uint8Array ? dati : new Uint8Array(dati instanceof ArrayBuffer ? dati : await dati.arrayBuffer());
    return L.getDocument({ data, ...o, isEvalSupported: false }).promise;
  }
  async function chiudi(doc: { destroy?: () => unknown } | null | undefined): Promise<void> {
    try { if (doc && typeof doc.destroy === 'function') await doc.destroy(); } catch (e) { console.warn('[TestoPdf] chiusura del PDF', e); }
  }
  /** Apre, esegue `fn` e chiude SEMPRE il documento, anche in caso di errore. */
  async function con<T>(dati: FilePdf | ArrayBuffer | Uint8Array, fn: (doc: Awaited<ReturnType<typeof apri>>) => Promise<T>): Promise<T> {
    const doc = await apri(dati);
    try { return await fn(doc); } finally { await chiudi(doc); }
  }
  /** Elementi di testo della pagina n (1…numPages); libera subito le risorse della pagina. */
  const contenuto = async (p: PaginaTestoPdf, o?: { includeMarkedContent: true }) => (await p.getTextContent(o)).items;
  async function elementi(doc: { getPage(n: number): Promise<PaginaTestoPdf> }, n: number): Promise<ElementoTestoPdf[]> {
    const p = await doc.getPage(n);
    try { return await contenuto(p); }
    finally { try { if (typeof p.cleanup === 'function') p.cleanup(); } catch (e) { console.warn('[TestoPdf] pulizia pagina ' + n, e); } }
  }
  async function pagina(doc: Parameters<typeof elementi>[0], n: number, modo: ModoTestoPdf = 'spazi', idVersione?: string): Promise<string> {
    if (!idVersione) return formatta(await elementi(doc, n), modo);
    const account = localStorage.getItem('imc-email');
    const chiave = 'pagina:' + sha256Hex(JSON.stringify([account, idVersione, n]));
    const contenuto = await daCache(chiave, modo);
    if (contenuto?.length && account === localStorage.getItem('imc-email')) return contenuto[0];
    const testo = formatta(await elementi(doc, n), modo);
    await inCache(chiave, modo, [testo], account);
    return testo;
  }
  // ---------- Blocco 2: cache locale del testo (Cache API, solo questo dispositivo, svuotata al cambio account) ----------
  const CACHE = 'imc-testo-pdf';
  const url = (chiave: string, modo: ModoTestoPdf) => location.origin + '/__testo-pdf/' + encodeURIComponent(chiave) + '/' + modo;
  async function daCache(chiave: string, modo: ModoTestoPdf): Promise<string[] | null> {
    try { const r = await (await caches.open(CACHE)).match(url(chiave, modo)); return r ? await r.json() as string[] : null; }
    catch (e) { console.warn('[TestoPdf] cache non leggibile', e); return null; }
  }
  async function inCache(chiave: string, modo: ModoTestoPdf, pagine: string[], account?: string | null): Promise<void> {
    try {
      const cache = await caches.open(CACHE);
      if (account !== undefined && account !== localStorage.getItem('imc-email')) return;
      await cache.put(url(chiave, modo), new Response(JSON.stringify(pagine), { headers: { 'content-type': 'application/json' } }));
    }
    catch (e) { console.warn('[TestoPdf] cache non scritta (spazio?)', e); }
  }
  /** Testo di TUTTE le pagine; con una chiave (id@versione o sha256 del file) la seconda volta non riapre il PDF. */
  async function tutte(dati: FilePdf | ArrayBuffer | Uint8Array | (() => Promise<FilePdf | Uint8Array>), chiave: string | null, modo: ModoTestoPdf = 'eol', avanza?: (fatte: number, tot: number) => void): Promise<string[]> {
    if (chiave) { const c = await daCache(chiave, modo); if (c) return c; }
    const pagine = await con(typeof dati === 'function' ? await dati() : dati, async doc => {
      const out: string[] = [];
      for (let n = 1; n <= doc.numPages; n++) { out.push(await pagina(doc, n, modo)); if (avanza && n % 20 === 0) avanza(n, doc.numPages); }
      return out;
    });
    if (chiave) await inCache(chiave, modo, pagine);
    return pagine;
  }
  /** 17/12: testo 'eol' (salvato su Drive) → 'spazi' esatto: ogni elemento ha dopo di sé uno spazio o un a capo, 'spazi' li unisce con uno spazio. */
  const spaziDaEol = (t: string): string => t.replace(/\n/g, ' ').slice(0, -1);
  /** 157: chiave di confronto tra il testo del PDF e una frase scritta a mano (voce di un programma, titolo, citazione).
   * Minuscole senza accenti; parole spezzate a fine riga riunite («infiam-\nmazione»); legature tipografiche ricondotte
   * a una sola «f» su entrambi i lati, perché molti PDF perdono la seconda lettera (fi, fl, ff, ffi, ffl: «inflammasoma» →
   * «infammasoma», «office» → «ofce»); tutto ciò che non è lettera o cifra diventa uno spazio. Vale per ogni lingua latina. */
  function chiave(s: string): string {
    return String(s || '').replace(/[\uFB00-\uFB04]/g, 'f').replace(/(\p{L})[-\u00AD]\s*\n\s*(\p{Ll})/gu, '$1$2').toLowerCase()
      .normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/f+[il]?/g, 'f').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  }
  return { apri, vigila, chiudi, con, elementi, contenuto, pagina, formatta, righe, struttura, chiave, tutte, daCache, inCache, CACHE, spaziDaEol };
})();
