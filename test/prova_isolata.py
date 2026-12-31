"""24/12/2026 (rilievo di D): la pagina di prova delle figure (docs/scouting/figura-si-apre/prova-app) non tocca il calendario vero, anche se è aperto in un'altra scheda
della stessa origine. Il canale fra schede e i lucchetti avevano lo stesso nome: la lezione finta finiva SALVATA nei dati veri. Qui le due app stanno sulla stessa origine e una terza
pagina, senza app, guarda gli archivi veri e ascolta il canale.
- A la prova si riempie e si usa: nei dati veri (memoria, database, archivio locale, copie dei PDF) non arriva niente, e sul canale non passa niente;
- B il calendario vero salva: la prova non lo riceve. Un cambio nell'archivio locale vero non le fa arrivare l'evento;
- C lucchetti, database, copie e service worker della prova hanno un nome loro o non ci sono;
- E «cancella tutto» in una delle due non tocca l'altra. Senza la Cache API del browser (iPad dentro Claude, 24/12) la prova ha le sue figure lo stesso; Claude che si presenta dopo: la voce c'è;
- F e solo la voce, comunque scriva il suo nome (assegnazione, valore, getter, Reflect, defineProperties);
- G nell'app nessun window.open senza «noopener» o senza indirizzo;
- D di Claude la prova usa solo la voce: dati, connettori, AI, file e utente non sono raggiungibili; la rete solo verso la sua cartella.
Due calendari veri: quello del sito (dist/) e quello di Claude (dist-artefatto/). Uso: python3 test/prova_isolata.py"""
import glob, json, os, re, subprocess, tempfile
from playwright.sync_api import sync_playwright
from comune import artefatto, finche, servi
R = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); err = []
def ok(c, t):
    print(('  ok  ' if c else ' FAIL ') + t); c or err.append(t)
for x in ('build-artefatto.mjs', 'docs/scouting/figura-si-apre/prova-app/prepara.mjs'): subprocess.run(['node', x], cwd=R, check=True, stdout=subprocess.DEVNULL)
T = tempfile.mkdtemp(); PRE = 'prova-figure:'
for a, b in (('sito', 'dist'), ('claude', 'dist-artefatto'), ('prova', 'dist-prova-figure')): os.symlink(artefatto() if a == 'claude' else os.path.join(R, b), os.path.join(T, a))
open(os.path.join(T, 'spia.html'), 'w').write('<!doctype html><title>spia</title>')
SPIA = "() => { window.__m = []; window.__c = new BroadcastChannel('il-mio-calendario'); __c.onmessage = e => __m.push(JSON.stringify(e.data)); __c.postMessage({ ciao: 1 }); }"
# tutto ciò che c'è negli archivi dell'origine, diviso fra nomi della prova e nomi veri
TUTTO = """async pre => { const o = { db: {}, suoi: [], cache: {}, suoiCache: [], ls: { ...localStorage }, lucchetti: [] };
  for (const { name } of await indexedDB.databases()) { if (name.startsWith(pre)) { o.suoi.push(name); continue; }
    const d = await new Promise((s, n) => { const r = indexedDB.open(name); r.onsuccess = () => s(r.result); r.onerror = () => n(r.error); });
    for (const st of d.objectStoreNames) o.db[name + '/' + st] = JSON.stringify(await new Promise(s => { const r = d.transaction(st).objectStore(st).getAll(); r.onsuccess = () => s(r.result); })); d.close(); }
  for (const k of await caches.keys()) k.startsWith(pre) ? o.suoiCache.push(k) : o.cache[k] = (await (await caches.open(k)).keys()).map(r => r.url);
  o.lucchetti = (await navigator.locks.query()).held.map(l => l.name); return o; }"""
