// Adattatore su richiesta: stessa ricerca per Centro e lettore, stessa cache PDF, nessuna chiamata AI.
const FontiStudioDrive=(()=>{
  async function trova(nome:string):Promise<{nome:string;id:string;modificato:string}>{
    const fs=(await Drive.cerca(nome.replace(/\.pdf$/i,''),'application/pdf')).filter(f=>f.name===nome);
    if(!fs.length)throw Error('«'+nome+'» non trovato su Drive. Puoi scegliere il PDF dal dispositivo.');
    if(fs.length!==1)throw Error('Più PDF su Drive si chiamano «'+nome+'»: rinomina quello da usare o selezionalo dal dispositivo.');
    if(!fs[0].modifiedTime)throw Error('Versione Drive non disponibile per «'+nome+'».');
    return {nome,id:fs[0].id,modificato:fs[0].modifiedTime};
  }
  async function identifica(prima:LibroRec['pdf'][number]):Promise<{pdf:LibroRec['pdf'][number];mappa:MappaPag|null}>{
    const f=await trova(prima.nome),dati=await PdfCache.prendi(f.id,undefined,f.modificato);
    const versione=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',dati))).map(x=>x.toString(16).padStart(2,'0')).join('');
    const info=await TestoPdf.con(dati.slice(),async doc=>({pagine:doc.numPages,mappa:MappaPagine.daEtichette(await doc.getPageLabels() || [])}));
    if(!await PdfCache.conserva(f.id,dati,versione))throw Error('PDF non conservato nella cache locale: riprova prima di chiudere.');
    return {pdf:{...prima,id:f.id,versione,pagine:info.pagine,driveModificato:f.modificato},mappa:info.mappa};
  }
  // ---------- Intervento B (15/12): testo dei libri su Drive, per l'artefatto di Claude ----------
  // Il connettore Drive di Claude scarica al massimo 10 MB per file e in sola lettura: un libro grande non passa. La PWA, la prima volta che
  // estrae il testo di un PDF di Drive, lo salva nella cartella «Testi» dell'app come JSON, diviso in parti sotto i 9 MB; l'artefatto legge
  // quello. Nome: testo-<id del PDF>-<8 cifre della versione>[.pN].json, così una nuova versione del PDF non riusa un testo vecchio.
  const PARTE=9e6,FORMATO='imc-testo-1';
  type ParteTesto={formato:string;id:string;modificato:string;parte:number;parti:number;da:number;pagine:string[]};
  const prefisso=(f:{id:string;modificato:string})=>'testo-'+f.id+'-'+sha256Hex(f.modificato).slice(0,8);
  const nomeParte=(f:{id:string;modificato:string},i:number)=>prefisso(f)+(i?'.p'+(i+1):'')+'.json';
  /** Pagine → parti di al più PARTE byte (UTF-8 del JSON); una pagina più grande di PARTE resta da sola nella sua parte. */
  function dividi(pagine:string[]):{da:number;pagine:string[]}[]{
    const out:{da:number;pagine:string[]}[]=[],enc=new TextEncoder();let cur:string[]=[],da=0,peso=200;
    pagine.forEach((p,i)=>{const b=enc.encode(JSON.stringify(p)).length+1;if(cur.length&&peso+b>PARTE){out.push({da,pagine:cur});cur=[];da=i;peso=200;}cur.push(p);peso+=b;});
    out.push({da,pagine:cur});return out;
  }
  /** Testo già salvato su Drive per questa versione del PDF, o null (manca una parte, formato diverso, Drive non raggiungibile). */
  async function leggiTesto(f:{id:string;modificato:string}):Promise<string[]|null>{
    try{
      const fs=await Drive.cerca(prefisso(f));   // poi si prendono solo i nomi esatti delle parti
      const prima=fs.find(x=>x.name===nomeParte(f,0));if(!prima)return null;
      const p0=JSON.parse(await Drive.scaricaTesto(prima.id)) as ParteTesto,out:string[]=[];
      for(let i=0;i<p0.parti;i++){
        const x=i?fs.find(y=>y.name===nomeParte(f,i)):prima;if(!x)return null;
        const p=i?JSON.parse(await Drive.scaricaTesto(x.id)) as ParteTesto:p0;
        if(p.formato!==FORMATO||p.id!==f.id||p.modificato!==f.modificato||p.parte!==i||p.da!==out.length||!Array.isArray(p.pagine))return null;
        out.push(...p.pagine);
      }
      return out;
    }catch(e){console.warn('[FontiStudioDrive] testo su Drive non letto',e);return null;}
  }
  /** Solo nella PWA collegata: salva le parti (aggiorna i file di una versione precedente invece di crearne altri). */
  async function salvaTesto(f:{id:string;modificato:string},pagine:string[]):Promise<void>{
    if(IN_ARTEFATTO||!Drive.collegato||!pagine.some(p=>p.trim()))return;
    const cart=await Drive.sottocartella('Testi'),vecchi=(await Drive.cerca('testo-'+f.id+'-')).filter(x=>x.name.startsWith('testo-'+f.id+'-'));
    const parti=dividi(pagine);
    for(let i=0;i<parti.length;i++){
      const corpo:ParteTesto={formato:FORMATO,id:f.id,modificato:f.modificato,parte:i,parti:parti.length,da:parti[i].da,pagine:parti[i].pagine};
      const stesso=vecchi.find(x=>x.name===nomeParte(f,i))||vecchi.find(x=>/\.json$/.test(x.name)&&(i?x.name.includes('.p'+(i+1)+'.'):!/\.p\d+\.json$/.test(x.name)));
      await Drive.carica(nomeParte(f,i),cart,JSON.stringify(corpo),'application/json',stesso&&stesso.id);
    }
  }
  /** Testo di tutte le pagine di un PDF di Drive: cache del dispositivo, poi testo già su Drive, poi PDF (e nella PWA lo salva su Drive). */
  async function testo(nome:string):Promise<string[]>{
    const f=await trova(nome),chiave='drv:'+f.id+'@'+f.modificato,c=await TestoPdf.daCache(chiave,'eol');
    if(c)return c;
    const d=await leggiTesto(f);
    if(d){await TestoPdf.inCache(chiave,'eol',d);return d;}
    let pagine:string[];
    try{pagine=await TestoPdf.tutte(async()=>new Blob([await PdfCache.prendi(f.id,undefined,f.modificato) as unknown as BlobPart]),chiave,'eol');}
    catch(e){
      if(!IN_ARTEFATTO)throw e;
      throw Error('Il testo di «'+nome+'» non è ancora su Drive e il PDF non è arrivato dal connettore di Claude (al massimo 10 MB per file). Aprilo una volta nell’app dal sito: ne salva il testo su Drive e qui lo legge. ('+String((e as Error)&&(e as Error).message||e).slice(0,120)+')');
    }
    salvaTesto(f,pagine).catch(e=>console.warn('[FontiStudioDrive] testo non salvato su Drive',e));
    return pagine;
  }
  return {trova,identifica,testo,dividi,leggiTesto,salvaTesto};
})();
