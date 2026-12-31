// ============================================================
// 07-main.ts — Avvio, struttura della pagina, tema, avvisi in-app.
// ============================================================
/** 15/12 (utente): la mascotte è accesa salvo «spenta» ('0'). Nei test automatici parte solo se chiesta ('1' o __mascotteAuto),
 *  come i fumetti dei tutorial: non copre i controlli degli altri E2E. Una sola regola per avvio, interruttore e chunk. */
function mascotteAccesa(): boolean {
  let v: string | null = null; try { v = localStorage.getItem('imc-mascotte'); } catch (_) { /* privata */ }
  return v === '1' || (v !== '0' && (!navigator.webdriver || !!(window as unknown as { __mascotteAuto?: boolean }).__mascotteAuto));
}

/** R21 U-170 (08/12): id della build, scritto da build.mjs; lo stesso che il worker mette dopo il «+» della sua versione. */
const BUILD = '__BUILD__';
const VERSIONE = '0.90.0';

// ACCENTO-TESTO-INIZIO (la suite Node estrae questa funzione)
/** v0.56.2: colore del testo in accento: schiarito (scuro) o scurito (chiaro) a passi del 5 % finché il contrasto
 *  con la superficie più critica del tema (--sup2) è ≥ 4,5:1. Un colore non esadecimale resta com'è. */
