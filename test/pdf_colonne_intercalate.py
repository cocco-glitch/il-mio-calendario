"""Didascalie a due colonne (A, 20/12, scheda docs/schede/2026-12-20-didascalie-due-colonne.md): PDF di prova (reportlab) con il
flusso INTERCALATO come nei libri impaginati: a ogni altezza si scrive prima la riga della colonna sinistra, poi quella della destra.
Intercolonna stretta (12 pt, sotto le 2,5 altezze di riga della vecchia soglia). Due materie e due lingue:
- p. 1 IT (fisiologia): disegno e didascalia «Figura 4.12 …» su due righe nella colonna sinistra; corpo nella colonna destra alla stessa y;
- p. 2 EN (economia): «Figure 3.2 …» nella colonna destra; corpo nella sinistra;
- p. 3 una sola colonna larga con didascalia (caso negativo: nulla cambia)."""
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

W, H = A4
DIDA = ['Figura 4.12 Conduzione saltatoria nell’assone mielinizzato: il potenziale d’azione salta da un nodo di Ranvier al successivo.',
        'Figure 3.2 Supply and demand curves cross at the equilibrium price and quantity of the market.',
        'Figura 2.1 Il ciclo cardiaco: sistole e diastole dei ventricoli e degli atri, con le valvole aperte e chiuse nelle quattro fasi.']
X1, X2, LARGA = 50, 307, 238          # colonne: 50–288 e 307–545 (intercolonna 19 → 12 dopo la riga più lunga)
IT_DX = ('la conduzione saltatoria è circa 15 volte più veloce di quella continua perché il potenziale d’azione salta da un nodo '
         'all’altro e la membrana mielinizzata non si depolarizza lungo il tratto internodale. ') * 6
IT_SX = ('Nel neurone il potenziale d’azione nasce nel cono di emergenza e si propaga lungo l’assone senza perdere ampiezza. ') * 4
EN_SX = ('A market is in equilibrium when the quantity demanded equals the quantity supplied, and the price stops moving. ') * 8
EN_DX = ('When the price is above the equilibrium, sellers cannot sell all their goods and the price falls back. ') * 4

def righe_di(c, testo, font, size, w):
    out, r = [], ''
    for p in testo.split():
        if c.stringWidth((r + ' ' + p).strip(), font, size) > w: out.append(r.strip()); r = p
        else: r += ' ' + p
    if r.strip(): out.append(r.strip())
    return out

def disegno(c, x, y):
    c.setStrokeColorRGB(.3, .3, .6); c.setLineWidth(1.5)
    for k in range(10): c.line(x + 10 + k * 20, y, x + 20 + k * 20, y + 150)

def giustifica(c, x, y, t, f, s, w=LARGA):
    """Riga giustificata come nei libri: finisce sul bordo della colonna (spazio tra le parole allargato, operatore Tw)."""
    n, lt = t.count(' '), c.stringWidth(t, f, s)
    o = c.beginText(x, y); o.setFont(f, s)
    if n and lt < w and lt > .8 * w: o.setWordSpace((w - lt) / n)
    o.textLine(t); c.drawText(o)

def pagina(c, sx, dx, fig_sx):
    """sx/dx: liste di (y, testo, font, size) per colonna; scritte alternate alla stessa y (flusso intercalato)."""
    ys = sorted({y for y, *_ in sx} | {y for y, *_ in dx}, reverse=True)
    for y in ys:
        for col, x in ((sx, X1), (dx, X2)):
            for yy, t, f, s in col:
                if yy == y: giustifica(c, x, y, t, f, s)

def pdf():
    b = io.BytesIO(); c = canvas.Canvas(b, pagesize=A4)
    # ---------- p. 1 IT: figura e didascalia a sinistra, corpo a destra ----------
    disegno(c, X1, 560)
    dida = righe_di(c, DIDA[0], 'Times-Roman', 9, LARGA)
    sx = [(540 - 11 * i, r, 'Times-Roman', 9) for i, r in enumerate(dida)]
    sx += [(500 - 11.5 * i, r, 'Times-Roman', 9.5) for i, r in enumerate(righe_di(c, IT_SX, 'Times-Roman', 9.5, LARGA))]
    dx = [(780 - 11.5 * i, r, 'Times-Roman', 9.5) for i, r in enumerate(righe_di(c, IT_DX, 'Times-Roman', 9.5, LARGA))]
    dx = [x for x in dx if x[0] > 300] + [(540, 'cioè circa 15 volte maggiore della velocità di un assone amielinico', 'Times-Roman', 9.5)]
    dx = [x for x in dx if not (x[0] != 540 and abs(x[0] - 540) < 6) and not (x[0] < 540 and x[0] > 520)]
    dx = [x if x[0] != 540 else (540, righe_di(c, x[1] + ' ' + IT_DX, 'Times-Roman', 9.5, LARGA)[0], *x[2:]) for x in dx]
    pagina(c, sx, dx, True); c.showPage()
    # ---------- p. 2 EN: figura e didascalia a destra, corpo a sinistra ----------
    disegno(c, X2, 560)
    dida = righe_di(c, DIDA[1], 'Times-Roman', 9, LARGA)
    dx = [(540 - 11 * i, r, 'Times-Roman', 9) for i, r in enumerate(dida)]
    dx += [(500 - 11.5 * i, r, 'Times-Roman', 9.5) for i, r in enumerate(righe_di(c, EN_DX, 'Times-Roman', 9.5, LARGA))]
    sx = [(780 - 11.5 * i, r, 'Times-Roman', 9.5) for i, r in enumerate(righe_di(c, EN_SX, 'Times-Roman', 9.5, LARGA))]
    sx = [x for x in sx if x[0] > 300 and abs(x[0] - 540) >= 6 and not 500 < x[0] < 540] + [(540, righe_di(c, 'whereas buyers keep buying more units as the price falls ' + EN_DX, 'Times-Roman', 9.5, LARGA)[0], 'Times-Roman', 9.5)]
    pagina(c, sx, dx, False); c.showPage()
    # ---------- p. 3: una colonna sola (caso negativo) ----------
    disegno(c, 150, 560)
    for i, r in enumerate(righe_di(c, DIDA[2], 'Times-Roman', 9, 495)): giustifica(c, X1, 540 - 11 * i, r, 'Times-Roman', 9, 495)
    for i, r in enumerate(righe_di(c, IT_SX, 'Times-Roman', 9.5, 495)): giustifica(c, X1, 500 - 11.5 * i, r, 'Times-Roman', 9.5, 495)
    c.showPage(); c.save(); return list(b.getvalue())

