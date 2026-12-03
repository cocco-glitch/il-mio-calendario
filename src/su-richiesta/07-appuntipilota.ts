// D5.4 (03/12/2026) pilota degli Appunti, direzione B «Vivace», dietro «Nuovo aspetto (prova)». Caricato da oggi-pilota all'apertura di un appunto.
// Solo UI, regola «menu + tutorial»: barra del testo da 7 a 5 pulsanti (✨ e 🎙 passano nel menu ▾; i pulsanti restano nascosti, li tocca
// il menu e l'assistente vocale); barra della penna da 20 pulsanti a gruppi: strumenti, colori dietro un solo cerchio, annulla/ripeti,
// strumenti dell'appunto. Tipo e spessore della penna: tocca di nuovo la penna. Non cambia tratti, testo, salvataggi né preferenze.
const AppuntiPilota = (() => {
  const via = (e: Element | null | undefined) => e?.classList.add('mp-via');
  const gruppo = (cl: string, eti: string, x: Element[]) => h('div.mp-gruppo.sempre.' + cl, { role: 'group', 'aria-label': eti }, ...x);
  let coloriAperti = false;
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
  function penna(b: HTMLElement): void {
    if (b.querySelector('.mp-gruppo')) return;
    const figli = Array.from(b.children), sep = figli.filter(x => x.matches('.mano-sep'));
    if (sep.length < 2) return;
    const tra = (a: Element | null, z: Element | null) => figli.slice(a ? figli.indexOf(a) + 1 : 1, z ? figli.indexOf(z) : figli.length);
    const att = tra(null, sep[0]), opz = att.find(x => /^Penna:/.test(x.getAttribute('aria-label') || ''));
    const col = tra(sep[0], sep[1]), extra = sep.length > 2 ? tra(sep[2], null) : [];
    const storia = figli.filter(x => /^(Annulla|Ripeti)$/.test(x.getAttribute('aria-label') || ''));
    const pen = att.find(x => x.getAttribute('aria-label') === 'Penna') as HTMLElement | undefined;
    if (opz && pen) {
      via(opz); pen.title = pen.ariaLabel = 'Penna (tocca di nuovo per tipo e spessore)';
      pen.addEventListener('click', e => { if (pen.classList.contains('attivo')) { e.stopImmediatePropagation(); (opz as HTMLElement).click(); } }, true);
    }
    extra.filter(x => x.getAttribute('aria-label') === 'Lezione audio').forEach(via);   // già in ▾ e in ⋯
    const tinta = (col.find(x => x.matches('.attivo')) as HTMLElement | undefined)?.style.background || (col[0] as HTMLElement).style.background;
    const pan = gruppo('mp-colori', 'Colori', col);
    pan.classList.remove('sempre'); pan.hidden = !coloriAperti;
    pan.addEventListener('click', () => { coloriAperti = false; }, true);
    const cerchio = h('button.mp-colore.sempre', { type: 'button', title: 'Colori', 'aria-label': 'Colori', 'aria-expanded': String(coloriAperti), style: { background: tinta },
      onclick: () => { coloriAperti = pan.hidden; pan.hidden = !coloriAperti; cerchio.setAttribute('aria-expanded', String(coloriAperti)); } });
    sep.forEach(x => x.remove());
    b.insertBefore(gruppo('mp-attrezzi', 'Strumenti', att.filter(x => x !== opz)), b.children[1] || null);
    b.children[1].after(cerchio, pan, gruppo('mp-storia', 'Annulla e ripeti', storia));
    if (extra.length) b.append(gruppo('mp-extra', 'Strumenti dell’appunto', extra));
    b.classList.add('mp');
  }
  return {
    /** `v` = visore dell'appunto: decora subito e a ogni ridisegno delle barre (cambio modo, colore, strumento). */
    aggancia(v: HTMLElement): void {
      const tutto = () => { testo(v); v.querySelectorAll<HTMLElement>('.mano-barra').forEach(penna); };
      tutto();
      new MutationObserver(tutto).observe(v, { childList: true, subtree: true });
    },
  };
})();
