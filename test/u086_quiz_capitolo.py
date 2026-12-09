"""U-086 (09/12): un quiz creato dal libro (Biblioteca › Quiz, Crea quiz › da un libro) scegliendo un capitolo dall'indice
prendeva come titolo il nome del libro. Ora prende il capitolo; con le pagine scelte a mano «Libro, pp. x–y». Con un
argomento scritto, o dal piano, il titolo resta quello (invariato)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(QUI, 'mappa_pagine.py'), encoding='utf-8').read(); ns = {}
exec(src[src.index('src = open('):src.index('srv, _ = servi(')].replace("os.path.join(QUI, 'bib_indice.py')", repr(os.path.join(QUI, 'bib_indice.py'))), ns)
CON_NUMERI = ns['CON_NUMERI']; _i = src.index('LIBRO = """') + 11; LIBRO = src[_i:src.index('"""', _i)]

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

IND = [{'capitolo': '1.1 La membrana plasmatica', 'pagina': 2}, {'capitolo': '1.2 Il nucleo', 'pagina': 4}, {'capitolo': '2.1 Replicazione del DNA', 'pagina': 6}]
SPIA = """() => { window.__q = []; for (const k of ['leggero', 'avvia', 'nuovo']) { const v = CreaQuiz[k]; CreaQuiz[k] = (o, ...r) => { __q.push({ k, titolo: o.titolo, argomento: o.argomento }); }; } }"""
CHIUDI = "() => document.querySelectorAll('.visore, .foglio-sfondo, dialog.dialogo-sfondo').forEach(x => x.remove())"

def genera(pg):
    pg.get_by_role('button', name='Genera il quiz', exact=True).click()
    pg.wait_for_function("() => __q.length > 0", timeout=15000)
    return pg.evaluate("__q.pop()")

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': 360, 'height': 800}, bypass_csp=True).new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate(LIBRO, ['u86', list(CON_NUMERI), IND])
    pg.evaluate("async () => { await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); await caricaStrumentiQuiz(); }")
    pg.evaluate(SPIA)
    # 1) dal solo libro, capitolo dall'indice → titolo del capitolo
    pg.evaluate("() => QuizPiano.daLibro(Stato.prendi('u86'))")
    pg.locator('.qp .voce-lista', has_text='Dall’indice del libro').click()
    pg.locator('.qp-indice .voce-lista', has_text='Il nucleo').click()
    q = genera(pg)
    ok('Il nucleo' in (q['titolo'] or q['argomento'] or '') and 'Biologia u86' not in (q['titolo'] or q['argomento'] or ''), 'capitolo dall’indice: il quiz si chiama col capitolo (%s)' % q)
    # 2) dal solo libro, pagine scelte a mano → «Libro, pp. …»
    pg.evaluate(CHIUDI); pg.evaluate("() => QuizPiano.daLibro(Stato.prendi('u86'))")
    pg.locator('.qp .voce-lista', has_text='Scelgo io le pagine').click()
    pg.get_by_label('Dalla pagina', exact=True).fill('2'); pg.get_by_label('Alla pagina', exact=True).fill('3')
    pg.get_by_role('button', name='Avanti', exact=True).click()
    q = genera(pg); t = q['titolo'] or q['argomento'] or ''
    ok('pp. 2–3' in t, 'pagine a mano: il titolo dice le pagine (%s)' % q)
    # 3) con un argomento scritto resta l'argomento
    pg.evaluate(CHIUDI); pg.evaluate("() => QuizPiano.daLibro(Stato.prendi('u86'), 'Nucleo e cromatina')")
    pg.locator('.qp .voce-lista', has_text='Dall’indice del libro').click()
    pg.locator('.qp-indice .voce-lista', has_text='Il nucleo').click()
    q = genera(pg)
    ok((q['titolo'] or q['argomento']) == 'Nucleo e cromatina', 'argomento scritto: resta il titolo (%s)' % q)
    b.close()

print('U-086: %d controlli falliti' % len(err) if err else 'TUTTO OK U-086')
raise SystemExit(1 if err else 0)
