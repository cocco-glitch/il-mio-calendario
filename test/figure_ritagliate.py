"""153 (17/12/2026, segnalazione dell'utente: nella lezione arriva la pagina intera e il tocco apre il PDF, la lezione si interrompe).
Decisioni dell'utente: D1 tutte le figure delle pagine del concetto, ritagliate una per una (la citata dopo il suo paragrafo, le altre in
fondo); D2 tocco = figura grande SOPRA la lezione, zoom con due dita e +/−, «Chiudi» torna allo stesso punto, dentro «Apri nel libro»;
D3 a Claude al massimo 4 figure ritagliate per concetto, oltre solo la didascalia.
Regola universale (struttura della pagina, nessuna parola di un libro): scatole del disegno dall'operator list di pdf.js (immagini e
tracciati sotto la matrice corrente), via filetti sottili, fondi a tutta pagina e riquadri di solo testo; scatole vicine raggruppate;
ogni riga che comincia con una didascalia (Lettore.didascalia, per riga) si lega al gruppo più vicino, sopra, sotto o a lato.
PDF generato a due colonne (reportlab), due materie e due lingue:
- p. 1 IT (biologia): FIGURA 7.34 col disegno a destra e la didascalia A LATO; FIGURA 7.35 con la didascalia SOTTO; barra di testata,
  filetto separatore, riquadro «Approfondimento» di solo testo, filigrana diagonale; corpo nell'altra colonna.
- p. 2 EN (economia): Figure 3.2, grafico di linee con le etichette degli assi fuori dagli assi; didascalia sotto.
Controlli: A rilevamento (numero, riquadro dentro la sua colonna, non la pagina intera; etichette dentro; niente falsi); B lezione:
miniature ritagliate, 7.34 subito dopo il paragrafo che la nomina, 7.35 in fondo; corsivo al posto di *asterischi*; C tocco: visore
sopra la lezione (la lezione resta, nessun lettore aperto), +/−, due dita, «Chiudi» torna allo stesso punto, «Apri nel libro» apre il
libro lì; una riga a 360 px; D a Claude le figure ritagliate etichettate (≤ 4), non le pagine; E EN uguale; F nessun errore JS.
Servizi simulati: `sample` del visore (window.claude), PDF nella cache locale. Chromium 360 px su dist-artefatto/."""
import io, os, subprocess
from playwright.sync_api import sync_playwright
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from PIL import Image, ImageDraw
from comune import servi, MASCOTTE_SPENTA

RAD = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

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
SAMPLE = """window.__chiamate = []; window.claude = { use: async c => c !== 'sample' ? null : async (turni, o) => {
  const p = turni.map(t => t.content).join('\\n'); const img = (o.images || []).map(b => [b.type, b.size]);
  if (p.includes('domande di verifica')) return { text: JSON.stringify({ domande: [] }), modelTierApplied: o.modelTier };
  window.__chiamate.push({ p, img });
  const t = p.includes('«meiosi»') ? 'La meiosi dimezza il corredo nella *profase I* e nelle fasi dopo [p. 310].\\n\\nIl ciclo vitale alterna fasi diploidi e aploidi, come mostra la Figura 7.34 [p. 310].\\n\\nNel *pachitene* avviene lo scambio tra cromatidi [p. 310].'
    : 'Equilibrium is where supply meets demand, see Figure 3.2 [p. 311].\\n\\nPrices move toward it [p. 311].';
  return { text: t, modelTierApplied: o.modelTier, modelApplied: null }; } };"""
