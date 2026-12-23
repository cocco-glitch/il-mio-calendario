"""U-050 (09/12), passo S: un PDF scelto dal dispositivo («locale-…») viaggia col record del libro su tutti i
dispositivi, ma i byte restano solo dove è stato caricato. Sugli altri la Biblioteca diceva «Su questo dispositivo».
Ora l'etichetta viene da PdfCache.presente: «Su un altro dispositivo» dove il file non c'è, e il filtro
«Su questo dispositivo» conta solo i libri con il file qui."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, ai_libri

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT')
    pg = ctx.new_page(); errors = []; pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("""async () => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
      Stato.salva({ id: 'mat-ECO', type: 'materia', updatedAt: 0, codice: 'ECO', nome: 'Economia' });
      // arrivato da un altro dispositivo con la sincronizzazione: id locale, byte assenti qui
      await Stato.salva({ id: 'lib-u050', type: 'libro', updatedAt: 0, nome: 'Microeconomia', materia: 'ECO', pdf: [{ nome: 'micro.pdf', id: 'locale-abc123', versione: 'abc123', pagine: 40 }], fonte: 'auto', mappa: null });
      if (typeof BibliotecaPagina !== 'undefined') BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }""")
    ai_libri(pg, 'Microeconomia')
    try: pg.wait_for_function("() => [...document.querySelectorAll('.bib-riga')].some(r => r.textContent.includes('Microeconomia') && /Su un altro dispositivo/.test(r.textContent))", timeout=5000); riga = True
    except Exception: riga = False
    ok(riga, 'elenco: il libro col PDF caricato altrove dice «Su un altro dispositivo» (%s)' % pg.locator('.bib-riga', has_text='Microeconomia').inner_text().replace('\n', ' | '))
    ai_libri(pg, 'Microeconomia'); pg.locator('.bib-riga', has_text='Microeconomia').locator('.bib-apri').click(); pg.wait_for_selector('.bib-dettaglio')
    d = pg.locator('.bib-scheda', has_text='Disponibilità').inner_text()
    ok('Su questo dispositivo' not in d and 'altro dispositivo' in d, 'panoramica: niente «Su questo dispositivo» (%s)' % d.replace('\n', ' | '))
    v = pg.locator('.bib-scheda', has_text='Versione').inner_text()
    ok('altro dispositivo' in v and 'Drive' not in v, 'scheda Versione: «Su un altro dispositivo», non «Drive» (%s)' % v.replace('\n', ' | '))
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
