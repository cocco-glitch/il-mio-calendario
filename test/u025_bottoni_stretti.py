"""U-025: a 320 e 360 px i pulsanti in fila (.bottoni) non tagliano più il testo: se non ci stanno, la riga va a capo.
Prima: `.btn` ha overflow:hidden, quindi come elemento flex si stringeva fino a 0 e tagliava («Seleziona» a 95 px negli Appunti;
a 320 px anche «＋ Nuovo appunto», «⤓ Importa» e i tre «Incolla chiave» di Studio e AI). E nessuna pagina scorre in orizzontale.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

TAGLIATI = """() => [...document.querySelectorAll('.bottoni > .btn')].filter(b => b.getClientRects().length && b.scrollWidth > b.clientWidth + 1)
  .map(b => b.textContent.trim() + ' (' + Math.round(b.getBoundingClientRect().width) + ' px)')"""
LARGA = "() => document.documentElement.scrollWidth > innerWidth + 1"
SCHERMI = [('Oggi', "vai('oggi')"), ('Studio', "vai('studio')"), ('Appunti', "vai('appunti')"), ('Biblioteca', "vai('biblioteca')"),
           ('Altro › Studio e AI', "UI.altroSez = 'studio'; vai('altro')"), ('Altro › Dati e backup', "UI.altroSez = 'dati'; vai('altro')"),
           ('Altro › Calendario e notifiche', "UI.altroSez = 'calendario'; vai('altro')")]

with sync_playwright() as p:
    b = p.chromium.launch()
    for larg in (320, 360):
        ctx = b.new_context(viewport={'width': larg, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pagina_err = []
        pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        for n, js in SCHERMI:
            pg.evaluate("() => { document.querySelectorAll('dialog').forEach(d => d.remove()); " + js + "; }")
            pg.wait_for_function("() => document.querySelector('main') && document.querySelector('main').children.length > 0")
            pg.evaluate("() => document.querySelectorAll('main details').forEach(d => d.open = true)")
            t = pg.evaluate(TAGLIATI)
            ok(not t, '%d · %s: nessun pulsante con il testo tagliato (%s)' % (larg, n, t[:3]))
            ok(not pg.evaluate(LARGA), '%d · %s: la pagina non scorre in orizzontale' % (larg, n))
        # Appunti: i pulsanti restano interi (TAGLIATI); dal 14/12 a 360 px stanno su una riga («＋ Appunto» · «＋ Mappa» · ⋯, rifinitura ⭐)
        pg.evaluate("() => { document.querySelectorAll('dialog').forEach(d => d.remove()); vai('appunti'); }")
        pg.wait_for_selector('main .bottoni .btn')
        righe = pg.evaluate("() => new Set([...document.querySelector('main .bottoni').children].filter(b => b.getClientRects().length).map(b => Math.round(b.getBoundingClientRect().top))).size")
        ok(righe == 1 if larg >= 360 else righe >= 1, '%d · Appunti: i pulsanti su %d righe, interi (una a 360 px)' % (larg, righe))
        ok(not pagina_err, '%d: nessun errore in pagina (%s)' % (larg, pagina_err[:2]))
        ctx.close()
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
