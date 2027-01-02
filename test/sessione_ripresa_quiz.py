# Sessione -> quiz -> bozza -> reload/pausa -> stesso tentativo -> esito unico -> annullo selettivo.
# Banca esterna sostituita con due domande sintetiche; motore, checkpoint, transazioni e consolidamento reali.
import os,http.server,threading,functools
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
QUI=os.path.dirname(os.path.abspath(__file__))
http.server.SimpleHTTPRequestHandler.protocol_version='HTTP/1.1'
srv, _ = servi(os.path.join(QUI,'..','dist'))
srv.RequestHandlerClass.log_message=lambda *a:None
URL='http://127.0.0.1:%d/index.html'%srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err=[]
def ok(c,m):
    print(('  ok  ' if c else ' FAIL ')+m)
    if not c:err.append(m)
with sync_playwright() as p:
    browser=p.chromium.launch();ctx=browser.new_context(bypass_csp=True,viewport={'width':360,'height':800})
    pg=ctx.new_page();pg.on('pageerror',lambda e:err.append(str(e)))
    pg.clock.install(time='2026-11-27T12:00:00Z')
    pg.goto(URL);pg.wait_for_selector('.tabbar');pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate("""async()=>{
      await caricaMotoreStudio();localStorage.setItem('imc-quiz-modo','esame');
      for(const r of Stato.tutti('sessioneora'))Stato.elimina(r.id);
      Banca.scheda=async()=>({domande:[
        {id:'link-1',sk:'C-3.1.1-1',t:'fill',lv:'Completamento',q:'Quanto vale 40 + 2?',a:['42'],show:'42',e:'Somma: 42.',concetto:'Somma'},
        {id:'link-2',sk:'C-3.1.1-1',t:'fill',lv:'Completamento',q:'Quanto vale 6 × 7?',a:['42'],show:'42',e:'Prodotto: 42.',concetto:'Prodotto'}],immagini:{},fonte:'banca',focus:'Somma; Prodotto'});
      Stato.salva({id:'sor-link',type:'sessioneora',updatedAt:0,inizio:Date.now(),minuti:25,obiettivo:'ordinaria',voci:[
        {tipo:'scheda',id:'C-3.1.1-1',scelta:'link',titolo:'Quiz collegato',sotto:'Verifica',metodo:'quiz',livello:2,min:10}]},true);
      Timer.avvia({titolo:'Studia ora · collegamento',durata:25,sessioneOra:'sor-link'});StudiaOraUI.sessione();
    }""")
    pg.get_by_role('button',name='Quiz collegato',exact=True).click()
    pg.get_by_role('button',name="Inizia il quiz",exact=True).click()  # U-073 I4
    pg.wait_for_selector('#qz-ans');pg.fill('#qz-ans','42');pg.locator('.qz-fill button[type=submit]').click()
    pg.click('[data-az="avanti"]');pg.fill('#qz-ans','bozza da riprendere')
    pg.evaluate('() => Stato.scritto()')
    sid=pg.evaluate("Stato.prendi('sor-link').voci[0].quizSessione")
    ok(isinstance(sid,str) and sid.startswith('qs-'),'tentativo collegato atomicamente all’attività')
    pg.reload();pg.wait_for_selector('.tabbar')
    pg.get_by_role('button',name='Sessione in ',exact=False).click()
    pg.get_by_role('button',name='Pausa sessione',exact=True).click();pg.get_by_text('Sessione in pausa',exact=True).wait_for()
    pg.get_by_role('button',name='Riprendi sessione',exact=True).click()
    pg.get_by_role('button',name='Quiz collegato',exact=True).click()
    pg.wait_for_selector('#qz-ans')
    ok(pg.input_value('#qz-ans')=='bozza da riprendere','la sessione riapre la seconda domanda con la bozza, senza creare un nuovo quiz')
    ok(pg.evaluate("Stato.tutti('quizsessione').filter(r=>!r.stato.finito).length")==1,'un solo tentativo aperto')
    pg.fill('#qz-ans','42');pg.locator('.qz-fill button[type=submit]').click();pg.click('[data-az="avanti"]')
    pg.wait_for_function("() => (Stato.prendi('sor-link').voci[0].fatto === true)")
    pg.evaluate('() => Stato.scritto()')
    ok(pg.evaluate("Stato.prendi('sor-link').voci[0].esitoQuiz")==sid,'solo l’esito completo chiude l’attività collegata')
    ok(pg.locator('#avvisi .avviso',has_text='Risposta registrata').count()==0,'dopo la consegna non resta un annullo della singola risposta ormai inattivo')
    prima=pg.evaluate("JSON.stringify([Stato.prendi('sor-link'),Stato.tutti('memoria')])")
    pg.evaluate("sid=>Cattura.salva('C-3.1.1-1',Stato.prendi('qes-'+sid+'-C-3.1.1-1').risultato,undefined,true)",sid)
    ok(pg.evaluate("JSON.stringify([Stato.prendi('sor-link'),Stato.tutti('memoria')])")==prima,'ripetere lo stesso esito non duplica completamento o padronanza')
    pg.locator('#avvisi .avviso',has_text='Salvato 100%').locator('button.avviso-azione', has_text='Annulla').click()
    pg.evaluate('() => Stato.scritto()')
    if pg.evaluate("Stato.prendi('sor-link').voci[0].fatto"):
        print('DIAGNOSI ANNULLO',pg.evaluate("sid=>({voce:Stato.prendi('sor-link').voci[0],esito:!!Stato.prendi('qes-'+sid+'-C-3.1.1-1'),fine:!!Stato.prendi('qfine-'+sid+'-C-3.1.1-1'),avvisi:[...document.querySelectorAll('#avvisi .avviso')].map(x=>x.dataset.testo)})",sid))
    pg.wait_for_function("() => (Stato.prendi('sor-link').voci[0].fatto === false)",timeout=5000)
    pg.evaluate('() => Stato.scritto()')
    ok(pg.evaluate("!Stato.prendi('sor-link').voci[0].esitoQuiz"),'annullare il risultato riapre soltanto l’attività del tentativo')
    browser.close()
srv.shutdown()
if err:print('\n'.join('FAIL '+e for e in err));raise SystemExit(1)
print('TUTTO OK')
