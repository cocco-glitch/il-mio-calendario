// ============================================================
// P0.67 — quantità complessiva di quiz per microstep.
// Modulo puro: nessun DOM, stato, calendario, Drive o provider.
// ============================================================

type ModalitaQuantitaQuiz = 'auto' | 'manuale';
/** Poche, Normale, Tante, In base al tempo. */
type IntensitaQuiz = 1 | 2 | 3 | 4;
interface MicrostepDaCoprire {
  id: string; pagine?: number; concetti?: number; applicazioni?: number; densita?: number;
  livelliRichiesti?: number; minutiDisponibili?: number; /** N120: i minuti che il piano gli dava senza il ritmo misurato dal timer, i più bassi */ minutiPrima?: number; priorita?: boolean;
  /** A1 (facoltativi): ciò che il lavoro della coda deve coprire — titolo dell'unità, intervallo di pagine e file d'origine. */
  argomento?: string; pagine0?: [number, number]; fileId?: string; nomeFile?: string;
}
interface RichiestaPianoQuiz {
  modalita: ModalitaQuantitaQuiz; totaleManuale?: number;
  intensita: IntensitaQuiz; microstep: MicrostepDaCoprire[];
  /** N120: cosa c'è già per ogni argomento (CodaQuiz.coperti). */
  gia?: Map<string, { pronte: number; chieste?: number }>;
}
interface QuotaMicrostepQuiz { id: string; quantita: number; motivi: string[]; argomento?: string; pagine0?: [number, number]; fileId?: string; nomeFile?: string; livello?: number; }
/** A1: unità di un piano AI pronte per la coda, in ordine di calendario. */
interface UnitaPianoCoda { micro: MicrostepDaCoprire; titolo: string; primaData: string; }
interface PianoQuantitaQuiz { totale: number; perMicrostep: QuotaMicrostepQuiz[]; avvisi: string[]; }
interface SegnaliAdapterQuiz {
  pagine?: Record<string, number>; applicazioni?: Record<string, number>; livelliRichiesti?: Record<string, number>;
  minutiDisponibili?: Record<string, number>;
}

