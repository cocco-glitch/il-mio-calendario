"""R63: variante × giri. Dopo il disco pieno e lo spazio liberato: che cosa resta a pagina chiusa 6 s, al 1° e al 2° riavvio."""
import sys, os, collections, glob
var, N = sys.argv[1], int(sys.argv[2]); resta = int(os.environ.get('RESTA', 0)); sys.argv = ['motore.py', '1']; T0 = os.environ['TESTA'] + '/docs/audit/disco-pieno/motore.py'; s = open(T0, encoding='utf-8').read(); testa = s[:s.index("def errori(g)")]
exec(compile(testa.replace("os.path.abspath(__file__)", "%r" % T0), T0, 'exec'))
import subprocess, time
caso = os.environ.get('CASO', 'torna')
ALTRO = """async () => { const d = await new Promise(o => { const q = indexedDB.open('imc-altro', 1); q.onupgradeneeded = () => q.result.createObjectStore('r'); q.onsuccess = () => o(q.result); q.onerror = () => o(null); }); if (d) await new Promise(o => { const t = d.transaction('r', 'readwrite'); t.objectStore('r').put('y'.repeat(30000), 1); t.oncomplete = t.onabort = () => o(); }); }"""
DIAG = "async () => { let d = '?'; try { const l = await new Promise((o, k) => { const q = indexedDB.open('il-mio-calendario'); q.onsuccess = () => { const g = q.result.transaction('records').objectStore('records').getAll(); g.onsuccess = () => { q.result.close(); o(g.result); }; g.onerror = () => k(g.error); }; q.onerror = () => k(q.error); }); d = l.map(r => r.id).join(','); } catch (e) { d = 'ERR ' + e; } return JSON.stringify({ modo: DB.modo, epoca: DB.epoca, att: Stato.nonSalvati, segno: localStorage['imc-svuotato'], em: (localStorage['imc-non-salvati'] || '').length, ls: Object.keys(localStorage).length, disco: d, guasto: localStorage['imc-registro'], avvisi: document.querySelector('#avvisi')?.innerText, reg: typeof Registro !== 'undefined' && Registro.elenco ? JSON.stringify(Registro.elenco()).slice(-600) : (localStorage['imc-registro-errori'] || '').slice(-600) }); }"
C = "() => [Stato.rec.size, ...['sano', 'nuovo', 'durante', 'dopo'].map(i => Stato.prendi(i) ? 'sì' : 'NO')].join(' ')"
def file(u): d = glob.glob(u + '/Default/IndexedDB/*.leveldb'); return ' '.join('%s:%d' % (x, os.path.getsize(d[0] + '/' + x)) for x in sorted(os.listdir(d[0])) if x[0] == '0') if d else '-'
with sync_playwright() as p:
    c0 = collections.Counter(); arg = dict(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
    for giro in range(N):
        u = T + 'z%d' % giro; os.makedirs(u); c = None
        def su(): c = p.chromium.launch_persistent_context(u, **arg); chiudi_rete(c, forza=True); return c
        def pag(c):
            g = c.new_page(); g.add_init_script("window.R63 = %r;" % var); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar'); g.wait_for_function("() => Stato.rec.has('impostazioni')"); g.wait_for_timeout(500); return g
        S1 = lambda g, i, n: g.evaluate("([i, n]) => { void Stato.salva({ id: i, type: 'appunto', updatedAt: 0, titolo: i, testo: 'x'.repeat(n) }); }", [i, n])
        try:
            c = su(); g = pag(c); S1(g, 'sano', 5); g.evaluate('() => Stato.scritto()'); g.wait_for_timeout(300); riempi(resta)
            if caso == 'altro': g.evaluate(ALTRO)
            else: S1(g, 'nuovo', 30000); g.wait_for_timeout(2500); S1(g, 'durante', 200)
            g.wait_for_timeout(1500)
            r = 'pieno: attesa %d, emergenza %s' % (g.evaluate('() => Stato.nonSalvati'), g.evaluate("() => ['nuovo', 'durante'].filter(i => (localStorage.getItem('imc-non-salvati') || '').includes('\"' + i + '\"')).join('+') || 'NO'"))
            if caso == 'ucciso': subprocess.run(['pkill', '-9', '-f', 'user-data-dir=' + u]); time.sleep(1); [os.path.lexists(u + '/' + x) and os.remove(u + '/' + x) for x in ('SingletonLock', 'SingletonCookie', 'SingletonSocket')]
            os.remove(T + 'zavorra'); caso.startswith('poco') and riempi(int(caso[4:]))
            g2 = pag(c) if caso == 'duefin' else None
            if caso in ('chiude', 'ucciso'):
                try: c.close()
                except Exception: pass
                c = su(); g = pag(c); r += ' | riaperta: ' + g.evaluate(C); D1 = g.evaluate(DIAG)
            if caso.startswith('meta'):   # ucciso a metà della cura: N ms dopo il ritorno
                g.evaluate(TORNA, 'hidden'); g.evaluate(TORNA, 'visible'); g.wait_for_function('() => Stato.nonSalvati === 0', timeout=30000); time.sleep(int(caso[4:]) / 1000); cur = 'cura finita' if var[0] != '0' and g.evaluate('() => !!window.__curata') else 'a metà'
                subprocess.run(['pkill', '-9', '-f', 'user-data-dir=' + u]); time.sleep(1); [os.path.lexists(u + '/' + x) and os.remove(u + '/' + x) for x in ('SingletonLock', 'SingletonCookie', 'SingletonSocket')]
                try: c.close()
                except Exception: pass
                c = su(); g = pag(c); r += ' | %s, riaperta: ' % cur + g.evaluate(C)
            g.evaluate(TORNA, 'hidden'); g.evaluate(TORNA, 'visible')
            try: g.wait_for_function('() => Stato.nonSalvati === 0', timeout=30000)
            except Exception: r += ' | NON SI SALVA'
            g.wait_for_timeout(5000); S1(g, 'dopo', 200); g.evaluate('() => Stato.scritto()'); g.wait_for_timeout(500); f = file(u); passi = g.evaluate('() => [window.__curata || 0, window.__nocura || 0]'); D2 = g.evaluate(DIAG); g.close(); z = c.new_page(); z.wait_for_timeout(6000); r += ' | pagina chiusa 6 s: ' + (g := pag(c)).evaluate(C)
            for k in (1, 2): S1(g, 'giro%d' % k, 50); g.evaluate('() => Stato.scritto()'); g.wait_for_timeout(500); c.close(); c = su(); g = pag(c); r += ' | %d° riavvio: %s' % (k, g.evaluate(C))
            if 'riaperta: 6' in r or 'NO NO | 2' in r and caso == 'chiude': pass
            c0[r] += 1; print('   ', f, passi, flush=True) if giro == 0 else None
        except Exception as e: c0['INTERROTTO ' + str(e)[:250].replace('\n', ' ')] += 1
        try: c and c.close()
        except Exception: pass
        os.path.exists(T + 'zavorra') and os.remove(T + 'zavorra'); shutil.rmtree(u, ignore_errors=True)
    for k, v in c0.items(): print('  %d × %s' % (v, k), flush=True)
os._exit(0)
