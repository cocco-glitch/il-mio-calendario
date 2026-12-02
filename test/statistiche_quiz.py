"""Statistiche dei quiz nella Preparazione (A144–A147): andamento degli errori, primo contro ultimo tentativo,
giuste al primo tentativo (solo con registro completo), tempo medio per argomento. Dati osservati, nessuna AI."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.ThreadingHTTPServer.request_queue_size = 128
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# q1: sbagliata poi giusta (registro completo); q2: giusta al primo (completo); q3: 12 tentativi, registro troncato → esclusa dal primo.
DATI = '''(() => {
  const t = (ts, corretto, ms) => ({ ts: ts + 'T10:00:00.000Z', corretto, livelloCertezza: 2, tempoRispostaMs: ms });
  const q = (id, sk, n, esito, log) => Stato.salva({ id, type: 'statq', updatedAt: 0, sk, n, ok: log.filter(x => x.corretto).length, ultima: '', esito, confidenceLog: log }, true);
  q('sq-1', 'C-3.1.1-1', 2, true, [t('2026-11-05', false, 20000), t('2026-11-11', true, 10000)]);
  q('sq-2', 'C-3.1.1-1', 1, true, [t('2026-11-11', true, 6000)]);
  q('sq-3', 'C-3.1.1-1', 12, false, Array.from({ length: 10 }, (_, i) => t('2026-11-1' + (i % 2), i % 2 === 0, 4000)));
  q('sq-x', 'altro-sk', 1, false, [t('2026-11-11', false, 99000)]);
  Stato.scritto();
})()'''

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', bypass_csp=True)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    ai = []
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'router.requesty.ai', 'api.cohere.com', 'api.xkiro.com']:
        pg.route('https://' + host + '/**', lambda route: (ai.append(route.request.url), route.abort()))
    pg.clock.install(time='2026-11-12T09:00:00+01:00')
    pg.goto(url); pg.wait_for_function("!!trovaScheda('C-3.1.1-1')")
    pg.evaluate(DATI)
    pg.evaluate("caricaMotoreStudio().then(() => caricaChunk('preparazione.js', () => typeof Preparazione !== 'undefined'))")
    pg.wait_for_function("typeof Preparazione !== 'undefined'")
    s = pg.evaluate("Preparazione.statistiche(Stato.tutti('statq'), new Set(['C-3.1.1-1']), '2026-11-12')")
    ok(s['primo'] == [1, 2], 'A146: giuste al primo tentativo solo con registro completo (%s)' % s['primo'])
    ok(s['ultimo'] == [2, 3], 'A145: ultimo tentativo a confronto (%s)' % s['ultimo'])
    ok(len(s['giorni']) == 14 and s['giorni'][0][0] == '2026-10-30' and s['giorni'][-1][0] == '2026-11-12', 'A144: 14 giorni fino a oggi')
    g = {d[0]: d[1:] for d in s['giorni']}
    ok(g['2026-11-05'] == [1, 1] and g['2026-11-11'] == [5, 7] and g['2026-11-10'] == [0, 5], 'A144: errori e risposte per giorno (%s)' % {k: v for k, v in g.items() if v[1]})
    ok(s['tempi'] == [{'sk': 'C-3.1.1-1', 's': 6, 'n': 13}], 'A147: tempo medio per argomento, altre schede escluse (%s)' % s['tempi'])
    pg.evaluate("Preparazione.apri()"); pg.locator('[data-prep=primo]').wait_for()
    ok('50% (1/2)' in pg.inner_text('[data-prep=primo]') and '67% (2/3)' in pg.inner_text('[data-prep=primo]'), 'UI: primo e ultimo tentativo (%s)' % pg.inner_text('[data-prep=primo]'))
    ok('Errori negli ultimi 14 giorni: 6 su 13' in pg.get_attribute('[data-prep=errori]', 'aria-label') and pg.locator('[data-prep=errori] span').count() == 14, 'UI: grafico degli errori con 14 barre')
    ok(' 6 s' in pg.inner_text('[data-prep=tempo-arg]'), 'UI: tempo medio per argomento (%s)' % pg.inner_text('[data-prep=tempo-arg]'))
    for w, hgt in ((768, 1024), (1280, 800), (360, 800)):
        pg.set_viewport_size({'width': w, 'height': hgt}); pg.wait_for_timeout(100)
        ok(not pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1'), 'nessun overflow a %d px' % w)
        pg.locator('[data-prep=errori]').scroll_into_view_if_needed(); pg.screenshot(path='test/statistiche-quiz-%d.png' % w)
    ok(not ai, 'nessuna richiesta AI')
    b.close()
srv.shutdown()
print('TUTTO OK statistiche_quiz: errori, primo/ultimo, tempo per argomento' if not err else 'FALLITO: ' + '; '.join(err))
raise SystemExit(1 if err else 0)
