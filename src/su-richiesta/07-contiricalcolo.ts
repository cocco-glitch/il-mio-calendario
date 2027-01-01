// 07-contiricalcolo.ts — 23/12/2026: i conti di «Ricalcola» che non disegnano niente (lavoro svolto nei materiali e perché un argomento conta). Nel chunk piano-crea.js, che ha spazio: ricalcola.js con loro supererebbe gli 8 KB decisi dall'utente.
type StatoR = Awaited<ReturnType<typeof AdattaPiano.svolto>>;
/** Che cosa serve perché entrino tutte le lezioni: ore, intensità, se con la fascia 8-23, minuti del giorno più pieno. o = 0: niente basta. */
interface ServeR { o: number; L?: number; larga?: boolean; quiz?: boolean; pieno?: number; /** ci sono giorni con una fascia più corta di `o` */ corti?: boolean }
interface RigaR { p: PkPianoAI; data: string; rim: Set<string>; s?: StatoR; /** N93: tolti a mano (uid) */ via?: string[]; ore?: number }

const ContiRicalcolo = (() => {
  /** 23/12: il lavoro svolto nei materiali di studio (Materiali), per «Ricalcola». Risposte e carte valgono dal loro ultimo giorno,
   *  non da modifiche dopo; `ok` = risposte giuste. */
  function svolti(l: { t: string; id: string; u: string; ap?: boolean }[]): Svolto[] {
    const quando = (g: string | undefined, r: Rec) => g ? Math.min(r.updatedAt, daYmd(g).getTime() + 864e5 - 1) : 0, per = new Map<string, { tt: number[] }>();
    for (const v of Carte.voci()) { const m = Carte.mem(v), c = per.get(v.c.mazzo) || { tt: [] }; c.tt.push(m ? quando(m.ultimo, m) : 0); per.set(v.c.mazzo, c); }
    // sotto-mazzi compresi (24/12): la scadenza più vicina e la quota di carte viste (`q`), anche per un mazzo senza carte sue
    const albero = new Map<string, { due?: string; n: number; v: number }>();
    for (const v of Carte.voci()) { const m = Carte.mem(v); for (let id = v.c.mazzo, k = 0; id && k < 20; id = Stato.prendi<Mazzo>(id)?.padre || '', k++) {
      const c = albero.get(id) || { n: 0, v: 0 }; albero.set(id, c); c.n++; if (m) { c.v++; if (!(c.due! < m.due)) c.due = m.due; } } }
    // scadenza e quota sono dell'argomento, non di un mazzo: un piano rifatto ne ha due, e le carte possono stare solo nei sotto-mazzi (24/12, N38)
    const soli: Svolto[] = []; for (const p of Studio.pkPiani() as PkPianoAI[]) if (p.unita) for (const x of p.unita) {
      const a = mazziArgomento(p, x.uid).flatMap(id => albero.get(id) || []), due = a.flatMap(y => y.due || []).sort()[0];
      if (due) soli.push({ t: 'carte', u: Materiali.di(p.id, x.uid), tt: [], tot: 0, due, q: a.reduce((t, y) => t + y.v, 0) / a.reduce((t, y) => t + y.n, 0) });
    }
    // 31/12 (N92.a): i mazzi nati da un appunto qui non contano: con una carta sola, vista, il livello 2 risulterebbe fatto e uscirebbe dal piano
    return soli.concat(l.filter(m => m.u && m.t !== 'app' && !m.ap).map(({ t, id, u }) => {
      let ok = 0; const c = per.get(id), tt = t === 'lez' ? partiViste(Stato.prendi<LezioneRec>(id)!) : c ? c.tt : (ArchivioQuiz.quiz(id)?.domande || []).map(d => { const s = Stato.prendi<StatQ>('sq-' + d.id); if (s?.n && s.esito) ok++; return s?.n ? quando(s.ultima, s) : 0; });
      return { t, u, tt: tt.filter(Boolean), tot: tt.length, ok };
    }));
  }

  /** Perché un argomento conta: «Lezione finita, quiz 12 su 12». `peggio` = quota di risposte giuste, per mettere in alto i quiz andati male. */
  function perche(r: RigaR, uid: string): { testo: string; peggio: number } {
    const u = r.p.id.replace(/^ai-/, '') + '~' + uid, l = r.s!.mat.filter(m => m.u === u && m.tt.length), di = (t: string) => l.filter(m => m.t === t), n = (x: Svolto[], f: (m: Svolto) => number) => x.reduce((a, m) => a + f(m), 0), out: string[] = [];
    const lz = di('lez').sort((a, b) => b.tt.length / b.tot - a.tt.length / a.tot)[0], q = di('quiz'), fatte = n(q, m => m.tt.length), tot = n(q, m => m.tot), ok = n(q, m => m.ok || 0), c = n(di('carte'), m => m.tt.length);
    const male = fatte && ok < fatte * .6;
    if (lz) out.push(lz.tt.length >= lz.tot ? 'lezione finita' : 'lezione, ' + lz.tt.length + ' parti su ' + lz.tot);
    if (fatte && !male) out.push((fatte < tot ? 'quiz a ' + fatte + ' domande su ' + tot : 'quiz finito') + ', ' + ok + ' giuste su ' + fatte);
    if (c) out.push(plurale(c, 'carta vista', 'carte viste'));
    if (r.p.giorni.some(g => g.voci.some(v => v.uid === uid && !v.isRipassoFSRS && Studio.stepFatto(v.k)))) out.push('spuntato da te');
    return { testo: (male ? 'Da ripassare: ' + ok + ' giuste su ' + fatte + (out.length ? '. ' : '') : '') + maiuscola(out.join(', ') || (male ? '' : 'tempo di studio registrato')), peggio: fatte ? ok / fatte : 2 };
  }
  /** I minuti di studio del giorno più pieno, contati sul calendario. */
  function pieno(piani: PkPianoAI[]): number {
    const m: Record<string, number> = {}, oggi = ymd(new Date()); for (const p of piani) for (const g of p.giorni) if (g.data >= oggi) for (const v of g.voci) m[g.data] = (m[g.data] ?? PianiAI.minutiAltriPiani(g.data)) + (v.min || 0);
    return Math.max(0, ...Object.values(m));
  }
  const min = (s: string) => +s.slice(0, 2) * 60 + +s.slice(3, 5);
  /** Ore della fascia più lunga fra i giorni scelti, a mezz'ore intere: oltre il limite serale non si studia. */
  const fascia = (l: VincoliPianoAI[], quale: (...x: number[]) => number): number => Math.floor(quale(...l.flatMap(v => v.finestreSettimanali.map(f => Math.min(min(f.oraFine), Math.max(Pianificatore.LIMITE_SERA, min(v.limiteSera || '00:00'))) - min(f.oraInizio)))) / 30) / 2;
  const oreP = (o: number) => o < 1 ? 'mezz’ora' : (o < 2 ? '1 ora' : Math.floor(o) + ' ore') + (o % 1 ? ' e mezza' : '');
  const nomeL = (L: number) => '«' + (L > 3 ? 'Personalizzata' : Pianificatore.configLivello(L).nome.replace(/ \(.*/, '')) + '»';
  /** 26/12 (frasi dell'utente): che cosa serve per far entrare tutte le lezioni. `L0` = intensità di adesso. */
  function serve(s: ServeR, L0: number): string {
    const quiz = s.quiz ? ' e i quiz' : '';
    if (!s.o) return 'Nemmeno studiando dalle 8 alle 23 entrano tutte le lezioni: sposta la data dell’esame o togli qualcosa.';
    if (s.larga) return 'Nella tua fascia non entrano. Fra le 8 e le 23 sì, con ' + oreP(s.o) + ' al giorno' + (s.L! > L0 ? ' e intensità ' + nomeL(s.L!) : '') + '.';
    return s.L! > L0 ? 'Entrano tutte le lezioni' + quiz + ' con l’intensità ' + nomeL(s.L!) + (s.L! > 3 ? ' (pause più corte)' : '') + ', fino a ' + oreP(Math.ceil(s.pieno! / 30) / 2) + ' al giorno.'
      : 'Con ' + oreP(s.o) + ' al giorno' + (s.corti ? ' nei giorni più lunghi' : '') + ' entrano tutte le lezioni' + quiz + '.';
  }
  const sale = (l: number, o: number): string => 'Per ' + oreP(o) + ' al giorno l’intensità passa a «' + AdattaPiano.configPer(l, o).nome + '».';
  const passa = (s: ServeR, L0: number): string => 'Passa a ' + (s.larga ? oreP(s.o) + ', 8-23' : s.L! > L0 ? nomeL(s.L!).slice(1, -1) : oreP(s.o));
  /** 23/12 (rilievo di D): le ore scritte si riempiono davvero? Orari e pause possono tenere il giorno più pieno sotto: allora si dice quanto fa, contato sul calendario. */
  function coda(piani: PkPianoAI[], ore: number): string {
    const x = pieno(piani), c = piani.reduce((t, p) => Math.min(t, p.pausa || 10), 10);
    return (x > ore * 60 - 30 ? 'Il piano usa comunque le tue ore' : 'Il giorno più pieno arriva a ' + durata(x).trim() + ' di studio') + (c < 10 ? ', con pause più corte, anche di ' + c + ' minuti.' : '.');
  }
  /** 24/12 (1.4, N2–N6): un controllo solo dei campi, per «Crea piano», le schede e «Ricalcola». Ci si ferma prima del conto e si dice che cosa
   *  correggere: nessun valore cambia da solo. '' = tutto a posto. Senza `da` la fascia non si guarda. */
  function campi(c: { ore: string; giorni: number; da?: string; a?: string; sera?: string }): string {
    const o = leggiNumero(c.ore), m = min;
    if (!(o >= .5 && o <= 14)) return 'Ore al giorno: scrivi un numero fra 0,5 e 14.';
    if (!c.giorni) return 'Scegli almeno un giorno di studio.';
    if (c.da == null) return '';
    if (!c.da || !c.a) return 'Orari: scrivi sia «Dalle» sia «Alle».';
    if (m(c.a) <= m(c.da)) return 'Orari: «Alle» (' + c.a + ') deve venire dopo «Dalle» (' + c.da + '), nello stesso giorno. Se studi fino a tardi scrivi 23:59 e accendi «Studia fino alle 23:59».';
    if (m(c.a) - m(c.da) < 30) return 'Orari: fra «Dalle» e «Alle» serve almeno mezz’ora.';
    if (!c.sera && Pianificatore.LIMITE_SERA - m(c.da) < 30) return 'Orari: il piano si ferma alle 21:30. Accendi «Studia fino alle ' + c.a + '» sotto «Alle», o anticipa «Dalle».';
    return '';
  }
  /** 24/12 (rilievo di D): il ricalcolo svuoterebbe il piano? Solo se niente è fatto o iniziato e da oggi non c'è una voce con un argomento: il riposo e la revisione
   *  generale non contano, i ripassi e mezza lezione sì. */
  const soloRiposo = (n: PkPianoAI): boolean => !n.giorni.some(g => g.data >= ymd(new Date()) && g.voci.some(v => v.uid && !Studio.stepFatto(v.k, n)));
  const vuoto = (r: RigaR, n: PkPianoAI): boolean => !Object.values(r.s!.fatti).some(f => f.quota > 0) && soloRiposo(n);
  /** 28/12 (G): lezioni e quiz tutti fatti. Non basta «0 argomenti restano», che conta le lezioni: con i quiz da fare direbbe il falso. */
  /** Le lezioni entrano, qualche quiz o mappa no. */
  const monco = (x: EsitoR) => / · (Elaborazione|Applicazione|Transfer)/.test(x.n.nota || '');
  const finito = (x: EsitoR): boolean => { const { r, n } = x, l = r.p.giorni.flatMap(g => g.voci).filter(v => v.uid && !v.isRipassoFSRS && !v.speciale); return !x.fuori[0] && !monco(x) && !!l[0] && l.every(v => r.s!.fatta(v)) && !n.giorni.some(g => g.voci.some(v => v.uid && !v.isRipassoFSRS && !r.s!.fatta(v))); };
  const tuttoFatto = (l: EsitoR[]): string => 'Hai ' + (l.some(x => x.r.via?.[0]) ? 'fatto tutto quello che hai scelto' : 'già fatto tutto') + (l.every(x => soloRiposo(x.n)) ? '.' : ': fino all’esame restano solo i ripassi.');
  /** Quello che si dice prima di confermare di un piano che si salva: ultimi giorni (`vicino`), o niente da fare fino all'esame. '' = c'è da fare. */
  function limiti(n: PkPianoAI, vicino: boolean): string {
    const s = soloRiposo(n), m = nomeMateria(n.vincoliAI.materiaCodice);
    return vicino ? m + ': in questi ultimi giorni il piano non mette argomenti nuovi' + (s ? ', e nei giorni scelti non entra nessun ripasso.' : '.') : s ? m + ': fino all’esame non entra nessun ripasso. Allarga giorni, orari o ore.' : '';
  }
  const simulazioni = (l: EsitoR[]) => l.flatMap(x => x.n.giorni.flatMap(g => g.voci.filter(v => /^📝/.test(v.t)).map(v => v.k)));
  /** Le simulazioni senza posto, dalla nota dei piani, in una frase sola: con più piani c'è la materia, e se mancano tutte si dice così. */
  function perse(l: EsitoR[]): string {
    const m = l.flatMap(x => { const t = /^(.*? la simulazione )([^.:]+)([^.]*\.)/.exec(x.n.nota || ''); return t ? [[t[1], (l[1] ? 'di ' + nomeMateria(x.n.vincoliAI.materiaCodice) + ' ' : '') + t[2], t[3]]] : []; });
    const quali = m.map(x => x[1]).join(', '), fine = m[0]?.[2].replace(/quel giorno|in quei giorni/, new Set(quali.match(/\d+°? \p{L}+/gu)).size > 1 ? 'in quei giorni' : 'quel giorno');   // i giorni di tutti i piani, non del primo
    return !m[0] ? '' : l[1] && m.length === l.length && !simulazioni(l)[0] ? m[0][0].replace('la sim', 'nessuna sim').trim() + fine : m[0][0] + quali + fine;
  }
  /** Un taglio che toglie una simulazione che senza tagli ci sarebbe non si consiglia. */
  const tiene = (x: EsitoR[], base: EsitoR[]): boolean => { const k = simulazioni(x); return simulazioni(base).every(y => k.includes(y)); };
  const elenca = (l: string[]) => l.join(', ').replace(/, ([^,]*)$/, ' e $1');
  const alGiorno = (d: string) => { const g = +d.slice(8); return (g === 8 || g === 11 ? 'all’' : 'al ') + (g === 1 ? '1°' : g) + ' ' + fmt(daYmd(d), { month: 'long' }); };
  /** Quante ore servono e quante ce ne sono; se bastano e resta fuori qualcosa, il motivo vero: ultimi giorni, limite dell'intensità, o quiz che aspettano la loro lezione. */
  function ore(e: EsitoR[], servono: number, hai: number, L: number): string {
    // un piano negli ultimi giorni dice il suo motivo sotto (`limiti`): le ore degli altri non c'entrano
    const s = Math.round(servono), t = Math.round(hai), l = e.filter(x => !(x.fuori[0] && Pianificatore.chiuso(x.n, ymd(new Date())))), lez = l.some(x => x.fuori[0]), base = 'Servono ' + s + '\u00a0h, ne hai ' + t + '\u00a0h prima dei ripassi finali';
    if (servono > hai || !lez && !l.some(monco)) return base + '.';
    return L < 4 ? base + ', ma l’intensità scelta limita lezioni e quiz di ogni giorno.' : lez ? 'Le ore basterebbero (ne servono ' + s + ', ne hai ' + t + '), ma non entrano tutte nei giorni che restano prima dell’esame.' : base + ', ma non entrano tutte prima dell’esame.';
  }
  /** 28/12 (R43): ciò che prima si taceva. Lezioni nuove oltre i giorni decisi alla creazione; quiz e mappe fuori insieme alle lezioni; lezioni a metà col resto uscito dal piano. */
  function avanti(l: EsitoR[]): string[] {
    const oggi = ymd(new Date()), di = ({ n }: EsitoR) => l[1] ? nomeMateria(n.vincoliAI.materiaCodice) : '';
    const out = l.flatMap(({ n, r }) => { const v = n.vincoliAI, da = Pianificatore.finDi({ ...v, nuovi: undefined }).fineNuovi;
      return v.nuovi != null && n.giorni.some(g => g.data > da && g.voci.some(y => y.livelloCognitivo === 1 && !y.isRipassoFSRS && !r.s!.fatta(y)))
        ? [(l[1] ? nomeMateria(v.materiaCodice) + ': l' : 'L') + 'e lezioni nuove arrivano fino ' + alGiorno(Pianificatore.finDi(v).fineNuovi) + ' invece che ' + alGiorno(da) + ', se no non entrerebbe tutto. Simulazioni e revisioni restano nei loro giorni. Gli ultimi argomenti avranno meno ripassi.'] : []; });
    const q = l.reduce((t, { n, fuori }) => t + n.unita.filter(u => !fuori.some(f => f.uid === u.uid) && [' · Elab', ' · Appl', ' · Tran'].some(k => (n.nota || '').includes(u.titolo + k))).length, 0);
    if (q && l.some(x => x.fuori[0])) out.push('Restano fuori anche quiz o mappe di ' + plurale(q, 'altro argomento', 'altri argomenti') + '.');
    const m = l.flatMap(({ r }) => r.s!.meta.filter(c => /~L1$/.test(c)).flatMap(c => (r.p.unita || []).concat(r.p.unitaFuori || []).filter(u => u.uid + '~L1' === c && !r.rim.has(u.uid)).map(u => u.titolo)));
    if (m[0]) out.push(plurale(m.length, 'Lezione fatta', 'Lezioni fatte').replace(/^\d+ /, '') + ' a metà: ' + (m.length > 4 ? m.slice(0, 3).join(', ') + ' e altre ' + (m.length - 3) : elenca(m)) + '. La parte che manca è di nuovo da fare.');
    // 26/12 (R45): il quiz cumulativo che c'era e non c'è più, in un giorno in cui si studia (se il giorno è stato tolto il motivo è un altro)
    const c = l.flatMap(x0 => { const { n, r } = x0; return r.data !== r.p.vincoliAI.dataTarget ? [] : r.p.giorni.filter(({ data: d, voci }) => d > oggi && voci.some(v => /^📚/.test(v.t)) && n.vincoliAI.finestreSettimanali.some(f => f.giornoSettimana === daYmd(d).getDay()) && !n.giorni.some(x => x.data === d && x.voci.some(v => /~FIN~/.test(v.k))))
      .map(g => (l[1] ? 'di ' + di(x0) + ' ' : '') + alGiorno(g.data).replace('a', 'de')); });
    if (c[0]) out.push((c[1] ? 'Spariscono i quiz cumulativi ' : 'Sparisce il quiz cumulativo ') + elenca(c) + (c[1] ? ': in quei giorni' : ': quel giorno') + ' le ore non bastano.');
    // R50: la prova di oggi che nel piano nuovo non c'è più. Quella spuntata resta nel piano; una fatta e non spuntata non si sa, e la frase lo dice
    for (const [e, uno, piu, a, b] of [['📝', 'la simulazione', 'le simulazioni', 'l’hai già fatta', 'le hai già fatte'], ['📚', 'il quiz cumulativo', 'i quiz cumulativi', 'l’hai già fatto', 'li hai già fatti']] as const) {
      const c0 = (p: PkPianoAI) => p.giorni.some(g => g.data === oggi && g.voci.some(v => v.t.startsWith(e))), v = l.filter(x => x.r.data === x.r.p.vincoliAI.dataTarget && c0(x.r.p) && !c0(x.n));
      if (v[0]) out.push('Oggi non c’è posto per ' + (v[1] ? piu : uno) + (l[1] ? ' di ' + elenca(v.map(di)) : '') + ': se non ' + (v[1] ? b : a) + ', libera un po’ di tempo, poi ricalcola.');
    }
    // R50: una simulazione accorciata si dice, senza il motivo (di solito il posto l'hanno le lezioni, non sempre). Sotto i 90 minuti, tre quarti della durata
    const s = l.flatMap(x => x.n.giorni.flatMap(g => g.data < oggi ? [] : g.voci.filter(v => /^📝/.test(v.t) && v.min! < 90 && !Studio.svolta(v, x.r.p)).map(v => ({ x, d: g.data, m: v.min }))));
    if (s[1]) out.push('Queste simulazioni durano meno di 120 minuti: ' + s.map(y => (l[1] ? di(y.x) + ' ' : '') + alGiorno(y.d).replace('al ', 'il ').replace('all', 'l') + ' (' + y.m + ')').join(', ') + '.');
    else if (s[0]) out.push('La simulazione ' + (l[1] ? 'di ' + di(s[0].x) + ' ' : '') + alGiorno(s[0].d).replace('a', 'de') + ' dura ' + s[0].m + ' minuti invece di 120.');
    return out;
  }
  const nessuna = (nomi: string[]): string => 'Per ' + nomi.join(' e ') + ' non entra nessuna lezione: alza le ore, allarga gli orari o sposta la data.';
  /** Esame oltre 2 anni: spesso è un anno sbagliato. Si chiede, non si vieta. */
  const lontana = async (d: string): Promise<boolean> => giorniA(d) <= 730 || await chiedi('L’esame è il ' + fmt(daYmd(d), { day: 'numeric', month: 'long', year: 'numeric' }) + '?',
    [{ testo: 'Sì, la data è giusta', valore: 'si' }], 'Mancano più di due anni: il piano avrà ' + giorniA(d) + ' giorni.') === 'si';
  return { avanti, svolti, perche, coda, pieno, fascia, oreP, sale, serve, passa, ore, campi, lontana, vuoto, limiti, nessuna, perse, tiene, monco, finito, tuttoFatto };
})();
