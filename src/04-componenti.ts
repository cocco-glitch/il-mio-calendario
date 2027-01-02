// ============================================================
// 04-componenti.ts — Pezzi riusabili dell'interfaccia:
// foglio (modale), dialogo di scelta, avviso (toast), campo ricorrenza.
// ============================================================

const ICONE: Record<string, string> = {
  oggi: '<path d="M4 11l8-7 8 7v8a1 1 0 0 1-1 1h-4v-6h-6v6H5a1 1 0 0 1-1-1z"/>',
  cal: '<rect x="3.5" y="5" width="17" height="15" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
  studio: '<path d="M3 8.5l9-4.5 9 4.5-9 4.5z"/><path d="M7 11v5c1.5 1.6 3.2 2.3 5 2.3s3.5-.7 5-2.3v-5M21 8.5V14"/>',
  task: '<path d="M4 6.5l2 2 3.5-4M4 16.5l2 2 3.5-4M13 7h7M13 17h7"/>',
  note: '<path d="M6 3.5h9l4 4V20a.5.5 0 0 1-.5.5h-12A.5.5 0 0 1 6 20z"/><path d="M9 12h7M9 16h5"/>',
  appunti: '<path d="M5 4.5h11.5l2.5 2.5v12.5H5z"/><path d="M8.5 9h7M8.5 12.5h7M8.5 16h4"/><path d="M14 3v3"/>',
  altro: '<circle cx="12" cy="12" r="3"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/>',
  cerca: '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>',
  piu: '<path d="M12 5v14M5 12h14"/>',
  sx: '<path d="M14.5 5l-7 7 7 7"/>',
  dx: '<path d="M9.5 5l7 7-7 7"/>',
  ripeti: '<path d="M4 12a8 8 0 0 1 14-5l2 2M20 12a8 8 0 0 1-14 5l-2-2M20 4v5h-5M4 20v-5h5"/>',
  luogo: '<path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0 1 13 0c0 5-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/>',
  campana: '<path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 2h-15zM10 20.5a2 2 0 0 0 4 0"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
};
const MODELLI_ICONA = new Map<string, HTMLElement>();   // v0.17: ogni icona si costruisce una volta e poi si clona
function icona(nome: string, dim = 22): HTMLElement {
  const k = nome + '|' + dim;
  let m = MODELLI_ICONA.get(k);
  if (!m) {
    m = h('span.ico');
    m.innerHTML = '<svg viewBox="0 0 24 24" width="' + dim + '" height="' + dim + '" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (ICONE[nome] || '') + '</svg>';
    MODELLI_ICONA.set(k, m);
  }
  return m.cloneNode(true) as HTMLElement;
}

/** R2 (U-021, 06/12): un solo modale. Foglio, visore e chiedi sono <dialog> aperti con showModal(): fuoco intrappolato,
 *  sfondo inerte, fuoco restituito alla chiusura. Esc si gestisce dal keydown con preventDefault: la chiusura nativa
 *  (che Chromium forza dopo due «cancel» annullati senza un tocco in mezzo) non parte; «cancel» (Indietro di Android)
 *  e «close» restano come rete: se il browser chiude da sé, il modale si riapre e decide `esc`. */
function modaleInCima(): HTMLDialogElement | null {
  let m: NodeListOf<HTMLDialogElement>;
  try { m = document.querySelectorAll<HTMLDialogElement>('dialog:modal'); } catch (_) { m = document.querySelectorAll<HTMLDialogElement>('dialog[open]'); }
  return m.length ? m[m.length - 1] : null;
}
/** 25/12 (rilievo di D): la pagina non si tocca finché si cancellano i dati. `inert` sul body non vale per un modale già aperto: chi scriveva in un appunto continuava, e quel testo
 *  andava perso. Si conta: chi ferma e chi chiama possono fermare tutti e due. */
let fermi = 0, fuocoFermo: HTMLElement | null = null;
function fermaTocchi(si: boolean): void {
  if (si && !fermi) fuocoFermo = document.activeElement as HTMLElement | null;
  fermi = Math.max(0, fermi + (si ? 1 : -1)); for (const x of [document.body, ...Array.from(document.querySelectorAll('dialog'))]) x.inert = !!fermi;
  if (si) (document.activeElement as HTMLElement | null)?.blur(); else if (!fermi && fuocoFermo?.isConnected) fuocoFermo.focus({ preventScroll: true });
}
/** Ciò che è scritto e non ancora salvato (l'appunto aperto) va in Stato, subito. Il disco non si aspetta: chi spedisce legge da Stato, e con un'altra finestra che scrive senza sosta la coda non finisce mai. */
const salvaAperti = (): void => { dispatchEvent(new Event('imc-salva')); };
/** A dati cancellati: ciò che è aperto li riguarda, e si risalverebbe. Senza il lavoro di chiusura dei visori (`via`); avvisi e pillole restano. */
function chiudiAperti(): void {
  for (const d of Array.from(document.querySelectorAll<Unico>('dialog[open]')).reverse()) { d.via?.(); if (d.isConnected) { document.body.append(...Array.from(d.querySelectorAll('#avvisi, #pillole'))); d.remove(); } }
}
/** 04/12: dove si appendono fogli, menu e avvisi. R2: dentro il modale in cima (fuori sarebbe inerte e sotto);
 *  in schermo intero (lettore PDF) l'elemento a schermo intero, se il modale in cima lo contiene. */
const radice = (): HTMLElement => {
  const m = modaleInCima(), f = document.fullscreenElement as HTMLElement | null;
  return f && (!m || m.contains(f)) ? f : m || document.body;
};
/** 24/12: le pillole (registrazione, lavori in sottofondo) stanno in una pila sola, una sopra l'altra: prima erano tutte nello stesso punto e l'ultima
 *  copriva i tasti delle altre. Quella della registrazione (.registra) resta in fondo, la più vicina al dito. La pila sale sopra la tastiera
 *  (il telefono non accorcia la pagina: lo dice solo visualViewport) e dice agli avvisi quanto è alta (--pila). */
