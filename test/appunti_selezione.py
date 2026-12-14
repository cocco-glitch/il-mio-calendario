"""Appunti (A115–A117, A119, A122, A124): modelli formula e definizione, ricerca, appunti mai ripassati,
concetti non consolidati collegati, selezione multipla → quiz cumulativo. Chunk carte-ripasso.js al primo uso. Nessuna AI."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
from comune import servi

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# Oggi = 2026-11-12. «Termochimica» nasce da un quiz (concetti Entalpia consolidato, Hess mai verificato) ed è già ripassato;
# «Mitosi» non è mai stato ripassato; «Scaletta» non ha carte.
DATI = '''(() => {
  const n = (titolo, testo, extra) => { const a = Object.assign(Appunti.nuovo({ titolo, testo }), { creato: '2026-11-01' }, extra || {}); Appunti.salva(a); return a; };
  const t = n('Termochimica', '# Entalpia\\n- Che cos è l entalpia? :: calore a pressione costante\\n', { origine: { tipo: 'quiz', scheda: 'C-3.1.1-1', concetti: ['Entalpia', 'Hess'] } });
  n('Mitosi', '# Fasi\\n- Prima fase della mitosi :: profase\\n');
  n('Scaletta', '# Idee\\n- solo testo\\n');
  Appunti.valutaSezione(t, Appunti.sezioni(t)[0].id, 3);
  Stato.salva({ id: 'mc-entalpia', type: 'memoria', updatedAt: 0, er: 'con:entalpia', sk: 'C-3.1.1-1', etichetta: 'Entalpia', d: 3, s: 40, due: '2026-12-20', ultimo: '2026-11-10', n: 3, lapsi: 0,
    ver: [['2026-11-01', 5, 5, 0], ['2026-11-05', 5, 5, 0], ['2026-11-10', 5, 5, 0]] }, true);
  Stato.scritto();
})()'''

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', bypass_csp=True)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    ai, chunk = [], []
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'router.requesty.ai', 'api.cohere.com', 'api.xkiro.com']:
        pg.route('https://' + host + '/**', lambda route: (ai.append(route.request.url), route.abort()))
    pg.on('request', lambda r: chunk.append(r.url) if 'carte-ripasso.js' in r.url else None)
    pg.clock.install(time='2026-11-12T09:00:00+01:00')
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate(DATI)
    pg.locator('.tabbar button', has_text='Appunti').click(); pg.wait_for_timeout(200)
    ok(not chunk, 'il chunk non si scarica prima del clic')
    # A117: ricerca rapida
    pg.fill('main input[type=search]', 'mitosi'); pg.clock.run_for(600); pg.wait_for_timeout(200)
    ok(pg.locator('main', has_text='1 appunto').count() > 0 and 'Termochimica' not in pg.inner_text('main'), 'A117: la ricerca filtra gli appunti')
    pg.fill('main input[type=search]', ''); pg.clock.run_for(600); pg.wait_for_timeout(200)
    ok('3 appunti' in pg.inner_text('main'), 'ricerca vuota: tutti gli appunti')
    apri = lambda: (pg.click('.ap-comandi .tendina-btn'), pg.click('.tendina-menu button:has-text("Seleziona")'), pg.wait_for_selector('.ripasso-misura'))   # 14/12: «Seleziona» nel ⋯ degli Appunti
    apri()
    ok(len(chunk) == 1 and pg.evaluate("Concetti.stato(Stato.prendi('mc-entalpia'), '2026-11-12').stato") == 'consolidato', 'chunk caricato al clic; Entalpia consolidato (premessa)')
    riga = lambda t: pg.locator('.ripasso-misura label', has_text=t).inner_text()
    ok('da consolidare: Hess' in riga('Termochimica') and 'Entalpia' not in riga('Termochimica').split('consolidare:')[1], 'A124: indicato solo il concetto collegato non consolidato (%s)' % riga('Termochimica'))
    ok('mai ripassato' in riga('Mitosi') and 'mai ripassato' not in riga('Termochimica'), 'A119: evidenziato l’appunto mai ripassato')
    for w, hgt in ((768, 1024), (1280, 800), (360, 800)):
        pg.set_viewport_size({'width': w, 'height': hgt}); pg.wait_for_timeout(100)
        ok(not pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1'), 'selezione senza overflow a %d px' % w)
        pg.screenshot(path='test/appunti-selezione-%d.png' % w)
    # A122: solo un appunto senza carte → avviso, il foglio resta
    pg.get_by_label('Scegli Scaletta').check()
    ok('1 appunti scelti · 0 carte' in pg.inner_text('.ripasso-misura'), 'conteggio della selezione')
    pg.get_by_role('button', name='Quiz cumulativo').click(); pg.wait_for_timeout(150)
    ok(pg.locator('.ripasso-misura').count() == 1, 'senza carte il quiz non parte')
    pg.get_by_label('Scegli Termochimica').check(); pg.get_by_label('Scegli Mitosi').check()
    ok('3 appunti scelti · 2 carte' in pg.inner_text('.ripasso-misura'), 'A122: carte di più appunti sommate')
    pg.get_by_role('button', name='Quiz cumulativo').click(); pg.wait_for_selector('.carta')
    ok('Quiz cumulativo' in pg.inner_text('.visore') and pg.locator('.carte-fine').count() == 0, 'A122: quiz cumulativo avviato sulle carte scelte')
    for _ in range(2):
        pg.click('.carte-mostra'); pg.click('.voto-3')
    pg.wait_for_selector('.carte-fine')
    ok(pg.locator('.carte-fine-num').text_content() == '2/2', 'quiz cumulativo: 2 carte da 2 appunti')
    pg.get_by_role('button', name='Fine').click(); pg.wait_for_timeout(150)
    # A115–A116: modelli. U-158: stanno nell'elenco unico dei modelli dell'appunto nuovo, non più nel foglio «Seleziona»
    apri(); ok(pg.locator('.ripasso-misura .chip').count() == 0, 'U-158: «Seleziona» serve solo a scegliere gli appunti (nessun modello lì)')
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .dialogo-sfondo').forEach(e => e.remove())")
    for nome, attesi in (('Formula', ['# Simboli', '# Unità', '# Esempio']), ('Definizione', ['# Termine', '# Esempio', '# Differenze'])):
        pg.get_by_role('button', name='Nuovo appunto', exact=True).click(); pg.wait_for_selector('.appunto-modelli > summary')
        pg.click('.appunto-modelli > summary'); pg.locator('.appunto-modelli .chip', has_text=nome).click()
        t = pg.input_value('.appunto-testo')
        ok(all(x in t for x in attesi) and pg.locator('.appunto-modelli > summary').inner_text() == 'Modello: ' + nome, 'A115/A116: modello %s nel nuovo appunto, dall’elenco unico' % nome)
        pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .dialogo-sfondo').forEach(e => e.remove())"); pg.wait_for_timeout(100)
    ok(not ai, 'nessuna richiesta AI')
    b.close()
srv.shutdown()
print('TUTTO OK appunti_selezione: modelli, ricerca, mai ripassati, concetti, quiz cumulativo' if not err else 'FALLITO: ' + '; '.join(err))
raise SystemExit(1 if err else 0)
