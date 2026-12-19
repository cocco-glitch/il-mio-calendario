"""U-056 (R9): riga di studio a 360 px. Nel Piano spunta + testo + «Studia» «Quiz» «Sposta» in fila lasciavano al testo 3 px;
in Oggi e nell'Agenda le azioni stavano in fila sotto ogni riga (nell'Agenda 142 «Quiz»); nel Piano il tocco su una voce senza
schede non faceva niente. Ora (scelte dell'utente, 08/12, opzione A): un ⋯ visibile accanto alla riga e il tocco prolungato aprono
la STESSA lista (`MenuLungo.voce`, ≤ 6 voci): Studia · Quiz · Sposta · Avvia timer · Flashcard dello step · Appunto.
A) Piano, 360 px, proprietario, rete chiusa, orologio 16/11: testo ≥ 140 px, niente pulsanti in fila, ⋯ ≥ 40 px con le voci attese,
   tocco prolungato = stesse voci, «Sposta» dal ⋯ apre il foglio, tocco normale apre ancora lo step.
B) Piano: voce senza schede (Chi 4.2): il tocco apre il menu (prima tocco morto), senza «Studia».
C) Calendario › Agenda, oggi (dal 19/12 le righe di studio non sono più in Oggi): ⋯ e tocco prolungato uguali, niente «Inizia a studiare»/«Quiz» in fila. D) Agenda: nessun «Quiz» in fila."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, classico, attesa

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

VOCI_TENDINA = "() => [...document.querySelectorAll('.tendina-menu [role=menuitem]')].map(b => b.textContent.trim())"
VOCI_LUNGO = "() => [...document.querySelectorAll('.lungo-menu .lungo-t')].map(b => b.textContent.trim())"
ATTESE = ['Studia', 'Quiz', 'Sposta', 'Avvia timer']

def chiudi_menu(pg):
    pg.keyboard.press('Escape')
    pg.wait_for_function("() => !document.querySelector('.tendina-menu') && !document.querySelector('.lungo-sfondo:not(.esce)')", timeout=3000)

def tendina(pg, btn):
    btn.click(); pg.wait_for_selector('.tendina-menu')
    v = pg.evaluate(VOCI_TENDINA); chiudi_menu(pg); return v

def lungo(pg, el):
    el.click(button='right'); pg.wait_for_selector('.lungo-menu')
    v = pg.evaluate(VOCI_LUNGO); chiudi_menu(pg)
    pg.wait_for_function('() => performance.now() - lungoAppena > 520')   # lungo() ignora i clic nei 500 ms dopo l'apertura
    return v

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = classico(b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'))
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)))
    pg.clock.install(time='2026-11-16T10:00:00+01:00')   # piano del sito: oggi Chi 3.2 e Bio 3.2 (con schede); il 23/11 Chi 4.2 (senza schede)
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => Studio.pkStep().length >= 3 && Studio.pkPiani().length >= 1", timeout=20000)

    # A) Piano
    pg.evaluate("vaiStudio('piano')"); pg.wait_for_selector('#piano-oggi')
    righe = pg.locator('#piano-oggi .voce-lista.task')
    larg = pg.evaluate("[...document.querySelectorAll('#piano-oggi .voce-lista.task > .voce-corpo')].map(e => Math.round(e.getBoundingClientRect().width))")
    ok(len(larg) == 2 and min(larg) >= 140, 'A: testo delle righe di oggi ≥ 140 px a 360 px (%s; prima 3)' % larg)
    ok(pg.locator('#piano-oggi .voce-lista.task > .btn-testo').count() == 0, 'A: niente «Studia» «Quiz» «Sposta» in fila')
    menu = righe.first.locator('.st-azioni')
    dim = menu.bounding_box() if menu.count() else None
    ok(menu.count() == 1 and dim['width'] >= 40 and dim['height'] >= 40, 'A: ⋯ visibile accanto alla riga, ≥ 40 px (%s)' % dim)
    ok((menu.get_attribute('aria-label') or '').startswith('Azioni: '), 'A: il ⋯ ha un nome per i lettori di schermo (%s)' % menu.get_attribute('aria-label'))
    vt = tendina(pg, menu)
    ok(vt[:4] == ATTESE and len(vt) <= 6 and any(x.startswith('Nuovo appunto') or x.startswith('Appunto:') for x in vt),
       'A: il ⋯ ha Studia · Quiz · Sposta · Avvia timer (… Appunto), al massimo 6 (%s)' % vt)
    ok('Apri' not in ' '.join(vt) and 'Errori' not in ' '.join(vt), 'A: niente «Apri» (lo fa il tocco) né «Errori di questo step»')
    vl = lungo(pg, righe.first.locator('> .voce-corpo'))
    ok(vl == vt, 'A: il tocco prolungato ha le stesse voci del ⋯ (%s)' % vl)
    menu.click(); pg.locator('.tendina-menu').get_by_role('menuitem', name='Sposta').click()
    pg.wait_for_selector('.foglio-sfondo .foglio')
    ok('Sposta' in pg.inner_text('.foglio-sfondo'), 'A: «Sposta» dal ⋯ apre il foglio per spostare lo step')
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.foglio-sfondo')", timeout=3000)
    righe.first.locator('> .voce-corpo').click()
    ok(attesa(lambda: pg.wait_for_function("() => UI.studioSub === 'C3.2'", timeout=3000)), 'A: il tocco normale sul titolo apre ancora lo step (C3.2)')

    # B) voce senza schede: il tocco apre il menu
    pg.evaluate("vaiStudio('piano')"); pg.wait_for_selector('#piano-oggi')
    r = pg.locator('.agenda-giorno .voce-lista.task', has_text='4.2 ·').filter(has=pg.locator('.voce-titolo', has_text='Sali')).first
    r.scroll_into_view_if_needed()
    ok(pg.evaluate("!Studio.trovaSotto('C4.2')"), 'B: Chi 4.2 non ha schede nei pacchetti (precondizione)')
    r.locator('> .voce-corpo').click()
    pg.wait_for_selector('.tendina-menu', timeout=3000)
    vb = pg.evaluate(VOCI_TENDINA); chiudi_menu(pg)
    ok(vb[:3] == ['Quiz', 'Sposta', 'Avvia timer'] and 'Studia' not in vb, 'B: il tocco su una voce senza schede apre il menu, senza «Studia» (%s)' % vb)
    ok(pg.evaluate("UI.studioSub") is None, 'B: e non apre uno step inesistente')

    # C) le righe di studio di oggi nel Calendario › Agenda (19/12: Oggi ha solo tessere, «Adesso» e l'Agenda di oggi)
    pg.evaluate("vai('oggi')"); pg.wait_for_selector('main .og-riepilogo')
    ok(pg.locator('main .riga-azioni').count() == 0, 'C: Oggi non ha più righe di studio con ⋯')
    pg.evaluate("vai('cal', 'agenda', oggi())"); card = pg.locator('main .agenda-giorno.oggi'); card.wait_for()
    ok(card.locator('.btn-testo', has_text='Inizia a studiare').count() == 0 and card.get_by_role('button', name='Quiz', exact=True).count() == 0,
       'C: nelle righe di oggi niente «Inizia a studiare»/«Quiz» in fila')
    rc = card.locator('.riga-azioni').first
    vc = tendina(pg, rc.locator('.st-azioni'))
    ok(vc[:4] == ATTESE, 'C: il ⋯ delle righe di oggi ha le stesse azioni del Piano, «Sposta» compreso (%s)' % vc)
    ok(lungo(pg, rc.locator('> .voce-lista')) == vc, 'C: tocco prolungato = ⋯')
    # 19/12: nell'Agenda la colonna della data toglie ~50 px; la riga deve occupare tutta la sua colonna, meno il ⋯
    w = pg.evaluate("""(() => { const r = document.querySelector('main .agenda-giorno.oggi .riga-azioni'), v = r.querySelector(':scope > .voce-lista'), a = r.querySelector('.st-azioni');
      return [Math.round(v.getBoundingClientRect().width), Math.round(r.getBoundingClientRect().width - a.getBoundingClientRect().width)]; })()""")
    ok(w[0] >= 180 and w[0] >= w[1] - 12, 'C: la riga resta larga (%d px su %d disponibili)' % (w[0], w[1]))

    # D) Agenda
    pg.evaluate("vai('cal', 'agenda')"); pg.wait_for_selector('main .agenda-voci .riga-azioni')
    n = pg.evaluate("[...document.querySelectorAll('main button')].filter(b => ['Quiz', 'Inizia a studiare', '▶ Timer'].includes(b.textContent.trim())).length")
    ok(n == 0, 'D: nell\'Agenda nessun «Quiz»/«Inizia a studiare»/«Timer» in fila (%d)' % n)
    ok(pg.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'niente scorrimento orizzontale a 360 px')
    pg.screenshot(path=os.environ.get('FOTO', 'u056-riga.png')) if '--foto' in sys.argv else None
    ok(not errori, 'nessun errore di pagina (%s)' % errori[:2])
    ctx.close(); b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
