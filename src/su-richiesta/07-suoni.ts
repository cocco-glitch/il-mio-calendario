// ============================================================
// su-richiesta/07-suoni.ts — D2 (03/12/2026): suoni dell'app oltre al clic di tap.
// 14/12: set «Matita e carta» (decisione del 13/12, mockup design/notte-1314/effetti,
// set matitaA): fruscio di matita filtrato con grana, più una nota morbida che dice
// l'esito anche a volume basso (giusta sale, sbagliata scende). Tutto sintetizzato
// con Web Audio (niente file), caricato al primo suono.
// Categorie: navigazione (apertura di un pannello), quiz (giusta / sbagliata),
// traguardi (fine quiz). Volume per tipo in Altro › Aspetto › «Volume e prova».
// L'interruttore generale resta imp().suono (acceso di predefinito).
// ============================================================

const Suoni = (() => {
  type Cat = 'nav' | 'rimbalzo' | 'giusta' | 'sbagliata' | 'traguardo';
  type Gruppo = 'nav' | 'quiz' | 'traguardi';
  type Uscita = [AudioContext, GainNode];
  const GRUPPO: Record<Cat, Gruppo> = { nav: 'nav', rimbalzo: 'nav', giusta: 'quiz', sbagliata: 'quiz', traguardo: 'traguardi' };
  const PREDEF: Record<Gruppo, number> = { nav: 0.3, quiz: 0.5, traguardi: 0.6 };
  // Guadagno per suono: stessa intensità (RMS su 30 ms) dei suoni di prima allo stesso volume,
  // misurata in Chromium con OfflineAudioContext, mediana di 12 rese (il rumore cambia ogni volta).
  const LIVELLO: Record<Cat, number> = { nav: 0.28, rimbalzo: 0.42, giusta: 0.49, sbagliata: 0.35, traguardo: 0.61 };
  const ultimo: Partial<Record<Cat, number>> = {};

  /** Tratto di matita: rumore bianco che entra in 15% e si spegne nell'ultimo 35%,
   *  con la «grana» della carta (pressione che trema ogni 4 ms), poi un filtro che scorre da f a f2. */
  function tratto([c, d]: Uscita, t: number, dur: number, f: number, f2: number, q: number, grana: number, vol = 1): void {
    const n = Math.ceil(c.sampleRate * dur), b = c.createBuffer(1, n, c.sampleRate), x = b.getChannelData(0), passo = Math.round(c.sampleRate * 0.004);
    let g = 1, meta = 1;
    for (let i = 0; i < n; i++) {
      if (i % passo === 0) meta = 1 - grana * Math.random();
      g += (meta - g) * 0.02;
      x[i] = (Math.random() * 2 - 1) * g * Math.min(1, i / n / 0.15) * Math.min(1, (1 - i / n) / 0.35);
    }
    const s = c.createBufferSource(), fl = c.createBiquadFilter(), v = c.createGain();
    s.buffer = b; fl.type = f2 ? 'bandpass' : 'lowpass'; fl.Q.value = q; v.gain.value = vol;
    fl.frequency.setValueAtTime(f, t); if (f2) fl.frequency.exponentialRampToValueAtTime(f2, t + dur);
    s.connect(fl); fl.connect(v); v.connect(d); s.start(t);
  }

  /** Nota con attacco breve e coda esponenziale; f2 = glissando verso il basso. */
  function nota([c, d]: Uscita, f: number, t: number, dur: number, vol: number, tipo: OscillatorType = 'triangle', att = 0.004, f2 = 0): void {
    const o = c.createOscillator(), g = c.createGain();
    o.type = tipo; o.frequency.setValueAtTime(f, t); if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + dur);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + att); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g); g.connect(d); o.start(t); o.stop(t + dur + 0.02);
  }

  const SUONO: Record<Cat, (u: Uscita, t: number) => void> = {
    // foglio sfogliato: un tratto che sale
    rimbalzo: (u, t) => { nota(u, 470, t, .12, .8, 'sine', .004, 185); nota(u, 550, t + .055, .14, .44, 'sine', .006, 880); },
    nav: (u, t) => tratto(u, t, 0.12, 1100, 2900, 0.8, 0.5),
    // spunta in due tratti + due note che salgono (sol, re)
    giusta: (u, t) => { tratto(u, t, 0.045, 2600, 3600, 1.3, 0.6); tratto(u, t + 0.06, 0.11, 3000, 5200, 1.3, 0.6, 0.85); nota(u, 784, t + 0.05, 0.14, 0.3); nota(u, 1175, t + 0.12, 0.24, 0.28); },
    // due colpi di gomma, cupi, + una nota che scende (do → la)
    sbagliata: (u, t) => { tratto(u, t, 0.07, 900, 0, 0.7, 0.8); tratto(u, t + 0.09, 0.08, 780, 0, 0.7, 0.8, 0.85); nota(u, 262, t + 0.02, 0.24, 0.4, 'sine', 0.012, 220); },
    // pagina che gira + arpeggio do-mi-sol-do
    traguardo: (u, t) => { tratto(u, t, 0.24, 700, 3600, 0.7, 0.4, 0.8); [523, 659, 784].forEach((f, i) => nota(u, f, t + 0.14 + i * 0.08, 0.2, 0.26)); nota(u, 1047, t + 0.38, 0.5, 0.28); },
  };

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
      const uscita = c.createGain();
      uscita.gain.value = v * LIVELLO[cat]; uscita.connect(c.destination);
      SUONO[cat]([c, uscita], c.currentTime + 0.01);
    } catch (_) { /* senza audio */ }
  }

  /** Foglio «Volume e prova»: un cursore e un tasto di prova per ogni tipo di suono. */
  /** 19/12 (Fase 1 punto 6): un foglio solo per voce di Ascolta, velocità e volumi (prima tre righe di Aspetto). */
  function foglioVoce(salva: (mod: Partial<Impostazioni>) => void): void {
    const i = imp() as any;
    const cursore = (etichetta: string, valore: number, cambia: (n: number) => void, prova: () => void) =>
      riga(etichetta,
          h('input', { type: 'range', min: '0', max: '1', step: '0.05', value: String(valore), 'aria-label': 'Volume: ' + etichetta,
            onchange: (e: Event) => { cambia(+(e.target as HTMLInputElement).value); prova(); } }),
          h('button.btn.neutro.piccolo', { type: 'button', 'aria-label': 'Prova: ' + etichetta, onclick: prova }, 'Prova'));
    const volumi = (g: Gruppo, n: number) => salva({ volumi: { ...((imp() as any).volumi || {}), [g]: n } } as any);
    foglio({
      titolo: 'Voce e volume',
      corpo: h('div', null,
        // la voce e la velocità sono le stesse del 🔊 tenuto premuto e della lezione (Ascolta.scegli, Ascolta.metti)
        riga('Voce di Ascolta', h('button.btn.neutro.piccolo', { type: 'button', onclick: Ascolta.scegli }, 'Scegli e prova')),
        riga('Velocità della voce', selettore([...Ascolta.RITMI].sort((a, b) => a - b).map(r => [String(r), Ascolta.nomeRitmo(r)] as [string, string]), String(Ascolta.ritmo()), function (this: HTMLSelectElement) { Ascolta.metti(Number(this.value)); })),
        h('div.gruppo-titolo', null, 'Volume'),
        cursore('Tocco', typeof i.volumeTap === 'number' ? i.volumeTap : 0.35, n => salva({ volumeTap: n } as any), () => Tocco.clic(1)),
        cursore('Pannelli', volume('nav'), n => volumi('nav', n), () => suona('nav', true)),
        cursore('Quiz', volume('quiz'), n => volumi('quiz', n), () => { suona('giusta', true); setTimeout(() => suona('sbagliata', true), 420); }),
        cursore('Fine quiz', volume('traguardi'), n => volumi('traguardi', n), () => suona('traguardo', true)),
        h('p.tenue.piccolo', null, 'Volume a zero spegne solo quel tipo. Per spegnere tutto usa «Suoni» nella scheda.')),
    });
  }

  return { suona, foglioVoce };
})();
