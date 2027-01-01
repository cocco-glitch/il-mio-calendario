// 07-sceltaargomenti.ts — N93 (31/12/2026, chiesto dall'utente): «Scegli tu gli argomenti» da «Ricalcola». Qui i conti, 0 token; la schermata è in 07-sceltaargomentiui.ts.
// Non salva niente: la scelta torna a «Ricalcola», che rifà il conto e la scrive nei piani solo con «Conferma» (vincoliAI.fuori).
interface ArgomentoS { id: string; titolo: string; materia: string; capitolo: string; /** quanto manca, coi tagli scelti e al ritmo misurato */ minuti: number;
  /** lezione lasciata a metà */ iniziato: boolean; /** lezione già fatta: mancano quiz e mappe */ lezioneFatta: boolean; prereq: string[]; /** già nel piano, dalla creazione */ priorita: boolean; /** da scrivere «Legato ai tuoi errori»: solo se nel piano ce l'hanno alcuni e non tutti */ errori: boolean; densita: number }
/** Il conto intero di una scelta: chi non entra, chi entra solo in parte (un pezzo di lezione, o il quiz senza posto) coi minuti che restano fuori, i minuti messi davvero in calendario, le frasi di «Ricalcola» su prove e lezioni. */
interface EsitoScelta { nonEntrati: string[]; inParte: { id: string; mancano: number; /** manca un pezzo di lezione; se no solo il quiz e gli esercizi */ lezione: boolean }[];
  messi: number; avvisi: string[]; /** simulazioni, revisioni e cumulativi più corti del previsto o senza posto (min 0), nei giorni in cui sarebbero */ prove: ProvaCorta[]; servono: number; disp: number }

