"""07/12 (specifica capacità, docs/scouting/2026-12-07-capacita-quiz.md): il tetto dei lotti della coda era ceil(N/6) + 3, un margine
fisso (+300% per 6 domande, +9% per 200): con una resa sotto ~0,9 una run grande si fermava prima per costruzione. Ora il tetto
assume una resa minima del 50%: ceil(N/6 × 2) + 3. Prova: 30 domande, il modello ne scrive 3 per lotto (resa 50%)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

TESTO = ('La membrana plasmatica è formata da un doppio strato di fosfolipidi con proteine integrali e periferiche. '
         'Il trasporto attivo primario usa ATP per spostare ioni contro gradiente, come fa la pompa sodio-potassio. '
         'La diffusione facilitata usa proteine canale o carrier senza consumo diretto di energia.')

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
    ctx.add_init_script(MOCK_CERVELLO)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("""async () => { await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48));
      const m = mockCervello({ meno: 3, genera: () => { window._lotti = (window._lotti || 0) + 1; } });
      IA.chiedi = (msg, fase, o) => m(msg, { ...(o || {}), fase }); }""")
    pg.evaluate("t => CreaQuiz.avvia({ argomento: 'membrana plasmatica', materia: 'Biologia', cosa: 'mcq', extra: '', nMcq: 30, nFill: 0, fonti: [], testoIncollato: t })", TESTO)
    pg.wait_for_selector('.audio-fine', timeout=120000)
    r = pg.evaluate("() => ({ pill: document.querySelector('.audio-pillola').innerText, lotti: window._lotti, domande: Stato.tutti('qcreato').pop().domande.length })")
    ok(r['domande'] == 30, 'resa 50%%: la run arriva a 30 domande su 30 (prima si fermava a 24 dopo 8 lotti) (%s)' % r)
    ok(r['lotti'] <= 13, 'entro il tetto ceil(30/6 × 2) + 3 = 13 lotti (%s)' % r['lotti'])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
