"""Usabilità del quiz (A168–A173): tasti rapidi, Salvato visibile, vibrazione disattivabile, animazioni ridotte,
testo ingrandibile, statistiche nascondibili. Solo presentazione: punteggio, padronanza e banca invariati. Nessuna AI."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.ThreadingHTTPServer.request_queue_size = 128
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', service_workers='block', bypass_csp=True)
    # ⭐ menu «Strumenti» (03/12): il pannello degli strumenti secondari parte aperto, come dopo averlo aperto una volta
    ctx.add_init_script("localStorage.setItem('imc-quiz-strumenti','1')")
    pg = ctx.new_page()
    pg.add_init_script('window._vibra=[]; navigator.vibrate = (x) => { window._vibra.push(x); return true; };')
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    ai = []
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'router.requesty.ai', 'api.cohere.com', 'api.xkiro.com']:
        pg.route('https://' + host + '/**', lambda route: (ai.append(route.request.url), route.abort()))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("!!trovaScheda('C-3.1.1-1')")
    apri = '''async () => { const t = trovaScheda('C-3.1.1-1');
      await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>[
        {id:'us-1',sk:t.s.id,t:'mcq',lv:'Sbarramento',q:'Prima domanda?',o:['A1','B1','C1','D1'],e:'Uno.'},
        {id:'us-2',sk:t.s.id,t:'mcq',lv:'Sbarramento',q:'Seconda domanda?',o:['A2','B2','C2','D2'],e:'Due.'},
        {id:'us-3',sk:t.s.id,t:'mcq',lv:'Sbarramento',q:'Terza domanda?',o:['A3','B3','C3','D3'],e:'Tre.'}
      ],{occh:'Allenamento',titolo:'Usabilità',modo:'neuro',verifica:true}); }'''
    pg.evaluate(apri); pg.wait_for_selector('.qz-domanda')
    # A168: tasti rapidi — 1–3 certezza, a–e risposta, Invio/freccia avanti, freccia indietro.
    pg.keyboard.press('2'); pg.keyboard.press('a'); pg.wait_for_selector('#qz-why')
    pg.evaluate('Stato.scritto()')
    P = pg.evaluate("(() => { const r = Stato.tutti('quizsessione')[0]; return r.stato.P.map(x => [x.picked, x.cert]); })()")
    ok(P[0][0] is not None and P[0][1] == 2, 'tasti 2 + a: certezza e risposta registrate (%s)' % P[0])
    ok(len(pg.evaluate("window._vibra")) == 1, 'A169: vibrazione leggera alla conferma (predefinita)')
    pg.keyboard.press('Enter'); pg.wait_for_function("document.querySelector('.qz-domanda')?.textContent.includes('Seconda')")
    pg.keyboard.press('ArrowLeft'); pg.wait_for_function("document.querySelector('.qz-domanda')?.textContent.includes('Prima')")
    pg.keyboard.press('ArrowRight'); pg.wait_for_function("document.querySelector('.qz-domanda')?.textContent.includes('Seconda')")
    ok(True, 'Invio e frecce navigano tra le domande')
    # A170: autosalvataggio visibile.
    pg.wait_for_function("[...document.querySelectorAll('.qz-strumenti [role=status]')].some(e => e.textContent === 'Salvato')")
    ok(True, 'A170: indicazione «Salvato» dopo la risposta')
    # Preferenze di lettura.
    prima = pg.evaluate("Stato.tutti('statq').map(r=>[r.id,r.n,r.ok]).sort()")
    fs0 = pg.locator('.qz-domanda').evaluate('e => parseFloat(getComputedStyle(e).fontSize)')
    pg.get_by_role('button', name='Lettura', exact=True).click()
    pg.get_by_label('Dimensione del testo del quiz').select_option('2')
    pg.get_by_label('Nascondi punteggio e tempo medio durante lo studio').check()
    pg.get_by_label('Riduci le animazioni').check()
    pg.get_by_label('Vibrazione leggera alla conferma della risposta').uncheck()
    pg.get_by_role('button', name='Chiudi pannello').click()
    fs2 = pg.locator('.qz-domanda').evaluate('e => parseFloat(getComputedStyle(e).fontSize)')
    ok(fs2 > fs0 * 1.25, 'A172: testo del quiz ingrandito (%.1f → %.1f px)' % (fs0, fs2))
    ok(not pg.locator('.qz-punteggio').is_visible() and not pg.locator('.qz-media').is_visible(), 'A173: punteggio e tempo medio nascosti')
    ok(pg.locator('.qz-stat').is_visible(), 'contatore della domanda sempre visibile')
    ok(pg.locator('.qz-opz-b').first.evaluate("e => getComputedStyle(e).transitionDuration") in ('0s', '0s, 0s'), 'A171: animazioni ridotte durante lo studio')
    pg.keyboard.press('3'); pg.keyboard.press('b'); pg.wait_for_selector('#qz-why')
    ok(len(pg.evaluate("window._vibra")) == 1, 'A169: vibrazione disattivata non viene emessa')
    over = pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1')
    ok(not over, 'nessuno scorrimento orizzontale a 360 px con testo molto grande')
    # Le preferenze sopravvivono al reload e non toccano punteggi/padronanza.
    pg.evaluate('Stato.scritto()')
    dopo = pg.evaluate("Stato.tutti('statq').map(r=>[r.id,r.n,r.ok]).sort()")
    ok(len(dopo) == len(prima) + 1, 'una sola statistica in più per la seconda risposta')
    pg.reload(); pg.wait_for_selector('.tabbar')
    pg.get_by_role('button', name='Riprendi quiz · Usabilità', exact=True).click(); pg.wait_for_selector('.qz-domanda')
    ok(pg.locator('.visore.qz-testo-2.qz-senza-stat.qz-calmo').count() == 1, 'preferenze conservate dopo il reload')
    pg.set_viewport_size({'width': 1280, 'height': 800})
    ok(not pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1'), 'nessun overflow a 1280 px')
    ok(pg.get_by_role('button', name='Lettura', exact=True).is_visible(), 'comando Lettura visibile su desktop')
    pg.get_by_role('button', name='Schermo pulito', exact=True).click()
    ok(pg.get_by_role('button', name='Lettura', exact=True).is_visible(), 'Lettura resta disponibile a schermo pulito')
    ok(not ai, 'nessuna richiesta AI')
    b.close()
srv.shutdown()
print('TUTTO OK quiz_usabilita: tasti, salvato, vibrazione, animazioni, testo, statistiche' if not err else 'FALLITO: ' + '; '.join(err))
