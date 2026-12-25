// Ricerca locale e indice del manuale: risultati proposti, mai pagine confermate implicitamente.
const FontiIndiceUI = (() => {
  interface NodoPdf { role?: string; type?: string; id?: string; alt?: string; children?: NodoPdf[]; }
  interface PaginaPdfStrutturata extends PaginaTestoPdf { getStructTree(): Promise<NodoPdf | null>; }
  type EstrattoPdf = { tipo: string; testo: string };
  const RUOLI = new Map(Object.entries({ H: 'Titolo', H1: 'Titolo', H2: 'Sottotitolo', H3: 'Sottotitolo', H4: 'Sottotitolo', H5: 'Sottotitolo', H6: 'Sottotitolo',
    P: 'Paragrafo', Table: 'Tabella', Formula: 'Formula', Caption: 'Didascalia', Figure: 'Figura', Reference: 'Riferimento' }));

  async function elementiStrutturati(doc: { getPage(n: number): Promise<PaginaPdfStrutturata> }, n: number): Promise<EstrattoPdf[]> {
    const p = await doc.getPage(n);
    try {
      const struttura = await p.getStructTree();
      if (!struttura) return [];
      const items = await TestoPdf.contenuto(p, { includeMarkedContent: true });
      const perMarca = new Map<string, string[]>(), marche: (string | undefined)[] = [];
      for (const x of items) {
        if (x.type === 'beginMarkedContent' || x.type === 'beginMarkedContentProps') marche.push(x.id);
        else if (x.type === 'endMarkedContent') marche.pop();
        else if (x.str) for (const id of new Set(marche)) {
          if (!id) continue;
          const contenuto = perMarca.get(id) || [];
          contenuto.push(x.str + (x.hasEOL ? '\n' : ' ')); perMarca.set(id, contenuto);
        }
      }
      const testo = (x: NodoPdf): string => {
        if (x.type === 'content' && x.id) return perMarca.get(x.id)?.join('').trim() || '';
        const figli = (x.children || []).map(testo).filter(Boolean);
        return figli.join(x.role === 'TR' ? ' | ' : x.role === 'Table' ? '\n' : ' ') || x.alt || '';
      };
      const estratti: EstrattoPdf[] = [];
      const visita = (x: NodoPdf): void => {
        const tipo = x.role && RUOLI.get(x.role), brano = tipo && (x.role === 'Figure' && x.alt ? x.alt : testo(x)).trim();
        if (tipo && brano) estratti.push({ tipo, testo: brano });
        if (tipo && x.role !== 'Figure' && x.role !== 'Table') return;
        for (const f of x.children || []) if (!tipo || f.role === 'Caption') visita(f);
      };
      visita(struttura);
      return estratti;
    } finally { p.cleanup?.(); }
  }

  // K2: ogni pagina dichiara indice, documento e versione; senza mappa esatta lo dice e permette di fissarla da qui.
  // U-052 I3: «Conferma» dà un'ancora; la mappa la ricalcola chi salva con MappaLibro.conAncore (la misura resta).
  function mostraRiferimento(box:HTMLElement,l:LibroRec,p:{file:string;pagina:number},fissa?:(a:{stampata:string;pdf:number})=>Promise<void>):void {
    const f=inFila(l).pdf.find(f=>f.nome===p.file),aff=l.mappa?.affidabilita || 'nessuna';
    const voci=aff!=='nessuna' ? (l.indice || []).filter((_,i)=>FontiStudio.daIndice(l,i).intervalli
      .some(x=>x.file===p.file && p.pagina>=x.da && p.pagina<=x.a)) : [];
    const stampata=aff!=='nessuna' && f ? MappaPagine.aStampata(l.mappa,(f.segmentoDa || 1)-1+p.pagina) : null;
    const indice=!l.indice?.length?'Indice del manuale non disponibile: la pagina resta legata solo a documento e versione.':
      aff==='nessuna'?'Indice presente, ma manca la corrispondenza delle pagine stampate: la pagina non è ancora legata a una voce.':
      !voci.length?'Nessuna voce dell’indice con confini verificabili per questa pagina.':
      (aff==='esatta'?'Voci dell’indice: ':'Voci dell’indice stimate, da confermare: ')+voci.map(v=>v.capitolo).join(' · ');
    box.replaceChildren(h('p',null,l.nome+' · '+p.file+' · pagina PDF '+p.pagina+(stampata!==null?' · pagina stampata '+stampata+(aff==='esatta'?'':' (stimata)'):'')),
      h('p',{style:{overflowWrap:'anywhere'}},'Versione: '+(f?.versione || 'non identificata: riseleziona il PDF dal dispositivo')),h('p',null,indice));
    if(!fissa || !f || aff==='esatta' || !l.indice?.length)return;
    const campo=h('input',{'aria-label':'Pagina stampata di questa pagina PDF',placeholder:'es. 23 o xii',size:6}) as HTMLInputElement,esito=h('span',{role:'status'});
    const assoluta=(f.segmentoDa || 1)-1+p.pagina;
    box.appendChild(h('p',null,h('label',null,'Pagina stampata ',campo),' ',h('button.chip',{onclick:async()=>{
      const a={stampata:campo.value.trim(),pdf:assoluta};
      if(!MappaLibro.valida(a)){esito.textContent=' Pagina stampata non valida.';return;}
      try{await fissa(a);}catch(e){esito.textContent=' Corrispondenza non salvata: '+(e instanceof Error?e.message:String(e));}
    }},'Conferma la corrispondenza'),esito));
  }
  function monta(box:HTMLElement,attuale:()=>LibroRec|undefined,valido:()=>boolean,scegli:(v:IntervalloFonteStudio[])=>void):void {
    const account=localStorage.getItem('imc-email') || '',iniziale=attuale();if(!iniziale)return;
    const firma=JSON.stringify([iniziale.pdf,iniziale.indice,iniziale.mappa]);
    const corrente=()=>{const l=attuale();return valido() && box.isConnected && account===(localStorage.getItem('imc-email') || '') && l && JSON.stringify([l.pdf,l.indice,l.mappa])===firma?l:undefined;};
    let giro=0;
    const testo=h('input',{type:'search','aria-label':'Cerca nel manuale',placeholder:'Titolo, termine o formula'}) as HTMLInputElement;
    const affini=h('input',{type:'checkbox','aria-label':'Includi termini affini'}) as HTMLInputElement;
    const stato=h('p.piccolo',{role:'status','aria-live':'polite'}),risultati=h('div'),indice=h('div');
    const parole=(s:string)=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().split(/\s+/).filter(Boolean);
    const termini=()=>{const p=parole(testo.value.trim());return affini.checked?Locale.espandi(p):p;};
    const trova=(s:string)=>{const t=parole(s),p=termini();return !p.length || (affini.checked?
      p.some(w=>t.some(v=>Locale.radice(v)===Locale.radice(w))):p.every(w=>t.join(' ').includes(w)));};
    function proponi(v:IntervalloFonteStudio[]):void {
      if(!corrente()){stato.textContent='Fonte o account cambiato: riapri indice e ricerca.';return;}
      scegli(v);
    }
    function elenco():void {
      ++giro;svuota(risultati);svuota(indice);stato.textContent='';
      const l=corrente();if(!l)return;
      const voci=(l.indice || []).map((v,i)=>({v,i})).filter(x=>trova(x.v.capitolo));
      if(!l.indice?.length)indice.appendChild(h('p.piccolo',null,'Indice non disponibile: puoi cercare nel testo dei PDF locali o indicare le pagine.'));
      else if(!voci.length)indice.appendChild(h('p.piccolo',null,'Nessuna voce dell’indice corrispondente.'));
      for(const {v,i} of voci) {
        const livello=MappaPagine.codiceVoce(v.capitolo).split('.').length;
        const b=h('button.btn-testo',{type:'button',onclick:()=>{
          const l=corrente();if(!l||typeof FontiStudio==='undefined'){stato.textContent='Fonte cambiata: riapri l’indice.';return;}   // 23/12: il chunk ora si carica anche per Altrui, senza fonti-studio.js
          const r=FontiStudio.daIndice(l,i);
          if(!r.intervalli.length){stato.textContent=r.motivi.join(' · ');return;}
          proponi(r.intervalli);
        }},v.capitolo+' · pagina stampata '+v.pagina);
        b.style.marginInlineStart=Math.min(3,livello-1)+'em';indice.appendChild(h('div',null,b));
      }
    }
    const cerca=h('button.chip',{type:'button',onclick:async()=>{
      const l=corrente(),query=testo.value.trim();if(!l || !query){stato.textContent='Scrivi un termine da cercare.';return;}
      const mio=++giro;svuota(risultati);let pagine=0,trovati=0,vuote=0;const mancanti:string[]=[];
      const frase=affini.checked || parole(query).length<2 ? '' : parole(query).join(' ');
      const normalizza=(t:string)=>parole(t).join(' ');
      const segmenti=inFila(l).pdf.slice().sort((a,b)=>(a.segmentoDa || 1)-(b.segmentoDa || 1));
      const sovrapposti=new Map<number,Map<string,string>>();
      const giaLetto=(f:LibroRec['pdf'][number],assoluta:number,brano:string)=>{
        if(!f.segmentoDa || !segmenti.some(s=>s!==f && s.segmentoDa && s.pagine && assoluta>=s.segmentoDa && assoluta<s.segmentoDa+s.pagine))return false;
        const perPagina=sovrapposti.get(assoluta) || new Map<string,string>();
        sovrapposti.set(assoluta,perPagina);
        const chiave=brano.normalize('NFC').replace(/\s+/g,' ').trim();
        const origine=perPagina.get(chiave);
        if(!origine)perPagina.set(chiave,f.nome);
        return !!origine && origine!==f.nome;
      };
      const mostra=(v:IntervalloFonteStudio[],etichetta:string,estratto:string,tipo?:string)=>{
        if(++trovati<=50)risultati.appendChild(h('div',null,
          h('button.btn-testo',{type:'button',onclick:()=>proponi(v)},etichetta),
          tipo ? h('span.piccolo.tenue',{'data-tipo-pdf':tipo},' · '+tipo) : null,h('p.piccolo',null,estratto)));
      };
      let precedente:{file:string;pagina:number;assoluta:number;testo:string}|undefined;const dalTesto:string[]=[];
      stato.textContent='Cerco nei PDF già disponibili su questo dispositivo…';
      for(const f of segmenti) {
        if(mio!==giro || !corrente())return;
        if(!f.id || !f.versione){mancanti.push(f.nome);precedente=undefined;continue;}
        try {
          // allineamento 3 di B1 (15/12): senza il PDF su questo dispositivo (nell'artefatto: oltre i 10 MB) si cerca nel testo salvato su Drive,
          // senza la struttura (titoli, tabelle) che si legge solo dal PDF
          const scorri=async(N:number,testoDi:(n:number)=>Promise<string>,struttura:(n:number)=>Promise<EstrattoPdf[]>)=>{
            for(let n=1;n<=N;n++) {
              if(mio!==giro || !corrente())return;
              const t=await testoDi(n);if(mio!==giro || !corrente())return;
              pagine++;if(!t.trim())vuote++;
              const etichetta=f.nome+' · PDF '+n, pagina={file:f.nome,da:n,a:n}, assoluta=(f.segmentoDa || 1)-1+n;
              const brani=t.trim().split(/\n\s*\n/).filter(Boolean);
              let elementi: EstrattoPdf[] = [];
              try { elementi=await struttura(n); } catch(e) { console.warn('Struttura PDF non leggibile',f.nome,n,e); }
              if(mio!==giro || !corrente())return;
              const nuovi=brani.filter(b=>!giaLetto(f,assoluta,b));
              const strutturato=elementi.find(x=>trova(x.testo) && !giaLetto(f,assoluta,x.testo));
              for(const x of elementi)giaLetto(f,assoluta,x.testo);
              const corrispondenze=brani.filter(trova);
              const estratto=strutturato?.testo || nuovi.find(trova) || (!corrispondenze.length && nuovi.length && trova(nuovi.join(' ')) ? nuovi.join(' ') : '');
              if(estratto)mostra([pagina],etichetta,estratto.slice(0,240),strutturato?.tipo);
              if(frase) {
                const testo=normalizza(t), p=precedente;
                if(n===1 && f.segmentoDa && p && p.file!==f.nome && p.assoluta+1===assoluta && p.testo && testo) {
                  const coda=(' '+p.testo).slice(-frase.length-1), testa=(testo+' ').slice(0,frase.length+1), esatta=' '+frase+' ';
                  const ponte=coda+' '+testa, i=ponte.indexOf(esatta);
                  if(i>=0 && i+1<coda.length && i+esatta.length-1>coda.length+1) {
                    mostra([{file:p.file,da:p.pagina,a:p.pagina},pagina],p.file+' · PDF '+p.pagina+' → '+etichetta,ponte.trim());
                  }
                }
                precedente={file:f.nome,pagina:n,assoluta,testo};
              }
              stato.textContent='Pagine cercate: '+pagine+' · risultati: '+trovati;
            }
          };
          let dati:Uint8Array|PdfAPezzi|undefined,salvato:string[]|undefined;
          try{dati=await PdfCache.prendi(f.id,undefined,f.versione,true);}catch(e){await caricaFontiDrive();salvato=await FontiStudioDrive.alPosto(f,e);}
          if(salvato){const t=salvato;dalTesto.push(f.nome);await scorri(t.length,async n=>t[n-1] || '',async()=>[]);}
          else await TestoPdf.con(dati!,doc=>scorri(doc.numPages,n=>TestoPdf.pagina(doc,n,'eol',f.id+'@'+f.versione),n=>elementiStrutturati(doc,n)));
        }catch(e){console.warn('Ricerca PDF incompleta',e);mancanti.push(f.nome);precedente=undefined;}
      }
      if(mio!==giro || !corrente())return;
      stato.textContent='Ricerca terminata: '+pagine+' pagine · '+trovati+' risultati'+(trovati>50?' (mostrati i primi 50; restringi la ricerca)':'')+
        (mancanti.length?' · File non cercati: '+mancanti.join(', '):'')+(dalTesto.length?' · Cercati nel testo salvato su Drive, senza titoli e tabelle: '+dalTesto.join(', '):'')+(vuote?' · Pagine senza testo utile: '+vuote+'; nessuna ricerca nelle immagini.':'');
    }},'Cerca nei PDF locali');
    testo.oninput=elenco;affini.onchange=elenco;
    box.append(h('label',null,'Cerca nel manuale',testo),h('label.piccolo',null,affini,' Includi termini affini'),
      h('p.piccolo',null,'I termini affini sono suggerimenti locali, non equivalenze scientifiche. Scegli una voce o un risultato, poi controlla e conferma le pagine. Nessun download automatico dei PDF.'),
      cerca,h('button.chip',{type:'button',onclick:()=>{++giro;stato.textContent='Ricerca interrotta; i risultati parziali non attestano la copertura del manuale.';}},'Interrompi ricerca'),
      stato,indice,risultati);elenco();
  }
  return {monta,mostraRiferimento};
})();
