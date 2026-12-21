"""Tappa 2 (03/12): lettore della Biblioteca. «Leggi» su un PDF del libro apre il lettore; pagine avanti/indietro,
pagina stampata dalla mappa, indice di lato che salta alla pagina, ricerca nel testo, ripresa dall'ultima pagina.
A 360 la barra del lettore non scorre (azioni secondarie nella tendina). Screenshot a 360/768/1280 in test/artifacts/."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
from comune import servi, attesa

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
os.makedirs('test/artifacts', exist_ok=True)
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)

def pdf(testi):
    """PDF minimo, una pagina per testo (Helvetica)."""
    n = len(testi); kids = ' '.join('%d 0 R' % (3 + 2 * i) for i in range(n))
    ogg = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [%s] /Count %d >>' % (kids, n)]
    for i, t in enumerate(testi):
        flusso = 'BT /F1 24 Tf 72 700 Td (%s) Tj ET' % t
        ogg += ['<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>' % (3 + 2 * n, 4 + 2 * i),
                '<< /Length %d >>\nstream\n%s\nendstream' % (len(flusso), flusso)]
    ogg.append('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    d = bytearray(b'%PDF-1.4\n'); off = []
    for i, o in enumerate(ogg, 1): off.append(len(d)); d.extend(('%d 0 obj\n%s\nendobj\n' % (i, o)).encode('latin-1'))
    x = len(d); d.extend(('xref\n0 %d\n0000000000 65535 f \n' % (len(ogg) + 1)).encode())
    for o in off: d.extend(('%010d 00000 n \n' % o).encode())
    d.extend(('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(ogg) + 1, x)).encode())
    return list(d)

TESTI = ['Frontespizio', 'Indice', 'Capitolo uno: le cellule', 'La membrana plasmatica', 'Capitolo due: il DNA', 'Replicazione del DNA']
PREPARA = """async b => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove()); localStorage.removeItem('lettore-pagina'); localStorage.removeItem('imc-lettore-pagina');
  await caricaFontiStudio(); await PdfCache.conserva('locale-lt', new Uint8Array(b), 'v1');
  Stato.salva({ id: 'lt', type: 'libro', updatedAt: 0, nome: 'Biologia di prova', materia: 'Biologia', fonte: 'mano', pdf: [{ nome: 'Biologia.pdf', id: 'locale-lt', versione: 'v1', pagine: 6 }],
    mappa: MappaPagine.daMano([{ stampata: 1, pdf: 3 }, { stampata: 3, pdf: 5 }]), indice: [{ capitolo: 'Le cellule', pagina: 1 }, { capitolo: 'Il DNA', pagina: 3 }] }, true);
  vai('biblioteca'); }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for larg, alt in ((360, 800), (768, 1024), (1280, 800)):
        ctx = b.new_context(viewport={'width': larg, 'height': alt}, service_workers='block')
        pg = ctx.new_page(); errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
        pg.goto(url); pg.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('main')")
        pg.evaluate(PREPARA, pdf(TESTI)); pg.wait_for_selector('.bib-apri'); pg.locator('.bib-apri').first.click(); pg.wait_for_selector('.bib-dettaglio')
        pg.locator('.bib-dettaglio .segmenti button', has_text='File').click()
        pg.locator('button[aria-label="Leggi Biologia.pdf"]').click()
        ok(attesa(lambda: pg.wait_for_selector('.visore .pdf-tela', timeout=30000)) and attesa(lambda: pg.wait_for_function("() => /^1 \\/ 6/.test(document.querySelector('.pdf-num').textContent)", timeout=30000)), '%d px: «Leggi» apre il lettore alla pagina 1 di 6' % larg)
        pg.locator('button[aria-label="Pagina successiva"]').click(); pg.locator('button[aria-label="Pagina successiva"]').click()
        pg.wait_for_function("() => document.querySelector('.pdf-num').textContent.startsWith('3 / 6')")
        ok('p. 1' in pg.locator('.pdf-num').inner_text(), 'la pagina 3 del PDF mostra la pagina stampata 1 (%s)' % pg.locator('.pdf-num').inner_text())
        barra = "(() => { const t = document.querySelector('.visore-testa'); return t.scrollWidth > t.clientWidth + 1; })()"
        ok(not pg.evaluate(barra), 'la barra del lettore non scorre di lato')
        pg.locator('button[aria-label="Azioni del lettore"]').click()
        voci = [v.strip() for v in pg.locator('.tendina-menu button').all_inner_texts()]
        # 16/12 intervento 11: «Lezione con Wind · pp. …»; L-B (21/12): nella PWA solo se una lezione di Claude copre la pagina (qui nessuna;
        # il caso con la lezione è in test/lezione_allinea.py)
        ok(len(voci) == 6 and 'Indice' in voci and 'Leggi con l’OCR' in voci and not any(v.startswith('Lezione con Wind') for v in voci), 'la tendina ha le 6 azioni, senza lezione di Claude niente «Lezione con Wind» (%s)' % voci)
        pg.locator('.tendina-menu button', has_text='Indice').click()
        pg.locator('.lettore-lato button', has_text='Il DNA').click()
        ok(attesa(lambda: pg.wait_for_function("() => document.querySelector('.pdf-num').textContent.startsWith('5 / 6')")), 'l\'indice di lato salta alla pagina del capitolo (stampata 3 → PDF 5)')
        pg.wait_for_timeout(600); pg.screenshot(path='test/artifacts/lettore-%d.png' % larg)
        pg.locator('button[aria-label="Azioni del lettore"]').click(); pg.locator('.tendina-menu button', has_text='Cerca').click()
        pg.locator('.lettore-lato input').fill('membrana'); pg.keyboard.press('Enter')
        pg.wait_for_selector('.lettore-lato li button', timeout=15000)
        ok('Pagina 4' in pg.locator('.lettore-lato li').first.inner_text(), 'la ricerca trova «membrana» a pagina 4')
        pg.locator('.lettore-lato li button').first.click(); pg.wait_for_function("() => document.querySelector('.pdf-num').textContent.startsWith('4 / 6')")
        pg.locator('.visore .btn-testo', has_text='Chiudi').first.click()
        pg.locator('button[aria-label="Leggi Biologia.pdf"]').click()
        ok(attesa(lambda: pg.wait_for_function("() => (document.querySelector('.pdf-num') || {}).textContent?.startsWith('4 / 6')", timeout=30000)), 'riaperto, riprende dall\'ultima pagina letta (4)')
        pg.locator('.visore .btn-testo', has_text='Chiudi').first.click()
        pg.evaluate("apriPdf('locale-lt', 5, 'Biologia.pdf')")   # T7: schede e Studia ora passano dal lettore
        ok(attesa(lambda: pg.wait_for_function("() => (document.querySelector('.pdf-num') || {}).textContent?.startsWith('5 / 6 · p. 3')", timeout=30000)), 'apriPdf (schede, Studia ora) apre il lettore con la pagina stampata del libro')
        ok(not errors, 'nessun errore di pagina: %s' % (errors or 'nessuno'))
        ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
