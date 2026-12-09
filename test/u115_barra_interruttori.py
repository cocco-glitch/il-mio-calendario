"""U-115: in Altro › Aspetto › Personalizza, «Sezioni nella barra» aveva sei interruttori, ma la barra ha solo quattro sezioni
che si possono nascondere (Calendario, Studio, Biblioteca, Appunti; Oggi e Altro restano sempre). «Promemoria» e «Note»
non sono nella barra: spegnerli non cambiava nulla. Ora gli interruttori sono esattamente le sezioni della barra, e ognuno funziona.
Controlli (360 px, owner, nessuna rete): stessi nomi tra interruttori e barra; spento un interruttore la sua sezione sparisce
dalla barra, riacceso torna.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

BARRA = "() => [...document.querySelectorAll('.tabbar button')].map(b => b.textContent.trim()).filter(t => t && !/^(Oggi|Altro)$/.test(t))"
INTERR = """() => [...document.querySelectorAll('input[aria-label$="» nella barra"]')].map(i => i.getAttribute('aria-label').replace(/^Mostra «|» nella barra$/g, ''))"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    barra = pg.evaluate(BARRA)
    pg.click('.tabbar >> text=Altro'); pg.click('.riga-gruppo >> text=Aspetto')
    pg.locator('details.personalizza > summary').click(); pg.evaluate("document.querySelectorAll('details.pers-gruppo').forEach(d => d.open = true)")
    pg.wait_for_selector('input[aria-label$="» nella barra"]', state='attached')
    nomi = pg.evaluate(INTERR)
    ok(sorted(nomi) == sorted(barra), 'interruttori = sezioni della barra: %s / %s' % (nomi, barra))
    ok(not any(n in nomi for n in ('Promemoria', 'Note')), 'niente interruttori per sezioni che la barra non ha')
    for n in nomi:
        sel = 'input[aria-label="Mostra «%s» nella barra"]' % n
        pg.locator(sel).scroll_into_view_if_needed(); pg.locator(sel).uncheck()
        pg.wait_for_function("n => ![...document.querySelectorAll('.tabbar button')].some(b => b.textContent.trim() === n)", arg=n, timeout=5000)
        via = n not in pg.evaluate(BARRA)
        pg.locator(sel).check()
        pg.wait_for_function("n => [...document.querySelectorAll('.tabbar button')].some(b => b.textContent.trim() === n)", arg=n, timeout=5000)
        ok(via and n in pg.evaluate(BARRA), '«%s»: spento sparisce dalla barra, riacceso torna' % n)
    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
