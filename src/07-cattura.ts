// 07-cattura.ts — Lettura automatica del risultato dei quiz HTML (F3 ridotta, tattica T12).
//
// I file dei quiz su Drive NON vengono mai modificati: quando l'app apre un quiz, aggiunge alla copia
// scaricata (solo in memoria, nell'iframe) un piccolo "osservatore" che guarda la schermata finale del
// motore dei quiz e manda all'app: percentuale, giuste/totale, righe "Per tipo di domanda", punto debole
// e se era "Rifai solo gli errori".
//
// Decisioni dell'utente (11/11): salvataggio automatico con avviso "tocca per annullare" (8 s);
// "Rifai solo gli errori" NON cambia il punteggio: si annota nella nota della scheda.
//
// Selettori del motore dei quiz (schermata finale): .score .big ("12 / 16"), .score .pct ("75% di
// risposte corrette"), .lvrow (tipo, barra, "ok/tot"), .weak ("Punto debole: …"), .stat durante il
// quiz ("Domanda 1 di 3 · ripasso errori"). Se un quiz ha un formato diverso, non succede nulla:
// il punteggio si scrive a mano come prima.

interface RisultatoQuiz { domandeSvolte?: string[]; imc: 'quiz-risultato'; pct: number; giuste: number | null; totale: number | null; livelli: [string, number, number][]; debole: string | null; errori: boolean;
  tentativo?: string; completo?: boolean;
  sbagliate?: [string, string, string][];   // v0.16: [domanda, risposta corretta, spiegazione] dalla sezione «Da rivedere»
  /** blocco 5: solo dal quiz nell'app — con caso della matrice e distrattore scelto. Blocco 6: TUTTE le risposte (padronanza per concetto). */
  dettagli?: EsitoQ[];
  /** blocco 6: argomenti della scheda (campo `focus` della banca = lista chiusa dei concetti) e titolo per il ripiego. */
  focus?: string; titoloScheda?: string;
  /** F1/F2 (S9): mini-verifica dei concetti (VerificaConcetti): aggiorna la padronanza, non il punteggio della scheda. */
  verifica?: boolean; /** 16/12 intervento 9: la lezione con Wind si registra come «Lezione gg/mm», non «Verifica concetti» */ origine?: 'lezione';
  /** fase 9 (27/11): una parte del quiz misto di ComponiQuiz (il riquadro «Consolida» non si mostra: le schede sono più d'una). */
  misto?: boolean;
  /** quiz misto già consegnato una volta (errori rifatti, «Rifai tutto»): non entra nello storico delle simulazioni. */
  rifatto?: boolean;
}
interface EsitoQ { id: string; q: string; giusta: string; spieg?: string; ok: boolean; caso?: CasoN; scelta?: string; perche?: string; consultataFonte?: boolean;
  /** blocco 6: concetto scelto dall'AI (DomB.concetto) e concetto assegnato nel chunk (Concetti.assegna). */
  concetto?: string; con?: { chiave: string; etichetta: string; ripiego: boolean }; }

