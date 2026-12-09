# U-066 (09/12): un evento che finisce alle 00:00 (domenica 22:00 → lunedì 00:00) compariva anche nel giorno dopo
# nelle viste che partono proprio da quella mezzanotte (Settimana, Mese, Agenda), ma non in Oggi.
# La finestra [da, a) è aperta a destra: un evento finito esattamente a «da» non le appartiene.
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
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800})
    pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("""() => {
      Stato.salva({ id: 'ev-u066', type: 'evento', updatedAt: 0, titolo: 'Festa U066', inizio: '2026-12-13T22:00', fine: '2026-12-14T00:00', tuttoIlGiorno: false, categoriaId: Stato.tutti('categoria')[0]?.id }, true);
      Stato.salva({ id: 'ev-u066s', type: 'evento', updatedAt: 0, titolo: 'Serie U066', inizio: '2026-12-06T22:00', fine: '2026-12-07T00:00', tuttoIlGiorno: false,
        categoriaId: Stato.tutti('categoria')[0]?.id, rrule: { freq: 'W', interval: 1 } }, true);
      Stato.salva({ id: 'ev-u066z', type: 'evento', updatedAt: 0, titolo: 'Zero U066', inizio: '2026-12-14T00:00', fine: '2026-12-14T00:00', tuttoIlGiorno: false, categoriaId: Stato.tutti('categoria')[0]?.id }, true);
    }""")
    titoli = lambda da, a: pg.evaluate("([da, a]) => occorrenzeTra(daYmd(da), daYmd(a)).map(o => o.ev.titolo + '@' + o.chiave).filter(t => t.includes('U066'))", [da, a])
    lun = titoli('2026-12-14', '2026-12-15')
    ok('Festa U066@2026-12-13' not in lun, 'lunedì 14: la festa finita a mezzanotte non c\'è (%r)' % lun)
    ok('Serie U066@2026-12-13' not in lun, 'lunedì 14: nemmeno l\'occorrenza della serie di domenica (%r)' % lun)
    ok('Zero U066@2026-12-14' in lun, 'lunedì 14: l\'evento di durata zero alle 00:00 resta (%r)' % lun)
    dom = titoli('2026-12-13', '2026-12-14')
    ok('Festa U066@2026-12-13' in dom and 'Serie U066@2026-12-13' in dom, 'domenica 13: festa e serie ci sono (%r)' % dom)
    # Settimana del 14 nella griglia: nessuna traccia della festa
    pg.evaluate("() => vai('cal', 'settimana', daYmd('2026-12-14'))")
    pg.wait_for_selector('.gr-testa')
    ok(pg.locator('.griglia, .gr-corpo, main').get_by_text('Festa U066').count() == 0, 'Settimana del 14: la festa non compare')
    pg.evaluate("() => vai('cal', 'settimana', daYmd('2026-12-07'))")
    pg.wait_for_selector('.gr-testa')
    # U-070 (09/12): a 360 px Festa e Serie (22-24, sovrapposte) stanno nel riquadro della domenica; a 1280 px si vedono come blocchi
    piu = pg.locator('.gr-piu').evaluate_all("bs => bs.map(b => b.getAttribute('aria-label'))")
    ok(any(x and x.startswith('2 ') and '22:00' in x for x in piu), 'Settimana del 7 a 360 px: la festa c’è, nel riquadro delle 2 voci delle 22:00 (%s)' % piu)
    pg.set_viewport_size({'width': 1280, 'height': 800}); pg.evaluate("() => vai('cal', 'settimana', daYmd('2026-12-07'))")
    pg.wait_for_selector('.gr-testa')
    ok(pg.get_by_text('Festa U066').count() >= 1, 'Settimana del 7 a 1280 px: la festa compare (domenica)')
    ok(not perr, 'nessun errore di pagina (%r)' % perr[:2])
    b.close()
srv.shutdown()
print('U-066: %d controlli falliti' % len(err) if err else 'TUTTO OK U-066 mezzanotte')
raise SystemExit(1 if err else 0)
