// D5.6 (03/12/2026) pilota di Statistiche e Progressi, nato in direzione B «Vivace» (ritirata il 13/12/2026: aspetto dai token di A). Stesso interruttore «Nuovo aspetto (prova)».
// Solo UI: dopo il disegno di Studio › Statistiche aggiunge in alto 3 tessere (giorni di fila, ultimi 7 giorni, schede fatte),
// accende la colonna di oggi nel grafico e piega le sezioni di approfondimento, come in Oggi. Dati e calcoli invariati.
const ProgPilota = (() => {
  const aperte = new Set<string>();
  /** Giorni di studio di fila fino a oggi; se oggi non hai ancora studiato conta fino a ieri (la serie non è persa). */
  function serie(): number {
    let d = oggi(), n = 0;
    if (!minutiStudio(d, d)) d = piuGiorni(d, -1);
    while (n < 400 && minutiStudio(d, d) > 0) { n++; d = piuGiorni(d, -1); }
    return n;
  }
  function riepilogo(pag: HTMLElement): HTMLElement {
    const g = oggi(), sett = minutiStudio(piuGiorni(g, -6), g), prima = minutiStudio(piuGiorni(g, -13), piuGiorni(g, -7));
    const tutte = tutteLeSchede(), fatte = tutte.filter(x => Studio.fatta(x.s.id)).length, s = serie();
    const vai = (sel: string) => () => pag.querySelector(sel)?.scrollIntoView({ block: 'start', behavior: 'smooth' });
    const tessera = (cifra: string, eti: string, sel: string, pieno = 0) => h('button.og-tessera', { type: 'button', onclick: vai(sel) },
      h('b', null, cifra), h('span', null, eti), pieno ? h('i.og-barra', { style: { '--og': Math.round(Math.min(1, pieno) * 100) + '%' } }) : null);
    return h('div.og-riepilogo.pr-riepilogo', { role: 'group', 'aria-label': 'Riepilogo dei progressi' },
      tessera(String(s), s === 1 ? 'giorno di fila' : 'giorni di fila', '.pr-tempo'),   // 15/12: «0 giorni di fila» si capisce, «— studia oggi» no
      // il totale dei 7 giorni è già nella card sotto: qui il confronto con i 7 giorni prima
      // 19/12 (unslop di Progressi): senza i 7 giorni prima la tessera «—» non diceva nulla; restano 2 tessere che si dividono la riga
      prima ? tessera((sett >= prima ? '↑ ' : '↓ ') + Math.abs(Math.round((sett - prima) * 100 / prima)) + '%', 'sui 7 giorni prima', '.pr-tempo') : null,
      tessera(fatte + '/' + tutte.length, 'schede fatte', '.pr-materia', tutte.length ? fatte / tutte.length : 0));
  }
  return {
    disegna(main: HTMLElement): void {
      const pag = main.querySelector<HTMLElement>(':scope > .pagina'), box = pag?.querySelector<HTMLElement>(':scope > div:last-child');
      if (!pag || !box || pag.classList.contains('pr-pilota')) return;
      pag.classList.add('pr-pilota');
      const tempo = box.querySelector<HTMLElement>(':scope > section.card');
      tempo?.classList.add('pr-tempo');
      const gr = tempo?.querySelector<HTMLElement>('.grafico');
      if (gr) {
        gr.lastElementChild?.classList.add('pr-oggi');
        if (!Stato.tutti<Sessione>('sessione').length) gr.style.display = 'none';   // vuoto: 14 colonne grigie non dicono nulla, resta l'invito al timer
      }
      box.before(riepilogo(pag));
      let n = 0;
      box.querySelectorAll<HTMLElement>(':scope > section.card').forEach(c => {
        const tit = c.querySelector<HTMLElement>(':scope > h2.card-titolo'), t = tit?.textContent?.trim() || '';
        if (c === tempo || !t) return;
        if (tit!.style.getPropertyValue('--c')) { c.classList.add('pr-materia'); return; }   // le materie (titolo con il colore della materia, D1: `--c`) restano aperte
        const d = h('details.og-piega.pr-piega', { open: aperte.has(t), ontoggle: () => { d.open ? aperte.add(t) : aperte.delete(t); } },
          h('summary', null, h('span', null, t), icona('dx', 18))) as HTMLDetailsElement;
        tit!.remove(); c.replaceWith(d); d.append(c); n++;
      });
      pag.dataset.piegati = String(n);
    },
  };
})();
