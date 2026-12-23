"""U-189 (09/12): un libro salvato dal Centro con i soli nomi dei PDF (senza id) risultava «1 file su Drive» nella
panoramica della Biblioteca. Ora un PDF senza id conta come «non salvato»; la misura delle pagine del Centro non salva più
il libro prima di «Avanti» (controllo statico qui sotto, la misura vera richiede Drive)."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, ai_libri

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

src = open(os.path.join(QUI, '..', 'src', 'su-richiesta', '07-strumentiquiz.ts'), encoding='utf-8').read()
clic = src[src.index("b.addEventListener('click', async () => {"):src.index("const bp = h('button.chip'")]
ok('recordDi(' not in clic and 'Stato.salva' not in clic, '«📏 Misura pagine» non salva il libro (lo salva «Avanti» del Centro)')

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT')
    pg = ctx.new_page(); errors = []; pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("""async () => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
      Stato.salva({ id: 'mat-ECO', type: 'materia', updatedAt: 0, codice: 'ECO', nome: 'Economia' });
      await Stato.salva({ id: 'lib-u189', type: 'libro', updatedAt: 0, nome: 'Macroeconomia', materia: 'ECO', pdf: [{ nome: 'macro.pdf' }], fonte: 'auto', mappa: null });
      await Stato.salva({ id: 'lib-u189b', type: 'libro', updatedAt: 0, nome: 'Chimica organica', materia: 'ECO', pdf: [{ nome: 'org.pdf', id: 'drv-org' }, { nome: 'org2.pdf' }], fonte: 'auto', mappa: null });
      if (typeof BibliotecaPagina !== 'undefined') BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }""")
    ai_libri(pg, 'Macroeconomia'); pg.locator('.bib-riga', has_text='Macroeconomia').locator('.bib-apri').click(); pg.wait_for_selector('.bib-dettaglio')
    d = pg.locator('.bib-scheda', has_text='Disponibilità').inner_text()
    ok('Solo metadati' in d and '0 file su Drive' in d and '1 file non salvato' in d, 'PDF senza id: «0 file su Drive · 1 file non salvato» (%s)' % d.replace('\n', ' | '))
    pg.locator('.bib-indietro').first.click(); pg.wait_for_selector('.bib-centro')
    ai_libri(pg, 'Chimica organica'); pg.locator('.bib-riga', has_text='Chimica organica').locator('.bib-apri').click(); pg.wait_for_selector('.bib-dettaglio')
    d = pg.locator('.bib-scheda', has_text='Disponibilità').inner_text()
    ok('1 file su Drive' in d and '1 file non salvato' in d, 'misto: 1 su Drive e 1 non salvato (%s)' % d.replace('\n', ' | '))
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
