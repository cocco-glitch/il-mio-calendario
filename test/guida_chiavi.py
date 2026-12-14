"""05/12 (simulazione studente, intervento 7): senza chiavi AI il foglio «Genera quiz in app» spiega come averne una e
offre gli STESSI campi di Altro › Spiegazioni AI (IA.campoChiave, U-113: regola di allineamento, nessun doppione).
Con una chiave salvata la guida sparisce; a 360 px niente scorrimento laterale."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
    ctx.route('https://**/*', lambda r: r.abort() if not r.request.url.startswith('http://127.0.0.1') else r.continue_())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { IA.tutteChiavi && Object.keys(IA.tutteChiavi()).forEach(k => IA.impostaChiave(k, '')); conStrumentiQuiz(() => CodaQuizUI.apri()); }")
    pg.get_by_role('button', name='Genera nella coda').wait_for(timeout=20000); pg.wait_for_timeout(300)
    g = pg.locator('[data-guida-chiavi]')
    riga = pg.locator('[data-ai-riga]').inner_text()
    ok(g.is_visible() and 'Nessuna chiave AI' in riga and 'Guida qui sotto' in riga, 'senza chiavi: riga AI e guida visibili (%s)' % riga)
    ok('chiave AI' in g.locator(':scope > summary').inner_text(), 'titolo della guida: %s' % g.locator(':scope > summary').inner_text())
    g.locator(':scope > summary').click(); pg.wait_for_timeout(200)
    passi = g.locator('ol li').all_inner_texts()
    ok(len(passi) == 3 and 'platform.claude.com' in passi[0] and 'Prova' in passi[2], 'tre passi con dove andare e cosa toccare (%s)' % [x[:40] for x in passi])
    # notte 13→14/12 (utente): la chiave Claude in primo piano (chunk ai-claude.js), le gratuite in «Chiavi gratuite», chiusa
    g.get_by_label('Chiave Claude', exact=True).wait_for(timeout=10000)
    ok(all(g.get_by_role('button', name=a + ' chiave Claude', exact=True).count() == 1 for a in ('Incolla', 'Salva', 'Prova')), 'campo Claude nella guida con Incolla, Salva e Prova')
    g.locator('details.chiavi-gratuite > summary').click(); pg.wait_for_function("() => document.querySelector('[data-guida-chiavi] details.chiavi-gratuite').open")
    ok(g.get_by_label('Chiave Groq', exact=True).count() == 1 and g.get_by_label('Chiave Gemini', exact=True).count() == 1, 'campi Groq e Gemini nella riga «Chiavi gratuite»')
    # U-113: un fornitore aperto alla volta (Groq); Gemini si apre toccando la sua riga, con gli stessi tre pulsanti
    g.locator('details.chiave-ai', has_text='Gemini').locator(':scope > summary').click(); pg.wait_for_timeout(100)
    ok(all(g.get_by_role('button', name=a + ' chiave ' + n, exact=True).count() == 1 for a in ('Incolla', 'Salva', 'Prova') for n in ('Groq', 'Gemini')),
       'gli stessi componenti di Altro › Spiegazioni AI (Incolla, Salva, Prova) per Groq e Gemini')
    ok(not pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"), 'a 360 px senza scorrimento laterale')
    g.get_by_label('Chiave Groq', exact=True).fill('gsk_' + 'x' * 48)
    g.get_by_role('button', name='Salva chiave Groq', exact=True).click(); pg.wait_for_timeout(800)
    riga = pg.locator('[data-ai-riga]').inner_text()
    ok(pg.evaluate("IA.chiave('groq')").startswith('gsk_'), 'la chiave Groq salvata dalla guida è la stessa delle impostazioni (IA.chiave)')
    ok(not g.is_visible() and 'Nessuna chiave' not in riga, 'con una chiave la guida sparisce (%s)' % riga[:80])
    # stessa chiave visibile in Altro › Spiegazioni AI: un solo archivio
    sez = pg.evaluate("Spiega.sezione().querySelector('input[aria-label=\"Chiave Groq\"]').value")
    ok(sez.startswith('gsk_'), 'Altro › Spiegazioni AI mostra la stessa chiave')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
