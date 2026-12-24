"""24/12/2026: la didascalia va alla SUA figura anche nelle impaginazioni difficili (voci 1.4, 1.5, 1.6 di SISTEMA-FIGURE.md).
Ogni disegno del PDF di prova ha un colore suo: si ritaglia ciò che l'app mostra e si guarda il colore, non il numero.
- A didascalia SOPRA (tabelle): una tabella e una figura con la didascalia sotto; due e tre tabelle in colonna, anche quando lo spazio fra una tabella e la
  didascalia dopo è uguale o minore di quello con la sua;
- B pagina scansionata: solo immagine, o con il testo OCR invisibile: nessun ritaglio sbagliato, nessun errore;
- C pagina ruotata nel PDF (90°, 180°, 270°) o rifilata (CropBox): stesso abbinamento;
- D figura su due pagine, con «(continua)»: ogni pagina mostra la sua parte;
- E didascalia dentro il riquadro; didascalia di una tabella di solo testo, non riconosciuta, sopra un'altra tabella: niente disegno di un'altra.
Italiano ed inglese, più materie. Uso: python3 test/figure_impaginazione.py"""
import io, os, subprocess, sys
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, os.path.join(RAD, 'test'))
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from PIL import Image
ROSSO, BLU, VERDE = (.85, .1, .1), (.1, .2, .85), (.1, .6, .2)
def corpo(c, y, testo, n=3):
    c.setFillColorRGB(0, 0, 0); c.setFont('Helvetica', 10)
    for k in range(n): c.drawString(60, y - 13 * k, testo)
def tabella(c, y, col, alta=100):   # y = bordo alto; righe colorate, con celle di testo
    c.setStrokeColorRGB(*col); c.setFillColorRGB(*col); c.setLineWidth(1)
    for k in range(6): c.line(60, y - k * alta / 5, 460, y - k * alta / 5)
    for k in range(4): c.line(60 + k * 400 / 3, y, 60 + k * 400 / 3, y - alta)
    c.rect(62, y - alta / 5 + 2, 396, alta / 5 - 4, fill=1, stroke=0); c.setFillColorRGB(0, 0, 0); c.setFont('Helvetica', 9)
    for r in range(1, 5):
        for k in range(3): c.drawString(70 + k * 400 / 3, y - (r + .7) * alta / 5, '%d,%d' % (r, k))
def disegno(c, y, col, alta=120):
    c.setFillColorRGB(*col)
    for k in range(8): c.rect(80 + k * 45, y - alta, 30, alta * (.4 + .07 * k), fill=1, stroke=0)
def dida(c, y, t): c.setFillColorRGB(0, 0, 0); c.setFont('Helvetica-Bold', 10); c.drawString(60, y, t)
def foglio(f, giro=0, taglio=None):   # giro: contenuto girato nel file e pagina ruotata, così sullo schermo è dritta; taglio: CropBox, la parte di pagina che si vede
    b = io.BytesIO(); c = canvas.Canvas(b, pagesize=A4); W, H = A4   # con 90 e 270 reportlab scambia già i lati
    if giro == 90: c.translate(H, 0); c.rotate(90)
    if giro == 180: c.translate(W, H); c.rotate(180)
    if giro == 270: c.translate(0, W); c.rotate(270)
    if taglio: c.setCropBox(taglio)
    f(c); giro and c.setPageRotation(giro); c.showPage(); c.save(); return list(b.getvalue())
def due(f, g):
    b = io.BytesIO(); c = canvas.Canvas(b, pagesize=A4); f(c); c.showPage(); g(c); c.showPage(); c.save(); return list(b.getvalue())
IT, EN = 'Il testo della pagina continua qui, con parole di ogni giorno e senza numeri.', 'The text of the page goes on here, with everyday words and no numbers at all.'
def mista(c): corpo(c, 780, IT); dida(c, 720, 'Tabella 2.1 Dosi per fascia di età'); tabella(c, 708, ROSSO); corpo(c, 580, IT); disegno(c, 530, BLU); dida(c, 392, 'Figura 2.2 Andamento nel tempo'); corpo(c, 360, IT)
def pila(n, suo, altro, nomi, testo):   # suo = spazio fra didascalia e tabella; altro = fra una tabella e la didascalia dopo
    def f(c):
        y = 740; corpo(c, 790, testo, 2)
        for k in range(n): dida(c, y, nomi[k]); tabella(c, y - 3 - suo, (ROSSO, BLU, VERDE)[k], 90); y -= 3 + suo + 90 + altro + 8
        corpo(c, y - 40, testo)
    return f
