"""P0-4 dell'audit di solidità (17/12/2026): un record che l'app non sa usare non sparisce da Drive.
Prima: riparaRec scartava un record con id e tipo validi ma contenuto inutilizzabile (per esempio un evento senza date,
scritto da un'altra versione o dall'artefatto); la sync successiva riscriveva dati.json con Stato.esporta() senza di lui,
cioè lo cancellava anche da Drive, senza avviso. Ora resta fuori dalle viste ma si conserva (Stato.esportaTutto) e si
riscrive su Drive e nel backup. Drive finto di test/sync_bloccata.py, orologio finto."""
import os, sys, json
from playwright.sync_api import sync_playwright
from comune import servi, gsi_pronto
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
# dati.json già su Drive (scritto da un altro dispositivo) con un evento senza date e un tipo che questa versione non conosce
# dati.json su Drive riscritto da un altro dispositivo: un evento buono e uno senza date (formato di un'altra versione)
SEME = r"""() => {
  const S = window.__drive, f = Object.values(S.files).find(f => f.name === 'dati.json'), j = JSON.parse(f.body);
  j.records.push({ id: 'ev-buono', type: 'evento', updatedAt: 1000, titolo: 'Buono', inizio: '2026-12-18T09:00', fine: '2026-12-18T10:00' },
                 { id: 'ev-senza-date', type: 'evento', updatedAt: 1000, titolo: 'Scritto da un\'altra versione', quando: { giorno: 18 } });
  f.body = JSON.stringify(j); f.version = String(++S.next); f.modifiedTime = new Date(Date.now() + 1000).toISOString();
}"""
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
    aspetta(pg, "Drive.stato.sync === 'ok'")
    pg.evaluate(SEME)
    pg.evaluate("void Drive.syncOra()"); pg.clock.run_for(500)
    aspetta(pg, "Drive.stato.sync === 'ok' && Stato.esiste('ev-buono')")
    ok(pg.evaluate("Stato.esiste('ev-buono') && !Stato.esiste('ev-senza-date')"), 'il record buono entra nelle viste, quello senza date no')
    ok(pg.evaluate("Stato.opachi") == 1, 'un record messo da parte (Stato.opachi = %s)' % pg.evaluate("Stato.opachi"))
    # una modifica qui fa riscrivere dati.json
    pg.evaluate("Stato.salva({ id: 'ev-p04-nuovo', type: 'evento', updatedAt: Date.now(), titolo: 'Nuovo', inizio: '2026-12-19T09:00', fine: '2026-12-19T10:00' })")
    pg.clock.run_for(3500)
    aspetta(pg, "(" + SU_DRIVE + ")('ev-p04-nuovo')")
    ok(pg.evaluate(SU_DRIVE, 'ev-p04-nuovo'), 'la modifica di qui è su Drive')
    ok(pg.evaluate(SU_DRIVE, 'ev-senza-date'), 'il record senza date è ancora su Drive dopo la riscrittura')
    ok(pg.evaluate(SU_DRIVE, 'ev-buono'), 'il record buono è ancora su Drive')
    # anche il backup lo contiene (scaricaDati usa esportaTutto); le viste e Google Calendar no (esporta)
    ok(pg.evaluate("Stato.esportaTutto().some(r => r.id === 'ev-senza-date') && !Stato.esporta().some(r => r.id === 'ev-senza-date')"), 'esportaTutto lo include, esporta (viste, Google Calendar) no')
    # C-18 (22/12, caccia ai difetti): un evento che qui c'è, riscritto altrove in una versione più nuova che questa app non sa leggere
    pg.evaluate(r'''() => { const S = window.__drive, f = Object.values(S.files).find(f => f.name === 'dati.json'), j = JSON.parse(f.body), r = j.records.find(r => r.id === 'ev-buono');
      r.titolo = 'Buono, versione nuova'; r.updatedAt += 5000; delete r.inizio; delete r.fine; f.body = JSON.stringify(j); f.version = String(++S.next); f.modifiedTime = new Date(Date.now() + 1000).toISOString(); }''')
    pg.evaluate("void Drive.syncOra()"); pg.clock.run_for(500); aspetta(pg, "Drive.stato.sync === 'ok' && Stato.esportaTutto().some(r => r.titolo === 'Buono, versione nuova')")
    pg.evaluate("Stato.salva({ id: 'ev-c18', type: 'evento', updatedAt: Date.now(), titolo: 'Altro', inizio: '2026-12-20T09:00', fine: '2026-12-20T10:00' })"); pg.clock.run_for(3500); aspetta(pg, "(" + SU_DRIVE + ")('ev-c18')")
    t = pg.evaluate("() => JSON.parse(Object.values(window.__drive.files).find(f => f.name === 'dati.json').body).records.filter(r => r.id === 'ev-buono').map(r => r.titolo)")
    ok(t == ['Buono, versione nuova'], 'su Drive resta la versione più nuova, una sola volta: %r' % t)
    ok(pg.evaluate("Stato.rec.get('ev-buono').titolo") == 'Buono', 'qui si continua a vedere quella leggibile')
    pg.evaluate("() => vai('cal', 'agenda')"); pg.clock.run_for(500)
    ok(not pg.evaluate("document.body.innerText.includes('Scritto da un')"), 'il record senza date non compare in Agenda')
    b.close()
srv.shutdown()
print('ERRORI:' if err else 'TUTTO OK', *err, sep='\n'); sys.exit(1 if err else 0)
