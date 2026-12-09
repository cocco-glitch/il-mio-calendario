"""U-176: da 900 px in su il titolo della testata sta nella stessa colonna del contenuto.
Prima: a 1280 px il titolo partiva a x=226 e il contenuto (.pagina centrata a 860 px, margine 14) a x=329: 103 px di scarto.
Ora la testata usa lo stesso calcolo della colonna (860 px; Calendario 1200; Biblioteca 1400). Sul telefono resta 16 px.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# si misura a transizione finita: la pagina entra con uno spostamento di 28 px
MISURA = """async () => { await Promise.all(document.getAnimations().filter(a => a.effect?.getTiming().iterations !== Infinity).map(a => a.finished.catch(() => null))); const h = document.querySelector('.testata h1').getBoundingClientRect(), p = document.querySelector('main .pagina');
  const r = p.getBoundingClientRect(), pad = parseFloat(getComputedStyle(p).paddingLeft);
  return { titolo: Math.round(h.left), contenuto: Math.round(r.left + pad) }; }"""
SCHEDE = ['oggi', 'cal', 'studio', 'biblioteca', 'appunti', 'altro']

with sync_playwright() as p:
    b = p.chromium.launch()
    for larg in (360, 1000, 1280, 1700):
        ctx = b.new_context(viewport={'width': larg, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pagina_err = []
        pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        for s in SCHEDE:
            pg.evaluate("s => vai(s)", s)
            pg.wait_for_function("s => document.querySelector('main .pagina') && UI.scheda === s", arg=s)
            m = pg.evaluate(MISURA)
            if larg < 900:
                ok(m['titolo'] == 16, '%d · %s: sul telefono il titolo resta a 16 px (%s)' % (larg, s, m))
            else:
                ok(abs(m['titolo'] - m['contenuto']) <= 3, '%d · %s: titolo allineato al contenuto (%s)' % (larg, s, m))
        ok(not pagina_err, '%d: nessun errore in pagina (%s)' % (larg, pagina_err[:2]))
        ctx.close()
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
