// ============================================================
// 07-codaquiz.ts - P0-A: coda locale persistente per la generazione quiz.
// Solo fondazione: nessuna rete e nessuna chiamata AI.
// I lavori vivono in un IndexedDB separato, non entrano in Stato/Drive e sono isolati per account.
// ============================================================

type StatoLavoroQuiz = 'in_coda' | 'in_esecuzione' | 'in_pausa' | 'completato' | 'annullato';
type StatoQualitaDomandaQuiz = 'da_correggere' | 'da_rivedere';
type TipoSorgenteLavoroQuiz = 'testo' | 'pdf' | 'libro_pdf' | 'qcreato';
interface SorgenteLavoroQuiz { tipo: TipoSorgenteLavoroQuiz; id: string; versione: string; }
interface PaginaSorgenteQuiz { n: number; testo: string; fileId?: string; fileNome?: string; paginaFile?: number; }
interface FonteLibroQuiz {
  id: string;
  nome: string;
  versione: string;
  pagine: number;
  pagineVuote: number;
  primaPagina: number;
  ultimaPagina: number;
}
interface InputLavoroQuiz { pagine: PaginaSorgenteQuiz[]; pagineVuote: number; fonti?: FonteLibroQuiz[]; }
interface CheckpointLavoroQuiz { id: string; da: number; richieste: number; ottenute: number; provider: string; modello: string; salvatoIl: number; misure?: MisuraQuiz[]; cantiere?: string[]; /** N84: scartate perché l'utente le aveva tolte */ tolte?: number; }
interface TentativoRevisioneQuiz { tentativo: number; motivi: string[]; campi: string[]; esito: string; }
interface RevisioneDomandaQuiz { id: string; domanda: DomAI; stato: StatoQualitaDomandaQuiz; tentativi: number; motivi: string[]; pagine: number[]; cronologia?: TentativoRevisioneQuiz[]; }
interface RapportoQualitaCodaQuiz { pronte: number; daCorreggere: number; daRivedere: number; problemiPacchetto: string[]; aggiornatoIl: number; }
/** N78: ciò che un argomento del piano ha già. */
interface CopertoQuiz { l?: LavoroQuiz; pronte: number; quiz?: string; /** N120: il numero più alto già chiesto, qui o su un altro dispositivo */ chieste?: number; }
interface LavoroQuiz {
  /** N78: domande già messe nel quiz: «Completa» aggiunge solo le altre, così una tolta o corretta a mano non torna com'era. */
  innestate?: string[];
  /** N84: l'id senza il dispositivo, com'era prima: la stessa richiesta su questo dispositivo riprende il suo lavoro. */
  richiesta?: string;
  account: string;
  id: string;
  stato: StatoLavoroQuiz;
  tentativi: number; guasti?: [number, number];
  sorgente: SorgenteLavoroQuiz;
  specifica: Record<string, unknown>;
  creatoIl: number;
  aggiornatoIl: number;
  prossimoTentativoIl: number | null;
  ultimoErrore: string | null;
  richiestaInCorso?: boolean;
  input?: InputLavoroQuiz;
  risultati?: DomAI[];
  revisioni?: RevisioneDomandaQuiz[];
  revisioniStoriche?: RevisioneDomandaQuiz[];
  rigenerazioni?: number;
  rapportoQualita?: RapportoQualitaCodaQuiz;
  innestoId?: string;
  checkpoint?: CheckpointLavoroQuiz[];
  /** B4: indice del primo checkpoint dopo l'ultimo «Rigenera tutte» (il controllo dei lotti a vuoto riparte da lì) */
  giroDa?: number;
  /** 09/12 (scelta dell'utente): l'unità toccata con «Rigenera»/«Riprendi» passa in testa alla coda (la più recente prima) */
  prioritaIl?: number | null;
  /** 09/12 (scelta dell'utente): giri di rigenerazione automatica già fatti (massimo AUTO_GIRI) */
  autoGiri?: number;
  /** N124: fermato da «Ferma» (vale solo in pausa): «Riprendi» fa ripartire questi, non chi era già in pausa */
  fermato?: number;
  /** N120: quante domande ha chiesto l'argomento; manca nei lavori nati prima del 01/01/2027 */
  chieste?: number;
}
interface LeaseCodaQuiz { account: string; proprietario: string; scadeIl: number; aggiornatoIl: number; vivo?: boolean; }

