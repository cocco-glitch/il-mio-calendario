"""U-068 (⭐ regola dei menu, 09/12/2026): Altro › Aspetto › «Personalizza» aperto mostrava 25 impostazioni insieme e si richiudeva a ogni scelta.
- A: a 360 px la pagina Aspetto mostra al massimo 7 impostazioni.
- B: aperto «Personalizza», 4 gruppi piegati (Colori, Testo e forme, Schermata e barra, I miei preset) e nessuna impostazione in vista.
  19/12 (Oggi a 3 elementi): il gruppo «Riquadri di Oggi» è tolto, perché Oggi non ha più riquadri da ordinare o nascondere.
- C: ogni gruppo aperto da solo mostra al massimo 7 impostazioni.
- D: nessuna impostazione persa: nei gruppi ci sono le stesse di prima (Tema … Angoli, Vista iniziale, Barra, le 4 righe delle sezioni); nessuna riga dei riquadri di Oggi.
- E: cambiare il tema ridisegna la pagina e «Personalizza» e «Colori» restano aperti.
- F: nessun errore JS. Servizi simulati: nessuno (solo dati locali)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

VIS = """() => [...document.querySelectorAll('main input, main select, main textarea')].filter(e => e.getBoundingClientRect().height > 0
  && !(e.closest('details:not([open])') && !e.closest('summary'))).length"""
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT'); chiudi_rete(ctx)
    pg = ctx.new_page(); js = []; pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("document.querySelectorAll('.aiuto').forEach(x => x.remove()); UI.altroSez = 'aspetto'; vai('altro')"); pg.wait_for_selector('details.personalizza')
    n = pg.evaluate(VIS); ok(n <= 7, 'A: Aspetto a 360 px mostra %d impostazioni (≤ 7)' % n)
    pg.locator('details.personalizza > summary').click()
    gruppi = pg.evaluate("[...document.querySelectorAll('details.personalizza > details.pers-gruppo > summary > span:first-child')].map(s => s.firstChild.textContent)")
    ok(gruppi == ['Colori', 'Testo e forme', 'Schermata e barra', 'I miei preset'] and pg.evaluate(VIS) == n,
       'B: 4 gruppi piegati, nessuna impostazione in più in vista (%s, %d)' % (gruppi, pg.evaluate(VIS)))
    tot = 0
    for g in gruppi:
        pg.evaluate("t => document.querySelectorAll('details.pers-gruppo').forEach(d => d.open = d.querySelector('summary > span').firstChild.textContent === t)", g)
        k = pg.evaluate(VIS) - n; tot += k
        ok(k <= 7, 'C: «%s» aperto da solo mostra %d impostazioni' % (g, k))
    etichette = pg.evaluate("[...document.querySelectorAll('details.pers-gruppo .riga')].map(r => r.firstChild.textContent.trim())")
    ok(all(x in etichette for x in ['Tema', 'Colore accento', 'Sfondo', 'Effetto vetro', 'Carattere', 'Dimensione testo', 'Densità', 'Angoli', 'Vista iniziale', 'Barra delle sezioni su PC'])
       and pg.locator('details.pers-gruppo .widget-riga').count() == 4, 'D: tutte le impostazioni di prima ci sono (%d campi nei gruppi, %d righe)' % (tot, pg.locator('details.pers-gruppo .widget-riga').count()))
    pg.evaluate("document.querySelectorAll('details.pers-gruppo').forEach(d => d.open = d.querySelector('summary > span').firstChild.textContent === 'Colori')")
    pg.locator('details.pers-gruppo .riga', has_text='Tema').locator('select').first.select_option('scuro')
    pg.wait_for_function("document.documentElement.dataset.tema === 'scuro'")
    pg.wait_for_function("document.querySelector('details.personalizza') && document.querySelector('details.personalizza').isConnected")
    aperti = pg.evaluate("[document.querySelector('details.personalizza').open, [...document.querySelectorAll('details.pers-gruppo[open] > summary > span:first-child')].map(s => s.firstChild.textContent)]")
    ok(aperti == [True, ['Colori']], 'E: dopo il cambio di tema restano aperti «Personalizza» e «Colori» (%s)' % aperti)
    ok(not js, 'F: nessun errore JS (%s)' % js[:2])
    b.close()
srv.shutdown()
print('FALLITI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
