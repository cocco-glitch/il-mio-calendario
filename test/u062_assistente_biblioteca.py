"""U-062 (09/12): l'assistente non conosceva la Biblioteca: «apri la biblioteca» non apriva nulla e l'AI non poteva proporla
(l'elenco delle viste nel prompt era scritto a mano e la ometteva). Ora il riconoscimento locale la apre (zero token) e il
prompt elenca le viste dalla stessa tabella che le apre."""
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
    pg = b.new_context(viewport={'width': 360, 'height': 800}, bypass_csp=True).new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    for f in ['apri la biblioteca', 'portami ai miei libri', 'mostrami i manuali']:
        r = pg.evaluate("(f) => Locale.capisci(f)", f)
        ok(r == [{'tipo': 'apri', 'vista': 'biblioteca'}], '«%s» → apri biblioteca (%s)' % (f, r))
    ok(pg.evaluate("() => Locale.capisci('apri il piano')") == [{'tipo': 'apri', 'vista': 'piano'}], '«apri il piano» resta il piano (invariato)')
    pg.evaluate("() => vai('oggi')")
    pg.evaluate("() => { void Assistente.chiedi('apri la biblioteca'); }")
    try: pg.wait_for_function("() => UI.scheda === 'biblioteca'", timeout=8000); c = True
    except Exception: c = False
    ok(c, 'dal campo di Oggi l’assistente apre la Biblioteca (%s)' % pg.evaluate("UI.scheda"))
    # prompt dell'AI: la vista biblioteca c'è, tratta dalla stessa tabella
    pg.evaluate("""() => { window.__msg = null; Object.defineProperty(IA, 'unaChiave', { get: () => true, configurable: true }); IA.chiedi = async (m) => { __msg = m; return { j: { azioni: [{ tipo: 'apri', vista: 'biblioteca' }] } }; }; vai('oggi'); }""")
    pg.evaluate("() => { void Assistente.chiedi('fammi dare un’occhiata ai volumi che ho caricato'); }")
    pg.wait_for_function("() => !!__msg", timeout=8000)
    sistema = pg.evaluate("__msg[0].content")
    riga = [l for l in sistema.split('\n') if l.startswith('- apri {vista:')]
    ok(riga and 'biblioteca' in riga[0] and 'oggi' in riga[0] and 'syllabus' in riga[0], 'il prompt elenca anche la biblioteca (%s)' % riga)
    try: pg.wait_for_function("() => UI.scheda === 'biblioteca'", timeout=8000); c = True
    except Exception: c = False
    ok(c, 'l’azione dell’AI «apri biblioteca» porta alla Biblioteca (%s)' % pg.evaluate("UI.scheda"))
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-062: %d controlli falliti' % len(err) if err else 'TUTTO OK U-062')
raise SystemExit(1 if err else 0)
