"""N60 (25/12/2026): la rete accetta la richiesta e non risponde mai (né onload né onerror). Prima lo scheletro restava per sempre, senza un modo per riprovare.
Regola (D): una rete lenta ma viva non finisce mai peggio di prima. La richiesta resta viva: a 20 s compare solo un avviso con «Riprova», e ciò che aspettava si riempie da sé quando il pezzo arriva.
- A Biblioteca toccata: avviso; «Riprova» apre con la prima richiesta ancora ferma (indirizzo diverso: con lo stesso il browser non ne manda una seconda). C la prima copia arriva dopo: non si esegue, nessun errore.
- B il pezzo arriva dopo l'avviso (21,5 e 26 s): si apre da sola e l'avviso se ne va, con una richiesta sola. - O la scheda «Adesso» di Oggi, non toccata: nessun avviso, si riempie da sola.
- E pannello del quiz: avviso, «Riprova» e la calcolatrice c'è. G avviso sparito: un altro tocco sulla stessa funzione lo rimostra; la seconda richiesta parte solo da «Riprova».
- P un pezzo chiesto appena arriva quello toccato (la fila) conta come toccato, ma solo per l'avviso dei 20 s; un precaricamento partito da un timer mai, nemmeno subito dopo.
- R l'avviso resta finché il pezzo manca (prima spariva dopo circa 8 s e restava la pagina vuota), si può chiudere con un tocco, e se ne va quando il pezzo arriva.
  Anche dopo un «Riprova» a vuoto: si ridice, e se lo si chiude un altro tocco lo rimostra.
  D due pezzi fermi: ne arriva uno, l'avviso resta per l'altro, e «Riprova» richiede solo quello che manca.
- S sospensione: orologio che salta o app nascosta non contano; i 20 s ripartono. - F rifiutato subito: «Serve la connessione la prima volta»; se cade una copia sola si aspetta l'altra.
Server vero (accetta e tace), non una rotta di Playwright: il blocco delle richieste uguali è del browser. Tempo dell'app accorciato di 10 volte: 20 s → 2 s."""
import functools, http.server, os, sys, threading
from playwright.sync_api import sync_playwright
from comune import RADICE, MASCOTTE_SPENTA, ruolo_url, FERMO

err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
FOTO = os.environ.get('IMC_FOTO', ''); ferma = {}; lento = {}; chieste = []; apri_tutto = threading.Event()
class Server(http.server.SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def do_GET(self):
        f = self.path.split('?')[0].lstrip('/')
        if f in lento: apri_tutto.wait(lento[f])   # rete lenta ma viva
        if f in ferma:
            chieste.append(f)
            if ferma[f] > 0: ferma[f] -= 1; apri_tutto.wait(60)
        try: super().do_GET()
        except (BrokenPipeError, ConnectionResetError): self.close_connection = True   # la pagina di prova si è chiusa con la richiesta ferma
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Server, directory=RADICE)); srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start(); URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
CORTA = "(() => { const v = window.setInterval; window.setInterval = (f, ms, ...x) => v(f, ms === 1000 ? 100 : ms, ...x); })()"
MAIN = "() => document.querySelector('main').innerText.replace(/\\s+/g, ' ').trim().slice(0, 90)"
ERRORI = "() => Registro.errori().filter(v => (v.l || v.liv) !== 'avviso').map(v => v.m)"

