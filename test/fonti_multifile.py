# Due PDF reali, intervalli separati e sovrapposti, conferma unica, navigazione e ripresa.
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
for i,f in enumerate(files):ns['pdf_libro'](f,{24:['Fine della parte %d.'%(i+1)]})   # U-052 I2: due file diversi (byte uguali = lo stesso file, «già presente»)
err=[]
def ok(c,m):
    print(('  ok  ' if c else ' FAIL ')+m)
    if not c:err.append(m)
with sync_playwright() as p:
    b=p.chromium.launch();ctx=b.new_context(bypass_csp=True,viewport={'width':768,'height':900});pg=ctx.new_page()
    pg.on('pageerror',lambda e:err.append(str(e)));pg.goto(URL);pg.wait_for_selector('.tabbar');pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate("()=>{const t=trovaScheda('C-3.1.1-1');apriScheda(t.pk,t.m,t.micro,t.s);}")
    pg.get_by_role('button',name='Inizia a studiare',exact=True).click();pg.get_by_label('Scegli il PDF da studiare').set_input_files(files)
    pg.get_by_label('File PDF degli intervalli',exact=True).select_option('Parte1.pdf');pg.get_by_label('Intervalli di pagine del PDF',exact=True).fill('5-6,6-7')
    pg.get_by_role('button',name='Aggiungi un altro file o intervallo',exact=True).click()
    pg.get_by_label('File PDF aggiuntivo 1',exact=True).select_option('Parte2.pdf');pg.get_by_label('Pagine PDF aggiuntive 1',exact=True).fill('8-9')
    pg.get_by_role('button',name='Controlla queste pagine',exact=True).click();pg.get_by_role('button',name='Conferma queste pagine',exact=True).wait_for()
    ok(pg.get_by_label('Testo estratto da controllare').locator('summary').count()==5,'anteprima reale di entrambi i file, pagine sovrapposte contate una volta')
    pg.get_by_label('Pagine PDF aggiuntive 1',exact=True).fill('8-10')
    ok(not pg.get_by_role('button',name='Conferma queste pagine',exact=True).is_visible(),'modificare una riga aggiuntiva invalida il controllo precedente')
    pg.get_by_label('Pagine PDF aggiuntive 1',exact=True).fill('8-9');pg.get_by_role('button',name='Controlla queste pagine',exact=True).click()
    pg.get_by_role('button',name='Conferma queste pagine',exact=True).click();pg.get_by_label('Pagina PDF corrente').wait_for()
    pg.wait_for_function("() => (document.querySelector('[aria-label=\"Pagina PDF corrente\"]').textContent.includes('Parte1.pdf'))")
    for pagina in [6,7,8]:
        pg.get_by_role('button',name='Pagina successiva',exact=True).click();pg.wait_for_function("n=>document.querySelector('[aria-label=\"Pagina PDF corrente\"]').textContent.startsWith(n+' · ')",arg=pagina)
    ok('Parte2.pdf' in pg.get_by_label('Pagina PDF corrente').inner_text(),'lettura passa dalla fine del primo intervallo alla pagina locale del secondo file')
    pg.evaluate('()=>Stato.scritto()');pg.reload();pg.wait_for_selector('.tabbar');pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate("async()=>{await caricaFontiStudio();const t=trovaScheda('C-3.1.1-1');FontiStudioUI.apri(t.pk,t.m,t.micro,t.s);}")
    ok(attesa(lambda: pg.wait_for_function("() => (document.querySelector('[aria-label=\"Pagina PDF corrente\"]')?.textContent.startsWith('8 · Parte2.pdf'))")), 'reload riprende file e pagina esatti della conferma su più PDF')
    pg.get_by_role('button',name='Rivedi le pagine',exact=True).click()
    ok(pg.get_by_label('File PDF aggiuntivo 1',exact=True).input_value()=='Parte2.pdf','correzione manuale conserva tutte le righe dopo la riapertura')
    nuovo=os.path.join(cartella,'NuovaEdizione.pdf');ns['pdf_libro'](nuovo)
    pg.get_by_label('Scegli il PDF da studiare').set_input_files(nuovo)
    pg.wait_for_function("() => (document.querySelector('[aria-label=\"File PDF degli intervalli\"]')?.value==='NuovaEdizione.pdf')")
    ok(pg.get_by_label('Intervalli di pagine del PDF',exact=True).input_value()=='' and pg.get_by_label('File PDF aggiuntivo 1',exact=True).count()==0,'nuovo nome PDF: file nuovo selezionato, nessun intervallo copiato implicitamente dalla vecchia edizione')
    anteprima=pg.context.new_page();moduli=[];anteprima.on('request',lambda r:moduli.append(r.url) if any(n in r.url for n in ['fonti-studio.js','sessione-studio.js','fonti-drive.js']) else None)
    anteprima.on('pageerror',lambda e:err.append(str(e)));anteprima.goto(URL.replace('index.html','anteprima.html'));anteprima.wait_for_selector('.tabbar');anteprima.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    anteprima.evaluate("()=>{const t=trovaScheda('C-3.1.1-1');FontiStudioUI.apri(t.pk,t.m,t.micro,t.s);}")
    anteprima.locator('.fonti-documento canvas').wait_for()
    ok(not moduli and anteprima.evaluate("typeof SessioneStudioUI!=='undefined' && typeof FontiStudioDrive!=='undefined'"),'anteprima autonoma include lettore, sessione e adattatore senza scaricare i nuovi moduli')
    b.close()
srv.shutdown()
if err:print('\n'.join('FAIL '+e for e in err));raise SystemExit(1)
print('TUTTO OK')