function impila(p: HTMLElement): void {
  let c = document.getElementById('pillole');
  if (!c) {
    c = h('div', { id: 'pillole' }); const el = c, v = window.visualViewport, st = document.documentElement.style;
    const misura = () => { st.setProperty('--pila', el.offsetHeight + 'px'); const t = v && v.scale === 1 ? innerHeight - v.height - v.offsetTop : 0; el.classList.toggle('su-tastiera', t > 100); st.setProperty('--tastiera', Math.max(0, Math.round(t)) + 'px'); };
    new ResizeObserver(misura).observe(c); v?.addEventListener('resize', misura); v?.addEventListener('scroll', misura);
  }
  c.append(p); radice().append(c);
}
/** L'elemento, o dopo un ridisegno quello nuovo uguale (stesso tag e stessa etichetta): dove riportare il fuoco alla chiusura. */
function gemello(el: HTMLElement | null): HTMLElement | null {
  if (!el || el.isConnected) return el;
  const k = (x: Element) => x.tagName + (x.getAttribute('aria-label') || x.getAttribute('title') || x.textContent || '').trim();
  return Array.from(document.querySelectorAll<HTMLElement>(el.tagName)).find(x => k(x) === k(el)) || null;
}
/** Un tocco sullo sfondo del dialogo chiama `via` solo se comincia e finisce lì. Se comincia o finisce su altro (testo selezionato e rilasciato fuori,
 *  un avviso che compare a metà), il browser dà il clic all'antenato comune, cioè al dialogo: si chiudeva da solo (CI 51375532622, 23/12). */
function toccoFuori(d: HTMLDialogElement, via: () => void, fuori = (e: MouseEvent) => e.target === d && document.elementFromPoint(e.clientX, e.clientY) === d): void {
  let giu = true;
  d.onpointerdown = e => { giu = fuori(e); };
  d.onclick = e => { if (giu && fuori(e)) via(); giu = true; };
}
function modale(d: HTMLDialogElement, esc: (e?: KeyboardEvent) => void, fuori?: boolean): { chiudi: () => void; segnale: AbortSignal } {
  const prima = document.activeElement as HTMLElement | null, ac = new AbortController();
  let fatto = false;
  if (fuori) toccoFuori(d, esc);
  d.tabIndex = -1;   // un tocco su una parte non attivabile tiene il fuoco nel modale (Esc arriva qui)
  d.addEventListener('keydown', e => { if (e.key === 'Escape' && !e.defaultPrevented) { e.preventDefault(); esc(e); } });
  d.addEventListener('cancel', e => { e.preventDefault(); esc(); });
  d.addEventListener('close', () => { if (!fatto) { try { d.showModal(); } catch (er) { console.warn('modale: riapertura', er); } esc(); } });
  // i modali stanno nel body (il top layer li ordina): dentro un altro modale sparirebbero con lui (es. visore aperto da un foglio che poi si chiude)
  document.body.appendChild(d);
  try { d.showModal(); } catch (e) { console.warn('modale: showModal non disponibile', e); d.setAttribute('open', ''); }
  d.inert = !!fermi;
  // pillole (registrazione, lavoro in sottofondo) e avvisi già a schermo (il foglio può arrivare dopo l'avviso, 23/12): restano sopra e toccabili.
  // Non in un dialogo di scelta: gli avvisi coprirebbero le risposte; tornano in cima quando si chiude
  d.append(...Array.from(document.querySelectorAll('#pillole:not(:empty)' + (d.matches('.dialogo-sfondo') ? '' : ', #avvisi:not(:empty)')))); liberaPresto();
  const chiudi = () => {
    if (fatto) return; fatto = true; ac.abort();
    // avvisi nati nel modale (es. «Eliminato · Annulla») e pillole sopravvivono alla chiusura
    const z = Array.from(d.querySelectorAll<HTMLElement>('#avvisi, #pillole')).filter(x => x.children.length);
    try { if (d.open) d.close(); } catch (e) { console.warn('modale: chiusura', e); }
    d.remove();
    radice().append(...z);
    gemello(prima)?.focus?.({ preventScroll: true });   // dopo un ridisegno: il pulsante nuovo uguale
    document.dispatchEvent(new Event('imc-modale-chiuso'));   // audit 17/12 n. 8: 09-main ridisegna ora ciò che è cambiato sotto un visore
  };
  return { chiudi, segnale: ac.signal };
}
/** Titolo dei modali: h2 vero, letto all'apertura (aria-labelledby) e punto di partenza del Tab. */
function titoloModale(testo: string, classe = ''): HTMLElement {
  return h('h2.foglio-titolo' + classe, { id: 'tit-' + Math.random().toString(36).slice(2, 8), tabIndex: -1 }, testo);
}
function primoFuoco(d: HTMLElement, tit: HTMLElement): void {
  const af = d.querySelector<HTMLElement>('[autofocus]');
  (af || tit).focus({ preventScroll: true });
}

type Unico = HTMLDialogElement & { via?: () => void };
/** 24/12: con la rete lenta un secondo tocco, mentre il file della funzione arriva, apriva due fogli uguali uno sopra l'altro. Come in visore(): quello con la stessa
 *  `chiave`, aperto da meno di 1 s, lascia il posto a questo. `via` lo chiude solo se non ci si è già scritto. Da chiamare prima di modale(). */
function unico(d: Unico, chiave: string, via: () => void): void {
  for (const x of document.querySelectorAll<Unico>('dialog[open]')) if (x.dataset.unico === chiave && Date.now() - +x.dataset.aperto! < 1000) x.via?.();
  d.dataset.unico = chiave; d.dataset.aperto = String(Date.now()); d.via = via;
}
/** Foglio modale a tutta altezza su telefono, centrato su PC. */
function foglio(opz: {
  titolo: string;
  corpo: HTMLElement;
  salva?: () => boolean | void;       // ritorna false per non chiudere
  etichettaSalva?: string;
  elimina?: () => void;
  allaChiusura?: () => void;          // v0.41: chiamata comunque si chiuda (Annulla, sfondo, Esc, salva)
  senzaBozza?: boolean;               // U-010: i controlli si salvano da soli: chiudere non chiede «Salvare?» (vale anche con etichettaSalva «Chiudi»)
}): { chiudi: () => void; segnale: AbortSignal } {
  let chiuso = false;
  Tocco.suono('nav');
  const chiudi = () => { if (chiuso) return; chiuso = true; m.chiudi(); if (opz.allaChiusura) opz.allaChiusura(); };
  // U-010: con modifiche non salvate, sfondo, Esc e Annulla chiedono prima di buttarle via (prima: chiusura muta, testo perso)
  let sporco = false, chiedendo = false;
  // cercare o filtrare non è scrivere: i campi di ricerca (e quelli con data-non-bozza) non rendono il foglio «da salvare»
  const segna = (e: Event) => { const t = e.target as HTMLElement | null; if (!(t instanceof HTMLInputElement && t.type === 'search') && !t?.closest('[data-non-bozza]')) sporco = true; };
  const puoBozza = !!opz.salva && !opz.senzaBozza && opz.etichettaSalva !== 'Chiudi';
  const chiedeBozza = () => puoBozza && sporco;
  const prova = async () => {
    if (chiuso || chiedendo) return;
    if (!chiedeBozza()) { chiudi(); return; }
    chiedendo = true;
    const s = await chiedi('Salvare le modifiche?', [{ testo: opz.etichettaSalva || 'Salva', valore: 'salva' }, { testo: 'Non salvare', valore: 'via', pericolo: true }], 'Hai scritto qualcosa che non è ancora salvato.');
    chiedendo = false;
    if (s === 'salva') { if (opz.salva?.() !== false) chiudi(); } else if (s === 'via') chiudi();
  };
  // U-150: «Annulla» solo se c'è qualcosa da annullare; altrimenti «Chiudi», e mai due «Chiudi» nella stessa testata
  const tit = titoloModale(opz.titolo);
  const sfondo = h('dialog.foglio-sfondo', { 'aria-labelledby': tit.id, oninput: segna, onchange: segna },
    h('div.foglio', null,
      h('div.foglio-testa', null,
        opz.etichettaSalva === 'Chiudi' && opz.salva ? h('span', { style: { width: '56px' } }) : h('button.btn-testo', { type: 'button', onclick: () => void prova() }, puoBozza ? 'Annulla' : 'Chiudi'),
        tit,
        opz.salva
          ? h('button.btn-testo.forte', { type: 'button', onclick: () => { if (opz.salva!() !== false) chiudi(); } }, opz.etichettaSalva || 'Salva')
          : h('span', { style: { width: '56px' } }),
      ),
      h('div.foglio-corpo', null, opz.corpo),
      // v0.80.2: «Elimina» in un piede fisso, sempre in vista (in fondo al corpo finiva fuori schermo su telefono e iPad orizzontale)
      opz.elimina ? h('div.foglio-piede', null, h('button.btn.pericolo', { type: 'button', onclick: () => opz.elimina!() }, 'Elimina')) : null,
    ),
  ) as HTMLDialogElement;
  unico(sfondo, opz.titolo, () => { if (!sporco) chiudi(); });
  // Esc: senza modifiche chiude subito; con modifiche chiede, un attimo dopo (lo stesso Esc non deve chiudere anche «Salvare?»)
  const m = modale(sfondo, () => { if (!chiedeBozza()) chiudi(); else setTimeout(() => void prova(), 0); }, true);
  primoFuoco(sfondo, tit);
  return { chiudi, segnale: m.segnale };
}

