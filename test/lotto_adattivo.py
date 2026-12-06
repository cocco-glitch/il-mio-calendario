"""05/12 (simulazione studente, intervento 4): lotto adattivo della coda quiz (CodaQuizRunner.lottoAdattivo).
Taratura [I]: con 2 domande per lotto solo 0,28 corrette per richiesta; tra 4 e 8 le differenze sono rumore (06/12: partenza 6 = LOTTO_DOMANDE,
che in quiz_venti costa 6+6 richieste per 20 domande contro 7+7 con 5).
Regola: si parte da maxPerBatch; un lotto VUOTO (0 pronte) dimezza il successivo fino a 2; 2 lotti utili di fila risalgono di 1,
mai oltre la partenza; un lotto parziale (es. 1/5) non cambia nulla; conta solo il giro corrente (giroDa)."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CASI = """() => {
  const L = (cps, o = {}) => ({ specifica: { quantita: 30, maxPerBatch: o.base }, risultati: [], revisioni: [], giroDa: o.giroDa,
    checkpoint: cps.map(([r, x], i) => ({ id: 'c' + i, da: 0, richieste: r, ottenute: x, provider: '', modello: '', salvatoIl: 0 })) });
  const f = (cps, o) => CodaQuizRunner.lottoAdattivo(L(cps, o));
  return {
    nuovo: f([]), parziali: f([[5, 1], [5, 2], [5, 1], [5, 0.5]]), vuoto: f([[5, 0]]), dueVuoti: f([[5, 0], [2, 0]]),
    risale1: f([[5, 0], [2, 1]]), risale2: f([[5, 0], [2, 1], [2, 2]]), risale4: f([[5, 0], [2, 1], [2, 2], [3, 1], [3, 2]]),
    tetto: f([[5, 0], [2, 1], [2, 2], [3, 1], [3, 2], [4, 1], [4, 2], [5, 2], [5, 3], [5, 4], [5, 5]]),
    segnaposto: f([[5, 0], [0, 0], [0, 0]]), giro: f([[5, 0], [2, 0], [2, 0]], { giroDa: 3 }), base8: f([[8, 0]], { base: 8 }), base1: f([[1, 0]], { base: 1 }),
    batch: CodaQuizRunner.grandezzaBatch({ ...L([[5, 0]]), specifica: { quantita: 30 } }), resto: CodaQuizRunner.grandezzaBatch({ ...L([]), specifica: { quantita: 3 } }),
    costanti: CodaQuizRunner.LOTTO };
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT').new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate('caricaStrumentiQuiz()'); pg.wait_for_function("typeof CodaQuizRunner !== 'undefined'")
    r = pg.evaluate(CASI)
    ok(r['nuovo'] == 6, 'lavoro nuovo: lotto da 6 = LOTTO_DOMANDE (%s)' % r['nuovo'])
    ok(r['parziali'] == 6, 'lotti parziali (1-2 pronte, resa normale ~30%%): resta 6 (%s)' % r['parziali'])
    ok(r['vuoto'] == 3 and r['dueVuoti'] == 2, 'lotto vuoto: dimezza (6 → 3), poi a 2, non scende sotto 2 (%s, %s)' % (r['vuoto'], r['dueVuoti']))
    ok(r['risale1'] == 3 and r['risale2'] == 4 and r['risale4'] == 5, 'risale di 1 ogni 2 lotti utili (%s → %s → %s)' % (r['risale1'], r['risale2'], r['risale4']))
    ok(r['tetto'] == 6, 'non supera la partenza (6) (%s)' % r['tetto'])
    ok(r['segnaposto'] == 3, 'i lotti segnaposto (0 chieste) non contano (%s)' % r['segnaposto'])
    ok(r['giro'] == 6, 'dopo «Rigenera tutte» (giroDa) si riparte da 6 (%s)' % r['giro'])
    ok(r['base8'] == 4 and r['base1'] == 1, 'maxPerBatch scelto: 8 → 4 dopo un vuoto; 1 resta 1 (%s, %s)' % (r['base8'], r['base1']))
    ok(r['batch'] == 3 and r['resto'] == 3, 'grandezzaBatch usa il lotto adattivo; con 3 mancanti ne chiede 3 (G: mai meno di 3 entro il lotto, vedi ondata0_quiz) (%s, %s)' % (r['batch'], r['resto']))
    ok(r['costanti'] == {'min': 2, 'utiliPerSalire': 2, 'coda': 3}, 'costanti in un solo posto, compresa «coda» di G (06/12) (%s)' % r['costanti'])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
