// Contratti pubblici del percorso fonti: esempi con numerazioni di programma e libro diverse.
import fs from 'node:fs';
import vm from 'node:vm';
import ts from 'typescript';
const sb = {console}; vm.createContext(sb);
for (const f of ['07-mappapagine.ts', '07-fontistudio.ts']) {
  const path = 'src/su-richiesta/' + f;
  if (fs.existsSync(path)) vm.runInContext(ts.transpileModule(fs.readFileSync(path, 'utf8'), {compilerOptions:{target:ts.ScriptTarget.ES2020}}).outputText, sb);
}
// inFila sta in app.js (07-appunti.ts): qui la funzione vera, presa dalla sorgente
vm.runInContext(ts.transpileModule(/^function inFila[\s\S]*?^}/m.exec(fs.readFileSync('src/07-appunti.ts', 'utf8'))[0], {compilerOptions:{target:ts.ScriptTarget.ES2020}}).outputText, sb);
const F = vm.runInContext('typeof FontiStudio === "undefined" ? null : FontiStudio', sb);
let ok = 0, ko = 0;
function t(nome, fn) { try { fn(); ok++; console.log('  ✓ ' + nome); } catch(e) { ko++; console.log('  ✗ ' + nome + ' — ' + e.message); } }
function eq(a,b) { if (JSON.stringify(a) !== JSON.stringify(b)) throw Error('atteso '+JSON.stringify(b)+', ottenuto '+JSON.stringify(a)); }
const libro = () => ({id:'lib-b-manuale',type:'libro',updatedAt:0,nome:'Manuale',materia:'Biologia',fonte:'auto',
  pdf:[{nome:'Manuale.pdf',id:'pdf1',versione:'v1'}],
  mappa:{fonte:'auto-etichette',affidabilita:'esatta',tratti:[{pdfDa:5,pdfA:120,stampDa:1}]},
  indice:[{capitolo:'2 Membrane',pagina:10},{capitolo:'2.1 Lipidi',pagina:11},{capitolo:'3 Metabolismo',pagina:20}]});