def sotto(n, suo, altro, nomi, testo):   # la stessa colonna con le didascalie SOTTO le figure
    def f(c):
        y = 740; corpo(c, 790, testo, 2)
        for k in range(n): disegno(c, y, (ROSSO, BLU, VERDE)[k], 90); y -= 90 + suo + 8; dida(c, y, nomi[k]); y -= 3 + altro
        corpo(c, y - 40, testo)
    return f
def scansione(ocr):
    def f(c):
        i = Image.new('RGB', (600, 840), 'white')
        for x in range(100, 500):
            for y in range(300, 500): i.putpixel((x, y), (217, 26, 26))
        b = io.BytesIO(); i.save(b, 'PNG'); b.seek(0); c.drawImage(ImageReader(b), 0, 0, A4[0], A4[1])
        if ocr: t = c.beginText(60, 320); t.setTextRenderMode(3); t.setFont('Helvetica', 10); t.textLine('Figura 4.1 Il cuore visto da davanti'); c.drawText(t)
    return f
T3 = ['Tabella 3.1 Imposte', 'Tabella 3.2 Redditi', 'Tabella 3.3 Consumi']; E3 = ['Table 3.1 Demand', 'Table 3.2 Supply', 'Table 3.3 Prices']; F3 = ['Figure 6.1 The heart', 'Figure 6.2 The lungs', 'Figure 6.3 The liver']
CASI = [('A tabella con didascalia sopra e figura con didascalia sotto', foglio(mista), {'2.1': 'rosso', '2.2': 'blu'})]
for n in (2, 3):
    for suo, altro in ((8, 24), (12, 12), (14, 10)):
        CASI.append(('A %d tabelle, didascalia sopra (sua a %d pt, l altra a %d)' % (n, suo, altro), foglio(pila(n, suo, altro, T3 if n == 3 else E3, IT if n == 3 else EN)), dict(zip(['3.1', '3.2', '3.3'][:n], ['rosso', 'blu', 'verde']))))
        CASI.append(('A %d figure, didascalia sotto (sua a %d pt, l altra a %d)' % (n, suo, altro), foglio(sotto(n, suo, altro, F3, EN)), dict(zip(['6.1', '6.2', '6.3'][:n], ['rosso', 'blu', 'verde']))))
for g in (90, 180, 270): CASI.append(('C pagina ruotata di %d°' % g, foglio(mista, g), {'2.1': 'rosso', '2.2': 'blu'}))
CASI.append(('C pagina rifilata (CropBox)', foglio(mista, 0, (40, 60, 560, 810)), {'2.1': 'rosso', '2.2': 'blu'}))
# E (24/12, trovati su 1.158 pagine di PDF veri): didascalia dentro il riquadro del suo disegno; didascalia di una tabella di solo testo, che non è riconosciuta, sopra un'altra tabella
def dentro(c):
    corpo(c, 790, EN, 2); disegno(c, 745, VERDE, 90); c.setStrokeColorRGB(*ROSSO); c.setLineWidth(3)
    for k in range(6): c.rect(60 + k, 440 + k, 400 - 2 * k, 170 - 2 * k)
    c.setFillColorRGB(*ROSSO); c.rect(90, 470, 330, 60, fill=1, stroke=0); dida(c, 575, 'Figure 8.1 The frame'); dida(c, 424, 'Figure 8.2 The second frame'); corpo(c, 200, EN)
def scavalca(c):
    corpo(c, 790, IT, 2); dida(c, 730, 'Tabella 9.1 Sigle'); c.setFont('Helvetica', 10)
    for k in range(3): c.drawString(60, 712 - 14 * k, 'sigla %d e il suo significato per esteso nella colonna accanto' % k)
    dida(c, 655, 'Tabella 9.2 Simboli'); c.setFillColorRGB(*BLU)   # due colonne di simboli staccate: due disegni, una sola didascalia
    for x in (60, 260):
        for k in range(8): c.rect(x + 18 * k, 560, 12, 40 + 5 * k, fill=1, stroke=0)
    corpo(c, 500, IT)