with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(f, n, orologio=False, tocco=True):
        global apri_tutto
        apri_tutto.set(); apri_tutto = threading.Event(); ferma.clear(); ferma.update({f: n}); chieste.clear()
        c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', bypass_csp=True); c.add_init_script(MASCOTTE_SPENTA); pg = c.new_page()
        if not tocco: c.add_init_script("Object.defineProperty(navigator, 'userActivation', { value: { isActive: false } })")   # per Chromium ogni comando di Playwright è un tocco
        if orologio: pg.clock.install(time='2026-12-20T10:00:00+01:00')
        else: c.add_init_script(CORTA)
        pg.goto(URL, wait_until='commit'); pg.wait_for_selector('.tabbar'); return pg
    def arriva(pg, js, m, ms=8000):
        try: pg.wait_for_function(js, timeout=ms); si = True
        except Exception: si = False
        ok(si, m + ' (%s)' % pg.evaluate(MAIN)); return si
    AVV = "[...document.querySelectorAll('#avvisi .avviso')].some(x => /La rete non risponde, riprova tra poco/.test(x.textContent))"; MUTA = '() => ' + AVV; ZITTO = '() => !' + AVV
    APERTA = "() => typeof BibliotecaPagina !== 'undefined' && /Aggiungi/.test(document.querySelector('main').innerText)"
    def bib(pg): pg.locator('.tabbar button', has_text='Biblioteca').click()
    def riprova(pg): pg.locator('#avvisi .avviso button', has_text='Riprova').click(timeout=3000)
    def doppi(pg): return [x for x in pg.evaluate(ERRORI) if 'declared' in x or 'duplicate' in x]
    def due(pg, f): pg.wait_for_function("f => performance.getEntriesByType('resource').filter(x => x.name.includes('/' + f)).length === 2", arg=f); pg.wait_for_function(FERMO)

    pg = pagina('biblioteca.js', 1); bib(pg)
    if arriva(pg, MUTA, 'A la rete tace: a 20 s lo dice'):
        if FOTO: pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(FOTO, 'rete-muta-biblioteca.png'))
        riprova(pg); arriva(pg, APERTA, 'A «Riprova» apre con la prima richiesta ancora ferma'); ok(chieste.count('biblioteca.js') == 2, 'A due richieste (%d)' % chieste.count('biblioteca.js')); ok(pg.evaluate(ZITTO), 'A l’avviso se ne va')
        pg.evaluate("() => { window.__err = []; addEventListener('error', e => __err.push(e.message)); }"); apri_tutto.set(); due(pg, 'biblioteca.js'); ok(pg.evaluate(APERTA) and not pg.evaluate('__err') and not doppi(pg), 'C arriva anche la prima copia: non si esegue, nessun errore %s' % pg.evaluate('__err'))
    pg.context.close()

    for quando in (21.5, 26):   # secondi dell'app
        pg = pagina('biblioteca.js', 1); bib(pg)
        if arriva(pg, MUTA, 'B %s s, Biblioteca: l’avviso' % quando): pg.evaluate('ms => new Promise(r => setTimeout(r, ms))', (quando - 20) * 100)
        apri_tutto.set(); arriva(pg, APERTA, 'B %s s: si apre da sola' % quando); ok(pg.evaluate(ZITTO) and chieste.count('biblioteca.js') == 1, 'B %s s: avviso via, una richiesta sola (%d)' % (quando, chieste.count('biblioteca.js'))); pg.context.close()
        pg = pagina('motore-studio.js', 1, tocco=False); pg.wait_for_selector('.adesso-riassunto'); fermo = pg.evaluate("() => document.querySelector('.adesso').innerText")
        pg.evaluate('ms => new Promise(r => setTimeout(r, ms))', quando * 100); ora = pg.evaluate("() => document.querySelector('.adesso').innerText")
        ok('risponde' not in ora and pg.evaluate(ZITTO), 'O %s s, Oggi non toccato: la scheda «Adesso» aspetta, senza avvisi (%s)' % (quando, ora.replace('\n', ' ')[:60]))
        apri_tutto.set(); arriva(pg, "() => { const x = document.querySelector('.adesso'); return typeof StudiaOraUI !== 'undefined' && !/^(…)?$|risponde|connessione/.test(x.querySelector('.adesso-riassunto')?.textContent.trim() || ''); }", 'O %s s: si riempie da sola (prima «%s»)' % (quando, fermo.replace('\n', ' ')[:40])); ok(chieste.count('motore-studio.js') == 1, 'O una richiesta sola'); pg.context.close()

    pg = pagina('quiz-calcolatrice.js', 1); pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1')", timeout=20000)
    pg.evaluate("""() => { const t = trovaScheda('C-3.1.1-1'); void QuizApp.apri(t.pk, t.m, t.micro, t.s, () => [{ id: 'n60', sk: t.s.id, t: 'mcq', lv: 'Sbarramento', q: 'Quanta energia?', o: ['10', '20', '30', '40', '50'], e: 'Dieci.' }], { occh: 'Prova', titolo: 'Quiz', modo: 'neuro', verifica: true }); }""")
    pg.wait_for_selector('.qz-strumenti'); pg.click('.qz-strumenti [aria-label="Calcolo"]')
    if arriva(pg, MUTA, 'E pannello «Calcolo»: lo dice'):
        if FOTO: pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(FOTO, 'rete-muta-pannello.png'))
        riprova(pg)
    arriva(pg, "() => typeof pannelloCalcolo !== 'undefined' && document.querySelectorAll('.qz-pannello button').length > 5", 'E «Riprova»: la calcolatrice c’è'); pg.context.close()

    pg = pagina('biblioteca.js', 1); bib(pg)
    if arriva(pg, MUTA, 'G l’avviso'): pg.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())"); pg.locator('.tabbar button', has_text='Oggi').click(); bib(pg)
    if arriva(pg, MUTA, 'G avviso sparito: un altro tocco lo rimostra'): ok(chieste.count('biblioteca.js') == 1, 'G nessuna seconda richiesta senza «Riprova» (%d)' % chieste.count('biblioteca.js')); riprova(pg)
    arriva(pg, APERTA, 'G «Riprova» apre'); pg.context.close()

    pg = pagina('biblioteca.js', 1, True); bib(pg); pg.clock.run_for(22000); ok(pg.evaluate(MUTA), 'R a 20 s lo dice')
    pg.clock.run_for(120000); ok(pg.evaluate(MUTA), 'R due minuti dopo l’avviso c’è ancora, con la pagina vuota (%s)' % pg.evaluate(MAIN)); ok(chieste.count('biblioteca.js') == 1, 'R nessuna richiesta in più (%d)' % chieste.count('biblioteca.js'))
    apri_tutto.set(); arriva(pg, APERTA, 'R il pezzo arriva: si apre'); ok(pg.evaluate(ZITTO), 'R e l’avviso se ne va'); pg.context.close()
    pg = pagina('biblioteca.js', 1); bib(pg)
    if arriva(pg, MUTA, 'R l’avviso, da chiudere'): pg.locator('#avvisi .avviso', has_text='La rete non risponde').click(position={'x': 12, 'y': 12}); ok(pg.evaluate(ZITTO) and chieste.count('biblioteca.js') == 1, 'R toccato si chiude, senza riprovare')
    pg.context.close()
    pg = pagina('biblioteca.js', 2); bib(pg)
    if arriva(pg, MUTA, 'R tace due volte: l’avviso'):
        riprova(pg); pg.wait_for_function(ZITTO); arriva(pg, MUTA, 'R «Riprova» a vuoto: lo ridice'); pg.locator('#avvisi .avviso', has_text='La rete non risponde').click(position={'x': 12, 'y': 12}); pg.locator('.tabbar button', has_text='Oggi').click(); bib(pg)
        arriva(pg, MUTA, 'R chiuso, un altro tocco lo rimostra'); ok(chieste.count('biblioteca.js') == 2, 'R due richieste (%d)' % chieste.count('biblioteca.js'))
    pg.context.close()
    lento['voce-studio.js'] = 5; pg = pagina('biblioteca.js', 1); bib(pg); pg.evaluate("() => { void caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined'); }")
    if arriva(pg, MUTA, 'D due pezzi fermi: l’avviso'):
        arriva(pg, "() => typeof VoceStudio !== 'undefined'", 'D ne arriva uno'); pg.evaluate('() => new Promise(r => setTimeout(r, 300))'); ok(pg.evaluate(MUTA), 'D l’avviso resta per l’altro')
        if pg.evaluate(MUTA): riprova(pg); arriva(pg, APERTA, 'D «Riprova» apre'); ok(chieste.count('biblioteca.js') == 2 and pg.evaluate(ZITTO), 'D richiesto solo quello che manca, avviso via')
    lento.clear(); pg.context.close()

    pg = pagina('biblioteca.js', 1, True); bib(pg); pg.clock.run_for(15000); pg.clock.fast_forward(3600000); pg.clock.run_for(15000)
    ok(pg.evaluate(ZITTO), 'S un’ora in tasca a metà attesa: nessun avviso, si riparte da capo'); pg.clock.run_for(7000); ok(pg.evaluate(MUTA), 'S 20 s svegli dopo il risveglio: lo dice'); pg.context.close()
    pg = pagina('biblioteca.js', 1, True); bib(pg); pg.evaluate("() => Object.defineProperty(document, 'hidden', { get: () => !!window.__via, configurable: true })"); pg.evaluate('__via = 1'); pg.clock.run_for(60000); pg.evaluate('__via = 0')
    pg.clock.run_for(15000); ok(pg.evaluate(ZITTO), 'S app nascosta per 60 s: non conta'); pg.clock.run_for(7000); ok(pg.evaluate(MUTA), 'S 20 s in primo piano: lo dice'); pg.context.close()

    # Il tocco vale 50 ms: quando si chiede il pezzo dopo non c'è più, come con una rete lenta
    BREVE = "Object.defineProperty(navigator, 'userActivation', { value: { get isActive() { return !!window.__dito; } } }); addEventListener('click', () => { window.__dito = 1; setTimeout(() => { window.__dito = 0; }, 50); }, true)"
    LENTA = "() => document.querySelector('#avvisi')?.innerText.includes('Rete lenta') || false"
    lento['biblioteca.js'] = .4; pg = pagina('biblioteca-pagina.js', 1); pg.evaluate(BREVE); inizio = pg.evaluate('() => performance.now()'); bib(pg)
    arriva(pg, MUTA, 'P in fila: il tocco ha chiesto biblioteca.js, è la sua pagina a non arrivare: lo dice'); ok(chieste == ['biblioteca-pagina.js'], 'P è ferma proprio la pagina %s' % chieste); lento.clear(); pg.wait_for_function('t => performance.now() > t + 5500', arg=inizio); ok(not pg.evaluate(LENTA), 'P in fila: a 4 s non dice «Rete lenta», lì serve un tocco vero'); pg.context.close()
    for ms in (0, 100, 400):   # un precaricamento che parte da un timer poco dopo l'arrivo di un pezzo toccato
        pg = pagina('cartelle.js', 1, True); pg.evaluate(BREVE); pg.evaluate("""ms => { window.__dito = 1; const p = caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined'); window.__dito = 0;
          return p.then(() => { setTimeout(() => { window.__pre = 1; caricaChunk('cartelle.js', () => false).catch(() => 0); }, ms); }); }""", ms); pg.clock.run_for(500)
        ok(pg.evaluate('() => window.__pre') == 1, 'P precaricamento partito dopo %d ms' % ms); pg.clock.run_for(6000); ok(not pg.evaluate(LENTA), 'P precaricamento dopo %d ms: a 4 s non dice nulla' % ms); pg.clock.run_for(20000); ok(pg.evaluate(ZITTO), 'P precaricamento dopo %d ms: nemmeno a 20 s' % ms); pg.context.close()

    pg = pagina('nessuno', 0); pg.route('**/biblioteca.js*', lambda r: r.abort()); bib(pg)
    arriva(pg, "() => /Serve la connessione la prima volta/.test(document.querySelector('main').innerText)", 'F rifiutato: resta la frase della connessione'); pg.context.close()
    pg = pagina('biblioteca.js', 1); pg.route('**/biblioteca.js*t=1*', lambda r: r.abort()); bib(pg)
    if arriva(pg, MUTA, 'F la rete tace'): riprova(pg); pg.wait_for_function("() => Registro.errori().some(v => /non caricato/.test(v.m))"); apri_tutto.set()
    arriva(pg, APERTA, 'F «Riprova» cade, la prima copia arriva: si apre'); pg.context.close(); b.close()
apri_tutto.set(); srv.shutdown()
print('TUTTO OK rete_muta' if not err else 'FALLITI: ' + ' | '.join(err)); sys.exit(1 if err else 0)