/** Dialogo di scelta (al posto di confirm/alert, che su iOS in PWA danno problemi).
 *  v0.57 (A11): <dialog>.showModal() → focus intrappolato, Esc = Annulla, sfondo inerte; il focus torna dov'era. R2: stesso modale() di foglio e visore. */
/** 156: una scelta con `sotto` diventa una riga con icona, titolo e spiegazione (`consigliata`: l'unica con l'accento). */
function chiedi(titolo: string, scelte: { testo: string; valore: string; pericolo?: boolean; sotto?: string; ic?: string; consigliata?: boolean }[], testo?: string, campo?: string): Promise<string | null> {
  return new Promise(ok => {
    let finito = false;
    const fine = (v: string | null) => { if (finito) return; finito = true; m.chiudi(); ok(v); };
    const idT = 'dlg-' + Math.random().toString(36).slice(2, 8);
    // D5.8: con `campo` il dialogo chiede un testo (al posto di prompt); ogni scelta restituisce il testo scritto
    const inp = campo == null ? null : h('input', { type: 'text', value: campo, onkeydown: (e: KeyboardEvent) => { if (e.key === 'Enter') fine(inp!.value); } }) as HTMLInputElement;
    const d = h('dialog.dialogo-sfondo', { 'aria-labelledby': idT },
      h('div.dialogo', { role: 'document' },
        h('div.dialogo-titolo', { id: idT }, titolo),
        testo ? h('div.dialogo-testo', null, testo) : null, inp,
        scelte.map(s => s.sotto ? h('button.dialogo-voce' + (s.consigliata ? '.consigliata' : ''), { type: 'button', onclick: () => fine(s.valore) }, s.ic ? icona(s.ic) : null,
          h('span.voce-corpo', null, h('span.voce-titolo', null, s.testo), h('span.voce-sotto', null, s.sotto)))
          : h('button.btn' + (s.pericolo ? '.pericolo' : ''), { type: 'button', onclick: () => fine(inp ? inp.value : s.valore) }, s.testo)),
        h('button.btn.neutro', { type: 'button', onclick: () => fine(null) }, 'Annulla'),
      ),
    ) as HTMLDialogElement;
    const m = modale(d, () => fine(null), true);   // Esc = Annulla
    riposa(d);   // 24/12 (prima solo i rossi, Z-1): la finestra nasce sotto il dito, il secondo tocco consegnava l'esame o la chiudeva. Tastiera subito
    const tasti = d.querySelectorAll<HTMLButtonElement>('.dialogo button');
    (inp || tasti[scelte[0]?.pericolo ? tasti.length - 1 : 0]).focus();   // [A-7] se la prima scelta elimina, Invio parte da «Annulla»
  });
}

/** Avviso temporaneo in basso, sopra barra e timer (v0.58.5: in alto copriva Cerca/+ e Annulla/Salva dei fogli).
 *  Al massimo 2 visibili; lo stesso testo non si ripete (sostituisce il precedente). */
/** U-067 (R16): la regione degli avvisi esiste da subito (role=status), così il primo messaggio viene letto. */
function zonaAvvisi(): HTMLElement {
  const zona = document.getElementById('avvisi') || h('div', { id: 'avvisi', role: 'status', 'aria-live': 'polite' });
  if (zona.parentElement !== radice()) radice().appendChild(zona);
  return zona;
}
/** U-104: toglie subito un avviso ancora a schermo (per testo), quando ciò che chiedeva è stato fatto. */
function chiudiAvviso(testo: string): void {
  document.querySelectorAll<HTMLElement>('#avvisi .avviso').forEach(a => { if (a.dataset.testo === testo) a.remove(); });
  liberaPrincipali();
}
/** Scout D (19/12): un avviso non copre mai il pulsante principale. Se la zona degli avvisi cadrebbe su un `.btn` pieno visibile
 *  o su un controllo `data-libera` da usare subito (es. «Salva 3 domande e apri», «Avanti» del quiz: prima coperti 3,9 s e 7,9 s), sale sopra di lui; si ricontrolla allo scorrimento. */
