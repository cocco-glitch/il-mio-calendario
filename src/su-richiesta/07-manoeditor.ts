// 07-manoeditor.ts — editor della scrittura a mano (chunk mano-editor.js, intervento G del 09/12, scouting 2026-12-09-penna-appunti).
// Si carica alla prima apertura di un appunto «A mano» o della nota a penna del quiz (editorMano() in 07-mano.ts).
// Il disegno (codTratto, decodTratto, disegnaMano, immagineMano) sta in mano-disegno.js, che editorMano() carica insieme; caricaPdfJs in app.js.

function tagliaTratto(t: Tratto, via: (q: number[]) => boolean, sp = (q: number[]) => q): string[] {
  const pezzi: number[][][] = [[]]; for (const q of t.p) { if (via(q)) pezzi.push([]); else pezzi[pezzi.length - 1].push(sp(q)); }
  const a = t.p[0], z = t.p[t.p.length - 1];
  if (t.f && pezzi.length > 1 && !via(a) && a[0] === z[0] && a[1] === z[1]) pezzi[0] = pezzi.pop()!.concat(pezzi[0].slice(1));
  return pezzi.filter(x => x.length > 1).map(x => codTratto(t.c, t.w, t.k, x, t.f));
}

// ---------- v0.39: riconoscimento forme (disegna e tieni premuto, o forma automatica) ----------
const lungTratto = (p: number[][]) => { let l = 0; for (let i = 1; i < p.length; i++) l += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); return l; };
function rdp(p: number[][], eps: number): number[][] {
  if (p.length < 3) return p.slice();
  const a = p[0], b = p[p.length - 1], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
  let mx = 0, ix = 0;
  for (let i = 1; i < p.length - 1; i++) { const d = Math.abs((b[1] - a[1]) * p[i][0] - (b[0] - a[0]) * p[i][1] + b[0] * a[1] - b[1] * a[0]) / L; if (d > mx) { mx = d; ix = i; } }
  if (mx <= eps) return [a, b];
  return rdp(p.slice(0, ix + 1), eps).slice(0, -1).concat(rdp(p.slice(ix), eps));
}
function ellissePunti(cx: number, cy: number, rx: number, ry: number): number[][] { const o: number[][] = []; for (let i = 0; i <= 48; i++) { const a = i / 48 * Math.PI * 2; o.push([Math.round((cx + rx * Math.cos(a)) * 10) / 10, Math.round((cy + ry * Math.sin(a)) * 10) / 10, 50]); } return o; }
function frecciaPunti(a: number[], b: number[]): number[][] {
  const ang = Math.atan2(b[1] - a[1], b[0] - a[0]), l = Math.min(28, Math.hypot(b[0] - a[0], b[1] - a[1]) / 3);
  const t = (d: number) => [b[0] - l * Math.cos(ang + d), b[1] - l * Math.sin(ang + d), 50];
  return [[a[0], a[1], 50], [b[0], b[1], 50], t(.45), [b[0], b[1], 50], t(-.45)];
}
type FormaK = 'linea' | 'freccia' | 'rett' | 'ellisse' | 'triangolo';
function formaDa(k: FormaK, a: number[], b: number[]): number[][] {
  const x0 = Math.min(a[0], b[0]), x1 = Math.max(a[0], b[0]), y0 = Math.min(a[1], b[1]), y1 = Math.max(a[1], b[1]);
  if (k === 'linea') return [[a[0], a[1], 50], [b[0], b[1], 50]];
  if (k === 'freccia') return frecciaPunti(a, b);
  if (k === 'rett') return [[x0, y0, 50], [x1, y0, 50], [x1, y1, 50], [x0, y1, 50], [x0, y0, 50]];
  if (k === 'triangolo') return [[(x0 + x1) / 2, y0, 50], [x1, y1, 50], [x0, y1, 50], [(x0 + x1) / 2, y0, 50]];
  return ellissePunti((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2);
}
/** Riconosce una forma pulita dal tratto (null = nessuna forma chiara). */
function riconosciForma(p: number[][]): { pts: number[][]; chiusa: boolean; nome: string } | null {
  if (p.length < 4) return null;
  const L = lungTratto(p), a = p[0], b = p[p.length - 1], D = Math.hypot(b[0] - a[0], b[1] - a[1]);
  const xs = p.map(q => q[0]), ys = p.map(q => q[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const diag = Math.hypot(x1 - x0, y1 - y0) || 1;
  if (L < 12) return null;
  if (D / L > .9) {
    // linea: si aggancia a orizzontale / verticale se quasi tale
    let e = [b[0], b[1]]; const ang = Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI, m = ((ang % 90) + 90) % 90;
    if (m < 6 || m > 84) { if (Math.abs(b[0] - a[0]) > Math.abs(b[1] - a[1])) e = [b[0], a[1]]; else e = [a[0], b[1]]; }
    return { pts: [[a[0], a[1], 50], [e[0], e[1], 50]], chiusa: false, nome: 'linea' };
  }
  // freccia disegnata in un tratto: linea lunga + piccola punta finale
  const s = rdp(p, diag * .06);
  if (D > diag * .35 && s.length >= 4 && s.length <= 5) {
    const l1 = Math.hypot(s[1][0] - s[0][0], s[1][1] - s[0][1]);
    if (l1 > L * .55) return { pts: frecciaPunti(s[0], s[1]), chiusa: false, nome: 'freccia' };
  }
  if (D > diag * .25) return null;   // aperta e non dritta: resta a mano libera
  const v = rdp(p, diag * .09); let n = v.length - 1;
  if (Math.hypot(v[0][0] - v[n][0], v[0][1] - v[n][1]) > diag * .25) n++;
  if (n === 3) { const t = v.slice(0, 3).map(q => [q[0], q[1], 50]); return { pts: [...t, t[0]], chiusa: true, nome: 'triangolo' }; }
  if (n === 4) return { pts: formaDa('rett', [x0, y0], [x1, y1]), chiusa: true, nome: 'rettangolo' };
  // ellisse / cerchio: distanza dal centro quasi costante
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2; let rx = (x1 - x0) / 2, ry = (y1 - y0) / 2;
  const err = p.reduce((s2, q) => s2 + Math.abs(Math.hypot((q[0] - cx) / (rx || 1), (q[1] - cy) / (ry || 1)) - 1), 0) / p.length;
  if (err > .28) return null;
  if (Math.abs(rx - ry) / Math.max(rx, ry) < .15) rx = ry = (rx + ry) / 2;
  return { pts: ellissePunti(cx, cy, rx, ry), chiusa: true, nome: rx === ry ? 'cerchio' : 'ellisse' };
}
// v0.39: appunti a mano copiati col lazo (anche tra un appunto e l'altro)
let APPUNTI_MANO: { t: string[]; im: ImgMano[] } | null = null;
const PREF_MANO = (() => { const d = { tipo: 'p', w: 1, stab: 4, auto: false, tieni: true, gomma: 'tratto', lazo: 'tutto', forma: 'rett' as FormaK, riempi: false, scarab: false, barraChiusa: false, calcoli: true, extra: [] as string[] }; try { return { ...d, ...JSON.parse(localStorage.getItem('pref-mano') || '{}') }; } catch (_) { return d; } })();
const salvaPrefMano = () => { try { localStorage.setItem('pref-mano', JSON.stringify(PREF_MANO)); } catch (_) { /* privato */ } };


/** Editor a mano dentro un elemento (v0.36: tela «a finestra», zoom fino a 10×, righe di misura fissa, allegati). */
interface OpzioniMano { allaCarta?: (riga: string) => void; extra?: () => VoceTendina[]; mappe?: OpzMappa; }   // mappe: le mappe concettuali sul foglio (solo Appunti, 14/12)
function paginaMano(contenitore: HTMLElement, iniziale: Mano | undefined, cambia: () => void, sfondo?: Mano['sf'], opz: OpzioniMano | ((riga: string) => void) = {}): { dati: () => Mano; ridisegna: () => void; inserisci: (l: { s: string; w: number; h: number }[]) => void; barra: HTMLElement; aggiornaBarra: () => void } {
  const o: OpzioniMano = typeof opz === 'function' ? { allaCarta: opz } : opz;
  const allaCarta = o.allaCarta;
  const m: Mano = iniziale ? { t: iniziale.t.slice(), h: iniziale.h, sf: iniziale.sf, im: (iniziale.im || []).slice(), ...(iniziale.tm ? { tm: iniziale.tm } : {}), ...(iniziale.mp ? { mp: iniziale.mp.slice() } : {}) } : { t: [], h: PAGINA, sf: sfondo || 'quadretti', im: [] };
  type Foto = { t: string[]; im: ImgMano[]; mp?: MappaMano[] };
  let fm: ReturnType<typeof ManoMappe.collega> | null = null;   // mappe sul foglio (chunk mappe-mano.js, conFm più sotto)
  const storia: Foto[] = [], futuro: Foto[] = [];
  const foto = (): Foto => ({ t: m.t.slice(), im: (m.im || []).slice(), mp: m.mp });
  const ripristina = (f: Foto) => { m.t = f.t; m.im = f.im; m.mp = f.mp; };
  let strumento: 'penna' | 'evid' | 'gomma' | 'lazo' | 'forma' = 'penna', colore = '#1f2a44', dito = !matchMedia('(pointer: fine), (hover: hover)').matches && !('ontouchstart' in window && navigator.maxTouchPoints > 1 && /iPad|Macintosh/.test(navigator.userAgent));
  let penna = false;   // diventa true alla prima Pencil vista: da lì il dito scorre soltanto
  const cv = h('canvas.mano-tela') as HTMLCanvasElement, g = cv.getContext('2d', { alpha: true })!;
  const vivo = h('canvas.mano-vivo') as HTMLCanvasElement, gv = vivo.getContext('2d')!;   // v0.41.3: niente «desynchronized»: su Android rende la tela opaca (foglio nero)
  // la tela è grande quanto la parte visibile (vista «sticky»): nitida a qualunque ingrandimento
  const vista = h('div.mano-vista', null, cv, vivo);
  const box = h('div.mano-box', null, vista);
  const pag = h('div.mano-foglio', null, box);
  let base = 1, scala = 1, zoom = 1, vw = 360, vh = 400, d = Math.min(2, window.devicePixelRatio || 1);
  const ZMAX = 10;
  function dimensiona(): void {
    const pw = pag.clientWidth || 360; base = pw / LARG; scala = base * zoom;
    box.style.width = LARG * scala + 'px'; box.style.height = m.h * scala + 'px';
    vw = pw; vh = Math.min(pag.clientHeight || 400, m.h * scala);
    vista.style.width = vw + 'px'; vista.style.height = vh + 'px';
    for (const c of [cv, vivo]) { c.width = Math.round(vw * d); c.height = Math.round(vh * d); c.style.width = vw + 'px'; c.style.height = vh + 'px'; }
    if (zoomEti) { zoomEti.hidden = zoom === 1; zoomEti.textContent = Math.round(zoom * 100) + '%'; zoomEti.style.top = pag.offsetTop + 8 + 'px'; }
    ridisegna(); posRighello();
  }
  let rif = 0;
  // ---------- A+B (09/12): mattonelle ----------
  // I tratti fermi si disegnano una volta in mattonelle di T×T px (alla scala corrente) e scorrendo si copiano soltanto: prima ogni
  // fotogramma rifaceva ogni tratto visibile (CPU 4×, 400 tratti: 34 ms di mediana). Un tratto aggiunto in coda va solo nelle mattonelle
  // che tocca; qualsiasi altro cambiamento (gomma, annulla, lazo, sfondo, zoom) le rifà. Nel pizzico si scalano le mattonelle già pronte.
  const T = 512, MAXM = 10, mat = new Map<string, HTMLCanvasElement>();
  let matSc = 0, matT: string[] = [], matIm: ImgMano[] = [], matChiave = '';
  const chiaveMat = () => m.sf + '|' + (m.tm || '') + '|' + m.h + '|' + d;
  function allinea(): void {
    const im = m.im || [];
    if (matSc !== scala || matChiave !== chiaveMat() || im.length !== matIm.length || im.some((x, i) => x !== matIm[i])) {
      mat.clear(); matSc = scala; matChiave = chiaveMat(); matT = m.t.slice(); matIm = im.slice(); return;
    }
    const inCoda = m.t.length >= matT.length && matT.every((x, i) => m.t[i] === x);
    if (inCoda && m.t.length === matT.length) return;
    // riquadro di un tratto in px alla scala corrente: le mattonelle che tocca
    const tocca = (s: string, f: (k: string, c: HTMLCanvasElement, tx: number, ty: number) => void) => {
      const t = trattoCache(s), pad = t.w * 2 + 2; let x0 = 1e9, x1 = -1e9; for (const q of t.p) { if (q[0] < x0) x0 = q[0]; if (q[0] > x1) x1 = q[0]; }
      for (const [k, c] of Array.from(mat)) { const [i, j] = k.split(',').map(Number), tx = i * T, ty = j * T;
        if (!((x1 + pad) * scala < tx || (x0 - pad) * scala > tx + T || (t.y1 + pad) * scala < ty || (t.y0 - pad) * scala > ty + T)) f(k, c, tx, ty); }
    };
    if (inCoda) {   // tratti aggiunti: si disegnano sopra, solo dove cadono
      for (const s of m.t.slice(matT.length)) tocca(s, (_k, c, tx, ty) => { const cg = c.getContext('2d')!; cg.setTransform(d, 0, 0, d, -tx * d, -ty * d); cg.lineCap = 'round'; cg.lineJoin = 'round';
        const t = trattoCache(s); tracciaTratto(cg, m.tm === 'scuro' ? inchiostroScuro(t) : t, scala); });
    } else {   // gomma, annulla, lazo: si rifanno solo le mattonelle toccate dai tratti tolti o cambiati
      const ora = new Set(m.t), prima = new Set(matT), cambiati = matT.filter(x => !ora.has(x)).concat(m.t.filter(x => !prima.has(x)));
      if (cambiati.length > 300) mat.clear(); else for (const s of cambiati) tocca(s, k => mat.delete(k));
    }
    matT = m.t.slice();
  }
  /** Mattonella (i, j) alla scala corrente; null se non è pronta e il budget di questo fotogramma è finito. */
  function mattonella(i: number, j: number, budget: { n: number }): HTMLCanvasElement | null {
    const k = i + ',' + j; let c = mat.get(k);
    if (c) { mat.delete(k); mat.set(k, c); return c; }   // ultima usata in fondo (LRU)
    if (budget.n <= 0) return null; budget.n--;
    c = document.createElement('canvas'); c.width = c.height = Math.ceil(T * d);
    const cg = c.getContext('2d')!; cg.setTransform(d, 0, 0, d, 0, 0);
    disegnaMano(cg, m, scala, false, { ox: i * T, oy: j * T, w: T, h: T, passo: 25 * scala }, () => { mat.delete(k); if (!rif) rif = requestAnimationFrame(ridisegna); });
    mat.set(k, c); while (mat.size > MAXM) mat.delete(mat.keys().next().value as string);
    return c;
  }
  /** Copia sulla tela la finestra (ox, oy) alla scala delle mattonelle × k. Restituisce false se qualche mattonella manca ancora. */
  function finestra(ox: number, oy: number, k: number, nuove: number): boolean {
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cv.width, cv.height);
    const a = ox / k, b = oy / k, W = LARG * scala, H = m.h * scala, budget = { n: nuove }; let tutte = true;
    for (let j = Math.max(0, Math.floor(b / T)); j * T < Math.min(H, b + vh / k); j++)
      for (let i = Math.max(0, Math.floor(a / T)); i * T < Math.min(W, a + vw / k); i++) {
        const c = mattonella(i, j, budget); if (!c) { tutte = false; continue; }
        if (k === 1) g.drawImage(c, Math.round((i * T - a) * d), Math.round((j * T - b) * d));   // pixel esatti, niente sfocatura
        else g.drawImage(c, (i * T - a) * k * d, (j * T - b) * k * d, T * k * d, T * k * d);
      }
    return tutte;
  }
  function ridisegna(): void {
    rif = 0;
    allinea(); finestra(pag.scrollLeft, pag.scrollTop, 1, 99);
    disegnaSel(); if (fm) fm.mostra();
  }
  pag.addEventListener('scroll', () => { if (!rif) rif = requestAnimationFrame(ridisegna); }, { passive: true });
  const pulisciVivo = () => { gv.setTransform(1, 0, 0, 1, 0, 0); gv.clearRect(0, 0, vivo.width, vivo.height); gv.setTransform(d, 0, 0, d, -pag.scrollLeft * d, -pag.scrollTop * d); };
  let zoomEti: HTMLElement | null = null;
  // ---------- v0.42 GESTI COME FREENOTES/GOODNOTES ----------
  // Due dita: zoom e trascinamento INSIEME (il punto del foglio sotto le dita resta sotto le dita); A+B (09/12): durante il gesto si
  // scalano le mattonelle già pronte e il disegno nitido arriva al rilascio (prima: tutti i tratti a ogni frame), elastico, inerzia.
  // Un dito (quando scorre): scorrimento nativo con inerzia del sistema; doppio tocco = zoom 2,5× ↔ 100%.
  // Tocco a due dita = annulla, a tre = ripeti (solo se le dita non si sono mosse).
  const ZMIN = 1;
  let gst: { f: number[]; d0: number; z0: number; cx: number; cy: number; z: number; sx: number; sy: number; t0: number; mosso: number; v: number[]; tv: number; ultimo: number[] } | null = null;
  let rafG = 0, inerzia = 0;
  const centro = (t: TouchList) => [(t[0].clientX + t[1].clientX) / 2, (t[0].clientY + t[1].clientY) / 2];
  const dist = (t: TouchList) => Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY);
  const elastico = (z: number) => z < ZMIN ? ZMIN - (ZMIN - z) * .35 : z > ZMAX ? ZMAX + (z - ZMAX) * .2 : z;
  /** Disegno «virtuale» durante il gesto: scala e scorrimento calcolati, senza toccare il layout (60 fps). */
  function disegnaVirtuale(z: number, sx: number, sy: number): void {
    const sc = base * z, W = LARG * sc;
    const ox = W < vw ? -(vw - W) / 2 : Math.max(0, Math.min(W - vw, sx));
    const oy = Math.max(-vh * .15, Math.min(m.h * sc - vh * .85, sy));
    allinea(); if (!finestra(ox, oy, sc / scala, 1)) chiediFrame();   // B: le mattonelle già pronte, scalate; nitido al rilascio (fissa)
    pulisciVivo();
    if (rig.on) righello.style.opacity = '0';
  }
  function chiediFrame(): void { if (!rafG) rafG = requestAnimationFrame(() => { rafG = 0; if (gst) disegnaVirtuale(gst.z, gst.sx, gst.sy); }); }
  function fermaInerzia(): void { if (inerzia) { cancelAnimationFrame(inerzia); inerzia = 0; } }
  function avviaInerzia(vx: number, vy: number): void {
    fermaInerzia(); let t = performance.now();
    const passo = (n: number) => { const dt = Math.min(40, n - t); t = n; vx *= Math.pow(.94, dt / 16); vy *= Math.pow(.94, dt / 16);
      if (Math.hypot(vx, vy) < .03) { inerzia = 0; return; }
      scorriDi(-vx * dt, -vy * dt); inerzia = requestAnimationFrame(passo); };
    inerzia = requestAnimationFrame(passo);
  }
  /** Fissa zoom e scorrimento finali (layout vero), poi ridisegno nitido. */
  function fissa(z: number, sx: number, sy: number): void {
    zoom = Math.max(ZMIN, Math.min(ZMAX, z)); dimensiona();
    pag.scrollLeft = Math.max(0, sx); pag.scrollTop = Math.max(0, sy);
    righello.style.opacity = ''; ridisegna(); aggiornaBarra();
  }
  /** Zoom animato verso z, tenendo fermo il punto (cx, cy) dello schermo. */
  function zoomAnimato(z1: number, cx: number, cy: number): void {
    fermaInerzia();
    const pr = pag.getBoundingClientRect(), mx = cx - pr.left, my = cy - pr.top, z0 = zoom;
    const fx = (mx + pag.scrollLeft) / scala, fy = (my + pag.scrollTop) / scala, t0 = performance.now(), T = 240;
    const step = (n: number) => { const k = Math.min(1, (n - t0) / T), e = 1 - Math.pow(1 - k, 3), z = z0 + (z1 - z0) * e, sc = base * z;
      if (k < 1) { disegnaVirtuale(z, fx * sc - mx, fy * sc - my); requestAnimationFrame(step); }
      else fissa(z1, fx * base * z1 - mx, fy * base * z1 - my); };
    requestAnimationFrame(step);
  }
  function impostaZoom(z: number, cx?: number, cy?: number): void {
    z = Math.max(ZMIN, Math.min(ZMAX, z));
    const pr = pag.getBoundingClientRect();
    const mx = (cx != null ? cx : pr.left + pr.width / 2) - pr.left, my = (cy != null ? cy : pr.top + pr.height / 2) - pr.top;
    const fx = (mx + pag.scrollLeft) / scala, fy = (my + pag.scrollTop) / scala;
    fissa(z, fx * base * z - mx, fy * base * z - my);
  }
  let gesto: { n: number; t: number; x: number; y: number; mosso: boolean } | null = null;
  pag.addEventListener('touchstart', e => {
    fermaInerzia();
    if (e.touches.length >= 2) {
      const c = e.touches.length === 2 ? centro(e.touches) : [e.touches[0].clientX, e.touches[0].clientY];
      const vecchio = gesto && Date.now() - gesto.t < 300 ? gesto : null;
      gesto = { n: Math.max(vecchio ? vecchio.n : 0, e.touches.length), t: vecchio ? vecchio.t : Date.now(), x: c[0], y: c[1], mosso: vecchio ? vecchio.mosso : false };
    }
    if (e.touches.length !== 2) return;
    if (cur) { cur = null; idPuntatore = -1; tenuta = null; clearTimeout(timerTieni); if (storia.length) ripristina(storia.pop()!); pulisciVivo(); ridisegna(); }
    const pr = pag.getBoundingClientRect(), c = centro(e.touches);
    gst = { f: [(c[0] - pr.left + pag.scrollLeft) / scala, (c[1] - pr.top + pag.scrollTop) / scala], d0: dist(e.touches), z0: zoom, cx: c[0], cy: c[1], z: zoom, sx: pag.scrollLeft, sy: pag.scrollTop, t0: Date.now(), mosso: 0, v: [0, 0], tv: performance.now(), ultimo: c };
  }, { passive: true, capture: true });
  pag.addEventListener('touchmove', e => {
    if (!gst || e.touches.length !== 2) return;
    e.preventDefault();
    const pr = pag.getBoundingClientRect(), c = centro(e.touches), zr = gst.z0 * dist(e.touches) / gst.d0, z = elastico(zr), sc = base * z;
    gst.z = z; gst.sx = gst.f[0] * sc - (c[0] - pr.left); gst.sy = gst.f[1] * sc - (c[1] - pr.top);
    const n = performance.now(), dt = Math.max(1, n - gst.tv);
    gst.v = [.7 * ((c[0] - gst.ultimo[0]) / dt) + .3 * gst.v[0], .7 * ((c[1] - gst.ultimo[1]) / dt) + .3 * gst.v[1]]; gst.tv = n; gst.ultimo = c;
    gst.mosso = Math.max(gst.mosso, Math.hypot(c[0] - gst.cx, c[1] - gst.cy), Math.abs(dist(e.touches) - gst.d0));
    if (gesto && gst.mosso > 10) gesto.mosso = true;
    chiediFrame();
  }, { passive: false, capture: true });
  const fineGesto = (e: TouchEvent) => {
    if (gst && e.touches.length < 2) {
      const g0 = gst; gst = null; if (rafG) { cancelAnimationFrame(rafG); rafG = 0; }
      const zf = Math.max(ZMIN, Math.min(ZMAX, g0.z)), pr = pag.getBoundingClientRect(), c = g0.ultimo;
      if (g0.mosso < 6) { righello.style.opacity = ''; ridisegna(); }
      else if (Math.abs(zf - g0.z) > .01) zoomAnimatoDa(g0.z, g0.sx, g0.sy, zf, c[0], c[1]);   // elastico: torna dentro i limiti
      else { fissa(zf, g0.sx, g0.sy); const v = g0.v; if (performance.now() - g0.tv < 60 && Math.hypot(v[0], v[1]) > .25) avviaInerzia(v[0], v[1]); }
      void pr;
    }
    if (!gesto || e.touches.length) return;
    const g1 = gesto; gesto = null;
    if (Date.now() - g1.t > 280 || g1.mosso) return;
    if (g1.n === 2 && storia.length) { futuro.push(foto()); ripristina(storia.pop()!); ridisegna(); cambia(); avviso('↶ Annullato', 900); }
    else if (g1.n === 3 && futuro.length) { storia.push(foto()); ripristina(futuro.pop()!); ridisegna(); cambia(); avviso('↷ Ripetuto', 900); }
  };
  function zoomAnimatoDa(za: number, sxa: number, sya: number, z1: number, cx: number, cy: number): void {
    const pr = pag.getBoundingClientRect(), mx = cx - pr.left, my = cy - pr.top, sca = base * za;
    const fx = (sxa + mx) / sca, fy = (sya + my) / sca, t0 = performance.now(), T = 220;
    const step = (n: number) => { const k = Math.min(1, (n - t0) / T), e = 1 - Math.pow(1 - k, 3), z = za + (z1 - za) * e, sc = base * z;
      if (k < 1) { disegnaVirtuale(z, fx * sc - mx, fy * sc - my); requestAnimationFrame(step); } else fissa(z1, fx * base * z1 - mx, fy * base * z1 - my); };
    requestAnimationFrame(step);
  }
  pag.addEventListener('touchend', fineGesto, { capture: true }); pag.addEventListener('touchcancel', fineGesto, { capture: true });
  // D (09/12): il foglio non lascia gesti al browser (touch-action: none); un dito lo scorre qui, con inerzia, e ciò che avanza in fondo
  // passa alla pagina che lo contiene. La penna non scorre mai; il dito si ignora con la penna giù, per 500 ms dopo e se il contatto è largo (palmo).
  const resto = [0, 0];
  function scorrevole(): HTMLElement | null {
    if (pag.closest('.pieno')) return null;
    for (let e = pag.parentElement; e; e = e.parentElement) { const o = getComputedStyle(e).overflowY; if ((o === 'auto' || o === 'scroll') && e.scrollHeight > e.clientHeight) return e; }
    return document.scrollingElement as HTMLElement | null;
  }
  function scorriDi(dx: number, dy: number): void {
    resto[0] += dx; resto[1] += dy; const ix = Math.round(resto[0]), iy = Math.round(resto[1]); resto[0] -= ix; resto[1] -= iy;
    if (ix) pag.scrollLeft += ix;
    if (iy) { const y0 = pag.scrollTop; pag.scrollTop += iy; const r = iy - (pag.scrollTop - y0), c = Math.abs(r) >= 1 ? scorrevole() : null; if (c) c.scrollTop += r; }
  }
  // Blocco d'asse (11/12, come iOS): dopo 10 px la passata entro ±25° da un asse scorre solo su quello, inerzia compresa; oltre resta libera.
  let ultimaPenna = 0, pennaGiu = false, scorri: { id: number; x: number; y: number; t: number; v: number[]; x0: number; y0: number; asse: number[] | null } | null = null;
  for (const tipo of ['pointerdown', 'pointermove', 'pointerup', 'pointercancel'])
    vivo.addEventListener(tipo, e => { const p = e as PointerEvent; if (p.pointerType !== 'pen') return; ultimaPenna = performance.now(); pennaGiu = tipo === 'pointerdown' || (tipo === 'pointermove' && p.buttons > 0); }, { capture: true });
  let tap: { x: number; y: number; t: number } | null = null;
  pag.addEventListener('touchstart', e => {
    scorri = null; tap = null;
    const t = e.touches[0] as Touch & { touchType?: string };
    if (e.touches.length !== 1 || gst || t.touchType === 'stylus' || (dito && !penna)) return;
    if (pennaGiu || performance.now() - ultimaPenna < 500 || (t.radiusX || 0) > 25) return;   // palmo
    scorri = { id: t.identifier, x: t.clientX, y: t.clientY, t: performance.now(), v: [0, 0], x0: t.clientX, y0: t.clientY, asse: null }; resto[0] = resto[1] = 0;
    tap = { x: t.clientX, y: t.clientY, t: Date.now() };
  }, { passive: true, capture: true });
  pag.addEventListener('touchmove', e => {
    if (!scorri) return;
    const t = e.touches[0];
    if (e.touches.length !== 1 || gst || pennaGiu || t.identifier !== scorri.id) { scorri = null; return; }
    if (e.cancelable) e.preventDefault();
    const n = performance.now(), dt = Math.max(1, n - scorri.t), dx = t.clientX - scorri.x, dy = t.clientY - scorri.y;
    scorri.v = [.7 * dx / dt + .3 * scorri.v[0], .7 * dy / dt + .3 * scorri.v[1]]; scorri.t = n; scorri.x = t.clientX; scorri.y = t.clientY;
    let k = scorri.asse;
    if (!k) {   // asse non ancora deciso: si accumula, poi si applica tutto il tratto già fatto lungo l'asse scelto
      const X = t.clientX - scorri.x0, Y = t.clientY - scorri.y0; if (Math.hypot(X, Y) < 10) return;
      const g = Math.atan2(Math.abs(Y), Math.abs(X)) * 180 / Math.PI; k = scorri.asse = g <= 25 ? [1, 0] : g >= 65 ? [0, 1] : [1, 1];
      scorriDi(-X * k[0], -Y * k[1]); return;
    }
    scorri.v = [scorri.v[0] * k[0], scorri.v[1] * k[1]];
    scorriDi(-dx * k[0], -dy * k[1]);
  }, { passive: false, capture: true });
  const fineScorri = (e: TouchEvent) => {
    if (!scorri || e.touches.length) return;
    const s0 = scorri; scorri = null;
    if (performance.now() - s0.t < 60 && Math.hypot(s0.v[0], s0.v[1]) > .25) avviaInerzia(s0.v[0], s0.v[1]);
  };
  pag.addEventListener('touchend', fineScorri, { capture: true }); pag.addEventListener('touchcancel', fineScorri, { capture: true });
  // doppio tocco con un dito (quando il dito scorre): zoom 2,5× sul punto, di nuovo per tornare al 100%
  let ultimoTap = { t: 0, x: 0, y: 0 };
  pag.addEventListener('touchend', e => {
    if (e.touches.length || e.changedTouches.length !== 1 || (dito && !penna) || gesto) return;
    const t = e.changedTouches[0], n = Date.now();
    if (!tap || n - tap.t > 250 || Math.hypot(t.clientX - tap.x, t.clientY - tap.y) > 10) { ultimoTap.t = 0; return; }   // D: un trascinamento o un palmo non sono un tocco
    if (n - ultimoTap.t < 300 && Math.hypot(t.clientX - ultimoTap.x, t.clientY - ultimoTap.y) < 30) { ultimoTap.t = 0; zoomAnimato(zoom > 1.3 ? 1 : 2.5, t.clientX, t.clientY); }
    else ultimoTap = { t: n, x: t.clientX, y: t.clientY };
  }, { passive: true });
  // su PC: ctrl/⌘ + rotella (o pizzico sul trackpad); trackpad a due dita = scorre (nativo)
  pag.addEventListener('wheel', e => { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); impostaZoom(zoom * Math.exp(-e.deltaY / 200), e.clientX, e.clientY); }, { passive: false });
  const salvaStoria = () => { storia.push(foto()); if (storia.length > 60) storia.shift(); futuro.length = 0; };
  // --- v0.39.1: righello (trascina per spostarlo, ⟳ per ruotarlo; la penna lungo il bordo traccia dritto) ---
  const rig = { on: false, x: 150, y: 300, a: 0, L: 700 };
  const righello = h('div.mano-righello', { hidden: true }, h('span.mano-righello-gradi'), h('button.mano-righello-ruota', { 'aria-label': 'Ruota il righello' }, '⟳'));
  box.append(righello);
  function posRighello(): void {
    righello.hidden = !rig.on; if (!rig.on) return;
    righello.style.left = rig.x * scala + 'px'; righello.style.top = rig.y * scala + 'px';
    righello.style.width = rig.L * scala + 'px'; righello.style.height = Math.max(34, 60 * scala) + 'px';
    righello.style.transform = 'rotate(' + rig.a + 'rad)';
    (righello.firstChild as HTMLElement).textContent = Math.round(((-rig.a * 180 / Math.PI) % 360 + 360) % 360) + '°';
  }
  {
    let tr: { tipo: 'sposta' | 'ruota'; p0: number[]; x0: number; y0: number } | null = null, id = -1;
    const pf = (e: PointerEvent) => { const r = box.getBoundingClientRect(); return [(e.clientX - r.left) / scala, (e.clientY - r.top) / scala]; };
    righello.addEventListener('pointerdown', e => { e.preventDefault(); e.stopPropagation(); id = e.pointerId; try { righello.setPointerCapture(id); } catch (_) { /* */ }
      tr = { tipo: (e.target as HTMLElement).classList.contains('mano-righello-ruota') ? 'ruota' : 'sposta', p0: pf(e), x0: rig.x, y0: rig.y }; });
    righello.addEventListener('pointermove', e => { if (!tr || e.pointerId !== id) return; e.preventDefault(); const p = pf(e);
      if (tr.tipo === 'sposta') { rig.x = tr.x0 + p[0] - tr.p0[0]; rig.y = tr.y0 + p[1] - tr.p0[1]; }
      else { let a = Math.atan2(p[1] - rig.y, p[0] - rig.x); for (const k of [0, Math.PI / 4, Math.PI / 2, -Math.PI / 4, -Math.PI / 2, Math.PI, -Math.PI]) if (Math.abs(a - k) < .05) a = k; rig.a = a; }   // si ferma a 0°, 45°, 90°
      posRighello(); });
    const stop = () => { tr = null; id = -1; }; righello.addEventListener('pointerup', stop); righello.addEventListener('pointercancel', stop);
  }
  /** Se il tratto parte vicino al bordo del righello, lo proietta sul bordo (riga dritta). */
  function lungoRighello(p: number[][]): number[][] | null {
    if (!rig.on || p.length < 2) return null;
    const c = Math.cos(rig.a), si = Math.sin(rig.a), dist = (q: number[]) => -(q[0] - rig.x) * si + (q[1] - rig.y) * c, lungo = (q: number[]) => (q[0] - rig.x) * c + (q[1] - rig.y) * si;
    const d0 = dist(p[0]); if (d0 > 6 / zoom || d0 < -28 / zoom) return null;   // a filo del bordo superiore (da fuori)
    const off = -spessore() / 2 - 1, ts = p.map(lungo), a = Math.min(...ts), b = Math.max(...ts);
    const pt = (t: number) => [arrot(rig.x + t * c - off * si), arrot(rig.y + t * si + off * c), 50];
    return [pt(ts[0] <= ts[ts.length - 1] ? a : b), pt(ts[0] <= ts[ts.length - 1] ? b : a)];
  }
  // --- v0.39.1: pagine con miniature ---
  const nPagine = () => Math.max(1, Math.ceil(m.h / PAGINA));
  function vaiPagina(k: number): void { pag.scrollTop = k * PAGINA * scala; ridisegna(); }
  function pagine(): void {
    caricaImmaginiMano(m).then(() => {
      const n = nPagine(), s = 150 / LARG, cv2 = document.createElement('canvas'); cv2.width = 150; cv2.height = Math.ceil(n * PAGINA * s);
      disegnaMano(cv2.getContext('2d')!, { ...m, h: n * PAGINA }, s, true);
      const griglia = h('div.mano-miniature');
      const fs = foglio({ titolo: '📑 Pagine (' + n + ')', corpo: h('div.modulo', null, griglia,
        h('div.bottoni', null, h('button.btn', { onclick: () => { salvaStoria(); m.h = (nPagine() + 1) * PAGINA; dimensiona(); cambia(); fs.chiudi(); vaiPagina(nPagine() - 1); } }, '＋ Nuova pagina in fondo'))) });
      for (let k = 0; k < n; k++) {
        const c = document.createElement('canvas'); c.width = 150; c.height = Math.round(PAGINA * s);
        c.getContext('2d')!.drawImage(cv2, 0, k * PAGINA * s, 150, PAGINA * s, 0, 0, 150, PAGINA * s);
        griglia.append(h('div.mano-mini', null, h('button.mano-mini-pag', { onclick: () => { fs.chiudi(); vaiPagina(k); }, 'aria-label': 'Vai a pagina ' + (k + 1) }, c), h('div.mano-mini-piede', null, h('span', null, String(k + 1)),
          ...(n > 1 ? [h('button.btn-testo', { 'aria-label': 'Elimina pagina ' + (k + 1), onclick: async () => { if (await chiedi('Eliminare la pagina ' + (k + 1) + '?', [{ testo: 'Elimina', valore: 'si', pericolo: true }], 'Puoi annullare con ↶') !== 'si') return; salvaStoria();
            const y0 = k * PAGINA, y1 = y0 + PAGINA, sposta1 = (y: number) => y >= y1 ? y - PAGINA : y, inPag = (q: number[]) => q[1] >= y0 && q[1] < y1, sp = (q: number[]) => [q[0], sposta1(q[1]), q[2]];
            // U-198: un tratto che attraversa il bordo perde la parte sulla pagina eliminata (prima restava intero e finiva sopra la pagina dopo)
            m.t = m.t.map(decodTratto).flatMap(t => t.p.some(inPag) ? tagliaTratto(t, inPag, sp) : [codTratto(t.c, t.w, t.k, t.p.map(sp), t.f)]);
            m.im = (m.im || []).filter(a => !(a.y >= y0 && a.y < y1)).map(a => ({ ...a, y: sposta1(a.y) }));
            if (m.mp) m.mp = m.mp.filter(a => !(a.y >= y0 && a.y < y1)).map(a => ({ ...a, y: sposta1(a.y) }));
            m.h = Math.max(PAGINA, m.h - PAGINA); dimensiona(); cambia(); fs.chiudi(); pagine(); } }, '🗑')] : []))));
      }
    });
  }
  // --- lazo (seleziona tratti e allegati, sposta, elimina, trasforma in carta) ---
  let sel: Set<number> = new Set(), selIm: Set<number> = new Set(), poligono: number[][] | null = null, trascina: number[] | null = null, spost = [0, 0];
  const dentro = (p: number[], poly: number[][]) => { let c = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const a = poly[i], b = poly[j]; if ((a[1] > p[1]) !== (b[1] > p[1]) && p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]) c = !c; } return c; };
  function riquadro(): number[] | null {
    if (!sel.size && !selIm.size) return null; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    sel.forEach(i => decodTratto(m.t[i]).p.forEach(q => { x0 = Math.min(x0, q[0]); y0 = Math.min(y0, q[1]); x1 = Math.max(x1, q[0]); y1 = Math.max(y1, q[1]); }));
    selIm.forEach(i => { const a = m.im![i]; x0 = Math.min(x0, a.x); y0 = Math.min(y0, a.y); x1 = Math.max(x1, a.x + a.w); y1 = Math.max(y1, a.y + a.h); });
    return [x0 - 10, y0 - 10, x1 + 10, y1 + 10];
  }
  function disegnaSel(): void {
    pulisciVivo();
    if (poligono && poligono.length > 1) { gv.setLineDash([6, 6]); gv.strokeStyle = '#4c6ef5'; gv.lineWidth = 1.5; gv.beginPath(); poligono.forEach((q, i) => i ? gv.lineTo(q[0] * scala, q[1] * scala) : gv.moveTo(q[0] * scala, q[1] * scala)); gv.stroke(); gv.setLineDash([]); }
    const r = riquadro(); if (!r) return;
    if (spost[0] || spost[1]) { sel.forEach(i => { const t = decodTratto(m.t[i]); tracciaTratto(gv, { ...t, p: t.p.map(q => [q[0] + spost[0], q[1] + spost[1], q[2]]) }, scala); }); }
    gv.setLineDash([5, 4]); gv.strokeStyle = '#4c6ef5'; gv.lineWidth = 1.5; gv.strokeRect((r[0] + spost[0]) * scala, (r[1] + spost[1]) * scala, (r[2] - r[0]) * scala, (r[3] - r[1]) * scala); gv.setLineDash([]);
  }
  function sposta(dx: number, dy: number): void {
    if (!dx && !dy) return; salvaStoria();
    sel.forEach(i => { const t = decodTratto(m.t[i]); m.t[i] = codTratto(t.c, t.w, t.k, t.p.map(q => [q[0] + dx, q[1] + dy, q[2]]), t.f); });   // U-197: il riempimento segue la forma
    selIm.forEach(i => { const a = m.im![i]; m.im![i] = { ...a, x: a.x + dx, y: a.y + dy }; });
    if (fm) fm.libera(Array.from(sel), Array.from(selIm));
    ridisegna(); cambia();
  }
  function annullaSel(): void { sel = new Set(); selIm = new Set(); poligono = null; spost = [0, 0]; disegnaSel(); aggiornaAzioni(); }
  const azioni = h('div.mano-azioni');
  function aggiornaAzioni(): void {
    svuota(azioni); const n = sel.size + selIm.size; azioni.hidden = !n; if (!n) return;
    azioni.append(h('span.tenue.piccolo', null, (sel.size ? sel.size + (sel.size === 1 ? ' tratto' : ' tratti') : '') + (sel.size && selIm.size ? ' + ' : '') + (selIm.size ? selIm.size + (selIm.size === 1 ? ' allegato' : ' allegati') : '') + ' · trascina per spostare'),
      h('button.btn-testo', { onclick: () => { salvaStoria(); m.t = m.t.filter((_s, i) => !sel.has(i)); m.im = (m.im || []).filter((_s, i) => !selIm.has(i)); ridisegna(); cambia(); annullaSel(); } }, '🗑 Elimina'),
      h('button.btn-testo', { onclick: () => { APPUNTI_MANO = { t: Array.from(sel).map(i => m.t[i]), im: Array.from(selIm).map(i => m.im![i]) }; avviso('Copiato: incollalo con 📋 anche in un altro appunto', 2000); aggiornaBarra(); } }, '📄 Copia'),
      h('button.btn-testo', { onclick: () => { salvaStoria(); const nt = Array.from(sel).map(i => { const t = decodTratto(m.t[i]); return codTratto(t.c, t.w, t.k, t.p.map(q => [q[0] + 24, q[1] + 24, q[2]]), t.f); }); const ni = Array.from(selIm).map(i => ({ ...m.im![i], x: m.im![i].x + 24, y: m.im![i].y + 24 }));
        const a = m.t.length, b = (m.im || []).length; m.t.push(...nt); m.im = (m.im || []).concat(ni); sel = new Set(nt.map((_x, k) => a + k)); selIm = new Set(ni.map((_x, k) => b + k)); if (fm) fm.libera(Array.from(sel), Array.from(selIm)); ridisegna(); cambia(); aggiornaAzioni(); } }, '⧉ Duplica'),
      ...(sel.size ? COLORI.concat(PREF_MANO.extra).map(c => h('button.mano-colore.piccolo', { 'aria-label': 'Ricolora', style: { background: c, width: '22px', height: '22px', minWidth: '22px', borderRadius: '50%' }, onclick: () => { salvaStoria(); sel.forEach(i => { const t = decodTratto(m.t[i]); m.t[i] = codTratto(c, t.w, t.k, t.p, t.f ? c : undefined); }); ridisegna(); cambia(); } })) : []),
      ...(allaCarta && sel.size ? [h('button.btn-testo', { onclick: () => cartaDaSelezione() }, '🃏 Diventa flashcard')] : []),
      h('button.btn-testo', { onclick: annullaSel }, 'Fine'));
  }
  async function cartaDaSelezione(): Promise<void> {
    const r = riquadro()!, parte: Mano = { t: Array.from(sel).map(i => { const t = decodTratto(m.t[i]); return codTratto(t.c, t.w, t.k, t.p.map(q => [q[0] - r[0] + 20, q[1] - r[1] + 20, q[2]]), t.f); }), h: r[3] - r[1] + 40, sf: 'bianco' };
    avviso('✨ Leggo la selezione…', 15000);
    let t = '';
    try { t = await leggiImmagine('Trascrivi fedelmente il testo scritto a mano (italiano, chimica/biologia/fisica). Restituisci solo il testo, su una riga; formule con simboli corretti.' + suggScrittura('scrittura'), immagineMano(parte, 800)); }
    catch (e: any) { avviso(String(e.message || e), 8000); return; }
    t = t.replace(/^```\w*\s*|```$/g, '').replace(/\s+/g, ' ').trim();
    const f = h('input.campo', { value: t.includes('::') ? t.split('::')[0].trim() : t }) as HTMLInputElement, rr = h('input.campo', { value: t.includes('::') ? t.split('::').slice(1).join('::').trim() : '', placeholder: 'Risposta (o lascia vuoto e usa {{…}} nella domanda)' }) as HTMLInputElement;
    foglio({ titolo: '🃏 Flashcard dalla selezione', etichettaSalva: 'Crea', corpo: h('div.modulo', null, h('div.tenue.piccolo', null, 'Controlla la trascrizione: diventa una riga «domanda :: risposta» nel testo dell\'appunto.'), f, rr),
      salva: () => { if (!f.value.trim()) return false; allaCarta!('- ' + f.value.trim() + (rr.value.trim() ? ' :: ' + rr.value.trim() : '')); annullaSel(); } });
  }
  // --- scarabocchio per cancellare (come GoodNotes): zig-zag rapido sopra dei tratti ---
  function eScarabocchio(p: number[][]): boolean {
    if (p.length < 12) return false;
    let inv = 0, dir = 0, lung = 0;
    for (let i = 1; i < p.length; i++) { const dx = p[i][0] - p[i - 1][0]; lung += Math.hypot(dx, p[i][1] - p[i - 1][1]); const dd = Math.sign(dx); if (dd && dir && dd !== dir) inv++; if (dd) dir = dd; }
    const xs = p.map(q => q[0]), ys = p.map(q => q[1]), w = Math.max(...xs) - Math.min(...xs), hh = Math.max(...ys) - Math.min(...ys);
    return inv >= 6 && lung > 3 * Math.max(w, 40 / zoom) && hh < 140 / zoom;
  }
  function cancellaSotto(p: number[][]): boolean {
    const xs = p.map(q => q[0]), ys = p.map(q => q[1]), r = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
    const prima = m.t.length;
    m.t = m.t.filter(s => decodTratto(s).p.filter(q => q[0] >= r[0] && q[0] <= r[2] && q[1] >= r[1] && q[1] <= r[3]).length < 2);
    return m.t.length !== prima;
  }
  // --- v0.41: calcoli scritti a mano dopo «=» (come Math Notes): l'AI LEGGE l'espressione, il conto lo fa l'app ---
  let timerUguale = 0;
  const bboxT = (p: number[][]) => { const xs = p.map(q => q[0]), ys = p.map(q => q[1]); return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]; };
  function eUguale(a: number[][], b: number[][]): boolean {
    const trattino = (p: number[][]) => { const r = bboxT(p), w = r[2] - r[0], hh = r[3] - r[1]; return p.length >= 2 && w >= 8 && w <= 160 && hh < Math.max(6, w * .3) && lungTratto(p) < w * 1.4; };
    if (!trattino(a) || !trattino(b)) return false;
    const ra = bboxT(a), rb = bboxT(b), wa = ra[2] - ra[0], wb = rb[2] - rb[0];
    const sovr = Math.min(ra[2], rb[2]) - Math.max(ra[0], rb[0]), gap = Math.abs((ra[1] + ra[3]) / 2 - (rb[1] + rb[3]) / 2);
    return wa / wb > .45 && wa / wb < 2.2 && sovr > .5 * Math.min(wa, wb) && gap > 3 && gap < Math.max(wa, wb) * .9;
  }
  async function controllaUguale(): Promise<void> {
    if (m.t.length < 3) return;
    const ta = decodTratto(m.t[m.t.length - 2]), tb = decodTratto(m.t[m.t.length - 1]);
    if (ta.k === 'e' || tb.k === 'e' || !eUguale(ta.p, tb.p)) return;
    const ra = bboxT(ta.p), rb = bboxT(tb.p), x0 = Math.min(ra[0], rb[0]), x1 = Math.max(ra[2], rb[2]), yc = (ra[1] + ra[3] + rb[1] + rb[3]) / 4, banda = Math.max(45, (x1 - x0) * 1.3);
    const riga = m.t.slice(0, -2).map(decodTratto).filter(t => { if (t.k === 'e') return false; const r = bboxT(t.p), c = (r[1] + r[3]) / 2; return Math.abs(c - yc) < banda && r[2] <= x0 + 4 && r[0] > x0 - 900; });
    if (!riga.length) return;
    const bx = [Math.min(...riga.map(t => bboxT(t.p)[0])), Math.min(...riga.map(t => bboxT(t.p)[1])), x1, Math.max(...riga.map(t => bboxT(t.p)[3]))];
    const parte: Mano = { t: riga.concat([ta, tb]).map(t => codTratto('#000', t.w, 'b', t.p.map(q => [q[0] - bx[0] + 20, q[1] - bx[1] + 20, 50]))), h: bx[3] - bx[1] + 40, sf: 'bianco' };
    avviso('🧮 Leggo il calcolo…', 8000);
    let letto = '';
    try { letto = await leggiImmagine('Nell\'immagine c\'è un\'espressione matematica scritta a mano che finisce con «=». Trascrivi SOLO l\'espressione a sinistra dell\'uguale, su una riga, in forma calcolabile: * per moltiplicare, / per dividere, ^ per le potenze, sqrt() per la radice, parentesi dove servono; numeri con la virgola come scritti. Niente altro testo.' + suggScrittura('calcolo'), immagineMano({ ...parte, h: Math.max(parte.h, 80) }, 700)); }
    catch (e: any) { avviso(String(e.message || e), 5000); return; }
    letto = letto.replace(/^```\w*|```$/g, '').replace(/=\s*$/, '').split('\n')[0].trim();
    const campo = h('input.campo', { value: letto, inputmode: 'text', autocapitalize: 'off' }) as HTMLInputElement, esito = h('div.calcolo-esito');
    const ricalcola = () => { try { esito.textContent = '= ' + Calcolo.formatta(Calcolo.valuta(campo.value)); esito.classList.remove('errore'); } catch (e: any) { esito.textContent = e.message; esito.classList.add('errore'); } };
    campo.addEventListener('input', ricalcola); ricalcola();
    foglio({ titolo: '🧮 Calcolo', etichettaSalva: 'Scrivi', corpo: h('div.modulo', null, h('div.tenue.piccolo', null, 'Ho letto così (controlla che ogni cifra sia giusta, correggi se serve):'), campo, esito),
      salva: () => { let r: number; try { r = Calcolo.valuta(campo.value); } catch (_) { return false; }
        // v0.43 memoria: se l'utente ha corretto la lettura, impara quali segni della sua grafia vengono confusi
        if (campo.value.replace(/\s/g, '') !== letto.replace(/\s/g, '')) { const a = letto.replace(/\s/g, ''), bb = campo.value.replace(/\s/g, ''); if (a.length === bb.length) for (let k = 0; k < a.length; k++) { if (a[k] !== bb[k]) { MemoriaIA.nota('calcolo', 'correzione', a[k], bb[k]); MemoriaIA.nota('scrittura', 'correzione', a[k], bb[k], .5); } } else MemoriaIA.nota('calcolo', 'correzione', a, bb); } scriviRisultato(Calcolo.formatta(r), x1 + 10, yc, Math.max(28, (x1 - x0) * 1.2), tb.c); } });
  }
  function scriviRisultato(t: string, x: number, yc: number, alto: number, c: string): void {
    const cv2 = document.createElement('canvas'), px = 3, font = 'italic ' + Math.round(alto * px) + 'px "Bradley Hand", "Segoe Print", "Comic Sans MS", "Chalkboard SE", cursive';
    const g2 = cv2.getContext('2d')!; g2.font = font; const w = Math.ceil(g2.measureText(t).width) + 8 * px;
    cv2.width = w; cv2.height = Math.round(alto * 1.4 * px); g2.font = font; g2.fillStyle = m.tm === 'scuro' && SCURI.has(c) ? '#e9edf6' : c; g2.textBaseline = 'middle'; g2.fillText(t, 4 * px, cv2.height / 2);
    salvaStoria(); m.im = m.im || []; m.im.push({ s: cv2.toDataURL('image/png'), x: Math.round(x), y: Math.round(yc - alto * .7), w: Math.round(w / px), h: Math.round(cv2.height / px), r: 1 });
    ridisegna(); cambia(); try { Tocco.clic(.7); } catch (_) { /* */ }
  }
  // --- input ---
  let cur: number[][] | null = null, idPuntatore = -1, puntoInizio: number[] | null = null;
  const arrot = (x: number) => Math.round(x * 10) / 10;
  const punto = (e: PointerEvent): number[] => { const r = vivo.getBoundingClientRect(); return [arrot((e.clientX - r.left + pag.scrollLeft) / scala), arrot((e.clientY - r.top + pag.scrollTop) / scala), Math.round((e.pointerType === 'pen' ? (e.pressure || .5) : .5) * 100)]; };
  const scrive = (e: PointerEvent) => e.pointerType === 'pen' || e.pointerType === 'mouse' || (e.pointerType === 'touch' && dito && !penna);
  // lo spessore resta uguale sullo schermo: ingrandendo scrivi più fine (come Note e GoodNotes)
  const spessore = () => arrot((strumento === 'evid' ? 22 : 3) * PREF_MANO.w / zoom);
  const tipoK = () => strumento === 'evid' ? 'e' : PREF_MANO.tipo;
  const riempi = () => strumento === 'forma' && PREF_MANO.riempi ? colore : undefined;
  // tenuta: forma agganciata mentre la penna resta giù (sposta/ridimensiona/ruota attorno al centro)
  let tenuta: { base: number[][]; c: number[]; r0: number[]; chiusa: boolean } | null = null, timerTieni = 0, ultimoGrezzo: number[] = [0, 0], liscio: number[] | null = null;
  const inkV = () => m.tm === 'scuro' && SCURI.has(colore) ? '#e9edf6' : colore;
  let rafVivo = 0, vivoDa = false, predetti: number[][] = [];
  function disegnaVivo(): void {
    rafVivo = 0; if (!cur || !vivoDa) return; vivoDa = false;
    const rr = rig.on ? lungoRighello(cur) : null;
    mostraVivo(rr || cur.concat(predetti));
  }
  const mostraVivo = (pts: number[][], f?: string) => { pulisciVivo(); gv.lineCap = 'round'; gv.lineJoin = 'round'; tracciaTratto(gv, { c: inkV(), w: spessore(), k: tipoK(), p: pts, ...(f ? { f } : {}) }, scala, false); };   // E: tratto ancora aperto (punta non chiusa)
  function aggancia(): void {
    if (!cur || tenuta || strumento === 'gomma' || strumento === 'lazo' || strumento === 'forma' || !PREF_MANO.tieni) return;
    const fr = riconosciForma(cur); if (!fr) return;
    const xs = fr.pts.map(q => q[0]), ys = fr.pts.map(q => q[1]);
    const c = fr.chiusa ? [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2] : [fr.pts[0][0], fr.pts[0][1]];
    tenuta = { base: fr.pts, c, r0: ultimoGrezzo.slice(), chiusa: fr.chiusa }; cur = fr.pts.map(q => q.slice());
    mostraVivo(cur); try { Tocco.clic(.7); } catch (_) { /* senza audio */ } if (navigator.vibrate) navigator.vibrate(8);
  }
  vivo.addEventListener('pointerdown', e => {
    if (sospeso) { pulisciVivo(); sospeso = false; }
    if (e.pointerType === 'pen' && !penna) { penna = true; aggiornaBarra(); avviso('✏️ Penna riconosciuta: ora il dito scorre il foglio', 2000); }   // F: prima una nota fissa nella barra
    if (!scrive(e) || cur || gst) return;
    e.preventDefault(); try { vivo.setPointerCapture(e.pointerId); } catch (_) { /* puntatore sintetico */ } idPuntatore = e.pointerId;
    pulisciVivo();
    if (strumento === 'lazo') {
      const p = punto(e), r = riquadro();
      if (r && p[0] >= r[0] && p[0] <= r[2] && p[1] >= r[1] && p[1] <= r[3]) { trascina = p; spost = [0, 0]; cur = [p]; return; }
      sel = new Set(); selIm = new Set(); aggiornaAzioni(); poligono = [p]; cur = [p]; return;
    }
    clearTimeout(timerUguale);
    salvaStoria(); cur = [punto(e)]; puntoInizio = cur[0].slice(); liscio = cur[0].slice(); ultimoGrezzo = cur[0].slice(); tenuta = null;
    if (strumento === 'gomma') cancellaVicino(cur[0]);
    if (strumento === 'penna' || strumento === 'evid') { clearTimeout(timerTieni); timerTieni = window.setTimeout(aggancia, 550); }
  });
  // v0.41.4: anteprima della punta quando la penna è sospesa (Lenovo Tab Pen, S Pen, Apple Pencil su M2+): mostra dove cadrà l'inchiostro
  let sospeso = false;
  vivo.addEventListener('pointermove', e => {
    if (e.pointerType !== 'pen' || e.buttons || cur) return;
    const r = vivo.getBoundingClientRect(), x = e.clientX - r.left + pag.scrollLeft, y = e.clientY - r.top + pag.scrollTop, rr = Math.max(2, (strumento === 'gomma' ? 14 * PREF_MANO.w : spessore() / 2) * scala);
    pulisciVivo(); gv.beginPath(); gv.arc(x, y, rr, 0, Math.PI * 2);
    gv.fillStyle = strumento === 'gomma' ? 'rgba(120,130,160,.25)' : inkV(); gv.globalAlpha = strumento === 'gomma' ? 1 : .45; gv.fill(); gv.globalAlpha = 1; sospeso = true;
  }, { passive: true });
  vivo.addEventListener('pointerleave', () => { if (sospeso && !cur) { pulisciVivo(); sospeso = false; } });
  vivo.addEventListener('pointermove', e => {
    if (!cur || e.pointerId !== idPuntatore) return; e.preventDefault();
    const evs = (e as any).getCoalescedEvents ? (e as any).getCoalescedEvents() : [e];
    for (const ev of evs.length ? evs : [e]) {
      const grezzo = punto(ev), u = cur[cur.length - 1];
      if (strumento === 'lazo') { const p = grezzo; if (trascina) spost = [p[0] - trascina[0], p[1] - trascina[1]]; else if (poligono) poligono.push(p); disegnaSel(); continue; }
      if (strumento === 'forma') { mostraVivo(formaDa(PREF_MANO.forma, puntoInizio || cur[0], grezzo), riempi()); ultimoGrezzo = grezzo; continue; }
      if (tenuta) {   // forma agganciata: ruota e ridimensiona seguendo la penna
        const t = tenuta, v0 = [t.r0[0] - t.c[0], t.r0[1] - t.c[1]], v1 = [grezzo[0] - t.c[0], grezzo[1] - t.c[1]];
        const k = Math.hypot(v1[0], v1[1]) / (Math.hypot(v0[0], v0[1]) || 1), a = Math.atan2(v1[1], v1[0]) - Math.atan2(v0[1], v0[0]), co = Math.cos(a) * k, si = Math.sin(a) * k;
        cur = t.base.map(q => { const x = q[0] - t.c[0], y = q[1] - t.c[1]; return [arrot(t.c[0] + x * co - y * si), arrot(t.c[1] + x * si + y * co), 50]; });
        mostraVivo(cur); continue;
      }
      if (Math.abs(grezzo[0] - ultimoGrezzo[0]) + Math.abs(grezzo[1] - ultimoGrezzo[1]) > 3 / zoom && (strumento === 'penna' || strumento === 'evid')) { clearTimeout(timerTieni); timerTieni = window.setTimeout(aggancia, 550); }
      ultimoGrezzo = grezzo;
      // stabilizzazione: media mobile esponenziale (0 = nessuna, 10 = molto morbida)
      const f = strumento === 'gomma' ? 1 : 1 - PREF_MANO.stab * .085;
      liscio = liscio ? [liscio[0] + (grezzo[0] - liscio[0]) * f, liscio[1] + (grezzo[1] - liscio[1]) * f] : grezzo.slice();
      const p = [arrot(liscio[0]), arrot(liscio[1]), grezzo[2]];
      if (Math.abs(p[0] - u[0]) + Math.abs(p[1] - u[1]) < 2 / zoom) continue;
      if (strumento === 'gomma') { cancellaVicino(p); cur.push(p); continue; }
      cur.push(p); vivoDa = true;
    }
    // Penna C (09/12): il tratto vivo si disegna una volta per fotogramma (prima a ogni evento); i punti predetti dal browser
    // (getPredictedEvents) allungano solo la punta a schermo, passati dalla stessa stabilizzazione, e non si salvano mai
    if (vivoDa && (strumento === 'penna' || strumento === 'evid') && !tenuta) {
      const gp = (e as PointerEvent & { getPredictedEvents?: () => PointerEvent[] }).getPredictedEvents, pr = typeof gp === 'function' ? gp.call(e) : [], f = 1 - PREF_MANO.stab * .085;
      let l = liscio ? liscio.slice() : null; predetti = [];
      for (const ev of pr.slice(0, 3)) { const q = punto(ev); l = l ? [l[0] + (q[0] - l[0]) * f, l[1] + (q[1] - l[1]) * f] : q; predetti.push([arrot(l[0]), arrot(l[1]), q[2]]); }
      if (!rafVivo) rafVivo = requestAnimationFrame(disegnaVivo);
    }
    if (cur[cur.length - 1][1] > m.h - 150) { m.h = (Math.floor(m.h / PAGINA) + 1) * PAGINA; dimensiona(); }   // arrivato in fondo: nuova pagina
  });
  const fine = (e: PointerEvent) => {
    if (!cur || e.pointerId !== idPuntatore) return;
    if (strumento === 'lazo') {
      if (trascina) { sposta(spost[0], spost[1]); spost = [0, 0]; trascina = null; }
      else if (poligono && poligono.length > 3) { const poly = poligono;
        if (PREF_MANO.lazo !== 'allegati') m.t.forEach((s, i) => { const pts = decodTratto(s).p; if (pts.filter(q => dentro(q, poly)).length > pts.length / 2) sel.add(i); });
        if (PREF_MANO.lazo !== 'inchiostro') (m.im || []).forEach((a, i) => { if (dentro([a.x + a.w / 2, a.y + a.h / 2], poly)) selIm.add(i); }); }
      poligono = null; cur = null; idPuntatore = -1; disegnaSel(); aggiornaAzioni(); return;
    }
    clearTimeout(timerTieni);
    if (strumento === 'forma') {
      const pts = formaDa(PREF_MANO.forma, puntoInizio || cur[0], ultimoGrezzo);
      if (lungTratto(pts) > 6) { m.t.push(codTratto(colore, spessore(), tipoK(), pts, riempi())); if (fm) fm.taglia(); } else storia.pop();
      cur = null; tenuta = null; idPuntatore = -1; ridisegna(); cambia(); return;
    }
    if (!tenuta && strumento === 'penna' && PREF_MANO.scarab && eScarabocchio(cur) && cancellaSotto(cur)) { cur = null; idPuntatore = -1; ridisegna(); cambia(); avviso('Cancellato con lo scarabocchio', 1500); return; }
    if (rafVivo) { cancelAnimationFrame(rafVivo); rafVivo = 0; } vivoDa = false; predetti = [];
    // Penna C: la stabilizzazione resta indietro di qualche unità; l'ultimo punto è dove la penna si è alzata
    if (!tenuta && strumento !== 'gomma' && cur.length > 1) { const u = cur[cur.length - 1], q = punto(e); if (Math.hypot(q[0] - u[0], q[1] - u[1]) > .5) cur.push([q[0], q[1], u[2]]); }
    const sulBordo = !tenuta && strumento !== 'gomma' ? lungoRighello(cur) : null;
    if (sulBordo) cur = sulBordo;
    else if (!tenuta && (PREF_MANO.auto || strumento === 'evid') && strumento !== 'gomma') {   // forma automatica / evidenziatore dritto
      const fr = riconosciForma(cur); if (fr && (strumento !== 'evid' || fr.nome === 'linea')) cur = fr.pts;
    }
    if (strumento !== 'gomma') { m.t.push(codTratto(colore, spessore(), tipoK(), cur)); if (fm) fm.taglia(); }
    cur = null; tenuta = null; idPuntatore = -1; ridisegna(); cambia();
    clearTimeout(timerUguale); if (strumento === 'penna' && PREF_MANO.calcoli && Spiega.attiva) timerUguale = window.setTimeout(controllaUguale, 800);
  };
  vivo.addEventListener('pointerup', fine); vivo.addEventListener('pointercancel', fine);
  // Scribble di iPadOS: sulla tela i tocchi dello stilo non devono diventare testo né scorrere la pagina
  vivo.addEventListener('touchstart', e => { const t = e.touches[0] as any; if (e.touches.length === 1 && ((t && t.touchType === 'stylus') || (dito && !penna))) e.preventDefault(); }, { passive: false });
  vivo.addEventListener('touchmove', e => { const t = e.touches[0] as any; if (e.touches.length === 1 && ((t && t.touchType === 'stylus') || (dito && !penna))) e.preventDefault(); }, { passive: false });
  function cancellaVicino(p: number[]): void {
    const r = 14 * PREF_MANO.w / zoom, vic = (q: number[]) => Math.abs(q[0] - p[0]) < r && Math.abs(q[1] - p[1]) < r;
    let cambiato = false;
    if (PREF_MANO.gomma === 'parziale') {   // gomma parziale: taglia solo dove passa
      const nuovi: string[] = [];
      for (const s of m.t) { const t = decodTratto(s); if (!t.p.some(vic)) { nuovi.push(s); continue; } cambiato = true;
        nuovi.push(...tagliaTratto(t, vic)); }
      m.t = nuovi;
    } else { const prima = m.t.length; m.t = m.t.filter(s => !decodTratto(s).p.some(vic)); cambiato = m.t.length !== prima; }
    if (cambiato) ridisegna();
  }
  /** v0.36: inserisce immagini (pagine PDF, slide, foto) dove stai guardando, una sotto l'altra. */
  function inserisci(l: { s: string; w: number; h: number }[]): void {
    if (!l.length) return; salvaStoria();
    let y = Math.round(pag.scrollTop / scala) + 20;
    // 25/12: appunto già chiuso mentre il file si preparava: nessuno guarda, quindi sotto a tutto, mai sopra ciò che è scritto
    const occ = Math.max(0, ...(m.im || []).map(a => a.y + a.h), ...(pag.isConnected ? [] : [...(m.mp || []).map(a => a.y + a.h), ...m.t.flatMap(x => decodTratto(x).p.map(q => q[1]))]));
    if (occ > y) y = occ + 20;
    m.im = m.im || [];
    // 26/12: dentro Claude Drive è in sola lettura, le immagini degli appunti non partono mai
    if (IN_ARTEFATTO) setTimeout(() => void Stato.scritto().then(() => Stato.nonSalvati || avviso(l.length === 1 ? 'Foto salvata solo su questo dispositivo. Per averla ovunque, aggiungila dall’app sul sito.' : 'Pagine salvate solo su questo dispositivo. Per averle ovunque, aggiungile dall’app sul sito.', 12000)));   // chi inserisce salva subito dopo: si dice a scrittura finita
    for (const x of l) { const w = LARG - 80, hh = Math.round(w * x.h / x.w); m.im.push({ s: x.s, x: 40, y, w, h: hh }); if (fm) fm.libera([], [m.im.length - 1]); y = m.im[m.im.length - 1].y + hh + 24; }
    if (y + 200 > m.h) m.h = Math.ceil((y + 400) / 100) * 100;
    dimensiona(); cambia();
  }
  const incolla = () => { const c = APPUNTI_MANO!; salvaStoria(); const dy = Math.round(pag.scrollTop / scala) + 40; const ys = c.t.flatMap(s => decodTratto(s).p.map(q => q[1])).concat(c.im.map(a => a.y)); const y0 = ys.length ? Math.min(...ys) : 0;
        m.t.push(...c.t.map(s => { const t = decodTratto(s); return codTratto(t.c, t.w, t.k, t.p.map(q => [q[0], q[1] - y0 + dy, q[2]]), t.f); })); m.im = (m.im || []).concat(c.im.map(a => ({ ...a, y: a.y - y0 + dy })));
        if (fm) fm.libera(c.t.map((_x, k) => m.t.length - c.t.length + k), c.im.map((_x, k) => m.im!.length - c.im.length + k)); ridisegna(); cambia(); };
  // --- barra strumenti ---
  const barra = h('div.mano-barra');
  const COLORI = ['#1f2a44', '#1c7ed6', '#e03131', '#2f9e44', '#f59f00'];
  const NOMI_COLORI: Record<string, string> = { '#1f2a44': 'blu notte', '#1c7ed6': 'blu', '#e03131': 'rosso', '#2f9e44': 'verde', '#f59f00': 'arancione' };
  // F (09/12): la barra sta su una riga anche a 360 px (prima 21 pulsanti in una riga che scorreva). Strumenti, un cerchio per i colori,
  // annulla/ripeti e ⋯ con il resto (sfondo, righello, pagine, tutto schermo, lettura AI…). Lo strumento attivo toccato di nuovo apre le sue
  // opzioni; ▴ riduce la barra allo strumento attivo con annulla e ripeti. Tutorial «manobarra». Ha preso il posto del pilota D5.4 sulla penna.
  function aggiornaBarra(): void {
    svuota(barra);
    const b = (t: string | Node, att: boolean, f: () => void, titolo: string) => h('button' + (att ? '.attivo' : ''), { type: 'button', title: titolo, 'aria-label': titolo, onclick: () => { f(); aggiornaBarra(); } }, t);
    const apri = (k: typeof opzioni) => { opzioni = opzioni === k ? '' : k; };
    const gruppo = (cl: string, eti: string, ...x: HTMLElement[]) => h('div.mano-gruppo.' + cl, { role: 'group', 'aria-label': eti }, ...x);
    barra.classList.toggle('chiusa', PREF_MANO.barraChiusa);
    const forme: Record<string, string> = { linea: '╱', freccia: '↗', rett: '▭', ellisse: '◯', triangolo: '△' };
    const attrezzi = [
      b('✒️', strumento === 'penna', () => { if (strumento === 'penna') apri('penna'); strumento = 'penna'; annullaSel(); }, 'Penna (tocca di nuovo per tipo e spessore)'),
      b('🖍', strumento === 'evid', () => { if (strumento === 'evid') apri('penna'); strumento = 'evid'; }, 'Evidenziatore (tocca di nuovo per lo spessore)'),
      b('🧽', strumento === 'gomma', () => { if (strumento === 'gomma') apri('penna'); strumento = 'gomma'; }, 'Gomma (tocca un tratto; tocca di nuovo per il tipo)'),
      b('➰', strumento === 'lazo', () => { if (strumento === 'lazo') apri('lazo'); strumento = 'lazo'; }, 'Lazo: cerchia tratti o allegati (tocca di nuovo per scegliere cosa selezionare)'),
      b(forme[PREF_MANO.forma], strumento === 'forma', () => { if (strumento === 'forma') apri('forma'); strumento = 'forma'; annullaSel(); }, 'Forme: trascina per disegnare (tocca di nuovo per sceglierle)')];
    attrezzi.forEach(x => x.classList.add('mano-attrezzo'));
    // 11/12 (riordino appunti): ⋯ a gruppi, Foglio e Inserisci; il dito in fondo con due voci brevi (anche col tocco prolungato su ✒️)
    const usaDito = (si: boolean) => { dito = si; pag.classList.toggle('dito', dito); aggiornaBarra(); avviso(dito ? 'Il dito scrive' : 'Il dito scorre la pagina', 1200); };
    const voci = (): VoceTendina[] => { const extra = (o.extra ? o.extra() : []).filter((v): v is NonNullable<VoceTendina> => !!v); return [
      ...extra.filter(v => v.gruppo === 'Foglio'),
      { testo: '🎚 Penna: tipo, spessore, stabilizzazione', gruppo: 'Foglio', attiva: opzioni === 'penna', azione: () => { opzioni = 'penna'; aggiornaBarra(); } },
      { testo: '▦ Foglio: sfondo e contrasto', gruppo: 'Foglio', attiva: opzioni === 'foglio', azione: () => { opzioni = 'foglio'; aggiornaBarra(); } },
      { testo: (rig.on ? '✓ ' : '') + '📏 Righello', gruppo: 'Foglio', attiva: rig.on, azione: () => { rig.on = !rig.on; if (rig.on) { rig.x = pag.scrollLeft / scala + 60; rig.y = pag.scrollTop / scala + 220; rig.L = Math.min(800, (vw / scala) - 120); } posRighello(); aggiornaBarra(); } },
      { testo: '📑 Pagine', gruppo: 'Foglio', azione: pagine },
      zoom !== 1 ? { testo: '🔍 Torna al 100%', gruppo: 'Foglio', azione: () => impostaZoom(1) } : null,
      APPUNTI_MANO ? { testo: '📋 Incolla', gruppo: 'Inserisci', azione: incolla } : null,
      o.mappe ? { testo: '🗺 Collega una mappa', gruppo: 'Inserisci', azione: () => void conFm().then(x => x.inserisci()) } : null,
      ...extra.filter(v => v.gruppo !== 'Foglio').map(v => ({ ...v, gruppo: 'Inserisci' })),
      ...(penna ? [{ testo: '✏️ Penna attiva: il dito scorre', gruppo: 'Dito', azione: () => avviso('Con la penna il dito scorre il foglio e il palmo appoggiato non scrive.', 2500) }]
        : [{ testo: (dito ? '✓ ' : '') + '☝️ Dito: scrive', gruppo: 'Dito', attiva: dito, azione: () => usaDito(true) }, { testo: (dito ? '' : '✓ ') + '☝️ Dito: scorre', gruppo: 'Dito', attiva: !dito, azione: () => usaDito(false) }])]; };
    // tasto multifunzione (regola ⭐ del 06/12): tieni premuto ✒️ per il dito e per tipo e spessore; il tocco resta «penna»
    lungo(attrezzi[0], () => [penna ? null : { t: (dito ? '✓ ' : '') + 'Scrivi col dito', ic: 'dito', f: () => usaDito(true) }, penna ? null : { t: (dito ? '' : '✓ ') + 'Scorri col dito', ic: 'dito', f: () => usaDito(false) },
      { t: 'Tipo, spessore e stabilizzazione', ic: 'penna', f: () => { strumento = 'penna'; opzioni = 'penna'; aggiornaBarra(); } }], 'Penna');
    barra.append(
      h('button.mano-tendina.sempre', { type: 'button', title: 'Strumenti', 'aria-label': PREF_MANO.barraChiusa ? 'Apri gli strumenti' : 'Chiudi gli strumenti', 'aria-expanded': String(!PREF_MANO.barraChiusa), onclick: () => { PREF_MANO.barraChiusa = !PREF_MANO.barraChiusa; if (PREF_MANO.barraChiusa) opzioni = ''; salvaPrefMano(); aggiornaBarra(); } }, PREF_MANO.barraChiusa ? '▾' : '▴'),
      gruppo('mano-attrezzi.sempre', 'Strumenti', ...attrezzi),
      h('button.mano-cerchio', { type: 'button', title: 'Colori', 'aria-label': 'Colori (ora ' + (NOMI_COLORI[colore] || colore) + ')', 'aria-expanded': String(opzioni === 'colori'), style: { background: colore }, onclick: () => { apri('colori'); aggiornaBarra(); } }),
      gruppo('mano-storia.sempre', 'Annulla e ripeti',
        b('↶', false, () => { if (storia.length) { futuro.push(foto()); ripristina(storia.pop()!); ridisegna(); cambia(); } }, 'Annulla'),
        b('↷', false, () => { if (futuro.length) { storia.push(foto()); ripristina(futuro.pop()!); ridisegna(); cambia(); } }, 'Ripeti')),
      tendina('⋯', voci, 'Foglio e strumenti: tutto schermo, sfondo, righello, pagine, lettura'));
    pannello();
  }
  // v0.39: pannello opzioni (tipo di penna, spessore, stabilizzazione, gomma, forme)
  let opzioni: '' | 'penna' | 'forma' | 'lazo' | 'colori' | 'foglio' = '';
  const pan = h('div.mano-opzioni');
  function pannello(): void {
    svuota(pan); pan.hidden = !opzioni; if (!opzioni) return;
    const scelta = (val: string, att: boolean, f: () => void, eti: string) => h('button.chip' + (att ? '.attivo' : ''), { onclick: () => { f(); salvaPrefMano(); aggiornaBarra(); } }, eti);
    const riga = (t: string, ...x: HTMLElement[]) => h('div.mano-riga', null, h('span.tenue.piccolo', null, t), ...x);
    const cursore = (min: number, max: number, step: number, v: number, f: (x: number) => void) => h('input', { type: 'range', min, max, step, value: v, oninput: (e: Event) => { f(+(e.target as HTMLInputElement).value); salvaPrefMano(); } });
    if (opzioni === 'colori') {
      const sceglie = (c: string) => { colore = c; if (strumento === 'gomma') strumento = 'penna'; opzioni = ''; aggiornaBarra(); };
      const i = h('input', { type: 'color', value: colore, 'aria-label': 'Colore personalizzato', style: { position: 'absolute', opacity: '0', width: '1px', height: '1px' }, onchange: () => { if (!COLORI.includes(i.value) && !PREF_MANO.extra.includes(i.value)) { PREF_MANO.extra = [i.value, ...PREF_MANO.extra].slice(0, 4); salvaPrefMano(); } sceglie(i.value); } }) as HTMLInputElement;
      pan.append(h('div.mano-riga.mano-colori', { role: 'group', 'aria-label': 'Colori' }, ...COLORI.concat(PREF_MANO.extra).map(c => h('button.mano-colore' + (c === colore ? '.attivo' : ''), { type: 'button', 'aria-label': 'Colore ' + (NOMI_COLORI[c] || c), 'aria-pressed': String(c === colore), style: { background: c }, onclick: () => sceglie(c) })),
        h('label.mano-colore.mano-piu', { title: 'Altro colore' }, '+', i)));
      return;
    }
    if (opzioni === 'foglio') {
      pan.append(riga('Sfondo', ...(['quadretti', 'righe', 'puntini', 'bianco', 'cornell', 'esercizio'] as Mano['sf'][]).map(k => scelta(k, m.sf === k, () => { m.sf = k; ridisegna(); cambia(); }, ({ quadretti: '▦ Quadretti', righe: '☰ Righe', puntini: '⁙ Puntini', bianco: '▢ Bianco', cornell: '◧ Cornell', esercizio: '▤ Esercizio' } as Record<string, string>)[k]))),
        riga('Contrasto', ...([['', '▢ Standard'], ['contrasto', '▦ Bianco, griglia scura'], ['scuro', '■ Nero, griglia chiara']] as [string, string][]).map(([k, e]) => scelta(k, (m.tm || '') === k, () => { if (k) m.tm = k as Mano['tm']; else delete m.tm; pag.classList.toggle('scuro', m.tm === 'scuro'); ridisegna(); cambia(); }, e))));
      return;
    }
    if (opzioni === 'lazo') { pan.append(riga('Il lazo prende', ...([['tutto', 'Tutto'], ['inchiostro', '✒️ Solo inchiostro'], ['allegati', '🖼 Solo allegati']] as [string, string][]).map(([k, e]) => scelta(k, PREF_MANO.lazo === k, () => { PREF_MANO.lazo = k; annullaSel(); }, e)))); return; }
    if (opzioni === 'forma') {
      pan.append(riga('Forma', ...(['linea', 'freccia', 'rett', 'ellisse', 'triangolo'] as FormaK[]).map(k => scelta(k, PREF_MANO.forma === k, () => { PREF_MANO.forma = k; strumento = 'forma'; }, ({ linea: '╱ Linea', freccia: '↗ Freccia', rett: '▭ Rettangolo', ellisse: '◯ Ellisse', triangolo: '△ Triangolo' } as any)[k]))),
        riga('Riempimento', scelta('n', !PREF_MANO.riempi, () => PREF_MANO.riempi = false, 'Vuota'), scelta('s', PREF_MANO.riempi, () => PREF_MANO.riempi = true, 'Colorata')));
      return;
    }
    pan.append(
      riga('Penna', ...([['p', '✒️ Stilografica'], ['b', '🖊 Biro'], ['m', '✏️ Matita'], ['t', '┄ Tratteggio']] as [string, string][]).map(([k, e]) => scelta(k, PREF_MANO.tipo === k, () => { PREF_MANO.tipo = k; if (strumento !== 'evid') strumento = 'penna'; }, e))),
      riga('Spessore', cursore(.4, 4, .1, PREF_MANO.w, x => PREF_MANO.w = x)),
      riga('Stabilizzazione', cursore(0, 10, 1, PREF_MANO.stab, x => PREF_MANO.stab = x)),
      riga('Forme', scelta('t', PREF_MANO.tieni, () => PREF_MANO.tieni = !PREF_MANO.tieni, (PREF_MANO.tieni ? '✓ ' : '') + 'Disegna e tieni premuto'), scelta('a', PREF_MANO.auto, () => PREF_MANO.auto = !PREF_MANO.auto, (PREF_MANO.auto ? '✓ ' : '') + 'Forma automatica')),
      riga('Calcoli', scelta('c', PREF_MANO.calcoli, () => PREF_MANO.calcoli = !PREF_MANO.calcoli, (PREF_MANO.calcoli ? '✓ ' : '') + 'Risultato dopo «=» (AI legge, l\'app calcola)')),
      riga('Gomma', scelta('s', PREF_MANO.scarab, () => PREF_MANO.scarab = !PREF_MANO.scarab, (PREF_MANO.scarab ? '✓ ' : '') + 'Scarabocchio cancella'), scelta('g', PREF_MANO.gomma === 'tratto', () => PREF_MANO.gomma = 'tratto', 'Tratto intero'), scelta('g', PREF_MANO.gomma === 'parziale', () => PREF_MANO.gomma = 'parziale', 'Parziale')),
      h('div.tenue.piccolo', null, 'Gesti: due dita toccano = annulla · tre dita = ripeti · scarabocchio = cancella (se attivo) · pizzica = zoom'));
  }
  pag.classList.toggle('dito', dito); pag.classList.toggle('scuro', m.tm === 'scuro');
  aggiornaBarra();
  if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => { Aiuti.uno('manobarra'); Aiuti.uno('manopenna'); }, true), 900);   // 11/12: il secondo al giro dopo (uno alla volta)
  azioni.hidden = true;
  zoomEti = h('button.mano-zoom', { type: 'button', title: 'Torna al 100%', 'aria-label': 'Torna al 100%', hidden: true, onclick: () => impostaZoom(1) }, '100%');
  contenitore.classList.add('mano-ospite');   // F: l'etichetta dello zoom si posiziona sul foglio (a tutto schermo resta fixed)
  contenitore.append(barra, pan, azioni, pag, zoomEti);   // v0.36: barra in alto (come Note), mai sopra il testo; F: lo zoom sta sul foglio
  requestAnimationFrame(dimensiona); void caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(() => Uso.a('pen', o.mappe?.da || '', contenitore), () => undefined);   // R6a
  // 14/12 mappe sul foglio (chunk mappe-mano.js): si carica solo se il foglio ne ha una o quando se ne collega una
  function conFm(): Promise<NonNullable<typeof fm>> {
    return caricaChunk('mappe.js', () => typeof Mappe !== 'undefined').then(() => caricaChunk('mappe-mano.js', () => typeof ManoMappe !== 'undefined')).then(() => {
      if (!fm) { fm = ManoMappe.collega({ m, box, pag, scala: () => scala, salvaStoria, cambia, ridisegna, opz: o.mappe || {} }); ridisegna(); }
      return fm;
    });
  }
  if (m.mp && m.mp.length) void conFm().catch((e: Error) => avviso('Le mappe del foglio non si caricano: ' + e.message));
  let ultimaL = 0, ultimaA = 0;
  const ro = new ResizeObserver(() => { const l = pag.clientWidth, a = pag.clientHeight; if (l && (Math.abs(l - ultimaL) > .5 || Math.abs(a - ultimaA) > .5)) { ultimaL = l; ultimaA = a; dimensiona(); } }); ro.observe(pag);
  return { dati: () => ({ t: m.t.slice(), h: Math.max(1400, m.h), sf: m.sf, ...(m.tm ? { tm: m.tm } : {}), ...(m.im && m.im.length ? { im: m.im.slice() } : {}), ...(m.mp && m.mp.length ? { mp: m.mp.slice() } : {}) }), ridisegna: dimensiona, inserisci, barra, aggiornaBarra };
}

