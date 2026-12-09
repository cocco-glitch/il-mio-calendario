"""U-144 (09/12): senza il «nuovo aspetto» (pilota) il tasto Indietro del telefono chiudeva l'app al primo tocco,
anche dentro una sotto-pagina o con un foglio aperto. Ora Indietro chiude il foglio in cima, poi risale di una
pagina («‹ …»), poi torna a Oggi; da Oggi avvisa e al secondo Indietro esce."""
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
DOVE_JS = "() => [UI.scheda, UI.altroSez || '', document.querySelectorAll('dialog[open]').length]"

def dove(pg):
    return pg.evaluate(DOVE_JS) if pg.url.startswith('http://127') else ['uscita: ' + pg.url[:30]]

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto('about:blank'); pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { UI.altroSez = 'dati'; vai('altro'); }"); pg.wait_for_selector('button:has-text("Esporta backup")')
    # un foglio aperto: Indietro lo chiude e resta nella pagina
    pg.evaluate("() => { chiedi('Prova?', [{ testo: 'Sì', valore: 's' }]); }"); pg.wait_for_selector('dialog[open]')
    pg.go_back(wait_until='commit')
    try: pg.wait_for_function("() => !document.querySelector('dialog[open]')", timeout=3000)
    except Exception: pass
    ok(dove(pg)[:3] == ['altro', 'dati', 0], 'Indietro con un foglio aperto: chiude il foglio, resta in Altro › Dati (%s)' % dove(pg))
    pg.go_back(wait_until='commit')
    try: pg.wait_for_function("() => !UI.altroSez", timeout=3000)
    except Exception: pass
    ok(pg.url.startswith(URL.split('?')[0]) and dove(pg)[:2] == ['altro', ''], 'Indietro in una sotto-pagina: risale ad Altro (%s)' % dove(pg))
    if pg.url.startswith('http://127'):
        pg.go_back(wait_until='commit')
        try: pg.wait_for_function("() => UI.scheda === 'oggi'", timeout=3000)
        except Exception: pass
        ok(pg.url.startswith('http://127') and dove(pg)[0] == 'oggi', 'Indietro da Altro: torna a Oggi, l\'app resta aperta')
        pg.go_back(wait_until='commit')
        try: pg.wait_for_function("() => [...document.querySelectorAll('#avvisi .avviso')].some(a => /Ancora Indietro per uscire/.test(a.textContent))", timeout=3000); av = True
        except Exception: av = False
        ok(av and pg.url.startswith('http://127'), 'da Oggi il primo Indietro avvisa «Ancora Indietro per uscire»')
        pg.go_back(wait_until='commit'); pg.wait_for_url('about:blank', timeout=5000)
        ok(pg.url == 'about:blank', 'il secondo Indietro esce dall\'app (%s)' % pg.url[:40])
    ok(not js, 'nessun errore JS: %s' % js[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
