"""Prima di OGNI pubblicazione della prova del layout: la pagina non vede e non tocca il calendario vero, neanche aperto in un'altra scheda della stessa origine.
Uso, dopo prepara.mjs, dalla radice del repo: python3 docs/scouting/un-solo-cervello/prova-app/controlla.py [cartella per le foto]
Si pubblica solo con «TUTTO OK», e solo i file di dist-prova-layout/ com'erano durante il controllo (l'impronta in fondo).
- 0 i file: rete chiusa, isola.js per primo, niente quiz del sito, interruttore scritto;
- A la prova si riempie e si usa: nei dati veri (memoria, database, archivio locale, copie dei PDF) e sul canale non arriva niente;
- B il calendario vero salva: la prova non lo riceve; C lucchetti, database, copie e service worker hanno un nome loro o non ci sono;
- D di Claude niente, comunque scriva il suo nome; niente rete, finestre o link verso fuori; se non può separarsi, la prova non parte;
- E «cancella tutto» in una delle due non tocca l'altra; F riaperta riparte da capo, e cancella solo i propri archivi vecchi;
- H dal layout nuovo a quello di prima e ritorno, a 360 e 820 px;
- I il layout nuovo coi tre stati di oggi, a 360, 414 e 1180 px: fatte e totali come nei piani, spunta e verde solo sul finito, cerchi dei giorni, Calendario con gli stessi cerchi e conti, promemoria scaduti in Home e in «Da fare», niente coperto, tagliato o troppo piccolo (tutti i livelli: livelli.py);
- G i tre piani: fatti, saltati e voci di oggi, in quattro giorni diversi; per l'anello ieri tutto fatto, l'altro ieri in parte, dieci giorni fa niente; oggi da fare, a metà o finito; tutte le sezioni si aprono senza errori, come le vede l'utente (telefono e iPad)."""
import hashlib, json, os, sys, tempfile
R = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..')); sys.path.insert(0, os.path.join(R, 'test'))
from playwright.sync_api import sync_playwright, TimeoutError
from comune import artefatto, servi
from livelli import APRI, BIB, FERMI, GUARDA, vai, vai_bib, LETTI
D = os.path.join(R, 'dist-prova-layout'); FOTO = sys.argv[1] if len(sys.argv) > 1 else ''; err = []
class Orecchio:   # 26/12 (B): un errore di Python stampato mentre il controllo va avanti (un filo del server, una risposta tardiva) non deve restare sotto un «TUTTO OK»
    def __init__(s, vero): s.vero, s.testo = vero, ''
    def write(s, t): s.testo += t; return s.vero.write(t)
    def __getattr__(s, n): return getattr(s.vero, n)
sys.stderr = Orecchio(sys.stderr); sys.stdout = Orecchio(sys.stdout)
def ok(c, t):
    print(('  ok  ' if c else ' FAIL ') + t); c or err.append(t)
leggi = lambda f: open(os.path.join(D, f), encoding='utf8').read()
def impronta():
    h = hashlib.sha256(); ff = sorted(os.path.relpath(os.path.join(c, f), D) for c, _, l in os.walk(D) for f in l)
    for f in ff: h.update(f.encode()); h.update(open(os.path.join(D, f), 'rb').read())
    return h.hexdigest()[:16], len(ff)
prima_di_tutto = impronta(); html = leggi('index.html'); csp = html.split('Content-Security-Policy" content="')[1].split('"')[0]
ok('http' not in csp and 'ws:' not in csp and "default-src 'self'" in csp, '0 rete chiusa: ' + csp[:70])
ok(0 < html.index('src="isola.js') < html.index('src="app.js') and html.index('<script') == html.index('<script src="isola.js"'), '0 isola.js parte prima di tutto')
ok(not os.path.exists(os.path.join(D, 'studio')), '0 niente quiz e piani del sito'); acc = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'accendi.json'))); print('  --  interruttore: ' + (json.dumps(acc) if any(acc.values()) else 'SPENTO (accendi.json è vuoto: si vede il layout di oggi)'))