/** ✨ Trascrive la pagina a mano: mostra il testo da controllare, poi lo aggiunge o sostituisce. */
async function leggiScrittura(m: Mano, dopo: (testo: string, modo: 'aggiungi' | 'sostituisci') => void): Promise<void> {
  if (manoVuota(m)) { avviso('Scrivi qualcosa sulla pagina prima.'); return; }
  avviso('✨ Leggo la tua scrittura…', 20000);
  await caricaImmaginiMano(m);
  let t = '';
  try {
    t = await leggiImmagine(suggScrittura('scrittura') + '\nTrascrivi FEDELMENTE il testo scritto a mano in questa pagina di appunti di studio (italiano o inglese). Se nella pagina ci sono slide o pagine stampate incollate, trascrivi solo le annotazioni a mano e, tra parentesi quadre, il titolo della slide a cui si riferiscono. '
      + 'Regole: mantieni l\'ordine e gli a capo; titoli sottolineati o grandi → «# titolo»; elenchi → «- punto» (rientro per i sotto-punti); '
      + 'se c\'è una freccia o «::» tra domanda e risposta scrivi «domanda :: risposta»; parole racchiuse tra graffe {{…}} restano così; '
      + 'formule con simboli corretti (es. ΔH, H₂O, →); se una parola è illeggibile scrivi [?]. Non aggiungere nulla, non commentare: restituisci solo il testo in Markdown.', immagineMano({ ...m, mp: undefined }, 1200));
  } catch (e: any) { avviso(String(e.message || e), 8000); return; }
  t = t.replace(/^```(markdown|md)?\s*|```\s*$/g, '').trim();
  if (!t) { avviso('Non sono riuscito a leggere la pagina.'); return; }
  const campo = h('textarea.appunto-testo', { style: { minHeight: '40vh' } }, t) as HTMLTextAreaElement;
  const fs = foglio({ titolo: '✨ Controlla la trascrizione', corpo: h('div.modulo', null,
    h('div.tenue.piccolo', null, 'Correggi dove serve ([?] = illeggibile). Le righe «domanda :: risposta» e i {{completamenti}} diventeranno flashcard.'), campo,
    h('div.bottoni', null,
      h('button.btn', { onclick: () => { fs.chiudi(); dopo(campo.value.trim(), 'aggiungi'); } }, 'Aggiungi al testo'),
      h('button.btn.neutro', { onclick: () => { fs.chiudi(); dopo(campo.value.trim(), 'sostituisci'); } }, 'Sostituisci il testo'))) });
}

