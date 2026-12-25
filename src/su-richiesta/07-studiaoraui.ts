// 07-studiaoraui.ts — motore unificato, blocco 4: «Studia ora» nel chunk su richiesta.
// Istantanea = sola lettura dei moduli (CodaRipasso, Studio, Freddo, Ripassi, piano AI) → candidati per MotoreStudio.
// Sessione = record 'sessioneora' sincronizzato ('sessione' è del Timer) (isolato per account come gli altri): voci, motivi, esclusi, secondi.
// Preferenze N5 in Impostazioni: metodi {quiz, carte, appunti}, carteAuto (mai/proponi/auto), suggerisciAppunti.

const StudiaOra = (() => {
  const MIN = 10, VECCHIA = 'imc-studia-ora';
  const g8 = (d: Date) => ymd(d);

  function prefGlobali(): PrefMetodi {
    const m = (imp() || {} as Impostazioni).metodi;
    return { quiz: m?.quiz !== false, carte: m?.carte !== false, appunti: m?.appunti !== false,
      ...(m?.precedenza ? { precedenza: m.precedenza } : {}) };
  }
  /** Migrazione: carteDaErrori === false → 'mai'; altrimenti 'proponi' (decisione utente 26/11). */
  function carteAuto(): 'mai' | 'proponi' | 'auto' { const i = (imp() || {}) as Impostazioni & { carteDaErrori?: boolean }; return i.carteAuto || (i.carteDaErrori === false ? 'mai' : 'proponi'); }

  function metodoCoda(s: SorgenteCoda): MetodoS { return s === 'carte' ? 'carte' : s === 'appunti' ? 'appunto' : s === 'piano' ? 'richiamo' : 'quiz'; }
  function motivoCoda(e: ElemCoda): string {
    if (e.sorgente === 'step') return 'ripasso in scadenza · ' + (e.sotto.split(' · ').pop() || '');
    if (e.sorgente === 'carte') return e.sotto;
    if (e.sorgente === 'quiz') return e.n + ' domande scadute';
    if (e.sorgente === 'appunti') return 'sezioni da ripassare';
    if (e.sorgente === 'concetti') return 'verifica scaduta · ' + e.sotto;
    return 'ripasso previsto dal piano';
  }

  /** Candidati dei livelli 1–6 dai dati reali (nessuna scrittura). */
  function istantanea(giorno: Date): CandidatoS[] {
    const g = g8(giorno), out: CandidatoS[] = [], ieri = g8(new Date(giorno.getTime() - 2 * 864e5));
    // 1–2: coda unica dei ripassi; le illusioni di competenza degli ultimi 2 giorni salgono al livello 1
    for (const e of CodaRipasso.dovuti(g)) {
      const ill = e.sorgente === 'quiz' && QuizRifare.dovute(g).some(s => !!(s.neuro && s.neuro.ultimoCaso === 'illusione_competenza' && s.ultima >= ieri));
      out.push({ id: e.voce.id && e.sorgente !== 'concetti' ? 'scheda:' + e.voce.id : e.id, livello: ill ? 1 : 2, ind: e.priorita, metodo: metodoCoda(e.sorgente), min: e.voce.min, voce: e.voce,
        motivo: ill ? 'eri certo ma era sbagliato' : motivoCoda(e), gruppo: e.sorgente === 'step' ? 'step' : e.sorgente === 'appunti' ? 'appunti' : undefined });
    }
    const vg: VoceGiorno[] = [];
    for (const p of [...Studio.pianiAttivi(), ...Studio.pianiVirtuali()]) if (!Studio.esamePassato(p)) for (const gp of p.giorni) for (const v of gp.voci) {
      const d = Studio.dataVoce(v, gp, p.id);
      if (d <= g && !v.speciale && p.modo !== 'raffinamento' && !v.isRipassoFSRS && !Studio.stepFatto(v.k, p))
        vg.push({ v, g: gp, p, spostata: d !== gp.data });
    }
    // Il lavoro confermato per oggi non viene espulso da un arretrato lungo; poi si recupera dal più vecchio.
    vg.sort((a, b) => {
      const da = Studio.dataVoce(a.v, a.g, a.p.id), db = Studio.dataVoce(b.v, b.g, b.p.id);
      return Number(db === g) - Number(da === g) || da.localeCompare(db);
    });
    // 3: prerequisiti non fatti delle unità di oggi (piani AI con `unita`)
    const dip = new Map<string, { p: PkPiano; n: number }>();
    for (const x of vg) {
      const u = ((x.p as PkPianoAI).unita || []).find(z => z.uid === x.v.uid); if (!u) continue;
      for (const pu of u.prereq) for (const gp of x.p.giorni) for (const v of gp.voci)
        if (v.uid === pu && !v.isRipassoFSRS && !Studio.stepFatto(v.k, x.p)) { const d = dip.get(v.k); dip.set(v.k, { p: x.p, n: (d ? d.n : 0) + 1 }); }
    }
    dip.forEach((d, k) => {
      const t = Studio.trovaSotto(k), s = t && Studio.schedeDi(t.sub).find(x => x.tipo === 'P' && !Studio.fatta(x.id)); if (!s) return;
      out.push({ id: 'scheda:' + s.id, livello: 3, ind: d.n, metodo: 'fonte', min: MIN, motivo: 'prerequisito di ' + d.n + (d.n === 1 ? ' argomento' : ' argomenti') + ' di oggi',
        voce: { tipo: 'scheda', titolo: '🧩 Prerequisito ' + Studio.etichetta(k) + ' · scheda ' + s.k + '/' + s.n, sotto: s.titolo, min: MIN, k, id: s.id } });
    });
    // 4: errori aperti (schede da rifare)
    for (const x of tutteLeSchede().filter(x => daRifare(x.s.id)))
      out.push({ id: 'scheda:' + x.s.id, livello: 4, ind: 0, metodo: 'errori', min: MIN, motivo: 'errori aperti in questa scheda',
        voce: { tipo: 'errore', titolo: '✏️ Da rifare · ' + Studio.etichetta(x.sub.k), sotto: x.s.titolo, min: MIN, k: x.sub.k, id: x.s.id } });
    // 5: contenuto nuovo previsto dal piano, nell'ordine del piano (prova a freddo prima della lettura)
    let ord = 1000;
    for (const x of vg) {
      const t = Studio.trovaSotto(x.v.k), data = Studio.dataVoce(x.v, x.g, x.p.id), motivo = data < g ? 'arretrato dal ' + dataBreve(daYmd(data)) : 'previsto oggi dal piano';
      // allineamento 1 (17/12): anche la voce L1 di un'unità del piano AI, se ha domande pronte e la prova non è fatta (scheda 2026-12-17-ordine-strumenti)
      if (!t) { const v = x.v as VocePianoAI; if (Freddo.daFare(x.p, v) && quizUnita(x.p, v).length)
        out.push({ id: 'freddo:' + v.k, livello: 5, ind: ord--, metodo: 'diagnostico', min: MIN, motivo: motivo + ' · prima di leggere',
          voce: { tipo: 'freddo', titolo: '🧊 Prova a freddo · ' + v.t.replace(/ · L1 .*$/, ''), sotto: 'Prima di leggere: d\'istinto, non conta', min: MIN, k: v.k } });
        continue; }
      if (Freddo.possibile(x.v.k) && !Freddo.rec(x.v.k))
        out.push({ id: 'freddo:' + x.v.k, livello: 5, ind: ord--, metodo: 'diagnostico', min: MIN, motivo: motivo + ' · prima di leggere',
          voce: { tipo: 'freddo', titolo: '🧊 Prova a freddo ' + Studio.etichetta(x.v.k), sotto: 'Prima di leggere: d\'istinto, non conta', min: MIN, k: x.v.k } });
      for (const s of Studio.schedeDi(t.sub).filter(z => z.tipo === 'P' && !Studio.fatta(z.id)))
        out.push({ id: 'scheda:' + s.id, livello: 5, ind: ord--, metodo: 'fonte', min: MIN, motivo,
          voce: { tipo: 'scheda', titolo: '📖 ' + Studio.etichetta(x.v.k) + ' · scheda ' + s.k + '/' + s.n, sotto: s.titolo + ' · ' + pagTesto(Studio.intervalli(Studio.pagineSet(s.pagine))), min: MIN, k: x.v.k, id: s.id } });
    }
    // 6: consolidamento — sotto-step verificati in ≥ 2 giorni, stabilità < 21 g, non ancora scaduti
    for (const m of Stato.tutti<MemoriaV>('memoria')) {
      if (!m.er.startsWith('sub:') || m.esposto || !(m.s < 21) || Ripassi.dovuta(m, m.due, g)) continue;
      const giorni = new Set((m.log || []).filter(l => l[1] > 0).map(l => l[0])); if (giorni.size < 2) continue;
      const k = m.er.slice(4), sc = Ripassi.schedaDaProporre(k); if (!sc) continue;
      out.push({ id: 'cons:' + k, livello: 6, ind: -m.s, metodo: 'quiz', min: MIN, gruppo: 'step', motivo: 'da fissare prima che si stabilizzi (stabilità ' + Math.round(m.s) + ' g)',
        voce: { tipo: 'ripasso', titolo: '🔒 Consolida ' + Studio.etichetta(k), sotto: 'Rifai: ' + sc.titolo, min: MIN, k, id: sc.id } });
    }
    // F1 (S9): settimana finale (voce FINALE/FIN del giorno o esame tra 1 e 7 giorni) → verifiche cumulative dei concetti già visti,
    // prima i più deboli, materie alternate; prendono il posto dei «Consolida» qui sotto (stesso id per scheda).
    const finale = Studio.vociDelGiorno(giorno).some(x => /^FINALE-|~FIN~/.test(x.v.k))
      || esamiNoti().some(e => { const d = Math.round((daDt(e.data).getTime() - daDt(g).getTime()) / 864e5); return d >= 1 && d <= 7; });
    if (finale) VerificaConcetti.perFinale(Stato.tutti<MemoriaCon>('memoria'), g, sk => { const t = trovaScheda(sk); return t ? materiaDi(t.k) || t.m : ''; }).forEach((x, i) => {
      const t = trovaScheda(x.sk); if (!t) return;
      // la scheda ha già concetti scaduti nella coda: una sola verifica, prima gli scaduti poi i più deboli (al più 3)
      const gia = out.find(c => c.voce.tipo === 'concetti' && c.voce.id === x.sk);
      if (gia) { const con = (gia.voce.con || []).concat(x.etichette.filter(e => !(gia.voce.con || []).includes(e))).slice(0, VerificaConcetti.MAX_CON);
        gia.voce = { ...gia.voce, con, sotto: con.join(' · '), min: VerificaConcetti.PER * con.length }; gia.min = gia.voce.min; return; }
      const min = VerificaConcetti.PER * x.etichette.length, sotto = x.etichette.join(' · ');
      out.push({ id: 'conc:' + x.sk, livello: 6, ind: 1000 - i, metodo: 'quiz', min, motivo: 'settimana finale · ' + Concetti.NOMI[x.peggiore] + ' · ' + Fsrs.parola(x.r),
        voce: { tipo: 'concetti', titolo: '🧩 Verifica cumulativa · ' + Studio.etichetta(t.k), sotto, min, k: t.k, id: x.sk, con: x.etichette } });
    });
    // 6 (blocco 6): concetti «in consolidamento» (padronanza 'con:'), una voce per scheda, con i concetti nel motivo
    const perScheda = new Map<string, { et: string[]; s: number }>();
    for (const m of Stato.tutti<MemoriaCon>('memoria')) {
      if (!m.er.startsWith('con:') || m.deleted || m.ripiego || Ripassi.dovuta(m, m.due, g) || Concetti.stato(m, g).stato !== 'in_consolidamento') continue;
      const x = perScheda.get(m.sk) || { et: [], s: Infinity }; x.et.push(m.etichetta); x.s = Math.min(x.s, m.s); perScheda.set(m.sk, x);
    }
    for (const [sk, x] of perScheda) {
      const t = trovaScheda(sk); if (!t || out.some(c => c.id === 'cons:' + t.k || c.id === 'conc:' + sk)) continue;
      out.push({ id: 'conc:' + sk, livello: 6, ind: -x.s, metodo: 'quiz', min: MIN, gruppo: 'step',
        motivo: x.et.length + (x.et.length === 1 ? ' concetto' : ' concetti') + ' in consolidamento: ' + x.et.slice(0, 3).join(', ') + (x.et.length > 3 ? '…' : ''),
        voce: { tipo: 'ripasso', titolo: '🧩 Consolida ' + Studio.etichetta(t.k), sotto: 'Rifai: ' + t.s.titolo, min: MIN, k: t.k, id: sk } });
    }
    return out;
  }

  function osservazioni(): OsservazioneS[] {
    const out: OsservazioneS[] = [];
    for (const s of Stato.tutti<SessioneRec>('sessioneora').filter(x => x.chiusa).sort((a, b) => a.inizio - b.inizio).slice(-30))
      for (const v of s.voci) if (v.metodo && v.sec && v.fatto && !v.esclusa) out.push({ metodo: v.metodo, min: v.minPrevisti || v.min, sec: v.sec });
    return out;
  }
  const fattori = () => MotoreStudio.fattori(osservazioni());
  function perAmbito(giorno: Date, ambito?: AmbitoSessione): CandidatoS[] {
    const candidati = istantanea(giorno);
    return ambito ? SessioneStudioUI.filtraAmbito(candidati, ambito, g8(giorno)) : candidati;
  }
  function proposta(minuti: number, giorno = oggi(), o: ObiettivoS = 'auto', pref = prefGlobali(), ambito?: AmbitoSessione): PropostaS {
    return MotoreStudio.componi(o, minuti, pref, perAmbito(giorno, ambito), fattori());
  }
  /** Compatibilità: le voci della sessione (stessa firma di prima del blocco 4). */
  function componi(minuti: number, giorno = oggi(), o: ObiettivoS = 'auto', pref = prefGlobali()): VoceSessione[] { return proposta(minuti, giorno, o, pref).voci; }

  /** Una sola volta: la sessione locale di prima (localStorage) diventa un record. */
  function migra(): void {
    let v: { inizio: number; minuti: number; voci: VoceSessione[] } | null = null; try { v = JSON.parse(localStorage.getItem(VECCHIA) || 'null'); localStorage.removeItem(VECCHIA); } catch (e) { console.warn('StudiaOra.migra', e); }
    if (v && Array.isArray(v.voci) && !sessioneAperta()) Stato.salva({ id: 'sor-' + v.inizio, type: 'sessioneora', updatedAt: Date.now(), inizio: v.inizio, minuti: v.minuti, obiettivo: 'auto', voci: v.voci } as SessioneRec);
  }
  function leggi(): SessioneRec | null { migra(); return sessioneAperta() || null; }
  function avvia(minuti: number, o: ObiettivoS = 'auto', pref = prefGlobali(), ambito?: AmbitoSessione): SessioneRec {
    const p = proposta(minuti, oggi(), o, pref, ambito), t = Date.now();
    const s: SessioneRec = { id: 'sor-' + t, type: 'sessioneora', updatedAt: t, inizio: t, minuti, obiettivo: p.obiettivo, voci: p.voci, esclusi: p.esclusi.slice(0, 20), pref, ambito };
    Stato.salva(s);
    const prima = s.voci.find(v => v.k);
    Timer.avvia({ m: prima && prima.k ? materiaDi(prima.k) : undefined, k: prima && prima.k, titolo: 'Studia ora · ' + minuti + ' min', durata: minuti, sessioneOra:s.id });
    return s;
  }
  let pendente:{id:string;account:string}|undefined, revisione=0;
  const account=()=>localStorage.getItem('imc-email') || '';
  function cambia(f: (s: SessioneRec) => SessioneRec): Promise<void> {
    const s=sessioneAperta();if(!s)return Promise.resolve();
    const c=f(s);if(JSON.stringify(c)===JSON.stringify(s))return Promise.resolve();
    const n=++revisione,acc=account();
    return Stato.atomico(()=>{Stato.salva(c,true);}).then(()=>{if(n===revisione)pendente=undefined;},e=>{if(n===revisione){pendente={id:c.id,account:acc};Stato.notifica();}throw e;});
  }
  function riprova(): Promise<void> {
    if(!pendente)return Promise.resolve();if(pendente.account!==account())return Promise.reject(Error('Account cambiato: riapri la sessione.'));
    const r=Stato.prendi<SessioneRec>(pendente.id);if(!r)return Promise.reject(Error('Sessione non disponibile.'));
    const n=++revisione;
    return Stato.atomico(()=>{Stato.salva({...r},true);}).then(()=>{if(n===revisione)pendente=undefined;});
  }
  const candidati=()=>{const f=fattori();return perAmbito(oggi(), leggi()?.ambito).map(c=>({...c,min:Math.max(1,Math.round(c.min*(f[c.metodo] || 1)))}));};
  const segnaFatto=(i:number)=>cambia(s=>SessioneStudio.fatto(s,i,Date.now()));
  function inizia(i:number):Promise<void>{const s=leggi();if(s){if(!Timer.attivo())Timer.avvia({titolo:'Studia ora',sessioneOra:s.id,durata:Math.min(Timer.durate().studio,s.voci.filter(v=>!v.fatto&&!v.esclusa&&v.tipo!=='pausa').reduce((n,v)=>n+v.min,0)||1)});Timer.impostaPausa(false,s.id);}return cambia(s=>SessioneStudio.inizia(s,i,Date.now()));}
  function pausa():Promise<void>{const s=leggi();if(s)Timer.impostaPausa(true,s.id);return cambia(s=>SessioneStudio.pausa(s,Date.now()));}
  function riprendi():Promise<void>{const s=leggi();if(s){if(!Timer.attivo())Timer.avvia({titolo:'Studia ora',sessioneOra:s.id});Timer.impostaPausa(false,s.id);}return cambia(s=>SessioneStudio.riprendi(s,Date.now()));}
  function daTimer(id:string,pausa:boolean,fase?:'studio'|'pausa'):Promise<void>{const s=leggi();if(s?.id!==id)return Promise.resolve();const p=pausa || fase==='pausa'&&s.voci[s.attiva ?? -1]?.tipo!=='pausa';return cambia(s=>p?SessioneStudio.pausa(s,Date.now()):SessioneStudio.riprendi(s,Date.now())).catch(e=>console.warn('Pausa sessione non salvata',e));}
  function finePausaTimer(id:string):Promise<void>{const s=leggi();if(s?.id!==id || s.attiva===undefined || s.voci[s.attiva]?.tipo!=='pausa')return Promise.resolve();return segnaFatto(s.attiva).catch(e=>console.warn('Fine pausa non salvata',e));}
  function annotaRichiamo(id:string,chiave:string,testo:string):Promise<void>{const s=leggi();if(s?.id!==id || !s.voci.some(v=>v.tipo==='richiamo'&&SessioneStudio.chiave(v)===chiave&&!v.fatto))return Promise.reject(Error('Attività cambiata: riapri il richiamo.'));return cambia(s=>({...s,voci:s.voci.map(v=>SessioneStudio.chiave(v)===chiave?{...v,richiamo:testo}:v)}));}
  function chiudi():Promise<void>{const s=leggi(),p=cambia(s=>SessioneStudio.chiudi(s,Date.now()));if(s)Timer.fermaSessione(s.id);return p;}
  function riduci(min:number,cand=candidati(),pref?:PrefMetodi):Promise<void>{const s=leggi(),p=cambia(s=>SessioneStudio.riduci(pref ? {...s,pref} : s,min,cand,Date.now()));if(s){Timer.impostaPausa(true,s.id);Timer.riduciSessione(s.id,min);}return p;}
  const escludi=(i:number,motivo:string)=>cambia(s=>SessioneStudio.escludi(s,i,motivo,Date.now()));
  const sostituisci=(i:number,c:CandidatoS)=>cambia(s=>SessioneStudio.sostituisci(s,i,c,Date.now()));
  return { componi, proposta, istantanea, avvia, leggi, segnaFatto, inizia, chiudi, prefGlobali, carteAuto, pausa, riprendi, daTimer, finePausaTimer,
    annotaRichiamo, riduci, escludi, sostituisci, candidati, fattori, riprova, daRitentare:()=>!!pendente && pendente.account===account() };
})();

