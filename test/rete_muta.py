"""N60 (25/12/2026): la rete accetta la richiesta e non risponde mai (né onload né onerror). Prima lo scheletro restava per sempre, senza messaggio.
- A Biblioteca: alla scadenza messaggio e «Riprova», che apre anche con la prima richiesta ancora ferma (indirizzo diverso: con lo stesso il browser non ne manda una seconda).
- B il file arriva tardi, dopo il messaggio: «Riprova» apre senza riscaricare. - C arrivano tutte e due le copie: la pagina resta, nessun errore nel Registro.
- D la catena dei piani (motore-piano.js poi il pezzo) ha UNA scadenza sola. - E pannello del quiz: lo dice, e riaperto funziona.
- F rifiutato subito: resta «Serve la connessione la prima volta».
Server vero (accetta e tace), non una rotta di Playwright: il blocco delle richieste uguali è del browser. Tempo dell'app accorciato: scadenza 20 s → 2 s."""
import functools, http.server, os, sys, threading, time
from playwright.sync_api import sync_playwright
from comune import RADICE, MASCOTTE_SPENTA, ruolo_url, FERMO

err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
FOTO = os.environ.get('IMC_FOTO', ''); ferma = {}; chieste = []; apri_tutto = threading.Event()
class Server(http.server.SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def do_GET(self):
        f = self.path.split('?')[0].lstrip('/')
        if f in ferma:
            chieste.append(f)
            if ferma[f] > 0: ferma[f] -= 1; apri_tutto.wait(60)
        try: super().do_GET()
        except (BrokenPipeError, ConnectionResetError): self.close_connection = True   # la pagina di prova si è chiusa con la richiesta ferma
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Server, directory=RADICE)); srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start(); URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
CORTA = "(() => { const v = window.setTimeout; window.setTimeout = (f, ms, ...x) => v(f, ms > 15000 && ms <= 20000 ? ms / 10 : ms, ...x); })()"
MAIN = "() => document.querySelector('main').innerText.replace(/\\s+/g, ' ').trim().slice(0, 90)"
ERRORI = "() => Registro.errori().filter(v => (v.l || v.liv) !== 'avviso').map(v => v.m)"

with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(f, n):
        global apri_tutto
        apri_tutto.set(); apri_tutto = threading.Event(); ferma.clear(); ferma.update({f: n}); chieste.clear()
        c = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', bypass_csp=True); c.add_init_script(CORTA); c.add_init_script(MASCOTTE_SPENTA); pg = c.new_page(); pg.goto(URL); pg.wait_for_selector('.tabbar'); return pg
    def arriva(pg, js, m, ms=8000):
        try: pg.wait_for_function(js, timeout=ms); si = True
        except Exception: si = False
        ok(si, m + ' (%s)' % pg.evaluate(MAIN)); return si
    MUTA = "() => /La rete non risponde, riprova tra poco/.test(document.querySelector('main').innerText)"; APERTA = "() => typeof BibliotecaPagina !== 'undefined' && /Aggiungi/.test(document.querySelector('main').innerText)"
    RIPROVA = "() => { const x = [...document.querySelectorAll('main button')].find(x => x.textContent === 'Riprova'); if (x) x.click(); return !!x; }"

    pg = pagina('biblioteca.js', 1); pg.evaluate("vai('biblioteca')")
    arriva(pg, MUTA, 'A la rete tace: alla scadenza lo dice')
    if FOTO: pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(FOTO, 'rete-muta-biblioteca.png'))
    pg.evaluate(RIPROVA); arriva(pg, APERTA, 'A «Riprova» apre con la prima richiesta ancora ferma'); ok(chieste.count('biblioteca.js') == 2, 'A due richieste (%d)' % chieste.count('biblioteca.js'))
    apri_tutto.set(); pg.wait_for_function("() => performance.getEntriesByType('resource').filter(x => x.name.includes('/biblioteca.js')).length === 2"); pg.wait_for_function(FERMO); ok(pg.evaluate(APERTA) and not [x for x in pg.evaluate(ERRORI) if 'declared' in x], 'C arriva anche la prima copia: la pagina resta, niente nel Registro %s' % pg.evaluate(ERRORI)); pg.context.close()

    pg = pagina('biblioteca.js', 1); pg.evaluate("vai('biblioteca')")
    if arriva(pg, MUTA, 'B la rete tace'):
        apri_tutto.set(); pg.wait_for_function("() => typeof Biblioteca !== 'undefined'"); pg.evaluate(RIPROVA)
    arriva(pg, APERTA, 'B arrivato tardi: «Riprova» apre'); ok(chieste.count('biblioteca.js') == 1, 'B senza riscaricare (%d)' % chieste.count('biblioteca.js')); pg.context.close()

    pg = pagina('motore-piano.js', 1); ferma['piano-crea.js'] = 1; t = time.time()
    x = pg.evaluate("() => { const t = setTimeout; return Promise.race([caricaChunk('piano-crea.js', () => false).then(() => 'aperto', e => e.message), new Promise(r => t(() => r('muto'), 3500))]); }"); d = time.time() - t
    ok(x == 'la rete non risponde, riprova tra poco' and d < 3, 'D catena dei piani: una scadenza sola (%s, %.1f s)' % (x, d)); pg.context.close()

    pg = pagina('quiz-calcolatrice.js', 1); pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1')", timeout=20000)
    pg.evaluate("""() => { const t = trovaScheda('C-3.1.1-1'); void QuizApp.apri(t.pk, t.m, t.micro, t.s, () => [{ id: 'n60', sk: t.s.id, t: 'mcq', lv: 'Sbarramento', q: 'Quanta energia?', o: ['10', '20', '30', '40', '50'], e: 'Dieci.' }], { occh: 'Prova', titolo: 'Quiz', modo: 'neuro', verifica: true }); }""")
    pg.wait_for_selector('.qz-strumenti'); pg.click('.qz-strumenti [aria-label="Calcolo"]'); PAN = "() => document.querySelector('.qz-pannello')?.innerText || ''"
    arriva(pg, "() => /Non disponibile: la rete non risponde, riprova tra poco/.test(document.querySelector('.qz-pannello')?.innerText)", 'E pannello «Calcolo»: lo dice')
    if FOTO: pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(FOTO, 'rete-muta-pannello.png'))
    pg.locator('.qz-pannello button', has_text='Chiudi pannello').click(); pg.click('.qz-strumenti [aria-label="Calcolo"]')
    arriva(pg, "() => typeof pannelloCalcolo !== 'undefined' && document.querySelectorAll('.qz-pannello button').length > 5", 'E riaperto: la calcolatrice c’è'); pg.context.close()

    pg = pagina('nessuno', 0); pg.route('**/biblioteca.js*', lambda r: r.abort()); pg.evaluate("vai('biblioteca')")
    arriva(pg, "() => /Serve la connessione la prima volta/.test(document.querySelector('main').innerText)", 'F rifiutato: resta la frase della connessione'); pg.context.close(); b.close()
apri_tutto.set(); srv.shutdown()
print('TUTTO OK rete_muta' if not err else 'FALLITI: ' + ' | '.join(err)); sys.exit(1 if err else 0)
