"""U-114 (09/12): in Aspetto il campione blu #2f6bea non cambiava colore (all'avvio la migrazione lo riporta al
predefinito #0f6e78) e, con l'accento predefinito, nessun campione risultava attivo; il preset «Predefinito»
salvava il vecchio #6c8cff. Ora ogni campione cambia davvero l'accento e quello in uso è segnato."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
ACC = "() => getComputedStyle(document.documentElement).getPropertyValue('--accento').trim().toLowerCase()"
ATT = "() => [...document.querySelectorAll('button.campione.attivo')].map(b => b.getAttribute('aria-label'))"

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': 360, 'height': 800}).new_page()
    pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { UI.altroSez = 'aspetto'; vai('altro'); }"); pg.wait_for_selector('details.personalizza')
    pg.evaluate("() => { document.querySelector('details.personalizza').open = true; document.querySelectorAll('details.pers-gruppo').forEach(d => d.open = true); }")
    pg.wait_for_selector('button.campione')
    ok(pg.evaluate(ATT) == ['Accento #0f6e78'], 'con l\'accento predefinito il suo campione è attivo: %s' % pg.evaluate(ATT))
    # ogni campione cambia davvero l'accento
    fermi = []
    for lab in pg.evaluate("() => [...document.querySelectorAll('button.campione')].map(b => b.getAttribute('aria-label'))"):
        c = lab.split()[-1]
        pg.locator('button.campione[aria-label="%s"]' % lab).click()
        pg.wait_for_function("(c) => document.querySelector('button.campione.attivo')?.getAttribute('aria-label') === 'Accento ' + c", arg=c, timeout=3000)
        pg.reload(); pg.wait_for_selector('.tabbar')
        if pg.evaluate(ACC) != c: fermi.append('%s→%s' % (c, pg.evaluate(ACC)))
        pg.evaluate("() => { UI.altroSez = 'aspetto'; vai('altro'); }"); pg.wait_for_selector('details.personalizza')
        pg.evaluate("() => { document.querySelector('details.personalizza').open = true; document.querySelectorAll('details.pers-gruppo').forEach(d => d.open = true); }"); pg.wait_for_selector('button.campione')
    ok(not fermi, 'ogni campione resta come accento anche dopo il riavvio: %s' % fermi)
    # preset «Predefinito»: accento del predefinito vero
    ok(pg.evaluate("PRESET_BASE.find(x => x.nome === 'Predefinito').valori.accento") == '#0f6e78', 'il preset «Predefinito» usa #0f6e78')
    ok(not js, 'nessun errore JS: %s' % js[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