t('il titolo del programma risolve il capitolo reale anche se il codice coincide con un altro argomento', () => {
  const r = F.risolvi(libro(), {chiave:'B3',titolo:'Membrane'});
  eq([r.stato,r.voci,r.intervalli], ['da_confermare',[0],[{file:'Manuale.pdf',da:14,a:23}]]);
  eq(r.motivi.includes('titolo esatto nell’indice'), true);
});
t('titoli duplicati non si risolvono col codice del programma; sinonimo esplicito e segmenti mantengono le pagine locali', () => {
  const l = libro(); l.indice.push({capitolo:'4 Membrane',pagina:30});
  eq(F.risolvi(l,{chiave:'B2',titolo:'Membrane'}).stato,'conflitto');
  l.indice.pop(); l.pdf = [{nome:'Parte1.pdf',id:'pdf1',versione:'v1'},{nome:'Parte2.pdf',segmentoDa:21,id:'pdf2',versione:'v2'}];
  eq(F.risolvi(l,{chiave:'B3',titolo:'Struttura cellulare',sinonimi:['Membrane']}).intervalli,
    [{file:'Parte1.pdf',da:14,a:20},{file:'Parte2.pdf',da:1,a:3}]);
});
t('correzione manuale non contigua prevale e una nuova edizione invalida soltanto le risoluzioni che la usano', () => {
  const l = libro(); l.pdf.push({nome:'Appendice.pdf',id:'appendice',versione:'a1',segmentoDa:121});
  const prima = JSON.stringify(l);
  const mano = F.conferma(l,'B3',[{file:'Manuale.pdf',da:14,a:17},{file:'Manuale.pdf',da:22,a:23}],100);
  eq(JSON.stringify(l),prima);
  eq(F.risolvi(mano,{chiave:'B3',titolo:'Titolo diverso'}).stato,'confermato');
  const firma = F.firma(mano,mano.risoluzioniStudio.B3.intervalli);
  mano.pdf[1].versione = 'a2';
  eq(F.firma(mano,mano.risoluzioniStudio.B3.intervalli),firma);
  eq(F.risolvi(mano,{chiave:'B3',titolo:'Membrane'}).stato,'confermato');
  mano.pdf[0].versione = 'v2';
  eq(F.risolvi(mano,{chiave:'B3',titolo:'Membrane'}).stato,'conflitto');
  eq(mano.risoluzioniStudio.B3.intervalli,[{file:'Manuale.pdf',da:14,a:17},{file:'Manuale.pdf',da:22,a:23}]);
});
t('non si confermano pagine impossibili o fonti senza versione; l’ultima voce non viene estesa a piacere', () => {
  const l = libro(); l.pdf[0].pagine = 120;
  for (const intervalli of [[],[{file:'Sbagliato.pdf',da:1,a:2}],[{file:'Manuale.pdf',da:9,a:3}],[{file:'Manuale.pdf',da:119,a:121}],[{file:'Manuale.pdf',da:1.5,a:2}]]) {
    let fallito = false; try { F.conferma(l,'B3',intervalli,100); } catch (_) {fallito = true;} eq(fallito,true);
  }
  delete l.pdf[0].versione;
  let fallito = false; try { F.conferma(l,'B3',[{file:'Manuale.pdf',da:1,a:2}],100); } catch (_) {fallito = true;} eq(fallito,true);
  eq(F.risolvi(l,{chiave:'B3',titolo:'Metabolismo'}).intervalli,[]);
});
t('intervalli di più file: niente doppie pagine, ordine dei file mantenuto, firma selettiva',()=>{
  const l=libro();l.pdf.push({nome:'Parte2.pdf',id:'p2',versione:'v2',pagine:20});
  const r=F.conferma(l,'B3',[{file:'Manuale.pdf',da:8,a:9},{file:'Parte2.pdf',da:2,a:3},{file:'Manuale.pdf',da:5,a:8}],100);
  eq(r.risoluzioniStudio.B3.intervalli,[{file:'Manuale.pdf',da:5,a:9},{file:'Parte2.pdf',da:2,a:3}]);
  eq(F.risolvi(r,{chiave:'B3',titolo:'Membrane'}).stato,'confermato');
  r.pdf[1].versione='v3';eq(F.risolvi(r,{chiave:'B3',titolo:'Membrane'}).stato,'conflitto');
});
t('citazione: pagina stampata distinta da PDF locale, libro e versione obbligatori',()=>{
  const l=libro();l.pdf[0].pagine=120;
  eq(F.paginaCitata(l,{libro:'Manuale',pagina:'10',versione:'v1'}),{file:'Manuale.pdf',pagina:14});
  eq(F.paginaCitata(l,{libro:'Manuale',pagina:'10',versione:'v1',numerazione:'pdf'}),{file:'Manuale.pdf',pagina:10});
  l.pdf=[{nome:'Parte2.pdf',id:'pdf2',versione:'v2',segmentoDa:11,pagine:20}];
  eq(F.paginaCitata(l,{libro:'Manuale',pagina:'10',file:'Parte2.pdf',versione:'v2'}),{file:'Parte2.pdf',pagina:4});
  for(const fonte of [{libro:'Altro',pagina:'10',versione:'v2'},{libro:'Manuale',pagina:'10'},
    {libro:'Manuale',pagina:'10',versione:'vecchia'},{libro:'Manuale',pagina:'10-12',versione:'v2'},
    {libro:'Manuale',pagina:'90',versione:'v2'}]){
    let fallita=false;try{F.paginaCitata(l,fonte);}catch(_){fallita=true;}eq(fallita,true);
  }
  l.nome='2026 Manuale';let errata=false;try{F.paginaCitata(l,{libro:'2025 Manuale',pagina:'10',versione:'v2'});}catch(_){errata=true;}eq(errata,true);
});
// 25/12 (D): il titolo di un libro cambia (nato da un piano con l'id di Drive per titolo), e due libri possono avere lo stesso titolo e lo stesso nome di file
t('citazione dopo il cambio di titolo, fra due libri omonimi, e libro normale invariato',()=>{
  const err=f=>{try{f();return '';}catch(e){return e.message;}},UNO='Identifica un solo libro corrispondente alla citazione.';
  const l=(id,nome,pdf,versione,file=pdf)=>({id,type:'libro',updatedAt:0,nome,materia:'STO',fonte:'auto',mappa:null,pdf:[{nome:file,id:pdf,versione,pagine:30}]});
  const cita=(libro,file,versione)=>({libro,file,versione,pagina:'7',numerazione:'pdf'});let libri=[];sb.Stato={tutti:()=>libri};
  // nato online: titolo, nome del file e id del PDF erano l'id di Drive; ora il titolo è quello vero, e dopo la sincronia può esserlo anche il nome del file
  const vecchia=cita('1AbC-x_Y','1AbC-x_Y','sha-a');
  for(const nato of [l('lib-sto-1abc-x-y','Storia','1AbC-x_Y','sha-a'),l('lib-sto-1abc-x-y','Storia','1AbC-x_Y','sha-a','Storia.pdf')]){
    libri=[nato,l('lib-bio-cell','Cell Biology','bio1','sha-b')];eq(F.citato(vecchia).id,nato.id);eq(F.citato(vecchia,nato.id).id,nato.id);eq(F.paginaCitata(nato,vecchia),{file:nato.pdf[0].nome,pagina:7});}
  // due omonimi: decide la versione del PDF, anche se il quiz aveva aperto l'altro; senza versione, o con la stessa, non si sceglie a caso
  const a=l('lib-a','Storia','d1','sha-a','Storia.pdf'),b=l('lib-b','Storia','d2','sha-b','Storia.pdf');libri=[a,b];
  eq([F.citato(cita('Storia','Storia.pdf','sha-a')).id,F.citato(cita('Storia','Storia.pdf','sha-b')).id,F.citato(cita(' STORIA ','Storia.pdf','sha-b'),'lib-a').id],['lib-a','lib-b','lib-b']);
  eq([err(()=>F.citato(cita('Storia'))),err(()=>F.citato(cita('Storia','Storia.pdf','sha-c')))],[UNO,UNO]);libri=[a,l('lib-c','Storia','d3','sha-a','Storia.pdf')];eq(err(()=>F.citato(cita('Storia','Storia.pdf','sha-a'))),UNO);
  // libro normale: per id o per titolo, come prima; un altro titolo, un libro nel cestino o una citazione vuota no; un'altra versione lo dice paginaCitata
  const n=l('lib-n','Principles of Microeconomics','e1','sha-e','Micro.pdf');libri=[n,a,{...b,deleted:true}];
  eq([F.citato(cita('lib-n')).id,F.citato(cita('principles of microeconomics')).id,F.citato(cita('Storia')).id],['lib-n','lib-n','lib-a']);
  eq([err(()=>F.citato(cita('Principles'))),err(()=>F.citato({pagina:'7'}))],[UNO,UNO]);eq(err(()=>F.paginaCitata(F.citato(cita('lib-n','Micro.pdf','sha-x')),cita('lib-n','Micro.pdf','sha-x'))),'La citazione appartiene a un’altra versione del PDF.');
});
t('scegliere una voce duplicata mantiene il confine gerarchico senza confermare né cambiare la selezione precedente',()=>{
  const l=libro();l.indice.push({capitolo:'4 Membrane',pagina:30},{capitolo:'5 Fine',pagina:40});
  l.risoluzioniStudio={B3:{intervalli:[{file:'Manuale.pdf',da:5,a:6}],firma:'precedente',quando:1}};
  const prima=JSON.stringify(l);
  eq(F.daIndice(l,3).intervalli,[{file:'Manuale.pdf',da:34,a:43}]);
  eq(F.daIndice(l,3).stato,'da_confermare');
  eq(F.daIndice(l,4).intervalli,[]);
  eq(F.daIndice(l,99).stato,'mancante');
  eq(JSON.stringify(l),prima);
});
t('A104: copertura per pagina distingue citate e verificate e ignora citazioni non identificabili o di altra versione',()=>{
  const l=libro();l.pdf[0].pagine=120;const prima=JSON.stringify(l);
  const att=(pagina)=>({firma:'x',quando:1,scientifica:'manuale',fonte:{libro:'Manuale',file:'Manuale.pdf',id:'pdf1',versione:'v1',pagina,estratto:'e'}});
  const c=F.copertura(l,[{id:'a',sourceRef:{libro:'Manuale',pagina:'10',versione:'v1'}},{id:'b',sourceRef:{libro:'Manuale',pagina:'14',versione:'v1',numerazione:'pdf'},verificaStudio:att(14)},
    {id:'c',sourceRef:{libro:'Manuale',pagina:'14',versione:'v1',numerazione:'pdf'},verificaStudio:att(15)},{id:'d',sourceRef:{libro:'Manuale',pagina:'10',versione:'vecchia'}},{id:'e'}]);
  eq(c,{'Manuale.pdf#14':{citate:3,verificate:1}});eq(JSON.stringify(l),prima);
});
t('A106: cronologia delle ultime pagine senza duplicati, più recente prima e limitata',()=>{
  const l=libro();let r=[];
  for(let i=1;i<=9;i++){l.pagineRecenti=r;r=F.recenti(l,{chiave:'B'+(i%3),titolo:'T',file:'Manuale.pdf',pagina:i,quando:i});}
  eq(r.map(x=>x.pagina),[9,8,7,6,5,4]);l.pagineRecenti=r;
  eq(F.recenti(l,{chiave:'B0',titolo:'T',file:'Manuale.pdf',pagina:6,quando:10}).map(x=>x.pagina),[6,9,8,7,5,4]);
  delete l.pagineRecenti;eq(F.recenti(l,{chiave:'B',titolo:'T',file:'F',pagina:1,quando:1}).length,1);
});
console.log(`FontiStudio ${ok}/${ok+ko}`); if(ko) process.exitCode=1;
