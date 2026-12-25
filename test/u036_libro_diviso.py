"""U-036: un libro diviso in più file («Titolo 1-3.pdf», «Titolo 4-6.pdf») aggiunto alla Biblioteca dal dispositivo diventa
UN libro «Titolo» con due parti; la seconda parte ha segmentoDa = 4, quindi «Apri a pagina 5» apre la parte 2 alla sua pagina 2.
Casi che restano separati: un nome con due anni («Storia 1914-1918.pdf»), un intervallo che non combacia con le pagine del PDF,
un libro intero già presente con lo stesso nome base. Modulo unico: MasterPrompt.segmentoDa è MappaPagine.segmentoDa, tranne due anni nel nome.
Rosso sulla base 7c90854: i due file diventano due libri senza segmentoDa."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ai_libri

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def pdf(pagine):
    """PDF minimo: una pagina per elenco di righe."""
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

# 14 pagine per parte: un intervallo «1-14» è credibile (>= 10 pagine) e combacia col PDF
P1 = pdf([['Anatomia parte 1 pagina %d' % (i + 1)] for i in range(14)])
P2 = pdf([['Anatomia parte 2 pagina %d' % (i + 1)] for i in range(14)])
STORIA = pdf([['Storia pagina %d' % (i + 1)] for i in range(12)])
SBAGLIATO = pdf([['Chimica pagina %d' % (i + 1)] for i in range(3)])
INTERO = pdf([['Fisica intero %d' % (i + 1)] for i in range(12)])
FIS2 = pdf([['Fisica parte %d' % (i + 1)] for i in range(14)])

AGGIUNGI = """async ([lista, materia]) => { const fs = lista.map(([nome, b]) => new File([new Uint8Array(b)], nome, { type: 'application/pdf' }));
  const a = await BibliotecaUI.daDispositivo(fs, materia, 'U036', () => false); await Stato.scritto(); return a.ids; }"""
LIBRI = """(materia) => Biblioteca.libri().filter(l => !l.deleted && l.materia === materia).map(l => ({ nome: l.nome,
  pdf: l.pdf.map(p => [p.nome, p.segmentoDa || null, p.pagine]).sort((a, b) => (a[1] || 0) - (b[1] || 0)) })).sort((a, b) => a.nome.localeCompare(b.nome))"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1])
    pg.wait_for_function("() => typeof vai === 'function'")
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove()); vai('biblioteca'); 0")
    pg.wait_for_function("() => typeof BibliotecaUI !== 'undefined'", timeout=15000)

    # 1) due parti dello stesso libro, aggiunte in ordine inverso: un solo libro, segmenti 1 e 15
    pg.evaluate(AGGIUNGI, [[['Anatomia 15-28.pdf', P2], ['Anatomia 1-14.pdf', P1]], 'Medicina'])
    lib = pg.evaluate(LIBRI, 'Medicina')
    ok(lib == [{'nome': 'Anatomia', 'pdf': [['Anatomia 1-14.pdf', 1, 14], ['Anatomia 15-28.pdf', 15, 14]]}],
       'due file «Anatomia a-b» = un libro «Anatomia» con le parti dal p. 1 e dal p. 15 (%s)' % lib)

    # 2) la pagina 17 del libro apre la parte 2 alla sua pagina 3: stessa regola di apriA (07-bibliotecapagina.ts), che vuole le parti in ordine
    parte = pg.evaluate("""() => { const l = Biblioteca.libri().find(l => l.nome === 'Anatomia'), n = 17, ps = l.pdf.filter(x => x.id);
      const p = ps.filter(x => (x.segmentoDa || 1) <= n).pop(); return [p.nome, n - (p.segmentoDa || 1) + 1]; }""")
    ok(parte == ['Anatomia 15-28.pdf', 3], 'pagina 17 del libro = parte 2, pagina 3 del file (%s)' % parte)

    # 3) casi che restano libri separati e interi
    pg.evaluate(AGGIUNGI, [[['Storia 1914-1918.pdf', STORIA], ['Chimica 1-300.pdf', SBAGLIATO]], 'Varie'])
    lib = pg.evaluate(LIBRI, 'Varie')
    ok(lib == [{'nome': 'Chimica 1-300', 'pdf': [['Chimica 1-300.pdf', None, 3]]}, {'nome': 'Storia 1914-1918', 'pdf': [['Storia 1914-1918.pdf', None, 12]]}],
       'due anni o intervallo che non combacia con le pagine: libro intero, nessun segmento (%s)' % lib)

    # 4) libro intero già presente con lo stesso nome base: la parte non ci finisce dentro
    pg.evaluate(AGGIUNGI, [[['Fisica.pdf', INTERO]], 'Fisica'])
    pg.evaluate(AGGIUNGI, [[['Fisica 1-14.pdf', FIS2]], 'Fisica'])
    lib = pg.evaluate(LIBRI, 'Fisica')
    ok([x['nome'] for x in lib] == ['Fisica', 'Fisica 1-14'] and lib[0]['pdf'] == [['Fisica.pdf', None, 12]],
       'un libro intero con lo stesso nome non riceve la parte: resta separata (%s)' % lib)

    # 5) fonte unica: MasterPrompt usa MappaPagine. Solo per due anni decide lui (27/12): qui c'è il nome e non le pagine del file, quindi sono pagine solo se continuano un'altra parte dello stesso libro
    pg.evaluate("caricaStrumentiQuiz()")
    pg.wait_for_function("() => typeof MasterPrompt !== 'undefined'", timeout=15000)
    uguale = pg.evaluate("""() => ['Fasano 301-350.pdf', 'Biologia.pdf', 'Cap 50-10.pdf'].every(n => MasterPrompt.segmentoDa(n) === MappaPagine.segmentoDa(n) && MasterPrompt.nomeLibro(n) === MappaPagine.nomeLibro(n))""")
    ok(uguale, 'MasterPrompt.segmentoDa/nomeLibro coincidono con MappaPagine (un solo modulo)')
    due = pg.evaluate("""() => [MasterPrompt, MappaPagine].map(m => ['Storia 1914-1918.pdf', 'Storia 1801-2100.pdf'].map(n => [m.segmentoDa(n), m.nomeLibro(n)]))""")
    ok(due[0] == [[None, 'Storia 1914-1918'], [None, 'Storia 1801-2100']], 'due anni nel nome, da soli: nessun segmento e il nome resta intero (%s)' % due[0])
    ok(due[1] == [[1914, 'Storia'], [1801, 'Storia']], 'MappaPagine legge i numeri e basta: a scartare gli anni pensa chi la usa (%s)' % due[1])
    segue = pg.evaluate("""() => { const l = ['Storia 1501-1800.pdf', 'Storia 1801-2100.pdf']; return l.map(n => [MasterPrompt.segmentoDa(n, l), MasterPrompt.nomeLibro(n, l)]); }""")
    ok(segue == [[1501, 'Storia'], [1801, 'Storia']], '«1801-2100» accanto a «1501-1800»: sono pagine, un libro solo (%s)' % segue)

    # 6) la pagina del libro mostra le parti
    pg.evaluate("vai('biblioteca'); 0")
    ai_libri(pg, 'Anatomia'); pg.locator('.bib-apri', has_text='Anatomia').first.click(); pg.wait_for_selector('.bib-dettaglio')
    pg.locator('.bib-dettaglio .segmenti button', has_text='File').click(); pg.wait_for_selector('.bib-file')
    testo = pg.inner_text('.bib-dettaglio')
    ok('parte 2 dal p. 15' in testo and testo.index('Anatomia 1-14') < testo.index('Anatomia 15-28'), 'la scheda File mostra le parti in ordine e «parte 2 dal p. 15»')
    pg.screenshot(path='test/artifacts/u036-libro-diviso-360.png')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-036: %d controlli falliti' % len(err) if err else 'TUTTO OK U-036')
raise SystemExit(1 if err else 0)
