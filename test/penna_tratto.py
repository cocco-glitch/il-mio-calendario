"""Penna C (09/12, scouting 2026-12-09-penna-appunti): il tratto.
Prima:
- il tratto era una spezzata: segmenti dritti tra i campioni, spigoloso in velocità;
- il tratto vivo si ridisegnava a ogni evento della penna, anche 4–8 volte per fotogramma con i campioni a 240 Hz;
- nessun punto predetto, quindi la punta inseguiva la penna;
- al rilascio il tratto finiva prima della penna, perché la stabilizzazione resta indietro di qualche unità.

Ora:
1. curve sui punti medi per la scrittura, mentre le forme (rettangolo, triangolo) restano con gli spigoli vivi;
2. un solo disegno del tratto vivo per fotogramma, qualunque sia il numero di eventi;
3. i punti predetti dal browser compaiono sulla punta ma non entrano nel tratto salvato;
4. il tratto salvato arriva dove la penna si è alzata."""
from playwright.sync_api import sync_playwright
from comune import servi

srv, base = servi()
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)
FRAME = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 400, 'height': 860}); pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_function("() => typeof Appunti !== 'undefined' && !!document.querySelector('main')"); pg.evaluate('() => disegnoMano()')

    # 1. curve: scrittura (campioni fitti) contro forme (pochi punti, lati lunghi)
    r = pg.evaluate("""() => { const P = CanvasRenderingContext2D.prototype, q0 = P.quadraticCurveTo; let n = 0; P.quadraticCurveTo = function (...a) { n++; return q0.apply(this, a); };
      const g = document.createElement('canvas').getContext('2d'), onda = []; for (let i = 0; i < 40; i++) onda.push([i * 3, 100 + Math.sin(i / 2) * 12, 40 + i]);
      const conta = t => { n = 0; tracciaTratto(g, t, 1); return n; };
      const r = { penna: conta({ c: '#000', w: 3, k: 'p', p: onda }), biro: conta({ c: '#000', w: 3, k: 'b', p: onda }),
        rett: conta({ c: '#000', w: 3, k: 'b', p: [[0,0,50],[200,0,50],[200,120,50],[0,120,50],[0,0,50]] }),
        tri: conta({ c: '#000', w: 3, k: 'p', p: [[100,0,50],[200,100,50],[0,100,50],[100,0,50]] }) };
      P.quadraticCurveTo = q0; return r; }""")
    ok(r['penna'] >= 30 and r['biro'] >= 30, '1: scrittura a curve (stilografica %d, biro %d curve su 40 punti)' % (r['penna'], r['biro']))
    ok(r['rett'] == 0 and r['tri'] == 0, '1: forme con gli spigoli vivi (rettangolo %d, triangolo %d curve)' % (r['rett'], r['tri']))

    pg.evaluate("() => { localStorage.setItem('pref-mano', JSON.stringify({ tipo: 'p', stab: 4 })); }"); pg.reload()
    pg.wait_for_function("() => typeof Appunti !== 'undefined' && !!document.querySelector('main')")
    pg.evaluate("() => { const i = imp(); i.modoAppunti = 'mano'; Stato.salva(i, true); apriAppunto(); }"); pg.wait_for_selector('.mano-vivo'); pg.evaluate(FRAME)
    v = pg.locator('.mano-vivo').bounding_box(); x0, y0 = v['x'] + 40, v['y'] + 200
    EV = """const v = document.querySelector('.mano-vivo'); const ev = (t, x, y, pred) => { const e = new PointerEvent(t, { pointerId: 4, pointerType: 'pen', clientX: x, clientY: y, pressure: .6, buttons: t === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true });
      if (pred) Object.defineProperty(e, 'getPredictedEvents', { value: () => pred.map(([a, b]) => new PointerEvent('pointermove', { pointerId: 4, pointerType: 'pen', clientX: a, clientY: b, pressure: .6, buttons: 1 })) }); return e; };"""

    # 2. un disegno del tratto vivo per fotogramma
    n = pg.evaluate("""async ([x, y]) => { %s
      window.__n = 0; const o = tracciaTratto; tracciaTratto = function (...a) { window.__n++; return o.apply(this, a); };
      v.dispatchEvent(ev('pointerdown', x, y)); for (let i = 1; i <= 30; i++) v.dispatchEvent(ev('pointermove', x + i * 4, y + Math.sin(i / 3) * 8));
      const durante = window.__n; await new Promise(r => requestAnimationFrame(() => r())); const dopo = window.__n; tracciaTratto = o; return [durante, dopo]; }""" % EV, [x0, y0])
    ok(n[0] == 0 and 1 <= n[1] <= 2, '2: 30 eventi nello stesso fotogramma = %d disegni subito, %d al fotogramma (prima: uno per evento)' % (n[0], n[1] - n[0]))

    # 3. punti predetti: sulla punta, non nel tratto salvato
    vivo = pg.evaluate("""async ([x, y]) => { %s
      v.dispatchEvent(ev('pointermove', x + 124, y, [[x + 150, y], [x + 170, y]])); await new Promise(r => requestAnimationFrame(() => r()));
      const c = document.querySelector('.mano-vivo'), rr = c.getBoundingClientRect(), d = c.width / c.clientWidth;
      const px = c.getContext('2d').getImageData(Math.round((x + 140 - rr.left) * d), Math.round((y - rr.top) * d) - 4, 1, 9).data; let mx = 0; for (let i = 3; i < px.length; i += 4) mx = Math.max(mx, px[i]); return mx; }""" % EV, [x0, y0])
    ok(vivo > 100, '3: i punti predetti si vedono sulla punta (alfa %d)' % vivo)
    finale = pg.evaluate("""async ([x, y]) => { %s
      v.dispatchEvent(ev('pointermove', x + 128, y)); v.dispatchEvent(ev('pointerup', x + 128, y)); await new Promise(r => requestAnimationFrame(() => r()));
      document.querySelector('.appunto-titolo').value = 'Tratto C'; document.querySelector('.appunto-titolo').dispatchEvent(new Event('input')); return 1; }""" % EV, [x0, y0])
    pg.wait_for_function("() => (Stato.tutti('appunto').find(a => a.titolo === 'Tratto C')?.mano?.t || []).length === 1", timeout=5000)
    pts = pg.evaluate("""([x, y]) => { const t = decodTratto(Stato.tutti('appunto').find(a => a.titolo === 'Tratto C').mano.t[0]), c = document.querySelector('.mano-vivo'), rr = c.getBoundingClientRect(), sc = document.querySelector('.mano-box').clientWidth / 1000;
      const u = t.p[t.p.length - 1]; return { maxX: Math.max(...t.p.map(q => q[0])), fineX: u[0], fineY: u[1], atteso: [(x + 128 - rr.left + document.querySelector('.mano-foglio').scrollLeft) / sc, (y - rr.top + document.querySelector('.mano-foglio').scrollTop) / sc] }; }""", [x0, y0])
    ok(pts['maxX'] < pts['atteso'][0] + 1, '3: i punti predetti non entrano nel tratto salvato (x massima %.1f, penna alzata a %.1f)' % (pts['maxX'], pts['atteso'][0]))
    # 4. la coda: l'ultimo punto salvato è dove la penna si è alzata
    dx = abs(pts['fineX'] - pts['atteso'][0]); dy = abs(pts['fineY'] - pts['atteso'][1])
    ok(dx < 1 and dy < 1, '4: il tratto arriva dove si alza la penna (scarto %.1f, %.1f unità del foglio)' % (dx, dy))
    b.close()
print('FALLITI %d' % len(err) if err else 'TUTTO OK penna C (tratto)')
if err: raise SystemExit(1)
