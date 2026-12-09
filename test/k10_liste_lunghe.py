# K-10 (09/12): liste troncate. Errori: «Mostra altre» si fermava a 60 (dalla 61ª domanda in poi irraggiungibili);
# mazzo: le carte oltre la 200ª erano solo «… e altre N». Ora entrambe hanno «Mostra altre» a pagine fino in fondo.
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
      for (let i = 0; i < 130; i++) Stato.salva({ id: 'dom-k10-' + i, type: 'domanda', updatedAt: 0, schedaId: 'sim:k10', titolo: 'Prova K10',
        q: 'Domanda K10 numero ' + i, giusta: 'R' + i, volte: 1, giuste: 0, ultima: '2026-12-0' + (1 + i % 9), esito: 'sbagliata' }, true);
      const m = Carte.nuovoMazzo('Mazzo K10');
      for (let i = 0; i < 450; i++) Stato.salva({ id: 'car-k10-' + i, type: 'carta', updatedAt: 0, mazzo: m.id, f: 'Fronte K10 ' + i, r: 'Retro ' + i, tipo: 'base' }, true);
      window.__mz = m.id;
    }""")
    # --- Errori ---
    pg.evaluate("() => { UI.studioVista = 'errori'; UI.domFiltro = 'aperte'; vai('studio'); }")
    voci = pg.locator('.dom-voce', has_text='Domanda K10')
    voci.first.wait_for()
    ok(voci.count() == 20, 'Errori: primo disegno con 20 domande (%d)' % voci.count())
    for _ in range(10):
        altre = pg.locator('button', has_text='Mostra altre')
        if not altre.count(): break
        altre.first.click()
    ok(voci.count() == 130, 'Errori: con «Mostra altre» si arriva a tutte le 130 (%d)' % voci.count())
    ok(pg.locator('.dom-q', has_text='Domanda K10 numero 129').count() + pg.locator('.dom-q', has_text='Domanda K10 numero 0').count() == 2, 'Errori: prima e ultima raggiungibili')
    # --- Mazzo ---
    pg.evaluate("() => { UI.studioVista = 'carte'; UI.mazzoAperto = window.__mz; vai('studio'); }")
    carte = pg.locator('button.voce-lista', has_text='Fronte K10')
    carte.first.wait_for()
    ok(carte.count() == 200, 'mazzo: primo disegno con 200 carte (%d)' % carte.count())
    for _ in range(10):
        altre = pg.locator('button', has_text='Mostra altre')
        if not altre.count(): break
        altre.first.click()
    ok(carte.count() == 450, 'mazzo: con «Mostra altre» si arriva a tutte le 450 (%d)' % carte.count())
    ok(pg.get_by_text('… e altre', exact=False).count() == 0, 'mazzo: niente più «… e altre N» muto')
    ok(not perr, 'nessun errore di pagina (%r)' % perr[:2])
    b.close()
srv.shutdown()
print('K-10: %d controlli falliti' % len(err) if err else 'TUTTO OK K-10 liste lunghe')
raise SystemExit(1 if err else 0)
