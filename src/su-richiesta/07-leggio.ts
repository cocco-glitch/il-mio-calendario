// Wind al leggio (chunk leggio.js, caricato da lezione-voce.js quando la lezione si ascolta). 22/12/2026, ok dell'utente: idea A, livello «Viva».
// È lo stesso tasto di sempre (.masc-tasto), spostato nella barra della voce: mai due Wind. Se la barra scorre via torna a volare e il posto
// glielo trova PostoWind (evento «wind-posa»). Finché la voce è accesa il disegno è a pezzi separati (stella, rombi e nastro si muovono).
// I gesti seguono la lettura: riga() e punto() li chiama l'evidenziatore di LezioneVoce, qui non c'è un orologio della voce. Senza un nuovo
// punto() per 300 ms Wind tace: bocca chiusa e corpo fermo (pausa, voce spenta, suono tolto). Con «riduci movimento» non si muove nulla.
// Eccezione ai 300 ms (ok utente, 22/12): respiro e giro di fine concetto, solo mentre la voce parla. Il resto entra ed esce in PASSO.
const Leggio = (() => {
  const PASSO = 280, RESPIRO = 3100, GIRO = 1100, ZITTO = 300;
  const p = (c: string, d: string) => '<path class="' + c + '" d="' + d + '"/>', cerchio = (c: string) => '<circle class="' + c + '" cx="50" cy="57" r="29"/>';
  const SVG = '<svg class="lg" viewBox="-2 -3 104 108" aria-hidden="true"><g class="lg-corpo">' + p('m-g lg-nastro', 'M43 84h14v20l-7-5.5-7 5.5Z') + cerchio('m-b') + cerchio('m-a')
    + '<g class="lg-giro">' + p('lg-r lg-sx', 'M10.8 57 21 50.4 29.2 57 21 63.6Z') + p('lg-r lg-dx', 'M89.2 57 79 50.4 70.8 57 79 63.6Z')
    + p('m-g lg-stella', 'M50 9Q52.4 28 66.4 31 54 32.5 50 38.2 46 32.5 33.6 31 47.6 28 50 9Z') + '</g><g class="lg-viso">' + p('m-l lg-archi', 'M33 60Q39.5 50.5 46 60M54 60Q60.5 50.5 67 60')
    + p('m-l lg-occhi', 'M39.5 57v1M60.5 57v1') + p('m-l m-s lg-b0', 'M44.5 69Q50 73 55.5 69') + p('m-p lg-b1', 'M45.5 69Q50 67.5 54.5 69 50 75.5 45.5 69Z')
    + p('m-p lg-b2', 'M44 68Q50 66 56 68 50 82 44 68Z') + p('m-l m-s lg-b3', 'M44.5 71.5Q50 68.5 55.5 71.5') + '</g></g></svg>';
  /** Durata, faccia ('' = quella che ha), poi «parte:picco». La figura aggiunge il rombo che indica, la fine il giro. */
  const SU = 'felice|corpo:translateY(-4px)|stella:scale(1.2)|sx:translateY(-9px) rotate(-20deg)|dx:translateY(-9px) rotate(20deg)';
  const GESTI = { paragrafo: '550||corpo:translateY(-2.2px)', chiave: '600|felice|corpo:translateY(2.3px)|stella:scale(1.17) rotate(7deg)', figura: '1900||corpo:rotate(4deg)',
    domanda: '1800|chiede|corpo:rotate(9deg)', fine: GIRO + '|' + SU, giusta: '1000|' + SU, sbagliata: '1200|triste|corpo:rotate(-7deg)' };

  /** `ferma` (iPhone e iPad): mentre la voce parla nessun gesto e nessuna bocca, ogni ridisegno interrompe il suono (07-lezionevoce.ts). */
  function monta(barra: HTMLElement, corpo: HTMLElement, ferma = false) {
    const D = corpo.closest('dialog')!;
    let b: HTMLElement | null = null, s: SVGSVGElement, casa = '', tace = 0, volto = 0, n = 0, vista = true, chiave = 2, lettere = '', vivi: Animation[] = [], espr: Animation[] = [];
    const parte = (x: string) => s.querySelector('.lg-' + x)!, base = () => { s.dataset.f = tace ? 'parla' : 'felice'; };
    /** Va al picco in al più PASSO, ci resta fermo e torna; senza picco: un giro intero. */
    const anima = (x: string, picco: string, ms: number) => {
      const da = Math.min(.5, PASSO / ms);
      espr.push(parte(x).animate(picco ? { transform: ['none', picco, picco, 'none'], offset: [0, da, 1 - da] } : { transform: ['rotate(0)', 'rotate(1turn)'] }, { duration: ms, composite: 'add' }));
    };
    const respira = (e: Element, a: string, z: string) => e.animate({ transform: [a, z] }, { duration: RESPIRO / 2, iterations: Infinity, direction: 'alternate', easing: 'ease-in-out' });
    function gesto(g: keyof typeof GESTI, giu = false): void {
      if (!b || ferma || !muovi()) return;
      const [ms, f, ...pezzi] = GESTI[g].split('|');
      if (f) { s.dataset.f = f; clearTimeout(volto); volto = window.setTimeout(base, +ms); }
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
    /** Sguardo verso ciò che si legge: sotto in verticale, a destra nel leggio a colonna. */
    function guarda(el?: Element | null): void {
      const r = el?.getBoundingClientRect(), q = b!.getBoundingClientRect(), x = r ? r.x + 80 - q.x : 0, y = r ? r.y - q.y : 0, m = Math.hypot(x, y) / 2.4 || 1;
      if (muovi()) s.style.cssText = '--gx:' + x / m + 'px;--gy:' + y / m + 'px';
    }
    /** Lo stesso tasto passa dalla barra al dialog e ritorno. FLIP: è già nel posto nuovo, si anima solo la differenza (transform, PASSO). */
    function sposta(dentro: boolean): void {
      if (!b || dentro === (b.parentElement === barra)) return;
      const da = b.getBoundingClientRect(), f = document.activeElement === b;
      b.getAnimations().forEach(a => a.cancel());
      if (dentro) { casa = b.style.cssText; b.style.visibility = ''; barra.prepend(b); } else { b.style.cssText = casa; D.append(b); }
      if (f) b.focus({ preventScroll: true });   // spostato nel DOM il tasto perderebbe il fuoco
      if (!dentro && !b.dispatchEvent(new CustomEvent('wind-posa', { detail: da, cancelable: true })) || !muovi()) return;
      const a = b.getBoundingClientRect(), m = (da.width - a.width) / 2, z = zoomDi(b);
      b.animate({ transform: ['translate(' + (da.x - a.x + m) / z + 'px,' + (da.y - a.y + m) / z + 'px) scale(' + da.width / a.width + ')', 'none'] }, { duration: PASSO, easing: 'ease-out' });
    }
    function prendi(): void {
      if (b || !(b = D.querySelector<HTMLElement>('.masc-tasto'))) return;
      b.querySelector('.masc')!.insertAdjacentHTML('beforeend', SVG); s = b.querySelector<SVGSVGElement>('.lg')!; base(); if (typeof Vento !== 'undefined') Vento.vesti(b.firstElementChild as HTMLElement);
      sposta(vista);
    }
    const io = new IntersectionObserver(r => { const k = r[r.length - 1].intersectionRatio; vista = k > .9 || k > .5 && vista; sposta(vista); }, { root: D, threshold: [.5, .92] });
    // esito appena dato (.qz-appena, anche il «perché» giudicato dopo) e Wind che arriva in ritardo
    const mo = new MutationObserver(rr => { prendi(); rr.forEach(r => r.addedNodes.forEach(x => {
      const e = x instanceof Element && x.closest('.qz-appena') && x.querySelector('.qz-verdetto'); if (e) gesto(e.matches('.ok') ? 'giusta' : 'sbagliata'); })); });
    prendi(); io.observe(barra); mo.observe(D, { childList: true, subtree: true });
    return {
      /** Inizia una riga: `el` = il paragrafo che si sente (null: titolo o, con `q`, l'invito alle domande). */
      riga(el: Element | null, q: boolean): void {
        barra.classList.add('legge'); chiave = 2; lettere = ''; if (!b) return; guarda(el);
        if (q) { gesto('fine'); setTimeout(() => { if (tace) gesto('domanda'); }, GIRO); } if (!el) return;
        lettere = [...el.childNodes].map(x => x instanceof Element && x.matches('.linguetta') ? '' : x.textContent).join('').toLowerCase();
        // parola chiave: un corsivo breve; se no il nome del concetto. Nessuno dei due: nessun cenno
        const c = [...el.querySelectorAll('em')].map(x => x.textContent!).find(x => x.length < lettere.length / 2) || corpo.querySelector('.lz-pos')!.textContent!.replace(/^.*? · /, '');
        const k = lettere.indexOf(c.toLowerCase()), fig = el.nextElementSibling; if (k >= 0) chiave = (k + c.length / 2) / lettere.length;
        if (fig?.matches('.lz-fig')) { guarda(fig); gesto('figura', fig.getBoundingClientRect().y > b.getBoundingClientRect().bottom); } else gesto('paragrafo');
      },
      /** La voce è al punto `f` (0–1) della riga: bocca sulla vocale, cenno alla parola chiave. */
      punto(f: number): void {
        if (!b || !muovi()) return;
        const muta = !tace; clearTimeout(tace); tace = window.setTimeout(zitto, ZITTO);
        if (muta) { base(); if (!vivi.length) vivi = [respira(s, 'translateY(1px)', 'translateY(-1px)'), respira(parte('nastro'), 'rotate(-3deg)', 'rotate(3deg)')]; vivi.forEach(a => a.play()); }
        const k = Math.round(f * lettere.length), z = lettere.slice(k, k + 2).normalize('NFD');
        const o = f >= .97 ? '0' : !lettere ? String(n % 3) : /[aeo]/.test(z) ? '2' : /[iuy]/.test(z) ? '1' : '0'; if (s.dataset.b !== o) s.dataset.b = o;
        if (++n % 26 === 0) anima('occhi', 'scaleY(.1)', 180);
        if (f >= chiave) { chiave = 2; gesto('chiave'); }
      },
      /** Lettura finita: la barra non resta più fissa in alto. */
      fine(): void { zitto(); if (b) guarda(); barra.classList.remove('legge'); },
      via(): void {
        zitto(); io.disconnect(); mo.disconnect(); if (!b) return;
        sposta(false); s.remove(); b = null;
      },
    };
  }
  return { monta };
})();
