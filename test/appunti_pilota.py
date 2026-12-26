"""D5.4 pilota degli Appunti (dal 19/12 unica forma): barra del testo a 5 pulsanti (✨ Domande con l'AI e 🎙 Lezione audio nel menu ▾,
stessi pulsanti di prima toccati dal menu). La barra della penna a gruppi (cerchio dei colori, penna toccata di nuovo) è passata
nella barra vera (F, 09/12): qui si controlla che il pilota non la rimaneggi. Testo dell'appunto invariato."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)
TESTO = '# Mitocondri\\n- producono ATP\\nChe cosa produce il mitocondrio? :: ATP'
APRI = """() => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove());
  Stato.salva({ id: 'ap-pilota', type: 'appunto', updatedAt: 1, titolo: 'Mitocondri', testo: '%s', creato: '2026-12-01' }, true);
  vai('appunti'); apriAppunto(Stato.prendi('ap-pilota')); }""" % TESTO
VIS = "[...document.querySelectorAll('.appunto-barra > button')].filter(b => b.offsetParent).length"
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    pg = ctx.new_page()
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
    pg.goto(url); pg.wait_for_function("() => typeof Appunti !== 'undefined' && !!document.querySelector('main')")
    pg.evaluate(APRI); pg.wait_for_selector('.appunto-barra'); pg.wait_for_timeout(300)
    ok(pg.evaluate(VIS) == 5, 'la barra del testo è a 5 pulsanti (11/12: ✨ e 🎙 nella ▾ per tutti) (%d)' % pg.evaluate(VIS))
    pg.locator('.appunto-modo button').nth(1).click(); pg.wait_for_selector('.mano-barra')
    ok(pg.locator('.mano-barra .mano-gruppo').count() == 2 and pg.locator('.mano-barra .mp-gruppo').count() == 0, 'la barra della penna è quella a gruppi (F)')
    pg.evaluate("const i = imp(); i.modoAppunti = 'testo'; Stato.salva(i, true)")
    pg.goto(url); pg.wait_for_function("() => typeof OggiPilota !== 'undefined'")
    pg.evaluate(APRI); pg.wait_for_selector('.appunto-barra.mp'); pg.wait_for_timeout(200)
    eti = pg.evaluate("[...document.querySelectorAll('.appunto-barra > button')].filter(b => b.offsetParent).map(b => b.getAttribute('aria-label') || b.title)")
    ok(eti == ['Titolo', 'Punto', 'Domanda :: risposta', 'Lettura', 'Altri strumenti di scrittura'], 'barra del testo a 5: %s' % eti)
    pg.locator('.appunto-barra .tendina-btn').click(); pg.wait_for_timeout(150)
    voci = pg.locator('.tendina-menu button').all_text_contents()
    ok(len(voci) == 8 and 'Domande con l’AI' in voci[0] and 'Lezione audio' in voci[1] and any('Collega una mappa' in v for v in voci), 'il menu ▾ ha ✨ e 🎙 in cima più le 5 voci di prima e «Collega una mappa» (14/12) (%d)' % len(voci))
    pg.locator('.tendina-menu button').nth(1).click(); pg.locator('.dialogo', has_text='Senza la chiave Groq puoi registrare').wait_for()
    ok(pg.locator('.tendina-menu').count() == 0, '«Lezione audio» del menu chiude il menu e avvia la lezione (senza chiave Groq: il menu dice che si può registrare)')
    ok(pg.locator('.dialogo button', has_text='Registra ora').count() == 1, 'senza chiave Groq «Registra ora» c\'è (25/12)'); pg.keyboard.press('Escape'); pg.wait_for_selector('.dialogo', state='detached')
    ok(pg.evaluate("typeof audioAppunto === 'function'"), 'l\'assistente vocale ha la lezione audio dell\'appunto aperto (non tocca più un pulsante nascosto)')
    pg.locator('.appunto-modo button').nth(1).click(); pg.wait_for_selector('.mano-barra .mano-cerchio')
    ok(pg.locator('.mano-barra .mp-gruppo').count() == 0, 'il pilota non rimaneggia più la barra della penna (un solo meccanismo)')
    sorelle = pg.evaluate("""() => { let m = 0; for (const c of document.querySelectorAll('.mano-barra, .mano-barra *'))
      m = Math.max(m, [...c.children].filter(x => x.matches('button, [role=button]') && x.getBoundingClientRect().width).length); return m; }""")
    ok(sorelle <= 5, 'barra della penna: al massimo 5 pulsanti per gruppo (%d)' % sorelle)
    ok(pg.evaluate("(b => b.scrollWidth <= b.clientWidth + 2)(document.querySelector('.mano-barra'))"), 'a 360 px la barra della penna non scorre')
    ok(pg.locator('.mano-colori').count() == 0, 'colori chiusi dietro il cerchio')
    pg.locator('.mano-cerchio').click(); pg.wait_for_timeout(100)
    ok(pg.locator('.mano-colori button.mano-colore').count() == 5, 'il cerchio apre i 5 colori')
    rosso = pg.evaluate("document.querySelectorAll('.mano-colori button.mano-colore')[2].style.background")
    pg.locator('.mano-colori button.mano-colore').nth(2).click(); pg.wait_for_timeout(100)
    ok(pg.locator('.mano-colori').count() == 0 and pg.evaluate("document.querySelector('.mano-cerchio').style.background") == rosso, 'scelto un colore: si richiude e il cerchio lo mostra')
    ok(not pg.evaluate("!document.querySelector('.mano-opzioni').hidden"), 'opzioni della penna chiuse')
    pg.locator('.mano-attrezzi [aria-label^="Penna"]').click(); pg.wait_for_timeout(100)
    ok(pg.evaluate("!document.querySelector('.mano-opzioni').hidden"), 'penna toccata di nuovo: tipo e spessore')
    pg.locator('[aria-label="Chiudi gli strumenti"]').click(); pg.wait_for_timeout(100)
    att = pg.evaluate("[...document.querySelectorAll('.mano-attrezzi > *')].filter(x => x.getBoundingClientRect().width).length")
    ok(att == 1 and pg.locator('.mano-storia [aria-label="Annulla"]').is_visible(), 'barra chiusa: lo strumento attivo, annulla e ripeti')
    pg.locator('[aria-label="Apri gli strumenti"]').click()
    ok(pg.evaluate("Stato.prendi('ap-pilota').testo") == TESTO.replace('\\n', '\n'), 'testo dell\'appunto invariato')
    ok(not errors, 'nessun errore di pagina: %s' % errors)
    b.close()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
