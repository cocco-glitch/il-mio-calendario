// Contratto del solo adattatore Drive: ricerca univoca, hash dei byte, cache e versione selettiva.
import fs from 'node:fs';import vm from 'node:vm';import ts from 'typescript';import {webcrypto,createHash} from 'node:crypto';
let risultati=[{id:'drive-1',name:'Manuale.pdf',modifiedTime:'v-remota-1'}],scaricati=[],conservati=[];
const bytes=new TextEncoder().encode('PDF di prova');
const sb={console,crypto:webcrypto,Uint8Array,IN_ARTEFATTO:false,Drive:{cerca:async()=>risultati},
  PdfCache:{prendi:async(...a)=>{scaricati.push(a);return bytes;},conserva:async(...a)=>{conservati.push(a);return true;}},
  TestoPdf:{con:async(dati,fn)=>fn({numPages:24,getPageLabels:async()=>['i','ii','1']})},
  MappaPagine:{daEtichette:()=>({affidabilita:'esatta'})}};
vm.createContext(sb);const p='src/su-richiesta/07-fontistudiodrive.ts';
if(fs.existsSync(p))vm.runInContext(ts.transpileModule(fs.readFileSync(p,'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2020}}).outputText,sb);
const F=vm.runInContext('typeof FontiStudioDrive==="undefined"?null:FontiStudioDrive',sb);
let ok=0,ko=0;async function t(n,fn){try{if(!F)throw Error('Adattatore assente');await fn();ok++;console.log('  ✓ '+n);}catch(e){ko++;console.log('  ✗ '+n+' — '+e.message);}}
function eq(a,b){if(JSON.stringify(a)!==JSON.stringify(b))throw Error('atteso '+JSON.stringify(b)+', ottenuto '+JSON.stringify(a));}
await t('identità da byte e cache condivisa, non dal solo nome o modifiedTime',async()=>{
  const r=await F.identifica({nome:'Manuale.pdf',segmentoDa:40});const hash=createHash('sha256').update(bytes).digest('hex');
  eq([r.pdf.id,r.pdf.versione,r.pdf.pagine,r.pdf.segmentoDa,r.pdf.driveModificato],['drive-1',hash,24,40,'v-remota-1']);
  eq(scaricati,[['drive-1',undefined,'v-remota-1']]);eq([conservati[0][0],conservati[0][2]],['drive-1',hash]);
  risultati[0].modifiedTime='v-remota-2';const secondo=await F.identifica(r.pdf);eq(secondo.pdf.versione,hash);
});
await t('mancante o nomi duplicati non scelgono il primo PDF',async()=>{
  for(const lista of [[],[{id:'a',name:'Manuale.pdf',modifiedTime:'1'},{id:'b',name:'Manuale.pdf',modifiedTime:'2'}]]){
    risultati=lista;let errore=false;try{await F.trova('Manuale.pdf');}catch(_){errore=true;}eq(errore,true);
  }
});
await t('errore cache non restituisce un PDF dichiarato riprendibile',async()=>{
  risultati=[{id:'a',name:'Manuale.pdf',modifiedTime:'1'}];sb.PdfCache.conserva=async()=>false;
  let errore=false;try{await F.identifica({nome:'Manuale.pdf'});}catch(_){errore=true;}eq(errore,true);
});
console.log(`FontiDrive ${ok}/${ok+ko}`);if(ko)process.exitCode=1;
