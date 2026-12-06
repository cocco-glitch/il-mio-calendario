"""R16 allineamento (06/12/2026), interventi 3 e 4.
- 3: attivare lo specchio Google Calendar con un errore dice il messaggio di erroreGC (come gli altri interruttori),
  non «Specchio: <errore grezzo>»; senza accesso chiede di autorizzare Google Calendar.
- 4: ogni avviso «solo al tocco» ha un pulsante vero, con un nome, raggiungibile con Tab: «Apri» se non ne ha uno suo
  (promemoria 🔔, task che scade, …), «Backup» sull'archivio ridotto, «Crea» sul collegamento a un appunto che non c'è,
  «Scrivi» sulla richiesta del riassunto. Il pulsante fa l'azione; due avvisi semplici dopo non lo cacciano."""
import functools, http.server, os, threading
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
def aspetta(pg, js, t=3000):
    try: pg.wait_for_function(js, timeout=t); return True
    except Exception: return False
def clic(loc):
    if loc.count() == 0: return False
    loc.first.click(); return True
AVVISI = "() => Array.from(document.querySelectorAll('#avvisi .avviso'), x => x.textContent)"
def avviso_con(pg, testo, t=3000):
    try: pg.wait_for_function("t => Array.from(document.querySelectorAll('#avvisi .avviso')).some(a => a.textContent.includes(t))", arg=testo, timeout=t); return True
    except Exception: return False
def pulsante(pg, testo, nome):
    return pg.locator('#avvisi .avviso', has_text=testo).get_by_role('button', name=nome, exact=True)
