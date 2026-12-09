"""K-15: su iPhone/iPad l'app non mostra opzioni che lì non fanno nulla.
Prima: «Vibrazione leggera alla conferma della risposta» nelle preferenze del quiz (Safari su iOS non ha navigator.vibrate)
e «Schermo intero» nel ⋯ del lettore PDF (su iPhone gli elementi non hanno requestFullscreen e fullscreenEnabled è false).
Simulazione iOS: init script che toglie navigator.vibrate e mette document.fullscreenEnabled a false.
Controllo: in Chromium (dove funzionano) le due opzioni restano.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

IOS = """delete Navigator.prototype.vibrate;
Object.defineProperty(Document.prototype, 'fullscreenEnabled', { configurable: true, get: () => false });
Element.prototype.requestFullscreen = undefined;"""

def pdf(testi):
    """PDF minimo, una pagina per testo (Helvetica), come in lettore.py."""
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

QUIZ = """async () => { const t = trovaScheda('C-3.1.1-1');
  await QuizApp.apri(t.pk, t.m, t.micro, t.s, () => [{ id: 'k15-1', sk: t.s.id, t: 'mcq', lv: 'Sbarramento', q: 'Prima domanda?', o: ['A', 'B', 'C', 'D'], e: 'Uno.' }],
    { occh: 'Allenamento', titolo: 'K-15', modo: 'neuro', verifica: true }); }"""
LIBRO = """async b => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove());
  await caricaFontiStudio(); await PdfCache.conserva('locale-k15', new Uint8Array(b), 'v1');
  Stato.salva({ id: 'k15', type: 'libro', updatedAt: 0, nome: 'Libro K15', materia: 'Biologia', fonte: 'mano', pdf: [{ nome: 'K15.pdf', id: 'locale-k15', versione: 'v1', pagine: 2 }] }, true);
  vai('biblioteca'); }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for nome, ios in (('iPhone (simulato)', True), ('Chromium', False)):
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        chiudi_rete(ctx, forza=True)
        ctx.add_init_script("localStorage.setItem('imc-quiz-strumenti','1')")
        if ios: ctx.add_init_script(IOS)
        pg = ctx.new_page(); pagina_err = []
        pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        ok(pg.evaluate("() => 'vibrate' in navigator") != ios, '%s: ambiente come atteso (vibrate %s)' % (nome, 'assente' if ios else 'presente'))
        # quiz → Lettura
        pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1')")
        pg.evaluate(QUIZ); pg.wait_for_selector('.qz-domanda')
        pg.get_by_role('button', name='Lettura', exact=True).click()
        pg.get_by_label('Riduci le animazioni').wait_for()
        vibra = pg.get_by_label('Vibrazione leggera alla conferma della risposta').count()
        ok(vibra == (0 if ios else 1), '%s: opzione «Vibrazione» %s (%d)' % (nome, 'assente' if ios else 'presente', vibra))
        ok(pg.get_by_label('Nascondi punteggio e tempo medio durante lo studio').count() == 1 and pg.get_by_label('Dimensione del testo del quiz').count() == 1,
           '%s: le altre preferenze di lettura ci sono' % nome)
        pg.get_by_label('Riduci le animazioni').check()
        ok(pg.evaluate("() => JSON.parse(localStorage.getItem('imc-quiz-preferenze') || '{}').calmo === true"), '%s: le preferenze si salvano ancora' % nome)
        pg.get_by_role('button', name='Chiudi pannello').click()
        pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove())")
        # lettore → ⋯
        pg.evaluate(LIBRO, pdf(['Uno', 'Due'])); pg.wait_for_selector('.bib-apri'); pg.locator('.bib-apri').first.click(); pg.wait_for_selector('.bib-dettaglio')
        pg.locator('.bib-dettaglio .segmenti button', has_text='File').click()
        pg.locator('button[aria-label="Leggi K15.pdf"]').click()
        pg.wait_for_selector('.visore .pdf-tela', timeout=30000)
        pg.locator('button[aria-label="Azioni del lettore"]').click(); pg.wait_for_selector('.tendina-menu button')
        voci = [v.strip() for v in pg.locator('.tendina-menu button').all_inner_texts()]
        ok(('Schermo intero' in voci) != ios, '%s: «Schermo intero» %s nel ⋯ del lettore (%s)' % (nome, 'assente' if ios else 'presente', voci))
        ok('Indice' in voci and 'Leggi con l’OCR' in voci, '%s: le altre azioni del lettore restano' % nome)
        ok(not pagina_err, '%s: nessun errore in pagina (%s)' % (nome, pagina_err[:2]))
        ctx.close()
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
