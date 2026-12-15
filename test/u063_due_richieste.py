"""U-063 (09/12): «ricordami di comprare il pane e ricordami di chiamare Luca domani» nel campo di Oggi diventava UN
promemoria con tutta la frase come titolo. Ora la frase con due richieste va all'assistente (riconoscimento locale, zero
token), che mostra due azioni separate; «Fai» crea due promemoria. Una richiesta sola resta immediata (invariato)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FRASE = 'ricordami di comprare il pane U063 e ricordami di chiamare Luca U063 domani'
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(viewport={'width': 360, 'height': 800}, bypass_csp=True).new_page(); errors = []
    pg.add_init_script(MASCOTTE_SPENTA)   # 15/12: il campo di Oggi c'è con la mascotte spenta
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => vai('oggi')"); pg.wait_for_selector('input.rapido')
    ok(pg.evaluate("(f) => !Assistente.eRapida(f)", FRASE), 'due richieste: non è un’aggiunta rapida')
    ok(pg.evaluate("() => Assistente.eRapida('ricordami di comprare il pane domani')"), 'una richiesta: resta rapida (invariato)')
    pg.locator('input.rapido').first.fill(FRASE); pg.locator('input.rapido').first.press('Enter')
    try: pg.locator('.foglio', has_text='Assistente').first.wait_for(timeout=8000); f = True
    except Exception: f = False
    ok(f, 'si apre il foglio dell’assistente')
    if f:
        testo = pg.locator('.foglio', has_text='Assistente').first.inner_text()
        ok('pane U063' in testo and 'Luca U063' in testo, 'il foglio mostra le due richieste (%s)' % testo.replace('\n', ' ')[:200])
        pg.locator('.foglio .btn-testo.forte', has_text='Fai').click()
        pg.wait_for_function("() => Stato.tutti('task').filter(t => t.titolo.includes('U063')).length >= 2", timeout=5000)
    t = pg.evaluate("() => Stato.tutti('task').filter(t => t.titolo.includes('U063')).map(t => [t.titolo, t.scadenza || ''])")
    ok(len(t) == 2, 'due promemoria separati (%s)' % t)
    ok(not any('pane' in x[0] and 'Luca' in x[0] for x in t), 'nessun promemoria con le due richieste nel titolo (%s)' % t)
    luca = [x for x in t if 'Luca' in x[0]]
    ok(luca and luca[0][1].startswith(pg.evaluate("ymd(piuGiorni(oggi(), 1))")), 'chiamare Luca: domani (%s)' % luca)
    pane = [x for x in t if 'pane' in x[0]]
    ok(pane and pane[0][1].startswith(pg.evaluate("ymd(oggi())")), 'comprare il pane, chiesto da Oggi senza data: scade oggi (%s)' % pane)
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-063: %d controlli falliti' % len(err) if err else 'TUTTO OK U-063')
raise SystemExit(1 if err else 0)