/** Esegue una voce: apre il quiz giusto (ripasso, scheda, errore) o la prova a freddo. */
function eseguiVoce(v: VoceSessione): void {
  if(v.tipo==='pausa'){const s=sessioneAperta();if(s)Timer.avviaPausa(s.id,v.min);avviso(v.sotto);return;}
  if(v.tipo==='richiamo'){void caricaControlliSessione().then(()=>SessioneStudioUI.richiamo(v)).catch(e=>avviso(String(e)));return;}
  const qs=v.quizSessione?Stato.prendi<SessioneQuizRec>(v.quizSessione):undefined;
  if(qs && !qs.stato.finito && qs.scheda.id===v.id && qs.dispositivo===Privacy.idDispositivo()) {
    void caricaChunk('quiz-sessione.js',()=>typeof SessioneQuiz!=='undefined').then(()=>SessioneQuiz.riprendi(qs.id)).catch(e=>avviso('Ripresa non disponibile: '+String(e)));return;
  }
  if (v.tipo === 'freddo' && v.k) {
    const k = v.k, p = Studio.trovaSotto(k) ? null : Studio.pkPiani().find(x => x.giorni.some(g => g.voci.some(y => y.k === k)));
    if (p) void freddoPiano(p, p.giorni.flatMap(g => g.voci).find(y => y.k === k)!); else avviaProvaAFreddo(k); return; }
  if (v.tipo === 'carte') {
    const ids = v.ids && new Set(v.ids), coda = ids && Carte.coda().filter(x => ids.has(x.c.id));
    avviaCarte(undefined, 'Flashcard', { coda, fine: Date.now() + v.min * 60000 }); return;
  }
  if (v.tipo === 'quiz') { QuizRifare.avvia(undefined, v.ids); return; }
  if (v.tipo === 'concetti' && v.id) { VerificaConcetti.avvia(v.id, v.con || []); return; }
  if (v.tipo === 'piano' && v.id) { apriPianoDi(v.id); return; }
  if (v.tipo === 'appunto' && v.id) { const a = Stato.prendi<Appunto>(v.id); if (a) { apriCornell(a, true); return; } }
  if (v.id) { const t = trovaScheda(v.id); if (t) { apriScheda(t.pk, t.m, t.micro, t.s, v.tipo === 'ripasso' || v.tipo === 'errore'); return; } }
  avviso(v.sotto, 8000);
}

