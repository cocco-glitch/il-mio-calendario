"""U-164 (09/12): nel lettore «Vai a pagina» prendeva solo la pagina del file, mentre barra e indice parlano di pagine
stampate; un numero fuori dal PDF non faceva nulla. Ora, con la mappa delle pagine, il numero è quello stampato sul libro
(come nell'indice) e «pdf N» è la pagina del file; fuori dal PDF lo dice. Senza mappa: pagina del PDF (come prima), ma
con l'avviso. I risultati di «Cerca nel PDF» dicono anche la pagina stampata."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

srv, _ = servi(os.environ.get('IMC_TEST_DIST', os.path.abspath('dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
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
  await caricaFontiStudio(); await PdfCache.conserva('locale-u164', new Uint8Array(b), 'v1');
  const pdf = [{ nome: 'Bio.pdf', id: 'locale-u164', versione: 'v1', pagine: 6 }];
  Stato.salva({ id: 'u164', type: 'libro', updatedAt: 0, nome: 'Bio U164', materia: 'Biologia', fonte: 'mano', pdf,
    mappa: MappaPagine.daMano([{ stampata: 1, pdf: 3 }, { stampata: 3, pdf: 5 }]), indice: [{ capitolo: 'Le cellule', pagina: 1 }] }, true);
  Stato.salva({ id: 'u164b', type: 'libro', updatedAt: 0, nome: 'Senza mappa U164', materia: 'Biologia', fonte: 'auto', mappa: null, pdf }, true);
  const a = window.avviso; window.avviso = (t, ...r) => { (window.__avvisi = window.__avvisi || []).push(String(t)); return a(t, ...r); };
  await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'); }"""

def apri(pg, id):
    pg.evaluate("() => document.querySelectorAll('.visore').forEach(x => x.remove())")
    pg.evaluate("(id) => { const l = Stato.prendi(id); Lettore.apri(l, l.pdf[0], 1); }", id)
    pg.wait_for_function("() => /^1 \\/ 6/.test((document.querySelector('.pdf-num') || {}).textContent || '')", timeout=30000)

def vai(pg, t):
    pg.evaluate("() => { window.__avvisi = []; }")
    pg.locator('button[aria-label="Azioni del lettore"]').click(); pg.locator('.tendina-menu button', has_text='Vai a pagina').click()
    pg.wait_for_selector('dialog input'); campo = pg.locator('dialog input').input_value()
    prima = pg.locator('.pdf-num').inner_text()
    pg.locator('dialog input').fill(t); pg.locator('dialog button', has_text='Vai').click()
    pg.wait_for_function("(p) => window.__avvisi.length || document.querySelector('.pdf-num').textContent !== p", arg=prima)
    return pg.locator('.pdf-num').inner_text(), ' '.join(pg.evaluate("() => window.__avvisi")), campo

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block'); pg = ctx.new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate(PREPARA, pdf(TESTI))
    apri(pg, 'u164')
    n, a, c = vai(pg, '3')
    ok(n.startswith('5 / 6'), 'con la mappa «3» è la pagina stampata 3 → PDF 5 (%s)' % n)
    n, a, c = vai(pg, 'pdf 2')
    ok(c == '3' and n.startswith('2 / 6'), 'il campo propone la pagina stampata attuale (%s); «pdf 2» va alla pagina 2 del file (%s)' % (c, n))
    n, a, c = vai(pg, '40')
    ok(n.startswith('2 / 6') and 'non trovata in questo PDF' in a, 'pagina stampata fuori dal PDF: lo dice, la pagina resta (%s)' % a)
    pg.locator('button[aria-label="Azioni del lettore"]').click(); pg.locator('.tendina-menu button', has_text='Cerca').click()
    pg.locator('.lettore-lato input').fill('membrana'); pg.keyboard.press('Enter'); pg.wait_for_selector('.lettore-lato li button', timeout=15000)
    r = pg.locator('.lettore-lato li').first.inner_text()
    ok('Pagina 4 · p. 2' in r, 'la ricerca dice pagina del file e pagina stampata (%s)' % r[:40])
    apri(pg, 'u164b')
    n, a, c = vai(pg, '4')
    ok(n.startswith('4 / 6'), 'senza mappa il numero è la pagina del PDF (invariato) (%s)' % n)
    n, a, c = vai(pg, '9')
    ok(n.startswith('4 / 6') and 'pagine 1–6' in a, 'senza mappa, fuori dal PDF: lo dice (%s)' % a)
    b.close()

print('U-164: %d controlli falliti' % len(err) if err else 'TUTTO OK U-164')
raise SystemExit(1 if err else 0)
