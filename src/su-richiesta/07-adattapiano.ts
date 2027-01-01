// 07-adattapiano.ts — 03/12: il piano intelligente si adatta (chunk piano-adatta.js, caricato al primo uso).
// 1) «↻ Ricalcola…» (era «⚙ Ore e livello»): ordine dei materiali (voce 4c), ore al giorno, fasce, giorni, intensità e data si cambiano anche dopo la creazione.
// 2) Timer → piano: a fine sessione su una voce del piano i minuti reali (correggibili) danno il ritmo personale
//    e la parte non finita; «Ricalcola» ripianifica da oggi solo il lavoro che manca, con le durate al tuo ritmo.
// Tutto a 0 token: nessuna chiamata AI.

const AdattaPiano = (() => {
  type Fatti = Record<string, { data: string; quota: number }>;
  type StatoSvolto = { fatti: Fatti; ritmo: number; misurati: number; viste: Map<VocePianoAI, number>; mat: Svolto[]; /** «uid~Ll» fatti a metà, con le altre parti fuori dal piano */ meta: string[]; /** la voce è spuntata, o riconosciuta da un lavoro più recente di ogni «da fare» del suo livello */ fatta: (v: VocePianoAI) => boolean };
  const voci = (p: PkPianoAI) => p.giorni.flatMap(g => g.voci.map(v => ({ v, g })));
  /** La parte senza il numero del ricalcolo («…~L1-2.r3» → «…~L1-2»): è la stessa prima e dopo «Ricalcola». */
  const base = (k: string) => k.replace(/\.r\d+$/, '');
  const conConti = () => caricaChunk('piano-crea.js', () => typeof ContiRicalcolo !== 'undefined');
  const usoPronto = () => caricaChunk('uso.js', () => typeof Uso !== 'undefined').catch(() => undefined);
  const dataFatta = (k: string, d: string) => Studio.prog('step-' + k)?.data || d;

  type Prog = { id: string; fatta?: boolean; updatedAt: number };
  /** Quando l'utente ha rimesso «da fare» ogni livello («uid~Ll» → ms). */
  function segniDi(p: PkPianoAI, prog: Prog[]): Map<string, number> {
    const m = new Map<string, number>(), pid = p.id.replace(/^ai-/, '');
    for (const r of prog) if (!r.fatta) { const [, i, u, l] = r.id.split('~'), k = l && u + '~' + l.slice(0, 2); if (k && i === pid) m.set(k, Math.max(r.updatedAt, m.get(k) || 0)); }
    return m;
  }
  /** 23/12: scrive in `fatti` il lavoro svolto per livello. Fra spunte e timer (`grup`) e materiali di studio (`mat`: lezione → L1, carte → L2,
   *  quiz → L3) vale il massimo, mai la somma; fra più materiali dello stesso tipo il più avanti. Un quiz sotto le 5 domande non chiude il
   *  livello. L4 (transfer) solo se le risposte sono in due giorni diversi o almeno 4 giorni dopo la lezione. `prog` = i progressi: un livello
   *  che l'utente ha rimesso «da fare» conta solo il lavoro svolto dopo. Rende le voci riconosciute con l'ora dell'ultimo
   *  lavoro svolto (non quella del ricalcolo: un altro dispositivo che ricalcola dopo vincerebbe sul segno «da fare»). Niente spunte scritte. */
  function conSvolto(p: PkPianoAI, fatti: NonNullable<DipPianificatore['fatti']>, grup: Map<string, LivelloSvolto>, mat: Svolto[], prog: Prog[], oggi: string): Map<VocePianoAI, number> {
    const pid = p.id.replace(/^ai-/, '') + '~', sv: typeof fatti = {}, viste = new Map<VocePianoAI, number>(), segni = segniDi(p, prog), giorno = (t: number) => ymd(new Date(t));
    const dopo = (k: string) => segni.get(k) || 0, segna = (k: string, t: number) => segni.set(k, Math.max(t, dopo(k))), livelli = (x: LivelloSvolto, l: number) => Pianificatore.livelliVoce({ ...p.vincoliAI, taglio: undefined, gradino: 1 }, l, x);
    grup.forEach((x, c) => { const [u, l] = c.split('~L'), t = dopo(c); for (const i of livelli(x, +l)) segna(u + '~L' + i, t); });
    const giuste = new Map<string, [number, number]>(), ultimo = new Map<string, number>(), l1 = new Map<string, number>(), gg = new Map<string, number[]>();
    for (const m of mat) if (m.u.startsWith(pid)) for (const l of m.t === 'lez' ? [1] : m.t === 'carte' ? [2] : [3, 4]) {
      const u = m.u.slice(pid.length), k = u + '~L' + l, tt = m.tt.filter(t => t > dopo(k)); if (m.due) fatti[u + '~C'] = { data: m.due, quota: m.q! }; if (!tt.length) continue; ultimo.set(k, Math.max(ultimo.get(k) || 0, ...tt));
      const q = Math.min(1, tt.length / (l > 2 ? Math.max(5, m.tot) : m.tot));
      if (!sv[k] || sv[k].quota < q) sv[k] = { data: giorno(Math.max(...tt)), quota: q };
      if (l === 1) l1.set(u, Math.min(l1.get(u) || Infinity, ...tt)); if (l === 4) gg.set(k, tt.concat(gg.get(k) || []));
      if (m.t === 'quiz') { const q = giuste.get(u) || [0, 0]; if (l === 3) giuste.set(u, [q[0] + (m.ok || 0), q[1] + m.tt.length]); }
    }
    giuste.forEach(([ok, n], u) => { if (ok < n * .6) fatti[u + '~D'] = { data: oggi, quota: 0 }; });
    gg.forEach((tt, k) => { const u = k.split('~')[0], t = l1.get(u), d = t ? giorno(t) : (grup.get(u + '~L1') || { data: '' }).data, z = giorno(Math.max(...tt)); if (giorno(Math.min(...tt)) === z && !(d && z >= ymd(piuGiorni(daYmd(d), 4)))) delete sv[k]; });
    grup.forEach((x, c) => {
      // 28/12 (R43.d): se le altre parti sono uscite dal piano, quella finita vale la sua quota e non tutto il livello: al secondo «Ricalcola» una lezione a metà era «già fatta»
      const [u, l] = c.split('~L'), lv = livelli(x, +l), fatto = x.fatto + x.fin, q = fatto > 0 ? x.v.length && x.fatto ? Math.round(fatto / x.tot * 100) / 100 : Pianificatore.quotaParti(x.d) : 0, qm = Pianificatore.quotaFatta(sv, u, lv);
      if (qm > q) for (const v of x.v) { x.fin += (v.intero || [v.min!])[0]; if (x.fin <= qm * x.tot + 1) viste.set(v, Math.max(...lv.map(i => sv[u + '~L' + i] && ultimo.get(u + '~L' + i) || 0))); }
      else for (const i of lv) { const k = u + '~L' + i; delete sv[k]; if (q) fatti[k] = { data: x.data || oggi, quota: q }; }
    });
    Object.assign(fatti, sv);
    return viste;
  }
  /** Ritmo (minuti reali ÷ previsti sulle voci finite col timer, da 60 min misurati) e lavoro fatto per «uid~Ll» / «uid~Rn».
   *  22/12: i minuti segnati prima di un «Ricalcola» stanno su chiavi che non ci sono più; si contano sulla stessa parte (`base`), misurata
   *  intera (`intero`). Prima il secondo «Ricalcola» rimetteva nel piano il lavoro già fatto a metà.
   *  23/12: con `mat` (materiali di studio) conta anche il lavoro svolto lì: conSvolto). `viste` = voci riconosciute adesso;
   *  quelle riconosciute prima (`v.mat`) contano come fatte, ma non nel ritmo. */
  function stato(p: PkPianoAI, mat: Svolto[] = [], rim?: Set<string>): StatoSvolto {
    // `rim` = argomenti che l'anteprima rimette da fare adesso: come se il segno fosse già scritto. I minuti fino al giorno del segno non contano più
    const ora = Date.now(), prog = Stato.tutti<Progresso>('progresso').concat([...rim || []].flatMap(u => [1, 2, 3, 4].map(l => ({ id: '~' + p.id.replace(/^ai-/, '') + '~' + u + '~L' + l, fatta: false, updatedAt: ora } as Progresso))));
    const segni = segniDi(p, prog), reali = minutiPerVoce((k, g) => { const [, i, u, l] = k.split('~'), t = l && 'ai-' + i === p.id && segni.get(u + '~' + l.slice(0, 2)); return !!t && g <= ymd(new Date(t)); });
    const fatta = (v: VocePianoAI) => Studio.stepFatto(v.k, p) && (v.isRipassoFSRS || !rim?.has(v.uid!) && (Studio.stepFatto(v.k) || (v.mat || 0) > (segni.get(v.uid + '~L' + v.livelloCognitivo) || 0)));
    let prev = 0, real = 0;
    const fatti: Fatti = {}, tutte = voci(p).filter(x => !x.v.speciale && !x.v.isRipassoFSRS && x.v.uid && x.v.min), finita = (v: VocePianoAI) => Studio.stepFatto(v.k), intera = (v: VocePianoAI) => (v.intero || [v.min!])[0];
    const di = new Map<string, VocePianoAI>(), min = new Map<VocePianoAI | string, number>();
    for (const { v } of tutte) { const b = '=' + base(v.k), o = di.get(b); di.set(v.k, v); if (!o || finita(o)) di.set(b, v); }   // la parte: prima la voce ancora da finire
    reali.forEach((x, k) => { const v = di.get(k) || di.get('=' + base(k)) || base(k); min.set(v, (min.get(v) || 0) + x); });
    for (const { v } of tutte) {
      const r = min.get(v);
      if (r && finita(v)) { prev += intera(v); real += r; }
    }
    const ritmo = prev >= 60 ? Math.round(Math.min(1.6, Math.max(0.6, real / prev)) * 100) / 100 : 1;
    const grup = new Map<string, LivelloSvolto>();
    for (const { v, g } of voci(p)) if (v.isRipassoFSRS && finita(v)) fatti[v.k.split('~').slice(2).join('~')] = { data: dataFatta(v.k, g.data), quota: 1 };
    for (const { v, g } of tutte) {
      const c = v.uid + '~L' + v.livelloCognitivo, x = grup.get(c) || { tot: 0, fatto: 0, data: '', fin: 0, v: [] }, m = intera(v); x.f = v.livelloFino || x.f; x.s ||= v.senza2;
      if (v.intero) x.tot = (x.m = m) * v.intero[1]; else x.tot += m;   // le voci sono in ordine di data: vale la misura dell'ultimo ricalcolo
      // parte finita = tutti i suoi minuti; parte iniziata = minuti reali al tuo ritmo, mai oltre il 90%
      if (fatta(v)) { const d = dataFatta(v.k, g.data); if (d > x.data) x.data = d; x.fin += m; (x.d ||= []).push(v); }
      else { x.v.push(v); x.fatto += Math.min(0.9 * m, (min.get(v) || 0) / ritmo); }
      grup.set(c, x);
    }
    // parti uscite dal piano con un ricalcolo, senza essere segnate finite: i loro minuti valgono finché il livello è aperto
    min.forEach((r, k) => {
      const [, pid, u, l] = String(k).split('~'), x = l && 'ai-' + pid === p.id && grup.get(u + '~' + l.replace(/-\d+$/, ''));
      if (x && x.m) x.fatto += Math.min(0.9 * x.m, r / ritmo);
    });
    const viste = conSvolto(p, fatti, grup, mat, prog, ymd(new Date())); return { fatti, ritmo, misurati: prev, viste, mat, fatta, meta: [...grup].filter(([c, x]) => !x.v[0] && fatti[c]?.quota < 1).map(([c]) => c) };
  }

  /** Lo stato con i materiali già svolti (i loro chunk si caricano solo qui, al ricalcolo). */
  const svolto = (p: PkPianoAI, rim?: Set<string>) => caricaChunk('studio-nuovo.js', () => typeof Materiali !== 'undefined').then(conConti).then(() => stato(p, ContiRicalcolo.svolti(Materiali.tutto().l), rim), e => (avviso(String(e)), stato(p, [], rim)));

  /** Ricalcola da oggi: solo il lavoro che manca, durate al ritmo misurato; le voci fatte (fino a oggi) restano dove sono.
   *  U-187 (08/12): `dl` = de-load appena attivato su `p` (attivaDeload). Si ripianifica dalla fine del de-load: i giorni del
   *  de-load restano interi (ripasso leggero, Wakeful Rest) e i loro ripassi contano come già messi, così non si raddoppiano.
   *  Prima attivaDeload incollava i capitoli 2 giorni dopo con il loro orario: giorni oltre le ore, sovrapposizioni, L1 dopo L3.
   *  Se dalla fine del de-load il piano non regge, il de-load non si applica (si dice perché); `vivo` false = annullato nel frattempo. */
  async function prepara(p: PkPianoAI, v0?: VincoliPianoAI, dlo?: StatoDeload, o: { s?: StatoSvolto; dip?: Partial<DipPianificatore> } = {}): Promise<{ r: Awaited<ReturnType<typeof Pianificatore.creaPiano>>; s: StatoSvolto; n: PkPianoAI | null }> {
    await pronto();
    const oggiV = ymd(new Date()), oggi = dlo ? dlo.fino : oggiV, s = o.s || await svolto(p), rev = (p.rev || 0) + 1, vb = v0 || p.vincoliAI;
    if (dlo) for (const { v, g } of voci(p)) if (v.isRipassoFSRS && g.data >= oggiV && g.data < oggi) s.fatti[v.k.split('~').slice(2).join('~')] = { data: g.data, quota: 1 };
    // D19 (allineamento A): il ricalcolo usa il profilo di studio attuale, non quello salvato nel piano alla creazione
    // piani-equità: la parte di una materia eliminata del gruppo torna alle altre
    const v = PianiAI.gruppoVivo(vb.livelloIntensita ? { ...vb, profiloBio: PianiAI.profiloSalvato() || vb.profiloBio, livelloIntensita: v0 ? vb.livelloIntensita : Pianificatore.livelloEffettivo(p, oggi) } : vb, p.id);
    const tutte = (p.unita || []).concat(p.unitaFuori || []), unita = tutte.map(u => ({ ...u, minutiBase: Math.round(u.minutiBase * s.ritmo) }));   // 156: le unità fuori (G6) tornano se c'è tempo
    const r = await Pianificatore.creaPiano(v, { ...PianiAI.dipendenze({ usaAI: false, unita, pid: p.id, titolo: PianiAI.titoloPerData(p.titolo, p.vincoliAI?.dataTarget || '', vb?.dataTarget || '') }), fatti: s.fatti, rev, ...(vb.giornata ? { minutiAltriPiani: (d: string) => PianiAI.minutiAltriPiani(d) + altri(p, d) } : {}), ...(dlo ? { oggi, adesso: undefined } : {}), ...o.dip });
    const n = r.piano; if (!n) return { r, s, n };
    n.unita = tutte.filter(u => n.unita.some(x => x.uid === u.uid));   // 23/12: anche senza gradino, se no le unità tornate dentro si perdevano
    n.rev = rev;
    if (n.unitaFuori) n.unitaFuori = tutte.filter(u => !n.unita.includes(u));   // senza il ritmo: non si moltiplica a ogni ricalcolo
    n.vincoliAI = { ...vb, profiloBio: v.profiloBio, quota: v.quota, gruppo: v.gruppo, taglio: n.vincoliAI.taglio }; if (s.ritmo !== 1) n.ritmo = s.ritmo;   // livello scelto, non quello del de-load
    conAvvisi(n);
    if (!v0) n.deload = p.deload;
    n.avvisiCopertura = p.avvisiCopertura; n.programma = p.programma;   // assenti restano assenti: JSON non scrive undefined
    // a ritroso, ognuna in testa: prima le finite, poi quelle da fare (stato() conta le parti in quest'ordine)
    const giorno = (data: string) => n.giorni.find(y => y.data === data) || n.giorni[n.giorni.push({ data, voci: [] }) - 1];   // 23/12: mai due volte lo stesso giorno, nemmeno col de-load
    for (const g of [...p.giorni].reverse()) {
      if (dlo && g.data >= oggiV && g.data < oggi) { giorno(g.data).voci.unshift(...g.voci); continue; }   // U-187: i giorni del de-load restano interi
      // 23/12 (B-1): una voce finita prima del suo giorno passa a quando è stata finita. Prima usciva dal piano e il secondo «Ricalcola» la rimetteva da fare
      for (const x of [...g.voci].reverse()) if (s.viste.has(x) || (x.speciale ? Studio.svolta(x, p) : s.fatta(x)) && !voci(n).some(y => y.v.k === x.k)) {   // 23/12: anche le riconosciute, senza spunta. 6g.1.bq: anche le speciali spuntate; la chiave ha la data, se il piano nuovo la rimette è già lei
        const t = s.viste.get(x);
        giorno(g.data > oggiV ? t ? ymd(new Date(t)) : Studio.svolta(x, p) || oggiV : g.data).voci.unshift({ ...x, mat: t || x.mat });   // nessun doppione: le voci nuove hanno «.rN» e i ripassi fatti non si rimettono
      }
    }
    n.giorniTeoria = n.giorni.sort((a, b) => a.data < b.data ? -1 : 1).length;
    return { r, s, n };
  }
  /** Minuti già in calendario quel giorno per gli altri piani attivi: le ore scritte in «Ricalcola» sono di tutta la giornata. */
  const altri = (p: PkPianoAI, d: string) => (Studio.pianiAttivi() as PkPianoAI[]).filter(x => PianiAI.eAI(x) && x.id !== p.id).reduce((t, x) => t + x.giorni.reduce((q, g) => q + (g.data === d ? g.voci.reduce((m, v) => m + (v.min || 0), 0) : 0), 0), 0);
  const pronto = () => Promise.all([Studio.pronto(), usoPronto()]);   // R4: con i minuti della lezione; 09/12: come la creazione, a pacchetti del sito caricati (contano nei minuti già occupati)

  /** Il ricalcolo senza anteprima: il de-load (`dl`) e chi ha già i vincoli. Se non ci sta tutto si apre l'anteprima, il piano resta com'è. */
  async function ricalcola(p: PkPianoAI, v0?: VincoliPianoAI, dl?: { vivo: () => boolean }): Promise<boolean> {
    const dlo = dl && p.deload, { r, s, n } = await prepara(p, v0, dlo); if (dl && !dl.vivo()) return false;
    const gm = dlo ? dlo.fino.slice(8, 10) + '/' + dlo.fino.slice(5, 7) : '';
    if (!n) { if (dlo) avviso('Servirebbe un de-load di 48 h, ma dal ' + gm + ' il piano non regge: niente de-load. ' + r.fatt.rimedi.map(x => x.testo).join(' · '), 12000); else modifica(p); return false; }
    PianiAI.salvaPiano(n, !!dl);   // C2: il de-load è automatico, «Ricalcola» e «Ore e livello» sono dell'utente
    avviso(dlo ? '🛌 ' + dlo.motivo + '. Per 48 h livello ' + dlo.livelloRidotto + ': ripassi leggeri e riposo a occhi chiusi; il resto riparte dal ' + gm + '.' : '↻ Piano ricalcolato da oggi' + (s.ritmo !== 1 ? ' · ritmo ×' + s.ritmo + ' (' + s.misurati + ' min misurati)' : '') + (s.viste.size ? ' · ' + s.viste.size + ' già svolte' : '') + ' (' + n.statoFattibilita + ').', 7000);
    disegna();
    return true;
  }

  // ---------- 14/12: intensità 4 «Personalizzata» (creatore del piano e «⚙ Ore e livello») ----------
  const PERS = 4, PERS_VOCE: [string, string] = ['4', '4 · Personalizzata'];
  /** Config unica per livello e ore: 1–3 come prima (i 4–5 vecchi, senza `personalizzata`, restano 3). Con 4 i parametri del livello
   *  più vicino per ore (fino a 2,5 h Leggero, fino a 4,5 h Standard, oltre Intensivo) e le ore scelte (0,5–14, passo 0,5) senza tetto. */
  function configPer(livello: number, ore: number): ConfigLivelloIntensita {
    if (+livello !== PERS) return Pianificatore.configLivello(livello);
    const o = Math.min(14, Math.max(0.5, Math.round((+ore || 3) * 2) / 2)), M = Pianificatore.MATRICE_LIVELLI;
    return { ...(M.find(c => o <= c.oreRealiMax) || M[2]), nome: 'Personalizzata', oreRealiMin: o, oreRealiMax: o };
  }
  /** Guard-rail per livello e ore: con la Personalizzata gli avvisi restano, a parole, ma livello e ore non scendono. */
  function guardia(livello: number, ore: number, profilo?: Partial<ProfiloBiopsicologico> | null, coda = 'Il piano non abbassa le tue ore.'): GuardRailBio {
    if (+livello !== PERS) return Pianificatore.applicaGuardRailBiologici(livello, profilo);
    const c = configPer(PERS, ore), g = Pianificatore.applicaGuardRailBiologici(c.livello, profilo, true);
    if (Pianificatore.normalizzaProfilo(profilo).oreSonnoMedie === '<6') g.avvisi.push('Sotto le 6 ore di sonno la memoria per le cose nuove peggiora: il consiglio è dormirne almeno 7.');
    if (c.oreRealiMax > 7) g.avvisi.push('Con tante ore la resa per ora cala.');
    if (g.avvisi.length) g.avvisi[g.avvisi.length - 1] += ' ' + coda; else if (/pause/.test(coda)) g.avvisi.push(coda);
    return g;
  }
  /** Avvisi della Personalizzata salvati nel piano (il Pianificatore non li scrive: nessun livello abbassato). */
  function conAvvisi(n: PkPianoAI): void {
    const v = n.vincoliAI; if (!v.personalizzata) return;
    const a = guardia(PERS, v.maxOreGiorno, v.profiloBio).avvisi; n.avvisiBio = a.length ? a : undefined;
  }

  /** «↻ Ricalcola…»: l'anteprima (ricalcola.js). Niente si salva prima di «Conferma». */
  const modifica = (p: PkPianoAI, subito?: boolean): void => { void conConti().then(() => caricaChunk('ricalcola.js', () => typeof Ricalcola !== 'undefined')).then(() => Ricalcola.apri(p, subito), e => avviso(String(e))); };

  /** Fine del timer su una voce di un piano intelligente: minuti correggibili, finita o no, poi proposta di ricalcolo.
   *  R4 (16/12): lo stesso foglio alla chiusura della lezione aperta dalla voce (`lez` = la chiave della lezione: minuti attivi di oggi dal registro d'uso);
   *  corretti a mano diventano una sessione, che nel giorno vale come il timer. 23/12: vedi correzioneLezione. */
  async function dopoTimer(k: string, minuti: number, lez?: string): Promise<void> {
    await usoPronto();
    const p = Studio.pkPiani().find(x => PianiAI.eAI(x) && x.giorni.some(g => g.voci.some(v => v.k === k))) as PkPianoAI | undefined;
    const v = p && voci(p).map(x => x.v).find(x => x.k === k);
    if (!p || !v || v.speciale) return;
    const cor = lez && typeof Uso !== 'undefined' ? correzioneLezione(lez, minuti) : undefined;
    if (cor) minuti = cor.minuti;
    const campo = h('input', { type: 'number', min: '1', max: '600', value: String(minuti), inputMode: 'numeric', 'aria-label': 'Minuti studiati' }) as HTMLInputElement;
    const chiudiCon = (finita: boolean) => {
      const m = Math.round(parseFloat(campo.value) || 0);
      const s = Stato.tutti<Sessione>('sessione').filter(x => x.k === k).sort((x, y) => x.inizio < y.inizio ? 1 : -1)[0];
      if (cor) cor.salva(m, k, v.t);
      else if (s && m > 0 && m !== s.minuti) { s.minuti = m; Stato.salva(s); }
      if (finita) Studio.segnaStepAMano(k, p, true);
      sh.chiudi();
      const prima = p.ritmo || 1, st = stato(p), cambia = Math.abs(st.ritmo - prima) >= 0.1;
      if (!finita || cambia) void chiedi('Ripianificare le prossime sessioni?', [{ testo: '↻ Ricalcola', valore: 'si' }],
        (finita ? '' : 'Il resto di «' + v.t + '» passa alle prossime sessioni. ') + (cambia ? 'Il tuo ritmo è ×' + st.ritmo + ' rispetto alle stime: le durate si adattano.' : ''))
        .then(r => { if (r === 'si') modifica(p); });
      else disegna();
    };
    const sh = foglio({ titolo: 'Fine sessione', corpo: h('div.modulo', null,
      h('p', null, v.t), h('div.tenue.piccolo', null, 'Previsti ' + v.min + ' min. ' + (lez ? 'Sotto, i minuti attivi di oggi nella lezione. ' : '') + 'Correggili se non tornano.'),
      riga('Minuti studiati', campo),
      h('div.bottoni', null,
        h('button.btn', { onclick: () => chiudiCon(true) }, '✓ Finita'),
        h('button.btn.neutro', { onclick: () => chiudiCon(false) }, 'Non ancora'))) });
  }

  /** 21/12: con i mazzi del piano, se lo si sceglie (MazziPiani in 07-carte.ts: qui il chunk era al tetto). */
  /** 24/12 (N9): un piano ripreso torna con gli orari di prima della pausa. Se con gli altri si sovrappone o passa le ore scritte lo si dice, con il Ricalcola a un tocco: non parte da solo. */
  const attivi = () => (Studio.pianiAttivi() as PkPianoAI[]).filter(x => PianiAI.eAI(x));
  function conflitto(l: PkPianoAI[]): boolean {
    const cap = Math.max(...l.map(x => x.vincoliAI.maxOreGiorno)) * 60, oggi = ymd(new Date()), m: Record<string, number> = {}, o: [string, number, number][] = [];
    for (const x of l) for (const { v, g } of voci(x)) if (g.data >= oggi && v.ora && v.min && !Studio.stepFatto(v.k, x)) { const a = +v.ora.slice(0, 2) * 60 + +v.ora.slice(3); m[g.data] = (m[g.data] || 0) + v.min; o.push([g.data, a, a + v.min]); }
    o.sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] - b[1]);
    return l.length > 1 && (Object.values(m).some(x => x > cap) || o.some((x, i) => i > 0 && x[0] === o[i - 1][0] && x[1] < o[i - 1][2]));
  }
  const dillo = (testo: string, p: PkPianoAI) => avviso(testo, 12000, undefined, [{ testo: 'Ricalcola…', fn: () => modifica(p) }]);
  function ripreso(p: PkPianoAI): void { if (conflitto(attivi())) dillo('Piano ripreso, ma in qualche giorno si accavalla con gli altri o supera le ore che hai scritto.', p); }
  /** 24/12 (N17): due dispositivi hanno ricalcolato piani diversi. `prima` = i piani com'erano qui: se si accavallavano già, niente avviso. Si aspetta che non ci siano
   *  fogli, quiz o lezioni aperti né una voce che legge, poi si ricontrolla: nel frattempo può essersi sistemato. */
  let attesa = 0;
  function dopoUnione(prima: Map<string, PkPianoAI>): void {
    if (attesa || conflitto(attivi().map(p => prima.get(p.id) || p)) || !conflitto(attivi())) return;
    const prova = () => { attesa = 0;
      if (!conflitto(attivi())) return;
      if (document.hidden || document.querySelector('dialog[open]') || typeof LezioneVoce !== 'undefined' && LezioneVoce.parla || window.speechSynthesis?.speaking) attesa = window.setTimeout(prova, 3000);
      else dillo('I piani cambiati in due dispositivi o schede si accavallano in qualche giorno, o superano le ore che hai scritto.', attivi()[0]); };
    attesa = window.setTimeout(prova, 3000);
  }
  const elimina = (p: PkPianoAI): Promise<void> => MazziPiani.eliminaPiano(p, disegna);

  return { ripreso, dopoUnione, stato, svolto, conSvolto, prepara, pronto, minuti: () => usoPronto().then(() => minutiPerVoce()), ricalcola, modifica, dopoTimer, elimina, configPer, guardia, conAvvisi, PERS_VOCE };
})();
