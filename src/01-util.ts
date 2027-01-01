// ============================================================
// 01-util.ts — Utilità di base: DOM, date, id, markdown.
// NOTA ARCHITETTURA: niente moduli/import. Tutti i file in src/ sono
// "script" globali, compilati da tsc e concatenati in ordine di nome
// (vedi build.mjs) in un unico app.js. Zero dipendenze esterne.
// ============================================================

type Figlio = Node | string | number | null | undefined | false | Figlio[];

/** Intervento C (14/12): memoria del dispositivo piena? Safari e Chrome: QuotaExceededError (codice 22); Firefox: NS_ERROR_DOM_QUOTA_REACHED (1014).
 *  26/12, su un disco da 60 MB riempito davvero: con un record grande Chrome risponde DataError «Failed to write blobs (IOError)». */
function memoriaPiena(e: unknown): boolean { const x = e as { name?: string; code?: number; message?: string } | null; return !!x && (/write blobs/.test(x.message || '') || x.name === 'QuotaExceededError' || x.name === 'NS_ERROR_DOM_QUOTA_REACHED' || x.code === 22 || x.code === 1014); }
let pienaDetta = 0;
/** Se `e` è «memoria piena» lo dice (al massimo una volta al minuto), con «Apri» verso lo spazio in Dati e backup; `cosa` = ciò che non si è salvato.
 *  26/12 (frase approvata dall'utente): solo per le modifiche, che restano in memoria e si riscrivono da sole appena c'è spazio; PDF, foto e audio no. */
function segnalaPiena(e: unknown, cosa: string): boolean {
  if (!memoriaPiena(e)) return false;
  indexedDB.deleteDatabase('imc-chat');   // 26/12: le chat salvate con Wind cedono il posto alle modifiche, che si ritentano da sole
  const mod = cosa === 'le modifiche';   // si rivede a ogni tentativo fallito: chi toccava «Apri» e tornava senza aver liberato spazio non lo vedeva più per un minuto
  if ((mod || Date.now() - pienaDetta > 60000) && typeof avviso === 'function') { pienaDetta = Date.now(); avviso('Memoria del dispositivo piena: non riesco a salvare qui ' + cosa + '.' + (mod ? ' Non chiudere l\'app. Libera spazio e torna qui: si salvano da sole.' : ''), 0, () => { UI.altroSez = 'dati'; vai('altro'); }); }
  return true;
}

/** Crea un elemento: h('div.card.big', {onclick: fn}, figli...) */
function h(tag: string, attrs?: Record<string, any> | null, ...figli: Figlio[]): HTMLElement {
  const parti = tag.split('.');
  const el = document.createElement(parti[0] || 'div');
  if (parti.length > 1) el.className = parti.slice(1).join(' ');
  if (attrs) {
    for (const k in attrs) {
      const v = attrs[k];
      if (v == null || v === false) continue;
      if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2).toLowerCase(), v);
      else if (k === 'style' && typeof v === 'object') {
        for (const p in v) {
          if (p.startsWith('--')) el.style.setProperty(p, v[p]);
          else (el.style as any)[p] = v[p];
        }
      } else if (k === 'class') el.className += (el.className ? ' ' : '') + v;
      else if (k in el && k !== 'list' && k !== 'style') (el as any)[k] = v;
      else el.setAttribute(k, v === true ? '' : String(v));
    }
  }
  aggiungi(el, figli);
  return el;
}

function aggiungi(el: Node, figli: Figlio[]): void {
  for (const f of figli) {
    if (f == null || f === false) continue;
    if (Array.isArray(f)) aggiungi(el, f);
    else if (f instanceof Node) el.appendChild(f);
    else el.appendChild(document.createTextNode(String(f)));
  }
}

function svuota(el: Element): void { while (el.firstChild) el.removeChild(el.firstChild); }
/** R6 U-040 (07/12): HTML di terzi (quiz) in un iframe sandbox. Non più srcdoc: un documento srcdoc eredita la CSP dell'app
 *  e la costringeva a 'unsafe-inline'. L'iframe apre quiz-host.html (CSP sua: script inline sì, rete no), che riceve l'HTML
 *  qui sotto con postMessage e lo scrive al posto di sé. contentWindow resta lo stesso: chi ascolta i messaggi del quiz non cambia. */
