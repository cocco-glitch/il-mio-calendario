// Giro dell'inventario (stesse regole di test/inventario.py) più ciò che quello non apre: viste di Studio, Studio nuova, fogli, menu a pressione lunga.
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const DIST = process.argv[2], OUT = process.argv[3];
const TIPI = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.png': 'image/png' };
const srv = http.createServer((q, r) => { let p = path.join(DIST, decodeURIComponent(q.url.split('?')[0])); if (p.endsWith('/')) p += 'index.html';
  fs.readFile(p, (e, b) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': TIPI[path.extname(p)] || 'application/octet-stream' }); r.end(b); }); });
const RACCOGLI = radice => { const r = radice ? document.querySelector(radice) : document.body; if (!r) return [];
  const vis = e => { const b = e.getBoundingClientRect(), s = getComputedStyle(e); return b.width > 0 && b.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const nome = e => (e.getAttribute('aria-label') || (e.labels && e.labels[0] && e.labels[0].innerText) || e.getAttribute('placeholder') || e.getAttribute('title') || e.innerText || e.value || '').replace(/\s+/g, ' ').trim().slice(0, 80);
  return [...r.querySelectorAll('button, a[href], input:not([type=hidden]), select, textarea, summary, [role=button], [role=tab], [role=switch], [contenteditable=true]')].filter(vis)
    .map(e => ({ tipo: e.getAttribute('role') || (e.tagName === 'INPUT' ? 'input:' + (e.type || 'text') : e.tagName.toLowerCase()), nome: nome(e), testata: !!e.closest('header') })); };
const norm = s => s.replace(/\d+/g, '#');
async function giro(br, base, misura, vp, nuova) {
  const inv = {}, err = [], ctx = await br.newContext({ viewport: vp, locale: 'it-IT', serviceWorkers: 'block', bypassCSP: true });
  await ctx.route(u => !['127.0.0.1'].includes(u.hostname) && /^http/.test(u.protocol), r => r.abort());
  const pg = await ctx.newPage(); pg.on('pageerror', e => err.push(String(e).slice(0, 150)));
  await pg.clock.setFixedTime('2026-12-03T09:00:00'); await pg.goto(base + '/index.html?ruolo=owner'); await pg.waitForSelector('.tabbar'); await pg.waitForTimeout(600);
  const pulisci = async () => { await pg.keyboard.press('Escape'); await pg.keyboard.press('Escape');
    await pg.evaluate(() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.querySelectorAll('.visore, .foglio-sfondo, .tendina-menu, .lungo-sfondo').forEach(e => e.remove()); }); };
  const pre = nuova ? misura + ' · NUOVA ' : misura + ' · ';
  if (nuova) await pg.evaluate(() => { const i = imp(); i.strutturaNuova = true; Stato.salva(i); disegna(); });
  await pulisci();
  const prendi = async (k, tendine) => { await pg.waitForTimeout(250); inv[k] = [...await pg.evaluate(RACCOGLI, 'main'), ...await pg.evaluate(RACCOGLI, 'header')]; if (!tendine) return;
    const sel = 'main button.tendina-btn, header button.tendina-btn', n = Math.min(await pg.locator(sel).count(), 14), visti = new Set();
    for (let i = 0; i < n; i++) { const b = pg.locator(sel).nth(i); if (!await b.isVisible().catch(() => false)) continue;
      const et = norm(await b.getAttribute('aria-label') || 'menu'); const fam = et.replace(/: .*/, ': …'); if (visti.has(fam)) continue; visti.add(fam);
      try { await b.click({ timeout: 2500 }); await pg.waitForSelector('.tendina-menu', { timeout: 1500 }); inv[k + ' › ⋯ ' + fam] = await pg.evaluate(RACCOGLI, '.tendina-menu'); } catch (e) { err.push(k + ' ⋯ ' + et + ' non si apre'); }
      await pulisci(); } };
  const T = misura === '360';
  if (T) inv[pre + 'barra'] = await pg.evaluate(RACCOGLI, '.tabbar');
  for (const s of nuova ? ['studio', 'progressi'] : ['oggi', 'studio', 'biblioteca', 'appunti', 'altro', 'task', 'cerca']) { await pg.evaluate(s => { UI.altroSez = null; UI.studioSub = null; vai(s); }, s); await pulisci(); await prendi(pre + s, T); }
  if (nuova) { await pg.evaluate(() => vaiStudio('carte')); await prendi(pre + 'studio › materiali carte', T); await pg.evaluate(() => { UI.matTipo = ''; disegna(); }); await prendi(pre + 'studio › materiali', T);
    for (const v of ['memoria', 'esami']) { await pg.evaluate(v => { UI.progVista = v; vai('progressi'); }, v); await prendi(pre + 'progressi › ' + v, T); } }
  else {
    for (const v of ['carte', 'statistiche']) { await pg.evaluate(v => vaiStudio(v), v); await pulisci(); await prendi(pre + 'studio › ' + v, T); }
    await pg.evaluate(() => { const s = Studio.pkStep()[0]; const m = s && s.materie && (Array.isArray(s.materie) ? s.materie[0] : Object.values(s.materie)[0]); vaiStudio('piano', { sub: '3.1.1' }); }).catch(() => 0);
    for (const v of ['giorno', 'settimana', 'mese', 'agenda']) { await pg.evaluate(v => { UI.vista = v; vai('cal'); }, v); await pulisci(); await prendi(pre + 'cal ' + v, T); }
    if (T) { for (const z of ['aspetto', 'studio', 'calendario', 'dati']) { await pg.evaluate(z => { UI.altroSez = z; vai('altro'); }, z); await pulisci(); await pg.evaluate(() => document.querySelectorAll('main details').forEach(d => d.open = true)); await prendi(pre + 'altro › ' + z, T); }
      await pg.evaluate(() => { UI.altroSez = null; vai('oggi'); });
      for (const [n, f] of Object.entries({ 'Nuovo': 'apriNuovo()', 'Studia ora': 'apriStudiaOra()', 'Crea': 'apriCrea()', 'Chiusura giornata': 'apriChiusura()', 'Preparazione': 'apriPreparazione()', 'Evento': 'apriEvento()', 'Promemoria': 'apriTask()', 'Appunto': 'apriAppunto()', 'Mappa': 'apriMappa()' })) {
        try { await pg.evaluate(f + ';0'); await pg.waitForTimeout(700); inv['foglio · ' + n] = await pg.evaluate(R => { const d = [...document.querySelectorAll('dialog[open], .visore')].pop(); if (!d) return null; d.setAttribute('data-g', '1'); return 1; }) ? await pg.evaluate(RACCOGLI, '[data-g="1"]') : []; await pg.evaluate(() => document.querySelectorAll('[data-g]').forEach(e => e.removeAttribute('data-g'))); } catch (e) { err.push('foglio ' + n + ': ' + String(e).slice(0, 120)); }
        await pulisci(); await pg.evaluate(() => vai('oggi')); }
      const lung = await pg.evaluate(() => Object.fromEntries(['oggi', 'cal', 'studio', 'biblioteca', 'appunti', 'altro'].map(s => [s, MenuLungo.sezione(s).filter(Boolean).map(v => v.t)])));
      for (const [k, v] of Object.entries(lung)) inv['pressione lunga · ' + k] = v.filter((_, i) => k !== 'appunti' || i < 2).map(nome => ({ tipo: 'voce', nome })); } }
  await ctx.close(); return { inv, err };
}
(async () => { await new Promise(r => srv.listen(0, '127.0.0.1', r)); const base = 'http://127.0.0.1:' + srv.address().port, br = await chromium.launch();
  const G = await Promise.all([giro(br, base, '360', { width: 360, height: 780 }, false), giro(br, base, '1280', { width: 1280, height: 800 }, false), giro(br, base, '360', { width: 360, height: 780 }, true)]);
  await br.close(); srv.close();
  const inv = Object.assign({}, ...G.map(g => g.inv)), err = G.flatMap(g => g.err);
  fs.writeFileSync(OUT, JSON.stringify({ inv, err }, null, 1));
  console.log('schermate', Object.keys(inv).length, 'controlli', Object.values(inv).reduce((a, v) => a + v.length, 0), 'distinti', new Set(Object.values(inv).flat().map(c => norm(c.tipo + ' | ' + c.nome))).size); console.log('errori', err.length, err.slice(0, 15)); })();
