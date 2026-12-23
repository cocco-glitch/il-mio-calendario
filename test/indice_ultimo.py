"""SCOUT 6 e 7 (20/12): nella scheda Indice della Biblioteca l'ultimo argomento mostrava «p. 7», mentre quiz e piano lo leggono
fino a fine libro (7–8). IndiceArgomenti.fine non conosceva la fine del libro e ripeteva la pagina della voce.
Regola sulla struttura del libro, uguale per ogni lingua e materia: la fine dell'ultimo argomento è la pagina stampata dell'ultima
pagina del PDF, presa dalla mappa delle pagine. Senza mappa la fine non si conosce, quindi si scrive «da p. N».
Misura a 360×780 sulla build artefatto (primo accesso dello studente), con un PDF di 8 pagine:
- IT con mappa → «pp. 7–8»;
- EN con 2 pagine di copertina → «pp. 5–6»;
- IT senza mappa → «da p. 7»;
- un libro diviso in 2 file → fine dal secondo file;
- le voci in mezzo non cambiano;
- il lettore usa lo stesso testo."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, pdf_testo, ai_libri

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.abspath(os.path.join(QUI, '..'))
DIST = os.environ.get('IMC_TEST_DIST_ARTEFATTO', os.path.join(RAD, 'dist-artefatto'))
if not os.environ.get('IMC_TEST_DIST_ARTEFATTO'):
    assert os.system('cd "%s" && node build-artefatto.mjs >/dev/null' % RAD) == 0, 'build artefatto fallita'
srv, _ = servi(os.path.abspath(DIST))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
PDF = bytes(pdf_testo([['Pagina %d del libro di prova.' % i] for i in range(1, 9)]))
LIBRO = """async ([id, nome, a, indice, pdf, mappa]) => {
  document.querySelectorAll('.visore, .foglio-sfondo, .aiuto, dialog').forEach(x => x.remove());
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); await caricaFontiStudio();
  for (const f of pdf) await PdfCache.conserva(f.id, new Uint8Array(a), 'v1');
  let l = { id, type: 'libro', updatedAt: Date.now(), nome, materia: '', fonte: 'auto', mappa: null, indice, indicePdf: pdf[0].id,
    pdf: pdf.map(f => ({ versione: 'v1', ...f })) };
  if (mappa) l = MappaLibro.conAncore(l, mappa);
  await Stato.salva(l, true); if (typeof BibliotecaPagina !== 'undefined') BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }"""
uno = lambda id: [{'nome': id + '.pdf', 'id': 'locale-' + id, 'pagine': 8}]
CASI = [  # nome, id, titolo libro, indice, file, ancora della mappa, attese (penultima, ultima)
    ('IT con mappa', 'iu1', 'Biologia IU', [{'capitolo': 'Capitolo 1 Le cellule', 'pagina': 1}, {'capitolo': 'Capitolo 2 Il DNA', 'pagina': 4},
                                           {'capitolo': 'Capitolo 3 Le proteine', 'pagina': 7}], uno('iu1'), {'stampata': 1, 'pdf': 1}, ('pp. 4–6', 'pp. 7–8')),
    ('EN con copertina', 'iu2', 'Physics IU', [{'capitolo': 'Chapter 1 Forces', 'pagina': 1}, {'capitolo': 'Chapter 2 Energy', 'pagina': 5}],
     uno('iu2'), {'stampata': 1, 'pdf': 3}, ('pp. 1–4', 'pp. 5–6')),
    ('IT senza mappa', 'iu3', 'Storia IU', [{'capitolo': 'Capitolo 1 Roma', 'pagina': 1}, {'capitolo': 'Capitolo 2 Bisanzio', 'pagina': 7}],
     uno('iu3'), None, ('pp. 1–6', 'da p. 7')),
    ('EN in due file', 'iu4', 'Law IU', [{'capitolo': 'Unit 1 Contracts', 'pagina': 2}, {'capitolo': 'Unit 2 Torts', 'pagina': 10}],
     [{'nome': 'Law parte 1.pdf', 'id': 'locale-iu4a', 'pagine': 8}, {'nome': 'Law parte 2.pdf', 'id': 'locale-iu4b', 'pagine': 8, 'segmentoDa': 9}],
     {'stampata': 1, 'pdf': 1}, ('pp. 2–9', 'pp. 10–16')),
]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def apri_indice(pg, titolo):
    pg.evaluate("() => { if (typeof BibliotecaPagina !== 'undefined') BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }")
    ai_libri(pg, titolo); pg.locator('.bib-apri', has_text=titolo).first.click(); pg.wait_for_selector('.bib-dettaglio')
    pg.locator('.bib-dettaglio .segmenti button', has_text='Indice').click(); pg.wait_for_selector('.bib-indice li')
    return pg.evaluate("() => [...document.querySelectorAll('.bib-indice li .bib-arg .tenue')].map(e => e.textContent.trim())")

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': 360, 'height': 780}, is_mobile=True, has_touch=True).new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.add_init_script("window.claude = { use: async () => null };")
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate("() => { window.__aiutiAuto = false; }")
    ok(pg.evaluate("() => typeof IN_ARTEFATTO !== 'undefined' && IN_ARTEFATTO"), 'build artefatto')
    for nome, id, tit, ind, pdf, mappa, (pen, ult) in CASI:
        pg.evaluate(LIBRO, [id, tit, list(PDF), ind, pdf, mappa])
        r = apri_indice(pg, tit)
        ok(r[-1] == ult, '%s: ultimo argomento «%s» (atteso «%s»)' % (nome, r[-1], ult))
        ok(r[-2] == pen, '%s: penultimo invariato «%s» (atteso «%s»)' % (nome, r[-2], pen))
    ok(pg.evaluate("() => document.scrollingElement.scrollWidth <= 360"), '360 px: niente scorrimento orizzontale')
    # il lettore: stessa regola nell'indice di lato
    apri_indice(pg, 'Biologia IU')
    pg.locator('.bib-arg', has_text='Le proteine').click()
    pg.wait_for_function("() => /^7 \\/ 8/.test((document.querySelector('.pdf-num') || {}).textContent || '')", timeout=30000)
    pg.locator('button[aria-label="Azioni del lettore"]').click()
    pg.locator('.tendina-menu button', has_text='Indice').click()
    pg.wait_for_selector('.lettore-voci li')
    lt = pg.evaluate("() => [...document.querySelectorAll('.lettore-voci li .tenue')].map(e => e.textContent.trim())")
    ok(lt == ['pp. 1–3', 'pp. 4–6', 'pp. 7–8'], 'lettore: stessi intervalli della scheda (%s)' % lt)
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
