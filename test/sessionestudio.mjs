// Sessione aperta: tempo attivo e modifiche del residuo attraverso il contratto pubblico puro.
import fs from 'node:fs';import vm from 'node:vm';import ts from 'typescript';
const sb={console};vm.createContext(sb);
vm.runInContext(ts.transpileModule(fs.readFileSync('src/07-studiaora.ts','utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2020}}).outputText,sb);
for(const f of ['07-motorestudio.ts','07-sessionestudio.ts']){
  const p='src/su-richiesta/'+f;if(fs.existsSync(p))vm.runInContext(ts.transpileModule(fs.readFileSync(p,'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2020}}).outputText,sb);
}
const S=vm.runInContext('typeof SessioneStudio === "undefined" ? null : SessioneStudio',sb);
let ok=0,ko=0;
const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error('atteso '+JSON.stringify(b)+', ottenuto '+JSON.stringify(a));};
function t(n,f){try{f();ok++;console.log('  ✓ '+n);}catch(e){ko++;console.log('  ✗ '+n+' — '+e.message);}}
const sessione=()=>({id:'sor-1',type:'sessioneora',updatedAt:0,inizio:1000,minuti:50,obiettivo:'ordinaria',pref:{quiz:true,carte:true,appunti:true},
  voci:[{tipo:'quiz',id:'a',scelta:'a',titolo:'Quiz A',sotto:'',min:10,metodo:'quiz',livello:2},{tipo:'scheda',id:'b',scelta:'b',titolo:'Fonte B',sotto:'',min:20,metodo:'fonte',livello:5}]});
t('pausa e ripresa contano soltanto il tempo attivo e non mutano la sessione originale',()=>{
  const s=sessione(),prima=JSON.stringify(s);
  const iniziata=S.inizia(s,0,1000),pausa=S.pausa(iniziata,61000),ripresa=S.riprendi(pausa,121000),fatta=S.fatto(ripresa,0,181000);
  eq(JSON.stringify(s),prima);eq(pausa.voci[0].sec,60);eq(pausa.pausaDal,61000);
  eq(fatta.voci[0].sec,120);eq(fatta.voci[0].fatto,true);eq(fatta.voci[1].fatto,undefined);
});
t('ridurre il tempo ricompone per priorità senza ripetere il fatto né comprimere la lettura residua',()=>{
  const s=sessione();s.voci[0].fatto=true;s.voci[0].sec=600;s.voci[1].avviata=1000;s.attiva=1;
  const cand=[
    {id:'a',livello:2,ind:1,metodo:'quiz',min:10,motivo:'ripasso',voce:s.voci[0]},
    {id:'b',livello:5,ind:1,metodo:'fonte',min:20,motivo:'nuovo',voce:s.voci[1]},
    {id:'c',livello:1,ind:1,metodo:'quiz',min:5,motivo:'errore sicuro',voce:{tipo:'quiz',id:'c',titolo:'Urgente C',sotto:'',min:5}},
    {id:'d',livello:2,ind:1,metodo:'carte',min:5,motivo:'scadute',voce:{tipo:'carte',id:'d',titolo:'Ripasso D',sotto:'',min:5}}
  ];
  const r=S.riduci(s,15,cand,121000);
  eq(r.voci.filter(v=>v.scelta).map(v=>v.scelta),['a','c','d']);
  eq(r.minutiRimanenti,15);eq(r.differite.find(v=>v.id==='b').sec,120);
  eq(r.voci.filter(v=>!v.fatto && !v.esclusa).reduce((n,v)=>n+v.min,0),15);
  eq(r.esclusi.some(x=>x.titolo==='Fonte B' && /18 min/.test(x.perche)),true);
  eq(s.voci[1].avviata,1000);
});
t('già studiato esclude con un motivo senza marcare fatto e sopravvive alla ricomposizione',()=>{
  const s=S.escludi(S.inizia(sessione(),1,1000),1,'Già studiato dal manuale',61000);
  eq(s.voci[1].fatto,undefined);eq(s.voci[1].sec,60);eq(s.voci[1].esclusa,'Già studiato dal manuale');
  const c={id:'b',livello:5,ind:0,metodo:'fonte',min:20,motivo:'nuovo',voce:s.voci[1]};
  const r=S.riduci(s,25,[c],62000);
  eq(r.voci.filter(v=>v.scelta==='b').length,1);eq(r.voci.find(v=>v.scelta==='b').esclusa,'Già studiato dal manuale');
  eq(r.esclusi.some(x=>x.perche==='Già studiato dal manuale'),true);
  let rifiuto=false;try{S.escludi(sessione(),0,'',1000);}catch(_){rifiuto=true;}eq(rifiuto,true);
});
t('sostituire una sola attività rispetta il tempo residuo e conserva le altre attività',()=>{
  const s=sessione(),c={id:'c',livello:4,ind:1,metodo:'quiz',min:5,motivo:'errori aperti',voce:{tipo:'quiz',id:'c',titolo:'Alternativa C',sotto:'',min:5}};
  const lunga={...c,id:'lunga',min:30};
  eq(S.alternative(s,1,[lunga,c]).map(x=>x.id),['c']);
  const r=S.sostituisci(s,1,c,1000);
  eq(r.voci[0],s.voci[0]);eq(r.voci[1].scelta,'c');eq(r.differite[0].id,'b');
  eq(r.voci[1].fatto,undefined);eq(r.voci[1].min,5);
  let rifiuto=false;try{S.sostituisci(s,1,lunga,1000);}catch(_){rifiuto=true;}eq(rifiuto,true);
});
t('riprendere privilegia l’attività attiva; un’attività esclusa non ricompare e una sessione chiusa resta invariata',()=>{
  const s=sessione();s.attiva=1;
  const prossima=vm.runInContext('voceDaRiprendere',sb);
  eq(prossima(s),1);s.voci[1].esclusa='Già studiato';eq(prossima(s),0);
  const chiusa=S.chiudi(S.inizia(sessione(),0,1000),61000);
  eq(S.riduci(chiusa,5,[],121000),chiusa);eq(S.fatto(chiusa,0,121000),chiusa);eq(S.chiudi(chiusa,121000),chiusa);
  const esclusa=S.escludi(sessione(),1,'Già studiato',1000);
  eq(S.escludi(esclusa,1,'Già studiato',2000),esclusa);
});
t('solo l’esito completo del tentativo collegato conclude l’attività, una volta sola e con annullo selettivo',()=>{
  const s=S.inizia(sessione(),0,1000);s.voci[0].quizSessione='qs-a';
  eq(S.completaQuiz(s,'qs-a',false,61000),s);
  const c=S.completaQuiz(s,'qs-a',true,61000);eq(c.voci[0].fatto,true);eq(c.voci[0].sec,60);eq(c.voci[0].esitoQuiz,'qs-a');
  eq(S.completaQuiz(c,'qs-a',true,121000),c);
  const ritirata=S.annullaQuiz(c,'qs-a');eq(ritirata.voci[0].fatto,false);eq(ritirata.voci[0].sec,60);
  const manuale=S.fatto(S.fatto(c,0,121000),0,122000);
  eq(S.annullaQuiz(manuale,'qs-a'),manuale);
  const altra=JSON.parse(JSON.stringify(c));altra.voci[0].esitoQuiz='qs-b';eq(S.annullaQuiz(altra,'qs-a'),altra);
});
t('ripristinare un’attività sostituita recupera tempo e tentativo senza duplicare la voce differita',()=>{
  const s=S.inizia(sessione(),1,1000);s.voci[1].quizSessione='qs-parziale';
  const e={id:'e',livello:6,ind:0,metodo:'quiz',min:3,motivo:'alternativa',voce:{tipo:'quiz',id:'e',titolo:'Alternativa E',sotto:'',min:3}};
  const sost=S.sostituisci(s,1,e,121000);
  const b={id:'b',livello:5,ind:0,metodo:'fonte',min:20,motivo:'fonte',voce:{tipo:'scheda',id:'b',titolo:'Fonte B',sotto:'',min:20}};
  const alternative=S.alternative(sost,1,[b]);eq(alternative.length,1);eq(alternative[0].min,18);
  const r=S.sostituisci(sost,1,alternative[0],121000);
  eq([r.voci[1].sec,r.voci[1].quizSessione,r.voci[1].min],[120,'qs-parziale',18]);
  eq(r.differite.filter(v=>v.scelta==='b').length,0);
});
// U-193 (09/12): tutte le pause avevano la stessa chiave «pausa:☕ Pausa»: la seconda non partiva e «Riduci» le toglieva tutte dopo la prima
const M=vm.runInContext('typeof MotoreStudio === "undefined" ? null : MotoreStudio',sb);
const molti=()=>Array.from({length:8},(_,k)=>({id:'q'+k,livello:2,ind:k,metodo:'quiz',min:10,motivo:'ripasso',voce:{tipo:'quiz',id:'q'+k,titolo:'Quiz '+k,sotto:'',min:10}}));
t('U-193: ogni pausa della proposta ha una chiave sua',()=>{
  const p=M.componi('ordinaria',120,{quiz:true,carte:true,appunti:true},molti());
  const k=p.voci.filter(v=>v.tipo==='pausa').map(S.chiave);
  if(k.length<2)throw Error('servono almeno 2 pause, trovate '+k.length);
  eq(new Set(k).size,k.length);
});
t('U-193: dopo la prima pausa fatta, «Riduci» tiene le pause che servono e non riusa la chiave della prima',()=>{
  const p=M.componi('ordinaria',120,{quiz:true,carte:true,appunti:true},molti());
  const s={id:'sor-2',type:'sessioneora',updatedAt:0,inizio:1000,minuti:120,obiettivo:'ordinaria',pref:{quiz:true,carte:true,appunti:true},voci:p.voci};
  const iP=s.voci.findIndex(v=>v.tipo==='pausa');s.voci.slice(0,iP+1).forEach(v=>{v.fatto=true;});
  const r=S.riduci(s,90,molti(),121000);
  const fatte=r.voci.filter(v=>v.fatto && v.tipo==='pausa').map(S.chiave),nuove=r.voci.filter(v=>!v.fatto && v.tipo==='pausa').map(S.chiave);
  if(!nuove.length)throw Error('nessuna pausa nuova in 90 minuti');
  eq(nuove.filter(k=>fatte.includes(k)),[]);eq(new Set(nuove).size,nuove.length);
});
t('U-201: «Riduci» tiene al massimo 20 esclusi, senza doppioni, con le tue esclusioni in testa',()=>{
  const s=sessione();s.voci[0].esclusa='Già studiato';
  const tanti=Array.from({length:60},(_,k)=>({id:'x'+k,livello:3,ind:1,metodo:'quiz',min:30,motivo:'nuovo',voce:{tipo:'quiz',id:'x'+k,titolo:'Quiz '+(k%40),sotto:'',min:30}}));
  let r=S.riduci(s,15,tanti,121000);for(let k=0;k<3;k++)r=S.riduci(r,15,tanti,121000+k);
  if(r.esclusi.length>20)throw Error('esclusi '+r.esclusi.length);
  eq(r.esclusi[0],{titolo:'Quiz A',perche:'Già studiato'});
  eq(new Set(r.esclusi.map(x=>x.titolo)).size,r.esclusi.length);
});
console.log(`SessioneStudio ${ok}/${ok+ko}`);if(ko)process.exitCode=1;
