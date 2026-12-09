"""U-148: nella griglia (Giorno, Settimana) un evento con orari che dura più di 24 h sta nella fascia «giorno»
e ora dice da quando e fino a quando: «dalle 15:00» il primo giorno, «fino alle 10:00» l'ultimo, niente nei giorni in mezzo;
il title riporta tutto il periodo. Prima: solo il titolo, gli orari si perdevano. Un evento «tutto il giorno» resta senza orari.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CHIP = """t => [...document.querySelectorAll('.gr-fascia-col')].map(c => { const x = [...c.querySelectorAll('.mese-chip')].find(b => b.textContent.startsWith(t)); return x ? [x.textContent, x.title] : null; })"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for larg in (360, 1280):
        ctx = b.new_context(viewport={'width': larg, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pagina_err = []
        pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.clock.install(time='2026-12-09T09:00:00+01:00')   # mercoledì: la settimana va da lun 7 a dom 13
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.evaluate("""() => { Stato.salva({ id: 'u148-v', type: 'evento', updatedAt: 0, titolo: 'Viaggio', inizio: '2026-12-08T15:00', fine: '2026-12-10T10:00' }, true);
                              Stato.salva({ id: 'u148-g', type: 'evento', updatedAt: 0, titolo: 'Ferie', inizio: '2026-12-08T00:00', fine: '2026-12-09T23:59', tuttoIlGiorno: true }, true);
                              vai('cal', 'settimana', new Date(2026, 11, 9)); }""")
        pg.wait_for_function("() => [...document.querySelectorAll('.gr-fascia-col .mese-chip')].some(b => b.textContent.startsWith('Viaggio'))")
        c = pg.evaluate(CHIP, 'Viaggio')   # lun 7 … dom 13
        ok(c[0] is None and c[4] is None, '%d: «Viaggio» solo da martedì a giovedì (%s)' % (larg, [x and x[0] for x in c]))
        ok(c[1] and c[1][0].endswith('dalle 15:00'), '%d: martedì dice «dalle 15:00» (%s)' % (larg, c[1]))
        ok(c[2] and c[2][0] == 'Viaggio', '%d: mercoledì, giorno in mezzo, solo il titolo (%s)' % (larg, c[2]))
        ok(c[3] and c[3][0].endswith('fino alle 10:00'), '%d: giovedì dice «fino alle 10:00» (%s)' % (larg, c[3]))
        ok(c[2] and '15:00' in c[2][1] and '10:00' in c[2][1], '%d: il title ha tutto il periodo (%s)' % (larg, c[2] and c[2][1]))
        f = pg.evaluate(CHIP, 'Ferie')
        ok(f[1] and f[1][0] == 'Ferie' and f[1][1] == 'Ferie', '%d: «tutto il giorno» senza orari (%s)' % (larg, f[1]))
        pg.evaluate("() => vai('cal', 'giorno', new Date(2026, 11, 8))")
        pg.wait_for_function("() => [...document.querySelectorAll('.gr-fascia-col .mese-chip')].some(b => /dalle 15:00/.test(b.textContent))")
        vis = pg.evaluate("() => { const x = [...document.querySelectorAll('.gr-fascia-col .mese-chip')].find(b => b.textContent.startsWith('Viaggio')); const o = x.querySelector('.gr-ev-ora'); return o.getBoundingClientRect().right <= x.getBoundingClientRect().right + 1; }")
        ok(vis, '%d: nella vista Giorno l\'orario si vede per intero' % larg)
        ok(not pagina_err, '%d: nessun errore in pagina (%s)' % (larg, pagina_err[:2]))
        ctx.close()
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
