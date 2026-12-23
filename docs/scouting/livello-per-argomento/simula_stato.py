"""Simulazione (non dati veri): quanto spesso una regola direbbe «lo sai» a torto. Usa Concetti e Fsrs della build (dist/). Ipotesi nella scheda.
Uso: node build.mjs && python3 simula_stato.py"""
import sys,os,json
RAD=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..'); sys.path.insert(0,RAD+'/test')
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA
srv,base=servi(RAD+'/dist')
JS=r"""([profili,N,ripetute,seme])=>{ let s=seme; const U=()=>{ s|=0; s=s+0x6D2B79F5|0; let t=Math.imul(s^s>>>15,1|s); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; };
 const G=()=>Math.sqrt(-2*Math.log(1-U()))*Math.cos(2*Math.PI*U()); const gamma=k=>{ let x=0; for(let i=0;i<k;i++) x-=Math.log(1-U()); return x; }; const beta=(a,b)=>{ const x=gamma(a),y=gamma(b); return x/(x+y); };
 const giorno=n=>{ const d=new Date(Date.UTC(2026,8,1+n)); return d.toISOString().slice(0,10); };
 const out={};
 for(const [nome,a,b] of profili){ const R={}; const segna=(r,dice,vero)=>{ const x=R[r]||=({dice:0,falsi:0,gravi:0,sa:0,presi:0}); if(dice){x.dice++; if(vero<.7)x.falsi++; if(vero<.5)x.gravi++;} if(vero>=.7){x.sa++; if(dice)x.presi++;} };
  for(let z=0;z<N;z++){ let k=beta(a,b),m; const f=Math.exp(.6*G()), nq=2+Math.floor(U()*4), nv=1+Math.floor(U()*4); let t=0; const quote=[];
   for(let v=0;v<nv;v++){ const r=m?Fsrs.recuperabilita(t-m._t,m.s*f):1, p=k*r; let ok=0; for(let i=0;i<nq;i++){ let pi=p+(1-p)*.25; if(ripetute&&v) pi=pi+(1-pi)*.5; if(U()<pi) ok++; }
     const _t=t; m=Concetti.aggiorna(m,{id:'x',chiave:'c',sk:'s',etichetta:'c',ripiego:false},Array.from({length:nq},(_,i)=>({ok:i<ok})),giorno(t),.9); m._t=_t; quote.push(ok/nq); k=k+.4*(1-k)*(1-p); t+=[1,3,7,15][v]; }
   const oggi=m._t+1+Math.floor(U()*21), vero=k*Fsrs.recuperabilita(oggi-m._t,m.s*f), st=Concetti.stato(m,giorno(oggi)), u=quote[quote.length-1], c1=[1,2,3].map(()=>U()<vero+(1-vero)*.25), ap=[1,2].map(()=>U()<vero*.95+.02);
   const D=st.stato==='in_consolidamento'||st.stato==='consolidato';
   segna('A ultimo quiz ≥80%, anche con 2 domande',u>=.8,vero); segna('B ≥80% con almeno 3 domande',u>=.8&&nq>=3,vero); segna('C ≥80% con almeno 5 domande',u>=.8&&nq>=5,vero);
   segna('D Concetti: in consolidamento o meglio',D,vero); segna('E Concetti: consolidato',st.stato==='consolidato',vero);
   segna('F D + 3 domande nuove oggi, tutte giuste',D&&c1.every(Boolean),vero); segna('G D + 2 risposte aperte oggi, giuste',D&&ap.every(Boolean),vero); segna('H solo 3 domande nuove oggi, tutte giuste',c1.every(Boolean),vero); segna('I solo 2 aperte oggi, giuste',ap.every(Boolean),vero); }
  out[nome]=Object.fromEntries(Object.entries(R).map(([r,x])=>[r,{dice:+(100*x.dice/N).toFixed(1),falsi:x.dice?+(100*x.falsi/x.dice).toFixed(1):null,gravi:x.dice?+(100*x.gravi/x.dice).toFixed(1):null,presi:+(100*x.presi/x.sa).toFixed(1),sa:+(100*x.sa/N).toFixed(1)}])); }
 return out; }"""
with sync_playwright() as p:
    b=p.chromium.launch(); c=b.new_context(service_workers='block'); c.add_init_script(MASCOTTE_SPENTA); g=c.new_page(); g.goto(base+'index.html'); g.wait_for_selector('.tabbar')
    print(g.evaluate("async()=>{ await caricaMotoreStudio(); await caricaFontiStudio(); return [typeof Concetti, typeof Fsrs]; }"))
    P=[['debole (media 50%)',3,3],['medio (67%)',4,2],['forte (80%)',8,2]]
    for rip in (False,True):
        o=g.evaluate(JS,[P,40000,rip,7]); print('=== domande', 'RIPETUTE' if rip else 'nuove')
        for n,r in o.items():
            print(n,'| sa davvero oggi: %s%%'%next(iter(r.values()))['sa'])
            for k,x in r.items(): print('   %-46s dice «lo sai» %5s%%  a torto %5s%%  (grave %4s%%)  trova chi sa %5s%%'%(k,x['dice'],x['falsi'],x['gravi'],x['presi']))
    b.close()
