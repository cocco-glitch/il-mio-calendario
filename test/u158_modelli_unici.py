"""U-158 (⭐ allineamento: niente doppioni): «Seleziona» degli Appunti aveva due modelli propri (Formula, Definizione), separati
dall'elenco dei modelli dell'appunto nuovo. Ora l'elenco è uno solo (8 modelli) e sta nella riga piegata «Modello: …» (⭐ menu:
8 chip in fila erano più di 5 azioni dello stesso livello), con tutorial «apmodello»; «Seleziona» serve solo a scegliere gli appunti.
Insieme: «Problemi tecnici» passa da aiuti.js a backup.js (non è un aiuto) e deve aprirsi come prima.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attesa

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# in Chromium il contenuto di un details chiuso ha ancora rettangoli (content-visibility): conta solo fuori dai details chiusi
VISIBILI = "() => [...document.querySelectorAll('.appunto-modelli .chip')].filter(c => c.getClientRects().length && !c.closest('details:not([open]) > :not(summary)')).length"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    ctx.add_init_script("window.__aiutiAuto = true")
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { imp().aiutiVisti = ['adesso', 'oggipiega', 'pianoazioni', 'barra', 'modoesame', 'ripianifica', 'claude-legge', 'lungoappunto', 'lungopiu', 'apstrumenti']; }")
    pg.locator('.tabbar button', has_text='Appunti').click()
    pg.get_by_role('button', name='Nuovo appunto', exact=True).click(); pg.wait_for_selector('.appunto-modelli > summary')

    # 1. tutorial al primo uso sulla riga dei modelli
    try:
        ok(attesa(lambda: pg.wait_for_function("() => [...document.querySelectorAll('.aiuto')].some(a => /modello della pagina/.test(a.textContent))", timeout=10000)), 'al primo appunto nuovo il tutorial indica la riga «Modello»')
        pg.locator('.aiuto[data-aiuto="apmodello"] button', has_text='Ho capito').click()
    except Exception:
        ok(False, 'al primo appunto nuovo il tutorial indica la riga «Modello» (nessun fumetto)')

    # 2. riga chiusa: nessun chip in vista; aperta: gli 8 modelli, compresi Formula e Definizione
    s0 = pg.locator('.appunto-modelli > summary').inner_text()
    ok(s0 == 'Modello: Vuoto' and pg.evaluate(VISIBILI) == 0, 'riga chiusa «Modello: Vuoto», nessun chip in vista (%r, %d)' % (s0, pg.evaluate(VISIBILI)))
    pg.click('.appunto-modelli > summary')
    nomi = pg.locator('.appunto-modelli .chip').all_inner_texts()
    ok(pg.evaluate(VISIBILI) == 8 and 'Formula' in nomi and 'Definizione' in nomi, 'aperta: 8 modelli, con Formula e Definizione (%s)' % nomi)
    fuori = pg.evaluate("() => [...document.querySelectorAll('.appunto-modelli *')].filter(e => e.getClientRects().length && e.getBoundingClientRect().right > innerWidth + .5).length")
    ok(fuori == 0, 'a 360 px nessun modello oltre il bordo (%d)' % fuori)
    pg.locator('.appunto-modelli .chip', has_text='Formula').click()
    ok('# Simboli' in pg.input_value('.appunto-testo') and pg.locator('.appunto-modelli > summary').inner_text() == 'Modello: Formula'
       and not pg.evaluate("() => document.querySelector('.appunto-modelli').open"), 'scelto Formula: testo del modello, riga richiusa con il nome')
    pg.click('.visore-testa button:has-text("Chiudi")')

    # 3. «Seleziona»: solo la scelta degli appunti
    pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo, .dialogo-sfondo').forEach(e => e.remove())")
    pg.click('.ap-comandi .tendina-btn'); pg.click('.tendina-menu button:has-text("Seleziona")'); pg.wait_for_selector('.ripasso-misura')   # 14/12: «Seleziona» nel ⋯ degli Appunti
    ok(pg.locator('.ripasso-misura .chip').count() == 0, '«Seleziona» non ha più modelli propri')
    pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo, .dialogo-sfondo').forEach(e => e.remove())")

    # 4. «Problemi tecnici» dal nuovo chunk
    pg.click('.tabbar >> text=Altro')
    pg.locator('button', has_text='Problemi tecnici').click()
    pg.wait_for_selector('.registro-anteprima')
    # 16/12 R6a: il foglio passa in uso.js e aggiunge la riga del registro d'uso (Esporta l'uso, Svuota l'uso)
    ok(pg.locator('.registro-azioni').first.locator('button').count() == 4 and pg.locator('.uso-riga').count() == 1, '«Problemi tecnici» si apre da uso.js con le 4 azioni + la riga del registro d\'uso')

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
