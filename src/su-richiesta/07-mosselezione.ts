// 07-mosselezione.ts (24/12/2026): i movimenti della figura nella lezione. Chunk chiedi-lezione.js, caricato con ogni lezione. Uscito da 07-figuravoce.ts, che era al tetto.
// Partono solo a voce ferma o nel silenzio fra due frasi (FERMA, 07-lezionevoce.ts); con «riduci movimento», o senza questo file, la figura si apre e si chiude in un colpo.
const MosseLezione = (() => {
  const SU = { duration: 300, easing: 'cubic-bezier(.2,.8,.2,1)' };
  const box = (e: Element) => e.getBoundingClientRect();
  // nasce dal nome della figura, ma da sotto la frase (da sopra, se il riquadro è sopra): partendo sopra le parole le copriva mentre la voce le dice
  const salto = (rim: Element, el: Element) => { const a = box(rim), b = box(el); (el as HTMLElement).style.transformOrigin = a.top < b.top ? '0 0' : '0 100%'; return 'translateX(' + (a.left - b.left) + 'px) scale(' + a.width / b.width + ',' + a.height / b.height + ')'; };
  /** Prima di spostare la pagina segna dov'erano le `cose`; la funzione che torna, chiamata dopo, le fa scivolare da lì a dove sono: la posizione è già quella
      finale, si muove solo il disegno. Quella torna `ferma`: un tocco, un salto o la chiusura lo finiscono subito. */
  function scivola(cose: Element[]): () => () => void {
    const da = cose.map(k => box(k).top);
    return () => {
      const a = cose.map(k => box(k).top).map((ora, i) => cose[i].animate([{ transform: 'translateY(' + (da[i] - ora) + 'px)' }, { transform: 'none' }], SU)), ferma = () => a.forEach(x => x.finish());
      addEventListener('pointerdown', ferma, { once: true, capture: true }); return ferma;
    };
  }
  /** Il riquadro `el` cresce dal nome `rim`. Se il testo scivola (`corri`) nasce dopo: non copre parole in viaggio. */
  function nasce(el: Element, velo: Element, rim: Element, corri?: false | (() => () => void)): (() => void) | undefined {
    const o: KeyframeAnimationOptions = { ...SU, delay: corri ? SU.duration : 0, fill: 'backwards' };
    el.animate([{ transform: salto(rim, el), opacity: 0 }, { opacity: 1, offset: .01 }, { transform: 'none' }], o);
    for (const k of [velo, ...el.children]) k.animate([{ opacity: 0 }, { opacity: 0, offset: .2 }, { opacity: 1 }], o);
    return corri ? corri() : undefined;
  }
  /** Il riquadro rientra nel nome, poi `fine`. */
  function rientra(el: Element, velo: Element, rim: Element, fine: () => void): void {
    const o = { duration: 240, easing: 'ease-in', fill: 'forwards' } as const;
    for (const k of [velo, ...el.children]) k.animate([{ opacity: 1 }, { opacity: 0 }], o);
    el.animate([{ transform: 'none', opacity: 1 }, { opacity: 1, offset: .8 }, { transform: salto(rim, el), opacity: 0 }], o).onfinish = fine;
  }
  return { scivola, nasce, rientra };
})();
