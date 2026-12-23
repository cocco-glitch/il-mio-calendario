"""S1 (23/12/2026): scollegare un dispositivo in due modi. Drive finto, dati inventati.
- «Salva e scollega»: quello di prima (riparo_account.py, C-6): spedisce ciò che è solo lì, poi si svuota ed esce.
- «Scollega subito» (perso o rubato): seconda conferma che dice che cosa si perde; alla prossima sync non parte più niente, si svuota ed esce, anche se il file
  del chunk non si carica o se il caricamento su Drive è guasto; gli altri dispositivi non perdono nulla.
- Chi era già stato scollegato con «Salva» si può ancora scollegare subito. A 360 px e testo 1,25 la scelta si legge intera.
Uso: python3 test/scollega_dispositivo.py"""
import http.server, os, socketserver, sys, threading
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive_finto import Drive, dispositivo, a_mano, sync, tutto_su, crea, vede
DIST = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist'); FOTO = os.environ.get('FOTO'); err = []
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=DIST, **k)
    def log_message(s, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), H); srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start(); base = 'http://127.0.0.1:%d/' % srv.server_address[1]
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch()
    def coppia():
        d = Drive(); a = dispositivo(b, base, d); c = dispositivo(b, base, d); a_mano(a); a_mano(c); sync(a); tutto_su(c); tutto_su(a); return d, a, c, c.evaluate('() => Privacy.idDispositivo()')
    def scheda(a):
        a.set_viewport_size({'width': 360, 'height': 780}); a.evaluate("() => { const i = imp(); i.scala = 1.25; void Stato.salva(i); applicaTema(); UI.altroSez = 'dati'; vai('altro'); }"); a.locator('[data-scollega]').first.wait_for()
    def fermo(a): a.wait_for_function("() => document.getAnimations().every(x => x.playState !== 'running' || x.effect.getTiming().iterations === Infinity)")
    def intero(a, dove): return a.evaluate("s => [...document.querySelectorAll(s)].every(x => { const r = x.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1 && x.scrollWidth <= x.clientWidth + 1 && [x, ...x.querySelectorAll('*')].every(y => y.scrollHeight <= y.clientHeight + 1 || getComputedStyle(y).display === 'inline'); })", dove)
    d, a, c, idc = coppia(); scheda(a); a.locator('[data-scollega]').first.click(); a.get_by_role('button', name='Salva e scollega').wait_for()
    ok(a.get_by_role('button', name='Scollega subito').count() == 1 and 'perso o rubato' in a.inner_text('body') and intero(a, '[role="dialog"] button'), 'due scelte, spiegate, intere a 360 px con testo 1,25')
    fermo(a)
    if FOTO: a.screenshot(path=FOTO + '/s1-scelta.png')
    a.get_by_role('button', name='Scollega subito').click(); a.get_by_text('Si perde ciò che è stato fatto lì').wait_for(); ok('chiudi anche la sessione Google' in a.inner_text('body') and 'Ultimo accesso visto' in a.inner_text('body'), 'la seconda conferma dice che cosa si perde e di chiudere la sessione Google')
    fermo(a)
    if FOTO: a.screenshot(path=FOTO + '/s1-conferma.png')
    a.get_by_role('button', name='Annulla', exact=True).click(); ok(a.evaluate('i => !Stato.prendi(i).revocato', idc), 'Annulla: non succede niente')
    a.locator('[data-scollega]').first.click(); a.get_by_role('button', name='Scollega subito').click(); a.get_by_text('Si perde ciò che è stato fatto lì').wait_for(); a.get_by_role('button', name='Scollega subito').last.click()
    a.wait_for_function("i => Stato.prendi(i).revocato === 'subito'", arg=idc); ok('scollegato subito' in a.inner_text('main') and a.locator('[data-scollega]').count() == 0, 'l\'elenco lo dice e non lo richiede'); tutto_su(a)
    crea(c, 'segreto', 'scritto dal ladro'); d.log.clear(); sync(c); c.wait_for_function('() => !Drive.collegato', timeout=8000)
    ok('segreto' not in d.record() and not [x for x in d.log if x.startswith(('POST', 'PATCH'))], 'dal dispositivo scollegato subito non parte più niente (%s)' % [x for x in d.log if not x.startswith('GET')])
    ok(vede(c, 'segreto') is None and c.evaluate("async () => (await DB.apri()).every(r => ['impostazioni', 'categoria'].includes(r.type))"), 'lì è vuoto, anche sul disco'); sync(a); ok(a.evaluate("() => Stato.tutti('dispositivo').length") >= 2 and not (a.errori + c.errori), 'qui non si perde niente, nessun errore %s' % (a.errori + c.errori)[:2]); a.context.close(); c.context.close()
    print('Drive guasto in scrittura e chunk che non arriva'); d, a, c, idc = coppia(); a.evaluate("async i => { const r = Stato.prendi(i); r.revocato = 'subito'; await Stato.salva(r); }", idc); tutto_su(a)
    crea(c, 'solo', 'x'); d.prima = lambda m, u, x: (500, 'guasto') if u.startswith('/upload/') else None; c.context.route('**/fonti-indice.js*', lambda r: r.abort()); sync(c)
    c.wait_for_function('() => !Drive.collegato', timeout=8000); ok(vede(c, 'solo') is None, 'si svuota ed esce lo stesso'); d.prima = None; a.context.close(); c.context.close()
    print('Prima «Salva», poi si scopre che è rubato'); d, a, c, idc = coppia(); scheda(a); a.locator('[data-scollega]').first.click(); a.get_by_role('button', name='Salva e scollega').click(); a.wait_for_function('i => Stato.prendi(i).revocato === true', arg=idc)
    x = a.locator('[data-scollega]').first; ok(x.inner_text() == 'Scollega subito', 'resta «Scollega subito»'); x.click(); a.get_by_text('Si perde ciò che è stato fatto lì').wait_for(); a.get_by_role('button', name='Scollega subito').last.click(); a.wait_for_function("i => Stato.prendi(i).revocato === 'subito'", arg=idc); ok(not a.errori, 'e passa a «subito»'); a.context.close(); c.context.close(); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
