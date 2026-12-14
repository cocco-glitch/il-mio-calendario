// Mappe concettuali: l'editor a tutto schermo (chunk mappe-editor.js, caricato dopo mappe.js da apriMappa in 07-appunti.ts).
// Blocco 1 (14/12): rettangoli da sinistra a destra, curve, rami che si aprono e chiudono, «+», tenuto premuto = lungo(), zoom a due dita, annulla.
// Diviso da mappe.js col blocco 2 per restare sotto gli 8 KB a chunk (tetto dell'utente): la lista e la Lettura non caricano l'editor.
/** Un dito sul foglio sposta, due dita ingrandiscono; il tocco su un rettangolo è per scrivere. */
const MappeEditor = (() => {
  const MIN = .4, MAX = 2.5, LEGGIBILE = Mappe.LEGGIBILE, STORIA = 50;

  function apri(id?: string, opz: OpzMappa = {}): void {
    const salvato = id ? Stato.prendi<MappaRec>(id) : undefined;
    if (id && !salvato) { avviso('Questa mappa non c’è più.'); return; }
    const m: MappaRec = salvato ? JSON.parse(JSON.stringify(salvato)) : MappaModello.nuova((opz.titolo || '').trim().slice(0, 200));
    let esiste = !!salvato, scelto: string | null = null, scrive: string | null = null, collegaDa: string | null = null, nato: string | null = null, prima = '';
    let tx = 0, ty = 0, s = 1, pos = new Map<string, PosMappa>(), timer = 0;
    const storia: string[] = [], els = new Map<string, HTMLElement>();
    const linee = Mappe.svgN('svg', { class: 'mp-linee', 'aria-hidden': 'true' }) as SVGSVGElement;
    const piano = h('div.mp-piano', null, linee), tela = h('div.mp-tela', { role: 'application', 'aria-label': 'Mappa concettuale' }, piano);
    const annullaB = h('button.btn-ico', { type: 'button', 'aria-label': 'Annulla', title: 'Annulla', disabled: true, onclick: () => annulla() }, icona('annulla', 20)) as HTMLButtonElement;
    const tit = titoloModale('');
    const vista = h('button.mp-vista', { type: 'button', 'aria-label': 'Rimetti in vista', title: 'Rimetti in vista', onclick: () => inquadra(true) }, icona('espandi', 20));
    const altro = tendina('⋯', () => [
      { testo: 'Apri tutti i rami', azione: () => tutti(false) }, { testo: 'Chiudi tutti i rami', azione: () => tutti(true) },
      MappaModello.vuota(m) ? null : { testo: 'Riporta in un appunto', azione: () => { salva(true); void Mappe.riporta(m, undefined, opz); } },
      esiste ? { testo: 'Elimina la mappa', pericolo: true, azione: () => void eliminaMappa() } : null], 'Altro della mappa');
    const d = h('dialog.foglio-sfondo.mp-sfondo', { 'aria-labelledby': tit.id },
      h('div.foglio.mp', null,
        h('div.foglio-testa', null, h('button.btn-testo', { type: 'button', onclick: () => chiudi() }, 'Chiudi'), tit, h('div.mp-azioni', null, annullaB, altro)),
        h('div.mp-corpo', null, tela, vista))) as HTMLDialogElement;
    const md = modale(d, () => { if (scrive) els.get(scrive)?.querySelector<HTMLElement>('.mp-t')?.blur(); else if (collegaDa) finisciCollega(); else chiudi(); });

    // ---------- salvataggio e annulla ----------
    const salva = (subito = false) => {
      clearTimeout(timer);
      const fai = () => {
        if (!esiste && MappaModello.vuota(m)) return;
        m.titolo = MappaModello.radice(m).t.trim() || 'Mappa senza titolo';
        void Stato.salva(JSON.parse(JSON.stringify(m)), !subito); esiste = true;
      };
      if (subito) fai(); else timer = window.setTimeout(fai, 500);
    };
    const ricorda = (f = MappaModello.foto(m)) => { storia.push(f); if (storia.length > STORIA) storia.shift(); annullaB.disabled = false; };
    function annulla(): void {
      const f = storia.pop(); annullaB.disabled = !storia.length; if (!f) return;
      if (scrive) els.get(scrive)?.querySelector<HTMLElement>('.mp-t')?.blur();
      const o = JSON.parse(f) as { nodi: NodoMappa[]; legami: LegameMappa[] }; m.nodi = o.nodi; m.legami = o.legami;
      if (scelto && !MappaModello.nodo(m, scelto)) scelto = null;
      disegna(); salva();
    }
    /** Ogni modifica passa da qui: prima la foto per l'annulla, poi il disegno e il salvataggio. */
    const cambia = (fn: () => void) => { ricorda(); fn(); disegna(); salva(); };

    // ---------- disegno ----------
    function elemento(n: NodoMappa): HTMLElement {
      let el = els.get(n.id);
      if (!el) {
        el = h('div.mp-nodo' + (n.padre === null ? '.mp-radice' : ''), { tabindex: '0', role: 'button', 'data-id': n.id }, h('span.mp-t', { 'data-vuoto': n.padre === null ? 'Argomento centrale' : 'Concetto' }));
        el.addEventListener('keydown', (e: KeyboardEvent) => { if (e.key === 'Enter' && e.target === el) { e.preventDefault(); scrivi(n.id); } });
        lungo(el, () => voci(n.id), 'Concetto');
        els.set(n.id, el); piano.append(el);
        if (storia.length) el.classList.add('mp-nuovo');   // il ramo nato adesso esce dal padre; all'apertura nessuna entrata
      }
      return el;
    }
    function disegna(): void {
      const vis = MappaModello.visibili(m), visti = new Set(vis.map(n => n.id));
      els.forEach((el, k) => { if (!visti.has(k)) { el.remove(); els.delete(k); } });
      for (const n of vis) {
        const el = elemento(n), t = el.querySelector<HTMLElement>('.mp-t')!, f = MappaModello.figli(m, n.id).length;
        if (scrive !== n.id && t.textContent !== n.t) t.textContent = n.t;
        el.classList.toggle('scelto', scelto === n.id);
        el.setAttribute('aria-label', (n.t || (n.padre === null ? 'Argomento centrale' : 'Concetto vuoto')) + (f ? ', ' + plurale(f, 'ramo', 'rami') + (n.chiuso ? ' chiusi' : '') : ''));
        // pulsanti aggiornati al loro posto, non ricreati: il fuoco della tastiera resta dov'è (e i gestori leggono il nodo per id, dopo un annulla è un altro oggetto)
        const pag = parte(el, '.linguetta', !!n.p, () => h('span.linguetta.bordo', { title: 'Pagina del libro' }));
        if (pag) pag.textContent = 'p. ' + n.p;
        const giro = parte(el, '.mp-giro', !!f, () => h('button.mp-giro', { type: 'button', onclick: (e: Event) => {
          e.stopPropagation(); const x = MappaModello.nodo(m, n.id); if (x) cambia(() => { if (x.chiuso) delete x.chiuso; else x.chiuso = 1; }); } }));
        if (giro && giro.dataset.st !== (n.chiuso ? 'c' : 'a') + f) {
          giro.dataset.st = (n.chiuso ? 'c' : 'a') + f; giro.setAttribute('aria-expanded', n.chiuso ? 'false' : 'true'); giro.setAttribute('aria-label', n.chiuso ? 'Apri il ramo' : 'Chiudi il ramo');
          giro.replaceChildren(n.chiuso ? String(MappaModello.sotto(m, n.id).size) : icona('sx', 14));
        }
        parte(el, '.mp-piu', scelto === n.id, () => h('button.mp-piu', { type: 'button', 'aria-label': 'Aggiungi un ramo', title: 'Aggiungi un ramo',
          onclick: (e: Event) => { e.stopPropagation(); aggiungi(n.id); } }, icona('piu', 18)));
      }
      pos = MappaModello.disponi(m, k => { const el = els.get(k)!; return { w: el.offsetWidth, h: el.offsetHeight }; });
      pos.forEach((p, k) => { const st = els.get(k)!.style; st.left = p.x + 'px'; st.top = p.y + 'px'; });
      const b = limiti();
      linee.setAttribute('width', String(b.x2 + 40)); linee.setAttribute('height', String(b.y2 + 40));
      Mappe.traccia(linee, m, vis, pos);
      tit.textContent = MappaModello.radice(m).t.trim() || 'Nuova mappa';
      tela.classList.toggle('mp-collega', !!collegaDa);
    }
    /** La parte `sel` del rettangolo: creata se serve e manca, tolta se non serve più. */
    function parte(el: HTMLElement, sel: string, serve: boolean, crea: () => HTMLElement): HTMLElement | null {
      let x = el.querySelector<HTMLElement>(':scope > ' + sel);
      if (serve && !x) el.append(x = crea()); else if (!serve && x) { x.remove(); x = null; }
      return x;
    }
    const limiti = () => Mappe.bordi(pos);

    // ---------- vista: spostare, ingrandire, rimettere in vista ----------
    const applica = (anima = false) => {
      piano.classList.toggle('mp-anima', anima); piano.style.transform = 'translate(' + tx + 'px,' + ty + 'px) scale(' + s + ')';
      if (anima) setTimeout(() => piano.classList.remove('mp-anima'), 300);
    };
    /** Rimette in vista: tutta la mappa se entra, ma mai sotto il 75% (il testo deve restare leggibile, 12 px);
     *  se non entra, la radice a sinistra e centrata in altezza: il resto si raggiunge spostando il foglio. */
    function inquadra(anima = false): void {
      const b = limiti(), vw = tela.clientWidth, vh = tela.clientHeight, bw = b.x2 - b.x1, bh = b.y2 - b.y1, r = pos.get(MappaModello.radice(m).id)!;
      s = Math.max(LEGGIBILE, Math.min(1, (vw - 48) / bw, (vh - 48) / bh));
      tx = bw * s <= vw - 48 ? (vw - bw * s) / 2 - b.x1 * s : 24 - b.x1 * s;
      ty = bh * s <= vh - 48 ? (vh - bh * s) / 2 - b.y1 * s : vh / 2 - (r.y + r.h / 2) * s;
      applica(anima);
    }
    /** Porta in vista il rettangolo (dopo un ramo nuovo fuori dallo schermo). */
    function mostra(id: string): void {
      const p = pos.get(id); if (!p) return;
      const vw = tela.clientWidth, vh = tela.clientHeight, x = p.x * s + tx, y = p.y * s + ty, w = p.w * s, hh = p.h * s;
      const dx = x < 16 ? 16 - x : x + w > vw - 16 ? vw - 16 - x - w : 0, dy = y < 16 ? 16 - y : y + hh > vh - 72 ? vh - 72 - y - hh : 0;
      if (dx || dy) { tx += dx; ty += dy; applica(); }
    }
    const zoom = (ns: number, cx: number, cy: number) => {
      ns = Math.max(MIN, Math.min(MAX, ns)); tx = cx - (cx - tx) * ns / s; ty = cy - (cy - ty) * ns / s; s = ns; applica();
    };
    const dita = new Map<number, { x: number; y: number }>();
    let mosso = false, x0 = 0, y0 = 0, g0: { dist: number; s: number } | null = null;
    const qui = (e: PointerEvent) => { const r = tela.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
    const coppia = () => { const [a, b] = [...dita.values()]; return { dist: Math.hypot(a.x - b.x, a.y - b.y), cx: (a.x + b.x) / 2, cy: (a.y + b.y) / 2 }; };
    tela.addEventListener('pointerdown', e => {
      if (e.button > 0 || (e.target as HTMLElement).isContentEditable) return;
      dita.set(e.pointerId, qui(e));
      if (dita.size === 1) { mosso = false; x0 = e.clientX; y0 = e.clientY; } else if (dita.size === 2) { mosso = true; g0 = { dist: coppia().dist, s }; }
    });
    tela.addEventListener('pointermove', e => {
      const prima = dita.get(e.pointerId); if (!prima) return;
      const ora = qui(e); dita.set(e.pointerId, ora);
      if (dita.size === 2 && g0) { const c = coppia(); zoom(g0.s * c.dist / Math.max(1, g0.dist), c.cx, c.cy); return; }
      if (!mosso && Math.hypot(e.clientX - x0, e.clientY - y0) < 10) return;
      if (!mosso) { mosso = true; try { tela.setPointerCapture(e.pointerId); } catch (er) { console.warn('mappa: cattura del dito', er); } }
      tx += ora.x - prima.x; ty += ora.y - prima.y; applica();
    });
    const via = (e: PointerEvent) => { dita.delete(e.pointerId); if (dita.size < 2) g0 = null; };
    // il fuoco da tastiera (Tab) e scrollIntoView fanno scorrere la tela anche con overflow hidden: diventa uno spostamento del foglio
    tela.addEventListener('scroll', () => { if (tela.scrollLeft || tela.scrollTop) { tx -= tela.scrollLeft; ty -= tela.scrollTop; tela.scrollLeft = tela.scrollTop = 0; applica(); } });
    tela.addEventListener('pointerup', via); tela.addEventListener('pointercancel', via);
    tela.addEventListener('wheel', e => {
      e.preventDefault(); const r = tela.getBoundingClientRect();
      if (e.ctrlKey || e.metaKey) zoom(s * Math.exp(-e.deltaY / 300), e.clientX - r.left, e.clientY - r.top); else { tx -= e.deltaX; ty -= e.deltaY; applica(); }
    }, { passive: false });
    // il tocco su un rettangolo (il click, che lungo() sopprime dopo un tocco prolungato); dopo uno spostamento no
    tela.addEventListener('click', e => {
      if (mosso) { mosso = false; return; }
      if ((e.target as HTMLElement).closest('button')) return;
      const el = (e.target as HTMLElement).closest<HTMLElement>('.mp-nodo');
      if (!el) { if (scelto && !scrive) { scelto = null; disegna(); } return; }
      const k = el.dataset.id!;
      if (collegaDa) { collegaCon(k); return; }
      if (scrive !== k) scrivi(k);
    });

    // ---------- scrivere ----------
    function scrivi(k: string): void {
      if (scrive && scrive !== k) els.get(scrive)?.querySelector<HTMLElement>('.mp-t')?.blur();
      scelto = k; disegna();
      const el = els.get(k), t = el?.querySelector<HTMLElement>('.mp-t'); if (!el || !t) return;
      scrive = k; prima = MappaModello.foto(m);
      try { t.contentEditable = 'plaintext-only'; } catch (er) { t.contentEditable = 'true'; console.warn('mappa: plaintext-only non disponibile', er); }
      t.focus({ preventScroll: true });
      const r = document.createRange(); r.selectNodeContents(t); r.collapse(false); const sel = getSelection(); sel?.removeAllRanges(); sel?.addRange(r);
      mostra(k);
    }
    piano.addEventListener('input', e => {
      const t = e.target as HTMLElement, n = scrive ? MappaModello.nodo(m, scrive) : null; if (!n || !t.classList.contains('mp-t')) return;
      n.t = (t.textContent || '').replace(/\s+/g, ' ').replace(/^ /, '').slice(0, 200);
      requestAnimationFrame(disegna); salva();
    });
    piano.addEventListener('keydown', e => {
      const t = e.target as HTMLElement; if (!t.isContentEditable) return;
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); t.blur(); }
      else if (e.key === 'Tab' && scrive) { e.preventDefault(); const k = scrive; t.blur(); e.shiftKey ? accanto(k) : aggiungi(k); }
    });
    piano.addEventListener('focusout', e => {
      const t = e.target as HTMLElement; if (!t.isContentEditable || !scrive) return;
      const k = scrive, n = MappaModello.nodo(m, k), nuovo = nato === k; t.contentEditable = 'false'; scrive = null; nato = null;
      if (n) { n.t = n.t.trim(); t.textContent = n.t; }
      // ramo nuovo e il suo testo = un solo passo di annulla; un ramo nuovo lasciato vuoto sparisce (con il suo passo)
      if (n && nuovo && !n.t) { MappaModello.elimina(m, k); storia.pop(); annullaB.disabled = !storia.length; if (scelto === k) scelto = null; salva(); }
      else if (!nuovo && MappaModello.foto(m) !== prima) { ricorda(prima); salva(); }
      disegna();
    });

    // ---------- azioni ----------
    function aggiungi(k: string): void { nuovoRamo(() => MappaModello.aggiungi(m, k)); }
    function accanto(k: string): void { nuovoRamo(() => MappaModello.accanto(m, k)); }
    function nuovoRamo(fai: () => NodoMappa): void {
      if (scrive) els.get(scrive)?.querySelector<HTMLElement>('.mp-t')?.blur();
      ricorda(); const n = fai(); disegna(); scrivi(n.id); nato = n.id;
    }
    const tutti = (chiudiTutti: boolean) => cambia(() => m.nodi.forEach(n => {
      if (chiudiTutti && n.padre !== null && MappaModello.figli(m, n.id).length) n.chiuso = 1; else delete n.chiuso;
    }));
    async function frase(k: string): Promise<void> {
      const n = MappaModello.nodo(m, k), p = n && n.padre ? MappaModello.nodo(m, n.padre) : null; if (!n || !p) return;
      const t = await chiedi('Frase del legame', [{ testo: 'Salva', valore: 'ok' }], 'Come si lega a «' + (p.t || 'il concetto sopra') + '»? Per esempio «è causato da», «comprende».', n.rel || '');
      if (t === null) return;
      cambia(() => { const v = t.trim().slice(0, 60); if (v) n.rel = v; else delete n.rel; });
    }
    function iniziaCollega(k: string): void {
      collegaDa = k; scelto = k; disegna();
      avviso('Tocca il concetto da collegare. Toccane uno già collegato per togliere il collegamento.', 5000);
    }
    function finisciCollega(): void { collegaDa = null; disegna(); }
    async function collegaCon(k: string): Promise<void> {
      const da = collegaDa!; collegaDa = null;
      const f = MappaModello.foto(m), r = MappaModello.collega(m, da, k);
      if (r === null) { disegna(); avviso(k === da ? 'Scegli un altro concetto.' : 'Sono già uniti dalla linea del ramo.'); return; }
      ricorda(f); disegna(); salva();
      if (!r) { avviso('Collegamento tolto.'); return; }
      const t = await chiedi('Frase del collegamento', [{ testo: 'Salva', valore: 'ok' }], 'Facoltativa: che cosa lega i due concetti?', '');
      const l = m.legami.find(x => x.da === da && x.a === k);
      if (l && t && t.trim()) { l.t = t.trim().slice(0, 60); disegna(); salva(); }
    }
    async function eliminaNodo(k: string): Promise<void> {
      const n = MappaModello.nodo(m, k); if (!n) return;
      const quanti = MappaModello.sotto(m, k).size;
      const ok = await chiedi('Eliminare «' + (n.t || 'concetto vuoto') + '»?', [{ testo: 'Elimina', valore: 'si', pericolo: true }],
        quanti ? 'Si eliminano anche ' + plurale(quanti, 'concetto', 'concetti') + ' sotto. Puoi tornare indietro con Annulla.' : 'Puoi tornare indietro con Annulla.');
      if (ok !== 'si') return;
      cambia(() => { MappaModello.elimina(m, k); if (scelto && !MappaModello.nodo(m, scelto)) scelto = null; });
    }
    async function eliminaMappa(): Promise<void> {
      const ok = await chiedi('Eliminare la mappa «' + (m.titolo || 'senza titolo') + '»?', [{ testo: 'Elimina', valore: 'si', pericolo: true }]);
      if (ok !== 'si') return;
      clearTimeout(timer); Stato.elimina(m.id); esiste = false; md.chiudi(); opz.fine?.(null); avviso('Mappa eliminata.');
    }
    /** Tenuto premuto (regola ⭐ dei tasti multifunzione): scorciatoie; «Elimina» in fondo, in rosso, con conferma. Il blocco 4 aggiunge «Chiedi alla mascotte». */
    function voci(k: string): (VoceLungo | null)[] {
      const n = MappaModello.nodo(m, k); if (!n) return [];
      const r = n.padre === null;
      return [
        { t: 'Aggiungi ramo', ic: 'piu', f: () => aggiungi(k) },
        r ? null : { t: 'Aggiungi accanto', ic: 'piu', f: () => accanto(k) },
        r ? null : { t: 'Frase del legame', sotto: n.rel || 'Con il concetto sopra', ic: 'matita', f: () => void frase(k) },
        m.nodi.length > 2 ? { t: 'Collega a…', ic: 'collega', f: () => iniziaCollega(k) } : null,
        n.t.trim() ? { t: 'Riporta in un appunto', sotto: 'Il ramo come elenco', ic: 'appunti', f: () => { salva(true); void Mappe.riporta(m, k, opz); } } : null,
        r ? null : { t: 'Elimina', ic: 'cestino', pericolo: true, f: () => void eliminaNodo(k) },
      ];
    }
    document.addEventListener('keydown', e => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z' && !(e.target as HTMLElement).isContentEditable && !document.querySelector('dialog.dialogo-sfondo')) { e.preventDefault(); annulla(); }
    }, { signal: md.segnale });
    function chiudi(): void { if (scrive) els.get(scrive)?.querySelector<HTMLElement>('.mp-t')?.blur(); salva(true); md.chiudi(); opz.fine?.(esiste ? Stato.prendi<MappaRec>(m.id) || null : null); }

    disegna(); inquadra();
    if (!esiste) scrivi(MappaModello.radice(m).id);
    if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno('mappe'), true), 900);
  }
  return { apri };
})();
