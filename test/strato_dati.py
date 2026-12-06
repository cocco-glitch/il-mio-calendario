"""R1 «Strato dati che non mente» (06/12/2026): U-004, U-005, U-007, K-17, U-138.
- U-004: un salvataggio IndexedDB fallito non dice più «fatto» in silenzio: avviso fisso, copia d'emergenza, nuovo tentativo, riassorbimento al riavvio.
- U-005: apertura di IndexedDB con tre tentativi; ripiego su localStorage dichiarato; i dati del ripiego tornano in IndexedDB.
- U-007: backup con le immagini; importazione con riepilogo e scelta Unisci / Solo mancanti o eliminati / Ripristina tutto (D16).
- K-17: un pacchetto eliminato non rinasce da un caricamento automatico.
- U-138: le migrazioni girano prima del primo disegno."""
import functools, http.server, json, os, threading
from playwright.sync_api import sync_playwright

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# IndexedDB guastabile da localStorage: '1' = open sempre rotto, '2' = i primi 2 open rotti; put rotto con window.__putRotto
GUASTI = """(() => {
  let n = 0; const o = IDBFactory.prototype.open;
  IDBFactory.prototype.open = function (...a) {
    const g = localStorage.getItem('__rompiIdb');
    if (a[0] === 'il-mio-calendario' && (g === '1' || (g === '2' && n++ < 2))) throw new DOMException('IDB di prova rotto', 'InvalidStateError');
    return o.apply(this, a);
  };
  const p = IDBObjectStore.prototype.put;
  IDBObjectStore.prototype.put = function (...a) { if (window.__putRotto && this.name === 'records') throw new DOMException('spazio di prova esaurito', 'QuotaExceededError'); return p.apply(this, a); };
})();"""
AVVISI = "() => Array.from(document.querySelectorAll('#avvisi .avviso'), x => x.textContent)"
IMG = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', accept_downloads=True)
    ctx.add_init_script(GUASTI)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))

    # U-138: una nota del giorno scritta da una versione vecchia è già un appunto al primo disegno
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("Stato.salva({ id: 'nota-g-138', type: 'nota', updatedAt: 0, titolo: '', testo: 'Nota vecchia', giorno: '2026-11-30' }); Stato.scritto()")
    ok(not pg.evaluate("Stato.esiste('ap-giorno-2026-11-30')"), 'U-138: prima del riavvio l’appunto del giorno non c’è (la prova parte da rosso)')
    pg.reload(); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate("Stato.esiste('ap-giorno-2026-11-30')"), 'U-138: la nota del giorno è già migrata quando compare la prima schermata (prima: 1,2 s dopo)')

    # U-004: salvataggio fallito → avviso fisso, copia d'emergenza, registro
    pg.wait_for_timeout(1500)   # le scritture di sfondo dell'avvio (notifiche, migrazioni) finiscono prima del guasto
    pg.evaluate("window.__putRotto = true; Stato.salva({ id: 'r1-task', type: 'task', updatedAt: 0, titolo: 'Da non perdere', priorita: 0, fatto: false }); 0")
    pg.wait_for_function("() => Stato.nonSalvati >= 1", timeout=5000)
    av = pg.evaluate(AVVISI)
    ok(any('non salvat' in a for a in av) and pg.locator('#avvisi .avviso', has_text='non salvat').locator('button.avviso-azione', has_text='Riprova').count() == 1, 'U-004: avviso fisso «N modifiche non salvate» con il pulsante «Riprova» (%s)' % av)
    ok('r1-task' in (pg.evaluate("localStorage['imc-non-salvati'] || ''")), 'U-004: copia d’emergenza in localStorage')
    ok([x for x in pg.evaluate("JSON.parse(localStorage['imc-errori'] || '[]')") if x['c'] == 'salvataggio' and 'QuotaExceededError' in x['m']], 'U-004: il guasto è nel registro [salvataggio]')
    # al riavvio (put di nuovo sano) il dato c'è e viene riscritto in IndexedDB
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => Stato.nonSalvati === 0", timeout=8000)
    ok(pg.evaluate("Stato.prendi('r1-task') && Stato.prendi('r1-task').titolo") == 'Da non perdere', 'U-004: dopo il riavvio il promemoria c’è (prima spariva)')
    ok(pg.evaluate("() => new Promise(ok => { const q = indexedDB.open('il-mio-calendario'); q.onsuccess = () => { const g = q.result.transaction('records').objectStore('records').get('r1-task'); g.onsuccess = () => { ok(!!g.result); q.result.close(); }; }; })")
       and pg.evaluate("localStorage['imc-non-salvati'] === undefined"), 'U-004: riscritto in IndexedDB, copia d’emergenza tolta')
    # nuovo tentativo a richiesta: tocco sull'avviso
    pg.evaluate("window.__putRotto = true; Stato.salva({ id: 'r1-task2', type: 'task', updatedAt: 0, titolo: 'Secondo', priorita: 0, fatto: false }); 0")
    pg.wait_for_function("() => Stato.nonSalvati >= 1", timeout=5000)
    pg.evaluate("window.__putRotto = false"); pg.locator('#avvisi .avviso', has_text='non salvata').locator('button.avviso-azione').click()   # U-067: pulsante «Riprova»
    pg.wait_for_function("() => Stato.nonSalvati === 0", timeout=5000); pg.wait_for_timeout(200)
    ok(any('Modifiche salvate' in a for a in pg.evaluate(AVVISI)) and not any('non salvat' in a for a in pg.evaluate(AVVISI)), 'U-004: tocco sull’avviso → riprova riuscita, «Modifiche salvate.»')

    # K-17: pacchetto eliminato
    PK = "{ formato: 'pacchetto-studio', id: 'k17', tipo: 'corso', titolo: 'Corso K17', aggiornato: '%s' }"
    ok(pg.evaluate("Studio.importa(%s)" % (PK % '2026-01-01')), 'K-17: pacchetto importato')
    pg.evaluate("Stato.elimina('pk-k17')")
    ok(not pg.evaluate("Studio.importa(%s, true)" % (PK % '2026-12-01')) and pg.evaluate("!Stato.prendi('pk-k17')"), 'K-17: eliminato → il caricamento automatico (anche più nuovo) non lo ricrea')
    ok(pg.evaluate("Studio.importa(%s, false, true)" % (PK % '2026-12-02')) and pg.evaluate("!!Stato.prendi('pk-k17')"), 'K-17: una scelta dell’utente lo ricrea')
    PKS = "{ formato: 'pacchetto-studio', id: 'k17s', tipo: 'corso', titolo: 'Sito', aggiornato: '2026-01-01', esami: [{ id: 'es-k17s', nome: 'Esame del sito', data: '2027-02-01' }, { id: 'es-k17u', nome: 'Esame tolto da me', data: '2027-02-02' }] }"
    ok(pg.evaluate("Studio.importa(%s, true)" % PKS) and pg.evaluate("!!Stato.prendi('es-k17s') && !!Stato.prendi('es-k17u')"), 'K-17: programma del sito con 2 esami importato')
    pg.evaluate("Stato.elimina('es-k17u'); Studio.togliSito(); 0")   # un esame eliminato dall'utente, poi cambio di account
    ok(pg.evaluate("!Stato.prendi('pk-k17s') && !Stato.prendi('es-k17s')"), 'K-17: al cambio di account programma ed esami del sito spariscono')
    ok(pg.evaluate("Studio.importa(%s, true)" % PKS) and pg.evaluate("!!Stato.prendi('pk-k17s')"), 'K-17: tolto per cambio di account (non dall’utente) → il programma del sito torna al proprietario')
    ok(pg.evaluate("!!Stato.prendi('es-k17s')"), 'R1: anche l’esame del sito tolto al cambio di account torna al proprietario (prima restava eliminato)')
    ok(pg.evaluate("!Stato.prendi('es-k17u')"), 'R1: l’esame eliminato dall’utente resta eliminato')

    # U-007: backup con immagini e importazione con scelta
    rif = pg.evaluate("Allegati.metti(%s)" % json.dumps(IMG))
    pg.evaluate("(r) => { Stato.salva({ id: 'ap-img', type: 'appunto', updatedAt: 0, titolo: 'Con immagine', testo: '', mano: { t: [], h: 1414, sf: 'bianco', im: [{ s: r, x: 0, y: 0, w: 10, h: 10 }] } }); Stato.salva({ id: 'ev-b1', type: 'evento', updatedAt: 0, titolo: 'Originale', inizio: '2026-12-10T10:00', fine: '2026-12-10T11:00', categoria: 'cat-studio' }); return Stato.scritto(); }", rif)
    pg.evaluate("UI.altroSez = 'dati'; vai('altro'); 0"); pg.wait_for_timeout(300)
    ok('Il backup contiene' in pg.inner_text('main') and 'Non contiene le chiavi AI' in pg.inner_text('main'), 'U-007: riga «cosa contiene» in Altro › I miei dati')
    with pg.expect_download() as dl:
        pg.get_by_role('button', name='Esporta backup').click()
    percorso = dl.value.path(); dati = json.load(open(percorso, encoding='utf-8'))
    ok(dati.get('allegati', {}).get(rif) == IMG and any(r['id'] == 'ev-b1' for r in dati['records']), 'U-007: il backup contiene l’immagine (%d allegati) e i record' % len(dati.get('allegati', {})))
    pg.wait_for_timeout(300)
    ok(any('1 immagine' in a for a in pg.evaluate(AVVISI)), 'U-007: dopo l’esportazione l’avviso dice cosa c’è (%s)' % pg.evaluate(AVVISI)[-1:])
    def importa(scelta):
        pg.locator('input[type=file][accept*=json]').first.set_input_files(percorso)
        pg.wait_for_selector('dialog.dialogo-sfondo[open] .dialogo-titolo:has-text("Importare il backup?")')
        t = pg.inner_text('dialog.dialogo-sfondo[open]')
        pg.locator('dialog.dialogo-sfondo[open] button', has_text=scelta).click(); pg.wait_for_timeout(500)
        return t
    pg.evaluate("const e = Stato.prendi('ev-b1'); e.titolo = 'Modificato'; Stato.salva(e); 0"); pg.wait_for_timeout(50)
    t = importa('Unisci')
    ok('1 immagine' in t and 'evento' in t and 'Ripristina tutto' in t, 'U-007: il dialogo riassume il backup prima di toccare i dati')
    ok(pg.evaluate("Stato.prendi('ev-b1').titolo") == 'Modificato', 'U-007: «Unisci» → vince la modifica più recente')
    pg.evaluate("Stato.elimina('ap-img'); Allegati.svuota()"); pg.wait_for_timeout(200)
    importa('Solo mancanti o eliminati')
    ok(pg.evaluate("!!Stato.prendi('ap-img')") and pg.evaluate("Stato.prendi('ev-b1').titolo") == 'Modificato', 'U-007: «Solo mancanti o eliminati» rimette l’appunto eliminato e non tocca l’evento modificato')
    ok(pg.evaluate("(r) => Allegati.risolvi(r)", rif) == IMG, 'U-007: l’immagine torna dall’archivio del backup')
    prima = pg.evaluate("Stato.prendi('ev-b1').updatedAt")
    importa('Ripristina tutto')
    ok(pg.evaluate("Stato.prendi('ev-b1').titolo") == 'Originale' and pg.evaluate("Stato.prendi('ev-b1').updatedAt") > prima, 'U-007: «Ripristina tutto» riporta l’evento com’era, con una data che vince anche nella sincronizzazione')
    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])

    # U-005: tre tentativi; ripiego dichiarato; riassorbimento al ritorno di IndexedDB
    pg.evaluate("localStorage['__rompiIdb'] = '2'"); pg.reload(); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate('DB.modo') == 'idb', 'U-005: due aperture fallite e la terza riesce → archivio completo')
    pg.evaluate("localStorage['__rompiIdb'] = '1'"); pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_timeout(1200)
    ok(pg.evaluate('DB.modo') == 'ls' and any('Archivio ridotto' in a for a in pg.evaluate(AVVISI)), 'U-005: ripiego su localStorage con avviso fisso (%s)' % pg.evaluate(AVVISI))
    pg.evaluate("Stato.salva({ id: 'ls-task', type: 'task', updatedAt: 0, titolo: 'Scritto nel ripiego', priorita: 0, fatto: false }); 0"); pg.wait_for_timeout(200)
    pg.evaluate("localStorage.removeItem('__rompiIdb')"); pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_timeout(1300)
    ok(pg.evaluate('DB.modo') == 'idb' and pg.evaluate("Stato.prendi('ls-task') && Stato.prendi('ls-task').titolo") == 'Scritto nel ripiego',
       'U-005: con IndexedDB di nuovo sano, il dato scritto nel ripiego c’è (prima restava nascosto in localStorage)')
    ok(pg.evaluate("localStorage['imc-records'] === undefined") and any('Ho recuperato' in a for a in pg.evaluate(AVVISI)), 'U-005: riassorbito, copia del ripiego tolta, avviso «Ho recuperato …»')
    # R1 allineamento: dati che portano un account (dopo «Esci soltanto»: email vuota, record con acc) → niente migrazione prima di un sync
    # riuscito. L'appunto creato qui (updatedAt = ora) batterebbe quello già migrato e modificato su un altro dispositivo.
    pg.evaluate("Stato.salva({ id: 'nota-g-acc', type: 'nota', updatedAt: 0, titolo: '', testo: 'Nota di un account', giorno: '2026-11-29', acc: 'x@esempio.it' }); Stato.scritto()")
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_timeout(500)
    ok(not pg.evaluate("Stato.esiste('ap-giorno-2026-11-29')") and pg.evaluate("!!Stato.prendi('nota-g-acc')"), 'R1: con dati di un account la migrazione aspetta il sync; la nota resta leggibile')
    b.close()
srv.shutdown()
print('TUTTO OK strato_dati: salvataggi onesti, ripiego dichiarato, backup con immagini e ripristino, lapidi, migrazioni' if not err else 'FALLITO: ' + '; '.join(err))
