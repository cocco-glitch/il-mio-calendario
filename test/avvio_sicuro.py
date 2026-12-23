"""R2 (23/12/2026): avvio sicuro (08-sicuro.ts). Il guasto si mette in app.js (una schermata che cade quando incontra un certo titolo); dati inventati, Drive finto.
- A: cade la prima schermata: l'app si apre senza quel record e lo dice; il record resta su Drive e nel backup, non torna con la sync né alla riapertura; «Rimetti» lo rimette.
- B: cade una schermata aperta dopo: il pannello dice quale record è, si sceglie. C: cade l'avvio prima della prima schermata: riparte una volta sola, mai in ciclo.
- D: se non dipende dai dati, o i colpevoli sono più di 3, non si tocca niente. E: una versione corretta altrove, o una versione nuova dell'app, lo riporta. F: tempo con 12.000 record.
Uso: python3 test/avvio_sicuro.py"""
import http.server, os, re, socketserver, sys, threading
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive_finto import Drive, dispositivo, a_mano, sync, tutto_su
DIST = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist'); FOTO = os.environ.get('FOTO'); err = []
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=DIST, **k)
    def log_message(s, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), H); srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start(); base = 'http://127.0.0.1:%d/' % srv.server_address[1]
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
APP = open(os.path.join(DIST, 'app.js'), encoding='utf8').read()
def guasto(ctx, **dove):
    """dove: funzione → condizione JS su un record (`r`), o 'true' per cadere sempre."""
    t = APP
    for f, c in dove.items():
        t, n = re.subn(r'(function ' + f + r'\([^{]*\)\s*\{)', lambda m: m[1] + ('throw new Error("sempre");' if c == 'true' else 'for (const r of Stato.rec.values()) if (!r.deleted && (' + c + ')) throw new Error("bomba");'), t, count=1); assert n == 1, f
    ctx.unroute('**/app.js*'); ctx.route('**/app.js*', lambda r: r.fulfill(status=200, content_type='application/javascript', body=t))
AP = lambda i, t: {'id': i, 'type': 'appunto', 'updatedAt': 0, 'titolo': t, 'testo': 'testo di ' + i}
METTI = "async l => { for (const r of l) await Stato.salva(r); await Stato.scritto(); }"; QUI = "id => !!Stato.prendi(id)"; SU = "id => Stato.esportaTutto().find(r => r.id === id)?.testo ?? null"
def riapri(x):
    x.reload(); x.wait_for_selector('.tabbar, .vista-guasta'); a_mano(x)
