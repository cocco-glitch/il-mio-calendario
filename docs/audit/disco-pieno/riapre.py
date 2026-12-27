# IMC_TEST_DIST=<build> python3 docs/audit/disco-pieno/riapre.py /tmp/piccolo libero|pieno 20      (disco preparato come in pieno.py; Drive finto)
# disco pieno → modifica → sincronia finita → browser UCCISO (SIGKILL) → si riapre con la rete, a spazio liberato ('libero') o ancora pieno ('pieno')
import sys,os,signal,time,subprocess; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'test'))
import comune_account as K; from comune_account import *; import shutil,collections
T=sys.argv[1]+'/'; che,N=sys.argv[2],int(sys.argv[3]); assert os.path.ismount(sys.argv[1]); DriveVero=K.Drive
def riempi():
    with open(T+'zavorra','ab') as f:
        try:
            while True: f.write(b'\0'*65536); f.flush()
        except OSError: pass
def libera():
    try: os.remove(T+'zavorra')
    except FileNotFoundError: pass
def uccidi(u):
    l=[int(x.split()[0]) for x in subprocess.run(['ps','-eo','pid,args','-ww'],capture_output=True,text=True).stdout.splitlines()[1:] if '--user-data-dir='+u in x]
    for q in l:
        try: os.kill(q,signal.SIGKILL)
        except ProcessLookupError: pass
    time.sleep(.6)
    for f in ('SingletonLock','SingletonCookie','SingletonSocket'):
        try: os.remove(u+'/'+f)
        except FileNotFoundError: pass
    return len(l)
class Pers:
    def __init__(s,p,u): s.p,s.u=p,u
    def new_context(s,**k): return s.p.chromium.launch_persistent_context(s.u,**k)
LEGGI="""() => new Promise(ok => { const em = localStorage.getItem('imc-non-salvati'); const r = indexedDB.open('il-mio-calendario'); r.onsuccess = () => { try { const g = r.result.transaction('records').objectStore('records').get('v'); g.onsuccess = () => { ok([g.result?.titolo, !!em]); r.result.close(); }; } catch (e) { ok(['' + e, !!em]); } }; r.onerror = () => ok(['illeggibile', !!em]); })"""
V="s => { Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => s }); Object.defineProperty(document, 'hidden', { configurable: true, get: () => s === 'hidden' }); document.dispatchEvent(new Event('visibilitychange')); }"
DICE="() => { const r = Stato.prendi('v'); return r ? r.titolo + (r.testo === r.titolo.slice(-1).repeat(30000) || r.titolo === 'versione 0' ? '' : ' TESTO ROTTO') : 'manca'; }"
def giro(p,u,c):
    K.Drive=DriveVero; s=Caso(Pers(p,u)); a=s.a; s.uno_dentro(); a.evaluate("async () => { await Stato.salva({ id: 'v', type: 'appunto', updatedAt: 0, titolo: 'versione 0', testo: 'a'.repeat(30000) }); }")
    for _ in range(2): a.evaluate('() => Drive.sincronizza(false)'); a.wait_for_function(FERMO,timeout=20000)
    a.evaluate('() => Stato.scritto()'); a.wait_for_timeout(500); riempi()
    for k in (1,2,3): a.evaluate("k => { void Stato.salva({ ...Stato.prendi('v'), titolo: 'versione ' + k, testo: String(k).repeat(30000) }); }",k); a.wait_for_timeout(400)
    n=a.evaluate('() => Stato.nonSalvati'); a.evaluate('() => Drive.sincronizza(false)'); a.wait_for_function(FERMO,timeout=20000); su='versione 3' in s.su('uno'); morti=uccidi(u); due=s.due
    if che=='libero': libera()
    else: riempi()
    x=p.chromium.launch_persistent_context(u); w=x.new_page(); w.goto(base+'manifest.webmanifest'); disco,em=w.evaluate(LEGGI); x.close()
    if che=='pieno': riempi()
    l=[due['uno'],due['due']]; K.Drive=lambda: l.pop(0); s=Caso(Pers(p,u)); a=s.a; prima=a.evaluate(DICE); chi=a.evaluate('() => Drive.stato.email')
    if not chi: s.entra('uno'); 
    for _ in range(2): a.evaluate('() => Drive.sincronizza(false)'); a.wait_for_function(FERMO,timeout=20000)
    a.wait_for_timeout(300); dopo=a.evaluate(DICE); f=[x for x in due['uno'].f.values() if '"v"' in x.get('body','')]; vinta='versione 3' in s.su('uno')
    fine='-'
    if che=='pieno':
        pn=a.evaluate('() => Stato.nonSalvati'); a.evaluate(V,'hidden'); libera(); a.evaluate(V,'visible'); a.wait_for_function('() => Stato.nonSalvati === 0',timeout=60000); fine='in attesa %d, poi salvata'%pn
    a.evaluate('() => Stato.scritto()'); a.wait_for_timeout(300); s.c.close(); x=p.chromium.launch_persistent_context(u); w=x.new_page(); w.goto(base+'manifest.webmanifest'); ultimo=w.evaluate(LEGGI)[0]; x.close()
    c['in attesa %d, su Drive %s, uccisi %s | sul disco: %s, copia d’emergenza %s | app riaperta: %s → dopo la sincronia: %s | Drive ha la 3: %s | %s | alla fine sul disco: %s'%(n,su,'sì' if morti else 'NESSUNO',disco,em,prima,dopo,vinta,fine,ultimo)]+=1
with sync_playwright() as p:
    c=collections.Counter()
    for i in range(N):
        u=T+'k%d'%i; os.makedirs(u)
        try: giro(p,u,c)
        except Exception as e: c['INTERROTTO '+str(e)[:260].replace('\n',' ')]+=1
        uccidi(u); libera(); shutil.rmtree(u,ignore_errors=True)
    for k,v in c.most_common(): print(che,'→',v,'×',k,flush=True)
os._exit(0)
