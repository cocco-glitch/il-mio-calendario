# Indice e ricerca: due PDF sintetici reali, conferme e cache dell'app, zero provider/Drive.
import os,http.server,threading,functools,tempfile
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa
QUI=os.path.dirname(os.path.abspath(__file__))
http.server.SimpleHTTPRequestHandler.protocol_version='HTTP/1.1'
srv, _ = servi(os.path.join(QUI,'..','dist'))
srv.RequestHandlerClass.log_message=lambda *a:None
URL='http://127.0.0.1:%d/index.html'%srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
src=open(os.path.join(QUI,'v063_centro.py'),encoding='utf8').read();ns={};exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')],ns)
cartella=tempfile.mkdtemp();files=[os.path.join(cartella,n) for n in ['Parte1.pdf','Parte2.pdf']]
brano='Il trasportatore cotrasloca il soluto lungo il gradiente.'
ns['pdf_libro'](files[0],{23:[brano],24:['Il risultato dipende dal gradiente elettrochimico']})
ns['pdf_libro'](files[1],{1:['della pompa protonica durante il trasporto.'],2:[brano],8:[brano]})

def pdf_strutturato(file):
    contenuti=[('H1','Intestazione termica',''),('H2','Sottosezione cinetica',''),('P','Paragrafo sperimentale',''),
               ('Table','Temperatura  Entalpia',''),('Formula','F = m a',''),('Caption','Didascalia Joule',''),
               ('Figure','','Profilo calorimetrico'),('Reference','Riferimento a Kelvin','')]
    riferimenti=' '.join('%d 0 R' % i for i in range(7,7+len(contenuti)))
    flusso='\n'.join('/%s <</MCID %d>> BDC BT /F1 12 Tf 60 %d Td (%s) Tj ET EMC' % (ruolo,i,760-28*i,testo)
                     for i,(ruolo,testo,_) in enumerate(contenuti))
    oggetti=['<< /Type /Catalog /Pages 2 0 R /StructTreeRoot 6 0 R /MarkInfo << /Marked true >> >>',
             '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
             '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /StructParents 0 /Tabs /S /Contents 5 0 R /Resources << /Font << /F1 4 0 R >> >> >>',
             '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
             '<< /Length %d >>\nstream\n%s\nendstream' % (len(flusso),flusso),
             '<< /Type /StructTreeRoot /K [%s] /ParentTree << /Nums [0 [%s]] >> /ParentTreeNextKey 1 >>' % (riferimenti,riferimenti)]
    oggetti += ['<< /Type /StructElem /S /%s /P 6 0 R /Pg 3 0 R /K %d%s >>' % (ruolo,i,' /Alt (%s)' % alt if alt else '')
                for i,(ruolo,_,alt) in enumerate(contenuti)]
    dati=bytearray(b'%PDF-1.7\n'); offset=[]
    for i,o in enumerate(oggetti,1):
        offset.append(len(dati)); dati.extend(('%d 0 obj\n%s\nendobj\n' % (i,o)).encode('ascii'))
    xref=len(dati)
    dati.extend(('xref\n0 %d\n0000000000 65535 f \n' % (len(oggetti)+1)).encode('ascii'))
    for o in offset:dati.extend(('%010d 00000 n \n' % o).encode('ascii'))
    dati.extend(('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(oggetti)+1,xref)).encode('ascii'))
    with open(file,'wb') as f:f.write(dati)

taggato=os.path.join(cartella,'Struttura.pdf');pdf_strutturato(taggato)
err=[]
def ok(c,m):
    print(('  ok  ' if c else ' FAIL ')+m)
    if not c:err.append(m)
with sync_playwright() as p:
    b=p.chromium.launch();ctx=b.new_context(bypass_csp=True,viewport={'width':360,'height':850});pg=ctx.new_page()
    pg.on('pageerror',lambda e:err.append(str(e)));richieste=[]
    pg.on('request',lambda r:richieste.append(r.url) if '/generateContent' in r.url or '/chat/completions' in r.url or 'googleapis.com/drive/' in r.url else None)
    pg.goto(URL);pg.wait_for_selector('.tabbar');pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate("async()=>{await caricaFontiStudio();const t=trovaScheda('C-3.1.1-1');FontiStudioUI.apri(t.pk,t.m,t.micro,t.s);}")
    pg.get_by_label('Scegli il PDF da studiare').set_input_files(files)
    pg.wait_for_function("() => (Stato.tutti('libro').some(l=>l.pdf.length===2))")
    pg.evaluate("""async()=>{const l=Stato.tutti('libro').find(l=>l.pdf.length===2);window.libIndice=l.id;
      Stato.salva({...l,pdf:l.pdf.map((f,i)=>({...f,segmentoDa:i?25:1})),
        mappa:{fonte:'auto-etichette',affidabilita:'esatta',tratti:[{pdfDa:5,pdfA:48,stampDa:1}]},
        indice:[{capitolo:'1 Membrane',pagina:1},{capitolo:'1.1 Trasportatori',pagina:2},{capitolo:'2 Energia',pagina:5},
          {capitolo:'3 Membrane',pagina:23},{capitolo:'4 Appendice',pagina:30}]},true);await Stato.scritto();} """)
    # Riapertura sul record corrente senza alterare la selezione delle pagine.
    pg.reload();pg.wait_for_selector('.tabbar');pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate("async()=>{await caricaFontiStudio();const t=trovaScheda('C-3.1.1-1');FontiStudioUI.apri(t.pk,t.m,t.micro,t.s);}")
    pg.get_by_text('Indice e ricerca nel manuale',exact=True).click();pg.get_by_label('Cerca nel manuale',exact=True).wait_for()
    pg.get_by_label('Cerca nel manuale',exact=True).fill('Membrane')
    ok(pg.locator('.fonti-indice button').filter(has_text='pagina stampata').count()==2,'titoli duplicati mostrati entrambi senza scegliere il primo')
    pg.get_by_role('button',name='3 Membrane · pagina stampata 23',exact=True).click()
    ok(pg.get_by_label('File PDF degli intervalli',exact=True).input_value()=='Parte2.pdf' and pg.get_by_label('Intervalli di pagine del PDF',exact=True).input_value()=='3-9','capitolo scelto: pagine assolute convertite nel secondo segmento')
    ok(pg.evaluate("Stato.tutti('libro').every(l=>!l.risoluzioniStudio)"),'scegliere una voce non conferma pagine e non salva padronanza')
    pg.get_by_role('button',name='Controlla queste pagine',exact=True).click();pg.get_by_role('button',name='Conferma queste pagine',exact=True).click()
    pg.get_by_label('Pagina PDF corrente').wait_for();pg.get_by_text('Salvato su questo dispositivo',exact=True).wait_for()
    pg.get_by_text('Origine della pagina',exact=True).click()
    origine=pg.locator('.fonti-origine')
    origine.get_by_text('Voci dell’indice: 3 Membrane',exact=True).wait_for()
    versione=pg.evaluate("Stato.tutti('libro').find(l=>l.risoluzioniStudio).pdf.find(f=>f.nome==='Parte2.pdf').versione")
    ok('Parte2.pdf · pagina PDF 3' in origine.inner_text() and versione in origine.inner_text(),'K2: stessa pagina, secondo segmento, capitolo e versione identificati')
    ok('pagina stampata 23' in origine.inner_text() and 'stimat' not in origine.inner_text(),'K2: pagina stampata dalla mappa esatta')
    # K2 storico: stesso libro senza mappa (record precedente alle mappe), poi mappa stimata e conferma manuale.
    mappa0=pg.evaluate("JSON.stringify(Stato.tutti('libro').find(l=>l.risoluzioniStudio).mappa)")
    def con_mappa(m):
        pg.evaluate("async m=>{const l=Stato.tutti('libro').find(l=>l.risoluzioniStudio);Stato.salva({...l,mappa:m},true);await Stato.scritto();}",m)
        pg.get_by_text('Origine della pagina',exact=True).click();pg.get_by_text('Origine della pagina',exact=True).click()
    con_mappa(None)
    origine.get_by_text('Indice presente, ma manca la corrispondenza delle pagine stampate',exact=False).wait_for()
    ok(versione in origine.inner_text() and 'Parte2.pdf · pagina PDF 3' in origine.inner_text(),'K2 storico: documento e versione restano tracciati senza mappa')
    con_mappa({'fonte':'auto-stampati','affidabilita':'stimata','tratti':[{'pdfDa':5,'pdfA':48,'stampDa':1}]})
    origine.get_by_text('Voci dell’indice stimate, da confermare: 3 Membrane',exact=True).wait_for()
    ok('pagina stampata 23 (stimata)' in origine.inner_text(),'K2 storico: mappa stimata dichiarata come tale')
    con_mappa(None)
    origine.get_by_label('Pagina stampata di questa pagina PDF',exact=True).fill('xx9')
    origine.get_by_role('button',name='Conferma la corrispondenza',exact=True).click()
    origine.get_by_text('Pagina stampata non valida.',exact=False).wait_for()
    ok(pg.evaluate("Stato.tutti('libro').find(l=>l.risoluzioniStudio).mappa===null"),'K2 storico: valore non valido non salva una mappa')
    origine.get_by_label('Pagina stampata di questa pagina PDF',exact=True).fill('23')
    origine.get_by_role('button',name='Conferma la corrispondenza',exact=True).click()
    origine.get_by_text('Voci dell’indice: 3 Membrane',exact=True).wait_for()
    m=pg.evaluate("Stato.tutti('libro').find(l=>l.risoluzioniStudio).mappa")
    # U-052 I3: senza misura le ancore sono la mappa e il primo tratto continua all'indietro (stessa regola della domanda «A che pagina…»)
    t27=[t for t in m['tratti'] if t['pdfDa']<=27<=t['pdfA']]
    ok(m['fonte']=='mano' and m['affidabilita']=='esatta' and len(t27)==1 and int(t27[0]['stampDa'])+27-t27[0]['pdfDa']==23,'K2 storico: conferma sulla pagina assoluta del secondo segmento, mappa esatta salvata (%s)'%m['tratti'])
    ok(pg.evaluate("JSON.stringify(Stato.tutti('libro').find(l=>l.risoluzioniStudio).risoluzioniStudio)")!='null' and pg.get_by_label('Pagina PDF corrente').is_visible(),'K2 storico: lettura e selezione confermata invariate')
    con_mappa(__import__('json').loads(mappa0))
    prima=pg.evaluate("JSON.stringify(Stato.tutti('libro').find(l=>l.risoluzioniStudio).risoluzioniStudio)")
    pg.get_by_text('Indice e ricerca nel manuale',exact=True).click()
    pg.get_by_role('button',name='4 Appendice · pagina stampata 30',exact=True).click()
    ok('confini PDF incompleti' in pg.locator('.fonti-indice').inner_text(),'ultima voce senza fine: motivo esplicito e nessun intervallo inventato')
    pg.get_by_label('Cerca nel manuale',exact=True).fill('cellula')
    pg.get_by_label('Includi termini affini',exact=True).check()
    ok(pg.locator('.fonti-indice button').filter(has_text='Membrane').count()==2,'termini affini locali propongono voci senza attestare equivalenza')
    pg.get_by_role('button',name='Cerca nei PDF locali',exact=True).click()
    pg.wait_for_function("() => (document.querySelector('.fonti-indice [role=status]').textContent.startsWith('Ricerca terminata:'))")
    ok('48 pagine · 2 risultati' in pg.locator('.fonti-indice').inner_text(),'ricerca reale in tutti i segmenti del manuale, anche fuori dalle pagine selezionate')
    cache=pg.evaluate("""async()=>{
      const f=Stato.tutti('libro').find(l=>l.risoluzioniStudio).pdf.find(f=>f.nome==='Parte2.pdf');
      const chiave=f.id+'@'+f.versione; let richieste=0;
      const doc={getPage:async()=>{richieste++;return {getTextContent:async()=>({items:[{str:'Nuova estrazione'}]})};}};
      const stesso=await TestoPdf.pagina(doc,6,'eol',chiave), prima=richieste;
      const nuovo=await TestoPdf.pagina(doc,6,'eol',chiave+'-altro');
      return [stesso.includes('membrana'),prima,nuovo.trim(),richieste];
    }""")
    ok(cache==[True,0,'Nuova estrazione',1],'K11: riusa il testo PDF della stessa versione e invalida soltanto il riferimento cambiato')
    pg.get_by_role('button',name='Parte2.pdf · PDF 6',exact=True).click()
    ok(pg.get_by_label('Intervalli di pagine del PDF',exact=True).input_value()=='6','risultato propone la pagina locale esatta')
    ok(pg.evaluate("JSON.stringify(Stato.tutti('libro').find(l=>l.risoluzioniStudio).risoluzioniStudio)")==prima,'ricerca e proposta conservano la selezione confermata precedente')
    pg.get_by_text('Indice e ricerca nel manuale',exact=True).click()
    pg.get_by_label('Includi termini affini',exact=True).uncheck()
    pg.get_by_label('Cerca nel manuale',exact=True).fill('gradiente elettrochimico della pompa protonica')
    pg.get_by_role('button',name='Cerca nei PDF locali',exact=True).click()
    pg.wait_for_function("() => (document.querySelector('.fonti-indice [role=status]').textContent.startsWith('Ricerca terminata:'))")
    ponte=pg.get_by_role('button',name='Parte1.pdf · PDF 24 → Parte2.pdf · PDF 1',exact=True)
    ok(ponte.count()==1 and '48 pagine · 1 risultati' in pg.locator('.fonti-indice').inner_text(), 'fase 2: la frase divisa fra due segmenti contigui compare una volta con entrambe le pagine PDF')
    ok(pg.evaluate("JSON.stringify(Stato.tutti('libro').find(l=>l.risoluzioniStudio).risoluzioniStudio)")==prima,'fase 2: la finestra di confine non cambia le pagine confermate')
    ponte.click()
    ok(pg.get_by_label('Intervalli di pagine del PDF',exact=True).input_value()=='24','fase 2: il risultato di confine prepara l’ultima pagina del primo PDF')
    ok(pg.get_by_label('File PDF aggiuntivo 1',exact=True).input_value()=='Parte2.pdf'
       and pg.get_by_label('Pagine PDF aggiuntive 1',exact=True).input_value()=='1','fase 2: il risultato prepara anche la prima pagina del secondo PDF')
    pg.evaluate("""async()=>{const l=Stato.tutti('libro').find(l=>l.risoluzioniStudio);
      Stato.salva({...l,pdf:l.pdf.map((f,i)=>i?{...f,segmentoDa:22}:f)},true);await Stato.scritto();}""")
    pg.get_by_text('Indice e ricerca nel manuale',exact=True).click()
    pg.get_by_label('Cerca nel manuale',exact=True).fill('cotrasloca')
    pg.get_by_role('button',name='Cerca nei PDF locali',exact=True).click()
    pg.wait_for_function("() => (document.querySelector('.fonti-indice [role=status]').textContent.startsWith('Ricerca terminata:'))")
    risultati=pg.locator('.fonti-indice button').filter(has_text=' · PDF ').all_text_contents()
    ok(risultati==['Parte1.pdf · PDF 23','Parte2.pdf · PDF 8'],
       'fase 2: il brano identico sulla stessa pagina logica compare una volta; resta il brano su una pagina diversa')
    ok(pg.evaluate("JSON.stringify(Stato.tutti('libro').find(l=>l.risoluzioniStudio).risoluzioniStudio)")==prima,
       'fase 2: deduplicare la ricerca conserva la selezione confermata')
    pg.evaluate("async()=>{const l=Stato.tutti('libro').find(l=>l.risoluzioniStudio);Stato.salva({...l,pdf:[...l.pdf,{nome:'NonLocale.pdf',id:'remoto',versione:'v1',pagine:10}]},true);await Stato.scritto();}")
    pg.reload();pg.wait_for_selector('.tabbar');pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate("async()=>{await caricaFontiStudio();const t=trovaScheda('C-3.1.1-1');FontiStudioUI.apri(t.pk,t.m,t.micro,t.s);}")
    pg.get_by_text('Indice e ricerca nel manuale',exact=True).click()
    pg.get_by_label('Cerca nel manuale',exact=True).fill('membrana')
    pg.get_by_role('button',name='Cerca nei PDF locali',exact=True).click()
    pg.wait_for_function("() => (document.querySelector('.fonti-indice [role=status]').textContent.includes('File non cercati: NonLocale.pdf'))")
    ok(not richieste,'PDF remoto mancante dichiarato senza download implicito o richieste AI')
    for w in [360,768,1280]:
        pg.set_viewport_size({'width':w,'height':850})
        ok(pg.evaluate('document.documentElement.scrollWidth<=innerWidth'),'indice/ricerca senza overflow a %d px'%w)
    pg.get_by_role('button',name='Cerca nei PDF locali',exact=True).click();pg.get_by_role('button',name='Interrompi ricerca',exact=True).click()
    ok(attesa(lambda: pg.wait_for_function("() => (document.querySelector('.fonti-indice [role=status]').textContent.startsWith('Ricerca interrotta'))")), 'interruzione conserva uno stato parziale esplicito')
    pg.get_by_role('button',name='Cerca nei PDF locali',exact=True).click()
    pg.evaluate("localStorage.setItem('imc-email','altro-profilo-test')")
    pg.wait_for_timeout(200)
    ok(not pg.locator('.fonti-indice [role=status]').inner_text().startswith('Ricerca terminata'),'cambio account impedisce una falsa ricerca completa')
    pg.evaluate("localStorage.removeItem('imc-email')")
    ok(pg.evaluate("!Stato.tutti('memoria').some(x=>x.id.startsWith('con:') && x.updatedAt>Date.now()-60000)"),'indice, ricerca e conferma non producono padronanza')
    pg.reload();pg.wait_for_selector('.tabbar');pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate("async()=>{await caricaFontiStudio();const t=trovaScheda('C-3.1.1-1');FontiStudioUI.apri(t.pk,t.m,t.micro,t.s);}")
    pg.get_by_role('button',name='Rivedi le pagine',exact=True).click()
    pg.get_by_label('Libro da studiare',exact=True).select_option('')
    pg.get_by_label('Nome del libro per i PDF',exact=True).fill('Manuale strutturato')
    pg.get_by_label('Scegli il PDF da studiare').set_input_files([taggato])
    pg.wait_for_function("() => (Stato.tutti('libro').some(l=>l.pdf.some(f=>f.nome==='Struttura.pdf')))")
    pg.get_by_text('Indice e ricerca nel manuale',exact=True).click()
    for query,tipo in [('Intestazione','Titolo'),('Sottosezione','Sottotitolo'),('sperimentale','Paragrafo'),('Entalpia','Tabella'),
                       ('F = m a','Formula'),('Joule','Didascalia'),('calorimetrico','Figura'),('Kelvin','Riferimento')]:
        pg.get_by_label('Cerca nel manuale',exact=True).fill(query)
        pg.get_by_role('button',name='Cerca nei PDF locali',exact=True).click()
        pg.wait_for_function("() => (document.querySelector('.fonti-indice [role=status]').textContent.startsWith('Ricerca terminata:'))")
        ok(pg.locator('[data-tipo-pdf="%s"]' % tipo).count()==1 and pg.get_by_role('button',name='Struttura.pdf · PDF 1',exact=True).count()==1,
           'fase 2: %s dal tag PDF, con pagina identificata' % tipo)
    b.close()
srv.shutdown()
if err:raise SystemExit('\n'.join('FAIL '+e for e in err))
print('TUTTO OK')
