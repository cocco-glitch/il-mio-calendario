"""U-131 (09/12): «Collega il tuo Google Drive» era promesso a chiunque, ma l'app ammette solo gli account autorizzati
(`accountAmmesso`, src/06-drive.ts): con un altro account l'accesso viene rifiutato. Il testo ora lo dice prima del tocco."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 780}); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { UI.altroSez = 'dati'; vai('altro'); }"); pg.wait_for_selector('text=Accedi con Google')
    t = pg.locator('.pagina').inner_text()
    ok('Accedi con Google' in t, 'Altro › I miei dati: «Accedi con Google» presente')
    ok('accetta solo gli account autorizzati' in t and 'accesso viene rifiutato' in t, 'il testo dice chi può collegarsi e cosa succede con un altro account')
    ok(pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), '360 px: niente scorrimento orizzontale')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
