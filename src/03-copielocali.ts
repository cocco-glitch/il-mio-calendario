// =====================================================================
// 03-copielocali.ts — P0-5 audit di solidità (17/12/2026, ok dell'utente): copie automatiche dei dati SU QUESTO DISPOSITIVO,
// anche senza Google Drive. Prima, senza Drive, l'unica difesa era il backup a mano: se il browser svuotava IndexedDB
// (Safari lo fa dopo 7 giorni senza visite ai siti non installati) o un'unione sbagliata sovrascriveva tutto, non c'era ritorno.
// - una copia al giorno (le ultime 7), una prima di ogni unione che cambia almeno 20 elementi (le ultime 3) e una prima di ogni ripristino che copre qualcosa (le ultime 3);
// - database IndexedDB a parte («imc-copie»), così una copia non sparisce insieme ai dati se si svuota l'archivio principale;
// - testo JSON compresso con CompressionStream (gzip) dove c'è, salvato come ArrayBuffer (i Blob in IndexedDB su Safari vecchi danno guai);
// - record compresi quelli messi da parte (Stato.esportaTutto); le immagini dei fogli restano nel loro archivio, non si copiano.
// Il ripristino passa da Altro › I miei dati › «Copie automatiche» (chunk backup.js), con la stessa scelta del backup.
// =====================================================================
interface CopiaLocale { k: string; quando: number; tipo: 'giorno' | 'unione' | 'ripristino' | 'cestino'; n: number; gz: boolean; dati?: ArrayBuffer; nota?: string; giro?: string }
/** Record con il proprietario (Privacy) e il motivo di una lapide (Studio.togliSito). */
type RecAcc = Rec & { acc?: string; tolto?: string };
const CopieLocali = (() => {
  const NOME = 'imc-copie', ST = 'copie', TETTO = { giorno: 7, unione: 3, ripristino: 3, cestino: 1 }, CESTINO = 4e6,
    NOTA = { giorno: '', unione: ', prima di un’unione', ripristino: ', prima di un ripristino', cestino: ' eliminati, o sostituiti da un’altra versione' };   // dopo «N elementi» nell'elenco (backup.js)
  const apri = idbCache<IDBDatabase | null>(() => new Promise<IDBDatabase | null>(ok => {
    try {
      const r = indexedDB.open(NOME, 1);
      r.onupgradeneeded = () => { if (!r.result.objectStoreNames.contains(ST)) r.result.createObjectStore(ST, { keyPath: 'k' }); };
      r.onsuccess = () => ok(r.result); r.onerror = () => ok(null); r.onblocked = () => ok(null);
    } catch (_) { ok(null); }
  }), ST);
  /** Una richiesta su «copie» che non rifiuta mai: senza IndexedDB (finestra privata, test in Node) restituisce il ripiego. */
  async function richiesta<T>(modo: IDBTransactionMode, f: (s: IDBObjectStore) => IDBRequest, ripiego: T): Promise<T> {
    const d = await apri(); if (!d) return ripiego;
    return new Promise<T>(ok => { try {
      const t = d.transaction(ST, modo), q = f(t.objectStore(ST));
      // C-11 (22/12): una scrittura vale solo a transazione chiusa. Con lo spazio finito la richiesta riesce e poi si annulla tutto: il cestino
      // risultava scritto e le lapidi si alleggerivano, perdendo il contenuto
      if (modo === 'readonly') q.onsuccess = () => ok(q.result as T); else t.oncomplete = () => ok(q.result as T);
      q.onerror = t.onabort = () => ok(ripiego);
    } catch (_) { ok(ripiego); } });
  }
  /** 27/12: niente Blob.stream(): in Safari è una richiesta di rete a un indirizzo blob:, e la pagina che si ricarica subito dopo (cambio di account) la annullava con un errore. */
  async function comprimi(testo: string): Promise<[ArrayBuffer, boolean]> {
    if (typeof CompressionStream === 'function') try {
      return [await new Response(new Response(testo).body!.pipeThrough(new CompressionStream('gzip'))).arrayBuffer(), true];
    } catch (_) { /* senza compressione */ }
    return [new TextEncoder().encode(testo).buffer as ArrayBuffer, false];
  }
  async function scrivi(tipo: CopiaLocale['tipo'], testo: string, n: number, k: string): Promise<boolean> {
    const [dati, gz] = await comprimi(testo);
    if (!await richiesta('readwrite', s => s.put({ k, quando: Date.now(), tipo, n, gz, dati }), null as unknown)) return false;
    // si tengono le più recenti di ogni tipo: le altre si tolgono
    // C-10 (22/12): la copia del giorno più piena non esce (per 60 giorni) se quelle che restano ne hanno meno della metà: dopo un archivio perso
    // sette giorni di copie quasi vuote la buttavano via
    const l = (await elenco() || []).filter(c => c.tipo === tipo), restano = Math.max(0, ...l.slice(0, TETTO[tipo]).map(c => c.n)), via = l.slice(TETTO[tipo]);
    // 27/12: di una serie di ripristini resta anche la prima copia delle ultime 24 ore: è com'era prima di tutti i tentativi
    const piena = tipo === 'giorno' ? via.filter(c => c.n > 2 * restano && c.quando > Date.now() - 60 * 864e5).sort((a, b) => b.n - a.n)[0] : tipo === 'ripristino' ? via.filter(c => c.quando > Date.now() - 864e5).pop() : undefined, vecchie = via.filter(c => c !== piena);
    for (const c of vecchie) await richiesta('readwrite', s => s.delete(c.k), null);
    return true;
  }
  /** Scout D (21/12): un cestino per account (quello dei dati locali), così dopo un cambio di account i record dell'altro non si vedono
   *  né si ripristinano qui. Non si cancella: tornando all'account di prima c'è ancora. */
  const mioCestino = (a = typeof Privacy !== 'undefined' ? Privacy.accLocale() : '') => 'cestino' + (a ? '-' + a : '');
  const altrui = (c: CopiaLocale) => c.tipo === 'cestino' && c.k !== mioCestino();
  const elementi = (recs: Rec[]) => recs.filter(r => !r.deleted).length;
  /** Una copia al giorno, alla prima occasione (avvio e poi ogni ora finché l'app resta aperta). */
  async function giornaliera(): Promise<boolean> {
    const k = 'g-' + ymd(new Date());
    if (await richiesta('readonly', s => s.getKey(k), undefined as IDBValidKey | undefined) !== undefined) return false;
    const recs = Stato.esportaTutto();
    if (!elementi(recs.filter(r => (r.updatedAt || 0) > 1 && r.type !== 'dispositivo'))) return false;   // dispositivo vuoto (i predefiniti hanno data 1): niente copia che ne nasconda una piena
    return scrivi('giorno', JSON.stringify(recs), elementi(recs), k);
  }
  /** Chiamata da Stato.unisci con la fotografia di PRIMA (già in testo: i record si modificano sul posto dopo). */
  function primaDiUnire(testo: string, n: number): void { void scrivi('unione', testo, n, 'u-' + Date.now()); }
  /** P8 (21/12): il cestino delle lapidi magre (Stato.snellisci), UNA copia che cresce con i record interi prima di alleggerirli.
   *  Tetto: 4 MB di testo prima della compressione; oltre, escono per primi i record eliminati da più tempo (updatedAt più basso),
   *  mai quelli appena arrivati. Vero solo se la copia è scritta: altrimenti le lapidi restano intere.
   *  23/12 (R1, verifica di D): `versioni` = versioni di un record ancora vivo (da parte, rifiutate, coperte). Hanno la loro chiave (id, data e impronta) e la data
   *  d'ingresso, al più 3 per id: prima restava una copia per id, la più recente, e la risposta era «scritto» anche se la nuova era stata scartata.
   *  24/12 (D): se manca spazio escono prima le versioni di record ancora vivi, poi gli eliminati: 3.000 versioni ne buttavano fuori 100 su 100.
   *  Una scrittura alla volta: due insieme leggevano lo stesso cestino e la seconda cancellava la prima. Fra due schede vale `giro`: si scrive solo
   *  se il cestino è ancora quello letto, nella stessa transazione, se no si rilegge. Vero solo se ogni nuovo arrivato è fra i tenuti. */
  type InCestino = Rec & { entrato?: number };
  let codaCestino: Promise<unknown> = Promise.resolve();
  /** `di` = l'account a cui vanno, se non è più quello di qui (R44). */
  function cestino(nuovi: Rec[], versioni = false, di?: string): Promise<boolean> { const p = codaCestino.then(async () => { for (let i = 0; i < 50; i++) { const e = await nelCestino(nuovi, versioni, mioCestino(di)); if (e !== null) return e; } return false; }); codaCestino = p; return p; }
  async function nelCestino(l0: Rec[], versioni: boolean, k: string): Promise<boolean | null> {
    try {
      // lettura fallita (null) ≠ cestino che non c'è (undefined): riscriverlo perderebbe i record di prima
      const c = await richiesta<CopiaLocale | undefined | null>('readonly', s => s.get(k), null);
      if (c === null) return false;
      const chiavi = new Map<InCestino, string>();   // l'impronta del contenuto: due versioni diverse con la stessa data sono due
      const chiave = (r: InCestino) => { let x = chiavi.get(r); if (!x) chiavi.set(r, x = r.entrato ? r.id + '|' + (r.updatedAt || 0) + '|' + impronta(JSON.stringify({ ...r, entrato: 0 })) : r.id); return x; }, eta = (r: InCestino) => r.entrato || r.updatedAt || 0;
      // 27/12: d'ingresso, per ogni id, sempre dopo chi c'è già: nello stesso millisecondo, o con l'orologio tornato indietro, restavano le più vecchie
      const gia: InCestino[] = c ? await contenuto(c) : [], ult = new Map<string, number>(), dopo = (r: InCestino, e: number) => { ult.set(r.id, 1 + (e = Math.max(e, ult.get(r.id) || 0))); return e; };
      for (const r of gia) dopo(r, eta(r));
      const nuovi: InCestino[] = versioni ? l0.map(r => ({ ...r, entrato: dopo(r, Date.now()) })) : l0;
      const m = new Map<string, InCestino>(), arrivati = new Set(nuovi.map(chiave)), quante = new Map<string, number>();
      for (const r of [...gia, ...nuovi]) { const v = m.get(chiave(r)); if (!v || (r.updatedAt || 0) >= (v.updatedAt || 0)) m.set(chiave(r), r); }
      const l = Array.from(m.values()).sort((a, b) => eta(b) - eta(a)).filter(r => { if (!r.entrato) return true; const n = (quante.get(r.id) || 0) + 1; quante.set(r.id, n); return n <= 3; }), tenuti: Rec[] = [];
      const viva = (r: InCestino) => { const q = r.entrato ? Stato.rec.get(r.id) : undefined; return !!q && !q.deleted; }; let byte = 0;
      for (const v of [false, true]) {   // gli arrivati restano sempre: nel loro gruppo, spazio a loro per primi
        const g = l.filter(r => viva(r) === v); for (const r of g) if (arrivati.has(chiave(r))) byte += JSON.stringify(r).length;
        for (const r of g) { const b = arrivati.has(chiave(r)) ? 0 : JSON.stringify(r).length; if (!b || byte + b <= CESTINO) { tenuti.push(r); byte += b; } }
      }
      const [dati, gz] = await comprimi(JSON.stringify(tenuti)), d = await apri(), restati = new Set(tenuti.map(chiave)); if (!d) return false;
      return await new Promise<boolean | null>(fine => {
        const t = d.transaction(ST, 'readwrite'), s = t.objectStore(ST), q = s.get(k); let mio = false;
        q.onsuccess = () => { if (q.result?.giro === c?.giro && q.result?.quando === c?.quando) { mio = true; s.put({ k, quando: Date.now(), tipo: 'cestino', n: tenuti.length, gz, dati, giro: uid() }); } };
        t.oncomplete = () => fine(mio ? Array.from(arrivati).every(x => restati.has(x)) : null); t.onabort = () => fine(false);
      });
    } catch (_) { return false; }
  }
  /** Primo accesso su questo dispositivo: il cestino riempito senza account passa all'account, come i dati (Privacy.primaDiUnire). */
  async function adotta(): Promise<void> {
    const c = await richiesta<CopiaLocale | undefined>('readonly', s => s.get('cestino'), undefined);
    try {
      const a = Privacy.accLocale(), l: RecAcc[] = c && a ? await contenuto(c) : [], miei = l.filter(r => !r.acc || r.acc === a);   // i record di un altro account non passano
      if (miei.length && await cestino(miei) && miei.length === l.length) await richiesta('readwrite', s => s.delete('cestino'), null);
    } catch (_) { /* resta dov'è */ }
  }
  /** Dalla più recente; senza il contenuto. null = non si riesce a leggere, che non è «nessuna copia». */
  async function elenco(): Promise<CopiaLocale[] | null> {
    const l = await richiesta<CopiaLocale[] | null>('readonly', s => s.getAll(), null);
    return l && l.filter(c => !altrui(c)).map(({ dati: _, ...c }) => ({ ...c, nota: NOTA[c.tipo] || '' })).sort((a, b) => b.quando - a.quando);
  }
  async function leggi(k: string): Promise<Rec[]> {
    const c = await richiesta<CopiaLocale | undefined>('readonly', s => s.get(k), undefined);
    if (!c || altrui(c)) return [];
    return contenuto(c);
  }
  /** Ciò che si può rimettere da una copia, con la nota di ciò che si salta. P8: dal cestino gli elementi escono senza lapide.
   *  Scout D (21/12): i record di un altro account non si ripristinano mai qui (prima entravano nei dati e su Drive di chi ripristina);
   *  vale per cestino, copie del giorno e copie già scritte. La copia non si tocca: l'altro account la ritrova intera.
   *  Senza account noto (artefatto, PWA dopo «Esci e cancella») si rimette tutto: niente sale su Drive, e al primo accesso
   *  Privacy.primaDiUnire toglie i record di altri. */
  async function daRipristinare(c: CopiaLocale): Promise<[Rec[], string]> {
    const io = Privacy.accLocale(), l: RecAcc[] = await leggi(c.k), miei = l.filter(r => !io || !r.acc || r.acc === io), n = l.length - miei.length;
    if (c.tipo === 'cestino') {   // di un record con più versioni si rimette la più recente: le altre restano nel cestino
      const m = new Map<string, Rec>(); for (const { entrato: _, ...r } of miei as InCestino[]) { const v = m.get(r.id); if (!v || (r.updatedAt || 0) > (v.updatedAt || 0)) m.set(r.id, { ...r, deleted: false } as Rec); }
      return [Array.from(m.values()), n ? ' (' + n + ' di un altro account, non ripristinati)' : ''];
    }
    return [miei, n ? ' (' + n + ' di un altro account, non ripristinati)' : ''];
  }
  async function contenuto(c: CopiaLocale): Promise<Rec[]> {
    if (!c.dati) return [];
    const testo = c.gz ? await new Response(new Response(c.dati).body!.pipeThrough(new DecompressionStream('gzip'))).text() : new TextDecoder().decode(c.dati);
    const l = JSON.parse(testo); return Array.isArray(l) ? l : [];
  }
  let avviate = false;
  function avvia(): void {
    if (avviate || typeof indexedDB === 'undefined') return; avviate = true;
    setTimeout(() => void giornaliera(), 15000);   // dopo l'avvio e la prima sync, fuori dal momento più pesante
    setInterval(() => void giornaliera(), 3600000);
  }
  return { giornaliera, primaDiUnire, scrivi, elementi, cestino, adotta, elenco, leggi, daRipristinare, avvia };
})();
