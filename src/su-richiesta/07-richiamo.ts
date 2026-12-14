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
          if(!s.voci[i].fatto)await StudiaOra.segnaFatto(i);const extra=carta(),ap=Appunti.daRichiamo(iniziale.id,campo.value+extra,s.voci.find(x=>x.k)?.k);f.chiudi();if(ap)avviso(extra?'Richiamo salvato negli Appunti, con la tua domanda come flashcard.':'Richiamo salvato negli Appunti.',6000,()=>apriAppunto(ap));
        }catch(e){errore(e);}finally{occupato=false;}
      }},'Concludi richiamo'))});
  }
  return { apri };
})();
