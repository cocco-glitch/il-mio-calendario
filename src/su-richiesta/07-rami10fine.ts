// 07-rami10fine.ts — N59 (27/12/2026, sì dell'utente: «sì a tutte e tre»): la fine del quiz nel layout a rami. Chunk finequiz-rami.js, chiesto da quiz-pilota.js a layout nuovo acceso.
// Solo disegno: prende i pulsanti e gli elenchi già fatti da 07-risultatoquiz.ts, 07-finequizui.ts, 07-componiquiz.ts e 07-quizpilota.ts e li mette nei rami. Nessun comando è rifatto:
// si spostano gli stessi elementi (data-az, data-exp, data-fine). Ciò che arriva dopo, o che qui non è previsto, finisce sotto la mappa: niente va perso.
const FineRami = (() => {
  const CSS = `
dialog.visore.fq-v .visore-testa { flex-wrap: wrap; border: 0; background: var(--bg); padding: 8px 4px 0 12px; gap: 0; } .fq-v .visore-testa > .visore-titolo { order: 1; text-align: left; white-space: normal; overflow-wrap:anywhere; font: 500 min(var(--t-5), 32px) / 1.2 var(--font-tit); padding-left: 4px; outline: 0; } .fq-su ~ .visore-titolo { font-size: min(var(--t-4), 24px) !important; }
.fq-v .visore-testa > .qz-menu { order: 2; width: 44px; height: 44px; background: none; } .fq-v .visore-testa > .btn-testo { order: 3; width: 44px; height: 44px; padding: 0; display: grid; place-items: center; color: var(--tenue); } .fq-v .visore-testa > .visore-strumenti { order: 4; }
.fq-v .visore-testa:has(.qz-altri[hidden]) > .visore-strumenti, .fq-v .qz-testa { display: none; } .fq-v .visore-testa > .fq-su { order: 0; color: inherit; margin-left: -8px; } .visore.fq-v .qz-app { max-width: 1080px; }
.qz-carta.rm-fq { --filo: color-mix(in srgb, var(--accento) 60%, var(--bg)); display: block; padding: 0; border: 0; background: none; box-shadow: none; } .fq-map, .fq-des, .fq-l, .rm-fq .finequiz { display: flex; flex-direction: column; gap: 12px; min-width: 0; }
.rm-fq :is(p, h3, ul) { margin: 0; } .rm-fq [hidden] { display: none; } .fq-esi { display: flex; flex-direction: column; gap: 12px; padding: 16px; border-radius: 20px; background: var(--sup); box-shadow: 0 0 0 2px var(--accento); overflow-wrap:anywhere; }
.fq-pt { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 8px; color: var(--tenue); font-size: 17px; font-variant-numeric: tabular-nums; } .fq-pt b { font: 500 52px / 1 var(--font-tit); color: var(--testo); } .fq-pt small { margin-left: auto; font-size: 15px; } .fq-esi .rm-barra { height: 6px; margin: 0; }
.fq-esi .btn { display: flex; align-items: center; justify-content: center; gap: 10px; min-height: 48px; border-radius: var(--r-m); } .rm-fq .rm-b { background: var(--sup); box-shadow: var(--ombra); min-height: 104px; } .rm-fq .rm-apri > .ico { position: absolute; } .rm-fq .rm-apri > .rm-k { min-height: 20px; padding-left: 28px; }
.rm-fq .rm-rami { container-type: inline-size; } @container (max-width: 15em) { .rm-fq .rm-apri > .ico { position: static; } .rm-fq .rm-apri > .rm-k { padding: 0; } }
.fq-sta { display: flex; flex-direction: column; gap: 8px; padding: 14px; border-radius: 16px; background: var(--sup2); overflow-wrap:anywhere; } .fq-sta p, .fq-sta li small { color: var(--tenue); font-size: var(--t-1); line-height: 1.4; } .fq-sta h3 { font: 600 15px / 1.3 var(--font-base); } .fq-sta ul { padding: 0; list-style: none; }
.fq-sta li { padding: 8px 0; border-top: 1px solid var(--linea); } .fq-sta li > * { display: block; font-weight: 500; }
.fq-sta .qz-lvriga { grid-template-columns: minmax(0, 7.25rem) minmax(0, 1fr) auto; gap: 8px 12px; font-size: 15px; } .fq-sta .qz-barra { height: 6px; } .fq-det { color: var(--tenue); line-height: 1.4; padding: 0 4px; }
.fq-lis { border-radius: 16px; background: var(--sup); box-shadow: var(--ombra); } .fq-lis > * + * { border-top: 1px solid var(--linea); } .rm-fq .finequiz { margin: 0; padding: 0; border: 0; background: none; } .rm-fq details.qz-altre { padding: 0; background: none; border-radius: 0; } .rm-fq details.qz-altre > :not(summary) { margin: 0 14px 12px; }
.rm-fq :is(.fq-r, summary) { display: flex; align-items: center; gap: 12px; width: 100%; min-height: 60px; padding: 8px 14px; text-align: left; font-weight: 500; line-height: 1.3; background: none; border: 0; border-radius: 16px; color: inherit; overflow-wrap:anywhere; } .fq-r > .ico { flex: none; color: var(--accento-testo); }
.rm-fq :is(.fq-r, summary) > span:not(.ico) { flex: 1; min-width: 0; } .rm-fq :is(.fq-r, summary) small { display: block; font-size: var(--t-1); font-weight: 400; color: var(--tenue); }
.fq-r.si { box-shadow: 0 0 0 2px var(--accento); } .fq-r.si + .fq-r { border-top: 0; } .rm-fq details.qz-altre > .fq-esp { display: flex; flex-direction: column; gap: 8px; } .rm-fq .finequiz .bottoni { flex-direction: column; } .rm-fq .finequiz .btn { min-height: 48px; }
@media (max-width: 759px) { .rm-fq[data-via] > .fq-map, .rm-fq:not([data-via]) > .fq-des, .fq-des > h3 { display: none; } }
@media (min-width: 760px) { .fq-su { display: none; } .qz-carta.rm-fq { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 24px; align-items: start; padding: 2px; } .fq-des { padding: 16px; border-radius: 20px; background: var(--sup2); } .rm-fq .fq-des > h3 { font: 600 17px / 1.3 var(--font-base); color: var(--testo); } .fq-des .fq-sta { background: var(--bg); }
.rm-fq .rm-b:has([aria-current]) { box-shadow: 0 0 0 2px var(--accento); background: color-mix(in srgb, var(--accento) 16%, var(--sup)); } }`;
  type Liv = 'riv' | 'con' | 'rif' | 'dom';
  const NOMI: Record<Liv, string> = { riv: 'Da rivedere', con: 'Consolida', rif: 'Rifai o cambia', dom: 'Domande' };
  const stretto = () => !matchMedia('(min-width: 760px)').matches, visti = new WeakSet<Element>();
  /** Il testo senza il segno in testa (emoji o la sua icona), senza spazi doppi. */
  const pulito = (e: Element | null | undefined) => (e?.textContent || '').replace(/^[^\p{L}\p{N}«+−~]+/u, '').replace(/\s+/g, ' ').trim();
  /** Un pulsante di oggi prende la forma di una riga: resta lui, col suo comando. */
  function riga(b: Element, ic: string, t: string, s = ''): Element { b.className = 'fq-r'; b.replaceChildren(icona(ic, 20), h('span', null, t, s ? h('small', null, s) : null)); return b; }
  /** Ciò che serve della schermata aperta (una sola per volta). */
  let ora: { c: HTMLElement; root: HTMLElement; s: StatoQuiz; n: number; map: HTMLElement; des: HTMLElement; tit: HTMLElement; sta: HTMLElement; liv: Record<Liv, HTMLElement>; titolo: string; y: number } | null = null;

  // ---------- testata: «Risultato» o il nome del ramo, «Indietro», «Chiudi»; tornando alle domande è di nuovo quella del quiz ----------
  const chiudi = (r: HTMLElement) => r.querySelector<HTMLElement>('.visore-testa > .btn-testo')!;
  function testata(): void {
    const o = ora!, via = stretto() && o.c.dataset.via as Liv, t = o.root.querySelector('.visore-titolo')!, x = chiudi(o.root);
    if (!o.root.classList.contains('fq-v')) { o.root.classList.add('fq-v'); o.titolo = t.textContent!; x.ariaLabel = 'Chiudi'; x.replaceChildren(icona('x')); }
    t.textContent = via ? NOMI[via] : 'Risultato';
    o.root.querySelector('.fq-su')?.remove(); if (via) x.before(h('button.btn-ico.fq-su', { type: 'button', 'aria-label': 'Indietro', onclick: () => vaiA() }, icona('sx')));
  }
  function lascia(root: HTMLElement): void {
    if (!root.classList.contains('fq-v')) return;
    root.classList.remove('fq-v'); root.querySelector('.fq-su')?.remove(); if (ora) root.querySelector('.visore-titolo')!.textContent = ora.titolo;
    const x = chiudi(root); x.ariaLabel = null; x.textContent = 'Chiudi'; ora = null;
  }
  function vaiA(k?: Liv): void {
    const o = ora!, corpo = o.root.querySelector('.visore-corpo')!, era = o.c.dataset.via;
    if (k) { if (!era) o.y = corpo.scrollTop; o.c.dataset.via = k; } else delete o.c.dataset.via;
    mostra(); if (!stretto()) return;
    corpo.scrollTop = k ? 0 : o.y; (k ? o.root.querySelector<HTMLElement>('.visore-titolo') : o.map.querySelector<HTMLElement>('[data-v="' + era + '"]'))?.focus({ preventScroll: true });
  }

  // ---------- i rami ----------
  function rami4(): Blocco59[] {
    const { s, c, n, liv } = ora!, err = s.P.filter(x => !x.ok).length, bl: Blocco59[] = [], metti = (id: Liv, ic: string, t: string, s = '') => { bl.push({ id, ic, k: NOMI[id], t, s, f: () => vaiA(id) }); };
    if (err) metti('riv', 'occhio', plurale(err, 'domanda', 'domande'), 'Con la spiegazione');
    const f = liv.con.querySelector('.finequiz'), si = f?.querySelector('[data-fine].si'), min = /(\d+) min/.exec(si?.textContent || '')?.[0], carte = /\d+ cart[ae]/.exec(si?.textContent || '')?.[0];
    if (f) metti('con', 'stella', !f.querySelector('[data-fine]') ? pulito(f.querySelector('b')) : carte ? carte + ', ' + min : si ? 'Blocco note, ' + min : 'Flashcard o appunti', si ? 'Consigliato' : '');
    const nuovi = liv.rif.querySelector('[data-az=tutto]')?.textContent?.includes('nuovi'); metti('rif', 'dado', nuovi ? 'Numeri nuovi' : 'Tutto il quiz', plurale(n, 'domanda', 'domande'));
    const una = liv.rif.querySelectorAll<HTMLElement>('.fq-r'); if (una.length === 1) Object.assign(bl[bl.length - 1], { k: 'Rifai', f: () => una[0].click() });   // una strada sola: si prende subito
    metti('dom', 'quiz', 'Esporta', c.querySelector('[data-az=nuova]') ? 'O aggiungine una' : ''); return bl;
  }
  function mostra(): void {
    const { c, map, des, tit, liv } = ora!, bl = rami4(), via = c.dataset.via as Liv, qui = via || bl[0].id as Liv, fuoco = (document.activeElement as HTMLElement | null)?.dataset?.v;
    map.querySelector('.rm-rami')!.replaceChildren(...bl.map((b, i) => RamiPezzi.blocco(b, (i % 2 ? '.dx' : '.sx') + (bl.length % 2 && i === bl.length - 1 ? '.solo' : '') + (i >= bl.length - (bl.length % 2 ? 1 : 2) ? '.ultimo' : ''))));
    map.querySelector('[data-v="' + qui + '"]')?.setAttribute('aria-current', String(!stretto())); if (stretto()) map.querySelector('[aria-current]')?.removeAttribute('aria-current');
    if (fuoco) map.querySelector<HTMLElement>('[data-v="' + fuoco + '"]')?.focus({ preventScroll: true });
    for (const k in liv) liv[k as Liv].hidden = k !== qui;
    const nome = bl.find(b => b.id === qui)?.k || NOMI[qui]; tit.textContent = nome; des.setAttribute('aria-label', nome); testata();
  }

  // ---------- i pezzi di oggi, ognuno al suo posto ----------
  function consolida(el: Element): void {
    const S: Record<string, [string, string]> = { carte: ['carte', 'Flashcard mirate'], nota: ['cornell', 'Blocco note'], entrambi: ['duplica', 'Flashcard e blocco note'], app: ['stella', 'Lascia decidere all’app'] }, bt = [...el.querySelectorAll('[data-fine]')], perche = [...el.querySelectorAll(':scope > .tenue')].find(e => / — /.test(e.textContent!));
    for (const b of bt) { const k = (b as HTMLElement).dataset.fine!, si = k !== 'app' && !b.matches('.neutro') && !!perche, t = pulito(b.querySelector('.piccolo')).replace(', tu aggiungi le tue parole', '').replace(/~/g, 'circa ').replace(/ · /g, ', ');
      riga(b, ...S[k], t && (si ? 'Consigliato: ' + t : maiuscola(t))); b.classList.toggle('si', si); }
    if (perche) { perche.className = 'fq-det'; perche.textContent = maiuscola(perche.textContent!.split(' — ')[1]).replace(/ mirat[ae]|\.$/g, ''); el.prepend(perche); }
    el.firstElementChild?.nextElementSibling?.matches('div:has(> b)') ? el.children[1].remove() : el.firstElementChild?.matches('div:has(> b)') && el.firstElementChild.remove();
    const lis = el.querySelector('.finequiz-opzioni'); if (lis) { lis.className = 'fq-lis'; lis.append(...bt); }
    ora!.liv.con.append(el); new MutationObserver(() => { if (ora?.c.contains(el)) mostra(); }).observe(el, { childList: true });
  }
  /** Le tre misure del pilota in una riga, dopo il punto debole. */
  function misure(e: Element): void {
    const [fila, sicure, giorni] = [...e.querySelectorAll('b')].map(x => parseInt(x.textContent!.replace('+', ''), 10) || 0), p = ora!.sta.querySelector('.fq-deb')!; e.remove();
    p.textContent = p.textContent!.split('. ')[0].replace(/\.?$/, '.') + (sicure ? ' ' + maiuscola([sicure + (sicure === 1 ? ' giusta e sicura' : ' giuste e sicure'), fila > 1 ? fila + ' di fila' : '', giorni ? 'ripasso più lontano fra ' + plurale(giorni, 'giorno', 'giorni') : ''].filter(Boolean).join(', ')) + '.' : '');
  }
  // «…» non si tocca: seSalvato() scrive solo se trova il testo che ha lasciato lui
  function posa(e: Element): void {
    const o = ora!, esi = o.map.querySelector('.fq-esi')!;
    if (e.matches('.finequiz')) consolida(e);
    else if (e.matches('.qz-solido')) { const d = /\d\d\/\d\d$/.exec(e.textContent!); e.replaceChildren(h('b', null, 'Tutto solido.'), d ? ' Prossimo ripasso il ' + d[0] + '.' : ''); esi.querySelector('.btn')!.before(e); }
    else { const t = pulito(e); if (t && e.matches('p') && !e.children.length) e.textContent = t; o.sta.append(e); }
  }
  function sistema(): void {
    const o = ora!, tr = o.c.querySelector('.qz-traguardi'); if (tr) misure(tr);
    const via = [...o.c.children].filter(e => e !== o.map && e !== o.des); via.forEach(posa); if (via.length) mostra();
  }

  function costruisci(root: HTMLElement, c: HTMLElement, s: StatoQuiz, n: number): void {
    const q = (x: string) => c.querySelector<HTMLElement>(x), err = s.P.filter(x => !x.ok), ill = err.filter(x => x.caso === 'illusione_competenza'), tot = s.P.length, ok = tot - err.length, tutte = ill.length === err.length;
    const L = () => h('div.fq-l') as HTMLElement, liv = { riv: L(), con: L(), rif: L(), dom: L() }, tit = h('h3') as HTMLElement, sta = h('section.fq-sta', { 'aria-label': 'Com’è andata' }) as HTMLElement;
    // esito
    const punti = q('[data-qz-punteggio-esame]'), pt = punti && /: (.+?) di (\d+) · (.+)/.exec(punti.textContent!), rif = q('[data-az=errori]');
    if (rif) rif.replaceChildren(icona('ripeti', 20), err.length === 1 ? 'Rifai l’errore' : 'Rifai i ' + err.length + ' errori');
    const esi = h('section.fq-esi', { 'aria-label': 'Risultato' }, h('div.fq-pt', null, h('b', null, String(ok)), h('span', null, 'su ' + tot), h('small', null, Math.round(ok * 100 / tot) + '% giuste')),
      h('span.rm-barra', { 'aria-hidden': 'true' }, h('i', { style: { transform: 'scaleX(' + (ok / tot).toFixed(3) + ')' } })),
      pt ? h('p', null, h('b', null, pt[1] + ' punti su ' + pt[2] + '.'), ' ' + pt[3].replace(/ · /g, ', ').replace('−0 ', '0 ') + '.')
        : ill.length ? h('p', null, h('b', null, plurale(ill.length, 'illusione', 'illusioni') + ':'), ' risposta sicura, ma sbagliata.') : null,
      rif || h('button.btn', { type: 'button', onclick: () => chiudi(root).click() }, 'Fine'));
    const map = h('div.fq-map', null, esi, h('div.rm-rami'), sta) as HTMLElement, des = h('section.fq-des', null, tit, liv.riv, liv.con, liv.rif, liv.dom) as HTMLElement;
    // da rivedere
    const una = err.length === 1; if (err.length) liv.riv.append(h('p.fq-det', null, ill.length && tutte ? 'Risposta sicura, ma sbagliata. ' + (una ? 'Torna' : 'Tornano') + ' già oggi nel ripasso' : 'Con la risposta giusta e la spiegazione'));
    const righe = [...c.querySelectorAll(':scope > details.qz-altre')]; righe.forEach((d, i) => { const m = d.querySelector('summary')!, x = h('span'); x.append(...m.childNodes); if (!tutte && ill.includes(err[i])) x.append(h('small', null, 'Risposta sicura, ma sbagliata')); m.append(x); });
    if (righe.length) liv.riv.append(h('div.fq-lis', null, righe));
    // rifai o cambia
    const tutto = q('[data-az=tutto]')!, nuovi = /nuovi/.test(tutto.textContent!), comb = [...c.querySelectorAll('.qz-nav > .btn')].find(b => !(b as HTMLElement).dataset.az && b !== rif);
    liv.rif.append(h('div.fq-lis', null, riga(tutto, nuovi ? 'dado' : 'ripeti', nuovi ? 'Numeri nuovi' : 'Rifai tutto', plurale(n, 'domanda', 'domande')), comb ? riga(comb, 'mappa', 'Nuova combinazione', 'Altre domande, stesse regole') : null));
    // domande: a tutto giusto niente errori né illusioni da esportare
    const esp = [...c.querySelectorAll<HTMLElement>('[data-exp]')].filter(b => err.length || b.dataset.exp === 'bloom3'); esp.forEach(b => { b.className = 'btn neutro'; });
    const nuova = q('[data-az=nuova]'), rip = q('[data-az=ripristina]'), quante = /\d+/.exec(rip?.textContent || '');
    liv.dom.append(h('div.fq-lis', null, h('details.qz-altre', null, riga(h('summary'), 'carica', 'Esporta', err.length ? 'Errori, illusioni o Bloom ≥ 3' : 'Domande di Bloom ≥ 3'), h('div.fq-esp', null, esp)),
      nuova ? riga(nuova, 'piu', 'Aggiungi una domanda', 'La scrivi tu, resta in questa scheda') : null, rip ? riga(rip, 'occhio', 'Ripristina le nascoste', plurale(+quante![0], 'domanda', 'domande')) : null));
    // com'è andata
    const esame = q('.qz-esito-esame'), livelli = q('.qz-livelli'), deb = q('.qz-livelli + p') || h('p'); deb.className = 'fq-deb'; deb.textContent = deb.textContent!.replace(/\.?$/, '.');
    if (esame) { punti?.remove(); esame.querySelector('h3')!.textContent = 'Per argomento'; for (const li of esame.querySelectorAll('li')) { const t = li.lastChild!; t.replaceWith(h('small', null, t.textContent!.replace(/^ · /, '').replace(/ · /g, ', '))); } sta.append(esame); }
    if (livelli) sta.append(livelli); sta.append(deb);
    ora = { c, root, s, n, map, des, tit, sta, liv, titolo: '', y: 0 };
    // ciò che resta: arrivati prima di noi (Consolida, righe del misto) al loro posto; punteggio, titolo, contenitori vuoti e illusioni, già detti sopra, via
    const resto = [...c.children].filter(e => !e.matches('.qz-punti, .qz-punti + .tenue, h3, .qz-neuro.ko, .qz-export, .qz-nav, .chips, .qz-traguardi')), tr = q('.qz-traguardi');
    c.classList.add('rm-fq'); c.replaceChildren(map, des); if (tr) misure(tr); resto.forEach(posa); mostra();
    new MutationObserver(() => { if (ora?.c === c) sistema(); }).observe(c, { childList: true });
    if (visti.has(root)) return; visti.add(root);
    // Esc e Indietro del telefono: da un ramo si torna alla mappa, dalla mappa si chiude come oggi
    const su = (e: Event) => { if (!ora?.c.isConnected || !ora.c.dataset.via || !stretto() || e.type === 'keydown' && ((e as KeyboardEvent).key !== 'Escape' || root.querySelector('.tendina-menu, .lungo-sfondo, .aiuto'))) return; e.preventDefault(); e.stopImmediatePropagation(); vaiA(); };
    root.addEventListener('cancel', su, true); root.addEventListener('keydown', su, true);
    const mq = matchMedia('(min-width: 760px)'), gira = () => { if (!root.isConnected) mq.removeEventListener('change', gira); else if (ora?.root === root) mostra(); }; mq.addEventListener('change', gira);
  }
  /** Dopo ogni disegno del quiz: sulle domande rimette la testata di oggi, sul risultato costruisce la mappa una volta sola. `n` = le domande del quiz intero. */
  function disegna(root: HTMLElement, s: StatoQuiz, n: number): void {
    const c = root.querySelector<HTMLElement>('.qz-app > .qz-carta'); if (!c || !s.finito) return lascia(root);
    if (c.matches('.rm-fq')) return ora?.c === c ? sistema() : undefined;
    if (!c.querySelector('.qz-punti') || !s.P.length) return;
    RamiPezzi.stili(); if (!document.getElementById('rm-stili-f')) document.head.append(h('style', { id: 'rm-stili-f' }, CSS));
    const era = root.classList.contains('fq-v') ? ora?.titolo : undefined; costruisci(root, c, s, n); if (era) ora!.titolo = era;
  }
  return { disegna };
})();
