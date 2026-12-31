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
    if (!salvato && opz.unita) m.unita = opz.unita;
    if (!salvato && opz.libro) m.fonte = { libro: opz.libro, ...(opz.capitolo ? { capitolo: opz.capitolo } : {}) };
    /** Blocco 3: il libro della mappa (linguetta «p. N» che apre il lettore) e la padronanza dei rettangoli con una pagina. */
    const libro = () => m.fonte ? Stato.prendi<LibroRec>(m.fonte.libro) : undefined;
    let st: ReturnType<typeof MappaConcetti.stati> | null = null;
    /** Blocco 3, intervento 4: «Ricostruisci a memoria». I rettangoli nascosti, quello che lo studente scrive, i rami chiusi da riaprire alla fine
     *  (durante la prova la mappa è tutta aperta, ma non si salva nulla) e l'esito dopo «Controlla». */
    let rc: { buchi: Set<string>; scritto: Map<string, string>; chiusi: string[]; esito: Map<string, boolean> | null } | null = null;
    let esiste = !!salvato, scelto: string | null = null, scrive: string | null = null, collegaDa: string | null = null, nato: string | null = null, prima = '';
    let tx = 0, ty = 0, s = 1, pos = new Map<string, PosMappa>(), timer = 0;
    const storia: string[] = [], els = new Map<string, HTMLElement>();
    const linee = Mappe.svgN('svg', { class: 'mp-linee', 'aria-hidden': 'true' }) as SVGSVGElement;
    const piano = h('div.mp-piano', null, linee), tela = h('div.mp-tela', { role: 'application', 'aria-label': 'Mappa concettuale' }, piano);
    const annullaB = h('button.btn-ico', { type: 'button', 'aria-label': 'Annulla', title: 'Annulla', disabled: true, onclick: () => annulla() }, icona('annulla', 20)) as HTMLButtonElement;
    const tit = titoloModale('');
    const legenda = h('div.mp-legenda', { hidden: true, 'aria-hidden': 'true' });   // blocco 3: i colori della padronanza detti a parole
    const rcStato = h('p.mp-rc-stato', { role: 'status', 'aria-live': 'polite' }), rcBottoni = h('div.bottoni');
    const rcBarra = h('div.mp-rc-barra', { hidden: true }, rcStato, rcBottoni);
    const vista = h('button.mp-vista', { type: 'button', 'aria-label': 'Rimetti in vista', title: 'Rimetti in vista', onclick: () => inquadra(true) }, icona('espandi', 20));
    const altro = tendina('⋯', () => [
      { testo: 'Apri tutti i rami', azione: () => tutti(false) }, { testo: 'Chiudi tutti i rami', azione: () => tutti(true) },
      MappaModello.vuota(m) ? null : { testo: 'Riporta in un appunto', azione: () => { salva(true); void Mappe.riporta(m, undefined, opz); } },
      m.nodi.filter(n => n.padre !== null && n.t.trim()).length > 1 ? { testo: 'Ricostruisci a memoria', azione: () => ricostruisci() } : null,
      libro() ? { testo: 'Pagina del rettangolo', azione: () => void pagina() } : null,
      m.revisione ? { testo: 'Revisione · ' + m.revisione.voto + '/30', azione: () => revisione(undefined, true) } : null,
      { testo: m.revisione ? 'Nuova revisione' : 'Revisione della mascotte', azione: () => revisione() },
      esiste ? { testo: 'Elimina la mappa', pericolo: true, azione: () => void eliminaMappa() } : null], 'Altro della mappa');
    const d = h('dialog.foglio-sfondo.mp-sfondo', { 'aria-labelledby': tit.id },
      h('div.foglio.mp', null,
        h('div.foglio-testa', null, h('button.btn-testo', { type: 'button', onclick: () => chiudi() }, 'Chiudi'), tit, h('div.mp-azioni', null, annullaB, altro)),
        h('div.mp-corpo', null, tela, legenda, vista, rcBarra))) as HTMLDialogElement;
    unico(d, 'mappa ' + (id || 'nuova'), () => { if (!storia.length) chiudi(); });
    const md = modale(d, () => { if (rc && !scrive) esciRc(); else if (scrive) els.get(scrive)?.querySelector<HTMLElement>('.mp-t')?.blur(); else if (collegaDa) finisciCollega(); else chiudi(); });
    void caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(() => Uso.a('map', m.id, d), () => undefined);   // R6a: registro d'uso

    // ---------- salvataggio e annulla ----------
    // 23/12 (M-1): la mappa può cambiare su un altro dispositivo mentre qui è aperta. Prima si salvava la copia fatta all'apertura e il ramo nuovo spariva ovunque
    let base = JSON.stringify(m);
    const riprendi = (): boolean => {
      const x = esiste ? Stato.prendi<MappaRec>(m.id) : undefined; if (!x || JSON.stringify(x) === base) return false;   // il contenuto, non la data: se la più nuova è di qui l'unione tiene la stessa data
      UnioneParti.riporta(m, JSON.parse(base), x); base = JSON.stringify(x);
      storia.length = 0; annullaB.disabled = true; if (scelto && !MappaModello.nodo(m, scelto)) scelto = null; return true;   // «Annulla» toglierebbe anche i rami arrivati
    };
    const zitto = Stato.ascolta(() => { if (!rc && !scrive && riprendi()) disegna(); });
    /** Stesso contenuto, revisione compresa. Fuori ciò che mette chi salva: data, account, ore delle modifiche, e il titolo che viene dal centro. */
    const uguale = (a: MappaRec, b: MappaRec): boolean => (Object.keys({ ...a, ...b }) as (keyof MappaRec)[]).every(k => ['updatedAt', 'titolo', 'mt', 'acc'].includes(String(k)) || JSON.stringify(a[k]) === JSON.stringify(b[k]));
    const salva = (subito = false) => {
      clearTimeout(timer);
      const fai = () => {
        if (rc || (!esiste && MappaModello.vuota(m))) return;   // durante «Ricostruisci» la mappa è aperta tutta solo per la prova
        // N89.b (31/12): intatta non si riscrive, se no chiuderla batteva con la data nuova l'eliminazione fatta altrove (D). Se qui si è scritto, resta
        if (esiste && uguale(m, JSON.parse(base) as MappaRec)) { if (!Stato.prendi(m.id)) { esiste = false; avviso('Questa mappa non c\'è più: è stata eliminata da un altro dispositivo.'); } return; }
        m.titolo = MappaModello.radice(m).t.trim() || 'Mappa senza titolo';
        const nuove = riprendi(), c = JSON.parse(JSON.stringify(m)) as MappaRec; void Stato.salva(c, !subito); esiste = true; base = JSON.stringify(c);
        if (nuove && !scrive) disegna();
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
        el.addEventListener('keydown', (e: KeyboardEvent) => { if (e.key === 'Enter' && e.target === el && (!rc || rc.buchi.has(n.id) && !rc.esito)) { e.preventDefault(); scrivi(n.id); } });
        lungo(el, () => voci(n.id), 'Concetto');
        els.set(n.id, el); piano.append(el);
        if (storia.length) el.classList.add('mp-nuovo');   // il ramo nato adesso esce dal padre; all'apertura nessuna entrata
      }
      return el;
    }
    function disegna(): void {
      const vis = MappaModello.visibili(m), visti = new Set(vis.map(n => n.id)), nt = new Set((m.revisione ? m.revisione.note : []).filter(x => !x.stato).map(x => x.nodo));
      els.forEach((el, k) => { if (!visti.has(k)) { el.remove(); els.delete(k); } });
      for (const n of vis) {
        const el = elemento(n), t = el.querySelector<HTMLElement>('.mp-t')!, f = MappaModello.figli(m, n.id).length;
        const bu = !!rc && rc.buchi.has(n.id), es = bu && rc!.esito ? rc!.esito.get(n.id) : undefined, vis = bu ? (es ? n.t : rc!.scritto.get(n.id) || '') : n.t;
        if (scrive !== n.id && t.textContent !== vis) t.textContent = vis;
        t.dataset.vuoto = bu ? (es === false ? 'Vuoto' : '?') : n.padre === null ? 'Argomento centrale' : 'Concetto';
        el.classList.toggle('mp-buco', bu); el.classList.toggle('mp-giusto', es === true); el.classList.toggle('mp-sbagliato', es === false);
        const segno = parte(el, '.mp-segno', es === true, () => h('span.mp-segno', { 'aria-hidden': 'true' }, segnoSpunta()));
        const giusto = parte(el, '.mp-giusto-t', es === false, () => h('span.mp-giusto-t'));
        if (giusto) giusto.textContent = 'Giusto: ' + n.t;
        void segno;
        el.classList.toggle('scelto', scelto === n.id); el.classList.toggle('mp-nota', !rc && nt.has(n.id));   // blocco 4: segno a margine della nota aperta
        // blocco 3: la padronanza è un bordo colorato e anche una parola (nel nome per il lettore di schermo e nella legenda): mai solo il colore
        const sp = st && !rc && n.padre !== null ? st.get(n.id) : undefined,   // in «Ricostruisci» il rosso è solo dell'errore
          ver = !!sp && sp !== 'non_verificato';
        if (ver) { el.dataset.stato = sp; el.style.setProperty('--mp-st', MappaConcetti.COL[sp as keyof typeof MappaConcetti.COL]); }
        else if (el.dataset.stato) { delete el.dataset.stato; el.style.removeProperty('--mp-st'); }
        el.setAttribute('aria-label', bu ? (es === true ? 'Giusto: ' + n.t : es === false ? 'Sbagliato, hai scritto «' + (rc!.scritto.get(n.id) || '') + '». Giusto: ' + n.t : 'Concetto nascosto' + (vis ? ', hai scritto ' + vis : ', da scrivere'))
          : (n.t || (n.padre === null ? 'Argomento centrale' : 'Concetto vuoto')) + (f ? ', ' + plurale(f, 'ramo', 'rami') + (n.chiuso ? ' chiusi' : '') : '')
          + (ver ? ', ' + MappaConcetti.NOME[sp as keyof typeof MappaConcetti.NOME].toLowerCase() : '') + (!rc && nt.has(n.id) ? ', con una nota della revisione' : ''));
        // pulsanti aggiornati al loro posto, non ricreati: il fuoco della tastiera resta dov'è (e i gestori leggono il nodo per id, dopo un annulla è un altro oggetto)
        // blocco 3, intervento 2: con il libro nell'app la linguetta apre il lettore a quella pagina (la stessa funzione della scheda Indice)
        const pag = parte(el, '.linguetta', !!n.p, () => libro() ? h('button.linguetta.bordo', { type: 'button', onclick: (e: Event) => {
          e.stopPropagation(); const x = MappaModello.nodo(m, n.id), l = libro(); if (x && x.p && l) { salva(true); apriLibroA(l, x.p); } } }) : h('span.linguetta.bordo', { title: 'Pagina del libro' }));
        el.classList.toggle('con-pag', !!pag);
        if (pag) { pag.textContent = 'p. ' + n.p; if (pag.tagName === 'BUTTON') pag.setAttribute('aria-label', 'Apri il libro a pagina ' + n.p); }
        const giro = parte(el, '.mp-giro', !!f && !rc, () => h('button.mp-giro', { type: 'button', onclick: (e: Event) => {
          e.stopPropagation(); const x = MappaModello.nodo(m, n.id); if (x) cambia(() => { if (x.chiuso) delete x.chiuso; else x.chiuso = 1; }); } }));
        if (giro && giro.dataset.st !== (n.chiuso ? 'c' : 'a') + f) {
          giro.dataset.st = (n.chiuso ? 'c' : 'a') + f; giro.setAttribute('aria-expanded', n.chiuso ? 'false' : 'true'); giro.setAttribute('aria-label', n.chiuso ? 'Apri il ramo' : 'Chiudi il ramo');
          giro.replaceChildren(n.chiuso ? String(MappaModello.sotto(m, n.id).size) : icona('sx', 14));
        }
        parte(el, '.mp-piu', scelto === n.id && !rc, () => h('button.mp-piu', { type: 'button', 'aria-label': 'Aggiungi un ramo', title: 'Aggiungi un ramo',
          onclick: (e: Event) => { e.stopPropagation(); aggiungi(n.id); } }, icona('piu', 18)));
      }
      pos = MappaModello.disponi(m, k => { const el = els.get(k)!; return { w: el.offsetWidth, h: el.offsetHeight }; });
      pos.forEach((p, k) => { const st = els.get(k)!.style; st.left = p.x + 'px'; st.top = p.y + 'px'; });
      const b = limiti();
      linee.setAttribute('width', String(b.x2 + 40)); linee.setAttribute('height', String(b.y2 + 40));
      Mappe.traccia(linee, m, vis, pos);
      tit.textContent = MappaModello.radice(m).t.trim() || 'Nuova mappa';
      tela.classList.toggle('mp-collega', !!collegaDa);
      d.classList.toggle('mp-rc', !!rc); annullaB.hidden = altro.hidden = !!rc;
      if (rc) tit.textContent = 'Ricostruisci · ' + (rc.esito ? [...rc.esito.values()].filter(Boolean).length : [...rc.scritto.values()].filter(x => x.trim()).length) + ' di ' + rc.buchi.size;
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
      if (rc) { if (rc.buchi.has(k) && !rc.esito && scrive !== k) scrivi(k); return; }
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
      if (rc) { rc.scritto.set(n.id, (t.textContent || '').replace(/\s+/g, ' ').slice(0, 200)); requestAnimationFrame(disegna); return; }
      n.t = (t.textContent || '').replace(/\s+/g, ' ').replace(/^ /, '').slice(0, 200);
      requestAnimationFrame(disegna); salva();
    });
    piano.addEventListener('keydown', e => {
      const t = e.target as HTMLElement; if (!t.isContentEditable) return;
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); t.blur(); }
      else if (e.key === 'Tab' && scrive && rc) {   // Ricostruisci: Tab passa al rettangolo nascosto dopo (o prima)
        e.preventDefault(); const b = [...rc.buchi], i = b.indexOf(scrive), k = b[(i + (e.shiftKey ? b.length - 1 : 1)) % b.length]; t.blur(); scrivi(k);
      } else if (e.key === 'Tab' && scrive) { e.preventDefault(); const k = scrive; t.blur(); e.shiftKey ? accanto(k) : aggiungi(k); }
    });
    piano.addEventListener('focusout', e => {
      const t = e.target as HTMLElement; if (!t.isContentEditable || !scrive) return;
      const k = scrive, n = MappaModello.nodo(m, k), nuovo = nato === k; t.contentEditable = 'false'; scrive = null; nato = null;
      if (rc) { scelto = null; disegna(); return; }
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
      cambia(() => { const x = MappaModello.nodo(m, k), v = t.trim().slice(0, 60); if (x) { if (v) x.rel = v; else delete x.rel; } });   // N89.b: riletto, se intanto è arrivata un'altra versione `n` non è più nella mappa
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
      clearTimeout(timer); zitto(); Stato.elimina(m.id); esiste = false; md.chiudi(); opz.fine?.(null); avviso('Mappa eliminata.');
    }
    /** Blocco 3, intervento 2: la pagina del libro del rettangolo scelto (vuota = nessuna). Dal ⋯: il tenuto premuto ha già 6 voci. */
    async function pagina(): Promise<void> {
      const n = scelto ? MappaModello.nodo(m, scelto) : null;
      if (!n) { avviso('Tocca prima un rettangolo, poi torna qui.'); return; }
      const t = await chiedi('Pagina del libro', [{ testo: 'Salva', valore: 'ok' }], 'A che pagina di «' + (libro()?.nome || 'libro') + '» si trova «' + (n.t || 'questo concetto') + '»? Vuota per toglierla.', n.p ? String(n.p) : '');
      if (t === null) return;
      const v = parseInt(t, 10);
      if (t.trim() && !(v > 0)) { avviso('Scrivi il numero della pagina, per esempio 42.'); return; }
      cambia(() => { const x = MappaModello.nodo(m, n.id); if (x) { if (v > 0) x.p = v; else delete x.p; } }); padronanza();
    }
    /** Blocco 3, intervento 3: colori della padronanza dal chunk mappa-concetti.js (stesso calcolo della scheda Indice), con la legenda a parole. */
    function padronanza(): void {
      if (!libro()) return;
      conMappaConcetti().then(() => {
        const l = libro(); if (!l) return;
        st = MappaConcetti.stati(m, l); disegna();
        const usati = (['da_studiare', 'da_consolidare', 'in_consolidamento', 'consolidato'] as const).filter(s => [...st!.entries()].some(([k, x]) => x === s && MappaModello.nodo(m, k)?.padre !== null));
        legenda.replaceChildren(...usati.map(s => h('span', null, h('i', { style: { background: MappaConcetti.COL[s] } }), MappaConcetti.NOME[s])));
        legenda.hidden = !usati.length;
      }, () => undefined);
    }
    /** Intervento 4 (direzione unslop confermata dall'utente): i rettangoli nascosti diventano vuoti tratteggiati a matita con «?»,
     *  si toccano e si scrivono; «Controlla» li confronta (un refuso piccolo è giusto) e manda i sbagliati nel ripasso. Vale per qualsiasi mappa. */
    function ricostruisci(): void {
      if (scrive) els.get(scrive)?.querySelector<HTMLElement>('.mp-t')?.blur();
      conMappaConcetti().then(() => {
        const b = MappaConcetti.buchi(m, st || undefined);
        if (!b.length) { avviso('Scrivi prima qualche concetto nella mappa.'); return; }
        const chiusi = rc ? rc.chiusi : m.nodi.filter(n => n.chiuso).map(n => n.id);
        m.nodi.forEach(n => { delete n.chiuso; });
        rc = { buchi: new Set(b), scritto: new Map(), chiusi, esito: null }; scelto = null; collegaDa = null;
        rcStato.textContent = 'Scrivi i concetti che mancano, poi tocca «Controlla».';
        rcBottoni.replaceChildren(h('button.btn', { type: 'button', onclick: controlla }, 'Controlla'), h('button.btn.neutro', { type: 'button', onclick: esciRc }, 'Esci'));
        rcBarra.hidden = false; legenda.hidden = true;
        disegna(); inquadra(); mostra(b[0]);
        if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno('mapparicostruisci'), true), 600);
      }, () => avviso('Ricostruisci non disponibile: controlla la connessione.'));
    }
    function controlla(): void {
      if (!rc) return;
      if (scrive) els.get(scrive)?.querySelector<HTMLElement>('.mp-t')?.blur();
      const esito = new Map<string, boolean>(), sbagliati: string[] = [];
      rc.buchi.forEach(k => { const n = MappaModello.nodo(m, k)!, ok = MappaConcetti.simile(rc!.scritto.get(k) || '', n.t); esito.set(k, ok); if (!ok) sbagliati.push(k); });
      rc.esito = esito;
      const nr = MappaConcetti.ricorda(m, sbagliati);
      rcStato.textContent = (rc.buchi.size - sbagliati.length) + ' su ' + rc.buchi.size + ' giuste' + (nr ? ' · ' + nr + ' nel ripasso' : '');
      rcBottoni.replaceChildren(h('button.btn', { type: 'button', onclick: esciRc }, 'Fine'), h('button.btn.neutro', { type: 'button', onclick: ricostruisci }, 'Rifai'));
      disegna();
    }
    /** Fine della prova: i rami chiusi tornano chiusi e la mappa riprende com'era (nessun salvataggio durante la prova). */
    function esciRc(): void {
      if (!rc) return;
      if (scrive) els.get(scrive)?.querySelector<HTMLElement>('.mp-t')?.blur();
      const c = new Set(rc.chiusi); m.nodi.forEach(n => { if (c.has(n.id)) n.chiuso = 1; });
      rc = null; rcBarra.hidden = true; legenda.hidden = !legenda.childElementCount;
      disegna(); inquadra();
    }
    /** Blocco 4: revisione della mascotte (chunk mappe-revisione.js); `vedi` = la revisione salvata, senza chiamate. */
    function revisione(ramo?: string, vedi = false): void {
      if (scrive) els.get(scrive)?.querySelector<HTMLElement>('.mp-t')?.blur(); if (rc) esciRc();
      const o = { ramo, cambia, vai: (k: string) => { for (let x = MappaModello.nodo(m, k); x; x = x.padre ? MappaModello.nodo(m, x.padre) : undefined) if (x.id !== k) delete x.chiuso; scelto = k; disegna(); mostra(k); els.get(k)?.focus(); } };
      salva(true); caricaChunk('mappe-revisione.js', () => typeof MappaRevisione !== 'undefined').then(() => void MappaRevisione.apri(m, o, vedi), () => avviso('Revisione non disponibile: controlla la connessione.'));
    }
    /** Tenuto premuto (regola ⭐ dei tasti multifunzione): scorciatoie; «Elimina» in fondo, in rosso, con conferma. «Chiedi alla mascotte» (blocco 4) al posto di «Aggiungi ramo», che resta col «+». */
    function voci(k: string): (VoceLungo | null)[] {
      const n = MappaModello.nodo(m, k); if (!n || rc) return [];
      const r = n.padre === null;
      return [
        { t: 'Chiedi alla mascotte', sotto: r ? 'Revisione della mappa' : 'Revisione di questo ramo', ic: 'penna', f: () => revisione(r ? undefined : k) },   // blocco 4: «Aggiungi ramo» resta col «+»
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
    function chiudi(): void { if (rc) esciRc(); if (scrive) els.get(scrive)?.querySelector<HTMLElement>('.mp-t')?.blur(); salva(true); zitto(); md.chiudi(); opz.fine?.(esiste ? Stato.prendi<MappaRec>(m.id) || null : null); }

    disegna(); inquadra(); padronanza();
    if (opz.ricostruisci) ricostruisci();
    else if (!esiste) scrivi(MappaModello.radice(m).id);
    if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => { Aiuti.uno('mappe'); Aiuti.uno('mappapagina'); }, true), 900);   // il secondo al giro dopo (uno per visita)
  }
  return { apri };
})();
