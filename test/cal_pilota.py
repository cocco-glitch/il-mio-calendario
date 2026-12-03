"""D5.2 pilota di Piani e Calendario: spento = com'era; acceso = Studia/Quiz/Sposta nel menu ⋯ di ogni step (stesse azioni),
conto «fatti/totali» per giorno, suono quando si spunta, griglia del calendario che entra dal lato verso cui si va."""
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
PIANO = """() => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove());
  const d = g => ymd(piuGiorni(oggi(), g));
  const piano = { tipo: 'piano', id: 'cl-prova', titolo: 'Piano pilota', aggiornato: '', giorniTeoria: 2, giorni: [
    { data: d(0), n: 1, voci: [{ k: 'X91.1', t: 'Primo argomento' }, { k: 'X91.2', t: 'Secondo argomento' }] },
    { data: d(1), n: 2, voci: [{ k: 'X91.3', t: 'Terzo argomento' }, { k: 'RIPOSO', t: 'Riposo', speciale: true }] }] };
  Stato.salva({ id: 'pk-cl-prova', type: 'pacchetto', contenuto: piano, updatedAt: 0 }, true);
  window.__suoni = []; if (!window.__s) { window.__s = Tocco.suono; Tocco.suono = c => { window.__suoni.push(c); }; }
  UI.studioVista = 'piano'; UI.studioPiano = 'cl-prova'; UI.studioSub = null; vai('studio'); }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    pg = ctx.new_page()
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
    pg.goto(url); pg.wait_for_function("() => typeof Studio !== 'undefined' && !!document.querySelector('main')")
    pg.evaluate(PIANO); pg.wait_for_selector('.agenda .voce-lista.task'); pg.wait_for_timeout(300)
    vis = lambda: pg.evaluate("[...document.querySelectorAll('.agenda .voce-lista.task > .btn-testo')].filter(b => b.offsetParent).length")
    ok(pg.locator('.cl-azioni, .cl-conto').count() == 0 and vis() == 6, 'senza interruttore il Piano resta com\'era (%d pulsanti di testo)' % vis())
    pg.evaluate("vai('cal', 'mese', oggi())"); pg.wait_for_timeout(200)
    ok(pg.locator('.cl-pilota').count() == 0, 'senza interruttore il Calendario resta com\'era')
    pg.evaluate("localStorage.setItem('imc-quiz-preferenze', JSON.stringify({ pilota: true }))")
    pg.goto(url); pg.wait_for_function("() => typeof OggiPilota !== 'undefined'")
    pg.evaluate(PIANO); pg.wait_for_selector('.cl-piano .cl-azioni')
    ok(vis() == 0 and pg.locator('.cl-azioni').count() == 3, 'i 3 step hanno il menu ⋯ e nessun pulsante di testo in vista')
    ok(pg.evaluate("Math.min(...[...document.querySelectorAll('.cl-piano .voce-titolo')].map(t => t.getBoundingClientRect().width))") > 120, 'a 360 px il titolo dello step ha spazio')
    pg.locator('.cl-azioni').first.click(); pg.wait_for_timeout(150)
    voci = pg.locator('.tendina-menu button').all_inner_texts()
    ok(voci == ['Quiz', 'Sposta'], 'il menu ha le stesse azioni della riga (%s)' % voci)
    pg.locator('.tendina-menu button', has_text='Sposta').click(); pg.wait_for_timeout(200)
    ok('Sposta' in pg.locator('.foglio-sfondo').inner_text(), '«Sposta» dal menu apre lo stesso foglio')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(150)
    conti = lambda: pg.locator('.cl-conto').all_inner_texts()
    ok(conti() == ['0/2', '0/1'], 'conto per giorno, lo speciale non conta (%s)' % conti())
    pg.locator('.cl-piano .spunta').first.click(); pg.wait_for_timeout(300)
    ok(conti()[0] == '1/2' and pg.evaluate("window.__suoni.filter(c => c === 'giusta').length") == 1, 'spuntare uno step aggiorna il conto e suona (%s)' % conti())
    pg.locator('.cl-piano .agenda-giorno').first.locator('.spunta:not(.on)').click(); pg.wait_for_timeout(300)
    ok(conti()[0] == '✓ fatto' and pg.locator('.cl-conto.ok').count() == 1, 'giorno completo: «✓ fatto»')
    pg.locator('.cl-piano .spunta.on').first.click(); pg.wait_for_timeout(300)
    ok(pg.evaluate("window.__suoni.filter(c => c === 'giusta').length") == 2, 'togliere la spunta non suona')
    pg.evaluate("vai('cal', 'mese', oggi())"); pg.wait_for_selector('.pagina.cal.cl-pilota')
    corpo = "document.querySelector('.pagina.cal').lastElementChild.className"
    ok('cl-da' not in pg.evaluate(corpo), 'al primo arrivo nessuna entrata laterale')
    pg.locator('button[aria-label="Successivo"]').click(); pg.wait_for_timeout(80)
    ok('cl-da-dx' in pg.evaluate(corpo), 'periodo successivo: entra da destra')
    pg.locator('button[aria-label="Precedente"]').click(); pg.wait_for_timeout(80)
    ok('cl-da-sx' in pg.evaluate(corpo), 'periodo precedente: entra da sinistra')
    pg.locator('.cal-barra .segmenti button', has_text='Agenda').click(); pg.wait_for_timeout(80)
    ok('cl-da' not in pg.evaluate(corpo), 'cambiare vista non fa scorrere')
    # D5.8 (U1/U2): fascia «giorno» della settimana: voci alte 24 px, al massimo 2 + «+N» che apre il giorno
    pg.evaluate("() => { const g = ymd(oggi()); for (const k of [1, 2, 3, 4]) Stato.salva({ id: 'ev-tg' + k, type: 'evento', updatedAt: 0, titolo: 'Tutto il giorno ' + k, inizio: g + 'T00:00', fine: g + 'T23:59', tuttoIlGiorno: true }, true); vai('cal', 'settimana', oggi()); }")
    pg.wait_for_selector('.cl-piu')
    alte = pg.evaluate("[...document.querySelectorAll('.gr-fascia-col .mese-chip')].filter(e => e.checkVisibility()).map(e => Math.round(e.getBoundingClientRect().height))")
    ok(min(alte) >= 24, 'settimana: voci della fascia «giorno» alte almeno 24 px (%s)' % sorted(set(alte)))
    piu = pg.locator('.cl-piu').first
    ok(piu.inner_text().startswith('+') and pg.evaluate("Math.max(...[...document.querySelectorAll('.gr-fascia-col')].map(c => [...c.children].filter(e => e.checkVisibility()).length))") <= 3, 'settimana: al massimo 2 voci per giorno + «%s»' % piu.inner_text())
    piu.click(); pg.wait_for_timeout(300)
    ok(pg.evaluate("UI.vista") == 'giorno' and pg.locator('.cl-piu').count() == 0 and pg.evaluate("[...document.querySelectorAll('.gr-fascia-col .mese-chip')].filter(e => e.checkVisibility()).length") >= 4, '«+N» apre il giorno con tutte le voci')
    ok(not errors, 'nessun errore di pagina: %s' % (errors or 'nessuno'))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
