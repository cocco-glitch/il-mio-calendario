// Figura che si apre da sé mentre Wind la nomina (chunk figura-voce.js, caricato da lezione-voce.js con la voce accesa). 23/12/2026, richiesta dell'utente.
// Il paragrafo che nomina una figura si manda alla voce diviso: prima, la parte della figura, dopo. Fra le parti c'è un silenzio (PAUSA): lì, e solo lì, la
// figura cresce o rientra. Su iPhone e iPad un ridisegno mentre la voce parla la interrompe (FERMA, 07-lezionevoce.ts).
const FiguraVoce = (() => {
  const PAUSA = 900, SU = 300, GIU = 240, CURVA = 'cubic-bezier(.2,.8,.2,1)';
  type Pezzo = { text: string; fig?: HTMLElement; gapBeforeMs?: number };
  const nome = (t: string) => t.replace(/\s+/g, ' ').trim();
  /** Le frasi di un paragrafo con la figura di cui parlano: da quella che la nomina fino a un'altra figura o a fine paragrafo (3 frasi in mediana). */
  function pezzi(p: Element | undefined, frasi: string[], unaPerUna: boolean): Pezzo[] {
    const rr = p ? [...p.querySelectorAll<HTMLElement>('.lz-rim')].filter(figura) : [], out: Pezzo[] = []; let viva: HTMLElement | undefined, resto = '';
    frasi.forEach((text, i) => {
      resto = nome(text); let qui: HTMLElement | undefined;
      for (let k; rr[0] && (k = resto.indexOf(nome(rr[0].textContent!))) >= 0;) { resto = resto.slice(k + 1); const r = rr.shift()!; qui ||= r; }
      const u = out[out.length - 1], cambia = !!qui && (!viva || figura(qui) !== figura(viva)); if (cambia) viva = qui;
      if (u && !cambia && !unaPerUna) u.text += ' ' + text; else out.push({ text, fig: viva, gapBeforeMs: cambia ? PAUSA : i ? 300 : undefined });
    });
    return out;
  }
  /** Finito ciò che si dice della figura, il silenzio in cui rientra. */
  const rientri = (d: Pezzo[]) => d.forEach((x, k) => { if (d[k - 1]?.fig && !x.fig) x.gapBeforeMs = PAUSA; });
  /** La miniatura del nome toccabile: hanno la stessa azione al tocco (`rimando`, 07-figurelibro.ts). Dal numero no: la 12.1 finisce come la 2.1, e c'è anche la Tabella 2.1. */
  const figura = (r: HTMLElement) => [...r.closest('.lz')!.querySelectorAll<HTMLElement>('.lz-fig')].find(f => f.onclick === r.onclick && f.querySelector('img'));

  let su: { el?: HTMLElement; rim: HTMLElement; mini: HTMLElement; sc?: HTMLElement | null; y?: number; w?: number; fino?: number } | undefined, scartata: HTMLElement | undefined, esce: (() => void) | undefined;
  // la pagina si è spostata (dito, rotella, tastiera): chi scorre sta leggendo altro, la figura si toglie e per questo passaggio non torna.
  // 24/12 (iPhone dell'utente): Safari applicava due volte `scrollBy`, la pagina finiva in fondo e la figura si toglieva subito. Ora la posizione è assoluta; se nei primi 300 ms
  // si sposta senza un dito, torna al suo posto, una volta sola
  let dito = -1e9; for (const t of ['touchmove', 'wheel']) globalThis.document?.addEventListener(t, e => { dito = e.timeStamp; }, { capture: true, passive: true });
  const via = () => { const r = su?.rim; if (r) { chiudi(); scartata = r; } }, mano = () => { const ora = performance.now(); if (!su?.sc || Math.abs(su.sc.scrollTop - su.y!) <= 24) return; if (ora < su.fino! && ora - dito > 1e3) { su.fino = 0; su.sc.scrollTop = su.y!; } else via(); };
  // telefono girato: le misure non valgono più, si toglie (la barra del browser che va e viene cambia solo l'altezza)
  const gira = () => { if (su?.el && su.w !== innerWidth) chiudi(); };
  // nasce dal nome della figura, ma da sotto la frase: partendo sopra le parole le copriva mentre la voce le dice
  const salto = (a: DOMRect, b: DOMRect) => 'translateX(' + (a.left - b.left) + 'px) scale(' + a.width / b.width + ',' + a.height / b.height + ')';
  /** Apre la figura del rimando `rim` sotto la frase `frase`: il rettangolo delle parole si allarga. `calma`: siamo nel silenzio, si può animare. */
  function apri(rim: HTMLElement, frase: Range, calma: boolean): void {
    if (su?.rim === rim || scartata === rim) return; chiudi(calma);
    const mini = figura(rim); if (!mini || document.querySelector('.fig-zoom')) return;
    const lz = rim.closest<HTMLElement>('.lz')!, D = lz.closest('dialog') || document.body, bar = lz.querySelector('.lz-voce')!.getBoundingClientRect(), col = lz.querySelector('.lz-testo')!.getBoundingClientRect();
    // la frase va in alto (sotto la barra, o in cima alla colonna): resta leggibile e sotto c'è posto. Il fondo tiene liberi «Indietro» e «Avanti» quando sono fissi
    let sc: HTMLElement | null = rim; while (sc && !(sc.scrollHeight > sc.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(sc).overflowY))) sc = sc.parentElement;
    const lato = bar.right <= col.left, cima = lato ? Math.max(sc?.getBoundingClientRect().top || 0, 0) : bar.bottom;
    const nav = lz.querySelector('.lz-nav')?.getBoundingClientRect(), sotto = nav && nav.bottom <= innerHeight ? nav.top - 8 : innerHeight - 12;
    // 24/12 (video dell'utente): si apre anche se la miniatura si vede già tutta. Prima si accendeva solo il bordo, e sembrava che non si aprisse niente
    const prima = sc?.scrollTop, stretto = innerWidth < 600;
    let f = frase.getBoundingClientRect(); if (sc) sc.scrollTop += f.top - cima - 12; f = frase.getBoundingClientRect();
    const giu = sotto > f.bottom + 240 ? sotto : innerHeight - 12, alto = f.bottom + 4;
    const el = h('button.lz-apre', { type: 'button', 'aria-label': 'Tieni aperta: ' + mini.querySelector('.lz-dida')!.textContent }, h('img', { src: mini.querySelector('img')!.src, alt: '' }), h('span.lz-dida', null, ...[...mini.querySelector('.lz-dida')!.childNodes].map(n => n.cloneNode(true)))) as HTMLElement;
    el.style.cssText = 'left:' + (stretto ? 8 : col.left - 4) + 'px;top:' + alto + 'px;width:' + (stretto ? innerWidth - 16 : col.width + 8) + 'px;max-height:' + (giu - alto) + 'px'; el.onclick = () => { chiudi(); rim.click(); };
    // il riquadro sta fuori da ciò che scorre e copre quasi tutto: il dito trascinato (o la rotella) lì sopra vale come lo scorrimento del testo
    let y0 = 0; const passivo = { passive: true }; el.addEventListener('touchstart', e => { y0 = e.touches[1] ? NaN : e.touches[0].clientY; }, passivo);   // due dita ingrandiscono: NaN = questo gesto non la toglie, neanche quando ne resta uno
    el.addEventListener('touchmove', e => { if (Math.abs(e.touches[0].clientY - y0) > 24) via(); }, passivo); el.addEventListener('wheel', via, passivo);
    D.append(el); if (el.querySelector('img')!.clientHeight < 100) { el.remove(); if (sc) sc.scrollTop = prima!; mini.classList.add('lz-accesa'); su = { rim, mini }; return; }   // telefono in orizzontale, didascalia lunga: senza posto per l'immagine niente riquadro, la pagina torna com'era e si accende il bordo
    // tutto si scurisce tranne la frase: l'apertura si nota anche quando la figura non può ingrandirsi (telefono in verticale). Un elemento grande quanto la frase, con un'ombra senza fine
    const velo = h('div.lz-velo'); velo.style.cssText = 'left:' + (col.left - 4) + 'px;top:' + (f.top - 4) + 'px;width:' + (col.width + 8) + 'px;height:' + (f.height + 8) + 'px'; el.before(velo);
    mini.classList.add('lz-posto'); document.addEventListener('scroll', mano, true); window.addEventListener('resize', gira); su = { el, rim, mini, sc, y: sc?.scrollTop, w: innerWidth, fino: performance.now() + SU };
    if (!calma || !muovi()) return;
    const o = { duration: SU, easing: CURVA };
    el.animate([{ transform: salto(rim.getBoundingClientRect(), el.getBoundingClientRect()) }, { transform: 'none' }], o);
    for (const k of [velo, ...el.children]) k.animate([{ opacity: 0 }, { opacity: 0, offset: .2 }, { opacity: 1 }], o);
  }
  function chiudi(calma = false): void {
    scartata = undefined; if (!calma) esce?.();   // salto o chiusura mentre rientra: la voce riparte subito, il movimento finisce qui
    if (!su) return; document.removeEventListener('scroll', mano, true); window.removeEventListener('resize', gira); const { el, rim, mini } = su, velo = el?.previousElementSibling, fine = () => {   // a fine animazione la frase dopo può aver già segnato la stessa miniatura: si toglie solo il proprio segno
      if (esce === fine) esce = undefined; velo?.remove(); el?.remove(); if (su?.mini !== mini || !su.el !== !el) mini.classList.remove(el ? 'lz-posto' : 'lz-accesa');
    }, a = rim.getBoundingClientRect(); su = undefined;
    if (!el || !calma || !muovi() || !a.width || a.bottom < 0 || a.top > innerHeight) { fine(); return; }
    const o = { duration: GIU, easing: 'ease-in', fill: 'forwards' } as const;
    for (const k of [velo!, ...el.children]) k.animate([{ opacity: 1 }, { opacity: 0 }], o);
    el.animate([{ transform: 'none', opacity: 1 }, { opacity: 1, offset: .8 }, { transform: salto(a, el.getBoundingClientRect()), opacity: 0 }], o).onfinish = esce = fine;
  }
  return { PAUSA, pezzi, rientri, apri, chiudi };
})();
