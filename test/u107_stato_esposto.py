"""U-107 (09/12): lo stato selezionato o premuto si vedeva solo col colore. Le schede del Calendario e i filtri dei
Promemoria (role=tab) non avevano aria-selected; i chip della certezza nel quiz (modo neuro) non avevano aria-pressed.
Ora un lettore di schermo sente quale vista è attiva e quale certezza è scelta."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SEL = "(s) => [...document.querySelectorAll(s)].map(b => b.textContent.trim() + '=' + b.getAttribute('aria-selected'))"

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 800}); pg = ctx.new_page()
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'api.xkiro.com', 'api.cohere.com', 'router.requesty.ai']:
        pg.route('https://' + host + '/**', lambda route: route.abort())
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => vai('cal', 'settimana', oggi())"); pg.wait_for_selector('.cal-barra [role=tab]')
    t = pg.evaluate(SEL, '.cal-barra [role=tab]')
    ok(t == ['Giorno=false', 'Settimana=true', 'Mese=false', 'Agenda=false'], 'Calendario: la vista attiva ha aria-selected=true, le altre false (%s)' % t)
    pg.locator('.cal-barra [role=tab]', has_text='Mese').click()
    ok(attesa(lambda: pg.wait_for_function("() => document.querySelector('.cal-barra [role=tab][aria-selected=true]').textContent.trim() === 'Mese'")), 'cambiando vista lo stato segue')
    pg.evaluate("() => vai('task')"); pg.wait_for_selector('[role=tablist] [role=tab]')
    t = pg.evaluate(SEL, '[role=tablist] [role=tab]')
    ok(sum(x.endswith('=true') for x in t) == 1 and all(x.endswith(('=true', '=false')) for x in t), 'Promemoria: un solo filtro selezionato, tutti dichiarati (%s)' % t)
    pg.evaluate("try { localStorage.setItem('imc-quiz-modo','neuro') } catch (e) {}")
    n = pg.evaluate("""async () => { const B = await Banca.carica(3); const out = [];
        for (const m of ['C', 'B', 'F']) { const id = Object.keys(B.schede).find(k => k[0] === m && trovaScheda(k) && B.domande.filter(d => d.sk === k).length >= 6); if (id) out.push(id); }
        for (const id of out) Studio.segna(id, { fatta: true, data: '2026-11-20', punteggio: 70 });
        await caricaMotoreStudio(); return out.length; }""")
    pg.evaluate("ComponiQuiz.avvia({ tipo: 'cumulativo', materie: [], n: 3 })"); pg.wait_for_selector('.qz-cert [data-cert]', timeout=15000)
    a = pg.evaluate("() => [...document.querySelectorAll('.qz-cert [data-cert]')].map(b => b.getAttribute('aria-pressed'))")
    ok(a == ['false', 'false', 'false'], 'quiz neuro: i chip della certezza dichiarano aria-pressed (%s, schede %d)' % (a, n))
    pg.click('.qz-cert [data-cert="2"]')
    pg.wait_for_function("() => document.querySelector('.qz-cert [data-cert=\"2\"]')?.getAttribute('aria-pressed') === 'true'")
    a = pg.evaluate("() => [...document.querySelectorAll('.qz-cert [data-cert]')].map(b => b.getAttribute('aria-pressed'))")
    ok(a == ['false', 'true', 'false'], 'scelta la certezza 2, solo quella è premuta (%s)' % a)
    b.close()

print('U-107: %d controlli falliti' % len(err) if err else 'TUTTO OK U-107')
raise SystemExit(1 if err else 0)
