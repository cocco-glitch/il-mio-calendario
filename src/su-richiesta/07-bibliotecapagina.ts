// 07-bibliotecapagina.ts — v0.73 (Biblioteca come scheda principale, chunk biblioteca-pagina.js, alla prima apertura).
// Pagina intera secondo il riferimento «Biblioteca intelligente»: barra laterale (Tutti, Recenti, Preferiti, dispositivo,
// Drive, cartelle, cestino), ricerca, righe per libro e dettaglio del libro (Panoramica, File e parti, Indice,
// Collegamenti). Ogni azione dichiara l'ambito: nella lista agisce sui libri interi, nel dettaglio sui singoli file.
// Stesso archivio del foglio di «Crea piano» (record `libro`): nessuna seconda copia dei dati.

const BibliotecaPagina = (() => {
  const S = { vista: 'tutti', qui: '', filtro: '', lez: '', cerca: '', libro: '', tab: 'panoramica', scelti: new Set<string>(), file: new Set<string>(), seleziona: false, subito: '',
    msg: null as null | { t: string; annulla?: () => Promise<void>; ferma?: () => void } };
  let radice: HTMLElement | null = null;
  const norm = (s: string) => String(s || '').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase();
  // U-050: un PDF «locale-…» viaggia col libro su tutti i dispositivi, i byte no: dove mancano è «su un altro dispositivo»
  const assenti = new Set<string>(), altrove = (p: PdfLibro) => !!p.id && assenti.has(p.id);
  const locale = (p: PdfLibro) => !!p.id && p.id.startsWith('locale-') && !assenti.has(p.id), suDrive = (p: PdfLibro) => !!p.id && !p.id.startsWith('locale-');
  const attivi = () => Biblioteca.libri().filter(l => !l.deleted && (l.pdf || []).length > 0);
  const cartellaDi = (l: LibroRec) => Cartelle.nome(Cartelle.di(l.id)), aCartelle = () => S.vista === 'tutti' && !S.cerca.trim();
  const pagine = (l: LibroRec) => l.pdf.reduce((s, p) => s + (p.pagine || 0), 0);
  const plur = (n: number, uno: string, piu: string) => n + ' ' + (n === 1 ? uno : piu);
  function dove(l: LibroRec): string {
    // 24/12 (D): «+ Drive» solo se ogni PDF ha la sua copia. Una copia che può essere della versione vecchia (6g.1.aa) non conta finché non è riparata
    const loc = l.pdf.some(locale), tutti = l.pdf.every(p => suDrive(p) || p.drive && !copiaDubbia(p));
    return loc ? 'Su questo dispositivo' + (tutti ? ' + Drive' : '') : l.pdf.some(suDrive) ? 'Su Drive' : l.pdf.some(altrove) ? 'Su un altro dispositivo' : 'Solo metadati';
  }
  const sotto = (l: LibroRec) => [l.pdf.length + ' PDF', pagine(l) ? pagine(l) + ' pagine' : '', dove(l)].filter(Boolean).join(' · ');
  const conCestino = () => Biblioteca.libri().filter(l => !l.deleted && (l.pdfCestino || []).length > 0);
  const vecchi = () => Array.from(Stato.rec.values()).filter(r => r.type === 'libro' && r.deleted) as LibroRec[];

  function voci(): Array<[string, string, number | null]> {
    const a = attivi();
    const n = conCestino().reduce((s, l) => s + l.pdfCestino!.length, 0) + vecchi().length;
    return [['tutti', 'Biblioteca', null], ['libri', 'Tutti i libri', a.length], ['recenti', 'Recenti', null], ['preferiti', 'Preferiti', a.filter(l => l.preferito).length],
      // «Studio unico»: le lezioni stanno in Studio › Materiali; qui solo quelle di un libro, dalla sua Panoramica
      ...(studioNuovo() && S.vista !== 'lezioni' ? [] : [['lezioni', 'Lezioni', Stato.tutti<LezioneRec>('lezione').filter(x => !x.deleted && x.schermate?.length).length] as [string, string, number]]), ['cestino', 'Nel cestino', n]];
  }
  const titoloVista = () => { const v = voci().find(x => x[0] === S.vista); return S.vista === 'tutti' && S.qui ? Cartelle.nome(S.qui) : v ? v[1] : 'Biblioteca'; };
  /** Ogni parola cercata è nel testo. */
  const trova = (t: string) => !S.cerca || norm(S.cerca).split(/\s+/).every(w => norm(t).includes(w));
  function filtra(): LibroRec[] {
    const v = S.vista;
    let ls = attivi().filter(l => trova([l.nome, cartellaDi(l), nomeMateria(l.materia), l.materia, ...l.pdf.map(p => p.nome), ...(l.indice || []).map(x => x.capitolo)]   /* U-165 */.join(' ')));
    if (v === 'preferiti') ls = ls.filter(l => l.preferito);
    else if (aCartelle()) ls = ls.filter(l => Cartelle.di(l.id) === S.qui);
    if (v === 'libri' && S.filtro) ls = ls.filter(l => l.pdf.some(S.filtro === 'drive' ? suDrive : locale));
    if (v === 'recenti') return ls.sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0)).slice(0, 12);
    return ls.sort((a, b) => (a.nome || '').localeCompare(b.nome || '', 'it', { numeric: true }));   // «Lecture 2» prima di «Lecture 10», come cartelle e mazzi
  }

  const ridisegna = () => { if (radice && radice.isConnected) disegna(); };
  const avvisa = (t: string, annulla?: () => Promise<void>) => { S.msg = { t, annulla }; ridisegna(); };
  /** Come `avvisa`, dopo una scrittura: il messaggio dice il vero, «Annulla» resta. */
  const fatto = (t: string, annulla?: () => Promise<void>) => { const prima = S.msg; let m: typeof S.msg = null; seSalvato(x => { if (S.msg !== (m || prima)) return; if (m) m.t = x; else m = S.msg = { t: x, annulla }; ridisegna(); }, t); };
  /** Cestino reversibile: `ids` per libro; i riferimenti didattici restano, «Annulla» rimette tutto com'era. */
  async function cestina(perLibro: Map<string, Set<string>>, descr: string): Promise<void> {
    const qui = S.qui;
    const scritti = Array.from(perLibro, ([lid, ids]) => { const l = Stato.prendi<LibroRec>(lid); return l && Stato.salva(BibliotecaUI.cestinaPdf(l, ids, Date.now())); });
    fatto(descr + ' nel cestino. Si possono ripristinare; i file su Drive non si toccano.', async () => {
      const rimessi = Array.from(perLibro, ([lid, ids]) => { let l = Stato.prendi<LibroRec>(lid); ids.forEach(id => { l = l && BibliotecaUI.ripristinaPdf(l, id); }); return l && Stato.salva(l); });
      S.qui = qui; fatto('Ripristinati.'); await Promise.all(rimessi);
    });
    await Promise.all(scritti);
  }
  async function cestinaLibri(ids: Iterable<string> = [...S.scelti]): Promise<void> {
    const m = new Map<string, Set<string>>(); let n = 0;
    for (const id of ids) { const l = Stato.prendi<LibroRec>(id); if (l) { const f = l.pdf.filter(p => p.id).map(p => p.id!); n += f.length; m.set(id, new Set(f)); } }
    fine(); await cestina(m, plur(m.size, 'libro', 'libri') + ' (' + plur(n, 'PDF', 'PDF') + ')');
  }
  const btn = (t: string, fn: () => unknown, eti?: string) => h('button.btn.neutro', { type: 'button', 'aria-label': eti || null, onclick: () => { Promise.resolve(fn()).catch((e: any) => avvisa('Errore: ' + (e && e.message || e))); } }, t);

  /** 04/12 (A5): il modulo sta in BibliotecaUI, unico per pagina e foglio «📚 Biblioteca». */
  function aggiungi(): void {
    const d = S.vista === 'tutti' ? S.qui : '', m = BibliotecaUI.moduloAggiungi(Cartelle.materia(d), d, (a, t) => { m.stato.textContent = t; if (a.ids.length) void legami().then(() => Legami.dopo(a.ids)).catch(e => console.warn('[Legami]', e));
      const ids = attivi().filter(l => l.pdf.some(p => a.ids.includes(p.id!))).map(l => l.id);   // 24/12 (N36): appena aggiunti, si preparano da qui
      m.el.querySelector('[data-aggiunti]')?.remove(); if (ids.length && !IN_ARTEFATTO) m.stato.after(h('div.bottoni', { 'data-aggiunti': '' }, btn('Preparali per Claude', () => { f.chiudi(); return prepara(ids); }))); });
    const f = foglio({ titolo: 'Aggiungi materiali', etichettaSalva: 'Fatto', senzaBozza: true, salva: () => undefined, corpo: h('div.modulo', null, m.el) });
  }

  /** 24/12 (N36): la coda «Prepara tutti per Claude» (prepara-tutti.js), dalla cartella, dai libri selezionati e dopo «Aggiungi». */
  const conPrepara = () => caricaChunk('prepara-tutti.js', () => typeof PreparaTutti !== 'undefined');
  const prepara = (ids: string[]) => conPrepara().then(() => { PreparaTutti.avvia(ids); fine(); ridisegna(); });
  function perClaude(ls: LibroRec[]): HTMLElement {
    const r = () => PreparaTutti.riquadro(ls); if (typeof PreparaTutti !== 'undefined') return r();
    const d = h('div'); void conPrepara().then(() => { if (d.isConnected) d.replaceWith(r()); }, () => undefined); return d;
  }
  /** 24/12 (voce dell'utente: 37 PDF in una cartella, molti da togliere): «Seleziona tutti (N)» / «Togli tutti (N)» come nel selettore di Drive. Vale solo per ciò che si vede. */
  const tutti = (vis: string[], scelti: Set<string>) => { const via = vis.every(x => scelti.has(x));
    return h('button.btn-testo', { type: 'button', onclick: () => { if (scelti === S.scelti) S.seleziona = true; for (const x of vis) if (via) scelti.delete(x); else scelti.add(x); ridisegna(); } }, (via ? 'Togli' : 'Seleziona') + ' tutti (' + vis.length + ')'); };
  const menuLibro = (l: LibroRec): (VoceLungo | null)[] => [l.pdf[0] ? { t: 'Leggi', ic: 'documento', f: () => leggi(l, l.pdf[0]) } : null, { t: 'Sposta in…', ic: 'cartella', f: () => CartelleViste.sposta([l.id], K()) },
      { t: 'Seleziona', ic: 'spunta', f: () => { S.seleziona = true; S.scelti.add(l.id); ridisegna(); } },
      { t: l.preferito ? 'Togli dai preferiti' : 'Aggiungi ai preferiti', ic: 'stella', f: () => void Stato.salva({ ...l, preferito: !l.preferito }).then(ridisegna) },
      // 17/12 (allineamento del tasto): apre la Panoramica e avvia «Prepara per Claude», che resta anche lì
      IN_ARTEFATTO || !l.pdf.some(p => p.id) ? null : { t: 'Prepara per Claude', ic: 'nuvola', f: () => { S.subito = l.id; apri(l, 'panoramica'); } },
      { t: 'Nel cestino…', ic: 'cestino', pericolo: true, f: () => void chiedi('Spostare nel cestino?', [{ testo: 'Nel cestino', valore: '1', pericolo: true }], l.nome).then(s => { if (s) void cestinaLibri([l.id]); }) }];
  function rigaLibro(l: LibroRec): HTMLElement {
    const c = h('input', { type: 'checkbox', 'aria-label': 'Seleziona il libro ' + l.nome, checked: S.scelti.has(l.id),
      onchange: () => { if (c.checked) S.scelti.add(l.id); else S.scelti.delete(l.id); ridisegna(); } }) as HTMLInputElement;
    // 09/12 (U-178): le caselle compaiono solo selezionando («Seleziona» in testata o tenendo premuto un libro), non su ogni riga
    return h('div.bib-riga' + (S.libro === l.id ? '.attivo' : ''), { 'data-ogg': l.id }, selezione() ? c : null,
      lungo(h('button.bib-apri', { type: 'button', onclick: () => apri(l, 'panoramica') },
        h('span.bib-icona', { 'aria-hidden': 'true' }, 'PDF'),
        h('span.bib-testo', null, h('span.bib-tit', null, (l.preferito ? '★ ' : '') + l.nome), h('span.bib-sotto', null, (aCartelle() ? '' : 'in ' + cartellaDi(l) + ' · ') + sotto(l) + Biblioteca.capitolo(l, S.cerca)))),
        // 06/12 (⭐ tasti multifunzione): scorciatoie del libro; ognuna resta raggiungibile dal dettaglio o dalla selezione
        () => menuLibro(l), l.nome));
  }
  const C: CtxViste = { btn: (t, f, e) => btn(t, f, e), locale, ridisegna: () => ridisegna(), vecchi, conCestino, msg: t => { S.msg = { t }; }, libro: l => apri(l, 'panoramica'), menu: () => menuViste(), st: S };
  const K = (): CtxCartelle => ({ qui: S.qui, vai, avvisa: fatto, libri: attivi }), vai = (id: string) => { S.vista = 'tutti'; S.cerca = ''; S.filtro = ''; S.qui = id; S.libro = ''; fine(); S.msg = null; ridisegna(); };
  const selezione = () => S.seleziona || S.scelti.size > 0, fine = () => { S.scelti.clear(); S.seleziona = false; };
  function apri(l: LibroRec, tab: string): void { S.libro = l.id; S.tab = tab; S.file.clear(); S.msg = null; ridisegna(); }
  const scegli = (k: string, lez = '') => { S.vista = k; S.filtro = ''; if (k === 'tutti') S.qui = ''; S.lez = lez; S.libro = ''; fine(); S.msg = null; ridisegna(); };
  /** D5.3 (dal 04/12 per tutti): le viste stanno in un menu sul titolo. */
  const menuViste = () => CartelleViste.titolo(titoloVista(), voci(), S.vista === 'tutti' && S.qui ? '' : S.vista, scegli);
  const nascosti = (ls: LibroRec[]) => S.scelti.size - ls.filter(l => S.scelti.has(l.id)).length;
  const cestinaScelti = async (ls: LibroRec[]) => { const via = nascosti(ls); if (!via || await chiedi('Spostare nel cestino ' + plur(S.scelti.size, 'libro', 'libri') + '?',
    [{ testo: 'Nel cestino', valore: '1', pericolo: true }], plur(via, 'non è visibile', 'non sono visibili') + ' in questo elenco.')) await cestinaLibri(); };
  const trovate = () => Cartelle.tutte().filter(c => trova(c.nome));
  function centro(): HTMLElement {
    if (S.qui && !Cartelle.cartella(S.qui)) S.qui = '';
    // L-C (21/12): «Lezioni» e «Nel cestino» stanno in biblioteca-viste.js, caricato alla scelta della vista
    if (S.vista === 'cestino' || S.vista === 'lezioni') { const d = h('section.bib-centro'), k = S.vista;
      void viste().then(() => { if (!d.isConnected) return; const s = k === 'cestino' ? BibliotecaViste.cestino(C) : BibliotecaViste.vistaLezioni(C); s.prepend(CartelleViste.percorso(K(), false) || ''); d.replaceWith(s); }, (e: unknown) => avviso(String((e as Error)?.message || e)));
      return d; }
    const ls = filtra(), n = S.scelti.size, k = K(), dentro = aCartelle(), nomi = dentro || !S.cerca.trim() || S.vista !== 'tutti' ? undefined : trovate();
    const riq = dentro || nomi ? CartelleViste.riquadri(k, nomi) : null;
    const via = nascosti(ls);   // scelti ma nascosti dalla ricerca o dal filtro
    const sel = n ? h('div.bib-sel', { role: 'region', 'aria-label': 'Libri selezionati' }, h('b', null, plur(n, 'libro selezionato', 'libri selezionati') + (via ? ', ' + plur(via, 'non visibile qui', 'non visibili qui') : '')),
      btn('Sposta in…', () => CartelleViste.sposta([...S.scelti], K(), fine), 'Sposta ' + plur(n, 'libro', 'libri') + ' in…'),
      IN_ARTEFATTO ? null : btn('Prepara per Claude', () => prepara([...S.scelti]), 'Prepara ' + plur(n, 'libro', 'libri') + ' per Claude'),
      btn('Nel cestino', () => cestinaScelti(ls), 'Metti nel cestino ' + plur(n, 'libro', 'libri'))) : null;
    const conta = h('span.tenue.piccolo', null, S.vista === 'libri' ? CartelleViste.filtro(S, ridisegna) : null, plur(ls.length, 'libro', 'libri'), selezione() && ls.length ? [' · ', tutti(ls.map(l => l.id), S.scelti)] : null, ls.length || n ? ' · ' : null,   // 15/12: il punto fuori dal pulsante, con lo spazio
      ls.length || n ? h('button.btn-testo', { type: 'button', 'aria-pressed': String(selezione()), onclick: () => { if (selezione()) fine(); else S.seleziona = true; ridisegna(); } }, selezione() ? 'Fine' : 'Seleziona') : null);
    return h('section.bib-centro', { 'aria-label': titoloVista(), 'data-qui': dentro ? S.qui : null },
      CartelleViste.percorso(k, dentro),
      h('div.bib-intesta', null, h('h2', null, menuViste()), dentro ? CartelleViste.testa(k) : conta),
      riq, dentro && ls.length ? h('div.bib-intesta', null, conta) : null, dentro && ls.length && !n && !IN_ARTEFATTO ? perClaude(ls) : null,
      ls.length ? h('div.bib-lista', null, ls.map(rigaLibro)) : riq ? null : S.cerca ? vuoto('Nessun materiale trovato per «' + S.cerca + '».') : attivi().length ? vuoto(dentro ? 'Qui non c’è ancora niente. Tieni premuto un libro e scegli «Sposta in…», oppure tocca «＋ Aggiungi».' : 'Nessun libro in questa vista.') : vuoto('Tocca «＋ Aggiungi» per i PDF dal dispositivo o da Drive.', 'Biblioteca vuota'),
      sel);
  }
  /** Dove il libro è usato: passi del percorso (pagine confermate, letture) ed elementi salvati che citano i suoi file. */
  /** Un solo calcolo per «Usato da» e per il riquadro «Studio» (allineamento 06/12): i piani AI sono gli elementi `pacchetto` con origine ai_neuro. */
  const scheda = (t: string, ...c: Figlio[]) => h('div.bib-scheda', null, h('b', null, t), ...c);
  const vociMappa = (l: LibroRec): VoceLungo[] => [{ t: 'Apri la mappa del libro', ic: 'mappa', f: () => apriMappaLibro(l.id) },
    { t: 'Ricostruisci a memoria', ic: 'matita', sotto: 'I concetti sbagliati vanno nel ripasso', f: () => apriMappaLibro(l.id, true) },
    { t: 'Mappa dai concetti dei quiz', ic: 'quiz', sotto: 'Già colorata: rosso = da studiare', f: () => apriMappaConcetti(l.id) },
    { t: 'Nuova mappa vuota sul libro', ic: 'piu', f: () => apriMappa(undefined, { titolo: l.nome, libro: l.id }) }];
  /** D (06/12): dal libro si arriva al piano e ai quiz dell'esame senza passare da Studio; da G-2 con «Prepara la giornata». I piani sono quelli di «Usato da» (`usi`). */
  function studioDelLibro(l: LibroRec, piani: PkPianoAI[]): Figlio[] {
    const p = piani[piani.length - 1];
    // NB-2 → blocco 3 (14/12): la mappa del libro è un record 'mappa' che si apre nell'editor; ⭐ tasti multifunzione: tenuto premuto
    const mappa = (l.indice || []).length ? lungo(h('button.btn.neutro', { type: 'button', 'data-bib': 'mappa', onclick: () => apriMappaLibro(l.id) }, icona('mappa', 18), 'Mappa del libro'),
      () => vociMappa(l), 'Mappa del libro') : null;
    // 24/12 (N53, ok dell'utente): un libro che nessun piano usa dice a quali argomenti serve (legami.js), al posto di «Nessun piano usa ancora questo libro»
    if (!p) return [conLegami(() => Legami.scheda(l)), mappa && scheda('Studio', h('div.bib-azioni', null, mappa))];
    return [scheda('Studio', h('span', null, 'Piano: ' + p.titolo + (piani.length > 1 ? ' (e altri ' + (piani.length - 1) + ')' : '')),
      h('div.bib-azioni', null, tastoGiornata(p.id, { 'data-bib': 'prepara' }),   // G-2 (16/12, scelta dell'utente): lo stesso tasto del piano in Studio
        h('button.btn.neutro', { type: 'button', 'data-bib': 'piano', onclick: () => PianiAI.apri(l.id) }, 'Crea un altro piano'), mappa))];
  }
  const viste = () => caricaChunk('biblioteca-viste.js', () => typeof BibliotecaViste !== 'undefined');
  const legami = () => Promise.all([viste(), caricaChunk('legami.js', () => typeof Legami !== 'undefined')]);
  const conLegami = (r: () => HTMLElement): HTMLElement => { if (typeof Legami !== 'undefined' && typeof BibliotecaViste !== 'undefined') return r(); const d = h('div'); void legami().then(() => { if (d.isConnected) d.replaceWith(r()); }, () => undefined); return d; };
  const conMappa = () => conMappaConcetti();   // funzione, non costante: i test Node caricano il chunk senza app.js
  /** Allineamento 2 (10/12): segni di padronanza nella scheda Indice, con lo stesso calcolo della mappa (chunk caricato una volta, poi ridisegno). */
  let padPronta = false;
  const padDi = (l: LibroRec): Map<number, string> | null => {
    if (padPronta && typeof MappaConcetti !== 'undefined') return MappaConcetti.padronanza(l);
    if (!padPronta) { padPronta = true; void conMappa().then(ridisegna, () => undefined); }
    return null;
  };
  /** U-204 resto: pagine confermate a mano su una versione del PDF che non c'è più (MappaLibro.sospendi): si riprendono o si scartano. */
  const conSospese = (l: LibroRec, f: (r: LibroRec) => LibroRec) => void caricaFontiStudio()   // MappaLibro con MappaPagine
    .then(async () => { const r = Stato.prendi<LibroRec>(l.id); if (r && r.sospesa) { await Stato.salva(f(r)); ridisegna(); } }, () => avviso('Non disponibile: controlla la connessione.'));
  function sospese(l: LibroRec): HTMLElement | null {
    const n = l.sospesa ? l.sospesa.ancore.length : 0;
    return n ? scheda('Pagine sospese', h('span', null, plur(n, 'pagina confermata', 'pagine confermate') + ' a mano sulla versione precedente del PDF ' + (n === 1 ? 'è sospesa: riprendila' : 'sono sospese: riprendile') + ' se la numerazione non è cambiata.'),
      h('div.bib-azioni', null, h('button.btn.neutro', { type: 'button', onclick: () => conSospese(l, r => MappaLibro.riprendi(r)) }, 'Riprendi'),
        h('button.btn.pericolo', { type: 'button', onclick: () => void chiedi('Scartare le pagine sospese?', [{ testo: 'Scarta', valore: '1', pericolo: true }], 'Le pagine della versione nuova restano quelle misurate.').then(x => { if (x) conSospese(l, r => MappaLibro.scarta(r)); }) }, 'Scarta'))) : null;
  }
  /** 17/12 (richiesta dell'utente): «Pronto per Claude» a parole e, nella PWA, il tasto che lo prepara (PreparaTutti.libro). */
  function claude(l: LibroRec): HTMLElement | null {
    if (!l.pdf.some(p => p.id)) return null;
    const st = h('span', { role: 'status', 'data-stato-claude': '' }, 'Controllo…'), cp = conPrepara;
    const b = IN_ARTEFATTO ? null : h('button.btn.neutro', { type: 'button', 'data-prepara-claude': '', onclick: async () => {
      if (serveGoogle()) return; b!.disabled = true;
      try { await cp(); await PreparaTutti.libro(l, s => { st.textContent = s; }); st.textContent = '✓ Pronto per Claude'; avviso('«' + l.nome + '» è pronto per Claude.'); }
      catch (e) { st.textContent = 'Non preparato: ' + (e instanceof Error ? e.message : e); } finally { b!.disabled = false; }
    } }, 'Prepara per Claude') as HTMLButtonElement;
    if (b && S.subito === l.id) { S.subito = ''; queueMicrotask(() => b.click()); }
    void cp().then(() => PreparaTutti.pronto(l)).then(ok => { if (st.textContent === 'Controllo…') st.textContent = ok ? '✓ Pronto per Claude'
      : IN_ARTEFATTO ? 'Non ancora: nella PWA apri questo libro e tocca «Prepara per Claude».' : 'Da preparare: in Claude i PDF oltre 10 MB si leggono solo così.'; }, () => { st.textContent = 'Stato non disponibile.'; });
    return scheda('Claude', st, b);
  }
  function versione(l: LibroRec): HTMLElement {   // U-095: id e impronte in un dettaglio, non nella vista
    const prec = l.pdf.flatMap(p => p.precedenti || []).length;
    return scheda('Versione', ...l.pdf.map(p => h('span.bib-sotto', null, p.nome + ' · ' + (locale(p) ? 'copia su questo dispositivo' : altrove(p) ? 'su un altro dispositivo' : p.driveModificato ? 'su Drive dal ' + new Date(p.driveModificato).toLocaleDateString('it') : 'su Drive'))),
      prec ? h('span.bib-sotto', null, plur(prec, 'versione precedente conservata', 'versioni precedenti conservate')) : null,
      h('details.bib-sotto', null, h('summary', null, 'Dettagli tecnici'), l.id, ...l.pdf.map(p => p.versione ? ' · ' + p.nome + ' ' + p.versione.slice(0, 8) : '')));
  }
  function panoramica(l: LibroRec): HTMLElement {
    const u = BibliotecaUI.usiLibro(l);
    return h('div.bib-schede', null,
      indiceVecchio(l) ? scheda('Da ricontrollare', h('span', null, AVVISO_VERSIONE), h('button.btn-testo', { type: 'button', onclick: () => { S.tab = 'indice'; ridisegna(); } }, 'Vai all’indice')) : null,
      sospese(l),
      claude(l),
      ...studioDelLibro(l, u.piani),
      BibliotecaUI.lezioniDi(l, () => scegli('lezioni', l.id)),
      scheda('Cartella', h('span', null, Cartelle.percorso(Cartelle.di(l.id)).map(c => c.nome).join(' › ') || 'Biblioteca'), h('button.btn-testo', { type: 'button', onclick: () => CartelleViste.sposta([l.id], K()) }, 'Sposta in…')),   // 15/12: nome e materia sono già nella testata
      // U-189: un PDF senza id non è su Drive: è solo il nome salvato
      scheda('Disponibilità', h('span', null, dove(l)), h('span.bib-sotto', null, l.pdf.filter(locale).length + ' file sul dispositivo · ' + l.pdf.filter(suDrive).length + ' file su Drive' + (l.pdf.some(p => !p.id) ? ' · ' + plur(l.pdf.filter(p => !p.id).length, 'file non salvato', 'file non salvati') : ''))),
      versione(l),
      scheda('Usato da', h('span', null, u.passi.length || u.elementi.length ? [u.passi.length ? plur(u.passi.length, 'passo', 'passi') + ' del percorso' : '', u.elementi.length ? plur(u.elementi.length, 'elemento salvato', 'elementi salvati') : ''].filter(Boolean).join(' · ') : 'Ancora nessuno strumento'),
        u.passi.length || u.elementi.length ? h('button.btn-testo', { type: 'button', onclick: () => { S.tab = 'collegamenti'; ridisegna(); } }, 'Vedi i collegamenti') : null));
  }
  const leggi = (l: LibroRec, p: PdfLibro, n?: number) => void caricaFontiStudio().then(() => caricaChunk('lettore.js', () => typeof Lettore !== 'undefined')).then(() => Lettore.apri(l, p, n), () => avviso('Lettore non disponibile: controlla la connessione.'));
  /** 04/12: argomento dell'indice → lettore alla sua pagina (pagina PDF dalla mappa; libro diviso in parti: la parte giusta). */
  const apriA = (l: LibroRec, pag: PaginaStampata) => apriLibroA(l, pag);   // blocco 3: una sola funzione, anche per la linguetta «p. N» delle mappe
  function fileParti(l: LibroRec): HTMLElement {
    const ids = l.pdf.flatMap(p => p.id || []), n = ids.filter(id => S.file.has(id)).length;
    return h('div.bib-lista', null,
      h('p.tenue.piccolo', null, 'Qui le azioni valgono per i singoli file: gli altri PDF del libro restano dove sono.', ids.length > 1 ? [' ', tutti(ids, S.file)] : null),
      l.pdf.map((p, i) => {
        const c = h('input', { type: 'checkbox', 'aria-label': 'PDF ' + p.nome, disabled: !p.id, checked: !!p.id && S.file.has(p.id),
          onchange: () => { if (c.checked) S.file.add(p.id!); else S.file.delete(p.id!); ridisegna(); } }) as HTMLInputElement;
        const stato = h('span.bib-sotto', null, [p.pagine ? p.pagine + ' pagine' : '', p.segmentoDa ? 'parte ' + (i + 1) + ' dal p. ' + p.segmentoDa : '', locale(p) ? 'Su questo dispositivo · impronta ' + (p.versione || '').slice(0, 8) : altrove(p) ? 'Su un altro dispositivo' : 'Su Drive',
          (p.precedenti || []).length ? plur(p.precedenti!.length, 'versione precedente', 'versioni precedenti') : ''].filter(Boolean).join(' · '));
        if (locale(p)) void PdfCache.presente(p.id + '@' + p.versione).then(ok => { if (ok === false) stato.textContent += ' · ⚠ non più in cache: aggiungilo di nuovo'; });
        return h('label.bib-file', null, c, h('span.bib-icona', { 'aria-hidden': 'true' }, 'PDF'), h('span.bib-testo', null, h('span.bib-tit', null, p.nome), stato),
          p.id ? h('button.btn.neutro.bib-leggi', { type: 'button', 'aria-label': 'Leggi ' + p.nome, onclick: (e: Event) => { e.preventDefault(); leggi(l, p); } }, 'Leggi') : null);
      }),
      n ? h('div.bib-sel', { role: 'region', 'aria-label': 'File selezionati' }, h('b', null, plur(n, 'file selezionato', 'file selezionati')),
        btn('🗑 Nel cestino', async () => { const ids = new Set([...S.file].filter(id => l.pdf.some(p => p.id === id))); S.file.clear(); await cestina(new Map([[l.id, ids]]), ids.size + ' file' + ' di «' + l.nome + '»'); }, 'Metti nel cestino ' + n + ' file')) : null,
      (l.pdfCestino || []).length ? h('p.tenue.piccolo', null, plur(l.pdfCestino!.length, 'file di questo libro è', 'file di questo libro sono') + ' nel cestino.', ' ', h('button.btn-testo', { type: 'button', onclick: () => { S.vista = 'cestino'; S.libro = ''; ridisegna(); } }, 'Apri il cestino')) : null);
  }
  /** 04/12: estrae l'indice dai PDF del libro (chunk biblioteca.js); «Annulla» rimette le voci di prima. */
  let estraendo = false;
  async function estrai(l: LibroRec, b: HTMLButtonElement): Promise<void> {
    // 04/12 (blocco su iPad): una sola estrazione alla volta, avanzamento e «Interrompi» nel messaggio della pagina
    if (estraendo) { avviso('Sto già estraendo un indice: aspetta o tocca «Interrompi».'); return; }
    const prima = l.indice, era = JSON.stringify(prima); estraendo = true; b.disabled = true; b.setAttribute('aria-busy', 'true'); b.textContent = 'Estraggo…';
    let v: VoceIndice[] = [], fermo = false, errore = '';
    const testo = (t: string) => 'Estraggo l’indice di «' + l.nome + '»: ' + t;
    S.msg = { t: testo('apro il PDF…'), ferma: () => { fermo = true; const m = document.querySelector('.bib-msg span'); if (m) m.textContent = 'Mi fermo dopo questa pagina…'; } }; ridisegna();
    const ctl = { fermo: () => fermo, passo: (t: string) => { const m = document.querySelector('.bib-msg span'); if (m && !fermo) m.textContent = testo(t); } };
    try { v = await Biblioteca.estraiIndice(l, ctl); } catch (e) { if (!fermo) { console.warn('[biblioteca] indice', e); errore = e instanceof Error ? e.message : String(e); } } finally { estraendo = false; }
    if (fermo) { S.msg = { t: 'Estrazione interrotta: l’indice di prima non è cambiato.' }; ridisegna(); return; }
    const q = Stato.prendi<LibroRec>(l.id);   // 28/12: eliminato, o indice cambiato durante la lettura
    if (!q || !v.length && JSON.stringify(q.indice) !== era) { S.msg = null; ridisegna(); if (q) avviso('L’indice è cambiato intanto: resta com’è.', 6000); else nonCe('libro'); return; }
    const c = v.length ? IndiceArgomenti.controlla(v) : null, dubbi = c ? c.dubbie.size + c.doppie.size + c.mancanti.length : 0;
    if (v.length) { fatto('Indice estratto: ' + plur(v.length, 'argomento', 'argomenti') + ' salvati sul libro.' + (dubbi ? ' Restano voci con ⚠: tocca «Ripara errori» per sistemarle.' : ''), prima && prima.length ? rimettiIndice(l.id, prima) : undefined); return; }
    S.msg = errore ? { t: (navigator.onLine === false ? 'Sei offline: ' : '') + 'non sono riuscito a leggere il PDF (' + errore + '). L’indice di prima non è cambiato: riprova.' }
      : { t: 'Non ho trovato un indice con i numeri di pagina nelle prime e nelle ultime pagine del PDF.' };
    ridisegna();
  }
  /** «Annulla» sull'indice: solo se è ancora quello scritto adesso (25/12: può essere cambiato su un altro dispositivo). Test: test/fogli_altrove.py */
  function rimettiIndice(id: string, prima: VoceIndice[]): () => Promise<void> {
    const dopo = copiaDi(Stato.prendi<LibroRec>(id)!);
    return async () => { if (!disfaRec(id, { ...dopo, indice: prima } as LibroRec, dopo, true, false)) annullatoTranne(); S.msg = null; ridisegna(); };
  }
  /** 04/12: pagina di un argomento scritta a mano (voce ⚠ o «Correggi una pagina»), con «Annulla». */
  async function correggi(l: LibroRec, i: number): Promise<void> {
    const x = (l.indice || [])[i]; if (!x) return;
    const r = await chiedi('Pagina di «' + x.capitolo + '»', [{ testo: 'Salva', valore: '' }], 'Il numero stampato sul libro, come nell’indice (es. 35 o xii).', String(x.pagina));
    if (r == null) return;
    const q = Stato.prendi<LibroRec>(l.id); if (!q) { nonCe('libro'); return; }   // 25/12: l'indice di adesso, non quello di quando si è aperto il dialogo
    const prima = q.indice || []; if (prima[i]?.capitolo !== x.capitolo || prima[i].pagina !== x.pagina) { cambiatoAltrove([x.capitolo]); return; }
    const t = r.trim(), e = IndiceArgomenti.controllaPagina(prima, i, t); if (e) return avviso(e);   // U-166
    const nuovo = prima.slice(); nuovo[i] = { ...x, pagina: /^\d+$/.test(t) ? +t : t };
    const scritto = Stato.salva({ ...q, indice: nuovo });
    fatto('«' + x.capitolo + '» ora comincia a p. ' + t + '.', rimettiIndice(l.id, prima));
    await scritto;
  }
  /** 04/12: «Ripara errori» (chunk diagnosi-indice.js): solo le voci sbagliate, cercate nelle pagine vere del PDF. */
  const ripara = (l: LibroRec) => void caricaChunk('diagnosi-indice.js', () => typeof DiagnosiIndice !== 'undefined').then(() => DiagnosiIndice.apri(l, (prima, n) =>
    fatto('Indice riparato: ' + plur(n, 'correzione applicata', 'correzioni applicate') + '.', rimettiIndice(l.id, prima))), () => avviso('Riparazione non disponibile: controlla la connessione.'));
  const IX = { l: '', cerca: '', solo: false, corr: false };
  function indice(l: LibroRec): HTMLElement {
    const v = l.indice || [], c = IndiceArgomenti.controlla(v), fonti: Record<string, string> = { auto: 'calcolata in automatico', mano: 'scritta a mano', indice: 'dall’indice del libro', nessuna: 'nessuna' };
    const pdf = l.pdf.some(p => p.id), vecchio = IndiceArgomenti.vecchio(v), dubbi = c.dubbie.size + c.doppie.size, errori = dubbi + c.mancanti.length, vedi = dubbi + c.lunghe.size;
    if (IX.l !== l.id) Object.assign(IX, { l: l.id, cerca: '', solo: false, corr: false });
    if (!vedi) IX.solo = false;
    const pad = v.length ? padDi(l) : null;
    const pp = (i: number) => pagineArgomento(v, i, IndiceArgomenti.fine(v, i), l);
    const lista = () => {
      const parole = norm(IX.cerca).split(/\s+/).filter(Boolean), righe = v.map((x, i) => i).filter(i => (!IX.solo || c.dubbie.has(i) || c.doppie.has(i) || c.lunghe.has(i)) && parole.every(w => norm(v[i].capitolo).includes(w)));
      return righe.length ? h('ol.bib-indice', null, righe.map(i => {
        const d = c.dubbie.has(i) || c.doppie.has(i), lg = c.lunghe.has(i);
        return h('li' + (d || lg ? '.bib-dubbio' : ''), null, lungo(h('button.bib-arg', { type: 'button', title: d ? 'Pagina fuori ordine: tocca per correggerla' : IX.corr ? 'Correggi la pagina' : lg ? 'Argomento molto lungo: controlla che nell’indice non manchi la voce dopo' : 'Apri nel lettore',
          onclick: () => { if (d || IX.corr) { IX.corr = false; void correggi(l, i); } else apriA(l, v[i].pagina); } },
          h('span', null, pad && MappaConcetti.segno(pad.get(i) as Parameters<typeof MappaConcetti.segno>[0]), v[i].capitolo), h('span.tenue', null, pp(i) + (d ? c.doppie.has(i) ? ' ⚠ ripetuto' : ' ⚠ fuori ordine' : lg ? ' ⚠ ' + c.quante[i] + ' pagine' : ''))),
          // U-056 allineamento 2 (⭐ tasti multifunzione): scorciatoie dell'argomento, ognuna raggiungibile anche dal tocco, da «Quiz» o dal ⋯ dell'indice
          () => MenuLungo.argomento(l, i, () => apriA(l, v[i].pagina), () => void correggi(l, i)), v[i].capitolo),
          // 04/12 (A2): quiz sull'argomento in 2 tocchi
          h('button.btn-testo.bib-quiz', { type: 'button', 'aria-label': 'Quiz su ' + v[i].capitolo, onclick: () => void caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined').then(() => QuizPiano.daVoce(l, i)) }, 'Quiz'));
      })) : h('div.vuoto', null, 'Nessun argomento trovato.');
    };
    let el = lista();
    const menu = tendina('⋯', () => [
      vedi ? { testo: IX.solo ? 'Mostra tutti gli argomenti' : 'Solo da controllare (' + vedi + ')', attiva: IX.solo, azione: () => { IX.solo = !IX.solo; ridisegna(); } } : null,
      { testo: 'Correggi una pagina', attiva: IX.corr, azione: () => { IX.corr = !IX.corr; avviso(IX.corr ? 'Tocca l’argomento da correggere.' : 'Correzione annullata.'); } },
      pdf ? { testo: 'Estrai di nuovo', azione: () => { const b = menu as HTMLButtonElement; void estrai(l, b); } } : null], 'Azioni dell’indice');
    menu.classList.add('bib-indice-menu');
    const cerca = v.length > 20 ? h('input.bib-cerca.bib-indice-cerca', { type: 'search', value: IX.cerca, placeholder: 'Cerca argomento', 'aria-label': 'Cerca argomento', oninput: () => { IX.cerca = cerca!.value; const n = lista(); el.replaceWith(n); el = n; } }) as HTMLInputElement : null;
    return h('div.bib-lista', null, indiceVecchio(l) ? h('p.piccolo', { role: 'status' }, AVVISO_VERSIONE) : null,
      h('p.tenue.piccolo', null, 'Corrispondenza delle pagine: ' + (l.mappa ? fonti[l.fonte] || l.fonte : 'non ancora calcolata (si crea all’estrazione, se il PDF ha i numeri di pagina, o al primo piano)') + (l.ancore && l.ancore.length ? ' · ' + plur(l.ancore.length, 'pagina di riferimento', 'pagine di riferimento') : '') + '.'),
      h('div.bib-intesta', null, h('span.tenue.piccolo', null, v.length ? plur(v.length, 'argomento', 'argomenti') + ': tocca per aprirlo nel lettore.' : 'Estrai l’indice una volta: poi quiz, piani e lettore lo usano senza ricaricare il PDF.'),
        v.length ? menu : h('button.btn.bib-estrai', { type: 'button', disabled: !pdf || undefined, onclick: (e: Event) => void estrai(l, e.currentTarget as HTMLButtonElement) }, 'Estrai indice')),
      vecchio && pdf ? h('p.bib-dubbio.piccolo', null, '⚠ Questo indice ha ancora le voci dei capitoli. ', h('button.btn-testo', { type: 'button', onclick: (e: Event) => void estrai(l, e.currentTarget as HTMLButtonElement) }, 'Estrai di nuovo'), ' per tenere solo gli argomenti.') : null,
      errori ? h('div.bib-dubbio.bib-errori', null, h('span.piccolo', null, '⚠ ' + plur(errori, 'errore', 'errori') + ' nell’indice' + (c.mancanti.length ? ' (manca ' + c.mancanti.slice(0, 3).join(', ') + (c.mancanti.length > 3 ? '…' : '') + ')' : '') + '.'),
        pdf ? h('button.btn.bib-ripara', { type: 'button', onclick: () => ripara(l) }, 'Ripara errori') : null) : null,
      cerca, v.length ? el : h('div.vuoto', null, 'Indice non ancora estratto.'));
  }
  function dettaglio(l: LibroRec): HTMLElement {
    const tabs: [string, string][] = [['panoramica', 'Panoramica'], ['file', 'File'], ['indice', 'Indice'], ['collegamenti', 'Usato da']];   // D5.3: a 360 px le 4 sezioni stanno senza scorrere
    return h('section.bib-dettaglio', { 'aria-label': 'Dettaglio di ' + l.nome },
      h('button.btn-testo.bib-indietro', { type: 'button', onclick: () => { S.libro = ''; ridisegna(); } }, '← ' + titoloVista()),
      h('div.bib-testa', null, h('span.bib-badge', null, 'Libro'),
        h('div', null, h('h2', null, l.nome), h('span.bib-sotto', null, [nomeMateria(l.materia), l.pdf.length + ' file', pagine(l) ? pagine(l) + ' pagine' : ''].filter(Boolean).join(' · '))),
        h('button.btn-ico', { type: 'button', 'aria-label': l.preferito ? 'Togli dai preferiti' : 'Aggiungi ai preferiti', 'aria-pressed': String(!!l.preferito), onclick: () => void Stato.salva({ ...l, preferito: !l.preferito }) }, l.preferito ? '★' : '☆')),
      h('div.segmenti', { role: 'tablist', 'aria-label': 'Sezioni del libro' }, tabs.map(([k, t]) => h('button' + (S.tab === k ? '.attivo' : ''), { type: 'button', role: 'tab', 'aria-selected': String(S.tab === k), onclick: () => { S.tab = k; ridisegna(); } }, t))),
      S.tab === 'file' ? fileParti(l) : S.tab === 'indice' ? indice(l) : S.tab === 'collegamenti' ? BibliotecaUI.collegamenti(l) : panoramica(l));
  }

  const mess = () => S.msg ? h('div.bib-msg', { role: 'status' }, h('span', null, S.msg.t), S.msg.annulla ? btn('↶ Annulla', S.msg.annulla) : null, S.msg.ferma ? btn('Interrompi', S.msg.ferma) : null, h('button.btn-testo', { type: 'button', 'aria-label': 'Chiudi il messaggio', onclick: () => { S.msg = null; ridisegna(); } }, '✕')) : null;
  function disegna(): void {
    const el = radice!, l = S.libro ? Stato.prendi<LibroRec>(S.libro) : undefined;
    if (l && (l.deleted || !l.pdf.length)) S.libro = '';
    for (const id of S.scelti) if (!attivi().some(x => x.id === id)) S.scelti.delete(id);
    if (rami() && typeof RamiBiblioteca !== 'undefined') return RamiBiblioteca.disegna(el);   // N59: layout nuovo, stesse azioni (07-rami7biblioteca.ts)
    svuota(el); el.classList.add('bib', 'bv'); el.classList.toggle('con-dettaglio', !!S.libro);
    const cerca = h('input.bib-cerca', { type: 'search', value: S.cerca, placeholder: 'Cerca…', 'aria-label': 'Cerca nella Biblioteca: titolo, cartella, argomento o file',   // redesign 15/12: il segnaposto lungo era tagliato a 360 px
      oninput: () => { S.cerca = cerca.value; el.querySelector('.bib-centro')?.replaceWith(centro()); } }) as HTMLInputElement;
    const msg = mess();
    const d = l && S.libro ? dettaglio(l) : null; if (d && msg) d.insertBefore(msg, d.children[1]);   // col dettaglio aperto il messaggio (e «Annulla») sta lì: su mobile la colonna è nascosta
    el.append(h('div.bib-colonna', null, h('div.bib-barra', null, cerca, h('button.btn', { type: 'button', onclick: aggiungi }, '＋ Aggiungi')), d ? null : msg, centro()), d || '');
  }
  function monta(el: HTMLElement): void {
    radice = el; disegna(); CartelleViste.gesto(el, K); void legami().then(() => Legami.tutti(), () => undefined);
    const qui = attivi().flatMap(l => l.pdf).filter(p => p.id?.startsWith('locale-') && !assenti.has(p.id));
    void Promise.all(qui.map(p => PdfCache.presente(p.id + '@' + p.versione).then(ok => ok !== false || assenti.add(p.id!)))).then(() => { if (assenti.size && radice === el) disegna(); });
  }

  /** Per il disegno del layout nuovo (N59): una logica sola, due disegni. */
  const parti = { trova, trovate, pagine, dove, selezione, fine, tutti, scegli, apri, aggiungi, prepara, perClaude, cestinaScelti, menuLibro, vociMappa, claude, sospese, versione, mess, viste, indice, fileParti, studioDelLibro, K, C };
  return { monta, filtra, leggi, stato: S, parti };
})();
