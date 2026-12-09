"""U-156 (09/12): nel foglio Quiz, «Automatica» senza pagine note apre l'indice cercando l'argomento; se nessun capitolo ne
parla mostrava l'indice intero senza dirlo. Ora lo dice; scrivendo una ricerca la nota sparisce. Con un argomento trovato il
filtro resta quello di prima (invariato)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

IND = [{'capitolo': '1.1 La membrana plasmatica', 'pagina': 2}, {'capitolo': '1.2 Il nucleo', 'pagina': 4}, {'capitolo': '2.1 Replicazione del DNA', 'pagina': 6}]
LIBRO = """(ind) => Stato.salva({ id: 'lb-u156', type: 'libro', updatedAt: 0, nome: 'Biologia U156', materia: 'Biologia', fonte: 'auto', mappa: null,
  indice: ind, pdf: [{ nome: 'bio.pdf', id: 'locale-u156', versione: 'v1', pagine: 13 }] }, true)"""

def apri(pg, arg):
    pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove())")
    pg.evaluate("async (a) => { await caricaFontiStudio(); await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); QuizPiano.perArgomento(a); }", arg)   # come CreaQuiz.perArgomento (qp)
    pg.locator('.qp .voce-lista', has_text='Automatica').click()
    pg.wait_for_selector('.qp-indice')

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800})
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate(LIBRO, IND)
    apri(pg, 'Fotosintesi clorofilliana')
    t = pg.locator('.qp').inner_text()
    ok('Nessun capitolo di questo libro parla di «Fotosintesi clorofilliana»' in t, 'argomento assente: lo dice (%s)' % t.replace('\n', ' ')[:200])
    ok(pg.locator('.qp-indice .voce-lista').count() == 3, 'e mostra l’indice completo da cui scegliere')
    pg.get_by_label('Cerca nell’indice del libro').fill('nucleo')
    ok('Nessun capitolo di questo libro' not in pg.locator('.qp').inner_text() and pg.locator('.qp-indice .voce-lista').count() == 1, 'scrivendo una ricerca la nota sparisce e il filtro vale')
    apri(pg, 'Replicazione del DNA')
    ok('Nessun capitolo' not in pg.locator('.qp').inner_text() and pg.get_by_label('Cerca nell’indice del libro').input_value() == 'Replicazione del DNA'
       and pg.locator('.qp-indice .voce-lista').count() == 1, 'argomento trovato: filtro sul capitolo, nessuna nota (invariato)')
    b.close()

print('U-156: %d controlli falliti' % len(err) if err else 'TUTTO OK U-156')
raise SystemExit(1 if err else 0)
