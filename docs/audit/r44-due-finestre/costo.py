"""Costo di un salvataggio: un record alla volta e 200 insieme, a giri alterni fra la versione di oggi e quella con la cura."""
import sys,os,statistics as st
# uso: costo.py <dist di oggi> <dist con la cura>
import functools,http.server,threading
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
def servi(d): s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=d)); threading.Thread(target=s.serve_forever,daemon=True).start(); return 'http://127.0.0.1:%d/'%s.server_port
V={'oggi':servi(sys.argv[1]),'cura':servi(sys.argv[2])}; R={k:([],[]) for k in V}
JS="""async () => { const r = i => ({ id: 'p' + i, type: 'appunto', updatedAt: Date.now(), titolo: 'x'.repeat(200), testo: '' }), a = [], b = [];
  for (let i = 0; i < 20; i++) await DB.salva([r(i)]);
  for (let i = 0; i < 150; i++) { const t = performance.now(); await DB.salva([r(i)]); a.push(performance.now() - t); }
  for (let i = 0; i < 15; i++) { const l = Array.from({ length: 200 }, (_, j) => r(j)), t = performance.now(); await DB.salva(l); b.push(performance.now() - t); } return [a, b]; }"""
with sync_playwright() as p:
    b=p.chromium.launch()
    for g in range(8):
        for k in (('oggi','cura') if g%2 else ('cura','oggi')):
            c=b.new_context(service_workers='block'); q=c.new_page(); q.goto(V[k]+'index.html'); q.wait_for_selector('.tabbar'); x,y=q.evaluate(JS); R[k][0].append(st.median(x)); R[k][1].append(st.median(y)); c.close()
    b.close()
for k in V: print(k,'1 record: mediana %.2f ms (giri %.2f-%.2f)'%(st.median(R[k][0]),min(R[k][0]),max(R[k][0])),'| 200 record: %.2f ms (%.2f-%.2f)'%(st.median(R[k][1]),min(R[k][1]),max(R[k][1])))
os._exit(0)
