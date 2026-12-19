"""U-035 (09/12), passo S: aggiungendo un PDF dalla Biblioteca (o aprendo il Centro su uno step nuovo) il selettore
preselezionava in silenzio la prima materia («Chimica»): un libro di fisica finiva sotto Chimica senza che lo studente
se ne accorgesse. Ora si parte da «Scegli la materia…» e «Dal dispositivo» chiede prima la materia."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT')
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => [['CHIM', 'Chimica generale'], ['FIS', 'Fisica'], ['ECO', 'Economia politica']].forEach(([codice, nome]) => Stato.salva({ id: 'mat-' + codice, type: 'materia', updatedAt: 0, codice, nome }))")
    pg.wait_for_function("() => (Stato.tutti('materia').filter(m => !m.deleted).length >= 3)")
    # Biblioteca › ＋ Aggiungi
    pg.evaluate("vai('biblioteca')")
    pg.get_by_role('button', name='＋ Aggiungi', exact=True).click()
    sel = pg.locator('.campo-materia select').first; sel.wait_for()
    ok(sel.input_value() == '', 'Biblioteca › Aggiungi: nessuna materia scelta in partenza (valore «%s»)' % sel.input_value())
    ok(sel.locator('option').first.inner_text() == 'Scegli la materia…', 'prima opzione «Scegli la materia…»')
    scelte = []
    pg.on('filechooser', lambda fc: scelte.append(fc))
    pg.get_by_role('button', name=re.compile('Dal dispositivo')).first.click()
    pg.wait_for_function("() => ([...document.querySelectorAll('[aria-live=polite]')].some(x => x.textContent.includes('prima la materia')))", timeout=4000)
    ok(not scelte, 'senza materia «Dal dispositivo» non apre la scelta del file e chiede la materia')
    cod = 'FIS'
    sel.select_option(cod)
    def apre_scelta():
        with pg.expect_file_chooser(timeout=4000):
            pg.get_by_role('button', name=re.compile('Dal dispositivo')).first.click()
    ok(attesa(apre_scelta), 'scelta la materia (%s), «Dal dispositivo» apre la scelta del file' % cod)
    ok(pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), '360 px: niente scorrimento orizzontale')
    # Centro su uno step nuovo: stessa regola; «Avanti» senza materia chiede di sceglierla
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove()); conStrumentiQuiz(() => CentroUI.apri()); }")
    cs = pg.locator('select[aria-label="Materia"]').first; cs.wait_for()
    ok(cs.input_value() == '', 'Centro, step nuovo: nessuna materia scelta in partenza (valore «%s»)' % cs.input_value())
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
