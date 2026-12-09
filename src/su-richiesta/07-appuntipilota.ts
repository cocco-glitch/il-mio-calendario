// D5.4 (03/12/2026) pilota degli Appunti, direzione B «Vivace», dietro «Nuovo aspetto (prova)». Caricato da oggi-pilota all'apertura di un appunto.
// Solo UI, regola «menu + tutorial»: barra del testo da 7 a 5 pulsanti (✨ e 🎙 passano nel menu ▾; i pulsanti restano nascosti, li tocca
// il menu e l'assistente vocale). La barra della penna a gruppi (cerchio dei colori, penna toccata di nuovo) è passata nella barra vera
// (intervento F, 09/12): qui non si tocca più. Non cambia tratti, testo, salvataggi né preferenze.
const AppuntiPilota = (() => {
  const via = (e: Element | null | undefined) => e?.classList.add('mp-via');
  function testo(v: HTMLElement): void {
    const b = v.querySelector<HTMLElement>('.appunto-barra'), m = b?.querySelector<HTMLElement>(':scope > .tendina-btn');
    if (!b || !m || b.classList.contains('mp')) return;
    b.classList.add('mp');
    const ai = b.querySelector<HTMLElement>(':scope > .ai'), au = b.querySelector<HTMLElement>(':scope > [aria-label="Lezione audio"]');
    via(ai); via(au);
    m.addEventListener('click', () => {   // dopo l'apertura del menu: le due voci in cima
      const menu = document.querySelector<HTMLElement>('.tendina-menu');
      if (!menu) return;
      menu.prepend(...([['✨  Domande con l’AI', ai], ['🎙  Lezione audio', au]] as [string, HTMLElement | null][]).filter(x => x[1]).map(([t, el]) =>
        h('button', { role: 'menuitem', type: 'button', onclick: (e: Event) => { e.stopPropagation(); (menu as any)._chiudi(); el!.click(); } }, t)));
      const r = menu.getBoundingClientRect();
      if (r.bottom > innerHeight - 8) menu.style.top = Math.max(8, m.getBoundingClientRect().top - r.height - 6) + 'px';
    });
    if (!navigator.webdriver || (window as any).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno('apstrumenti'), true), 700);
  }
  return {
    /** `v` = visore dell'appunto: decora subito e a ogni ridisegno delle barre (cambio modo, colore, strumento). */
    aggancia(v: HTMLElement): void {
      const tutto = () => testo(v);
      tutto();
      new MutationObserver(tutto).observe(v, { childList: true, subtree: true });
    },
  };
})();
