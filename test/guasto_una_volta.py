"""26/12 (elenco 6g.1.bp): un guasto capitato UNA volta non deve restare fino alla riapertura dell'app.
1. Google: lo script d'accesso non arriva all'avvio. Tornata la rete la sync riparte da sola e «Accedi» funziona al secondo tocco; senza rete niente raffica; se arriva subito si chiede una volta sola.
Prima: «Impossibile caricare…» e «Sto caricando Google…» per tutta la sessione, 0 chiamate a Drive. Google e Drive finti.
1b (blocco di D): lo script resta appeso, né arrivato né rifiutato. Dopo 20 s il tentativo finisce e il prossimo lo richiede; se arriva più tardi vale lo stesso e la sync riparte da sola.
La nuova richiesta ha un indirizzo diverso: con lo stesso Chromium si aggancia a quella appesa.
2. App dentro Claude: il visore risponde tardi (il contratto di `use` ammette più di 60 s). Scaduta la nostra attesa, connettore Drive, download e area dati restavano «assenti» fino alla riapertura.
Ora il tentativo dopo li trova. Nessun giro in sottofondo, nessun consenso chiesto da qui. Visore finto; le attese di 15 e 20 s sono accorciate.
3. Banca dei quiz: un file che non arriva (rete caduta) si richiede dopo 10 s; prima quella scheda diceva «non è ancora nella banca» fino alla riapertura. Senza rete, tante schede di fila non moltiplicano le richieste."""
import json, os, sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa, artefatto, RADICE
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
    PRONTI = "() => !!Stato.prendi('pk-piano-raffinamento')"   # i pacchetti del primo avvio: salvati dopo, farebbero partire (giustamente) un altro tentativo (CI 52086467359: 2 invece di 1)
    TORNA = "() => { Drive.stato.email = 'uno@example.com'; window.dispatchEvent(new Event('online')); }"

    ctx, pg, r = pagina(True); pg.wait_for_function(PRONTI); pg.evaluate(TORNA); pg.wait_for_function(STATO, arg='errore'); n = r['script']
    pg.clock.install(); pg.evaluate("() => { for (let i = 0; i < 9; i++) Stato.salva({ id: 'tk-' + i, type: 'task', titolo: 'x', priorita: 0, fatto: false, updatedAt: Date.now() }); }"); pg.clock.run_for(4000); pg.wait_for_function(STATO, arg='errore'); pg.clock.run_for(120000)
    ok(r['script'] - n <= 1 and r['drive'] == 0, '1 senza rete: nove modifiche e due minuti = al più un tentativo (%d)' % (r['script'] - n))
    r['giu'] = False; pg.evaluate(TORNA); ok(attesa(pg.wait_for_function, STATO, arg='ok', timeout=15000) and r['drive'] > 0, '1 tornata la rete la sync riparte da sola, senza riaprire (%s)' % pg.evaluate('() => [Drive.stato.sync, Drive.stato.messaggio]')); ok(not pg.er, '1 nessun errore di pagina %s' % pg.er[:2]); ctx.close()

    ctx, pg, r = pagina(True); r['giu'] = False; pg.evaluate("() => { Drive.stato.email = 'uno@example.com'; Drive.login(); }"); attesa(pg.wait_for_function, '() => !!window.google', timeout=5000); pg.evaluate('() => Drive.login()')
    ok(attesa(pg.wait_for_function, STATO, arg='ok', timeout=15000), '1 «Accedi» entra al secondo tocco (%s)' % pg.evaluate('() => [Drive.stato.sync, Drive.stato.messaggio]')); ctx.close()

    ctx, pg, r = pagina(False); pg.evaluate(TORNA); pg.wait_for_function(STATO, arg='ok'); pg.evaluate("() => window.dispatchEvent(new Event('online'))"); pg.wait_for_function(STATO, arg='ok'); ok(r['script'] == 1, '1 con la rete buona lo script si chiede una volta sola (%d)' % r['script']); ctx.close()

    # 1b. script di Google appeso (rete lenta): né arrivato né rifiutato. Orologio finto, le richieste restano in mano al test
    def lenta():
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 740}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); r = {'appesi': [], 'buona': False, 'chi': 0}
        G = GSI.replace("requestAccessToken() {", "requestAccessToken(o) { (window.__chieste ||= []).push(o.prompt);")
        def gsi(x): x.fulfill(body=G, content_type='text/javascript') if r['buona'] else r['appesi'].append(x)
        def api(x): r['chi'] += 'userinfo' in x.request.url; x.fulfill(json={'email': 'uno@example.com'} if 'userinfo' in x.request.url else {'files': []})
        ctx.route('https://accounts.google.com/**', gsi); ctx.route('https://www.googleapis.com/**', api); pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e))); pg.clock.install()
        ctx.add_init_script("window.addEventListener('unhandledrejection', e => (window.__persi ||= []).push(String(e.reason)))"); r['arriva'] = lambda k: r['appesi'][k].fulfill(body=G, content_type='text/javascript')
        with pg.expect_request('https://accounts.google.com/**'): pg.goto(URL, wait_until='commit')
        pg.wait_for_selector('.tabbar'); pg.wait_for_function(PRONTI)
        pg.evaluate(TORNA); pg.wait_for_function(STATO, arg='incorso'); return ctx, pg, r
    DOVE = '() => [Drive.stato.sync, Drive.stato.messaggio]'; CHIESTE = '() => window.__chieste || []'
    def pulita(pg, m): ok(not pg.er and not pg.evaluate('() => window.__persi || []') and set(pg.evaluate(CHIESTE)) == {'none'}, '1b %s: nessun errore non gestito, nessuna finestra (%s %s)' % (m, pg.er[:2], pg.evaluate(CHIESTE)))

    ctx, pg, r = lenta(); pg.clock.run_for(25000); ok(pg.evaluate(DOVE)[0] != 'incorso', '1b appeso per sempre: dopo 25 s non dice più «Sincronizzo…» (%s)' % pg.evaluate(DOVE)); r['buona'] = True; pg.evaluate(TORNA)
    ok(attesa(pg.wait_for_function, STATO, arg='ok', timeout=8000), '1b appeso, poi rete buona: il tentativo dopo sincronizza (%s)' % pg.evaluate(DOVE)); pulita(pg, 'appeso'); ctx.close()

    for riprova in (False, True):
        m = 'arriva dopo 40 s' + (', con un altro tentativo in attesa' if riprova else ''); ctx, pg, r = lenta(); pg.clock.run_for(25000)
        if riprova:
            pg.evaluate(TORNA); pg.wait_for_function(STATO, arg='incorso')
        pg.clock.run_for(15000); r['arriva'](0); ok(attesa(pg.wait_for_function, STATO, arg='ok', timeout=8000), '1b %s: sincronizza da sola (%s)' % (m, pg.evaluate(DOVE)))
        n = len(r['appesi']); [r['arriva'](k) for k in range(1, n)]; pg.clock.run_for(30000); ok(attesa(pg.wait_for_function, STATO, arg='ok', timeout=8000) and r['chi'] == 1 and len(r['appesi']) == n, '1b %s: un avvio solo (%d richieste, %d accessi)' % (m, n, r['chi'])); pulita(pg, m)
        pg.clock.run_for(3700000); k = len(pg.evaluate(CHIESTE)); pg.locator('.tabbar button').first.click(); ok(attesa(pg.wait_for_function, 'k => window.__chieste.length === k + 1', arg=k, timeout=4000), '1b %s: scaduta l’ora, il primo tocco rinnova l’accesso' % m); ctx.close()

    # arrivo tardivo dopo «Esci»: niente si ricollega da solo (uscita dopo lo scadere, uscita mentre si aspetta, uscita e «Accedi» premuto, mai avuto un account)
    for m, prima, gesto in (('uscito dopo lo scadere', 25000, 'Drive.logout()'), ('uscito mentre aspettava', 10000, 'Drive.logout()'), ('uscito e «Accedi» premuto', 25000, '(Drive.logout(), Drive.login())'), ('senza un account', 25000, "Drive.stato.email = ''")):
        ctx, pg, r = lenta(); pg.clock.run_for(prima); pg.evaluate('() => { %s; }' % gesto); pg.clock.run_for(40000 - prima); r['arriva'](0); pg.wait_for_function('() => !!window.google'); pg.clock.run_for(30000); pg.evaluate("() => window.dispatchEvent(new Event('online'))"); pg.clock.run_for(5000)
        x = pg.evaluate('() => [Drive.stato.email, Drive.stato.sync, Drive.stato.messaggio]'); ok(x[0] == '' and pg.evaluate(CHIESTE) == [] and r['chi'] == 0 and not pg.er, '1b arriva tardi, %s: non ricollega niente (%s, %d accessi)' % (m, x, r['chi'])); ctx.close()

    ctx, pg, r = lenta(); pg.clock.run_for(10000); r['arriva'](0); ok(attesa(pg.wait_for_function, STATO, arg='ok', timeout=8000), '1b arrivato in tempo (10 s): sincronizza'); pg.clock.run_for(60000)
    ok(attesa(pg.wait_for_function, STATO, arg='ok', timeout=8000) and len(r['appesi']) == 1 and r['chi'] == 1, '1b arrivato in tempo: il timer è spento, una richiesta sola (%d)' % len(r['appesi'])); pulita(pg, 'in tempo'); ctx.close()

    # 3. banca dei quiz: schede con domande vere, prese dalla banca pubblicata
    ctx, pg, r = pagina(False); n = {'giu': True, 'k': 0}
    def banca(x): n['k'] += 1; x.abort() if n['giu'] else x.continue_()
    pg.clock.install(); ctx.route('**/studio/banca/**', banca); SK = sorted(json.load(open(os.path.join(RADICE, 'studio', 'banca', 'banca-step-2-B.json'), encoding='utf-8'))['schede'])[:12]
    LEGGI = "l => (async () => { const o = []; for (const id of l) o.push(await Banca.scheda({ materie: [] }, id[0], '2.2.1', { id }, true).then(r => r.domande.length, () => 0)); return o; })()"
    x = pg.evaluate(LEGGI, SK); ok(x == [0] * 12 and n['k'] <= 4, '3 senza rete: 12 schede di fila, %d richieste (%s)' % (n['k'], x))
    n['giu'] = False; pg.clock.run_for(10500); x = pg.evaluate(LEGGI, SK); k = n['k']; ok(min(x) > 0, '3 tornata la rete le domande ci sono, senza riaprire (%s)' % x)
    pg.clock.run_for(30000); x = pg.evaluate(LEGGI, SK); ok(min(x) > 0 and n['k'] == k, '3 e ciò che è arrivato non si richiede (%d richieste in più)' % (n['k'] - k)); ok(not pg.er, '3 nessun errore di pagina %s' % pg.er[:2]); ctx.close()

    # 2. visore di Claude in ritardo
    s2, B2 = servi(artefatto())
    VISORE = """TARDI => { const db = window.__db = {}, n = window.__usi = {}, arrivo = new Promise(ok => { window.__arriva = ok; }), st = window.setTimeout; if (!TARDI) __arriva();
      window.setTimeout = (f, ms, ...a) => st(f, ms === 15e3 || ms === 20e3 ? 250 : ms, ...a);
      const col = p => ({ get: async () => ({ docs: Object.keys(db[p] || {}).sort().map(id => ({ id, data: () => structuredClone(db[p][id]) })), metadata: { fromCache: false } }),
        doc: id => ({ get: async () => { const x = (db[p] || {})[id]; return { id, exists: !!x, data: () => structuredClone(x) }; }, set: async d => { (db[p] ||= {})[id] = structuredClone(d); }, update: async d => { Object.assign(db[p][id], structuredClone(d)); } }) });
      const c = { downloads: { save: async () => {} }, sample: async () => ({ text: 'ciao' }), db: { collection: col }, user: { id: async () => 'u1', isOwner: async () => true }, mcp: { callTool: async () => ({ content: [{ type: 'text', text: '{}' }] }) } }, m = {};
      window.claude = { use: x => { n[x] = (n[x] || 0) + 1; return m[x] ||= arrivo.then(() => c[x] || null); } }; localStorage.setItem('imc-nuvola-rec', '1'); }"""
    PROVA = """async () => { const no = () => false; return { drive: await Artefatto.strumento('get_file_metadata', { fileId: 'x' + performance.now() }).then(() => true, no), download: !!await Artefatto.prendiScaricatore() }; }"""
    for tardi in (False, True):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 740}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); ctx.add_init_script('(%s)(%s)' % (VISORE, 'true' if tardi else 'false')); pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e)))
        pg.goto(B2 + 'index.html'); pg.wait_for_selector('.tabbar'); pg.wait_for_function("s => typeof Artefatto !== 'undefined' && Artefatto.nuvola.stato === s", arg='assente' if tardi else 'ok', timeout=15000)
        x = pg.evaluate(PROVA); ok(x == {'drive': not tardi, 'download': not tardi}, '2 visore %s: %s' % ('in ritardo, scaduta l’attesa non ci sono' if tardi else 'puntuale (caso sano), ci sono', x))
        if tardi:
            n = pg.evaluate('() => ({ ...__usi })'); pg.evaluate('() => new Promise(r => setTimeout(r, 5000))'); ok(pg.evaluate('() => __usi') == n, '2 fermo: nessuna richiesta in sottofondo (%s)' % n)
            pg.evaluate('() => __arriva()'); x = pg.evaluate(PROVA); ok(x == {'drive': True, 'download': True}, '2 arrivato il visore, il tentativo dopo funziona senza riaprire: %s' % x)
        ok(pg.evaluate("() => Artefatto.invia([{ role: 'user', content: 'x' }], 'rapide', {}, false, JSON.parse).then(r => r.testo, String)") == 'ciao', '2 Claude risponde')
        pg.evaluate("() => { Stato.salva({ id: 'ap-guasto', type: 'appunto', titolo: 'A', testo: 'b', updatedAt: Date.now() }); }")
        ok(attesa(pg.wait_for_function, "() => Artefatto.nuvola.stato === 'ok' && JSON.stringify(__db).includes('ap-guasto')", timeout=12000), '2 e la modifica arriva nell’area di Claude (%s)' % pg.evaluate('() => [Artefatto.nuvola.stato, Artefatto.nuvola.messaggio]')); ok(not pg.er, '2 nessun errore di pagina %s' % pg.er[:2]); ctx.close()
    # contratto più vecchio: `use` può rifiutare invece di tardare. Rifiuta ogni prima richiesta, poi risponde
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 740}, locale='it-IT', service_workers='block'); ctx.add_init_script('(%s)(false)' % VISORE)
    ctx.add_init_script("{ const u = window.claude.use, visti = {}; window.claude = { use: x => visti[x] ? u(x) : (visti[x] = 1, Promise.reject(Object.assign(new Error('viewer'), { code: 'unavailable' }))) }; }"); pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e)))
    pg.goto(B2 + 'index.html'); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => typeof Artefatto !== 'undefined' && Artefatto.nuvola.stato === 'assente'", timeout=15000); pg.evaluate(PROVA)
    AI = "() => Artefatto.invia([{ role: 'user', content: 'x' }], 'rapide', {}, false, JSON.parse).then(r => r.testo, () => '')"; pg.evaluate(AI); x = pg.evaluate(PROVA); ai = pg.evaluate(AI)
    ok(x == {'drive': True, 'download': True} and ai == 'ciao', '2 visore che rifiuta una volta: il tentativo dopo funziona (%s, Claude «%s»)' % (x, ai)); pg.evaluate("() => { Stato.salva({ id: 'ap-guasto', type: 'appunto', titolo: 'A', testo: 'b', updatedAt: Date.now() }); }")
    ok(attesa(pg.wait_for_function, "() => Artefatto.nuvola.stato === 'ok' && JSON.stringify(__db).includes('ap-guasto')", timeout=12000), '2 e anche lì la modifica arriva nell’area di Claude'); ok(not pg.er, '2 nessun errore di pagina %s' % pg.er[:2]); ctx.close()
    s2.shutdown()
    b.close()
srv.shutdown()
print('\nTUTTO OK' if not err else '\nFALLITI: %d\n%s' % (len(err), '\n'.join(err)))
sys.exit(1 if err else 0)
