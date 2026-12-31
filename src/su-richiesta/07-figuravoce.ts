// Il riquadro della figura che la voce nomina (chunk figura-voce.js, caricato da figure-libro.js). 23/12/2026, richiesta dell'utente: si apre da sé mentre
// Wind la nomina. N49 (24/12/2026): lo apre anche chi tocca il nome, a voce accesa o spenta; quello aperto dallo studente lo chiude lui o un'altra figura nominata da Wind.
// N85 (31/12/2026, utente): la figura prende quasi tutto lo schermo, con la lezione sfocata dietro e, sotto, la frase che si sente (a figura aperta dallo studente: la didascalia).
// La barra di Wind resta nitida e si tocca. La pagina sotto non si sposta più.
// Il paragrafo che nomina una figura si manda alla voce diviso: prima, poi una frase alla volta finché se ne parla, dopo. Fra le parti c'è un silenzio: lì, e solo lì, la
// figura cresce, cambia frase o rientra. Su iPhone e iPad un ridisegno mentre la voce parla la interrompe (FERMA, 07-lezionevoce.ts).
const FiguraVoce = (() => {
  const PAUSA = 900 /* la conosce anche 07-lezionevoce.ts */;
  type Pezzo = { text: string; fig?: Rim; gapBeforeMs?: number };
  const nome = (t: string) => t.replace(/\s+/g, ' ').trim();
  /** Le frasi di un paragrafo con la figura di cui parlano: da quella che la nomina fino a un'altra figura o a fine paragrafo (3 frasi in mediana). */
  function pezzi(p: Element | undefined, frasi: string[], unaPerUna: boolean): Pezzo[] {
    const rr = p ? [...p.querySelectorAll<Rim>('.lz-rim')].filter(figura) : [], out: Pezzo[] = []; let viva: Rim | undefined, resto = '';
    frasi.forEach((text, i) => {
      resto = nome(text); let qui: Rim | undefined;
      for (let k; rr[0] && (k = resto.indexOf(nome(rr[0].textContent!))) >= 0;) { resto = resto.slice(k + 1); const r = rr.shift()!; qui ||= r; }
      const u = out[out.length - 1], cambia = !!qui && (!viva || figura(qui) !== figura(viva)); if (cambia) viva = qui;
      if (u && !viva && !unaPerUna) u.text += ' ' + text; else out.push({ text, fig: viva, gapBeforeMs: cambia ? PAUSA : viva ? F.tra : i ? 300 : undefined });
    });
    return out;
  }
  /** Finito ciò che si dice della figura, il silenzio in cui rientra. */
  const rientri = (d: Pezzo[]) => d.forEach((x, k) => { if (d[k - 1]?.fig && !x.fig) x.gapBeforeMs = PAUSA; });
  /** La figura del nome, se c'è il ritaglio. Dal numero no: la 12.1 finisce come la 2.1, e c'è anche la Tabella 2.1. */
  const figura = (r: Rim) => r.fig?.i && r.fig;

  // `mia`: l'ha aperta lo studente; `dice`: scrive la frase sotto la figura
  let su: { el?: HTMLElement; rim: Rim; mia?: boolean; dice?: (f?: Range) => void; sc?: HTMLElement; y?: number; w?: number; fino?: number; ac?: AbortController } | undefined, scartata: Rim | undefined, esce: (() => void) | undefined;
  // la pagina si è spostata (dito, rotella, tastiera): chi scorre sta leggendo altro, la figura si toglie e per questo passaggio non torna.
  // 24/12 (iPhone dell'utente): Safari può spostare la pagina da sé. Se succede nei primi 300 ms e senza un dito, torna al suo posto, una volta sola
  let dito = -1e9; for (const t of ['touchmove', 'wheel']) globalThis.addEventListener?.(t, e => { dito = e.timeStamp; });
  /** La toglie lo studente: il fuoco torna al nome. */
  const via = () => { const r = su?.rim; if (r) { chiudi(); scartata = r; r.focus({ preventScroll: true }); } }, mano = () => { const ora = performance.now(); if (!su!.sc || Math.abs(su!.sc.scrollTop - su!.y!) <= 24) return; if (ora < su!.fino! && ora - dito > 1e3) { su!.fino = 0; su!.sc.scrollTop = su!.y!; } else via(); };
  /** I movimenti, solo nel silenzio. */
  const mosse = (calma?: boolean) => calma && muovi() && typeof MosseLezione != 'undefined' ? MosseLezione : undefined, box = (e: Element | Range) => e.getBoundingClientRect();
  /** La frase com'è nella lezione (formule, «p. N»), con il nome della figura sottolineato; niente tasti: quelli veri sono nel testo. */
  function copia(f: Range): HTMLElement {
    const r = f.cloneRange(), n = r.endContainer; let x: Node | null = n; while (x && x.parentElement && !x.parentElement.matches('p')) x = x.parentElement;
    // la pagina citata a fine frase sta dopo l'ultima parola
    if (!n.textContent!.slice(r.endOffset).trim()) while ((x = x!.nextSibling) && (x instanceof Element ? x.matches('.linguetta, .lz-unito') : !x.textContent!.trim())) r.setEndAfter(x);
    const p = h('p', { 'aria-hidden': 'true' }, r.cloneContents()); p.querySelectorAll('button').forEach(b => b.replaceWith(h(b.matches('.lz-rim') ? 'u' : 'span.linguetta', null, b.textContent))); return p;
  }
  /** Apre la figura del rimando `rim` sopra la lezione sfocata. `frasi`: quella che si sente e le altre che si diranno della figura. `calma`: siamo nel silenzio, si può animare.
   *  Torna false se non c'è posto. Già aperta: cambia solo la frase. */
  function apri(rim: Rim, frasi: Range[], calma?: boolean, mia?: boolean): unknown {
    if (su?.rim === rim) return su.dice?.(frasi[0]); if (scartata === rim && !mia) return; chiudi(calma);
    const fig = figura(rim); if (!fig || document.querySelector('.fig-zoom')) return;
    const lz = rim.closest<HTMLElement>('.lz')!, par = rim.closest('p, .lz-altre')!, zona = rim.closest<HTMLElement>('.lz > *')!, sc = getComputedStyle(zona).overflowY === 'auto' ? zona : lz.parentElement!;
    const { i, d } = fig as { i: HTMLImageElement; d: HTMLElement }, k = i.naturalWidth / i.naturalHeight, bar = box(lz.querySelector('.lz-bar')!), col = box(par), lato = bar.right <= col.left, tel = innerWidth < 600;
    // un dito trascinato (o la rotella) toglie la figura, tranne sulla frase che non ci sta, che scorre. Due dita ingrandiscono: NaN = questo gesto non la toglie, neanche quando ne resta uno
    let y0 = 0; const lunga = (e: Event) => slot.matches('.scorre') && slot.contains(e.target as Node), gesti = { onwheel: (e: Event) => { if (!lunga(e)) via(); },
      ontouchstart: (e: TouchEvent) => { y0 = e.touches[1] ? NaN : e.touches[0].clientY; }, ontouchmove: (e: TouchEvent) => { if (!lunga(e) && Math.abs(e.touches[0].clientY - y0) > 24) via(); } };
    const slot = h('div.lz-dice', null, d, ...frasi.map(copia)), dida = h('button', { type: 'button', 'aria-pressed': 'false', onclick: () => { dida.ariaPressed = String(d.hidden); (slot.lastChild as HTMLElement).hidden = d.hidden; d.hidden = !d.hidden; scorre(); } }, 'Didascalia'),
      tasti = h('div.lz-tasti', null, h('button', { type: 'button', onclick: via }, 'Chiudi'), mia ? null : dida), foto = h('button.lz-foto', { type: 'button', 'aria-label': 'Mostra grande: ' + d.textContent, onclick: () => { chiudi(); fig.grande(rim); } }, i),
      velo = h('div.lz-velo', gesti), el = h('div.lz-apre', { role: 'group', 'aria-label': d.textContent, ...gesti }, foto, slot, tasti);
    const scorre = () => { slot.classList.remove('scorre'); slot.classList.toggle('scorre', slot.scrollHeight > slot.clientHeight + 1); slot.scrollTop = 0; };
    lz.closest('dialog')!.append(velo, el);
    // il posto: a destra della barra, o sotto; sul telefono fino ai bordi
    const orlo = getComputedStyle(velo), sopra = lato ? 8 + parseFloat(orlo.paddingTop) : Math.max(8, bar.bottom + (tel ? 4 : 8)), sx = lato ? bar.right + 16 : tel ? 0 : 16, W = innerWidth - sx - (tel ? 0 : 16), H = innerHeight - parseFloat(orlo.paddingBottom) - (tel ? 0 : 8) - sopra - tasti.offsetHeight;
    // quant'era larga la figura prima di N85, sotto la frase: più piccola di così mai (utente)
    const q = document.createRange(); q.selectNodeContents(par); if (frasi[0]) { q.setStart(frasi[0].startContainer, frasi[0].startOffset); const z = frasi[frasi.length - 1]; q.setEnd(z.endContainer, z.endOffset); }
    const r = box(q), nav = lz.querySelector('.lz-nav') && box(lz.querySelector('.lz-nav')!), cima = lato ? box(sc).top : bar.bottom, giu = cima + 8 + r.bottom - (innerHeight - cima - r.bottom + col.top < 320 ? r.top : col.top), W0 = tel ? innerWidth - 36 : col.width - 12;
    d.hidden = false; el.style.width = W0 + 'px'; const prima = Math.min(W, W0, ((nav && nav.bottom <= innerHeight && nav.top > giu + 244 ? nav.top - 8 : innerHeight - 12) - giu - 28 - d.offsetHeight) * k);
    // la misura si decide qui, sulla frase più lunga (stanno tutte una sopra l'altra: conta la più alta), e non cambia più: figura e tasti stanno fermi
    d.hidden = !mia; let w = W, a = 0; for (let n = 0; n < 5; n++) { el.style.width = Math.min(W, Math.max(w, 560)) + 'px'; a = slot.offsetHeight; w = Math.min(W, (H - a) * k); }
    // mai sotto la misura di prima, né sotto metà dello spazio: la frase che non ci sta scorre
    w = Math.max(w, prima, Math.min(W, H / 2 * k)); a = Math.max(Math.min(a, H - w / k), Math.min(a, 80)); w = Math.min(w, (H - a) * k);
    // telefono in orizzontale: senza posto per l'immagine (schiacciata, non larga e bassa di suo) niente riquadro; se parla Wind, si accende il nome
    if (w / k < 100 && w < W - 2) { velo.remove(); el.remove(); if (!mia) { rim.scrollIntoView({ block: 'nearest' }); rim.classList.add('lz-accesa'); su = { rim }; } return false; }
    const C = Math.min(W, Math.max(w, 560)); el.style.cssText = 'width:' + C + 'px;left:' + (sx + (W - C) / 2) + 'px;top:' + (sopra + (H - w / k - a) / 2) + 'px'; i.style.width = w + 'px'; i.style.height = w / k + 'px'; slot.style.height = a + 'px'; el.classList.toggle('stretta', w < C - 1);
    const ac = new AbortController(), come = { capture: true, signal: ac.signal }; document.addEventListener('scroll', mano, come);
    // telefono girato: le misure non valgono più, si toglie (la barra del browser che va e viene cambia solo l'altezza)
    addEventListener('resize', () => { if (su!.w !== innerWidth) chiudi(); }, come);
    rim.ariaLabel = rim.ariaLabel!.replace('apri', 'chiudi'); if (mia) foto.focus({ preventScroll: true });
    su = { el, rim, mia, dice: f => { if (!f || mia) return; const p = copia(f); p.hidden = !d.hidden; while (slot.childNodes[1]) slot.lastChild!.remove(); slot.append(p); scorre(); }, sc, y: sc.scrollTop, w: innerWidth, fino: performance.now() + 300, ac };
    su.dice!(frasi[0]); scorre(); mosse(calma)?.nasce(el, velo, rim);
    return true;
  }
  function chiudi(calma?: boolean): void {
    scartata = undefined; if (!calma) esce?.();   // salto o chiusura mentre rientra: la voce riparte subito, il movimento finisce qui
    if (!su) return; const { el, rim, ac } = su; su = undefined; rim.classList.remove('lz-accesa'); if (!el) return;
    ac!.abort(); rim.ariaLabel = rim.ariaLabel!.replace('chiudi', 'apri');
    const velo = el.previousElementSibling!, fine = () => { if (esce === fine) esce = undefined; el.getAnimations({ subtree: true }).forEach(x => x.cancel()); velo.remove(); el.remove(); }, M = mosse(calma);
    if (!M || !rim.isConnected) return fine();
    M.rientra(el, velo, rim, esce = fine);
  }
  const F = { /** Il silenzio fra due frasi a figura aperta: la frase cambia lì. */ tra: 500, pezzi, rientri, apri, chiudi, via, /** Il nome della figura aperta. */ get aperta() { return su?.el && su.rim; }, get mia() { return su?.mia; } };
  return F;
})();