function iframeQuiz(sel: string, attrs: Record<string, any>, html: string): HTMLIFrameElement {
  const fr = h(sel, { ...attrs, src: 'quiz-host.html' }) as HTMLIFrameElement;
  const pronto = (e: MessageEvent) => {
    if (e.source !== fr.contentWindow || !e.data || e.data.imc !== 'host-pronto') return;
    fine(); fr.contentWindow!.postMessage({ imc: 'host-html', html }, '*');
  };
  const fine = () => { window.removeEventListener('message', pronto); clearTimeout(t); };
  const t = setTimeout(fine, 60000);   // iframe mai caricato o tolto prima: niente ascoltatori appesi
  window.addEventListener('message', pronto);
  return fr;
}
/** U-020 (R3): campo che salva con Invio. Si svuota PRIMA di salvare: il ridisegno che segue rimette nel campo nuovo il valore
 *  del campo con il fuoco, e prima ci rimetteva il testo appena salvato («primo» + «secondo» = «primosecondo»). */
function invioSalva(fn: (testo: string) => void): (e: KeyboardEvent) => void {
  return e => { const c = e.target as HTMLInputElement, t = c.value.trim(); if (e.key !== 'Enter' || !t) return; e.preventDefault(); c.value = ''; fn(t); };
}

/** Impronta corta di un testo (djb2): serve a capire se un dato è cambiato, non è crittografica. */
function impronta(s: string): string { let x = 5381; for (let i = 0; i < s.length; i++) x = ((x << 5) + x + s.charCodeAt(i)) | 0; return (x >>> 0).toString(36); }
function uid(): string {
  try { return crypto.randomUUID(); } catch (_) { /* vecchi browser */ }
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => {
    const r = (Math.random() * 16) | 0;
    return (c === 'x' ? r : (r & 3) | 8).toString(16);
  });
}

// ---------- Date ----------
// Le date sono salvate come stringhe "orario a muro" locali (Europe/Rome sul
// tuo iPhone/PC): 'YYYY-MM-DD' oppure 'YYYY-MM-DDTHH:mm'. Niente fusi/UTC:
// un impegno alle 15:00 resta alle 15:00.

const pad2 = (n: number) => String(n).padStart(2, '0');
/** U-177: «1 carta», «3 carte» (prima «1 carte», «1 sezioni»). */
function plurale(n: number, uno: string, tanti: string): string { return n + ' ' + (n === 1 ? uno : tanti); }
function ymd(d: Date): string { return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()); }
function hm(d: Date): string { return pad2(d.getHours()) + ':' + pad2(d.getMinutes()); }
function dtStr(d: Date): string { return ymd(d) + 'T' + hm(d); }
function daYmd(s: string): Date { const p = s.slice(0, 10).split('-').map(Number); return new Date(p[0], p[1] - 1, p[2]); }
function daDt(s: string): Date {
  const d = daYmd(s);
  if (s.length > 10) { const t = s.slice(11).split(':').map(Number); d.setHours(t[0] || 0, t[1] || 0, 0, 0); }
  return d;
}
function piuGiorni(d: Date, n: number): Date { return new Date(d.getFullYear(), d.getMonth(), d.getDate() + n, d.getHours(), d.getMinutes()); }
function piuMinuti(d: Date, n: number): Date { return new Date(d.getTime() + n * 60000); }
function inizioGiorno(d: Date): Date { return new Date(d.getFullYear(), d.getMonth(), d.getDate()); }
/** U-015: minuti d'orologio. +1440 è la stessa ora del giorno dopo anche il giorno del cambio d'ora (con i ms sarebbe un'ora prima o dopo). */
function piuMinutiOrologio(d: Date, n: number): Date { return new Date(d.getFullYear(), d.getMonth(), d.getDate(), d.getHours(), d.getMinutes() + n, d.getSeconds()); }
/** U-015: minuto d'orologio di d nel giorno (0 se prima, 1440 se dopo): la griglia ha 24 righe d'orologio anche il giorno di 23 o 25 ore. */
function minutoDelGiorno(d: Date, giorno: Date): number {
  const g = inizioGiorno(giorno); if (d <= g) return 0; if (d >= piuGiorni(g, 1)) return 1440;
  return d.getHours() * 60 + d.getMinutes() + d.getSeconds() / 60;
}
/** Lunedì della settimana di d (la settimana parte di lunedì). */
function lunedi(d: Date): Date { const g = (d.getDay() + 6) % 7; return piuGiorni(inizioGiorno(d), -g); }
function stessoGiorno(a: Date, b: Date): boolean { return ymd(a) === ymd(b); }
function oggi(): Date { return inizioGiorno(new Date()); }

