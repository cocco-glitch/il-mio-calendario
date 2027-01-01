import json,gzip
from foto import *
GIRO='''(F)=>new Promise(ok=>{const B=BUSSOLA,k0=B.tuttoK(),d=[],ms=[];let t0=0,p=0;B.stat.max=0;const q=t=>{if(!t0)t0=t;if(p)d.push(t-p);p=t;ms.push(B.stat.ms);const s=(t-t0)/1000;if(s>4)return ok({d,ms,max:B.stat.max});const f=F[0]*Math.pow(F[1]/F[0],(1-Math.cos(s*Math.PI/2))/2);B.cam={x:Math.sin(s*1.7)*F[2],y:Math.cos(s*1.3)*F[2],k:k0*f};requestAnimationFrame(q)};requestAnimationFrame(q)})'''
def riass(r):
    d=sorted(r['d']); m=sorted(r['ms']); return 'fps medi %.0f | fotogramma p95 %.1f ms | nomi max %d'%(1000*len(d)/sum(d),d[int(len(d)*.95)],r['max'])
with sync_playwright() as s:
    b=s.chromium.launch()
    x=b.new_context(viewport={'width':1180,'height':820},device_scale_factor=2); p=x.new_page(); p.set_content('<canvas width=2360 height=1300 style="width:1180px;height:650px">'); x.new_cdp_session(p).send('Emulation.setCPUThrottlingRate',{'rate':4}); print('tetto del banco (canvas iPad che cambia solo colore):',round(p.evaluate('''()=>new Promise(ok=>{const g=document.querySelector('canvas').getContext('2d');let n=0,a=0;const q=t=>{a=a||t;if(t-a>2500)return ok(n*1000/(t-a));n++;g.fillStyle=n%2?'#eee':'#ddd';g.fillRect(0,0,2360,1300);requestAnimationFrame(q)};requestAnimationFrame(q)})''')),'fps'); x.close()
    for nome,w,h in(('telefono 360x740',360,740),('iPad 1180x820',1180,820)):
        p=pagina(b,w,h,scala=2); c=p.context.new_cdp_session(p); c.send('Emulation.setCPUThrottlingRate',{'rate':4}); print('##',nome,'pianta',round(p.evaluate('BUSSOLA.L.ms')),'ms a CPU piena')
        for t,f in(('tutto il libro in vista',[1,1.3,40]),('dal libro intero ai termini',[1,16,500]),('vicino',[8,14,700])): print('  ',t,'->',riass(p.evaluate(GIRO,f)))
        p.evaluate("BUSSOLA.accendi(BUSSOLA.L.A.find(a=>a.nome=='mitochondria'))"); p.wait_for_timeout(500); print('   mitocondri accesi ->',riass(p.evaluate(GIRO,[1,2.2,120])))
        p.evaluate('location.reload()'); p.wait_for_function('window.BUSSOLA&&BUSSOLA.L&&BUSSOLA.stat.nomi>0'); print('   pianta a CPU 4x',round(p.evaluate('BUSSOLA.L.ms')),'ms')
    # gesti veri (tocchi CDP), senza rallentamento
    p=pagina(b,360,740); c=p.context.new_cdp_session(p); st=lambda:p.evaluate('({...BUSSOLA.cam,k0:BUSSOLA.tuttoK()})'); T=lambda t,l:c.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[{'x':x,'y':y,'id':i} for i,(x,y) in enumerate(l)]}); es=[]
    a=st(); T('touchStart',[(150,380),(210,380)]); [T('touchMove',[(150-i*8,380),(210+i*8,380)]) for i in range(1,9)]; T('touchEnd',[]); p.wait_for_timeout(100); z=st(); es.append(('pizzico: zoom x%.2f (attese x3.13)'%(z['k']/a['k']),abs(z['k']/a['k']-188/60)<.1))
    T('touchStart',[(180,400)]); [T('touchMove',[(180-i*10,400)]) for i in range(1,7)]; T('touchEnd',[]); p.wait_for_timeout(100); y=st(); es.append(('trascina: %.0f px'%((y['x']-z['x'])*z['k']),45<(y['x']-z['x'])*z['k']<62))
    p.click('#tutto'); p.wait_for_timeout(450); a=st()
    for _ in (0,1): T('touchStart',[(40,170)]); T('touchEnd',[]); p.wait_for_timeout(60)
    p.wait_for_timeout(450); z=st(); es.append(('doppio tocco: x%.2f'%(z['k']/a['k']),abs(z['k']/a['k']-2)<.05))
    p.click('#piu'); p.wait_for_timeout(400); y=st(); es.append(('tasto piu x%.2f'%(y['k']/z['k']),y['k']>z['k']*1.5)); p.click('#meno'); p.wait_for_timeout(400); es.append(('tasto meno',abs(st()['k']-z['k'])<.01)); p.click('#tutto'); p.wait_for_timeout(400)
    for num,i in (('cap 30',29),('cap 4',3)):
        p.evaluate("i=>{BUSSOLA.cam={x:BUSSOLA.L.C[i].x,y:BUSSOLA.L.C[i].y-40,k:BUSSOLA.tuttoK()*2.2}}",i); p.wait_for_timeout(400); q=p.evaluate("i=>{const o=BUSSOLA.L.C[i],c=BUSSOLA.cam,[W,H]=BUSSOLA.W,r=document.getElementById('c').getBoundingClientRect();return [(o.x-c.x)*c.k+W/2+r.left,(o.y-c.y)*c.k+H/2+r.top]}",i); p.touchscreen.tap(*q); p.wait_for_timeout(450); es.append(('tocco '+num+' -> '+p.inner_text('#scheda h2'),p.is_visible('#scheda'))); p.click('[aria-label="Chiudi la scheda"]'); p.wait_for_timeout(400)
    p.focus('#c'); p.keyboard.press('+'); p.wait_for_timeout(400); k=st()['k']; p.keyboard.press('0'); p.wait_for_timeout(400); es.append(('tastiera + e 0',k>st()['k']*1.3))
    dim=p.evaluate("[...document.querySelectorAll('button,input,#libri li')].filter(x=>x.offsetParent).map(x=>[x.id||x.textContent.slice(0,20),x.offsetWidth,x.offsetHeight]).filter(x=>x[1]<44||x[2]<44)"); es.append(('tasti sotto 44 px: %s'%dim,not dim)); es.append(('nessuno scorrimento laterale',p.evaluate('document.documentElement.scrollWidth<=innerWidth')))
    MOTO='''()=>new Promise(ok=>{const c=document.getElementById('vivo'),h=()=>{const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let s=0;for(let i=3;i<d.length;i+=4)if(d[i])s=(s*31+i)%1e9;return s};const a=h();setTimeout(()=>ok([a,h()]),400)})'''
    p.wait_for_timeout(2300); m=p.evaluate(MOTO); es.append(('a riposo si muove %s'%m,m[0]!=m[1] and m[0]>0)); p.err=[e for e in p.err if 'willReadFrequently' not in e]; es.append(('errori %s, richieste esterne %s'%(p.err,p.fuori),not p.err and not p.fuori))
    p=pagina(b,820,1180); p.evaluate("BUSSOLA.scegli(BUSSOLA.L.C[40]);document.querySelectorAll('#libri li')[1].click()"); p.wait_for_function("BUSSOLA.L.D.id=='psicologia'"); p.wait_for_timeout(600); z=p.evaluate('({...BUSSOLA.cam,k0:BUSSOLA.tuttoK()})'); es.append(('cambio libro durante il volo: centrato %s'%z,z['x']==0 and z['y']==0 and abs(z['k']-z['k0'])<1e-6))
    for n in('mitochondria','apoptosis','plasma membrane'):
        for w,h in((360,740),(1180,820),(820,1180)):
            p.set_viewport_size({'width':w,'height':h}); p.evaluate("async n=>{if(BUSSOLA.L.D.id!='biologia'){document.querySelectorAll('#libri li')[0].click();await new Promise(r=>setTimeout(r,300))}BUSSOLA.accendi(BUSSOLA.L.A.find(a=>a.nome==n))}",n); p.wait_for_timeout(700); m=p.evaluate('BUSSOLA.mancano()'); es.append(('%s a %d: legami funzionali senza nome %s'%(n,w,m),not m)); es.append(('   e il nome dell argomento si legge',p.evaluate('BUSSOLA.nomeC()')))
    p=pagina(b,360,740,reduced_motion='reduce'); p.wait_for_timeout(2300); m=p.evaluate(MOTO); es.append(('riduci movimento: fermo %s'%m,m==[0,0]))
    for t,o in es: print('OK  ' if o else 'NO  ',t)
    b.close()
import os
for g in(['mondo.js'],['legami-a-mano.js'],['stile.css','index.html'],['dati-biologia.js'],['dati-psicologia.js']): print(g,sum(len(gzip.compress(open(Q+'pagina/'+f,'rb').read(),9)) for f in g),'B gz')