function liberaPrincipali(): void {
  const zona = document.getElementById('avvisi'); if (!zona) return;
  if (!zona.children.length) { zona.style.transform = ''; spiaPagina?.disconnect(); spiaPagina = null; return; }
  // lo spostamento vero di adesso, anche a transizione in corso (21/12: si sommava quello finale e «Avanti» restava coperto)
  const su = -new DOMMatrixReadOnly(getComputedStyle(zona).transform).m42, r = zona.getBoundingClientRect(), basso = r.bottom + su, alto0 = r.top + su;
  // 24/12: «Accendi l'audio» nel quiz sta sotto la testata, dov'è l'icona: in fondo, a 360 px, copriva «Suggerimento» e «Spiegazione»
  const t = zona.querySelector(`[data-testo="${ACCENDI_AUDIO}"]`) && zona.closest('.visore:has(.qz-app)')?.querySelector('.visore-testa');
  if (t) { zona.style.transform = 'translateY(' + (t.getBoundingClientRect().bottom + 8 - alto0) + 'px)'; return; }
  let d = 0;
  for (let giro = 0; giro < 3; giro++) {
    const sopra = alto0 - d, sotto = basso - d;
    const b = [...document.querySelectorAll<HTMLElement>('.btn:not(.neutro):not(:disabled), [data-libera]')].map(e => e.getBoundingClientRect())
      .filter(x => x.height && x.bottom > sopra && x.top < sotto && x.right > r.left && x.left < r.right && x.top > 0 && x.top + x.height / 2 < innerHeight);   // a schermo = si può toccare al centro (21/12: con 0,3 px oltre il bordo non contava)
    if (!b.length) break;
    d = basso - Math.min(...b.map(x => x.top)) + 8;
  }
  d = Math.max(0, Math.min(d, alto0 - 56));
  zona.style.transform = d ? 'translateY(' + -d + 'px)' : '';
}
let liberaInCorso = 0;
/** Al più un ricalcolo per fotogramma: allo scorrimento e, solo mentre c'è un avviso, quando la pagina cambia (21/12: nel quiz «Avanti»
 *  viene disegnato qualche ms dopo «Risposta registrata» e restava sotto). */
const liberaPresto = () => { if (!liberaInCorso) liberaInCorso = requestAnimationFrame(() => { liberaInCorso = 0; liberaPrincipali(); }); };
let spiaPagina: MutationObserver | null = null;
if (typeof document !== 'undefined') document.addEventListener('scroll', () => { if (document.querySelector('#avvisi .avviso')) liberaPresto(); }, { capture: true, passive: true });
/** Scout D (19/12): una regola sola per quanto resta un avviso (prima ogni chiamata sceglieva da 2,5 a 20 s).
 *  Senza pulsanti: 3–6 s secondo la lunghezza del testo (~15 caratteri al secondo). Con un pulsante (Annulla, Apri…): 8 s.
 *  `durataMs <= 0` = fisso, finché non si tocca o chi l'ha aperto lo chiude. Il tocco lo chiude sempre. */
function durataAvviso(testo: string, conAzioni: boolean): number { return conAzioni ? 8000 : Math.min(6000, Math.max(3000, 1200 + testo.length * 65)); }
function avviso(testo: string, durataMs = 4000, alTocco?: () => void, azioni?: { testo: string; fn: () => void }[]): void {
  const zona = zonaAvvisi(); let qui: typeof ultimoTocco | undefined;
  // U-067: «· tocca per annullare/riprovare» diventa un vero pulsante (Tab, lettore di schermo); il tocco sull'avviso riprova o apre, ma non annulla (N157).
  // R16 allineamento (06/12): ogni avviso toccabile ha un pulsante; senza azioni proprie si chiama «Apri»
  if (alTocco && !azioni) {
    const m = / · tocca per (annullare|riprovare)$/.exec(testo);
    azioni = [{ testo: m ? (m[1] === 'annullare' ? 'Annulla' : 'Riprova') : 'Apri', fn: alTocco }];
    // N157 (2/1): chi disfa qualcosa lo fa solo dal pulsante. Il secondo tocco su «Vedi il risultato» cadeva sull'avviso appena nato e cancellava la simulazione
    // e neanche il pulsante, se nasce lì sotto: nel primo secondo non vale un tocco nello stesso punto. Tastiera e tocchi altrove valgono subito
    if (m) { testo = testo.slice(0, m.index); if (m[1] === 'annullare') { alTocco = undefined; qui = ultimoTocco; } }
  }
  for (const vecchio of Array.from(zona.children)) if ((vecchio as HTMLElement).dataset.testo === testo) vecchio.remove();
  // Scout 4 (20/12): un avviso alla volta (in Mese due impilati coprivano 2 settimane, 187 px). Il nuovo chiude i precedenti
  // a schermo da almeno 1,5 s (due nati insieme, es. «Dalla PWA…» + «Mandati alla PWA…», restano entrambi); uno con pulsanti
  // lo chiude solo un altro con pulsanti (U-067: un avviso informativo non fa perdere «Annulla»); i fissi restano
  const conAzioni = !!(azioni && azioni.length), ora = Date.now();
  for (const x of Array.from(zona.children) as HTMLElement[]) if (!x.classList.contains('fisso') && ora - Number(x.dataset.nato || 0) >= 1500 && (conAzioni || !x.querySelector('.avviso-azione'))) x.remove();
  // U-067: al massimo 2; si toglie prima un avviso semplice, poi uno con un pulsante, per ultimi quelli senza scadenza
  const altri = () => Array.from(zona.children).filter(x => !x.matches(PERSE));   // quello delle modifiche perse non conta fra i 2: a memoria piena gli altri lo toglievano prima che lo si leggesse
  const via = () => altri().find(x => !x.classList.contains('fisso') && !x.querySelector('.avviso-azione')) || altri().find(x => !x.classList.contains('fisso')) || altri()[0];
  while (altri().length >= 2) via().remove();
  const via1 = () => { el.remove(); liberaPrincipali(); };
  const el = h('div.avviso' + (durataMs > 0 ? '' : '.fisso'), { 'data-testo': testo, 'data-nato': String(ora), onclick: () => { via1(); if (alTocco) alTocco(); } }, testo);
  // v0.58.6 (U7): azioni esplicite (es. «Annulla», «Modifica») come pulsanti nel toast
  if (azioni && azioni.length) el.appendChild(h('span.avviso-azioni', null, azioni.map(a =>
    h('button.avviso-azione', { type: 'button', onclick: (e: MouseEvent) => { e.stopPropagation(); if (qui && e.detail && Date.now() - ora < 1e3 && Math.abs(e.clientX - qui.x) + Math.abs(e.clientY - qui.y) < 50) return; via1(); a.fn(); } }, a.testo))));
  zona.appendChild(el); liberaPrincipali();
  if (!spiaPagina) { spiaPagina = new MutationObserver(liberaPresto); spiaPagina.observe(document.body, { childList: true, subtree: true }); }
  // 14/12 effetti: l'avviso nasce sopra il punto appena toccato (il pulsante che l'ha chiesto), non dal centro
  if (Date.now() - ultimoTocco.t < 1000) { const b = el.getBoundingClientRect(); el.style.setProperty('--ox', Math.round(Math.max(0, Math.min(b.width, ultimoTocco.x - b.left))) + 'px'); }
  if (durataMs > 0) setTimeout(via1, durataAvviso(testo, !!(azioni && azioni.length)));
}
/** Avviso che resta finché `p` non è finita, se dura più di 2 secondi (25/12: «Esci e cancella» con una copia lenta sembrava ferma). */
const avvisoFinche = <T>(p: Promise<T>, testo: string): Promise<T> => {
  const t = setTimeout(avviso, 2e3, testo, 0);
  return p.finally(() => { clearTimeout(t); for (const x of Array.from(zonaAvvisi().children)) if ((x as HTMLElement).dataset.testo === testo) x.remove(); });
};
/** 23/12 (voce 43): dice `si` solo quando ciò che si è appena salvato è sul disco. Stato.salva non rifiuta a memoria piena (avvisa e ritenta), quindi chi lo
 *  aspetta non sa com'è andata. Disco che rifiuta, o muto da 4 s: «Non ancora salvato», che si corregge appena la scrittura riesce.
 *  `dove`: l'elemento (se intanto ci scrive qualcun altro non si tocca più) o una funzione. */
