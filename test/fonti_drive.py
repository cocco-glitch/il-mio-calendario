# Drive simulato solo al confine remoto: download reale via fetch, pdf.js e cache dell'app.
import os,http.server,threading,functools,tempfile
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa
QUI=os.path.dirname(os.path.abspath(__file__))
http.server.SimpleHTTPRequestHandler.protocol_version='HTTP/1.1'
srv, _ = servi(os.path.join(QUI,'..','dist'))
srv.RequestHandlerClass.log_message=lambda *a:None
URL='http://127.0.0.1:%d/index.html'%srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
src=open(os.path.join(QUI,'v063_centro.py'),encoding='utf8').read();base=src[src.index('def pdf_libro'):src.index('PDF = os.path')]
files=[]
for codice in [base,base.replace('range(1, 25)','range(1, 27)').replace('i <= 4','i <= 6').replace('i == 6','i == 8').replace('4 << /S /D','6 << /S /D')]:
    ns={};exec(codice,ns);f=os.path.join(tempfile.mkdtemp(),'Manuale.pdf');ns['pdf_libro'](f);files.append(open(f,'rb').read())
corpo=[files[0]];download=[];err=[]
def remoto(route):download.append(route.request.url);route.fulfill(status=200,content_type='application/pdf',body=corpo[0])
def ok(c,m):
    print(('  ok  ' if c else ' FAIL ')+m)
    if not c:err.append(m)
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(bypass_csp=True,viewport={'width':360,'height':900})
    pg.route('https://www.googleapis.com/drive/v3/files/drive-locale?alt=media',remoto)
    pg.on('pageerror',lambda e:err.append(str(e)));pg.goto(URL);pg.wait_for_selector('.tabbar');pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate("""async()=>{await caricaFontiStudio();window.revisioneDrive='r1';window.cercheDrive=0;
      Drive.cerca=async()=>{cercheDrive++;return [{id:'drive-locale',name:'Manuale.pdf',modifiedTime:revisioneDrive}]};Drive.firma=(u,o)=>fetch(u,o);
      window.testiDrive=[];Object.defineProperty(Drive,'collegato',{get:()=>true,configurable:true});Drive.sottocartella=async n=>'cart-'+n;Drive.carica=async(nome,parent,testo)=>{testiDrive.push({nome,parent,testo});return 't'+testiDrive.length};
      const l={id:FontiStudio.idLibro('Chimica','Manuale'),type:'libro',updatedAt:0,nome:'Manuale',materia:'Chimica',fonte:'auto',mappa:null,pdf:[{nome:'Manuale.pdf'}]};
      Stato.salva(l,true);const t=trovaScheda('C-3.1.1-1');FontiStudioUI.apri(t.pk,t.m,t.micro,t.s,{libro:l.id});}""")
    pg.get_by_role('button',name='Collega o aggiorna i PDF da Drive',exact=True).click()
    pg.wait_for_function("() => (Stato.tutti('libro')[0].pdf[0].driveModificato==='r1')")
    ok(len(download)==1 and pg.evaluate("Stato.tutti('libro')[0].pdf[0].versione.length===64"),'PDF Drive identificato dai byte, scaricato una volta nella cache condivisa')
    # allineamento 2 di B1 (15/12): collegando il PDF la PWA ne salva il testo su Drive (cartella «Testi»), senza un secondo download
    pg.wait_for_function("() => testiDrive.length > 0", timeout=30000)
    t=pg.evaluate("() => testiDrive.map(x => ({nome: x.nome, parent: x.parent, j: JSON.parse(x.testo)}))")
    ok(len(t)==1 and t[0]['nome'].startswith('testo-drive-locale-') and t[0]['parent']=='cart-Testi' and t[0]['j']['formato']=='imc-testo-1' and len(t[0]['j']['pagine'])==24 and any(x.strip() for x in t[0]['j']['pagine']) and len(download)==1,
       'testo del PDF salvato su Drive al collegamento (24 pagine, formato imc-testo-1, nessun secondo download): %s' % [(x['nome'][:30], len(x['j']['pagine'])) for x in t])
    pg.get_by_label('Intervalli di pagine del PDF',exact=True).fill('5-6');pg.get_by_role('button',name='Controlla queste pagine',exact=True).click();pg.get_by_role('button',name='Conferma queste pagine',exact=True).click()
    pg.wait_for_function("() => (document.querySelector('[aria-label=\"Pagina PDF corrente\"]')?.textContent.startsWith('5 · '))")
    ok(len(download)==1,'lettura usa la cache versionata senza un secondo download')
    firma=pg.evaluate("Stato.tutti('libro')[0].risoluzioniStudio['C-3.1.1-1'].firma")
    pg.get_by_role('button',name='Rivedi le pagine',exact=True).click();pg.evaluate("revisioneDrive='r2'");pg.get_by_role('button',name='Collega o aggiorna i PDF da Drive',exact=True).click()
    pg.wait_for_function("() => (Stato.tutti('libro')[0].pdf[0].driveModificato==='r2')")
    ok(pg.evaluate("()=>{const l=Stato.tutti('libro')[0];return FontiStudio.risolvi(l,{chiave:'C-3.1.1-1',titolo:'x'}).stato==='confermato'}"),'sola data remota cambiata, byte identici: correzione manuale ancora valida')
    corpo[0]=files[1];pg.evaluate("revisioneDrive='r3'");pg.get_by_role('button',name='Collega o aggiorna i PDF da Drive',exact=True).click()
    pg.get_by_text('PDF cambiato o non disponibile:',exact=False).wait_for()
    ok(pg.evaluate("Stato.tutti('libro')[0].risoluzioniStudio['C-3.1.1-1'].firma")==firma and pg.locator('.fonti-documento canvas').count()==0,'nuova edizione: vecchia correzione conservata, ripresa bloccata prima di confermare nuove pagine')
    pg.get_by_label('Intervalli di pagine del PDF',exact=True).fill('7-8');pg.get_by_role('button',name='Controlla queste pagine',exact=True).click();pg.get_by_role('button',name='Conferma queste pagine',exact=True).click()
    pg.wait_for_function("() => (document.querySelector('[aria-label=\"Pagina PDF corrente\"]')?.textContent.startsWith('7 · '))")
    prima=len(download);pg.get_by_role('button',name='Chiudi',exact=True).click()
    pg.evaluate("async()=>{Drive.cerca=async()=>{throw Error('Drive non disponibile')};const t=trovaScheda('C-3.1.1-1');FontiStudioUI.apri(t.pk,t.m,t.micro,t.s,{libro:Stato.tutti('libro')[0].id});}")
    pg.wait_for_function("() => (document.querySelector('[aria-label=\"Pagina PDF corrente\"]')?.textContent.startsWith('7 · '))")
    ok(len(download)==prima,'fonte già confermata riaperta dalla cache anche con Drive non disponibile')
    larghe=[]
    for w in [360,768,1280]:
        pg.set_viewport_size({'width':w,'height':900})
        if not attesa(lambda: pg.wait_for_function('() => (document.documentElement.scrollWidth<=innerWidth)',timeout=5000)): larghe.append(w)
    ok(not larghe,'lettura da Drive contenuta su mobile, tablet e desktop (scorre a %s)' % larghe)
    b.close()
srv.shutdown()
if err:print('\n'.join('FAIL '+e for e in err));raise SystemExit(1)
print('TUTTO OK')
