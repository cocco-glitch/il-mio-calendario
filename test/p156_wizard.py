"""156 (17/12): il wizard «Crea piano» con più materie, programma da file, bozza e scala dei gradini.
1) 2 materie = 2 blocchi, ognuno con materia, indice/libro e programma suo;
2) 3 file in una sola scelta (PDF italiano di biologia, foto inglese di economia, Word italiano) → 3 sezioni nel programma
   del blocco scelto, l'altro blocco resta vuoto; letti sul dispositivo (pdf.js, Tesseract ita+eng, .docx), rete esterna chiusa;
3) ricarica a metà → «Bozza del …» → Riprendi: blocchi, file e campi uguali; piano creato → bozza cancellata;
4) 2 piani (uno per materia, pid diversi) e in ogni giorno i minuti dei due insieme ≤ le ore indicate;
5) piano che non ci sta → la scala dei 7 gradini al posto di «Piano critico»; il consigliato crea il piano col suo gradino;
6) piano nato da G2 in su: il menu della voce non offre mappe, flashcard né appunti.
Rosso prima (build a81045a/8cd65dc): un solo blocco, nessun «Aggiungi un'altra materia», nessuna scala, nessuna bozza."""
import io, os, sys, zipfile, zlib
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

srv, BASE = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

INDICE = lambda n, t='Capitolo': '\n'.join('%d %s %d ..... %d' % (i + 1, t, i + 1, 1 + i * 12) for i in range(n))

# ---------- i tre file, costruiti qui (nessun file di una fonte reale) ----------
def pdf_testo(righe):
    """PDF minimo a una pagina con testo vero (Helvetica, WinAnsi): pdf.js lo legge senza OCR."""
    esc = lambda s: s.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
    flusso = ('BT /F1 18 Tf 60 760 Td 24 TL ' + ' '.join('(%s) Tj T*' % esc(r) for r in righe) + ' ET').encode('latin-1')
    ogg = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
           b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
           b'<< /Length %d >>\nstream\n' % len(flusso) + flusso + b'\nendstream',
           b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>']
    out, pos = io.BytesIO(), []
    out.write(b'%PDF-1.4\n')
    for i, o in enumerate(ogg):
        pos.append(out.tell()); out.write(b'%d 0 obj\n' % (i + 1) + o + b'\nendobj\n')
    x = out.tell(); out.write(b'xref\n0 %d\n0000000000 65535 f \n' % (len(ogg) + 1))
    for p in pos: out.write(b'%010d 00000 n \n' % p)
    out.write(b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(ogg) + 1, x))
    return out.getvalue()

def foto_testo(righe):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 40)
    im = Image.new('RGB', (1100, 120 + 70 * len(righe)), 'white'); d = ImageDraw.Draw(im)
    for i, r in enumerate(righe): d.text((50, 50 + 70 * i), r, fill='black', font=f)
    b = io.BytesIO(); im.save(b, 'PNG'); return b.getvalue()

def docx_testo(paragrafi):
    corpo = ''.join('<w:p><w:r><w:t xml:space="preserve">%s</w:t></w:r></w:p>' % p.replace('&', '&amp;').replace('<', '&lt;') for p in paragrafi)
    xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
           '<w:body>' + corpo + '</w:body></w:document>')
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr('word/document.xml', xml)
    return b.getvalue()

FILE = [
    {'name': 'programma-biologia.pdf', 'mimeType': 'application/pdf',
     'buffer': pdf_testo(['Programma di Biologia generale', 'La cellula e le membrane biologiche', 'Genetica mendeliana e ereditarieta'])},
    {'name': 'syllabus-economics.png', 'mimeType': 'image/png',
     'buffer': foto_testo(['Microeconomics syllabus', 'Supply and demand', 'Market equilibrium and elasticity'])},
    {'name': 'programma-chimica.docx', 'mimeType': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
     'buffer': docx_testo(['Programma di Chimica', 'Termodinamica & entropia', 'Equilibri acido–base'])},
]

PROFILO = "() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }))"
def apri(pg):
    pg.evaluate("() => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); PianiAI.apri(false); }")
    pg.wait_for_selector('.pai-base .prof-riga')
def materia(pg, i, nome):
    blk = pg.locator('.pai-materia').nth(i)
    sel = blk.locator('.campo-materia select')
    if sel.count() and nome in sel.evaluate("s => [...s.options].map(o => o.textContent)"): sel.select_option(label=nome); return
    if sel.count(): sel.select_option('__nuova__')
    blk.locator('input.campo-materia-nuova').fill(nome)
