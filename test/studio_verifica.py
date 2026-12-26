# Fonte vera, revisione esplicita, diagnostica non valutativa e generazione del solo deficit nella coda reale.
import os,http.server,threading,functools,tempfile
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa
from mock_cervello import MOCK_CERVELLO   # 04/12 B3: la coda genera con il cervello (5 opzioni, revisore cieco)
QUI=os.path.dirname(os.path.abspath(__file__))
http.server.SimpleHTTPRequestHandler.protocol_version='HTTP/1.1'
srv, _ = servi(os.environ.get('IMC_TEST_DIST',os.path.join(QUI,'..','dist')))
srv.RequestHandlerClass.log_message=lambda *a:None
URL='http://127.0.0.1:%d/index.html'%srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
src=open(os.path.join(QUI,'v063_centro.py'),encoding='utf8').read();codice=src[src.index('def pdf_libro'):src.index('PDF = os.path')]
codice=codice.replace('Capitolo: la glicolisi e il bilancio energetico.','Il risultato di 40 + 2 e 42. Questa somma ha risultato 42.')
# Pagina 5: griglia di tabella, formula testuale e figura vettoriale senza descrizione incorporata.
codice=codice.replace('        cid = add', '''        if i == 5:
            stream += '\\nq 0 G 60 600 180 54 re S 60 627 m 240 627 l S 150 600 m 150 654 l S Q'
            for x, y, cella in [(70,637,'Addendo'), (158,637,'Valore'), (70,609,'Secondo'), (158,609,'2'), (60,573,'40 + 2 = 42')]:
                stream += '\\nBT /F1 11 Tf %d %d Td (%s) Tj ET' % (x, y, cella)
            stream += '\\nq 0 0 1 rg 300 600 m 380 600 l 340 690 l h f Q'
        cid = add''')
ns={};exec(codice,ns);PDF=os.path.join(tempfile.mkdtemp(),'Manuale.pdf');ns['pdf_libro'](PDF)
err=[]
def ok(c,m):
    print(('  ok  ' if c else ' FAIL ')+m)
    if not c:err.append(m)
BANK="""()=>{Banca.scheda=async()=>({domande:Banca.applica([{id:'q-studio',sk:'C-3.1.1-1',t:'fill',lv:'Completamento',q:'Quanto vale 40 + 2?',a:['42'],show:'42',e:'La somma ha risultato 42.',concetto:'Somma',sourceRef:{libro:'Manuale',pagina:'1'}}],'C-3.1.1-1'),immagini:{},fonte:'banca',focus:'Somma'});}"""
def apri(pg):
    pg.evaluate(BANK);pg.evaluate("()=>{const t=trovaScheda('C-3.1.1-1');apriScheda(t.pk,t.m,t.micro,t.s);}")
    pg.get_by_role('button',name='Inizia a studiare',exact=True).click()
