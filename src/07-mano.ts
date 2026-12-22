// 07-mano.ts — Scrittura a mano negli appunti (v0.31; v0.39 penne, forme, stabilizzazione: scouting Freenotes/GoodNotes/Notability).
//
// Scouting 13/11: GoodNotes / Notability (pagine a quadretti o righe, penna sensibile alla pressione,
// evidenziatore, gomma, scrittura → testo → quiz e flashcard con l'AI); web: Pointer Events danno
// pressione e inclinazione della Pencil su Safari iPad; Scribble di iPadOS può «mangiare» tratti sulle
// tele → blocchiamo i touch dello stilo sulla pagina; riconoscimento: modello visivo di Groq (Llama 4 Scout),
// gratuito con la stessa chiave, SOLO quando premi ✨, e il testo si controlla prima di usarlo.
//
// Dati: Appunto.mano = { t: tratti, h: altezza, sf: sfondo }. Coordinate su una larghezza logica di 1000.
// Tratto compatto: "colore|spessore|tipo|x,y,p x,y,p …" (tipo: p = penna, e = evidenziatore).

interface Mano { t: string[]; h: number; sf: 'quadretti' | 'righe' | 'puntini' | 'bianco' | 'cornell' | 'esercizio'; im?: ImgMano[]; tm?: 'contrasto' | 'scuro'; mp?: MappaMano[]; }
/** 14/12 mappe sul foglio a mano: fascia riservata a tutta larghezza da y a y+h (unità del foglio); dentro non si scrive (chunk mappe-mano.js). */
interface MappaMano { id: string; y: number; h: number }
const LARG = 1000, PAGINA = 1414;   // v0.39.1: pagine A4 (1000 × 1414) una sotto l'altra

// v0.39 tipi: p = stilografica (pressione), b = biro, m = matita, t = tratteggio, e = evidenziatore; 5° campo facoltativo = riempimento.
type Tratto = { c: string; w: number; k: string; p: number[][]; f?: string };
// v0.41.2: cache dei tratti già decodificati (+ riquadro) — lo scorrimento non riparsa più ogni tratto a ogni frame
const CACHE_TR = new Map<string, Tratto & { y0: number; y1: number }>();
function trattoCache(s: string): Tratto & { y0: number; y1: number } {
  let t = CACHE_TR.get(s);
  if (!t) { const d = decodTratto(s); let y0 = 1e9, y1 = -1e9; for (const q of d.p) { if (q[1] < y0) y0 = q[1]; if (q[1] > y1) y1 = q[1]; } t = { ...d, y0, y1 }; if (CACHE_TR.size > 20000) CACHE_TR.clear(); CACHE_TR.set(s, t); }
  return t;
}
function decodTratto(s: string): Tratto {
  const [c, w, k, pts, f] = s.split('|');
  return { c, w: +w, k, p: (pts || '').split(' ').filter(Boolean).map(x => x.split(',').map(Number)), ...(f ? { f } : {}) };
}
function codTratto(c: string, w: number, k: string, p: number[][], f?: string): string { return c + '|' + w + '|' + k + '|' + p.map(q => q.join(',')).join(' ') + (f ? '|' + f : ''); }
/** Taglia un tratto togliendo i punti `via` (gomma parziale, pagina eliminata): restano i pezzi da almeno 2 punti, spostati con `sp`, con il
 *  riempimento. U-197: in una forma chiusa l'ultimo pezzo continua nel primo, così una forma tagliata in un punto resta un solo pezzo pieno. */
