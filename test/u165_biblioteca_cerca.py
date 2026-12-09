"""U-165 (09/12): la ricerca della Biblioteca guardava solo titolo, materia, cartella e file: un argomento che sta solo
nell'indice di un libro dava «Nessun materiale trovato». Ora cerca anche nei capitoli e la riga del libro dice dove
(«in «capitolo», p. N»). Una ricerca che sta già nel titolo non aggiunge la nota (invariato)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

IND = [{'capitolo': '1.1 La membrana plasmatica', 'pagina': 2}, {'capitolo': '3.4 Il ciclo di Krebs', 'pagina': 41}]
LIBRI = """(ind) => Promise.all([
  Stato.salva({ id: 'lb-u165', type: 'libro', updatedAt: 0, nome: 'Biochimica U165', materia: 'Biochimica', fonte: 'auto', mappa: null,
    indice: ind, pdf: [{ nome: 'bioc.pdf', id: 'locale-u165', versione: 'v1', pagine: 60 }] }, true),
  Stato.salva({ id: 'lb-u165b', type: 'libro', updatedAt: 0, nome: 'Anatomia U165', materia: 'Anatomia', fonte: 'auto', mappa: null,
    indice: [{ capitolo: 'Il cuore', pagina: 5 }], pdf: [{ nome: 'ana.pdf', id: 'locale-u165b', versione: 'v1', pagine: 20 }] }, true)])"""

def cerca(pg, t):
    pg.get_by_label('Cerca nella Biblioteca').fill(t)
    pg.wait_for_function("(t) => document.querySelector('.bib-cerca').value === t && !!document.querySelector('.bib-centro')", arg=t)
    return pg.locator('.bib-centro').inner_text()

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800})
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate(LIBRI, IND)
    pg.evaluate("() => vai('biblioteca')"); pg.wait_for_selector('.bib-cerca')
    t = cerca(pg, 'krebs')
    ok('Biochimica U165' in t and 'Anatomia U165' not in t, 'un argomento solo nell’indice trova il suo libro e non gli altri (%s)' % t.replace('\n', ' ')[:160])
    ok('in «3.4 Il ciclo di Krebs», p. 41' in t, 'la riga dice in quale capitolo e a che pagina')
    t = cerca(pg, 'biochimica')
    ok('Biochimica U165' in t and 'in «' not in t, 'una ricerca nel titolo non aggiunge la nota (invariato)')
    t = cerca(pg, 'fotosintesi')
    ok('Nessun materiale trovato per «fotosintesi»' in t, 'nessun capitolo né titolo: messaggio di prima (invariato)')
    b.close()

print('U-165: %d controlli falliti' % len(err) if err else 'TUTTO OK U-165')
raise SystemExit(1 if err else 0)
