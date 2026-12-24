// 07-coda.ts — v0.59 «Coda unica» (CodaRipasso).
//
// Le 5 cose da ripassare (sotto-step, flashcard, quiz da rifare, appunti, ripassi del piano L1–L4) avevano 5 elenchi
// separati e 3 riquadri in Oggi. Qui diventano una coda sola, ordinata per rischio di oblio × vicinanza dell'esame.
// Ogni sorgente è un adapter che chiama la funzione che già decideva cosa è dovuto: la coda SOLO LEGGE, non scrive
// nessuno stato (le date di ripasso le scrivono, come prima, quiz, visore carte, Cornell e Ripassi.registra).
// Studia ora compone la sessione da qui; Oggi mostra un solo riquadro «🧠 Ripassa (N)» (U6).

type SorgenteCoda = 'step' | 'carte' | 'quiz' | 'appunti' | 'piano' | 'concetti' | 'pagine';
interface ElemCoda {
  sorgente: SorgenteCoda; id: string; titolo: string; sotto: string;
  /** Quante cose conta in «Ripassa (N)» (carte e quiz sono raggruppati in un elemento). */
  n: number; min: number; /** minuti per farle tutte, se la voce ne propone 15 alla volta */ tutti?: number; rischio: number; priorita: number;
  materia?: string; k?: string; ids?: string[];
  /** Voce già pronta per Studia ora. */
  voce: VoceSessione; apri: () => void;
}

