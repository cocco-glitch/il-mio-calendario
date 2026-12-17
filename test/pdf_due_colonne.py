"""153: PDF di prova a due colonne (reportlab), due materie e due lingue, per test/figure_ritagliate.py e test/figure_allineate.py.
- p. 1 IT (biologia): FIGURA 7.34 col disegno a destra e la didascalia A LATO; FIGURA 7.35 con la didascalia SOTTO; barra di testata,
  filetto separatore, riquadro «Approfondimento» di solo testo, filigrana diagonale; corpo nell'altra colonna.
- p. 2 EN (economia): Figure 3.2, grafico di linee con le etichette degli assi fuori dagli assi; didascalia sotto."""
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from PIL import Image, ImageDraw

W, H = A4   # 595 x 842
IT_CORPO = ('La meiosi è divisa in due divisioni successive. Nella profase I i cromosomi omologhi si appaiano e '
            'si scambiano tratti di cromatidi con il crossing-over. Nella metafase I le tetradi si allineano '
            'sulla piastra equatoriale e in anafase I gli omologhi migrano ai poli opposti della cellula. ') * 4
EN_CORPO = ('A market is in equilibrium when the quantity demanded equals the quantity supplied. When the price is above '
            'the equilibrium, sellers cannot sell all their goods and the price falls. When it is below, buyers compete '
            'and the price rises until the two curves meet again. ') * 4

def colonna(c, testo, x, y0, y1, w=235, size=9):
    """Testo del corpo a capo nella colonna (x, da y0 in giù fino a y1)."""
    c.setFont('Helvetica', size); parole = testo.split(); riga = ''; y = y0
    for p in parole:
        if c.stringWidth(riga + ' ' + p, 'Helvetica', size) > w:
            c.drawString(x, y, riga.strip()); riga = p; y -= size + 3
            if y < y1: return
        else: riga += ' ' + p
    if riga: c.drawString(x, y, riga.strip())

def raster():
    i = Image.new('RGB', (200, 200), 'white'); d = ImageDraw.Draw(i)
    for k in range(8): d.ellipse((10 + k * 10, 10 + k * 8, 120 + k * 8, 120 + k * 6), outline=(180, 40 + k * 20, 60), width=3)
    b = io.BytesIO(); i.save(b, 'PNG'); b.seek(0); return ImageReader(b)

