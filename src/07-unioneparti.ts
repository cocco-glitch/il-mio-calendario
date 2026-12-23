// 07-unioneparti.ts — 23/12: lo stesso appunto o la stessa mappa cambiati su due dispositivi si uniscono, non «vince l'ultimo» (caccia agli errori: C4-3, M-1).
// Prima: due dispositivi con lo stesso appunto, tutti e due già salvati → il testo di uno spariva ovunque, senza copia e senza avviso; un ramo aggiunto
// di qua e uno di là → ne restava uno. Puro: niente DOM, Stato o rete. Test: unione_parti.mjs, unione_parti.py.
//
// APPUNTI. `vt` = per ogni campo l'impronta del valore e quante volte l'ha cambiato ogni dispositivo ('?' = data dell'ultima versione di un'app che
// non le conta). Una versione che ha visto l'altra vince anche con l'orologio indietro; se nessuna ha visto l'altra resta quella con la data più
// alta e il testo dell'altra diventa un appunto a parte (copia), salvo che sia già tutto lì dentro.
// MAPPE. Ogni nodo e ogni legame è un campo di UnioneCampi con la sua ora; `ordine` = i fratelli. Un ramo nuovo il cui padre è stato tolto altrove
// passa sotto il centro. Limite: due modifiche allo stesso nodo → vince l'ultima.
const UnioneParti = (() => {
  type Vett = Record<string, number>;
  type Nota = Appunto & { vt?: Record<string, { h: string; v: Vett }>; alt?: string; /** lapide messa dall'app, non dallo studente */ superata?: 1 };
  const CAMPI = ['titolo', 'testo', 'riassunto', 'mano'] as const;
  const copiaDi = <T>(x: T): T => JSON.parse(JSON.stringify(x));
  /** Le immagini del foglio passano da dati a riferimento quando arrivano su Drive: non è una modifica (il riferimento è l'impronta dei dati). */
  const imm = (c: string, v: unknown): unknown => c === 's' && typeof v === 'string' && v.startsWith('data:') ? Allegati.rifDi(v) : v;
  const firma = (a: Nota, k: string): string => { const x = (a as unknown as Record<string, unknown>)[k]; return !x || k === 'mano' && (!Array.isArray((x as Mano).t) || manoVuota(x as Mano)) ? '' : impronta(JSON.stringify(x, imm)); };
  const segni = (a: Nota, k: string): Vett => { const s = a.vt?.[k], h = firma(a, k); return s && s.h === h ? s.v : a.vt && !s && !h ? {} : { ...s?.v, '?': a.updatedAt || 0 }; };
  const insieme = (x: Vett, y: Vett): Vett => { const r = { ...x }; for (const d in y) r[d] = Math.max(r[d] || 0, y[d]); return r; };
  const copre = (x: Vett, y: Vett): boolean => Object.keys(y).every(d => (x[d] || 0) >= y[d]);

  /** Prima di salvare un appunto: conta le modifiche di questo dispositivo. `era` = la versione in memoria (può essere lo stesso oggetto), `quando` = la sua data. */
  function segna(a: Nota, era: Nota | undefined, quando: number, dispositivo: string): void {
    const altro = era && era !== a ? era : undefined, vt: NonNullable<Nota['vt']> = {};
    for (const k of CAMPI) {
      const h = firma(a, k), s = a.vt?.[k], hp = altro ? firma(altro, k) : s ? s.h : a.vt || !quando || !h ? '' : null;
      const v = altro ? insieme(s?.v || {}, segni(altro, k)) : s ? { ...s.v } : quando && !a.vt ? { '?': quando } : {};
      if (h !== hp) v[dispositivo] = (v[dispositivo] || 0) + 1;
      if (h || Object.keys(v).length) vt[k] = { h, v };
    }
    a.vt = vt;
  }
  const ordina = (a: Nota, b: Nota): [Nota, Nota] => ((a.updatedAt || 0) - (b.updatedAt || 0) || (UnioneCampi.testo(a) >= UnioneCampi.testo(b) ? 1 : -1)) > 0 ? [a, b] : [b, a];
  const divisi = (a: Nota & { acc?: string }, b: Nota & { acc?: string }): boolean => !!(a.deleted || b.deleted || a.acc && b.acc && a.acc !== b.acc || !a.vt && !b.vt);

  function appunto(a: Nota, b: Nota): Nota | null {
    // una copia tolta dall'app perché superata, ma ritoccata altrove dallo studente: resta viva (U-3)
    for (const [x, y] of [[a, b], [b, a]]) if (x.deleted && x.superata && y.vt && !y.deleted) return y.updatedAt > x.updatedAt ? y : { ...y, updatedAt: x.updatedAt + 1 };
    if (divisi(a, b)) return null;
    const [v, o] = ordina(a, b), r = { ...v, vt: {} } as Nota & Record<string, unknown>;
    for (const k of CAMPI) {
      const x = segni(v, k), y = segni(o, k), m = insieme(x, y);
      if (firma(v, k) !== firma(o, k) && copre(y, x) && !copre(x, y)) { if (o[k] === undefined) delete r[k]; else (r as Record<string, unknown>)[k] = o[k]; }
      if (Object.keys(m).length) r.vt![k] = { h: firma(r, k), v: m };
    }
    if (UnioneCampi.testo(r) === UnioneCampi.testo(v)) return v;
    r.updatedAt = Math.max(a.updatedAt || 0, b.updatedAt || 0) + 1; return r;
  }
  /** Tutto ciò che c'è in `p` si ritrova in `q`: riga per riga nel testo, tratto per tratto nel foglio. Una riga sola può essere cresciuta, ma solo dopo la
   *  fine di una parola o di un numero: «litio 0,6» non sta in «litio 0,65», «no» non sta in «non dare»; «dose 10»
   *  non sta in «dose 10–20 mg» né in «dose 10 000 UI»: il numero è un altro. */
  function dentro(p: unknown, q: unknown): boolean {
    if (!p) return true; if (!q) return false;
    if (typeof p === 'string') {
      const righe = (x: unknown) => String(x).split('\n').map(y => y.trim()).filter(Boolean), qui = righe(p), la = righe(q), sole = qui.filter(x => !la.includes(x));
      return !sole.length || sole.length === 1 && la.some(x => !qui.includes(x) && x.startsWith(sole[0]) && !/^(?:[\p{L}\p{N}]|[.,:/^-][\p{L}\p{N}])/u.test(x.slice(sole[0].length)) && !(/\p{N}$/u.test(sole[0]) && /^\s*[-–—.,:/^·⋅×*±'’+]?\s*\p{N}/u.test(x.slice(sole[0].length))));
    }
    const m = p as Mano, n = q as Mano, t = new Set(n.t || []), resto = (z: Mano) => JSON.stringify([z.im || [], z.mp || []], imm);
    return (m.t || []).every(x => t.has(x)) && (resto(m) === '[[],[]]' || resto(m) === resto(n));
  }
  const TESTI = ['testo', 'riassunto', 'mano'] as const, tutta = (o: Nota, v: Nota): boolean => TESTI.every(k => dentro(o[k], v[k]));
  /** Il testo scritto sull'altro dispositivo che l'unione non tiene: un appunto a parte, uguale su tutti i dispositivi. null = non si perde niente. */
  function copia(a: Nota, b: Nota): Nota | null {
    if (divisi(a, b)) return null;
    const [v, o] = ordina(a, b);
    return TESTI.some(k => { const x = segni(v, k), y = segni(o, k); return !copre(x, y) && !copre(y, x) && !dentro(o[k], v[k]); }) ? copiaDa(o) : null;
  }
  function copiaDa(o: Nota): Nota {
    const c = { ...o, id: 'ap-alt-' + impronta(o.id + CAMPI.map(k => firma(o, k)).join()), alt: o.id, titolo: o.titolo + ' (altra versione, ' + dataBreve(new Date(o.updatedAt)) + ')' };
    for (const k of ['vt', 'drive', 'driveNo', 'fonte', 'giorno'] as const) delete c[k];
    return c;
  }
  /** `x` è una copia mai toccata dallo studente (niente `vt`) che non serve più: è tutta nell'appunto `resta` o nella copia nuova `c`. Si guarda il testo e mai
   *  i conti: dopo uno scontro il conto di chi vince comprende anche ciò che ha perso, senza contenerlo (provato: 886 perdite su 4.000 storie). */
  const superata = (x: Nota, resta: Nota, c?: Nota | null): boolean => x.alt === resta.id && x.id !== c?.id && !x.deleted && !x.vt && (tutta(x, resta) || !!c && tutta(x, c));

  // ---------- mappe ----------
  type Piatta = ConOre & { ordine: string[] };
  function piatta(m: MappaRec): Piatta {
    const { nodi, legami, ...r } = m, o = { ...r, ordine: nodi.map(n => n.id) } as unknown as Piatta;
    for (const n of nodi) o['n:' + n.id] = n; for (const l of legami || []) o['l:' + l.da + '>' + l.a] = l;
    return o;
  }
  function gonfia(f: Piatta): MappaRec {
    const { ordine, ...r } = f, nodi = new Map<string, NodoMappa>(), legami: LegameMappa[] = [], ore = f.mt, dopo = (k: string) => { if (ore) ore[k] = (ore[k] ?? ore['']) + 1; };
    for (const k of Object.keys(r).sort()) if (k[1] === ':') { if (k[0] === 'n') nodi.set(k.slice(2), r[k] as NodoMappa); else legami.push(r[k] as LegameMappa); delete (r as Record<string, unknown>)[k]; }
    const ids = Array.from(new Set(ordine.concat(Array.from(nodi.keys())))).filter(k => nodi.has(k)), centro = ids.find(k => nodi.get(k)!.padre === null) || ids[0];
    if (ids.join() !== ordine.join()) dopo('ordine');
    for (const k of ids) {   // ogni nodo deve arrivare al centro: padre tolto altrove, due centri, o due rami spostati uno sotto l'altro
      const visti = new Set<string>(); let x: string | null = k;
      while (x && x !== centro && nodi.has(x) && !visti.has(x)) { visti.add(x); x = nodi.get(x)!.padre; }
      if (x !== centro) { nodi.set(k, { ...nodi.get(k)!, padre: centro }); }
    }
    return { ...r, nodi: ids.map(k => nodi.get(k)!), legami: legami.filter(l => nodi.has(l.da) && nodi.has(l.a)) } as unknown as MappaRec;
  }
  function mappa(a: MappaRec, b: MappaRec): MappaRec | null {
    const x = piatta(a), y = piatta(b), u = UnioneCampi.unisci(x, y);
    return !u ? null : u === x ? a : u === y ? b : gonfia(u as Piatta);
  }
  function segnaMappa(m: MappaRec, era: MappaRec): void { const f = piatta(m); UnioneCampi.segna(f, piatta(era)); (m as unknown as ConOre).mt = f.mt; }
  /** L'editor lavora su una copia: `base` = com'era all'ultimo scambio, `ora` = com'è adesso in memoria. Restano i cambi fatti qui, il resto si riprende da `ora`. */
  function riporta(m: MappaRec, base: MappaRec, ora: MappaRec): void {
    const io = piatta(m), era = piatta(base), adesso = piatta(ora);
    for (const k of UnioneCampi.campi(io, era, adesso)) if (UnioneCampi.testo(io[k]) === UnioneCampi.testo(era[k])) { if (k in adesso) io[k] = adesso[k]; else delete io[k]; }
    Object.assign(m, copiaDi(gonfia({ ...io, mt: undefined } as unknown as Piatta)));
  }
  /** Le due versioni unite; null = decide «vince l'ultimo» (una è eliminata, account diversi, nessuna delle due con le ore). */
  function unisci(a: Rec, b: Rec): Rec | null {
    try { return a.type === 'mappa' ? mappa(a as MappaRec, b as MappaRec) : appunto(a as Nota, b as Nota); } catch (e) { console.warn('[UnioneParti]', e); return null; }
  }
  return { unisci, segna, segnaMappa, riporta, copia, copiaDa, tutta, superata };
})();
