# Percorso locale reale: scheda -> PDF dal dispositivo -> pagine confermate -> lettura riprendibile.
import os, http.server, threading, functools, tempfile
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
QUI = os.path.dirname(os.path.abspath(__file__))
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(os.path.join(QUI,'..','dist'))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
src = open(os.path.join(QUI,'v063_centro.py'),encoding='utf8').read(); ns = {}
exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')],ns)
PDF = os.path.join(tempfile.mkdtemp(),'Manuale.pdf'); ns['pdf_libro'](PDF)
ns2={}
exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')].replace('range(1, 25)','range(1, 27)').replace('i <= 4','i <= 6').replace('i == 6','i == 8').replace('4 << /S /D','6 << /S /D'),ns2)
PDF2=os.path.join(tempfile.mkdtemp(),'Manuale.pdf');ns2['pdf_libro'](PDF2)
err=[]
def ok(c,m):
    print(('  ok  ' if c else ' FAIL ')+m)
    if not c: err.append(m)

with sync_playwright() as p:
    browser=p.chromium.launch(); ctx=browser.new_context(bypass_csp=True,viewport={'width':360,'height':800})
    pg=ctx.new_page(); pg.on('pageerror',lambda e:err.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1') && Studio.pkPiani().some(p=>p.giorni.some(g=>g.voci.some(v=>v.k==='C3.1'))))")
    titolo=pg.evaluate("""() => {
      const p=Studio.pkPiani().find(p=>p.giorni.some(g=>g.voci.some(v=>v.k==='C3.1')));
      const v=p.giorni.flatMap(g=>g.voci).find(v=>v.k==='C3.1');
      UI.studioPiano=p.id; UI.studioVista='piano'; vai('studio'); return v.t;
    }""")
    pg.get_by_role('button',name='Azioni: '+titolo,exact=True).first.click()   # U-056: «Studia» è nel ⋯ della riga
    pg.locator('.tendina-menu').get_by_role('menuitem',name='Studia',exact=True).click()
    pg.get_by_label('Scheda da studiare').select_option('0')
    pg.get_by_role('button',name='Inizia a studiare',exact=True).click()
    pg.get_by_label('Scegli il PDF da studiare').set_input_files(PDF)
    pg.get_by_label('File PDF degli intervalli').select_option('Manuale.pdf')
    pg.get_by_label('Intervalli di pagine del PDF').fill('5-6, 8-9')
    pg.get_by_role('button',name='Controlla queste pagine',exact=True).click()
    pg.get_by_role('button',name='Conferma queste pagine',exact=True).wait_for(timeout=20000)
    ok('glicolisi' in pg.get_by_label('Testo estratto da controllare').inner_text().lower(),'anteprima letta realmente dal PDF')
    pg.get_by_role('button',name='Conferma queste pagine',exact=True).click()
    pg.get_by_label('Pagina PDF corrente').wait_for()
    ok(pg.get_by_label('Pagina PDF corrente').inner_text().startswith('5'),'lettura aperta alla prima pagina del primo intervallo')
    pg.get_by_role('button',name='Segnalibro su questa pagina',exact=True).click()
    pg.get_by_role('button',name='Pagina successiva',exact=True).click()
    pg.get_by_role('button',name='Pagina successiva',exact=True).click()
    pg.wait_for_function("() => (document.querySelector('[aria-label=\"Pagina PDF corrente\"]').textContent.startsWith('8 · '))")
    ok(pg.get_by_label('Pagina PDF corrente').inner_text().startswith('8'),'salto della pagina 7 esclusa dagli intervalli')
    stato_pag=lambda: pg.get_by_label('Stato della pagina',exact=True).inner_text()
    ok(stato_pag().startswith('Non ancora letta') and 'Selezione: 0/4 lette' in stato_pag(),'A104: la pagina non spuntata resta distinta dalle lette')
    pg.get_by_label('Pagina letta',exact=True).check()
    ok(stato_pag().startswith('Letta') and '1/4 lette' in stato_pag() and 'nessuna domanda la cita' in stato_pag(),'A104: letta, non coperta da domande e conteggio della selezione')
    pg.get_by_text('Ultime pagine',exact=True).click()
    pg.get_by_role('button',name='Torna alla pagina recente PDF 6',exact=True).click()
    pg.wait_for_function("() => (document.querySelector('[aria-label=\"Pagina PDF corrente\"]').textContent.startsWith('6 · '))")
    ok(stato_pag().startswith('Non ancora letta'),'A106: la cronologia riporta alla pagina recente con il suo stato')
    pg.get_by_role('button',name='Pagina successiva',exact=True).click()
    pg.wait_for_function("() => (document.querySelector('[aria-label=\"Pagina PDF corrente\"]').textContent.startsWith('8 · '))")
    ok(pg.evaluate("Stato.tutti('libro')[0].pagineRecenti.map(x=>x.pagina).join(',')")=='8,6,5','A106: cronologia salvata nel libro, più recente prima e senza doppioni')
    pg.get_by_text('Salvato su questo dispositivo',exact=True).wait_for()
    for w in [360,768,1280]:
        pg.set_viewport_size({'width':w,'height':900})
        pg.wait_for_function("() => {const c=document.querySelector('.fonti-documento canvas');return c && c.width >= c.parentElement.clientWidth-20;}")
        ok(pg.evaluate('document.documentElement.scrollWidth <= innerWidth'),'layout senza sforamenti a %d px'%w)
    pg.screenshot(path=os.path.join(QUI,'artifacts','fonti-lettura-desktop.png'))
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate("() => {const t=trovaScheda('C-3.1.1-1'); apriScheda(t.pk,t.m,t.micro,t.s);}")
    pg.get_by_role('button',name='Inizia a studiare',exact=True).click()
    pg.get_by_label('Pagina PDF corrente').wait_for(timeout=20000)
    ok(pg.get_by_label('Pagina PDF corrente').inner_text().startswith('8'),'dopo ricarica riprende la pagina usando il PDF locale salvato')
    ok(pg.get_by_role('button',name='Vai al segnalibro PDF 5',exact=True).count()==1,'segnalibro conservato')
    ok(pg.evaluate("!Stato.tutti('memoria').some(r=>r.id.startsWith('con:') && r.updatedAt>Date.now()-60000)"),'leggere e aggiungere un segnalibro non alza la padronanza')
    pg.get_by_role('button',name='Rivedi le pagine',exact=True).click()
    pg.get_by_label('Scegli il PDF da studiare').set_input_files(PDF2)
    pg.get_by_role('button',name='È una nuova versione',exact=True).click()   # U-052 I2: stesso nome, altro file = domanda di versione della Biblioteca
    pg.get_by_text('PDF cambiato o non disponibile:',exact=False).wait_for(timeout=20000)
    ok(pg.get_by_label('Pagina PDF corrente').count()==0,'nuova edizione con due premesse in più: nessuna ripresa sulle vecchie pagine')
    pg.get_by_label('Intervalli di pagine del PDF').fill('7-8, 10-11')
    pg.get_by_role('button',name='Controlla queste pagine',exact=True).click()
    pg.get_by_role('button',name='Conferma queste pagine',exact=True).click()
    pg.get_by_label('Pagina PDF corrente').wait_for()
    ok(pg.get_by_label('Pagina PDF corrente').inner_text().startswith('7'),'le nuove pagine si aprono solo dopo riconferma esplicita')
    pg.get_by_text('Edizioni precedenti (1)',exact=True).click()
    ok('1 segnalibri conservati' in pg.locator('.fonti-contesto').inner_text(),'il cambio edizione conserva nello storico il segnalibro della versione precedente')
    pg.evaluate("() => {window.salvaFontePrima=DB.salva;DB.salva=rs=>rs.some(r=>r.type==='libro')?Promise.reject(Error('quota locale simulata')):window.salvaFontePrima(rs);}")
    pg.get_by_role('button',name='Segnalibro su questa pagina',exact=True).click()
    pg.get_by_role('button',name='Riprova salvataggio fonte',exact=True).wait_for()
    ok('Non salvato' in pg.locator('.fonti-contesto').inner_text(),'il guasto IndexedDB non mostra un salvataggio riuscito')
    pg.evaluate('() => {DB.salva=window.salvaFontePrima;}')
    pg.get_by_role('button',name='Riprova salvataggio fonte',exact=True).click()
    pg.get_by_text('Salvato su questo dispositivo',exact=True).wait_for()
    ok(pg.get_by_role('button',name='Vai al segnalibro PDF 7',exact=True).count()==1,'ritentativo sul dato più recente: conservato il nuovo segnalibro')
    richieste=[]
    pg.on('request',lambda r:richieste.append(r.url) if '/generateContent' in r.url or '/chat/completions' in r.url else None)
    pg.get_by_role('button',name='Verifica quello che hai studiato',exact=True).click()
    pg.get_by_role('button',name='Diagnostica senza avanzare la padronanza',exact=True).click()
    pg.wait_for_selector('.qz-domanda',timeout=20000)
    ok(pg.locator('.qz-domanda').is_visible(),'la verifica apre il motore quiz esistente dalla banca della scheda')
    ok(not richieste,'lettura e apertura del quiz non chiamano servizi AI')
    browser.close()
srv.shutdown()
if err:
    print('\n'.join('FAIL '+e for e in err)); raise SystemExit(1)
print('TUTTO OK')
