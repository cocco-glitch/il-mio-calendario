// node prova.js: foto, larghezze, tasti di 44 px, errori
const { chromium } = require('playwright'); (async () => {
  const b = await chromium.launch(), F = 'file://' + __dirname + '/crea.html', male = [];
  const V = [['crea', ''], ['crea-altri', '?altri=1'], ['argomenti', '?v=argomenti'], ['arg', '?v=arg&carte=1'], ['arg-completa', '?v=arg&arg=1.0'], ['arg-pronto', '?v=arg&arg=2.1'], ['arg-senza', '?v=arg&arg=1.1'], ['gio', '?v=gio'], ['gio-carte', '?v=gio&carte=1&ap=1'], ['cap', '?v=cap'], ['uno', '?v=uno'], ['pag', '?v=pag']];
  for (const [w, h] of [[320, 640], [360, 780], [1180, 820], [820, 1180]]) for (const t of ['chiaro', 'scuro']) for (const [n, u] of V) {
    const g = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 2 }); g.on('pageerror', e => male.push(n + ' ' + e)); await g.goto(F + u + (u ? '&' : '?') + 'tema=' + t); await g.evaluate(() => document.fonts.ready);
    const m = await g.evaluate(() => { const o = []; if (document.documentElement.scrollWidth > innerWidth) o.push('larga ' + document.documentElement.scrollWidth); document.querySelectorAll('button,select,input,summary').forEach(e => { const r = e.getBoundingClientRect(); if (r.width && (r.height < 43.5 || r.width < 43.5)) o.push('piccolo ' + (e.textContent || e.id).slice(0, 20) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height)); if (r.right > innerWidth + .5) o.push('fuori ' + e.textContent.slice(0, 20)); }); return o; });
    if (m.length) male.push(w + ' ' + t + ' ' + n + ': ' + m.join(', ')); if ((w === 360 || w === 1180) && process.argv[2]) await g.screenshot({ path: process.argv[2] + '/' + w + '-' + t + '-' + n + '.png', fullPage: w === 360 }); await g.close(); }
  console.log(male.length ? male.join('\n') : 'TUTTO OK'); await b.close(); })();