// v0.17: i formattatori si creano una volta sola per combinazione di opzioni (crearli è costoso)
const FORMATI = new Map<string, Intl.DateTimeFormat>();
function fmt(d: Date, o: Intl.DateTimeFormatOptions): string {
  const k = JSON.stringify(o);
  let f = FORMATI.get(k);
  if (!f) { f = new Intl.DateTimeFormat('it-IT', o); FORMATI.set(k, f); }
  return f.format(d);
}
const GIORNI_BREVI = ['lun', 'mar', 'mer', 'gio', 'ven', 'sab', 'dom'];
function maiuscola(s: string): string { return s.charAt(0).toUpperCase() + s.slice(1); }
function dataLunga(d: Date): string { return maiuscola(fmt(d, { weekday: 'long', day: 'numeric', month: 'long' })); }
function dataBreve(d: Date): string { return fmt(d, { weekday: 'short', day: 'numeric', month: 'short' }); }
/** "Oggi", "Domani", "Ieri" oppure data breve, contati da `da` (adesso; per una notifica, da quando suona). */
function dataRelativa(d: Date, da = new Date()): string {
  const diff = Math.round((inizioGiorno(d).getTime() - inizioGiorno(da).getTime()) / 86400000);
  if (diff === 0) return 'Oggi';
  if (diff === 1) return 'Domani';
  if (diff === -1) return 'Ieri';
  return dataBreve(d);
}

