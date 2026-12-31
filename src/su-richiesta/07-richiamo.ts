// =====================================================================
// 07-richiamo.ts — F4 della fusione (14/12, intervento 12): il foglio «Richiamo finale» della sessione (chunk richiamo.js, uscito da
// sessione-studio.js). Dall'altro artefatto: la domanda d'esame scritta con la sua risposta diventa una flashcard del sotto-step
// (riga «domanda :: risposta» nell'appunto del richiamo, U-199); il resto del richiamo resta un appunto. Generazione (effetto [A]).
// =====================================================================
const RichiamoFinale = (() => {
  function apri(v:VoceSessione):void {
    const iniziale=StudiaOra.leggi();if(!iniziale)return;
    const chiave=SessioneStudio.chiave(v),account=localStorage.getItem('imc-email');
    const campo=h('textarea',{rows:8,value:v.richiamo || '',style:{width:'100%'},'aria-label':'Testo del richiamo finale'}) as HTMLTextAreaElement;
    // F4: domanda e risposta diventano la riga «domanda :: risposta» dell'appunto, che Appunti trasforma in flashcard (sincronizzaCarte)
    const domanda=h('input',{type:'text','aria-label':'La tua domanda d’esame',placeholder:'La domanda d’esame che ti faresti'}) as HTMLInputElement;
    const risposta=h('input',{type:'text','aria-label':'Risposta alla tua domanda',placeholder:'La risposta, in poche parole'}) as HTMLInputElement;
    const pulito=(x:HTMLInputElement)=>x.value.replace(/::/g,':').replace(/\s+/g,' ').trim();
    const carta=()=>{const q=pulito(domanda),r=pulito(risposta);return q&&r?'\n\n## La mia domanda d’esame\n- '+q+' :: '+r:'';};
    const stato=h('p.piccolo',{role:'status'}),retry=h('button.btn.neutro',{hidden:true,onclick:async()=>{
      try{if(account!==localStorage.getItem('imc-email'))throw Error('Account cambiato.');await StudiaOra.riprova();ultimo=Promise.resolve();retry.hidden=true;stato.textContent='Salvato';if(attuale()?.fatto)f.chiudi();}catch(e){errore(e);}
    }},'Riprova salvataggio');
    let ultimo:Promise<void>=Promise.resolve(),numero=0,occupato=false;
    const attuale=()=>{const s=StudiaOra.leggi();return s?.id===iniziale.id?s.voci.find(v=>SessioneStudio.chiave(v)===chiave):undefined;};
    const errore=(e:unknown)=>{console.warn('Richiamo non salvato',e);stato.textContent='Non salvato · riprova';retry.hidden=false;};
    campo.oninput=()=>{
      if(account!==localStorage.getItem('imc-email')){stato.textContent='Account cambiato: riapri il richiamo.';return;}
      const n=++numero;stato.textContent='Salvataggio…';ultimo=StudiaOra.annotaRichiamo(iniziale.id,chiave,campo.value);
      ultimo.then(()=>{if(n===numero){stato.textContent='Salvato';retry.hidden=true;}},e=>{if(n===numero)errore(e);});
    };
    const f=foglio({titolo:'Richiamo finale',corpo:h('div.modulo',null,h('p',null,v.sotto),
      h('p.piccolo',null,'Scrivi senza guardare le fonti. Alla fine lo ritrovi negli Appunti; non aumenta da solo la padronanza.'),campo,
      h('p.piccolo',null,'La domanda d’esame che ti faresti, con la risposta: se le scrivi, diventano una flashcard del sotto-step di oggi.'),domanda,risposta,stato,retry,
      h('button.btn',{onclick:async()=>{
        if(occupato)return;occupato=true;
        try{if(account!==localStorage.getItem('imc-email'))throw Error('Account cambiato.');if(StudiaOra.daRitentare()){await StudiaOra.riprova();ultimo=Promise.resolve();}await ultimo;const s=StudiaOra.leggi();if(!s || s.id!==iniziale.id)throw Error('Sessione cambiata.');
          const i=s.voci.findIndex(v=>SessioneStudio.chiave(v)===chiave);if(i<0)throw Error('Attività cambiata.');
          if(!s.voci[i].fatto)await StudiaOra.segnaFatto(i);const extra=carta(),ap=daRichiamo(iniziale.id,campo.value+extra,s.voci.find(x=>x.k)?.k);f.chiudi();if(ap)avviso(extra?'Richiamo salvato negli Appunti, con la tua domanda come flashcard.':'Richiamo salvato negli Appunti.',6000,()=>apriAppunto(ap));
        }catch(e){errore(e);}finally{occupato=false;}
      }},'Concludi richiamo'))});
  }
  /** 18/12 (scheda 2026-12-18-lezioni-richiamo-attivo, strada A): lo stesso richiamo, a fine lezione L1 del piano. «Confronta»: concetti chiave
   *  dell'unità trovati nel testo, a 0 token, con la stessa funzione delle risposte aperte del quiz (Rubrica). */
  function lezione(p:PkPianoAI,v:VocePianoAI):void{
    const u=(p.unita||[]).concat(p.unitaFuori||[]).find(x=>x.uid===v.uid),tit=u?.titolo||v.t,id='lez:'+v.k,pg=v.sorgenteRef?.pagine||[];
    const campo=h('textarea',{rows:7,'aria-label':'Testo del richiamo'}) as HTMLTextAreaElement,esito=h('ul.rich-esito');
    const f=foglio({titolo:'Richiamo · '+RICHIAMO_LEZIONE.min+' min',corpo:h('div.modulo',null,h('p',null,tit),
      h('p.piccolo',null,'Libro chiuso: scrivi 3–5 concetti e una domanda d’esame (domanda :: risposta diventa una flashcard).'),campo,
      h('button.btn.neutro',{onclick:()=>void caricaChunk('studio-verifica.js',()=>typeof Rubrica!=='undefined').then(()=>caricaProblemi().catch(()=>0)).then(()=>{if(typeof Rubrica==='undefined')return;
        const cc=u?.concettiChiave||[],r=Rubrica.valuta(campo.value,cc);
        esito.replaceChildren(...cc.map(x=>{const d=r.dubbi.find(y=>y[0]===x);return h('li',null,(r.coperti.includes(x)?'✓ ':d?'? ':'○ ')+x+(d?'. '+d[1]:''));}),h('li.piccolo',null,'○ = da rileggere'+(pg.length?', '+pagTesto(pg[0],pg[pg.length-1]):'')+'. Controllo a parole, non a senso.'));},(e:Error)=>avviso('Non disponibile: '+e.message+'.'))},'Confronta'),esito,
      h('button.btn',{onclick:()=>{const [t,piu]=insieme(id,campo.value),ap=daRichiamo(id,t,v.k,'Richiamo · '+tit);f.chiudi();if(ap)avviso(piu?'Richiamo aggiunto a quello di prima, negli Appunti.':'Richiamo salvato negli Appunti.',6000,()=>apriAppunto(ap));}},'Salva negli Appunti'))});
  }
  /**
   * U-199: il «Richiamo finale» scritto in una sessione diventa un appunto da rileggere: uno per sessione (riscriverlo lo
   * aggiorna), collegato al primo passo della sessione. Testo vuoto: niente appunto.
   */
  /** N89.b (31/12): il foglio della lezione si apre vuoto, e il richiamo rifatto (o arrivato da un altro dispositivo mentre si scriveva) cancellava quello di prima. Restano tutti e due, senza ripetere un testo che c'è già. Il secondo valore: aggiunto davvero, e l'avviso lo dice (testo approvato dall'utente). */
  function insieme(sessione: string, testo: string): [string, boolean] {
    const era = Stato.prendi<Appunto>(idDi(sessione))?.testo.trim() || '', t = testo.trim();
    return !t || t.includes(era) ? [t, false] : era.includes(t) ? [era, false] : [era + '\n\n' + t, true];
  }
  const idDi = (sessione: string) => 'ap-rich-' + Carte.hash(sessione);
  function daRichiamo(sessione: string, testo: string, sub?: string, titolo?: string): Appunto | null {
    if (!testo.trim()) return null;
    const id = idDi(sessione), prima = Stato.prendi<Appunto>(id);
    const a = prima && !prima.deleted ? { ...prima, testo } : Appunti.nuovo({ id, titolo: titolo || 'Richiamo finale · ' + fmt(new Date(), { day: 'numeric', month: 'short' }), testo, sub, subMano: sub ? 1 : undefined });
    Appunti.salva(a); return a;
  }
  return { apri, lezione, daRichiamo };
})();
