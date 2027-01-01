"""Prove dello schizzo N122: gesti, regole della coda, aspetto. Uso: mis_n122.py [cartella]"""
import sys,os; from playwright.sync_api import sync_playwright
D=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),'n122')); U='file://'+D+'/index.html?caso='
ok=ko=0
def c(n,v,x=''):
    global ok,ko; ok+=bool(v); ko+=not v; print('OK ' if v else 'NO ',n,x)
LARGO="""()=>{const W=document.documentElement.clientWidth;return [document.documentElement.scrollWidth-W,[...document.querySelectorAll('#foglio *,#menu *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&(r.right>W+1||r.left<-1)||(e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).overflowX!='visible')}).length]}"""
TOCCO="""()=>[...document.querySelectorAll('#foglio button,#foglio label.voce,#foglio select,#foglio summary,#menu button')].filter(e=>e.offsetParent&&!e.closest('#prova')).map(e=>[e.textContent.slice(0,20),e.getBoundingClientRect()]).filter(([t,r])=>r.height<43.9||r.width<43.9).map(([t,r])=>t+Math.round(r.width)+'x'+Math.round(r.height))"""
PICC="""()=>{const o=new Set();for(const e of document.querySelectorAll('#foglio *')){if(![...e.childNodes].some(n=>n.nodeType==3&&n.data.trim()))continue;const r=e.getBoundingClientRect();if(!r.width)continue;let f=parseFloat(getComputedStyle(e).fontSize);if(e.ownerSVGElement)f*=e.ownerSVGElement.getBoundingClientRect().width/200;if(f<13)o.add(e.textContent.slice(0,20)+' '+f.toFixed(1))}return [...o]}"""
CONTR="""()=>{const cv=document.createElement('canvas').getContext('2d',{willReadFrequently:true}),px=(...s)=>{cv.fillStyle='#fff';cv.fillRect(0,0,1,1);for(const c of s){cv.fillStyle=c;cv.fillRect(0,0,1,1)}return [...cv.getImageData(0,0,1,1).data].slice(0,3)},L=a=>{const v=a.map(x=>(x/=255)<=.04045?x/12.92:((x+.055)/1.055)**2.4);return .2126*v[0]+.7152*v[1]+.0722*v[2]},o=[];let m=99;
for(const e of document.querySelectorAll('#foglio *,#menu *,#avviso *')){if(![...e.childNodes].some(n=>n.nodeType==3&&n.data.trim())||!e.getBoundingClientRect().width||e.closest(':disabled'))continue;const s=[];for(let p=e;p;p=p.parentElement)s.unshift(getComputedStyle(p).backgroundColor);const f=e.ownerSVGElement?getComputedStyle(e).fill:getComputedStyle(e).color,a=L(px(...s)),b=L(px(...s,f)),k=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);m=Math.min(m,k);if(k<4.5)o.push(e.textContent.slice(0,20)+k.toFixed(2))}return [m.toFixed(2),o]}"""
with sync_playwright() as p:
    b=p.chromium.launch(); err=[]; rete=[]
    def pag(caso,w=360,hh=780,sc=0,gr=0,**k):
        g=b.new_page(viewport={'width':w,'height':hh},color_scheme='dark' if sc else 'light',**k); g.on('pageerror',lambda e:err.append(str(e))); g.on('console',lambda m:m.type=='error' and err.append(m.text)); g.on('request',lambda r:r.url.startswith('file:') or rete.append(r.url)); g.goto(U+caso); gr and g.click('#grande'); return g
    # aspetto: 5 casi x 4 misure x 2 temi x 2 testi
    mal=[];con=99;n=0
    for caso in ('prepara','uno','gemelli','due','dodici','limite','esaurito','libro'):
        for w,hh in ((360,780),(390,844),(820,1180),(1180,820)):
            for sc in (0,1):
                for gr in (0,1):
                    g=pag(caso,w,hh,sc,gr); n+=1
                    if caso not in('prepara','uno','gemelli'): g.locator('button.voce').last.click()
                    for et,js in(('largo',LARGO),('tocco',TOCCO),('piccolo',PICC),('contrasto',CONTR)):
                        v=g.evaluate(js)
                        if et=='contrasto': con=min(con,float(v[0])); v=v[1]
                        if v not in([],[0,0]): mal.append((caso,w,sc,gr,et,v))
                    g.close()
    c(f'aspetto: {n} combinazioni senza sbordi, tasti >= 44, testo >= 13 px, contrasto >= 4,5',not mal,f'contrasto minimo {con} '+str(mal[:4]))
    T=lambda g,s='#corpo':g.inner_text(s)
    men=lambda g:[x.split('\n')[0] for x in g.locator('#menu button').all_inner_texts()]
    # posto per la seconda riga (N120): il numero qui è solo una misura d'ingombro
    for w,gr in ((360,0),(360,1),(820,1)):
        g=pag('prepara',w,780,0,gr); g.evaluate("document.querySelector('.farle').textContent='Circa 130 minuti per farle'"); v=g.evaluate("()=>{const q=s=>document.querySelector(s).getBoundingClientRect(),p=q('.piede'),b=q('.piede .btn'),f=q('.farle'),c=q('.piede p');return {alto:Math.round(p.height),su:Math.round(p.height/innerHeight*100),dentro:b.right<=innerWidth&&p.bottom<=innerHeight+1,separati:b.left>=Math.max(f.right,c.right)||b.top>=f.bottom,righe:Math.round(f.height/parseFloat(getComputedStyle(document.querySelector('.farle')).lineHeight))}}")
        c(f'seconda riga a {w} px, testo {1.3 if gr else 1}',v['dentro'] and v['separati'] and v['righe']==1 and g.evaluate(LARGO)==[0,0],v); g.screenshot(path=f'n122_righe_{w}_{gr}.png'); g.close()
    # 12 argomenti
    g=pag('dodici'); c('12 argomenti: si vedono tutti, nessun «e altre»',g.locator('button.voce').count()==11 and g.locator('details .voce').count()==1 and 'e altre' not in T(g))
    g.click('[data-id=a5]'); c('menu di chi aspetta: 3 voci',men(g)==['Fai prima','Metti in pausa','Togli dalla coda'],men(g)); g.click('#menu button:has-text("Fai prima")')
    c('Fai prima: sale in «Adesso», dopo i due in corso',[x.get_attribute('data-id') for x in g.locator('.ramo').first.locator('button').all()][-1]=='a5' and 'il prossimo' in g.inner_text('[data-id=a5]'),g.inner_text('[data-id=a5]').replace('\n',' | '))
    g.click('#avviso button'); c('Annulla rimette Fai prima com’era',g.locator('.ramo').first.locator('[data-id=a5]').count()==0)
    n0=g.text_content('.anello .n'); g.click('[data-id=a3]'); c('Togli dice che le domande restano, prima di toccare','Le 6 domande già pronte restano nel quiz' in g.inner_text('#menu')); g.click('#menu button:has-text("Togli")')
    n1=g.text_content('.anello .n'); c('Togli: l’anello non perde le domande pronte',int(n1)>=int(n0),n0+'→'+n1); c('Togli: lo dice anche l’avviso','restano nel quiz' in g.inner_text('#avviso'))
    g.click('summary[data-k=pronti]'); c('Togli: sta in «Pronti» con le sue domande','6 domande pronte, tolto dalla coda' in T(g))
    g.click('#avviso button'); c('Annulla lo rimette in coda',g.locator('button[data-id=a3]').count()==1)
    g.click('[data-id=a7]'); g.click('#menu button:has-text("Togli")'); c('Togli senza domande: sparisce e lo dice',g.locator('[data-id=a7]').count()==0 and 'Non ha ancora domande' in g.inner_text('#avviso'))
    g.click('[data-id=a8]'); g.click('#menu button:has-text("pausa")'); c('Pausa su uno: gli altri vanno avanti','In pausa' in g.inner_text('[data-id=a8]') and 'Lavoro su' in T(g,'h2') ); g.click('[data-id=a8]'); c('menu di chi è in pausa',men(g)==['Riprendi','Togli dalla coda'],men(g)); g.click('#menu button:has-text("Riprendi")'); c('Riprendi: torna in coda, il prossimo','il prossimo' in g.inner_text('[data-id=a8]'))
    g.click('[data-id=a1]'); c('menu di chi è in corso: niente «Fai prima»',men(g)==['Metti in pausa','Togli dalla coda'],men(g)); g.click('#menu button:has-text("pausa")'); c('Pausa su chi è in corso: prima finisce le domande iniziate','finisco le domande iniziate' in g.inner_text('[data-id=a1]')); g.wait_for_timeout(8000); c('…poi si ferma davvero','In pausa' in g.inner_text('[data-id=a1]'),g.inner_text('[data-id=a1]').replace('\n',' | '))
    g.click('[data-k=piu]'); c('Aggiungi: stessa scelta, chi è in coda è segnato e bloccato',g.locator('label.gia').count()==11 and g.locator('label.gia input:disabled').count()==11,g.locator('label.gia').count()); g.click('label:has-text("Meiosi")'); g.click('.piede .btn'); c('Aggiunto in fondo senza uscire',g.locator('[data-id=a7]').count()==1 and 'aggiunto in fondo' in g.inner_text('#avviso')); 
    g.click('[data-k=ferma]'); g.wait_for_timeout(8000); c('Ferma tutto: tutto in pausa','Coda in pausa' in T(g,'h2'),T(g,'h2')); g.click('[data-k=ferma]'); c('Riprendi tutto','Lavoro su 2' in T(g,'h2'),T(g,'h2')); g.close()
    # tastiera
    g=pag('dodici'); g.focus('[data-id=a4]'); g.keyboard.press('Enter'); g.keyboard.press('ArrowDown'); c('tastiera: Invio apre, freccia scorre','Metti in pausa' in g.evaluate('document.activeElement.textContent')); g.keyboard.press('Escape'); c('Esc chiude e il fuoco torna alla riga',g.locator('#menu').count()==0 and g.evaluate('document.activeElement.dataset.id')=='a4'); g.wait_for_timeout(3200); c('il fuoco resta mentre la coda va avanti',g.evaluate('document.activeElement.dataset.id')=='a4'); g.close()
    # limite, esaurito, due, prepara
    g=pag('limite'); a=T(g,'.anello .n') if 0 else g.text_content('.anello .n'); g.wait_for_timeout(3000); c('limite: dice l’ora e non va avanti','18:40' in T(g,'h2') and g.text_content('.anello .n')==a); g.click('[data-id=a6]'); g.click('#menu button:has-text("Fai prima")'); c('limite: si riordina lo stesso',g.locator('.ramo').first.locator('[data-id=a6]').count()==1); g.click('[data-k=ferma]'); c('limite: Ferma tutto','Coda in pausa' in T(g,'h2')); g.close()
    g=pag('limite'); g.click('[data-id=a2]'); g.click('#menu button:has-text("Togli")'); g.click('summary[data-k=pronti]'); c('limite: togliere chi era in corso vale subito','Biologia, 6 domande pronte, tolto' in T(g) and 'iniziate' not in T(g)); g.close()
    g=pag('esaurito'); c('senza altre domande: detto a parole','non escono altre domande valide' in g.inner_text('[data-id=a3]')); g.click('[data-id=a3]'); c('…e si può riprovare o togliere',men(g)==['Riprova','Togli dalla coda'],men(g)); g.keyboard.press('Escape')
    g.evaluate("for(let i=0;i<80;i++)passo()"); c('fine con uno da guardare','Fatto, con 1 argomento da guardare' in T(g,'h2') and 'Mancano 3' in T(g),T(g,'.capo').replace('\n',' | ')); g.close()
    g=pag('due'); g.evaluate("for(let i=0;i<80;i++)passo()"); c('fine pulita','22 domande pronte su 2 argomenti' in T(g,'h2'),T(g,'h2')); g.close()
    g=pag('prepara'); c('Prepara: oggi divisa in Biologia e Fisica, già scelta',g.locator('.rami:not([hidden]) .testa').all_inner_texts()==['Biologia','Fisica'] and '6 argomenti, 63 domande' in T(g,'.piede'),T(g,'.piede').replace('\n',' | ')); g.click('.rami:not([hidden]) label.testa:has-text("Fisica")'); c('la materia si toglie in un tocco','3 argomenti' in T(g,'.piede')); g.click('.rami:not([hidden]) label.testa:has-text("Fisica")'); g.click('.piede .btn'); c('Genera: una coda sola con le due materie',[x for x in g.locator('.ramo h3').all_inner_texts()],[x.replace('\n',' ') for x in g.locator('.ramo h3').all_inner_texts()]); g.close()
    g=pag('prepara'); R=lambda:T(g,'.piede p'); St=lambda:g.evaluate("(()=>{const c=document.querySelector('.capogiorno input');return c.indeterminate?'meta':c.checked?'tutto':'niente'})()"); v=[(St(),R())]
    for _ in range(3): g.click('.capogiorno label >> nth=0'); v.append((St(),R()))
    c('casella della giornata: a tre stati',v==[('meta','6 argomenti, 63 domande'),('tutto','7 argomenti, 63 domande, 1 già pronto'),('niente','Scegli almeno un argomento'),('tutto','7 argomenti, 63 domande, 1 già pronto')],v)
    g.click('.capogiorno label >> nth=1'); a=R(); c('Domani si aggiunge in un tocco anche chiusa',a=='12 argomenti, 123 domande, 1 già pronto' and not g.locator('#g-domani').is_visible(),a); g.click('.apre >> nth=1'); c('la freccia apre e non sceglie',g.locator('#g-domani').is_visible() and R()==a); c('coi numeri più lunghi non sborda',g.evaluate(LARGO)==[0,0]); g.close()
    g=pag('uno'); c('un piano solo: niente nome della materia nella scelta','Biologia' not in T(g) and g.locator('.testa').count()==0); g.click('.piede .btn'); c('…e nemmeno nella coda','Biologia' not in T(g) and 'Da fare' in T(g)); g.close()
    g=pag('gemelli'); c('due piani di Biologia: si distinguono dal titolo del piano',g.locator('.rami:not([hidden]) .testa').all_inner_texts()==['Primo parziale\nBiologia','Esame di febbraio\nBiologia']); g.click('.piede .btn'); c('…anche nella coda','Esame di febbraio' in T(g) and 'Primo parziale, ' in T(g),[x.replace('\n',' ') for x in g.locator('.ramo h3').all_inner_texts()]); g.close()
    g=pag('libro'); c('libro che non si scarica: dice quale, il resto va avanti','Il libro di Fisica non si scarica. Il resto va avanti.' in T(g) and 'Lavoro su «Membrana' in T(g,'h2')); g.click('[data-id=a5]'); c('…menu',men(g)==['Riprova il libro','Togli dalla coda'],men(g)); g.keyboard.press('Escape'); g.click('[data-k=libro]'); c('…Riprova li rimette in coda','non si scarica' not in T(g) and 'aspetta il libro' not in T(g)); g.close()
    g=pag('libro'); g.evaluate("for(let i=0;i<90;i++)passo()"); c('…se resta rotto, alla fine lo dice','Fatto, con 3 argomenti da guardare' in T(g,'h2') and 'Controlla la connessione' in T(g),T(g,'.capo').replace('\n',' | ')); g.close()
    g=pag('dodici',reduced_motion='reduce'); g.click('[data-id=a4]'); c('riduci movimento: nessuna animazione',g.evaluate("document.getAnimations().length")==0); g.close()
    c('nessun errore in pagina',not err,err[:3]); c('nessuna richiesta di rete',not rete,rete[:3]); b.close()
print(f'{ok} su {ok+ko}'); sys.exit(ko>0)
