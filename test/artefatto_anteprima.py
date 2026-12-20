"""20/12 (voce di B, segnalazione dell'utente): dentro Claude l'app si credeva «anteprima di prova» perché non trova il manifest
(08-viste.ts): in Altro › Dati diceva «Questa è l'anteprima di prova: i dati restano solo in questo browser» e bloccava «Esporta backup»,
cioè proprio la copia di sicurezza. Nell'artefatto non è un'anteprima: niente avviso e l'esportazione parte. Build artefatto, 360×780,
window.claude finto, 0 token. Controllo: nella PWA (con il manifest) resta uguale."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.abspath(os.path.join(QUI, '..'))
DIST = os.environ.get('IMC_TEST_DIST_ARTEFATTO', os.path.join(RAD, 'dist-artefatto'))
if not os.environ.get('IMC_TEST_DIST_ARTEFATTO'):
    assert os.system('cd "%s" && node build-artefatto.mjs >/dev/null' % RAD) == 0, 'build artefatto fallita'
srv, _ = servi(os.path.abspath(DIST))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': 360, 'height': 780}).new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.add_init_script("window.claude = { use: async () => null };")
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate("() => IN_ARTEFATTO && !document.querySelector('link[rel=\"manifest\"]')"), 'build artefatto: senza manifest (la condizione del guasto)')
    pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); UI.altroSez = 'dati'; vai('altro'); }")
    pg.wait_for_selector('text=Esporta backup')
    testo = pg.locator('main').inner_text()
    ok('anteprima di prova' not in testo, 'nessun «Questa è l\'anteprima di prova» nell\'artefatto')
    pg.evaluate("() => caricaChunk('backup.js', () => typeof Backup !== 'undefined').then(() => { window.__esp = 0; Backup.esporta = async () => { window.__esp++; }; })")
    pg.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove())")
    pg.get_by_role('button', name='Esporta backup').click()
    pg.wait_for_function("() => window.__esp > 0 || !!document.querySelector('#avvisi .avviso')", timeout=5000)
    av = pg.evaluate("() => [...document.querySelectorAll('#avvisi .avviso')].map(a => a.textContent).join(' | ')")
    ok(pg.evaluate("() => window.__esp") == 1 and 'anteprima' not in av, '«Esporta backup» parte nell\'artefatto (avvisi: «%s»)' % av)
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
