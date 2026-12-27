"""Falsi allarmi: si scrive il contatore e il browser viene ucciso dopo X ms, disco sano. Alla riapertura il contatore dell'archivio è più indietro degli altri?"""
import sys, os, collections, json
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'congelato.py'), encoding='utf-8').read(); testa = src[:src.index("with sync_playwright() as p:")]; ms, N = int(sys.argv[1]), int(sys.argv[2]); sys.argv = ['x', '1']
n0 = N; exec(compile(testa, 'congelato', 'exec')); N = n0
with sync_playwright() as p:
    c0 = collections.Counter()
    for i in range(N):
        u = T + 'f%d' % i; os.makedirs(u)
        def su(): c = p.chromium.launch_persistent_context(u, service_workers='block'); g = c.new_page(); g.goto(BASE + 'manifest.webmanifest'); return c, g
        c, g = su(); g.evaluate(SCRIVI, 1); g.wait_for_timeout(800); c.close(); c, g = su(); g.evaluate(SCRIVI, 2); time.sleep(ms / 1000); ferma(u)
        try: c.close()
        except Exception: pass
        c, g = su(); c0[json.dumps(g.evaluate(LEGGI))] += 1; c.close(); shutil.rmtree(u, ignore_errors=True)
    for k, v in c0.items(): print(ms, 'ms:', v, '×', k, flush=True)
os._exit(0)
