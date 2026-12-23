// Controlli distinti: formato e riscontro testuale non attestano la correttezza scientifica.
interface PaginaVerificaStudio {file:string;pagina:number;testo:string;incompleta?:boolean;}
interface CalcoloVerificaStudio {espressione:string;atteso:number;unita:string;unitaConfermate:boolean;}
interface RevisioneVerificaStudio {estratto:string;scientifica:boolean;richiedeCalcolo?:boolean;calcolo?:CalcoloVerificaStudio;}
interface AttestazioneStudio {
  firma:string;quando:number;scientifica:'manuale';richiedeCalcolo?:boolean;calcolo?:CalcoloVerificaStudio;
  fonte:{libro:string;file:string;id:string;versione:string;pagina:number;estratto:string};
}
interface EsitoQualitaStudio {
  formale:'valida'|'invalida';fonte:'verificata'|'non_verificata'|'incompleta'|'conflitto';
  scientifica:'manuale'|'da_verificare';calcolo:'non_richiesto'|'verificato'|'da_verificare';pronta:boolean;
  stato:'verificata'|'verificata_parzialmente'|'da_revisionare'|'rifiutata';motivi:string[];
}
const QualitaFonteStudio=(()=>{
  /** Mediana recente; le risposte molto rapide non comprimono la stima prudente di base. */
  function durata(osservazioni:number[]):{secondi:number;campione:number}{
    const valide=osservazioni.filter(ms=>Number.isFinite(ms) && ms>=1000 && ms<=1800000).slice(-30).sort((a,b)=>a-b);
    if(valide.length<3)return{secondi:60,campione:0};
    const i=Math.floor(valide.length/2),mediana=valide.length%2?valide[i]:(valide[i-1]+valide[i])/2;
    return{secondi:Math.max(60,Math.ceil(mediana/1000)),campione:valide.length};
  }
  const testo=(v:unknown)=>String(v || '').normalize('NFC').toLowerCase().replace(/\s+/g,' ').trim();
  const risposta=(q:DomB)=>q.t==='mcq'?q.o?.[0] || '':q.show || q.a?.[0] || '';
  const firma=(q:DomB)=>sha256Hex(JSON.stringify([q.sk,q.t,q.q,q.o,q.a,q.show,q.e,q.ew,q.sequenzaOk,q.coppieOk,q.rubricaPunti,q.concetto,q.sourceRef]));
  function formato(q:DomB):string[]{
    const errori:string[]=[];
    if(!q.id || !q.sk || !q.q?.trim() || !String(Array.isArray(q.e)?q.e.join(' '):q.e || '').trim())errori.push('Mancano domanda, risposta spiegata o identificativi.');
    if(q.t==='mcq'){
      if(!q.o || q.o.length<2 || q.o.some(x=>!x.trim()) || new Set(q.o.map(testo)).size!==q.o.length)errori.push('Opzioni assenti, vuote o duplicate.');
    }else if(q.t==='fill'){
      if(!q.a?.some(x=>x.trim()))errori.push('Manca la risposta accettata.');
    }else if(q.t==='sequenza'){
      if(!q.sequenzaOk?.length || new Set(q.sequenzaOk.map(testo)).size!==q.sequenzaOk.length)errori.push('Sequenza non univoca.');
    }else if(q.t==='abbinamento'){
      if(!q.coppieOk?.length || q.coppieOk.some(c=>c.length!==2 || !c[0].trim() || !c[1].trim()))errori.push('Coppie incomplete.');
    }else if(q.t==='risposta_aperta_rubrica'){
      if(!q.rubricaPunti?.length)errori.push('Manca la rubrica della risposta aperta.');
    }else errori.push('Tipo di domanda non supportato.');
    return errori;
  }
  function calcoloValido(q:DomB,c:CalcoloVerificaStudio):boolean{
    if(!c.unitaConfermate || !Number.isFinite(c.atteso) || !c.espressione.trim())return false;
    try{
      const risultato=Calcolo.valuta(c.espressione,{},Calcolo.FUN,false),uguale=(n:number)=>Number.isFinite(n) && Math.abs(n-c.atteso)<=Math.max(1,Math.abs(c.atteso))*1e-9;
      const m=/^\s*([-+]?\d+(?:[.,]\d+)?(?:e[-+]?\d+)?)\s*(.*)$/i.exec(risposta(q));
      return !!m && uguale(risultato) && uguale(Number(m[1].replace(',','.'))) && testo(m[2])===testo(c.unita);
    }catch(_){return false;}
  }
  /** Rilegge un'attestazione sulla stessa domanda e sugli stessi byte della fonte, senza scaricare il PDF. */
  function attestazioneAttuale(q:DomB, l:LibroRec | undefined):boolean {
    const a=q.verificaStudio;
    if(!a || !l || l.deleted || l.id!==a.fonte.libro || a.scientifica!=='manuale' || !Number.isFinite(a.quando) || a.firma!==firma(q))return false;
    const file=l.pdf.filter(f=>f.nome===a.fonte.file);
    return file.length===1 && file[0].id===a.fonte.id && file[0].versione===a.fonte.versione && !formato(q).length
      && (!a.richiedeCalcolo || !!a.calcolo && calcoloValido(q,a.calcolo));
  }
  function valuta(q:DomB,l:LibroRec,pagine:PaginaVerificaStudio[]):EsitoQualitaStudio {
    const motivi=formato(q),v=q.verificaStudio;
    const r:EsitoQualitaStudio={formale:motivi.length?'invalida':'valida',fonte:'non_verificata',scientifica:'da_verificare',calcolo:'non_richiesto',pronta:false,stato:'da_revisionare',motivi};
    if(!v)r.motivi.push('Fonte e correttezza scientifica non ancora verificate.');
    else{
      const fs=l.pdf.filter(f=>f.nome===v.fonte.file),f=fs[0],p=pagine.find(p=>p.file===v.fonte.file && p.pagina===v.fonte.pagina);
      if(v.fonte.libro!==l.id || fs.length!==1 || f.id!==v.fonte.id || f.versione!==v.fonte.versione){r.fonte='conflitto';r.motivi.push('La fonte o la versione è cambiata.');}
      else if(!p || p.incompleta || !p.testo.trim()){r.fonte='incompleta';r.motivi.push('La pagina deve essere estratta e controllata interamente.');}
      else if(v.fonte.estratto.trim().length<20 || !testo(p.testo).includes(testo(v.fonte.estratto))){r.fonte='conflitto';r.motivi.push('L’estratto di supporto non risulta nella pagina identificata.');}
      else r.fonte='verificata';
      if(v.firma===firma(q) && v.scientifica==='manuale' && Number.isFinite(v.quando))r.scientifica='manuale';
      else r.motivi.push('Risposta o spiegazione modificate: serve una nuova revisione scientifica.');
      if(v.richiedeCalcolo || v.calcolo){
        r.calcolo=v.calcolo && calcoloValido(q,v.calcolo)?'verificato':'da_verificare';
        if(r.calcolo==='da_verificare')r.motivi.push('Controlla espressione, risultato atteso, segni e unità.');
      }
    }
    r.pronta=r.formale==='valida' && r.fonte==='verificata' && r.scientifica==='manuale' && r.calcolo!=='da_verificare';
    r.stato=r.pronta?'verificata':r.formale==='invalida'?'rifiutata':r.fonte==='verificata'?'verificata_parzialmente':'da_revisionare';
    return r;
  }
  function attesta(q:DomB,l:LibroRec,p:PaginaVerificaStudio,op:RevisioneVerificaStudio,quando:number):AttestazioneStudio {
    if(!op.scientifica)throw Error('Conferma esplicitamente la verifica di risposta, spiegazione e distrattori.');
    const f=l.pdf.find(f=>f.nome===p.file);
    if(!f?.id || !f.versione || !f.pagine || p.pagina<1 || p.pagina>f.pagine || !Number.isInteger(p.pagina))throw Error('Identifica file, versione e pagina della fonte.');
    const v:AttestazioneStudio={firma:firma(q),quando,scientifica:'manuale',richiedeCalcolo:op.richiedeCalcolo,
      ...(op.calcolo?{calcolo:{...op.calcolo}}:{}),fonte:{libro:l.id,file:f.nome,id:f.id,versione:f.versione,pagina:p.pagina,estratto:op.estratto.trim()}};
    const r=valuta({...q,verificaStudio:v},l,[p]);if(!r.pronta)throw Error(r.motivi.join(' '));return v;
  }
  function pianifica(qs:DomB[],l:LibroRec,pagine:PaginaVerificaStudio[],concetti:string[],op:{minuti:number;secondiDomanda:number;perConcetto:number}){
    if(!Number.isFinite(op.minuti) || op.minuti<0 || !Number.isFinite(op.secondiDomanda) || op.secondiDomanda<=0 || !Number.isInteger(op.perConcetto) || op.perConcetto<1)throw Error('Tempo e quantità non validi.');
    const disponibili:DomB[]=[],daRivedere:DomB[]=[],gruppi=new Map<string,DomB[]>(),conflitti:string[][]=[];
    for(const q of qs){
      if(!valuta(q,l,pagine).pronta){daRivedere.push(q);continue;}
      const f=testo(q.q);gruppi.set(f,[...gruppi.get(f) || [],q]);
    }
    for(const gruppo of gruppi.values()){
      if(new Set(gruppo.map(q=>testo(risposta(q)))).size>1){conflitti.push(gruppo.map(q=>q.id));daRivedere.push(...gruppo);}
      else disponibili.push(gruppo[0]);
    }
    let posti=Math.floor(op.minuti*60/op.secondiDomanda);
    const riusate:DomB[]=[],deficit:{concetto:string;n:number}[]=[],escluse:{concetto:string;n:number;motivo:string}[]=[];
    const per=[...new Set(concetti.map(x=>x.trim()).filter(Boolean))];
    for(const concetto of per){
      const gia=disponibili.filter(q=>testo(q.concetto)===testo(concetto)).slice(0,Math.min(op.perConcetto,posti));
      riusate.push(...gia);posti-=gia.length;
    }
    for(const concetto of per){
      const mancano=op.perConcetto-riusate.filter(q=>testo(q.concetto)===testo(concetto)).length,n=Math.min(mancano,posti);
      if(n)deficit.push({concetto,n});posti-=n;
      if(mancano>n)escluse.push({concetto,n:mancano-n,motivo:'tempo insufficiente'});
    }
    return {riusate,daRivedere,disponibili,deficit,escluse,conflitti,minuti:(riusate.length+deficit.reduce((s,x)=>s+x.n,0))*op.secondiDomanda/60};
  }
  return {valuta,attesta,pianifica,firma,durata,attestazioneAttuale};
})();
