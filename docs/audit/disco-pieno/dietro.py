# Modifica a disco pieno, app in secondo piano per N secondi (orologio simulato), spazio liberato, ritorno senza tocchi.
# IMC_TEST_DIST=<build> python3 docs/audit/disco-pieno/dietro.py /tmp/piccolo 1800 10
import sys,os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'test'))
from comune_account import *; from comune import chiudi_rete, ruolo_url; import shutil,collections
BASE=base; T=sys.argv[1]+'/'; SEC,N=int(sys.argv[2]),int(sys.argv[3]); assert os.path.ismount(sys.argv[1])
def riempi():
    with open(T+'zavorra','wb') as f:
        try:
            while True: f.write(b'\0'*65536); f.flush()
        except OSError: pass
def libera():
    try: os.remove(T+'zavorra')
    except FileNotFoundError: pass
V="s => { Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => s }); Object.defineProperty(document, 'hidden', { configurable: true, get: () => s === 'hidden' }); document.dispatchEvent(new Event('visibilitychange')); }"
SUL="() => new Promise(ok => { const r = indexedDB.open('il-mio-calendario'); r.onsuccess = () => { const g = r.result.transaction('records').objectStore('records').get('nuovo'); g.onsuccess = () => { ok(!!g.result && g.result.testo === 'è🧪x'.repeat(10000)); r.result.close(); }; }; r.onerror = () => ok('illeggibile'); })"
with sync_playwright() as p:
    c=collections.Counter()
    for giro in range(N):
        u=T+'t%d'%giro; os.makedirs(u); arg=dict(viewport={'width':360,'height':800},service_workers='block',locale='it-IT'); x=p.chromium.launch_persistent_context(u,**arg)
        def pagina(x,orol=False):
            chiudi_rete(x,forza=True); g=x.new_page()
            if orol: g.clock.install()
            g.goto(ruolo_url(BASE+'index.html','ospite')); g.wait_for_selector('.tabbar'); g.wait_for_function("() => Stato.rec.has('impostazioni')"); g.wait_for_timeout(500); return g
        try:
            g=pagina(x,True); g.evaluate('() => Stato.scritto()'); g.wait_for_timeout(300); riempi()
            g.evaluate("() => { void Stato.salva({ id: 'nuovo', type: 'appunto', updatedAt: 0, titolo: 'P', testo: 'è🧪x'.repeat(10000) }); }"); g.wait_for_timeout(1500); n=g.evaluate('() => Stato.nonSalvati'); t0=g.evaluate('() => Date.now()')
            g.evaluate(V,'hidden'); g.clock.fast_forward(SEC*1000); g.wait_for_timeout(300); prima=g.evaluate('() => Stato.nonSalvati'); passati=round((g.evaluate('() => Date.now()')-t0)/1000)
            libera(); g.evaluate(V,'visible'); g.wait_for_function('() => Stato.nonSalvati === 0',timeout=60000); d=g.evaluate(SUL); x.close(); x=p.chromium.launch_persistent_context(u,**arg); g=pagina(x)
            r=g.evaluate("() => Stato.prendi('nuovo')?.testo === 'è🧪x'.repeat(10000)"); c['in attesa %d, dopo il tempo %d | orologio avanti almeno %d s: %s | sul disco uguale %s | riaperta uguale %s'%(n,prima,SEC,passati>=SEC,d,r)]+=1
        except Exception as e: c['INTERROTTO '+str(e)[:180].replace('\n',' ')]+=1
        x.close(); libera(); shutil.rmtree(u,ignore_errors=True)
    for k,v in c.items(): print('P2',SEC,'s →',v,'×',k,flush=True)
srv.shutdown(); os._exit(0)