with sync_playwright() as p:
    b = p.chromium.launch()
    d = Drive(); x = dispositivo(b, base, d); a_mano(x); sync(x); x.evaluate(METTI, [AP('buono', 'Lezione'), AP('b1', 'BOMBA uno'), AP('b2', 'BOMBA due')]); tutto_su(x)
    guasto(x.context, vistaOggi="/BOMBA/.test(r.titolo)"); riapri(x)
    ok(x.locator('.tabbar').count() == 1 and not x.locator('.vista-guasta').count() and [x.evaluate(QUI, i) for i in ('buono', 'b1', 'b2')] == [True, False, False], 'A la prima schermata si apre senza i due record colpevoli, gli altri ci sono')
    x.get_by_text('Messo da parte: appunto «BOMBA').first.wait_for(timeout=6000); t = x.inner_text('body'); ok('BOMBA uno' in t and 'BOMBA due' in t and 'resta su Drive e nel backup' in t, 'A e dice quali'); ok(x.evaluate(SU, 'b1') == 'testo di b1', 'A nel backup ci sono, com\'erano')
    if FOTO: x.set_viewport_size({'width': 360, 'height': 780}); x.screenshot(path=FOTO + '/r2-avviso.png')
    for _ in range(2): sync(x)
    ok(not x.evaluate(QUI, 'b1') and d.record()['b1']['testo'] == 'testo di b1' and not d.record()['b1'].get('deleted'), 'A la sync non lo riporta e su Drive resta'); riapri(x); ok(not x.locator('.vista-guasta').count() and 'Messo da parte' not in x.inner_text('body') and not x.evaluate(QUI, 'b1'), 'A alla riapertura si apre subito, senza ripetere l\'avviso')
    x.set_viewport_size({'width': 360, 'height': 780}); x.evaluate("() => { UI.altroSez = 'dati'; vai('altro'); }"); r = x.locator('[data-da-parte]'); ok(r.locator('button').count() == 2 and 'BOMBA uno' in r.inner_text() and x.evaluate('() => document.documentElement.scrollWidth') <= 360, 'A in Dati e backup restano elencati, con «Rimetti»')
    if FOTO: x.screenshot(path=FOTO + '/r2-elenco.png')
    sync(x); x.evaluate(METTI, [AP('altro', 'x')]); tutto_su(x); y = dispositivo(b, base, d); a_mano(y); sync(y); ok(y.evaluate(QUI, 'b1'), 'A sull\'altro dispositivo c\'è ancora')
    y.evaluate("async () => { const r = Stato.prendi('b1'); r.titolo = 'Corretto'; await Stato.salva(r); }"); tutto_su(y); sync(x); ok(x.evaluate("() => Stato.prendi('b1')?.titolo") == 'Corretto', 'E corretto altrove, torna da solo'); y.context.close()
    x.evaluate("async () => { const w = (await DB.apri()).find(r => r.id === 'parte:b2'); w.guasto = '0.0.1'; await DB.salva([w]); }"); x.context.unroute('**/app.js*'); riapri(x); ok(x.evaluate(QUI, 'b2') and not x.locator('.vista-guasta').count(), 'E con una versione nuova dell\'app il record si riprova e torna')
    # B
    guasto(x.context, vistaCalendario="/due/.test(r.titolo)"); riapri(x); ok(not x.locator('.vista-guasta').count() and x.evaluate(QUI, 'b2'), 'B Oggi si apre, niente è messo da parte da solo'); x.evaluate("() => vai('cal', 'mese')"); x.wait_for_selector('.vista-guasta'); t = x.inner_text('.vista-guasta')
    ok('appunto «BOMBA due»' in t and x.evaluate(QUI, 'b2'), 'B il Calendario cade: il pannello dice quale record è e non lo tocca')
    if FOTO: x.set_viewport_size({'width': 360, 'height': 780}); x.evaluate("() => { document.documentElement.style.setProperty('--scala', '1.25'); }"); x.screenshot(path=FOTO + '/r2-pannello.png')
    x.get_by_role('button', name='Mettilo da parte').click(); x.wait_for_selector('.vista-guasta', state='detached'); ok(not x.evaluate(QUI, 'b2'), 'B «Mettilo da parte»: il Calendario si apre'); x.get_by_role('button', name='Rimetti').click(); x.wait_for_function("() => !!Stato.prendi('b2')"); ok(x.evaluate("async () => (await DB.apri()).some(r => r.id === 'b2') && !(await DB.apri()).some(r => r.id === 'parte:b2')"), 'B «Rimetti»: torna, anche sul disco'); x.context.close()
    # C, D
    def solo(recs, **g):
        x = dispositivo(b, base, Drive()); x.evaluate(METTI, recs); guasto(x.context, **g); x.reload(); return x
    g = dispositivo(b, base, Drive()); g.evaluate(METTI, [AP('buono', 'Lezione'), AP('b3', 'BOMBA')]); t0 = APP.replace('Ripassi.inizializza();', "for (const r of Stato.rec.values()) if (r.titolo === 'BOMBA') throw new Error('bomba'); Ripassi.inizializza();"); assert t0 != APP
    g.context.route('**/app.js*', lambda r: r.fulfill(status=200, content_type='application/javascript', body=t0)); g.reload(); g.get_by_text('Messo da parte: appunto «BOMBA»').first.wait_for(timeout=10000); ok(g.evaluate(QUI, 'buono') and not g.evaluate(QUI, 'b3') and g.locator('.tabbar').count() == 1, 'C l\'avvio cade: riparte senza il record e lo dice'); g.context.close()
    g = dispositivo(b, base, Drive()); g.evaluate(METTI, [AP('buono', 'Lezione')]); t1 = APP.replace('await Stato.carica();', "await Stato.carica(); window.__giri = 1; throw new Error('sempre');", 1); g.context.route('**/app.js*', lambda r: r.fulfill(status=200, content_type='application/javascript', body=t1)); g.reload(); g.wait_for_selector('.vista-guasta')
    ok('non è riuscita ad avviarsi' in g.inner_text('body') and g.evaluate("() => !!Stato.prendi('buono') && localStorage.getItem('imc-ripartito') === null"), 'D l\'avvio cade per un difetto dell\'app: pannello di sempre, nessuna ripartenza, nessun record toccato'); g.context.close()
    x = solo([AP('buono', 'Lezione')], vistaOggi='true'); x.wait_for_selector('.vista-guasta'); ok(x.evaluate(QUI, 'buono') and x.get_by_role('button', name='Mettilo da parte').count() == 0, 'D una schermata che cade sempre: non dà la colpa a nessun record'); x.context.close()
    x = solo([AP('b%d' % i, 'BOMBA') for i in range(5)], vistaOggi="r.titolo === 'BOMBA'"); x.wait_for_selector('.vista-guasta'); ok(all(x.evaluate(QUI, 'b%d' % i) for i in range(5)), 'D cinque colpevoli: non si nasconde niente'); x.context.close()
    x = dispositivo(b, base, Drive()); x.evaluate("async () => { Stato.unisci(Array.from({ length: 12000 }, (_, i) => ({ id: 'r' + i, type: 'appunto', updatedAt: 1000 + i, titolo: i === 7000 ? 'BOMBA' : 'A' + i, testo: '' }))); await Stato.scritto(); }")
    ms = x.evaluate("() => { const v = () => { vistaOggi(); for (const r of Stato.rec.values()) if (r.titolo === 'BOMBA') throw 1; }, t = performance.now(), l = Sicuro.colpevoli(v); return [l.map(r => r.id).join(), Math.round(performance.now() - t)]; }"); ok(ms[0] == 'r7000' and ms[1] < 6000, 'F uno su 12.000 trovato in %d ms' % ms[1]); x.context.close(); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
