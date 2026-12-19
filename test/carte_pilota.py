"""D5.1 pilota delle Flashcard: spento = com'era; acceso = barra, carta che entra, premio «+N giorni», serie, traguardi. Solo UI: voti e FSRS invariati."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
from comune import servi, classico, attesa

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)
# v0.82.1: l'esame di esempio è il 10/12; negli ultimi 3 giorni la modalità esame non dà carte nuove. Qui non si prova quella regola
APRI = """() => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove());
  let m = Carte.mazzi().find(m => m.nome === 'Prova pilota');
  if (!m) { m = Carte.nuovoMazzo('Prova pilota'); Carte.riempi(m.id, [['Molarità', 'mol/L'], ['Avogadro', '6,022e23'], ['pH neutro', '7'], ['Legame ionico', 'tra ioni'], ['Entalpia', 'calore a p costante']].map(([f, r]) => ({ f, r }))); }
  window.__valuta = 0; if (!window.__orig) { window.__orig = Carte.valuta; Carte.valuta = (...a) => { window.__valuta++; return window.__orig(...a); }; }
  const i = imp(); i.modoCarte = 'gira'; i.modoEsame = 'no'; Stato.salva(i, true);
  avviaCarte([m.id], 'Prova pilota'); }"""
def voto(pg, g):
    pg.locator('.carte-mostra').click(); pg.locator('.voto-%d' % g).click(); pg.wait_for_timeout(120)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    classico(ctx)   # D3 parte 2: prova l'aspetto classico (piloti accesi di predefinito)
    pg = ctx.new_page()
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
    pg.goto(url); pg.wait_for_function("() => typeof Carte !== 'undefined' && !!document.querySelector('main')")
    pg.evaluate(APRI); pg.wait_for_selector('.carte-area .carta'); pg.wait_for_timeout(300)
    ok(pg.locator('.cp-pilota, .cp-barra').count() == 0, 'senza interruttore il ripasso resta com\'era')
    pg.evaluate("localStorage.setItem('imc-quiz-preferenze', JSON.stringify({ pilota: true }))")
    # v0.82.1: ripasso aperto mentre oggi-pilota.js è ancora in arrivo (la corsa che in CI lasciava le carte senza pilota)
    tenuto = []
    pg.route('**/oggi-pilota.js*', lambda r: tenuto.append(r))
    with pg.expect_request('**/oggi-pilota.js*'):
        pg.goto(url, wait_until='commit')   # «load» aspetterebbe proprio il modulo tenuto fermo
    pg.wait_for_function("() => typeof Carte !== 'undefined' && !!document.querySelector('main')")
    pg.evaluate(APRI); pg.wait_for_selector('.carte-area .carta')
    ok(pg.evaluate("typeof OggiPilota") == 'undefined' and pg.locator('.cp-pilota').count() == 0, 'ripasso aperto prima che arrivi il modulo del pilota')
    tenuto[0].continue_(); pg.unroute('**/oggi-pilota.js*')
    try: pg.wait_for_selector('.cp-pilota .cp-barra', state='attached', timeout=10000); preso = True
    except Exception: preso = False
    ok(preso, 'il pilota si aggancia anche al ripasso aperto prima del suo arrivo')
    # percorso normale: modulo arrivato, poi il ripasso (19/12: il pilota non decora più Oggi, che disegna già la forma finale)
    pg.goto(url); pg.wait_for_function("typeof OggiPilota !== 'undefined'")
    pg.evaluate(APRI); pg.wait_for_selector('.cp-pilota .cp-barra', state='attached')
    ok(pg.locator('.carta.cp-entra').count() == 1, 'la carta entra con il movimento')
    ok(pg.evaluate("document.querySelector('.cp-barra').getBoundingClientRect().width") == 0, 'barra vuota alla prima carta')   # R13 A: avanza con scaleX, si misura il riquadro trasformato
    # 12/12: WebKit in CI può tenere fermo l'orologio della transizione (width 0 per 3 s anche con --cp già al 17%,
    # visto che il premio, messo dalla stessa dopo(), c'era). Qui si prova la larghezza resa dal CSS, non l'animazione.
    pg.evaluate("document.querySelector('.cp-barra').style.transition = 'none'")
    voto(pg, 3)
    ok(pg.locator('.cp-premio').count() == 1 and '+' in pg.locator('.cp-premio b').inner_text(), 'dopo «Bene» il premio «+N» (%s)' % pg.locator('.cp-premio').inner_text().replace('\n', ' '))
    try: pg.wait_for_function("document.querySelector('.cp-barra').getBoundingClientRect().width > 0", timeout=3000); avanza = True   # 11/12: la barra si allarga con una transizione (WebKit dà 0 al primo istante)
    except Exception: avanza = False
    ok(avanza, 'la barra avanza (%s)' % pg.evaluate("(e => getComputedStyle(e).getPropertyValue('--cp') + ' → ' + e.getBoundingClientRect().width)(document.querySelector('.cp-barra'))"))
    ok(pg.evaluate("document.querySelector('.cp-serie').hidden"), 'serie nascosta sotto 2')
    voto(pg, 4)
    ok(pg.evaluate("!document.querySelector('.cp-serie').hidden && document.querySelector('.cp-serie').textContent") == '2', 'serie di 2 carte ricordate')
    voto(pg, 1)
    ok(pg.evaluate("document.querySelector('.cp-serie').hidden") and pg.locator('.cp-premio').count() == 0, '«Di nuovo»: serie azzerata, nessun premio')
    # scorrimento a destra sulla carta girata = «Bene»: premio «+N» senza leggere la trasformazione dal DOM
    pg.locator('.carte-area .carta').click(); pg.wait_for_selector('.carta.girata')
    bx = pg.locator('.carte-area .carta').bounding_box(); cx, cy = bx['x'] + bx['width'] / 2, bx['y'] + bx['height'] / 2
    pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx + 60, cy, steps=3); pg.mouse.move(cx + 140, cy, steps=3); pg.mouse.up(); pg.wait_for_function("() => window.__valuta >= 4")
    ok(pg.locator('.cp-premio').count() == 1 and '+' in pg.locator('.cp-premio b').inner_text(), 'scorrimento a destra: premio «+N» (%s)' % (pg.locator('.cp-premio').all_inner_texts() or '—'))
    # Modo Scelta: l'esito si vede subito, premio accanto ad «Avanti»
    pg.locator('.carte-modi button', has_text='Scelta').click()
    ok(attesa(lambda: pg.wait_for_selector('.carte-opzioni', timeout=3000)), 'Scelta: compaiono le opzioni')   # 19/12 (audit n. 13): prima se mancavano il blocco saltava in silenzio
    if pg.locator('.carte-opzioni').count():
        giusta = pg.evaluate("(() => { const r = document.querySelector('.carta-faccia.retro').textContent.trim(); return [...document.querySelectorAll('.carte-opzioni .opzione')].findIndex(b => b.textContent.endsWith(r)); })()")
        pg.locator('.carte-opzioni .opzione').nth(max(giusta, 0)).click()
        ok(pg.locator('.cp-premio').count() == (1 if giusta >= 0 else 0), 'Scelta: premio subito dopo la risposta giusta')
        pg.locator('.carte-area > .bottoni button').first.click(); pg.wait_for_timeout(120)
    # D3 (K-21): il pilota legge l'evento `imc:esito`, non i testi: «Era giusta» rinominato ripristina comunque la serie
    pg.locator('.carte-modi button', has_text='Scrivi').click(); pg.wait_for_selector('.carte-campo:not([disabled])')
    serie0 = pg.evaluate("document.querySelector('.cp-serie').hidden ? 0 : +document.querySelector('.cp-serie').textContent")
    pg.locator('.carte-campo').fill('risposta di sicuro sbagliata'); pg.locator('.carte-scrivi button').click(); pg.wait_for_selector('.carte-area > .bottoni')
    ok(pg.evaluate("document.querySelector('.cp-serie').hidden"), 'Scrivi sbagliata: serie azzerata')
    pg.evaluate("[...document.querySelectorAll('.carte-area > .bottoni button')].pop().textContent = 'Testo cambiato'")
    pg.locator('.carte-area > .bottoni button').last.click(); pg.wait_for_function("() => !document.querySelector('.carte-campo[disabled]')")
    s1 = pg.evaluate("document.querySelector('.cp-serie').hidden ? 0 : +document.querySelector('.cp-serie').textContent")
    ok(serie0 >= 2 and s1 == serie0 + 1, '«Era giusta» (testo cambiato) riporta la serie a %d (ora %d)' % (serie0 + 1, s1))
    if pg.locator('.carte-modi').last.is_visible():   # 15/12: a fine sessione la barra dei modi è nascosta
        pg.locator('.carte-modi button', has_text='Gira').click(); pg.wait_for_timeout(120)
    while not pg.locator('.carte-fine').count():
        voto(pg, 3)
    ok(pg.locator('.cp-traguardo').count() == 2, 'alla fine 2 traguardi (%s)' % pg.locator('.cp-traguardi').inner_text().replace('\n', ' '))
    ok(pg.evaluate("document.querySelector('.cp-barra').style.getPropertyValue('--cp')") == '100%', 'barra piena alla fine')
    fatte = pg.evaluate("document.querySelector('.carte-fine-num').textContent.split('/')[1]")
    ok(pg.evaluate("window.__valuta") == int(fatte), 'voti salvati una sola volta per carta (%s/%s)' % (pg.evaluate("window.__valuta"), fatte))
    pg.locator('.carte-fine button', has_text='Fine').click()
    ok(not errors, 'nessun errore di pagina: %s' % (errors or 'nessuno'))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
