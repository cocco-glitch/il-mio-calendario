"""U-071 (09/12): il «?» dei suggerimenti c'era solo in Oggi e Studio, ma ogni scheda ha suggerimenti in ELENCO
(Calendario, Promemoria, Note, Appunti, Biblioteca, Cerca, Altro). Ora il «?» è nella testata di ogni scheda e apre i
suggerimenti di quella schermata (o dice che non ce ne sono). I fumetti automatici restano solo in Oggi e Studio.
A 360 px la testata non scorre di lato."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800})
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { const a = window.avviso; window.avviso = (t, ...r) => { (window.__avvisi = window.__avvisi || []).push(String(t)); return a(t, ...r); }; }")
    for s in ('cal', 'task', 'note', 'appunti', 'biblioteca', 'cerca', 'altro'):
        pg.evaluate("(s) => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); window.__avvisi = []; vai(s); }", s)
        pg.wait_for_function("(s) => UI.scheda === s && !!document.querySelector('.testata .aiuti-btn')", arg=s)
        larga = pg.evaluate("() => { const t = document.querySelector('.testata'); return t.scrollWidth > t.clientWidth + 1; }")
        pg.locator('.testata .aiuti-btn').click()
        pg.wait_for_function("() => !!document.querySelector('.aiuto') || window.__avvisi.length > 0")
        esito = 'fumetto' if pg.locator('.aiuto').count() else ' '.join(pg.evaluate("() => window.__avvisi"))
        ok(not larga and (esito == 'fumetto' or 'non ci sono suggerimenti' in esito), '%s: «?» nella testata, risponde (%s), testata senza scorrimento' % (s, esito))
    b.close()

print('U-071: %d controlli falliti' % len(err) if err else 'TUTTO OK U-071')
raise SystemExit(1 if err else 0)
