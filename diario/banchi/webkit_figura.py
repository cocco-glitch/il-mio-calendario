# Banco WebKit (WebKitGTK, non iOS): python3 -I webkit_figura.py <dist della pagina di prova> <cartella foto>, dentro xvfb-run. Voce finta, registro di scorrimenti e figura.
import http.server,threading,json,urllib.request,subprocess,time,os,sys,base64,functools
DIST=sys.argv[1]; OUT=sys.argv[2]; PATCH=sys.argv[3] if len(sys.argv)>3 else ''
FIN='''<script>
(()=>{class U extends EventTarget{constructor(t){super();this.text=t;this.rate=1;this.volume=1}} window.SpeechSynthesisUtterance=U;
let cur=null,t1,t2;const fa=(u,n)=>{const e=new Event(n);e.error='canceled';u['on'+n]&&u['on'+n](e);u.dispatchEvent(e);L('voce',n,u.text.slice(0,24))}; const s={speaking:false,pending:false,paused:false,getVoices:()=>[{lang:'it-IT',name:'Finta',default:true,localService:true,voiceURI:'f'}],addEventListener(){},removeEventListener(){},pause(){},resume(){},
speak(u){ if(cur){ return } cur=u;s.speaking=true; t1=setTimeout(()=>{fa(u,'start')},30); t2=setTimeout(()=>{cur=null;s.speaking=false;fa(u,'end')},Math.max(300,u.text.length*12)) },
cancel(){ const u=cur; if(!u)return; clearTimeout(t1);clearTimeout(t2);cur=null;s.speaking=false;setTimeout(()=>fa(u,'error'),0)}};
Object.defineProperty(window,'speechSynthesis',{value:s,configurable:true});
window.__L=[];const t0=performance.now(),L=(...a)=>__L.push(((performance.now()-t0)/1000).toFixed(2)+' '+a.join(' '));
const sb=Element.prototype.scrollBy;Element.prototype.scrollBy=function(o){const p=this.scrollTop;sb.apply(this,arguments);L('scrollBy',JSON.stringify(o),this.className,p,'->',this.scrollTop,'max',this.scrollHeight-this.clientHeight)};
const si=Element.prototype.scrollIntoView;Element.prototype.scrollIntoView=function(o){const c=document.querySelector('dialog .visore-corpo');const p=c&&c.scrollTop;si.apply(this,arguments);L('intoView',this.className,p,'->',c&&c.scrollTop)};
const d=Object.getOwnPropertyDescriptor(Element.prototype,'scrollTop');Object.defineProperty(Element.prototype,'scrollTop',{get:d.get,set(v){L('set scrollTop',v,this.className);d.set.call(this,v)},configurable:true});
document.addEventListener('scroll',e=>L('ev scroll',d.get.call(e.target.scrollingElement||e.target)),true);
new MutationObserver(m=>m.forEach(x=>{for(const n of x.addedNodes)if(n.classList&&n.classList.contains('lz-apre')){const i=n.querySelector('img');L('+FIGURA',n.style.cssText,'img h',i.clientHeight,'complete',i.complete)}for(const n of x.removedNodes)if(n.classList&&n.classList.contains('lz-apre'))L('-FIGURA')})).observe(document,{childList:true,subtree:true});
window.addEventListener('error',e=>L('ERR',e.message));})();
</script>'''
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
    def do_GET(s):
        p=s.path.split('?')[0]
        if p in('/','/index.html'):
            b=open(DIST+'/index.html').read().replace('<script','<script src="zz.js"></script><script',1).encode(); s.send_response(200); s.send_header('content-type','text/html; charset=utf-8'); s.send_header('content-length',str(len(b))); s.end_headers(); s.wfile.write(b); return
        if p=='/zz.js':
            b=FIN.replace('<script>','').replace('</script>','').encode(); s.send_response(200); s.send_header('content-type','text/javascript'); s.send_header('content-length',str(len(b))); s.end_headers(); s.wfile.write(b); return
        super().do_GET()
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=DIST)); threading.Thread(target=srv.serve_forever,daemon=True).start(); PORT=srv.server_port
WP=4400+os.getpid()%500; env=dict(os.environ,no_proxy='*',WEBKIT_DISABLE_COMPOSITING_MODE='0',LIBGL_ALWAYS_SOFTWARE='1',WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS='1'); [env.pop(k,None) for k in('HTTPS_PROXY','HTTP_PROXY','https_proxy','http_proxy')]
dr=subprocess.Popen(['WebKitWebDriver','--port=%d'%WP],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def W(m,p,b=None):
    r=urllib.request.Request('http://127.0.0.1:%d%s'%(WP,p),method=m,data=json.dumps(b if b is not None else {}).encode() if m=='POST' else None,headers={'content-type':'application/json'})
    try: return json.loads(op.open(r,timeout=40).read())['value']
    except urllib.error.HTTPError as e: raise SystemExit('WD '+e.read().decode()[:400])
try:
    time.sleep(1)
    s=W('POST','/session',{'capabilities':{'alwaysMatch':{'webkitgtk:browserOptions':{'binary':'/usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser','args':['--automation']}}}})['sessionId']; B='/session/'+s
    js=lambda c,*a: W('POST',B+'/execute/sync',{'script':c,'args':list(a)})
    shot=lambda n: open(OUT+'/'+n+'.png','wb').write(base64.b64decode(W('GET',B+'/screenshot')))
    W('POST',B+'/window/rect',{'width':414,'height':794}); W('POST',B+'/url',{'url':'http://127.0.0.1:%d/'%PORT}); time.sleep(3)
    vw=js('return [innerWidth,innerHeight,navigator.userAgent]'); print(vw)
    W('POST',B+'/window/rect',{'width':414+414-vw[0],'height':794+794-vw[1]}); time.sleep(.5); print(js('return [innerWidth,innerHeight]'))
    if PATCH: js(PATCH)
    cl=lambda t: js("const b=[...document.querySelectorAll('button,a')].filter(x=>x.offsetParent&&x.textContent.trim().startsWith(arguments[0])).pop();if(b)b.click();return !!b",t)
    print('salta',cl('Salta')); time.sleep(1); print('apri',cl('Apri la lezione')); time.sleep(3); shot('1')
    print('voce',js("const b=[...document.querySelectorAll('.lz-bar button')].find(x=>x.hasAttribute('aria-pressed'));if(b)b.click();return b&&b.outerHTML.slice(0,200)"))
    js('__L.length=0'); f=0; t=time.time()
    while time.time()-t<22:
        time.sleep(.25)
        if any('scrollBy' in x for x in js('return __L')): f+=1; shot('f%d'%f)
        if f>5: break
    print('\n'.join(js('return __L')))
    print(js("return document.body.innerText.slice(-1)"));print(js("const c=document.querySelector('dialog .visore-corpo');return [c&&c.scrollTop,document.querySelectorAll('.lz-apre').length,document.querySelector('.lz-voce-n')?.textContent]"))
finally:
    try: W('DELETE',B)
    except BaseException: pass
    dr.terminate()
