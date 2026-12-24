"""N34 (24/12, foto dell'utente: «Can't find variable: Cartelle» in Biblioteca): una pagina rimasta in memoria con l'app di prima chiede un
modulo quando sul sito, o nel service worker, c'è già la versione uscita dopo. Due versioni vere: due cartelle della stessa build con id
diversi (come due `node build.mjs` di fila) e, nella seconda, le funzioni di biblioteca.js che usano un nome che la prima app non ha.
Prima della correzione la pagina vecchia eseguiva i moduli nuovi. Ora: il modulo non si usa, l'app lo dice e offre «Ricarica»; se è libera
si ricarica da sola, una volta per versione. Casi: worker già passato alla nuova, nessun worker, timer, testo scritto, due finestre,
lavoro in corso, app uscite prima (chiedono solo
?v=), worker più vecchio della pagina, senza rete, artefatto."""
import os, re, shutil, tempfile
from playwright.sync_api import sync_playwright
from comune import servi, attendi_async

dist = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
tmp = tempfile.mkdtemp(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def leggi(f):
    with open(f, encoding='utf-8') as x: return x.read()
def scrivi(f, t):
    with open(f, 'w', encoding='utf-8') as x: x.write(t)

ID = re.search(r"const CACHE = 'imc-([a-z0-9]+)'", leggi(os.path.join(dist, 'sw.js'))).group(1)
def versione(nome, id_, nuova=False, artefatto=False):
    """La stessa build con un altro id, in tutti i file dove build.mjs lo scrive."""
    d = os.path.join(tmp, nome); shutil.copytree(dist, d)
    for f in os.listdir(d):
        if not f.endswith('.js'): continue
        p = os.path.join(d, f); t = leggi(p); t2 = t.replace(ID, id_).replace('IB="%s"' % ID[-4:], 'IB="%s"' % id_[-4:], 1)
        if nuova and f == 'biblioteca.js': t2 += '\nfor (const k of Object.keys(Biblioteca)) { const f = Biblioteca[k]; if (typeof f === "function") Biblioteca[k] = (...a) => { PezzoNuovo.toString(); return f(...a); }; }\n'
        if nuova and f == 'app.js': t2 += '\nvar PezzoNuovo = 1;\n'
        if artefatto and f == 'app.js': t2 = re.sub(r'''(["'])__ARTEFATTO__\1''', "'si'", t2)
        if t2 != t: scrivi(p, t2)
    if artefatto: os.remove(os.path.join(d, 'sw.js'))
    return d
A, B = versione('a', 'aaaaa111'), versione('b', 'bbbbb222', nuova=True)
FRASE = 'L’app si è aggiornata: ricaricala per aprire questa parte.'
BIB = ".tabbar button:has-text('Biblioteca')"
AVVISI = "() => Array.from(document.querySelectorAll('#avvisi .avviso'), x => x.dataset.testo)"
PASSA = """async () => { const g = await navigator.serviceWorker.getRegistration(); const arriva = new Promise(k => g.addEventListener('updatefound', () => k(g.installing), { once: true }));
  await g.update(); const w = g.installing || g.waiting || await arriva;
  await new Promise(k => { const f = () => { if (w.state === 'installed') w.postMessage('salta'); if (w.state === 'activated') k(); }; w.addEventListener('statechange', f); f(); }); }"""

class Sito:
    """Una cartella servita; esce() mette al suo posto un'altra versione, come un rilascio."""
    def __init__(s, d):
        s.d = os.path.join(tmp, 'sito%d' % len(os.listdir(tmp))); shutil.copytree(d, s.d); s.srv, s.url = servi(s.d)
    def esce(s, d):
        for f in os.listdir(d):
            if os.path.isfile(os.path.join(d, f)): scrivi(os.path.join(s.d, f), leggi(os.path.join(d, f))) if f.endswith('.js') else None
def pagina(ctx, sito, worker):
    pg = ctx.new_page(); pg.guasti = []; pg.on('pageerror', lambda e: pg.guasti.append(str(e)))
    pg.goto(sito.url + 'index.html'); pg.wait_for_selector('.tabbar')
    if worker:
        pg.evaluate("async () => { await navigator.serviceWorker.register('sw.js'); await navigator.serviceWorker.ready; }")
        pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function('() => !!navigator.serviceWorker.controller')
    return pg
def avvisata(pg, m):
    """Il tocco su Biblioteca non esegue niente dell'altra versione: frase e pulsante, che porta alla versione nuova."""
    pg.locator(BIB).click(); pg.locator('#avvisi .avviso', has_text=FRASE).wait_for()
    ok(pg.evaluate('BUILD') == 'aaaaa111' and not pg.guasti, m + ': la pagina resta, con la frase e nessun errore (%s)' % pg.guasti[:2])
    ok(pg.evaluate("() => typeof BibliotecaUI") == 'undefined', m + ': la schermata dell’altra versione non parte')
def ricarica(pg, m):
    pg.locator('#avvisi .avviso-azione', has_text='Ricarica').click(); pg.wait_for_function("() => typeof BUILD !== 'undefined' && BUILD === 'bbbbb222' && document.querySelector('.tabbar')")
    pg.locator(BIB).click(); pg.wait_for_function("() => typeof BibliotecaUI !== 'undefined'")
    ok(pg.evaluate(AVVISI) == [] and not pg.guasti, m + ': dopo «Ricarica» la Biblioteca si apre (%s)' % pg.guasti[:2])
TIMER = "() => { localStorage.setItem('imc-timer', JSON.stringify({ inizio: Date.now(), durata: 25, fase: 'studio' })); }"

with sync_playwright() as p:
    b = p.chromium.launch()
    def contesto():
        c = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome'); c.route('https://**/*', lambda r: r.abort()); return c

    for worker, nome in ((True, 'worker già nuovo'), (False, 'senza worker')):
        # app libera: si ricarica da sola e finisce sulla versione nuova
        s, c = Sito(A), contesto(); pg = pagina(c, s, worker); s.esce(B)
        if worker: pg.evaluate(PASSA)
        pg.locator(BIB).click(); pg.wait_for_function("() => typeof BUILD !== 'undefined' && BUILD === 'bbbbb222' && document.querySelector('.tabbar')")
        pg.locator(BIB).click(); pg.wait_for_function("() => typeof BibliotecaUI !== 'undefined'")
        ok(not pg.guasti, nome + ', app libera: si ricarica da sola e la Biblioteca si apre (%s)' % pg.guasti[:2]); c.close(); s.srv.shutdown()
        # timer in corso: niente ricarica, frase e pulsante
        s, c = Sito(A), contesto(); pg = pagina(c, s, worker); pg.evaluate(TIMER); s.esce(B)
        if worker: pg.evaluate(PASSA)
        avvisata(pg, nome + ', timer'); pg.evaluate("() => document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove())"); avvisata(pg, nome + ', secondo tocco'); ricarica(pg, nome); c.close(); s.srv.shutdown()

    # testo scritto e cursore già fuori dal campo: non si ricarica
    s, c = Sito(A), contesto(); pg = pagina(c, s, False); s.esce(B)
    pg.evaluate("() => { const t = document.createElement('textarea'); t.value = 'appunto a metà'; document.body.append(t); }")
    avvisata(pg, 'testo scritto'); ok(pg.evaluate("() => document.querySelector('body > textarea').value") == 'appunto a metà', 'testo scritto: è ancora lì'); c.close(); s.srv.shutdown()

    # chi chiede il modulo ha un suo avviso («Quiz non disponibile: serve la connessione…»): qui sarebbe falso, resta una frase sola
    s, c = Sito(A), contesto(); pg = pagina(c, s, True); pg.evaluate(TIMER); s.esce(B); pg.evaluate(PASSA)
    pg.evaluate("() => QuizApp.apri({ titolo: 'P' }, 'x', 'x', { id: 'x', k: 1, n: 1 }, () => [{ id: 'q', sk: 'x', t: 'mcq', q: 'Q?', o: ['a', 'b', 'c', 'd'] }], { prova: true, titolo: 'P' })")
    pg.locator('#avvisi .avviso-azione', has_text='Ricarica').wait_for(); ok(pg.evaluate(AVVISI) == [FRASE], 'quiz: una frase sola, quella vera (%s)' % pg.evaluate(AVVISI)); c.close(); s.srv.shutdown()

    # il sito dà sempre file di versioni diverse (rilascio a metà): una ricarica sola, poi la frase
    s, c = Sito(A), contesto(); pg = pagina(c, s, False); s.esce(B); scrivi(os.path.join(s.d, 'app.js'), leggi(os.path.join(A, 'app.js')))
    pg.evaluate("() => { window.prima = 1; }"); pg.locator(BIB).click(); pg.wait_for_function("() => !window.prima && document.querySelector('.tabbar')")
    avvisata(pg, 'mai a ciclo: dopo una ricarica inutile'); c.close(); s.srv.shutdown()

    # D: a ogni caricamento app e moduli si scambiano di versione. Il limite è sulle ricariche da sole (una ogni 10 minuti), non sulla versione vista
    for prima in (0, 1):
        s, c = Sito(A), contesto(); giri = [prima]
        def scambia(r):
            f = r.request.url.split('?')[0].rsplit('/', 1)[1]
            if f == 'app.js' and r.request.resource_type == 'script': giri.append(1 - giri[-1])
            d = (A, B)[giri[-1] if f == 'app.js' else 1 - giri[-1]]
            r.fulfill(path=os.path.join(d, f), content_type='text/javascript')
        c.route(re.compile(r'/[\w-]+\.js(\?|$)'), scambia); pg = c.new_page();
        pg.goto(s.url + 'index.html'); pg.wait_for_selector('.tabbar'); pg.locator(BIB).click()
        pg.locator('#avvisi .avviso', has_text=FRASE).wait_for(); n = len(giri) - 1   # caricamenti di app.js
        pg.locator(BIB).click(); pg.locator(BIB).click(); pg.locator('#avvisi .avviso', has_text=FRASE).wait_for()
        ok(len(giri) - 1 == n == 2, 'versioni che si scambiano a ogni carico (inizio %s): una ricarica sola, poi la frase (%d)' % ('AB'[prima], len(giri) - 2))
        if not prima:   # passati 10 minuti può riprovare. Si sposta indietro il segno, non l'orologio: dopo la ricarica l'orologio tornerebbe indietro di 601 s e l'app si ricaricherebbe due volte
            pg.evaluate("() => { window.vecchia = 1; sessionStorage['imc-ricaricata'] = Date.now() - 601000; document.querySelectorAll('.avviso').forEach(x => x.remove()); }"); pg.locator(BIB).click(); pg.wait_for_function("() => !window.vecchia && document.querySelector('.tabbar')")
            pg.locator('#avvisi .avviso', has_text=FRASE).wait_for()   # la frase esce quando la seconda ricarica è negata: da qui il conto è definitivo
            ok(len(giri) - 1 == n + 1, 'dopo 10 minuti una ricarica da sola è di nuovo ammessa, e una sola (%d)' % (len(giri) - 1 - n))
        c.close(); s.srv.shutdown()

    # D: memoria della scheda vietata → niente ricarica da sola (non si potrebbe contarla), ma la frase esce
    s, c = Sito(A), contesto(); pg = pagina(c, s, False); s.esce(B)
    pg.evaluate("() => Object.defineProperty(window, 'sessionStorage', { get() { throw new DOMException('vietato', 'SecurityError'); } })"); avvisata(pg, 'sessionStorage vietato'); c.close(); s.srv.shutdown()

    # D: due schede, «Aggiorna» in una mentre l'altra lavora: quella resta, lo dice, e il lavoro finisce
    s, c = Sito(A), contesto(); una = pagina(c, s, True); due = pagina(c, s, True)
    for x in (una, due): x.evaluate("async () => { const reg = await navigator.serviceWorker.getRegistration(); Aggiornamento.collega(reg, navigator.serviceWorker); }")
    due.evaluate("() => { Schermo.durante(new Promise(k => { window.fine = k; })).then(() => { window.finito = 1; }); }"); s.esce(B); una.evaluate(PASSA.replace('await new Promise(k => { const f', 'new Promise(k => { const f'))
    una.wait_for_function("() => typeof BUILD !== 'undefined' && BUILD === 'bbbbb222'"); LAVORO = 'ricaricala appena finisce il lavoro in corso.'
    due.locator('#avvisi .avviso', has_text=LAVORO).wait_for(); due.evaluate('() => fine()'); due.wait_for_function('() => window.finito && !Schermo.occupato()')
    ok(due.evaluate('BUILD') == 'aaaaa111', 'due schede: «Aggiorna» in una non interrompe il lavoro dell’altra')
    due.locator(BIB).click(); due.wait_for_function("() => typeof BUILD !== 'undefined' && BUILD === 'bbbbb222' && document.querySelector('.tabbar')"); ok(not due.guasti, 'due schede: finito il lavoro, al primo tocco passa alla versione nuova'); c.close(); s.srv.shutdown()

    # D: un lavoro che non finisce mai: dopo 2 minuti «Ricarica comunque», con conferma
    s, c = Sito(A), contesto(); pg = pagina(c, s, False); s.esce(B); pg.evaluate("() => { Schermo.tieni('bloccato'); }")
    pg.locator(BIB).click(); pg.locator('#avvisi .avviso', has_text=LAVORO).wait_for(); pg.locator(BIB).click()
    ok(pg.locator('#avvisi .avviso-azione').count() == 0, 'lavoro bloccato: nei primi 2 minuti nessun pulsante')
    pg.evaluate("() => { const v = Date.now; Date.now = () => v() + 121000; }"); pg.locator(BIB).click(); pg.locator('#avvisi .avviso-azione', has_text='Ricarica comunque').click()
    d = pg.locator('dialog[open]'); d.wait_for(); testo = d.inner_text(); d.get_by_role('button', name='Annulla').click(); d.wait_for(state='detached')
    ok('si interrompe' in testo and pg.evaluate('BUILD') == 'aaaaa111', 'lavoro bloccato: la conferma dice che il lavoro si interrompe; «Annulla» non ricarica')
    pg.locator(BIB).click(); pg.locator('#avvisi .avviso-azione', has_text='Ricarica comunque').click(); d.get_by_role('button', name='Ricarica comunque').click()
    pg.wait_for_function("() => typeof BUILD !== 'undefined' && BUILD === 'bbbbb222' && document.querySelector('.tabbar')"); ok(not pg.guasti, 'lavoro bloccato: confermando si passa alla versione nuova'); c.close(); s.srv.shutdown()

    # due finestre: quella col timer resta com'è, l'altra si ricarica
    s, c = Sito(A), contesto(); una = pagina(c, s, True); due = pagina(c, s, True); s.esce(B); una.evaluate(PASSA)
    due.locator(BIB).click(); due.wait_for_function("() => typeof BUILD !== 'undefined' && BUILD === 'bbbbb222' && document.querySelector('.tabbar')")
    una.evaluate(TIMER); avvisata(una, 'due finestre'); c.close(); s.srv.shutdown()

    # app uscite prima della correzione: chiedono solo ?v=, senza build
    s, c = Sito(B), contesto(); pg = pagina(c, s, True)
    r = pg.evaluate("async () => (await (await fetch('biblioteca.js?v=' + VERSIONE)).text())")
    ok('PezzoNuovo' not in r and r.startswith('avviso("' + FRASE), 'app di prima (solo ?v=): il worker non dà il modulo, dà l’avviso con «Ricarica» (%s)' % r[:60])
    pg.evaluate("() => new Promise(k => { const x = document.createElement('script'); x.src = 'biblioteca.js?v=' + VERSIONE; x.onload = k; document.head.append(x); })")
    ok(pg.evaluate(AVVISI) == [FRASE] and pg.locator('#avvisi .avviso-azione', has_text='Ricarica').count() == 1, 'app di prima: la frase si vede col suo pulsante')
    # pagina più nuova del worker (la cache del worker era vuota): il file viene dalla rete, non si resta bloccati
    r = pg.evaluate("async () => (await (await fetch('suoni.js?v=' + VERSIONE + '&b=ccccc333')).text())")
    ok(r == leggi(os.path.join(s.d, 'suoni.js')), 'pagina più nuova del worker: il modulo arriva dalla rete')
    # senza rete: stessa build dalla cache, pagina più vecchia avvisata lo stesso
    c.set_offline(True)
    r = pg.evaluate("async () => [(await (await fetch('suoni.js?v=' + VERSIONE + '&b=' + BUILD)).text()).length > 200, await (await fetch('suoni.js?v=' + VERSIONE + '&b=aaaaa111')).text()]")
    ok(r == [True, 'IB="b222"'], 'senza rete: modulo della stessa build dalla cache, firma del worker a una pagina più vecchia (%s)' % r); c.close(); s.srv.shutdown()

    # lavoro in corso (PDF che entrano in Biblioteca, copia su Drive…): mai da sola e senza pulsante; finito il lavoro, il pulsante torna
    s, c = Sito(A), contesto(); pg = pagina(c, s, True); s.esce(B); pg.evaluate(PASSA)
    pg.evaluate("() => { Schermo.durante(new Promise((k, no) => { window.fine = no; })).catch(() => 0); Schermo.durante(Promise.resolve()); }")
    pg.locator(BIB).click(); pg.locator('#avvisi .avviso', has_text='ricaricala appena finisce il lavoro in corso.').wait_for()
    ok(pg.evaluate('BUILD') == 'aaaaa111' and pg.locator('#avvisi .avviso-azione').count() == 0, 'lavoro in corso: la pagina resta, nessun pulsante che lo interrompa')
    pg.evaluate("() => { fine(new Error('x')); }"); pg.wait_for_function('() => !Schermo.occupato()')   # anche un lavoro fallito libera
    pg.evaluate(TIMER); avvisata(pg, 'lavoro finito'); c.close(); s.srv.shutdown()
    # quello vero: un PDF aggiunto dal dispositivo tiene il segno fino alla fine
    s, c = Sito(A), contesto(); pg = pagina(c, s, False); pg.locator(BIB).click(); pg.wait_for_function("() => typeof BibliotecaUI !== 'undefined'")
    r = pg.evaluate("""async () => { const p = BibliotecaUI.daDispositivo([new File(['non un pdf'], 'a.pdf')], 'X', '').catch(() => 0), durante = Schermo.occupato() && !Aggiornamento.libero(); await p; return [durante, Schermo.occupato()]; }""")
    ok(r == [True, False], 'aggiunta di un PDF: «lavoro in corso» dall’inizio alla fine (%s)' % r); c.close(); s.srv.shutdown()

    # «Prepara tutti per Claude» interrotta (N36): la pillola non trattiene l'aggiornamento e la coda sopravvive alla ricarica vera; con la coda al lavoro l'app non si ricarica
    CODA = {'resta': ['l3', 'l4', 'l5'], 'tot': 5, 'err': [['l1', 'Lezione 1', 'PDF protetto da password']], 'ferma': 'La rete si è interrotta.'}
    s, c = Sito(A), contesto(); pg = pagina(c, s, True); pg.evaluate("async q => { for (const id of q.resta) await Stato.salva({ id, type: 'libro', updatedAt: 0, nome: id, materia: 'X', pdf: [{ nome: id + '.pdf', id: 'drv' + id }] }, true); await Stato.scritto(); localStorage.setItem('imc-prepara-claude', JSON.stringify(q)); }", CODA); pg.reload(); pg.locator('[data-prepara-pillola]').wait_for(timeout=9000); t = pg.locator('[data-prepara-pillola]').inner_text(); s.esce(B); pg.evaluate(PASSA)
    ok('3 rimasti' in t and pg.evaluate('() => Aggiornamento.libero()'), 'coda interrotta, pillola a schermo: l’app è libera (%s)' % t.strip())
    pg.locator(BIB).click(); pg.wait_for_function("() => typeof BUILD !== 'undefined' && BUILD === 'bbbbb222' && document.querySelector('.tabbar')"); pg.locator('[data-prepara-pillola]').wait_for(timeout=9000)
    ok(pg.evaluate("() => JSON.parse(localStorage.getItem('imc-prepara-claude'))") == CODA and '3 rimasti' in pg.locator('[data-prepara-pillola]').inner_text(), 'dopo la ricarica da sola la coda è intera: rimasti, errori e motivo, con la pillola'); c.close(); s.srv.shutdown()
    # la coda vera: l2 finisce, l3 resta a metà (Drive non risponde). Dopo 2 minuti «Ricarica comunque»; poi «Riprendi» fa solo l3. I testi salvati si contano nel localStorage: passano la ricarica
    FINTA = """async muta => { await caricaChunk('prepara-tutti.js', () => typeof PreparaTutti !== 'undefined'); await caricaFontiDrive(); window.serveGoogle = () => false; Object.defineProperty(Drive, 'collegato', { get: () => true, configurable: true }); Drive.api = async () => ({ modifiedTime: '2026-12-01T10:00:00Z', size: '10' });
      FontiStudioDrive.leggibili = async ls => ({ n: ls.filter(l => localStorage['fatto-' + l.id]).length, di: ls.length, mancano: [] }); PdfCache.prendi = async id => muta && id === 'drv3' ? new Promise(() => 0) : new Uint8Array(10); TestoPdf.tutte = async () => ['Testo'];
      FontiStudioDrive.salvaTesto = async f => { const k = 'fatto-l' + f.id.slice(3); localStorage[k] = +(localStorage[k] || 0) + 1; }; }"""
    s, c = Sito(A), contesto(); pg = pagina(c, s, True); pg.evaluate(FINTA, True)
    pg.evaluate("async () => { for (const n of [2, 3]) await Stato.salva({ id: 'l' + n, type: 'libro', updatedAt: 0, nome: 'Lezione ' + n, materia: 'X', pdf: [{ nome: n + '.pdf', id: 'drv' + n }] }, true); await Stato.scritto(); PreparaTutti.avvia(['l2', 'l3']); }")
    pg.locator('[data-prepara-pillola].lavora', has_text='2 di 2').wait_for(timeout=9000); s.esce(B); pg.evaluate(PASSA); pg.locator(BIB).click()
    pg.locator('#avvisi .avviso', has_text='appena finisce il lavoro in corso').wait_for(); ok(pg.evaluate('BUILD') == 'aaaaa111' and not pg.evaluate('() => Aggiornamento.libero()') and pg.locator('#avvisi .avviso-azione').count() == 0, 'coda al lavoro: l’app non si ricarica da sola')
    pg.evaluate("() => { const v = Date.now; Date.now = () => v() + 121000; }"); pg.locator(BIB).click(); pg.locator('#avvisi .avviso-azione', has_text='Ricarica comunque').click(); pg.locator('dialog[open]').get_by_role('button', name='Ricarica comunque').click()
    pg.wait_for_function("() => typeof BUILD !== 'undefined' && BUILD === 'bbbbb222' && document.querySelector('.tabbar')"); pg.locator('[data-prepara-pillola]', has_text='1 rimasto').wait_for(timeout=9000); ok(not pg.guasti, 'coda al lavoro da oltre 2 minuti: «Ricarica comunque» passa alla versione nuova, con 1 rimasto')
    pg.evaluate(FINTA, False); pg.evaluate("() => { const q = PreparaTutti.riquadro([]); q.style.cssText = 'position:fixed;top:90px;left:0;right:0;z-index:9'; document.body.append(q); }"); pg.locator('[data-prepara-tutti] .btn', has_text='Riprendi (1)').click(); pg.wait_for_function("() => !localStorage.getItem('imc-prepara-claude')")
    r = pg.evaluate("() => [localStorage['fatto-l2'], localStorage['fatto-l3']]"); ok(r == ['1', '1'], '«Riprendi» dopo quella ricarica: ogni testo salvato una volta sola (%s)' % r); c.close(); s.srv.shutdown()

    # senza worker e senza rete: «Ricarica» non lascia una pagina bianca
    s, c = Sito(A), contesto(); pg = pagina(c, s, False); pg.evaluate(TIMER); s.esce(B); avvisata(pg, 'poi senza rete'); c.set_offline(True)
    pg.locator('#avvisi .avviso-azione', has_text='Ricarica').click(); pg.locator('#avvisi .avviso', has_text='Serve la connessione per ricaricare.').wait_for()
    ok(pg.evaluate("() => BUILD === 'aaaaa111' && !document.body.inert") and pg.locator('.tabbar').is_visible(), 'senza rete: «Ricarica» lo dice e l’app resta usabile')
    c.set_offline(False); avvisata(pg, 'tornata la rete'); ricarica(pg, 'tornata la rete'); c.close(); s.srv.shutdown()
    # col worker nuovo «Ricarica» funziona anche senza rete, con due schede aperte
    s, c = Sito(A), contesto(); una = pagina(c, s, True); due = pagina(c, s, True); [x.evaluate(TIMER) for x in (una, due)]; s.esce(B); una.evaluate(PASSA); c.set_offline(True)
    for x, n in ((una, 'prima'), (due, 'seconda')): avvisata(x, 'due schede senza rete, ' + n); ricarica(x, 'due schede senza rete, ' + n)
    c.close(); s.srv.shutdown()

    # artefatto: nessun worker, un modulo di un'altra pubblicazione non si usa
    s, c = Sito(versione('art', 'aaaaa111', artefatto=True)), contesto(); pg = pagina(c, s, False); pg.evaluate(TIMER)
    scrivi(os.path.join(s.d, 'biblioteca.js'), leggi(os.path.join(B, 'biblioteca.js'))); pg.evaluate("() => localStorage.removeItem('imc-timer')")
    pg.locator(BIB).click(); pg.locator('#avvisi .avviso', has_text='chiudila e riaprila per aprire questa parte.').wait_for()
    ok(not pg.guasti and pg.locator('#avvisi .avviso-azione').count() == 0 and pg.evaluate("() => typeof BibliotecaUI") == 'undefined', 'artefatto: dice di chiudere e riaprire, non si ricarica e non esegue la schermata'); c.close(); s.srv.shutdown()
    b.close()

ok("BUILD='%s'" % ID in leggi(os.path.join(dist, 'anteprima.html')).replace('"', "'").replace('BUILD = ', 'BUILD='), 'anteprima.html ha la stessa build dei moduli (se no li rifiuterebbe)')
# ogni modulo su richiesta porta la firma, app.js no
senza = [f for f in os.listdir(dist) if f.endswith('.js') and f not in ('app.js', 'sw.js') and not leggi(os.path.join(dist, f)).rstrip().endswith('IB="%s";' % ID[-4:])]
ok(senza == [], 'ogni modulo su richiesta ha la firma della build (senza: %s)' % senza)
shutil.rmtree(tmp, ignore_errors=True)
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