const StudiaOraUI = (() => {
  /** La sessione consigliata adesso: la durata più corta (25/50/90) che contiene tutto il dovuto, e una riga di riassunto. */
  function adesso(giorno = oggi()): { minuti: number; riassunto: string; prova?: VoceOggi } {
    // 26/12 (6g.1.bt): la prima simulazione, verifica o revisione del piano ancora da fare viene prima di tutto (una sola, anche se oggi sono tre)
    const px = stessoGiorno(giorno, oggi()) ? studioDiOggi().find(x => x.prova && x.fatto === false) : undefined;
    const lavoro = (vv: VoceSessione[]) => vv.filter(v => v.tipo !== 'pausa' && v.tipo !== 'richiamo');
    const tutto = lavoro(StudiaOra.componi(90, giorno)), serve = tutto.reduce((s, v) => s + v.min, 0);
    if (!tutto.length && !px) return { minuti: 0, riassunto: 'Niente in scadenza: buon momento per avanzare o per una pausa vera.' };
    const minuti = [25, 50, 90].find(m => Math.ceil(serve / 0.9) + 5 <= m) || 90, voci = lavoro(StudiaOra.componi(minuti, giorno));
    // U-142: «Poi» = solo le voci DOPO la prima, un pezzo per tipo nell'ordine della sessione, sempre col numero
    const prima = px ? undefined : voci[0], resto = px ? voci : voci.slice(1), argomento = prima?.k ? Studio.trovaSotto(prima.k)?.sub.titolo : undefined;
    const nc = Carte.conta(), et = (v?: VoceSessione) => v?.k ? Studio.etichetta(v.k) : '', conArg = resto.some(v => v.tipo === 'scheda') ? 'scheda' : 'freddo';
    const NOMI: Partial<Record<VoceSessione['tipo'], string>> = { ripasso: 'ripasso|ripassi', carte: 'carta|carte', quiz: 'quiz da rifare|quiz da rifare', appunto: 'appunto|appunti',
      concetti: 'verifica di concetti|verifiche di concetti', piano: 'ripasso del piano|ripassi del piano', freddo: 'prova a freddo|prove a freddo', scheda: 'scheda da studiare|schede da studiare', errore: 'scheda da rifare|schede da rifare' };
    const pezzi = [...new Set(resto.map(v => v.tipo))].filter(t => NOMI[t]).map(t => {
      const n = t === 'carte' ? nc.ripasso + nc.nuove : t === 'quiz' ? Math.min(QuizRifare.conta(ymd(giorno)), QuizRifare.MAX) : resto.filter(v => v.tipo === t).length;
      const altri = t === conArg ?[...new Set(resto.filter(v => v.tipo === 'scheda' || v.tipo === 'freddo').map(et))].filter(e => e && e !== et(prima)) : [];
      return n + ' ' + NOMI[t]!.split('|')[n === 1 ? 0 : 1] + (altri.length ? ' (' + altri.slice(0, 2).join(', ') + (altri.length > 2 ? '…' : '') + ')' : '');
    });
    const poi = pezzi.length ? '. Poi: ' + pezzi.join(' + ') : '';
    if (px) {
      const rev = eRevisione(px.v), m = px.v.min || (rev ? 0 : Simulazioni.minutiPredefiniti()), mat = materiaProva(px.p);
      return { minuti: m, prova: px, riassunto: (rev ? 'Revisione degli errori' : /^VER/.test(px.v.k) ? 'Verifica' : 'Simulazione') + (mat ? ' di ' + mat : ' del piano «' + px.p.titolo + '»') + (m ? ', ' + plurale(m, 'minuto', 'minuti') : '') + (poi && poi + '.' || '.') };
    }
    return { minuti, riassunto: prima!.titolo + (argomento ? ' · ' + argomento : '') + ' · ' + (prima!.motivo || 'attività prevista') + poi };
  }
  /** «Inizia» di Oggi: riprende la sessione aperta o avvia quella consigliata. */
  function studia(sceltaSeVuoto = false): void {
    if (StudiaOra.leggi()) { sessione(); return; }
    const a = adesso(); if (a.prova) { avviaProva(a.prova.p, a.prova.v); return; }
    if (!a.minuti) { if (sceltaSeVuoto) scegli(); else Timer.avvia({ titolo: 'Studio libero' }); return; }
    StudiaOra.avvia(a.minuti); setTimeout(sessione, 50);
  }

  function scegli(): void { caricaControlliSessione().then(()=>SessioneStudioUI.scegli(),e=>avviso('Sessione non disponibile: '+String(e))); }
  function preferenze(): void { caricaControlliSessione().then(()=>SessioneStudioUI.preferenze(),e=>avviso('Preferenze non disponibili: '+String(e))); }
  function sessione(): void { caricaControlliSessione().then(()=>SessioneStudioUI.apri(),e=>avviso('Sessione non disponibile: '+String(e))); }

  return { adesso, studia, scegli, sessione, preferenze };
})();
