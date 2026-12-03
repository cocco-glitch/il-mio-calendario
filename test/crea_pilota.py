"""D5.5 pilota di Crea, Centro e Strumenti avanzati: spento = Studio com'era (6 azioni nella barra che scorre);
acceso = 4 sezioni senza scorrere, «⋯» accanto, «Crea» nella testata; Centro e «Genera quiz in app» con al massimo
7 impostazioni in vista e il resto piegato in «Altre opzioni» / «Quantità», senza perdere campi."""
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
PULISCI = "() => document.querySelectorAll('.visore, .foglio-sfondo, .aiuto, .tendina-menu').forEach(x => x.remove())"
STUDIO = "() => { UI.studioVista = 'schede'; UI.studioSub = null; vai('studio'); }"
IMP = """() => { const v = [...document.querySelectorAll('.foglio-sfondo, .visore')].pop();
  const vis = e => { const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && e.checkVisibility(); };
  return [...v.querySelectorAll('input:not([type=hidden]), select, textarea, [role=switch]')].filter(vis).length; }"""
TUTTE = """() => [...document.querySelectorAll('.foglio-sfondo, .visore')].pop().querySelectorAll('input:not([type=hidden]), select, textarea, [role=switch]').length"""
SCORRE = "s => { const e = document.querySelector(s); return !!e && e.scrollWidth > e.clientWidth + 1; }"
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    pg = ctx.new_page()
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
    pronto = "() => typeof Stato !== 'undefined' && !!document.querySelector('main')"
    pg.goto(url); pg.wait_for_function(pronto)
    pg.evaluate(STUDIO); pg.wait_for_timeout(400); pg.evaluate(PULISCI)
    ok(pg.locator('.segmenti .crea-btn').count() == 1 and pg.locator('.st-riga').count() == 0, 'senza interruttore «Crea» resta nella barra di Studio, com\'era')
    # centro e coda spenti: tutti i campi in vista, come prima
    pg.evaluate("() => conStrumentiQuiz(() => CentroUI.apri())"); pg.wait_for_selector('.foglio-sfondo, .visore'); pg.wait_for_timeout(600)
    spento_centro = pg.evaluate(TUTTE)
    ok(pg.locator('.centro-altre').count() == 0, 'Centro spento: nessuna sezione piegata')
    pg.evaluate(PULISCI)
    pg.evaluate("() => conStrumentiQuiz(() => CodaQuizUI.apri())"); pg.wait_for_selector('.foglio-sfondo, .visore'); pg.wait_for_timeout(600)
    spento_coda = pg.evaluate(TUTTE)
    ok(pg.locator('.cq-quantita').count() == 0, 'Coda spenta: quantità in vista come prima')
    pg.evaluate(PULISCI)

    pg.evaluate("localStorage.setItem('imc-quiz-preferenze', JSON.stringify({ pilota: true }))")
    for w in (360, 1280):
        pg.set_viewport_size({'width': w, 'height': 800})
        pg.goto(url); pg.wait_for_function(pronto); pg.wait_for_timeout(300)
        pg.evaluate(STUDIO); pg.wait_for_timeout(500); pg.evaluate(PULISCI)
        sez = [t.strip() for t in pg.locator('.st-riga > .segmenti > button').all_inner_texts()]
        ok(len(sez) == 4 and not pg.evaluate(SCORRE, '.st-riga > .segmenti'), '%d px: 4 sezioni senza scorrere (%s)' % (w, sez))
        m = pg.locator('.st-riga > .tendina-btn').bounding_box()
        ok(m is not None and m['x'] + m['width'] <= w, '%d px: «⋯» accanto alle sezioni e in vista' % w)
        c = pg.locator('.testata .crea-btn').bounding_box()
        ok(c is not None and c['x'] + c['width'] <= w and pg.locator('.segmenti .crea-btn').count() == 0, '%d px: «Crea» nella testata e in vista' % w)
    pg.set_viewport_size({'width': 360, 'height': 800}); pg.wait_for_timeout(200)
    pg.locator('.st-riga > .tendina-btn').click(); pg.wait_for_selector('.tendina-menu')
    voci = [v.strip() for v in pg.locator('.tendina-menu button').all_inner_texts()]
    ok(len(voci) >= 2, 'il menu «⋯» ha le voci di prima (%s)' % voci)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
    pg.locator('.testata .crea-btn').click(); pg.wait_for_selector('.foglio-sfondo, .visore'); pg.wait_for_timeout(400)
    ok(pg.locator('.foglio-sfondo, .visore').count() >= 1, '«Crea» dalla testata apre la scelta')
    pg.evaluate(PULISCI)
    # Centro acceso: ≤ 7 impostazioni in vista, stessi campi in tutto
    pg.evaluate("() => conStrumentiQuiz(() => CentroUI.apri())"); pg.wait_for_selector('.centro-altre'); pg.wait_for_timeout(600)
    v, t = pg.evaluate(IMP), pg.evaluate(TUTTE)
    ok(v <= 7 and t == spento_centro, 'Centro: %d impostazioni in vista, %d in tutto come prima (%d)' % (v, t, spento_centro))
    pg.locator('.centro-altre > summary').click(); pg.wait_for_timeout(200)
    ok(pg.evaluate(IMP) > v, '«Altre opzioni» del Centro si apre e mostra il resto')
    pg.evaluate(PULISCI)
    # Coda acceso
    pg.evaluate("() => conStrumentiQuiz(() => CodaQuizUI.apri())"); pg.wait_for_selector('.cq-quantita'); pg.wait_for_timeout(600)
    v, t = pg.evaluate(IMP), pg.evaluate(TUTTE)
    ok(v <= 7 and t == spento_coda, 'Genera quiz: %d impostazioni in vista, %d in tutto come prima (%d)' % (v, t, spento_coda))
    ok('Quantità' in pg.locator('.cq-quantita > summary').inner_text(), 'la riga piegata riassume la quantità scelta')
    pg.locator('.cq-quantita > summary').click(); pg.wait_for_timeout(200)
    ok(pg.evaluate(IMP) > v, 'aprire «Quantità» mostra le 3 scelte')
    pg.evaluate(PULISCI)
    # tutorial
    pg.evaluate(STUDIO); pg.wait_for_timeout(400); pg.evaluate(PULISCI)
    pg.locator('.aiuti-btn').click(); pg.wait_for_selector('.aiuto')
    vist = []
    for _ in range(8):
        vist.append(pg.locator('.aiuto').get_attribute('data-aiuto')); bt = pg.locator('.aiuto .btn')
        if bt.inner_text() == 'Ho capito': bt.click(); break
        bt.click(); pg.wait_for_selector('.aiuto')
    ok({'crea', 'studioaltro'} <= set(vist), '«?» in Studio spiega «Crea» e il menu «⋯» (%s)' % vist)
    ok(not errors, 'nessun errore di pagina: %s' % (errors or 'nessuno'))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
