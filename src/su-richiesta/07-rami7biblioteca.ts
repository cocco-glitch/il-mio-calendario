// 07-rami7biblioteca.ts — N59 (26/12/2026, sì dell'utente: «il libro si apre sul posto», «sì, va bene la lista»). Chunk biblioteca-rami.js, chiesto da 07-biblioteca.ts a layout nuovo acceso.
// Disegna soltanto: stato, ricerca, selezione, cestino, preparazione, indice e «Annulla» restano in 07-bibliotecapagina.ts (BibliotecaPagina.parti). Tabella: docs/scouting/un-solo-cervello/21-biblioteca.md
const RamiBiblioteca = (() => {
  const { parti: P, stato: S, filtra, leggi } = BibliotecaPagina, { blocco } = RamiPezzi, { vai: entra, libri: attivi } = P.K(), { ridisegna } = P.C;
  /** Fino a otto libri i riquadri della mappa; oltre, mentre si sceglie, o se due titoli cominciano uguale (tagliati nei riquadri non si distinguono), righe a tutta larghezza (utente, 26/12). `MAX` cartelle in cima, le altre in «Altre». */
  const OTTO = 8, MAX = 4;
  /** `sub` = le due viste che la pagina di prima non aveva ('senza' cartella, 'cartelle'); `libro` e `liv` = com'era all'ultimo disegno. */
  const R = { sub: '', libro: '', liv: '', y: 0 }, posti = new Map<string, number>();
  const STILI = `
.rm-bi, .rm-bc { display: flex; flex-direction: column; gap: 12px; min-width: 0; } .rm-bi > .bib-cerca { flex: none; min-height: 48px; }
.rm-tes { display: flex; gap: 8px; } .rm-tes .rm-tronco { flex: 1; min-width: 0; } .rm-tes h2 { font: 500 min(var(--t-4), 26px) / 1.15 var(--font-tit); } .rm-tes > .tendina-btn { height: auto; width: 44px; flex: none; } .rm-tes:has(> .tendina-btn) { padding-left: 52px; }
.rm-bc :is(.rm-rl, .rm-gg) b { hyphens: auto; overflow-wrap:anywhere; display: -webkit-box; -webkit-line-clamp: 4; -webkit-box-orient: vertical; overflow: hidden; } .rm-bc .rm-gg b { font-size: 16px; -webkit-line-clamp: 3; } .rm-bc .on b { -webkit-line-clamp: none; }
.rm-bc .rm-si { display: flex; align-items: center; gap: 4px; flex: none; color: var(--ok); font-weight: 500; } .rm-si svg { width: 16px; height: 16px; } .rm-b .rm-si { position: absolute; right: 12px; top: 12px; }
.rm-cn, .rm-cn > span { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 0 12px; } .rm-cn .btn-testo { min-height: 44px; min-width: 44px; }
.rm-ls { border-radius: 16px; background: var(--sup); box-shadow: var(--ombra); overflow: hidden; } .rm-rl > button { display: flex; align-items: center; gap: 12px; width: 100%; min-height: 56px; padding: 8px 14px; text-align: left; color: inherit; outline-offset: -3px; }
.rm-rl { border-top: 1px solid var(--linea); } .rm-rl .ico { color: var(--accento-testo); } .rm-rl button > span:not(.ico) { flex: 1; min-width: 0; } .rm-rl b { font-weight: 500; } .rm-bc small { font-size: var(--t-1); }
.rm-rl:is(.on, .si) { background: color-mix(in srgb, var(--accento) 16%, var(--sup)); }
.rm-pl { width: 24px; height: 24px; flex: none; display: grid; place-items: center; border-radius: 50%; border: 2px solid var(--muto); color: var(--su-accento); } .si .rm-pl { background: var(--accento); border-color: var(--accento); }
.rm-ls > .rm-lar { padding: 12px 12px 16px; } .rm-ls > .rm-lar::before { display: none; } .rm-bc .rm-pan { --c: var(--accento); }
.rm-bc :is(.bib-scheda, .bib-file, .bib-riga, .bib-claude) { border: 0; box-shadow: var(--ombra); } .rm-bc .rm-pan > .bib-scheda { background: none; padding: 0 4px; box-shadow: none; } .rm-bc .bib-claude { background: color-mix(in srgb, var(--accento) 16%, var(--sup)); }
.bib-claude:has(> .ico) { position: relative; display: grid; grid-template-columns: auto 1fr; align-items: center; gap: 0 12px; padding: 10px 14px; } .bib-claude > .ico { grid-row: 1 / 3; color: var(--accento-testo); }
.rm-bc .bib-claude :is(.bottoni, p) { margin: 0; } .rm-bc .bib-claude > .ico + div .btn { position: static; min-height: 0; padding: 0; background: none; color: inherit; text-align: left; transform: none; } .bib-claude > .ico + div .btn::after { content: ""; position: absolute; inset: 0; }
:root:has(.rm-bi) .testata [aria-label=Cerca] { display: none; }
.rm-sl { position: fixed; z-index: var(--z-menu); left: 8px; right: 8px; bottom: calc(8px + env(safe-area-inset-bottom)); display: flex; gap: 4px; max-width: 560px; margin: auto; padding: 8px; border-radius: 24px; background: color-mix(in srgb, var(--accento) 16%, var(--sup)); box-shadow: var(--elev-3); }
.rm-sl .btn.neutro { flex: 1 1 0; display: flex; flex-direction: column; align-items: center; gap: 2px; min-height: 56px; padding: 4px; background: none; border-radius: 16px; color: inherit; font-size: min(var(--t-1), 16px); font-weight: 500; } .rm-bc:has(> .rm-sl) { padding-bottom: 88px; }
@media (max-width: 899px) { :root:has(.rm-sl) .tabbar { visibility: hidden; } } :root[data-nav=basso]:has(.rm-sl) .tabbar { visibility: hidden; }
.rm-bc .segmenti button { min-height: 44px; } .rm-lato h2 { overflow-wrap:anywhere; } .rm-bc .bib-gruppo-file .bib-file { flex-wrap: wrap; } .rm-bc .bib-gruppo-file .bib-testo { flex: 1 1 200px; }
@media (min-width: 760px) { .rm-bc.rm-lg { display: grid; } .rm-bc .rm-lato { position: sticky; top: 12px; max-height: calc(100dvh - 24px); overflow: auto; padding: 2px; } }`;

  const largo = () => matchMedia('(min-width: 760px)').matches, main = () => document.querySelector('main');
  const pagine = (l: LibroRec) => { const n = P.pagine(l), d = P.dove(l); return (n ? plurale(n, 'pagina', 'pagine') : l.pdf.length + ' PDF') + (/ un /.test(d) ? ', ' + d.toLowerCase() : ''); };   // un PDF che qui manca si dice nell'elenco (avviso, 27/12)
  const riga = (v: string, ic: string, t: string, s: string, f: () => void, cl = '') => h('button.rm-rg' + cl, { type: 'button', 'data-v': v, onclick: f }, icona(ic, 20), h('span', null, h('b', null, t), s ? h('small', null, s) : null), icona('dx', 18));
  const tronco = (t: string, s: string, dopo?: Figlio) => h('div.rm-tes', null, h('div.rm-tronco', null, h('h2', null, t), s ? h('small', null, s) : null), dopo || null);
  const lato = (i: number, n: number) => (i % 2 ? '.dx' : '.sx') + (i >= n - (n % 2 ? 1 : 2) ? '.ultimo' : '');

  // ---------- Pronti per Claude: una ricerca sola su Drive per tutta la Biblioteca ----------
  let chi = '', quando = 0, si = new Set<string>();
  function pronti(): void {
    const ls = attivi().filter(l => l.pdf.some(p => p.id)), k = ls.map(l => l.id + l.pdf.map(p => (p.id || '') + p.driveModificato + p.figure)).join();
    if (!ls.length || !Drive.collegato || k === chi && Date.now() - quando < 30000) return; chi = k; quando = Date.now();
    void caricaFontiDrive().then(() => FontiStudioDrive.leggibili(ls)).then(r => { if (chi !== k) return; const no = new Set(r.mancano.map(l => l.id)), n = new Set(ls.filter(l => !no.has(l.id)).map(l => l.id)); if (n.size === si.size && [...n].every(x => si.has(x))) return; si = n; ridisegna(); }, e => console.warn('pronti', e));
  }
  const segnoPronto = (l: LibroRec) => si.has(l.id) ? h('small.rm-si', null, segnoSpunta(), 'Pronto') : null;

  // ---------- Cartelle e libri ----------
  const conto = (id: string) => { const c = Cartelle.dentro(id).length, n = attivi().filter(l => Cartelle.di(l.id) === id).length; return [c && plurale(c, 'cartella', 'cartelle'), n && plurale(n, 'libro', 'libri')].filter(Boolean).join(', ') || 'Vuota'; };
  function bCartella(x: Cartella, cl: string, dove = false): HTMLElement {
    const e = blocco({ id: 'c|' + x.id, t: x.nome, s: (dove && x.padre ? 'In ' + Cartelle.nome(x.padre) + ', ' : '') + conto(x.id), ic: 'cartella', f: () => entra(x.id), menu: () => CartelleViste.voci(x.id, P.K()) }, cl), t = e.querySelector<HTMLElement>('.rm-apri')!;
    t.dataset.ogg = t.dataset.dest = x.id; return e;
  }
  const tocca = (l: LibroRec) => (e: Event) => {
    const b = e.currentTarget as HTMLElement, r = b.closest('.rm-rl'), chiude = S.libro === l.id;
    if (P.selezione()) { S.seleziona = true; if (!S.scelti.delete(l.id)) S.scelti.add(l.id); }
    else { S.libro = chiude ? '' : l.id; S.tab = 'panoramica'; S.file.clear(); if (r && !largo() && !S.msg) return sulPosto(l, b, r); S.msg = null; }
    ridisegna();
  };
  /** Nella lista cambiano solo il libro che si chiude e quello che si apre: con 300 libri rifarla tutta triplicava l'attesa. */
  function sulPosto(l: LibroRec, b: HTMLElement, r: Element): void {
    const m = main()!, y = b.getBoundingClientRect().top, on = r.parentElement!.querySelector('.on'); R.libro = S.libro;
    if (on) { on.classList.remove('on'); on.firstElementChild!.setAttribute('aria-expanded', 'false'); on.nextElementSibling?.remove(); }
    if (S.libro) { r.classList.add('on'); b.setAttribute('aria-expanded', 'true'); r.after(h('div.rm-lar', null, aperto(l, ''))); }
    m.scrollTop += b.getBoundingClientRect().top - y; if (S.libro) inVista(m);
  }
  const stato = (l: LibroRec) => P.selezione() ? { 'aria-pressed': String(S.scelti.has(l.id)) } : { 'aria-expanded': String(S.libro === l.id) };
  const sotto = (l: LibroRec, dove: boolean) => (dove ? 'In ' + (Cartelle.nome(Cartelle.di(l.id)) || 'nessuna cartella') + ', ' : '') + pagine(l);
  function bLibro(l: LibroRec, cl: string, dove: boolean): HTMLElement {
    const e = blocco({ id: l.id, t: l.nome || 'Senza nome', s: sotto(l, dove), ic: l.preferito ? 'stella' : 'libro', f: tocca(l) as () => void, menu: () => P.menuLibro(l) }, cl + (S.libro === l.id ? '.on' : '')), t = e.querySelector<HTMLElement>('.rm-apri')!;
    t.setAttribute('aria-expanded', String(S.libro === l.id)); t.dataset.ogg = l.id; t.append(segnoPronto(l) || ''); return e;
  }
  const rLibro = (l: LibroRec, dove: boolean) => h('div.rm-rl' + (P.selezione() ? S.scelti.has(l.id) ? '.si' : '' : S.libro === l.id ? '.on' : ''), null, lungo(h('button', { type: 'button', 'data-v': l.id, 'data-ogg': l.id, ...stato(l), onclick: tocca(l) },
    P.selezione() ? h('i.rm-pl', null, S.scelti.has(l.id) ? segnoSpunta() : null) : icona(l.preferito ? 'stella' : 'libro', 20), h('span', null, h('b', null, l.nome || 'Senza nome'), h('small', null, sotto(l, dove))), segnoPronto(l)), () => P.menuLibro(l), l.nome));
  /** I libri, a riquadri o a righe; quello aperto si dirama subito sotto, sul telefono. Le cartelle trovate cercando stanno sempre a riquadri. */
  function libri(ls: LibroRec[], dove = false): HTMLElement | null {
    if (!ls.length) return null; const ap = P.selezione() || largo() ? undefined : ls.find(l => l.id === S.libro);
    if (P.selezione() || ls.length > OTTO || new Set(ls.map(l => l.nome?.slice(0, 24))).size < ls.length) return h('div.rm-ls', null, ls.flatMap(l => l === ap ? [rLibro(l, dove), h('div.rm-lar', null, aperto(l, ''))] : [rLibro(l, dove)]));
    const n = ls.length, out: HTMLElement[] = [], i = ap ? ls.indexOf(ap) : -1;
    ls.forEach((l, j) => { const ult = j >= n - (n % 2 ? 1 : 2), qui = i >= 0 && i >> 1 === j >> 1; out.push(bLibro(l, ult && qui ? j % 2 ? '.dx' : '.sx' : lato(j, n), dove)); if (qui && (j % 2 || j === n - 1)) out.push(h('div.rm-lar' + (ult ? '.fine' : ''), null, aperto(ap!, i % 2 ? '.d' : ''))); });
    return h('div.rm-rami.rm-gg', null, out);
  }
  /** Il libro scomposto: leggere è il primo tasto, sei rami, e lo stato per Claude con le parole di sempre. */
  function aperto(l: LibroRec, cl: string): HTMLElement {
    const na = (l.indice || []).length, tab = (t: string) => () => P.apri(l, t), u = BibliotecaUI.usiLibro(l), uso = u.passi.length + u.elementi.length;
    const nd = (v: string, ic: string, t: string, s: string, f: (b: HTMLElement) => void, manca = false) => h('button.rm-nd' + (manca ? '.manca' : ''), { type: 'button', 'data-v': 'r|' + v, onclick: (e: Event) => f(e.currentTarget as HTMLElement) }, icona(ic, 20), h('span', null, h('b', null, t), h('small', null, s)));
    const primo = l.pdf.find(p => p.id) || l.pdf[0], pag = letto()?.[1] === primo.id ? pagina(primo.id!) : 0;
    const pc = P.claude(l); if (si.has(l.id)) pc?.querySelector('button')?.remove();   // già pronto: rifarlo resta in «Gestisci»
    return h('div.rm-pan' + cl, { role: 'group', 'aria-label': l.nome },
      indiceVecchio(l) ? riga('vecchio', 'avvertenza', 'Da ricontrollare', AVVISO_VERSIONE, tab('indice')) : null, P.sospese(l),
      h('button.btn', { type: 'button', 'data-v': 'leggi', onclick: () => leggi(l, primo) }, icona('libro', 20), pag > 1 ? 'Leggi da pagina ' + pag : 'Leggi'),
      h('div.rm-pet', null, nd('indice', 'appunti', 'Argomenti', na ? na + ', con le pagine' : 'Da estrarre', tab('indice'), !na),
        nd('crea', 'piu', 'Crea', 'Quiz o piano', b => apriMenuLungo(b, [{ t: 'Quiz', ic: 'quiz', sotto: 'Domande da questo libro', f: () => void caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined').then(() => QuizPiano.daLibro(l)) }, { t: 'Piano di studio', ic: 'studio', sotto: 'Dal libro ai giorni', f: () => PianiAI.apri(l.id) }], 'Crea da questo libro')),
        nd('mappa', 'mappa', 'Mappa', na ? 'Capitoli e concetti' : 'Dopo gli argomenti', na ? b => apriMenuLungo(b, P.vociMappa(l), 'Mappa del libro') : tab('indice'), !na),
        nd('usato', 'studio', 'Usato da', uso ? plurale(uso, 'cosa', 'cose') : 'Niente, per ora', tab('collegamenti')), nd('file', 'libri', 'File', plurale(l.pdf.length, 'PDF', 'PDF'), tab('file')),
        nd('gestisci', 'ingranaggio', 'Gestisci', 'Sposta, preferiti', b => apriMenuLungo(b, [{ t: 'Versioni e dettagli', ic: 'documento', f: () => void foglio({ titolo: 'Versioni e dettagli', senzaBozza: true, corpo: P.versione(l) }) }, ...P.menuLibro(l).filter(v => v && v.t !== 'Leggi') as VoceLungo[]], l.nome))),
      pc, h('small', null, P.dove(l)));
  }

  // ---------- Riprendi: il libro letto per ultimo, solo su questo dispositivo (07-lettore.ts) ----------
  const memoria = (k: string) => { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (_) { return null; } };
  const letto = () => memoria('imc-lettore-libro') as [string, string] | null, pagina = (id: string) => Number(memoria('imc-lettore-pagina')?.[id]) || 1;
  function riprendi(): HTMLElement | null {
    const x = letto(), l = x && attivi().find(b => b.id === x[0]), p = l && l.pdf.find(f => f.id === x[1]);
    return p ? riga('riprendi', 'libro', 'Riprendi ' + l!.nome, 'Da pagina ' + pagina(p.id!), () => leggi(l!, p), '.pre') : null;
  }

  // ---------- I livelli ----------
  /** Il titolo, da dove si viene e come ci si torna, il contenuto e i libri che si vedono. */
  /** Senza `t` e `da` è la cima, «Biblioteca». */
  type Liv = { k: string; t?: string; da?: string; su?: () => void; corpo: Figlio[]; ls?: LibroRec[] };
  const cima = () => { R.sub = ''; P.scegli('tutti'); }, sub = (x: string) => () => { P.scegli('tutti'); R.sub = x; ridisegna(); };
  const mappaCartelle = (cs: Cartella[], dove = false) => h('div.rm-rami.rm-gg', null, cs.map((x, i) => bCartella(x, lato(i, cs.length), dove)));
  const claude = (ls: LibroRec[]) => P.selezione() || IN_ARTEFATTO || !ls.length ? null : P.perClaude(ls);
  const nuovaCartella = () => riga('nuova', 'piu', 'Nuova cartella', '', () => void CartelleViste.nuova(S.qui, P.K()));
  function contoRiga(ls: LibroRec[]): HTMLElement | null {
    if (!ls.length && !S.scelti.size) return null; const sel = P.selezione(), n = S.scelti.size, via = n - ls.filter(l => S.scelti.has(l.id)).length;
    return h('div.rm-cn', null, h('span', { role: 'status' }, sel ? plurale(n, 'scelto', 'scelti') + (via ? ', ' + plurale(via, 'non visibile qui', 'non visibili qui') : '') : S.vista === 'recenti' ? 'Gli ultimi ' + ls.length : 'In ordine di nome'),
      h('span', null, sel && ls.length ? P.tutti(ls.map(l => l.id), S.scelti) : null, h('button.btn-testo', { type: 'button', 'data-v': 'sel', onclick: () => { if (sel) P.fine(); else { S.libro = ''; S.seleziona = true; } ridisegna(); } }, sel ? 'Fine' : 'Seleziona')));
  }
  function barraScelti(ls: LibroRec[]): HTMLElement {
    const b = (ic: string, t: string, f: () => unknown) => { const e = P.C.btn(t, f) as HTMLButtonElement; e.disabled = !S.scelti.size; e.prepend(icona(ic, 22)); return e; };
    return h('div.rm-sl', { role: 'group', 'aria-label': 'Libri scelti' }, b('cartella', 'Sposta in…', () => CartelleViste.sposta([...S.scelti], P.K(), P.fine)), IN_ARTEFATTO ? null : b('nuvola', 'Prepara', () => P.prepara([...S.scelti])), b('cestino', 'Nel cestino', () => P.cestinaScelti(ls)));
  }
  function radice(): Liv {
    const cs = Cartelle.dentro(''), tutti = attivi(), senza = tutti.filter(l => !Cartelle.di(l.id)).length;
    if (!tutti.length && !cs.length) return { k: '', corpo: [h('section.card', null, vuoto('Aggiungi un PDF: poi lo leggi, ne fai quiz e carte, e Wind lo usa per risponderti.', 'Ancora nessun libro', ['Aggiungi il primo libro', P.aggiungi])), P.C.conCestino().length + P.C.vecchi().length ? riga('cestino', 'cestino', 'Cestino', '', () => P.scegli('cestino')) : null] };
    const pochi = cs.length > MAX + 1 ? cs.slice(0, MAX) : cs, altre = cs.slice(pochi.length), n = pochi.length + +!!altre.length + +!!senza; let i = pochi.length;
    return { k: '', corpo: [riprendi(), tronco('I tuoi libri', [plurale(tutti.length, 'libro', 'libri'), cs.length && plurale(Cartelle.tutte().length, 'cartella', 'cartelle')].filter(Boolean).join(', ')),
      h('div.rm-rami.rm-gg', null, pochi.map((x, j) => bCartella(x, lato(j, n))), altre.length ? blocco({ id: 'altre', t: 'Altre ' + altre.length + ' cartelle', s: altre.map(x => x.nome).join(', '), ic: 'cartella', f: sub('cartelle') }, lato(i++, n)) : null,
        senza ? blocco({ id: 'senza', t: 'Senza cartella', s: plurale(senza, 'libro', 'libri'), ic: 'libro', stile: 'tratteggio', f: sub('senza') }, lato(i, n)) : null), nuovaCartella(),
      studioNuovo() ? null : riga('lezioni', 'ai', 'Lezioni', 'Create in Claude', () => P.scegli('lezioni')),
      h('div.rm-radici', null, ([['libri', 'libri', 'Tutti'], ['recenti', 'sveglia', 'Recenti'], ['preferiti', 'stella', 'Preferiti'], ['cestino', 'cestino', 'Cestino']] as const).map(([v, ic, t]) => h('button', { type: 'button', 'data-v': 'v|' + v, onclick: () => P.scegli(v) }, icona(ic), t)))] };
  }
  const fila = (ls: LibroRec[], dove = false): Figlio[] => [contoRiga(ls), libri(ls, dove)];
  function cartella(): Liv {
    const c = Cartelle.cartella(S.qui)!, ls = filtra(), cs = Cartelle.dentro(S.qui), sel = P.selezione(), [altro] = CartelleViste.testa(P.K());
    return { k: 'c|' + S.qui, t: Cartelle.nome(c.padre), da: Cartelle.nome(c.padre), su: () => entra(c.padre), ls,
      corpo: [tronco(c.nome, conto(S.qui), altro), claude(ls), sel || !cs.length ? null : mappaCartelle(cs),
        ls.length ? fila(ls) : cs.length ? null : vuoto('Qui non c’è ancora niente. Tocca «＋» per aggiungere un libro, o spostane uno da «Gestisci».'), sel ? null : nuovaCartella()] };
  }
  function trovati(): Liv {
    const ls = filtra(), cs = P.trovate(), arg = P.selezione() ? [] : attivi().flatMap(l => (l.indice || []).filter(x => P.trova(x.capitolo)).map(x => [l, x] as const));
    return { k: 'cerca', su: () => { S.cerca = ''; ridisegna(); }, ls, corpo: [tronco('«' + S.cerca.trim() + '»', [cs.length && plurale(cs.length, 'cartella', 'cartelle'), plurale(ls.length, 'libro', 'libri'), arg.length && plurale(arg.length, 'argomento', 'argomenti')].filter(Boolean).join(', ')),
      cs.length && !P.selezione() ? mappaCartelle(cs, true) : null, ...fila(ls, true), arg.slice(0, 12).map(([l, x], i) => riga('a|' + i, 'appunti', x.capitolo, 'Pagina ' + x.pagina + ', ' + l.nome, () => apriLibroA(l, x.pagina))),
      arg.length > 12 ? h('small.tenue', null, 'Altri ' + (arg.length - 12) + ': aggiungi una parola.') : null, ls.length + cs.length + arg.length ? null : vuoto('Niente con questo nome.'),
      riga('ovunque', 'cerca', 'Cerca in tutta l’app', '', () => { UI.q = S.cerca; vai('cerca'); })] };
  }
  const NOMI: Record<string, string> = { senza: 'Senza cartella', cartelle: 'Cartelle', libri: 'Tutti i libri', recenti: 'Recenti', preferiti: 'Preferiti', cestino: 'Cestino', lezioni: 'Lezioni' };
  function elenco(): Liv {
    const v = R.sub || S.vista, base = { k: v, su: cima };
    if (v === 'cestino' || v === 'lezioni') {
      const d = h('div'), C = { ...P.C, menu: () => h('span', null, NOMI[v]) }, l = v === 'lezioni' && S.lez ? Stato.prendi<LibroRec>(S.lez) : undefined; void P.viste().then(() => { if (d.isConnected) d.replaceWith(v === 'cestino' ? BibliotecaViste.cestino(C) : BibliotecaViste.vistaLezioni(C)); }, (e: Error) => avviso(e.message));
      return { ...base, ...(l ? { su: () => { mostra(l); P.apri(l, 'collegamenti'); }, da: l.nome } : {}), corpo: [d] };
    }
    const cs = Cartelle.dentro(''); if (v === 'cartelle') return { ...base, corpo: [tronco(NOMI[v], plurale(cs.length, 'cartella', 'cartelle')), mappaCartelle(cs), nuovaCartella()] };
    const ls = filtra(), posto = (k: string, t: string) => h('button' + (S.filtro === k ? '.attivo' : ''), { type: 'button', role: 'tab', 'data-v': 'f|' + k, 'aria-selected': String(S.filtro === k), onclick: () => { S.filtro = k; ridisegna(); } }, t);
    return { ...base, ls, corpo: [tronco(NOMI[v] || 'Libri', plurale(ls.length, 'libro', 'libri')), v === 'libri' && !P.selezione() ? h('div.segmenti', { role: 'tablist', 'aria-label': 'Dove sono i file' }, posto('', 'Tutti'), posto('dispositivo', 'Dispositivo'), posto('drive', 'Drive')) : v === 'senza' ? claude(ls) : null,
      ...(ls.length ? fila(ls, v !== 'senza') : [vuoto(v === 'preferiti' ? 'Per averne uno: tocca un libro, poi «Gestisci».' : 'Nessun libro qui.')])] };
  }
  /** Dentro un libro: argomenti, file e «Usato da» sono quelli di sempre, uno per volta. */
  function dentro(l: LibroRec): Liv {
    const u = S.tab === 'collegamenti' ? BibliotecaUI.usiLibro(l) : null, t = { indice: 'Argomenti', file: 'File' }[S.tab] || 'Usato da';
    return { k: 'l|' + l.id + S.tab, t, da: l.nome, su: () => P.apri(l, 'panoramica'), corpo: [tronco(l.nome, pagine(l)), S.tab === 'indice' ? P.indice(l) : S.tab === 'file' ? P.fileParti(l) : h('div.rm-bc', null, ...P.studioDelLibro(l, u!.piani), BibliotecaUI.lezioniDi(l, () => P.scegli('lezioni', l.id)), BibliotecaUI.collegamenti(l))] };
  }
  /** Porta dove il libro si vede: chi lo apre da fuori non sa in che cartella sta. */
  const mostra = (l: LibroRec) => { S.vista = 'tutti'; S.cerca = ''; S.filtro = ''; S.qui = Cartelle.di(l.id); R.sub = S.qui ? '' : 'senza'; };
  function livello(): Liv {
    if (S.qui && !Cartelle.cartella(S.qui)) S.qui = ''; if (S.vista !== 'tutti' || S.qui) R.sub = '';
    const l = S.libro ? Stato.prendi<LibroRec>(S.libro) : undefined; if (l && S.tab !== 'panoramica') return dentro(l);
    const v = () => S.cerca.trim() && !/^(cestino|lezioni)$/.test(S.vista) ? trovati() : S.vista !== 'tutti' || R.sub ? elenco() : S.qui ? cartella() : radice();
    if (l && !filtra().some(x => x.id === l.id) || l && S.vista === 'tutti' && !S.qui && !R.sub && !S.cerca) mostra(l); return v();
  }

  // ---------- Disegno ----------
  function testata(x: Liv): void {
    const tit = document.querySelector('.testata-tit'), az = document.querySelector('.testata-azioni'), h1 = tit?.querySelector('h1'); if (UI.scheda !== 'biblioteca' || !tit || !az || !h1) return; h1.textContent = x.t || 'Biblioteca'; h1.tabIndex = -1;
    tit.replaceChildren(x.su ? h('div.rm-su', null, h('button.btn-ico.indietro', { type: 'button', 'aria-label': 'Torna a ' + (x.da || 'Biblioteca'), onclick: x.su }, icona('sx', 20)), h1) : h1);
    if (!az.querySelector('.rm-piu')) az.prepend(h('button.btn-ico.rm-piu', { type: 'button', 'aria-label': 'Aggiungi un libro', onclick: P.aggiungi }, icona('piu')));
  }
  function centro(x: Liv): HTMLElement {
    const l = S.libro && x.ls && !P.selezione() && largo() ? x.ls.find(b => b.id === S.libro) : undefined, c = h('div.rm-bc.bib-centro', { 'data-qui': S.vista === 'tutti' && !R.sub ? S.qui : null }, x.corpo, P.selezione() && x.ls ? barraScelti(x.ls) : null);
    return l ? h('div.rm-bc.rm-lg', null, c, h('div.rm-lato', null, h('h2', null, l.nome), h('p.tenue', null, pagine(l)), aperto(l, ''))) : c;
  }
  let pronta = false;
  function avvia(): void {
    if (pronta) return; pronta = true; RamiGiorno.stili(); document.head.append(h('style', { id: 'rm-stili-b' }, STILI));
    addEventListener('scroll', e => { const m = e.target as Element; if (m.tagName === 'MAIN' && m.querySelector('.rm-bi')) R.y = m.scrollTop; }, true);
    addEventListener('click', e => { if (rami() && (e.target as Element).closest?.('.tabbar button:not(.rm-wind)')) { Object.assign(S, { vista: 'tutti', qui: '', cerca: '', libro: '', filtro: '', tab: 'panoramica' }); R.sub = ''; P.fine(); } }, true);   // dalla barra si riparte dalla cima, come nelle altre aree
  }
  /** Ridisegna tenendo fermo sotto il dito il tasto toccato; cambiando livello si riparte dall'alto, risalendo si torna dov'era. */
  function disegna(el: HTMLElement): void {
    avvia(); const m = main(), att = el.contains(document.activeElement) ? document.activeElement!.closest<HTMLElement>('[data-v]') : null, v = att?.dataset.v, y = att?.getBoundingClientRect().top, nuovo = !el.firstChild, da = nuovo ? R.y : m?.scrollTop || 0, x = livello();
    el.className = 'pagina bib rm rm-bi'; const cerca = h('input.bib-cerca', { type: 'search', 'data-v': 'cerca', value: S.cerca, placeholder: 'Libro o argomento', 'aria-label': 'Cerca nella Biblioteca: titolo, cartella, argomento o file',
      oninput: () => { S.cerca = (cerca as HTMLInputElement).value; const n = livello(), c = el.querySelector('.rm-bc'); R.liv = n.k; c?.replaceWith(centro(n)); testata(n); } });
    el.replaceChildren(...[P.selezione() || S.libro && S.tab !== 'panoramica' || /^(recenti|preferiti|cestino)$/.test(S.vista) ? '' : cerca, P.mess() || '', centro(x)]); testata(x); pronti();
    if (!m || !el.isConnected) { R.liv = x.k; R.libro = S.libro; return; }
    if (x.k !== R.liv) { posti.set(R.liv, da); m.scrollTop = posti.get(x.k) || 0; posti.delete(x.k); R.liv = x.k; if (v) document.querySelector<HTMLElement>('.testata h1')?.focus({ preventScroll: true }); }
    else if (nuovo) m.scrollTop = da;   // l'app ha rifatto tutta la schermata (un salvataggio, la sincronizzazione): si resta dov'eri
    else if (v) { const n = el.querySelector<HTMLElement>('[data-v="' + CSS.escape(v) + '"]'); if (n && y !== undefined) { m.scrollTop += n.getBoundingClientRect().top - y; n.focus({ preventScroll: true }); } }
    if (S.libro !== R.libro) { R.libro = S.libro; if (S.libro) inVista(m); }
  }
  /** Il libro appena aperto: se «Leggi» sta sotto la barra si scorre quanto basta, senza far uscire il titolo. Se si vedono già, niente si muove. */
  function inVista(m: Element): void {
    const t = m.querySelector('.rm-rl.on, .rm-b.on'), b = m.querySelector('.rm-pan [data-v=leggi]'), nav = document.querySelector('.tabbar'); if (!t || !b || !nav) return;
    const su = t.getBoundingClientRect().top - m.getBoundingClientRect().top - 8, giu = largo() ? 0 : b.getBoundingClientRect().bottom + 12 - nav.getBoundingClientRect().top, y = su < 0 || largo() && su > m.clientHeight - 80 ? su : giu > 0 ? Math.min(giu, su) : 0;
    if (y) m.scrollBy({ top: y, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  }
  return { disegna };
})();
