"""24/12/2026: con la rete lenta un secondo tocco impaziente, mentre il file della funzione arriva, non apre due fogli uguali. 360 px, tocchi veri, i file
dell'app serviti con 0,9 s di ritardo; servizi spenti, dati inventati.
- Preparazione, «Altra durata», Crea, Nuova mappa, Nuova simulazione, Crea piano: due tocchi a 350 ms, un foglio solo, e «Chiudi» torna alla schermata;
- tre chiamate ravvicinate coi file già caricati: un «Crea piano» solo (piano_unico, rosso a caso in CI);
- ciò che si è già scritto non si perde: un foglio con del testo non lascia il posto; due fogli diversi, o lo stesso riaperto dopo, restano possibili.
Uso: python3 test/doppio_tocco.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# il ritardo sta nella pagina: se dormisse chi serve i file (nel filo del test) aspetterebbe anche il secondo tocco, e il test non proverebbe niente
LENTO = """() => { const a = document.head.appendChild; document.head.appendChild = n => n.tagName === 'SCRIPT' ? (setTimeout(() => a.call(document.head, n), 900), n) : a.call(document.head, n); }"""
APERTI = "() => document.querySelectorAll('dialog[open]').length"
CASI = [('Oggi, Preparazione', "() => vai('oggi')", '.og-tessera[aria-label*="preparazione"]'), ('Oggi, «Altra durata»', "() => vai('oggi')", 'main button:has-text("Altra durata")'),
        ('Studio, Crea', "() => vaiStudio('piano')", 'button:has-text("Crea"):not(:has-text("piano"))'), ('Appunti, Nuova mappa', "() => vai('appunti')", '[aria-label="Nuova mappa"]'),
        ('Progressi, Nuova simulazione', "() => vai('progressi')", 'button:has-text("Nuova simulazione")'), ('Studio, Crea piano', "() => vaiStudio('piano')", 'main button:has-text("Crea piano")')]

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina(js):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
        pg.evaluate("() => { Stato.salva({ id: 'es-1', type: 'esame', updatedAt: 0, nome: 'Biologia', data: ymd(piuGiorni(oggi(), 30)), materie: ['BIO'] }); Stato.salva({ id: 'ap-1', type: 'appunto', updatedAt: 1, titolo: 'Mito', testo: 'x', creato: ymd(piuGiorni(oggi(), -4)) }); }")
        pg.evaluate(js); pg.wait_for_function("() => document.querySelector('main').innerText.length > 40 && document.getAnimations().every(a => a.playState !== 'running')"); pg.evaluate(LENTO); return ctx, pg
    for nome, js, sel in CASI:
        ctx, pg = pagina(js); pg.locator(sel).locator('visible=true').first.wait_for()
        q = pg.evaluate("() => new Promise(f => requestAnimationFrame(() => f()))") or pg.locator(sel).locator('visible=true').first.bounding_box(); x, y = q['x'] + q['width'] / 2, q['y'] + q['height'] / 2
        pg.mouse.click(x, y); t = pg.evaluate('() => performance.now()'); pg.wait_for_function('t => performance.now() - t > 350', arg=t); n0 = pg.evaluate(APERTI); pg.mouse.click(x, y)
        pg.wait_for_selector('dialog[open]'); t = pg.evaluate('() => performance.now()'); pg.wait_for_function('t => performance.now() - t > 1500', arg=t); n = pg.evaluate(APERTI)
        pg.locator('dialog[open]').last.locator('.foglio-testa button').first.click(); pg.wait_for_function("() => document.querySelectorAll('dialog[open]').length < " + str(max(n, 1))); dopo = pg.evaluate(APERTI)
        ok(n0 == 0 and n == 1 and dopo == 0, '%s: due tocchi mentre il file arriva, un foglio (%d), chiuso quello si torna alla schermata (%d)' % (nome, n, dopo)); ctx.close()

    for ms in (150, 350):
        ctx, pg = pagina("() => vai('oggi')"); b = pg.locator('.adesso .studia-ora', has_text='Inizia'); b.wait_for(); q = b.bounding_box(); x, y = q['x'] + q['width'] / 2, q['y'] + q['height'] / 2
        pg.mouse.click(x, y); t = pg.evaluate('() => performance.now()'); pg.wait_for_function('([t, m]) => performance.now() - t > m', arg=[t, ms]); pg.mouse.click(x, y); pg.wait_for_function('t => performance.now() - t > 3000', arg=t); l = pg.evaluate("() => [...document.querySelectorAll('dialog[open] .foglio-titolo')].map(x => x.textContent)")
        ok(l == ['Sessione in corso'], '«Inizia» toccato due volte a %d ms: la sessione, non «Preparazione» nata sotto il dito (%s)' % (ms, l)); ctx.close()

    ctx, pg = pagina("() => vaiStudio('piano')"); pg.evaluate("() => caricaChunk('piano-crea.js', () => typeof PianoCrea !== 'undefined')"); pg.evaluate("() => new Promise(f => { scegliPiano(); setTimeout(scegliPiano, 60); setTimeout(() => { scegliPiano(); setTimeout(f, 300); }, 120); })")
    pg.wait_for_selector('dialog[open] .pai-materia', state='attached'); t = pg.evaluate('() => performance.now()'); pg.wait_for_function('t => performance.now() - t > 1000', arg=t); n = pg.evaluate("() => document.querySelectorAll('dialog[open] .pai-materia').length"); ok(n == 1, 'file già caricati, tre chiamate in 120 ms: un «Crea piano» (%d)' % n); ctx.close()

    ctx, pg = pagina("() => vai('oggi')"); APRI = "t => { window.__chiusi ||= []; const c = h('input', { 'aria-label': 'Nota' }); foglio({ titolo: t, corpo: h('div', null, c), salva: () => true, allaChiusura: () => __chiusi.push(c.value) }); }"
    pg.evaluate(APRI, 'Prova'); pg.locator('dialog[open] input').press_sequentially('testo mio', delay=0); pg.evaluate(APRI, 'Prova'); ok(pg.evaluate("() => [...document.querySelectorAll('dialog[open] input')].map(x => x.value)") == ['testo mio', ''], 'un foglio in cui si è scritto resta, con il suo testo')
    pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.remove())"); pg.evaluate(APRI, 'Uno'); pg.evaluate(APRI, 'Due'); ok(pg.evaluate(APERTI) == 2, 'due fogli diversi restano tutti e due')
    pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.remove()); window.__chiusi = []; }"); pg.evaluate(APRI, 'Tre'); t = pg.evaluate('() => performance.now()'); pg.wait_for_function('t => performance.now() - t > 1100', arg=t); pg.evaluate(APRI, 'Tre'); ok(pg.evaluate(APERTI) == 2 and pg.evaluate('() => __chiusi') == [], 'lo stesso titolo aperto apposta più tardi: resta anche il primo'); ctx.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
