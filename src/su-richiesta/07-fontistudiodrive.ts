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
  return {trova,identifica};
})();
