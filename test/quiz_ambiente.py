"""Ambiente quiz: consegna differita, annotazioni e ripresa senza effetti anticipati."""
import functools, http.server, os, re, threading
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    pg = ctx.new_page()
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    ai = []
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'router.requesty.ai', 'api.cohere.com', 'api.xkiro.com']:
        pg.route('https://' + host + '/**', lambda route: (ai.append(route.request.url), route.abort()))
    pg.goto(ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner'))
    pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1')")
    pg.evaluate('''async () => {
      const t=trovaScheda('C-3.1.1-1');
      await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>[
        {id:'amb-mcq',sk:t.s.id,t:'mcq',lv:'Sbarramento',q:'Quale energia non cambia?',o:['Dieci','Venti','Trenta','Quaranta'],e:'Soluzione riservata.'},
        {id:'amb-fill',sk:t.s.id,t:'fill',lv:'Completamento',q:'Il risultato è ……',a:['42'],show:'42',e:'Quarantadue.'}
      ],{occh:'Esame',titolo:'Ambiente quiz',modo:'esame',verifica:true});
    }''')
    pg.locator('.qz-opz-b').first.click()
    assert pg.locator('.visore-testa').evaluate('e=>e.getBoundingClientRect().height') < 200, 'gli strumenti lasciano spazio alla domanda su mobile'
    pg.set_viewport_size({'width': 1280, 'height': 850})
    assert pg.locator('.qz-nav button').evaluate_all('els=>Math.max(...els.map(e=>e.getBoundingClientRect().height))') < 100, 'la navigazione non si deforma su desktop'
    pg.set_viewport_size({'width': 360, 'height': 800})
    assert pg.locator('#qz-why').count() == 0, 'la correzione esame deve attendere la consegna'
    assert pg.evaluate("Stato.tutti('statq').length") == 0, 'nessun effetto prima della consegna'
    assert 'Punteggio' not in pg.inner_text('.qz-stat')
    assert pg.locator('[data-az="aiuto"], [data-az="fonti"], [data-az="modifica"]').count() == 0
    assert pg.get_by_role('button', name='Note rapide', exact=True).is_visible(), 'v0.72: note sempre visibili, anche in esame'
    assert pg.get_by_role('button', name='Calcolo', exact=True).is_visible(), 'v0.72: calcolo sempre visibile, anche in esame'
    # ⭐ Regola menu + tutorial: a 360 px la barra non scorre; gli strumenti secondari stanno nel menu «Strumenti», chiuso di base.
    barra = pg.locator('.qz-strumenti').first
    assert barra.evaluate('e => e.scrollWidth <= e.clientWidth + 1'), 'la barra del quiz non scorre in orizzontale a 360 px'
    assert pg.locator('.qz-strumenti:not(.qz-altri) > :is(button, a):not([hidden])').count() <= 5, 'al massimo 5 comandi nella barra'
    assert barra.evaluate("e => new Set([...e.children].filter(c => c.offsetParent).map(c => Math.round(c.getBoundingClientRect().top))).size") == 1, 'a 360 px i comandi principali stanno su una riga sola'
    # 14/12 (voce 79): «⋯» sta sulla riga del titolo, accanto a «Chiudi», anche con timer oltre l'ora, domande a 3 cifre e «Riprova salvataggio»
    stress = '''() => { const b = document.querySelector('.qz-strumenti:not(.qz-altri)');
      for (const x of b.querySelectorAll('button')) { if (/^\\d+:\\d\\d$/.test(x.textContent)) x.textContent = '1:12:34'; if (/^Domande/.test(x.textContent)) x.textContent = 'Domande · 120'; if (/^Riprova/.test(x.textContent)) x.hidden = false; }
      const m = document.querySelector('.qz-menu').getBoundingClientRect(), c = document.querySelector('.visore-testa > .btn-testo').getBoundingClientRect();
      return Math.abs((m.top + m.bottom) / 2 - (c.top + c.bottom) / 2) < 3 && m.right <= innerWidth && document.documentElement.scrollWidth <= innerWidth; }'''
    assert pg.evaluate(stress), '«⋯» resta sulla riga del titolo a 360 px, qualunque sia la larghezza dei tasti'
    assert not pg.get_by_role('button', name='Segna', exact=True).is_visible(), 'Segna è nel menu, chiuso di base'
    menu = pg.get_by_role('button', name='Strumenti', exact=True)
    assert menu.get_attribute('aria-expanded') == 'false'
    menu.click()
    assert menu.get_attribute('aria-expanded') == 'true' and pg.get_by_role('button', name='Segna', exact=True).is_visible()
    assert pg.get_by_role('button', name='Come si usa', exact=True).is_visible(), 'il tutorial del menu si rivede dal menu'
    # Modifica, evidenze e segnalazione sopravvivono al reload; nessuna riscrittura della banca.
    pg.get_by_role('button', name='Segna', exact=True).click()
    pg.evaluate('''() => {const p=document.querySelector('.qz-domanda'),r=document.createRange();
      r.setStart(p.firstChild,6);r.setEnd(p.firstChild,13);const s=getSelection();s.removeAllRanges();s.addRange(r);}''')
    pg.get_by_role('button', name='Evidenzia selezione', exact=True).click()
    assert pg.locator('.qz-domanda mark').inner_text() == 'energia'
    pg.get_by_role('button', name='Segnala un problema', exact=True).click()
    pg.get_by_label('Tipo di problema').select_option('Domanda ambigua')
    pg.get_by_label('Dettagli del problema').fill('<b>Chiarire il contesto</b>')
    pg.get_by_role('button', name='Salva segnalazione').click()
    wrong = pg.evaluate("Stato.tutti('quizsessione')[0].stato.P[0].ord.indexOf(1)")
    pg.locator('.qz-opz-b').nth(wrong).click()
    pg.evaluate('Stato.scritto()')
    sid = pg.evaluate("Stato.tutti('quizsessione')[0].id")
    draft = pg.evaluate("Stato.tutti('quizsessione')[0].stato.P[0].risposta")
    assert draft == wrong
    pg.reload()
    pg.get_by_role('button', name='Riprendi quiz · Ambiente quiz', exact=True).click()
    pg.wait_for_selector('.qz-domanda mark')
    assert pg.get_by_role('button', name='Strumenti', exact=True).get_attribute('aria-expanded') == 'true', 'il menu resta aperto come lasciato'
    assert pg.evaluate('(id)=>Stato.prendi(id).stato.P[0].risposta', sid) == draft
    assert pg.evaluate("Stato.tutti('statq').length") == 0
    assert pg.evaluate('(id)=>Stato.prendi(id).stato.P[0].problema.testo', sid) == '<b>Chiarire il contesto</b>'
    pg.get_by_role('button', name='Schermo pulito', exact=True).click()
    pg.get_by_role('button', name='Segnala un problema', exact=True).wait_for(state='hidden', timeout=3000)   # CI 17/12: lo schermo pulito si ridisegna dopo il clic
    pg.get_by_role('button', name='Mostra strumenti', exact=True).click()
    pg.get_by_role('button', name='Comprimi o espandi il timer').click()
    assert pg.get_by_role('button', name='Comprimi o espandi il timer').inner_text() == 'Mostra tempo'
    # Navigazione esplicita, segnalazione di incompletezza e annullamento della consegna.
    pg.get_by_role('button', name='Domande · 1', exact=True).click()
    pg.get_by_role('button', name=re.compile(r'^2 · Da completare · ')).click()   # U-080: l'etichetta porta anche il testo della domanda
    pg.click('[data-az="avanti"]')
    pg.get_by_role('button', name='Torna al quiz', exact=True).click()
    assert pg.evaluate('(id)=>!Stato.prendi(id).stato.finito', sid)
    pg.fill('#qz-ans', '41')
    pg.get_by_role('button', name='Salva risposta', exact=True).click()
    assert pg.locator('#qz-why').count() == 0
    pg.fill('#qz-ans', '42')
    pg.get_by_role('button', name='Salva risposta', exact=True).click()
    pg.click('[data-az="avanti"]')
    pg.wait_for_selector('.qz-punti')
    pg.evaluate('Stato.scritto()')
    stats = pg.evaluate("Stato.tutti('statq').map(x=>[x.id,x.n,x.ok]).sort()")
    assert len(stats) == 2 and all(x[1] == 1 for x in stats), stats
    assert next(x for x in stats if x[0] == 'sq-amb-fill')[2] == 1
    pg.get_by_role('button', name='Rivedi dubbi (1)', exact=True).click()
    rev = pg.get_by_role('dialog', name='Revisione dei dubbi')   # R2: anche il visore del quiz è un <dialog>
    assert rev.locator('details').count() == 1
    rev.locator('summary').click()
    assert '<b>Chiarire il contesto</b>' in rev.inner_text()
    assert rev.locator('p b').count() == 0, 'la segnalazione è testo, mai HTML'
    pg.get_by_label('Motivo dell’errore').select_option('Ho letto male')
    pg.keyboard.press('Escape')
    pg.evaluate('(id)=>SessioneQuiz.riprendi(id)', sid)
    pg.wait_for_selector('.qz-punti')
    assert pg.evaluate("Stato.tutti('statq').map(x=>[x.id,x.n,x.ok]).sort()") == stats
    for w in [360, 768, 1280]:
        pg.set_viewport_size({'width': w, 'height': 850})
        assert pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), w
    # Risposte aperte: rubrica invisibile fino alla consegna, conferma manuale dopo il tempo.
    pg.locator('.visore-testa button', has_text='Chiudi').click()
    pg.evaluate('''async () => {const t=trovaScheda('C-3.1.1-1');
      await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>[
        {id:'amb-rub',sk:t.s.id,t:'risposta_aperta_rubrica',lv:'Applicativo',q:'Spiega la somma.',rubricaPunti:['somma due numeri'],show:'Somma due numeri.',e:'Modello riservato.'},
        {id:'amb-manca',sk:t.s.id,t:'fill',lv:'Completamento',q:'Domanda non risposta ……',a:['1'],show:'1',e:'Uno.'}
      ],{occh:'Esame',titolo:'Rubrica a tempo',modo:'esame',verifica:true,limite:Date.now()+60000});
    }''')
    pg.fill('#qz-ans', 'Somma due numeri.')
    assert pg.locator('.qz-voto').count() == 0
    assert 'Modello riservato' not in pg.locator('.qz-carta').inner_text()
    # Il timer compresso mantiene la scadenza e il checkpoint di una risposta solo digitata.
    pg.get_by_role('button', name='Comprimi o espandi il timer').click()
    pg.evaluate('Stato.scritto()')
    rub = pg.evaluate("Stato.tutti('quizsessione').find(x=>x.info?.titolo==='Rubrica a tempo').id")
    pg.reload()
    pg.get_by_role('button', name='Riprendi quiz · Rubrica a tempo', exact=True).click()
    assert pg.input_value('#qz-ans') == 'Somma due numeri.'
    pg.evaluate('''() => {const now=Date.now.bind(Date);window.nowAmb=now;Date.now=()=>now()+61000;}''')
    pg.wait_for_selector('.qz-voto', timeout=5000)
    assert pg.evaluate("!Stato.prendi('sq-amb-rub')"), 'la rubrica richiede la conferma anche dopo scadenza'
    pg.evaluate('Stato.scritto()')
    pg.reload()
    pg.get_by_role('button', name='Riprendi quiz · Rubrica a tempo', exact=True).click()
    pg.wait_for_selector('.qz-voto')
    pg.get_by_role('button', name='Era giusta').click()
    pg.wait_for_selector('.qz-punti')
    assert pg.evaluate("Stato.prendi('sq-amb-rub').n") == 1
    assert pg.evaluate("!Stato.prendi('sq-amb-manca')"), 'le omesse non provano lacune o padronanza'
    assert pg.evaluate('(id)=>Stato.prendi(id).stato.P[1].picked===null', rub)
    # Guasto al confine DB alla consegna: il ritentativo non riconta le risposte.
    pg.locator('.visore-testa button', has_text='Chiudi').click()
    pg.evaluate('''async () => {const t=trovaScheda('C-3.1.1-1');
      await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>[{id:'amb-fault',sk:t.s.id,t:'fill',lv:'Completamento',q:'Due più due ……',a:['4'],show:'4',e:'Quattro.'}],
        {occh:'Esame',titolo:'Consegna con guasto',modo:'esame',verifica:true});
    }''')
    pg.fill('#qz-ans', '4')
    pg.evaluate('Stato.scritto()')
    pg.evaluate("() => {window.dbAmb=DB.salva;DB.salva=()=>Promise.reject(Error('disco pieno simulato'));}")
    pg.click('[data-az="avanti"]')
    pg.get_by_text('Non salvato · riprova', exact=True).wait_for()
    pg.evaluate('() => {DB.salva=dbAmb;}')
    pg.get_by_role('button', name='Riprova salvataggio', exact=True).click()
    pg.get_by_text('Salvato', exact=True).wait_for()
    assert pg.evaluate("Stato.prendi('sq-amb-fault').n") == 1
    pg.evaluate('Stato.scritto()')
    pg.reload()
    # 04/12: dopo il reload si aspetta che lo Stato sia riletto dal disco (prima: lettura a metà caricamento, test instabile)
    pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1') && !!Stato.prendi('sq-amb-fault')", timeout=10000)
    assert pg.evaluate("Stato.prendi('sq-amb-fault').n") == 1
    # Sequenza azzerata e abbinamento modificato: si valuta soltanto l'ultima scelta.
    pg.evaluate('''async () => {const t=trovaScheda('C-3.1.1-1');
      await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>[
        {id:'amb-seq',sk:t.s.id,t:'sequenza',lv:'Applicativo',q:'Ordina.',sequenzaOk:['Prima','Dopo'],e:'Ordine temporale.'},
        {id:'amb-abb',sk:t.s.id,t:'abbinamento',lv:'Applicativo',q:'Abbina.',coppieOk:[['uno','1'],['due','2']],e:'Coppie.'}
      ],{occh:'Esame',titolo:'Tipi differiti',modo:'esame',verifica:true});
    }''')
    pg.locator('[data-seq]', has_text='Prima').click()
    pg.locator('[data-seq]', has_text='Dopo').click()
    assert pg.locator('#qz-why').count() == 0
    pg.click('[data-az="seqreset"]')
    assert pg.evaluate("Stato.tutti('quizsessione').find(x=>x.info?.titolo==='Tipi differiti').stato.P[0].risposta===undefined")
    pg.locator('[data-seq]', has_text='Prima').click()
    pg.locator('[data-seq]', has_text='Dopo').click()
    pg.click('[data-az="avanti"]')
    pg.select_option('select[data-abb="0"]', '2')
    pg.select_option('select[data-abb="1"]', '1')
    pg.select_option('select[data-abb="0"]', '1')
    pg.select_option('select[data-abb="1"]', '2')
    assert pg.locator('#qz-why').count() == 0
    pg.click('[data-az="avanti"]')
    pg.wait_for_selector('.qz-punti')
    assert pg.evaluate("Stato.prendi('sq-amb-seq').ok===1 && Stato.prendi('sq-amb-abb').ok===1")
    pg.locator('.visore-testa button', has_text='Chiudi').click()
    pg.evaluate('''async () => {const t=trovaScheda('C-3.1.1-1');
      await QuizApp.apri(t.pk,t.m,t.micro,t.s,()=>[{id:'amb-vuota',sk:t.s.id,t:'fill',lv:'Completamento',q:'Valore ……',a:['4'],show:'4',e:'Quattro.'}],
        {occh:'Allenamento',titolo:'Risposta vuota',modo:'neuro',verifica:true});
    }''')
    pg.click('[data-cert="2"]')
    pg.fill('#qz-ans', '   ')
    pg.get_by_role('button', name='Verifica', exact=True).click()
    assert pg.evaluate("!Stato.prendi('sq-amb-vuota')"), 'gli spazi non sono una risposta errata'
    pg.click('[data-az="modo"]')
    assert pg.locator('[data-cert]').count() == 0
    pg.fill('#qz-ans', '    ')
    pg.click('[data-az="avanti"]')
    pg.locator('dialog.dialogo-sfondo[open]').get_by_role('button', name='Vedi il risultato', exact=True).click()   # R2: il dialogo di conferma, non il visore
    pg.wait_for_selector('.qz-punti')
    assert pg.evaluate("!Stato.prendi('sq-amb-vuota')"), 'la consegna non trasforma una bozza vuota in una lacuna'
    assert not ai, ai
    assert not errors, errors
    print('TUTTO OK quiz_ambiente: esame differito, modifica, evidenze, problemi, dubbi, reload, effetti singoli e viewport')
    b.close()
srv.shutdown()
