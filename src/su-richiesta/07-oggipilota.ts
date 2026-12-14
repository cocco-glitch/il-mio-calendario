// D4 (03/12/2026) pilota di Oggi e della navigazione, nato in direzione B «Vivace» (ritirata il 13/12/2026: aspetto dai token di A). Dietro lo stesso interruttore del quiz, «Nuovo aspetto (prova)».
// Solo UI: dopo il disegno di Oggi aggiunge il riepilogo (prossimo esame, ripassi, studio di oggi) e piega i riquadri
// sotto «Adesso», così resta un solo «Inizia» in vista. Non cambia dati, coda, FSRS né l'ordine scelto dei riquadri.
const OggiPilota = (() => {
  const aperte = new Set<string>();   // riquadri aperti dall'utente: restano aperti ai ridisegni della visita
  const chiave = (t: string) => t.replace(/\s*\(\d+\)$/, '').trim();
  function riepilogo(): HTMLElement {
    const es = esamiNoti().filter(e => giorniA(e.data) >= 0).sort((a, b) => a.data < b.data ? -1 : 1)[0];
    const rip = CodaRipasso.dovuti().reduce((t, e) => t + e.n, 0);
    const voci = Studio.vociDelGiorno(oggi()).filter(x => !x.v.speciale), fatte = voci.filter(x => Studio.stepFatto(x.v.k, x.p)).length;
    // 14/12 effetti: la cifra cambiata dall'ultimo disegno scorre (rullo); la chiave è la tessera
    const tessera = (cifra: string, eti: string, f: () => void, pieno = 0, k = eti) => h('button.og-tessera', { type: 'button', onclick: f },
      h('b', null, rullo('og-' + k, cifra)), h('span', null, eti), pieno ? h('i.og-barra', { style: { '--og': Math.round(pieno * 100) + '%' } }) : null);
    const studio = (v: 'esami' | 'piano') => () => vaiStudio(v);   // U-058: «step di oggi» apre il Piano, non l'ultima vista guardata
    const rg = righello();
    return h('div.og-riepilogo', { role: 'group', 'aria-label': 'Riepilogo di oggi' }, rg,
      es ? tessera(giorniA(es.data) === 0 ? 'Oggi' : giorniA(es.data) + ' gg', 'all’esame', studio('esami'), 0, 'esame') : tessera('—', 'nessun esame', studio('esami')),
      tessera(rip ? String(rip) : '✓', rip === 1 ? 'ripasso' : rip ? 'ripassi' : 'ripassi in pari', () => piega('.ripassa', true), 0, 'ripassi'),
      voci.length ? tessera(fatte + '/' + voci.length, 'step di oggi', studio('piano'), fatte / voci.length, 'step') : tessera('—', Studio.pkPiani().length ? 'niente oggi' : 'nessun piano', studio('piano')));
  }
  /** R13 A, allineamento 2 (14/12): barra unica «piano + giorni» a righello. Celle = gli step del piano in corso raggruppati in
   *  al massimo 7, riempite d'evidenziatore per la parte fatta; tacche = i giorni del piano (al massimo 29, lunga ogni 7);
   *  segno = oggi nel tempo del piano. Solo lettura: niente dati nuovi. */
  function righello(): HTMLElement | null {
    const oggiK = ymd(oggi()), estremi = (q: PkPiano) => q.giorni.map(g => g.data).filter(Boolean).sort();
    // il piano in corso: finisce oggi o dopo; fra più piani, quello che finisce prima (l'esame più vicino)
    const p = Studio.pianiAttivi().filter(q => { const e = estremi(q); return e.length > 1 && e[e.length - 1] >= oggiK; })
      .sort((a, b) => { const x = estremi(a), y = estremi(b); return x[x.length - 1] < y[y.length - 1] ? -1 : 1; })[0];
    if (!p) return null;
    const date = estremi(p);
    const passi = p.giorni.flatMap(g => g.voci.filter(v => !v.speciale)); if (!passi.length) return null;
    const n = Math.min(7, passi.length), fatti = passi.map(v => Studio.stepFatto(v.k, p));
    const celle = Array.from({ length: n }, (_, i) => { const a = Math.floor(i * passi.length / n), b = Math.floor((i + 1) * passi.length / n);
      const f = fatti.slice(a, b); return f.filter(Boolean).length / Math.max(1, f.length); });
    const t0 = new Date(date[0]).getTime(), t1 = new Date(date[date.length - 1]).getTime(), gg = Math.round((t1 - t0) / 864e5) + 1;
    const fr = Math.max(0, Math.min(1, (oggi().getTime() - t0) / Math.max(1, t1 - t0)));
    const tacche = Math.min(29, gg), tot = fatti.filter(Boolean).length;
    return h('div.righello', { role: 'img', 'aria-label': 'Piano «' + (p.titolo || 'di studio') + '»: ' + tot + ' step fatti su ' + passi.length + '; oggi al ' + Math.round(fr * 100) + '% del tempo del piano' },
      h('div.righello-passi', null, ...celle.map(c => h('i', { style: { '--p': c.toFixed(3) } }))),
      h('div.righello-tacche', null, ...Array.from({ length: tacche }, (_, i) => h(i % 7 === 0 ? 's.lunga' : 's'))),
      h('span.righello-oggi', { style: { '--oggi': (fr * 100).toFixed(1) + '%' } }));
  }
  /** Apre il riquadro piegato che contiene `sel` e lo porta in vista. */
  function piega(sel: string, apri: boolean): void {
    const d = document.querySelector(sel)?.closest('details');
    if (d) { d.open = apri; d.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
  }
  /** Posizione: il «‹ indietro» della pagina sale nella testata, accanto al titolo della sezione. Il tasto Indietro del telefono
   *  è uno solo per i due aspetti (U-144, guardiaIndietro in 08-viste.ts): D3 parte 2 ha tolto la cronologia propria del pilota,
   *  che col pilota acceso non chiudeva i fogli, non tornava a Oggi da Altro e non avvisava prima di uscire. */
  function posizione(main: HTMLElement): void {
    if (ascolta) {
      ascolta = false;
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
