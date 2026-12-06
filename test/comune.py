"""Aiuti condivisi degli E2E (R15, U-121). Uso: `from comune import servi, chiudi_rete` (python mette test/ nel percorso).

- servi(): server statico di dist/ su una porta scelta dal sistema (porta 0): due test in parallelo, o un altro agente
  sulla stessa macchina, non si contendono più 8765/8767/... Restituisce (server, base) con base = 'http://HOST:PORTA/'.
- chiudi_rete(ctx): con IMC_RETE_CHIUSA=1 rifiuta ogni richiesta verso un host non locale (page.route), così un E2E
  non dipende da Internet e non parla con servizi veri per sbaglio. Da chiamare SUBITO dopo new_context, prima delle
  route finte del test: Playwright prova per prime le route registrate per ultime, quindi i finti Drive/AI vincono e
  il blocco vede solo ciò che nessun finto ha servito. pdf.js da cdnjs passa se il gancio PDFJS_DIR lo serve in locale.
- ruolo_url(url, ruolo): K-12, aggiunge `ruolo=ospite|owner` all'indirizzo (vale solo su 127.0.0.1/localhost/file:).
"""
import os, http.server, threading, functools
from urllib.parse import urlsplit

RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
LOCALI = ('127.0.0.1', '127.0.0.2', 'localhost', '[::1]')
RETE_CHIUSA = os.environ.get('IMC_RETE_CHIUSA') == '1'


def servi(radice=RADICE, host='127.0.0.1'):
    """Serve `radice` in HTTP/1.1 su host:porta libera, in un thread. Restituisce (srv, 'http://host:porta/')."""
    http.server.ThreadingHTTPServer.request_queue_size = 128   # Windows: coda più ampia per i caricamenti in parallelo
    gestore = type('Gestore', (http.server.SimpleHTTPRequestHandler,), {'protocol_version': 'HTTP/1.1', 'log_message': lambda *a: None})
    srv = http.server.ThreadingHTTPServer((host, 0), functools.partial(gestore, directory=radice))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, 'http://%s:%d/' % (host, srv.server_address[1])


def locale(url):
    """True per data:, blob:, file: e per gli host di prova (127.0.0.x, localhost, *.localhost)."""
    s = urlsplit(url)
    if s.scheme in ('data', 'blob', 'file', 'about', 'chrome-extension'): return True
    h = (s.hostname or '').lower()
    return h in LOCALI or h.startswith('127.') or h.endswith('.localhost')


def chiudi_rete(ctx, forza=False):
    """Con IMC_RETE_CHIUSA=1 (o forza=True) blocca gli host non locali. Restituisce la lista degli indirizzi bloccati."""
    bloccati = []
    if not (RETE_CHIUSA or forza): return bloccati
    pdfjs = bool(os.environ.get('PDFJS_DIR'))
    def filtro(r):
        u = r.request.url
        if locale(u) or (pdfjs and u.startswith('https://cdnjs.cloudflare.com/ajax/libs/pdf.js/')): r.fallback(); return
        bloccati.append(u); r.abort('blockedbyclient')
    ctx.route('**/*', filtro)
    return bloccati


def ruolo_url(url, ruolo):
    """K-12: 'http://h/index.html#x' → 'http://h/index.html?ruolo=ospite#x'."""
    base, _, frammento = url.partition('#')
    return base + ('&' if '?' in base else '?') + 'ruolo=' + ruolo + ('#' + frammento if frammento else '')
