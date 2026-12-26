# PDF vero a fianco del quiz su desktop, pannello su mobile, stessa bozza e stesso tentativo dopo reload.
import os,http.server,threading,functools,tempfile
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa
QUI=os.path.dirname(os.path.abspath(__file__))
http.server.SimpleHTTPRequestHandler.protocol_version='HTTP/1.1'
srv, _ = servi(os.path.join(QUI,'..','dist'))
srv.RequestHandlerClass.log_message=lambda *a:None
URL='http://127.0.0.1:%d/index.html'%srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
src=open(os.path.join(QUI,'v063_centro.py'),encoding='utf8').read();ns={}
codice=src[src.index('def pdf_libro'):src.index('PDF = os.path')].replace('Capitolo: la glicolisi e il bilancio energetico.','Il risultato di 40 + 2 e 42. Questa somma ha risultato 42.').replace('Capitolo sulla membrana plasmatica e i suoi trasportatori.','Il risultato di 40 + 2 e 42. Questa somma ha risultato 42.')
exec(codice,ns)
PDF=os.path.join(tempfile.mkdtemp(),'Manuale.pdf');ns['pdf_libro'](PDF)
err=[]
def ok(c,m):
    print(('  ok  ' if c else ' FAIL ')+m)
    if not c:err.append(m)