interface ImgMano { s: string; x: number; y: number; w: number; h: number; r?: 1; }   // r = risultato di un calcolo (senza cornice)
/** Vista di disegno: la tela copre solo la parte visibile del foglio (ox, oy = scorrimento in pixel). */
interface VistaMano { ox: number; oy: number; w: number; h: number; passo: number; veloce?: boolean; }
const CACHE_IMG = new Map<string, HTMLImageElement>();
function imgPronta(s: string, poi?: () => void): HTMLImageElement | null {
  let i = CACHE_IMG.get(s);
  if (!i) {
    const img = new Image(); i = img; CACHE_IMG.set(s, img);
    if (!Allegati.eRif(s)) img.src = s;                     // v0.57 (A14): riferimento all'archivio allegati
    else { const u = Allegati.subito(s); if (u) img.src = u; else Allegati.risolvi(s).then(v => { if (v) img.src = v; else CACHE_IMG.delete(s); }); }
  }
  if (i.complete && i.naturalWidth) return i;
  if (poi) i.addEventListener('load', poi, { once: true });
  return null;
}
function caricaImmaginiMano(m: Mano): Promise<void> {
  return Promise.all((m.im || []).map(x => new Promise<void>(r => { if (imgPronta(x.s, () => r())) r(); else setTimeout(r, 4000); }))).then(() => undefined);
}

