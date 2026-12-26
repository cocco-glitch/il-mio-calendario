"""Pezzi del quiz che arrivano in ritardo (24/12/2026, trovato da D): rete lenta al primo «Modifica», «Calcolo» o «Note rapide».
- A l'editor di «Modifica» si apre solo se lo studente è ancora lì: non su un'altra domanda, non a quiz chiuso, non sopra un'altra finestra; se è rimasto, si apre una volta sola.
- B i pannelli dicono «Carico…» finché il pezzo non c'è, poi il testo sparisce; se non arriva resta solo «Non disponibile».
- C la Biblioteca non resta bianca: scheletro mentre arriva, messaggio e «Riprova» se non arriva.
- D il tocco che avvia un quiz o apre «I miei quiz» si vede subito: visore con «Preparo le domande…» o scheletro; chiuso prima, non si riapre.
Servizi simulati: il pezzo trattenuto da Playwright. 360 px, nessuna AI."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
D = [{'id': 'pl-%d' % i, 'sk': 'qc-pl', 't': 'fill', 'lv': 'Completamento', 'q': q, 'a': [a], 'show': a, 'e': 'Perché è così.'} for i, (q, a) in enumerate((('La divisione che dà due cellule uguali è la ……', 'mitosi'), ('The capital of France is ……', 'Paris')))]
ED = '.foglio:has-text("Modifica domanda")'
CARICO = "() => { const d = document.querySelector('.qz-pannello[open]'), c = getComputedStyle(d, '::after').content; return [/Carico/.test(c + d.textContent), /Non disponibile/.test(d.textContent)]; }"
with sync_playwright() as p:
    b = p.chromium.launch()
    def quiz(pezzo):
        for c in b.contexts: c.close()
        c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); pg = c.new_page(); pg.fermi = []; pg.rotto = False; pg.on('pageerror', lambda e: ok(False, 'errore di pagina %s' % e))
        pg.route('**/' + pezzo + '*', lambda r: r.abort() if pg.rotto else pg.fermi.append(r)); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.evaluate("d => Stato.salva({ id: 'qc-pl', type: 'qcreato', updatedAt: 0, titolo: 'Prova', materia: 'x', argomento: 'x', cosa: 'mix', fonti: [], creato: '2026-12-20', modelli: [], scartate: 0, domande: d }, true)", D)
        pg.evaluate("() => { CreaQuiz.tentativo(CreaQuiz.tutti().find(r => r.id === 'qc-pl'), undefined, 'neuro', () => {}); }"); pg.wait_for_selector('.qz-strumenti')
        pg.wait_for_function("() => [...document.styleSheets].some(s => /quiz-sessione[.]css/.test(s.href || ''))", timeout=15000); return pg   # «Carico…» è scritto in quiz-sessione.css, che arriva 20-40 ms dopo il quiz: letto prima non c'è
    def arriva(pg, globale):   # il pezzo trattenuto arriva: si aspetta che ci sia e due disegni
        for _ in range(200):   # 26/12: l'app può chiederlo un attimo dopo: lasciato andare prima, restava trattenuto per sempre
            if pg.fermi: break
            pg.wait_for_timeout(50)
        for r in pg.fermi: r.continue_()
        pg.fermi.clear(); pg.wait_for_function("() => typeof %s !== 'undefined'" % globale); pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    def modifica(pg):
        pg.click('[data-cert="3"]'); pg.fill('#qz-ans', 'mitosi'); pg.click('.qz-fill button[type=submit]'); pg.wait_for_selector('.qz-verdetto')
        with pg.expect_request('**/studio-verifica.js*'): pg.click('[data-az=modifica]')
    for nome, poi, quante in (('rimasto sulla domanda', None, 1), ('passato alla domanda dopo', lambda pg: pg.click('.qz-nav [data-az=avanti]'), 0),
                              ('quiz chiuso', lambda pg: (pg.evaluate("() => { document.querySelectorAll('.visore .visore-testa .btn-testo').forEach(x => x.click()); document.querySelector('.foglio [data-valore=si], .foglio .btn')?.click(); }"), pg.wait_for_selector('.qz-app', state='detached')), 0),
                              ('pannello aperto nel frattempo', lambda pg: pg.click('.qz-strumenti [aria-label="Calcolo"]'), 0)):
        pg = quiz('studio-verifica.js'); modifica(pg); poi and poi(pg); arriva(pg, 'EditorDomanda'); n = pg.locator(ED).count(); ok(n == quante, 'A pezzo in ritardo, %s: finestre dell’editor %d (attese %d)' % (nome, n, quante))
    for nome, pezzo, globale in (('Calcolo', 'quiz-calcolatrice.js', 'pannelloCalcolo'), ('Note rapide', 'quiz-perche.js', 'pannelloNota')):
        pg = quiz(pezzo); pg.click('.qz-strumenti [aria-label="%s"]' % nome); pg.wait_for_selector('.qz-pannello[open]'); prima = pg.evaluate(CARICO); arriva(pg, globale); dopo = pg.evaluate(CARICO)
        ok(prima == [True, False] and dopo == [False, False], 'B «%s»: Carico… mentre arriva, poi via (%s → %s)' % (nome, prima, dopo))
        pg = quiz(pezzo); pg.click('.qz-strumenti [aria-label="%s"]' % nome); pg.wait_for_selector('.qz-pannello[open]'); pg.rotto = True; [r.abort() for r in pg.fermi]
        pg.wait_for_function("() => /Non disponibile/.test(document.querySelector('.qz-pannello[open]').textContent)", timeout=15000); x = pg.evaluate(CARICO); ok(x == [False, True], 'B «%s» senza rete: solo «Non disponibile» (%s)' % (nome, x))
    # il percorso visto da D: domanda annullata, poi «Domande»
    pg = quiz('quiz-configura.js'); pg.click('[data-az=fonti]'); pg.click('[data-az=fontisi]'); pg.click('.qz-strumenti button:has-text("Domande")'); pg.wait_for_selector('.qz-pannello[open]'); prima = pg.evaluate(CARICO)
    if len(sys.argv) > 1: pg.screenshot(path=sys.argv[1])
    BUSY = "() => document.querySelector('.qz-pannello[open]').getAttribute('aria-busy')"; busy = [pg.evaluate(BUSY)]; arriva(pg, 'pannelloDomande'); dopo = pg.evaluate(CARICO); busy.append(pg.evaluate(BUSY)); ok(busy == ['true', None] and prima == [True, False] and dopo == [False, False], 'B «Domande» dopo una domanda annullata: Carico… mentre arriva, poi via (%s → %s)' % (prima, dopo))
    def quando(pg, cond):   # testo della pagina nel momento in cui la condizione è vera: in due passi un ridisegno in mezzo (all'avvio: messaggio, scheletro per pochi ms, messaggio) dava ''. Al più 15 s, poi il testo com'è
        try: return pg.wait_for_function("() => { const t = document.querySelector('main').innerText; return (%s) && t; }" % cond, timeout=15000).json_value()
        except Exception: return pg.locator('main').inner_text()
    for rete in (True, False):
        for c in b.contexts: c.close()
        c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); pg = c.new_page(); pg.fermi = []; pg.on('pageerror', lambda e: ok(False, 'errore di pagina %s' % e))
        pg.route('**/biblioteca.js*', lambda r: pg.fermi.append(r) if rete else r.continue_() if pg.evaluate('!!window.rete') else r.abort()); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate("vai('biblioteca')")
        if rete:
            pg.wait_for_function("() => /biblioteca/.test(location.hash + document.querySelector('.tabbar [aria-current]')?.textContent.toLowerCase())"); n = pg.locator('main .scheletro').count(); arriva(pg, 'Biblioteca'); pg.wait_for_function("() => typeof BibliotecaPagina !== 'undefined'"); pg.wait_for_function("() => !document.querySelector('main .scheletro') && document.querySelector('main').innerText.trim()"); ok(n > 0, 'C Biblioteca: scheletro mentre il pezzo arriva, poi la pagina (%d)' % n)
        else:
            t = quando(pg, "/Non disponibile/.test(t)"); ok('Non disponibile' in t and 'Serve la connessione la prima volta' in t and '.js' not in t, 'C Biblioteca senza rete: messaggio chiaro (%r)' % t[:90])
            if len(sys.argv) > 1: pg.screenshot(path=sys.argv[1].replace('.png', '_bib.png'))
            # la rete torna nell'istante del tocco: tornata prima, l'app si riprende da sola al primo ridisegno e il tasto non c'è più
            pg.wait_for_function("() => { const x = [...document.querySelectorAll('main button')].find(x => x.textContent === 'Riprova'); if (x) { window.rete = 1; x.click(); } return !!x; }", timeout=15000); t = quando(pg, "typeof BibliotecaPagina !== 'undefined' && /Aggiungi/.test(t) && !/Riprova/.test(t) && !document.querySelector('main .scheletro')"); ok('Non disponibile' not in t and 'Aggiungi' in t, 'C «Riprova» con la rete tornata apre la Biblioteca (%r)' % t[:60])
    # D (6h.18): il tocco che avvia un quiz o apre «I miei quiz» si vede subito, e non apre due volte
    VIS = "() => [...document.querySelectorAll('dialog.visore[open]')].map(d => d.dataset.titolo + ' | ' + (d.querySelector('.scheletro') ? 'scheletro' : d.querySelector('.visore-corpo').innerText.trim().slice(0, 40)))"
    def studio(pezzo):
        for c in b.contexts: c.close()
        c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); pg = c.new_page(); pg.fermi = []; pg.rotto = False; pg.on('pageerror', lambda e: ok(False, 'errore di pagina %s' % e)); pg.set_default_timeout(9000)
        pg.route('**/' + pezzo + '*', lambda r: r.abort() if pg.rotto else pg.fermi.append(r)); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.evaluate("async d => { await Stato.salva({ id: 'qc-pl', type: 'qcreato', updatedAt: 0, titolo: 'Prova', materia: 'x', argomento: 'x', cosa: 'mix', fonti: [], creato: '2026-12-20', modelli: [], scartate: 0, domande: d }, true); await ArchivioQuiz.migra(); }", D); return pg
    def elenco(pg): pg.locator('.tabbar button', has_text='Studio').click(); pg.click('button[aria-label="Altro in Studio"]'); pg.get_by_role('menuitem', name='I miei quiz').click()
    def compare(pg): pg.wait_for_selector('.visore[open] .scheletro')
    def disegni(pg): pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    pg = studio('crea.js'); elenco(pg); compare(pg); x = pg.evaluate(VIS); ok(x == ['✨ Quiz creati in app | scheletro'], 'D «I miei quiz»: dopo 150 ms si apre con lo scheletro (%s)' % x)
    arriva(pg, 'Crea'); pg.wait_for_selector('.qc-riga'); x = pg.evaluate(VIS); ok(len(x) == 1 and 'scheletro' not in x[0], 'D poi un elenco solo (%s)' % x)
    pg = studio('crea.js'); elenco(pg); compare(pg); pg.locator('.visore[open] .visore-testa .btn-testo').click()
    arriva(pg, 'Crea'); disegni(pg); x = pg.evaluate(VIS); ok(x == [], 'D «I miei quiz» chiuso prima che arrivi: non si riapre (%s)' % x)
    pg = studio('quiz-sessione.js'); elenco(pg); pg.click('.qc-riga .voce-lista'); disegni(pg); x = pg.evaluate(VIS); ok(x == ['Prova | Preparo le domande…'], 'D quiz: si apre subito con «Preparo le domande…» (%s)' % x)
    pg.mouse.click(180, 400); pg.mouse.click(180, 400); arriva(pg, 'SessioneQuiz'); pg.wait_for_selector('.qz-domanda'); x = pg.evaluate(VIS); ok(len(x) == 1 and pg.locator('.qz-app').count() == 1, 'D altri tocchi intanto: un quiz solo (%s)' % x)
    pg = studio('quiz-sessione.js'); elenco(pg); pg.click('.qc-riga .voce-lista'); disegni(pg); pg.locator('.visore[open]:has-text("Preparo") .visore-testa .btn-testo').click()
    arriva(pg, 'SessioneQuiz'); disegni(pg); n = pg.evaluate("Stato.tutti('quizsessione').length"); x = pg.evaluate(VIS); ok(len(x) == 1 and x[0].startswith('✨') and not pg.locator('.qz-app').count() and n == 0, 'D quiz chiuso prima che arrivi: non parte (%s, sessioni %d)' % (x, n))
    pg = studio('quiz-sessione.js'); elenco(pg); pg.wait_for_selector('.qc-riga'); pg.rotto = True; [r.abort() for r in pg.fermi]; pg.click('.qc-riga .voce-lista'); pg.wait_for_selector('.avviso:has-text("Quiz non disponibile")'); x = pg.evaluate(VIS); ok(not any('Preparo' in y for y in x), 'D quiz senza rete: avviso, e il visore non resta aperto (%s)' % x)
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
