// 07-adattapiano.ts — 03/12: il piano intelligente si adatta (chunk piano-adatta.js, caricato al primo uso).
// 1) «↻ Ricalcola…» (era «⚙ Ore e livello»): ordine dei materiali (voce 4c), ore al giorno, fasce, giorni, intensità e data si cambiano anche dopo la creazione.
// 2) Timer → piano: a fine sessione su una voce del piano i minuti reali (correggibili) danno il ritmo personale
//    e la parte non finita; «Ricalcola» ripianifica da oggi solo il lavoro che manca, con le durate al tuo ritmo.
// Tutto a 0 token: nessuna chiamata AI.

const AdattaPiano = (() => {
  type Fatti = Record<string, { data: string; quota: number }>;
  const voci = (p: PkPianoAI) => p.giorni.flatMap(g => g.voci.map(v => ({ v, g })));
  /** La parte senza il numero del ricalcolo («…~L1-2.r3» → «…~L1-2»): è la stessa prima e dopo «Ricalcola». */
  const base = (k: string) => k.replace(/\.r\d+$/, '');
  /** Minuti per chiave di voce: timer + (R4, 16/12) lezione aperta dalla voce (Uso.perVoce, registro d'uso). Nello stesso giorno vale il
   *  timer se la voce ne ha una sessione (corretta a mano): niente doppio conteggio. */
  function minutiPerVoce(): Map<string, number> {
    const m = new Map<string, number>(), timer = new Set<string>();
    for (const s of Stato.tutti<Sessione>('sessione')) if (!s.deleted && s.k) { m.set(s.k, (m.get(s.k) || 0) + minutiSessione(s)); timer.add(base(s.k) + '|' + s.data); }
    if (typeof Uso !== 'undefined') Uso.perVoce(timer).forEach((x, k) => m.set(k, (m.get(k) || 0) + x));
    return m;
  }
  const usoPronto = () => caricaChunk('uso.js', () => typeof Uso !== 'undefined').catch(() => undefined);
  const dataFatta = (k: string, d: string) => Studio.prog('step-' + k)?.data || d;

  /** Ritmo (minuti reali ÷ previsti sulle voci finite col timer, da 60 min misurati) e lavoro fatto per «uid~Ll» / «uid~Rn».
   *  22/12: i minuti segnati prima di un «Ricalcola» stanno su chiavi che non ci sono più; si contano sulla stessa parte (`base`), misurata
   *  intera (`intero`). Prima il secondo «Ricalcola» rimetteva nel piano il lavoro già fatto a metà. */
  function stato(p: PkPianoAI, reali = minutiPerVoce()): { fatti: Fatti; ritmo: number; misurati: number } {
    let prev = 0, real = 0;
    const fatti: Fatti = {}, tutte = voci(p).filter(x => !x.v.speciale && !x.v.isRipassoFSRS && x.v.uid && x.v.min), finita = (v: VocePianoAI) => Studio.stepFatto(v.k, p), intera = (v: VocePianoAI) => (v.intero || [v.min!])[0];
    const di = new Map<string, VocePianoAI>(), min = new Map<VocePianoAI | string, number>();
    for (const { v } of tutte) { const b = '=' + base(v.k), o = di.get(b); di.set(v.k, v); if (!o || finita(o)) di.set(b, v); }   // la parte: prima la voce ancora da finire
    reali.forEach((x, k) => { const v = di.get(k) || di.get('=' + base(k)) || base(k); min.set(v, (min.get(v) || 0) + x); });
    for (const { v } of tutte) {
      const r = min.get(v);
      if (r && finita(v)) { prev += intera(v); real += r; }
    }
    const ritmo = prev >= 60 ? Math.round(Math.min(1.6, Math.max(0.6, real / prev)) * 100) / 100 : 1;
    const grup = new Map<string, { tot: number; fatto: number; data: string; m?: number; apre?: boolean }>();
    for (const { v, g } of voci(p)) if (v.isRipassoFSRS && finita(v)) fatti[v.k.split('~').slice(2).join('~')] = { data: dataFatta(v.k, g.data), quota: 1 };
    for (const { v, g } of tutte) {
      const fatta = finita(v);
      const c = v.uid + '~L' + (v.livelloCognitivo || 1), x = grup.get(c) || { tot: 0, fatto: 0, data: '' }, m = intera(v);
      if (v.intero) x.tot = (x.m = m) * v.intero[1]; else x.tot += m;   // le voci sono in ordine di data: vale la misura dell'ultimo ricalcolo
      if (!fatta) x.apre = true;
      // parte finita = tutti i suoi minuti; parte iniziata = minuti reali al tuo ritmo, mai oltre il 90%
      x.fatto += fatta ? m : Math.min(0.9 * m, (min.get(v) || 0) / ritmo);
      if (fatta) { const d = dataFatta(v.k, g.data); if (d > x.data) x.data = d; }
      grup.set(c, x);
    }
    // parti uscite dal piano con un ricalcolo, senza essere segnate finite: i loro minuti valgono finché il livello è aperto
    min.forEach((r, k) => {
      const [, pid, u, l] = String(k).split('~'), x = l && 'ai-' + pid === p.id && grup.get(u + '~' + l.replace(/-\d+$/, ''));
      if (x && x.m) x.fatto += Math.min(0.9 * x.m, r / ritmo);
    });
    grup.forEach((x, c) => { if (x.fatto > 0) fatti[c] = { data: x.data || ymd(new Date()), quota: x.apre ? Math.round(x.fatto / x.tot * 100) / 100 : 1 }; });
    return { fatti, ritmo, misurati: prev };
  }

  /** Ricalcola da oggi: solo il lavoro che manca, durate al ritmo misurato; le voci fatte (fino a oggi) restano dove sono.
   *  U-187 (08/12): `dl` = de-load appena attivato su `p` (attivaDeload). Si ripianifica dalla fine del de-load: i giorni del
   *  de-load restano interi (ripasso leggero, Wakeful Rest) e i loro ripassi contano come già messi, così non si raddoppiano.
   *  Prima attivaDeload incollava i capitoli 2 giorni dopo con il loro orario: giorni oltre le ore, sovrapposizioni, L1 dopo L3.
   *  Se dalla fine del de-load il piano non regge, il de-load non si applica (si dice perché); `vivo` false = annullato nel frattempo. */
  async function ricalcola(p: PkPianoAI, v0?: VincoliPianoAI, dl?: { vivo: () => boolean }): Promise<boolean> {
    await Promise.all([Studio.pronto(), usoPronto()]);   // R4: con i minuti della lezione; 09/12: come la creazione, a pacchetti del sito caricati (contano nei minuti già occupati)
    const oggiV = ymd(new Date()), dlo = dl && p.deload!, oggi = dlo ? dlo.fino : oggiV, s = stato(p), rev = (p.rev || 0) + 1, vb = v0 || p.vincoliAI;
    if (dlo) for (const { v, g } of voci(p)) if (v.isRipassoFSRS && g.data >= oggiV && g.data < oggi) s.fatti[v.k.split('~').slice(2).join('~')] = { data: g.data, quota: 1 };
    // D19 (allineamento A): il ricalcolo usa il profilo di studio attuale, non quello salvato nel piano alla creazione
    // piani-equità: la parte di una materia eliminata del gruppo torna alle altre
    const v = PianiAI.gruppoVivo(vb.livelloIntensita ? { ...vb, profiloBio: PianiAI.profiloSalvato() || vb.profiloBio, livelloIntensita: v0 ? vb.livelloIntensita : Pianificatore.livelloEffettivo(p, oggi) } : vb, p.id);
    const tutte = (p.unita || []).concat(p.unitaFuori || []), unita = tutte.map(u => ({ ...u, minutiBase: Math.round(u.minutiBase * s.ritmo) }));   // 156: le unità fuori (G6) tornano se c'è tempo
    const r = await Pianificatore.creaPiano(v, { ...PianiAI.dipendenze({ usaAI: false, unita, pid: p.id, titolo: PianiAI.titoloPerData(p.titolo, p.vincoliAI?.dataTarget || '', vb?.dataTarget || '') }), fatti: s.fatti, rev, ...(dlo ? { oggi, adesso: undefined } : {}) });
    if (dl && !dl.vivo()) return false;
    const gm = oggi.slice(8, 10) + '/' + oggi.slice(5, 7);
    // 156: la scala dei gradini (piano-crea.js), anche da «Ore e livello» (v0, A 17/12); il gradino scelto si riapplica
    if (!r.piano) return caricaChunk('piano-crea.js', () => typeof PianoCrea !== 'undefined').then(() => PianoCrea.critico(r, dlo ? gm : '', g => { vb.gradino = g; return ricalcola(p, v0); }, v0 ? undefined : () => modifica(p)));
    const n = r.piano;
    n.unita = n.gradino ? tutte.filter(u => n.unita.some(x => x.uid === u.uid)) : p.unita; n.rev = rev;
    if (n.unitaFuori) n.unitaFuori = tutte.filter(u => !n.unita.includes(u));   // senza il ritmo: non si moltiplica a ogni ricalcolo
    n.vincoliAI = { ...vb, profiloBio: v.profiloBio, quota: v.quota, gruppo: v.gruppo, taglio: n.vincoliAI.taglio }; if (s.ritmo !== 1) n.ritmo = s.ritmo;   // livello scelto, non quello del de-load
    conAvvisi(n);
    if (!v0) n.deload = p.deload;
    n.avvisiCopertura = p.avvisiCopertura; n.programma = p.programma;   // assenti restano assenti: JSON non scrive undefined
    // a ritroso, ognuna in testa: prima le finite, poi quelle da fare (stato() conta le parti in quest'ordine)
    for (const g of [...p.giorni].reverse()) {
      if (dlo && g.data >= oggiV && g.data < oggi) { n.giorni.push(g); continue; }   // U-187: i giorni del de-load restano interi
      // 23/12 (B-1): una voce finita prima del suo giorno passa a quando è stata finita. Prima usciva dal piano e il secondo «Ricalcola» la rimetteva da fare
      for (const x of [...g.voci].reverse()) if (!x.speciale && Studio.stepFatto(x.k, p)) {
        const data = g.data > oggiV ? dataFatta(x.k, oggiV) : g.data;
        (n.giorni.find(y => y.data === data) || n.giorni[n.giorni.push({ data, voci: [] }) - 1]).voci.unshift(x);   // nessun doppione: le voci nuove hanno «.rN» e i ripassi fatti non si rimettono
      }
    }
    n.giorni.sort((a, b) => a.data < b.data ? -1 : 1);
    n.giorniTeoria = n.giorni.length;
    PianiAI.salvaPiano(n, !!dl);   // C2: il de-load è automatico, «Ricalcola» e «Ore e livello» sono dell'utente
    avviso(dlo ? '🛌 ' + dlo.motivo + '. Per 48 h livello ' + dlo.livelloRidotto + ': ripassi leggeri e riposo a occhi chiusi; il resto riparte dal ' + gm + '.' : '↻ Piano ricalcolato da oggi' + (s.ritmo !== 1 ? ' · ritmo ×' + s.ritmo + ' (' + s.misurati + ' min misurati)' : '') + ' (' + n.statoFattibilita + ').', 7000);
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
  function guardia(livello: number, ore: number, profilo?: Partial<ProfiloBiopsicologico> | null): GuardRailBio {
    if (+livello !== PERS) return Pianificatore.applicaGuardRailBiologici(livello, profilo);
    const c = configPer(PERS, ore), g = Pianificatore.applicaGuardRailBiologici(c.livello, profilo, true);
    if (Pianificatore.normalizzaProfilo(profilo).oreSonnoMedie === '<6') g.avvisi.push('Sotto le 6 ore di sonno la memoria per le cose nuove peggiora: il consiglio è dormirne almeno 7. Hai scelto tu: il piano usa le tue ore.');
    if (c.oreRealiMax > 7) g.avvisi.push('Oltre 7 ore al giorno le prove dicono che la resa per ora cala: il piano usa comunque le tue ore.');
    return g;
  }
  /** Avvisi della Personalizzata salvati nel piano (il Pianificatore non li scrive: nessun livello abbassato). */
  function conAvvisi(n: PkPianoAI): void {
    const v = n.vincoliAI; if (!v.personalizzata) return;
    const a = guardia(PERS, v.maxOreGiorno, v.profiloBio).avvisi; n.avvisiBio = a.length ? a : undefined;
  }

  /** Livello minimo che regge le ore chieste (mai sotto quello scelto). */
  function livelloPerOre(liv: number, ore: number): number {
    while (liv < 3 && ore > Pianificatore.configLivello(liv).oreRealiMax) liv++;
    return liv;
  }

  /** «↻ Ricalcola…» su un piano già creato (era «⚙ Ore e livello»; voce 4c: con l'«Ordine» dei materiali in cima, intensità e profilo in Avanzate). */
  function modifica(p: PkPianoAI): void {
    const v0 = p.vincoliAI, f0 = v0.finestreSettimanali[0] || { giornoSettimana: 1, oraInizio: '15:00', oraFine: '19:00' };
    const ore = h('input', { type: 'number', min: '0.5', max: v0.personalizzata ? '14' : '10', step: '0.5', value: String(v0.maxOreGiorno), inputMode: 'decimal', 'aria-label': 'Ore massime al giorno' }) as HTMLInputElement;
    // 14/12: un vecchio 4 o 5 senza `personalizzata` si mostra come 3 (configLivello); «4 · Personalizzata» solo se scelta
    const liv = selettore(Pianificatore.MATRICE_LIVELLI.map(c => [String(c.livello), c.livello + ' · ' + c.nome + ' (fino a ' + c.oreRealiMax + ' h)'] as [string, string]).concat([PERS_VOCE]),
      v0.personalizzata ? '4' : String(Pianificatore.configLivello(p.livelloIntensita || v0.livelloIntensita || 2).livello));
    liv.setAttribute('aria-label', 'Intensità');
    const nota = h('div.tenue.piccolo'), pers = () => +liv.value === PERS;
    // con la Personalizzata le ore non cambiano il livello: la nota dice solo gli avvisi (sonno, oltre 7 h)
    const allinea = () => { if (pers()) { nota.textContent = guardia(PERS, parseFloat(ore.value), prof()).avvisi.join(' '); return; }
      const l = livelloPerOre(+liv.value, parseFloat(ore.value) || 0); if (l !== +liv.value) { liv.value = String(l); nota.textContent = 'Per ' + ore.value + ' h al giorno serve il livello ' + l + '.'; } else nota.textContent = ''; };
    ore.oninput = allinea;
    liv.onchange = () => { ore.max = pers() ? '14' : '10'; const c = configPer(+liv.value, parseFloat(ore.value)).oreRealiMax; if ((parseFloat(ore.value) || 0) > c) ore.value = String(c); nota.textContent = ''; allinea(); };
    const giorni = [1, 2, 3, 4, 5, 6, 0].map(g => h('input', { type: 'checkbox', value: g, checked: v0.finestreSettimanali.some(f => f.giornoSettimana === g) }) as HTMLInputElement);
    const da = h('input', { type: 'time', value: f0.oraInizio, 'aria-label': 'Dalle' }) as HTMLInputElement, a = h('input', { type: 'time', value: f0.oraFine, 'aria-label': 'Alle' }) as HTMLInputElement;
    const data = h('input', { type: 'date', value: v0.dataTarget, min: ymd(new Date()), 'aria-label': 'Data obiettivo' }) as HTMLInputElement;
    const sera = PianiAI.sceltaSera(a, !!v0.limiteSera);   // U-186: stessa scelta della creazione
    let inCorso = false;
    const rigaProf = h('div.prof-riga'), prof = () => PianiAI.profiloSalvato() || v0.profiloBio;
    const disegnaProf = () => { svuota(rigaProf); rigaProf.append(h('span.prof-riga-testo', null, h('b', null, 'Profilo: '), Pianificatore.descriviProfilo(Pianificatore.normalizzaProfilo(prof()))),
      h('button.btn-testo', { type: 'button', onclick: () => void PianiAI.chiediProfilo().then(disegnaProf) }, 'Modifica')); };
    disegnaProf(); allinea();
    const ord = PianiAI.ordine(p);   // voce 4c
    const sh = foglio({ titolo: '↻ Ricalcola', etichettaSalva: 'Ricalcola',
      corpo: h('div.modulo', null,
        h('div.gruppo', null, ord.el, riga('Ore max/giorno', ore), nota),
        h('div.gruppo', null, riga('Giorni', h('span', null, ...giorni.map((c, i) => h('label', { style: { marginRight: '6px' } }, c, maiuscola(GIORNI_BREVI[i]))))), riga('Dalle', da), riga('Alle', a), sera.el, riga('Data obiettivo', data)),
        h('details.pai-indice', null, h('summary', null, 'Avanzate · intensità e profilo'), riga('Intensità', liv), rigaProf)),
      salva: () => {
        if (inCorso) return false;
        const g = giorni.filter(c => c.checked); if (!g.length || !data.value) { avviso('Scegli almeno un giorno e la data.'); return false; }
        const ps = pers(), oreN = ps ? configPer(PERS, parseFloat(ore.value) || v0.maxOreGiorno).oreRealiMax : Math.min(10, Math.max(0.5, parseFloat(ore.value) || v0.maxOreGiorno));
        const gr = guardia(ps ? PERS : livelloPerOre(+liv.value, oreN), oreN, prof()), cap = configPer(ps ? PERS : gr.livello, oreN).oreRealiMax;
        if (oreN > cap) avviso('🛡 Ore ridotte a ' + cap + ' h: tetto del livello ' + gr.livello + '. Per tenerle scegli «4 · Personalizzata». ' + gr.avvisi.join(' '), 8000);
        // B2 (20/12): data spostata → settimana finale dalla data nuova; data uguale → quella salvata (anche la finale d'emergenza)
        const giorniFinale = data.value === v0.dataTarget ? v0.giorniFinale : Pianificatore.giorniFinaleDi(ymd(new Date()), data.value);
        const v: VincoliPianoAI = { ...v0, maxOreGiorno: Math.min(oreN, cap), livelloIntensita: gr.livello, personalizzata: ps || undefined, dataTarget: data.value, giorniFinale,
          finestreSettimanali: g.map(c => ({ giornoSettimana: +c.value, oraInizio: da.value || '15:00', oraFine: a.value || '19:00' })), limiteSera: sera.limite(), logica: ord.s.value as VincoliPianoAI['logica'] };
        inCorso = true;
        void ord.prima()
          .then(() => ricalcola(p, v)).then(ok => { if (ok) sh.chiudi(); }).finally(() => { inCorso = false; });
        return false;
      } });
  }

  /** Fine del timer su una voce di un piano intelligente: minuti correggibili, finita o no, poi proposta di ricalcolo.
   *  R4 (16/12): lo stesso foglio alla chiusura della lezione aperta dalla voce (`lez` = la chiave della lezione: minuti attivi di oggi dal registro d'uso);
   *  corretti a mano diventano una sessione, che nel giorno vale come il timer. 23/12: una sola per lezione e giorno, si riscrive; la volta dopo
   *  il foglio propone il numero corretto più i minuti fatti da allora. */
  async function dopoTimer(k: string, minuti: number, lez?: string): Promise<void> {
    await usoPronto();
    const p = Studio.pkPiani().find(x => PianiAI.eAI(x) && x.giorni.some(g => g.voci.some(v => v.k === k))) as PkPianoAI | undefined;
    const v = p && voci(p).map(x => x.v).find(x => x.k === k);
    if (!p || !v || v.speciale) return;
    const g = ymd(new Date()), id = 'ses-' + g + '-' + lez, gia = lez ? Stato.tutti<Sessione>('sessione').find(x => x.id === id) : undefined;
    const [sec, tim] = lez && lezioniStudiate(g).get(g)?.get(lez) || [minuti * 60, 0];
    if (lez) minuti = Math.round(gia ? gia.minuti + Math.max(0, sec - gia.lz![1]) / 60 : minuti);
    const campo = h('input', { type: 'number', min: '1', max: '600', value: String(minuti), inputMode: 'numeric', 'aria-label': 'Minuti studiati' }) as HTMLInputElement;
    const chiudiCon = (finita: boolean) => {
      const m = Math.round(parseFloat(campo.value) || 0);
      const s = Stato.tutti<Sessione>('sessione').filter(x => !x.deleted && x.k === k).sort((x, y) => x.inizio < y.inizio ? 1 : -1)[0];
      if (lez) { if (m > 0 && (gia || m !== minuti)) Stato.salva({ id, type: 'sessione', updatedAt: 0, data: g, inizio: dtStr(new Date()), minuti: m, k, titolo: v.t, lz: [lez, Math.round(sec), Math.round(tim)] } as Sessione); }
      else if (s && m > 0 && m !== s.minuti) { s.minuti = m; Stato.salva(s); }
      if (finita) Studio.segnaStepAMano(k, p, true);
      sh.chiudi();
      const prima = p.ritmo || 1, st = stato(p), cambia = Math.abs(st.ritmo - prima) >= 0.1;
      if (!finita || cambia) void chiedi('Ripianificare le prossime sessioni?', [{ testo: '↻ Ricalcola', valore: 'si' }],
        (finita ? '' : 'Il resto di «' + v.t + '» passa alle prossime sessioni. ') + (cambia ? 'Il tuo ritmo è ×' + st.ritmo + ' rispetto alle stime: le prossime durate si adattano.' : ''))
        .then(r => { if (r === 'si') void ricalcola(p); });
      else disegna();
    };
    const sh = foglio({ titolo: 'Fine sessione', corpo: h('div.modulo', null,
      h('p', null, v.t), h('div.tenue.piccolo', null, 'Previsti ' + v.min + ' min. ' + (lez ? 'Sotto, i minuti attivi di oggi nella lezione. ' : '') + 'Correggi i minuti se non tornano.'),
      riga('Minuti studiati', campo),
      h('div.bottoni', null,
        h('button.btn', { onclick: () => chiudiCon(true) }, '✓ Finita'),
        h('button.btn.neutro', { onclick: () => chiudiCon(false) }, 'Non ancora'))) });
  }

  /** 21/12: con i mazzi del piano, se lo si sceglie (MazziPiani in 07-carte.ts: qui il chunk era al tetto). */
  const elimina = (p: PkPianoAI): Promise<void> => MazziPiani.eliminaPiano(p, disegna);

  return { stato, minuti: () => usoPronto().then(minutiPerVoce), ricalcola, modifica, dopoTimer, elimina, configPer, guardia, conAvvisi, PERS_VOCE };
})();
