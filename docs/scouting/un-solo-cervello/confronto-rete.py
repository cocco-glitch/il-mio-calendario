"""N59, condizione di D per la messa online (27/12/2026): con una rete a 400 kbit/s il primo aggiornamento completo dura al più 2 secondi in più che per la versione online, e intanto l'app resta usabile.
Uso: PYTHONPATH=test python3 docs/scouting/un-solo-cervello/confronto-rete.py <dist di partenza, già installata> <dist online> <dist nuova> [giri, di solito 5]
Un server solo per tutto, compresso come GitHub Pages, che dà 50.000 byte al secondo in tutto (non per file). Ogni giro: browser nuovo con la versione di partenza installata, poi arriva l'altra; giri alternati.
Tempo = da «cerca aggiornamenti» a «pronto da attivare». Usabile = ogni 2 secondi si cambia sezione: quanto passa dal tocco alla schermata nuova, disegnata.
Poi la versione arrivata si attiva e l'app si riapre due volte, sempre a rete lenta: byte chiesti in 6 secondi e tempo fino alla barra. Lo scarico si paga una volta sola se restano quasi a zero. Con ACCESO=1 si riapre col layout nuovo acceso."""
import gzip, http.server, os, socketserver, statistics, sys, threading, time
from playwright.sync_api import sync_playwright
from comune import ruolo_url
PARTENZA, ONLINE, NUOVA = sys.argv[1:4]; GIRI = int(sys.argv[4]) if len(sys.argv) > 4 else 5; RITMO = 50000; ACCESO = os.environ.get('ACCESO') == '1'
class S: cartella = PARTENZA; lento = False; libero = 0.0; dati = 0; blocco = threading.Lock(); memo = {}
class H(http.server.SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(s, *a): pass
    def do_GET(s):
        f = os.path.join(S.cartella, s.path.split('?')[0].lstrip('/') or 'index.html'); k = (f, os.path.exists(f) and os.path.getmtime(f))
        if not k[1] or os.path.isdir(f): s.send_response(404); s.send_header('Content-Length', '0'); s.end_headers(); return
        if k not in S.memo: x = open(f, 'rb').read(); S.memo[k] = (gzip.compress(x, 9), True) if f.endswith(('.js', '.css', '.html', '.json', '.svg', '.webmanifest', '.txt')) else (x, False)
        x, z = S.memo[k]; s.send_response(200); s.send_header('Content-Type', s.guess_type(f)); s.send_header('Content-Length', str(len(x))); z and s.send_header('Content-Encoding', 'gzip'); s.end_headers()
        for i in range(0, len(x), 4000):
            b = x[i:i + 4000]
            if S.lento:
                with S.blocco: S.libero = max(S.libero, time.monotonic()) + (len(b) + (300 if not i else 0)) / RITMO; S.dati += len(b); a = S.libero - time.monotonic()   # 300 byte: intestazioni di domanda e risposta
                if a > 0: time.sleep(a)
            s.wfile.write(b)
class Server(socketserver.ThreadingTCPServer):
    daemon_threads = True; request_queue_size = 128
    def handle_error(s, *a):
        if not isinstance(sys.exc_info()[1], ConnectionError): super().handle_error(*a)
srv = Server(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); BASE = 'http://127.0.0.1:%d/' % srv.server_address[1]
AVVIA = """async () => { const r = await navigator.serviceWorker.getRegistration(); window.__t = performance.now(); window.__fine = 0; window.__esito = ''; await r.update(); const w = r.installing || r.waiting; const f = () => { if (w.state !== 'installing' && !__fine) { __fine = performance.now() - __t; __esito = w.state; } }; w.addEventListener('statechange', f); f(); }"""
TOCCA = "async s => { const a = performance.now(); vai(s); do await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); while (document.querySelector('main').innerText.trim().length <= 20 && performance.now() - a < 9000); return performance.now() - a; }"
def giro(b, dist):
    S.cartella, S.lento = PARTENZA, False; c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce'); g = c.new_page(); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
    g.evaluate("async () => { await navigator.serviceWorker.register('sw.js'); await navigator.serviceWorker.ready; }"); g.reload(); g.wait_for_function('() => !!navigator.serviceWorker.controller'); S.cartella, S.lento, S.dati, S.libero = dist, True, 0, 0.0; g.evaluate(AVVIA); tocchi = []
    for i in range(400):
        tocchi.append(g.evaluate(TOCCA, ('cal', 'studio', 'biblioteca', 'oggi')[i % 4]))
        try: g.wait_for_function('() => __fine', timeout=2000); break
        except Exception as e:
            if 'Timeout' not in type(e).__name__: raise
    r = g.evaluate('() => [__fine / 1000, __esito]'); dati = S.dati; g.evaluate("async () => { const r = await navigator.serviceWorker.getRegistration(); if (r.waiting) await new Promise(ok => { navigator.serviceWorker.addEventListener('controllerchange', ok); r.waiting.postMessage('salta'); }); }")
    if ACCESO and dist == NUOVA: g.evaluate("() => localStorage.setItem('imc-rami', '1')")
    riapre = []
    for _ in range(2):
        g.goto('about:blank'); S.dati = 0; t = time.monotonic(); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.rm-ing' if ACCESO and dist == NUOVA else '.tabbar'); t = time.monotonic() - t; g.wait_for_timeout(6000); riapre.append((S.dati, round(t * 1000)))
    S.lento = False; c.close(); return r[0], r[1], dati, max(tocchi), len(tocchi), riapre
with sync_playwright() as p:
    b = p.chromium.launch(); t = {ONLINE: [], NUOVA: []}
    for n in range(GIRI):
        for d in ((ONLINE, NUOVA) if n % 2 == 0 else (NUOVA, ONLINE)): r = giro(b, d); t[d].append(r); print('  giro %d, %s: %.2f s, %s, %d byte, tocco più lento %.0f ms su %d; riaperture (byte, ms): %s' % (n + 1, 'nuova ' if d == NUOVA else 'online', *r), flush=True)
    b.close()
srv.shutdown(); m = {d: statistics.median(x[0] for x in v) for d, v in t.items()}; diff = m[NUOVA] - m[ONLINE]; lento = {d: max(x[3] for x in v) for d, v in t.items()}; bene = diff <= 2 and all(x[1] == 'installed' for v in t.values() for x in v) and lento[NUOVA] < 1000
print('%s: online %.2f s, nuova %.2f s, differenza %+.2f s (al più 2); tocco più lento %.0f e %.0f ms' % ('TUTTO OK' if bene else 'FALLITO', m[ONLINE], m[NUOVA], diff, lento[ONLINE], lento[NUOVA])); sys.exit(0 if bene else 1)
