"""U-204 (09/12): arrivata una versione nuova di un PDF (stesso nome di file), indice e mappa delle pagine della versione
vecchia restavano e piano, QuizPiano e lettore li usavano in silenzio. Ora il libro lo dice nella panoramica, nell'indice e
nel foglio Quiz («Dall'indice del libro») finché l'indice non viene letto di nuovo. Libri di due materie (fisica, storia)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, ai_libri

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
AVV = 'versione nuova di un PDF'

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT')
    pg = ctx.new_page(); errors = []; pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    # Fisica: indice letto ieri, poi la nuova versione di «fisica.pdf» arriva con Biblioteca.unisci (come «Aggiungi» con lo stesso nome)
    st = pg.evaluate("""async () => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
      Stato.salva({ id: 'mat-FIS', type: 'materia', updatedAt: 0, codice: 'FIS', nome: 'Fisica' });
      Stato.salva({ id: 'mat-STO', type: 'materia', updatedAt: 0, codice: 'STO', nome: 'Storia' });
      const ieri = Date.now() - 864e5, indice = [{ capitolo: '1 Cinematica', pagina: 1 }, { capitolo: '2 Dinamica', pagina: 30 }];
      const fis = { id: 'lib-fis', type: 'libro', updatedAt: 0, nome: 'Fisica generale', materia: 'FIS', pdf: [{ nome: 'fisica.pdf', id: 'locale-fis1', versione: 'v1' }], fonte: 'auto', mappa: null, indice, indiceIl: ieri };
      const sto = { id: 'lib-sto', type: 'libro', updatedAt: 0, nome: 'Storia moderna', materia: 'STO', pdf: [{ nome: 'storia.pdf', id: 'locale-sto1', versione: 'w1' }], fonte: 'auto', mappa: null, indice: [{ capitolo: '1 Riforma', pagina: 1 }, { capitolo: '2 Assolutismo', pagina: 40 }], indiceIl: ieri };
      await Stato.salva(sto);
      await Stato.salva(Biblioteca.unisci(fis, 'lib-fis', 'FIS', 'Fisica generale', '', { nome: 'fisica.pdf', id: 'locale-fis2', versione: 'v2' }, Date.now()));
      const l = Stato.prendi('lib-fis'); return [l.pdf.length, l.pdf[0].id, (l.indice || []).length, indiceVecchio(l), indiceVecchio(Stato.prendi('lib-sto'))]; }""")
    ok(st == [1, 'locale-fis2', 2, True, False], 'nuova versione: indice di prima conservato e segnato da ricontrollare; l\'altro libro no (%s)' % st)
    pg.evaluate("() => { if (typeof BibliotecaPagina !== 'undefined') BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }")
    ai_libri(pg, 'Fisica generale'); pg.locator('.bib-riga', has_text='Fisica generale').locator('.bib-apri').click(); pg.wait_for_selector('.bib-dettaglio')
    ok(AVV in pg.locator('.bib-dettaglio').inner_text(), 'Biblioteca › Panoramica: «Da ricontrollare»')
    pg.get_by_role('button', name='Vai all’indice').click()
    pg.wait_for_selector('.bib-indice')
    ok(AVV in pg.locator('.bib-dettaglio').inner_text(), 'Biblioteca › Indice: avviso sopra l\'indice')
    pg.locator('.bib-indietro').first.click(); pg.wait_for_selector('.bib-centro')
    ai_libri(pg, 'Storia moderna'); pg.locator('.bib-riga', has_text='Storia moderna').locator('.bib-apri').click(); pg.wait_for_selector('.bib-dettaglio')
    ok(AVV not in pg.locator('.bib-dettaglio').inner_text(), 'libro senza versioni nuove: nessun avviso')
    # Foglio Quiz › Dall'indice del libro
    pg.evaluate("""async () => { document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove()); await caricaStrumentiQuiz();
      await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); QuizPiano.perArgomento('Dinamica', 'Fisica'); }""")
    pg.locator('.qp .voce-lista', has_text='Dall’indice del libro').click()
    pg.wait_for_selector('.qp-indice'); pg.locator('.qp select').first.select_option('lib-fis')
    t = pg.locator('.qp-indice').inner_text()
    ok(AVV in t and '2 Dinamica' in t, 'Quiz › Dall’indice: avviso e capitoli ancora scelti (%s)' % t[:90].replace('\n', ' | '))
    # indice letto di nuovo dopo la versione → l'avviso sparisce
    r = pg.evaluate("() => { const l = Stato.prendi('lib-fis'); Stato.salva({ ...l, indiceIl: Date.now() + 1000 }); return indiceVecchio(Stato.prendi('lib-fis')); }")
    ok(r is False, 'indice letto dopo la nuova versione: niente più avviso')
    ok(pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), '360 px: niente scorrimento orizzontale')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
