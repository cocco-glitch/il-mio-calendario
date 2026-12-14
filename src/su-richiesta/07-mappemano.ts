// 07-mappemano.ts — le mappe concettuali sul foglio a mano (chunk mappe-mano.js, dopo mappe.js e mano-editor.js).
// Richiesta dell'utente del 14/12: come in Lettura, la mappa vera a tutta larghezza; l'inchiostro sotto scende «a blocco, senza
// deformazioni» per farle spazio, e la sua fascia è riservata: dentro non si scrive e non entra altro. Tenuta premuta: lungo() con
// «Sposta», che la richiude nel primo rettangolo e la fa vibrare; si lascia dove serve e il foglio si riordina.
// I tagli del foglio passano solo fra una riga e l'altra (mai dentro un tratto, un allegato o un'altra mappa): così niente si spezza.

/** Ciò che serve dal foglio a mano (paginaMano in 07-manoeditor.ts). */
interface FoglioMano { m: Mano; box: HTMLElement; pag: HTMLElement; scala: () => number; salvaStoria: () => void; cambia: () => void; ridisegna: () => void; opz: OpzMappa }

const ManoMappe = (() => {
  const X = 40, MARG = 16, PIU = 2.2;   // fascia da X a X+W; MARG sopra e sotto; PIU = ingrandimento massimo (testo leggibile a 360 px)

  function collega(f: FoglioMano) {
    const W = LARG - 80;   // qui e non al caricamento: i test Node caricano il modulo senza app.js (contratto.mjs)
    const fasce = () => f.m.mp || [];
    let visti: MappaMano[] | undefined, sc = 0, mossa: (() => void) | null = null;

    /** Strisce orizzontali occupate da tratti, allegati e mappe (unite): fuori da queste il foglio si può tagliare. */
    function occupati(salta?: MappaMano): number[][] {
      const r: number[][] = f.m.t.map(s => { const t = trattoCache(s); return [t.y0 - 8, t.y1 + 8]; });
      for (const a of f.m.im || []) r.push([a.y - 8, a.y + a.h + 8]);
      for (const b of fasce()) if (b !== salta) r.push([b.y, b.y + b.h]);
      r.sort((a, b) => a[0] - b[0]); const u: number[][] = [];
      for (const x of r) { const l = u[u.length - 1]; if (l && x[0] <= l[1]) l[1] = Math.max(l[1], x[1]); else u.push(x.slice()); }
      return u;
    }
    /** Il taglio libero più vicino a y: una riga che non attraversa niente (in cima al foglio si può sempre). */
    function taglio(y: number, salta?: MappaMano): number {
      if (y <= 0) return 0;
      for (const [a, b] of occupati(salta)) if (y > a && y < b) { const s = Math.max(0, a); return y - s <= b - y ? s : b; }
      return y;
    }
    /** Tutto ciò che sta sotto il taglio y si sposta di dy, intero (tratti, allegati, mappe): niente si deforma. */
    function scorri(y: number, dy: number, salta?: MappaMano): void {
      const m = f.m;
      m.t = m.t.map(s => { if (trattoCache(s).y0 < y) return s; const t = decodTratto(s); return codTratto(t.c, t.w, t.k, t.p.map(q => [q[0], q[1] + dy, q[2]]), t.f); });
      if (m.im) m.im = m.im.map(a => a.y >= y ? { ...a, y: a.y + dy } : a);
      m.mp = fasce().map(b => b !== salta && b.y >= y ? { ...b, y: b.y + dy } : b);
      const fondo = Math.max(0, ...m.mp.map(b => b.y + b.h), ...m.t.map(s => trattoCache(s).y1), ...(m.im || []).map(a => a.y + a.h));
      if (fondo + 60 > m.h) m.h = Math.ceil((fondo + 60) / PAGINA) * PAGINA;
    }
    /** La mappa entra al taglio libero più vicino a y; ciò che sta sotto scende della sua altezza. */
    function metti(id: string, y: number, h: number): MappaMano {
      const c = taglio(y), b = { id, y: c, h }; scorri(c, h); f.m.mp = fasce().concat(b); return b;
    }
    /** Toglie la fascia e richiude il buco: ciò che stava sotto risale. */
    function togli(b: MappaMano): void { f.m.mp = fasce().filter(x => x !== b); scorri(b.y + b.h, -b.h); }
    /** Sposta la fascia `b` al taglio `c` (misurato col foglio com'è adesso, `b` compresa). */
    function porta(b: MappaMano, c: number): void {
      const dopo = c >= b.y + b.h ? c - b.h : Math.min(c, b.y);
      f.salvaStoria(); togli(b); metti(b.id, dopo, b.h); fatto();
    }
    const fatto = () => { visti = undefined; f.cambia(); f.ridisegna(); };
    const fondo = (b?: MappaMano) => { const u = occupati(b); return u.length ? u[u.length - 1][1] : 0; };

    /** Disegna le mappe sopra il foglio (si rifà quando cambiano le fasce o lo zoom). */
    function mostra(): void {
      const s = f.scala(); if (f.m.mp === visti && s === sc) return;
      visti = f.m.mp; sc = s; if (mossa) mossa();
      f.box.querySelectorAll('.mano-mappa, .mano-posto, .mano-linea').forEach(e => e.remove());
      for (const b of fasce()) { const el = h('figure.mp-blocco.mano-mappa'); f.box.append(el); if (disegna(el, b)) return; }
    }
    /** Rende true se l'altezza della mappa è cambiata (la si è modificata): il foglio si adatta in blocco e si ridisegna tutto. */
    function disegna(el: HTMLElement, b: MappaMano, chiusa = false): boolean {
      const s = f.scala(), m = Stato.prendi<MappaRec>(b.id);
      el.style.left = X * s + 'px'; el.style.top = b.y * s + 'px'; el.style.width = W * s + 'px'; el.style.height = b.h * s + 'px';
      if (!m || m.deleted) {
        el.replaceChildren(h('button.btn-testo', { type: 'button', onclick: () => { f.salvaStoria(); togli(b); fatto(); } }, icona('mappa', 18), 'Mappa eliminata: togli il suo spazio'));
        return false;
      }
      const tela = h('div.mp-statico'); el.replaceChildren(tela);
      const d = Mappe.statico(tela, m, chiusa), k = Math.min(PIU, (W - 2 * MARG) / Math.max(1, d.w)), alto = Math.ceil(d.h * k + 2 * MARG);
      // cresce appena serve, si stringe solo per differenze vere: due telefoni misurano il testo un po' diverso e la scrittura non deve ballare
      if (!chiusa && (alto > b.h + 2 || alto < b.h - 40)) { const nb = { ...b, h: alto }; f.m.mp = fasce().map(x => x === b ? nb : x); scorri(b.y + b.h, alto - b.h, nb); fatto(); return true; }
      d.piano.style.width = d.w + 'px'; d.piano.style.transform = 'translate(' + MARG * s + 'px,' + MARG * s + 'px) scale(' + k * s + ')';
      if (chiusa) el.style.height = Math.ceil((d.h * k + 2 * MARG) * s) + 'px';
      el.tabIndex = 0; el.setAttribute('role', 'button');
      el.setAttribute('aria-label', 'Mappa «' + m.titolo + '» nel foglio, ' + plurale(m.nodi.length, 'concetto', 'concetti') + '. Tocca per aprirla, tieni premuto per spostarla.');
      const apri = () => apriMappa(m.id, { ...f.opz, fine: x => { if (f.opz.fine) f.opz.fine(x); visti = undefined; mostra(); } });
      el.onclick = () => { if (!el.classList.contains('mp-sposta')) apri(); };
      el.onkeydown = (e: KeyboardEvent) => { if (e.key === 'Enter' && e.target === el && !el.classList.contains('mp-sposta')) { e.preventDefault(); apri(); } };
      if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno('mappamano'), true), 800);
      lungo(el, () => el.classList.contains('mp-sposta') ? [] : [{ t: 'Apri la mappa', ic: 'mappa', f: apri },
        { t: 'Sposta', sotto: 'Trascinala su o giù nel foglio', ic: 'cursori', f: () => trascina(el, b) },
        b.y > 0 ? { t: 'In cima al foglio', ic: 'su', f: () => porta(b, 0) } : null,
        { t: 'In fondo al foglio', ic: 'giu', f: () => porta(b, fondo(b)) },
        { t: 'Riporta in un appunto', sotto: 'La mappa come elenco', ic: 'appunti', f: () => void Mappe.riporta(m, undefined, f.opz) },
        { t: 'Togli dal foglio', sotto: 'La mappa resta negli Appunti; la scrittura sotto risale', ic: 'x', f: () => { f.salvaStoria(); togli(b); fatto(); } }], 'Mappa');
      return false;
    }

    /** «Sposta»: la mappa si richiude nel primo rettangolo e vibra; una linea mostra dove andrà (sempre fra due righe). Esc o tocco fuori: annulla. */
    function trascina(el: HTMLElement, b: MappaMano): void {
      const s = f.scala(), posto = h('div.mano-posto', { 'aria-hidden': 'true' }), linea = h('div.mano-linea', { 'aria-hidden': 'true' });
      posto.style.cssText = el.style.cssText; f.box.append(posto, linea);
      el.classList.add('mp-sposta'); disegna(el, b, true);
      el.append(h('div.mp-trascina.tenue.piccolo', null, 'Trascina su o giù, poi lascia'));
      const tagli = [0, ...occupati(b).flatMap(x => [Math.max(0, x[0]), x[1]])].filter((y, i, a) => !(y > b.y && y < b.y + b.h) && a.indexOf(y) === i).sort((p, q) => p - q);
      let c = b.y, dito: number | null = null, y0 = 0, t0 = 0, st0 = 0;
      const segna = (y: number) => { c = y; linea.style.top = y * s + 'px'; linea.style.left = X * s + 'px'; linea.style.width = W * s + 'px'; };
      segna(b.y); el.focus({ preventScroll: true });
      const chiudi = (ok: boolean) => { document.removeEventListener('pointerdown', fuori, true); mossa = null; if (ok && c !== b.y) porta(b, c); else { visti = undefined; mostra(); } };
      mossa = () => { document.removeEventListener('pointerdown', fuori, true); mossa = null; };
      const fuori = (e: Event) => { if (!el.contains(e.target as Node)) chiudi(false); };
      setTimeout(() => document.addEventListener('pointerdown', fuori, true), 0);
      el.onkeydown = (e: KeyboardEvent) => {
        if (e.key === 'ArrowUp' || e.key === 'ArrowDown') { e.preventDefault(); const i = tagli.indexOf(c), j = Math.max(0, Math.min(tagli.length - 1, (i < 0 ? tagli.findIndex(y => y >= c) : i) + (e.key === 'ArrowUp' ? -1 : 1))); segna(tagli[j]); el.style.top = c * s + 'px'; }
        else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); chiudi(true); }
        else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); chiudi(false); }
      };
      el.onpointerdown = (e: PointerEvent) => { dito = e.pointerId; y0 = e.clientY; t0 = el.offsetTop; st0 = f.pag.scrollTop; try { el.setPointerCapture(e.pointerId); } catch (er) { console.warn('mappa: cattura del dito', er); } };
      el.onpointermove = (e: PointerEvent) => {
        if (e.pointerId !== dito) return;
        const top = t0 + e.clientY - y0 + f.pag.scrollTop - st0; el.style.top = top + 'px'; segna(taglio(top / s, b));
        const r = f.pag.getBoundingClientRect(); if (e.clientY < r.top + 60) f.pag.scrollTop -= 12; else if (e.clientY > r.bottom - 60) f.pag.scrollTop += 12;
      };
      el.onpointerup = (e: PointerEvent) => { if (e.pointerId === dito) { dito = null; chiudi(true); } };
    }

    /** Il tratto appena scritto non entra in una fascia: la parte dentro si toglie (il resto resta com'è). */
    function taglia(): void {
      const s = f.m.t[f.m.t.length - 1]; if (!s || !fasce().length) return;
      const t = trattoCache(s), dentro = (q: number[]) => fasce().some(b => q[1] > b.y && q[1] < b.y + b.h);
      if (fasce().some(b => t.y1 > b.y && t.y0 < b.y + b.h)) f.m.t.splice(-1, 1, ...tagliaTratto(decodTratto(s), dentro));
    }
    /** Un gruppo spostato, incollato o inserito (tratti `ti`, allegati `ii`) che finisce in una fascia ne esce in blocco, dal lato più vicino. */
    function libera(ti: number[], ii: number[]): void {
      for (let giro = 0; giro < 6 && fasce().length; giro++) {
        let a = 1e9, z = -1e9;
        for (const i of ti) { const t = trattoCache(f.m.t[i]); a = Math.min(a, t.y0); z = Math.max(z, t.y1); }
        for (const i of ii) { const x = f.m.im![i]; a = Math.min(a, x.y); z = Math.max(z, x.y + x.h); }
        const b = fasce().find(q => z > q.y && a < q.y + q.h); if (!b) return;
        let dy = (a + z) / 2 < b.y + b.h / 2 ? b.y - 8 - z : b.y + b.h + 8 - a; if (a + dy < 0) dy = b.y + b.h + 8 - a;
        for (const i of ti) { const t = decodTratto(f.m.t[i]); f.m.t[i] = codTratto(t.c, t.w, t.k, t.p.map(q => [q[0], q[1] + dy, q[2]]), t.f); }
        for (const i of ii) f.m.im![i] = { ...f.m.im![i], y: f.m.im![i].y + dy };
      }
    }
    /** ⋯ › Inserisci › Collega una mappa: entra dove stai guardando, fra due righe. */
    function inserisci(): void {
      void Mappe.scegli('Sul foglio la scrittura sotto scende per farle spazio; tienila premuta per spostarla.').then(t => {
        const m = t ? Mappe.trova(t) : undefined; if (!m) return;
        f.salvaStoria(); metti(m.id, (f.pag.scrollTop + f.pag.clientHeight / 3) / f.scala(), 240); fatto();
        avviso('Mappa «' + m.titolo + '» nel foglio: la scrittura sotto è scesa.');
      });
    }
    return { mostra, taglia, libera, inserisci };
  }
  return { collega };
})();
