# «Sincronizzo…» infinito (16/12): la sync non deve mai restare gialla per sempre.
# Caso 1: token scaduto e rinnovo silenzioso di Google che non risponde (app installata su iPhone) → dopo il tempo massimo
#         «Tocca per accedere di nuovo», e la sync successiva riparte.
# Caso 2: Drive che non risponde a una lettura → dopo il tempo massimo stato offline, non «Sincronizzo…».
# Caso 3 (iPhone, 16/12): il tempo massimo non vale per lo scaricamento di un file (un PDF grande ci mette minuti): niente «Fetch is aborted».
import os, sys, json
from playwright.sync_api import sync_playwright
from comune import servi, attesa, gsi_pronto
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
FINTO = r"""
(() => {
  const S = window.__drive = { files: {}, next: 1, muto: false, appeso: false };
  window.google = { accounts: { oauth2: {
    // rinnovo silenzioso (prompt 'none') che non chiama mai né callback né error_callback quando __drive.muto
    // 19/12: l'app chiama initTokenClient solo dopo l'onload di gsi/client (precarica, accedi): il segnale per gsi_pronto()
    initTokenClient: (o) => (window.__gsiPronto = true, { requestAccessToken(p) { if (S.muto && p && p.prompt === 'none') return; setTimeout(() => this.callback({ access_token: 'tok', expires_in: 3600 }), 0); } }),
    revoke: (t, cb) => cb && cb(),
  } } };
  const risp = (obj, ct = 'application/json') => new Response(typeof obj === 'string' ? obj : JSON.stringify(obj), { status: 200, headers: { 'content-type': ct } });
  window.fetch = async (url, opz = {}) => {
    const u = new URL(url);
    if (u.searchParams.get('alt') === 'media' && S.lento) return new Promise((ok, ko) => { const s = opz.signal; if (s) s.addEventListener('abort', () => ko(s.reason || new DOMException('Fetch is aborted', 'AbortError'))); setTimeout(() => ok(new Response('%PDF-finto', { status: 200, headers: { 'content-type': 'application/pdf' } })), 120000); });
    if (S.appeso && !opz.body) return new Promise((_, ko) => { const s = opz.signal; if (s) s.addEventListener('abort', () => ko(s.reason || new DOMException('timeout', 'TimeoutError'))); });
    if (u.pathname.endsWith('/userinfo')) return risp({ email: 'proprietario@example.com' });
    const m = u.pathname.match(/\/files\/?([^/]*)$/); const id = m && m[1];
    if (u.pathname.startsWith('/upload/')) {
      const fd = opz.body; const meta = JSON.parse(await fd.get('metadata').text()); const testo = await fd.get('file').text();
      const fid = id || ('f' + S.next++);
      S.files[fid] = { ...(S.files[fid] || {}), id: fid, name: meta.name, parents: meta.parents || (S.files[fid] || {}).parents, body: testo, modifiedTime: new Date().toISOString(), version: String(S.next) };
      return risp({ id: fid, name: meta.name });
    }
    if (!id) {
      if (opz.method === 'POST') { const b = JSON.parse(opz.body); const fid = 'd' + S.next++; S.files[fid] = { id: fid, ...b }; return risp({ id: fid }); }
      const q = u.searchParams.get('q') || '';
      const nome = (q.match(/name = '([^']+)'/) || [])[1]; const parent = (q.match(/'([^']+)' in parents/) || [])[1];
      const cart = q.includes("mimeType = 'application/vnd.google-apps.folder'");
      return risp({ files: Object.values(S.files).filter(f => (!nome || f.name === nome) && (!parent || (f.parents || []).includes(parent)) && (!cart || f.mimeType === 'application/vnd.google-apps.folder')) });
    }
    if (u.searchParams.get('alt') === 'media') { const f = S.files[id]; return f ? risp(f.body) : new Response('nf', { status: 404 }); }
    if (opz.method === 'PATCH') return risp({ id });
    return risp({ id, ...S.files[id] });
  };
})();
"""
def aspetta(pg, cond, giri=100):
    # con l'orologio finto rAF è fermo: wait_for_function non controlla; si avanza a passi di 100 ms
    for _ in range(giri):
        if pg.evaluate(cond): return True
        pg.clock.run_for(100)
    raise AssertionError('non arriva: ' + cond + ' ' + str(pg.evaluate('[Drive.stato.sync, Drive.stato.messaggio]')))
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    ctx.route('**/accounts.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
    ctx.route('**/apis.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
    pg.add_init_script(FINTO)
    pg.clock.install()
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    ok(gsi_pronto(pg), 'la libreria Google (finta) è arrivata prima del login')
    pg.evaluate("Drive.login()")
    pg.clock.run_for(2000)
    ok(attesa(lambda: aspetta(pg, "Drive.stato.sync === 'ok'")), 'primo accesso: sincronizzato')

    # Caso 1: un'ora e più dopo il token è scaduto; Google non risponde al rinnovo silenzioso
    pg.evaluate("window.__drive.muto = true")
    pg.clock.fast_forward(3700 * 1000)
    pg.evaluate("void Drive.sincronizza()")
    pg.clock.run_for(500)
    ok(pg.evaluate("Drive.stato.sync") == 'incorso', 'rinnovo in corso: «Sincronizzo…»')
    pg.clock.fast_forward(30000); pg.clock.run_for(500)
    st = pg.evaluate("[Drive.stato.sync, Drive.stato.messaggio]")
    ok(st[0] == 'attesa' and 'accedere' in st[1], 'Google muto per 30 s → «Tocca per accedere di nuovo», non giallo infinito (%s)' % st)
    pg.evaluate("window.__drive.muto = false")
    pg.evaluate("void Drive.syncOra()")
    pg.clock.run_for(2000)
    ok(attesa(lambda: aspetta(pg, "Drive.stato.sync === 'ok'")), 'dopo il tocco la sync riparte e torna verde')

    # Caso 2: Drive non risponde a una lettura
    pg.evaluate("window.__drive.appeso = true")
    pg.evaluate("void Drive.sincronizza()")
    pg.clock.run_for(500)
    ok(pg.evaluate("Drive.stato.sync") == 'incorso', 'lettura appesa: «Sincronizzo…»')
    pg.clock.fast_forward(60000); pg.clock.run_for(500)
    st = pg.evaluate("[Drive.stato.sync, Drive.stato.messaggio]")
    ok(st[0] == 'offline', 'Drive muto per 60 s → stato offline con spiegazione (%s)' % st)
    pg.evaluate("window.__drive.appeso = false")
    pg.evaluate("void Drive.syncOra()")
    pg.clock.run_for(2000)
    ok(attesa(lambda: aspetta(pg, "Drive.stato.sync === 'ok'")), 'al ritorno di Drive la sync torna verde')

    # Caso 3: PDF grande, 2 minuti per scaricarlo
    pg.evaluate("window.__drive.lento = true; window.__pdf = null; void Drive.scaricaBlob('libro1').then(b => b.text()).then(t => window.__pdf = t, e => window.__pdf = 'ERRORE ' + e.message)")
    pg.clock.fast_forward(125000)
    aspetta(pg, "window.__pdf !== null")
    ok(pg.evaluate("window.__pdf") == '%PDF-finto', 'PDF scaricato in 2 minuti, senza interruzione (%s)' % pg.evaluate("window.__pdf"))
    b.close()
print('ERRORI:' if err else 'TUTTO OK', *err, sep='\n'); sys.exit(1 if err else 0)
