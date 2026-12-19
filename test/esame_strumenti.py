"""Strumenti in modalità esame (A166, A51): il compositore sceglie note, calcolo e libro; prima della consegna
niente suggerimenti, niente spiegazione né AI; compaiono solo gli strumenti consentiti. Nessuna AI reale."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
url = ruolo_url(url, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def apri(pg, strumenti):
    pg.evaluate('''async (st) => { const t = trovaScheda('C-3.1.1-1');
      await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>[
        {id:'es-1',sk:t.s.id,t:'mcq',lv:'Sbarramento',q:'Prima domanda?',o:['A1','B1','C1','D1'],e:'Uno.'},
        {id:'es-2',sk:t.s.id,t:'mcq',lv:'Sbarramento',q:'Seconda domanda?',o:['A2','B2','C2','D2'],e:'Due.'}
      ],{occh:'Esame',titolo:'Strumenti '+(st.fonti?'B':'A'),modo:'esame',verifica:true,strumenti:st,
        misto:{occh:'Esame',titolo:'Strumenti '+(st.fonti?'B':'A'),esame:true,minuti:30,penalita:0.5}}); }''', strumenti)
    pg.wait_for_selector('.qz-domanda')

def visibile(pg, nome):
    l = pg.get_by_role('button', name=nome, exact=True)
    return l.count() > 0 and l.first.is_visible()

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', service_workers='block', bypass_csp=True)
    # ⭐ menu «Strumenti» (03/12): il pannello degli strumenti secondari parte aperto, come dopo averlo aperto una volta
    ctx.add_init_script("localStorage.setItem('imc-quiz-strumenti','1')")
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    ai = []
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'router.requesty.ai', 'api.cohere.com', 'api.xkiro.com']:
        pg.route('https://' + host + '/**', lambda route: (ai.append(route.request.url), route.abort()))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    # ComponiQuiz sta nel chunk del motore: dopo U-183 le schede arrivano prima che il chunk sia caricato
    # da altro, quindi lo si chiede esplicitamente come fa l'app (conMotoreStudio) e come test/componiquiz.py
    pg.evaluate("caricaMotoreStudio()")
    # A166: il compositore offre anche il libro tra gli strumenti consentiti, spento di base.
    pg.evaluate("ComponiQuiz.apri({ tipo: 'cumulativo' })"); pg.wait_for_selector('.foglio')
    pg.click('.foglio button:has-text("Esame")')
    ok(pg.locator('.foglio details.cq-avanzate').evaluate('d => !d.open'), 'Q2 (04/12): penalità e libro in «Avanzate», chiuso')
    pg.click('.foglio details.cq-avanzate summary')
    lab = [t.strip() for t in pg.locator('.foglio label:has(input[type=checkbox])').all_text_contents()]
    ok('Libro' in lab and not any('Note' in x or 'Calcolo' in x for x in lab), 'v0.72: nel compositore si sceglie solo il libro; calcolo e note sono sempre disponibili (%s)' % lab)
    ok(pg.get_by_label('Penalità per risposta errata').input_value() == '0', 'A162: il compositore parte senza penalità')
    ok(not pg.get_by_label('Libro', exact=True).is_checked(), 'libro spento di base in esame')
    pg.evaluate("document.querySelectorAll('.foglio-sfondo, .foglio').forEach(e => e.remove())")
    # Esame con sole note: prima della consegna niente aiuti né spiegazioni.
    apri(pg, {'note': True, 'calcolo': False, 'fonti': False})
    ok(pg.locator('[data-az=aiuto]').count() == 0, 'A51: nessun suggerimento in esame')
    ok(pg.locator('.qz-punteggio').count() == 0 and 'Correzione alla consegna' in pg.locator('.qz-stat').text_content(), 'A51: punteggio nascosto fino alla consegna')
    if pg.locator('.qz-cert [data-cert="2"]').count(): pg.click('.qz-cert [data-cert="2"]')
    pg.locator('.qz-opz-b').first.click(); pg.wait_for_timeout(300)
    ok(pg.locator('#qz-why').count() == 0 and pg.locator('.qz-ai').count() == 0, 'A51: dopo la risposta niente spiegazione né AI prima della consegna')
    ok(visibile(pg, 'Note rapide'), 'note visibili in esame')
    ok(visibile(pg, 'Calcolo'), 'v0.72: calcolo sempre visibile anche in esame (decisione utente 03/12)')
    prima_icona = pg.locator('.qz-strumenti > button').first.get_attribute('aria-label'); ok(prima_icona == 'Calcolo', 'v0.72: Calcolo è la prima icona della barra (%s)' % prima_icona)
    ok(not visibile(pg, 'Libro'), 'A166: libro non consentito nascosto')
    ok(visibile(pg, 'Mostra strumenti') and not visibile(pg, 'Segnala un problema'), 'A154: una simulazione si apre in modalità essenziale')
    pg.get_by_role('button', name='Mostra strumenti', exact=True).click()
    ok(visibile(pg, 'Segnala un problema') and visibile(pg, 'Schermo pulito'), 'A154: gli strumenti secondari si possono riaprire')
    # Esame con calcolo e libro, senza note.
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    apri(pg, {'note': False, 'calcolo': True, 'fonti': True})
    ok(visibile(pg, 'Note rapide') and visibile(pg, 'Calcolo') and visibile(pg, 'Libro'), 'A166: libro se scelto; v0.72: note e calcolo sempre')
    # A156: dopo la consegna le risposte restano quelle date.
    for k, testo in enumerate(['A1', 'B2']):
        if pg.locator('.qz-cert [data-cert="2"]').count(): pg.click('.qz-cert [data-cert="2"]')
        pg.locator('.qz-opz-b').filter(has_text=testo).click(); pg.click('[data-az=avanti]')
    pg.wait_for_selector('.qz-punti'); pg.evaluate('Stato.scritto()')
    leggi = "(() => { const r = Stato.tutti('quizsessione').find(r => r.titolo === 'Strumenti B' || (r.stato && r.stato.consegnato)); return r ? r.stato.P.map(x => x.picked) : null; })()"
    prima = pg.evaluate(leggi)
    ok(pg.locator('.qz-punti').count() == 1, 'risultato visibile dopo la consegna')
    ok('0,5 di 2' in pg.locator('[data-qz-punteggio-esame]').inner_text(), 'A162: una giusta vale 1 e una errata sottrae 0,5 punti')
    ok('1 giuste · 1 errate · 0 omesse' in pg.get_by_role('region', name='Risultato per argomento').inner_text(), 'A160: risultato distribuito per argomento')
    if pg.locator('.qz-opz-b').count(): pg.locator('.qz-opz-b').last.click(force=True)
    pg.evaluate('Stato.scritto()')
    ok(prima is not None and None not in prima and pg.evaluate(leggi) == prima, 'A156: risposte non modificabili dopo la consegna (%s)' % prima)
    for w in (360, 768, 1280):
        pg.set_viewport_size({'width': w, 'height': 800})
        ok(not pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1'), 'nessun overflow a %d px' % w)
    ok(not ai, 'nessuna richiesta AI')
    b.close()
srv.shutdown()
print('TUTTO OK esame_strumenti: libro nel compositore, strumenti consentiti, niente aiuti prima della consegna' if not err else 'FALLITO: ' + '; '.join(err))
