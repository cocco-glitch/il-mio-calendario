"""04/12: «Estrai indice» nella scheda Indice di un libro della Biblioteca. Legge le pagine d'indice del PDF e salva
le voci sul libro (pronte per quiz, piani e lettore); «Estrai di nuovo» con «Annulla»; PDF senza indice = messaggio chiaro.
A 360 la scheda non scorre di lato. Screenshot in test/artifacts/bib-indice-360.png."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
os.makedirs('test/artifacts', exist_ok=True)
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)

def pdf(pagine):
    """PDF minimo: una pagina per elenco di righe (Helvetica 14, una riga ogni 20 punti)."""
    n = len(pagine); kids = ' '.join('%d 0 R' % (3 + 2 * i) for i in range(n))
    ogg = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [%s] /Count %d >>' % (kids, n)]
    for i, righe in enumerate(pagine):
        flusso = ' '.join('BT /F1 14 Tf 72 %d Td (%s) Tj ET' % (720 - 20 * k, r) for k, r in enumerate(righe))
        ogg += ['<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>' % (3 + 2 * n, 4 + 2 * i),
                '<< /Length %d >>\nstream\n%s\nendstream' % (len(flusso), flusso)]
    ogg.append('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    d = bytearray(b'%PDF-1.4\n'); off = []
    for i, o in enumerate(ogg, 1): off.append(len(d)); d.extend(('%d 0 obj\n%s\nendobj\n' % (i, o)).encode('latin-1'))
    x = len(d); d.extend(('xref\n0 %d\n0000000000 65535 f \n' % (len(ogg) + 1)).encode())
    for o in off: d.extend(('%010d 00000 n \n' % o).encode())
    d.extend(('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(ogg) + 1, x)).encode())
    return list(d)

CON = pdf([['Biologia di prova'], ['Indice', '1 Le cellule ..... 1', '1.1 La membrana plasmatica ..... 2', '2 Il DNA ..... 3', '2.1 Replicazione del DNA ..... 4'],
           ['Le cellule'], ['La membrana'], ['Il DNA'], ['Replicazione']])
SENZA = pdf([['Dispensa'], ['Solo testo senza indice'], ['Altra pagina']])
PREPARA = """async ([a, b]) => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove());
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  await PdfCache.conserva('locale-bi1', new Uint8Array(a), 'v1'); await PdfCache.conserva('locale-bi2', new Uint8Array(b), 'v1');
  Stato.salva({ id: 'bi1', type: 'libro', updatedAt: 0, nome: 'Biologia di prova', materia: 'Biologia', fonte: 'auto', mappa: null, pdf: [{ nome: 'Biologia.pdf', id: 'locale-bi1', versione: 'v1', pagine: 6 }] }, true);
  Stato.salva({ id: 'bi2', type: 'libro', updatedAt: 0, nome: 'Dispensa', materia: 'Biologia', fonte: 'auto', mappa: null, pdf: [{ nome: 'Dispensa.pdf', id: 'locale-bi2', versione: 'v1', pagine: 3 }] }, true);
  vai('biblioteca'); }"""

def apri_indice(pg, nome):
    pg.locator('.bib-apri', has_text=nome).first.click(); pg.wait_for_selector('.bib-dettaglio')
    pg.locator('.bib-dettaglio .segmenti button', has_text='Indice').click(); pg.wait_for_selector('.bib-estrai')

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1])
    pg.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('main')")
    pg.evaluate(PREPARA, [CON, SENZA]); pg.wait_for_selector('.bib-riga'); pg.wait_for_timeout(200)
    apri_indice(pg, 'Biologia di prova')
    ok(pg.locator('.bib-estrai').inner_text().strip() == 'Estrai indice' and pg.locator('.bib-indice li').count() == 0, 'senza indice: pulsante «Estrai indice» e lista vuota')
    pg.locator('.bib-estrai').click(); pg.wait_for_selector('.bib-indice li', timeout=30000); pg.wait_for_timeout(200)
    voci = pg.evaluate("() => (Stato.prendi('bi1').indice || []).map(v => v.capitolo + ' → ' + v.pagina)")
    ok(voci == ['1 Le cellule → 1', '1.1 La membrana plasmatica → 2', '2 Il DNA → 3', '2.1 Replicazione del DNA → 4'], 'le 4 voci sono salvate sul libro (%s)' % voci)
    ok(pg.locator('.bib-indice li').count() == 4 and 'Indice estratto: 4 voci' in pg.locator('.bib-dettaglio').inner_text(), 'la scheda mostra le voci e il messaggio')
    ok(pg.locator('.bib-estrai').inner_text().strip() == 'Estrai di nuovo', 'il pulsante diventa «Estrai di nuovo»')
    ok(pg.evaluate("async () => { await caricaFontiStudio(); const l = Stato.prendi('bi1'); return !!MappaPagine.dallIndice(l.indice, l.mappa, '2'); }"), 'le voci servono già ai quiz e ai piani (intervallo del capitolo 2)')
    sw = "(() => { const e = document.querySelector('.pagina.bib'); return e.scrollWidth > e.clientWidth + 1; })()"
    ok(not pg.evaluate(sw), 'a 360 px la scheda non scorre di lato')
    pg.screenshot(path='test/artifacts/bib-indice-360.png')
    pg.evaluate("() => { const l = Stato.prendi('bi1'); Stato.salva({ ...l, indice: [{ capitolo: 'Vecchia voce', pagina: 9 }] }); }"); pg.wait_for_timeout(200)
    pg.locator('.bib-estrai').click(); pg.wait_for_selector('.bib-msg button', timeout=30000)
    pg.locator('.bib-msg button', has_text='Annulla').click(); pg.wait_for_timeout(300)
    ok(pg.evaluate("() => Stato.prendi('bi1').indice.map(v => v.capitolo)") == ['Vecchia voce'], '«Annulla» rimette l’indice di prima')
    pg.locator('.bib-indietro').first.click() if pg.locator('.bib-indietro').count() else None; pg.wait_for_timeout(200)
    apri_indice(pg, 'Dispensa')
    pg.locator('.bib-estrai').click(); pg.wait_for_function("() => /Non ho trovato un indice/.test(document.body.innerText)", timeout=30000)
    ok(not pg.evaluate("() => (Stato.prendi('bi2').indice || []).length"), 'PDF senza indice: niente salvato e messaggio chiaro')
    # 04/12 bis: sommario su due colonne letto in disordine, 2.2 assente, pagina sbagliata al 3; indice analitico in fondo (p. 600)
    vuote = [['Testo del capitolo %d' % i] for i in range(26)]
    MISTO = pdf([['Biologia grande'], ['Indice', '1 Le cellule ..... 1', '2 Il DNA ..... 30', '1.1 La membrana ..... 5', '2.1 Replicazione ..... 35', '2.3 Trascrizione ..... 40', '3 Le proteine ..... 12']]
                + vuote[2:24] + [['Indice analitico', 'Acidi nucleici ..... 600', 'Batteri ..... 12', 'Cellula ..... 1', 'Zuccheri ..... 300'], ['Fine']])
    INFONDO = pdf(vuote[:24] + [['Indice analitico', 'Acidi nucleici ..... 600', 'Batteri ..... 12', 'Cellula ..... 1', 'Zuccheri ..... 300'],
                                ['Indice', '1 Introduzione ..... 1', '2 Metodo ..... 20', '2.1 Strumenti ..... 25', '3 Risultati ..... 40']])
    pg.evaluate("""async ([a, b]) => { await PdfCache.conserva('locale-bi3', new Uint8Array(a), 'v1'); await PdfCache.conserva('locale-bi4', new Uint8Array(b), 'v1');
      for (const [id, nome] of [['bi3', 'Biologia grande'], ['bi4', 'Sommario in fondo']]) Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: 'Biologia', fonte: 'auto', mappa: null, pdf: [{ nome: nome + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: 26 }] }, true); }""", [MISTO, INFONDO])
    pg.wait_for_timeout(200)
    if pg.locator('.bib-indietro').count(): pg.locator('.bib-indietro').first.click(); pg.wait_for_timeout(200)
    apri_indice(pg, 'Biologia grande')
    pg.locator('.bib-estrai').click(); pg.wait_for_selector('.bib-indice li', timeout=30000); pg.wait_for_timeout(200)
    voci = pg.evaluate("() => (Stato.prendi('bi3').indice || []).map(v => v.capitolo + ' → ' + v.pagina)")
    ok(voci == ['1 Le cellule → 1', '1.1 La membrana → 5', '2 Il DNA → 30', '2.1 Replicazione → 35', '2.3 Trascrizione → 40', '3 Le proteine → 12'],
       'due colonne: voci rimesse in ordine di capitolo, indice analitico scartato (%s)' % voci)
    dubbie = pg.locator('.bib-indice li.bib-dubbio')
    ok(dubbie.count() == 1 and '3 Le proteine' in dubbie.first.inner_text() and 'fuori ordine' in dubbie.first.inner_text(), 'la pagina fuori ordine è segnata con ⚠')
    testo = pg.locator('.bib-dettaglio').inner_text()
    ok('Mancano 2.2' in testo and 'Controlla le voci segnate' in testo, 'il capitolo mancante 2.2 è segnalato')
    ok(not pg.evaluate(sw), 'a 360 px la scheda con gli avvisi non scorre di lato')
    pg.screenshot(path='test/artifacts/bib-indice-avvisi-360.png')
    pg.locator('.bib-indietro').first.click(); pg.wait_for_timeout(200)
    apri_indice(pg, 'Sommario in fondo')
    pg.locator('.bib-estrai').click(); pg.wait_for_selector('.bib-indice li', timeout=30000); pg.wait_for_timeout(200)
    voci = pg.evaluate("() => (Stato.prendi('bi4').indice || []).map(v => v.capitolo + ' → ' + v.pagina)")
    ok(voci == ['1 Introduzione → 1', '2 Metodo → 20', '2.1 Strumenti → 25', '3 Risultati → 40'], 'sommario in fondo al PDF: preso lui, non l’indice analitico (%s)' % voci)
    ok(pg.locator('.bib-indice li.bib-dubbio').count() == 0 and 'Mancano' not in pg.locator('.bib-dettaglio').inner_text(), 'indice in ordine: nessun avviso')
    ok(not errors, 'nessun errore di pagina: %s' % (errors or 'nessuno'))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
