"""U-161 (09/12): «Promemoria» indicava due cose: la scheda dei task e gli avvisi prima di un evento. Nell'editor
dell'evento il gruppo si chiamava «Promemoria» con «+ Aggiungi promemoria», e in Notifiche «Promemoria di eventi e task».
Ora per l'evento sono «Avvisi» («+ Aggiungi avviso»), in Notifiche «Avvisi degli eventi e promemoria»; l'editor del
promemoria (task) resta «Promemoria». L'avviso scelto si salva come prima (campo `promemoria` dell'evento)."""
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
    pg.evaluate("() => apriEvento()"); pg.wait_for_selector('.foglio .titolo-grande')
    pg.locator('.ev-altri > summary').click()   # U-149: avvisi, checklist, note e allegati sono in «Altri dettagli»
    titoli = [t.strip() for t in pg.locator('.foglio .gruppo-titolo').all_inner_texts()]
    ok('Avvisi' in titoli and 'Promemoria' not in titoli, 'editor dell’evento: gruppo «Avvisi», niente «Promemoria» (%s)' % titoli)
    sel = pg.locator('.gruppo:has(.gruppo-titolo:text("Avvisi")) select')
    ok(sel.locator('option').first.inner_text().strip() == '+ Aggiungi avviso', 'la prima voce è «+ Aggiungi avviso»')
    pg.fill('.titolo-grande', 'Visita U161'); sel.select_option('30')
    pg.click('.foglio-testa >> text=Salva'); pg.wait_for_selector('.foglio', state='detached')
    ok(pg.evaluate("() => (Stato.tutti('evento').find(e => e.titolo === 'Visita U161') || {}).promemoria") == [30], 'l’avviso di 30 minuti si salva sull’evento (invariato)')
    pg.evaluate("() => apriTask()"); pg.wait_for_selector('.foglio .titolo-grande')
    ok('promemoria' in pg.locator('.foglio-testa').inner_text().lower(), 'l’editor del task resta «Nuovo promemoria» (%s)' % pg.locator('.foglio-testa').inner_text().replace('\n', ' '))
    b.close()

print('U-161: %d controlli falliti' % len(err) if err else 'TUTTO OK U-161')
raise SystemExit(1 if err else 0)
