"""17/12/2026 (foto dell'utente): «Prepara la giornata» diceva «Circa 12 minuti», dopo 20 minuti erano pronte 31 domande su 83.
Cause: la stima contava 5 domande buone per lotto (ma il revisore ne scarta o ne rimanda) e usava la durata dei primi lotti;
nell'artefatto girava 1 lavoro alla volta su ~2 che la piattaforma fa girare insieme.
- A CodaQuizUI.stima: minuti dal ritmo vero di domande pronte; nessuna stima con meno di 2 domande nuove o meno di 1 minuto
    di misura (la prima domanda veloce prometterebbe troppo); il caso della foto (31 in 20 minuti, 52 da fare) → 34 minuti.
- B nell'artefatto, in Automatica, IA.paralleli = 2; fuori da claude.ai resta 1.
Servizi simulati: claudeRuntime (B). Uso: python3 test/stima_coda.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

MIN = 60000
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); errors = []; pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => caricaChunk('strumenti-quiz.js', () => typeof CodaQuizUI !== 'undefined')")
    S = lambda r, pronte, restano, ora: pg.evaluate('([r, p, q, o]) => CodaQuizUI.stima(r, p, q, o)', [r, pronte, restano, ora])
    T0 = 1_000_000
    ok(S(None, 10, 50, T0) == 0, 'A senza misura: nessun numero')
    ok(S({'t': T0, 'p': 0}, 1, 82, T0 + 5 * MIN) == 0, 'A una sola domanda nuova: nessun numero')
    ok(S({'t': T0, 'p': 0}, 3, 80, T0 + 30000) == 0, 'A meno di 1 minuto di misura: nessun numero')
    v = S({'t': T0, 'p': 0}, 31, 52, T0 + 20 * MIN)
    ok(v == 34, 'A caso della foto: 31 pronte in 20 minuti, 52 da fare → 34 minuti (%s)' % v)
    v = S({'t': T0, 'p': 10}, 40, 30, T0 + 10 * MIN)
    ok(v == 10, 'A misura partita da 10 pronte: 30 in 10 minuti, 30 da fare → 10 minuti (%s)' % v)
    ok(S({'t': T0, 'p': 0}, 83, 0, T0 + 40 * MIN) == 0, 'A niente da fare: nessun numero')
    ok(S({'t': T0, 'p': 0}, 200, 1, T0 + 2 * MIN) == 1, 'A ritmo altissimo: almeno 1 minuto')
    ok(pg.evaluate('() => IA.paralleli') == 1, 'B fuori da claude.ai: 1 lavoro alla volta')
    ok(pg.evaluate("""async () => { await caricaChunk('artefatto.js', () => typeof Artefatto !== 'undefined'); localStorage.removeItem('imc-motore-claude');
      return Artefatto.scelte().paralleli; }""") == 2, 'B nell’artefatto, in Automatica: 2 lavori insieme')
    ok(not errors, 'nessun errore JS (%s)' % errors[:2])
    b.close()

print('\nTUTTO OK' if not err else '\n%d controlli falliti' % len(err))
raise SystemExit(1 if err else 0)
