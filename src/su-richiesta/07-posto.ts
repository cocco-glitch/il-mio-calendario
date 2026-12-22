// Il posto di Wind nella lezione e nel quiz (chunk posto.js, caricato da vento.js). 21/12 nella lezione (redesign approvato), 22/12 un modulo solo per tutti e
// due: nel quiz copriva «Sicuro», le caselle dell'abbinamento e «Verifica». Mai sopra un comando attivo o un avviso. In ordine: dov'è, se è
// spazio vuoto; un altro spazio vuoto; sopra del testo (si legge scorrendo); più piccolo; se non c'è posto si toglie finché non si libera.
// Volo ≤ 300 ms, solo transform, niente con «riduci movimento». Spostato a mano, resta dove l'hai messo.
const PostoWind = (() => {
  type R = { left: number; right: number; top: number; bottom: number };
  function segui(b: HTMLElement): void {
    const D = b.closest<HTMLElement>('dialog.con-wind'), c = D?.querySelector<HTMLElement>('.visore-corpo'); if (!D || !c) return;
    let mio = b.style.left, t = 0;   // Vento (trascina, lancia, frecce) scrive un'altra posizione: da lì in poi decide l'utente
    /** Parte che si vede davvero, tagliata dai contenitori che scorrono: ciò che è scorso via non occupa posto. */
    const taglio = new Map<Element, [number, number]>();
    const limiti = (e: Element | null): [number, number] => {
      if (!e || e === D) return [0, innerHeight];
      let l = taglio.get(e); if (l) return l;
      l = limiti(e.parentElement);
      if (getComputedStyle(e).overflowY !== 'visible') { const r = e.getBoundingClientRect(); l = [Math.max(l[0], r.top), Math.min(l[1], r.bottom)]; }
      taglio.set(e, l); return l;
    };
    const visto = (r: DOMRect, su: Element | null): R => { const [a, z] = limiti(su); return { left: r.left, right: r.right, top: Math.max(a, r.top), bottom: Math.min(z, r.bottom) }; };
    const re = (q: string) => [...D.querySelectorAll(q)].filter(e => !b.contains(e)).map(e => visto(e.getBoundingClientRect(), e.parentElement));
    /** `da` = dov'era al leggio (07-leggio.ts): parte da lì. */
    function posa(da?: DOMRect): void {
      if (!D!.querySelector('.lz, .qz-domanda') || b.closest('.lz-voce') || b.style.left !== mio) return;
      const an = b.getAnimations(); if (an.length) return void Promise.all(an.map(x => x.finished)).then(poi, poi);   // Wind che entra o vola: alla fine
      taglio.clear();
      const pieno = (r: R) => r.right > r.left && r.bottom > r.top, k = c!.getBoundingClientRect(), a = da || b.getBoundingClientRect();
      const tasti = re('button:not(:disabled), a[href], input, select, textarea, summary, [role=button], img, .lz-traccia, #avvisi .avviso').filter(pieno);
      const testi = re('.lz-voce-host, .scheletro, .qz-fig'), w = document.createTreeWalker(c!, NodeFilter.SHOW_TEXT), g = document.createRange();
      // le righe di testo come sono: una riga corta lascia posto a destra
      while (w.nextNode()) if (w.currentNode.nodeValue!.trim()) { g.selectNodeContents(w.currentNode); for (const r of g.getClientRects()) testi.push(visto(r, w.currentNode.parentElement)); }
      const tutti = testi.filter(pieno).concat(tasti);
      const libero = (P: R[], x: number, y: number, L: number) => !P.some(r => x < r.right + 8 && x + L > r.left - 8 && y < r.bottom + 8 && y + L > r.top - 8);
      const cerca = (P: R[], L: number) => { for (let x = Math.min(innerWidth, k.right) - 14 - L; x >= k.left + 8; x -= 24) for (let y = Math.min(innerHeight, k.bottom) - L - 8; y > k.top; y -= 8) if (libero(P, x, y, L)) return [x, y, L]; };
      const intero = !da && b.style.visibility !== 'hidden' && a.width > 50;
      const sulTesto = (si: boolean) => b.classList.toggle('sul-testo', si);   // la faccia è vuota: sopra una riga prende il colore della pagina, il testo non si legge attraverso
      if (intero && libero(tutti, a.left, a.top, a.width)) { sulTesto(false); return; }
      let p = cerca(tutti, 52); sulTesto(!p); if (!p && intero && libero(tasti, a.left, a.top, a.width)) return;
      p ||= cerca(tasti, 52) || cerca(tasti, 44);   // 44 px: il minimo che si tocca bene
      b.style.visibility = p ? '' : 'hidden'; if (!p) return;
      const [x, y, L] = p, m = (a.width - L) / 2, dx = a.left - x + m, dy = a.top - y + m;
      b.style.setProperty('--wind-lato', L + 'px'); Object.assign(b.style, { left: x + 'px', top: y + 'px', right: 'auto', bottom: 'auto' }); mio = b.style.left;
      if (muovi()) b.animate([{ transform: 'translate(' + dx + 'px,' + dy + 'px) scale(' + a.width / L + ')' }, { transform: 'translate(' + dx / 2 + 'px,' + (dy / 2 - 24) + 'px)' }, { transform: 'none' }], { duration: 300, easing: 'cubic-bezier(.2,.7,.3,1)' });
    }
    const poi = () => { clearTimeout(t); t = window.setTimeout(() => posa(), 200); };
    b.addEventListener('wind-posa', e => { if (b.style.left === mio) { e.preventDefault(); posa((e as CustomEvent<DOMRect>).detail); } });
    const mo = new MutationObserver(poi), ro = new ResizeObserver(poi);
    mo.observe(D, { childList: true, subtree: true, attributes: true, attributeFilter: ['disabled', 'hidden', 'open'] }); ro.observe(c);   // «disabled»: «Verifica» si accende sotto Wind
    D.addEventListener('scroll', poi, true); D.addEventListener('transitionend', poi);   // gli avvisi che salgono
    D.addEventListener('close', () => { mo.disconnect(); ro.disconnect(); clearTimeout(t); }, { once: true });
  }
  return { segui };
})();
