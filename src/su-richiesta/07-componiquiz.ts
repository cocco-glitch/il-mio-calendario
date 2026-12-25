// 07-componiquiz.ts — fase 9 e 12 del brief (27/11/2026), nel chunk del motore (motore-studio.js).
//
// «Componi un quiz»: lo studente sceglie un quiz SUI DEBOLI o CUMULATIVO, le materie, quante domande e il modo
// (Allenamento = correzione subito · Esame = correzione alla fine, a tempo). Un solo quiz con domande di più schede,
// alternate (interleaving g = 0,42 [A], Brunmair & Richter 2019); il risultato si divide per scheda: aggiorna la padronanza
// `con:` e l'SRS delle domande, NON il punteggio delle schede (come VerificaConcetti). Le sbagliate entrano in «Quiz da rifare».
// La stessa macchina fa la simulazione d'esame del Generatore senza file su Drive (modo Esame a tempo, minuti e domande scelti
// a mano: decisione utente 27/11) e la revisione degli errori il giorno dopo (correzione ritardata [B], Butler et al. 2007).
// Scouting: docs/scouting/2026-11-27-quiz-manuali-e-simulazioni.md.

type TipoComposto = 'deboli' | 'cumulativo';
interface CandidatoQuiz { sk: string; etichette: string[]; materia: string; r: number; peggiore: StatoConcetto; }
interface OpzComposto { tipo: TipoComposto; materie: string[]; n: number; esame: boolean; minuti: number; titolo?: string; piano?: string; voce?: string;
  /** U-073: simulazione d'esame anche senza un piano (ingressi generali). */ sim?: boolean;
  strumenti?: StrumentiQ; penalita?: number; formato?: FormatoEsameQ; step?: string; micro?: string; }
interface SimulazioneApp extends Simulazione { piano?: string; voce?: string; errate?: [string, string][]; /** errori rivisti fino in fondo: il giorno e, se aperta dal piano, la voce */ rivista?: { g: string; k?: string }; }

