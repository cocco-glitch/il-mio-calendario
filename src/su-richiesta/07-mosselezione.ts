// 07-mosselezione.ts (24/12/2026): i movimenti della figura nella lezione. Chunk chiedi-lezione.js, caricato con ogni lezione. Uscito da 07-figuravoce.ts, che era al tetto.
// Partono solo a voce ferma o nel silenzio fra due frasi (FERMA, 07-lezionevoce.ts); con «riduci movimento», o senza questo file, la figura si apre e si chiude in un colpo.
const MosseLezione = (() => {
  const SU = { duration: 300, easing: 'cubic-bezier(.2,.8,.2,1)' };
  const box = (e: Element) => e.getBoundingClientRect();
  // nasce dal nome della figura e lì rientra
  const salto = (a: DOMRect, b: DOMRect) => a.width && a.bottom > 0 && a.top < innerHeight ? 'translate(' + (a.left - b.left) + 'px,' + (a.top - b.top) + 'px) scale(' + a.width / b.width + ',' + a.height / b.height + ')' : 'scale(.96)';   // il nome non si vede: cresce sul posto
  /** Il riquadro `el` cresce dal nome `rim`. */
  function nasce(el: Element, velo: Element, rim: Element): void {
    const o: KeyframeAnimationOptions = { ...SU, fill: 'backwards' };
    el.animate([{ transform: salto(box(rim), box(el)), opacity: 0 }, { opacity: 1, offset: .01 }, { transform: 'none' }], o);
    for (const k of [velo, ...el.children]) k.animate([{ opacity: 0 }, { opacity: 0, offset: .2 }, { opacity: 1 }], o);
  }
  /** Il riquadro rientra nel nome, poi `fine`. */
  function rientra(el: Element, velo: Element, rim: Element, fine: () => void): void {
    const o = { duration: 240, easing: 'ease-in', fill: 'forwards' } as const;
    for (const k of [velo, ...el.children]) k.animate([{ opacity: 1 }, { opacity: 0 }], o);
    el.animate([{ transform: 'none', opacity: 1 }, { opacity: 1, offset: .8 }, { transform: salto(box(rim), box(el)), opacity: 0 }], o).onfinish = fine;
  }
  return { nasce, rientra };
})();
