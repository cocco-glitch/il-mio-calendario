"""R1 allineamento (06/12/2026), intervento 1: una sola connessione all'archivio.
- DB.apri() chiamato a sessione avviata (Cattura.riprendiConsolidamenti rilegge ciò che ha scritto un'altra finestra)
  riusa la connessione IndexedDB già aperta: niente seconda indexedDB.open, niente tentativi né riassorbimento ripetuti.
- Se l'app era in ripiego (localStorage) e l'archivio completo torna disponibile a metà sessione, il modo passa a 'idb',
  i dati del ripiego tornano in IndexedDB e l'avviso fisso «⚠ Archivio ridotto» sparisce (gli altri avvisi fissi restano).
- Se l'archivio torna prima che l'avviso compaia (800 ms dall'avvio), l'avviso non compare affatto."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# IndexedDB guastabile da localStorage ('1' = open sempre rotto) e contatore delle aperture dell'archivio dell'app
GUASTI = """(() => {
  window.__aperture = 0; const o = IDBFactory.prototype.open;
  IDBFactory.prototype.open = function (...a) {
    if (a[0] === 'il-mio-calendario') {
      if (localStorage.getItem('__rompiIdb') === '1') throw new DOMException('IDB di prova rotto', 'InvalidStateError');
      window.__aperture++;
    }
    return o.apply(this, a);
  };
})();"""
AVVISI = "() => Array.from(document.querySelectorAll('#avvisi .avviso'), x => x.textContent)"
IN_IDB = "(id) => new Promise(ok => { const q = indexedDB.open('il-mio-calendario'); q.onsuccess = () => { const g = q.result.transaction('records').objectStore('records').get(id); g.onsuccess = () => { ok(g.result ? g.result.titolo : null); q.result.close(); }; }; })"
ERR_ARCHIVIO = "() => JSON.parse(localStorage['imc-errori'] || '[]').filter(x => x.c === 'archivio').reduce((s, x) => s + x.n, 0)"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.add_init_script(GUASTI)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))

    # 1. Archivio sano: una rilettura a sessione avviata non apre una seconda connessione
    pg.goto(url); pg.wait_for_selector('.tabbar'); pg.wait_for_timeout(1500)
    ok(pg.evaluate('DB.modo') == 'idb' and pg.evaluate('window.__aperture') == 1, 'avvio: archivio completo, una sola apertura (%s)' % pg.evaluate('window.__aperture'))
    pg.evaluate("Stato.salva({ id: 'r1a-task', type: 'task', updatedAt: Date.now(), titolo: 'Scritto prima', priorita: 0, fatto: false }); Stato.scritto()")
    # un'altra finestra scrive direttamente in IndexedDB
    pg.evaluate("() => new Promise(ok => { const q = indexedDB.open('il-mio-calendario'); q.onsuccess = () => { const t = q.result.transaction('records', 'readwrite'); t.objectStore('records').put({ id: 'r1a-altra', type: 'task', updatedAt: Date.now(), titolo: 'Da un’altra finestra', priorita: 0, fatto: false }); t.oncomplete = () => { q.result.close(); ok(); }; }; })")
    aperte = pg.evaluate('window.__aperture')   # le due aperture di prova qui sopra non sono dell'app
    letti = pg.evaluate("DB.apri().then(a => a.map(r => r.id))")
    ok('r1a-altra' in letti and 'r1a-task' in letti, 'la rilettura vede anche ciò che ha scritto l’altra finestra')
    ok(pg.evaluate('window.__aperture') == aperte, 'la rilettura riusa la connessione già aperta (prima: una seconda indexedDB.open a ogni rilettura)')
    pg.evaluate("DB.apri()"); pg.evaluate("DB.apri()")
    ok(pg.evaluate('window.__aperture') == aperte and pg.evaluate('DB.modo') == 'idb', 'tre riletture di fila: ancora nessuna connessione nuova')
    pg.evaluate("Stato.salva({ id: 'r1a-dopo', type: 'task', updatedAt: Date.now(), titolo: 'Dopo la rilettura', priorita: 0, fatto: false }); Stato.scritto()")
    ok(pg.evaluate(IN_IDB, 'r1a-dopo') == 'Dopo la rilettura', 'dopo le riletture i salvataggi vanno ancora in IndexedDB')

    # 2. Ripiego che finisce a metà sessione: modo 'idb', dati riassorbiti, avviso «Archivio ridotto» tolto (solo quello)
    pg.evaluate("localStorage['__rompiIdb'] = '1'"); pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_timeout(1200)
    ok(pg.evaluate('DB.modo') == 'ls' and any('Archivio ridotto' in a for a in pg.evaluate(AVVISI)), 'ripiego su localStorage con avviso fisso (%s)' % pg.evaluate(AVVISI))
    pg.evaluate("Stato.salva({ id: 'r1a-ls', type: 'task', updatedAt: Date.now(), titolo: 'Scritto nel ripiego', priorita: 0, fatto: false }); 0"); pg.wait_for_timeout(200)
    pg.evaluate("avviso('⚠ Avviso fisso di prova', 0)")
    av = pg.evaluate(AVVISI)
    ok(any('Archivio ridotto' in a for a in av) and any('Avviso fisso di prova' in a for a in av), 'prima del ritorno: i due avvisi fissi sono entrambi a schermo (%s)' % av)
    errori_prima = pg.evaluate(ERR_ARCHIVIO)
    pg.evaluate("localStorage.removeItem('__rompiIdb')")
    letti = pg.evaluate("DB.apri().then(a => a.map(r => r.id))")   # come Cattura.riprendiConsolidamenti
    pg.wait_for_timeout(200)
    av = pg.evaluate(AVVISI)
    ok(pg.evaluate('DB.modo') == 'idb', 'archivio completo tornato a metà sessione: il modo passa a idb')
    ok(not any('Archivio ridotto' in a for a in av), 'l’avviso «⚠ Archivio ridotto» non resta a schermo quando non vale più (%s)' % av)
    ok(any('Avviso fisso di prova' in a for a in av), 'gli altri avvisi fissi restano (%s)' % av)
    ok('r1a-ls' in letti and pg.evaluate(IN_IDB, 'r1a-ls') == 'Scritto nel ripiego' and pg.evaluate("localStorage['imc-records'] === undefined"),
       'il dato scritto nel ripiego è tornato in IndexedDB e la copia in localStorage è tolta')
    ok(pg.evaluate(ERR_ARCHIVIO) == errori_prima, 'nessun nuovo errore [archivio] nel registro')
    aperte = pg.evaluate('window.__aperture')
    pg.evaluate("DB.apri()")
    ok(pg.evaluate('window.__aperture') == aperte, 'dopo il ritorno dell’archivio, la rilettura successiva riusa la connessione')
    pg.evaluate("Stato.salva({ id: 'r1a-ls2', type: 'task', updatedAt: Date.now(), titolo: 'Dopo il ritorno', priorita: 0, fatto: false }); Stato.scritto()")
    ok(pg.evaluate(IN_IDB, 'r1a-ls2') == 'Dopo il ritorno', 'i salvataggi dopo il ritorno vanno in IndexedDB')

    # 3. L'archivio torna prima che scada il ritardo dell'avviso (800 ms): l'avviso non compare
    pg.evaluate("localStorage['__rompiIdb'] = '1'"); pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate("localStorage.removeItem('__rompiIdb'); DB.apri().then(() => 0)")
    pg.wait_for_timeout(1300)
    ok(pg.evaluate('DB.modo') == 'idb' and not any('Archivio ridotto' in a for a in pg.evaluate(AVVISI)), 'archivio tornato entro 800 ms: niente avviso «Archivio ridotto» (%s)' % pg.evaluate(AVVISI))
    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK r1_archivio: una sola connessione, ripiego che finisce a metà sessione senza avviso falso' if not err else 'FALLITO: ' + '; '.join(err))
