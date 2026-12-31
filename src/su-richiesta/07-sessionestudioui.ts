// Controlli della sessione caricati soltanto quando si apre la sessione stessa.
const SessioneStudioUI = (() => {
  /** 28/12: le voci di studio ancora da fare nei piani attivi: `n` fino a oggi, `x` la prima (oggi per ora, poi l'arretrato più vecchio; se non manca niente, la prossima).
   *  Di un argomento viene prima il livello più basso, anche se spostato più avanti. Serve dove il motore non propone niente: le lezioni dei piani AI non passano da lì.
   *  Con `da` (layout nuovo) non sceglie la voce, parte da quella, e un livello più basso rimandato a dopo oggi non la scavalca: chi l'ha spostato l'ha deciso. `x` manca se è un ripasso o una prova. */
  function daPiano(da?: VoceGiorno): { n: number; x?: VoceGiorno } {
    const g = ymd(oggi()), l = Studio.pianiAttivi().filter(p => p.modo !== 'raffinamento' && !Studio.esamePassato(p)).flatMap(p => p.giorni.flatMap(y => y.voci.filter(v => !v.speciale && !v.isRipassoFSRS && !Studio.stepFatto(v.k, p))
      .map(v => { const d = Studio.dataVoce(v, y, p.id); return { v: v as VocePianoAI, g: y, p, spostata: d !== y.data, d, o: (d === g ? 0 : d < g ? 1 : 2) + d + (Studio.oraVoce(v, p.id) || '') }; })))
      .sort((a, b) => a.o < b.o ? -1 : +(a.o > b.o)), x = da ? l.find(y => y.p.id === da.p.id && y.v.k === da.v.k) : l[0], liv = (y: typeof l[0]) => y.v.livelloCognitivo || 0;
    return { n: l.filter(y => y.d <= g).length, x: x?.v.uid ? l.filter(y => y.p === x.p && y.v.uid === x.v.uid && (!da || y.d <= g)).sort((a, b) => liv(a) - liv(b) || (a.d < b.d ? -1 : +(a.d > b.d)))[0] : x };
  }
  /** «Adesso» quando il motore non ha proposte: nomina la prima voce da fare e il pulsante apre il Piano proprio lì. Falso se non manca niente. */
  function adesso(btn: HTMLElement, riga: HTMLElement): boolean {
    const { n, x } = daPiano(); if (!n || !x) return false;
    const d = Studio.dataVoce(x.v, x.g, x.p.id), nome = Studio.nomeVoce(x.v);
    riga.textContent = riga.title = (d < ymd(oggi()) ? 'In ritardo nel piano: ' : 'Dal piano di oggi: ') + nome; btn.textContent = '▶ Apri il piano';
    btn.addEventListener('click', e => { e.stopImmediatePropagation(); vaiStudio('piano', { piano: x.p.id });   // al posto di «inizia» (il timer), non in più
      setTimeout(() => { const gg = document.querySelector<HTMLElement>('.agenda-giorno[data-data="' + d + '"]'), l = [...gg?.querySelectorAll<HTMLElement>('.voce-lista') || []].find(y => (y.textContent || '').includes(x.v.t)) || gg;
        const chiusi = gg?.closest('details'); if (chiusi) chiusi.open = true; l?.scrollIntoView({ block: 'center' }); }, 90); }, true);   // dopo lo scorrimento a «oggi» di vistaPiano (30 ms)
    return true;
  }
  function metodiPiano(piano: PianoGen): void {
    const preferenze = StudiaOra.prefGlobali(), fattori = StudiaOra.fattori();
    const catalogo = new Map(Generatore.catalogo().map(x => [x.k, x]));
    const contenuti = new Map(Studio.pkStep().flatMap(p => p.materie.flatMap(m => m.sottostep.map(s => [s.k, s] as const))));
    const appunti = new Set(Appunti.tutti().map(a => a.sub || (a.origine?.scheda && trovaScheda(a.origine.scheda)?.k)));
    const mazzi = new Map(Carte.mazzi().map(m => [m.id, m.sub]));
    const carte = new Set(Carte.carte().map(c => (c.origine?.scheda && trovaScheda(c.origine.scheda)?.k) || mazzi.get(c.mazzo)));
    const nomi: Record<MetodoS, string> = { fonte: 'Fonte', diagnostico: 'Quiz diagnostico', quiz: 'Quiz', errori: 'Errori',
      carte: 'Flashcard', appunto: 'Appunti', richiamo: 'Richiamo attivo' };
    for (const giorno of piano.giorni) for (const v of giorno.voci) {
      const secondo = v.k.startsWith('G2-'), k = secondo ? v.k.slice(3) : v.k;
      const sub = contenuti.get(k), stato = catalogo.get(k), durata = v.min || 0;
      if (!sub || !stato || durata < 1 || (v.speciale && !secondo)) continue;
      const schede = Studio.schedeDi(sub), debole = stato.dati && stato.w >= .4;
      const quiz = schede.some(s => s.quizFile || s.quizFileId || Dominio.domandeDi(s.id)?.length);
      const errori = schede.some(s => daRifare(s.id));
      const fonte = schede.some(s => s.pagine || s.slide || s.file || s.altri?.length || s.sorgenteRef);
      const candidati: CandidatoS[] = [];
      const aggiungi = (metodo: MetodoS, livello: CandidatoS['livello'], quota: number) => {
        const min = Math.max(1, Math.round(durata * quota));
        const titolo = nomi[metodo];
        candidati.push({ id: metodo, metodo, livello, ind: 0, min, motivo: titolo, voce: { k, tipo: 'scheda', titolo, sotto: '', min } });
      };
      if (fonte && !secondo) aggiungi('fonte', 5, debole ? .22 : .42);
      if (quiz) {
        if (!stato.dati && Freddo.possibile(k)) aggiungi('diagnostico', 5, .1);
        aggiungi(errori ? 'errori' : 'quiz', debole ? 4 : 6, secondo || debole ? .32 : .2);
      }
      if (carte.has(k)) aggiungi('carte', 6, secondo || debole ? .2 : .12);
      if (appunti.has(k) || (fonte && !secondo && !stato.dati && imp().suggerisciAppunti !== false)) aggiungi('appunto', 6, .1);
      if (durata < 15 && (stato.dati || secondo)) aggiungi('richiamo', 6, .25);
      if (!candidati.some(c => MotoreStudio.attivo(c.metodo, preferenze))) continue;
      const p = MotoreStudio.componi(secondo ? 'consolidamento' : 'auto', durata, preferenze, candidati, fattori);
      const metodi = p.voci.flatMap(x => x.metodo ? [{ metodo: x.metodo, min: x.min }] : []);
      if (!metodi.length) continue;
      const riepilogo = metodi.map(x => nomi[x.metodo] + ' ' + x.min + ' min').join(' · ');
      v.metodi = metodi;
      v.d = v.d ? v.d + ' ' + riepilogo : riepilogo;
    }
  }

  function filtraAmbito(candidati: CandidatoS[], ambito: AmbitoSessione, giorno: string): CandidatoS[] {
    const { materia, step, micro, concetto } = ambito;
    const uguale = (nome?: string) => !!nome && Concetti.chiave('', nome) === Concetti.chiave('', concetto || null);
    const corrisponde = (k?: string, m?: string, mi?: string) => (!step || k === step) && (!micro || mi === micro) && (m || (k && materiaDi(k))) === materia;
    function cartaNellAmbito(carta: Carta): boolean {
      const t = carta.origine?.scheda && trovaScheda(carta.origine.scheda);
      if (t) return corrisponde(t.k, t.m, t.micro);
      const visitati = new Set<string>();
      let id: string | undefined = carta.mazzo;
      let mi: string | undefined;
      while (id && !visitati.has(id)) {
        visitati.add(id);
        const mazzo: Mazzo | undefined = Stato.prendi<Mazzo>(id);
        mi ||= mazzo?.micro;
        if (mazzo?.sub) return corrisponde(mazzo.sub, undefined, mi);
        id = mazzo?.padre;
      }
      return false;
    }
    function limita(c: CandidatoS, ids: string[], min: number, rischio: number): CandidatoS[] {
      if (!ids.length) return [];
      const sotto = ids.length + ' attività nell’ambito';
      const ind = Math.round(rischio * (1 + CodaRipasso.vicinanza(materia, giorno)) * 20) / 20;
      return [{ ...c, ind, min, motivo: c.livello === 1 ? c.motivo : sotto, voce: { ...c.voce, ids, min, sotto } }];
    }
    return candidati.flatMap(c => {
      const v = c.voce;
      if (v.tipo === 'carte') {
        const carte = Carte.coda(undefined, giorno).filter(x => (!v.ids || v.ids.includes(x.c.id)) && cartaNellAmbito(x.c) && (!concetto || uguale(x.c.concetto)));   // F5b: un candidato per gruppo di carte
        const ids = [...new Set(carte.map(x => x.c.id))];
        const rischio = carte.some(x => Carte.mem(x)) ? 1 - Ripassi.ritenzione(giorno) : .05;
        return limita(c, ids, Math.min(15, Math.max(3, Math.round(carte.length * .2))), rischio);
      }
      if (v.tipo === 'quiz') {
        const domande = QuizRifare.dovute(giorno).filter(q => {
          const t = trovaScheda(q.sk), qc = Stato.prendi<QCreato>(q.sk);
          if (!corrisponde(t?.k, t?.m || qc?.materia, t?.micro)) return false;
          if (!concetto) return true;
          const domanda = (ArchivioQuiz.scheda(q.sk) || []).find(d => 'sq-' + d.id === q.id);   // D5 (a): domande dalla facciata
          return uguale(domanda?.concetto);
        }).slice(0, QuizRifare.MAX);
        const ieri = ymd(piuGiorni(daDt(giorno), -2));
        const livello = domande.some(q => q.neuro?.ultimoCaso === 'illusione_competenza' && q.ultima >= ieri) ? 1 : 2;
        const rischio = domande.some(q => q.neuro?.tag?.includes('illusione_competenza')) ? .5 : 1 - Ripassi.ritenzione(giorno);
        return limita({ ...c, livello }, domande.map(q => q.id), Math.max(3, QuizRifare.minuti(domande.length)), rischio);
      }
      if (v.tipo === 'appunto' && v.id) {
        const a = Stato.prendi<Appunto>(v.id), origine = a?.origine?.scheda && trovaScheda(a.origine.scheda);
        const k = a?.sub || (origine ? origine.k : undefined);
        const mi = a?.micro || (origine ? origine.micro : undefined);
        return corrisponde(k, undefined, mi) && (!concetto || a?.origine?.concetti?.some(uguale)) ? [c] : [];
      }
      if (!corrisponde(v.k, undefined, micro && v.id ? trovaScheda(v.id)?.micro : undefined)) return [];
      if (!concetto) return [c];
      if (v.tipo !== 'concetti') return [];
      const con = (v.con || []).filter(uguale);
      if (!con.length) return [];
      const min = VerificaConcetti.PER * con.length, sotto = con.join(' · ');
      return [{ ...c, min, voce: { ...v, con, min, sotto } }];
    });
  }

  function apri(): void {
    const corpo = h('div.modulo.studia-sess'), stato=h('p.piccolo',{role:'status'}), account=localStorage.getItem('imc-email');
    let f:ReturnType<typeof foglio>|undefined, elencoAperto=false, occupato=false, smetti=()=>{}, ultima='';
    const retry=h('button.btn.neutro',{hidden:true,onclick:()=>{void azione(StudiaOra.riprova);}},'Riprova salvataggio') as HTMLButtonElement;
    const termina=h('button.btn.neutro',{onclick:()=>{const s0=StudiaOra.leggi();void azione(StudiaOra.chiudi).then(ok=>{if(ok&&s0)setTimeout(()=>conRituali(R=>R.chiediFocus(s0.id),true),300);});}},'Termina') as HTMLButtonElement;
    async function azione(fai:()=>Promise<void>):Promise<boolean>{
      if(occupato)return false;
      if(account!==localStorage.getItem('imc-email')){stato.textContent='Account cambiato: riapri la sessione.';return false;}
      if(StudiaOra.daRitentare() && fai!==StudiaOra.riprova){stato.textContent='Non salvato · riprova';retry.hidden=false;return false;}
      occupato=true;stato.textContent='Salvataggio…';
      try{await fai();if(account!==localStorage.getItem('imc-email'))return false;
        retry.hidden=true;termina.disabled=false;if(!StudiaOra.leggi()){f?.chiudi();return true;}disegna();stato.textContent='Salvato';return true;
      }catch(e){console.warn('Sessione non salvata',e);stato.textContent='Non salvato · riprova';retry.hidden=false;termina.disabled=true;return false;}finally{occupato=false;}
    }
    const disegna = () => {
      const s = StudiaOra.leggi(); svuota(corpo); if (!s) return;
      ultima=JSON.stringify([s,StudiaOra.daRitentare()]);
      const prossima = voceDaRiprendere(s), fatte = s.voci.filter(v => v.fatto).length, totale=s.voci.filter(v=>!v.esclusa).length;
      const esegui = async(i: number) => {
        if(!await azione(()=>StudiaOra.inizia(i)) || !corpo.isConnected)return;
        const k=SessioneStudio.chiave(s.voci[i]),corrente=StudiaOra.leggi(),v=corrente && (corrente.voci[i] && SessioneStudio.chiave(corrente.voci[i])===k ? corrente.voci[i] : corrente.voci.find(v=>SessioneStudio.chiave(v)===k));   // U-193: prima la stessa posizione (sessioni salvate con pause senza chiave propria)
        if(corrente?.id!==s.id || !v || v.fatto || v.esclusa)return;
        f?.chiudi();eseguiVoce(v);
      };
      const extra=h('div');
      const elenco=h('details',{open:elencoAperto || undefined},h('summary',null,'Mostra attività ('+s.voci.length+')'),
        h('div.gruppo', null, s.voci.map((v, i) => h('div.voce-lista.task' + (v.fatto ? '.fatto' : '') + (i === prossima ? '.sessione-ora' : ''), null,
          h('button.spunta' + (v.fatto ? '.on' : ''), { disabled:!!v.esclusa, 'aria-label': v.esclusa?'Esclusa':v.fatto ? 'Da fare' : 'Fatto', onclick: () => {void azione(()=>StudiaOra.segnaFatto(i));} }, v.esclusa?'—':v.fatto&&segnoSpunta()),
          h('button.voce-corpo', { disabled:!!v.esclusa, onclick: () => {void esegui(i);} }, h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, v.titolo), h('span.voce-sotto', null, (v.esclusa?'Esclusa: '+v.esclusa:v.motivo || v.sotto) + ' · ' + v.min + "'")))))) as HTMLDetailsElement;
      elenco.addEventListener('toggle',()=>{elencoAperto=elenco.open;});
      [
        h('div.tenue.piccolo', null, fatte + ' di ' + totale + ' fatte · ' + (s.minutiRimanenti ?? s.minuti) + ' minuti'+(s.minutiRimanenti!==undefined?' rimanenti':'')+' · iniziata alle ' + hm(new Date(s.inizio))),
        s.ambito ? h('p.piccolo', null, [nomeMateria(s.ambito.materia), s.ambito.step && Studio.etichetta(s.ambito.step), s.ambito.micro, s.ambito.concetto]
          .filter(Boolean).join(' · ')) : null,
        h('p.piccolo',null,s.pausaDal!==undefined?'Sessione in pausa':'Spuntare un’attività non dimostra che la sai: lo dicono quiz e richiamo.'),   // U-152: prima gergo
        h('div.sessione-segmenti',{role:'progressbar','aria-label':'Attività completate','aria-valuenow':String(fatte),'aria-valuemax':String(totale)},
          ...s.voci.filter(v=>!v.esclusa).map(v=>h('span.'+(v.tipo==='pausa'?'segmento-pausa':v.tipo==='richiamo'?'segmento-richiamo':'segmento-studio')+(v.fatto?'.completato':''),
            {title:v.titolo+' · '+v.min+' min',style:{flex:String(v.min)}},v.fatto?'✓':v.tipo==='pausa'?'☕':v.tipo==='richiamo'?'🧠':'📖'))),
        h('p.tenue.piccolo',null,'📖 studio · ☕ pausa · 🧠 richiamo finale · ✓ fatto'),
        prossima >= 0 ? h('div.bottoni', null, h('button.btn', { onclick: () => {void esegui(prossima);} }, '▶ ' + s.voci[prossima].titolo.replace(/^[^\p{L}\p{N}]+/u, ''))) : h('div.vuoto', null, 'Non ci sono altre attività nella sessione. Le esclusioni restano indicate nel riepilogo.'),
        elenco,extra,
        s.esclusi?.length?h('details',null,h('summary',null,'Attività escluse o rimandate ('+s.esclusi.length+')'),...s.esclusi.slice(0,20).map(x=>h('p.piccolo',null,x.titolo+' — '+x.perche))):null,
        stato,retry,termina,
      ].forEach(el => {if(el)corpo.appendChild(el);} );
      extra.appendChild(controlli(azione));
    };
    disegna();
    f=foglio({ titolo: 'Sessione in corso', corpo,allaChiusura:()=>smetti() });
    smetti=Stato.ascolta(()=>{Promise.resolve().then(()=>{
      if(!corpo.isConnected){smetti();return;}if(occupato)return;
      if(account!==localStorage.getItem('imc-email')){f?.chiudi();return;}
      const adesso=JSON.stringify([StudiaOra.leggi(),StudiaOra.daRitentare()]);if(adesso===ultima)return;ultima=adesso;
      if(StudiaOra.daRitentare()){stato.textContent='Non salvato · riprova';retry.hidden=false;termina.disabled=true;return;}
      if(!StudiaOra.leggi()){f?.chiudi();return;}disegna();stato.textContent='Salvato';
    });});
  }

  let modificaAperta=false;   // U-201: «Modifica una sola attività» resta aperto dopo un ridisegno
  function controlli(azione:(f:()=>Promise<void>)=>Promise<boolean>):HTMLElement {
    const s=StudiaOra.leggi(),corpo=h('div.sessione-controlli');if(!s)return corpo;
    const pendenti=s.voci.map((v,i)=>({v,i})).filter(x=>!x.v.fatto && !x.v.esclusa && x.v.tipo!=='pausa' && x.v.tipo!=='richiamo');
    let i=pendenti[0]?.i ?? -1;
    // U-201: due attività con lo stesso titolo si distinguono dal sottotitolo (sottoparagrafo o metodo)
    const nome=(v:VoceSessione)=>v.titolo+(pendenti.filter(y=>y.v.titolo===v.titolo).length>1 && v.sotto?' · '+v.sotto.slice(0,60):'');
    const sel=h('select',{'aria-label':'Attività da modificare'},...pendenti.map(x=>h('option',{value:String(x.i)},nome(x.v)))) as HTMLSelectElement;
    sel.onchange=()=>{i=Number(sel.value);};
    let salvata=false;
    const salva=async(fai:()=>Promise<void>,f:ReturnType<typeof foglio>)=>{if(await azione(StudiaOra.daRitentare()?StudiaOra.riprova:fai)){salvata=true;f.chiudi();}};
    // U-079: la sessione si ferma mentre si modifica; chiuso il foglio senza salvare (Annulla, Esc, sfondo) riparte se prima correva
    const modifica=async(apri:(allaChiusura:()=>void)=>void)=>{
      const inCorso=StudiaOra.leggi()?.pausaDal===undefined;
      if(!await azione(StudiaOra.pausa))return;
      salvata=false;
      apri(()=>{if(inCorso && !salvata && StudiaOra.leggi()?.pausaDal!==undefined)void azione(StudiaOra.riprendi);});
    };
    corpo.append(h('div.chips',null,h('button.chip',{onclick:()=>{void azione(s.pausaDal!==undefined?StudiaOra.riprendi:StudiaOra.pausa);}},s.pausaDal!==undefined?'Riprendi sessione':'Pausa sessione'),
      h('button.chip',{onclick:()=>{void modifica(allaChiusura=>{
        const minuti=h('input',{type:'number',min:'1',max:String(s.minuti),value:String(Math.min(10,s.minutiRimanenti ?? s.minuti)),'aria-label':'Tempo rimanente in minuti'}) as HTMLInputElement;
        let metodi=s.pref || StudiaOra.prefGlobali();
        const scelta=selezioneMetodi(metodi,p=>{metodi=p;});
        const f=foglio({titolo:'Riduci il tempo',allaChiusura,corpo:h('div.modulo',null,h('p',null,'Ricomponiamo solo le attività rimanenti.'),minuti,scelta,
          h('button.btn',{onclick:()=>{if(minuti.reportValidity())void salva(()=>StudiaOra.riduci(Number(minuti.value),StudiaOra.candidati(),metodi),f);}},'Ricomponi la parte rimanente'))});
      });}},'Riduci il tempo')),
      h('details',{open:modificaAperta,ontoggle:(e:Event)=>{modificaAperta=(e.target as HTMLDetailsElement).open;}},h('summary',null,'Modifica una sola attività'),h('label',null,'Attività',sel),
        h('div.chips',null,h('button.chip',{disabled:i<0,onclick:()=>{void modifica(allaChiusura=>{
          const motivo=h('textarea',{rows:3,'aria-label':'Motivo dell’esclusione',value:'Già studiato'}) as HTMLTextAreaElement;
          const errore=h('p.piccolo',{role:'status'});
          const f=foglio({titolo:'Già studiato',allaChiusura,corpo:h('div.modulo',null,h('p',null,'Escludere questa attività non aumenta la padronanza. Conserviamo il motivo.'),motivo,errore,
            h('button.btn',{onclick:()=>{if(!motivo.value.trim()){errore.textContent='Indica il motivo.';return;}void salva(()=>StudiaOra.escludi(i,motivo.value),f);}},'Escludi attività'))});
        });}},'Già studiato'),h('button.chip',{disabled:i<0,onclick:()=>{void modifica(allaChiusura=>{
          const corrente=StudiaOra.leggi();if(!corrente){allaChiusura();return;}
          const alternative=SessioneStudio.alternative(corrente,i,StudiaOra.candidati(),Date.now());
          const f=foglio({titolo:'Sostituisci attività',allaChiusura,corpo:h('div.modulo',null,
            h('p',null,'Cambiamo solo questa attività. Le alternative devono entrare nel tempo che le resta.'),
            ...alternative.map(c=>h('button.btn.neutro',{onclick:()=>{void salva(()=>StudiaOra.sostituisci(i,c),f);},'aria-label':'Usa '+c.voce.titolo},c.voce.titolo+' · '+c.min+' min · '+c.motivo)),
            !alternative.length?h('p',null,'Nessuna alternativa entra nel tempo residuo. Puoi ridurre o rivedere la sessione.'):null)});
        });}},'Sostituisci attività'))));
    return corpo;
  }
  // F4 (fusione, intervento 12): il foglio del richiamo finale sta in richiamo.js (qui non c'era più spazio: 8.191/8.192 B)
  const richiamo=(v:VoceSessione)=>void caricaChunk('richiamo.js',()=>typeof RichiamoFinale!=='undefined').then(()=>RichiamoFinale.apri(v),(e:Error)=>avviso('⚠️ Richiamo non disponibile: '+e.message));
  const OB: [ObiettivoS, string][] = [['auto', 'Automatico'], ['breve', 'Breve'], ['consolidamento', 'Solo consolidare']];
  const MET: [MetodoSelezionabile, string][] = [['quiz', 'Quiz'], ['carte', 'Flashcard'], ['appunti', 'Appunti']];
  const chip = (on: boolean, t: string, f: () => void) => h('button.chip' + (on ? '.attivo' : ''), { 'aria-pressed': String(on), onclick: f }, t);

  function selezioneMetodi(iniziali:PrefMetodi,cambia:(pref:PrefMetodi)=>void):HTMLElement {
    const box=h('div'), pref={...iniziali}; let manuale=!!pref.solo;
    const aggiorna=()=>{disegna();cambia(manuale ? {...pref,solo:true} : StudiaOra.prefGlobali());};
    const disegna=()=>{
      box.replaceChildren(h('div.gruppo-titolo',null,'Metodi di questa sessione'),
        h('div.chips',null,chip(!manuale,'Consigliati',()=>{manuale=false;aggiorna();}),
          chip(manuale,'Scegli metodi',()=>{manuale=true;aggiorna();})));
      if(manuale)box.append(h('div.chips',null,MET.map(([k,t])=>chip(pref[k],t,()=>{pref[k]=!pref[k];aggiorna();}))));
    };
    disegna();return box;
  }

  function scegli(): void {
    if (StudiaOra.leggi()) { apri(); return; }
    let minuti = 50, ob: ObiettivoS = 'auto', metodi = StudiaOra.prefGlobali();
    const corpo = h('div.modulo.studia-sess');   // 15/12 redesign: frecce dell'app e campo staccato dall'etichetta
    const scelta=selezioneMetodi(metodi,p=>{metodi=p;disegna();});
    const passi = Studio.pkStep().flatMap(p => p.materie.flatMap(m => m.sottostep.map(s => ({ m: m.m, k: s.k, titolo: s.titolo, micro: s.microstep }))));
    const materie = [...new Set(passi.map(p => p.m))];
    const selettore = (nome: string, vuoto: string) => h('select', { 'aria-label': nome }, h('option', { value: '' }, vuoto)) as HTMLSelectElement;
    const materia = selettore('Materia della sessione', 'Tutte le materie');
    materia.append(...materie.map(m => h('option', { value: m }, nomeMateria(m))));
    const step = selettore('Step della sessione', 'Tutti gli step');
    const micro = selettore('Micro-step della sessione', 'Tutti i micro-step');
    const microCampo = h('label', { hidden: true }, 'Micro-step', micro);
    const concetto = h('input', { type: 'search', 'aria-label': 'Concetto della sessione' }) as HTMLInputElement;
    const ambito = (): AmbitoSessione | undefined => materia.value ? { materia: materia.value, step: step.value || undefined,
      micro: micro.value || undefined, concetto: concetto.value.trim() || undefined } : undefined;
    const dettaglio = h('div', { hidden: true }, h('label', null, 'Step', step), microCampo, h('label', null, 'Concetto', concetto));
    const aggiornaMicro = () => {
      micro.length = 1;
      const voci = [...new Set(passi.filter(p => p.m === materia.value && p.k === step.value).flatMap(p => p.micro.map(m => m.n)))];
      micro.append(...voci.map(m => h('option', { value: m }, m)));
      microCampo.hidden = !voci.length;
    };
    materia.onchange = () => {
      step.length = 1;
      step.append(...passi.filter(p => p.m === materia.value).map(p => h('option', { value: p.k }, p.titolo)));
      aggiornaMicro();
      concetto.value = '';
      dettaglio.hidden = !materia.value;
      disegna();
    };
    step.onchange = () => { aggiornaMicro(); disegna(); };
    micro.onchange = concetto.onchange = () => disegna();
    const filtri = h('div', null, h('label', null, 'Materia', materia), dettaglio);
    // U-200 (⭐ menu): con materia e passo scelti le impostazioni visibili erano 8; ambito e metodi stanno piegati in «Restringi»
    const restringi = h('details.studia-restringi', { open: !!metodi.solo }, h('summary'), filtri, scelta) as HTMLDetailsElement;
    // U-194: contano solo le voci di studio. Pausa e richiamo finale da soli non sono una sessione (prima: 50' di solo richiamo).
    const conStudio = (p: PropostaS) => p.voci.some(v => v.tipo !== 'pausa' && v.tipo !== 'richiamo');
    const chiusoPoi = (f: () => void) => () => { fs.chiudi(); f(); };
    // B3 (scout D, 19/12): con un piano ma niente da proporre si dice il motivo vero e si offre un'azione che porta a studiare
    // (prima: «Nessuna attività disponibile» per ogni causa). Sola lettura dei piani: il motore non cambia.
    const perche = (p: PropostaS): { testo: string; azioni: [string, (e?: Event) => void, boolean?][] } => {
      const az: [string, () => void, boolean?][] = [], pi = Studio.pianiAttivi(), g = ymd(oggi());
      if (!Studio.pkPiani().length) return { testo: 'Non c\'è ancora niente da studiare: serve un piano, o un libro nella Biblioteca da cui crearlo.',
        azioni: [['＋ Crea piano', () => void scegliPiano()], ['📚 Apri la Biblioteca', () => vai('biblioteca')]] };
      if (p.esclusi.length) return { testo: 'Con ' + minuti + ' minuti non entra nessuna attività: il motivo è qui sotto.', azioni: az };
      if ((ambito() || metodi.solo) && conStudio(StudiaOra.proposta(minuti, oggi(), ob, StudiaOra.prefGlobali())))
        return { testo: 'Il filtro di «Restringi» lascia fuori tutto il lavoro di oggi.', azioni: [['Togli il filtro', () => {
          materia.value = ''; metodi = StudiaOra.prefGlobali(); materia.dispatchEvent(new Event('change')); }, true]] };
      let fatti = false, resta = false, fuori = '';
      for (const x of pi) {
        fuori ||= (/fuori calendario \((\d+)/.exec(x.nota || '') || [])[1] || '';
        for (const gp of x.giorni) for (const v of gp.voci) if (x.modo !== 'raffinamento' && !v.speciale && !v.isRipassoFSRS && Studio.dataVoce(v, gp, x.id) <= g) { fatti = true; resta ||= !Studio.stepFatto(v.k, x); }   // `resta`: anche a esame passato
      }
      // 28/12: «Hai fatto tutto» solo se non manca niente in nessun piano attivo (prima bastava che il motore non avesse proposte)
      const { n: voci, x: dopo } = daPiano(), a = StudiaOraUI.adesso(), pr = a.prova, n = voci + (pr ? 1 : 0), il = dopo && !n ? ' il ' + fmt(new Date(Studio.dataVoce(dopo.v, dopo.g, dopo.p.id) + 'T12:00'), { day: 'numeric', month: 'long' }) + '.' : '';
      // scout 4 (20/12): una voce di piano AI non è uno step (daVoce diceva solo «Apri il dettaglio…»): le sue azioni, come il ⋯ di Studio › Piano
      if (pr) az.push(['Inizia ' + a.riassunto.replace(/[.,].*/, ''), chiusoPoi(() => avviaProva(pr.p, pr.v)), true]);   // simulazione o quiz cumulativo di oggi: lo stesso di «Adesso»
      else if (dopo) { const { v, p: x, g: gp } = dopo, step = !!Studio.trovaSotto(v.k);
        az.push([(n ? 'Studia ' : 'Anticipa ') + Studio.etichetta(v.k), step ? () => conFontiStudio(() => FontiStudioUI.daVoce(v))
          : (e?: Event) => apriMenuLungo(e!.currentTarget as HTMLElement, MenuLungo.voce(v, x, gp).filter(Boolean).map(y => ({ ...y, f: chiusoPoi(y.f) })), v.t), !step]); }
      const libro = Stato.tutti<LibroRec>('libro').filter(l => !l.deleted).sort((a, b) => b.updatedAt - a.updatedAt)[0];
      if (libro && !dopo && !pr) az.push(['Quiz su un capitolo del libro', () => CreaQuiz.perLibro(libro)]);
      return { testo: (n ? 'Dal piano ' + (n === 1 ? 'manca 1 attività fino a oggi: si apre' : 'mancano ' + n + ' attività fino a oggi: si aprono') + ' da qui.' : fatti && !resta ? 'Hai fatto tutto quello che il piano chiedeva fino a oggi.' + (il && ' La prossima attività è' + il)
        : 'Oggi il piano non ha attività di studio.' + (il && ' Il piano inizia' + il))
        + (fuori && ' ' + fuori + ' attività fuori calendario: per farle entrare, allunga il tempo nel piano.'), azioni: az };
    };
    const vuoto = (p: PropostaS) => { const m = perche(p);
      return h('div.gruppo', null, h('p.piccolo', null, m.testo), h('div.bottoni', null, m.azioni.map(([t, f, resta], i) =>
        h('button.btn' + (i ? '.neutro' : ''), { type: 'button', onclick: resta ? f : chiusoPoi(f) }, t)))); };
    const disegna = () => {
      svuota(corpo);
      restringi.firstChild!.textContent = 'Restringi: materia, passo, metodi' + (materia.value ? ' · ' + nomeMateria(materia.value) : '');
      const p = StudiaOra.proposta(minuti, oggi(), ob, metodi, ambito());
      [
        h('div.gruppo-titolo', null, 'Quanto tempo hai?'),
        h('div.chips', null, [5, 10, 25, 50, 90].map(m => chip(m === minuti, m + ' min', () => { minuti = m; disegna(); }))),
        h('label', null, 'Durata in minuti', h('input', { type: 'number', min: 5, max: 180, value: minuti,
          onchange: (e: Event) => { const n = (e.target as HTMLInputElement).valueAsNumber;
            if (Number.isFinite(n)) minuti = Math.min(180, Math.max(5, Math.round(n))); disegna(); } })),
        h('div.gruppo-titolo', null, 'Obiettivo'),
        h('div.chips', null, OB.map(([o, t]) => chip(o === ob, t, () => { ob = o; disegna(); }))),
        restringi,
        h('div.gruppo-titolo', null, 'La tua sessione'),
        conStudio(p) ? h('div.gruppo', null, p.voci.map(v => h('div.widget-riga', null, h('span.nome', null, v.titolo, h('div.tenue.piccolo', null, v.motivo || v.sotto)), h('span.tenue.piccolo', null, v.min + "'"))))
          : vuoto(p),
        p.esclusi.length ? h('details', null, h('summary.tenue.piccolo', null, 'Non entrano (' + p.esclusi.length + ')'),
          h('div.gruppo', null, p.esclusi.slice(0, 12).map(x => h('div.tenue.piccolo', null, x.titolo + ' — ' + x.perche)))) : null,
        h('div.tenue.piccolo', null, 'Almeno il 10% del tempo resta libero o è riservato a pause e richiamo.' + (p.esclusi.length ? ' Le attività escluse riportano il motivo.' : '')),
      ].forEach(el => el && corpo.appendChild(el));
    };
    disegna();
    const fs = foglio({ titolo: '▶ Studia ora', corpo, etichettaSalva: 'Inizia', senzaBozza: true, salva: () => {
      const pr = StudiaOra.proposta(minuti, oggi(), ob, metodi, ambito());
      if (!conStudio(pr)) {
        avviso(perche(pr).testo, 8000);
        return false;
      }
      StudiaOra.avvia(minuti, ob, metodi, ambito()); setTimeout(apri, 50);
    } });
    if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno('restringi'), true), 700);
  }

  /** Impostazioni → Studio → Metodi di studio (preferenze globali N5). */
  function preferenze(): void {
    const i = imp(), pref = StudiaOra.prefGlobali(); let ca = StudiaOra.carteAuto(), sa = i.suggerisciAppunti !== false;
    const corpo = h('div.modulo');
    const disegna = () => {
      svuota(corpo);
      [
        h('div.gruppo-titolo', null, 'Metodi che l\'app può proporti'),
        h('div.chips', null, MET.map(([k, t]) => chip(pref[k], t, () => { pref[k] = !pref[k]; disegna(); }))),
        h('div.tenue.piccolo', null, 'Le sessioni consigliate rispettano queste preferenze. Puoi scegliere metodi diversi per una singola sessione.'),
        h('label', null, 'Metodo preferito a parità di priorità', h('select', {
          onchange: (e: Event) => { pref.precedenza = MET.find(([k]) => k === (e.target as HTMLSelectElement).value)?.[0]; },
        }, h('option', { value: '', selected: !pref.precedenza }, 'Nessuna preferenza'),
          MET.map(([k, t]) => h('option', { value: k, selected: pref.precedenza === k }, t)))),
        h('div.gruppo-titolo', null, 'Flashcard dagli errori dei quiz'),
        h('div.chips', null, ([['mai', 'Mai'], ['proponi', 'Proponi'], ['auto', 'Automatiche']] as ['mai' | 'proponi' | 'auto', string][]).map(([v, t]) => chip(ca === v, t, () => { ca = v; disegna(); }))),
        h('div.gruppo-titolo', null, 'Appunti dopo il quiz'),
        h('div.chips', null, chip(sa, 'Suggeriscili', () => { sa = !sa; disegna(); })),
      ].forEach(el => corpo.appendChild(el));
    };
    disegna();
    foglio({ titolo: 'Metodi di studio', corpo, etichettaSalva: 'Salva', salva: () => { Stato.salva(Object.assign(i, { metodi: { ...pref }, carteAuto: ca, suggerisciAppunti: sa }));   // `i`, non una copia: solo così Stato.salva sa quali campi sono cambiati qui
      avviso('Preferenze salvate.'); } });
  }
  return { daPiano,adesso,apri,richiamo,scegli,preferenze,filtraAmbito,metodiPiano};
})();
