// 07-pdfpezzi.ts — 16/12: PDF vero in Claude oltre i 10 MB del connettore Drive (chunk pdf-pezzi.js).
// PWA: dopo il testo, taglia il PDF in pezzi ≤ 9 MB con pdf-lib e li carica nella cartella «Pezzi» di Drive, una volta per versione,
// in sottofondo e anche in 4G (scelta dell'utente); riprende dall'ultimo pezzo salvato. Artefatto: il lettore mostra subito il testo
// salvato, scarica da sé il pezzo della pagina aperta (e il successivo vicino alla fine) e ridisegna la pagina come PDF vero.
// I pezzi stanno nella cache dei PDF (6 nell'artefatto, il meno usato esce): installazione e disinstallazione senza pulsanti.
const PdfPezzi = (() => {
  const FORMATO = 'imc-pezzi-1', opz = { lim: 9e6 };
  type F = { id: string; modificato: string };
  type Pezzo = { da: number; a: number; id: string; byte: number };
  type Indice = { formato: string; id: string; modificato: string; pagine: number; pezzi: Pezzo[]; completo: boolean };
  const pre = (f: F) => 'pezzi-' + f.id + '-' + sha256Hex(f.modificato).slice(0, 8);
  const nomeI = (f: F) => pre(f) + '.json', nomeP = (f: F, n: number) => pre(f) + '.p' + n + '.pdf';
  let lib: Promise<any> | null = null;
  const pdfLib = (): Promise<any> => lib || (lib = new Promise((ok, ko) => {
    const W = window as any; if (W.PDFLib) return ok(W.PDFLib);
    const s = document.createElement('script'); s.src = 'lib/pdf-lib-1.17.1/pdf-lib.min.js';
    s.onload = () => W.PDFLib ? ok(W.PDFLib) : ko(Error('pdf-lib non disponibile')); s.onerror = () => { lib = null; ko(Error('pdf-lib non caricato')); };
    document.head.appendChild(s);
  }));
  /** Indice dei pezzi di questa versione su Drive (null se manca o è di un'altra versione) e id del suo file. */
  async function leggi(f: F): Promise<{ i: Indice | null; file?: string }> {
    const x = (await Drive.cerca(pre(f))).find(y => y.name === nomeI(f));
    if (!x) return { i: null };
    try { const i = JSON.parse(await Drive.scaricaTesto(x.id)) as Indice; return { i: i.formato === FORMATO && i.id === f.id && i.modificato === f.modificato && Array.isArray(i.pezzi) ? i : null, file: x.id }; }
    catch (_) { return { i: null, file: x.id }; }
  }
  /** PWA: pezzi ≤ opz.lim su Drive. Dopo 3 tentativi non finiti (per esempio memoria del telefono esaurita) smette per quella versione. */
  async function prepara(f: F, b: Blob, nome = ''): Promise<void> {
    if (IN_ARTEFATTO || !Drive.collegato || b.size <= opz.lim) return;
    const k = 'imc-pezzi:' + f.id + '@' + f.modificato, prove = +(localStorage.getItem(k) || 0);
    if (prove >= 3) return;
    try {
      let { i, file } = await leggi(f);
      if (i && i.completo) return;
      localStorage.setItem(k, String(prove + 1));
      const L = await pdfLib(), src = await L.PDFDocument.load(await b.arrayBuffer(), { ignoreEncryption: true, updateMetadata: false });
      const N: number = src.getPageCount(), cart = await Drive.sottocartella('Pezzi');
      if (!i || i.pagine !== N) i = { formato: FORMATO, id: f.id, modificato: f.modificato, pagine: N, pezzi: [], completo: false };
      let da = i.pezzi.length ? i.pezzi[i.pezzi.length - 1].a + 1 : 1, per = Math.max(1, Math.floor(opz.lim / (b.size / N) * 0.9));
      while (da <= N) {
        const a = Math.min(N, da + per - 1), d = await L.PDFDocument.create();
        for (const pg of await d.copyPages(src, Array.from({ length: a - da + 1 }, (_, j) => da - 1 + j))) d.addPage(pg);
        const by: Uint8Array = await d.save();
        if (by.length > opz.lim && a > da) { per = Math.max(1, Math.floor((a - da + 1) / 2)); continue; }   // pagine pesanti: metà pagine e si riprova
        // una pagina sola oltre i 10 MB del connettore non si carica: per lei resta il testo
        const id = by.length > opz.lim / 0.9 ? '' : await Drive.carica(nomeP(f, i.pezzi.length + 1), cart, new Blob([by as unknown as BlobPart], { type: 'application/pdf' }), 'application/pdf');
        i.pezzi.push({ da, a, id, byte: by.length }); i.completo = a >= N;
        file = await Drive.carica(nomeI(f), cart, JSON.stringify(i), 'application/json', file);   // avanzamento dopo ogni pezzo: si riprende da qui
        da = a + 1;
      }
      localStorage.removeItem(k);
      if (nome) avviso('PDF di «' + nome + '» pronto anche in Claude, con figure e formule.');
    } catch (e) { console.warn('[PdfPezzi] pezzi non preparati', e); }
  }
  // ---------- artefatto ----------
  const indici = new Map<string, Promise<{ f: F; i: Indice } | null>>(), aperti = new Map<string, Promise<any>>();
  async function versione(p: PdfLibro): Promise<F | null> {
    const id = p.id && !p.id.startsWith('locale-') ? p.id : p.drive; if (!id) return null;
    const mod = p.driveModificato || await Drive.api('files/' + id, { query: { fields: 'modifiedTime' } }).then((m: { modifiedTime?: string }) => m.modifiedTime, () => undefined);
    return mod ? { id, modificato: mod } : null;
  }
  function apri(f: F, z: Pezzo): Promise<any> {
    let d = aperti.get(z.id);
    if (!d) {
      d = PdfCache.prendi(z.id, undefined, f.modificato).then(x => TestoPdf.apri(x));
      d.catch(() => aperti.delete(z.id)); aperti.set(z.id, d);
      for (const [k, v] of aperti) if (aperti.size > 2) { aperti.delete(k); void v.then(x => TestoPdf.chiudi(x), () => undefined); }   // in memoria al massimo 2 pezzi aperti
    } else { aperti.delete(z.id); aperti.set(z.id, d); }
    return d;
  }
  /** Artefatto: pagina n (del file) dal suo pezzo, aperto con pdf.js; null se i pezzi non ci sono o non arrivano (il lettore resta sul testo). */
  async function pagina(p: PdfLibro, n: number): Promise<{ doc: any; n: number } | null> {
    const k = p.drive || p.id || p.nome;
    if (!indici.has(k)) indici.set(k, versione(p).then(async f => { const r = f && await leggi(f); return f && r && r.i ? { f, i: r.i } : null; }).catch(() => null));
    const x = await indici.get(k); if (!x) return null;
    const ps = x.i.pezzi, j = ps.findIndex(z => z.da <= n && n <= z.a), z = ps[j];
    if (!z || !z.id) return null;
    const dopo = ps[j + 1]; if (dopo && dopo.id && n >= z.a - 2) void PdfCache.prendi(dopo.id, undefined, x.f.modificato).catch(() => undefined);   // il pezzo dopo, in anticipo
    try { return { doc: await apri(x.f, z), n: n - z.da + 1 }; } catch (e) { console.warn('[PdfPezzi] pezzo non arrivato', e); return null; }
  }
  function chiudi(): void { for (const v of aperti.values()) void v.then(x => TestoPdf.chiudi(x), () => undefined); aperti.clear(); }
  return { prepara, pagina, chiudi, opz };
})();