/** v0.43 memoria: suggerimenti sulla grafia dell'utente e sui suoi termini tecnici per l'AI che legge la scrittura a mano. */
function suggScrittura(ambito: 'calcolo' | 'scrittura'): string {
  const c = MemoriaIA.migliori(ambito, 'correzione', 8, undefined, 1).map(x => '«' + x.k + '» spesso è «' + x.v + '»');
  const t = MemoriaIA.migliori('audio', 'termine', 25).concat(MemoriaIA.migliori('scrittura', 'termine', 15)).map(x => x.k);
  return (c.length ? ' Nella grafia di questo studente: ' + c.join('; ') + '.' : '') + (ambito === 'scrittura' && t.length ? ' Termini che usa spesso: ' + t.join(', ') + '.' : '');
}

/** Pagina i di un PDF aperto → JPEG largo 1000 px su fondo bianco. L'unico disegno di pagina in immagine: appunti da PDF e
 *  figure della lezione (L5, 16/12). */
async function paginaInImmagine(doc: Awaited<ReturnType<typeof TestoPdf.apri>>, i: number): Promise<{ s: string; w: number; h: number }> {
  const p = await doc.getPage(i), v0 = p.getViewport({ scale: 1 }), v = p.getViewport({ scale: 1000 / v0.width });
  const c = document.createElement('canvas'); c.width = Math.round(v.width); c.height = Math.round(v.height);
  const cx = c.getContext('2d')!; cx.fillStyle = '#fff'; cx.fillRect(0, 0, c.width, c.height);
  await p.render({ canvasContext: cx, viewport: v }).promise;
  return { s: c.toDataURL('image/jpeg', .7), w: c.width, h: c.height };
}
/** Wind vede anche scansioni e grafici senza didascalia. Una pagina di solo testo non richiede un JPEG. */
async function immagineLettore(doc: Awaited<ReturnType<typeof TestoPdf.apri>>, n: number, soloFigure = false) {
  if (soloFigure) {
    const ops = (await caricaPdfJs()).OPS;
    const pagina = await doc.getPage(n);
    // 16/12 (scelta dell'utente): figura vera = immagine incorporata o disegno con almeno 20 tracciati; filetti e riquadri non bastano
    const img = new Set([ops.paintImageXObject, ops.paintInlineImageXObject, ops.paintImageMaskXObject,
      ops.paintImageXObjectRepeat, ops.paintImageMaskXObjectRepeat, ops.paintInlineImageXObjectGroup, ops.paintImageMaskXObjectGroup]);
    const fn: number[] = (await pagina.getOperatorList()).fnArray;
    if (!fn.some(op => img.has(op)) && fn.filter(op => op === ops.constructPath || op === ops.shadingFill).length < 20) return null;
  }
  return (await paginaInImmagine(doc, n)).s;
}
async function pdfInImmagini(f: Blob, max = 20, da = 1): Promise<{ pagine: { s: string; w: number; h: number }[]; testo: string }> {
  const pagine: { s: string; w: number; h: number }[] = [], testi: string[] = [];
  const tot = await TestoPdf.con(f, async doc => {
    const n = Math.min(doc.numPages, da + max - 1);   // 03/12 T12: `da` per poche pagine di un libro della Biblioteca
    for (let i = Math.max(1, da); i <= n; i++) {
      pagine.push(await paginaInImmagine(doc, i));
      try { const t = (await TestoPdf.pagina(doc, i, 'eol')).replace(/[ \t]+/g, ' ').replace(/\n\s*\n+/g, '\n').trim(); if (t) testi.push('### Pagina ' + i + '\n' + t); } catch (e) { console.warn('[appunto da PDF] pagina ' + i + ' senza testo (scansione?)', e); }
    }
    return doc.numPages as number;
  });
  if (da === 1 && tot > max) avviso('Inserisco le prime ' + max + ' pagine su ' + tot + ' (per non appesantire l\'appunto).', 6000);
  return { pagine, testo: testi.join('\n\n') };
}
function fotoInImmagine(f: File): Promise<{ s: string; w: number; h: number }> {
  return new Promise((ok, ko) => {
    const u = URL.createObjectURL(f), i = new Image();
    i.onload = () => { const sc = Math.min(1, 1200 / i.naturalWidth), c = document.createElement('canvas'); c.width = Math.round(i.naturalWidth * sc); c.height = Math.round(i.naturalHeight * sc);
      const cx = c.getContext('2d')!; cx.fillStyle = '#fff'; cx.fillRect(0, 0, c.width, c.height); cx.drawImage(i, 0, 0, c.width, c.height); URL.revokeObjectURL(u); ok({ s: c.toDataURL('image/jpeg', .75), w: c.width, h: c.height }); };
    i.onerror = () => { URL.revokeObjectURL(u); ko(new Error('immagine non leggibile')); };
    i.src = u;
  });
}
/** v0.31: legge un'immagine (scrittura a mano) con un modello visivo; restituisce testo. 26/12: qui da 07-spiegazioni.ts (spazio in app.js), la usa solo la scrittura a mano. */
async function leggiImmagine(istruzioni: string, immagine: string): Promise<string> {
  if (!await Spiega.pronta() && !Object.keys(IA.tutteChiavi()).length) throw new Error('Manca la chiave AI: inseriscila in Altro › Studio e AI › Spiegazioni AI.');
  MediaStore.controllaVisione(immagine);   // v0.50: oltre 20 MB nessun invio
  // v0.46: modello visivo scelto dal gateway (Gemini Flash, poi Qwen visivo di Groq)
  const r = await IA.testo([{ role: 'user', content: [{ type: 'text', text: istruzioni }, { type: 'image_url', image_url: { url: immagine } }] }], 'visione', { temp: 0.1, maxOut: 4096 });
  return r.testo;
}