def revisione(pg,n):
    # 25/12: si tocca l'inizio della riga, non il centro. «Conferma» ha appena chiuso il foglio e, senza l'avviso «modifica non salvata» che lo sposta (tardi, a macchina carica), stava 5 px più su:
    # due tocchi in 500 ms nello stesso punto sono un doppio tocco, e l'app scarta apposta il secondo (08-lungo.ts, A-8)
    pg.locator('.visore details').filter(has=pg.get_by_role('button',name='Rivedi domanda '+str(n),exact=True,include_hidden=True)).locator('summary').first.click(position={'x':10,'y':10})
    pg.get_by_role('button',name='Rivedi domanda '+str(n),exact=True).click()
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(bypass_csp=True,viewport={'width':360,'height':900});pg.on('pageerror',lambda e:err.append(str(e)))
    pg.goto(URL);pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1') && Studio.pkPiani().some(p=>p.giorni.some(g=>g.voci.some(v=>v.k==='C3.1'))))")
    pg.evaluate(BANK)
    titolo=pg.evaluate("""()=>{
      const p=Studio.pkPiani().find(p=>p.giorni.some(g=>g.voci.some(v=>v.k==='C3.1')));
      UI.studioPiano=p.id;UI.studioVista='piano';vai('studio');return p.giorni.flatMap(g=>g.voci).find(v=>v.k==='C3.1').t;
    }""")
    pg.get_by_role('button',name='Azioni: '+titolo,exact=True).first.click()   # U-056: «Studia» è nel ⋯ della riga
    pg.locator('.tendina-menu').get_by_role('menuitem',name='Studia',exact=True).click()
    pg.get_by_label('Scheda da studiare').select_option('0')
    pg.get_by_role('button',name='Inizia a studiare',exact=True).click()
    pg.get_by_label('Scegli il PDF da studiare').set_input_files(PDF);pg.get_by_label('Intervalli di pagine del PDF',exact=True).fill('5')
    pg.get_by_role('button',name='Controlla queste pagine',exact=True).click()
    pg.get_by_role('button',name='Conferma queste pagine',exact=True).wait_for()
    preview=pg.get_by_text('Addendo', exact=False).first.inner_text()
    ok(all(s in preview for s in ['Addendo','Valore','Secondo','40 + 2 = 42']), 'J7: estrazione reale di formula e celle della tabella prima del quiz')
    ok(pg.get_by_role('button',name='Verifica quello che hai studiato',exact=True).count()==0, 'K4: l’anteprima richiede conferma prima di aprire la verifica')
    pg.get_by_role('button',name='Conferma queste pagine',exact=True).click()
    pg.get_by_label('Pagina PDF corrente').wait_for()
    ok(pg.locator('.fonti-documento canvas').evaluate('''c => {
      const [r,g,b] = c.getContext('2d').getImageData(Math.floor(c.width*340/595),Math.floor(c.height*(842-635)/842),1,1).data;
      return r < 30 && g < 30 && b > 200;
    }'''), 'J7: la figura reale compare sul PDF visivo prima di avviare una verifica')
    pg.get_by_role('button',name='Verifica quello che hai studiato',exact=True).click()
    btn=pg.get_by_role('button',name='Inizia la verifica con domande controllate',exact=True);btn.wait_for()
    ok(not btn.is_enabled(),'domanda della banca senza prova: non misura la padronanza come se fosse verificata')
    # U-190 (09/12): «Riprendi generazione locale» solo con un lavoro da riprendere; minuti e domande per concetto entro i limiti
    ok(pg.get_by_role('button',name='Riprendi generazione locale',exact=True).count()==0,'U-190: nessun lavoro, nessun «Riprendi generazione locale»')
    mi=pg.get_by_label('Minuti per la verifica',exact=True);dc=pg.get_by_label('Domande per concetto',exact=True)
    mi.fill('0');mi.dispatch_event('change');dc.fill('-3');dc.dispatch_event('change')
    ok(mi.input_value()=='1' and dc.input_value()=='1','U-190: minuti 0 e domande −3 diventano 1 e 1 (%s, %s)'%(mi.input_value(),dc.input_value()))
    mi.fill('900');mi.dispatch_event('change');dc.fill('40');dc.dispatch_event('change')
    ok(mi.input_value()=='180' and dc.input_value()=='10','U-190: 900 minuti e 40 domande diventano 180 e 10 (%s, %s)'%(mi.input_value(),dc.input_value()))
    mi.fill('15');mi.dispatch_event('change');dc.fill('3');dc.dispatch_event('change')
    pg.get_by_role('button',name='Diagnostica senza avanzare la padronanza',exact=True).click();pg.click('[data-cert="3"]');pg.fill('#qz-ans','42');pg.locator('.qz-fill button[type=submit]').click()
    pg.evaluate('()=>Stato.scritto()');pg.reload();pg.wait_for_selector('.tabbar');pg.get_by_role('button',name='Riprendi quiz',exact=False).click()
    pg.click('[data-az="avanti"]')
    ok(pg.evaluate("!Stato.prendi('sq-q-studio') && !Stato.tutti('quizesito').length && !Stato.tutti('memoria').some(r=>r.id.startsWith('mem-con-'))"),'diagnostica ripresa dopo reload: nessuna statistica autonoma, padronanza o esito valutativo')
    pg.get_by_role('button',name='Chiudi',exact=True).click();apri(pg);pg.get_by_role('button',name='Verifica quello che hai studiato',exact=True).click()
    pg.get_by_label('Domande per concetto',exact=True).fill('1');revisione(pg,1)
    pg.get_by_role('button',name='Conferma verifica della domanda',exact=True).click()
    ok(pg.get_by_text('Conferma esplicitamente la verifica',exact=False).is_visible(),'nessuna autoapprovazione senza revisione scientifica esplicita')
    pg.get_by_label('Confermo la revisione scientifica',exact=True).check();pg.get_by_label('Estratto di supporto',exact=True).fill('Questo passaggio non esiste nella pagina del manuale.')
    pg.get_by_role('button',name='Conferma verifica della domanda',exact=True).click()
    ok(pg.get_by_text('L’estratto di supporto non risulta',exact=False).is_visible(),'estratto inventato rifiutato anche dopo la conferma manuale')
    pg.get_by_label('Estratto di supporto',exact=True).fill('Il risultato di 40 + 2 e 42. Questa somma ha risultato 42.')
    pg.get_by_label('Richiede verifica del calcolo',exact=True).check();pg.get_by_label('Espressione da verificare',exact=True).fill('40+2');pg.get_by_label('Risultato numerico atteso',exact=True).fill('41');pg.get_by_label('Ho controllato le unità',exact=True).check()
    pg.get_by_role('button',name='Conferma verifica della domanda',exact=True).click()
    ok(pg.get_by_text('Controlla espressione',exact=False).is_visible(),'risultato numerico incompatibile rifiutato dal calcolatore locale')
    pg.get_by_label('Risultato numerico atteso',exact=True).fill('42');pg.get_by_role('button',name='Conferma verifica della domanda',exact=True).click()
    pg.wait_for_function("() => (Array.from(document.querySelectorAll('button')).some(b=>b.textContent==='Inizia la verifica con domande controllate' && !b.disabled))")
    ok(pg.get_by_role('button',name='Inizia la verifica con domande controllate',exact=True).is_enabled(),'revisione valida riusa la domanda esistente nella stessa banca')
    ok(pg.evaluate("!!Stato.prendi('mq-q-studio').campi.verificaStudio && Stato.prendi('mq-q-studio').campi.sourceRef.versione===Stato.tutti('libro')[0].pdf[0].versione"),'prova e citazione conservano la versione reale della fonte')
    pg.get_by_label('Domande per concetto',exact=True).fill('3')
    pg.evaluate(MOCK_CERVELLO)
    pg.evaluate("""async()=>{await caricaStrumentiQuiz();window.chiamateStudio=[];
      IA.pianificaBudgetCaratteri=async()=>({caratteri:16000});
      // 04/12 B3: la coda genera con il cervello; «chiamateStudio» registra le sole richieste di scrittura
      const cervello=mockCervello({prov:'simulato',modello:'locale'});
      IA.chiedi=async(ms,fase,o)=>{if(!ms[0].content.includes('revisore'))chiamateStudio.push(ms);return cervello(ms,o);};
      await CodaQuiz.aggiungi(CodaQuiz.accountAttuale(),{tipo:'testo',id:'lavoro-da-non-eseguire',versione:'1'},{quantita:1},Date.now()-1000);
    }""")
    pg.get_by_role('button',name='Genera solo il deficit',exact=True).click()
    try:pg.wait_for_function("() => (chiamateStudio.length===1 && document.body.innerText.includes('Candidati conservati.'))")
    except Exception:
        print('DIAGNOSI',pg.evaluate("async()=>({chiamate:chiamateStudio.length,testo:document.body.innerText.slice(-1800),lavori:(await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l=>({stato:l.stato,spec:l.specifica,revisioni:l.revisioni?.map(r=>({stato:r.stato,motivi:r.motivi}))}))})"));raise
    ok(pg.evaluate("chiamateStudio[0].some(m=>m.content.includes('Scrivi 2 domande a risposta multipla'))"),'una sola richiesta al router, per le due domande mancanti invece di rigenerare la banca')
    ok(pg.evaluate("Stato.tutti('modq').length===1 && !Stato.tutti('memoria').some(r=>r.id.startsWith('mem-con-'))"),'candidati generati non entrano automaticamente nella banca né nella padronanza')
    r=pg.evaluate("async()=>{const ls=await CodaQuiz.lista(CodaQuiz.accountAttuale()),s=ls.find(l=>l.specifica.studioVerifica);return {stretto:s.risultati.length===0 && s.revisioni.length===2,altro:ls.find(l=>l.sorgente.id==='lavoro-da-non-eseguire').stato};}")
    ok(r['stretto'] and r['altro']=='in_coda','formato valido resta in revisione scientifica; altro lavoro della coda intatto')
    pg.get_by_role('button',name='Genera solo il deficit',exact=True).click()
    pg.wait_for_function("() => (Array.from(document.querySelectorAll('button')).some(b=>b.textContent==='Genera solo il deficit' && !b.disabled))")
    ok(pg.evaluate('chiamateStudio.length')==1,'secondo comando riusa i candidati pendenti senza nuovo consumo')
    ok(pg.get_by_role('button',name='Riprendi generazione locale',exact=True).count()==1,'U-190: con un lavoro della verifica «Riprendi generazione locale» c’è')
    pg.evaluate('()=>Stato.scritto()');pg.reload();pg.wait_for_selector('.tabbar');apri(pg)
    pg.get_by_role('button',name='Verifica quello che hai studiato',exact=True).click()
    pg.get_by_label('Domande per concetto',exact=True).fill('3')
    pg.wait_for_function("() => (document.body.innerText.includes('3. '))")
    ok(pg.locator('.visore details').count()==3,'reload recupera i due candidati dalla coda e la domanda già controllata')
    pg.evaluate("()=>{window.chiamateStudio=[];IA.chiedi=async()=>{chiamateStudio.push('vietata');throw Error('Nessuna AI prevista');};}")
    for n in [2,3]:
        revisione(pg,n);pg.get_by_label('Confermo la revisione scientifica',exact=True).check()
        if n==2:
            pg.evaluate("()=>{const l=Stato.tutti('libro').find(l=>l.verificheStudio);window.libroStudio=structuredClone(l);Stato.salva({...l,pdf:l.pdf.map(f=>({...f,versione:'altra-edizione'}))},true);}")
            pg.get_by_role('button',name='Conferma verifica della domanda',exact=True).click()
            ok(pg.get_by_text('La fonte è cambiata:',exact=False).is_visible(),'fonte cambiata durante la revisione: nessuna conferma della domanda')
            pg.evaluate('()=>Stato.salva(libroStudio,true)')
            pg.evaluate("()=>{window.accountStudio=localStorage.getItem('imc-email');localStorage.setItem('imc-email','account-test-studio');}")
            pg.get_by_role('button',name='Conferma verifica della domanda',exact=True).click()
            ok(pg.get_by_text('Vista chiusa o account cambiato.',exact=True).is_visible(),'account cambiato durante la revisione: salvataggio bloccato')
            pg.evaluate("()=>{if(accountStudio===null)localStorage.removeItem('imc-email');else localStorage.setItem('imc-email',accountStudio);}")
            pg.evaluate("()=>{window.salvaDBStudio=DB.salva;DB.salva=async()=>{throw Error('salvataggio studio simulato');};}")
            pg.get_by_role('button',name='Conferma verifica della domanda',exact=True).click()
            ok(pg.get_by_text('salvataggio studio simulato',exact=True).is_visible(),'errore di salvataggio esplicito, revisione aperta e ritentabile')
            pg.evaluate('()=>{DB.salva=salvaDBStudio;}')
        pg.get_by_role('button',name='Conferma verifica della domanda',exact=True).click()
        pg.get_by_text('Verifica manuale salvata nella stessa banca.',exact=True).wait_for()
    ok(pg.evaluate("Stato.tutti('modq').filter(r=>r.nuova && r.campi.verificaStudio).length===2"),'solo la conferma manuale aggiunge le nuove domande complete alla banca')
    ok(pg.evaluate("""()=>{const q=Stato.tutti('modq').filter(r=>r.campi?.verificaStudio),l=Stato.tutti('libro')[0];
      return q.length===3 && q.every(r=>{const f=r.campi.sourceRef;return f.libro===l.nome && f.file===l.pdf[0].nome && f.versione===l.pdf[0].versione && f.pagina==='5' && f.numerazione==='pdf';});}"""),
       'A101: citazione storica confermata manualmente e due nuove citazioni conservano file, versione e pagina PDF')
    pg.evaluate('()=>Stato.scritto()');pg.reload();pg.wait_for_selector('.tabbar');apri(pg)
    pg.get_by_role('button',name='Verifica quello che hai studiato',exact=True).click()
    pg.get_by_label('Domande per concetto',exact=True).fill('3')
    pg.wait_for_function("() => (document.body.innerText.includes('3 domande riusabili'))")
    ok(pg.locator('.visore details').count()==3,'revisioni e nuove domande persistono senza duplicati dopo reload')
    for w in [360,768,1280]:
        pg.set_viewport_size({'width':w,'height':900})
        ok(attesa(lambda: pg.wait_for_function('() => (document.documentElement.scrollWidth<=innerWidth)',timeout=5000)),'revisione e copertura senza scorrimento orizzontale a %d px'%w)
        ok(pg.locator('.visore .bottoni .btn').evaluate_all('(bs)=>bs.every(b=>b.scrollWidth<=b.clientWidth+1)'),'testo dei pulsanti interamente leggibile a %d px'%w)
    pg.get_by_role('button',name='Inizia la verifica con domande controllate',exact=True).click()
    pg.wait_for_function("() => (Stato.tutti('quizsessione').some(r=>r.info?.verifica && !r.info.diagnostica))")
    ok(pg.evaluate("Stato.tutti('quizsessione').some(r=>r.info?.verifica && r.dati.domande.length===3 && !r.info.diagnostica)"),'avvio finale delle tre domande controllate con checkpoint valutativo')
    for _ in range(3):
        if pg.locator('[data-cert="3"]').count(): pg.click('[data-cert="3"]')
        if pg.locator('#qz-ans').count():
            pg.fill('#qz-ans','41');pg.locator('.qz-fill button[type=submit]').click()
        else:
            pg.locator('.qz-opz-b').first.click()
        pg.click('[data-az="avanti"]')
    pg.get_by_role('button',name='Rifai solo gli errori',exact=True).click()
    ok('ripasso errori' in pg.locator('.qz-stat').inner_text(), 'K1: dalla casella del piano a PDF, verifica controllata e ripasso nel quiz')
    pg.get_by_role('button',name='Chiudi',exact=True).click();apri(pg)
    pg.evaluate("()=>{TestoPdf.pagina=async()=> 'Testo corto';}")
    pg.get_by_role('button',name='Verifica quello che hai studiato',exact=True).click()
    pg.get_by_text('Fonte incompleta: controlla il PDF',exact=False).wait_for()
    ok(not pg.get_by_role('button',name='Genera solo il deficit',exact=True).is_enabled(),'estrazione incompleta dichiarata e generazione bloccata prima del consumo')
    b.close()
srv.shutdown()
if err:print('\n'.join('FAIL '+e for e in err));raise SystemExit(1)
print('TUTTO OK')
