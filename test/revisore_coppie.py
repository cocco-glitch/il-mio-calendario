"""Secondo revisore a coppie (09/12/2026, banco test/corpus/banco_revisore.py con AI vera sulle 41 pronte giudicate da Opus e Sonnet).
Il revisore delle correzioni riceve ogni distrattore col SUO «perché» (prima opzioni e motivi in due elenchi) e risponde sì/no per punto;
il verdetto lo decide il codice.
- A: il prompt porta le coppie {n, opzione, perche} e chiede corretta_ok / distrattori_errati / perche_ok / passaggi_ok.
- B: tutto sì → domanda pronta; «i» come testo («0») è letto.
- C: «perche_ok» con un false → sospesa con ««perché» del distrattore 2 falso o di un'altra opzione»; distrattori_errati con un false e il motivo → «anch'esso corretto»;
  12/12: lo stesso segno senza motivo né sostituto, col cieco d'accordo → pronta (proposta 3 del passo 3). Braccio A: imc-quiz-perche = 'sempre'.
- D: risposta vecchio stile ({"problema": ""}) → pronta; voce mancante → «Esito incompleto».
- E: nessun errore JS."""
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

# il mock risponde come i modelli veri; qui si sostituisce solo la risposta del revisore delle correzioni
CORR = r"""
window.mockCorr = modo => { const base = mockCervello({ prov: 'mock' }); window._prompt = '';
  return async (m, o) => { if (!m[0].content.includes('revisore delle correzioni')) return base(m, o);
    window._prompt = m[1].content; const v = JSON.parse(m[1].content.split('\n')[1]);
    const voce = d => modo === 'si' ? { i: String(d.i), corretta_ok: true, distrattori_errati: [true, true, true, true], perche_ok: [true, true, true, true], passaggi_ok: true, problema: '' }
      : modo === 'perche' ? { i: d.i, corretta_ok: true, distrattori_errati: [true, true, true, true], perche_ok: [true, false, true, true], passaggi_ok: true, problema: 'il motivo 2 spiega un\'altra opzione' }
      : modo === 'difendibile' ? { i: d.i, corretta_ok: true, distrattori_errati: [true, true, false, true], perche_ok: [true, true, true, true], passaggi_ok: true, problema: 'anche il distrattore 3 è vero secondo le fonti' }
      : modo === 'muto' ? { i: d.i, corretta_ok: true, distrattori_errati: [true, true, false, true], perche_ok: [true, true, true, true], passaggi_ok: true, problema: '' }
      : modo === 'vecchio' ? { i: d.i, problema: '' } : null;
    return { prov: 'mock', modello: 'mock', j: { correzioni: v.map(voce).filter(Boolean) } }; }; };
0
"""
GIRO = """async ([modo]) => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
  const l = await CodaQuizRunner.creaDaTesto(acc, 'Il test del chi quadrato confronta frequenze osservate e attese: con 2 gradi di libertà e alfa 0,05 il valore critico è 5,99. Le frequenze attese devono essere almeno 5 in ogni cella.', { quantita: 1, materia: 'Statistica', maxPerBatch: 1 }, 'corr-' + modo);
  const chiama = mockCorr(modo); let r, k = 0;
  do { r = await CodaQuizRunner.avanza(acc, 'corr', { chiama, soloLavori: [l.id] }); } while (r.esito === 'checkpoint' && ++k < 1);
  const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
  return { pronte: (x.risultati || []).length, sospese: (x.revisioni || x.sospese || []).map(s => (s.motivi || [s.motivo]).join(' · ')), prompt: window._prompt }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    # 12/12: F (perché dei distrattori su richiesta) è accesa per difetto; questo test controlla il braccio A, che resta con imc-quiz-perche = 'sempre'
    ctx.add_init_script("localStorage.setItem('imc-quiz-perche', 'sempre')")
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizRunner !== 'undefined'")
    pg.evaluate(CORR)
    si = pg.evaluate(GIRO, ['si'])
    pr = si['prompt']
    ok('"distrattori":[{"n":1,"opzione":' in pr and '"perche":' in pr and 'perche_ok' in pr and 'distrattori_errati' in pr and 'corretta_ok' in pr,
       'A: coppie {n, opzione, perche} e checklist sì/no nel prompt (%s…)' % pr[pr.find('"distrattori"'):pr.find('"distrattori"') + 90])
    ok(si['pronte'] == 1 and not si['sospese'], 'B: tutto sì (con «i» come testo) → pronta (%d, %s)' % (si['pronte'], si['sospese']))
    pe = pg.evaluate(GIRO, ['perche'])
    ok(pe['pronte'] == 0 and any('«perché» del distrattore 2 falso' in m for m in pe['sospese']), 'C: «perche_ok» falso → sospesa col motivo (%s)' % pe['sospese'])
    di = pg.evaluate(GIRO, ['difendibile'])
    ok(di['pronte'] == 0 and any('distrattore 3 anch' in m for m in di['sospese']), 'C: distrattore 3 corretto anch’esso → sospesa (%s)' % di['sospese'])
    # 12/12 (passo 3, giudici ciechi: 3 sospese «mute» su 4 erano buone): il segno senza motivo né sostituto, col cieco d'accordo, non sospende
    mu = pg.evaluate(GIRO, ['muto'])
    ok(mu['pronte'] == 1 and not mu['sospese'], 'C: distrattore 3 segnato senza motivo né sostituto, cieco d’accordo → pronta (%d, %s)' % (mu['pronte'], mu['sospese']))
    ve = pg.evaluate(GIRO, ['vecchio'])
    ok(ve['pronte'] == 1, 'D: risposta vecchio stile {"problema": ""} → pronta (%d, %s)' % (ve['pronte'], ve['sospese']))
    ma = pg.evaluate(GIRO, ['manca'])
    ok(ma['pronte'] == 0 and any('incompleto' in m for m in ma['sospese']), 'D: voce mancante → «Esito incompleto» (%s)' % ma['sospese'])
    ok(not pagina_err, 'E: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
