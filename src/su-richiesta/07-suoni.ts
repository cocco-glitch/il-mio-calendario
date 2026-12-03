// ============================================================
// su-richiesta/07-suoni.ts — D2 (03/12/2026): suoni dell'app oltre al clic di tap.
// Note sintetizzate al volo con Web Audio (niente file), caricate al primo suono.
// Categorie: navigazione (apertura di un pannello), quiz (giusta / sbagliata),
// traguardi (fine quiz). Volume per tipo in Altro › Aspetto › «Volume e prova».
// L'interruttore generale resta imp().suono (acceso di predefinito).
// ============================================================

const Suoni = (() => {
  type Cat = 'nav' | 'giusta' | 'sbagliata' | 'traguardo';
  type Gruppo = 'nav' | 'quiz' | 'traguardi';
  // [frequenza Hz, inizio s, durata s]
  const NOTE: Record<Cat, [number, number, number][]> = {
    nav: [[740, 0, 0.05]],
    giusta: [[660, 0, 0.09], [990, 0.075, 0.16]],
    sbagliata: [[330, 0, 0.12], [262, 0.1, 0.2]],
    traguardo: [[523, 0, 0.1], [659, 0.09, 0.1], [784, 0.18, 0.1], [1047, 0.27, 0.3]],
  };
  const GRUPPO: Record<Cat, Gruppo> = { nav: 'nav', giusta: 'quiz', sbagliata: 'quiz', traguardo: 'traguardi' };
  const PREDEF: Record<Gruppo, number> = { nav: 0.3, quiz: 0.5, traguardi: 0.6 };
  const ultimo: Partial<Record<Cat, number>> = {};

  function volume(g: Gruppo): number { const v = ((imp() as any).volumi || {})[g]; return typeof v === 'number' ? v : PREDEF[g]; }

  function suona(cat: Cat, prova = false): void {
    if (!prova && !Tocco.attivo()) return;
    const adesso = performance.now();
    if ((ultimo[cat] || 0) > adesso - 120) return; // niente ripetizioni a raffica
    ultimo[cat] = adesso;
    const c = Tocco.contesto(), v = volume(GRUPPO[cat]);
    if (!c || v <= 0) return;
    if (c.state === 'suspended') c.resume().catch(() => { /* niente */ });
    try {
      const t0 = c.currentTime + 0.01, uscita = c.createGain();
      uscita.gain.value = v * 0.22; uscita.connect(c.destination);
      for (const [f, ini, dur] of NOTE[cat]) {
        const o = c.createOscillator(), g = c.createGain();
        o.type = cat === 'sbagliata' ? 'triangle' : 'sine';
        o.frequency.setValueAtTime(f, t0 + ini);
        g.gain.setValueAtTime(0.0001, t0 + ini);
        g.gain.exponentialRampToValueAtTime(1, t0 + ini + 0.012);
        g.gain.exponentialRampToValueAtTime(0.0001, t0 + ini + dur);
        o.connect(g); g.connect(uscita);
        o.start(t0 + ini); o.stop(t0 + ini + dur + 0.02);
      }
    } catch (_) { /* senza audio */ }
  }

  /** Foglio «Volume e prova»: un cursore e un tasto di prova per ogni tipo di suono. */
  function foglioVolumi(salva: (mod: Partial<Impostazioni>) => void): void {
    const i = imp() as any;
    const cursore = (etichetta: string, valore: number, cambia: (n: number) => void, prova: () => void) =>
      riga(etichetta,
          h('input', { type: 'range', min: '0', max: '1', step: '0.05', value: String(valore), 'aria-label': 'Volume: ' + etichetta,
            onchange: (e: Event) => { cambia(+(e.target as HTMLInputElement).value); prova(); } }),
          h('button.btn.neutro.piccolo', { type: 'button', 'aria-label': 'Prova: ' + etichetta, onclick: prova }, 'Prova'));
    const volumi = (g: Gruppo, n: number) => salva({ volumi: { ...((imp() as any).volumi || {}), [g]: n } } as any);
    foglio({
      titolo: 'Volume e prova',
      corpo: h('div', null,
        cursore('Tocco', typeof i.volumeTap === 'number' ? i.volumeTap : 0.35, n => salva({ volumeTap: n } as any), () => Tocco.clic(1)),
        cursore('Pannelli', volume('nav'), n => volumi('nav', n), () => suona('nav', true)),
        cursore('Quiz', volume('quiz'), n => volumi('quiz', n), () => { suona('giusta', true); setTimeout(() => suona('sbagliata', true), 420); }),
        cursore('Fine quiz', volume('traguardi'), n => volumi('traguardi', n), () => suona('traguardo', true)),
        h('p.tenue.piccolo', null, 'Volume a zero spegne solo quel tipo. Per spegnere tutto usa «Suoni» nella scheda.')),
    });
  }

  return { suona, foglioVolumi };
})();