// ---------- Markdown minimale (sicuro: prima escape, poi sostituzioni) ----------
function esc(s: string): string {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');   // v0.57: anche ' (attributi tra apici singoli)
}
function mdInline(s: string): string {
  return esc(s)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/\*([^*]+)\*/g, '<em>$1</em>')
    .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
}
function md(src: string): string {
  const out: string[] = [];
  let lista = false;
  for (const riga of src.split('\n')) {
    const li = /^\s*[-*]\s+(.*)$/.exec(riga);
    if (li) { if (!lista) { out.push('<ul>'); lista = true; } out.push('<li>' + mdInline(li[1]) + '</li>'); continue; }
    if (lista) { out.push('</ul>'); lista = false; }
    const t = /^(#{1,3})\s+(.*)$/.exec(riga);
    if (t) out.push('<h' + (t[1].length + 2) + '>' + mdInline(t[2]) + '</h' + (t[1].length + 2) + '>');
    else if (riga.trim() === '') out.push('<div class="md-sp"></div>');
    else out.push('<p>' + mdInline(riga) + '</p>');
  }
  if (lista) out.push('</ul>');
  return out.join('');
}

/** R6 (U-127): solo indirizzi http(s) nei link e nelle immagini che vengono da contenuti importati (quiz, tabelle, carte, allegati).
 *  Tutto il resto (javascript:, data:, vbscript:, caratteri di controllo davanti) diventa ''. */
function urlSicuro(u: unknown): string {
  const s = String(u == null ? '' : u).trim();
  return /^https?:\/\/[^\s]/i.test(s) && !/[\u0000-\u001f]/.test(s) ? s : '';
}

/** v0.37: SVG «puliti» prima di metterli nella pagina: niente script, eventi on*, link javascript:, oggetti incorporati.
 *  R6 (U-126): niente <style> (fogli con @import o url() verso l'esterno, regole che restano nella pagina) e niente url() esterni negli attributi. */
const SVG_PULITI = new Map<string, string>();
function svgSicuro(svg: string): string {
  if (!svg) return '';
  const c = SVG_PULITI.get(svg); if (c !== undefined) return c;
  let out = '';
  try {
    // parser HTML (tollerante come innerHTML): lo stesso albero che il browser costruirebbe
    const doc = new DOMParser().parseFromString('<body>' + svg, 'text/html'), r = doc.body.firstElementChild as Element | null;
    if (r && r.nodeName.toLowerCase() === 'svg' && doc.body.children.length === 1) {
      r.querySelectorAll('script,style,foreignObject,iframe,object,embed,use[href^="http"],animate,set').forEach(n => n.remove());
      for (const el of [r, ...Array.from(r.querySelectorAll('*'))]) for (const a of Array.from(el.attributes)) {
        const n = a.name.toLowerCase(), v = a.value.trim().toLowerCase();
        if (n.startsWith('on') || ((n === 'href' || n === 'xlink:href' || n === 'src') && !(v.startsWith('#') || v.startsWith('data:image/')))
          || /url\s*\((?!\s*['"]?\s*#)/.test(v) || v.includes('@import')
          || v.includes('\\') || /(?:image(?:-set)?|cross-fade|element|src)\s*\(/.test(v)) el.removeAttribute(a.name);   // v0.80.1: escape CSS (u\72l) e image-set() aggiravano url(
      }
      out = r.outerHTML;
    }
  } catch (_) { out = ''; }
  SVG_PULITI.set(svg, out); return out;
}

/** Mescola in modo uniforme (Fisher–Yates); sort con Math.random è sbilanciato. */
function mescolaU<T>(a: T[]): T[] { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }

/** Normalizza per la ricerca: minuscole e senza accenti. */
function norm(s: string): string { return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
/** U-181 (R22): `norm` del testo di un record, ricalcolato solo se il testo cambia (Cerca e Note a ogni tasto).
 *  Il confronto è sul testo grezzo, non su updatedAt: sempre giusto anche per record modificati senza salvarli. */
const NORM_REC = new Map<string, { t: string; n: string }>();
function normRec(chiave: string, testo: string): string {
  const c = NORM_REC.get(chiave); if (c && c.t === testo) return c.n;
  const n = norm(testo); NORM_REC.set(chiave, { t: testo, n }); return n;
}

/** 26/12 (6g.1.be): chi riceve a pezzi non ha un limite di durata: si ferma dopo un minuto (60-70 s) senza un byte. Conta battiti da 10 s e non un timer solo: il telefono in tasca ferma
 *  i timer, e al ritorno uno di 60 s scattava prima che arrivassero i byte in coda; così una pausa, anche di un'ora, vale un battito. */
function battito(): { signal: AbortSignal; vivo: () => void; basta: () => void } {
  const ab = new AbortController(), t = setInterval(() => { if (++n > 6) { basta(); ab.abort(new DOMException('', 'TimeoutError')); } }, 1e4), basta = () => clearInterval(t); let n = 0;
  return { signal: ab.signal, vivo: () => { n = 0; }, basta };
}
/** Una richiesta finita per tempo scaduto (il Safari vecchio dice AbortError). */
const scaduta = (e: unknown): boolean => /^(Timeout|Abort)Error$/.test((e as Error)?.name || '');
/** 25/12: l'avviso delle modifiche perse mentre un'altra finestra cancellava i dati: lo chiude solo chi lo legge. */
const PERSE = '[data-testo*="da un’altra finestra"]';
/** U-204: un PDF del libro ha avuto una versione nuova dopo la lettura dell'indice. */
const versioneDopo = (l: LibroRec): boolean => l.pdf.some(p => (p.precedenti?.[0]?.quando || 0) > (l.indiceIl || 0));
/**
 * U-204: la mappa delle pagine è stata presa su un PDF che ora ha un'altra versione (firma `mappaPer`; i record senza firma
 * usano l'ora della lettura dell'indice). Un id o una versione che allora non si conoscevano non contano come cambiati; un PDF aggiunto dopo neppure.
 */
const mappaVecchia = (l: LibroRec): boolean => !!l.mappa?.tratti.length
  && (l.mappaPer ? l.mappaPer.some(([n, i, v]) => l.pdf.some(p => p.nome === n && (!!i && (p.id || '') !== i || !!v && (p.versione || '') !== v))) : versioneDopo(l));
/** U-204: indice letto su una versione vecchia, oppure mappa ancora della versione vecchia (prima che la migrazione la sospenda). */
const indiceVecchio = (l: LibroRec): boolean => !!(l.indice || []).length && versioneDopo(l) || mappaVecchia(l);
/** Una lista di un record che può essere rovinata (null, numero, testo, voci vuote): sempre un elenco di voci vere. */
const elencoDi = <T>(x: T[] | null | undefined): T[] => Array.isArray(x) ? x.filter(y => !!y) : [];
const delDispositivo = (id?: string): boolean => String(id).startsWith('locale-');
/** 24/12 (6g.1.aa): un PDF del dispositivo sostituito quando la versione nuova ereditava `drive` da quella vecchia: la copia può non essere la sua. Le voci senza `nome` sono di allora.
 *  Dubbia anche quella che risulta pure di una versione vecchia: succede unendo un libro riparato con uno, più recente, che non lo era. */
const copiaDubbia = (p: PdfLibro): boolean => !!p.drive && delDispositivo(p.id) && elencoDi(p.precedenti).some(v => delDispositivo(v.id) && !v.nome || v.drive === p.drive);
/** U-204: lo stesso PDF in un'altra versione (id o versione diversi da quelli noti): la vecchia va in `precedenti` (max 5). */
const versioneCambiata = (v: PdfLibro, pdf: PdfLibro): boolean => !!(v.id || v.versione) && (v.id !== pdf.id || v.versione !== pdf.versione);
/** 24/12: la voce in `precedenti` di un PDF sostituito, con la sua copia su Drive (prima si perdeva); una copia dubbia non è detto che sia sua. */
const versioneDi = (p: PdfLibro, quando: number): NonNullable<PdfLibro['precedenti']>[number] => ({ id: p.id, versione: p.versione, pagine: p.pagine, quando, nome: p.nome, ...(p.drive && !copiaDubbia(p) ? { drive: p.drive } : {}) });
/**
 * U-204: PDF del libro in un'altra versione (stesso nome): la vecchia va in `precedenti` (max 5) e `indicePdf` segue il file
 * (prima restava l'id della versione vecchia: la misura e il piano leggevano il PDF di prima). `cambia`: almeno uno è cambiato.
 * 24/12: ciò che descrive il FILE vecchio (versione, copia su Drive, data, byte, figure, pagine) non passa al nuovo. Prima `drive` restava: la versione nuova
 * sembrava già copiata, non andava mai su Drive e gli altri dispositivi aprivano la vecchia. Restano nome e posto nel libro (`segmentoDa`).
 * Usata da «Aggiungi» della Biblioteca (Biblioteca.unisci) e da «Collega o aggiorna i PDF da Drive» (Studia › fonti).
 */
function conVersioni(l: LibroRec, nuovi: PdfLibro[], quando: number): { l: LibroRec; cambia: boolean } {
  let cambia = false, indicePdf = l.indicePdf;
  const pdf = l.pdf.map(v => {
    const n = nuovi.find(p => p.nome === v.nome); if (!n) return v;
    if (!versioneCambiata(v, n)) return { ...v, ...n };
    cambia = true; if (indicePdf && indicePdf === v.id) indicePdf = n.id;
    const { drive: _d, driveModificato: _m, byte: _b, figure: _f, pagine: _p, versione: _v, ...posto } = v, prima = v.precedenti || [], suo = (x: PdfLibro | NonNullable<PdfLibro['precedenti']>[number]) => x.id === n.id && x.versione === n.versione;
    const r: PdfLibro = { ...posto, ...n, precedenti: [versioneDi(v, quando), ...prima.filter(x => !suo(x))].slice(0, 5) }, torna = prima.find(suo)?.drive;
    for (const c of ['drive', 'byte', 'figure'] as const) if (r[c] === v[c]) delete r[c];   // «Collega da Drive» parte dal record di prima
    if (torna) r.drive = torna;   // si torna a una versione di prima: la sua copia su Drive c'è già
    return r;
  });
  return { l: { ...l, pdf, ...(indicePdf ? { indicePdf } : {}) }, cambia };
}
const AVVISO_VERSIONE = '⚠️ È arrivata una versione nuova di un PDF: l’indice è ancora della versione precedente. Estrai di nuovo l’indice.';

/** 11/12 (allineamento della coda quiz): schermo acceso (Screen Wake Lock) condiviso da coda quiz, registrazione e simulazioni.
 *  `tieni(chi)` lo chiede, `tieni(chi, false)` lo lascia: l'ultimo che lascia lo rilascia. Il sistema lo toglie quando l'app va in
 *  sottofondo: al ritorno si richiede da solo. Senza supporto (o rifiutato) non cambia nulla.
 *  24/12 (N34): è anche il segno unico «lavoro in corso»: finché qualcuno tiene lo schermo (`occupato()`) l'app non si ricarica da sola.
 *  `durante(lavoro)` lo tiene fino alla fine del lavoro, riuscito o no (PDF aggiunti, copia su Drive, «Prepara per Claude»). */
const Schermo = (() => {
  const chi = new Set<string>(); let lavori = 0, blocco: Promise<any> | null = null;
  function tieni(c?: string, si = true): void {
    if (c) { if (si) chi.add(c); else chi.delete(c); }
    const wl = typeof navigator !== 'undefined' && (navigator as any).wakeLock, vecchio = blocco; if (!wl) return;
    if (!chi.size) { blocco = null; vecchio?.then(b => b && b.release()).catch(e => console.warn('Schermo: rilascio', e)); return; }
    if (!document.hidden) blocco = (vecchio || Promise.resolve(null)).then(b => b && !b.released ? b : wl.request('screen')).catch(e => { console.warn('Schermo: acceso non concesso', e); return null; });
  }
  if (typeof document !== 'undefined') document.addEventListener('visibilitychange', () => { if (!document.hidden && chi.size) tieni(); });
  const durante = <T>(p: Promise<T>): Promise<T> => { const c = 'lavoro' + ++lavori; tieni(c); return p.finally(() => tieni(c, false)); };
  /** 24/12 (N40, video dell'utente: iPad, app chiusa 3 s dopo un'aggiunta, con «Prepara tutti» al lavoro e un PDF grande da copiare). Un PDF pesante alla volta in tutta l'app, anche fra
   *  due schede: copia e preparazione prendono lo stesso lucchetto, che si libera anche dopo un errore. Così due copie dello stesso libro non partono mai insieme (online: 2 file su Drive). WebKit, PDF da 160 MB, il caso del video: pagina 916–1.224 → 715–730 MB. */
  let coda: Promise<unknown> = Promise.resolve();
  const turno = <T>(f: () => Promise<T>): Promise<T> => { if (navigator.locks) return navigator.locks.request('imc-pdf-pesante', f) as Promise<T>; const r = coda.then(f); coda = r.catch(() => undefined); return r; };
  return { tieni, durante, turno, occupato: () => chi.size > 0 };
})();

/** 17/12 (foto dell'utente da iPad: «Failed to execute 'transaction' on 'IDBDatabase': The database connection is closing»):
 *  iOS e iPadOS chiudono le connessioni IndexedDB quando l'app va in secondo piano o il sistema libera memoria, e la connessione
 *  tenuta in cache risponde così a ogni transaction(). idbViva la prova con una transazione vuota; idbCache la riapre da sé. */
function idbViva(d: IDBDatabase, st: string): boolean {
  try { d.transaction(st); return true; } catch (e) { const x = e as { name?: string; message?: string }; return !(x && (x.name === 'InvalidStateError' || /connection is clos|connection .*lost/i.test(String(x.message || '')))); }
}
function idbCache<T extends IDBDatabase | null>(apri: () => Promise<T>, st: string): () => Promise<T> {
  let p: Promise<T> | null = null;
  const nuova = (): Promise<T> => {
    // 26/12 (6g.1.bp): anche null è un'apertura fallita, e la volta dopo si riprova: restava per tutta la sessione (audio e copie sembravano spariti)
    const via = () => { if (p === q) p = null; }, q: Promise<T> = apri().then(d => { if (d) d.addEventListener('close', via); else via(); return d; }, e => { via(); throw e; });
    return p = q;
  };
  return () => { const q = p; return q ? q.then(d => !d || idbViva(d, st) ? d : p === q ? nuova() : p!) : nuova(); };
}

/** 24/12: numeri con la virgola o col punto («1,5», «1.5», «1,5 h»), letti uguale in ogni lingua. I campi con decimali sono di testo (`input.campo-num`): con
 *  type=number il browser in inglese buttava la virgola e «0,5» diventava 5. NaN = non è un numero. */
const leggiNumero = (s: string): number => { const m = /^\s*(-?\d+(?:[.,]\d+)?)\s*(?:h|or[ae])?\s*$/i.exec(s); return m ? +m[1].replace(',', '.') : NaN; };
/** Un numero come si scrive in italiano, per quei campi. */
const scriviNumero = (n: number): string => String(n).replace('.', ',');
