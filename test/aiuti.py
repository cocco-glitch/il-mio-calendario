# Redesign blocco 5 (27/11/2026): aiuti contestuali. Al primo uso un fumetto ancorato al pulsante (uno per visita della schermata),
# «?» nella testata di Oggi e Studio per rivederli, visti salvati nelle impostazioni dell'account (sincronizzate). Chunk aiuti.js
# fuori da app.js. Nei test automatici i fumetti non si aprono da soli (qui si accendono con window.__aiutiAuto). 0 chiamate esterne.
import os, re, json, http.server, threading, functools
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa, MASCOTTE_SPENTA
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# 25/12 (6h.22): il fumetto si aspetta e si legge in un passo solo. In due passi un ridisegno in mezzo lo toglie (poi torna) e il test cadeva a caso
UNICO = "() => { const x = [...document.querySelectorAll('.aiuto')]; return x.length && [x.length, x[0].dataset.aiuto, x[0].getAttribute('role'), x[0].getAttribute('aria-modal')]; }"
ANCORATO = """() => { const f = document.querySelector('.aiuto'), b = document.querySelector('.adesso .btn.studia-ora'); if (!f || !b || f.getAnimations().length) return false; const a = f.getBoundingClientRect(), c = b.getBoundingClientRect();
  return (Math.abs(a.top - 12 - c.bottom) < 3 || Math.abs(a.bottom + 12 - c.top) < 3) && { x: a.x, width: a.width }; }"""
def unico(pg): return pg.wait_for_function(UNICO, timeout=5000).json_value()
def chiuso(pg, fai):
    """`fai(id)` sul fumetto aperto lo segna visto? Al più 3 volte: se un ridisegno lo toglie prima del gesto, il fumetto torna non segnato. Un gesto che non chiude fallisce sempre."""
    for _ in range(3):
        i = unico(pg)[1]; fai(i)
        if i in pg.evaluate("imp().aiutiVisti || []"): return i
    return ''

