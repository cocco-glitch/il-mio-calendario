"""U-173: si potevano creare due categorie o due preset con lo stesso nome (nel menu dell'evento le categorie non si distinguevano,
e due preset omonimi risultavano «attivi» insieme); un preset eliminato restava il preset «attivo» nelle impostazioni.
Ora: una categoria nuova o rinominata con un nome già usato (maiuscole a parte) non si crea e un avviso dice quale c'è già;
un preset con il nome di un altro (di base o tuo) non si salva e il foglio lo spiega; eliminato il preset attivo, nessuno è attivo.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

NOMI = "() => categorie().map(c => c.nome)"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    prima = pg.evaluate(NOMI)

    # 1. categoria nuova con un nome già usato
    pg.click('.tabbar >> text=Altro'); pg.click('.riga-gruppo >> text=Calendario')
    nuova = pg.locator('input[placeholder="+ Nuova categoria"]'); nuova.wait_for()
    nuova.fill(' studio '); nuova.press('Enter')
    pg.wait_for_function("() => /«Studio» c’è già/.test(document.body.textContent)", timeout=5000)
    ok(pg.evaluate(NOMI) == prima, 'categoria «studio» non creata: c’è già «Studio» (%s)' % pg.evaluate(NOMI))
    nuova.fill('Palestra'); nuova.press('Enter')
    pg.wait_for_function("() => categorie().some(c => c.nome === 'Palestra')", timeout=5000)
    ok(True, 'una categoria con un nome nuovo si crea come prima')

    # 2. categoria rinominata con il nome di un'altra
    voce = pg.locator('.cat-voce', has_text='Palestra')
    # Con il pilota delle impostazioni la riga diventa una voce che apre un foglio. 12/12: il pilota decora DOPO il ridisegno
    # (SetPilota.disegna in un .then): senza attesa il test marcava l'input della riga semplice, che il pilota poi staccava (CI, 30 s).
    try: voce.first.wait_for(timeout=5000); voce.first.click()
    except Exception: pass   # pilota spento: la riga resta com'è
    pg.wait_for_function("() => [...document.querySelectorAll('input[aria-label=\"Nome categoria\"]')].some(i => i.value === 'Palestra' && i.getClientRects().length)")
    pg.evaluate("() => [...document.querySelectorAll('input[aria-label=\"Nome categoria\"]')].find(i => i.value === 'Palestra' && i.getClientRects().length).dataset.prova = '1'")
    campo = pg.locator('input[data-prova="1"]')
    campo.fill('SALUTE'); campo.press('Tab')
    pg.wait_for_function("() => /«Salute» c’è già/.test(document.body.textContent)", timeout=5000)
    ok(pg.evaluate("() => categorie().filter(c => c.nome.toLowerCase() === 'salute').length") == 1, 'rinomina in «SALUTE» rifiutata: resta una sola «Salute»')
    ok(pg.evaluate("() => categorie().some(c => c.nome === 'Palestra')") and campo.input_value() == 'Palestra', 'la categoria rinominata torna a «Palestra», anche nel campo')
    pg.keyboard.press('Escape')

    # 3. preset con un nome già usato, poi uno nuovo, poi eliminato
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.click('.tabbar >> text=Altro'); pg.click('.riga-gruppo >> text=Aspetto')
    pg.locator('details.personalizza > summary').click(); pg.evaluate("document.querySelectorAll('details.pers-gruppo').forEach(d => d.open = true)")
    salva_preset = pg.locator('button', has_text='Salva l\'aspetto attuale come preset')
    salva_preset.scroll_into_view_if_needed(); salva_preset.click()
    pg.locator('input[placeholder^="Nome del preset"]').fill('minimal')
    pg.locator('.foglio-testa button', has_text='Salva').last.click()
    pg.wait_for_function("() => /C’è già un preset «minimal»/.test(document.body.textContent)", timeout=5000)
    ok(pg.evaluate("() => Stato.tutti('preset').length") == 0, 'preset «minimal» non salvato: c’è già «Minimal» di base')
    pg.locator('input[placeholder^="Nome del preset"]').fill('Esami')
    pg.locator('.foglio-testa button', has_text='Salva').last.click()
    pg.wait_for_function("() => Stato.tutti('preset').some(p => p.nome === 'Esami') && imp().preset === 'Esami'", timeout=5000)
    ok(True, 'un preset con un nome nuovo si salva ed è attivo')
    pg.wait_for_selector('details.personalizza')
    if not pg.evaluate("() => document.querySelector('details.personalizza').open"): pg.locator('details.personalizza > summary').click(); pg.evaluate("document.querySelectorAll('details.pers-gruppo').forEach(d => d.open = true)")   # ridisegnata dopo il salvataggio
    chip = pg.locator('button.chip', has_text='Esami'); chip.wait_for()   # ★ diventa un'icona SVG
    ok('attivo' in (chip.get_attribute('class') or ''), 'il chip «Esami» è acceso')
    chip.click(); pg.locator('dialog button', has_text='Elimina preset').click()
    pg.wait_for_function("() => !Stato.tutti('preset').some(p => p.nome === 'Esami')", timeout=5000)
    pg.wait_for_function("() => imp().preset === ''", timeout=5000)
    ok(pg.locator('.preset-schede .attivo, button.chip.attivo:has-text("Esami")').count() == 0, 'eliminato il preset attivo, nessun preset risulta attivo')

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
