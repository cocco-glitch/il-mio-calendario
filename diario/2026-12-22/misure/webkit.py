import sys, os, re, json, base64, time, functools, threading, http.server, urllib.request, subprocess
sys.path.insert(0,'/tmp/claude-0/s/701349882571/scratchpad/a_notte/test')
S='/tmp/claude-0/s/701349882571/scratchpad'; W,H=int(sys.argv[1]),int(sys.argv[2]); PORTA=int(sys.argv[3]); D=S+'/b52main'
os.environ['IMC_LEGGIO_DIST']=D; os.chdir(S+'/a_notte')
src=open('test/wind_leggio.py').read(); src=src[:src.index("def apri(b, w, h")].replace("os.path.abspath(__file__)","'"+S+"/a_notte/test/x.py'"); exec(src)
INI=''.join('<script>'+x.replace('</script','<\\/script')+'</script>' for x in (SAMPLE,ns['TTS'],SPIA,"try{localStorage.setItem('imc-mascotte','1');localStorage.setItem('imc-ascolta','1')}catch(e){}"))
class H2(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        if self.path.split('?')[0] in('/','/index.html'):
            t=open(D+'/index.html',encoding='utf-8').read(); i=t.index('>',t.index('<head'))+1 if '<head' in t else 0; t=(t[:i]+INI+t[i:]).encode()
            self.send_response(200); self.send_header('content-type','text/html; charset=utf-8'); self.send_header('content-length',str(len(t))); self.end_headers(); self.wfile.write(t)
        else: super().do_GET()
s2=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H2,directory=D)); threading.Thread(target=s2.serve_forever,daemon=True).start(); U='http://127.0.0.1:%d/index.html'%s2.server_port
env={**os.environ,'WEBKIT_DISABLE_COMPOSITING_MODE':'0','LIBGL_ALWAYS_SOFTWARE':'1','WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS':'1','no_proxy':'127.0.0.1','NO_PROXY':'127.0.0.1','http_proxy':'','https_proxy':''}
dr=subprocess.Popen(['WebKitWebDriver','--port=%d'%PORTA],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1.5)
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def w(m,p,d=None):
    r=urllib.request.Request('http://127.0.0.1:%d%s'%(PORTA,p),method=m,data=None if d is None else json.dumps(d).encode(),headers={'content-type':'application/json'})
    try: return json.load(op.open(r,timeout=25))['value']
    except urllib.error.HTTPError as e: print('ERR',e.read()[:300]); raise
try:
    v=w('POST','/session',{'capabilities':{'alwaysMatch':{'webkitgtk:browserOptions':{'binary':'/usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser','args':['--automation']}}}}); s='/session/'+v['sessionId']; print(v['capabilities'].get('browserName'),v['capabilities'].get('browserVersion'))
    js=lambda c,*a: w('POST',s+'/execute/sync',{'script':c,'args':list(a)})
    ja=lambda c,*a: w('POST',s+'/execute/async',{'script':'const fine=arguments[arguments.length-1];(async()=>{'+c+'})().then(x=>fine(x===undefined?null:x),e=>fine("E "+e));','args':list(a)})
    w('POST',s+'/window/rect',{'width':W,'height':H}); w('POST',s+'/url',{'url':U}); time.sleep(2)
    js("document.documentElement.dataset.tema='scuro'; document.querySelectorAll('.aiuto,.foglio-sfondo').forEach(x=>x.remove())")
    print(ja("const L="+ns['LIBRO']+"; await L(arguments[0]);",['lz-bio','Fisiologia','Fisiologia',BIO]))
    print(ja("await caricaChunk('lezione.js',()=>typeof Lezione!=='undefined'); Lezione.apri('lz-bio',[1,2,3],{titolo:'Membrana',concetti:['potenziale di membrana','pompa sodio potassio']});")); time.sleep(3)
    js("window.__accendi&&__accendi()"); time.sleep(1); js("window.__passo&&__passo()")
    print(js("const q=document.querySelector('.masc-tasto'),r=q&&q.getBoundingClientRect(); return [innerWidth,innerHeight,devicePixelRatio,q&&q.parentElement.className,r&&[r.x,r.y,r.width,r.height],!!document.querySelector('.lg')]"))
    for k in range(6):
        time.sleep(.45); open(f'{S}/lag/wk_{W}_{k}.png','wb').write(base64.b64decode(w('GET',s+'/screenshot')))
finally:
    try: w('DELETE',s)
    except Exception: pass
    dr.terminate()