with sync_playwright() as p:
    br = p.chromium.launch()
    # 1) senza __aiutiAuto (come negli altri E2E): nessun fumetto da solo, il «?» c'è
    pg = br.new_context(viewport={'width': 375, 'height': 760}, bypass_csp=True).new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_timeout(900)
    ok(pg.locator('.aiuto').count() == 0 and pg.evaluate("typeof Aiuti") == 'undefined', 'test automatici: chunk non scaricato da solo, nessun fumetto (non tocca gli altri E2E)')
    pg.locator('.aiuti-btn').click(); pg.wait_for_selector('.aiuto')
    ok(pg.evaluate("typeof Aiuti") == 'object', '«?» carica il chunk e mostra gli aiuti anche nei test'); pg.keyboard.press('Escape')
    ok(pg.locator('.testata .aiuti-btn').count() == 1, '«?» nella testata di Oggi')
    app_js, chunk = (open(os.path.join(RADICE, f), encoding='utf-8').read() for f in ('app.js', 'aiuti.js'))
    ok('const Aiuti' not in app_js and 'const Aiuti' in chunk and 'aiuti.js' in json.loads(re.search(r"const FILE = (\[.*?\]);", open(os.path.join(RADICE, 'sw.js'), encoding='utf-8').read()).group(1)), 'il modulo sta nel chunk aiuti.js (in cache offline), non in app.js')
    pg.close()

    # 1b) 22/12: un ridisegno (secondo disegno dell'avvio, sync) toglie il fumetto ancora aperto: deve tornare, non perdersi. In CI, col secondo
    # disegno dopo i 400 ms, il primo aiuto spariva e non tornava più («aiuti» rosso a caso). Chiuso dall'utente, invece, non torna
    ctx = br.new_context(viewport={'width': 375, 'height': 760}, bypass_csp=True); ctx.add_init_script("window.__aiutiAuto = true")
    pg = ctx.new_page(); pg.clock.install(time='2026-11-14T09:00:00+01:00'); pg.goto(URL); pg.wait_for_function("() => typeof Studio !== 'undefined' && Studio.pkPiani().length > 0")
    pg.wait_for_function("() => { const f = document.querySelector('.aiuto'); if (!f) return false; f.dataset.primo = '1'; disegna(); return true; }", timeout=5000)   # 25/12: attesa e segno in un passo solo
    try: pg.wait_for_selector('.aiuto[data-aiuto="adesso"]:not([data-primo])', timeout=3000); torna = True
    except Exception as e: torna = False; print('      ', str(e)[:80])
    ok(torna, 'Oggi ridisegnato col fumetto aperto: il fumetto torna')
    if torna:
        pg.wait_for_function("() => { const f = document.querySelector('.aiuto'); if (!f) return false; document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', cancelable: true })); return !f.isConnected; }")   # il tasto vero è provato sotto («Esc chiude»)
        pg.evaluate("() => { window.__dopo = 0; const d = Aiuti.dopo; Aiuti.dopo = (...x) => { d(...x); window.__dopo++; }; disegna(); }")
        pg.wait_for_function("() => window.__dopo > 0"); ok(pg.locator('.aiuto').count() == 0, 'chiuso dall’utente: un ridisegno non ne apre un altro nella stessa visita')
    ctx.close()

    # 1c) 25/12 (N72): visti gli altri di Oggi, tocca a «claude-legge», sul campo rapido. I test che aprono altro da Oggi lo danno per già visto: qui si controlla che esca davvero
    ctx = br.new_context(viewport={'width': 375, 'height': 760}, bypass_csp=True); ctx.add_init_script("window.__aiutiAuto = true"); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); pg.goto(URL); pg.wait_for_selector('input.rapido')
    pg.evaluate("() => conAiuti(async () => { const i = imp(); i.aiutiVisti = Aiuti.ELENCO.map(a => a.id).filter(x => x !== 'claude-legge'); await Stato.salva(i, true); document.querySelectorAll('.aiuto').forEach(x => x.remove()); vai('cal'); vai('oggi'); })")
    ok(attesa(lambda: pg.wait_for_selector('.aiuto[data-aiuto="claude-legge"]', timeout=5000)) and 'Scrivi un promemoria' in pg.inner_text('.aiuto'), 'Oggi, visti gli altri: esce il suggerimento del campo rapido')
    ok(chiuso(pg, lambda i: pg.locator('.aiuto button', has_text='Ho capito').click()) == 'claude-legge' and pg.locator('.aiuto').count() == 0, 'e «Ho capito» lo chiude e lo segna'); ctx.close()

    ctx = br.new_context(viewport={'width': 375, 'height': 760}, bypass_csp=True); ctx.add_init_script("window.__aiutiAuto = true")
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    # U-153: orologio fisso a piano aperto e con posto per i ritardi (prima girava sulla data reale: dopo la chiusura del piano, 03/12, niente «Ripianifica»)
    pg.clock.install(time='2026-11-14T09:00:00+01:00')
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (Studio.pkPiani().length > 0)")
    # 2) primo uso su Oggi: un fumetto, ancorato, chiudibile con Esc
    ok(unico(pg) == [1, 'adesso', 'dialog', 'false'], 'Oggi: un solo fumetto, «Adesso», dialogo non modale')
    ok(attesa(lambda: pg.wait_for_function(ANCORATO, timeout=5000)), 'ancorato al pulsante (12 px sopra o sotto), a entrata finita')
    # intervento 3 (06/12): se il contenuto sopra si sposta dopo la comparsa (caricamento asincrono), il fumetto segue il pulsante
    SPINTO = "() => { if (!document.querySelector('.spinta-prova')) { const d = document.createElement('div'); d.className = 'spinta-prova'; d.style.height = '100px'; const ad = document.querySelector('.adesso'); ad.parentNode.insertBefore(d, ad); return false; } return (%s)(); }" % ANCORATO   # un ridisegno toglie la spinta: si rimette
    ok(attesa(lambda: pg.wait_for_function(SPINTO, timeout=5000)), 'contenuto spostato di 100 px: il fumetto resta ancorato')
    ab = pg.wait_for_function(ANCORATO).json_value()
    pg.evaluate("document.querySelector('.spinta-prova')?.remove()"); pg.wait_for_timeout(100)
    ok(ab['x'] >= 8 and ab['x'] + ab['width'] <= 367, 'dentro lo schermo a 375 px')
    ver = pg.evaluate("imp().updatedAt")
    chiuso(pg, lambda i: pg.keyboard.press('Escape'))
    ok(pg.locator('.aiuto').count() == 0 and pg.evaluate("imp().aiutiVisti") == ['adesso'] and pg.evaluate("imp().updatedAt") > ver, 'Esc chiude; «adesso» segnato nelle impostazioni dell\'account (updatedAt: va su Drive)')
    pg.wait_for_timeout(900)
    ok(pg.locator('.aiuto').count() == 0, 'mai più di uno per visita della schermata')
    # 3) Studio: il primo non visto della schermata
    pg.evaluate("UI.studioVista = 'schede'; vai('studio')"); quanti, primo = unico(pg)[:2]
    # 19/12 (Studio a 3 viste): «schede» apre Progressi; la riga di Ripianifica è più in basso, fuori schermo, quindi il primo è «step»
    ok(primo in ('ripianifica', 'step') and quanti == 1, 'Studio: un fumetto (%s)' % primo)
    pg.locator('.aiuto .btn').click()
    ok(primo in pg.evaluate("imp().aiutiVisti") and pg.locator('.aiuto').count() == 0, '«Ho capito» chiude e segna')
    # 4) usare il pulsante vale come «ho capito»
    pg.evaluate("vai('oggi')"); pg.wait_for_timeout(100); pg.evaluate("vai('studio')")
    SEL = {'step': '.studio-altro', 'ripianifica': '.ripianifica', 'crea': '.crea-btn', 'studiotre': '[aria-label="Sezioni di Studio"]'}
    sec = chiuso(pg, lambda i: pg.locator(SEL[i]).first.dispatch_event('pointerdown'))
    ok(sec and pg.locator('.aiuto').count() == 0, 'toccare il pulsante indicato chiude il fumetto (%s)' % sec)
    # 5) «?»: tutti gli aiuti della schermata, anche visti, con «Avanti»; «Crea» (nella fila che scorre) viene mostrato
    pg.evaluate("vai('oggi')"); pg.wait_for_timeout(100); pg.evaluate("vai('studio')"); pg.wait_for_timeout(600)
    if pg.locator('.aiuto').count(): pg.keyboard.press('Escape')
    pg.locator('.aiuti-btn').click()
    vist = []
    for _ in range(9):   # 25/12: nome e pulsante letti insieme, quando il fumetto è quello dopo (un ridisegno in mezzo lo riapre)
        x = pg.wait_for_function("u => { const f = document.querySelector('.aiuto'); return f && f.dataset.aiuto !== u && [f.dataset.aiuto, f.querySelector('.btn').textContent]; }", arg=vist[-1] if vist else '').json_value()
        vist.append(x[0]); pg.locator('.aiuto .btn').click()
        if x[1] == 'Ho capito': break
    ok({'progpiega', 'step', 'crea', 'studiotre'} <= set(vist) <= {'progpiega', 'ripianifica', 'step', 'crea', 'studiotre', 'lungoesame'} and pg.locator('.aiuto').count() == 0, '«?» in Studio: %s, l\'ultimo dice «Ho capito»' % vist)   # 23/12 (5.1): anche «Progressi», che sta sotto il bordo dello schermo
    c = pg.locator('.crea-btn').first.bounding_box()
    ok(c['x'] + c['width'] <= 375, 'la fila scorre fino a mostrare «Crea»')
    # 6) sincronizzazione: i visti stanno nel record impostazioni, che riparte con l'app
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_timeout(900)
    ok(set(pg.evaluate("imp().aiutiVisti")) >= {'adesso', 'step', 'crea', 'studiotre'}, 'dopo il riavvio i visti restano: %s' % pg.evaluate("imp().aiutiVisti"))
    ok(pg.locator('.aiuto').get_attribute('data-aiuto') == 'oggipiega' if pg.locator('.aiuto').count() else False, 'Oggi riparte dal successivo non visto («oggipiega», 19/12: le tessere vengono prima della barra)')
    # 7) fuori da Oggi e Studio niente fumetti automatici; U-071 (09/12): il «?» però c'è in ogni scheda
    pg.keyboard.press('Escape'); pg.evaluate("vai('cal')"); pg.wait_for_timeout(600)
    ok(pg.locator('.aiuto').count() == 0 and pg.locator('.testata .aiuti-btn').count() == 1, 'Calendario: «?» nella testata, nessun fumetto automatico')
    # 8) tema scuro: contrasto del fumetto
    pg.evaluate("() => { const i = imp(); i.tema = 'scuro'; applicaTema(); vai('oggi'); }"); pg.wait_for_timeout(200)
    pg.locator('.aiuti-btn').click()
    cr = pg.wait_for_function("""() => { if (!document.querySelector('.aiuto p')) return false; const lum = c => { const x = c.match(/[\\d.]+/g).slice(0, 3).map(Number).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * x[0] + .7152 * x[1] + .0722 * x[2]; };
      const s = getComputedStyle(document.querySelector('.aiuto p')), b = getComputedStyle(document.querySelector('.aiuto')); const A = lum(s.color), B = lum(b.backgroundColor); return (Math.max(A, B) + .05) / (Math.min(A, B) + .05); }""").json_value()
    ok(cr >= 4.5, 'tema scuro: testo del fumetto %.1f:1' % cr)
    pg.wait_for_timeout(400); pg.screenshot(path='test/aiuti.png')
    pg.keyboard.press('Escape'); pg.evaluate("() => { imp().tema = 'chiaro'; applicaTema(); }"); pg.locator('.aiuti-btn').click(); pg.wait_for_selector('.aiuto'); pg.wait_for_timeout(400); pg.screenshot(path='test/aiuti-chiaro.png')
    # 9) ⭐ regola menu + tutorial: nel quiz il fumetto «Strumenti» al primo uso, sopra il visore, e si rivede da «Come si usa»
    pg.keyboard.press('Escape'); pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    apri_quiz = """async()=>{Banca.scheda=async()=>({domande:[{id:'aq',sk:'C-3.1.1-1',t:'fill',lv:'Completamento',q:'40 + 2?',a:['42'],show:'42',e:'42.'}],immagini:{},fonte:'banca',focus:''});const t=trovaScheda('C-3.1.1-1');await QuizApp.apri(t.pk,t.m,t.micro,t.s);}"""
    pg.evaluate(apri_quiz); pg.wait_for_selector('.aiuto[data-aiuto="quizstrumenti"]', timeout=5000)
    ab, mb = pg.locator('.aiuto').bounding_box(), pg.locator('.qz-menu').bounding_box()
    sopra = pg.evaluate("() => { const r = document.querySelector('.aiuto').getBoundingClientRect(); return !!document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)?.closest('.aiuto'); }")
    ok(sopra and abs((ab['y'] - 12) - (mb['y'] + mb['height'])) < 3, 'quiz: fumetto «Strumenti» ancorato al menu e sopra il visore')
    pg.locator('.qz-menu').dispatch_event('pointerdown'); pg.locator('.qz-menu').click()
    ok('quizstrumenti' in pg.evaluate("imp().aiutiVisti") and pg.locator('.aiuto').count() == 0 and pg.locator('.qz-altri').is_visible(), 'usare il menu chiude il fumetto, lo segna e apre gli strumenti')
    pg.get_by_role('button', name='Come si usa', exact=True).click()
    ok(attesa(lambda: pg.wait_for_selector('.aiuto[data-aiuto="quizstrumenti"]')), '«Come si usa» mostra di nuovo il tutorial del menu')
    pg.keyboard.press('Escape'); pg.locator('.visore .btn-testo').first.click()
    pg.evaluate(apri_quiz); pg.wait_for_selector('.qz-menu'); pg.wait_for_timeout(1200)
    ok(pg.locator('.aiuto').count() == 0, 'riaperto il quiz, il fumetto già visto non torna')
    pg.screenshot(path='test/aiuti-quiz.png')
    pg.close()

    # 10) 12/12 (perche_quiz rosso sulla CI): il quiz si apre mentre è aperto l'aiuto di Oggi, chiuso dopo più di 700 ms.
    # Prima «Strumenti» si perdeva fino alla visita dopo; ora arriva appena l'aiuto di Oggi si chiude (sempre uno alla volta).
    # Tra due aiuti «uno» del quiz resta uno per visita: «Perché» non si accoda a «Strumenti».
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1') && typeof Aiuti == 'object')"); pg.clock.run_for(1000)   # orologio finto del contesto (caso 2): scatta l'aiuto automatico di Oggi, senza attese fisse
    pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); const i = imp(); i.aiutiVisti = []; Stato.salva(i, true); }")
    # come sulla CI: il tutorial del quiz scatta (Aiuti.uno, 700 ms dopo l'apertura) mentre è aperto l'aiuto di Oggi, la schermata sotto
    pg.evaluate(apri_quiz); pg.wait_for_selector('.aiuto[data-aiuto="quizstrumenti"]', timeout=5000)
    pg.evaluate("() => { document.querySelector('.aiuto').remove(); Aiuti.dopo('oggi', true); Aiuti.uno('quizstrumenti'); }"); pg.clock.run_for(1700)   # due giri da 800 ms del nuovo tentativo
    # 31/12: qui restava quello di Oggi finché non lo si chiudeva, ma sta sotto il quiz e un tocco vero non ci arriva (misurato): passava solo col clic da programma.
    # Ora quello coperto lascia il posto senza risultare visto, «Strumenti» si chiude con un tocco vero e quello di Oggi torna uscendo dal quiz (in fondo)
    ok(pg.evaluate("() => [...document.querySelectorAll('.aiuto')].map(a => a.dataset.aiuto).join()") == 'quizstrumenti' and 'adesso' not in pg.evaluate("imp().aiutiVisti"), 'quiz aperto sopra l\'aiuto di Oggi: un fumetto solo, quello del quiz, e quello di Oggi non risulta visto')
    pg.evaluate("() => { const b = document.createElement('button'); b.dataset.ai = 'perche'; b.textContent = 'x'; document.querySelector('.qz-menu').after(b); Aiuti.uno('perche'); }")
    ok(attesa(pg.locator('.aiuto button', has_text='Ho capito').click, timeout=3000) and 'quizstrumenti' in pg.evaluate("imp().aiutiVisti"), '«Strumenti» del quiz si chiude con un tocco vero')
    pg.clock.run_for(1700)
    ok(pg.locator('.aiuto').count() == 0, 'tra due aiuti del quiz resta uno per visita: «Perché» non si accoda a «Strumenti»')
    pg.locator('dialog[open] .btn-testo', has_text='Chiudi').first.click(); pg.locator('.foglio-testa button', has_text='Annulla').click(); pg.locator('dialog').first.wait_for(state='detached')   # chiuso il quiz resta la scheda: si esce anche da lì
    pg.evaluate("() => { vai('cal'); vai('oggi'); }"); pg.clock.run_for(1700)
    ok(attesa(pg.wait_for_selector, '.aiuto[data-aiuto="adesso"]', timeout=3000), 'uscendo dal quiz torna l\'aiuto di Oggi (non era stato letto)')
    ok(attesa(pg.locator('.aiuto[data-aiuto="adesso"] button').first.click, timeout=3000) and 'adesso' in pg.evaluate("imp().aiutiVisti") and pg.locator('.aiuto').count() == 0, 'e lì si chiude con un tocco vero: risulta visto')

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