function seSalvato(dove: HTMLElement | ((t: string) => void), si: string): void {
  let mio = typeof dove === 'function' ? '' : dove.textContent;
  const di = (t: string) => { if (t === mio) return; if (typeof dove === 'function') dove(mio = t); else if (dove.textContent === mio) dove.textContent = mio = t; };
  if (mio === '' && typeof dove !== 'function') di('…');   // 24/12: un messaggio appena nato non resta vuoto mentre il disco scrive
  const no = () => di('Non ancora salvato'), tardi = setTimeout(no, 4000);
  const guarda = (): void => { clearTimeout(tardi); if (Stato.nonSalvati) { no(); setTimeout(guarda, 1000); } else di(si); };
  void Stato.scritto().then(guarda);
}
let ultimoTocco = { x: 0, y: 0, t: 0 };
if (typeof document !== 'undefined') document.addEventListener('pointerdown', e => { ultimoTocco = { x: e.clientX, y: e.clientY, t: Date.now() }; }, true);
/** 14/12 effetti: il movimento è permesso (né «riduci movimento» del sistema né Animazioni: no). */
const muovi = (): boolean => !matchMedia('(prefers-reduced-motion: reduce)').matches && document.documentElement.dataset.animazioni !== 'no';
/** Scheletro fermo al posto di un contenuto in arrivo; il lettore di schermo sente `testo`. Chi lo sostituisce usa `arrivato()`. */
const scheletro = (testo: string, righe = 3): HTMLElement => h('div', { role: 'status', 'aria-label': testo },
  ...Array.from({ length: righe }, (_, i) => h('span.scheletro' + (i === 0 ? '.titolo' : i === righe - 1 ? '.corto' : ''))));
