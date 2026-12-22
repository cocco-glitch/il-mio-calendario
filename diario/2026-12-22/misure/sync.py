import sys, functools, threading, http.server
from playwright.sync_api import sync_playwright
D=sys.argv[1]; MB=float(sys.argv[2])
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=D)); threading.Thread(target=srv.serve_forever,daemon=True).start()
FINTO="""{ const DB=window.__db={}; window.__letture=0; const col=p=>({ get:async()=>{ if(p.startsWith('data/')) window.__letture++; await new Promise(r=>setTimeout(r,150)); const o=structuredClone(DB[p]||{}); return {docs:Object.keys(o).map(id=>({id,data:()=>o[id]})),metadata:{fromCache:false}} },
  doc:id=>({ get:async()=>{const x=(DB[p]||{})[id]; return {exists:!!x,data:()=>structuredClone(x)}}, set:async d=>{(DB[p]=DB[p]||{})[id]=structuredClone(d)} }) });
 window.claude={use:async n=>n==='db'?{collection:col}:n==='user'?{id:async()=>'u1',isOwner:async()=>true}:null};
 try{localStorage.setItem('imc-nuvola-rec','1')}catch(e){}
 window.__lunghi=[]; new PerformanceObserver(l=>l.getEntries().forEach(e=>__lunghi.push([Math.round(e.startTime),Math.round(e.duration)]))).observe({entryTypes:['longtask']}); }"""
with sync_playwright() as pw:
    b=pw.chromium.launch(); c=b.new_context(viewport={'width':1180,'height':820},locale='it-IT',service_workers='block'); c.add_init_script(FINTO); p=c.new_page()
    p.goto('http://127.0.0.1:%d/index.html'%srv.server_port); p.wait_for_selector('.tabbar'); p.wait_for_timeout(2500)
    p.evaluate("""mb=>{ const n=Math.round(mb*1e6/2600), t='parola di prova '.repeat(150).slice(0,2300); for(let i=0;i<n;i++) Stato.salva({id:'ap-x'+i,type:'appunto',titolo:'Appunto '+i,testo:t+i,updatedAt:0},true); Stato.notifica?.(); }""",MB)
    p.wait_for_function("()=>typeof Artefatto!=='undefined'"); 
    import time; t=time.time()
    while time.time()-t<25:
        p.wait_for_timeout(1000)
        if p.evaluate("()=>Object.keys(__db['data/users/u1']||{}).length")>=60: break
    p.wait_for_timeout(5000)
    peso=p.evaluate("()=>JSON.stringify(__db).length/1e6")
    cd=c.new_cdp_session(p); cd.send('Emulation.setCPUThrottlingRate',{'rate':4})
    p.evaluate("()=>{ __lunghi.length=0; window.__l0=__letture; window.__t0=performance.now(); Stato.salva({id:'ap-uno',type:'appunto',titolo:'Uno',testo:'una riga',updatedAt:0},true); Stato.notifica?.(); }")
    p.wait_for_timeout(11000)
    r=p.evaluate("()=>({letture:__letture-__l0,blocchi:__lunghi.map(x=>[x[0]-Math.round(__t0),x[1]]).filter(x=>x[1]>60)})")
    print('nuvola %.1f MB'%peso,'letture intere',r['letture'],'blocchi [quando ms, durata ms]',r['blocchi'],'TOTALE',sum(x[1] for x in r['blocchi']),'ms',flush=True); b.close()