const Cattura = (() => {
  const SPIA = '<script>(function(){var retry=false,inviato=null;function leggi(){try{'
    + 'var st=document.querySelector(".stat");if(st&&/Domanda\\s+1\\s+di/.test(st.textContent)){retry=/ripasso errori/i.test(st.textContent)}'
    + 'var pc=document.querySelector(".score .pct");if(!pc){inviato=null;return}'
    + 'var m=/(\\d+)\\s*%/.exec(pc.textContent);if(!m)return;'
    + 'var big=document.querySelector(".score .big"),gm=big?/(\\d+)\\s*\\/\\s*(\\d+)/.exec(big.textContent):null;'
    + 'var liv=[].map.call(document.querySelectorAll(".lvrow"),function(r){var s=r.querySelector("span"),n=/(\\d+)\\s*\\/\\s*(\\d+)\\s*$/.exec(r.textContent.trim());return[s?s.textContent.trim():"",n?+n[1]:0,n?+n[2]:0]});'
    + 'var deb=null;[].forEach.call(document.querySelectorAll(".weak"),function(w){var t=w.textContent;if(/Punto debole:/.test(t))deb=t.replace(/^[\\s\\S]*Punto debole:\\s*/,"").replace(/\\s*\\([\\s\\S]*$/,"").trim()});'
    + 'var sb=[];var rv=document.querySelector(".review");if(rv)[].forEach.call(rv.querySelectorAll("details"),function(d){var su=d.querySelector("summary"),ps=d.querySelectorAll(".inner p"),giu="",sp="";[].forEach.call(ps,function(p){var b=p.querySelector("b.r");if(b)giu=p.textContent.replace(/^\\s*Risposta corretta:\\s*/,"").trim();else if(!p.classList.contains("pair")&&!sp)sp=p.textContent.trim()});if(su)sb.push([su.textContent.trim().slice(0,400),giu.slice(0,200),sp.slice(0,400)])});'
    + 'var firma=m[1]+"|"+(gm?gm[0]:"")+"|"+retry;if(firma===inviato)return;inviato=firma;'
    + 'parent.postMessage({imc:"quiz-risultato",pct:+m[1],giuste:gm?+gm[1]:null,totale:gm?+gm[2]:null,livelli:liv,debole:deb,errori:retry,sbagliate:sb},"*")'
    + '}catch(e){}}new MutationObserver(leggi).observe(document.documentElement,{childList:true,subtree:true,characterData:true})})();<\/script>';

  /** Aggiunge l'osservatore alla copia del quiz (in fondo al body). */
  function inietta(html: string): string { return /<\/body>/i.test(html) ? html.replace(/<\/body>(?![\s\S]*<\/body>)/i, SPIA + '</body>') : html + SPIA; }

  interface Contesto { frame: HTMLIFrameElement; schedaId: string; titolo: string; cb?: (d: RisultatoQuiz) => void; }
  let ctx: Contesto | null = null;
  let ascolto = false;

  function osserva(frame: HTMLIFrameElement, schedaId: string, titolo: string, cb?: (d: RisultatoQuiz) => void): void {
    ctx = { frame, schedaId, titolo, cb };
    if (!ascolto) { window.addEventListener('message', ricevi); ascolto = true; }
  }

  function ricevi(e: MessageEvent): void {
    const d = e.data as RisultatoQuiz;
    if (!d || d.imc !== 'quiz-risultato' || !ctx || e.source !== ctx.frame.contentWindow) return;
    const r = pulisci(d);
    if (!r) return;
    if (ctx.cb) ctx.cb(r); else salva(ctx.schedaId, r);
  }

  /** U-002: dal quiz in sandbox passano solo i campi che la SPIA invia, con tipi e lunghezze controllati (il contenuto è HTML di terzi). */
  function pulisci(d: any): RisultatoQuiz | null {
    if (typeof d.pct !== 'number' || !isFinite(d.pct) || d.pct < 0 || d.pct > 100) return null;
    const str = (x: unknown, n: number) => typeof x === 'string' ? x.slice(0, n) : '';
    const num = (x: unknown) => typeof x === 'number' && isFinite(x) && x >= 0 && x <= 100000 ? Math.round(x) : null;
    const lista = (x: unknown, n: number) => Array.isArray(x) ? x.slice(0, n) : [];
    return { imc: 'quiz-risultato', pct: Math.round(d.pct), giuste: num(d.giuste), totale: num(d.totale), errori: d.errori === true,
      debole: typeof d.debole === 'string' ? d.debole.slice(0, 200) : null,
      livelli: lista(d.livelli, 20).filter(Array.isArray).map((l: any[]) => [str(l[0], 80), num(l[1]) || 0, num(l[2]) || 0] as [string, number, number]),
      sbagliate: lista(d.sbagliate, 200).filter(Array.isArray).map((x: any[]) => [str(x[0], 400), str(x[1], 200), str(x[2], 400)] as [string, string, string]).filter(x => x[0]) };
  }

  /** Salva il risultato; restituisce la funzione per annullare. */
  /** muto (fase 9): niente avviso, lo dà il chiamante (quiz misto: uno solo per tutte le schede). */
  function salva(id: string, d: RisultatoQuiz, ritiraRisposte?: () => void, muto?: boolean): () => void {
    const chiave = d.tentativo ? 'qes-' + d.tentativo + '-' + id : '';
    if (chiave && Stato.prendi<Rec>(chiave)) return () => { console.info('Esito quiz già registrato'); };
    const consolida = d.verifica ? !!d.dettagli : !d.errori && !!(d.dettagli || (imp().carteAuto === 'auto' && d.sbagliate?.length));
    if (chiave) Stato.salva({ id: chiave, type: 'quizesito', updatedAt: 0,
      ...(consolida ? { scheda: id, risultato: JSON.parse(JSON.stringify(d)), dispositivo: Privacy.idDispositivo() } : {}) }, true);
    const account = localStorage.getItem('imc-email');
    const ancoraValido = () => account === localStorage.getItem('imc-email') && (!chiave || !!Stato.prendi<Rec>(chiave));
    const oggiK = ymd(new Date());
    const p0 = Studio.prog(id), primaProg = p0 ? JSON.parse(JSON.stringify(p0)) : null;
    const t = trovaScheda(id), idMem = t ? 'mem-sub-' + t.k : '';
    const m0 = idMem ? Stato.prendi<Rec>(idMem) : undefined, primaMem = m0 ? JSON.parse(JSON.stringify(m0)) : null;
    const quanto = d.giuste != null && d.totale != null ? d.giuste + '/' + d.totale : d.pct + '%';
    const annullaDom = typeof Domande !== 'undefined' ? Domande.registra(id, t ? Studio.etichetta(t.k) + ' ' + t.micro + ' · ' + t.s.titolo : id, d) : () => true; // v0.16
    const dopo: (() => unknown)[] = [];   // blocco 5: annulli aggiunti dal foglio «Fine quiz» (carte create in automatico)
    let testo: string;
    const assistite = d.dettagli?.some(e => e.consultataFonte);
    if (assistite) {
      const riga = 'Esercizio con consultazione del libro ' + oggiK + ': ' + quanto + '. Il punteggio della scheda non cambia.';
      Studio.segna(id, { ...(d.verifica || d.errori ? {} : { fatta: true, data: oggiK }), nota: (p0?.nota ? p0.nota + '\n' : '') + riga }, false);
      if (d.dettagli) caricaMotoreStudio().then(() => { if (ancoraValido()) return FineQuizUI.dopo(id, d, f => { dopo.push(f); }); }).catch(e => console.warn('esercizio assistito', e));
      testo = riga;
    } else if (d.verifica) {
      const riga = (d.origine === 'lezione' ? 'Lezione ' : 'Verifica concetti ') + oggiK.slice(8, 10) + '/' + oggiK.slice(5, 7) + ': ' + quanto;
      Studio.segna(id, { nota: ((p0 && p0.nota) ? p0.nota + '\n' : '') + riga });
      if (d.dettagli) caricaMotoreStudio().then(() => { if (ancoraValido()) return FineQuizUI.dopo(id, d, f => { dopo.push(f); }); }).catch(e => console.warn('verifica concetti', e));
      testo = '🧩 ' + riga + ' (padronanza aggiornata, il punteggio della scheda non cambia)';
    } else if (d.errori) {
      const riga = 'Errori rifatti ' + oggiK.slice(8, 10) + '/' + oggiK.slice(5, 7) + ': ' + quanto;
      Studio.segna(id, { nota: ((p0 && p0.nota) ? p0.nota + '\n' : '') + riga });
      testo = '📝 ' + riga + ' (annotato, il punteggio non cambia)';
    } else {
      Studio.segna(id, { fatta: true, data: oggiK, punteggio: d.pct, deboli: d.livelli && d.livelli.length ? d.livelli : undefined } as Partial<Progresso>);
      if (d.dettagli || (imp().carteAuto === 'auto' && d.sbagliate && d.sbagliate.length)) caricaMotoreStudio().then(() => {
        if (ancoraValido()) return FineQuizUI.dopo(id, d, f => { dopo.push(f); });
      }).catch(e => console.warn('fine quiz', e));
      testo = '✅ Salvato ' + d.pct + '% (' + quanto + ')' + (typeof Freddo !== 'undefined' ? Freddo.confronto(id, d.pct) : '') + (d.debole ? ' · punto debole: ' + d.debole : '');
    }
    const com = ['prog-' + id, idMem].map(x => { const r = Stato.prendi<Rec>(x); return r && copiaDi(r); });
    let ritirato = false;
    const annulla = () => {
      if (ritirato) return;
      ritirato = true;
      if (chiave) Stato.elimina(chiave);
      ritiraRisposte?.();
      // 25/12: ciò che intanto è cambiato su un altro dispositivo resta com'è, e lo si dice
      const si = [annullaDom(), ...dopo.map(f => f()), disfaRec('prog-' + id, primaProg, com[0], true, false), !idMem || disfaRec(idMem, primaMem, com[1], false, false)];
      if (!muto) { if (si.includes(false)) annullatoTranne(); else avviso('Annullato: risultato non salvato.'); }
    };
    if (!muto) avviso(testo + ' · tocca per annullare', 8000, annulla);
    return annulla;
  }

  /** Il risultato porta il lavoro pendente nella stessa transazione del checkpoint. */
  interface EsitoPendente extends Rec { risultato: RisultatoQuiz; scheda: string; dispositivo: string; }
  const pendenti = () => Stato.tutti<EsitoPendente>('quizesito').filter(r => r.risultato && r.dispositivo === Privacy.idDispositivo()
    && !Stato.prendi<Rec>('qfine-' + r.risultato.tentativo + '-' + r.scheda));
  async function riprendiConsolidamenti(): Promise<void> {
    if (!pendenti().length || !navigator.locks) return;
    const account = localStorage.getItem('imc-email') || '';
    try {
      await navigator.locks.request('imc-quiz-attivo-' + account, { ifAvailable: true }, async lock => {
        if (!lock) return;
        // Un'altra finestra può aver concluso il lavoro dopo il caricamento di Stato (DB.apri riusa la connessione già aperta).
        const dati = await DB.apri();
        if ((localStorage.getItem('imc-email') || '') !== account) return;
        Stato.unisci(dati, 'unisci', true);
        await caricaMotoreStudio();
        if ((localStorage.getItem('imc-email') || '') !== account) return;
        for (const r of pendenti()) await FineQuizUI.dopo(r.scheda, JSON.parse(JSON.stringify(r.risultato)), () => { /* recupero senza toast di annullo */ }, true);
      });
    } catch (e) { console.warn('Consolidamento quiz rimandato', e); }
  }
  return { inietta, osserva, salva, riprendiConsolidamenti, SPIA };
})();