/** Il contenuto arrivato dopo uno scheletro si dissolve dentro (240 ms, 4 px). */
function arrivato<T extends Element | null>(e: T): T { e?.classList.add('arrivato'); return e; }
/** 14/12 effetti: rullo delle cifre. `chiave` = cosa si conta; se dall'ultimo disegno il testo è cambiato, il vecchio esce e il nuovo entra dal verso del cambio. */
const rulli = new Map<string, string>();
/** Classi e valore uscente del rullo; null se il numero non è cambiato (o il movimento è spento). */
function cambioRullo(chiave: string, testo: string): { cls: string; via: string } | null {
  const prima = rulli.get(chiave); rulli.set(chiave, testo);
  return prima !== undefined && prima !== testo && muovi() ? { cls: 'cambia ' + ((parseFloat(testo) || 0) < (parseFloat(prima) || 0) ? 'scende' : 'sale'), via: prima } : null;
}
function rullo(chiave: string, testo: string): HTMLElement {
  const c = cambioRullo(chiave, testo), el = h('span.rullo', null, h('span', null, testo));
  if (c) { el.dataset.via = c.via; el.className += ' ' + c.cls; }
  return el;
}
/** Lo stesso rullo per chi disegna con stringhe HTML (il quiz); `testo` sono solo cifre e simboli, senza markup. */
function rulloHtml(chiave: string, testo: string): string {
  const c = cambioRullo(chiave, testo), e = (x: string) => x.replace(/[&<>"]/g, m => '&#' + m.charCodeAt(0) + ';');
  return '<span class="rullo' + (c ? ' ' + c.cls + '" data-via="' + e(c.via) : '') + '"><span>' + e(testo) + '</span></span>';
}
/** 14/12 allineamento 1: il segno della spunta è un tratto che si disegna (solo sulla spunta appena toccata, classe .appena). */
const SEGNO_SPUNTA = '<svg class="segno-spunta" viewBox="0 0 20 20" aria-hidden="true"><path pathLength="1" d="M4.5 10.5l3.5 3.5 7.5-8"/></svg>';
function segnoSpunta(): Element { const t = document.createElement('template'); t.innerHTML = SEGNO_SPUNTA; return t.content.firstElementChild!; }
/** Dopo un tocco su una spunta o una casella, la stessa (anche ridisegnata) riceve .appena per un solo giro di animazione. */
if (typeof document !== 'undefined') document.addEventListener('click', e => {
  const t = (e.target as Element).closest?.('.spunta, input[type=checkbox]'); if (!t || !muovi()) return;
  // riconosciuta dalla posizione fra le spunte (dito o tastiera), perché il ridisegno la sostituisce
  const tutte = () => Array.from(document.querySelectorAll<HTMLElement>('.spunta, input[type=checkbox]')), i = tutte().indexOf(t as HTMLElement);
  let n = 0; const cerca = () => {
    const el = tutte()[i];
    if (el && el.matches('.spunta.on, input:checked')) { el.classList.add('appena'); el.addEventListener('animationend', () => el.classList.remove('appena'), { once: true }); }
    else if (++n < 5) setTimeout(cerca, 40);
  };
  requestAnimationFrame(cerca);
}, true);   // in cattura: la posizione si legge prima che il clic ridisegni la pagina
/**
 * 18/12 (144) pill glide: nei `.segmenti` l'evidenza parte dalla voce di prima e scivola sulla nuova (dice da dove vieni e dove sei).
 * Un aiuto solo per tutti i gruppi. Il clic di solito ridisegna la pagina: il gruppo nuovo si riconosce dalle stesse voci (il più
 * vicino a dove stava) e si aspetta con un MutationObserver, che risponde prima del disegno (niente lampo della voce nuova).
 * Solo transform, durata e curva dai token; con «riduci movimento» o Animazioni: Ridotte la voce cambia e basta.
 */
if (typeof document !== 'undefined') (() => {
  type Rett = { x: number; y: number; w: number };   // rispetto al bordo del gruppo: se il gruppo si sposta (un foglio che cresce) la pillola non attraversa lo schermo
  const voci = (g: Element) => Array.from(g.querySelectorAll('button'), x => x.textContent).join('|');
  const gruppo = (firma: string, y: number) => Array.from(document.querySelectorAll('.segmenti')).filter(x => voci(x) === firma)
    .sort((a, b) => Math.abs(a.getBoundingClientRect().top - y) - Math.abs(b.getBoundingClientRect().top - y))[0];
  const tok = (n: string) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  /** Aspetta il gruppo (lo stesso o il suo sostituto) con una voce attiva che soddisfa `ok`, al massimo `ms`. */
  function attendi(vecchio: Element, firma: string, y: number, ok: (a: Element) => boolean, fai: (g: Element, a: Element) => void, ms: number): void {
    const prova = (): boolean => {
      const g = vecchio.isConnected ? vecchio : gruppo(firma, y), a = g?.querySelector('button.attivo');
      if (g && a && ok(a)) { fine(); fai(g, a); return true; }
      return false;
    };
    const mo = new MutationObserver(prova), t = setTimeout(fine, ms);
    function fine(): void { mo.disconnect(); clearTimeout(t); }
    if (!prova()) mo.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] });   // il gruppo può esserci già
  }
  function scivola(g: Element, a: Element, da: Rett, ms: number, firma: string, y: number): void {
    const rs = a.getBoundingClientRect(), rg = g.getBoundingClientRect(), r = { left: rs.left - rg.left, top: rs.top - rg.top, width: rs.width }, s0 = da.w / (r.width || 1), testo = a.textContent;
    if (!r.width || (Math.abs(r.left - da.x) < 1 && Math.abs(r.top - da.y) < 1 && Math.abs(r.width - da.w) < 1)) return;
    g.classList.add('scivola');
    const p = h('span.seg-pill', { 'aria-hidden': 'true' });
    p.style.cssText = `left:${r.left - g.clientLeft + g.scrollLeft}px;top:${r.top - g.clientTop + g.scrollTop}px;width:${r.width}px;height:${rs.height}px`;
    g.prepend(p);
    const an = p.animate([{ transform: `translate(${da.x - r.left}px, ${da.y - r.top}px) scaleX(${s0})` }, { transform: 'none' }], { duration: ms, easing: tok('--curva') || 'ease-out' });
    // un secondo ridisegno a metà scivolo (es. un pezzo dell'app arrivato dopo) sostituisce il gruppo: lo scivolo riprende da dove era
    const mo = new MutationObserver(() => {
      if (g.isConnected) return;
      mo.disconnect();
      const k = an.effect?.getComputedTiming().progress ?? 0, resto = ms - Number(an.currentTime || 0);
      const qui = { x: r.left + (da.x - r.left) * (1 - k), y: r.top + (da.y - r.top) * (1 - k), w: r.width * (s0 + (1 - s0) * k) };
      an.cancel();
      if (resto > 40) attendi(g, firma, y, b => b.textContent === testo, (n, b) => scivola(n, b, qui, resto, firma, y), resto);
    });
    mo.observe(document.body, { childList: true, subtree: true });
    const via = () => { mo.disconnect(); p.remove(); if (!g.querySelector('.seg-pill')) g.classList.remove('scivola'); };
    an.finished.then(via, via);
  }
  document.addEventListener('click', e => {
    const b = (e.target as Element).closest?.('.segmenti button'), s = b?.closest('.segmenti'), da = s?.querySelector('button.attivo');
    if (!s || !da || da === b || !muovi()) return;
    const firma = voci(s), prima = da.textContent, r0 = da.getBoundingClientRect(), rs = s.getBoundingClientRect(), y = rs.top;
    attendi(s, firma, y, a => a.textContent !== prima, (g, a) => scivola(g, a, { x: r0.left - rs.left, y: r0.top - rs.top, w: r0.width }, parseFloat(tok('--mv-medio')) || 280, firma, y), 600);
  }, true);   // in cattura: la voce di prima si misura prima che il clic ridisegni la pagina
})();
/** «Conta e salta» del premio: il numero sale da 1 ad `a` in 280 ms; `el` ha già il testo finale, che resta. */
function conta(el: HTMLElement, a: number, testo: (n: number) => string): void {
  if (a < 2 || !muovi()) return;   // il testo finale c'è già
  const t0 = performance.now(), passo = (t: number) => { const f = Math.min(1, (t - t0) / 280); el.textContent = testo(Math.max(1, Math.round(a * (1 - (1 - f) ** 3)))); if (f < 1) requestAnimationFrame(passo); };
  requestAnimationFrame(passo);
}
/** 14/12 effetti: coriandoli sobri (10 pezzi, 0,7 s, colori dei token), solo per traguardi veri: mai per una risposta. */
function coriandoli(): void {
  if (!muovi()) return;
  const cs = getComputedStyle(document.documentElement), col = ['--accento', '--evid-segno', '--ok', '--serie'].map(v => cs.getPropertyValue(v).trim() || '#888');
  const cv = h('canvas.festa', { 'aria-hidden': 'true' }) as HTMLCanvasElement; radice().appendChild(cv);
  cv.width = innerWidth; cv.height = innerHeight; const g = cv.getContext('2d'); if (!g) { cv.remove(); return; }
  const p = Array.from({ length: 10 }, (_, i) => ({ x: innerWidth / 2, y: innerHeight / 3, vx: (i - 4.5) * 1.1, vy: -6 - (i % 3), c: col[i % col.length], a: i }));
  const t0 = performance.now(), passo = (t: number) => {
    const f = (t - t0) / 700; g.clearRect(0, 0, cv.width, cv.height); g.globalAlpha = Math.max(0, 1 - f * f);
    for (const q of p) { q.x += q.vx; q.y += q.vy; q.vy += .35; q.a += .15; g.save(); g.translate(q.x, q.y); g.rotate(q.a); g.fillStyle = q.c; g.fillRect(-4, -2.5, 8, 5); g.restore(); }
    if (f < 1) requestAnimationFrame(passo); else cv.remove();
  };
  requestAnimationFrame(passo);
}

/** U-011 (spedizione 05/12): elimina dei record (lapidi) e offre «Annulla» per 10 s, che li rimette com'erano (contenuto e memorie). */
function eliminaConAnnulla(ids: string[], testo: string, dopoRipristino?: () => void): void {
  const copie = ids.map(id => Stato.prendi(id)).filter(Boolean).map(r => JSON.parse(JSON.stringify(r)) as Rec);
  if (!copie.length) return;
  Stato.atomico(() => { for (const c of copie) Stato.elimina(c.id); }).catch(e => console.warn('elimina', e));
  avviso(testo, 10000, undefined, [{ testo: 'Annulla', fn: () => {
    void Stato.atomico(() => { for (const c of copie) if (!Stato.prendi(c.id)) { delete c.deleted; Stato.salva(c, true); } }).then(() => { if (dopoRipristino) dopoRipristino(); avviso('Ripristinato.'); });
  } }]);
}

