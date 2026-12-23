"""Appunti, blocco d'asse (11/12, scouting docs/scouting/2026-12-11-appunti-gesti.md, scelta dell'utente «come iOS»).
Un dito scorre il foglio a mano solo sull'asse dominante quando la passata parte entro ±25° da un asse (inerzia compresa);
una passata chiaramente diagonale resta libera. Prima: libero in 2D, una passata verticale col pollice spostava anche di lato.
Prova a 360 px con zoom 250% (doppio tocco), dopo un tocco di penna (da lì il dito scorre)."""
from playwright.sync_api import sync_playwright
from comune import servi

srv, base = servi()
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)
FRAME = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))"
POS = "() => { const f = document.querySelector('.mano-foglio'); return [f.scrollLeft, f.scrollTop]; }"
FERMO = """() => new Promise(r => { const f = document.querySelector('.mano-foglio'); let s = f.scrollLeft + ',' + f.scrollTop, n = 0;
  const g = () => { const k = f.scrollLeft + ',' + f.scrollTop; if (k === s) n++; else { n = 0; s = k; } if (n >= 12) r(true); else requestAnimationFrame(g); }; requestAnimationFrame(g); })"""
# passata di un dito: passi da (dx, dy) px, un fotogramma l'uno; il dito si muove al contrario dello scorrimento
PASSATA = """async ([dx, dy, passi, lascia]) => { const v = document.querySelector('.mano-vivo'), r = v.getBoundingClientRect(); let x = r.left + 180, y = r.top + 250;
  const t = () => [new Touch({ identifier: 9, target: v, clientX: x, clientY: y, radiusX: 4, radiusY: 4 })];
  const invia = (tipo, l, ch) => v.dispatchEvent(new TouchEvent(tipo, { touches: l, targetTouches: l, changedTouches: ch || l, bubbles: true, cancelable: true }));
  invia('touchstart', t());
  for (let i = 0; i < passi; i++) { x -= dx; y -= dy; invia('touchmove', t()); await new Promise(r => requestAnimationFrame(() => r())); }
  if (!lascia) await new Promise(r => setTimeout(r, 120));   // dito fermo prima di alzarlo: niente inerzia
  invia('touchend', [], t()); }"""
CENTRO = "() => { const f = document.querySelector('.mano-foglio'); f.scrollLeft = 300; f.scrollTop = 600; }"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, has_touch=True, service_workers='block')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_function("() => typeof Appunti !== 'undefined' && !!document.querySelector('main')"); pg.evaluate('() => disegnoMano()')
    pg.evaluate("() => Stato.salva({ id: 'ap-asse', type: 'appunto', updatedAt: 0, titolo: 'Asse', testo: '', creato: '2026-12-11', mano: { t: [codTratto('#1f2a44', 3, 'p', [[100, 100, .5], [300, 120, .5]])], h: 1414 * 3, sf: 'righe' } })")
    pg.evaluate("() => apriAppunto(Stato.prendi('ap-asse'))"); pg.wait_for_selector('.mano-vivo'); pg.evaluate(FRAME)
    pg.evaluate("""() => { const v = document.querySelector('.mano-vivo'), r = v.getBoundingClientRect();
      for (const t of ['pointerdown', 'pointerup']) v.dispatchEvent(new PointerEvent(t, { pointerId: 3, pointerType: 'pen', clientX: r.left + 30, clientY: r.top + 30, pressure: t === 'pointerdown' ? .5 : 0, buttons: t === 'pointerdown' ? 1 : 0, bubbles: true, cancelable: true }));
      window.__tPenna = performance.now(); }""")
    pg.wait_for_function("() => performance.now() - window.__tPenna > 520")
    # doppio tocco = zoom 250%
    pg.evaluate("""async () => { const v = document.querySelector('.mano-vivo'), r = v.getBoundingClientRect();
      const t = () => [new Touch({ identifier: 5, target: v, clientX: r.left + 150, clientY: r.top + 150, radiusX: 4, radiusY: 4 })];
      for (let i = 0; i < 2; i++) { v.dispatchEvent(new TouchEvent('touchstart', { touches: t(), targetTouches: t(), changedTouches: t(), bubbles: true, cancelable: true }));
        v.dispatchEvent(new TouchEvent('touchend', { touches: [], changedTouches: t(), bubbles: true, cancelable: true })); await new Promise(r => setTimeout(r, 60)); } }""")
    pg.wait_for_function("() => document.querySelector('.mano-zoom')?.textContent === '250%'")
    pg.evaluate(FERMO)

    pg.evaluate(CENTRO); pg.evaluate(FRAME); a = pg.evaluate(POS)
    pg.evaluate(PASSATA, [2, 10, 12, False]); pg.evaluate(FRAME); c = pg.evaluate(POS)   # 11° dalla verticale
    ok(c[0] == a[0] and 100 <= c[1] - a[1] <= 130, '1: passata verticale storta (11°): solo verticale (dx %d, dy %d)' % (c[0] - a[0], c[1] - a[1]))
    pg.evaluate(FERMO)

    pg.evaluate(CENTRO); pg.evaluate(FRAME); a = pg.evaluate(POS)
    pg.evaluate(PASSATA, [10, -3, 12, False]); pg.evaluate(FRAME); c = pg.evaluate(POS)   # 17° dall'orizzontale
    ok(c[1] == a[1] and 100 <= c[0] - a[0] <= 130, '2: passata orizzontale storta (17°): solo orizzontale (dx %d, dy %d)' % (c[0] - a[0], c[1] - a[1]))
    pg.evaluate(FERMO)

    pg.evaluate(CENTRO); pg.evaluate(FRAME); a = pg.evaluate(POS)
    pg.evaluate(PASSATA, [8, 8, 10, False]); pg.evaluate(FRAME); c = pg.evaluate(POS)   # 45°
    ok(c[0] - a[0] >= 60 and c[1] - a[1] >= 60, '3: passata diagonale (45°): libera su entrambi gli assi (dx %d, dy %d)' % (c[0] - a[0], c[1] - a[1]))
    pg.evaluate(FERMO)

    pg.evaluate(CENTRO); pg.evaluate(FRAME); a = pg.evaluate(POS)
    pg.evaluate(PASSATA, [4, 30, 4, True]); pg.evaluate(FERMO); c = pg.evaluate(POS)   # colpo veloce verticale: inerzia sullo stesso asse
    ok(c[0] == a[0] and c[1] - a[1] > 130, '4: inerzia di un colpo verticale resta verticale (dx %d, dy %d)' % (c[0] - a[0], c[1] - a[1]))
    b.close()
srv.shutdown()
if err: raise SystemExit('\n'.join('KO ' + e for e in err))
print('TUTTO OK')
