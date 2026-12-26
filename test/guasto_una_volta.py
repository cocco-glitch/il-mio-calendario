"""26/12 (elenco 6g.1.bp): un guasto capitato UNA volta non deve restare fino alla riapertura dell'app.
1. Google: lo script d'accesso non arriva all'avvio. Tornata la rete la sync riparte da sola e «Accedi» funziona al secondo tocco; senza rete niente raffica; se arriva subito si chiede una volta sola.
Prima: «Impossibile caricare…» e «Sto caricando Google…» per tutta la sessione, 0 chiamate a Drive. Google e Drive finti."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa, artefatto
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
srv, BASE = servi(); URL = ruolo_url(BASE + 'index.html', 'owner')
GSI = "window.google = { accounts: { oauth2: { initTokenClient: () => ({ requestAccessToken() { setTimeout(() => this.callback({ access_token: 'finto', expires_in: 3600, scope: 'https://www.googleapis.com/auth/drive.file' }), 0); } }), hasGrantedAllScopes: () => true, revoke() {} } } };"
STATO = "s => Drive.stato.sync === s"
with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(giu):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 740}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); r = {'giu': giu, 'script': 0, 'drive': 0}
        def gsi(x): r['script'] += 1; x.abort() if r['giu'] else x.fulfill(body=GSI, content_type='text/javascript')
        def api(x): r['drive'] += 1; x.fulfill(json={'email': 'uno@example.com'} if 'userinfo' in x.request.url else {'files': []})
        ctx.route('https://accounts.google.com/**', gsi); ctx.route('https://www.googleapis.com/**', api); pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e)))
        with pg.expect_request('https://accounts.google.com/**'): pg.goto(URL)
        pg.wait_for_selector('.tabbar'); return ctx, pg, r
    TORNA = "() => { Drive.stato.email = 'uno@example.com'; window.dispatchEvent(new Event('online')); }"

    ctx, pg, r = pagina(True); pg.evaluate(TORNA); pg.wait_for_function(STATO, arg='errore'); n = r['script']
    pg.clock.install(); pg.evaluate("() => { for (let i = 0; i < 9; i++) Stato.salva({ id: 'tk-' + i, type: 'task', titolo: 'x', priorita: 0, fatto: false, updatedAt: Date.now() }); }"); pg.clock.run_for(4000); pg.wait_for_function(STATO, arg='errore'); pg.clock.run_for(120000)
    ok(r['script'] - n <= 1 and r['drive'] == 0, '1 senza rete: nove modifiche e due minuti = al più un tentativo (%d)' % (r['script'] - n))
    r['giu'] = False; pg.evaluate(TORNA); ok(attesa(pg.wait_for_function, STATO, arg='ok', timeout=15000) and r['drive'] > 0, '1 tornata la rete la sync riparte da sola, senza riaprire (%s)' % pg.evaluate('() => [Drive.stato.sync, Drive.stato.messaggio]')); ok(not pg.er, '1 nessun errore di pagina %s' % pg.er[:2]); ctx.close()

    ctx, pg, r = pagina(True); r['giu'] = False; pg.evaluate("() => { Drive.stato.email = 'uno@example.com'; Drive.login(); }"); attesa(pg.wait_for_function, '() => !!window.google', timeout=5000); pg.evaluate('() => Drive.login()')
    ok(attesa(pg.wait_for_function, STATO, arg='ok', timeout=15000), '1 «Accedi» entra al secondo tocco (%s)' % pg.evaluate('() => [Drive.stato.sync, Drive.stato.messaggio]')); ctx.close()

    ctx, pg, r = pagina(False); pg.evaluate(TORNA); pg.wait_for_function(STATO, arg='ok'); pg.evaluate("() => window.dispatchEvent(new Event('online'))"); pg.wait_for_function(STATO, arg='ok'); ok(r['script'] == 1, '1 con la rete buona lo script si chiede una volta sola (%d)' % r['script']); ctx.close()
    b.close()
srv.shutdown()
print('\nTUTTO OK' if not err else '\nFALLITI: %d\n%s' % (len(err), '\n'.join(err)))
sys.exit(1 if err else 0)
