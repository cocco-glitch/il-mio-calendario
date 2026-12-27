// 07-cartelleviste.ts — 23/12/2026 (P2 della «Biblioteca a cartelle», bozza provata dall'utente sull'iPad): riquadri delle cartelle, percorso, «Sposta in…». Chunk cartelle-viste.js.
// I dati stanno in 07-cartelle.ts. `data-dest` = dove si può lasciare un materiale trascinato; `data-ogg` = che cosa si solleva (07-trascina.ts).
// Test: test/cartelle_vista.py
interface CtxCartelle { qui: string; vai: (id: string) => void; avvisa: (t: string, annulla?: () => Promise<void>) => void; /** i libri che la Biblioteca mostra */ libri: () => LibroRec[] }

const CartelleViste = (() => {
  const plur = (n: number, uno: string, piu: string) => n + ' ' + (n === 1 ? uno : piu), tra = (s: string) => '«' + s + '»', NO = 'Non annullato: cambiato intanto su un altro dispositivo.';
  /** Cartella disegnata: dentro si intravedono al più tre cose, gialle le cartelle e bianche i libri. Il colore viene dai token (style.css). */
  function figura(cart: number, libri: number): SVGElement {
    const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); s.setAttribute('viewBox', '0 0 84 66'); s.setAttribute('aria-hidden', 'true'); s.classList.add('bc-fig');
    s.innerHTML = '<path class="bc-dietro" d="M6 14a6 6 0 0 1 6-6h18l8 8h34a6 6 0 0 1 6 6v36H6Z"/>' + Array.from({ length: Math.min(3, cart + libri) }, (_, i) => '<rect class="' + (i < cart ? 'bc-sotto' : 'bc-foglio') + '" x="' + (16 + i * 9) + '" y="' + (10 + i * 4) + '" width="34" height="34" rx="3"/>').join('')
      + '<path class="bc-davanti" d="M4 30a5 5 0 0 1 5-5h66a5 5 0 0 1 5 5l-3 28a5 5 0 0 1-5 4H12a5 5 0 0 1-5-4Z"/>'; return s;
  }
  const conto = (id: string, libri: LibroRec[]): [number, number] => [Cartelle.dentro(id).length, libri.filter(l => Cartelle.di(l.id) === id).length];

  /** Apre una cartella; il fuoco va sul titolo, se no da tastiera si ripartiva dall'inizio della pagina. */
  /** La pagina si ridisegna: il fuoco torna sul comando appena usato (26/12: dopo una vista o il filtro andava perso, e da tastiera si ripartiva da capo). */
  const fuoco = (s = '.bv-viste', n = 300): void => { const b = document.querySelector<HTMLElement>('.bib-centro ' + s); if (b) b.focus({ preventScroll: true });
    else if (n && document.activeElement === document.body) requestAnimationFrame(() => fuoco(s, n - 1)); };   // «Nel cestino» e «Lezioni» si disegnano quando arriva il loro pezzo; chi intanto è andato altrove ci resta
  const entra = (c: CtxCartelle, id: string) => { c.vai(id); fuoco(); };
  /** Percorso in alto, fino alla cartella che contiene quella aperta (`dentro` falso, da un'altra vista: fino alla cartella da cui si è partiti): ogni passo porta lì, e ci si può lasciare un materiale. */
  function percorso(c: CtxCartelle, dentro = true): HTMLElement | null {
    if (!c.qui) return null;
    const p = [{ id: '', nome: 'Biblioteca' }, ...Cartelle.percorso(c.qui).slice(0, dentro ? -1 : undefined)];
    const passo = (x: { id: string; nome: string }) => [h('button.btn-testo', { type: 'button', 'data-dest': x.id, onclick: () => entra(c, x.id) }, x.nome), icona('dx', 14)];
    // oltre tre livelli: il primo, «…» con quelli in mezzo, l'ultimo
    return h('nav.bc-perc', { 'aria-label': 'Percorso' }, p.length < 4 ? p.flatMap(passo) : [...passo(p[0]), tendina('…', () => p.slice(1, -1).map(x => ({ testo: x.nome, azione: () => entra(c, x.id) })), 'Livelli in mezzo'), icona('dx', 14), ...passo(p[p.length - 1])]);
  }
  /** Il titolo della pagina è il menu delle viste (07-bibliotecapagina.ts, pieno). */
  function titolo(t: string, l: [string, string, number | null][], ora: string, scegli: (k: string) => void): HTMLElement {
    const b = tendina(t + ' ▾', () => l.map(([k, x, n]) => ({ testo: x + (n != null ? ' · ' + n : ''), attiva: ora === k, azione: () => { scegli(k); fuoco(); } })), 'Vista: ' + t + '. Cambia vista'); b.classList.add('bv-viste'); return b;
  }
  const POSTI: [string, string][] = [['drive', 'Su Drive'], ['dispositivo', 'Su questo dispositivo']];
  /** Solo in «Tutti i libri»: dove sono i file. Acceso si legge e si toglie con la ✕; ogni altra vista lo spegne (D: nel menu del titolo sembrava che le cartelle fossero sparite). */
  function filtro(st: { filtro: string }, rid: () => void): (HTMLElement | string)[] {
    const metti = (k: string) => { st.filtro = k; rid(); fuoco('.bc-filtro'); }, x = POSTI.find(p => p[0] === st.filtro); if (x) return [h('button.btn-testo.bc-filtro', { type: 'button', 'aria-label': 'Togli il filtro ' + x[1], onclick: () => metti('') }, x[1] + ' ✕'), ' · '];
    const b = tendina('Dove sono i file ▾', () => POSTI.map(([k, t]) => ({ testo: t, azione: () => metti(k) })), 'Dove sono i file'); b.classList.add('btn-testo', 'bc-filtro'); return [b, ' · '];
  }
  const voci = (id: string, c: CtxCartelle): VoceLungo[] => [{ t: 'Rinomina', ic: 'matita', f: () => void rinomina(id, c) }, { t: 'Sposta in…', ic: 'cartella', f: () => sposta([id], c) },
    { t: 'Elimina la cartella…', ic: 'cestino', pericolo: true, f: () => void elimina(id, c) }];
  /** Accanto al titolo: «⋯» della cartella aperta (le stesse voci del tocco prolungato sul suo riquadro) e «＋ Cartella». */
  const testa = (c: CtxCartelle) => [c.qui ? tendina('⋯', () => voci(c.qui, c).map(v => ({ testo: v.t, azione: v.f, pericolo: v.pericolo })), 'Cartella ' + Cartelle.nome(c.qui) + ': altro') : null, h('button.btn.neutro.bc-nuova', { type: 'button', onclick: () => void nuova(c.qui, c) }, '＋ Cartella')];
  /** Riquadri: le cartelle dentro quella aperta, o quelle trovate cercando (col posto accanto). */
  function riquadri(c: CtxCartelle, trovate?: Cartella[]): HTMLElement | null {
    const l = trovate || Cartelle.dentro(c.qui), libri = c.libri(); if (!l.length) return null;
    return h('div.bc-griglia', null, l.map(x => { const [n, k] = conto(x.id, libri);
      return lungo(h('button.bc-cart', { type: 'button', 'data-ogg': x.id, 'data-dest': x.id, onclick: () => entra(c, x.id) }, figura(n, k), h('span.bib-tit', null, x.nome),
        h('span.bib-sotto', null, trovate && x.padre ? 'in ' + Cartelle.nome(x.padre) : [n ? plur(n, 'cartella', 'cartelle') : '', k ? plur(k, 'libro', 'libri') : ''].filter(Boolean).join(', ') || 'Vuota')),
        () => [{ t: 'Apri', ic: 'cartella', f: () => entra(c, x.id) }, ...voci(x.id, c)], x.nome); }));
  }

  const nomeDi = (id: string) => Cartelle.cartella(id)?.nome || Stato.prendi<LibroRec>(id)?.nome || '';
  /** Lo spostamento, da «Sposta in…» e dal trascinamento: dice dov'è finito e si annulla. */
  async function fai(ids: string[], dove: string, c: CtxCartelle): Promise<boolean> {
    const m = ids.filter(id => Cartelle.di(id) !== dove).length, f = await Cartelle.sposta(ids, dove); if (!f) return false;
    c.avvisa((ids.length > 1 ? ids.length + ' libri sono' : tra(nomeDi(ids[0])) + ' è') + ' in ' + tra(Cartelle.nome(dove)) + '.', async () => { const n = await f();
      c.avvisa(!n ? NO : n < m ? (n > 1 ? 'Rimessi ' : 'Rimesso ') + n + ' su ' + m + ': ' + (m - n > 1 ? 'gli altri sono stati spostati' : 'l’altro è stato spostato') + ' intanto.' : n > 1 ? 'Rimessi dov’erano.' : 'Rimesso dov’era.'); });
    return true;
  }
  /** «Sposta in…»: l'albero delle cartelle. Una sola strada per libri e cartelle, anche da tastiera (il trascinamento non è mai l'unica: WCAG 2.5.7). */
  function sposta(ids: string[], c: CtxCartelle, dopo?: () => void): void {
    const qui = new Set(ids.map(Cartelle.di)), va = (d: string) => { fg.chiudi(); void fai(ids, d, c).then(() => dopo?.()); };
    const riga = (id: string, n: string, liv: number): HTMLElement => { const gia = qui.size === 1 && qui.has(id);
      return h('button.voce-lista.bc-riga', { type: 'button', style: { '--liv': liv }, disabled: gia || !ids.every(x => Cartelle.puo(x, id)), onclick: () => va(id) }, icona('cartella', 18), h('span.voce-corpo', null, h('span.voce-titolo', null, n), gia ? h('span.voce-sotto', null, 'è già qui') : null)); };
    const giu = (p: string, liv: number): HTMLElement[] => Cartelle.dentro(p).flatMap(x => [riga(x.id, x.nome, liv), ...giu(x.id, liv + 1)]);
    const fg = foglio({ titolo: 'Sposta in…', senzaBozza: true, corpo: h('div', null, h('p.tenue.piccolo', null, ids.length > 1 ? plur(ids.length, 'libro', 'libri') : nomeDi(ids[0])), h('div.gruppo', null, riga('', 'Biblioteca', 0), giu('', 1)),
      h('button.btn.neutro.bc-altra', { type: 'button', onclick: () => void nuova('', c, false).then(id => { if (id) va(id); }) }, 'Nuova cartella…')) });
  }
  async function nuova(dove: string, c: CtxCartelle, dillo = true): Promise<string> {
    const n = (await chiedi('Nuova cartella', [{ testo: 'Crea', valore: '' }], dove ? 'Dentro ' + tra(Cartelle.nome(dove)) + '.' : undefined, ''))?.trim(); if (!n) return '';
    const c0 = Cartelle.dentro(dove).length, id = await Cartelle.crea(n.slice(0, 80), dove);
    if (dillo) c.avvisa(Cartelle.dentro(dove).length > c0 ? 'Cartella ' + tra(n) + ' creata. Per metterci un libro: tienilo premuto, poi «Sposta in…».' : tra(Cartelle.nome(id)) + ' c’è già.'); return id;
  }
  async function rinomina(id: string, c: CtxCartelle): Promise<void> {
    const n = (await chiedi('Rinomina la cartella', [{ testo: 'Salva', valore: '' }], undefined, Cartelle.nome(id)))?.trim(); if (!n || n === Cartelle.nome(id)) return;
    const f = await Cartelle.rinomina(id, n.slice(0, 80)); c.avvisa('Ora si chiama ' + tra(n) + '.', async () => c.avvisa(await f() ? 'Nome di prima.' : NO));
  }
  async function elimina(id: string, c: CtxCartelle): Promise<void> {
    const su = Cartelle.di(id), n = Cartelle.nome(id), [k, l] = conto(id, c.libri());
    if (k + l && await chiedi('Eliminare la cartella ' + tra(n) + '?', [{ testo: 'Elimina la cartella', valore: '1', pericolo: true }], 'I libri non si eliminano: ' + [k ? plur(k, 'cartella', 'cartelle') : '', l ? plur(l, 'libro', 'libri') : ''].filter(Boolean).join(' e ') + ' in ' + tra(Cartelle.nome(su)) + '.') !== '1') return;
    const x = Cartelle.elimina(id); if (!rami()) await x;   // layout di oggi: si esce a scrittura finita, come sempre
    if (c.qui === id) c.vai(su); const f = await x;   // nel nuovo subito (la scrittura è già partita): dopo, chi intanto è andato altrove veniva riportato qui
    c.avvisa('Cartella ' + tra(n) + ' eliminata' + (k + l ? '. Il contenuto è in ' + tra(Cartelle.nome(su)) : '') + '.', async () => c.avvisa(await f() ? 'Cartella rimessa.' : NO));
  }
  /** Il trascinamento arriva appena la pagina c'è; se non arriva resta «Sposta in…». */
  const gesto = (el: HTMLElement, c: () => CtxCartelle) => void caricaChunk('trascina.js', () => typeof Trascina !== 'undefined').then(() => { if (el.isConnected) Trascina.monta(el, c); }, () => undefined);
  return { gesto, titolo, filtro, percorso, riquadri, testa, voci, sposta, fai, nuova };
})();
