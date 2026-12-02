// JSON valido e parole comuni non sono una verifica scientifica. Prove legate ai byte della fonte e al testo della domanda.
import fs from 'node:fs';import vm from 'node:vm';import ts from 'typescript';import {createHash} from 'node:crypto';
const sb={console,sha256Hex:s=>createHash('sha256').update(s).digest('hex')};vm.createContext(sb);
for(const f of ['src/07-calcolo.ts','src/su-richiesta/07-qualitafontestudio.ts'])if(fs.existsSync(f))vm.runInContext(ts.transpileModule(fs.readFileSync(f,'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2020}}).outputText,sb);
const Q=vm.runInContext('typeof QualitaFonteStudio==="undefined"?null:QualitaFonteStudio',sb);
let ok=0,ko=0;function t(n,fn){try{if(!Q)throw Error('Modulo assente');fn();ok++;console.log('  ✓ '+n);}catch(e){ko++;console.log('  ✗ '+n+' — '+e.message);}}
function eq(a,b){if(JSON.stringify(a)!==JSON.stringify(b))throw Error('atteso '+JSON.stringify(b)+', ottenuto '+JSON.stringify(a));}
const libro=()=>({id:'lib-b-manuale',nome:'Manuale',pdf:[{nome:'M.pdf',id:'pdf1',versione:'v1',pagine:20}]}),pagina=()=>({file:'M.pdf',pagina:5,testo:'La membrana è costituita da un doppio strato di fosfolipidi. I trasportatori mediano gli scambi.'});
const domanda=(id='q1')=>({id,sk:'B-1',t:'mcq',lv:'Comprensione',q:'Da che cosa è formato il doppio strato della membrana?',o:['Fosfolipidi','DNA','Amido','Cellulosa'],e:'Il doppio strato contiene fosfolipidi.',concetto:'Membrane'});
const prova=(q=domanda(),extra={})=>Q.attesta(q,libro(),pagina(),{estratto:pagina().testo,scientifica:true,...extra},100);
t('formato valido con due parole in comune: scientifica e fonte restano non verificate',()=>{
  const r=Q.valuta(domanda(),libro(),[pagina()]);eq([r.formale,r.fonte,r.scientifica,r.pronta],['valida','non_verificata','da_verificare',false]);
});
t('conferma manuale esplicita lega domanda, estratto reale e versione; niente autoapprovazione',()=>{
  const q={...domanda(),verificaStudio:prova()};eq(Q.valuta(q,libro(),[pagina()]).pronta,true);
  let fallita=false;try{prova(domanda(),{scientifica:false});}catch(_){fallita=true;}eq(fallita,true);
});
t('edizione, domanda o risposta cambiate invalidano la prova precedente',()=>{
  const q={...domanda(),verificaStudio:prova()},l=libro();l.pdf[0].versione='v2';eq(Q.valuta(q,l,[pagina()]).fonte,'conflitto');
  eq(Q.valuta({...q,e:'La membrana è fatta di DNA.'},libro(),[pagina()]).pronta,false);
  eq(Q.valuta({...q,o:['DNA','Fosfolipidi','Amido','Cellulosa']},libro(),[pagina()]).pronta,false);
});
t('quote inventate, pagina non estratta o incompleta e opzioni duplicate non diventano pronte',()=>{
  const q={...domanda(),verificaStudio:prova()};eq(Q.valuta(q,libro(),[]).pronta,false);
  eq(Q.valuta(q,libro(),[{...pagina(),incompleta:true}]).pronta,false);
  for(const op of [{estratto:'Una citazione completamente inventata.'},{scientifica:true,estratto:'DNA'}]){
    let errore=false;try{prova(domanda(),op);}catch(_){errore=true;}eq(errore,true);
  }
  eq(Q.valuta({...domanda(),o:['DNA','DNA','Amido','Cellulosa']},libro(),[pagina()]).formale,'invalida');
});
t('calcolo locale confronta risultato atteso e richiede controllo delle unità',()=>{
  const q={id:'calcolo',sk:'F-1',t:'fill',lv:'Applicazione',q:'2 per 9,81?',a:['19,62 N'],show:'19,62 N',e:'F = m per g',concetto:'Forza'};
  const p={...pagina(),testo:'La forza peso è il prodotto della massa per l’accelerazione di gravità.'};
  const op={estratto:p.testo,scientifica:true,calcolo:{espressione:'2*9,81',atteso:19.62,unita:'N',unitaConfermate:true}};
  const v=Q.attesta(q,libro(),p,op,100);eq(Q.valuta({...q,verificaStudio:v},libro(),[p]).calcolo,'verificato');
  for(const calcolo of [{...op.calcolo,atteso:20},{...op.calcolo,unitaConfermate:false}]){let errore=false;try{Q.attesta(q,libro(),p,{...op,calcolo},100);}catch(_){errore=true;}eq(errore,true);}
});
t('riuso prima della generazione, deduplica, deficit per concetto e limite tempo senza compressione',()=>{
  const a={...domanda('a'),verificaStudio:prova(domanda('a'))},duplicata={...a,id:'duplicata'};
  const r=Q.pianifica([a,duplicata,domanda('non-verificata')],libro(),[pagina()],['Membrane','Metabolismo'],{minuti:5,secondiDomanda:60,perConcetto:3});
  eq(r.riusate.map(x=>x.id),['a']);eq(r.deficit,[{concetto:'Membrane',n:2},{concetto:'Metabolismo',n:2}]);eq(r.minuti,5);
  eq(r.escluse,[{concetto:'Metabolismo',n:1,motivo:'tempo insufficiente'}]);eq(r.daRivedere.map(x=>x.id),['non-verificata']);
});
t('stessa domanda con risposte controllate incompatibili: nessuna scelta silenziosa della prima',()=>{
  const a={...domanda('a'),verificaStudio:prova(domanda('a'))};const b={...domanda('b'),o:['DNA','Fosfolipidi','Amido','Cellulosa']};b.verificaStudio=prova(b);
  const r=Q.pianifica([a,b],libro(),[pagina()],['Membrane'],{minuti:5,secondiDomanda:60,perConcetto:3});
  eq(r.riusate,[]);eq(r.conflitti.length,1);eq(r.daRivedere.map(x=>x.id),['a','b']);
});
t('durata dalla mediana recente: campione minimo, anomalie escluse e nessuna compressione',()=>{
  eq(Q.durata([100000,120000]),{secondi:60,campione:0});
  eq(Q.durata([NaN,-1,Infinity,2000000,100000,120000,600000]),{secondi:120,campione:3});
  eq(Q.durata([1000,2000,3000,4000]),{secondi:60,campione:4});
  eq(Q.durata([100000,120000,140000,160000]),{secondi:130,campione:4});
  eq(Q.durata([...Array(40).fill(100000),...Array(30).fill(90000)]),{secondi:90,campione:30});
  const r=Q.pianifica([],libro(),[pagina()],['Membrane'],{minuti:3,secondiDomanda:120,perConcetto:3});
  eq(r.deficit,[{concetto:'Membrane',n:1}]);eq(r.escluse[0].n,2);eq(r.minuti,2);
});
console.log(`QualitaFonteStudio ${ok}/${ok+ko}`);if(ko)process.exitCode=1;
