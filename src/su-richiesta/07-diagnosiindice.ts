// 07-diagnosiindice.ts — 04/12: «Ripara errori» dell'indice ad argomenti (chunk diagnosi-indice.js, dalla scheda Indice).
// Si lavora solo sugli argomenti sbagliati: pagina fuori ordine o oltre la fine del libro, numero mancante, voce ripetuta.
// Ogni errore ha una finestra di pagine data dagli argomenti buoni prima e dopo. Lì si cerca: (1) una cifra letta male
// (450 → 45, 7 ↔ 1), (2) il titolo nelle pagine vere del PDF (testo o OCR): vale la prima pagina dove comincia.
// Tutto sul dispositivo, nessuna AI. Le correzioni sicure sono già spuntate; si applicano insieme, con «Annulla».

const DiagnosiIndice = (() => {
  type Tipo = 'ordine' | 'oltre' | 'mancante' | 'doppione';
  type Errore = { tipo: Tipo; i: number; num: string; titolo: string; pagina: number | null; da: number; a: number };
  type Proposta = Errore & { nuova: number | null; motivo: string; sicura: boolean };
  /** Pagine del libro: stampata ↔ PDF e testo di una pagina del PDF. */
  type Pagine = { aPdf(st: number): number | null; aStampata(pdf: number): number | null; leggi(pdf: number): Promise<string>; passo?(letta: number): void; fermo?(): boolean };
  const MAX = 15;   // pagine lette al massimo per errore (con l'OCR ogni pagina costa qualche secondo)
  const num = (v: VoceIndice) => (/^\s*(\d+(?:\.\d+)*)\s/.exec(v.capitolo) || ['', ''])[1];
  const titolo = (v: VoceIndice) => v.capitolo.replace(/^\s*\d+(?:\.\d+)*\s+/, '').trim();
  const pg = (v?: VoceIndice) => { const n = v && /^\d+$/.test(String(v.pagina).trim()) ? +v.pagina : NaN; return n > 0 ? n : null; };
  function confronta(a: string, b: string): number {
    const x = a.split('.').map(Number), y = b.split('.').map(Number);
    for (let i = 0; i < Math.max(x.length, y.length); i++) { if (x[i] == null) return -1; if (y[i] == null) return 1; if (x[i] !== y[i]) return x[i] - y[i]; }
    return 0;
  }

  /** Errori dell'indice con la finestra di pagine stampate [da, a] ricavata dagli argomenti buoni vicini. */
  function errori(indice: VoceIndice[], ultima?: number | null): Errore[] {
    const c = IndiceArgomenti.controlla(indice), out: Errore[] = [], male = new Set<number>();
    indice.forEach((v, i) => {
      const p = pg(v), tipo: Tipo | null = c.doppie.has(i) ? 'doppione' : ultima && p && p > ultima ? 'oltre' : c.dubbie.has(i) ? 'ordine' : null;
      if (tipo) { male.add(i); out.push({ tipo, i, num: num(v), titolo: titolo(v), pagina: p, da: 0, a: 0 }); }
    });
    for (const m of c.mancanti) {
      const i = indice.findIndex(v => !!num(v) && confronta(num(v), m) > 0);
      out.push({ tipo: 'mancante', i: i < 0 ? indice.length : i, num: m, titolo: '', pagina: null, da: 0, a: 0 });
    }
    const buona = (j: number) => !male.has(j) && pg(indice[j]) != null;
    for (const e of out) {
      let da = 0, a = 0;
      for (let j = e.i - 1; j >= 0 && !da; j--) if (buona(j)) da = pg(indice[j])!;
      for (let j = e.tipo === 'mancante' ? e.i : e.i + 1; j < indice.length && !a; j++) if (buona(j)) a = pg(indice[j])!;
      e.da = da || 1; e.a = Math.max(e.da, Math.min(a || Infinity, ultima || Infinity, a ? Infinity : e.da + 30));
    }
    return out.sort((x, y) => x.i - y.i || (x.tipo === 'mancante' ? -1 : 1));
  }

  /** Pagine che si ottengono dalla pagina letta togliendo, scambiando o leggendo male una cifra, dentro la finestra. */
  const SIMILI: Record<string, string> = { '0': '869', '1': '74', '3': '8', '4': '1', '5': '6', '6': '508', '7': '1', '8': '0369', '9': '80' };
  function cifre(p: number, da: number, a: number): number[] {
    const s = String(p), c = new Set<string>();
    for (let k = 0; k < s.length; k++) {
      c.add(s.slice(0, k) + s.slice(k + 1));
      for (const x of SIMILI[s[k]] || '') c.add(s.slice(0, k) + x + s.slice(k + 1));
      if (k + 1 < s.length) c.add(s.slice(0, k) + s[k + 1] + s[k] + s.slice(k + 2));
    }
    return Array.from(c).filter(x => /^[1-9]\d*$/.test(x)).map(Number).filter(n => n !== p && n >= da && n <= a).sort((x, y) => x - y);
  }

  const norm = (t: string) => t.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  const VUOTE = new Set('della delle degli dello dell nella nelle negli nello sulla sulle sugli dalla dalle dagli alla alle agli con per tra fra una uno and the from with into'.split(' '));
  const parole = (t: string) => norm(t).split(' ').filter(x => x.length >= 3 && !VUOTE.has(x));
  /**
   * Quanto una pagina contiene l'inizio di un argomento: 3 = riga «2.3 Titolo» (senza titolo noto: «2.3 qualcosa»),
   * 2 = titolo intero in una riga senza numero, 1 = solo il numero. Un capitolo mancante («3») si cerca dai suoi argomenti («3.1 …»).
   * Le pagine d'indice (≥ 3 voci con pagina) non contano: lì il titolo c'è, ma non è l'inizio dell'argomento.
   */
  function punti(n: string, tit: string, testo: string): { p: number; num: string; titolo: string } {
    const nulla = { p: 0, num: n, titolo: '' };
    if (Pianificatore.righeIndice(testo).filter(v => v.pagina != null).length >= 3) return nulla;
    const righe = testo.split(/\r?\n/).map(r => r.replace(/\s+/g, ' ').trim()).filter(Boolean), w = parole(tit), e = n.replace(/\./g, '\\.');
    const reN = n ? new RegExp('^(?:§\\s*)?(' + (n.includes('.') ? e + ')(?!\\d|\\.\\d)' : e + '\\.\\d+(?:\\.\\d+)*)') + '[.)]?\\s*[-–—:]?\\s*(\\S.*)?$', 'i') : null;
    let best = nulla;
    righe.forEach((r, k) => {
      const m = reN && reN.exec(r), qui = new Set(norm(r + ' ' + (righe[k + 1] || '')).split(' ')), ha = w.length ? w.filter(x => qui.has(x)).length / w.length : 0;
      const p = m ? (w.length ? (ha >= 0.5 ? 3 : 1) : (m[2] && /[a-zà-ù]{3}/i.test(m[2]) ? 3 : 1)) : (w.length >= 2 && ha >= 0.8 ? 2 : 0);
      if (p > best.p) best = { p, num: m ? m[1] : n, titolo: m && m[2] ? m[2].replace(/[\s.·…_-]*\d*$/, '').trim() : '' };
    });
    return best;
  }

  /** Prima pagina della finestra (stampata) dove comincia l'argomento; prima le pagine della finestra, poi le cifre fuori. */
  async function cerca(e: Errore, cand: number[], P: Pagine, leggi: (n: number) => Promise<string>): Promise<{ st: number; p: number; num: string; titolo: string } | null> {
    const da = P.aPdf(e.da); if (da == null) return null;
    const a = Math.min(P.aPdf(e.a) ?? da + MAX - 1, da + MAX - 1), giro: number[] = [];
    for (let n = Math.max(1, da); n <= a; n++) giro.push(n);
    for (const c of cand) { const n = P.aPdf(c); if (n != null && !giro.includes(n)) giro.push(n); }
    let due: { st: number; p: number; num: string; titolo: string } | null = null;
    for (const n of giro) {
      const r = punti(e.num, e.titolo, await leggi(n)), st = P.aStampata(n) ?? n;
      if (r.p >= 3) return { st, ...r };
      if (r.p === 2 && !due) due = { st, ...r };
    }
    return due;
  }

  /** Proposta per ogni errore. Sicura = titolo trovato con il suo numero, o titolo intero su una pagina che è anche una cifra plausibile. */
  async function ripara(indice: VoceIndice[], P: Pagine, ultima?: number | null): Promise<Proposta[]> {
    const testi = new Map<number, string>(), out: Proposta[] = [];
    const leggi = async (n: number) => { if (P.fermo && P.fermo()) throw new Error('Interrotto.'); if (!testi.has(n)) { testi.set(n, await P.leggi(n).catch(() => '')); if (P.passo) P.passo(testi.size); } return testi.get(n)!; };
    let dopo = { i: -1, st: 0 };   // argomento già ritrovato: fa da vicino buono per gli errori che seguono
    for (const e of errori(indice, ultima)) {
      if (e.i > dopo.i && dopo.st > e.da) { e.da = dopo.st; if (e.a < e.da) e.a = Math.min(e.da + MAX - 1, ultima || Infinity); }
      if (e.tipo === 'doppione') { out.push({ ...e, nuova: null, motivo: 'voce ripetuta: la tolgo', sicura: true }); continue; }
      const cand = e.pagina ? cifre(e.pagina, e.da, e.a) : [], t = await cerca(e, cand, P, leggi);
      if (t && t.p >= 3) dopo = { i: e.tipo === 'mancante' ? e.i - 1 : e.i, st: t.st };
      if (t) out.push({ ...e, num: t.num, titolo: e.titolo || t.titolo, nuova: t.st, motivo: 'titolo trovato a p. ' + t.st, sicura: t.p >= 3 || cand.includes(t.st) });
      else if (cand.length === 1) out.push({ ...e, nuova: cand[0], motivo: 'cifra letta male? Da verificare', sicura: false });
      else out.push({ ...e, nuova: null, motivo: 'non trovato tra p. ' + e.da + ' e ' + e.a, sicura: false });
    }
    return out;
  }

  /** Nuovo indice con le proposte scelte: pagine corrette, argomenti mancanti al loro posto, ripetuti tolti. */
  function applica(indice: VoceIndice[], scelte: Proposta[]): VoceIndice[] {
    const righe = indice.map((v, k) => ({ v, k })), via = new Set<number>();
    for (const s of scelte) {
      if (s.tipo === 'doppione') via.add(s.i);
      else if (s.nuova == null) continue;
      else if (s.tipo === 'mancante') righe.push({ v: { capitolo: s.num + ' ' + (s.titolo || 'Argomento ' + s.num), pagina: s.nuova }, k: s.i - 0.5 });
      else if (indice[s.i]) righe[s.i] = { v: { ...indice[s.i], pagina: s.nuova }, k: s.i };
    }
    return righe.filter(r => !via.has(r.k)).sort((a, b) => a.k - b.k).map(r => r.v);
  }

  /** Scarto pagina PDF − pagina stampata, se il libro non ha la mappa: si cerca un argomento buono a partire dalla sua pagina. */
  async function scarto(indice: VoceIndice[], leggi: (n: number) => Promise<string>, tot: number): Promise<number> {
    const male = new Set(errori(indice).map(e => e.i));
    for (const [i, v] of indice.entries()) {
      const p = pg(v); if (male.has(i) || !p || !num(v)) continue;
      for (let n = p; n <= Math.min(tot, p + 24); n++) if (punti(num(v), titolo(v), await leggi(n)).p >= 3) return n - p;
      return 0;   // un solo tentativo: se il primo argomento buono non si trova, il libro non stampa i numeri nei titoli
    }
    return 0;
  }

  // ---------- foglio «Ripara errori» (pochi tasti: Annulla / Applica) ----------
  const piena = (t: string) => t.replace(/\s/g, '').length >= 20;
  const plur = (n: number, uno: string, piu: string) => n + ' ' + (n === 1 ? uno : piu);
  function riga(p: Proposta): string {
    const nome = (p.num + ' ' + p.titolo).trim() || 'Argomento';
    if (p.tipo === 'doppione') return '«' + nome + '» ripetuto';
    if (p.tipo === 'mancante') return nome + (p.nuova != null ? ' → p. ' + p.nuova + ' (mancava)' : ' (manca)');
    return nome + ': p. ' + (p.pagina ?? '?') + (p.nuova != null ? ' → ' + p.nuova : '');
  }
  let attivo: (() => boolean) | null = null;   // 04/12: un solo «Ripara errori» alla volta
  async function apri(l: LibroRec, fatto: (prima: VoceIndice[], n: number) => void): Promise<void> {
    if (attivo && attivo() && document.querySelector('.dx-ripara')) return;
    const stato = h('p.tenue', { role: 'status' }, 'Cerco gli errori nell’indice…'), corpo = h('div.dx-ripara', null, stato);
    let scelte: { p: Proposta; c: HTMLInputElement | null }[] = [], chiuso = false;
    attivo = () => !chiuso;
    foglio({ titolo: 'Ripara errori', corpo, etichettaSalva: 'Applica', allaChiusura: () => { chiuso = true; },
      salva: () => {
        const ok = scelte.filter(s => s.c && s.c.checked).map(s => s.p); if (!ok.length) return false;
        const r = Stato.prendi<LibroRec>(l.id); if (!r) return nonCe('libro');
        if (JSON.stringify(r.indice) !== JSON.stringify(l.indice)) { cambiatoAltrove([l.nome]); return; }   // 25/12: le correzioni valgono per posizione, su un indice cambiato altrove finirebbero su altre voci
        const prima = r.indice || [];
        void Stato.salva({ ...r, indice: applica(prima, ok) }); fatto(prima, ok.length);   // 23/12: chi lo dice (seSalvato) aspetta la scrittura
      } });
    const ps = l.pdf.filter(x => x.id), seg = ps.some(x => x.segmentoDa), p0 = ps.find(x => x.id === l.indicePdf) || ps[0];
    const docs = new Map<string, any>(), tot = seg ? ps.reduce((s, x) => Math.max(s, (x.segmentoDa || 1) - 1 + (x.pagine || 0)), 0) : p0 && p0.pagine || 0;
    // 17/12 allineamento 4: in Claude un PDF oltre 10 MB non arriva dal connettore: il PDF a blocchi (PdfPezzi, non si chiude qui),
    // se no le pagine ('eol') del testo salvato della stessa versione
    const altrove = new Map<string, any>();
    const doc = async (x: PdfLibro) => {
      if (!docs.has(x.id!) && !altrove.has(x.id!)) {
        const b = await Biblioteca.file(x.id!).then(r => r.blob, async e => { const pz = await paginaAPezzi(x, 1); return pz ? pz.doc : testoPdfAlPosto(x, e); });
        if (b instanceof Blob || b instanceof PdfAPezzi) docs.set(x.id!, await TestoPdf.apri(b)); else altrove.set(x.id!, b);
      }
      return docs.get(x.id!) || altrove.get(x.id!);
    };
    const parte = (n: number) => pdfDiPagina(l, n);   // allineamento R5 2: la conversione unica di app.js
    const testo = async (n: number) => { if (chiuso) throw new Error('Interrotto.'); const x = parte(n); if (!x) return ''; const d = await doc(x.f); return Array.isArray(d) ? d[n - x.base - 1] || '' : TestoPdf.pagina(d, n - x.base, 'righe'); };
    try {
      if (!p0) throw new Error('nessun PDF');
      await caricaFontiStudio();
      const v = l.indice || [], m = l.mappa && l.mappa.tratti.length ? l.mappa : null, primo = errori(v)[0];
      const prova = await testo(Math.max(1, Math.min(tot || 1, m && primo ? MappaPagine.aPdf(m, primo.da) ?? 1 : primo ? primo.da : 1)));
      const esegui = async (leggi: (n: number) => Promise<string>) => {
        const sc = m ? 0 : await scarto(v, leggi, tot || 9999);
        const P: Pagine = { leggi, aPdf: st => { const n = m ? MappaPagine.aPdf(m, st) : st + sc; return n != null && n >= 1 && (!tot || n <= tot) ? n : null; },
          aStampata: n => { const s = m ? MappaPagine.aStampata(m, n) : n - sc; const x = parseInt(String(s), 10); return x > 0 ? x : null; },
          passo: k => { if (!chiuso) stato.textContent = 'Leggo le pagine del libro… ' + k + ' lette («Annulla» per fermarmi)'; }, fermo: () => chiuso };
        const ult = tot ? P.aStampata(tot) : null;
        return ripara(v, P, ult);
      };
      let props: Proposta[];
      if (piena(prova)) props = await esegui(testo);
      else {   // scansione: OCR delle sole pagine nelle finestre degli errori
        stato.textContent = 'PDF scansionato: leggo le pagine con l’OCR (la prima volta scarica il motore, ≈ 9 MB)…';
        await caricaChunk('ocr-pdf.js', () => typeof OcrPdf !== 'undefined');
        props = await OcrPdf.con(ocr => esegui(async n => {
          if (chiuso) throw new Error('Interrotto.'); const x = parte(n); if (!x) return ''; const d = await doc(x.f);
          if (Array.isArray(d)) throw new Error('in Claude questo PDF arriva solo come testo salvato, senza le pagine per l’OCR: usa «Ripara errori» nella PWA');
          return ocr(d, n - x.base); }));
      }
      if (chiuso) return;
      const risolte = props.filter(p => p.tipo === 'doppione' || p.nuova != null), sicure = risolte.filter(p => p.sicura).length;
      stato.textContent = !props.length ? 'Nessun errore da riparare.' : plur(props.length, 'errore trovato', 'errori trovati') + ': ' + [sicure ? sicure + ' da applicare' : '', risolte.length - sicure ? (risolte.length - sicure) + ' da verificare' : '', props.length - risolte.length ? (props.length - risolte.length) + ' non trovati' : ''].filter(Boolean).join(', ') + '.';
      scelte = props.map(p => ({ p, c: p.tipo === 'doppione' || p.nuova != null ? h('input', { type: 'checkbox', checked: p.sicura, 'aria-label': riga(p) }) as HTMLInputElement : null }));
      corpo.append(...[h('ul.dx-lista', null, scelte.map(({ p, c }) => h('li' + (c ? '' : '.tenue'), null, h(c ? 'label' : 'div', null, c, h('span', null, h('span', null, riga(p)), h('span.tenue.piccolo', null, p.motivo)))))),
        risolte.length < props.length ? h('p.tenue.piccolo', null, 'Quelli non trovati restano segnati con ⚠: toccali nell’indice per scrivere la pagina a mano.') : null,
        risolte.length ? h('p.tenue.piccolo', null, 'Spunta quelli da correggere e tocca «Applica»: «Annulla» poi rimette l’indice di prima.') : null].filter((x): x is HTMLElement => !!x));
    } catch (e) {
      console.warn('[diagnosi indice]', e);
      if (!chiuso) stato.textContent = 'Non riesco a leggere il PDF del libro: controlla che sia su questo dispositivo o su Drive e riprova.';
    } finally { for (const d of docs.values()) await TestoPdf.chiudi(d); }
  }

  return { errori, cifre, punti, ripara, applica, scarto, apri };
})();
