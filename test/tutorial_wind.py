"""Tour e Wind su telefono, senza dati o servizi esterni."""
import time
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, wind as apri_wind, fermo

server, base = servi()
url = ruolo_url(base + 'index.html', 'ospite')
with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={'width': 360, 'height': 740}, has_touch=True, is_mobile=True)
    chiudi_rete(ctx)
    ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>false})")
    ctx.add_init_script("addEventListener('pointermove', e => { window.__ultimoMove = e.timeStamp; }, true)")
    page = ctx.new_page()
    page.set_default_timeout(6000)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url)
    tour = page.locator('dialog.tour[open]')
    tour.wait_for()
    assert page.locator('.aiuto').count() == 0
    assert tour.locator('.tour-punti button').count() == 5
    session = ctx.new_cdp_session(page)

    def gesture(x, y, end_x, end_y, posa=False):
        t = time.time() - 1
        for i in range(9):
            pt = {'x': x + (end_x - x) * i / 8, 'y': y + (end_y - y) * i / 8}
            session.send('Input.dispatchTouchEvent', {'type': 'touchMove' if i else 'touchStart', 'touchPoints': [pt], 'timestamp': t+i*.03})
        # 19/12 (instabile in CI: Wind a 36,142 invece di 56,179): Rimbalzo misura la velocità con l'ora vera dei
        # pointer event (ultimi 95 ms), non con il timestamp CDP. Senza una pausa vera il dito si alzava in pochi ms
        # dall'ultimo movimento e la posa diventava un lancio. «Posa» = si alza il dito solo quando l'ultimo pointermove
        # è più vecchio di 120 ms, la stessa finestra con cui Rimbalzo decide (oltre 95 ms: nessun lancio).
        if posa: page.wait_for_function("() => performance.now() - (window.__ultimoMove || 0) > 120")
        session.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': [], 'timestamp': t+(.42 if posa else .25)})

    gesture(300, 240, 40, 260)
    tour.locator('[data-passo="1"]').wait_for()
    gesture(50, 250, 290, 240)
    tour.locator('[data-passo="0"]').wait_for()
    page.keyboard.press('ArrowRight')
    tour.locator('[data-passo="1"]').wait_for()
    tour.get_by_text('Salta').tap()
    tour.wait_for(state='detached')
    page.wait_for_function("() => localStorage.getItem('imc-onboarding-saltato') === '1'")
    page.reload()
    page.wait_for_function("() => typeof Mascotte !== 'undefined' && Mascotte.accesa")
    assert page.evaluate("!Dominio.serveBenvenuto()")
    assert not tour.count()
    page.locator('.aiuti-btn').tap()
    page.locator('.aiuto').get_by_text('Tutorial').tap()
    tour.get_by_label('Vai a Wind').tap()
    tour.get_by_text('Fine', exact=True).tap()
    assert not page.locator('.foglio-sfondo').count()
    # 18/12 (Fase 1): finito il tour Wind non vola sulla pagina; trascinamento e volo si provano nel visore (lettore, quiz, lezione)
    assert not page.locator('body > .masc-tasto').count()
    wind = apri_wind(page)
    page.wait_for_function("() => typeof Vento !== 'undefined'")
    box = wind.bounding_box()
    gesture(box['x'] + 26, box['y'] + 26, 82, 205, posa=True)
    page.wait_for_function("() => localStorage.getItem('imc-wind-lettore') !== null")
    box = wind.bounding_box()
    assert abs(box['x'] - 56) < 2 and abs(box['y'] - 179) < 2, box
    assert not page.locator('.masc-chat,.lungo-menu').count()
    assert wind.locator('img').evaluate('e=>e.naturalWidth>0')
    page.reload()
    wind = apri_wind(page)
    page.wait_for_function("() => typeof Vento !== 'undefined'")
    assert abs(wind.bounding_box()['x'] - box['x']) < 2
    page.touchscreen.tap(82, 205)
    page.touchscreen.tap(82, 205)
    page.wait_for_function("() => document.querySelector('.masc-tasto').getAnimations().some(a => !(a instanceof CSSAnimation) && a.effect.getTiming().duration > 0)")   # il volo (animate() di vento.js), senza la durata fissa
    page.wait_for_function("x => Math.abs(document.querySelector('.masc-tasto').getBoundingClientRect().x - x) > 60", arg=box['x'])
    assert not page.locator('.masc-chat').count()
    assert abs(wind.bounding_box()['x'] - box['x']) > 40
    page.wait_for_function(fermo('.masc-tasto'))
    assert abs(wind.bounding_box()['x'] - box['x']) < 2
    wind.tap()
    page.locator('.masc-chat').wait_for()
    for n in ('1', '2', '0'):
        page.locator('.masc-saluto').tap()
        assert page.locator('.masc-saluto').get_attribute('data-gioco') == n
    assert not errors, errors
    ctx.close()
    ctx = browser.new_context(viewport={'width': 320, 'height': 568}, reduced_motion='reduce', color_scheme='dark')
    chiudi_rete(ctx)
    ctx.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>false})")
    page = ctx.new_page()
    page.goto(url)
    tour = page.locator('dialog.tour[open]')
    tour.wait_for()
    for i in range(5):
        assert tour.evaluate('d => d.scrollWidth <= d.clientWidth && d.querySelector(".tour-centro").getAnimations({subtree:true}).every(a => a.playState !== "running")')   # asserzione: niente in corso, infinite comprese; le «both» finite restano e vanno bene
        tour.locator('.tour-piede .btn').click()
    page.get_by_text('Domanda 1 di 3').wait_for()
    browser.close()
server.shutdown()
print('TUTTO OK — tour, salto, riapertura, trascinamento, volo, chat, configurazione e movimento ridotto')
