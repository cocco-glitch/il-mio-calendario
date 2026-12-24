// Adattatore su richiesta: stessa ricerca per Centro e lettore, stessa cache PDF, nessuna chiamata AI.
const FontiStudioDrive=(()=>{
  async function trova(nome:string):Promise<{nome:string;id:string;modificato:string}>{
    const fs=(await Drive.cerca(nome.replace(/\.pdf$/i,''),'application/pdf')).filter(f=>f.name===nome);
    if(!fs.length)throw Error('«'+nome+'» non trovato su Drive. Puoi scegliere il PDF dal dispositivo.');
    if(fs.length!==1)throw Error('Più PDF su Drive si chiamano «'+nome+'»: rinominane uno. Puoi scegliere il PDF dal dispositivo.');
    if(!fs[0].modifiedTime)throw Error('Versione Drive non disponibile per «'+nome+'».');
    return {nome,id:fs[0].id,modificato:fs[0].modifiedTime};
  }
  async function identifica(prima:LibroRec['pdf'][number]):Promise<{pdf:LibroRec['pdf'][number];mappa:MappaPag|null}>{
    const f=await trova(prima.nome),dati=await PdfCache.prendi(f.id,undefined,f.modificato),grande='size' in dati;
    const versione=grande?await PdfCache.impronta(dati.stream(),dati.size):Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',dati))).map(x=>x.toString(16).padStart(2,'0')).join('');
    const info=await TestoPdf.con(grande?dati:dati.slice(),async doc=>({pagine:doc.numPages,mappa:MappaPagine.daEtichette(await doc.getPageLabels() || [])}));
    if(!await (grande?PdfCache.ribattezza(f.id,f.modificato,versione):PdfCache.conserva(f.id,dati,versione)))throw Error('PDF non conservato nella cache locale: riprova prima di chiudere.');
    // allineamento 2 di B1 (15/12): il PDF è già scaricato tutto, quindi nella PWA se ne salva anche il testo su Drive (una volta per versione),
    // così il libro diventa leggibile in Claude anche se lo si usa solo dalle pagine scelte; in sottofondo, un errore non ferma il collegamento
    if(!IN_ARTEFATTO&&Drive.collegato){const b=grande?dati:new Blob([dati as unknown as BlobPart]);void salvaSe(f,b).then(()=>pezzi(f,b,prima.nome));}   // allineamento 2 (16/12): anche i pezzi
    return {pdf:{...prima,id:f.id,versione,pagine:info.pagine,driveModificato:f.modificato},mappa:info.mappa};
  }
  /** PWA: testo di un PDF già scaricato tutto → su Drive, una volta per versione, in sottofondo (un errore non ferma niente). */
  async function salvaSe(f:{id:string;modificato:string},b:FilePdf,nome=''):Promise<void>{
    if(IN_ARTEFATTO||!Drive.collegato)return;
    try{
      if((await Drive.cerca(prefisso(f))).some(x=>x.name===nomeParte(f,0)))return;
      await salvaTesto(f,await TestoPdf.tutte(async()=>b,'drv:'+f.id+'@'+f.modificato,'eol'));
      if(nome && b.size<=9e6)avviso('Testo di «'+nome+'» salvato su Drive: ora il libro si apre anche in Claude.');
    }catch(e){console.warn('[FontiStudioDrive] testo non salvato su Drive',e);}
  }
  /** 16/12: libro oltre i 9 MB → anche i pezzi del PDF su Drive, così in Claude si apre il PDF vero (0 click, in sottofondo). */
  async function pezzi(f: {id:string; modificato:string}, b: FilePdf, nome: string, riprova = false): Promise<boolean> {
    if (b.size <= 9e6) return true;
    try {
      await caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined');
      await PdfPezzi.prepara(f, b, nome, riprova, true); return true;
    } catch (e) { console.warn('[FontiStudioDrive] pezzi', e); return false; }
  }
  /** File di Drive di un PDF della Biblioteca: il suo id, o la copia su Drive di un PDF «locale-…» (intervento A). */
  const suDrive=(p:PdfLibro)=>p.id&&!p.id.startsWith('locale-')?p.id:p.drive;
  /** Lo stesso percorso del lettore anche quando si usa «Scarica i PDF del libro». */
  async function scaricaLibro(ids: Map<string, string>, b: HTMLButtonElement): Promise<void> {
    let i = 0;
    for (const [id, nome] of ids) {
      i++;
      const dati = filePdf(await PdfCache.prendi(id, (f, t) => {
        b.textContent = 'Scarico PDF ' + i + '/' + ids.size + '… ' + (t ? Math.round(f / t * 100) + '%' : '');
      }));
      if (IN_ARTEFATTO || !Drive.collegato || dati.size <= 9e6) continue;
      const libro = Stato.tutti<LibroRec>('libro').find(l => !l.deleted && l.pdf?.some(p => p.id === id));
      const pdf = libro?.pdf.find(p => p.id === id) || { id, nome };
      await dalLettore(libro || null, pdf, dati);
    }
  }
  /** 16/12: PDF aperto nel lettore della PWA → versione di Drive nel libro (serve all'artefatto per trovare il testo) e testo su Drive. */
  async function dalLettore(l:LibroRec|null,p:PdfLibro,b:FilePdf,riprova=true):Promise<void>{
    const id=suDrive(p);if(IN_ARTEFATTO||!Drive.collegato||!id)return;
    try{
      const m=await Drive.api('files/'+id,{query:{fields:'modifiedTime'}}) as {modifiedTime?:string};if(!m.modifiedTime)return;
      // 24/12 (N36): anche la grandezza e, a blocchi finiti, le figure: senza, un libro grande risultava pronto con il solo testo
      const scrivi=(y:Partial<PdfLibro>)=>{const x=l&&Stato.prendi<LibroRec>(l.id),q=x&&x.pdf.find(q=>q.nome===p.nome&&q.id===p.id);if(x&&q&&JSON.stringify({...q,...y})!==JSON.stringify(q))Stato.salva({...x,pdf:x.pdf.map(z=>z===q?{...q,...y}:z)});};
      scrivi({driveModificato:m.modifiedTime,byte:b.size});
      const f = { id, modificato: m.modifiedTime };
      await salvaSe(f, b, p.nome);
      if(await pezzi(f, b, p.nome, riprova)&&b.size>9e6)scrivi({figure:m.modifiedTime});
    }catch(e){console.warn('[FontiStudioDrive] versione Drive non letta',e);}
  }
  // ---------- Intervento B (15/12): testo dei libri su Drive, per l'artefatto di Claude ----------
  // Il connettore Drive di Claude scarica al massimo 10 MB per file e in sola lettura: un libro grande non passa. La PWA, la prima volta che
  // estrae il testo di un PDF di Drive, lo salva nella cartella «Testi» dell'app come JSON, diviso in parti sotto i 9 MB; l'artefatto legge
  // quello. Nome: testo-<id del PDF>-<8 cifre della versione>[.pN].json, così una nuova versione del PDF non riusa un testo vecchio.
  const PARTE=9e6,FORMATO='imc-testo-1';
  type ParteTesto={formato:string;id:string;modificato:string;parte:number;parti:number;da:number;pagine:string[]};
  const prefisso=(f:{id:string;modificato:string})=>'testo-'+f.id+'-'+sha256Hex(f.modificato).slice(0,8);
  const nomeParte=(f:{id:string;modificato:string},i:number)=>prefisso(f)+(i?'.p'+(i+1):'')+'.json';
  /** Voci (pagine del libro, o record per il Ponte) → parti di al più PARTE byte (UTF-8 del JSON); una voce più grande di PARTE resta
   *  da sola nella sua parte. Unico divisore per tutto ciò che l'artefatto legge col connettore (≤ 10 MB per file). */
  function dividi<T>(voci:T[],max=PARTE):{da:number;voci:T[]}[]{
    const out:{da:number;voci:T[]}[]=[],enc=new TextEncoder();let cur:T[]=[],da=0,peso=200;
    voci.forEach((p,i)=>{const b=enc.encode(JSON.stringify(p)).length+1;if(cur.length&&peso+b>max){out.push({da,voci:cur});cur=[];da=i;peso=200;}cur.push(p);peso+=b;});
    out.push({da,voci:cur});return out;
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
  async function salvaTesto(f:{id:string;modificato:string},pagine:string[],D=Drive.per()):Promise<void>{
    if(IN_ARTEFATTO||!Drive.collegato||!pagine.some(p=>p.trim()))return;
    const cart=await D.sottocartella('Testi'),vecchi=(await D.cerca('testo-'+f.id+'-')).filter(x=>x.name.startsWith('testo-'+f.id+'-'));
    const parti=dividi(pagine);
    for(let i=0;i<parti.length;i++){
      const corpo:ParteTesto={formato:FORMATO,id:f.id,modificato:f.modificato,parte:i,parti:parti.length,da:parti[i].da,pagine:parti[i].voci};
      const stesso=vecchi.find(x=>x.name===nomeParte(f,i))||vecchi.find(x=>/\.json$/.test(x.name)&&(i?x.name.includes('.p'+(i+1)+'.'):!/\.p\d+\.json$/.test(x.name)));
      await D.carica(nomeParte(f,i),cart,JSON.stringify(corpo),'application/json',stesso&&stesso.id);
    }
  }
  /** Testo salvato di una versione del PDF: cache del dispositivo, poi Drive (e lo mette in cache), o null. */
  async function salvato(f:{id:string;modificato:string}):Promise<string[]|null>{
    const chiave='drv:'+f.id+'@'+f.modificato,c=await TestoPdf.daCache(chiave,'eol');
    if(c)return c;
    const d=await leggiTesto(f);
    if(d)await TestoPdf.inCache(chiave,'eol',d);
    return d;
  }
  const nonArrivato=(nome:string,e:unknown)=>Error('Il testo di «'+nome+'» non è ancora su Drive e il PDF non è arrivato dal connettore di Claude (al massimo 10 MB per file). Nella PWA dal sito tocca «Prepara per Claude» nel libro in Biblioteca. ('+String((e as Error)&&(e as Error).message||e).slice(0,120)+')');
  /** Testo di tutte le pagine di un PDF di Drive: cache del dispositivo, poi testo già su Drive, poi PDF (e nella PWA lo salva su Drive). */
  async function testo(nome:string):Promise<string[]>{
    const D=Drive.per(),f=await trova(nome),d=await salvato(f);
    if(d)return d;
    D.per();   // l'account è cambiato mentre si cercava il testo: il file di UNO non si chiede con il token di DUE
    let pagine:string[];
    try{pagine=await TestoPdf.tutte(()=>PdfCache.prendi(f.id,undefined,f.modificato),'drv:'+f.id+'@'+f.modificato,'eol');}
    catch(e){if(!IN_ARTEFATTO)throw e;throw nonArrivato(nome,e);}
    salvaTesto(f,pagine,D).catch(e=>console.warn('[FontiStudioDrive] testo non salvato su Drive',e));
    return pagine;
  }
  // ---------- B1 (15/12): pagine scelte per lo studio quando il PDF non arriva (nell'artefatto: connettore ≤ 10 MB) ----------
  /** Pagine del PDF di un libro dal testo salvato (stesso lettore di `testo`); senza testo rilancia l'errore, spiegato nell'artefatto. */
  async function alPosto(p:PdfLibro,e:unknown):Promise<string[]>{
    // 16/12: senza la versione nel libro (i dati della PWA arrivano dopo) la si chiede a Drive: i metadati passano anche dal connettore
    let id=suDrive(p),mod=p.driveModificato;
    // 17/12 (foto dell'utente): PDF «locale-…» caricato su un altro dispositivo e mai copiato: in Claude lo stesso file, per nome, su Drive (nella PWA no: test E5)
    if(!id&&IN_ARTEFATTO&&/\.pdf$/i.test(p.nome)){const f=await trova(p.nome).catch(()=>null);if(f)({id,modificato:mod}=f);}
    mod=mod || (id?await Drive.api('files/'+id,{query:{fields:'modifiedTime'}}).then((m:{modifiedTime?:string})=>m.modifiedTime,()=>undefined):undefined);
    const t=id&&mod?await salvato({id,modificato:mod}):null;
    if(t)return t;
    throw IN_ARTEFATTO?nonArrivato(p.nome,e):e;
  }
  /** L'indice PDF è sufficiente anche per scansioni senza testo. Leggi la stessa versione per testo e figure. */
  async function perLettore(p: PdfLibro, errore: unknown) {
    if (!IN_ARTEFATTO) return { pagine: await alPosto(p, errore), pezzo: null };
    const id = suDrive(p);
    if (!id) throw errore;
    const mod = await Drive.api('files/' + id, { query: { fields: 'modifiedTime' } })
      .then(m => m.modifiedTime, () => undefined) || p.driveModificato;
    const pdf = { ...p, driveModificato: mod };
    const pronto = await caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined').then(() => true, () => false);
    const [indice, testo] = await Promise.all([
      pronto && mod ? PdfPezzi.indice(pdf, { id, modificato: mod }) : null,
      mod ? salvato({ id, modificato: mod }).catch(() => null) : null
    ]);
    if (!indice && !testo) throw nonArrivato(p.nome, errore);
    const pagine = testo || [];
    // blocchi grezzi (16/12): il numero di pagine lo sa pdf.js, che apre il PDF a intervalli; col testo salvato basta quello
    if (indice) pagine.length = indice.i.pagine || (testo ? testo.length : (await PdfPezzi.pagina(pdf, 1))?.doc.numPages || 0);
    return { pagine, pezzo: pronto ? (n: number) => PdfPezzi.pagina(pdf, n) : null };
  }
  /** Una copia locale sincronizzata può avere solo i pezzi su Drive. Leggi le pagine richieste dalla lezione. */
  async function pagineLezione(libro: LibroRec, numeri: number[], errore: unknown): Promise<PaginaTestoIdx[]> {
    const fonti = new Map<PdfLibro, Awaited<ReturnType<typeof perLettore>>>();
    const pagine: PaginaTestoIdx[] = [];
    for (const n of numeri) {
      const x = pdfDiPagina(libro, n);   // allineamento R5 2: la conversione unica di app.js
      if (!x) throw errore;
      const file = x.f;
      const fonte = fonti.get(file) || await perLettore(file, errore);
      fonti.set(file, fonte);
      const i = n - x.base - 1;
      let testo = fonte.pagine[i];
      if (testo === undefined) {
        const q = await fonte.pezzo?.(i + 1);
        if (!q) throw errore;
        testo = await TestoPdf.pagina(q.doc, q.n, 'eol');
      }
      pagine.push({ n, testo });
    }
    return pagine;
  }
  /** La pagina come testo, al posto della tela del PDF; lo zoom ingrandisce il carattere. */
  const vista=(t:string,zoom:number,attesa=false)=>h('div',null,h('p.piccolo.tenue',null,attesa ? 'Carico la pagina del PDF da Drive…'
    : 'Il PDF non è arrivato. Per le figure, nella PWA tocca «Prepara per Claude» nel libro in Biblioteca.'),
    h('p.fonti-estratto',{style:{fontSize:zoom+'em'}},t || (attesa ? '' : 'Pagina senza testo.')));
  // ---------- B2 (15/12): quanti libri della Biblioteca hanno su Drive il testo di tutti i loro PDF (una sola ricerca) ----------
  async function leggibili(libri:LibroRec[]):Promise<{n:number;di:number;mancano:LibroRec[]}>{
    const conPdf=libri.filter(l=>l.pdf.length);let nomi=new Set<string>();   // 17/12: anche quali mancano (Spazio li elenca)
    if(conPdf.some(l=>l.pdf.some(p=>p.driveModificato)))nomi=new Set(((await Drive.api('files',{query:{q:"name contains 'testo-' and trashed = false",fields:'files(id,name)',pageSize:'1000'}}) as {files?:{name:string}[]}).files || []).map(x=>x.name));
    const mancano=conPdf.filter(l=>!l.pdf.every(p=>{const id=suDrive(p);return id&&p.driveModificato&&nomi.has(nomeParte({id,modificato:p.driveModificato},0))&&(!(p.byte!>9e6)||p.figure===p.driveModificato);}));   // 24/12 (N36): oltre 9 MB anche le figure
    return {n:conPdf.length-mancano.length,di:conPdf.length,mancano};
  }
  return {trova,identifica,testo,dividi,leggiTesto,salvaTesto,salvato,alPosto,vista,leggibili,dalLettore,scaricaLibro,perLettore,pagineLezione};
})();
/** 23/12 (D: 40% giuste): una lezione di prima in un libro con più PDF non dice il suo file (LezioneRec.fila). Senza scheda né voce del piano, e con più di un
 *  PDF che ha quelle pagine, non si indovina in silenzio: la riga sotto il titolo del concetto (data-nota); false = nessun dubbio. */
function dubbioPdf(z: LezioneRec): string | false | undefined {
  const l = Stato.prendi<LibroRec>(z.fileId), P = z.pagine;
  return l && !(z.fila || z.voce || z.piano) && inFila(l) !== l && l.pdf.filter(f => { const p = f.segmentoDa || 1; return p <= P[0] && p + (f.pagine || 1e4) > P[P.length - 1]; }).length > 1
    && 'Più PDF hanno queste pagine: controlla che sia quello giusto.';
}
/**
 * Mappe blocco 4, intervento 9 (14/12): testo di TUTTE le pagine di un libro, in pagine PDF assolute (segmenti uniti), con la cache
 * locale «imc-testo-pdf». Un solo lettore per Centro (spostato da CentroUI) e revisione delle mappe. Ordine: PDF scelto sul dispositivo
 * (`scelto`, solo Centro), Biblioteca sul dispositivo, Drive per nome (FontiStudioDrive.testo: cache, testo già su Drive, PDF).
 */
async function testoLibro(l: LibroRec, scelto?: (nome: string) => { file: Blob; versione: string } | undefined): Promise<PaginaTestoIdx[]> {
  const out: PaginaTestoIdx[] = [];
  const seg = inFila(l).pdf.map(f => ({ nome: f.nome, base: f.segmentoDa ? f.segmentoDa - 1 : 0 })).sort((a, b) => a.base - b.base);
  for (const sg of seg) {
    const loc = scelto && scelto(sg.nome), p = l.pdf.find(f => f.nome === sg.nome), bib = p && p.id && p.id.startsWith('locale-') ? p.id : '';
    let pag: string[];
    if (loc) pag = await TestoPdf.tutte(async () => loc.file, 'loc:' + l.id + ':' + sg.nome + ':' + loc.versione, 'eol');
    else if (bib) pag = await TestoPdf.tutte(async () => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); return (await Biblioteca.file(bib)).blob; }, 'bib:' + bib, 'eol');
    else pag = await FontiStudioDrive.testo(sg.nome);   // intervento B (15/12): cache, poi testo salvato su Drive, poi PDF
    pag.forEach((testo, i) => out.push({ n: sg.base + i + 1, testo }));
  }
  return out;
}
