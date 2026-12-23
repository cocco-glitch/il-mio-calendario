"""Penna D (09/12, scouting 2026-12-09-penna-appunti): il dito scorre sempre, la penna non scorre mai.
Prima: il foglio era `touch-action: pan-y` (la tela) e `pan-x pan-y` (il foglio) con lo scorrimento del browser: una penna che partiva in
verticale poteva diventare uno scorrimento (tratto annullato con pointercancel su Chrome Android), e col foglio dentro la pagina lo
scorrimento restava chiuso nel foglio (overscroll contain). Ora il foglio non lascia nulla al browser (touch-action: none) e lo scorrimento
a un dito lo fa l'app:
1. foglio e tele con touch-action: none;
2. un dito trascinato scorre il foglio della stessa distanza;
3. un colpo veloce continua per inerzia dopo il rilascio;
4. arrivati in fondo al foglio, il trascinamento continua sulla pagina che lo contiene;
5. mentre la penna scrive, e per un attimo dopo, un dito (o il palmo) non scorre; un contatto largo (palmo) non scorre mai."""
from playwright.sync_api import sync_playwright
from comune import servi

srv, base = servi()
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)
FRAME = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))"
STABILE = """sel => new Promise(r => { const e = document.querySelector(sel); let s = e.scrollTop, n = 0; const f = () => { if (e.scrollTop === s) n++; else { n = 0; s = e.scrollTop; } if (n >= 12) r(true); else requestAnimationFrame(f); }; requestAnimationFrame(f); })"""   # scorrimento fermo per 12 fotogrammi
# la penna rende il dito «palmo» per 500 ms: si aspetta che siano passati dall'ultima penna (condizione sul tempo della pagina, non un tempo fisso del test)
DOPO_PENNA = "ms => performance.now() - window.__tPenna > ms"
# trascina un dito sul foglio: passi di dy px, un fotogramma l'uno; raggio = larghezza del contatto
TRASCINA = """async ([dy, passi, raggio, lascia]) => { const v = document.querySelector('.mano-vivo'), r = v.getBoundingClientRect(), x = r.left + 100; let y = r.top + 300;
  const t = yy => [new Touch({ identifier: 7, target: v, clientX: x, clientY: yy, radiusX: raggio, radiusY: raggio })];
  const invia = (tipo, l, ch) => v.dispatchEvent(new TouchEvent(tipo, { touches: l, targetTouches: l, changedTouches: ch || l, bubbles: true, cancelable: true }));
  invia('touchstart', t(y));
  for (let i = 0; i < passi; i++) { y -= dy; invia('touchmove', t(y)); await new Promise(r => requestAnimationFrame(() => r())); }
  if (lascia) invia('touchend', [], t(y)); }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 400, 'height': 860}, has_touch=True, service_workers='block')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_function("() => typeof Appunti !== 'undefined' && !!document.querySelector('main')"); pg.evaluate('() => disegnoMano()')
    pg.evaluate("() => Stato.salva({ id: 'ap-dito', type: 'appunto', updatedAt: 0, titolo: 'Dito', testo: '', creato: '2026-12-09', mano: { t: [codTratto('#1f2a44', 3, 'p', [[100, 100, .5], [300, 120, .5]])], h: 1414 * 3, sf: 'righe' } })")
    pg.evaluate("() => apriAppunto(Stato.prendi('ap-dito'))"); pg.wait_for_selector('.mano-vivo'); pg.evaluate(FRAME)
    # un tocco di penna: da qui in poi il dito non scrive più, scorre (come su un tablet con la penna)
    pg.evaluate("""() => { const v = document.querySelector('.mano-vivo'), r = v.getBoundingClientRect();
      for (const t of ['pointerdown', 'pointerup']) v.dispatchEvent(new PointerEvent(t, { pointerId: 3, pointerType: 'pen', clientX: r.left + 30, clientY: r.top + 30, pressure: t === 'pointerdown' ? .5 : 0, buttons: t === 'pointerdown' ? 1 : 0, bubbles: true, cancelable: true })); window.__tPenna = performance.now(); }""")
    pg.wait_for_function(DOPO_PENNA, arg=520)
    pg.evaluate("() => { const c = document.querySelector('.visore-corpo'); c.appendChild(Object.assign(document.createElement('div'), { style: 'height:2000px' })); }")   # la pagina sotto il foglio scorre anche lei

    # 1
    ta = pg.evaluate("() => [document.querySelector('.mano-foglio'), document.querySelector('.mano-vivo'), document.querySelector('.mano-tela')].map(e => getComputedStyle(e).touchAction)")
    ok(all(x == 'none' for x in ta), '1: foglio e tele senza gesti del browser (%s)' % ta)

    # 2
    s0 = pg.evaluate("() => document.querySelector('.mano-foglio').scrollTop")
    pg.evaluate(TRASCINA, [10, 12, 4, False]); pg.evaluate(FRAME)
    s1 = pg.evaluate("() => document.querySelector('.mano-foglio').scrollTop")
    ok(110 <= s1 - s0 <= 130, '2: un dito trascinato di 120 px scorre il foglio di %d px' % (s1 - s0))
    pg.evaluate("""() => { const v = document.querySelector('.mano-vivo'); v.dispatchEvent(new TouchEvent('touchend', { touches: [], changedTouches: [new Touch({ identifier: 7, target: v, clientX: 0, clientY: 0 })], bubbles: true })); }""")

    # 3 inerzia
    pg.evaluate("() => { document.querySelector('.mano-foglio').scrollTop = 0; }"); pg.evaluate(FRAME)
    pg.evaluate(TRASCINA, [30, 4, 4, True]); a = pg.evaluate("() => document.querySelector('.mano-foglio').scrollTop")
    pg.evaluate(FRAME); pg.evaluate(FRAME); pg.evaluate(FRAME)
    c = pg.evaluate("() => document.querySelector('.mano-foglio').scrollTop")
    ok(c > a + 10, '3: dopo un colpo veloce il foglio continua per inerzia (%d → %d px)' % (a, c))
    pg.wait_for_function(STABILE, arg='.mano-foglio', timeout=8000)

    # 4 catena verso la pagina
    pg.evaluate("() => { const f = document.querySelector('.mano-foglio'); f.scrollTop = f.scrollHeight; document.querySelector('.visore-corpo').scrollTop = 0; }"); pg.evaluate(FRAME)
    pg.evaluate(TRASCINA, [10, 10, 4, True]); pg.evaluate(FRAME)
    corpo = pg.evaluate("() => document.querySelector('.visore-corpo').scrollTop")
    ok(corpo >= 60, '4: in fondo al foglio il dito scorre la pagina (%d px)' % corpo)
    pg.wait_for_function(STABILE, arg='.mano-foglio', timeout=8000); pg.wait_for_function(STABILE, arg='.visore-corpo', timeout=8000)   # l'inerzia agganciata alla pagina si spegne

    # 5 penna giù, poi palmo
    pg.evaluate("() => { document.querySelector('.mano-foglio').scrollTop = 200; document.querySelector('.visore-corpo').scrollTop = 0; }"); pg.evaluate(FRAME)
    pg.evaluate("""() => { const v = document.querySelector('.mano-vivo'), r = v.getBoundingClientRect();
      v.dispatchEvent(new PointerEvent('pointerdown', { pointerId: 8, pointerType: 'pen', clientX: r.left + 200, clientY: r.top + 100, pressure: .5, buttons: 1, bubbles: true, cancelable: true })); }""")
    pg.evaluate(TRASCINA, [10, 8, 4, True])
    s = pg.evaluate("() => [document.querySelector('.mano-foglio').scrollTop, document.querySelector('.visore-corpo').scrollTop]")
    ok(s == [200, 0], '5: con la penna giù il dito non scorre (foglio %d, pagina %d)' % tuple(s))
    pg.evaluate("""() => { const v = document.querySelector('.mano-vivo'), r = v.getBoundingClientRect();
      v.dispatchEvent(new PointerEvent('pointerup', { pointerId: 8, pointerType: 'pen', clientX: r.left + 210, clientY: r.top + 100, pressure: 0, buttons: 0, bubbles: true, cancelable: true })); window.__tPenna = performance.now(); }""")
    pg.evaluate(TRASCINA, [10, 8, 4, True])
    s = pg.evaluate("() => document.querySelector('.mano-foglio').scrollTop")
    ok(s == 200, '5: subito dopo la penna il palmo non scorre (%d)' % s)
    pg.wait_for_function(DOPO_PENNA, arg=520)
    pg.evaluate(TRASCINA, [10, 8, 40, True])
    s = pg.evaluate("() => document.querySelector('.mano-foglio').scrollTop")
    ok(s == 200, '5: un contatto largo (palmo, raggio 40 px) non scorre (%d)' % s)
    pg.evaluate(TRASCINA, [10, 8, 4, True]); pg.evaluate(FRAME)
    s = pg.evaluate("() => document.querySelector('.mano-foglio').scrollTop")
    ok(s >= 270, '5: più tardi il dito torna a scorrere (%d)' % s)

    # 6 due trascinamenti di fila che finiscono nello stesso punto non sono un doppio tocco (prima: zoom al 250%); un doppio tocco vero sì
    larg = "() => document.querySelector('.mano-box').clientWidth"
    w0 = pg.evaluate(larg); pg.wait_for_function(DOPO_PENNA, arg=520)
    pg.evaluate(TRASCINA, [10, 6, 4, True]); pg.evaluate(TRASCINA, [10, 6, 4, True]); pg.evaluate("() => { window.__tPenna = performance.now(); }"); pg.wait_for_function(DOPO_PENNA, arg=350)   # uno zoom (240 ms) sarebbe già finito
    ok(pg.evaluate(larg) == w0, '6: due trascinamenti rapidi non cambiano lo zoom (%d → %d px)' % (w0, pg.evaluate(larg)))
    pg.evaluate(TRASCINA, [0, 0, 4, True]); pg.evaluate(TRASCINA, [0, 0, 4, True]); pg.wait_for_function("w => document.querySelector('.mano-box').clientWidth > 2 * w", arg=w0, timeout=3000)
    ok(pg.evaluate(larg) > w0 * 2, '6: un doppio tocco fermo ingrandisce ancora (%d → %d px)' % (w0, pg.evaluate(larg)))
    b.close()
print('FALLITI %d' % len(err) if err else 'TUTTO OK penna D (dito)')
if err: raise SystemExit(1)
