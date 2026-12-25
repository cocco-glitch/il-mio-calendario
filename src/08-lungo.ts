// ============================================================
// 08-lungo.ts — v0.35: "tieni premuto" (come il tocco prolungato di iOS).
// Un pulsante tenuto premuto ~0,45 s si "solleva" e apre un menu di
// scorciatoie collegate a quello che rappresenta. Il tocco normale resta
// invariato. Le voci sono costruite al momento, così sono sempre attuali.
// ============================================================

type VoceLungo = { t: string; ic?: string; f: () => void; sotto?: string; pericolo?: boolean };

let lungoAppena = -1e9;   // per ignorare il "click" che segue un tocco prolungato
// [A-8] doppio tocco: il secondo, nello stesso punto entro 500 ms (ora del tocco, non del codice: vale anche se il telefono è lento), non vale se la finestra del primo si è chiusa e sotto c'era già un altro pulsante (non se il primo ne ha aperta una nuova)
// («Salva» → «+»). Due «Chiudi» di fila su due finestre valgono. Tastiera e clic da programma (detail 0) passano.
let toccato: { t: number; x: number; y: number; n?: string | null; d?: Element | null; c?: Element[] } = { t: -1e9, x: 0, y: 0 };
document.addEventListener('click', e => {
  const t = e.timeStamp, p = toccato, el = e.target as Element, q = el.closest?.('button'), n = q && q.textContent + '|' + q.getAttribute('aria-label'), d = el.closest?.('dialog');
  if (performance.now() - lungoAppena < 500 || e.detail && p.d?.isConnected === false && n !== p.n && (!d || p.c!.includes(d)) && t - p.t < 500 && Math.hypot(e.clientX - p.x, e.clientY - p.y) < 24) { e.preventDefault(); e.stopPropagation(); }
  else toccato = { t, x: e.clientX, y: e.clientY, n, d, c: d ? [...document.querySelectorAll('dialog')] : [] };
}, true);
for (const x of ['input', 'keydown']) document.addEventListener(x, () => { toccato.t = -1e9; }, true);   // chi scrive fra i due tocchi non sta toccando due volte

/** Quanto è ingrandito `e` da «Dimensione testo»: i pixel del dito vanno divisi per questo prima di spostarlo (T-2, 23/12). Da misurare senza transform. */
const zoomDi = (e: HTMLElement): number => e.getBoundingClientRect().width / e.offsetWidth || 1;

/** [A-3] Il pulsante che resta lì ma cambia significato non si tocca per 400 ms (un doppio tocco sta sotto i 350; chi va avanti in fretta non perde passi). Il fuoco e la tastiera restano. */
function riposa(b: HTMLElement): void { b.style.pointerEvents = 'none'; setTimeout(() => b.style.pointerEvents = '', 400); }

/** I3 (23/12): domanda o concetto nuovo. Il contenuto entra in 150 ms, i pulsanti stanno fermi; il secondo tocco di un doppio tocco cade nel vuoto, non su una risposta mai letta. */
function entra(radice: HTMLElement, parti: Iterable<Element>): void {
  riposa(radice); if (!muovi()) return;
  for (const e of parti) e.animate([{ opacity: 0, transform: 'translateY(4px)' }, { opacity: 1, transform: 'none' }], { duration: 150, easing: 'ease-out' });
}

/** Dito fermo 450 ms, poi `f`; rende la funzione che annulla. 24/12: con la pagina occupata il timer scatta in ritardo, prima del rilascio già avvenuto, e un tocco
 *  breve valeva come prolungato: se è in ritardo si dà al rilascio il tempo di arrivare. Vale per i menu e per il trascinamento (07-trascina.ts). */
function premuto(f: () => void): () => void {
  let t = 0; const fra = (ms: number) => { const a = performance.now() + ms; t = window.setTimeout(() => performance.now() - a > 80 ? fra(60) : f(), ms); };
  fra(450); return () => clearTimeout(t);
}

