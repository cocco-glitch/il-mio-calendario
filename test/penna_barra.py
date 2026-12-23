"""Penna F (09/12): testata compatta in «A mano» e barra della penna su una riga.
Prima, a 360 × 780: 21 pulsanti in una barra che scorreva in orizzontale (⭐ regola menu), foglio a 300 px dall'alto (61% dello schermo).
Ora: titolo e Testo/A mano sulla stessa riga, step e contatore nel ⋯ dell'appunto; barra = ▴ · 5 strumenti · cerchio dei colori ·
annulla/ripeti · ⋯ (tutto schermo, sfondo, righello, pagine, lettura AI); lo strumento attivo toccato di nuovo apre le sue opzioni;
▴ lascia lo strumento attivo con annulla e ripeti; lo zoom si legge sul foglio. Criterio: foglio ≥ 65% dello schermo, nessun taglio."""
from playwright.sync_api import sync_playwright
from comune import servi

srv, base = servi()
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)
FRAME = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))"
def menu(pg):
    pg.locator('.mano-barra > .tendina-btn').click(); pg.wait_for_selector('.tendina-menu button')
VISIBILI = "() => [...document.querySelectorAll('.mano-barra button, .mano-barra label')].filter(e => e.getBoundingClientRect().width > 0)"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, has_touch=True, is_mobile=True, service_workers='block')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_function("() => typeof Appunti !== 'undefined' && !!document.querySelector('main')"); pg.evaluate('() => disegnoMano()')
    pg.evaluate("() => Stato.salva({ id: 'ap-f', type: 'appunto', updatedAt: 0, titolo: 'Lezione di fisiologia', testo: '', creato: '2026-12-09', mano: { t: [codTratto('#1f2a44', 3, 'p', [[100, 100, .5], [300, 120, .5]])], h: 1414, sf: 'righe' } })")
    pg.evaluate("() => apriAppunto(Stato.prendi('ap-f'))"); pg.wait_for_selector('.mano-vivo'); pg.evaluate(FRAME)

    # testata e foglio
    r = pg.evaluate("""() => { const q = s => document.querySelector(s).getBoundingClientRect(); const f = q('.mano-foglio');
      return { vis: Math.min(f.bottom, innerHeight) - f.top, tit: q('.appunto-titolo').top, modo: q('.appunto-modo').top, step: q('.appunto-collega').height, stato: q('.appunto-stato').height }; }""")
    ok(r['vis'] >= 0.65 * 780, 'foglio visibile senza scorrere: %d px (≥ 65%% di 780 = 507)' % r['vis'])
    ok(abs(r['tit'] - r['modo']) < 12, 'titolo e Testo/A mano sulla stessa riga')
    ok(r['step'] == 0 and r['stato'] == 0, 'step e contatore fuori dalla testata in «A mano»')
    pg.locator('.visore-testa .tendina-btn').first.click(); pg.wait_for_selector('.tendina-menu button')
    pg.locator('.tendina-menu button', has_text='Step e carte').click(); pg.evaluate(FRAME)
    ok(pg.evaluate("document.querySelector('.appunto-collega').getBoundingClientRect().height > 0"), '⋯ dell’appunto → «Step e carte» li mostra')

    # barra su una riga
    ok(pg.evaluate("(b => b.scrollWidth <= b.clientWidth + 1)(document.querySelector('.mano-barra'))"), 'a 360 px la barra della penna non scorre')
    taglio = pg.evaluate("() => { const br = document.querySelector('.mano-barra').getBoundingClientRect(); return [...document.querySelectorAll('.mano-barra button')].filter(e => { const x = e.getBoundingClientRect(); return x.width && (x.right > br.right + .5 || x.left < br.left - .5); }).length; }")
    ok(taglio == 0, 'nessun pulsante tagliato (%d)' % taglio)
    n = pg.evaluate("() => (%s)().length" % VISIBILI)
    ok(n <= 10, 'al massimo 10 pulsanti visibili nella barra (%d)' % n)
    piccoli = pg.evaluate("() => (%s)().filter(e => { const x = e.getBoundingClientRect(); return x.width < 24 || x.height < 24; }).length" % VISIBILI)
    ok(piccoli == 0, 'bersagli ≥ 24 px (WCAG 2.5.8): %d sotto' % piccoli)

    # strumento attivo toccato di nuovo → opzioni
    ok(pg.evaluate("document.querySelector('.mano-opzioni').hidden"), 'opzioni chiuse all’inizio')
    pg.locator('.mano-attrezzi button').first.click(); pg.evaluate(FRAME)
    ok(not pg.evaluate("document.querySelector('.mano-opzioni').hidden") and pg.locator('.mano-opzioni', has_text='Spessore').count() == 1, 'penna toccata di nuovo: tipo e spessore')
    pg.locator('.mano-attrezzi button').first.click(); pg.evaluate(FRAME)
    ok(pg.evaluate("document.querySelector('.mano-opzioni').hidden"), 'ancora: si richiudono')

    # colori
    pg.locator('.mano-cerchio').click(); pg.evaluate(FRAME)
    ok(pg.locator('.mano-colori button.mano-colore').count() == 5, 'il cerchio apre i 5 colori')
    rosso = pg.evaluate("document.querySelectorAll('.mano-colori button.mano-colore')[2].style.background")
    pg.locator('.mano-colori button.mano-colore').nth(2).click(); pg.evaluate(FRAME)
    ok(pg.evaluate("document.querySelector('.mano-opzioni').hidden") and pg.evaluate("document.querySelector('.mano-cerchio').style.background") == rosso, 'scelto il rosso: si richiude e il cerchio lo mostra')

    # menu ⋯ della penna
    menu(pg)
    voci = pg.evaluate("[...document.querySelectorAll('.tendina-menu button')].map(e => e.textContent)")
    for v in ['Tutto schermo', 'Leggi la mia scrittura', 'Inserisci PDF', 'Righello', 'Pagine', 'Foglio: sfondo', 'Penna: tipo']:
        ok(any(v in x for x in voci), '⋯ della penna: «%s»' % v)
    pg.locator('.tendina-menu button', has_text='Foglio: sfondo').click(); pg.evaluate(FRAME)
    pg.locator('.mano-opzioni button', has_text='Puntini').click(); pg.evaluate(FRAME)
    ok(pg.locator('.mano-opzioni button.attivo', has_text='Puntini').count() == 1, 'sfondo cambiato dal pannello del foglio')
    menu(pg); pg.locator('.tendina-menu button', has_text='Tutto schermo').click(); pg.wait_for_selector('.mano-zona.pieno'); pg.evaluate(FRAME)
    ok(pg.evaluate("(r => r.top <= 1 && r.bottom >= innerHeight - 1)(document.querySelector('.mano-zona.pieno').getBoundingClientRect())"), '⋯ → Tutto schermo: il foglio copre lo schermo')
    ok(pg.evaluate("(b => b.scrollWidth <= b.clientWidth + 1)(document.querySelector('.mano-barra'))"), 'a tutto schermo la barra resta su una riga')
    menu(pg); pg.locator('.tendina-menu button', has_text='Esci dal tutto schermo').click(); pg.wait_for_function("() => !document.querySelector('.mano-zona.pieno')")
    ok(not pg.evaluate("!!document.querySelector('.mano-zona.pieno')"), '⋯ → Esci dal tutto schermo')

    # barra ridotta
    pg.locator('.mano-tendina').click(); pg.evaluate(FRAME)
    eti = pg.evaluate("() => (%s)().map(e => e.getAttribute('aria-label'))" % VISIBILI)
    ok(len(eti) == 4 and 'Annulla' in eti and 'Ripeti' in eti and any(x.startswith('Penna') for x in eti), 'barra ridotta: ▾, strumento attivo, annulla e ripeti (%s)' % eti)
    pg.locator('.mano-tendina').click(); pg.evaluate(FRAME)

    # zoom sul foglio
    pg.evaluate("""() => { const f = document.querySelector('.mano-foglio'), r = f.getBoundingClientRect();
      f.dispatchEvent(new WheelEvent('wheel', { deltaY: -200, ctrlKey: true, clientX: r.left + 100, clientY: r.top + 100, bubbles: true, cancelable: true })); }""")
    pg.wait_for_function("() => !document.querySelector('.mano-zoom').hidden")
    z = pg.evaluate("() => { const z = document.querySelector('.mano-zoom'), f = document.querySelector('.mano-foglio').getBoundingClientRect(), r = z.getBoundingClientRect(); return [z.hidden, z.textContent, r.top >= f.top && r.bottom <= f.bottom && r.right <= f.right]; }")
    ok(not z[0] and z[1] != '100%' and z[2], 'zoom %s mostrato sul foglio, non nella barra' % z[1])
    pg.locator('.mano-zoom').click(); pg.wait_for_function("() => document.querySelector('.mano-zoom').hidden")
    ok(pg.evaluate("document.querySelector('.mano-zoom').hidden"), 'tocco sullo zoom → 100%')
    b.close()
print('FALLITI %d' % len(err) if err else 'TUTTO OK penna F (barra e testata)')
if err: raise SystemExit(1)
