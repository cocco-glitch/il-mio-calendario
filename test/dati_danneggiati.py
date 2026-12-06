"""Ondata 0, U-045/U-046 (spedizione 05/12): un backup o un record malformato bloccava l'app con «Errore di avvio», senza via d'uscita.
Ora: i record si riparano all'avvio e nell'unione (backup, Drive), un updatedAt nel futuro non vince per sempre,
ogni vista ha un confine d'errore e l'avvio fallito mostra un pannello con «Riprova» e «Scarica una copia dei dati».
R1 allineamento (06/12): la copia d'emergenza è la stessa esportazione del backup (scaricaDati): record + immagini dei fogli a mano,
con un tempo massimo di 3 s per le immagini (archivio bloccato → soli record e avviso)."""
import functools, http.server, json, os, threading, time
from playwright.sync_api import sync_playwright

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

BACKUP = """[
  { id: 'impostazioni', type: 'impostazioni', updatedAt: 9e12, tema: 'auto', widget: 'x', tabNascoste: 5 },
  { id: 'app-rotto', type: 'appunto', updatedAt: 1, titolo: { x: 1 }, testo: null },
  { id: 'ev-rotto', type: 'evento', updatedAt: 1, titolo: 7, inizio: '2026-11-11T10:00', fine: '2026-11-11T11:00', categoria: 'cat-studio' },
  'non-un-record', null, { type: 'evento' }, { id: 'x'.repeat(400), type: 'nota' }
]"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); errori_pg = []
    pg.on('pageerror', lambda e: errori_pg.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')

    # U-045: l'import di V2 (widget:"x", 9e12, appunto con titolo oggetto e testo null)
    n = pg.evaluate('Stato.unisci(%s)' % BACKUP)
    ok(n == 3, 'U-045: entrano solo i 3 record riconoscibili, scartati 4 non validi (%d)' % n)
    i = pg.evaluate("Stato.prendi('impostazioni')")
    ok(i['updatedAt'] <= pg.evaluate('Date.now()') and 'widget' not in i and 'tabNascoste' not in i,
       'U-045: updatedAt nel futuro riportato a ora; widget/tabNascoste non-liste tolte (%s)' % {k: i.get(k) for k in ('updatedAt', 'widget', 'tabNascoste')})
    a = pg.evaluate("Stato.prendi('app-rotto')")
    ok(a['titolo'] == '' and a['testo'] == '', 'U-046: appunto con titolo oggetto e testo null riparato (%r, %r)' % (a['titolo'], a['testo']))
    ok(pg.evaluate("Stato.prendi('ev-rotto').titolo") == '7', 'evento con titolo numerico → testo')
    for s in ['oggi', 'cal', 'studio', 'appunti', 'altro']:
        pg.evaluate("vai('%s')" % s); pg.wait_for_timeout(150)
        ok(not pg.locator('.vista-guasta').count() and pg.evaluate("UI.scheda") == s, 'U-046: «%s» si apre con i dati dell’import' % s)
    # una modifica fatta dopo vince sull'import (prima il 9e12 vinceva per sempre)
    pg.evaluate("const i = Stato.prendi('impostazioni'); i.tema = 'scuro'; Stato.salva(i, true)")
    pg.evaluate("Stato.unisci([{ id: 'impostazioni', type: 'impostazioni', updatedAt: 9e12, tema: 'chiaro' }])")
    ok(pg.evaluate("Stato.prendi('impostazioni').tema") in ('scuro', 'chiaro') and pg.evaluate("Stato.prendi('impostazioni').updatedAt") < 9e12,
       'U-045: un secondo import con 9e12 non resta «per sempre» nel futuro')
    pg.evaluate('Stato.scritto()')

    # ricarica: l'app parte (prima: «Errore di avvio: Cannot read properties of null (reading 'split')»)
    pg.evaluate("""() => new Promise(ok => { const rq = indexedDB.open('il-mio-calendario'); rq.onsuccess = () => {
      const tx = rq.result.transaction('records', 'readwrite'); tx.objectStore('records').put({ id: 'app-rotto2', type: 'appunto', updatedAt: 2, titolo: null, testo: { a: 1 } });
      tx.objectStore('records').put({ id: 'ev-rotto2', type: 'evento', updatedAt: 2, titolo: null, inizio: 5, fine: null, categoria: 'cat-studio' });
      tx.oncomplete = () => { rq.result.close(); ok(); }; }; })""")
    pg.wait_for_timeout(300)
    pg.reload(); pg.wait_for_selector('.tabbar')
    ok('Errore di avvio' not in pg.inner_text('body'), 'U-046: dopo la ricarica l’app si avvia')
    pg.wait_for_timeout(1500)
    ok('1 dato illeggibile' in pg.inner_text('body'), 'U-046: avviso «Ho messo da parte 1 dato illeggibile» (evento senza date)')
    pg.evaluate("vai('oggi')"); pg.wait_for_timeout(200)
    ok(not pg.locator('.vista-guasta').count(), 'U-046: Oggi si apre dopo la ricarica')

    # R1 allineamento (06/12): un foglio a mano con immagine nell'archivio degli allegati, da ritrovare nella copia d'emergenza
    IMG = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
    rif = pg.evaluate("Allegati.metti(%s)" % json.dumps(IMG))
    pg.evaluate("(r) => { Stato.salva({ id: 'ap-img', type: 'appunto', updatedAt: 0, titolo: 'Con immagine', testo: '', mano: { t: [], h: 1414, sf: 'bianco', im: [{ s: r, x: 0, y: 0, w: 10, h: 10 }] } }); return Stato.scritto(); }", rif)
    ok(isinstance(rif, str) and rif.startswith('imc-img:'), 'R1: immagine nell’archivio degli allegati (%s)' % rif)

    # confine d'errore per vista
    pg.evaluate("window.__vs = vistaStudio; vistaStudio = () => { throw new Error('prova confine'); }; 0")
    pg.evaluate("vai('studio')"); pg.wait_for_selector('.vista-guasta')
    ok('prova confine' in pg.inner_text('.vista-guasta') and pg.locator('.tabbar').count() == 1, 'U-046: vista rotta → pannello, la barra resta')
    with pg.expect_download() as dl:
        pg.get_by_role('button', name='Scarica una copia dei dati').click()
    ok(dl.value.suggested_filename.startswith('calendario-emergenza-'), 'U-046: copia dei dati scaricabile dal pannello')
    dati = json.load(open(dl.value.path(), encoding='utf-8'))
    ok(dati.get('versione') == 2 and dati.get('allegati', {}).get(rif) == IMG and any(r.get('id') == 'ap-img' for r in dati.get('records', [])),
       'R1: la copia d’emergenza contiene record e immagini dei fogli a mano, come il backup (versione %s, %d allegati)' % (dati.get('versione'), len(dati.get('allegati', {}))))
    # archivio delle immagini bloccato: entro il tempo massimo escono i soli record, e l'app lo dice
    pg.evaluate("window.__ri = Allegati.risolvi; Allegati.risolvi = () => new Promise(() => {}); 0")
    t0 = time.time()
    with pg.expect_download(timeout=8000) as dl:
        pg.get_by_role('button', name='Scarica una copia dei dati').click()
    dati = json.load(open(dl.value.path(), encoding='utf-8')); dt = time.time() - t0
    ok(dt < 6 and not dati.get('allegati') and any(r.get('id') == 'ap-img' for r in dati.get('records', [])),
       'R1: archivio bloccato → dopo il tempo massimo la copia esce con i soli record (%.1f s)' % dt)
    pg.wait_for_timeout(300)
    ok('Immagini non incluse nella copia: 1' in pg.inner_text('body'), 'R1: l’avviso dice che le immagini non sono incluse')
    pg.evaluate("Allegati.risolvi = window.__ri; 0")
    pg.get_by_role('button', name='Apri Dati e backup').click(); pg.wait_for_timeout(200)
    ok(pg.evaluate("UI.scheda === 'altro' && UI.altroSez === 'dati'") and pg.get_by_role('button', name='Importa backup').count() == 1, 'U-046: «Apri Dati e backup» porta ai backup')
    ok(any('prova confine' in r['m'] and r['c'] == 'vista' for r in pg.evaluate("JSON.parse(localStorage['imc-errori'] || '[]')")), 'U-046: l’errore finisce nel registro dei «Problemi tecnici» [vista]')
    pg.evaluate("vistaStudio = window.__vs; 0")
    ok(not errori_pg, 'nessun errore non gestito (%s)' % errori_pg[:2])

    # avvio fallito: pannello con Riprova e copia dei dati (app.js modificato per lanciare un errore dopo il caricamento)
    def rompi(route):
        r = route.fetch(); corpo = r.text().replace('await Stato.carica();', "await Stato.carica(); throw new Error('avvio di prova');", 1)
        route.fulfill(response=r, body=corpo)
    pg2 = ctx.new_page(); pg2.route('**/app.js*', rompi)
    pg2.goto(url); pg2.wait_for_selector('.vista-guasta')
    t = pg2.inner_text('.vista-guasta')
    ok('avvio di prova' in t and pg2.get_by_role('button', name='Riprova').count() == 1 and pg2.get_by_role('button', name='Scarica una copia dei dati').count() == 1,
       'U-045: avvio fallito → pannello con Riprova e copia dei dati')
    with pg2.expect_download() as dl2:
        pg2.get_by_role('button', name='Scarica una copia dei dati').click()
    ok(dl2.value.suggested_filename.startswith('calendario-emergenza-'), 'U-045: la copia funziona anche ad avvio fallito')
    dati = json.load(open(dl2.value.path(), encoding='utf-8'))
    ok(dati.get('allegati', {}).get(rif) == IMG and any(r.get('id') == 'ap-img' for r in dati.get('records', [])),
       'R1: anche ad avvio fallito la copia contiene le immagini (%d allegati)' % len(dati.get('allegati', {})))
    b.close()
srv.shutdown()
print('TUTTO OK dati_danneggiati: riparazione, confine per vista, avvio d’emergenza' if not err else 'FALLITO: ' + '; '.join(err))
