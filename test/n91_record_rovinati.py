"""N91 (1/1/2027): memorie, carte e appunti rovinati per le strade vere dell'app. 26 forme di memoria (assente, vuota, senza data, senza ripassi, registro rotto, `sp` rotto…), arrivate dal disco, da un'unione,
da «Ripristina tutto» e da «Solo mancanti», per 7 operazioni; 7 carte rotte, 5 appunti rotti. Nessun errore, e la carta resta una. Ha trovato il salvataggio che cadeva con una memoria senza numero di ripassi.
Chiama le funzioni dell'app, non i pulsanti (quelli: n91_pulsanti.py, n91_backup.py). I casi di N99, già rotti prima di N91, sono elencati: se uno guarisce la prova lo dice e va tolto dall'elenco."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi
srv, base = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:600]), flush=True)
    if not c: err.append(m)
N99 = {'logTesto|%s|voto' % x for x in ('disco', 'unisci', 'ripristina', 'mancanti')} | {'appunto altNumero'}
JS = r"""async () => { const out={}, F={
  assente:null, vuota:{_solo:1}, senzaData:{updatedAt:undefined}, dataTesto:{updatedAt:'ieri'}, dataNaN:{updatedAt:null}, senzaN:{n:undefined}, nTesto:{n:'2'}, nZero:{n:0,log:[]}, senzaLog:{log:undefined}, logNull:{log:null}, logTesto:{log:'x'}, logRotto:{log:[null,'a',[3],['2026-12-30',3]]},
  senzaEr:{er:undefined}, erTesto:{er:'boh'}, senzaDS:{d:undefined,s:undefined}, senzaDue:{due:undefined,ultimo:undefined}, dueRotta:{due:'domani'}, toltiRotti:{tolti:'x'}, spVuoto:{sp:[]}, spNull:{sp:null}, spTesto:{sp:'x'}, spStr:{sp:['1','ieri']}, spMezzo:{sp:[2]}, spFuturo:{sp:[2,9e15]}, eliminata:{deleted:true}, sana:{} };
 let k=0; const q=[['Dove filtra il rene?','nel glomerulo'],['What is demand?','willingness to buy']], pul=s=>JSON.parse(JSON.stringify(s));
 const mem=(id,x)=>x===null?null:x._solo?{id:'mem-cr-'+id,type:'memoria'}:{id:'mem-cr-'+id,type:'memoria',er:'carta:'+id,d:5,s:7,due:'2027-01-04',ultimo:'2026-12-30',n:2,lapsi:0,log:[['2026-12-28',3],['2026-12-30',3]],updatedAt:Date.now()-5000,...x};
 const entra=async (m,come)=>{ if(!m) return; if(come==='disco') Stato.rec.set(m.id,pul(m)); else Stato.unisci([pul(m)],come); await Stato.scritto(); };
 const vedi=ap=>{ const c=Stato.tutti('carta').filter(c=>(c.mazzo||'').includes(ap)); return c.map(c=>{ const m=Stato.prendi('mem-cr-'+c.id); return [c.f,c.r,m?[m.n??null,(Array.isArray(m.log)?m.log.length:-1),m.s??null,m.due??null]:0]; }).sort((a,b)=>JSON.stringify(a)<JSON.stringify(b)?-1:1); };
 const err=[]; window.addEventListener('error',e=>err.push(e.message)); window.addEventListener('unhandledrejection',e=>err.push(String(e.reason&&e.reason.message||e.reason)));
 for (const [nome,x] of Object.entries(F)) for (const come of ['disco','unisci','ripristina','mancanti']) for (const op of ['riscritta','copia','copiaDiCopia','principaleVia','unione','ricuci','voto']) {
  k++; const ap='r'+k, id='ap-'+ap, [f,r]=q[k%2], riga=f+' :: '+r, e0=err.length; let esito;
  try { Appunti.salva(Appunti.nuovo({id,titolo:'T',testo:'base\n'+riga})); const c=Stato.tutti('carta').find(c=>c.mazzo==='mz-'+id), m=mem(c.id,x); await entra(m,come);
   const alt=(i,da,t)=>Appunti.salva({...Stato.prendi(id),id:i,alt:da,titolo:'T (altra versione)',testo:t});
   if(op==='riscritta') Appunti.salva({...Stato.prendi(id),testo:'base\n'+f.replace('?',' x?')+' :: '+r});
   if(op==='copia'||op==='copiaDiCopia') { alt(id+'-b',id,'base\n'+riga+'\ncopia'); Appunti.salva({...Stato.prendi(id),testo:'base'}); }
   if(op==='copiaDiCopia') { alt(id+'-a',id+'-b','base\n'+riga+'\naltra'); Appunti.salva({...Stato.prendi(id)}); Appunti.salva({...Stato.prendi(id+'-b')}); }
   if(op==='principaleVia') { alt(id+'-b',id,'base\n'+riga+'\ncopia'); Appunti.elimina(Stato.prendi(id)); }
   if(op==='unione') { const b=mem(c.id,{n:3,log:[['2026-12-28',3],['2026-12-30',3],['2026-12-31',2]],ultimo:'2026-12-31',updatedAt:Date.now()-9000}); Stato.unisci([b]); }
   if(op==='ricuci') { Appunti.salva({...Stato.prendi(id),testo:'base\n'+f.replace('?',' x?')+' :: '+r}); if(m) Stato.unisci([{...pul(m),updatedAt:Date.now()+50}]); }
   if(op==='voto') { const v=Carte.valuta({c:Stato.prendi(c.id),rev:false},3); v.annulla(); Carte.valuta({c:Stato.prendi(c.id),rev:false},2); }
   await Stato.scritto(); esito=vedi(ap); } catch(e) { esito='ERRORE '+e.message; }
  if(err.length>e0) esito=[esito,'pagina: '+err.slice(e0).join(';')]; out[nome+'|'+come+'|'+op]=esito;
  for (const r of [...Stato.rec.values()]) if (r.type==='memoria'||(r.mazzo||'').includes(ap)||String(r.id).includes(ap)) Stato.rec.delete(r.id); }
 // carta senza id, senza mazzo, senza fronte o retro; appunto rovinato
 for (const [nome,c] of Object.entries({senzaId:{id:undefined},senzaMazzo:{mazzo:undefined},senzaF:{f:undefined},senzaR:{r:undefined},rNull:{r:null},verso:{deleted:true,verso:'cr-niente'},versoSe:{deleted:true,verso:'cr-rotta'}})) for (const come of ['disco','unisci','ripristina']) { k++; const ap='r'+k,id='ap-'+ap; let esito; try {
   Appunti.salva(Appunti.nuovo({id,titolo:'T',testo:'base\n'+q[0].join(' :: ')})); await entra({id:'cr-rotta',type:'carta',mazzo:'mz-'+id,f:'Che cos’è?',r:'boh',updatedAt:5,...c},come); await entra(mem('cr-rotta',{}),come);
   Appunti.salva({...Stato.prendi(id),id:id+'-b',alt:id,testo:'base\n'+q[0].join(' :: ')+'\nx'}); Appunti.salva({...Stato.prendi(id)}); Appunti.elimina(Stato.prendi(id)); await Stato.scritto(); esito=vedi(ap); } catch(e) { esito='ERRORE '+e.message; } out['carta '+nome+'|'+come]=esito; for (const r of [...Stato.rec.values()]) if (r.type==='memoria'||(r.mazzo||'').includes(ap)||String(r.id).includes(ap)||r.id==='cr-rotta') Stato.rec.delete(r.id); }
 for (const [nome,a] of Object.entries({altSe:{alt:'SE'},altNiente:{alt:'ap-niente'},altGiro:{alt:'GIRO'},altNumero:{alt:3},testoNull:{testo:null}})) { k++; const id='ap-r'+k; let esito; try {
   const x={...Appunti.nuovo({id,titolo:'T',testo:'base\n'+q[0].join(' :: ')}),...a}; if(a.alt==='SE') x.alt=id; if(a.alt==='GIRO') { x.alt=id+'-g'; Stato.rec.set(id+'-g',{...pul(x),id:id+'-g',alt:id}); } Stato.rec.set(id,pul(x)); Appunti.salva({...Stato.rec.get(id)}); if(a.alt==='GIRO') Appunti.salva({...Stato.rec.get(id+'-g')}); await Stato.scritto(); esito=vedi('r'+k); } catch(e) { esito='ERRORE '+e.message; } out['appunto '+nome]=esito; }
 return out; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(service_workers='block', viewport={'width': 360, 'height': 780}).new_page(); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    r = pg.evaluate(JS); b.close()
rotto = {k for k, v in r.items() if 'ERRORE' in str(v) or 'pagina: ' in str(v)}; mem = {k: v for k, v in r.items() if k.count('|') == 2 and k not in rotto}
ok(len(r) == 754, '754 casi provati', len(r)); ok(not rotto - N99, 'nessun errore oltre ai 5 di N99', [(k, r[k]) for k in sorted(rotto - N99)][:4]); ok(not N99 - rotto, 'i casi di N99 sono ancora quelli: se uno è guarito va tolto dall’elenco', sorted(N99 - rotto))
ok(len(mem) == 724 and all(len(v) == 1 for v in mem.values()), 'memoria rovinata: la carta resta, una sola, dopo ogni operazione', [(k, v) for k, v in mem.items() if len(v) != 1][:4])
srv.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
