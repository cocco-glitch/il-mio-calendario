"""U-009 (09/12), passo S: (1) senza Drive collegato non c'era modo di cancellare i dati da questo dispositivo;
(2) «Esci e cancella» cancellava anche se l'ultima sincronizzazione falliva (offline, errore): le modifiche non
ancora su Drive andavano perse. Ora «Cancella i dati da qui» c'è anche senza Drive (dice che i dati si perdono e
offre il backup), e con la sincronizzazione non riuscita «Esci e cancella» non tocca nulla e lo dice."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
C = "() => !!Stato.prendi('task-u009')"

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("Stato.salva({ id: 'task-u009', type: 'task', updatedAt: 0, titolo: 'Da tenere', priorita: 0, fatto: false }); 0")
    # (2) Drive «collegato» ma la sincronizzazione non riesce: Esci e cancella non cancella
    pg.evaluate("() => { Drive.stato.email = 'prova@example.com'; Drive.sincronizza = async () => { Drive.stato.sync = 'offline'; }; Drive.logout = () => { window.__uscito = true; }; }")
    pg.evaluate("() => Privacy.esci(true).catch(e => (window.__e = String(e)))")
    try: pg.wait_for_function("() => [...document.querySelectorAll('#avvisi .avviso')].some(a => /non cancello nulla/i.test(a.textContent))", timeout=5000); avv = True
    except Exception: avv = False
    ok(avv, 'sync non riuscita: un avviso dice che non cancella nulla')
    ok(pg.evaluate(C) and not pg.evaluate("!!window.__uscito"), 'sync non riuscita: «Esci e cancella» non cancella e non esce')
    pg.evaluate("() => { Drive.stato.email = ''; Drive.stato.sync = 'spento'; }")
    # (1) senza Drive: «Cancella i dati da qui» in Altro › I miei dati
    pg.evaluate("UI.altroSez = 'dati'; vai('altro'); 0"); pg.wait_for_selector('button:has-text("Esporta backup")')
    btn = pg.get_by_role('button', name='Cancella i dati da qui', exact=True)
    ok(btn.count() == 1, 'senza Drive c\'è «Cancella i dati da qui» (%d)' % btn.count())
    if btn.count():
        btn.click(); pg.wait_for_selector('dialog[open]')
        t = pg.inner_text('dialog[open]')
        ok('si perdono' in t and 'backup' in t.lower(), 'l\'avviso dice che senza Drive i dati si perdono e propone il backup: %s' % t.replace('\n', ' ')[:200])
        ok('Il backup non contiene i PDF della Biblioteca né le registrazioni audio.' in t, 'la conferma dice che cosa il backup non salva (25/12)')
        with pg.expect_navigation(timeout=20000):
            pg.locator('dialog[open] button', has_text='Cancella i dati').click()
        pg.wait_for_selector('.tabbar')
        ok(not pg.evaluate(C), 'confermato: i dati di questo dispositivo sono cancellati')
    ok(not js, 'nessun errore JS: %s' % js[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
