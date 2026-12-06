# test/ci/rete_chiusa.py — R15 U-038 (06/12): proxy che rifiuta tutto, per eseguire gli E2E in CI con la rete esterna
# chiusa come nel container dove sono stati scritti e verificati (lì https_proxy risponde 403 ai CONNECT e Chromium
# dà net::ERR_TUNNEL_CONNECTION_FAILED, l'errore che alcuni test ignorano). Senza, in CI lo script vero di Google
# (accounts.google.com/gsi/client) e gli altri host esterni si caricherebbero e i test girerebbero in un'altra situazione.
# Uso: python3 test/ci/rete_chiusa.py 8899 &   poi   https_proxy=http://127.0.0.1:8899 no_proxy=localhost,127.0.0.1,::1
import socketserver, sys

class Rifiuta(socketserver.StreamRequestHandler):
    def handle(self):
        try:
            self.rfile.readline(65536)
            self.wfile.write(b'HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
        except OSError:
            pass

class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

porta = int(sys.argv[1]) if len(sys.argv) > 1 else 8899
with Server(('127.0.0.1', porta), Rifiuta) as s:
    print('rete chiusa: proxy che rifiuta su 127.0.0.1:%d' % porta, flush=True)
    s.serve_forever()
