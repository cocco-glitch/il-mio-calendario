// Revisione contestuale delle domande: la banca resta Banca/modq, le fonti restano LibroRec/PdfCache.
/** A108: apre la pagina citata da una domanda (un solo libro corrispondente, stessa versione) senza che il motore usi la creazione.
 *  15/12 (voce 113, peso di app.js): spostata qui da 07-sezionispiegazione.ts, l'unico chiamante è la vista Padronanza (motore-studio.js, pieno), che carica prima questo chunk. */
async function apriPaginaCitata(pk: Parameters<typeof FontiStudioUI.apri>[0], m: Parameters<typeof FontiStudioUI.apri>[1], micro: Parameters<typeof FontiStudioUI.apri>[2], sc: Parameters<typeof FontiStudioUI.apri>[3], r: SourceRefN): Promise<void> {
  await caricaFontiStudio();
  const l = Stato.tutti<LibroRec>('libro').filter(l => !l.deleted && (l.id === r.libro || l.nome.trim().toLowerCase() === r.libro?.trim().toLowerCase()));
  if (l.length !== 1) throw Error('Identifica un solo libro corrispondente alla citazione.');
  FontiStudio.paginaCitata(l[0], r); FontiStudioUI.apri(pk, m, micro, sc, { libro: l[0].id, citazione: r });
}
const StudioVerificaUI=(()=>{
  async function apri(pk:PkStep,m:string,micro:string,s:SchedaS,libroId:string,chiave:string):Promise<void>{
    const account=localStorage.getItem('imc-email'),v=visore('Verifica lettura · '+s.titolo),stato=h('p',{role:'status','aria-live':'polite'},'Controllo fonte e banca…');
    v.corpo.appendChild(stato);
    const vivo=()=>v.corpo.isConnected && account===localStorage.getItem('imc-email');
    try{
      await caricaMotoreStudio(); await conMappe();
      const letto=Stato.prendi<LibroRec>(libroId);if(!letto)throw Error('Libro non più disponibile.');const l:LibroRec=letto;
      const r=FontiStudio.risolvi(l,{chiave,titolo:s.titolo});if(r.stato!=='confermato')throw Error(r.motivi.join(' '));
      const firma=FontiStudio.firma(l,r.intervalli),pagine:PaginaVerificaStudio[]=[];
      for(const file of [...new Set(r.intervalli.map(x=>x.file))]){
        const f=l.pdf.find(f=>f.nome===file);if(!f?.id || !f.versione)throw Error('Identifica la versione del PDF.');
        const leggi=async(testoDi:(n:number)=>Promise<string>)=>{
          for(const it of r.intervalli.filter(x=>x.file===file))for(let pagina=it.da;pagina<=it.a;pagina++){
            const testo=await testoDi(pagina);if(!vivo())return;
            pagine.push({file,pagina,testo,incompleta:testo.replace(/\s/g,'').length<20 || /\uFFFD/.test(testo)});
          }
        };
        // allineamento 1 di B1 (15/12): PDF non arrivato (artefatto: connettore ≤ 10 MB) → testo salvato su Drive, come nel lettore delle pagine
        let dati:Uint8Array|PdfAPezzi|undefined,salvato:string[]|undefined;
        try{dati=await PdfCache.prendi(f.id,undefined,f.versione);}catch(e){await caricaFontiDrive();salvato=await FontiStudioDrive.alPosto(f,e);}
        if(salvato){const t=salvato;await leggi(async n=>t[n-1] || '');}
        else await TestoPdf.con(dati!,doc=>leggi(n=>TestoPdf.pagina(doc,n,'eol',f.id+'@'+f.versione)));
        if(!vivo())return;
      }
      const dati=await Banca.scheda(pk,m,micro,s);if(!vivo())return;
      const etichette=Concetti.etichette(dati.focus || ''),assegnati=Concetti.assegna(s.id,s.titolo,dati.domande,etichette,Locale);
      let domande:DomB[]=dati.domande.map(q=>({...q,concetto:q.concetto || assegnati.get(q.id)?.etichetta || s.titolo}));
      const concetti=[...new Set([...etichette,...domande.map(q=>q.concetto || s.titolo)])];if(!concetti.length)concetti.push(s.titolo);
      const minuti=h('input',{type:'number',min:1,max:180,value:15,'aria-label':'Minuti per la verifica'}) as HTMLInputElement;
      const per=h('input',{type:'number',min:1,max:10,value:3,'aria-label':'Domande per concetto'}) as HTMLInputElement;
      const quadro=h('div'),elenco=h('div'),azioni=h('div.bottoni');
      const chiaveLocale=sha256Hex(chiave+'|'+Privacy.idDispositivo());
      let lavori:string[]=l.verificheStudio?.[chiaveLocale]?.firmaFonte===firma?[...l.verificheStudio[chiaveLocale].lavori]:[],generando=false;
      const idGenerata=(l:LavoroQuiz,id:string)=>'sgr-'+l.id+'-'+id;
      svuota(v.corpo);const contenuto=h('div.fonti-prepara.studio-verifica');v.corpo.appendChild(contenuto);
      contenuto.append(h('h2',null,s.titolo),h('p.piccolo',null,
        'Formato, riscontro nella fonte e revisione scientifica sono controlli distinti. Le domande non verificate possono servire per una diagnostica, senza avanzare la padronanza.'),
        h('div.modulo',null,h('label',null,'Minuti disponibili',minuti),h('label',null,'Domande per concetto',per)),quadro,azioni,elenco,stato);
      function fonteAttuale():LibroRec{
        if(!vivo())throw Error('Vista chiusa o account cambiato.');
        const adesso=Stato.prendi<LibroRec>(libroId);
        if(!adesso)throw Error('La fonte non è più disponibile.');
        const risolta=FontiStudio.risolvi(adesso,{chiave,titolo:s.titolo});
        if(risolta.stato!=='confermato' || FontiStudio.firma(adesso,risolta.intervalli)!==firma)throw Error('La fonte è cambiata: riapri e riconferma le pagine.');return adesso;
      }
      const durata=QualitaFonteStudio.durata(Stato.tutti<SessioneQuizRec>('quizsessione').filter(x=>!x.info?.diagnostica)
        .sort((a,b)=>a.updatedAt-b.updatedAt).flatMap(x=>x.stato.P.filter(p=>p.ok!==null && !p.consultataFonte).map(p=>p.ms || 0)));
      // U-190: minuti 1–180 e domande per concetto 1–10 anche se scritti a mano (prima 0 o −3 passavano); uscendo dal campo mostra il valore usato
      const tra=(el:HTMLInputElement,a:number,b:number,d:number)=>{const n=Math.round(Number(el.value));return el.value.trim() && Number.isFinite(n)?Math.min(b,Math.max(a,n)):d;};
      const piano=()=>QualitaFonteStudio.pianifica(domande,fonteAttuale(),pagine,concetti,
        {minuti:tra(minuti,1,180,15),secondiDomanda:durata.secondi,perConcetto:tra(per,1,10,3)});
      async function leggiGenerati():Promise<void>{
        const tutti=(await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(x=>x.specifica.schedaStudio===s.id && x.specifica.firmaFonteStudio===firma);
        lavori=[...new Set([...lavori,...tutti.map(x=>x.id)])];
        domande=domande.filter(q=>!q.id.startsWith('sgr-') || !!q.verificaStudio);
        for(const lavoro of tutti)for(const raw of [...lavoro.risultati || [],...(lavoro.revisioni || []).map(x=>x.domanda)]){
          const id=idGenerata(lavoro,String(raw.id));if(domande.some(q=>q.id===id))continue;
          const q=ImportaQuiz.domanda(raw as QuizDrive,s.id,String(lavoro.specifica.step));if(!q)continue;
          const n=CodaQuizQualita.pagineCitate(raw)[0],p=lavoro.input?.pagine.find(p=>p.n===n),f=l.pdf.find(f=>f.nome===p?.fileNome);
          domande.push({...q,id,sk:s.id,concetto:String(lavoro.specifica.concettoStudio),
            ...(p && f?{sourceRef:{libro:l.nome,file:f.nome,versione:f.versione,pagina:String(p.paginaFile),numerazione:'pdf' as const}}:{})});
        }
      }
      async function collegaLavori():Promise<void>{
        const corrente=fonteAttuale();await Stato.atomico(()=>{fonteAttuale();Stato.salva({...corrente,verificheStudio:{...corrente.verificheStudio,
          [chiaveLocale]:{firmaFonte:firma,lavori:[...lavori],quando:Date.now()}}},true);});
      }
      async function genera(riprendi=false):Promise<void>{
        if(generando)return;generando=true;disegna();
        try{
          fonteAttuale();if(pagine.some(p=>p.incompleta))throw Error('Fonte incompleta: trascrivi e controlla le parti mancanti prima di generare.');
          stato.textContent='Controllo la coda locale…';await caricaStrumentiQuiz();fonteAttuale();
          const acc=CodaQuiz.accountAttuale();await CodaQuiz.recuperaInterrotti(acc);await leggiGenerati();
          if(riprendi && !lavori.length){stato.textContent='Nessuna generazione da riprendere.';return;}
          if(!riprendi){
            const p=piano(),input:InputLavoroQuiz={pagine:pagine.map((p,i)=>({n:i+1,testo:p.testo,fileNome:p.file,fileId:l.pdf.find(f=>f.nome===p.file)?.id,paginaFile:p.pagina})),
              pagineVuote:0,fonti:r.intervalli.map(it=>{const f=l.pdf.find(f=>f.nome===it.file)!;return{id:f.id!,nome:f.nome,versione:f.versione!,pagine:it.a-it.da+1,pagineVuote:0,primaPagina:it.da,ultimaPagina:it.a};})};
            for(const mancante of p.deficit){
              const pendenti=domande.filter(q=>q.id.startsWith('sgr-') && q.concetto===mancante.concetto && !q.verificaStudio && QualitaFonteStudio.valuta(q,fonteAttuale(),pagine).formale==='valida').length;
              const n=Math.max(0,mancante.n-pendenti);if(!n)continue;
              const spec={studioVerifica:true,schedaStudio:s.id,firmaFonteStudio:firma,concettoStudio:mancante.concetto,
                materia:pk.materie.find(x=>x.m===m)?.nome || m,codiceMateria:m,argomento:mancante.concetto,step:m+'-'+micro.split('.').slice(0,2).join('.'),
                microstep:micro,quantita:n,maxPerBatch:Math.min(n,LOTTO_DOMANDE),domandeEsistenti:domande.map(q=>q.q)};
              const lavoro=await CodaQuiz.aggiungi(acc,{tipo:'libro_pdf',id:l.id,versione:sha256Hex(firma)},spec,Date.now(),input);
              lavori=[...new Set([...lavori,lavoro.id])];
            }
          }
          await collegaLavori();
          while(vivo()){
            fonteAttuale();stato.textContent='Generazione del solo deficit · checkpoint dopo ogni blocco…';
            const passo=await CodaQuizRunner.avanza(acc,CodaQuiz.proprietarioTab(),{soloLavori:lavori});if(!vivo())return;
            await leggiGenerati();disegna();
            if(passo.esito==='checkpoint' || passo.esito==='completato')continue;
            stato.textContent=passo.esito==='rimandato'?'Coda conservata: '+(passo.errore || 'provider non disponibile'):
              passo.esito==='occupato'?'Un’altra finestra sta usando la coda. Riprova qui.':'Candidati conservati. Rivedi fonte e correttezza prima della verifica.';
            break;
          }
        }catch(e){if(vivo())stato.textContent=e instanceof Error?e.message:String(e);}finally{generando=false;if(vivo()){const messaggio=stato.textContent;disegna();stato.textContent=messaggio;}}
      }
      async function quiz(lista:DomB[],diagnostica:boolean):Promise<void>{
        try{
          fonteAttuale();if(!lista.length)throw Error('Non ci sono domande disponibili.');
          if(!diagnostica && lista.some(q=>!QualitaFonteStudio.valuta(q,fonteAttuale(),pagine).pronta))throw Error('Una domanda richiede ancora una revisione.');
          v.chiudi();await QuizApp.apri(pk,m,micro,s,()=>lista,{occh:diagnostica?'Diagnostica · fonte da verificare':'Verifica lettura · fonte verificata',
            titolo:s.titolo,diagnostica,verifica:!diagnostica,focus:concetti.join('; '),immagini:dati.immagini,fontiStudio:{[s.id]:{libro:libroId,chiave}}});
        }catch(e){stato.textContent=String(e instanceof Error?e.message:e);}
      }
      function rivedi(q:DomB):void{
        const fonte=h('select',{'aria-label':'Pagina di supporto'},...pagine.map((p,i)=>h('option',{value:String(i)},p.file+' · PDF '+p.pagina))) as HTMLSelectElement;
        const estratto=h('textarea',{rows:5,'aria-label':'Estratto di supporto'}) as HTMLTextAreaElement;
        const originale=h('p.fonti-estratto'),scientifica=h('input',{type:'checkbox','aria-label':'Confermo la revisione scientifica'}) as HTMLInputElement;
        const richiede=h('input',{type:'checkbox','aria-label':'Richiede verifica del calcolo'}) as HTMLInputElement;
        const espressione=h('input',{type:'text','aria-label':'Espressione da verificare'}) as HTMLInputElement;
        const atteso=h('input',{type:'number',step:'any','aria-label':'Risultato numerico atteso'}) as HTMLInputElement;
        const unita=h('input',{type:'text','aria-label':'Unità del risultato'}) as HTMLInputElement;
        const unitaOk=h('input',{type:'checkbox','aria-label':'Ho controllato le unità'}) as HTMLInputElement;
        const errore=h('p',{role:'status'}),calcoli=h('fieldset',{hidden:true},h('legend',null,'Calcolo locale e unità'),
          h('label',null,'Espressione',espressione),h('label',null,'Risultato',atteso),h('label',null,'Unità (vuoto se adimensionale)',unita),h('label',null,unitaOk,' Ho controllato unità, segni e ordine di grandezza'));
        const aggiorna=()=>{const p=pagine[Number(fonte.value)];originale.textContent=p.testo;estratto.value=p.testo.slice(0,1200);scientifica.checked=false;};
        fonte.onchange=aggiorna;richiede.onchange=()=>{calcoli.hidden=!richiede.checked;};aggiorna();
        const risposta=q.t==='mcq'?q.o?.[0] || '':q.show || q.a?.[0] || '';
        let occupato=false;
        const salva=h('button.btn',{type:'button',onclick:async()=>{
          if(occupato)return;occupato=true;salva.setAttribute('disabled','');
          try{
            const libro=fonteAttuale(),p=pagine[Number(fonte.value)],f=libro.pdf.find(f=>f.nome===p.file)!;
            let sourceRef:SourceRefN={libro:libro.nome,file:p.file,versione:f.versione,pagina:String(p.pagina),numerazione:'pdf'};
            try{if(q.sourceRef){const cit=FontiStudio.paginaCitata(libro,q.sourceRef);if(cit.file===p.file && cit.pagina===p.pagina)sourceRef={...q.sourceRef};}}catch(_){/* fonte storica non identificata: usa la pagina controllata */}
            const nuova:DomB={...q,sourceRef};
            const op:RevisioneVerificaStudio={estratto:estratto.value,scientifica:scientifica.checked,richiedeCalcolo:richiede.checked};
            if(richiede.checked)op.calcolo={espressione:espressione.value,atteso:atteso.value.trim()?Number(atteso.value):NaN,unita:unita.value,unitaConfermate:unitaOk.checked};
            nuova.verificaStudio=QualitaFonteStudio.attesta(nuova,libro,p,op,Date.now());
            await Stato.atomico(()=>{
              fonteAttuale();const id='mq-'+q.id,prima=Stato.prendi<ModQ>(id);
              Stato.salva({...prima,id,type:'modq',updatedAt:0,qid:q.id,sk:q.sk,originale:prima?.originale || {...q},
                ...(q.id.startsWith('sgr-')?{nuova:true}:{}),campi:q.id.startsWith('sgr-')?{...nuova}:
                  {...prima?.campi,concetto:nuova.concetto,sourceRef:nuova.sourceRef,verificaStudio:nuova.verificaStudio}},true);
            });
            if(!vivo())return;domande=domande.map(x=>x.id===nuova.id?nuova:x);fog.chiudi();disegna();stato.textContent='Verifica manuale salvata nella stessa banca.';
          }catch(e){errore.textContent=e instanceof Error?e.message:String(e);}finally{occupato=false;salva.removeAttribute('disabled');}
        }},'Conferma verifica della domanda');
        const fog=foglio({titolo:'Rivedi domanda e fonte',corpo:h('div.modulo',null,h('p',null,q.q),h('p',null,'Risposta attesa: '+risposta),
          h('p',null,Array.isArray(q.e)?q.e.join('\n'):q.e),q.o?h('ul',null,...q.o.map(x=>h('li',null,x))):null,
          h('label',null,'Pagina della fonte',fonte),h('details',{open:true},h('summary',null,'Testo reale della pagina'),originale),
          h('label',null,'Passaggio che sostiene risposta e spiegazione',estratto),h('label',null,scientifica,' Ho confrontato risposta, spiegazione e distrattori con la fonte.'),
          h('label',null,richiede,' Questa domanda richiede un calcolo'),calcoli,salva,errore)});
      }
      function disegna():void{
        try{
          const p=piano();svuota(quadro);svuota(elenco);svuota(azioni);
          quadro.append(h('p',null,p.riusate.length+' domande riusabili · '+p.daRivedere.length+' da rivedere · '+p.deficit.reduce((s,x)=>s+x.n,0)+' mancanti'),
            ...p.deficit.map(x=>h('p.piccolo',null,x.concetto+': mancano '+x.n)),...p.escluse.map(x=>h('p.piccolo',null,x.concetto+': '+x.n+' rimandate, '+x.motivo)),
            h('p.piccolo',null,(durata.campione?'Stima da '+durata.campione+' risposte recenti: ':'Stima prudente: ')+p.minuti+
              ' minuti. Le durate non vengono compresse per far entrare più domande.'));
          if(p.conflitti.length)quadro.appendChild(h('p',null,'Risposte incompatibili per la stessa domanda: '+p.conflitti.length+' conflitti esclusi dalla verifica.'));
          const inizia=h('button.btn',{disabled:!p.riusate.length,onclick:()=>{void quiz(p.riusate,false);}},'Inizia la verifica con domande controllate') as HTMLButtonElement;
          inizia.disabled=generando || !p.riusate.length;
          azioni.appendChild(inizia);
          if(p.deficit.length)azioni.appendChild(h('button.btn'+(p.riusate.length?'.neutro':''),{disabled:generando || pagine.some(p=>p.incompleta),onclick:()=>{void genera();}},'Genera solo il deficit'));
          if(lavori.length)azioni.appendChild(h('button.btn.neutro',{disabled:generando,onclick:()=>{void genera(true);}},'Riprendi generazione locale'));   // U-190: solo se c'è un lavoro
          const diagnostiche=domande.filter(q=>QualitaFonteStudio.valuta(q,fonteAttuale(),pagine).formale==='valida');
          if(diagnostiche.length)azioni.appendChild(h('button.btn.neutro',{onclick:()=>{void quiz(diagnostiche,true);}},'Diagnostica senza avanzare la padronanza'));
          if(pagine.some(p=>p.incompleta))quadro.appendChild(h('p',null,'Fonte incompleta: controlla il PDF e trascrivi le parti mancanti prima di generare domande.'));
          for(const [i,q] of domande.entries()){
            const esito=QualitaFonteStudio.valuta(q,fonteAttuale(),pagine);
            elenco.appendChild(h('details',null,h('summary',null,(i+1)+'. '+q.q+' · '+esito.stato.replace(/_/g,' ')),
              h('p.piccolo',null,'Formato: '+esito.formale+' · Fonte: '+esito.fonte+' · Scienza: '+esito.scientifica+' · Calcolo: '+esito.calcolo),
              ...esito.motivi.map(t=>h('p.piccolo',null,t)),h('button.chip',{onclick:()=>rivedi(q)},'Rivedi domanda '+(i+1))));
          }
          stato.textContent='Valutazione locale pronta. La generazione AI parte solo dal comando esplicito.';
        }catch(e){stato.textContent=e instanceof Error?e.message:String(e);}
      }
      minuti.oninput=disegna;per.oninput=disegna;
      const giusto=(el:HTMLInputElement,a:number,b:number,d:number)=>()=>{const v=String(tra(el,a,b,d));if(v!==el.value){el.value=v;disegna();}};   // ridisegna solo se corregge: un ridisegno chiuderebbe i dettagli aperti
      minuti.onchange=giusto(minuti,1,180,15);per.onchange=giusto(per,1,10,3);
      if(lavori.length){await caricaStrumentiQuiz();await CodaQuiz.recuperaInterrotti(CodaQuiz.accountAttuale());await leggiGenerati();}
      disegna();
    }catch(e){if(vivo())stato.textContent=e instanceof Error?e.message:String(e);}
  }
  return {apri};
})();
