# Sessione locale: pausa/ripresa dopo reload, esclusione senza padronanza, ricomposizione e singola sostituzione.
# Solo l'istantanea delle alternative è sintetica; persistenza, timer, controlli e transizioni sono quelli dell'app.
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
    pg.clock.pause_at('2026-11-27T12:00:01Z')
    pg.goto(URL);pg.wait_for_selector('.tabbar');pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate("""async()=>{
      await caricaMotoreStudio();
      for(const r of Stato.tutti('sessioneora'))Stato.elimina(r.id);
      Stato.salva({id:'sor-prova',type:'sessioneora',updatedAt:0,inizio:Date.now(),minuti:50,obiettivo:'ordinaria',pref:{quiz:true,carte:true,appunti:true},voci:[
        {tipo:'scheda',id:'C-3.1.1-1',scelta:'a',titolo:'Quiz A',sotto:'Verifica',metodo:'quiz',livello:2,min:10},
        {tipo:'scheda',id:'C-3.1.1-2',scelta:'b',titolo:'Fonte B',sotto:'Leggi',metodo:'fonte',livello:5,min:20}]},true);
      Timer.avvia({titolo:'Studia ora · prova',durata:50,sessioneOra:'sor-prova'});StudiaOraUI.sessione();
    }""")
    pg.get_by_role('button',name='Quiz A',exact=True).click()
    pg.get_by_role('button',name='Inizia a studiare',exact=True).wait_for();pg.keyboard.press('Escape')
    pg.get_by_role('button',name='Sessione in ',exact=False).click()
    pg.clock.fast_forward(60000)
    pg.get_by_role('button',name='Pausa sessione',exact=True).click()
    pg.get_by_text('Sessione in pausa',exact=True).wait_for()
    pg.clock.fast_forward(120000)
    ok(pg.evaluate("StudiaOra.leggi().voci[0].sec") == 60,'pausa: registrati soltanto 60 secondi attivi')
    ok(pg.evaluate('Timer.inPausa()'),'anche il timer collegato è in pausa')
    pg.reload();pg.wait_for_selector('.tabbar')
    pg.get_by_role('button',name='Sessione in ',exact=False).click()
    pg.get_by_role('button',name='Riprendi sessione',exact=True).click()
    pg.clock.fast_forward(60000)
    pg.get_by_text('Mostra attività',exact=False).click()
    pg.locator('.foglio .spunta').first.click()
    pg.get_by_text('Salvato',exact=True).wait_for()
    ok(pg.evaluate('StudiaOra.leggi().voci[0].sec')==120,'dopo reload e ripresa: 120 secondi attivi, senza i due minuti di pausa')
    pg.get_by_text('Modifica una sola attività',exact=True).click()
    pg.get_by_role('button',name='Già studiato',exact=True).click()
    pg.get_by_label('Motivo dell’esclusione').fill('Già letto sul manuale ieri')
    pg.get_by_role('button',name='Escludi attività',exact=True).click()
    ok(pg.evaluate("StudiaOra.leggi().voci[1].esclusa === 'Già letto sul manuale ieri' && !StudiaOra.leggi().voci[1].fatto"),'esclusione motivata conservata, senza falsa attività completata')
    pg.evaluate("""()=>{StudiaOra.candidati=()=>[
      {id:'c',livello:1,ind:1,metodo:'quiz',min:4,motivo:'errore sicuro',voce:{tipo:'quiz',id:'c',titolo:'Urgente C',sotto:'',min:4}},
      {id:'d',livello:2,ind:1,metodo:'carte',min:4,motivo:'ripasso scaduto',voce:{tipo:'carte',id:'d',titolo:'Ripasso D',sotto:'',min:4}},
      {id:'e',livello:6,ind:1,metodo:'quiz',min:3,motivo:'consolidamento',voce:{tipo:'quiz',id:'e',titolo:'Alternativa E',sotto:'',min:3}}];}""")
    pg.get_by_role('button',name='Riduci il tempo',exact=True).click()
    pg.get_by_label('Tempo rimanente in minuti').fill('10')
    pg.get_by_role('button',name='Ricomponi la parte rimanente',exact=True).click()
    pg.get_by_text('Salvato',exact=True).wait_for()
    ok(pg.evaluate("StudiaOra.leggi().voci.filter(v=>!v.fatto&&!v.esclusa).map(v=>v.scelta).join(',')")=='c,d','la riduzione sceglie C e D per priorità senza rifare A o includere B')
    # U-201 (09/12): aperto una volta, «Modifica una sola attività» resta aperto dopo esclusione e riduzione (prima si richiudeva)
    ok(pg.locator('details',has_text='Modifica una sola attività').last.evaluate('d=>d.open'),'U-201: il pannello «Modifica una sola attività» resta aperto dopo il ridisegno')
    pg.get_by_role('button',name='Sostituisci attività',exact=True).click()
    pg.evaluate("() => {window.sessioneDBPrima=DB.salva;DB.salva=rs=>rs.some(r=>r.type==='sessioneora')?Promise.reject(Error('guasto sessione simulato')):window.sessioneDBPrima(rs);}")
    pg.get_by_role('button',name='Usa Alternativa E',exact=True).click()
    pg.get_by_role('dialog',name='Sessione in corso',exact=True).get_by_text('Non salvato · riprova',exact=True).wait_for()
    ok(pg.get_by_role('dialog',name='Sostituisci attività',exact=True).is_visible(),'salvataggio fallito: la modifica resta aperta e non mostra un falso successo')
    pg.evaluate('() => {DB.salva=window.sessioneDBPrima;}')
    pg.get_by_role('button',name='Usa Alternativa E',exact=True).click()
    pg.get_by_text('Salvato',exact=True).wait_for()
    ok(pg.evaluate("StudiaOra.leggi().voci.filter(v=>!v.fatto&&!v.esclusa).map(v=>v.scelta).join(',')")=='e,d','una sola sostituzione: D e le attività precedenti restano intatte')
    pg.get_by_role('button',name='Riduci il tempo',exact=True).click()
    riduci = pg.get_by_role('dialog',name='Riduci il tempo',exact=True)
    riduci.get_by_role('button',name='Scegli metodi',exact=True).click()
    riduci.get_by_role('button',name='Quiz',exact=True).click()
    riduci.get_by_role('button',name='Appunti',exact=True).click()
    riduci.get_by_role('button',name='Ricomponi la parte rimanente',exact=True).click()
    pg.get_by_text('Salvato',exact=True).wait_for()
    ok(pg.evaluate("""() => { const s=StudiaOra.leggi(); return s.pref.solo && !s.pref.quiz
      && s.voci.filter(v=>!v.fatto&&!v.esclusa).map(v=>v.scelta).join(',')==='d'
      && s.voci[0].fatto && s.voci[0].sec===120 && !!s.voci[1].esclusa; }"""),
       'fase 6: cambio di metodo in corso conserva attività concluse, tempi e motivi di esclusione')
    for w in [360,768,1280]:
        pg.set_viewport_size({'width':w,'height':900});ok(pg.evaluate('document.documentElement.scrollWidth<=innerWidth'),'nessuno sforamento a %d px'%w)
    # U-201: due attività con lo stesso titolo si distinguono nel selettore
    pg.evaluate("""()=>{const s=StudiaOra.leggi();s.voci.push({tipo:'quiz',id:'u201a',scelta:'u201a',titolo:'Quiz',sotto:'1.2 Il nucleo',metodo:'quiz',livello:3,min:3},
      {tipo:'quiz',id:'u201b',scelta:'u201b',titolo:'Quiz',sotto:'2.1 Replicazione',metodo:'quiz',livello:3,min:3});Stato.salva(s);disegna();}""")
    pg.get_by_label('Attività da modificare').wait_for(state='attached')
    opz=pg.evaluate("()=>[...document.querySelector('[aria-label=\"Attività da modificare\"]').options].map(o=>o.textContent)")
    ok('Quiz · 1.2 Il nucleo' in opz and 'Quiz · 2.1 Replicazione' in opz and 'Ripasso D' in opz,'U-201: titoli uguali distinti dal sottoparagrafo, gli altri invariati (%s)'%opz)
    pg.evaluate("() => {DB.salva=rs=>rs.some(r=>r.type==='sessioneora')?Promise.reject(Error('guasto chiusura simulato')):window.sessioneDBPrima(rs);}")
    pg.get_by_role('button',name='Termina',exact=True).click()
    pg.get_by_role('button',name='Riprova salvataggio',exact=True).wait_for()
    ok(pg.get_by_role('dialog',name='Sessione in corso',exact=True).is_visible(),'chiusura non salvata: rimane il controllo di riprova')
    pg.evaluate('() => {DB.salva=window.sessioneDBPrima;}')
    pg.get_by_role('button',name='Riprova salvataggio',exact=True).click()
    ok(pg.evaluate('!StudiaOra.leggi() && !Timer.attivo()'),'terminare chiude la sessione e il suo timer')
    browser.close()
srv.shutdown()
if err:print('\n'.join('FAIL '+e for e in err));raise SystemExit(1)
print('TUTTO OK')
