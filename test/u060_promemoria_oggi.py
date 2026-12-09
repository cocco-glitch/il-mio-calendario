"""U-060 (09/12): un promemoria creato da Oggi › ＋ › Promemoria nasceva senza scadenza e non compariva in Oggi (che mostra
solo i promemoria di oggi o scaduti). Ora da Oggi nasce con la scadenza di oggi, già scritta nel modulo e modificabile;
dalla scheda Promemoria resta senza data (invariato)."""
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
    pg = b.new_page(viewport={'width': 360, 'height': 800}); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => vai('oggi')"); pg.wait_for_selector('.piu-testa')
    pg.locator('.piu-testa').click(); pg.wait_for_selector('dialog.dialogo-sfondo[open]')
    pg.locator('dialog.dialogo-sfondo[open] button', has_text='Promemoria').click()
    pg.wait_for_selector('.foglio input.titolo-grande')
    data = pg.locator('.foglio input[type=date]').first.input_value()
    ok(data == pg.evaluate("ymd(oggi())"), 'da Oggi il modulo propone la data di oggi (%r)' % data)
    pg.locator('.foglio input.titolo-grande').fill('Chiamare la segreteria U060')
    pg.locator('.foglio .btn-testo.forte', has_text='Salva').click()
    pg.wait_for_function("() => !document.querySelector('.foglio input.titolo-grande')")
    r = pg.evaluate("() => Stato.tutti('task').find(t => t.titolo === 'Chiamare la segreteria U060')")
    ok(bool(r) and (r.get('scadenza') or '').startswith(pg.evaluate("ymd(oggi())")), 'salvato con scadenza oggi (%s)' % (r and r.get('scadenza')))
    try: pg.wait_for_function("() => document.querySelector('main').textContent.includes('Chiamare la segreteria U060')", timeout=5000); c = True
    except Exception: c = False
    ok(c, 'compare in Oggi')
    # dalla scheda Promemoria il nuovo promemoria resta senza data, come prima
    pg.evaluate("() => { vai('task'); apriTask(); }"); pg.wait_for_selector('.foglio input.titolo-grande')
    ok(pg.locator('.foglio input[type=date]').first.input_value() == '', 'dalla scheda Promemoria: nessuna data imposta (invariato)')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-060: %d controlli falliti' % len(err) if err else 'TUTTO OK U-060')
raise SystemExit(1 if err else 0)
