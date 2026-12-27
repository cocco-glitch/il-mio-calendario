"""R63 con Drive collegato: disco pieno, spazio liberato, browser chiuso. Che cosa arriva a Drive, che cosa torna alla riapertura, e quale contatore si accorge del congelamento.
EXE=<browser> TESTA=<worktree> PICCOLO=<disco a parte> python3 congelato.py <giri> [ucciso]"""
import sys, os, collections, subprocess, time, json
EXE1 = os.environ['EXE']; N = int(sys.argv[1]); modo = sys.argv[2] if len(sys.argv) > 2 else 'pieno'; sys.argv = ['motore.py', '1']; T0 = os.environ['TESTA'] + '/docs/audit/disco-pieno/motore.py'; s = open(T0, encoding='utf-8').read(); testa = s[:s.index("def errori(g)")]
exec(compile(testa.replace("os.path.abspath(__file__)", "%r" % T0), T0, 'exec'))
import drive_finto as D
# stato visto dall'app: sano (testo), dopo, ev (eliminato?), tardi, nuovo
C = "() => { const r = i => Stato.rec.get(i); return ['sano:' + (r('sano') ? r('sano').testo : 'NO'), 'nuovo:' + (r('nuovo') ? 'sì' : 'NO'), 'dopo:' + (r('dopo') ? 'sì' : 'NO'), 'ev:' + (!r('ev') ? 'assente' : r('ev').deleted ? 'eliminato' : 'VIVO'), 'tardi:' + (r('tardi') ? 'sì' : 'NO')].join(' '); }"
LEGGI = """async () => { const o = {}, W = p => Promise.race([p, new Promise(k => setTimeout(() => k('LENTO'), 3000))]);
  o.idb = await W(new Promise(k => { const q = indexedDB.open('conta', 1); q.onupgradeneeded = () => q.result.createObjectStore('s'); q.onerror = () => k('ERR'); q.onsuccess = () => { const g = q.result.transaction('s').objectStore('s').get(1); g.onsuccess = () => { q.result.close(); k(g.result || 0); }; g.onerror = () => k('ERR'); }; }));
  o.ls = +(localStorage.getItem('conta') || 0); o.cookie = +((/(?:^|; )conta=(\\d+)/.exec(document.cookie) || [])[1] || 0);
  o.opfs = await W((async () => { try { const r = await navigator.storage.getDirectory(); return +(await (await (await r.getFileHandle('conta')).getFile()).text()) || 0; } catch (e) { return e.name === 'NotFoundError' ? 0 : e.name; } })());
  o.cache = await W((async () => { try { const x = await (await caches.open('conta')).match('/conta'); return x ? +(await x.text()) : 0; } catch (e) { return e.name; } })()); return o; }"""
SCRIVI = """async n => { const e = []; await new Promise(k => { const q = indexedDB.open('conta', 1); q.onupgradeneeded = () => q.result.createObjectStore('s'); q.onerror = () => { e.push('idb'); k(); }; q.onsuccess = () => { const t = q.result.transaction('s', 'readwrite'); t.objectStore('s').put(n, 1); t.oncomplete = () => { q.result.close(); k(); }; t.onabort = () => { e.push('idb'); k(); }; }; });
  try { localStorage.setItem('conta', n); } catch (_) { e.push('ls'); } document.cookie = 'conta=' + n + ';max-age=9999999;path=/';
  try { const w = await (await (await navigator.storage.getDirectory()).getFileHandle('conta', { create: true })).createWritable(); await w.write('' + n); await w.close(); } catch (x) { e.push('opfs ' + x.name); }
  try { await (await caches.open('conta')).put('/conta', new Response('' + n)); } catch (x) { e.push('cache ' + x.name); } return e.join(','); }"""
def ferma(u):
    subprocess.run(['pkill', '-9', '-f', 'user-data-dir=' + u]); time.sleep(1); [os.path.lexists(u + '/' + x) and os.remove(u + '/' + x) for x in ('SingletonLock', 'SingletonCookie', 'SingletonSocket')]
