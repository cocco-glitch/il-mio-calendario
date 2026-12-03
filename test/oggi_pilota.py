"""D4 pilota di Oggi: interruttore in Aspetto (stessa preferenza del quiz), riepilogo in 3 tessere, riquadri piegati sotto «Adesso», un solo «Inizia». Solo UI."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    pg = ctx.new_page()
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1])
    pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1')")
    pg.evaluate("vai('oggi')")
    pg.wait_for_selector('.studia-ora')
    ok(pg.locator('.og-riepilogo, .og-piega').count() == 0, 'senza interruttore Oggi resta com\'era')
    # Interruttore in Altro › Aspetto › Suoni e animazioni
    pg.evaluate("UI.altroSez='aspetto'; vai('altro')")
    sel = pg.locator('.riga', has_text='Nuovo aspetto (prova)').locator('select')
    ok(sel.count() == 1 and sel.input_value() == 'no', 'interruttore in Aspetto, spento di base')
    sel.select_option('si')
    ok(pg.evaluate("JSON.parse(localStorage.getItem('imc-quiz-preferenze')).pilota") is True, 'stessa preferenza del quiz')
    pg.evaluate("vai('oggi')")
    pg.wait_for_selector('.og-pilota .og-riepilogo')
    ok(pg.locator('.og-tessera').count() == 3, 'riepilogo in 3 tessere')
    pieghe = pg.locator('.og-piega')
    ok(pieghe.count() >= 1, 'riquadri sotto «Adesso» piegati (%d)' % pieghe.count())
    ok(pg.evaluate("[...document.querySelectorAll('.og-piega')].every(d => !d.open)"), 'piegati chiusi di base')
    inizia = pg.evaluate("[...document.querySelectorAll('main button')].filter(b => /Inizia/.test(b.textContent) && b.offsetParent).length")
    ok(inizia == 1, 'un solo «Inizia» in vista (%d)' % inizia)
    ok(pg.locator('.og-pilota > section.card:not(.adesso)').count() == 0, 'nessun muro di riquadri aperti')
    # Aprire un riquadro: resta aperto al ridisegno
    t = pieghe.first.locator('summary').inner_text()
    pieghe.first.locator('summary').click()
    pg.evaluate('disegna()')
    pg.wait_for_selector('.og-piega')
    ok(pg.evaluate("[...document.querySelectorAll('.og-piega')].some(d => d.open && d.querySelector('summary').textContent === %r)" % t), 'riquadro aperto resta aperto al ridisegno')
    # Tessera dei ripassi apre «Ripassa», se c'è
    if pg.locator('.og-piega .ripassa').count():
        pg.evaluate('disegna()'); pg.wait_for_selector('.og-tessera')
        pg.locator('.og-tessera').nth(1).click()
        ok(pg.evaluate("document.querySelector('.ripassa').closest('details').open"), 'tessera ripassi apre «Ripassa»')
    # Posizione e ritorno: Altro › sezione e Studio › sotto-step, tasto Indietro del telefono
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove()); UI.altroSez = GRUPPI_ALTRO[0][0]; vai('altro')")
    pg.wait_for_function("history.state && history.state.imcPos")
    pg.go_back(); pg.wait_for_function("UI.altroSez === null")
    ok(pg.evaluate("UI.scheda") == 'altro', 'Indietro del telefono: dalla sezione torna ad Altro')
    pg.evaluate("vai('studio')"); pg.wait_for_timeout(500)
    if pg.evaluate("!!document.querySelector('.voce-lista.sotto, .voce-corpo')"):
        pg.evaluate("document.querySelectorAll('.aiuto').forEach(x => x.remove()); document.querySelector('.voce-lista.sotto, .voce-corpo').click()")
        pg.wait_for_function("UI.studioSub && document.querySelector('.testata .indietro')")
        ok(pg.locator('main .btn-testo.indietro').count() == 0, 'sotto-step: il ritorno sale nella testata')
        pg.go_back(); pg.wait_for_function("UI.studioSub === null")
        ok(pg.evaluate("UI.scheda") == 'studio', 'Indietro del telefono: dal sotto-step torna a Studio')
    # Spento: Oggi torna com'era
    pg.evaluate("localStorage.setItem('imc-quiz-preferenze', '{}'); disegna()")
    ok(pg.locator('.og-riepilogo, .og-piega').count() == 0, 'spento: Oggi torna com\'era')
    ok(not errors, 'nessun errore di pagina: %s' % (errors or 'nessuno'))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
