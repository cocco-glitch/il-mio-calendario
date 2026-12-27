"""Disco pieno VERO sulla testa unita: le chat cedono il posto e la frase compare? Poi si libera spazio e si torna."""
import sys, os, collections
N, peso = int(sys.argv[1]), int(sys.argv[2]); sys.argv = ['motore.py', '1']; T0 = os.environ['TESTA'] + '/docs/audit/disco-pieno/motore.py'; s = open(T0, encoding='utf-8').read(); exec(compile(s[:s.index("def errori(g)")].replace("os.path.abspath(__file__)", "%r" % T0), T0, 'exec'))
w = open(os.environ['CW'], encoding='utf-8').read(); g0 = {}; exec('\n'.join(x for x in w.splitlines() if x.split(' = ')[0] in ('CARICA', 'SALVA', 'CRUDO')), g0)
with sync_playwright() as p:
    c0 = collections.Counter()
    for giro in range(N):
        u = T + 'i%d' % giro; os.makedirs(u); c = p.chromium.launch_persistent_context(u, viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', bypass_csp=True); chiudi_rete(c, forza=True)
        try:
            g = c.new_page(); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar'); g.evaluate(g0['CARICA'])
            for i in range(12): g.evaluate(g0['SALVA'], ['Grossa %02d ' % i, 8, 2000])
            g.evaluate('() => Stato.scritto()'); g.wait_for_timeout(500); prima = len(g.evaluate(g0['CRUDO']) or []); resta = int(os.environ.get('RESTA', 0)); riempi(resta); resta or g.evaluate(SATURA)
            g.evaluate("n => { window.__v = []; window.__d = []; const via = IDBFactory.prototype.deleteDatabase; IDBFactory.prototype.deleteDatabase = function (n) { const q = via.call(this, n), t = performance.now(), d = x => __d.push(n + ' ' + x + ' ' + Math.round(performance.now() - t) + ' ms'); q.addEventListener('success', () => d('RIUSCITA')); q.addEventListener('error', () => d('CADUTA ' + q.error?.name + ' ' + q.error?.message)); q.addEventListener('blocked', () => d('BLOCCATA')); return q; }; new MutationObserver(() => { for (const x of document.querySelectorAll('#avvisi .avviso')) if (!__v.includes(x.dataset.testo)) __v.push(x.dataset.testo); }).observe(document.body, { childList: true, subtree: true }); void Stato.salva({ id: 'nuovo', type: 'appunto', updatedAt: 0, titolo: 'P', testo: 'x'.repeat(n) }); }", peso)
            g.wait_for_timeout(6000); n = g.evaluate('() => Stato.nonSalvati'); v = g.evaluate('() => __v'); print('   ', giro, g.evaluate('() => __d')[:4], flush=True) if giro < 2 else None; r = 'chat prima %d | a disco pieno: attesa %d, frase %s' % (prima, n, 'sì' if any('Non chiudere l\'app. Libera spazio e torna qui: si salvano da sole.' in x for x in v) else 'NO ' + str(v))
            os.remove(T + 'zavorra'); g.evaluate(TORNA, 'hidden'); g.evaluate(TORNA, 'visible'); g.wait_for_function('() => Stato.nonSalvati === 0', timeout=60000); g.wait_for_timeout(500)
            try: l = g.evaluate("async () => Promise.race([(%s)(), new Promise(r => setTimeout(() => r('LENTO'), 5000))])" % g0['CRUDO'])
            except Exception as e: l = 'ERR ' + str(e)[:80]
            r += ' | liberato: salvata %s, avviso via %s, chat rimaste %s' % (g.evaluate("async () => !!(await DB.uno('nuovo'))"), g.evaluate("() => !/torna qui/.test(document.querySelector('#avvisi')?.textContent || '')"), len(l) if isinstance(l, list) else l); c0[r] += 1
        except Exception as e: c0['INTERROTTO ' + str(e)[:200].replace('\n', ' ')] += 1
        try: c.close()
        except Exception: pass
        os.path.exists(T + 'zavorra') and os.remove(T + 'zavorra'); shutil.rmtree(u, ignore_errors=True)
    for k, v in c0.items(): print('  %d × %s' % (v, k), flush=True)
os._exit(0)
