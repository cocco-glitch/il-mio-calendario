"""U-102 (WCAG 2.5.8, bersaglio ≥ 24 px): le voci della fascia «tutto il giorno» della griglia (Giorno, Settimana)
sono alte almeno 24 px (dal 19/12 il pilota del Calendario è sempre attivo). Prima: 38×15 a 360 px e 140×17 a 1280 (inventario «sotto 24 px»: 16).
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attesa

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

MISURA = "() => [...document.querySelectorAll('.gr-fascia-col .mese-chip')].filter(c => c.getClientRects().length).map(c => { const r = c.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })"

with sync_playwright() as p:
    b = p.chromium.launch()
    for larg in (360, 1280):
        ctx = b.new_context(viewport={'width': larg, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pagina_err = []
        pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.evaluate("() => { const g = ymd(oggi()); for (const k of [1, 2]) Stato.salva({ id: 'ev-u102-' + k, type: 'evento', updatedAt: 0, titolo: 'Tutto il giorno ' + k, inizio: g + 'T00:00', fine: g + 'T23:59', tuttoIlGiorno: true }, true); }")
        for vista in ('settimana', 'giorno'):
            pg.evaluate("v => vai('cal', v, oggi())", vista)
            pg.wait_for_function("() => document.querySelectorAll('.gr-fascia-col .mese-chip').length >= 2")
            m = pg.evaluate(MISURA)
            ok(m and all(w >= 24 and h >= 24 for w, h in m), '%d · %s: le voci della fascia sono almeno 24×24 (%s)' % (larg, vista, m[:4]))
            chip = pg.locator('.gr-fascia-col .mese-chip', has_text='Tutto il giorno 1').first
            # 19/12: il pilota del Calendario (sempre attivo) in settimana mostra al più 2 voci per giorno + «+N», che apre il giorno
            pg.wait_for_timeout(400)
            if not chip.is_visible():
                pg.locator('.cl-piu:visible').first.click(); pg.wait_for_function("() => UI.vista === 'giorno'")
                chip = pg.locator('.gr-fascia-col .mese-chip:visible', has_text='Tutto il giorno 1').first
            chip.click()
            ok(attesa(lambda: pg.wait_for_selector('dialog .foglio', timeout=5000)), '%d · %s: un tocco sulla voce apre l\'evento' % (larg, vista))
            pg.evaluate("() => document.querySelectorAll('dialog').forEach(d => d.remove())")
        ok(not pagina_err, '%d: nessun errore in pagina (%s)' % (larg, pagina_err[:2]))
        ctx.close()
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
