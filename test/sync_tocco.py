# Sincronizzazione con Google «una volta per tutte», lato app (16/12, registro dell'utente da iPhone, PWA v0.90.0):
# A «ReferenceError: Can't find variable: google»: la libreria di Google era già nella pagina come <script> (precarica) ma non
#   ancora caricata; script() la dava per pronta → sync in errore. Ora si aspetta il caricamento vero.
# B «Failed to open popup window»: nella PWA su iPhone il rinnovo silenzioso del token (1 ora) senza un tocco viene bloccato →
#   pallino giallo «Tocca per accedere». Ora il primo tocco qualsiasi nell'app rinnova il token e la sync riparte da sola.
# O1 (21/12): quel tocco lo dice a parole, «Riapro l’accesso a Google…», perché la finestra di Google non arrivi muta.
# Servizi simulati: Google Identity (rinnovo riuscito solo con un gesto dell'utente, come su iPhone), Drive (fetch finto di sync_bloccata).
import os, re, sys
from playwright.sync_api import sync_playwright
from comune import servi, attesa
QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.join(QUI, '..', 'dist'))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
FINTO = re.search(r'FINTO = r"""(.*?)"""', open(os.path.join(QUI, 'sync_bloccata.py'), encoding='utf-8').read(), re.S).group(1)
# Google arriva solo dallo script (non nell'init): il rinnovo silenzioso riesce solo dentro un gesto dell'utente
FINTO = FINTO.replace('window.google = {', "window.__gis = []; window.__gesto = false; addEventListener('pointerdown', () => { __gesto = true; setTimeout(() => __gesto = false, 0); }, true); window.__GOOGLE = () => window.google = {", 1).replace(
    "{ requestAccessToken(p) { if (S.muto && p && p.prompt === 'none') return;",
    "{ requestAccessToken(p) { __gis.push([p && p.prompt, __gesto]);"
    " if (p && p.prompt === 'none' && !__gesto) return setTimeout(() => this.error_callback && this.error_callback({ type: 'popup_failed_to_open' }), 0);")
assert '__GOOGLE' in FINTO and '__gis.push' in FINTO
in_sospeso = []
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    lento = {'v': False}
    def gis(r):
        if lento['v']: in_sospeso.append(r)
        else: r.fulfill(status=200, content_type='application/javascript', body='window.__GOOGLE()')
    ctx.route('**/accounts.google.com/**', gis)
    ctx.route('**/apis.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
    pg.add_init_script(FINTO)
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => (typeof google !== 'undefined')")
    pg.click('body', position={'x': 180, 'y': 5})   # tocco: il popup dell'accesso è permesso
    pg.evaluate("Drive.login()")
    ok(attesa(lambda: pg.wait_for_function("() => (Drive.stato.sync === 'ok')", timeout=15000)), 'primo accesso: sincronizzato')

    # A: riapertura dell'app con la libreria di Google ancora in arrivo
    lento['v'] = True
    pg.reload(wait_until='domcontentloaded'); pg.wait_for_selector('.tabbar')
    pg.evaluate("void Drive.sincronizza()")
    pg.wait_for_function("() => (Drive.stato.sync === 'incorso' && typeof google === 'undefined')")   # sync partita, libreria ancora in arrivo
    for r in in_sospeso: r.fulfill(status=200, content_type='application/javascript', body='window.__GOOGLE()')
    lento['v'] = False
    pg.wait_for_function("() => (Drive.stato.sync !== 'incorso')", timeout=30000)
    errori = pg.evaluate("localStorage.getItem('imc-errori') || ''")
    ok('google' not in errori or 'ReferenceError' not in errori, 'A libreria Google in arrivo: nessun «ReferenceError: google» (%s)' % errori[-200:])
    st = pg.evaluate("[Drive.stato.sync, Drive.stato.messaggio]")
    ok(st[0] == 'attesa' and 'accedere' in st[1], 'A senza tocco il rinnovo silenzioso è bloccato come su iPhone → «Tocca per accedere» (%s)' % st)

    # B: un tocco qualsiasi nell'app (non sul pallino) rinnova il token e la sync torna verde da sola
    n = pg.evaluate("__gis.length")
    pg.mouse.click(180, 400)
    attesa(lambda: pg.wait_for_function("() => (Drive.stato.sync === 'ok')", timeout=10000))
    st = pg.evaluate("[Drive.stato.sync, Drive.stato.messaggio]")
    nuovi = pg.evaluate("__gis.slice(%d)" % n)
    ok(st[0] == 'ok', 'B primo tocco nell\'app: token rinnovato, pallino verde (%s, chiamate %s)' % (st, nuovi))
    ok(any(x == ['none', True] for x in nuovi) and not any(x[0] != 'none' for x in nuovi), 'B rinnovo silenzioso dentro il gesto, nessuna finestra di scelta account (%s)' % nuovi)
    # O1 (21/12, occhio analitico di C, ok utente via B): la finestra di Google che si apre da sola al tocco è spiegata a parole
    AV = "() => [...document.querySelectorAll('#avvisi .avviso')].map(a => a.dataset.testo)"
    ok(any('Riapro l’accesso a Google' in t for t in pg.evaluate(AV)), 'O1 il tocco che rinnova l\'accesso lo dice: «Riapro l’accesso a Google…» (%s)' % pg.evaluate(AV))
    sopra = pg.evaluate("() => { const d = [...document.querySelectorAll('dialog[open]')].pop(); const a = document.querySelector('#avvisi'); return !d || d.contains(a); }")
    ok(sopra, 'O1 se il tocco apre un dialogo, l\'avviso sta dentro il dialogo, non sotto la sfocatura')
    pg.evaluate("() => { document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove()); document.querySelectorAll('dialog[open]').forEach(d => d.close()); }")
    # un secondo tocco col token valido non rinnova di nuovo
    n = pg.evaluate("__gis.length"); pg.mouse.click(180, 400)   # il rinnovo partirebbe dentro il tocco: già finito alla domanda dopo
    ok(pg.evaluate("__gis.length") == n, 'B con il token valido i tocchi non chiamano Google')
    ok(not any('Riapro' in t for t in pg.evaluate(AV)), 'O1 con il token valido nessun avviso di accesso (%s)' % pg.evaluate(AV))
    b.close()
srv.shutdown()
print('ERRORI:' if err else 'TUTTO OK', *err, sep='\n'); sys.exit(1 if err else 0)
