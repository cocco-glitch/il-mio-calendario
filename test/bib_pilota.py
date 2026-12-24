"""D5.3 pilota di Biblioteca: spento = barra laterale delle viste com'era; acceso = le viste (con cartelle e cestino) stanno
nel menu sul titolo, stessi conteggi e stesso filtro; le 4 sezioni del libro non scorrono più a 360 px."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
from comune import servi, ai_libri

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)
LIBRI = """() => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove());
  [['Campbell Biologia', 'Biologia', 1240, true], ['Chimica generale', 'Chimica', 860, false], ['Fisica di base', 'Fisica', 620, false], ['Eserciziario di chimica', 'Chimica', 310, true]]
    .forEach(([n, c, pg, pr], i) => Stato.salva({ id: 'bp-' + i, type: 'libro', updatedAt: 0, nome: n, materia: c, cartella: c, preferito: pr, pdf: [{ nome: n + '.pdf', id: 'drv-bp-' + i, pagine: pg }], fonte: 'auto', mappa: null }, true));
  vai('biblioteca'); }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    pg = ctx.new_page()
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
    pg.goto(url); pg.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('main')")
    pg.evaluate(LIBRI); pg.wait_for_selector('.bc-cart'); pg.wait_for_timeout(200)
    ok(pg.locator('.bib-lati, .bib-voce').count() == 0 and pg.locator('.bv-viste').count() == 1, 'le viste stanno nel menu sul titolo')
    pg.goto(url); pg.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('main')")
    pg.evaluate(LIBRI); pg.wait_for_selector('.bv-viste'); pg.wait_for_timeout(200)
    ok(pg.locator('.bib-lati, .bib-voce').count() == 0, 'acceso: nessuna barra laterale')
    ok('Biblioteca' in pg.locator('.bv-viste').inner_text() and pg.locator('.bc-cart .bib-tit').all_inner_texts() == ['Biologia', 'Chimica', 'Fisica'] and [x.strip() for x in pg.locator('.bc-cart .bib-sotto').all_inner_texts()] == ['1 libro', '2 libri', '1 libro'], 'il titolo dice la vista; i 4 libri stanno nelle loro 3 cartelle (23/12)')
    sw = "(() => { const e = document.querySelector('.pagina.bib'); return e.scrollWidth > e.clientWidth + 1; })()"
    ok(not pg.evaluate(sw), 'a 360 px la pagina non scorre di lato')
    pg.locator('.bv-viste').click(); pg.wait_for_timeout(150)
    voci = [v.strip() for v in pg.locator('.tendina-menu button').all_inner_texts()]
    ok(voci == ['Biblioteca', 'Tutti i libri · 4', 'Recenti', 'Preferiti · 2', 'Lezioni · 0', 'Nel cestino · 0'], 'il menu ha 6 viste con i conti; le cartelle ora sono nella pagina (%s)' % voci)
    ok([x.strip() for x in pg.locator('.tendina-menu button.attiva').all_inner_texts()] == ['Biblioteca'], 'la vista corrente è segnata')
    pg.locator('.tendina-menu button', has_text='Preferiti').click(); pg.wait_for_timeout(200)
    ok('Preferiti' in pg.locator('.bv-viste').inner_text() and pg.locator('.bib-riga').count() == 2, 'scegliere «Preferiti» filtra come la barra di prima')
    pg.locator('.bv-viste').click(); pg.locator('.tendina-menu button', has_text='Biblioteca').click(); ai_libri(pg, 'Eserciziario')
    ok(pg.locator('.bib-riga').count() == 2, 'una cartella mostra i suoi libri')
    pg.locator('.bv-viste').click(); pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
    ok(pg.locator('.tendina-menu').count() == 0, 'Esc chiude il menu')
    pg.get_by_role('button', name='Seleziona').first.click()   # 09/12 (U-178): le caselle compaiono solo selezionando
    pg.locator('.bib-riga input').first.check(); pg.wait_for_timeout(150)
    tasti = pg.locator('.bib-sel button').all_inner_texts(); ok(tasti == ['Sposta in…', 'Prepara per Claude', 'Nel cestino'], 'la selezione dei libri resta, con «Prepara per Claude» (24/12, N36) e senza «Deseleziona», doppione di «Fine» (%s)' % tasti)
    righe = pg.evaluate("() => { const b = document.querySelector('.bib-sel'), y = [...b.children].map(x => { const r = x.getBoundingClientRect(); return Math.round((r.top + r.bottom) / 2); }).sort((a, c) => a - c); return [y.filter((v, i) => !i || v - y[i - 1] > 12).length, b.scrollWidth <= b.clientWidth + 1]; }")
    ok(righe[0] <= 2 and righe[1], 'a 360 px la barra della selezione sta in due righe (%s)' % righe)
    pg.locator('.bv-viste').click(); pg.locator('.tendina-menu button', has_text='Biblioteca').click(); pg.wait_for_timeout(200)
    ok(pg.locator('.bib-sel').count() == 0, 'cambiare vista toglie la selezione, come prima')
    ai_libri(pg)
    pg.locator('.bib-apri').first.click(); pg.wait_for_selector('.bib-dettaglio')
    tab = pg.locator('.bib-dettaglio .segmenti button').all_inner_texts()
    seg = "(() => { const s = document.querySelector('.bib-dettaglio .segmenti'); return s.scrollWidth > s.clientWidth + 1; })()"
    ok(tab == ['Panoramica', 'File', 'Indice', 'Usato da'] and not pg.evaluate(seg), 'le 4 sezioni del libro stanno senza scorrere (%s)' % tab)
    pg.locator('.bib-dettaglio .segmenti button', has_text='Usato da').click(); pg.wait_for_timeout(150)
    ok('Passi del percorso' in pg.locator('.bib-dettaglio').inner_text(), '«Usato da» apre i collegamenti di prima')
    ok(not errors, 'nessun errore di pagina: %s' % (errors or 'nessuno'))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