/** Redesign 27/11: colore del testo sopra un fondo pieno `hex` (bianco o inchiostro #1f1b16, il più contrastato). */
function suAccento(hex: string): string {
  const m = /^#([0-9a-f]{6})$/i.exec(String(hex || '').trim()); if (!m) return '#fff';
  const l = [0, 2, 4].map(i => { const x = parseInt(m[1].slice(i, i + 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
  const L = 0.2126 * l[0] + 0.7152 * l[1] + 0.0722 * l[2];
  return 1.05 / (L + 0.05) >= (L + 0.05) / 0.0613 ? '#fff' : '#1f1b16';   // R13 A: inchiostro di carta (L = 0,0113)
}
function accentoTesto(hex: string, scuro: boolean): string {
  const m = /^#([0-9a-f]{6})$/i.exec(String(hex || '').trim());
  if (!m) return hex;
  const rgb = [0, 2, 4].map(i => parseInt(m[1].slice(i, i + 2), 16));
  const lum = (c: number[]) => { const v = c.map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
  const fondo = lum(scuro ? [0x26, 0x24, 0x21] : [0xef, 0xe9, 0xdf]), verso = scuro ? 255 : 0;   // = --sup2 dei due temi (R13 A, 13/12: carta #efe9df, scuro #262421)
  const contrasto = (c: number[]) => { const a = lum(c); return (Math.max(a, fondo) + 0.05) / (Math.min(a, fondo) + 0.05); };
  let c = rgb;
  for (let p = 0.05; contrasto(c) < 4.5 && p <= 1.0001; p += 0.05) c = rgb.map(x => Math.round(x + (verso - x) * p));
  return '#' + c.map(x => x.toString(16).padStart(2, '0')).join('');
}
// ACCENTO-TESTO-FINE

function applicaTema(): void {
  const i = imp();
  const scuro = i.tema === 'scuro' || (i.tema === 'auto' && window.matchMedia('(prefers-color-scheme: dark)').matches);
  document.documentElement.dataset.tema = scuro ? 'scuro' : 'chiaro';
  const r = document.documentElement, st = r.style;
  // v0.34: il vecchio blu predefinito passa al nuovo blu del rebranding; redesign 27/11: i due blu predefiniti → verde petrolio
  delete r.dataset.stile;   // R13 (13/12): lo stile «Vivace» è ritirato; chi l'aveva scelto torna alla combinazione A (il valore salvato è ignorato)
  const predef = !i.accento || i.accento === '#6c8cff' || i.accento === '#2f6bea' || i.accento === '#0f6e78';
  // R13 A (13/12): il petrolio predefinito nello scuro diventa #5fb9c1 (pulsanti chiari con testo scuro, come nel prototipo)
  const accento = predef ? (scuro ? '#5fb9c1' : '#0f6e78') : i.accento;
  st.setProperty('--accento', accento);
  st.setProperty('--su-accento', suAccento(accento));   // testo sui pulsanti pieni: bianco o inchiostro, quello col contrasto maggiore
  st.setProperty('--accento-testo', accentoTesto(accento, scuro));   // v0.56.2: testo accento ≥ 4,5:1 (WCAG AA) nei due temi
  r.dataset.animazioni = (i as any).animazioni === 'no' ? 'no' : 'si';
  // 19/12 (Fase 1 punto 6, scelta dell'utente): sfondo, carattere, angoli, densità ed effetto vetro non si scelgono più;
  // i valori salvati restano nei dati e sono ignorati, come lo stile «Vivace» (R13)
  st.removeProperty('--bg'); st.removeProperty('--font');
  st.setProperty('--scala', String(i.scala || 1));
  st.setProperty('--raggio', '12px');
  r.dataset.nav = i.nav || 'auto';
  r.dataset.vetro = 'si';
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute('content', scuro ? '#161513' : '#f7f4ee');
}

/**
 * Redesign 27/11 (blocco 2): cambio di sezione con le View Transitions native (Chrome, Safari 18, Firefox 144), nella direzione
 * della barra; solo dai tocchi dell'utente (le chiamate a vai() dal codice restano sincrone). Senza supporto, con «Animazioni: no»
 * o «riduci movimento» il cambio è quello di sempre.
 */
function transizione(verso: Scheda, fai: () => void): void {
  const d = document as Document & { startViewTransition?: (f: () => void) => unknown }, r = document.documentElement;
  if (!d.startViewTransition || r.dataset.animazioni === 'no' || matchMedia('(prefers-reduced-motion: reduce)').matches || verso === UI.scheda) { fai(); return; }
  r.dataset.vt = '1';   // la vecchia animazione .entra non si somma alla transizione
  // 04/12 (blocco su iPad): durante la transizione la pagina non riceve i tocchi; dopo 1,5 s si chiude comunque
  const t = d.startViewTransition(fai) as { finished?: Promise<unknown>; ready?: Promise<unknown>; updateCallbackDone?: Promise<unknown>; skipTransition?(): void };
  // v0.80.1: su WebKit una transizione interrotta da un'altra rifiuta ready con AbortError e finiva nel registro come errore non gestito
  if (t) for (const p of [t.ready, t.updateCallbackDone]) if (p) p.catch(() => undefined);
  // 144 allineamento 3: la bolla della barra scivola solo con transform; le voci hanno larghezze diverse, quindi la larghezza diventa uno scaleX
  if (t && t.ready) t.ready.then(() => {
    const a = r.getAnimations({ subtree: true }).find(x => (x.effect as KeyframeEffect | null)?.pseudoElement === '::view-transition-group(tab-bolla)'), e = a?.effect as KeyframeEffect | undefined, k = e?.getKeyframes();
    if (!e || !k || k.length < 2) return;
    const w0 = parseFloat(String(k[0].width)), w1 = parseFloat(String(k[k.length - 1].width)), s = w0 > 0 && w1 > 0 ? ' scaleX(' + w0 / w1 + ')' : '';
    e.setKeyframes([{ transform: k[0].transform + s, easing: k[0].easing }, { transform: k[k.length - 1].transform }]);
  }, () => undefined);
  const via = () => { delete r.dataset.vt; };
  setTimeout(() => { try { if (t.skipTransition) t.skipTransition(); } catch (_) { /* finita */ } }, 1500);
  if (t && t.finished) t.finished.then(via, via); else via();
}
// Il registro delle azioni e dei problemi tecnici sta in 01-registro.ts (accorgimento 6, 06/12).
// R2 (06/12): Esc del visore, dei fogli e dei dialoghi sta in modale() (04-componenti) e in visore() (07-studio).
/** Redesign 27/11 (blocco 3): tocco su uno spazio vuoto fuori dallo studio → i puntini dello sfondo si accendono intorno al dito. */
document.addEventListener('pointerdown', e => {
  const r = document.documentElement, t = e.target as Element;
  if (r.dataset.sfondo !== 'vivo' || !t.closest || t.closest('button, a, input, select, textarea, label, [contenteditable], [role="button"], .visore, .foglio-sfondo, dialog')) return;
  r.style.setProperty('--sx', e.clientX + 'px'); r.style.setProperty('--sy', e.clientY + 'px');
  r.classList.remove('tocco'); void r.offsetWidth; r.classList.add('tocco');
}, { passive: true });

/** R1 allineamento (06/12): UNA sola esportazione per il backup (chunk backup.js) e per la copia d'emergenza qui sotto: record e immagini
 *  dei fogli a mano (formato 2, campo «allegati»). Resta nel bundle principale perché l'emergenza deve funzionare anche se i chunk non si caricano.
 *  Con `ms` la raccolta delle immagini ha un tempo massimo complessivo (archivio bloccato): allo scadere escono i record e le immagini già
 *  in memoria, le altre si contano in `mancanti`. Allegati.risolvi non rifiuta mai (ogni errore diventa ''). */
async function scaricaDati(nome: string, ms?: number) {
  const recs = typeof Stato !== 'undefined' ? Stato.esportaTutto().concat(Stato.superate()).map(r => r.type === 'impostazioni' ? { ...r, ntfyTopic: undefined, ntfyServer: undefined } : r) : [], allegati: Record<string, string> = {}, tempo = new Promise<string>(ok => ms && setTimeout(ok, ms, ''));
  let mancanti = 0, scaduto = false; tempo.then(() => { scaduto = true; });
  for (const r of new Set(JSON.stringify(recs).match(/imc-img:\w+/g))) {
    const d = scaduto ? Allegati.subito(r) : await Promise.race([Allegati.risolvi(r), tempo]);   // scaduto il tempo: solo ciò che è già in memoria, niente nuovi download
    if (d) allegati[r] = d; else mancanti++;
  }
  const a = h('a', { href: URL.createObjectURL(new Blob([JSON.stringify({ formato: 'il-mio-calendario', versione: 2, schemaVersion: SCHEMA_DATI, esportatoIl: new Date().toISOString(), records: recs, allegati })], { type: 'application/json' })), download: 'calendario-' + nome + '-' + ymd(new Date()) + '.json' }) as HTMLAnchorElement;
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  return { recs, allegati, mancanti };
}
/** U-045/U-046: copia di tutti i dati in un file, anche quando la pagina Altro non si apre (immagini comprese, al massimo 3 s per raccoglierle). */
function scaricaDatiEmergenza(): void {
  scaricaDati('emergenza', 3000).then(x => x.mancanti && avviso('Immagini non incluse nella copia: ' + x.mancanti + ' (non raggiungibili).', 8000));
}
/** U-046: pannello al posto di una vista che non riesce a disegnarsi. */
function vistaGuasta(e: unknown, l: Rec[] = [], insieme = false): HTMLElement {
  return h('div.pagina', null, h('div.card.vista-guasta', { role: 'alert' },
    h('h2', null, 'Questa schermata non si apre'),
    h('p', null, l.length ? Sicuro.sospetti(l, insieme) + '. Se lo metti da parte non lo vedi in nessuna sezione, finché non lo rimetti da Altro › Dati e backup. Resta su Drive e nel backup.' + Sicuro.zitti(l)
      : 'Un dato salvato sembra danneggiato. Gli altri dati sono al sicuro e le altre sezioni funzionano.'),
    h('p.tenue.piccolo', null, 'Dettaglio: ' + String((e as Error) && (e as Error).message || e).slice(0, 160)),
    h('div.bottoni', null,
      l.length ? h('button.btn', { onclick: () => { void Sicuro.togli(l); disegna(); } }, l.length === 1 ? 'Mettilo da parte' : 'Mettili da parte') : null,
      UI.scheda === 'altro' ? null : h('button.btn' + (l.length ? '.neutro' : ''), { onclick: () => { UI.altroSez = 'dati'; vai('altro'); } }, 'Apri Dati e backup'),
      h('button.btn.neutro', { onclick: scaricaDatiEmergenza }, 'Scarica una copia dei dati'),
      h('button.btn.neutro', { onclick: apriProblemi }, 'Segnala il problema'))));
}
let disegnata = false;   // la prima schermata di questa apertura c'è già stata
/** N59 (26/12): il layout a rami (rami.js), acceso solo su questo dispositivo. Rami.vista() dà null dove non c'è ancora: resta la vista di sempre. */
const vuoleRami = () => { try { return localStorage.getItem('imc-rami') === '1'; } catch (_) { return false; } };
const rami = () => vuoleRami() && typeof Rami !== 'undefined' ? Rami : null;
/** C4 (27/12, D): se il layout nuovo cade si torna da soli a quello di prima, senza toccare i dati. Un errore lo spegne subito (conRami). Un blocco o una pagina vuota non danno
 *  errori: all'avvio si conta, e il conto si azzera appena l'app è viva (ramiVivi); due avvii di fila senza, e il terzo parte spento. */
const conRami = <T>(f: (r: typeof Rami) => T): T | null => { const r = rami(); try { return r && f(r); } catch (e) { spegniRami(e); setTimeout(disegna); return null; } };
function spegniRami(e: unknown): void {
  localStorage.removeItem('imc-rami'); localStorage.removeItem('imc-rami-su'); Registro.errore('vista', e);
  avviso('Il nuovo layout si è fermato: è tornato quello di prima. Cambia solo l’aspetto, non i dati. Si riaccende da Altro › Aspetto › Barra e vista iniziale.', 0);
}
/** Viva = la barra si vede. Chi la mette via (`via`) prima del disegno, o senza sbloccarla (06-blocco.ts), ha solo chiuso in fretta: una pagina bloccata quell'evento non lo riceve. */
const ramiVivi = (via?: unknown) => { if (via && !disegnata || document.querySelector<HTMLElement>('.tabbar button')?.offsetHeight) localStorage.removeItem('imc-rami-su'); };
const chiaveVista = () => UI.scheda + (UI.scheda === 'cal' ? UI.vista : '') + (conRami(r => r.dove()) || '');
/** La schermata della sezione aperta. */
const vistaDi = (): HTMLElement => conRami(r => r.vista()) || (UI.scheda === 'oggi' ? vistaOggi() : UI.scheda === 'cal' ? vistaCalendario() : UI.scheda === 'studio' ? vistaStudio() : UI.scheda === 'biblioteca' ? vistaBiblioteca() : UI.scheda === 'task' ? vistaTask()
    : UI.scheda === 'progressi' ? vistaNuova(() => StudioNuovo.progressi()) : UI.scheda === 'appunti' ? vistaAppunti() : UI.scheda === 'cerca' ? vistaCerca() : vistaAltro());
/** Ricostruisce l'intera schermata (le viste sono leggere: va benissimo così). */
/** 06/12 (cerca_studio instabile): `Stato.ascolta(disegna)` ridisegna la vista a ogni salvataggio, anche in sottofondo (ripassi, notifiche,
 *  sincronizzazione). Se in quel momento si scriveva in un campo, il campo veniva sostituito: fuoco perso e tasti successivi nel vuoto.
 *  Si ricorda il campo con il fuoco (stesso tag, placeholder ed etichetta) e dopo il ridisegno tornano testo, fuoco e cursore. */
type FuocoCampo = { tag: string; ph: string; eti: string; valore: string; da: number | null; a: number | null; zona?: string; testo?: string; n?: number };
/** 09/12 (CI 48267443236, u109): anche pulsanti, schede della barra e controlli ritrovano il fuoco dopo un ridisegno in sottofondo.
 *  Prima solo i campi di testo: chi usa la tastiera finiva su <body> a ogni salvataggio o sincronizzazione (WCAG 2.4.3). */
const ZONE_FUOCO = ['.tabbar', 'header', 'main'];
const pariFuoco = (x: Element, f: FuocoCampo) => x.tagName === f.tag && (x.getAttribute('aria-label') || '') === f.eti && (x.textContent || '').trim().slice(0, 80) === f.testo;
function ricordaFuoco(app: HTMLElement): FuocoCampo | null {
  const e = document.activeElement as HTMLInputElement | HTMLTextAreaElement | null;
  if (!e || !app.contains(e)) return null;
  if (e.closest('main') && (e instanceof HTMLTextAreaElement || (e instanceof HTMLInputElement && ['text', 'search', 'email', 'url', 'tel', ''].includes(e.type))))
    return { tag: e.tagName, ph: e.getAttribute('placeholder') || '', eti: e.getAttribute('aria-label') || '', valore: e.value, da: e.selectionStart, a: e.selectionEnd };
  const zona = ZONE_FUOCO.find(z => e.closest(z)); if (!zona) return null;
  const f: FuocoCampo = { tag: e.tagName, ph: '', eti: e.getAttribute('aria-label') || '', valore: '', da: null, a: null, zona, testo: (e.textContent || '').trim().slice(0, 80) };
  f.n = Array.from(app.querySelectorAll(zona + ' ' + e.tagName)).filter(x => pariFuoco(x, f)).indexOf(e);
  return f;
}
function ripristinaFuoco(app: HTMLElement, f: FuocoCampo | null): void {
  if (!f || (document.activeElement && document.activeElement !== document.body && app.contains(document.activeElement))) return;
  if (f.zona) { if (document.activeElement && document.activeElement !== document.body) return;   // un dialogo o un foglio aperto tiene il suo fuoco
    const n = Array.from(app.querySelectorAll<HTMLElement>(f.zona + ' ' + f.tag)).filter(x => pariFuoco(x, f))[Math.max(0, f.n || 0)]; if (n) n.focus({ preventScroll: true }); return; }
  const n = Array.from(app.querySelectorAll<HTMLInputElement | HTMLTextAreaElement>('main input, main textarea'))
    .find(x => x.tagName === f.tag && (x.getAttribute('placeholder') || '') === f.ph && (x.getAttribute('aria-label') || '') === f.eti);
  if (!n) return;
  if (n.value !== f.valore) n.value = f.valore;
  n.focus({ preventScroll: true });
  try { if (f.da !== null && f.a !== null) n.setSelectionRange(f.da, f.a); } catch (_) { /* tipo senza selezione */ }
}
/** U-020 (R3): un salvataggio in sottofondo (debounce della nota del giorno, ripassi, sync) non ridisegna mentre si scrive in un campo
 *  di main: sostituire il campo a metà parola perde composizione, annulla e tastiera. Si aspetta 1,2 s dall'ultimo tasto.
 *  Invio non è un tasto di scrittura (nessun evento input): il salvataggio con Invio ridisegna subito, come le azioni dell'utente. */
const PAUSA_SCRITTURA = 1200;
let ultimoTasto = 0, ridisegnoRinviato = 0;
function staScrivendo(): boolean {
  const a = document.activeElement;
  const campo = a instanceof HTMLTextAreaElement || (a instanceof HTMLInputElement && ['text', 'search', 'email', 'url', 'tel', ''].includes(a.type));
  // campo vuoto = niente da perdere (dopo Invio invioSalva lo svuota): il ridisegno resta immediato e la voce nuova compare subito
  return campo && (a as HTMLInputElement).value !== '' && !!a!.closest('main') && Date.now() - ultimoTasto < PAUSA_SCRITTURA;
}
/** Audit 17/12 n. 8 (19/12): ogni risposta di un quiz passa da Stato.atomico e ridisegnava tutta la schermata nascosta sotto il visore
 *  (10 risposte = 10 ridisegni di Studio, 744 ms a CPU 4x). Con un visore aperto la schermata si segna «da ridisegnare» e si ridisegna
 *  una volta, alla chiusura dell'ultimo visore; se chi chiude ridisegna già da sé (alChiudi), disegna() toglie il segno e basta quello. */
let daRidisegnare = false;
const visoreAperto = () => !!document.querySelector('dialog.visore');
/** 26/12: ridisegnare col dito giù sostituiva la voce premuta, e il tocco andava perso. Si aspetta il click (entro 300 ms dal rilascio), al massimo 1,5 s da quando si è premuto.
 *  Solo dita sulla schermata (non su fogli e visori). Dito spostato, gesto interrotto, fuoco perso o pagina nascosta: niente attesa. */
let ditoGiu = 0, ditoFine = 0, ditoSu = 0, ditoDove = [0, 0];
const ditoVia = () => { ditoGiu = 0; if (ditoFine) { clearTimeout(ridisegnoRinviato); ridisegnoRinviato = window.setTimeout(disegnaDaDati); } };
addEventListener('pointerdown', e => { clearTimeout(ditoSu); ditoGiu = (e.target as Element).closest?.('#app') ? Date.now() : 0; ditoDove = [e.clientX, e.clientY]; }, true);
addEventListener('pointerup', e => { if (Math.hypot(e.clientX - ditoDove[0], e.clientY - ditoDove[1]) > 10) ditoVia(); else ditoSu = window.setTimeout(ditoVia, 300); }, true);
for (const n of ['click', 'change', 'pointercancel', 'touchcancel', 'blur', 'visibilitychange']) addEventListener(n, e => { if (n !== 'blur' || e.target === window) ditoVia(); }, true);
function disegnaDaDati(): void {
  clearTimeout(ridisegnoRinviato);
  if (visoreAperto()) { daRidisegnare = true; return; }
  const ora = Date.now(); if (ditoGiu && ora < (ditoFine ||= ditoGiu + 1500)) { ridisegnoRinviato = window.setTimeout(disegnaDaDati, ditoFine - ora); return; }
  ditoFine = 0;
  if (staScrivendo()) { ridisegnoRinviato = window.setTimeout(disegnaDaDati, PAUSA_SCRITTURA - (Date.now() - ultimoTasto) + 20); return; }
  disegna();
}
/** Stesso motivo per i pannelli <details>: un salvataggio in sottofondo richiudeva quello appena aperto (es. la matrice dei concetti).
 *  08/12: `data-chiave` prima del testo del summary, per i pannelli il cui titolo cambia tra due disegni (la scheda di Padronanza
 *  mostra l'id finché non arrivano i pacchetti del sito, poi il titolo vero: con il solo testo non si riapriva). */
const chiaveDettagli = (d: HTMLDetailsElement) => d.dataset.chiave || ((d.querySelector(':scope > summary') as HTMLElement | null)?.textContent || '').trim().slice(0, 80);
/** 14/12 effetti: un piano che in questa visita arriva a tutti gli step fatti è un traguardo vero: coriandoli sobri e la parola
 *  nell'avviso (con movimento ridotto resta l'avviso). Una volta per piano; un piano già finito all'apertura non festeggia. */
const pianiAperti = new Set<string>(), pianiFesteggiati = new Set<string>();
function traguardoPiani(): void {
  for (const p of Studio.pianiAttivi()) {
    const v = p.giorni.flatMap(g => g.voci.filter(x => !x.speciale)); if (!v.length) continue;
    if (!v.every(x => Studio.stepFatto(x.k, p))) pianiAperti.add(p.id);
    else if (pianiAperti.delete(p.id) && !pianiFesteggiati.has(p.id)) { pianiFesteggiati.add(p.id); coriandoli(); avviso('Piano «' + (p.titolo || 'di studio') + '» finito: tutti gli step fatti', 6000); }
  }
}
function disegna(): void {
  if (Blocco.ferma()) return;
  const app = document.getElementById('app')!;
  daRidisegnare = false; ditoFine = 0; clearTimeout(ridisegnoRinviato);   // ciò che era rimandato è in questo disegno
  try { traguardoPiani(); } catch (_) { /* dati in caricamento: al prossimo disegno */ }
  const fuoco = ricordaFuoco(app);
  const aperti = new Set(Array.from(app.querySelectorAll<HTMLDetailsElement>('main details[open]')).map(chiaveDettagli).filter(Boolean));
  // ricordo lo scorrimento della griglia oraria per non "saltare" a ogni salvataggio
  const vecchiaGriglia = app.querySelector('.gr-scroll');
  const scrollGriglia = vecchiaGriglia ? vecchiaGriglia.scrollTop : -1;
  const vecchioMain = app.querySelector('main');
  const scrollMain = vecchioMain ? vecchioMain.scrollTop : 0;
  const stessaScheda = vecchioMain && vecchioMain.dataset.scheda === chiaveVista();
  // 22/12: le letture dello scorrimento stanno PRIMA dei data-* sulla radice: dopo, scrollTop ricalcolava lo stile di tutta la pagina vecchia, da buttare
  document.documentElement.dataset.sfondo = ['oggi', 'cal', 'altro', 'task'].includes(UI.scheda) ? 'vivo' : 'fermo';   // redesign blocco 3
  // R13 A (13/12, utente): fase dell'esame più vicino per lo sfondo (ultime 2 settimane: tinta; oggi o domani: senza puntini)
  const ggEsame = esamiNoti().map(e => giorniA(e.data)).filter(n => n >= 0), ggMin = ggEsame.length ? Math.min(...ggEsame) : Infinity;
  document.documentElement.dataset.fase = ggMin <= 1 ? 'vigilia' : ggMin <= 14 ? 'finale' : '';

  const nuova = studioNuovo(), app0 = nuova && UI.studioVista === 'materiali' && UI.matTipo === 'app' && !UI.mazzoAperto;   // D6: col filtro Appunti il «+» scrive subito un appunto
  if (UI.scheda === 'progressi' && !nuova) { UI.scheda = 'studio'; UI.studioVista = 'statistiche'; }   // spenta da un altro dispositivo
  if (UI.scheda === 'appunti' && nuova) { UI.scheda = 'studio'; UI.studioVista = 'materiali'; UI.matTipo = 'app'; UI.matCerca = ''; }   // accesa da un altro dispositivo
  document.documentElement.dataset.studio = nuova ? 'nuovo' : '';
  const titoli: Record<Scheda, string> = { progressi: 'Progressi', oggi: 'Oggi', cal: 'Calendario', studio: 'Studio', biblioteca: 'Biblioteca', appunti: 'Appunti', task: 'Promemoria', altro: UI.altroSez ? (GRUPPI_ALTRO.find(g => g[0] === UI.altroSez) || ['', 'Altro'])[1] : 'Altro', cerca: 'Cerca' };
  // U-046: confine d'errore per vista: un dato rotto non blocca più tutta l'app (barra e Altro restano raggiungibili)
  let vista: HTMLElement;
  try { vista = vistaDi(); }
  catch (e) {   // una volta sola: console.error passerebbe anche dal registro
    Registro.errore('vista', e); const { l, certi, insieme } = Sicuro.colpevoli(vistaDi);
    if (certi && !disegnata) { void Sicuro.togli(l); try { vista = vistaDi(); } catch (e2) { vista = vistaGuasta(e2); } }   // R2: la prima schermata riparte da sola
    else vista = vistaGuasta(e, l, insieme);
  }
  if (!vista.querySelector('.vista-guasta')) Sicuro.provata();
  disegnata = true;

  const daFare = Stato.tutti<Task>('task').filter(t => !t.fatto && t.scadenza && (taskScaduto(t) || t.scadenza.slice(0, 10) === ymd(oggi()))).length;
  // v0.34: 5 sezioni in barra; Promemoria e Note vivono in Altro (con scorciatoie in Oggi)
  const schede: [Scheda, string, string][] = conRami(r => r.barra()) || [['oggi', 'Oggi', 'oggi'], ['cal', 'Calendario', 'cal'], ['studio', 'Studio', 'studio'], ['biblioteca', 'Biblioteca', 'libri'], nuova ? ['progressi', 'Progressi', 'grafico'] : ['appunti', 'Appunti', 'appunti'], ['altro', 'Altro', 'altro']];
  const nascoste = (imp().tabNascoste || []).filter(s => !nuova || s !== 'studio');   // gli appunti stanno in Studio: non si nasconde
  const inAltro = UI.scheda === 'task';
  const nav = h('nav.tabbar', { 'aria-label': 'Sezioni' }, schede.filter(([s]) => s === 'oggi' || s === 'altro' || !nascoste.includes(s)).map(([s, t, ic]) => {
    const att = UI.scheda === s || (s === 'altro' && inAltro);
    return lungo(h('button' + (att ? '.attivo' : ''), { onclick: () => transizione(s, () => { if (s === 'studio') UI.studioSub = null; if (s === 'altro') UI.altroSez = null; vai(s); }), 'aria-current': att ? 'page' : null, 'aria-label': s === 'altro' && Aggiornamento.pronto() ? 'Altro · aggiornamento pronto' : null },
      att ? h('span.tab-bolla', { 'aria-hidden': 'true' }) : null,   // 144 allineamento 3: la bolla (Vetro, telefono) scivola con la View Transition, nome «tab-bolla»
      h('span.tab-ico', null, icona(ic), s === 'altro' && daFare ? h('span.badge', null, String(daFare)) : s === 'altro' && Aggiornamento.pronto() ? h('span.punto-agg', { title: 'Aggiornamento pronto' }) : null),
      h('span.tab-eti', null, t)), () => MenuLungo.sezione(s), t);
  }));
  const indietro = inAltro || (UI.scheda === 'altro' && UI.altroSez)
    ? h('button.indietro', { onclick: () => { if (UI.scheda === 'altro') UI.altroSez = null; vai('altro'); } }, icona('sx', 20), 'Altro') : null;
  // U-060: da Oggi il promemoria nuovo scade oggi, se no non comparirebbe in Oggi (la data si toglie nel modulo)
  const giornoNuovo = () => UI.scheda === 'cal' ? UI.data : UI.scheda === 'oggi' ? oggi() : undefined;   // letto al tocco, non al disegno (22/12: dopo mezzanotte proponeva ieri)
  const nuovo = () => UI.scheda === 'task' ? apriTask() : UI.scheda === 'appunti' ? apriAppunto() : apriNuovo(giornoNuovo());

  const main = h('main' + (stessaScheda ? '' : '.entra'), { 'data-scheda': chiaveVista() }, vista);
  svuota(app);
  aggiungi(app, [
    h('header.testata', null,
      h('div.testata-tit', null, indietro, h('h1', null, titoli[UI.scheda])),
      h('div.testata-azioni', null,
        Drive.stato.sync === 'spento' ? null : h('button.sync-ind', { 'aria-label': descrSync().testo, title: descrSync().testo, onclick: () => { if (Drive.stato.sync === 'errore' || Drive.stato.sync === 'attesa') Drive.login(); else vai('altro'); } }, h('span.sync-pallino.' + descrSync().cls)),
        // U-071: «?» in tutte le schede (ognuna ha voci in ELENCO di 07-aiuti.ts); prima solo in Oggi e Studio
        h('button.btn-ico.aiuti-btn', { 'aria-label': 'Suggerimenti di questa schermata', onclick: () => conAiuti(() => Aiuti.mostra()) }, '?'),
        h('button.btn-ico', { 'aria-label': 'Cerca', onclick: () => vai('cerca') }, icona('cerca')),
        // U-096: niente «＋» dove creare un evento non c'entra o c'è già il proprio tasto (Altro; Studio ha «Crea»; Biblioteca «＋ Aggiungi»)
        nuova && UI.scheda === 'studio' ? app0 ? lungo(h('button.btn-ico.piu-testa', { 'aria-label': 'Nuovo appunto', onclick: () => apriAppunto() }, icona('piu')), () => MenuLungo.appunti(), 'Crea')
          : h('button.btn-ico.piu-testa', { 'aria-label': 'Crea quiz, flashcard, appunti o mappe', onclick: () => apriCrea() }, icona('piu')) : null,
        UI.scheda === 'progressi' || UI.scheda === 'altro' || UI.scheda === 'studio' || UI.scheda === 'biblioteca' ? null
          : lungo(h('button.btn-ico' + (UI.scheda === 'oggi' ? '.piu-testa' : '.solo-pc'), { 'aria-label': 'Nuovo', onclick: nuovo }, icona('piu')), () => MenuLungo.nuovo(giornoNuovo()), 'Nuovo'))),
    main, nav,   // U-174 (R2): nel DOM il contenuto viene prima della barra (la griglia la mette comunque in basso o a sinistra): il Tab entra nella pagina
    UI.scheda === 'altro' || UI.scheda === 'cerca' || UI.scheda === 'studio' || UI.scheda === 'oggi' || UI.scheda === 'biblioteca' || UI.scheda === 'progressi' ? null : lungo(h('button.fab', { 'aria-label': 'Nuovo', onclick: nuovo }, icona('piu', 26)), () => MenuLungo.nuovo(giornoNuovo()), 'Nuovo'),
  ]);

  conRami(r => r.dopo(app));
  if (!stessaScheda && fuoco && fuoco.zona === '.tabbar') ripristinaFuoco(app, fuoco);   // 09/12: cambiata sezione dalla barra con la tastiera, il fuoco resta sulla scheda
  if (stessaScheda) {
    ripristinaFuoco(app, fuoco);
    if (aperti.size) {
      const riapri = () => main.querySelectorAll<HTMLDetailsElement>('details:not([open])').forEach(d => { const k = chiaveDettagli(d); if (aperti.has(k)) { aperti.delete(k); d.open = true; } });
      riapri();
      // viste disegnate dopo (chunk caricati a richiesta, es. la matrice dei concetti): si guarda main per 2 s al massimo
      if (aperti.size && typeof MutationObserver !== 'undefined') {
        const oss = new MutationObserver(() => { riapri(); if (!aperti.size || !main.isConnected) oss.disconnect(); });
        oss.observe(main, { childList: true, subtree: true }); setTimeout(() => oss.disconnect(), 2000);
      }
    }
  }
  const griglia = app.querySelector('.gr-scroll');
  if (griglia) {
    if (scrollGriglia >= 0 && stessaScheda) griglia.scrollTop = scrollGriglia;
    // parte vicino all'ora attuale. 24/12: a mezzanotte e all'una la griglia parte dall'inizio, dove la prima ora scritta è a un'ora di distanza: se lo
    // spazio è più basso (telefono girato, testo grande) si scende di mezz'ora, così un'ora si vede sempre
    else griglia.scrollTop = Math.max(griglia.clientHeight < ORA_PX * 1.25 ? ORA_PX / 2 : 0, (Math.min(new Date().getHours(), 20) - 1.5) * ORA_PX);
  }
  if (stessaScheda) main.scrollTop = scrollMain;
  else Tocco.conta(main);
  // nei test automatici (navigator.webdriver) il chunk non si scarica da solo: non tocca i tempi degli altri E2E (f1 con l'orologio finto)
  if ((UI.scheda === 'oggi' || UI.scheda === 'studio') && (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto)) { const s = UI.scheda, nuova = !stessaScheda; setTimeout(() => conAiuti(() => Aiuti.dopo(s, nuova), true), 400); }   // redesign blocco 5: dopo il disegno, fuori dal budget dei tempi
  caricaChunk('oggi-pilota.js', () => typeof OggiPilota < 'u').then(() => OggiPilota.disegna(main), () => undefined);   // senza rete: resta il disegno di base   // D4: pilota di Oggi, posizione e ritorno
  if (inAltro || (UI.scheda === 'altro' && UI.altroSez)) attivaIndietroSwipe(main);
  else attivaScorriSezioni(main, schede.filter(([s]) => s === 'oggi' || s === 'altro' || !nascoste.includes(s)).map(x => x[0]));
}

/** v0.35: scorrendo col dito a destra/sinistra si passa alla sezione accanto (la pagina segue il dito). */
const ZONE_SENZA_SCORRI = 'input, textarea, select, canvas, [contenteditable], .mano-foglio, .mano-barra, .segmenti, .chips, .gr-scroll, .mese, .cal, .tabella, .scorre, .tessere, .carta, .foglio, input[type=range]';
function attivaScorriSezioni(main: HTMLElement, ordine: Scheda[]): void {
  const i = ordine.indexOf(UI.scheda);
  if (i < 0 || UI.scheda === 'cal') return; // il calendario usa lo scorrimento per cambiare periodo
  let x0 = 0, y0 = 0, dx = 0, attivo = false, deciso = false, scartato = false, t0 = 0;
  const pag = () => main.firstElementChild as HTMLElement | null;
  const scorribile = (el: Element | null): boolean => {
    for (; el && el !== main; el = el.parentElement) if (el.scrollWidth > el.clientWidth + 4 && getComputedStyle(el).overflowX !== 'visible') return true;
    return false;
  };
  main.addEventListener('touchstart', e => {
    const t = e.target as Element;
    scartato = e.touches.length > 1 || !!t.closest(ZONE_SENZA_SCORRI) || scorribile(t) || e.touches[0].clientX < 24;
    x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; dx = 0; attivo = false; deciso = false; t0 = performance.now();
  }, { passive: true });
  main.addEventListener('touchmove', e => {
    if (scartato) return;
    const mx = e.touches[0].clientX - x0, my = e.touches[0].clientY - y0;
    if (!deciso) { if (Math.abs(mx) < 10 && Math.abs(my) < 10) return; deciso = true; attivo = Math.abs(mx) > Math.abs(my) * 1.4; if (!attivo) return; }
    if (!attivo) return;
    dx = mx;
    const bordo = (dx > 0 && i === 0) || (dx < 0 && i === ordine.length - 1);
    const p = pag(); if (p) { p.style.transition = 'none'; p.style.transform = 'translateX(' + (bordo ? dx / 4 : dx * 0.6) + 'px)'; p.style.opacity = String(1 - Math.min(Math.abs(dx) / 900, .35)); }
  }, { passive: true });
  main.addEventListener('touchend', () => {
    if (!attivo) return;
    const p = pag(), vel = Math.abs(dx) / Math.max(1, performance.now() - t0);
    const j = i + (dx < 0 ? 1 : -1);
    if ((Math.abs(dx) > 90 || (vel > .5 && Math.abs(dx) > 40)) && j >= 0 && j < ordine.length) {
      if (p) { p.style.transition = 'transform .14s ease-in, opacity .14s'; p.style.transform = 'translateX(' + (dx < 0 ? -80 : 80) + 'px)'; p.style.opacity = '0'; }
      Tocco.clic(0.7);
      setTimeout(() => { if (ordine[j] === 'studio') UI.studioSub = null; if (ordine[j] === 'altro') UI.altroSez = null; vai(ordine[j]); }, 120);
    } else if (p) { p.style.transition = 'transform .3s var(--molla, ease), opacity .3s'; p.style.transform = ''; p.style.opacity = ''; }
  }, { passive: true });
}

/** v0.34: nelle sotto-pagine si torna indietro scorrendo dal bordo sinistro (come su iPhone). */
function attivaIndietroSwipe(el: HTMLElement): void {
  let x0 = -1, y0 = 0;
  el.addEventListener('touchstart', e => { const t = e.touches[0]; x0 = t.clientX < 28 ? t.clientX : -1; y0 = t.clientY; }, { passive: true });
  el.addEventListener('touchend', e => {
    if (x0 < 0) return;
    const t = e.changedTouches[0];
    if (t.clientX - x0 > 80 && Math.abs(t.clientY - y0) < 60) { if (UI.scheda === 'altro') UI.altroSez = null; vai('altro'); }
  }, { passive: true });
}

/** v0.34: una volta sola, dico dove sono finiti Promemoria e Note. */
function avvisoNovita(): void {
  if (navigator.webdriver) return; // nei test automatici niente finestre
  try {
    if (localStorage.getItem('imc-novita-035')) return;
    if (!Stato.tutti<Task>('task').length && !Stato.tutti<Nota>('nota').length) { localStorage.setItem('imc-novita-035', '1'); return; }
  } catch (_) { return; }
  chiedi('Nuova grafica', [{ testo: 'Ho capito', valore: 'ok' }], '• Scorri a destra o sinistra per cambiare sezione.\n• Tieni premuto un pulsante della barra, un esame o un piano: compaiono le scorciatoie.\n• Promemoria e Note sono in Altro e nei riquadri di Oggi.\n• Pagine a mano: due dita per ingrandire.')
    .then(() => { try { localStorage.setItem('imc-novita-035', '1'); } catch (_) { /* niente */ } });
}

/** 22/12: il cambio di giorno in un punto solo, per il controllo ogni 30 s (app aperta a mezzanotte) e per il ritorno in app. Vero se il
 *  giorno è cambiato: chi chiama ridisegna. Il Calendario passa a oggi solo se era sul giorno vecchio, non se ne guardavi un altro apposta. */
let giornoMostrato = ymd(new Date());
function cambioGiorno(): boolean {
  const k = ymd(new Date()); if (k === giornoMostrato) return false;
  if (ymd(UI.data) === giornoMostrato) UI.data = oggi();
  giornoMostrato = k; return true;
}

// ---------- Avvisi in-app (Livello 1 dei promemoria) ----------
// Controlla ogni 30 s cosa è "scattato" dall'ultimo controllo; all'apertura
// mostra anche ciò che è scattato mentre l'app era chiusa (ultime 12 ore).
function controllaAvvisi(): void {
  const CHIAVE = 'imc-ultimo-controllo';
  const adesso = Date.now();
  let ultimo = adesso - 60000;
  try { const v = parseInt(localStorage.getItem(CHIAVE) || '', 10); if (v) ultimo = Math.max(v, adesso - 12 * 3600000); } catch (_) { /* niente */ }
  try { localStorage.setItem(CHIAVE, String(adesso)); } catch (_) { /* niente */ }

  for (const o of occorrenzeTra(new Date(ultimo - 86400000), new Date(adesso + avantiAvvisi(3)))) {
    if (o.fine.getTime() < adesso) continue; // già finito: inutile avvisare
    for (const min of minutiAvvisi(o.ev)) {
      const scatto = o.inizio.getTime() - min * 60000;
      if (scatto > ultimo && scatto <= adesso) {
        const quando = stessoGiorno(o.inizio, new Date()) ? 'alle ' + hm(o.inizio) : dataRelativa(o.inizio).toLowerCase() + ' alle ' + hm(o.inizio);
        avviso('🔔 ' + o.ev.titolo + (o.ev.tuttoIlGiorno ? ' — ' + dataRelativa(o.inizio).toLowerCase() : ' — ' + quando), 0, () => apriEvento(o.ev, o));   // 20/12: fisso, come «Fine sessione» (un promemoria non si perde se non guardi lo schermo)
      }
    }
  }
  for (const t of Stato.tutti<Task>('task')) {
    if (t.fatto || !t.scadenza || t.scadenza.length <= 10) continue;
    const scatto = daDt(t.scadenza).getTime();
    if (scatto > ultimo && scatto <= adesso) avviso('☑️ ' + t.titolo + ' — scade adesso', 0, () => apriTask(t));   // 20/12: fisso, come i promemoria 🔔
  }
}

/** v0.58: scorciatoie del manifest (`?az=studia|aggiungi|ripassa`): un tocco dall'icona → azione. Poi pulisce l'indirizzo. */
function scorciatoiaAvvio(): void {
  let az = '', condiviso = '';
  try {
    const q = new URLSearchParams(location.search);
    az = q.get('az') || '';
    if (az === 'condividi') condiviso = q.get('text') || q.get('url') || q.get('title') || '';
  } catch (e) { console.warn('scorciatoia: indirizzo illeggibile', e); }
  if (!az) return;
  try { history.replaceState(null, '', location.pathname); } catch (e) { console.warn('scorciatoia: replaceState', e); }
  if (az === 'condividi') conStrumentiQuiz(() => CentroUI.apri(condiviso));
  else if (az === 'studia') conMotoreStudio(() => StudiaOraUI.studia(true));
  else if (az === 'aggiungi') apriNuovo();
  else if (az === 'ripassa') avviaCarte(undefined, 'Flashcard');
}
/** U-138 (R1, 06/12): migrazioni dei dati in un solo registro, eseguite prima del primo disegno (prima: a tempo, dopo il disegno,
 *  quindi la prima schermata poteva mostrare i dati non ancora migrati). Ognuna è idempotente; un errore non blocca l'avvio.
 *  Allegati.migra resta rimandata: sposta immagini (I/O pesante) e le viste leggono entrambe le forme.
 *  R1 allineamento (06/12): con un account (collegato, o dati che ne portano uno dopo «Esci soltanto») le migrazioni aspettano un sync
 *  riuscito. Un record creato qui prende updatedAt = ora e, se girasse prima di aver ricevuto i dati degli altri dispositivi, nell'unione
 *  batterebbe la stessa cosa già migrata e modificata altrove (innesti, appunti del giorno, materie). Dopo ogni sync riuscito rigirano. */
const MIGRAZIONI: [string, () => unknown][] = [
  ['note → appunti (v0.60 del giorno, D10 tutte)', () => Appunti.migraNote()],
  ['materie di base (v0.64.1)', () => Studio.migraMaterieBase()],
  ['pacchetti da Drive → innesti (v0.58.2)', () => ImportaDrive.migraVecchi()],
  ['titoli dei piani AI senza data ISO (U-057)', () => PianiAI.migraTitoli()],
  ['libro dei piani nati da un indice (25/12)', () => fissaLibri()],
  ['mappe delle pagine di versioni vecchie dei PDF (U-204)', () => sospendiMappeVecchie()],
  ['domande dei quiz creati in app in record propri (D5 a)', () => ArchivioQuiz.migra().catch(e => Registro.errore('avvio', e, 'avviso', ['domande dei quiz: migrazione rimandata']))],
];
/** U-204 resto: una mappa presa su una versione del PDF che non c'è più (anche arrivata da un altro dispositivo) si sospende. */
function sospendiMappeVecchie(): Promise<unknown> | void {
  const v = Stato.tutti<LibroRec>('libro').filter(l => !l.deleted && mappaVecchia(l));
  if (v.length) return caricaChunk('mappa-libro.js', () => typeof MappaLibro !== 'undefined')   // sospendi non usa MappaPagine
    .then(() => Promise.all(v.map(l => { const r = Stato.prendi<LibroRec>(l.id); return r && mappaVecchia(r) ? Stato.salva(MappaLibro.sospendi(r)) : null; })))
    .catch(e => Registro.errore('avvio', e, 'avviso', ['mappe delle pagine: sospensione rimandata']));
}
/** U-124: testo, title e colore dell'indicatore di sincronizzazione senza ridisegnare la schermata; false se non c'è. */
function aggiornaSyncInd(): boolean {
  const b = document.querySelector<HTMLElement>('.sync-ind'); if (!b) return false;
  const d = descrSync(); b.setAttribute('aria-label', d.testo); b.title = d.testo;
  const p = b.querySelector('.sync-pallino'); if (p) p.className = 'sync-pallino ' + d.cls;
  return true;
}
let syncRiuscito = false;
const migrazioniPronte = () => syncRiuscito || !Drive.stato.email && !Stato.esporta().some(r => (r as { acc?: string }).acc);
function eseguiMigrazioni(): void {
  if (migrazioniPronte()) for (const [nome, f] of MIGRAZIONI) try { f(); } catch (e) { Registro.errore('avvio', e, 'avviso', ['migrazione «' + nome + '» rimandata']); }
}
async function avvia(): Promise<void> {
  zonaAvvisi();   // U-067
  if (mascotteAccesa()) caricaChunk('mascotte.js', () => typeof Mascotte < 'u').catch(() => 0);   // 15/12 (utente): mascotte predefinita
  await Stato.carica(); await Privacy.finisci();
  eseguiMigrazioni();
  // U-005 (R1, 06/12): il ripiego non è più muto
  // R1 allineamento (06/12): ricontrollo allo scadere, l'archivio completo può essere tornato nel frattempo (DB.apri da Cattura)
  const dati = () => { UI.altroSez = 'dati'; vai('altro'); };
  if (DB.modo !== 'idb') setTimeout(() => DB.modo !== 'idb' && avviso(DB.modo === 'ls' ? '⚠ Archivio ridotto: questo browser non apre l’archivio completo. I dati restano qui, ma lo spazio è poco: esporta un backup.'
    : '⚠ Questa finestra non permette di salvare: le modifiche si perdono alla chiusura. Esporta un backup prima di uscire.', 0, dati, [{ testo: 'Backup', fn: dati }]), 800);
  if (DB.riassorbiti) setTimeout(() => avviso('Ho recuperato ' + DB.riassorbiti + (DB.riassorbiti === 1 ? ' dato salvato' : ' dati salvati') + ' nell’archivio ridotto.'), 1000);
  CopieLocali.avvia();   // P0-5 audit 17/12: copia giornaliera dei dati su questo dispositivo, anche senza Drive
  applicaTema();
  if (vuoleRami()) {
    const n = localStorage.getItem('imc-rami-su') || '';
    if (n === '11') spegniRami('due avvii a vuoto'); else { localStorage.setItem('imc-rami-su', n + 1); setTimeout(ramiVivi, 5000); document.addEventListener('visibilitychange', ramiVivi); }
  }
  if (vuoleRami()) await Promise.race([caricaChunk('rami.js', () => typeof Rami !== 'undefined').then(() => disegnata && disegnaDaDati(), () => 0), new Promise(ok => setTimeout(ok, 1500))]);
  const v = imp().vistaIniziale;
  if (v && v !== 'oggi') { UI.scheda = 'cal'; UI.vista = v; }
  document.addEventListener('input', e => { if ((e.target as Element).closest?.('main')) ultimoTasto = Date.now(); }, true);   // U-020
  Stato.ascolta(disegnaDaDati);
  document.addEventListener('imc-modale-chiuso', () => { if (daRidisegnare) queueMicrotask(() => { if (daRidisegnare && !visoreAperto()) disegnaDaDati(); }); });   // audit n. 8
  Ripassi.inizializza();
  Stato.pulisci(); // v0.17: lapidi vecchie del registro notifiche
  void Stato.snellisci(); // P8 (21/12): lapidi di oltre 30 giorni senza contenuto, il record intero nel cestino locale
  Stato.ascolta(() => { Ripassi.inizializza(); }); // v0.7: memoria per le schede fatte (anche da altri dispositivi)
  Stato.ascolta(Notifiche.programma); // v0.7: riallinea le notifiche sul telefono a ogni modifica
  // R1 allineamento: lo stato «ok» si legge una volta (una migrazione che salva rimette il sync in «attesa» e rientra qui)
  // U-124: un cambio di stato della sincronizzazione aggiorna solo l'indicatore in testata (prima: 2 ridisegni completi per ogni tocco
  // con Drive collegato, e altri 2 a ogni sincronizzazione). Tutto si ridisegna se cambia l'account, se l'indicatore compare o sparisce,
  // al primo sync riuscito (sblocca le migrazioni) e in Altro, che mostra lo stato di Drive.
  let driveVisto = Drive.stato.email + '|' + (Drive.stato.sync === 'spento');
  Drive.ascolta(() => {
    const ok = Drive.stato.sync === 'ok', primo = ok && !syncRiuscito; if (ok) { syncRiuscito = true; eseguiMigrazioni(); }
    const chi = Drive.stato.email + '|' + (Drive.stato.sync === 'spento'), tutto = primo || chi !== driveVisto || UI.scheda === 'altro' || !aggiornaSyncInd();
    driveVisto = chi;
    if (tutto && !document.querySelector('.foglio-sfondo')) disegnaDaDati();
    if (ok && !Spiega.attiva) Spiega.recuperaDaDrive();
  });
  attivaSimboli();
  Tocco.attiva();
  disegna();
  Sicuro.racconta();
  guardiaIndietro();   // U-144
  scorciatoiaAvvio();   // v0.58: scorciatoie PWA (tocco lungo sull'icona)
  setTimeout(() => { if (!document.querySelector('.foglio-sfondo')) Dominio.benvenuto(); }, 700);   // v0.64.5: onboarding ospite anche senza Drive
  setTimeout(() => { Allegati.migra().catch(e => console.warn('Allegati: migrazione rimandata', e)); }, 1500);   // v0.57 (A14)
  avvisoNovita();
  setTimeout(() => void dbAudio().then(d => { if (!d) return; const c = d.transaction('reg').objectStore('reg').getAll();   // K-02: registrazione salvata e mai trascritta
    c.onsuccess = () => { if (c.result.some(m => !m.agg)) avviso('🎙 Hai una lezione audio registrata e non ancora trascritta: la riprendi da un appunto con «🎙 Lezione audio».', 8000); }; }), 3000);
  setTimeout(() => { CreaQuiz.riprendiInterrotte().catch(e => console.warn('Quiz: ripresa rimandata', e)); void CreaQuiz.proseguiPiani();
    if (localStorage.getItem('imc-prepara-claude')) void caricaChunk('prepara-tutti.js', () => typeof PreparaTutti !== 'undefined').then(() => PreparaTutti.mostra(), () => undefined); }, 2500);   // 04/12 motore unico B2; 24/12 (N36): coda interrotta → «Riprendi»
  Drive.precarica();
  Timer.parti();
  Studio.caricaDalSito().then(() => Cattura.riprendiConsolidamenti()).catch(e => console.warn('Recupero quiz rimandato', e));
  if (Drive.collegato && navigator.onLine) Drive.sincronizza(false);
  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', applicaTema);

  // U-147 (R22): promemoria e notifiche dopo il primo fotogramma, non nello stesso compito del disegno
  requestAnimationFrame(() => setTimeout(() => {
    controllaAvvisi();
    setInterval(() => { controllaAvvisi(); if (cambioGiorno()) { fotografaEsami(); disegnaDaDati(); } }, 30000);
    setTimeout(fotografaEsami, 6000);   // dopo i pacchetti del sito e la prima sync
    Notifiche.programma();
  }, 0));
  // Al ritorno sull'app (es. dalla Home dell'iPhone) aggiorno giorno e avvisi.
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) return;
    controllaAvvisi();
    Timer.aggiorna();
    void Cattura.riprendiConsolidamenti();
    void CreaQuiz.proseguiPiani();   // U-034
    if (Drive.collegato) Drive.sincronizza(false);
    Notifiche.programma();
    cambioGiorno(); fotografaEsami();
    if (!document.querySelector('.foglio-sfondo')) disegna();
  });

  // Service worker: cache dell'app per l'uso offline (solo sul sito vero, non nell'anteprima).
  if ('serviceWorker' in navigator && location.protocol === 'https:' && document.querySelector('link[rel="manifest"]')) {
    navigator.serviceWorker.register('sw.js').then(reg => Aggiornamento.collega(reg, navigator.serviceWorker)).catch(() => { /* offline non disponibile */ });
  }
  // 14/12 fusione F1: dentro claude.ai le funzioni del visore (download, poi Claude e db) stanno nel chunk artefatto.js
  if (IN_ARTEFATTO) {
    caricaChunk('artefatto.js', () => typeof Artefatto !== 'undefined').catch(() => undefined);
    // 17/12 (154): nell'artefatto le voci sono quelle di Claude (tts), preparate dopo l'avvio; le voci offline restano alla PWA.
    setTimeout(() => claudeRuntime()?.use('tts').catch(() => undefined), 2000);
  }
  // Chiedo al browser di non cancellare i dati locali quando lo spazio scarseggia.
  try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist(); } catch (_) { /* niente */ }
}

/**
 * v0.50 → v0.58.5: nuova versione del service worker pronta.
 * - All'avvio a freddo (worker già in attesa, nessun timer, nessun foglio/visore aperto) si aggiorna da sola.
 * - Altrimenti: puntino sull'icona Altro + riga «Aggiornamento pronto · Aggiorna» in Altro. Mai un banner fisso (U2).
 * - Se il worker in attesa ha la stessa VERSIONE già in esecuzione non si propone nulla (B1).
 * Il tocco manda 'salta' al worker in attesa; al cambio di controller si ricarica (una volta sola).
 * Prima installazione (nessun controller): niente.
 * 23/12 (foto dell'utente: iPad fermo a una versione di due giorni prima): iPadOS tiene l'app in memoria e la riapre senza ricaricarla, quindi il
 * browser non cercava mai la versione nuova. Ora si cerca al ritorno sull'app (al massimo ogni 30 min) e a mano da Altro; dopo 5 min via, se l'app è libera, entra da sola.
 */
const Aggiornamento = (() => {
  let passata: (() => void) | null = null;   // la versione nuova è già attiva, ma qui c'era un lavoro in corso
  let inAttesa: ServiceWorker | null = null, chiesto: ServiceWorker | null = null, nuova = '', ricaricato = false, controllo = 0, registro: ServiceWorkerRegistration | null = null;
  /** Versione del worker in attesa ('' se non risponde: worker vecchio → si tratta come diversa). */
  function versioneDi(w: ServiceWorker): Promise<string> {
    return new Promise(ok => {
      const t = setTimeout(() => ok(''), 1500);
      try {
        const c = new MessageChannel();
        c.port1.onmessage = e => { clearTimeout(t); ok(String(e.data || '')); };
        w.postMessage('versione?', [c.port2]);
      } catch (e) { console.warn('Aggiornamento: versione non leggibile', e); clearTimeout(t); ok(''); }
    });
  }
  /** C'è qualcosa di aperto o di scritto, che si vede: mai i lavori in sottofondo (Privacy.primaDiUnire lo dice all'utente, che deve poterlo chiudere). Un testo scritto e non salvato vale anche se il tocco ha tolto il cursore dal campo (N34). */
  const aperto = (): boolean => !!document.querySelector('.foglio-sfondo, .visore, dialog[open]') || Array.from(document.querySelectorAll<HTMLTextAreaElement>('textarea, .rapido')).some(x => x.value);
  function libero(): boolean { return !Timer.attivo() && !Schermo.occupato() && !Stato.nonSalvati && !aperto() && !document.querySelector('.audio-pillola:not([data-prepara-pillola])') && !document.activeElement?.matches('input, textarea, [contenteditable]'); }
  /** Il passaggio che parte da solo. Fino alla ricarica (circa 1 s) i tocchi sono fermi: quello che si scrivesse andrebbe perso.
   *  Con un'altra finestra dell'app aperta il worker risponde «no» (la ricarica toccherebbe anche quella): resta «Aggiorna» in Altro. */
  function daSola(w: ServiceWorker, v: string): void {
    const ferma = (si: boolean) => { document.body.inert = si; }, t = setTimeout(() => ferma(false), 5000), c = new MessageChannel();
    c.port1.onmessage = () => { clearTimeout(t); ferma(false); mostra(w, v); };
    ferma(true); w.postMessage('salta-se-solo', [c.port2]);
  }
  function mostra(w: ServiceWorker, v: string): void {
    inAttesa = w; nuova = v; puntino();
    if (UI.scheda === 'altro' && !UI.altroSez && !document.querySelector('.agg-pronto') && !document.querySelector('.foglio-sfondo, .visore')) disegna();
  }
  function puntino(): void {
    const r = rami(); if (r) return r.punto();
    const tab = Array.from(document.querySelectorAll<HTMLElement>('.tabbar button')).find(b => b.querySelector('.tab-eti')?.textContent === 'Altro');
    const ico = tab && tab.querySelector('.tab-ico');
    if (ico && !ico.querySelector('.punto-agg, .badge')) ico.appendChild(h('span.punto-agg', { title: 'Aggiornamento pronto' }));
    if (tab) tab.setAttribute('aria-label', 'Altro · aggiornamento pronto');
  }
  async function segnala(reg: ServiceWorkerRegistration, freddo: boolean): Promise<void> {
    const w = reg.waiting; if (!w || w === inAttesa || w === chiesto) return;
    chiesto = w; const n = ++controllo;
    const v = await versioneDi(w);
    if (n !== controllo || reg.waiting !== w) return;
    if (v && v.split('+')[1] === BUILD) return;   // R21 U-170: stessa build = nulla da proporre (prima confrontava due cose diverse, mai uguali)
    if (freddo && libero()) daSola(w, v); else mostra(w, v);
  }
  function collega(reg: ServiceWorkerRegistration, sw: { controller: ServiceWorker | null; addEventListener(t: string, f: () => void): void }, ricarica: () => void = () => location.reload()): void {
    if (!sw.controller) {   // prima installazione: il controllo arriva dopo; da lì in poi gli aggiornamenti si cercano come sempre
      let fatto = false; sw.addEventListener('controllerchange', () => { if (!fatto && sw.controller) { fatto = true; collega(reg, sw, ricarica); } });
      return;
    }
    registro = reg; let vista = Date.now(), via = 0;
    document.addEventListener('visibilitychange', () => {
      const ora = Date.now(); if (document.hidden) { via = ora; return; }
      if (inAttesa && inAttesa === reg.waiting && ora - via > 3e5 && libero()) { daSola(inAttesa, nuova); return; }
      if (ora - vista > 18e5) { vista = ora; void reg.update().catch(() => { vista = 0; }); }   // senza rete: si riprova al ritorno dopo
    });
    // N34 (D): «Aggiorna» toccato in un'altra scheda non interrompe il lavoro di questa. Resta la frase; i moduli nuovi li ferma caricaChunk
    const passa = () => { if (ricaricato) return; if (Schermo.occupato()) { passata = passa; avvisaBuild(); return; } ricaricato = true; ricarica(); };
    sw.addEventListener('controllerchange', passa);
    if (reg.waiting) segnala(reg, true);
    reg.addEventListener('updatefound', () => {
      const nw = reg.installing;
      if (nw) nw.addEventListener('statechange', () => { if (nw.state === 'installed') segnala(reg, false); });
    });
  }
  /** R21 U-170: « (v0.83.0 → v0.84.0)»; stessa versione dell'app ma build nuova: « (v0.84.0, correzioni)»; worker vecchio che manda solo l'id: niente. */
  function etichetta(v: string): string {
    const app = v.includes('+') ? v.split('+')[0] : '';
    return !app ? '' : app === VERSIONE ? ' (v' + VERSIONE + ', correzioni)' : ' (v' + VERSIONE + ' → v' + app + ')';
  }
  /** Riga per la pagina Altro (null se non c'è nulla da aggiornare). */
  function riga(): HTMLElement | null {
    if (!inAttesa) return null;
    const w = inAttesa;
    return h('div.card.agg-pronto', null,
      h('div.voce-titolo', null, 'Aggiornamento pronto' + etichetta(nuova)),
      h('div.tenue.piccolo', null, "L'app si riapre in un attimo; i dati restano dove sono."),
      h('div.bottoni', null, h('button.btn', { onclick: () => passata ? passata() : w.postMessage('salta') }, 'Aggiorna')));
  }
  /** «Cerca aggiornamenti» in Altro (null senza app installata): dice sempre com'è andata. */
  function cerca(): HTMLElement | null {
    const reg = registro; if (!reg) return null;
    return h('button.btn-testo.agg-cerca', { type: 'button', onclick: async function (this: HTMLButtonElement) {
      const di = (t: string) => { this.textContent = t; }; this.disabled = true; di('Cerco…');
      try {
        await reg.update(); const w = reg.installing;
        if (w) { di('Scarico…'); await new Promise<void>((si, no) => w.addEventListener('statechange', () => w.state === 'installed' || w.state === 'activated' ? si() : w.state === 'redundant' ? no() : undefined)); }
        if (reg.waiting) { chiesto = null; await segnala(reg, false); }
        di(inAttesa ? 'Pronto: tocca «Aggiorna»' : 'Hai già l’ultima versione');
      } catch (_) { di('Non riuscito: riprova con internet'); }
      this.disabled = false;
    } }, 'Cerca aggiornamenti');
  }
  return { collega, libero, aperto, riga, cerca, etichetta, pronto: () => !!inAttesa };
})();

avvia().catch(async err => {
  // U-045/U-046: niente più schermata morta: si può riprovare, salvare una copia dei dati e segnalare
  const app = document.getElementById('app')!, msg = String(err && err.message || err);
  Registro.errore('avvio', err);
  const z = await Sicuro.riparti().catch(() => ({ l: [] as Rec[], insieme: false })); if (!z) return; const l = z.l;   // R2: riparte senza il record colpevole
  app.textContent = '';
  app.appendChild(h('div.pagina', null, h('div.card.vista-guasta', { role: 'alert' },
    h('h2', null, 'L’app non è riuscita ad avviarsi'),
    l.length ? h('p', null, Sicuro.sospetti(l, z.insieme) + '. Se lo metti da parte resta su Drive e nel backup.' + Sicuro.zitti(l)) : null,
    h('p', null, 'Di solito è un dato danneggiato. Prima di tutto salva una copia dei tuoi dati, poi riprova.'),
    h('p.tenue.piccolo', null, 'Errore di avvio: ' + msg.slice(0, 200)),
    h('div.bottoni', null,
      l.length ? h('button.btn', { onclick: () => void Sicuro.senzaDi(l) }, 'Metti da parte e riapri') : null,
      h('button.btn' + (l.length ? '.neutro' : ''), { onclick: () => location.reload() }, 'Riprova'),
      h('button.btn.neutro', { onclick: scaricaDatiEmergenza }, 'Scarica una copia dei dati'),
      h('button.btn.neutro', { onclick: () => navigator.clipboard.writeText(Registro.testo()).then(() => avviso('Registro copiato: incollalo nel messaggio.'), () => avviso('Non riesco a copiarlo.')) }, 'Copia il registro')))));   // accorgimento 6
});
