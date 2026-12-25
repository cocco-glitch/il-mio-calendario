"""U-202: nella Biblioteca, la domanda «… è già nella Biblioteca con un altro file» ha tre esiti distinti.
«È una nuova versione» → stesso libro, il vecchio file in `precedenti`; «È un libro diverso» → libro «Titolo (2)»;
Annulla o Esc → non si aggiunge nulla (niente libro doppione) e i byte copiati nella cache del dispositivo vanno via.
Rosso prima: Esc creava «Dup (2)».
25/12: la domanda dice le pagine dei due file («Quello che hai ha 120 pagine, questo 14.») solo se si sanno per entrambi e sono diverse; mai per un file nuovo da Drive."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def pdf(testo, n=1):
    flusso = 'BT /F1 14 Tf 72 720 Td (%s) Tj ET' % testo
    ogg = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [%s] /Count %d >>' % (' '.join(['3 0 R'] + ['%d 0 R' % (6 + k) for k in range(n - 1)]), n),
           '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>',
           '<< /Length %d >>\nstream\n%s\nendstream' % (len(flusso), flusso), '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>'] + ['<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>'] * (n - 1)
    d = bytearray(b'%PDF-1.4\n'); off = []
    for i, o in enumerate(ogg, 1): off.append(len(d)); d.extend(('%d 0 obj\n%s\nendobj\n' % (i, o)).encode('latin-1'))
    x = len(d); d.extend(('xref\n0 %d\n0000000000 65535 f \n' % (len(ogg) + 1)).encode())
    for o in off: d.extend(('%010d 00000 n \n' % o).encode())
    d.extend(('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(ogg) + 1, x)).encode())
    return list(d)

AVVIA = """([b, k]) => { window[k] = BibliotecaUI.daDispositivo([new File([new Uint8Array(b)], 'Dup.pdf', { type: 'application/pdf' })], 'Biologia', 'U202'); 0 }"""
LIBRI = """() => Biblioteca.libri().filter(l => !l.deleted && l.materia === 'Biologia').map(l => [l.nome, l.pdf.length, l.pdf.map(p => (p.precedenti || []).length).join(',')])"""

def aggiungi(pg, b, k, scelta):
    pg.evaluate(AVVIA, [b, k])
    if scelta is None: return pg.evaluate("k => window[k]", k)
    pg.wait_for_selector('dialog[open] .dialogo-titolo:has-text("è già nella Biblioteca")', timeout=15000)
    if scelta == 'Esc': pg.keyboard.press('Escape')
    else: pg.locator('dialog[open] button', has_text=scelta).click()
    pg.wait_for_selector('dialog[open]', state='detached')
    return pg.evaluate("k => window[k]", k)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => typeof vai === 'function'")
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove()); vai('biblioteca'); 0")
    pg.wait_for_function("() => typeof BibliotecaUI !== 'undefined'", timeout=15000)

    aggiungi(pg, pdf('Prima'), 'a1', None)
    ok(sorted(pg.evaluate(LIBRI)) == [['Dup', 1, '0']], 'primo file: un libro «Dup» (%s)' % sorted(pg.evaluate(LIBRI)))

    r = aggiungi(pg, pdf('Seconda'), 'a2', 'Esc')
    ok(sorted(pg.evaluate(LIBRI)) == [['Dup', 1, '0']], 'Esc: nessun libro nuovo, nessuna versione (%s)' % sorted(pg.evaluate(LIBRI)))
    ok(r['ids'] == [] and any('annullat' in n for n in r['note']), 'Esc: nessun id aggiunto e la nota lo dice (%s)' % r)
    cache = pg.evaluate("""async () => { const c = await caches.open('imc-pdf'); const ks = (await c.keys()).map(r => decodeURIComponent(r.url));
      const ids = new Set(Biblioteca.libri().flatMap(l => l.pdf.map(p => p.id))); return ks.filter(k => !ids.has(k.split('/__pdf/')[1].split('@')[0])).length; }""")
    ok(cache == 0, 'Esc: nessun byte orfano nella cache dei PDF (%d)' % cache)

    aggiungi(pg, pdf('Seconda'), 'a3', 'Annulla')
    ok(sorted(pg.evaluate(LIBRI)) == [['Dup', 1, '0']], 'Annulla: come Esc (%s)' % sorted(pg.evaluate(LIBRI)))

    aggiungi(pg, pdf('Terza'), 'a4', 'È un libro diverso')
    ok(sorted(pg.evaluate(LIBRI)) == [['Dup', 1, '0'], ['Dup (2)', 1, '0']], 'libro diverso: «Dup (2)» (%s)' % sorted(pg.evaluate(LIBRI)))

    aggiungi(pg, pdf('Quarta'), 'a5', 'È una nuova versione')
    ok(sorted(pg.evaluate(LIBRI)) == [['Dup', 1, '1'], ['Dup (2)', 1, '0']], 'nuova versione: stesso libro, il vecchio file in «precedenti» (%s)' % sorted(pg.evaluate(LIBRI)))
    # 25/12: le pagine dei due file nella domanda. Il libro che c'è ha `prima` pagine (None = da Drive, mai aperto), il file nuovo ne ha `dopo` (contate dall'app); due materie, IT e EN
    RICONTROLLO = 'Con una nuova versione le pagine già confermate di questo file andranno ricontrollate.'
    def domanda(titolo, materia, prima, avvia, arg):
        pg.evaluate("async ([t, m, n]) => { await caricaFontiStudio(); await Stato.salva({ id: FontiStudio.idLibro(m, t), type: 'libro', updatedAt: 0, nome: t, materia: m, fonte: 'auto', mappa: null, pdf: [{ nome: t + '.pdf', id: 'drv-' + t, ...(n ? { pagine: n } : {}) }] }); }", [titolo, materia, prima])
        pg.evaluate(avvia, arg); pg.wait_for_selector('dialog[open] .dialogo-titolo:has-text("è già nella Biblioteca")', timeout=15000)
        x = pg.inner_text('dialog[open] .dialogo-testo'); largo = pg.evaluate("document.documentElement.scrollWidth <= innerWidth"); pg.keyboard.press('Escape'); pg.wait_for_selector('dialog[open]', state='detached'); pg.evaluate("() => window.d"); return x if largo else 'troppo largo: ' + x
    FILE = "([b, t, m]) => { window.d = BibliotecaUI.daDispositivo([new File([new Uint8Array(b)], t + '.pdf', { type: 'application/pdf' })], m, ''); 0 }"
    for titolo, materia, prima, dopo, atteso in (('Diritto privato', 'Diritto', 120, 14, 'Quello che hai ha 120 pagine, questo 14. '), ('Week 1', 'History', 1, 3, 'Quello che hai ha 1 pagina, questo 3. '), ('Lab notes', 'Physics', 3, 1, 'Quello che hai ha 3 pagine, questo 1. '),
                                                 ('Anatomia', 'Medicina', 14, 14, ''), ('Cell Biology', 'Genetics', None, 3, '')):
        x = domanda(titolo, materia, prima, FILE, [pdf('Pagine ' + materia, dopo), titolo, materia]); ok(x == atteso + RICONTROLLO, 'pagine %s e %s: «%s»' % (prima, dopo, x))
    x = domanda('Slides', 'Chimica', 120, "() => { window.serveGoogle = () => false; window.scegliFileDrive = async () => [{ id: 'nuovo-drive', name: 'Slides.pdf', size: '900000' }]; window.d = BibliotecaUI.daDrive('Chimica', ''); 0 }", None)
    ok(x == RICONTROLLO, 'file nuovo da Drive: le pagine non si sanno, niente numeri («%s»)' % x)
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-202: %d controlli falliti' % len(err) if err else 'TUTTO OK U-202')
raise SystemExit(1 if err else 0)
