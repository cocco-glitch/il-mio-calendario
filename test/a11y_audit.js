// Controlli WCAG in pagina (X3). Ritorna un oggetto con le violazioni rilevate nella radice data.
(radiceSel) => {
  const radice = radiceSel ? document.querySelector(radiceSel) : document.body;
  if (!radice) return { errore: 'radice assente ' + radiceSel };
  const parse = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) { if (c.startsWith('color(srgb')) { const n = c.replace(/color\(srgb|\)/g, '').trim().split(/[\s/]+/).map(Number); return [n[0]*255, n[1]*255, n[2]*255, n[3] == null || isNaN(n[3]) ? 1 : n[3]]; } return null; } const p = m[1].split(/[\s,\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p[3] == null ? 1 : p[3]]; };
  const mix = (top, bot) => { const a = top[3] + bot[3] * (1 - top[3]); if (!a) return [0,0,0,0]; return [0,1,2].map(i => (top[i]*top[3] + bot[i]*bot[3]*(1-top[3]))/a).concat([a]); };
  const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v/12.92 : Math.pow((v+.055)/1.055, 2.4); }; return .2126*f(c[0]) + .7152*f(c[1]) + .0722*f(c[2]); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x,y)+.05)/(Math.min(x,y)+.05); };
  const vis = e => { const b = e.getBoundingClientRect(); if (b.width < 1 || b.height < 1) return false; const s = getComputedStyle(e); if (s.visibility === 'hidden' || s.display === 'none') return false; for (let x = e; x; x = x.parentElement) { const t = getComputedStyle(x); if (+t.opacity === 0) return false; } return true; };
  const percorso = e => { const p = []; for (let x = e; x && x !== document.body && p.length < 4; x = x.parentElement) { let s = x.tagName.toLowerCase(); const c = (typeof x.className === 'string' ? x.className : '').split(' ').filter(Boolean).slice(0, 2); if (c.length) s += '.' + c.join('.'); p.unshift(s); } return p.join(' > '); };
  const rootBg = () => { const b = parse(getComputedStyle(document.body).backgroundColor); const h = parse(getComputedStyle(document.documentElement).backgroundColor); let base = [255,255,255,1]; if (h && h[3]) base = mix(h, base); if (b && b[3]) base = mix(b, base); return base; };
  const sfondo = e => { const strati = []; let approx = false; for (let x = e; x; x = x.parentElement) { const s = getComputedStyle(x); const c = parse(s.backgroundColor); if (s.backgroundImage !== 'none' && !/^url/.test(s.backgroundImage)) approx = approx || (c ? c[3] < 1 : true); if (s.backdropFilter && s.backdropFilter !== 'none') approx = approx || !(c && c[3] >= .95); if (c && c[3] > 0) { strati.push(c); if (c[3] >= 1) break; } } let bg = rootBg(); for (let i = strati.length - 1; i >= 0; i--) bg = mix(strati[i], bg); return { bg, approx }; };
  const opac = e => { let o = 1; for (let x = e; x; x = x.parentElement) o *= +getComputedStyle(x).opacity; return o; };
  const out = { contrasto: [], placeholder: [], bordiCampi: [], bersagli: [], senzaNome: [], cliccabiliFinti: [], titoli: [], h1: 0, live: [], overflowX: false, scrollW: 0, testoTagliato: [] };
  // --- contrasto del testo (1.4.3) ---
  const visti = new Set();
  const walker = document.createTreeWalker(radice, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode())) {
    if (!n.textContent.trim()) continue;
    const e = n.parentElement; if (!e || visti.has(e)) continue; visti.add(e);
    if (e.closest('svg, script, style, [aria-hidden=true]') || !vis(e)) continue;
    const s = getComputedStyle(e);
    const dis = !!e.closest('button:disabled, input:disabled, select:disabled, [aria-disabled=true]');
    let fg = parse(s.color); if (!fg) continue;
    const { bg, approx } = sfondo(e);
    fg = [fg[0], fg[1], fg[2], fg[3] * opac(e)];
    const fgEff = mix(fg, bg);
    const r = ratio(fgEff, bg);
    const px = parseFloat(s.fontSize), w = parseInt(s.fontWeight, 10);
    const grande = px >= 24 || (px >= 18.66 && w >= 700);
    const soglia = grande ? 3 : 4.5;
    if (r < soglia - 0.005) out.contrasto.push({ el: percorso(e), testo: n.textContent.trim().slice(0, 40), r: +r.toFixed(2), soglia, px, fg: s.color, bg: 'rgb(' + bg.slice(0,3).map(Math.round).join(',') + ')', approx, disabilitato: dis, opacita: +opac(e).toFixed(2) });
  }
  // --- placeholder e bordi dei campi (1.4.3, 1.4.11) ---
  for (const e of radice.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=range]):not([type=color]), textarea, select')) {
    if (!vis(e)) continue;
    const { bg: fuori } = sfondo(e.parentElement);
    const s = getComputedStyle(e);
    if (e.placeholder && !e.value) { const pc = parse(getComputedStyle(e, '::placeholder').color); const { bg } = sfondo(e); if (pc) { const r = ratio(mix(pc, bg), bg); if (r < 4.5) out.placeholder.push({ el: percorso(e), ph: e.placeholder.slice(0, 40), r: +r.toFixed(2) }); } }
    const dentro = sfondo(e).bg;
    const bc = parse(s.borderTopColor), bw = parseFloat(s.borderTopWidth) + parseFloat(s.borderBottomWidth);
    const rCampo = ratio(dentro, fuori);
    const rBordo = bc && bw > 0 ? ratio(mix(bc, fuori), fuori) : 1;
    if (rCampo < 3 && rBordo < 3) out.bordiCampi.push({ el: percorso(e), tipo: e.tagName.toLowerCase() + (e.type ? ':' + e.type : ''), campoVsSfondo: +rCampo.toFixed(2), bordo: +rBordo.toFixed(2), border: s.borderTopWidth + ' ' + s.borderTopColor });
  }
  // --- bersagli (2.5.8) ---
  const INT = 'button, a[href], input:not([type=hidden]), select, textarea, summary, [role=button], [role=tab], [role=switch], [role=menuitem], [role=checkbox], [role=radio], [role=link], [role=option], [tabindex]:not([tabindex="-1"])';
  const tutti = [...document.querySelectorAll(INT)].filter(vis).map(e => ({ e, r: e.getBoundingClientRect() }));
  const dist = (cx, cy, r) => { const dx = Math.max(r.left - cx, 0, cx - r.right), dy = Math.max(r.top - cy, 0, cy - r.bottom); return Math.hypot(dx, dy); };
  for (const t of tutti) {
    if (!radice.contains(t.e)) continue;
    const { r } = t; if (r.width >= 24 && r.height >= 24) continue;
    if (t.e.closest('label') && /checkbox|radio/.test(t.e.type || '')) { const l = t.e.closest('label').getBoundingClientRect(); if (l.width >= 24 && l.height >= 24) continue; }
    if ((t.e.type === 'checkbox' || t.e.type === 'radio') && t.e.labels && t.e.labels.length) { const l = t.e.labels[0].getBoundingClientRect(); if (l.width >= 24 && l.height >= 24) continue; }
    const inline = t.e.tagName === 'A' && getComputedStyle(t.e).display === 'inline';
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    let spaziato = true;
    for (const o of tutti) { if (o === t || o.e.contains(t.e) || t.e.contains(o.e)) continue; const piccolo = o.r.width < 24 || o.r.height < 24; const d = piccolo ? Math.hypot(cx - (o.r.left + o.r.width/2), cy - (o.r.top + o.r.height/2)) : dist(cx, cy, o.r); if (d < (piccolo ? 24 : 12)) { spaziato = false; break; } }
    out.bersagli.push({ el: percorso(t.e), nome: (t.e.getAttribute('aria-label') || t.e.innerText || t.e.title || '').trim().slice(0, 30), w: Math.round(r.width), h: Math.round(r.height), spaziato, inline });
  }
  // --- elementi cliccabili senza semantica (4.1.2, 2.1.1) ---
  const NAT = 'button, a, input, select, textarea, summary, label, [role], [tabindex], [contenteditable=true], iframe, canvas, video, audio';
  for (const e of radice.querySelectorAll('*')) {
    if (!e.__clic || e.matches(NAT) || e.closest('button, a, label, summary, [role=button], [role=menuitem], [role=tab]') || !vis(e)) continue;
    if (e === radice || e.tagName === 'MAIN' || e.tagName === 'BODY') continue;
    const rr = e.getBoundingClientRect(); if (rr.width * rr.height > innerWidth * innerHeight * 0.6) continue;   // contenitori enormi (delega / sfondi)
    out.cliccabiliFinti.push({ el: percorso(e), testo: (e.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 40), tipi: [...e.__clic].join(','), w: Math.round(rr.width), h: Math.round(rr.height), cursore: getComputedStyle(e).cursor });
  }
  // --- titoli, live, overflow ---
  for (const e of document.querySelectorAll('h1, h2, h3, h4, h5, h6, [role=heading]')) if (vis(e)) out.titoli.push((e.getAttribute('aria-level') ? 'h' + e.getAttribute('aria-level') : e.tagName.toLowerCase()) + ' ' + e.textContent.trim().slice(0, 30));
  out.h1 = [...document.querySelectorAll('h1')].filter(vis).length;
  for (const e of document.querySelectorAll('[aria-live], [role=status], [role=alert], [role=log], output')) out.live.push(percorso(e) + ' [' + (e.getAttribute('aria-live') || e.getAttribute('role') || e.tagName) + ']');
  out.scrollW = document.documentElement.scrollWidth; out.overflowX = document.documentElement.scrollWidth > innerWidth + 1;
  for (const e of radice.querySelectorAll('*')) { if (!vis(e) || !e.childNodes.length) continue; const s = getComputedStyle(e); if ((s.textOverflow === 'ellipsis' || s.overflow === 'hidden' || s.overflowX === 'hidden') && e.scrollWidth > e.clientWidth + 2 && [...e.childNodes].some(c => c.nodeType === 3 && c.textContent.trim())) out.testoTagliato.push({ el: percorso(e), testo: e.textContent.trim().slice(0, 40), sw: e.scrollWidth, cw: e.clientWidth }); }
  return out;
}
