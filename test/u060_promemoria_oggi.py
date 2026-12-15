"""U-060 (09/12): un promemoria creato da Oggi › ＋ › Promemoria nasceva senza scadenza e non compariva in Oggi (che mostra
solo i promemoria di oggi o scaduti). Ora da Oggi nasce con la scadenza di oggi, già scritta nel modulo e modificabile;
dalla scheda Promemoria resta senza data (invariato)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); errors = []
    pg.add_init_script(MASCOTTE_SPENTA)   # 15/12: il campo di Oggi c'è con la mascotte spenta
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
    # aggiunta rapida da Oggi senza data: scade oggi e compare in Oggi; dal Calendario resta senza data e la conferma lo dice
    pg.evaluate("() => { document.querySelectorAll('dialog, .foglio-sfondo').forEach(x => x.remove()); vai('oggi'); }"); pg.wait_for_selector('input.rapido')
    pg.evaluate("() => { window.__avvisi = []; const v = window.avviso; window.avviso = (t, ...r) => { __avvisi.push(t); return v(t, ...r); }; }")
    pg.locator('input.rapido').first.fill('ricordami di comprare il pane U060'); pg.locator('input.rapido').first.press('Enter')
    pg.wait_for_function("() => Stato.tutti('task').some(t => t.titolo.includes('pane U060'))")
    r = pg.evaluate("() => Stato.tutti('task').find(t => t.titolo.includes('pane U060'))")
    ok((r.get('scadenza') or '').startswith(pg.evaluate("ymd(oggi())")), 'aggiunta rapida da Oggi: scade oggi (%s)' % r.get('scadenza'))
    try: pg.wait_for_function("() => document.querySelector('main').textContent.includes('pane U060')", timeout=5000); c = True
    except Exception: c = False
    ok(c, 'aggiunta rapida da Oggi: compare in Oggi')
    pg.evaluate("() => { UI.vista = 'agenda'; vai('cal'); }"); pg.wait_for_selector('input.rapido')
    pg.locator('input.rapido').first.fill('ricordami di chiamare Luca U060'); pg.locator('input.rapido').first.press('Enter')
    pg.wait_for_function("() => Stato.tutti('task').some(t => t.titolo.includes('Luca U060'))")
    r = pg.evaluate("() => Stato.tutti('task').find(t => t.titolo.includes('Luca U060'))")
    av = [a for a in pg.evaluate("__avvisi") if 'Luca U060' in a]
    ok(not r.get('scadenza'), 'aggiunta rapida dal Calendario: resta senza data (%s)' % r.get('scadenza'))
    ok(av and 'senza data' in av[0] and pg.evaluate("dataLunga(oggi())") not in av[0], 'la conferma dice «senza data», non la data di oggi (%s)' % av)
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-060: %d controlli falliti' % len(err) if err else 'TUTTO OK U-060')
raise SystemExit(1 if err else 0)
