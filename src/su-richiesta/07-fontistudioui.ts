// Fonte -> intervalli confermati -> lettura riprendibile. Nessuna chiamata AI e nessun aggiornamento di padronanza.
interface OpzLettoreFonteStudio {contenitore?:HTMLElement;libro?:string;chiave?:string;soloFonte?:boolean;citazione?:SourceRefN;suLibro?:(id:string)=>void;alPagina?:()=>void;}
const FontiStudioUI = (() => {
  function daVoce(voce: VocePiano): void {
    const t=Studio.trovaSotto(voce.k); if(!t){avviso('Apri il dettaglio di questa attività per scegliere le risorse.');return;}
    const schede=t.sub.microstep.flatMap(mi=>mi.schede.map(s=>({micro:mi.n,s})));
    if(!schede.length){avviso('Questa attività non ha ancora schede collegate.');return;}
    const libri=Stato.tutti<LibroRec>('libro'),quando=(id:string)=>Math.max(0,...libri.map(l=>l.lettureStudio?.[id]?.quando || 0));
    const aperte=schede.map((x,i)=>({i,q:Studio.prog(x.s.id)?.fatta?0:quando(x.s.id)})).sort((a,b)=>b.q-a.q);
    let scelta=aperte[0]?.q?aperte[0].i:Math.max(0,schede.findIndex(x=>!Studio.prog(x.s.id)?.fatta));
    const sel=h('select',{'aria-label':'Scheda da studiare'},...schede.map((x,i)=>h('option',{value:String(i),selected:i===scelta || undefined},x.micro+' · '+x.s.titolo))) as HTMLSelectElement;
    sel.onchange=()=>{scelta=Number(sel.value);};
    const f=foglio({titolo:voce.t,corpo:h('div.modulo',null,
      h('h2',null,t.sub.titolo),h('p',null,'Obiettivo: '+voce.t),
      voce.min?h('p.piccolo',null,'Tempo previsto nel piano: '+voce.min+' minuti'):null,
      h('p.piccolo',null,'Apri le pagine del manuale, poi verifica quello che hai studiato. La lettura resta distinta dalla preparazione verificata.'),
      h('label',null,'Da dove riprendere',sel),
      h('button.btn',{onclick:()=>{f.chiudi();const x=schede[scelta];apri(t.pk,t.mat.m,x.micro,x.s);}},'Inizia a studiare'),
      h('details',null,h('summary',null,'Dettagli e altre attività'),...schede.map(x=>h('button.btn-testo',{onclick:()=>{f.chiudi();apriScheda(t.pk,t.mat.m,x.micro,x.s);}},x.s.titolo))))});
  }
  function apri(pk: PkStep, m: string, micro: string, scheda: SchedaS,opz:OpzLettoreFonteStudio={}):()=>void {
    const account = localStorage.getItem('imc-email') || '', materia = pk.materie.find(x => x.m === m)?.nome || m;
    const richiesta: RichiestaFonteStudio = {chiave:opz.citazione?'cit-'+sha256Hex(JSON.stringify(opz.citazione)):opz.chiave || scheda.id,titolo:scheda.titolo};
    function risolviLettura(l:LibroRec):RisoluzioneFonteStudio {
      if(!opz.citazione)return FontiStudio.risolvi(l,richiesta);
      const p=FontiStudio.paginaCitata(l,opz.citazione);
      return {stato:'confermato',voci:[],intervalli:[{file:p.file,da:p.pagina,a:p.pagina}],motivi:['Pagina della citazione per il file e la versione indicati. La selezione di studio resta invariata.']};
    }
    let libro=opz.libro?Stato.prendi<LibroRec>(opz.libro):undefined, primaApertura=!libro, documenti = new Map<string, Awaited<ReturnType<typeof TestoPdf.apri>>|string[]>(), giro = 0, ridisegna:ResizeObserver|undefined,chiuso=false,notificato='';
    const libera=()=>{chiuso=true;++giro;ridisegna?.disconnect();for(const doc of documenti.values())void TestoPdf.chiudi(doc as never);documenti.clear();};
    const dentro=opz.contenitore?h('div.fonti-dentro-quiz'):null;if(dentro)opz.contenitore!.appendChild(dentro);
    const v=dentro?{corpo:dentro,chiudi:()=>{libera();dentro.remove();}}:visore('Studia · '+scheda.titolo,libera);
    const valido = () => !chiuso && v.corpo.isConnected && account === (localStorage.getItem('imc-email') || '');
    const stato = h('p.piccolo', {'role':'status','aria-live':'polite'});
    const retry=h('button.btn.neutro',{hidden:true,onclick:async()=>{try{const l=attuale();if(!l)throw Error('Libro non più disponibile.');await salva({...l});if(v.corpo.querySelector('.fonti-prepara'))prepara(true);}catch(e){messaggio(e);}}},'Riprova salvataggio fonte');
    let salvataggio=0;
    async function salva(l: LibroRec): Promise<void> {
      if (!valido()) throw new Error('Account cambiato: riapri lo studio.');
      const n=++salvataggio;libro=l;stato.textContent = 'Salvataggio…';
      try { await Stato.atomico(() => { Stato.salva(l,true); });if(n===salvataggio){retry.hidden=true;stato.textContent='Salvato su questo dispositivo';if(valido()&&notificato!==l.id){notificato=l.id;opz.suLibro?.(l.id);}} }
      catch(e) {console.warn('Fonte non salvata',e);if(n===salvataggio){retry.hidden=false;stato.textContent='Non salvato: riprova prima di chiudere.';}throw Error('Non salvato: riprova prima di chiudere.');}
    }
    const messaggio = (e: unknown) => { stato.textContent = e instanceof Error ? e.message : String(e); };
    const attuale = () => libro ? Stato.prendi<LibroRec>(libro.id) : undefined;
    function strumentiIndice():HTMLElement {
      const box=h('div'),d=h('details.fonti-indice',null,h('summary',null,'Indice e ricerca nel manuale'),box) as HTMLDetailsElement;
      d.addEventListener('toggle',async()=>{if(!d.open || box.childNodes.length)return;
        try {await caricaChunk('fonti-indice.js',()=>typeof FontiIndiceUI!=='undefined');
          if(valido() && box.isConnected)FontiIndiceUI.monta(box,attuale,valido,v=>prepara(true,undefined,v));
        }catch(e){messaggio(e);}
      });return d;
    }
    function prepara(forza = false,preferito?:string,proposta?:IntervalloFonteStudio[]): void {
      if (!valido()) return;
      ++giro; ridisegna?.disconnect();
      svuota(v.corpo);
      const corpo = h('div.modulo.fonti-prepara'); v.corpo.appendChild(corpo);
      // U-052 I2: libri e selettore della Biblioteca (materia per codice o per nome; «＋ Aggiungi un libro…» in fondo)
      const libri = libriScelta({materia:m,serve:'uno'}).filter(l=>stessaMateria(l.materia,m));
      if(primaApertura){const suoi=libri.filter(l=>l.nome===pk.risorse.libri[m]?.nome);libro=suoi.length===1?suoi[0]:libri.length===1?libri[0]:undefined;primaApertura=false;}
      const selezione = campoLibro(()=>libriScelta({materia:m,serve:'uno'}),libro?.id || '',{vuota:'Nuovo libro dai PDF',materia:m,etichetta:'Libro da studiare'});
      selezione.addEventListener('change',() => {libro=Stato.prendi<LibroRec>(selezione.value); prepara();});
      const nomeLibro=h('input',{type:'text',value:libro?.nome || '',placeholder:'Nome del libro','aria-label':'Nome del libro per i PDF'}) as HTMLInputElement;
      const file = h('input',{type:'file',accept:'application/pdf',multiple:true,'aria-label':'Scegli il PDF da studiare'}) as HTMLInputElement;
      const pagine = h('input',{type:'text',placeholder:'5-8, 12-14','aria-label':'Intervalli di pagine del PDF'}) as HTMLInputElement;
      const fonte = h('select',{'aria-label':'File PDF degli intervalli'},...(libro?.pdf || []).map(f=>h('option',{value:f.nome},f.nome))) as HTMLSelectElement;
      const extra=h('div.fonti-intervalli'),righe:{file:HTMLSelectElement;pagine:HTMLInputElement;box:HTMLElement;rimuovi:HTMLButtonElement}[]=[];
      let numeroRiga=0;
      function aggiungiRiga(nome='',valore=''):void {
        const n=++numeroRiga;
        const sel=h('select',{'aria-label':'File PDF aggiuntivo '+n},...(attuale()?.pdf || []).map(f=>h('option',{value:f.nome,selected:f.nome===nome || undefined},f.nome))) as HTMLSelectElement;
        const campo=h('input',{type:'text',value:valore,placeholder:'5-8, 12-14','aria-label':'Pagine PDF aggiuntive '+n}) as HTMLInputElement;
        const rimuovi=h('button.chip',{type:'button',onclick:()=>{invalida();righe.splice(righe.findIndex(r=>r.box===box),1);box.remove();}},'Rimuovi intervallo '+n) as HTMLButtonElement;
        const box=h('fieldset',null,h('legend',null,'Altro file o intervallo '+n),h('label',null,'File',sel),h('label',null,'Pagine PDF',campo),rimuovi);
        sel.onchange=invalida;campo.oninput=invalida;righe.push({file:sel,pagine:campo,box,rimuovi});extra.appendChild(box);
      }
      const aggiungi=h('button.chip',{type:'button',onclick:()=>{invalida();aggiungiRiga();}},'Aggiungi un altro file o intervallo');
      const drive=h('button.btn.neutro',{type:'button',hidden:!libro?.pdf.length,onclick:async()=>{
        invalida();occupato(true);
        try{
          const prima=attuale();if(!prima)throw Error('Scegli prima un libro.');
          stato.textContent='Controllo i PDF su Drive…';await caricaFontiDrive();
          const trovati:Awaited<ReturnType<typeof FontiStudioDrive.identifica>>[]=[];
          for(const f of prima.pdf){trovati.push(await FontiStudioDrive.identifica(f));if(!valido() || !corpo.isConnected)return;}
          const corrente=attuale();
          if(!corrente || JSON.stringify(corrente.pdf)!==JSON.stringify(prima.pdf))throw Error('Il libro è cambiato durante il controllo: riapri le fonti.');
          // U-204 resto: come «Aggiungi» in Biblioteca, la versione sostituita va in `precedenti` e la sua mappa si sospende;
          // la misura dalle etichette del PDF passa dall'unica regola (prima la mappa si scriveva a mano, senza misura né firma)
          const v=conVersioni(corrente,trovati.map(t=>t.pdf),Date.now());
          const x=v.cambia?MappaLibro.sospendi(v.l):v.l;
          const m=trovati.length===1?trovati[0].mappa:null;
          await salva(m?MappaLibro.conMisura(x,m):x);
          prepara(true);
        }catch(e){messaggio(e);}finally{occupato(false);}
      }},'Collega o aggiorna i PDF da Drive');
      const anteprima = h('div',{'aria-label':'Testo estratto da controllare'});
      let daConfermare: IntervalloFonteStudio[] = [], revisione=0, controllata:string|undefined;
      const firmaControllo=(l:LibroRec)=>JSON.stringify([l.id,FontiStudio.firma(l,daConfermare),pagine.value,fonte.value,righe.map(r=>[r.file.value,r.pagine.value])]);
      const invalida=()=>{++revisione;controllata=undefined;conferma.hidden=true;svuota(anteprima);};
      const occupato=(si:boolean)=>{for(const el of [file,pagine,fonte,nomeLibro,selezione,controlla,conferma,aggiungi,drive,...righe.flatMap(r=>[r.file,r.pagine,r.rimuovi])])si?el.setAttribute('disabled',''):el.removeAttribute('disabled');};
      const conferma = h('button.btn',{type:'button',hidden:true,onclick:async()=>{
        try { const l=attuale(); if(!l)return;if(controllata!==firmaControllo(l)){invalida();throw Error('Le pagine sono cambiate: ricontrollale prima di confermare.');}
          occupato(true);await salva(FontiStudio.conferma(l,richiesta.chiave,daConfermare,Date.now()));await leggi();
        } catch(e) {messaggio(e);}finally{occupato(false);}
      }},'Conferma queste pagine');
      const controlla = h('button.btn.neutro',{type:'button',onclick:async()=>{
        const mio=++revisione;occupato(true);
        try {
          const l=attuale(); if(!l)throw Error('Scegli prima un PDF.');
          daConfermare=FontiStudio.normalizza([{file:fonte,pagine},...righe].flatMap(r=>{
            const lista=FontiStudio.intervalli(r.pagine.value,r.file.value);if(!lista.length)throw Error('Indica le pagine per ogni file o rimuovi la riga vuota.');return lista;
          }));
          FontiStudio.conferma(l,richiesta.chiave,daConfermare,Date.now()); // sola validazione: niente salvataggio prima del controllo visivo
          svuota(anteprima); conferma.hidden=true;
          for(const it of daConfermare) {
            const doc=await documento(l,it.file), f=l.pdf.find(f=>f.nome===it.file)!;
            for(let n=it.da;n<=it.a;n++) {
              const testo=await testoDi(doc,n,f);
              if(!valido() || !corpo.isConnected || mio!==revisione)return;
              anteprima.appendChild(h('details',{open:n===it.da || undefined},h('summary',null,it.file+' · PDF '+n),h('p',null,testo || 'Testo non estraibile: controlla il PDF e trascrivi il contenuto prima di generare domande.')));
            }
          }
          anteprima.appendChild(h('p.piccolo',null,'Controlla titoli, formule e tabelle nel PDF. Il testo estratto non certifica la correttezza scientifica.'));
          controllata=firmaControllo(l);conferma.hidden=false;
        } catch(e) {messaggio(e);}finally{occupato(false);}
      }},'Controlla queste pagine');
      pagine.addEventListener('input',invalida);fonte.addEventListener('change',invalida);
      // U-052 I2: i PDF dal dispositivo entrano dall'ingresso della Biblioteca (doppioni, versioni); il libro scelto o quello col nome scritto
      file.onchange=async()=>{
        const files=Array.from(file.files || []); if(!files.length)return;
        invalida();const mio=revisione,n=nomeLibro.value.trim();occupato(true);
        try {
          await caricaBibliotecaUI();
          const a=await BibliotecaUI.daDispositivo(files,m,'',undefined,libro && (!n || n===libro.nome)?libro:{nome:n || files[0].name.replace(/\.pdf$/i,'')},stato);if(a.perche)avviso(a.perche,9000);
          let l=Stato.tutti<LibroRec>('libro').find(x=>!x.deleted && x.pdf.some(f=>f.id===a.ids[0]));
          if(!valido() || !corpo.isConnected || mio!==revisione || !l){if(!l)stato.textContent=a.note.join('. ') || a.perche || 'Nessun PDF aggiunto.';return;}
          const f=files.find(f=>f.name===l!.pdf[0].nome && !a.note.some(x=>x.startsWith(f.name+':')));   // file nuovo: mappa dalle etichette
          if(f && l.fonte!=='mano' && l.pdf.length===1){const mappa=await caricaChunk('pdf-pezzi.js',()=>typeof PdfPezzi!=='undefined').then(()=>PdfPezzi.con(f,async doc=>MappaPagine.daEtichette(await doc.getPageLabels() || [])));
            const ora=Stato.prendi<LibroRec>(l.id);if(!ora){nonCe('libro');return;}await salva(l={...ora,mappa});}   // 25/12: il libro di adesso, può essere cambiato mentre si leggevano le etichette
          libro=l;prepara(true,files[0].name);if(a.note.length)stato.textContent=a.note.join('. ');
        }catch(e){messaggio(e);}finally{occupato(false);}
      };
      let risoluzione: RisoluzioneFonteStudio | undefined;
      if(libro) {
        risoluzione=risolviLettura(libro);
        if(risoluzione.stato==='confermato' && !forza){void leggi().catch(messaggio);return;}
        const gruppi=new Map<string,string[]>();
        for(const x of proposta || risoluzione.intervalli)gruppi.set(x.file,[...gruppi.get(x.file) || [],x.da===x.a?String(x.da):x.da+'-'+x.a]);
        for(const [i,[nome,range]] of [...gruppi].entries()){
          if(i===0){fonte.value=nome;pagine.value=range.join(', ');}else aggiungiRiga(nome,range.join(', '));
        }
        if(preferito && fonte.value!==preferito){fonte.value=preferito;pagine.value='';for(const r of righe)r.box.remove();righe.length=0;}
      }
      corpo.append(h('h2',null,scheda.titolo),h('p.piccolo',null,materia+' · '+micro+' · Leggere e spuntare non aumentano la padronanza.'),
        h('label',null,'Libro',selezione),h('label',null,'Nome del libro per i PDF',nomeLibro),h('label',null,'PDF dal dispositivo (uno o più file)',file),drive,
        h('p.piccolo',null,risoluzione?.motivi.join(' · ') || 'Collega il manuale. Puoi anche scegliere un PDF senza accedere a Google.'),
        ...(libro?[strumentiIndice()]:[]),...(proposta?[h('p.piccolo',null,'Pagine proposte da indice o ricerca: controllale prima di confermare. La selezione salvata resta invariata.')]:[]),
        h('label',null,'File',fonte),h('label',null,'Pagine del PDF, anche intervalli separati',pagine),extra,aggiungi,controlla,anteprima,conferma,stato,retry);
    }
    async function documento(l: LibroRec, nome: string) {
      const f=l.pdf.find(f=>f.nome===nome); if(!f?.id || !f.versione)throw Error('Scegli il PDF per identificarne la versione.');
      const key=f.id+'@'+f.versione;
      if(!documenti.has(key)){let doc;   // B1 (15/12): PDF non arrivato (artefatto: connettore ≤ 10 MB) → testo salvato su Drive
        try{doc=await TestoPdf.apri(await PdfCache.prendi(f.id,undefined,f.versione));}catch(e){await caricaFontiDrive();doc=await FontiStudioDrive.alPosto(f,e);}
        if(!valido()){await TestoPdf.chiudi(doc as never);throw Error('Visualizzatore chiuso.');}documenti.set(key,doc);}
      return documenti.get(key)!;
    }
    /** Testo della pagina n: dal PDF o, se non è arrivato, dal testo salvato (B1). */
    const testoDi=(doc:string[]|Awaited<ReturnType<typeof TestoPdf.apri>>,n:number,f:PdfLibro)=>Array.isArray(doc)?doc[n-1] || '':TestoPdf.pagina(doc,n,'eol',f.id+'@'+f.versione);
    async function leggi(): Promise<void> {
      ++giro; ridisegna?.disconnect();
      const l=attuale(); if(!l || !valido())return;
      const r=risolviLettura(l); if(r.stato!=='confermato'){prepara();return;}
      const firma=FontiStudio.firma(l,r.intervalli), pagine=r.intervalli.flatMap(x=>Array.from({length:x.a-x.da+1},(_,i)=>({file:x.file,pagina:x.da+i})));
      const lettura=l.lettureStudio?.[richiesta.chiave], salvata=lettura?.firma===firma?lettura:undefined;
      let i=Math.max(0,pagine.findIndex(p=>p.file===salvata?.ultima.file && p.pagina===salvata?.ultima.pagina)), zoom=1;
      const lette=new Set(salvata?.lette || []), segnalibri=new Set(salvata?.segnalibri || []), key=(p:{file:string;pagina:number})=>p.file+'#'+p.pagina;
      svuota(v.corpo);
      const num=h('span',{'aria-label':'Pagina PDF corrente'});
      const testo=h('p.fonti-estratto'), note=h('div.fonti-contesto'), documentoUI=h('div.fonti-documento',null,h('p',{'role':'status'},'Apro pagina…')), corpo=h('div.fonti-lettura',null,note,documentoUI);
      const segna=h('button.chip',{'aria-label':'Segnalibro su questa pagina',onclick:()=>{const k=key(pagine[i]);segnalibri.has(k)?segnalibri.delete(k):segnalibri.add(k);void mostra().catch(messaggio);}},'Segnalibro');
      const letta=h('input',{type:'checkbox','aria-label':'Pagina letta'}) as HTMLInputElement;
      letta.onchange=()=>{const k=key(pagine[i]);letta.checked?lette.add(k):lette.delete(k);aggiornaStato();void registra().catch(messaggio);};
      const links=h('div.chips'), storico=h('div'), ultime=h('div.chips',{'aria-label':'Ultime pagine aperte'}), statoPag=h('p.piccolo',{'aria-label':'Stato della pagina'});
      const rif=h('div.piccolo'),origine=h('details.fonti-origine',null,h('summary',null,'Origine della pagina'),rif) as HTMLDetailsElement;
      const aggiornaOrigine=()=>{if(!origine.open)return;void caricaChunk('fonti-indice.js',()=>typeof FontiIndiceUI!=='undefined').then(()=>{
        if(valido() && origine.open)FontiIndiceUI.mostraRiferimento(rif,attuale() || l,pagine[i],async a=>{const c=attuale();if(!c || !valido())throw Error('Libro non più disponibile.');await salva(MappaLibro.conAncore(c,a));aggiornaOrigine();});
      }).catch(messaggio);};
      origine.ontoggle=aggiornaOrigine;
      let cop:Record<string,{citate:number;verificate:number}>={};
      const conta=(n:number,s:string,p:string)=>n+' '+(n===1?s:p);
      const aggiornaStato=()=>{const k=key(pagine[i]),c=cop[k],tot=pagine.map(key);
        statoPag.textContent=(lette.has(k)?'Letta':'Non ancora letta')+' · '+(c?'citata da '+conta(c.citate,'domanda','domande')+', '+(c.verificate?conta(c.verificate,'verificata','verificate'):'nessuna verificata'):'nessuna domanda la cita')+
          '. Selezione: '+tot.filter(x=>lette.has(x)).length+'/'+tot.length+' lette, '+tot.filter(x=>cop[x]).length+' citate, '+tot.filter(x=>cop[x]?.verificate).length+' verificate.';};
      void Banca.scheda(pk,m,micro,scheda,true).then(d=>{cop=FontiStudio.copertura(l,d.domande);if(valido())aggiornaStato();}).catch(()=>{/* banca non locale: restano lette e non lette */});
      async function registra(): Promise<void> {
        const corrente=attuale();if(!corrente)throw Error('Libro non più disponibile: riapri lo studio.');
        const precedente=corrente.lettureStudio?.[richiesta.chiave], archivio={...corrente.lettureStudioArchivio};
        if(precedente && precedente.firma!==firma)archivio[sha256Hex(richiesta.chiave+'|'+precedente.firma)]={...precedente,chiave:richiesta.chiave};
        await salva({...corrente,lettureStudioArchivio:archivio,pagineRecenti:FontiStudio.recenti(corrente,{chiave:richiesta.chiave,titolo:scheda.titolo,...pagine[i],quando:Date.now()}),
          lettureStudio:{...corrente.lettureStudio,[richiesta.chiave]:{firma,ultima:pagine[i],lette:[...lette],segnalibri:[...segnalibri],quando:Date.now()}}});
      }
      async function mostra(): Promise<void> {
        stato.textContent='Apro pagina…';documentoUI.setAttribute('aria-busy','true');segna.setAttribute('disabled','');letta.disabled=true;
        const mio=++giro, p=pagine[i], doc=await documento(l!,p.file);
        if(!valido() || mio!==giro)return;
        segna.setAttribute('aria-pressed',String(segnalibri.has(key(p)))); letta.checked=lette.has(key(p));aggiornaStato();
        svuota(links);
        pagine.filter(p=>segnalibri.has(key(p))).forEach(p=>links.appendChild(h('button.chip',{'aria-label':'Vai al segnalibro PDF '+p.pagina,onclick:()=>{i=pagine.findIndex(x=>key(x)===key(p));void mostra().catch(messaggio);}},p.file+' · '+p.pagina)));
        const f=l!.pdf.find(f=>f.nome===p.file)!;
        let canvas:HTMLElement;const estratto=await testoDi(doc,p.pagina,f);
        if(Array.isArray(doc))canvas=FontiStudioDrive.vista(estratto,zoom);
        else{
          const pagina=await doc.getPage(p.pagina), base=pagina.getViewport({scale:1}), scala=Math.max(1,documentoUI.clientWidth-16)/base.width*zoom;
          const vp=pagina.getViewport({scale:scala*Math.min(devicePixelRatio,2)});
          // Ogni navigazione usa una tela nuova: nessun render concorrente sulla stessa superficie.
          const tela=canvas=h('canvas.pdf-tela') as HTMLCanvasElement;
          tela.width=vp.width;tela.height=vp.height;tela.style.width=(zoom*100)+'%';tela.style.maxWidth='none';
          await pagina.render({canvasContext:tela.getContext('2d'),viewport:vp}).promise;
        }
        if(!valido() || mio!==giro)return;
        svuota(documentoUI);documentoUI.appendChild(canvas);documentoUI.removeAttribute('aria-busy');segna.removeAttribute('disabled');letta.disabled=false;
        num.textContent=p.pagina+' · '+p.file+' · '+(i+1)+' di '+pagine.length+' pagine selezionate';
        aggiornaOrigine();
        testo.textContent=estratto || 'Testo non estraibile: usa il PDF visivo; nessuna generazione da testo incompleto.';opz.alPagina?.();
        await registra();
        svuota(storico);svuota(ultime);
        for(const x of (attuale()?.pagineRecenti || []).slice(1)){const j=pagine.findIndex(y=>key(y)===key(x));
          ultime.appendChild(j<0?h('span.piccolo.tenue',null,x.titolo+' · PDF '+x.pagina):h('button.chip',{'aria-label':'Torna alla pagina recente PDF '+x.pagina,onclick:()=>{i=j;void mostra().catch(messaggio);}},'↺ '+x.pagina));}
        const vecchie=Object.values(attuale()?.lettureStudioArchivio || {}).filter(x=>x.chiave===richiesta.chiave);
        if(vecchie.length)storico.appendChild(h('details',null,h('summary',null,'Edizioni precedenti ('+vecchie.length+')'),
          ...vecchie.map(x=>h('p.piccolo',null,x.ultima.file+' · ultima pagina PDF '+x.ultima.pagina+' · '+x.segnalibri.length+' segnalibri conservati; pagine da riconfermare per la nuova edizione.'))));
      }
      // L4 (16/12, D5): lezione con Wind sulle stesse pagine; tieni premuto = livello, ricomincia o ascolta (R3) (lungo(), tutorial «lezione»)
      // 12 (16/12): con una lezione su queste pagine il tasto dice dove riprende; si riscrive alla chiusura della lezione
      const ns=numeriLibro(l,r.intervalli),entra=h('button.btn.neutro.lz-entra',{onclick:()=>lz()}),scrivi=()=>{
        const y=lezioneSu(l,ns,scheda.id),x=y?.schermate?.length?y:undefined;
        // L-B (21/12): nella PWA il tasto c'è se c'è una lezione di Claude da leggere, con o senza chiave; la PWA non ne crea
        entra.hidden=!!opz.soloFonte || (IN_ARTEFATTO?!IA.unaChiave:!x);entra.textContent=x?'Riprendi la lezione · '+(x.pos+1)+' di '+x.schermate.length:'Lezione con Wind';};
      scrivi();
      const lz=(o:{livello?:LivelloLezione;inizio?:boolean;ascolta?:boolean}={})=>void(async()=>{try{await registra();await caricaChunk('lezione.js',()=>typeof Lezione!=='undefined');if(!valido())return;
        const d=await Banca.scheda(pk,m,micro,scheda,true).catch(()=>null);await Lezione.daStudia(l,ns,scheda,d?.focus,{...o,alChiudi:scrivi});}catch(e){messaggio(e);}})();
      note.append(h('h2',null,scheda.titolo),num,...(opz.citazione?[h('p.piccolo',null,'Pagina citata · '+l.nome+' · '+opz.citazione.pagina)]:[]),h('div.bottoni',null,
        h('button.chip',{'aria-label':'Pagina precedente',onclick:()=>{i=Math.max(0,i-1);void mostra().catch(messaggio);}},'←'),
        h('button.chip',{'aria-label':'Pagina successiva',onclick:()=>{i=Math.min(pagine.length-1,i+1);void mostra().catch(messaggio);}},'→'),segna),
        h('div.chips',null,h('button.chip',{'aria-label':'Riduci zoom PDF',onclick:()=>{zoom=Math.max(0.5,zoom-0.25);void mostra().catch(messaggio);}},'−'),
          h('button.chip',{'aria-label':'Aumenta zoom PDF',onclick:()=>{zoom=Math.min(3,zoom+0.25);void mostra().catch(messaggio);}},'+')),
        h('label.piccolo',null,letta,' Pagina letta'),statoPag,links,h('details',null,h('summary',null,'Ultime pagine'),ultime),origine,...(!opz.citazione?[strumentiIndice()]:[]),h('details',null,h('summary',null,'Testo estratto'),testo),
        h('button.btn',{hidden:!!opz.soloFonte,onclick:async()=>{try{await registra();await caricaStudioVerifica();if(!valido())return;
          v.chiudi();await StudioVerificaUI.apri(pk,m,micro,scheda,l.id,richiesta.chiave);}catch(e){messaggio(e);}}},'Verifica quello che hai studiato'),
        lungo(entra,()=>[{t:'Livello semplice',ic:'documento',f:()=>lz({livello:'breve'})},
          {t:'Livello dettagliato',ic:'libri',f:()=>lz({livello:'dettagliata'})},{t:'Ricomincia dal primo concetto',ic:'ripeti',f:()=>lz({inizio:true})},{t:'Ascolta la lezione',ic:'altoparlante',f:()=>lz({ascolta:true})}],'Lezione con Wind'),
        h('button.btn-testo',{onclick:()=>apriAppunto(undefined,{titolo:scheda.titolo+' · PDF '+pagine[i].pagina,testo:'Fonte: '+l.nome+' · '+pagine[i].file+' · PDF '+pagine[i].pagina+'\n',sub:m+micro.split('.').slice(0,2).join('.'),subMano:1})},'Appunto da questa pagina'),
        h('button.btn-testo',{hidden:!!opz.citazione,onclick:()=>{prepara(true);}},'Rivedi le pagine'),storico,stato,retry);
      if(opz.soloFonte){
        const comandi=note.querySelector('.bottoni'),altri=h('details.fonti-comandi',null,h('summary',null,'Strumenti e pagine del libro'));
        for(const el of Array.from(note.children))if(el!==num && el!==comandi && el!==stato && el!==retry)altri.appendChild(el);
        note.insertBefore(altri,stato);
      }
      v.corpo.appendChild(corpo);
      let larghezza=documentoUI.clientWidth;
      ridisegna=new ResizeObserver(voci=>{const w=voci[0]?.contentRect.width || 0;if(valido() && Math.abs(w-larghezza)>1){larghezza=w;void mostra().catch(messaggio);}});
      ridisegna.observe(documentoUI); await mostra();
    }
    prepara();
    return libera;
  }
  return {apri,daVoce};
})();
