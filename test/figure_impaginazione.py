"""24/12/2026: la didascalia va alla SUA figura anche nelle impaginazioni difficili (voci 1.4, 1.5, 1.6 di SISTEMA-FIGURE.md).
Ogni disegno del PDF di prova ha un colore suo: si ritaglia ciò che l'app mostra e si guarda il colore, non il numero.
- A didascalia SOPRA (tabelle): una tabella e una figura con la didascalia sotto; due e tre tabelle in colonna, anche quando lo spazio fra una tabella e la
  didascalia dopo è uguale o minore di quello con la sua;
- B pagina scansionata: solo immagine, o con il testo OCR invisibile: nessun ritaglio sbagliato, nessun errore;
- C pagina ruotata nel PDF (90°, 180°, 270°) o rifilata (CropBox): stesso abbinamento;
- D figura su due pagine, con «(continua)»: ogni pagina mostra la sua parte;
- E didascalia dentro il riquadro; didascalia di una tabella di solo testo, non riconosciuta, sopra un'altra tabella: niente disegno di un'altra.
- I figure vicine con la didascalia ognuna, didascalia ripetuta di nascosto, pannelli in colonna; L rimandi a capo riga («Figura 2.2 mostra…»), che non sono didascalie.
- M tabella con la testa rigata e le righe di solo testo: il ritaglio arriva al filetto che la chiude.
- N didascalia senza il suo disegno: non prende quello di un'altra né uno lontano, e non si fonde con la didascalia sopra. Aperta, mostra la pagina intera, non una striscia; un'immagine rovinata non toglie le altre.
- O didascalia a 3 pt dal disegno: resta fuori dal ritaglio.
- G disegni piccoli con la didascalia: si mostrano; di una tabella con la sola testa colorata si mostra tutta la tabella, mai la testa da sola.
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
CASI += [('E didascalia dentro il riquadro: è la sua, quella sotto non la sposta sul disegno sopra', foglio(dentro), {'8.1': 'rosso', '8.2': None}), ('E la didascalia di una tabella di solo testo non scavalca quella dopo', foglio(scavalca), {'9.2': 'blu', '9.1': None})]
# G (24/12, dai manuali veri): un disegno piccolo, fra lo 0,6 e l'1,2% della pagina, è una figura se ha la didascalia; vicino a una tabella può essere la sola testa colorata: si mostra tutta la tabella
def minuto(c, x, y, col, largo=90, alto=50): c.setFillColorRGB(*col); [c.rect(x + k * largo / 8, y - alto, largo / 8 - 2, alto * (.5 + .07 * k), fill=1, stroke=0) for k in range(8)]
def piccole(nomi, testo):
    def f(c): corpo(c, 790, testo); minuto(c, 240, 720, ROSSO); dida(c, 652, nomi[0]); corpo(c, 600, testo); minuto(c, 240, 520, BLU); dida(c, 452, nomi[1]); corpo(c, 400, testo)
    return f
def intestata(nome, testo, chiusa, lato=False):   # testa colorata, sei righe di solo testo, poi il filetto che chiude la tabella oppure niente fino alla didascalia dopo
    def f(c):
        corpo(c, 790, testo); x = 160 if lato else 60; dida(c, 700 if lato else 720, nome); minuto(c, x, 708, ROSSO, 170, 26); c.setFillColorRGB(0, 0, 0); c.setFont('Helvetica', 9)
        for k in range(6): c.drawString(x, 640 - 24 * k, '%d,%d     %d,%d' % (k, k, k + 1, k))
        if chiusa: c.line(x, 505, x + 170, 505)
        else: dida(c, 480, nome.split()[0] + ' 4.9 ' + nome.split(' ', 2)[2])
        corpo(c, 440, testo)
    return f
CASI += [('G due figure piccole (circuiti)', foglio(piccole(['Figure 4.1 A transistor symbol', 'Figure 4.2 The same symbol, mirrored'], EN)), {'4.1': 'rosso', '4.2': 'blu'}), ('G due figure piccole (biologia)', foglio(piccole(['Figura 4.1 Il neurone', 'Figura 4.2 La sinapsi'], IT)), {'4.1': 'rosso', '4.2': 'blu'}),
         ('G tabella con la sola testa colorata, chiusa da un filetto', foglio(intestata('Tabella 4.3 Redditi per fascia', IT, True)), {'4.3': 'rosso'}), ('G table with only its header coloured, closed by a rule', foglio(intestata('Table 4.3 Doses by age', EN, True)), {'4.3': 'rosso'}),
         ('G tabella senza filetto in fondo: fino alla didascalia dopo', foglio(intestata('Tabella 4.3 Redditi per fascia', IT, False)), {'4.3': 'rosso', '4.9': None}), ('G table with its caption on the side', foglio(intestata('Table 4.3 Doses', EN, True, True)), {'4.3': 'rosso'})]
# H (24/12, dai manuali veri): foto fra metà e quattro quinti della pagina, con la didascalia: si mostra. Se sopra l'immagine c'è il testo della pagina è uno sfondo, non una figura
def foto(c, col, x, y, w, h):
    i = Image.new('RGB', (100, 100), tuple(int(255 * v) for v in col)); b = io.BytesIO(); i.save(b, 'PNG'); b.seek(0); c.drawImage(ImageReader(b), x, y, w, h)
def grande(nome, testo, alto):
    def f(c): foto(c, ROSSO, 45, 790 - alto, 505, alto); dida(c, 770 - alto, nome); corpo(c, 740 - alto, testo)
    return f
def sfondo(nome, testo):
    def f(c): foto(c, (.93, .95, .9), 30, 200, 535, 600); corpo(c, 780, testo, 6); disegno(c, 660, BLU); dida(c, 522, nome); corpo(c, 490, testo, 6); corpo(c, 380, testo, 6)
    return f
CASI += [('H foto al 60% della pagina (anatomia)', foglio(grande('Figura 7.1 Il cranio visto di lato', IT, 600)), {'7.1': 'rosso'}), ('H foto al 75% (history)', foglio(grande('Figure 7.1 The harbour in 1890', EN, 700)), {'7.1': 'rosso'}), ('H sfondo colorato sotto il testo: conta la figura, non lo sfondo', foglio(sfondo('Figura 7.2 I prezzi nel tempo', IT)), {'7.2': 'blu'})]
# I (24/12, da 4.034 pagine di articoli e manuali veri): figure vicine, ognuna con la sua didascalia dentro la stessa cornice o a pochi punti: si separano. La stessa didascalia scritta due volte
# (copia nascosta per l'accessibilità) non è una seconda figura; i pannelli in colonna di una figura sola restano insieme anche se accanto se ne separano altre due
def barre(c, x, y, col, largo=170, alto=100): c.setFillColorRGB(*col); [c.rect(x + k * largo / 8, y - alto, largo / 8 - 2, alto * (.5 + .07 * k), fill=1, stroke=0) for k in range(8)]
def nome_a(c, x, y, t, nascosta=False):
    r = c.beginText(x, y); r.setFont('Helvetica', 9); r.setTextRenderMode(3 if nascosta else 0); c.setFillColorRGB(0, 0, 0); r.textLine(t); c.drawText(r)
def cornici(nomi, testo, colonna):   # due riquadri con lo sfondo chiaro che si toccano quasi (6 pt): uno sotto l'altro o affiancati
    def f(c):
        corpo(c, 790, testo)
        for k, col in enumerate((ROSSO, BLU)):
            x, y = (60, 730 - 156 * k) if colonna else (60 + 246 * k, 730); c.setFillColorRGB(.95, .95, .95); c.rect(x, y - 150, 480 if colonna else 240, 150, fill=1, stroke=0); barre(c, x + 20, y - 10, col); nome_a(c, x + 20, y - 135, nomi[k])
        corpo(c, 380, testo)
    return f
def ripetuta(nomi, testo):   # due pannelli uno sull'altro, la copia nascosta fra i due e la didascalia visibile che tocca quello sotto
    def f(c): corpo(c, 790, testo); barre(c, 60, 730, ROSSO); nome_a(c, 60, 618, nomi, True); barre(c, 60, 614, ROSSO); nome_a(c, 60, 507, nomi); corpo(c, 460, testo)
    return f
def pannelli3(nomi, testo):   # a sinistra due figure, a destra una figura sola di tre pannelli in colonna
    def f(c):
        barre(c, 60, 780, ROSSO, 200, 110); nome_a(c, 60, 655, nomi[0]); barre(c, 60, 645, BLU, 200, 110); nome_a(c, 60, 520, nomi[1])
        for k in range(3): barre(c, 272, 780 - 96 * k, VERDE, 200, 84)
        nome_a(c, 272, 488, nomi[2]); corpo(c, 450, testo)
    return f
def affiancate(nomi, testo):   # la prima didascalia finisce a 10 pt dall'inizio della seconda, sulla stessa riga: sono due (SIstyle, articoli)
    def f(c):
        corpo(c, 790, testo); barre(c, 60, 730, ROSSO); barre(c, 300, 730, BLU); c.setFont('Helvetica', 9); w = c.stringWidth(nomi[0], 'Helvetica', 9)
        nome_a(c, 290 - w, 612, nomi[0]); nome_a(c, 300, 612, nomi[1]); corpo(c, 560, testo)
    return f
CASI += [('I cornici %s (%s)' % (d, m), foglio(cornici(n, t, d == 'in colonna')), {'9.3': 'rosso', '9.4': 'blu'}) for d in ('in colonna', 'affiancate') for m, n, t in (('economia', ['Figura 9.3 La domanda', 'Figura 9.4 I redditi'], IT), ('biology', ['Figure 9.3 The cell', 'Figure 9.4 The nucleus'], EN))]
CASI += [('I didascalia ripetuta di nascosto (%s): una figura intera' % m, foglio(ripetuta(n, t)), {'9.5': 'rosso'}) for m, n, t in (('chimica', 'Figura 9.5 Le due reazioni a confronto', IT), ('law', 'Figure 9.5 The two courts compared', EN))]
CASI += [('I pannelli in colonna accanto a due figure (%s)' % m, foglio(pannelli3(n, t)), {'9.6': 'rosso', '9.7': 'blu', '9.8': 'verde'}) for m, n, t in (('fisica', ['Figura 9.6 La massa', 'Figura 9.7 La carica', 'Figura 9.8 Tre misure'], IT), ('history', ['Figure 9.6 The port', 'Figure 9.7 The mill', 'Figure 9.8 Three towns'], EN))]
CASI += [('I didascalie sulla stessa riga (%s)' % m, foglio(affiancate(n, t)), {'9.1': 'rosso', '9.2': 'blu'}) for m, n, t in (('statistica', ['Figura 9.1 La media sale piano nel tempo', 'Figura 9.2 La varianza scende'], IT), ('geology', ['Figure 9.1 The older rocks lie below', 'Figure 9.2 The younger rocks'], EN))]
CASI += [('B scansione senza testo', foglio(scansione(False)), {}), ('B scansione con testo OCR', foglio(scansione(True)), {})]
PROVA = """async ([id, nome, pa, npag]) => { await PdfCache.conserva('locale-' + id, new Uint8Array(pa), 'v1');
  await Stato.salva({ id, type: 'libro', nome, materia: nome, fonte: 'auto', mappa: null, updatedAt: Date.now(), pdf: [{ nome: nome + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: npag }] }); const l = Stato.prendi(id), out = [];
  const colore = async u => { const i = new Image(); i.src = u; await i.decode(); const c = document.createElement('canvas'); c.width = 200; c.height = 200; const x = c.getContext('2d'); x.drawImage(i, 0, 0, 200, 200); const d = x.getImageData(0, 0, 200, 200).data, n = { rosso: 0, blu: 0, verde: 0 };
    for (let k = 0; k < d.length; k += 4) { const [r, g, b] = [d[k], d[k + 1], d[k + 2]]; if (r > g + 70 && r > b + 70) n.rosso++; else if (b > r + 70 && b > g + 70) n.blu++; else if (g > r + 50 && g > b + 50) n.verde++; } return n; };
  for (let n = 1; n <= npag; n++) { const q = await PaginaLibro.pagina(l, n), p = await q.doc.getPage(q.n), { ls } = await PaginaLibro.righe(p, true), testo = ls.map(r => r.s).join('\\n'), box = await FigureLibro.trova(p, Locale.didascalia);
    const D = document.createElement('dialog'), t = document.createElement('div'); D.append(t); document.body.append(D); await FigureLibro.metti(t, l, [{ n, s: String(n), testo }]); const v = [];
    for (const f of new Set([...D.querySelectorAll('.lz-rim')].map(e => e.fig))) v.push([(/\\d+\\.\\d+/.exec(f.d.textContent) || [''])[0], f.i ? await colore(f.i.src) : null]); D.remove(); out.push({ box: box.map(x => [x.num, ...x.box.map(y => +y.toFixed(2))]), v, testo: testo.length }); }
  return out; }"""
# 60 didascalie su tre colonne e 6 figure: pagina finta, si contano le letture dei bordi delle figure. Provare tutte le combinazioni: D dopo 30 s non era finito
LAVORO = """async () => { const O = (await caricaPdfJs()).OPS, fn = [], ar = []; let letture = 0; const spia = b => new Proxy(b, { get: (t, k) => (letture++, t[k]) });
  for (let g = 0; g < 6; g++) for (let k = 0; k < 7; k++) { fn.push(O.constructPath, O.fill); ar.push([[O.rectangle], [40 + 180 * (g % 3) + 18 * k, 200 + 300 * (g / 3 | 0), 12, 80]], null); }
  const ls = Array.from({ length: 60 }, (_, k) => ({ s: 'Figura 1.' + (k + 1) + ' Prova', a: 40 + 180 * (k % 3), z: 150 + 180 * (k % 3), y: 40 + 38 * (k / 3 | 0), h: 9 })), righe = PaginaLibro.righe;
  const min = Math.min, max = Math.max; Math.min = (...x) => (letture++, min(...x)); Math.max = (...x) => (letture++, max(...x)); PaginaLibro.righe = async () => ({ ls });
  try { const r = await FigureLibro.trova({ getViewport: () => ({ width: 595, height: 842, convertToViewportPoint: (x, y) => [x, 842 - y] }), getOperatorList: async () => ({ fnArray: fn, argsArray: ar }) }, Locale.didascalia); return { figure: r.length, letture }; }
  finally { Math.min = min; Math.max = max; PaginaLibro.righe = righe; } }"""
PAGINE = [
    [('1.1', 60), ('T', 77, 137), ('1.2', 170), ('F1.2', 186, 281), ('1.3', 298), ('F1.3', 310, 411), ('1.4', 430), ('T', 447, 483), ('1.5', 521), ('T', 541, 601)],
    [('F1.1', 52, 162), ('1.1', 179), ('1.2', 206), ('T', 223, 259), ('F1.3', 275, 355), ('1.3', 371), ('F', 394, 499), ('F', 520, 645)],
    [('F1.1', 52, 128), ('1.1', 149), ('1.2', 182), ('T', 198, 234), ('F1.3', 246, 340), ('1.3', 362), ('F', 386, 497), ('F', 558, 671)],
    [('F1.1', 52, 142), ('1.1', 161), ('1.2', 193), ('T', 214, 274), ('F1.3', 335, 425), ('1.3', 447), ('F', 461, 552), ('F1.5', 573, 648), ('1.5', 670)],
    [('1.1', 60), ('T', 81, 105), ('F1.2', 118, 240), ('1.2', 257), ('F', 284, 354), ('F1.4', 383, 485), ('1.4', 503), ('1.5', 535), ('T', 554, 578)]]
FRASI = ['Figura 2.2 mostra come cambia la pressione.', 'Figure 2.3 shows how demand falls.', 'Tabella 4.1, riportata sopra, elenca i redditi.', 'Table 1.1 through Table 1.3 list the laws.', 'Figura 1.2 nella pagina 8.', 'Figure 3.3 (left) illustrates a small harbour.', 'Figure 3 shows the cell.']
DIDE = ['Figura 2.1Il cuore', 'Figura 19.18cioè circa la metà', 'Figure 7.3whereas prices rise', 'Figura 2.1 - La domanda', 'FIGURA 2.1', 'Fig. 2.1. Il neurone', 'Figure 2-1 The harbour', 'Table 3', 'Tabella 1.2: i redditi', 'Figura 2.1b Il ventricolo', 'Figure 2.1A The left side', 'TABELLA 2.1COSTI', 'Figura 5.1 (continua)', 'Table 5.1 (continued)', 'Tabella 5.1 (segue)', 'Figure 2.1 (a) The heart; (b) the lungs', 'Figura 2.1 (Fonte: archivio)']
def giusto(r, attesi):   # il colore atteso c'è, e gli altri due insieme non arrivano a un decimo. None (24/12): didascalia senza disegno, nessun ritaglio ma la pagina si vede (prima spariva)
    v = dict(r['v'])
    if {x[0] for x in r['box']} != {n for n, col in attesi.items() if col}: return False
    for num, col in attesi.items():
        c = v.get(num)
        if not col:
            if not c: return False
            continue
        if not c or c[col] < 200 or sum(x for k, x in c.items() if k != col) > c[col] / 10: return False
    return len(v) == len(attesi)
with sync_playwright() as pw:
    b = pw.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script("window.claude = { use: async () => null };"); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { await caricaFontiStudio(); await caricaChunk('pagina-libro.js', () => typeof PaginaLibro !== 'undefined'); await caricaChunk('figure-libro.js', () => typeof FigureLibro !== 'undefined'); await caricaPdfJs(); }")
    for k, (nome, pa, attesi) in enumerate(CASI):
        r = pg.evaluate(PROVA, ['fi-%d' % k, 'Libro %d' % k, pa, 1])[0]
        if not attesi: ok(r['box'] == [] and not perr, '%s: nessun ritaglio inventato (%s) %s' % (nome, r, perr[:1]))
        elif nome.startswith('G tab'): x = r['box'][0] if len(r['box']) == 1 else [0] * 5; fondo = 842 * x[4]; ok(giusto(r, attesi) and 337 <= fondo <= 365 and 842 * x[2] > 120 and not perr, '%s: la tabella intera, dalla testa all ultima riga (fino a %d pt, l ultima riga è a 322) %s %s' % (nome, fondo, r, perr[:1]))
        elif 'ripetuta' in nome: x = r['box'][0][1:] if len(r['box']) == 1 else [0] * 4; ok(giusto(r, attesi) and x[3] - x[1] > .24 and not perr, '%s: tutti e due i pannelli, alta %.2f della pagina (%s) %s' % (nome, x[3] - x[1], r, perr[:1]))
        elif nome.startswith('H'): x = r['box'][0][1:] if len(r['box']) == 1 else [0] * 4; ok(giusto(r, attesi) and (x[3] - x[1] >= .6 if 'foto' in nome else 0 < x[3] - x[1] < .25) and not perr, '%s: ritaglio alto %.2f della pagina (%s) %s' % (nome, x[3] - x[1], r, perr[:1]))
        else: ok(giusto(r, attesi) and not perr, '%s: ogni didascalia con la sua (%s) %s' % (nome, r['v'], perr[:1]))
    def alta(c): corpo(c, 780, IT); disegno(c, 720, ROSSO, 300); dida(c, 405, 'Figura 5.1 Il ciclo completo'); corpo(c, 370, IT)
    def bassa(c): disegno(c, 790, BLU, 300); dida(c, 475, 'Figura 5.1 (continua)'); corpo(c, 440, IT)
    r = pg.evaluate(PROVA, ['fi-due', 'Libro due', due(alta, bassa), 2]); ok(len(r[0]['v']) == len(r[1]['v']) == 1 and r[0]['v'][0][1]['rosso'] > 200 > r[0]['v'][0][1]['blu'] and r[1]['v'][0][1]['blu'] > 200 > r[1]['v'][0][1]['rosso'], 'D figura su due pagine: ogni pagina mostra la sua parte (%s)' % [x['v'] for x in r])
    # F pagine con tabelle di solo testo (T: l'app non le vede) e figure senza didascalia (F) fra quelle giuste (casi di D): una didascalia senza disegno resta senza, e non sposta le altre. Punti dall'alto.
    # Limite noto: didascalie dello stesso tipo un po' sopra e un po' sotto nella stessa pagina (2 dei 7 casi di D): dalla sola posizione non si distinguono
    for spec in PAGINE:
        def f(c):
            for t, *y in spec:
                if t == 'T': c.setFillColorRGB(0, 0, 0); c.setFont('Helvetica', 9); [c.drawString(75, 842 - v, 'voce della tabella con il suo valore in fondo alla riga') for v in range(y[0], y[1] + 1, 12)]
                elif t[0] == 'F': c.setFillColorRGB(*BLU); [c.rect(70 + 60 * k, 842 - y[1], 45, y[1] - y[0], fill=1, stroke=0) for k in range(7)]
                else: c.setFillColorRGB(0, 0, 0); c.setFont('Helvetica', 9); c.drawString(60, 842 - y[0], ('Tabella' if spec[spec.index((t, *y)) + 1:][:1] and spec[spec.index((t, *y)) + 1][0] == 'T' else 'Figura') + ' %s Un esempio della pagina' % t)
        attese = {t[1:]: y for t, *y in spec if t[0] == 'F' and t[1:]}; r = pg.evaluate(PROVA, ['fi-p%d' % PAGINE.index(spec), 'Pagina', foglio(f), 1])[0]['box']
        ok(len(r) == len(attese) and all(x[0] in attese and abs(x[2] * 842 - attese[x[0]][0]) < 14 for x in r), 'F %s: solo le figure giuste, attese %s (%s)' % (' '.join(t for t, *_ in spec), attese, [(x[0], round(x[2] * 842)) for x in r]))
    # H pannelli affiancati con una sola didascalia: si vedono tutti e due
    def pannelli(c): corpo(c, 790, EN, 2); [c.setFillColorRGB(*col) or [c.rect(x + 25 * k, 600, 18, 60 + 9 * k, fill=1, stroke=0) for k in range(7)] for x, col in ((60, ROSSO), (320, BLU))]; dida(c, 575, 'Figure 7.1 Two markets: demand rises on the left, supply falls on the right side'); corpo(c, 540, EN)
    r = pg.evaluate(PROVA, ['fi-pan', 'Pannelli', foglio(pannelli), 1])[0]['v']; ok(len(r) == 1 and min(r[0][1]['rosso'], r[0][1]['blu']) > 2000, 'H due pannelli affiancati, una didascalia: si vedono tutti e due (%s)' % r)
    def vicine(c):   # la didascalia della 7.1 finisce vicino al disegno della 7.2, disegnato per primo: lo scarto in altezza è lo stesso per tutti e due
        corpo(c, 790, EN, 2)
        for x, col in ((320, BLU), (60, ROSSO)): c.setFillColorRGB(*col); [c.rect(x + 25 * k, 600, 18, 60 + 9 * k, fill=1, stroke=0) for k in range(7)]
        dida(c, 555, 'Figure 7.1 Demand rises when incomes go up a lot'); c.drawString(330, 555, 'Figure 7.2 Supply falls'); corpo(c, 520, EN)
    r = pg.evaluate(PROVA, ['fi-vic', 'Vicine', foglio(vicine), 1])[0]; ok(giusto(r, {'7.1': 'rosso', '7.2': 'blu'}), 'H due figure affiancate, ognuna con la sua didascalia: restano due (%s)' % r['v'])
    # L (25/12) frasi che cominciano col nome di una figura: rimandi, non didascalie («Figura 2.2 mostra…» passava: il numero si leggeva «2», seguito da un punto). Le didascalie incollate dal PDF restano
    r = pg.evaluate("x => x.map(t => !!Locale.didascalia(t))", FRASI + DIDE); ok(not any(r[:len(FRASI)]) and all(r[len(FRASI):]), 'L rimandi e didascalie distinti: sbagliati %s' % [t for t, v in zip(FRASI + DIDE, r) if v != (t in DIDE)])
    def frasi(c): corpo(c, 790, IT); disegno(c, 730, ROSSO); dida(c, 595, 'Figura 2.1 Il cuore'); c.setFont('Helvetica', 10); [c.drawString(60, 560 - 13 * k, t) for k, t in enumerate(FRASI)]
    r = pg.evaluate(PROVA, ['fi-frasi', 'Frasi', foglio(frasi), 1])[0]; ok(giusto(r, {'2.1': 'rosso'}), 'L pagina con una figura e %d rimandi a capo riga: solo la figura (%s)' % (len(FRASI), [x[0] for x in r['v']]))
    # M (25/12) tabella con la testa rigata, righe di solo testo e un filetto in fondo: il ritaglio arriva al filetto che la chiude, non alla fine della testa; mai dentro la tabella dopo
    def rigata(c, y, col, celle, righe=12):   # y dall'alto: tre filetti di testa, le righe, il filetto in fondo (a y + 52 + 14 * righe)
        c.setStrokeColorRGB(*col); c.setLineWidth(1)
        for v in (y, y + 22, y + 46, y + 52 + 14 * righe): [c.line(60 + 133 * k, 842 - v, 193 + 133 * k, 842 - v) for k in range(3)]
        c.setFillColorRGB(0, 0, 0); c.setFont('Helvetica', 9)
        for v in [y + 15, y + 38] + [y + 60 + 14 * k for k in range(righe)]: [c.drawString(70 + 133 * k, 842 - v, celle[k]) for k in range(3)]
    for nome, testo, dd, celle in (('italiano, economia', IT, ('Tabella 8.1 Imposte per reddito', 'Tabella 8.2 Consumi'), ('reddito medio', '12,5', '0,8')), ('English, medicine', EN, ('Table 8.1 Dose by age group', 'Table 8.2 Outcomes'), ('adult patients', '12.5', '0.8'))):
        def una(c): corpo(c, 790, testo, 2); dida(c, 730, dd[0]); rigata(c, 120, ROSSO, celle); corpo(c, 460, testo)
        r = pg.evaluate(PROVA, ['fi-m1' + nome[:2], 'Rigata', foglio(una), 1])[0]['box']; ok(len(r) == 1 and 336 <= 842 * r[0][4] <= 352, 'M %s: la tabella arriva al filetto che la chiude (340 pt; ritaglio fino a %s)' % (nome, [round(842 * x[4]) for x in r]))
        def coppia(c): corpo(c, 790, testo, 2); dida(c, 730, dd[0]); rigata(c, 120, ROSSO, celle, 8); dida(c, 842 - 322, dd[1]); rigata(c, 332, BLU, celle, 8)
        r = sorted(pg.evaluate(PROVA, ['fi-m2' + nome[:2], 'Rigate', foglio(coppia), 1])[0]['box']); ok(len(r) == 2 and 280 <= 842 * r[0][4] <= 300 and 492 <= 842 * r[1][4] <= 508, 'M %s: due tabelle, ognuna fino al suo filetto (%s)' % (nome, [[round(842 * v) for v in (x[2], x[4])] for x in r]))
    # N (25/12, guasti N49.d) una didascalia il cui disegno sta altrove (pagina accanto, tabella di solo testo) non si prende quello di un'altra, né un disegno lontano; e non si fonde con quella sopra
    DIDE_DI = """async id => { const q = await PaginaLibro.pagina(Stato.prendi(id), 1); return (await FigureLibro.trova(await q.doc.getPage(q.n), Locale.didascalia)).map(x => x.dida); }"""
    NOMI = """async ([id, rotta]) => { const l = Stato.prendi(id), q = await PaginaLibro.pagina(l, 1), pagina = await q.doc.getPage(q.n), testo = (await PaginaLibro.righe(pagina, true)).ls.map(r => r.s).join('\\n'), v0 = PaginaLibro.conDida;
          if (rotta) PaginaLibro.conDida = async () => 'data:image/jpeg;base64,AAAA'; const D = document.createElement('dialog'), t = document.createElement('div'); D.append(t); document.body.append(D);
          try { await FigureLibro.metti(t, l, [{ n: 1, s: '1', testo }]); } catch (e) { return { errore: e.name }; } finally { PaginaLibro.conDida = v0; D.remove(); }
          return Object.fromEntries([...t.querySelectorAll('.lz-altre .lz-rim')].map(b => [/\\d+\\.\\d+/.exec(b.fig.d.textContent)[0], b.fig.i && b.fig.i.naturalWidth && +(b.fig.i.naturalHeight / b.fig.i.naturalWidth).toFixed(2)])); }"""
    for lingua, testo, n1, n2 in (('italiano, storia', IT, 'Figura 7.1 Il porto prima della guerra a sinistra e dopo la guerra a destra', 'Figura 7.2 Il mulino'), ('English, biology', EN, 'Figure 7.1 The cell before the division on the left, after it on the right', 'Figure 7.2 The nucleus')):
        def orfana(c):   # due pannelli, il destro più basso, la didascalia larga e subito sotto quella di una figura che sta in un'altra pagina
            corpo(c, 790, testo, 2)
            for x, giu, col in ((60, 612, ROSSO), (320, 600, BLU)): c.setFillColorRGB(*col); [c.rect(x + 25 * k, giu, 18, 60 + 9 * k, fill=1, stroke=0) for k in range(7)]
            nome_a(c, 60, 580, n1); nome_a(c, 60, 566, n2); corpo(c, 520, testo)
        i = 'fi-n1' + lingua[:2]; r = pg.evaluate(PROVA, [i, 'Orfana', foglio(orfana), 1])[0]; v = dict(r['v'])
        ok(len(r['box']) == 1 and v.get('7.1') and min(v['7.1']['rosso'], v['7.1']['blu']) > 2000, 'N %s: i due pannelli restano alla 7.1, la 7.2 senza disegno non ne prende uno (%s)' % (lingua, r))
        d = pg.evaluate(DIDE_DI, i); ok(len(d) == 1 and n2[:10] not in d[0] and d[0].startswith(n1[:10]), 'N %s: la didascalia della 7.1 non si porta dietro la 7.2 (%s)' % (lingua, d))
        def lontana(c):   # disegno con didascalia, un disegno senza didascalia, e 200 pt più in basso una didascalia sola
            corpo(c, 820, testo, 1); disegno(c, 790, ROSSO, 80); nome_a(c, 60, 692, n1[:26]); disegno(c, 600, BLU, 90); corpo(c, 470, testo); nome_a(c, 60, 296, n2); corpo(c, 250, testo)
        r = pg.evaluate(PROVA, ['fi-n2' + lingua[:2], 'Lontana', foglio(lontana), 1])[0]; ok(giusto(r, {'7.1': 'rosso', '7.2': None}), 'N %s: una didascalia sola non prende il disegno a un quarto di pagina (%s)' % (lingua, r))
        # aperta dal nome: nella pagina c'è un'altra figura, quindi la pagina intera e mai una striscia, che potrebbe mostrare l'altra (guasto 1.17). Un'immagine che non si apre lascia al loro posto le altre (2.20)
        r = pg.evaluate(NOMI, ['fi-n2' + lingua[:2], False]); ok(r.get('7.2') == 1.41 and r.get('7.1') and r['7.1'] < 1, 'N %s: la 7.2 senza disegno apre la pagina intera, la 7.1 il suo ritaglio (alto/largo %s)' % (lingua, r))
        r = pg.evaluate(NOMI, ['fi-n2' + lingua[:2], True]); ok((r.get('7.1') or 9) < 1 and '7.2' in r, 'N %s: l’immagine rovinata della 7.2 non toglie la 7.1 (%s)' % (lingua, r))
    # una frase della pagina dopo che comincia come una didascalia («Figure 7.1. The values…») non aggiunge una seconda figura con lo stesso nome
    INSIEME = """async id => { const l = Stato.prendi(id), pp = []; for (const n of [1, 2]) { const q = await PaginaLibro.pagina(l, n); pp.push({ n, s: String(n), testo: (await PaginaLibro.righe(await q.doc.getPage(q.n), true)).ls.map(r => r.s).join('\\n') }); }
      const D = document.createElement('dialog'), t = document.createElement('div'); D.append(t); document.body.append(D); await FigureLibro.metti(t, l, pp); const v = [...t.querySelectorAll('.lz-altre .lz-rim')].map(x => x.textContent), dida = pp[1].testo.split('\\n').filter(r => Locale.didascalia(r)).length; D.remove(); return { v, dida }; }"""
    for lingua, testo, nome, frase in (('italiano, chimica', IT, 'Figura 7.1 Le due reazioni', 'Figura 7.1. I valori sono medie di tre prove.'), ('English, economics', EN, 'Figure 7.1 The two markets', 'Figure 7.1. Values are means of three years.')):
        def prima(c): corpo(c, 790, testo); disegno(c, 700, ROSSO); dida(c, 560, nome); corpo(c, 500, testo)
        def poi(c): corpo(c, 790, testo); c.drawString(60, 700, frase); corpo(c, 660, testo)
        i = 'fi-n3' + lingua[:2]; pg.evaluate(PROVA, [i, 'Insieme', due(prima, poi), 2]); r = pg.evaluate(INSIEME, i)
        ok(r['dida'] == 1 and r['v'] == [' '.join(nome.split()[:2])], 'N %s: la frase della pagina dopo non è una seconda figura (%s)' % (lingua, r))
    # O (guasti N49.d) didascalia a 3 pt dal disegno: il ritaglio non la taglia a metà. Punti dall'alto; corpo 9: la riga va da 9 pt sopra a 2 pt sotto la sua base
    for lingua, testo, n1, n2 in (('italiano, fisica', IT, 'Figura 7.1 La molla', 'Tabella 7.2 Le masse'), ('English, law', EN, 'Figure 7.1 The appeals', 'Table 7.2 The courts')):
        def stretta(c): corpo(c, 800, testo, 2); disegno(c, 740, ROSSO); nome_a(c, 60, 608, n1); nome_a(c, 60, 446, n2); tabella(c, 440, BLU); corpo(c, 300, testo)
        i = 'fi-o' + lingua[:2]; pg.evaluate(PROVA, [i, 'Stretta', foglio(stretta), 1]); r = pg.evaluate("async id => { const q = await PaginaLibro.pagina(Stato.prendi(id), 1); return Object.fromEntries((await FigureLibro.trova(await q.doc.getPage(q.n), Locale.didascalia)).map(x => [x.num, [x.box[1] * 842, x.box[3] * 842]])); }", i)
        ok(len(r) == 2 and 221.5 <= r['7.1'][1] <= 225 and 398 <= r['7.2'][0] <= 402.5, 'O %s: il ritaglio si ferma prima della didascalia, sotto e sopra (%s)' % (lingua, r))
    # Z quanto lavoro fa: si contano le distanze e gli elementi letti, non i millisecondi (in CI ballano)
    r = pg.evaluate(LAVORO); ok(r['figure'] == 6 and r['letture'] < 60 * 6 * 400, 'Z 60 didascalie e 6 figure: %s letture dei riquadri, senza provare tutte le combinazioni' % r)
    ok(not perr, 'nessun errore di pagina %s' % perr[:2]); b.close()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(bool(err))
