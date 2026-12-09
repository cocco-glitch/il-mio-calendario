"""K-06 (09/12): reimportare lo stesso CSV (o lo stesso Google Sheet) in una tabella raddoppiava le righe. Ora una riga uguale
a una già presente (stessi valori nelle colonne importate) si salta e l'avviso lo dice; le righe nuove entrano; due righe
uguali dentro lo stesso file restano entrambe (possono essere volute)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CSV1 = 'Argomento,Pagine,Fatto\nOsmolarità,12,sì\nNefrone,8,no\nNefrone,8,no\n'
CSV2 = 'Argomento,Pagine,Fatto\nOsmolarità,12,sì\nNefrone,8,no\nAnsa di Henle,5,no\n'

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate("typeof vistaTabelleUI === 'undefined'"), 'peso di app.js: l’editor delle tabelle non è caricato all’avvio')
    pg.evaluate("""() => { Stato.salva({ id: 'tb-k06', type: 'tabella', updatedAt: 0, nome: 'Reni K06', colonne: [], righe: [] });
      UI.tabella = 'tb-k06'; vaiStudio('tabelle'); window.__avvisi = []; const v = window.avviso; window.avviso = (t, ...r) => { __avvisi.push(t); return v(t, ...r); }; }""")
    pg.wait_for_selector('input[type=file][accept*=csv]', state='attached')
    carica = lambda nome, testo: pg.locator('input[type=file][accept*=csv]').set_input_files(files=[{'name': nome, 'mimeType': 'text/csv', 'buffer': testo.encode('utf-8')}])
    righe = lambda: pg.evaluate("() => Stato.prendi('tb-k06').righe.length")
    carica('reni.csv', CSV1); pg.wait_for_function("() => __avvisi.some(a => a.startsWith('Importate'))")
    ok(righe() == 3, 'primo import: 3 righe, anche le due uguali dello stesso file (%d)' % righe())
    carica('reni.csv', CSV1); pg.wait_for_function("() => __avvisi.some(a => a.startsWith('Nessuna riga nuova'))")
    ok(righe() == 3, 'stesso file reimportato: nessuna riga in più (%d)' % righe())
    a = pg.evaluate("__avvisi")[-1]
    ok(a == 'Nessuna riga nuova: 3 righe erano già presenti.', 'l’avviso dice che le righe già presenti sono state saltate (%s)' % a)
    carica('reni2.csv', CSV2); pg.wait_for_function("() => __avvisi.filter(a => a.startsWith('Importate')).length >= 2")
    a = pg.evaluate("__avvisi.filter(a => a.startsWith('Importate'))")[-1]
    ok(righe() == 4, 'file aggiornato: entra solo la riga nuova (%d)' % righe())
    ok(a.startswith('Importate 1 riga') and '2 righe già presenti saltate' in a, 'avviso: 1 riga, 2 saltate (%s)' % a)
    # Google Sheet: stessa funzione, stessa regola
    n = pg.evaluate("() => { const t = Stato.prendi('tb-k06'); const r = importaRighe(t, csvRighe('Argomento,Pagine,Fatto\\nNefrone,8,no\\n')); return r; }")
    ok(n == [0, 1], 'import da foglio (stessa funzione): riga già presente saltata (%s)' % n)
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('K-06: %d controlli falliti' % len(err) if err else 'TUTTO OK K-06')
raise SystemExit(1 if err else 0)
