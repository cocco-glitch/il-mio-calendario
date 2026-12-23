import fs from 'node:fs'; import path from 'node:path'; import vm from 'node:vm'; import { createRequire } from 'node:module';
const RAD=process.env.RAD||'/home/user/il-mio-calendario', ts=createRequire(RAD+'/x.js')('typescript');
const sb={console:{...console,warn(){}},Math,Date,JSON,Promise,Set,Map}; vm.createContext(sb);
const car=(f,n)=>vm.runInContext(ts.transpileModule(fs.readFileSync(path.join(RAD,'src',f),'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2020}}).outputText+(n?'\n;this.'+n+'='+n+';':''),sb);
car('01-json.ts','JsonAI');car('01-righecarta.ts');car('07-fsrs.ts','Fsrs');car('07-testopdf.ts','TestoPdf');car('su-richiesta/07-indicepagine.ts','IndicePagine');car('07-neuro.ts','Neuro');car('07-pianificatore.ts','Pianificatore');car('su-richiesta/07-mappapiano.ts','MappaPiano');
if(process.env.CAP)sb.Pianificatore.MATRICE_LIVELLI.forEach(c=>c.capSforzoAnaliticoMin=+process.env.CAP);
const P=sb.Pianificatore, OGGI='2026-12-23', ES='2027-01-11';
const NU=90, unita=Array.from({length:NU},(_,i)=>({uid:'U'+(i+1),titolo:'Unità '+(i+1),prereq:i?['U'+i]:[],densita:3,minutiBase:[40,56,64,80,96][i%5],concettiChiave:[]}));
const V=(o={})=>({materiaCodice:'BIO',archetipo:'scienze_sperimentali',sorgentiDriveIds:[],dataTarget:ES,livelloPartenza:'da_zero',livelloObiettivo:4,giorniFinale:P.giorniFinaleDi(OGGI,ES),
  finestreSettimanali:[0,1,2,3,4,5,6].map(g=>({giornoSettimana:g,oraInizio:'08:00',oraFine:'23:00'})),limiteSera:'23:00',maxOreGiorno:12,livelloIntensita:3,personalizzata:true,profiloBio:{},...o});
const fattiN=(n,liv=[1,2,3,4])=>Object.fromEntries(unita.slice(0,n).flatMap(u=>liv.map(l=>[u.uid+'~L'+l,{data:'2026-12-20',quota:1}])));
async function prova(nome,o={},n=0,liv,occ){
  const dip={oggi:OGGI,adesso:'08:00',unita,pid:'ai-x',fatti:n?fattiN(n,liv):{},rev:1,...(occ?{occupato:async()=>occ}:{})};
  const r=await P.creaPiano(V(o),dip); let t=nome.padEnd(64)+' | ';
  const f=r.fatt; t+='servono '+f.oreNecessarie+' h, ci sono '+f.oreDisponibili+' h, '+f.stato;
  if(r.scala) t+=' | consigliato G'+r.scala.primo+': '+r.scala.gradini.map(g=>'G'+g.g+' '+g.stato[0]+(g.fuori?'('+g.fuori.length+' fuori)':'')).join(' ');
  if(r.piano){const vv=r.piano.giorni.flatMap(g=>g.voci),l1=new Set(vv.filter(v=>v.livelloCognitivo===1&&!v.isRipassoFSRS&&v.uid).map(v=>v.uid));
    const giorni=r.piano.giorni.filter(g=>g.data<'2027-01-05'),an=giorni.map(g=>g.voci.filter(v=>(v.livelloCognitivo===1||v.livelloCognitivo===3)&&!v.isRipassoFSRS).reduce((s,v)=>s+v.min,0)),tot=giorni.map(g=>g.voci.filter(v=>v.uid).reduce((s,v)=>s+v.min,0)),off=giorni.map(g=>g.voci.filter(v=>v.isOffloading).reduce((s,v)=>s+v.min,0)),q=a=>a.length?Math.round(a.reduce((x,y)=>x+y,0)/a.length):0;
    t+=' | non in piano per niente '+(unita.length-n-l1.size)+' | fuori '+((r.piano.unitaFuori||[]).length)+' ('+(r.piano.unitaFuori||[]).filter(u=>+u.uid.slice(1)<=n).length+' già fatte), in calendario con lezione nuova '+l1.size+' | al giorno: studio '+q(tot)+'′, lezioni+quiz elab. max '+Math.max(0,...an)+'′, riempitivo '+q(off)+'′';}
  console.log(t);
}

console.log('=== tetto lezioni+quiz impegnativi: '+(process.env.CAP||'230 (oggi)')+' minuti');
for (const n of [0,45]) for (const h of [8,12]) await prova(h+' h, '+n+' fatte riconosciute',{maxOreGiorno:h},n);
await prova('12 h, solo lezione riconosciuta per 45',{},45,[1]);
await prova('12 h, gradino 6, quota 0.33, 45 riconosciute',{gradino:6,quota:.33,gruppo:['ai-x','ai-y']},45);
