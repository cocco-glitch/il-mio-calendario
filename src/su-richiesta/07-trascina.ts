// 07-trascina.ts — 23/12/2026 (P3 della «Biblioteca a cartelle», gesto provato dall'utente sull'iPad): tieni premuto un libro o una cartella e trascinalo. Chunk trascina.js.
// 450 ms → si solleva; rilasciato senza muoverlo = il menu di sempre (08-lungo.ts); oltre 8 px = si trascina. Fermo 750 ms su una cartella, o su un passo del percorso, si apre:
// si scende e si risale. Appena aperta, il rilascio vale per lei finché il dito non si sposta di 14 px, se no si finiva in una sottocartella nata sotto il dito.
// - Prende il tocco in cattura, prima di lungo(): se questo file non arriva resta il menu, e «Sposta in…» fa la stessa cosa (WCAG 2.5.7). Si carica con la pagina e non al primo
//   tocco: iOS lascia fermare lo scorrimento solo a un `touchmove` non passivo che c'era già quando il dito si è appoggiato.
// - L'elemento toccato non esce mai dal documento finché il dito è giù (iOS perde gli eventi): va in un angolo nascosto e al suo posto resta una copia. Così anche una
//   sincronizzazione che ridisegna la pagina a metà non interrompe niente.
// Test: test/cartelle_trascina.py (tocchi veri, via CDP)
const Trascina = (() => {
  type Presa = { id: string; el: HTMLElement; p: number; x: number; y: number; stato: 'giu' | 'pronto' | 'mosso'; via: () => void; copia?: HTMLElement; fant?: HTMLElement; su?: HTMLElement | null; apre: number; appena?: { x: number; y: number }; raf: number };
  let g: Presa | null = null, radice: HTMLElement | null = null, ctx: (() => CtxCartelle) | null = null, X = 0, Y = 0;
  let angolo: HTMLElement;
  /** Il riquadro o il passo del percorso sotto il dito; null = nessuno. Allora vale la cartella aperta (`data-qui`), che c'è solo dove si vedono le cartelle: in Recenti,
   *  nella ricerca e con un filtro non si sposta niente (D: bastava un tremolio del dito e il libro finiva al primo livello). */
  function sotto(): HTMLElement | null {
    if (g!.appena && Math.hypot(X - g!.appena.x, Y - g!.appena.y) < 14) return null; g!.appena = undefined;
    return document.elementFromPoint(X, Y)?.closest<HTMLElement>('.pagina.bib [data-dest]') || null;
  }
  /** Ciò che scorre è un contenitore dell'app, non la finestra; si cerca ogni volta, un ridisegno può averlo cambiato. */
  function scorre(): Element | null { let e: Element | null = document.querySelector('.pagina.bib'); while (e && !(e.scrollHeight > e.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(e).overflowY))) e = e.parentElement; return e; }
  const quiVista = () => document.querySelector<HTMLElement>('.bib-centro')?.dataset.qui;
  /** Il dito è sulla pagina, non sulla barra in basso, sulla testata o sulla ricerca: lasciare lì è una rinuncia. */
  const nellaPagina = (): boolean => { const e = document.elementFromPoint(X, Y); return !!e && !e.closest('.bib-barra') && !!document.querySelector('.pagina.bib')?.parentElement?.contains(e); };
  const pulisci = () => document.querySelectorAll('.bc-sopra, .bc-no').forEach(x => { x.classList.remove('bc-sopra', 'bc-no'); x.getAnimations?.({ subtree: true }).forEach(a => a.cancel()); });
  /** Via tutto; l'elemento torna al suo posto se la pagina non è cambiata. */
  function lascia(): void {
    if (!g) return; const { el, copia, fant, via, apre, raf } = g; g = null; via(); clearTimeout(apre); cancelAnimationFrame(raf); pulisci();
    el.classList.remove('premendo', 'bc-su'); fant?.remove(); if (copia?.isConnected) copia.replaceWith(el); else if (copia) el.remove(); if (copia) angolo.remove();
    document.querySelectorAll('.bc-via').forEach(x => x.classList.remove('bc-via'));
  }
  function solleva(): void {
    const e = g!.el, f = g!.fant = h('div.bc-fant', { 'aria-hidden': 'true' }, h('div', null, e.querySelector('.bib-icona, .bc-fig, .rm-tx > .ico, [data-ogg] > .ico')?.cloneNode(true) as HTMLElement, h('span', null, (e.querySelector('.bib-tit') || e.querySelector('b'))?.textContent || '')));
    g!.stato = 'mosso'; e.classList.remove('premendo', 'bc-su'); const c = g!.copia = e.cloneNode(true) as HTMLElement; c.classList.add('bc-via'); e.replaceWith(c); (angolo ||= h('div.bc-angolo', { 'aria-hidden': 'true' })).replaceChildren(e); document.body.append(angolo, f); segui();
    const basso = document.querySelector('.tabbar')?.getBoundingClientRect(), fondo = basso && basso.top > innerHeight / 2 ? basso.top : innerHeight;
    const giro = () => { const v = Y < 80 ? -9 : Y > fondo - 60 ? 9 : 0; if (!g) return; if (v) { scorre()?.scrollBy(0, v); segui(); } g.raf = requestAnimationFrame(giro); }; giro();
  }
  function segui(): void {
    const f = g!.fant!; f.style.transform = 'translate(' + Math.max(6, Math.min(X - 30, innerWidth - f.offsetWidth - 6)) + 'px,' + (Y - f.offsetHeight - 14) + 'px)';
    const b = sotto(), d = b?.dataset.dest; if (b === g!.su) return;
    pulisci(); clearTimeout(g!.apre); g!.su = b; if (!b || d === quiVista()) return;
    if (!Cartelle.puo(g!.id, d!)) { b.classList.add('bc-no'); return; }
    b.classList.add('bc-sopra'); if (muovi()) b.animate([{ transform: 'scaleX(0)' }, { transform: 'none' }], { duration: 750, pseudoElement: '::after' });
    g!.apre = window.setTimeout(() => { if (g?.su !== b) return; g.su = undefined; g.appena = { x: X, y: Y }; ctx!().vai(d!); document.querySelector('.pagina.bib [data-ogg="' + CSS.escape(g.id) + '"]')?.classList.add('bc-via'); }, 750);
  }
  function giu(e: PointerEvent): void {
    const t = e.target as HTMLElement, el = t.closest<HTMLElement>('[data-ogg]'); if (g || !el || e.button > 0 || t.closest('input')) return;
    e.stopPropagation(); X = e.clientX; Y = e.clientY; el.classList.add('premendo');   // lungo() non parte: il conto dei 450 ms si fa qui
    g = { id: el.dataset.ogg!, el, p: e.pointerId, x: X, y: Y, stato: 'giu', apre: 0, raf: 0, via: premuto(() => { if (!g) return; g.stato = 'pronto'; el.classList.remove('premendo'); el.classList.add('bc-su'); Tocco.clic(1.2); }) };
  }
  const muove = (e: PointerEvent) => { if (!g || e.pointerId !== g.p) return; X = e.clientX; Y = e.clientY; const d = Math.hypot(X - g.x, Y - g.y);
    if (g.stato === 'giu') { if (d > 10) lascia(); return; } if (g.stato === 'pronto' && d > 8) solleva(); else if (g.stato === 'mosso') segui(); };
  function su(e: PointerEvent): void {
    if (!g || e.pointerId !== g.p) return; const { stato, id, el, fant } = g; if (stato === 'giu') { lascia(); return; }
    if (stato === 'pronto') { lascia(); (el.matches('.ha-lungo') ? el : el.querySelector('.ha-lungo') || el).dispatchEvent(new MouseEvent('contextmenu', { cancelable: true })); return; }
    X = e.clientX; Y = e.clientY; const c = ctx!(), b = sotto(), d = b ? b.dataset.dest! : nellaPagina() ? quiVista() : undefined, r = b?.getBoundingClientRect(), ok = d != null && Cartelle.puo(id, d) && Cartelle.di(id) !== d;
    lungoAppena = performance.now(); lascia(); if (!ok || d == null) return;
    if (r && fant && muovi()) { document.body.append(fant); fant.animate([{ opacity: 1 }, { transform: 'translate(' + r.left + 'px,' + r.top + 'px) scale(.35)', opacity: .2 }], { duration: 200, easing: 'ease-in' }).onfinish = () => fant.remove(); }
    void CartelleViste.fai([id], d, c);
  }
  const ferma = (e: Event) => { if (g && g.stato !== 'giu' && e.cancelable) e.preventDefault(); else if (!g && !radice?.isConnected) spegni(); };
  const menu = (e: Event) => { if (g && e.isTrusted) { e.preventDefault(); e.stopPropagation(); } };   // Android lo manda da sé a dito fermo
  const esc = (e: KeyboardEvent) => { if (g && e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); lascia(); } }, annulla = (e: PointerEvent) => { if (g?.p === e.pointerId) lascia(); };
  const eventi: [string, (e: any) => void, AddEventListenerOptions][] = [['pointerdown', giu, { capture: true }], ['pointermove', muove, {}], ['pointerup', su, {}], ['pointercancel', annulla, {}], ['touchmove', ferma, { passive: false }], ['contextmenu', menu, { capture: true }], ['keydown', esc, { capture: true }]];
  function spegni(): void { lascia(); for (const [n, f, o] of eventi) document.removeEventListener(n, f, o); radice = null; }
  /** `el` = la pagina della Biblioteca. Gli ascolti stanno sul documento, solo finché la pagina c'è. */
  function monta(el: HTMLElement, c: () => CtxCartelle): void { if (!radice) for (const [n, f, o] of eventi) document.addEventListener(n, f, o); radice = el; ctx = c; }
  return { monta, get attivo() { return !!g; } };
})();
