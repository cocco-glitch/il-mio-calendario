"""U-151 (09/12): «Quiz creati in app» scriveva «ultima: 1/1» (era il conto di UNA sola domanda: StatQ è per domanda),
«fonti:» vuoto per i quiz senza fonti e «Invalid Date» senza data. Ora: «ultime risposte: X giuste su Y» (ultimo esito di
ogni domanda risposta), «fonti:» solo se ce ne sono, la data solo se valida."""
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
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => typeof vai === 'function'")
    pg.evaluate("""async () => {
      const D = n => Array.from({ length: n }, (_, i) => ({ id: 'd' + i, q: 'Domanda ' + i, t: 'mcq', o: ['a', 'b'], a: 0 }));
      Stato.salva({ id: 'qc-u151a', type: 'qcreato', updatedAt: 0, titolo: 'Senza fonti U151', argomento: 'x', materia: 'Chimica', cosa: 'misto', creato: '',
        fonti: [], scartate: 0, modelli: [], domande: D(3) }, true);
      Stato.salva({ id: 'qc-u151b', type: 'qcreato', updatedAt: 0, titolo: 'Con fonti U151', argomento: 'x', materia: 'Chimica', cosa: 'misto', creato: '2026-12-01T10:00:00Z',
        fonti: [{ nome: 'Libro di chimica', pagine: '10,11' }], scartate: 0, modelli: [], domande: D(2) }, true);
      const sq = (id, ok) => Stato.salva({ id: 'sq-u151-' + id, type: 'statq', updatedAt: 0, sk: 'qc-u151a', n: 1, ok: ok ? 1 : 0, ultima: '2026-12-08', esito: ok }, true);
      sq('d0', true); sq('d1', false);
      await caricaStrumentiQuiz(); CreaQuiz.elenco(); }""")
    riga = lambda t: pg.locator('dialog.visore[open] .voce-lista', has_text=t).locator('.voce-sotto').inner_text()
    pg.locator('dialog.visore[open] .voce-lista', has_text='Senza fonti U151').wait_for()
    a, bb = riga('Senza fonti U151'), riga('Con fonti U151')
    print('   ', a, '|', bb)
    ok('ultime risposte: 1 giusta su 2' in a, 'conto su tutte le domande risposte: «1 giusta su 2» (%s)' % a)
    ok('ultima:' not in a and '1/1' not in a, 'niente più «ultima: 1/1»')
    ok('fonti:' not in a, 'senza fonti: niente «fonti:» vuoto')
    ok('Invalid' not in a, 'senza data: niente «Invalid Date»')
    ok('fonti: Libro di chimica p. 10,11' in bb and '1/12/2026' in bb, 'con fonti e data: si vedono (%s)' % bb)
    ok('ultime risposte' not in bb, 'quiz mai fatto: nessun conto')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-151: %d controlli falliti' % len(err) if err else 'TUTTO OK U-151')
raise SystemExit(1 if err else 0)
