// D4 (03/12/2026) pilota di Oggi e della navigazione, nato in direzione B «Vivace» (ritirata il 13/12/2026: aspetto dai token di A). Sempre attivo dal 19/12 (tolto l'aspetto classico).
// Solo UI: posizione del «‹ indietro», sezioni di Studio e caricamento dei piloti delle altre schede. Dal 19/12 Oggi non passa più di qui.
const OggiPilota = (() => {
  // 19/12 (Oggi a 3 elementi): riepilogo, righello e riquadri piegati di Oggi non stanno più qui: Oggi si disegna una volta sola (vistaOggi).
  /** Posizione: il «‹ indietro» della pagina sale nella testata, accanto al titolo della sezione. Il tasto Indietro del telefono
   *  è uno solo per i due aspetti (U-144, guardiaIndietro in 08-viste.ts): D3 parte 2 ha tolto la cronologia propria del pilota,
   *  che col pilota acceso non chiudeva i fogli, non tornava a Oggi da Altro e non avvisava prima di uscire. */
  function posizione(main: HTMLElement): void {
    if (ascolta) {
      ascolta = false;
      // D5.1: ripasso delle Flashcard (visore aperto sul body) → pilota delle carte, caricato al primo ripasso
      // D5.4: appunto aperto (visore) → pilota degli Appunti
      const pilotaDi = (n: Node) => { const q = n instanceof Element;
        if (q && (n as Element).querySelector('.carte-area')) void caricaChunk('carte-pilota.js', () => typeof CartePilota < 'u').then(() => CartePilota.aggancia(n as HTMLElement), () => undefined);
        else if (q && (n as Element).querySelector('.appunto-titolo')) void caricaChunk('appunti-pilota.js', () => typeof AppuntiPilota < 'u').then(() => AppuntiPilota.aggancia(n as HTMLElement), () => undefined); };
      new MutationObserver(r => r.forEach(m => m.addedNodes.forEach(pilotaDi))).observe(document.body, { childList: true });
      // v0.82.1: un ripasso o un appunto aperto mentre questo modulo arrivava era già nel body, e l'osservatore non lo vedeva più
      [...document.body.children].forEach(pilotaDi);
    }
    const su = main.querySelector<HTMLElement>(':scope > .pagina > .btn-testo.indietro, :scope > div > .btn-testo.indietro:first-child');
    if (su) document.querySelector('.testata-tit h1')?.before(su);
  }
  /** D5.5: le schede di Studio erano 6 azioni in una barra che scorreva (a 360 px «Crea» tagliato, «⋯» fuori vista).
   *  Restano 3 sezioni; «Crea» sale nella testata al posto del «+» del PC, «Altro» accanto alle sezioni. */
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
      if (!main.isConnected) return;   // La testata può già appartenere al disegno successivo.
      posizione(main);
      if (UI.scheda === 'studio') sezioni(main);
      // D5.2: Calendario e Piano → pilota di Piani e Calendario, caricato alla prima visita
      if (UI.scheda === 'cal' || UI.scheda === 'studio' && vistaStudioBase() === 'piano') void caricaChunk('cal-pilota.js', () => typeof CalPilota < 'u').then(() => CalPilota.disegna(main), () => undefined);
      // D5.6: Studio › Statistiche → pilota dei Progressi
      if (UI.scheda === 'studio' && vistaStudioBase() === 'statistiche') void caricaChunk('prog-pilota.js', () => typeof ProgPilota < 'u').then(() => ProgPilota.disegna(main), () => undefined);
      // D5.7: Altro › Studio e AI, Calendario, Aspetto → pilota delle Impostazioni
      if (UI.scheda === 'altro' && /^(studio|calendario|aspetto)$/.test(UI.altroSez || '')) void caricaChunk('set-pilota.js', () => typeof SetPilota < 'u').then(() => SetPilota.disegna(main), () => undefined);
    },
  };
})();
