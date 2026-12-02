# Brief J1/J2: indice gerarchico -> testo realmente estratto -> prompt, senza troncare capitoli a 40 pagine.
# PDF sintetico letto da pdf.js; sostituiti solo ricerca/scaricamento Drive. Nessuna AI o servizio remoto di generazione.
import os, json, http.server, threading, functools, tempfile
from playwright.sync_api import sync_playwright

QUI = os.path.dirname(os.path.abspath(__file__))
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=os.path.join(QUI, '..', 'dist')))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# Stessa struttura PDF della fixture esistente, allungata per attraversare il vecchio taglio di 40 pagine.
src = open(os.path.join(QUI, 'v063_centro.py'), encoding='utf8').read()
ns = {}
exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')].replace('range(1, 25)', 'range(1, 65)'), ns)
PDF = os.path.join(tempfile.mkdtemp(), 'Manuale.pdf')
ns['pdf_libro'](PDF)
with open(PDF, 'rb') as f: dati = list(f.read())

CRE = {'id': 'cre-biologia-3.3', 'type': 'creazione', 'updatedAt': 0, 'materia': 'bio', 'nomeMateria': 'Biologia', 'step': '3.3', 'intensita': 'standard',
       'piano': {'step': '3.3', 'blocchi': ['Glicolisi'], 'avvisi': [], 'schede': [{'n': 1, 'micro': ['3.3.1'], 'categoria': 'prioritaria', 'blocco': 'Glicolisi'}]},
       'schede': [{'n': 1, 'stato': 'da-fare'}], 'esiti': {},
       'fonti': {'libri': [{'nome': 'Manuale', 'pdf': ['Manuale.pdf']}], 'slide': [], 'guide': [], 'indici': [], 'quiz': [], 'vietati': []}}
LIBRO = {'nome': 'Manuale', 'materia': 'Biologia', 'pdf': [{'nome': 'Manuale.pdf'}], 'fonte': 'auto',
         'mappa': {'fonte': 'auto-etichette', 'tratti': [{'pdfDa': 5, 'pdfA': 64, 'stampDa': 1}], 'affidabilita': 'esatta'},
         'indice': [{'capitolo': '3.3.1 Glicolisi', 'pagina': 1}, {'capitolo': '3.3.1.1 Fasi', 'pagina': 2}, {'capitolo': '3.3.2 Membrana', 'pagina': 45}]}

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT')
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate('''async ([cre, libro, dati]) => {
      await new Promise(f => conStrumentiQuiz(f));
      for (const t of ['creazione', 'libro', 'parteq', 'profiloai']) for (const r of Stato.tutti(t)) Stato.elimina(r.id);
      Drive.eProprietario = () => false;
      Drive.cerca = async () => [{ id: 'manuale-locale', name: 'Manuale.pdf', modifiedTime: '2026-11-27T10:00:00Z' }];
      PdfCache.prendi = async () => new Uint8Array(dati);
      Stato.salva({id: 'profiloai', type: 'profiloai', updatedAt: 0, profilo: {...ProfiliAI.preset('locale'), maxCaratteri: 0}}, true);
      Stato.salva(cre, true);
      Stato.salva({id: Centro.idLibro('Biologia', 'Manuale'), type: 'libro', updatedAt: 0, ...libro}, true);
      CentroUI.apri();
    }''', [CRE, LIBRO, dati])
    pg.wait_for_function("/Includo |Testo del PDF non disponibile/.test(document.querySelector('.centro-zona')?.innerText || '')", timeout=30000)
    zona = pg.locator('.centro-zona')
    ok('Includo 44 pagine' in zona.inner_text(), 'capitolo con figli: incluse tutte le 44 pagine fino al prossimo fratello')
    ok('tagliato' not in zona.inner_text(), 'nessun taglio implicito a 40 pagine')
    for w in [360, 768, 1280]:
        pg.set_viewport_size({'width': w, 'height': 900})
        ok(pg.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'nessuno sforamento a %d px' % w)

    # Ultimo capitolo: non si presume un'estensione di 20 pagine. L'incertezza resta visibile.
    pg.keyboard.press('Escape')
    pg.evaluate('''() => {
      const l = Stato.prendi(Centro.idLibro('Biologia', 'Manuale'));
      Stato.salva({...l, indice: [l.indice[0]]}, true);
      CentroUI.apri();
    }''')
    pg.wait_for_function("/Includo |Testo del PDF non disponibile/.test(document.querySelector('.centro-zona')?.innerText || '')", timeout=30000)
    ok('fine da confermare' in zona.inner_text(), 'fine ignota dichiarata nel percorso del prompt')
    ok('Testo del PDF non disponibile' in zona.inner_text(), 'nessun estratto arbitrario passato al generatore')
    browser.close()
srv.shutdown()
if err:
    print('\n'.join('FAIL ' + x for x in err))
    raise SystemExit(1)
print('TUTTO OK')
