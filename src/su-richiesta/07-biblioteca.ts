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
        gruppi.get(cartella)!.push({ libro: l.id, titolo: l.nome || 'Senza nome', materia: l.materia, cartella, pdf: p.nome, id: p.id, versione: p.versione, pagine: p.pagine });
      }
    }
    const ord = (a: string, b: string) => a.localeCompare(b, 'it');
    return Array.from(gruppi, ([cartella, voci]) => ({ cartella, voci: voci.sort((a, b) => ord(a.titolo + ' ' + a.pdf, b.titolo + ' ' + b.pdf)) })).sort((a, b) => ord(a.cartella, b.cartella));
  }
  /**
   * Nuovo libro o PDF aggiornato (stesso nome di file = nuova versione); i dati del percorso delle fonti restano.
   * La versione sostituita resta in `precedenti` (max 5): le pagine confermate legate a lei (firma con la versione)
   * risultano da ricontrollare, quelle degli altri PDF del libro no. U-204: la mappa delle pagine si sospende (MappaLibro.sospendi).
   */
  function unisci(prec: LibroRec | undefined, id: string, materia: string, nome: string, cartella: string, pdf: PdfLibro, quando = 0): LibroRec {
    const v = prec && prec.pdf.some(p => p.nome === pdf.nome) ? conVersioni(prec, [pdf], quando) : { l: { ...prec, pdf: [...(prec ? prec.pdf : []), pdf] } as LibroRec, cambia: false };
    const lista = v.l.pdf.slice();
    // U-036: un libro a parti tiene le parti in ordine di pagina (chi apre «pagina n» prende l'ultima parte che parte prima di n)
    if (lista.some(p => p.segmentoDa)) lista.sort((a, b) => (a.segmentoDa || 1) - (b.segmentoDa || 1));
    const out = { ...UnioneLibro.rimesso(v.l, pdf.id), id, type: 'libro', updatedAt: 0, nome, materia, pdf: lista, fonte: prec ? prec.fonte : 'auto', mappa: prec ? prec.mappa : null, ...(cartella ? { cartella } : {}) } as LibroRec;
    // U-204 resto: la mappa della versione sostituita non vale per la nuova (MappaLibro è già caricato da chi aggiunge un PDF)
    return v.cambia && (out.mappa?.tratti?.length || out.ancore?.length || out.misurata?.tratti?.length || out.prova || out.pagineMano) ? MappaLibro.sospendi(out) : out;
  }
  /** U-036: «Titolo 1-300.pdf» = parte di «Titolo» da pagina 1, se l'intervallo torna con le pagine del file. */
  function parteDi(nome: string, pagine?: number): { libro: string; da: number } | null {
    const g = MappaPagine.segmento(nome); if (!g) return null;
    const n = g[1] - g[0] + 1, anni = g[0] >= 1800 && g[1] <= 2100, libro = MappaPagine.nomeLibro(nome);
    if (pagine ? Math.abs(n - pagine) > Math.max(3, pagine * 0.05) : n < 10 || anni) return null;
    return libro && libro !== nome ? { libro, da: g[0] } : null;
  }
  const libri = () => Stato.tutti<LibroRec>('libro');
  const pdfDi = (id: string) => { for (const l of libri()) for (const p of l.pdf || []) if (p.id === id) return p; return undefined; };
  /** Il PDF di un materiale: dalla cache del dispositivo («locale-…») o da Drive. */
  async function file(id: string): Promise<{ blob: FilePdf; nome: string }> {
    const p = pdfDi(id);   // U-051: anche Drive passa da PdfCache (una sola copia, versione = modifiedTime)
    const x = await PdfCache.prendi(id, undefined, id.startsWith('locale-') ? p && p.versione || id.slice(7) : undefined);
    return { blob: filePdf(x), nome: p ? p.nome : id };
  }
  /** Testo delle pagine utili all'indice (spostata qui da MappaPiano: legge anche i PDF del dispositivo). */
  type Controllo = { fermo(): boolean; passo(t: string): void };
  const ferma = (c?: Controllo) => { if (c && c.fermo()) throw new Error('Interrotto.'); };
  /**
   * 04/12 (M1): mappa pagina stampata → PDF senza vicoli ciechi. Etichette del PDF, se no i numeri stampati ai bordi letti
   * in 6 finestre di 7 pagine (MappaPagine.daStampati); i tratti si allungano fino al successivo, il primo all'indietro.
   */
  const mis = new Map<string, MappaPag | null>();
  /** Numeri ai bordi della pagina: 3 righe in alto e 3 in basso (≤ 60 caratteri; 157 D3: la prima e l'ultima, testatina e piè di pagina, fino a 120). */
  const bordi = (t: string) => { const r = t.split(/\n+/).map(x => x.trim()).filter(Boolean); return r.slice(0, 3).concat(r.slice(-3)).filter((x, i) => x.length <= ((i === 0 || i === 5) ? 120 : 60)).flatMap(x => { const m = /^(\d{1,4})(?:\s|$)/.exec(x) || /(?:^|\s)(\d{1,4})$/.exec(x); return m ? [+m[1]] : []; }); };
  function allunga(m: MappaPag | null, N: number): MappaPag | null {
    if (!m || !m.tratti.length) return null;
    const t = MappaLibro.indietro(m).tratti.map(x => ({ ...x }));
    t.forEach((x, i) => { x.pdfA = i + 1 < t.length ? t[i + 1].pdfDa - 1 : Math.max(x.pdfA, N); });
    return { ...m!, tratti: t };
  }
  async function misura(pdf: any, et: Array<string | null> | null, ctl?: Controllo): Promise<MappaPag | null> {
    await caricaFontiStudio();
    const m = et && MappaPagine.daEtichette(et), N: number = pdf.numPages; if (m) return m;
    const num: number[][] = Array.from({ length: N }, () => []);
    for (let k = 1; k <= 6; k++) for (let n = Math.max(1, Math.round(N * k / 7) - 3), f = n + 7; n < f && n <= N; n++) { ferma(ctl); num[n - 1] = bordi(await TestoPdf.pagina(pdf, n, 'righe')); }   // 157 D3: righe per altezza (in «eol» la testatina può finire attaccata al corpo)
    return allunga(MappaPagine.daStampati(num), N);
  }
  /**
   * Libro con indice ma senza mappa: la si misura dal PDF; se il PDF non ha numeri leggibili, UNA domanda sulla pagina di un argomento.
   * U-052 I3: misura e risposta passano dall'unica regola della mappa (MappaLibro): le ancore date prima restano, la fonte scelta pure.
   */
  async function assicuraMappa(l: LibroRec, ctl?: Controllo, i = 0): Promise<LibroRec> {
    const id = l.indicePdf || (l.pdf.find(x => x.id) || {} as PdfLibro).id, v = (l.indice || [])[i];
    if (!id) return l;
    let N = 0; await caricaChunk('mappa-libro.js', () => typeof MappaLibro !== 'undefined');
    const m = await TestoPdf.con((await file(id)).blob, async d => { N = d.numPages; return misura(d, await etichette(d), ctl); });
    if (m) return salvaMappa(l, r => MappaLibro.conMisura(r, m));
    if (!v) return l;
    for (;;) {   // «Correggo» rifà la domanda; Annulla o campo vuoto: niente ancora
      const r = await chiedi('A che pagina del PDF inizia?', [{ testo: 'Salva', valore: '' }], '«' + v.capitolo + '» è a p. ' + v.pagina + ' del libro. Scrivi il numero di pagina del PDF (quello del lettore): le altre pagine si ricavano da qui.', '');
      const a = { stampata: v.pagina, pdf: parseInt(r || '', 10) };
      if (!(a.pdf > 0 && MappaLibro.valida(a))) return l;
      const dubbio = MappaLibro.dubbio(l.indice || [], i, a.pdf, N);
      if (!dubbio || await chiedi('Pagina giusta?', [{ testo: 'Correggo', valore: '' }, { testo: 'Sì, il PDF parte da qui', valore: 'si' }], dubbio) === 'si') return salvaMappa(l, x => MappaLibro.conAncore(x, a));
    }
  }
  const etichette = async (d: any): Promise<Array<string | null> | null> => { try { return await d.getPageLabels(); } catch (_) { return null; } };
  /**
   * U-204 (allineamento 4, scelte dell'utente 11/12): il lettore misura in sottofondo, sul PDF già aperto e senza domande, un libro senza mappa
   * (mai misurato o sospeso da una versione nuova del PDF). Solo sul PDF della mappa: non su un altro file del libro, non su una parte di un
   * libro diviso, non con «Scelgo io le pagine». Restituisce il libro salvato, o null se non c'era niente da misurare o i numeri non si leggono.
   */
  async function misuraLettore(l: LibroRec, pdf: PdfLibro, d: any, chiuso: () => boolean): Promise<LibroRec | null> {
    const r = Stato.prendi<LibroRec>(l.id);
    if (!r || r.mappa?.tratti.length || r.fonte === 'nessuna' || pdf.segmentoDa || !pdf.id || pdf.id !== (r.indicePdf || (r.pdf.find(x => x.id) || {} as PdfLibro).id)) return null;
    const m = await misura(d, await etichette(d), { fermo: chiuso, passo: () => undefined });
    return m && !chiuso() ? salvaMappa(r, x => MappaLibro.conMisura(x, m)) : null;
  }
  /** 28/12: si riparte sempre dal libro com'è adesso. Salvare la copia presa prima dell'attesa faceva ricomparire su tutti i dispositivi un libro eliminato intanto. Test: test/libro_altrove.py */
  async function salvaMappa(l: LibroRec, cambia: (r: LibroRec) => LibroRec): Promise<LibroRec> {
    const c = Stato.prendi<LibroRec>(l.id); if (!c) { nonCe('libro'); return l; }
    const r = cambia(c); await Stato.salva(r); return r;
  }
  async function leggiFonte(id: string, dalPdf = false, ctl?: Controllo, out?: Map<string, MappaPag | null>, materia = ''): Promise<FonteTesto | null> {
    // 04/12: indice già estratto e mappa delle pagine → i piani lo usano così (pagine del PDF), senza riaprire il file
    let p = pdfDi(id); const mio = (x: LibroRec) => x.indicePdf ? x.indicePdf === id : x.pdf.length === 1 && x.pdf[0].id === id;
    // 6g.1.y: un PDF di Drive qui ha solo il suo id: il nome del libro lo dice Drive. Se non risponde vale l'id, e il nome arriva alla lettura dopo (anche per i libri nati prima del 25/12)
    const piano = materia && !dalPdf, nudo = libri().find(l => l.nome === id), vero: string = piano && (nudo || !p) && !id.startsWith('locale-') && (await Drive.api('files/' + id, { query: { fields: 'name' } }).catch(() => 0)).name || id;
    if (nudo && vero !== id) await salvaMappa(nudo, l => ({ ...l, nome: vero.replace(/\.pdf$/i, '') }));
    // 04/12 (M2): un libro con l'indice salvato usa SEMPRE quello (mai il vecchio lettore dei piani); la mappa si completa qui
    const pronto = () => dalPdf || !p || p.segmentoDa ? undefined : libri().find(x => !x.deleted && (x.indice || []).length >= 3 && mio(x));
    // l'indice salvato ha solo argomenti (2.1, 2.2): il capitolo «2» si rimette in testa ai suoi, per «Solo capitoli» dei piani
    const sintetico = async (l: LibroRec): Promise<FonteTesto> => {
      await caricaFontiStudio();
      const righe: string[] = [], visti = new Set<string>();
      const mappa = !!(l.mappa && l.mappa.tratti.length), N = p!.pagine || 0;
      for (const v of l.indice!) {
        const a = MappaPagine.aPdf(l.mappa, v.pagina);
        // 157 D4: con la mappa, una voce che cade fuori dal PDF (capitolo di un altro volume, indice di tutto il libro) resta fuori;
        // prima prendeva il numero stampato come pagina del PDF e finiva su un altro capitolo
        if (mappa && /^\d+$/.test(String(v.pagina)) && (a == null || N && a > N)) continue;
        const pg = ' ..... ' + (a ?? v.pagina), c = (/^\s*(\d+)\.\d/.exec(v.capitolo) || [])[1];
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
      if (p ? !p.segmentoDa : piano) stampati = await misura(pdf, etichette, ctl);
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
    if (!p && piano) { await caricaFontiStudio(); await Stato.salva(FontiStudio.dalPiano(materia, id, vero, numPagine)); p = pdfDi(id); f.nome = p!.nome; }
    // libro senza indice salvato (piani): lo si estrae ora con la regola della Biblioteca, così tutti usano gli stessi argomenti
    const lib = dalPdf || !p || p.segmentoDa ? undefined : libri().find(x => !x.deleted && !(x.indice || []).length && x.pdf.some(q => q.id === id));
    if (lib) try { await salvaIndice(lib, id, f, stampati); const l1 = pronto(); if (l1) return sintetico(l1); } catch (e) { console.warn('[biblioteca] indice', e); }
    return f;
  }
  /** Argomenti dell'indice (chunk indice-libro.js) e, se il PDF ha i numeri di pagina, mappa delle pagine, salvati sul libro. */
  async function salvaIndice(l: LibroRec, id: string, f: FonteTesto, stampati?: MappaPag | null, era = JSON.stringify(l.indice)): Promise<VoceIndice[] | null> {
    await caricaChunk('indice-libro.js', () => typeof IndiceArgomenti !== 'undefined');
    let out = IndiceArgomenti.scegli([f.pagine, f.coda || []]);   // la pagina d'indice ha già ≥ 3 righe: bastano anche 2 argomenti
    // U-204: rileggendo l'indice dopo una versione nuova del PDF si rimisura anche la mappa (prima restava quella vecchia)
    let r = Stato.prendi<LibroRec>(l.id) || l;
    // 157: indice illeggibile → segnalibri del PDF (chunk indice-segnalibri.js, solo qui)
    if (!out.length && !f.bib) { await caricaChunk('indice-segnalibri.js', () => typeof IndiceSegnalibri !== 'undefined'); const mp = !r.mappa?.tratti.length || indiceVecchio(r) ? stampati || null : r.mappa; out = await TestoPdf.con((await file(id)).blob, d => IndiceSegnalibri.leggi(d, mp));
      // R3 (20/12): senza mappa le pagine dei segnalibri SONO pagine del PDF (un PDF senza etichette ha solo i numeri del lettore):
      // la mappa «pagina = pagina» si salva con l'indice, così nessuno chiede «A che pagina del PDF inizia?» su un numero già del PDF
      if (!mp && out.length && f.numPagine) stampati = IndiceSegnalibri.paginePdf(f.numPagine); }
    if (!out.length) return [];
    // 28/12: la lettura dura secondi. Si riparte dal libro com'è adesso; null = eliminato, o indice cambiato intanto (pagine corrette a mano): resta com'è
    r = Stato.prendi<LibroRec>(l.id)!; if (!r || JSON.stringify(r.indice) !== era) return null;
    const m = (!(r.mappa && r.mappa.tratti.length) || indiceVecchio(r)) && stampati, x = { ...r, indice: out, indicePdf: id, indiceIl: Date.now() };
    await Stato.salva(m ? MappaLibro.conMisura(x, m) : x);
    return out;
  }

  /**
   * 04/12: «Estrai indice» dalla Biblioteca. Legge le pagine d'indice dei PDF del libro (OCR se è una scansione) e salva
   * sul libro gli argomenti «numero titolo → pagina stampata» (chunk indice-libro.js) e, se il PDF ha i numeri di pagina,
   * la mappa pagina stampata → pagina PDF: quiz, piani e lettore li riusano senza ricaricare il PDF.
   */
  async function estraiIndice(l: LibroRec, ctl?: Controllo): Promise<VoceIndice[]> {
    const era = JSON.stringify(l.indice);
    for (const p of l.pdf || []) {
      if (!p.id) continue;
      const f = await leggiFonte(p.id, true, ctl, mis); ferma(ctl);   // interrotto: niente salvataggio a metà
      const out = f ? await salvaIndice(l, p.id, f, mis.get(p.id), era) : [];
      if (!out || out.length) return out || [];
    }
    return [];
  }

  /** Il foglio e la gestione (cestino, doppioni, versioni) sono nel chunk biblioteca-ui.js, caricato qui al primo uso. */
  async function apri(campo?: HTMLInputElement, materia = ''): Promise<void> {
    await caricaBibliotecaUI();
    BibliotecaUI.apri(campo, materia);
  }

  /** Scheda «Biblioteca» della barra: la pagina intera (chunk biblioteca-pagina.js) si monta in `el`. */
  async function pagina(el: HTMLElement): Promise<void> {
    await caricaBibliotecaUI();
    await caricaChunk('cartelle-viste.js', () => typeof CartelleViste !== 'undefined');
    await caricaChunk('biblioteca-pagina.js', () => typeof BibliotecaPagina !== 'undefined');
    await caricaChunk('indice-libro.js', () => typeof IndiceArgomenti !== 'undefined');   // scheda Indice: intervalli e controlli
    // N59: a layout nuovo acceso la disegna biblioteca-rami.js; se non arriva, resta la pagina di sempre
    if (typeof Rami !== 'undefined' && rami()) await caricaChunk('rami-voci.js', () => typeof RamiGiorno !== 'undefined').then(() => caricaChunk('biblioteca-rami.js', () => typeof RamiBiblioteca !== 'undefined')).catch((e: Error) => Registro.errore('vista', e));
    BibliotecaPagina.monta(el);
  }

  /** 03/12 T12: 📎 degli Appunti (U-052: nel chunk biblioteca-appunti.js, per il tetto di questo). */
  const perAppunti = () => caricaChunk('biblioteca-appunti.js', () => typeof PdfPerAppunti !== 'undefined').then(() => PdfPerAppunti());

  /** U-052: un libro da tutta la Biblioteca in un foglio (per chi offre solo i più recenti); null se si chiude. */
  function scegli(titolo: string, opz: { materia?: string; serve?: 'pdf' | 'indice' | 'uno' } = {}): Promise<LibroRec | null> {
    return new Promise(ok => {
      const sel = campoLibro(() => libriScelta(opz), '', { materia: opz.materia });
      let scelto: LibroRec | null = null;
      const fg = foglio({ titolo, corpo: h('div.modulo', null, h('div.gruppo', null, riga('Libro', sel))), senzaBozza: true, etichettaSalva: 'Scegli',
        salva: () => { scelto = Stato.prendi<LibroRec>(sel.value) || null; return !!scelto; }, allaChiusura: () => ok(scelto) });
      sel.addEventListener('change', () => { if (sel.value) { scelto = Stato.prendi<LibroRec>(sel.value) || null; fg.chiudi(); } });
    });
  }

  /**
   * U-165 (qui e non in biblioteca-pagina.js, al tetto di 8 KB): con una ricerca della Biblioteca che non sta tutta nel
   * titolo, il primo argomento dell'indice che la contiene, per la riga del libro.
   */
  function capitolo(l: LibroRec, cerca: string): string {
    const n = (s: string) => (s || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase(), p = n(cerca).split(/\s+/).filter(Boolean);
    const x = p.some(w => !n(l.nome).includes(w)) && (l.indice || []).find(v => p.some(w => n(v.capitolo).includes(w)));
    return x ? ' · in «' + x.capitolo + '», p. ' + x.pagina : '';
  }
  return { idLibro, elenco, unisci, parteDi, libri, pdfDi, file, leggiFonte, estraiIndice, assicuraMappa, misuraLettore, apri, pagina, perAppunti, scegli, capitolo };
})();
