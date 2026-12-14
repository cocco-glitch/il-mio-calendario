"""U-198: negli appunti a mano «Elimina pagina» toglieva solo i tratti tutti dentro la pagina. Un tratto che attraversava il bordo
restava intero: la sua parte sulla pagina eliminata non si spostava e finiva sopra la pagina successiva, salita al suo posto.
Ora il tratto perde i punti della pagina eliminata e il resto sale con la pagina dopo; un tratto che non la tocca sale intero.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

P = 1414   # altezza di una pagina A4 nel foglio (07-mano.ts, PAGINA)
DATI = "Appunti.tutti().find(a => a.titolo === 'Prova pagine')"
# tratti: A tutto in pagina 1; B attraversa il bordo 1→2 (verticale da y 1300 a 1530); C tutto in pagina 2
TRATTI = [
    '#1f2a44|2|b|100,200,50 300,220,50',
    '#1f2a44|2|b|' + ' '.join('500,%d,50' % y for y in range(1300, 1531, 10)),
    '#1f2a44|2|b|100,1700,50 300,1720,50',
]

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 820, 'height': 1100}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.locator('.tabbar button', has_text='Appunti').click()
    pg.click('.ap-comandi button[aria-label="Nuovo appunto"]'); pg.wait_for_selector('.appunto-modo')
    pg.click('.appunto-modo button:has-text("A mano")'); pg.wait_for_selector('.mano-vivo')
    pg.fill('.appunto-titolo', 'Prova pagine')
    pg.evaluate("() => { const c = document.querySelector('.mano-vivo'), r = c.getBoundingClientRect(); const e = (n, x) => c.dispatchEvent(new PointerEvent(n, { pointerId: 9, pointerType: 'pen', pressure: .6, clientX: r.left + x, clientY: r.top + 50, bubbles: true, cancelable: true })); e('pointerdown', 50); e('pointermove', 90); e('pointerup', 130); }")
    pg.click('.visore-testa button:has-text("Chiudi")'); pg.wait_for_selector('.mano-vivo', state='detached'); pg.evaluate('Stato.scritto()')
    # contenuto noto su 2 pagine, scritto nel record
    pg.evaluate("async ([t, h]) => { const a = %s; a.mano = { ...a.mano, t, h }; await Stato.salva(a); await Stato.scritto(); }" % DATI, [TRATTI, 2 * P])
    pg.locator('.nota-tessera', has_text='Prova pagine').first.click(); pg.wait_for_selector('.mano-vivo')
    pg.click('.mano-barra .tendina-btn'); pg.click('.tendina-menu button:has-text("Pagine")'); pg.wait_for_selector('.mano-miniature canvas')
    ok(pg.locator('.mano-miniature canvas').count() == 2, 'due pagine nelle miniature')
    pg.click('button[aria-label="Elimina pagina 1"]')
    pg.locator('dialog button', has_text='Elimina').last.click()
    pg.wait_for_function("() => /Pagine \\(1\\)/.test(document.body.textContent)", timeout=5000)
    pg.keyboard.press('Escape')
    pg.click('.visore-testa button:has-text("Chiudi")'); pg.wait_for_selector('.mano-vivo', state='detached'); pg.evaluate('Stato.scritto()')
    m = pg.evaluate("() => { const a = %s; return { h: a.mano.h, t: a.mano.t.map(decodTratto).map(t => t.p.map(q => [q[0], q[1]])) }; }" % DATI)
    ok(m['h'] == P, 'resta una pagina (altezza %s)' % m['h'])
    xs = [t for t in m['t'] if all(q[0] == 500 for q in t)]
    ok(len(xs) == 1, 'il tratto a cavallo del bordo resta in un pezzo (%d)' % len(xs))
    if xs:
        ys = [q[1] for q in xs[0]]
        ok(min(ys) >= 0 and max(ys) <= 1530 - P and len(ys) == len(range(P + 6, 1531, 10)),
           'del tratto a cavallo resta solo la parte della pagina 2, salita in cima: y %d–%d, %d punti (prima finiva a y 1300 sopra la pagina 2)' % (min(ys), max(ys), len(ys)))
    ok([[100, 1700 - P], [300, 1720 - P]] in m['t'], 'il tratto tutto in pagina 2 sale intero di una pagina')
    ok(not any(t == [[100, 200], [300, 220]] for t in m['t']), 'il tratto tutto in pagina 1 è eliminato')
    ok(len(m['t']) == 2, 'restano 2 tratti (%d)' % len(m['t']))

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
