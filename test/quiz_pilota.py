"""D3 pilota del quiz: interruttore in Lettura, serie sicura, «+N giorni», etichetta di memoria, fonti aperte sull'errore, traguardi. Solo UI."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    pg = ctx.new_page()
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1])
    pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1')")
    pg.evaluate('''async () => {
      const t=trovaScheda('C-3.1.1-1');
      const q=(id,testo)=>({id,sk:t.s.id,t:'mcq',lv:'B',q:testo,o:['Giusta','Sbagliata uno','Sbagliata due','Sbagliata tre'],e:'Spiegazione di prova.',cit:['Libro p. 12']});
      await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>[q('pil-1','Prima domanda?'),q('pil-2','Seconda domanda?'),q('pil-3','Terza domanda?')],{occh:'Quiz',titolo:'Pilota'});
    }''')
    pg.wait_for_selector('.qz-opz-b')
    assert pg.locator('.qz-memoria, .qz-pilota').count() == 0, 'senza interruttore il quiz resta com\'era'
    if 'neuro' not in pg.inner_text('[data-az="modo"]').lower():
        pg.click('[data-az="modo"]')
    pg.wait_for_selector('.qz-cert')
    # Interruttore in Lettura (menu «Strumenti»)
    pg.get_by_role('button', name='Strumenti', exact=True).click()
    pg.get_by_role('button', name='Lettura', exact=True).click()
    pg.get_by_label('Nuovo aspetto (prova)').check()
    pg.get_by_role('button', name='Chiudi pannello').click()
    pg.click('.qz-cert [data-cert="3"]')
    pg.wait_for_selector('.qz-carta.qz-pilota .qz-memoria')
    assert pg.inner_text('.qz-memoria') == 'Nuova'
    assert pg.locator('.qz-stat .pillola-serie').count() == 1, 'serie sicura nella HUD'
    assert pg.locator('.qz-pilota .qz-cert .chips').evaluate('e => getComputedStyle(e).display') == 'grid', 'certezza integrata a 3 colonne'
    # Giusta e sicura: «+N giorni», nessun punto né XP aggiunto
    pg.locator('.qz-opz-b', has_text='Giusta').click()
    pg.wait_for_selector('.qz-premio')
    premio = pg.inner_text('.qz-premio')
    assert '+' in premio and 'giorn' in premio and 'XP' not in premio, premio
    # Sbagliata: niente premio, spiegazione dalle fonti già aperta
    pg.click('[data-az="avanti"]')
    pg.click('.qz-cert [data-cert="3"]')
    pg.locator('.qz-opz-b', has_text='Sbagliata uno').click()
    pg.wait_for_selector('[data-az="fonti"].on')
    assert pg.locator('.qz-premio').count() == 0
    assert pg.locator('.qz-opz-b.ko').evaluate('e => getComputedStyle(e).animationName') == 'none', 'errore sobrio, senza scosse'
    pg.click('[data-az="avanti"]')
    pg.click('.qz-cert [data-cert="3"]')
    pg.locator('.qz-opz-b', has_text='Giusta').click()
    pg.wait_for_selector('.qz-premio')
    pg.click('[data-az="avanti"]')
    pg.wait_for_selector('.qz-traguardi')
    tr = pg.inner_text('.qz-traguardi')
    assert 'Serie sicura migliore' in tr and 'Padronanze' in tr, tr
    assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), 'nessuno scorrimento orizzontale a 360 px'
    assert pg.locator('.qz-traguardo').evaluate_all('els => els.every(e => e.scrollWidth <= e.clientWidth + 1)'), 'traguardi senza testo tagliato'
    assert pg.evaluate("JSON.parse(localStorage.getItem('imc-quiz-preferenze')).pilota") is True, 'preferenza solo del dispositivo'
    assert not errors, errors
    b.close()
print('TUTTO OK')
