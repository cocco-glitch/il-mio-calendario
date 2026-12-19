"""D5 passo (a) (13/12, docs/architettura/d5-archivio-unico.md): le domande dei quiz creati in app diventano record 'qdom'.
Chromium a 360 px, nessuna AI, nessun Drive (dati solo sul dispositivo):
1) un quiz scritto dal codice di prima (solo liste nel record 'qcreato') → al riavvio la migrazione crea un record per domanda,
   con pianoId, uid dall'unità e bloomLevel, e il contenitore tiene ancora le liste (doppia scrittura);
2) Studio › Quiz creati in app › il quiz → «Elimina» di una domanda arrivata a 3 tentativi: si scrivono il contenitore e
   la sola lapide leggera di quella domanda, non le altre;
3) dopo un nuovo riavvio il quiz si apre con le domande giuste e Cerca › Domande lo trova; nessun overflow a 360 px."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
srv, _ = servi(root)
url = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def dom(i, **x):
    d = {'id': 'e%d' % i, 't': 'mcq', 'lv': '1', 'q': 'Quale organulo produce ATP nella cellula eucariote (variante %d)?' % i,
         'o': ['Il mitocondrio', 'Il ribosoma', 'Il lisosoma', 'Il nucleolo'], 'c': 0, 'spieg': 'Il mitocondrio svolge la respirazione cellulare.'}
    d.update(x); return d
VECCHIO = {'id': 'qc-e2e', 'type': 'qcreato', 'updatedAt': 0, 'titolo': 'Respirazione cellulare', 'materia': 'Biologia', 'argomento': 'mitocondrio',
           'cosa': 'quiz', 'minuti': 10, 'creato': '2026-12-12T09:00:00Z', 'fonti': [], 'scartate': 0, 'modelli': [],
           'pianoId': 'pk-ai-e2e', 'voceId': 'BIO~pk-ai-e2e~u-resp~L2',
           'domande': [dom(1, bloomLevel=3), dom(2), dom(3)],
           'daRivedere': [{'domanda': dom(4, q='Domanda sospesa dopo tre tentativi sul ciclo di Krebs?'), 'motivo': 'citazione assente', 'tentativi': 3}]}
QDOM = "(id) => Stato.tutti('qdom').filter(x => x.quiz === id)"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', bypass_csp=True)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    ai, chunk = [], []
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'router.requesty.ai', 'api.cohere.com', 'api.xkiro.com', 'openrouter.ai']:
        pg.route('https://' + host + '/**', lambda route: (ai.append(route.request.url), route.abort()))
    pg.on('request', lambda r: chunk.append(r.url) if 'archivio-quiz.js' in r.url else None)
    pg.goto(url); pg.wait_for_function("() => (typeof ArchivioQuiz !== 'undefined' && Stato.ver > 0)")
    # 1) il codice di prima scriveva il quiz intero, senza firma: lo metto così com'era e riavvio
    pg.evaluate("async (q) => { await Stato.salva(q); await Stato.scritto(); }", VECCHIO)
    ok(pg.evaluate("(" + QDOM + ")('qc-e2e').length") == 0, 'prima del riavvio: nessun record per domanda')
    pg.reload(); pg.wait_for_function("() => (typeof ArchivioQuiz !== 'undefined' && Stato.tutti('qdom').filter(x => x.quiz === 'qc-e2e').length === 4)", timeout=10000)
    l = pg.evaluate("(" + QDOM + ")('qc-e2e').sort((a, b) => a.id < b.id ? -1 : 1).map(x => [x.d.id, x.stato, x.pianoId, x.uid, x.bloomLevel === Neuro.bloom(x.d) && x.bloomLevel, !!x.bloomStimato])")
    # bloomLevel = quello scritto (e1: 3) o la stima di Neuro.bloom, segnata «stimato» (scelta dell'utente del 13/12)
    ok(l == [['e1', 'pronta', 'pk-ai-e2e', 'u-resp', 3, False], ['e2', 'pronta', 'pk-ai-e2e', 'u-resp', 1, True], ['e3', 'pronta', 'pk-ai-e2e', 'u-resp', 1, True],
             ['e4', 'da_rivedere', 'pk-ai-e2e', 'u-resp', 1, True]], 'migrazione al riavvio: 4 record con pianoId, uid e bloomLevel (%s)' % l)
    r = pg.evaluate("(() => { const r = Stato.prendi('qc-e2e'); return [r.domande.length, r.daRivedere.length, !!r.firmaQD]; })()")
    ok(r == [3, 1, True], 'doppia scrittura: il contenitore tiene le liste e la firma (%s)' % r)
    ok(len(chunk) == 1, 'chunk archivio-quiz.js scaricato una volta (%d)' % len(chunk))
    # 2) dall'interfaccia: Studio › Quiz creati in app › il quiz › «Elimina» della domanda sospesa
    pg.evaluate("CreaQuiz.elenco()"); pg.wait_for_selector('.qc-riga')
    riga = pg.locator('.qc-riga', has_text='Respirazione cellulare')
    ok('3 domande · 1 in coda' in riga.inner_text(), 'elenco: 3 domande e 1 in coda (%s)' % riga.inner_text().replace('\n', ' ')[:120])
    riga.locator('button.voce-lista').click(); pg.wait_for_selector('text=Dopo 3 tentativi')
    ok(not pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1'), 'quiz aperto senza overflow a 360 px')
    pg.screenshot(path='test/archivio-unico-360.png')
    scritti = pg.evaluate("""() => { window.__scritti = []; const o = DB.salva.bind(DB); DB.salva = l => { window.__scritti.push(...l.map(r => r.id + (r.deleted ? ' †' + (r.d ? ' con domanda' : '') : ''))); return o(l); }; return true; }""")
    pg.locator('button.chip', has_text='Elimina').click()
    pg.wait_for_function("() => (Stato.prendi('qc-e2e').daRivedere.length === 0)")
    pg.evaluate("Stato.scritto()")   # evaluate attende la promessa: scritture IndexedDB confermate
    s = sorted(set(pg.evaluate("window.__scritti")))
    ok(s == ['qc-e2e', 'qd-qc-e2e~e4 †'], 'Elimina: scritti solo il contenitore e la lapide leggera della domanda (%s)' % s)
    # 3) riavvio: il quiz si riapre con le sue 3 domande, nessuna sospesa; Cerca lo trova
    pg.reload(); pg.wait_for_function("() => (typeof ArchivioQuiz !== 'undefined' && Stato.ver > 0)")
    q = pg.evaluate("(() => { const q = ArchivioQuiz.quiz('qc-e2e'); return [q.domande.map(d => d.id), q.daRivedere.length]; })()")
    ok(q == [['e1', 'e2', 'e3'], 0], 'dopo il riavvio: 3 domande nell\'ordine, nessuna in coda (%s)' % q)
    ok(pg.evaluate("(" + QDOM + ")('qc-e2e').length") == 3 and pg.evaluate("Stato.rec.get('qd-qc-e2e~e4').deleted"), 'la domanda eliminata non rinasce')
    pg.evaluate("UI.q = ''; vai('cerca')"); pg.wait_for_selector('input.rapido')
    pg.fill('input.rapido', 'organulo produce ATP')
    TESTO = '() => [...document.querySelectorAll("[data-cerca-domande]")].flatMap(e => [...e.querySelectorAll("h2, .voce-titolo, .voce-sotto")].map(x => x.textContent.trim())).join("\\n")'
    attesa(lambda: pg.wait_for_function('() => (' + TESTO + ')().includes("variante 2")', timeout=8000))
    t = pg.evaluate(TESTO)
    ok('variante 2' in t and 'Respirazione cellulare' in t, 'Cerca › Domande trova le domande del quiz migrato (%s)' % t.replace('\n', ' | ')[:200])
    ok(not pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1'), 'Cerca senza overflow a 360 px')
    ok(not ai, 'nessuna richiesta AI')
    b.close()
srv.shutdown()
print('TUTTO OK archivio_unico: migrazione, elimina per record, riavvio, Cerca' if not err else 'FALLITO: ' + '; '.join(err))
raise SystemExit(1 if err else 0)