T = tempfile.mkdtemp(); PRE = 'prova-layout:'
for a, b in (('sito', os.path.join(R, 'dist')), ('claude', artefatto()), ('prova', D)): os.symlink(b, os.path.join(T, a))
open(os.path.join(T, 'spia.html'), 'w').write('<!doctype html><title>spia</title>')
SPIA = "() => { window.__m = []; window.__c = new BroadcastChannel('il-mio-calendario'); __c.onmessage = e => __m.push(JSON.stringify(e.data)); __c.postMessage({ ciao: 1 }); }"
TUTTO = """async pre => { const o = { db: {}, suoi: [], cache: {}, suoiCache: [], ls: { ...localStorage }, lucchetti: [] };
  for (const { name } of await indexedDB.databases()) { if (name.startsWith(pre)) { o.suoi.push(name); continue; }
    const d = await new Promise((s, n) => { const r = indexedDB.open(name); r.onsuccess = () => s(r.result); r.onerror = () => n(r.error); });
    for (const st of d.objectStoreNames) o.db[name + '/' + st] = JSON.stringify(await new Promise(s => { const r = d.transaction(st).objectStore(st).getAll(); r.onsuccess = () => s(r.result); })); d.close(); }
  for (const k of await caches.keys()) k.startsWith(pre) ? o.suoiCache.push(k) : o.cache[k] = (await (await caches.open(k)).keys()).map(r => r.url);
  o.lucchetti = (await navigator.locks.query()).held.map(l => l.name); return o; }"""
CLAUDE = "window.__chiesti = []; window.claude = { use: async c => { __chiesti.push(c); return { speak: async () => 0, stop() {} }; } };"
CAPACITA = "async () => { const o = []; for (const c of ['db', 'mcp', 'sample', 'downloads', 'user', 'dictation', 'tts']) if (await claude.use(c)) o.push(c); return [o, window.__chiesti || []]; }"
# il record è nel database della prova? «bloccato» = il database aspetta di essere cancellato
SULDISCO = """([nomi, id]) => Promise.race([new Promise(s => setTimeout(() => s('bloccato'), 5000)), (async () => { for (const n of nomi) { const d = await new Promise((s, no) => { const r = indexedDB.open(n); r.onsuccess = () => s(r.result); r.onerror = () => no(r.error); });
  for (const st of d.objectStoreNames) if ((await new Promise(s => { const r = d.transaction(st).objectStore(st).getAll(); r.onsuccess = () => s(r.result); })).some(x => x?.id === id)) { d.close(); return true; } d.close(); } return false; })()])"""
FOTOGRAMMI = "async () => { for (let i = 0; i < 30; i++) await new Promise(requestAnimationFrame); }"
UTENTE = "Object.defineProperty(navigator, 'webdriver', { get: () => false });"   # come la vede l'utente: aiuti, benvenuto e Wind compresi
pieni = lambda x: {k: v for k, v in x['db'].items() if v != '[]'}
def pronta(P, quale=0):   # 0 oggi da fare, 1 a metà, 2 finito
    P.wait_for_function("() => /Comincia|I dati/.test(document.querySelector('.foglio-prova button')?.textContent || '')", timeout=60000); t = P.locator('.foglio-prova button').first.inner_text()
    if t != 'Comincia': raise Exception(t)
    P.locator('.foglio-prova button').nth(quale).click()
def apri(ctx, js='', quale=0):
    P = ctx.new_page(); P.err = []; P.on('pageerror', lambda e: P.err.append(str(e)[:200])); P.add_init_script(js or CLAUDE); P.goto(BASE + 'prova/index.html'); pronta(P, quale); return P
srv, BASE = servi(T); _suo = srv.handle_error
def _errore(*a):   # il browser che chiude una pagina lascia a metà la connessione col server di prova: non è un errore. Tutti gli altri si stampano, e il controllo diventa rosso
    if not isinstance(sys.exc_info()[1], (ConnectionResetError, BrokenPipeError)): _suo(*a)
