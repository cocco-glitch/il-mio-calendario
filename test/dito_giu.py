"""26/12/2026: un salvataggio in sottofondo (sincronizzazione, ripassi, altra finestra) ridisegnava la schermata anche col dito giù: la voce premuta
veniva sostituita e il tocco andava perso. Ora il ridisegno aspetta che si lasci, al massimo 1,5 s.
- T1 il tocco su una voce apre il suo foglio, e la schermata si aggiorna subito dopo; - T2 venti salvataggi in un tocco: un ridisegno solo;
- T3 dito tenuto giù: entro 1,5 s la schermata si aggiorna comunque; - T4 gesto interrotto (pointercancel, touchcancel, fuoco perso, pagina nascosta): subito;
- T5 dito che si sposta (scorrere, trascinare): al rilascio nessuna attesa; - T6 dito su un foglio aperto: la schermata sotto non aspetta;
- T7 un tasto che salva ridisegna subito, come prima. Uso: python3 test/dito_giu.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, attesa
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:300]))
    if not c: err.append(m)
SALVA = "n => { for (let i = 1; i <= n; i++) void Stato.salva({ ...Stato.prendi('ev-1'), titolo: 'Corsa ' + i }); }"
VISTA = "t => [...document.querySelectorAll('.agenda .voce-lista')].some(x => x.textContent.includes(t))"
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(c); pg = c.new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.install(time='2026-11-12T09:00:00+01:00'); pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')
    def prepara():
        pg.evaluate("""async () => { for (let i = 0; i < 4; i++) await Stato.salva({ id: 'ev-' + i, type: 'evento', updatedAt: 0, titolo: 'Palestra ' + i, inizio: '2026-11-1' + (3 + i) + 'T18:00', fine: '2026-11-1' + (3 + i) + 'T19:00', tuttoIlGiorno: false });
          UI.vista = 'agenda'; vai('cal'); }"""); pg.wait_for_selector('.agenda .voce-lista:has-text("Palestra 1")'); pg.clock.run_for(3000)
        pg.evaluate("() => { window.__n = 0; window.__oss?.disconnect(); (window.__oss = new MutationObserver(l => { for (const r of l) for (const x of r.addedNodes) if (x.nodeName === 'MAIN') __n++; })).observe(document.getElementById('app'), { childList: true }); }")
    def giu():
        r = pg.locator('.agenda .voce-lista:has-text("Palestra 1")').bounding_box(); pg.mouse.move(r['x'] + 60, r['y'] + r['height'] / 2); pg.mouse.down()
    stato = lambda t: [pg.evaluate(VISTA, t), pg.evaluate('() => __n')]
    prepara(); giu(); pg.evaluate(SALVA, 1); pg.clock.run_for(200); pg.mouse.up(); r = attesa(lambda: pg.wait_for_selector('.foglio', timeout=3000)); ok(r, 'T1 salvataggio mentre si preme: il tocco apre il foglio')
    pg.clock.run_for(400); r = stato('Corsa 1'); ok(r == [True, 1], 'T1 e la schermata si aggiorna una volta', r); pg.keyboard.press('Escape'); attesa(lambda: pg.wait_for_selector('.foglio', state='detached', timeout=3000))
    prepara(); giu(); pg.evaluate(SALVA, 20); pg.clock.run_for(200); prima = stato('Corsa'); pg.mouse.up(); pg.clock.run_for(400); r = [prima, stato('Corsa 20')]; ok(r == [[False, 0], [True, 1]], 'T2 venti salvataggi in un tocco: niente durante, un ridisegno dopo, con l’ultimo dato', r); pg.keyboard.press('Escape')
    prepara(); giu(); pg.evaluate(SALVA, 1); pg.clock.run_for(1200); prima = stato('Corsa 1'); pg.clock.run_for(400); r = [prima, stato('Corsa 1')]; ok(r == [[False, 0], [True, 1]], 'T3 dito tenuto giù: entro 1,5 s si aggiorna comunque', r)
    pg.evaluate(SALVA, 2); r = stato('Corsa 2'); ok(r == [True, 2], 'T3 e poi non aspetta più, anche se il rilascio non arriva mai', r); pg.mouse.up(); ok(pg.locator('.lungo-voce').count() > 0, 'T3 e il menu del «tieni premuto» si è aperto'); pg.keyboard.press('Escape'); pg.clock.run_for(500)
    for nome, js in (('pointercancel', "document.dispatchEvent(new Event('pointercancel', { bubbles: true }))"), ('touchcancel', "document.dispatchEvent(new Event('touchcancel', { bubbles: true }))"), ('fuoco perso', "dispatchEvent(new Event('blur'))"), ('pagina nascosta', "document.dispatchEvent(new Event('visibilitychange', { bubbles: true }))")):
        prepara(); giu(); pg.evaluate(SALVA, 1); prima = stato('Corsa 1'); pg.evaluate('() => { %s; }' % js); pg.clock.run_for(20); r = [prima, stato('Corsa 1')]; ok(r == [[False, 0], [True, 1]], 'T4 %s: si aggiorna subito' % nome, r); pg.mouse.up(); pg.keyboard.press('Escape')
    prepara(); giu(); pg.evaluate(SALVA, 1); pg.mouse.move(100, 60, steps=4); pg.mouse.up(); pg.clock.run_for(20); r = stato('Corsa 1'); ok(r == [True, 1], 'T5 dito spostato: al rilascio nessuna attesa', r)
    prepara(); pg.evaluate("() => { foglio({ titolo: 'Prova', corpo: h('p.zz', null, 'testo') }); }"); q = pg.locator('.zz').bounding_box(); pg.mouse.move(q['x'] + 5, q['y'] + 5); pg.mouse.down(); pg.evaluate(SALVA, 1); r = stato('Corsa 1'); ok(r == [True, 1], 'T6 dito su un foglio: sotto si aggiorna subito', r); pg.mouse.up(); pg.keyboard.press('Escape')
    prepara(); pg.evaluate("() => document.querySelector('main').prepend(h('button.zz', { onclick: () => { void Stato.salva({ ...Stato.prendi('ev-1'), titolo: 'Corsa 1' }); } }, 'Salva'))")
    pg.click('.zz'); r = stato('Corsa 1'); pg.clock.run_for(2000); r = [r, stato('Corsa 1')]; ok(r == [[True, 1], [True, 1]], 'T7 un tasto che salva ridisegna subito, e una volta sola', r); b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