const CodaQuiz = (() => {
  const NOME_DB = 'imc-coda-quiz';
  const STORE_LAVORI = 'lavori', STORE_LEASE = 'lease';
  const TERMINALI = new Set<StatoLavoroQuiz>(['completato', 'annullato']);
  const PASSI: Record<StatoLavoroQuiz, StatoLavoroQuiz[]> = {
    in_coda: ['in_esecuzione', 'in_pausa', 'annullato'],
    in_esecuzione: ['in_coda', 'in_pausa', 'completato', 'annullato'],
    in_pausa: ['in_coda', 'annullato'],
    completato: [],
    annullato: [],
  };
  let tab = '';

  function canonico(v: unknown): string {
    if (v === null || typeof v !== 'object') return JSON.stringify(v);
    if (Array.isArray(v)) return '[' + v.map(canonico).join(',') + ']';
    const o = v as Record<string, unknown>;
    return '{' + Object.keys(o).sort().map(k => JSON.stringify(k) + ':' + canonico(o[k])).join(',') + '}';
  }
  /** Hash deterministico locale: non espone l'account o il testo nell'ID. */
  function hash(s: string): string {
    let a = 0x811c9dc5, b = 0x9e3779b9 ^ s.length;
    for (let i = 0; i < s.length; i++) {
      const c = s.charCodeAt(i); a = Math.imul(a ^ c, 0x01000193); b = Math.imul(b ^ c, 0x5bd1e995); b ^= b >>> 13;
    }
    return (a >>> 0).toString(36) + (b >>> 0).toString(36);
  }
  function accountPulito(account: string): string {
    const a = String(account || '').trim().toLowerCase();
    if (!a) throw new Error('account della coda mancante');
    return a;
  }
  function sorgentePulita(s: SorgenteLavoroQuiz): SorgenteLavoroQuiz {
    if (!s || !['testo', 'pdf', 'libro_pdf', 'qcreato'].includes(s.tipo) || !String(s.id || '').trim() || !String(s.versione || '').trim()) throw new Error('sorgente della coda non valida');
    return { tipo: s.tipo, id: String(s.id).trim(), versione: String(s.versione).trim() };
  }
  /** N84 (31/12): `disp` = il dispositivo che crea il lavoro. Senza, due dispositivi che chiedevano la stessa cosa avevano lo stesso lavoro e si coprivano. */
  function idDeterministico(account: string, sorgente: SorgenteLavoroQuiz, specifica: Record<string, unknown>, disp = ''): string {
    return 'cq-' + hash(canonico([accountPulito(account), sorgentePulita(sorgente), specifica || {}, ...(disp ? [disp] : [])]));
  }
  function copiaInput(input?: InputLavoroQuiz): InputLavoroQuiz | undefined {
    if (!input) return undefined;
    return {
      pagine: (input.pagine || []).map(p => ({ n: Math.max(1, Math.floor(Number(p.n)) || 1), testo: String(p.testo || ''),
        fileId: p.fileId ? String(p.fileId) : undefined, fileNome: p.fileNome ? String(p.fileNome) : undefined,
        paginaFile: p.paginaFile ? Math.max(1, Math.floor(Number(p.paginaFile)) || 1) : undefined })),
      pagineVuote: Math.max(0, Math.floor(Number(input.pagineVuote)) || 0),
      fonti: input.fonti?.map(f => ({ id: String(f.id), nome: String(f.nome), versione: String(f.versione),
        pagine: Math.max(0, Math.floor(Number(f.pagine)) || 0), pagineVuote: Math.max(0, Math.floor(Number(f.pagineVuote)) || 0),
        primaPagina: Math.max(0, Math.floor(Number(f.primaPagina)) || 0), ultimaPagina: Math.max(0, Math.floor(Number(f.ultimaPagina)) || 0) })),
    };
  }
  function nuovo(account: string, sorgente: SorgenteLavoroQuiz, specifica: Record<string, unknown>, ora = Date.now(), input?: InputLavoroQuiz): LavoroQuiz {
    const acc = accountPulito(account), src = sorgentePulita(sorgente), spec = specifica || {};
    const disp = src.tipo !== 'qcreato' && typeof Privacy !== 'undefined' ? Privacy.idDispositivo() : '';   // «Crea quiz» ha già l'id del suo quiz
    return { account: acc, id: idDeterministico(acc, src, spec, disp), ...(disp ? { richiesta: idDeterministico(acc, src, spec) } : {}), stato: 'in_coda', tentativi: 0, sorgente: src, specifica: spec,
      creatoIl: ora, aggiornatoIl: ora, prossimoTentativoIl: null, ultimoErrore: null, input: copiaInput(input), risultati: [], revisioni: [], checkpoint: [], chieste: Number(spec.serve || spec.quantita) || undefined };
  }
  /** Piano complessivo → un lavoro indipendente per microstep. La capacità del provider resta nella specifica, non cambia le quantità. */
  function lavoriDaPiano(account: string, sorgente: SorgenteLavoroQuiz, base: Record<string, unknown>, piano: PianoQuantitaQuiz,
    ora = Date.now(), input?: InputLavoroQuiz): LavoroQuiz[] {
    const quote = piano && Array.isArray(piano.perMicrostep) ? piano.perMicrostep : [], visti = new Set<string>();
    const totale = quote.reduce((n, q) => n + Math.floor(Number(q.quantita) || 0), 0);
    if (!quote.length || totale !== Math.floor(Number(piano.totale) || 0) || totale < 1) throw new Error('piano quantità della coda non valido');
    return quote.map((q, i) => {
      const id = String(q.id || '').trim(), quantita = Math.floor(Number(q.quantita) || 0);
      if (!id || visti.has(id) || quantita < 1 || quantita > 200) throw new Error('quota microstep della coda non valida');
      visti.add(id);
      // A1: un'unità del piano porta con sé argomento, intervallo di pagine e file: ogni lavoro studia le sue pagine, non tutto il libro
      const mirato: Record<string, unknown> = {};
      if (q.argomento) mirato.argomento = String(q.argomento).slice(0, 300);
      if (q.pagine0 && q.pagine0[0] >= 1 && q.pagine0[1] >= q.pagine0[0]) { mirato.pagineDa = Math.floor(q.pagine0[0]); mirato.pagineA = Math.floor(q.pagine0[1]); }
      if (q.fileId) mirato.fileId = String(q.fileId); if (q.nomeFile) mirato.fileNome = String(q.nomeFile);
      if (Number(q.livello) >= 3) mirato.livello = Math.min(4, Math.floor(Number(q.livello)));   // allineamento U-082
      return nuovo(account, sorgente, { ...(base || {}), ...mirato, microstep: id, quantita }, q.creatoIl || ora + i, input);   // U-033: +i = ordine del piano (prima: stesso istante, ordine casuale per id)
    });
  }
  function cambia(l: LavoroQuiz, stato: StatoLavoroQuiz, ora = Date.now()): LavoroQuiz {
    if (l.stato === stato) return { ...l };
    if (!PASSI[l.stato].includes(stato)) throw new Error('transizione non valida: ' + l.stato + ' -> ' + stato);
    return { ...l, stato, aggiornatoIl: ora, richiestaInCorso: undefined, fermato: undefined };
  }
  function proprietarioTab(): string {
    if (tab) return tab;
    const c = typeof globalThis !== 'undefined' ? globalThis.crypto : undefined;
    tab = 'tab-' + (c && typeof c.randomUUID === 'function' ? c.randomUUID() : Date.now().toString(36) + '-' + Math.random().toString(36).slice(2));
    // 05/12 (simulazione: app chiusa a metà): la scheda tiene un Web Lock finché è aperta; chi la trova senza lock sa che è chiusa
    try { if (locks()) { void locks()!.request(LOCK + tab, () => new Promise<void>(() => undefined)); conLock = true; } } catch (_) { conLock = false; }
    return tab;
  }
  const LOCK = 'imc-coda-scheda-';
  let conLock = false;
  const locks = (): LockManager | null => typeof navigator !== 'undefined' && navigator.locks && typeof navigator.locks.request === 'function' ? navigator.locks : null;
  /** Lease di una scheda chiusa (aveva il lock e ora non lo tiene più): si libera subito invece di attendere la scadenza (fino a 120 s).
   *  Lease senza «vivo» (versioni precedenti, browser senza Web Locks): vale solo la scadenza, come prima. */
  async function liberaSeChiusa(acc: string, ora: number): Promise<void> {
    const lm = locks(); if (!lm) return;
    const d = await db(), l = await new Promise<LeaseCodaQuiz | undefined>((ok, ko) => { const rq = d.transaction(STORE_LEASE, 'readonly').objectStore(STORE_LEASE).get(acc); rq.onsuccess = () => ok(rq.result); rq.onerror = () => ko(rq.error); });
    if (!l || !l.vivo || l.scadeIl <= ora || l.proprietario === proprietarioTab()) return;
    const tenuti = await lm.query().then(q => (q.held || []).map(x => x.name), () => null);
    if (!tenuti || tenuti.includes(LOCK + l.proprietario)) return;
    await new Promise<void>((ok, ko) => { const tx = d.transaction(STORE_LEASE, 'readwrite'), st = tx.objectStore(STORE_LEASE), rq = st.get(acc);
      rq.onsuccess = () => { const x = rq.result as LeaseCodaQuiz | undefined; if (x && x.proprietario === l.proprietario) st.delete(acc); };
      tx.oncomplete = () => ok(); tx.onerror = () => ko(tx.error); tx.onabort = () => ko(tx.error); });
  }
  function accountAttuale(): string {
    const drive = typeof Drive !== 'undefined' && Drive.stato && Drive.stato.email ? String(Drive.stato.email) : '';
    const locale = typeof Privacy !== 'undefined' ? Privacy.accLocale() : '';
    if (drive || locale) return accountPulito(drive || locale);
    return 'ospite:' + (typeof Privacy !== 'undefined' ? Privacy.idDispositivo() : 'locale');
  }

  let dbc: (() => Promise<IDBDatabase>) | null = null;   // creata al primo uso: il modulo si carica anche senza app.js (test in Node)
  const db = () => (dbc ||= idbCache<IDBDatabase>(() => new Promise<IDBDatabase>((ok, ko) => {
      try {
        const rq = indexedDB.open(NOME_DB, 1);
        rq.onupgradeneeded = () => {
          if (!rq.result.objectStoreNames.contains(STORE_LAVORI)) rq.result.createObjectStore(STORE_LAVORI, { keyPath: ['account', 'id'] });
          if (!rq.result.objectStoreNames.contains(STORE_LEASE)) rq.result.createObjectStore(STORE_LEASE, { keyPath: 'account' });
        };
        rq.onsuccess = () => { rq.result.onversionchange = () => rq.result.close(); ok(rq.result); };   // chiusa: idbCache la riapre
        rq.onerror = () => ko(rq.error || new Error('IndexedDB della coda non disponibile'));
        rq.onblocked = () => ko(new Error('IndexedDB della coda bloccato'));
      } catch (e) { ko(e); }
    }), STORE_LEASE))();
  const chiave = (account: string, id: string): [string, string] => [accountPulito(account), id];
  /** Un lavoro letto dal disco, nella forma che chi lo legge si aspetta (misurata: test/coda_rovinata.py). Un pezzo che non si legge non conta; senza `specifica` non si sa di chi sono le
   *  domande e il lavoro non si vede, ma resta sul disco. Prima ne bastava uno rovinato e spariva tutta la coda. */
  const FORMA: Forma = { 'specifica!': {}, 'sorgente+': {}, stato: /^(in_(coda|esecuzione|pausa)|completato|annullato)$/, ultimoErrore: /\D/, risultati: [{}], revisioni: [{ 'domanda!': {} }], revisioniStoriche: [{ 'domanda!': {} }], checkpoint: [{}] };
  /** NO_ se non si può usare. Uno stato che non si legge vale «in pausa»: non riparte da solo e «Riprendi» lo rimette in moto. Quante domande: se non si legge, quelle chieste all'inizio; se non si legge nemmeno di che cosa, il lavoro non si usa. */
  const letto = (l: unknown): LavoroQuiz => { const r = inForma(l, FORMA, true) as LavoroQuiz, s = r.specifica; if (s) { r.stato ||= 'in_pausa'; if (typeof s.quantita !== 'number') { if (!s.materia && !s.microstep) return NO_ as never; s.quantita = r.chieste; } } return r; };
  function tuttiDaStore(st: IDBObjectStore, acc: string, ok: (x: LavoroQuiz[]) => void, ko: (e: unknown) => void): void {
    const rq = st.getAll(); rq.onsuccess = () => ok((rq.result as unknown[]).map(letto).filter(x => x.account === acc)); rq.onerror = () => ko(rq.error);
  }

  /** I lavori con una chiamata all'AI non ancora tornata, in questa finestra (li segna `segnaRichiesta`, li toglie il runner). */
  const inVolo = new Set<string>();
  /** Inserimento idempotente: stessa sorgente/versione/specifica nello stesso account = stesso lavoro. */
  /** `cerca` = no quando chi chiama ha già guardato i lavori dell'argomento (aggiungiPiano). */
  async function aggiungi(account: string, sorgente: SorgenteLavoroQuiz, specifica: Record<string, unknown>, ora = Date.now(), input?: InputLavoroQuiz, cerca = true): Promise<LavoroQuiz> {
    const d = await db(), l = nuovo(account, sorgente, specifica, ora, input);
    // N84: la stessa richiesta già qui, nata prima dell'id col dispositivo o quando il browser non ne conservava uno
    if (cerca && l.richiesta) { const x = (await lista(account)).find(x => x.id !== l.id && (x.id === l.richiesta || x.richiesta === l.richiesta)); if (x) l.id = x.id; }
    return new Promise((ok, ko) => {
      const tx = d.transaction(STORE_LAVORI, 'readwrite'), st = tx.objectStore(STORE_LAVORI), rq = st.get(chiave(l.account, l.id));
      let out = l;
      rq.onsuccess = () => {
        if (rq.result) {
          // l'id nasce dalla richiesta: se del lavoro vecchio non si legge più `specifica`, è questa, e le sue domande già pagate tornano
          if ((letto(rq.result) as unknown) === NO_) rq.result.specifica = l.specifica; st.put(out = letto(rq.result));
          // N78.f (31/12): annullato e chiesto di nuovo dal piano: riparte con le domande che ha, già pagate. Prima tornava annullato, e l'argomento non si generava più.
          // Se la sua ultima chiamata non è ancora tornata aspetta quella: niente seconda chiamata per le stesse domande
          if (out.stato === 'annullato' && specifica.pianoId) st.put(out = { ...out, chieste: l.chieste, stato: inVolo.has(l.id) ? 'in_esecuzione' : 'in_coda', creatoIl: ora, aggiornatoIl: ora, giroDa: (out.checkpoint || []).length, autoGiri: 0, tentativi: 0, guasti: undefined, prossimoTentativoIl: null, ultimoErrore: null });
          if (input && !out.input) { out = { ...out, input: copiaInput(input) }; st.put(out); }
        } else st.put(l);
      };
      tx.oncomplete = () => ok(out); tx.onerror = () => ko(tx.error); tx.onabort = () => ko(tx.error || new Error('salvataggio della coda annullato'));
    });
  }
  /** Persistenza idempotente del piano: ogni microstep conserva il proprio checkpoint e può riprendere da solo. */
  async function aggiungiPiano(account: string, sorgente: SorgenteLavoroQuiz, base: Record<string, unknown>, piano: PianoQuantitaQuiz,
    ora = Date.now(), input?: InputLavoroQuiz): Promise<LavoroQuiz[]> {
    const lavori = lavoriDaPiano(account, sorgente, base, piano, ora, input), out: LavoroQuiz[] = [], C = await coperti(account, String((base || {}).pianoId || '')), tutti = await lista(account);
    for (const l of lavori) {
      const c = C.get(String(l.specifica.microstep)), serve = Number(l.specifica.quantita), manca = serve - (c ? c.pronte : 0);
      if (c && c.l) out.push(await amplia(account, c.l.id, c.pronte, serve, l.creatoIl));
      // N78: le domande sono arrivate da un altro dispositivo (la coda è locale, i quiz no): si fanno solo le mancanti, nello stesso quiz
      // N123: annullato e chiesto di nuovo uguale: riparte lui (le sue domande ora stanno nel quiz), non un secondo lavoro accanto
      else if (c && c.pronte && !tutti.some(x => x.id === l.id && x.stato === 'annullato' && valideDi(x.risultati || [], x.revisioni || []) === c.pronte)) { if (manca > 0) out.push(await aggiungi(l.account, l.sorgente, { ...l.specifica, quantita: manca, quizId: c.quiz, serve }, l.creatoIl, input, false)); }
      else out.push(await aggiungi(l.account, l.sorgente, l.specifica, l.creatoIl, input, !(base || {}).pianoId));
    }
    return out;
  }
  /** N78: cosa c'è già per ogni argomento di un piano: il suo lavoro su questo dispositivo, il quiz salvato e quante domande sono pronte
   *  (tutte insieme, ognuna una volta: una domanda tolta dal quiz non risulta mancante, una arrivata da un altro dispositivo conta). */
  async function coperti(account: string, pianoId: string): Promise<Map<string, CopertoQuiz>> {
    const m = new Map<string, CopertoQuiz>(), dom = new Map<string, Set<string>>(); if (!pianoId) return m;
    const di = (id: string) => { let s = dom.get(id); if (!s) { dom.set(id, s = new Set()); m.set(id, { pronte: 0 }); } return s; };
    await CodaQuizQualita.ferme((await lista(account)).filter(l => l.specifica.pianoId === pianoId));
    // N84: le domande diverse di tutti i quiz dell'argomento (ce ne può essere uno per dispositivo), non quelle del quiz più lungo
    if (typeof ArchivioQuiz !== 'undefined') for (const r of ArchivioQuiz.quizTutti()) {
      const id = r.pianoId === pianoId && r.codaId && !r.deleted ? ArchivioQuiz.uidDi(r) : undefined; if (!id || !r.domande.length) continue;
      const s = di(id), c = m.get(id)!; r.domande.forEach(d => s.add(d.id)); c.chieste = Math.max(c.chieste || 0, r.chieste || 0); if (!c.quiz || r.id < c.quiz) c.quiz = r.id;
    }
    for (const l of await lista(account)) {
      const id = String(l.specifica.microstep || ''); if (!id || l.specifica.pianoId !== pianoId || l.sorgente.tipo === 'qcreato' || l.specifica.studioVerifica || l.stato === 'annullato') continue;
      const s = di(id), c = m.get(id)!, ris = l.risultati || [], v = valideDi(ris, l.revisioni || []); c.chieste = Math.max(c.chieste || 0, l.chieste || 0);
      ris.forEach(q => s.add('q-drv-' + String(q.id))); (l.revisioni || []).forEach(x => { if (x.domanda.daVerificare) s.add('q-drv-' + String(x.id)); });
      if (!c.l || v > valideDi(c.l.risultati || [], c.l.revisioni || [])) c.l = l;
    }
    dom.forEach((s, id) => { m.get(id)!.pronte = s.size; });
    return m;
  }
  /** N78 «Completa»: la quantità che il lavoro deve avere perché l'argomento arrivi a `serve`. Mai meno di quella che ha. */
  const quantitaPer = (l: LavoroQuiz, pronte: number, serve: number): number => Math.max(Number(l.specifica.quantita) || 0,
    serve > pronte ? Math.min(200, valideDi(l.risultati || [], l.revisioni || []) + serve - pronte) : 0);
  /** N78: stesso lavoro, stesso id (l'id nasce dalla specifica: rifarlo con un altro numero creerebbe un secondo quiz da zero). Le domande fatte,
   *  le risposte e le statistiche restano; un lavoro a posto non si tocca, uno in pausa col numero giusto resta in pausa. */
  function amplia(account: string, id: string, pronte: number, serve: number, ora = Date.now()): Promise<LavoroQuiz> {
    return aggiorna(account, id, l => {
      const n = quantitaPer(l, pronte, serve); if (n <= Number(l.specifica.quantita) || l.stato === 'annullato') return l;
      return { ...l, chieste: serve, specifica: { ...l.specifica, quantita: n, serve }, stato: l.stato === 'in_esecuzione' ? l.stato : 'in_coda', creatoIl: ora, aggiornatoIl: ora, giroDa: (l.checkpoint || []).length, autoGiri: 0,
        innestate: l.innestate || (l.innestoId ? (l.risultati || []).map(q => String(q.id)) : undefined), prossimoTentativoIl: null, ultimoErrore: null };
    });
  }
  async function lista(account: string): Promise<LavoroQuiz[]> {
    const acc = accountPulito(account), d = await db();
    return new Promise((ok, ko) => tuttiDaStore(d.transaction(STORE_LAVORI).objectStore(STORE_LAVORI), acc, xs => ok(xs.sort((a, b) => a.creatoIl - b.creatoIl || a.id.localeCompare(b.id))), ko));
  }
  async function aggiorna(account: string, id: string, fn: (l: LavoroQuiz) => LavoroQuiz): Promise<LavoroQuiz> {
    const d = await db(), key = chiave(account, id);
    return new Promise((ok, ko) => {
      const tx = d.transaction(STORE_LAVORI, 'readwrite'), st = tx.objectStore(STORE_LAVORI), rq = st.get(key); let out: LavoroQuiz | null = null; let causa: unknown = null;
      rq.onsuccess = () => { try { if (!rq.result) throw new Error('lavoro non trovato'); out = fn(letto(rq.result)); st.put(out); } catch (e) { causa = e; tx.abort(); } };
      tx.oncomplete = () => ok(out!); tx.onerror = tx.onabort = () => ko(causa || tx.error || new Error('aggiornamento annullato'));
    });
  }
  // N122: in pausa per scelta: il motivo dell'ultima attesa se ne va, se no si leggeva come un errore
  const pausa = (account: string, id: string, ora = Date.now()) => aggiorna(account, id, l => ({ ...cambia(l, 'in_pausa', ora), ...(l.stato === 'in_pausa' ? {} : { ultimoErrore: null }) }));
  /** N124 «Ferma»: anche il lavoro con una chiamata in volo (il suo gruppo si salva, N123), così niente riparte a foglio o app riaperti. */
  const ferma = (account: string, id: string, ora = Date.now()) => aggiorna(account, id, l => /^in_(coda|esecuzione)$/.test(l.stato) ? { ...cambia(l, 'in_pausa', ora), fermato: ora, ultimoErrore: null } : { ...l });
  const fermato = (l: LavoroQuiz): boolean => l.stato === 'in_pausa' && !!l.fermato;
  /** subito: ripresa chiesta a mano da Crea quiz, senza l'attesa lasciata dall'errore precedente. */
  // 09/12: da una pausa la finestra dei 3 lotti a vuoto e i giri automatici ripartono (prima un'unità ferma tornava in pausa dopo 1 lotto)
  const riprendi = (account: string, id: string, ora = Date.now(), subito = false) => aggiorna(account, id, l => l.stato === 'in_esecuzione' ? { ...l } : ({ ...cambia(l, 'in_coda', ora), ...(subito ? { prossimoTentativoIl: null } : {}), prioritaIl: fermato(l) ? l.prioritaIl : ora,   // N124: dopo «Ferma» l'ordine è quello di prima
    ...(l.stato === 'in_pausa' ? { giroDa: (l.checkpoint || []).length, autoGiri: 0 } : {}) }));
  const annulla = (account: string, id: string, ora = Date.now()) => aggiorna(account, id, l => TERMINALI.has(l.stato) ? { ...l } : cambia(l, 'annullato', ora));
  /** N122: rimette un lavoro com'era nella copia data (posto, stato, attesa, quantità); le domande restano quelle di adesso, che una risposta in volo può aver aumentato.
   *  Serve ad «Annulla» dopo «Togli»: aggiungi() lo farebbe ripartire in fondo, anche se era in pausa. Chi nel frattempo è già ripartito non si tocca. */
  const rimetti = (com: LavoroQuiz): Promise<LavoroQuiz> => aggiorna(com.account, com.id, l => { if (/^in_(coda|esecuzione)$/.test(l.stato)) return { ...l };
    const { risultati, revisioni, revisioniStoriche, checkpoint, rapportoQualita, innestate, innestoId } = l, vola = inVolo.has(l.id);
    const x = { ...com, risultati, revisioni, revisioniStoriche, checkpoint, rapportoQualita, innestate, innestoId, richiestaInCorso: vola || undefined, aggiornatoIl: Date.now() };
    return { ...x, stato: !incompleta(x) ? 'completato' : com.stato === 'in_esecuzione' && !vola ? 'in_coda' : com.stato }; });
  const segnaRichiesta = (account: string,id: string) => aggiorna(account,id,l => l.stato==='in_esecuzione' ? (inVolo.add(id), { ...l, richiestaInCorso: true }) : { ...l });
  /** N151: il passo di un lavoro fermato è finito: se intanto è stato rimesso in esecuzione, aspetta il prossimo passo. */
  const finePasso = (account: string, id: string) => aggiorna(account, id, l => l.stato === 'in_esecuzione' ? cambia(l, 'in_coda') : { ...l });
  /** 23/12 (D-3): risposte pagate ma inutilizzabili (troncate, illeggibili, vuote) di fila, dall'ultimo lotto riuscito. Il lotto si dimezza a ogni
   *  guasto (la causa di solito è la lunghezza); alla quarta, con una domanda sola, il lavoro va in pausa: prima si ripagava senza fine. */
  const guasti = (l: LavoroQuiz): number => l.guasti && l.guasti[1] === (l.checkpoint || []).length ? l.guasti[0] : 0;
  function rimanda(account: string, id: string, errore: string, prossimoTentativoIl: number, ora = Date.now(), guasto = false): Promise<LavoroQuiz> {
    return aggiorna(account, id, l => l.stato !== 'in_esecuzione' ? { ...l }
      : guasto && guasti(l) >= 3 ? { ...cambia(l, 'in_pausa', ora), tentativi: l.tentativi + 1, guasti: undefined, prossimoTentativoIl: null, ultimoErrore: 'Quattro risposte di fila inutilizzabili: ' + errore }
      : ({ ...cambia(l, 'in_coda', ora), tentativi: l.tentativi + 1, ...(guasto ? { guasti: [guasti(l) + 1, (l.checkpoint || []).length] as [number, number] } : {}),
      ultimoErrore: String(errore || 'errore sconosciuto'), prossimoTentativoIl }));
  }
  const fermaIncerto = (account: string, id: string, errore: string, ora = Date.now()) => aggiorna(account, id, l => l.stato !== 'in_esecuzione' ? { ...l }
    : ({ ...cambia(l, 'in_pausa', ora), tentativi: l.tentativi + 1, ultimoErrore: String(errore), prossimoTentativoIl: null }));
  /** N123 (01/01): «Pausa» o «Annulla» mentre l'AI risponde: il gruppo è già pagato, le sue domande si salvano e il lavoro resta fermo. */
  const salvabile = (l: LavoroQuiz) => l.stato === 'in_esecuzione' || inVolo.has(l.id) && l.stato !== 'completato';
  const dopoGruppo = (l: LavoroQuiz, stato: StatoLavoroQuiz, ora: number) => ({ ...l, stato: l.stato === 'annullato' || l.stato === 'in_pausa' && stato !== 'completato' ? l.stato : stato, aggiornatoIl: ora, richiestaInCorso: undefined });
  /** Salva nello stesso checkpoint domande pronte e sole domande da correggere/rivedere. */
  function salvaQualita(account: string, id: string, cp: CheckpointLavoroQuiz, esiti: EsitoValidazioneDomandaQuiz[], totale: number, sostituisci: boolean, ora = Date.now()): Promise<LavoroQuiz> {
    return aggiorna(account, id, l => {
      if (!salvabile(l)) return { ...l };
      const cps = l.checkpoint || [];
      if (cps.some(x => x.id === cp.id)) return dopoGruppo(l, 'in_coda', ora);
      const risultati = (l.risultati || []).slice(), revisioni = (l.revisioni || []).slice();
      const ids = new Set(esiti.map(e => e.id));
      if (sostituisci) for (let i = revisioni.length - 1; i >= 0; i--) if (ids.has(revisioni[i].id)) revisioni.splice(i, 1);
      for (const e of CodaQuizQualita.perStudio(esiti,!!l.specifica.studioVerifica)) {
        if (e.stato === 'pronta') {
          if (!risultati.some(q => String(q.id || '') === e.id)) risultati.push(e.domanda);
        } else {
          const r: RevisioneDomandaQuiz = { id: e.id, domanda: e.domanda, stato: e.stato, tentativi: e.tentativi, motivi: e.motivi.slice(), pagine: e.pagine.slice(), cronologia: e.cronologia?.slice() };
          const i = revisioni.findIndex(x => x.id === e.id); if (i >= 0) revisioni[i] = r; else revisioni.push(r);
        }
      }
      const rapporto = CodaQuizQualita.rapporto(risultati, revisioni, ora), ch = chiusura(risultati, revisioni, rapporto.daCorreggere, totale);
      return { ...dopoGruppo(l, ch.stato, ora), risultati: risultati.slice(0, totale), revisioni,
        rapportoQualita: rapporto, checkpoint: [...cps, { ...cp, salvatoIl: ora }], prossimoTentativoIl: null, ultimoErrore: ch.motivo };
    });
  }
  /** 04/12 motore unico B3: lotto del cervello. Le sospese vanno «da rivedere» ma non occupano posti (quiz 20/20);
   *  dopo 3 lotti di fila senza pronte si chiude (fonte insufficiente). In «verifica studio» le pronte restano da verificare. */
  function salvaCervello(account: string, id: string, cp: CheckpointLavoroQuiz, pronte: DomAI[], sospese: { domanda: DomAI; motivo: string }[], totale: number, ora = Date.now()): Promise<LavoroQuiz> {
    return aggiorna(account, id, l => {
      if (!salvabile(l)) return { ...l };
      totale = Math.max(totale, Number(l.specifica.quantita) || 0);   // N78: «Completa» mentre il lotto era in volo
      const cps = l.checkpoint || [];
      if (cps.some(x => x.id === cp.id)) return dopoGruppo(l, 'in_coda', ora);
      const risultati = (l.risultati || []).slice(), revisioni = (l.revisioni || []).slice();
      const rev = (d: DomAI, stato: 'da_rivedere', motivi: string[]): RevisioneDomandaQuiz => ({ id: String(d.id), domanda: d, stato, tentativi: 3, motivi, pagine: [] });
      for (const e of CodaQuizQualita.perStudio(pronte.map(d => ({ id: String(d.id), domanda: d, stato: 'pronta' as const, tentativi: 0, motivi: [], pagine: [] })), !!l.specifica.studioVerifica)) {
        if (e.stato === 'pronta') { if (!risultati.some(q => String(q.id || '') === e.id)) risultati.push(e.domanda); }
        else revisioni.push(rev({ ...e.domanda, daVerificare: true }, 'da_rivedere', e.motivi));
      }
      for (const x of sospese) if (![...risultati, ...revisioni].some(y => y.id === x.domanda.id)) revisioni.push(rev(x.domanda, 'da_rivedere', [x.motivo]));   // N84: riscritta identica ha lo stesso id
      const valide = risultati.length + revisioni.filter(r => r.domanda.daVerificare).length;
      const ultimi = [...cps.slice(l.giroDa || 0), cp].slice(-3), fermo = ultimi.length === 3 && ultimi.every(x => !x.ottenute);   // 3 lotti di fila senza pronte: la fonte non basta
      const pieno = valide >= Math.max(1, totale);
      // 17/12 (scelta dell'utente: «un'unità va finita prima di passare oltre, il modello adesso è Claude»): con Claude i giri automatici sono
      // AUTO_GIRI_CLAUDE e un lotto che dà domande li azzera (l'unità avanza, non è ferma); la pausa resta solo dopo 3 + 3 × AUTO_GIRI_CLAUDE
      // lotti di fila senza domande, per non consumare la quota dell'abbonamento su una fonte che non ne dà più
      const claude = typeof claudeRuntime === 'function' && !!claudeRuntime(), giri = claude ? AUTO_GIRI_CLAUDE : AUTO_GIRI;
      const fatti = claude && cp.ottenute > 0 ? 0 : (l.autoGiri || 0);
      // 09/12 (scelta dell'utente): fermo a quiz non pieno → fino a `giri` «Rigenera» automatici prima della pausa (le sospese in archivio, conteggio da capo)
      const auto = !pieno && fermo && fatti < giri && !ultimi.every(x => x.tolte);   // N84: l'AI rifà solo domande già tolte: ci si ferma subito
      // B4: a quiz pieno le sospese avanzate non servono più (come in Crea quiz): vanno in archivio
      const storiche = pieno || auto ? [...(l.revisioniStoriche || []), ...revisioni.filter(sospesa)] : l.revisioniStoriche;
      if (pieno || auto) for (let i = revisioni.length - 1; i >= 0; i--) if (sospesa(revisioni[i])) revisioni.splice(i, 1);
      const pausa = fermo && !pieno && !auto;
      return { ...dopoGruppo(l, pieno ? 'completato' : pausa ? 'in_pausa' : 'in_coda', ora), risultati: risultati.slice(0, totale), revisioni, revisioniStoriche: storiche,
        ...(auto ? { autoGiri: fatti + 1, giroDa: cps.length + 1 } : fatti !== (l.autoGiri || 0) ? { autoGiri: fatti } : {}),
        rapportoQualita: CodaQuizQualita.rapporto(risultati, revisioni, ora), checkpoint: [...cps, { ...cp, salvatoIl: ora }], prossimoTentativoIl: null,
        ultimoErrore: pausa ? (claude ? (3 + 3 * giri) + ' lotti di fila senza domande nuove: le pagine di quest’unità non ne danno altre. Controlla le pagine o «Rigenera»'
            : '3 lotti di fila senza domande valide anche dopo ' + giri + ' giri automatici: «Rigenera» per riprovare con altri modelli')
          : auto ? 'Giro automatico ' + (fatti + 1) + ' di ' + giri + ': rigenero le domande mancanti' : null };
    });
  }
  /** 09/12 (scelta dell'utente): giri di «Rigenera» automatici di un'unità del cervello prima di fermarsi e chiedere. */
  const AUTO_GIRI = 2;
  /** 17/12 (scelta dell'utente): con Claude, giri automatici prima della pausa (18 lotti di fila a vuoto); un lotto con domande li azzera. */
  const AUTO_GIRI_CLAUDE = 5;
  /** B4: domanda del cervello bocciata dal revisore (non quella pronta in attesa della verifica scientifica). */
  const sospesa = (r: RevisioneDomandaQuiz) => r.domanda.motore === 'cervello' && !r.domanda.daVerificare;
  /** 06/12 (regola dell'utente: «pronta» = tutte le richieste fatte bene). Bocciata = da rivedere e non in attesa della verifica dello studente. */
  const bocciata = (r: RevisioneDomandaQuiz) => r.stato === 'da_rivedere' && !r.domanda.daVerificare;
  /** Fatte bene: pronte + buone in attesa della verifica dello studente (scelta dell'utente 06/12). Le bocciate NON occupano posti. */
  const valideDi = (risultati: DomAI[], revisioni: RevisioneDomandaQuiz[]) => risultati.length + revisioni.filter(r => r.domanda.daVerificare).length;
  /** Un'unità è completata solo con tutte le richieste fatte bene; se restano solo bocciate si ferma e lo dice (prima: «completata» a 0/11). */
  function chiusura(risultati: DomAI[], revisioni: RevisioneDomandaQuiz[], daCorreggere: number, quantita: number): { stato: StatoLavoroQuiz; motivo: string | null } {
    const tot = Math.max(1, quantita), v = valideDi(risultati, revisioni), b = revisioni.filter(bocciata).length;
    if (v >= tot) return { stato: 'completato', motivo: null };
    if (!daCorreggere && v + b >= tot) return { stato: 'in_pausa', motivo: v + '/' + tot + ' fatte bene: ' + (tot - v) + ' da rigenerare' };
    return { stato: 'in_coda', motivo: null };
  }
  /** Un'unità salvata «completata» con meno domande buone del richiesto (versioni prima del 06/12): da completare. */
  const incompleta = (l: LavoroQuiz) => l.stato !== 'annullato' && valideDi(l.risultati || [], l.revisioni || []) < (l.specifica.quantita === 0 ? 0 : Math.max(1, Number(l.specifica.quantita) || 1));
  /** N78, due dispositivi: le domande che mancavano sono arrivate da un altro. Il lavoro si chiude con quelle che ha, senza altre chiamate. */
  const basta = (account: string, id: string, ora = Date.now()) => aggiorna(account, id, l => ({ ...cambia(l, 'completato', ora),
    specifica: { ...l.specifica, quantita: Math.min(Number(l.specifica.quantita) || 0, valideDi(l.risultati || [], l.revisioni || [])) } }));
  /** N78.g: il lavoro senza le domande `via` (doppie trovate al recupero). Se era completo resta completo con quelle che ha. */
  const senza = (account: string, id: string, via: DomAI[]) => aggiorna(account, id, l => { const risultati = (l.risultati || []).filter(q => !via.some(v => v.id === q.id));
    return { ...l, risultati, ...(l.stato === 'completato' ? { specifica: { ...l.specifica, quantita: valideDi(risultati, l.revisioni || []) } } : {}) }; });
  /** B4 «Rigenera tutte»: le sospese vanno in archivio e il lotto successivo riempie i posti; conta un giro (massimo 3). */
  function rigeneraCoda(account: string, id: string, ora = Date.now()): Promise<LavoroQuiz> {
    return aggiorna(account, id, l => {
      const via = (l.revisioni || []).filter(bocciata);   // 06/12: tutte le bocciate (anche del percorso storico), senza tetto di giri
      if (!via.length) throw new Error('nessuna domanda in coda da rigenerare');
      return { ...l, stato: 'in_coda', aggiornatoIl: ora, revisioni: (l.revisioni || []).filter(r => !bocciata(r)), revisioniStoriche: [...(l.revisioniStoriche || []), ...via],
        rigenerazioni: (l.rigenerazioni || 0) + 1, giroDa: (l.checkpoint || []).length, prossimoTentativoIl: null, ultimoErrore: null, prioritaIl: ora, autoGiri: 0 };
    });
  }
  /** B4 «Scrivila tu» (domanda scritta a mano, entra tra le pronte) ed «Elimina» (esce dalla coda, resta in archivio). */
  function chiudiSospesa(account: string, id: string, domandaId: string, scritta?: DomAI, ora = Date.now()): Promise<LavoroQuiz> {
    return aggiorna(account, id, l => {
      const r = (l.revisioni || []).find(x => x.id === domandaId && sospesa(x));
      if (!r) throw new Error('domanda in coda non trovata');
      const revisioni = (l.revisioni || []).filter(x => x !== r), risultati = scritta ? [...(l.risultati || []), scritta] : (l.risultati || []).slice();
      const totale = Math.max(1, Number(l.specifica.quantita) || 1), fine = valideDi(risultati, revisioni) >= totale;
      return { ...l, stato: fine ? 'completato' : l.stato === 'completato' ? 'in_pausa' : l.stato, aggiornatoIl: ora, risultati, revisioni, revisioniStoriche: [...(l.revisioniStoriche || []), r],
        rapportoQualita: CodaQuizQualita.rapporto(risultati, revisioni, ora) };
    });
  }
  const salvaBatchQualita = (account: string, id: string, cp: CheckpointLavoroQuiz, esiti: EsitoValidazioneDomandaQuiz[], totale: number, ora = Date.now()) => salvaQualita(account, id, cp, esiti, totale, false, ora);
  const salvaCorrezioni = (account: string, id: string, cp: CheckpointLavoroQuiz, esiti: EsitoValidazioneDomandaQuiz[], totale: number, ora = Date.now()) => salvaQualita(account, id, cp, esiti, totale, true, ora);
  /** 04/12 motore unico B2: passo di un lavoro «Crea quiz» (le domande vivono nel quiz, la coda tiene stato, lease e ripresa). */
  const passoEsterno = (account: string, id: string, fine: boolean, ora = Date.now()) => aggiorna(account, id, l => l.stato !== 'in_esecuzione' ? { ...l }
    : ({ ...cambia(l, fine ? 'completato' : 'in_coda', ora), richiestaInCorso: false, tentativi: 0, prossimoTentativoIl: null, ultimoErrore: null,
      checkpoint: [...(l.checkpoint || []), { id: 'lotto-' + ((l.checkpoint || []).length + 1), da: 0, richieste: 0, ottenute: 0, provider: '', modello: '', salvatoIl: ora }] }));
  const segnaInnesto = (account: string, id: string, innestoId: string, ora = Date.now(), innestate?: string[]) => aggiorna(account, id, l => ({ ...l, innestoId, ...(innestate ? { innestate } : {}), aggiornatoIl: ora }));
  /** Rigenerazione esplicita di una sola domanda: archivia il fallimento e riapre un solo posto nel totale. */
  function rigeneraDomanda(account: string, id: string, domandaId: string, ora = Date.now()): Promise<LavoroQuiz> {
    return aggiorna(account, id, l => {
      const revisioni = (l.revisioni || []).slice(), i = revisioni.findIndex(x => x.id === domandaId && x.stato === 'da_rivedere');
      if (i < 0) throw new Error('domanda da rivedere non trovata');
      const [vecchia] = revisioni.splice(i, 1), storiche = [...(l.revisioniStoriche || []), vecchia];
      return { ...l, stato: 'in_coda', aggiornatoIl: ora, revisioni, revisioniStoriche: storiche, rigenerazioni: (l.rigenerazioni || 0) + 1, prossimoTentativoIl: null, ultimoErrore: null,
        giroDa: (l.checkpoint || []).length, prioritaIl: ora, autoGiri: 0 };   // 09/12: in testa alla coda; i lotti a vuoto di prima non la rimettono subito in pausa
    });
  }
  /** Riapre soltanto la correzione dopo un fix della pipeline: conserva domanda e cronologia, senza nuova generazione. */
  function riprovaCorrezione(account: string, id: string, domandaId: string, ora = Date.now()): Promise<LavoroQuiz> {
    return aggiorna(account, id, l => {
      if ((l.revisioni || []).some(r => r.id === domandaId && r.domanda.motore === 'cervello')) throw new Error('domanda del motore unico: usa «Rigenera»');
      const revisioni = (l.revisioni || []).map(r => r.id === domandaId && r.stato === 'da_rivedere'
        ? { ...r, stato: 'da_correggere' as const, tentativi: 0, motivi: r.motivi.filter(m => !/^Correzione:/.test(m)) } : r);
      if (!revisioni.some(r => r.id === domandaId && r.stato === 'da_correggere')) throw new Error('domanda da rivedere non trovata');
      return { ...l, stato: 'in_coda', aggiornatoIl: ora, revisioni,
        rapportoQualita: CodaQuizQualita.rapporto(l.risultati || [], revisioni, ora), prossimoTentativoIl: null, ultimoErrore: null };
    });
  }
  /** Rivalida tutte le revisioni usando solo testo e pagine già in IndexedDB: zero richieste e zero crediti. */
  function rivalidaLocale(account: string, id: string, ora = Date.now()): Promise<LavoroQuiz> {
    return aggiorna(account, id, l => {
      if (!l.input) throw new Error('testo delle pagine non disponibile nella coda');
      const risultati = (l.risultati || []).slice(), revisioni: RevisioneDomandaQuiz[] = [], gia = risultati.slice();
      for (const r of l.revisioni || []) {
        if (r.domanda.motore === 'cervello') { revisioni.push(r); continue; }   // B3: già giudicata dal revisore cieco
        const e = CodaQuizQualita.perStudio(CodaQuizQualita.validaDomande([r.domanda], l.input.pagine, gia, r.tentativi,!l.specifica.studioVerifica),!!l.specifica.studioVerifica)[0];
        if (e.stato === 'pronta') { if (!risultati.some(q => String(q.id || '') === e.id)) risultati.push(e.domanda); gia.push(e.domanda); }
        else revisioni.push({ id: e.id, domanda: e.domanda, stato: e.stato, tentativi: e.tentativi,
          motivi: e.motivi, pagine: e.pagine, cronologia: r.cronologia?.slice() });
      }
      const rapporto = CodaQuizQualita.rapporto(risultati, revisioni, ora), totale = Math.max(1, Number(l.specifica.quantita) || 1), ch = chiusura(risultati, revisioni, rapporto.daCorreggere, totale);
      return { ...l, stato: ch.stato, aggiornatoIl: ora, risultati: risultati.slice(0, totale), revisioni,
        rapportoQualita: rapporto, prossimoTentativoIl: null, ultimoErrore: ch.motivo };
    });
  }
  async function elimina(account: string, id: string): Promise<boolean> {
    const d = await db(), key = chiave(account, id);
    return new Promise((ok, ko) => {
      const tx = d.transaction(STORE_LAVORI, 'readwrite'), st = tx.objectStore(STORE_LAVORI), rq = st.get(key); let tolto = false; let causa: unknown = null;
      rq.onsuccess = () => {
        const l = rq.result as LavoroQuiz | undefined; if (!l) return;
        if (!TERMINALI.has(l.stato)) { causa = new Error('prima annulla o completa il lavoro'); tx.abort(); return; }
        st.delete(key); tolto = true;
      };
      tx.oncomplete = () => ok(tolto); tx.onerror = () => ko(causa || tx.error); tx.onabort = () => ko(causa || tx.error || new Error('cancellazione sicura annullata'));
    });
  }

  /** Lease atomico per account: una sola scheda può possederlo finché non scade. */
  async function acquisisciLease(account: string, proprietario = proprietarioTab(), ora = Date.now(), durataMs = 15000): Promise<boolean> {
    const acc = accountPulito(account); await liberaSeChiusa(acc, ora); const d = await db(), vivo = conLock && proprietario === proprietarioTab();
    return new Promise((ok, ko) => {
      const tx = d.transaction(STORE_LEASE, 'readwrite'), st = tx.objectStore(STORE_LEASE), rq = st.get(acc); let preso = false;
      rq.onsuccess = () => { const l = rq.result as LeaseCodaQuiz | undefined; if (!l || l.scadeIl <= ora || l.proprietario === proprietario) { st.put({ account: acc, proprietario, scadeIl: ora + Math.max(1000, durataMs), aggiornatoIl: ora, ...(vivo ? { vivo } : {}) } as LeaseCodaQuiz); preso = true; } };
      tx.oncomplete = () => ok(preso); tx.onerror = () => ko(tx.error); tx.onabort = () => ko(tx.error || new Error('lease annullato'));
    });
  }
  const rinnovaLease = acquisisciLease;
  async function rilasciaLease(account: string, proprietario = proprietarioTab()): Promise<boolean> {
    const acc = accountPulito(account), d = await db();
    return new Promise((ok, ko) => {
      const tx = d.transaction(STORE_LEASE, 'readwrite'), st = tx.objectStore(STORE_LEASE), rq = st.get(acc); let tolto = false;
      rq.onsuccess = () => { const l = rq.result as LeaseCodaQuiz | undefined; if (l && l.proprietario === proprietario) { st.delete(acc); tolto = true; } };
      tx.oncomplete = () => ok(tolto); tx.onerror = () => ko(tx.error); tx.onabort = () => ko(tx.error || new Error('rilascio lease annullato'));
    });
  }
  /** I lavori che possono partire adesso, dal primo: la regola di `prossimo`, per chi vuole mostrarla. Pura. */
  const inOrdine = (xs: LavoroQuiz[], ora = Date.now()): LavoroQuiz[] => xs.filter(x => x.stato === 'in_coda' && !(x.prossimoTentativoIl! > ora))
    .sort((a, b) => (b.prioritaIl || 0) - (a.prioritaIl || 0) || a.creatoIl - b.creatoIl || a.id.localeCompare(b.id));   // 09/12: prima l'unità toccata
  /** Prende e marca in_esecuzione il prossimo lavoro dovuto, nella stessa transazione del controllo lease. */
  async function prossimo(account: string, proprietario = proprietarioTab(), ora = Date.now(),soloLavori?:string[]): Promise<LavoroQuiz | null> {
    const acc = accountPulito(account), d = await db();
    return new Promise((ok, ko) => {
      const tx = d.transaction([STORE_LEASE, STORE_LAVORI], 'readwrite'), sl = tx.objectStore(STORE_LEASE), sj = tx.objectStore(STORE_LAVORI); let out: LavoroQuiz | null = null;
      const lr = sl.get(acc);
      lr.onsuccess = () => {
        const lease = lr.result as LeaseCodaQuiz | undefined;
        if (!lease || lease.proprietario !== proprietario || lease.scadeIl <= ora) return;
        tuttiDaStore(sj, acc, xs => {
          const primo = inOrdine(xs.filter(x => !soloLavori || soloLavori.includes(x.id)), ora)[0];
          if (primo) { out = cambia(primo, 'in_esecuzione', ora); sj.put(out); }
        }, e => { console.warn('CodaQuiz: lettura prossimo fallita', e); tx.abort(); });
      };
      tx.oncomplete = () => ok(out); tx.onerror = () => ko(tx.error); tx.onabort = () => ko(tx.error || new Error('presa del lavoro annullata'));
    });
  }
  /** Dopo la perdita del lease (app chiusa a metà) il lavoro torna in coda da solo. E1 (05/12/2026): anche con un invio senza checkpoint,
   *  niente più pausa che aspetta l'utente: un nuovo invio non duplica domande (il cervello scarta le «già presenti» e i quasi uguali della banca). */
  async function recuperaInterrotti(account: string, ora = Date.now()): Promise<number> {
    const acc = accountPulito(account); await liberaSeChiusa(acc, ora); const d = await db();
    return new Promise((ok, ko) => {
      const tx = d.transaction([STORE_LEASE, STORE_LAVORI], 'readwrite'), sl = tx.objectStore(STORE_LEASE), sj = tx.objectStore(STORE_LAVORI); let n = 0;
      const lr = sl.get(acc);
      lr.onsuccess = () => {
        const lease = lr.result as LeaseCodaQuiz | undefined; if (lease && lease.scadeIl > ora) return; if (lease) sl.delete(acc);
        tuttiDaStore(sj, acc, xs => {
          for (const l of xs) if (l.stato === 'in_esecuzione') {
            const incerta = l.richiestaInCorso && l.sorgente.tipo !== 'qcreato';
            const ultimoErrore = incerta ? 'Esito incerto dopo l’invio: ripresa automatica, senza doppioni.' : l.ultimoErrore || 'esecuzione interrotta: ripresa automatica';
            sj.put({ ...cambia(l, 'in_coda', ora), ultimoErrore }); n++;
          }
        }, e => { console.warn('CodaQuiz: recupero fallito', e); tx.abort(); });
      };
      tx.oncomplete = () => ok(n); tx.onerror = () => ko(tx.error); tx.onabort = () => ko(tx.error || new Error('recupero della coda annullato'));
    });
  }
  async function svuotaTutto(): Promise<void> {
    const d = await db();
    await new Promise<void>((ok, ko) => {
      const tx = d.transaction([STORE_LAVORI, STORE_LEASE], 'readwrite');
      tx.objectStore(STORE_LAVORI).clear(); tx.objectStore(STORE_LEASE).clear();
      tx.oncomplete = () => ok(); tx.onerror = () => ko(tx.error); tx.onabort = () => ko(tx.error || new Error('pulizia della coda annullata'));
    });
  }

  /** 11/12 (iPad: a schermo spento la pagina si sospende, timer fermi e richieste rotte): schermo acceso finché la coda lavora o aspetta
   *  una ripresa automatica. `chi` = lotto, foglio o sottofondo. Meccanismo unico `Schermo` (01-util.ts), condiviso con audio e simulazioni. */
  const sveglia = (chi: string, si = true): void => Schermo.tieni('coda:' + chi, si);
  if (typeof document !== 'undefined') {
    const riattiva = () => { if (document.hidden) return; recuperaInterrotti(accountAttuale()).catch(e => console.warn('CodaQuiz: ripresa non riuscita', e)); };
    document.addEventListener('visibilitychange', riattiva);
    riattiva();
  }

  return { bocciata, valideDi, incompleta, NOME_DB, nuovo, lavoriDaPiano, idDeterministico, cambia, aggiungi, aggiungiPiano,
    coperti, quantitaPer, amplia, basta, senza, lista, pausa, ferma, fermato, inOrdine, riprendi, rimetti, annulla, rimanda, guasti, fermaIncerto, salvaBatchQualita, salvaCervello, rigeneraCoda, chiudiSospesa, salvaCorrezioni, passoEsterno, segnaInnesto, rigeneraDomanda, riprovaCorrezione, rivalidaLocale, elimina,
    acquisisciLease, rinnovaLease, rilasciaLease, prossimo, sveglia, inVolo, segnaRichiesta, finePasso, recuperaInterrotti, svuotaTutto, proprietarioTab, accountAttuale };
})();
