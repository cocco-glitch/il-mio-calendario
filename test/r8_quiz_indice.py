"""R-8.3 (SCOUT 8, 20/12): in Crea › Quiz › «Dall'indice del libro» ogni capitolo mostrava solo la pagina d'inizio («p. 4»), mentre
la scheda Indice della Biblioteca e il lettore mostrano l'intervallo («pp. 4–5»). Ora lo stesso testo, da pagineArgomento (una
sola regola): voci in mezzo «pp. da–a», l'ultima fino a fine libro con la mappa, «da p. N» senza. Regola sulla struttura del libro:
un libro IT (biologia, con mappa) e uno EN (law, senza mappa). 360 px, 0 token, build dist."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

LIBRO = """async ([id, nome, mat, ind, ancora]) => { await caricaFontiStudio(); await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  let l = { id, type: 'libro', updatedAt: 0, nome, materia: mat, fonte: 'auto', mappa: null, indice: ind, pdf: [{ nome: id + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: 12 }] };
  if (ancora) l = MappaLibro.conAncore(l, ancora);
  await Stato.salva(l, true); }"""
CASI = [  # libro, materia, indice, ancora della mappa, intervalli attesi
    ('Biologia R83', 'Biologia', [{'capitolo': '1.1 La membrana', 'pagina': 1}, {'capitolo': '1.2 Il nucleo', 'pagina': 4}, {'capitolo': '2.1 Il DNA', 'pagina': 9}],
     {'stampata': 1, 'pdf': 1}, ['pp. 1–3', 'pp. 4–8', 'pp. 9–12']),
    ('Law R83', 'Law', [{'capitolo': 'Unit 1 Contracts', 'pagina': 2}, {'capitolo': 'Unit 2 Torts', 'pagina': 7}], None, ['pp. 2–6', 'da p. 7']),
]

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800})
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    for i, (nome, mat, ind, anc, attese) in enumerate(CASI):
        pg.evaluate(LIBRO, ['r83-%d' % i, nome, mat, ind, anc])
        pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove())")
        pg.evaluate("async (m) => { await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); QuizPiano.perArgomento(''); }")
        pg.locator('.qp .voce-lista', has_text='Dall’indice del libro').click()
        pg.wait_for_selector('.qp-indice .voce-lista')
        ok(pg.locator('.qp select').count() == 1, '%s: selettore del libro presente' % nome)
        pg.locator('.qp select').first.select_option('r83-%d' % i)
        pg.wait_for_function("t => (document.querySelector('.qp-indice .voce-lista') || {}).innerText.includes(t)", arg=ind[0]['capitolo'])
        r = pg.evaluate("() => [...document.querySelectorAll('.qp-indice .voce-lista')].map(e => e.innerText.split('\\n').slice(1).join(' ').trim())")
        ok(r == attese, '%s: intervalli come nella scheda Indice (%s, attesi %s)' % (nome, r, attese))
    ok(pg.evaluate("() => document.scrollingElement.scrollWidth <= 360"), '360 px: niente scorrimento orizzontale')
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'r83_quiz_indice.png'))
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
