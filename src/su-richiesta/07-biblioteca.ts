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
  async function leggiFonte(id: string): Promise<FonteTesto | null> {
    const { blob, nome } = await file(id);
    let pagine: string[] = [], coda: string[] = [], numPagine = 0, codaDa = 0, ocr = false;
    await TestoPdf.con(blob, async pdf => {
      const N = numPagine = pdf.numPages;   // lotti da 4; «righe»: una voce d'indice per riga
      const lotto = (a: number) => Promise.all(Array.from({ length: Math.min(4, N - a + 1) }, (_, i) => TestoPdf.pagina(pdf, a + i, 'righe')));
      for (let a = 1; a <= Math.min(N, 40); a += 4) {
        const l = await lotto(a); pagine.push(...l);
        if (a + 3 >= 15 && Pianificatore.righeIndice(l.join('\n')).filter(v => v.pagina != null).length < 3) break;
      }
      if (N > pagine.length + 4) for (let a = codaDa = Math.max(pagine.length + 1, N - 9); a <= N; a += 4) coda.push(...await lotto(a));
      // B3: nessuna pagina con testo = scansione → OCR (chunk ocr-pdf.js) delle sole pagine utili all'indice
      if (!pagine.concat(coda).some(piena)) try {
        await caricaChunk('ocr-pdf.js', () => typeof OcrPdf !== 'undefined');
        ({ pagine, coda, codaDa } = await OcrPdf.leggiIndice(pdf)); ocr = true;
      } catch (e) { console.warn('[OCR] indice non letto', e); }
    });
    return { fileId: id, nome, pagine, numPagine, coda, codaDa, ocr };
  }

  /**
   * 04/12: «Estrai indice» dalla Biblioteca. Legge le pagine d'indice dei PDF del libro (OCR se è una scansione) e salva
   * le voci «capitolo → pagina stampata» sul libro: quiz, piani e lettore le riusano senza ricaricare il PDF.
   */
  async function estraiIndice(l: LibroRec): Promise<VoceIndice[]> {
    for (const p of l.pdf || []) {
      if (!p.id) continue;
      const f = await leggiFonte(p.id); if (!f) continue;
      const out = scegliIndice([f.pagine, f.coda || []]);
      if (out.length >= 3) { await Stato.salva({ ...(Stato.prendi<LibroRec>(l.id) || l), indice: out }); return out; }
    }
    return [];
  }

  type Riga = { num: string; titolo: string; pagina: number; numerata: boolean };
  const esc = (t: string) => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const arabo = (n: string) => /^\d+(\.\d+)*$/.test(n);
  /** Quota di coppie di pagine che salgono: ~1 nel sommario, ~0,5 nell'indice analitico (ordine alfabetico). */
  const sale = (v: { pagina: number }[]) => v.length < 2 ? 1 : v.slice(1).filter((x, i) => x.pagina >= v[i].pagina).length / (v.length - 1);
  function confronta(a: string, b: string): number {
    const x = a.split('.').map(Number), y = b.split('.').map(Number);
    for (let i = 0; i < Math.max(x.length, y.length); i++) { if (x[i] == null) return -1; if (y[i] == null) return 1; if (x[i] !== y[i]) return x[i] - y[i]; }
    return 0;
  }
  /** Voci di un gruppo di pagine; «numerata» = la riga comincia davvero col numero del capitolo (non è un progressivo). */
  function righeDi(pagine: string[]): Riga[] {
    const out: Riga[] = [];
    for (const t of pagine) {
      const v = Pianificatore.righeIndice(t, false, true).filter(x => x.pagina != null);
      if (v.length < 3) continue;
      const righe = t.split(/\r?\n/).map(r => r.replace(/\s+/g, ' ').trim());
      const pag = v.map(x => ({ ...x, pagina: x.pagina!, numerata: righe.some(r => { const i = r.indexOf(x.titolo.slice(0, 8)); return i > 0 && new RegExp('(^|\\s)' + esc(x.num) + '[.)]?\\s*[-–—:]?\\s*$', 'i').test(r.slice(0, i)); }) }));
      if (!pag.some(x => x.numerata) && sale(pag) < 0.75) continue;   // pagina d'indice analitico: parole in ordine alfabetico
      out.push(...pag);
    }
    return out;
  }
  /**
   * Indice pulito: tra inizio e fine del PDF sceglie il gruppo con più capitoli numerati (a parità, quello con le pagine
   * in ordine); se i capitoli sono numerati scarta le righe senza numero (indice analitico, didascalie), toglie i doppioni
   * e riordina per numero di capitolo (OCR su due colonne).
   */
  function scegliIndice(gruppi: string[][]): VoceIndice[] {
    const punti = (r: Riga[]) => r.filter(x => x.numerata).length * 10 + sale(r);
    let v = gruppi.map(righeDi).filter(r => r.length >= 3).sort((a, b) => punti(b) - punti(a))[0] || [];
    const num = v.filter(x => x.numerata);
    if (num.length >= 3 && num.length * 2 >= v.length) v = num;
    const visti = new Set<string>();
    v = v.filter(x => { const k = num.length >= 3 ? x.num : x.num + '|' + x.titolo + '|' + x.pagina; if (visti.has(k)) return false; visti.add(k); return true; });
    if (num.length >= 3 && v.every(x => arabo(x.num))) v = v.map((x, i) => ({ x, i })).sort((a, b) => confronta(a.x.num, b.x.num) || a.i - b.i).map(o => o.x);
    return v.map(x => ({ capitolo: (x.num + ' ' + x.titolo).trim(), pagina: x.pagina }));
  }
  /**
   * Controllo per la scheda Indice: voci con la pagina fuori ordine (fuori dalla sequenza crescente più lunga) e numeri
   * saltati tra fratelli (2.1, 2.3 → manca 2.2). Gli intervalli dei quiz vanno da una voce alla successiva: lì sbagliano.
   */
  function controllaIndice(indice: VoceIndice[]): { dubbie: Set<number>; mancanti: string[] } {
    const pag = indice.map(v => parseInt(String(v.pagina), 10)), n = pag.length, lun = Array(n).fill(1), da = Array(n).fill(-1);
    let fine = -1;
    for (let i = 0; i < n; i++) {
      if (isNaN(pag[i])) continue;
      for (let j = 0; j < i; j++) if (!isNaN(pag[j]) && pag[j] <= pag[i] && lun[j] + 1 > lun[i]) { lun[i] = lun[j] + 1; da[i] = j; }
      if (fine < 0 || lun[i] > lun[fine]) fine = i;
    }
    const buone = new Set<number>(); for (let i = fine; i >= 0; i = da[i]) buone.add(i);
    const dubbie = new Set<number>(); pag.forEach((p, i) => { if (!isNaN(p) && !buone.has(i)) dubbie.add(i); });
    const ultimo: Record<string, number> = {}, mancanti: string[] = [];
    for (const v of indice) {
      const m = /^\s*(\d+(?:\.\d+)*)\s/.exec(v.capitolo); if (!m) continue;
      const parti = m[1].split('.'), padre = parti.slice(0, -1).join('.'), k = +parti[parti.length - 1], prima = ultimo[padre];
      if (prima != null) for (let x = prima + 1; x < k && mancanti.length < 12; x++) mancanti.push((padre ? padre + '.' : '') + x);
      ultimo[padre] = Math.max(prima ?? 0, k);
    }
    return { dubbie, mancanti };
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

  return { idLibro, elenco, unisci, libri, pdfDi, file, leggiFonte, estraiIndice, controllaIndice, apri, pagina, perAppunti };
})();