const ComponiQuiz = (() => {
  const ORD: StatoConcetto[] = ['da_studiare', 'da_consolidare', 'in_consolidamento', 'consolidato', 'non_verificato'];
  const DEBOLI: StatoConcetto[] = ['da_studiare', 'da_consolidare'];
  /** domande per scheda: sui deboli 3 per concetto (MIN_AFFIDABILE, così un concetto può consolidarsi); cumulativo 1 per concetto (ampiezza). */
  //  (funzione e non costante: nel chunk questo file precede 07-verificaconcetti, concatenati in ordine alfabetico)
  const perScheda = (t: TipoComposto) => t === 'deboli' ? VerificaConcetti.PER * VerificaConcetti.MAX_CON : VerificaConcetti.MAX_CON;

  /**
   * Pura. Deboli: concetti da studiare/da consolidare o scaduti (mai il ripiego), per scheda i più deboli, dalla scheda peggiore.
   * Cumulativo: tutte le schede verificate più quelle fatte senza quiz in app (`fatte`, concetti presi dal focus al caricamento),
   * dal ricordo più basso. In entrambi materie alternate (la prima di ogni materia, poi la seconda…).
   */
  function candidati(tipo: TipoComposto, mem: MemoriaCon[], giorno: string, materiaDi: (sk: string) => string, fatte: string[], materie: string[]): CandidatoQuiz[] {
    const per = new Map<string, { e: string; p: PadronanzaCon; scad: boolean }[]>();
    for (const m of mem) {
      if (!m || m.deleted || !String(m.er || '').startsWith('con:') || m.ripiego || !m.sk || !m.etichetta || !m.ultimo) continue;
      const p = Concetti.stato(m, giorno), scad = m.due <= giorno;
      if (tipo === 'deboli' && !scad && !DEBOLI.includes(p.stato)) continue;
      const l = per.get(m.sk) || []; l.push({ e: m.etichetta, p, scad }); per.set(m.sk, l);
    }
    if (tipo === 'cumulativo') for (const sk of fatte) if (!per.has(sk)) per.set(sk, []);
    const peso = (x: { p: PadronanzaCon; scad: boolean }) => (x.scad ? 0 : 1) + ORD.indexOf(x.p.stato) * 10 + (x.p.r === null ? 1 : x.p.r);
    const out: CandidatoQuiz[] = [];
    per.forEach((l, sk) => {
      const materia = materiaDi(sk); if (materie.length && !materie.includes(materia)) return;
      const c = l.sort((a, b) => peso(a) - peso(b) || (a.e < b.e ? -1 : 1)).slice(0, VerificaConcetti.MAX_CON);
      out.push({ sk, etichette: c.map(z => z.e), materia, r: c.length ? Math.min(...c.map(z => z.p.r === null ? 1 : z.p.r)) : 0, peggiore: c.length ? c[0].p.stato : 'non_verificato' });
    });
    out.sort((a, b) => tipo === 'deboli' ? ORD.indexOf(a.peggiore) - ORD.indexOf(b.peggiore) || a.r - b.r || (a.sk < b.sk ? -1 : 1) : a.r - b.r || (a.sk < b.sk ? -1 : 1));
    const code = new Map<string, CandidatoQuiz[]>(); for (const s of out) { const l = code.get(s.materia) || []; l.push(s); code.set(s.materia, l); }
    const alt: CandidatoQuiz[] = [], liste = Array.from(code.values());
    for (let i = 0; alt.length < out.length; i++) for (const l of liste) if (l[i]) alt.push(l[i]);
    return alt;
  }

  /** Pura: alterna le schede domanda per domanda (A1 B1 C1 A2 …) fino a n; ogni gruppo è già alternato per concetto. */
  function intreccia<D>(gruppi: D[][], n: number): D[] {
    const out: D[] = [];
    for (let i = 0; out.length < n && gruppi.some(g => g[i]); i++) for (const g of gruppi) if (g[i] && out.length < n) out.push(g[i]);
    return out;
  }

  /** Pura: divide il risultato del quiz misto per scheda (punteggio, sbagliate, dettagli) per Cattura.salva in modo «verifica». */
  function dividi(r: RisultatoQuiz, skDi: Map<string, string>): Map<string, RisultatoQuiz> {
    const per = new Map<string, EsitoQ[]>();
    for (const e of r.dettagli || []) { const sk = skDi.get(e.id); if (!sk) continue; const l = per.get(sk) || []; l.push(e); per.set(sk, l); }
    const out = new Map<string, RisultatoQuiz>();
    per.forEach((det, sk) => {
      const giuste = det.filter(e => e.ok).length, sb = det.filter(e => !e.ok);
      out.set(sk, { imc: 'quiz-risultato', pct: Math.round(giuste * 100 / det.length), giuste, totale: det.length, livelli: [], debole: null, errori: false,
        tentativo: r.tentativo,
        domandeSvolte: det.map(e => e.q), sbagliate: sb.map(e => [e.q, e.giusta, e.spieg || ''] as [string, string, string]), dettagli: det, verifica: true, misto: true });
    });
    return out;
  }

  const matSk = (sk: string) => { const t = trovaScheda(sk); return t ? t.m : '?'; };
  const fatte = () => Stato.tutti<Progresso>('progresso').filter(p => !p.deleted && p.fatta && trovaScheda(p.id.slice(5))).map(p => p.id.slice(5));

  /** Carica le domande dei candidati (una banca per step, in cache) finché bastano per n. */
  async function domande(cand: CandidatoQuiz[], n: number, per: number, formato: FormatoEsameQ, precedenti: ReadonlySet<string>, sceltaEsplicita: boolean):
    Promise<{ gruppi: DomB[][]; immagini: Record<string, string>; focus: Map<string, string> }> {
    const gruppi: DomB[][] = [], immagini: Record<string, string> = {}, focus = new Map<string, string>();
    const viste = new Map(Stato.tutti<StatQ>('statq').filter(s => !s.deleted).map(s => [s.id, s.ultima || ''] as [string, string]));
    let tot = 0;
    for (const c of cand) {
      if (tot >= n) break;
      const t = trovaScheda(c.sk); if (!t) continue;
      let b: Awaited<ReturnType<typeof Banca.scheda>>;
      try { b = await Banca.scheda(t.pk, t.m, t.micro, t.s); } catch (e) { console.warn('ComponiQuiz: banca ' + c.sk, e); continue; }
      const lista = Concetti.etichette(b.focus || ''), doms = b.domande.filter(d => {
        if (formato === 'orale') return d.t === 'risposta_aperta_rubrica' && !d.linguaCodice && !!d.rubricaPunti?.length;
        if (formato === 'scritta') return d.lv === 'Problema' || d.t === 'fill' || !!d.linguaCodice;
        return true;
      }).map(d => ({ ...d, sk: c.sk }));
      if (!doms.length) continue;
      const ordine = (id: string) => (precedenti.has(id) ? '1' : '0') + (viste.get('sq-' + id) || '');
      let sel: DomB[];
      if (sceltaEsplicita) {
        sel = doms.sort((a, b) => ordine(a.id).localeCompare(ordine(b.id)) || a.id.localeCompare(b.id)).slice(0, n);
      } else {
        const ass = Concetti.assegna(c.sk, t.s.titolo, doms.map(d => ({ id: d.id, q: d.q, giusta: d.t === 'mcq' && d.o ? d.o[0] : String(d.show || ''),
          spieg: Array.isArray(d.e) ? d.e.join(' ') : String(d.e || ''), concetto: d.concetto })), lista, Locale);
        const et = c.etichette.length ? c.etichette : lista.slice(0, VerificaConcetti.MAX_CON);
        sel = VerificaConcetti.scegli(doms, ass, et, ordine).slice(0, per);
      }
      if (!sel.length) continue;
      gruppi.push(sel); tot += sel.filter(d => !precedenti.has(d.id)).length;
      Object.assign(immagini, b.immagini); if (b.focus) focus.set(c.sk, b.focus);
    }
    return { gruppi, immagini, focus };
  }

  /** Apre il quiz misto. `fatto` riceve le sbagliate [sk, id] (per la simulazione). */
  async function apriMisto(lista: DomB[], immagini: Record<string, string>, focus: Map<string, string>, o: ContestoMistoQ,
    ripresa?: SessioneQuizRec, strumenti?: StrumentiQ): Promise<void> {
    const t0 = trovaScheda(lista[0].sk); if (!t0) return;
    const skDi = new Map(lista.map(d => [d.id, d.sk] as [string, string])), inizio = ripresa?.inizio || Date.now();
    const fineT = ripresa?.limite || (o.esame && o.minuti ? inizio + o.minuti * 60000 : undefined);
    let tick = 0;
    await QuizApp.apri(t0.pk, t0.m, t0.micro, t0.s, () => lista, { occh: o.occh, titolo: o.titolo, immagini, modo: o.esame ? 'esame' : 'neuro', verifica: true,
      misto: { ...o, focus: Array.from(focus) }, limite: fineT, sessione: ripresa?.id, strumenti: ripresa?.strumenti || strumenti,
      fine: r => {
        clearInterval(tick);
        const parti = dividi(r, skDi), annulli: (() => void)[] = [];
        parti.forEach((rp, sk) => { const t = trovaScheda(sk); rp.titoloScheda = t ? t.s.titolo : sk; rp.focus = focus.get(sk); annulli.push(Cattura.salva(sk, rp, undefined, true)); });
        // per la revisione anche le senza risposta (tempo scaduto); per la padronanza e «Quiz da rifare» solo le risposte date
        const giuste = new Set((r.dettagli || []).filter(e => e.ok).map(e => e.id)), sb = (r.dettagli || []).filter(e => !e.ok && skDi.has(e.id)).length;
        const errate = lista.filter(d => !giuste.has(d.id)).map(d => [d.sk, d.id] as [string, string]);
        const box = document.querySelector('.qz-carta');
        const riga = h('p.tenue.piccolo.misto-riga'); box?.append(riga);
        seSalvato(riga, '🧩 Padronanza aggiornata su ' + parti.size + (parti.size === 1 ? ' scheda' : ' schede') + ' · il punteggio delle schede non cambia'
          + (sb ? ' · ' + sb + (sb === 1 ? ' sbagliata torna' : ' sbagliate tornano') + ' in «Quiz da rifare»' : ''));
        if (o.esame && !r.rifatto) {
          const ad = new Date(), id = 'sim-' + (r.tentativo || inizio);
          Stato.salva({ id, type: 'simulazione', updatedAt: 0, data: ymd(ad), ora: hm(ad), fileId: 'app', nome: o.titolo,
            pct: r.pct, giuste: r.giuste, totale: r.totale, deboli: r.livelli, debole: r.debole,
            minuti: Math.round((Date.now() - inizio) / 60000), limite: o.minuti, piano: o.piano, voce: o.voce, errate } as SimulazioneApp);
          annulli.push(() => Stato.elimina(id));
        }
        const riv = o.rivede && r.completo ? Stato.prendi<SimulazioneApp>(o.rivede) : undefined;
        if (riv && !riv.deleted) { const prima = riv.rivista; Stato.salva({ ...riv, rivista: { g: ymd(new Date()), k: o.voce } });
          annulli.push(() => { const s = Stato.prendi<SimulazioneApp>(riv.id); if (s && !s.deleted) Stato.salva({ ...s, rivista: prima }); }); }
        avviso('🧩 Quiz salvato: ' + r.giuste + '/' + r.totale + ' su ' + parti.size + (parti.size === 1 ? ' scheda' : ' schede') + ' · tocca per annullare', 8000,
          () => { annulli.forEach(f => f()); avviso('Annullato: risultato non salvato.'); });
      } });
    // Il checkpoint possiede limite, timer e consegna anche dopo reload.
  }

  async function avvia(o: OpzComposto, precedenti: ReadonlySet<string> = new Set()): Promise<void> {
    const perimetro = o.step ? tutteLeSchede().filter(x => x.sub.k === o.step && (!o.micro || x.mi.n === o.micro)) : [];
    const candidatiBase = candidati(o.tipo, Stato.tutti<MemoriaCon>('memoria'), ymd(new Date()), matSk, fatte(), o.materie);
    const cand: CandidatoQuiz[] = !o.step ? candidatiBase : o.tipo === 'deboli' ? candidatiBase.filter(c => perimetro.some(x => x.s.id === c.sk))
      : perimetro.map(x => ({ sk: x.s.id, etichette: [], materia: x.mat.m, r: 0, peggiore: 'non_verificato' }));
    if (!cand.length) { avviso(o.tipo === 'deboli' ? 'Nessun concetto debole o scaduto: per ora sei in pari.' : 'Nessuna scheda studiata in queste materie.', 6000); return; }
    avviso('Preparo le domande…', 2500);
    const formato = o.esame ? o.formato || 'quiz' : 'quiz';
    // Nel cumulativo di replica si riapre il focus della scheda: le sole risposte del tentativo appena chiuso non riducono l'ambito.
    const ambito = precedenti.size && o.tipo === 'cumulativo' ? cand.map(c => ({ ...c, etichette: [] })) : cand;
    const { gruppi, immagini, focus } = await domande(ambito, o.n, perScheda(o.tipo), formato, precedenti, !!o.step && o.tipo === 'cumulativo');
    const lista = intreccia(gruppi.map(g => g.filter(d => !precedenti.has(d.id))), o.n);
    lista.push(...intreccia(gruppi.map(g => g.filter(d => precedenti.has(d.id))), o.n - lista.length));
    if (!lista.length) { avviso(formato === 'quiz' ? '⚠️ Domande non disponibili (serve la connessione la prima volta).' : 'Nessuna domanda disponibile per questo tipo di prova.', 6000); return; }
    if (precedenti.size && lista.every(d => precedenti.has(d.id))) { avviso('Per una nuova combinazione servono altre domande in questo ambito.'); return; }
    if (lista.length < o.n) avviso('Disponibili ' + lista.length + ' domande su ' + o.n + '. Puoi aggiungerne con «Prepara la giornata» dal piano.', 8000);
    const sim = !!o.piano || !!o.sim;
    apriMisto(lista, immagini, focus, { occh: (sim ? '📝 Simulazione d\'esame' : o.tipo === 'deboli' ? '🎯 Quiz sui punti deboli' : '📚 Quiz cumulativo') + ' · ' + lista.length + ' domande · '
      + gruppi.length + (gruppi.length === 1 ? ' scheda' : ' schede') + (o.esame ? ' · correzione alla fine' + (o.minuti ? ' · ' + o.minuti + ' min' : '') : ''),
      titolo: o.titolo || (o.materie.length ? o.materie.map(nomeMateria).join(' · ') : 'Tutte le materie'), esame: o.esame, minuti: o.esame ? o.minuti : 0,
      piano: o.piano, voce: o.voce, penalita: o.esame ? o.penalita : undefined, formato,
      combinazione: o.esame ? { tipo: o.tipo, materie: o.materie, n: o.n, step: o.step, micro: o.micro } : undefined }, undefined, o.strumenti);
  }

  /** Revisione degli errori dell'ultima simulazione del piano (correzione ritardata): solo le sbagliate, in Allenamento. */
  async function revisione(piano: string, voce?: string): Promise<void> {
    const s = ultimaSim(piano);
    if (!s) { avviso('Nessuna simulazione in app per questo piano: fai prima la simulazione, poi qui rivedi gli errori.', 6000); return; }
    await rivediSimulazione(s, voce);
  }

  async function rivediSimulazione(s: SimulazioneApp, voce?: string): Promise<void> {
    if (!s.errate?.length) { avviso('🎉 Nessun errore nella simulazione del ' + s.data.slice(8) + '/' + s.data.slice(5, 7) + ': ripassa le carte di oggi.', 6000); return; }
    const per = new Map<string, string[]>(); for (const [sk, id] of s.errate!) { const l = per.get(sk) || []; l.push(id); per.set(sk, l); }
    const gruppi: DomB[][] = [], immagini: Record<string, string> = {}, focus = new Map<string, string>();
    for (const [sk, ids] of per) {
      const t = trovaScheda(sk); if (!t) continue;
      try { const b = await Banca.scheda(t.pk, t.m, t.micro, t.s); const g = b.domande.filter(d => ids.includes(d.id)).map(d => ({ ...d, sk })); if (g.length) { gruppi.push(g); Object.assign(immagini, b.immagini); if (b.focus) focus.set(sk, b.focus); } }
      catch (e) { console.warn('ComponiQuiz: revisione ' + sk, e); }
    }
    const lista = intreccia(gruppi, Infinity);
    if (!lista.length) { avviso('⚠️ Domande della simulazione non disponibili (serve la connessione la prima volta).', 6000); return; }
    apriMisto(lista, immagini, focus, { occh: '🔍 Revisione degli errori · simulazione del ' + s.data.slice(8) + '/' + s.data.slice(5, 7) + ' · ' + lista.length + ' domande', titolo: s.nome, esame: false, minuti: 0, rivede: s.id, voce });
  }

  /** Foglio «Componi un quiz» (anche per la simulazione: modo Esame, tutte le materie del piano, domande e minuti a scelta). */
  function apri(pre?: Partial<OpzComposto>): void {
    void caricaChunk('quiz-configura.js', () => typeof configuraQuizComposto !== 'undefined').then(() => {
      const presenti = new Set(Stato.tutti<MemoriaCon>('memoria').filter(m => !m.deleted && m.er?.startsWith('con:') && m.sk)
        .map(m => matSk(m.sk)).concat(fatte().map(matSk)));
      presenti.delete('?');
      configuraQuizComposto(pre, [...presenti].sort());
    }).catch(e => { console.warn('ComponiQuiz: configurazione', e); avviso('Configurazione del quiz non disponibile.'); });
  }

  /** Voce speciale del piano: SIM e VERIFICA → simulazione in app, REV/revisione → errori della simulazione (18/12: niente più file Drive). */
  function daVoce(p: PkPiano, v: VocePiano): void {
    if (eRevisione(v)) { void revisione(p.id, v.k); return; }
    const g = (p as PianoGen).generato, materie = g && g.argomenti ? Array.from(new Set(g.argomenti.map(k => materiaDi(k)))).filter(Boolean) : [];
    apri({ tipo: 'cumulativo', esame: true, n: 27, materie, piano: p.id, voce: v.k, titolo: v.t.replace(/^\S+\s/, '') });
  }

  function riprendi(r: SessioneQuizRec): void {
    const focus = new Map<string, string>(r.info?.misto?.focus || []);
    void apriMisto(r.dati.domande, r.dati.immagini, focus, r.info!.misto!, r);
  }
  return { candidati, intreccia, dividi, apri, avvia, revisione, rivediSimulazione, daVoce, perScheda, riprendi };
})();
