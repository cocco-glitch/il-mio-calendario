"""U-098 (decisione D4, scelta a — presa di notte, da rivedere): in Oggi c'erano due pulsanti pieni «▶ Inizia», uno in «Adesso»
e uno in fondo al riquadro «Ripassa»; con lo stesso nome non si capiva quale aprisse cosa. Ora resta pieno solo «Inizia» di
«Adesso»; quello del riquadro è secondario (.neutro), dice cosa apre («▶ Ripassa ora (N min)») e ha un nome accessibile distinto
con il titolo del ripasso più a rischio, che è quello che apre.
22/12/2026, decisione dell'utente (supera D4): con più voci in lista il pulsante apre solo la prima, quindi dice «Ripassa la prima (N min)»;
con una voce sola apre tutto e resta «Ripassa ora (N min)». Su una riga a 360 px anche con «Dimensione testo» 1,25.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.clock.install(time='2026-11-11T09:00:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    # un appunto di oggi torna da ripassare fra tre giorni: il riquadro «Ripassa» compare con lui come primo elemento
    # (le flashcard nuove non bastano: i dati demo hanno un esame entro 3 giorni e la modalità esame azzera le carte nuove)
    pg.evaluate("(() => { const a = Appunti.nuovo({ titolo: 'Osmosi U-098', testo: '# A\\nx' }); Stato.salva(a); })()")
    pg.clock.set_fixed_time('2026-11-14T09:00:00+01:00')
    # 19/12 (Oggi a 3 elementi): il riquadro «Ripassa» sta in Studio › Ripassa; in Oggi resta la tessera con il numero
    pg.evaluate("vaiStudio('carte')"); pg.wait_for_selector('.card.ripassa')

    quante = lambda: pg.locator('.card.ripassa .voce-lista').count()
    UNA_RIGA = """() => { const b = document.querySelector('.ripassa-ora'), t = b.lastChild, r = document.createRange(), c = b.closest('.card').getBoundingClientRect(), q = b.getBoundingClientRect(), prima = t.textContent;
      const righe = x => { t.textContent = x; r.selectNodeContents(t); return new Set([...r.getClientRects()].map(z => Math.round(z.top))).size; }, o = [righe(prima), righe(prima.replace(/\\d+/, '120'))]; t.textContent = prima; return [...o, q.left >= c.left && q.right <= c.right, document.documentElement.scrollWidth <= innerWidth]; }"""
    # 0. una voce sola: apre tutto
    ok(quante() == 1 and pg.locator('.ripassa-ora').inner_text().strip() == 'Ripassa ora (4 min)' and pg.get_attribute('.ripassa-ora', 'aria-label') == 'Ripassa ora: Osmosi U-098, 4 min', 'una voce sola: resta «Ripassa ora» (%d, %r)' % (quante(), pg.locator('.ripassa-ora').inner_text()))
    # poi due voci: un secondo appunto, scritto un giorno dopo, è meno a rischio del primo
    pg.evaluate("(() => { const a = Appunti.nuovo({ titolo: 'Diffusione U-098', testo: '# A\\nx' }); Stato.salva(a); })()")
    pg.clock.set_fixed_time('2026-11-17T09:00:00+01:00'); pg.evaluate("vai('oggi'); vaiStudio('carte')"); pg.wait_for_function("() => document.querySelectorAll('.card.ripassa .voce-lista').length > 1")

    # 1. il pulsante del riquadro: secondario, con testo e nome che dicono cosa apre
    bt = pg.locator('.card.ripassa .bottoni button')
    ok(bt.count() == 1, 'un solo pulsante in fondo al riquadro (%d)' % bt.count())
    testo = bt.inner_text().strip(); nome = bt.get_attribute('aria-label') or ''
    classi = bt.get_attribute('class') or ''
    ok('neutro' in classi.split(), 'il pulsante del riquadro è secondario (.neutro): %r' % classi)
    ok(testo.startswith('Ripassa la prima (') and testo.endswith(' min)') and 'Inizia' not in testo, 'testo «▶ Ripassa la prima (N min)» (▶ è un\'icona SVG): %r' % testo)
    primo = pg.evaluate("document.querySelector('.card.ripassa .voce-titolo').textContent")
    ok(nome == 'Ripassa la prima: Osmosi U-098, 4 min' and 'Osmosi U-098' in primo and testo == 'Ripassa la prima (4 min)', 'nome accessibile con il ripasso più a rischio, senza emoji: %r (primo: %r)' % (nome, primo))

    # 2. in tutta Oggi un solo pulsante pieno chiamato «Inizia», ed è quello di «Adesso» (19/12: il riquadro è in Studio, si torna a Oggi per contarli)
    pg.evaluate("vai('oggi')"); pg.wait_for_selector('.card.adesso')
    pieni = pg.evaluate("""() => [...document.querySelectorAll('main button.btn:not(.neutro):not(.piccolo)')]
        .filter(e => e.getClientRects().length && /Inizia/.test(e.textContent)).map(e => e.closest('section') ? e.closest('section').className : '?')""")
    ok(len(pieni) == 1 and 'adesso' in pieni[0], 'in Oggi un solo «Inizia» pieno, in «Adesso» (%s)' % pieni)
    pg.evaluate("vaiStudio('carte')"); pg.wait_for_selector('.card.ripassa')
    ok(pg.get_by_role('button', name='Ripassa la prima', exact=False).count() == 1, 'il ruolo «button» lo trova per nome «Ripassa la prima»')

    # 3. a 360 px il pulsante sta nel riquadro, senza tagli
    r = pg.evaluate("(() => { const b = document.querySelector('.card.ripassa .bottoni button').getBoundingClientRect(), c = document.querySelector('.card.ripassa').getBoundingClientRect(); return [b.left >= c.left - .5, b.right <= c.right + .5, b.height]; })()")
    ok(r[0] and r[1] and r[2] >= 40, 'a 360 px il pulsante sta dentro il riquadro, alto %d px (≥ 40)' % r[2])

    for scala in (1, 1.25):
        pg.evaluate("s => { const i = imp(); i.scala = s; Stato.salva(i); applicaTema(); disegna(); }", scala); z = pg.evaluate(UNA_RIGA)
        ok(z == [1, 1, True, True], 'a 360 px con testo %s sta su una riga, anche con «120 min» (%s)' % (scala, z))
        pg.screenshot(path='%s/ripassa-%s.png' % (sys.argv[1], scala)) if len(sys.argv) > 1 else None
    bt = pg.locator('.card.ripassa .bottoni button')
    # 4. apre il ripasso più a rischio (l'appunto, in modalità «copri e ricorda»)
    bt.click(); pg.wait_for_selector('.visore', timeout=8000)
    ok('Osmosi U-098' in pg.inner_text('.visore'), 'il tocco apre l\'appunto da ripassare')

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
