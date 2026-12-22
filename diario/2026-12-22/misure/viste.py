import sys, os, json, functools, threading, http.server
from playwright.sync_api import sync_playwright
S='/tmp/claude-0/s/701349882571/scratchpad'; D=sys.argv[1]; nuovo=sys.argv[2]=='1'
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=D)); threading.Thread(target=srv.serve_forever,daemon=True).start()
base='http://127.0.0.1:%d/'%srv.server_port
semina=open(S+'/a_notte/test/semina_studio.js').read(); semina=semina[semina.index('async'):]
P=[json.load(open(S+'/a_notte/studio/pacchetti/'+f)) for f in ('step-1.json','step-2.json','step-3.json','piano.json','piano-raffinamento.json')]
TANTI="""async P => { const s=r=>Stato.salva({updatedAt:0,...r},true), g=n=>ymd(piuGiorni(oggi(),n));
 for (const p of P) s({id:'pk-'+p.id,type:'pacchetto',contenuto:p});
 const T=['Sbarramento','Applicativo','Trabocchetto','Problema'];
 for(let q=0;q<70;q++){ const id='qc-x'+q,m=q%2?'FIS':'ECO',pid=q%2?'fis':'eco',u=q%2?'U'+(1+q%4):'U'+(1+q%2);
  s({id,type:'qcreato',titolo:'Quiz '+q,argomento:'Quiz '+q,materia:q%3?m:(q%2?'Fisiologia':'Economics'),voceId:m+'~'+pid+'~'+u+'~L1-1',pianoId:'ai-'+pid,uid:u,cosa:'x',fonti:[],creato:g(-q%40),modelli:[],scartate:0,domande:[...Array(12)].map((_,i)=>({id:id+'-'+i,sk:id,q:'Domanda '+i+' '+'testo '.repeat(20),t:'mcq',lv:T[i%4],o:['A','B','C','D'],g:0,e:'x '.repeat(60)}))});
  for(let i=0;i<12;i++)s({id:'sq-'+id+'-'+i,type:'statq',sk:id,n:2,ok:i%3?1:0,ultima:g(-2),esito:!!(i%3),neuro:{due:g(i%5-2),s:4,d:5,ultimo:g(-3),tag:[]}});
  s({id:'prog-'+id,type:'progresso',fatta:true,data:g(-2),punteggio:60,deboli:T.map(t=>[t,2,3])}); }
 for(let c=0;c<600;c++){const z=mazzoPiano('ai-'+(c%2?'fis':'eco'),'U'+(1+c%2)),id='cx'+c; s({id,type:'carta',mazzo:z,f:'F'+c,r:'R'+c,tipo:'base'}); s({id:'mem-cr-'+id,type:'memoria',er:'carta:'+id,due:g(c%9-4),ultimo:g(-5),n:2,s:4,d:5,lapsi:0,log:[[g(-5),3]]});}
 for(let i=0;i<300;i++)s({id:'sessx-'+i,type:'sessione',data:g(-i%90),minuti:30,m:i%2?'FIS':'ECO'});
 let n=0; for(const p of P) if(p.tipo==='step') for(const m of p.materie) for(const b of m.sottostep) for(const mi of b.microstep) for(const x of mi.schede) if(n++%2) s({id:'prog-'+x.id,type:'progresso',fatta:true,data:g(-20),punteggio:70,deboli:T.map(t=>[t,2,3])});
 Stato.notifica(); return [Stato.rec.size,n]; }"""
with sync_playwright() as pw:
    b=pw.chromium.launch(); c=b.new_context(viewport={'width':1180,'height':820},locale='it-IT',timezone_id='Europe/Rome',service_workers='block'); p=c.new_page(); er=[]; p.on('pageerror',lambda e:er.append(str(e)[:120]))
    p.goto(base+'index.html'); p.wait_for_selector('.tabbar'); p.evaluate('('+semina.strip().rstrip(';')+')()'); r=p.evaluate(TANTI,P)
    if nuovo: p.evaluate("()=>{const i=imp(); i.strutturaNuova=true; Stato.salva(i,true); disegna();}"); p.wait_for_timeout(1500)
    p.evaluate("()=>document.querySelectorAll('.aiuto,.foglio-sfondo').forEach(x=>x.remove())")
    cd=c.new_cdp_session(p); cd.send('Emulation.setCPUThrottlingRate',{'rate':4})
    o={}
    tabs=p.evaluate("()=>[...document.querySelectorAll('.tabbar button,.tabbar a')].map(x=>x.textContent.trim())")
    for i,t in enumerate(tabs):
        m=[]
        for giro in range(3):
            m.append(p.evaluate("""async ([i,g])=>{ const L=[...document.querySelectorAll('.tabbar button,.tabbar a')]; L[(i+1)%L.length].click(); await new Promise(r=>setTimeout(r,500)); Stato.ver; const z=Stato.tutti('sessione')[0]; Stato.salva(z,true);
             const t=performance.now(); [...document.querySelectorAll('.tabbar button,.tabbar a')][i].click(); await new Promise(r=>requestAnimationFrame(()=>setTimeout(r,0))); return Math.round(performance.now()-t); }""",[i,giro]))
        o[t]=sorted(m)[1]
    print(os.path.basename(os.path.normpath(D)),'nuova' if nuovo else 'vecchia',r,o,er[:2],flush=True); b.close()