const CodaRipasso = (() => {
  const ORDINE: SorgenteCoda[] = ['step', 'carte', 'quiz', 'appunti', 'piano', 'pagine', 'concetti'];   // a parità di priorità, l'ordine di prima
  const MIN = 10;
  const giornoData = (g: string) => new Date(g + 'T12:00');
  // fusione F5b (intervento 8): rischio dalla memoria FSRS di ciascun elemento, non più dalla sola ritenzione desiderata
  const giorniDa = (a: string, g: string) => Math.max(0, (daDt(g).getTime() - daDt(a).getTime()) / 864e5);
  const recupera = (m: { s?: number; ultimo?: string } | undefined, g: string) => m && m.ultimo && m.s ? Fsrs.recuperabilita(giorniDa(m.ultimo, g), m.s) : 1;
  /** Sotto-passo di una carta: dalla scheda d'origine o risalendo i mazzi fino a uno legato a un sotto-passo. */
  function subCarta(c: Carta): { k?: string; radice: string } {
    const t = c.origine?.scheda && !c.origine.scheda.startsWith('sim:') ? trovaScheda(c.origine.scheda) : null;
    if (t) return { k: t.k, radice: c.mazzo };
    let id: string | undefined = c.mazzo, radice = c.mazzo; const visti = new Set<string>();
    while (id && !visti.has(id)) { visti.add(id); const mz: Mazzo | undefined = Stato.prendi<Mazzo>(id); if (mz?.sub) return { k: mz.sub, radice }; radice = id; id = mz?.padre; }
    return { radice };
  }

  function step(g: string): ElemCoda[] {
    const out: ElemCoda[] = [];
    for (const x of Ripassi.delGiorno(g).oggi) {
      const sc = Ripassi.schedaDaProporre(x.k); if (!sc) continue;
      const t = trovaScheda(sc.id), sub = Studio.trovaSotto(x.k), pc = x.esposto ? 'primo controllo' : Fsrs.parola(x.r);   // blocco 3: esposto = mai verificato
      out.push({ sorgente: 'step', id: 'step:' + x.k, k: x.k, materia: materiaDi(x.k), n: 1, min: MIN, rischio: 1 - x.r, priorita: 0,
        titolo: Studio.etichetta(x.k) + (sub ? ' · ' + sub.sub.titolo : ''),
        sotto: 'Rifai: ' + (t ? t.micro + ' ' + t.s.titolo + ' (' + t.s.k + '/' + t.s.n + ')' : sc.titolo) + ' · ' + pc,
        voce: { tipo: 'ripasso', titolo: '🧠 Ripasso ' + Studio.etichetta(x.k), sotto: 'Rifai: ' + sc.titolo + ' · ' + pc, min: MIN, k: x.k, id: sc.id },
        apri: () => { const s = trovaScheda(sc.id); if (s) apriScheda(s.pk, s.m, s.micro, s.s, true); } });
    }
    return out;
  }
  /** Flashcard raggruppate per sotto-passo (o mazzo radice), con il ricordo più basso del gruppo. */
  function carte(g: string): ElemCoda[] {
    if (!Carte.mazzi().length) return [];
    const gruppi = new Map<string, { k?: string; nome: string; voci: VoceCarta[]; rMin: number; scadute: number }>();
    for (const x of Carte.coda(undefined, g)) {
      const sc = subCarta(x.c), chiave = sc.k ? 'k:' + sc.k : 'm:' + sc.radice;
      const gr = gruppi.get(chiave) || { k: sc.k, nome: sc.k ? Studio.etichetta(sc.k) : (Stato.prendi<Mazzo>(sc.radice)?.nome || 'Flashcard'), voci: [], rMin: 1, scadute: 0 };
      const m = Carte.mem(x); gr.voci.push(x); if (m) { gr.scadute++; gr.rMin = Math.min(gr.rMin, recupera({ s: Carte.forza(m.s), ultimo: m.ultimo }, g)); }
      gruppi.set(chiave, gr);
    }
    const out: ElemCoda[] = [];
    gruppi.forEach((gr, chiave) => {
      const n = gr.voci.length, nuove = n - gr.scadute, tutti = Math.max(2, Math.ceil(n * 0.2)), min = Math.min(15, tutti), voci = gr.voci, ids = [...new Set(voci.map(x => x.c.id))];
      // 22/12: il ricordo è quello della carta più debole (Progressi mostra la media della materia): con più carte lo dice
      const sotto = [gr.scadute ? gr.scadute + ' da ripassare' : '', nuove ? nuove + ' nuove' : ''].filter(Boolean).join(' + ')
        + (gr.scadute ? ' · ' + (gr.scadute > 1 ? 'ricordo più basso: ' + Fsrs.fascia(gr.rMin) + (gr.rMin < Fsrs.RISCHIO ? ', a rischio' : '') : Fsrs.parola(gr.rMin)) : ''), titolo = '🃏 Flashcard · ' + gr.nome + ' (' + n + ')';
      out.push({ sorgente: 'carte', id: 'carte:' + chiave, k: gr.k, materia: gr.k ? materiaDi(gr.k) : undefined, ids, n, min, tutti, rischio: gr.scadute ? 1 - gr.rMin : 0.05, priorita: 0,
        titolo, sotto, voce: { tipo: 'carte', titolo, sotto, min, ids, k: gr.k }, apri: () => avviaCarte(undefined, titolo.replace(/^🃏 /, ''), { coda: voci.slice() }) });
    });
    return out;
  }
  function quiz(g: string): ElemCoda[] {
    const d = QuizRifare.dovute(g); if (!d.length) return [];
    const ill = d.some(s => !!(s.neuro && s.neuro.tag && s.neuro.tag.includes('illusione_competenza')));
    const sotto = (d.length > QuizRifare.MAX ? 'Le ' + QuizRifare.MAX + ' più urgenti' : 'Le domande scadute') + ', prima le illusioni di competenza';
    const min = Math.max(3, QuizRifare.minuti(d.length));
    const rMin = Math.min(...d.map(x => { const n = x.neuro!; return n.s && n.ultimo ? recupera(n, g) : n.iv > 0 ? Fsrs.recuperabilita(giorniDa(ymd(piuGiorni(daDt(n.due), -Math.round(n.iv))), g), Math.max(0.5, n.iv)) : Ripassi.ritenzione(g); }));   // senza memoria: alla scadenza FSRS il ricordo vale la ritenzione desiderata
    return [{ sorgente: 'quiz', id: 'quiz', ids: d.map(s => s.id), n: d.length, min, rischio: Math.max(ill ? 0.5 : 0, 1 - rMin), priorita: 0,
      titolo: '🎯 Quiz da rifare (' + d.length + ')', sotto, voce: { tipo: 'quiz', titolo: '🎯 Quiz da rifare (' + d.length + ')', sotto, min }, apri: () => { QuizRifare.avvia(); } }];
  }
  /** U-092: gli appunti hanno lo stesso tetto giornaliero dei ripassi (`ripassoMinuti`, 4 min l'uno), prima i più vecchi; gli altri restano dovuti e tornano nei giorni dopo. */
  const MIN_AP = 4, nato = (a: Appunto) => a.creato || ymd(new Date(a.updatedAt || 0));
  const appuntiAlGiorno = () => Math.max(1, Math.floor((imp().ripassoMinuti || 30) / MIN_AP));
  const appuntiInAttesa = () => Math.max(0, Appunti.appuntiDaRipassare().length - appuntiAlGiorno());
  function appunti(g: string): ElemCoda[] {
    return Appunti.appuntiDaRipassare().sort((a, b) => nato(a).localeCompare(nato(b))).slice(0, appuntiAlGiorno()).map(a => {
      const sotto = 'Copri e ricorda · ' + plurale(Appunti.daRipassare(a).length, 'sezione', 'sezioni');
      const rs = Appunti.daRipassare(a, g).map(x => { const m = Stato.prendi<Memoria>(Appunti.idMemS(a, x.id)); return m ? recupera(m, g) : Ripassi.ritenzione(g); });
      return { sorgente: 'appunti' as SorgenteCoda, id: a.id, k: a.sub, materia: a.sub ? materiaDi(a.sub) : undefined, n: 1, min: MIN_AP, rischio: 1 - Math.min(1, ...rs), priorita: 0,
        titolo: '🧠 ' + a.titolo, sotto, voce: { tipo: 'appunto' as VoceSessione['tipo'], titolo: '🧠 ' + a.titolo, sotto, min: MIN_AP, id: a.id }, apri: () => apriCornell(a, true) };
    });
  }
  function piano(g: string): ElemCoda[] {
    return Studio.vociDelGiorno(giornoData(g)).filter(x => x.v.isRipassoFSRS && !Studio.stepFatto(x.v.k, x.p)).map(x => {
      const min = x.v.min || MIN, pid = x.p.id;
      return { sorgente: 'piano' as SorgenteCoda, id: 'piano:' + pid + ':' + x.v.k, k: x.v.k, materia: materiaDi(x.v.k) || undefined, n: 1, min, rischio: 1 - Ripassi.ritenzione(g), priorita: 0,
        titolo: x.v.t, sotto: x.p.titolo || 'Piano', voce: { tipo: 'piano' as VoceSessione['tipo'], titolo: x.v.t, sotto: (x.p.titolo || 'Piano') + ' · ancoraggio FSRS', min, k: x.v.k, id: pid },
        apri: () => apriPianoDi(pid) };
    });
  }
  /** F2 (S9): concetti con la verifica scaduta (record 'con:', mai il ripiego), una mini-verifica per scheda: fino a 3 concetti × 3 domande. */
  function concetti(g: string): ElemCoda[] {
    const per = new Map<string, { et: string[]; r: number }>();
    for (const m of Stato.tutti<Memoria & { sk?: string; etichetta?: string; ripiego?: boolean }>('memoria').filter(m => !m.deleted && String(m.er || '').startsWith('con:') && !m.ripiego && m.sk && m.etichetta && Ripassi.dovuta(m, m.due, g) && m.ultimo)
      .sort((a, b) => a.due < b.due ? -1 : a.due > b.due ? 1 : 0)) {
      const x = per.get(m.sk!) || { et: [], r: 1 }; if (x.et.length >= 3) continue;
      x.et.push(m.etichetta!); x.r = Math.min(x.r, Fsrs.recuperabilita(Math.max(0, (daDt(g).getTime() - daDt(m.ultimo!).getTime()) / 864e5), m.s)); per.set(m.sk!, x);
    }
    const out: ElemCoda[] = [];
    per.forEach((x, sk) => {
      const t = trovaScheda(sk); if (!t) return;
      const min = 3 * x.et.length, sotto = x.et.join(' · ') + ' · ' + Fsrs.parola(x.r);
      out.push({ sorgente: 'concetti', id: 'conc:' + sk, k: t.k, materia: materiaDi(t.k), n: x.et.length, min, rischio: 1 - x.r, priorita: 0,
        titolo: '🧩 Verifica concetti · ' + Studio.etichetta(t.k), sotto,
        voce: { tipo: 'concetti', titolo: '🧩 Verifica concetti · ' + Studio.etichetta(t.k), sotto, min, k: t.k, id: sk, con: x.et },
        apri: () => conMotoreStudio(() => VerificaConcetti.avvia(sk, x.et)) });
    });
    return out;
  }
  /** Fusione F5b (intervento 9): «A memoria» delle pagine di una scheda (record 'pag:', chunk rituali.js). */
  function pagine(g: string): ElemCoda[] {
    return Stato.tutti<Memoria>('memoria').filter(m => !m.deleted && m.er.startsWith('pag:') && Ripassi.dovuta(m, m.due, g) && m.ultimo !== g).flatMap(m => {
      const id = m.er.slice(4), t = trovaScheda(id); if (!t) return [];
      const r = recupera(m, g), titolo = '✍️ A memoria · ' + Studio.etichetta(t.k), sotto = t.s.titolo + ' · ' + pagTesto(Studio.intervalli(Studio.pagineSet(t.s.pagine))) + ' · ' + Fsrs.parola(r);
      return [{ sorgente: 'pagine' as SorgenteCoda, id: 'pag:' + id, k: t.k, materia: materiaDi(t.k), n: 1, min: 3, rischio: 1 - r, priorita: 0,
        titolo, sotto, voce: { tipo: 'richiamo' as VoceSessione['tipo'], titolo, sotto, min: 3, k: t.k, id }, apri: () => conRituali(R => R.memoria(id)) }];
    });
  }
  const ADAPTER: Record<SorgenteCoda, (g: string) => ElemCoda[]> = { step, carte, quiz, appunti, piano, concetti, pagine };

  /** 0..1: quanto è vicino l'esame (della materia, se c'è; un esame senza materie vale per tutte). */
  function vicinanza(materia: string | undefined, g: string): number {
    const es = esamiNoti().filter(e => !materia || !e.materie || !e.materie.length || traMaterie(e.materie, materia));   // F4: anche l'esame dei piani generati
    let d = Infinity; for (const e of es) { const x = Math.round((daDt(e.data).getTime() - daDt(g).getTime()) / 864e5); if (x >= 0 && x < d) d = x; }
    return d === Infinity ? 0 : Math.max(0, 1 - d / 60);
  }

  function per(s: SorgenteCoda, g = ymd(new Date())): ElemCoda[] {
    return ADAPTER[s](g).map(e => ({ ...e, priorita: Math.round(e.rischio * (1 + vicinanza(e.materia, g)) * 20) / 20 }));
  }
  /** Alternanza (interleaving): mai due elementi dello stesso sotto-passo di fila, mai tre della stessa materia, se c'è altro da mettere in mezzo. */
  function alterna(l: ElemCoda[]): ElemCoda[] {
    const out = l.slice(), mat = (e: ElemCoda) => e.materia || (e.k ? materiaDi(e.k) : '');
    for (let i = 1; i < out.length; i++) {
      const stessoK = !!out[i].k && out[i].k === out[i - 1].k, tre = i >= 2 && !!mat(out[i]) && mat(out[i]) === mat(out[i - 1]) && mat(out[i]) === mat(out[i - 2]);
      if (!stessoK && !tre) continue;
      const j = out.findIndex((x, q) => q > i && (tre ? mat(x) !== mat(out[i]) : x.k !== out[i].k));
      if (j > 0) out.splice(i, 0, out.splice(j, 1)[0]);
    }
    return out;
  }
  /** Tetto della coda in minuti al giorno: il doppio di «Ripassi al giorno» (`ripassoMinuti`, predefinito 30 → 60), perché oltre ai
   *  ripassi degli step conta carte, quiz e «A memoria»; un solo comando per tutti i tetti (allineamento F5, notte 15/12). Il resto torna nei giorni dopo. */
  const tetto = () => Math.max(15, 2 * (imp().ripassoMinuti || 30));
  function taglia(l: ElemCoda[]): { dentro: ElemCoda[]; fuori: ElemCoda[] } {
    const dentro: ElemCoda[] = [], fuori: ElemCoda[] = []; let resto = tetto();
    for (const e of l) if (e.min <= resto || !dentro.length) { dentro.push(e); resto -= e.min; } else fuori.push(e);
    return { dentro, fuori };
  }
  /** Tutto ciò che è dovuto oggi entro il tetto, il più urgente per primo e alternato. «A memoria» solo con `pagine` (Oggi e richiamo
   *  serale): Studia ora non sa ancora aprirle (motore-studio.js è al tetto di peso). */
  function ordinati(g: string, pagine: boolean): ElemCoda[] {
    const tutti = ORDINE.filter(s => pagine || s !== 'pagine').flatMap(s => per(s, g).map((e, i) => ({ e, o: ORDINE.indexOf(s), i })));
    return alterna(tutti.sort((a, b) => b.e.priorita - a.e.priorita || a.o - b.o || a.i - b.i).map(x => x.e));
  }
  const dovuti = (g = ymd(new Date()), pagine = false) => taglia(ordinati(g, pagine)).dentro;
  const oltreTetto = (g = ymd(new Date()), pagine = false) => taglia(ordinati(g, pagine)).fuori;
  const conta = (g?: string) => dovuti(g, true).reduce((s, e) => s + e.n, 0);
  return { dovuti, oltreTetto, tetto, per, conta, vicinanza, appuntiInAttesa, alterna, subCarta };   // subCarta: anche per Ripassi.ricordoMateria
})();

