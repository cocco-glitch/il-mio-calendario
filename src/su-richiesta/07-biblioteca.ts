// 07-biblioteca.ts — 03/12 (C1): Biblioteca local-first (chunk biblioteca.js, al primo uso da «Crea piano»).
// Un materiale è il record `libro` che l'app già usa (LibroRec): id stabile per materia + nome, e per ogni PDF id
// (Drive, o «locale-<sha256>» se scelto dal dispositivo), versione (hash o data di Drive) e pagine. In più: cartella
// facoltativa, ricerca, selezione multipla per il piano. P0 (v0.73): cestino per singolo PDF con Annulla, eliminazione
// definitiva protetta (mai se il PDF serve ancora; byte locali liberati solo se nessun libro lo cita), niente doppioni,
// versioni sostituite tenute in `precedenti`. Il PDF resta sul dispositivo
// (PdfCache) o su Drive; all'AI arriva solo la struttura dell'indice, come dato (mai come istruzione).

interface VoceBiblioteca { libro: string; titolo: string; materia: string; cartella: string; pdf: string; id: string; versione?: string; pagine?: number; }

const Biblioteca = (() => {
  const norm = (s: string) => String(s || '').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase();
  const slug = (x: string) => norm(x).replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
  /** Stesso id di FontiStudio.idLibro: un libro aggiunto qui è lo stesso libro del percorso delle fonti. */
  const idLibro = (materia: string, nome: string) => 'lib-' + slug(materia) + '-' + slug(nome);
  const piena = (t: string) => String(t || '').replace(/\s/g, '').length >= 20;

  /** Materiali per cartella (cartella vuota = nome della materia), filtrati: ogni parola cercata in titolo, cartella, file o materia. */
  function elenco(libri: LibroRec[], cerca = '', nome: (m: string) => string = m => m): { cartella: string; voci: VoceBiblioteca[] }[] {
    const parole = norm(cerca).split(/\s+/).filter(Boolean), gruppi = new Map<string, VoceBiblioteca[]>();
    for (const l of libri) if (!l.deleted) {
      const cartella = String(l.cartella || '').trim() || nome(l.materia);
      for (const p of l.pdf || []) if (p.id && parole.every(w => norm([l.nome, cartella, p.nome, nome(l.materia)].join(' ')).includes(w))) {
        if (!gruppi.has(cartella)) gruppi.set(cartella, []);
        gruppi.get(cartella)!.push({ libro: l.id, titolo: l.nome, materia: l.materia, cartella, pdf: p.nome, id: p.id, versione: p.versione, pagine: p.pagine });
      }
    }
    const ord = (a: string, b: string) => a.localeCompare(b, 'it');
    return Array.from(gruppi, ([cartella, voci]) => ({ cartella, voci: voci.sort((a, b) => ord(a.titolo + ' ' + a.pdf, b.titolo + ' ' + b.pdf)) })).sort((a, b) => ord(a.cartella, b.cartella));
  }
  /**
   * Nuovo libro o PDF aggiornato (stesso nome di file = nuova versione); i dati del percorso delle fonti restano.
   * La versione sostituita resta in `precedenti` (max 5): le pagine confermate legate a lei (firma con la versione)
   * risultano da ricontrollare, quelle degli altri PDF del libro no.
   */
  function unisci(prec: LibroRec | undefined, id: string, materia: string, nome: string, cartella: string, pdf: PdfLibro, quando = 0): LibroRec {
    const lista = (prec ? prec.pdf : []).slice(), i = lista.findIndex(p => p.nome === pdf.nome);
    if (i < 0) lista.push(pdf);
    else {
      const v = lista[i], cambia = (v.id || v.versione) && (v.id !== pdf.id || v.versione !== pdf.versione);
      lista[i] = { ...v, ...pdf, ...(cambia ? { precedenti: [{ id: v.id, versione: v.versione, pagine: v.pagine, quando }, ...(v.precedenti || [])].slice(0, 5) } : {}) };
    }
    // U-036: un libro a parti tiene le parti in ordine di pagina (chi apre «pagina n» prende l'ultima parte che parte prima di n)
    if (lista.some(p => p.segmentoDa)) lista.sort((a, b) => (a.segmentoDa || 1) - (b.segmentoDa || 1));
    return { ...prec, id, type: 'libro', updatedAt: 0, nome, materia, pdf: lista, fonte: prec ? prec.fonte : 'auto', mappa: prec ? prec.mappa : null, ...(cartella ? { cartella } : {}) } as LibroRec;
  }
  const libri = () => Stato.tutti<LibroRec>('libro');
  const pdfDi = (id: string) => { for (const l of libri()) for (const p of l.pdf || []) if (p.id === id) return p; return undefined; };
  /** Il PDF di un materiale: dalla cache del dispositivo («locale-…») o da Drive. */
  async function file(id: string): Promise<{ blob: Blob; nome: string }> {
    const p = pdfDi(id);
    if (id.startsWith('locale-')) return { blob: new Blob([await PdfCache.prendi(id, undefined, p && p.versione || id.slice(7)) as unknown as BlobPart]), nome: p ? p.nome : id };
    const blob = await Drive.scaricaBlob(id);
    return { blob, nome: p ? p.nome : (blob as any).name || id };
  }
  /** Testo delle pagine utili all'indice (spostata qui da MappaPiano: legge anche i PDF del dispositivo). */
  type Controllo = { fermo(): boolean; passo(t: string): void };
  const ferma = (c?: Controllo) => { if (c && c.fermo()) throw new Error('Interrotto.'); };
  /**
   * 04/12 (M1): mappa pagina stampata → PDF senza vicoli ciechi. Etichette del PDF, se no i numeri stampati ai bordi letti
   * in 6 finestre di 7 pagine (MappaPagine.daStampati); i tratti si allungano fino al successivo, il primo all'indietro.
   */
  const mis = new Map<string, MappaPag | null>();
  const bordi = (t: string) => { const r = t.split(/\n+/).map(x => x.trim()).filter(Boolean); return r.slice(0, 3).concat(r.slice(-3)).filter(x => x.length <= 60).flatMap(x => { const m = /^(\d{1,4})(?:\s|$)/.exec(x) || /(?:^|\s)(\d{1,4})$/.exec(x); return m ? [+m[1]] : []; }); };
  function allunga(m: MappaPag | null, N: number): MappaPag | null {
    const t = m ? m.tratti.map(x => ({ ...x })) : [], s = t[0] && +t[0].stampDa;
    if (!t.length) return null;
    if (s > 1) { const k = Math.min(s - 1, t[0].pdfDa - 1); t[0].pdfDa -= k; t[0].stampDa = s - k; }
    t.forEach((x, i) => { x.pdfA = i + 1 < t.length ? t[i + 1].pdfDa - 1 : Math.max(x.pdfA, N); });
    return { ...m!, tratti: t };
  }
  async function misura(pdf: any, et: Array<string | null> | null, ctl?: Controllo): Promise<MappaPag | null> {
    await caricaFontiStudio();
    const m = et && MappaPagine.daEtichette(et), N: number = pdf.numPages; if (m) return m;
    const num: number[][] = Array.from({ length: N }, () => []);
    for (let k = 1; k <= 6; k++) for (let n = Math.max(1, Math.round(N * k / 7) - 3), f = n + 7; n < f && n <= N; n++) { ferma(ctl); num[n - 1] = bordi(await TestoPdf.pagina(pdf, n, 'eol')); }
    return allunga(MappaPagine.daStampati(num), N);
  }
  /** Libro con indice ma senza mappa: la si misura dal PDF; se il PDF non ha numeri leggibili, UNA domanda sulla pagina di un argomento. */
  async function assicuraMappa(l: LibroRec, ctl?: Controllo, i = 0): Promise<LibroRec> {
    const id = l.indicePdf || (l.pdf.find(x => x.id) || {} as PdfLibro).id, v = (l.indice || [])[i];
    if (!id) return l;
    let m = await TestoPdf.con((await file(id)).blob, async d => { let et = null; try { et = await d.getPageLabels(); } catch (_) { /* nessuna */ } return misura(d, et, ctl); });
    if (!m && v) {
      const r = await chiedi('A che pagina del PDF inizia?', [{ testo: 'Salva', valore: '' }], '«' + v.capitolo + '» è a p. ' + v.pagina + ' del libro. Scrivi il numero di pagina del PDF (quello del lettore): le altre pagine si ricavano da qui.', '');
      const n = parseInt(r || '', 10), a = [{ stampata: v.pagina, pdf: n }]; if (n > 0) m = allunga(MappaPagine.daMano(a), 0);
      if (m) return salvaMappa(l, { mappa: m, ancore: a, fonte: 'mano' });
    }
    return m ? salvaMappa(l, { mappa: m, misurata: m, fonte: 'auto' }) : l;
  }
  async function salvaMappa(l: LibroRec, x: Partial<LibroRec>): Promise<LibroRec> {
    const r = { ...(Stato.prendi<LibroRec>(l.id) || l), ...x };
    await Stato.salva(r); return r;
  }
  async function leggiFonte(id: string, dalPdf = false, ctl?: Controllo, out?: Map<string, MappaPag | null>, materia = ''): Promise<FonteTesto | null> {
    // 04/12: indice già estratto e mappa delle pagine → i piani lo usano così (pagine del PDF), senza riaprire il file
    let p = pdfDi(id); const mio = (x: LibroRec) => x.indicePdf ? x.indicePdf === id : x.pdf.length === 1 && x.pdf[0].id === id;
    // 04/12 (M2): un libro con l'indice salvato usa SEMPRE quello (mai il vecchio lettore dei piani); la mappa si completa qui
    const pronto = () => dalPdf || !p || p.segmentoDa ? undefined : libri().find(x => !x.deleted && (x.indice || []).length >= 3 && mio(x));
    // l'indice salvato ha solo argomenti (2.1, 2.2): il capitolo «2» si rimette in testa ai suoi, per «Solo capitoli» dei piani
    const sintetico = async (l: LibroRec): Promise<FonteTesto> => {
      await caricaFontiStudio();
      const righe: string[] = [], visti = new Set<string>();
      for (const v of l.indice!) {
        const pg = ' ..... ' + (MappaPagine.aPdf(l.mappa, v.pagina) ?? v.pagina), c = (/^\s*(\d+)\.\d/.exec(v.capitolo) || [])[1];
        if (c && !visti.has(c)) { visti.add(c); righe.push(c + ' Capitolo ' + c + pg); }
        righe.push(v.capitolo + pg);
      }
      const t = l.mappa && l.mappa.tratti[0];
      return { fileId: id, nome: p!.nome, numPagine: p!.pagine, pagine: [righe.join('\n')], bib: { voci: l.indice!.length, scarto: t && isFinite(+t.stampDa) ? t.pdfDa - +t.stampDa : undefined } };
    };
    const l0 = pronto(); if (l0) return sintetico(l0.mappa && l0.mappa.tratti.length ? l0 : await assicuraMappa(l0, ctl));
    const { blob, nome } = await file(id);
    let pagine: string[] = [], coda: string[] = [], numPagine = 0, codaDa = 0, ocr = false, etichette: Array<string | null> | null = null, stampati: MappaPag | null = null;
    await TestoPdf.con(blob, async pdf => {
      try { etichette = await pdf.getPageLabels(); } catch (_) { /* PDF senza numeri di pagina */ }
      if (p ? !p.segmentoDa : materia && !dalPdf) stampati = await misura(pdf, etichette, ctl);
      const N = numPagine = pdf.numPages;   // lotti da 4; «righe»: una voce d'indice per riga
      const lotto = (a: number) => { ferma(ctl); if (ctl) ctl.passo('pagina ' + a + ' di ' + N); return Promise.all(Array.from({ length: Math.min(4, N - a + 1) }, (_, i) => TestoPdf.pagina(pdf, a + i, 'righe'))); };
      for (let a = 1; a <= Math.min(N, 40); a += 4) {
        const l = await lotto(a); pagine.push(...l);
        if (a + 3 >= 15 && Pianificatore.righeIndice(l.join('\n')).filter(v => v.pagina != null).length < 3) break;
      }
      if (N > pagine.length + 4) for (let a = codaDa = Math.max(pagine.length + 1, N - 9); a <= N; a += 4) coda.push(...await lotto(a));
      // B3: nessuna pagina con testo = scansione → OCR (chunk ocr-pdf.js) delle sole pagine utili all'indice
      if (!pagine.concat(coda).some(piena)) try {
        await caricaChunk('ocr-pdf.js', () => typeof OcrPdf !== 'undefined');
        ({ pagine, coda, codaDa } = await OcrPdf.leggiIndice(pdf, ctl)); ocr = true;
      } catch (e) { ferma(ctl); console.warn('[OCR] indice non letto', e); }
    });
    const f: FonteTesto = { fileId: id, nome, pagine, numPagine, coda, codaDa, ocr, etichette }; if (out) out.set(id, stampati);
    // 04/12 (intervento 5): un PDF del piano fuori dalla Biblioteca ci entra (stessa materia): un solo lettore d'indice per tutti
    if (!p && materia && !dalPdf) { const t = nome.replace(/\.pdf$/i, ''); await Stato.salva(unisci(undefined, idLibro(materia, t), materia, t, '', { nome, id, pagine: numPagine } as PdfLibro)); p = pdfDi(id); }
    // libro senza indice salvato (piani): lo si estrae ora con la regola della Biblioteca, così tutti usano gli stessi argomenti
    const lib = dalPdf || !p || p.segmentoDa ? undefined : libri().find(x => !x.deleted && !(x.indice || []).length && x.pdf.some(q => q.id === id));
    if (lib) try { await salvaIndice(lib, id, f, stampati); const l1 = pronto(); if (l1) return sintetico(l1); } catch (e) { console.warn('[biblioteca] indice', e); }
    return f;
  }
  /** Argomenti dell'indice (chunk indice-libro.js) e, se il PDF ha i numeri di pagina, mappa delle pagine, salvati sul libro. */
  async function salvaIndice(l: LibroRec, id: string, f: FonteTesto, stampati?: MappaPag | null): Promise<VoceIndice[]> {
    await caricaChunk('indice-libro.js', () => typeof IndiceArgomenti !== 'undefined');
    const out = IndiceArgomenti.scegli([f.pagine, f.coda || []]);   // la pagina d'indice ha già ≥ 3 righe: bastano anche 2 argomenti
    if (!out.length) return [];
    const r = Stato.prendi<LibroRec>(l.id) || l, m = !(r.mappa && r.mappa.tratti.length) && stampati;
    await Stato.salva({ ...r, indice: out, indicePdf: id, indiceIl: Date.now(), ...(m ? { mappa: m, misurata: m, fonte: 'auto' as const } : {}) });
    return out;
  }

  /**
   * 04/12: «Estrai indice» dalla Biblioteca. Legge le pagine d'indice dei PDF del libro (OCR se è una scansione) e salva
   * sul libro gli argomenti «numero titolo → pagina stampata» (chunk indice-libro.js) e, se il PDF ha i numeri di pagina,
   * la mappa pagina stampata → pagina PDF: quiz, piani e lettore li riusano senza ricaricare il PDF.
   */
  async function estraiIndice(l: LibroRec, ctl?: Controllo): Promise<VoceIndice[]> {
    for (const p of l.pdf || []) {
      if (!p.id) continue;
      const f = await leggiFonte(p.id, true, ctl, mis); ferma(ctl);   // interrotto: niente salvataggio a metà
      const out = f ? await salvaIndice(l, p.id, f, mis.get(p.id)) : [];
      if (out.length) return out;
    }
    return [];
  }

  /** Il foglio e la gestione (cestino, doppioni, versioni) sono nel chunk biblioteca-ui.js, caricato qui al primo uso. */
  async function apri(campo?: HTMLInputElement, materia = ''): Promise<void> {
    await caricaChunk('biblioteca-ui.js', () => typeof BibliotecaUI !== 'undefined');
    BibliotecaUI.apri(campo, materia);
  }

  /** Scheda «Biblioteca» della barra: la pagina intera (chunk biblioteca-pagina.js) si monta in `el`. */
  async function pagina(el: HTMLElement): Promise<void> {
    await caricaChunk('biblioteca-ui.js', () => typeof BibliotecaUI !== 'undefined');
    await caricaChunk('biblioteca-pagina.js', () => typeof BibliotecaPagina !== 'undefined');
    await caricaChunk('indice-libro.js', () => typeof IndiceArgomenti !== 'undefined');   // scheda Indice: intervalli e controlli
    BibliotecaPagina.monta(el);
  }

  /** 03/12 T12: 📎 degli Appunti. Dispositivo o poche pagine di un libro: 'dev', il PDF con le pagine, o null se annullato. */
  async function perAppunti(): Promise<'dev' | { f: File; da: number; max: number } | null> {
    const pdf = libri().filter(l => !l.deleted).sort((x, y) => (y.updatedAt || 0) - (x.updatedAt || 0))
      .flatMap(l => (l.pdf || []).filter(x => x.id).map(x => ({ l, x }))).slice(0, 6);
    if (!pdf.length) return 'dev';
    const v = await chiedi('Cosa inserisco?', [{ testo: 'Un file dal dispositivo', valore: 'dev' }, ...pdf.map((c, i) => ({ testo: c.l.nome + (c.l.pdf.length > 1 ? ' · ' + c.x.nome.replace(/\.pdf$/i, '') : ''), valore: String(i) }))],
      'PDF, slide, foto o testo dal dispositivo, oppure alcune pagine di un libro della Biblioteca.');
    const c = v == null ? null : pdf[+v]; if (v !== 'dev' && !c) return null; if (!c) return 'dev';
    const r = await chiedi('Quali pagine del PDF?', [{ testo: 'Inserisci', valore: '' }], 'Numeri del PDF, non quelli stampati. Al massimo 20 pagine, es. 12-18.', '1-5');
    const m = r && r.match(/(\d+)\s*(?:[-–]\s*(\d+))?/); if (!m) return null;
    const da = Math.max(1, +m[1]), a = Math.max(da, m[2] ? +m[2] : da);
    avviso('📎 Prendo «' + c.l.nome + '» dalla Biblioteca…', 20000);
    const { blob } = await file(c.x.id!);
    return { f: new File([blob], c.l.nome + ' p. ' + da + (a > da ? '-' + a : '') + '.pdf', { type: 'application/pdf' }), da, max: Math.min(20, a - da + 1) };
  }

  return { idLibro, elenco, unisci, libri, pdfDi, file, leggiFonte, estraiIndice, assicuraMappa, apri, pagina, perAppunti };
})();
