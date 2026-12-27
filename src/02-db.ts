// ============================================================
// 02-db.ts — Salvataggio locale (local-first).
// Un solo "tavolo" di record: ogni record ha id (UUID), type, updatedAt,
// deleted (soft delete / tombstone). È lo stesso formato che la Fase 2
// sincronizza su Drive (merge per record, vince l'ultima modifica).
// Se IndexedDB non è disponibile si ripiega su localStorage, poi memoria.
// ============================================================

interface Rec {
  id: string;
  type: string;
  updatedAt: number;
  deleted?: boolean;
  [k: string]: any;
}

/** U-138 (R1, 06/12): versione dello schema dei dati, in un posto solo (Drive, backup, copia d'emergenza). */
const SCHEMA_DATI = 2;
const DB = (() => {
  const NOME = 'il-mio-calendario';
  const CHIAVE_LS = 'imc-records';
  let idb: IDBDatabase | null = null;
  let modo: 'idb' | 'ls' | 'mem' = 'mem';
  let mem: Record<string, Rec> = {};
  let riassorbiti = 0;
  /** R44 (26/12): l'epoca dell'archivio, un record che cambia a ogni cancellazione nella stessa transazione. Una finestra rimasta ferma più dei 3 s di `soli` leggeva un segno vecchio in localStorage:
   *  riscriveva i dati di UNO, e l'avviso alle altre li faceva salvare a DUE, fin nel suo Drive (16 volte su 16). Ora ogni scrittura la rilegge nella propria transazione e ogni avviso la porta con sé:
   *  se è un'altra non si scrive e non si ascolta. Senza epoca (mai cancellato, o la versione di prima) = 0. Test: due_finestre.py */
  const EP = '~epoca'; let ep: number | undefined, letta: () => void; const pronto = new Promise<void>(ok => { letta = ok; });

  function apriIdb(): Promise<IDBDatabase> {
    return new Promise((ok, ko) => {
      const rq = indexedDB.open(NOME, 1);
      rq.onupgradeneeded = () => { rq.result.createObjectStore('records', { keyPath: 'id' }); };
      rq.onsuccess = () => ok(rq.result);
      rq.onerror = () => ko(rq.error);
      rq.onblocked = () => ko(new Error('bloccato'));
    });
  }

  /** 17/12: la connessione chiusa dal sistema (iPad in secondo piano) si riapre invece di far fallire letture e salvataggi. */
  async function conn(): Promise<IDBDatabase> { if (!idb || !idbViva(idb, 'records')) idb = await apriIdb().catch(e => { segnalaPiena(e, 'le modifiche'); throw e; }); return idb; }   // 26/12: a disco pieno cade già l'apertura, e che mancava spazio non si diceva

  const leggi = async () => { const d = await conn(); return new Promise<Rec[]>((ok, ko) => {
    const rq = d.transaction('records').objectStore('records').getAll();
    rq.onsuccess = () => { const l = rq.result as Rec[], i = l.findIndex(r => r.id === EP), e = i < 0 ? 0 : l.splice(i, 1)[0].n; ep ??= e; letta(); ok(l); };
    rq.onerror = () => ko(rq.error);
  }); };

  /** Una transazione di scrittura; se la connessione si chiude a metà (annullata, connessione non più viva) la rifà una volta su una nuova. */
  async function scrivi(f: (st: IDBObjectStore) => void, ko0: (e: unknown) => void, cosa: string, ancora = true): Promise<boolean> {
    const d = await conn();
    return new Promise<boolean>((ok, ko) => {
      let fatto = false;
      const male = (e: unknown) => { if (fatto) return; fatto = true; if (ancora && !idbViva(d, 'records')) scrivi(f, ko0, cosa, false).then(ok, ko); else { ko0(e); ko(e); } };
      const tx = d.transaction('records', 'readwrite'), st = tx.objectStore('records'), q = cosa === 'svuotamento' ? null : st.get(EP);
      if (q) q.onsuccess = () => { if ((q.result?.n || 0) !== (ep || 0)) { fatto = superata = true; tx.abort(); ricarica(); ok(false); } };
      try { f(st); } catch (e) { fatto = true; ko0(e); try { tx.abort(); } catch (_) { /* già chiusa */ } ko(e); return; }   // dato non clonabile: niente scrittura a metà
      tx.oncomplete = () => { fatto = true; ok(true); };
      tx.onerror = () => male(tx.error);
      tx.onabort = () => male(tx.error || new Error(cosa + ' annullata (spazio esaurito?)'));   // v0.56.2: mai una promessa appesa
    });
  }

  // C-5 (22/12): due schede della stessa app. Ognuna ha i dati in memoria: la prima riscriveva qui la sua versione vecchia sopra quella dell'altra.
  // Ora chi scrive lo dice alle altre, solo se ce ne sono; `sente` lo imposta Stato. Test: riparo_schede.py
  let canale: BroadcastChannel | null = null; try { canale = new BroadcastChannel(NOME); } catch (_) { /* assente o vietato: come prima */ }
  type Voce = { r?: Rec[]; via?: string[]; tolti?: true; svuota?: number; /** la cancellazione si è annullata: i dati ci sono ancora */ resta?: true; ciao?: number; ep?: number };
  /** Sigla di questa scheda se all'apertura ce n'era già un'altra: nei conteggi di UnioneParti due schede sono due mani, non lo stesso dispositivo. */
  let sigla = '', altre = false, sente: (v: Voce) => void = () => undefined;
  const annuncia = (v: Voce): void => { if (altre || v.ciao) try { canale?.postMessage({ ...v, ep }); } catch (_) { /* non clonabile: l'ha già detto il salvataggio */ } };
  if (canale) { canale.onmessage = e => { const v = e.data as Voce; altre = true; if (v.ciao === 1) annuncia({ ciao: 2 }); else if (v.ciao) sigla ||= '~' + Math.random().toString(36).slice(2, 6); else if (v.svuota) sente(v); else void pronto.then(() => { if ((v.ep || 0) === (ep || 0)) sente(v); }); }; annuncia({ ciao: 1 }); }

  // C-17: ogni scheda tiene un lucchetto condiviso finché può scrivere. Chi svuota i dati chiede quello esclusivo, che arriva solo quando le altre
  // hanno finito e l'hanno lasciato: un'attesa a tempo (300 ms) sotto carico non bastava e un record cancellato tornava (provato: 1 volta su 8).
  const LK = NOME + '-scheda'; let lascia: () => void = () => undefined;
  // async + try: se il browser vieta i lucchetti lanciando un errore, l'app parte lo stesso (Z-2)
  const tieni = async () => { try { await navigator.locks?.request(LK, { mode: 'shared' }, () => new Promise<void>(ok => { lascia = ok; })); } catch (_) { /* vietati */ } };
  void tieni();
  /** Aspetta che le altre schede abbiano smesso di scrivere; una congelata dal sistema non risponde: dopo 3 s si va avanti. */
  async function soli(): Promise<void> {
    if (!altre) return;
    if (!navigator.locks) { await new Promise(ok => setTimeout(ok, 1000)); return; }
    lascia(); const c = new AbortController(), t = setTimeout(() => c.abort(), 3000);
    try { await navigator.locks.request(LK, { signal: c.signal }, () => undefined); } catch (_) { if (!c.signal.aborted) await new Promise(ok => setTimeout(ok, 1000)); }
    clearTimeout(t); void tieni();
  }

  // 24/12: il segno di una cancellazione da questo dispositivo: `t` = ultimo «cancella tutto» (`corso`: non ancora finito); `ids` = record di un altro account tolti, `n` = quando. Sta in
  // localStorage perché il canale può mancare, e un messaggio partito prima arriva dopo: senza, un dato dell'account di prima tornava. Test: dati_cancellati.py
  const K_VIA = 'imc-svuotato';
  type Segno = { t?: number; corso?: true; /** adesso si svuota davvero: più niente da aspettare */ vai?: true; resta?: true; n?: number; ids?: string[]; /** l'epoca, per chi non riesce ad aprire l'archivio (R44): senza, scartava ogni avviso e i suoi erano scartati */ ep?: number };
  const segno = (): Segno | null => { try { return JSON.parse(localStorage.getItem(K_VIA) || 'null'); } catch (_) { return null; } };
  const aMeta = (s: Segno | null): boolean => !!s?.corso && Math.abs(Date.now() - s.t!) < 5000;   // oltre, chi cancellava è morto a metà: i dati ci sono ancora e si riparte
  let vt = segno()?.t, vn = segno()?.n, superata = aMeta(segno());   // aperta mentre un'altra cancella: aspetta anche lei
  const scriviSegno = (s: Segno): void => { try { localStorage.setItem(K_VIA, JSON.stringify({ ...s, ep })); vt = s.t; vn = s.n; } catch (_) { /* pieno: resta il canale */ } };
  const ricarica = (s = segno()): void => sente({ svuota: aMeta(s) ? 5000 : 1, resta: s?.resta });   // a metà si smette solo di scrivere: ricaricata subito, rimetterebbe la copia d'emergenza. 5 s: se chi cancella muore
  /** Una scheda rimasta indietro si mette in pari: dopo «cancella tutto» si ricarica, se no toglie i record tolti. Un segno che non si legge non cancella niente. */
  function guarda(): boolean {
    const s = segno(); if (!s) return false;
    // 25/12 (7a): se la cancellazione è appena cominciata c'è ancora tempo per scrivere ciò che è in sospeso: `soli` di là aspetta 3 s il nostro lucchetto. Da `lascia` in poi non si scrive più
    if (s.t !== vt) { vt = s.t; superata = !(s.corso && !s.vai && Math.abs(Date.now() - s.t!) < 2500); ricarica(s); } else if (!superata && s.n !== vn) { vn = s.n; sente({ via: s.ids, tolti: true }); return true; }
    return false;
  }
  /** Quali di `recs`, scritti forse da una scheda rimasta indietro, si possono tenere: non quelli tolti, finché sono di un altro account. */
  function restano(recs: Rec[]): Rec[] {
    guarda(); const ids = segno()?.ids; if (superata) return []; if (!ids?.length || !recs.length) return recs;
    let io = ''; try { io = String(JSON.parse(localStorage.getItem('imc-email') || '""')).toLowerCase(); } catch (_) { /* nessuno */ }
    return recs.filter(r => !(r.acc && ids.includes(r.id) && String(r.acc).toLowerCase() !== io));
  }
  /** Una scheda in pari può rimettere ciò che era stato tolto (un backup): da qui non è più tra i tolti. */
  function daScrivere(recs: Rec[]): Rec[] {
    if (guarda() || superata) return restano(recs);
    const s = segno(); if (s?.ids?.length && restano(recs).length < recs.length) { const r = new Set(recs.map(x => x.id)); scriviSegno({ ...s, ids: s.ids.filter(i => !r.has(i)) }); }
    return recs;
  }
  if (typeof addEventListener === 'function') addEventListener('storage', e => { if (e.key === K_VIA) guarda(); });
  /** Prima e dopo aver cancellato: `ids`, o tutto. */
  function segna(ids?: string[], corso?: true, vai?: true): void { const q = Date.now() + Math.random(), s = segno(); scriviSegno(ids ? { t: s?.t, n: q, ids: Array.from(new Set((s?.ids || []).concat(ids))) } : { t: q, corso, vai }); }
  /** Cancellazione fermata prima di cominciare: torna il segno di prima, e le altre schede (che avevano smesso di scrivere) si ricaricano coi dati al loro posto. */
  function rinuncia(s: Segno | null): void { scriviSegno({ ...s, resta: true }); annuncia({ svuota: 1, resta: true }); }
  /** Per una scheda fermata, dopo una rinuncia: da qui può scrivere di nuovo. */
  function inPari(): void { vt = segno()?.t; superata = false; }

  /** 25/12 (D): aperta poco dopo una cancellazione lasciata a metà. Se nessun'altra finestra ha il lucchetto, chi cancellava è morto: si riparte subito coi dati che ci sono (prima: 5 s ferma, senza dire
   *  perché). La pagina di prima può lasciarlo un attimo dopo: si riguarda per 0,4 s. Con un'altra finestra, o senza lucchetti, si aspetta lei. Test: riapertura_cancella.py */
  async function attendi(): Promise<void> {
    for (let i = 0; i < 5; i++) {
      const q = await navigator.locks?.query().catch(() => null); if (!q) break;
      if ([...q.held || [], ...q.pending || []].filter(x => x.name === LK).length < 2) { scriviSegno({ ...segno(), corso: undefined }); superata = false; return; }
      await new Promise(ok => setTimeout(ok, 100));
    }
    ricarica();
  }

  function scriviLs(): void {
    localStorage.setItem(CHIAVE_LS, JSON.stringify(Object.values(mem)));
  }

  return {
    get modo() { return modo; }, get epoca() { return ep || 0; },
    get sigla() { return sigla; }, annuncia, soli, segno, segna, rinuncia, inPari, guarda, restano, lascia: () => { vt = segno()?.t; superata = true; lascia(); }, ascoltaAltre(f: (v: Voce) => void) { sente = f; },
    /** U-005: record tornati da localStorage a IndexedDB in questo avvio. */
    get riassorbiti() { return riassorbiti; },

    /** Apre il database e restituisce tutti i record. */
    async apri(): Promise<Rec[]> {
      // R1 allineamento (06/12): una sola connessione. Se IndexedDB è già aperto (Cattura.riprendiConsolidamenti rilegge
      // ciò che ha scritto un'altra finestra) rileggo dalla stessa: niente seconda connessione, tentativi o riassorbimento ripetuti.
      if (idb && modo === 'idb') return leggi();   // se all'avvio getAll era fallito (modo 'ls') si riprova ad aprire
      if (superata) await attendi();
      try {
        // U-005 (R1, 06/12): tre tentativi prima di ripiegare (un'apertura bloccata o lenta all'avvio non è un guasto)
        for (let i = 0; ; i++) {
          try { idb = await apriIdb(); break; } catch (e) { if (i >= 2) throw e; await new Promise(r => setTimeout(r, i ? 600 : 150)); }
        }
        modo = 'idb';
        // R1 allineamento (06/12): se il ripiego finisce a metà sessione l'avviso fisso «⚠ Archivio ridotto» non vale più
        if (typeof document !== 'undefined') document.querySelectorAll('#avvisi .avviso.fisso[data-testo^="⚠ Archivio ridotto"]').forEach(x => x.remove());
        const tutti = await leggi();
        // U-005: i dati salvati in localStorage durante un ripiego precedente tornano in IndexedDB (vince il più recente).
        // R1 allineamento (06/12): anche quelli rimasti solo in memoria (ripiego finito a metà sessione; all'avvio mem è vuota).
        try {
          const txt = localStorage.getItem(CHIAVE_LS), letto = txt ? JSON.parse(txt) : [], ls: Rec[] = Array.isArray(letto) ? letto.concat(Object.values(mem)) : [];
          if (ls.length) {
            const per = new Map(tutti.map(r => [r.id, r]));
            const nuovi = ls.filter(r => r && typeof r.id === 'string' && (!per.has(r.id) || (r.updatedAt || 0) > (per.get(r.id)!.updatedAt || 0)));
            if (nuovi.length) await this.salva(nuovi);
            for (const r of nuovi) per.set(r.id, r);
            localStorage.removeItem(CHIAVE_LS); riassorbiti = nuovi.length;
            return Array.from(per.values());
          }
        } catch (e) { Registro.errore('archivio', e, 'avviso', ['dati del ripiego in localStorage non riassorbiti: restano lì']); }
        return tutti;
      } catch (e) {
        ep ??= segno()?.ep; letta();
        Registro.errore('archivio', e, 'avviso', ['IndexedDB non disponibile: ripiego su localStorage']);   // accorgimento 6
        try {
          const txt = localStorage.getItem(CHIAVE_LS);
          modo = 'ls';
          const arr: Rec[] = txt ? JSON.parse(txt) : [];
          for (const r of arr) mem[r.id] = r;
          return arr;
        } catch (e2) { Registro.errore('archivio', e2, 'errore', ['anche localStorage illeggibile: dati solo in memoria']); modo = 'mem'; return []; }
      }
    },

    /** Salva (inserisce o sovrascrive) uno o più record. */
    /** 25/12 (perdita_muta.py): `false` = non ha scritto, un'altra finestra sta cancellando: chi chiama lo deve sapere, se no la modifica sparisce in silenzio. */
    salva(lista: Rec[]): Promise<boolean> {
      const recs = daScrivere(lista.map(intero)); let scritto = true; if (superata) return Promise.resolve(false);   // R1: sul disco e alle altre schede va il record com'era arrivato, non la versione ripulita per la vista
      if (modo === 'idb' && idb) {
        annuncia({ r: recs });   // Z-3: subito, e di nuovo a scrittura finita: una scheda chiusa in mezzo salvava su disco senza dirlo alle altre
        // accorgimento 6: il guasto va nel registro una volta sola (dopo onerror IndexedDB chiama anche onabort: scrivi() lo filtra)
        return scrivi(st => { const l = restano(recs); scritto = !superata; for (const r of l) st.put(r); }, e => { segnalaPiena(e, 'le modifiche'); Registro.errore('salvataggio', e, 'errore', [recs.length + ' record']); }, 'scrittura').then(si => { if (!superata) annuncia({ r: recs }); return si && scritto; });
      }
      for (const r of recs) mem[r.id] = r;
      annuncia({ r: recs });
      if (modo === 'ls') { try { scriviLs(); } catch (e) { Registro.errore('salvataggio', e, 'errore', ['archivio locale (localStorage) non salvato']); return Promise.reject(e); } }
      return Promise.resolve(true);
    },

    /** S-1 (23/12): svuota TUTTO l'archivio e rimette `p`, in una transazione sola (o tutto o niente). Per id non bastava: ciò che un'altra scheda
     *  aveva appena creato non era nella memoria di questa e restava sul disco. `cambio` = sta entrando un altro account (Stato.fermati). */
    svuota(p: Rec[], cambio?: boolean): Promise<unknown> {
      const n = Date.now() + Math.random();
      if (modo === 'idb' && idb) return scrivi(st => { st.clear(); st.put({ id: EP, n, cambio }); for (const r of p) st.put(r); }, e => { Registro.errore('archivio', e, 'errore', ['svuotamento non riuscito']); }, 'svuotamento').then(() => { ep = n; });
      mem = {}; for (const r of p) mem[r.id] = r;
      if (modo === 'ls') scriviLs();
      return Promise.resolve();
    },

    /** R44: chi cancella cambia l'epoca PRIMA di rileggere il disco un'ultima volta. Una finestra che si svegliava fra la rilettura e lo svuotamento scriveva davvero, e poi si cancellava senza dirlo (8 su 8 con quel
     *  tratto allungato, 2 su 48 da solo): ora le si rifiuta, e lei lo dice. Se la cancellazione si annulla si rimette quella di prima (`n`). */
    async recinta(n = Date.now() + Math.random(), cambio?: boolean): Promise<void> { if (modo === 'idb') { await scrivi(st => { st.put({ id: EP, n, cambio }); }, () => undefined, 'svuotamento'); ep = n; } },

    /** Un record solo, com'è sul disco. */
    async uno(id = EP): Promise<Rec | undefined> {
      if (modo !== 'idb' || !idb) return mem[id];
      const d = await conn(); return new Promise((ok, ko) => { const q = d.transaction('records').objectStore('records').get(id); q.onsuccess = () => ok(q.result); q.onerror = () => ko(q.error); });
    },

    /** v0.17: rimuove definitivamente dei record (solo per lapidi vecchie senza valore). */
    rimuovi(ids: string[]): Promise<unknown> {
      if (!ids.length) return Promise.resolve();
      annuncia({ via: ids });
      if (modo === 'idb' && idb) {
        return scrivi(st => { for (const id of ids) st.delete(id); }, () => undefined, 'rimozione');
      }
      for (const id of ids) delete mem[id];
      if (modo === 'ls') scriviLs();
      return Promise.resolve();
    },
  };
})();
