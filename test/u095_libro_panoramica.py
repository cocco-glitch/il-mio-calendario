"""U-095 (09/12): nella panoramica del libro si vedevano l'id del libro e le impronte dei file; in «Usato da» piani, quiz e
appunti erano testo non cliccabile e il piano compariva con l'id («pk-…») perché il titolo sta in `contenuto.titolo`.
Ora id e impronte stanno in «Dettagli tecnici», ogni elemento si apre e il piano ha il suo titolo."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa, ai_libri

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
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
      await Stato.salva({ id: 'lib-u095', type: 'libro', updatedAt: 0, nome: 'Microeconomia di prova', materia: 'ECO', cartella: 'Economia',
        pdf: [{ nome: 'micro.pdf', id: 'locale-u095', versione: 'abcdef1234567890', pagine: 200 }] });
      await Stato.salva({ id: 'pk-ai-u095', type: 'pacchetto', updatedAt: 0, contenuto: { formato: 'pacchetto-studio', versione: 1, tipo: 'piano', id: 'ai-u095', titolo: 'Piano di microeconomia',
        aggiornato: '2026-12-09', origine: 'ai_neuro', giorniTeoria: 1, vincoliAI: { sorgentiDriveIds: ['locale-u095'] }, giorni: [] } });
      await Stato.salva({ id: 'qc-u095', type: 'qcreato', updatedAt: 0, titolo: 'Quiz elasticità', argomento: 'Elasticità', materia: 'Economia', cosa: 'misto', creato: '2026-12-09',
        fonti: [{ id: 'locale-u095', nome: 'micro.pdf' }], scartate: 0, modelli: [], domande: [{ id: 'e1', q: 'Elasticità unitaria?', t: 'mcq', o: ['Sì', 'No'], a: 0 }] });
      if (typeof BibliotecaPagina !== 'undefined') BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }""")
    ai_libri(pg, 'Microeconomia di prova'); pg.locator('.bib-riga', has_text='Microeconomia di prova').locator('.bib-apri').click(); pg.wait_for_selector('.bib-dettaglio')
    pan = pg.locator('.bib-dettaglio').inner_text()
    ok('lib-u095' not in pan and 'abcdef12' not in pan, 'Panoramica: id del libro e impronte non in vista')
    det = pg.locator('.bib-dettaglio details', has_text='Dettagli tecnici')
    ok(det.count() == 1, 'id e impronte in «Dettagli tecnici»')
    if det.count():
        det.locator('summary').click()
        t = det.inner_text()
        ok('lib-u095' in t and 'abcdef12' in t, 'aperto il dettaglio si leggono id e impronta')
    pg.get_by_role('tab', name='Usato da').click()
    pg.wait_for_selector('.bib-dettaglio h3')
    el = pg.locator('.bib-dettaglio button.voce-lista')
    testi = el.all_inner_texts()
    ok(any('Piano · Piano di microeconomia' in x for x in testi), 'il piano compare con il suo titolo, non con l\'id (%s)' % testi)
    ok(any('Quiz · Quiz elasticità' in x for x in testi), 'il quiz compare ed è un pulsante (%s)' % testi)
    pg.locator('.bib-dettaglio button.voce-lista', has_text='Quiz elasticità').click()
    ok(attesa(lambda: pg.wait_for_function("() => [...document.querySelectorAll('dialog.visore[open] .visore-titolo, .qz-occhiello')].some(x => /elasticità/i.test(x.textContent))", timeout=8000)), 'toccare il quiz lo apre')
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove()); vai('biblioteca'); }")
    pg.wait_for_selector('.bib-dettaglio button.voce-lista')
    pg.locator('.bib-dettaglio button.voce-lista', has_text='Piano di microeconomia').click()
    ok(attesa(lambda: pg.wait_for_function("() => UI.scheda === 'studio' && UI.studioVista === 'piano' && UI.studioPiano === 'ai-u095'", timeout=8000)), 'toccare il piano apre Studio › Piano su quel piano')
    ok(pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), '360 px: niente scorrimento orizzontale')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
