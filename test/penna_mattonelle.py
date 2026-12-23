"""Penna A+B (09/12, scouting 2026-12-09-penna-appunti): scorrimento e pizzico non ridisegnano più tutti i tratti a ogni fotogramma.
Prima: con 400 tratti a pressione, ogni fotogramma di scorrimento rifaceva ogni tratto visibile (CPU 4×: 34 ms di mediana, p95 79 ms).
Ora i tratti fermi stanno in mattonelle già disegnate; scorrendo si copiano immagini, un tratto nuovo si aggiunge solo alle mattonelle
che tocca, il pizzico scala le mattonelle e il disegno nitido arriva al rilascio. Controlli (lavoro contato con una spia su tracciaTratto,
non col cronometro):
1. scorrimento: 30 fotogrammi costano meno di 3 ridisegni completi (prima: uno a fotogramma);
2. la tela mostra gli stessi pixel di un disegno diretto della stessa finestra (≤ 0,5% di pixel diversi);
3. un tratto nuovo si vede subito, resta dopo essere usciti e rientrati, e non fa ridisegnare la pagina; Annulla lo toglie;
4. pizzico a due dita: 20 fotogrammi costano meno di 2 ridisegni completi; al rilascio lo zoom è applicato e la tela è nitida (come 2)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

srv, base = servi()
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)

GEN = """(n) => { const t = []; let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < n; i++) { const x0 = 40 + (i % 18) * 52, r = Math.floor(i / 18), y0 = 60 + r * 60 + (r >= 10 ? 200 : 0), p = [];   // fascia vuota a 610–850 per il tratto nuovo
    for (let k = 0; k < 60; k++) p.push([Math.round((x0 + k * .7 + Math.sin(k / 3) * 10) * 10) / 10, Math.round((y0 + Math.cos(k / 2.5) * 14 + rnd() * 2) * 10) / 10, 40 + Math.round(30 * Math.sin(k / 7))]);
    t.push(codTratto(i % 5 ? '#1f2a44' : '#e03131', 3, i % 7 ? 'p' : 'b', p)); }
  Stato.salva({ id: 'ap-mat', type: 'appunto', updatedAt: 0, titolo: 'Mattonelle', testo: '', creato: '2026-12-09', mano: { t, h: 1414 * 2, sf: 'quadretti' } }); }"""
SPIA = "() => { window.__n = 0; if (!window.__spia) { const o = tracciaTratto; window.__spia = 1; tracciaTratto = function (...a) { window.__n++; return o.apply(this, a); }; } }"
FRAME = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))"
# pixel della tela contro un disegno diretto della stessa finestra (stessa funzione disegnaMano dell'app)
CONFRONTO = """() => { const cv = document.querySelector('.mano-tela'), f = document.querySelector('.mano-foglio'), m = Stato.prendi('ap-mat').mano;
  const d = cv.width / cv.clientWidth, sc = document.querySelector('.mano-box').clientWidth / 1000;
  const r = document.createElement('canvas'); r.width = cv.width; r.height = cv.height; const g = r.getContext('2d'); g.setTransform(d, 0, 0, d, 0, 0);
  disegnaMano(g, m, sc, false, { ox: f.scrollLeft, oy: f.scrollTop, w: cv.clientWidth, h: cv.clientHeight, passo: 25 * sc });
  const a = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data, b = g.getImageData(0, 0, r.width, r.height).data; let diversi = 0;
  for (let i = 3; i < a.length; i += 4) if (Math.abs(a[i] - b[i]) > 60) diversi++;
  return diversi / (a.length / 4); }"""
PIXEL = """([x, y]) => { const cv = document.querySelector('.mano-tela'), rr = cv.getBoundingClientRect(), d = cv.width / cv.clientWidth;
  const px = cv.getContext('2d').getImageData(Math.round((x - rr.left) * d) - 3, Math.round((y - rr.top) * d) - 3, 7, 7).data; let mx = 0;
  for (let i = 3; i < px.length; i += 4) mx = Math.max(mx, px[i]); return mx; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 400, 'height': 860}, service_workers='block', has_touch=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_function("() => typeof Appunti !== 'undefined' && !!document.querySelector('main')"); pg.evaluate('() => disegnoMano()')
    pg.evaluate(GEN, 400)
    pg.evaluate("() => apriAppunto(Stato.prendi('ap-mat'))"); pg.wait_for_selector('.mano-vivo'); pg.evaluate(FRAME); pg.evaluate(FRAME)
    pg.evaluate(SPIA)
    # un ridisegno completo, misurato con la stessa spia: la finestra disegnata direttamente
    pg.evaluate("""() => { const cv = document.querySelector('.mano-tela'), f = document.querySelector('.mano-foglio'), m = Stato.prendi('ap-mat').mano, sc = document.querySelector('.mano-box').clientWidth / 1000;
      const r = document.createElement('canvas'); disegnaMano(r.getContext('2d'), m, sc, false, { ox: 0, oy: 0, w: cv.clientWidth, h: cv.clientHeight, passo: 25 * sc }); }""")
    pieno = pg.evaluate("() => window.__n")
    ok(pieno > 100, 'un disegno completo della finestra traccia molti tratti (%d)' % pieno)

    # 1. scorrimento
    pg.evaluate("() => { window.__n = 0; }")
    pg.evaluate("""async () => { const f = document.querySelector('.mano-foglio'); for (let i = 0; i < 30; i++) { f.scrollTop += 12; await new Promise(r => requestAnimationFrame(() => r())); } }""")
    pg.evaluate(FRAME)
    n = pg.evaluate("() => window.__n")
    ok(n < 3 * pieno, '1: 30 fotogrammi di scorrimento = %d tratti disegnati (meno di 3 disegni completi = %d)' % (n, 3 * pieno))

    # 2. stessi pixel di un disegno diretto
    diff = pg.evaluate(CONFRONTO)
    ok(diff <= .005, '2: la tela coincide con il disegno diretto (%.2f%% di pixel diversi)' % (diff * 100))

    # 3. un tratto nuovo
    pg.evaluate("() => { document.querySelector('.mano-foglio').scrollTop = 0; }"); pg.evaluate(FRAME); giu = 0
    v = pg.locator('.mano-vivo').bounding_box(); sc = pg.evaluate("() => document.querySelector('.mano-box').clientWidth / 1000")
    x0, y0 = v['x'] + 60, v['y'] + 730 * sc   # fascia vuota tra i tratti, con la pagina piena attorno
    pg.evaluate("() => { window.__n = 0; }")
    pg.evaluate("""([x, y]) => { const v = document.querySelector('.mano-vivo'); const ev = (t, x, y) => new PointerEvent(t, { pointerId: 5, pointerType: 'pen', clientX: x, clientY: y, pressure: .7, buttons: t === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true });
      v.dispatchEvent(ev('pointerdown', x, y)); for (let i = 1; i <= 40; i++) v.dispatchEvent(ev('pointermove', x + i * 5, y)); v.dispatchEvent(ev('pointerup', x + 200, y)); }""", [x0, y0])
    pg.evaluate(FRAME)
    n = pg.evaluate("() => window.__n")
    ok(n < pieno / 4, '3: il tratto nuovo non fa ridisegnare la pagina (%d tratti disegnati, un disegno completo = %d)' % (n, pieno))
    ok(pg.evaluate(PIXEL, [x0 + 100, y0]) > 200, '3: il tratto nuovo si vede sulla tela')
    pg.evaluate("""async () => { const f = document.querySelector('.mano-foglio'); f.scrollTop = 1500; await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r()))); f.scrollTop = %d; }""" % giu); pg.evaluate(FRAME)
    ok(pg.evaluate(PIXEL, [x0 + 100, y0]) > 200, '3: il tratto resta dopo essere usciti e rientrati')
    pg.locator('.mano-barra [aria-label="Annulla"]').click(); pg.evaluate(FRAME)
    ok(pg.evaluate(PIXEL, [x0 + 100, y0]) < 140, '3: Annulla toglie il tratto anche dalla tela (resta la quadrettatura: alfa ≤ 100 agli incroci, inchiostro 255)')

    # 4. pizzico a due dita
    pg.evaluate("() => { window.__n = 0; }")
    pg.evaluate("""async () => { const f = document.querySelector('.mano-foglio'), r = f.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + 300;
      const tocchi = dd => [new Touch({ identifier: 1, target: f, clientX: cx - dd, clientY: cy }), new Touch({ identifier: 2, target: f, clientX: cx + dd, clientY: cy })];
      const invia = (tipo, t, ch) => f.dispatchEvent(new TouchEvent(tipo, { touches: t, targetTouches: t, changedTouches: ch || t, bubbles: true, cancelable: true }));
      invia('touchstart', tocchi(40));
      for (let i = 1; i <= 20; i++) { invia('touchmove', tocchi(40 + i * 4)); await new Promise(r => requestAnimationFrame(() => r())); }
      invia('touchend', [], tocchi(120)); }""")
    durante = pg.evaluate("() => window.__n")
    pg.wait_for_function("() => { const z = document.querySelector('.mano-zoom'); return z && !z.hidden; }", timeout=5000)
    ok(durante < 2 * pieno + pg.evaluate("() => 0"), '4: pizzico, 20 fotogrammi = %d tratti disegnati compreso il nitido finale (meno di 2 disegni completi = %d)' % (durante, 2 * pieno))
    pg.evaluate(FRAME)
    z = pg.evaluate("() => document.querySelector('.mano-zoom').textContent")
    ok(z.endswith('%') and int(z[:-1]) > 150, '4: al rilascio lo zoom è applicato (%s)' % z)
    diff = pg.evaluate(CONFRONTO)
    ok(diff <= .005, '4: dopo il pizzico la tela è nitida come il disegno diretto (%.2f%% di pixel diversi)' % (diff * 100))
    b.close()
print('FALLITI %d' % len(err) if err else 'TUTTO OK penna A+B (mattonelle)')
if err: raise SystemExit(1)
