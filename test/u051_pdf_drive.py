"""U-051: un PDF della Biblioteca preso da Drive ha una sola copia sul dispositivo, con versione = modifiedTime di Drive.
Biblioteca.file (quiz, indice) e il lettore leggono la stessa cache: un solo download; il lettore conta le pagine alla
prima apertura; una nuova versione su Drive si riscarica e la vecchia esce dalla cache; senza rete si usa l'ultima.
Drive simulato solo al confine remoto (metadati e download)."""
import os, tempfile, json
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.join(QUI, '..', 'dist'))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
src = open(os.path.join(QUI, 'v063_centro.py'), encoding='utf8').read(); ns = {}; exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')], ns)
f = os.path.join(tempfile.mkdtemp(), 'Manuale.pdf'); ns['pdf_libro'](f); PDF = open(f, 'rb').read()
err = []; scaricati = []; meta = {'v': '2026-01-01T10:00:00.000Z', 'rete': True}
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def drive(route):
    u = route.request.url
    if 'alt=media' in u: scaricati.append(u); return route.fulfill(status=200, content_type='application/pdf', body=PDF)
    if not meta['rete']: return route.abort()
    route.fulfill(status=200, content_type='application/json', body=json.dumps({'modifiedTime': meta['v']}))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(bypass_csp=True, viewport={'width': 360, 'height': 800})
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.route('https://www.googleapis.com/drive/v3/files/drv-u051*', drive)
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("""async () => { Drive.firma = (u, o) => fetch(u, o); await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
      await Stato.salva({ id: 'libro-u051', type: 'libro', updatedAt: 0, nome: 'Manuale', materia: 'Chimica', fonte: 'auto', mappa: null, pdf: [{ nome: 'Manuale.pdf', id: 'drv-u051' }] }, true); }""")
    n = pg.evaluate("async () => (await Biblioteca.file('drv-u051')).blob.size")
    ok(n == len(PDF) and len(scaricati) == 1, 'A Biblioteca.file scarica il PDF di Drive una volta (%d byte, %d download)' % (n, len(scaricati)))
    chiavi = lambda: pg.evaluate("async () => (await (await caches.open('imc-pdf')).keys()).map(r => decodeURIComponent(r.url.split('/__pdf/')[1]))")
    ok(chiavi() == ['drv-u051@' + meta['v']], 'B una sola chiave in cache, versione = modifiedTime: %s' % chiavi())
    pg.evaluate("async () => { await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'); const l = Stato.prendi('libro-u051'); await Lettore.apri(l, l.pdf[0], 1); }")
    pg.wait_for_selector('.pdf-tela')
    ok(len(scaricati) == 1, 'C il lettore usa la stessa copia: nessun secondo download (%d)' % len(scaricati))
    pg.wait_for_function("() => (Stato.prendi('libro-u051').pdf[0].pagine > 0)")
    ok(pg.evaluate("Stato.prendi('libro-u051').pdf[0].pagine") == pg.evaluate("async () => TestoPdf.con(new Blob([(await Biblioteca.file('drv-u051')).blob]), async d => d.numPages)"), 'D pagine contate alla prima apertura')
    pg.keyboard.press('Escape')
    meta['v'] = '2026-02-01T10:00:00.000Z'
    pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { Drive.firma = (u, o) => fetch(u, o); await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); await Biblioteca.file('drv-u051'); }")
    ok(len(scaricati) == 2 and chiavi() == ['drv-u051@' + meta['v']], 'E nuova versione su Drive: riscaricata, la vecchia esce dalla cache (%d, %s)' % (len(scaricati), chiavi()))
    meta['rete'] = False
    pg.reload(); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { Drive.firma = (u, o) => fetch(u, o); await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); await Biblioteca.file('drv-u051'); }")
    ok(len(scaricati) == 2, 'F metadati non raggiungibili: si usa l’ultima versione in cache, nessun download (%d)' % len(scaricati))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err)); raise SystemExit(1 if err else 0)