function lungo<T extends HTMLElement>(el: T, voci: () => (VoceLungo | null)[], titolo?: string): T {
  let via: (() => void) | null = null, x0 = 0, y0 = 0;
  // 24/12: il rilascio si ascolta sul documento finché il conto è vivo. Se la schermata si ridisegna a metà tocco va al pulsante nuovo: il vecchio non lo sentiva e il menu
  // si apriva da solo dopo un tocco breve. Con il dito ancora giù il menu si apre lo stesso, vicino al pulsante nuovo (gemello)
  const ascolta = (f: 'addEventListener' | 'removeEventListener') => { for (const n of ['pointerup', 'pointercancel']) document[f](n, annulla, true); document[f]('pointermove', muove as EventListener, true); };
  const annulla = () => { ascolta('removeEventListener'); via?.(); via = null; el.classList.remove('premendo'); };
  const muove = (e: PointerEvent) => { if (Math.hypot(e.clientX - x0, e.clientY - y0) > 10) annulla(); };
  el.addEventListener('pointerdown', e => {
    if (e.button > 0) return;
    x0 = e.clientX; y0 = e.clientY; annulla(); ascolta('addEventListener');
    el.classList.add('premendo');
    via = premuto(() => {
      annulla();
      lungoAppena = performance.now();
      apriMenuLungo(el, voci().filter(Boolean) as VoceLungo[], titolo);
    });
  });
  el.addEventListener('pointerleave', () => { if (el.isConnected) annulla(); });
  const tasto = (e: Event) => { e.preventDefault(); if (!via && performance.now() - lungoAppena > 600) { lungoAppena = performance.now(); apriMenuLungo(el, voci().filter(Boolean) as VoceLungo[], titolo); } };
  el.addEventListener('contextmenu', tasto);
  // 06/12: Maiusc+F10 e tasto Menu anche dove il browser non li trasforma in contextmenu (WebKit/Safari)
  el.addEventListener('keydown', e => { if (e.key === 'ContextMenu' || e.shiftKey && e.key === 'F10') tasto(e); });
  el.classList.add('ha-lungo');
  return el;
}

function apriMenuLungo(da: HTMLElement, voci: VoceLungo[], titolo?: string): void {
  if (!voci.length) return;
  document.querySelectorAll('.lungo-sfondo').forEach(x => x.remove());
  Tocco.clic(1.2);
  const r = (da.isConnected ? da : gemello(da) || da).getBoundingClientRect();   // 06/12: ridisegno a dito premuto → posizione dal pulsante nuovo
  const chiudi = (fuoco?: boolean) => { document.removeEventListener('keydown', esc); sfondo.classList.add('esce'); setTimeout(() => sfondo.remove(), 160); if (fuoco) gemello(da)?.focus({ preventScroll: true }); };
  const menu = h('div.lungo-menu', { role: 'menu' },
    titolo ? h('div.lungo-tit', null, titolo) : null,
    voci.map((v, i) => h('button.lungo-voce' + (v.pericolo ? '.pericolo' : ''), { role: 'menuitem', style: { animationDelay: (i * 22) + 'ms' }, onclick: () => { chiudi(); setTimeout(v.f, 60); } },
      h('span.voce-corpo', null, h('span.lungo-t', null, v.t), v.sotto ? h('span.lungo-s', null, v.sotto) : null),
      v.ic ? icona(v.ic, 18) : null)));
  const sfondo = h('div.lungo-sfondo', { onclick: (e: Event) => { if (e.target === sfondo) chiudi(); } }, menu);
  radice().appendChild(sfondo);
  // posizione: vicino al pulsante, dentro lo schermo
  const mw = Math.min(280, innerWidth - 24), mh = menu.offsetHeight;
  const sotto = r.bottom + 8 + mh < innerHeight - 12;
  menu.style.width = mw + 'px';
  menu.style.left = Math.max(12, Math.min(innerWidth - mw - 12, r.left + r.width / 2 - mw / 2)) + 'px';
  menu.style.top = (sotto ? r.bottom + 8 : Math.max(12, r.top - mh - 8)) + 'px';
  menu.style.transformOrigin = (r.left + r.width / 2 - parseFloat(menu.style.left)) + 'px ' + (sotto ? '0' : '100%');
  function esc(e: KeyboardEvent): void { if (!sfondo.isConnected) document.removeEventListener('keydown', esc);   // 24/12: tolto da un altro menu o da un ridisegno: non si mangia l'Esc
    else if (e.key === 'Escape' && !e.defaultPrevented) { e.preventDefault(); chiudi(true); } }
  document.addEventListener('keydown', esc);
  tastiMenu(menu, chiudi);   // U-023/U-141 (R2): fuoco sulla prima voce, frecce, Home/End; Esc dentro un foglio chiude solo il menu
}

