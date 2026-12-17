"""156 (17/12): il lettore unico dei file (lettore-file.js) negli Appunti. Un .docx scelto con 📎 aggiunge il suo testo all'appunto
(paragrafi su righe, entità decodificate), letto sul dispositivo; insieme a un .txt nella stessa scelta. Un file Word rotto dà un
avviso leggibile e non tocca il testo. Rosso prima: il selettore non accettava .docx e il file finiva tra le immagini (errore).
C (17/12, allineamento confermato): una foto entra come pagina e, se il testo letto (OCR sul dispositivo, ita+eng) è leggibile, anche come
testo sotto «## Dal file: nome». Regola sulla forma, non sulla materia: foto stampate di biologia (IT) ed economia (EN) → testo; una foto
di scarabocchi → solo la pagina, niente testo sporco (confidenza media dell'OCR sotto 45: testo vero 52–95, scarabocchi 29–35,
misurati su 5 foto IT/EN pulite e degradate e 8 scarabocchi). Rosso prima: la foto entrava solo come immagine."""
import io, os, sys, zipfile
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

srv, BASE = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def foto(righe=None):
    from PIL import Image, ImageDraw, ImageFont
    import random
    im = Image.new('RGB', (1100, 400), 'white'); d = ImageDraw.Draw(im)
    if righe:
        f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 40)
        for i, r in enumerate(righe): d.text((50, 50 + 70 * i), r, fill='black', font=f)
    else:   # scarabocchi: tratti a caso, nessuna lettera
        rnd = random.Random(3)   # 17/12: col seme 3 l’OCR dà «SONNE», «LATI»…: la regola sulle parole passava, la confidenza no
        for _ in range(60): d.line([(rnd.randint(0, 1100), rnd.randint(0, 400)) for _ in range(4)], fill='black', width=rnd.randint(2, 7))
    b = io.BytesIO(); im.save(b, 'PNG'); return b.getvalue()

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
    # C: foto stampate (IT biologia, EN economia) → pagina + testo letto; scarabocchi → solo la pagina
    pg.evaluate("() => { Stato.salva(Appunti.nuovo({ titolo: 'Foto P156', testo: 'Inizio' })); document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); apriAppunto(Appunti.trova('Foto P156')); }")
    inp = pg.locator('.appunto input[type=file]').last; inp.wait_for(state='attached')
    inp.set_input_files([{'name': 'mitosi.png', 'mimeType': 'image/png', 'buffer': foto(['La mitosi divide il nucleo', 'in due cellule figlie uguali', 'durante il ciclo cellulare'])}])
    pg.wait_for_function("() => /Dal file: mitosi/.test(Appunti.trova('Foto P156').testo || '')", timeout=90000)
    t = pg.evaluate("() => Appunti.trova('Foto P156').testo")
    ok('mitosi' in t.lower() and 'cellul' in t.lower(), 'foto italiana (biologia): testo letto sotto la pagina (%r)' % t[t.find('## Dal'):][:90])
    ok(pg.evaluate("() => document.querySelectorAll('.appunto img, .appunto .mano-pagina, .appunto canvas').length") > 0, 'la foto resta anche come pagina')
    inp.set_input_files([{'name': 'supply.png', 'mimeType': 'image/png', 'buffer': foto(['Supply and demand set the price', 'of goods in a competitive market'])}])
    pg.wait_for_function("() => /Dal file: supply/.test(Appunti.trova('Foto P156').testo || '')", timeout=90000)
    t = pg.evaluate("() => Appunti.trova('Foto P156').testo")
    ok('demand' in t.lower() and 'market' in t.lower(), 'foto inglese (economia): testo letto')
    n = pg.evaluate("() => Appunti.trova('Foto P156').testo.length")
    inp.set_input_files([{'name': 'scarabocchi.png', 'mimeType': 'image/png', 'buffer': foto()}])
    pg.wait_for_function("() => /Preparo «scarabocchi»/.test(document.body.textContent)", timeout=10000)
    pg.wait_for_function("() => !/Preparo «scarabocchi»/.test(document.body.textContent)", timeout=90000)   # l'avviso cambia dopo il salvataggio
    t = pg.evaluate("() => Appunti.trova('Foto P156').testo")
    ok('scarabocchi' not in t and len(t) == n, 'scarabocchi: solo la pagina, niente testo illeggibile (%r)' % t[n:][:80])
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()
srv.shutdown()
print('156 Appunti .docx: %d controlli falliti' % len(err) if err else 'TUTTO OK 156 Appunti .docx')
sys.exit(1 if err else 0)