/** Riga di modulo con etichetta. */
function riga(etichetta: string, ...campo: Figlio[]): HTMLElement {
  const r = h('label.riga', null, h('span.riga-eti', null, etichetta), h('span.riga-campo', null, campo));
  // U-106: la <label> dà il nome solo al primo campo che contiene; gli altri («Inizio» data + ora) lo prendono dall'etichetta
  r.querySelectorAll('input:not([type=hidden]), select, textarea').forEach((c, n) => { if (n && !c.hasAttribute('aria-label')) c.setAttribute('aria-label', etichetta + ({ time: ' (ora)', date: ' (data)' }[(c as HTMLInputElement).type] || ' (' + (n + 1) + ')')); });
  return r;
}
function selettore(opzioni: [string, string][], valore: string, onchange?: (this: HTMLSelectElement, e: Event) => void): HTMLSelectElement {
  const s = h('select', { onchange }) as HTMLSelectElement;
  for (const [v, t] of opzioni) s.appendChild(h('option', { value: v }, t));
  s.value = valore;
  return s;
}

/** Campo ricorrenza completo (frequenza, intervallo, giorni, fine). */
function campoRicorrenza(iniziale: Ricorrenza | undefined, giornoBase: () => Date): { el: HTMLElement; valore: () => Ricorrenza | undefined } {
  const rr: Ricorrenza | null = iniziale ? JSON.parse(JSON.stringify(iniziale)) : null;
  const freq = selettore([['', 'Mai'], ['D', 'Ogni giorno'], ['W', 'Ogni settimana'], ['M', 'Ogni mese'], ['Y', 'Ogni anno']], rr ? rr.freq : '', () => aggiorna());
  const interv = h('input', { type: 'number', min: '1', max: '99', value: String(rr ? rr.interval || 1 : 1), inputMode: 'numeric' }) as HTMLInputElement;
  const giorni = new Set<number>(rr && rr.byday ? rr.byday : []);
  const fineTipo = selettore([['', 'Mai'], ['data', 'Fino al'], ['num', 'Dopo N volte']], rr ? (rr.until ? 'data' : rr.count ? 'num' : '') : '', () => aggiorna());
  const fineData = h('input', { type: 'date', value: rr && rr.until ? rr.until : '' }) as HTMLInputElement;
  const fineNum = h('input', { type: 'number', min: '1', max: '999', value: String(rr && rr.count ? rr.count : 10), inputMode: 'numeric' }) as HTMLInputElement;
  const dettagli = h('div.rip-dettagli');
  const el = h('div', null, riga('Ripeti', freq), dettagli);

  function aggiorna(): void {
    svuota(dettagli);
    if (!freq.value) return;
    const unita = { D: 'giorni', W: 'settimane', M: 'mesi', Y: 'anni' }[freq.value as 'D'];
    dettagli.appendChild(riga('Ogni', interv, h('span.dopo', null, unita)));
    if (freq.value === 'W') {
      if (!giorni.size) giorni.add((giornoBase().getDay() + 6) % 7);
      dettagli.appendChild(h('div.giorni-sett', null, GIORNI_BREVI.map((n, i) => {
        const b = h('button.chip' + (giorni.has(i) ? '.attivo' : ''), { type: 'button', onclick: () => {
          if (giorni.has(i)) { if (giorni.size > 1) giorni.delete(i); } else giorni.add(i);
          b.classList.toggle('attivo', giorni.has(i));
        } }, n);
        return b;
      })));
    }
    dettagli.appendChild(riga('Termina', fineTipo, fineTipo.value === 'data' ? fineData : fineTipo.value === 'num' ? fineNum : null));
  }
  aggiorna();

  return {
    el,
    valore() {
      if (!freq.value) return undefined;
      const out: Ricorrenza = { freq: freq.value as Ricorrenza['freq'], interval: Math.max(1, parseInt(interv.value, 10) || 1) };
      if (out.freq === 'W' && giorni.size) out.byday = Array.from(giorni).sort((a, b) => a - b);
      if (fineTipo.value === 'data' && fineData.value) out.until = fineData.value;
      if (fineTipo.value === 'num') out.count = Math.max(1, parseInt(fineNum.value, 10) || 1);
      return out;
    },
  };
}

function selettoreCategoria(valore?: string): HTMLSelectElement {
  return selettore([['', 'Nessuna'] as [string, string]].concat(categorie().map(c => [c.id, c.nome] as [string, string])), valore || '');
}

/** U-023 (R2, 06/12): menu da tastiera, uguale per tendina e tocco lungo: fuoco sulla prima voce, frecce su e giù
 *  (in giro), Home/End, Esc che chiude e riporta il fuoco al pulsante, Tab che chiude e prosegue dal pulsante. */
function tastiMenu(menu: HTMLElement, chiudi: (fuoco?: boolean) => void): void {
  const voci = () => Array.from(menu.querySelectorAll<HTMLElement>('[role=menuitem]'));
  menu.addEventListener('keydown', e => {
    const v = voci(), i = v.indexOf(document.activeElement as HTMLElement), n = v.length;
    const j = e.key === 'ArrowDown' ? (i + 1) % n : e.key === 'ArrowUp' ? (i - 1 + n) % n : e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : -1;
    if (e.key === 'Escape') { e.preventDefault(); chiudi(true); }
    else if (e.key === 'Tab') chiudi(true);
    else if (j >= 0 && n) { e.preventDefault(); v[j].focus(); }
  });
  voci()[0]?.focus({ preventScroll: true });
}

/** 23/12: scelta unica da tastiera (role=radiogroup). Un solo punto di Tab, sulla scelta in uso; frecce in giro, Home/End. Spostarsi non sceglie
 *  (il foglio dell'accento si chiude scegliendo): sceglie Spazio o Invio. Rende la funzione che riporta il Tab sulla scelta in uso. */
function frecce(gruppo: HTMLElement): () => void {
  const voci = () => Array.from(gruppo.querySelectorAll<HTMLElement>('[role=radio]'));
  const punta = (x?: HTMLElement) => voci().forEach(v => { v.tabIndex = v === x ? 0 : -1; });
  const inUso = () => punta(voci().find(v => v.getAttribute('aria-checked') === 'true') || voci()[0]);
  gruppo.addEventListener('keydown', e => {
    const v = voci(), i = v.indexOf(e.target as HTMLElement), n = v.length; if (i < 0) return;
    const j = /^Arrow(Right|Down)$/.test(e.key) ? (i + 1) % n : /^Arrow(Left|Up)$/.test(e.key) ? (i - 1 + n) % n : e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : -1;
    if (j >= 0) { e.preventDefault(); e.stopPropagation(); punta(v[j]); v[j].focus(); }
  });
  gruppo.addEventListener('focusout', e => { if (!gruppo.contains(e.relatedTarget as Node)) inUso(); });
  inUso(); return inUso;
}

