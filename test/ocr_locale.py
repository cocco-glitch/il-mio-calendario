# R6 U-043 (07/12/2026): l'OCR (Tesseract 5.1.1, motore wasm e lingue ita+eng) è servito dall'app da public/lib.
# Prova vera, con la CSP pubblicata e la rete esterna chiusa: una «pagina PDF» finta disegna un indice su un canvas,
# Tesseract la legge e nessuna richiesta esce dall'origine dell'app.
# Prima (jsDelivr): con la rete chiusa l'OCR non partiva mai, e motore e lingue (circa 10 MB) non si potevano verificare.
import sys, time
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

srv, BASE = servi()
errori, fail, fuori, lib = [], [], [], []
def ok(c, m):
    print(('  ok  ' if c else 'FAIL  ') + m)
    if not c: fail.append(m)

PAGINA = """() => ({ numPages: 1, getPage: async () => ({
  getViewport: ({ scale }) => ({ width: 900 * scale, height: 500 * scale }),
  render: ({ canvasContext: cx, viewport: v }) => { const k = v.width / 900; cx.fillStyle = '#000'; cx.font = (34 * k) + 'px serif';
    ['Indice', '1 Atomi e molecole 12', '2 Legami chimici 45', '3 Reazioni ed equilibri 78'].forEach((t, i) => cx.fillText(t, 60 * k, (90 + i * 90) * k));
    return { promise: Promise.resolve() }; } }) })"""

try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block')
        chiudi_rete(ctx, forza=True)
        pg = ctx.new_page()
        pg.on('pageerror', lambda e: errori.append(str(e)))
        def guarda(r):
            u = r.url
            if not u.startswith(BASE) and not u.startswith(('data:', 'blob:')): fuori.append(u)
            if '/lib/tesseract-5.1.1/' in u: lib.append(u.split('/lib/tesseract-5.1.1/', 1)[1])
        ctx.on('request', guarda)
        # 26/12: all'avvio l'app chiede il client di Google (bloccato). Si aspetta quella richiesta, poi si azzera: a macchina carica partiva dopo e finiva fra quelle dell'OCR
        with ctx.expect_event('request', lambda r: 'accounts.google.com/gsi/client' in r.url): pg.goto(BASE + 'index.html')
        pg.wait_for_function("() => typeof caricaChunk === 'function'")
        del fuori[:]   # da qui contano solo le richieste dell'OCR
        t0 = time.time()
        r = pg.evaluate("""async () => { await caricaChunk('ocr-pdf.js', () => typeof OcrPdf !== 'undefined');
            const pdf = (%s)();
            try { return { testo: await OcrPdf.pagina(pdf, 1) }; } catch (e) { return { errore: String(e.message || e) }; } }""" % PAGINA)
        dt = time.time() - t0
        testo = (r.get('testo') or '').lower()
        ok('errore' not in r, 'OCR avviato con la rete esterna chiusa (%s)' % (r.get('errore') or '%.1f s' % dt))
        ok(all(w in testo for w in ('indice', 'atomi', 'legami', 'reazioni')), 'testo riconosciuto: ' + repr(testo[:120]))
        ok(sum(1 for c in ('12', '45', '78') if c in testo) >= 2, 'numeri di pagina riconosciuti')
        ok(not fuori, 'nessuna richiesta fuori dall\'app durante l\'OCR: ' + str(fuori[:3]))
        ok({'tesseract.min.js', 'worker.min.js', 'lang/ita.traineddata.gz', 'lang/eng.traineddata.gz'} <= set(lib)
           and any(x.startswith('core/tesseract-core') for x in lib), 'libreria, worker, motore e lingue dai file dell\'app: ' + str(sorted(set(lib))))
        righe = pg.evaluate("t => Pianificatore.righeIndice(t).filter(v => v.pagina != null).length", r.get('testo') or '')
        ok(righe >= 2, 'il testo letto basta all\'indice (righe con pagina: %d)' % righe)
        ok(not errori, 'nessun errore di pagina ' + str(errori[:2]))
        # 26/12: le lingue non arrivano. Tesseract ingoia l'errore e non risponde mai: prima si aspettavano 2 minuti
        ctx.close(); ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block'); chiudi_rete(ctx, forza=True); ctx.route('**/lang/*', lambda r: r.fulfill(status=404, body='')); pg = ctx.new_page()
        pg.goto(BASE + 'index.html'); pg.wait_for_function("() => typeof caricaChunk === 'function'"); t0 = time.time()
        r = pg.evaluate("""async () => { await caricaChunk('ocr-pdf.js', () => typeof OcrPdf !== 'undefined'); const pdf = (%s)();
            return Promise.race([OcrPdf.pagina(pdf, 1).then(t => 'letto: ' + t, e => 'errore: ' + e.message), new Promise(f => setTimeout(f, 20000, 'muto da 20 s'))]); }""" % PAGINA)
        ok(r == 'errore: motore OCR non avviato', 'senza i file delle lingue lo dice subito (%s, %.1f s)' % (r, time.time() - t0))
        b.close()
finally:
    srv.shutdown()
print('TUTTO OK' if not fail else '%d FAIL' % len(fail))
sys.exit(1 if fail else 0)
