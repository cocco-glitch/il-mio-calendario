"""05/12 (simulazione studente, intervento 8): pdf.js servito dall'app (lib/pdfjs-3.11.174), non da cdnjs.
1) caricaPdfJs carica script e worker dalla stessa origine, con cdnjs irraggiungibile, e legge un PDF vero;
2) il service worker mette pdf.js nella cache «imc-lib» all'install: offline, dopo un ricaricamento, i PDF si aprono ancora;
3) nessuna richiesta verso cdnjs."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# PDF minimo di 1 pagina con testo (oggetti a offset calcolati)
def pdf_minimo(testo):
    ogg = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
           '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>', None,
           '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    flusso = 'BT /F1 14 Tf 20 100 Td (%s) Tj ET' % testo
    ogg[3] = '<< /Length %d >>\nstream\n%s\nendstream' % (len(flusso), flusso)
    out, pos = '%PDF-1.4\n', []
    for i, o in enumerate(ogg):
        pos.append(len(out)); out += '%d 0 obj\n%s\nendobj\n' % (i + 1, o)
    x = len(out); out += 'xref\n0 %d\n0000000000 65535 f \n' % (len(ogg) + 1) + ''.join('%010d 00000 n \n' % p for p in pos)
    out += 'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(ogg) + 1, x)
    return list(out.encode('latin-1'))
PDF = pdf_minimo('Membrana cellulare e trasporto')
LEGGI = """async (b) => { const L = await caricaPdfJs(); const doc = await L.getDocument({ data: new Uint8Array(b) }).promise;
  const p = await doc.getPage(1), t = await p.getTextContent(); return { pagine: doc.numPages, testo: t.items.map(x => x.str).join(' '), worker: L.GlobalWorkerOptions.workerSrc }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT')
    cdn = []
    ctx.route('**/cdnjs.cloudflare.com/**', lambda r: (cdn.append(r.request.url), r.abort()))
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    r = pg.evaluate(LEGGI, PDF)
    ok(r['pagine'] == 1 and 'Membrana cellulare' in r['testo'], 'pdf.js locale legge un PDF (%s)' % r['testo'])
    ok(r['worker'].startswith('lib/pdfjs-3.11.174/'), 'worker dalla stessa origine (%s)' % r['worker'])
    # service worker: pdf.js nella cache «imc-lib»
    # l'app registra il service worker solo in https (sito vero): qui lo registro come test/v050_aggiorna.py
    pg.evaluate("""async () => { await navigator.serviceWorker.register('sw.js'); await navigator.serviceWorker.ready;
      for (let i = 0; i < 50 && !navigator.serviceWorker.controller; i++) await new Promise(r => setTimeout(r, 100)); return 0; }""")
    pg.wait_for_function("""(async () => { const c = await caches.open('imc-lib'); const k = await c.keys(); return k.filter(x => /lib\\/pdfjs-3\\.11\\.174\\/pdf(\\.worker)?\\.min\\.js$/.test(x.url)).length === 2; })()""", timeout=20000)
    ok(True, 'service worker: pdf.min.js e pdf.worker.min.js nella cache «imc-lib»')
    # offline: nuova pagina controllata dal service worker, pdf.js dalla cache
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function("!!navigator.serviceWorker.controller", timeout=15000)
    ctx.set_offline(True)
    pg.reload(); pg.wait_for_selector('.tabbar', timeout=20000)
    try:
        r = pg.evaluate(LEGGI, PDF)
        ok(r['pagine'] == 1 and 'Membrana cellulare' in r['testo'], 'offline: il PDF si apre ancora (%s)' % r['testo'])
    except Exception as e:
        ok(False, 'offline: il PDF si apre ancora (%s)' % str(e)[:200])
    ctx.set_offline(False)
    ok(not cdn, 'nessuna richiesta verso cdnjs (%s)' % cdn[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
