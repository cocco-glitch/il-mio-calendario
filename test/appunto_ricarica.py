"""Bug segnalato in v0.80.0: ricaricando la pagina a metà scrittura, l'appunto perdeva l'ultima frase.
pagehide chiama già il salvataggio (U-006), ma la scrittura IndexedDB partita mentre la pagina si scarica può non arrivare
a oncomplete: la prova vera è ricaricare e rileggere dall'archivio, non da Stato in memoria (com'era in ondata0_dati)."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

srv, BASE = servi()
URL = BASE + 'index.html'
err, fallimenti = [], 0
def ok(c, m):
    global fallimenti
    print(('  ok  ' if c else '  FAIL ') + m)
    if not c: fallimenti += 1

with sync_playwright() as p:
    ctx = p.chromium.launch().new_context(viewport={'width': 360, 'height': 780}, locale='it-IT')
    chiudi_rete(ctx)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    persi = []
    for i in range(6):
        pg.evaluate("() => { vai('appunti'); apriAppunto(); }"); pg.wait_for_selector('.appunto-testo')
        frase = 'Prova %d: il glomerulo filtra il plasma' % i
        pg.locator('.appunto-testo').fill('Titolo %d\n' % i); pg.locator('.appunto-testo').press('End')
        pg.keyboard.type(frase)                  # l'ultima frase, scritta meno di 1,5 s prima della ricarica
        pg.reload(); pg.wait_for_selector('.tabbar')
        pg.wait_for_function("() => typeof Stato !== 'undefined' && Stato.tutti('appunto').length >= 0")
        testi = pg.evaluate("() => Stato.tutti('appunto').map(a => a.testo)")
        if not any(frase in t for t in testi): persi.append(i)
    ok(not persi, 'dopo la ricarica immediata l’ultima frase c’è in tutti i 6 giri (persa nei giri %s)' % persi)
    n = pg.evaluate("() => Stato.tutti('appunto').length")
    ok(n == 6, 'un appunto per giro, nessun doppione: %d' % n)
    ok(pg.evaluate("() => Stato.nonSalvati") == 0, 'nessuna modifica rimasta in attesa dopo il riassorbimento')
    ok(not err, 'nessun errore JS: %s' % err[:3])
srv.shutdown()
print('TUTTO OK' if not fallimenti else 'FALLITI: %d' % fallimenti)   # tutti.sh riconosce il verde da «TUTTO OK»
sys.exit(1 if fallimenti else 0)
