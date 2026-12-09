"""K-19 (09/12): la ricerca dei pacchetti di studio in tutto il Drive partiva da sola, scaricava i file uno alla volta
e importava senza chiedere. Ora i file fuori dalla cartella dell'app si leggono a lotti di 6 in parallelo e si importano
solo dopo «Importa» («Non ora» non importa nulla e la volta dopo li ripropone). La cartella dell'app resta automatica.
Drive è simulato (Drive.api, Drive.scaricaTesto) dentro la pagina."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FINTO = '''() => { window._dl = { n: 0, ora: 0, max: 0 }; const mod = '2030-01-01T00:00:00Z';
  const pk = (id, t) => JSON.stringify({ formato: 'pacchetto-studio', versione: 1, tipo: 'piano', id, titolo: t, aggiornato: '2030-01-01', giorniTeoria: 1, giorni: [] });
  Drive.preparaCartelle = async () => {}; Drive.idCartella = () => 'app';
  Drive.elencaTutti = async () => [{ id: 'app1', name: 'mio.json' }];
  Drive.scaricaTesto = async id => { const d = window._dl; d.n++; d.ora++; d.max = Math.max(d.max, d.ora); await new Promise(r => setTimeout(r, 30)); d.ora--;
    return id === 'app1' ? pk('p-app', 'Piano della cartella') : /^f\\d+$/.test(id) ? pk('p-' + id, 'Piano ' + id) : '{"altro":1}'; };
  Drive.api = async (perc, o) => { if (perc.startsWith('files/')) return { name: 'Varie', parents: [] };
    return { files: o.query.q.includes('pacchetto-studio') ? Array.from({ length: 12 }, (_, k) => ({ id: 'f' + k, name: 'piano' + k + '.json', mimeType: 'application/json', modifiedTime: mod, parents: ['c1'] })) : [] }; };
  localStorage.removeItem('trova-ultima'); }'''
PIANI = "() => Stato.tutti('pacchetto').map(r => r.contenuto && r.contenuto.id).filter(x => /^p-/.test(x || '')).sort()"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate(FINTO)
    # «Non ora»: la cartella dell'app si importa, gli altri no
    pg.evaluate("() => { window._esito = Studio.caricaDaDrive().then(n => window._n = n); }")
    pg.wait_for_selector('dialog[open]', timeout=10000)
    testo = pg.locator('dialog[open]').inner_text()
    ok('Ho trovato 12 file con pacchetti di studio nel tuo Drive' in testo and 'Importa' in testo and 'Non ora' in testo, 'prima di importare chiede: «%s»' % testo.replace('\n', ' ')[:140])
    ok(pg.evaluate(PIANI) == ['p-app'], 'prima della risposta c\'è solo il pacchetto della cartella dell\'app (%s)' % pg.evaluate(PIANI))
    ok(pg.evaluate("window._dl.max") > 1, 'i file si leggono in parallelo (fino a %d insieme)' % pg.evaluate("window._dl.max"))
    pg.locator('dialog[open] button', has_text='Non ora').click()
    pg.wait_for_function("() => window._n !== undefined")
    ok(pg.evaluate("window._n") == 1 and pg.evaluate(PIANI) == ['p-app'], '«Non ora»: nessun pacchetto in più (%s, %s)' % (pg.evaluate("window._n"), pg.evaluate(PIANI)))
    # la volta dopo li ripropone; «Importa» li porta nello Studio
    pg.evaluate("() => { window._n = undefined; Studio.caricaDaDrive().then(n => window._n = n); }")
    pg.wait_for_selector('dialog[open]', timeout=10000)
    pg.locator('dialog[open] button', has_text='Importa').click()
    pg.wait_for_function("() => window._n !== undefined")
    ok(len(pg.evaluate(PIANI)) == 13 and pg.evaluate("window._n") == 12, '«Importa»: i 12 pacchetti entrano nello Studio (%s)' % pg.evaluate("window._n"))
    # un terzo giro non chiede e non riscarica quelli importati
    pg.evaluate("() => { window._dl.n = 0; window._n = undefined; Studio.caricaDaDrive().then(n => window._n = n); }")
    pg.wait_for_function("() => window._n !== undefined", timeout=10000)
    ok(pg.locator('dialog[open]').count() == 0 and pg.evaluate("window._dl.n") <= 1, 'già importati: nessuna domanda e nessun nuovo download (%d)' % pg.evaluate("window._dl.n"))
    ok(not js, 'nessun errore JS: %s' % js[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
