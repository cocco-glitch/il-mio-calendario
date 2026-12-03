// 07-biblioteca.ts — 03/12 (C1): Biblioteca local-first (chunk biblioteca.js, al primo uso da «Crea piano»).
// Un materiale è il record `libro` che l'app già usa (LibroRec): id stabile per materia + nome, e per ogni PDF id
// (Drive, o «locale-<sha256>» se scelto dal dispositivo), versione (hash o data di Drive) e pagine. In più: cartella
// facoltativa, ricerca, selezione multipla per il piano, cestino ripristinabile. Il PDF resta sul dispositivo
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
  /** Nuovo libro o PDF aggiornato (stesso nome di file = nuova versione); i dati del percorso delle fonti restano. */
  function unisci(prec: LibroRec | undefined, id: string, materia: string, nome: string, cartella: string, pdf: LibroRec['pdf'][number]): LibroRec {
    const lista = (prec ? prec.pdf : []).slice(), i = lista.findIndex(p => p.nome === pdf.nome);
    if (i < 0) lista.push(pdf); else lista[i] = { ...lista[i], ...pdf };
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

  async function daDispositivo(files: File[], materia: string, cartella: string): Promise<string[]> {
    const ids: string[] = [];
    for (const f of files) {
      const dati = new Uint8Array(await f.arrayBuffer());
      const hash = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', dati)), x => x.toString(16).padStart(2, '0')).join(''), id = 'locale-' + hash;
      const pagine = await TestoPdf.con(dati.slice(), async d => d.numPages as number);
      if (!await PdfCache.conserva(id, dati, hash)) throw new Error('PDF non salvato: spazio locale non disponibile.');
      const nome = f.name.replace(/\.pdf$/i, ''), lid = idLibro(materia, nome);
      await Stato.salva(unisci(Stato.prendi<LibroRec>(lid), lid, materia, nome, cartella, { nome: f.name, id, versione: hash, pagine }));
      ids.push(id);
    }
    return ids;
  }
  async function daDrive(materia: string, cartella: string): Promise<string[]> {
    if (serveGoogle()) return [];
    const sc = await scegliFileDrive({ mime: 'application/pdf', multi: true, titolo: 'PDF da Drive per la Biblioteca' });
    for (const f of sc) { const nome = f.name.replace(/\.pdf$/i, ''), lid = idLibro(materia, nome); await Stato.salva(unisci(Stato.prendi<LibroRec>(lid), lid, materia, nome, cartella, { nome: f.name, id: f.id })); }
    return sc.map(f => f.id);
  }

  /** Foglio «📚 Biblioteca»: con `campo` (fonti di «Crea piano») la selezione multipla diventa la lista dei PDF del piano. */
  function apri(campo?: HTMLInputElement, materia = ''): void {
    const scelti = new Set((campo ? campo.value : '').split(/[,\s]+/).filter(Boolean));
    const mats = Array.from(new Set<string>([...Stato.tutti<MateriaRec>('materia').map(m => m.codice), ...Studio.pkStep().flatMap(p => p.materie.map(m => m.m)), materia])).filter(Boolean);
    const mat = selettore(mats.map(c => [c, nomeMateria(c)] as [string, string]), mats.includes(materia) ? materia : mats[0] || '');
    mat.setAttribute('aria-label', 'Materia dei PDF aggiunti');
    const cartella = h('input', { type: 'text', placeholder: 'Cartella (facoltativa)', 'aria-label': 'Cartella' }) as HTMLInputElement;
    const cerca = h('input', { type: 'search', placeholder: 'Cerca per titolo, file, cartella o materia…', 'aria-label': 'Cerca nella Biblioteca', oninput: () => disegna() }) as HTMLInputElement;
    const lista = h('div.lista-file'), stato = h('div.tenue.piccolo', { 'aria-live': 'polite' }), cestino = h('div');
    const aggiunti = (ids: string[], dove: string) => { ids.forEach(id => scelti.add(id)); stato.textContent = ids.length ? ids.length + ' PDF aggiunti ' + dove + '.' : ''; disegna(); };
    const prova = async (fai: () => Promise<void>) => { try { await fai(); } catch (e: any) { stato.textContent = 'Errore: ' + (e && e.message || e); } };
    const file = h('input', { type: 'file', accept: 'application/pdf', multiple: true, hidden: true, onchange: () => prova(async () => {
      const fs = Array.from(file.files || []); file.value = ''; if (!fs.length || !mat.value) return;
      stato.textContent = 'Leggo ' + fs.length + ' PDF…'; aggiunti(await daDispositivo(fs, mat.value, cartella.value.trim()), 'dal dispositivo');
    }) }) as HTMLInputElement;
    const libriScelti = () => new Set(libri().filter(l => (l.pdf || []).some(p => p.id && scelti.has(p.id))).map(l => l.id));
    function disegna(): void {
      svuota(lista);
      const gruppi = elenco(libri(), cerca.value, nomeMateria);
      if (!gruppi.length) lista.append(h('div.tenue.piccolo', null, cerca.value ? 'Nessun materiale trovato.' : 'Biblioteca vuota: aggiungi PDF dal dispositivo o da Drive.'));
      for (const g of gruppi) {
        lista.append(h('div.piccolo', null, h('b', null, '📁 ' + g.cartella)));
        for (const v of g.voci) {
          const c = h('input', { type: 'checkbox', checked: scelti.has(v.id), onchange: () => { if (c.checked) scelti.add(v.id); else scelti.delete(v.id); } }) as HTMLInputElement;
          const dove = h('span.tenue', null, v.id.startsWith('locale-') ? ' · 📱 dispositivo, versione ' + (v.versione || '').slice(0, 8) : ' · ☁️ Drive');
          if (v.id.startsWith('locale-')) void PdfCache.presente(v.id + '@' + v.versione).then(ok => { if (!ok) dove.textContent += ' · ⚠ non più in cache: aggiungilo di nuovo'; });
          lista.append(h('label', { style: { display: 'block' } }, c, ' 📄 ' + v.titolo + (v.pdf.replace(/\.pdf$/i, '') !== v.titolo ? ' (' + v.pdf + ')' : '') + (v.pagine ? ' · ' + v.pagine + ' pag.' : ''), dove));
        }
      }
      svuota(cestino);
      const via = Array.from(Stato.rec.values()).filter(r => r.type === 'libro' && r.deleted) as LibroRec[];
      if (via.length) cestino.append(h('details', null, h('summary', null, '🗑 Cestino (' + via.length + ')'),
        ...via.map(l => h('div.piccolo', null, l.nome + ' ', h('button.btn.neutro', { type: 'button', onclick: () => { delete l.deleted; void Stato.salva(l); disegna(); } }, 'Ripristina')))));
    }
    const sposta = () => { const ids = libriScelti(); if (!ids.size) { stato.textContent = 'Seleziona almeno un PDF.'; return; }
      const dove = (prompt('Cartella per ' + ids.size + ' materiali (vuoto = cartella della materia):', cartella.value) || '').trim();
      for (const id of ids) { const l = Stato.prendi<LibroRec>(id); if (l) { const n = { ...l, cartella: dove || undefined }; if (!dove) delete n.cartella; void Stato.salva(n); } }
      disegna(); };
    const butta = () => { const ids = libriScelti(); if (!ids.size) { stato.textContent = 'Seleziona almeno un PDF.'; return; }
      for (const id of ids) Stato.elimina(id);
      stato.textContent = ids.size + ' materiali nel cestino (ripristinabili). I file su Drive non si toccano.'; disegna(); };
    const sh = foglio({ titolo: '📚 Biblioteca', etichettaSalva: campo ? 'Usa nel piano' : 'Chiudi',
      corpo: h('div.modulo', null, cerca, lista, h('div.bottoni', null,
        h('button.btn.neutro', { type: 'button', onclick: sposta }, '📁 Sposta in cartella'), h('button.btn.neutro', { type: 'button', onclick: butta }, '🗑 Nel cestino')),
        h('div.gruppo', null, riga('Materia', mat), riga('Cartella', cartella), h('div.bottoni', null, file,
          h('button.btn.neutro', { type: 'button', onclick: () => file.click() }, '📱 Aggiungi dal dispositivo'),
          h('button.btn.neutro', { type: 'button', onclick: () => prova(async () => aggiunti(await daDrive(mat.value, cartella.value.trim()), 'da Drive')) }, '☁️ Aggiungi da Drive'))),
        stato, cestino, h('div.tenue.piccolo', null, 'I PDF restano sul dispositivo o su Drive; al piano serve solo l’indice.')),
      salva: () => {
        if (!campo) return;
        const ids = Array.from(scelti).filter(id => pdfDi(id) || !id.startsWith('locale-'));
        campo.value = ids.join(', '); campo.dispatchEvent(new Event('input'));
        avviso('📚 ' + ids.length + ' PDF nel piano.');
      } });
    void sh; disegna();
  }

  return { idLibro, elenco, unisci, file, leggiFonte, daDispositivo, daDrive, apri };
})();
