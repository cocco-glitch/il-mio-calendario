"""Scout D (19/12, SCOUT - 2026-12-19 2, novità 2): gli avvisi coprivano il pulsante principale a 360×780.
«Salva 3 domande e apri» coperto 3,9 s da «Non vedo JSON…» e «Avanti» del quiz coperto 7,9 s da «Risposta registrata · Annulla»
(misura sul ramo prima della correzione, elementFromPoint al centro del pulsante). Le durate erano scelte chiamata per chiamata
(da 2,5 a 20 s). Ora: (1) la zona degli avvisi sale sopra un pulsante pieno visibile, anche quando il pulsante arriva scorrendo;
(2) una regola sola per la durata: 3–6 s senza pulsanti (secondo la lunghezza), 8 s con un pulsante, fisso solo se chiesto;
(3) niente più «Non vedo JSON»: l'anteprima dice già «N domande dal testo, senza AI»."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.join(QUI, '..', 'dist'))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# il pulsante `sel` riceve il tocco al suo centro? (e c'è davvero un avviso a schermo)
COLPITO = """(sel) => { const b = document.querySelector(sel), r = b.getBoundingClientRect();
  const e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return { pulsante: !!e && b.contains(e), avviso: !!document.querySelector('#avvisi .avviso'), top: Math.round(r.top), bottom: Math.round(r.bottom),
    av: [...document.querySelectorAll('#avvisi .avviso')].map(a => { const q = a.getBoundingClientRect(); return [Math.round(q.top), Math.round(q.bottom)]; }) }; }"""
FERMO = "() => !document.getAnimations().some(a => a.playState === 'running')"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': 360, 'height': 780}, is_mobile=True, has_touch=True).new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')

    # 1. Crea quiz dal testo: «Salva N domande e apri» in fondo allo schermo, con un avviso aperto
    pg.evaluate("() => conCrea(() => CreaQuiz.leggero({ titolo: 'Prova avvisi' }))")
    pg.get_by_label('Domande in JSON o testo').wait_for(timeout=15000)
    pg.get_by_placeholder("Nome della materia o dell'esame").fill('Neuroscienze')
    pg.get_by_label('Domande in JSON o testo').fill('Il neurone è la cellula che trasmette i segnali nervosi. La sinapsi è la giunzione tra due neuroni. '
        'Il dendrite riceve i segnali da altri neuroni. La mielina isola gli assoni.')
    pg.locator('.cql-leggi').click()
    pg.wait_for_function("() => /Salva \\d+ domand/.test(document.querySelector('.cql-salva').textContent)", timeout=15000)
    corpo = pg.evaluate("() => document.body.innerText")
    ok('JSON' not in corpo.split('Domande in JSON o testo')[-1] and 'dal testo, senza AI' in corpo, '1. niente «Non vedo JSON»; resta «N domande dal testo, senza AI»')
    pg.evaluate("() => document.querySelector('.cql-salva').scrollIntoView({ block: 'end' })")
    pg.evaluate("() => avviso('Avviso di prova abbastanza lungo da andare su due righe a 360 px di larghezza.')")
    pg.wait_for_function(FERMO)
    r = pg.evaluate(COLPITO, '.cql-salva')
    ok(r['avviso'] and r['pulsante'], '1. «Salva … e apri» riceve il tocco con l\'avviso a schermo %s' % r)
    pg.screenshot(path=os.path.join(os.environ.get('IMC_FOTO', '/tmp'), 'avvisi_liberi_salva.png'))

    # 2. Quiz: «Risposta registrata · Annulla» compare dopo «Verifica»; «Avanti» arriva scorrendo
    pg.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove())")
    pg.locator('.cql-salva').click()
    pg.wait_for_selector('dialog.visore #qz-ans', timeout=15000)
    pg.locator('#qz-ans').fill('neurone')
    pg.get_by_role('button', name='Sicuro').click(); pg.get_by_role('button', name='Verifica').click()
    pg.wait_for_function("() => [...document.querySelectorAll('#avvisi .avviso')].some(a => a.textContent.startsWith('Risposta registrata'))")
    AVANTI = 'dialog.visore .qz-nav .btn:not(.neutro)'   # «Avanti» pieno dopo la risposta; il quiz ridisegna la barra, quindi niente segnaposto
    pg.wait_for_function("(s) => (document.querySelector(s) || {}).textContent?.includes('Avanti')", arg=AVANTI)
    pg.evaluate("(s) => document.querySelector(s).scrollIntoView({ block: 'end' })", AVANTI)
    pg.wait_for_function(FERMO)
    r = pg.evaluate(COLPITO, AVANTI)
    ok(r['avviso'] and r['pulsante'], '2. «Avanti» riceve il tocco con «Risposta registrata · Annulla» a schermo %s' % r)
    pg.screenshot(path=os.path.join(os.environ.get('IMC_FOTO', '/tmp'), 'avvisi_liberi_quiz.png'))
    ann = pg.locator('#avvisi .avviso-azione', has_text='Annulla')
    ok(ann.count() == 1 and ann.bounding_box()['y'] >= 0, '2. «Annulla» resta toccabile, sopra il pulsante')

    # 3. Una regola per la durata, qualunque valore chieda il chiamante
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove()); document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove()); }")
    d = pg.evaluate("""async () => {
      const vita = (testo, ms, az) => new Promise(ok => { const t0 = performance.now(); avviso(testo, ms, undefined, az);
        const el = [...document.querySelectorAll('#avvisi .avviso')].find(a => a.dataset.testo === testo);
        new MutationObserver((m, o) => { if (!el.isConnected) { o.disconnect(); ok(Math.round(performance.now() - t0)); } }).observe(document.getElementById('avvisi'), { childList: true }); });
      const corto = vita('Fatto', 20000), lungo = vita('Piano creato: 3 materie, 24 giorni, ripassi già distribuiti nel calendario fino all\\'esame.', 15000);
      return [await corto, await lungo]; }""")
    ok(2900 <= d[0] <= 3300 and 5800 <= d[1] <= 6300, '3. senza pulsanti 3–6 s secondo il testo, anche se il chiamante chiede 15–20 s: %s ms' % d)
    d = pg.evaluate("""() => new Promise(ok => { const t0 = performance.now(); avviso('Creato: Promemoria', 12000, undefined, [{ testo: 'Apri', fn: () => {} }]);
      const el = document.querySelector('#avvisi .avviso:last-child');
      new MutationObserver((m, o) => { if (!el.isConnected) { o.disconnect(); ok(Math.round(performance.now() - t0)); } }).observe(document.getElementById('avvisi'), { childList: true }); })""")
    ok(7800 <= d <= 8300, '3. con un pulsante 8 s: %s ms' % d)
    pg.evaluate("() => avviso('Avviso fisso di prova', 0)")
    ok(pg.locator('#avvisi .avviso.fisso').count() == 1, '3. un avviso fisso (durata 0) resta finché non si tocca')
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
