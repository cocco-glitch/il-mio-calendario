// 07-ripianifica.ts — Ripianifica gli step in ritardo del piano principale (F5 ridotta, v0.10).
//
// Gli step non completati con data passata vengono spostati in avanti con Studio.sposta(): i progressi
// non cambiano mai, cambia solo il giorno (record 'spostamento'). Due modi, scelti nell'anteprima:
//  - "prima possibile": il primo giorno utile con meno di 3 step;
//  - "giorni leggeri": il giorno utile con meno step (a parità, il più vicino).
// Giorni utili: da domani all'ultimo giorno prima della chiusura della teoria; esclusi simulazioni,
// verifica, chiusura, sprint, riposo. Le "Riserva" accettano al massimo 2 step, gli altri 3.
// U-209 (09/12): nei piani AI conta il tempo, non il numero: uno step entra in un giorno (o in un buffer) solo se ci sta nelle ore massime.

const Ripianifica = (() => {
  const VIETATI = /^(SIM|VERIFICA|CHIUSURA|SPRINT|RIPOSO|FINALE)/;   // v0.19: anche i giorni finali dei piani generati
  const piu = (k: string, n: number) => { const d = daDt(k); d.setDate(d.getDate() + n); return ymd(d); };

  /** Step in ritardo del piano principale, nell'ordine del piano. */
  function inRitardo(oggiK = ymd(new Date()), p: PkPiano | null = Studio.pkPiano()): { k: string; t: string; da: string }[] {
    if (!p || (p.modo === 'raffinamento' && !/^gen-/.test(p.id))) return [];
    const out: { k: string; t: string; da: string }[] = [];
    for (const g of p.giorni) for (const v of g.voci) {
      const d = Studio.dataVoce(v, g, p.id);
      if (!v.speciale && d < oggiK && !Studio.stepFatto(v.k, p)) out.push({ k: v.k, t: v.t, da: d });
    }
    return out;
  }

  /** U-209 (09/12): nei piani AI il tetto del giorno è in minuti (ore massime; il giorno prima dell'esame 60′), non in numero di step:
   *  «capienza» contava le voci del giorno più pieno + 1 e lasciava 228 minuti su 120. Negli altri piani resta il conto degli step. */
  type ConAI = { vincoliAI?: { dataTarget: string; maxOreGiorno?: number; giornata?: boolean }; capienza?: number };
  const vincoli = (p: PkPiano | null) => p ? (p as unknown as ConAI).vincoliAI : undefined;
  const minV = (v: unknown): number => +((v as { min?: number }).min || 0);
  const tettoMin = (p: PkPiano, d: string): number => { const v = vincoli(p); if (!v) return Infinity;
    return d === piu(v.dataTarget, -1) ? 60 : Math.max(0.5, Number(v.maxOreGiorno) || 2) * 60 - altri(p, d); };
  /** 24/12 (1.4.g): se le ore scritte valgono per tutta la giornata («Tutti i piani attivi») contano anche i minuti degli altri piani: con due piani si arrivava a 569′ su 300. */
  function altri(p: PkPiano, d: string): number {
    if (!vincoli(p)?.giornata) return 0;
    return Studio.vociDelGiorno(daYmd(d)).reduce((t, x) => t + (x.p.id === p.id || (x.v as { isBuffer?: boolean }).isBuffer || Studio.stepFatto(x.v.k, x.p) ? 0 : minV(x.v) || (x.v.speciale ? 0 : 45)), 0);
  }
  /** Minuti per giorno, simulazioni e revisioni comprese (24/12, 1.4.g: hanno una durata anche loro), senza i buffer, alla data in cui cadono adesso (spostamenti compresi). */
  function minutiPerGiorno(p: PkPiano): Record<string, number> {
    const m: Record<string, number> = {};
    for (const g of p.giorni) for (const v of g.voci) if (!(v as { isBuffer?: boolean }).isBuffer && minV(v)) { const d = Studio.dataVoce(v, g, p.id); m[d] = (m[d] || 0) + minV(v); }
    return m;
  }
  const minutiDi = (p: PkPiano, k: string): number => { for (const g of p.giorni) for (const v of g.voci) if (v.k === k) return minV(v); return 0; };

  /** Giorni utili con il loro carico attuale (step non speciali che cadono quel giorno; nei piani AI anche i minuti e il tetto). */
  function giorniUtili(oggiK: string, p: PkPiano | null = Studio.pkPiano()): { data: string; carico: number; max: number; min: number; maxMin: number }[] {
    if (!p?.giorni.length) return [];   // 23/12 (R1): un piano ancora senza giorni faceva cadere Progressi
    const cap = vincoli(p) ? Infinity : (p as unknown as ConAI).capienza || 3, mpg = minutiPerGiorno(p);
    const fine = (p.giorni.find(g => g.voci.some(v => /^CHIUSURA/.test(v.k))) || p.giorni[p.giorni.length - 1]).data;
    const carico: Record<string, number> = {}, tipo: Record<string, string> = {};
    for (const g of p.giorni) for (const v of g.voci) {
      if ((v as any).isBuffer) continue;   // v0.55: i buffer dei piani ai_neuro non pesano e non bloccano il giorno
      const d = Studio.dataVoce(v, g, p.id);
      if (v.speciale) { if (g.data === d) tipo[d] = VIETATI.test(v.k) ? 'no' : (tipo[d] || 'riserva'); }
      else carico[d] = (carico[d] || 0) + 1;
    }
    const out: { data: string; carico: number; max: number; min: number; maxMin: number }[] = [];
    for (let d = piu(oggiK, 1); d < fine; d = piu(d, 1)) {
      if (tipo[d] === 'no') continue;
      out.push({ data: d, carico: carico[d] || 0, max: tipo[d] === 'riserva' ? Math.min(2, cap) : cap, min: mpg[d] || 0, maxMin: tettoMin(p, d) });
    }
    return out;
  }

  /** Proposta: per ogni step in ritardo, il nuovo giorno (null se non c'è posto prima della chiusura). */
  function proponi(modo: 'presto' | 'leggeri', oggiK = ymd(new Date()), p: PkPiano | null = Studio.pkPiano()): { k: string; t: string; da: string; a: string | null; buffer?: string }[] {
    const giorni = giorniUtili(oggiK, p);
    // v0.55 (BP4): nei piani ai_neuro prima si usano i buffer futuri; i ripassi FSRS (ancoraggi) non si spostano mai
    const ai = p && (p as any).origine === 'ai_neuro';
    const rit = inRitardo(oggiK, p).filter(x => !ai || !p!.giorni.some(g => g.voci.some(v => v.k === x.k && (v as any).isRipassoFSRS)));
    // U-209: i minuti già messi in un giorno (anche dai buffer) contano contro le ore massime di quel giorno
    const mpg = p ? minutiPerGiorno(p) : {};
    const buf = ai ? Pianificatore.riassorbi(p, rit.map(x => x.k), oggiK,
      (d, m) => (mpg[d] || 0) + m <= tettoMin(p!, d) && ((mpg[d] = (mpg[d] || 0) + m), true)) : [];
    for (const g of giorni) g.min = mpg[g.data] || 0;
    return rit.map(x => {
      const b = buf.find(y => y.k === x.k);
      if (b) return { ...x, a: b.a, buffer: b.buffer };
      const m = p ? minutiDi(p, x.k) : 0, liberi = giorni.filter(g => g.carico < g.max && g.min + m <= g.maxMin);
      let scelto = liberi[0];
      if (modo === 'leggeri' && liberi.length) scelto = liberi.reduce((a, b) => (ai ? b.min < a.min : b.carico < a.carico) ? b : a);
      if (scelto) { scelto.carico++; scelto.min += m; }
      return { ...x, a: scelto ? scelto.data : null };
    });
  }

  /** U-153: «Ripianifica» si propone solo se almeno uno step in ritardo trova posto (o un buffer) prima della chiusura.
   *  Basta un modo: «presto» e «leggeri» scelgono fra gli stessi giorni liberi, quindi trovano posto per gli stessi casi. */
  const fattibile = (oggiK = ymd(new Date()), p: PkPiano | null = Studio.pkPiano()): boolean => proponi('presto', oggiK, p).some(x => !!x.a);

  function applica(prop: { k: string; a: string | null; buffer?: string }[], p: PkPiano = Studio.pkPiano()!): () => boolean {
    const sp = (k: string) => Stato.prendi<Rec>(p.id === 'piano' ? 'sp-' + k : 'sp-' + p.id + '-' + k), dove = (k: string) => { const r = sp(k); return r ? r.data + ' ' + (r.ora || '') : ''; };
    const prima = prop.filter(x => x.a).map(x => { const s = sp(x.k); Studio.sposta(x.k, x.a, p.id); return { k: x.k, sp: s, mio: dove(x.k) }; });
    // v0.55: i buffer usati spariscono dal piano ai_neuro (annullabile: si rimette il piano di prima)
    const usati = prop.filter(x => x.a && x.buffer).map(x => x.buffer!), c = usati.length ? Stato.prendi<Rec & { contenuto?: PkPianoAI }>('pk-' + p.id)?.contenuto : null, pianoPrima: PkPianoAI | null = c ? JSON.parse(JSON.stringify(c)) : null, n = pianoPrima && Pianificatore.consumaBuffer(pianoPrima, usati);
    if (n) PianiAI.salvaPiano(n);
    return () => {
      // 25/12 (rilievo di D): piano cambiato o eliminato → resta tutto com'è, con un avviso solo; una voce spostata ancora, qui o altrove, resta dov'è
      if (!Studio.pkPiani().some(x => x.id === p.id)) return nonCe('piano');
      if (pianoPrima && !PianiAI.rimetti(pianoPrima, n!)) return false;
      for (const x of prima) if (dove(x.k) === x.mio) Studio.sposta(x.k, x.sp && !x.sp.deleted ? x.sp.data : null, p.id, x.sp?.ora || '');
      return true;
    };
  }

  return { inRitardo, giorniUtili, proponi, fattibile, applica, vincoli };
})();