/** P1-9 (audit 17/12, 19/12): lista lunga a blocchi. Si costruiscono le prime `passo` voci in ordine, anche attraverso i gruppi;
 *  un gruppo nasce quando arriva la sua prima voce. «Mostra altri» aggiunge il blocco sul posto (niente ridisegno) e porta il fuoco
 *  sulla prima voce nuova. Quante voci sono aperte resta per `nome` finché la firma (filtro, ricerca, vista) non cambia e non si
 *  rientra nella scheda (come l'Agenda). `sezione()` dà [sezione, contenitore delle voci]. Opzioni: `passo` (blocco, 50), `primo`
 *  (primo blocco, = passo), `femm` («Mostra altre» per domande e carte). Allineamento 19/12: anche Errori, mazzo aperto e Cerca. */
type GruppoBlocchi<T> = { voci: T[]; sezione: () => [HTMLElement, HTMLElement] };
const BLOCCHI = new Map<string, [string, number]>();
function aBlocchi<T>(nome: string, firma: string, gruppi: GruppoBlocchi<T>[], voce: (x: T) => HTMLElement, o: { passo?: number; primo?: number; femm?: boolean } = {}): HTMLElement[] {
  const passo = o.passo || 50;
  const piatte: [number, T][] = []; gruppi.forEach((g, i) => { for (const x of g.voci) piatte.push([i, x]); });
  const rientro = (document.querySelector('main') as HTMLElement | null)?.dataset.scheda !== UI.scheda, prima = BLOCCHI.get(nome);
  const out: HTMLElement[] = [], dentro = new Map<number, HTMLElement>();
  let fatte = 0;
  const altro = h('button.btn.neutro.blocchi-altro', { type: 'button', onclick: () => { const el = mostra(passo); BLOCCHI.set(nome, [firma, fatte]); if (el) { if (!el.matches('button, a, input')) el.tabIndex = -1; el.focus(); } } });
  function mostra(n: number): HTMLElement | undefined {
    let primo: HTMLElement | undefined;
    for (const fine = Math.min(piatte.length, fatte + n); fatte < fine; fatte++) {
      const [i, x] = piatte[fatte]; let c = dentro.get(i);
      if (!c) { const [s, d] = gruppi[i].sezione(); dentro.set(i, c = d); if (altro.isConnected) altro.before(s); else out.push(s); }
      const el = voce(x); c.append(el); primo ??= el;
    }
    const resto = piatte.length - fatte;
    if (resto) altro.textContent = (o.femm ? 'Mostra altre ' : 'Mostra altri ') + Math.min(passo, resto) + ' di ' + resto; else altro.remove();
    return primo;
  }
  const primo = o.primo || passo;
  mostra(!rientro && prima && prima[0] === firma ? Math.max(primo, prima[1]) : primo);
  BLOCCHI.set(nome, [firma, fatte]);
  if (fatte < piatte.length) out.push(altro);
  return out;
}

/** v0.41 STANDARD «menu a tendina»: un pulsante che apre un piccolo menu accanto a sé.
 *  Regola d'interfaccia: in ogni barra restano in vista le 3-5 azioni frequenti; le rare vanno qui.
 *  Si chiude toccando fuori, con Esc o scegliendo una voce. */
type VoceTendina = { testo: string; azione: () => void; attiva?: boolean; pericolo?: boolean; gruppo?: string } | null;
function tendina(icona: string, voci: () => VoceTendina[], titolo = 'Altro'): HTMLElement {
  const b = h('button.tendina-btn', { type: 'button', title: titolo, 'aria-label': titolo, 'aria-haspopup': 'menu', 'aria-expanded': 'false' }, icona);
  b.addEventListener('click', e => {
    e.stopPropagation();
    if (document.querySelector('.tendina-menu')) { (document.querySelector('.tendina-menu') as any)._chiudi(); return; }
    const r = b.getBoundingClientRect();
    // 11/12 (appunti): `gruppo` = titolo grigio sopra voci consecutive (role=group); una voce pericolosa in fondo sta sotto una linea
    const menu = h('div.tendina-menu', { role: 'menu' }); let box: HTMLElement = menu, g = '';
    for (const v of voci()) {
      if (!v) continue;
      if ((v.gruppo || '') !== g) { g = v.gruppo || ''; box = g ? h('div', { role: 'group', 'aria-label': g }, h('div.tendina-gruppo', { 'aria-hidden': 'true' }, g)) : menu; if (g) menu.append(box); }
      if (v.pericolo && menu.childElementCount) (box = menu).append(h('div.tendina-sep', { role: 'separator' }));
      box.append(h('button' + (v.attiva ? '.attiva' : '') + (v.pericolo ? '.pericolo' : ''), { role: 'menuitem', type: 'button', onclick: (ev: Event) => { ev.stopPropagation(); chiudi(); v.azione(); } }, v.testo));
    }
    radice().appendChild(menu);
    const mw = menu.offsetWidth, mh = menu.offsetHeight, W = innerWidth, H = innerHeight;
    menu.style.left = Math.max(8, Math.min(W - mw - 8, r.right - mw)) + 'px';
    menu.style.top = (r.bottom + mh + 8 < H ? r.bottom + 6 : Math.max(8, r.top - mh - 6)) + 'px';
    // 14/12 effetti: il menu nasce dal suo pulsante (origine della scala sul centro del pulsante, sopra o sotto)
    menu.style.setProperty('--ox', Math.round(r.left + r.width / 2 - parseFloat(menu.style.left)) + 'px'); menu.style.setProperty('--oy', parseFloat(menu.style.top) >= r.bottom ? '0' : '100%');
    b.setAttribute('aria-expanded', 'true');
    const fuori = (ev: Event) => { if (!menu.contains(ev.target as Node)) chiudi(); };
    const tasto = (ev: KeyboardEvent) => { if (ev.key === 'Escape' && !ev.defaultPrevented) { ev.preventDefault(); chiudi(true); } };
    function chiudi(fuoco?: boolean): void {
      menu.remove(); b.setAttribute('aria-expanded', 'false'); document.removeEventListener('pointerdown', fuori, true); document.removeEventListener('keydown', tasto);
      if (fuoco) gemello(b)?.focus({ preventScroll: true });
    }
    (menu as any)._chiudi = chiudi;
    document.addEventListener('keydown', tasto);   // subito: un Esc premuto appena dopo l'apertura non va perso
    document.addEventListener('pointerdown', fuori, true);   // v0.80.2: subito (prima con setTimeout 0: sotto carico un tocco fuori arrivava prima); il pointerdown che apre viene prima del click, non si cattura
    tastiMenu(menu, chiudi);
  });
  return b;
}
