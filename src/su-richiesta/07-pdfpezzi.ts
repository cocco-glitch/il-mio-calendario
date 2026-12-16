// 07-pdfpezzi.ts — 16/12: PDF vero in Claude oltre i 10 MB del connettore Drive (chunk pdf-pezzi.js).
// PWA: dopo il testo, taglia il PDF in pezzi ≤ 9 MB con pdf-lib e li carica nella cartella «Pezzi» di Drive, una volta per versione,
// in sottofondo e anche in 4G (scelta dell'utente); riprende dall'ultimo pezzo salvato. Artefatto: il lettore mostra subito il testo
// salvato, scarica da sé il pezzo della pagina aperta (e il successivo vicino alla fine) e ridisegna la pagina come PDF vero.
// I pezzi stanno nella cache dei PDF (6 nell'artefatto, il meno usato esce): installazione e disinstallazione senza pulsanti.
const PdfPezzi = (() => {
  const FORMATO = 'imc-pezzi-1', opz = { lim: 9e6 };
  type F = { id: string; modificato: string };
  type Pezzo = { da: number; a: number; id: string; byte: number; parti?: string[] };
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
    // La ricerca per prefisso viene troncata a 40 risultati sui libri grandi.
    const x = (await Drive.cerca(nomeI(f))).find(y => y.name === nomeI(f));
    if (!x) return { i: null };
    // Se Drive non risponde non sovrascrivere l'indice con una nuova preparazione.
    const i = JSON.parse(await Drive.scaricaTesto(x.id)) as Indice;
    if (i.formato !== FORMATO || i.id !== f.id || i.modificato !== f.modificato || !Array.isArray(i.pezzi)) {
      throw Error('Indice PDF non valido per questa versione');
    }
    return { i, file: x.id };
  }
  const lavori = new Map<string, Promise<void>>();
  function prepara(f: F, b: Blob, nome = '', riprova = false): Promise<void> {
    const k = pre(f), pendente = lavori.get(k);
    if (pendente) return pendente;
    const lavoro = taglia(f, b, nome, riprova).finally(() => lavori.delete(k));
    lavori.set(k, lavoro);
    return lavoro;
  }
  /** Una scansione può superare il limite da sola. Conserva tutti i byte e ricomponili prima di pdf.js. */
  async function salva(f: F, cart: string, indice: number, da: number, a: number, dati: Uint8Array): Promise<Pezzo> {
    const nome = nomeP(f, indice), file = new Blob([dati as unknown as BlobPart], { type: 'application/pdf' });
    const z: Pezzo = { da, a, byte: file.size, id: '' };
    if (file.size <= opz.lim) z.id = await Drive.carica(nome, cart, file, file.type);
    else {
      z.parti = [];
      for (let i = 0; i < file.size; i += opz.lim) {
        z.parti.push(await Drive.carica(nome + '.' + i + '.bin', cart, file.slice(i, i + opz.lim), 'application/octet-stream'));
      }
    }
    return z;
  }
  async function taglia(f: F, b: Blob, nome: string, riprova: boolean): Promise<void> {
    if (IN_ARTEFATTO || !Drive.collegato || b.size <= opz.lim) return;
    const k = 'imc-pezzi:' + f.id + '@' + f.modificato, prove = +(localStorage.getItem(k) || 0);
    if (prove >= 3 && !riprova) return;
    try {
      let { i, file } = await leggi(f);
      if (i?.completo && i.pezzi.every(z => z.id || z.parti?.length)) return;
      if (nome) avviso('Preparo «' + nome + '» per Claude. Tieni aperta l’app fino alla conferma.');
      localStorage.setItem(k, String(prove + 1));
      const L = await pdfLib(), src = await L.PDFDocument.load(await b.arrayBuffer(), { ignoreEncryption: true, updateMetadata: false });
      const N: number = src.getPageCount(), cart = await Drive.sottocartella('Pezzi');
      if (!i || i.pagine !== N) i = { formato: FORMATO, id: f.id, modificato: f.modificato, pagine: N, pezzi: [], completo: false };
      // Ripara le pagine saltate dalle versioni precedenti senza sostituire i pezzi validi.
      for (const [j, z] of i.pezzi.entries()) {
        if (z.id || z.parti?.length || z.a !== z.da) continue;
        const d = await L.PDFDocument.create();
        d.addPage((await d.copyPages(src, [z.da - 1]))[0]);
        i.pezzi[j] = await salva(f, cart, j + 1, z.da, z.a, await d.save());
        file = await Drive.carica(nomeI(f), cart, JSON.stringify(i), 'application/json', file);
      }
      let da = i.pezzi.length ? i.pezzi[i.pezzi.length - 1].a + 1 : 1, per = Math.max(1, Math.floor(opz.lim / (b.size / N) * 0.9));
      while (da <= N) {
        const a = Math.min(N, da + per - 1), d = await L.PDFDocument.create();
        for (const pg of await d.copyPages(src, Array.from({ length: a - da + 1 }, (_, j) => da - 1 + j))) d.addPage(pg);
        const by: Uint8Array = await d.save();
        if (by.length > opz.lim && a > da) { per = Math.max(1, Math.floor((a - da + 1) / 2)); continue; }   // pagine pesanti: metà pagine e si riprova
        i.pezzi.push(await salva(f, cart, i.pezzi.length + 1, da, a, by));
        i.completo = a >= N;
        file = await Drive.carica(nomeI(f), cart, JSON.stringify(i), 'application/json', file);   // avanzamento dopo ogni pezzo: si riprende da qui
        localStorage.setItem(k, '0');
        da = a + 1;
        if (by.length < opz.lim / 2) per = Math.min(per * 2, N);
      }
      localStorage.removeItem(k);
      if (nome) avviso('PDF di «' + nome + '» pronto anche in Claude, con figure e formule.');
    } catch (e) {
      console.warn('[PdfPezzi] pezzi non preparati', e);
      if (nome) avviso('Preparazione per Claude interrotta. Riapri «' + nome + '» nella PWA con Drive collegato.', 7000);
    }
  }
  // ---------- artefatto ----------
  const indici = new Map<string, Promise<{ f: F; i: Indice } | null>>(), aperti = new Map<string, Promise<any>>();
  async function versione(p: PdfLibro): Promise<F | null> {
    const id = p.id && !p.id.startsWith('locale-') ? p.id : p.drive; if (!id) return null;
    const mod = await Drive.api('files/' + id, { query: { fields: 'modifiedTime' } }).then(m => m.modifiedTime, () => undefined) || p.driveModificato;
    return mod ? { id, modificato: mod } : null;
  }
  async function scarica(f: F, z: Pezzo) {
    if (!Number.isSafeInteger(z.byte) || z.byte <= 0 || z.byte > z.parti!.length * opz.lim) throw Error('Dimensione pagina non valida');
    const dati = new Uint8Array(z.byte);
    let pos = 0;
    for (const id of z.parti!) {
      const parte = await PdfCache.prendi(id, undefined, f.modificato);
      dati.set(parte, pos);
      pos += parte.length;
    }
    if (pos !== z.byte) throw Error('Pagina incompleta');
    return TestoPdf.apri(dati);
  }
  function apri(f: F, z: Pezzo): Promise<any> {
    const id = z.id || z.parti![0];
    let d = aperti.get(id);
    if (!d) {
      d = z.id ? PdfCache.prendi(id, undefined, f.modificato).then(x => TestoPdf.apri(x)) : scarica(f, z);
      d.catch(() => aperti.delete(id)); aperti.set(id, d);
      for (const [k, v] of aperti) if (aperti.size > 2) { aperti.delete(k); void v.then(x => TestoPdf.chiudi(x), () => undefined); }   // in memoria al massimo 2 pezzi aperti
    } else { aperti.delete(id); aperti.set(id, d); }
    return d;
  }
  async function indice(p: PdfLibro, verificata?: F) {
    const k = (p.drive || p.id || p.nome) + '@' + (p.driveModificato || '');
    if (!indici.has(k)) {
      const fonte = verificata ? Promise.resolve(verificata) : versione(p);
      indici.set(k, fonte.then(async f => {
        if (!f) return null;
        const { i } = await leggi(f);
        return i && Number.isSafeInteger(i.pagine) && i.pagine > 0 ? { f, i } : null;
      }).catch(() => null));
    }
    const x = await indici.get(k);
    if (!x?.i.completo) indici.delete(k);
    return x;
  }
  async function pagina(p: PdfLibro, n: number): Promise<{ doc: any; n: number } | null> {
    const x = await indice(p); if (!x) return null;
    const ps = x.i.pezzi, j = ps.findIndex(z => z.da <= n && n <= z.a), z = ps[j];
    if (!z || (!z.id && !z.parti?.length)) return null;
    const dopo = ps[j + 1]; if (dopo && dopo.id && n >= z.a - 2) void PdfCache.prendi(dopo.id, undefined, x.f.modificato).catch(() => undefined);   // il pezzo dopo, in anticipo
    try { return { doc: await apri(x.f, z), n: n - z.da + 1 }; } catch (e) { console.warn('[PdfPezzi] pezzo non arrivato', e); return null; }
  }
  function chiudi(): void {
    indici.clear();
    for (const v of aperti.values()) void v.then(x => TestoPdf.chiudi(x), () => undefined);
    aperti.clear();
  }
  return { prepara, pagina, indice, chiudi, opz };
})();