with sync_playwright() as p:
    c0 = collections.Counter(); tipi = collections.Counter(); arg = dict(viewport={'width': 390, 'height': 844}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', bypass_csp=True)
    for giro in range(N):
        u = T + 'w%d' % giro; os.makedirs(u); d = D.Drive(); c = None
        def su():
            c = p.chromium.launch_persistent_context(u, **arg); c.route('**/*google*/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto')); c.expose_function('__drv', lambda m, x, y: d.chiama(m, x, y)); c.add_init_script(D.GIS); c.add_init_script('window.R63 = %r;' % os.environ.get('R63', '0')); return c
        def pag(c): return D.dispositivo(None, BASE, d, ctx=c)
        def su_drive(): r = d.record(); return 'Drive[sano:%s dopo:%s ev:%s tardi:%s]' % (r.get('sano', {}).get('testo', 'NO'), 'sì' if 'dopo' in r else 'NO', 'eliminato' if r.get('ev', {}).get('deleted') else 'VIVO' if 'ev' in r else 'assente', 'sì' if 'tardi' in r else 'NO')
        try:
            os.environ['EXE'] = EXE1; c = su(); g = pag(c); g.evaluate("async () => { await Stato.salva({ id: 'sano', type: 'appunto', updatedAt: 0, titolo: 'sano', testo: 'prima' }); await Stato.salva({ id: 'ev', type: 'evento', updatedAt: 0, titolo: 'Esame', inizio: '2027-01-11T09:00', fine: '2027-01-11T10:00', tuttoIlGiorno: false }); }")
            D.tutto_su(g); g.evaluate(SCRIVI, 1); g.wait_for_timeout(1500); c.close(); c = su(); g = pag(c); g.wait_for_timeout(4000)   # come nella vita: l'accesso a Google è di giorni prima, non della sessione col disco pieno
            g.evaluate('() => { window.__auto = Drive.stato.sync + " " + (Drive.stato.email ? "dentro" : "fuori"); }'); auto0 = g.evaluate('() => window.__auto')
            if modo == 'pieno':
                riempi(0); g.evaluate("() => { void Stato.salva({ id: 'nuovo', type: 'appunto', updatedAt: 0, titolo: 'P', testo: 'x'.repeat(30000) }); }"); g.wait_for_timeout(2500); g.evaluate("() => { void Stato.salva({ id: 'durante', type: 'appunto', updatedAt: 0, titolo: 'D', testo: 'x'.repeat(200) }); }"); g.wait_for_timeout(1500); att = g.evaluate('() => Stato.nonSalvati'); os.remove(T + 'zavorra')
            else: att = '-'
            c.close(); c = su(); g = pag(c)
            # sessione A: si lavora con Drive collegato, la sincronia parte da sola
            l1 = g.evaluate(LEGGI); e2 = g.evaluate(SCRIVI, 2); D.tutto_su(g)
            g.evaluate("async () => { await Stato.salva({ ...Stato.prendi('sano'), testo: 'seconda' }); await Stato.salva({ id: 'dopo', type: 'appunto', updatedAt: 0, titolo: 'dopo', testo: 'y' }); await Stato.elimina('ev'); }"); g.wait_for_timeout(8000); a = su_drive()
            g.evaluate("() => { void Stato.salva({ id: 'tardi', type: 'appunto', updatedAt: 0, titolo: 'tardi', testo: 'z' }); }"); g.wait_for_timeout(300); g.evaluate(TORNA, 'hidden'); g.wait_for_timeout(500)
            if modo == 'ucciso': ferma(u)
            try: c.close()
            except Exception: pass
            r = 'accesso da solo: %s | attesa %s | A, da sola: %s | alla chiusura: %s' % (auto0, att, a, su_drive()); os.environ['EXE'] = os.environ.get('EXE2', EXE1); c = su(); g = pag(c); prima = g.evaluate(C); l2 = g.evaluate(LEGGI)
            stato = 'SVUOTATO' if l2['idb'] == 0 else 'CONGELATO' if l2['idb'] < l2['opfs'] else 'SANO'   # il contatore, non lo schermo: la sincronia può arrivare prima della lettura
            g.wait_for_timeout(8000); r += ' | riapertura: %s → da sola in 8 s: %s' % (prima, g.evaluate(C)); D.tutto_su(g); r += ' → chiesta: %s, %s' % (g.evaluate(C), su_drive())
            g.evaluate(SCRIVI, 3); g.wait_for_timeout(500); c.close(); c = su(); g = pag(c); prima = g.evaluate(C); l3 = g.evaluate(LEGGI); D.tutto_su(g); r += ' | 2ª: %s → %s, %s' % (prima, g.evaluate(C), su_drive())
            tipi[stato] += 1; c0[stato + ' | ' + r] += 1; print('   giro', giro, stato, g.evaluate('() => /Chrome\\/(\\d+)/.exec(navigator.userAgent)[1]'), '| scrivi 2 fallite:', e2 or '-', '| letti', json.dumps(l1), json.dumps(l2), json.dumps(l3), flush=True)
        except Exception as e: c0['INTERROTTO ' + str(e)[:250].replace('\n', ' ')] += 1
        try: c and c.close()
        except Exception: pass
        os.path.exists(T + 'zavorra') and os.remove(T + 'zavorra'); shutil.rmtree(u, ignore_errors=True)
    print(dict(tipi)); [print('  %d × %s' % (v, k), flush=True) for k, v in c0.items()]
os._exit(0)
