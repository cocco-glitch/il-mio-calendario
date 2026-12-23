"""Penna E (09/12, approvato dall'utente): la stilografica è un contorno a spessore variabile (perfect-freehand 1.2.3, MIT) riempito.
Prima: segmenti con lineWidth a gradini (pressione vera) e spessore fisso per dito e mouse. Controlli su una tela a scala 4:
1. con la penna, dove si preme di più il tratto è più largo;
2. con dito o mouse (pressione 50 fissa) la velocità assottiglia: tratto lento più largo di quello veloce, media vicina a prima;
3. un tratto = un solo riempimento (prima molti stroke() a gradini);
4. forme e righello (lati > 24 unità) restano a spessore costante;
5. il formato dei tratti salvati non cambia; l'avviso di licenza MIT viaggia in app.js."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

srv, base = servi()
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)
# larghezza (righe con alfa > 128) della colonna x di un tratto orizzontale disegnato a scala 4
LARGHEZZE = """([p, k, xs]) => { const c = document.createElement('canvas'); c.width = 1400; c.height = 400; const g = c.getContext('2d');
  window.__f = 0; window.__s = 0; const f0 = g.fill.bind(g), s0 = g.stroke.bind(g); g.fill = (...a) => { window.__f++; return f0(...a); }; g.stroke = (...a) => { window.__s++; return s0(...a); };
  tracciaTratto(g, { c: '#1f2a44', w: 3, k: k || 'p', p }, 4);
  return { l: xs.map(x => { const d = g.getImageData(x, 0, 1, 400).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 128) n++; return n; }), f: window.__f, s: window.__s }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(); pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_function("() => typeof disegnoMano !== 'undefined'"); pg.evaluate('() => disegnoMano()')

    # 1. pressione vera da 15 a 100, punti fitti (come una penna a 120 Hz)
    penna = [[20 + i * 2, 50, round(15 + 85 * i / 150)] for i in range(151)]
    r = pg.evaluate(LARGHEZZE, [penna, 'p', [4 * 60, 4 * 290]])
    ok(r['l'][1] > r['l'][0] * 1.6, '1: penna: premendo di più il tratto si allarga (%d → %d px)' % tuple(r['l']))
    ok(r['f'] == 1 and r['s'] == 0, '3: un tratto = un solo riempimento (fill %d, stroke %d)' % (r['f'], r['s']))

    # 2. dito/mouse: metà lenta (punti ogni 1 unità) e metà veloce (ogni 6), pressione 50
    dito = [[20 + i, 50, 50] for i in range(130)] + [[150 + i * 6, 50, 50] for i in range(1, 30)]
    r = pg.evaluate(LARGHEZZE, [dito, 'p', [4 * 100, 4 * 290]])
    ok(r['l'][0] > r['l'][1], '2: dito: il tratto lento è più largo del veloce (%d vs %d px)' % tuple(r['l']))
    ok(0.8 * 3 * 4 * 0.95 <= sum(r['l']) / 2 <= 1.5 * 3 * 4, '2: spessore medio vicino a prima (%.1f px, prima %.1f)' % (sum(r['l']) / 2, 3 * 4 * .95))

    # 4. forma: rettangolo a 5 vertici, spessore costante su lati opposti
    rett = [[40, 40, 50], [300, 40, 50], [300, 90, 50], [40, 90, 50], [40, 40, 50]]
    r = pg.evaluate("""(p) => { const c = document.createElement('canvas'); c.width = 1400; c.height = 400; const g = c.getContext('2d');
      tracciaTratto(g, { c: '#1f2a44', w: 3, k: 'p', p }, 4); const col = x => { const d = g.getImageData(x, 0, 1, 400).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 128) n++; return n; };
      return [col(4 * 100), col(4 * 250)]; }""", rett)
    ok(r[0] == r[1] and r[0] > 0, '4: forme a spessore costante (%d e %d px)' % tuple(r))

    # 5. formato dei tratti e licenza
    ok(pg.evaluate("codTratto('#1f2a44', 3, 'p', [[1, 2, 50], [3, 4, 60]])") == '#1f2a44|3|p|1,2,50 3,4,60', '5: formato dei tratti salvati invariato')
    # 23/12: la libreria sta in mano-disegno.js: l'avviso di licenza viaggia con lei
    app = open(os.path.join(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(__file__), '..', 'dist'), 'mano-disegno.js'), encoding='utf-8').read()
    ok('perfect-freehand 1.2.3' in app and 'Stephen Ruiz' in app and 'Permission is hereby granted' in app, '5: avviso di licenza MIT di perfect-freehand nel file che la contiene')
    b.close()
print('FALLITI %d' % len(err) if err else 'TUTTO OK penna E (perfect-freehand)')
if err: raise SystemExit(1)