def pdf():
    b = io.BytesIO(); c = canvas.Canvas(b, pagesize=A4)
    # ---------- p. 1 IT ----------
    c.setFillColorRGB(.15, .35, .6); c.rect(50, 800, 495, 12, fill=1, stroke=0)          # barra di testata (sottile)
    c.setFillColorRGB(1, 1, 1); c.setFont('Helvetica', 8); c.drawString(54, 803, '310  CAPITOLO 7  Riproduzione e ciclo cellulare')
    c.saveState(); c.setFillColorRGB(.85, .85, .85); c.setFont('Helvetica', 40); c.translate(150, 300); c.rotate(40)
    c.drawString(0, 0, 'Copia riservata allo studente'); c.restoreState()            # filigrana diagonale (testo)
    c.setFillColorRGB(0, 0, 0); colonna(c, IT_CORPO, 50, 780, 190)                      # colonna sinistra: corpo
    c.setFillColorRGB(.93, .93, .88); c.setStrokeColorRGB(.4, .4, .4); c.rect(50, 60, 235, 110, fill=1, stroke=1)   # riquadro di solo testo
    c.setFillColorRGB(0, 0, 0); c.setFont('Helvetica-Bold', 9); c.drawString(58, 155, 'Approfondimento: la non disgiunzione')
    c.setFont('Helvetica', 8)
    for k, r in enumerate(['Se gli omologhi non si separano in anafase I,', 'i gameti ricevono un cromosoma in più o in meno.',
                           'È la causa più frequente delle trisomie.', 'Il rischio cresce con l’età materna.']): c.drawString(58, 140 - 12 * k, r)
    # FIGURA 7.34: disegno a destra nella colonna destra, didascalia A LATO (a sinistra del disegno)
    c.drawImage(raster(), 430, 660, 100, 100)                                           # immagine incorporata
    c.setStrokeColorRGB(.2, .5, .3); c.setLineWidth(1.5)
    for k in range(14): c.circle(440 + (k % 5) * 22, 575 + (k // 5) * 26, 8, stroke=1, fill=0)   # tracciati
    c.setFillColorRGB(0, 0, 0); c.setFont('Helvetica', 7); c.drawString(432, 650, 'Zigote 2n'); c.drawString(500, 566, 'Gameti n')   # etichette
    c.setFont('Helvetica-Bold', 7.5); c.drawString(312, 748, 'FIGURA 7.34 Il ciclo')
    c.setFont('Helvetica', 7.5); c.drawString(312, 739, 'vitale di un organismo'); c.drawString(312, 730, 'diploide con la meiosi.')
    c.setStrokeColorRGB(.6, .6, .6); c.setLineWidth(.5); c.line(310, 530, 545, 530)    # filetto separatore isolato
    # FIGURA 7.35: disegno su tutta la colonna destra, didascalia SOTTO
    c.setStrokeColorRGB(.5, .2, .2); c.setLineWidth(2)
    for k in range(12): c.line(320 + k * 18, 360, 330 + k * 18, 490)
    for k in range(10): c.bezier(320, 380 + k * 10, 400, 420 + k * 8, 460, 340 + k * 9, 540, 400 + k * 6)
    c.setFont('Helvetica', 7); c.drawString(322, 492, 'cromatidi fratelli'); c.drawString(470, 350, 'chiasma')
    c.setFont('Helvetica-Bold', 7.5); c.drawString(312, 330, 'FIGURA 7.35 Crossing-over tra cromatidi non fratelli')
    c.setFont('Helvetica', 7.5); c.drawString(312, 321, 'durante la profase I.')
    colonna(c, IT_CORPO, 310, 290, 60)                                                  # colonna destra: corpo sotto
    c.showPage()
    # ---------- p. 2 EN ----------
    c.setFillColorRGB(0, 0, 0); colonna(c, EN_CORPO, 310, 780, 60)                      # colonna destra: corpo
    c.setStrokeColorRGB(.85, .85, .85); c.setLineWidth(.4)
    for k in range(8): c.line(90, 470 + k * 28, 290, 470 + k * 28)                     # griglia
    c.setStrokeColorRGB(0, 0, 0); c.setLineWidth(1.2); c.line(90, 470, 90, 690); c.line(90, 470, 290, 470)   # assi
    c.setStrokeColorRGB(.1, .3, .8); c.setLineWidth(2); c.line(100, 680, 280, 490)     # domanda
    c.setStrokeColorRGB(.8, .3, .1); c.line(100, 490, 280, 680)                         # offerta
    c.setFillColorRGB(0, 0, 0); c.setFont('Helvetica', 8)
    c.drawString(58, 690, 'Price'); c.drawString(250, 458, 'Quantity'); c.drawString(282, 682, 'S'); c.drawString(282, 486, 'D')
    c.setFont('Helvetica-Bold', 8); c.drawString(60, 440, 'Figure 3.2 Supply and demand curves. The equilibrium is')
    c.setFont('Helvetica', 8); c.drawString(60, 430, 'where the two curves cross.')
    colonna(c, EN_CORPO, 50, 400, 60)
    c.showPage(); c.save(); return list(b.getvalue())

TESTI = ['FIGURA 7.34 Il ciclo vitale di un organismo diploide con la meiosi.\nFIGURA 7.35 Crossing-over tra cromatidi non fratelli durante la profase I.\n' + IT_CORPO,
         'Figure 3.2 Supply and demand curves. The equilibrium is where the two curves cross.\n' + EN_CORPO]