def senza_ai(pg):
    pg.locator('details.pai-avanzate > summary').click(); pg.locator('details.pai-indice > summary').click()
    ai = pg.locator('details.pai-avanzate label:has-text("Mappa gli argomenti") input[type=checkbox]')
    if ai.count() and ai.is_enabled() and ai.is_checked(): ai.uncheck()
    pg.locator('details.pai-avanzate > summary').click()
CREA = lambda pg: pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_function("() => typeof PianiAI !== 'undefined'")
    pg.evaluate(PROFILO)

    # 1) due materie = due blocchi
    apri(pg)
    pg.locator('button.pai-piu').click()
    ok(pg.locator('.pai-materia').count() == 2, '2 materie = 2 blocchi (%d)' % pg.locator('.pai-materia').count())
    materia(pg, 0, 'Biologia P156'); materia(pg, 1, 'Economia P156')
    pg.locator('.pai-materia').nth(0).locator('textarea[aria-label="Indice del libro"]').fill(INDICE(6, 'Biologia'))
    pg.locator('.pai-materia').nth(1).locator('textarea[aria-label="Indice del libro"]').fill(INDICE(4, 'Economics chapter'))
    pg.locator('.pai-base input[aria-label="Ore al giorno"]').fill('3')
    ok('divise tra le 2 materie' in pg.locator('.pai-nota-ore').inner_text(), 'la nota dice che le ore si dividono tra le materie')
    senza_ai(pg)

    # 2) tre file in una sola scelta nel primo blocco
    pg.locator('.pai-materia').nth(0).locator('input[type=file]').set_input_files(FILE)
    pg.wait_for_function("() => document.querySelectorAll('.pai-materia')[0].querySelectorAll('.pai-file li').length === 3 && !/leggo…/.test(document.querySelectorAll('.pai-materia')[0].querySelector('.pai-file').textContent)", timeout=120000)
    prog = [pg.locator('.pai-materia').nth(i).locator('textarea[aria-label="Programma d’esame o syllabus"]').input_value() for i in (0, 1)]
    ok(prog[0].count('## ') == 3 and all('## ' + f['name'] in prog[0] for f in FILE), '3 file → 3 sezioni nel programma del primo blocco')
    ok('membrane' in prog[0].lower() and 'mendeliana' in prog[0].lower(), 'PDF italiano letto (pdf.js)')
    ok('supply' in prog[0].lower() and 'equilibrium' in prog[0].lower(), 'foto inglese letta (OCR ita+eng): ' + repr(prog[0][prog[0].find('## syllabus'):][:120]))
    ok('Termodinamica & entropia' in prog[0] and 'acido–base' in prog[0], 'Word italiano letto, entità e trattino lungo compresi')
    ok(prog[1] == '', 'il secondo blocco resta senza programma')
    ok(not pg.locator('.pai-file-errore').count(), 'nessun file «non letto»')

    # 3) ricarica a metà: la bozza si riprende identica
    pg.wait_for_timeout(500)
    pg.reload(); pg.wait_for_function("() => typeof PianiAI !== 'undefined'")
    apri(pg)
    ok(pg.locator('.pai-bozza').count() == 1 and '2 materie' in pg.locator('.pai-bozza').inner_text(), 'dopo la ricarica: «Bozza del … · 2 materie»')
    # 24/12 (6h.17): «Ricomincia» premuto per sbaglio si annulla, ma non copre una bozza nata dopo
    BOZZA = "() => localStorage.getItem('imc-bozza-piano')"; prima = pg.evaluate(BOZZA)
    pg.locator('.pai-bozza button', has_text='Ricomincia').click(); an = pg.locator('.avviso', has_text='Bozza eliminata.').get_by_role('button', name='Annulla')
    ok(pg.evaluate(BOZZA) is None and an.count() == 1, '«Ricomincia» elimina la bozza e si può annullare')
    if an.count():
        an.click(); ok(pg.evaluate(BOZZA) == prima and pg.locator('.pai-bozza').count() == 1, '«Annulla» rimette la bozza e la sua riga')
        pg.locator('.pai-bozza button', has_text='Ricomincia').click(); pg.evaluate("() => localStorage.setItem('imc-bozza-piano', '{\"quando\":1,\"blocchi\":[]}')")
        an.click(); ok(pg.evaluate(BOZZA) == '{"quando":1,"blocchi":[]}' and not pg.locator('.pai-bozza').count(), 'una bozza nata dopo non viene coperta')
        pg.evaluate("b => localStorage.setItem('imc-bozza-piano', b)", prima); apri(pg)
    pg.locator('.pai-bozza button', has_text='Riprendi').click()
    ok(pg.locator('.pai-materia').count() == 2, 'bozza ripresa: 2 blocchi')
    nomi = [pg.locator('.pai-materia').nth(i).locator('input.campo-materia-nuova').input_value() for i in (0, 1)]
    ok(nomi == ['Biologia P156', 'Economia P156'], 'bozza ripresa: materie (%s)' % nomi)
    ok(pg.locator('.pai-materia').nth(0).locator('textarea[aria-label="Programma d’esame o syllabus"]').input_value() == prog[0], 'bozza ripresa: programma identico')
    ok(pg.locator('.pai-materia').nth(0).locator('.pai-file li').count() == 3, 'bozza ripresa: i 3 file con «Togli»')
    ok(pg.locator('.pai-base input[aria-label="Ore al giorno"]').input_value() == '3', 'bozza ripresa: ore al giorno')

    # 4) due piani, minuti di ogni giorno ≤ ore indicate
    CREA(pg)
    pg.wait_for_function("() => !document.querySelector('.pai-base') && UI.studioPiano", timeout=60000)
    piani = pg.evaluate("""() => Studio.pkPiani().filter(p => p.origine === 'ai_neuro').map(p => ({ id: p.id, m: p.vincoliAI.materiaCodice, ore: p.vincoliAI.maxOreGiorno,
        giorni: p.giorni.map(g => [g.data, g.voci.reduce((s, v) => s + (v.min || 0), 0)]) }))""")
    ok(len(piani) == 2 and len({x['id'] for x in piani}) == 2 and len({x['m'] for x in piani}) == 2, '2 piani, uno per materia, id diversi (%s)' % [(x['id'], x['m']) for x in piani])
    tot = {}
    for x in piani:
        for d, m in x['giorni']: tot[d] = tot.get(d, 0) + m
    ok(tot and max(tot.values()) <= 180, 'minuti al giorno dei 2 piani insieme ≤ 180 (massimo %s il %s)' % (max(tot.values() or [0]), max(tot, key=tot.get) if tot else '-'))
    ok(sum(x['ore'] for x in piani) <= 3, 'ore divise tra le materie: %s' % [x['ore'] for x in piani])
    ok(pg.evaluate("() => localStorage.getItem('imc-bozza-piano')") is None, 'piano creato → bozza cancellata')

    # 5) piano che non ci sta: la scala al posto di «Piano critico»
    apri(pg)
    ok(not pg.locator('.pai-bozza').count(), 'nessuna bozza vecchia dopo la creazione')
    materia(pg, 0, 'Anatomia P156')
    pg.locator('.pai-materia').nth(0).locator('textarea[aria-label="Indice del libro"]').fill(INDICE(120, 'Distretto'))
    pg.locator('.pai-base input[aria-label="Ore al giorno"]').fill('0.5')
    senza_ai(pg)
    CREA(pg)
    pg.wait_for_selector('.pai-scala', timeout=30000)
    ok(pg.locator('.pai-gradino').count() == 7, 'la scala ha 7 gradini')
    ok(not pg.locator('.foglio', has_text='Piano critico').count(), 'nessun «Piano critico»')
    cons = pg.locator('.pai-gradino.consigliato')
    ok(cons.count() == 1, 'un gradino consigliato')
    g = int(cons.locator('.pai-g-num').inner_text())
    cons.click()
    pg.wait_for_function("() => !document.querySelector('.pai-base') && UI.studioPiano", timeout=60000)
    pa = pg.evaluate("() => { const p = Studio.pkPiani().find(p => p.id === UI.studioPiano); return { g: p.gradino && p.gradino.g, t: p.vincoliAI.taglio || null, n: p.giorni.length }; }")
    ok(pa['g'] == g and pa['n'] > 0, 'il consigliato crea il piano col suo gradino (G%s → %s)' % (g, pa))

    # 6) da G2 in su il menu della voce offre solo lezione e quiz
    voci = pg.evaluate("""() => { const p = Studio.pkPiani().find(p => p.id === UI.studioPiano), out = [];
        for (const g of p.giorni) for (const v of g.voci) out.push(...MenuLungo.voce(v, p, g).map(x => x.t)); return [...new Set(out)]; }""")
    ok(pa['t'] and pa['t'].get('strumenti') and not [t for t in voci if any(t.startswith(k) for k in ('Mappa', 'Flashcard', 'Costruisci', 'Ricostruisci', 'Appunto', 'Nuovo appunto'))],
       'G%s: niente mappe, flashcard né appunti nel menu della voce (%s)' % (g, voci[:8]))
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()
srv.shutdown()
print('156 wizard: %d controlli falliti' % len(err) if err else 'TUTTO OK 156 wizard')
sys.exit(1 if err else 0)
