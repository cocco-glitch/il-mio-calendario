// Wind al leggio (chunk leggio.js, caricato da lezione-voce.js quando la lezione si ascolta). 22/12/2026, ok dell'utente: idea A, livello «Viva».
// È lo stesso tasto di sempre (.masc-tasto): dal 23/12 sta sempre nella barra della lezione (07-chiedilezione.ts), fissa in alto. Finché la voce è accesa il disegno è a pezzi separati (stella e rombi si muovono; il nastro o la sciarpa stanno dietro il libro e non si disegnano).
// I gesti seguono la lettura: riga() e punto() li chiama l'evidenziatore di LezioneVoce, qui non c'è un orologio della voce. Senza un nuovo
// punto() per 300 ms Wind tace: bocca chiusa e corpo fermo (pausa, voce spenta, suono tolto). Con «riduci movimento» non si muove nulla.
// Eccezione ai 300 ms (ok utente, 22/12): respiro e giro di fine concetto, solo mentre la voce parla. Il resto entra ed esce in PASSO.
const Leggio = (() => {
  // 23/12 (richiesta dell'utente): leggio e libro davanti, e gli occhi che leggono. Gli occhi stanno in un <svg> loro (.lgo, sotto .lg: gli occhiali
  // restano davanti): così li muove il compositore, senza ridisegnare la pagina mentre la voce parla. Come in una lettura vera: 5 soste e ritorno a capo.
  // Interruttore per dispositivo in «Il tuo Wind» › Espressione; su iPhone e iPad parte spento, perché lì ogni lavoro in più può interrompere la voce.
  const RIGO = [-3.4, -1.7, 0, 1.7, 3.4].flatMap((x, k) => [k / 5.3, (k + .8) / 5.3].map(offset => ({ transform: 'translateX(' + x + '%)', offset }))).concat({ transform: 'translateX(-3.4%)', offset: 1 });
  const muoveOcchi = () => (localStorage.getItem('imc-wind-occhi') || (CSS.supports('-webkit-touch-callout', 'none') ? '0' : '1')) === '1';
  const PASSO = 280, RESPIRO = 3100, GIRO = 1100, ZITTO = 300;
  const p = (c: string, d: string) => '<path class="' + c + '" d="' + d + '"/>', cerchio = (c: string) => '<circle class="' + c + '" cx="50" cy="57" r="29"/>';
  const SVG = '<svg class="lg" viewBox="-2 -3 104 108" aria-hidden="true"><g class="lg-corpo">' + cerchio('m-b') + cerchio('m-a')
    + '<g class="lg-giro">' + p('lg-r lg-sx', 'M10.8 57 21 50.4 29.2 57 21 63.6Z') + p('lg-r lg-dx', 'M89.2 57 79 50.4 70.8 57 79 63.6Z')
    + p('m-g lg-stella', 'M50 9Q52.4 28 66.4 31 54 32.5 50 38.2 46 32.5 33.6 31 47.6 28 50 9Z') + '</g><g class="lg-viso">' + p('m-l lg-archi', 'M33 60Q39.5 50.5 46 60M54 60Q60.5 50.5 67 60')
    + p('m-l lg-cigli', 'M33.5 50.5Q39 48 44.5 50M55.5 50Q61 48 66.5 50.5') + p('m-l m-s lg-b0', 'M44.5 69Q50 73 55.5 69') + p('m-p lg-b1', 'M45.5 69Q50 67.5 54.5 69 50 75.5 45.5 69Z')
    + p('m-p lg-b2', 'M44 68Q50 66 56 68 50 82 44 68Z') + p('m-l m-s lg-b3', 'M44.5 71.5Q50 68.5 55.5 71.5') + '</g></g><g class="lg-libro">' + p('lg-legno', 'M12 97h76l-5 8H17Z') + p('lg-carta', 'M50 87Q35 80 16 84.5L12 98Q33 93 50 100 67 93 88 98L84 84.5Q65 80 50 87v12')
    + p('lg-righe', 'M21 89Q34 86.5 45 91M20 93.5Q33 90.5 45 95M55 91Q66 86.5 79 89M55 95Q67 90.5 80 93.5') + '</g></svg>';
  const OCCHI = '<svg class="lgo" viewBox="-2 -3 104 108" aria-hidden="true"><g class="lg-viso">' + p('m-l lg-occhi', 'M39.5 57v1M60.5 57v1') + '</g></svg>';
  /** Durata, faccia ('' = quella che ha), poi «parte:picco». La figura aggiunge il rombo che indica, la fine il giro. */
  const SU = 'felice|corpo:translateY(-4px)|stella:scale(1.2)|sx:translateY(-9px) rotate(-20deg)|dx:translateY(-9px) rotate(20deg)';
  const GESTI = { paragrafo: '550||corpo:translateY(-2.2px)', chiave: '600|felice|corpo:translateY(2.3px)|stella:scale(1.17) rotate(7deg)', figura: '1900||corpo:rotate(4deg)',
    domanda: '1800|chiede|corpo:rotate(9deg)', fine: GIRO + '|' + SU, giusta: '1000|' + SU, sbagliata: '1200|triste|corpo:rotate(-7deg)' };

  /** `ferma` (iPhone e iPad): mentre la voce parla nessun gesto e nessuna bocca, ogni ridisegno interrompe il suono (07-lezionevoce.ts). */
  function monta(barra: HTMLElement, corpo: HTMLElement, ferma = false) {
    const D = corpo.closest('dialog')!;
    let b: HTMLElement | null = null, s: SVGSVGElement, o: SVGSVGElement, m: HTMLElement, occhi: Animation | undefined, legg = false, pausa = false, poi = 0, tace = 0, volto = 0, n = 0, chiave = 2, lettere = '', vivi: Animation[] = [], espr: Animation[] = [];
    const parte = (x: string) => m.querySelector('.lg-' + x)!, base = () => { s.dataset.f = tace || legg ? 'parla' : 'felice'; };
    /** Va al picco in al più PASSO, ci resta fermo e torna; senza picco: un giro intero. */
    const anima = (x: string, picco: string, ms: number) => {
      const da = Math.min(.5, PASSO / ms);
      for (const e of x === 'corpo' ? [parte(x), o] : [parte(x)]) espr.push(e.animate(picco ? { transform: ['none', picco, picco, 'none'], offset: [0, da, 1 - da] } : { transform: ['rotate(0)', 'rotate(1turn)'] }, { duration: ms, composite: 'add' }));
    };
    const respira = (e: Element, a: string, z: string) => e.animate({ transform: [a, z] }, { duration: RESPIRO / 2, iterations: Infinity, direction: 'alternate', easing: 'ease-in-out' });
    function gesto(g: keyof typeof GESTI, giu = false): void {
      if (!b || ferma || !muovi()) return;
      const [ms, f, ...pezzi] = GESTI[g].split('|');
      if (f) { s.dataset.f = f; clearTimeout(volto); volto = window.setTimeout(base, +ms); }
      if (pausa) return;   // in pausa cambia solo il viso: Wind resta fermo
      if (g === 'figura') pezzi.push(giu ? 'dx:translate(5px,13px) rotate(42deg)' : 'dx:translate(10px,-3px)');
      pezzi.forEach(x => { const [k, picco] = x.split(':'); anima(k, picco, +ms); });
      if (g === 'fine') anima('giro', '', tace ? GIRO : PASSO);
    }
    /** La voce tace: bocca chiusa, respiro fermo, i gesti in corso tornano a riposo entro PASSO. */
    function zitto(): void {
      clearTimeout(tace); tace = 0; if (!b) return;
      vivi.forEach(a => a.pause()); clearTimeout(volto); delete s.dataset.b; base();
      espr.forEach(a => { if (a.playState === 'running') a.playbackRate = Math.max(1, (Number(a.effect!.getTiming().duration) - Number(a.currentTime)) / PASSO); });
    }
    /** Sguardo: sul libro del leggio; se il paragrafo nomina una figura, verso il suo nome. */
    function guarda(el?: Element | null): void {
      const r = el?.getBoundingClientRect(), q = b!.getBoundingClientRect(), x = r ? r.x + 80 - q.x : 0, y = r ? r.y - q.y : 1, n = Math.hypot(x, y) / 2.4;
      if (muovi()) { m.style.setProperty('--gx', x / n + 'px'); m.style.setProperty('--gy', y / n + 'px'); }
    }
    function prendi(): void {
      if (b || !(b = barra.querySelector<HTMLElement>('.masc-tasto'))) return;
      m = b.querySelector<HTMLElement>('.masc')!; m.insertAdjacentHTML('beforeend', OCCHI + SVG); s = m.querySelector<SVGSVGElement>('.lg')!; o = m.querySelector<SVGSVGElement>('.lgo')!; base(); if (typeof Mascotte !== 'undefined') Mascotte.vesti(m);
    }
    // esito appena dato (.qz-appena, anche il «perché» giudicato dopo) e Wind che arriva in ritardo
    const mo = new MutationObserver(rr => { prendi(); rr.forEach(r => r.addedNodes.forEach(x => {
      const e = x instanceof Element && x.closest('.qz-appena') && x.querySelector('.qz-verdetto'); if (e) gesto(e.matches('.ok') ? 'giusta' : 'sbagliata'); })); });
    prendi(); mo.observe(D, { childList: true, subtree: true });
    // 24/12: girando il telefono il testo si rimpagina e il paragrafo che si sente finiva fuori dallo schermo fino a quello dopo. In pausa la pagina non si muove; `resize` scatta anche per la tastiera
    const verso = matchMedia('(orientation:portrait)'), gira = () => { if (!pausa) corpo.querySelector('p.ora')?.scrollIntoView({ block: 'nearest' }); }; verso.addEventListener('change', gira);
    return {
      /** Inizia una riga: `el` = il paragrafo che si sente (null: il titolo). */
      riga(el: Element | null): void {
        chiave = 2; lettere = ''; if (!b) return; guarda(); if (!el) return;
        const nudo = el.cloneNode(true) as Element; nudo.querySelectorAll('.linguetta').forEach(x => x.remove()); lettere = nudo.textContent!.toLowerCase();
        // parola chiave: un corsivo breve; se no il nome del concetto. Nessuno dei due: nessun cenno
        const c = [...el.querySelectorAll('em')].map(x => x.textContent!).find(x => x.length < lettere.length / 2) || corpo.querySelector('.lz-pos')!.textContent!.replace(/^.*? · /, '');
        const k = lettere.indexOf(c.toLowerCase()), fig = el.querySelector('.lz-rim'); if (k >= 0) chiave = (k + c.length / 2) / lettere.length;
        if (fig) { guarda(fig); gesto('figura', fig.getBoundingClientRect().y > b.getBoundingClientRect().bottom); } else gesto('paragrafo');
      },
      /** La voce è al punto `f` (0–1) della riga: bocca sulla vocale, cenno alla parola chiave. */
      punto(f: number): void {
        if (!b || !muovi()) return;
        const muta = !tace; clearTimeout(tace); tace = window.setTimeout(zitto, ZITTO);
        if (muta) { base(); if (!(vivi[0]?.effect as KeyframeEffect | undefined)?.target?.isConnected) vivi = [respira(parte('corpo'), 'translateY(1px)', 'translateY(-1px)')]; vivi.forEach(a => a.play()); }
        const k = Math.round(f * lettere.length), z = lettere.slice(k, k + 2).normalize('NFD');
        const o = f >= .97 ? '0' : !lettere ? String(n % 3) : /[aeo]/.test(z) ? '2' : /[iuy]/.test(z) ? '1' : '0'; if (s.dataset.b !== o) s.dataset.b = o;
        if (++n % 26 === 0) anima('occhi', 'scaleY(.1)', 180);
        if (f >= chiave) { chiave = 2; gesto('chiave'); }
      },
      /** La voce legge (o no): occhi sul libro, e scorrono le righe se l'interruttore è acceso. Chiamata a ogni cambio di stato: agisce solo se cambia. */
      legge(si: boolean, inPausa = false): void {
        if (si || inPausa) clearTimeout(poi);
        if (inPausa && !pausa) zitto(); pausa = inPausa; if (!b || si === legg) return; legg = si; base();
        if (!si) occhi?.cancel(); else if (muovi() && muoveOcchi()) occhi = o.animate(RIGO, { duration: 1500, iterations: Infinity });   // senza `composite: 'add'`: con quello il browser la calcola sul thread principale, 60 volte al secondo
      },
      /** Lettura finita. Con `q` (finito il concetto) Wind fa il giro e si volge alle domande, in silenzio; se intanto si torna a leggere, no. */
      fine(q: boolean): void {
        this.legge(false); zitto(); if (!b) return; guarda();
        if (q) { gesto('fine'); poi = window.setTimeout(() => gesto('domanda'), GIRO); }
      },
      via(): void {
        zitto(); clearTimeout(poi); mo.disconnect(); verso.removeEventListener('change', gira); if (!b) return;
        occhi?.cancel(); o.remove(); s.remove(); b = null;
      },
    };
  }
  return { monta };
})();
