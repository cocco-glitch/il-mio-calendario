"""U-073 I3: «Simulazione d'esame» dagli ingressi generali (Studio › Esami «Nuova simulazione», tocco prolungato su «Inizia»
in Oggi, menu dell'esame) apre la simulazione nell'app con le domande locali, senza chiedere Google; i file di Drive restano
una seconda scelta nello stesso foglio. Prima questi ingressi aprivano solo l'elenco di Drive (serveGoogle).
"""
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, classico

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FOGLIO = "() => [...document.querySelectorAll('.foglio')].some(f => f.textContent.includes('Inizia la simulazione'))"

def chiudi_fogli(pg):
    pg.evaluate("() => document.querySelectorAll('.foglio, dialog[open]').forEach(d => { try { d.close && d.close(); } catch (_) {} d.remove(); })")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = classico(b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome'))
    chiudi_rete(ctx, forza=True)
    # 19/12 (allineamento 145.3): Wake Lock finto, per contare lo schermo acceso della simulazione in app
    ctx.add_init_script("window.SVEGLIA = { attive: 0 }; Object.defineProperty(navigator, 'wakeLock', { configurable: true, value: { request: async () => { SVEGLIA.attive++; let f = false; return { get released() { return f; }, addEventListener() {}, release: async () => { if (!f) { f = true; SVEGLIA.attive--; } } }; } } });")
    pg = ctx.new_page(); pg.set_default_timeout(8000); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("!!trovaScheda('C-3.1.1-1') && !!trovaScheda('B-3.1.1-1')")
    pg.evaluate("() => { window.__login = 0; Drive.login = () => { window.__login++; }; Studio.segna('C-3.1.1-1', { fatta: true }); Studio.segna('B-3.1.1-1', { fatta: true }); }")

    # 1. Studio › Esami › «Nuova simulazione»
    pg.evaluate("UI.studioVista = 'esami'; UI.studioSub = null; vai('studio')"); pg.wait_for_selector('[data-sez=esami] .simulazioni')   # 19/12: card «Esami e simulazioni» in Progressi
    pg.locator('button', has_text='Nuova simulazione').first.click()
    try: pg.wait_for_function(FOGLIO, timeout=5000)
    except Exception: pass
    ok(pg.evaluate(FOGLIO), 'Studio › Esami: «Nuova simulazione» apre la simulazione nell\'app')
    ok(pg.evaluate('window.__login') == 0, 'nessuna richiesta di accesso a Google')
    ok(pg.locator('.foglio button', has_text='Accedi a Google per le simulazioni su Drive').count() == 0 and pg.locator('.misto-drive').count() == 0, '18/12: niente più simulazioni da Drive nel foglio')
    if pg.evaluate(FOGLIO):
        t = pg.inner_text('.foglio')
        ok('domani la revisione' not in t, 'senza piano non si promette la revisione del giorno dopo')
        ok(pg.locator('.foglio input[aria-label="Minuti a disposizione"]').count() == 1, 'minuti a scelta')
        pg.wait_for_function("[...document.querySelectorAll('.foglio')].every(f => getComputedStyle(f).opacity === '1')"); pg.screenshot(path='test/u073-simulazione-360.png', full_page=True)
        pg.locator('.foglio button', has_text='Inizia la simulazione').click()
        try: pg.wait_for_selector('dialog.visore[open] .qz-domanda', timeout=8000)
        except Exception: pass
        ok(pg.locator('dialog.visore[open] .qz-domanda').count() == 1, 'la simulazione parte nel quiz dell\'app, con le domande locali')
        ok('Simulazione d' in (pg.locator('dialog.visore[open] .qz-occhiello').first.text_content() or ''), 'occhiello «Simulazione d\'esame»')
        ok(pg.locator('dialog.visore[open] iframe').count() == 0 and pg.evaluate('window.__login') == 0, 'niente Drive, niente Google')
        # 19/12 (allineamento 145.3): come faceva quella da Drive, la simulazione a tempo tiene lo schermo acceso finché è aperta
        try: pg.wait_for_function('SVEGLIA.attive === 1', timeout=3000)
        except Exception: pass
        ok(pg.evaluate('SVEGLIA.attive') == 1, 'simulazione a tempo: schermo acceso (%s)' % pg.evaluate('SVEGLIA.attive'))
        pg.locator('dialog.visore[open] .visore-testa button', has_text='Chiudi').first.click()
        conf = pg.locator('.foglio button, dialog[open] button', has_text='Esci')
        if conf.count(): conf.first.click()
        try: pg.wait_for_function('SVEGLIA.attive === 0', timeout=3000)
        except Exception: pass
        ok(pg.evaluate('SVEGLIA.attive') == 0 and pg.locator('dialog.visore[open] .qz-domanda').count() == 0, 'chiusa la simulazione, schermo rilasciato (%s)' % pg.evaluate('SVEGLIA.attive'))
    chiudi_fogli(pg)

    # 2. Menu dell'esame (MenuLungo.esame) e tocco prolungato su «Inizia» in Oggi: stessa simulazione nell'app
    pg.evaluate("() => { const v = MenuLungo.esame().find(x => x && /Simulazione/.test(x.t)); v.f(); }")
    try: pg.wait_for_function(FOGLIO, timeout=5000)
    except Exception: pass
    ok(pg.evaluate(FOGLIO) and pg.evaluate('window.__login') == 0, 'menu dell\'esame: simulazione nell\'app senza Google')
    chiudi_fogli(pg)
    pg.evaluate("vai('oggi')"); pg.wait_for_selector('.adesso .bottoni button')
    pg.locator('.adesso .bottoni button').first.dispatch_event('contextmenu')
    pg.wait_for_function("performance.now() - lungoAppena > 500")   # lungo() scarta il clic che segue di poco il tocco prolungato
    pg.get_by_role('menuitem', name="Simulazione d'esame").click()
    try: pg.wait_for_function(FOGLIO, timeout=5000)
    except Exception: pass
    ok(pg.evaluate(FOGLIO) and pg.evaluate('window.__login') == 0, 'Oggi, tocco prolungato su «Inizia»: simulazione nell\'app senza Google')

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
