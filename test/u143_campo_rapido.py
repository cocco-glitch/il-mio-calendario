"""U-143 (09/12): il campo rapido (aggiunta rapida e assistente ✨) c'era in Oggi, Mese e Agenda ma non in Giorno e
Settimana; ✨ col campo vuoto non faceva nulla; a 360 px il segnaposto con l'esempio era tagliato. Ora: lo stesso campo
in tutte le viste del Calendario; ✨ a vuoto mette il cursore nel campo e mostra un esempio; segnaposto corto
(«Chiedi o aggiungi…») che sta intero, l'esempio compare sotto il campo quando è vuoto e attivo."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# il segnaposto sta nel campo? larghezza del testo (stesso font) contro lo spazio interno dell'input
INTERO = """() => { const i = document.querySelector('.rapido'), s = getComputedStyle(i), c = document.createElement('canvas').getContext('2d');
  c.font = s.fontWeight + ' ' + s.fontSize + ' ' + s.fontFamily;
  return c.measureText(i.placeholder).width <= i.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight); }"""

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800})
    pg.add_init_script(MASCOTTE_SPENTA)   # 15/12: il campo di Oggi c'è con la mascotte spenta
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    for v in ('giorno', 'settimana', 'mese', 'agenda'):
        pg.evaluate("(v) => vai('cal', v, oggi())", v)
        pg.wait_for_function("(v) => UI.vista === v && !!document.querySelector('.cal .rapido')", arg=v)
        ok(pg.locator('.cal .rapido').count() == 1 and pg.evaluate(INTERO), '%s: campo rapido presente, segnaposto intero a 360 px' % v)
    pg.evaluate("() => vai('cal', 'giorno', oggi())"); pg.wait_for_selector('.cal .rapido-ai')
    pg.locator('.cal .rapido-ai').click()
    ok(attesa(lambda: pg.wait_for_function("() => document.activeElement === document.querySelector('.cal .rapido') && /^Es\\./.test(document.querySelector('.cal .rapido-anteprima').textContent)")), '✨ a campo vuoto: cursore nel campo ed esempio sotto')
    pg.locator('.cal .rapido').fill('Dentista domani alle 15')
    t = pg.locator('.cal .rapido-anteprima').inner_text()
    ok('Dentista' in t and not t.startswith('Es.'), 'scrivendo, l’anteprima descrive cosa verrà creato (%s)' % t)
    pg.keyboard.press('Enter')
    ok(attesa(lambda: pg.wait_for_function("() => [...Stato.rec.values()].some(r => r.type === 'evento' && /Dentista/.test(r.titolo) && !r.deleted)")), 'Invio dal Giorno crea l’evento (stesso flusso di Oggi e Agenda)')
    pg.evaluate("() => vai('oggi')"); pg.wait_for_selector('.rapido')
    ok(pg.evaluate(INTERO), 'Oggi: segnaposto intero a 360 px')
    b.close()

print('U-143: %d controlli falliti' % len(err) if err else 'TUTTO OK U-143')
raise SystemExit(1 if err else 0)
