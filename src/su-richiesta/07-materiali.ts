// 07-materiali.ts — «Studio unico», pezzo 1 (22/12/2026, progetto diario/progetti/2026-12-22-studio-unico.md, via B). Chunk studio-nuovo.js.
// Una sola lettura di tutti i materiali di studio (quiz, flashcard, lezioni, appunti, mappe) con l'unità del piano a cui appartengono:
// la usano la vista Materiali, i pallini del Piano e il foglio della voce. SOLO LETTURA: non scrive e non corregge nessun record.
// L'unità è «piano~uid»: i pezzi della chiave della voce che «Ricalcola» non cambia (unitaVoce, 07-studio.ts). Senza legame certo: ''.
type TipoMat = 'lez' | 'quiz' | 'carte' | 'app';
/** Decisione di B (22/12), un significato solo per tutti: 0 = manca, 1 = iniziato o da riprendere, 2 = a posto. */
type StatoMat = 0 | 1 | 2;
interface Materiale { t: TipoMat; id: string; u: string; tit: string; sotto: string; quando: number; st: StatoMat; /** da fare adesso: domande in scadenza, carte dovute o mai viste, parti della lezione */ n: number; /** quiz: domande senza risposta */ mai?: number; mappa?: boolean; /** quota svolta 0–1 (creato e mai aperto = 0): la legge «Ricalcola» */ q?: number }
interface UnitaMat { u: string; p: PkPianoAI; x: UnitaAI; v?: VocePianoAI }

