// ============================================================
// 07-pianiai.ts — v0.55 (BP4) Interfaccia del Pianificatore Neuro-Algoritmico Ibrido.
// Collega il modulo puro Pianificatore (07-pianificatore.ts) a: Google Calendar `primary` (sola lettura, opt-in),
// Drive (PDF delle fonti), IA (catena «genera», 1 chiamata JSON ≤1800 token), statq (ipercorrezioni), IndexedDB.
// Opt-in puro: un piano 'ai_neuro' nasce solo da «✨ Crea Piano Intelligente»; gli altri piani non vengono toccati.
// v0.56 (BP5): intensità, avvisi dei guard-rail biologici, Burnout Circuit Breaker post-quiz (0 token).
// D19 (06/12): profilo di studio a schede (rMEQ, sonno, pausa) fuori dal modulo, 0 token; tolte le 3 domande AI sulla materia.
// ============================================================

const PianiAI = (() => {
  const eAI = (p: any): p is PkPianoAI => !!p && p.origine === 'ai_neuro';
  const pianiAI = (): PkPianoAI[] => Studio.pkPiani().filter(eAI) as PkPianoAI[];

  /** v0.58 (Q4): codice materia di un quiz creato in app (sk «qc-…»), dal campo materia del record qcreato. */
  function materiaDiSk(sk: string): string | undefined {
    if (/^[A-Z]+-\d/.test(sk || '')) return sk.split('-')[0];   // v0.58.3: schede importate da Drive («B-3.3.1-5»)
    if (!/^qc-/.test(sk || '')) return undefined;
    const r = Stato.prendi<QCreato>(sk); if (!r || r.deleted || !r.materia) return undefined;
    return materiaUnica(r.materia);
  }
  /** I record statq con la materia dei quiz creati (materiaQ), per segnaliIper/monitoraAffaticamento. */
  const statqConMateria = (): Array<StatQ & { materiaQ?: string }> => Stato.tutti<StatQ>('statq').map(s => { const m = materiaDiSk(s.sk); return m ? { ...s, materiaQ: m } : s; });
  /** Minuti già occupati quel giorno dagli altri piani attivi (non AI): v.min se c'è, altrimenti 45 per voce. */
  function minutiAltriPiani(data: string): number {
    let tot = 0;
    for (const p of Studio.pianiAttivi()) {
      if (eAI(p)) continue;
      for (const g of p.giorni) for (const v of g.voci) if (!v.speciale && Studio.dataVoce(v, g, p.id) === data && !Studio.stepFatto(v.k, p)) tot += (v as any).min || 45;
    }
    return tot;
  }

  /** Piani-equità: se una materia del gruppo non è più tra i piani attivi (eliminata), la sua parte torna alle altre in proporzione
   *  alle loro quote; rimasta sola, il piano non ha più quota. Al Ricalcola e a «Cambia gradino». */
  function gruppoVivo(v: VincoliPianoAI, pid: string): VincoliPianoAI {
    if (!v.gruppo || !v.quota) return v;
    const vivi = new Map(Studio.pianiAttivi().filter(eAI).map(p => [p.id, p]));
    const gr = v.gruppo.filter(id => id === pid || vivi.has(id)); if (gr.length === v.gruppo.length) return v;
    const s = gr.reduce((t, id) => t + (id === pid ? +v.quota! : +(vivi.get(id)!.vincoliAI.quota || 0)), 0);
    return gr.length < 2 || !(s > 0) ? { ...v, quota: undefined, gruppo: undefined } : { ...v, gruppo: gr, quota: Math.round(+v.quota / s * 1000) / 1000 };
  }
  /** Sessioni con orario degli altri piani AI attivi (non `pid`), alla loro data reale (voci spostate comprese). */
  const altriAI = (pid?: string): IntervalloOcc[] => Studio.pianiAttivi().filter(eAI).filter(p => p.id !== pid).flatMap(p => p.giorni.flatMap(g => g.voci.filter(v => v.ora && v.min)
    .map(v => { const i = daDt(Studio.dataVoce(v, g, p.id) + 'T' + Studio.oraVoce(v, p.id)); return { inizio: dtStr(i), fine: dtStr(piuMinuti(i, v.min!)), pid: p.id }; })));
  /** Impegni dell'app (U-019) + sessioni degli altri piani AI (allineamento 1) tra due date, estremi inclusi: sincrono. */
  const occApp = (da: string, a: string, pid?: string): IntervalloOcc[] =>
    Pianificatore.occupatoDaApp(Stato.tutti<Evento>('evento').flatMap(ev => occorrenze(ev, daYmd(da), piuGiorni(daYmd(a), 1)))).concat(altriAI(pid));
  /** 24/12 (1.4.f): dove mettere una voce spostata in `data`. Vuoto = la sua ora va bene, o quel giorno non c'è posto; se no il primo spazio negli orari del piano
   *  libero da impegni, altri piani e altre voci di questo. Prima cambiava solo il giorno, e la voce finiva sopra a un'altra. */
  function oraLibera(k: string, data: string, pid: string): string {
    const p = pianiAI().find(x => x.id === pid), v = p?.giorni.flatMap(g => g.voci).find(x => x.k === k); if (!p || !v?.ora || !v.min || !p.vincoliAI?.finestreSettimanali) return '';
    const adesso = new Date(), blocco = (ora: string, min: number) => { const i = daDt(data + 'T' + ora); return { inizio: dtStr(i), fine: dtStr(piuMinuti(i, min)) }; }, sue = p.giorni.flatMap(g => g.voci.filter(x => x.k !== k && x.ora && x.min && !x.isBuffer && Studio.dataVoce(x, g, pid) === data));
    const occ = occApp(data, data, pid).concat(sue.map(x => blocco(Studio.oraVoce(x, pid)!, x.min!)), data === ymd(adesso) ? [{ inizio: data + 'T00:00', fine: dtStr(adesso) }] : []);
    const lib = Pianificatore.finestreLibere(p.vincoliAI, data, occ).filter(x => x[1] - x[0] >= v.min!), o = Pianificatore.minDi(v.ora);
    return !lib[0] || lib.some(x => x[0] <= o && o + v.min! <= x[1]) ? '' : Pianificatore.hhmm(lib[0][0]);
  }
  function dipendenze(o: { usaAI: boolean; testoIndice?: string; unita?: UnitaAI[]; pid?: string; titolo?: string; materia?: string }): DipPianificatore {
    return {
      oggi: ymd(new Date()), adesso: new Date().toTimeString().slice(0, 5),
      // U-019 (08/12): anche gli impegni dell'app, ricorrenze espanse e categorie nascoste comprese (nascondere dalla vista non libera l'ora)
      // allineamento 1 (08/12): e le sessioni con orario degli altri piani AI attivi (prima due piani si sovrapponevano)
      occupato: async (da, a) => occApp(da, a, o.pid).concat(await GCal.occupatoPrimary(da, a)),
      minutiAltriPiani, statq: statqConMateria, leggiFonte: id => Biblioteca.leggiFonte(id, false, undefined, undefined, o.materia),   // C1: chunk biblioteca.js, caricato prima di creaPiano
      ia: o.usaAI && !Dominio.senzaAI() ? (m, x) => IA.testo(m as any, 'genera', { maxOut: x.maxOut, archetipo: x.archetipo } as any).then(r => r.testo) : undefined,
      // 157: testo delle pagine di un PDF della Biblioteca (una volta per versione, poi dalla cache del dispositivo)
      testoPagine: async id => { const p = Biblioteca.pdfDi(id); return p && !p.segmentoDa ? TestoPdf.tutte(async () => (await Biblioteca.file(id)).blob, 'pag:' + id + '@' + (p.versione || ''), 'struttura') : null; },
      testoIndice: o.testoIndice, unita: o.unita, pid: o.pid, titolo: o.titolo,
      ritenzione: (min, esame) => Ripassi.ritenzione(ymd(new Date()), min, esame), intervallo: Ripassi.intervallo,   // v0.57 (A16): unica fonte
    };
  }

  /** K-17: un salvataggio dell'utente rimette anche un piano eliminato. C2 (20/12): uno automatico (`auto`) no, e parte solo dopo la prima
   *  sync dell'avvio (gli agganci sotto lo controllano), così una copia vecchia non batte la lapide arrivata da un altro dispositivo. */
  /** 23/12: mai prima della versione che copre: se quella arriva da un dispositivo con l'ora avanti, `importa` rifiutava il salvataggio in silenzio. */
  function salvaPiano(p: PkPianoAI, auto = false): boolean {
    const era = Stato.prendi<Rec & { contenuto?: PkPianoAI }>('pk-' + p.id)?.contenuto; if (era && (p.rev || 0) > (era.rev || 0)) p.ric = Math.max(Date.now(), (era.ric || 0) + 1);   // 24/12: quando è stato ricalcolato (Studio.dataVoce); cresce anche se l'orologio torna indietro
    p.aggiornato = new Date(Math.max(Date.now(), (Date.parse(era?.aggiornato || '') || 0) + 1)).toISOString(); return Studio.importa(p, false, !auto); }
  const adesso = (id: string) => Stato.prendi<Rec & { contenuto?: PkPianoAI }>('pk-' + id)?.contenuto;
  /** 25/12 (rilievo di D): «Annulla» rimette la copia di prima solo se il piano è ancora quello scritto da qui (`mio`). Se intanto è cambiato o è stato
   *  eliminato su un altro dispositivo resta com'è, e lo si dice. Test: test/annulla_altrove.py */
  function rimetti(copia: PkPianoAI, mio: PkPianoAI, zitto = false): boolean {
    const ora = adesso(copia.id), nudo = (p: PkPianoAI) => ({ ...p, aggiornato: '', ric: 0 }); if (!ora) return zitto ? false : nonCe('piano');
    if (!StatQC.uguali(nudo(ora), nudo(mio))) { if (!zitto) avviso('Il piano è cambiato intanto: resta com’è.', 6000); return false; }
    return salvaPiano(copia);
  }
  /** «Annulla» su più piani, se solo una parte torna: un avviso solo, con i nomi (rilievo di D, 25/12). */
  const diRimessi = (si: string[], no: string[]): void => avviso((si.length ? 'Rimessi com’erano: ' + si.join(', ') + '. ' : '') + 'Cambiati o eliminati intanto, non toccati: ' + no.join(', ') + '.', 9000);
  /** U-057 (08/12): titolo con la data leggibile («🧠 Chimica entro 29 dic»); prima nasceva con la data ISO. `migraTitoli` sistema i piani
   *  già salvati (registro MIGRAZIONI, idempotente): solo il titolo automatico, dal record salvato (non dalla vista con gli innesti di Drive). */
  const entro = (data: string): string => fmt(daYmd(data), { day: 'numeric', month: 'short' });
  const titolo = (cod: string, data: string): string => '🧠 ' + nomeMateria(cod) + ' entro ' + entro(data);
  /** R-8.1 (SCOUT 8, 20/12): data obiettivo spostata da «Ore e livello» → il titolo automatico segue la data nuova; uno scritto a mano resta. */
  const titoloPerData = (t: string, prima: string, dopo: string): string => { const m = /^(🧠 .+ entro )(.+)$/.exec(t || ''); return m && prima !== dopo && (m[2] === entro(prima) || m[2] === prima) ? m[1] + entro(dopo) : t; };
  function migraTitoli(): number {
    if (!Drive.primaFatta) { void Drive.primaSync().then(migraTitoli); return 0; }   // C2
    let n = 0;
    for (const r of Stato.tutti<Rec>('pacchetto')) {
      const c = (r as { contenuto?: PkPianoAI }).contenuto, m = eAI(c) ? /^(🧠 .+ entro )(\d{4}-\d{2}-\d{2})$/.exec(c.titolo || '') : null;
      if (c && m && salvaPiano({ ...c, titolo: m[1] + entro(m[2]) }, true)) n++;
    }
    return n;
  }

  // ---------- v0.56 (BP5): profilo biopsicologico (solo su questo dispositivo) ----------
  const CHIAVE_PROFILO = 'imc-profilo-bio';
  function profiloSalvato(): ProfiloBiopsicologico | null {
    try { const x = localStorage.getItem(CHIAVE_PROFILO); return x ? Pianificatore.normalizzaProfilo(JSON.parse(x)) : null; } catch (_) { return null; }
  }
  /** false = non salvato, e lo ha già detto: chi chiama non dice «aggiornato» (23/12). */
  function salvaProfilo(p: ProfiloBiopsicologico): boolean { try { localStorage.setItem(CHIAVE_PROFILO, JSON.stringify(p)); return true; } catch (_) { avviso('Profilo non salvato: la memoria di questo dispositivo è piena o bloccata.', 8000); return false; } }
  /** D19 (06/12): il questionario a schede sta nel chunk profilo-studio.js; restituisce il profilo salvato, o null se chiuso senza salvare. */
  const chiediProfilo = (crea = false): Promise<ProfiloBiopsicologico | null> =>
    caricaChunk('profilo-studio.js', () => typeof ProfiloStudio !== 'undefined').then(() => ProfiloStudio.apri(crea), () => { avviso('Profilo non disponibile: controlla la connessione.'); return null; });

  /** 08/12: il wizard sta nel chunk piano-crea.js (07-pianocrea.ts). `dalLibro`: true = il libro più adatto della Biblioteca; un id = quel libro. */
  let aprendo = false;   // un doppio tocco mentre i pezzi si caricano apriva due moduli
  function apri(dalLibro: boolean | string = false, gen?: AvvioSchede): void {
    if (aprendo) return; aprendo = true;
    // I4: con schede nei corsi (o per rigenerare un piano gen-…) serve anche la parte delle schede; se non si carica, resta il resto del modulo
    const schede = gen || tutteLeSchede().length ? caricaMotoreStudio().then(caricaControlliSessione).catch(e => console.warn('Metodi del piano', e)).then(() => caricaChunk('piano-schede.js', () => typeof PianoSchede !== 'undefined')).catch(e => { if (gen) throw e; }) : Promise.resolve();
    schede.then(() => caricaChunk('piano-crea.js', () => typeof PianoCrea !== 'undefined')).then(() => PianoCrea.apri(dalLibro, gen), () => avviso('Creazione del piano non disponibile: controlla la connessione.')).finally(() => { aprendo = false; });
  }

  // ---------- hook post-quiz (Stadio 5, 0 token) ----------
  /** v0.57.1 (Q3): restituisce una funzione che rimette i piani com'erano prima dell'anticipo («Annulla» del quiz). */
  function dopoQuiz(sk: string, caso: string): () => void {
    const oggi = ymd(new Date()), prima: [PkPianoAI, PkPianoAI][] = [];
    if (!Drive.primaFatta) return () => undefined;   // C2: prima della sync dell'avvio niente ritocchi automatici
    for (const p of pianiAI()) {
      if (Studio.nascosto(p.id)) continue;
      const copia = JSON.parse(JSON.stringify(p)) as PkPianoAI;
      const r = Pianificatore.hookIpercorrezione(p, { oggi, sk, caso, materia: materiaDiSk(sk) }, occApp(oggi, ymd(piuGiorni(new Date(), 3)), p.id));   // allineamento 3
      if (!r) continue;
      salvaPiano(r.piano, true); prima.push([copia, r.piano]);
      avviso('🧠 ' + (caso === 'illusione_competenza' ? 'Illusione di competenza' : 'Risposta fortunata') + ': anticipo l\'applicazione dal ' + r.da.slice(8, 10) + '/' + r.da.slice(5, 7) + ' al ' + r.a.slice(8, 10) + '/' + r.a.slice(5, 7) + '.', 6000);
    }
    return () => { for (const x of prima) rimetti(...x); };
  }

  // ---------- v0.56 (BP5 §4.2): Burnout Circuit Breaker, 0 token ----------
  /** 24/12 (N28): un altro dispositivo ha ricalcolato mentre qui si spuntavano gli argomenti. Le voci nuove hanno un'altra chiave e le spunte andavano perse ovunque.
   *  Solo qui c'è ancora il piano di prima: per ogni livello di un argomento si spunta, in ordine, la stessa parte di lavoro nelle voci nuove. Mai una voce già toccata. */
  function portaSpunte(p: PkPianoAI): void {
    const n = Studio.pkPiani().find(x => x.id === p.id) as PkPianoAI | undefined; if (!n || !eAI(n)) return;
    const voci = (x: PkPianoAI) => x.giorni.flatMap(g => g.voci).filter(v => v.uid && v.min && !v.speciale && !v.isRipassoFSRS && v.livelloCognitivo);
    const liv = (x: PkPianoAI, v: VocePianoAI) => Pianificatore.livelliVoce(x.vincoliAI, v.livelloCognitivo!, { f: v.livelloFino, s: v.senza2 }).map(l => v.uid + '~' + l);
    const nn = voci(n), chiavi = new Set(nn.map(v => v.k)), q = new Map<string, { fatto: number; tot: number; data: string }>(); let perse = false;
    for (const v of voci(p)) for (const l of liv(p, v)) {
      const x = q.get(l) || { fatto: 0, tot: 0, data: '' }; q.set(l, x); x.tot += v.min!; if (!Studio.stepFatto(v.k, p)) continue;
      x.fatto += v.min!; const d = Studio.prog('step-' + v.k)?.data || ''; if (d > x.data) x.data = d; if (!chiavi.has(v.k)) perse = true;
    }
    if (!perse) return;
    const gruppi = new Map<string, VocePianoAI[]>(); for (const v of nn) { const k = liv(n, v).join(); gruppi.set(k, [...gruppi.get(k) || [], v]); }
    gruppi.forEach((l, k) => {
      const x = k.split(',').map(y => q.get(y)), quota = Math.min(...x.map(y => y ? y.fatto / y.tot : 0)), meta = quota * l.reduce((t, v) => t + v.min!, 0) + 1;
      let gia = l.reduce((t, v) => t + (Studio.stepFatto(v.k, n) ? v.min! : 0), 0);
      for (const v of l) if (!Studio.stepFatto(v.k, n) && !Studio.prog('step-' + v.k) && gia + v.min! <= meta) { gia += v.min!; Studio.segna('step-' + v.k, { fatta: true, ...(x[0]!.data ? { data: x[0]!.data } : {}) }); }
    });
  }
  /** 24/12 (N17): piani intelligenti cambiati da un altro dispositivo, con più piani attivi: AdattaPiano guarda se ora si accavallano. */
  function dopoUnione(cambiati: Rec[], prima: Map<string, Rec>, modo = 'unisci'): void {
    if (modo === 'unisci') for (const r of prima.values()) { const p = (r as unknown as { contenuto: PkPiano }).contenuto; if (eAI(p)) portaSpunte(conVincoli(p)); }
    if (pianiAI().length > 1 && cambiati.some(r => eAI((r as { contenuto?: PkPiano }).contenuto))) adatta(A => A.dopoUnione(new Map([...prima.values()].map(r => (r as unknown as { contenuto: PkPianoAI }).contenuto).filter(eAI).map(p => [p.id, conVincoli(p)]))));
  }
  /** Dopo un errore nel quiz (e all'apertura dei piani): chiude i de-load scaduti e, se la fatica scatta, attiva il de-load 48 h. */
  function controllaFatica(): () => void {
    const oggi = ymd(new Date()), prima = new Map<string, PkPianoAI>(), mio = new Map<string, PkPianoAI>(); let stats: any[] | null = null, vivo = true; const daFare: PkPianoAI[] = [];
    if (!Drive.primaFatta) return () => undefined;   // C2
    for (const p0 of pianiAI()) {
      let p: PkPianoAI = p0;
      const agg = Pianificatore.aggiornaDeload(p, oggi);
      if (agg) { prima.set(p0.id, JSON.parse(JSON.stringify(p0))); salvaPiano(agg, true); mio.set(p0.id, p = agg); if (!agg.deload!.attivo) avviso('🌱 De-load finito: torno al livello ' + agg.livelloIntensita + '.', 5000); }
      if (!p.livelloIntensita || Studio.nascosto(p.id) || (p.deload && p.deload.attivo)) continue;
      stats = stats || statqConMateria();
      const f = Pianificatore.monitoraAffaticamento(stats, { oggi, materia: p.vincoliAI.materiaCodice });
      if (!f.trigger) continue;
      const d = Pianificatore.attivaDeload(p, { oggi, motivo: f.condA ? 'errori +' + Math.round((f.tasso2g - f.mediaStorica) * 100) + '% in 2 giorni' : 'ipercorrezioni ×2 in 48 h' });
      if (!d) continue;
      // U-187 (08/12): il de-load si salva solo col piano ricalcolato dalla sua fine (prima: capitoli incollati 2 giorni dopo)
      if (!prima.has(p0.id)) prima.set(p0.id, JSON.parse(JSON.stringify(p0)));
      daFare.push(d);
    }
    // 24/12 (N10): uno alla volta. Insieme, ognuno vedeva gli orari vecchi dell'altro: voci sovrapposte e giorni oltre le ore scritte
    if (daFare.length) void adatta(async A => { for (const d of daFare) await A.ricalcola(d, undefined, { vivo: () => vivo && adesso(d.id)?.aggiornato === d.aggiornato }).then(si => { if (si) mio.set(d.id, adesso(d.id)!); }).catch(e => { console.warn('De-load', e); }); });
    return () => { vivo = false; prima.forEach((p, id) => { const m = mio.get(id); if (m) rimetti(p, m); }); };
  }

  /** 18/12 (scouting tetto-analitico-persona, scelta B): lo studio analitico (L1 lezione + L3 quiz elaborativi, senza ripassi né offloading)
   *  sommato su TUTTI i piani AI attivi, giorno per giorno da oggi. Ogni piano rispetta il suo tetto, la persona no (3 materie ≈ 490 min).
   *  Soglia = tetto analitico del livello più alto tra i piani (230 al livello 3; 230 se nessun piano ha un livello): un riferimento
   *  (Ericsson 1993, media osservata [C]), non un limite. Si avvisa, non si taglia: decide l'utente. */
  function carico(): { soglia: number; giorni: [string, number][]; max: [string, number] | null } {
    const ps = Studio.pianiAttivi().filter(eAI) as PkPianoAI[], oggi = ymd(new Date()), m = new Map<string, number>();
    const soglia = Math.max(...ps.map(p => p.livelloIntensita ? Pianificatore.configLivello(p.livelloIntensita).capSforzoAnaliticoMin : 0), 0) || 230;
    for (const p of ps) for (const g of p.giorni) for (const v of g.voci)
      if ((v.livelloCognitivo === 1 || v.livelloCognitivo === 3) && !v.isRipassoFSRS && !v.isOffloading && v.min) { const d = Studio.dataVoce(v, g, p.id); if (d >= oggi) m.set(d, (m.get(d) || 0) + v.min); }
    const giorni = [...m].filter(([, x]) => x > soglia).sort((a, b) => a[0] < b[0] ? -1 : 1);
    return { soglia, giorni, max: giorni.reduce<[string, number] | null>((a, x) => !a || x[1] > a[1] ? x : a, null) };
  }
  /** La riga dell'avviso sotto il piano: giorni sopra soglia, il più pesante, e la scelta («Tieni così» lo nasconde finché il carico non cambia). */
  const firmaCarico = (c: ReturnType<typeof carico>) => c.giorni.length + '|' + c.max!.join('|'), tenuto = (c: ReturnType<typeof carico>) => localStorage.getItem('imc-carico-ok') === firmaCarico(c);
  function avvisoCarico(p: PkPianoAI): HTMLElement | null {
    const c = carico(), mx = c.max; if (!mx || tenuto(c)) return null;
    const firma = firmaCarico(c);
    const n = c.giorni.length, el: HTMLElement = h('div.pai-carico', { role: 'note' },
      h('p', null, '⚠ Studio impegnativo oltre ' + durata(c.soglia) + ' in ' + n + (n === 1 ? ' giorno' : ' giorni') + ', sommando le materie: il più pesante ' + durata(mx[1]) + ' il ' + mx[0].slice(8, 10) + '/' + mx[0].slice(5, 7) + '.'),
      h('p.tenue.piccolo', null, 'È un riferimento, non un limite: per ricordare conta di più dormire 7–9 ore.'),
      h('div.chips', null, h('button.chip', { type: 'button', onclick: () => { localStorage.setItem('imc-carico-ok', firma); el.remove(); } }, 'Tieni così'),
        h('button.chip', { type: 'button', onclick: () => adatta(A => A.modifica(p)) }, '↻ Ricalcola…')));
    return el;
  }
  /** 19/12 (allineamento a): la frase per l'avviso di «Piano creato» (dopo «Crea» si arriva su oggi e l'avviso del piano resta sopra lo schermo). */
  function fraseCarico(): string | null {
    const c = carico(), n = c.giorni.length; if (!c.max || tenuto(c)) return null;
    return '⚠ studio impegnativo oltre ' + durata(c.soglia).trim() + ' in ' + n + (n === 1 ? ' giorno' : ' giorni') + ', sommando le materie';
  }
  /** 19/12 (allineamento b): in Oggi, dentro «Studio di oggi», una riga solo se quel giorno è oltre soglia; «Tieni così» la nasconde anche qui. */
  function caricoGiorno(d: string): HTMLElement | null {
    const nb = (t: string) => t.trim().replace(/ /g, '\u00a0');   // la durata non va a capo a metà («3 h 50 min»)
    const c = carico(), x = c.giorni.find(g => g[0] === d); if (!x || tenuto(c)) return null;
    return h('div.pai-carico.pai-carico-oggi', { role: 'note' }, h('p', null, '⚠ Oggi ' + nb(durata(x[1])) + ' di studio impegnativo, oltre ' + nb(durata(c.soglia)) + ': è un riferimento, non un limite.'),
      h('button.btn-testo', { type: 'button', onclick: () => vaiStudio('piano') }, 'Vedi il piano'));
  }
  // ---------- azioni sul piano ----------
  /** 03/12: ore/livello, ricalcolo e timer → piano stanno nel chunk piano-adatta.js. */
  const adatta = (f: (A: typeof AdattaPiano) => void) => caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined').then(() => f(AdattaPiano), () => avviso('Piano non disponibile: controlla la connessione.'));
  function bottoni(p?: PkPiano): HTMLElement | null {
    if (!eAI(p)) return null;   // v0.57: si crea da «＋ Crea piano» (scegliPiano), qui solo le azioni del piano
    const dl = p.deload && p.deload.attivo ? p.deload : null;
    // 05/12 (simulazione studente, intervento 2): erano fino a 7 pulsanti allo stesso livello (regola ⭐ dei menu: > 5 → tendina).
    // In vista resta l'azione che serve per l'esame: dal 16/12 (G-1, scelta dell'utente) «Prepara la giornata»; «Prepara i quiz dell'esame»
    // (tutte le unità già spuntate) è la sua voce «Tutto il piano» del tocco prolungato;
    // avvisi, programma, pausa, ore, ricalcolo ed eliminazione vanno nel menu «⋯ Altre azioni del piano» (aiuto «pianoaltro»),
    // dal 14/12 lo stesso di tutti i piani (voci() qui sotto, menuPiano in 07-generatore).
    return h('span', null,
      p.livelloIntensita ? h('span.tenue.piccolo', { title: (p.avvisiBio || []).join(' ') }, dl ? ' 🛌 De-load fino al ' + dl.fino.slice(8, 10) + '/' + dl.fino.slice(5, 7) + ' (L' + dl.livelloRidotto + ' → L' + dl.livelloTarget + ') ' : (p.vincoliAI && p.vincoliAI.personalizzata ? ' Personalizzata · ' + p.vincoliAI.maxOreGiorno + ' h ' : ' L' + p.livelloIntensita + ' ')) : null,
      // 16/12 notte (utente): «Prepara la giornata», quiz e flashcard delle giornate scelte (giornata.js); tieni premuto per oggi, domani, tutto il piano
      tastoGiornata(p.id), avvisoCarico(p),
      p.unita.some(u => pdfCambiato(p, u)) ? h('div.pai-carico', { role: 'note' }, h('p', null, icona('avvertenza', 18), ' Il PDF è cambiato: controlla le pagine.'),
        h('button.btn-testo', { type: 'button', onclick: () => libroPiano(p) }, 'Controlla')) : null);
  }
  /** Redesign Piano (14/12): le azioni dei piani AI entrano nel menu unico «⋯ Altre azioni del piano» (menuPiano, 07-generatore). */
  function voci(p: PkPianoAI): VoceTendina[] {
    const nas = Studio.nascosto(p.id), cop = p.avvisiCopertura && p.avvisiCopertura.length ? p.avvisiCopertura.length : 0;
    return [
        // 25/12: una voce sola per programma e copertura: «Gestisci» non supera mai 7 voci
        cop || p.programma && p.programma.applicato ? { testo: p.programma?.applicato ? '📋 Programma d’esame' : '🕳 ' + cop + ' avvisi di copertura', azione: () => programma(p) } : null,
        { testo: nas ? '▶ Riprendi il piano' : '⏸ Pausa del piano', azione: () => { Studio.nascondiPiano(p.id, !nas); disegna(); if (nas) adatta(A => A.ripreso(p)); } },
        // voce 4c (ok utente): una voce sola per «Ore e livello» e «Ricalcola da oggi»; il foglio ha anche l'«Ordine» dei materiali
        { testo: '📖 Libro e pagine…', azione: () => libroPiano(p) },
        { testo: '↻ Ricalcola…', azione: () => adatta(A => A.modifica(p)) },
        { testo: '🗑 Elimina il piano', pericolo: true, azione: () => adatta(A => void A.elimina(p)) }];
  }

  /** U-186 (08/12): limite serale detto sotto «Alle» (creazione e «⚙ Ore e livello»). Si vede solo se «Alle» va oltre le 21:30;
   *  acceso, il piano usa la fascia fino ad «Alle» (`limiteSera`); spento, si ferma alle 21:30 come prima, ma lo dice. */
  function sceltaSera(alle: HTMLInputElement, acceso: boolean): { el: HTMLElement; limite: () => string | undefined; accendi: () => void } {
    const c = h('input', { type: 'checkbox', checked: acceso }) as HTMLInputElement, nota = h('span'), eti = h('span');
    const el = h('div.pai-sera.tenue.piccolo', null, nota, h('label', { style: { display: 'block' } }, c, eti));
    const oltre = () => { const m = /^(\d\d):(\d\d)/.exec(alle.value); return !!m && +m[1] * 60 + +m[2] > Pianificatore.LIMITE_SERA; };
    const agg = () => { el.style.display = oltre() ? '' : 'none'; eti.textContent = ' Studia fino alle ' + alle.value;
      nota.textContent = c.checked ? '🌙 Dormi almeno 7 ore: il sonno dopo lo studio fissa ciò che hai studiato.' : '🌙 Il piano si ferma alle 21:30, prima del ripasso serale e del sonno.'; };
    alle.addEventListener('input', agg); c.addEventListener('change', agg); agg();
    return { el, limite: () => oltre() && c.checked ? alle.value : undefined, accendi: () => { c.checked = true; agg(); } };
  }

  /** Voce 4c (20/12): la tendina «Ordine» dei materiali, unica per la creazione e il Ricalcola (voci in Pianificatore.LOGICHE).
   *  Senza AI (modalità senza AI o `ai` spenta) le logiche AI restano in elenco, spente e con il perché; si torna alla scelta
   *  di prima quando l'AI si riaccende. */
  function sceltaOrdine(val: string, ai?: HTMLInputElement): HTMLSelectElement {
    const s = selettore(Pianificatore.LOGICHE, val), agg = () => {
      const no = Dominio.senzaAI() || !!ai && !ai.checked, era = s.options[0].disabled;
      if (no && !era) val = s.value;
      for (const o of Array.from(s.options)) if (o.value !== 'corso') { o.disabled = no; o.textContent = o.textContent!.replace(/\(.*\)/, no ? '(serve l’AI)' : '(AI)'); }
      if (no) s.value = 'corso'; else if (era) s.value = val;
    };
    // 21/12 (proposta 7, Brunmair & Richter 2019 [A]): alternare argomenti aiuta con esercizi e casi da distinguere, ≈ 0 su capitoli di
    // sola teoria. La riga lo dice quando «Misto» è scelto; nessun riconoscimento della materia (vale per ogni libro).
    const nm = h('div.tenue.piccolo.nota-misto', null, 'Misto alterna argomenti diversi: aiuta con esercizi e casi da distinguere; sui capitoli di sola teoria va meglio «Per argomento».');
    const misto = () => { if (s.value !== 'misto') nm.remove(); else if (!nm.isConnected) (s.closest('label.riga') || s).after(nm); };
    s.setAttribute('aria-label', 'Ordine dei materiali'); if (ai) ai.addEventListener('change', () => { agg(); misto(); }); agg();
    s.addEventListener('change', misto); setTimeout(misto);
    return s;
  }

  /** Voce 4c: «Ordine» nel Ricalcola di un piano (foglio di AdattaPiano), predefinita la logica salvata o «Per argomento». Un piano senza
   *  etichette le prende una volta sola dall'annotazione dell'indice sulle unità salvate (stima dei token sotto la tendina); `prima`
   *  la fa partire se serve. Se l'AI non risponde il piano segue l'ordine del corso, e lo dice. Le etichette salvate costano 0 token. */
  function ordine(p: PkPianoAI): { el: HTMLElement; s: HTMLSelectElement; prima: () => Promise<unknown> } {
    const tutte = p.unita.concat(p.unitaFuori || []), arg = () => tutte.some(u => u.arg), s = sceltaOrdine(p.vincoliAI.logica || 'argomento'), nota = h('div.tenue.piccolo');
    const mappa = () => caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'), ia = () => s.value !== 'corso' && !arg() && dipendenze({ usaAI: true }).ia;
    const scrivi = () => { nota.textContent = s.value === 'corso' ? '' : !ia() ? 'Argomenti già etichettati: 0 token.' : typeof MappaPiano !== 'undefined' ? 'L’AI etichetta prima gli argomenti, una volta sola: circa ' + MappaPiano.stima(tutte).toLocaleString('it') + ' token.' : ''; };
    s.addEventListener('change', scrivi); void mappa().then(scrivi, () => undefined);
    if (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto) setTimeout(() => conAiuti(() => Aiuti.uno('ricalcola'), true), 600);   // tutorial al primo uso
    return { el: h('div.pai-ordine', null, riga('Ordine', s), nota), s, prima: async () => { const f = ia(); if (!f) return;
      avviso('L’AI etichetta gli argomenti…'); let e = 'risposta vuota';
      try { await mappa(); e = (await MappaPiano.annotaIndice(tutte, p.vincoliAI, null, f)).errore || e; } catch (x) { e = String(x); }
      if (!arg()) avviso('Etichette non riuscite (' + e.slice(0, 80) + '): resta l’ordine del corso.', 8000); } };
  }

  /** 157 allineamento 3: la finestra «Programma d’esame» (dal piano e dall’avviso di Crea piano) con il rapporto voce per voce:
   *  verificata (pagina e frase citata), da controllare (trovata dall’app, non da Claude), non trovata. Prima stava in AdattaPiano. */
  function programma(p: PkPianoAI): void {
    const g = p.programma, c = p.avvisiCopertura || [], cop = c.length ? c.length + ' avvisi di copertura\n' + c.join('\n') : '';
    if (!g?.applicato) { if (cop) void chiedi('Copertura del piano', [{ testo: 'Ho capito', valore: 'ok' }], c.join('\n')); return; }
    const v = g.voci || [], n = (s: string) => v.filter(x => x.stato === s).length, a = n('assente');
    void chiedi('Programma d’esame', [{ testo: 'Ho capito', valore: 'ok' }], (v.length ? n('verificata') + ' verificate, ' + n('trovata') + ' da controllare, ' + a + ' non trovat' + (a === 1 ? 'a' : 'e') + '\n'
      + v.map(x => '• ' + x.voce + ': ' + (x.stato === 'assente' ? 'non trovata nel libro' : (x.stato === 'verificata' ? 'verificata' : 'da controllare') + ', p. ' + x.pagina + (x.citazione ? ' «' + x.citazione.slice(0, 90) + '»' : ''))).join('\n') + '\n' : '')
      + 'In programma: ' + g.tenute.length + ' unità.' + (g.escluse.length ? '\nFuori programma (non pianificate): ' + g.escluse.join(' · ') : '')
      + (!v.length && g.nonTrovati.length ? '\nArgomenti senza voce nell’indice (da studiare a parte): ' + g.nonTrovati.join(' · ') : '') + (cop && '\n\n' + cop));
  }

  /** 22/12: con questa data non si crea un piano: lo dice e risponde true. Con una data passata rispondeva «Le ore non bastano» e proponeva di togliere unità. */
  function dataNo(d: string, giorni: number, chiudi?: () => void): boolean {
    const n = d && giorni ? giorniA(d) : NaN, no = isNaN(n) ? 'Scegli la data e almeno un giorno.' : n < 0 ? 'La data dell’esame è già passata (' + dataBreve(daYmd(d)) + '): scegline una fra almeno 3 giorni.'
      : n > 2 ? '' : 'L’esame è ' + ['oggi', 'domani', 'fra 2 giorni'][n] + ': un piano nuovo non fa in tempo a mettere lezioni, gli ultimi giorni servono a ripassare. Per un altro esame scegli una data fra almeno 3 giorni.';
    if (no) avviso(no, n >= 0 && chiudi ? 12000 : 4000, undefined, n >= 0 && chiudi ? [{ testo: 'Vai al ripasso', fn: () => { chiudi(); studioNuovo() ? vai('oggi') : vaiStudio('carte'); } }] : undefined); return !!no;
  }
  return { oraLibera, dataNo, apri, programma, dopoQuiz, dopoUnione, controllaFatica, bottoni, voci, minutiAltriPiani, eAI, carico, caricoGiorno, fraseCarico, dipendenze, gruppoVivo, salvaPiano, rimetti, diRimessi, adatta, profiloSalvato, salvaProfilo, chiediProfilo, codiciMaterie, materiaDiSk, sceltaSera, sceltaOrdine, ordine, titolo, titoloPerData, migraTitoli };
})();
