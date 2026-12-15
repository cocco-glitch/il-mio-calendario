# Redesign 15/12 (regola ⭐ del 03/12: niente testo tagliato a 360 px): in ogni vista principale il segnaposto di ogni
# campo visibile sta tutto nel campo. Prima Promemoria diceva «+ Nuovo promemoria (Invio per salvare in In…» (tagliato).
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url
srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
MISURA = """() => { const c = document.createElement('canvas').getContext('2d');
  return [...document.querySelectorAll('main input[placeholder], main textarea[placeholder]')].filter(i => i.getClientRects().length).map(i => {
    const s = getComputedStyle(i); c.font = s.fontStyle + ' ' + s.fontWeight + ' ' + s.fontSize + ' ' + s.fontFamily;
    const spazio = i.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight);
    return { p: i.placeholder, w: Math.ceil(c.measureText(i.placeholder).width), spazio: Math.floor(spazio), area: i.tagName === 'TEXTAREA' }; }) }"""
VISTE = [('Oggi', "vai('oggi')"), ('Calendario', "vai('cal')"), ('Studio', "vai('studio')"), ('Biblioteca', "vai('biblioteca')"),
         ('Appunti', "vai('appunti')"), ('Promemoria', "vai('task')")]
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    totale = 0
    for nome, js in VISTE:
        pg.evaluate(js); pg.wait_for_function("() => document.querySelector('main') && document.querySelector('main').innerText.trim().length > 0")
        campi = [c for c in pg.evaluate(MISURA) if not c['area']]   # una textarea va a capo da sola
        totale += len(campi)
        lunghi = [c for c in campi if c['w'] > c['spazio']]
        ok(not lunghi, '%s: %d segnaposto, tutti interi a 360 px %s' % (nome, len(campi), ['%s (%d > %d)' % (c['p'], c['w'], c['spazio']) for c in lunghi]))
    ok(totale >= 3, 'misurati %d segnaposto in tutto (almeno 3: il test vede davvero i campi)' % totale)
    ctx.close(); b.close()
print('TUTTO OK segnaposto_360' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
