import sys, threading, http.server, functools
from playwright.sync_api import sync_playwright
Q='/tmp/claude-0/s/110639135812/scratchpad/bm/'
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=Q+'pagina')); threading.Thread(target=srv.serve_forever,daemon=True).start(); U='http://127.0.0.1:%d/index.html'%srv.server_port
def pagina(b,w,h,tema='light',touch=True,scala=1,**k):
    x=b.new_context(viewport={'width':w,'height':h},device_scale_factor=scala,has_touch=touch,color_scheme=tema,**k); p=x.new_page(); p.err=[]; p.fuori=[]
    p.on('console',lambda m:p.err.append(m.text) if m.type in('error','warning') else None); p.on('pageerror',lambda e:p.err.append(str(e))); p.on('request',lambda r:p.fuori.append(r.url) if '127.0.0.1' not in r.url else None)
    p.goto(U); p.wait_for_function('window.BUSSOLA&&BUSSOLA.L&&BUSSOLA.stat.nomi>0'); p.wait_for_timeout(400); return p
if __name__=='__main__':
    with sync_playwright() as s:
        b=s.chromium.launch(); p=pagina(b,360,740); p.screenshot(path=Q+'f1.png')
        p.fill('#q','mitocondri'); p.wait_for_timeout(150); p.screenshot(path=Q+'f2.png'); p.keyboard.press('Enter'); p.wait_for_timeout(700); p.screenshot(path=Q+'f3.png')
        p.click('[aria-label="Chiudi la scheda"]'); p.evaluate("BUSSOLA.scegli(BUSSOLA.L.C[3])"); p.wait_for_timeout(700); p.screenshot(path=Q+'f4.png'); print(p.err,p.fuori,p.evaluate('[BUSSOLA.L.ms,BUSSOLA.L.N.length,BUSSOLA.L.G.length/2,BUSSOLA.L.persi,BUSSOLA.stat,BUSSOLA.L.raggio]'))
        p=pagina(b,1180,820); p.screenshot(path=Q+'i1.png'); p.evaluate("BUSSOLA.accendi(BUSSOLA.L.A.find(a=>a.nome=='mitochondria'))"); p.wait_for_timeout(700); p.screenshot(path=Q+'i2.png'); print(p.err,p.evaluate('BUSSOLA.stat'))
        b.close()
