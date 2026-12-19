# Pausa prevista e richiamo finale restano distinti dal tempo di studio e dalla padronanza.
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
    b=p.chromium.launch();ctx=b.new_context(bypass_csp=True,viewport={'width':360,'height':800});pg=ctx.new_page()
    pg.on('pageerror',lambda e:err.append(str(e)));pg.clock.install(time='2026-11-27T12:00:00Z');pg.clock.pause_at('2026-11-27T12:00:01Z')
    pg.goto(URL);pg.wait_for_selector('.tabbar')
    pg.evaluate("""async()=>{await caricaMotoreStudio();for(const r of Stato.tutti('sessioneora'))Stato.elimina(r.id);
      Stato.salva({id:'sor-metodi',type:'sessioneora',updatedAt:0,inizio:Date.now(),minuti:15,obiettivo:'ordinaria',voci:[
        {tipo:'scheda',scelta:'studio',titolo:'Studio preparatorio',sotto:'Leggi',min:5,fatto:true},
        {tipo:'pausa',scelta:'pausa',titolo:'Pausa programmata',sotto:'Alzati',min:5},
        {tipo:'richiamo',scelta:'richiamo',titolo:'Richiamo finale',sotto:'Tre idee senza guardare',min:5,metodo:'richiamo'}]},true);
      Timer.avvia({titolo:'Studia ora',durata:15,sessioneOra:'sor-metodi'});StudiaOraUI.sessione();}""")
    barra=pg.get_by_role('progressbar',name='Attività completate')
    ok(barra.get_attribute('aria-valuenow')=='1' and barra.get_attribute('aria-valuemax')=='3'
       and barra.locator('.segmento-studio.completato').count()==1
       # U-152: al posto delle lettere P/R la pausa ha l'icona della tazza e il richiamo quella del cervello
       and pg.evaluate("""()=>{const s=c=>document.querySelector('[role=progressbar] .'+c+' .ico')?.innerHTML;
         return s('segmento-pausa')===icona('tazza',18).innerHTML && s('segmento-richiamo')===icona('cervello',18).innerHTML;}"""),
       'A61: avanzamento con tre segmenti distinti e valore accessibile')
    for w in (360,768,1280):
        pg.set_viewport_size({'width':w,'height':800})
        ok(barra.is_visible() and pg.evaluate('document.documentElement.scrollWidth<=innerWidth'), 'barra utilizzabile a %d px'%w)
    pg.get_by_role('button',name='Pausa programmata',exact=True).click()
    pg.wait_for_function('() => (Timer.inPausa())')
    ok(pg.evaluate('Timer.inPausa()'),'la pausa prevista usa il timer di pausa, non il timer di studio')
    pg.clock.fast_forward(300000)
    pg.wait_for_function("() => (Stato.prendi('sor-metodi').voci[1].fatto === true)",timeout=5000)
    ok(pg.evaluate("Stato.tutti('sessione').reduce((n,r)=>n+r.minuti,0)")==0,'cinque minuti di pausa non diventano minuti studiati')
    pg.get_by_role('button',name='Sessione in ',exact=False).click();pg.get_by_role('button',name='Richiamo finale',exact=True).click()
    pg.get_by_role('textbox',name='Testo del richiamo finale',exact=True).fill('Tre idee senza guardare: ATP, energia, trasporto.')
    pg.evaluate('() => Stato.scritto()');pg.reload();pg.wait_for_selector('.tabbar')
    pg.get_by_role('button',name='Sessione in ',exact=False).click();pg.get_by_role('button',name='Richiamo finale',exact=True).click()
    ok(pg.get_by_role('textbox',name='Testo del richiamo finale',exact=True).input_value().startswith('Tre idee'),'il richiamo scritto riprende dopo reload')
    ok(pg.evaluate("Stato.tutti('memoria').filter(r=>r.id.startsWith('mem-con-')).length")==0,'scrivere il richiamo non certifica padronanza')
    pg.clock.fast_forward(60000);pg.get_by_role('button',name='Concludi richiamo',exact=True).click()
    pg.wait_for_function("() => (Stato.prendi('sor-metodi').voci[2].fatto === true)")
    ok(pg.evaluate("Stato.prendi('sor-metodi').voci[2].sec")==60,'il tempo attivo del richiamo è separato dalla pausa')
    b.close()
srv.shutdown()
if err:print('\n'.join('FAIL '+e for e in err));raise SystemExit(1)
print('TUTTO OK')