/** Disegna sfondo + allegati + tratti. Con «v» disegna solo la finestra visibile e tiene righe e quadretti di misura fissa sullo schermo. */
function disegnaMano(g: CanvasRenderingContext2D, m: Mano, scala: number, sfondoPieno = false, v?: VistaMano, poi?: () => void): void {
  const W = LARG * scala, H = m.h * scala;
  const ox = v ? v.ox : 0, oy = v ? v.oy : 0, vw = v ? v.w : W, vh = v ? v.h : H;
  g.clearRect(0, 0, vw, vh);
  if (sfondoPieno) { g.fillStyle = '#fff'; g.fillRect(0, 0, vw, vh); }
  const scuro = m.tm === 'scuro' && !sfondoPieno, griglia = scuro ? 'rgba(225,230,245,.24)' : m.tm === 'contrasto' ? 'rgba(40,50,80,.42)' : 'rgba(120,130,160,.22)';
  if (scuro) { g.fillStyle = '#16181d'; g.fillRect(0, 0, vw, vh); }
  if (m.sf === 'puntini' && !sfondoPieno) {
    const passo = v ? v.passo : 25 * scala, fondo = Math.min(vh, H - oy), destra = Math.min(vw, W - ox);
    g.fillStyle = scuro ? 'rgba(225,230,245,.4)' : m.tm === 'contrasto' ? 'rgba(40,50,80,.6)' : 'rgba(120,130,160,.45)';
    for (let y = passo - (oy % passo); y < fondo; y += passo) for (let x = passo - (ox % passo); x < destra; x += passo) g.fillRect(x - 1, y - 1, 2, 2);
  } else if (m.sf !== 'bianco' && !sfondoPieno) {
    g.strokeStyle = griglia; g.lineWidth = 1;
    const passo = v ? v.passo * (m.sf === 'quadretti' ? 1 : 1.6) : (m.sf === 'quadretti' ? 25 : 40) * scala;
    const fondo = Math.min(vh, H - oy), destra = Math.min(vw, W - ox);
    g.beginPath();
    for (let y = passo - (oy % passo); y < fondo; y += passo) { g.moveTo(0, y); g.lineTo(destra, y); }
    if (m.sf === 'quadretti') for (let x = passo - (ox % passo); x < destra; x += passo) { g.moveTo(x, 0); g.lineTo(x, fondo); }
    g.stroke();
  }
  g.save(); g.translate(-ox, -oy);
  if (!sfondoPieno) {   // v0.39.1: separatori di pagina con numero
    g.fillStyle = 'rgba(120,130,160,.55)'; g.font = Math.round(13 * Math.max(scala, .6)) + 'px system-ui, sans-serif'; g.textAlign = 'right';
    for (let k = 1; k * PAGINA < m.h; k++) { const y = k * PAGINA * scala; if (y < oy - 20 || y > oy + vh + 20) continue;
      g.fillStyle = 'rgba(120,130,160,.18)'; g.fillRect(0, y - 3, W, 6); g.fillStyle = 'rgba(120,130,160,.7)'; g.fillText('pag. ' + (k + 1), W - 10, y + 18); }
    g.textAlign = 'left';
  }
  if (m.sf === 'cornell' || m.sf === 'esercizio') {   // v0.33: modelli di pagina (le zone seguono il foglio)
    g.strokeStyle = 'rgba(70,100,220,.45)'; g.lineWidth = 2; g.fillStyle = 'rgba(70,100,220,.75)'; g.font = Math.round(22 * scala) + 'px system-ui, sans-serif';
    if (m.sf === 'cornell') {
      const fondo = H - 260 * scala;
      g.beginPath(); g.moveTo(300 * scala, 0); g.lineTo(300 * scala, fondo); g.moveTo(0, fondo); g.lineTo(W, fondo); g.stroke();
      g.fillText('Spunti / domande', 14 * scala, 30 * scala); g.fillText('Appunti', 316 * scala, 30 * scala); g.fillText('Riassunto (con parole tue)', 14 * scala, fondo + 30 * scala);
    } else {
      const zone: [number, string][] = [[0, 'Testo / dati'], [0.22, 'Formule che servono'], [0.38, 'Svolgimento'], [0.82, 'Risultato · errore fatto · cosa ricordare']];
      g.beginPath(); for (const [f] of zone.slice(1)) { g.moveTo(0, H * f); g.lineTo(W, H * f); } g.stroke();
      for (const [f, t] of zone) g.fillText(t, 14 * scala, H * f + 30 * scala);
    }
  }
  // v0.36: allegati (pagine PDF, slide, foto) sotto l'inchiostro
  for (const im of m.im || []) {
    if ((im.y + im.h) * scala < oy || im.y * scala > oy + vh) continue;
    const img = imgPronta(im.s, poi);
    if (img) g.drawImage(img, im.x * scala, im.y * scala, im.w * scala, im.h * scala);
    else { g.fillStyle = 'rgba(120,130,160,.12)'; g.fillRect(im.x * scala, im.y * scala, im.w * scala, im.h * scala); }
    if (!im.r) { g.strokeStyle = 'rgba(120,130,160,.35)'; g.lineWidth = 1; g.strokeRect(im.x * scala, im.y * scala, im.w * scala, im.h * scala); }
  }
  if (sfondoPieno) for (const b of m.mp || []) disegnaMappaMano(g, b, scala);   // miniature ed esportazione: la mappa disegnata dentro la sua fascia
  g.lineCap = 'round'; g.lineJoin = 'round';
  const y0 = oy / scala - 40, y1 = (oy + vh) / scala + 40;
  for (const s of m.t) {
    const t = trattoCache(s);
    if (v && (t.y1 < y0 || t.y0 > y1)) continue;   // fuori dalla finestra
    const tv = v && v.veloce && t.k === 'p' ? { ...t, k: 'b' } : t;   // v0.42: durante i gesti tratto unico (più veloce), nitido al rilascio
    tracciaTratto(g, scuro ? inchiostroScuro(tv) : tv, scala);
  }
  g.restore();
}
/** Curva da destra di `a` a sinistra di `b` (orizzontale ai due capi, come NotebookLM): i rami delle mappe e i legami di «Collegamento» nel quiz (22/12). */
function curvaRamo(a: PosMappa, b: PosMappa, scarto = 0): string {
  const x1 = a.x + a.w + scarto, y1 = a.y + a.h / 2, x2 = b.x, y2 = b.y + b.h / 2, dx = (x2 - x1) / 2;
  return 'M' + x1 + ' ' + y1 + 'C' + (x1 + dx) + ' ' + y1 + ' ' + (x2 - dx) + ' ' + y2 + ' ' + x2 + ' ' + y2;
}
/** Mappa del foglio per miniature ed esportazione: rettangoli col testo e curve (misure stimate); senza il chunk mappe.js, cornice col titolo. */
function disegnaMappaMano(g: CanvasRenderingContext2D, b: MappaMano, scala: number): void {
  const r = Stato.prendi<MappaRec>(b.id), x0 = 40, w0 = LARG - 80;
  g.strokeStyle = 'rgba(120,130,160,.45)'; g.lineWidth = 1; g.strokeRect(x0 * scala, (b.y + 4) * scala, w0 * scala, (b.h - 8) * scala);
  g.fillStyle = '#1f1b16'; g.font = Math.round(13 * Math.max(scala, .6)) + 'px system-ui, sans-serif';
  if (!r || typeof MappaModello === 'undefined') { g.fillText('Mappa: ' + (r ? r.titolo : '—'), (x0 + 16) * scala, (b.y + 40) * scala); return; }
  const pos = MappaModello.disponi(r, k => MappaModello.stima(MappaModello.nodo(r, k)!));
  let x1 = 1e9, y1 = 1e9, x2 = -1e9, y2 = -1e9; pos.forEach(p => { x1 = Math.min(x1, p.x); y1 = Math.min(y1, p.y); x2 = Math.max(x2, p.x + p.w); y2 = Math.max(y2, p.y + p.h); });
  const k = Math.min(2.2, (w0 - 32) / Math.max(1, x2 - x1), (b.h - 32) / Math.max(1, y2 - y1));
  g.save(); g.translate((x0 + 16 - x1 * k) * scala, (b.y + 16 - y1 * k) * scala); g.scale(k * scala, k * scala);
  g.lineWidth = 1.5; g.strokeStyle = '#8a8378'; g.font = '13px system-ui, sans-serif'; g.textBaseline = 'middle';
  for (const n of MappaModello.visibili(r)) { const p = pos.get(n.id)!; if (n.padre !== null && pos.get(n.padre)) g.stroke(new Path2D(curvaRamo(pos.get(n.padre)!, p, 0))); }
  for (const n of MappaModello.visibili(r)) {
    const p = pos.get(n.id)!, max = Math.max(4, Math.floor((p.w - 24) / 7));
    g.fillStyle = '#fdfbf7'; g.fillRect(p.x, p.y, p.w, p.h); g.strokeStyle = n.padre === null ? '#1d6f78' : '#b9b2a6'; g.strokeRect(p.x, p.y, p.w, p.h);
    g.fillStyle = '#1f1b16'; g.fillText(n.t.length > max ? n.t.slice(0, max - 1) + '…' : n.t, p.x + 12, p.y + p.h / 2);
  }
  g.restore(); g.textBaseline = 'alphabetic';
}
/** Sul foglio nero l'inchiostro scuro diventa chiaro (i colori vivi restano). */
const SCURI = new Set(['#1f2a44', '#000000', '#000', '#111111']);
function inchiostroScuro(t: Tratto): Tratto { return SCURI.has(t.c.toLowerCase()) ? { ...t, c: '#e9edf6' } : t; }
function tracciaTratto(g: CanvasRenderingContext2D, t: Tratto, scala: number, fine = true): void {
  if (!t.p.length) return;
  if (t.f && t.p.length > 2) { g.globalAlpha = .28; g.fillStyle = t.f; g.beginPath(); t.p.forEach((q, i) => i ? g.lineTo(q[0] * scala, q[1] * scala) : g.moveTo(q[0] * scala, q[1] * scala)); g.closePath(); g.fill(); }
  g.globalAlpha = t.k === 'e' ? .32 : t.k === 'm' ? .62 : 1; g.strokeStyle = t.c;
  const P = t.p, n = P.length;
  if (n === 1) { g.fillStyle = t.c; g.beginPath(); g.arc(P[0][0] * scala, P[0][1] * scala, t.w * scala / 2, 0, 7); g.fill(); g.globalAlpha = 1; return; }
  // Penna C (09/12): curve sui punti medi. Ogni pezzo va dal punto medio del segmento prima a quello del segmento dopo, con il campione
  // come controllo: niente spigoli tra un campione e l'altro. Un vertice con un lato lungo (forme, righello: > 24 unità) resta vivo.
  const spigolo = (i: number) => Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]) > 24 || Math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]) > 24;
  const pezzo = (i: number) => {   // da dove arriva il pezzo i-esimo (fine del precedente) al vertice i, poi alla metà dopo
    const x = P[i][0] * scala, y = P[i][1] * scala;
    if (i === n - 1) { g.lineTo(x, y); return; }
    if (spigolo(i)) { g.lineTo(x, y); return; }
    g.quadraticCurveTo(x, y, (P[i][0] + P[i + 1][0]) / 2 * scala, (P[i][1] + P[i + 1][1]) / 2 * scala);
  };
  const forma = P.some((q, i) => i > 0 && Math.hypot(q[0] - P[i - 1][0], q[1] - P[i - 1][1]) > 24);   // E: forme e righello restano a spessore costante
  if (t.k !== 'p' || forma) {   // tratto a spessore costante: un solo percorso (più veloce, tratteggio continuo)
    g.lineWidth = Math.max(.6, t.w * scala * (t.k === 'm' ? .8 : t.k === 'e' ? 1 : .95));
    if (t.k === 't') g.setLineDash([t.w * scala * 2.5, t.w * scala * 2.2]);
    g.beginPath(); g.moveTo(P[0][0] * scala, P[0][1] * scala); for (let i = 1; i < n; i++) pezzo(i); g.stroke();
    g.setLineDash([]); g.globalAlpha = 1; return;
  }
  // Intervento E (09/12): la stilografica è un contorno a spessore variabile (perfect-freehand) riempito, come nelle app native:
  // la pressione vera della penna, o la velocità per dito e mouse (pressione costante), fa ingrossare e assottigliare il tratto.
  // Penna (pressione vera): diametro a pressione 0 / ½ / 1 = 0,45 / 0,95 / 1,45 × spessore, come prima (size 0,95·w, thinning 0,53).
  // Dito e mouse salvano 50 fisso: pressione simulata dalla velocità, più dolce (thinning 0,3, size 1,15·w), perché agli spessori dell'app
  // quasi ogni movimento conta come «veloce» e il tratto andrebbe sempre al minimo: così va da 0,8 a 1,5 × spessore, in media come prima.
  const vera = P.some(q => (q[2] || 50) !== 50);
  const bordo = PerfectFreehand.getStroke(P.map(q => [q[0] * scala, q[1] * scala, (q[2] || 50) / 100]), {
    size: Math.max(.6, t.w * scala * (vera ? .95 : 1.15)), thinning: vera ? .53 : .3, smoothing: .5, streamline: .2, simulatePressure: !vera, last: fine });
  if (bordo.length < 3) { g.globalAlpha = 1; return; }
  g.fillStyle = t.c; g.beginPath(); g.moveTo(bordo[0][0], bordo[0][1]);
  for (let i = 1; i < bordo.length; i++) { const a = bordo[i], b = bordo[(i + 1) % bordo.length]; g.quadraticCurveTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2); }
  g.closePath(); g.fill();
  g.globalAlpha = 1;
}
/** Immagine PNG (fondo bianco) della pagina, per l'AI o per Drive. */
function immagineMano(m: Mano, larghezza = 1000): string {
  const cv = document.createElement('canvas'), s = larghezza / LARG;
  cv.width = larghezza; cv.height = Math.ceil(m.h * s);
  disegnaMano(cv.getContext('2d')!, m, s, true);
  return cv.toDataURL('image/png');
}
const manoVuota = (m?: Mano) => !m || (!m.t.length && !(m.im && m.im.length) && !(m.mp && m.mp.length));

