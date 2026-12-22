"""Accorgimento 6 (06/12): registro locale dei problemi tecnici. Nessuna telemetria: tutto resta in localStorage.
Decisioni utente: 1a (azioni senza testo), 2a (console.error/warn nel registro, ripetizioni contate),
3a («Problemi tecnici (N)» in Altro › I miei dati: anteprima, Condividi, Copia, Scarica .txt, Svuota; «Copia il registro» ad avvio fallito).
Scheda: docs/scouting/2026-12-06-registro-errori.md"""
import functools, http.server, os, re, threading
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

ERRORI = "() => JSON.parse(localStorage['imc-errori'] || '[]')"
AZIONI = "() => JSON.parse(localStorage['imc-registro'] || '[]')"
# chiavi finte, nel formato dei fornitori (nessuna è vera)
SEGRETI = ['AIzaSyA1234567890abcdefghijklmnopqrstu', 'gsk_abcdefghijklmnop1234', 'sk-proj-abcdefghijk12345', 'Bearer eyJhbGciOi.abc-def_ghi',
           'mario.rossi@example.com', 'ya29.a0AfH6SMBabcdefgh']
# SEGRETO123 compare solo dentro «?key=…»: una parola qualunque, fuori da un parametro, non è riconoscibile come segreto
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin='http://127.0.0.1:%d' % srv.server_address[1])
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("Registro.svuota()")

    # 1. confine globale: errore non gestito, promessa rifiutata, console.error/warn; sopravvivono alla ricarica
    pg.evaluate("setTimeout(() => { throw new TypeError('globale di prova'); }, 0); Promise.reject(new Error('promessa di prova')); console.error('console di prova', new RangeError('dettaglio')); setTimeout(() => Stato.salva(null), 0); 0")
    pg.wait_for_timeout(300)
    pg.reload(); pg.wait_for_selector('.tabbar')
    E = pg.evaluate(ERRORI)
    trova = lambda c, t: [v for v in E if v['c'] == c and t in v['m']]
    ok(trova('globale', 'TypeError: globale di prova'), 'errore non gestito → [globale], dopo la ricarica (%d voci)' % len(E))
    ok(trova('globale', 'promessa di prova'), 'promessa rifiutata → [globale]')
    c = trova('console', 'console di prova')
    ok(c and 'RangeError: dettaglio' in c[0]['m'] and c[0]['l'] == 'errore', 'console.error → [console], con il dettaglio dell’errore')
    PROVOCATO = "Cannot read properties of null (reading 'type')"   # Stato.salva(null): la prima proprietà che legge
    pila = [v for v in E if v['c'] == 'globale' and PROVOCATO in v['m']]
    ok(pila and re.match(r'app\.js:\d+:\d+( ← [\w.-]+\.js:\d+:\d+){0,2}$', pila[0]['s']), 'errore dentro app.js → pila ridotta a file:riga:colonna (%s)' % (pila[0]['s'] if pila else '-'))
    ok(all(v['v'] and re.match(r'\d+\.\d+\.\d+$', v['v']) for v in E), 'ogni voce porta la versione dell’app (%s)' % sorted({v['v'] for v in E}))

    # 2. ripetizioni contate, non duplicate
    pg.evaluate("for (let i = 0; i < 3; i++) console.warn('avviso ripetuto'); 0")
    r = [v for v in pg.evaluate(ERRORI) if v['m'] == 'avviso ripetuto']
    ok(len(r) == 1 and r[0]['n'] == 3 and r[0]['l'] == 'avviso', 'stesso avviso 3 volte → una voce ×3 (%s)' % [(v['n'], v['l']) for v in r])

    # 3. confine di vista: registrato una sola volta (console.error non lo raddoppia)
    pg.evaluate("window.__vs = vistaStudio; vistaStudio = () => { throw new Error('vista di prova'); }; vai('studio'); 0")
    pg.wait_for_selector('.vista-guasta')
    v = [x for x in pg.evaluate(ERRORI) if 'vista di prova' in x['m']]
    ok(len(v) == 1 and v[0]['c'] == 'vista' and v[0]['n'] == 1 and v[0]['sch'] == 'studio', 'vista rotta → una voce [vista] con la schermata (%s)' % [(x['c'], x['n'], x['sch']) for x in v])
    pg.evaluate("vistaStudio = window.__vs; vai('oggi'); 0")

    # 4. modulo mancante
    pg.evaluate("caricaChunk('modulo-che-non-esiste.js', () => false).catch(() => 0)"); pg.wait_for_timeout(300)
    ok([x for x in pg.evaluate(ERRORI) if x['c'] == 'modulo' and 'modulo-che-non-esiste.js' in x['m']], 'chunk non caricato → [modulo]')

    # 4b. salvataggio fallito (dato non clonabile): una voce sola, nessun record scritto a metà
    pg.evaluate("DB.salva([{ id: 'reg-ok', type: 'nota', updatedAt: 1 }, { id: 'reg-rotto', type: 'nota', updatedAt: 1, f: () => 0 }]).catch(() => 0)"); pg.wait_for_timeout(300)
    sv = [x for x in pg.evaluate(ERRORI) if x['c'] == 'salvataggio']
    ok(len(sv) == 1 and sv[0]['n'] == 1 and 'DataCloneError' in sv[0]['m'] and '2 record' in sv[0]['m'], 'salvataggio fallito → una voce [salvataggio] (%s)' % [(x['n'], x['m'][:60]) for x in sv])
    ok(pg.evaluate("() => new Promise(r => { const q = indexedDB.open('il-mio-calendario'); q.onsuccess = () => { const g = q.result.transaction('records').objectStore('records').get('reg-ok'); g.onsuccess = () => { r(g.result === undefined); q.result.close(); }; }; })"),
       'la transazione è annullata: nemmeno il record buono è scritto a metà')

    # 5. oscuramento: chiavi, token, ?key=, email, frammenti di JSON (V8 mette il testo nel messaggio)
    pg.evaluate("(s) => { console.error('richiesta fallita ' + s.join(' ') + ' https://api.x.it/v1?key=SEGRETO123&a=1'); try { JSON.parse('appunto riservato del paziente'); } catch (e) { console.error('lettura', e); } }", SEGRETI)
    testo = pg.evaluate("() => localStorage['imc-errori']")
    ok(not [s for s in SEGRETI + ['SEGRETO123'] if s in testo], 'chiavi, token, ?key= ed email oscurati (rimasti: %s)' % [s for s in SEGRETI + ['SEGRETO123'] if s in testo])
    ok('[oscurato]' in testo and 'key=[oscurato]' in testo, 'al loro posto «[oscurato]», il nome del parametro resta')
    ok('riservato' not in testo and 'paziente' not in testo and '[testo]' in testo, 'il frammento di JSON nel messaggio di V8 è tolto')

    # 6. azioni: solo schermata ed elemento, mai il testo; 31 clic non cacciano gli errori
    n_err = len(pg.evaluate(ERRORI))
    pg.evaluate("() => { const b = document.createElement('button'); b.className = 'prova-reg'; b.textContent = 'testo privato 4711'; b.setAttribute('aria-label', 'etichetta privata 4711'); b.style.cssText = 'position:fixed;top:0;left:0;z-index:99'; document.body.appendChild(b); }")
    for i in range(31): pg.locator('button.prova-reg').click()
    A = pg.evaluate(AZIONI)
    ok(len(A) == 30, 'le azioni sono le ultime 30 (%d)' % len(A))
    ok(not [a for a in A if '4711' in a or 'privat' in a], 'nessun testo né etichetta del pulsante nelle azioni (%s)' % A[-1])
    ok(re.match(r'\d\d:\d\d:\d\d oggi button\.prova-reg$', A[-1]), 'azione = ora, schermata, tag.classe (%s)' % A[-1])
    ok(len(pg.evaluate(ERRORI)) == n_err, '31 clic non tolgono errori dal registro (%d)' % n_err)
    pg.evaluate("document.querySelector('button.prova-reg').remove()")

    # 7. Altro › I miei dati › «Problemi tecnici (N)»: anteprima, Condividi, Copia, Scarica, Svuota
    pg.evaluate("UI.altroSez = 'dati'; vai('altro'); 0"); pg.wait_for_timeout(200)
    n = len(pg.evaluate(ERRORI))
    link = pg.get_by_role('button', name='Problemi tecnici (%d)' % n)
    ok(link.count() == 1, 'in Altro › I miei dati c’è «Problemi tecnici (%d)»' % n)
    ok(pg.get_by_role('button', name='Segnala un blocco').count() == 0, 'niente più «Segnala un blocco» (un solo ingresso)')
    link.click(); pg.wait_for_selector('.foglio pre.registro-anteprima')
    ant = pg.inner_text('.foglio pre.registro-anteprima')
    ok(ant.startswith('Il mio calendario · v') and '== Problemi (%d) ==' % n in ant and '== Ultime azioni' in ant and 'Salvataggio: idb' in ant,
       'anteprima: versione, problemi, azioni e modo di salvataggio')
    ok('×3' in ant and '[console·avviso]' in ant, 'anteprima: ripetizioni e livello leggibili')
    pg.evaluate("navigator.share = async d => { window.__condiviso = d.text; }; 0")
    pg.locator('.foglio button', has_text='Condividi').click(); pg.wait_for_function('() => !!window.__condiviso')
    ok(pg.evaluate('window.__condiviso').startswith('Il mio calendario · v'), '«Condividi» passa il registro al foglio di condivisione')
    pg.locator('.foglio button', has_text='Copia').click(); pg.wait_for_timeout(200)
    ok('== Problemi (' in pg.evaluate('navigator.clipboard.readText()'), '«Copia» mette il registro negli appunti')
    with pg.expect_download() as dl:
        pg.locator('.foglio button', has_text='Scarica .txt').click()
    f = dl.value
    ok(re.match(r'registro-calendario-\d{4}-\d\d-\d\d\.txt$', f.suggested_filename) and '== Problemi (' in open(f.path(), encoding='utf-8').read(),
       '«Scarica .txt» salva il registro (%s)' % f.suggested_filename)
    pg.locator('.foglio button', has_text=re.compile('^Svuota$')).click()   # 16/12 R6a: c'è anche «Svuota l’uso»
    pg.locator('dialog.dialogo-sfondo[open] button', has_text='Svuota').click(); pg.wait_for_timeout(200)
    ok(pg.evaluate(ERRORI) == [] and '== Problemi (0) ==\nnessuno' in pg.inner_text('.foglio pre.registro-anteprima'), '«Svuota» (con conferma) azzera e aggiorna l’anteprima')
    ok(not pg.evaluate("() => document.documentElement.scrollWidth > innerWidth"), 'a 360 px niente scorrimento orizzontale')
    dim = [(round(x.bounding_box()['width']), round(x.bounding_box()['height'])) for x in pg.locator('.foglio .registro-azioni').first.locator('button').all()]   # 16/12 R6a: la seconda fila è del registro d’uso (test/uso_registro.py)
    ok(len(dim) == 4 and all(w >= 120 and 44 <= h_ <= 56 for w, h_ in dim), 'a 360 px le 4 azioni in 2×2, alte ≥ 44 px e su una riga (%s)' % dim)
    pg.locator('.foglio-testa button', has_text='Chiudi').click()   # U-150 (R2): niente da annullare → «Chiudi»
    inattesi = [e for e in pagina_err if not re.search('globale di prova|promessa di prova', e)]; inattesi = [e for i, e in enumerate(inattesi) if not (PROVOCATO in e and not any(PROVOCATO in x for x in inattesi[:i]))]   # una volta sola: un altro errore uguale non è quello provocato
    ok(not inattesi, 'nessun errore di pagina inatteso (%s)' % inattesi[:2])

    # 8. IndexedDB rotto → [archivio], l'app ripiega e si avvia
    ctx2 = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    ctx2.add_init_script("IDBFactory.prototype.open = function () { throw new DOMException('IDB di prova rotto', 'InvalidStateError'); };")
    pg3 = ctx2.new_page(); pg3.goto(url); pg3.wait_for_selector('.tabbar')
    a = [x for x in pg3.evaluate(ERRORI) if x['c'] == 'archivio']
    ok(a and 'IDB di prova rotto' in a[0]['m'] and a[0]['l'] == 'avviso' and pg3.evaluate('DB.modo') == 'ls', 'IndexedDB rotto → [archivio·avviso], salvataggio su localStorage')
    ctx2.close()

    # 9. avvio fallito: «Copia il registro» funziona senza chunk
    def rompi(route):
        r = route.fetch(); corpo = r.text().replace('await Stato.carica();', "await Stato.carica(); throw new Error('avvio di prova');", 1)
        route.fulfill(response=r, body=corpo)
    pg2 = ctx.new_page(); pg2.route('**/app.js*', rompi)
    pg2.goto(url); pg2.wait_for_selector('.vista-guasta')
    pg2.get_by_role('button', name='Copia il registro').click(); pg2.wait_for_timeout(300)
    cl = pg2.evaluate('navigator.clipboard.readText()')
    ok('[avvio]' in cl and 'avvio di prova' in cl, 'avvio fallito → «Copia il registro» copia l’errore [avvio]')
    b.close()
srv.shutdown()
print('TUTTO OK registro_errori: confini, ripetizioni, oscuramento, azioni senza testo, esportazione' if not err else 'FALLITO: ' + '; '.join(err))
