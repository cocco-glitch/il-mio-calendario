// ============================================================
// 07-allegati.ts — v0.57 (BP6 · A14): immagini dei fogli a mano FUORI da dati.json.
// Prima ogni pagina PDF/foto/risultato finiva come data-URL dentro il record → dati.json da ~7 MB a ogni sync.
// Ora: il record tiene solo un riferimento «imc-img:<hash>»; i byte stanno in IndexedDB
// ('imc-allegati') e, per gli altri dispositivi, su Drive in «Calendario personale/Allegati app/<hash>.img».
// - Migrazione automatica e retrocompatibile (schemaVersion resta 2): un data-URL viene sostituito dal
//   riferimento SOLO dopo che la scrittura in IndexedDB è riuscita. Se fallisce, il record resta com'era.
// - Un'app vecchia che riceve un riferimento vede l'immagine mancante ma lo conserva così com'è: nessuna perdita.
// - Mai eliminazioni su Drive: si caricano solo file nuovi (nome = hash del contenuto, quindi immutabili).
// ============================================================

const Allegati = (() => {
  const PREFISSO = 'imc-img:';
  const NOME_DB = 'imc-allegati';
  const CARTELLA = 'Allegati app';
  const CHIAVE_ATTESA = 'imc-allegati-attesa';
  const mem = new Map<string, string>();          // rif → data-URL (cache di sessione)
  const inArrivo = new Map<string, Promise<string>>();

  /** Hash sincrono a 64 bit (due FNV-1a) + lunghezza: stesso contenuto → stesso riferimento. */
  function hash(s: string): string {
    let a = 0x811c9dc5, b = 0x01000193 ^ s.length;
    for (let i = 0; i < s.length; i++) { const c = s.charCodeAt(i); a = Math.imul(a ^ c, 0x01000193); b = Math.imul(b ^ c, 0x5bd1e995); b ^= b >>> 15; }
    return (a >>> 0).toString(36) + (b >>> 0).toString(36) + s.length.toString(36);
  }
  const eRif = (s: unknown): s is string => typeof s === 'string' && s.startsWith(PREFISSO);
  const rifDi = (dataUrl: string) => PREFISSO + hash(dataUrl);
  const nomeFile = (rif: string) => rif.slice(PREFISSO.length).replace(/[^a-z0-9]/gi, '') + '.img';

  // 25/12: un'apertura fallita è un errore, non un archivio vuoto: idbCache ci riprova la volta dopo (null restava per tutta la sessione)
  const conn = idbCache<IDBDatabase>(() => new Promise((ok, ko) => {
      const rq = indexedDB.open(NOME_DB, 1);
      rq.onupgradeneeded = () => { rq.result.createObjectStore('img'); };
      rq.onsuccess = () => ok(rq.result);
      rq.onerror = rq.onblocked = () => ko(rq.error);
    }), 'img');
  const db = () => conn().catch(e => { console.warn('Allegati: IndexedDB non disponibile', e); return null; });
  /** undefined = non c'è; null = non si è potuto leggere: può esserci, e non vale come sparita. */
  async function leggiIdb(rif: string): Promise<string | undefined | null> {
    const d = await db(); if (!d) return null;
    return new Promise(ok => {
      try { const rq = d.transaction('img').objectStore('img').get(rif); rq.onsuccess = () => ok(typeof rq.result === 'string' ? rq.result : undefined); rq.onerror = () => ok(null); }
      catch (e) { console.warn('Allegati: lettura fallita', e); ok(null); }
    });
  }
  async function scriviIdb(rif: string, dataUrl: string): Promise<boolean> {
    const d = await db(); if (!d) return false;
    return new Promise(ok => {
      try {
        const tx = d.transaction('img', 'readwrite'); tx.objectStore('img').put(dataUrl, rif);
        tx.oncomplete = () => ok(true); tx.onerror = () => ok(false); tx.onabort = () => { segnalaPiena(tx.error, "l'immagine"); ok(false); };
      } catch (e) { console.warn('Allegati: scrittura fallita', e); ok(false); }
    });
  }

  function attesa(): string[] { try { const v = JSON.parse(localStorage.getItem(CHIAVE_ATTESA) || '[]'); return Array.isArray(v) ? v.filter(eRif) : []; } catch (_) { return []; } }
  /** false = memoria piena: la coda è rimasta com'era. */
  function salvaAttesa(l: string[]): boolean { try { localStorage.setItem(CHIAVE_ATTESA, JSON.stringify([...new Set(l)])); return true; } catch (e) { console.warn('Allegati: coda non salvata', e); return false; } }

  /** Mette un data-URL nell'archivio e in coda per Drive. Ritorna il riferimento, o null se non è riuscito: chi chiama tiene l'immagine com'è (nel record, che va su Drive da sé). */
  async function metti(dataUrl: string): Promise<string | null> {
    const rif = rifDi(dataUrl);
    if (mem.get(rif) === dataUrl) return rif;
    if (!await scriviIdb(rif, dataUrl)) return null;
    if (!salvaAttesa([...attesa(), rif])) return null;
    mem.set(rif, dataUrl); return rif;
  }

  /** Data-URL già in memoria (sincrono, per il disegno). */
  const subito = (rif: string): string | undefined => mem.get(rif);

  /** Data-URL di un riferimento: memoria → IndexedDB → Drive (se collegato). Stringa vuota se introvabile. */
  function risolvi(rif: string): Promise<string> {
    const m = mem.get(rif); if (m) return Promise.resolve(m);
    let p = inArrivo.get(rif);
    if (p) return p;
    p = (async () => {
      const loc = await leggiIdb(rif);
      if (loc) { mem.set(rif, loc); return loc; }
      if (typeof Drive === 'undefined' || !Drive.stato.email && !IN_ARTEFATTO) return '';
      try {
        // I4 del ponte: dentro Claude niente cartelle (il connettore non le crea): si cerca il nome esatto, il contenuto si controlla col riferimento
        const n = nomeFile(rif), ovunque = async () => (await Drive.cerca(n, '', true)).find(x => x.name === n);   // D-13 (22/12): anche in una seconda cartella dell'app (C-3)
        const f = IN_ARTEFATTO ? await ovunque() : await Drive.trovaFile(n, await Drive.sottocartella(CARTELLA)) || await ovunque();
        if (!f) return '';
        const testo = await Drive.scaricaTesto(f.id);
        if (!testo.startsWith('data:') || rifDi(testo) !== rif) { console.warn('Allegati: file su Drive non valido', rif); return ''; }
        await scriviIdb(rif, testo); mem.set(rif, testo);
        return testo;
      } catch (e) { console.warn('Allegati: download non riuscito', e); return ''; }
    })().finally(() => inArrivo.delete(rif));
    inArrivo.set(rif, p);
    return p;
  }

  /** Sostituisce i data-URL di un foglio a mano con riferimenti. true se ha cambiato qualcosa. */
  async function esternalizzaMano(m: Mano | undefined): Promise<boolean> {
    if (!m || !m.im || !m.im.length) return false;
    let cambiato = false;
    for (const x of m.im) {
      if (typeof x.s !== 'string' || !x.s.startsWith('data:')) continue;
      const rif = await metti(x.s);
      if (rif) { x.s = rif; cambiato = true; }
    }
    return cambiato;
  }

  type ConMano = Rec & { mano?: Mano };
  const haIncorporate = (m: Mano | undefined) => !!(m && m.im && m.im.some(x => typeof x.s === 'string' && x.s.startsWith('data:')));
  /** Alleggerisce un record (appunto con foglio a mano): data-URL → riferimenti, poi salva. */
  async function alleggerisci(id: string): Promise<boolean> {
    const a = Stato.prendi<ConMano>(id); if (!a || !a.mano || !haIncorporate(a.mano)) return false;
    const m = a.mano, copia: Mano = { ...m, im: (m.im || []).map(x => ({ ...x })) };
    if (!await esternalizzaMano(copia)) return false;
    // 25/12: si cambiano solo le immagini, nel foglio di adesso: un tratto fatto intanto spariva
    const r = Stato.prendi<ConMano>(id), nuovo = new Map((m.im || []).map((x, i) => [x.s, copia.im![i].s])); if (!r?.mano) return false;
    r.mano = { ...r.mano, im: (r.mano.im || []).map(x => ({ ...x, s: nuovo.get(x.s) || x.s })) }; Stato.salva(r, true);
    return true;
  }

  /** Migrazione all'avvio: tutti gli appunti con immagini incorporate. Ritorna quanti record sono stati alleggeriti. */
  async function migra(): Promise<number> {
    let n = 0;
    for (const a of Stato.tutti<ConMano>('appunto')) if (haIncorporate(a.mano) && await alleggerisci(a.id)) n++;
    return n;
  }

  /** Carica su Drive gli allegati in attesa (solo file nuovi: niente sovrascritture né eliminazioni).
   *  25/12: esce dalla coda solo ciò che Drive ha confermato, uno alla volta, rileggendola nel momento in cui si scrive: riscritta com'era all'inizio, perdeva per sempre le foto
   *  aggiunte durante l'invio (5 scelte insieme: 3 su Drive). Quelle arrivate intanto partono nello stesso giro.
   *  Una finestra alla volta: due insieme caricavano ogni foto due volte. Chi trova occupato lascia fare all'altra: ciò che manca resta in coda. Test: foto_in_coda.py */
  const caricaInAttesa = async (): Promise<number> => navigator.locks ? navigator.locks.request('imc-allegati', { ifAvailable: true }, l => l ? invia() : 0) as Promise<number> : invia();
  async function invia(): Promise<number> {
    if (!attesa().length || typeof Drive === 'undefined' || !Drive.stato.email) return 0;
    const D = Drive.per(), cart = await D.sottocartella(CARTELLA), viste = new Set<string>(); let n = 0, rif: string | undefined;
    while (rif = attesa().find(r => !viste.has(r))) {
      viste.add(rif);
      try {
        const dato = mem.get(rif) || await leggiIdb(rif); if (dato === null) continue;   // non letta: resta in coda
        if (dato && !await D.trovaFile(nomeFile(rif), cart)) { await D.carica(nomeFile(rif), cart, dato, 'text/plain'); n++; }
        salvaAttesa(attesa().filter(r => r !== rif));   // su Drive, o non più su questo dispositivo
      } catch (e) { console.warn('Allegati: upload rimandato', e); }
    }
    return n;
  }

  /** Logout / cambio account: l'archivio locale appartiene all'account precedente. */
  async function svuota(): Promise<void> {
    mem.clear(); inArrivo.clear(); salvaAttesa([]);
    const d = await db(); if (!d) return;
    await new Promise<void>(ok => {
      try { const tx = d.transaction('img', 'readwrite'); tx.objectStore('img').clear(); tx.oncomplete = () => ok(); tx.onerror = () => ok(); tx.onabort = () => ok(); }
      catch (e) { console.warn('Allegati: svuotamento non riuscito', e); ok(); }
    });
  }

  return { eRif, rifDi, metti, subito, risolvi, alleggerisci, migra, caricaInAttesa, svuota, attesa, CARTELLA };
})();