const SceltaArgomenti = (() => {
  /** Le ore dichiarate non si riempiono fino all'ultimo minuto, soprattutto con tutti i ripassi: con margini più stretti (3 e 5%) diceva «bastano» e un argomento non entrava (31/12, 130 storie). */
  const margine = (v: VincoliPianoAI) => v.taglio?.ripassi == null || v.taglio.ripassi > 1 ? .92 : .95;
  const FERMO = Symbol();
  const idS = (pid: string, uid: string) => pid + '|' + uid;
  /** Gli argomenti con qualcosa da fare, nell'ordine del libro; quelli finiti non si scelgono. */
  function righe(ee: EsitoR[]): ArgomentoS[] {
    return ee.flatMap(({ r, n, fatt }) => {
      const s = r.s!, uu = (r.p.unita || []).concat(r.p.unitaFuori || []), min = Pianificatore.minutiPer(n.vincoliAI, uu.map(u => ({ ...u, minutiBase: u.minutiBase * s.ritmo })), fatt, s.fatti);
      const segno = uu.some(u => u.priorita) && !uu.every(u => u.priorita);
      return uu.filter(u => min.get(u.uid)! > 0).map(u => { const q = [1, 2, 3, 4].map(l => s.fatti[u.uid + '~L' + l]?.quota || 0);
        return { id: idS(r.p.id, u.uid), titolo: u.titolo, materia: n.vincoliAI.materiaCodice, capitolo: u.sezione || '', minuti: min.get(u.uid)!, iniziato: q[0] < 1 && q.some(x => x > 0), lezioneFatta: q[0] >= 1,
          prereq: (u.dip || u.prereq || []).map(x => idS(r.p.id, x)), priorita: !!u.priorita, errori: segno && !!u.priorita, densita: +u.densita || 0 }; });
    });
  }
  /** Una proposta che sta nei minuti di ogni materia (`quote`); senza, a metà, e ciò che a una non serve passa alle altre. Prima le lezioni a metà, poi quelli con priorità nel piano; dentro ogni gruppo i più brevi,
   *  poi i più densi, poi l'ordine del libro. Niente programma d'esame: l'abbinamento ne trova poco più di metà, e «non trovato» non vuol dire «salta» (misura di A, 31/12). */
  function proposta(l: ArgomentoS[], disp: number, quote?: Map<string, number>): Set<string> {
    const grado = (x: ArgomentoS) => x.iniziato ? 0 : x.priorita ? 1 : 2, out = new Set<string>(), mm = new Map<string, ArgomentoS[]>();
    for (const x of l) mm.set(x.materia, [...mm.get(x.materia) || [], x]);
    const code = [...mm].map(([m, q]) => ({ m, usati: 0, q: q.map((x, i) => ({ x, i })).sort((a, b) => grado(a.x) - grado(b.x) || a.x.minuti - b.x.minuti || b.x.densita - a.x.densita || a.i - b.i).map(o => o.x) }));
    // un argomento alla volta, sempre alla materia che finora ha avuto meno minuti; se uno non ci sta si prova il successivo
    for (let resta = disp; ;) {
      const ci = (c: typeof code[0]) => c.q.findIndex(x => x.minuti <= Math.min(resta, quote ? (quote.get(c.m) || 0) - c.usati : resta)), c = code.filter(y => ci(y) >= 0).sort((a, b) => a.usati - b.usati)[0]; if (!c) return out;
      const x = c.q.splice(ci(c), 1)[0]; out.add(x.id); c.usati += x.minuti; resta -= x.minuti;
    }
  }
  function conto(l: ArgomentoS[], scelti: Set<string>): { min: number; n: number; perMateria: Map<string, number> } {
    const perMateria = new Map<string, number>(); let min = 0, n = 0;
    for (const x of l) if (scelti.has(x.id)) { n++; min += x.minuti; perMateria.set(x.materia, (perMateria.get(x.materia) || 0) + x.minuti); }
    return { min, n, perMateria };
  }
  /** Ci sta, è al limite o non ci sta. Fino al 15% oltre le ore metà delle volte entra ancora tutto (31/12, 200 storie): lì non si promette né si nega, lo dice il conto intero. */
  const misura = (min: number, disp: number): 'dentro' | 'limite' | 'oltre' => min <= disp ? 'dentro' : min <= disp * 1.15 ? 'limite' : 'oltre';
  function gruppi(l: ArgomentoS[]): { materia: string; capitolo: string; righe: ArgomentoS[]; min: number }[] {
    const m = new Map<string, { materia: string; capitolo: string; righe: ArgomentoS[]; min: number }>();
    for (const x of l) { const k = x.materia + '|' + x.capitolo, g = m.get(k) || { materia: x.materia, capitolo: x.capitolo, righe: [], min: 0 }; g.righe.push(x); g.min += x.minuti; m.set(k, g); }
    return [...m.values()];
  }
  /** Scelti con un prerequisito ancora da fare e lasciato fuori: si dice, non si aggiunge. */
  function mancanti(l: ArgomentoS[], scelti: Set<string>): { id: string; prereq: string[] }[] {
    const t = new Map(l.map(x => [x.id, x] as [string, ArgomentoS]));
    return l.filter(x => scelti.has(x.id)).map(x => ({ id: x.id, prereq: x.prereq.filter(p => t.has(p) && !scelti.has(p) && !t.get(p)!.lezioneFatta).map(p => t.get(p)!.titolo) })).filter(x => x.prereq[0]);
  }
  /** Ore di studio al giorno, media dei 7 giorni prima di oggi (timer e lezioni); null se non c'è niente di misurato. */
  function media7(): number | null {
    const a = ymd(piuGiorni(new Date(), -7)), b = ymd(new Date()), m = tempoStudiato().reduce((t, s) => t + (s.data >= a && s.data < b ? s.minuti : 0), 0);
    return m ? Math.round(m / 7 / 6) / 10 : null;
  }
  /** Gli uid tolti, per piano: ciò che resta da fare e non è scelto. */
  const tolti = (l: ArgomentoS[], scelti: Set<string>, pid: string): string[] => l.filter(x => x.id.startsWith(pid + '|') && !scelti.has(x.id)).map(x => x.id.slice(pid.length + 1));
  /** La scelta di prima, se c'è in almeno un piano; negli altri tutto dentro. */
  const salvata = (l: ArgomentoS[], rr: RigaR[]): Set<string> | null => rr.some(r => r.via) ? new Set(l.filter(x => !rr.some(r => r.via?.some(u => idS(r.p.id, u) === x.id))).map(x => x.id)) : null;
  /** Le ore divise fra le materie a mezz'ore, con la somma esatta. `prima` = come erano divise: si riportano al totale di adesso (0 resta 0); senza, in parti uguali. */
  function riparti(tot: number, materie: string[], prima?: Map<string, number>): Map<string, number> {
    const ore = Math.floor(tot * 2 + 1e-6), p = materie.map(m => Math.max(0, prima?.get(m) || 0)), t = p.reduce((a, b) => a + b, 0), q = p.map(x => ore * (t ? x / t : 1 / p.length)), out = q.map(Math.floor);
    const chi = q.map((x, i) => i).filter(i => !t || p[i]).sort((a, b) => q[b] % 1 - q[a] % 1 || a - b); for (let k = ore - out.reduce((a, b) => a + b, 0), i = 0; k > 0; k--) out[chi[i++ % chi.length]]++;
    return new Map(materie.map((m, i) => [m, out[i] / 2] as [string, number]));
  }
  /** N93: il conto dopo la scelta a mano, con le prove per prime (`vincoli` ha già i giorni contati da oggi). Se così una prova scende sotto la metà e con la regola di sempre no, vale quella:
   *  i calendari dipendono l'uno dall'altro, quindi vale per tutti i piani (D, 01/01: 2 prove su 781). */
  async function giroMano(rr: RigaR[], T: number, vincoli: (r: RigaR) => VincoliPianoAI, occ: IntervalloOcc[], cede?: () => Promise<void>): Promise<EsitoR[]> {
    const corte = (e: EsitoR[]) => new Map(e.flatMap(x => x.n.giorni.flatMap(g => g.voci.filter(v => /~FIN~/.test(v.k)).map(v => [v.k, v.min! < (/^📝/.test(v.t) ? 60 : 45)] as [string, boolean]))));
    const e = await Ricalcola.giro(rr, T, vincoli, occ, cede), c = corte(e), s = new Set<RigaR>(); if (![...c.values()].includes(true)) return e;
    const fai = (base: boolean) => Ricalcola.giro(rr, T, r => { const v = vincoli(r); return { ...v, nuovi: s.has(r) ? v.nuovi : undefined, ...(base ? { gradino: 1, oreFisse: undefined } : {}) }; }, occ, cede);
    let b = await fai(true); b.forEach(x => Ricalcola.resta(x) && s.add(x.r)); if (s.size) { const b1 = await fai(true); if (Ricalcola.voti(b1) < Ricalcola.voti(b)) b = b1; else s.clear(); }
    const o = rr.some(r => vincoli(r).gradino! > 1) ? await fai(false) : b, d = corte(o);   // senza tagli è lo stesso conto
    return [...c].some(([k, si]) => si && d.get(k) === false) ? o : e;
  }
  /** Apre la schermata. I minuti si contano su tutti gli argomenti, col taglio di «Ricalcola». `rifai` = il conto intero di «Ricalcola» (non salva), `conferma` = il suo «Conferma». */
  async function apri(rr: RigaR[], ore: number, occ: Promise<IntervalloOcc[]>, vincoli: (r: RigaR, o: number) => VincoliPianoAI, rifai: (ore: number, mano: boolean) => Promise<EsitoR[]>, conferma: () => Promise<boolean | void>, taglio: number, taglia: (g: number) => void): Promise<void> {
    const miei = new Set(rr.map(r => r.p.id)), liberi = (await occ).filter(o => !o.pid || !miei.has(o.pid)), era = rr.map(r => [r.via, r.ore] as const), ore0 = ore, cod = (r: RigaR) => r.p.vincoliAI.materiaCodice, materie = [...new Set(rr.map(cod))]; let ora: ArgomentoS[] = [];
    const gg = rr.map(r => Pianificatore.gradinoScelta(r.p)); if (taglio < 0 && gg.every(g => g === gg[0])) taglia(taglio = gg[0]);   // N128: un taglio solo, niente da distinguere
    let inUso = taglio;   // l'ultimo taglio il cui conto è riuscito
    const minuti = (q: Map<string, number>) => new Map([...q].map(([m, h]) => [m, h * 60] as [string, number]));
    const conOre = async (o: number, quote?: Map<string, number>) => { const e = await Ricalcola.giro(rr, o * 60, r => vincoli(r, o), liberi), disp = Math.round(e.reduce((t, x) => t + x.disp * margine(x.n.vincoliAI), 0) * 60); ore = o; ora = righe(e);
      const q = riparti(disp / 60, materie, quote); return { righe: ora, disp, quote: q, proposta: proposta(ora, disp, minuti(q)) }; };
    /** Che cosa dice il calendario vero di questa scelta. */
    const esito = (e: EsitoR[], scelti: Set<string>, quote: Map<string, number>): EsitoScelta => {
      const oggi = ymd(new Date()), via = new Set(e.flatMap(y => y.fuori.map(u => idS(y.r.p.id, u.uid)))), min = new Map<string, number>(), nonEntrati: string[] = [], inParte: EsitoScelta['inParte'] = []; let messi = 0;
      for (const y of e) for (const g of y.n.giorni) if (g.data >= oggi) for (const v of g.voci) if (v.uid && !Studio.stepFatto(v.k, y.n)) { const k = idS(y.r.p.id, v.uid); min.set(k, (min.get(k) || 0) + (v.min || 0)); }
      // entra solo in parte: un pezzo di lezione, o il quiz, senza posto. Sotto i 25 minuti sono ripassi brevi
      for (const x of ora) if (scelti.has(x.id) && quote.get(x.materia) !== 0) { const c = min.get(x.id) || 0; messi += c; if (!c && via.has(x.id)) nonEntrati.push(x.id); else if (x.minuti - c >= 25) inParte.push({ id: x.id, mancano: Math.round(x.minuti - c), lezione: via.has(x.id) && !x.lezioneFatta }); }
      const somma = (f: (y: EsitoR) => number) => Math.round(e.reduce((t, y) => t + f(y), 0) * 60);
      return { nonEntrati, inParte, messi, prove: Ricalcola.prove(e), avvisi: ContiRicalcolo.avanti(e).filter(t => !/simulazion/i.test(t) || /nuove/.test(t)), servono: somma(y => y.ore), disp: somma(y => y.disp) };   // avvisi: con le parole di «Ricalcola»; le prove hanno il loro elenco
    };
    // esame alle porte: niente da scegliere, il motivo lo dice «Ricalcola». Coi giorni contati da oggi, non quelli della creazione: un piano nato settimane fa, a 7 giorni dall'esame, aveva il pulsante e non apriva niente (01/01)
    if (rr.every(r => Pianificatore.chiuso({ ...r.p, vincoliAI: vincoli(r, ore) }, ymd(new Date())))) return void rifai(ore, false);
    const era0 = rr.some(r => r.ore != null) ? new Map(rr.map(r => [cod(r), r.ore || 0] as [string, number])) : undefined, x = await conOre(ore, era0), mia = salvata(x.righe, rr);
    // N128: coi tagli diversi fra i piani c'è una voce in più, quella di partenza: ognuno il suo, detto piano per piano
    // un taglio che qui non c'è (6 e 7) si perde con «Conferma»: si dice prima, nella riga sotto il menu
    const perso = (r: RigaR) => r.p.gradino?.g! > 5 ? '«' + Pianificatore.NOMI_G[r.p.gradino!.g] + '»' : '';
    const nomeT = (g: number) => g ? Pianificatore.NOMI_G[g] : 'Con tutti i ripassi', chi = (r: RigaR) => materie.length < rr.length ? r.p.titolo : nomeMateria(cod(r)), suoi = taglio < 0 ? [{ g: -1, nome: 'Com’è in ogni piano', testo: rr.map((r, i) => chi(r) + ': ' + nomeT(gg[i]).toLowerCase() + (perso(r) && ' (aveva ' + perso(r) + ')') + '.').join(' ') }] : [];
    const persi = taglio < 0 ? '' : rr.filter(perso).map(r => (rr[1] ? chi(r) : 'Il piano') + ' aveva ' + perso(r) + ': qui parte con tutti i ripassi.').join(' ');
    SceltaUI.apri({ ...x, prima: era0 && [...x.quote].some(([m, h]) => era0.get(m) !== h) ? era0 : undefined, scelti: mia || x.proposta, salvata: !!mia, ore, media7: media7(),
      taglio, tagli: [...suoi, ...[0, 2, 4, 5].map(g => ({ g, nome: nomeT(g), testo: g ? Ricalcola.TAGLI[g] : persi }))], conTaglio: (g, q) => { taglia(g); return conOre(ore, q).then(x => { inUso = g; return x; }, e => { taglia(inUso); throw e; }); }, conOre, conferma: async () => !!await conferma(),
      calcola: async (scelti, quote) => { for (const r of rr) { r.via = tolti(ora, scelti, r.p.id); r.ore = quote.get(cod(r)); } return esito(await rifai(ore, true), scelti, quote); },
      prova: (scelti, quote, vivo) => giroMano(rr, ore * 60, r => ({ ...vincoli(r, ore), fuori: tolti(ora, scelti, r.p.id), oreScelte: quote.get(cod(r)) }), liberi, () => new Promise((si, no) => setTimeout(() => vivo() ? si() : no(FERMO))))
        .then(e => vivo() ? esito(e, scelti, quote) : null, e => { if (e === FERMO) return null; throw e; }),
      chiusa: () => { taglia(taglio); rr.forEach((r, i) => { [r.via, r.ore] = era[i]; }); void rifai(ore0, false); } });
  }
  return { apri, giroMano, riparti, misura, righe, proposta, conto, gruppi, mancanti, media7, tolti, salvata };
})();