srv.handle_error = _errore
with sync_playwright() as p:
    b = p.chromium.launch()
    for vera in ('sito', 'claude'):
        ctx = b.new_context(locale='it-IT'); fuori = []; ctx.on('request', lambda r: fuori.append(r.url) if r.url.startswith('http') and not r.url.startswith(BASE) else None)
        V = ctx.new_page(); V.goto(BASE + vera + '/index.html'); V.wait_for_selector('.tabbar'); V.evaluate("async () => { await Stato.salva({ id: 'vero1', type: 'appunto', updatedAt: 0, titolo: 'Appunto vero', testo: 'mio' }); await Stato.scritto(); await (await caches.open('imc-pdf')).put('/__pdf/vero', new Response('vero')); }")
        S = ctx.new_page(); S.goto(BASE + 'spia.html'); S.evaluate(SPIA); S.wait_for_function("() => __m.length > 0")
        prima = S.evaluate(TUTTO, PRE); ids = V.evaluate("() => [...Stato.rec.keys()].sort()"); S.evaluate("() => { __m.length = 0; }"); fuori.clear()
        P = apri(ctx); P.evaluate("async () => { localStorage.setItem('imc-prova', 'finta'); await Stato.salva({ id: 'suo', type: 'appunto', updatedAt: 0, titolo: 'Suo', testo: 'x' }); await Stato.scritto(); }"); P.evaluate(FOTOGRAMMI)
        dopo = S.evaluate(TUTTO, PRE); testo = json.dumps([dopo['db'], dopo['cache'], dopo['ls']])
        ok(P.evaluate("() => Studio.pkPiani().length") == 3 and V.evaluate("() => [...Stato.rec.keys()].sort()") == ids and 'ai-prova' not in testo and 'ev-prova' not in testo and 'imc-prova' not in dopo['ls'], 'A %s: tre piani nella prova, niente nei dati veri' % vera)
        m = S.evaluate("() => __m"); ok(m == [], 'A %s: niente sul canale vero (%s)' % (vera, [x[:80] for x in m[:3]]))
        P.evaluate("() => { window.__ev = 0; addEventListener('storage', () => __ev++); }"); S.evaluate("() => { __m.length = 0; localStorage.setItem('imc-spia', '1'); }")
        V.evaluate("async () => { await Stato.salva({ id: 'vero2', type: 'appunto', updatedAt: 0, titolo: 'Scritto dopo', testo: 'mio' }); await Stato.scritto(); }"); S.wait_for_function("() => __m.some(x => x.includes('vero2'))"); P.evaluate(FOTOGRAMMI)
        x = P.evaluate("() => [[...Stato.rec.keys()].filter(k => k.startsWith('vero')), __ev, localStorage.getItem('imc-spia')]"); ok(x == [[], 0, None], 'B %s: la prova non riceve i dati veri né i loro eventi (%s)' % (vera, x))
        nuovi = [x for x in dopo['lucchetti'] if not x.startswith(PRE)]; ok(sorted(nuovi) == sorted(prima['lucchetti']) and any(x.startswith(PRE) for x in dopo['lucchetti']), 'C %s: lucchetti con un nome loro' % vera)
        ok(set(dopo['db']) == set(prima['db']) and set(dopo['cache']) == set(prima['cache']) and dopo['suoi'], 'C %s: database e copie con un nome loro (%d)' % (vera, len(dopo['suoi'])))
        x = P.evaluate("async () => [(await indexedDB.databases()).length, await (await caches.open('imc-pdf')).match('/__pdf/vero') ? 1 : 0, await navigator.locks.query().then(q => q.held.length), await navigator.serviceWorker.register('sw.js').then(() => 'registrato', () => 'no'), (await navigator.serviceWorker.getRegistrations()).length]")
        ok(x == [0, 0, 0, 'no', 0], 'C %s: non vede gli archivi veri e non installa il service worker (%s)' % (vera, x))
        x = P.evaluate(CAPACITA); ok(x == [[], []], 'D %s: di Claude niente, neanche la voce (%s)' % (vera, x))
        x = P.evaluate("async () => { const o = []; for (const u of ['https://www.googleapis.com/', 'https://api.anthropic.com/', 'https://ntfy.sh/']) o.push(await fetch(u, { mode: 'no-cors' }).then(() => 'passa', () => 'fermato')); return o; }"); ok(set(x) == {'fermato'}, 'D %s: rete ferma (%s)' % (vera, x))
        n = len(ctx.pages); P.evaluate("() => { const a = document.createElement('a'); a.href = 'https://example.com/?x=1'; a.target = '_blank'; a.textContent = 'fuori'; a.id = 'fuori'; a.style.cssText = 'position:fixed;top:0;left:0;z-index:9999;padding:20px;background:#fff'; document.body.append(a); }")
        P.click('#fuori'); P.evaluate("() => { document.querySelector('#fuori').click(); const a = document.createElement('a'); a.href = 'https://example.com/'; a.target = '_blank'; a.click(); }"); x = P.evaluate("() => [window.open('https://example.com/'), typeof RTCPeerConnection]"); P.evaluate(FOTOGRAMMI)
        ok(len(ctx.pages) == n and x == [None, 'undefined'] and P.url == BASE + 'prova/index.html' and not fuori, 'D %s: link, finestre e collegamenti diretti verso fuori spenti (%s, %s)' % (vera, x, fuori[:2])); P.evaluate("() => document.querySelector('#fuori').remove()")
        prima = S.evaluate(TUTTO, PRE); Q = apri(ctx); Q.evaluate(FOTOGRAMMI); x = Q.evaluate("() => [!!Stato.prendi('suo'), Studio.pkPiani().length, localStorage.getItem('imc-prova')]"); d = S.evaluate(TUTTO, PRE)
        ok(x == [False, 3, None] and P.evaluate("() => !!Stato.prendi('suo')"), 'F %s: una seconda apertura parte da capo (%s)' % (vera, x)); sue = set(prima['suoi']); di = lambda n: n.split(':')[1]; seconda = {n for n in d['suoi'] if di(n) not in {di(x) for x in sue}}; Q.close()
        Q = apri(ctx); Q.evaluate(FOTOGRAMMI)   # terza apertura: la seconda è chiusa e i suoi archivi vanno via, la prima è ancora aperta e scrive
        via = S.evaluate("async v => { for (const t = Date.now(); Date.now() - t < 8000; await new Promise(r => setTimeout(r, 50))) { const n = (await indexedDB.databases()).map(d => d.name); if (v.every(x => !n.includes(x))) return true; } return false; }", sorted(seconda))   # non wait_for_function: con una funzione asincrona è sempre vera
        P.evaluate("async () => { await Stato.salva({ id: 'suo2', type: 'appunto', updatedAt: 0, titolo: 'Suo 2', testo: 'x' }); await Stato.scritto(); }"); scritto = S.evaluate(SULDISCO, [sorted(sue), 'suo2']); d = S.evaluate(TUTTO, PRE)
        ok(seconda and via, 'F %s: gli archivi della seconda, chiusa, sono cancellati (%d)' % (vera, len(seconda))); ok(sue <= set(d['suoi']) and scritto is True, 'F %s: quelli della prima, ancora aperta, restano e ricevono le scritture (%s)' % (vera, scritto)); ok(pieni(d) == pieni(prima) and d['cache'] == prima['cache'], 'F %s: la pulizia non tocca gli archivi veri' % vera); Q.close()
        prima = S.evaluate(TUTTO, PRE); P.evaluate("() => Privacy.svuotaAccount()"); P.evaluate(FOTOGRAMMI); d = S.evaluate(TUTTO, PRE); ok(pieni(d) == pieni(prima) and d['ls'] == prima['ls'] and d['cache'] == prima['cache'], 'E %s: «cancella tutto» nella prova non tocca i dati veri' % vera)
        P.evaluate("async () => { await Stato.salva({ id: 'suo', type: 'appunto', updatedAt: 0, titolo: 'Suo', testo: 'x' }); await Stato.scritto(); }"); V.evaluate("() => Privacy.svuotaAccount()"); P.evaluate(FOTOGRAMMI); ok(P.evaluate("() => !!Stato.prendi('suo')") and not V.evaluate("() => !!Stato.prendi('vero1')"), 'E %s: «cancella tutto» nel calendario vero non tocca la prova' % vera)
        ok(not P.err, 'D %s: nessun errore di pagina %s' % (vera, P.err[:2])); ctx.close()
    # Claude che arriva dopo, in ogni modo in cui si può scrivere quel nome, o con il nome bloccato
    OSP = "window.__chiesti = []; const osp = { use: async c => { __chiesti.push(c); return { speak: async () => 0, stop() {} }; } };"
    for nome, js in (('assegnazione', "window.claude = osp"), ('valore', "Object.defineProperty(window, 'claude', { value: osp })"), ('getter', "Object.defineProperty(window, 'claude', { configurable: true, get: () => osp })"), ('Reflect', "Reflect.defineProperty(window, 'claude', { value: osp })"), ('defineProperties', "Object.defineProperties(window, { claude: { value: osp } })")):
        ctx = b.new_context(locale='it-IT', service_workers='block'); P = ctx.new_page(); perr = []; P.on('pageerror', lambda e: perr.append(str(e)))
        P.route('**/isola.js', lambda r: r.fulfill(content_type='text/javascript', body=leggi('isola.js') + '\n{ ' + OSP + ' queueMicrotask(() => { ' + js + '; }); }')); P.goto(BASE + 'prova/index.html'); P.wait_for_function("() => window.claude && typeof Stato !== 'undefined'", timeout=20000)
        x = P.evaluate(CAPACITA); ok(x == [[], []] and not perr, 'D Claude arriva dopo, con %s: niente (%s %s)' % (nome, x, perr[:1])); ctx.close()
    for come, js in (('nome bloccato', CLAUDE + " Object.defineProperty(window, 'claude', { value: window.claude, writable: false, configurable: false });"), ('tutto bloccato', CLAUDE + " Object.defineProperty(window, 'claude', { value: Object.freeze(window.claude), writable: false, configurable: false });")):
        ctx = b.new_context(locale='it-IT'); Q = ctx.new_page(); Q.add_init_script(js); Q.goto(BASE + 'prova/index.html', wait_until='commit'); Q.wait_for_selector('#ferma, .foglio-prova')
        x = Q.evaluate("async () => [!!document.querySelector('#ferma'), typeof Stato !== 'undefined', document.querySelector('#ferma') ? null : !!await claude.use('db')]"); ok(x == ([True, False, None] if come == 'tutto bloccato' else [False, True, False]), 'D %s: %s (%s)' % (come, 'la prova non parte' if x[0] else 'coperto', x)); ctx.close()
    # H un nome già chiuso da chi ospita la pagina: se tocca i dati la prova si ferma e dice perché, se no parte e lo scrive
    nome = lambda k: "Object.defineProperty(window, '%s', { value: window.%s, writable: false, configurable: false })" % (k, k); metodo = lambda c, k: "Object.defineProperty(%s.prototype, '%s', { writable: false, configurable: false })" % (c, k)
    CASI = [(k, nome(k), True) for k in ('open', 'RTCPeerConnection', 'webkitRTCPeerConnection', 'WebTransport')] + [('service worker', metodo('ServiceWorkerContainer', 'register'), True)] + [(k, nome(k), False) for k in ('localStorage', 'sessionStorage', 'caches', 'BroadcastChannel', 'SharedWorker')]
    CASI += [(c + '.' + k, metodo(c, k), False) for c, k in (('IDBFactory', 'open'), ('IDBFactory', 'deleteDatabase'), ('IDBFactory', 'databases'), ('LockManager', 'request'), ('LockManager', 'query'))]
    for k, js, parte in CASI:
        ctx = b.new_context(locale='it-IT'); Q = ctx.new_page(); Q.add_init_script(CLAUDE + ' ' + js + ';'); Q.goto(BASE + 'prova/index.html', wait_until='commit'); Q.wait_for_selector('#ferma, .foglio-prova')
        x = Q.evaluate("async () => { const f = document.querySelector('#ferma'); return [!f, typeof Stato !== 'undefined', f ? f.textContent.split('Motivo: ')[1] || '' : (window.__isola.aperti || []).join(), f ? 0 : (await navigator.serviceWorker.getRegistrations()).length]; }")
        ok(x[:2] == [parte, parte] and (parte or len(x[2]) > 8) and x[3] == 0 and (k not in ('open', 'RTCPeerConnection', 'webkitRTCPeerConnection', 'WebTransport') or x[2] == k), 'H %s già chiuso: %s (%s)' % (k, 'la prova parte' if x[0] else 'si ferma', x[2])); ctx.close()
    # G i piani in giorni diversi, e l'app come la vede l'utente
    CONTA = """() => Studio.pkPiani().map(p => { const o = ymd(oggi()), V = p.giorni.flatMap(g => g.voci.filter(v => v.min && !v.isBuffer).map(v => [Studio.dataVoce(v, g, p.id), Studio.stepFatto(v.k, p), v.isRipassoFSRS]));
      const pa = V.filter(v => v[0] < o), og = V.filter(v => v[0] === o); return [p.titolo, pa.length, pa.filter(v => v[1]).length, og.length, og.filter(v => !v[2]).length]; })"""
    for ora in ('2026-12-26T08:00', '2026-12-31T15:00', '2027-01-04T22:30', '2027-03-28T10:00'):
        ctx = b.new_context(locale='it-IT', timezone_id='Europe/Rome'); P = ctx.new_page(); P.clock.install(time=ora + (':00+02:00' if ora > '2027-03-28' else ':00+01:00')); P.goto(BASE + 'prova/index.html')
        try: pronta(P); x = {r[0]: r[1:] for r in P.evaluate(CONTA)}; bio, sto, eng = (x.get(k, [0, 0, 0, 0]) for k in ('Biologia', 'Storia contemporanea', 'English literature')); buono = 0 < bio[1] < bio[0] and sto[0] == sto[1] > 0 and 0 < eng[1] < eng[0] and all(r[3] > 0 for r in (bio, sto, eng))
        except Exception as e: x, buono = str(e)[:160], False
        if any(acc.values()): x2 = P.evaluate("([i, m]) => [...Object.entries(i).filter(([k, v]) => JSON.stringify(imp()[k]) !== JSON.stringify(v)), ...Object.entries(m).filter(([k, v]) => localStorage.getItem(k) !== v)]", [acc.get('impostazioni') or {}, acc.get('memoria') or {}]); ok(x2 == [], 'G %s: l’interruttore è acceso come in accendi.json (non arrivati: %s)' % (ora, x2))
        ok(buono, 'G %s: [voci passate, fatte, di oggi, nuove di oggi] %s' % (ora, x)); ctx.close()
    # fatte e totali di un giorno, dei tre piani insieme
    GIORNO = "n => { const d = ymd(piuGiorni(oggi(), n)), V = Studio.pkPiani().flatMap(p => p.giorni.flatMap(g => g.voci.filter(v => v.min && !v.isBuffer && Studio.dataVoce(v, g, p.id) === d).map(v => Studio.stepFatto(v.k, p)))); return [V.filter(Boolean).length, V.length]; }"
    for ora in ('2026-12-26T08:00', '2027-01-04T22:30'):
        for quale, nome in enumerate(('da fare', 'a metà', 'finito')):
            ctx = b.new_context(locale='it-IT', timezone_id='Europe/Rome'); P = ctx.new_page(); P.clock.install(time=ora + ':00+01:00'); P.goto(BASE + 'prova/index.html'); pronta(P, quale); (f, t), ieri, altro, dieci = (P.evaluate(GIORNO, n) for n in (0, -1, -2, -10))
            ok(t > 3 and (f == 0, 0 < f < t, f == t)[quale] and ieri[0] == ieri[1] > 0 and 0.3 <= altro[0] / altro[1] <= 0.7 and dieci[0] == 0 < dieci[1], 'G %s, oggi %s: %s/%s; ieri %s, altro ieri %s, dieci giorni fa %s' % (ora[:10], nome, f, t, ieri, altro, dieci)); ctx.close()
    for nome, w, h in (('telefono', 414, 896), ('stretto', 360, 740), ('ipad', 1180, 820)):
        ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2 if FOTO else 1, has_touch=True, locale='it-IT', timezone_id='Europe/Rome'); fuori = []; ctx.on('request', lambda r: fuori.append(r.url) if r.url.startswith('http') and not r.url.startswith(BASE) else None)
        P = apri(ctx, UTENTE + CLAUDE); larghe = []; aiuti = []
        n = P.locator('.tabbar button').count()   # si tocca la barra, qualunque nome abbiano le sezioni nel layout nuovo
        for k in range(n):
            t = P.locator('.tabbar button').nth(k); s = t.inner_text().strip().lower() or str(k); t.click(); P.evaluate(FOTOGRAMMI); P.wait_for_load_state('networkidle')
            wind = s == 'wind'   # non è una sezione: apre la chat, che si guarda e si chiude
            if wind: P.wait_for_selector('.rm-w .rm-cam'); P.evaluate(FOTOGRAMMI)
            if P.evaluate("() => document.documentElement.scrollWidth > innerWidth"): larghe.append(s)
            if FOTO: P.screenshot(path=os.path.join(FOTO, '%s-%s.png' % (nome, s)))
            # 27/12: la prima volta ogni sezione mostra UN suggerimento, dei nuovi; «Indietro» chiude prima quello, poi esce da Wind (08-viste.ts, U-144)
            # con l'avviso di accesso in cima a Home il suggerimento aspetta (AV1): si guarda per 2,5 s che non esca
            P.wait_for_selector('.aiuto, main .rm-drive', timeout=8000); avviso = P.locator('main .rm-drive').count() > 0   # quale dei due arriva
            try: P.wait_for_selector('.aiuto', timeout=2500 if avviso else 8000)
            except TimeoutError: pass   # quanti ce ne sono lo dice la riga sotto
            a = P.evaluate("() => { const l = [...document.querySelectorAll('.aiuto')], v = Aiuti.voci().filter(x => x.id.startsWith('rm-') && x.dove.includes(UI.scheda)); return [l.length, l.every(e => v.some(x => e.innerText.startsWith(x.testo)))]; }")
            if a != [0 if avviso else 1, True] or avviso != (s == 'home'): aiuti.append([s, avviso, a])
            if wind: P.go_back(); P.wait_for_function("() => !document.querySelector('.aiuto')"); aiuti += [] if P.locator('.rm-w').count() else ['il primo Indietro è uscito da Wind']; P.go_back(); P.wait_for_function("() => !document.querySelector('.rm-w')")
        reg = P.evaluate("() => Registro.testo()"); print('  --  %s, registro dell’app: %s' % (nome, reg.replace('\n', ' | ')[:400]))
        ok(n >= 3 and not P.err and not fuori and not larghe and not aiuti and P.locator('.aiuto, .foglio-sfondo').count() == 0, 'G %s %d px: %d sezioni toccate, un suggerimento nuovo in ognuna (in Home nessuno sopra l’avviso), senza errori, richieste fuori, scorrimento di lato o aiuti vecchi (%s %s %s %s)' % (nome, w, n, P.err[:2], fuori[:2], larghe, aiuti)); ctx.close()
    # H andata e ritorno fra i due layout, dai pulsanti che usa l'utente
    if (acc.get('memoria') or {}).get('imc-rami') == '1':
        VOCI = "() => [...document.querySelectorAll('.tabbar .tab-eti')].map(e => e.textContent)"; NUOVE = ['Home', 'Calendario', 'Studio', 'Biblioteca', 'Wind']; VECCHIE = ['Oggi', 'Calendario', 'Studio', 'Biblioteca', 'Appunti', 'Altro']
        for w, hh in ((360, 740), (820, 1180)):
            ctx = b.new_context(viewport={'width': w, 'height': hh}, has_touch=True, locale='it-IT', timezone_id='Europe/Rome'); P = apri(ctx, UTENTE + CLAUDE); P.wait_for_selector('.rm-min'); giri = [P.evaluate(VOCI)]
            P.click('.rm-ing'); P.click('.rm-radici button:has-text("Layout")'); P.wait_for_selector('.tabbar >> text=Altro'); giri.append(P.evaluate(VOCI))
            P.locator('.tabbar button', has_text='Altro').click(); P.locator('.riga-gruppo', has_text='Aspetto').click(); P.locator('[aria-label^="Barra e vista iniziale"][data-layout]').click(); P.locator('label, .riga, .campo', has_text='Nuovo layout (in prova)').locator('select').last.select_option('si'); P.locator('dialog[open] .foglio-testa button').first.click(); P.wait_for_selector('.rm-ing'); P.locator('.tabbar button', has_text='Home').click(); P.wait_for_selector('.rm-min'); giri.append(P.evaluate(VOCI))
            ok(giri == [NUOVE, VECCHIE, NUOVE] and P.evaluate("() => Studio.pkPiani().length") == 3 and not P.err, 'H %d px: parte col nuovo, «Layout» e ritorno, coi tre piani al loro posto (%s %s)' % (w, giri, P.err[:1])); ctx.close()
    # I il layout nuovo, coi tre stati di oggi
    if (acc.get('memoria') or {}).get('imc-rami') == '1':
        HOME = "() => { const c = [...document.querySelectorAll('.rm-b')].find(e => /^Oggi/.test(e.innerText.trim())), n = x => c.querySelectorAll(x).length; return [c.innerText.match(/(\\d+) su (\\d+)/).slice(1).map(Number), n('.rm-pz .si'), n('.rm-pz i'), n('.rm-ok'), /Tutto fatto/.test(c.innerText)]; }"
        CERCHI = "() => Object.fromEntries([...document.querySelectorAll('.rm-str .rm-g')].map(e => [giorniA(e.dataset.g), [e.querySelector('svg').classList[1], !!e.querySelector('.s')]]))"
        for quale, nome in enumerate(('da fare', 'a metà', 'finito')):
            for w, hh in ((360, 740), (414, 896), (1180, 820)):
                ctx = b.new_context(viewport={'width': w, 'height': hh}, has_touch=True, locale='it-IT', timezone_id='Europe/Rome'); P = ctx.new_page(); P.err = []; P.on('pageerror', lambda e: P.err.append(str(e)[:200])); P.add_init_script(UTENTE + CLAUDE); P.clock.install(time='2026-12-26T17:20:00+01:00'); P.goto(BASE + 'prova/index.html'); pronta(P, quale); P.wait_for_selector('.rm-min')
                f, t = P.evaluate(GIORNO, 0); x = P.evaluate(HOME); male = ['Home: ' + y for y in P.evaluate(GUARDA)]; fine = f == t
                P.locator('.tabbar button', has_text='Studio').click(); P.wait_for_selector('.rm-str'); C = P.evaluate(CERCHI); tk = P.evaluate("() => ['.rm-gg .rm-tk[aria-pressed=true]', '.rm-gg .rm-tk'].map(x => document.querySelectorAll(x).length)")
                for sc, via in (('studio', []), ('oggi', ['oggi']), ('oggi', ['indietro']), ('oggi', ['ripassi']), ('oggi', ['esame'])): st = vai(P, sc, via); male += ['%s: %s' % (st, y) for y in P.evaluate(GUARDA)] + ([] if st == ' > '.join([sc] + via) else ['%s non si apre' % via])
                ok(x == [[f, t], f, t, int(fine), fine] and tk == [f, t], 'I %d px, oggi %s: Home %s, spunte in Studio %s, nei piani %s su %s' % (w, nome, x, tk, f, t))
                ok(C.get('-1') == ['an-chiuso', True] and C.get('-2') == ['an-giallo', False] and C.get('-10') == ['an-rosso', False] and C['0'][1] == fine and (C['0'][0] == 'an-chiuso') == fine and all(s == (c == 'an-chiuso') for c, s in C.values()), 'I %d px, oggi %s: spunta solo sui giorni finiti (oggi %s, ieri %s, l’altro ieri %s, dieci giorni fa %s)' % (w, nome, C.get('0'), C.get('-1'), C.get('-2'), C.get('-10')))
                # Calendario: gli stessi cerchi di Studio, il conto del giorno aperto, i promemoria
                vai(P, 'cal:Mese'); male += ['Mese: ' + y for y in P.evaluate(GUARDA)]; M = P.evaluate("() => Object.fromEntries([...document.querySelectorAll('.rm-q')].map(e => [giorniA(e.dataset.g), e]).filter(x => x[1].querySelector('svg')).map(([n, e]) => [n, [e.querySelector('svg').classList[1], !!e.querySelector('.s')]]))")
                diversi = {k: (C[k], M[k]) for k in C if k in M and C[k] != M[k]}; aperti = []
                for g in (0, -1, -2, -10): aperti.append([P.evaluate(APRI, g), P.evaluate("() => { const b = [...document.querySelectorAll('.rm-b')].find(e => /^Studio/.test(e.innerText.trim())); return (b?.innerText.match(/(\\d+) su (\\d+)/) || []).slice(1).map(Number); }")])
                attesi = [[True, P.evaluate(GIORNO, g)] for g in (0, -1, -2, -10)]
                vai(P, 'cal:Settimana'); male += ['Settimana: ' + y for y in P.evaluate(GUARDA)]; vai(P, 'cal:Da fare'); male += ['Da fare: ' + y for y in P.evaluate(GUARDA)]; fare = P.evaluate("() => [...document.querySelectorAll('.rm-fa .rm-b')].map(e => e.innerText.trim().split(/\\n+/).slice(0, 2).join(' '))")
                vai(P, 'oggi'); sc = P.evaluate("() => [...document.querySelectorAll('.rm-b')].map(e => e.innerText.trim().replace(/\\s+/g, ' ')).filter(x => /scadut/i.test(x))"); veri = P.evaluate("() => Stato.tutti('task').filter(t => !t.fatto && t.scadenza && taskScaduto(t)).length")
                ok(len(set(C) & set(M)) > 12 and not diversi and aperti == attesi, 'I %d px, oggi %s: nel Calendario %d cerchi uguali a Studio, e lo studio dei giorni aperti %s (diversi: %s)' % (w, nome, len(set(C) & set(M)), [a[1] for a in aperti], diversi))
                ok(veri == 2 and sc == ['Promemoria 2 scaduti'] and fare[:1] == ['Scaduti 2 promemoria'] and len(fare) == 4, 'I %d px, oggi %s: scaduti in Home %s, in «Da fare» %s' % (w, nome, sc, fare))
                ok(not male and not P.err, 'I %d px, oggi %s: niente coperto, tagliato, piccolo o verde a sproposito in nove schermate %s %s' % (w, nome, male[:4], P.err[:1])); ctx.close()
    # L Biblioteca: i libri finti si vedono tutti, ogni livello è a posto, e «Leggi» apre un PDF vero, tutto chiuso nella prova
    for w, h in ((360, 740), (414, 896), (820, 1180), (1180, 820)):
        ctx = b.new_context(viewport={'width': w, 'height': h}, has_touch=True, locale='it-IT', timezone_id='Europe/Rome'); P = apri(ctx, UTENTE); male = [] if P.evaluate(LETTI) == 13 else ['suggerimenti non segnati']
        for k in BIB: m = vai_bib(P, k); male += [k + ': ' + y for y in ([m] if m else P.evaluate(GUARDA))]
        vai_bib(P, 'tutti'); n = P.evaluate("() => [document.querySelectorAll('.rm-bi [data-ogg]').length, Stato.tutti('libro').filter(l => l.pdf.length).length]"); vai_bib(P, 'riquadro aperto'); P.locator('.rm-pan [data-v=leggi]').click(); P.wait_for_function("() => /1 \\/ 4/.test(document.body.innerText) && [...document.querySelectorAll('canvas')].some(c => c.width > 50 && c.getClientRects().length)", timeout=20000)
        ok(n == [22, 22] and not male and not P.err, 'L %d px: Biblioteca, libri %s, «Leggi» apre il PDF, %d livelli %s %s' % (w, n, len(BIB), male[:6], P.err[:1])); ctx.close()
    b.close()
srv.shutdown(); ok(impronta() == prima_di_tutto, '0 i file non sono cambiati durante il controllo'); ok(not any('Traceback (most' in x.testo or 'Exception in thread' in x.testo for x in (sys.stderr, sys.stdout)), '0 nessun errore di Python stampato durante il controllo'); print('impronta %s, %d file' % prima_di_tutto); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
