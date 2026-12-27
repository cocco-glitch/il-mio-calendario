"""Che cosa resta dopo un disco pieno, con un browser a scelta (27/12: il risultato dipende dalla versione di Chromium).
  EXE=<eseguibile del browser> PICCOLO=/tmp/piccolo IMC_TEST_DIST=<build> python3 docs/audit/disco-pieno/confronto.py torna|chiude|grande|persist 5
Casi: torna = libera, torna nell'app, si salva, riavvia; chiude = libera e chiude senza tornare; grande = record da 4 MB con 1 MB libero; persist = con navigator.storage.persist.
Dopo ogni riavvio: ci sono `sano` (salvato prima) e `nuovo` (a disco pieno)? Due riavvii. E che cosa ha letto l'utente."""
import sys, os, collections
caso, N = sys.argv[1], int(sys.argv[2]); sys.argv = ['motore.py', '1']; T0 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'motore.py'); s = open(T0, encoding='utf-8').read(); testa = s[:s.index("def errori(g)")]
exec(compile(testa.replace("os.path.abspath(__file__)", "%r" % T0), T0, 'exec'))
C = "() => [!!Stato.prendi('sano'), !!Stato.prendi('nuovo')].map(x => x ? 'sì' : 'NO').join('/')"
FRASI = lambda l: ' + '.join(sorted({'MEMORIA PIENA' if 'Memoria del' in a else 'non salvata' if 'non salvat' in a else 'Modifiche salvate' if 'Modifiche salvate' in a else a[:40] for a in l})) or 'niente'
with sync_playwright() as p:
    c0 = collections.Counter(); arg = dict(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', **({'executable_path': os.environ['EXE']} if os.environ.get('EXE') else {}))
    for giro in range(N):
        u = T + 'k%d' % giro; os.makedirs(u); c = None
        def su(): c = p.chromium.launch_persistent_context(u, **arg); chiudi_rete(c, forza=True); return c
        def pag(c): g = c.new_page(); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar'); g.wait_for_function("() => Stato.rec.has('impostazioni')"); g.wait_for_timeout(500); return g
        try:
            c = su(); g = pag(c); pers = g.evaluate('() => navigator.storage.persist()') if caso == 'persist' else ''; g.evaluate("() => Stato.salva({ id: 'sano', type: 'appunto', updatedAt: 0, titolo: 'sano', testo: 'prima' })"); g.evaluate('() => Stato.scritto()'); g.wait_for_timeout(300)
            riempi(1000000 if caso == 'grande' else 0); g.evaluate("n => { let t = ''; while (t.length < n) t += Math.random().toString(36).slice(2); void Stato.salva({ id: 'nuovo', type: 'appunto', updatedAt: 0, titolo: 'P', testo: t }); }", 4000000 if caso == 'grande' else 30000); g.wait_for_timeout(2500)
            r = 'pieno: attesa %d, legge «%s»' % (g.evaluate('() => Stato.nonSalvati'), FRASI(g.evaluate(AVVISI))); os.remove(T + 'zavorra')
            if caso != 'chiude': g.evaluate(TORNA, 'hidden'); g.evaluate(TORNA, 'visible'); g.wait_for_timeout(5000); r += ' | tornato: attesa %d, legge «%s», riletto dal disco %s' % (g.evaluate('() => Stato.nonSalvati'), FRASI(g.evaluate(AVVISI)), g.evaluate("async () => { const l = (await DB.apri()).map(r => r.id); return l.includes('sano') + '/' + l.includes('nuovo'); }"))
            c.close(); c = su(); r += ' | 1° riavvio sano/nuovo ' + (g := pag(c)).evaluate(C); g.wait_for_timeout(1500); c.close(); c = su(); r += ' | 2° riavvio ' + pag(c).evaluate(C); c0['%s%s' % (r, ' | persist ' + str(pers) if caso == 'persist' else '')] += 1
        except Exception as e: c0['INTERROTTO ' + str(e)[:200].replace('\n', ' ')] += 1
        try: c and c.close()
        except Exception: pass
        os.path.exists(T + 'zavorra') and os.remove(T + 'zavorra'); shutil.rmtree(u, ignore_errors=True)
    for k, v in c0.items(): print('  %d × %s' % (v, k), flush=True)
os._exit(0)
