"""05/12 (simulazione studente, intervento 6): «una corsa non è terminata in 9 minuti».
Causa: nel foglio «Genera quiz in app» il ciclo della coda usciva su `esito: 'vuoto'`. Quando un'unità va in pausa
(3 lotti di fila senza domande valide) le ALTRE unità restavano «in coda» e nessuno le faceva ripartire: la coda sembrava
lavorare (stati in coda) ma era ferma fino a un tocco su «Continua». Ora un'unità in pausa non ferma le altre.
Riproduzione: 3 unità; la prima ha sempre il revisore contrario (0 pronte per lotto), le altre due vanno bene."""
import functools, http.server, os, threading, time
from playwright.sync_api import sync_playwright
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PREP = """async () => {
  await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); const acc = CodaQuiz.accountAttuale();
  IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48));   // chiave finta: il budget vede un fornitore; la rete è bloccata dal test
  // IA.chiedi del foglio → mock: il revisore sbaglia sempre sulle domande della fonte «ZERO» (0 pronte), giusto sulle altre
  const buono = mockCervello({ modello: 'mock-ok' }), cattivo = mockCervello({ modello: 'mock-no', sbaglia: () => true });
  IA.chiedi = (m, fase, o) => (m.some(x => /ZERO/.test(x.content)) ? cattivo : buono)(m, { ...(o || {}), fase });
  const T = s => s + ' La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo.\\n\\nIl trasporto attivo usa ATP per spostare ioni contro gradiente.';
  const ids = [];
  for (const [i, t] of [['ZERO', T('ZERO')], ['B', T('Seconda unità')], ['C', T('Terza unità')]].entries())
    ids.push((await CodaQuizRunner.creaDaTesto(acc, t[1], { quantita: 2, materia: 'Biologia', argomento: 'membrana ' + t[0], step: '3.' + (i + 1), maxPerBatch: 2 })).id);
  CodaQuizUI.apri(); return ids;
}"""
STATI = "async (ids) => { const L = await CodaQuiz.lista(CodaQuiz.accountAttuale()); return ids.map(id => { const l = L.find(x => x.id === id); return [l.stato, (l.risultati || []).length]; }); }"
ERRORI = "async (ids) => { const L = await CodaQuiz.lista(CodaQuiz.accountAttuale()); return ids.map(id => (L.find(x => x.id === id) || {}).ultimoErrore); }"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 375, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.add_init_script(MOCK_CERVELLO)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    ids = pg.evaluate(PREP)
    pg.get_by_role('button', name='Genera nella coda').wait_for(timeout=20000)
    # un tocco su «Continua» del primo lavoro (quello che andrà in pausa), poi nessun altro tocco
    pg.locator('[data-coda-id="%s"]' % ids[0]).get_by_role('button', name='Continua').click() if pg.locator('[data-coda-id="%s"]' % ids[0]).count() else pg.get_by_role('button', name='Continua').last.click()
    t0, s = time.time(), None
    while time.time() - t0 < 60:
        s = pg.evaluate(STATI, ids)
        if not any(x[0] in ('in_coda', 'in_esecuzione') for x in s): break
        pg.wait_for_timeout(500)
    print('   errori:', pg.evaluate(ERRORI, ids))
    ok(s[0][0] == 'in_pausa' and s[0][1] == 0, 'unità con 0 pronte per lotto: in pausa dopo 3 lotti vuoti (%s)' % s[0])
    ok(s[1] == ['completato', 2] and s[2] == ['completato', 2], 'le altre due unità finiscono da sole, senza altri tocchi (%s)' % s[1:])
    st = pg.locator('.foglio p[role=status]').first.inner_text()
    ok('pausa' in st.lower() or 'Completato' in st, 'il foglio dice cosa è successo (%s)' % st[:120])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
