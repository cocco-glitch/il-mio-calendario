"""U-145 (09/12): nel Calendario il titolo del periodo tornava a oggi, doppione del tasto «Oggi»; l'Agenda si chiamava solo
«Agenda» (senza dire da quando parte) e non c'era modo di andare a una data. Ora il titolo apre il calendario del sistema
(input data) per saltare a un giorno, in tutte le viste; l'Agenda dice «Da oggi» o «Dal 15 mar»; «Oggi» resta l'unico
modo di tornare a oggi. A 360 px la barra non scorre di lato."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def titolo(pg): return pg.locator('.cal-titolo').inner_text().strip()
def salta(pg, d):
    pg.locator('.cal-titolo').click(); pg.wait_for_selector('.cal-salta', state='attached')   # l'input data nasce al tocco
    pg.evaluate("(d) => { const i = document.querySelector('.cal-salta'); i.value = d; i.dispatchEvent(new Event('change', { bubbles: true })); }", d)
    pg.wait_for_function("(d) => ymd(UI.data) === d && !document.querySelector('.cal-salta')", arg=d)   # il ridisegno toglie l'input

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800})
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => vai('cal', 'agenda', oggi())"); pg.wait_for_selector('.cal-titolo')
    ok(titolo(pg) == 'Da oggi' and not pg.locator('.cal-nav .btn-testo', has_text='Oggi').count(), 'Agenda da oggi: «Da oggi», niente tasto «Oggi» (%s)' % titolo(pg))
    salta(pg, '2027-03-15')
    ok(pg.evaluate("() => ymd(UI.data)") == '2027-03-15' and titolo(pg) == 'Dal 15 mar', 'il selettore porta l’Agenda al 15 marzo e il titolo lo dice (%s)' % titolo(pg))
    pg.locator('.cal-titolo').click(); pg.wait_for_selector('.cal-salta', state='attached')
    ok(pg.evaluate("() => ymd(UI.data)") == '2027-03-15' and pg.evaluate("() => document.querySelectorAll('.cal-salta').length") == 1, 'toccare il titolo non torna più a oggi (doppione tolto) e apre un solo selettore')
    larga = pg.evaluate("() => { const b = document.querySelector('.cal-barra'); return b.scrollWidth > b.clientWidth + 1 || document.documentElement.scrollWidth > innerWidth + 1; }")
    ok(not larga, 'a 360 px la barra non scorre di lato')
    pg.locator('.cal-barra .segmenti button', has_text='Mese').click(); pg.wait_for_selector('.cal-barra .segmenti button.attivo:has-text("Mese")')
    salta(pg, '2027-07-04')
    ok(titolo(pg).lower().startswith('luglio 2027'), 'anche nel Mese il titolo salta alla data scelta (%s)' % titolo(pg))
    pg.locator('.cal-nav .btn-testo', has_text='Oggi').click(); pg.wait_for_function("() => stessoGiorno(UI.data, oggi()) && !document.querySelector('.cal-nav .btn-testo')")
    ok(pg.evaluate("() => stessoGiorno(UI.data, oggi())"), '«Oggi» riporta a oggi (invariato)')
    ok(pg.locator('.cal-titolo').get_attribute('title') == 'Vai a una data', 'il titolo dice cosa fa (title e aria-label)')
    b.close()

print('U-145: %d controlli falliti' % len(err) if err else 'TUTTO OK U-145')
raise SystemExit(1 if err else 0)
