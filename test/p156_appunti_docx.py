"""156 (17/12): il lettore unico dei file (lettore-file.js) negli Appunti. Un .docx scelto con 📎 aggiunge il suo testo all'appunto
(paragrafi su righe, entità decodificate), letto sul dispositivo; insieme a un .txt nella stessa scelta. Un file Word rotto dà un
avviso leggibile e non tocca il testo. Rosso prima: il selettore non accettava .docx e il file finiva tra le immagini (errore)."""
import io, os, sys, zipfile
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

srv, BASE = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def docx(paragrafi):
    corpo = ''.join('<w:p><w:r><w:t xml:space="preserve">%s</w:t></w:r></w:p>' % p.replace('&', '&amp;').replace('<', '&lt;') for p in paragrafi)
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr('word/document.xml', '<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' + corpo + '</w:body></w:document>')
    return b.getvalue()

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_function("() => typeof Appunti !== 'undefined' && typeof apriAppunto === 'function'")
    pg.evaluate("() => { Stato.salva(Appunti.nuovo({ titolo: 'Lezione P156', testo: 'Appunto iniziale' })); apriAppunto(Appunti.trova('Lezione P156')); }")
    inp = pg.locator('.appunto input[type=file]'); inp.wait_for(state='attached')
    ok('.docx' in (inp.get_attribute('accept') or ''), 'il selettore di 📎 accetta i file Word')
    inp.set_input_files([
        {'name': 'Lezione cellula.docx', 'mimeType': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
         'buffer': docx(['La membrana plasmatica', 'Proteine & lipidi', 'Trasporto <attivo>'])},
        {'name': 'Lecture notes.txt', 'mimeType': 'text/plain', 'buffer': 'Opportunity cost and trade-offs\n'.encode()}])
    pg.wait_for_function("() => /Lecture notes/.test(Appunti.trova('Lezione P156').testo || '')", timeout=15000)
    t = pg.evaluate("() => Appunti.trova('Lezione P156').testo")
    ok(t.startswith('Appunto iniziale') and '## Lezione cellula\nLa membrana plasmatica\nProteine & lipidi\nTrasporto <attivo>' in t, 'Word italiano: paragrafi su righe ed entità decodificate (%r)' % t[:160])
    ok('## Lecture notes\nOpportunity cost' in t, 'testo inglese nella stessa scelta')
    prima = t
    inp.set_input_files([{'name': 'rotto.docx', 'mimeType': 'application/octet-stream', 'buffer': b'non sono un file zip'}])
    pg.wait_for_function("() => /Non riesco a leggere «rotto»/.test(document.body.textContent)", timeout=10000)
    ok(pg.evaluate("() => Appunti.trova('Lezione P156').testo") == prima, 'Word rotto: avviso leggibile, testo invariato')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()
srv.shutdown()
print('156 Appunti .docx: %d controlli falliti' % len(err) if err else 'TUTTO OK 156 Appunti .docx')
sys.exit(1 if err else 0)