/** 17/12 (blocco A): la mappa che lo studente costruisce per un'unità del piano AI. 22/12: legata con `unita` (piano compreso: U1, U2… ci sono in ogni
 *  piano). Quelle salvate prima hanno solo `fonte.capitolo = 'u:' + uid`, o il titolo se il libro non era in Biblioteca: si ritrovano se l'unità possibile
 *  è una sola, se no nessuna; non si riscrivono. `o` = le opzioni per crearla, se non c'è ancora. */
function mappaUnita(p: PkPiano, v: VocePianoAI): { m?: MappaRec; o: OpzMappa } {
  const tit = ((p as PkPianoAI).unita || []).find(u => u.uid === v.uid)?.titolo || v.t, f = v.sorgenteRef, cap = 'u:' + v.uid,
    k = unitaVoce(v.k), l = fonteUnita(p, f)?.l;   // 17/12: stesso PDF anche con un altro id, o dal libro del piano se è nato dall'indice
  const prima = (x: MappaRec): boolean => {   // senza legame, o di un piano eliminato
    if (!x.fonte) return x.titolo === tit && unitaColTitolo(tit) <= 1;
    if (x.fonte.capitolo !== cap) return false;
    const un = (q: PkPiano) => ((q as PkPianoAI).unita || []).find(u => u.uid === v.uid), c = Studio.pkPiani().filter(q => { const u = un(q), y = u && fonteUnita(q, u)?.l; return !!u && (!y || y.id === x.fonte!.libro); });
    const n = c.filter(q => un(q)!.titolo === x.titolo), s = n.length ? n : c;
    return s.length === 1 && s[0].id === p.id;
  };
  const m = Stato.tutti<MappaRec>('mappa').filter(x => !x.deleted && (x.unita && pianoVivo(x.unita) ? x.unita === k : prima(x))).sort((a, b) => b.updatedAt - a.updatedAt)[0];
  return { m, o: { titolo: tit, ...(k ? { unita: k } : {}), ...(l ? { libro: l.id, capitolo: cap } : {}) } };
}

