// 07-preparatutti.ts — 24/12 (N36, richiesta dell'utente): «Prepara tutti per Claude». Una coda di libri della Biblioteca, uno alla volta, con lo stesso
// lavoro del tasto del singolo libro (`prepara`: copia su Drive, testo, blocchi delle figure). La coda sta su questo dispositivo (localStorage) e si
// scrive dopo ogni libro: se iOS chiude l'app si riprende dai rimasti, e ciò che è già su Drive non si rifà. Un libro che non si può preparare non ferma gli
// altri; rete assente, accesso scaduto e Drive pieno fermano la coda, perché fallirebbero tutti.
const PreparaTutti = (() => {
  const CH = 'imc-prepara-claude', PAUSE = [2000, 8000, 30000];
  type Coda = { resta: string[]; tot: number; err: [string, string, string][]; /** perché è ferma */ ferma?: string; /** libro fermo per la rete l'ultima volta */ rete?: string };
  let segue: unknown, c: Coda | null = null, gira = false, basta = false, passo = ''; const conti = new Map<string, { l: LibroRec[]; n: number }>();
  let privata = false;   // la memoria non si può scrivere: la coda resta solo qui, e non si rilegge
  const leggi = () => { if (!privata) try { c = JSON.parse(localStorage.getItem(CH) || 'null') as Coda | null; } catch (_) { /* privata o rovinata */ } }; leggi();
  const scrivi = () => { try { if (c) localStorage.setItem(CH, JSON.stringify(c)); else localStorage.removeItem(CH); } catch (_) { privata = true; } };
  const libro = (id: string) => Stato.prendi<LibroRec>(id), nome = (id: string) => libro(id)?.nome || 'Libro eliminato';
  /** Motivo a parole di un errore; `f` = vale per tutti, la coda si ferma; `r` = passa da sé, si riprova. Decide il tipo o il codice in testa al messaggio, mai parole
   *  cercate in tutta la frase (24/12, D): c'è il nome del file, e «Capitolo 401.pdf» diceva «Accedi di nuovo» e teneva ferma la coda. */
  function motivo(e: unknown): { t: string; f?: boolean; r?: boolean } {
    const t = String((e as Error)?.message || e), n = (e as Error)?.name || '', k = +(/^[a-z ]+\(?(\d{3})\b/i.exec(t)?.[1] || 0);
    if (n === 'Altrove' || t.startsWith('PDF locale')) return { t: 'È solo su un altro dispositivo: preparalo da lì' };
    if (k === 401 || /^(NOLOGIN|Accedi a Google)/.test(t)) return { t: 'Accedi di nuovo a Google, poi tocca «Riprendi».', f: true };
    if (k === 403 && /storage ?quota/i.test(t)) return { t: 'Drive è pieno: libera spazio, poi tocca «Riprendi».', f: true };
    if (k === 429 || k === 403 && /\brate|ratelimit|quota/i.test(t)) return { t: 'Drive chiede di aspettare: riprova tra qualche minuto.', f: true, r: true };
    if (!navigator.onLine || k > 499 || /^(Timeout|Abort|Network)Error$/.test(n) || /^(Failed to fetch|Load failed|NetworkError|network error|The (network|internet))/i.test(t)) return { t: 'La rete si è interrotta.', f: true, r: true };
    if (n === 'PasswordException') return { t: 'PDF protetto da password' };
    if (/^(Invalid|Missing)PDF/.test(n)) return { t: 'Il file non è un PDF leggibile' };
    if (k) return { t: k === 403 ? 'Non hai il permesso di leggere questo file su Drive.' : k === 404 ? 'Non c’è più su Drive' : 'Drive ha rifiutato il file (errore ' + k + ').' };
    return { t: t.slice(0, 120) };
  }
  /** 17/12 (richiesta dell'utente): «Prepara per Claude» in chiaro e con gli errori a vista (24/12 da copia-pdf.js). Ogni PDF: copia su Drive se è solo sul
   *  dispositivo, testo salvato (quello che leggono giornata, quiz e lettore in Claude), oltre 9 MB i blocchi delle figure. */
  async function fai(l: LibroRec, passo: (s: string) => void): Promise<void> {
    await caricaFontiDrive();
    const conta = (s: string) => (x = 0, t = 0) => passo(s + '… ' + (t ? Math.round(x / t * 100) + '%' : ''));   // quanto manca, se la grandezza è nota
    const ps = l.pdf.filter(p => p.id), conPezzi = () => caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined');
    for (const [i, p0] of ps.entries()) {
      const nome = '«' + p0.nome + '»' + (ps.length > 1 ? ' (' + (i + 1) + '/' + ps.length + ')' : ''), qui = p0.id!.startsWith('locale-');
      if (qui && !p0.drive) {
        const su = conta('Copio ' + nome + ' su Drive'); su();
        await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined');
        await CopiaPdf.copiaUno(l, p0.id!, su).catch(e => { if (!/^\w+: PDF locale/.test(e)) throw e; });
      }
      const p = libro(l.id)?.pdf.find(x => x.id === p0.id) || p0, id = qui ? p.drive : p.id;
      if (!id) throw Object.assign(new Error(nome + ' è solo su un altro dispositivo: preparalo da lì.'), { name: 'Altrove' });
      const m = await Drive.api('files/' + id, { query: { fields: 'modifiedTime,size' } }) as { modifiedTime?: string; size?: string };
      if (!m.modifiedTime) throw new Error('Drive non dà la versione di ' + nome + '.');
      const f = { id, modificato: m.modifiedTime }, byte = +(m.size || 0), grande = byte > 9e6;
      // 17/12: testo di questa versione già su Drive → niente seconda lettura (minuti per un libro grande); i blocchi servono solo oltre i 9 MB
      const gia = (await FontiStudioDrive.leggibili([{ ...l, pdf: [{ ...p, drive: id, driveModificato: f.modificato, byte: 0 }] }])).n === 1;
      await segna(l, p.id!, { driveModificato: f.modificato, byte });   // senza ridisegno: l'avanzamento resta a vista
      if (!gia || grande && !await conPezzi().then(() => PdfPezzi.completi(f, byte))) {
        // 24/12 (D): di un PDF del dispositivo si usano i byte che ci sono già (stanno in cache con la loro versione). Prima si riscaricava da Drive appena copiato. N40: uno grande si legge a intervalli, mai intero (WebKit, 160 MB: 900 → 670 MB)
        const b = (await PdfCache.blob(p.id!, p.versione, conta('Scarico ' + nome)))!;
        let testo = gia;
        if (!gia) { passo('Leggo il testo di ' + nome + '…'); const k = 'drv:' + id + '@' + f.modificato, t = await (grande ? conPezzi().then(() => PdfPezzi.testo(b, k)) : TestoPdf.tutte(async () => b, k, 'eol')); testo = t.some(x => x.trim()); await FontiStudioDrive.salvaTesto(f, t); }
        if (grande) { passo('Preparo le figure di ' + nome + '…'); await conPezzi().then(() => PdfPezzi.prepara(f, b, '', true, true)); await segna(l, p.id!, { figure: f.modificato }); }
        if (!testo) throw new Error('Scansione senza testo: quiz e lezioni non la leggono.');
      } else if (grande) await segna(l, p.id!, { figure: f.modificato });
    }
    Stato.notifica();
  }
  async function segna(l: LibroRec, id: string, x: Partial<PdfLibro>) {
    const r = libro(l.id), q = r?.pdf.find(q => q.id === id);
    if (r && q && JSON.stringify({ ...q, ...x }) !== JSON.stringify(q)) await Stato.salva({ ...r, pdf: r.pdf.map(y => y === q ? { ...q, ...x } : y) }, true);   // salva solo se cambia
  }
  /** Tutti i PDF del libro sono pronti nella loro versione: testo e, oltre 9 MB, figure (una ricerca sola). */
  const pronto = (l: LibroRec) => caricaFontiDrive().then(() => FontiStudioDrive.leggibili([l])).then(r => r.di > 0 && r.n === r.di);
  /** Un PDF alla volta in memoria: la coda, il tasto del singolo libro, il sottofondo dopo «Aggiungi» e la copia su Drive prendono lo stesso turno, in ordine d'arrivo. */
  function prepara(l: LibroRec, p: (s: string) => void = () => undefined): Promise<void> { p('Aspetto la copia su Drive…'); return Schermo.turno(() => { p('Preparo…'); return fai(libro(l.id) || l, p); }); }
  const attendi = (ms: number) => new Promise(r => setTimeout(r, ms));
  async function uno(l: LibroRec): Promise<void> {
    for (let i = 0; ; i++) try { return await prepara(l, t => { passo = t.replace(/( di)? «[^»]*»/, ''); mostra(); }); }
      catch (e) { if (!motivo(e).r || i >= PAUSE.length || basta) throw e; passo = 'Non risponde, riprovo tra poco…'; mostra(); await attendi(PAUSE[i]); }
  }
  /** 24/12 (D): una scheda sola per volta (due insieme facevano file doppi su Drive). `prima` cambia la coda dopo averla riletta: un'altra scheda può averla portata avanti. */
  function lavora(prima?: () => void): Promise<void> {
    if (gira) { prima?.(); mostra(); return Promise.resolve(); }
    const f = () => { leggi(); prima?.(); return Schermo.durante(corri()); }, L = navigator.locks;
    return L ? L.request(CH, { ifAvailable: true }, async k => { if (k) await f(); else avviso('La preparazione va già avanti in un’altra scheda dell’app.', 7000); }) as Promise<void> : f();
  }
  async function corri(): Promise<void> {
    if (!c) return;
    gira = true; basta = false; delete c.ferma; mostra();
    try {
      while (c && c.resta.length && !basta) {
        const id = c.resta[0], l = libro(id); passo = 'Preparo…'; mostra();
        try { if (l) await uno(l); }
        catch (e) {
          const m = motivo(e); console.warn('[PreparaTutti]', nome(id), e);
          // la rete cade due volte sullo stesso libro: si passa oltre, se no la coda non andrebbe più avanti
          if (m.f && !(m.r && c.rete === id)) { c.ferma = m.t; if (m.r) c.rete = id; break; }
          c.err.push([id, nome(id), m.t]);
        }
        c.resta.shift(); delete c.rete; scrivi();
      }
      if (c && basta) c.ferma = 'L’hai fermata tu.';
    } catch (e) { if (c) c.ferma = motivo(e).t; }
    gira = false; conti.clear();
    if (c && !c.resta.length && !c.err.length) { avviso(c.tot === 1 ? '1 libro pronto per Claude.' : c.tot + ' libri pronti per Claude.', 7000); c = null; }
    scrivi(); mostra(); if (UI.scheda === 'biblioteca') disegna();
  }
  /** Aggiunge libri alla coda (nessun doppione) e la fa partire. */
  function avvia(ids: string[]): void {
    if (serveGoogle()) return;
    void lavora(() => {
      if (!c || !c.resta.length) c = { resta: [], tot: 0, err: [] };
      const nuovi = ids.filter(id => !c!.resta.includes(id)); c.resta.push(...nuovi); c.tot += nuovi.length; c.err = c.err.filter(x => !ids.includes(x[0])); scrivi();
    });
  }
  const via = () => { c = null; conti.clear(); scrivi(); mostra(); disegna(); };
  const fatti = () => c!.tot - c!.resta.length - c!.err.length, ora = () => c!.tot - c!.resta.length + 1 + ' di ' + c!.tot;
  const tasto = (t: string, f: () => void, pieno = false) => h('button.btn' + (pieno ? '' : '.neutro'), { type: 'button', onclick: f }, t);
  function dentro(): Figlio[] {
    if (!c) return [];
    if (gira) return [h('b', null, ora() + ' · «' + nome(c.resta[0]) + '»'), h('div.tenue.piccolo', { role: 'status' }, basta ? 'Mi fermo appena finito questo.' : passo),
      h('progress', { max: c.tot, value: c.tot - c.resta.length, 'aria-label': 'Libri preparati', style: { width: '100%', accentColor: 'var(--accento)' } }), h('p.tenue.piccolo', null, 'Tieni l’app aperta e lo schermo acceso. Se si chiude, riprende da qui.'),
      h('div.bottoni', null, h('button.btn.neutro', { type: 'button', disabled: basta, onclick: () => { basta = true; mostra(); } }, 'Ferma'))];
    const err = c.err.map(([, n, t]) => h('div.voce-lista', null, h('span.voce-corpo', null, h('span.voce-titolo', null, n), h('span.voce-sotto', null, t))));
    if (c.resta.length) return [h('b', null, 'Preparazione interrotta'), c.ferma ? h('div.piccolo', null, c.ferma) : null, h('p.tenue.piccolo', null, fatti() + (fatti() === 1 ? ' pronto, ' : ' pronti, ') + c.resta.length + (c.resta.length === 1 ? ' rimasto' : ' rimasti') + '. Quelli pronti non si rifanno.'), ...err,
      h('div.bottoni', null, tasto('Riprendi (' + c.resta.length + ')', () => { if (!serveGoogle()) void lavora(); }, true), tasto('Lascia stare', via))];
    return [h('b', null, fatti() + (fatti() === 1 ? ' pronto' : ' pronti') + ' per Claude, ' + c.err.length + ' no'), ...err,
      h('div.bottoni', null, tasto(c.err.length === 1 ? 'Riprova questo' : 'Riprova questi ' + c.err.length, () => { avvia(c!.err.map(x => x[0])); }, true), tasto('Chiudi', via))];
  }
  /** La pillola apre la cartella del primo libro rimasto, dove c'è il riquadro con «Riprendi»: in cima alla Biblioteca può non esserci. */
  async function porta(): Promise<void> {
    vai('biblioteca'); await caricaBibliotecaUI(); await caricaChunk('cartelle-viste.js', () => typeof CartelleViste !== 'undefined'); await caricaChunk('biblioteca-pagina.js', () => typeof BibliotecaPagina !== 'undefined');
    if (c) { Object.assign(BibliotecaPagina.stato, { vista: 'tutti', cerca: '', libro: '', qui: Cartelle.di(c.resta[0] || '') }); disegna(); }
  }
  /** Ridisegna il riquadro e, mentre lavora o se è interrotta, la pillola. Dove c'è il riquadro la nasconde lo stile: tolta da qui, uscendo dalla cartella non tornava. */
  function mostra(): void {
    if (c?.resta.length && !gira && !c.resta.some(id => libro(id)?.pdf.some(p => p.id))) { c = null; scrivi(); }   // eliminati tutti i rimasti: niente da riprendere
    const q = document.querySelector<HTMLElement>('[data-prepara-tutti]');
    if (q && c) { svuota(q); q.append(...dentro().filter(Boolean) as Node[]); }
    let p = document.querySelector<HTMLElement>('[data-prepara-pillola]'); const si = c && (gira || c.resta.length);
    if (!si) { p?.remove(); return; }
    if (!p) { segue ||= Stato.ascolta(mostra); p = h('button.audio-pillola.coda-sottofondo', { type: 'button', 'data-prepara-pillola': '', onclick: () => void porta() }, h('span.audio-giro'), h('span.audio-stato')); impila(p); }
    p.classList.toggle('lavora', gira); const t = gira ? 'Per Claude · ' + ora() : 'Preparazione interrotta · ' + c!.resta.length + (c!.resta.length === 1 ? ' rimasto' : ' rimasti');
    p.querySelector('.audio-stato')!.textContent = t; p.setAttribute('aria-label', t + '. Apre la cartella.');
  }
  /** Riquadro della cartella aperta: la coda, se c'è; se no il tasto col numero dei libri da preparare (una ricerca sola su Drive, ricordata). */
  function riquadro(libri: LibroRec[]): HTMLElement {
    const q = h('section.card.bib-claude', { 'data-prepara-tutti': '' });
    queueMicrotask(mostra);
    if (c) return q;
    const ls = libri.filter(l => l.pdf.some(p => p.id)), k = ls.map(l => l.id + l.pdf.map(p => (p.id || '') + p.driveModificato + p.figure)).join(); q.hidden = true;
    // 24/12 (D): il conto sta nel riquadro che lo mostra. Prima era uno solo: con la ricerca di una cartella in ritardo il tasto dell'altra preparava i libri della prima
    const metti = (x: { l: LibroRec[]; n: number }) => { if (c) return; q.hidden = false;
      if (!x.l.length) { q.className = 'tenue piccolo'; q.textContent = 'Tutti pronti per Claude.'; return; }
      const n = x.l.length, gia = x.n - n;
      svuota(q); q.append(h('div.bottoni', null, tasto('Prepara tutti per Claude (' + n + ')', () => avvia(x.l.map(l => l.id)), true)),
        h('p.tenue.piccolo', null, (gia ? (gia === 1 ? '1 è già pronto. ' : gia + ' sono già pronti. ') : '') + 'Copia i PDF su Drive e ne salva il testo: in Claude si leggono anche oltre 10 MB.')); };
    const noto = conti.get(k);
    if (noto) metti(noto);
    else if (ls.length && Drive.collegato) void caricaFontiDrive().then(() => FontiStudioDrive.leggibili(ls)).then(r => { const x = { l: r.mancano, n: r.di }; conti.set(k, x); metti(x); }, e => console.warn('[PreparaTutti]', e));
    return q;
  }
  return { avvia, riquadro, mostra, pronto, libro: (l: LibroRec, p?: (s: string) => void) => Schermo.durante(prepara(l, p)) };
})();
