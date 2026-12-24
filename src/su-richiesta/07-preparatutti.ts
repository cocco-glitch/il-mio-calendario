// 07-preparatutti.ts — 24/12 (N36, richiesta dell'utente): «Prepara tutti per Claude». Una coda di libri della Biblioteca, uno alla volta, con lo stesso
// lavoro del tasto del singolo libro (CopiaPdf.preparaLibro: copia su Drive, testo, blocchi delle figure). La coda sta su questo dispositivo (localStorage) e si
// scrive dopo ogni libro: se iOS chiude l'app si riprende dai rimasti, e ciò che è già su Drive non si rifà. Un libro che non si può preparare non ferma gli
// altri; rete assente, accesso scaduto e Drive pieno fermano la coda, perché fallirebbero tutti.
const PreparaTutti = (() => {
  const CH = 'imc-prepara-claude', PAUSE = [2000, 8000];
  type Coda = { resta: string[]; tot: number; err: [string, string, string][]; /** perché è ferma */ ferma?: string; /** libro fermo per la rete l'ultima volta */ rete?: string };
  let c: Coda | null = null, gira = false, basta = false, passo = '', conto: { k: string; l: LibroRec[]; n: number } | null = null;
  try { c = JSON.parse(localStorage.getItem(CH) || 'null') as Coda | null; } catch (_) { /* privata o rovinata */ }
  const scrivi = () => { try { if (c) localStorage.setItem(CH, JSON.stringify(c)); else localStorage.removeItem(CH); } catch (_) { /* privata: la coda vale finché l'app è aperta */ } };
  const libro = (id: string) => Stato.prendi<LibroRec>(id), nome = (id: string) => libro(id)?.nome || 'Libro eliminato';
  const eRete = (t: string) => !navigator.onLine || /Failed to fetch|Load failed|NetworkError|network|Drive 5\d\d|\b(429|50[0234])\b/i.test(t);
  /** Motivo a parole di un errore; `f` = vale per tutti, la coda si ferma. */
  function motivo(e: unknown): { t: string; f?: boolean; r?: boolean } {
    const t = String((e as Error)?.message || e), n = (e as Error)?.name || '';
    if (/NOLOGIN|Accedi a Google|\b401\b/.test(t)) return { t: 'Accedi di nuovo a Google, poi tocca «Riprendi».', f: true };
    if (/quota.*(exceed|super)|storageQuota/i.test(t)) return { t: 'Drive è pieno: libera spazio, poi tocca «Riprendi».', f: true };
    if (eRete(t)) return { t: 'La rete si è interrotta.', f: true, r: true };
    if (/password/i.test(n + t)) return { t: 'PDF protetto da password' };
    if (/InvalidPDF|MissingPDF/i.test(n)) return { t: 'Il file non è un PDF leggibile' };
    if (/\b404\b/.test(t)) return { t: 'Non c’è più su Drive' };
    if (/altro dispositivo|non più in cache/.test(t)) return { t: 'È solo su un altro dispositivo: preparalo da lì' };
    return { t: t.slice(0, 120) };
  }
  const attendi = (ms: number) => new Promise(r => setTimeout(r, ms));
  async function uno(l: LibroRec): Promise<void> {
    for (let i = 0; ; i++) try { return await CopiaPdf.preparaLibro(l, t => { passo = t.replace(/( di)? «[^»]*»/, ''); mostra(); }); }
      catch (e) { if (!motivo(e).r || i >= PAUSE.length || basta) throw e; passo = 'Rete assente, riprovo…'; mostra(); await attendi(PAUSE[i]); }
  }
  async function lavora(): Promise<void> {
    if (gira || !c) return;
    gira = true; basta = false; delete c.ferma; Schermo.tieni('claude'); mostra();
    try {
      await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined');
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
    gira = false; Schermo.tieni('claude', false); conto = null;
    if (c && !c.resta.length && !c.err.length) { avviso(c.tot === 1 ? '1 libro pronto per Claude.' : c.tot + ' libri pronti per Claude.', 7000); c = null; }
    scrivi(); mostra(); if (UI.scheda === 'biblioteca') disegna();
  }
  /** Aggiunge libri alla coda (nessun doppione) e la fa partire. */
  function avvia(ids: string[]): void {
    if (serveGoogle()) return;
    if (!c || !c.resta.length) c = { resta: [], tot: 0, err: [] };
    const nuovi = ids.filter(id => !c!.resta.includes(id)); c.resta.push(...nuovi); c.tot += nuovi.length; c.err = c.err.filter(x => !ids.includes(x[0])); scrivi(); void lavora();
  }
  const via = () => { c = null; conto = null; scrivi(); mostra(); disegna(); };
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
      h('div.bottoni', null, tasto(c.err.length === 1 ? 'Riprova questo' : 'Riprova questi ' + c.err.length, () => { const ids = c!.err.map(x => x[0]); c = null; avvia(ids); }, true), tasto('Chiudi', via))];
  }
  /** Ridisegna il riquadro se è a schermo; altrove, mentre lavora o se è interrotta, la pillola. */
  function mostra(): void {
    const q = document.querySelector<HTMLElement>('[data-prepara-tutti]');
    if (q && c) { svuota(q); q.append(...dentro().filter(Boolean) as Node[]); }
    let p = document.querySelector<HTMLElement>('[data-prepara-pillola]'); const si = !q && c && (gira || c.resta.length);
    if (!si) { p?.remove(); return; }
    if (!p) { p = h('button.audio-pillola.coda-sottofondo', { type: 'button', 'data-prepara-pillola': '', onclick: () => { p!.remove(); vai('biblioteca'); } }, h('span.audio-giro'), h('span.audio-stato')); radice().appendChild(p); }
    p.classList.toggle('lavora', gira); const t = gira ? 'Per Claude · ' + ora() : 'Preparazione interrotta · ' + c!.resta.length + (c!.resta.length === 1 ? ' rimasto' : ' rimasti');
    p.querySelector('.audio-stato')!.textContent = t; p.setAttribute('aria-label', t + '. Tocca per aprire la Biblioteca.');
  }
  /** Riquadro della cartella aperta: la coda, se c'è; se no il tasto col numero dei libri da preparare (una ricerca sola su Drive, ricordata). */
  function riquadro(libri: LibroRec[]): HTMLElement {
    const q = h('section.card.bib-claude', { 'data-prepara-tutti': '' });
    queueMicrotask(mostra);
    if (c) return q;
    const ls = libri.filter(l => l.pdf.some(p => p.id)), k = ls.map(l => l.id + l.pdf.map(p => (p.id || '') + p.driveModificato)).join(); q.hidden = true;
    const metti = () => { if (!conto || c) return; q.hidden = false;
      if (!conto.l.length) { q.className = 'tenue piccolo'; q.textContent = 'Tutti pronti per Claude.'; return; }
      const n = conto.l.length, gia = conto.n - n;
      svuota(q); q.append(h('div.bottoni', null, tasto('Prepara tutti per Claude (' + n + ')', () => avvia(conto!.l.map(l => l.id)), true)),
        h('p.tenue.piccolo', null, (gia ? (gia === 1 ? '1 è già pronto. ' : gia + ' sono già pronti. ') : '') + 'Copia i PDF su Drive e ne salva il testo: in Claude si leggono anche oltre 10 MB.')); };
    if (conto?.k === k) metti();
    else if (ls.length && Drive.collegato) void caricaFontiDrive().then(() => FontiStudioDrive.leggibili(ls)).then(r => { conto = { k, l: r.mancano, n: r.di }; metti(); }, e => console.warn('[PreparaTutti] stato non disponibile', e));
    return q;
  }
  return { avvia, riquadro, mostra };
})();
