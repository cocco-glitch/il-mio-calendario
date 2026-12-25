"""R22 U-182 (08/12): la sincronizzazione scaricava e riuniva tutto dati.json a ogni modifica, anche quando su Drive
non era cambiato nulla dall'ultimo sync. Ora, se la firma (version + modifiedTime) è quella lasciata dall'ultimo sync
riuscito, niente download né unione: si carica solo se qui c'è qualcosa di più nuovo.
Controlli (finto Drive come v049_versione, con version e modifiedTime anche nella risposta del caricamento):
1. primo sync completo; secondo sync senza modifiche: nessun download, nessun caricamento;
2. modifica locale: nessun download, un caricamento, e la modifica è su Drive;
3. un altro dispositivo scrive: firma cambiata → download e unione (il suo record arriva qui);
4. record spariti da questo dispositivo (togliLocale): sync completo, il record torna da Drive;
5. backup del giorno non ancora fatto: sync completo e backup creato;
6. risposta di caricamento senza version: il sync dopo è completo (nessuna firma inventata);
7. cambio account (logout, o un'altra scheda che cambia l'account dei dati locali): la scorciatoia si azzera; nel secondo
   caso cartelle e dati.json si ritrovano (prima nascevano un dati.json doppio e un backup nella radice di Drive)."""
