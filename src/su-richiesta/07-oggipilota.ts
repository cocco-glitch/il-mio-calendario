// D4 (03/12/2026) pilota di Oggi e della navigazione, direzione B «Vivace». Dietro lo stesso interruttore del quiz, «Nuovo aspetto (prova)».
// Solo UI: dopo il disegno di Oggi aggiunge il riepilogo (prossimo esame, ripassi, studio di oggi) e piega i riquadri
// sotto «Adesso», così resta un solo «Inizia» in vista. Non cambia dati, coda, FSRS né l'ordine scelto dei riquadri.
const OggiPilota = (() => {
  const aperte = new Set<string>();   // riquadri aperti dall'utente: restano aperti ai ridisegni della visita
  const chiave = (t: string) => t.replace(/\s*\(\d+\)$/, '').trim();
  function riepilogo(): HTMLElement {
    const es = esamiNoti().filter(e => giorniA(e.data) >= 0).sort((a, b) => a.data < b.data ? -1 : 1)[0];
    const rip = CodaRipasso.dovuti().reduce((t, e) => t + e.n, 0);
    const voci = Studio.vociDelGiorno(oggi()).filter(x => !x.v.speciale), fatte = voci.filter(x => Studio.stepFatto(x.v.k, x.p)).length;
    const tessera = (cifra: string, eti: string, f: () => void, pieno = 0) => h('button.og-tessera', { type: 'button', onclick: f },
      h('b', null, cifra), h('span', null, eti), pieno ? h('i.og-barra', { style: { '--og': Math.round(pieno * 100) + '%' } }) : null);
    const studio = (v: 'esami' | 'piano') => () => vaiStudio(v);   // U-058: «step di oggi» apre il Piano, non l'ultima vista guardata
    return h('div.og-riepilogo', { role: 'group', 'aria-label': 'Riepilogo di oggi' },
      es ? tessera(giorniA(es.data) === 0 ? 'Oggi' : giorniA(es.data) + ' gg', 'all’esame', studio('esami')) : tessera('—', 'nessun esame', studio('esami')),
      tessera(rip ? String(rip) : '✓', rip === 1 ? 'ripasso' : rip ? 'ripassi' : 'ripassi in pari', () => piega('.ripassa', true)),
      voci.length ? tessera(fatte + '/' + voci.length, 'step di oggi', studio('piano'), fatte / voci.length) : tessera('—', Studio.pkPiani().length ? 'niente oggi' : 'nessun piano', studio('piano')));
  }
  /** Apre il riquadro piegato che contiene `sel` e lo porta in vista. */
  function piega(sel: string, apri: boolean): void {
    const d = document.querySelector(sel)?.closest('details');
    if (d) { d.open = apri; d.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
  }
  /** Posizione e ritorno: il «‹ indietro» della pagina sale nella testata, accanto al titolo della sezione; il tasto Indietro
   *  del telefono torna lì invece di chiudere l'app (una voce di cronologia finché si è in una sotto-pagina). */
  function posizione(main: HTMLElement): void {
    if (ascolta) {
      ascolta = false;
      addEventListener('popstate', () => { if (pilotaOn() && !history.state?.imcPos) document.querySelector<HTMLElement>('.testata .indietro')?.click(); });
      // D5.1: ripasso delle Flashcard (visore aperto sul body) → pilota delle carte, caricato al primo ripasso
      // D5.4: appunto aperto (visore) → pilota degli Appunti
      const pilotaDi = (n: Node) => { const q = pilotaOn() && (n as Element).querySelector;
        if (q && (n as Element).querySelector('.carte-area')) void caricaChunk('carte-pilota.js', () => typeof CartePilota < 'u').then(() => CartePilota.aggancia(n as HTMLElement));
        else if (q && (n as Element).querySelector('.appunto-titolo')) void caricaChunk('appunti-pilota.js', () => typeof AppuntiPilota < 'u').then(() => AppuntiPilota.aggancia(n as HTMLElement)); };
      new MutationObserver(r => r.forEach(m => m.addedNodes.forEach(pilotaDi))).observe(document.body, { childList: true });
      // v0.82.1: un ripasso o un appunto aperto mentre questo modulo arrivava era già nel body, e l'osservatore non lo vedeva più
      [...document.body.children].forEach(pilotaDi);
    }
    const su = main.querySelector<HTMLElement>(':scope > .pagina > .btn-testo.indietro, :scope > div > .btn-testo.indietro:first-child');
    if (su) document.querySelector('.testata-tit h1')?.before(su);
    const sotto = !!document.querySelector('.testata .indietro'), segnata = history.state?.imcPos;
    if (sotto && !segnata) history.pushState({ imcPos: 1 }, '');
    else if (!sotto && segnata) history.back();   // tornati con i pulsanti dell'app: tolgo la voce in più
  }
  /** D5.5: le schede di Studio erano 6 azioni in una barra che scorreva (a 360 px «Crea» tagliato, «⋯» fuori vista).
   *  Restano 4 sezioni; «Crea» sale nella testata al posto del «+» del PC, «⋯» accanto alle sezioni. */
  function sezioni(main: HTMLElement): void {
    const seg = main.querySelector<HTMLElement>('.segmenti.scorre'), crea = seg?.querySelector('.crea-btn'), piu = document.querySelector('.testata-azioni .solo-pc');
    if (!seg || !crea) return;
    const riga = h('div.st-riga'); seg.before(riga);
    riga.append(seg, ...Array.from(seg.querySelectorAll(':scope > .tendina-btn, .seg-azioni > .tendina-btn'))); seg.querySelector('.seg-azioni')?.remove();
    seg.classList.remove('scorre'); if (piu) piu.replaceWith(crea); else document.querySelector('.testata-azioni')?.append(crea);   // U-096: in Studio il «+» non c'è più
  }
  let ascolta = true;   // l'ascoltatore si aggancia al primo disegno (i test Node caricano il chunk senza finestra)
  return {
    disegna(main: HTMLElement): void {
      posizione(main);
      if (UI.scheda === 'studio') sezioni(main);
      // D5.2: Calendario e Piano → pilota di Piani e Calendario, caricato alla prima visita
      if (UI.scheda === 'cal' || UI.scheda === 'studio' && UI.studioVista === 'piano') void caricaChunk('cal-pilota.js', () => typeof CalPilota < 'u').then(() => CalPilota.disegna(main));
      // D5.6: Studio › Statistiche → pilota dei Progressi
      if (UI.scheda === 'studio' && UI.studioVista === 'statistiche') void caricaChunk('prog-pilota.js', () => typeof ProgPilota < 'u').then(() => ProgPilota.disegna(main));
      // D5.7: Altro › Studio e AI, Calendario → pilota delle Impostazioni
      if (UI.scheda === 'altro' && /^(studio|calendario)$/.test(UI.altroSez || '')) void caricaChunk('set-pilota.js', () => typeof SetPilota < 'u').then(() => SetPilota.disegna(main));
      if (UI.scheda !== 'oggi') return;
      const pag = main.querySelector<HTMLElement>(':scope > .pagina');
      if (!pag || pag.classList.contains('og-pilota')) return;
      pag.classList.add('og-pilota');
      if (!pag.querySelector('.studia-ora')) return;   // stato vuoto: resta la guida «Inizia in 3 passi», solo restilizzata
      const testa = pag.querySelector('.oggi-esami') || pag.querySelector('.oggi-testa');
      testa?.after(riepilogo());
      let n = 0;
      pag.querySelectorAll<HTMLElement>(':scope > section.card').forEach(c => {
        if (c.classList.contains('adesso') || c.querySelector('.studia-ora')) return;
        const tit = c.querySelector(':scope > h2.card-titolo'), t = tit?.textContent || '';
        if (!t) return;
        const k = chiave(t), d = h('details.og-piega', { open: aperte.has(k), ontoggle: () => { d.open ? aperte.add(k) : aperte.delete(k); } },
          h('summary', null, h('span', null, t), icona('dx', 18))) as HTMLDetailsElement;
        tit!.remove(); c.replaceWith(d); d.append(c); n++;
      });
      if (n) pag.dataset.piegati = String(n);
    },
  };
})();
