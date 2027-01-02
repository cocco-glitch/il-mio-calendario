"""P0-3 dell'audit di solidità (17/12/2026): una sync chiesta mentre un'altra è in corso non va persa.
Prima (06-drive.ts, sincronizza): `if (inCorso) return;` scartava la richiesta. Una modifica fatta durante il caricamento
di dati.json (Stato.salva → programma → dopo 3 s sincronizza) restava solo sul dispositivo fino alla sync successiva,
che può non arrivare se si chiude l'app. Ora la richiesta lascia un segno («ancora») e la sync riparte appena finisce.
Drive finto (lo stesso di test/sync_bloccata.py) con il caricamento trattenuto a comando; orologio finto."""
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
      if (S.trattieni) await new Promise(r => { S.rilascia = r; });
      S.caricamenti = (S.caricamenti || 0) + 1;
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
    for _ in range(giri):
        if pg.evaluate(cond): return True
        pg.clock.run_for(100)
    raise AssertionError('non arriva: ' + cond + ' ' + str(pg.evaluate('[Drive.stato.sync, Drive.stato.messaggio]')))
SU_DRIVE = "id => { const f = Object.values(window.__drive.files).find(f => f.name === 'dati.json'); return !!f && JSON.parse(f.body).records.some(r => r.id === id); }"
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
    # 1. una modifica fa partire la sync; il caricamento di dati.json resta appeso
    pg.evaluate("window.__drive.trattieni = true; Stato.salva({ id: 'ev-p03-a', type: 'evento', updatedAt: Date.now(), titolo: 'Prima', inizio: '2026-12-20T09:00', fine: '2026-12-20T10:00' })")
    pg.clock.run_for(3500)
    aspetta(pg, "!!window.__drive.rilascia")
    ok(pg.evaluate("Drive.stato.sync") == 'incorso', 'sync in corso, caricamento trattenuto')
    # 2. durante il caricamento arriva una seconda modifica: la sua sync scatta mentre l'altra è in corso
    pg.evaluate("Stato.salva({ id: 'ev-p03-b', type: 'evento', updatedAt: Date.now(), titolo: 'Durante', inizio: '2026-12-21T09:00', fine: '2026-12-21T10:00' })")
    pg.clock.run_for(3500)
    # 3. il caricamento finisce: la prima modifica è su Drive, la seconda deve arrivare senza altri tocchi
    pg.evaluate("window.__drive.trattieni = false; window.__drive.rilascia(); window.__drive.rilascia = null")
    aspetta(pg, "Drive.stato.sync === 'ok'")
    ok(pg.evaluate(SU_DRIVE, 'ev-p03-a'), 'la prima modifica è su Drive')
    try:
        aspetta(pg, "(" + SU_DRIVE + ")('ev-p03-b')", giri=80)
        arrivata = True
    except AssertionError:
        arrivata = False
    ok(arrivata, 'la modifica fatta durante la sync arriva su Drive da sola (caricamenti: %s)' % pg.evaluate("window.__drive.caricamenti"))
    aspetta(pg, "Drive.stato.sync === 'ok'")
    # 4. niente sync in più quando non serve: senza modifiche nuove i caricamenti si fermano
    n = pg.evaluate("window.__drive.caricamenti")
    pg.clock.run_for(15000)
    ok(pg.evaluate("window.__drive.caricamenti") == n, 'senza modifiche nuove nessun caricamento in più (%d)' % n)
    b.close()
srv.shutdown()
print('ERRORI:' if err else 'TUTTO OK', *err, sep='\n'); sys.exit(1 if err else 0)
