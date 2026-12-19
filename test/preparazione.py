# Blocco 4: dati del corso e banca sintetici, moduli/DOM/IndexedDB/Concetti reali, nessun provider.
import os, re, http.server, threading, functools
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, azione_piano, attesa
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist'))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err, ai = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m, flush=True)
    if not c: err.append(m)

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(bypass_csp=True, viewport={'width': 360, 'height': 850}, locale='it-IT', timezone_id='Europe/Rome')
    ctx.route(re.compile(r'https://(api\.groq\.com|generativelanguage\.googleapis\.com|api\.xkiro\.com|api\.cohere\.com|router\.requesty\.ai)/.*'), lambda r: (ai.append(r.request.url), r.abort()))
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(str(e)))
    pg.clock.install(time='2026-11-28T12:00:00Z')
    pg.goto(URL); pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1') && Studio.pkPiani().length >= 2)")
    # Due schede, materie diverse; la seconda non ha banca. Il piano comprende anche un argomento senza schede.
    pg.evaluate("""async () => {
      await caricaMotoreStudio();
      const t = trovaScheda('C-3.1.1-1'), s = {...t.s, id:'C-prep-1', titolo:'Legami e orbitali', pagine:'5–6'};
      const pronto=Object.getOwnPropertyDescriptor(Drive,'pronto'), idQuiz=Studio.idQuiz, scarica=Drive.scaricaTesto;
      let richieste=0, motivo='';
      try {
        Object.defineProperty(Drive,'pronto',{configurable:true,get:()=>true});
        Studio.idQuiz=async()=> 'risorsa-non-richiesta';
        Drive.scaricaTesto=async()=>{richieste++;throw Error('Download remoto nel riepilogo');};
        try {await Banca.scheda(t.pk,t.m,t.micro,{...s,id:'scheda-prep-non-locale'},true);} catch(e){motivo=String(e.message);}
      } finally {Object.defineProperty(Drive,'pronto',pronto);Studio.idQuiz=idQuiz;Drive.scaricaTesto=scarica;}
      window.prepSoloLocale={richieste,motivo};
      const corso = {tipo:'step',id:'prep-corso',step:99,titolo:'Corso di prova',aggiornato:'',proprio:true,risorse:{libri:{},quiz:{}},materie:[
        {m:'C',nome:'Chimica',libro:'',sottostep:[{k:'C99.1',n:'99.1',titolo:'Legami',posizione:'',microstep:[{n:'99.1.1',schede:[s]}]}]},
        {m:'F',nome:'Fisica',libro:'',sottostep:[{k:'F99.1',n:'99.1',titolo:'Energia',posizione:'',microstep:[{n:'99.1.1',schede:[{...s,id:'F-prep-1'}]}]}]}]};
      for(const r of Stato.tutti('pacchetto')) Stato.elimina(r.id);
      for(const r of Stato.tutti('esame')) Stato.elimina(r.id);
      for(const r of Stato.tutti('memoria')) Stato.elimina(r.id);
      Stato.salva({id:'pk-prep-corso',type:'pacchetto',contenuto:corso,updatedAt:0},true);
      const piano={tipo:'piano',id:'prep-piano',titolo:'Piano prossimo esame',aggiornato:'',giorniTeoria:3,copertura:[
        {m:'C',ud:'1',a:'Legami',stato:'E',k:'C99.1',quando:''},{m:'F',ud:'1',a:'Energia',stato:'I',k:'F99.1',quando:''},
        {m:'C',ud:'2',a:'Cinetica',stato:'N',k:'C99.2',quando:''}],giorni:[
        {data:'2026-11-27',voci:[{k:'C99.1',t:'Legami',min:10}]},
        {data:'2026-11-28',voci:[{k:'F99.1',t:'Energia',min:10},{k:'C99.2',t:'Argomento senza schede'}]}]};
      Stato.salva({id:'pk-prep-piano',type:'pacchetto',contenuto:piano,updatedAt:0},true);
      Stato.salva({id:'prep-esame',type:'esame',nome:'Esame imminente',data:'2026-12-01',updatedAt:0},true);
      Stato.salva({id:'prep-carta-legacy',type:'carta',mazzo:'prep',tipo:'base',f:'Legami',r:'Risposta',origine:{domande:['prep-0-0']},updatedAt:0},true);
      Stato.salva({id:'prep-appunto',type:'appunto',titolo:'Legami',testo:'Riepilogo',origine:{tipo:'quiz',scheda:'C-prep-1',concetti:['Legami']},updatedAt:0},true);
      window.prepBanca = async (pk,m,mi,s) => {
        if(s.id==='F-prep-1')throw Error('Banca offline simulata');
        return {focus:'Legami, Orbitali',immagini:{},fonte:'prova',domande:['Legami','Orbitali'].flatMap((concetto,i)=>[0,1,2].slice(0,3-i).map(j=>({id:'prep-'+i+'-'+j,sk:s.id,t:'mcq',q:'Quale '+concetto+'?',o:['A','B'],e:'Spiegazione',concetto})))};
      };
      Banca.scheda=window.prepBanca;
      await Stato.scritto(); vai('oggi');
    }""")
    ok(pg.evaluate("prepSoloLocale.richieste===0 && prepSoloLocale.motivo==='Banca non disponibile localmente.'"), 'riepilogo locale: nessun download implicito anche con Drive pronto')
    pg.locator('.adesso').filter(has_text='Energia').wait_for()
    ok('previsto oggi dal piano' in pg.locator('.adesso').inner_text(), 'Oggi mostra il titolo reale e il motivo della priorità prevista oggi')
    ok(pg.locator('.adesso .studia-ora').evaluate('(b)=>b.scrollWidth<=b.clientWidth && b.getBoundingClientRect().height<64'), 'azione principale di Oggi su una riga anche a 360 px')
    pg.locator('.og-tessera[aria-label$="apri la preparazione"]').click()   # 19/12: fuori sessione «Preparazione» si apre dalla tessera dell'esame
    pg.locator('[data-prep=padronanza]').wait_for()
    ok('0 di 2' in pg.locator('[data-prep=padronanza]').inner_text() and '2 mai verificati' in pg.locator('[data-prep=padronanza]').inner_text(), 'concetti della banca mai verificati inclusi nel denominatore')
    ok('schede con banca non disponibile: 1' in pg.locator('[data-prep=incompleta]').inner_text(), 'banca offline dichiarata, nessuna falsa copertura completa')
    ok('Esame imminente' in pg.locator('.preparazione').inner_text() and '3 giorni' in pg.locator('.preparazione').inner_text(), 'prossimo esame e tempo restante')
    ok(pg.get_by_role('progressbar', name='non verificato', exact=True).get_attribute('value') == '2', 'A143: i due concetti mai verificati sono riconoscibili nella barra')
    pg.locator('[data-prep=poche-domande] summary').click()
    ok('Orbitali · 2' in pg.locator('[data-prep=poche-domande] li').inner_text(), 'A139: elenco dei concetti sotto la soglia di tre domande distinte')
    pg.get_by_role('button', name='Controlla le domande attestate').click()
    pg.get_by_text('2 concetti con meno di 3 domande attestate sulla fonte corrente.', exact=True).wait_for()
    ok('Legami · 0 attestate' in pg.locator('[data-prep=attestate]').inner_text(), 'A139: tre domande in banca senza attestazione non superano la soglia di affidabilità')
    ok('2 di 3' in pg.locator('[data-prep=materiali]').inner_text(), 'A151: il denominatore dei materiali include l’argomento pianificato senza scheda')
    pg.locator('[data-prep=syllabus] > summary').click()
    ok('1 con schede esistenti · 1 da integrare · 1 da creare' in pg.locator('[data-prep=syllabus]').inner_text(), 'A151: voce del syllabus e stato di copertura distinti dal collegamento agli step')
    obiettivi = pg.locator('[data-prep=obiettivo]')
    ok(obiettivi.count()==3, 'fase 5: un dettaglio per ogni obiettivo storico del syllabus')
    for obiettivo in obiettivi.all():
        obiettivo.locator('summary').click()
    obiettivi.nth(2).get_by_text('Nessuna scheda collegata all’obiettivo.', exact=True).wait_for()
    ok('Micro-step' in obiettivi.nth(0).inner_text() and 'Quiz · 3 domande' in obiettivi.nth(0).inner_text()
       and 'fonti da verificare' in obiettivi.nth(0).inner_text() and 'non verificato' in obiettivi.nth(0).inner_text().lower(),
       'fase 5: obiettivo collegato con concetti, verifica documentale e risultato dichiarati distintamente')
    legami = obiettivi.nth(0).locator('li').filter(has_text='Titolo coincidente con l’obiettivo del syllabus')
    ok(legami.count()==1 and 'Flashcard collegata · Appunto collegato' in legami.inner_text() and 'non verificato' in legami.inner_text().lower(),
       'fase 5: l’obiettivo e i due metodi si seguono con gli ID storici, senza attribuire padronanza')
    ok('banca non disponibile' in obiettivi.nth(1).inner_text() and 'Nessuna scheda collegata' in obiettivi.nth(2).inner_text(),
       'fase 5: lacune di banca e collegamenti mancanti distinti negli obiettivi storici')
    ok('2 di 3 senza minuti registrati' in pg.locator('[data-prep=rischio-piano]').inner_text(), 'A152: lacune e argomenti pendenti confrontati con il calendario')
    ok('0 di 3' in pg.locator('[data-prep=scenario]').inner_text(), 'A149: 15 minuti sono superiori al tempo pianificato')
    pg.get_by_label('Minuti ipotizzati per argomento').fill('10')
    ok('1 di 3' in pg.locator('[data-prep=scenario]').inner_text(), 'A149: variando la stima cambia lo scenario, senza salvare progressi')
    prima_legame=pg.evaluate("JSON.stringify(Stato.tutti('memoria').filter(m=>m.er.startsWith('con:')))")
    orbitali=obiettivi.nth(0).get_by_role('checkbox',name='Collega Orbitali all’obiettivo',exact=True)
    ok(not orbitali.is_checked(),'fase 5: un candidato con titolo diverso non è attestato automaticamente')
    orbitali.check()
    obiettivi.nth(0).get_by_text('Collegamento confermato.',exact=True).wait_for()
    ok(pg.evaluate("Stato.tutti('syllabusconcetto').length")==1,'fase 5: registrato un solo collegamento diretto')
    pg.keyboard.press('Escape'); pg.evaluate('apriPreparazione()')
    pg.locator('[data-prep=syllabus] > summary').click(); obiettivi.nth(0).locator('summary').click()
    ok(orbitali.is_checked() and not legami.get_by_role('checkbox').is_checked(),
       'fase 5: alla riapertura resta solo il concetto confermato, indipendentemente dalla coincidenza del titolo')
    orbitali.uncheck()
    obiettivi.nth(0).get_by_text('Collegamento rimosso.',exact=True).wait_for()
    ok(pg.evaluate("!Stato.tutti('syllabusconcetto').length && JSON.stringify(Stato.tutti('memoria').filter(m=>m.er.startsWith('con:')))=== " + repr(prima_legame)),
       'fase 5: rimuovere il collegamento non cambia la padronanza')
    pg.keyboard.press('Escape')
    prima = pg.evaluate("JSON.stringify(Stato.tutti('memoria').filter(m=>m.er.startsWith('con:')))")
    pg.evaluate("Studio.segna('C-prep-1',{fatta:true}); Studio.segna('F-prep-1',{fatta:true}); apriPreparazione()")
    pg.locator('[data-prep=padronanza]').wait_for()
    ok('2 di 2' in pg.locator('[data-prep=programma]').inner_text() and '0 di 2' in pg.locator('[data-prep=padronanza]').inner_text(), 'programma tutto spuntato senza falsa padronanza')
    ok(pg.evaluate("JSON.stringify(Stato.tutti('memoria').filter(m=>m.er.startsWith('con:')))") == prima, 'lettura del riepilogo e spunte non scrivono padronanza dei concetti')
    pg.get_by_label('Materia della preparazione').select_option('C')
    pg.locator('[data-prep=programma]').filter(has_text='1 di 1').wait_for()
    ok('schede con banca non disponibile: 0' in pg.locator('[data-prep=incompleta]').inner_text(), 'filtro materia esclude la banca ignota dell’altra materia senza nascondere gli argomenti mancanti')
    ok('1 di 2' in pg.locator('[data-prep=materiali]').inner_text() and '0 di 2' in pg.locator('[data-prep=scenario]').inner_text(), 'materiali e scenario rispettano il filtro di materia')
    pg.keyboard.press('Escape')
    pg.evaluate("""() => {
      Studio.segna('C-prep-1',{fatta:false}); Studio.segna('F-prep-1',{fatta:false});
      window.prepCand=StudiaOra.istantanea(oggi()).filter(c=>c.livello===5);
      const m=Concetti.aggiorna(undefined,{id:'prep-debole',chiave:Concetti.chiave('C-prep-1','Legami'),sk:'C-prep-1',etichetta:'Legami',ripiego:false,nEt:2},[{ok:false},{ok:false},{ok:false}],ymd(oggi()));
      Stato.salva(m,true);
      Stato.salva({id:'prep-sessione',type:'sessioneora',updatedAt:0,inizio:Date.now(),minuti:25,obiettivo:'ordinaria',pausaDal:Date.now(),voci:[
        {tipo:'scheda',titolo:'Studio',sotto:'',min:10,sec:120}, {tipo:'pausa',titolo:'Pausa',sotto:'',min:5,sec:300},
        {tipo:'richiamo',titolo:'Richiamo',sotto:'',min:5,sec:60}]},true);
      vai('oggi');
    }""")
    pg.locator('[data-prep=tempo-oggi]').filter(has_text='3 min').wait_for()
    ok('Negli ultimi 7 giorni: 1 verifica di concetto (' in pg.locator('[data-prep=settimana-oggi]').inner_text(), 'Oggi mostra il progresso settimanale senza aprire altri pannelli (totale della settimana, non una media al giorno)')
    pg.evaluate('StudiaOra.inizia(0)')
    pg.clock.fast_forward(60000)
    ok(attesa(lambda: pg.locator('[data-prep=tempo-oggi]').filter(has_text='4 min').wait_for()), 'tempo attivo aggiornato direttamente in Oggi')
    pg.evaluate('StudiaOra.pausa()')
    pg.locator('[data-prep=tempo-oggi]').filter(has_text='in pausa').wait_for()
    tempo_pausa = pg.locator('[data-prep=tempo-oggi]').inner_text()
    pg.clock.fast_forward(120000)
    ok(pg.locator('[data-prep=tempo-oggi]').inner_text() == tempo_pausa, 'tempo di Oggi fermo durante due minuti di pausa')
    pg.get_by_role('button', name='Preparazione', exact=True).click()
    pg.locator('[data-prep=padronanza]').wait_for()
    ok(pg.evaluate("prepCand[0].voce.k==='F99.1' && prepCand.some(c=>c.voce.k==='C99.1' && c.motivo.includes('arretrato dal ' + dataBreve(daYmd('2026-11-27'))))"), 'oggi non viene espulso dagli arretrati: recupero conservato nello stesso livello, con motivo datato')
    ok('concetti deboli: 1; mai verificati: 1' in pg.locator('[data-prep=rischio]').inner_text(), 'rischio descritto con lacune osservate e non probabilità inventate')
    ok('Legami' in pg.locator('.preparazione ol > li').first.inner_text(), 'prima lacuna: debolezza osservata')
    ok('4 min attivi' in pg.locator('[data-prep=tempo]').inner_text(), 'tempo della sessione: studio e richiamo, pause escluse')
    ok('1 verifica di concetto in questo ambito (ogni concetto conta una volta al giorno)' in pg.locator('[data-prep=settimana]').inner_text(), 'progresso settimanale usa verifiche per giorno')
    for w in (360, 768, 1280):
        pg.set_viewport_size({'width': w, 'height': 850})
        ok(not pg.evaluate('document.documentElement.scrollWidth > innerWidth'), 'nessun overflow a %d px' % w)
    pg.evaluate("Stato.salva({...Stato.prendi('prep-debole'),ver:[]},true); Stato.notifica()")
    pg.get_by_text('Dati cambiati: aggiorna il riepilogo.', exact=True).wait_for()
    ok(pg.locator('[data-prep=padronanza]').count() == 0, 'dati cambiati invalidano il riepilogo aperto')
    pg.get_by_role('button', name='Aggiorna riepilogo', exact=True).click()
    pg.locator('[data-prep=padronanza]').wait_for()
    ok('2 mai verificati' in pg.locator('[data-prep=padronanza]').inner_text(), 'aggiornamento rilegge le verifiche annullate')
    pg.locator('.preparazione').get_by_role('button', name='Studia Legami', exact=True).click()
    pg.get_by_role('button', name='Inizia a studiare', exact=True).wait_for()
    ok(pg.locator('.preparazione').count() == 0, 'azione lacuna apre lo stesso percorso di studio del piano')
    pg.keyboard.press('Escape')
    pg.evaluate("UI.studioVista='piano';UI.studioPiano='prep-piano';UI.studioSub=null;vai('studio')")
    azione_piano(pg, 'Preparazione del piano')   # redesign 14/12: nel ⋯ unico del piano
    pg.locator('[data-prep=programma]').wait_for()
    ok('Programma del piano: Piano prossimo esame' in pg.locator('.preparazione').inner_text(), 'stesso riepilogo circoscritto al piano')
    ok('argomenti pianificati senza schede: 1' in pg.locator('[data-prep=incompleta]').inner_text(), 'argomento pianificato senza schede dichiarato non valutabile')
    pg.keyboard.press('Escape')
    pg.evaluate("Banca.scheda=(...a)=>new Promise(r=>window.prepSblocca=()=>r(prepBanca(...a)));apriPreparazione()")
    pg.wait_for_function("() => (typeof window.prepSblocca==='function')")
    pg.evaluate("localStorage.setItem('imc-email','profilo-test-diverso');Stato.notifica()")
    pg.locator('.preparazione').wait_for(state='detached')
    pg.evaluate("prepSblocca();Banca.scheda=prepBanca;localStorage.removeItem('imc-email')")
    ok(pg.locator('.preparazione').count() == 0, 'cambio account durante caricamento chiude la vista e scarta il risultato pendente')
    # Nessuna scheda caricata: mai esporre un successo o una percentuale su denominatore zero.
    pg.evaluate("for(const r of Stato.tutti('pacchetto'))Stato.elimina(r.id); apriPreparazione()")
    pg.get_by_text('Nessuna scheda in questo ambito.', exact=True).wait_for()
    ok('Preparazione non valutabile' in pg.locator('[data-prep=rischio]').inner_text(), 'profilo vuoto: preparazione non valutabile')
    pg.keyboard.press('Escape')
    ok(not ai, 'zero richieste AI')
    browser.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d ERRORI: %s' % (len(err), err))
raise SystemExit(1 if err else 0)
