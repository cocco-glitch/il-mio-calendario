"""U-177 (09/12): plurali sbagliati («1 carte», «1 sezioni», «1 impegni»). Ora `plurale(n, uno, tanti)` in 01-util e nei punti
segnalati (Appunti, coda di Oggi, menu del tasto Studio, Mese, ripasso su misura). Qui: l'elenco degli Appunti con 1 e 2 carte,
l'etichetta di un giorno del Mese con 1 impegno, e la funzione."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.clock.install(time='2026-12-09T10:00:00')
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => typeof vai === 'function'")
    ok(pg.evaluate("[plurale(1, 'carta', 'carte'), plurale(0, 'carta', 'carte'), plurale(2, 'sezione', 'sezioni')]") == ['1 carta', '0 carte', '2 sezioni'], 'plurale(): 1 carta, 0 carte, 2 sezioni')
    pg.evaluate("""() => {
      Stato.salva({ id: 'ap-u177a', type: 'appunto', updatedAt: Date.now(), titolo: 'Uno U177', testo: 'Osmosi :: passaggio di acqua' }, true);
      Stato.salva({ id: 'ap-u177b', type: 'appunto', updatedAt: Date.now(), titolo: 'Due U177', testo: 'Osmosi :: acqua\\nDiffusione :: soluto' }, true);
      Stato.salva({ id: 'ev-u177', type: 'evento', updatedAt: 0, titolo: 'Solo U177', inizio: '2026-12-17T10:00', fine: '2026-12-17T11:00', tuttoIlGiorno: false, categoriaId: Stato.tutti('categoria')[0]?.id }, true);
      vai('appunti'); }""")
    sotto = lambda t: pg.locator('.nota-tessera, .voce-lista', has_text=t).first.locator('.nota-sotto, .voce-sotto').inner_text()
    pg.locator('.nota-tessera, .voce-lista', has_text='Uno U177').first.wait_for()
    a, d = sotto('Uno U177'), sotto('Due U177')
    ok('1 carta' in a and '1 carte' not in a, 'Appunti: «1 carta» (%s)' % a)
    ok('2 carte' in d, 'Appunti: «2 carte» (%s)' % d)
    pg.evaluate("() => vai('cal', 'mese', daYmd('2026-12-17'))")
    pg.wait_for_selector('.mese')
    eti = pg.evaluate("() => [...document.querySelectorAll('[aria-label]')].map(x => x.getAttribute('aria-label')).filter(t => /impegn/.test(t) && /17/.test(t))")
    ok(any('1 impegno' in t for t in eti) and not any('1 impegni' in t for t in eti), 'Mese: «1 impegno» nell\'etichetta del giorno (%s)' % eti[:2])
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-177: %d controlli falliti' % len(err) if err else 'TUTTO OK U-177')
raise SystemExit(1 if err else 0)
