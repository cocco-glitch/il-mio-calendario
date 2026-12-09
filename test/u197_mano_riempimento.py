"""U-197: negli appunti a mano una forma «Colorata» perdeva il riempimento quando la si spostava con il lazo, quando la si
trasformava in flashcard (stesso difetto nella copia per la carta) e quando la gomma parziale la tagliava.
Ora il riempimento (5° campo del tratto) segue la forma: spostata, duplicata e tagliata resta colorata. Tagliata in un punto,
una forma chiusa resta un solo pezzo pieno (l'ultimo pezzo continua nel primo), quindi il colore non si spezza in spicchi.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

EV = '''([pts]) => { const c = document.querySelector('.mano-vivo'), r = c.getBoundingClientRect();
  const e = (n, x, y) => c.dispatchEvent(new PointerEvent(n, { pointerId: 9, pointerType: 'pen', pressure: .6, clientX: r.left + x, clientY: r.top + y, bubbles: true, cancelable: true }));
  e('pointerdown', pts[0][0], pts[0][1]); pts.slice(1).forEach(q => e('pointermove', q[0], q[1])); const l = pts[pts.length - 1]; e('pointerup', l[0], l[1]); }'''
DATI = "Appunti.tutti().find(a => a.titolo === 'Prova riempimento')"
TRATTI = "() => %s.mano.t.map(decodTratto).map(t => ({ f: t.f || '', n: t.p.length, x: t.p.reduce((s, q) => s + q[0], 0) / t.p.length }))" % DATI

def chiudi_e_leggi(pg):
    pg.click('.visore-testa button:has-text("Chiudi")'); pg.wait_for_timeout(300)
    return pg.evaluate(TRATTI)

def riapri(pg):
    pg.locator('.nota-tessera', has_text='Prova riempimento').first.click(); pg.wait_for_selector('.mano-vivo'); pg.wait_for_timeout(200)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 820, 'height': 1100}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => localStorage.removeItem('pref-mano')")
    pg.locator('.tabbar button', has_text='Appunti').click(); pg.wait_for_timeout(200)
    pg.click('text=＋ Nuovo appunto'); pg.wait_for_selector('.appunto-modo')
    pg.click('.appunto-modo button:has-text("A mano")'); pg.wait_for_selector('.mano-vivo'); pg.wait_for_timeout(200)
    pg.fill('.appunto-titolo', 'Prova riempimento')
    # ellisse colorata
    pg.click('.mano-barra button[aria-label^="Forme"]'); pg.click('.mano-barra button[aria-label^="Forme"]'); pg.wait_for_selector('.mano-opzioni .chip:has-text("Ellisse")')
    pg.click('.mano-opzioni .chip:has-text("Ellisse")'); pg.click('.mano-opzioni .chip:has-text("Colorata")')
    pg.evaluate(EV, [[[100, 300], [200, 360], [300, 420]]]); pg.wait_for_timeout(150)
    t0 = chiudi_e_leggi(pg)
    ok(len(t0) == 1 and t0[0]['f'] and t0[0]['n'] > 40, 'ellisse colorata disegnata (%s)' % t0)
    riapri(pg)

    # 1. lazo: cerchia e trascina di 120 px a destra
    pg.click('.mano-barra button[aria-label^="Lazo"]')
    pg.evaluate(EV, [[[60, 260], [360, 260], [360, 470], [60, 470], [60, 262]]]); pg.wait_for_selector('.mano-azioni:not([hidden])')
    pg.evaluate(EV, [[[200, 360], [260, 360], [320, 360]]]); pg.wait_for_timeout(150)
    t1 = chiudi_e_leggi(pg)
    ok(len(t1) == 1 and t1[0]['x'] > t0[0]['x'] + 20, 'il lazo ha spostato l’ellisse (x media %.0f → %.0f)' % (t0[0]['x'], t1[0]['x'] if t1 else 0))
    ok(len(t1) == 1 and t1[0]['f'] == t0[0]['f'], 'spostata con il lazo resta colorata (%s)' % (t1[0]['f'] if t1 else None))
    riapri(pg)

    # 2. lazo + Duplica: anche la copia è colorata
    pg.click('.mano-barra button[aria-label^="Lazo"]')
    pg.evaluate(EV, [[[60, 200], [560, 200], [560, 520], [60, 520], [60, 202]]]); pg.wait_for_selector('.mano-azioni:not([hidden])')
    pg.click('.mano-azioni button:has-text("Duplica")'); pg.click('.mano-azioni button:has-text("Fine")')
    t2 = chiudi_e_leggi(pg)
    ok(len(t2) == 2 and all(x['f'] for x in t2), 'duplicata: originale e copia colorate (%s)' % [x['f'] for x in t2])
    # tengo una sola ellisse per il passo 3
    pg.evaluate("() => { const a = %s; a.mano.t = a.mano.t.slice(0, 1); return Stato.salva(a); }" % DATI)
    riapri(pg)

    # 3. gomma parziale: un taglio sul bordo destro dell'ellisse
    pg.click('.mano-barra button[aria-label^="Penna:"]'); pg.click('.mano-opzioni .chip:has-text("Parziale")')
    pg.click('.mano-barra button[aria-label^="Gomma"]')
    prima = pg.evaluate("() => %s.mano.t.map(decodTratto)[0].p" % DATI)
    dx = max(q[0] for q in prima); yc = sum(q[1] for q in prima) / len(prima)
    # dal foglio allo schermo: l'ellisse disegnata con centro a x = 200 px dello schermo ha centro t0 nel foglio
    scala = 200 / t0[0]['x']
    pg.evaluate(EV, [[[dx * scala, yc * scala - 4], [dx * scala, yc * scala], [dx * scala, yc * scala + 4]]]); pg.wait_for_timeout(150)
    t3 = chiudi_e_leggi(pg)
    pieni = [x for x in t3 if x['f']]
    ok(t3 and sum(x['n'] for x in t3) < len(prima), 'la gomma parziale ha tagliato l’ellisse (%d → %d punti)' % (len(prima), sum(x['n'] for x in t3)))
    ok(len(t3) == 1 and len(pieni) == 1, 'tagliata in un punto resta un solo pezzo e resta colorata (%d pezzi, %d colorati)' % (len(t3), len(pieni)))

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
