"""U-073 I4: il foglio di una scheda ha un solo «Inizia il quiz» al posto di «Apri il quiz» + «🧩 Quiz nell'app» (+ esercizi,
domande AI): con le domande locali parte il quiz dell'app senza Google, con una scheda solo su Drive il quiz HTML di Drive.
Le varianti stanno nel tocco prolungato e nel ⋯ accanto (regola ⭐: mai solo nel tocco prolungato); azioni visibili ≤ 5.
"""
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, classico

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

APRI = "sk => { const t = trovaScheda(sk); apriScheda(t.pk, t.m, t.micro, t.s); }"
AZIONI = "() => [...document.querySelectorAll('.foglio .modulo > .bottoni > button')].map(b => b.textContent.trim())"

def chiudi_tutto(pg):
    pg.evaluate("() => document.querySelectorAll('.tendina-menu, .menu-lungo-sfondo, .foglio, dialog[open]').forEach(d => { try { d.close && d.close(); } catch (_) {} d.remove(); })")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = classico(b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome'))
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.set_default_timeout(8000); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("!!trovaScheda('C-3.1.1-1') && !!trovaScheda('C-1.1.1-1')")
    pg.evaluate("() => { window.__login = 0; Drive.login = () => { window.__login++; }; }")

    # 1. scheda nella banca pubblicata: un solo «Inizia il quiz», ⋯ con le varianti, quiz nell'app senza Google
    pg.evaluate(APRI, 'C-3.1.1-1'); pg.wait_for_selector('.foglio .modulo > .bottoni')
    az = pg.evaluate(AZIONI)
    ok(len(az) <= 5, 'azioni visibili ≤ 5 (regola ⭐ del menu): %s' % az)
    ok(sum('Inizia il quiz' in x for x in az) == 1 and not any(x in ('Apri il quiz', "🧩 Quiz nell'app") for x in az), 'un solo «Inizia il quiz», niente doppioni: %s' % az)
    ok(pg.locator('.foglio .scheda-quiz.ha-lungo').count() == 1, '«Inizia il quiz» ha il tocco prolungato')
    pg.wait_for_function("document.getAnimations().every(a => a.playState !== 'running')"); pg.screenshot(path='test/u073-scheda-360.png')
    pg.locator('.foglio .tendina-btn[aria-label="Altri modi di fare il quiz"]').click()
    voci = pg.locator('.tendina-menu [role=menuitem]').all_text_contents()
    ok(any("Quiz nell'app" in v for v in voci) and any('Quiz originale su Drive' in v for v in voci), '⋯: quiz nell\'app e originale su Drive (%s)' % voci)
    pg.keyboard.press('Escape'); chiudi_tutto(pg)
    pg.evaluate(APRI, 'C-3.1.1-1'); pg.wait_for_selector('.foglio .scheda-quiz')
    pg.locator('.foglio .scheda-quiz').dispatch_event('contextmenu'); t_lungo = pg.evaluate('performance.now()')
    lv = pg.get_by_role('menuitem').all_text_contents()
    ok(any('Quiz originale su Drive' in v for v in lv), 'tocco prolungato: stesse voci del ⋯ (%s)' % lv)
    chiudi_tutto(pg)
    # 2. scheda che esiste solo come quiz HTML su Drive (step 1): ripiego sul quiz di Drive, che chiede Google
    pg.evaluate(APRI, 'C-1.1.1-1')
    sk1 = pg.locator('.foglio', has_text='1.1.1 · scheda').locator('.scheda-quiz'); sk1.wait_for()
    # lungo() ignora per 500 ms il clic che segue un tocco prolungato (src/08-lungo.ts:11): si clicca dopo
    pg.wait_for_function('t => performance.now() - t > 520', arg=t_lungo)
    sk1.click(); pg.wait_for_function('window.__login > 0')
    ok(pg.evaluate('window.__login') == 1, 'scheda solo su Drive: si chiede l\'accesso a Google (quiz HTML)')
    ok(pg.locator('dialog.visore[open] .qz-app').count() == 0, 'scheda solo su Drive: nessun quiz vuoto nell\'app')
    chiudi_tutto(pg)
    pg.evaluate(APRI, 'C-3.1.1-1'); pg.wait_for_selector('.foglio .scheda-quiz')
    pg.locator('.foglio .scheda-quiz').click()
    try: pg.wait_for_selector('dialog.visore[open] .qz-app button', timeout=8000)
    except Exception: pass
    ok(pg.locator('dialog.visore[open] .qz-app button').count() >= 1, 'domande in banca: «Inizia il quiz» apre il quiz dell\'app')
    ok(pg.evaluate('window.__login') == 1 and pg.locator('dialog.visore[open] iframe').count() == 0, 'senza Google (nessuna richiesta in più) e senza quiz HTML')

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
