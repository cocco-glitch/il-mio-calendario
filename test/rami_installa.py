"""N59 (27/12/2026, condizione A3 di D): i pezzi del layout nuovo si scaricano in sottofondo con la versione nuova. Se UNO non arriva, la versione di prima continua
a funzionare (anche senza rete) e al tentativo dopo la nuova si installa. Un giro per ogni pezzo, con un server che ne rifiuta uno alla volta; in tutto pesano al più quanto deciso da D."""
import glob, gzip, http.server, os, re, socketserver, sys, threading
from playwright.sync_api import sync_playwright
from comune import ruolo_url, attesa
DIST = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist'); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
class S: versione = 0; manca = ''; spento = False; rifiutati = 0
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=DIST, **k)
    def log_message(s, *a): pass
    def do_GET(s):
        via = s.path.split('?')[0]
        if S.spento or (S.manca and via.endswith('/' + S.manca)): S.rifiutati += 1; s.send_error(503); return
        if via.endswith('/sw.js') and S.versione:   # una versione nuova: stesso contenuto, nome della copia diverso
            t = re.sub(r"(const CACHE = 'imc-[^']*)'", r"\1-prova%d'" % S.versione, open(os.path.join(DIST, 'sw.js'), encoding='utf-8').read(), count=1).encode()
            s.send_response(200); s.send_header('Content-Type', 'text/javascript'); s.send_header('Content-Length', str(len(t))); s.end_headers(); s.wfile.write(t); return
        super().do_GET()
class Server(socketserver.ThreadingTCPServer):
    def handle_error(s, *a):   # il browser che lascia a metà uno scaricamento è ciò che si prova; il resto si vede
        if not isinstance(sys.exc_info()[1], ConnectionError): super().handle_error(*a)
srv = Server(('127.0.0.1', 0), H); srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start(); BASE = 'http://127.0.0.1:%d/' % srv.server_address[1]
PEZZI = sorted(os.path.basename(f) for f in glob.glob(os.path.join(DIST, '*rami*.js')) + glob.glob(os.path.join(DIST, 'home-nuova.js')))
AGGIORNA = """async () => { const r = await navigator.serviceWorker.getRegistration(); await r.update().catch(() => 0); const w = r.installing; if (w) await new Promise(ok => { const f = () => { if (w.state !== 'installing') ok(); }; w.addEventListener('statechange', f); f(); });
  return [!!r.waiting, !!navigator.serviceWorker.controller, (await caches.keys()).filter(k => /-prova/.test(k)).length]; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce'); g = c.new_page()
    g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar'); g.evaluate("async () => { await navigator.serviceWorker.register('sw.js'); await navigator.serviceWorker.ready; }"); g.reload(); g.wait_for_function('() => !!navigator.serviceWorker.controller'); regge = riprova = 0; note = []
    for i, pezzo in enumerate(PEZZI, 1):
        S.versione, S.manca, S.rifiutati = i, pezzo, 0; era = g.evaluate("async () => !!(await navigator.serviceWorker.getRegistration()).waiting"); r = g.evaluate(AGGIORNA); fallita = S.rifiutati > 0 and r[1]
        S.spento = True; g.reload(); viva = attesa(g.wait_for_selector, '.tabbar', timeout=15000); S.spento, S.manca = False, ''   # senza server: risponde la copia della versione di prima
        su = g.evaluate(AGGIORNA); nuova = g.evaluate("async n => { const c = (await caches.keys()).find(k => k.endsWith('-prova' + n)); return !!c && !!(await (await caches.open(c)).match(n && new URL(%r, location.href).href, { ignoreSearch: true })); }" % pezzo, i)
        regge += bool(fallita and viva); riprova += bool(su[0] and nuova); note.append((pezzo, era, r, S.rifiutati, viva, su, nuova))
    # 01/01: 13 pezzi, si sono aggiunti crea-rami.js (N75.1), argomento-rami.js (N92) e coda-rami.js (N122); devono reggere tutti
    n = len(PEZZI); ok(n == 13 and regge == n, 'A3 manca un pezzo: la versione di prima regge, anche senza rete, %d su %d' % (regge, n), note); ok(riprova == n, 'A3 al tentativo dopo la versione nuova si installa col pezzo che mancava, %d su %d' % (riprova, n), note)
    kb = sum(len(gzip.compress(open(os.path.join(DIST, f), 'rb').read(), 9)) for f in PEZZI) / 1024; print('  misura  i %d pezzi del layout nuovo pesano %.1f KB compressi' % (n, kb)); b.close()
srv.shutdown(); print('TUTTO OK rami_installa' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
