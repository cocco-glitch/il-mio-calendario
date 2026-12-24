"""R21 (08/12): service worker con una sola versione dell'app per volta.
K-09: prima di «Aggiorna» la rete prima mescolava file nuovi (dal server) e vecchi (dalla cache), e salvava i nuovi nella cache
      della versione vecchia; un chunk mancante, offline, riceveva index.html ed era eseguito come script.
U-180: dentro una versione i file dell'app arrivano dalla cache (avvio a caldo senza aspettare la rete).
U-170: il worker risponde con la versione dell'app (prima: l'id della build, «v0.74.0 → vmxavvyr6»).
U-049: un aggiornamento non cancella la cache dei dati `imc-testo-pdf` (testo estratto dai PDF); l'elenco dei file è generato dalla build.
Il server è una copia di dist/, così il test cambia i file «sul server» come farebbe un rilascio."""
import os, shutil, tempfile
from playwright.sync_api import sync_playwright
from comune import servi, attendi_async

dist = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
tmp = tempfile.mkdtemp(); radice = os.path.join(tmp, 'd'); shutil.copytree(dist, radice)
srv, _ = servi(radice)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

VERSIONE_SW = """() => new Promise(ok => { const c = new MessageChannel(); c.port1.onmessage = e => ok(String(e.data)); navigator.serviceWorker.controller.postMessage('versione?', [c.port2]); setTimeout(() => ok(''), 3000); })"""
TIPO = """async (u) => { try { const r = await fetch(u); return r.status + ' ' + (r.headers.get('content-type') || ''); } catch (e) { return 'errore di rete'; } }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { await navigator.serviceWorker.register('sw.js'); await navigator.serviceWorker.ready; }")
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function('() => (!!navigator.serviceWorker.controller)')
    app = pg.evaluate('VERSIONE')

    # --- U-170: la risposta del worker contiene la versione dell'app ---
    v = pg.evaluate(VERSIONE_SW)
    ok(v.split('+')[0] == app, 'U-170: il worker risponde con la versione dell’app (%s, app %s)' % (v, app))

    # --- U-049: precache = tutti i file dell'app (generato dalla build), con le esclusioni dichiarate ---
    nella = set(pg.evaluate("""async () => { const k = (await caches.keys()).find(n => n.startsWith('imc-') && (n.includes('+') || /^imc-(app-)?[a-z0-9]{8,}$/.test(n)));
      return (await (await caches.open(k)).keys()).map(r => new URL(r.url).pathname.replace(/^\\//, '')); }"""))
    attesi = {f for f in os.listdir(radice) if os.path.isfile(os.path.join(radice, f))} | {'icone/' + f for f in os.listdir(os.path.join(radice, 'icone'))} | {d + '/' + f for d in ('font',) for f in os.listdir(os.path.join(radice, d))}
    fuori = {'sw.js', '.nojekyll', 'anteprima.html', 'font/OFL.txt'}
    # audit n. 16 (19/12): icone e font (le voci eSpeak fino alla V1 del 20/12) stanno in «imc-statici» (conservata fra le versioni, test/sw_statici.py)
    statici = {f for f in attesi if f.split('/')[0] in ('icone', 'font')} - fuori
    nella_statici = set(pg.evaluate("async () => (await (await caches.open('imc-statici')).keys()).map(r => new URL(r.url).pathname.replace(/^\\//, ''))"))
    ok(attesi - fuori - statici <= nella, 'U-049: ogni file dell’app è nella cache della versione (mancano: %s)' % sorted(attesi - fuori - statici - nella))
    ok(statici and statici <= nella_statici, 'U-049: icone e font sono in imc-statici (mancano: %s)' % sorted(statici - nella_statici))

    # --- K-09 / U-180: un file cambiato sul server non entra nella versione in uso prima di «Aggiorna» ---
    with open(os.path.join(radice, 'aiuti.js'), 'a', encoding='utf-8') as f: f.write('\n/*VERSIONE-NUOVA*/\n')
    t = pg.evaluate("async () => (await (await fetch('aiuti.js?v=' + VERSIONE + '&b=' + BUILD)).text()).includes('VERSIONE-NUOVA')")
    ok(not t, 'K-09: con la versione in uso un chunk arriva dalla cache, non il nuovo dal server')
    # tutte le voci di aiuti.js nella cache (la rete prima ne aggiungeva una con ?v= accanto a quella dell'installazione)
    t = pg.evaluate("async () => { const k = (await caches.keys()).filter(n => /^imc-[a-z0-9]{8,}$/.test(n)); let n = 0; for (const c of k) for (const r of await (await caches.open(c)).matchAll('aiuti.js', { ignoreSearch: true })) if ((await r.text()).includes('VERSIONE-NUOVA')) n++; return n > 0; }")
    ok(t is False, 'K-09: il file nuovo non è finito nella cache della versione vecchia (%s)' % t)

    # --- K-09: un chunk che manca non riceve index.html (eseguito come script) ---
    ctx.set_offline(True)
    r = pg.evaluate(TIPO, 'manca-' + 'x' * 6 + '.js')
    ok('text/html' not in r, 'K-09: offline, un .js che manca non riceve index.html (%s)' % r)
    r = pg.evaluate("async () => { try { await caricaChunk('manca-chunk.js', () => false); return 'caricato'; } catch (e) { return 'rifiutato'; } }")
    ok(r == 'rifiutato', 'K-09: caricaChunk rifiuta un chunk che non c’è (%s)' % r)
    pg.reload(); pg.wait_for_selector('.tabbar')
    ok(pg.locator('.tabbar').is_visible(), 'offline l’app si apre dalla cache (navigazione → index.html)')
    ctx.set_offline(False)

    # --- K-09: caricaChunk rifiuta un file che si carica ma non definisce ciò che serve ---
    r = pg.evaluate("async () => { try { await caricaChunk('suoni.js', () => false); return 'caricato'; } catch (e) { return 'rifiutato'; } }")
    ok(r == 'rifiutato', 'K-09: caricaChunk rifiuta un file che non definisce il modulo atteso (%s)' % r)

    # --- U-049: un aggiornamento del worker non cancella le cache dei dati ---
    pg.evaluate("async () => { for (const n of ['imc-testo-pdf']) await (await caches.open(n)).put('/__prova-' + n, new Response('x')); }")
    # rilascio nuovo: stesso worker con un altro id di build (come fa build.mjs a ogni build)
    vecchia = pg.evaluate("async () => (await caches.keys()).find(n => /^imc-[a-z0-9]{8,}$/.test(n))")
    with open(os.path.join(radice, 'sw.js'), encoding='utf-8') as f: testo_sw = f.read()
    with open(os.path.join(radice, 'sw.js'), 'w', encoding='utf-8') as f: f.write(testo_sw.replace(vecchia[4:], 'zzzzzzzz'))
    pg.evaluate("""async () => { const reg = await navigator.serviceWorker.getRegistration(); await reg.update();
      const w = reg.installing || reg.waiting; if (w && w.state !== 'installed') await new Promise(ok => w.addEventListener('statechange', () => w.state === 'installed' && ok()));
      await new Promise(ok => { navigator.serviceWorker.addEventListener('controllerchange', ok, { once: true }); reg.waiting.postMessage('salta'); }); }""")
    pg.wait_for_selector('.tabbar')
    # l'attivazione (dove il worker pulisce le cache) finisce dopo la ricarica: si aspetta lo stato «activated» del worker nuovo
    attendi_async(pg, "async (v) => !(await caches.keys()).includes(v)", vecchia, timeout=10000)
    # il contenuto, non il nome: l'app alla ricarica ricrea la cache vuota con caches.open
    resta = pg.evaluate("async () => [!!(await (await caches.open('imc-testo-pdf')).match('/__prova-imc-testo-pdf')), (await (await caches.open('imc-lib')).keys()).length > 0]")
    ok(resta == [True, True], 'U-049: dopo «Aggiorna» il testo dei PDF (imc-testo-pdf) e pdf.js (imc-lib) restano (%s)' % resta)
    vecchie = pg.evaluate("async () => (await caches.keys()).filter(n => n.includes('+') || /^imc-(app-)?[a-z0-9]{8,}$/.test(n))")
    ok(vecchie == ['imc-zzzzzzzz'], 'dopo «Aggiorna» resta solo la cache della versione nuova (%s)' % vecchie)
    b.close()
srv.shutdown(); shutil.rmtree(tmp, ignore_errors=True)
for e in err:
    if e.startswith('pageerror'): print(' FAIL ' + e[:300])
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
