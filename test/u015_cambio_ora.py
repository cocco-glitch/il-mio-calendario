"""U-015: cambio d'ora (Europe/Rome, 29/03/2026 e 25/10/2026).
La griglia di Giorno e Settimana metteva gli eventi a ms dalla mezzanotte: il giorno di 23 ore un evento delle 10:00 stava nella
riga delle 9:00, quello di 25 ore nella riga delle 11:00. Trascinare un evento di un giorno attraverso il cambio d'ora aggiungeva
1440 minuti in ms: dalle 10:00 del 28/03 alle 11:00 del 29/03. Ora griglia, trascinamento e «sposta tutta la serie» contano
in minuti d'orologio.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attesa

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

EV = """([id, i, f, rr]) => { Stato.salva({ id, type: 'evento', updatedAt: 0, titolo: 'Lezione ' + id, inizio: i, fine: f, tuttoIlGiorno: false,
  categoriaId: Stato.tutti('categoria')[0]?.id, ...(rr ? { rrule: rr } : {}) }, true); }"""
TOP = "id => { const e = [...document.querySelectorAll('.gr-ev')].find(x => x.textContent.includes('Lezione ' + id)); return e ? parseFloat(e.style.top) : null; }"
ORA = 52   # ORA_PX

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 1280, 'height': 900}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.clock.install(time='2026-03-20T08:00:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    for x in (['pri', '2026-03-29T10:00', '2026-03-29T11:00', ''], ['aut', '2026-10-25T10:00', '2026-10-25T11:00', ''],
              ['sab', '2026-03-28T10:00', '2026-03-28T11:00', ''], ['ser', '2026-03-28T09:00', '2026-03-28T09:30', 'FREQ=WEEKLY']):
        pg.evaluate(EV, x)

    # 1. griglia: le 10:00 stanno nella riga delle 10:00 anche nei giorni di 23 e 25 ore
    for id, g in (('pri', '2026-03-29'), ('aut', '2026-10-25')):
        pg.evaluate("g => vai('cal', 'giorno', daYmd(g))", g)
        pg.wait_for_function(TOP + "", arg=id)
        t = pg.evaluate(TOP, id)
        ok(t == 10 * ORA, '%s: evento delle 10:00 a %s px (atteso %d, la riga delle 10:00)' % (g, t, 10 * ORA))

    # 2. trascinamento vero (mouse) in Settimana: sabato 28/03 10:00 → domenica 29/03, stessa ora
    pg.evaluate("vai('cal', 'settimana', daYmd('2026-03-28'))")
    ev = pg.locator('.gr-ev', has_text='Lezione sab'); ev.wait_for()
    # 19/12 (instabile in CI: «scroll_into_view_if_needed: Element is not attached to the DOM»): un ridisegno della Settimana
    # subito dopo vai() sostituisce il nodo, e scroll_into_view_if_needed (a differenza di click) non riprova da solo.
    # Si ripete solo lo scorrimento sul locator, che ritrova il nodo nuovo; il cambio d'ora resta controllato sotto.
    in_vista = any(attesa(ev.scroll_into_view_if_needed, timeout=3000) for _ in range(3))
    ok(in_vista, 'Settimana: l\'evento di sabato si porta in vista (%s)' % attesa.errore)
    bb = ev.bounding_box(); larg = pg.evaluate("() => document.querySelector('.gr-ev').parentElement.getBoundingClientRect().width")
    x, y = bb['x'] + bb['width'] / 2, bb['y'] + 8
    pg.mouse.move(x, y); pg.mouse.down()
    for k in range(1, 9): pg.mouse.move(x + larg * k / 8, y)
    pg.mouse.up()
    pg.wait_for_function("() => Stato.prendi('sab').inizio !== '2026-03-28T10:00'")
    r = pg.evaluate("[Stato.prendi('sab').inizio, Stato.prendi('sab').fine]")
    ok(r == ['2026-03-29T10:00', '2026-03-29T11:00'], 'trascinato di un giorno oltre il cambio d\'ora: stessa ora (%s)' % r)

    # 3. «Tutta la serie» spostata di un giorno attraverso il cambio d'ora
    pg.evaluate("Serie.sposta(Stato.prendi('ser'), 1440, 1440)")
    r = pg.evaluate("[Stato.prendi('ser').inizio, Stato.prendi('ser').fine]")
    ok(r == ['2026-03-29T09:00', '2026-03-29T09:30'], 'serie spostata di un giorno: stessa ora (%s)' % r)

    # 4. giorno normale invariato
    pg.evaluate(EV, ['nor', '2026-03-20T10:00', '2026-03-20T11:00', ''])
    pg.evaluate("vai('cal', 'giorno', daYmd('2026-03-20'))"); pg.wait_for_function(TOP, arg='nor')
    ok(pg.evaluate(TOP, 'nor') == 10 * ORA, 'giorno normale: le 10:00 restano a %d px' % (10 * ORA))

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
