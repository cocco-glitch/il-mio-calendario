"""U-178 (FINALE.md, R13): in Biblioteca la stella dei preferiti era vuota anche sui preferiti («★» diventava il contorno, «☆» restava un
carattere) e ogni riga mostrava una casella di selezione. Ora: ★ = stella piena (SVG con fill), ☆ = contorno; le caselle compaiono solo
con «Seleziona» in testata o con «Seleziona» tenendo premuto un libro; «Fine» e il cambio di vista le richiudono.
Percorso in Chromium a 360 px: Studio › Biblioteca con due libri (uno preferito), dettaglio del preferito. Servizi simulati: nessuno (dati locali)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ai_libri

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pe = []
    pg.on('pageerror', lambda e: pe.append(str(e)))
    pg.goto(url); pg.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('main')")
    pg.evaluate("""() => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove());
      for (const [id, nome, pref] of [['L1', 'Biochimica', true], ['L2', 'Fisiologia', false]])
        Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: 'Biologia', cartella: 'Biologia', preferito: pref, pdf: [{ id: 'drv-' + id, nome: nome + '.pdf', pagine: 10 }], fonte: 'auto', mappa: null }, true);
      vai('biblioteca'); }""")
    ai_libri(pg)
    ok(pg.locator('.bib-riga input[type=checkbox]').count() == 0, 'A: nessuna casella sulle righe finché non si seleziona (%d)' % pg.locator('.bib-riga input[type=checkbox]').count())
    piena = pg.evaluate("() => { const r = [...document.querySelectorAll('.bib-riga')].find(x => x.textContent.includes('Biochimica')); const p = r && r.querySelector('.bib-tit svg path'); return p ? p.getAttribute('fill') : null; }")
    ok(piena == 'currentColor', 'B: il preferito ha la stella piena (fill=%s)' % piena)
    pg.get_by_role('button', name='Seleziona').first.click(); pg.wait_for_function("() => (document.querySelectorAll('.bib-riga input[type=checkbox]').length > 0)")
    ok(pg.locator('.bib-riga input[type=checkbox]').count() == 2, 'C: «Seleziona» mostra le caselle (%d)' % pg.locator('.bib-riga input[type=checkbox]').count())
    pg.locator('.bib-riga input').first.check(); pg.wait_for_selector('.bib-sel')
    ok(pg.locator('.bib-sel').count() == 1, 'D: con un libro scelto compare la barra della selezione')
    pg.get_by_role('button', name='Fine', exact=True).click(); pg.wait_for_selector('.bib-sel', state='detached')
    ok(pg.locator('.bib-riga input[type=checkbox]').count() == 0, 'E: «Fine» chiude la selezione e toglie le caselle')
    pg.get_by_role('button', name='Seleziona', exact=True).click(); ok(pg.locator('.bib-riga input:checked').count() == 0 and pg.locator('.bib-sel').count() == 0, 'E: «Fine» ha svuotato la selezione: riaprendola nessun libro è scelto')
    # 24/12: tolta «Deseleziona», «Fine» deve esserci anche quando la ricerca non trova niente
    pg.locator('.bib-riga input').first.check(); pg.wait_for_selector('.bib-sel'); cerca = pg.locator('input[type=search]').first; cerca.fill('zzzz'); pg.wait_for_function("() => !document.querySelector('.bib-riga')")
    ok(pg.locator('.bib-sel').count() == 1, 'E: cercando, i libri scelti restano scelti'); pg.get_by_role('button', name='Fine', exact=True).click(); pg.wait_for_selector('.bib-sel', state='detached'); cerca = pg.locator('input[type=search]').first; cerca.fill(''); pg.wait_for_selector('.bib-riga')
    ok(pg.locator('.bib-riga input[type=checkbox]').count() == 0, 'E: anche con una ricerca vuota «Fine» svuota la selezione')
    # tieni premuto (tasto destro = contextmenu, gestito da lungo()) → «Seleziona»
    pg.locator('.bib-apri').nth(1).click(button='right'); pg.wait_for_selector('.lungo-menu .lungo-voce')
    pg.wait_for_function("() => performance.now() - lungoAppena > 520")   # lungo() ignora i click nei 500 ms dopo l'apertura (come tasti_lunghi)
    voci = pg.locator('.lungo-voce').all_inner_texts()
    pg.locator('.lungo-voce', has_text='Seleziona').click(); pg.wait_for_selector('.bib-sel')
    ok(pg.locator('.bib-riga input:checked').count() == 1 and pg.locator('.bib-sel').count() == 1, 'F: «Seleziona» dal tocco prolungato sceglie quel libro (%s, %d caselle, %d scelte, dettaglio %d)' % (voci, pg.locator('.bib-riga input').count(), pg.locator('.bib-riga input:checked').count(), pg.locator('.bib-dettaglio').count()))
    pg.get_by_role('button', name='Fine', exact=True).click(); pg.wait_for_selector('.bib-sel', state='detached')
    ai_libri(pg, 'Biochimica'); pg.locator('.bib-apri', has_text='Biochimica').click(); pg.wait_for_selector('.bib-testa button[aria-pressed]')
    st = pg.evaluate("() => { const b = document.querySelector('.bib-testa button[aria-pressed]'); const p = b && b.querySelector('svg path'); return b ? [b.getAttribute('aria-pressed'), p ? p.getAttribute('fill') : b.textContent] : null; }")
    ok(st == ['true', 'currentColor'], 'G: nel dettaglio il preferito ha la stella piena (%s)' % st)
    ok(not pe, 'H: nessun errore JS (%s)' % pe[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