// ---------- I menu collegati ----------
const MenuLungo = {
  sezione(s: Scheda): VoceLungo[] {
    const vs = (v: typeof UI.studioVista) => () => vaiStudio(v);
    switch (s) {
      case 'oggi': return [
        { t: 'Studia ora', ic: 'play', f: () => apriStudiaOra() },
        { t: 'Nuovo evento o promemoria', ic: 'piu', f: () => apriNuovo() },
        { t: 'Chiudi la giornata', ic: 'luna', f: () => apriChiusura() },
      ];
      case 'cal': return (['giorno', 'settimana', 'mese', 'agenda'] as VistaCal[]).map(v => ({ t: maiuscola(v), ic: 'cal', f: () => vai('cal', v) }))   // U-141 (R2): resta sul giorno che si stava guardando
        .concat([{ t: 'Nuovo evento', ic: 'piu', f: () => apriNuovo() }]);
      case 'studio': if (studioNuovo()) return [
        { t: 'Studia ora', ic: 'play', f: () => apriStudiaOra() }, { t: 'Piano', ic: 'cal', f: vs('piano') },
        { t: 'Flashcard', sotto: 'Materiali', ic: 'carte', f: vs('carte') }, { t: 'Appunti e mappe', sotto: 'Materiali', ic: 'appunti', f: () => vai('appunti') },
        { t: 'Crea', ic: 'piu', f: () => apriCrea() }, { t: 'Preparazione e syllabus', ic: 'libri', f: () => apriPreparazione() },
      ];
      return [
        // 19/12 (Studio a 3 viste): le 3 viste, poi le sezioni più cercate dentro di esse e la Preparazione (ex Syllabus)
        { t: 'Flashcard', sotto: 'Ripassa', ic: 'carte', f: vs('carte') }, { t: 'Da rifare', sotto: 'Ripassa', ic: 'avvertenza', f: vs('errori') },
        { t: 'Piano', ic: 'cal', f: vs('piano') }, { t: 'Preparazione e syllabus', ic: 'libri', f: () => apriPreparazione() },
        { t: 'Progressi', ic: 'grafico', f: vs('statistiche') }, { t: 'Esami e simulazioni', sotto: 'Progressi', ic: 'bersaglio', f: vs('esami') },
      ];
      case 'progressi': return ([['ora', 'A che punto sei', 'grafico'], ['memoria', 'Memoria e tempo', 'cervello'], ['esami', 'Esami e simulazioni', 'bersaglio']] as [typeof UI.progVista, string, string][])
        .map(([v, t, ic]) => ({ t, ic, f: () => { UI.progVista = v; vai('progressi'); } } as VoceLungo)).concat([{ t: 'Da rifare', ic: 'avvertenza', f: vs('errori') }, { t: 'Preparazione e syllabus', ic: 'libri', f: () => apriPreparazione() }]);
      case 'biblioteca': return ([['tutti', 'Cartelle'], ['libri', 'Tutti i libri'], ['recenti', 'Recenti'], ['preferiti', 'Preferiti'], ['cestino', 'Cestino']] as [string, string][])
        .map(([v, t]) => ({ t, ic: v === 'cestino' ? 'cestino' : 'libri', f: () => { UI.bibVista = v; vai('biblioteca'); } }));   // U-141 (R2)
      case 'appunti': {
        const ult = Appunti.tutti().slice().sort((a: any, b: any) => (b.updatedAt || 0) - (a.updatedAt || 0)).slice(0, 3);
        return [{ t: 'Nuovo appunto', ic: 'piu', f: () => { vai('appunti'); apriAppunto(); } } as VoceLungo,
          { t: 'Nuova mappa', sotto: 'Mappa concettuale', ic: 'mappa', f: () => { vai('appunti'); apriMappa(); } }]   // 14/12 mappe: scorciatoia stabile (utente, blocco 2); anche nella lista e nel + in basso
          .concat(ult.map((a: any) => ({ t: a.titolo || '(senza titolo)', sotto: 'Ultimo modificato', ic: 'documento', f: () => { vai('appunti'); apriAppunto(a); } })));
      }
      case 'altro': return [
        { t: 'Promemoria', ic: 'task', f: () => vai('task') },
        { t: 'Aspetto', ic: 'ingranaggio', f: () => { UI.altroSez = 'aspetto'; vai('altro'); } },
        { t: 'Studio e AI', ic: 'ai', f: () => { UI.altroSez = 'studio'; vai('altro'); } },
        Drive.collegato || IN_ARTEFATTO ? { t: 'Sincronizza ora', ic: 'nuvola', f: () => Drive.syncOra() } : { t: 'Collega Google Drive', ic: 'nuvola', f: () => Drive.login() },
      ] as VoceLungo[];
    }
    return [];
  },
  /** U-056 (08/12): le azioni di una voce di studio (Piano, Oggi, Agenda), una sola lista per il ⋯ della riga e il tocco prolungato.
   *  Il tocco normale apre lo step, quindi «Apri» non c'è. `g`: il giorno del piano, per «Sposta». Voci speciali (simulazioni…): nessuna. */
  voce(v: VocePiano, p: PkPiano, g?: GiornoPiano): VoceLungo[] {
    if (v.speciale) return [];
    const t = Studio.trovaSotto(v.k.replace(/^G2-/, '')), k = t ? t.sub.k : '', et = t ? Studio.etichetta(k) : v.t;
    const mz = t ? Carte.mazzi().filter(m => m.sub === k) : [], ap = t ? Appunti.tutti().filter(a => a.sub === k) : Appunti.diVoce(p, v as VocePianoAI);
    const r = v.sorgenteRef;   // R4 (16/12): la lezione nella voce L1 Comprensione, dopo la lettura (scheda 2026-12-16-lezione-nel-piano.md)
    // 17/12 (scheda 2026-12-17-ordine-strumenti-nel-piano.md, blocco A): ogni livello del piano AI apre per primo il suo strumento.
    // L1 prova a freddo → lezione; L2 mappa da costruire → carte; L3/L4 quiz del livello → mappa a memoria; ripasso carte → quiz → mappa.
    const L = t || !v.livelloCognitivo ? -1 : v.isRipassoFSRS ? 0 : v.livelloCognitivo, mu = L < 0 ? undefined : mappaUnita(p, v);
    // 157 fase 4: un'unità breve fa più livelli in una sessione (L1–L4): il menu copre la fascia fino a `livelloFino`
    const F = L > 0 ? Math.max(L, Number((v as VocePianoAI).livelloFino) || L) : L, d2 = L > 0 && L <= 2 && F >= 2;
    // 156: piano nato da G2 in su = solo lezione e quiz; mappe, flashcard e appunti restano nei loro posti (Studio, Appunti), non qui
    const solo = !!p.vincoliAI?.taglio?.strumenti, tieni = (x: VoceLungo | null) => !!x && !(solo && /^(Mappa|Costruisci|Ricostruisci|Flashcard|Appunto|Nuovo appunto)/.test(x.t));
    const vl = [
      Freddo.daFare(p, v) ? { t: 'Prova a freddo', sotto: 'prima di leggere: 5 domande, non conta', ic: 'bersaglio', f: () => void freddoPiano(p, v) } : null,
      t ? { t: 'Studia', sotto: 'le pagine di ' + et, ic: 'libri', f: () => conFontiStudio(() => FontiStudioUI.daVoce(v)) } : null,
      r && r.pagine.length && v.livelloCognitivo === 1 && !v.isRipassoFSRS && (IA.unaChiave || !IN_ARTEFATTO) ? { t: 'Lezione con Wind', sotto: 'dopo aver letto ' + pagTesto(r.pagine[0], r.pagine[r.pagine.length - 1]), ic: 'ai', f: () => conLezione('dalPiano', p, v) } : null,
      F === 1 && richiamoLezione(v as VocePianoAI) ? { t: 'Richiamo · ' + RICHIAMO_LEZIONE.min + ' min', sotto: 'a fine lezione, senza guardare il libro', ic: 'matita', f: () => conRichiamo(p as PkPianoAI, v as VocePianoAI) } : null,
      d2 && mu ? { t: mu.m ? 'Mappa dell’unità' : 'Costruisci la mappa', sotto: 'a parole tue, senza guardare il libro', ic: 'mappa', f: () => apriMappa(mu.m?.id, mu.m ? undefined : mu.o) } : null,
      // 24/12 (N32): il ripasso apre le carte del suo argomento, anche non in scadenza; prima portava alla coda di oggi, di altri argomenti. Senza carte il tasto non c'è
      L === 0 && v.uid && Carte.diArgomento(mazziArgomento(p, v.uid)).length ? { t: 'Flashcard', sotto: 'le carte di questo argomento, ' + (v.min || 5) + ' min', ic: 'carte',
        f: () => avviaCarte(undefined, v.t.replace(/^🔁 [^·]+· /, ''), { coda: Carte.diArgomento(mazziArgomento(p, v.uid)), fine: Date.now() + (v.min || 5) * 60000, continua: true }) } : null,
      d2 ? { t: 'Flashcard', sotto: g && Studio.dataVoce(v, g, p.id) !== ymd(oggi()) ? undefined : 'le carte da ripassare oggi', ic: 'carte', f: () => vaiStudio('carte') } : null,   // scout 5 (20/12): su una voce di un altro giorno «oggi» sembrava parlare della voce
      { t: 'Quiz', sotto: F > L ? 'domande dei livelli L' + L + '–L' + F : L > 2 ? (L === 3 ? 'applicazione' : 'transfer') + ': domande di livello L' + L : et, ic: 'quiz', f: () => CreaQuiz.dalPiano(p, v) },
      (L === 0 || L > 2) && mu?.m && mu.m.nodi.length > 2 ? { t: 'Ricostruisci la mappa', sotto: 'a memoria: i vuoti vanno nel ripasso', ic: 'matita', f: () => apriMappa(mu.m!.id, { ricostruisci: true }) } : null,
      g ? { t: 'Sposta', sotto: 'a un altro giorno', ic: 'cal', f: () => apriSposta(v, g, p) } : null,
      { t: 'Avvia timer', sotto: (v.min || Timer.durate().studio) + ' min su ' + et, ic: 'cronometro',
        f: () => Timer.avvia({ m: p.vincoliAI ? p.vincoliAI.materiaCodice : materiaDi(k || v.k), k: k || v.k, titolo: et, durata: v.min || undefined, richiamo: F === 1 && richiamoLezione(v as VocePianoAI) ? RICHIAMO_LEZIONE.min : undefined }) },
      mz.length ? { t: 'Flashcard dello step', sotto: plurale(Carte.conta(mz.map(m => m.id)).totale, 'carta', 'carte'), ic: 'carte', f: () => vaiStudio('carte') } : null,
      ap.length ? { t: 'Appunto: ' + (ap[0].titolo || et), ic: 'documento', f: () => apriAppunto(ap[0]) } : null,
      // 22/12: legato alla voce anche nei piani intelligenti (prima finiva in «Senza step»); un richiamo non toglie «Nuovo appunto»
      !ap.length || ap[0].id.startsWith('ap-rich-') ? { t: 'Nuovo appunto su ' + et, ic: 'piu', f: () => apriAppunto(undefined, t ? { sub: k } : { titolo: v.t, ...(unitaVoce(v.k) ? { sub: v.k, subMano: 1 } : {}) }) } : null,
    ].filter(tieni) as VoceLungo[];
    // al massimo 6 voci (regola ⭐): nella sessione a più livelli escono prima l'appunto, poi le flashcard (restano in Appunti e Studio)
    for (const re of [/^Nuovo appunto/, /^Appunto/, /^Flashcard$/]) if (vl.length > 6) { const i = vl.findIndex(x => re.test(x.t)); if (i >= 0) vl.splice(i, 1); }
    return vl;
  },
  /** U-073 I4: varianti del quiz di una scheda (tocco prolungato su «Inizia il quiz» e ⋯ accanto); `prima` salva e chiude il foglio. */
  scheda(pk: PkStep, m: string, micro: string, s: SchedaS, prima: () => void): VoceLungo[] {
    const vai = (fn: () => void) => () => { prima(); fn(); };
    const app = !pk.proprio || Dominio.haDomande(s.id), file = !pk.proprio || !!s.file;
    return [
      app ? { t: 'Quiz nell\'app', sotto: 'certezza, spiegazioni e ripassi', ic: 'quiz', f: vai(() => void QuizApp.apri(pk, m, micro, s)) } : null,
      file && app ? { t: pk.proprio ? 'Apri il file' : 'Quiz originale su Drive', sotto: 'il file HTML com\'è', ic: 'documento', f: vai(() => void apriQuiz(pk, m, micro, s)) } : null,
      pk.proprio || Dominio.senzaAI() ? null : { t: 'Domande AI', sotto: 'nuove domande sulla scheda', ic: 'ai', f: vai(() => void AIGen.avvia(pk, m, micro, s)) },
    ].filter(Boolean) as VoceLungo[];
  },
  /** U-056: il ⋯ visibile accanto alla riga, con le stesse voci del tocco prolungato (regola ⭐: il tocco prolungato non è mai l'unica via). */
  tendinaVoce(v: VocePiano, p: PkPiano, g?: GiornoPiano): HTMLElement {
    const b = tendina('⋯', () => MenuLungo.voce(v, p, g).map(x => ({ testo: x.t, azione: x.f })), 'Azioni: ' + v.t);
    b.classList.add('st-azioni'); return b;
  },
  /** 06/12 sera: con `e` anche le azioni di quell'esame; `modifica` falso dove il tocco normale apre già l'editor (Studio › Esami). */
  esame(e?: Esame, modifica = true): (VoceLungo | null)[] {
    const vs = (v: typeof UI.studioVista) => () => vaiStudio(v), passato = !!e && giorniA(e.data) < 0;   // 22/12: a esame fatto niente simulazione né ripianifica, ma com'è andato
    return [
      passato ? { t: 'Com’è andato', ic: 'spunta', f: () => conEsito(x => { const n = esamiTutti().find(y => y.chiave === e!.id); if (n) x.apri(n); }) } : null,
      e && modifica ? { t: 'Modifica l\'esame', ic: 'matita', f: () => editorEsame(e) } : null,
      passato ? null : { t: 'Simulazione d\'esame', ic: 'cronometro', f: () => nuovaSimulazione() },
      { t: 'Errori da rivedere', ic: 'avvertenza', f: vs('errori') },
      { t: 'Statistiche', ic: 'grafico', f: vs('statistiche') },
      !passato && Ripianifica.fattibile() ? { t: 'Ripianifica i ritardi', ic: 'ripeti', f: () => apriRipianifica() } : null,   // U-153: come il pulsante, solo se qualcosa trova posto
      e ? { t: 'Elimina…', ic: 'cestino', pericolo: true, f: () => eliminaEsame(e) } : null,
    ];
  },
  // v0.80.2 (⭐ tasti multifunzione): evento, promemoria, «+», giorno del mese
  // `o` assente (Cerca): si lavora sull'evento intero, come il tocco normale
  evento: (ev: Evento, o?: Occ): VoceLungo[] => [{ t: 'Modifica', ic: 'matita', f: () => apriEvento(ev, o) },
    { t: 'Duplica', ic: 'duplica', f: () => duplicaEvento(o || { ev, inizio: daDt(ev.inizio), fine: daDt(ev.fine), chiave: '' }) },
    { t: 'Elimina…', ic: 'cestino', pericolo: true, f: () => eliminaEvento(ev, o) }],
  task: (t: Task): (VoceLungo | null)[] => [{ t: t.fatto ? 'Segna da fare' : 'Segna fatto', ic: 'spunta', f: () => spuntaTask(t) },
    t.fatto ? null : { t: 'Rimanda a domani', ic: 'sveglia', f: () => { const c = taskAdesso(t); if (!c) return; Stato.salva({ ...c, scadenza: ymd(piuGiorni(oggi(), 1)) + (c.scadenza || '').slice(10) }); avviso('Rimandato a domani: ' + c.titolo); } },
    { t: 'Modifica', ic: 'matita', f: () => apriTask(t) }, { t: 'Elimina…', ic: 'cestino', pericolo: true, f: () => eliminaTask(t) }],
  nuovo: (g?: Date): VoceLungo[] => [{ t: 'Evento', ic: 'cal', f: () => apriEvento(undefined, undefined, { inizio: g || oggi() }) },
    { t: 'Promemoria', ic: 'sveglia', f: () => apriTask(undefined, g ? { scadenza: ymd(g) } : undefined) },
    { t: 'Appunto', ic: 'libro', f: () => apriAppunto() }, { t: 'Mappa', sotto: 'Mappa concettuale', ic: 'mappa', f: () => apriMappa() }],
  /** «+» di Materiali col filtro Appunti (C2, 22/12): appunto e mappa subito, il resto dal foglio Crea. */
  appunti: (): VoceLungo[] => [...MenuLungo.nuovo().slice(2), { t: 'Altro da creare', sotto: 'Quiz, flashcard, da un libro', ic: 'piu', f: () => apriCrea() }],
  /** U-056 allineamento 2 (08/12): argomento `i` dell'indice del libro `l` (Biblioteca). Apri e Correggi vivono nel chunk e arrivano già pronte. */
  argomento: (l: LibroRec, i: number, apri: () => void, correggi: () => void): VoceLungo[] => [{ t: 'Apri nel lettore', ic: 'documento', f: apri },
    { t: 'Quiz', ic: 'quiz', f: () => void caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined').then(() => QuizPiano.daVoce(l, i)) },
    { t: 'Correggi la pagina', ic: 'matita', f: correggi }],
  giorno: (g: Date): VoceLungo[] => [{ t: 'Apri il giorno', ic: 'cal', f: () => vai('cal', 'giorno', g) }, { t: 'Agenda da qui', ic: 'cal', f: () => vai('cal', 'agenda', g) },
    ...MenuLungo.nuovo(g).slice(0, 2).map(x => ({ ...x, t: 'Nuovo ' + x.t.toLowerCase() }))],
};
