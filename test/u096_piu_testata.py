"""U-096 (09/12): il «＋» della testata apriva la scelta Evento/Promemoria anche in Biblioteca e Altro, e in Studio
faceva la stessa cosa di «Crea». Ora non c'è in Altro, Studio e Biblioteca (che hanno «Crea» e «＋ Aggiungi»); resta
dove crea davvero qualcosa della schermata (Oggi, Calendario, Promemoria, Note, Appunti), invariato. A 1280 px,
dove il ＋ della testata si vede sempre."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PIU = "() => document.querySelectorAll('.testata [aria-label=\"Nuovo\"]').length"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1280, 'height': 800})
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    for s, atteso in (('altro', 0), ('studio', 0), ('biblioteca', 0), ('oggi', 1), ('cal', 1), ('task', 1), ('note', 1), ('appunti', 1)):
        pg.evaluate("(s) => vai(s)", s); pg.wait_for_function("(s) => UI.scheda === s && !!document.querySelector('.testata')", arg=s)
        n = pg.evaluate(PIU)
        ok(n == atteso, '%s: «＋» nella testata %s (%d)' % (s, 'sì' if atteso else 'no', n))
    pg.evaluate("() => vai('studio')"); pg.wait_for_function("() => UI.scheda === 'studio'")
    ok(pg.locator('button', has_text='Crea').count() >= 1, 'Studio: «Crea» resta il modo di creare')
    pg.evaluate("() => vai('task')"); pg.wait_for_selector('.testata [aria-label="Nuovo"]')
    pg.locator('.testata [aria-label="Nuovo"]').click(); pg.wait_for_selector('.foglio .titolo-grande')
    ok('promemoria' in pg.locator('.foglio-testa').inner_text().lower(), 'Promemoria: il «＋» apre il nuovo promemoria (invariato)')
    b.close()

print('U-096: %d controlli falliti' % len(err) if err else 'TUTTO OK U-096')
raise SystemExit(1 if err else 0)
