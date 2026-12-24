// =====================================================================
// 07-rigioco.ts — 24/12: le risposte di un quiz nelle statistiche della domanda, e cosa cambia quando il voto di una si corregge dopo.
// Il ripasso (`neuro`) = `da` (il ripasso di prima del primo tentativo rigiocabile) + i tentativi del registro, nell'ordine: con un voto
// corretto si rigioca da lì, così il risultato è quello che si avrebbe avuto con il voto giusto dall'inizio. Le regole del ripasso restano in 07-neuro.ts.
// =====================================================================
const Rigioco = (() => {
  const srs = (p: SrsN): SrsN => ({ iv: p.iv, ease: p.ease, due: p.due, reps: p.reps, ultimoCaso: p.ultimoCaso, d: p.d, s: p.s, ultimo: p.ultimo, ...(p.tag?.length ? { tag: p.tag } : {}), ...(p.daConsolidare ? { daConsolidare: true } : {}) });
  const passoLog = (n: SrsN | undefined, t: TentativoN): SrsN => { const g = ymd(new Date(t.ts)); return srs(Neuro.pianifica(n, t.livelloCertezza, t.corretto, g, Ripassi.ritenzione(g))); };
  /** Aggiunge un tentativo al registro e tiene `da`, il ripasso di prima del primo tentativo rigiocabile. Va chiamata prima di cambiare `neuro`. */
  function segnaTentativo(q: StatQ, t: TentativoN): void {
    const log = q.confidenceLog || [], nuovo = Neuro.aggiungiTentativo(log, t), i = q.da ? log.findIndex(x => x.ts === q.da!.ts) : -1, j = log.findIndex(x => x.ts === nuovo[0].ts);
    if (i < 0 || !StatQC.uguali(log.slice(i).reduce<SrsN | undefined>(passoLog, q.da!.n), q.neuro))   // la base non porta al ripasso di adesso: si riparte da qui
      q.da = { ts: t.ts, n: q.neuro }; else if (j > i) q.da = { ts: nuovo[0].ts, n: log.slice(i, j).reduce(passoLog, q.da!.n) };   // usciti dal registro: entrano nella base
    q.confidenceLog = nuovo;
  }
  /** Il ripasso come sarebbe se il tentativo `ts` avesse avuto questo voto (null = mai dato). Se il registro non basta non si indovina: resta la data più vicina
   *  fra quella attuale e quella ricalcolata; `pr` ricorda com'era, così correggere due volte dà lo stesso risultato. `r`: il tentativo e il ripasso di prima, se è uscito dal registro. */
  function rigioca(q: StatQ, ts: string, ok: boolean | null, r?: { t: TentativoN; n?: SrsN }): void {
    const log = q.confidenceLog || [], k = log.findIndex(x => x.ts === ts), t = log[k] || (log.length >= Neuro.MAX_LOG && log[0].ts > ts ? r?.t : null); if (!t) return;   // questa copia non l'ha mai visto
    const con = (l: TentativoN[]) => l.flatMap(x => x.ts !== ts ? [x] : ok === null ? [] : [{ ...x, corretto: ok }]), gioca = (n: SrsN | undefined, l: TentativoN[]) => l.reduce<SrsN | undefined>(passoLog, n);
    const i = q.da ? log.findIndex(x => x.ts === q.da!.ts) : -1, p = q.pr && q.pr.ts === ts && StatQC.uguali(q.neuro, q.pr.poi) ? q.pr : { ts, ok: t.corretto, n: q.neuro, da: q.da };
    if (ok === p.ok) { q.neuro = p.n; q.da = p.da; delete q.pr; }
    else if (i >= 0 && k >= i && StatQC.uguali(gioca(q.da!.n, log.slice(i)), q.neuro)) {
      const l = con(log.slice(i)); q.neuro = gioca(q.da!.n, l); delete q.pr;
      if (l.length) q.da = { ts: l[0].ts, n: q.da!.n }; else delete q.da;
    } else {
      const n = gioca(r?.n, con([t, ...log.slice(k + 1)])); q.neuro = n && (!p.n || n.due < p.n.due) ? n : p.n; delete q.da; q.pr = { ...p, poi: q.neuro };
    }
    if (!q.neuro) delete q.neuro;
    q.confidenceLog = con(log); if (!q.confidenceLog.length) delete q.confidenceLog;
  }

  const contaScelta = (q: StatQ, o: string | undefined, n: number): void => { if (!o) return; const s = { ...q.scelte }; s[o] = (s[o] || 0) + n; if (s[o] <= 0) delete s[o]; if (Object.keys(s).length) q.scelte = s; else delete q.scelte; };
  /** Una risposta entra nelle statistiche della domanda. `sc`: l'opzione sbagliata scelta. `conto` serve a cambiarla o toglierla dopo. */
  function segna(q: StatQ, dev: string, t: Omit<TentativoN, 'livelloCertezza'> & { livelloCertezza?: Certezza }, sc: string, auto?: boolean): { conto: ContoRisposta; p?: ReturnType<typeof Neuro.pianifica> } {
    const x = StatQC.mio(q, dev), conto: ContoRisposta = { ts: t.ts, ok: t.corretto, sc, cert: t.livelloCertezza, ms: t.tempoRispostaMs, r: JSON.parse(JSON.stringify({ esito: q.esito, ultima: q.ultima, tu: q.tu, tl: q.tl, neuro: q.neuro, auto: q.auto })) };
    x.n++; if (t.corretto) x.ok++; StatQC.ricalcola(q); q.ultima = ymd(new Date(t.ts)); q.tu = t.ts; q.esito = t.corretto;
    q.tl = Math.max(Date.parse(t.ts), (q.tl || q.updatedAt || 0) + 1); q.tn = StatQC.date(q);   // sempre dopo ciò che questa copia ha già visto: un orologio avanti non vince per sempre
    contaScelta(q, sc, 1); if (auto) q.auto = true; else delete q.auto;
    // v0.54 (BP3 §1.2): calibrazione metacognitiva, solo se lo studente ha dichiarato la certezza. Blocco 3: FSRS unico
    if (!t.livelloCertezza) return { conto };
    segnaTentativo(q, t as TentativoN); const p = Neuro.pianifica(q.neuro, t.livelloCertezza, t.corretto, q.ultima, Ripassi.ritenzione(q.ultima)); q.neuro = srs(p); return { conto, p };
  }
  /** Il voto di quella risposta cambia (null = si toglie). Ciò che si è risposto dopo, qui o su un altro dispositivo, resta. true = era l'ultima. */
  function rivota(q: StatQ, dev: string, c: ContoRisposta, ok: boolean | null, sc: string): boolean {
    const y = StatQC.mio(q, dev), log = q.confidenceLog || [], ult = q.tu === c.ts, ultimo = ult && (!c.cert || log[log.length - 1]?.ts === c.ts);
    if (ok === null) { y.xn++; if (c.ok) y.xok++; } else if (ok !== c.ok) { if (ok) y.ok++; else y.xok++; }
    if (ult || log.some(t => t.ts === c.ts)) { contaScelta(q, c.sc, -1); contaScelta(q, sc, 1); }
    if (c.cert) rigioca(q, c.ts, ok, { t: { ts: c.ts, corretto: c.ok, livelloCertezza: c.cert, tempoRispostaMs: c.ms }, n: c.r.neuro });
    StatQC.corretta(q, c.ts, ok);
    if (ult && ok !== null) q.esito = ok;
    else if (ult) { q.ultima = c.r.ultima || ''; if (c.r.tu) q.tu = c.r.tu; else delete q.tu; if (c.r.tl) q.tl = c.r.tl; else delete q.tl; q.esito = log.find(t => t.ts === c.r.tu)?.corretto ?? !!c.r.esito; if (c.r.auto) q.auto = true; else delete q.auto; }
    if (ok !== null) { c.ok = ok; c.sc = sc; }
    StatQC.ricalcola(q); return ultimo;
  }
  return { segna, rivota, rigioca };
})();
