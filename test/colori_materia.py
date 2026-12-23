"""I2 (23/12/2026, scelta dell'utente): il testo nel colore della materia si legge con QUALUNQUE colore scelto, in chiaro e in scuro.
Titoli di card, gruppi, forma della materia, voce del generatore: contrasto ≥ 4,5:1 (WCAG AA) sullo sfondo vero, tinta riconoscibile; segno di spunta ≥ 3:1
(è un segno, non un testo) sul cerchio pieno. 40 colori: 24 tinte vive, i grigi, gli estremi. Colori letti dai pixel del browser, non ricalcolati a mano.
Uso: python3 test/colori_materia.py (IMC_TEST_DIST = un'altra build)"""
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
COLORI = ['hsl(160 100% 35%)', 'hsl(90 60% 50%)', '#ff5500'] + ['hsl(%d 100%% %d%%)' % (h, l) for h in range(0, 360, 30) for l in (50, 85)] + ['#ffffff', '#000000', '#808080', '#ffff00', '#00ff00', '#000080', '#fefae0', '#101010'] + ['hsl(%d 40%% 35%%)' % h for h in range(0, 360, 45)]
MISURA = """(colori) => { const cv = document.createElement('canvas'); cv.width = cv.height = 1; const x = cv.getContext('2d', { willReadFrequently: true });
  const px = (...cc) => { x.clearRect(0, 0, 1, 1); for (const c of cc) { x.fillStyle = c; x.fillRect(0, 0, 1, 1); } return [...x.getImageData(0, 0, 1, 1).data].slice(0, 3); };
  const lum = c => { const f = c.map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; };
  const con = (a, b) => { const l = lum(a), m = lum(b); return (Math.max(l, m) + .05) / (Math.min(l, m) + .05); };
  const tinta = c => { const M = Math.max(...c), m = Math.min(...c), d = M - m; if (d < 25) return null; const [r, g, b] = c; return ((M === r ? (g - b) / d : M === g ? 2 + (b - r) / d : 4 + (r - g) / d) * 60 + 360) % 360; };
  const sfondi = e => { const o = []; for (; e; e = e.parentElement) { const b = getComputedStyle(e).backgroundColor; if (b !== 'rgba(0, 0, 0, 0)') o.unshift(b); } return o; };
  const out = {}; const metti = (k, v, c) => { if (!out[k] || v < out[k][0]) out[k] = [Math.round(v * 100) / 100, c]; };
  const card = document.createElement('section'); card.className = 'card'; document.querySelector('main').append(card);
  for (const c of colori) { card.innerHTML = '<h2 class="card-titolo" style="--c:' + c + '">A</h2><div class="gruppo-titolo" style="--c:' + c + '">A</div><span class="forma-mat" style="--c:' + c + '">■</span><span class="gen-voce" style="--c:' + c + '">A</span><button class="spunta on" style="--c:' + c + '">✓</button>';
    for (const e of card.children) { const t = px(...sfondi(e), getComputedStyle(e).color), k = e.className.split(' ')[0]; metti(k, con(t, px(...sfondi(e))), c);
      if (k === 'card-titolo') { const a = tinta(px(c)), b = tinta(t); if (a != null && b != null) { const d = Math.abs(a - b) % 360; metti('tinta', -Math.min(d, 360 - d), c); } } } }
  card.remove(); return out; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, locale='it-IT', service_workers='block'); chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    for tema in ('chiaro', 'scuro'):
        pg.evaluate("t => { document.documentElement.dataset.tema = t; }", tema); r = pg.evaluate(MISURA, COLORI); t = r.pop('tinta'); s = r.pop('spunta')
        ok(len(r) == 4 and all(v[0] >= 4.5 for v in r.values()), '%s: testo ≥ 4,5:1 con %d colori, minimi %s' % (tema, len(COLORI), r))
        ok(s[0] >= 3, '%s: segno di spunta ≥ 3:1 sul cerchio pieno, minimo %s' % (tema, s)); ok(-t[0] <= 40, '%s: la tinta resta riconoscibile, scarto massimo %s°' % (tema, -t[0]))
    b.close()
print('TUTTO OK colori delle materie' if not err else 'ERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
