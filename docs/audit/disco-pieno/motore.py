"""Che errore dà il motore a disco pieno VERO, e che cosa fa l'app. Nato per WebKit (Safari), dove la memoria piena non era mai stata provata: l'app la riconosce dal nome dell'errore (memoriaPiena, 01-util.ts).
Gira nel Fumo WebKit della CI (IMC_BROWSER=webkit); in locale con Chromium. WebKit per Linux, non Safari su iPhone.
  mkdir -p /tmp/piccolo && mount -t tmpfs -o size=60m,mode=1777 tmpfs /tmp/piccolo
  IMC_TEST_DIST=<build> python3 docs/audit/disco-pieno/motore.py 3        giri; alla fine: umount /tmp/piccolo
Rosso se la modifica non resta in memoria, o non si salva da sola liberando spazio. Il nome dell'errore e la frase si stampano soltanto: sono il dato che si cerca."""
import sys, os, json, shutil
qui = os.path.dirname(os.path.abspath(__file__)); testa = open(os.path.join(qui, 'pieno.py'), encoding='utf-8').read(); exec(compile(testa[:testa.index('SALVA=')], os.path.join(qui, 'pieno.py'), 'exec'))
if not os.path.ismount(T): sys.exit('%s non è un disco a parte: riempirebbe quello del computer' % T)
rossi = []
# ascolta soltanto: ogni errore di richiesta, transazione e apertura, com'è
SPIA = """(() => { const E = window.__e = [], dico = (dove, x) => E.push({ dove, nome: x ? x.name : null, codice: x ? x.code : null, testo: x ? String(x.message).slice(0, 160) : null });
  const t = IDBDatabase.prototype.transaction; IDBDatabase.prototype.transaction = function (...a) { const x = t.apply(this, a); if (a[1] === 'readwrite') { x.addEventListener('error', e => dico('richiesta', e.target.error)); x.addEventListener('abort', () => dico('transazione', x.error)); } return x; };
  const o = IDBFactory.prototype.open; IDBFactory.prototype.open = function (...a) { const q = o.apply(this, a); q.addEventListener('error', () => dico('apertura', q.error)); return q; }; })()"""
# finché una scrittura piccola entra, il disco non è pieno: si continua fino al primo rifiuto. Fuori dall'app, su una connessione propria
SATURA = """() => new Promise(ok => { const q = indexedDB.open('il-mio-calendario'); q.onerror = () => ok('non si apre'); q.onsuccess = () => { const d = q.result; let n = 0;
  const giro = () => { if (n > 6000) { d.close(); return ok('MAI PIENO'); } let t; try { t = d.transaction('records', 'readwrite'); t.objectStore('records').put({ id: 'zav' + n++, type: 'zavorra', updatedAt: 1, x: 'z'.repeat(n % 9 ? 300 : 4000) }); } catch (e) { return ok(n + ' scritture, poi ' + e.name); }
    t.oncomplete = giro; t.onabort = () => { d.close(); ok(n + ' scritture, poi rifiutata'); }; }; giro(); }; })"""
TORNA = "s => { Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => s }); Object.defineProperty(document, 'hidden', { configurable: true, get: () => s === 'hidden' }); document.dispatchEvent(new Event('visibilitychange')); }"
AVVISI = "() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent.slice(0, 170))"
# la quota del browser, non il disco: si scrive finché rifiuta
QUOTA = """async () => { const d = await new Promise((ok, ko) => { const q = indexedDB.open('prova-quota', 1); q.onupgradeneeded = () => q.result.createObjectStore('s'); q.onsuccess = () => ok(q.result); q.onerror = () => ko(q.error); });
  const B = new Uint8Array(4 << 20); for (let i = 0; i < B.length; i += 65536) crypto.getRandomValues(B.subarray(i, i + 65536));   // a caso: gli zeri si comprimono e non riempiono
  let mb = 0; for (; mb < 400; mb += 4) { const si = await new Promise(ok => { const t = d.transaction('s', 'readwrite'); t.objectStore('s').put(B, mb); t.oncomplete = () => ok(true); t.onabort = () => ok(false); }); if (!si) break; }
  d.close(); return mb; }"""