import os, sys, http.server, json
from playwright.sync_api import sync_playwright
from comune import servi
RADICE = os.environ.get('IMC_TEST_DIST', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist'))
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FINTO = r"""
(() => {
  const S = window.__drive = { files: {}, next: 1, log: [], hook: null, ...JSON.parse(sessionStorage.drive || '{}') };
  addEventListener('pagehide', () => { sessionStorage.drive = JSON.stringify({ files: S.files, next: S.next }); });   // il Drive finto resta anche se la pagina si ricarica (7a)
  window.google = { accounts: { oauth2: {
    initTokenClient: (o) => ({ requestAccessToken(p) { setTimeout(() => this.callback({ access_token: 'tok', expires_in: 3600 }), 0); } }),
    revoke: (t, cb) => cb && cb(),
  } } };
  const risp = (obj, ct = 'application/json') => new Response(typeof obj === 'string' ? obj : JSON.stringify(obj), { status: 200, headers: { 'content-type': ct } });
  let orologio = Date.parse('2026-11-18T10:00:00Z');
  S.tocca = (f, body) => { f.body = body; f.version = (f.version || 0) + 1; f.modifiedTime = new Date(orologio += 1000).toISOString(); };
  window.fetch = async (url, opz = {}) => {
    const u = new URL(url); S.log.push((opz.method || 'GET') + ' ' + u.pathname + u.search);
    if (u.pathname.endsWith('/userinfo')) return risp({ email: 'cocco.haloa@gmail.com' });
    const m = u.pathname.match(/\/files\/?([^/]*)$/);
    const id = m && m[1];
    if (u.pathname.startsWith('/upload/')) {
      const fd = opz.body; const meta = JSON.parse(await fd.get('metadata').text()); const file = fd.get('file');
      const fid = id || ('f' + S.next++);
      S.files[fid] = { ...(S.files[fid] || {}), id: fid, name: meta.name, parents: meta.parents || (S.files[fid] || {}).parents, mimeType: file.type };
      S.tocca(S.files[fid], await file.text());
      const f = S.files[fid];
      return risp(S.senzaVersione ? { id: fid, name: meta.name } : { id: fid, name: meta.name, version: String(f.version), modifiedTime: f.modifiedTime });
    }
    if (!id) {
      if (opz.method === 'POST') { const b = JSON.parse(opz.body); const fid = 'd' + S.next++; S.files[fid] = { id: fid, ...b }; return risp({ id: fid }); }
      const q = u.searchParams.get('q') || '';
      const nome = (q.match(/name = '([^']+)'/) || [])[1]; const parent = (q.match(/'([^']+)' in parents/) || [])[1];
      const contiene = (q.match(/name contains '([^']+)'/) || [])[1];
      const cart = q.includes("mimeType = 'application/vnd.google-apps.folder'");
      return risp({ files: Object.values(S.files).filter(f => (!nome || f.name === nome) && (!parent || (f.parents || []).includes(parent)) && (!cart || f.mimeType === 'application/vnd.google-apps.folder') && (!contiene || f.name.includes(contiene))) });
    }
    if (u.searchParams.get('alt') === 'media') { const f = S.files[id]; return f ? risp(f.body) : new Response('nf', { status: 404 }); }
    if (opz.method === 'PATCH') { const f = S.files[id]; const add = u.searchParams.get('addParents'), rem = u.searchParams.get('removeParents'); if (add) f.parents = (f.parents || []).filter(p => p !== rem).concat([add]); return risp({ id }); }
    if ((u.searchParams.get('fields') || '').includes('version') && S.hook) S.hook(S.files[id]);
    const f = S.files[id]; return risp({ id, version: String(f.version || 0), modifiedTime: f.modifiedTime });
  };
})();
"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    ctx.route('**/accounts.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='//'))
    ctx.route('**/apis.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='//'))
    pg.add_init_script(FINTO)
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("Stato.salva({id:'t0',type:'task',updatedAt:0,titolo:'primo',priorita:0,fatto:false})")
    pg.evaluate("new Promise(r => setTimeout(() => { Drive.login(); r(); }, 300))")
    pg.wait_for_function("() => (Drive.stato.sync === 'ok')", timeout=10000)
    J = "(() => Object.values(window.__drive.files).find(f => f.name === 'dati.json'))()"
    # gli id di dati.json si rileggono ogni volta (dopo lo svuotamento del punto 7 il file può cambiare id)
    conta = lambda: pg.evaluate("""() => { const L = window.__drive.log, ids = Object.values(window.__drive.files).filter(f => f.name === 'dati.json').map(f => f.id);
      const di = l => ids.some(id => l.includes('/files/' + id + '?') || l.endsWith('/files/' + id));
      return { giu: L.filter(l => l.includes('alt=media') && di(l)).length, su: L.filter(l => l.startsWith('PATCH /upload') && di(l)).length,
        backup: L.filter(l => l.startsWith('POST /upload')).length }; }""")
    sincr = "async () => { window.__drive.log = []; await Drive.sincronizza(false); }"
    ids_drive = lambda: {r['id'] for r in json.loads(pg.evaluate(J)['body'])['records']}

    # 1. il login ha già fatto il primo sync completo; ora niente è cambiato
    pg.evaluate(sincr); c = conta()
    ok(c == {'giu': 0, 'su': 0, 'backup': 0} and pg.evaluate("Drive.stato.sync") == 'ok', '1: nulla cambiato: nessun download, nessun caricamento (%s)' % c)

    # 2. modifica locale
    pg.evaluate("Stato.salva({id:'t1',type:'task',updatedAt:0,titolo:'mio',priorita:0,fatto:false})")
    pg.evaluate(sincr); c = conta()
    ok(c['giu'] == 0 and c['su'] == 1 and 't1' in ids_drive(), '2: modifica locale: nessun download, un caricamento, è su Drive (%s)' % c)
    pg.evaluate(sincr); c = conta()
    ok(c['giu'] == 0 and c['su'] == 0, '2: subito dopo il mio caricamento la firma è quella nota (%s)' % c)

    # 3. un altro dispositivo scrive
    pg.evaluate("""() => { const f = Object.values(window.__drive.files).find(f => f.name === 'dati.json'); const j = JSON.parse(f.body);
      j.records.push({ id: 'altro', type: 'task', updatedAt: Date.now(), titolo: "dall'altro", priorita: 0, fatto: false }); window.__drive.tocca(f, JSON.stringify(j)); }""")
    pg.evaluate(sincr); c = conta()
    ok(c['giu'] == 1 and c['su'] == 0 and pg.evaluate("!!Stato.prendi('altro')"), '3: Drive cambiato da un altro: scaricato e unito (%s)' % c)
    pg.evaluate(sincr); c = conta()
    ok(c['giu'] == 0 and c['su'] == 0, '3: dopo l\'unione la nuova firma è nota (%s)' % c)

    # 4. record tolti da questo dispositivo
    pg.evaluate("() => Stato.togliLocale(['altro'])")
    pg.evaluate(sincr); c = conta()
    ok(c['giu'] == 1 and pg.evaluate("!!Stato.prendi('altro')"), '4: record spariti qui: sync completo, il record torna (%s)' % c)

    # 5. backup del giorno da fare
    pg.evaluate("() => { localStorage.removeItem('imc-ultimoBackup'); for (const f of Object.values(window.__drive.files)) if (/^dati-\\d/.test(f.name)) f.name = 'dati-2000-01-01.json'; }")
    pg.evaluate("Stato.salva({id:'t2',type:'task',updatedAt:0,titolo:'mio 2',priorita:0,fatto:false})")
    pg.evaluate(sincr); c = conta()
    ok(c['giu'] == 1 and c['su'] == 1 and c['backup'] == 1, '5: backup di oggi da fare: sync completo e backup creato (%s)' % c)

    # 6. caricamento senza version nella risposta
    pg.evaluate("() => { window.__drive.senzaVersione = true; }")
    pg.evaluate("Stato.salva({id:'t3',type:'task',updatedAt:0,titolo:'mio 3',priorita:0,fatto:false})")
    pg.evaluate(sincr)
    pg.evaluate(sincr); c = conta()
    ok(c['giu'] == 1 and c['su'] == 0, '6: risposta senza version: il sync dopo è completo (%s)' % c)
    pg.evaluate("() => { window.__drive.senzaVersione = false; }")
    pg.evaluate(sincr); c = conta()
    ok(c['giu'] == 0, '6: poi la firma letta col download torna buona (%s)' % c)

    # 7a. un'altra scheda ha cambiato l'account dei dati locali: qui si svuota, la pagina si ricarica (25/12) e si riscarica, mai senza unire
    pg.evaluate("() => localStorage.setItem('imc-accLocale', JSON.stringify('altro@example.com'))")
    pg.evaluate('() => { window.__prima = 1; window.__drive.log = []; void Drive.sincronizza(false); }')
    pg.wait_for_function("() => !window.__prima && typeof Drive !== 'undefined' && Drive.stato.sync === 'ok'", timeout=15000); c = conta()
    ok(c['giu'] >= 1 and pg.evaluate("!!Stato.prendi('t1') && !!Stato.prendi('altro')"), '7: dati locali di un altro account: sync completo, i dati tornano da Drive (%s)' % c)
    sparsi = pg.evaluate("Object.values(window.__drive.files).filter(f => !(f.parents || []).some(Boolean) && f.mimeType !== 'application/vnd.google-apps.folder').map(f => f.name)")
    ok(pg.evaluate("Object.values(window.__drive.files).filter(f => f.name === 'dati.json').length") == 1 and not sparsi, '7: nessun dati.json doppio né file nella radice di Drive (%s)' % sparsi)

    # 7. logout e nuovo login: si riparte completi
    pg.evaluate("() => Drive.logout()")
    pg.evaluate("new Promise(r => { window.__drive.log = []; Drive.login(); setTimeout(r, 300); })")
    pg.wait_for_function("() => (Drive.stato.sync === 'ok')", timeout=10000)
    ok(conta()['giu'] >= 1, '7: dopo il logout il primo sync è completo (%s)' % conta())
    ok(pg.evaluate("Drive.stato.sync") == 'ok', 'sync ok alla fine')
    b.close()
srv.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)), *err, sep='\n'); sys.exit(1 if err else 0)
