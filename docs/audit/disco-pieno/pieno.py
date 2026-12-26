"""Disco pieno VERO: il profilo di Chromium sta su un disco da 60 MB, che si riempie con un file di zeri (storage.overrideQuota non basta: IndexedDB scrive lo stesso).
Salva un appunto a disco pieno, libera spazio SENZA chiudere, guarda se si salva da solo, poi chiude e riapre.
  mkdir -p /tmp/piccolo && mount -t tmpfs -o size=60m tmpfs /tmp/piccolo      (serve root; alla fine: umount /tmp/piccolo)
  IMC_TEST_DIST=<build> python3 docs/audit/disco-pieno/pieno.py 10 0 30000,1000000,4000000       giri, byte liberi, dimensioni
  … python3 docs/audit/disco-pieno/pieno.py 3 0 30000 chiude                  libera spazio e chiude subito, senza tornare nell'app"""
import sys, os, json, time, shutil; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'test'))
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url
srv, BASE = servi(); T = os.environ.get('PICCOLO', '/tmp/piccolo') + '/'; n=0
def riempi(resta):
    v=os.statvfs(T); lib=v.f_bavail*v.f_frsize-resta
    if lib>0:
        with open(T+'zavorra','wb') as f:
            try: f.write(b'\0'*lib)
            except OSError: pass
def libero(): v=os.statvfs(T); return v.f_bavail*v.f_frsize
SALVA="""async ([id, n]) => { const r = { id, type: 'appunto', updatedAt: 0, titolo: 'P', testo: 'x'.repeat(n) }; let e = '';
  const orig = DB.salva; DB.salva = function (...a) { const p = orig.apply(DB, a); p.catch(x => { e = x && (x.name + ': ' + x.message); }); return p; };
  void Stato.salva(r); await new Promise(ok => setTimeout(ok, 3000)); DB.salva = orig;
  const d = await DB.uno(id).catch(x => ({ err: String(x) })); return { errore: e, disco: !!d && !d.err, emergenza: (localStorage.getItem('imc-non-salvati') || '').includes('"' + id + '"'), avvisi: [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent.slice(0, 110)) }; }"""
STATO="() => ({ n: Stato.nonSalvati, av: [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent.slice(0, 60)) })"
RESTO=int(sys.argv[2]); PESI = [int(x) for x in sys.argv[3].split(',')]; CHIUDE = 'chiude' in sys.argv[4:]
if not os.path.ismount(T): sys.exit('%s non è un disco a parte: riempirebbe quello del computer' % T)
with sync_playwright() as p:
    for peso in PESI:
        for giro in range(int(sys.argv[1])):
            u=T+'v%d-%d'%(peso,giro); os.makedirs(u); arg=dict(viewport={'width':360,'height':800},service_workers='block',locale='it-IT'); c=None
            try:
                c=p.chromium.launch_persistent_context(u,**arg); chiudi_rete(c,forza=True); g=c.new_page(); g.goto(ruolo_url(BASE+'index.html','ospite')); g.wait_for_selector('.tabbar'); g.wait_for_function("() => Stato.rec.has('impostazioni')")
                g.evaluate("() => Stato.salva({ id: 'sano', type: 'appunto', updatedAt: 0, titolo: 'sano', testo: 'prima' })"); g.wait_for_timeout(400); riempi(RESTO)
                r=g.evaluate(SALVA,['nuovo',peso]); 
                if r['disco']: print(peso,'NON PIENO',flush=True); c.close(); os.remove(T+'zavorra'); shutil.rmtree(u); continue
                g.wait_for_timeout(13000 if CHIUDE else 4000); os.remove(T+'zavorra'); t0=time.time(); solo=None
                if CHIUDE: g.goto('about:blank')
                try: g.wait_for_function('() => Stato.nonSalvati === 0',timeout=1 if CHIUDE else 75000); solo=round(time.time()-t0,1)
                except Exception: pass
                rip=None
                if solo is None and not CHIUDE:
                    q=g.locator('#avvisi .avviso button',has_text='Riprova')
                    if q.count():
                        q.first.click(); t1=time.time()
                        try: g.wait_for_function('() => Stato.nonSalvati === 0',timeout=20000); rip=round(time.time()-t1,1)
                        except Exception: rip='NO '+str(g.evaluate(STATO))[:160]
                    else: rip='nessun tasto'
                c.close(); c=p.chromium.launch_persistent_context(u,**arg); chiudi_rete(c,forza=True); g=c.new_page(); g.goto(ruolo_url(BASE+'index.html','ospite')); g.wait_for_selector('.tabbar'); g.wait_for_function("() => Stato.rec.has('impostazioni')"); g.wait_for_timeout(600)
                d=g.evaluate("() => (Stato.prendi('nuovo')?.testo || '').length"); print(peso,'da sola in',solo,'| con Riprova',rip,'| RIAPERTA','c’è' if d==peso else 'PERSA %d'%d,'|',r['avvisi'][0][:40] if r['avvisi'] else '',flush=True)
            except Exception as e: print(peso,'INTERROTTO',str(e)[:200].replace('\n',' '),flush=True)
            try: c.close()
            except Exception: pass
            os.path.exists(T+'zavorra') and os.remove(T+'zavorra'); shutil.rmtree(u,ignore_errors=True)
os._exit(0)
