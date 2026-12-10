"""⭐ Scarto minimo (10/12/2026, giro v6e chimica-it, giudice Opus: 5 sospese su 5 erano buone, tutte «Esito del revisore mancante.»):
il revisore cieco a volte restituisce gli esiti di una parte delle domande (risposta tagliata o voce saltata). Prima quelle domande restavano sospese.
- A: il revisore salta una domanda alla prima chiamata → la sola domanda senza esito torna al revisore una volta → pronta, nessuna sospesa.
- B: il revisore la salta anche la seconda volta → sospesa come prima («Esito del revisore mancante.»), una sola chiamata in più (niente giri infiniti).
- Due materie (fisiologia, economia), fonti in italiano e in inglese. C: nessun errore JS.
Servizi simulati: mock del cervello (test/mock_cervello.py) con il revisore cieco che omette l'ultima voce."""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FONTI = {
  'Fisiologia': 'La pompa sodio-potassio scambia tre ioni sodio con due ioni potassio consumando una molecola di ATP. Il potenziale di riposo del neurone è circa meno settanta millivolt.',
  'Economics': 'When the government borrows more, interest rates in financial capital markets tend to rise. Higher interest rates can crowd out private investment by firms.',
}
SALTA = r"""
window.mockSalta = sempre => { const base = mockCervello({ prov: 'mock' }); window._rev = 0;
  return async (m, o) => { const r = await base(m, o);
    if (!m[0].content.includes('revisore delle correzioni') && m[0].content.includes('revisore') && r.j && Array.isArray(r.j.esiti)) {
      window._rev++; if (sempre || window._rev === 1) r.j.esiti = r.j.esiti.slice(0, -1); }   // l'ultima voce manca
    return r; }; };
0;
"""
GIRO = """async ([sempre, materia, testo]) => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
  const l = await CodaQuizRunner.creaDaTesto(acc, testo, { quantita: 3, materia, maxPerBatch: 3 }, 'manca-' + sempre + materia);
  const chiama = mockSalta(sempre); let r, k = 0;
  do { r = await CodaQuizRunner.avanza(acc, 'manca', { chiama, soloLavori: [l.id] }); } while (r.esito === 'checkpoint' && ++k < 1);
  const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
  return { pronte: (x.risultati || []).length, rev: window._rev, sospese: (x.revisioni || x.sospese || []).map(s => (s.motivi || [s.motivo]).join(' · ')) }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizRunner !== 'undefined'")
    pg.evaluate(SALTA)
    for mat, testo in FONTI.items():
        a = pg.evaluate(GIRO, [False, mat, testo])
        ok(a['pronte'] == 3 and not a['sospese'] and a['rev'] == 2, 'A (%s): esito mancante alla prima chiamata → la domanda torna al revisore una volta → 3 pronte (%d, chiamate %d, %s)' % (mat, a['pronte'], a['rev'], a['sospese']))
        s = pg.evaluate(GIRO, [True, mat, testo])
        ok(s['pronte'] == 2 and any('mancante' in x for x in s['sospese']) and s['rev'] == 2, 'B (%s): esito mancante anche la seconda volta → sospesa, una sola chiamata in più (%d, chiamate %d, %s)' % (mat, s['pronte'], s['rev'], s['sospese']))
    ok(not pagina_err, 'C: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
