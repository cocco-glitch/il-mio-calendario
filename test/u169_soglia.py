"""U-169 (09/12): la soglia «da rifare» si cambiava in due posti (Registro errori e Altro › Studio e AI) con codice
diverso, e 0 non era accettato: `parseInt(…) || 70` trasformava 0 in 70 (e il campo mostrava 70 anche con 0 salvato).
Ora si cambia solo in Altro › Studio e AI; il Registro errori la mostra e porta lì con un tocco. 0 si salva e si vede."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, attesa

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
    pg.evaluate("() => { UI.altroSez = 'studio'; vai('altro'); }")
    campo = pg.locator('input[type=number]').first
    campo.wait_for()
    ok(campo.input_value() == '70', 'di base la soglia è 70')
    campo.fill('0'); campo.dispatch_event('change')
    ok(attesa(lambda: pg.wait_for_function("() => imp().sogliaErrori === 0")), '0 si salva come 0 (prima diventava 70)')
    pg.evaluate("() => { vai('oggi'); UI.altroSez = 'studio'; vai('altro'); }"); pg.locator('input[type=number]').first.wait_for()
    ok(pg.locator('input[type=number]').first.input_value() == '0', 'riaperto, il campo mostra 0 (prima 70)')
    campo = pg.locator('input[type=number]').first
    campo.fill(''); campo.dispatch_event('change')
    ok(attesa(lambda: pg.wait_for_function("() => imp().sogliaErrori === 70")), 'un campo svuotato torna al predefinito 70')
    pg.evaluate("() => { const i = imp(); i.sogliaErrori = 55; Stato.salva(i); UI.studioVista = 'errori'; UI.studioSub = null; vai('studio'); }")
    r = pg.locator('.riga', has_text='Soglia «da rifare»')
    r.wait_for()
    ok(r.locator('input').count() == 0 and '55% · Cambia' in r.inner_text(), 'Registro errori: la soglia si legge, non si modifica lì (%s)' % r.inner_text().replace('\n', ' '))
    r.locator('button').click()
    ok(attesa(lambda: pg.wait_for_function("() => UI.scheda === 'altro' && UI.altroSez === 'studio' && !!document.querySelector('input[type=number]')")), '«Cambia» porta all’unica impostazione, in Altro › Studio e AI')
    b.close()

print('U-169: %d controlli falliti' % len(err) if err else 'TUTTO OK U-169')
raise SystemExit(1 if err else 0)