// ---------- v0.36: allegati (PDF, slide, foto) ----------
// PDF.js (Mozilla) viene caricato solo la prima volta che inserisci un PDF; le pagine diventano immagini
// JPEG leggere (larghezza 1000 px) da annotare a mano, e il loro testo va nel testo dell'appunto.
let pdfjsPronto: Promise<any> | null = null;
/** Intervento G (09/12): l'editor a penna sta nel chunk mano-editor.js, caricato al primo uso. */
const editorMano = (): Promise<void> => caricaChunk('mano-editor.js', () => typeof paginaMano < 'u');
function caricaPdfJs(): Promise<any> {
  if ((window as any).pdfjsLib) return Promise.resolve((window as any).pdfjsLib);
  if (!pdfjsPronto) pdfjsPronto = new Promise((ok, ko) => {
    const s = document.createElement('script'); s.src = PDFJS + 'pdf.min.js';
    s.onload = () => { const L = (window as any).pdfjsLib; if (!L) return ko(new Error('PDF.js non disponibile')); L.GlobalWorkerOptions.workerSrc = PDFJS + 'pdf.worker.min.js'; ok(L); };
    s.onerror = () => { pdfjsPronto = null; ko(new Error('il lettore PDF non si è caricato: ricarica l’app (la prima volta serve la connessione)')); };
    document.head.appendChild(s);
  });
  return pdfjsPronto;
}