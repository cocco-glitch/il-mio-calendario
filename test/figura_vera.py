"""16/12/2026 (scelta dell'utente dopo la revisione di ddcf6ff): in Claude la lezione e Wind mandano l'immagine di una pagina senza
didascalia solo se ha una figura vera, non per una linea o un riquadro (presenti in quasi ogni pagina di manuale: ~1.600 token a
immagine sprecati). Regola sulla struttura del PDF, per ogni libro e materia: immagine incorporata, oppure disegno vettoriale con
molti tracciati. Pagine di biologia (IT) ed economics (EN); pdf-lib e pdf.js veri, nessun servizio esterno.
- A testo + filetto e riquadro → nessuna immagine
- B testo + grafico vettoriale (assi, 30 barre) → immagine
- C testo + foto (PNG incorporato) → immagine
- D senza il filtro (soloFigure falso) → sempre immagine"""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, base = servi(os.path.join(QUI, '..', 'dist'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CREA = """async () => {
  await new Promise((ok, ko) => { const s = document.createElement('script'); s.src = 'lib/pdf-lib-1.17.1/pdf-lib.min.js'; s.onload = ok; s.onerror = ko; document.head.appendChild(s); });
  const L = PDFLib, d = await L.PDFDocument.create(), font = await d.embedFont(L.StandardFonts.Helvetica);
  const testo = (pg, t) => { for (let i = 0; i < 12; i++) pg.drawText(t + ' ' + i, { x: 30, y: 360 - i * 14, size: 9, font }); };
  let pg = d.addPage([300, 400]); testo(pg, 'La mitosi produce due cellule figlie');
  pg.drawLine({ start: { x: 30, y: 380 }, end: { x: 270, y: 380 }, thickness: 1 }); pg.drawRectangle({ x: 25, y: 180, width: 250, height: 200, borderWidth: 1, borderColor: L.rgb(0, 0, 0) });
  pg = d.addPage([300, 400]); testo(pg, 'Marginal cost rises with output');
  pg.drawLine({ start: { x: 30, y: 20 }, end: { x: 270, y: 20 } }); pg.drawLine({ start: { x: 30, y: 20 }, end: { x: 30, y: 160 } });
  for (let i = 0; i < 30; i++) pg.drawRectangle({ x: 34 + i * 8, y: 20, width: 6, height: 10 + (i * 37) % 130, color: L.rgb(0.2, 0.4, 0.8) });
  pg = d.addPage([300, 400]); testo(pg, 'Il DNA si duplica nella fase S');
  const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'); x.fillStyle = '#c33'; x.fillRect(0, 0, 64, 64); x.fillStyle = '#3c3'; x.fillRect(16, 16, 32, 32);
  const png = await d.embedPng(await (await fetch(c.toDataURL('image/png'))).arrayBuffer()); pg.drawImage(png, { x: 60, y: 20, width: 150, height: 150 });
  const by = await d.save();
  await caricaChunk('mano-editor.js', () => typeof immagineLettore !== 'undefined');
  const doc = await TestoPdf.apri(by), r = [];
  for (const [n, solo] of [[1, true], [2, true], [3, true], [1, false]]) r.push(!!(await immagineLettore(doc, n, solo)));
  return r;
}"""

with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={'width': 360, 'height': 780}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_function("() => typeof caricaChunk === 'function' && typeof TestoPdf !== 'undefined'")
    r = pg.evaluate(CREA)
    ok(r[0] is False, 'A testo con filetto e riquadro: nessuna immagine')
    ok(r[1] is True, 'B grafico vettoriale (30 barre): immagine')
    ok(r[2] is True, 'C foto incorporata: immagine')
    ok(r[3] is True, 'D senza filtro: sempre immagine')
    ok(not errs, 'nessun errore JS (%s)' % errs[:2])
    br.close()
srv.shutdown()
print('FALLITI: ' + str(len(err)) if err else 'TUTTO OK'); import sys; sys.exit(1 if err else 0)