const PianificazioneQuiz = (() => {
  const numero = (v: unknown, max: number) => Math.max(0, Math.min(max, Math.floor(Number(v)) || 0));
  const ordineId = (id: string) => { let h = 2166136261; for (const c of id) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; };
  const segnale = (m: Record<string, number> | undefined, id: string) => m && Object.prototype.hasOwnProperty.call(m, id) ? m[id] : undefined;
  function daUnita(u: UnitaAI | undefined, id: string, s: SegnaliAdapterQuiz): MicrostepDaCoprire {
    const intervallo = u && (pagineStudio(u) || u.pagine), pagineUnita = intervallo && Number.isFinite(intervallo[0]) && Number.isFinite(intervallo[1]) && intervallo[1] >= intervallo[0]   // 157 all. 4: pagine richieste
      ? Math.floor(intervallo[1] - intervallo[0] + 1) : undefined;
    return {
      id,
      pagine: segnale(s.pagine, id) ?? pagineUnita,
      concetti: u && Array.isArray(u.concettiChiave) ? u.concettiChiave.length : undefined,
      applicazioni: segnale(s.applicazioni, id) ?? (u && u.applicazioni ? u.applicazioni : undefined),
      densita: u ? u.densita : undefined,
      livelliRichiesti: segnale(s.livelliRichiesti, id),
      minutiDisponibili: segnale(s.minutiDisponibili, id),
      priorita: u ? !!u.priorita : undefined,
      argomento: u ? [u.titolo].concat((u.concettiChiave || []).slice(0, 4)).filter(Boolean).join(' · ') : undefined,
      pagine0: intervallo && pagineUnita ? [Math.floor(intervallo[0]), Math.floor(intervallo[1])] : undefined,
      fileId: u && u.fileId || undefined, nomeFile: u && u.nomeFile || undefined,
    };
  }
  /** A1: piano AI → unità con i segnali del calendario. Minuti = somma delle sessioni di studio dell'unità (ripassi, buffer e
   *  offloading esclusi): è il tempo reale che il piano le dà. Livelli = il livello cognitivo più alto che il piano le chiede.
   *  Ordine = prima data in calendario, poi ordine del libro; unità senza sessioni in fondo. */
  function daPianoAI(p: PkPianoAI, dataDi: (v: VocePianoAI, g: GiornoPianoAI) => string = (_v, g) => g.data): UnitaPianoCoda[] {
    const minuti: Record<string, number> = {}, livelli: Record<string, number> = {}, prima = new Map<string, string>();
    for (const g of (p && p.giorni) || []) for (const v of g.voci || []) {
      const uid = v.uid; if (!uid || v.isRipassoFSRS || v.isBuffer || v.isOffloading || v.isDeload) continue;
      minuti[uid] = (minuti[uid] || 0) + (Number(v.min) || 0);
      livelli[uid] = Math.max(livelli[uid] || 0, Number((v as VocePianoAI).livelloFino || v.livelloCognitivo) || 0);   // 157 fase 4: sessione L1–L4 delle unità brevi
      const d = dataDi(v, g); if (d && (!prima.has(uid) || d < prima.get(uid)!)) prima.set(uid, d);
    }
    for (const k of Object.keys(minuti)) if (!minuti[k]) delete minuti[k];
    const segnali: SegnaliAdapterQuiz = { minutiDisponibili: minuti, livelliRichiesti: livelli };
    // 17/12: un'unità nata dall'indice (fileId 'indice', pagine stampate) entra con il PDF del libro del piano e le pagine del PDF
    const vera = (u: UnitaAI): UnitaAI => { const x = u.fileId === 'indice' && typeof fonteUnita === 'function' ? fonteUnita(p as unknown as PkPiano, u) : undefined;
      return x ? { ...u, fileId: x.f.id!, nomeFile: x.f.nome, pagine: [x.da, x.a] } : u; };
    return ((p && p.unita) || []).map((u, i) => ({ u: vera(u), i })).map(({ u, i }) => ({ i, x: { micro: { ...daUnita(u, String(u.uid), segnali), minutiPrima: Math.min(u.minutiBase || 1e5, (minuti[u.uid] || 1e5) / (p.ritmo || 1)) }, titolo: u.titolo, primaData: prima.get(u.uid) || '' } }))
      .sort((a, b) => (a.x.primaData || '9999') < (b.x.primaData || '9999') ? -1 : (a.x.primaData || '9999') > (b.x.primaData || '9999') ? 1 : a.i - b.i).map(r => r.x);
  }
  /** Unità del pianificatore → segnali di copertura. `minutiBase` non è tempo disponibile e non viene copiato. */
  function daUnitaAI(unita: UnitaAI[], segnali: SegnaliAdapterQuiz = {}): MicrostepDaCoprire[] {
    return (unita || []).map(u => daUnita(u, String(u.uid), segnali));
  }
  /** Piano importato → microstep unici; le schede storiche individuano la copertura, ma non ne decidono la quantità. */
  function daPianoV1(piano: PianoV1, unita: UnitaAI[] = [], segnali: SegnaliAdapterQuiz = {}): MicrostepDaCoprire[] {
    const note = new Map((unita || []).map(u => [String(u.uid), u])), ids: string[] = [], visti = new Set<string>();
    for (const b of (piano && piano.blocchi) || []) for (const c of b.copre || []) for (const valore of c.micro || []) {
      const id = String(valore || '').trim();
      if (id && !visti.has(id)) { visti.add(id); ids.push(id); }
    }
    return ids.map(id => daUnita(note.get(id), id, segnali));
  }
  /** N78 (31/12, scelta dell'utente): nessun tetto sul totale del piano: in automatico ogni argomento riceve ciò che gli serve. Resta un limite
   *  di sicurezza per il singolo argomento, lo stesso che la coda accetta per un lavoro. */
  const MAX_ARGOMENTO = 200;
  /** N120 (01/01, scelta dell'utente): il numero viene da contenuto, livelli e intensità; i minuti del piano lo tagliano solo con «In base al tempo» (4: «Normale»,
   *  al massimo una domanda ogni 2 minuti; prima valeva sempre). Un argomento già pronto col taglio resta pronto, anche se «Ricalcola» gli dà più minuti
   *  o lo toglie dal calendario (`minutiPrima`: durata scritta nell'argomento e ritmo del piano, già salvati): il numero pieno gli serve solo se qualcuno l'ha già chiesto (`chieste`, mai meno di quelle) o sceglie «Tante». */
  function automatica(x: MicrostepDaCoprire, intensita: IntensitaQuiz, gia?: { pronte: number; chieste?: number }): QuotaMicrostepQuiz {
    // A1: il contenuto (pagine, concetti, applicazioni) è la parte principale e la densità lo scala (3/5 = neutra):
    // un'introduzione di 2 pagine non riceve quanto un capitolo denso di 13.
    let contenuto = 0; const motivi = ['Base minima di copertura.'];
    const pagine = numero(x.pagine, 1000); if (pagine) { contenuto += Math.ceil(pagine / 2); motivi.push(pagine + ' pagine.'); }
    const concetti = numero(x.concetti, 200); if (concetti) { contenuto += Math.ceil(concetti / 2); motivi.push(concetti + ' concetti.'); }
    const applicazioni = numero(x.applicazioni, 50); if (applicazioni) { contenuto += applicazioni * 2; motivi.push(applicazioni + ' applicazioni.'); }
    const densita = numero(x.densita, 5);
    if (densita) { if (densita !== 3) motivi.push('Densità ' + densita + '/5.'); contenuto = contenuto ? Math.ceil(contenuto * densita / 3) : Math.max(0, densita - 1) * 2; }
    let quantita = 4 + contenuto;
    const livelli = numero(x.livelliRichiesti, 4); if (livelli > 1) { quantita += (livelli - 1) * 2; motivi.push(livelli + ' livelli cognitivi.'); }
    if (x.priorita) { quantita = Math.ceil(quantita * 1.2); motivi.push('Priorità nel piano.'); }
    quantita = Math.max(1, Math.round(quantita * ([0.8, 1, 1.2][intensita - 1] || 1)));
    const taglio = (m?: number) => { const n = numero(m, 100000); return n ? Math.max(1, Math.floor(n / 2)) : 1e9; }, ora = taglio(x.minutiDisponibili);
    if (intensita === 4 && ora < quantita) { quantita = ora; motivi.push('Copertura ridotta dal tempo disponibile: ' + numero(x.minutiDisponibili, 100000) + ' minuti.'); }
    if (quantita > MAX_ARGOMENTO) { quantita = MAX_ARGOMENTO; motivi.push('Limite di ' + MAX_ARGOMENTO + ' domande per argomento.'); }
    const bastano = gia && intensita !== 3 ? Math.max(Math.min(ora, taglio(x.minutiPrima)), gia.chieste || 0) : quantita;
    if (bastano < quantita && gia!.pronte >= bastano) { quantita = bastano; motivi.push('Già pronto col numero di prima.'); }
    return { id: String(x.id), quantita, motivi, ...bersaglio(x) };
  }
  /** Campi di copertura copiati nella quota: decidono le pagine del lavoro, non la quantità. */
  function bersaglio(x: MicrostepDaCoprire): Partial<QuotaMicrostepQuiz> {
    const o: Partial<QuotaMicrostepQuiz> = {};
    if (x.argomento) o.argomento = String(x.argomento);
    if (x.pagine0 && x.pagine0[0] >= 1 && x.pagine0[1] >= x.pagine0[0]) o.pagine0 = [x.pagine0[0], x.pagine0[1]];
    if (x.fileId) o.fileId = String(x.fileId); if (x.nomeFile) o.nomeFile = String(x.nomeFile);
    // allineamento U-082 (13/12): unità che il piano porta a L3–L4 → il generatore chiede anche domande di applicazione (07-codaquizrunner.ts, indicazioni)
    const lv = numero(x.livelliRichiesti, 4); if (lv >= 3) o.livello = lv;
    return o;
  }
  function calcola(r: RichiestaPianoQuiz): PianoQuantitaQuiz {
    const micro = (r.microstep || []).map(x => ({ ...x })), n = micro.length;
    if (!n) return { totale: 0, perMicrostep: [], avvisi: ['Nessun microstep da coprire.'] };
    if (r.modalita === 'auto') {
      const perMicrostep = micro.map(x => automatica(x, r.intensita, r.gia?.get(String(x.id))));
      return { totale: perMicrostep.reduce((a, x) => a + x.quantita, 0), perMicrostep, avvisi: [] };
    }
    const massimo = n * MAX_ARGOMENTO;   // lo stesso limite per argomento, anche col totale scritto a mano
    const richiesto = Math.floor(Number(r.totaleManuale)) || n;
    const totale = Math.max(n, Math.min(massimo, richiesto)), base = Math.floor(totale / n), resto = totale % n;
    const extra = new Set(micro.slice().sort((a, b) => ordineId(String(a.id)) - ordineId(String(b.id)) || String(a.id).localeCompare(String(b.id))).slice(0, resto).map(x => String(x.id)));
    const avvisi = richiesto > massimo ? ['Totale ridotto a ' + massimo + ': al massimo ' + MAX_ARGOMENTO + ' domande per argomento.']
      : richiesto < n ? ['Totale aumentato a ' + n + ': serve almeno una domanda per microstep.'] : [];
    return {
      totale,
      perMicrostep: micro.map(x => ({ id: String(x.id), quantita: base + (extra.has(String(x.id)) ? 1 : 0), motivi: ['Distribuzione del totale scelto.'], ...bersaglio(x) })),
      avvisi,
    };
  }
  return { calcola, daUnitaAI, daPianoV1, daPianoAI };
})();
