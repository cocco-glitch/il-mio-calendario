// 07-pdfpezzi.ts — 16/12: PDF vero in Claude oltre i 10 MB del connettore Drive (chunk pdf-pezzi.js).
// PWA: dopo il testo, divide il file in blocchi di byte grezzi ≤ 9 MB (Blob.slice: nessuna lettura del PDF, vale per qualsiasi PDF,
// anche quelli che pdf-lib rifiutava come «Fasano bio») e li carica nella cartella «Pezzi» di Drive, una volta per versione, in
// sottofondo e anche in 4G (scelta dell'utente); riprende dall'ultimo blocco salvato. Artefatto: pdf.js apre il PDF intero a intervalli
// (PDFDataRangeTransport) e chiede solo i blocchi che coprono le pagine aperte; i blocchi stanno nella cache dei PDF (6 nell'artefatto,
// il meno usato esce): installazione e disinstallazione senza pulsanti. Scheletro: per aprire il documento pdf.js legge l'oggetto di ogni
// pagina fino all'ultima, sparsi nel file; la PWA ne registra i pezzi da 4 KB e li salva in un file solo, così in Claude l'apertura
// non scarica tutti i blocchi (225 MB per «Fasano bio»).
const PdfPezzi = (() => {
  const FORMATO = 'imc-blocchi-1', opz = { lim: 9e6 };
  type F = { id: string; modificato: string };
  type Indice = { formato: string; id: string; modificato: string; byte: number; blocco: number; blocchi: string[]; completo: boolean; pagine?: number;
    scheletro?: { id: string; tratti: [number, number][] } };   // tratti: [primo pezzo da 4 KB, quanti]
  const K = 4096;
  /** PDF letto a intervalli da pdf.js: `chiedi(da, a)` dà i byte richiesti (Blob locale nella PWA, scheletro e blocchi in Claude). */
  async function intervalli(byte: number, chiedi: (da: number, a: number) => Promise<Uint8Array>, ko = (_: unknown) => { /* niente */ }, passo = K) {
    const t = new (await caricaPdfJs()).PDFDataRangeTransport(byte, null);
    t.requestDataRange = (da: number, a: number) => void chiedi(da, Math.min(a, byte)).then(x => t.onDataRange(da, x), ko);
    return TestoPdf.apri(new Uint8Array(0), { data: undefined, range: t, length: byte, rangeChunkSize: passo, disableAutoFetch: true, disableStream: true });
  }
  /** N35 (24/12): apre un PDF del dispositivo leggendo solo i pezzi che servono, mai il file intero, e lo chiude. Un pezzo illeggibile è un errore, non un'attesa senza fine. */
  async function con<T>(b: FilePdf, fn: (doc: any) => Promise<T>): Promise<T> {
    let no = (_: unknown): void => undefined; const guasto = new Promise<never>((_, x) => { no = x; }); guasto.catch(() => undefined);
    const d = apri(b, no);
    try { return await Promise.race([d.then(fn), guasto]); } finally { void d.then(x => TestoPdf.chiudi(x), () => undefined); }
  }
  /** N54: documento letto a intervalli. Un pezzo che non arriva chiude il documento: pdf.js aspetterebbe quei byte per sempre, chi legge deve avere un errore. */
  function apri(b: FilePdf, ko = (_: unknown) => { /* niente */ }): Promise<any> {
    let no = (_: unknown): void => undefined; const guasto = new Promise<never>((_, x) => { no = x; }); guasto.catch(() => undefined);
    const d = intervalli(b.size, async (da, a) => new Uint8Array(await b.slice(da, a).arrayBuffer()), e => { ko(e); no(e); void d.then(x => TestoPdf.chiudi(x), () => undefined); }, 65536);
    return Promise.race([d.then(x => TestoPdf.vigila(x, guasto)), guasto]);
  }
  /** N40 (24/12): testo di tutte le pagine leggendo il PDF a intervalli; resta nella cache di TestoPdf. */
  async function testo(b: FilePdf, chiave: string): Promise<string[]> {
    const gia = await TestoPdf.daCache(chiave, 'eol'); if (gia) return gia;
    const v = await con(b, async doc => { const v: string[] = []; for (let n = 1; n <= doc.numPages; n++) v.push(await TestoPdf.pagina(doc, n, 'eol')); return v; });
    await TestoPdf.inCache(chiave, 'eol', v); return v;
  }
  const pre = (f: F) => 'pezzi-' + f.id + '-' + sha256Hex(f.modificato).slice(0, 8);
  const nomeI = (f: F) => pre(f) + '.json', nomeB = (f: F, n: number) => pre(f) + '.b' + n;
  const motivo = (e: unknown) => String((e as Error)?.message || e).slice(0, 120);
  /** Indice dei blocchi di questa versione su Drive (null se manca o è di un formato vecchio) e id del suo file. */
  async function leggi(f: F): Promise<{ i: Indice | null; file?: string }> {
    // La ricerca per prefisso viene troncata a 40 risultati sui libri grandi.
    const x = (await Drive.cerca(nomeI(f))).find(y => y.name === nomeI(f));
    if (!x) return { i: null };
    // Se Drive non risponde non sovrascrivere l'indice con una nuova preparazione.
    const i = JSON.parse(await Drive.scaricaTesto(x.id)) as Indice;
    if (i.formato !== FORMATO) return { i: null, file: x.id };   // pezzi del vecchio formato (pdf-lib): si rifanno a blocchi
    if (i.id !== f.id || i.modificato !== f.modificato || !Array.isArray(i.blocchi) || !(i.blocco > 0)) throw Error('Indice PDF non valido per questa versione');
    return { i, file: x.id };
  }
  const fetta = async (b: FilePdf, da: number, a: number): Promise<Blob> => b instanceof PdfAPezzi ? b.slice(da, a).blob() : b.slice(da, a);
  const lavori = new Map<string, Promise<void>>();
  /** `chiesta` (24/12, N36): l'ha chiesta l'utente con «Prepara per Claude»: un guasto arriva a chi chiama. Prima finiva solo nel Registro e il libro risultava pronto senza figure. */
  function prepara(f: F, b: FilePdf, nome = '', riprova = false, chiesta = false): Promise<void> {
    const k = pre(f), pendente = lavori.get(k);
    if (pendente) return chiesta ? pendente.then(() => prepara(f, b, nome, riprova, true)) : pendente;
    const lavoro = taglia(f, b, nome, riprova, chiesta).finally(() => lavori.delete(k));
    lavori.set(k, lavoro);
    return lavoro;
  }
  /** I blocchi di questa versione sono tutti su Drive? */
  const completi = async (f: F, byte: number) => { const { i } = await leggi(f); return !!i?.completo && i.byte === byte; };
  async function taglia(f: F, b: FilePdf, nome: string, riprova: boolean, chiesta: boolean): Promise<void> {
    if (chiesta && !Drive.collegato) throw Error('NOLOGIN');
    if (IN_ARTEFATTO || !Drive.collegato || b.size <= opz.lim) return;
    const D = Drive.per();
    const k = 'imc-pezzi:' + f.id + '@' + f.modificato, prove = +(localStorage.getItem(k) || 0);
    if (prove >= 3 && !riprova) { if (chiesta) throw Error('già provato 3 volte'); return; }
    try {
      let { i, file } = await leggi(f);
      if (i?.completo && i.byte === b.size) return;
      if (nome) avviso('Preparo «' + nome + '» per Claude. Tieni aperta l’app fino alla conferma.');
      localStorage.setItem(k, String(prove + 1));
      const cart = await D.sottocartella('Pezzi');
      if (!i || i.byte !== b.size || i.blocco !== opz.lim) i = { formato: FORMATO, id: f.id, modificato: f.modificato, byte: b.size, blocco: opz.lim, blocchi: [], completo: false };
      for (let j = i.blocchi.length; j * i.blocco < b.size; j++) {
        i.blocchi.push(await D.carica(nomeB(f, j + 1), cart, await fetta(b, j * i.blocco, (j + 1) * i.blocco), 'application/octet-stream'));
        i.completo = (j + 1) * i.blocco >= b.size;
        file = await D.carica(nomeI(f), cart, JSON.stringify(i), 'application/json', file);   // avanzamento dopo ogni blocco: si riprende da qui
        localStorage.setItem(k, '0');
      }
      if (!i.scheletro) {
        const sc = await scheletro(b).catch(e => { console.warn('[PdfPezzi] scheletro non calcolato', e); return null; });
        if (sc) {
          i.pagine = sc.pagine;
          i.scheletro = { id: await D.carica(pre(f) + '.s', cart, new Blob(await Promise.all(sc.tratti.map(([c, n]) => fetta(b, c * K, (c + n) * K)))), 'application/octet-stream'), tratti: sc.tratti };
          file = await D.carica(nomeI(f), cart, JSON.stringify(i), 'application/json', file);
        }
      }
      localStorage.removeItem(k);
      if (nome) avviso('PDF di «' + nome + '» pronto anche in Claude, con figure e formule.');
    } catch (e) {
      Registro.errore('pdf-pezzi', e, 'avviso', ['blocchi per Claude non preparati: ' + (nome || f.id)]);
      if (chiesta) throw e;
      if (nome) avviso('Preparazione per Claude interrotta (' + motivo(e) + '). Nella PWA apri «' + nome + '» in Biblioteca e tocca «Prepara per Claude».', 9000);
    }
  }
  /** Pezzi da 4 KB che pdf.js legge per aprire il documento e le pagine prima e ultima (dal Blob locale, senza caricarlo tutto). */
  async function scheletro(b: FilePdf): Promise<{ pagine: number; tratti: [number, number][] }> {
    const usati = new Set<number>();
    const doc = await intervalli(b.size, async (da, a) => {
      for (let c = Math.floor(da / K); c * K < a; c++) usati.add(c);
      return new Uint8Array(await b.slice(da, a).arrayBuffer());
    });
    const pagine: number = doc.numPages;
    try { for (const n of [1, pagine]) await doc.getPage(n).catch(() => undefined); } finally { await TestoPdf.chiudi(doc); }   // una pagina rotta non ferma lo scheletro
    const tratti: [number, number][] = [];
    let tot = 0;
    for (const c of [...usati].sort((x, y) => x - y)) {
      if ((tot += K) > opz.lim) break;   // file rotti: pdf.js rilegge tutto; oltre 9 MB lo scheletro si ferma e il resto viene dai blocchi
      const u = tratti[tratti.length - 1];
      if (u && u[0] + u[1] === c) u[1]++; else tratti.push([c, 1]);
    }
    return { pagine, tratti };
  }
  // ---------- artefatto ----------
  const indici = new Map<string, Promise<{ f: F; i: Indice } | null>>(), docs = new Map<string, ReturnType<typeof remoto>>();
  async function versione(p: PdfLibro): Promise<F | null> {
    const id = p.id && !p.id.startsWith('locale-') ? p.id : p.drive; if (!id) return null;
    const mod = await Drive.api('files/' + id, { query: { fields: 'modifiedTime' } }).then(m => m.modifiedTime, () => undefined) || p.driveModificato;
    return mod ? { id, modificato: mod } : null;
  }
  async function indice(p: PdfLibro, verificata?: F) {
    const k = (p.drive || p.id || p.nome) + '@' + (p.driveModificato || '');
    if (!indici.has(k)) {
      const fonte = verificata ? Promise.resolve(verificata) : versione(p);
      indici.set(k, fonte.then(async f => {
        if (!f) return null;
        const { i } = await leggi(f);
        return i?.completo && Number.isSafeInteger(i.byte) && i.byte > 0 && i.blocchi.length === Math.ceil(i.byte / i.blocco) ? { f, i: { ...i, pagine: i.pagine || 0 } } : null;
      }).catch(() => null));
    }
    const x = await indici.get(k);
    if (!x) indici.delete(k);
    return x;
  }
  /** PDF intero aperto a intervalli: pdf.js chiede i byte che gli servono; prima lo scheletro, poi solo i blocchi che li coprono. */
  async function remoto(f: F, i: Indice) {
    const vivi = new Map<number, Promise<Uint8Array>>();   // in memoria al massimo 3 blocchi
    const blocco = (j: number): Promise<Uint8Array> => {
      let q = vivi.get(j);
      if (q) { vivi.delete(j); vivi.set(j, q); return q; }
      q = PdfCache.intero(i.blocchi[j], undefined, f.modificato);
      q.catch(() => vivi.delete(j)); vivi.set(j, q);
      for (const v of vivi.keys()) if (vivi.size > 3) vivi.delete(v);
      return q;
    };
    // pezzo da 4 KB → posizione nello scheletro
    const dove = new Map<number, number>();
    let pos = 0;
    for (const [c, n] of i.scheletro?.tratti || []) for (let x = 0; x < n; x++, pos += K) dove.set(c + x, pos);
    const sch = i.scheletro ? await PdfCache.intero(i.scheletro.id, undefined, f.modificato).catch(() => null) : null;
    // un blocco rifiutato da Drive: pdf.js aspetterebbe quei byte per sempre, quindi chi ha chiesto il documento deve saperlo
    let rotto = (_: unknown): void => undefined; const guasto = new Promise<never>((_, no) => { rotto = no; }); guasto.catch(() => undefined);
    const d = intervalli(i.byte, async (da, a) => {
      const out = new Uint8Array(a - da), c0 = Math.floor(da / K), c1 = Math.floor((a - 1) / K);
      if (sch && Array.from({ length: c1 - c0 + 1 }, (_, x) => dove.get(c0 + x)).every(v => v !== undefined && v < sch.length)) {
        for (let c = c0; c <= c1; c++) { const s0 = Math.max(da, c * K), e0 = Math.min(a, (c + 1) * K), p = dove.get(c)!; out.set(sch.subarray(p + s0 - c * K, p + e0 - c * K), s0 - da); }
        return out;
      }
      const j0 = Math.floor(da / i.blocco), j1 = Math.floor((a - 1) / i.blocco);
      const bs = await Promise.all(Array.from({ length: j1 - j0 + 1 }, (_, k) => blocco(j0 + k)));
      bs.forEach((by, k) => { const base = (j0 + k) * i.blocco, s0 = Math.max(da, base), e0 = Math.min(a, base + by.length); out.set(by.subarray(s0 - base, e0 - base), s0 - da); });
      return out;
    }, e => { console.warn('[PdfPezzi] blocco non arrivato', e); docs.delete(f.id + '@' + f.modificato); rotto(e); void d.then(x => TestoPdf.chiudi(x), () => undefined); });
    return Promise.race([d, guasto]);
  }
  async function pagina(p: PdfLibro, n: number): Promise<{ doc: any; n: number } | null> {
    const x = await indice(p); if (!x) return null;
    const k = x.f.id + '@' + x.f.modificato;
    let d = docs.get(k);
    if (!d) { d = remoto(x.f, x.i); d.catch(() => docs.delete(k)); docs.set(k, d); }
    try { const doc = await d; return n >= 1 && n <= doc.numPages ? { doc, n } : null; } catch (e) { console.warn('[PdfPezzi] PDF a blocchi non aperto', e); return null; }
  }
  function chiudi(): void {
    indici.clear();
    for (const v of docs.values()) void v.then(x => TestoPdf.chiudi(x), () => undefined);
    docs.clear();
  }
  return { apri, con, testo, prepara, completi, pagina, indice, chiudi, opz };
})();
