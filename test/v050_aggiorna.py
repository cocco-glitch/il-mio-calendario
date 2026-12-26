# Test v0.50 → v0.58.5: service worker, aggiornamento senza banner (puntino su Altro, automatico a freddo) + limite delle immagini (BP1 §6, §7).
import os, sys, re, http.server, threading, functools
from playwright.sync_api import sync_playwright
from comune import servi
QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.join(QUI, '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

sw = open(os.path.join(QUI, '..', 'public', 'sw.js'), encoding='utf-8').read()
install = re.search(r"addEventListener\('install'.*?\n\}\);", sw, re.S).group(0)
ok('skipWaiting' not in re.sub(r'//.*', '', install), 'install senza skipWaiting')
ok("e.data === 'salta'" in sw and 'self.skipWaiting()' in sw, "skipWaiting solo sul messaggio 'salta'")
ok("e.data === 'versione?'" in sw and "e.ports[0].postMessage(APP + '+' + CACHE.slice(4))" in sw, 'il worker risponde con versione dell’app e build (B1, R21 U-170)')
# audit n. 16 (19/12): il waitUntil critico raccoglie la precache della versione e gli statici (imc-statici), mai pdf.js
ok('imc-lib' in install and "caches.open(CACHE).then(c => c.addAll(FILE.map(f => new Request(f, { cache: 'reload' }))))" in install.split('waitUntil(')[1].split(chr(10))[0]
   and 'imc-lib' not in install.split('waitUntil(')[1].split(chr(10))[0], 'pdf.js fuori dal waitUntil critico; precache con cache reload (v0.57)')

FINTI = """(opz) => {
  const ev = (o) => { o.ascolta = {}; o.addEventListener = (t, f) => { (o.ascolta[t] = o.ascolta[t] || []).push(f); }; o.lancia = (t) => (o.ascolta[t] || []).forEach(f => f()); return o; };
  const posta = []; const waiting = { postMessage: (m, porte) => { posta.push(m); if (m === 'versione?' && opz.ver != null && porte) porte[0].postMessage(opz.ver); if (m === 'salta-se-solo' && opz.altraFinestra) porte[0].postMessage('no'); } };
  const reg = ev({ waiting: opz.waiting ? waiting : null, installing: null, cercate: 0, update: () => { reg.cercate++; if (opz.senzaRete) return Promise.reject(new TypeError('rete')); if (opz.arriva) reg.waiting = waiting; return Promise.resolve(); } });
  const sw = ev({ controller: opz.controller ? {} : null });
  let ricariche = 0;
  window.__f = { reg, sw, posta, waiting, get ricariche() { return ricariche; } };
  Aggiornamento.collega(reg, sw, () => { ricariche++; });
}"""
# v0.58.5: niente banner fisso (U2), mai per la stessa versione (B1), aggiornamento automatico a freddo
banner = lambda pg: pg.locator('#avvisi .avviso', has_text='Nuova versione').count()
puntino = lambda pg: pg.locator('.tabbar .punto-agg').count()
TIMER = "() => localStorage.setItem('imc-timer', JSON.stringify({ inizio: Date.now(), durata: 25, fase: 'studio' }))"
def nuova(pg):
    pg.evaluate("() => localStorage.removeItem('imc-timer')"); pg.reload(); pg.wait_for_selector('.tabbar')
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844})
    ctx.route('**/cdnjs.cloudflare.com/**', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    VER = pg.evaluate('VERSIONE'); BUILD = pg.evaluate('BUILD')

    # --- prima installazione: nessun controller → niente, nessuna ricarica ---
    pg.evaluate(FINTI, {'controller': False, 'waiting': True, 'ver': '9.9.9+zzzzzzzz'})
    pg.evaluate("() => { __f.sw.lancia('controllerchange'); }"); pg.wait_for_timeout(300)
    ok(pg.evaluate("__f.posta") == [] and pg.evaluate("__f.ricariche") == 0, 'prima installazione: niente aggiornamento né ricarica')

    # --- avvio a freddo, app libera: si aggiorna da sola, senza banner ---
    nuova(pg)
    pg.evaluate(FINTI, {'controller': True, 'waiting': True, 'ver': '9.9.9+zzzzzzzz'}); pg.wait_for_timeout(300)
    ok(pg.evaluate("__f.posta") == ['versione?', 'salta-se-solo'] and banner(pg) == 0, 'freddo + app libera: salta automatico, nessun banner (%s)' % pg.evaluate("__f.posta"))
    pg.evaluate("() => { __f.sw.lancia('controllerchange'); __f.sw.lancia('controllerchange'); }")
    ok(pg.evaluate("__f.ricariche") == 1, 'controllerchange → una sola ricarica')

    # --- avvio a freddo con il timer attivo: niente ricarica, puntino su Altro + riga in Altro ---
    nuova(pg); pg.evaluate(TIMER)
    pg.evaluate(FINTI, {'controller': True, 'waiting': True, 'ver': '9.9.9+zzzzzzzz'}); pg.wait_for_timeout(300)
    ok(pg.evaluate("__f.posta") == ['versione?'] and puntino(pg) == 1 and banner(pg) == 0, 'timer attivo: nessun salta, puntino su Altro, nessun banner')
    ok(pg.locator('.tabbar button[aria-label="Altro · aggiornamento pronto"]').count() == 1, 'nome accessibile del tab Altro con aggiornamento')
    pg.locator('.tabbar button[aria-label="Altro · aggiornamento pronto"]').click(); pg.wait_for_selector('.agg-pronto')
    ok(('v%s → v9.9.9' % VER) in pg.inner_text('.agg-pronto'), 'riga in Altro con le due versioni: ' + pg.inner_text('.agg-pronto')[:60])
    pg.locator('.agg-pronto button', has_text='Aggiorna').click()
    ok(pg.evaluate("__f.posta") == ['versione?', 'salta'], "Aggiorna → postMessage('salta')")

    # --- 23/12: iPadOS riapre l'app dalla memoria: la versione nuova si cerca al ritorno, e dopo 5 minuti via entra da sola ---
    TORNA = """(min) => { const t0 = Date.now, metti = (h) => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => h }); document.dispatchEvent(new Event('visibilitychange')); };
      metti(true); window.__piu = (window.__piu || 0) + min * 6e4; const base = window.__t0 = window.__t0 || t0.bind(Date); Date.now = () => base() + window.__piu; metti(false); }"""
    nuova(pg); pg.evaluate(FINTI, {'controller': True, 'waiting': False, 'ver': '9.9.9+zzzzzzzz'})
    pg.evaluate(TORNA, 2); ok(pg.evaluate("__f.reg.cercate") == 0, 'ritorno dopo 2 minuti: non si cerca ogni volta')
    pg.evaluate(TORNA, 40); ok(pg.evaluate("__f.reg.cercate") == 1, 'ritorno dopo 40 minuti: si cerca la versione nuova (%s)' % pg.evaluate("__f.reg.cercate"))
    nuova(pg); pg.evaluate(TIMER); pg.evaluate(FINTI, {'controller': True, 'waiting': True, 'ver': '9.9.9+zzzzzzzz'}); pg.wait_for_selector('.tabbar .punto-agg')
    pg.evaluate(TORNA, 10); ok(pg.evaluate("__f.posta") == ['versione?'], 'al ritorno con il timer attivo: non si interrompe lo studio')
    pg.evaluate("() => localStorage.removeItem('imc-timer')"); pg.evaluate(TORNA, 1); ok(pg.evaluate("__f.posta") == ['versione?'], 'via solo 1 minuto: non si ricarica sotto le mani')
    pg.evaluate(TORNA, 10); ok(pg.evaluate("__f.posta")[-1] == 'salta-se-solo' and pg.evaluate("document.body.inert"), 'via 10 minuti, app libera: entra da sola, e fino alla ricarica i tocchi sono fermi (%s)' % pg.evaluate("__f.posta"))
    dopo = pg.evaluate("() => new Promise(si => { const i = performance.now(), g = () => !document.body.inert ? si(performance.now() - i) : performance.now() - i > 9000 ? si(-1) : setTimeout(g, 50); g(); })")
    ok(0 < dopo < 6500, 'se la ricarica non parte, dopo 5 s i tocchi tornano (%d ms)' % dopo)
    # una registrazione, una trascrizione o un quiz in corso (la pillola) non si interrompono mai
    nuova(pg); pg.evaluate(TIMER); pg.evaluate(FINTI, {'controller': True, 'waiting': True, 'ver': '9.9.9+zzzzzzzz'}); pg.wait_for_selector('.tabbar .punto-agg')
    pg.evaluate("() => { localStorage.removeItem('imc-timer'); const p = document.createElement('div'); p.className = 'audio-pillola'; document.body.append(p); }")
    pg.evaluate(TORNA, 20); ok(pg.evaluate("__f.posta") == ['versione?'], 'registrazione in corso, via 20 minuti: nessuna ricarica (%s)' % pg.evaluate("__f.posta"))
    # due finestre aperte: il worker dice no, resta «Aggiorna» e i tocchi tornano subito
    nuova(pg); pg.evaluate(FINTI, {'controller': True, 'waiting': True, 'altraFinestra': True, 'ver': '9.9.9+zzzzzzzz'}); pg.wait_for_selector('.tabbar .punto-agg')
    ok(pg.evaluate("!document.body.inert && __f.ricariche === 0"), 'altra finestra aperta: nessuna ricarica, puntino su Altro')
    # prima installazione: appena il worker prende il controllo si comincia a cercare, senza ricaricare
    nuova(pg); pg.evaluate(FINTI, {'controller': False, 'waiting': False, 'ver': '9.9.9+zzzzzzzz'})
    pg.evaluate("() => { __f.sw.controller = {}; __f.sw.lancia('controllerchange'); }"); pg.evaluate(TORNA, 40)
    ok(pg.evaluate("__f.ricariche") == 0 and pg.evaluate("__f.reg.cercate") == 1, 'prima installazione mai richiusa: gli aggiornamenti si cercano, nessuna ricarica (%s)' % pg.evaluate("[__f.ricariche, __f.reg.cercate]"))
    for opz, atteso in (({}, 'Hai già l’ultima versione'), ({'arriva': True}, 'Pronto: tocca «Aggiorna»'), ({'senzaRete': True}, 'Non riuscito: riprova con internet')):
        nuova(pg); pg.evaluate(FINTI, {'controller': True, 'waiting': False, 'ver': '9.9.9+zzzzzzzz', **opz}); pg.evaluate("vai('altro')"); pg.wait_for_selector('.agg-cerca')
        largo = pg.evaluate("document.documentElement.scrollWidth - innerWidth"); pg.evaluate("window.__b = document.querySelector('.agg-cerca')"); pg.click('.agg-cerca')
        pg.wait_for_function("() => !/^(Cerca|Cerco|Scarico)/.test(__b.textContent)"); ok(pg.evaluate("__b.textContent") == atteso and largo <= 0, 'Altro, «Cerca aggiornamenti» → «%s» (%s)' % (atteso, pg.evaluate("__b.textContent")))
        if opz.get('arriva'): ok(pg.locator('.agg-pronto').count() == 1, 'e compare «Aggiornamento pronto · Aggiorna»')

    # --- stessa versione già in esecuzione: nulla da proporre (B1) ---
    nuova(pg); pg.evaluate(TIMER)
    pg.evaluate(FINTI, {'controller': True, 'waiting': True, 'ver': VER + '+' + BUILD}); pg.wait_for_timeout(300)
    ok(pg.evaluate("__f.posta") == ['versione?'] and puntino(pg) == 0, 'stessa build: nessun puntino, nessun salta')
    # R21 U-170: stessa versione dell'app ma build diversa (correzioni senza cambio di numero): si propone, con un'etichetta vera
    nuova(pg); pg.evaluate(TIMER)
    pg.evaluate(FINTI, {'controller': True, 'waiting': True, 'ver': VER + '+zzzzzzzz'}); pg.wait_for_selector('.tabbar .punto-agg', state='attached', timeout=5000)
    ok(puntino(pg) == 1, 'stessa versione, build nuova: puntino su Altro')
    ok(pg.evaluate("(v) => [Aggiornamento.etichetta(v + '+zzzzzzzz'), Aggiornamento.etichetta('mxavvyr6')]", VER) == [' (v%s, correzioni)' % VER, ''],
       'etichetta: «correzioni» con la stessa versione; niente id della build da un worker vecchio')

    # --- worker vecchio che non risponde alla domanda: si propone comunque (dopo l'attesa) ---
    nuova(pg); pg.evaluate(TIMER)
    pg.evaluate(FINTI, {'controller': True, 'waiting': True, 'ver': None}); pg.wait_for_timeout(1800)
    ok(puntino(pg) == 1, 'worker senza risposta: puntino dopo il timeout')

    # --- aggiornamento trovato mentre l'app è aperta (updatefound → installed): puntino, mai ricarica da sola ---
    nuova(pg)
    pg.evaluate(FINTI, {'controller': True, 'waiting': False, 'ver': '9.9.9+zzzzzzzz'}); pg.wait_for_timeout(200)
    ok(puntino(pg) == 0, 'nessun puntino senza aggiornamenti')
    pg.evaluate("""() => { const n = { state: 'installing', ascolta: [], addEventListener(t, f) { this.ascolta.push(f); } };
      __f.reg.installing = n; __f.reg.lancia('updatefound'); n.state = 'installed'; __f.reg.waiting = __f.waiting; n.ascolta.forEach(f => f()); n.ascolta.forEach(f => f()); }""")
    pg.wait_for_timeout(300)
    ok(puntino(pg) == 1 and pg.evaluate("__f.posta") == ['versione?'] and banner(pg) == 0, 'updatefound → installed: un puntino, una sola domanda, nessun salta (%s)' % pg.evaluate("__f.posta"))
    pg.evaluate("() => localStorage.removeItem('imc-timer')")

    # --- service worker vero su 127.0.0.1: installa e prende il controllo anche con la CDN di pdf.js irraggiungibile ---
    r = pg.evaluate("""async () => { const reg = await navigator.serviceWorker.register('sw.js'); await navigator.serviceWorker.ready;
      for (let i = 0; i < 50 && !navigator.serviceWorker.controller; i++) await new Promise(r => setTimeout(r, 100));
      const nomi = await caches.keys(); const c = nomi.find(n => /^imc-[a-z0-9]{8,}$/.test(n));   // la cache della versione (non imc-lib, imc-pdf, imc-statici, imc-studio) const app = c ? !!(await (await caches.open(c)).match('app.js')) : false;
      return { attivo: !!reg.active, ctrl: !!navigator.serviceWorker.controller, c, app }; }""")
    ok(r['attivo'] and r['ctrl'] and r['app'], 'SW installato e attivo senza pdf.js (%s)' % r)

    # comprimiImmagine tolta il 09/12 (D11, U-133: mai chiamata dall'app); il suo controllo con lei

    # --- limite visione 20 MB: errore chiaro, nessuna chiamata ---
    r = pg.evaluate("""async () => { let chiamate = 0; const f0 = window.fetch; window.fetch = async (...a) => { chiamate++; return f0(...a); };
      IA.impostaChiave('groq', 'gsk_prova_finta_1234567890');
      const piccolo = 'data:image/png;base64,' + 'A'.repeat(4000);
      const grande = 'data:image/png;base64,' + 'A'.repeat(Math.ceil(21 * 1048576 * 4 / 3));
      let msg = ''; await caricaChunk('mano-editor.js', () => typeof leggiImmagine !== 'undefined'); try { await leggiImmagine('leggi', grande); } catch (e) { msg = String(e.message); }
      window.fetch = f0; IA.impostaChiave('groq', '');
      return { msg, chiamate, nP: MediaStore.byteDataUrl(piccolo), nG: MediaStore.byteDataUrl(grande) }; }""")
    ok(r['nP'] == 3000, 'byte dal data URL (%s)' % r['nP'])
    ok('troppo grande' in r['msg'] and '20 MB' in r['msg'] and r['chiamate'] == 0, 'immagine > 20 MB: errore chiaro, nessun invio (%s, %d chiamate)' % (r['msg'][:60], r['chiamate']))
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)), *err, sep='\n'); sys.exit(1 if err else 0)
