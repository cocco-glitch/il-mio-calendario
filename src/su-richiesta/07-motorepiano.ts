// ============================================================
// 07-motorepiano.ts — 24/12 (ok utente, tetto 14 KB): calcolo dei piani, uscito da 07-pianificatore.ts parola per parola (chunk motore-piano.js).
// Modulo PURO come la parte che resta in app.js: niente DOM né rete. Si carica prima di piano-crea.js, piano-adatta.js e piano-mappa.js (lo fa `caricaChunk`).
// Al caricamento aggiunge le sue funzioni a `Pianificatore`: chi le usa non cambia.
// ============================================================
const MotorePiano = (() => {
  const {
    piu, diff, minDi, hhmm, clamp, arr1, limite, materiaSk, finestreLibere, finestraFinale, livelliDi, DIP_BASE, dipCronotipo, L, MATRICE_LIVELLI, livelloValido, configLivello,
    normalizzaProfilo, applicaGuardRailBiologici, picchiCircadiani } = PianificatoreBase;
  const BUFFER_DISP = 0.85;
  const MAX_TOKEN_MAPPA = 1800;
  const MOLT: Record<LivelloPartenzaAI, number> = { da_zero: 1, ripasso: 0.55, raffinamento: 0.35 };
  const QUOTE = [0.40, 0.25, 0.20, 0.15];      // L1 comprensione, L2 elaborazione, L3 applicazione, L4 transfer
  const QUOTA_RIPASSO = 0.15;                  // ripassi FSRS: 15% del tempo di L1
  const INTERVALLI = [1, 3, 7, 15];
  const BASE_S0: Record<string, number> = { stem_calcolo: 2.0, scienze_sperimentali: 2.5, umanistico_storico: 3.0, giuridico_economico: 2.8, lingue_letteratura: 2.2, informatica_coding: 2.4 };
  const NOMI_LIV = ['', 'Comprensione', 'Elaborazione', 'Applicazione', 'Transfer'];
  function segnaliIper(stats: any[], materia?: string): SegnaliIper {
    let ill = 0, luck = 0, n = 0, ok = 0; const errori: { sk: string; peso: number }[] = [];
    for (const s of stats || []) {
      if (!s || s.deleted || typeof s !== 'object') continue;
      const sk = String(s.sk || ''); if (materia && sk && materiaSk(s) !== materia) continue;
      const nn = Math.max(0, +s.n || 0), oo = clamp(+s.ok || 0, 0, nn); n += nn; ok += oo;
      const ne = s.neuro || {}, tag: string[] = Array.isArray(ne.tag) ? ne.tag : [], log: any[] = Array.isArray(s.confidenceLog) ? s.confidenceLog : [];
      const illLog = log.filter(t => t && t.livelloCertezza === 3 && t.corretto === false).length;
      const luckLog = log.filter(t => t && t.livelloCertezza === 1 && t.corretto === true).length;
      const illNeuro = tag.includes('illusione_competenza') || ne.ultimoCaso === 'illusione_competenza' ? 1 : 0;
      const luckNeuro = ne.daConsolidare || ne.ultimoCaso === 'lucky_guess' || tag.includes('lucky_guess') ? 1 : 0;
      const illLegacy = Math.max(+s.iper || 0, +s.illusioni || 0, +s.ipercorrezioni || 0, +(ne.illusioni || 0));
      const luckLegacy = Math.max(+s.lucky || 0, +s.luckyGuess || 0);
      const i = Math.max(illLog, illNeuro, illLegacy), l = Math.max(luckLog, luckNeuro, luckLegacy);
      ill += i; luck += l;
      const peso = (nn - oo) + 2 * i + l; if (peso > 0 && sk) errori.push({ sk, peso });
    }
    const tasso = n ? arr1(1 - ok / n) : 0;
    const top: string[] = []; for (const e of errori.sort((a, b) => b.peso - a.peso)) if (!top.includes(e.sk) && top.length < 5) top.push(e.sk);
    return { illusioni: ill, lucky: luck, tassoErrore: tasso, risposte: n, attiva: ill > 0 || tasso > 0.30, topErrori: top };
  }
  const giorniFin = (v: VincoliPianoAI) => v.giorniFinale == null ? 7 : v.giorniFinale;
  /** 28/12 (R43): `inizio` = settimana finale scelta alla creazione (simulazioni e cumulativi restano dove sono); `fineNuovi` = ultimo giorno per le lezioni nuove, che «Ricalcola» può portare più avanti (`v.nuovi`). */
  const finDi = (v: VincoliPianoAI) => ({ inizio: finestraFinale(v.dataTarget, giorniFin(v)).inizio, fineNuovi: finestraFinale(v.dataTarget, Math.min(giorniFin(v), v.nuovi ?? 30)).fineNuovi });
  /** I minuti che le lezioni nuove lasciano a simulazioni (120), revisioni e cumulativi (90) dentro la settimana finale. */
  const riservaDi = (v: VincoliPianoAI, d: string) => v.nuovi == null || d < finDi(v).inizio || diff(d, v.dataTarget) < 2 ? 0 : diff(d, v.dataTarget) % 3 ? 90 : 120;
  /** 23/12: siamo già nella settimana finale, niente argomenti nuovi. */
  const chiuso = ({ vincoliAI: v }: PkPianoAI, oggi: string) => finDi(v).fineNuovi < oggi;
  /** Scout B2 19/12: settimana finale proporzionale ai giorni rimasti, decisa alla creazione del piano e salvata nei vincoli; si ricalcola solo se «Ore e livello» sposta la data (B2, 20/12).
   *  30 % dei giorni da oggi all'esame, tra 2 e 7: 9 giorni → 3, 15 → 5, da 23 in su → 7. Con 7 fissi un esame a 9 giorni lasciava 0 h agli argomenti nuovi. */
  const giorniFinaleDi = (oggi: string, esame: string): number => {
    const g = Math.round((Date.parse(esame + 'T12:00:00Z') - Date.parse(oggi + 'T12:00:00Z')) / 864e5);
    return Number.isFinite(g) ? clamp(Math.round(g * 3 / 10), 2, 7) : 7;
  };
  const PAUSA_MIN = 5;
  /** Un impegno allungato di `m` minuti prima e dopo, dentro lo stesso giorno. */
  const scosta = (o: IntervalloOcc, m: number) => ({ inizio: o.inizio.slice(0, 11) + hhmm(Math.max(0, minDi(o.inizio.slice(11)) - m)), fine: o.fine.slice(0, 11) + hhmm(Math.min(1439, minDi(o.fine.slice(11)) + m)) });
  /** 23/12: ore che il piano può davvero usare per gli argomenti (fino all'ultimo giorno di argomenti nuovi, tolte le pause e il margine del piano):
   *  il numero che si legge in «Ricalcola». Le soglie di fattibilità restano su `oreDisponibili`. */
  function oreUsabili(v: VincoliPianoAI, f: FattibilitaAI): number {
    const b = applicaGuardRailBiologici(v.livelloIntensita || 2, v.profiloBio, v.personalizzata), fine = finDi(v).fineNuovi, p = v.personalizzata ? PAUSA_MIN : b.pausaMin;
    return f.giorni.reduce((t, g) => { const m = Math.min(g.minuti * (1 - f.bufferPct), g.finestre.reduce((s, [x, y]) => s + y - x, 0) * b.bloccoMin / (b.bloccoMin + p)); return t + (g.data > fine || g.leggero || m < 30 ? 0 : Math.max(0, m - riservaDi(v, g.data))); }, 0) / 60;
  }
  /** Capacità giorno per giorno da oggi a target−1 (target−1 = giorno leggero, massimo 60 minuti). */
  /** N93: gli impegni divisi per giorno, nello stesso ordine, e le finestre libere già trovate. Prima ogni giorno riscorreva tutto il calendario, a ogni passaggio: due terzi del tempo di «Ricalcola».
   *  Vale finché l'elenco è lo stesso: chi lo allunga (un piano appena messo) cambia la lunghezza e si rifà. */
  const divisi = new WeakMap<IntervalloOcc[], { n: number; k: string; g: Map<string, IntervalloOcc[]>; f: Map<string, [number, number][]> }>();
  function perG(l: IntervalloOcc[], da: string, a: string) {
    const n = l.length, k = da + a, c = divisi.get(l); if (c?.n === n && c.k === k) return c;
    const g = new Map<string, IntervalloOcc[]>(), x = { n, k, g, f: new Map<string, [number, number][]>() }; divisi.set(l, x);
    for (const o of l) { const i = o.inizio.slice(0, 10), f = o.fine.slice(0, 10); for (let d = i > da ? i : da; d <= f && d <= a; d = piu(d, 1)) { const y = g.get(d); y ? y.push(o) : g.set(d, [o]); } }
    return x;
  }
  function capacita(v: VincoliPianoAI, oggi: string, occ: IntervalloOcc[], altri?: (d: string) => number, adesso?: string): GiornoCapacita[] {
    const tutti = occ; if (adesso) occ = occ.concat({ inizio: oggi + 'T00:00', fine: oggi + 'T' + adesso });   // B1: oggi, niente finestre già passate
    const out: GiornoCapacita[] = [], fine = piu(v.dataTarget, -1), tetto = Math.max(0.5, +v.maxOreGiorno || 2) * 60;
    const q0 = +v.quota! > 0 && +v.quota! < 1 ? +v.quota! : 0, gr = new Set(v.gruppo || []), occG = q0 && gr.size ? occ.filter(o => !o.pid || !gr.has(o.pid)) : occ;
    // la quota è di studio: ogni blocco porta la sua pausa (BRAC), che occupa la giornata come lo studio (blocco 45′ + 10′ → × 45/55)
    const bio = q0 && v.livelloIntensita ? applicaGuardRailBiologici(v.livelloIntensita, v.profiloBio, v.personalizzata) : null, q = bio ? q0 * bio.bloccoMin / (bio.bloccoMin + bio.pausaMin) : q0;
    // 23/12: con la «Personalizzata» anche fra un piano e l'altro c'è almeno la pausa minima
    const chiave = JSON.stringify([v.finestreSettimanali, limite(v), v.personalizzata, adesso]), io = perG(tutti, oggi, fine);
    const libere = (d: string): [number, number][] => { const k = d + chiave; let f = io.f.get(k); if (!f) io.f.set(k, f = finestreLibere(v, d, (io.g.get(d) || []).map(o => v.personalizzata && o.pid ? { ...o, ...scosta(o, PAUSA_MIN) } : o).concat(occ.slice(tutti.length)))); return f; };
    const messi: Record<string, number> = {}; if (v.giornata) for (const o of occ) if (o.pid) { const d = o.inizio.slice(0, 10); messi[d] = (messi[d] || 0) + minDi(o.fine.slice(11)) - minDi(o.inizio.slice(11)); }
    const somma = (f: [number, number][]) => f.reduce((s, x) => s + x[1] - x[0], 0);
    for (let d = oggi; d <= fine; d = piu(d, 1)) {
      const fin = libere(d), lib = somma(fin), al = Math.max(0, altri ? altri(d) || 0 : 0);
      const leggero = d === fine, max = leggero ? 60 : tetto;
      // piani-equità: con la quota, la sua parte dei minuti liberi del giorno senza i piani del gruppo (e senza gli altri piani)
      const parte = q ? Math.round(q * Math.max(0, (occG === occ ? lib : somma(finestreLibere(v, d, occG))) - al)) : Infinity;
      out.push({ data: d, finestre: fin, minuti: Math.max(0, Math.min(lib, max - al, parte)), leggero, ...(v.giornata && al > (messi[d] || 0) ? { poi: al - (messi[d] || 0) } : {}) });
    }
    return out;
  }
  /** 156: ripassi FSRS per unità (4; 1 in G4; 0 da G5). */
  const nRip = (v: VincoliPianoAI): number => v.taglio && v.taglio.ripassi != null ? v.taglio.ripassi : 4;
  /** 156 G7: fattore di compressione del livello l di un'unità (L1 lezione, gli altri quiz). */
  const zLiv = (u: UnitaAI, l: number): number => { const z = l === 1 ? u.zL1 : u.zQ; return z == null ? 1 : clamp(z, 0, 1); };
  /** 23/12: un argomento col quiz andato male (sotto il 60% di giuste, «uid~D» in `fatti`) tiene almeno questi ripassi con qualunque taglio. 0 = decide solo il taglio. */
  const RIPASSI_DEBOLI = 2;
  /** B2: minuti di UN ripasso FSRS = quota ripasso di L1 divisa sugli intervalli, minimo 5 (prima 15: 4 ripassi × 15 min per unità
   *  valevano quasi quanto lo studio nuovo e riempivano i giorni corti). */
  const minRipasso = (u: UnitaAI, molt: number) => Math.max(5, Math.round((u.minutiBase || 0) * molt * QUOTE[0] * QUOTA_RIPASSO / 20) * 5);
  /** U-208 (09/12): con `maxB` (blocco massimo dei giorni veri) le ore si contano come le mette il calendario: ogni livello in
   *  blocchi fino a maxB minuti (`pezzi`, lunghi quanto il contenuto dal 20/12). Coi minuti grezzi un'unità di 3 pagine valeva 30′, ma nel calendario 4 blocchi da 30′:
   *  la stima diceva «ottimale» (115 h su 173) e il piano usciva «critico» con 9 unità mai iniziate. */
  /** 157 fase 4 (utente «livelli uniti nelle unità brevi»): un livello sotto i 15′ si fa nella stessa sessione di quello prima (se il
   *  primo gruppo è sotto i 15′, ci entra anche quello dopo). Prima ogni livello aveva un blocco minimo di 30′: un'unità di 1 pagina
   *  valeva 4 × 30′ = 120′ in calendario, quasi come una di 18 pagine (176′). l = primo livello del gruppo, f = ultimo. */
  function gruppiLiv(u: UnitaAI, LV: number[], m: number): { l: number; f: number; min: number }[] {
    const g: { l: number; f: number; min: number }[] = [];
    for (const l of LV) {
      const x = Math.max(0, +u.minutiBase || 0) * m * QUOTE[l - 1] * zLiv(u, l), p = g[g.length - 1];
      if (p && (x < 15 || p.min < 15)) { p.f = l; p.min += x; } else g.push({ l, f: l, min: x });
    }
    return g;
  }
  /** I minuti di un argomento come li mette il calendario, in blocchi fino a maxB. */
  function minutiUnita(u: UnitaAI, v: VincoliPianoAI, maxB: number, seg?: SegnaliIper | null, obiettivo?: number, ripassi = nRip(v)): number {
    const m2 = (MOLT[v.livelloPartenza] || 1) * (seg && seg.attiva ? 1.2 : 1);   // come compilaTimelineNeuro
    return gruppiLiv(u, livelliDi(v, clamp(obiettivo || v.livelloObiettivo || 4, 1, 4)), m2).reduce((t, g) => { const x = pezzi(g.min, maxB); return g.min ? t + x.n * x.m : t; }, 0) + minRipasso(u, m2) * ripassi;
  }
  /** N93: i minuti che mancano a ogni argomento, interi (le ore arrotondate a 0,1 non si possono sommare). Solo i ripassi ancora da fare (D, 01/01: contati tutti, in un piano vecchio la stima era piu' alta del vero e la proposta lasciava fuori argomenti che ci stavano). */
  const minutiPer = (v: VincoliPianoAI, unita: UnitaAI[], f: FattibilitaAI, fatti: NonNullable<DipPianificatore['fatti']>): Map<string, number> => {
    const mb = bloccoStima(v, f.giorni), mancano = (u: UnitaAI) => [1, 2, 3, 4].filter(i => i <= Math.max(nRip(v), fatti[u.uid + '~D'] ? RIPASSI_DEBOLI : 0) && !fatti[u.uid + '~R' + i]).length;
    return new Map(resta(unita, v, fatti).map(u => [u.uid, u.minutiBase ? minutiUnita(u, v, mb, null, undefined, mancano(u)) : 0] as [string, number])); };
  /** Gli argomenti senza posto. N93: con la scelta a mano anche quelli con la lezione fatta e nessun quiz in calendario, se no uno scelto spariva senza essere nominato; mai quelli tolti apposta. */
  function nonEntrati(n: PkPianoAI, tutte: UnitaAI[], f: FattibilitaAI, s: { fatti: DipPianificatore['fatti']; ritmo: number }, oggi: string, fatto: (k: string, p: PkPianoAI) => unknown): UnitaAI[] {
    const t = n.vincoliAI.fuori; if (n.vincoliAI.oreScelte === 0) return [];   // materia a 0 ore: non è «non ci sta»
    const via = new Set((n.lezioniFuori || []).concat((n.unitaFuori || []).map(u => u.uid)));
    if (t) { const ci = new Set(n.giorni.flatMap(g => g.data < oggi ? [] : g.voci.map(v => v.isRipassoFSRS || fatto(v.k, n) ? '' : v.uid))); minutiPer(n.vincoliAI, tutte.map(u => ({ ...u, minutiBase: u.minutiBase * s.ritmo })), f, s.fatti!).forEach((m, u) => { if (m && !ci.has(u)) via.add(u); }); }
    return tutte.filter(u => via.has(u.uid) && !t?.includes(u.uid));
  }
  function oreNecessarie(unita: UnitaAI[], v: VincoliPianoAI, seg?: SegnaliIper | null, obiettivo?: number, maxB?: number): number {
    if (maxB) return arr1((unita || []).reduce((s, u) => s + minutiUnita(u, v, maxB, seg, obiettivo), 0) / 60);
    const ob = clamp(obiettivo || v.livelloObiettivo || 4, 1, 4), LV = livelliDi(v, ob), nr = nRip(v);   // 156: livelli e ripassi del gradino
    const molt = MOLT[v.livelloPartenza] || 1;
    // B2: i ripassi si contano con i minuti reali che avranno nel calendario (minimo 5 ciascuno, 4 per unità), non con la sola quota teorica
    return arr1((unita || []).reduce((s, u) => s + Math.max(0, +u.minutiBase || 0) * molt * LV.reduce((t, l) => t + QUOTE[l - 1] * zLiv(u, l), 0) + minRipasso(u, molt) * nr, 0) / 60 * (seg && seg.attiva ? 1.2 : 1));
  }

  // ---------- Stadio 1: fattibilità (0 token) ----------
  type CtxFatt = { oggi: string; adesso?: string; occupato?: IntervalloOcc[]; minutiAltriPiani?: (d: string) => number; segnali?: SegnaliIper | null;
    /** 23/12: lavoro già fatto, e il calendario vero: true se lascia fuori delle lezioni (la stima non dice «ci sta» da sola). */
    fatti?: DipPianificatore['fatti']; fuori?: (v: VincoliPianoAI, u: UnitaAI[], f: FattibilitaAI) => boolean };
  /** Ore disponibili per gli argomenti nuovi (fino a fineNuovi, buffer 85%) e capacità giorno per giorno. */
  function misura(v: VincoliPianoAI, ctx: CtxFatt): { giorni: GiornoCapacita[]; disp: number; n: number } {
    const giorni = capacita(v, ctx.oggi, ctx.occupato || [], ctx.minutiAltriPiani, ctx.adesso), fin = finDi(v);
    // blocco 6: il tempo per gli argomenti si conta solo fino a fineNuovi (la settimana finale è per ripasso e simulazioni)
    // B2: un giorno con meno di 30 minuti utili non ospita nessun blocco → non conta come disponibile
    const conta = giorni.filter(g => g.data <= fin.fineNuovi && utile(g.minuti, 0.1));
    return { giorni, disp: arr1(conta.reduce((s, g) => s + Math.max(0, g.minuti - riservaDi(v, g.data)), 0) / 60 * BUFFER_DISP), n: conta.length };
  }
  const SERRATO = 1.15, PRIMA_ORA = 7 * 60;
  const oreIt = (x: number) => String(arr1(x)).replace('.', ',');
  /** U-186: finestre allungate di `extra` minuti: prima la fine fino al limite serale, poi l'inizio fino alle 7:00 (il rimedio non
   *  sposta mai lo studio più tardi del limite scelto: il sonno dopo lo studio aiuta a fissarlo). */
  function allarga(v: VincoliPianoAI, extra: number): FinestraSettimanale[] {
    const lim = limite(v);
    return v.finestreSettimanali.map(f => {
      const a = minDi(f.oraInizio), b = minDi(f.oraFine), e = Math.min(b, lim), e2 = Math.min(lim, e + extra), a2 = Math.max(Math.min(a, PRIMA_ORA), a - (extra - (e2 - e)));
      return { ...f, oraInizio: hhmm(a2), oraFine: hhmm(Math.max(b, e2)) };
    });
  }
  /** U-186: rimedio «più minuti» simulato sulla capacità vera. Prima alzava solo le ore al giorno: se il tetto erano le finestre il piano
   *  restava critico a ogni «Crea» (ciclo senza uscita). Ora prova, per ogni aggiunta, solo ore, solo finestre, entrambe; sceglie la
   *  più piccola che porta il piano almeno a «serrato». Se nemmeno il massimo (ore del livello più alto concesso, finestre 7:00–limite)
   *  basta, il rimedio non si propone. */
  function rimedioMinuti(v: VincoliPianoAI, unita: UnitaAI[], ctx: CtxFatt, disp: number): RimedioAI | null {
    const nec = oreNecessarie(unita, v, ctx.segnali, undefined, bloccoStima(v, misura(v, ctx).giorni)), cap = v.personalizzata ? 14 : Math.min(10, configLivello(applicaGuardRailBiologici(3, v.profiloBio).livello).oreRealiMax);   // 14/12: Personalizzata, rimedi fino a 14 h
    const basta = (x: VincoliPianoAI) => nec / Math.max(0.5, misura(x, ctx).disp) <= SERRATO;
    const ore = (e: number) => Math.max(v.maxOreGiorno, Math.min(cap, (+v.maxOreGiorno || 2) + e / 60));
    const prove = (e: number): VincoliPianoAI[] => [{ ...v, maxOreGiorno: ore(e) }, { ...v, finestreSettimanali: allarga(v, e) }, { ...v, maxOreGiorno: ore(e), finestreSettimanali: allarga(v, e) }];
    const MAX = 17 * 60;
    if (!prove(MAX).some(basta)) return null;
    let lo = 0, hi = MAX;   // ricerca binaria del minimo `extra` (a passi di 15′) per cui almeno una prova basta
    while (hi - lo > 15) { const m = Math.round((lo + hi) / 30) * 15; if (prove(m).some(basta)) hi = m; else lo = m; }
    const x = prove(hi).find(basta)!, f0 = x.finestreSettimanali[0], mx = misura(x, ctx);
    const oreN = x.maxOreGiorno !== v.maxOreGiorno, finN = JSON.stringify(x.finestreSettimanali) !== JSON.stringify(v.finestreSettimanali);
    const guadagno = Math.max(5, Math.round((mx.disp - disp) * 60 / BUFFER_DISP / Math.max(1, mx.n) / 5) * 5);   // minuti in più per giorno di studio
    return { tipo: 'piu_minuti', minutiExtra: guadagno, ...(oreN ? { maxOreGiorno: x.maxOreGiorno } : {}), ...(finN ? { finestre: x.finestreSettimanali } : {}),
      testo: 'Studia circa ' + guadagno + ' minuti in più al giorno: ' + [oreN ? 'fino a ' + oreIt(x.maxOreGiorno) + ' h' : '', finN && f0 ? 'dalle ' + f0.oraInizio + ' alle ' + hhmm(Math.min(minDi(f0.oraFine), limite(x))) : ''].filter(Boolean).join(', ') + '.' };
  }

  /** U-208: blocco massimo che userà compilaTimelineNeuro (giorni fino a fineNuovi, buffer 10%, blocco del livello di intensità). */
  function bloccoStima(v: VincoliPianoAI, giorni: GiornoCapacita[]): number {
    const fin = finDi(v), m = bloccoMax(giorni.filter(g => g.data <= fin.fineNuovi), 0.10);
    return v.livelloIntensita ? Math.min(m, applicaGuardRailBiologici(v.livelloIntensita, v.profiloBio, v.personalizzata).bloccoMin) : m;
  }

  // ---------- Stadio 1: fattibilità (0 token) ----------
  function calcolaFattibilita(v: VincoliPianoAI, unita: UnitaAI[], ctx: CtxFatt): FattibilitaAI {
    const { giorni, disp } = misura(v, ctx), fin = finDi(v), mb = bloccoStima(v, giorni), nec = oreNecessarie(unita, v, ctx.segnali, undefined, mb);
    const rapporto = arr1(nec / Math.max(0.5, disp));
    // v0.55.1: data obiettivo oggi, domani o già passata → non c'è nessun giorno di studio nuovo (target−1 è leggero)
    const vicina = v.dataTarget <= piu(ctx.oggi, 1) || fin.fineNuovi < ctx.oggi;   // blocco 6: esame entro la finestra = niente giorni per argomenti nuovi
    const stato: StatoFattibilita = vicina ? 'critico' : rapporto <= 0.90 ? 'ottimale' : rapporto <= SERRATO ? 'serrato' : 'critico';
    // U-186: finestre oltre il limite serale → la parte dopo non conta, e si dice (prima il taglio era silenzioso)
    const fineMax = Math.max(0, ...(v.finestreSettimanali || []).map(f => minDi(f.oraFine))), taglioSera = fineMax > limite(v) ? hhmm(fineMax) : undefined;
    const rimedi: RimedioAI[] = [];
    if (stato === 'critico') {
      const lavoro = Math.max(1, giorni.filter(g => !g.leggero).length), mancano = Math.max(0, nec - disp);
      const sopr = oreNecessarie(unita, v, ctx.segnali, 1, mb);
      // obiettivo già L1: la sopravvivenza non toglie nulla e non si propone; se le ore arrotondate coincidono, un decimale
      const ore = Math.round(sopr) === Math.round(nec) ? oreIt : (x: number) => String(Math.round(x));
      if (sopr < nec - 0.05) rimedi.push({ tipo: 'sopravvivenza', livelloObiettivo: 1, testo: 'Modalità Sopravvivenza: solo comprensione (L1) + ripassi, circa ' + ore(sopr) + ' h invece di ' + ore(nec) + ' h.' });
      if (taglioSera && !vicina) {
        const piuSera = arr1(misura({ ...v, limiteSera: taglioSera }, ctx).disp - disp);
        if (piuSera > 0) rimedi.push({ tipo: 'sera', limiteSera: taglioSera, testo: 'Studia anche dopo le ' + hhmm(limite(v)) + ', fino alle ' + taglioSera + ' (+' + oreIt(piuSera) + ' h).' });
      }
      const pm = vicina ? null : rimedioMinuti(v, unita, ctx, disp);
      if (pm) rimedi.push(pm);
      const media = Math.max(0.25, disp / lavoro), giorniInPiu = Math.max(1, Math.ceil(mancano / media));
      const nuova = piu(vicina ? piu(ctx.oggi, 1) : v.dataTarget, giorniInPiu);   // mai una data nel passato
      rimedi.push({ tipo: 'sposta_data', nuovaData: nuova, testo: 'Sposta la data obiettivo al ' + nuova + ' (+' + giorniInPiu + ' giorni).' });
      // blocco 6: emergenza = settimana finale di 3 giorni, mai applicata da sola (decisione utente 26/11)
      if (giorniFin(v) > 3 && v.dataTarget > piu(ctx.oggi, 3)) rimedi.push({ tipo: 'finale_breve', giorniFinale: 3, testo: 'Piano d\'emergenza: settimana finale di 3 giorni invece di ' + giorniFin(v) + ' (solo se confermi).' });
    }
    return { stato, rapporto, oreNecessarie: nec, oreDisponibili: disp, bufferPct: stato === 'serrato' ? 0.08 : stato === 'ottimale' ? 0.10 : 0, extraIper: !!(ctx.segnali && ctx.segnali.attiva), giorni, rimedi, ...(taglioSera ? { taglioSera } : {}) };
  }

  // ---------- Stadio 2: struttura delle fonti (indice locale, 0 token) ----------
  /** Scarto tra pagina stampata e pagina del PDF (copertine, estratti di un capitolo): numero a inizio o fine pagina,
   *  stesso scarto su ≥ 3 pagine e su almeno metà di quelle numerate. undefined = non stimabile (si usano i numeri stampati). */
  function scartoPagine(pagine: { n: number; testo: string }[]): number | undefined {
    const voti = new Map<number, number>(); let numerate = 0;
    for (const { n, testo } of pagine) {
      const t = String(testo || '').replace(/\s+/g, ' ').trim(), c = new Set<number>();
      const x = /^(\d{1,4})\b/.exec(t), y = /\b(\d{1,4})$/.exec(t);
      if (x) c.add(n - +x[1]); if (y) c.add(n - +y[1]);
      if (c.size) numerate++;
      c.forEach(d => voti.set(d, (voti.get(d) || 0) + 1));
    }
    let best: number | undefined, nb = 0; voti.forEach((v, d) => { if (v > nb) { nb = v; best = d; } });
    return nb >= 3 && nb * 2 >= numerate ? best : undefined;
  }
  const pulisci = (s: unknown) => String(s == null ? '' : s).replace(/[|\r\n]+/g, ' ').replace(/\s+/g, ' ').trim();   // anche per MappaPiano (voce 4b: un solo pulisci)
  /** Fallback offline: una unità per riga della struttura, catena lineare di prerequisiti. */
  function unitaDaStruttura(struttura: string): UnitaAI[] {
    const out: UnitaAI[] = [];
    for (const r of String(struttura || '').split('\n')) {
      const p = r.split('|').map(x => x.trim()); if (p.length < 4 || !p[3]) continue;
      const m = /^(\d+)-(\d+)$/.exec(p[2]), a = m ? +m[1] : 1, b = m ? Math.max(+m[1], +m[2]) : a;
      const uid = 'U' + (out.length + 1), app = applicazioniDaTitolo(p[3], m ? b - a + 1 : undefined);
      out.push({ uid, titolo: p[3].slice(0, 120), prereq: out.length ? [out[out.length - 1].uid] : [], densita: 3,
        minutiBase: clamp((b - a + 1) * 8, 30, 240), fileId: p[0], nomeFile: p[1], pagine: m ? [a, b] : undefined, concettiChiave: [], ...(app ? { applicazioni: app } : {}),
        ...(p[4] ? { num: p[4] } : {}), ...(p[5] ? { sezione: p[5] } : {}) });
    }
    return out;
  }
  /** A2: titolo da sezione applicativa (esercizi, esempi, casi, problemi, laboratorio; anche in inglese) → applicazioni stimate:
   *  una ogni 3 pagine (da 1 a 10), 2 se le pagine non sono note. Altrimenti 0: la teoria non riceve applicazioni inventate. */
  const RE_APPLICAZIONI = /(^|[^\p{L}])(applicazion|eserciz|esercitazion|esempi|casi\s|caso\s|problemi|laborator|exercis|application|case stud|examples?\b|worked|problems\b|practice)/iu;
  function applicazioniDaTitolo(titolo: string, pagine?: number): number {
    if (!RE_APPLICAZIONI.test(' ' + String(titolo || '') + ' ')) return 0;
    return pagine && pagine > 0 ? clamp(Math.ceil(pagine / 3), 1, 10) : 2;
  }

  // ---------- Stadio 3: mapping del curriculum → chunk piano-mappa.js (MappaPiano) ----------

  // ---------- Stadio 4: timeline (Kahn + livelli L1–L4 + FSRS) ----------
  /** 157 fase 4: ordine del foglio. Le sezioni del foglio vanno in calendario nel loro ordine; dentro una sezione resta l'ordine del
   *  libro (i prerequisiti riordinano solo lì). Un'unità tenuta senza voce (capitolo citato) segue quella che la precede nel libro.
   *  Prerequisiti: catena lineare nel nuovo ordine. Senza sezioni l'ordine resta quello del libro. */
  /** 157 allineamento 4: a ogni unità le pagine delle sue voci trovate (al massimo 8), solo se cadono dentro la sezione. */
  function fuoco(unita: UnitaAI[], voci: VoceProgramma[]): UnitaAI[] {
    return unita.map(u => { const r = [...new Set(voci.filter(v => v.stato !== 'assente' && u.pagine && v.unita.includes(u.uid) && v.pagina! >= u.pagine[0] && v.pagina! <= u.pagine[1]).map(v => v.pagina!))].sort((a, b) => a - b).slice(0, 8); return r.length ? { ...u, richieste: r } : u; });
  }
  function ordinaFoglio(unita: UnitaAI[], voci: VoceProgramma[]): UnitaAI[] {
    const s = new Map<string, number>(); let k = 0;
    for (const v of voci) if (v.sezione) for (const u of v.unita) s.set(u, Math.min(s.get(u) || 1e9, v.sezione));
    if (!s.size) return unita;
    return unita.map((u, i) => ({ u, i, k: k = s.get(u.uid) || k })).sort((a, b) => a.k - b.k || a.i - b.i).map((x, i, A) => ({ ...x.u, prereq: i ? [A[i - 1].u.uid] : [] }));
  }
  /** Ordine topologico: tra le unità pronte prima le prioritarie (errori), poi la densità più alta (o la chiave `rango`, voce 4b). */
  function ordineTopologico(unita: UnitaAI[], rango?: (u: UnitaAI) => number): UnitaAI[] {
    const per = new Map(unita.map(u => [u.uid, u])), grado = new Map(unita.map(u => [u.uid, u.prereq.filter(p => per.has(p)).length]));
    const fatti = new Set<string>(), out: UnitaAI[] = [];
    const chiave = rango || ((u: UnitaAI) => (u.priorita ? 0 : 1) * 10 - u.densita);
    while (out.length < unita.length) {
      const pronte = unita.filter(u => !fatti.has(u.uid) && (grado.get(u.uid) || 0) === 0).sort((a, b) => chiave(a) - chiave(b) || unita.indexOf(a) - unita.indexOf(b));
      const u = pronte[0] || unita.find(x => !fatti.has(x.uid))!;   // ciclo: si spezza nell'ordine originale
      fatti.add(u.uid); out.push(u);
      for (const x of unita) if (x.prereq.includes(u.uid)) grado.set(x.uid, Math.max(0, (grado.get(x.uid) || 0) - 1));
    }
    return out;
  }
  const logicaDi = (v: VincoliPianoAI, unita: UnitaAI[]) => v.logica && v.logica !== 'corso' && unita.some(u => u.arg) ? v.logica : '';
  function ordineLogica(unita: UnitaAI[], lg: string): UnitaAI[] {
    if (!lg || lg === 'corso') return ordineTopologico(unita);
    const pos = new Map<string, number>(), primo = new Map<string | undefined, number>();
    unita.forEach((u, i) => { pos.set(u.uid, i); if (!primo.has(u.arg)) primo.set(u.arg, i); });
    return ordineTopologico(sanitizzaPrereq(unita.map(u => u.dip ? { ...u, prereq: u.dip } : u)),
      u => (u.priorita ? 0 : 1e6) + (lg === 'argomento' ? primo.get(u.arg)! * 1e3 : 0) + pos.get(u.uid)!);
  }
  /** v0.55.1 — anti-ciclo: toglie i prerequisiti che puntano a unità successive nell'ordine di Kahn (archi all'indietro
   *  di un ciclo U1↔U2) e quelli inesistenti. Senza, le unità in ciclo non avrebbero mai L1 «pronta». Copia, non muta. */
  function sanitizzaPrereq(unita: UnitaAI[]): UnitaAI[] {
    const pos = new Map(ordineTopologico(unita).map((u, i) => [u.uid, i]));
    return unita.map(u => ({ ...u, prereq: (u.prereq || []).filter((p, i, a) => p !== u.uid && pos.has(p) && pos.get(p)! < pos.get(u.uid)! && a.indexOf(p) === i) }));
  }
  const s0 =(arch: string, densita: number, errori: boolean) => arr1((BASE_S0[arch] || 2.5) * (1.25 - 0.12 * densita) * (errori ? 0.65 : 1));
  /** Ancoraggi di ripasso. Con «iv» (curva FSRS di Ripassi) gli intervalli si allungano/accorciano secondo la
   *  ritenzione r rispetto al riferimento 0,90; senza, restano quelli di base (modulo puro nei test). */
  function intervalliFsrs(S0: number, r = 0.9, iv?: (s: number, r: number) => number): number[] {
    const k = iv && r !== 0.9 ? clamp(iv(100, r) / Math.max(1, iv(100, 0.9)), 0.4, 2) : 1;
    const f = clamp(S0 / 2.5, 0.6, 1.4) * k, out: number[] = [];
    for (const g of INTERVALLI) out.push(Math.max(out.length ? out[out.length - 1] + 1 : 1, Math.round(g * f)));
    return out;
  }
  interface Compito { u: UnitaAI; liv: 1 | 2 | 3 | 4; fino: number; parte: number; parti: number; min: number; ordine: number; intero?: [number, number, number?]; }
  /** Blocchi fino a max minuti (max 50; meno se i giorni del piano hanno poco tempo utile: un blocco più lungo non entrerebbe mai). */
  /** U-208 (09/12): con n arrotondato per difetto e m tagliato a `max` i minuti si perdevano (L2 da 37,5′ in un blocco da 31′ dopo
   *  il de-load): se n blocchi da `max` non bastano se ne aggiunge uno.
   *  u187 (20/12, scelta (c) dell'utente): i pezzi sono lunghi quanto il contenuto, senza il minimo di 30. Prima 22′ diventavano
   *  un blocco da 30′ e 38′ con max 30 diventavano 2×30′: 9,8 % di minuti in più nel piano, che sparivano al primo ricalcolo.
   *  Minimo 5′, come i ripassi (minRipasso): un'unità da 0 minuti dava una voce da 0′, «raffinamento» voci da 2′. */
  const pezzi = (min: number, max = 50) => { let n = Math.max(1, Math.round(min / (max - 5))); if (n * max < min) n = Math.ceil(min / max);
    return { n, m: Math.max(5, Math.min(max, Math.round(min / n))) }; };
  /** B2: tempo utile di un giorno (al netto del buffer); sotto i 30 minuti non ci sta nessun blocco e non conta. */
  const utile = (min: number, buffer: number) => (min = Math.floor(min * (1 - buffer))) < 30 ? 0 : min;
  /** B2: blocco massimo = 25° percentile del tempo utile dei giorni di lavoro meno 10 minuti per i ripassi, tra 30 e 50 minuti. */
  const bloccoMax = (giorni: GiornoCapacita[], buffer: number, u = giorni.filter(g => !g.leggero).map(g => utile(g.minuti, buffer)).filter(x => x).sort((a, b) => a - b)) => clamp(u[(u.length - 1) >> 2] - 10 || 50, 30, 50);

  /** Quota già fatta (0–1) dei livelli `lv` di un'unità, pesata con i minuti dei livelli. */
  function quotaFatta(fatti: NonNullable<DipPianificatore['fatti']>, uid: string, lv: number[]): number {
    let t = 0, n = 0; for (const l of lv) { const x = fatti[uid + '~L' + l]; n += QUOTE[l - 1]; if (x) t += QUOTE[l - 1] * clamp(x.quota, 0, 1); } return n ? t / n : 0;
  }
  /** B: si misura solo il lavoro che manca, sui livelli che il piano ha davvero (23/12: senza il livello 2 un'unità finita contava ancora il 25%). */
  const resta = (u: UnitaAI[], v: VincoliPianoAI, fatti?: DipPianificatore['fatti']): UnitaAI[] =>
    fatti ? u.map(x => ({ ...x, minutiBase: x.minutiBase * (1 - quotaFatta(fatti, x.uid, livelliDi(v, clamp(v.livelloObiettivo || 4, 1, 4)))) })) : u;

  /** 23/12: minuti di studio che mancano (per dividere la giornata fra più piani). */
  /** 28/12 (R43.d): quanto del livello coprono le voci finite, quando le altre parti sono uscite dal piano. Si ripercorrono i ricalcoli («.rN») in ordine: una parte vale 1/N, contando da
   *  ciò che era già fatto a quel ricalcolo (`intero[2]`); la prima finisce quella a metà. I piani di prima del 28/12 non hanno quel numero: si usa ciò che risulta fin lì, e in dubbio il livello è iniziato. */
  function quotaParti(l: VocePianoAI[] = []): number {
    const rev = (v: VocePianoAI) => +(/\.r(\d+)$/.exec(v.k) || [])[1]! || 0; let q = 0;
    for (const r of [...new Set(l.map(rev))].sort((a, b) => a - b)) { const vv = l.filter(v => rev(v) === r), q0 = q = Math.max(q, ...vv.map(v => v.intero?.[2] || 0));
      for (const v of vv) { const [, p, n] = (/~L\d-\d+(\.r\d+)?$/.test(v.k) && /\((\d+)\/(\d+)\)$/.exec(v.t) || [0, 1, 1]).map(Number); q += v.intero && p === Math.floor(q0 * n + 1e-9) + 1 ? p / n - q0 : 1 / n; } }
    return q > .99 ? 1 : q;
  }
  const daFare = (v: VincoliPianoAI, u: UnitaAI[], fatti?: DipPianificatore['fatti']): number => oreNecessarie(resta(u, v, fatti), v, null) * 60;

  /** 23/12: `davanti` = secondo giro, se nel primo restano fuori delle lezioni: le lezioni prima dei quiz e anche nei ritagli sotto i 30′. */
  function compilaTimelineNeuro(unita0: UnitaAI[], v: VincoliPianoAI, f: FattibilitaAI, seg: SegnaliIper | null, o: { oggi: string; pid: string; titolo?: string; ritenzione?: number; intervallo?: (s: number, r: number) => number; fatti?: DipPianificatore['fatti']; rev?: number }, davanti = false): PkPianoAI {
    const unita = sanitizzaPrereq(unita0 || []);
    const ob = clamp(v.livelloObiettivo || 4, 1, 4), molt = (MOLT[v.livelloPartenza] || 1) * (seg && seg.attiva ? 1.2 : 1);
    const cod = String(v.materiaCodice || 'X').toUpperCase().replace(/[^A-Z]/g, '') || 'X', pidC = o.pid.replace(/^ai-/, '');
    const lg = logicaDi(v, unita), ordine = ordineLogica(unita, lg), errori = !!(seg && seg.attiva);
    const argDi = new Map(unita.map(u => [u.uid, u.arg]));
    let prima: UnitaAI | undefined;   // voce 4b: unità dell'ultimo compito in calendario (affinità di «argomento» e «misto»)
    // v0.56 (BP5): con un livello di intensità → hard cap analitico (L1+L3), pause Wakeful Rest BRAC, calo di dopo pranzo (per cronotipo) senza teoria/calcolo
    const bio = v.livelloIntensita ? applicaGuardRailBiologici(v.livelloIntensita, v.profiloBio, v.personalizzata) : null;
    const pers = !!v.personalizzata, capAnal = bio && !pers ? MATRICE_LIVELLI[bio.livello - 1].capSforzoAnaliticoMin : Infinity,   // 23/12: con la Personalizzata valgono le ore scelte, senza tetto nascosto
      pausaBio = bio ? bio.pausaMin : 0;
    const anal = new Map<string, number>(), eAnal = (l: number) => l === 1 || l === 3;
    const ref = (u: UnitaAI): SorgenteRef | undefined => u.fileId ? { fileId: u.fileId, nomeFile: u.nomeFile || '', pagine: pagineStudio(u) || [] } : undefined;
    // coda dei compiti: L1→L2 subito, L3 almeno 2 giorni dopo L1, L4 almeno 4 (interleaving con le unità successive)
    const coda: Compito[] = []; const fin = finDi(v); let ord = 0, maxB = bloccoMax(f.giorni.filter(g => g.data <= fin.fineNuovi), f.bufferPct);
    if (bio) maxB = Math.min(maxB, bio.bloccoMin);   // D19: la pausa preferita decide anche la lunghezza dei blocchi (prima solo la pausa)
    const crono = normalizzaProfilo(v.profiloBio).cronotipo, picchi = bio ? picchiCircadiani(crono) : [];
    const DIP = bio ? dipCronotipo(crono) : DIP_BASE;   // D19 (D): il calo di dopo pranzo segue il cronotipo (±30′)
    const lim = limite(v), prove = v.nuovi != null;   // U-186
    const LV = livelliDi(v, ob), livPrima = [0, 1, 2, 3, 4].map(l => LV[LV.indexOf(l) - 1] || 0), prec = (l: number) => livPrima[l], strum = !!(v.taglio && v.taglio.strumenti);   // 156
    const giorni = f.giorni.filter(g => g.minuti > 0 || g.leggero), lavoro = giorni.filter(g => !g.leggero);
    const voci = new Map<string, VocePianoAI[]>(giorni.map(g => [g.data, []]));
    const usato = new Map<string, number>(), cursore = new Map<string, number>();
    const dataL1 = new Map<string, string>(), fattiLiv = new Map<string, number>();   // uid → ultimo livello completato
    type Ripasso = { data: string; voce: VocePianoAI; /** arretrati e unità già fatte: quanto è dimenticata (giorni passati ÷ primo intervallo) */ w?: number; gg: number; poi: Ripasso[] };
    const ripassi: Ripasso[] = [];
    const ultimo = giorni.length ? giorni[giorni.length - 1].data : piu(v.dataTarget, -1);
    const fatti = o.fatti || {};
    /** Compito chiuso (L1 completo → data dei ripassi FSRS, saltando quelli già fatti). */
    function chiudi(c: Compito, d: string): void {
      fattiLiv.set(c.u.uid + '#' + c.liv, c.parte);
      if (c.parte < c.parti) return;
      fattiLiv.set(c.u.uid, Math.max(fattiLiv.get(c.u.uid) || 0, c.fino));   // 157 fase 4: un gruppo L1–L4 chiude tutti i suoi livelli
      if (c.liv > 1) return;
      dataL1.set(c.u.uid, d);
      const min = minRipasso(c.u, molt), iv = intervalliFsrs(s0(v.archetipo, c.u.densita, errori || !!c.u.priorita), o.ritenzione, o.intervallo), noto = fatti[c.u.uid + '~L1'], inizio = giorni.length ? giorni[0].data : '';
      let l: Ripasso[] = iv.slice(0, Math.max(nRip(v), fatti[c.u.uid + '~D'] ? RIPASSI_DEBOLI : 0)).map((gg, i) => ({ data: piu(d, gg), gg, poi: [], voce: { k: cod + '~' + pidC + '~' + c.u.uid + '~R' + (i + 1), t: '🔁 Ripasso ' + (i + 1) + ' · ' + c.u.titolo, uid: c.u.uid, livelloCognitivo: 1 as const, isRipassoFSRS: true, min, sorgenteRef: ref(c.u) } }))
        .filter((_, i) => !fatti[c.u.uid + '~R' + (i + 1)]);
      if (noto && l.length) {   // 23/12: già studiata prima di oggi. Si parte dal primo ripasso non fatto e gli altri seguono da lì, con i loro intervalli: uno saltato non è uno fatto
        l[0].w = diff(d, inizio) / iv[0]; l[0].poi = l.slice(1); l.length = 1;
        const scade = fatti[c.u.uid + '~C'];   // le carte dell'unità hanno la loro scadenza vera
        // 24/12 (N29): oltre l'esame l'argomento restava senza nessun ripasso. Scelta dell'utente: uno solo, all'inizio della settimana finale, se è già ricordato
        // bene (viste almeno l'80% delle carte: una su dieci non lo è): il tempo serve agli argomenti nuovi
        // Con meno del 60% di risposte giuste ne restano due. Mai in un giorno senza ore: la vigilia è in elenco anche con 0 minuti (N31)
        if (scade) {
          const conOre = giorni.filter(g => g.minuti > 0).pop()?.data || ultimo, oltre = scade.data >= v.dataTarget;
          l[0].data = oltre ? [inizio, [conOre, piu(v.dataTarget, -6)].sort()[0]].sort()[1] : [conOre, scade.data].sort()[0];
          if (oltre && scade.quota >= .8) { l[0].poi = l[0].poi.slice(0, fatti[c.u.uid + '~D'] ? 1 : 0); if (!l[0].poi.length) l[0].voce.unico = true; }
        }
      }
      ripassi.push(...l.filter(x => x.data <= ultimo));
    }
    for (const u of ordine) {
      // 23/12: un livello già finito non entra in una sessione unita (lezione fatta e quiz no: resta «L2–L4», non «L1–L4»)
      const manca = LV.filter(l => { const x = fatti[u.uid + '~L' + l]; if (!x || x.quota < 1) return true; chiudi({ u, liv: l, fino: l, parte: 1, parti: 1, min: 0, ordine: 0 } as Compito, x.data); return false; });
      for (const gr of gruppiLiv(u, manca, molt)) {
        const { n, m } = pezzi(gr.min, maxB);
        for (let p = 1; p <= n; p++) coda.push({ u, liv: gr.l as 1 | 2 | 3 | 4, fino: gr.f, parte: p, parti: n, min: m, ordine: ord++ });
      }
    }
    // B (ricalcolo): le parti già studiate escono dalla coda; quella a metà resta con i soli minuti mancanti
    for (const c of coda.slice()) {
      const q = quotaFatta(fatti, c.u.uid, LV.filter(l => l >= c.liv && l <= c.fino)) * c.parti, fatte = Math.floor(q + .05); if (!q) continue;   // la quota è al centesimo: 1 su 3 = 0,33, cioè 0,99 parti (R45)
      c.intero = [c.min, c.parti, q / c.parti];
      if (c.parte <= fatte) { coda.splice(coda.indexOf(c), 1); chiudi(c, (fatti[c.u.uid + '~L' + c.liv] || { data: o.oggi }).data); }
      else if (c.parte === fatte + 1 && q - fatte > .05) c.min = Math.max(15, Math.round(c.min * (1 - q + fatte) / 5) * 5);
    }
    /** 23/12 (B-3): il calo di dopo pranzo vale solo se nel giorno resta mezz'ora fuori dal calo; se no si studia lì, meglio che un piano vuoto. */
    const conCalo = (g: GiornoCapacita, da = 0) => !(pers && coda.length) && g.finestre.reduce((s, [a, b]) => (b = Math.min(b, lim), s + Math.max(0, Math.min(b, da || DIP[0]) - a) * (da ? 0 : 1) + Math.max(0, b - Math.max(a, DIP[1]))), 0) >= 30;
    /** Trova un orario libero di `min` minuti nelle finestre del giorno (in sequenza). */
    function posto(g: GiornoCapacita, min: number, dip = false): number | null {
      const c = cursore.get(g.data) || 0;
      for (const [a, b] of g.finestre) {
        let ini = Math.max(a, c);
        if (bio && !dip && conCalo(g) && ini < DIP[1] && ini + min > DIP[0]) ini = Math.max(ini, DIP[1]);   // BP5: niente studio vero nel dip
        if (b - ini >= min && ini + min <= lim) return ini;
      }
      return null;
    }
    /** 23/12 (utente, «scelgo la B»): nella Personalizzata le ore scritte sono di studio, le pause si aggiungono. Se nella fascia non ci stanno,
     *  la pausa scende fino a 5′, solo quanto serve: si rifà il conto dopo ogni blocco sul posto e sullo studio che restano. */
    let tettoG = 0, pausaMin = pausaBio; const corta = pers && pausaBio > PAUSA_MIN, attesa = new Map<string, number>(), medio = () => coda.reduce((t, c) => t + c.min, 0) / coda.length || maxB;
    function pausaDopo(g: GiornoCapacita, da: number, appena: number): number {
      if (!corta) return pausaBio;
      // solo lo studio che quel giorno può entrare davvero, non tutte le ore scritte; quante pause servono si conta sulla durata media di quei blocchi
      let min = -appena, n = appena ? -1 : 0; for (const c of coda) if (nelGiorno(c, g.data)) { min += c.min; n++; }
      const mio = Math.max(0, Math.min(tettoG - (usato.get(g.data) || 0), min)), poi = g.poi || 0, resto = mio + poi; if (!resto) return pausaBio;
      const libero = g.finestre.reduce((t, [a, b]) => t + Math.max(0, Math.min(b, lim) - Math.max(a, da)), 0), pause = Math.ceil((min > 0 ? mio * n / min : 0) + poi / medio());
      return clamp(Math.floor((libero - resto) / Math.max(1, pause)), PAUSA_MIN, pausaBio);
    }
    function metti(g: GiornoCapacita, vo: VocePianoAI, min: number, dip = false): boolean {
      const ini = posto(g, min, dip); if (ini == null) return false;
      // B2: i ripassi FSRS brevi si fanno di seguito, senza pausa BRAC dopo ciascuno (la pausa resta dopo i blocchi di studio)
      if (ini === cursore.get(g.data)) pausaMin = Math.min(pausaMin, attesa.get(g.data) || pausaBio);   // la pausa conta solo se un blocco la segue davvero
      vo.ora = hhmm(ini); vo.min = min; usato.set(g.data, (usato.get(g.data) || 0) + min); const p = vo.isRipassoFSRS ? 0 : pausaDopo(g, ini + min, vo.livelloCognitivo ? min : 0); attesa.set(g.data, p); cursore.set(g.data, ini + min + p); voci.get(g.data)!.push(vo);
      if (vo.livelloCognitivo && !vo.isRipassoFSRS && eAnal(vo.livelloCognitivo)) anal.set(g.data, (anal.get(g.data) || 0) + min);
      return true;
    }
    /** Voce 4b: con una logica scelta i ripassi del giorno si alternano per argomento (interleaving, Brunmair & Richter 2019). */
    const misto = <T extends { voce: VocePianoAI }>(l: T[]): T[] => {
      if (!lg) return l;
      const out: T[] = [], resto = l.slice();
      while (resto.length) { const p = out.length ? argDi.get(out[out.length - 1].voce.uid!) : undefined, i = resto.findIndex(x => argDi.get(x.voce.uid!) !== p); out.push(resto.splice(Math.max(0, i), 1)[0]); }
      return out;
    };
    // fase 12: ogni step ha il suo set finale (note, flashcard prioritarie, richiamo dei micro-step deboli) in un giorno cumulativo
    /** 28/12 (F): D−5 e D−2 sono revisione solo se la simulazione del giorno prima c'è (`c`) o è già passata: con la settimana finale di 5 giorni D−6 restava fuori, e a D−5 non c'era niente da rivedere. */
    const rivede = (g: GiornoCapacita, c: (d: string) => unknown) => { const n = diff(g.data, v.dataTarget), d = piu(g.data, -1); return (n === 5 || n === 2) && d >= fin.inizio && (d < o.oggi || !!c(d)); };
    const cum = lavoro.filter(g => g.data >= fin.inizio && ![3, 6].includes(diff(g.data, v.dataTarget)) && !rivede(g, d => lavoro.some(x => x.data === d)));
    let finali: UnitaAI[] = [];
    /** La data va bene per il compito: niente argomenti nuovi nella settimana finale (blocco 6), L3 e L4 qualche giorno dopo la lezione. */
    const nelGiorno = (c: Compito, d: string): boolean => {
      if (c.liv <= 2) return d <= fin.fineNuovi;
      const l1 = dataL1.get(c.u.uid); if (!l1 || d > fin.fineNuovi && (fattiLiv.get(c.u.uid) || 0) < prec(3)) return false;   // nella settimana finale un argomento a metà non va avanti
      const attesa = c.liv === 3 ? 2 : 4;
      return d >= piu(l1, Math.min(attesa, Math.max(0, diff(l1, lavoro.length ? lavoro[lavoro.length - 1].data : l1))));
    };
    const pronto = (c: Compito, d: string) => {
      if (c.liv > 1 && !dataL1.has(c.u.uid) || !nelGiorno(c, d)) return false;   // prima il controllo che costa meno: quasi tutta la coda aspetta la sua lezione
      if ((fattiLiv.get(c.u.uid) || 0) < prec(c.liv)) return false;   // 156: senza L2 (G2+) L3 segue L1
      if (c.parte > 1 && (fattiLiv.get(c.u.uid + '#' + c.liv) || 0) < c.parte - 1) return false;
      return c.liv === 1 ? c.u.prereq.every(p => (fattiLiv.get(p) || 0) >= 1 || !argDi.has(p)) : dataL1.has(c.u.uid);
    };
    /** D19: inizio del giorno che sovrappone di più lo studio alle fasce del cronotipo, dentro una finestra che lo contiene tutto
     *  (sposta, non toglie: altrimenti si parte dall'inizio come prima). A parità, il più presto. */
    function inizioNelPicco(g: GiornoCapacita, tetto: number): number | null {
      const serve = Math.round((tetto + (corta && g.poi || 0)) * (1 + bio!.pausaMin / (corta ? medio() : bio!.bloccoMin)));
      const w = g.finestre.map(([a, b]) => [a, Math.min(b, lim)]).find(([a, b]) => b - a >= serve); if (!w) return null;
      let meglio = w[0], top = -1;
      for (let s = w[0]; s < w[1]; s += 15) {
        const e = s + serve + (s < DIP[1] && s + serve > DIP[0] ? DIP[1] - Math.max(s, DIP[0]) : 0);   // il calo di dopo pranzo si salta
        if (e > w[1]) break;
        const sov = picchi.reduce((t, [pa, pb]) => t + Math.max(0, Math.min(e, pb) - Math.max(s, pa)), 0);
        if (sov > top) { top = sov; meglio = s; }
      }
      return meglio > g.finestre[0][0] ? meglio : null;
    }
    for (const g of lavoro) {
      const tetto = tettoG = Math.floor(g.minuti * (1 - f.bufferPct));
      if (bio && v.profiloBio && !cursore.has(g.data)) { const s = inizioNelPicco(g, tetto); if (s != null) cursore.set(g.data, s); }
      // 1) ancoraggi FSRS del giorno (brevi, prima di tutto)
      // B2: finché c'è studio in coda i ripassi lasciano posto a un blocco intero; quelli in più (o in un giorno senza studio) slittano al giorno dopo
      // 23/12: gli arretrati hanno un tetto (20% del giorno, o quanto serve per smaltirli prima della settimana finale), dal più dimenticato; mai due volte la stessa unità
      const oggiR = ripassi.filter(x => x.data && x.data <= g.data), vecchi = oggiR.filter(x => x.w != null).sort((a, b) => b.w! - a.w!), viste = new Set<string>();
      let arretrati = Math.max(tetto * 0.2, vecchi.reduce((t, x) => t + x.voce.min!, 0) / Math.max(1, lavoro.filter(x => x.data >= g.data && x.data <= fin.fineNuovi).length));
      for (const r of misto(oggiR.filter(x => x.w == null)).concat(vecchi)) {
        const m = r.voce.min!, u = r.voce.uid!; r.data = piu(g.data, 1);
        if (viste.has(u) || r.w != null && arretrati <= 0 || m > tetto - (usato.get(g.data) || 0) - (coda.length ? maxB : 0) || !metti(g, r.voce, m)) continue;
        r.data = ''; viste.add(u); if (r.w != null) arretrati -= m;
        const [n, ...poi] = r.poi; if (n) ripassi.push({ ...n, data: piu(g.data, n.gg - r.gg), w: r.w, poi });
      }
      const finale = () => {
      // 2a) blocco 6: settimana finale — simulazione a D−6 e D−3 (revisione degli errori il giorno dopo), altrimenti ripasso cumulativo
      const restoFin = tetto - (usato.get(g.data) || 0);
      if (g.data >= fin.inizio && restoFin >= 30) {
        const dm = diff(g.data, v.dataTarget), sim = dm === 6 || dm === 3, dopoSim = rivede(g, d => voci.get(d)?.some(x => /^📝/.test(x.t))), i = cum.indexOf(g);
        const set = i < 0 ? [] : finali.concat(unita.filter((_, j) => j % cum.length === i));
        if (metti(g, { k: cod + '~' + pidC + '~FIN~' + g.data.replace(/-/g, ''), speciale: true,
          t: sim ? '📝 Simulazione d\'esame (D−' + dm + ')' : dopoSim ? '🔍 Revisione degli errori della simulazione' : '📚 Settimana finale: quiz cumulativo + ripassi',
          d: sim ? 'Tempo reale, senza fonti. Domani si rivedono gli errori.' : (set.length ? 'Set finale di ' + set.map(u => u.titolo).join(', ') + (strum ? ': richiamo attivo dei micro-step deboli e quiz cumulativo. ' : ': note, flashcard prioritarie, richiamo attivo dei micro-step deboli e quiz cumulativo. ') : '') + 'Ripassi in scadenza e lacune; niente argomenti nuovi.' }, Math.min(restoFin, sim ? 120 : 90))) finali = []; else if (i >= 0) finali = set;
      } else if (cum.includes(g)) finali = finali.concat(unita.filter((_, j) => j % cum.length === cum.indexOf(g)));
      };
      if (prove) finale();   // R43: le prove prendono il posto per prime
      // 2) compiti: alterna «nuovo» (L1–L2) e «profondo» (L3–L4)
      let profondo = false, capRaggiunto = false, nDip = 0; 
      for (let giri = 0; giri < 200; giri++) {
        const resto = tetto - (usato.get(g.data) || 0); if (resto < (davanti ? 10 : 30)) break;   // secondo giro: anche una parte corta (24′) entra nei minuti rimasti
        if (bio) {   // BP5 §1.3: se il cursore cade nel dip post-prandiale, solo flashcard a bassa frizione e cue Cornell
          const ini = posto(g, 15, true);
          if (ini != null && ini >= DIP[0] && ini < DIP[1] && conCalo(g)) {
            const m = Math.min(DIP[1] - ini, resto, bio.bloccoMin);
            if (coda.length && resto - m < maxB && conCalo(g, 1)) { cursore.set(g.data, DIP[1]); continue; }   // B-3: le flashcard leggere non tolgono il posto allo studio
            if (m >= 15 && metti(g, { k: cod + '~' + pidC + '~DIP~' + g.data.replace(/-/g, '') + (nDip ? '-' + nDip : ''), t: strum ? '❓ Dip post-prandiale: micro-quiz a bassa frizione' : '🃏 Dip post-prandiale: flashcard a bassa frizione + cue Cornell', speciale: true, isOffloading: true }, m, true)) { nDip++; continue; }
          }
        }
        // N96: la coda si guarda una volta sola (erano due, a ogni attività messa)
        const sopra = (c: Compito) => bio && eAnal(c.liv) && (anal.get(g.data) || 0) + c.min > capAnal, pronti: Compito[] = [];
        for (const c of coda) { const s = sopra(c); if ((s ? !capRaggiunto : c.min <= resto) && pronto(c, g.data)) s ? capRaggiunto = true : pronti.push(c); }
        if (!pronti.length) break;
        // D19: nella fascia migliore del cronotipo prima i compiti analitici (L1, L3), fuori dalla fascia prima L2 e L4; le ore restano le stesse
        const ora = bio ? posto(g, 15) : null, nelPicco = ora != null && picchi.some(([a, b]) => ora >= a && ora < b);
        const adatto = (c: Compito) => !bio || ora == null || eAnal(c.liv) === nelPicco;
        // voce 4b: affinità prima della catena: «argomento» resta sull'argomento dell'ultimo compito, «misto» ne cambia restando nel capitolo
        const aff = (c: Compito) => lg === 'argomento' ? c.u.arg === prima!.arg : c.u.arg !== prima!.arg && c.u.sezione === prima!.sezione;
        const pool = prima && (lg === 'argomento' || lg === 'misto') && pronti.some(aff) ? pronti.filter(aff) : pronti;
        const pref = davanti && pronti.find(c => c.liv === 1) || pool.find(c => (c.liv >= 3) === profondo && adatto(c)) || pool.find(adatto) || pool.find(c => (c.liv >= 3) === profondo) || pool[0];
        const k = cod + '~' + pidC + '~' + pref.u.uid + '~L' + pref.liv + (pref.parti > 1 ? '-' + pref.parte : '') + (o.rev ? '.r' + o.rev : '');
        const multi = pref.fino > pref.liv;   // 157 fase 4: sessione con più livelli (unità brevi)
        const vo: VocePianoAI = { k, t: pref.u.titolo + ' · L' + pref.liv + (multi ? '–L' + pref.fino : '') + ' ' + NOMI_LIV[pref.liv] + (multi ? ' → ' + NOMI_LIV[pref.fino] : '') + (pref.parti > 1 ? ' (' + pref.parte + '/' + pref.parti + ')' : ''), uid: pref.u.uid, livelloCognitivo: pref.liv, ...(multi ? { livelloFino: pref.fino } : {}), sorgenteRef: ref(pref.u) };
        if (multi && strum && pref.liv < 2) vo.senza2 = true;
        if (pref.intero) vo.intero = pref.intero;
        // D19: esempi svolti o problemi secondo quanto sai già (expertise reversal, Kalyuga 2003 [B]), non secondo il carattere
        if (pref.liv === 3) vo.d = v.livelloPartenza === 'da_zero' ? 'Prima 1–2 esempi svolti passo passo, poi esercizi da solo togliendo via via l’aiuto.'
          : v.livelloPartenza === 'raffinamento' ? 'Subito problemi da solo: con buone basi gli esempi svolti rallentano.' : undefined;
        // 18/12 (scheda 2026-12-18-lezioni-richiamo-attivo, strada A): richiamo libero negli ultimi minuti della lezione, dentro i suoi minuti
        if (pref.liv === 1 && !multi && pref.min >= RICHIAMO_LEZIONE.da) vo.d = 'Ultimi ' + RICHIAMO_LEZIONE.min + '′: chiudi il libro e scrivi 3–5 concetti e una domanda d’esame (⋯ › Richiamo).';
        if (!metti(g, vo, pref.min)) { coda.splice(coda.indexOf(pref), 1); coda.push(pref); break; }
        coda.splice(coda.indexOf(pref), 1); profondo = !profondo; prima = pref.u;
        chiudi(pref, g.data);
      }
      if (!prove) finale();
      // 2b) BP5 §1.1: oltre l'hard cap analitico → Offloading Attivo Multi-Modale
      const restoFin = tetto - (usato.get(g.data) || 0);
      if (bio && capRaggiunto && restoFin >= 30) metti(g, { k: cod + '~' + pidC + '~OFF~' + g.data.replace(/-/g, ''), t: strum ? '❓ Offloading attivo: micro-quiz sugli argomenti già studiati' : '🃏 Offloading attivo: ' + modalitaOffloading(MATRICE_LIVELLI[bio.livello - 1]).join(' · '), speciale: true, isOffloading: true }, Math.min(restoFin, 90));
      // 3) buffer per imprevisti (consumati da Ripianifica e dall'hook post-quiz)
      const buf = Math.min(Math.round(g.minuti * f.bufferPct / 5) * 5, g.minuti - (usato.get(g.data) || 0));
      if (f.bufferPct > 0 && buf >= 20) metti(g, { k: cod + '~' + pidC + '~BUF~' + g.data.replace(/-/g, ''), t: '🧩 Buffer (recupero o anticipo)', isBuffer: true, speciale: true }, buf);
    }
    if (!davanti && coda.some(c => c.liv === 1)) return compilaTimelineNeuro(unita0, v, f, seg, o, true);
    // giorno leggero (target−1): solo ripassi e riposo attivo, massimo 60 minuti
    const leg = giorni.find(g => g.leggero); tettoG = 0;
    if (leg) {
      const visti = new Set<string>();
      for (const r of ripassi.filter(x => x.data && x.data <= leg.data)) if (!visti.has(r.voce.uid!) && r.voce.min! <= 60 - (usato.get(leg.data) || 0) && metti(leg, r.voce, r.voce.min!)) { r.data = ''; visti.add(r.voce.uid!); }
      voci.get(leg.data)!.push({ k: cod + '~' + pidC + '~RIPOSO', t: '🌿 Riposo attivo (Wakeful Rest): niente studio nuovo', speciale: true, d: 'Giorno prima dell\'obiettivo: al massimo 60 minuti di ripasso leggero.' });
    }
    const esclusi = coda.map(c => c.u.titolo + ' · ' + NOMI_LIV[c.liv])
      .concat(ripassi.filter(r => r.data && r.data < v.dataTarget).map(r => r.voce.t), finali.map(u => 'Set finale · ' + u.titolo));
    const avanzi = esclusi.length;
    /** 28/12 (G): la simulazione che non entra, per qualunque motivo (giorno occupato, taglio, poche ore), si perdeva in silenzio. Si dice in testa alla nota, che anche Ricalcola mostra. Oggi no: può essere già fatta. */
    const perse = [6, 3].map(n => piu(v.dataTarget, -n)).filter(d => d > o.oggi && d >= fin.inizio && !voci.get(d)?.some(x => /^📝/.test(x.t)))
      .map(d => { const g = +d.slice(8); return (g === 8 || g === 11 ? 'dell’' : 'del ') + (g === 1 ? '1°' : g) + ' ' + new Date(d + 'T12:00').toLocaleDateString('it-IT', { month: 'long' }); });
    const senzaSim = perse[0] ? (v.gradino! > 1 ? 'Con questa scelta non' : 'Non') + ' c’è posto per la simulazione ' + perse.join(' e ') + (v.gradino! > 1 ? '.' : ': libera un po’ di tempo ' + (perse[1] ? 'in quei giorni' : 'quel giorno') + ', poi ricalcola.') : '';
    const gg: GiornoPianoAI[] = giorni.filter(g => voci.get(g.data)!.length).map((g, i) => ({ data: g.data, n: i + 1, voci: voci.get(g.data)! }));
    return {
      formato: 'pacchetto-studio', tipo: 'piano', id: o.pid, titolo: o.titolo || '✨ Piano intelligente ' + v.materiaCodice, aggiornato: new Date().toISOString(),
      giorniTeoria: gg.length, giorni: gg, origine: 'ai_neuro', proprio: true, vincoliAI: v,
      statoFattibilita: coda.some(c => c.liv === 1) ? 'critico' : avanzi && f.stato === 'ottimale' ? 'serrato' : f.stato,   // B1: unità mai iniziate = critico
      ...(coda.some(c => c.liv === 1) ? { lezioniFuori: [...new Set(coda.filter(c => c.liv === 1).map(c => c.u.uid))] } : {}),
      capienza: Math.max(3, ...gg.map(x => x.voci.length)) + 1, unita, fonteMappa: 'toc', iper: errori || undefined,
      livelloIntensita: bio ? bio.livello : undefined, avvisiBio: bio && bio.avvisi.length ? bio.avvisi : undefined,
      ...(pausaMin < pausaBio ? { pausa: pausaMin } : {}),
      nota: [senzaSim, avanzi ? 'Piano parziale. Attività fuori calendario (' + avanzi + '): ' + [...new Set(esclusi)].join(', ') + '.' : ''].filter(Boolean).join(' ') || undefined,
    };
  }

  /** Modalità di offloading attivo: richiamo prima di tutto (testing effect [A]); D19: niente «canale preferito» (stili di apprendimento, Pashler 2008 [A]). */
  function modalitaOffloading(cfg: ConfigLivelloIntensita): string[] {
    const m = ['micro-quiz lampo (' + cfg.itemPerMicroQuiz + ' item, Lag-Buffered Loop)', 'flashcard visive', 'richiamo orale'];
    if (cfg.abilitaCornellAuto) m.splice(2, 0, 'card da note Cornell (max ' + cfg.maxCardAutogenerateGiorno + '/giorno)');
    return m;
  }

  // ---------- 156: scala dei gradini (piano sempre generabile, 0 token) ----------
  const NOMI_G: Record<number, string> = { [-1]: 'Com’è in ogni piano', ...['', 'Tutto nelle tue ore', 'Solo lezione e quiz', 'Giornata intera', 'Un ripasso per argomento', 'Senza ripassi', 'Solo le unità più importanti', 'Tutto, compresso'] };
  /** Giornata intera del profilo, dal cronotipo (spostamento di ~1 h tra le classi rMEQ moderate [C]): intermedio 8–23. */
  const giornataProfilo = (v: VincoliPianoAI): [number, number] => { const c = normalizzaProfilo(v.profiloBio).cronotipo; return c === 'mattutino' ? [7 * 60, 22 * 60] : c === 'serotino' ? [9 * 60, 24 * 60] : [8 * 60, 23 * 60]; };
  const taglioDi = (g: number): TaglioPiano => g <= 1 ? {} : { strumenti: true, ...(g >= 3 ? { finestraIntera: true } : {}), ...(g >= 4 ? { ripassi: g >= 5 ? 0 : 1 } : {}),
    ...(g === 6 ? { soloImportanti: true } : {}), ...(g === 7 ? { comprimi: true } : {}) };
  /** N128: il taglio di un piano fra quelli di «Scegli tu gli argomenti». 6 e 7 lì non ci sono: quei piani ripartono con tutti i ripassi. */
  const gradinoScelta = (p: PkPianoAI): number => [0, 0, 2, 2, 4, 5][p.gradino?.g || 0] || 0;
  /** N158: il taglio da cui riparte «Ricalcola», quello che i piani hanno già; -1 = tagli diversi, ognuno il suo. Il 6 e il 7 no: sono misurati sulle ore di allora, e con ore o data nuove gli argomenti fuori devono poter tornare. */
  const taglioDei = (l: { p: PkPianoAI }[]): number => { const g = gradinoScelta(l[0].p); return l.every(r => gradinoScelta(r.p) === g) ? g : -1; };
  const tagliDei = (l: { r: { p: PkPianoAI } }[], nome: (c: string) => string): string => l.map(({ r: { p } }) => nome(p.vincoliAI.materiaCodice) + ': ' + (NOMI_G[gradinoScelta(p)] || 'Con tutti i ripassi').toLowerCase() + '.').join(' ');
  /** Vincoli del gradino g: tagli e, da G3, finestre allargate alla giornata del profilo (unione con quelle scelte) e ore = la giornata. */
  function vincoliDi(v: VincoliPianoAI, g: number): VincoliPianoAI {
    const t = taglioDi(g), x: VincoliPianoAI = { ...v, gradino: g, taglio: t };
    if (!t.finestraIntera || v.oreFisse) return x;
    const [a, b] = giornataProfilo(v), gs = [...new Set((v.finestreSettimanali || []).map(f => +f.giornoSettimana))];
    x.finestreSettimanali = gs.map(d => { const f = v.finestreSettimanali.filter(y => +y.giornoSettimana === d);
      return { giornoSettimana: d, oraInizio: hhmm(Math.min(a, ...f.map(y => minDi(y.oraInizio)))), oraFine: hhmm(Math.max(b, ...f.map(y => minDi(y.oraFine)))) }; });
    x.maxOreGiorno = Math.max(+v.maxOreGiorno || 0, (b - a) / 60);
    if (b > limite(v)) x.limiteSera = hhmm(b);
    return x;
  }
  const senzaZ = (u: UnitaAI): UnitaAI => { const { zL1, zQ, ...r } = u; return r; };
  /** G6/G7: le unità per importanza (priorità del programma o dell'AI, poi densità, poi l'ordine dell'indice). */
  const rango = (u: UnitaAI[]): UnitaAI[] => u.map((x, i) => ({ x, i })).sort((a, b) => (+!!b.x.priorita - +!!a.x.priorita) || ((+b.x.densita || 0) - (+a.x.densita || 0)) || a.i - b.i).map(o => o.x);
  const vicinaDi = (v: VincoliPianoAI, oggi: string) => v.dataTarget <= piu(oggi, 1) || finDi(v).fineNuovi < oggi;
  /** Un gradino calcolato: vincoli, unità tenute (G6) e fattori di compressione (G7) per uid, ore, stato. Ci sta = rapporto ≤ serrato. */
  function gradinoDi(v: VincoliPianoAI, unita0: UnitaAI[], ctx: CtxFatt, g: number, k = 1): GradinoScala & { v: VincoliPianoAI; tenute: Set<string>; z: Map<string, { zL1?: number; zQ?: number }> } {
    const x = vincoliDi(v, g), intere = unita0.map(senzaZ), unita = resta(intere, x, ctx.fatti), m = misura(x, ctx), mb = bloccoStima(x, m.giorni), ore = (u: UnitaAI[]) => oreNecessarie(u, x, ctx.segnali, undefined, mb), cap = k < 1 ? ore(unita) * k : Math.max(0.5, m.disp) * SERRATO, z = new Map<string, { zL1?: number; zQ?: number }>();
    let tenute = new Set(unita.map(u => u.uid)), fuori: string[] | undefined, compresse: string[] | undefined;
    if (g >= 6) {   // G6: le più importanti finché ci stanno (in ordine, senza saltare); G7 le usa come «importanti»
      const r = rango(unita), imp = new Set<string>(); let tot = 0, pieno = false;
      for (const u of r) { const o = u.minutiBase ? ore([u]) : 0; if (o && (pieno = pieno || tot + o > cap)) continue; tot += o; imp.add(u.uid); }   // già fatta: non toglie posto e non resta fuori
      if (!imp.size && r.length) imp.add(r[0].uid);
      if (g === 6) { tenute = imp; fuori = r.filter(u => !imp.has(u.uid)).map(u => u.titolo); }
      else {   // G7: prima le altre (lezione e quiz) fino al minimo di un blocco per livello, poi i quiz delle importanti; la loro lezione resta intera
        const prova = (s: number, t: number) => { z.clear(); for (const u of unita) z.set(u.uid, imp.has(u.uid) ? (t < 1 ? { zQ: t } : {}) : (s < 1 ? { zL1: s, zQ: s } : {}));
          return ore(unita.map(u => ({ ...u, ...z.get(u.uid) }))); };
        const cerca = (f: (k: number) => number) => { if (f(1) <= cap) return 1; let lo = 0, hi = 1; for (let i = 0; i < 12; i++) { const k = (lo + hi) / 2; if (f(k) <= cap) lo = k; else hi = k; } return lo; };
        const s = cerca(k => prova(k, 1)), t = s > 0 ? 1 : cerca(k => prova(0, k)); prova(s, t);
        compresse = unita.filter(u => imp.has(u.uid) ? t < 1 : s < 1).map(u => u.titolo + (imp.has(u.uid) ? ' (lezione intera, quiz ridotti)' : ''));
      }
    }
    const tenuteU = unita.filter(u => tenute.has(u.uid)).map(u => ({ ...u, ...z.get(u.uid) })), o = ore(tenuteU), rapporto = o / Math.max(0.5, m.disp);
    let stato: StatoFattibilita = vicinaDi(x, ctx.oggi) ? 'critico' : rapporto <= 0.90 ? 'ottimale' : rapporto <= SERRATO ? 'serrato' : 'critico';
    if (stato !== 'critico' && ctx.fuori && ctx.fuori(x, intere.filter(u => tenute.has(u.uid)).map(u => ({ ...u, ...z.get(u.uid) })), calcolaFattibilita(x, tenuteU, ctx))) {
      let a = 0, b = 1, y; for (let i = 0; g > 5 && k === 1 && i < 6; i++) { const c = (a + b) / 2, w = gradinoDi(v, unita0, ctx, g, c); if (w.stato === 'critico') b = c; else { a = c; y = w; } }
      if (y) return y;   // G6 e G7: il più possibile che il calendario contiene davvero
      stato = 'critico';
    }
    const [ga, gb] = giornataProfilo(v);
    const tolto = ['', 'Niente: tutto il piano nelle ore che hai indicato.',
      'Via mappe, flashcard extra, appunti e Cornell (livello 2): restano lezione e quiz.',
      'Come sopra, e studi in tutta la giornata del profilo, ' + hhmm(ga) + '–' + hhmm(gb) + '. Oltre 4 ore al giorno di studio intenso la resa cala e il sonno corto peggiora la memoria.',
      'Come sopra, con un solo ripasso per argomento invece di 4.',
      'Come sopra, senza ripassi programmati: gli argomenti si dimenticano prima.',
      'Come sopra, solo ' + tenute.size + ' unità su ' + unita.length + ', le più importanti: le altre restano fuori dal piano.',
      'Come sopra, tutte le unità: prima si accorciano le meno importanti, poi i quiz delle importanti; la loro lezione resta intera.'][g];
    return { g, nome: NOMI_G[g], ore: arr1(o), disponibili: arr1(m.disp), stato, tolto, ...(fuori ? { fuori } : {}), ...(compresse ? { compresse } : {}), v: x, tenute, z };
  }
  /** 156: la scala intera (G1–G7) e il primo gradino che ci sta (G7 se nessuno: crea comunque il piano, compresso al minimo). */
  function scala(v: VincoliPianoAI, unita: UnitaAI[], ctx: CtxFatt): ScalaPiano {
    const gradini = [1, 2, 3, 4, 5, 6, 7].map(g => { const { v: _v, tenute: _t, z: _z, ...r } = gradinoDi(v, unita, ctx, g); return r; });
    const ok = gradini.find(x => x.stato !== 'critico');
    return { gradini, primo: ok ? ok.g : 7 };
  }

  // ---------- orchestrazione ----------
  /** Crea il piano: segnali → struttura → fattibilità (0 token) → [critico: stop, rimedi] → mapping (1 chiamata o TOC) → timeline. */
  /** 156: con `v.gradino` il piano nasce sempre (tagli del gradino); senza, se critico, nessun piano ma la scala da mostrare all'utente. */
  async function creaPiano(v: VincoliPianoAI, dip: DipPianificatore): Promise<{ piano: PkPianoAI | null; fatt: FattibilitaAI; segnali: SegnaliIper; fonte: 'ai' | 'toc'; chiamate: number; tokenStimati: number; struttura: string; errore?: string; scala?: ScalaPiano }> {
    const seg = segnaliIper(dip.statq ? dip.statq() : [], v.materiaCodice);
    let occ: IntervalloOcc[] = [];
    if (dip.occupato) { try { occ = await dip.occupato(dip.oggi, v.dataTarget); } catch (_) { occ = []; } }
    const M = dip.unita ? null : MappaPiano;   // chunk piano-mappa.js, caricato da PianiAI
    const struttura = M ? await M.estraiStrutturaFonti(v.sorgentiDriveIds, dip.leggiFonte, dip.testoIndice, v.profonditaIndice) : '';
    // A3: programma d'esame → solo le unità in programma (0 token); con abbinamento non credibile il piano resta completo
    const conProgramma = !dip.unita && M && typeof ProgrammaPiano !== 'undefined' && v.programma && v.programma.trim() ? v.programma : '';
    let tutte = dip.unita || unitaDaStruttura(struttura);
    // 157: con il testo delle pagine dei PDF le voci del programma si cercano dentro il libro, non solo nei titoli.
    // M3 allineamento (18/12): le pagine si leggono anche senza programma, perché la sezione tenga la pagina dove finisce
    const pag: Record<string, string[]> = {};
    if (!dip.unita && M && typeof ProgrammaPiano !== 'undefined' && dip.testoPagine) for (const id of Array.from(new Set(tutte.filter(u => u.fileId && u.pagine).map(u => u.fileId!)))) {
      try { const t = await dip.testoPagine(id); if (t && t.length) pag[id] = t; } catch (e) { console.warn('[piano] testo delle pagine non letto', e); }
    }
    const conPag = Object.keys(pag).length > 0; if (conPag) tutte = ProgrammaPiano.allunga(tutte, pag);   // M3: la pagina dove finisce la sezione
    let prog = conProgramma ? ProgrammaPiano.abbinaProgramma(conProgramma, tutte, pag) : undefined;
    const taglia = (u: UnitaAI[], e?: EsitoProgramma) => e && e.applicato ? u.filter(x => e.tenute.includes(x.uid)) : u;
    const via = new Set(v.oreScelte === 0 ? tutte.map(u => u.uid) : v.fuori), scelte = (u: UnitaAI[]) => via.size ? u.filter(x => !via.has(x.uid)) : u;   // N93: ciò che l'utente ha tolto a mano non entra, nemmeno se avanza tempo
    const stima = scelte(taglia(tutte, prog));
    const g0 = v.gradino ? clamp(Math.round(v.gradino), 1, 7) : 0;   // anche G1 scelto dalla scala: il piano nasce, parziale se non ci sta
    const pid = dip.pid || 'ai-' + Date.now().toString(36), rMin = v.livelloIntensita ? MATRICE_LIVELLI[livelloValido(v.livelloIntensita) - 1].ritenzioneTargetFSRS : 0;
    const compila = (x: VincoliPianoAI, u: UnitaAI[], f: FattibilitaAI) => compilaTimelineNeuro(u, x, f, seg, { oggi: dip.oggi, pid, titolo: dip.titolo, ritenzione: dip.ritenzione ? dip.ritenzione(rMin, v.dataTarget) : undefined, intervallo: dip.intervallo, fatti: dip.fatti, rev: dip.rev });
    const ctx: CtxFatt = { oggi: dip.oggi, adesso: dip.adesso, occupato: occ, minutiAltriPiani: dip.minutiAltriPiani, segnali: seg, fatti: dip.fatti, fuori: (x, u, f) => compila(x, u, f).statoFattibilita === 'critico' };
    /** 23/12: la stima di un piano senza gradino, controllata sul calendario. */
    const stimaVera = (u: UnitaAI[]): FattibilitaAI => { const f = calcolaFattibilita(v, resta(u, v, dip.fatti), ctx); return !g0 && f.stato !== 'critico' && ctx.fuori!(v, u, f) ? { ...f, stato: 'critico' } : f; };
    let fatt = stimaVera(stima);
    if (!stima.length && !via.size || fatt.stato === 'critico' && !g0 || dip.soloStima) return { piano: null, fatt, segnali: seg, fonte: 'toc', chiamate: 0, tokenStimati: 0, struttura, ...(stima.length ? { scala: scala(v, stima, ctx) } : {}) };
    const m = dip.unita ? { unita: dip.unita, fonte: 'toc' as const, chiamate: 0, tokenStimati: 0 } : await M!.mappaCurriculumAI(struttura, v, seg, dip.ia);
    if (conPag) m.unita = ProgrammaPiano.allunga(m.unita, pag);
    // l'AI annota le stesse unità (concetti in più per l'abbinamento); se le ha create lei, si riabbina sulle sue
    const base = m.unita;
    if (prog && prog.applicato && m.fonte === 'ai') { const p2 = ProgrammaPiano.abbinaProgramma(conProgramma, m.unita, pag); if (p2.applicato) prog = p2; m.unita = taglia(m.unita, p2.applicato ? p2 : prog); }
    else if (prog && prog.applicato) m.unita = taglia(m.unita, prog);
    // 157 fase 3: con l'AI, Claude sceglie tra le pagine candidate di ogni voce e ne cita una frase, che il motore controlla sul PDF
    if (prog && prog.voci && dip.ia && typeof VerificaProgramma !== 'undefined') {   // chunk piano-crea.js (il wizard)
      const { chiamate, token, ...pv } = await VerificaProgramma.verifica(conProgramma, base, pag, dip.ia);
      m.chiamate += chiamate; m.tokenStimati += token; if (pv.applicato) { prog = pv; m.unita = taglia(base, pv); }
    }
    if (prog && prog.voci) m.unita = fuoco(ordinaFoglio(m.unita, prog.voci), prog.voci);   // 157: ordine delle sezioni del foglio (fase 4), pagine richieste (all. 4)
    let vP = v, unitaP = scelte(m.unita).map(senzaZ), gr: ReturnType<typeof gradinoDi> | null = null;
    if (g0) {   // 156: tagli del gradino scelto, ricalcolati sulle unità finali (quelle dell'AI, se ha mappato)
      gr = gradinoDi(v, unitaP, ctx, g0); vP = gr.v;
      unitaP = unitaP.filter(u => gr!.tenute.has(u.uid)).map(u => ({ ...u, ...gr!.z.get(u.uid) }));
      fatt = calcolaFattibilita(vP, resta(unitaP, vP, dip.fatti), ctx);
    } else if (m.fonte === 'ai') fatt = stimaVera(scelte(m.unita));
    if (fatt.stato === 'critico' && !g0) return { piano: null, fatt, segnali: seg, fonte: m.fonte, chiamate: m.chiamate, tokenStimati: m.tokenStimati, struttura, scala: scala(v, scelte(m.unita), ctx) };
    const piano = compila(vP, unitaP, fatt);
    piano.fonteMappa = m.fonte; if (via.size) piano.unitaFuori = m.unita.filter(u => via.has(u.uid)).map(senzaZ);
    if (gr) {   // i vincoli restano quelli scelti (Ricalcola riapplica il gradino); le unità fuori (G6) restano nel piano per tornarci
      piano.vincoliAI = { ...v, gradino: g0, taglio: vP.taglio };
      piano.gradino = { g: g0, tolto: gr.tolto, ...(gr.fuori ? { fuori: gr.fuori } : {}), ...(gr.compresse ? { compresse: gr.compresse } : {}) };
      const fu = m.unita.filter(u => !gr!.tenute.has(u.uid)).map(senzaZ); if (fu.length) piano.unitaFuori = fu;
    }
    if (prog) piano.programma = { ...prog, tenute: prog.tenute.slice(0, 500), escluse: prog.escluse.slice(0, 200), nonTrovati: prog.nonTrovati.slice(0, 300), ...(prog.voci ? { voci: prog.voci.slice(0, 300) } : {}) };
    return { piano, fatt, segnali: seg, fonte: m.fonte, chiamate: m.chiamate, tokenStimati: m.tokenStimati, struttura, errore: (m as any).errore };
  }

  return {
    quotaFatta, quotaParti, daFare, minutiPer, nonEntrati, NOMI_G, gradinoScelta, taglioDei, tagliDei, finDi, riservaDi, chiuso, oreUsabili, giorniFinaleDi, segnaliIper, capacita, oreNecessarie, calcolaFattibilita, unitaDaStruttura, applicazioniDaTitolo, ordinaFoglio, fuoco,
    ordineTopologico, ordineLogica, sanitizzaPrereq, intervalliFsrs, s0, compilaTimelineNeuro, creaPiano, scala, MAX_TOKEN_MAPPA, pulisci, scartoPagine, modalitaOffloading };
})();
Object.assign(Pianificatore, MotorePiano);
