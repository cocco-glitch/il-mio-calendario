// Transizioni pure della sessione: nessuna spunta, pausa o esclusione produce padronanza.
const SessioneStudio = (() => {
  const copia = (s: SessioneRec): SessioneRec => JSON.parse(JSON.stringify(s));
  const chiave = (v: VoceSessione) => v.scelta || v.tipo+':'+(v.id || v.k || v.titolo);
  function ferma(s: SessioneRec, ora: number, solo?: number): void {
    s.voci.forEach((v,i)=>{
      if(v.avviata !== undefined && (solo === undefined || solo===i)) {
        v.sec=Math.min((v.sec || 0)+Math.max(0,Math.round((ora-v.avviata)/1000)),(v.minPrevisti || v.min)*180);
        delete v.avviata;
      }
    });
  }
  function inizia(s: SessioneRec, i: number, ora: number): SessioneRec {
    const c=copia(s),v=c.voci[i];if(!v || v.fatto || v.esclusa || c.chiusa)return c;
    if(c.attiva===i && v.avviata!==undefined && c.pausaDal===undefined)return c;
    ferma(c,ora);c.attiva=i;delete c.pausaDal;v.avviata=ora;return c;
  }
  function pausa(s: SessioneRec, ora: number): SessioneRec {
    const c=copia(s);if(c.chiusa || c.pausaDal!==undefined)return c;
    ferma(c,ora);c.pausaDal=ora;return c;
  }
  function riprendi(s: SessioneRec, ora: number): SessioneRec {
    const c=copia(s);if(c.chiusa)return c;
    if(c.attiva!==undefined)return inizia(c,c.attiva,ora);
    delete c.pausaDal;return c;
  }
  function fatto(s: SessioneRec, i: number, ora: number): SessioneRec {
    const c=copia(s),v=c.voci[i];if(!v || v.esclusa || c.chiusa)return c;
    ferma(c,ora,i);v.fatto=!v.fatto;delete v.esitoQuiz;if(c.attiva===i)delete c.attiva;return c;
  }
  function escludi(s: SessioneRec, i: number, motivo: string, ora: number): SessioneRec {
    if(!motivo.trim())throw Error('Indica perché escludi l’attività.');
    const c=copia(s),v=c.voci[i];if(!v || v.fatto || c.chiusa || v.esclusa===motivo.trim())return c;
    ferma(c,ora,i);v.esclusa=motivo.trim();if(c.attiva===i)delete c.attiva;
    c.esclusi=[...c.esclusi || [],{titolo:v.titolo,perche:v.esclusa}];return c;
  }
  function riduci(s: SessioneRec, minuti: number, candidati: CandidatoS[], ora: number, fattori: Partial<Record<MetodoS,number>> = {}): SessioneRec {
    if(s.chiusa)return copia(s);
    if(!Number.isInteger(minuti) || minuti<0 || minuti>s.minuti)throw Error('Scegli un tempo rimanente entro la durata della sessione.');
    const c=pausa(s,ora), tutte=[...c.differite || [],...c.voci], fisse=c.voci.filter(v=>v.fatto || v.esclusa);
    const fatte=new Set(fisse.map(chiave)), precedenti=new Map(tutte.map(v=>[chiave(v),v]));
    const pool=candidati.filter(x=>!fatte.has(x.id) && !fatte.has(chiave(x.voce))).map(x=>{
      const prec=precedenti.get(x.id) || precedenti.get(chiave(x.voce));
      const min=Math.max(1,Math.round(x.min*(fattori[x.metodo] || 1))-Math.floor((prec?.sec || 0)/60));
      return {...x,min};
    });
    const p=MotoreStudio.componi(c.obiettivo as ObiettivoS,minuti,c.pref || {quiz:true,carte:true,appunti:true},pool);
    // U-193: le pause nuove si numerano dopo quelle già fatte, così non prendono la loro chiave e non spariscono
    let np=fisse.filter(v=>v.tipo==='pausa').length;
    for(const v of p.voci)if(v.tipo==='pausa'){do v.scelta='pausa#'+(++np);while(fatte.has(chiave(v)));}
    const nuove=p.voci.filter(v=>!fatte.has(chiave(v))).map(v=>{
      const prec=precedenti.get(chiave(v));
      return {...prec,...v,budgetVoce:v.min,secondiIniziali:prec?.sec || 0,...(prec?.sec ? {sec:prec.sec,minPrevisti:prec.minPrevisti || prec.min} : {})};
    });
    const scelte=new Set([...fisse,...nuove].map(chiave));
    c.differite=[...precedenti.values()].filter(v=>!scelte.has(chiave(v)) && v.tipo!=='pausa' && v.tipo!=='richiamo');
    c.voci=[...fisse,...nuove];c.minutiRimanenti=minuti;
    // U-201: prima le esclusioni tue, poi quelle della ricomposizione; senza doppioni e al massimo 20 (prima centinaia dopo più «Riduci»)
    const esc=[...fisse.filter(v=>v.esclusa).map(v=>({titolo:v.titolo,perche:v.esclusa!})),...p.esclusi];
    c.esclusi=esc.filter((x,k)=>esc.findIndex(y=>y.titolo===x.titolo)===k).slice(0,20);
    delete c.attiva;return c;
  }
  function alternative(s: SessioneRec, i: number, candidati: CandidatoS[], ora?: number): CandidatoS[] {
    const c=ora===undefined?copia(s):pausa(s,ora),v=c.voci[i];
    if(c.chiusa || !v || v.fatto || v.esclusa || v.tipo==='pausa' || v.tipo==='richiamo')return [];
    const resto=budget(v), dentro=new Set(c.voci.map(chiave));
    const pool=candidati.map(x=>{const prec=c.differite?.find(v=>chiave(v)===x.id || chiave(v)===chiave(x.voce)),tot=x.minTotale ?? x.min;
      return {...x,minTotale:tot,min:Math.max(1,tot-Math.floor((prec?.sec || 0)/60)),voce:{...prec,...x.voce,minPrevisti:tot}};});
    return MotoreStudio.ordina(pool.filter(x=>x.min<=resto && !dentro.has(x.id) && !dentro.has(chiave(x.voce)) && MotoreStudio.attivo(x.metodo,c.pref || {quiz:true,carte:true,appunti:true})),c.pref?.precedenza);
  }
  function budget(v:VoceSessione):number{return Math.max(0,(v.budgetVoce ?? v.minPrevisti ?? v.min)-Math.floor(Math.max(0,(v.sec || 0)-(v.secondiIniziali || 0))/60));}
  function sostituisci(s: SessioneRec, i: number, scelta: CandidatoS, ora: number): SessioneRec {
    if(s.chiusa)return copia(s);
    const c=pausa(s,ora),v=c.voci[i];
    const alternativa=alternative(c,i,[scelta])[0];if(!alternativa)throw Error('L’alternativa non entra nel tempo residuo o è già nella sessione.');
    c.differite=[...(c.differite || []).filter(v=>chiave(v)!==alternativa.id && chiave(v)!==chiave(alternativa.voce) && chiave(v)!==chiave(c.voci[i])),v];
    c.voci[i]={...alternativa.voce,scelta:alternativa.id,metodo:alternativa.metodo,livello:alternativa.livello,min:alternativa.min,
      budgetVoce:budget(v),secondiIniziali:alternativa.voce.sec || 0,motivo:'Scelta da te · '+alternativa.motivo};
    c.esclusi=[...c.esclusi || [],{titolo:v.titolo,perche:'sostituita con '+scelta.voce.titolo}];
    if(c.attiva===i)delete c.attiva;return c;
  }
  function chiudi(s: SessioneRec, ora: number): SessioneRec {const c=copia(s);if(!c.chiusa){ferma(c,ora);c.chiusa=ora;delete c.attiva;}return c;}
  function completaQuiz(s:SessioneRec,tentativo:string,completo:boolean,ora:number):SessioneRec {
    const c=copia(s);if(!completo)return c;
    c.voci.forEach((v,i)=>{if(v.quizSessione===tentativo && !v.fatto && !v.esclusa){ferma(c,Math.min(ora,c.chiusa || ora),i);v.fatto=true;v.esitoQuiz=tentativo;if(c.attiva===i)delete c.attiva;}});
    return c;
  }
  function annullaQuiz(s:SessioneRec,tentativo:string):SessioneRec {const c=copia(s);for(const v of c.voci)if(v.esitoQuiz===tentativo){v.fatto=false;delete v.esitoQuiz;}return c;}
  /**
   * U-027 C1: minuti di un blocco del timer divisi tra le voci in proporzione ai secondi di questa sessione (meno quelli già
   * accreditati dai blocchi prima, record «sessione» con lo stesso sessioneOra); voci senza argomento → materia della sessione.
   * Nessun secondo nuovo → null (il Timer mette tutto sulla sua voce, come prima). Il totale resta quello del timer.
   */
  function quote(id:string,minuti:number,ora:number):{m?:string;k?:string;titolo?:string;minuti:number}[]|null{
    const s=Stato.prendi<SessioneRec>(id);if(!s || !Array.isArray(s.voci))return null;
    const gia=new Map<string,number>(),sec=new Map<string,{m?:string;k?:string;titolo:string;s:number}>();
    for(const r of Stato.tutti<Sessione>('sessione'))if(!r.deleted && r.sessioneOra===id)gia.set(r.k || '',(gia.get(r.k || '') || 0)+r.minuti*60);
    for(const v of s.voci){
      if(v.tipo==='pausa' || v.esclusa)continue;
      const c=v.k || '',x=sec.get(c) || {m:v.k?materiaDi(v.k) || undefined:s.ambito?.materia,k:v.k,titolo:v.titolo,s:0};
      x.s+=Math.max(0,(v.sec || 0)+(v.avviata!==undefined?Math.max(0,(ora-v.avviata)/1000):0)-(v.secondiIniziali || 0));sec.set(c,x);
    }
    const parti=[...sec].map(([c,x])=>({...x,d:Math.max(0,x.s-(gia.get(c) || 0))})).filter(x=>x.d>0),tot=parti.reduce((n,x)=>n+x.d,0);
    if(!tot)return null;
    const n=Math.round(minuti),q=parti.map(x=>({m:x.m,k:x.k,titolo:x.titolo,e:n*x.d/tot,minuti:Math.floor(n*x.d/tot)}));
    let resto=n-q.reduce((a,x)=>a+x.minuti,0);   // resto ai decimali più grandi
    for(const x of q.slice().sort((a,b)=>(b.e-b.minuti)-(a.e-a.minuti))){if(resto<=0)break;x.minuti++;resto--;}
    return q.filter(x=>x.minuti>0).map(({e,...x})=>x);
  }
  return {chiave,inizia,pausa,riprendi,fatto,escludi,riduci,alternative,sostituisci,chiudi,completaQuiz,annullaQuiz,quote};
})();
