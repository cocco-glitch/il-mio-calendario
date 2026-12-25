"""25/12/2026 (dalla caccia dopo 6g.1.ab: «dall'errore al sistema»): dove l'app svuota il dispositivo da sola, ciò che cambia fra il controllo e la cancellazione non si perde. 360 px, Drive finto, dati inventati.
- V1 cambio di account: una modifica dell'account di prima fatta dopo il controllo, da questa finestra (a) o da un'altra (b): ci si ferma e si dice, il dato resta; V2 senza modifiche il cambio procede e svuota.
Uso: python3 test/svuota_account.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)
SALVA = "async id => { await Stato.salva({ id, type: 'task', updatedAt: 0, titolo: id }); await Stato.scritto(); }"
CAMBIO = "() => Privacy.primaDiUnire('altra@prova.it').then(v => 'svuotato:' + v, e => e.message)"
with sync_playwright() as p:
    b = p.chromium.launch()
    def app():
        d = Drive(); pg = dispositivo(b, BASE, d); pg.set_viewport_size({'width': 360, 'height': 780}); pg.evaluate("() => Drive.sincronizza(true)"); pg.wait_for_function("() => Drive.stato.sync === 'ok'")
        pg.evaluate(SALVA, 'prima'); pg.evaluate("async () => { await caricaChunk('proteggi.js', () => typeof Proteggi !== 'undefined'); for (let i = 0; i < 20 && Drive.nonSpediti(Drive.stato.email); i++) { await Drive.sincronizza(false); await new Promise(r => setTimeout(r, 200)); } }"); return d, pg
    d, pg = app(); r = pg.evaluate(CAMBIO); ok(r == 'svuotato:true' and not pg.evaluate("() => !!Stato.prendi('prima')") and 'prima' in d.record(), 'V2 tutto su Drive: il cambio procede e svuota', r); pg.context.close()
    for n in 'ab':
        d, pg = app(); due = dispositivo(b, BASE, d, ctx=pg.context) if n == 'b' else None
        if due: due.evaluate("() => { window.__senzaRete = true; }")
        pg.evaluate("() => { const v = Proteggi.cambio; window.__k = 0; Proteggi.cambio = async e => { await v(e); if (!__k++) { __pausa = 1; await new Promise(r => { window.__via = r; }); } }; window.__pausa = 0; window.__r = 0; (%s)().then(x => { window.__r = x; }); }" % CAMBIO); pg.wait_for_function('() => window.__pausa')
        (due or pg).evaluate(SALVA, 'tardi'); pg.evaluate('() => __via()'); pg.wait_for_function('() => window.__r', timeout=30000); r = pg.evaluate('() => __r'); c = pg.evaluate("() => !!Stato.prendi('tardi')")
        ok(c and '1 modifica' in r and 'Rientra con' in r, 'V1 (%s) modifica dopo il controllo: ci si ferma, si dice, il dato resta' % n, [r, c]); pg.context.close()
    b.close()
srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