def chiudi_tutto(pg):
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo, .dialogo-sfondo').forEach(e => e.remove()); document.querySelectorAll('#avvisi .avviso').forEach(e => e.remove()); }")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar'); pg.wait_for_timeout(500)
    chiudi_tutto(pg)

    # 4. Regola generale: un avviso con solo alTocco ha il pulsante «Apri», con Tab e Invio
    pg.evaluate("() => { window.__ap = 0; avviso('Solo tocco di prova', 8000, () => { window.__ap++; }); }")
    bt = pulsante(pg, 'Solo tocco di prova', 'Apri')
    ok(bt.count() == 1, '4: avviso con solo alTocco → pulsante «Apri» (%s)' % pg.evaluate(AVVISI))
    pg.evaluate("() => document.activeElement && document.activeElement.blur()")
    for _ in range(80):
        pg.keyboard.press('Tab')
        if pg.evaluate("() => document.activeElement && document.activeElement.classList.contains('avviso-azione')"): break
    ok(pg.evaluate("() => document.activeElement && document.activeElement.textContent") == 'Apri', '4: «Apri» si raggiunge con Tab')
    pg.keyboard.press('Enter')
    ok(pg.evaluate("window.__ap") == 1 and pg.locator('#avvisi .avviso', has_text='Solo tocco di prova').count() == 0, '4: Invio su «Apri» fa l’azione una volta e chiude l’avviso')
    pg.evaluate("() => { avviso('Da aprire', 8000, () => {}); avviso('Semplice uno'); avviso('Semplice due'); }")
    ok(pg.locator('#avvisi .avviso', has_text='Da aprire').count() == 1, '4: due avvisi semplici dopo non cacciano l’avviso con «Apri» (%s)' % pg.evaluate(AVVISI))
    pg.evaluate("() => avviso('Resta annulla · tocca per annullare', 6000, () => {})")
    ok(pulsante(pg, 'Resta annulla', 'Annulla').count() == 1 and pulsante(pg, 'Resta annulla', 'Apri').count() == 0, '4: «· tocca per annullare» resta «Annulla», non diventa «Apri»')
    chiudi_tutto(pg)

    # 4. 09-main: promemoria 🔔 di un evento e task «scade adesso» → «Apri» apre l'editor
    pg.evaluate("""() => { const n = Date.now();
      Stato.salva({ id: 'r16a-ev', type: 'evento', updatedAt: 0, titolo: 'Lezione promemoria', inizio: dtStr(new Date(n + 5 * 60000)), fine: dtStr(new Date(n + 65 * 60000)), tuttoIlGiorno: false, promemoria: [10] });
      Stato.salva({ id: 'r16a-tk', type: 'task', updatedAt: 0, titolo: 'Consegna relazione', priorita: 0, fatto: false, scadenza: dtStr(new Date(n - 60000)) });
      localStorage.setItem('imc-ultimo-controllo', String(n - 10 * 60000)); controllaAvvisi(); }""")
    ok(pulsante(pg, 'Lezione promemoria', 'Apri').count() == 1, '4: promemoria 🔔 con il pulsante «Apri» (%s)' % pg.evaluate(AVVISI))
    ok(pulsante(pg, 'Consegna relazione', 'Apri').count() == 1, '4: task «scade adesso» con il pulsante «Apri»')
    if clic(pulsante(pg, 'Lezione promemoria', 'Apri')):
        ok(aspetta(pg, "() => Array.from(document.querySelectorAll('.foglio input')).some(i => i.value === 'Lezione promemoria')"), '4: «Apri» del promemoria apre l’evento')
        pg.keyboard.press('Escape'); pg.wait_for_timeout(200); chiudi_tutto(pg) if pg.locator('.foglio-sfondo').count() else None
    if clic(pulsante(pg, 'Consegna relazione', 'Apri')):
        ok(aspetta(pg, "() => Array.from(document.querySelectorAll('.foglio input')).some(i => i.value === 'Consegna relazione')"), '4: «Apri» del task apre il promemoria')
    chiudi_tutto(pg)

    # 4. 07-appunti: collegamento [[…]] a un appunto che non c'è → «Crea» lo crea con quel titolo
    pg.evaluate("() => { const d = document.createElement('div'); d.id = 'r16a-link'; d.innerHTML = conLink('vedi [[Appunto fantasma]]'); document.body.appendChild(d); attivaLink(d); d.querySelector('a.ap-link').click(); }")
    ok(pulsante(pg, 'Appunto fantasma', 'Crea').count() == 1, '4: appunto mancante → pulsante «Crea» (%s)' % pg.evaluate(AVVISI))
    if clic(pulsante(pg, 'Appunto fantasma', 'Crea')):
        ok(aspetta(pg, "() => Array.from(document.querySelectorAll('.visore input')).some(i => i.value === 'Appunto fantasma')"), '4: «Crea» apre un appunto nuovo con quel titolo')
    pg.evaluate("() => document.getElementById('r16a-link')?.remove()"); chiudi_tutto(pg)

    # 4. 07-appunti: richiesta del riassunto dopo un appunto lungo → «Scrivi» riapre sul riassunto
    pg.evaluate("() => { vai('appunti'); apriAppunto(undefined, { titolo: 'Appunto lungo' }); }")
    pg.wait_for_selector('.appunto-testo')
    pg.fill('.appunto-testo', 'Il calore latente è l’energia scambiata durante un cambio di stato. ' * 8)
    pg.click('.visore-testa button:has-text("Chiudi")'); pg.wait_for_timeout(500)
    if pg.locator('dialog.dialogo-sfondo[open]').count(): pg.keyboard.press('Escape')
    ok(avviso_con(pg, 'riassunto in 2-3 frasi', 4000) and pulsante(pg, 'riassunto in 2-3 frasi', 'Scrivi').count() == 1, '4: richiesta del riassunto con il pulsante «Scrivi» (%s)' % pg.evaluate(AVVISI))
    if clic(pulsante(pg, 'riassunto in 2-3 frasi', 'Scrivi')):
        ok(aspetta(pg, "() => { const r = document.querySelector('.visore .appunto-riassunto'); return !!r && document.querySelector('.visore input').value === 'Appunto lungo'; }"), '4: «Scrivi» riapre l’appunto con il riassunto')
    chiudi_tutto(pg)

    # 3. 08-viste: attivare lo specchio Google Calendar con un errore → messaggio di erroreGC
    pg.evaluate("""() => { window.__login = 0; Drive.login = () => { window.__login++; };
      GCal.allinea = () => Promise.reject(new Error(window.__errGC)); window.__errGC = 'HTTP 500 prova';
      const i = imp(); i.gcal = false; Stato.salva(i); UI.altroSez = 'calendario'; vai('altro'); }""")
    riga = lambda: pg.locator('.widget-riga', has_text='Specchio su Google Calendar').locator('label.interruttore')
    riga().click()
    ok(avviso_con(pg, 'Google Calendar non aggiornato. Google ha un guasto momentaneo', 6000), '3: errore all’attivazione → «Google Calendar non aggiornato. …» di erroreGC, tradotto (intervento 2; prima «: HTTP 500 prova») (%s)' % pg.evaluate(AVVISI))
    ok(not any(a.startswith('Specchio: ') for a in pg.evaluate(AVVISI)), '3: niente più «Specchio: <errore grezzo>»')
    riga().click(); pg.wait_for_timeout(200)   # spegne
    pg.evaluate("() => { window.__errGC = 'NOLOGIN'; window.__login = 0; document.querySelectorAll('#avvisi .avviso').forEach(e => e.remove()); }")
    riga().click()
    ok(avviso_con(pg, 'Autorizza Google Calendar e riprova.', 6000) and pg.evaluate('window.__login') >= 2, '3: senza accesso → «Autorizza Google Calendar e riprova.» e nuovo accesso (%s)' % pg.evaluate(AVVISI))
    chiudi_tutto(pg)
    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    ctx.close()

    # 4. 09-main: archivio ridotto (IndexedDB rotto) → «Backup» porta ad Altro › Dati
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    ctx.add_init_script("""(() => { const o = IDBFactory.prototype.open;
      IDBFactory.prototype.open = function (...a) { if (a[0] === 'il-mio-calendario') throw new DOMException('IDB di prova rotto', 'InvalidStateError'); return o.apply(this, a); }; })();""")
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    ok(avviso_con(pg, 'Archivio ridotto', 4000) and pulsante(pg, 'Archivio ridotto', 'Backup').count() == 1, '4: archivio ridotto con il pulsante «Backup» (%s)' % pg.evaluate(AVVISI))
    if clic(pulsante(pg, 'Archivio ridotto', 'Backup')):
        ok(pg.evaluate("UI.scheda === 'altro' && UI.altroSez === 'dati'"), '4: «Backup» apre Altro › Dati (%s)' % pg.evaluate("[UI.scheda, UI.altroSez]"))
    ok(not pagina_err, 'nessun errore di pagina, archivio ridotto (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
