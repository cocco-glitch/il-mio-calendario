"""U-163 (09/12): dalla flashcard non si arrivava all'appunto da cui era nata (mazzo `mz-ap-<id>`). Ora, nella sessione
di ripasso, l'etichetta della carta ha «Apri l'appunto»: si apre l'appunto d'origine e la sessione resta sotto; le carte
di un mazzo normale non hanno il collegamento."""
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
    idm = pg.evaluate("""() => { const a = Appunti.nuovo({ titolo: 'Cellula U163', testo: 'mitocondrio :: produce ATP' }); Appunti.salva(a);
      return 'mz-ap-' + a.id.replace(/^ap-/, ''); }""")
    pg.evaluate("(m) => avviaCarte([m], 'Cellula U163', { richiesta: true })", idm)
    pg.wait_for_selector('.carta-mazzo')
    ok(pg.locator('.carta-mazzo .carta-appunto').count() == 1, 'la carta nata dall’appunto ha «Apri l’appunto» (%s)' % pg.locator('.carta-mazzo').inner_text())
    pg.locator('.carta-mazzo .carta-appunto').click()
    pg.wait_for_function("() => [...document.querySelectorAll('.visore .appunto-testo')].some(t => t.value.includes('mitocondrio :: produce ATP'))")
    ok(pg.evaluate("() => document.querySelector('.appunto-testo').value.includes('mitocondrio :: produce ATP')"), 'si apre l’appunto d’origine con il suo testo')
    ok(pg.locator('.carta').count() >= 1, 'la sessione di carte resta aperta sotto')
    pg.evaluate("() => document.querySelectorAll('.visore').forEach(v => v.remove())")
    pg.evaluate("""() => { Stato.salva({ id: 'mz-u163', type: 'mazzo', updatedAt: 0, nome: 'Mazzo U163' }, true);
      Stato.salva({ id: 'cr-u163', type: 'carta', updatedAt: 0, mazzo: 'mz-u163', f: 'osmosi', r: 'passaggio di solvente' }, true);
      avviaCarte(['mz-u163'], 'Mazzo U163', { richiesta: true }); }""")
    pg.wait_for_function("() => /Mazzo U163/.test((document.querySelector('.carta-mazzo') || {}).textContent || '')")
    ok(pg.locator('.carta-mazzo .carta-appunto').count() == 0, 'una carta di un mazzo normale non ha il collegamento')
    b.close()

print('U-163: %d controlli falliti' % len(err) if err else 'TUTTO OK U-163')
raise SystemExit(1 if err else 0)