with sync_playwright() as p:
    b=p.chromium.launch();ctx=b.new_context(bypass_csp=True,viewport={'width':1280,'height':900});ctx.add_init_script("localStorage.setItem('imc-quiz-strumenti','1')");pg=ctx.new_page()  # menu «Strumenti» aperto
    pg.on('pageerror',lambda e:err.append(str(e)));pg.goto(URL);pg.wait_for_selector('.tabbar');pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate("""()=>{localStorage.setItem('imc-quiz-modo','neuro');Banca.scheda=async()=>({domande:[Neuro.normalizza({...ImportaQuiz.domanda(
      {id:'lib-q',tipo:'completamento',livello:2,domanda:'Quanto vale 40 + 2? ___',risposte:['42'],spiegazione:'42.',
       sourceRef:{libro:Stato.tutti('libro')[0].nome,pagina:'2',file:'Manuale.pdf',versione:Stato.tutti('libro')[0].pdf[0].versione,numerazione:'stampata'}},
      'C-3.1.1-1','3.1.1'),id:'lib-q',concetto:'Somma'})],immagini:{},fonte:'banca',focus:'Somma'});
      const t=trovaScheda('C-3.1.1-1');apriScheda(t.pk,t.m,t.micro,t.s);}""")
    pg.get_by_role('button',name='Inizia a studiare',exact=True).click();pg.get_by_label('Scegli il PDF da studiare').set_input_files(PDF)
    pg.get_by_label('File PDF degli intervalli').select_option('Manuale.pdf');pg.get_by_label('Intervalli di pagine del PDF').fill('5-6')
    pg.get_by_role('button',name='Controlla queste pagine',exact=True).click();pg.get_by_role('button',name='Conferma queste pagine',exact=True).click()
    pg.get_by_label('Pagina PDF corrente').wait_for();pg.get_by_role('button',name='Verifica quello che hai studiato',exact=True).click()
    pg.get_by_text('1. Quanto vale 40 + 2?',exact=False).click();pg.get_by_role('button',name='Rivedi domanda 1',exact=True).click()
    pg.get_by_label('Pagina di supporto',exact=True).select_option('1');pg.get_by_label('Confermo la revisione scientifica',exact=True).check()
    pg.get_by_label('Richiede verifica del calcolo',exact=True).check();pg.get_by_label('Espressione da verificare',exact=True).fill('40+2')
    pg.get_by_label('Risultato numerico atteso',exact=True).fill('42');pg.get_by_label('Ho controllato le unità',exact=True).check()
    pg.get_by_role('button',name='Conferma verifica della domanda',exact=True).click()
    pg.get_by_role('button',name='Inizia la verifica con domande controllate',exact=True).click()
    pg.wait_for_selector('#qz-ans');pg.fill('#qz-ans','prima bozza');pg.get_by_role('button',name='Libro',exact=True).click()
    pg.locator('.qz-libro canvas').wait_for(timeout=20000)
    q=pg.locator('.qz-domanda').bounding_box();libro=pg.locator('.qz-libro').bounding_box()
    ok(q['x']+q['width']<=libro['x']+2,'desktop: domanda e libro affiancati senza sovrapposizione')
    larghezza=pg.get_by_label('Larghezza del pannello Libro')
    larghezza.press('End')
    ok(pg.locator('.qz-libro').bounding_box()['width']>libro['width']+100, 'A175: pannello ridimensionabile da tastiera senza perdere la bozza')
    pg.set_viewport_size({'width':768,'height':580})
    q=pg.locator('.qz-domanda').bounding_box();libro=pg.locator('.qz-libro').bounding_box()
    ok(q['x']+q['width']<=libro['x']+2 and not larghezza.is_visible(), 'A176: libro affiancato alla domanda su tablet in orizzontale')
    ok(pg.input_value('#qz-ans')=='prima bozza', 'ridimensionamento e cambio layout conservano la bozza')
    pg.set_viewport_size({'width':1280,'height':900})
    ok(pg.locator('.qz-libro').get_by_label('Pagina PDF corrente').inner_text().startswith('5'),'il quiz usa il libro e la pagina confermati nella lettura')
    pg.screenshot(path=os.path.join(QUI,'artifacts','quiz-libro-desktop.png'))
    pg.get_by_role('button',name='Apri pagina citata',exact=True).click()
    ok(attesa(lambda: pg.wait_for_function("() => (document.querySelector('.qz-libro [aria-label=\"Pagina PDF corrente\"]')?.textContent.startsWith('6 · '))")), 'citazione alla pagina stampata 2 apre la pagina PDF 6 della versione identificata')
    ok(pg.evaluate("Stato.tutti('libro')[0].risoluzioniStudio['C-3.1.1-1'].intervalli[0].da===5"),'aprire una citazione non modifica le pagine di studio confermate')
    pg.evaluate('() => Stato.scritto()');pg.reload();pg.wait_for_selector('.tabbar')
    pg.get_by_role('button',name='Riprendi quiz',exact=False).click();pg.locator('.qz-libro canvas').wait_for(timeout=20000)
    ok(pg.input_value('#qz-ans')=='prima bozza','reload: bozza e pannello libro ripristinati nello stesso tentativo')
    ok(pg.locator('.qz-libro').get_by_label('Pagina PDF corrente').inner_text().startswith('6'),'reload conserva anche il contesto della pagina citata')
    # 25/12 (D): la domanda cita il libro col titolo di allora (l'id del suo PDF: un libro nato da un piano), poi col titolo che ora ha anche un altro libro. Dal quiz e dalla Padronanza
    pg.evaluate("()=>{const l=Stato.tutti('libro')[0];window.altro={...structuredClone(l),id:'lib-omonimo',pdf:[{...l.pdf[0],id:'altro-pdf',versione:'altri-byte'}]};}");altro=pg.evaluate('()=>altro')
    for caso,cambia in (('col titolo di prima',"q.sourceRef.libro=l.pdf[0].id;q.sourceRef.file=l.pdf[0].id"),('con due libri omonimi',"q.sourceRef.libro=l.nome;q.sourceRef.file=l.pdf[0].nome")):
        pg.evaluate('() => Stato.scritto()');pg.reload();pg.wait_for_selector('.tabbar')   # a quiz chiuso: aperto, riscriverebbe la sua copia della sessione; e poi di nuovo, perché «Riprendi quiz» tiene quella letta al disegno
        pg.evaluate("async o=>{const r=structuredClone(Stato.tutti('quizsessione')[0]),q=r.dati.domande[0],l=Stato.tutti('libro').find(x=>x.id!=='lib-omonimo');"+cambia+";const m=structuredClone(Stato.prendi('mq-lib-q'));m.campi.sourceRef={...q.sourceRef};for(const x of r.stato.P)if(x.d)x.d.sourceRef={...q.sourceRef};await Stato.salva(m,true);delete r.citazioneAperta;r.libroAperto=false;if(o)await Stato.salva(o,true);await Stato.salva(r,true);await Stato.scritto();}",altro if 'omonimi' in caso else None)
        pg.reload();pg.wait_for_selector('.tabbar');pg.get_by_role('button',name='Riprendi quiz',exact=False).click();pg.get_by_role('button',name='Apri pagina citata',exact=True).click()
        ok(attesa(lambda: pg.wait_for_function("() => (document.querySelector('.qz-libro [aria-label=\"Pagina PDF corrente\"]')?.textContent.startsWith('6 · ') && document.querySelector('.qz-libro').textContent.includes('Pagina citata · Manuale · ') && Stato.tutti('quizsessione')[0].citazioneAperta?.fonte.libro===Stato.tutti('quizsessione')[0].dati.domande[0].sourceRef.libro)",timeout=8000)),'citazione '+caso+': il quiz apre la pagina giusta, col titolo di adesso')
        r=pg.evaluate("async()=>{await caricaStudioVerifica();const t=trovaScheda('C-3.1.1-1'),q=Stato.tutti('quizsessione')[0].dati.domande[0],v=FontiStudioUI.apri;let dove='';FontiStudioUI.apri=(...a)=>{dove=a[4].libro;};try{await apriPaginaCitata(t.pk,t.m,t.micro,t.s,q.sourceRef);}catch(e){dove=e.message;}FontiStudioUI.apri=v;return dove===Stato.tutti('libro').find(x=>x.id!=='lib-omonimo').id||dove;}")
        ok(r is True,'citazione '+caso+': anche dalla Padronanza (%s)'%r)
    pg.evaluate("async()=>{Stato.elimina('lib-omonimo');await Stato.scritto();}")
    pg.set_viewport_size({'width':360,'height':800});pg.wait_for_function('() => (document.documentElement.scrollWidth<=innerWidth)')
    ok(pg.locator('.qz-libro').bounding_box()['width']<=360,'mobile: pannello PDF contenuto nello schermo')
    pg.screenshot(path=os.path.join(QUI,'artifacts','quiz-libro-mobile.png'))
    pg.get_by_role('button',name='Chiudi libro',exact=True).click();ok(pg.input_value('#qz-ans')=='prima bozza','chiudere il libro non perde la risposta in corso')
    pg.click('[data-az="modo"]');ok(not pg.get_by_role('button',name='Libro',exact=True).is_visible(),'modalità esame: consultazione del libro disattivata per impostazione predefinita')
    ok(pg.evaluate("Stato.tutti('quizsessione')[0].stato.P[0].consultataFonte===true"),'consultazione prima della risposta conservata anche dopo reload e cambio modalità')
    pg.click('[data-az="modo"]');pg.click('[data-cert="3"]')
    pg.evaluate("()=>{window.passiRipasso=0;const originale=Ripassi.registra;Ripassi.registra=(...a)=>{window.passiRipasso++;return originale(...a)};Stato.salva({id:'dom-book',type:'domanda',updatedAt:0,schedaId:'C-3.1.1-1',titolo:'Somma',q:'Quanto vale 40 + 2?',giusta:'42',volte:1,giuste:0,ultima:'2026-11-26',esito:'sbagliata'},true);}")
    pg.fill('#qz-ans','42');pg.locator('.qz-fill button[type=submit]').click();pg.click('[data-az="avanti"]')
    pg.wait_for_function("() => (Stato.tutti('quizesito').some(r=>r.id.startsWith('qfine-')))")
    ok(pg.evaluate("!Stato.prendi('sq-lib-q') && !Stato.tutti('memoria').some(r=>r.id.startsWith('mem-con-')) && passiRipasso===0 && Studio.prog('C-3.1.1-1')?.punteggio===undefined"),'risposta con libro: niente avanzamento FSRS, padronanza o punteggio della scheda')
    ok(pg.locator('.qz-consultazione').count()==1 and pg.locator('.qz-solido').count()==0,'riepilogo distingue la consultazione e non dichiara tutto solido')
    ok(pg.evaluate("Stato.tutti('quizesito')[0].risultato?.dettagli[0].consultataFonte===true"),'esito conserva la consultazione per distinguere la prova assistita')
    ok(pg.evaluate("Stato.prendi('dom-book').esito==='sbagliata' && Stato.prendi('dom-book').giuste===0"),'risposta con libro non risolve un errore precedente')
    pulito=b.new_context(bypass_csp=True);pulito.add_init_script("localStorage.setItem('imc-quiz-strumenti','1')");pn=pulito.new_page();pn.goto(URL);pn.wait_for_selector('.tabbar');pn.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pn.evaluate("""async()=>{Banca.scheda=async()=>({domande:[{id:'no-book',sk:'C-3.1.1-1',t:'fill',lv:'Completamento',q:'40 + 2?',a:['42'],show:'42',e:'42.',concetto:'Somma'}],immagini:{},fonte:'banca',focus:'Somma'});const t=trovaScheda('C-3.1.1-1');await QuizApp.apri(t.pk,t.m,t.micro,t.s);}""")
    pn.get_by_role('button',name='Libro',exact=True).click();pn.get_by_label('Scegli il PDF da studiare').wait_for()
    ok(pn.evaluate("!Stato.tutti('quizsessione')[0].stato.P[0].consultataFonte"),'aprire il selettore senza visualizzare un PDF non segna una consultazione')
    pn.get_by_role('button',name='Chiudi libro',exact=True).click();pn.click('[data-cert="3"]');pn.fill('#qz-ans','42');pn.locator('.qz-fill button[type=submit]').click();pn.click('[data-az="avanti"]')
    pn.wait_for_function("() => (Stato.tutti('quizesito').some(r=>r.id.startsWith('qfine-')))")
    ok(pn.evaluate("!!Stato.prendi('sq-no-book') && Stato.tutti('memoria').some(r=>r.id.startsWith('mem-con-')) && Studio.prog('C-3.1.1-1')?.punteggio===100"),'controllo senza libro: statistiche, padronanza e punteggio continuano ad aggiornarsi')
    b.close()
srv.shutdown()
if err:print('\n'.join('FAIL '+e for e in err));raise SystemExit(1)
print('TUTTO OK')