RIGA = "(sel) => { const b = [...document.querySelectorAll(sel)].filter(x => x.offsetParent); return { n: b.length, righe: new Set(b.map(x => Math.round(x.getBoundingClientRect().top))).size, fuori: b.filter(x => x.getBoundingClientRect().right > 360.5 || x.scrollWidth > x.clientWidth + 1).length }; }"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, has_touch=True, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("""async ([t, pa]) => { await caricaFontiStudio(); await PdfCache.conserva('locale-fr', new Uint8Array(pa), 'v1');
      await Promise.all([Stato.salva({ id: 'fr-lib', type: 'libro', updatedAt: 0, nome: 'Biologia e mercati', materia: 'Biologia', fonte: 'auto',
        mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 2, stampDa: 310 }] }, pdf: [{ nome: 'due-colonne.pdf', id: 'locale-fr', versione: 'v1', pagine: 2 }] }),
        TestoPdf.inCache('bib:locale-fr', 'eol', t)]); }""", [TESTI, pdf()])
    pg.evaluate("() => Promise.all([caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'), caricaChunk('lettore.js', () => typeof Lettore !== 'undefined')])")

    # ---------- A. rilevamento sulla pagina ----------
    r = pg.evaluate("""async () => { try { await caricaChunk('figure-libro.js', () => typeof FigureLibro !== 'undefined'); } catch (e) { return 'chunk: ' + e.message; }
      await caricaChunk('pagina-libro.js', () => typeof PaginaLibro !== 'undefined'); const lib = Stato.prendi('fr-lib'), out = [];
      for (const n of [1, 2]) { const q = await PaginaLibro.pagina(lib, n); out.push(await FigureLibro.trova(await q.doc.getPage(q.n), Lettore.didascalia)); }
      return out; }""")
    if isinstance(r, str):
        ok(False, 'A FigureLibro nel chunk figure-libro.js (%s)' % r); r = [[], []]
    p1, p2 = r
    num = lambda fs: sorted(f['num'] for f in fs)
    ok(num(p1) == ['7.34', '7.35'], 'A p. 1 IT: due figure, 7.34 (didascalia a lato) e 7.35 (sotto), nient\'altro (%s)' % [(f['num'], [round(x, 2) for x in f['box']]) for f in p1])
    f34 = next((f for f in p1 if f['num'] == '7.34'), None); f35 = next((f for f in p1 if f['num'] == '7.35'), None)
    if f34 and f35:
        l, t, rr, b = f34['box']   # disegno 430–545 × (842−760)–(842−560) pt
        ok(0.68 <= l <= 0.73 and rr >= 0.89 and rr <= 0.95 and t <= 0.105 and b >= 0.33 and b <= 0.37,
           'A 7.34: ritaglio sul disegno con le etichette, senza la didascalia a lato (%s)' % [round(x, 3) for x in f34['box']])
        ok(f34['dida'].startswith('FIGURA 7.34 Il ciclo vitale di un organismo diploide'), 'A 7.34: didascalia su più righe (%r)' % f34['dida'])
        l, t, rr, b = f35['box']
        ok(l >= 0.5 and l <= 0.55 and t <= (842 - 492 - 6) / 842 and b <= (842 - 330) / 842 + .005 and b >= (842 - 360) / 842,
           'A 7.35: ritaglio nella colonna destra, etichetta in alto compresa, didascalia sotto esclusa (%s)' % [round(x, 3) for x in f35['box']])
        ok((rr - l) * (b - t) < 0.3, 'A le figure non sono la pagina intera')
    ok(num(p2) == ['3.2'], 'A p. 2 EN: una figura, 3.2 (%s)' % num(p2))
    if p2:
        l, t, rr, b = p2[0]['box']
        ok(l <= 58 / 595 + .005 and rr <= 0.52 and t <= (842 - 690 - 6) / 842 and b >= (842 - 470) / 842,
           'A 3.2: grafico con le etichette degli assi fuori dagli assi («Price» a sinistra), solo nella colonna sinistra (%s)' % [round(x, 3) for x in p2[0]['box']])

    # ---------- B. lezione ----------
    pg.evaluate("() => { Lezione.apri('fr-lib', [1], { titolo: 'Meiosi I', concetti: ['meiosi'] }); }")
    pg.wait_for_function("() => window.__chiamate.length >= 1", timeout=10000)
    try: pg.wait_for_function("() => document.querySelectorAll('.lz .lz-fig img').length >= 2", timeout=15000)
    except Exception: pass
    st = pg.evaluate("""() => { const ps = [...document.querySelectorAll('.lz-testo > *')];
      return { ordine: ps.map(x => x.classList.contains('lz-fig') ? 'F:' + (x.dataset.num || '') : 'P'), fondo: [...document.querySelectorAll('.lz-figure .lz-fig')].map(x => x.dataset.num),
        img: [...document.querySelectorAll('.lz .lz-fig img')].map(i => [i.naturalWidth, i.naturalHeight]), em: [...document.querySelectorAll('.lz-testo em')].map(e => e.textContent),
        aster: /\\*/.test(document.querySelector('.lz-testo').textContent) }; }""")
    ok(st['ordine'][:3] == ['P', 'P', 'F:7.34'], 'B la Figura 7.34 subito dopo il paragrafo che la nomina (%s)' % st['ordine'])
    ok(st['fondo'] == ['7.35'], 'B la 7.35, non citata, in fondo al concetto (%s)' % st['fondo'])
    # forma della miniatura = forma del riquadro trovato in A (non quella della pagina), larga almeno 500 px
    forme = sorted(round((f['box'][2] - f['box'][0]) * 595 / ((f['box'][3] - f['box'][1]) * 842), 2) for f in p1)
    ok(len(st['img']) == 2 and all(w >= 500 for w, h in st['img']) and all(abs(a - round(w / max(h, 1), 2)) <= .02 for a, (w, h) in zip(forme, sorted(st['img'], key=lambda x: x[0] / x[1]))),
       'B miniature ritagliate e nitide, nella forma della figura (%s, attese %s)' % (st['img'], forme))
    ok(st['em'] == ['profase I', 'pachitene'] and not st['aster'], 'B corsivo al posto degli *asterischi* (%s, asterischi: %s)' % (st['em'], st['aster']))

    # ---------- C. tocco: visore sopra la lezione ----------
    pg.evaluate("() => { document.querySelector('.visore-corpo').scrollTop = 120; }")
    y0 = pg.evaluate("() => document.querySelector('.visore-corpo').scrollTop")
    if pg.locator('.lz-testo .lz-fig').count(): pg.locator('.lz-testo .lz-fig').first.click()
    try: pg.wait_for_selector('.fig-zoom img', timeout=5000)
    except Exception: pass
    z = pg.evaluate("""() => ({ zoom: !!document.querySelector('.fig-zoom[role=dialog]'), lz: !!document.querySelector('.lz'), lettore: !!document.querySelector('.pdf-num'),
      dida: document.querySelector('.fig-zoom')?.textContent || '', w: document.querySelector('.fig-zoom img')?.naturalWidth || 0 })""")
    ok(z['zoom'] and z['lz'] and not z['lettore'], 'C il tocco apre la figura sopra la lezione, che resta; nessun lettore del PDF (%s)' % z)
    ok('FIGURA 7.34' in z['dida'] and 'p. 310' in z['dida'] and z['w'] >= 1000, 'C nel visore didascalia, linguetta p. 310 e figura nitida (%s px)' % z['w'])
    sc = lambda: pg.evaluate("() => { const m = getComputedStyle(document.querySelector('.fig-zoom img')).transform; return m === 'none' ? 1 : new DOMMatrix(m).a; }")
    if z['zoom']:
        riga = pg.evaluate(RIGA, '.fig-zoom-barra > *')
        ok(riga['n'] >= 3 and riga['righe'] == 1 and not riga['fuori'], 'C linguetta, «Apri nel libro» e «Chiudi» su una riga a 360 px (%s)' % riga)
        pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running' && a.effect.getTiming().iterations !== Infinity)")
        pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'figure-zoom-intera-360.png'))
        s0 = sc(); pg.get_by_role('button', name='Ingrandisci').click(); s1 = sc()
        pg.get_by_role('button', name='Rimpicciolisci').click(); s2 = sc()
        ok(s1 > s0 * 1.3 and abs(s2 - s0) < .05, 'C +/− ingrandiscono e rimpiccioliscono (%.2f → %.2f → %.2f)' % (s0, s1, s2))
        pg.evaluate("""() => { const el = document.querySelector('.fig-zoom-area'), r = el.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
          const ev = (t, id, x) => el.dispatchEvent(new PointerEvent(t, { pointerId: id, clientX: x, clientY: cy, bubbles: true, pointerType: 'touch', isPrimary: id === 1 }));
          ev('pointerdown', 1, cx - 20); ev('pointerdown', 2, cx + 20); ev('pointermove', 1, cx - 60); ev('pointermove', 2, cx + 60); ev('pointerup', 1, cx - 60); ev('pointerup', 2, cx + 60); }""")
        ok(sc() > 2.2, 'C due dita: la distanza triplicata ingrandisce (%.2f)' % sc())
        pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running' && a.effect.getTiming().iterations !== Infinity)")
        pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'figure-zoom-360.png'))
        pg.get_by_role('button', name='Chiudi la figura').click()
        try: pg.wait_for_selector('.fig-zoom', state='detached', timeout=3000)
        except Exception: pass
        ok(not pg.locator('.fig-zoom').count() and pg.evaluate("() => document.querySelector('.visore-corpo').scrollTop") == y0,
           '«Chiudi» torna alla lezione nello stesso punto (scroll %s → %s)' % (y0, pg.evaluate("() => document.querySelector('.visore-corpo').scrollTop")))
        pg.locator('.lz-figure .lz-fig').first.click(); pg.wait_for_selector('.fig-zoom img', timeout=5000)
        pg.keyboard.press('Escape')
        try: pg.wait_for_selector('.fig-zoom', state='detached', timeout=3000)
        except Exception: pass
        ok(not pg.locator('.fig-zoom').count() and pg.locator('.lz').count() == 1, 'C Esc chiude la figura e lascia la lezione')
        pg.locator('.lz-testo .lz-fig').first.click(); pg.wait_for_selector('.fig-zoom img', timeout=5000)
        pg.get_by_role('button', name='Apri nel libro').click()
        try: pg.wait_for_function("() => document.querySelector('.pdf-num') && document.querySelector('.pdf-num').textContent.startsWith('1 / 2')", timeout=8000); lib_ok = True
        except Exception: lib_ok = False
        ok(lib_ok, 'C «Apri nel libro» apre il libro alla pagina della figura')
        pg.evaluate("() => document.querySelectorAll('.visore').forEach((v, i, a) => { if (i === a.length - 1 && document.querySelector('.pdf-num')) v.via ? v.via() : v.remove(); })")

    # ---------- D. a Claude le figure ritagliate ----------
    c1 = pg.evaluate("window.__chiamate.find(c => c.p.includes('«meiosi»'))")
    ok(c1 and len(c1['img']) == 2 and all(t == 'image/jpeg' for t, s in c1['img']), 'D a Claude le 2 figure ritagliate in JPEG, non la pagina (%s)' % (c1 and c1['img']))
    ok(c1 and 'FIGURA 7.34' in c1['p'] and 'FIGURA 7.35' in c1['p'] and '«Figura 7.34»' in c1['p'], 'D il prompt elenca le figure allegate e chiede di citarle col numero')

    # ---------- E. EN ----------
    pg.evaluate("() => { document.querySelectorAll('.visore').forEach(v => v.remove()); Lezione.apri('fr-lib', [2], { titolo: 'Markets', concetti: ['equilibrium'] }); }")
    try: pg.wait_for_function("() => document.querySelectorAll('.lz-testo .lz-fig img').length >= 1", timeout=15000)
    except Exception: pass
    en = pg.evaluate("() => [...document.querySelectorAll('.lz-testo > *')].map(x => x.classList.contains('lz-fig') ? 'F:' + (x.dataset.num || '') : 'P')")
    ok(en[:2] == ['P', 'F:3.2'], 'E EN: Figure 3.2 dopo il paragrafo che la nomina (%s)' % en)
    ok(pg.evaluate("[...document.querySelectorAll('.visore-corpo')].every(x => x.scrollWidth <= x.clientWidth + 1)"), 'E 360 px: niente scorrimento orizzontale')
    if pg.locator('.lz-testo .lz-fig').count(): pg.locator('.lz-testo .lz-fig').first.scroll_into_view_if_needed()
    pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'figure-lezione-360.png'))
    ok(not perr, 'F nessun errore JS (%s)' % perr[:2])
    br.close()
srv.shutdown()
print('FALLITI: ' + str(len(err)) if err else 'TUTTO OK'); import sys; sys.exit(1 if err else 0)
