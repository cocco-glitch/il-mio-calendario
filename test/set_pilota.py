"""D5.7 pilota delle Impostazioni: spento = Altro com'era; acceso = in Studio e AI «Tipo di materia» e «Spiegazioni AI» piegati
(si aprono col titolo), in Calendario ogni categoria è una riga che apre un foglio con nome, colore, visibilità ed Elimina
(stessi campi di prima). Nessuna schermata di Altro mostra più di 7 impostazioni; Aspetto e Dati restano com'erano."""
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
VAI = "s => { document.querySelectorAll('.aiuto, .visore, .foglio-sfondo').forEach(x => x.remove()); UI.altroSez = s; vai('altro'); }"
CAMPI = "() => [...document.querySelectorAll('main input:not([type=hidden]), main select, main textarea')].filter(e => { const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && e.checkVisibility(); }).length"
CAT = "n => Stato.tutti('categoria').find(c => c.nome === n)"
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
    pg = ctx.new_page()
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
    pronto = "() => typeof Stato !== 'undefined' && !!document.querySelector('.tabbar')"
    pg.goto(url); pg.wait_for_function(pronto)
    pg.evaluate(VAI, 'studio'); pg.wait_for_timeout(600)
    ok(pg.locator('.set-piega').count() == 0 and pg.locator('main .gruppo-titolo', has_text='Tipo di materia').is_visible(), 'spento: Studio e AI resta com\'era')
    pg.evaluate(VAI, 'calendario'); pg.wait_for_timeout(400)
    ncat = pg.evaluate("Stato.tutti('categoria').length")
    ok(pg.locator('.cat-riga').count() == ncat and pg.locator('.cat-voce').count() == 0, 'spento: categorie con i campi in vista (%d)' % ncat)

    pg.evaluate("localStorage.setItem('imc-quiz-preferenze', JSON.stringify({ pilota: true }))")
    pg.goto(url); pg.wait_for_function(pronto); pg.wait_for_timeout(300)
    pg.evaluate(VAI, 'studio'); pg.wait_for_selector('.set-piega'); pg.wait_for_timeout(200)
    piegati = [s.split('\n')[0].strip() for s in pg.locator('.set-piega > summary').all_inner_texts()]
    ok(piegati == ['Tipo di materia', 'Spiegazioni AI'] and not any(pg.locator('.set-piega').evaluate_all('l => l.map(d => d.open)')), 'Studio e AI: il raro è piegato (%s)' % piegati)
    n = pg.evaluate(CAMPI)
    ok(n <= 7, 'Studio e AI: al massimo 7 impostazioni in vista (%d)' % n)
    ok('nessuna chiave' in pg.locator('.set-piega', has_text='Spiegazioni AI').locator(':scope > summary').inner_text(), 'il titolo dice se la chiave AI c\'è')
    d = pg.locator('.set-piega', has_text='Tipo di materia'); d.locator(':scope > summary').click(); pg.wait_for_timeout(150)
    ok(d.locator('select').count() >= 1 and d.locator('select').first.is_visible(), 'toccare il titolo mostra i tipi di materia (%d)' % d.locator('select').count())
    pg.locator('.set-piega', has_text='Spiegazioni AI').locator(':scope > summary').click(); pg.wait_for_timeout(150)
    ok(pg.locator('main input[placeholder^="gsk_"]').is_visible(), 'aperto «Spiegazioni AI» c\'è il campo della chiave')
    pg.evaluate(VAI, 'studio'); pg.wait_for_selector('.set-piega'); pg.wait_for_timeout(150)
    ok(pg.locator('.set-piega', has_text='Tipo di materia').evaluate('d => d.open'), 'il riquadro aperto resta aperto ai ridisegni')

    pg.evaluate(VAI, 'calendario'); pg.wait_for_selector('.cat-voce'); pg.wait_for_timeout(200)
    ok(pg.locator('.cat-voce').count() == ncat and pg.locator('main .cat-riga').count() == 0, 'Calendario: una riga per categoria (%d)' % ncat)
    n = pg.evaluate(CAMPI)
    ok(n <= 7, 'Calendario: al massimo 7 impostazioni in vista (%d)' % n)
    nome = pg.locator('.cat-voce .voce-titolo').first.inner_text()
    pg.locator('.cat-voce').first.click(); pg.wait_for_selector('.foglio')
    campo = pg.locator('.foglio input[type=text]')
    ok(campo.input_value() == nome and pg.locator('.foglio input[type=color]').count() == 1 and pg.locator('.foglio .interruttore').count() == 1, 'il foglio ha nome, colore e visibilità della categoria')
    campo.fill('Prova D57'); campo.dispatch_event('change')
    pg.locator('.foglio .interruttore').click(); pg.wait_for_timeout(100)
    pg.locator('.foglio .btn-testo', has_text='Chiudi').click(); pg.wait_for_timeout(400)   # U-150 (R2): i campi si salvano da soli → «Chiudi», non «Annulla»
    c = pg.evaluate(CAT, 'Prova D57')
    ok(c and c['visibile'] is False, 'nome e visibilità si salvano come prima')
    v = pg.locator('.cat-voce', has_text='Prova D57')
    ok(v.count() == 1 and 'nascosta' in v.inner_text(), 'la riga mostra il nome nuovo e «nascosta»')
    v.click(); pg.wait_for_selector('.foglio'); pg.locator('.foglio .btn.pericolo').click()
    pg.wait_for_selector('dialog.dialogo-sfondo[open]'); pg.locator('dialog.dialogo-sfondo[open] button', has_text='Elimina').click(); pg.wait_for_timeout(400)
    ok(not pg.evaluate(CAT, 'Prova D57') and pg.locator('.cat-voce').count() == ncat - 1, 'Elimina dal foglio toglie la categoria (dopo la conferma)')
    nuova = pg.locator('main input[placeholder="+ Nuova categoria"]'); nuova.fill('Nuova D57'); nuova.press('Enter'); pg.wait_for_timeout(400)
    ok(pg.locator('.cat-voce', has_text='Nuova D57').count() == 1, '«+ Nuova categoria» funziona come prima')
    sw = "(() => { const e = document.querySelector('main'); return e.scrollWidth > e.clientWidth + 1; })()"
    ok(not pg.evaluate(sw), 'a 360 px la pagina non scorre di lato')
    for s in ('aspetto', 'dati', None):
        pg.evaluate(VAI, s); pg.wait_for_timeout(300)
    ok(pg.locator('.set-pilota, .set-piega').count() == 0, 'Aspetto, Dati e la pagina di Altro restano com\'erano')
    pg.evaluate("() => { window.__aiutiAuto = true; const i = imp(); i.aiutiVisti = []; }")
    pg.evaluate(VAI, 'studio'); pg.wait_for_selector('.aiuto', timeout=5000)
    ok(pg.locator('.aiuto').get_attribute('data-aiuto') == 'setpiega', 'al primo uso un fumetto spiega i riquadri piegati')
    pg.evaluate(VAI, 'calendario'); pg.wait_for_selector('.aiuto', timeout=5000)
    ok(pg.locator('.aiuto').get_attribute('data-aiuto') == 'setcat', 'al primo uso un fumetto spiega le righe delle categorie')
    ok(not errors, 'nessun errore di pagina: %s' % (errors or 'nessuno'))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
