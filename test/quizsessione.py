"""Quiz riprendibile e strumenti locali: reload, bozze, note, contrassegni, isolamento, guasti."""
import functools, http.server, os, re, threading, subprocess
from playwright.sync_api import sync_playwright
from comune import abbina, disco, ruolo_url, servi

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
subprocess.run(['node', 'test/quizsessione.mjs'], check=True)
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
url = ruolo_url(url, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, locale='it-IT', service_workers='block', bypass_csp=True)
    # ⭐ menu «Strumenti» (03/12): il pannello degli strumenti secondari parte aperto, come dopo averlo aperto una volta
    ctx.add_init_script("localStorage.setItem('imc-quiz-strumenti','1')")
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_selector('.tabbar')
    page.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    page.evaluate('''async () => {
      const t = trovaScheda('C-3.1.1-1');
      window.fixture = [
        {id:'rip-mcq',sk:t.s.id,t:'mcq',lv:'Sbarramento',q:'Quanta energia?',o:['10','20','30','40','50'],e:'Dieci.'},
        {id:'rip-fill',sk:t.s.id,t:'fill',lv:'Completamento',q:'Il risultato è ……',a:['42'],show:'42',e:'Quarantadue.'},
        {id:'rip-abb',sk:t.s.id,t:'abbinamento',lv:'Applicativo',q:'Associa',coppieOk:[['uno','1'],['due','2']],e:'Uno e due.'}
      ];
      await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>fixture,{occh:'Prova ripresa',titolo:'Quiz riprendibile',modo:'neuro',verifica:true});
    }''')
    page.wait_for_selector('.qz-domanda')
    page.get_by_role('button', name='Segna', exact=True).click()
    page.get_by_role('button', name='Note rapide', exact=True).click()
    note = page.get_by_role('textbox', name='Nota della domanda')
    note.fill('La mia nota temporanea :: non creare carte')
    page.wait_for_function("() => (Stato.tutti('quizsessione').some(r=>r.stato.P[0].nota?.includes('temporanea')))")
    assert page.evaluate("Stato.tutti('appunto').length") == 0
    assert page.evaluate("Stato.tutti('carta').length") == 0
    # v0.72: nota anche a penna (pagina a mano), poi di nuovo tastiera
    page.get_by_role('tab', name='Penna').click()
    page.locator('.qz-nota-penna canvas').first.wait_for()   # intervento G: l'editor a penna arriva col suo modulo, al primo uso
    assert page.locator('.qz-nota-penna canvas').first.is_visible() and not note.is_visible(), 'penna: pagina a mano al posto del testo'
    page.get_by_role('tab', name='Tastiera').click()
    assert note.input_value().startswith('La mia nota temporanea')
    page.keyboard.press('Escape')
    assert page.get_by_role('button', name='Note rapide', exact=True).evaluate('(el)=>el===document.activeElement')
    page.get_by_role('button', name='Calcolo', exact=True).click()
    # v0.72: di base calcolatrice a tasti (tipo iPhone), con precedenza degli operatori
    page.get_by_role('group', name='Tasti della calcolatrice').wait_for()
    for k in ['2', 'Più', '3', 'Per', '4', 'Uguale']: page.get_by_role('button', name=k, exact=True).click()
    assert page.get_by_label('Risultato', exact=True).inner_text() == '14', page.get_by_label('Risultato', exact=True).inner_text()
    for k in ['Diviso', '8', 'Uguale']: page.get_by_role('button', name=k, exact=True).click()
    assert page.get_by_label('Risultato', exact=True).inner_text() == '1,75', page.get_by_label('Risultato', exact=True).inner_text()
    page.get_by_role('button', name='Azzera', exact=True).click()
    assert page.get_by_label('Risultato', exact=True).inner_text() == '0'
    page.get_by_role('tab', name='Formule').click()
    page.get_by_role('textbox', name='Espressioni di calcolo').fill('m = 2\nm*9,81 =')
    page.get_by_role('textbox', name='Espressioni di calcolo').press('End')
    page.get_by_role('textbox', name='Espressioni di calcolo').press('Enter')
    assert page.get_by_role('textbox', name='Espressioni di calcolo').input_value().endswith('19,62')
    # A69: conversione con unità nello stesso campo, errore dimensionale spiegato e nessun risultato inventato.
    calc = page.get_by_role('textbox', name='Espressioni di calcolo')
    calc.press('End'); calc.type('\n5 kg in m =')
    assert 'unità non compatibili: kg e m' in page.locator('.calcolo-unita').inner_text()
    assert page.locator('.calcolo-bolla:not([hidden])').count() == 0
    calc.press('Backspace'); calc.press('Backspace'); calc.press('Backspace'); calc.press('Backspace'); calc.press('Backspace'); calc.press('Backspace'); calc.press('Backspace'); calc.press('Backspace'); calc.press('Backspace'); calc.press('Backspace'); calc.press('Backspace')
    calc.type('72 km/h in m/s =')
    assert page.locator('.calcolo-unita').inner_text() == ''
    calc.press('Enter')
    assert calc.input_value().endswith('72 km/h in m/s = 20 m/s'), calc.input_value()
    page.wait_for_function("() => (Stato.tutti('quizsessione')[0].calcolo.endsWith('20 m/s'))")
    page.keyboard.press('Escape')
    page.click('[data-cert="3"]')
    page.locator('.qz-opz-b').first.click()
    page.wait_for_selector('#qz-why')
    page.click('[data-az="avanti"]')
    page.fill('#qz-ans', 'risposta incompleta')
    page.wait_for_function("() => (Stato.tutti('quizsessione')[0].stato.P[1].bozza==='risposta incompleta')")
    page.evaluate('Stato.scritto()')
    before = page.evaluate("Stato.tutti('statq').map(r=>[r.id,r.n,r.ok]).sort()")
    choices = page.evaluate("Stato.tutti('quizsessione')[0].stato.P[0].ord")
    sid = page.evaluate("Stato.tutti('quizsessione')[0].id")
    page.reload()
    page.get_by_role('button', name='Riprendi quiz · Quiz riprendibile', exact=True).click()
    page.wait_for_selector('#qz-ans')
    assert page.input_value('#qz-ans') == 'risposta incompleta'
    assert page.evaluate("Stato.tutti('statq').map(r=>[r.id,r.n,r.ok]).sort()") == before
    assert page.evaluate("Stato.tutti('quizsessione')[0].stato.P[0].ord") == choices
    assert page.get_by_role('button', name='Rivedi dubbi (1)').count() == 1, 'U-080: la contrassegnata è tra i dubbi'
    # Un secondo tab non può riaprire lo stesso quiz mentre è già attivo.
    other = ctx.new_page()
    other.goto(url)
    other.wait_for_selector('.tabbar')
    other.evaluate('(id)=>caricaChunk("quiz-sessione.js",()=>typeof SessioneQuiz!=="undefined").then(()=>SessioneQuiz.riprendi(id))', sid)
    assert other.locator('.qz-app').count() == 0
    assert 'già aperto' in other.locator('#avvisi').inner_text()
    other.close()
    page.get_by_role('button', name='Rivedi dubbi (1)').click()
    page.get_by_role('dialog', name='Revisione dei dubbi').get_by_role('button', name=re.compile(r'^1 · .*Dubbio · Quanta energia\?$')).click()
    page.get_by_role('button', name='Note rapide', exact=True).click()
    assert note.input_value().startswith('La mia nota temporanea')
    disco(page, 'pieno'); page.get_by_role('button', name='Salva come appunto').click(); page.get_by_role('button', name='Non ancora salvato').wait_for(); disco(page)   # 23/12: «creato» solo quando è sul disco
    page.get_by_role('button', name='Appunto creato').click()
    assert page.evaluate("Stato.tutti('appunto').length") == 1
    assert page.evaluate("Stato.tutti('carta').length") == 0
    page.keyboard.press('Escape')
    # Fallimento reale del confine di persistenza: non mostra Salvato e riprova senza rifare l'effetto.
    page.evaluate('''() => { window.salvaDB = DB.salva; DB.salva = () => Promise.reject(Error('disco pieno simulato')); }''')
    page.get_by_role('button', name='Togli contrassegno', exact=True).click()
    page.get_by_text('Non salvato · riprova', exact=True).wait_for()
    page.evaluate('() => { DB.salva = salvaDB; }')
    page.get_by_role('button', name='Riprova salvataggio').click()
    page.get_by_text('Salvato', exact=True).wait_for()
    page.click('[data-az="avanti"]')
    page.fill('#qz-ans', '42')
    page.click('[data-cert="3"]')
    assert page.input_value('#qz-ans') == '42', 'il cambio di certezza conserva la bozza'
    page.locator('.qz-fill button[type=submit]').click()
    page.click('[data-az="avanti"]')
    abbina(page, 0, '1')
    page.evaluate('Stato.scritto()')
    page.reload()
    page.get_by_role('button', name='Riprendi quiz · Quiz riprendibile', exact=True).click()
    page.wait_for_selector('[data-abb="s0"]')
    assert page.locator('[data-abb="s0"]').get_attribute('aria-label') == 'uno, collegato a 1' and page.locator('.qz-rami path').count() == 1
    abbina(page, 1, '2')
    page.click('[data-cert="3"]')
    page.locator('.qz-abb button[type=submit]').click()
    page.click('[data-az="avanti"]')
    page.wait_for_selector('.qz-punti')
    page.evaluate('Stato.scritto()')
    final = page.evaluate("Stato.tutti('statq').map(r=>[r.id,r.n,r.ok]).sort()")
    page.reload()
    page.get_by_role('button', name='Note dell’ultimo quiz · Quiz riprendibile', exact=True).click()
    page.wait_for_selector('.qz-punti')
    assert page.evaluate("Stato.tutti('statq').map(r=>[r.id,r.n,r.ok]).sort()") == final
    assert page.evaluate("Stato.tutti('quizesito').filter(r=>r.id.startsWith('qes-')).length") == 1
    page.get_by_role('button', name='Rivedi note', exact=True).click()
    page.get_by_role('dialog', name='Note del quiz').get_by_role('button', name='Domanda 1', exact=True).click()
    assert page.get_by_role('textbox', name='Nota della domanda').input_value().startswith('La mia nota temporanea')
    page.keyboard.press('Escape')
    assert page.evaluate("Stato.tutti('quizsessione')[0].stato.finito"), 'consultare le note non riapre il tentativo'
    for width, height in [(390,844), (820,1100), (1280,800)]:
        page.set_viewport_size({'width':width,'height':height})
        page.get_by_role('button', name='Note rapide', exact=True).click()
        box = page.get_by_role('dialog', name='Note rapide').bounding_box()
        assert box['x'] >= 0 and box['x'] + box['width'] <= width + 1
        assert page.evaluate('document.activeElement.closest("dialog")!==null')
        page.keyboard.press('Escape')
    # La scadenza assoluta sopravvive al reload: non si regala un nuovo minuto.
    page.click('[data-az="tutto"]')
    page.wait_for_selector('.qz-domanda')
    assert page.evaluate('(id)=>{const r=Stato.prendi(id);return r.stato.finito && r.stato.P[0].nota.startsWith("La mia nota temporanea")}', sid)
    assert page.evaluate("Stato.tutti('quizsessione').filter(r=>!r.stato.finito).length") == 1
    page.locator('.visore-testa button', has_text='Chiudi').click()
    page.evaluate('''async () => {
      Studio.segna('C-3.1.1-1',{fatta:true,data:ymd(new Date()),punteggio:70});
      await caricaMotoreStudio();
      await ComponiQuiz.avvia({tipo:'cumulativo',materie:['C'],n:3,esame:true,minuti:1,piano:'prova-ripresa',titolo:'Simulazione riprendibile',strumenti:{note:true,calcolo:false}});
    }''')
    page.wait_for_selector('.misto-tempo')
    assert page.get_by_role('button', name='Note rapide', exact=True).is_visible()
    assert page.get_by_role('button', name='Calcolo', exact=True).is_visible(), 'v0.72: calcolo sempre visibile anche in esame (decisione utente 03/12)'
    limit = page.evaluate("Stato.tutti('quizsessione').find(r=>r.info?.misto?.piano==='prova-ripresa').limite")
    page.evaluate('Stato.scritto()')
    page.reload()
    page.get_by_role('button', name='Riprendi quiz · Simulazione riprendibile', exact=True).click()
    page.wait_for_selector('.misto-tempo')
    assert page.evaluate("Stato.tutti('quizsessione').find(r=>r.info?.misto?.piano==='prova-ripresa').limite") == limit
    page.evaluate('''() => { const now = Date.now.bind(Date); Date.now = () => now()+61000; }''')
    page.wait_for_selector('.qz-punti', timeout=5000)
    page.evaluate('Stato.scritto()')
    assert page.evaluate("Stato.tutti('simulazione').filter(r=>r.piano==='prova-ripresa').length") == 1
    page.reload(); page.wait_for_selector('.tabbar')   # 06/12: in CI riprendi() partiva prima che l'app avesse caricato l'archivio
    page.evaluate('(id)=>caricaChunk("quiz-sessione.js",()=>typeof SessioneQuiz!=="undefined").then(()=>SessioneQuiz.riprendi(id))', sid)
    page.wait_for_selector('.qz-punti')
    # Un cambio account rende inattivi anche i vecchi callback ancora a schermo.
    page.evaluate("localStorage.setItem('imc-email',JSON.stringify('nuovo@example.invalid'))")
    page.get_by_role('button', name='Note rapide', exact=True).click()
    page.get_by_role('textbox', name='Nota della domanda').fill('Non deve passare al nuovo account')
    assert page.get_by_text('Account cambiato · riapri il quiz').count() == 1
    page.keyboard.press('Escape')
    page.locator('.visore-testa button', has_text='Chiudi').click()
    count = page.evaluate("Stato.tutti('quizsessione').length")
    page.evaluate('''async () => { const t=trovaScheda('C-3.1.1-1');
      await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>[{id:'prova',sk:t.s.id,t:'fill',lv:'Completamento',q:'Prova ……',a:['1'],show:'1',e:'Uno'}],
        {prova:true,occh:'Anteprima senza effetti',titolo:'Anteprima',modo:'esame'}); }''')
    page.wait_for_selector('#qz-ans')
    assert not page.get_by_role('button', name='Note rapide', exact=True).count()
    page.fill('#qz-ans','1')
    page.locator('.qz-fill button[type=submit]').click()
    assert page.evaluate("Stato.tutti('quizsessione').length") == count
    # L'anteprima in un solo HTML include anche il chunk e lo stile degli strumenti.
    richieste_strumenti = []
    page.on('request', lambda req: richieste_strumenti.append(req.url) if '/quiz-sessione.' in req.url else None)
    page.goto(url.replace('index.html', 'anteprima.html'))
    page.wait_for_selector('.tabbar')
    page.wait_for_function("() => !!trovaScheda('C-3.1.1-1')")
    assert page.evaluate("typeof SessioneQuiz") == 'object'
    page.evaluate('''async () => { const t=trovaScheda('C-3.1.1-1');
      await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>[{id:'singolo',sk:t.s.id,t:'fill',lv:'Completamento',q:'Anteprima ……',a:['1'],show:'1',e:'Uno'}],
        {occh:'HTML autonomo',titolo:'Un solo file',modo:'neuro',verifica:true}); }''')
    page.get_by_role('button', name='Note rapide', exact=True).click()
    assert page.get_by_role('dialog', name='Note rapide').evaluate("el => getComputedStyle(el).backgroundColor !== 'rgba(0, 0, 0, 0)'")
    assert not richieste_strumenti, richieste_strumenti
    assert not errors, errors
    # Un esito già registrato deve recuperare il consolidamento interrotto al reload.
    recupero = browser.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    rp = recupero.new_page()
    rp.route('**/motore-studio.js*', lambda route: route.abort())
    rp.goto(url)
    rp.wait_for_function("() => !!trovaScheda('C-3.1.1-1')")
    rp.evaluate('''async () => {
      const t = trovaScheda('C-3.1.1-1');
      await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>[
        {id:'recupero-fine',sk:t.s.id,t:'fill',lv:'Completamento',q:'Energia: risultato ……',a:['42'],show:'42',e:'Quarantadue.',concetto:'Energia'}
      ],{occh:'Consolidamento interrotto',titolo:'Recupero',modo:'esame',verifica:true,focus:'Energia'});
    }''')
    rp.fill('#qz-ans', '42')
    rp.locator('.qz-fill button[type=submit]').click()
    rp.click('[data-az="avanti"]')
    rp.wait_for_selector('.qz-punti')
    rp.evaluate('Stato.scritto()')
    tentativo = rp.evaluate("Stato.tutti('quizsessione')[0].id")
    assert rp.evaluate("Stato.tutti('quizesito').filter(r=>r.id.startsWith('qes-')).length") == 1
    assert rp.evaluate("Stato.tutti('quizesito').filter(r=>r.id.startsWith('qfine-')).length") == 0
    rp.unroute('**/motore-studio.js*')
    rp.reload()
    rp.wait_for_function("() => Stato.tutti('quizesito').some(r=>r.id.startsWith('qfine-'))", timeout=7000)
    memorie = rp.evaluate("Stato.tutti('memoria').filter(r=>String(r.er||'').startsWith('con:'))")
    assert memorie and sum(m['n'] for m in memorie) == 1, memorie
    rp.evaluate('Stato.scritto()')
    rp.reload()
    rp.wait_for_selector('.tabbar')
    assert rp.evaluate("Stato.tutti('memoria').filter(r=>String(r.er||'').startsWith('con:'))") == memorie
    recupero.close()
    # Consolidamento in memoria ma transazione fallita: al reload si recupera dal risultato durevole.
    guasto_ctx = browser.new_context(service_workers='block')
    gp = guasto_ctx.new_page()
    gp.goto(url)
    gp.wait_for_function("() => !!trovaScheda('C-3.1.1-1')")
    gp.evaluate('''async () => {
      await caricaMotoreStudio();
      const t=trovaScheda('C-3.1.1-1');
      await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>[
        {id:'guasto-fine',sk:t.s.id,t:'fill',lv:'Completamento',q:'Energia: risultato ……',a:['42'],show:'42',e:'Quarantadue.',concetto:'Energia'}
      ],{occh:'Guasto consolidamento',titolo:'Guasto',modo:'esame',verifica:true,focus:'Energia'});
      const originale = DB.salva;
      DB.salva = rs => rs.some(r=>r.id.startsWith('qfine-')) ? Promise.reject(Error('guasto consolidamento simulato')) : originale(rs);
    }''')
    gp.fill('#qz-ans', '42')
    gp.locator('.qz-fill button[type=submit]').click()
    gp.click('[data-az="avanti"]')
    gp.wait_for_selector('.qz-punti')
    gp.wait_for_function("() => Stato.tutti('quizesito').some(r=>r.id.startsWith('qfine-'))")
    gp.evaluate('Stato.scritto()')
    gp.reload()
    gp.wait_for_function("() => Stato.tutti('quizesito').some(r=>r.id.startsWith('qfine-'))")
    dopo_guasto = gp.evaluate("Stato.tutti('memoria').filter(r=>String(r.er||'').startsWith('con:'))")
    assert sum(m['ver'][-1][2] for m in dopo_guasto) == 1, dopo_guasto
    gp.evaluate('Stato.scritto()')
    gp.reload()
    gp.wait_for_selector('.tabbar')
    assert gp.evaluate("Stato.tutti('memoria').filter(r=>String(r.er||'').startsWith('con:'))") == dopo_guasto
    guasto_ctx.close()
    # Annullare mentre il chunk è in download impedisce il consolidamento tardivo.
    annullo_ctx = browser.new_context(service_workers='block')
    ap = annullo_ctx.new_page()
    richieste_motore = []
    ap.route('**/motore-studio.js*', lambda route: richieste_motore.append(route))
    # 05/12: la card «Adesso» di Oggi chiede il motore mentre disegna; se succede prima di «load», il chunk trattenuto qui
    # blocca «load» e goto scade (fallimento instabile, visto anche sul commit cd6722a). Basta il DOM: il controllo resta lo stesso.
    ap.goto(url, wait_until='domcontentloaded')
    ap.wait_for_function("() => !!trovaScheda('C-3.1.1-1')")
    ap.evaluate('''async () => {
      const t=trovaScheda('C-3.1.1-1');
      await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>[
        {id:'annullo-fine',sk:t.s.id,t:'fill',lv:'Completamento',q:'Risultato ……',a:['42'],show:'42',e:'Quarantadue.'}
      ],{occh:'Annulla prima del consolidamento',titolo:'Annulla',modo:'esame',verifica:true});
    }''')
    ap.fill('#qz-ans', '42')
    ap.locator('.qz-fill button[type=submit]').click()
    ap.click('[data-az="avanti"]')
    ap.wait_for_selector('.qz-punti')
    ap.locator('#avvisi .avviso button.avviso-azione', has_text='Annulla').last.click()   # U-067: vero pulsante «Annulla»
    for richiesta in richieste_motore:
        richiesta.continue_()
    ap.wait_for_function("() => typeof FineQuizUI !== 'undefined'")
    ap.evaluate('Stato.scritto()')
    assert ap.evaluate("Stato.tutti('quizesito').length") == 0
    assert ap.evaluate("Stato.tutti('memoria').filter(r=>String(r.er||'').startsWith('con:')).length") == 0
    ap.unroute('**/motore-studio.js*')
    ap.reload()
    ap.wait_for_selector('.tabbar')
    assert ap.evaluate("Stato.tutti('memoria').filter(r=>String(r.er||'').startsWith('con:')).length") == 0
    annullo_ctx.close()
    browser.close()
srv.shutdown()
print('TUTTO OK quizsessione: ripresa, bozze, effetti una volta, note, calcolo, contrassegni, guasti, finestre e layout')
