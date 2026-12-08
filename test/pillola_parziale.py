"""U-084 (R19, 08/12/2026): la pillola d'errore di Crea quiz ignorava le domande già pronte. Un errore definitivo al secondo lotto
mostrava solo «⚠️ <motivo>» e ✕, anche con metà quiz salvato: chi la chiudeva pensava di non avere niente. Ora: «N/M pronte · K non
riuscite», «Apri» porta alle pronte e «Riprova» riprende dalla stessa bozza; la rotella si ferma. Servizi simulati: cervello finto
(mock_cervello), errore di chiave alla seconda scrittura; rete esterna chiusa.
Uso: PYTHONPATH=test python3 test/pillola_parziale.py"""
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
PILLOLA = "() => { const p = document.querySelector('.audio-pillola'); return p ? { testo: p.innerText, pulsanti: [...p.querySelectorAll('button')].map(b => b.getAttribute('aria-label') || b.textContent.trim()), giro: !!p.querySelector('.audio-giro'), larga: p.getBoundingClientRect().right <= innerWidth && p.getBoundingClientRect().left >= 0 } : null; }"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
    ctx.add_init_script(MOCK_CERVELLO)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    # prima scrittura buona, dalla seconda la chiave è rifiutata (errore definitivo, non una pausa)
    pg.evaluate("""async () => { await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48));
      const m = mockCervello({}); window._scritture = 0; window._rotta = true;
      IA.chiedi = (msg, fase, o) => { if (!msg[0].content.includes('revisore') && ++window._scritture >= 2 && window._rotta) return Promise.reject(new Error('Chiave non valida: il fornitore ha rifiutato la richiesta'));
        return m(msg, { ...(o || {}), fase }); }; }""")
    pg.evaluate("t => CreaQuiz.avvia({ argomento: 'membrana plasmatica', materia: 'Biologia', cosa: 'mcq', extra: '', nMcq: 12, nFill: 0, fonti: [], testoIncollato: t })", TESTO)
    pg.wait_for_function("() => (document.querySelector('.audio-pillola')?.innerText || '').includes('Chiave non valida')", timeout=60000)   # l'emoji ⚠️ diventa un'icona (04-simboli)
    s = pg.evaluate(PILLOLA)
    n = pg.evaluate("() => Stato.tutti('qcreato').pop().domande.length")
    ok(n > 0, 'premessa: il primo lotto ha salvato domande (%d)' % n)
    ok(('%d/12 pronte' % n) in s['testo'] and ('%d non riuscite' % (12 - n)) in s['testo'], 'la pillola dice quante sono pronte e quante no (%s)' % s['testo'].replace('\n', ' | '))
    ok('Chiave non valida' in s['testo'], 'il motivo resta nella pillola')
    ok('Apri' in s['pulsanti'] and 'Riprova' in s['pulsanti'] and 'Chiudi' in s['pulsanti'], 'azioni: Apri, Riprova, Chiudi (%s)' % s['pulsanti'])
    ok(not s['giro'], 'la rotella si ferma all\'errore')
    ok(s['larga'], 'la pillola sta nello schermo a 360 px')
    # «Riprova» riprende la stessa bozza e arriva a 12
    pg.evaluate("() => { window._rotta = false; }")
    pg.locator('.audio-pillola button', has_text='Riprova').click()
    pg.wait_for_selector('.audio-fine', timeout=120000)
    r = pg.evaluate("() => ({ quiz: Stato.tutti('qcreato').length, domande: Stato.tutti('qcreato').pop().domande.length })")
    ok(r == {'quiz': 1, 'domande': 12}, '«Riprova» completa la stessa bozza (%s)' % r)
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
