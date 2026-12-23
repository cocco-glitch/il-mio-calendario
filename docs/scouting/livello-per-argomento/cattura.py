"""Misura (non test): percorre lezioni vere nell'artefatto con un `sample` finto e registra ogni prompt. 0 chiamate a pagamento.
dati.json (mai nel repo: testo dei libri) = [{id, materia, nome, stampDa, pagine: [testo]}]. Build prima: node build.mjs && node build-artefatto.mjs.
Uso: python3 cattura.py <cartella con dati.json>  → chiamate.json lì"""
import json,sys,os,re
RAD=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..'); sys.path.insert(0,RAD+'/test')
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA
S=sys.argv[1]; D=json.load(open(S+'/dati.json'))
C={'spesa':['Il ruolo dello Stato per gli economisti classici','La redistribuzione della ricchezza','La crescita della spesa pubblica dal 1870','Le guerre mondiali e la spesa pubblica','La spesa durante la Grande Depressione','La politica keynesiana della domanda aggregata','Le opinioni sul livello della spesa negli anni Cinquanta','La programmazione e i sistemi di bilancio'],
 'neuro':['Glial cells and neurons','Structure of the neuron','Myelin sheath','Membrane potential and resting potential','Action potential','Synapse and reuptake','Neurotransmitters','Agonists and antagonists'],
 'gdp':['Definition of GDP','Components of GDP on the demand side','Business investment and inventories','Government spending and transfer payments','Trade balance','GDP on the supply side','The problem of double counting','GNP, NNP and national income'],
 'fisica':['Newton’s second law','Force, mass and acceleration','Weight and mass','Free fall','Net external force','Free-body diagrams','Rocket sled example','Solving problems with the second law']}
SAMPLE="""window.__c=[]; window.claude={use:async c=>c!=='sample'?null:async(turni,o)=>{ const m=turni.map(t=>typeof t.content==='string'?t.content:(t.content||[]).filter(x=>x.type==='text').map(x=>x.text).join('\\n')).join('\\n');
 const tipo=/Dividi queste pagine/.test(m)?'dividi':/domande di verifica/.test(m)?'domande':/Spiega il concetto/.test(m)?'spiega':'altro'; let t='{}';
 if(tipo==='domande') t=JSON.stringify({domande:[1,2,3,4].map(i=>({q:'Domanda '+i+' sul concetto?',opts:['Prima scelta','Altra scelta','Terza scelta','Quarta scelta'],giusta:'Altra scelta',spieg:'Vero.'})),perche:{q:'Perché?',attesa:'Perché sì.'}});
 if(tipo==='spiega'){ const pg=[...m.split('\\n\\n').join('\\n').matchAll(/^\\[p\\. (\\d+)\\]\\n(.+)$/gm)], out=[]; let tot=0; for(const [,n,x] of pg){ const f=x.split(/(?<=\\.)\\s+/); for(let i=0;i<f.length&&tot<2150;i+=3){ const q=f.slice(i,i+3).join(' ').replace(/\\.$/,'')+' [p. '+n+'].'; out.push(q); tot+=q.length; } } t=out.join('\\n\\n'); }
 window.__c.push({tipo,liv:o.modelTier,n:m.length,m,out:t.length}); if(o.onText) o.onText({text:t,delta:t}); return {text:t,modelTierApplied:o.modelTier,modelApplied:'finto'}; }};"""
srv,base=servi(RAD+'/dist-artefatto'); ris={}
with sync_playwright() as p:
    b=p.chromium.launch()
    for modo in ('piano','libero'):
        for d in D:
            ctx=b.new_context(viewport={'width':360,'height':780},locale='it-IT',timezone_id='Europe/Rome',service_workers='block'); ctx.add_init_script(SAMPLE); ctx.add_init_script(MASCOTTE_SPENTA); g=ctx.new_page(); pe=[]; g.on('pageerror',lambda e:pe.append(str(e)[:200]))
            g.goto(base+'index.html'); g.wait_for_selector('.tabbar')
            n=len(d['pagine'])
            g.evaluate("""async ([d,n,cc])=>{ document.querySelectorAll('.aiuto,.foglio-sfondo').forEach(x=>x.remove()); await caricaFontiStudio();
              await Promise.all([Stato.salva({id:'lb-'+d.id,type:'libro',updatedAt:0,nome:d.nome,materia:d.materia,fonte:'auto',mappa:{fonte:'mano',affidabilita:'esatta',tratti:[{pdfDa:1,pdfA:n,stampDa:d.stampDa}]},pdf:[{nome:d.id+'.pdf',id:'locale-'+d.id,versione:'v1',pagine:n}]}),TestoPdf.inCache('bib:locale-'+d.id,'eol',d.pagine)]);
              await caricaChunk('lezione.js',()=>typeof Lezione!=='undefined'); Lezione.apri('lb-'+d.id,d.pagine.map((_,i)=>i+1),{titolo:d.nome,materia:d.materia,...(cc?{concetti:cc}:{})}); }""",[d,n,C[d['id']] if modo=='piano' else None])
            if modo=='libero':
                g.wait_for_function("()=>window.__c.some(x=>x.tipo==='dividi')",timeout=20000)
            else:
                g.wait_for_selector('.lz-testo .linguetta',timeout=20000)
                while True:
                    g.wait_for_function("()=>document.querySelectorAll('.lz-dom button, .lz-dom textarea').length>3",timeout=20000)
                    if g.locator('.lz-nav .btn:not(.neutro)').inner_text()=='Fine': break
                    pos=g.locator('.lz-pos').inner_text(); g.locator('.lz-nav .btn:not(.neutro)').click(); g.wait_for_function("p=>document.querySelector('.lz-pos').innerText!==p",arg=pos)
                g.wait_for_load_state('networkidle')
            ris[modo+'|'+d['id']]=g.evaluate('()=>window.__c'); print(modo,d['id'],[(x['tipo'],x['n']) for x in ris[modo+'|'+d['id']]],pe[:1],flush=True); ctx.close()
    b.close()
json.dump(ris,open(S+'/chiamate.json','w'),ensure_ascii=False)