def errori(g): return sorted({json.dumps(x, ensure_ascii=False) for x in g.evaluate('() => window.__e.splice(0)')})
def svuota():
    if os.path.exists(T + 'zavorra'): os.remove(T + 'zavorra')
with sync_playwright() as p:
    arg = dict(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
    def apri(u):
        c = p.chromium.launch_persistent_context(u, **arg); chiudi_rete(c, forza=True); c.add_init_script(SPIA); g = c.new_page(); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar'); g.wait_for_function("() => Stato.rec.has('impostazioni')"); g.wait_for_timeout(500); return c, g
    for giro in range(int(sys.argv[1])):
        for peso in (300, 30000, 1000000):
            u = T + 'm%d-%d' % (giro, peso); os.makedirs(u); c = None; nome = 'giro %d, modifica da %d byte' % (giro + 1, peso)
            try:
                c, g = apri(u)
                if not giro and peso == 300: print('motore', c.browser.browser_type.name if c.browser else os.environ.get('IMC_BROWSER', 'chromium'), '|', g.evaluate('() => navigator.userAgent'), '|', g.evaluate("async () => JSON.stringify(await navigator.storage?.estimate?.() || null)"), flush=True)
                g.evaluate("() => Stato.salva({ id: 'nuovo', type: 'appunto', updatedAt: 0, titolo: 'P', testo: 'prima' })"); g.evaluate('() => Stato.scritto()'); g.wait_for_timeout(300)
                riempi(0); s = g.evaluate(SATURA); print(nome, '|', s, '|', libero(), 'byte liberi'); [print('   motore   ', x) for x in errori(g)]
                g.evaluate("n => { void Stato.salva({ id: 'nuovo', type: 'appunto', updatedAt: 0, titolo: 'P', testo: 'x'.repeat(n) }); }", peso); g.wait_for_timeout(3000)
                n, mem, av = g.evaluate('() => Stato.nonSalvati'), g.evaluate("n => Stato.prendi('nuovo').testo.length === n", peso), g.evaluate(AVVISI); [print('   app      ', x) for x in errori(g)]
                print('   in attesa', n, '| in memoria', mem, '| dice «memoria piena»:', any('Memoria del dispositivo piena' in a for a in av), '|', av)
                if not n: print('   NON PIENO per questa modifica: già salvata, qui non si prova niente'); continue
                if not mem: rossi.append(nome + ': la modifica non è più in memoria')
                g.evaluate(TORNA, 'hidden'); svuota(); g.evaluate(TORNA, 'visible')
                try: g.wait_for_function('() => Stato.nonSalvati === 0', timeout=60000)
                except Exception: rossi.append(nome + ': liberato lo spazio non si salva da sola'); print('   NON SI SALVA', errori(g), g.evaluate(AVVISI))
                g.wait_for_timeout(300); c.close(); c, g = apri(u); r = g.evaluate("n => Stato.prendi('nuovo').testo.length === n", peso); print('   chiusa e riaperta:', 'SALVATA' if r else 'PERSA')
                if not r: rossi.append(nome + ': persa dopo la riapertura')
            except Exception as e: rossi.append(nome + ': interrotto ' + str(e)[:200].replace('\n', ' '))
            finally:
                svuota()
                try: c and c.close()
                except Exception: pass
                shutil.rmtree(u, ignore_errors=True)
    u = T + 'quota'; os.makedirs(u)
    try:
        c, g = apri(u); mb = g.evaluate(QUOTA); print('quota | rifiutata dopo', mb, 'MB |', libero(), 'byte liberi sul disco'); [print('   motore   ', x) for x in errori(g)]; c.close()
    except Exception as e: print('quota | interrotta', str(e)[:200].replace('\n', ' '))   # solo un dato in più
print('\nTUTTO OK' if not rossi else '\nFALLITI %d\n' % len(rossi) + '\n'.join(' FAIL ' + x for x in rossi), flush=True); os._exit(1 if rossi else 0)
