// Il riquadro della figura sotto la frase che la nomina (chunk figura-voce.js, caricato da figure-libro.js). 23/12/2026, richiesta dell'utente: si apre da sé mentre
// Wind la nomina. N49 (24/12/2026): lo apre anche chi tocca il nome, a voce accesa o spenta; quello aperto dallo studente lo chiude lui o un'altra figura nominata da Wind.
// Il paragrafo che nomina una figura si manda alla voce diviso: prima, la parte della figura, dopo. Fra le parti c'è un silenzio (PAUSA): lì, e solo lì, la
// figura cresce o rientra. Su iPhone e iPad un ridisegno mentre la voce parla la interrompe (FERMA, 07-lezionevoce.ts).
const FiguraVoce = (() => {
  const PAUSA = 900 /* la conosce anche 07-lezionevoce.ts */, SU = 300;
  type Pezzo = { text: string; fig?: Rim; gapBeforeMs?: number };
  const nome = (t: string) => t.replace(/\s+/g, ' ').trim();
  /** Le frasi di un paragrafo con la figura di cui parlano: da quella che la nomina fino a un'altra figura o a fine paragrafo (3 frasi in mediana). */
  function pezzi(p: Element | undefined, frasi: string[], unaPerUna: boolean): Pezzo[] {
    const rr = p ? [...p.querySelectorAll<Rim>('.lz-rim')].filter(figura) : [], out: Pezzo[] = []; let viva: Rim | undefined, resto = '';
    frasi.forEach((text, i) => {
      resto = nome(text); let qui: Rim | undefined;
      for (let k; rr[0] && (k = resto.indexOf(nome(rr[0].textContent!))) >= 0;) { resto = resto.slice(k + 1); const r = rr.shift()!; qui ||= r; }
      const u = out[out.length - 1], cambia = !!qui && (!viva || figura(qui) !== figura(viva)); if (cambia) viva = qui;
      if (u && !cambia && !unaPerUna) u.text += ' ' + text; else out.push({ text, fig: viva, gapBeforeMs: cambia ? PAUSA : i ? 300 : undefined });
    });
    return out;
  }
  /** Finito ciò che si dice della figura, il silenzio in cui rientra. */
  const rientri = (d: Pezzo[]) => d.forEach((x, k) => { if (d[k - 1]?.fig && !x.fig) x.gapBeforeMs = PAUSA; });
  /** La figura del nome, se c'è il ritaglio. Dal numero no: la 12.1 finisce come la 2.1, e c'è anche la Tabella 2.1. */
  const figura = (r: Rim) => r.fig?.i && r.fig;

  // `mia`: l'ha aperta lo studente
  let su: { el?: HTMLElement; rim: Rim; mia?: boolean; sc?: HTMLElement | null; y?: number; w?: number; fino?: number; ac?: AbortController } | undefined, scartata: Rim | undefined, esce: (() => void) | undefined;
  // la pagina si è spostata (dito, rotella, tastiera): chi scorre sta leggendo altro, la figura si toglie e per questo passaggio non torna.
  // 24/12 (iPhone dell'utente): Safari applicava due volte `scrollBy`, la pagina finiva in fondo e la figura si toglieva subito. Ora la posizione è assoluta; se nei primi 300 ms
  // si sposta senza un dito, torna al suo posto, una volta sola
  let dito = -1e9; for (const t of ['touchmove', 'wheel']) globalThis.addEventListener?.(t, e => { dito = e.timeStamp; });
  /** La toglie lo studente: il fuoco torna al nome. */
  const via = () => { const r = su?.rim; if (r) { chiudi(); scartata = r; r.focus({ preventScroll: true }); } }, mano = () => { const ora = performance.now(); if (!su!.sc || Math.abs(su!.sc.scrollTop - su!.y!) <= 24) return; if (ora < su!.fino! && ora - dito > 1e3) { su!.fino = 0; su!.sc.scrollTop = su!.y!; } else via(); };
  // nasce dal nome della figura, ma da sotto la frase: partendo sopra le parole le copriva mentre la voce le dice
  const salto = (a: DOMRect, b: DOMRect) => 'translateX(' + (a.left - b.left) + 'px) scale(' + a.width / b.width + ',' + a.height / b.height + ')';
  /** Apre la figura del rimando `rim` sotto la frase `frase`: il rettangolo delle parole si allarga. `calma`: siamo nel silenzio, si può animare. Torna false se non c'è posto. */
  function apri(rim: Rim, frase: Range, calma: boolean, mia = false): unknown {
    if (su?.rim === rim || scartata === rim && !mia) return; chiudi(calma);
    const fig = figura(rim); if (!fig || document.querySelector('.fig-zoom')) return;
    const lz = rim.closest<HTMLElement>('.lz')!, bar = lz.querySelector('.lz-bar')!.getBoundingClientRect(), col = rim.closest('p, .lz-altre')!.getBoundingClientRect();
    // la frase va in alto (sotto la barra, o in cima alla colonna): resta leggibile e sotto c'è posto. Il fondo tiene liberi «Indietro» e «Avanti» quando sono fissi
    let sc: HTMLElement | null = rim; while (sc && !(sc.scrollHeight > sc.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(sc).overflowY))) sc = sc.parentElement;
    const cima = Math.max(sc?.getBoundingClientRect().top || 0, bar.right <= col.left ? 0 : bar.bottom);
    const nav = lz.querySelector('.lz-nav')?.getBoundingClientRect(), sotto = nav && nav.bottom <= innerHeight ? nav.top - 8 : innerHeight - 12;
    const prima = sc?.scrollTop;
    if (sc) sc.scrollTop += frase.getBoundingClientRect().top - cima - 12; const f = frase.getBoundingClientRect();
    const alto = f.bottom + 4, posto = (sotto > f.bottom + 240 ? sotto : innerHeight - 12) - alto,
      largo = (innerWidth < 600 ? 'left:8px;width:' + (innerWidth - 16) : 'left:' + (col.left - 4) + 'px;width:' + (col.width + 8)) + 'px;top:';   // riquadro e frase accesa hanno gli stessi bordi
    // il riquadro sta fuori da ciò che scorre e copre quasi tutto: il dito trascinato (o la rotella) lì sopra vale come lo scorrimento del testo.
    // Due dita ingrandiscono: NaN = questo gesto non la toglie, neanche quando ne resta uno
    let y0 = 0; const el = h('button.lz-apre', { 'aria-label': 'Mostra grande: ' + fig.d.textContent, onclick: () => { chiudi(); fig.grande(rim); }, onwheel: via,
      ontouchstart: (e: TouchEvent) => { y0 = e.touches[1] ? NaN : e.touches[0].clientY; }, ontouchmove: (e: TouchEvent) => { if (Math.abs(e.touches[0].clientY - y0) > 24) via(); } }, fig.i, fig.d);
    el.style.cssText = largo + alto + 'px;max-height:max(0px,' + posto + 'px)';
    lz.closest('dialog')!.append(el);
    // telefono in orizzontale, didascalia lunga: senza posto per l'immagine (schiacciata, non larga e bassa di suo) niente riquadro, la pagina torna com'era e, se parla Wind, si accende il nome
    if (fig.i!.clientHeight < 100 && el.offsetHeight > posto - 2) { el.remove(); if (sc) sc.scrollTop = prima!; if (!mia) { rim.classList.add('lz-accesa'); su = { rim }; } return false; }
    // tutto si scurisce tranne la frase. Un elemento grande quanto la frase, con un contorno senza fine
    const velo = h('div.lz-velo'), ac = new AbortController(), come = { capture: true, signal: ac.signal }; velo.style.cssText = largo + (f.top - 4) + 'px;height:' + (f.height + 8) + 'px'; el.before(velo);
    document.addEventListener('scroll', mano, come);
    // telefono girato: le misure non valgono più, si toglie (la barra del browser che va e viene cambia solo l'altezza)
    addEventListener('resize', () => { if (su!.w !== innerWidth) chiudi(); }, come);
    rim.ariaLabel = rim.ariaLabel!.replace('apri', 'chiudi'); if (mia) el.focus({ preventScroll: true });
    su = { el, rim, mia, sc, y: sc?.scrollTop, w: innerWidth, fino: performance.now() + SU, ac };
    if (calma && muovi()) {
      const o = { duration: SU, easing: 'cubic-bezier(.2,.8,.2,1)' };
      el.animate([{ transform: salto(rim.getBoundingClientRect(), el.getBoundingClientRect()) }, { transform: 'none' }], o);
      for (const k of [velo, ...el.children]) k.animate([{ opacity: 0 }, { opacity: 0, offset: .2 }, { opacity: 1 }], o);
    }
    return true;
  }
  function chiudi(calma = false): void {
    scartata = undefined; if (!calma) esce?.();   // salto o chiusura mentre rientra: la voce riparte subito, il movimento finisce qui
    if (!su) return; const { el, rim, ac } = su; su = undefined; rim.classList.remove('lz-accesa'); if (!el) return;
    ac!.abort(); rim.ariaLabel = rim.ariaLabel!.replace('chiudi', 'apri');
    const velo = el.previousElementSibling!, fine = () => { if (esce === fine) esce = undefined; el.getAnimations({ subtree: true }).forEach(x => x.cancel()); velo.remove(); el.remove(); }, a = rim.getBoundingClientRect();
    if (!calma || !muovi() || !a.width || a.bottom < 0 || a.top > innerHeight) return fine();
    const o = { duration: 240, easing: 'ease-in', fill: 'forwards' } as const;
    for (const k of [velo, ...el.children]) k.animate([{ opacity: 1 }, { opacity: 0 }], o);
    el.animate([{ transform: 'none', opacity: 1 }, { opacity: 1, offset: .8 }, { transform: salto(a, el.getBoundingClientRect()), opacity: 0 }], o).onfinish = esce = fine;
  }
  return { pezzi, rientri, apri, chiudi, via, /** Il nome della figura aperta. */ get aperta() { return su?.el && su.rim; }, get mia() { return su?.mia; } };
})();
