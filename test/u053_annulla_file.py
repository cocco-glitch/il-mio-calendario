"""U-053, parte del difetto: «📦 Importa .imcpack» apriva la scelta del file con una promessa che si risolveva solo con un
file scelto. Annullando, la promessa restava aperta per sempre e l'input nascosto restava nella pagina (uno in più a ogni
tentativo). Ora l'evento «cancel» chiude la promessa con nessun file e toglie l'input.
Non fatto (M, decisione di interfaccia): il selettore unico «Dispositivo · Drive» per .ics, backup e .imcpack.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# il selettore del sistema non si apre in un browser senza schermo: qui il «clic» su un input file simula l'annullamento
ANNULLA = """() => { HTMLInputElement.prototype.click = function () { if (this.type === 'file') setTimeout(() => this.dispatchEvent(new Event('cancel')), 50); }; }"""
INPUT = "() => [...document.querySelectorAll('body > input[type=file]')].filter(i => i.style.display === 'none').length"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    prima = pg.evaluate(INPUT)
    pg.evaluate(ANNULLA)
    pg.evaluate("() => { window.__fatti = 0; for (let k = 0; k < 3; k++) Dominio.importaDaFile().then(() => __fatti++); }")
    try:
        pg.wait_for_function("() => window.__fatti === 3", timeout=5000); chiuse = True
    except Exception:
        chiuse = False
    ok(chiuse, 'tre scelte annullate: tutte e tre le importazioni finiscono (%s)' % pg.evaluate("window.__fatti"))
    ok(pg.evaluate(INPUT) == prima, 'nessun input file rimasto nella pagina (%d prima, %d dopo)' % (prima, pg.evaluate(INPUT)))
    ok(pg.locator('.avviso', has_text='Pacchetto:').count() == 0, 'nessun avviso d\'errore dopo l\'annullamento')

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
