# Selezione atomica dei soli lavori del percorso lettura: non consuma altri lavori dell'account.
import os,http.server,threading,functools,json
from playwright.sync_api import sync_playwright
QUI=os.path.dirname(os.path.abspath(__file__))
http.server.SimpleHTTPRequestHandler.protocol_version='HTTP/1.1'
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=os.environ.get('IMC_TEST_DIST',os.path.join(QUI,'..','dist'))))
srv.RequestHandlerClass.log_message=lambda *a:None
threading.Thread(target=srv.serve_forever,daemon=True).start();URL='http://127.0.0.1:%d/index.html'%srv.server_address[1]
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(bypass_csp=True,service_workers='block');pg.goto(URL);pg.wait_for_selector('.tabbar')
    r=pg.evaluate("""async()=>{
      await caricaStrumentiQuiz();const a=CodaQuiz.accountAttuale(),t=Date.now(),owner='prova-studio';
      const prima=await CodaQuiz.aggiungi(a,{tipo:'testo',id:'altro-lavoro',versione:'1'},{quantita:1},t-2);
      const scelta=await CodaQuiz.aggiungi(a,{tipo:'testo',id:'lettura',versione:'1'},{quantita:1,studioVerifica:true},t-1);
      await CodaQuiz.acquisisciLease(a,owner,t,10000);
      const presa=await CodaQuiz.prossimo(a,owner,t,[scelta.id]);await CodaQuiz.rilasciaLease(a,owner);
      const lavori=await CodaQuiz.lista(a);
      return {giusta:presa.id===scelta.id,altraIntatta:lavori.find(l=>l.id===prima.id).stato==='in_coda'};
    }""")
    assert r['giusta'] and r['altraIntatta'],r
    print('  ok  scelta atomica limitata ai lavori richiesti, altra coda intatta, zero AI')
    r=pg.evaluate("""async()=>{
      const a=CodaQuiz.accountAttuale(),t=Date.now();let chiamate=0;
      const input={pagine:[{n:1,testo:'La somma di quaranta e due ha risultato quarantadue.'}],pagineVuote:0};
      const l=await CodaQuiz.aggiungi(a,{tipo:'testo',id:'studio-budget',versione:'1'},{quantita:1,studioVerifica:true},t,input);
      IA.pianificaBudgetCaratteri=async()=>null;IA.chiedi=async()=>{chiamate++;throw Error('429: provider indisponibili');};
      const budget=await CodaQuizRunner.avanza(a,'studio-budget',{soloLavori:[l.id],ora:()=>t});
      IA.pianificaBudgetCaratteri=async()=>({caratteri:16000});
      const provider=await CodaQuizRunner.avanza(a,'studio-budget',{soloLavori:[l.id],ora:()=>budget.prossimoTentativoIl});
      const altro=(await CodaQuiz.lista(a)).find(l=>l.sorgente.id==='altro-lavoro');
      return {budget:budget.esito,provider:provider.esito,stato:provider.lavoro.stato,retry:provider.prossimoTentativoIl>budget.prossimoTentativoIl,chiamate,altro:altro.stato};
    }""")
    assert r=={'budget':'rimandato','provider':'rimandato','stato':'in_coda','retry':True,'chiamate':1,'altro':'in_coda'},r
    pg.reload();pg.wait_for_selector('.tabbar')
    r=pg.evaluate("""async()=>{await caricaStrumentiQuiz();const l=(await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(l=>l.sorgente.id==='studio-budget');return l.stato==='in_coda' && !!l.prossimoTentativoIl && l.input.pagine.length===1;}""")
    assert r,'coda persa dopo reload'
    print('  ok  budget insufficiente senza consumo, 429 simulato, sorgente e retry persistenti dopo reload')

    # J11: la prima POST resta in volo. Chromium perde la rete prima di ricevere una risposta.
    invii = []
    domanda = {'tipo':'mcq', 'livello':1, 'domanda':'Quale valore completa il calcolo dopo il ripristino?',
               'opzioni':['42','40','2','44'], 'spiegazione':'La somma di quaranta e due ha risultato 42. [[Fonte, p. 1]]',
               'spiegazioneDistrattori':['Quaranta è il primo addendo.','Due è il secondo addendo.','Quarantaquattro non è la somma indicata.'],
               'distractorTypes':['confusione_termine','plausibile_generico','misconception'], 'erroreTipico':'Scambiare somma con addendo', 'fonte':'Pagina 1'}
    intestazioni = {'access-control-allow-origin':'*','access-control-allow-methods':'GET,POST,OPTIONS',
                    'access-control-allow-headers':'authorization,content-type'}

    def provider(route):
        if route.request.method == 'OPTIONS':
            route.fulfill(status=204, headers=intestazioni)
        elif route.request.url.endswith('/models'):
            route.fulfill(headers=intestazioni, json={'data':[{'id':'openai/gpt-oss-120b'},{'id':'openai/gpt-oss-20b'}]})
        else:
            invii.append(route)
            if len(invii) > 1:
                risposta = json.dumps({'formato':'quiz-v4','quiz':[domanda]})
                route.fulfill(headers=intestazioni, json={'choices':[{'message': {'content':risposta},'finish_reason':'stop'}]})

    pg.context.route('https://api.groq.com/**', provider)
    lavoro = pg.evaluate("""async () => {
      IA.impostaChiave('groq','gsk_finta_collaudo');
      IA.pianificaBudgetCaratteri=async()=>({caratteri:16000});
      const a=CodaQuiz.accountAttuale(), s={tipo:'testo',id:'j11-rete',versione:'1'};
      const l=await CodaQuiz.aggiungi(a,s,{quantita:1,studioVerifica:true},Date.now(),
        {pagine:[{n:1,testo:'La somma di quaranta e due ha risultato 42: quaranta e due sono i due addendi.'}],pagineVuote:0});
      window.j11Esito=CodaQuizRunner.avanza(a,'j11',{soloLavori:[l.id]}); return l.id;
    }""")
    pg.wait_for_function("async id => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).some(l=>l.id===id && l.stato==='in_esecuzione')", arg=lavoro)
    for _ in range(50):
        if invii: break
        pg.wait_for_timeout(100)
    assert len(invii) == 1, pg.evaluate("async id => {const l = (await CodaQuiz.lista(CodaQuiz.accountAttuale())).find(l=>l.id===id);return [l.stato,l.ultimoErrore,IA.stato().groq]}", lavoro)
    pg.context.set_offline(True)
    assert not pg.evaluate('navigator.onLine')
    invii[0].abort('internetdisconnected')
    assert pg.evaluate('async()=> (await j11Esito).esito') == 'pausa_incerta'
    pg.context.set_offline(False)
    pg.reload();pg.wait_for_selector('.tabbar')
    esito=pg.evaluate("""async id=>{
      await caricaStrumentiQuiz();IA.pianificaBudgetCaratteri=async()=>({caratteri:16000});
      const a=CodaQuiz.accountAttuale(), l=(await CodaQuiz.lista(a)).find(x=>x.id===id);
      const fermo=await CodaQuizRunner.avanza(a,'j11',{soloLavori:[id]});
      if(l.stato!=='in_pausa' || l.checkpoint.length || l.risultati.length || l.revisioni?.length || fermo.esito!=='vuoto')return {fermo,l};
      await CodaQuiz.riprendi(a,id);
      const ripreso=await CodaQuizRunner.avanza(a,'j11',{soloLavori:[id]});
      const r=ripreso.lavoro;
      return {batch:r.checkpoint.length,domande:r.risultati.length+(r.revisioni?.length || 0),stato:!!r.ultimoErrore};
    }""", lavoro)
    assert esito == {'batch':1,'domande':1,'stato':False} and len(invii) == 2, (esito,len(invii))
    print('  ok  J11: nessuna ripartenza automatica dopo la perdita di rete, un solo nuovo invio esplicito e una sola domanda')
    ripresa = pg.evaluate("""async () => {
      const a=CodaQuiz.accountAttuale(), ora=Date.now();
      const l=await CodaQuiz.aggiungi(a,{tipo:'testo',id:'j11-chiusura',versione:'1'},{quantita:1},ora);
      await CodaQuiz.acquisisciLease(a,'chiusura',ora,5);
      await CodaQuiz.prossimo(a,'chiusura',ora,[l.id]);
      await CodaQuiz.segnaRichiesta(a,l.id);
      await CodaQuiz.recuperaInterrotti(a,ora+1001);
      const r=(await CodaQuiz.lista(a)).find(x=>x.id===l.id);
      return [r.stato,r.ultimoErrore,r.checkpoint.length];
    }""")
    assert ripresa[0] == 'in_pausa' and 'Esito incerto' in ripresa[1] and ripresa[2] == 0, ripresa
    print('  ok  J11: alla riapertura un invio senza checkpoint richiede conferma anche con lease scaduto')
    b.close()
srv.shutdown();print('TUTTO OK')
