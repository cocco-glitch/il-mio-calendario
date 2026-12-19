"""U-203 (09/12): senza Web Locks (pagina non sicura, iOS < 15.4) nessun quiz si apriva e compariva l'avviso falso
«Un quiz è già aperto in un'altra finestra». Ora il quiz si apre; un solo avviso onesto dice che il controllo tra finestre
manca. Nella stessa finestra un secondo quiz sostituisce il primo, come con i Web Locks."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
url = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

APRI = '''async (tit) => {
  const t = trovaScheda('C-3.1.1-1');
  const fx = [{id:'u203-'+tit,sk:t.s.id,t:'mcq',lv:'Sbarramento',q:'Domanda '+tit+'?',o:['10','20','30','40','50'],e:'Dieci.'}];
  await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>fx,{occh:'Prova U203',titolo:'Quiz '+tit,modo:'neuro'});
}'''

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', service_workers='block', bypass_csp=True)
    ctx.add_init_script("delete Navigator.prototype.locks")
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    ok(pg.evaluate("!navigator.locks"), 'navigator.locks assente (come in una pagina non sicura)')
    pg.evaluate("() => { window.__avvisi = []; const v = window.avviso; window.avviso = (t, ...r) => { __avvisi.push(t); return v(t, ...r); }; }")
    pg.evaluate(APRI, 'uno')
    try: pg.wait_for_function("() => document.querySelector('.qz-domanda')?.textContent.includes('Domanda uno')", timeout=8000); aperto = True
    except Exception: aperto = False
    ok(aperto, 'il primo quiz si apre')
    av = pg.evaluate("__avvisi")
    ok(not any('già aperto' in a for a in av), 'nessun avviso falso «già aperto in un’altra finestra» (%s)' % av)
    ok(sum('altre finestre' in a for a in av) == 1, 'un avviso onesto sul controllo tra finestre (%s)' % av)
    pg.evaluate(APRI, 'due')
    try: pg.wait_for_function("() => document.querySelector('.qz-domanda')?.textContent.includes('Domanda due')", timeout=8000); aperto = True
    except Exception: aperto = False
    ok(aperto, 'il secondo quiz si apre')
    av = pg.evaluate("__avvisi")
    ok(not any('già aperto' in a for a in av), 'il secondo quiz si apre senza «già aperto» (%s)' % av)
    ok(sum('altre finestre' in a for a in av) == 1, 'l’avviso sulle finestre non si ripete (%s)' % av)
    n = pg.evaluate("[...document.querySelectorAll('.qz-domanda')].filter(x => x.isConnected).length")
    ok(n == 1, 'nella stessa finestra il secondo quiz sostituisce il primo (%d domande a schermo)' % n)
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-203: %d controlli falliti' % len(err) if err else 'TUTTO OK U-203')
raise SystemExit(1 if err else 0)