CLAUDE = "window.__chiesti = []; window.claude = { use: async c => { __chiesti.push(c); return c === 'tts' ? { finta: true } : new Proxy({}, { get: (t, k) => k === 'then' ? undefined : async () => { __chiesti.push(c + '.' + String(k)); return null; } }); } };"
pieni = lambda x: {k: v for k, v in x['db'].items() if v != '[]'}   # il calendario vero crea da sé, dopo l'avvio, l'archivio vuoto delle registrazioni
FOTOGRAMMI = "async () => { for (let i = 0; i < 30; i++) await new Promise(requestAnimationFrame); }"
# 27/12 (chiesto da D): dove la prova non può coprire window.open, un indirizzo vuoto o senza «noopener» darebbe a un'altra scheda la presa su questa
aperture = [(os.path.basename(f), x) for d in ('src', 'src/su-richiesta') for f in sorted(glob.glob(os.path.join(R, d, '*.ts'))) for x in re.findall(r"\bopen\(([^()]*(?:\([^()]*\)[^()]*)*)\)", '\n'.join(re.findall(r'window\.open\(.*', open(f, encoding='utf8').read())))]
male = [x for x in aperture if 'noopener' not in x[1] or re.match(r"""\s*(''|""|``|,|$)""", x[1])]; ok(len(aperture) >= 2 and not male, 'G window.open: %d nell’app, tutte con un indirizzo e «noopener» %s' % (len(aperture), male))
srv, BASE = servi(T)
with sync_playwright() as p:
    b = p.chromium.launch()
    for vera in ('sito', 'claude'):
        ctx = b.new_context(locale='it-IT'); fuori = []; ctx.on('request', lambda r: fuori.append(r.url) if r.url.startswith('http') and not r.url.startswith(BASE) else None)
        V = ctx.new_page(); V.goto(BASE + vera + '/index.html'); V.wait_for_selector('.tabbar'); V.evaluate("async () => { await Stato.salva({ id: 'vero1', type: 'appunto', updatedAt: 0, titolo: 'Appunto vero', testo: 'mio' }); await Stato.scritto(); await (await caches.open('imc-pdf')).put('/__pdf/vero', new Response('vero')); }")
        S = ctx.new_page(); S.goto(BASE + 'spia.html'); S.evaluate(SPIA); S.wait_for_function("() => __m.length > 0")   # la vera ha risposto: da qui sa di non essere sola
        # 26/12: il calendario vero chiede Google e crea l'archivio delle registrazioni da sé, poco dopo l'avvio: arrivati dopo questa riga sembravano della prova
        finche(V, lambda: (vera != 'sito' or any('gsi/client' in x for x in fuori)) and V.evaluate("() => indexedDB.databases().then(l => l.some(d => d.name === 'imc-audio'))"))
        prima = S.evaluate(TUTTO, PRE); ids = V.evaluate("() => [...Stato.rec.keys()].sort()"); S.evaluate("() => { __m.length = 0; }"); fuori.clear()
        P = ctx.new_page(); perr = []; P.on('pageerror', lambda e: perr.append(str(e))); P.add_init_script(CLAUDE); P.goto(BASE + 'prova/index.html')
        P.get_by_text('Apri la lezione', exact=True).click(timeout=30000); P.wait_for_selector('.lz-testo .lz-rim', timeout=20000); P.evaluate("async () => { localStorage.setItem('imc-prova', 'finta'); await Stato.scritto(); }"); P.evaluate(FOTOGRAMMI)
        dopo = S.evaluate(TUTTO, PRE); ok(P.evaluate("() => !!Stato.prendi('prova-sinapsi') && !!Stato.prendi('lz-prova-sinapsi')"), 'A %s: la prova ha la sua lezione' % vera)
        ok(V.evaluate("() => [...Stato.rec.keys()].sort()") == ids and 'sinapsi' not in json.dumps([dopo['db'], dopo['cache'], dopo['ls']]) and dopo['ls'].get('imc-prova') is None, 'A %s: niente della prova nei dati veri (in memoria %s)' % (vera, [x for x in V.evaluate("() => [...Stato.rec.keys()]") if x not in ids]))
        m = S.evaluate("() => __m"); ok(m == [], 'A %s: la prova non dice niente sul canale vero (%s)' % (vera, [x[:80] for x in m[:3]]))
        if vera == 'claude':   # il nome window.claude bloccato dall'host: si copre lo stesso; se non si può, l'app non parte
            for come, js in (('nome bloccato', CLAUDE + " Object.defineProperty(window, 'claude', { value: window.claude, writable: false, configurable: false });"), ('tutto bloccato', CLAUDE + " Object.defineProperty(window, 'claude', { value: Object.freeze(window.claude), writable: false, configurable: false });")):
                Q = ctx.new_page(); Q.add_init_script(js); Q.goto(BASE + 'prova/index.html', wait_until='commit'); Q.wait_for_selector('#ferma, .foglio-prova')
                x = Q.evaluate("async () => [!!document.querySelector('#ferma'), typeof Stato !== 'undefined', document.querySelector('#ferma') ? null : !!await claude.use('db')]"); ok(x == ([True, False, None] if come == 'tutto bloccato' else [False, True, False]), 'D %s: %s (%s)' % (come, 'la prova non parte' if x[0] else 'coperto', x)); Q.close()
        P.evaluate("() => { window.__ev = 0; addEventListener('storage', () => __ev++); }"); S.evaluate("() => { __m.length = 0; localStorage.setItem('imc-spia', '1'); }")
        V.evaluate("async () => { await Stato.salva({ id: 'vero2', type: 'appunto', updatedAt: 0, titolo: 'Scritto dopo', testo: 'mio' }); await Stato.scritto(); }"); S.wait_for_function("() => __m.some(x => x.includes('vero2'))"); P.evaluate(FOTOGRAMMI)
        ok(P.evaluate("() => [...Stato.rec.keys()].filter(k => k.startsWith('vero'))") == [] and P.evaluate("() => __ev") == 0 and P.evaluate("() => localStorage.getItem('imc-spia')") is None, 'B %s: la prova non riceve i dati veri né gli eventi dell archivio (%s)' % (vera, P.evaluate("() => [[...Stato.rec.keys()].filter(k => k.startsWith('vero')), __ev]")))
        nuovi = [x for x in dopo['lucchetti'] if not x.startswith(PRE)]; ok(sorted(nuovi) == sorted(prima['lucchetti']) and any(x.startswith(PRE) for x in dopo['lucchetti']), 'C %s: i lucchetti della prova hanno un nome loro (%s)' % (vera, dopo['lucchetti']))
        ok(set(dopo['db']) == set(prima['db']) and set(dopo['cache']) == set(prima['cache']) and dopo['suoi'], 'C %s: database e copie con un nome loro (%s, %s)' % (vera, dopo['suoi'], dopo['suoiCache']))
        x = P.evaluate("async () => [(await indexedDB.databases()).length, await (await caches.open('imc-pdf')).match('/__pdf/vero') ? 1 : 0, await navigator.locks.query().then(q => q.held.length), await navigator.serviceWorker.register('sw.js').then(() => 'registrato', () => 'no'), (await navigator.serviceWorker.getRegistrations()).length]")
        ok(x[0] == x[1] == x[2] == 0 and x[3:] == ['no', 0], 'C %s: la prova non vede gli archivi veri e non installa il service worker (%s)' % (vera, x))
        x = P.evaluate("async () => { const o = {}; for (const c of ['db', 'mcp', 'sample', 'downloads', 'user', 'dictation', 'tts']) o[c] = !!await claude.use(c); return o; }"); q = P.evaluate("() => [...new Set(__chiesti)]")
        ok([k for k, v in x.items() if v] == ['tts'] and set(q) <= {'tts'}, 'D %s: di Claude solo la voce (dati %s, chiesti %s)' % (vera, x, q))
        x = P.evaluate("async () => { const o = []; for (const u of ['https://www.googleapis.com/', 'https://api.anthropic.com/', 'https://ntfy.sh/']) o.push(await fetch(u, { mode: 'no-cors' }).then(() => 'passa', () => 'fermato')); return o; }"); csp = P.evaluate("() => document.querySelector('meta[http-equiv=Content-Security-Policy]').content")
        ok('http' not in csp and set(x) == {'fermato'} and not fuori, 'D %s: niente rete fuori dalla sua cartella (%s, %s)' % (vera, x, fuori[:2])); ok(not perr, 'D %s: nessun errore di pagina %s' % (vera, perr[:2]))
        prima = S.evaluate(TUTTO, PRE); P.evaluate("() => Privacy.svuotaAccount()"); P.evaluate(FOTOGRAMMI); d = S.evaluate(TUTTO, PRE); ok(pieni(d) == pieni(prima) and d['ls'] == prima['ls'] and d['cache'] == prima['cache'], 'E %s: «cancella tutto» nella prova non tocca i dati veri' % vera)
        P.evaluate("async () => { await Stato.salva({ id: 'suo', type: 'appunto', updatedAt: 0, titolo: 'Suo', testo: 'x' }); await Stato.scritto(); }"); V.evaluate("() => Privacy.svuotaAccount()"); P.evaluate(FOTOGRAMMI); ok(P.evaluate("() => !!Stato.prendi('suo')") and not V.evaluate("() => !!Stato.prendi('vero1')"), 'E %s: «cancella tutto» nel calendario vero non tocca la prova' % vera); ctx.close()
    for nome, js in (('Cache API vietata', "CacheStorage.prototype.open = async () => { throw new DOMException('no', 'SecurityError'); };"), ('Cache API assente', "delete window.CacheStorage; Object.defineProperty(window, 'caches', { configurable: true, value: undefined });"), ('Claude arriva dopo', "setTimeout(() => Object.defineProperty(window, 'claude', { value: { use: async c => c === 'tts' ? { speak: async () => 0, stop() {} } : null } }), 0);")):
        ctx = b.new_context(locale='it-IT'); P = ctx.new_page(); perr = []; P.on('pageerror', lambda e: perr.append(str(e))); P.add_init_script(js); P.goto(BASE + 'prova/index.html'); P.get_by_text('Apri la lezione', exact=True).click(timeout=30000)
        try: P.wait_for_selector('.lz-testo .lz-rim', timeout=10000); si = True
        except Exception: si = False
        if nome[-1] == 'a':   # la prova da sola: niente, neanche vuoto, con un nome del calendario vero
            P.evaluate("() => Privacy.svuotaAccount()"); S = ctx.new_page(); S.goto(BASE + 'spia.html'); x = S.evaluate("() => indexedDB.databases().then(a => a.map(d => d.name))"); ok(x and all(k.startswith(PRE) for k in x), 'E la prova da sola crea solo archivi suoi (%s)' % x)
        ok(si and not perr and (nome[0] != 'C' or nome[1] == 'a' or P.evaluate("() => VoceStudio.claude().then(Boolean)")), 'E %s: le figure ci sono%s %s' % (nome, ' e la voce di Claude risponde' if nome[1] == 'l' else '', perr[:1])); ctx.close()
    # F Claude che si presenta dopo di noi, in ogni modo in cui si può scrivere quel nome: resta solo la voce (24/12, rilievo di D: con defineProperty tornavano db, mcp e il resto)
    OSP = "window.__chiesti = []; const osp = { use: async c => { __chiesti.push(c); return { speak: async () => 0, stop() {} }; } };"
    for nome, js in (('assegnazione', "window.claude = osp"), ('valore', "Object.defineProperty(window, 'claude', { value: osp })"), ('getter', "Object.defineProperty(window, 'claude', { configurable: true, get: () => osp })"),
                     ('Reflect', "Reflect.defineProperty(window, 'claude', { value: osp })"), ('defineProperties', "Object.defineProperties(window, { claude: { value: osp } })")):
        for quando, poi in (('subito dopo', "queueMicrotask(() => { %s; });"), ('ad app avviata', "addEventListener('load', () => setTimeout(() => { %s; }, 300));")):
            ctx = b.new_context(locale='it-IT', service_workers='block'); P = ctx.new_page(); perr = []; P.on('pageerror', lambda e: perr.append(str(e)))
            P.route('**/isola.js', lambda r: r.fulfill(content_type='text/javascript', body=open(os.path.join(R, 'dist-prova-figure', 'isola.js'), encoding='utf8').read() + '\n{ ' + OSP + (poi % js) + ' }'))
            P.goto(BASE + 'prova/index.html'); P.wait_for_function("() => window.claude && typeof Stato !== 'undefined'", timeout=20000)
            x = P.evaluate("async () => { const o = []; for (const c of ['db', 'mcp', 'sample', 'downloads', 'user', 'dictation', 'tts']) if (await claude.use(c)) o.push(c); return [o, [...new Set(__chiesti)]]; }")
            ok(x == [['tts'], ['tts']] and not perr, 'F Claude %s, con %s: solo la voce %s %s' % (quando, nome, x, perr[:1])); ctx.close()
    b.close()
srv.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
