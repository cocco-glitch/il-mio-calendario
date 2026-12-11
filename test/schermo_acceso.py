"""Allineamento dell'intervento 1 «coda quiz che non si ferma» (11/12/2026): un solo meccanismo di schermo acceso (`Schermo`, 01-util.ts).
Prima: simulazioni (07-simulazioni.ts:91) e registrazione (07-audio.ts:160) chiedevano il Wake Lock a mano una volta sola; il sistema lo
toglie quando l'app va in sottofondo e al ritorno restava spento. Crea quiz (generaInCoda) lo teneva solo durante i lotti, non nelle attese.
Servizi simulati: navigator.wakeLock finto (il «sistema» rilascia tutto a pagina nascosta, come Chromium e Safari), document.hidden finto,
Drive.scaricaTesto, microfono finto di Chromium, IA.chiedi che risponde «limite» con ripresa tra 60 s. Nessuna rete, 0 token."""
import os, json
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, BASE = servi(root)
URL = ruolo_url(BASE + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

INIT = r"""
window.SVEGLIA = { richieste: 0, attive: 0, vive: [] };
Object.defineProperty(navigator, 'wakeLock', { configurable: true, value: { request: async (t) => { SVEGLIA.richieste++; SVEGLIA.attive++; let fatto = false;
  const s = { type: t, get released() { return fatto; }, addEventListener() {}, removeEventListener() {}, release: async () => { if (!fatto) { fatto = true; SVEGLIA.attive--; } } };
  SVEGLIA.vive.push(s); return s; } } });
// pagina nascosta: il sistema rilascia i blocchi (come fanno i browser veri), poi l'evento
window.vista = (nascosta) => { if (nascosta) { SVEGLIA.vive.forEach(s => s.release()); SVEGLIA.vive = []; }
  Object.defineProperty(document, 'hidden', { value: nascosta, configurable: true });
  Object.defineProperty(document, 'visibilityState', { value: nascosta ? 'hidden' : 'visible', configurable: true }); document.dispatchEvent(new Event('visibilitychange')); };
"""
QUIZ = '<!doctype html><html><head><meta charset="utf-8"></head><body><p>Domanda 1</p></body></html>'

def condizione(pg, js, ms=5000):
    try: pg.wait_for_function(js, timeout=ms); return True
    except Exception: return False

def giro_sottofondo(pg, nome):
    """Esce dall'app e rientra: lo schermo deve tornare acceso con una richiesta nuova."""
    r0 = pg.evaluate('SVEGLIA.richieste')
    pg.evaluate('vista(true)'); spento = pg.evaluate('SVEGLIA.attive') == 0
    pg.evaluate('vista(false)')
    ok(spento and condizione(pg, 'SVEGLIA.attive === 1 && SVEGLIA.richieste === %d' % (r0 + 1)),
       '%s: al ritorno nell\'app lo schermo si riaccende (%s)' % (nome, pg.evaluate('({ a: SVEGLIA.attive, r: SVEGLIA.richieste })')))

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', permissions=['microphone'])
    ctx.add_init_script(INIT); ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')

    print('— Simulazione a tempo', flush=True)
    pg.evaluate("""(q) => { Drive.scaricaTesto = async () => q; Object.defineProperty(Drive, 'pronto', { get: () => true }); void avviaSimulazione('f1', 'Simulazione mista 1', 50); }""", QUIZ)
    pg.wait_for_selector('.visore iframe')
    ok(condizione(pg, 'SVEGLIA.attive === 1'), 'simulazione: schermo acceso all\'avvio')
    giro_sottofondo(pg, 'simulazione')
    pg.click('.visore-testa button:has-text("Chiudi")'); pg.wait_for_selector('.visore', state='detached')
    ok(condizione(pg, 'SVEGLIA.attive === 0'), 'simulazione: chiuso il visore, schermo rilasciato')

    print('— Registrazione della lezione', flush=True)
    pg.evaluate("() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => { Spiega.pronta = async () => true; lezioneAudio({ titolo: 'Cellula', step: '', testo: '' }, () => {}); })")
    pg.get_by_role('button', name='Registra ora').click(); pg.wait_for_selector('.audio-pillola')
    ok(condizione(pg, 'SVEGLIA.attive === 1'), 'registrazione: schermo acceso')
    giro_sottofondo(pg, 'registrazione')
    pg.get_by_role('button', name='Annulla la registrazione').click(); pg.get_by_role('button', name='Annulla e butta l\'audio').click()
    pg.wait_for_selector('.audio-pillola', state='detached')
    ok(condizione(pg, 'SVEGLIA.attive === 0'), 'registrazione: annullata, schermo rilasciato')

    print('— Crea quiz in attesa del fornitore', flush=True)
    pg.evaluate("""async () => { await caricaStrumentiQuiz(); IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48));
      IA.chiedi = async () => { throw Object.assign(new Error('Limite gratuito raggiunto su tutti i modelli: riprova tra poco.'), { transitorio: true, riprovaIl: Date.now() + 60000 }); };
      void CreaQuiz.avvia({ argomento: 'membrana', materia: 'Biologia', cosa: 'teoria', extra: '', nMcq: 4, nFill: 0, fonti: [], testoIncollato: 'La membrana cellulare contiene fosfolipidi e proteine di trasporto. '.repeat(40) }); }""")
    pg.wait_for_function("() => /riprendo da solo/.test(document.querySelector('.audio-pillola')?.innerText || '')", timeout=30000)
    ok(condizione(pg, 'SVEGLIA.attive === 1', 3000), 'Crea quiz: schermo acceso anche nell\'attesa tra un lotto e l\'altro (%s)' % pg.evaluate('SVEGLIA.attive'))
    giro_sottofondo(pg, 'Crea quiz')
    ok(not err, 'nessun errore JS (%s)' % err[-1:] if err else 'nessun errore JS')
    b.close()

srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