/** Apre un piano nella vista Studio → Piano. */
function apriPianoDi(pid: string): void { vaiStudio('piano', { piano: pid }); }

/** v0.59 (U6): un solo riquadro in Oggi al posto di «Ripassi di oggi», «Flashcard di oggi» e «Appunti da ripassare». */
function widgetRipassa(): HTMLElement | null {
  const el = CodaRipasso.dovuti(undefined, true), r = Ripassi.delGiorno(), oltre = CodaRipasso.oltreTetto(undefined, true);
  if (!el.length) return r.fatti.length ? h('section.card.ripassa', null, h('h2.card-titolo', null, 'Ripassa'),
    h('div.tenue.piccolo', null, 'Ripassi di oggi fatti: ' + r.fatti.length + '. La fatica di ricordare è ciò che fissa la memoria.')) : null;
  const somma = (s: SorgenteCoda) => el.filter(e => e.sorgente === s).reduce((t, e) => t + e.n, 0);
  const nomi: [SorgenteCoda, string, string][] = [['step', 'ripasso', 'ripassi'], ['carte', 'carta', 'carte'], ['quiz', 'quiz', 'quiz'], ['appunti', 'appunto', 'appunti'], ['piano', 'dal piano', 'dal piano'], ['concetti', 'concetto', 'concetti'], ['pagine', 'pagina a memoria', 'pagine a memoria']];
  const pezzi = nomi.map(([s, uno, piu]) => { const n = somma(s); return n ? n + ' ' + (n === 1 ? uno : piu) : ''; }).filter(Boolean);
  // 24/12 (N33): minuti veri, e quanti non stanno nelle ore del piano, che conta solo i suoi ripassi
  const min = el.reduce((t, e) => t + (e.tutti || e.min), 0), piu = min - el.reduce((t, e) => t + (e.sorgente === 'piano' ? e.min : 0), 0),
    ore = piu && Studio.pianiAttivi().some(p => PianiAI.eAI(p) && p.vincoliAI?.dataTarget > ymd(new Date())) ? ' in più delle ore del piano' : '';
  const N = el.reduce((t, e) => t + e.n, 0), MAX = 5, m0 = Math.max(1, Math.round(el[0].min)), fai = el.length > 1 ? 'Ripassa la prima' : 'Ripassa ora';
  return h('section.card.ripassa', null,
    h('h2.card-titolo', null, 'Ripassa (' + N + ')'),
    h('div.tenue.piccolo', null, pezzi.join(' · ') + ' · circa ' + min + ' min' + (ore && piu < min ? ' (' + piu + ore + ')' : ore) + ', prima il più a rischio'),
    el.slice(0, MAX).map(e => h('button.voce-lista', { onclick: () => e.apri() },
      h('span.voce-corpo', null, h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, e.titolo), h('span.voce-sotto', null, e.sotto)), icona('dx', 18))),
    el.length > MAX ? h('div.tenue.piccolo', null, '+' + (el.length - MAX) + ' altri: li trovi in «Studia ora».') : null,
    oltre.length ? h('div.tenue.piccolo', null, '+' + oltre.length + ' oltre il tetto di ' + CodaRipasso.tetto() + ' min: tornano nei prossimi giorni.') : null,
    CodaRipasso.appuntiInAttesa() ? h('div.tenue.piccolo', null, '+' + plurale(CodaRipasso.appuntiInAttesa(), 'appunto', 'appunti') + ' nei prossimi giorni (tetto: ' + (imp().ripassoMinuti || 30) + ' min al giorno).') : null,
    r.coda.length ? h('div.tenue.piccolo', null, '+' + r.coda.length + (r.coda.length === 1 ? ' ripasso' : ' ripassi') + ' in coda per i prossimi giorni (tetto: ' + (imp().ripassoMinuti || 30) + ' min al giorno).') : null,
    // U-098 (D4, scelta a): un solo pulsante pieno in Oggi («Inizia» di «Adesso»); questo dice cosa apre, il ripasso più a rischio.
    // 22/12 (decisione dell'utente, supera D4): con più voci apre solo la prima della lista e lo dice; con una sola apre tutto e resta «Ripassa ora»
    h('div.bottoni', null, h('button.btn.neutro.ripassa-ora', { 'aria-label': fai + ': ' + el[0].titolo.replace(/^[^\p{L}\p{N}]+/u, '') + ', ' + m0 + ' min', onclick: () => el[0].apri() }, icona('play', 16), fai + ' (' + m0 + ' min)')));
}