const Materiali = (() => {
  const TIPI: TipoMat[] = ['lez', 'quiz', 'carte', 'app'];
  const NOMI: Record<TipoMat, [string, string]> = { lez: ['Lezione', 'da creare'], quiz: ['quiz', 'da creare'], carte: ['carte', 'da creare'], app: ['appunti', 'nessuno'] };
  const di = (pid: string, uid?: string) => pid.replace(/^ai-/, '') + '~' + (uid || '');
  let memo: { v: number; g: string; l: Materiale[]; interi: Materiale[]; u: Map<string, UnitaMat> } | null = null;

  /** Stessa regola di Oggi (QuizRifare.dovute): una domanda sbagliata oggi torna alla sua scadenza, non subito. Senza scadenza conta l'ultimo esito. */
  const daRifare = (id: string, g = ymd(new Date())): boolean => { const s = Stato.prendi<StatQ>('sq-' + id); return !!s?.n && (s.neuro?.due ? s.neuro.due <= g : !s.esito); };
  /** Le unità dei piani intelligenti che esistono, con la loro prima voce di studio (serve ai legami che partono dalla voce). */
  function unita(): Map<string, UnitaMat> {
    const m = new Map<string, UnitaMat>();
    for (const p of Studio.pkPiani() as PkPianoAI[]) {
      for (const x of (p.unita || []).concat(p.unitaFuori || [])) { const u = di(p.id, x.uid); m.set(u, { u, p, x }); }
      for (const g of p.giorni) for (const v of g.voci as VocePianoAI[]) if (!v.isRipassoFSRS && !v.speciale) { const z = m.get(di(p.id, v.uid)); if (z) z.v ||= v; }
    }
    return m;
  }
  function calcola(g: string): { l: Materiale[]; interi: Materiale[]; u: Map<string, UnitaMat> } {
    const U = unita(), l: Materiale[] = [], interi: Materiale[] = [], viva = (k?: string) => { const u = unitaVoce(k).split('~').slice(1).join('~'); return U.has(u) ? u : ''; };
    // Quiz: piano e unità stanno nel record; l'esito di ogni domanda nella sua statq
    for (const r of CreaQuiz.tutti()) {
      const n = r.domande.length, u = r.pianoId ? di(r.pianoId, ArchivioQuiz.uidDi(r)) : '', q = r.domande.map(d => Stato.prendi<StatQ>('sq-' + d.id)).filter(s => s?.n) as StatQ[];
      const ok = q.filter(s => s.esito).length, rifare = r.domande.filter(d => daRifare(d.id, g)).length;
      l.push({ t: 'quiz', id: r.id, u: U.has(u) ? u : quizRifatto(r), tit: r.titolo || 'Quiz', quando: Date.parse(r.creato) || r.updatedAt, n: rifare, mai: n - q.length, q: q.length / Math.max(5, n), st: !n ? 0 : ok < n || rifare ? 1 : 2,
        sotto: !n ? 'in preparazione' : plurale(n, 'domanda', 'domande') + ' · ' + (q.length ? plurale(ok, 'giusta', 'giuste') + (q.length < n ? ' su ' + q.length : '') : 'da fare') });
    }
    // Flashcard: il mazzo dell'unità ha un id fisso; una passata sola su tutte le carte
    const mz = new Map<string, string>(), per = new Map<string, { tot: number; ora: number; mai: number }>(); U.forEach(z => mz.set(mazzoPiano(z.p.id, z.x.uid), z.u));
    for (const v of Carte.voci()) { const m = Carte.mem(v), c = per.get(v.c.mazzo) || { tot: 0, ora: 0, mai: 0 }; c.tot++; if (!m) c.mai++; else if (m.due <= g && m.ultimo !== g) c.ora++; per.set(v.c.mazzo, c); }
    type Conto = { tot: number; ora: number; mai: number };
    const conto = (id: string): Conto => per.get(id) || { tot: 0, ora: 0, mai: 0 }, conFigli = (id: string): Conto => Carte.figli(id).map(f => conFigli(f.id)).reduce((a, b) => ({ tot: a.tot + b.tot, ora: a.ora + b.ora, mai: a.mai + b.mai }), conto(id));
    const mazzo = (m: Mazzo, c: Conto): Materiale => { const n = c.ora + c.mai; return { t: 'carte', id: m.id, u: mz.get(m.id) || unitaRifatta(m.padre || '', m.nome), tit: m.nome, quando: m.updatedAt, n, q: c.tot && 1 - c.mai / c.tot, st: !c.tot ? 0 : n ? 1 : 2,
        sotto: !c.tot ? 'ancora vuoto' : plurale(c.tot, 'carta', 'carte') + (c.ora ? ' · ' + c.ora + ' da ripassare' : '') + (c.mai ? ' · ' + plurale(c.mai, 'nuova', 'nuove') : '') + (n ? '' : ' · a posto') }; };
    for (const m of Carte.mazzi()) {
      const c = conto(m.id), figli = Carte.figli(m.id).length;
      if (c.tot || !figli && !/^mz-pg-/.test(m.id)) l.push(mazzo(m, c));   // un mazzo che contiene solo altri mazzi (o del piano, ancora vuoto) non è un materiale
      if (figli && !m.padre) { const t = conFigli(m.id); if (t.tot) interi.push(mazzo(m, t)); }   // D4: il mazzo intero della materia sta a parte: le sue carte sono già contate nei mazzi degli argomenti
    }
    // Lezioni: la voce del piano da cui è nata; se no le stesse pagine dello stesso libro
    const lez = Stato.tutti<LezioneRec>('lezione').filter(z => z.schermate?.length), pag = new Map<string, string>();
    if (lez.some(z => !viva(z.piano))) U.forEach(z => { const f = fonteUnita(z.p, z.x); if (f) { const k = f.l.id + ':' + (f.base + f.da) + '-' + (f.base + f.a); pag.set(k, pag.has(k) ? '' : z.u); } });
    for (const z of lez) {
      const n = z.schermate.length, i = Math.min(z.pos || 0, n - 1), manca = z.schermate.some(s => !s.testo), fine = i === n - 1 && !manca;
      l.push({ t: 'lez', id: z.id, u: viva(z.piano) || pag.get(z.fileId + ':' + z.pagine[0] + '-' + z.pagine[z.pagine.length - 1]) || '', tit: z.titolo || 'Lezione', quando: z.updatedAt, n: n - 1 - i, q: fine && i ? 1 : Math.max(i, ...z.schermate.map((s, j) => s.domande?.some(d => d.esiti?.length) ? j + 1 : 0)) / n, st: fine ? 2 : 1,
        sotto: manca ? 'da completare in Claude' : fine ? plurale(n, 'parte vista', 'parti viste') : 'parte ' + (i + 1) + ' di ' + n });
    }
    // Appunti e mappe: legame diretto; quelli salvati prima del 22/12 con le stesse regole del menu della voce (mai a caso)
    const ap = new Map<string, string>(), ma = new Map<string, string>(), app = Appunti.tutti(), mappe = Stato.tutti<MappaRec>('mappa');
    const vecchi = app.filter(a => !viva(a.sub) && (!a.sub && !a.subMano || !!unitaVoce(a.sub))), vecchie = mappe.some(m => !viva((m.unita || '') + '~'));
    U.forEach(z => { if (!z.v) return; for (const a of Appunti.diVoce(z.p, z.v, vecchi)) ap.set(a.id, z.u); if (vecchie) { const m = mappaUnita(z.p, z.v).m; if (m) ma.set(m.id, z.u); } });
    for (const a of app) l.push({ t: 'app', id: a.id, u: viva(a.sub) || ap.get(a.id) || '', tit: a.titolo || '(senza titolo)', quando: a.updatedAt, n: 0, st: 2, sotto: 'appunto' + (a.mano ? ' a mano' : '') + (a.sub && !unitaVoce(a.sub) ? ' · ' + Studio.etichetta(a.sub) : '') });
    for (const m of mappe) l.push({ t: 'app', id: m.id, u: viva((m.unita || '') + '~') || ma.get(m.id) || '', tit: m.titolo || 'Mappa senza titolo', quando: m.updatedAt, n: 0, st: 2, mappa: true, sotto: 'mappa' });
    return { l: l.sort((a, b) => b.quando - a.quando), interi, u: U };
  }
  /** Tutti i materiali, i più recenti prima; stessa risposta finché non cambiano i dati o il giorno. */
  function tutto() { const g = ymd(new Date()), v = Stato.ver; if (!memo || memo.v !== v || memo.g !== g) memo = { v, g, ...calcola(g) }; return memo; }
  const dellUnita = (u: string): Materiale[] => tutto().l.filter(m => m.u === u);
  /** I quattro pallini. Più materiali dello stesso tipo: a posto solo se lo sono tutti. */
  function stato(u: string): Record<TipoMat, StatoMat> {
    const l = dellUnita(u);
    return Object.fromEntries(TIPI.map(t => { const x = l.filter(m => m.t === t && (t !== 'quiz' || m.st)); return [t, x.length ? Math.min(...x.map(m => m.st)) : 0]; })) as Record<TipoMat, StatoMat>;
  }
  /** Lo stato detto a parole, per chi non vede i pallini: «Lezione da riprendere, quiz da creare, carte a posto, appunti nessuno». */
  const aParole = (s: Record<TipoMat, StatoMat>): string => TIPI.map(t => NOMI[t][0] + ' ' + (s[t] === 2 ? 'a posto' : s[t] ? 'da riprendere' : NOMI[t][1])).join(', ');
  return { TIPI, di, tutto, dellUnita, stato, aParole, daRifare };
})();
