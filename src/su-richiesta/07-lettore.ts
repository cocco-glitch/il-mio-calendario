// 07-lettore.ts — 03/12 tappa 2: lettore dei PDF della Biblioteca (chunk lettore.js, al primo «Leggi»).
// Schermo intero, pagina del PDF e pagina stampata, indice di lato, ricerca nel testo, ripresa dall'ultima pagina,
// OCR della pagina (PDF scansionati). Fuori dalla barra: pagina prec./succ.; il resto nella tendina (regola menu).

const Lettore = (() => {
  /** R-8.2: perché le voci dell'indice nel lettore non si aprono senza corrispondenza, e come crearla.
   *  `id` per l'aria-describedby delle voci ferme. */
  const senzaMappa = (misura: boolean): HTMLElement => h('p.tenue.piccolo', { id: 'lt-perche' }, 'Le voci in grigio non si aprono: serve la corrispondenza delle pagine (numero stampato sul libro ↔ pagina del file). '
  + (misura ? 'La sto calcolando da questo PDF: le voci si attivano da sole.' : 'Da questo PDF non si ricava (numeri di pagina non leggibili): si crea in ' + DOVE_MAPPA + ', con una pagina di riferimento.'));
  // K-18: con il prefisso dell'account i segnalibri vanno via al cambio account (prima «lettore-pagina» restava a chi entrava dopo)
  const CHIAVE = 'imc-lettore-pagina', VECCHIA = 'lettore-pagina';
  try { const v = localStorage.getItem(VECCHIA); if (v !== null) { if (localStorage.getItem(CHIAVE) === null) localStorage.setItem(CHIAVE, v); localStorage.removeItem(VECCHIA); } } catch (_) { /* memoria privata */ }
  const segni = (): Record<string, number> => { try { return JSON.parse(localStorage.getItem(CHIAVE) || '{}'); } catch (_) { return {}; } };
  const segna = (k: string, p: number) => { const s = segni(); s[k] = p; try { localStorage.setItem(CHIAVE, JSON.stringify(s)); } catch (_) { /* spazio pieno */ } };
  /** Ultima pagina letta del file (1 se mai aperto). */
  const ultima = (id: string) => segni()[id] || 1;
  /** 04/12 (blocco su iPad): un solo lettore alla volta; chiuderlo libera il PDF (prima restava aperto in memoria a ogni «Leggi»). */
  let corrente: (() => void) | null = null, ora: { libro: string; id: string; pagina: () => number; fine: number; testo: (n?: number) => Promise<string>; immagine: (soloFigure?: boolean) => Promise<string | null> } | null = null;

  async function apri(l: LibroRec | null, pdf: PdfLibro, pagina?: number): Promise<void> {
    if (corrente) corrente();
    let pz: ((n: number) => Promise<{ doc: any; n: number } | null>) | null = null, chiuso = false, aperto: { destroy?: () => unknown } | null = null, compito: { cancel(): void; promise: Promise<unknown> } | null = null, tasti: ((e: KeyboardEvent) => void) | null = null;
    const libera = () => {
      if (chiuso) return; chiuso = true; ora = null; if (corrente === v.chiudi) corrente = null;
      if (tasti) document.removeEventListener('keydown', tasti);
      try { if (compito) compito.cancel(); } catch (_) { /* già finito */ }
      if (aperto) void TestoPdf.chiudi(aperto); aperto = null; if (pz) PdfPezzi.chiudi();
    };
    const id = pdf.id || pdf.nome; if (l && rami()) try { localStorage.setItem('imc-lettore-libro', JSON.stringify([l.id, id])); } catch (_) { /* spazio pieno: senza «Riprendi» */ }   // N59: «Riprendi» in Biblioteca, solo su questo dispositivo
    const v = conWind(visore(pdf.nome.replace(/\.pdf$/i, ''), libera));
    corrente = v.chiudi; void caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(() => Uso.a('let', id, v.corpo), () => undefined);   // R6a: registro d'uso
    const stato = h('div.vuoto.centro', null, 'Apro il PDF…'); v.corpo.appendChild(stato);
    try {
      await caricaPdfJs();
      let salvato: string[] | undefined, doc: Awaited<ReturnType<typeof TestoPdf.apri>> | null = null;
      try {
        const dati = await PdfCache.prendi(id, (f, t) => { stato.textContent = 'Scarico il PDF… ' + (t ? Math.round(f / t * 100) + '%' : Math.round(f / 1048576) + ' MB') + ' (solo la prima volta)'; }, id.startsWith('locale-') ? pdf.versione || id.slice(7) : undefined);
        if (!IN_ARTEFATTO && Drive.collegato) {
          const b = filePdf(dati);
          void caricaFontiDrive().then(() => FontiStudioDrive.dalLettore(l, pdf, b), () => undefined);
        }
        stato.textContent = 'Apro il PDF…'; doc = await TestoPdf.apri(dati);
      } catch (e) {
        await caricaFontiDrive();
        const fonte = await FontiStudioDrive.perLettore(pdf, e);
        salvato = fonte.pagine;
        pz = fonte.pezzo;
      }
      if (chiuso) { if (doc) await TestoPdf.chiudi(doc); return; }   // chiuso mentre si scaricava
      aperto = doc;
      const N = salvato ? salvato.length : doc!.numPages, testi = new Map<number, string>();
      salvato?.forEach((t, i) => testi.set(i + 1, t));
      const x = l && !pdf.pagine && Stato.prendi<LibroRec>(l.id);   // U-051: un PDF di Drive conta le pagine alla prima apertura
      if (x) void Stato.salva({ ...x, pdf: x.pdf.map(q => q.id === pdf.id ? { ...q, pagine: N } : q) });
      let p = Math.min(Math.max(1, pagina || ultima(id)), N), zoom = 1, giro = 0, cur: { d: any; n: number } | null = null;   // cur: PDF e pagina sulla tela (intero o pezzo), per OCR e immagine
      const tela = h('canvas.pdf-tela') as HTMLCanvasElement, num = h('span.pdf-num', { 'aria-live': 'polite' });
      const lato = h('aside.lettore-lato', { hidden: true, 'aria-label': 'Indice e ricerca' });
      let mis = false;   // R-8.2: corrispondenza delle pagine in misura, in sottofondo (U-204)
      const area = h('div.lettore-area', null, tela);
      const offset = ((l && inFila(l).pdf.find(f => f.id === pdf.id) || pdf).segmentoDa || 1) - 1;   // parte di un libro diviso: pagina del libro = offset + pagina del file
      const stampata = (n: number) => { const s = l && l.mappa ? MappaPagine.aStampata(l.mappa, n + offset) : null; return s != null && String(s) !== String(n) ? ' · p. ' + s : ''; };
      const fonte = async (n: number) => doc ? { doc, n } : pz && pz(n);
      async function mostra(): Promise<void> {
        // tocchi veloci: un solo disegno alla volta sulla tela; quello vecchio si annulla (prima si accavallavano)
        const mio = ++giro; cur = null; if (chiuso) return; num.textContent = p + ' / ' + N + stampata(p); segna(id, p);
        const prima = compito; if (prima) { try { prima.cancel(); } catch (_) { /* finito */ } await prima.promise.catch(() => undefined); }
        if (mio !== giro || chiuso) return;
        let d = doc, n = p;
        if (salvato) {
          // 16/12: «Carico…» solo se il pezzo non è pronto entro 150 ms (pagina dopo nello stesso pezzo: niente lampo del testo)
          const w = pz && pz(p), q0 = w && await Promise.race([w, new Promise<null>(r => setTimeout(r, 150, null))]);
          if (mio !== giro || chiuso) return;
          if (!q0) area.replaceChildren(FontiStudioDrive.vista(salvato[p - 1], zoom, !!w));
          const q = q0 || w && await w;
          if (mio !== giro || chiuso) return;
          if (!q) { area.replaceChildren(FontiStudioDrive.vista(salvato[p - 1], zoom)); return; }
          d = q.doc; n = q.n;
          area.replaceChildren(tela);
        }
        try {
          const pag = await d!.getPage(n); if (mio !== giro || chiuso) return; cur = { d, n };
          if (!tela.isConnected) area.replaceChildren(tela);
          const larg = Math.max(area.clientWidth - 8, 100), base = pag.getViewport({ scale: 1 });
          const dpr = Math.min(window.devicePixelRatio || 1, 2), vp = pag.getViewport({ scale: (larg / base.width) * zoom * dpr });
          tela.width = vp.width; tela.height = vp.height; tela.style.width = vp.width / dpr + 'px';
          const t = compito = pag.render({ canvasContext: tela.getContext('2d'), viewport: vp });
          try { await t.promise; } finally { if (compito === t) compito = null; }
        } catch (e: any) {
          if (mio !== giro || chiuso) return;   // 26/12: annullato senza che nessuno abbia cambiato pagina = un pezzo del PDF non è arrivato: prima restava un foglio bianco
          cur = null;
          area.replaceChildren(salvato ? FontiStudioDrive.vista(salvato[p - 1], zoom) : h('div.vuoto.centro', { role: 'status' }, 'Non riesco a leggere questa pagina: chiudi e riapri il PDF.'));   // N54: prima restava il disegno della pagina di prima
          console.warn('[Lettore] pagina ' + p, e);
        }
      }
      const vai = (n: number) => { if (n >= 1 && n <= N) { p = n; area.scrollTop = 0; void mostra(); document.dispatchEvent(new Event('lettore-pagina')); } };   // 14/12: la mascotte «legge con te»
      /**
       * U-164: «Vai a pagina» parla come l'indice. Con la mappa il numero è quello stampato sul libro (35, xii) e «pdf 12»
       * è la pagina del file; senza mappa è la pagina del PDF. Fuori dal file lo dice (prima: niente, in silenzio).
       */
      async function vaiA(): Promise<void> {
        const m = l && l.mappa, s = m ? MappaPagine.aStampata(m, p + offset) : null;
        const r = await chiedi('Vai a pagina', [{ testo: 'Vai', valore: '' }], m ? 'Il numero stampato sul libro, come nell’indice (es. 35 o xii); per la pagina del file scrivi «pdf 12».' : 'Pagina del PDF, da 1 a ' + N + '.', m ? s != null ? String(s) : 'pdf ' + p : String(p));
        const t = (r || '').trim(), f = /^pdf\s*(\d+)$/i.exec(t), k = f ? null : m ? MappaPagine.aPdf(m, /^\d+$/.test(t) ? +t : t) : null;
        const n = f ? +f[1] : k != null ? k - offset : m ? NaN : parseInt(t, 10);
        if (n >= 1 && n <= N) vai(n); else if (t) avviso('Pagina «' + t + '» non trovata in questo PDF' + (m ? ' (per la pagina del file: «pdf 1»–«pdf ' + N + '»).' : ' (pagine 1–' + N + ').'));
      }
      const salta = (n: number) => { if (innerWidth <= 600) lato.hidden = true; vai(n); };   // a telefono il pannello copre la pagina
      const testo = async (n: number) => {
        if (chiuso) throw Error('Lettore chiuso.');
        if (!testi.has(n)) {
          const q = await fonte(n);
          if (!q) return '';
          testi.set(n, await TestoPdf.pagina(q.doc, q.n, 'eol'));
        }
        return testi.get(n)!;
      };
      ora = { libro: pdf.nome.replace(/\.pdf$/i, ''), id: l ? l.id : '', pagina: () => p + offset, fine: N + offset, testo: n => testo(n ? n - offset : p),
        immagine: async soloFigure => {
          const numero = p, q = await fonte(numero);
          if (!q || chiuso || p !== numero) return null;
          // allineamento R5 4 (16/12): pagina di un libro della Biblioteca nel suo PDF giusto → memoria delle immagini di PaginaLibro
          // (foto del quiz, figure della lezione), con il documento già aperto qui
          if (l && pdfDiPagina(l, numero + offset)?.f.id === pdf.id && await caricaChunk('pagina-libro.js', () => typeof PaginaLibro !== 'undefined').then(() => 1, () => 0))
            return PaginaLibro.immagine(l, numero + offset, soloFigure, q);
          await caricaChunk('mano-editor.js', () => typeof paginaInImmagine !== 'undefined');
          return immagineLettore(q.doc, q.n, soloFigure);
        } };
      const pannello = (titolo: string, ...corpo: Figlio[]) => { svuota(lato); lato.hidden = false; aggiungi(lato, [h('div.lettore-lato-testa', null, h('b', null, titolo), h('button.btn-ico', { type: 'button', 'aria-label': 'Chiudi il pannello', onclick: () => { lato.hidden = true; void mostra(); } }, '✕')), ...corpo]); void mostra(); };
      async function indice(): Promise<void> {
        // 04/12: gli argomenti della Biblioteca con l'intervallo, lo stesso testo della scheda Indice (pagineArgomento)
        const v = l && l.indice || [];
        if (v.length) await caricaChunk('indice-libro.js', () => typeof IndiceArgomenti !== 'undefined');
        const voci = v.map((x, i) => { const a = l!.mappa ? MappaPagine.aPdf(l!.mappa, x.pagina) : null, n = a == null ? 0 : a - offset;
          return { x, r: pagineArgomento(v, i, IndiceArgomenti.fine(v, i), l!), n, ferma: a == null || n < 1 || n > N }; });   // R-8.2: `ferma` = non si apre
        // R-8.2 (SCOUT 8, 20/12): senza corrispondenza delle pagine le voci erano disabilitate ma colorate come link, senza un perché
        const perche = voci.some(o => o.ferma) && !l!.mappa ? senzaMappa(mis) : null;
        pannello('Indice', voci.length ? [perche, h('ol.lettore-voci', null, voci.map(o => h('li', null, h('button.btn-testo', { type: 'button', disabled: o.ferma, 'aria-describedby': o.ferma && perche ? perche.id : undefined, onclick: () => salta(o.n) }, o.x.capitolo, h('span.tenue', null, ' ' + o.r)))))]
          : h('p.tenue.piccolo', null, 'Indice non ancora estratto: Biblioteca → libro → Indice → «Estrai indice».'));
      }
      function cerca(): void {
        const q = h('input', { type: 'search', placeholder: 'Parola da cercare', 'aria-label': 'Cerca nel PDF' }) as HTMLInputElement, ris = h('ol.lettore-voci');
        const via = () => cerca1().catch(e => { if (!chiuso) console.warn('[Lettore] ricerca', e); });
        const cerca1 = async () => {
          const w = norm(q.value.trim()); svuota(ris); if (w.length < 2) return;
          const att = h('li.tenue', null, 'Cerco…'); ris.appendChild(att); let trovate = 0;
          for (let n = 1; n <= N && trovate < 50; n++) {
            const t = await testo(n), i = norm(t).indexOf(w); if (!q.isConnected || norm(q.value.trim()) !== w) return;
            if (i >= 0) { trovate++; ris.insertBefore(h('li', null, h('button.btn-testo', { type: 'button', onclick: () => salta(n) }, 'Pagina ' + n + stampata(n), h('span.tenue', null, ' …' + t.slice(Math.max(0, i - 30), i + 40).replace(/\s+/g, ' ') + '…'))), att); }
          }
          att.textContent = trovate ? '' : 'Nessuna pagina con «' + q.value.trim() + '». Se il PDF è scansionato, prova «Leggi con l’OCR».';
        };
        q.onkeydown = e => { if (e.key === 'Enter') void via(); };
        pannello('Cerca', h('div.riga', null, q, h('button.btn.neutro', { type: 'button', onclick: () => void via() }, 'Cerca')), ris);
        q.focus();
      }
      async function ocr(): Promise<void> {
        const c = cur!; pannello('Testo della pagina ' + p, h('p.tenue.piccolo', null, 'Leggo la pagina con l’OCR… (la prima volta scarica il motore, ≈ 9 MB)'));
        try {
          await caricaChunk('ocr-pdf.js', () => typeof OcrPdf !== 'undefined');
          const t = await OcrPdf.pagina(c.d, c.n); testi.set(p, t);
          pannello('Testo della pagina ' + p, h('pre.lettore-testo', null, t.trim() || 'Nessun testo riconosciuto.'));
        } catch (e: any) { pannello('Testo della pagina ' + p, h('p', null, '⚠️ OCR non riuscito: ' + String(e.message || e))); }
      }
      const intero = () => { const el = v.corpo.closest('.visore-dentro') as HTMLElement; if (document.fullscreenElement) void document.exitFullscreen(); else if (el.requestFullscreen) void el.requestFullscreen().catch(() => avviso('Schermo intero non disponibile qui.')); };
      svuota(v.corpo); v.corpo.classList.add('pdf', 'lettore'); aggiungi(v.corpo, [stato, lato, area]);   // l'attesa resta a vista finché la prima pagina non è disegnata
      aggiungi(v.barra, [
        h('button.btn-ico', { type: 'button', 'aria-label': 'Pagina precedente', onclick: () => vai(p - 1) }, icona('sx')), num,
        h('button.btn-ico', { type: 'button', 'aria-label': 'Pagina successiva', onclick: () => vai(p + 1) }, icona('dx')),
        tendina('⋯', () => [
          { testo: 'Indice', azione: () => void indice() }, { testo: 'Cerca nel PDF', azione: cerca },
          { testo: 'Vai a pagina…', azione: () => void vaiA() },
          { testo: zoom > 1 ? 'Torna alla larghezza' : 'Ingrandisci', azione: () => { zoom = zoom > 1 ? 1 : 2; void mostra(); } },
          ...document.fullscreenEnabled ? [{ testo: document.fullscreenElement ? 'Esci dallo schermo intero' : 'Schermo intero', azione: intero }] : [],   // K-15: non su iPhone
          ...cur ? [{ testo: 'Leggi con l’OCR', azione: () => void ocr() }] : [],
          // intervento 11 (16/12): lezione con Wind dalla pagina aperta a +4, anche con Wind spenta (stesse pagine della sua scheda);
          // L-B (21/12): nella PWA solo la lezione di Claude che copre la pagina aperta, sulle sue pagine
          ...(() => {
            const z = l && l.id && !IN_ARTEFATTO ? lezioneDi(l.id, p + offset) : undefined, id = l ? l.id : '';
            if (!id || !(IN_ARTEFATTO || z)) return [];
            const pp = z ? z.pagine : Array.from({ length: Math.min(p + 4, N) - p + 1 }, (_, i) => p + offset + i);
            return [{ testo: 'Lezione con Wind · ' + (pp[1] ? 'pp. ' + pp[0] + '–' + pp[pp.length - 1] : 'p. ' + pp[0]), azione: () => apriLezione(id, pp, z?.id) }];
          })(),
        ], 'Azioni del lettore'),
      ]);
      tasti = e => { if ((e.target as HTMLElement).tagName === 'INPUT' || document.querySelector('.foglio-sfondo, dialog.dialogo-sfondo[open], .lungo-sfondo')) return; if (e.key === 'ArrowRight' || e.key === 'PageDown') vai(p + 1); if (e.key === 'ArrowLeft' || e.key === 'PageUp') vai(p - 1); };
      document.addEventListener('keydown', tasti);
      await mostra(); stato.remove();
      // U-204 (allineamento 4): libro senza mappa → misura in sottofondo sul PDF aperto; poi il contatore (aria-live) dice anche la pagina stampata
      if (l && doc) { mis = true; void caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined').then(() => Biblioteca.misuraLettore(l!, pdf, doc, () => chiuso))
        .then(r => { if (r && !chiuso) { l = r; num.textContent = p + ' / ' + N + stampata(p); } }, () => undefined)
        .finally(() => { mis = false; if (!chiuso && lato.querySelector('#lt-perche')) void indice(); }); }
      if (p > 1 && !pagina) avviso('Riprendi da pagina ' + p + '.', 4000, undefined, [{ testo: 'Dall’inizio', fn: () => vai(1) }]);
    } catch (e: any) { if (chiuso) return; svuota(v.corpo); v.corpo.appendChild(stato); stato.textContent = 'Non riesco ad aprire il PDF: ' + String(e.message || e); }
  }
  return { apri, ultima, ora: () => ora };
})();