CASI += [('E didascalia dentro il riquadro: è la sua, quella sotto non la sposta sul disegno sopra', foglio(dentro), {'8.1': 'rosso'}), ('E la didascalia di una tabella di solo testo non scavalca quella dopo', foglio(scavalca), {'9.2': 'blu'})]
CASI += [('B scansione senza testo', foglio(scansione(False)), {}), ('B scansione con testo OCR', foglio(scansione(True)), {})]
PROVA = """async ([id, nome, pa, npag]) => { await PdfCache.conserva('locale-' + id, new Uint8Array(pa), 'v1');
  await Stato.salva({ id, type: 'libro', nome, materia: nome, fonte: 'auto', mappa: null, updatedAt: Date.now(), pdf: [{ nome: nome + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: npag }] }); const l = Stato.prendi(id), out = [];
  const colore = async u => { const i = new Image(); i.src = u; await i.decode(); const c = document.createElement('canvas'); c.width = 200; c.height = 200; const x = c.getContext('2d'); x.drawImage(i, 0, 0, 200, 200); const d = x.getImageData(0, 0, 200, 200).data, n = { rosso: 0, blu: 0, verde: 0 };
    for (let k = 0; k < d.length; k += 4) { const [r, g, b] = [d[k], d[k + 1], d[k + 2]]; if (r > g + 70 && r > b + 70) n.rosso++; else if (b > r + 70 && b > g + 70) n.blu++; else if (g > r + 50 && g > b + 50) n.verde++; } return n; };
  for (let n = 1; n <= npag; n++) { const q = await PaginaLibro.pagina(l, n), p = await q.doc.getPage(q.n), { ls } = await PaginaLibro.righe(p, true), testo = ls.map(r => r.s).join('\\n'), box = await FigureLibro.trova(p, Locale.didascalia);
    const D = document.createElement('dialog'), t = document.createElement('div'), f = document.createElement('div'); D.append(t, f); document.body.append(D); await FigureLibro.metti(f, t, l, [{ n, s: String(n), testo }]); const v = [];
    for (const e of D.querySelectorAll('.lz-fig')) v.push([(/\\d+\\.\\d+/.exec(e.querySelector('.lz-dida').textContent) || [''])[0], e.querySelector('img') ? await colore(e.querySelector('img').src) : null]); D.remove(); out.push({ box: box.map(x => [x.num, ...x.box.map(y => +y.toFixed(2))]), v, testo: testo.length }); }
  return out; }"""
def giusto(v, attesi):   # il colore atteso c'è, e gli altri due insieme non arrivano a un decimo
    v = dict(v)
    for num, col in attesi.items():
        c = v.get(num)
        if not c or c[col] < 200 or sum(x for k, x in c.items() if k != col) > c[col] / 10: return False
    return len(v) == len(attesi)
with sync_playwright() as pw:
    b = pw.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script("window.claude = { use: async () => null };"); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { await caricaFontiStudio(); await caricaChunk('pagina-libro.js', () => typeof PaginaLibro !== 'undefined'); await caricaChunk('figure-libro.js', () => typeof FigureLibro !== 'undefined'); await caricaPdfJs(); }")
    for k, (nome, pa, attesi) in enumerate(CASI):
        r = pg.evaluate(PROVA, ['fi-%d' % k, 'Libro %d' % k, pa, 1])[0]
        if nome.startswith('B'): ok(r['box'] == [] and not perr, '%s: nessun ritaglio inventato (%s) %s' % (nome, r, perr[:1]))
        else: ok(giusto(r['v'], attesi) and not perr, '%s: ogni didascalia con la sua (%s) %s' % (nome, r['v'], perr[:1]))
    def alta(c): corpo(c, 780, IT); disegno(c, 720, ROSSO, 300); dida(c, 405, 'Figura 5.1 Il ciclo completo'); corpo(c, 370, IT)
    def bassa(c): disegno(c, 790, BLU, 300); dida(c, 475, 'Figura 5.1 (continua)'); corpo(c, 440, IT)
    r = pg.evaluate(PROVA, ['fi-due', 'Libro due', due(alta, bassa), 2]); ok(len(r[0]['v']) == len(r[1]['v']) == 1 and r[0]['v'][0][1]['rosso'] > 200 > r[0]['v'][0][1]['blu'] and r[1]['v'][0][1]['blu'] > 200 > r[1]['v'][0][1]['rosso'], 'D figura su due pagine: ogni pagina mostra la sua parte (%s)' % [x['v'] for x in r])
    ok(not perr, 'nessun errore di pagina %s' % perr[:2]); b.close()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(bool(err))
