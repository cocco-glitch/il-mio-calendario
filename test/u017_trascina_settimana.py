# U-017 (09/12): in Settimana, trascinare col dito un evento di qualche giorno (tocco prolungato, poi di lato)
# spostava l'evento E cambiava settimana: il gesto di scorrimento del calendario leggeva lo stesso tocco.
# Tocchi veri via CDP (touch + pointer), orologio controllato al posto di attese fisse.
import os, http.server
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
QUI = os.path.dirname(os.path.abspath(__file__))
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(os.path.join(QUI, '..', 'dist'))
srv.RequestHandlerClass.log_message = lambda *a: None
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []; perr = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 800}, has_touch=True, is_mobile=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.clock.install(time='2026-12-09T08:00:00')
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("""() => {
      Stato.salva({ id: 'ev-u017', type: 'evento', updatedAt: 0, titolo: 'Lezione U017', inizio: '2026-12-09T10:00', fine: '2026-12-09T11:00', tuttoIlGiorno: false, categoriaId: Stato.tutti('categoria')[0]?.id }, true);
      vai('cal', 'settimana', daYmd('2026-12-09'));
    }""")
    ev = pg.locator('.gr-ev', has_text='Lezione U017')
    for _ in range(3):   # un ridisegno appena dopo vai() può staccare il nodo (CI 48222663191): si riprende il locator
        try: ev.wait_for(); ev.scroll_into_view_if_needed(); bb = ev.bounding_box(); break
        except Exception: bb = None
    x = bb['x'] + bb['width'] / 2; y = bb['y'] + bb['height'] / 2
    cdp = ctx.new_cdp_session(pg)
    tocco = lambda tipo, px, py: cdp.send('Input.dispatchTouchEvent', {'type': tipo, 'touchPoints': [{'x': px, 'y': py}] if tipo != 'touchEnd' else []})
    settimana = lambda: pg.evaluate('ymd(lunedi(UI.data))')
    prima = settimana()
    tocco('touchStart', x, y)
    pg.clock.run_for(400)   # tocco prolungato: dopo 300 ms parte il trascinamento
    for k in range(1, 11): tocco('touchMove', x + 10 * k, y + 1)   # 100 px a destra: 2 giorni circa
    tocco('touchEnd', x + 100, y + 1)
    pg.clock.run_for(100)
    nuovo = pg.evaluate("Stato.prendi('ev-u017').inizio")
    ok(nuovo != '2026-12-09T10:00' and nuovo[:10] > '2026-12-09', 'l\'evento si è spostato in avanti (%s)' % nuovo)
    ok(settimana() == prima, 'la settimana resta la stessa (%s, prima %s)' % (settimana(), prima))
    # lo scorrimento normale (senza tocco prolungato) cambia ancora settimana
    pg.evaluate("() => vai('cal', 'settimana', daYmd('2026-12-09'))")
    vuoto = pg.locator('.gr-testa').bounding_box()
    sx, sy = vuoto['x'] + 300, vuoto['y'] + 10
    tocco('touchStart', sx, sy)
    for k in range(1, 11): tocco('touchMove', sx - 15 * k, sy)
    tocco('touchEnd', sx - 150, sy)
    ok(settimana() != prima, 'uno scorrimento normale cambia ancora settimana (%s)' % settimana())
    ok(not perr, 'nessun errore di pagina (%r)' % perr[:2])
    b.close()
srv.shutdown()
print('U-017: %d controlli falliti' % len(err) if err else 'TUTTO OK U-017 trascina e settimana')
raise SystemExit(1 if err else 0)