const giornoBreve = (k: string) => { const d = daDt(k); return ['Dom', 'Lun', 'Mar', 'Mer', 'Gio', 'Ven', 'Sab'][d.getDay()] + ' ' + k.slice(8, 10) + '/' + k.slice(5, 7); };

/** Foglio con anteprima e conferma. */
function apriRipianifica(piano?: PkPiano): void {
  let pp = piano && (piano as any).giorni ? piano : Studio.pkPiano();
  let modo: 'presto' | 'leggeri' = 'leggeri';
  const corpo = h('div.modulo');
  const disegnaProp = () => {
    svuota(corpo);
    const prop = Ripianifica.proponi(modo, ymd(new Date()), pp);
    [
      h('div.segmenti', { role: 'tablist' },
        h('button' + (modo === 'leggeri' ? '.attivo' : ''), { onclick: () => { modo = 'leggeri'; disegnaProp(); } }, 'Giorni leggeri'),
        h('button' + (modo === 'presto' ? '.attivo' : ''), { onclick: () => { modo = 'presto'; disegnaProp(); } }, 'Prima possibile')),
      h('div.tenue.piccolo', null, modo === 'leggeri'
        ? (Ripianifica.vincoli(pp) ? 'Mette gli step nei giorni con meno minuti di studio, senza superare le ore massime: giornate più sostenibili.' : 'Mette gli step dove il piano è più leggero (giorni con meno step, Riserve): giornate più sostenibili.')
        : (Ripianifica.vincoli(pp) ? 'Recupera subito: il primo giorno in cui lo step sta nelle ore massime. Si torna in pari prima, ma con giornate più piene.' : 'Recupera subito: il primo giorno con meno di 3 step. Si torna in pari prima, ma con giornate più piene.')),
      h('div.gruppo', null, prop.length ? prop.map(x => h('div.widget-riga', null,
        h('span.nome', null, Studio.sigla(x.k), h('div.tenue.piccolo', null, x.t)),
        h('span', { style: { whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums' } }, giornoBreve(x.da) + ' → ', x.a ? h('b', null, giornoBreve(x.a)) : h('b', { style: { color: 'var(--rosso)' } }, 'nessun posto')))) : h('div.vuoto', null, 'Nessuno step in ritardo: sei in pari. 🎉')),
      prop.some(x => !x.a) ? h('div.tenue.piccolo', { style: { color: 'var(--rosso)' } }, 'Alcuni step non trovano posto prima della chiusura: vanno fatti in un giorno di sprint o accorpati.') : null,
      h('div.tenue.piccolo', null, 'Cambia solo il giorno: le schede fatte e i punteggi restano.'),
    ].forEach(el => { if (el) corpo.appendChild(el); });
    (corpo as any)._prop = prop;
  };
  disegnaProp();
  // U-153: senza posto per nessuno step (foglio aperto dal tocco prolungato sull'esame) non c'è niente da confermare
  const puo = Ripianifica.fattibile(ymd(new Date()), pp);
  // 24/12 (rilievo di D): nessuno trova posto, un elenco di «nessun posto» senza uscita. Nei piani intelligenti l'uscita è «Ricalcola», con la sua anteprima
  const ric = !puo && PianiAI.eAI(pp) && Ripianifica.inRitardo(ymd(new Date()), pp).length ? pp : null;
  foglio({ titolo: ric ? 'Ripianifica' : 'Ripianifica i ritardi', corpo, etichettaSalva: puo ? 'Conferma' : ric ? 'Ricalcola il piano' : 'Chiudi', salva: () => {
    // 25/12 (rilievo di D): il piano può essere cambiato su un altro dispositivo mentre l'anteprima era aperta: si rifà il conto, non si copre
    const ora = Studio.pkPiani().find(x => x.id === pp?.id); if (!ora) return nonCe('piano');
    if (ora.aggiornato !== pp!.aggiornato) { pp = ora; disegnaProp(); avviso('Un piano è cambiato intanto: ho rifatto il conto.'); return false; }
    if (ric) { PianiAI.adatta(A => A.modifica(ora as PkPianoAI)); return; }
    const prop = (corpo as any)._prop as ReturnType<typeof Ripianifica.proponi>;
    if (!prop.some(x => x.a)) return;
    const annulla = Ripianifica.applica(prop, pp!);
    avviso('Spostati ' + prop.filter(x => x.a).length + ' step · tocca per annullare', 8000, () => { if (annulla()) avviso('Spostamenti annullati.'); });
  } });
}
