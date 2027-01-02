// Percorso delle fonti: risoluzione spiegabile, separata dalla conferma delle pagine e dalla padronanza.
interface RichiestaFonteStudio { chiave: string; titolo: string; sinonimi?: string[]; }
interface IntervalloFonteStudio { file: string; da: number; a: number; }
interface LetturaFonteStudio { firma: string; ultima: { file: string; pagina: number }; lette: string[]; segnalibri: string[]; chiave?: string; quando?: number; }
interface PaginaRecenteStudio { chiave: string; titolo: string; file: string; pagina: number; quando: number; }
interface RisoluzioneFonteStudio {
  stato: 'da_confermare' | 'confermato' | 'conflitto' | 'mancante';
  voci: number[]; intervalli: IntervalloFonteStudio[]; motivi: string[];
}
const FontiStudio = (() => {
  const slugLibro = (x: string) => (x || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
  const idLibro = (materia: string, nome: string) => 'lib-' + slugLibro(materia) + '-' + slugLibro(nome);
  /** 24/12 (D): un libro eliminato intero sta nel Cestino con indice, pagine confermate e letture. Chi riaggiunge il suo PDF riparte da lì (così com'era, da salvare), mai da zero sopra di lui.
   *  Non quello tolto al cambio di account, né di un altro account. */
  function eliminato(id: string): LibroRec | undefined {
    const l = Stato.rec.get(id) as LibroRec & { acc?: string; tolto?: string } | undefined; let io = ''; try { io = String(JSON.parse(localStorage.getItem('imc-email') || '""')).toLowerCase(); } catch { /* nessun account */ }
    if (!l?.deleted || l.type !== 'libro' || l.tolto || !l.nome || l.acc && io && l.acc !== io) return undefined;
    const r = { ...l, pdf: l.pdf || [] }; delete r.deleted; return r;
  }
  /** Il libro con questo id, anche se è nel Cestino. */
  const conCestino = (id: string): LibroRec | undefined => Stato.prendi<LibroRec>(id) || eliminato(id);
  /** N39 (24/12, D): `idLibro` tiene solo lettere latine senza accenti e cifre: «Lez 1.2» e «Lez 1_2», «Società» e «societa», due titoli in greco avevano lo stesso id e finivano in un libro solo, in
   *  silenzio. È lo stesso libro se ha quel nome, un PDF con quel nome di file (anche rinominato) o nessun PDF; se no un id col nome esatto, uguale su ogni dispositivo. Gli id di oggi non cambiano.
   *  Unica regola: la usano Biblioteca, Centro e strumenti quiz (24/12, 6g.1.i: il Centro cercava con l'id corto, e scelto «Lez 1-2» riscriveva nome e PDF di «Lez 1.2»). */
  const esatto = (x: string) => (x || '').normalize('NFC').replace(/\s+/g, ' ').trim(), coda = (x: string) => '~' + sha256Hex(x).slice(0, 8), suoi = (id: string) => { const l = conCestino(id); return l && [...l.pdf, ...l.pdfCestino || []]; };
  const eLui = (id: string, nome: string, file: string[]): boolean => { const f = suoi(id); return !!f && (!f.length && !id.includes('~') || esatto(conCestino(id)!.nome) === esatto(nome) || f.some(p => file.some(x => esatto(p.nome) === esatto(x)))); };
  /** 6g.1.q (25/12): la Biblioteca passa il codice della materia («ECO»), il Centro il nome («Economia»), e lo stesso libro nasceva due volte. Gli id con cui può essere nato: prima quello chiesto. */
  const basi = (materia: string, nome: string): string[] => [...new Set([materia, nomeMateria(materia), ...codiciMaterie(), ...Stato.tutti<LibroRec>('libro').map(l => l.materia)]
    .filter(m => m === materia || stessaMateria(m, materia)).map(m => idLibro(m, nome)))];
  /** I libri nati con questo nome, con qualunque coda: prima i vivi, poi quelli nel Cestino. Quelli nati con l'altro modo di dire la materia solo se con questo non ce n'è di vivi: chi ha già i due libri continua a usare lo stesso. */
  function omonimi(materia: string, nome: string, ...file: string[]): string[] {
    const di = (b: string[]) => Array.from(Stato.rec.keys()).filter(id => b.some(x => (id + '~').startsWith(x + '~')) && eLui(id, nome, file)).sort(), vivo = (id: string) => !!Stato.prendi(id);
    const [base, ...altre] = basi(materia, nome), suoi = di([base]), vivi = suoi.filter(vivo), gli = vivi.length ? [] : di(altre);
    return [...vivi, ...gli.filter(vivo), ...suoi.filter(id => !vivo(id)), ...gli.filter(id => !vivo(id))];
  }
  /** 25/12 (D, difetto alto): con l'id dal solo nome, due PDF diversi chiamati «Lezione 1.pdf» e aggiunti su due dispositivi diventavano un libro solo. `pdf` = l'id del file che entra ('' = si cerca soltanto):
   *  un libro NUOVO nasce con la sua impronta nell'id (lo stesso file ha lo stesso id ovunque); uno che c'è si trova come prima, per nome. Due omonimi vivi: non si sa quale dei due, e non si tocca nessuno. */
  function idPer(materia: string, nome: string, pdf: string, ...file: string[]): string {
    const base = idLibro(materia, nome), o = omonimi(materia, nome, ...file), suo = pdf && o.find(id => suoi(id)!.some(p => p.id === pdf));
    if (suo) return suo; if (o.length && o.filter(id => Stato.prendi<LibroRec>(id)?.pdf.some(p => p.id)).length < 2) return o[0];
    for (let k = 0, id = pdf || o.length ? base + coda(pdf || esatto(nome)) : base; ; id = base + coda((pdf || esatto(nome)) + (k++ || ''))) if (!conCestino(id) || eLui(id, nome, file)) return id;
  }
  /** Il libro di un PDF letto per un piano e non ancora in Biblioteca (`file` = il suo nome su Drive, o l'id se Drive non risponde). L'id nasce da quello del file, come nelle versioni prima del 25/12,
   *  mai dal nome (D): su due dispositivi due file omonimi diventavano un libro solo, e un piano apriva le pagine dell'altro. Dal cestino torna com'era, col suo nome. */
  function dalPiano(materia: string, id: string, file: string, pagine: number): LibroRec {
    const lid = idLibro(materia, id), c = conCestino(lid), nome = c?.pdf.concat(c.pdfCestino || []).find(x => x.id === id)?.nome || file;
    return Biblioteca.unisci(c, lid, materia, c && c.nome !== id ? c.nome : file.replace(/\.pdf$/i, ''), '', { nome, id, pagine } as PdfLibro);
  }
  function intervalli(testo: string, file: string): IntervalloFonteStudio[] {
    const out = testo.split(/[,;\n]+/).filter(x => x.trim()).map(x => {
      const m = /^\s*(\d+)\s*(?:[-–]\s*(\d+))?\s*$/.exec(x);
      if (!m) throw new Error('Usa pagine PDF come 5-8, 12-14.');
      const da = Number(m[1]), a = Number(m[2] || m[1]);
      if (!Number.isSafeInteger(da) || !Number.isSafeInteger(a) || da < 1 || a < da) throw new Error('Controlla l’ordine delle pagine.');
      return {file,da,a};
    }).sort((a,b) => a.da-b.da);
    const uniti: IntervalloFonteStudio[] = [];
    for (const x of out) { const p = uniti[uniti.length-1]; if (p && x.da <= p.a+1) p.a = Math.max(p.a,x.a); else uniti.push({...x}); }
    return uniti;
  }
  const titolo = (s: string) => s.replace(/^\s*\d+(?:\.\d+)*\s*[.:–-]?\s*/, '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  function firma(l: LibroRec, intervalli: IntervalloFonteStudio[]): string {
    return JSON.stringify(intervalli.map(v => {
      const p = l.pdf.find(p => p.nome === v.file);
      return [v.file, p?.id || '', p?.versione || '', v.da, v.a];
    }));
  }
  function validaIntervalli(l: LibroRec, intervalli: IntervalloFonteStudio[]): void {
    if (!intervalli.length) throw new Error('Indica almeno un intervallo.');
    for (const v of intervalli) {
      const fs = l.pdf.filter(f => f.nome === v.file), p = fs[0];
      if (fs.length !== 1 || !p.versione) throw new Error('Identifica il PDF e la sua versione prima di confermare le pagine.');
      if (!Number.isInteger(v.da) || !Number.isInteger(v.a) || v.da < 1 || v.a < v.da || p.pagine && v.a > p.pagine) throw new Error('Intervallo fuori dalle pagine del PDF.');
    }
  }
  function conferma(l: LibroRec, chiave: string, intervalli: IntervalloFonteStudio[], quando: number): LibroRec {
    validaIntervalli(l, intervalli);
    const copia = normalizza(intervalli);
    return {...l, risoluzioniStudio: {...l.risoluzioniStudio, [chiave]: {intervalli: copia, firma: firma(l,copia), quando}}};
  }
  function normalizza(lista:IntervalloFonteStudio[]):IntervalloFonteStudio[] {
    const per=new Map<string,IntervalloFonteStudio[]>();
    for(const v of lista)per.set(v.file,[...per.get(v.file) || [],v]);
    return Array.from(per,([file,voci])=>intervalli(voci.map(v=>v.da+'-'+v.a).join(','),file)).flat();
  }
  function risolvi(l: LibroRec, r: RichiestaFonteStudio): RisoluzioneFonteStudio {
    const mano = l.risoluzioniStudio?.[r.chiave];
    if (mano) {
      let valida = mano.firma === firma(l, mano.intervalli);
      try { validaIntervalli(l, mano.intervalli); } catch (_) { valida = false; }
      return {stato:valida ? 'confermato' : 'conflitto',voci:[],intervalli:mano.intervalli.map(v => ({...v})),
        motivi:[valida ? 'pagine confermate da te per questa versione del PDF' : 'PDF cambiato o non disponibile: riconferma le pagine; la correzione precedente è conservata']};
    }
    const nomi = [r.titolo, ...r.sinonimi || []].map(titolo).filter(Boolean);
    const voci = (l.indice || []).flatMap((v, i) => nomi.includes(titolo(v.capitolo)) ? [i] : []);
    const out: RisoluzioneFonteStudio = { stato: 'mancante', voci, intervalli: [], motivi: [] };
    if (!voci.length) { out.motivi.push('nessun titolo corrispondente nell’indice: scegli il capitolo o indica le pagine'); return out; }
    if (voci.length !== 1) { out.stato = 'conflitto'; out.motivi.push('più voci dell’indice hanno lo stesso titolo: scegli quella corretta'); return out; }
    return daIndice(l,voci[0]);
  }
  function daIndice(l:LibroRec,i:number):RisoluzioneFonteStudio {
    const voce=l.indice?.[i];
    const out:RisoluzioneFonteStudio={stato:voce?'da_confermare':'mancante',voci:voce?[i]:[],intervalli:[],motivi:[]};
    if(!voce){out.motivi.push('Voce dell’indice non disponibile.');return out;}
    out.motivi.push('titolo esatto nell’indice');
    const p = MappaPagine.dallIndice(l.indice!, l.mappa, voce.capitolo);
    if (!p || p.pdfDa === null || p.pdfA === null) { out.motivi.push('confini PDF incompleti: conferma la corrispondenza delle pagine e la fine del capitolo'); return out; }
    const seg = inFila(l).pdf.map(f => ({...f, base:(f.segmentoDa || 1)-1})).sort((a,b) => a.base-b.base);
    seg.forEach((f,i) => {
      // 26/12: mai oltre la fine del file, se si sa: tolta una parte del libro, le sue pagine finivano su quella prima
      const da = Math.max(p.pdfDa!,f.base+1), a = Math.min(p.pdfA!,seg[i+1]?.base ?? p.pdfA!,f.pagine ? f.base+f.pagine : 1e9);
      if (da <= a) out.intervalli.push({file:f.nome,da:da-f.base,a:a-f.base});
    });
    if (!out.intervalli.length) out.motivi.push('nessun segmento PDF per l’intervallo');
    return out;
  }
  /** Il libro e il file di una citazione: per id, titolo o id del PDF. Un libro nato da un piano aveva per titolo l'id di Drive, e le domande scritte allora citano quello (25/12, D). */
  const cita=(l:LibroRec,r:SourceRefN)=>!!r.libro && (l.id===r.libro || l.nome?.trim().toLowerCase()===r.libro.trim().toLowerCase() || l.pdf.some(p=>p.id===r.libro));
  const suo=(f:PdfLibro,r:SourceRefN)=>f.nome===r.file || !!f.id && f.id===r.file;
  /** Il libro che contiene la pagina citata; `id` = quello già aperto dal quiz. Fra libri con lo stesso titolo decide la versione del PDF (l'impronta dei suoi byte): se non basta non si sceglie a caso. */
  function citato(r:SourceRefN,id?:string):LibroRec {
    const ls=Stato.tutti<LibroRec>('libro').filter(l=>!l.deleted && (l.id===id || cita(l,r))),v=ls.length>1?ls.filter(l=>!!r.versione && l.pdf.some(f=>f.versione===r.versione && (!r.file || suo(f,r)))):ls;
    if(v.length!==1)throw Error('Identifica un solo libro corrispondente alla citazione.');return v[0];
  }
  function paginaCitata(l:LibroRec,r:SourceRefN):{file:string;pagina:number} {
    if(!r.libro || (!cita(l,r) && slugLibro(r.libro)!==slugLibro(l.nome)))throw Error('Il libro citato non corrisponde al manuale selezionato.');
    const fs=l.pdf.filter(f=>!r.file || suo(f,r)),f=fs[0];
    if(fs.length!==1 || !f.id || !f.versione)throw Error('Identifica il file PDF della citazione.');
    if(!r.versione)throw Error('Citazione senza versione: verifica l’edizione e le pagine nel libro; nessun salto automatico.');
    if(r.versione!==f.versione)throw Error('La citazione appartiene a un’altra versione del PDF.');
    const t=(r.pagina || '').trim();
    if(!/^(?:[1-9]\d*|[ivxlcdm]+)$/i.test(t))throw Error('La citazione non indica una singola pagina precisa.');
    if(r.numerazione!=='pdf' && l.mappa?.affidabilita!=='esatta')throw Error('Conferma la corrispondenza delle pagine stampate prima del salto.');
    const assoluta=r.numerazione==='pdf'?Number(t):MappaPagine.aPdf(l.mappa,t);
    // 23/12: niente inFila qui. Un riferimento con file e versione conta le pagine dentro il suo file: quelli già salvati non cambiano
    const pagina=assoluta===null?NaN:assoluta-(r.numerazione==='pdf'?0:(f.segmentoDa || 1)-1);
    if(!Number.isSafeInteger(pagina) || pagina<1 || !f.pagine || pagina>f.pagine)throw Error('La pagina citata è fuori dal PDF identificato.');
    return {file:f.nome,pagina};
  }
  /** A104: domande che citano ogni pagina PDF; «verificate» solo con attestazione manuale sulla stessa pagina. */
  function copertura(l:LibroRec,domande:DomB[]):Record<string,{citate:number;verificate:number}> {
    const out:Record<string,{citate:number;verificate:number}>={};
    for(const q of domande){
      let p:{file:string;pagina:number};if(!q.sourceRef)continue;try{p=paginaCitata(l,q.sourceRef);}catch(_){continue;}
      const x=out[p.file+'#'+p.pagina]||={citate:0,verificate:0},f=q.verificaStudio?.fonte;x.citate++;
      if(f?.file===p.file && f.versione===l.pdf.find(y=>y.nome===p.file)?.versione && f.pagina===p.pagina)x.verificate++;
    }
    return out;
  }
  /** A106: ultime pagine aperte nel libro, una voce per pagina, più recente prima. */
  const recenti=(l:LibroRec,v:PaginaRecenteStudio,max=6):PaginaRecenteStudio[]=>[v,...(l.pagineRecenti || []).filter((x:PaginaRecenteStudio)=>x.file!==v.file || x.pagina!==v.pagina)].slice(0,max);
  /** 16/12 (lezione L4): intervalli confermati (pagine dei file) → pagine del libro; una sola conversione per Studia, lezione e padronanza. */
  return { risolvi, daIndice, conferma, firma, idLibro, eliminato, conCestino, idPer, basi, omonimi, esatto, dalPiano, intervalli, normalizza, citato, paginaCitata, copertura, recenti };
})();
