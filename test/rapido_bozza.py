"""05/12: il campo rapido di Oggi perdeva il testo quando la pagina si ridisegnava (es. a fine caricamento del piano).
Causa di fase4 instabile («evento creato dal campo rapido» falliva): l'Invio arrivava sul campo nuovo, vuoto.
Ora la bozza sopravvive al ridisegno (testo, anteprima, cursore se si stava scrivendo adesso); dopo l'Invio si azzera;
tornando a Oggi più tardi il campo ha il testo ma non ruba il focus (su iPad aprirebbe la tastiera da sola)."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CAMPO = '.pagina .rapido-box .rapido'
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time='2026-11-11T09:00:00+01:00')
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("vai('oggi')"); pg.wait_for_selector(CAMPO)
    pg.locator(CAMPO).first.click(); pg.keyboard.type('domani 15-17 Chimica 3.1')
    vecchio = pg.locator(CAMPO).first.element_handle()
    pg.evaluate("vai('oggi')"); pg.wait_for_timeout(200)   # ridisegno, come a fine caricamento del piano
    ok(pg.evaluate("(e) => !e.isConnected", vecchio), 'il ridisegno sostituisce davvero il campo')
    c = pg.locator(CAMPO).first
    ok(c.input_value() == 'domani 15-17 Chimica 3.1', 'dopo il ridisegno il testo c’è ancora (%r)' % c.input_value())
    ok('12 novembre' in pg.locator('.pagina .rapido-anteprima').first.inner_text(), 'anteprima ricalcolata')
    ok(pg.evaluate("document.activeElement && document.activeElement.matches('.rapido')"), 'il cursore resta nel campo (si stava scrivendo)')
    pg.keyboard.press('Enter'); pg.wait_for_timeout(300)
    ok(pg.evaluate("Stato.tutti('evento').some(e => e.titolo === 'Chimica 3.1' && e.inizio === '2026-11-12T15:00')"), 'Invio subito dopo il ridisegno crea l’evento')
    pg.evaluate("vai('oggi')"); pg.wait_for_timeout(200)
    ok(pg.locator(CAMPO).first.input_value() == '', 'dopo l’Invio la bozza è azzerata')
    # bozza vecchia: il testo resta, il focus no
    pg.locator(CAMPO).first.click(); pg.keyboard.type('ven 18:30 cena')
    pg.evaluate("document.activeElement.blur(); vai('agenda')"); pg.clock.run_for(10000); pg.evaluate("vai('oggi')"); pg.wait_for_timeout(200)
    ok(pg.locator(CAMPO).first.input_value() == 'ven 18:30 cena', 'tornando a Oggi la bozza c’è')
    ok(not pg.evaluate("document.activeElement && document.activeElement.matches('.rapido')"), 'ma il campo non prende il focus da solo (niente tastiera improvvisa)')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
