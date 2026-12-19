"""F4 della fusione (14/12, B19): «In una frase: perché è giusta?» dopo una risposta giusta, su circa 1 domanda su 5 (scelta fissa
dall'impronta della domanda). Il riquadro (chunk quiz-perche.js, caricato al primo bisogno) chiede il meccanismo, poi mostra il tuo
perché accanto alla spiegazione e, con un motore AI, un controllo facoltativo (ruolo micro). Dopo una risposta sbagliata o con
«Salta» non compare. Domande di due materie (fisiologia in italiano, fisica in inglese), 360 px."""
import json
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

BASI = [('Quale ione esce dalla cellula con la pompa sodio-potassio?', ['Sodio', 'Potassio', 'Calcio', 'Cloro'], 'La pompa porta fuori 3 ioni sodio per ciclo.'),
        ('Which quantity is conserved in an elastic collision?', ['Kinetic energy', 'Temperature', 'Pressure', 'Volume'], 'Elastic collisions conserve kinetic energy and momentum.')]
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', bypass_csp=True)
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); perr = []; chunk = []
    pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.on('request', lambda r: chunk.append(r.url) if 'quiz-perche.js' in r.url else None)
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => (!!Studio.pkPiano() && Studio.pkStep().length >= 3)")
    # ids con e senza «perché»: la scelta viene dall'impronta (Carte.hash) dell'id
    ids = pg.evaluate("() => { const si = [], no = []; for (let i = 0; i < 200 && (si.length < 2 || no.length < 1); i++) { const id = 'pq-' + i; (parseInt(Carte.hash(id), 36) % 5 === 0 ? si : no).push(id); } return { si, no }; }")
    dom = [dict(id=ids['si'][0], **{'q': BASI[0][0], 'o': BASI[0][1], 'e': BASI[0][2]}), dict(id=ids['si'][1], **{'q': BASI[1][0], 'o': BASI[1][1], 'e': BASI[1][2]}),
           dict(id=ids['no'][0], **{'q': BASI[0][0] + ' (bis)', 'o': BASI[0][1], 'e': BASI[0][2]})]
    for d in dom: d.update({'sk': 'C-3.1.1-1', 't': 'mcq', 'lv': 'Sbarramento'})
    pg.evaluate("""async (dd) => { localStorage.setItem('imc-quiz-modo', 'esercizio'); Dominio.senzaAI = () => false; IA.testo = async (m, r) => { window.__ai = [m[0].content, r]; return { testo: 'Hai colto il meccanismo: manca solo il rapporto 3:2.' }; };
      Banca.scheda = async () => ({ domande: dd, immagini: {}, fonte: 'banca', focus: '' }); const t = trovaScheda('C-3.1.1-1'); await QuizApp.apri(t.pk, t.m, t.micro, t.s); }""", dom)
    pg.wait_for_selector('.qz-opz-b')
    def rispondi(giusta):
        if pg.locator('[data-cert="3"]').count(): pg.locator('[data-cert="3"]').first.click()
        testi = pg.locator('.qz-opz-b').all_inner_texts()
        bersaglio = [i for i, t in enumerate(testi) if (dom_corr in t) == giusta][0]
        pg.locator('.qz-opz-b').nth(bersaglio).click()
        pg.wait_for_selector('#qz-why')
    def avanti():
        pg.locator('[data-az="avanti"]').click(); pg.wait_for_selector('.qz-opz-b:not([disabled])')
    trovate = []
    for k in range(3):
        txt = pg.inner_text('body')
        d = dom[2] if '(bis)' in txt else dom[1] if BASI[1][0] in txt else dom[0]
        trovate.append(d['id'])
        dom_corr = d['o'][0]
        if d['id'] == ids['si'][0]:
            ok(not chunk, 'prima della risposta: quiz-perche.js non caricato')
            rispondi(True)
            pg.wait_for_selector('#qz-perche')
            ok(len(chunk) == 1, 'risposta giusta su una domanda scelta: il riquadro arriva (chunk caricato al primo bisogno)')
            pg.locator('[data-az="pq"]').click()
            ok(pg.locator('#qz-perche').count() == 1 and 'Scrivi prima' in pg.inner_text('#avvisi'), 'Confronta a casella vuota: chiede di scrivere')
            pg.fill('#qz-perche', 'La pompa usa ATP per portare fuori il sodio contro gradiente')
            pg.locator('[data-az="pq"]').click()
            pg.wait_for_selector('.qz-elabora:has-text("Il tuo perché")')
            t = pg.inner_text('.qz-elabora')
            ok('contro gradiente' in t and 'porta fuori 3 ioni sodio' in t, 'il tuo perché accanto alla spiegazione')
            pg.locator('[data-az="pqai"]').click()
            pg.wait_for_selector('.qz-elabora:has-text("Controllo AI")')
            ai = pg.evaluate("window.__ai")
            ok(ai[1] == 'micro' and 'contro gradiente' in ai[0] and 'Risposta corretta: Sodio' in ai[0], 'controllo AI: ruolo micro, con il perché e la risposta giusta')
            ok('rapporto 3:2' in pg.inner_text('.qz-elabora'), 'la risposta dell\'AI si vede')
            larga = pg.evaluate("() => document.documentElement.scrollWidth")
            ok(larga <= 360, '360 px senza scorrimento (%d)' % larga)
        elif d['id'] == ids['si'][1]:
            rispondi(False)
            ok(pg.locator('#qz-perche, .qz-elabora').count() == 0, 'risposta sbagliata (fisica): niente riquadro')
        else:
            rispondi(True)
            ok(pg.locator('#qz-perche, .qz-elabora').count() == 0, 'domanda non scelta: niente riquadro anche se giusta')
        if k < 2: avanti()
    ok(sorted(trovate) == sorted(x['id'] for x in dom), 'tutte e 3 le domande provate')
    ok(not perr, 'nessun errore in pagina (%s)' % perr[:2])
    b.close()
srv.shutdown()
print('\nFALLITI %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
